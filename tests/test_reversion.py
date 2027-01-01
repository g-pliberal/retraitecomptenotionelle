"""La réversion, régime par régime : ce que le décès de l'assuré ouvre à son conjoint.

Le domaine de la réversion (docs/architecture.md, § 11). Les versions des fiches
``reversion``, ``reversion_fonction_publique``, ``reversion_agirc_arrco``,
``reversion_rafp``, ``reversion_ircantec`` et ``reversion_rci`` se lisent sur la
date d'effet de la réversion et sur la date du décès (``droit/reversion.py``).
Ce fichier tient les bornes et les conditions que chaque version porte : la
veille et le jour d'un taux, l'âge qui reporte la date d'effet, le plafond de
ressources, la durée du mariage, le droit direct versé en capital. Les deux
moteurs, eux, sont comparés par les témoins ``reversion_*`` des simulations.
"""

from __future__ import annotations

import re
import shutil
from datetime import date
from pathlib import Path

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.chronologie import DateMois, fait
from retraite_notionnelle.donnees.chargement import Fiabilite
from retraite_notionnelle.web.site import ErreurSite

# Les entrées du moteur passent par la façade des tests (action 161) : le
# portage les calcule ; aucun test n'appelle plus une règle du moteur Python.
import facade
from facade import (Carriere, Simulateur, liquidation, liquider, regles_de_la_reversion,
                    revalorisation, reversion)
from outils_pont import Saisies, refus_de_la_saisie, saisie_du_portage

HAUTE = Fiabilite.HAUTE


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


def _carriere(simulateur, naissance: int, depart: float, conjoint: str, deces: str,
              mariage: str | None = None, ressources: float | None = None,
              enfants: int = 0, sexe_conjoint: str = "F",
              invalidite: str | None = None, sexe: str = "H",
              naissances: tuple[str, ...] = (), activite: float | None = None,
              nouvelle_union: str | None = None, apport: float | None = None,
              ex_conjoints: tuple[dict, ...] = (), retraite: str | None = None,
              union_depuis: str | None = None, union_fin: str | None = None,
              fin_d_activite: str | None = None,
              variations: tuple[tuple[str, float], ...] = (),
              variations_de_l_apport: tuple[tuple[str, float], ...] = (),
              residence: str | None = None) -> Carriere:
    """Un salarié né en janvier ``naissance``, parti à ``depart`` ans, ses
    enfants nés aux dates ``naissances`` quand elles sont dites, et son
    conjoint, invalide depuis ``invalidite`` s'il est dit, ses ressources et ce
    qu'en rapporte son ``activite``, jusqu'à sa ``fin_d_activite`` si elle est
    dite, et les ``variations`` de ses revenus d'activité, la
    ``nouvelle_union`` où il vit après le décès, depuis ``union_depuis`` et
    jusqu'à ``union_fin`` s'ils sont dits, l'``apport`` de son nouveau conjoint
    et ses variations, et sa propre ``retraite``, datée ; le décès ouvre la
    réversion. Les pensions, elles, sont données à :func:`reversion` : seule
    la règle est en cause ici. ``residence`` est l'État où le défunt réside
    après son départ, hors de France."""
    etranger = ({} if residence is None
                else {"etranger": {"periodes": [], "pensions": [], "residence": residence}})
    return Carriere.depuis_profil(
        naissance, sexe, "salarie_prive_non_cadre", 21.0, depart, simulateur.macro,
        nombre_enfants=enfants, naissances_enfants=naissances, **etranger,
        conjoint={"naissance": conjoint, "sexe": sexe_conjoint, "mariage": mariage,
                  "ressources": ressources, "invalidite": invalidite,
                  "revenus_d_activite": activite, "fin_d_activite": fin_d_activite,
                  "variations_d_activite": [list(v) for v in variations],
                  "nouvelle_union": nouvelle_union,
                  "ressources_du_nouveau_conjoint": apport,
                  "nouvelle_union_depuis": union_depuis, "nouvelle_union_fin": union_fin,
                  "variations_du_nouveau_conjoint": [list(v) for v in variations_de_l_apport],
                  "retraite": retraite, "ex_conjoints": list(ex_conjoints)},
        deces=deces)


def _lignes(simulateur, carriere, pensions, annee):
    """Chaque ligne de la réversion : régime, taux, montant arrondi, motif,
    version, date d'effet."""
    resultat = reversion(simulateur.scenario_actuel,
                         [(regime, base, HAUTE) for regime, base in pensions],
                         carriere, annee)
    return [(r.regime, r.taux, round(r.montant, 2), r.motif, r.version, r.date_effet)
            for r in resultat.regimes]


def _plafond(simulateur, annee: int) -> float:
    """2 080 fois le SMIC horaire du 1er janvier (R. 353-1-1)."""
    return 2080 * simulateur.macro.smic_horaire(annee)


# -- le régime général ------------------------------------------------------------

@pytest.mark.parametrize("deces, attendu", [
    ("1982-10-15", ("regime_general", 0.50, 2500.0, "servie", "avant_1982", "1982-11-01")),
    ("1982-11-10", ("regime_general", 0.52, 2600.0, "servie", "taux_52", "1982-12-01")),
])
def test_le_taux_suit_la_date_d_effet(simulateur, deces, attendu):
    """Décret n° 82-1035 : 52 % pour les réversions prenant effet à compter du
    1er décembre 1982 (circulaire Cnav n° 120/82). Un décès d'octobre ouvre la
    réversion en novembre, à 50 % ; un décès de novembre, en décembre, à 52 %. La
    pension reste sous le maximum de 1982, la moitié du plafond, 6 252 €."""
    carriere = _carriere(simulateur, 1920, 60.0, "1925", deces)
    assert _lignes(simulateur, carriere, [("regime_general", 5000.0)], 1982) == [attendu]


@pytest.mark.parametrize("conjoint, ressources, attendu", [
    ("1944", None, (0.54, 5400.0, "servie", "reforme_2004", "2004-10-01")),
    # 2 080 × 7,19 € = 14 955,20 €, moins 14 000 € de ressources.
    ("1944", 14000.0, (0.54, 955.2, "ecretee", "reforme_2004", "2004-10-01")),
    # Cinquante-cinq ans le 1er octobre 2004, puis le mois suivant : un mois de moins.
    ("1949-09-10", None, (0.54, 5400.0, "servie", "reforme_2004", "2004-10-01")),
    ("1949-10-10", None, (0.54, 5400.0, "servie", "reforme_2004", "2004-11-01")),
])
def test_de_juillet_a_decembre_2004_la_reversion_de_la_reforme(
        simulateur, conjoint, ressources, attendu):
    """« 54 p. 100 de la pension principale » (D. 353-1), sous un plafond de
    « 2 080 fois le montant horaire du salaire minimum de croissance en vigueur
    au 1er janvier » (D. 353-1-1), 7,19 € en 2004, à « 55 ans pour les pensions
    prenant effet avant le 1er juillet 2005 » (décret n° 2004-858, article 24).
    Décès du 10 septembre 2004, pension de 10 000 €."""
    carriere = _carriere(simulateur, 1939, 65.0, conjoint, "2004-09-10",
                         ressources=ressources)
    ligne, = _lignes(simulateur, carriere, [("regime_general", 10000.0)], 2004)
    assert ligne[1:] == attendu


def test_l_age_requis_reporte_la_date_d_effet(simulateur):
    """Cinquante-cinq ans : le conjoint de quarante-cinq ans attend le premier
    jour du mois qui suit son anniversaire (R. 353-7), au régime général comme
    à l'Agirc-Arrco, et la date d'effet choisit la version."""
    carriere = _carriere(simulateur, 1955, 62.0, "1975-03-10", "2020-06-15")
    lignes = _lignes(simulateur, carriere,
                     [("arrco", 5000.0), ("regime_general", 10000.0)], 2020)
    assert [(l[0], l[4], l[5]) for l in lignes] == [
        ("arrco", "accord_2017", "2030-04-01"),
        ("regime_general", "minimum_2026", "2030-04-01"),
    ]


@pytest.mark.parametrize("deces, attendu", [
    ("2008-06-10", ("age_51_2009", "2009-04-01")),
    ("2009-02-10", ("minimum_2012", "2013-04-01")),
])
def test_cinquante_et_un_ans_pour_le_survivant_d_un_deces_d_avant_2009(
        simulateur, deces, attendu):
    """Décret n° 2008-1509, article 2, II : le survivant d'un assuré décédé
    avant le 1er janvier 2009 garde l'âge de cinquante et un ans, « quelle que
    soit la date de dépôt de la demande » (circulaire Cnav n° 2009/11) ; décédé
    depuis, il attend cinquante-cinq ans."""
    carriere = _carriere(simulateur, 1945, 60.0, "1958-03-01", deces)
    ligne, = _lignes(simulateur, carriere, [("regime_general", 10000.0)],
                     int(deces[:4]))
    assert (ligne[4], ligne[5]) == attendu


def test_le_plafond_de_2026_est_celui_que_publie_service_public(simulateur):
    """« 25 001,60 € si vous vivez seul » : service-public.gouv.fr, fiche
    F13104, Pension de réversion de l'Assurance retraite, vérifiée le 1er
    janvier 2026 — 2 080 fois le SMIC horaire de 12,02 euros."""
    assert round(_plafond(simulateur, 2026), 2) == 25001.60


def test_le_plafond_ecrete_la_reversion(simulateur):
    """Depuis juillet 2004, la réversion est réduite à due concurrence du
    dépassement du plafond (L. 353-1) : 2 080 SMIC horaires, moins les
    ressources du survivant."""
    carriere = _carriere(simulateur, 1958, 62.0, "1960", "2023-05-10", ressources=15000.0)
    ligne, = _lignes(simulateur, carriere, [("regime_general", 20000.0)], 2023)
    assert ligne[3] == "ecretee"
    assert ligne[2] == round(_plafond(simulateur, 2023) - 15000.0, 2)


def test_avant_2004_les_ressources_ferment_le_droit(simulateur):
    """Avant juillet 2004, le plafond est une condition d'ouverture : au-dessus,
    rien n'est servi ; en dessous, tout."""
    plafond = _plafond(simulateur, 1999)
    carriere = _carriere(simulateur, 1935, 60.0, "1938", "1999-05-10",
                         ressources=plafond + 1.0, activite=plafond + 1.0)
    ligne, = _lignes(simulateur, carriere, [("regime_general", 10000.0)], 1999)
    assert (ligne[2], ligne[3]) == (0.0, "ressources")


def test_avant_2004_les_reversions_ne_comptent_pas_aux_ressources(simulateur):
    """Avant juillet 2004, les ressources personnelles du survivant, appréciées
    « sans tenir compte des avantages de réversion » (R. 353-1, rédaction de
    1990 ; exposé de la Cnav, « Condition de ressources ») : la réversion de la
    fonction publique ne ferme pas celle du régime général, que ses 15 000 €
    auraient portées au-dessus du plafond."""
    plafond = _plafond(simulateur, 1999)
    carriere = _carriere(simulateur, 1935, 60.0, "1938", "1999-05-10",
                         ressources=plafond - 1000.0, activite=plafond - 1000.0)
    lignes = _lignes(simulateur, carriere, [
        ("fonction_publique_etat", 30000.0), ("regime_general", 10000.0)], 1999)
    assert [l[2:4] for l in lignes] == [(15000.0, "servie"), (5400.0, "servie")]


def test_la_fonction_publique_compte_au_plafond_du_regime_general(simulateur):
    """La réversion d'un autre régime de base compte aux ressources du régime
    général ; celle des complémentaires, non (R. 353-1)."""
    plafond = _plafond(simulateur, 2023)
    carriere = _carriere(simulateur, 1958, 62.0, "1960", "2023-05-10", ressources=5000.0)
    fonctionnaire = _lignes(simulateur, carriere, [
        ("fonction_publique_etat", 30000.0), ("regime_general", 10000.0)], 2023)
    assert fonctionnaire[0][2:4] == (15000.0, "servie")
    assert fonctionnaire[1][2:4] == (round(plafond - 5000.0 - 15000.0, 2), "ecretee")
    salarie = _lignes(simulateur, carriere, [
        ("arrco", 30000.0), ("regime_general", 10000.0)], 2023)
    assert salarie[1][2:4] == (5400.0, "servie")


@pytest.mark.parametrize("enfants, attendu", [(0, (0.0, "mariage")), (1, (5400.0, "servie"))])
def test_deux_ans_de_mariage_avant_2004_sauf_enfant(simulateur, enfants, attendu):
    """Avant juillet 2004, deux ans de mariage à la date du décès, sauf enfant
    issu du mariage ; l'Arrco n'en demande pas."""
    carriere = _carriere(simulateur, 1930, 60.0, "1935", "1995-03-10",
                         mariage="1994-06", enfants=enfants)
    lignes = _lignes(simulateur, carriere,
                     [("arrco", 1000.0), ("regime_general", 10000.0)], 1995)
    assert lignes[0][2:4] == (600.0, "servie")
    assert lignes[1][2:4] == attendu


# -- le minimum et les majorations du régime général ------------------------------------

def _servies(simulateur, carriere, pensions, annee, durees=None,
             majorations_des_pensions=None):
    """Chaque ligne de la réversion, sous son régime."""
    resultat = reversion(simulateur.scenario_actuel,
                         [(regime, base, HAUTE) for regime, base in pensions],
                         carriere, annee, durees=durees,
                         majorations_des_pensions=majorations_des_pensions)
    return {r.regime: r for r in resultat.regimes}


def test_les_series_du_minimum_et_du_plafond_de_la_majoration(simulateur):
    """Les montants que D. 353-1 et D. 353-4 écrivent, et ce que la Cnav sert
    au 31 décembre de chaque année (barèmes de la caisse) : 3 983,29 € en
    2025, le minimum de la circulaire n° 2023-3 en 2023 ; 2 400 € par
    trimestre au 1er janvier 2010, 2 421,60 € depuis avril."""
    table = simulateur.scenario_actuel.reversions
    assert table.minimum(2025)[0] == 3983.29
    assert table.minimum(2023)[0] == 3701.38
    assert round(table.minimum(1982)[0], 2) == round(10_900 / 6.55957, 2)
    assert table.minimum(1940) is None
    assert table.plafond_majoration(2010)[0] == 2421.60
    assert table.plafond_majoration(2009) is None


@pytest.mark.parametrize("montant, publie", [
    ("minimum", 4019.13), ("plafond_majoration", 3020.07), ("majoration_enfant", 1363.08)])
def test_les_montants_de_la_reversion_suivent_les_pensions_apres_le_dernier_paru(
        simulateur, montant, publie):
    """« Ce montant est revalorisé à la date et dans les conditions prévues à
    l'article L. 161-23-1 » (D. 353-1, D. 353-4, R. 353-11) : chaque 1er janvier,
    des prix de l'année écoulée. Le dernier paru, de 2026, restait le même
    jusqu'en 2070."""
    serie = getattr(simulateur.scenario_actuel.reversions, montant)
    prix = simulateur.macro.coefficient_prix
    assert serie(2026)[0] == publie
    assert serie(2027)[0] == pytest.approx(publie * prix(2025, 2026))
    assert serie(2044)[0] == pytest.approx(publie * prix(2025, 2043))


def test_la_limite_forfaitaire_du_cumul_suit_le_plafond_apres_la_derniere_parue(simulateur):
    """Elle « ne peut être inférieure à 73 p. 100 du montant maximum de la pension de
    vieillesse du régime général » (D. 355-1), la moitié du plafond de la sécurité sociale :
    17 848,50 € en 2027 (circulaire Cnav n° 2026/40, point 5), puis 36,5 % du plafond de
    l'année. Elle suivait les prix, comme les pensions."""
    limite = simulateur.scenario_actuel.reversions.limite_cumul
    assert limite(2026)[0] == 17_541.90
    assert limite(2027)[0] == 17_848.50
    for annee in (2028, 2044):
        plafond = simulateur.macro.plafond_securite_sociale(annee)
        assert limite(annee)[0] == pytest.approx(0.73 * 0.5 * plafond), annee


def test_la_reversion_d_un_depart_a_venir_est_portee_au_minimum_de_son_annee(simulateur):
    """D. 353-1 : né en 1980, parti à soixante-quatre ans et mort en 2044, il laisse
    une pension de 8 500 € du régime général, vingt ans de cotisations. Le minimum de
    2026, 4 019,13 €, laissait sa réversion à 54 %, 4 590 € ; celui de 2044 la porte
    plus haut."""
    minimum = 4019.13 * simulateur.macro.coefficient_prix(2025, 2043)
    carriere = _carriere(simulateur, 1980, 64.0, "1975", "2044-05-10")
    ligne = _servies(simulateur, carriere, [("regime_general", 8500.0)], 2044,
                     {"regime_general": 80})["regime_general"]
    assert 0.54 * 8500.0 < minimum
    assert (ligne.motif, ligne.minimum) == ("minimum", pytest.approx(minimum))


@pytest.mark.parametrize("champs", [
    {"naissance": "1975", "conjoint": "1977"},
    {"naissance": "1980-12-15", "conjoint": "1982", "statut": "fonctionnaire_etat",
     "debut": "22", "liquidation": "2045-01"}])
def test_la_reversion_d_un_depart_a_venir_se_prend_sur_la_pension_du_depart(saisies, champs):
    """La réversion est un pourcentage de la pension « dont bénéficiait »
    l'assuré (L. 353-1 ; 60 % à l'Agirc-Arrco). Sans décès déclaré, il est supposé juste
    après le départ : le point de l'Agirc-Arrco n'a pas encore reçu le relèvement du
    1er novembre 2039, ni la pension du fonctionnaire parti un 1er janvier celui de
    ce jour, que la page ne lui compte pas davantage."""
    sortie = saisies.simuler(champs).dictionnaire()
    au_depart = {p["regime"]: p["montant"]
                 for p in sortie["scenarios"]["actuel"]["par_regime"]}
    for ligne in sortie["reversion"]["regimes"]:
        assert ligne["base"] == pytest.approx(au_depart[ligne["regime"]]), ligne["regime"]


def test_la_reversion_est_portee_au_minimum_entier_a_soixante_trimestres(simulateur):
    """D. 353-1 : la réversion ne peut être inférieure au minimum quand le défunt
    a quinze ans d'assurance au régime général — 54 % d'une petite pension, 540 €,
    deviennent 3 701,38 € en 2023. La survivante n'a pas encore l'âge du taux
    plein : la majoration de 11,1 % attend."""
    carriere = _carriere(simulateur, 1950, 62.0, "1960", "2023-05-10")
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)], 2023,
                     {"regime_general": 80})["regime_general"]
    assert (round(ligne.montant, 2), ligne.motif, ligne.minimum) == (
        3701.38, "minimum", 3701.38)


def test_sous_soixante_trimestres_le_minimum_se_reduit_en_soixantiemes(simulateur):
    """« Lorsque cette durée est inférieure à quinze années, le montant minimum
    de base est réduit à autant de soixantièmes que l'assuré justifiait de
    trimestres d'assurance » (D. 353-1) : trente trimestres, la moitié."""
    carriere = _carriere(simulateur, 1950, 62.0, "1960", "2023-05-10")
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)], 2023,
                     {"regime_general": 30})["regime_general"]
    assert round(ligne.montant, 2) == round(3701.38 / 2, 2)


@pytest.mark.parametrize("conjoint, deces, annee, parts", [
    ("1938", "2000-05-10", 2000, (50 / 60, 40 / 60)),
    ("1960", "2023-05-10", 2023, (50 / 90, 40 / 90)),
])
def test_depuis_juillet_2004_le_minimum_se_partage_entre_les_regimes_alignes(
        simulateur, conjoint, deces, annee, parts):
    """Avant juillet 2004, chaque régime proratise le minimum sur ses propres
    soixantièmes ; depuis, quand les régimes alignés comptent ensemble plus de
    soixante trimestres, chacun au prorata de sa durée sur leur total (exposé de
    la Cnav, « Montant - retraite de réversion » ; circulaire n° 2005-17)."""
    carriere = _carriere(simulateur, 1935, 62.0, conjoint, deces)
    minimum = simulateur.scenario_actuel.reversions.minimum(annee)[0]
    servies = _servies(simulateur, carriere,
                       [("regime_general", 1000.0), ("msa_salaries", 1000.0)], annee,
                       {"regime_general": 50, "msa_salaries": 40})
    assert (round(servies["regime_general"].montant, 2),
            round(servies["msa_salaries"].montant, 2)) == (
        round(minimum * parts[0], 2), round(minimum * parts[1], 2))


@pytest.mark.parametrize("naissance, depart, deces, annee, part", [
    (1950, 62.0, "2015-05-10", 2015, 40 / 80),
    (1960, 64.0, "2025-05-10", 2025, 1.0),
])
def test_sous_la_liquidation_unique_le_minimum_compte_tous_les_regimes_alignes(
        simulateur, naissance, depart, deces, annee, part):
    """La liquidation unique (née en 1953 et après, pensions de juillet 2017 et
    après) sert une pension pour le régime général et les salariés agricoles :
    la réversion se calcule « dans les mêmes conditions » (exposé de la Cnav),
    et quarante trimestres dans chacun valent quatre-vingts. Sans elle, chaque
    régime sert sa part du minimum, la moitié."""
    carriere = _carriere(simulateur, naissance, depart, "1966", deces)
    minimum = simulateur.scenario_actuel.reversions.minimum(annee)[0]
    ligne = _servies(simulateur, carriere, [("msa_salaries", 1000.0)], annee,
                     {"regime_general": 40, "msa_salaries": 40})["msa_salaries"]
    assert round(ligne.minimum, 2) == round(minimum * part, 2)


def test_avant_decembre_1982_le_minimum_est_servi_entier(simulateur):
    """« Avant le 01/12/1982, la retraite de réversion était portée au minimum
    AVTS entier » (exposé de la Cnav ; circulaire n° 31/75) : dix trimestres ne
    le réduisent pas."""
    carriere = _carriere(simulateur, 1920, 60.0, "1925", "1982-10-15")
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)], 1982,
                     {"regime_general": 10})["regime_general"]
    assert round(ligne.montant, 2) == round(10_900 / 6.55957, 2)


@pytest.mark.parametrize("base, contributif, montant, motif", [
    (10000.0, 3000.0, 0.54 * 7000.0, "servie"),
    (8000.0, 2000.0, 3701.38, "minimum"),
])
def test_la_reversion_se_calcule_sans_le_minimum_contributif(
        simulateur, base, contributif, montant, motif):
    """La réversion est un pourcentage de la « pension principale » (L. 353-1),
    et le minimum contributif une « majoration » de la pension (L. 351-10) : la
    caisse prend « le montant calculé de la retraite de l'assuré décédé, avant
    comparaison au minimum et au maximum » (exposé de la Cnav, « Retraite de
    l'assuré décédé »). Le minimum de la réversion se compare à ce qui reste."""
    carriere = _carriere(simulateur, 1950, 62.0, "1960", "2023-05-10")
    ligne, = reversion(simulateur.scenario_actuel, [("regime_general", base, HAUTE)],
                       carriere, 2023, durees={"regime_general": 160},
                       minima={"regime_general": contributif}).regimes
    assert (round(ligne.montant, 2), ligne.motif, ligne.base, ligne.minimum_contributif) == (
        round(montant, 2), motif, base, contributif)


# -- les droits d'avant 1973 des artisans et des commerçants ----------------------

@pytest.mark.parametrize("deces, taux, version", [
    ("1990-05-10", 0.52, "taux_52"),
    ("2000-05-10", 0.54, "taux_54"),
])
def test_les_points_d_avant_1973_se_reversent_comme_la_pension_alignee(
        simulateur, deces, taux, version):
    """Les pensions des décrets de 1964 et de 1966 « sont accordées aux
    conjoints survivants des assurés décédés […] au titre des périodes
    d'assurance ou d'activité professionnelle non-salariée accomplies par
    l'assuré antérieurement au 1er janvier 1973, lorsque sont remplies les
    conditions fixées aux articles L. 353-1, L. 353-2, ou L. 353-3 » ; prenant
    effet depuis le 1er décembre 1982, elles « sont égales à 52 p. 100 des
    points de retraite dont bénéficiait ou eût bénéficié l'assuré décédé »,
    54 % depuis le 1er janvier 1995 (décret n° 73-937, article 9, rédactions
    de 1990 et de 1995). La veuve de l'artisan qui avait 4 000 € de points et
    6 000 € de pension alignée reçoit les deux, au même taux, à la même
    date."""
    carriere = _carriere(simulateur, 1925, 65.0, "1930", deces)
    servies = _servies(simulateur, carriere,
                       [("cancava", 6000.0), ("cancava_avant_1973", 4000.0)],
                       int(deces[:4]), {"cancava": 80, "cancava_avant_1973": 80})
    assert [(servies[regime].taux, round(servies[regime].montant, 2), servies[regime].motif,
             servies[regime].version, servies[regime].date_effet)
            for regime in ("cancava", "cancava_avant_1973")] == [
        (taux, round(taux * 6000.0, 2), "servie", version, f"{deces[:4]}-06-01"),
        (taux, round(taux * 4000.0, 2), "servie", version, f"{deces[:4]}-06-01")]


@pytest.mark.parametrize("naissance, conjoint, deces, pensions, durees, attendus", [
    (1925, "1930", "2000-05-10", [("organic", 3000.0), ("organic_avant_1973", 1000.0)],
     {"organic": 40, "organic_avant_1973": 40},
     {"organic": (2182.74, "minimum"), "organic_avant_1973": (540.0, "servie")}),
    (1925, "1930", "1990-05-10", [("cancava", 1000.0), ("cancava_avant_1973", 500.0)],
     {"cancava": 20, "cancava_avant_1973": 25},
     {"cancava": (1453.91, "minimum"), "cancava_avant_1973": (260.0, "servie")}),
    (1915, "1920", "1980-05-10", [("organic", 1000.0), ("organic_avant_1973", 1000.0)],
     {"organic": 20, "organic_avant_1973": 60},
     {"organic": (704.35, "minimum"), "organic_avant_1973": (500.0, "servie")}),
])
def test_le_minimum_compte_ensemble_les_reversions_d_avant_et_d_apres_1973(
        simulateur, naissance, conjoint, deces, pensions, durees, attendus):
    """« Pour l'application des dispositions du deuxième alinéa de l'article
    L. 353-1 relatives au montant minimum de la pension de réversion, il est
    tenu compte, le cas échéant, du montant cumulé de la pension de réversion
    allouée au titre des périodes d'assurance postérieures au 31 décembre 1972
    dont justifiait l'assuré décédé et de l'avantage de réversion alloué au
    titre des périodes d'assurance et d'activité non salariée de l'assuré
    antérieures au 1er janvier 1973 » (D. 634-14, depuis 1990 ; décret
    n° 73-937, article 7-2, depuis le 5 mars 1976). Les deux réversions n'ont
    qu'un minimum, que la réversion alignée complète, et leurs deux durées font
    ses soixantièmes, la réversion qu'il borne correspondant à toutes deux
    (D. 353-1). Le commerçant mort en 2000, quarante trimestres de chaque côté
    de 1973 : 1 620 € et 540 €, sous le minimum de 2 722,74 €, que la réversion
    alignée porte à 2 182,74 €, et non au minimum entier, ni aux 40/60 du
    minimum pour elle seule. L'artisan mort en 1990, vingt et vingt-cinq
    trimestres : les 45/60 du minimum, 1 713,91 €, moins 260 €. Avant décembre
    1982, le minimum entier : le commerçant mort en 1980, 1 204,35 € moins
    500 €."""
    carriere = _carriere(simulateur, naissance, 65.0, conjoint, deces)
    servies = _servies(simulateur, carriere, pensions, int(deces[:4]), durees)
    assert {regime: (round(ligne.montant, 2), ligne.motif)
            for regime, ligne in servies.items()} == attendus


@pytest.mark.parametrize("pensions, durees, attendus", [
    ([("rsi", 1000.0)], {"cancava": 132, "rsi": 19}, {"rsi": (3406.47, "minimum")}),
    ([("cancava_avant_1973", 100.0), ("rsi", 1000.0)],
     {"cancava_avant_1973": 12, "cancava": 132, "rsi": 19},
     {"cancava_avant_1973": (54.0, "servie"), "rsi": (3352.47, "minimum")}),
])
def test_le_minimum_suit_la_caisse_qui_succede(simulateur, pensions, durees, attendus):
    """Le RSI succède à la CANCAVA au 1er janvier 2006, et sa pension de 2012
    sert les années que celle-ci avait : elles sont sa durée, et chaque régime
    « retient, le cas échéant, le montant du minimum de base au prorata de la
    durée d'assurance accomplie en son sein » (D. 353-1, rédaction de 2004).
    Mort en 2015, l'artisan qui avait 132 trimestres à la CANCAVA et 19 au RSI
    laisse une réversion de 540 €, que le minimum entier, 3 406,47 €, relève,
    et non ses 19/151, 428,63 €, la part d'une CANCAVA qui ne sert plus rien.
    Les points d'avant 1973, liquidés avant elle, s'y joignent : 54 €, et
    3 352,47 € au RSI."""
    carriere = _carriere(simulateur, 1950, 62.0, "1952", "2015-05-10")
    servies = _servies(simulateur, carriere, pensions, 2015, durees)
    assert {regime: (round(ligne.montant, 2), ligne.motif)
            for regime, ligne in servies.items()} == attendus


def test_les_points_d_avant_1973_ne_portent_pas_la_majoration_pour_enfants(simulateur):
    """L'article 9 du décret n° 73-937 ne rend applicables aux pensions
    d'avant 1973 que les conditions de L. 353-1 à L. 353-3 et les articles
    qu'il cite, dont n'est ni R. 353-2, ni L. 353-5 : leur réversion est égale
    « à 54 % du montant des points de retraite », sans la majoration de 10 %
    du survivant de trois enfants, que la réversion alignée garde."""
    carriere = _carriere(simulateur, 1925, 65.0, "1930", "2000-05-10", enfants=3)
    servies = _servies(simulateur, carriere,
                       [("cancava", 6000.0), ("cancava_avant_1973", 4000.0)], 2000,
                       {"cancava": 80, "cancava_avant_1973": 80})
    assert [(round(servies[regime].montant, 2), servies[regime].majoration_trois_enfants)
            for regime in ("cancava", "cancava_avant_1973")] == [
        (3564.0, pytest.approx(324.0)), (2160.0, 0.0)]


def test_les_deux_moteurs_reversent_les_droits_d_avant_1973():
    """La veuve de l'artisan et celle du commerçant nés en 1928, entrés à
    vingt-cinq ans et partis à soixante-cinq, morts en 2000, et celle de
    l'artisan né en 1950, que le RSI liquide en 2012, morte en 2015 : chacune
    reçoit la réversion de ses points d'avant 1973, à 54 %, et le minimum qui
    relève la réversion alignée ne porte que leur total au minimum. Les étapes
    de la liquidation et le journal, réversion comprise, sont les mêmes dans
    les deux moteurs."""
    import shutil

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    from outils_sorties import sortie_figee
    from test_minimum_pension_sncf import REQUETE

    requetes = [{**REQUETE, **cas} for cas in (
        {"naissance": "1928", "liquidation": "65", "statut": "artisan", "debut": "25",
         "salaire": "0.2", "conjoint": "1930", "deces": "2000-05"},
        {"naissance": "1928", "liquidation": "65", "statut": "commercant", "debut": "25",
         "salaire": "0.3", "conjoint": "1930", "deces": "2000-05"},
        {"naissance": "1950", "liquidation": "62", "statut": "artisan", "debut": "20",
         "salaire": "0.2", "conjoint": "1952", "deces": "2015-05"},
    )]
    obtenus = sortie_figee("comparer-liquidation.mjs", requetes)
    assert not any("erreur" in obtenu for obtenu in obtenus), obtenus
    lignes = [{ligne["regime"]: ligne for ligne in next(
        entree["contenu"]["donnee"]["regimes"] for entree in obtenu["journal"]
        if entree["id"] == "liquidation_reversion_conjoint")} for obtenu in obtenus]
    for reversions, (alignee, points) in zip(lignes, (
            ("cancava", "cancava_avant_1973"), ("organic", "organic_avant_1973"),
            ("rsi", "cancava_avant_1973"))):
        assert (reversions[points]["motif"], reversions[points]["montant"]) == (
            "servie", pytest.approx(0.54 * reversions[points]["base"]))
        assert reversions[alignee]["motif"] == "minimum"
        assert (reversions[alignee]["montant"] + reversions[points]["montant"]
                == pytest.approx(reversions[alignee]["minimum"]))


def test_l_echeancier_reverse_la_pension_sans_le_minimum_contributif(saisies):
    """Un petit salaire parti au taux plein et porté au minimum contributif :
    la part du minimum dans sa pension, menée au décès comme elle, n'entre pas
    dans la base, et la ligne la dit. La survivante n'a pas l'âge du taux
    plein : la majoration de 11,1 % attend, hors du montant."""
    sortie = saisies.simuler({
        "naissance": "1955", "liquidation": "67", "conjoint": "1962",
        "deces": "2024-05", "unite_revenu": "moyen", "salaire": "0.3"}).dictionnaire()
    actuel = sortie["scenarios"]["actuel"]
    minimum, = (a["montant"] for a in actuel["avantages_appliques"]
                if a["code"] == "minimum_contributif")
    pension, = (p["montant"] for p in actuel["par_regime"] if p["regime"] == "regime_general")
    ligne, = (l for l in sortie["reversion"]["regimes"] if l["regime"] == "regime_general")
    assert ligne["minimum_contributif"] == pytest.approx(ligne["base"] * minimum / pension)
    assert (ligne["motif"], ligne["montant"]) == (
        "servie", pytest.approx(0.54 * (ligne["base"] - ligne["minimum_contributif"])))


def test_trois_enfants_majorent_la_reversion_reduite_sans_descendre_sous_le_dixieme_du_minimum(
        simulateur):
    """La réversion, portée au minimum, est réduite du dépassement du plafond ;
    la majoration de 10 % s'ajoute ensuite, hors du plafond (circulaire Cnav
    n° 2022-26, § 3.6), et ne peut être inférieure au dixième du minimum de la
    réversion (R. 353-2)."""
    ressources = _plafond(simulateur, 2023) - 2000.0
    carriere = _carriere(simulateur, 1950, 62.0, "1953-01-15", "2023-05-10",
                         ressources=ressources, enfants=3)
    ligne = _servies(simulateur, carriere, [("regime_general", 6000.0)], 2023,
                     {"regime_general": 160})["regime_general"]
    assert ligne.motif == "ecretee"
    assert round(ligne.majoration_trois_enfants, 2) == round(0.10 * 3701.38, 2)
    assert round(ligne.montant, 2) == round(2000.0 + 0.10 * 3701.38, 2)


@pytest.mark.parametrize("ressources, majoration", [
    (3000.0, 0.111 * 3701.38),
    (7200.0, 4 * 2781.31 - 7200.0 - 3701.38),
    (10000.0, 0.0),
])
def test_la_majoration_de_11_1_pour_cent_sous_le_plafond(simulateur, ressources, majoration):
    """L. 353-6 et D. 353-4 : 11,1 % de la réversion, au survivant qui a l'âge
    du taux plein — soixante-six ans et deux mois pour la génération 1953 —,
    réduite de ce que ses retraites, réversion et majoration comprises,
    dépassent du plafond, 2 781,31 € par trimestre en 2023."""
    carriere = _carriere(simulateur, 1950, 62.0, "1953-01-15", "2023-05-10",
                         ressources=ressources)
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)], 2023,
                     {"regime_general": 160})["regime_general"]
    assert round(ligne.majoration_petites_retraites, 2) == round(majoration, 2)
    assert round(ligne.montant, 2) == round(3701.38 + majoration, 2)
    if majoration:
        assert ligne.majoration_petites_retraites_effet == ligne.date_effet == "2023-06-01"


@pytest.mark.parametrize("conjoint, effet", [
    ("1960-03-10", "2027-04-01"),
    ("1960-03-01", "2027-03-01"),
])
def test_avant_l_age_du_taux_plein_la_majoration_attend(simulateur, conjoint, effet):
    """La majoration est due au premier jour du mois qui suit l'âge du taux plein
    (R. 353-13), le jour même de l'anniversaire pour qui est né le premier d'un
    mois : écrite à part, avec sa date, hors du montant que la réversion sert
    d'ici là."""
    carriere = _carriere(simulateur, 1950, 62.0, conjoint, "2023-05-10", ressources=3000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)], 2023,
                     {"regime_general": 160})["regime_general"]
    assert round(ligne.montant, 2) == 3701.38
    assert round(ligne.majoration_petites_retraites, 2) == round(0.111 * 3701.38, 2)
    assert ligne.majoration_petites_retraites_effet == effet


def test_avant_2010_la_majoration_n_existe_pas(simulateur):
    """L. 353-6 n'est en vigueur que depuis le 1er janvier 2010 : la version d'une
    réversion de 2009 ne porte pas de taux de majoration."""
    carriere = _carriere(simulateur, 1930, 62.0, "1935-01-15", "2009-05-10",
                         ressources=1000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)], 2009,
                     {"regime_general": 160})["regime_general"]
    assert (ligne.majoration_petites_retraites, ligne.majoration_petites_retraites_effet) == (
        0.0, None)


# -- le maximum du régime général -----------------------------------------------------

FRANC = 6.55957

#: Le barème « Montant maximum de la retraite de réversion » de la Cnav, aux dates
#: où le plafond n'a pas changé en cours d'année : (date, montant, unité).
BAREME_DU_MAXIMUM = [
    ("1958-01-01", 120_000, "AF"), ("1959-01-01", 132_000, "AF"),
    ("1962-01-01", 1_920, "F"), ("1963-01-01", 2_088, "F"), ("1964-01-01", 2_280, "F"),
    ("1965-01-01", 2_448, "F"), ("1966-01-01", 2_592, "F"), ("1967-01-01", 2_736, "F"),
    ("1968-01-01", 2_880, "F"), ("1969-01-01", 3_264, "F"), ("1970-01-01", 3_600, "F"),
    ("1971-01-01", 3_960, "F"), ("1972-01-01", 4_831.20, "F"),
    ("1973-01-01", 5_630.40, "F"), ("1974-01-01", 6_681.60, "F"),
    ("1975-01-01", 8_250, "F"), ("1976-01-01", 9_480, "F"), ("1977-01-01", 10_830, "F"),
    ("1978-01-01", 12_000, "F"), ("1979-01-01", 13_410, "F"), ("1980-01-01", 15_030, "F"),
    ("1981-01-01", 17_190, "F"), ("1997-01-01", 44_452.80, "F"),
    ("2001-01-01", 48_438, "F"), ("2002-01-01", 7_620.48, "€"),
    ("2005-01-01", 8_151.84, "€"), ("2010-01-01", 9_347.40, "€"),
    ("2012-01-01", 9_820.44, "€"), ("2020-01-01", 11_106.72, "€"),
    ("2022-01-01", 11_106.72, "€"), ("2023-01-01", 11_877.84, "€"),
    ("2025-01-01", 12_717.00, "€"), ("2026-01-01", 12_976.20, "€"),
]


@pytest.mark.parametrize("date, montant, unite", BAREME_DU_MAXIMUM)
def test_le_maximum_de_la_reversion_est_celui_du_bareme_de_la_cnav(
        simulateur, date, montant, unite):
    """« Le montant maximum de la pension principale de réversion [...] est égal à
    54 % du maximum qui était ou aurait été opposable à l'assuré décédé »
    (circulaire Cnav n° 3/95, § 13 ; 52 % à la n° 120/82, § 4) : le taux de la
    version, du maximum des pensions de la date, au plafond de l'année — le barème
    de la caisse, au franc près, le plafond du dépôt étant arrondi à l'euro. Celui
    de 1965 est 20 % du plafond de 1965, que le barème du maximum des pensions
    remplace par celui de 1966."""
    table = simulateur.scenario_actuel.reversions
    taux = float(table.version(table.fiche_du_regime("regime_general"), date, date)
                 ["parametres"]["taux"])
    maximum, _ = liquider.maximum_des_pensions(simulateur.scenario_actuel, "regime_general",
                                               date, int(date[:4]))
    euros = montant if unite == "€" else montant / FRANC / (100 if unite == "AF" else 1)
    assert taux * maximum == pytest.approx(euros, rel=1e-3)


def test_la_reversion_part_de_la_pension_d_avant_le_maximum(simulateur):
    """La caisse calcule la réversion sur la pension « sans être comparé[e] au
    minimum et au maximum » (exposé de la Cnav), et les revalorisations
    s'appliquent « sur le montant calculé » (circulaire n° 105/90, § 22) : la
    pension de 9 000 €, que le maximum avait ramenée de 10 000 €, laisse 54 % de
    10 000 € en 2005, sous le maximum de la réversion de l'année, 8 151,84 €."""
    carriere = _carriere(simulateur, 1925, 65.0, "1930", "2005-05-10")
    ligne, = reversion(simulateur.scenario_actuel, [("regime_general", 9000.0, HAUTE)],
                       carriere, 2005, maxima={"regime_general": (1000.0, 0.0, 1.0)}).regimes
    assert (round(ligne.montant, 2), ligne.motif, round(ligne.maximum, 2)) == (
        5400.0, "servie", 8151.84)
    assert ligne.ecretement_du_maximum == 1000.0


def test_la_reversion_est_ramenee_a_son_maximum(simulateur):
    """Le plafond gelé de 2020 à 2022 n'a pas suivi la revalorisation des
    pensions : la pension de 21 000 € en 2022 passe le maximum des pensions de
    l'année, 20 568 €, et sa réversion est ramenée à 54 % de lui, 11 106,72 € —
    le barème de la Cnav, la comparaison au maximum s'effectuant « à chaque
    revalorisation des retraites ou du montant maximum des retraites »."""
    carriere = _carriere(simulateur, 1955, 64.0, "1957", "2022-05-10")
    ligne, = reversion(simulateur.scenario_actuel, [("regime_general", 21000.0, HAUTE)],
                       carriere, 2022).regimes
    assert (round(ligne.montant, 2), ligne.motif) == (11106.72, "maximum")


def test_la_surcote_passe_le_maximum_de_la_reversion(simulateur):
    """« Le montant de la retraite de réversion est éventuellement ramené au
    maximum des retraites de réversion auquel s'ajoute 54 % de la surcote »
    (exposé de la Cnav ; circulaire n° 2018-4, § 5) : 2 000 € de surcote portent
    le maximum de 2022 à 11 106,72 + 1 080 €."""
    carriere = _carriere(simulateur, 1955, 64.0, "1957", "2022-05-10")
    ligne, = reversion(simulateur.scenario_actuel, [("regime_general", 23000.0, HAUTE)],
                       carriere, 2022,
                       maxima={"regime_general": (500.0, 2000.0, 1.0)}).regimes
    assert (round(ligne.montant, 2), ligne.motif) == (round(11106.72 + 1080.0, 2), "maximum")


def test_l_ajournement_d_avant_1983_majore_le_maximum_de_la_reversion(simulateur):
    """« 52% du maximum qui était ou aurait été opposable à l'assuré décédé »
    (circulaire n° 120/82, § 4) : celui de l'assuré parti à soixante-dix ans en
    1982, majoré de 1,25 % par trimestre d'ajournement (arrêté du 9 octobre 1986,
    article 2), vaut une fois et demie le maximum de soixante-cinq ans."""
    carriere = _carriere(simulateur, 1912, 70.0, "1920", "1984-05-10")
    plafond = simulateur.macro.plafond_securite_sociale(1984)
    ligne, = reversion(simulateur.scenario_actuel,
                       [("regime_general", 0.8 * plafond, HAUTE)], carriere, 1984,
                       maxima={"regime_general": (0.2 * plafond, 0.0, 1.5)}).regimes
    assert ligne.motif == "maximum"
    assert ligne.montant == pytest.approx(0.52 * 0.5 * 1.5 * plafond)


@pytest.mark.parametrize("deces, motif", [("2005-05", "servie"), ("1990-09", "maximum")])
def test_l_echeancier_reverse_la_pension_d_avant_le_maximum(saisies, simulateur, deces,
                                                             motif):
    """Le cadre parti à soixante-cinq ans en 1990, dont le salaire annuel moyen
    passait le plafond : sa pension, ramenée au maximum, laisse à sa veuve le taux
    de la pension calculée, menée jusqu'au décès comme elle ; mort en 2005, sous le
    maximum de l'année ; mort en 1990, ramenée au maximum, 52 % de la moitié du
    plafond de l'année."""
    sortie = saisies.simuler({
        "naissance": "1925", "liquidation": "65", "conjoint": "1930", "salaire": "5",
        "statut": "salarie_prive_cadre", "deces": deces}).dictionnaire()
    ligne, = (l for l in sortie["reversion"]["regimes"] if l["regime"] == "regime_general")
    assert ligne["ecretement_du_maximum"] > 0
    calculee = ligne["taux"] * (ligne["base"] + ligne["ecretement_du_maximum"])
    assert (ligne["motif"], ligne["montant"]) == (
        motif, pytest.approx(min(calculee, ligne["maximum"])))
    if motif == "maximum":
        plafond = simulateur.macro.plafond_securite_sociale(1990)
        assert ligne["maximum"] == pytest.approx(0.52 * 0.5 * plafond)


# -- le ménage et les revenus d'activité du survivant -----------------------------------

#: Le barème « Plafond de ressources pour la retraite de réversion » de la Cnav, au
#: 1er janvier de chaque année depuis 2005 : (année, personne seule, couple).
BAREME_DU_PLAFOND = [
    (2005, 15_828.80, 25_326.08), (2006, 16_702.40, 26_723.84),
    (2007, 17_201.60, 27_522.56), (2008, 17_555.20, 28_088.32),
    (2009, 18_116.80, 28_986.88), (2010, 18_428.80, 29_486.08),
    (2011, 18_720.00, 29_952.00), (2012, 19_177.60, 30_684.16),
    (2013, 19_614.40, 31_383.04), (2014, 19_822.40, 31_715.84),
    (2015, 19_988.80, 31_982.08), (2016, 20_113.60, 32_181.76),
    (2017, 20_300.80, 32_481.28), (2018, 20_550.40, 32_880.64),
    (2019, 20_862.40, 33_379.84), (2020, 21_112.00, 33_779.20),
    (2021, 21_320.00, 34_112.00), (2022, 21_985.60, 35_176.96),
    (2023, 23_441.60, 37_506.56), (2024, 24_232.00, 38_771.20),
    (2025, 24_710.40, 39_536.64), (2026, 25_001.60, 40_002.56),
]


@pytest.mark.parametrize("annee, seul, couple", BAREME_DU_PLAFOND)
def test_le_plafond_du_menage_est_celui_du_bareme_de_la_cnav(simulateur, annee, seul,
                                                             couple):
    """« Le plafond annuel de ressources du ménage [...] est fixé à 1,6 fois le
    plafond » d'une personne seule, 2 080 fois le SMIC horaire du 1er janvier
    (D. 353-1-1), et « Le plafond "couple" s'applique aux couples mariés, aux
    partenaires pacsés et aux concubins » (exposé de la Cnav, « Condition de
    ressources ») : le barème de la caisse, au centime, de 2005 à 2026 ;
    service-public le dit pour 2026, « 40 002,56 € si vous vivez en couple »."""
    for union, attendu in ((None, seul), ("mariage", couple), ("pacs", couple),
                           ("concubinage", couple)):
        carriere = _carriere(simulateur, 1938, 62.0, "1940", f"{annee}-03-10",
                             nouvelle_union=union)
        ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                         annee)["regime_general"]
        assert round(ligne.plafond, 2) == attendu


def test_le_menage_compte_les_ressources_du_nouveau_conjoint(simulateur):
    """Le survivant qui vit en couple : ses ressources et celles de son nouveau
    conjoint, ensemble, sous le plafond du ménage, et la réversion réduite de ce
    qui le dépasse (L. 353-1). Seul, avec les mêmes ressources, il la garde
    entière ; pacsé sans dire les ressources de l'autre, aussi (présomption
    ``ressources_du_survivant``)."""
    plafond = _plafond(simulateur, 2023)
    pensions = [("regime_general", 20000.0)]
    seul = _carriere(simulateur, 1958, 62.0, "1960", "2023-05-10", ressources=10000.0)
    ligne = _servies(simulateur, seul, pensions, 2023)["regime_general"]
    assert (ligne.montant, ligne.plafond_du_menage) == (10800.0, False)
    pacse = _carriere(simulateur, 1958, 62.0, "1960", "2023-05-10", ressources=10000.0,
                      nouvelle_union="pacs")
    ligne = _servies(simulateur, pacse, pensions, 2023)["regime_general"]
    assert (ligne.montant, ligne.plafond_du_menage) == (10800.0, True)
    menage = _carriere(simulateur, 1958, 62.0, "1960", "2023-05-10", ressources=10000.0,
                       nouvelle_union="pacs", apport=20000.0)
    ligne = _servies(simulateur, menage, pensions, 2023)["regime_general"]
    assert (ligne.motif, ligne.ressources_retenues) == ("ecretee", 30000.0)
    assert round(ligne.montant, 2) == round(1.6 * plafond - 30000.0, 2)
    # La ligne dit que son plafond est celui du ménage : la page ne le recalcule pas.
    assert ligne.plafond_du_menage is True


def test_avant_juillet_2004_le_menage_ne_compte_pas(simulateur):
    """Avant la loi du 21 août 2003, les ressources « personnelles » du seul
    survivant (R. 353-1, rédaction de 1990) : son nouveau conjoint n'y entre pas,
    et son plafond reste celui d'une personne seule."""
    carriere = _carriere(simulateur, 1935, 60.0, "1938", "1999-05-10", ressources=5000.0,
                         activite=5000.0, nouvelle_union="mariage", apport=50000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     1999)["regime_general"]
    assert (ligne.motif, ligne.ressources_retenues) == ("servie", 5000.0)
    assert (ligne.plafond, ligne.plafond_du_menage) == (_plafond(simulateur, 1999), False)


@pytest.mark.parametrize("conjoint, deces, retenues", [
    # La version de juillet 2004 : R. 353-1 n'abat rien encore.
    ("1940", "2004-09-10", 15000.0),
    # Le décret n° 2004-1447, publié le 30 décembre 2004 : 70 % du salaire.
    ("1940", "2005-02-10", 10500.0),
    # Cinquante-deux ans à la date d'effet, en 2006 : le salaire entier.
    ("1953-06", "2006-03-10", 15000.0),
    ("1960", "2023-05-10", 10500.0),
])
def test_les_revenus_d_activite_sont_abattus_a_cinquante_cinq_ans(simulateur, conjoint,
                                                                  deces, retenues):
    """« Les revenus d'activité du conjoint survivant font l'objet d'un
    abattement de 30 % s'il est âgé de 55 ans ou plus » (R. 353-1, depuis le 30
    décembre 2004), à la date d'effet, « quel que soit l'âge atteint au moment
    où ces revenus ont été perçus » (circulaire Cnav n° 2006-37, § 7)."""
    carriere = _carriere(simulateur, 1938, 62.0, conjoint, deces, ressources=15000.0,
                         activite=15000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     int(deces[:4]))["regime_general"]
    assert ligne.ressources_retenues == retenues


def test_la_majoration_de_11_1_pour_cent_ne_compte_pas_les_revenus_d_activite(simulateur):
    """L. 353-6 ne compte que les « retraites personnelles et de réversion » :
    les 7 200 € d'un salaire laissent la majoration entière, quand 7 200 € de
    retraite la réduisaient de ce qui dépasse le plafond."""
    carriere = _carriere(simulateur, 1950, 62.0, "1953-01-15", "2023-05-10",
                         ressources=7200.0, activite=7200.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)], 2023,
                     {"regime_general": 160})["regime_general"]
    assert round(ligne.majoration_petites_retraites, 2) == round(0.111 * 3701.38, 2)


# -- la fonction publique -----------------------------------------------------------

@pytest.mark.parametrize("mariage, deces, servie", [
    ("2013-05", "2015-02-10", False),
    ("2009-12", "2015-02-10", True),
    ("2013-05", "2017-06-10", True),
])
def test_l_anteriorite_du_mariage_de_la_fonction_publique(
        simulateur, mariage, deces, servie):
    """L. 39 : deux ans de services depuis le mariage, ou quatre ans de
    mariage. Marié après son départ, en 2012, le fonctionnaire mort vingt et
    un mois plus tard n'ouvre rien ; marié deux ans avant, tout ; marié quatre
    ans avant sa mort, tout."""
    carriere = _carriere(simulateur, 1950, 62.0, "1960", deces, mariage=mariage)
    ligne, = _lignes(simulateur, carriere, [("fonction_publique_etat", 30000.0)],
                     int(deces[:4]))
    assert ligne[2:4] == ((15000.0, "servie") if servie else (0.0, "mariage"))


@pytest.mark.parametrize("mariage, deces, enfants, attendu", [
    ("1955-06", "1960-03-10", 0, (0.0, "mariage", "loi_de_1948", "1960-04-01")),
    ("1957-06", "1960-03-10", 1, (0.0, "mariage", "loi_de_1948", "1960-04-01")),
    ("1955-06", "1960-03-10", 1, (15000.0, "servie", "loi_de_1948", "1960-04-01")),
    ("1954-06", "1960-03-10", 1, (15000.0, "servie", "loi_de_1948", "1960-04-01")),
    ("1952-12", "1960-03-10", 0, (15000.0, "servie", "loi_de_1948", "1960-04-01")),
    ("1953-06", "1960-03-10", 0, (15000.0, "servie", "loi_de_1948", "1965-02-01")),
    ("1960-06", "1964-11-20", 0, (0.0, "mariage", "loi_de_1948", "1964-12-01")),
    ("1960-06", "1964-12-20", 0, (15000.0, "servie", "code_de_1964", "1965-01-01")),
    ("1964-06", "1966-03-10", 1, (15000.0, "servie", "code_de_1964", "1966-04-01")),
])
def test_la_condition_de_mariage_de_la_loi_de_1948(
        simulateur, mariage, deces, enfants, attendu):
    """Loi n° 48-1450, article 32, III : le mariage contracté deux ans au moins
    avant la cessation d'activité du mari, « sauf si un ou plusieurs enfants
    sont issus du mariage antérieur à ladite cessation » ; article 36, I : à
    défaut, six ans de mariage, la jouissance « éventuellement différée
    jusqu'à l'époque où la veuve atteindra l'âge de cinquante-cinq ans », ou
    trois ans s'il en est issu un enfant, la jouissance immédiate. Le code de
    1964, pour les décès depuis le 1er décembre 1964, ramène ces durées à
    quatre ans, et à l'enfant seul (L. 39). Parti en février 1955, marié en
    juin, mort en mars 1960 : rien sans enfant (quatre ans neuf mois) ; avec
    un enfant, trois ans suffisent, deux ans neuf mois non ; marié huit mois
    avant le départ avec un enfant, ou deux ans avant, la moitié ; marié
    vingt mois avant, six ans neuf mois au décès, la veuve née en 1910 attend
    ses cinquante-cinq ans. Mort fin novembre 1964 après quatre ans cinq mois
    de mariage, rien ; fin décembre, la moitié ; en 1966, un enfant suffit."""
    carriere = _carriere(simulateur, 1895, 60.0, "1910", deces, mariage=mariage,
                         enfants=enfants)
    ligne, = _lignes(simulateur, carriere, [("fonction_publique_etat", 30000.0)],
                     int(deces[:4]))
    assert ligne[2:6] == attendu


@pytest.mark.parametrize("mariage, deces, enfants, union, attendu", [
    # Parti en février 1940, marié en juin 1940, mort en mars 1947 : six ans
    # neuf mois de mariage, que la loi de 1924 ne compte pas.
    ("1940-06", "1947-03-10", 0, None, (0.0, "mariage", "loi_de_1924", "1947-04-01")),
    # Un enfant ne lève la condition que d'un mariage antérieur à la cessation :
    # marié en juin 1940, après elle, rien.
    ("1940-06", "1947-03-10", 1, None, (0.0, "mariage", "loi_de_1924", "1947-04-01")),
    # Marié en juin 1939, huit mois avant la cessation, avec un enfant : la moitié.
    ("1939-06", "1947-03-10", 1, None, (15000.0, "servie", "loi_de_1924", "1947-04-01")),
    # Marié en 1937, deux ans avant la cessation : la moitié, et la veuve
    # remariée en 1950 la garde (article 27).
    ("1937-12", "1947-03-10", 0, "mariage", (15000.0, "servie", "loi_de_1924", "1947-04-01")),
])
def test_la_reversion_de_la_loi_de_1924(simulateur, mariage, deces, enfants, union, attendu):
    """Loi du 14 avril 1924, article 23 (JO du 15 avril 1924, p. 3497) : « Les
    veuves des fonctionnaires et employés civils ont droit à une pension égale
    à 50 p. 100 de la retraite d'ancienneté ou d'invalidité obtenue par leur
    mari », « que le mariage ait été contracté deux ans avant la cessation de
    l'activité, à moins qu'il existe un ou plusieurs enfants issus du mariage
    antérieur à cette cessation ». Ni les six ans, ni les trois ans de mariage
    de l'article 36 de la loi de 1948. Article 27 : « Si la veuve se remarie,
    elle peut, à l'expiration de l'année qui suit son nouveau mariage,
    renoncer à sa pension » contre trois annuités : le remariage ne l'éteint
    pas."""
    carriere = _carriere(simulateur, 1880, 60.0, "1890", deces, mariage=mariage,
                         enfants=enfants, nouvelle_union=union,
                         union_depuis="1950-05-01" if union else None)
    ligne, = _lignes(simulateur, carriere, [("fonction_publique_etat", 30000.0)],
                     int(deces[:4]))
    assert ligne[2:6] == attendu


@pytest.mark.parametrize("union, depuis, jusqua, gel, leve", [
    # Remariée en mai 1962, toujours mariée : figée pour de bon.
    ("mariage", "1962-05-01", None, "1962-05-01", None),
    # En concubinage de 1961 à juin 1963 : la loi de 1964 lui rend sa pension
    # entière à sa date d'effet, le 1er décembre 1964 (article 10).
    ("concubinage", "1961-02-01", "1963-06-15", "1961-02-01", "1964-12-01"),
    # Le nouveau mariage dissous en septembre 1975 : entière de ce jour.
    ("mariage", "1962-05-01", "1975-09-20", "1962-05-01", "1975-09-20"),
])
def test_la_veuve_remariee_de_la_loi_de_1948_garde_sa_pension_figee(
        simulateur, union, depuis, jusqua, gel, leve):
    """Loi n° 48-1450, article 32, X (JO du 21 septembre 1948, p. 9303) : « Les
    veuves remariées ou vivant en état de concubinage notoire percevront, sans
    augmentation de taux, les émoluments dont elles bénéficiaient antérieurement
    à leur nouvel état. » Loi n° 64-1339, article 10 : elles « recouvreront
    l'intégralité de leur allocation ou de leur pension à compter de la date,
    soit de la dissolution du nouveau mariage, par décès ou divorce, soit de la
    cessation du concubinage ou, si ces circonstances sont déjà intervenues, à
    compter de la date d'effet de la présente loi » (le 1er décembre 1964).
    Marié deux ans avant son départ de 1955, mort en mars 1960 : sa veuve garde
    la moitié de sa pension, que son nouvel état fige ; le code de 1964 seul
    l'éteint (L. 46)."""
    carriere = _carriere(simulateur, 1895, 60.0, "1910", "1960-03-10", mariage="1952-12",
                         nouvelle_union=union, union_depuis=depuis, union_fin=jusqua)
    resultat = reversion(simulateur.scenario_actuel,
                         [("fonction_publique_etat", 30000.0, HAUTE)], carriere, 1960)
    ligne, = resultat.regimes
    assert (round(ligne.montant, 2), ligne.motif, ligne.version) == (15000.0, "servie",
                                                                      "loi_de_1948")
    assert (ligne.fin, ligne.gel, ligne.gel_leve) == (None, gel, leve)


@pytest.mark.parametrize("jusqua", ["1963-09-01", "1970-06-15"])
def test_le_gel_leve_avant_la_jouissance_differee_ne_fige_rien(simulateur, jusqua):
    """Veuve née en 1925, mariée six ans sans enfant : sa jouissance est
    différée à ses cinquante-cinq ans (article 36, I), en février 1980. Son
    union nouvelle, close avant, et le gel levé avant cette date (au plus tôt
    le 1er décembre 1964, loi n° 64-1339, article 10), ne la fige pas."""
    carriere = _carriere(simulateur, 1900, 55.0, "1925", "1962-03-10", mariage="1954-06",
                         nouvelle_union="mariage", union_depuis="1963-05-01",
                         union_fin=jusqua)
    ligne, = reversion(simulateur.scenario_actuel,
                       [("fonction_publique_etat", 30000.0, HAUTE)], carriere, 1962).regimes
    assert (ligne.version, ligne.date_effet, ligne.gel, ligne.gel_leve) == (
        "loi_de_1948", "1980-02-01", None, None)


def test_la_veuve_de_la_loi_de_1924_remariee_n_est_pas_figee(simulateur):
    """Loi du 14 avril 1924, article 27 : la veuve remariée « peut » renoncer à
    sa pension ; aucun texte lu ne la fige. La loi de 1948 ne vaut que pour les
    droits ouverts après elle (article 64)."""
    carriere = _carriere(simulateur, 1880, 60.0, "1890", "1947-03-10", mariage="1937-12",
                         nouvelle_union="mariage", union_depuis="1950-05-01")
    ligne, = reversion(simulateur.scenario_actuel,
                       [("fonction_publique_etat", 30000.0, HAUTE)], carriere, 1947).regimes
    assert (ligne.version, ligne.gel) == ("loi_de_1924", None)


@pytest.mark.parametrize("mariage, deces, version, servie", [
    ("2013-05", "2015-02-10", "conjoints_2006", False),
    ("2009-12", "2015-02-10", "conjoints_2006", True),
    ("2013-05", "2017-06-10", "conjoints_2006", True),
    ("2003-05", "2005-02-10", "veuves_1990", False),
    ("1999-12", "2005-02-10", "veuves_1990", True),
])
def test_la_crpcen_reverse_la_moitie_sous_la_condition_de_mariage(
        simulateur, mariage, deces, version, servie):
    """Décret n° 90-1215, article 113 : la moitié de la pension, sans âge ni
    ressources, sous la condition de L. 39 depuis le 5 mai 2006 ; avant, à la
    veuve d'un pensionné, aux mêmes conditions de mariage. La caisse n'avait
    pas de réversion."""
    carriere = _carriere(simulateur, 1940 if deces < "2006" else 1950, 62.0, "1945"
                         if deces < "2006" else "1960", deces, mariage=mariage)
    ligne, = _lignes(simulateur, carriere, [("crpcen", 20000.0)], int(deces[:4]))
    assert ligne[0] == "crpcen" and ligne[4] == version
    assert ligne[2:4] == ((10000.0, "servie") if servie else (0.0, "mariage"))


def test_le_fspoeie_reverse_la_moitie_comme_le_simulateur_d_info_retraite(simulateur):
    """Décret n° 2004-1056, article 25, I : « Les conjoints ont droit à une
    pension égale à 50 % de la pension obtenue par l'intéressé », sans âge ni
    ressources. Le simulateur de réversion d'info-retraite, le 21 novembre
    2026 : un ouvrier de l'État qui touchait 1 800 euros par mois, marié
    depuis plus de cinq ans, sans enfant commun, laisse à sa veuve 900 euros
    par mois du FSPOEIE."""
    carriere = _carriere(simulateur, 1955, 62.0, "1958", "2026-10-10", mariage="2015-06")
    ligne, = _lignes(simulateur, carriere, [("fspoeie", 12 * 1800.0)], 2026)
    assert ligne[:5] == ("fspoeie", 0.50, 12 * 900.0, "servie", "conjoints_2004")


@pytest.mark.parametrize("mariage, deces, version, servie", [
    # Marié après le départ (2017), mort vingt et un mois plus tard : rien
    # (article 26, I, 1°, et III, 2°).
    ("2018-05", "2020-02-10", "conjoints_2004", False),
    # Marié deux ans avant la radiation des contrôles : la moitié.
    ("2014-12", "2020-02-10", "conjoints_2004", True),
    # Quatre ans de mariage au décès : la moitié.
    ("2018-05", "2022-06-10", "conjoints_2004", True),
    # Avant 2004, la veuve, aux mêmes conditions (décret n° 65-836, article 16).
    ("2001-05", "2003-02-10", "veuves_1979", False),
    ("1997-12", "2003-02-10", "veuves_1979", True),
])
def test_le_fspoeie_reverse_sous_la_condition_de_mariage_de_l_article_26(
        simulateur, mariage, deces, version, servie):
    """Décret n° 2004-1056, article 26 ; avant 2004, décret n° 65-836,
    article 16, III et IV : deux ans de services depuis le mariage, sauf
    enfant, ou quatre ans de mariage."""
    carriere = _carriere(simulateur, 1955 if deces > "2004" else 1939, 62.0,
                         "1958" if deces > "2004" else "1942", deces, mariage=mariage)
    ligne, = _lignes(simulateur, carriere, [("fspoeie", 20000.0)], int(deces[:4]))
    assert ligne[0] == "fspoeie" and ligne[4] == version
    assert ligne[2:4] == ((10000.0, "servie") if servie else (0.0, "mariage"))


@pytest.mark.parametrize("deces, remariage, part, version", [
    # Sous le texte de 1965, la veuve et l'ex-épouse se partagent la pension
    # par moitié, quelle que soit la durée des mariages (article 19, II).
    ("1966-06-10", None, 0.5, "avant_1979"),
    # L'ex-épouse remariée avant le décès n'a rien : tout à la veuve.
    ("1966-06-10", "1960-01", 1.0, "avant_1979"),
    # Depuis 1979, le prorata des mariages : 288 mois sur 288 + 300.
    ("1980-06-10", None, 288 / 588, "veuves_1979"),
])
def test_le_fspoeie_partage_par_moitie_avec_l_ex_epouse_avant_1979(
        simulateur, deces, remariage, part, version):
    """Décret n° 65-836 dans sa rédaction de 1965 (Journal officiel du 2
    octobre 1965, p. 8750), article 19, II : « Lorsque, au décès du mari, il
    existe une veuve ayant droit à la pension [...] et une femme divorcée à son
    profit exclusif, la pension est divisée en parts égales entre la veuve et
    la femme divorcée, sauf renonciation volontaire de cette dernière ou
    remariage de sa part avant le décès de son premier mari. » Une pension de
    20 000 : 10 000 de réversion, 5 000 à la veuve. Ouvrier parti en 1960,
    marié en 1956 ; l'ex-épouse, mariée de 1925 à 1950."""
    carriere = _carriere(simulateur, 1900, 60.0, "1915", deces, mariage="1956-06",
                         ex_conjoints=({"naissance": "1902", "mariage": "1925-06",
                                        "divorce": "1950-06", "remariage": remariage},))
    ligne, = reversion(simulateur.scenario_actuel, [("fspoeie", 20000.0, HAUTE)],
                       carriere, int(deces[:4])).regimes
    assert (ligne.version, ligne.motif) == (version, "servie")
    assert ligne.part == pytest.approx(part)
    assert ligne.montant == pytest.approx(0.50 * 20000.0 * part)


#: La femme divorcée d'un fonctionnaire, mariée de juin 1905 à juin 1930 (loi
#: de 1924), ou de juin 1925 à juin 1950 (loi de 1948, code de 1964).
_DIVORCEE_1924 = {"naissance": "1883", "mariage": "1905-06", "divorce": "1930-06"}
_DIVORCEE_1948 = {"naissance": "1902", "mariage": "1925-06", "divorce": "1950-06"}


@pytest.mark.parametrize("naissance, conjoint, mariage, deces, ex, part, version", [
    # Loi de 1924 : la veuve et la femme divorcée à son profit se partagent la
    # pension par moitié (article 26), quelle que soit la durée des mariages.
    # La saisie qui ne dit pas en faveur de qui le divorce a été prononcé : à son
    # profit, présumé, comme aux ouvriers de l'État.
    (1880, "1890", "1937-12", "1947-03-10", _DIVORCEE_1924, 0.5, "loi_de_1924"),
    (1880, "1890", "1937-12", "1947-03-10", {**_DIVORCEE_1924, "divorce_a_son_profit": True},
     0.5, "loi_de_1924"),
    # Prononcé contre elle, ou aux torts partagés : rien (article 26, premier alinéa).
    (1880, "1890", "1937-12", "1947-03-10", {**_DIVORCEE_1924, "divorce_a_son_profit": False},
     1.0, "loi_de_1924"),
    # Un divorce antérieur à la loi : rien (« en cas de divorce postérieur à la
    # présente loi »).
    (1880, "1890", "1937-12", "1947-03-10", {**_DIVORCEE_1924, "divorce": "1920-06"},
     1.0, "loi_de_1924"),
    # Remariée avant le décès : la loi de 1924 ne lui retire rien.
    (1880, "1890", "1937-12", "1947-03-10", {**_DIVORCEE_1924, "remariage": "1935-01"},
     0.5, "loi_de_1924"),
    # Loi de 1948 : au prorata de la durée des mariages (article 35, III), 87
    # mois (décembre 1952 à mars 1960) contre 300.
    (1895, "1910", "1952-12", "1960-03-10", _DIVORCEE_1948, 87 / 387, "loi_de_1948"),
    # Remariée avant le décès : elle perd son droit (article 35, II).
    (1895, "1910", "1952-12", "1960-03-10", {**_DIVORCEE_1948, "remariage": "1955-01"},
     1.0, "loi_de_1948"),
    # Le divorce qui n'est pas prononcé à son profit exclusif : rien (article 35, I).
    (1895, "1910", "1952-12", "1960-03-10", {**_DIVORCEE_1948, "divorce_a_son_profit": False},
     1.0, "loi_de_1948"),
    # Code de 1964 : par parts égales (L. 45), sauf remariage avant le décès.
    (1900, "1915", "1956-06", "1966-06-10", _DIVORCEE_1948, 0.5, "code_de_1964"),
    (1900, "1915", "1956-06", "1966-06-10", {**_DIVORCEE_1948, "remariage": "1960-01"},
     1.0, "code_de_1964"),
    (1900, "1915", "1956-06", "1966-06-10", {**_DIVORCEE_1948, "divorce_a_son_profit": False},
     1.0, "code_de_1964"),
    # Depuis la loi de décembre 1966 : au prorata de la durée des mariages, la
    # veuve gardant au moins la moitié. Mort en juin 1968 : 144 mois contre 300,
    # la veuve garde la moitié ; mariée en 1940, 336 mois contre 204 de
    # l'ex-épouse (1922-1939), 336/540.
    (1900, "1915", "1956-06", "1968-06-10", _DIVORCEE_1948, 0.5, "partage_1967"),
    (1900, "1915", "1940-06", "1968-06-10",
     {"naissance": "1902", "mariage": "1922-06", "divorce": "1939-06"}, 336 / 540,
     "partage_1967"),
])
def test_la_divorcee_a_son_profit_partage_la_reversion_du_fonctionnaire(
        simulateur, naissance, conjoint, mariage, deces, ex, part, version):
    """Loi du 14 avril 1924, article 26 (JO du 15 avril 1924, p. 3497) : « En
    cas de divorce postérieur à la présente loi et prononcé au profit de la
    femme, celle-ci aura droit [...] à la pension définie à l'article 23. En cas
    de remariage du mari, si celui-ci a laissé une veuve ayant droit à pension,
    cette pension sera, le cas échéant, partagée par moitié entre la veuve et la
    femme divorcée. » Loi n° 48-1450, article 35 (JO du 21 septembre 1948,
    p. 9303) : « En cas de divorce prononcé au profit exclusif de la femme,
    celle-ci a droit [...] à la pension définie à l'article 32, paragraphe I » ;
    « La femme divorcée qui s'est remariée avant le décès de son premier mari
    perd son droit à pension » ; la pension « est répartie entre la veuve et la
    femme divorcée [...] au prorata de la durée totale des années de mariage ».
    Code de 1964 (JO du 30 décembre 1964, p. 11841-11842), L. 44 et L. 45 : la
    divorcée à son profit exclusif, non remariée avant le décès ; « la pension
    est divisée en parts égales entre la veuve et la femme divorcée ». La loi
    adoptée le 21 décembre 1966 (Sénat, texte définitif n° 92, 1966-1967) récrit
    L. 45 : la pension « est répartie entre la veuve et la femme divorcée au
    prorata de la durée totale des années de mariage, sans que toutefois la part
    de la veuve puisse être inférieure à la moitié ». Une pension de 30 000 :
    15 000 de réversion, partagés."""
    carriere = _carriere(simulateur, naissance, 60.0, conjoint, deces, mariage=mariage,
                         ex_conjoints=(ex,))
    ligne, = reversion(simulateur.scenario_actuel,
                       [("fonction_publique_etat", 30000.0, HAUTE)], carriere,
                       int(deces[:4])).regimes
    assert (ligne.version, ligne.motif) == (version, "servie")
    assert ligne.part == pytest.approx(part)
    assert ligne.montant == pytest.approx(15000.0 * part)


@pytest.mark.parametrize("profit, part", [(None, 0.5), (False, 1.0)])
def test_le_fspoeie_lit_en_faveur_de_qui_le_divorce_a_ete_prononce(simulateur, profit, part):
    """Décret n° 65-836, article 19 (JO du 2 octobre 1965) : seule la femme
    divorcée « à son profit exclusif » partage la pension de l'ouvrier ; la
    saisie qui le dit autrement l'en écarte."""
    ex = {"naissance": "1902", "mariage": "1925-06", "divorce": "1950-06"}
    if profit is not None:
        ex["divorce_a_son_profit"] = profit
    carriere = _carriere(simulateur, 1900, 60.0, "1915", "1966-06-10", mariage="1956-06",
                         ex_conjoints=(ex,))
    ligne, = reversion(simulateur.scenario_actuel, [("fspoeie", 20000.0, HAUTE)],
                       carriere, 1966).regimes
    assert ligne.part == pytest.approx(part)


@pytest.mark.parametrize("mariage, deces, servie", [
    # Marié avant le départ, en 2012 : aucune condition.
    ("2009-12", "2013-02-10", True),
    # Marié après, et mort moins de deux ans plus tard : rien.
    ("2013-05", "2014-02-10", False),
    # Deux ans de mariage au décès : la moitié.
    ("2013-05", "2015-06-10", True),
])
def test_les_ieg_reversent_la_moitie_sous_la_condition_de_l_article_24(
        simulateur, mariage, deces, servie):
    """Annexe 3 au statut national des IEG, articles 22 à 24 : la moitié de
    la pension, sans âge ni ressources, et 4 % de plus à qui n'a pas de
    ressources ; le mariage contracté après la liquidation doit avoir duré
    deux ans au décès, sauf enfant de l'union. Le régime n'avait pas de
    réversion."""
    carriere = _carriere(simulateur, 1950, 62.0, "1960", deces, mariage=mariage)
    ligne, = _lignes(simulateur, carriere, [("ieg", 30000.0)], int(deces[:4]))
    assert (ligne[0], ligne[4]) == ("ieg", "conjoints_2008" if deces < "2013-04" else "conjoints_2013")
    assert ligne[2:4] == ((15000.0 + 1200.0, "servie") if servie else (0.0, "mariage"))


def test_avant_2008_la_veuve_des_ieg_a_la_moitie_de_la_pension(simulateur):
    """Annexe 3 de 1946, article 6 : « sa veuve a droit à une prestation pension
    dite de réversibilité égale à 50 % de la prestation pension », que le modèle
    lit majoration pour enfants comprise."""
    carriere = _carriere(simulateur, 1922, 57.0, "1924", "1987-05-10")
    ligne, = reversion(simulateur.scenario_actuel, [("ieg", 10000.0, HAUTE)], carriere,
                       1987, majorations={"ieg": 1000.0}).regimes
    assert (ligne.version, ligne.date_effet) == ("veuves_1946", "1987-07-01")
    assert (ligne.montant, ligne.majoration) == (5000.0 + 500.0, 500.0)


@pytest.mark.parametrize("deces, version, effet", [
    # « payées par trimestre d'avance (1er janvier, 1er avril, 1er juillet, 1er octobre) et [...] acquises aux
    # ayants droit en cas de décès du pensionné en cours de trimestre » (1946, article 7).
    ("1987-04-01", "veuves_1946", "1987-07-01"),
    ("2008-05-20", "veuves_1946", "2008-07-01"),
    ("2008-06-30", "veuves_1946", "2008-07-01"),
    # « soit le premier jour du trimestre suivant le décès de l'ouvrant droit pour les agents titulaires d'une
    # pension vieillesse ou d'une pension d'invalidité » (article 22, I, de juillet 2008 à mars 2013).
    ("2008-07-01", "conjoints_2008", "2008-10-01"),
    ("2011-11-30", "conjoints_2008", "2012-01-01"),
    ("2013-01-15", "conjoints_2008", "2013-04-01"),
    ("2013-03-31", "conjoints_2008", "2013-04-01"),
    # « le premier jour du mois suivant le décès », depuis le 1er avril 2013.
    ("2013-04-15", "conjoints_2013", "2013-05-01"),
    ("2026-01-02", "conjoints_2013", "2026-02-01"),
])
def test_jusqu_en_mars_2013_le_conjoint_d_un_retraite_des_ieg_attend_le_trimestre(
        simulateur, deces, version, effet):
    """Annexe 3 au statut national, article 22, I : la pension du retraité était payée au trimestre, d'avance, et
    restait acquise à sa mort ; la réversion commence quand il finit."""
    carriere = _carriere(simulateur, 1925, 57.0, "1927", deces, mariage="1950-06")
    ligne, = _lignes(simulateur, carriere, [("ieg", 10000.0)], int(deces[:4]))
    assert ligne[4:] == (version, effet)


@pytest.mark.parametrize("deces, effet", [
    ("2007-05-10", "2007-06-01"), ("2010-05-10", "2010-06-01"), ("2014-05-10", "2014-06-01")])
def test_la_reversion_d_un_agent_des_ieg_en_activite_commence_le_mois_suivant(simulateur, deces, effet):
    """« soit le premier jour du mois suivant le décès pour les agents en activité » (article 22, I)."""
    carriere = _carriere(simulateur, 1960, 62.0, "1962", deces, mariage="1985-06")
    ligne, = reversion(simulateur.scenario_actuel, [("ieg", 10000.0, HAUTE)], carriere, int(deces[:4]),
                       avant_le_depart=True).regimes
    assert ligne.date_effet == effet


@pytest.mark.parametrize("emploi, deces, effet", [
    ("agent_ieg", "2010-05-10", "2010-07-01"),
    ("agent_ieg", "2014-05-10", "2014-06-01"),
    # L'invalidité d'un salarié du privé n'est pas payée par la branche, qu'il a quittée.
    ("salarie_prive_non_cadre", "2010-05-10", "2010-06-01"),
])
def test_la_reversion_d_un_invalide_des_ieg_attend_aussi_le_trimestre(simulateur, emploi, deces, effet):
    """« ou d'une pension d'invalidité » (article 22, I) : l'agent mis en invalidité en 2006 la touchait par
    trimestre d'avance."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=3, jour_naissance=15, sexe="H", age_liquidation=62.0,
        macro=simulateur.macro, deces=deces, metiers=[Metier("agent_ieg", 20.0, 1.0), Metier(emploi, 40.0, 1.0)],
        interruptions=dict.fromkeys(range(2006, int(deces[:4]) + 1), "invalidite"),
        conjoint={"naissance": "1962-06-15", "sexe": "F", "mariage": "1985-06-14"})
    ligne, = reversion(simulateur.scenario_actuel, [("ieg", 10000.0, HAUTE)], carriere, int(deces[:4]),
                       avant_le_depart=True).regimes
    assert ligne.date_effet == effet


@pytest.mark.parametrize("naissance, depart, demandes, deces, effet", [
    # Atteint par la limite d'âge, il a sa pension de la branche en mars 2002, et en mars 2007, avant le départ
    # qu'il déclare.
    (1947, 62.0, None, "2005-05-10", "2005-07-01"),
    (1952, 62.0, None, "2011-08-10", "2011-10-01"),
    # Parti en février 2010, il n'a demandé celle de la branche que pour février 2012.
    (1950, 60.0, {"ieg": 62.0}, "2011-05-10", "2011-06-01"),
])
def test_le_trimestre_est_celui_de_qui_touchait_deja_sa_pension_des_ieg(
        simulateur, naissance, depart, demandes, deces, effet):
    """« pour les agents titulaires d'une pension vieillesse » (article 22, I) : c'est la pension de la branche qui
    compte, servie ou non au décès, et non le départ que la personne déclare."""
    metiers = [Metier("agent_ieg", 22.0, 1.0)]
    if demandes:
        metiers.append(Metier("salarie_prive_non_cadre", 50.0, 1.0))
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=2, jour_naissance=10, sexe="H", age_liquidation=depart,
        macro=simulateur.macro, deces=deces, metiers=metiers, demandes_de_pension=demandes,
        conjoint={"naissance": f"{naissance + 2}-06-15", "sexe": "F", "mariage": f"{naissance + 25}-06-14"})
    echeancier = facade.Echeancier(simulateur)
    echeancier.parcourir(carriere)
    assert {r.regime: r.date_effet for r in echeancier.reversion.regimes}["ieg"] == effet


@pytest.mark.parametrize("deces, version, motif", [
    ("2008-06-10", "veuves_1946", "servie"), ("2008-07-10", "conjoints_2008", "mariage")])
def test_la_veuve_des_ieg_a_le_droit_du_jour_du_deces(simulateur, deces, version, motif):
    """Mariée un an avant la mort d'un retraité : l'annexe de 1946 ne demande aucune durée, celle du 1er juillet
    2008, deux ans. La seconde ne remonte avant cette date que pour les veufs d'agentes (article 22, I)."""
    carriere = _carriere(simulateur, 1940, 57.0, "1950", deces, mariage="2007-06")
    ligne, = reversion(simulateur.scenario_actuel, [("ieg", 10000.0, HAUTE)], carriere, 2008).regimes
    assert (ligne.version, ligne.motif) == (version, motif)


@pytest.mark.parametrize("deces, fin", [("1987-05-10", "1995-04-01"), ("2010-05-10", "2015-04-01")])
def test_le_remariage_retire_la_reversion_des_ieg(simulateur, deces, fin):
    """« En cas de remariage, la veuve perd tout droit à la prestation pension susvisée » (annexe 3 de 1946,
    article 6) ; depuis 2008, il « suspend » ses droits (article 25)."""
    carriere = _carriere(simulateur, 1922, 57.0, "1924", deces, mariage="1950-06", nouvelle_union="mariage",
                         union_depuis=f"{int(fin[:4])}-03")
    ligne, = reversion(simulateur.scenario_actuel, [("ieg", 10000.0, HAUTE)], carriere, int(deces[:4])).regimes
    assert (ligne.motif, ligne.fin) == ("servie", fin)


@pytest.mark.parametrize("deces, version, effet", [
    ("1999-05-10", "conjoints_2008", "2008-07-01"),
    ("2008-05-10", "conjoints_2008", "2008-07-01"),
    ("2009-05-10", "conjoints_2008", "2009-07-01"),
])
def test_le_veuf_d_une_agente_des_ieg_attend_juillet_2008(simulateur, deces, version, effet):
    """L'annexe de 1946 ne servait que « sa veuve » ; celle de 2008 est « applicable[...] aux conjoints [...]
    d'agents féminins décédés avant le 1er juillet 2008 s'ils en font la demande » (article 22, I)."""
    carriere = _carriere(simulateur, 1930, 57.0, "1928", deces, mariage="1955-06", sexe="F", sexe_conjoint="H")
    ligne, = reversion(simulateur.scenario_actuel, [("ieg", 10000.0, HAUTE)], carriere, int(deces[:4])).regimes
    assert (ligne.version, ligne.date_effet, ligne.motif) == (version, effet, "servie")


def test_les_ieg_reversent_la_majoration_pour_enfants_a_moitie(simulateur):
    """« la moitié, majoration pour enfant comprise » (article 22, I) ; le
    complément de 4 % se compte sur la pension seule (article 23)."""
    carriere = _carriere(simulateur, 1950, 62.0, "1960", "2015-06-10", mariage="2009-12")
    resultat = reversion(simulateur.scenario_actuel, [("ieg", 30000.0, HAUTE)], carriere,
                         2015, majorations={"ieg": 3000.0})
    ligne, = resultat.regimes
    assert (ligne.montant, ligne.majoration, ligne.prestation_complementaire) == (
        15000.0 + 1500.0 + 1200.0, 1500.0, 1200.0)


# -- la SNCF -------------------------------------------------------------------------

@pytest.mark.parametrize("naissance, mariage, deces, naissances, version, servie", [
    # Deux ans de mariage le jour de la cessation des fonctions, au départ de
    # février 2012 : la moitié.
    (1950, "2009-12", "2013-02-10", (), "trimestre_2010", True),
    # Vingt mois au départ, deux ans et huit mois au décès : rien.
    (1950, "2010-06", "2013-02-10", (), "trimestre_2010", False),
    # Quatre ans de mariage au décès : la moitié.
    (1950, "2010-06", "2014-07-10", (), "trimestre_2010", True),
    # Marié après le départ, un enfant né du mariage : deux ans de mariage au
    # décès suffisent, vingt et un mois non — L. 39 servirait les deux.
    (1950, "2013-05", "2015-06-10", ("2014-03-01",), "trimestre_2010", True),
    (1950, "2013-05", "2015-02-10", ("2014-03-01",), "trimestre_2010", False),
    # Un enfant né avant la cessation des fonctions lève la condition : cinq
    # mois de mariage au départ, onze au décès.
    (1950, "2011-09", "2012-08-10", ("1995-03-01",), "trimestre_2010", True),
    # Avant le 1er juillet 2008, le règlement de retraites, que l'index ne
    # porte pas : la fiche lui prête la règle de 2008.
    (1940, "1999-12", "2005-02-10", (), "avant_2008", True),
])
def test_la_sncf_reverse_la_moitie_sous_la_condition_de_l_article_19(
        simulateur, naissance, mariage, deces, naissances, version, servie):
    """Décret n° 2008-639, articles 18 et 19, I : la moitié de la pension, sans
    âge ni ressources, au conjoint marié deux ans le jour de la cessation des
    fonctions, ou quatre ans au décès, deux s'il existe un enfant issu du
    mariage ; sans durée, quand un enfant est né avant la cessation. Le régime
    n'avait pas de réversion."""
    carriere = _carriere(simulateur, naissance, 62.0, str(naissance + 10), deces,
                         mariage=mariage, enfants=len(naissances), naissances=naissances)
    ligne, = _lignes(simulateur, carriere, [("sncf", 30000.0)], int(deces[:4]))
    assert (ligne[0], ligne[4]) == ("sncf", version)
    assert ligne[2:4] == ((15000.0, "servie") if servie else (0.0, "mariage"))


@pytest.mark.parametrize("deces, version, effet", [
    ("2005-02-10", "avant_2008", "2005-04-01"),
    ("2010-05-10", "trimestre_2010", "2010-07-01"),
    ("2012-02-10", "trimestre_2010", "2012-04-01"),
    ("2015-10-10", "conjoints_2008", "2016-01-01"),
    # « A compter du 1er janvier 2016, les pensions ne seront plus versées par trimestre d'avance mais par mois
    # d'avance » (décret n° 2015-539).
    ("2016-01-10", "conjoints_2008", "2016-02-01"),
])
def test_jusqu_en_2015_le_conjoint_d_un_retraite_de_la_sncf_attend_le_trimestre(
        simulateur, deces, version, effet):
    """Décret n° 2008-639, article 22 : « Dans le cas où un retraité a touché d'avance sa pension, le point de
    départ de la pension de réversion [...] est fixé au terme de la période déjà rémunérée » ; l'article 24 la dit
    payable « d'avance, par quarts, au premier jour ouvrable de chaque trimestre civil »."""
    carriere = _carriere(simulateur, 1940, 62.0, "1945", deces, mariage="1999-12")
    ligne, = _lignes(simulateur, carriere, [("sncf", 30000.0)], int(deces[:4]))
    assert ligne[4:] == (version, effet)


def test_la_reversion_d_un_cheminot_en_activite_commence_le_mois_suivant(simulateur):
    """Il n'a rien touché d'avance : « Dans les autres cas, la pension de réversion [...] commence[...] à courir le
    lendemain du décès » (article 22), que le modèle arrondit au mois."""
    carriere = _carriere(simulateur, 1960, 62.0, "1962", "2010-05-10", mariage="1985-06")
    ligne, = reversion(simulateur.scenario_actuel, [("sncf", 30000.0, HAUTE)], carriere, 2010,
                       avant_le_depart=True).regimes
    assert ligne.date_effet == "2010-06-01"


def test_la_sncf_majore_la_reversion_comme_la_pension(simulateur):
    """« Les pensions de conjoints ou d'ex-conjoints sont, le cas échéant,
    majorées dans les conditions fixées à l'article 16 » (article 18) : 10 %
    de la réversion pour trois enfants, la moitié de la majoration de
    l'agent."""
    carriere = _carriere(simulateur, 1950, 62.0, "1960", "2015-06-10", mariage="2009-12")
    resultat = reversion(simulateur.scenario_actuel, [("sncf", 30000.0, HAUTE)], carriere,
                         2015, majorations={"sncf": 3000.0})
    ligne, = resultat.regimes
    assert (ligne.montant, ligne.majoration) == (15000.0 + 1500.0, 1500.0)


@pytest.mark.parametrize("union, depuis, montant, motif", [
    # En concubinage au décès, le survivant « ne peut entrer en jouissance de
    # sa pension » (article 19, I).
    ("concubinage", None, 0.0, "remariage"),
    # Remarié, pacsé ou en concubinage après le décès, il « perçoit, sans
    # revalorisation ultérieure, la pension dont il bénéficiait » (article
    # 31) : la ligne ne s'arrête pas.
    ("mariage", "2014-03", 15000.0, "servie"),
    ("pacs", "2014-03", 15000.0, "servie"),
    ("concubinage", "2014-03", 15000.0, "servie"),
])
def test_l_union_nouvelle_ne_retire_pas_la_reversion_de_la_sncf(simulateur, union, depuis,
                                                                montant, motif):
    carriere = _carriere(simulateur, 1950, 62.0, "1960", "2013-02-10", mariage="2009-12",
                         nouvelle_union=union, union_depuis=depuis)
    ligne, = reversion(simulateur.scenario_actuel, [("sncf", 30000.0, HAUTE)], carriere,
                       2013).regimes
    assert (ligne.montant, ligne.motif, ligne.fin) == (montant, motif, None)


#: Le minimum de pension de la SNCF (décret n° 2008-639, article 15, IV), par an :
#: 3 379,38 € par trimestre au 1er décembre 2008, 1 215,64 € par mois au 1er
#: octobre 2014, revalorisé entre-temps et depuis comme les pensions (article
#: 30) : 1,01 au 1er avril 2009, 1,001 au 1er octobre 2015.
MINIMUM_SNCF_2008 = 3379.38 * 4
MINIMUM_SNCF_2014 = 1215.64 * 12


@pytest.mark.parametrize("deces, annee, base, minimum, montant, motif", [
    # La pension de l'agent dépasse le minimum de pension : la réversion « ne
    # peut être inférieure » à 54 % de ce minimum, 7 877,35 €, où la moitié de
    # la pension, 7 500 €, descendrait.
    ("2014-06-10", 2014, 15000.0, 0.54 * MINIMUM_SNCF_2014, 0.54 * MINIMUM_SNCF_2014,
     "minimum"),
    # Portée au minimum, la pension en est le montant : 54 % aussi.
    ("2014-06-10", 2014, MINIMUM_SNCF_2014, 0.54 * MINIMUM_SNCF_2014,
     0.54 * MINIMUM_SNCF_2014, "minimum"),
    # La moitié au-dessus des 54 % : la moitié.
    ("2014-06-10", 2014, 16000.0, 0.54 * MINIMUM_SNCF_2014, 8000.0, "servie"),
    # Sous le minimum, que la liquidation ne lui a pas fait atteindre : la
    # moitié, sans plancher.
    ("2014-06-10", 2014, 14000.0, 0.0, 7000.0, "servie"),
    # Le minimum revalorisé de 1,001 au 1er octobre 2015.
    ("2016-03-10", 2016, 15000.0, 0.54 * MINIMUM_SNCF_2014 * 1.001,
     0.54 * MINIMUM_SNCF_2014 * 1.001, "minimum"),
    # Les taux de passage : 51,3 % au 1er juillet 2008, 52,7 % au 1er juillet
    # 2009, à la date d'effet de la réversion, le premier jour du trimestre qui
    # suit le décès.
    ("2008-09-10", 2008, 13600.0, 0.513 * MINIMUM_SNCF_2008, 0.513 * MINIMUM_SNCF_2008,
     "minimum"),
    ("2009-02-10", 2009, 13700.0, 0.513 * MINIMUM_SNCF_2008 * 1.01,
     0.513 * MINIMUM_SNCF_2008 * 1.01, "minimum"),
    ("2009-05-10", 2009, 13700.0, 0.527 * MINIMUM_SNCF_2008 * 1.01,
     0.527 * MINIMUM_SNCF_2008 * 1.01, "minimum"),
    # Avant le 1er juillet 2008, le règlement de retraites, que l'index ne
    # porte pas : aucun minimum lu.
    ("2005-02-10", 2005, 10000.0, 0.0, 5000.0, "servie"),
])
def test_la_reversion_de_la_sncf_ne_descend_pas_sous_54_pour_cent_du_minimum_de_pension(
        simulateur, deces, annee, base, minimum, montant, motif):
    """Décret n° 2008-639, article 18 : « Lorsque la pension de l'agent a été
    portée au montant du minimum de pension prévu à l'article 15, la pension de
    réversion est portée à 51,3 % de ce montant au 1er juillet 2008, à 52,7 %
    de ce montant au 1er juillet 2009 et à 54 % de ce montant au 1er juillet
    2010. Lorsque la pension de l'agent est supérieure au montant du minimum
    [...], la pension de réversion ne peut être inférieure à celle qui
    résulterait de l'application de l'alinéa précédent. »"""
    carriere = _carriere(simulateur, 1940, 62.0, "1945", deces, mariage="1999-12")
    ligne, = reversion(simulateur.scenario_actuel, [("sncf", base, HAUTE)], carriere,
                       annee).regimes
    assert (ligne.minimum, ligne.montant, ligne.motif) == (
        pytest.approx(minimum), pytest.approx(montant), motif)


def test_le_minimum_de_la_reversion_de_la_sncf_se_partage_et_se_majore(simulateur):
    """Le minimum est celui de la réversion entière, que le conjoint survivant
    partage avec le précédent conjoint au prorata des mariages (article 20,
    1°) : 168 mois avec le survivant, 120 avec le précédent ; la réversion
    portée au minimum est « majorée dans les conditions fixées à l'article
    16 » (article 18), 10 % de son montant pour trois enfants, le taux de la
    majoration de l'agent."""
    carriere = _carriere(simulateur, 1940, 62.0, "1945", "2014-06-10", mariage="2000-06",
                         ex_conjoints=({"naissance": "1942", "mariage": "1975-06",
                                        "divorce": "1985-06", "remariage": None},))
    ligne, = reversion(simulateur.scenario_actuel, [("sncf", 15000.0, HAUTE)], carriere,
                       2014, majorations={"sncf": 1500.0}).regimes
    part = 168 / (168 + 120)
    minimum = 0.54 * MINIMUM_SNCF_2014 * part
    assert (ligne.part, ligne.motif) == (pytest.approx(part), "minimum")
    assert (ligne.minimum, ligne.majoration) == (pytest.approx(minimum),
                                                 pytest.approx(0.10 * minimum))
    assert ligne.montant == pytest.approx(1.10 * minimum)


@pytest.mark.parametrize("remariage, part", [(None, 152 / (152 + 120)), ("1990-01", 1.0)])
def test_la_sncf_partage_avec_le_conjoint_divorce_non_remarie(simulateur, remariage, part):
    """La pension « partagée entre le conjoint survivant et le ou les conjoints
    divorcés [...] au prorata de la durée respective de chaque mariage »
    (article 20, 1°) : 152 mois avec le survivant, 120 avec le précédent
    conjoint ; celui qui s'est remarié avant le décès n'y a pas droit
    (article 19, II, 1°)."""
    carriere = _carriere(simulateur, 1950, 62.0, "1960", "2013-02-10", mariage="2000-06",
                         ex_conjoints=({"naissance": "1952", "mariage": "1975-06",
                                        "divorce": "1985-06", "remariage": remariage},))
    ligne, = reversion(simulateur.scenario_actuel, [("sncf", 30000.0, HAUTE)], carriere,
                       2013).regimes
    assert (ligne.part, ligne.montant) == (pytest.approx(part), pytest.approx(15000.0 * part))


# -- l'Agirc-Arrco -------------------------------------------------------------------

def test_l_agirc_et_l_arrco_servent_des_cinquante_cinq_ans(simulateur):
    """Pour un décès de 2010, l'Arrco sert la réversion à cinquante-cinq ans, et
    l'Agirc aussi, au taux que ``test_reversion_agirc_avant_soixante_ans.py``
    vérifie ; depuis 2019, cinquante-cinq ans partout."""
    carriere = _carriere(simulateur, 1945, 62.0, "1953-01-15", "2010-05-10")
    lignes = _lignes(simulateur, carriere, [("agirc", 5000.0), ("arrco", 5000.0)], 2010)
    assert [(l[0], l[4], l[5]) for l in lignes] == [
        ("agirc", "arrco_1996", "2010-06-01"), ("arrco", "arrco_1996", "2010-06-01")]
    carriere = _carriere(simulateur, 1945, 62.0, "1966-01-15", "2019-05-10")
    lignes = _lignes(simulateur, carriere, [("agirc", 5000.0)], 2019)
    assert [(l[4], l[5]) for l in lignes] == [("accord_2017", "2021-02-01")]


def test_l_invalidite_du_survivant_leve_l_age_de_l_agirc_arrco(simulateur):
    """« La pension de réversion peut être versée sans condition d'âge quel que
    soit la date du décès : [...] s'il est en situation d'invalidité au moment
    du décès ou plus tard » (fédération Agirc-Arrco) : elle part au mois qui
    suit le décès, ou l'invalidité quand elle vient après ; le régime général
    attend toujours cinquante-cinq ans."""
    pensions = [("arrco", 5000.0), ("regime_general", 10000.0)]
    apres = _carriere(simulateur, 1955, 62.0, "1975-03-10", "2020-06-15",
                      invalidite="2022-09")
    assert [(l[0], l[5]) for l in _lignes(simulateur, apres, pensions, 2020)] == [
        ("arrco", "2022-10-01"), ("regime_general", "2030-04-01")]
    avant = _carriere(simulateur, 1955, 62.0, "1975-03-10", "2020-06-15",
                      invalidite="2018")
    assert [l[5] for l in _lignes(simulateur, avant, pensions[:1], 2020)] == ["2020-07-01"]
    # Avant 2019 aussi, à l'Agirc qui attendait soixante ans.
    agirc = _carriere(simulateur, 1945, 62.0, "1966-01-15", "2010-05-10",
                      invalidite="2012-03")
    assert [l[5] for l in _lignes(simulateur, agirc, [("agirc", 5000.0)], 2010)] == [
        "2012-04-01"]



@pytest.mark.parametrize("naissances, attendu", [
    (("2008-03", "2011-07"), "2024-05-01"),
    # L'aîné a dix-huit ans au décès : un seul enfant à charge, l'âge revient.
    (("2006-03", "2011-07"), "2027-06-01"),
])
def test_deux_enfants_a_charge_levent_l_age_de_l_agirc_arrco(simulateur, naissances, attendu):
    """Accord du 17 novembre 2017, article 110 : l'âge de cinquante-cinq ans
    « ne s'applique pas si le conjoint a au moins deux enfants à charge à la
    date du décès », de moins de dix-huit ans (article 93) ; et la réversion
    reste servie quand ils cessent de l'être (article 111)."""
    carriere = _carriere(simulateur, 1961, 62.0, "1972-05-10", "2024-04-25",
                         enfants=2, naissances=naissances)
    ligne, = _lignes(simulateur, carriere, [("agirc_arrco", 5000.0)], 2024)
    assert ligne[5] == attendu


# Le défunt meurt le 15 mai 2024 ; son conjoint a soixante-sept ans, et l'âge
# ne retarde rien. Les pensions de 2024 se comptent au point de la fin de
# l'année, 1,4386 € depuis le 1er novembre 2024 : 200 points font 287,72 €.
@pytest.mark.parametrize("residence, attendu", [
    (None, "2024-06-01"),
    ("DE", "2024-06-01"),
    ("CH", "2024-06-01"),
    ("US", "2024-07-01"),
    ("MA", "2024-07-01"),
    ("autre", "2024-07-01"),
])
def test_paye_au_trimestre_hors_d_europe_le_defunt_laisse_la_reversion_au_trimestre_suivant(
        simulateur, residence, attendu):
    """Accord du 17 novembre 2017, article 106 : « Les allocations sont
    versées d'avance (terme à échoir) : a) mensuellement en France ainsi que
    dans les pays suivants : Allemagne [...] Suisse [...] b) trimestriellement
    dans les autres pays » ; article 116 : la réversion d'un allocataire prend
    effet « au premier jour du mois ou du trimestre civil suivant le décès
    selon que les allocations de droits directs ont été respectivement versées
    mensuellement ou trimestriellement ». Payé aux États-Unis ou au Maroc, le
    défunt mort en mai laisse la réversion au 1er juillet ; en Allemagne ou en
    Suisse, au 1er juin."""
    carriere = _carriere(simulateur, 1955, 62.0, "1957-03-10", "2024-05-15",
                         residence=residence)
    ligne, = _lignes(simulateur, carriere, [("agirc_arrco", 5000.0)], 2024)
    assert ligne[5] == attendu


@pytest.mark.parametrize("pensions, majoration, attendu", [
    ([("agirc_arrco", 280.0)], 0.0, "2025-01-01"),
    ([("agirc_arrco", 290.0)], 0.0, "2024-06-01"),
    # La majoration pour enfants compte au seuil.
    ([("agirc_arrco", 250.0)], 40.0, "2024-06-01"),
    # Depuis 2019, les droits de l'Arrco et de l'Agirc font une allocation.
    ([("arrco", 150.0), ("agirc", 140.0)], 0.0, "2024-06-01"),
])
def test_paye_a_l_annee_sous_deux_cents_points_le_defunt_laisse_la_reversion_a_l_an_suivant(
        simulateur, pensions, majoration, attendu):
    """Article 107 : le montant des droits directs « supérieur à une somme
    équivalant à 100 points du régime et inférieur à une somme équivalant à 200
    points », « l'allocation est versée annuellement » ; ces seuils
    s'apprécient « au regard du montant brut des droits directs [...], y compris
    les montants des différentes majorations ou coefficients applicables »
    (circulaire 2020-02-DRJ, fiche 5, III.2). 280 € font 194,63 points : la
    réversion attend le 1er janvier 2025, comme celle de l'ex-conjoint de
    Simone (fédération Agirc-Arrco, « La pension de réversion ») ; 290 € en
    font 201,58 : elle part au 1er juin 2024. Au point de mai, 1,4159 €, les
    deux restent du même côté des 200 points."""
    carriere = _carriere(simulateur, 1955, 62.0, "1957-03-10", "2024-05-15")
    servie = reversion(simulateur.scenario_actuel,
                       [(regime, base, HAUTE) for regime, base in pensions], carriere, 2024,
                       majorations={pensions[0][0]: majoration})
    assert {ligne.date_effet for ligne in servie.regimes} == {attendu}


@pytest.mark.parametrize("deces, attendu", [
    ("2020-05-15", "2020-07-01"),
    ("2021-05-15", "2021-06-01"),
])
def test_la_croatie_est_payee_au_mois_depuis_2021(simulateur, deces, attendu):
    """L'article 106 récrit à effet du 1er janvier 2021 ajoute à la liste des
    pays payés au mois Andorre, la Croatie et l'État de la Cité du Vatican."""
    carriere = _carriere(simulateur, 1955, 62.0, "1957-03-10", deces, residence="HR")
    ligne, = _lignes(simulateur, carriere, [("agirc_arrco", 5000.0)], int(deces[:4]))
    assert ligne[5] == attendu


def test_la_periodicite_ne_date_ni_un_deces_d_avant_2019_ni_celui_d_un_actif(simulateur):
    """Avant 2019, les règlements de l'Arrco et de l'Agirc ne sont pas lus : la
    réversion part au mois qui suit le décès, ce que la fiche déclare. Mort
    avant son départ, l'assuré n'était pas allocataire : sa réversion prend
    effet « au premier jour du mois civil suivant le décès » (article 116)."""
    avant = _carriere(simulateur, 1945, 62.0, "1947-03-10", "2015-05-15", residence="US")
    ligne, = _lignes(simulateur, avant, [("arrco", 280.0)], 2015)
    assert ligne[5] == "2015-06-01"
    actif = _carriere(simulateur, 1960, 67.0, "1957-03-10", "2024-05-15", residence="US")
    ligne, = reversion(simulateur.scenario_actuel, [("agirc_arrco", 280.0, HAUTE)], actif,
                       2024, avant_le_depart=True).regimes
    assert ligne.date_effet == "2024-06-01"


def test_la_complementaire_des_cultes_reverse_comme_l_agirc_arrco(simulateur):
    """L. 921-1 affilie les ministres des cultes rémunérés à une institution
    de l'Agirc-Arrco, dont l'accord règle la réversion : 60 % des points. Le
    simulateur de réversion d'info-retraite, le 21 novembre 2026 : 100 euros
    par mois de complémentaire des cultes laissent 60 euros à la veuve née en
    1964."""
    carriere = _carriere(simulateur, 1950, 62.0, "1964-03-10", "2026-10-10",
                         mariage="1990-06")
    ligne, = _lignes(simulateur, carriere, [("arrco_cultes", 12 * 100.0)], 2026)
    assert ligne[:4] == ("arrco_cultes", 0.60, 12 * 60.0, "servie")


def test_la_majoration_pour_enfants_du_defunt_est_reversee_en_entier(simulateur):
    """Article 109 : « Les majorations pour enfants nés ou élevés applicables
    aux droits du participant décédé sont réversibles au taux de 100% » :
    60 % de la retraite, et la majoration en plus. Avant 2019 :
    ``tests/test_reversion_agirc_arrco_avant_2019.py``."""
    carriere = _carriere(simulateur, 1955, 62.0, "1957-03-10", "2020-06-15")
    ligne, = reversion(simulateur.scenario_actuel, [("agirc_arrco", 10000.0, HAUTE)],
                       carriere, 2020, majorations={"agirc_arrco": 1000.0}).regimes
    assert (ligne.montant, ligne.majoration) == (pytest.approx(7000.0), 1000.0)


def test_l_echeancier_reverse_la_majoration_de_l_agirc_arrco(saisies):
    """La même carrière, avec trois enfants et sans : le régime général ne
    reverse pas la majoration du défunt, mais majore de 10 % la réversion du
    survivant de trois enfants (L. 353-1, R. 353-2) ; l'Agirc-Arrco reverse
    la majoration du défunt en entier."""
    def lignes(enfants):
        sortie = saisies.simuler({
            "naissance": "1958", "liquidation": "62", "conjoint": "1960",
            "deces": "2023-05", "enfants": enfants}).dictionnaire()["reversion"]
        return {l["regime"]: l for l in sortie["regimes"]}
    sans, avec = lignes("0"), lignes("3")
    assert avec["regime_general"]["majoration"] == 0.0
    assert avec["regime_general"]["majoration_trois_enfants"] == pytest.approx(
        0.10 * sans["regime_general"]["montant"])
    assert avec["regime_general"]["montant"] == pytest.approx(
        1.10 * sans["regime_general"]["montant"])
    for regime in ("arrco", "agirc_arrco"):
        assert avec[regime]["majoration"] > 0
        assert avec[regime]["montant"] == pytest.approx(
            sans[regime]["montant"] + avec[regime]["majoration"])


@pytest.mark.parametrize("troisieme, reversee", [("2019-06", True), ("2021-06", False)],
                         ids=["né avant le départ", "né après le départ"])
def test_la_majoration_reversee_ne_compte_que_les_enfants_nes_au_depart(
        saisies, troisieme, reversee):
    """« La qualité d'enfant du participant est observée à la date d'effet de la
    retraite. Les enfants nés postérieurement à cette date ne sont pas pris en
    compte » (circulaire Agirc-Arrco 2020-02-DRJ, fiche 4, II.1) : la réversion
    reprend les majorations « applicables aux droits du participant décédé »
    (fiche 6, I.1.2.2, 1), et n'en reprend aucune à qui n'avait que deux enfants à
    son départ, en 2020. Le régime général, lui, majore la réversion de la veuve
    qui a eu trois enfants, à quelque date que ce soit (R. 353-2)."""
    lignes = {l["regime"]: l for l in saisies.simuler({
        "naissance": "1958", "sexe": "H", "liquidation": "62", "conjoint": "1975",
        "deces": "2031-05", "enfants": "3", "naissances": f"2005,2008,{troisieme}",
    }).dictionnaire()["reversion"]["regimes"]}
    assert lignes["regime_general"]["majoration_trois_enfants"] > 0
    for regime in ("arrco", "agirc_arrco"):
        assert (lignes[regime]["majoration"] > 0) is reversee


# -- la majoration reversée sans le coefficient d'anticipation du défunt --------------
#
# Circulaire Agirc-Arrco 2020-02-DRJ du 20 janvier 2020, fiche 6, « Droits de
# réversion » : « Les dispositions de l'Accord national interprofessionnel (ANI) du
# 17 novembre 2017 au titre du régime Agirc-Arrco s'appliquent pour les décès
# survenus à compter du 1er janvier 2019 » ; I.1.2.2, « Majorations pour enfants »,
# 1. : « Les majorations pour enfants nés ou élevés applicables aux droits du
# participant décédé sont réversibles au taux de 100 %. » ; « Les majorations sont
# calculées sur les droits de base du participant décédé, sans tenir compte d'un
# éventuel coefficient d'anticipation dont les droits directs ont pu être
# affectés. » Le texte ne distingue pas la date de liquidation du défunt : son
# allocation de l'Agirc de 2012 à 2018, dont la majoration gardait le coefficient,
# est reversée sans lui. Les calculs, posés à la main, sont dans la note
# docs/feuille_de_route/175/2026-11-03-corrections-de-la-relecture-r-m3b.md.

#: Une cadre aux trois enfants nés en avril 1976, juin 1978 et juin 1980, au
#: travail dès dix-huit ans, partie à soixante-deux ans, morte en mai 2020 ; son
#: conjoint, né la même année qu'elle, a cinquante-cinq ans au décès : la réversion
#: part le 1er juin 2020, sous l'accord de 2017. Les réglages sont ceux de
#: ``REQUETE`` (tests/test_taux_plein_a_soixante_cinq_ans.py).
CADRE_AUX_TROIS_ENFANTS = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "debut": "18", "emploi": "cor_2026",
    "enfants": "3", "euros": "2026", "indexation": "triple_lock_inverse",
    "naissances": "1976-04, 1978-06, 1980-06", "primes": "0", "profil": "plat",
    "projection": "cor_reference", "sexe": "F", "statut": "salarie_prive_cadre",
    "stock": "prix", "table": "unisexe", "liquidation": "62", "deces": "2020-05",
}

#: Ce que vaut en 2020 un point de l'Agirc au modèle : 0,4378 € au 1er novembre
#: 2018, suivi au point de l'Agirc-Arrco, 1,2588 € au 1er janvier 2019, 1,2714 € du
#: 1er novembre 2019 à la fin de 2020 (data/reference/regimes/valeurs_service_datees.csv).
POINT_AGIRC_EN_2020 = 0.4378 * 1.2714 / 1.2588

#: Chaque cas : ce qu'il change à ``CADRE_AUX_TROIS_ENFANTS`` ; les points de
#: l'Agirc que la formule affiche ; le coefficient d'anticipation, lu à la table
#: de la convention du 14 mars 1947, annexe I, article 6, § 1er ; la majoration
#: reversée, en euros de 2020 ; celle de l'Arrco, quand elle se pose à la main.
#: Le taux : « pour les périodes antérieures au 1er janvier 2012 [...] 8 % pour 3
#: enfants » (annexe I, article 6 bis, 2), « applicables aux liquidations
#: d'allocations prenant effet à compter du 1er janvier 2012 »). Le plafond :
#: « plafonné à 1000 euros par an (montant revalorisé en fonction de la valeur du
#: point), pour toute liquidation prenant effet à compter du 1er janvier 2012 (sauf
#: pour les participants nés avant le 2 août 1951) » (même article), du point de
#: 0,4233 € au 1er janvier 2012 à celui de la date d'effet, mené comme la pension :
#: 1 000 € × 0,4352 / 0,4233 × (point de 2020 / 0,4352).
MAJORATION_REVERSEE = {
    # Née le 15 mars 1950, sans activité de 1985 à 2012 : tous ses points de
    # l'Agirc sont d'avant 2012, à 8 %, et ceux de l'Arrco d'avant 1999, à 10 %.
    # Partie le 1er avril 2012, à 62 ans et 2 semaines, « moins 3 ans » de 65 ans,
    # 0,88 ; née avant le 2 août 1951, sans plafond. Avec le coefficient :
    # 259,78 € ; sans lui : 8 % × 8 345,20 × 0,442182 = 295,21 €.
    "née en 1950, sans plafond": (
        {"naissance": "1950-03-15", "conjoint": "1950", "salaire": "2",
         "interruptions": "1985:2012:sans_activite"},
        8_345.20, 0.88, 0.08 * 8_345.20 * POINT_AGIRC_EN_2020,
        # La majoration de l'Arrco, de 2012 à 2018, se calcule déjà sans le
        # coefficient (guide n° 9) : 10 % × 1 649,20 × 1,2714 = 209,68 €.
        0.10 * 1_649.20 * 1.2714),
    # Née le 15 mars 1952, sans activité de 1991 à 2014, partie le 1er avril
    # 2014, à 3 ans 8 mois et demi de 65 ans et 9 mois, l'âge que le modèle lit
    # pour 1952 : « moins 3 ans 3 trimestres », 0,8425. Avec le
    # coefficient, 8 % × 32 693,28 × 0,4352 × 0,8425 = 958,97 €, sous le plafond de
    # 1 028,11 € ; sans lui, 1 138,25 €, au-delà : 1 044,61 € en 2020, au lieu de
    # 974,36 €.
    "née en 1952, au plafond sans le coefficient": (
        {"naissance": "1952-03-15", "conjoint": "1952", "salaire": "6",
         "interruptions": "1991:2014:sans_activite"},
        32_693.28, 0.8425, 1_000.0 * POINT_AGIRC_EN_2020 / 0.4233,
        0.10 * 2_101.77 * 1.2714),
    # Sans activité de 2000 à 2014 : au plafond avec le coefficient comme sans
    # lui (8 % × 65 611,76 × 0,4352 × 0,8425 = 1 924,56 €) ; rien ne change.
    "née en 1952, au plafond avec le coefficient": (
        {"naissance": "1952-03-15", "conjoint": "1952", "salaire": "6",
         "interruptions": "2000:2014:sans_activite"},
        65_611.76, 0.8425, 1_000.0 * POINT_AGIRC_EN_2020 / 0.4233, None),
}


def test_la_fiche_reverse_la_majoration_sans_le_coefficient():
    """La version de l'accord de 2017 le dit, et cite la circulaire qui le
    tranche."""
    import yaml

    chemin = (Path(__file__).resolve().parents[1]
              / "data/reference/regles/reversion_agirc_arrco.yaml")
    fiche = yaml.safe_load(chemin.read_text(encoding="utf-8"))
    version, = [v for v in fiche["versions"] if v["id"] == "accord_2017"]
    assert version["contenu"]["parametres"]["majoration_sans_anticipation"] is True
    citations = " ".join(texte.get("citation", "") for texte in version["textes"])
    assert ("sans tenir compte d'un éventuel coefficient d'anticipation dont les "
            "droits directs ont pu être affectés") in " ".join(citations.split())


@pytest.mark.parametrize("cle", MAJORATION_REVERSEE)
def test_la_majoration_reversee_depuis_2019_ne_garde_pas_le_coefficient(saisies, cle):
    """La réversion que l'échéancier liquide au décès, rendue par le portage
    et confrontée au témoin du droit (``droit_et_fige``) : ``base``, la retraite que
    le défunt touchait, garde son coefficient ; la majoration reversée ne le garde
    pas, sous le plafond qui bornait celle du défunt. Les 60 %, qui ne le gardent
    pas non plus, sont à ``test_reversion_agirc_arrco_avant_2019.py``."""
    from outils_pont import droit_et_fige
    from retraite_notionnelle import pont

    champs, points, coefficient, attendue, arrco = MAJORATION_REVERSEE[cle]
    parametres, carriere = saisies.lire({**CADRE_AUX_TROIS_ENFANTS, **champs})
    lus, refus = droit_et_fige(
        {"reversion": ("echeancier.parcourir.reversion", pont.SIMULATEUR, carriere)},
        parametres)
    assert refus == {}, refus
    lignes = {ligne.regime: ligne for ligne in lus["reversion"].regimes}
    agirc = lignes["agirc"]
    assert (agirc.version, agirc.date_effet) == ("accord_2017", "2020-06-01")
    assert agirc.base == pytest.approx(points * POINT_AGIRC_EN_2020 * coefficient, abs=0.01)
    assert agirc.majoration == pytest.approx(attendue, abs=0.01)
    if arrco is not None:
        assert lignes["arrco"].majoration == pytest.approx(arrco, abs=0.01)

# -- le RAFP --------------------------------------------------------------------------

def test_le_rafp_reverse_la_moitie_sans_age_ni_duree_du_mariage(simulateur):
    """Décret n° 2004-569, article 10, et arrêté du 26 novembre 2004 : la
    moitié de la prestation, au mois qui suit le décès, sans condition d'âge,
    de ressources ni de durée du mariage — quand la pension civile attend la
    condition de L. 39, que le mariage d'après le départ ne remplit pas."""
    carriere = _carriere(simulateur, 1950, 62.0, "1985-03-10", "2015-02-10",
                         mariage="2013-05")
    lignes = _lignes(simulateur, carriere,
                     [("fonction_publique_etat", 30000.0), ("rafp", 800.0)], 2015)
    assert [(l[0], l[2], l[3], l[4], l[5]) for l in lignes] == [
        ("fonction_publique_etat", 0.0, "mariage", "conjoints_2004", "2015-03-01"),
        ("rafp", 400.0, "servie", "decret_2004", "2015-03-01")]


def test_un_droit_direct_verse_en_capital_ne_laisse_rien_a_reverser(simulateur):
    """« Aucune prestation de réversion n'est due lorsque la prestation
    additionnelle de droit direct a été servie sous forme de capital » (arrêté
    du 26 novembre 2004, article 4) : la ligne du RAFP ne s'écrit pas."""
    carriere = _carriere(simulateur, 1957, 62.0, "1965", "2022-03-10")
    pensions = [("fonction_publique_etat", 30000.0, HAUTE), ("rafp", 500.0, HAUTE)]
    capital = reversion(simulateur.scenario_actuel, pensions, carriere, 2022,
                        en_capital=frozenset({"rafp"}))
    rente = reversion(simulateur.scenario_actuel, pensions, carriere, 2022)
    assert [r.regime for r in capital.regimes] == ["fonction_publique_etat"]
    assert [(r.regime, r.montant) for r in rente.regimes] == [
        ("fonction_publique_etat", 15000.0), ("rafp", 250.0)]


@pytest.mark.parametrize("primes, en_capital", [("0.02", True), ("0.2", False)])
def test_l_echeancier_dit_quel_rafp_a_ete_verse_en_capital(saisies, primes, en_capital):
    """Aux primes d'un cinquantième du traitement, le fonctionnaire n'a pas les
    5 125 points du RAFP : il le touche en une fois (décret n° 2004-569,
    article 9), et son conjoint n'en reçoit rien ; aux primes d'un
    cinquième, une rente, dont il reçoit la moitié."""
    sortie = saisies.simuler({
        "naissance": "1958", "liquidation": "62", "statut": "fonctionnaire_etat",
        "primes": primes, "conjoint": "1960", "deces": "2023-05"}).dictionnaire()
    rafp, = [p for p in sortie["scenarios"]["actuel"]["par_regime"] if p["regime"] == "rafp"]
    assert ("versé en capital" in rafp["detail"]) is en_capital
    lignes = {r["regime"]: r for r in sortie["reversion"]["regimes"]}
    assert ("rafp" in lignes) is not en_capital
    if not en_capital:
        assert lignes["rafp"]["montant"] == pytest.approx(lignes["rafp"]["base"] / 2)


def test_le_rafp_compte_aux_ressources_du_regime_general(simulateur):
    """R. 353-1, 2°, n'écarte des ressources que les réversions des régimes
    complémentaires du régime général, des régimes agricoles, des professions
    libérales et des indépendants : celle du RAFP, complémentaire de la
    fonction publique, y compte, comme la pension civile."""
    plafond = _plafond(simulateur, 2023)
    carriere = _carriere(simulateur, 1958, 62.0, "1960", "2023-05-10", ressources=5000.0)
    lignes = _lignes(simulateur, carriere, [
        ("fonction_publique_etat", 30000.0), ("rafp", 1000.0), ("regime_general", 10000.0)],
        2023)
    assert lignes[2][2:4] == (round(plafond - 5000.0 - 15000.0 - 500.0, 2), "ecretee")


# -- l'Ircantec -----------------------------------------------------------------------

def test_l_ircantec_sert_la_moitie_a_cinquante_ans(simulateur):
    """Arrêté du 30 décembre 1970, articles 20 et 21 : la moitié des points, à
    partir de cinquante ans, au premier jour du mois qui suit ; le régime
    général attend cinquante-cinq ans."""
    carriere = _carriere(simulateur, 1955, 62.0, "1975-03-10", "2020-06-15")
    lignes = _lignes(simulateur, carriere,
                     [("ircantec", 3000.0), ("regime_general", 10000.0)], 2020)
    assert [(l[0], l[2], l[4], l[5]) for l in lignes] == [
        ("ircantec", 1500.0, "conjoints_2004", "2025-04-01"),
        ("regime_general", 5400.0, "minimum_2026", "2030-04-01")]


@pytest.mark.parametrize("naissances, attendu", [
    (("2003-05", "2006-09"), "2020-07-01"),
    (("1997-05", "2006-09"), "2025-04-01"),
])
def test_deux_enfants_de_moins_de_vingt_et_un_ans_levent_l_age_de_l_ircantec(
        simulateur, naissances, attendu):
    """Article 21 : avec deux enfants de moins de vingt et un ans à sa charge
    au décès, le conjoint reçoit l'allocation dès le décès, à tout âge ; avec
    un seul, il attend cinquante ans."""
    carriere = _carriere(simulateur, 1955, 62.0, "1975-03-10", "2020-06-15",
                         enfants=2, naissances=naissances)
    ligne, = _lignes(simulateur, carriere, [("ircantec", 3000.0)], 2020)
    assert ligne[5] == attendu


@pytest.mark.parametrize("depart, mariage, deces, enfants, servie", [
    (62.0, "2017-05", "2020-06-15", 0, False),
    (62.0, "2016-01", "2020-06-15", 0, True),
    (62.0, "2014-12", "2018-06-15", 0, True),
    (52.0, "2006-06", "2009-06-15", 0, True),
    (62.0, "2017-05", "2020-06-15", 1, True),
])
def test_la_duree_du_mariage_de_l_ircantec(simulateur, depart, mariage, deces, enfants,
                                           servie):
    """Article 20, IV : quatre ans de mariage, ou un mariage contracté deux ans
    au moins avant la cessation des fonctions — le départ, pour le modèle — ou
    avant les cinquante-cinq ans de l'agent ; sans durée, un enfant issu du
    mariage. Marié après son départ, l'agent mort trois ans plus tard n'ouvre
    rien ; marié quatre ans avant sa mort, deux ans avant son départ, ou à
    cinquante et un ans, tout ; avec un enfant, tout."""
    carriere = _carriere(simulateur, 1955, depart, "1960", deces, mariage=mariage,
                         enfants=enfants)
    ligne, = _lignes(simulateur, carriere, [("ircantec", 3000.0)], int(deces[:4]))
    assert ligne[2:4] == ((1500.0, "servie") if servie else (0.0, "mariage"))


def test_avant_2004_le_veuf_attend_soixante_ans_a_l_ircantec(simulateur):
    """De 1976 à 2003, le veuf reçoit l'allocation à soixante ans, la veuve à
    cinquante (article 20, rédactions de 1976, 1980 et 1994) ; depuis 2004, le
    conjoint à cinquante ans."""
    pensions = [("ircantec", 3000.0)]
    veuf = _carriere(simulateur, 1940, 60.0, "1945-03-10", "2001-06-15", sexe="F",
                     sexe_conjoint="H")
    veuve = _carriere(simulateur, 1940, 60.0, "1945-03-10", "2001-06-15")
    assert [(l[4], l[5]) for l in _lignes(simulateur, veuf, pensions, 2001)] == [
        ("enfant_1994", "2005-04-01")]
    assert [(l[4], l[5]) for l in _lignes(simulateur, veuve, pensions, 2001)] == [
        ("enfant_1994", "2001-07-01")]
    veuf_2004 = _carriere(simulateur, 1940, 60.0, "1945-03-10", "2004-06-15", sexe="F",
                          sexe_conjoint="H")
    assert [(l[4], l[5]) for l in _lignes(simulateur, veuf_2004, pensions, 2004)] == [
        ("conjoints_2004", "2004-07-01")]


# -- la complémentaire des indépendants ------------------------------------------------

def test_la_rci_sert_soixante_pour_cent_a_cinquante_cinq_ans(simulateur):
    """Règlement approuvé par l'arrêté du 9 février 2012, articles 17, 19 et
    34 : 60 % des points, à l'âge de L. 353-1, cinquante-cinq ans, les points
    repris en 2013 des régimes des artisans et des commerçants comme les
    autres."""
    carriere = _carriere(simulateur, 1955, 62.0, "1975-03-10", "2020-06-15")
    lignes = _lignes(simulateur, carriere, [("rci", 2000.0), ("rco_artisans", 3000.0)], 2020)
    assert [(l[0], l[2], l[3], l[4], l[5]) for l in lignes] == [
        ("rci", 1200.0, "servie", "reglement_2013", "2030-04-01"),
        ("rco_artisans", 1800.0, "servie", "reglement_2013", "2030-04-01")]


def test_le_plafond_de_la_rci_compte_les_reversions_des_regimes_de_base(simulateur):
    """Articles 17 et 35 : les ressources, appréciées comme celles de R. 353-1,
    comptent les réversions des régimes de base ; leur dépassement de deux
    plafonds annuels de la Sécurité sociale, 96 120 euros en 2026 (circulaire
    Cnav n° 2026-01, § 9), réduit les réversions de la RCI à due concurrence,
    au prorata de chacune."""
    plafond = 2 * simulateur.macro.plafond_securite_sociale(2026)
    assert plafond == 96120.0
    carriere = _carriere(simulateur, 1958, 62.0, "1960", "2026-05-10",
                         ressources=plafond - 20000.0)
    lignes = _lignes(simulateur, carriere, [
        ("fonction_publique_etat", 30000.0), ("rci", 4000.0), ("nric", 6000.0)], 2026)
    # 15 000 euros de pension civile et 6 000 de réversions brutes : 1 000 de
    # trop, imputés pour deux cinquièmes et trois cinquièmes.
    assert [(l[0], l[2], l[3], l[4]) for l in lignes] == [
        ("fonction_publique_etat", 15000.0, "servie", "complement_aspa_2025"),
        ("rci", 2000.0, "ecretee", "plafond_2021"),
        ("nric", 3000.0, "ecretee", "plafond_2021")]


def test_la_rci_compte_le_menage_sous_le_meme_plafond(simulateur):
    """Article 17 : des ressources « personnelles ou du ménage », appréciées
    selon R. 353-1 — les revenus d'activité abattus de 30 % à cinquante-cinq
    ans —, sous le plafond que le CPSTI fixe, sans plafond propre au ménage :
    deux plafonds annuels de la Sécurité sociale en 2026."""
    plafond = 2 * simulateur.macro.plafond_securite_sociale(2026)
    carriere = _carriere(simulateur, 1958, 62.0, "1960", "2026-05-10",
                         ressources=plafond - 30000.0, activite=10000.0,
                         nouvelle_union="concubinage", apport=31000.0)
    ligne = _servies(simulateur, carriere, [("rci", 4000.0)], 2026)["rci"]
    # 63 120 euros au survivant, son salaire abattu, 31 000 à son concubin et
    # 2 400 de réversion : 400 de trop.
    assert (ligne.plafond, ligne.ressources_retenues) == (plafond, plafond - 2000.0)
    assert (round(ligne.montant, 2), ligne.motif) == (2000.0, "ecretee")
    # Le plafond du ménage, que rien ne distingue de celui d'une personne seule.
    assert ligne.plafond_du_menage is True


# -- la complémentaire des commerçants avant la fusion de 2013 --------------------------

# Annexe de l'arrêté du 2 avril 2009, article 6 (JORFARTI000020676114, publié le
# 29 mai 2009) : le conjoint survivant, ou divorcé non remarié, « a droit à
# partir de l'âge de 60 ans, sur sa demande, à une pension [...] composée de
# 60 % de la pension du régime complémentaire obligatoire de l'assuré sans qu'il
# soit tenu compte de l'abattement éventuellement pratiqué sur ce droit ».

def test_le_commercant_mort_en_2010_laisse_soixante_pour_cent(simulateur):
    """3 000 € de NRCO laissent 1 800 € au conjoint de soixante-cinq ans, sans
    condition de ressources : l'article 6 n'en écrit aucune, et 100 000 € n'y
    retirent rien, quand le RCI, en 2013, les compte."""
    for ressources in (None, 100000.0):
        carriere = _carriere(simulateur, 1945, 62.0, "1945", "2010-05-10",
                             ressources=ressources)
        assert _lignes(simulateur, carriere, [("nric", 3000.0)], 2010) == [
            ("nric", 0.60, 1800.0, "servie", "arrete_du_2_avril_2009", "2010-06-01")]


def test_le_conjoint_du_commercant_attend_soixante_ans_avant_2013(simulateur):
    """Né le 10 mars 1952, il a soixante ans en mars 2012."""
    carriere = _carriere(simulateur, 1945, 62.0, "1952-03-10", "2010-05-10")
    ligne, = _lignes(simulateur, carriere, [("nric", 3000.0)], 2010)
    assert (ligne[2], ligne[4], ligne[5]) == (1800.0, "arrete_du_2_avril_2009", "2012-04-01")


@pytest.mark.parametrize("naissance, effet", [
    ("1955-03-10", "2013-01-01"), ("1957-12-31", "2013-01-01"), ("1960-03-10", "2015-04-01")])
def test_la_fusion_de_2013_rend_la_reversion_a_qui_n_avait_pas_soixante_ans(
        simulateur, naissance, effet):
    """Le règlement du RCI reprend les points du NRCO au 1er janvier 2013
    (article 7) et ouvre la réversion à cinquante-cinq ans, même au survivant
    d'un décès d'avant (article 18) : qui n'avait pas ses soixante ans l'obtient
    alors, sous les règles de 2013."""
    carriere = _carriere(simulateur, 1945, 62.0, naissance, "2010-05-10")
    ligne, = _lignes(simulateur, carriere, [("nric", 3000.0)], 2010)
    assert (ligne[2], ligne[3], ligne[4], ligne[5]) == (
        1800.0, "servie", "reglement_2013", effet)


@pytest.mark.parametrize("deces, version", [
    ("2009-05-29", None), ("2009-05-30", "arrete_du_2_avril_2009"),
    # Mort en novembre 2012, la réversion part le 1er décembre ; en décembre, le
    # 1er janvier 2013, sous le nouveau règlement.
    ("2012-11-30", "arrete_du_2_avril_2009"), ("2012-12-01", "reglement_2013"),
    ("2013-01-01", "reglement_2013")])
def test_les_bornes_de_la_reversion_des_commercants(simulateur, deces, version):
    """L'arrêté, publié le 29 mai 2009, vaut le lendemain ; la règle d'avant,
    qu'il remplace, n'est pas trouvée, et la ligne le dit."""
    carriere = _carriere(simulateur, 1944, 62.0, "1945", deces)
    ligne, = _lignes(simulateur, carriere, [("nric", 3000.0)], int(deces[:4]))
    assert (ligne[4], ligne[3]) == (version, "servie" if version else "non_portee")


def test_un_ex_conjoint_de_commercant_remarie_n_a_pas_de_part_avant_2013(simulateur):
    """« Le conjoint divorcé non remarié » (article 6) ; le règlement de 2013
    les prend tous. Vingt ans de mariage chacun."""
    ex = {"naissance": "1947", "mariage": "1970-01", "divorce": "1990-01",
          "remariage": "1995-01"}
    montants = {}
    for deces in ("2012-01-10", "2014-01-10"):
        carriere = _carriere(simulateur, 1945, 62.0, "1945", deces, mariage="1992-01",
                             ex_conjoints=[ex])
        ligne, = _lignes(simulateur, carriere, [("nric", 3000.0)], int(deces[:4]))
        montants[deces[:4]] = ligne[2]
    assert montants["2012"] == 1800.0
    assert montants["2014"] < 1800.0


@pytest.mark.parametrize("cas, attendu", [
    # Dix-huit mois de mariage : rien avant 2013, puis la règle de 2013.
    ({"mariage": "2008-11"}, ("reglement_2013", "2013-01-01", None)),
    # Un enfant lève la condition ; deux ans la remplissent.
    ({"mariage": "2008-11", "enfants": 1}, ("arrete_du_2_avril_2009", "2010-06-01", None)),
    ({"mariage": "2008-05-10"}, ("arrete_du_2_avril_2009", "2010-06-01", None)),
    # Le remariage de septembre 2011 éteint la pension ; celui de 2015, non.
    ({"mariage": "1970", "nouvelle_union": "mariage", "union_depuis": "2011-09-10"},
     ("arrete_du_2_avril_2009", "2010-06-01", "2011-10-01")),
    ({"mariage": "1970", "nouvelle_union": "mariage", "union_depuis": "2015-09-10"},
     ("arrete_du_2_avril_2009", "2010-06-01", None)),
])
def test_les_conditions_de_mariage_des_commercants_finissent_en_2013(
        simulateur, cas, attendu):
    """Sixième rapport du COR (décembre 2008), tableau des conditions liées au
    mariage, « régime complémentaire des commerçants (ex ORGANIC) » : deux ans,
    condition qui « disparaît si un enfant est né du mariage », et suppression
    au remariage. La fusion de 2013 les supprime, et le règlement du RCI rend
    son droit à qui elles l'avaient refusé (article 18)."""
    carriere = _carriere(simulateur, 1945, 62.0, "1945", "2010-05-10", **cas)
    ligne, = reversion(simulateur.scenario_actuel, [("nric", 3000.0, HAUTE)],
                       carriere, 2010).regimes
    assert (ligne.version, ligne.date_effet, ligne.fin) == attendu
    assert round(ligne.montant, 2) == 1800.0


def test_la_reprise_de_2013_lit_les_ressources_de_2013(simulateur):
    """Remarié en septembre 2011, soixante ans en 2012, son droit s'ouvre au
    1er janvier 2013 sous le plafond du RCI, « ressources, personnelles ou du
    ménage » (article 17) : les 90 000 € de son nouveau conjoint y comptent, et
    passent les deux plafonds de 2011, 70 704 €."""
    carriere = _carriere(simulateur, 1945, 62.0, "1952-03-10", "2011-05-10", mariage="1975",
                         nouvelle_union="mariage", union_depuis="2011-09-10", apport=90000.0)
    ligne, = reversion(simulateur.scenario_actuel, [("nric", 3000.0, HAUTE)],
                       carriere, 2011).regimes
    assert (ligne.date_effet, ligne.plafond, ligne.plafond_du_menage) == (
        "2013-01-01", 70704.0, True)
    assert (ligne.montant, ligne.motif) == (0.0, "ecretee")


@pytest.mark.parametrize("naissance, attendu", [
    # L'ex-conjoint de soixante ans avant 2013 a ouvert son droit : rien au
    # survivant ; plus jeune, il n'a rien ouvert, et ils partagent en 2013.
    ("1945", (0.0, "mariage")), ("1956", (125.58, "servie"))])
def test_le_droit_de_l_ex_conjoint_ferme_celui_du_survivant_marie_depuis_peu(
        simulateur, naissance, attendu):
    """Règlement du RCI, article 18 : la demande rejetée pour la durée du
    mariage ouvre un droit « si aucun droit à pension de réversion n'a été
    ouvert pour un autre conjoint survivant ou divorcé » avant 2013."""
    ex = {"naissance": naissance, "mariage": "1970-01", "divorce": "1990-01"}
    carriere = _carriere(simulateur, 1945, 62.0, "1945", "2010-05-10", mariage="2008-11",
                         ex_conjoints=[ex])
    ligne, = _lignes(simulateur, carriere, [("nric", 3000.0)], 2010)
    # 125,58 € : 1 800 € pour dix-huit mois de mariage sur 258.
    assert (ligne[2], ligne[3]) == attendu


def test_un_ex_conjoint_marie_un_an_n_a_pas_de_part_avant_2013(simulateur):
    """Les deux ans de mariage valent pour l'ex-conjoint comme pour le
    survivant ; le règlement de 2013 ne les demande plus."""
    ex = {"naissance": "1945", "mariage": "1970-01", "divorce": "1971-01"}
    parts = []
    for deces in ("2012-01-10", "2014-01-10"):
        carriere = _carriere(simulateur, 1945, 62.0, "1945", deces, mariage="1975-01",
                             ex_conjoints=[ex])
        parts.append(_lignes(simulateur, carriere, [("nric", 3000.0)], int(deces[:4]))[0][2])
    assert parts[0] == 1800.0 and parts[1] < 1800.0


def test_le_conjoint_de_commercant_remarie_avant_ses_soixante_ans_attend_2013(simulateur):
    """Remarié en 2011, soixante ans en 2012 : la demande de 2012 est rejetée,
    celle de 2013 ne l'est plus (règlement du RCI, article 18)."""
    carriere = _carriere(simulateur, 1945, 62.0, "1952-03-10", "2010-05-10", mariage="1975",
                         nouvelle_union="mariage", union_depuis="2011-09-10")
    ligne, = _lignes(simulateur, carriere, [("nric", 3000.0)], 2010)
    assert (ligne[2], ligne[4], ligne[5]) == (1800.0, "reglement_2013", "2013-01-01")


@pytest.mark.parametrize("deces, regime, naissance", [
    ("2011-05-10", "nric", "1950-01"), ("2015-05-10", "nric", "1950-01"),
    ("2017-05-10", "rci", "1954-01")])
def test_la_reversion_des_independants_ignore_l_abattement_du_defunt(
        saisies, deces, regime, naissance):
    """« Sans qu'il soit tenu compte de l'abattement » : le même texte en 2009
    (article 6) et en 2013 (article 20). La pension servie au défunt, divisée par
    le coefficient que sa formule affiche, est la base des 60 %."""
    comparaison = saisies.simuler({
        "naissance": naissance, "liquidation": "60" if regime == "nric" else "62",
        "conjoint": "1945", "salaire": "1", "debut": "35", "statut": "commercant",
        "deces": deces})
    ligne, = (l for l in comparaison.dictionnaire()["reversion"]["regimes"]
              if l["regime"] == regime)
    pension, = (p for p in comparaison.actuel.pensions_par_regime if p.regime == regime)
    coefficient = pension.abattement_des_points
    assert 0.5 < coefficient < 1.0
    assert ligne["montant"] == pytest.approx(0.60 * ligne["base"] / coefficient)
    assert ligne["abattement_repris"] == pytest.approx(ligne["base"] / coefficient
                                                       - ligne["base"])


# -- la base des professions libérales -------------------------------------------------

# L. 643-7, depuis le 1er janvier 2004 (loi n° 2003-775, article 91 ;
# LEGIARTI000006743799, puis LEGIARTI000019959385 au 1er janvier 2010) : « En
# cas de décès de l'assuré, son conjoint survivant a droit à une pension de
# réversion dans les conditions prévues aux articles L. 353-1, L. 353-2,
# L. 353-3 » et, depuis 2010, « L. 353-6 ». Le simulateur d'info-retraite
# (22 novembre 2026, R3 à R24, R49 à R51) le dit pour les dix sections : 54 %,
# à 55 ans, sous le plafond de 25 001,60 €.

def test_la_base_des_liberaux_reverse_comme_le_regime_general(simulateur):
    """R4 : le médecin touchait 1 000 € de base par mois ; sa veuve, née le
    15 mars 1960, seule, sous le plafond, reçoit 540 € par mois, 54 % ; 6 480 €
    par an. Ses ressources, 15 000 €, la laissent sous le plafond de 2026 et
    au-dessus de celui de la majoration de 11,1 %. Jusqu'au 22 novembre 2026,
    le modèle n'en servait rien, motif « non_portee »."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-03-10",
                         mariage="1985-06", ressources=15000.0)
    ligne, = _lignes(simulateur, carriere, [("cnavpl", 12000.0)], 2026)
    assert ligne == ("cnavpl", 0.54, 6480.0, "servie", "minimum_2026", "2026-04-01")


def test_la_base_des_liberaux_attend_cinquante_cinq_ans(simulateur):
    """R49 : la survivante de 52 ans « n'a pas encore atteint l'âge requis
    (55 ans) » ; la réversion prend effet au premier jour du mois qui suit son
    anniversaire (R. 353-7)."""
    carriere = _carriere(simulateur, 1968, 58.0, "1974-03-15", "2026-03-10",
                         mariage="2000-06", ressources=15000.0)
    ligne, = _lignes(simulateur, carriere, [("cnavpl", 12000.0)], 2026)
    assert (ligne[0], ligne[3], ligne[5]) == ("cnavpl", "servie", "2029-04-01")


def test_la_base_des_liberaux_s_arrete_au_plafond_de_ressources(simulateur):
    """R51 : au-dessus de 25 001,60 € de ressources, « vous ne pouvez pas
    bénéficier d'une réversion, en raison de vos ressources » ; sous le plafond,
    la réversion est réduite du dépassement (L. 353-1)."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-03-10",
                         mariage="1985-06", ressources=26000.0)
    ligne, = _lignes(simulateur, carriere, [("cnavpl", 12000.0)], 2026)
    assert (ligne[0], ligne[2], ligne[3]) == ("cnavpl", 0.0, "ecretee")
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-03-10",
                         mariage="1985-06", ressources=20000.0)
    ligne, = _lignes(simulateur, carriere, [("cnavpl", 12000.0)], 2026)
    assert (ligne[2], ligne[3]) == (5001.60, "ecretee")
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-03-10",
                         mariage="1985-06", ressources=25000.0)
    ligne, = _lignes(simulateur, carriere, [("cnavpl", 12000.0)], 2026)
    assert (ligne[2], ligne[3]) == (1.60, "ecretee")


def test_le_survivant_d_un_deces_d_avant_2009_garde_cinquante_et_un_ans(simulateur):
    """Le renvoi suit le régime général jusqu'à l'âge : décédé en 2008, le libéral
    laisse la réversion à sa veuve de 52 ans dès le mois qui suit (décret
    n° 2008-1509, article 2, II), à 54 %, sans la majoration de 11,1 %, qui
    n'existe pas avant 2010. Ses 5 000 € de ressources la laissent sous le plafond
    de 2008, 2 080 fois 8,71 €, 18 116,80 €."""
    carriere = _carriere(simulateur, 1950, 58.0, "1956-03-15", "2008-06-10",
                         mariage="1980-06", ressources=5000.0)
    ligne, = _lignes(simulateur, carriere, [("cnavpl", 12000.0)], 2008)
    assert ligne == ("cnavpl", 0.54, 6480.0, "servie", "age_51", "2008-07-01")


def test_la_base_des_liberaux_non_portee_ne_divise_pas_le_cumul_du_regime_general(
        simulateur):
    """Avant 2004, la limite forfaitaire de D. 355-1 se divise par le nombre des
    réversions de base servies : la ligne non portée de la base des libéraux
    n'en est pas une, et la réversion du régime général reste celle qu'il sert
    seul."""
    carriere = _carriere(simulateur, 1925, 65.0, "1935", "1999-03-10",
                         mariage="1955-06", ressources=6000.0)
    seul, = _lignes(simulateur, carriere, [("regime_general", 10000.0)], 1999)
    lignes = _lignes(simulateur, carriere,
                     [("regime_general", 10000.0), ("cnavpl", 8000.0)], 1999)
    assert [l for l in lignes if l[0] == "regime_general"] == [seul]


def test_les_reversions_de_la_base_des_liberaux_et_du_regime_general_se_cumulent_au_plafond(
        simulateur):
    """La réversion de chaque régime de base compte aux ressources de l'autre
    (R. 353-1, 2°) : 54 % de 8 000 € et de 10 000 €, 9 720 € ensemble, sous un
    plafond qui en laisse 10 001,60 € avec 15 000 € de ressources."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-03-10",
                         mariage="1985-06", ressources=15000.0)
    lignes = _lignes(simulateur, carriere,
                     [("regime_general", 10000.0), ("cnavpl", 8000.0)], 2026)
    assert sorted((l[0], l[2], l[3]) for l in lignes) == [
        ("cnavpl", 4320.0, "servie"), ("regime_general", 5400.0, "servie")]


def test_avant_2004_la_base_des_liberaux_n_est_pas_encore_portee(simulateur):
    """Avant le 1er janvier 2004, l'allocation de réversion de D. 643-5 (la moitié,
    à 65 ans, deux ans de mariage, une limite de cumul) n'est pas servie : la
    ligne le dit."""
    carriere = _carriere(simulateur, 1925, 65.0, "1928", "1995-03-10", mariage="1950-06")
    ligne, = _lignes(simulateur, carriere, [("cnavpl", 12000.0)], 1995)
    assert (ligne[0], ligne[2], ligne[3]) == ("cnavpl", 0.0, "non_portee")


# -- la complémentaire des chirurgiens-dentistes et des sages-femmes ----------------------

@pytest.mark.parametrize("deces, conjoint, base, attendu, version, effet", [
    # Les deux cas posés de la note du 5 novembre 2026 (action 130) : 60 % ×
    # 6 912,27 = 4 147,36 ; 60 % × 9 423,69 = 5 654,21.
    ("2020-06-15", "1952", 6912.27, 4147.36, "statuts_de_2011", "2020-07-01"),
    ("2030-06-15", "1958", 9423.69, 5654.21, "reglement_de_2026", "2030-07-01"),
    # La survivante de soixante ans « reçoit à 65 ans » : née le 10 mars 1960,
    # au premier jour du mois qui suit ses soixante-cinq ans.
    ("2020-06-15", "1960-03-10", 6912.27, 4147.36, "statuts_de_2011", "2025-04-01"),
    # Les statuts de 2007, en vigueur le 11 octobre 2007 : 60 % × 5 000 = 3 000.
    ("2009-03-10", "1940", 5000.0, 3000.0, "statuts_de_2007", "2009-04-01"),
])
def test_la_carcdsf_reverse_soixante_pour_cent_a_soixante_cinq_ans(
        simulateur, deces, conjoint, base, attendu, version, effet):
    """Statuts de 2007, articles 39 et 48 (arrêté du 1er octobre 2007,
    JORFARTI000002063756) ; de 2011, articles 32 et 41 (arrêté du 13 avril
    2011, JORFARTI000023909792) ; règlement de 2026, articles 9 et 18 (arrêté
    du 10 juillet 2026, JORFARTI000054435749) : le conjoint survivant « reçoit
    à 65 ans […] une retraite de réversion du régime complémentaire », « égale
    à 60 % de la retraite complémentaire versée ou qui aurait été versée au
    titulaire ». Jusqu'au 14 novembre 2026, le modèle n'en servait rien, motif
    « non_portee »."""
    carriere = _carriere(simulateur, 1935, 65.0, conjoint, deces, mariage="1975-06")
    ligne, = _lignes(simulateur, carriere, [("carcdsf_complementaire", base)],
                     min(int(deces[:4]), 2026))
    assert ligne == ("carcdsf_complementaire", 0.60, attendu, "servie", version, effet)


@pytest.mark.parametrize("mariage, enfants, servie", [
    ("2018-05", 0, True),
    ("2019-01", 0, False),
    ("2019-01", 1, True),
])
def test_la_carcdsf_demande_deux_ans_de_mariage_sauf_enfant(simulateur, mariage, enfants,
                                                            servie):
    """Statuts de 2011, article 33 : « La retraite de réversion n'est accordée
    au conjoint survivant que si la date du mariage a précédé de deux ans au
    moins la date du décès. Toutefois, aucune condition de durée de mariage ne
    sera exigée s'il existe un enfant issu du mariage ». Mort le 15 juin 2020 :
    marié en mai 2018, tout ; en janvier 2019, rien ; avec un enfant, tout."""
    carriere = _carriere(simulateur, 1950, 65.0, "1952", "2020-06-15", mariage=mariage,
                         enfants=enfants)
    ligne, = _lignes(simulateur, carriere, [("carcdsf_complementaire", 6912.27)], 2020)
    assert ligne[2:4] == ((4147.36, "servie") if servie else (0.0, "mariage"))


@pytest.mark.parametrize("union, motif", [("mariage", "remariage"), ("pacs", "servie")])
def test_la_reversion_de_la_carcdsf_se_perd_au_remariage(simulateur, union, motif):
    """Article 33 : « La retraite de réversion est supprimée en cas de
    remariage. » La survivante née en mars 1960, remariée en mai 2022, n'a
    rien à ses soixante-cinq ans ; un pacte civil ne lui retire rien."""
    carriere = _carriere(simulateur, 1950, 65.0, "1960-03-10", "2020-06-15",
                         mariage="1985-06", nouvelle_union=union, union_depuis="2022-05-10")
    ligne, = _lignes(simulateur, carriere, [("carcdsf_complementaire", 6912.27)], 2020)
    assert ligne[3] == motif


@pytest.mark.parametrize("remariage, part", [(None, 240 / 360), ("1990-01", 1.0)])
def test_la_reversion_de_la_carcdsf_se_partage_avec_l_ex_conjoint_non_remarie(
        simulateur, remariage, part):
    """Articles 34 et 35 : « L'ex-conjoint divorcé non remarié est assimilé à
    un conjoint survivant », et la pension « est partagée entre eux […] au
    prorata de la durée respective de chaque mariage. Cette durée est calculée
    de date à date. » 240 mois avec la survivante, 120 avec la précédente :
    les deux tiers ; tout, quand la précédente s'est remariée."""
    carriere = _carriere(simulateur, 1950, 65.0, "1952", "2020-06-10", mariage="2000-06",
                         ex_conjoints=({"naissance": "1951", "mariage": "1975-06",
                                        "divorce": "1985-06", "remariage": remariage},))
    ligne, = reversion(simulateur.scenario_actuel,
                       [("carcdsf_complementaire", 6912.27, HAUTE)], carriere, 2020).regimes
    assert ligne.part == pytest.approx(part)
    assert ligne.montant == pytest.approx(0.60 * 6912.27 * part)


def test_la_bonification_pour_trois_enfants_suit_la_reversion_de_la_carcdsf(simulateur):
    """Article 42 : « La bonification de 10 % pour enfants à charge élevés,
    mentionnée à l'article 22, s'applique aux pensions de réversion versées au
    conjoint survivant ». La pension de 6 912,27 euros, majorée de 691,23
    euros : 60 % × 6 912,27 × 1,10 = 4 562,10 euros."""
    carriere = _carriere(simulateur, 1950, 65.0, "1952", "2020-06-15", mariage="1975-06",
                         enfants=3)
    ligne, = reversion(simulateur.scenario_actuel,
                       [("carcdsf_complementaire", 6912.27, HAUTE)], carriere, 2020,
                       majorations={"carcdsf_complementaire": 691.227}).regimes
    assert round(ligne.montant, 2) == 4562.10
    assert ligne.majoration == pytest.approx(414.7362)


def test_avant_le_11_octobre_2007_la_reversion_de_la_carcdsf_n_est_pas_portee(simulateur):
    """Le règlement de 1955 et ses modifications ne sont à l'index du Journal
    officiel que par des notices : la réversion d'un décès d'avant les statuts
    de 2007, en vigueur le 11 octobre, n'est pas servie, et sa ligne le dit."""
    carriere = _carriere(simulateur, 1935, 65.0, "1940", "2007-10-10", mariage="1975-06")
    assert _lignes(simulateur, carriere, [("carcdsf_complementaire", 5000.0)], 2007) == [
        ("carcdsf_complementaire", 0.0, 0.0, "non_portee", None, None)]


#: Un chirurgien-dentiste né le 1er juin 1950, installé à vingt-cinq ans, parti
#: à soixante-cinq ans, mort en juin 2020 ; son épouse, née en 1952, mariée en
#: 1975.
DENTISTE = {"statut": "chirurgien_dentiste_ou_sage_femme", "naissance": "1950-06-01",
            "debut": "25", "liquidation": "65", "deces": "2020-06", "conjoint": "1952",
            "mariage": "1975"}


def test_les_deux_moteurs_servent_la_reversion_du_dentiste(saisies):
    """La veuve de soixante-huit ans du dentiste reçoit, au premier jour du
    mois qui suit le décès, 60 % de sa retraite complémentaire (statuts de
    2011, articles 32 et 41), 10 % de plus avec trois enfants (article 42), et
    rien quand le mariage a moins de deux ans (article 33) : le portage le
    sert, et le témoin des servis le fige."""
    from outils_pont import servi_et_fige

    requetes = {"seule": DENTISTE, "trois_enfants": {**DENTISTE, "enfants": "3"},
                "mariee_en_2019": {**DENTISTE, "mariage": "2019"}}
    servis, refus = servi_et_fige(
        [{"cle": cle, "requete": requete} for cle, requete in requetes.items()])
    assert refus == {}, refus

    def ligne(sortie):
        return next(l for l in sortie["regimes"] if l["regime"] == "carcdsf_complementaire")

    entieres = {cle: ligne(_sortie(saisies, requete)) for cle, requete in requetes.items()}
    for cle, entiere in entieres.items():
        assert ligne(servis[cle]["reversion"])["montant"] == entiere["montant"], cle
    seule = entieres["seule"]
    assert (seule["taux"], seule["motif"], seule["date_effet"]) == (0.60, "servie", "2020-07-01")
    assert seule["base"] > 0 and seule["montant"] == pytest.approx(0.60 * seule["base"])
    assert entieres["trois_enfants"]["montant"] == pytest.approx(0.60 * seule["base"] * 1.10)
    assert (entieres["mariee_en_2019"]["montant"], entieres["mariee_en_2019"]["motif"]) == (
        0.0, "mariage")


# -- la complémentaire des agents généraux d'assurance ----------------------------------

@pytest.mark.parametrize("deces, conjoint, base, attendu, version, effet", [
    # L'agent servi au taux plein de la ligne 27 de la file (action 130),
    # 14 984,97 euros par an : 60 % × 14 984,97 = 8 990,98.
    ("2020-06-15", "1952", 14984.97, 8990.98, "statuts_de_2011", "2020-07-01"),
    # Celui de la ligne 28, sa pension prorogée de 10 % comprise, 26 068,01
    # euros : 60 % × 26 068,01 = 15 640,81.
    ("2030-06-15", "1958", 26068.01, 15640.81, "reglement_de_2026", "2030-07-01"),
    # Le conjoint doit « être âgé d'au moins 65 ans » : née le 10 mars 1960, au
    # premier jour du mois qui suit ses soixante-cinq ans.
    ("2020-06-15", "1960-03-10", 14984.97, 8990.98, "statuts_de_2011", "2025-04-01"),
    # Les statuts de 2011, en vigueur le 1er juillet 2011 : 60 % × 10 000.
    ("2011-07-01", "1940", 10000.0, 6000.0, "statuts_de_2011", "2011-08-01"),
])
def test_la_cavamac_reverse_soixante_pour_cent_a_soixante_cinq_ans(
        simulateur, deces, conjoint, base, attendu, version, effet):
    """Statuts de 2011, articles 22 et 23 (arrêté du 23 juin 2011,
    JORFARTI000024270173) ; règlement de 2026, articles 11 et 12 (arrêté du 10
    juillet 2026, JORFARTI000054436046) : le conjoint survivant « âgé d'au
    moins 65 ans » a droit « à une pension de réversion calculée sur soixante
    pour cent (60 %) des points de retraite acquis par l'adhérent décédé »,
    qui « bénéficie du coefficient de prorogation ». Jusqu'au 14 novembre
    2026, le modèle n'en servait rien, motif « non_portee »."""
    carriere = _carriere(simulateur, 1935, 65.0, conjoint, deces, mariage="1975-06")
    ligne, = _lignes(simulateur, carriere, [("cavamac_complementaire", base)],
                     min(int(deces[:4]), 2026))
    assert ligne == ("cavamac_complementaire", 0.60, attendu, "servie", version, effet)


@pytest.mark.parametrize("mariage, enfants, servie", [
    ("2018-05", 0, True),
    ("2019-01", 0, False),
    ("2019-01", 1, True),
])
def test_la_cavamac_demande_deux_ans_de_mariage_sauf_enfant(simulateur, mariage, enfants,
                                                            servie):
    """Statuts de 2011, article 22 : « être marié depuis deux ans au moins au
    moment du décès de l'adhérent ou qu'un enfant au moins, né ou à naître,
    soit issu de leur union ». Mort le 15 juin 2020 : marié en mai 2018, tout ;
    en janvier 2019, rien ; avec un enfant, tout."""
    carriere = _carriere(simulateur, 1950, 65.0, "1952", "2020-06-15", mariage=mariage,
                         enfants=enfants)
    ligne, = _lignes(simulateur, carriere, [("cavamac_complementaire", 14984.97)], 2020)
    assert ligne[2:4] == ((8990.98, "servie") if servie else (0.0, "mariage"))


@pytest.mark.parametrize("union", ["mariage", "pacs"])
def test_la_reversion_de_la_cavamac_survit_au_remariage(simulateur, union):
    """Ni les statuts de 2011 ni le règlement de 2026 ne retirent la réversion
    au survivant remarié, et la caisse le dit : « Le remariage du bénéficiaire
    ne suspend pas le versement de la pension de réversion RCO. » La
    survivante née en mars 1960, remariée en mai 2022, est servie à ses
    soixante-cinq ans."""
    carriere = _carriere(simulateur, 1950, 65.0, "1960-03-10", "2020-06-15",
                         mariage="1985-06", nouvelle_union=union, union_depuis="2022-05-10")
    ligne, = _lignes(simulateur, carriere, [("cavamac_complementaire", 14984.97)], 2020)
    assert ligne[2:] == (8990.98, "servie", "statuts_de_2011", "2025-04-01")


@pytest.mark.parametrize("remariage", [None, "1990-01"])
def test_la_reversion_de_la_cavamac_se_partage_avec_l_ex_conjoint_meme_remarie(
        simulateur, remariage):
    """Articles 22 et 25 : « Le conjoint divorcé est assimilé à un conjoint
    survivant », sans qu'il lui soit demandé de ne pas s'être remarié, et la
    pension « est partagée entre son conjoint survivant et le ou les
    précédents conjoints divorcés au prorata de la durée respective de chaque
    mariage. Cette durée, déterminée de date à date, est arrondie au nombre de
    mois inférieur. » 240 mois avec la survivante, 120 avec la précédente :
    les deux tiers, que la précédente se soit remariée ou non."""
    carriere = _carriere(simulateur, 1950, 65.0, "1952", "2020-06-10", mariage="2000-06",
                         ex_conjoints=({"naissance": "1951", "mariage": "1975-06",
                                        "divorce": "1985-06", "remariage": remariage},))
    ligne, = reversion(simulateur.scenario_actuel,
                       [("cavamac_complementaire", 14984.97, HAUTE)], carriere, 2020).regimes
    assert ligne.part == pytest.approx(240 / 360)
    assert ligne.montant == pytest.approx(0.60 * 14984.97 * 240 / 360)


def test_la_majoration_pour_trois_enfants_suit_la_reversion_de_la_cavamac(simulateur):
    """Article 18 : « Le nombre des points de retraite acquis dans le présent
    régime est majoré de 10 % au profit de l'adhérent ayant eu au moins trois
    enfants », et la réversion se calcule sur 60 % de ces points (article 23) ;
    la caisse : « A ce montant s'ajoutent éventuellement : la majoration pour
    enfants de 10 % ». La pension de 14 984,97 euros, majorée de 1 498,50
    euros : 60 % × 14 984,97 × 1,10 = 9 890,08 euros."""
    carriere = _carriere(simulateur, 1950, 65.0, "1952", "2020-06-15", mariage="1975-06",
                         enfants=3)
    ligne, = reversion(simulateur.scenario_actuel,
                       [("cavamac_complementaire", 14984.97, HAUTE)], carriere, 2020,
                       majorations={"cavamac_complementaire": 1498.497}).regimes
    assert round(ligne.montant, 2) == 9890.08
    assert ligne.majoration == pytest.approx(899.0982)


def test_avant_le_1er_juillet_2011_la_reversion_de_la_cavamac_n_est_pas_portee(simulateur):
    """Les statuts d'avant ceux de 2011, publiés au Bulletin officiel, ne sont
    pas à l'index du Journal officiel : la réversion d'un décès d'avant le
    1er juillet 2011 n'est pas servie, et sa ligne le dit."""
    carriere = _carriere(simulateur, 1935, 65.0, "1940", "2011-06-30", mariage="1975-06")
    assert _lignes(simulateur, carriere, [("cavamac_complementaire", 10000.0)], 2011) == [
        ("cavamac_complementaire", 0.0, 0.0, "non_portee", None, None)]


#: Un agent général d'assurance né le 1er juin 1950, installé à vingt-cinq ans,
#: parti à soixante-sept ans, mort en juin 2020 ; son épouse, née en 1952,
#: mariée en 1975.
AGENT_GENERAL = {"statut": "agent_general_assurance", "naissance": "1950-06-01",
                 "debut": "25", "liquidation": "67", "deces": "2020-06", "conjoint": "1952",
                 "mariage": "1975"}


def test_les_deux_moteurs_servent_la_reversion_de_l_agent_general(saisies):
    """La veuve de soixante-huit ans de l'agent général reçoit, au premier
    jour du mois qui suit le décès, 60 % de sa retraite complémentaire
    (statuts de 2011, articles 22 à 24), 10 % de plus avec trois enfants
    (article 18), et rien quand le mariage a moins de deux ans (article 22) :
    le portage le sert, et le témoin des servis le fige."""
    from outils_pont import servi_et_fige

    requetes = {"seule": AGENT_GENERAL, "trois_enfants": {**AGENT_GENERAL, "enfants": "3"},
                "mariee_en_2019": {**AGENT_GENERAL, "mariage": "2019"}}
    servis, refus = servi_et_fige(
        [{"cle": cle, "requete": requete} for cle, requete in requetes.items()])
    assert refus == {}, refus

    def ligne(sortie):
        return next(l for l in sortie["regimes"] if l["regime"] == "cavamac_complementaire")

    entieres = {cle: ligne(_sortie(saisies, requete)) for cle, requete in requetes.items()}
    for cle, entiere in entieres.items():
        assert ligne(servis[cle]["reversion"])["montant"] == entiere["montant"], cle
    seule = entieres["seule"]
    assert (seule["taux"], seule["motif"], seule["date_effet"]) == (0.60, "servie", "2020-07-01")
    assert seule["base"] > 0 and seule["montant"] == pytest.approx(0.60 * seule["base"])
    # Avec trois enfants, la pension de l'agent n'est pas la même au centime :
    # la réversion se lit sur la sienne.
    trois = entieres["trois_enfants"]
    assert trois["base"] > 0 and trois["montant"] == pytest.approx(0.60 * trois["base"] * 1.10)
    assert (entieres["mariee_en_2019"]["montant"], entieres["mariee_en_2019"]["motif"]) == (
        0.0, "mariage")


# -- la complémentaire et l'ASV des médecins (CARMF) ----------------------------------

@pytest.mark.parametrize("regime, base, taux, attendu", [
    # L'exemple du simulateur de réversion d'info-retraite (22 novembre 2026) :
    # 800 € par mois de complémentaire, 480 € reversés ; 400 € d'ASV, 200 €.
    ("carmf_complementaire", 9600.0, 0.60, 5760.0),
    ("asv_conventionnes", 4800.0, 0.50, 2400.0),
])
def test_la_carmf_reverse_soixante_et_cinquante_pour_cent_a_soixante_deux_ans(
        simulateur, regime, base, taux, attendu):
    """Règlements de la CARMF, annexe de l'arrêté du 10 juillet 2026
    (JORFARTI000054435859) : le conjoint survivant « bénéficie de la retraite
    complémentaire » s'il est « âgé d'au moins soixante-deux ans » et « marié
    depuis deux ans au moins », « égale à 60 % de la retraite complémentaire
    versée au médecin » (articles 10 et 16) ; les prestations complémentaires
    « sont réversibles à raison de 50 % » aux mêmes âge et mariage (article 6
    du règlement des prestations complémentaires de vieillesse). La veuve née
    le 15 mars 1960 d'un médecin mort le 15 novembre 2026 est servie le
    1er décembre. Jusqu'au 22 novembre 2026, le modèle n'en servait rien, motif
    « non_portee »."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-11-15",
                         mariage="1985-06")
    ligne, = _lignes(simulateur, carriere, [(regime, base)], 2026)
    assert ligne == (regime, taux, attendu, "servie", "reglement_de_2026", "2026-12-01")


@pytest.mark.parametrize("regime, base, taux, attendu", [
    ("carmf_complementaire", 9600.0, 0.60, 5760.0),
    ("asv_conventionnes", 4800.0, 0.50, 2400.0),
])
def test_la_reversion_de_la_carmf_attend_les_soixante_deux_ans_du_survivant(
        simulateur, regime, base, taux, attendu):
    """La survivante née le 20 janvier 1970, qui a 56 ans au décès, est
    servie au premier jour du mois qui suit ses soixante-deux ans, le
    1er février 2032 : le guide de la caisse de juin 2026 sert la rente
    temporaire « jusqu'au 1er jour du mois qui suit son 62e anniversaire, âge
    à partir duquel les droits à la pension de réversion sont établis
    automatiquement dans les régimes complémentaire et ASV » (le simulateur la
    refuse, « l'âge requis »)."""
    carriere = _carriere(simulateur, 1960, 64.0, "1970-01-20", "2026-11-15",
                         mariage="1995-06")
    ligne, = _lignes(simulateur, carriere, [(regime, base)], 2026)
    assert ligne == (regime, taux, attendu, "servie", "reglement_de_2026", "2032-02-01")


@pytest.mark.parametrize("regime, base, taux, attendu", [
    ("carmf_complementaire", 9600.0, 0.60, 5760.0),
    ("asv_conventionnes", 4800.0, 0.50, 2400.0),
])
@pytest.mark.parametrize("naissance, conjoint, deces, version, effet", [
    # Soixante-quatre ans au décès : le mois qui suit.
    (1928, "1930-05-10", "1995-02-20", "soixante_ans_de_1981", "1995-03-01"),
    # Soixante ans le 20 octobre 2024, avant l'arrêté.
    (1955, "1964-10-20", "2023-05-10", "soixante_ans_de_1981", "2024-11-01"),
    # Soixante ans le 15 mars 2025, après lui : soixante-deux ans, deux ans plus tard.
    (1955, "1965-03-15", "2023-05-10", "soixante_ans_de_1981", "2027-04-01"),
    # Soixante et un ans au décès de juin 2025 : soixante-deux ans le 10 mars 2026.
    (1955, "1964-03-10", "2025-06-05", "soixante_deux_ans_de_2025", "2026-04-01"),
    (1955, "1960-03-15", "2026-07-17", "soixante_deux_ans_de_2025", "2026-08-01"),
])
def test_la_reversion_de_la_carmf_s_ouvre_a_soixante_ans_jusqu_en_janvier_2025(
        simulateur, regime, base, taux, attendu, naissance, conjoint, deces, version, effet):
    """La caisse publie sa règle : « Âge 60 ans », « Taux de réversion RCV : 60 %, ASV : 50 % »,
    « 2 ans (sauf dérogations statutaires) » de mariage (octobre 2009, et de même en 2008, 2011,
    2016, 2021 et 2024). L'arrêté du 7 janvier 2025, publié le 10, l'a portée à soixante-deux
    ans : à l'article 36 des statuts du régime complémentaire, « les mots : « de 60 » sont
    remplacés par les mots : « d'au moins soixante-deux » », et à l'article 15 de l'ASV, « le
    mot : « 60 » est remplacé par le mot : « soixante-deux » » (JORFARTI000050962838, II, 2°, et
    IV, 4°). L'âge est celui des statuts en vigueur quand la réversion prend effet. Jusqu'au
    28 décembre 2026, le modèle ne servait rien des décès d'avant le 18 juillet 2026."""
    carriere = _carriere(simulateur, naissance, 65.0, conjoint, deces, mariage="1985-06")
    ligne, = _lignes(simulateur, carriere, [(regime, base)], int(deces[:4]))
    assert ligne == (regime, taux, attendu, "servie", version, effet)


@pytest.mark.parametrize("regime, deces, motif", [
    ("carmf_complementaire", "1980-12-31", "non_portee"),
    ("carmf_complementaire", "1981-01-10", "servie"),
    ("asv_conventionnes", "1981-03-27", "non_portee"),
    ("asv_conventionnes", "1981-03-28", "servie"),
])
def test_avant_1981_la_reversion_de_la_carmf_n_est_pas_portee(simulateur, regime, deces, motif):
    """La complémentaire reverse 60 % depuis 1981 : « 1972 - Le taux de réversion est porté de
    50 à 55 % (et de 55 à 60 % à partir de 1977 à raison de 1 % par an) », « 1978 - L'âge de la
    réversion est réduit à 60 ans » (CARMF, mars 2008). À l'ASV, l'arrêté du 11 mars 1981,
    publié le 27, « abaisse […] l'âge d'attribution de la pension de réversion de 65 à 60 ans »
    (rapport du directeur pour 2016, p. 67). Avant, les conditions ne sont lues qu'en partie : la
    ligne le dit, sans montant."""
    carriere = _carriere(simulateur, 1912, 65.0, "1914", deces, mariage="1940-06")
    ligne, = _lignes(simulateur, carriere, [(regime, 9600.0)], int(deces[:4]))
    assert ligne[3] == motif


@pytest.mark.parametrize("mariage, enfants, servie", [
    ("2024-10", 0, True),
    ("2025-01", 0, False),
    ("2025-01", 1, True),
])
def test_la_carmf_demande_deux_ans_de_mariage_sauf_enfant(simulateur, mariage, enfants,
                                                          servie):
    """Article 10 : « Etre marié depuis deux ans au moins au moment du décès du
    médecin » ; « La clause de délai de mariage ne joue pas s'il y a au moins
    un enfant né de l'union avec le médecin. » Mort le 15 novembre 2026 :
    marié en octobre 2024, tout ; en janvier 2025, rien ; avec un enfant,
    tout. L'ASV suit (article 6)."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-11-15",
                         mariage=mariage, enfants=enfants)
    lignes = _lignes(simulateur, carriere, [("carmf_complementaire", 9600.0),
                                            ("asv_conventionnes", 4800.0)], 2026)
    assert [ligne[2:4] for ligne in lignes] == (
        [(5760.0, "servie"), (2400.0, "servie")] if servie
        else [(0.0, "mariage"), (0.0, "mariage")])


@pytest.mark.parametrize("union, motif", [("mariage", "remariage"), ("pacs", "servie")])
def test_la_reversion_de_la_carmf_se_perd_au_remariage(simulateur, union, motif):
    """Article 13 : « Le remariage du conjoint survivant, ou de l'ex-conjoint
    divorcé, entraîne la perte du droit à la pension de réversion. » La
    survivante née en mars 1970, remariée en mai 2027, n'a rien à ses
    soixante-deux ans ; un pacte civil ne lui retire rien. L'ASV suit
    (article 7)."""
    carriere = _carriere(simulateur, 1960, 64.0, "1970-03-15", "2026-11-15",
                         mariage="1985-06", nouvelle_union=union, union_depuis="2027-05-10")
    lignes = _lignes(simulateur, carriere, [("carmf_complementaire", 9600.0),
                                            ("asv_conventionnes", 4800.0)], 2026)
    assert [ligne[3] for ligne in lignes] == [motif, motif]


@pytest.mark.parametrize("remariage, part", [(None, 240 / 360), ("1992-01", 1.0)])
def test_la_reversion_de_la_carmf_se_partage_avec_l_ex_conjoint_non_remarie(
        simulateur, remariage, part):
    """Article 12 : avec « un ou plusieurs précédents conjoints divorcés non
    remariés », la pension « est partagée entre eux, la part de chacun étant
    calculée au prorata de la durée respective de chaque mariage ». 240 mois
    avec la survivante, 120 avec la précédente : les deux tiers ; tout, quand
    la précédente s'est remariée."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-11-10",
                         mariage="2006-11",
                         ex_conjoints=({"naissance": "1956", "mariage": "1980-06",
                                        "divorce": "1990-06", "remariage": remariage},))
    ligne, = reversion(simulateur.scenario_actuel,
                       [("carmf_complementaire", 9600.0, HAUTE)], carriere, 2026).regimes
    assert ligne.part == pytest.approx(part)
    assert ligne.montant == pytest.approx(0.60 * 9600.0 * part)


@pytest.mark.parametrize("regime, taux", [("carmf_complementaire", 0.60),
                                          ("asv_conventionnes", 0.50)])
def test_la_majoration_pour_trois_enfants_suit_la_reversion_de_la_carmf(simulateur, regime,
                                                                       taux):
    """Article 23 : « Le montant total de la pension est majoré de 10 % au
    profit des allocataires ayant eu au moins trois enfants », au titre des
    dispositions communes au médecin et au conjoint survivant ; article 8 du
    règlement des prestations complémentaires, de même. La pension de
    9 600 euros, majorée de 960 : 60 % × 10 560 = 6 336 euros ; l'ASV de
    4 800, majorée de 480 : 50 % × 5 280 = 2 640 euros."""
    base = 9600.0 if regime == "carmf_complementaire" else 4800.0
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-11-15",
                         mariage="1985-06", enfants=3)
    ligne, = reversion(simulateur.scenario_actuel, [(regime, base, HAUTE)], carriere, 2026,
                       majorations={regime: base * 0.10}).regimes
    assert round(ligne.montant, 2) == round(taux * base * 1.10, 2)


@pytest.mark.parametrize("naissance, age, titre, coefficient, reverse", [
    # Le 1er juin 2014, à soixante-deux ans : 15 % de minoration, que la veuve ne porte pas.
    ("1952-05-10", "62", {}, 0.85, 1.0),
    # Le 1er juin 2016, à soixante-cinq ans : rien à reprendre, ni rien à porter à 15 %.
    ("1951-05-10", "65", {}, 1.0, 1.0),
    # Le 1er juin 2020, à soixante-trois ans : trois trimestres civils après le 1er juillet
    # 2019, 3,75 %, portés à 15 %.
    ("1957-05-10", "63", {}, 1.0375, 1.15),
    # Le 1er juin 2018, à soixante-deux ans : aucune majoration, portée à 15 %.
    ("1956-05-10", "62", {}, 1.0, 1.15),
    # Inapte, ses 13 % n'atteignent pas non plus les 15 %.
    ("1956-05-10", "62", {"inaptitude": "oui"}, 1.13, 1.15),
    # Le 1er juin 2023, à soixante-six ans : plus de 15 %, que la réversion garde.
    ("1957-05-10", "66", {}, 1.1725, 1.1725),
])
@pytest.mark.parametrize("enfants", ["0", "3"])
def test_la_reversion_du_medecin_ne_porte_pas_la_minoration_de_son_depart(
        saisies, naissance, age, titre, coefficient, reverse, enfants):
    """« L'allocation du conjoint survivant d'un médecin retraité n'est pas minorée par le
    coefficient qui a pu être appliqué à la retraite du médecin ayant liquidé ses droits par
    anticipation avant le 1 er janvier 2017 […]. Lorsque le coefficient de majoration dont a
    bénéficié le médecin ayant liquidé ses droits à partir du 1 er janvier 2017 […] est
    inférieur à 15 %, ce coefficient est porté à 15 % pour le calcul de la pension de
    réversion. » (règlement de la complémentaire, article 16, et règlement des prestations
    complémentaires, article 6, JORFARTI000054435859.) La majoration de 10 % du survivant de
    trois enfants suit sa pension, ainsi reprise (articles 23 et 8)."""
    comparaison = saisies.simuler({
        "naissance": naissance, "liquidation": age, "statut": "medecin_liberal", "debut": "30",
        "salaire": "2", "enfants": enfants, "conjoint": "1955", "mariage": "1985-06",
        "deces": "2026-09-10", **titre})
    pensions = {p.regime: p for p in comparaison.actuel.pensions_par_regime}
    lignes = {l["regime"]: l for l in comparaison.dictionnaire()["reversion"]["regimes"]}
    for regime, taux in (("carmf_complementaire", 0.60), ("asv_conventionnes", 0.50)):
        servi = re.search(r"coefficient (?:d'anticipation|de majoration) ([0-9.]+)",
                          pensions[regime].detail)
        assert float(servi[1] if servi else 1.0) == pytest.approx(coefficient), regime
        ligne = lignes[regime]
        attendu = taux * ligne["base"] / coefficient * reverse
        assert ligne["montant"] == pytest.approx(
            attendu * (1.10 if enfants == "3" else 1.0)), regime
        assert ligne.get("abattement_repris", 0.0) == pytest.approx(
            ligne["base"] / coefficient * reverse - ligne["base"]), regime


@pytest.mark.parametrize("naissance, statut, debut, medecin, age, effet, reverse", [
    # La pension militaire dès mars 1995, celles du médecin le 1er avril 2017 : ses droits
    # sont liquidés « à partir du 1 er janvier 2017 ».
    ("1955-03-15", "militaire", "20", "40", "60", "2017-04-01", 1.15),
    # La pension de l'hôpital en 2022, celles du médecin attendues en 2028, après sa mort :
    # « d'un médecin non retraité » (article 17), qui n'a de majoration à porter à 15 %.
    ("1965-03-15", "fonctionnaire_hospitalier_actif", "22", "45", "57", "2028-01-01", None),
])
def test_la_reversion_du_medecin_lit_la_date_de_sa_propre_pension(
        saisies, naissance, statut, debut, medecin, age, effet, reverse):
    """Les pensions parties à des dates différentes : le minimum de 15 % est celui du médecin
    qui a liquidé ses droits de médecin depuis 2017, quand que soit partie la première de ses
    autres pensions, et non de celui qui meurt avant (relecture du 28 décembre 2026)."""
    comparaison = saisies.simuler({
        "naissance": naissance, "statut": statut, "debut": debut, "salaire": "2",
        "metier2_statut": "medecin_liberal", "metier2_debut": medecin, "liquidation": age,
        "conjoint": "1955", "mariage": "1985-06", "deces": "2026-09-10"})
    pensions = {p.regime: p for p in comparaison.actuel.pensions_par_regime}
    lignes = {l["regime"]: l for l in comparaison.dictionnaire()["reversion"]["regimes"]}
    for regime, taux in (("carmf_complementaire", 0.60), ("asv_conventionnes", 0.50)):
        assert pensions[regime].date_effet == effet, regime
        coefficient = pensions[regime].abattement_des_points
        ligne = lignes[regime]
        assert ligne["montant"] == pytest.approx(
            taux * ligne["base"] * (reverse / coefficient if reverse else 1.0)), regime


def test_la_reversion_d_un_deces_suppose_compte_la_majoration_minimale_du_medecin(saisies):
    """Sans décès déclaré, il est supposé « juste après le départ », et « la pension est celle
    que la page calcule » (présomption `deces_apres_le_depart`) : partie un mois après l'ASV,
    au trimestre civil, la complémentaire porte aussi ses 15 % (relecture du 28 décembre
    2026)."""
    comparaison = saisies.simuler({
        "naissance": "1964-04-15", "statut": "medecin_liberal", "debut": "30", "salaire": "2",
        "liquidation": "2027-03", "conjoint": "1964", "mariage": "1990-06"})
    pensions = {p.regime: p for p in comparaison.actuel.pensions_par_regime}
    lignes = {l["regime"]: l for l in comparaison.dictionnaire()["reversion"]["regimes"]}
    assert pensions["carmf_complementaire"].date_effet == "2027-04-01"
    # Soixante-deux ans le 15 avril 2026 : du 1er juillet, trois trimestres jusqu'au 1er avril
    # 2027, deux jusqu'au 1er mars.
    for regime, taux, coefficient in (("carmf_complementaire", 0.60, 1.0375),
                                      ("asv_conventionnes", 0.50, 1.025)):
        assert pensions[regime].abattement_des_points == pytest.approx(coefficient), regime
        assert lignes[regime]["montant"] == pytest.approx(
            taux * lignes[regime]["base"] / coefficient * 1.15), regime


# -- la caisse de retraites des membres du CESE ---------------------------------------
#
# Règlement de la caisse au 1er janvier 2025 (site du Conseil, empreinte
# sha256:348a9bc8…), articles 11, 12, 15, 18 et 19 ; celui du 16 novembre 2015,
# articles 10, 11, 14, 17 et 18, dit de même, sauf le plafond « après application
# des majorations pour enfants ».

def _reversion_du_cese(simulateur, carriere, base=12000.0, annee=2026, **options):
    ligne, = reversion(simulateur.scenario_actuel, [("cese_membres", base, HAUTE)],
                       carriere, annee, **options).regimes
    return ligne


def test_le_cese_reverse_la_moitie_de_la_pension_hors_majoration(simulateur):
    """Article 19 : la pension du conjoint survivant d'un ancien membre « est
    égale à 50 % soit de la pension, ou de l'allocation, hors majoration dont
    jouissait celui-ci » ; article 11 : à cinquante-cinq ans au moins. La veuve
    de 66 ans d'un ancien membre mort le 15 novembre 2026, 12 000 euros de
    pension : 6 000 euros au 1er décembre. Jusqu'au 4 décembre 2026, le modèle
    n'en servait rien, motif « non_portee »."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-11-15",
                         mariage="1985-06")
    ligne = _reversion_du_cese(simulateur, carriere, majorations={"cese_membres": 1200.0})
    assert (ligne.taux, round(ligne.montant, 2), ligne.motif, ligne.date_effet) == (
        0.50, 6000.0, "servie", "2026-12-01")


def test_la_reversion_du_cese_attend_les_cinquante_cinq_ans_du_survivant(simulateur):
    """Article 11 : « que l'intéressé justifie d'être âgé d'au-moins
    cinquante-cinq ans ». La veuve née le 20 janvier 1976 a 50 ans au décès :
    servie au 1er février 2031, le mois qui suit ses 55 ans."""
    carriere = _carriere(simulateur, 1960, 64.0, "1976-01-20", "2026-11-15",
                         mariage="1995-06")
    assert _reversion_du_cese(simulateur, carriere).date_effet == "2031-02-01"


@pytest.mark.parametrize("mariage, deces, enfants, servie", [
    # Parti en 2022 ; marié un an et demi avant : servie, malgré trois ans et
    # demi de mariage au décès.
    ("2020-06", "2023-11-15", 0, True),
    # Marié après le départ, trois ans et demi au décès : rien.
    ("2023-05", "2026-11-15", 0, False),
    # Le même, un enfant issu du mariage : servie.
    ("2023-05", "2026-11-15", 1, True),
    # Marié après le départ, quatre ans au décès : servie.
    ("2022-10", "2026-11-15", 0, True),
    # Marié six mois avant le départ, trois ans et demi au décès : rien.
    ("2021-08", "2025-02-15", 0, False),
])
def test_la_condition_de_mariage_du_cese(simulateur, mariage, deces, enfants, servie):
    """Article 11 : « que le mariage soit antérieur d'un an à la date de
    liquidation de la pension du conseiller ou à défaut, soit antérieur d'au
    moins quatre ans au décès de celui-ci » ; un enfant issu du mariage lève
    la condition. Ancien membre né en janvier 1955, parti à 67 ans."""
    carriere = _carriere(simulateur, 1955, 67.0, "1958-03-15", deces, mariage=mariage,
                         enfants=enfants)
    ligne = _reversion_du_cese(simulateur, carriere)
    assert (round(ligne.montant, 2), ligne.motif) == (
        (6000.0, "servie") if servie else (0.0, "mariage"))


def test_la_reversion_du_cese_est_majoree_de_dix_pour_cent_pour_trois_enfants(simulateur):
    """Article 18 : « Les pensions normales et les pensions de réversion sont
    majorées de 10 % pour trois enfants, au moins, élevés jusqu'à l'âge de
    16 ans ». La moitié de 12 000 euros, hors la majoration du défunt, puis
    10 % : 6 600 euros."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-11-15",
                         mariage="1985-06", enfants=3)
    ligne = _reversion_du_cese(simulateur, carriere, majorations={"cese_membres": 1200.0})
    assert round(ligne.montant, 2) == 6600.0
    assert round(ligne.majoration, 2) == 600.0


def _demi_smic(simulateur, annee):
    """La moitié du SMIC mensuel brut (35 × 52 / 12 heures), par an : 910 heures."""
    return 12 * (35 * 52 / 12) / 2 * simulateur.macro.smic_horaire(annee)


@pytest.mark.parametrize("naissance, deces, plafonnee", [
    # Droits ouverts au décès, en 2026 : plafonnés.
    ("1960-03-15", "2026-11-15", True),
    # Droits ouverts au décès, le 1er février 2015 : non plafonnés.
    ("1950-03-15", "2015-01-15", False),
    # Décès de 2014, droits ouverts aux 55 ans du survivant, en 2016 : plafonnés.
    ("1961-01-20", "2014-12-15", True),
])
def test_la_reversion_du_cese_est_plafonnee_au_demi_smic_depuis_2015(simulateur, naissance,
                                                                      deces, plafonnee):
    """Article 19 : « Le montant mensuel brut de la pension dont les droits sont
    ouverts aux conjoints survivants des anciens membres du Conseil à compter du
    16 novembre 2015 ne peut excéder la moitié du salaire minimum de croissance
    mensuel brut en vigueur, après application des majorations pour enfants. »
    Une pension de 40 000 euros : 20 000 euros, ou le demi-SMIC."""
    carriere = _carriere(simulateur, 1945, 65.0, naissance, deces, mariage="1980-06")
    ligne = _reversion_du_cese(simulateur, carriere, base=40000.0)
    attendu = _demi_smic(simulateur, 2026) if plafonnee else 20000.0
    assert ligne.montant == pytest.approx(attendu, rel=1e-9)


def test_le_plafond_du_cese_compte_la_majoration_pour_enfants(simulateur):
    """Article 19 du règlement de 2025 : le demi-SMIC borne la pension « après
    application des majorations pour enfants ». Trois enfants, 40 000 euros de
    pension : 22 000 euros avant le plafond, le demi-SMIC après."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-11-15",
                         mariage="1985-06", enfants=3)
    ligne = _reversion_du_cese(simulateur, carriere, base=40000.0)
    assert ligne.montant == pytest.approx(_demi_smic(simulateur, 2026), rel=1e-9)


def test_l_ancien_membre_mort_avant_de_liquider_demande_quatre_ans_de_mariage(simulateur):
    """Article 11 : l'année de mariage compte avant « la date de liquidation de
    la pension du conseiller », et « à défaut » quatre ans au décès. L'ancien
    membre, sorti du Conseil, mort en 2026 avant son départ, marié depuis deux
    ans : rien."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1965, sexe="H", mois_naissance=1, age_liquidation=64.0,
        macro=simulateur.macro,
        metiers=[Metier("salarie_prive_cadre", 23.0, 2.0), Metier("membre_cese", 50.0, 1.0),
                 Metier("salarie_prive_cadre", 55.0, 2.0)],
        conjoint={"naissance": "1966-03-15", "sexe": "F", "mariage": "2024-06"},
        deces="2026-11-15")
    ligne = _reversion_du_cese(simulateur, carriere, base=3000.0, annee=2026,
                               avant_le_depart=True)
    assert (ligne.montant, ligne.motif) == (0.0, "mariage")


def test_la_reversion_du_cese_se_partage_avec_l_ex_conjoint(simulateur):
    """Article 15 : plusieurs conjoints, « survivants ou divorcés », se
    répartissent la pension « au prorata de la durée respective de chaque
    mariage » ; le divorcé remarié perd la sienne. 240 mois avec la
    survivante, 120 avec la précédente : les deux tiers."""
    carriere = _carriere(simulateur, 1955, 67.0, "1960-03-15", "2026-11-10",
                         mariage="2006-11",
                         ex_conjoints=({"naissance": "1956", "mariage": "1980-06",
                                        "divorce": "1990-06", "remariage": None},))
    ligne = _reversion_du_cese(simulateur, carriere)
    assert ligne.part == pytest.approx(240 / 360)
    assert ligne.montant == pytest.approx(6000.0 * 240 / 360)


def test_le_deces_en_exercice_au_cese_n_est_pas_porte(simulateur):
    """Article 12 : le conjoint d'un membre « décédé en exercice » a droit à
    « l'attribution immédiate » de 50 % de la pension « sans que ce montant
    puisse être inférieur au droit à pension normale pour cinq années de
    mandat » : le texte ne dit pas si le plancher vaut pour la pension du
    membre ou pour sa moitié. En attendant la décision du propriétaire, la
    ligne le dit, sans montant, plutôt que de servir la règle de l'article 11."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1965, sexe="H", mois_naissance=1, age_liquidation=64.0,
        macro=simulateur.macro,
        metiers=[Metier("salarie_prive_cadre", 23.0, 2.0), Metier("membre_cese", 56.0, 1.0)],
        conjoint={"naissance": "1966-03-15", "sexe": "F", "mariage": "1990-06"},
        deces="2023-06-15")
    ligne = _reversion_du_cese(simulateur, carriere, base=3000.0, annee=2023,
                               avant_le_depart=True)
    assert (ligne.montant, ligne.motif) == (0.0, "non_portee")



# -- la CCI de Paris : le régime spécial de son personnel (RSAV) -----------------------
#
# Règlement de 1997 annexé au décret n° 97-1325 (Bulletin officiel du ministère de
# l'emploi et de la solidarité, n° 98/01, p. 28), titre A, article 8 ; titre B,
# article 4 : « les pensions de réversion sont réglées dans les conditions et selon
# les modalités prévues au titre A » ; modifications du 19 juin 2000 (n° 2001-21,
# p. 1394), qui y font entrer le partenaire d'un pacte civil de solidarité.

def _reversion_de_la_cci(simulateur, carriere, base=20000.0, annee=2026, **options):
    ligne, = reversion(simulateur.scenario_actuel, [("cci_paris", base, HAUTE)],
                       carriere, annee, **options).regimes
    return ligne


@pytest.mark.parametrize("conjoint, taux, montant, effet", [
    # 66 ans au décès : « si la demande est effectuée à l'âge de cinquante-cinq
    # ans, la pension de réversion est égale à 55 % ».
    ("1960-03-15", 0.55, 11000.0, "2026-12-01"),
    # 52 ans : « si le survivant demande à bénéficier de la pension de réversion
    # dès l'âge de cinquante ans, celle-ci se monte à 50 % », demandée tout de suite.
    ("1974-03-15", 0.50, 10000.0, "2026-12-01"),
    # 45 ans : rien avant cinquante ans, 50 % au mois qui suit.
    ("1981-03-10", 0.50, 10000.0, "2031-04-01"),
])
def test_la_cci_reverse_cinquante_ou_cinquante_cinq_pour_cent_selon_l_age(
        simulateur, conjoint, taux, montant, effet):
    """Titre A, article 8, I : le taux tient à l'âge de la demande. Ancien agent
    né en 1940, parti à 60 ans, mort le 15 novembre 2026 avec 20 000 euros de
    pension, marié en 1985 ; jusqu'au 4 décembre 2026, le modèle n'en servait
    rien, motif « non_portee »."""
    carriere = _carriere(simulateur, 1940, 60.0, conjoint, "2026-11-15", mariage="1985-06")
    ligne = _reversion_de_la_cci(simulateur, carriere)
    assert (ligne.taux, round(ligne.montant, 2), ligne.motif, ligne.date_effet) == (
        taux, montant, "servie", effet)


@pytest.mark.parametrize("mariage, enfants, servie", [
    # Quatre ans et onze mois de mariage au décès : rien.
    ("2021-12", 0, False),
    # Le texte ne lève pas la condition pour un enfant.
    ("2021-12", 1, False),
    # Cinq ans : servie.
    ("2021-11", 0, True),
])
def test_la_cci_demande_cinq_ans_de_mariage(simulateur, mariage, enfants, servie):
    """Titre A, article 8, I : « sous réserve d'une durée de mariage ou de
    concubinage d'au moins 5 ans ». Décès le 15 novembre 2026, veuve de 66 ans."""
    carriere = _carriere(simulateur, 1940, 60.0, "1960-03-15", "2026-11-15",
                         mariage=mariage, enfants=enfants)
    ligne = _reversion_de_la_cci(simulateur, carriere)
    assert (round(ligne.montant, 2), ligne.motif) == (
        (11000.0, "servie") if servie else (0.0, "mariage"))


@pytest.mark.parametrize("naissances, taux", [
    # Deux enfants de moins de dix-huit ans au décès : 50 % + 2 %.
    (("2010-05-01", "2012-05-01"), 0.52),
    # Un enfant majeur et un mineur : 51 %.
    (("2005-05-01", "2012-05-01"), 0.51),
    # Six enfants mineurs : la majoration s'arrête à 5 %.
    (("2009-05-01", "2010-05-01", "2011-05-01", "2012-05-01", "2013-05-01",
      "2014-05-01"), 0.55),
])
def test_la_cci_majore_le_taux_d_un_pour_cent_par_enfant_a_charge(simulateur, naissances,
                                                                     taux):
    """Titre A, article 8, I : « Pendant toute la période au cours de laquelle le
    conjoint […] a fiscalement à sa charge des enfants issus de son union avec le
    défunt […], le taux de réversion est majoré de 1 % par enfant […], dans la
    limite maximale de 5 % ». Veuve de 52 ans au décès, demandée tout de suite."""
    carriere = _carriere(simulateur, 1940, 60.0, "1974-03-15", "2026-11-15",
                         mariage="1995-06", enfants=len(naissances), naissances=naissances)
    ligne = _reversion_de_la_cci(simulateur, carriere)
    assert ligne.taux == pytest.approx(taux)
    assert ligne.montant == pytest.approx(taux * 20000.0)


def test_la_cci_reverse_la_majoration_pour_enfants_au_parent_qui_les_a_eleves(simulateur):
    """Titre A, article 8, I : « Les majorations pour enfants associées à la
    pension directe ne sont attribuées qu'au parent qui a élevé les enfants » :
    le modèle tient les enfants déclarés pour élevés par le survivant. Trois
    enfants majeurs, 1 720 euros de majoration sur 20 000 : 55 % de 21 720,
    soit 11 946 euros."""
    carriere = _carriere(simulateur, 1940, 60.0, "1960-03-15", "2026-11-15",
                         mariage="1965-06", enfants=3,
                         naissances=("1966-05-01", "1968-05-01", "1970-05-01"))
    ligne = _reversion_de_la_cci(simulateur, carriere, majorations={"cci_paris": 1720.0})
    assert (round(ligne.montant, 2), round(ligne.majoration, 2)) == (11946.0, 946.0)


def test_la_reversion_de_la_cci_se_partage_avec_l_ex_conjoint(simulateur):
    """Titre A, article 8, III : la pension « est partagée au prorata du nombre
    des années de mariage entre le conjoint survivant et les ex-conjoints » ; IV :
    l'ex-conjoint remarié n'y a pas droit. 240 mois avec la survivante, 120 avec
    la précédente : les deux tiers de 11 000 euros."""
    carriere = _carriere(simulateur, 1940, 60.0, "1960-03-15", "2026-11-10",
                         mariage="2006-11",
                         ex_conjoints=({"naissance": "1945", "mariage": "1965-06",
                                        "divorce": "1975-06", "remariage": None},
                                       {"naissance": "1950", "mariage": "1980-06",
                                        "divorce": "1990-06", "remariage": "1995-06"}))
    ligne = _reversion_de_la_cci(simulateur, carriere)
    assert ligne.part == pytest.approx(240 / 360)
    assert ligne.montant == pytest.approx(11000.0 * 240 / 360)


@pytest.mark.parametrize("union, deces", [
    ("mariage", "2026-11-15"),
    ("concubinage", "2026-11-15"),
    # Le pacs suspend la réversion depuis les modifications de 2001, qui se
    # lisent à la date de l'union, même après un décès de 2000.
    ("pacs", "2026-11-15"),
    ("pacs", "2000-11-15"),
])
def test_la_reversion_de_la_cci_s_arrete_a_l_union_nouvelle(simulateur, union, deces):
    """Titre A, article 8, IV : « En cas de remariage ou de concubinage, la
    pension de réversion ne peut être accordée ou est supprimée » ; le partenaire
    d'un pacs y entre avec les modifications du 19 juin 2000 (Bulletin officiel
    n° 2001-21). Union nouvelle le 10 mars, deux ans après le décès."""
    carriere = _carriere(simulateur, 1935, 60.0, "1940-03-15", deces, mariage="1965-06",
                         nouvelle_union=union, union_depuis=f"{int(deces[:4]) + 2}-03-10")
    ligne = _reversion_de_la_cci(simulateur, carriere, annee=int(deces[:4]))
    assert ligne.montant > 0
    assert ligne.fin == f"{int(deces[:4]) + 2}-04-01"

#: Un médecin né le 1er juin 1950, installé à trente ans, parti à soixante-sept
#: ans, mort en août 2026 ; son épouse, née en 1952, mariée en 1975.
MEDECIN = {"statut": "medecin_liberal", "naissance": "1950-06-01", "debut": "30",
           "liquidation": "67", "deces": "2026-08", "conjoint": "1952", "mariage": "1975"}


def test_les_deux_moteurs_servent_la_reversion_du_medecin(saisies):
    """La veuve de soixante-quatorze ans du médecin reçoit, au premier jour du mois
    qui suit le décès, 60 % de sa retraite complémentaire et 50 % de son ASV,
    et rien quand le mariage a moins de deux ans : le portage le sert, et le
    témoin des servis le fige."""
    from outils_pont import servi_et_fige

    requetes = {"seule": MEDECIN, "mariee_en_2025": {**MEDECIN, "mariage": "2025"}}
    servis, refus = servi_et_fige(
        [{"cle": cle, "requete": requete} for cle, requete in requetes.items()])
    assert refus == {}, refus

    for regime, taux in (("carmf_complementaire", 0.60), ("asv_conventionnes", 0.50)):
        def ligne(sortie):
            return next(l for l in sortie["regimes"] if l["regime"] == regime)

        entieres = {cle: ligne(_sortie(saisies, requete)) for cle, requete in requetes.items()}
        for cle, entiere in entieres.items():
            assert ligne(servis[cle]["reversion"])["montant"] == entiere["montant"], cle
        seule = entieres["seule"]
        assert (seule["taux"], seule["motif"], seule["date_effet"]) == (
            taux, "servie", "2026-09-01")
        assert seule["base"] > 0 and seule["montant"] == pytest.approx(taux * seule["base"])
        assert (entieres["mariee_en_2025"]["montant"],
                entieres["mariee_en_2025"]["motif"]) == (0.0, "mariage")


# -- l'âge d'avant 1973, le cumul d'avant 2004, les majorations forfaitaires -------------

@pytest.mark.parametrize("conjoint, invalidite, version, date_effet", [
    # Cinquante-cinq ans en juin 1970 : soixante-cinq ans alors, cinquante-cinq
    # au 1er janvier 1973, « au plus tôt » (décret n° 72-1098, article 5).
    ("1915-06-10", None, "avant_juillet_1974", "1973-01-01"),
    # Soixante-cinq ans en juin 1971.
    ("1906-06-10", None, "avant_1973", "1971-07-01"),
    # Soixante et un ans, inapte : soixante ans suffisent.
    ("1908-06-10", "1969-01-01", "avant_1973", "1970-04-01"),
])
def test_avant_1973_la_reversion_attend_soixante_cinq_ans(simulateur, conjoint, invalidite,
                                                           version, date_effet):
    carriere = _carriere(simulateur, 1910, 60.0, conjoint, "1970-03-10",
                         invalidite=invalidite)
    ligne = _servies(simulateur, carriere, [("regime_general", 500.0)],
                     1970)["regime_general"]
    assert (ligne.version, ligne.date_effet) == (version, date_effet)


def test_avant_juillet_1974_la_reversion_complete_la_retraite_personnelle(simulateur):
    """Avant la loi n° 75-3, en vigueur au 1er juillet 1974, la réversion ne
    se cumule pas avec une retraite personnelle : elle la complète (exposé de
    la Cnav, « Retraite de réversion cumulable »)."""
    carriere = _carriere(simulateur, 1905, 60.0, "1910", "1973-03-10", ressources=300.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)],
                     1973)["regime_general"]
    assert (round(ligne.montant, 2), ligne.motif, ligne.limite_cumul) == (200.0, "cumul", 0.0)


@pytest.mark.parametrize("retraites, montant, motif, limite", [
    # 5 400 € de réversion et 6 000 € de retraite : la limite forfaitaire de
    # 1999, 73 % du maximum des pensions, au-dessus de 52 % des 16 000 €.
    (6000.0, 3662.01, "cumul", 9662.01),
    # 20 000 € de retraite : 52 % de 30 000 €, 15 600 €, que la retraite
    # dépasse avec la réversion de plus que la réversion même.
    (20000.0, 0.0, "cumul", 15600.0),
    # 2 000 € : sous la limite, la réversion entière.
    (2000.0, 5400.0, "servie", 9662.01),
])
def test_avant_2004_la_reversion_se_cumule_dans_une_limite(simulateur, retraites, montant,
                                                         motif, limite):
    """D. 355-1 : la réversion se cumule avec les retraites personnelles du
    survivant dans la limite de 52 % de leur total et de la pension du défunt,
    pas moins que 73 % du maximum des pensions ; ces retraites, elles, ne
    comptent plus aux ressources."""
    carriere = _carriere(simulateur, 1930, 60.0, "1935-06-10", "1999-03-10",
                         ressources=retraites)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     1999)["regime_general"]
    assert (round(ligne.montant, 2), ligne.motif, round(ligne.limite_cumul, 2)) == (
        montant, motif, limite)
    assert ligne.ressources_retenues == 0.0
    assert ligne.limite_cumul >= simulateur.scenario_actuel.reversions.limite_cumul(1999)[0] - 0.01


def test_la_limite_forfaitaire_est_celle_de_la_cnav(simulateur):
    """Le barème de la Cnav : 6 300 F au 1er juillet 1974, 73 % du maximum des
    pensions, 17 541,90 € en 2026 (24 030 € × 0,73)."""
    table = simulateur.scenario_actuel.reversions
    assert table.limite_cumul(1973) is None
    assert round(table.limite_cumul(1974)[0], 2) == round(6300 / 6.55957, 2)
    assert table.limite_cumul(2026)[0] == 17541.90
    assert table.majoration_enfant(1987) is None
    assert round(table.majoration_enfant(1988)[0], 2) == round(12 * 405.20 / 6.55957, 2)
    assert table.majoration_enfant(2025)[0] == pytest.approx(12 * 112.58)


@pytest.mark.parametrize("deces, base, attendues", [
    # Attribuée en 1980, au taux de 50 % : 4 % en décembre 1982, puis 3,846 %
    # du montant majoré en 1995 — 54 % au bout du compte.
    ("1980-03-10", 4000.0, (("1982-12-01", 80.0), ("1995-01-01", 80.0))),
    # Attribuée en 1990, au taux de 52 % : 3,846 % en 1995.
    ("1990-03-10", 8000.0, (("1995-01-01", 160.0),)),
    # La même, portée au minimum, que 3,846 % ne dépassent pas : rien.
    ("1990-03-10", 4000.0, (("1995-01-01", 0.0),)),
    # Attribuée en 1999, au taux de 54 % : aucune.
    ("1999-03-10", 8000.0, ()),
])
def test_les_majorations_forfaitaires_de_1982_et_de_1995(simulateur, deces, base, attendues):
    """La réversion attribuée avant le 1er décembre 1982 « a été majorée de
    4 % », celle d'avant le 1er janvier 1995 « de 3,846 % » (exposé de la Cnav,
    « Montant - retraite de réversion ») : à leur date, hors du montant."""
    carriere = _carriere(simulateur, 1918, 60.0, "1920-06-10", deces)
    ligne = _servies(simulateur, carriere, [("regime_general", base)],
                     int(deces[:4]))["regime_general"]
    assert tuple((jour, round(montant)) for jour, montant
                 in ligne.majorations_forfaitaires) == attendues


@pytest.mark.parametrize("naissance, depart, deces, base, personnelles, attendues", [
    # Attribuée en avril 1980 et ramenée à son maximum, la moitié du maximum
    # des pensions : 52 % de lui en décembre 1982, puis 54 % en 1995.
    (1918, 60.0, "1980-03-10", 10000.0, (), lambda maximum, calcule: (
        ("1982-12-01", maximum * 0.04), ("1995-01-01", maximum * 1.04 * 0.03846))),
    # Sous son maximum, mais que les 6 % de la pension du défunt, partie en
    # 1971, et ses 4 % portent au-dessus de 52 % du maximum des pensions : ce
    # maximum.
    (1906, 65.0, "1980-03-10", 4400.0, (("1982-12-01", 0.06),), lambda maximum, calcule: (
        ("1982-12-01", maximum * 1.04 - calcule), ("1995-01-01", maximum * 1.04 * 0.03846))),
    # Attribuée en 1990 au taux de 52 % et ramenée à son maximum : 54 % en 1995.
    (1918, 60.0, "1990-03-10", 30000.0, (), lambda maximum, calcule: (
        ("1995-01-01", maximum * 0.03846),)),
])
def test_les_majorations_de_la_reversion_relevent_son_maximum(
        simulateur, naissance, depart, deces, base, personnelles, attendues):
    """La majoration de 4 % « répercute exactement l'augmentation du taux de la
    pension de réversion », de 50 à 52 %, et son maximum est « égal à 52% du
    maximum qui était ou aurait été opposable à l'assuré décédé » (circulaire
    Cnav n° 120/82, § 2 et § 4) ; en 1995, la réversion est « revalorisée par le
    coefficient 1,03846. Le montant revalorisé est ensuite comparé avec le
    montant minimum et le montant maximum », celui de 54 % (circulaire Cnav
    n° 3/95, § 13, § 23 et § 241). La réversion ramenée à son maximum en reçoit
    donc la part du taux, que le maximum de sa date d'effet lui retirait."""
    carriere = _carriere(simulateur, naissance, depart, "1920-06-10", deces)
    annee = int(deces[:4])
    ligne = _servies(simulateur, carriere, [("regime_general", base)], annee,
                     majorations_des_pensions={"regime_general": personnelles}
                     )["regime_general"]
    # Le maximum de la date d'effet : son taux, 50 % puis 52 %, de la moitié du
    # plafond de l'année.
    maximum = (0.50 if annee < 1982 else 0.52) * 0.5 * simulateur.macro.plafond_securite_sociale(
        annee)
    assert ligne.maximum == pytest.approx(maximum)
    assert ligne.montant == pytest.approx(min(maximum, ligne.taux * base))
    assert tuple((jour, round(montant, 2)) for jour, montant
                 in ligne.majorations_forfaitaires) == tuple(
        (jour, round(montant, 2)) for jour, montant in attendues(maximum, ligne.taux * base))


def test_la_majoration_forfaitaire_pour_enfant_a_charge(simulateur):
    """L. 353-5 : au survivant sans retraite personnelle, par enfant de moins
    de seize ans en 1997, le montant de R. 353-11 ; rien quand il a une
    retraite."""
    sans = _carriere(simulateur, 1935, 60.0, "1940-06-10", "1997-03-10", ressources=0.0,
                     naissances=("1985-01-01",), enfants=1)
    ligne = _servies(simulateur, sans, [("regime_general", 6000.0)], 1997)["regime_general"]
    par_enfant = simulateur.scenario_actuel.reversions.majoration_enfant(1997)[0]
    assert ligne.majoration_forfaitaire_enfants == par_enfant
    assert round(ligne.montant, 2) == round(3240.0 + par_enfant, 2)
    avec = _carriere(simulateur, 1935, 60.0, "1940-06-10", "1997-03-10", ressources=3000.0,
                     naissances=("1985-01-01",), enfants=1)
    assert _servies(simulateur, avec, [("regime_general", 6000.0)],
                    1997)["regime_general"].majoration_forfaitaire_enfants == 0.0


@pytest.mark.parametrize("naissances, enfants", [
    # Depuis 2016, l'enfant mineur (R. 161-4) : seize et dix-sept ans comptent.
    (("2013-01-01", "2014-01-01", "2020-01-01"), 3),
    # Dix-huit ans passés : plus à charge.
    (("2011-01-01",), 0),
])
def test_depuis_2016_l_enfant_mineur_est_a_charge(simulateur, naissances, enfants):
    carriere = _carriere(simulateur, 1975, 60.0, "1975-06-10", "2030-03-10",
                         naissances=naissances, enfants=len(naissances))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2026)["regime_general"]
    par_enfant = simulateur.scenario_actuel.reversions.majoration_enfant(2026)[0]
    assert ligne.majoration_forfaitaire_enfants == pytest.approx(enfants * par_enfant)


def test_la_majoration_pour_enfant_suit_la_reversion_reduite(simulateur):
    """« MFE réduite = montant de la majoration × (Retraite de réversion réduite
    ÷ Retraite de réversion entière) » (exposé de la Cnav ; D. 353-2)."""
    # Un salaire de 1,3 fois le plafond, abattu de 30 % : 0,91 plafond.
    salaire = 1.3 * _plafond(simulateur, 2026)
    carriere = _carriere(simulateur, 1965, 60.0, "1970-06-10", "2026-03-10",
                         ressources=salaire, activite=salaire,
                         naissances=("2015-01-01",), enfants=1)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2026)["regime_general"]
    par_enfant = simulateur.scenario_actuel.reversions.majoration_enfant(2026)[0]
    reduite = ligne.montant - ligne.majoration_forfaitaire_enfants
    assert ligne.motif == "ecretee" and reduite < 5400.0
    assert ligne.majoration_forfaitaire_enfants == pytest.approx(par_enfant * reduite / 5400.0)


def test_l_exemple_chiffre_de_2026(simulateur):
    """Aucune caisse ne publie d'exemple : celui-ci se pose à la main. La veuve
    de cinquante-six ans d'un assuré mort en mars 2026, qui gagne 30 000 € par
    an et élève leurs deux enfants de treize et neuf ans, a droit à 54 % des
    10 000 € de sa pension, 5 400 € ; ses revenus d'activité comptent pour 70 %,
    21 000 €, sous le plafond de 25 001,60 € (service-public, fiche F13104,
    vérifiée le 1er janvier 2026) : sa réversion est réduite à 4 001,60 €
    (L. 353-1). La majoration de 113,59 € par mois et par enfant (barème de la
    Cnav au 1er janvier 2026) l'est « dans les mêmes proportions » (D. 353-2) :
    2 × 12 × 113,59 × 4 001,60 / 5 400, soit 2 020,19 € par an."""
    carriere = _carriere(simulateur, 1960, 64.0, "1970-01-10", "2026-03-10",
                         ressources=30000.0, activite=30000.0,
                         naissances=("2012-06-01", "2016-09-01"), enfants=2)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2026)["regime_general"]
    reduite = 25001.60 - 0.70 * 30000.0
    assert ligne.montant - ligne.majoration_forfaitaire_enfants == pytest.approx(reduite)
    assert ligne.majoration_forfaitaire_enfants == pytest.approx(
        2 * 12 * 113.59 * reduite / 5400.0)
    assert round(ligne.majoration_forfaitaire_enfants, 2) == 2020.19


def test_a_l_age_du_taux_plein_pas_de_majoration_pour_enfant(simulateur):
    """R. 353-9 depuis juin 2011 : le survivant qui a l'âge du taux plein à la
    demande n'a pas la majoration."""
    carriere = _carriere(simulateur, 1950, 62.0, "1945-06-10", "2020-03-10",
                         naissances=("2008-01-01",), enfants=1)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2020)["regime_general"]
    assert ligne.majoration_forfaitaire_enfants == 0.0


@pytest.mark.parametrize("naissances, etapes", [
    # Seize ans en mai 2014, avant 2016 : sa part cesse le 1er juin ; mineur
    # au 1er janvier 2016, il redevient à charge, et sa part revient le 1er
    # février, jusqu'au mois qui suit ses dix-huit ans. L'autre, qui n'a pas
    # seize ans au 1er janvier 2016, compte jusqu'à sa majorité.
    (("1998-05-17", "2003-02-01"),
     (("2014-06-01", 1), ("2016-02-01", 2), ("2016-06-01", 1), ("2021-03-01", 0))),
    # Seize ans en décembre 2015 : sa part cesse au 1er janvier 2016, et revient
    # le 1er février, jusqu'à sa majorité.
    (("1999-12-20",), (("2016-01-01", 0), ("2016-02-01", 1), ("2018-01-01", 0))),
    # Des jumeaux : une seule étape ; majeurs en 2016, rien ne revient.
    (("1996-05-17", "1996-05-17"), (("2012-06-01", 0),)),
])
def test_la_majoration_pour_enfant_cesse_avec_la_charge_du_dernier_enfant(
        simulateur, naissances, etapes):
    """« Date de cessation du versement : 1er jour du mois suivant celui au
    cours duquel l'une des conditions d'attribution n'est plus satisfaite » ;
    l'enfant « n'est plus à charge le jour de son » anniversaire (circulaire
    Cnav n° 76/88, fiche n° 9) — seize ans avant 2016, la majorité depuis
    (R. 353-9, R. 313-12, R. 161-4). Le 1er janvier 2016, R. 353-9 renvoie à
    R. 161-4 (décret n° 2015-1865, article 10, 18°, en vigueur ce jour-là,
    article 12) : l'enfant de seize ou dix-sept ans redevient à charge, et
    « La majoration est alors payée à compter du premier jour du mois suivant
    la date à laquelle l'ensemble des conditions sont à nouveau remplies »
    (circulaire n° 76/88, § 6 ; R. 353-10)."""
    carriere = _carriere(simulateur, 1950, 60.0, "1955-01-10", "2010-03-10", ressources=0.0,
                         naissances=naissances, enfants=len(naissances))
    ligne = _servies(simulateur, carriere, [("regime_general", 6000.0)],
                     2010)["regime_general"]
    par_enfant = simulateur.scenario_actuel.reversions.majoration_enfant(2010)[0]
    assert ligne.majoration_forfaitaire_enfants == pytest.approx(len(naissances) * par_enfant)
    assert tuple((jour, round(montant / par_enfant)) for jour, montant
                 in ligne.majoration_forfaitaire_enfants_etapes) == etapes


def test_la_majoration_pour_enfant_cesse_avec_sa_propre_retraite(simulateur):
    """« La majoration est supprimée lors de l'attribution de la retraite
    personnelle » (exposé de la Cnav), le premier jour du mois qui suit
    (circulaire n° 76/88, fiche n° 9). Le survivant qui ne l'a pas encore à la
    date d'effet la reçoit, quoiqu'il déclare des ressources hors de son
    activité, que le modèle tient pour cette retraite ; sans la date, elles
    sont servies dès la date d'effet, et il n'en a pas."""
    def ligne(retraite):
        carriere = _carriere(simulateur, 1950, 60.0, "1955-01-10", "2010-03-10",
                             ressources=4000.0, naissances=("2003-02-01",), enfants=1,
                             retraite=retraite)
        return _servies(simulateur, carriere, [("regime_general", 6000.0)],
                        2010)["regime_general"]
    par_enfant = simulateur.scenario_actuel.reversions.majoration_enfant(2010)[0]
    datee = ligne("2013-04")
    assert datee.majoration_forfaitaire_enfants == pytest.approx(par_enfant)
    assert datee.majoration_forfaitaire_enfants_etapes == (("2013-05-01", 0.0),)
    assert ligne(None).majoration_forfaitaire_enfants == 0.0


@pytest.mark.parametrize("union, fin", [
    # En concubinage en 2001 : la majoration s'arrête le mois suivant.
    ("2001-09", "2001-10-01"),
    # En 2005, l'union ne l'arrête plus : l'enfant de 1990 a seize ans en 2006.
    ("2005-09", "2006-03-01"),
])
def test_avant_juillet_2004_l_union_nouvelle_arrete_la_majoration_pour_enfant(
        simulateur, union, fin):
    """« La majoration n'était plus servie si le bénéficiaire se remariait ou
    vivait maritalement » avant juillet 2004 (exposé de la Cnav, « Conditions
    d'attribution »)."""
    carriere = _carriere(simulateur, 1935, 60.0, "1940-01-10", "1997-03-10", ressources=0.0,
                         naissances=("1990-02-01",), enfants=1,
                         nouvelle_union="concubinage", union_depuis=union)
    ligne = _servies(simulateur, carriere, [("regime_general", 6000.0)],
                     1997)["regime_general"]
    assert ligne.majoration_forfaitaire_enfants > 0
    assert ligne.majoration_forfaitaire_enfants_etapes == ((fin, 0.0),)


@pytest.mark.parametrize("fin, servie", [(None, False), ("1993-09", True)])
def test_avant_juillet_2004_l_union_defaite_avant_l_attribution_ne_refuse_pas_la_majoration(
        simulateur, fin, servie):
    """Le survivant qui « vit maritalement » le jour où la majoration pour
    enfant s'attribuerait ne l'a pas, avant juillet 2004 (exposé de la Cnav,
    « Conditions d'attribution ») ; celui dont l'union s'est défaite avant ce
    jour vit seul (lettre de la Cnav du 18 avril 2007). La veuve, née en
    janvier 1940, d'un assuré mort en 1990 a sa réversion à cinquante-cinq
    ans, le 1er février 1995, et son enfant de 1985 est alors à sa charge,
    jusqu'à ses seize ans : en concubinage depuis 1991, elle n'a pas la
    majoration ; séparée en septembre 1993, si, jusqu'au mois qui suit les
    seize ans de l'enfant."""
    carriere = _carriere(simulateur, 1930, 60.0, "1940-01-10", "1990-03-10", ressources=0.0,
                         naissances=("1985-02-01",), enfants=1,
                         nouvelle_union="concubinage", union_depuis="1991-06", union_fin=fin)
    ligne = _servies(simulateur, carriere, [("regime_general", 6000.0)],
                     1990)["regime_general"]
    assert ligne.date_effet == "1995-02-01"
    if not servie:
        assert ligne.majoration_forfaitaire_enfants == 0.0
        return
    assert ligne.majoration_forfaitaire_enfants > 0
    assert ligne.majoration_forfaitaire_enfants_etapes == (("2001-03-01", 0.0),)


def test_l_enfant_ne_apres_la_date_d_effet_a_sa_part_le_mois_qui_suit(simulateur):
    """« La majoration est due à la date d'entrée en jouissance de la pension
    de réversion si, à cette date, les conditions d'ouverture du droit à cette
    majoration sont remplies ou à compter du premier jour du mois suivant la
    date à laquelle ces conditions sont satisfaites » (R. 353-10). La veuve de
    cinquante et un ans d'un assuré mort en juin 2008 a sa réversion le 1er
    juillet ; l'enfant né le 15 décembre lui ouvre la majoration le 1er janvier
    2009, jusqu'au mois qui suit sa majorité, en décembre 2026."""
    carriere = _carriere(simulateur, 1950, 60.0, "1957-01-10", "2008-06-10", ressources=0.0,
                         naissances=("2008-12-15",), enfants=1)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2008)["regime_general"]
    par_enfant = simulateur.scenario_actuel.reversions.majoration_enfant(2008)[0]
    assert ligne.date_effet == "2008-07-01"
    assert ligne.majoration_forfaitaire_enfants == 0.0
    assert ligne.montant == pytest.approx(5400.0)
    assert tuple((jour, round(montant / par_enfant)) for jour, montant
                 in ligne.majoration_forfaitaire_enfants_etapes) == (
        ("2009-01-01", 1), ("2027-01-01", 0))


@pytest.mark.parametrize("conjoint, etapes", [
    # Cinquante-sept ans au 1er janvier 1988 : la majoration de l'enfant de
    # douze ans, jusqu'au mois qui suit ses seize ans.
    ("1930-01-10", (("1988-01-01", 1), ("1991-03-01", 0))),
    # Soixante-cinq ans ce jour-là : rien (R. 353-9).
    ("1922-06-10", ()),
])
def test_la_majoration_de_1988_s_ajoute_aux_reversions_deja_servies(
        simulateur, conjoint, etapes):
    """« La majoration est attribuée au plus tôt le 1er janvier 1988 », et la
    caisse l'a demandée aux titulaires d'une réversion « âgés de moins de 65
    ans dont le point de départ de la prestation se situe au plus tard le 1er
    janvier 1988 » (circulaire Cnav n° 76/88, § 3 et 31) : la veuve d'un
    assuré mort en mars 1986, servie depuis avril, la reçoit le 1er janvier
    1988 pour l'enfant né en 1975 — 400 francs par mois ce jour-là (R. 353-11),
    ramenés aux euros de 1986 par les coefficients des pensions."""
    carriere = _carriere(simulateur, 1925, 60.0, conjoint, "1986-03-10", ressources=0.0,
                         naissances=("1975-02-01",), enfants=1)
    ligne = _servies(simulateur, carriere, [("regime_general", 6000.0)],
                     1986)["regime_general"]
    assert ligne.majoration_forfaitaire_enfants == 0.0
    table = simulateur.scenario_actuel.reversions
    coefficient, _ = simulateur.scenario_actuel.revalorisations_pensions.generale(
        date(1986, 12, 31), date(1988, 12, 31), False, None)
    par_enfant = table.majoration_enfant(1988)[0] / coefficient
    assert tuple((jour, round(montant / par_enfant, 9)) for jour, montant
                 in ligne.majoration_forfaitaire_enfants_etapes) == etapes


def _avec_les_faits(simulateur, carriere: Carriere, *faits: dict) -> Carriere:
    """La même carrière, sa chronologie augmentée de ``faits``."""
    chronologie = {**carriere.chronologie, "faits": [*carriere.chronologie["faits"], *faits]}
    return Carriere.depuis_chronologie(chronologie, simulateur.macro)


@pytest.mark.parametrize("deces, conjoint, naissance, faits, etapes", [
    # Avant 2016, le lycéen né en mars 1990 reste à charge après ses seize ans,
    # jusqu'à la fin de ses études en juin 2009 : sa part cesse le 1er août, et
    # non le 1er avril 2006.
    ("2003-03-10", "1945-01-10", "1990-03-15",
     [("periode_d_etudes", "2005-09-01", "2009-07-01", {})], (("2009-08-01", 0),)),
    # Depuis 2016, l'étudiant né en mai 2004, sans fin d'études dite, jusqu'à
    # ses vingt ans : le 1er juin 2024, et non le 1er juin 2022.
    ("2015-03-10", "1960-01-10", "2004-05-20",
     [("periode_d_etudes", "2020-09-01", None, {})], (("2024-06-01", 0),)),
    # L'apprenti, son contrat de dix-sept à dix-neuf ans : jusqu'à sa fin.
    ("2015-03-10", "1960-01-10", "2004-05-20",
     [("periode_d_activite", "2021-09-01", "2023-09-01",
       {"affiliation": "salarie_prive_non_cadre", "apprentissage": True})],
     (("2023-10-01", 0),)),
    # L'enfant infirme : jusqu'à ses vingt ans.
    ("2003-03-10", "1945-01-10", "1990-03-15",
     [("decision_medicale", "1998-01-01", None, {"decision": "infirmite"})],
     (("2010-04-01", 0),)),
])
def test_l_etudiant_l_apprenti_et_l_enfant_infirme_restent_a_charge_jusqu_a_vingt_ans(
        simulateur, deces, conjoint, naissance, faits, etapes):
    """« La limite d'âge est fixée à vingt ans pour les enfants qui poursuivent
    leurs études et pour ceux qui sont, par suite d'infirmités ou de maladies
    chroniques, dans l'impossibilité permanente de se livrer à un travail
    salarié » (R. 313-12, jusqu'en 2015) ; « La limite d'âge prévue au 2° de
    l'article L. 161-1 est fixée à vingt ans » (R. 161-4, depuis) ; l'apprenti,
    à charge « jusqu'à 20 ans (au lieu de 18) » depuis la circulaire Cnav
    n° 44/94, est tenu pour étudiant depuis 2016 (exposé de la Cnav, « Qualité
    d'enfant à charge »). La charge cesse quand la condition cesse, au plus
    tard le jour des vingt ans (circulaire n° 76/88, fiche n° 4)."""
    carriere = _carriere(simulateur, 1940 if deces < "2010" else 1955, 60.0, conjoint, deces,
                         ressources=0.0, naissances=(naissance,), enfants=1)
    sans = _servies(simulateur, carriere, [("regime_general", 6000.0)],
                    int(deces[:4]))["regime_general"]
    prolongee = _avec_les_faits(simulateur, carriere, *(
        fait(f"prolongation_{rang}", "enfant_1", sorte, debut, fin, attributs)
        for rang, (sorte, debut, fin, attributs) in enumerate(faits, 1)))
    ligne = _servies(simulateur, prolongee, [("regime_general", 6000.0)],
                     int(deces[:4]))["regime_general"]
    assert ligne.majoration_forfaitaire_enfants == sans.majoration_forfaitaire_enfants > 0
    assert sans.majoration_forfaitaire_enfants_etapes != ligne.majoration_forfaitaire_enfants_etapes
    assert tuple((jour, round(montant / ligne.majoration_forfaitaire_enfants)) for jour, montant
                 in ligne.majoration_forfaitaire_enfants_etapes) == etapes


@pytest.mark.parametrize("metiers, pensions, servant", [
    # Salarié, puis artisan à quarante-cinq ans : le RSI.
    (("salarie_prive_non_cadre", "artisan"),
     [("regime_general", 6000.0), ("rsi", 4000.0)], "rsi"),
    # Salarié agricole, puis salarié de l'industrie : le régime général, qui
    # n'est pas le premier de la liquidation.
    (("salarie_agricole", "salarie_prive_non_cadre"),
     [("msa_salaries", 6000.0), ("regime_general", 4000.0)], "regime_general"),
    # Salarié, puis salarié agricole : la MSA, non le régime général.
    (("salarie_prive_non_cadre", "salarie_agricole"),
     [("regime_general", 6000.0), ("msa_salaries", 4000.0)], "msa_salaries"),
])
def test_la_majoration_pour_enfant_est_servie_par_le_regime_de_la_derniere_affiliation(
        simulateur, metiers, pensions, servant):
    """« La majoration de pension de réversion prévue à l'article L. 353-5 [...]
    est accordée, par priorité, par le régime auquel l'assuré a été affilié en
    dernier lieu si ce régime sert la majoration » (D. 173-21-1 de 1988 à
    2017, D. 173-21-7 jusqu'en 2025, R. 173-17-3 depuis) : la veuve d'un
    assuré qui a changé de métier à quarante-cinq ans la reçoit de la caisse
    du second, entière, et rien de l'autre."""
    carriere = Carriere.depuis_parcours(
        1950, "H", [Metier(metiers[0], 21.0), Metier(metiers[1], 45.0)], 60.0,
        simulateur.macro, nombre_enfants=1, naissances_enfants=("2000-01-01",),
        conjoint={"naissance": "1955-01-10", "sexe": "F", "ressources": 0.0},
        deces="2010-03-10")
    lignes = _servies(simulateur, carriere, pensions, 2010)
    par_enfant = simulateur.scenario_actuel.reversions.majoration_enfant(2010)[0]
    assert {regime: ligne.majoration_forfaitaire_enfants
            for regime, ligne in lignes.items()} == {
        regime: (pytest.approx(par_enfant) if regime == servant else 0.0)
        for regime, _ in pensions}


#: Des saisies où la majoration pour enfant change après la date d'effet de la
#: réversion — l'enfant de seize ans que la majorité de 2016 rend de nouveau à
#: charge, l'enfant né après le décès de son père, mort avant son départ, la
#: réversion de 1986 que la majoration de 1988 rejoint —, ou que sert le
#: régime de la dernière affiliation : le salarié devenu artisan, et celui
#: devenu salarié agricole, sous la liquidation unique. Chacune avec le
#: régime qui la sert, et si elle croît après la date d'effet.
CAS_DE_LA_MAJORATION_POUR_ENFANT = [
    ({"naissance": "1950", "liquidation": "60", "conjoint": "1955-01", "deces": "2010-03",
      "enfants": "2", "naissances": "1998-05, 2003-02"}, "regime_general", True),
    ({"naissance": "1960", "liquidation": "64", "conjoint": "1957-01", "deces": "2008-06",
      "enfants": "1", "naissances": "2008-12"}, "regime_general", True),
    ({"naissance": "1925", "liquidation": "60", "conjoint": "1930-01", "deces": "1986-03",
      "enfants": "1", "naissances": "1975-02"}, "regime_general", True),
    ({"naissance": "1950", "liquidation": "60", "conjoint": "1955-01", "deces": "2010-03",
      "enfants": "1", "naissances": "2000-01", "metier2_debut": "1995-01",
      "metier2_statut": "artisan"}, "rsi", False),
    ({"naissance": "1955", "liquidation": "62", "conjoint": "1960-01", "deces": "2019-03",
      "enfants": "1", "naissances": "2008-01", "metier2_debut": "2000-01",
      "metier2_statut": "salarie_agricole"}, "msa_salaries", False),
]


def _simules(requetes: list[dict]) -> list[dict]:
    """Chaque requête et le résultat entier que le portage en tire, comme le
    site (``simuler.mjs``), confronté au témoin des sorties : il tient la place
    du moteur Python qui le refaisait (action 161, étape 8h)."""
    from outils_sorties import sortie_figee

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    return [{"requete": requete, "resultat": resultat}
            for requete, resultat in zip(requetes, sortie_figee("simuler.mjs", requetes))]


def test_les_deux_moteurs_servent_la_meme_majoration_pour_enfant():
    """Le résultat entier, des six scénarios, est celui que le témoin des
    sorties fige ; chaque cas sert la majoration du régime qu'il dit, et la voit
    croître après la date d'effet quand il le dit."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    attendus = _simules([cas for cas, _, _ in CAS_DE_LA_MAJORATION_POUR_ENFANT])
    for attendu, (_, servant, croit) in zip(attendus, CAS_DE_LA_MAJORATION_POUR_ENFANT):
        lignes = attendu["resultat"]["reversion"]["regimes"]
        assert {r["regime"] for r in lignes if r["majoration_forfaitaire_enfants_etapes"]} == {
            servant}, lignes
        ligne, = (r for r in lignes if r["regime"] == servant)
        montants = [ligne["majoration_forfaitaire_enfants"]] + [
            etape["montant"] for etape in ligne["majoration_forfaitaire_enfants_etapes"]]
        assert any(apres > avant for avant, apres in zip(montants, montants[1:])) is croit, ligne


def test_la_limite_de_cumul_s_applique_quand_sa_retraite_suit_la_reversion(simulateur):
    """« Les règles de cumul s'appliquaient à la date d'attribution du 2e
    avantage : soit au point de départ de l'avantage personnel s'il était
    attribué après la retraite de réversion » (exposé de la Cnav, « Retraite de
    réversion cumulable ») : la réversion de juin 1999 est servie entière
    jusqu'en mars 2001, puis réduite par la limite de ce jour — la limite
    forfaitaire de 2001, ramenée aux euros de 1999 par les coefficients des
    pensions, au-dessus de 52 % de sa retraite et de la pension du défunt."""
    def ligne(retraite):
        carriere = _carriere(simulateur, 1930, 60.0, "1940-06-10", "1999-03-10",
                             ressources=6000.0, retraite=retraite)
        return _servies(simulateur, carriere, [("regime_general", 10000.0)],
                        1999)["regime_general"]
    revue = ligne("2001-03")
    assert (round(revue.montant, 2), revue.motif, revue.cumul_effet) == (
        5400.0, "servie", "2001-03-01")
    assert (revue.revision_effet, revue.derniere_revision) == (None, None)
    moteur = simulateur.scenario_actuel
    coefficient, _ = moteur.revalorisations_pensions.generale(
        date(1999, 12, 31), date(2001, 12, 31), False, None)
    forfaitaire = moteur.reversions.limite_cumul(2001)[0] / coefficient
    assert forfaitaire > 0.52 * (6000.0 + 10000.0)
    assert revue.limite_cumul == pytest.approx(forfaitaire)
    assert revue.reduction_du_cumul == pytest.approx(5400.0 + 6000.0 - forfaitaire)
    # Sans la date de sa retraite, la limite de 1999 dès la date d'effet.
    d_emblee = ligne(None)
    assert (d_emblee.motif, d_emblee.cumul_effet, d_emblee.reduction_du_cumul) == (
        "cumul", None, 0.0)
    # Prise en 2005, sa retraite recalcule la réversion aux règles de
    # ressources de 2004, sans limite de cumul : sous le plafond de 2005, la
    # réversion reste entière.
    tardive = ligne("2005-01")
    assert (round(tardive.montant, 2), tardive.cumul_effet, tardive.limite_cumul) == (
        5400.0, None, 0.0)
    assert (tardive.revision_effet, tardive.reduction_de_la_revision) == ("2005-01-01", 0.0)


@pytest.mark.parametrize("retraite, reduction", [
    # Avant le 15 novembre 1990, la pension du défunt est tenue pour la
    # réversion servie rapportée à 52 % : la limite laisse 52 % de la
    # retraite, et en retire 48 %.
    ("1990-08", 0.48 * 7000.0),
    # Depuis, pour celle qui a servi de base à la réversion : 52 % de
    # 37 000 €, au-dessus de la retraite et de la réversion ramenée au maximum.
    ("1991-01", 0.0),
])
def test_avant_le_15_novembre_1990_la_limite_revue_lit_la_reversion_servie(
        simulateur, retraite, reduction):
    """Circulaire Cnav n° 105/90, § 12 et 13 : la « mesure de simplification »
    qui tenait la pension du défunt pour « 100/52èmes de la pension de
    réversion effectivement servie », abandonnée le 15 novembre 1990, pèse
    sur la réversion ramenée au maximum."""
    carriere = _carriere(simulateur, 1925, 60.0, "1928-06-10", "1988-11-10",
                         ressources=7000.0, retraite=retraite)
    ligne = _servies(simulateur, carriere, [("regime_general", 30000.0)],
                     1988)["regime_general"]
    assert ligne.motif == "maximum"
    assert ligne.reduction_du_cumul == pytest.approx(reduction)


def test_l_exemple_de_la_circulaire_105_90(simulateur):
    """Circulaire Cnav n° 105/90, § 13 : la réversion court depuis le 1er
    janvier 1989, la retraite personnelle, 50 000 F, depuis le 1er août 1990 ;
    la pension du défunt, 63 000 F au 1er janvier 1989, « amenée à la valeur
    juillet 1990 soit 63.000 F x 1,012 x 1,0215 x 1,013 », fait 65 973 F, et
    « la limite de cumul au 1er août 1990 est égale à : (65.973 + 50.000) x
    52 % = 60.305 F ». Les coefficients des pensions entre les deux dates sont
    ceux que le modèle lit, et sa limite, la même."""
    moteur = simulateur.scenario_actuel
    coefficient, _ = moteur.revalorisations_pensions.generale(
        date(1989, 1, 1), date(1990, 8, 1), False, None)
    assert coefficient == pytest.approx(1.012 * 1.0215 * 1.013)
    principale = round(63000 * coefficient)
    assert principale == 65973
    _, limite = regles_de_la_reversion._cumuler({"cumul": "limite", "cumul_taux": 0.52}, 0.52 * 62040 * coefficient,
                         50000.0, principale, None, 1)
    assert int(limite) == 60305


# -- la réversion revue à la retraite du survivant (L. 353-1, R. 353-1-1) --------------

def _coefficient(simulateur, depuis: int, jusqu_a: int) -> float:
    """Les coefficients des pensions du 31 décembre de ``depuis`` à celui de
    ``jusqu_a`` ; en 2020, ceux des pensions de 2 000 € par mois au plus, que
    passe la seule réversion du survivant de 2019."""
    return simulateur.scenario_actuel.revalorisations_pensions.generale(
        date(depuis, 12, 31), date(jusqu_a, 12, 31), False, 0.0)[0]


def test_sa_retraite_prise_depuis_juillet_2004_recalcule_la_reversion_aux_ressources(
        simulateur):
    """« Si un avantage personnel était attribué à partir du 01/07/2004, la
    retraite de réversion était recalculée compte tenu des règles de
    ressources applicables depuis le 01/07/2004 » (exposé de la Cnav,
    « Retraite de réversion cumulable »), « à compter de la date d'effet de
    l'avantage personnel » (circulaire Cnav n° 2005-17, § 31), la limite de
    cumul supprimée avec elles (lettre ministérielle du 22 mars 2005, § 1). La
    veuve de 1999, née en 1940, prend sa retraite en juillet 2005 : sa
    réversion de 5 400 €, servie entière depuis 1999, se mesure alors au
    plafond de 2005, 2 080 fois le SMIC horaire du 1er janvier, 7,61 €, ramené
    aux euros de 1999 par les coefficients des pensions, ses 12 000 € de
    retraites comptés, et n'est plus révisable trois mois après (R. 353-1-1)."""
    carriere = _carriere(simulateur, 1930, 60.0, "1940-06-10", "1999-03-10",
                         ressources=12000.0, retraite="2005-07")
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     1999)["regime_general"]
    plafond = 2080 * 7.61 / _coefficient(simulateur, 1999, 2005)
    assert (round(ligne.montant, 2), ligne.motif, ligne.cumul_effet) == (
        5400.0, "servie", None)
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2005-07-01", "2005-10-01")
    assert ligne.reduction_de_la_revision == pytest.approx(5400.0 - (plafond - 12000.0))


@pytest.mark.parametrize("enfants", [0, 3])
def test_sa_retraite_revise_la_reversion_le_mois_qui_suit_pour_la_derniere_fois(
        simulateur, enfants):
    """La réversion attribuée depuis juillet 2004 « est révisable en cas de
    variation dans le montant des ressources », et « la date de la dernière
    révision ne peut être postérieure » de trois mois à celle où le survivant
    « est entré en jouissance de l'ensemble des avantages personnels de
    retraite » (R. 353-1-1) : sa retraite la révise « à compter du premier
    jour du mois qui suit la date d'effet de cet avantage », la dernière
    révision trois mois après elle (circulaire Cnav n° 2010/58, § 22 et 24 :
    retraites au 1er janvier 2008, révision au 1er février, « dernière
    révision (cristallisation) » au 1er avril). Les ressources sont celles des
    trois mois qui précèdent chaque révision (exposé de la Cnav, « Condition
    de ressources »), « les sommes réellement perçues au titre du nouvel
    avantage » (§ 22). Le veuf de 2015, né en 1958, prend sa retraite en
    juillet 2020 : en août, sous le plafond de 2020, 2 080 fois 10,15 €,
    ramené aux euros de 2015, un seul des trois mois porte ses 18 000 € de
    retraites, 6 000 € par an, et sa réversion reste entière ; le 1er
    octobre, les trois portent ses retraites, et la dernière révision la
    réduit. La majoration de 10 % des trois enfants suit la réversion revue,
    sans descendre sous le dixième du minimum de 2015 (R. 353-2)."""
    carriere = _carriere(simulateur, 1955, 60.0, "1958-06-10", "2015-03-10",
                         ressources=18000.0, retraite="2020-07", enfants=enfants)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    plafond = 2080 * 10.15 / _coefficient(simulateur, 2015, 2020)
    assert plafond - 18000.0 / 3 > 5400.0
    revue = plafond - 18000.0
    minimum = simulateur.scenario_actuel.reversions.minimum(2015)[0]
    majorations = (540.0, max(0.1 * revue, 0.1 * minimum)) if enfants else (0.0, 0.0)
    assert (round(ligne.montant, 2), ligne.motif) == (5400.0 + majorations[0], "servie")
    assert [jour for jour, _ in ligne.revisions] == ["2020-08-01", "2020-10-01"]
    assert ligne.revisions[0][1] == pytest.approx(0.0)
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2020-10-01", "2020-10-01")
    assert ligne.reduction_de_la_revision == pytest.approx(
        5400.0 + majorations[0] - revue - majorations[1])
    assert [ressources for _, ressources in ligne.ressources_des_revisions] == [
        pytest.approx(6000.0), pytest.approx(18000.0)]


@pytest.mark.parametrize("depuis, fin, menage", [
    ("2018-05", None, True), ("2021-01", None, False),
    # Défait avant sa retraite, le ménage ne compte plus à la révision qu'elle
    # ouvre : il vit seul.
    ("2018-05", "2019-11", False),
])
def test_la_revision_compte_le_menage_forme_avant_elle(simulateur, depuis, fin, menage):
    """L'union que le survivant forme après la date d'effet ne compte pas à
    celle-ci ; « le remariage du bénéficiaire entraîne la révision de la
    retraite de réversion pour tenir compte des ressources du nouveau
    ménage » (exposé de la Cnav, « Condition de ressources ») : formé avant sa
    retraite, le ménage compte à la révision qu'elle ouvre, sous le plafond
    du ménage, et n'y compte plus s'il s'est défait avant elle (lettre de la
    Cnav du 18 avril 2007). Formé après la dernière révision, il ne change plus
    rien : « A partir de cette date de dernière révision, aucun changement de
    ressources ou de situation familiale n'est pris en compte »."""
    carriere = _carriere(simulateur, 1955, 60.0, "1958-06-10", "2015-03-10",
                         ressources=18000.0, retraite="2020-07", nouvelle_union="mariage",
                         union_depuis=depuis, union_fin=fin, apport=12000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    plafond = 2080 * 10.15 / _coefficient(simulateur, 2015, 2020)
    revue = 1.6 * plafond - 30000.0 if menage else plafond - 18000.0
    assert (round(ligne.montant, 2), ligne.ressources_retenues) == (5400.0, 0.0)
    # Formée après la date d'effet, l'union ne fait pas de son plafond celui du
    # ménage.
    assert ligne.plafond_du_menage is False
    assert ligne.reduction_de_la_revision == pytest.approx(5400.0 - revue)


def _dernier_smic_publie() -> tuple[int, float]:
    """La dernière année du barème du SMIC horaire, et son montant du 1er
    janvier, tels que le fichier de la source les écrit."""
    chemin = Path(__file__).resolve().parents[1] / "data" / "reference" / "macro" / (
        "smic_horaire.csv")
    lignes = [ligne.split(",") for ligne in chemin.read_text(encoding="utf-8").splitlines()
              if ligne and ligne[0].isdigit()]
    return int(lignes[-1][0]), float(lignes[-1][1])


def test_une_revision_a_venir_se_mesure_au_dernier_smic_publie(simulateur):
    """Les montants d'une réversion sont ceux d'une année passée, ou de
    l'année courante, où s'arrêtent les revalorisations publiées : la
    révision qu'ouvrira la retraite de 2030 se mesure au plafond de la
    dernière année dont le barème publie le SMIC, ramené aux euros de l'année
    des montants, non à un SMIC projeté."""
    carriere = _carriere(simulateur, 1960, 62.0, "1964-03-10", "2024-05-10",
                         ressources=20000.0, retraite="2030-01")
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2024)["regime_general"]
    annee, smic = _dernier_smic_publie()
    plafond = 2080 * smic / _coefficient(simulateur, 2024, annee)
    assert [jour for jour, _ in ligne.revisions] == ["2030-02-01", "2030-04-01"]
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2030-04-01", "2030-04-01")
    assert ligne.reduction_de_la_revision == pytest.approx(5400.0 - (plafond - 20000.0))


@pytest.mark.parametrize("deces", ["2030-06-10", "2026-05-10"])
def test_le_smic_de_l_an_prochain_ne_revise_pas_une_reversion_a_venir(
        simulateur, deces):
    """Le SMIC de 2027 paraît en décembre 2026, quand les montants sont encore ceux de
    2026. La veuve née en mars 1976 a cinquante-cinq ans en 2031 : sa réversion, à venir,
    est écrêtée au plafond de 2026, 2 080 × 12,02 − 70 % de 33 000 € = 1 901,60 € par an.
    Son salaire reste le même : aucune révision n'y change rien. Le barème de 2027 y
    ajoutait 572 € par an, que le décès soit de 2026 ou de 2030."""
    carriere = _carriere(simulateur, 1955, 62.0, "1976-03-10", deces,
                         ressources=33000.0, activite=33000.0,
                         variations=(("2032-01-01", 33000.0),))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2026)["regime_general"]
    assert ligne.montant == pytest.approx(1901.60)
    assert ligne.revisions
    assert [ecart for _, ecart in ligne.revisions] == pytest.approx([0.0] * len(ligne.revisions))


@pytest.mark.parametrize("retraite, derniere", [
    # Sans retraite datée, ses retraites sont servies dès la date d'effet,
    # depuis plus de trois mois (présomption ``retraites_du_survivant_servies``) :
    # la réversion n'est plus révisable dès elle.
    (None, "2015-04-01"),
    # Servies depuis plus de trois mois à la date d'effet, la réversion
    # « n'est plus révisable dès son point de départ » (circulaire Cnav
    # n° 2010/58, § 24).
    ("2014-01", "2015-04-01"),
    # Depuis moins, elle l'est jusqu'à trois mois après elles (R. 353-1-1).
    ("2015-02", "2015-05-01"),
])
def test_sa_retraite_avant_la_date_d_effet_ne_la_revise_pas(simulateur, retraite, derniere):
    """Ses retraites, servies à la date d'effet, comptent à ses ressources dès
    elle : rien ne revoit plus la réversion, que sa dernière révision fige."""
    carriere = _carriere(simulateur, 1950, 60.0, "1950-06-10", "2015-03-10",
                         ressources=18000.0, retraite=retraite)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    assert (round(ligne.montant, 2), ligne.motif) == (
        round(_plafond(simulateur, 2015) - 18000.0, 2), "ecretee")
    assert (ligne.revision_effet, ligne.reduction_de_la_revision, ligne.derniere_revision) == (
        None, 0.0, derniere)


# -- la réversion révisée avant la retraite du survivant, ou sans elle (R. 353-1-1) ----

def test_le_menage_qu_il_forme_avant_sa_retraite_la_revise_le_mois_qui_suit(simulateur):
    """« En cas de modification des ressources, la retraite de réversion
    attribuée à partir du 01/07/2004 est révisée à partir du 1er jour du mois
    qui suit la date de modification des ressources », et « le remariage du
    bénéficiaire entraîne la révision de la retraite de réversion pour tenir
    compte des ressources du nouveau ménage » (exposé de la Cnav, « Condition
    de ressources » ; circulaire Cnav n° 2010/58, § 21). Le veuf de 2015, né
    en 1958, travaille : ses 15 000 € de salaire, abattus de 30 %, laissent sa
    réversion entière sous le plafond de 2015. Il se remarie en mai 2018 : en
    juin, le plafond du ménage de 2018, 1,6 fois 2 080 fois 9,88 €, ramené
    aux euros de 2015, compte aussi les 20 000 € de sa nouvelle épouse. Ayant
    travaillé sans avoir liquidé ses retraites, il garde une réversion
    « révisable jusqu'à ce que ces droits soient liquidés » (circulaire Cnav
    n° 2007-35, § 222) : pas de dernière révision."""
    carriere = _carriere(simulateur, 1955, 60.0, "1958-06-10", "2015-03-10",
                         ressources=15000.0, activite=15000.0, nouvelle_union="mariage",
                         union_depuis="2018-05", apport=20000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    assert (round(ligne.montant, 2), ligne.motif, ligne.ressources_retenues) == (
        5400.0, "servie", pytest.approx(0.7 * 15000.0))
    revue = 1.6 * 2080 * 9.88 / _coefficient(simulateur, 2015, 2018) - (0.7 * 15000.0 + 20000.0)
    assert 0.0 < revue < 5400.0
    assert [jour for jour, _ in ligne.revisions] == ["2018-06-01"]
    assert ligne.revisions[0][1] == pytest.approx(5400.0 - revue)
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2018-06-01", None)
    assert ligne.reduction_de_la_revision == pytest.approx(5400.0 - revue)


@pytest.mark.parametrize("depuis, revision", [
    # Formé avant son âge légal, le ménage révise la réversion le mois qui suit.
    ("2014-09", "2014-10-01"),
    # Formé le mois où elle l'atteint, au jour de sa dernière révision.
    ("2014-10", "2014-11-01"),
    # Formé le jour de sa dernière révision, il ne change plus rien.
    ("2014-11", None),
])
def test_sans_retraite_ni_activite_la_derniere_revision_tombe_a_son_age_legal(
        simulateur, depuis, revision):
    """« La date de la dernière révision ne peut être postérieure [...]
    lorsque le conjoint survivant ne peut prétendre à de tels avantages, à la
    date à laquelle il atteint l'âge » de L. 161-17-2 (R. 353-1-1, b, depuis
    le 3 juin 2011) : la réversion « n'est plus révisable [...] à compter du
    1er jour du mois qui suit l'âge légal de la retraite du demandeur, s'il
    n'a pas droit à des retraites personnelles », et, depuis, « aucun
    changement de ressources ou de situation familiale n'est pris en compte »
    (exposé « Condition de ressources »). La veuve de 2010, née le 17 août
    1953, sans ressources, est tenue pour n'avoir jamais travaillé
    (présomption ``survivant_sans_droit_propre``) : soixante et un ans et deux
    mois pour sa génération (circulaire Cnav n° 2012/25, annexe 1), le 17
    octobre 2014, sa réversion figée au 1er novembre. Remariée en septembre,
    elle voit sa réversion révisée en octobre sous le plafond du ménage de
    2014, 1,6 fois 2 080 fois 9,53 €, ramené aux euros de 2010, ses 28 000 €
    comptés ; remariée en octobre, au 1er novembre, « date d'effet de la
    dernière révision » (circulaire Cnav n° 2005/17, § 322) ; remariée en
    novembre, non."""
    carriere = _carriere(simulateur, 1945, 60.0, "1953-08-17", "2010-03-10",
                         nouvelle_union="mariage", union_depuis=depuis, apport=28000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2010)["regime_general"]
    assert (round(ligne.montant, 2), ligne.motif, ligne.derniere_revision) == (
        5400.0, "servie", "2014-11-01")
    if revision is None:
        assert (ligne.revisions, ligne.revision_effet, ligne.reduction_de_la_revision) == (
            (), None, 0.0)
        return
    revue = 1.6 * 2080 * 9.53 / _coefficient(simulateur, 2010, 2014) - 28000.0
    assert 0.0 < revue < 5400.0
    assert [jour for jour, _ in ligne.revisions] == [revision]
    assert ligne.reduction_de_la_revision == pytest.approx(5400.0 - revue)


@pytest.mark.parametrize("naissance, derniere", [
    # « Assurés nés avant le 1er juillet 1951 : 60 ans » ; puis soixante ans
    # et quatre mois, neuf mois, soixante et un ans et deux mois, et sept
    # mois ; soixante-deux ans dès 1955 (circulaire Cnav n° 2012/25,
    # annexe 1).
    ("1950-03-10", "2010-04-01"),
    ("1951-09-10", "2012-02-01"),
    ("1952-05-10", "2013-03-01"),
    ("1953-08-17", "2014-11-01"),
    ("1954-02-10", "2015-10-01"),
    ("1955-06-10", "2017-07-01"),
    # Né le premier d'un mois, il atteint l'âge ce jour-là : la réversion est
    # figée au premier jour du mois qui suit.
    ("1955-07-01", "2017-08-01"),
])
def test_l_age_de_la_derniere_revision_suit_sa_generation(simulateur, naissance, derniere):
    """La cristallisation de la réversion du survivant qui ne peut prétendre à
    aucune retraite « doit, dans un tel cas, être fixée entre 60 ans et 62
    ans, selon la date de naissance de l'assuré, conformément au tableau
    figurant en annexe 1 » (circulaire Cnav n° 2012/25, § 1), au premier jour
    du mois qui suit. Le défunt meurt en mars 2008 ; la réversion court dès
    avril, chacun ayant cinquante et un ans."""
    carriere = _carriere(simulateur, 1945, 60.0, naissance, "2008-03-10")
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2008)["regime_general"]
    assert (ligne.date_effet, ligne.derniere_revision, ligne.revisions) == (
        "2008-04-01", derniere, ())


def test_le_menage_qu_il_forme_dans_les_trois_mois_de_sa_retraite_la_revise_encore(
        simulateur):
    """Sa retraite révise la réversion le mois qui suit, et la dernière
    révision vient trois mois après elle (R. 353-1-1 ; circulaire Cnav
    n° 2010/58, § 22 et 24) : le veuf de 2015, retraité en juillet 2020, voit
    sa réversion révisée en août sous le plafond de 2020, un mois de ses
    18 000 € de retraites compté, et elle reste entière. Remarié le 20 août,
    avant le 1er octobre, il la voit révisée en septembre sous le plafond du
    ménage, 1,6 fois plus haut, les 12 000 € de sa nouvelle épouse comptés :
    la situation familiale changée dans les trois mois, les ressources
    d'après le 20 août sont transposées sur les trois (circulaire Cnav
    n° 2005/17, § 146), ses retraites entières. La dernière révision, le 1er
    octobre, transpose les mêmes, et ne change rien : elle n'est pas écrite.
    La ligne dit chaque révision ; ``revision_effet`` et
    ``reduction_de_la_revision``, la dernière."""
    carriere = _carriere(simulateur, 1955, 60.0, "1958-06-10", "2015-03-10",
                         ressources=18000.0, retraite="2020-07", nouvelle_union="mariage",
                         union_depuis="2020-08-20", apport=12000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    plafond = 2080 * 10.15 / _coefficient(simulateur, 2015, 2020)
    seul, menage = plafond - 18000.0 / 3, min(5400.0, 1.6 * plafond - 30000.0)
    assert 0.0 < menage < 5400.0 < seul
    assert [jour for jour, _ in ligne.revisions] == ["2020-08-01", "2020-09-01"]
    assert [reduction for _, reduction in ligne.revisions] == [
        pytest.approx(0.0), pytest.approx(5400.0 - menage)]
    assert [ressources for _, ressources in ligne.ressources_des_revisions] == [
        pytest.approx(6000.0), pytest.approx(30000.0)]
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2020-09-01", "2020-10-01")
    assert ligne.reduction_de_la_revision == pytest.approx(5400.0 - menage)


def test_ses_cinquante_cinq_ans_revisent_la_reversion_par_l_abattement(simulateur):
    """Les revenus d'activité du survivant « font l'objet d'un abattement de
    30 % s'il est âgé de 55 ans ou plus » (R. 353-1), quel que soit l'âge où
    il les a perçus (circulaire Cnav n° 2006-37, § 7) ; « pour appliquer cette
    mesure aux pensions de réversion en cours de service », la caisse
    interroge le survivant à cinquante-cinq ans (circulaire Cnav n° 2007-35,
    § 221), et la révise au premier jour du mois qui suit (circulaire Cnav
    n° 2010/58, § 21). La veuve de 2006, née le 15 septembre 1953, a
    cinquante-trois ans à sa date d'effet : ses 14 000 € de salaire, entiers,
    réduisent sa réversion sous le plafond de 2006, 2 080 fois 8,03 €. Le 15
    septembre 2008, l'abattement les ramène à 9 800 € : en octobre, sous le
    plafond de 2008, sa réversion redevient entière."""
    carriere = _carriere(simulateur, 1945, 60.0, "1953-09-15", "2006-10-10",
                         ressources=14000.0, activite=14000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2006)["regime_general"]
    reduite = 2080 * 8.03 - 14000.0
    assert (ligne.date_effet, round(ligne.montant, 2), ligne.motif) == (
        "2006-11-01", round(reduite, 2), "ecretee")
    assert 2080 * 8.44 / _coefficient(simulateur, 2006, 2008) - 0.7 * 14000.0 > 5400.0
    assert [jour for jour, _ in ligne.revisions] == ["2008-10-01"]
    assert ligne.reduction_de_la_revision == pytest.approx(reduite - 5400.0)
    assert ligne.derniere_revision is None


def test_avant_juillet_2004_le_menage_qu_il_forme_ne_la_revise_pas(simulateur):
    """La réversion attribuée avant le 1er juillet 2004 n'est révisée aux
    règles de ressources que par une retraite personnelle prise depuis ;
    « dans tous les autres cas », elle « continue d'être servie selon les
    règles applicables avant cette date » (exposé « Condition de
    ressources » ; lettre ministérielle du 22 mars 2005, § 1) : la veuve de
    1999 qui se remarie en 2006 la garde telle quelle, et quand ce ménage se
    défait, en 2008, aussi."""
    def ligne(**union):
        carriere = _carriere(simulateur, 1930, 60.0, "1940-06-10", "1999-03-10",
                             ressources=6000.0, **union)
        return _servies(simulateur, carriere, [("regime_general", 10000.0)],
                        1999)["regime_general"]
    seule = ligne()
    for remariee in (ligne(nouvelle_union="mariage", union_depuis="2006-05", apport=30000.0),
                     ligne(nouvelle_union="mariage", union_depuis="2006-05",
                           union_fin="2008-02", apport=30000.0)):
        assert (remariee.montant, remariee.motif) == (seule.montant, seule.motif)
        assert (remariee.revisions, remariee.revision_effet,
                remariee.derniere_revision) == ((), None, None)


# -- la réversion révisée quand le ménage se défait, ou que l'activité cesse ---------

def test_le_menage_qui_se_defait_revise_la_reversion_sous_le_plafond_d_une_personne_seule(
        simulateur):
    """« En cas de modification des ressources, la retraite de réversion
    attribuée à partir du 01/07/2004 est révisée à partir du 1er jour du mois
    qui suit la date de modification des ressources » (exposé de la Cnav,
    « Condition de ressources » ; circulaire Cnav n° 2010/58, § 21). Le
    divorce, la résiliation d'un pacs, la fin du concubinage, le décès du
    nouveau conjoint changent la situation familiale, et avec elle « le
    plafond de ressources à retenir (personne seule ou ménage) » et « le
    montant des ressources elles-mêmes » (lettre de la Cnav du 18 avril
    2007) : « le salaire du conjoint doit être ignoré, et le décompte doit
    s'effectuer en retenant le plafond de ressources personne seule »
    (circulaire Cnav n° 2005/17, § 146). Le veuf de 2015, né en 1958, gagne
    25 000 €, abattus de 30 % : sa réversion est écrêtée sous le plafond de
    2015, 2 080 fois 9,61 €. Pacsé en septembre 2015, il la voit révisée en
    octobre sous le plafond du ménage, 1,6 fois plus haut, les 10 000 € de son
    partenaire comptés ; le pacs rompu en mars 2021, elle l'est encore en
    avril, sous le plafond d'une personne seule de 2021, 2 080 fois 10,25 €,
    ramené aux euros de 2015, ses seuls revenus comptés. Ayant travaillé sans
    avoir liquidé ses retraites, il la garde révisable."""
    carriere = _carriere(simulateur, 1955, 60.0, "1958-06-10", "2015-03-10",
                         ressources=25000.0, activite=25000.0, nouvelle_union="pacs",
                         union_depuis="2015-09", union_fin="2021-03", apport=10000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    seul = 2080 * 9.61 - 0.7 * 25000.0
    menage = 1.6 * 2080 * 9.61 - (0.7 * 25000.0 + 10000.0)
    revue = 2080 * 10.25 / _coefficient(simulateur, 2015, 2021) - 0.7 * 25000.0
    assert 0.0 < seul < revue < menage < 5400.0
    assert (round(ligne.montant, 2), ligne.motif) == (round(seul, 2), "ecretee")
    assert [jour for jour, _ in ligne.revisions] == ["2015-10-01", "2021-04-01"]
    assert [reduction for _, reduction in ligne.revisions] == [
        pytest.approx(seul - menage), pytest.approx(seul - revue)]
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2021-04-01", None)


def test_la_fin_de_son_activite_revise_la_reversion_le_mois_qui_suit(simulateur):
    """« Un assuré titulaire d'une pension de réversion nous informe le 20 mars
    2008 qu'il a cessé son activité professionnelle le 15 février 2008 : date
    d'effet de la révision = 1er mars 2008 » (circulaire Cnav n° 2010/58,
    § 21). La veuve de 2006, née le 15 septembre 1953, gagne 14 000 € : à
    cinquante-trois ans, entiers, ils réduisent sa réversion sous le plafond de
    2006, 2 080 fois 8,03 €. Son activité cessée le 15 février 2008, sa
    réversion est révisée le 1er mars sous le plafond de 2008 : « les
    ressources sont examinées sur les 3 mois qui précèdent cette date de
    révision » (exposé de la Cnav, « Condition de ressources »), ses revenus
    d'activité « pour leur montant réellement perçu » (circulaire RSI
    n° 2007/061, annexe 3, § 6.1), décembre, janvier et quatorze jours de
    février, en mois de trente jours, 11 511,11 € par an : elle redevient
    entière. Le 1er juin, les trois mois sans revenus ne la changent plus, et
    la révision n'est pas écrite ; ses cinquante-cinq ans, en septembre,
    n'ont plus de revenus d'activité à abattre, et ne la révisent pas. Ayant
    travaillé, elle la garde révisable jusqu'à ce qu'elle liquide ses droits
    (circulaire Cnav n° 2007-35, § 222)."""
    carriere = _carriere(simulateur, 1945, 60.0, "1953-09-15", "2006-10-10",
                         ressources=14000.0, activite=14000.0, fin_d_activite="2008-02-15")
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2006)["regime_general"]
    reduite = 2080 * 8.03 - 14000.0
    assert (ligne.date_effet, round(ligne.montant, 2), ligne.motif) == (
        "2006-11-01", round(reduite, 2), "ecretee")
    percus = 14000.0 * (2 + 14 / 30) / 3
    assert 2080 * 8.44 / _coefficient(simulateur, 2006, 2008) - percus > 5400.0
    assert [jour for jour, _ in ligne.revisions] == ["2008-03-01"]
    assert ligne.ressources_des_revisions == (("2008-03-01", pytest.approx(percus)),)
    assert ligne.reduction_de_la_revision == pytest.approx(reduite - 5400.0)
    assert ligne.derniere_revision is None


def test_le_menage_qui_se_defait_apres_sa_derniere_revision_ne_change_rien(simulateur):
    """« A partir de cette date de dernière révision, aucun changement de
    ressources ou de situation familiale n'est pris en compte » (exposé de la
    Cnav, « Condition de ressources ») : la veuve de 2010, née le 17 août 1953,
    remariée en septembre 2014, voit sa réversion révisée en octobre sous le
    plafond du ménage, puis figée au 1er novembre, à son âge légal ; son
    divorce de 2016 n'y change plus rien."""
    carriere = _carriere(simulateur, 1945, 60.0, "1953-08-17", "2010-03-10",
                         nouvelle_union="mariage", union_depuis="2014-09",
                         union_fin="2016-06", apport=28000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2010)["regime_general"]
    assert [jour for jour, _ in ligne.revisions] == ["2014-10-01"]
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2014-10-01", "2014-11-01")


def test_l_activite_qu_il_reprend_revise_la_reversion_le_mois_qui_suit(simulateur):
    """La réversion « est révisable en cas de variation dans le montant des
    ressources » (R. 353-1-1), et c'est la règle qui s'applique « lorsque,
    notamment, la variation du montant des ressources résulte de la variation
    des revenus professionnels du conjoint survivant » (circulaire Cnav
    n° 2006-6, § 12) : « la réduction, l'augmentation, la suspension ou le
    rétablissement de la prestation » prend effet « à compter du premier jour
    du mois suivant la date de variation des ressources » (circulaire Cnav
    n° 2010/58, § 21). La veuve de 2006, née le 15 septembre 1953, sans
    ressources au décès, reçoit sa réversion entière, 5 400 €. Elle commence
    une activité le 15 mars 2007, qui lui rapporte 14 000 € par an : sa
    réversion est révisée le 1er avril sous le plafond de 2007, 2 080 fois
    8,27 €, ramené aux euros de 2006, sur les trois mois qui précèdent (exposé
    de la Cnav, « Condition de ressources »), ses revenus tels que perçus, les
    seize derniers jours de mars en mois de trente jours (circulaire RSI
    n° 2007/061, annexe 3, § 6.1 et 7) : elle reste entière. Le modèle la
    révise encore le premier mois dont les trois mois ne portent plus que ses
    revenus nouveaux, le 1er juillet : ses revenus entiers la réduisent. À ses
    cinquante-cinq ans, abattus de 30 %, ils la laissent entière sous le
    plafond de 2008, 2 080 fois 8,44 €. Ayant travaillé, elle la garde
    révisable jusqu'à ce qu'elle liquide ses droits (circulaire Cnav n° 2007-35,
    § 222) : son âge légal ne la fige plus."""
    carriere = _carriere(simulateur, 1945, 60.0, "1953-09-15", "2006-10-10",
                         variations=(("2007-03-15", 14000.0),))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2006)["regime_general"]
    assert (ligne.date_effet, round(ligne.montant, 2), ligne.motif) == (
        "2006-11-01", 5400.0, "servie")
    plafond = 2080 * 8.27 / _coefficient(simulateur, 2006, 2007)
    percus, reduite = 14000.0 * (16 / 30) / 3, plafond - 14000.0
    assert 0.0 < reduite < 5400.0 < plafond - percus
    assert 2080 * 8.44 / _coefficient(simulateur, 2006, 2008) - 0.7 * 14000.0 > 5400.0
    assert [jour for jour, _ in ligne.revisions] == ["2007-04-01", "2007-07-01", "2008-10-01"]
    assert [reduction for _, reduction in ligne.revisions] == [
        pytest.approx(0.0), pytest.approx(5400.0 - reduite), pytest.approx(0.0)]
    assert [ressources for _, ressources in ligne.ressources_des_revisions] == [
        pytest.approx(percus), pytest.approx(14000.0), pytest.approx(0.7 * 14000.0)]
    assert ligne.derniere_revision is None


def test_le_salaire_qui_change_revise_la_reversion_le_mois_qui_suit(simulateur):
    """« La variation des revenus professionnels du conjoint survivant »
    révise la réversion le mois qui suit (circulaire Cnav n° 2006-6, § 12 ;
    circulaire Cnav n° 2010/58, § 21) : le veuf de 2015, né le 10 juin 1958,
    gagne 15 000 €, abattus de 30 % à cinquante-six ans, qui laissent sa
    réversion entière sous le plafond de 2015. Son salaire passe à 25 000 € le
    15 mars 2018 : sa réversion est révisée le 1er avril, sous le plafond de
    2018, 2 080 fois 9,88 €, ramené aux euros de 2015, sur ses revenus
    abattus des trois mois qui précèdent, tels que perçus — janvier, février et
    quatorze jours de mars à l'ancien salaire, seize au nouveau —, qui la
    laissent entière ; le 1er juillet, sur ses seuls nouveaux revenus, qui la
    réduisent. Ayant travaillé sans avoir liquidé ses retraites, il la garde
    révisable."""
    carriere = _carriere(simulateur, 1955, 60.0, "1958-06-10", "2015-03-10",
                         ressources=15000.0, activite=15000.0,
                         variations=(("2018-03-15", 25000.0),))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    assert 2080 * 9.61 - 0.7 * 15000.0 > 5400.0
    assert (round(ligne.montant, 2), ligne.motif) == (5400.0, "servie")
    plafond = 2080 * 9.88 / _coefficient(simulateur, 2015, 2018)
    percus = 0.7 * (15000.0 * (2 + 14 / 30) + 25000.0 * 16 / 30) / 3
    revue = plafond - 0.7 * 25000.0
    assert 0.0 < revue < 5400.0 < plafond - percus
    assert [jour for jour, _ in ligne.revisions] == ["2018-04-01", "2018-07-01"]
    assert [reduction for _, reduction in ligne.revisions] == [
        pytest.approx(0.0), pytest.approx(5400.0 - revue)]
    assert [ressources for _, ressources in ligne.ressources_des_revisions] == [
        pytest.approx(percus), pytest.approx(0.7 * 25000.0)]
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2018-07-01", None)


def test_les_ressources_du_nouveau_conjoint_qui_changent_revisent_la_reversion(simulateur):
    """La variation des revenus professionnels « du ménage » la révise de même
    (circulaire Cnav n° 2006-6, § 12). Le veuf de 2015, né le 10 juin 1958,
    15 000 € de salaire abattus, a sa réversion entière ; remarié en mai 2018 à
    une conjointe qui gagne 20 000 €, il la voit révisée le 1er juin sous le
    plafond du ménage, 1,6 fois 2 080 fois 9,88 €, ramené aux euros de 2015 :
    l'union formée en mai, ses ressources d'après elle sont transposées sur les
    trois mois (circulaire Cnav n° 2005/17, § 146). Les ressources de sa
    conjointe tombent à 12 000 € en janvier 2020 : sa réversion est révisée le
    1er février, sous le plafond du ménage de 2020, 1,6 fois 2 080 fois
    10,15 €, sur les trois mois qui précèdent, tels que perçus — novembre et
    décembre à 20 000 € par an, janvier à 12 000 € —, encore un peu réduite ;
    entière le 1er avril, les trois mois à 12 000 €."""
    carriere = _carriere(simulateur, 1955, 60.0, "1958-06-10", "2015-03-10",
                         ressources=15000.0, activite=15000.0, nouvelle_union="mariage",
                         union_depuis="2018-05", apport=20000.0,
                         variations_de_l_apport=(("2020-01", 12000.0),))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    assert (round(ligne.montant, 2), ligne.motif) == (5400.0, "servie")
    menage = (1.6 * 2080 * 9.88 / _coefficient(simulateur, 2015, 2018)
              - (0.7 * 15000.0 + 20000.0))
    assert 0.0 < menage < 5400.0
    plafond = 1.6 * 2080 * 10.15 / _coefficient(simulateur, 2015, 2020)
    percus = 0.7 * 15000.0 + (2 * 20000.0 + 12000.0) / 3
    assert 0.0 < plafond - percus < 5400.0 < plafond - (0.7 * 15000.0 + 12000.0)
    assert [jour for jour, _ in ligne.revisions] == ["2018-06-01", "2020-02-01", "2020-04-01"]
    assert [reduction for _, reduction in ligne.revisions] == [
        pytest.approx(5400.0 - menage), pytest.approx(5400.0 - (plafond - percus)),
        pytest.approx(0.0)]
    assert [ressources for _, ressources in ligne.ressources_des_revisions] == [
        pytest.approx(0.7 * 15000.0 + 20000.0), pytest.approx(percus),
        pytest.approx(0.7 * 15000.0 + 12000.0)]
    assert ligne.derniere_revision is None


def test_les_ressources_qui_varient_apres_sa_derniere_revision_ne_changent_rien(simulateur):
    """« A partir de cette date de dernière révision, aucun changement de
    ressources ou de situation familiale n'est pris en compte » (exposé de la
    Cnav, « Condition de ressources ») : la veuve de 2010, née le 17 août 1953,
    remariée en septembre 2014, figée au 1er novembre à son âge légal, sans
    activité jusque-là ; ni l'activité qu'elle commence en 2015, ni les
    ressources de son conjoint qui tombent en 2016 n'y changent plus rien. Et
    la réversion attribuée avant juillet 2004 « continue d'être servie selon les
    règles applicables avant cette date » quand ses ressources varient, sans
    retraite prise depuis (exposé « Condition de ressources »)."""
    carriere = _carriere(simulateur, 1945, 60.0, "1953-08-17", "2010-03-10",
                         nouvelle_union="mariage", union_depuis="2014-09", apport=28000.0,
                         variations=(("2015-03", 12000.0),),
                         variations_de_l_apport=(("2016-01", 10000.0),))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2010)["regime_general"]
    assert [jour for jour, _ in ligne.revisions] == ["2014-10-01"]
    assert (ligne.revision_effet, ligne.derniere_revision) == ("2014-10-01", "2014-11-01")
    ancienne = _carriere(simulateur, 1930, 60.0, "1940-06-10", "1999-03-10",
                         ressources=12000.0, activite=12000.0,
                         variations=(("2001-05", 15000.0),))
    ligne = _servies(simulateur, ancienne, [("regime_general", 10000.0)],
                     1999)["regime_general"]
    assert (ligne.revisions, ligne.derniere_revision) == ((), None)


def test_la_date_d_effet_retient_les_trois_mois_qui_la_precedent_depuis_le_deces(simulateur):
    """« Les ressources à prendre en compte lors de la demande sont celles
    afférentes aux trois mois civils précédant la date d'effet de la pension
    de réversion » (R. 353-1), les revenus d'activité « pour leur montant
    réellement perçu au cours de la période de référence » (circulaire RSI
    n° 2007/061, annexe 3, § 6.1) ; quand la situation familiale change dans
    la période — le décès de l'assuré en est un (lettre de la Cnav du 18 avril
    2007) —, celles qui suivent le changement, « transposées sur 3 mois », en
    mois de trente jours (§ 7, exemple 1). La veuve de 2006, née le 15
    septembre 1953, gagne 20 000 € par an ; son mari meurt le 10 octobre, et
    son activité cesse le 25 : sa réversion part le 1er novembre, sur les
    vingt et un jours qui suivent le décès, dont quinze de salaire, soit
    14 285,71 € par an, qui la réduisent sous le plafond de 2006, 2 080 fois
    8,03 €. Le modèle la révise le premier mois dont les trois mois ne portent
    plus de salaire, le 1er février 2007, comme la caisse qui, la date d'effet
    passée, « calcule différents dépassements jusqu'à stabilisation des
    ressources » (circulaire RSI n° 2007/061, annexe 3, exemples) : elle
    redevient entière."""
    carriere = _carriere(simulateur, 1945, 60.0, "1953-09-15", "2006-10-10",
                         ressources=20000.0, activite=20000.0, fin_d_activite="2006-10-25")
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2006)["regime_general"]
    percus = 20000.0 * 15 / 21
    reduite = 2080 * 8.03 - percus
    assert ligne.date_effet == "2006-11-01"
    assert ligne.ressources_retenues == pytest.approx(percus)
    assert (round(ligne.montant, 2), ligne.motif) == (round(reduite, 2), "ecretee")
    assert ligne.periode_de_reference == 3
    assert 2080 * 8.27 / _coefficient(simulateur, 2006, 2007) > 5400.0
    assert ligne.revisions == (("2007-02-01", pytest.approx(reduite - 5400.0)),)
    assert ligne.ressources_des_revisions == (("2007-02-01", 0.0),)


def test_au_dela_du_quart_du_plafond_la_date_d_effet_retient_les_douze_mois(simulateur):
    """« Lorsqu'elles excèdent le quart du plafond [...], il leur est substitué
    celles afférentes aux douze mois civils précédant cette date, qui sont
    alors comparées au montant annuel de ce plafond » (R. 353-1). La veuve de
    2010, née le 10 juin 1956, attend ses cinquante-cinq ans : sa réversion part
    le 1er juillet 2011. Elle gagne 10 000 € par an, 40 000 € depuis le 1er mai
    2011 : avril, mai et juin, abattus de 30 %, valent 21 000 € par an, plus
    que le plafond de 2010, 2 080 fois 8,86 € ; les douze mois de juillet 2010
    à juin 2011, 10 500 €, la laissent entière. Une révision n'apprécie que
    trois mois (circulaire Cnav n° 2005/17, § 321) : le 1er août, quand ils ne
    portent plus que son nouveau salaire, 28 000 € abattus la suspendent."""
    carriere = _carriere(simulateur, 1950, 60.0, "1956-06-10", "2010-03-10",
                         ressources=10000.0, activite=10000.0,
                         variations=(("2011-05-01", 40000.0),))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2010)["regime_general"]
    assert 0.7 * (10000.0 + 2 * 40000.0) / 3 > 2080 * 8.86
    assert ligne.date_effet == "2011-07-01"
    assert ligne.ressources_retenues == pytest.approx(0.7 * (10 * 10000.0 + 2 * 40000.0) / 12)
    assert (round(ligne.montant, 2), ligne.motif) == (5400.0, "servie")
    assert ligne.periode_de_reference == 12
    # Les trois mois puis les douze, au seul moment de la date d'effet.
    assert (ligne.ressources_examinees_au, ligne.moments_examines) == (
        "date_d_effet", ("date_d_effet",))
    assert ligne.revisions == (("2011-08-01", pytest.approx(5400.0)),)
    assert ligne.ressources_des_revisions == (("2011-08-01", pytest.approx(0.7 * 40000.0)),)


def test_sa_retraite_du_jour_de_la_date_d_effet_ne_compte_qu_a_la_revision(simulateur):
    """Les trois mois civils qui précèdent la date d'effet ne portent pas le
    droit propre qui commence ce jour-là : la caisse ne le compte pas « à la
    date d'effet de la PR puisque la date d'effet du DP est le 01/10/06 », et
    le compte à la révision du mois qui suit (circulaire RSI n° 2007/061,
    annexe 3, exemple 3). La veuve de 2015, née le 5 avril 1952, prend sa
    retraite, 18 000 € par an, le 1er avril, quand sa réversion part : entière
    à sa date d'effet ; révisée le 1er mai, sur les cinquante et un jours qui
    suivent le décès du 10 mars, dont trente de retraite, qui la laissent
    entière ; puis le 1er juillet, sa dernière révision, sur trois mois de
    retraite, qui la réduisent sous le plafond de 2015, 2 080 fois 9,61 €."""
    carriere = _carriere(simulateur, 1950, 65.0, "1952-04-05", "2015-03-10",
                         ressources=18000.0, retraite="2015-04-01")
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2015)["regime_general"]
    assert ligne.date_effet == "2015-04-01"
    assert ligne.ressources_retenues == 0.0
    assert (round(ligne.montant, 2), ligne.motif) == (5400.0, "servie")
    assert ligne.periode_de_reference == 3
    revue = 2080 * 9.61 - 18000.0
    assert ligne.revisions == (("2015-05-01", pytest.approx(0.0)),
                               ("2015-07-01", pytest.approx(5400.0 - revue)))
    assert ligne.ressources_des_revisions == (
        ("2015-05-01", pytest.approx(18000.0 * 30 / 51)), ("2015-07-01", pytest.approx(18000.0)))
    assert ligne.derniere_revision == "2015-07-01"


#: Le plafond de 1996, 2 080 fois le SMIC horaire du 1er janvier, 36,98 francs.
PLAFOND_DE_1996 = 2080 * 36.98 / 6.55957


def test_avant_juillet_2004_le_deces_ouvre_ce_que_la_demande_ferme(simulateur):
    """« Les ressources à prendre en compte sont celles afférentes aux trois
    mois civils précédant la date de la demande ; leur montant ne doit pas
    alors excéder le quart du montant annuel [...]. Dans le cas contraire, ce
    montant annuel est comparé aux ressources afférentes aux douze mois civils
    précédant la date de la demande. Si les conditions de ressources ne sont
    pas remplies à la date de la demande, elles sont appréciées à la date du
    décès, compte tenu des dispositions en vigueur à cette date » (R. 353-1,
    rédaction du 30 novembre 1990) : « celles des 3 mois civils précédant le
    décès », puis des douze (exposé de la Cnav, « Condition de ressources »).
    La veuve de 1996, née le 15 juin 1945, n'a pas d'activité quand son mari
    meurt, le 10 mars ; elle en prend une le 1er janvier 1997, qui lui rapporte
    30 000 € par an. Sa réversion part le 1er juillet 2000, à cinquante-cinq
    ans ; sa demande, présumée le mois qui précède, en juin, retient mars, avril
    et mai, puis juin 1999 à mai 2000, au-dessus du plafond ; les trois mois
    qui précèdent le décès, de décembre 1995 à février 1996, ne portent rien :
    elle la reçoit entière."""
    carriere = _carriere(simulateur, 1935, 60.0, "1945-06-15", "1996-03-10",
                         mariage="1965-05-01", variations=(("1997-01-01", 30000.0),))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     1996)["regime_general"]
    assert 30000.0 > PLAFOND_DE_1996
    assert (ligne.version, ligne.date_effet) == ("taux_54", "2000-07-01")
    assert (round(ligne.montant, 2), ligne.motif) == (5400.0, "servie")
    assert (ligne.ressources_examinees_au, ligne.periode_de_reference) == ("deces", 3)
    # La demande, examinée d'abord, refusée : la ligne le dit.
    assert ligne.moments_examines == ("demande", "deces")
    assert ligne.ressources_retenues == 0.0


def test_avant_juillet_2004_la_demande_retient_les_douze_mois_qui_la_precedent(simulateur):
    """Au-delà du quart du plafond, les douze mois civils qui précèdent la
    demande (R. 353-1, rédaction du 30 novembre 1990), que le survivant est
    présumé déposer le mois qui précède sa date d'effet. La veuve de 1996, née
    le 15 juin 1945, gagne 6 000 € par an quand son mari meurt, 36 000 € depuis
    le 1er avril 2000 : mars, avril et mai valent 26 000 € par an, plus que le
    plafond ; les douze mois de juin 1999 à mai 2000, 11 000 €, moins. Sa
    réversion, au 1er juillet 2000, est entière, quand les trois mois qui
    précèdent sa date d'effet, puis les douze, la lui auraient refusée."""
    carriere = _carriere(simulateur, 1935, 60.0, "1945-06-15", "1996-03-10",
                         mariage="1965-05-01", ressources=6000.0, activite=6000.0,
                         variations=(("2000-04-01", 36000.0),))
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     1996)["regime_general"]
    assert (6000.0 + 2 * 36000.0) / 3 > PLAFOND_DE_1996 > (10 * 6000.0 + 2 * 36000.0) / 12
    assert (9 * 6000.0 + 3 * 36000.0) / 12 > PLAFOND_DE_1996
    assert ligne.date_effet == "2000-07-01"
    assert (round(ligne.montant, 2), ligne.motif) == (5400.0, "servie")
    assert (ligne.ressources_examinees_au, ligne.periode_de_reference) == ("demande", 12)
    assert ligne.moments_examines == ("demande",)
    assert ligne.ressources_retenues == pytest.approx(11000.0)


def test_avant_juillet_2004_le_plafond_est_au_smic_en_vigueur_a_la_demande(simulateur):
    """Le survivant « ne dispose pas, à la date de la demande de pension de
    réversion, de ressources personnelles dépassant le montant annuel du salaire
    minimum de croissance », « calculé sur la base de 2 080 fois le montant
    horaire » (R. 353-1, rédaction du 30 novembre 1990, LEGIARTI000006749452) :
    le SMIC en vigueur à la demande, et non celui du 1er janvier. Circulaire
    Cnav n° 2002/44 : « Le montant horaire du SMIC ayant été porté à 6,83 euros à
    compter du 1er juillet 2002 [...] le plafond annuel de ressources à retenir à
    partir de cette date est le suivant : 6,83 euros x 2080 = 14 206,40 euros »
    (action 175, écart lourd n° 4 des circulaires). La veuve de 2002, née en
    1940, gagne 14 000 € par an ; son mari meurt le 10 août, sa demande est
    d'août : ses trois mois, 3 500 €, passent le quart du plafond de janvier,
    2 080 fois 6,67 €, et ses douze le plafond entier ; ils restent sous le quart
    de celui de juillet. Sa réversion est servie, quand le modèle la refusait."""
    carriere = _carriere(simulateur, 1938, 65.0, "1940-06-15", "2002-08-10",
                         mariage="1962-05-01", ressources=14000.0, activite=14000.0)
    ligne = _servies(simulateur, carriere, [("regime_general", 10000.0)],
                     2002)["regime_general"]
    assert 14000.0 / 4 > 2080 * 6.67 / 4 and 14000.0 > 2080 * 6.67
    assert 14000.0 / 4 <= 2080 * 6.83 / 4
    assert (ligne.version, ligne.date_effet) == ("taux_54", "2002-09-01")
    assert (ligne.ressources_examinees_au, ligne.periode_de_reference) == ("demande", 3)
    assert (round(ligne.montant, 2), ligne.motif) == (5400.0, "servie")


def test_avant_juillet_1974_les_ressources_s_apprecient_au_deces(simulateur):
    """« Pour l'ouverture du droit à pension de réversion [...], est
    considéré comme à charge le conjoint dont les ressources personnelles,
    appréciées à la date du décès de l'assuré dans les conditions fixées par
    le décret n° 64-300 du 1er avril 1964, ne dépassent pas le montant annuel
    du salaire minimum de croissance » (décret n° 71-123, article 2, depuis le
    1er mars 1971) ; c'est à partir du 1er juillet 1974 qu'elles s'apprécient
    « soit à la date de la demande, soit, si la condition n'est pas remplie à
    cette date, à la date du décès » (circulaire Cnav n° 31/75, § 233). La
    veuve de 1972, née le 15 mars 1907, gagne 3 000 € par an jusqu'au 30 juin,
    la veille de sa date d'effet : les trois mois qui précèdent le décès du 10
    juin, puis les douze, passent le plafond de 1972, 2 080 fois 3,94 francs.
    Sa réversion est refusée."""
    carriere = _carriere(simulateur, 1905, 65.0, "1907-03-15", "1972-06-10",
                         mariage="1930-05-01", ressources=3000.0, activite=3000.0,
                         fin_d_activite="1972-06-30")
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)],
                     1972)["regime_general"]
    assert 3000.0 > 2080 * 3.94 / 6.55957
    assert (ligne.version, ligne.date_effet) == ("avant_1973", "1972-07-01")
    assert (ligne.montant, ligne.motif) == (0.0, "ressources")
    assert (ligne.ressources_examinees_au, ligne.periode_de_reference) == ("deces", 12)
    # Le décès seul, sans demande examinée avant lui.
    assert ligne.moments_examines == ("deces",)
    assert ligne.ressources_retenues == pytest.approx(3000.0)


#: Des saisies où la réversion du régime général se révise avant la retraite
#: du survivant, ou sans elle : le veuf de 2015 qui travaille et se remarie en
#: 2018 ; la veuve de 2010, sans ressources, remariée avant son âge légal ; le
#: veuf retraité en juillet 2020, remarié en août ; la veuve de 2006 à qui ses
#: cinquante-cinq ans valent l'abattement ; la veuve de 2023, sans ressources ni
#: ménage, dont la réversion se fige à son âge légal ; le veuf de 2015 pacsé en
#: septembre, le pacs rompu en mars 2021 ; la veuve de 2006 qui cesse son
#: activité en février 2008. Chacune avec les jours de ses révisions, et celui
#: où elle n'est plus révisable.
CAS_DES_REVISIONS = [
    ({"naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
      "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "15000",
      "activite_conjoint": "15000", "nouvelle_union": "mariage",
      "nouvelle_union_depuis": "2018-05", "ressources_nouveau_conjoint": "20000"},
     ["2018-06-01"], None),
    ({"naissance": "1945", "liquidation": "60", "conjoint": "1953-08", "deces": "2010-03",
      "nouvelle_union": "mariage", "nouvelle_union_depuis": "2014-09",
      "ressources_nouveau_conjoint": "28000"}, ["2014-10-01"], "2014-11-01"),
    ({"naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
      "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "18000",
      "conjoint_retraite": "2020-07", "nouvelle_union": "mariage",
      "nouvelle_union_depuis": "2020-08", "ressources_nouveau_conjoint": "12000"},
     ["2020-08-01", "2020-09-01"], "2020-10-01"),
    ({"naissance": "1945", "liquidation": "60", "conjoint": "1953-09", "deces": "2006-10",
      "ressources_conjoint": "14000", "activite_conjoint": "14000"}, ["2008-10-01"], None),
    ({"naissance": "1960", "liquidation": "62", "conjoint": "1962", "deces": "2023-05"},
     [], "2024-08-01"),
    ({"naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
      "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "25000",
      "activite_conjoint": "25000", "nouvelle_union": "pacs",
      "nouvelle_union_depuis": "2015-09", "nouvelle_union_fin": "2021-03",
      "ressources_nouveau_conjoint": "10000"}, ["2015-10-01", "2021-04-01"], None),
    ({"naissance": "1945", "liquidation": "60", "conjoint": "1953-09", "deces": "2006-10",
      "ressources_conjoint": "14000", "activite_conjoint": "14000",
      "activite_conjoint_fin": "2008-02"}, ["2008-03-01"], None),
    # Les ressources qui varient autrement : la veuve de 2006, sans ressources,
    # qui commence une activité en mars 2007 ; le veuf de 2015 dont le salaire
    # passe à 25 000 € en mars 2018 ; remarié en mai 2018, sa conjointe dont les
    # ressources tombent à 12 000 € en janvier 2020. Chacune révisée le mois
    # qui suit, sur les trois mois qui précèdent, tels que perçus, puis quand
    # les trois mois ne portent plus que les revenus nouveaux.
    ({"naissance": "1945", "liquidation": "60", "conjoint": "1953-09", "deces": "2006-10",
      "activite_conjoint_variations": "2007-03:14000"},
     ["2007-04-01", "2007-06-01", "2008-10-01"], None),
    ({"naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
      "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "15000",
      "activite_conjoint": "15000", "activite_conjoint_variations": "2018-03:25000"},
     ["2018-04-01", "2018-06-01"], None),
    ({"naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
      "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "15000",
      "activite_conjoint": "15000", "nouvelle_union": "mariage",
      "nouvelle_union_depuis": "2018-05", "ressources_nouveau_conjoint": "20000",
      "ressources_nouveau_conjoint_variations": "2020-01:12000"},
     ["2018-06-01", "2020-02-01", "2020-04-01"], None),
]


def test_les_deux_moteurs_revisent_la_reversion_avant_sa_retraite():
    """Le résultat entier, des six scénarios, est celui que le témoin des
    sorties fige ; chaque cas révise la réversion du régime général aux jours
    qu'il dit, et la fige au jour qu'il dit."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    attendus = _simules([cas for cas, _, _ in CAS_DES_REVISIONS])
    for attendu, (_, revisions, derniere) in zip(attendus, CAS_DES_REVISIONS):
        ligne, = (r for r in attendu["resultat"]["reversion"]["regimes"]
                  if r["regime"] == "regime_general")
        assert ([r["date"] for r in ligne["revisions"]], ligne["derniere_revision"]) == (
            revisions, derniere), ligne


#: Des saisies où la retraite du survivant suit la date d'effet de sa
#: réversion : la veuve de 1999 qui la prend en 2008, que les règles de
#: ressources de 2004 recalculent ; le veuf de 2015 qui la prend en 2020, seul
#: ou remarié en 2018 ; la veuve de 2024 qui la prendra en 2030. Chacune avec
#: le jour de la dernière révision de sa réversion du régime général — sa
#: retraite, que la révision du mois qui suit ne compte que pour un mois depuis
#: 2010, la revoit encore trois mois après elle —, et celui où elle n'est plus
#: révisable.
CAS_DE_LA_REVISION = [
    ({"naissance": "1930", "liquidation": "60", "conjoint": "1940-06", "deces": "1999-03",
      "ressources_conjoint": "12000", "conjoint_retraite": "2008-03"},
     "2008-03-01", "2008-06-01"),
    ({"naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
      "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "18000",
      "conjoint_retraite": "2020-07"}, "2020-10-01", "2020-10-01"),
    ({"naissance": "1955", "liquidation": "60", "sexe": "F", "conjoint": "1958-06",
      "conjoint_sexe": "H", "deces": "2015-03", "ressources_conjoint": "18000",
      "conjoint_retraite": "2020-07", "nouvelle_union": "mariage",
      "nouvelle_union_depuis": "2018-05", "ressources_nouveau_conjoint": "12000"},
     "2020-10-01", "2020-10-01"),
    ({"naissance": "1960", "liquidation": "62", "conjoint": "1964-03", "deces": "2024-05",
      "ressources_conjoint": "20000", "conjoint_retraite": "2030-01"},
     "2030-04-01", "2030-04-01"),
]


def test_les_deux_moteurs_revoient_la_reversion_a_sa_retraite():
    """Le résultat entier, des six scénarios, est celui que le témoin des
    sorties fige ; chaque cas revoit la réversion du régime général en dernier
    au jour qu'il dit, et la fige trois mois après sa retraite."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    attendus = _simules([cas for cas, _, _ in CAS_DE_LA_REVISION])
    for attendu, (_, revision, derniere) in zip(attendus, CAS_DE_LA_REVISION):
        ligne, = (r for r in attendu["resultat"]["reversion"]["regimes"]
                  if r["regime"] == "regime_general")
        assert (ligne["revision_effet"], ligne["derniere_revision"]) == (
            revision, derniere), ligne


def test_les_deux_moteurs_comptent_ses_retraites_entieres_avant_juillet_2010():
    """Au régime général, avant le 30 juin 2010, la révision qui suit la
    retraite du survivant la compte entière, « 3 mois de DP alors qu'un seul
    mois est servi » (circulaire RSI n° 2007/061, annexe 3, § 6.2), ce que les
    versions de la fiche disent (``retraites_entieres_a_la_revision``) et que
    le portage lit dans son paquet : la veuve de 2006, retraitée en janvier
    2008, voit sa réversion revue une seule fois, le 1er février, et figée le
    1er avril, au témoin des sorties. Le cas est du niveau ``complet`` : le
    paquet que GitHub refait le porte."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    cas = {"naissance": "1945", "liquidation": "60", "conjoint": "1950-03",
           "deces": "2006-10", "ressources_conjoint": "14000", "conjoint_retraite": "2008-01"}
    attendu, = _simules([cas])
    ligne, = (r for r in attendu["resultat"]["reversion"]["regimes"]
              if r["regime"] == "regime_general")
    assert [revision["date"] for revision in ligne["revisions"]] == ["2008-02-01"]
    assert [revision["ressources"] for revision in ligne["revisions"]] == [14000.0]
    assert ligne["derniere_revision"] == "2008-04-01"


#: Des saisies où la date d'effet de la réversion du régime général retient
#: les trois ou les douze mois qui la précèdent (R. 353-1) : la veuve de 2006
#: dont l'activité cesse quinze jours après le décès ; la veuve de 2010 dont le
#: salaire quadruple deux mois avant ses cinquante-cinq ans ; la veuve de 2015,
#: retraitée le jour où sa réversion part. Chacune avec les mois de sa période
#: de référence et les jours de ses révisions.
CAS_DE_LA_DATE_D_EFFET = [
    ({"naissance": "1945", "liquidation": "60", "conjoint": "1953-09-15",
      "deces": "2006-10-10", "ressources_conjoint": "20000", "activite_conjoint": "20000",
      "activite_conjoint_fin": "2006-10-25"}, 3, ["2007-02-01"]),
    ({"naissance": "1950", "liquidation": "60", "conjoint": "1956-06-10",
      "deces": "2010-03-10", "ressources_conjoint": "10000", "activite_conjoint": "10000",
      "activite_conjoint_variations": "2011-05-01:40000"}, 12, ["2011-08-01"]),
    ({"naissance": "1950", "liquidation": "65", "conjoint": "1952-04-05",
      "deces": "2015-03-10", "ressources_conjoint": "18000", "conjoint_retraite": "2015-04"},
     3, ["2015-05-01", "2015-07-01"]),
]


def test_les_deux_moteurs_retiennent_les_trois_ou_douze_mois_de_la_date_d_effet():
    """Le résultat entier, des six scénarios, est celui que le témoin des
    sorties fige ; chaque cas retient, à la date d'effet de la réversion du régime
    général, les mois qu'il dit, et la révise aux jours qu'il dit. Le portage
    lit la période de référence dans les versions de son paquet : le cas est du
    niveau ``complet``, que GitHub joue sur le paquet qu'il refait."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    attendus = _simules([cas for cas, _, _ in CAS_DE_LA_DATE_D_EFFET])
    for attendu, (_, mois, revisions) in zip(attendus, CAS_DE_LA_DATE_D_EFFET):
        ligne, = (r for r in attendu["resultat"]["reversion"]["regimes"]
                  if r["regime"] == "regime_general")
        assert (ligne["periode_de_reference"], [r["date"] for r in ligne["revisions"]]) == (
            mois, revisions), ligne


#: Des saisies où la réversion du régime général d'avant juillet 2004 examine
#: les ressources de la demande, puis celles du décès (R. 353-1) : la veuve de
#: 1996 qui prend une activité après le décès, que le décès ouvre ; celle dont
#: le salaire sextuple deux mois avant sa demande, que les douze mois de sa
#: demande ouvrent ; la veuve de 1972, que les ressources de son décès ferment ;
#: la veuve de 2002, que le SMIC de sa demande ouvre.
#: Chacune avec les moments examinés, le dernier celui de ses ressources — la
#: demande refusée avant le décès —, les mois de leur période, et le motif de
#: sa réversion.
CAS_DE_LA_DEMANDE = [
    ({"naissance": "1935", "liquidation": "60", "conjoint": "1945-06-15", "mariage": "1965-05",
      "deces": "1996-03-10", "activite_conjoint_variations": "1997-01-01:30000"},
     ["demande", "deces"], 3, "servie"),
    ({"naissance": "1935", "liquidation": "60", "conjoint": "1945-06-15", "mariage": "1965-05",
      "deces": "1996-03-10", "ressources_conjoint": "6000", "activite_conjoint": "6000",
      "activite_conjoint_variations": "2000-04-01:36000"}, ["demande"], 12, "servie"),
    ({"naissance": "1905", "liquidation": "65", "conjoint": "1907-03-15", "mariage": "1930-05",
      "deces": "1972-06-10", "ressources_conjoint": "3000", "activite_conjoint": "3000",
      "activite_conjoint_fin": "1972-06-30"}, ["deces"], 12, "ressources"),
    # La veuve de 2002 sous le plafond du SMIC d'août, 6,83 €, et non de
    # janvier, 6,67 € (R. 353-1, rédaction de 1990 ; circulaire Cnav n° 2002/44).
    ({"naissance": "1938", "liquidation": "65", "conjoint": "1940-06-15", "mariage": "1962-05",
      "deces": "2002-08-10", "ressources_conjoint": "14000", "activite_conjoint": "14000"},
     ["demande"], 3, "servie"),
]


def test_les_deux_moteurs_examinent_la_demande_puis_le_deces():
    """Le résultat entier, des six scénarios, est celui que le témoin des
    sorties fige ; chaque cas examine les moments qu'il dit, retient les
    ressources du dernier, sur les mois qu'il dit, et en tire le motif qu'il
    dit. Le portage lit les moments
    dans les versions de son paquet : le cas est du niveau ``complet``, que
    GitHub joue sur le paquet qu'il refait."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    attendus = _simules([cas for cas, _, _, _ in CAS_DE_LA_DEMANDE])
    for attendu, (_, moments, mois, motif) in zip(attendus, CAS_DE_LA_DEMANDE):
        ligne, = (r for r in attendu["resultat"]["reversion"]["regimes"]
                  if r["regime"] == "regime_general")
        assert (ligne["moments_examines"], ligne["ressources_examinees_au"],
                ligne["periode_de_reference"], ligne["motif"]) == (
                    moments, moments[-1], mois, motif), ligne


#: Des saisies où la ligne dit si son plafond est celui du ménage, à sa date
#: d'effet : la veuve de 2023 pacsée sans dire depuis quand, que le régime
#: général mesure à son ménage (D. 353-1-1) ; la même, pacsée en janvier 2024,
#: après sa date d'effet, que la révision qui suit mesure ; la veuve de
#: l'artisan, en concubinage, que la complémentaire des indépendants mesure
#: aussi à son ménage, sous le même plafond ; la veuve remariée de 1999, que la
#: version d'avant juillet 2004 ne mesure qu'à ses ressources personnelles.
#: Chacune avec ce que dit chaque ligne qui a un plafond.
CAS_DU_MENAGE = [
    ({"naissance": "1958", "liquidation": "62", "conjoint": "1960", "deces": "2023-05",
      "ressources_conjoint": "10000", "nouvelle_union": "pacs",
      "ressources_nouveau_conjoint": "20000"}, {"regime_general": True}),
    ({"naissance": "1958", "liquidation": "62", "conjoint": "1960", "deces": "2023-05",
      "ressources_conjoint": "10000", "nouvelle_union": "pacs",
      "nouvelle_union_depuis": "2024-01", "ressources_nouveau_conjoint": "20000"},
     {"regime_general": False}),
    ({"naissance": "1958", "liquidation": "62", "statut": "artisan", "debut": "22",
      "conjoint": "1960", "deces": "2026-05", "ressources_conjoint": "10000",
      "nouvelle_union": "concubinage", "ressources_nouveau_conjoint": "20000"},
     {"regime_general": True, "rci": True, "rco_artisans": True}),
    ({"naissance": "1935", "liquidation": "60", "conjoint": "1938", "deces": "1999-05",
      "ressources_conjoint": "5000", "activite_conjoint": "5000", "nouvelle_union": "mariage",
      "ressources_nouveau_conjoint": "50000"}, {"regime_general": False}),
]


def test_les_deux_moteurs_disent_si_le_plafond_est_celui_du_menage():
    """Le résultat entier, des six scénarios, est celui que le témoin des
    sorties fige ; chaque ligne qui a un plafond dit, comme le cas, s'il est
    celui du ménage, ce que la page ne recalcule pas."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    attendus = _simules([cas for cas, _ in CAS_DU_MENAGE])
    for attendu, (_, menages) in zip(attendus, CAS_DU_MENAGE):
        regimes = attendu["resultat"]["reversion"]["regimes"]
        assert {r["regime"]: r["plafond_du_menage"] for r in regimes
                if r["plafond"] > 0} == menages, regimes


# -- les majorations forfaitaires des pensions d'avant 1975 ----------------------------

def _pension(regime: str = "regime_general", maximum: bool = True):
    from retraite_notionnelle.types_du_pont.droit import PensionRegime
    return PensionRegime(regime=regime, montant=1000.0, type_calcul="annuites", detail="",
                         fiabilite=HAUTE, sur_la_duree_maximum=maximum)


@pytest.mark.parametrize("regime, depart, maximum, attendues", [
    # Avant 1972, sur cent vingt trimestres : les quatre.
    ("regime_general", "1970-02-01", True,
     (("1972-01-01", 0.05), ("1976-07-01", 0.05), ("1977-10-01", 0.05), ("1982-12-01", 0.06))),
    # Sur moins : celle de 1982, sans condition de durée.
    ("regime_general", "1970-02-01", False, (("1982-12-01", 0.06),)),
    # Les salariés agricoles : celles de 1972 et de 1982 (lois n° 71-1132,
    # article 10, et n° 82-599, article 1er).
    ("msa_salaries", "1970-02-01", True, (("1972-01-01", 0.05), ("1982-12-01", 0.06))),
    ("regime_general", "1972-02-01", True,
     (("1976-07-01", 0.05), ("1977-10-01", 0.05), ("1982-12-01", 0.04))),
    ("regime_general", "1973-02-01", True, (("1982-12-01", 0.055),)),
    ("regime_general", "1973-02-01", False, ()),
    ("regime_general", "1974-02-01", True, (("1982-12-01", 0.015),)),
    ("regime_general", "1975-02-01", True, ()),
    ("arrco", "1970-02-01", True, ()),
])
def test_les_majorations_forfaitaires_de_1972_a_1982(simulateur, regime, depart, maximum,
                                                     attendues):
    """Lois n° 71-1132, article 8, n° 75-1279, article 3, n° 77-657, article
    1er, et n° 82-599, articles 1er et 2 : chacune selon la date d'effet de la
    pension, son régime et sa durée (fiche ``majorations_forfaitaires_1972_1982``)."""
    assert revalorisation.majorations_forfaitaires(
        simulateur.scenario_actuel, _pension(regime, maximum), depart) == attendues


@pytest.mark.parametrize("depart, taux, attendu", [
    # « 40 % du SAM », porté par les trois majorations de 5 % à 46,30 %
    # (circulaire Cnav n° 64/77, B).
    ("1970-02-01", 0.40, 46.30),
    # « en 1972 à 42,66 % du SAM (50 x 128 / 150) », porté à 47,04 % (même lieu).
    ("1972-02-01", 0.50 * 128 / 150, 47.04),
    # « en 1973 à 47,82 % (45,33 % x 1,055) », « en 1974 à 48,72 % (48 % X
    # 1,015) » (circulaire Cnav n° 79/82, B).
    ("1973-02-01", 0.50 * 136 / 150, 47.82),
    ("1974-02-01", 0.50 * 144 / 150, 48.72),
])
def test_les_taux_que_les_circulaires_donnent_a_la_pension_majoree(simulateur, depart, taux,
                                                                   attendu):
    """Le taux de la pension au maximum de sa date, que les majorations
    portent avant celle de 1982 pour la pension d'avant 1973, ou que celle de
    1982 porte pour celles de 1973 et de 1974, au centième, tronqué."""
    majore = taux
    for jour, majoration in revalorisation.majorations_forfaitaires(
            simulateur.scenario_actuel, _pension(), depart):
        if jour < "1982-12-01" or depart >= "1973-01-01":
            majore *= 1 + majoration
    assert int(majore * 10000 + 1e-6) / 100 == attendu


def test_la_reversion_suit_les_majorations_de_la_pension_du_defunt(saisies):
    """La pension du salarié parti en 1971 sur cent quatre trimestres, entré
    dans la vie active en 1945, sans année aux assurances sociales, reçoit
    6 % au 1er décembre 1982 ; sa veuve, à qui la réversion est attribuée au
    1er janvier 1973, les reçoit avec elle, avant les 4 % de la réversion
    même : 10,24 % du montant calculé, puis 3,846 % en 1995 (circulaire Cnav
    n° 79/82, C ; exposé « Montant - retraite de réversion »)."""
    comparaison = saisies.simuler({
        "naissance": "1906", "debut": "39", "liquidation": "65", "conjoint": "1916",
        "deces": "1971-03"})
    general = next(l for l in comparaison.reversion.regimes if l.regime == "regime_general")
    assert (general.date_effet, general.motif) == ("1973-01-01", "servie")
    calcule = 0.5 * general.base
    assert general.montant == pytest.approx(calcule)
    assert general.majorations_forfaitaires == (
        ("1982-12-01", pytest.approx(calcule * (1.06 * 1.04 - 1))),
        ("1995-01-01", pytest.approx(calcule * 1.06 * 1.04 * 0.03846)))


def test_les_deux_moteurs_relevent_le_maximum_de_la_reversion():
    """Le cadre parti en 1990 et mort la même année laisse une réversion ramenée
    à 52 % du maximum des pensions, que la majoration de 1995 porte à 54 %
    (circulaire Cnav n° 3/95, § 23 et § 241) : 3,846 % de ce maximum, au témoin
    des sorties."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    cas = {"naissance": "1925", "liquidation": "65", "conjoint": "1930", "salaire": "5",
           "statut": "salarie_prive_cadre", "deces": "1990-09"}
    attendus = _simules([cas])
    ligne, = (r for r in attendus[0]["resultat"]["reversion"]["regimes"]
              if r["regime"] == "regime_general")
    assert ligne["motif"] == "maximum" and ligne["montant"] == pytest.approx(ligne["maximum"])
    majoration, = ligne["majorations_forfaitaires"]
    assert (majoration["date"], majoration["montant"]) == (
        "1995-01-01", pytest.approx(ligne["maximum"] * 0.03846))


# -- ce qui n'est pas porté ----------------------------------------------------------

def test_un_regime_sans_fiche_le_dit_et_un_regime_vide_ne_reverse_rien(simulateur):
    carriere = _carriere(simulateur, 1957, 62.0, "1965", "2022-03-10")
    lignes = _lignes(simulateur, carriere, [("cps_polynesie", 500.0), ("ircantec", 0.0)], 2022)
    assert lignes == [("cps_polynesie", 0.0, 0.0, "non_portee", None, None)]


def test_avant_2013_la_reversion_de_la_rci_n_est_pas_portee(simulateur):
    """Les règlements des régimes complémentaires des artisans et des
    commerçants d'avant 2013 ne sont pas lus : leur ligne le dit."""
    carriere = _carriere(simulateur, 1945, 62.0, "1950", "2010-05-10")
    assert _lignes(simulateur, carriere, [("rco_artisans", 3000.0)], 2010) == [
        ("rco_artisans", 0.0, 0.0, "non_portee", None, None)]


def test_sans_conjoint_pas_de_reversion(simulateur):
    carriere = Carriere.depuis_profil(1957, "H", "salarie_prive_non_cadre", 21.0, 62.0,
                                      simulateur.macro)
    assert facade.fait(carriere, "conjoint") is None and facade.fait(carriere, "deces") is None
    assert reversion(simulateur.scenario_actuel, [("regime_general", 1.0, HAUTE)],
                     carriere, 2022) is None


# -- la saisie et la simulation ------------------------------------------------------

@pytest.mark.parametrize("requete, message", [
    ({"deces": "2030"}, "« deces » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "deces": "1959"}, "Le décès précède la naissance de l'assuré"),
    ({"conjoint": "1962", "deces": "1985"}, "il précède le mariage, que le modèle présume"),
    ({"conjoint": "1962", "mariage": "1979", "deces": "1980"},
     "il précède le début de la carrière"),
    ({"conjoint": "1962", "mariage": "1961"}, "précède la naissance"),
    ({"conjoint": "1962", "conjoint_sexe": "X"}, "Sexe du conjoint"),
    ({"conjoint": "1962-13"}, "La naissance du conjoint « 1962-13 »"),
    ({"conjoint_invalidite": "2024-02"}, "« conjoint_invalidite » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "conjoint_invalidite": "1961"},
     "L'invalidité du conjoint précède sa naissance"),
    ({"conjoint": "1962", "conjoint_invalidite": "2024-13"},
     "L'invalidité du conjoint « 2024-13 »"),
    ({"activite_conjoint": "5000"}, "« activite_conjoint » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "activite_conjoint": "5000"}, "une part de ses ressources"),
    ({"conjoint": "1962", "ressources_conjoint": "4000", "activite_conjoint": "5000"},
     "une part de ses ressources"),
    ({"conjoint": "1962", "ressources_conjoint": "4000", "activite_conjoint": "-1"},
     "Revenus d'activité du conjoint : un montant annuel positif"),
    ({"nouvelle_union": "pacs"}, "« nouvelle_union » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "nouvelle_union": "veuvage"}, "mariage, pacs ou concubinage"),
    ({"conjoint": "1962", "ressources_nouveau_conjoint": "5000"},
     "« ressources_nouveau_conjoint » ne sert qu'au ménage du conjoint"),
    ({"conjoint": "1962", "nouvelle_union": "pacs", "ressources_nouveau_conjoint": "-1"},
     "Ressources du nouveau conjoint : un montant annuel positif"),
    ({"conjoint": "1962", "nouvelle_union_depuis": "2031"},
     "« nouvelle_union_depuis » ne sert qu'au ménage du conjoint"),
    ({"conjoint": "1962", "mariage": "1990", "deces": "2030", "nouvelle_union": "mariage",
      "nouvelle_union_depuis": "2029"}, "La nouvelle union du conjoint précède votre décès"),
    ({"nouvelle_union_fin": "2031"}, "« nouvelle_union_fin » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "nouvelle_union_fin": "2031"},
     "« nouvelle_union_fin » ne sert qu'au ménage du conjoint"),
    ({"conjoint": "1962", "nouvelle_union": "pacs", "nouvelle_union_fin": "2031-13"},
     "La fin de la nouvelle union du conjoint « 2031-13 »"),
    ({"conjoint": "1962", "mariage": "1990", "deces": "2030", "nouvelle_union": "pacs",
      "nouvelle_union_depuis": "2031-06", "nouvelle_union_fin": "2031-02"},
     "La fin de la nouvelle union du conjoint précède son début"),
    ({"conjoint": "1962", "mariage": "1990", "deces": "2030", "nouvelle_union": "pacs",
      "nouvelle_union_fin": "2029"},
     "La fin de la nouvelle union du conjoint précède votre décès"),
    ({"activite_conjoint_fin": "2031"}, "« activite_conjoint_fin » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "ressources_conjoint": "9000", "activite_conjoint_fin": "2031"},
     "« activite_conjoint_fin » ne sert qu'aux revenus d'activité du conjoint"),
    ({"conjoint": "1962", "ressources_conjoint": "9000", "activite_conjoint": "9000",
      "activite_conjoint_fin": "2031-13"}, "La fin de l'activité du conjoint « 2031-13 »"),
    ({"conjoint": "1962", "mariage": "1990", "deces": "2030", "ressources_conjoint": "9000",
      "activite_conjoint": "9000", "activite_conjoint_fin": "2029"},
     "La fin de l'activité du conjoint précède votre décès"),
    ({"activite_conjoint_variations": "2031:5000"},
     "« activite_conjoint_variations » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "activite_conjoint_variations": "2031"},
     "Variation des revenus d'activité du conjoint mal formée : « 2031 »"),
    ({"conjoint": "1962", "activite_conjoint_variations": "2031-13:5000"},
     "La variation des revenus d'activité du conjoint « 2031-13 »"),
    ({"conjoint": "1962", "activite_conjoint_variations": "2031-04:-1"},
     "Variation des revenus d'activité du conjoint « 2031-04:-1 » : un montant annuel "
     "positif ou nul"),
    ({"conjoint": "1962", "mariage": "1990", "deces": "2030",
      "activite_conjoint_variations": "2029:5000"},
     "La variation des revenus d'activité du conjoint du 2029 précède votre décès"),
    ({"conjoint": "1962", "mariage": "1990", "deces": "2030", "ressources_conjoint": "9000",
      "activite_conjoint": "9000", "activite_conjoint_fin": "2033-02",
      "activite_conjoint_variations": "2033-02:5000"},
     "Deux changements des revenus d'activité du conjoint tombent le même jour"),
    ({"conjoint": "1962", "activite_conjoint_variations": ",".join(
        f"{2031 + i}:5000" for i in range(61))},
     "Variations des revenus d'activité du conjoint : 61"),
    ({"ressources_nouveau_conjoint_variations": "2031:5000"},
     "« ressources_nouveau_conjoint_variations » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "ressources_nouveau_conjoint_variations": "2031:5000"},
     "« ressources_nouveau_conjoint_variations » ne sert qu'au ménage du conjoint"),
    ({"conjoint": "1962", "mariage": "1990", "deces": "2030", "nouvelle_union": "pacs",
      "nouvelle_union_depuis": "2031-06", "ressources_nouveau_conjoint_variations": "2031-02:1"},
     "La variation des ressources du nouveau conjoint du 2031-02 précède le début de "
     "leur union"),
    ({"conjoint": "1962", "mariage": "1990", "deces": "2030", "nouvelle_union": "pacs",
      "nouvelle_union_fin": "2034-11", "ressources_nouveau_conjoint_variations": "2035:1"},
     "La variation des ressources du nouveau conjoint du 2035 ne précède pas la fin de "
     "leur union"),
    ({"conjoint": "1962", "nouvelle_union": "pacs",
      "ressources_nouveau_conjoint_variations": "2033:1,2033-01:2"},
     "Deux changements des ressources du nouveau conjoint tombent le même jour"),
    ({"ex1": "1958", "ex1_mariage": "1980", "ex1_divorce": "1985"},
     "« ex1 » ne sert qu'à la réversion"),
    ({"conjoint": "1962", "mariage": "1990", "ex1": "1958"},
     "Précédent conjoint n° 1 : indiquer sa naissance, la date du mariage"),
    ({"conjoint": "1962", "ex1": "1958", "ex1_mariage": "1980", "ex1_divorce": "1985"},
     "dites aussi la date du mariage avec votre conjoint"),
    ({"conjoint": "1962", "mariage": "1990", "ex1": "1958", "ex1_mariage": "1980",
      "ex1_divorce": "1979"}, "le divorce suit le mariage"),
    ({"conjoint": "1962", "mariage": "1990", "ex1": "1958", "ex1_mariage": "1980",
      "ex1_divorce": "1985", "ex1_remariage": "1984"}, "son remariage suit le divorce"),
    ({"conjoint": "1962", "mariage": "1984", "ex1": "1958", "ex1_mariage": "1980",
      "ex1_divorce": "1985"}, "précède le divorce d'un précédent mariage"),
    ({"conjoint": "1962", "mariage": "1990", "ex1": "1958", "ex1_mariage": "1980",
      "ex1_divorce": "1985", "ex1_profit": "peut-etre"},
     "Précédent conjoint n° 1 : le divorce a été prononcé à son profit exclusif"),
    ({"conjoint": "1962", "mariage": "1990", "ex1": "1958", "ex1_mariage": "1980",
      "ex1_divorce": "1985", "ex2": "1959", "ex2_mariage": "1984", "ex2_divorce": "1988"},
     "Précédent conjoint n° 2 : le mariage suit les deux naissances"),
])
def test_la_saisie_refuse_ce_qui_ne_tient_pas(requete, message):
    with pytest.raises(ErreurSite, match=refus_de_la_saisie(message)):
        saisie_du_portage({"naissance": "1960", "liquidation": "2024-01", **requete})


def test_l_adresse_garde_le_conjoint_et_le_deces():
    from urllib.parse import parse_qsl

    saisie = saisie_du_portage({
        "naissance": "1960", "liquidation": "2024-01", "conjoint": "1962-03",
        "mariage": "1985-06", "ressources_conjoint": "12000",
        "activite_conjoint": "9000", "nouvelle_union": "concubinage",
        "ressources_nouveau_conjoint": "14000",
        "conjoint_invalidite": "2028-04", "deces": "2031-10"})
    relue = saisie_du_portage(dict(parse_qsl(saisie.requete())))
    assert (relue.conjoint, relue.mariage, relue.ressources_conjoint,
            relue.activite_conjoint, relue.nouvelle_union,
            relue.ressources_nouveau_conjoint, relue.conjoint_invalidite, relue.deces) == (
        "1962-03", "1985-06", 12000.0, 9000.0, "concubinage", 14000.0, "2028-04",
        "2031-10")
    assert "conjoint" not in saisie_du_portage({"naissance": "1960"}).requete()


def test_l_adresse_garde_la_fin_du_menage_et_celle_de_l_activite():
    """Le mois où le ménage du conjoint se défait, et celui où son activité
    cesse, que la réversion lit pour se réviser, reviennent de l'adresse."""
    from urllib.parse import parse_qsl

    saisie = saisie_du_portage({
        "naissance": "1960", "liquidation": "2024-01", "conjoint": "1962-03",
        "mariage": "1985-06", "ressources_conjoint": "12000",
        "activite_conjoint": "9000", "activite_conjoint_fin": "2033-02",
        "nouvelle_union": "pacs", "nouvelle_union_depuis": "2032-06",
        "nouvelle_union_fin": "2034-11", "deces": "2031-10"})
    relue = saisie_du_portage(dict(parse_qsl(saisie.requete())))
    assert (relue.activite_conjoint_fin, relue.nouvelle_union_depuis,
            relue.nouvelle_union_fin) == ("2033-02", "2032-06", "2034-11")
    assert relue.conjointDeclare()["fin_d_activite"] == "2033-02"
    assert relue.conjointDeclare()["nouvelle_union_fin"] == "2034-11"


def test_l_adresse_garde_les_ressources_qui_varient():
    """Les variations des revenus d'activité du conjoint et des ressources de
    son nouveau conjoint, « date:montant » chacune, reviennent de l'adresse, et
    passent à la chronologie en couples, dans l'ordre de leurs dates."""
    from urllib.parse import parse_qsl

    saisie = saisie_du_portage({
        "naissance": "1960", "liquidation": "2024-01", "conjoint": "1962-03",
        "mariage": "1985-06", "ressources_conjoint": "12000",
        "activite_conjoint": "9000", "activite_conjoint_fin": "2033-02",
        "activite_conjoint_variations": " 2035-01:12000.5, 2032-06:9500 ",
        "nouvelle_union": "pacs", "nouvelle_union_depuis": "2032-06",
        "ressources_nouveau_conjoint": "14000",
        "ressources_nouveau_conjoint_variations": "2034:11000", "deces": "2031-10"})
    relue = saisie_du_portage(dict(parse_qsl(saisie.requete())))
    assert (relue.activite_conjoint_variations,
            relue.ressources_nouveau_conjoint_variations) == (
        "2035-01:12000.5, 2032-06:9500", "2034:11000")
    declare = relue.conjointDeclare()
    assert (declare["variations_d_activite"], declare["variations_du_nouveau_conjoint"]) == (
        [["2032-06", 9500], ["2035-01", 12000.5]], [["2034", 11000]])
    assert "variations" not in saisie_du_portage({
        "naissance": "1960", "conjoint": "1962"}).requete()


@pytest.fixture(scope="module")
def saisies() -> Saisies:
    """Les saisies du site, simulées par le simulateur de la façade, que le
    portage sert (action 161, étape 8h)."""
    return Saisies(facade.Simulateur)


def test_le_journal_inscrit_le_deces_puis_la_reversion(saisies):
    """Le décès est un événement de l'échéancier, et la réversion la
    liquidation qu'il ouvre au survivant (§ 7.3, § 7.4) ; sans décès déclaré,
    la sortie n'a pas de clé « reversion »."""
    comparaison = saisies.simuler({
        "naissance": "1958", "liquidation": "62", "conjoint": "1960",
        "deces": "2023-05"})
    entrees = {(e.id, e.sorte) for e in comparaison.journal}
    assert {("deces_assure", "evenement"), ("reversion_conjoint", "evenement"),
            ("liquidation_reversion_conjoint", "reversion")} <= entrees
    sortie = comparaison.dictionnaire()["reversion"]
    assert sortie["deces"] == "2023-05-01" and sortie["total"] > 0
    assert "reversion" not in saisies.simuler({
        "naissance": "1958", "liquidation": "62"}).dictionnaire()


# -- l'assuré mort avant son départ (R. 353-6) ----------------------------------------

#: Un salarié né en 1970, qui partirait à soixante-quatre ans, mort à cinquante-
#: quatre ans ; son épouse, née en 1972, attend ses cinquante-cinq ans.
MORT_AVANT = {"naissance": "1970", "liquidation": "64", "conjoint": "1972",
              "deces": "2024-05"}


def _fictive(requete: dict) -> dict:
    """La liquidation de la pension que le défunt eût obtenue, telle que le
    portage l'inscrit au journal (``comparer-liquidation.mjs``, au témoin des
    sorties) : sa demande et ses composantes (``donnee``), son ouverture et
    ses pensions, et la sorte des entrées du décès."""
    from outils_sorties import sortie_figee

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    sortie, = sortie_figee("comparer-liquidation.mjs", [requete])
    donnee = next(e["contenu"]["donnee"] for e in sortie["journal"]
                  if e["id"] == "liquidation_deces_assure")
    liquidee, = (l for l in sortie["liquidations"]
                 if l["ouverture"]["date_effet"] == donnee["demande"]["date_effet"])
    return {"donnee": donnee, **liquidee,
            "sortes_du_deces": {e["contenu"]["sorte"] for e in sortie["journal"]
                                if e["inscrite"]["evenement"] == "deces_assure"}}


def test_mort_avant_son_depart_la_reversion_lit_la_pension_qu_il_eut_obtenue(saisies):
    """Mort à cinquante-quatre ans, dix ans avant son départ, l'assuré n'a pas
    de pension : la réversion se calcule sur celle qu'il « eût obtenue »
    (L. 353-1), liquidée à son décès, sur sa carrière de ce jour-là, « au titre
    de l'inaptitude au travail » (R. 353-6), au taux de 50 % « quel que soit
    l'âge de l'assuré au moment du décès » (exposé de la Cnav, « Retraite de
    l'assuré décédé »), quoique le droit ne s'ouvre pas à cet âge. Cette
    liquidation est fictive : elle s'inscrit au journal sous le décès, sans
    composantes."""
    comparaison = saisies.simuler(MORT_AVANT)
    sortie = comparaison.dictionnaire()["reversion"]
    assert (sortie["avant_le_depart"], sortie["deces"], sortie["annee"]) == (
        True, "2024-05-01", 2024)
    fictive = _fictive(MORT_AVANT)
    assert {cle: valeur for cle, valeur in fictive["donnee"]["demande"].items()
            if cle != "schema_version"} == {
        "personne": "assure", "date_effet": "2024-04-01",
        "evenement": {"sorte": "deces", "date": "2024-05-01"},
        "motif": "reversion", "nature": "fictive"}
    assert fictive["ouverture"]["motif"] == "non_ouverte"
    assert fictive["pensions"]["taux"] == 0.5
    general = next(l for l in sortie["regimes"] if l["regime"] == "regime_general")
    pension = next(p for p in fictive["pensions"]["regimes"] if p["regime"] == "regime_general")
    assert general["base"] == pytest.approx(pension["montant"])
    assert general["montant"] == pytest.approx(0.54 * pension["montant"])
    # Le conjoint, né en janvier 1972, a cinquante-cinq ans en janvier 2027.
    assert general["date_effet"] == "2027-02-01"
    assert fictive["sortes_du_deces"] == {"evenement", "liquidation"}


@pytest.mark.parametrize("emploi, regime", [
    ("fonctionnaire_etat", "pension_militaire"),
    ("fonctionnaire_territorial_hospitalier", "pension_militaire"),
    ("salarie_prive_non_cadre", "fonction_publique_etat"),
])
def test_la_pension_que_le_defunt_touchait_se_reverse_telle_qu_il_l_a_obtenue(
        simulateur, emploi, regime):
    """« 50 % de la pension obtenue par le fonctionnaire ou qu'il aurait pu obtenir au jour de
    son décès » (L. 38 du code des pensions). Pensionné de l'armée à trente-huit ans, en février
    2000, puis au travail dans un autre emploi jusqu'à sa mort, le 2 juin 2015, il touchait la
    pension de 2000 : sa veuve en a la moitié, comme s'il avait cessé son emploi la veille, et
    non la moitié d'une pension refaite aux règles de 2015, plus basse d'un huitième. Celle de
    l'emploi qu'il exerçait, il ne l'avait pas obtenue : elle se liquide à son décès."""
    def reversions(depart):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1962, sexe="H", jour_naissance=15, age_liquidation=depart,
            metiers=[Metier("militaire", 18.0), Metier(emploi, 38.0)], macro=simulateur.macro,
            conjoint={"naissance": "1964-01-15", "sexe": "F", "mariage": "1990-06"},
            deces="2015-06-02")
        return {ligne.regime: ligne for ligne in simulateur.echeancier(carriere).reversion.regimes}

    en_activite, la_veille = reversions(64.0), reversions(53.0 + 4 / 12)
    assert en_activite[regime].base == pytest.approx(la_veille[regime].base)
    assert en_activite[regime].montant == pytest.approx(la_veille[regime].base / 2)
    assert len(en_activite) == len(la_veille) > 1


@pytest.mark.parametrize("deces, touchee", [
    ("2015-04-30", False), ("2015-05-15", True), ("2015-06-15", True), ("2015-07-01", True)])
def test_la_pension_ouverte_le_trimestre_du_deces_etait_obtenue(simulateur, deces, touchee):
    """L'officier né en mai 1963, qui a quitté l'armée en 2005 après vingt ans, a sa pension à
    cinquante-deux ans, le 1er mai 2015. Mort le 15 mai ou le 15 juin, il l'avait « obtenue » :
    sa veuve a la moitié de celle-là. Mort la veille, elle a la moitié de celle qu'il aurait pu
    obtenir (L. 38 du code des pensions)."""
    def base(depart, deces):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1963, mois_naissance=5, jour_naissance=1, sexe="H",
            age_liquidation=depart, metiers=[Metier("militaire_officier", 22.0),
                                             Metier("salarie_prive_non_cadre", 42.0)],
            macro=simulateur.macro,
            conjoint={"naissance": "1964-01-15", "sexe": "F", "mariage": "1990-06"}, deces=deces)
        return next(ligne.base for ligne in simulateur.echeancier(carriere).reversion.regimes
                    if ligne.regime == "fonction_publique_etat")

    obtenue = base(52.0, "2015-07-01")
    assert (base(64.0, deces) == pytest.approx(obtenue)) is touchee


def test_le_capital_du_regime_additionnel_verse_avant_la_mort_ne_laisse_rien_a_reverser(saisies):
    """« Aucune réversion n'est due lorsque la prestation additionnelle de droit direct a été servie
    sous forme de capital » (arrêté du 26 novembre 2004). Le fonctionnaire que sa limite d'âge,
    prolongée de dix trimestres, a mis à la retraite en août 2015 a reçu en capital ses points,
    moins de 5 125 ; mort en juin 2017 dans l'emploi privé qu'il avait pris, il ne laisse à sa
    veuve que la réversion de ses pensions de l'État et du régime général."""
    sortie = saisies.simuler({
        "naissance": "1948-01-15", "statut": "fonctionnaire_etat", "debut": "30",
        "primes": "0.02", "metier2_statut": "salarie_prive_non_cadre", "metier2_debut": "68",
        "liquidation": "70", "conjoint": "1950", "deces": "2017-06"}).dictionnaire()
    servies = {p["regime"]: p for p in sortie["scenarios"]["actuel"]["par_regime"]}
    assert servies["rafp"]["date_effet"] == "2015-08-01"
    assert "versé en capital" in servies["rafp"]["detail"]
    reversees = {ligne["regime"] for ligne in sortie["reversion"]["regimes"]}
    assert "fonction_publique_etat" in reversees
    assert "rafp" not in reversees


@pytest.mark.parametrize("deces, effet, trimestres", [
    ("2024-03", "2024-01-01", 132), ("2024-04", "2024-04-01", 133)])
def test_la_duree_s_arrete_au_trimestre_qui_precede_le_deces(saisies, deces, effet,
                                                             trimestres):
    """« La durée d'assurance est arrêtée au dernier jour du trimestre civil qui
    précède le décès » (exposé de la Cnav) : mort en mars, l'assuré ne compte
    aucun trimestre de l'année ; en avril, le premier."""
    fictive = _fictive({**MORT_AVANT, "deces": deces})
    assert fictive["donnee"]["demande"]["date_effet"] == effet
    assert fictive["ouverture"]["trimestres_cotises"] == trimestres


def test_sans_decote_ni_coefficient_d_anticipation(saisies, simulateur):
    """La même carrière, liquidée au même jour d'un assuré vivant, serait
    décotée au régime général et abattue à l'Agirc-Arrco : la pension que le
    défunt eût obtenue ne l'est pas — taux plein de l'inaptitude (R. 353-6),
    points acquis sans coefficient."""
    from dataclasses import replace

    from retraite_notionnelle.chronologie import DateMois

    fictive = _fictive(MORT_AVANT)
    demande = liquidation.Demande(
        personne="assure", date_effet="2024-04-01", evenement="deces",
        date_evenement="2024-05-01", motif="reversion", nature="fictive")
    au_deces = facade.arretee_au_deces(saisies.carriere(MORT_AVANT), DateMois(2024, 4))
    contexte = liquidation.Contexte(simulateur.scenario_actuel)
    eue = liquidation.liquider(demande, liquidation.Etat(au_deces), contexte)
    vivant = liquidation.liquider(
        demande, liquidation.Etat(replace(au_deces, au_deces=False)), contexte)
    assert {p.regime: p.montant for p in eue.regimes} == pytest.approx(
        {p["regime"]: p["montant"] for p in fictive["pensions"]["regimes"]})
    assert vivant.pensions.taux < eue.pensions.taux == 0.5
    sans = {p.regime: p.montant for p in vivant.regimes}
    for pension in eue.regimes:
        if pension.montant > 0:
            assert pension.montant > sans[pension.regime], pension.regime


def test_le_fonctionnaire_mort_en_activite_sans_coefficient_de_minoration(saisies):
    """« Le coefficient de minoration n'est pas applicable aux pensions de
    réversion lorsque la liquidation de la pension dont le fonctionnaire aurait
    pu bénéficier intervient après son décès » (L. 14, I, du code des
    pensions) : la pension civile se liquide au taux de 75 %, sur les services
    accomplis, et sa veuve en reçoit la moitié dès le mois qui suit."""
    requete = {**MORT_AVANT, "statut": "fonctionnaire_etat"}
    assert _fictive(requete)["pensions"]["taux"] == 0.75
    ligne, = saisies.simuler(requete).dictionnaire()["reversion"]["regimes"]
    assert (ligne["regime"], ligne["taux"], ligne["motif"], ligne["date_effet"]) == (
        "fonction_publique_etat", 0.5, "servie", "2024-06-01")


@pytest.mark.parametrize("statut, regime", [
    ("fonctionnaire_etat", "fonction_publique_etat"), ("ouvrier_etat", "fspoeie"),
    ("fonctionnaire_territorial_hospitalier", "cnracl")])
@pytest.mark.parametrize("ensuite, attendu", [(None, True), ("salarie_prive_non_cadre", False)],
                         ids=["mort_en_service", "mort_salarie"])
def test_mort_en_service_le_droit_a_pension_n_a_pas_de_duree(
        simulateur, statut, regime, ensuite, attendu):
    """Le conjoint a droit à la moitié de la pension que le fonctionnaire « pouvait obtenir [...]
    dans le cas prévu à l'article L. 4 (2°) », celui de l'invalide, « sans condition de durée de
    services » (L. 39, b, et L. 4 du code des pensions ; articles 41 et 7 du décret n° 2003-1306).
    Entré à trente ans, mort en service en janvier 2005, à quarante, il n'avait pas les quinze ans
    que la loi demandait alors ; parti l'année d'avant dans le privé, il reste sans pension."""
    vivante = Carriere.depuis_parcours(
        annee_naissance=1965, sexe="H", mois_naissance=1, age_liquidation=62.0,
        metiers=[Metier(statut, 30.0)] + ([Metier(ensuite, 39.0)] if ensuite else []),
        macro=simulateur.macro)
    morte = facade.arretee_au_deces(vivante, DateMois(2005, 1))
    pensions = simulateur.scenario_actuel.calculer(morte).pensions_par_regime
    assert (regime in {pension.regime for pension in pensions}) is attendu


def _mort_militaire(simulateur, statut, naissance, deces):
    """Les pensions du militaire engagé à vingt-deux ans et mort en activité ce mois-là."""
    vivant = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, age_liquidation=62.0,
        metiers=[Metier(statut, 22.0)], macro=simulateur.macro)
    mort = facade.arretee_au_deces(vivant, DateMois(*deces))
    return {pension.regime: pension
            for pension in simulateur.scenario_actuel.calculer(mort).pensions_par_regime}


@pytest.mark.parametrize("statut, naissance, deces", [
    ("militaire", 1930, (1962, 4)), ("militaire", 1958, (1990, 4)),
    ("militaire_officier", 1958, (1990, 4)), ("militaire", 1980, (2012, 4)),
    ("militaire_officier", 1984, (2020, 4))])
def test_le_militaire_mort_en_activite_n_a_pas_de_duree_a_remplir(
        simulateur, statut, naissance, deces):
    """« La veuve et les orphelins des militaires et marins décédés par suite d'une invalidité non
    contractée en service avant d'avoir accompli quinze ans de services, ont droit à 50 p. 100
    d'une pension proportionnelle » (loi n° 48-1450, article 39, II) ; depuis décembre 1964, à la
    pension « de l'article L. 6 (2°, 3° et 4°) », celle de l'infirme (L. 47, b), ou à « 1 % des
    émoluments de base par annuité liquidable » (L. 49), qui en est la moitié. Mort à dix ou
    quatorze ans de services, il n'est donc pas rétabli au régime général."""
    pensions = _mort_militaire(simulateur, statut, naissance, deces)
    assert {regime for regime, p in pensions.items() if p.montant} == {"fonction_publique_etat"}


@pytest.mark.parametrize("statut, naissance, deces, part", [
    ("militaire", 1980, (2012, 4), 0.5), ("militaire_officier", 1958, (1990, 4), 0.5),
    ("militaire", 1957, (1995, 7), 0.5), ("militaire", 1958, (1990, 1), 0.02 * (10 + 2)),
    ("militaire", 1950, (1995, 1), 0.02 * (23 + 4.5))],
    ids=["soldat_depuis_2005", "officier", "seize_ans", "soldat_avant_2005", "vingt_trois_ans"])
def test_la_reversion_du_militaire_mort_en_activite_a_son_plancher(
        simulateur, statut, naissance, deces, part):
    """La pension des ayants cause « des militaires visés à l'article L. 6 ne peut être inférieure
    à la moitié de la pension garantie prévue à l'article L. 35, lorsque le militaire est décédé en
    activité » (L. 48), et celle-ci est de « 50 % des émoluments de base ». L. 6 vise l'officier
    et le sous-officier de carrière, le militaire de quinze ans de services, et tous depuis
    juillet 2005 ; avant, la veuve du soldat sous contrat mort à dix ans de services a 1 % de la
    solde par annuité (L. 49), la moitié des 2 % de ces dix ans et de leur cinquième (L. 12, i)."""
    pension = _mort_militaire(simulateur, statut, naissance, deces)["fonction_publique_etat"]
    solde = float(re.search(r"SR ([\d,.]+) €", pension.detail)[1].replace(",", ""))
    assert pension.montant == pytest.approx(part * solde, rel=1e-5)


def _bases_eues(saisies, **requete) -> dict:
    """La pension que le défunt « aurait pu obtenir » à chaque régime qui sert la réversion."""
    sortie = saisies.simuler({"liquidation": "62", "sexe": "H", **requete}).dictionnaire()
    return {ligne["regime"]: ligne["base"] for ligne in sortie["reversion"]["regimes"]}


@pytest.mark.parametrize("statut, regime", [
    ("militaire", "fonction_publique_etat"), ("fonctionnaire_etat", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl")])
def test_mort_l_annee_de_son_entree_son_traitement_est_celui_de_cette_annee(
        simulateur, statut, regime):
    """La pension se calcule sur les « derniers émoluments » (L. 15 du code des pensions) : entré
    le 1er janvier 2012 et mort en octobre, l'agent n'en a pas d'autres que ceux de 2012."""
    vivant = Carriere.depuis_parcours(
        annee_naissance=1990, sexe="H", mois_naissance=1, age_liquidation=62.0,
        metiers=[Metier(statut, 22.0)], macro=simulateur.macro)
    mort = facade.arretee_au_deces(vivant, DateMois(2012, 10))
    [entree] = [ligne for ligne in vivant.lignes if ligne.annee == 2012]
    [pension] = [p for p in simulateur.scenario_actuel.calculer(mort).pensions_par_regime
                 if p.regime == regime]
    solde = float(re.search(r"SR ([\d,.]+) €", pension.detail)[1].replace(",", ""))
    assert solde == pytest.approx(entree.revenu * (1 - entree.part_primes), abs=0.01)
    assert pension.montant > 0


@pytest.mark.parametrize("engagement, deces", [
    ("2012-04", "2012-06"), ("2012-05", "2012-06"), ("2012-07", "2012-09")])
def test_le_militaire_mort_dans_le_trimestre_de_son_engagement_a_le_plancher(
        saisies, engagement, deces):
    """La pension garantie au militaire mort en activité est la moitié de sa solde, quoi qu'il ait
    servi (L. 48 et L. 35 du code des pensions) : engagé en avril 2012 et mort en juin, il laisse
    ce que laisse l'engagé de janvier mort en octobre."""
    soldat = {"naissance": "1990-01", "statut": "militaire", "conjoint": "1990",
              "mariage": "2011-01"}
    assert _bases_eues(saisies, **soldat, debut=engagement, deces=deces) == pytest.approx(
        _bases_eues(saisies, **soldat, debut="2012-01", deces="2012-10"))


def test_les_quinze_ans_du_plancher_se_comptent_au_jour_de_la_mort(saisies):
    """L. 48 garantit la pension aux ayants cause des militaires « visés à l'article L. 6 », dont
    ceux « qui ont accompli quinze ans de services ». Engagé en février 1980, il les a depuis un
    mois quand il meurt en mars 1995 : sa pension est celle d'une mort en avril, non les deux
    tiers que lui laisseraient les services du 1er janvier."""
    soldat = {"naissance": "1958-01", "statut": "militaire", "debut": "1980-02",
              "conjoint": "1960", "mariage": "1985-01"}
    mars, avril = (_bases_eues(saisies, **soldat, deces=mois)["fonction_publique_etat"]
                   for mois in ("1995-03", "1995-04"))
    assert mars == pytest.approx(avril)


@pytest.mark.parametrize("statut, regime", [
    ("fonctionnaire_etat", "fonction_publique_etat"), ("policier", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl")])
@pytest.mark.parametrize("conjoint", ["1935", "1945"], ids=["a_l_age", "avant_l_age"])
def test_les_services_du_mort_en_service_ne_passent_pas_au_regime_general(
        saisies, statut, regime, conjoint):
    """Seul est rétabli au régime général l'agent qui quitte le service « sans pouvoir obtenir
    une pension » (L. 65 du code des pensions) : mort en service, il en avait une. Salarié
    quinze ans, puis agent public dix ans, mort en mai 1995 : le régime général ne doit que les
    quinze ans du privé, comme à qui n'aurait plus travaillé ensuite, y compris quand sa
    réversion se liquide aux règles de sa propre date d'effet (R. 353-3)."""
    mort = {"naissance": "1950-01", "debut": "20", "conjoint": conjoint, "deces": "1995-05",
            "metier2_debut": "1985-01"}
    eues = _bases_eues(saisies, **mort, metier2_statut=statut)
    assert eues[regime] > 0
    assert eues["regime_general"] == pytest.approx(
        _bases_eues(saisies, **mort, metier2_statut="sans_activite")["regime_general"])


@pytest.mark.parametrize("deces, en_service", [
    ("2005-06", True), ("2005-08", False), ("2005-11", False)])
def test_qui_a_quitte_le_service_avant_sa_mort_n_y_est_pas_mort(saisies, deces, en_service):
    """Entré à l'État à trente ans, passé au privé le 1er juillet 2005, à quarante : il est parti
    sans les quinze ans qu'il fallait alors (L. 4, 1°, du code des pensions). Sa mort, le mois
    suivant, n'y change rien, quand même la carrière que lit la réversion s'arrête au premier
    jour du trimestre civil, celui de son changement d'emploi."""
    eues = _bases_eues(saisies, naissance="1965-07", debut="30", statut="fonctionnaire_etat",
                       metier2_debut="2005-07", metier2_statut="salarie_prive_non_cadre",
                       conjoint="1945", deces=deces)
    assert ("fonction_publique_etat" in eues) is en_service


def test_le_fonctionnaire_passe_par_l_armee_puis_au_prive_n_est_pas_mort_en_service(saisies):
    """Huit ans à l'État, trois sous l'uniforme, sept dans le privé où il meurt : sans les quinze
    ans de services qu'il fallait en 1998 (L. 4 et L. 6 du code des pensions), il est rétabli au
    régime général et à l'Ircantec (L. 65)."""
    eues = _bases_eues(
        saisies, naissance="1960-01", debut="20", statut="fonctionnaire_etat",
        metier2_debut="1988-01", metier2_statut="militaire", metier3_debut="1991-01",
        metier3_statut="salarie_prive_non_cadre", conjoint="1935", deces="1998-05")
    assert set(eues) == {"arrco", "ircantec", "regime_general"}


@pytest.mark.parametrize("ensuite", ["fonctionnaire_etat", "policier",
                                     "fonctionnaire_territorial_hospitalier"])
def test_l_officier_devenu_civil_garde_le_cinquieme_dans_la_pension_de_l_armee(
        saisies, simulateur, ensuite):
    """L'officier de vingt à trente-huit ans a le cinquième de ses dix-huit ans, pour « au moins
    quinze ans de services militaires effectifs » (L. 12, i, du code des pensions). Mort ensuite
    dans un emploi civil, sa pension de l'armée le garde : elle est la même, services et
    bonification, que s'il n'avait plus travaillé."""
    mort = {"naissance": "1965-01", "debut": "20", "statut": "militaire_officier",
            "metier2_debut": "2003-01", "conjoint": "1945", "deces": "2010-05"}
    a_part = _bases_eues(saisies, **mort, metier2_statut=ensuite)
    seule = _bases_eues(saisies, **mort, metier2_statut="sans_activite")
    assert a_part["pension_militaire"] == pytest.approx(seule["fonction_publique_etat"])


@pytest.mark.parametrize("statut, regime", [
    ("fonctionnaire_etat", "fonction_publique_etat"), ("ouvrier_etat", "fspoeie"),
    ("fonctionnaire_territorial_hospitalier", "cnracl")])
@pytest.mark.parametrize("ensuite, mariage, motif", [
    (None, "2023-05", "servie"), ("salarie_prive_non_cadre", "2023-05", "mariage"),
    ("salarie_prive_non_cadre", "2022-03", "servie")])
def test_mort_en_service_il_suffit_d_un_mariage_anterieur(
        saisies, statut, regime, ensuite, mariage, motif):
    """Si le fonctionnaire « pouvait obtenir une pension accordée dans le cas prévu à l'article
    L. 4 (2°) », celle de l'invalide, le mariage n'a qu'à être « antérieur à l'événement qui a
    amené la mise à la retraite ou la mort » (L. 39, b, du code des pensions ; Service-Public,
    fiche F21825). Mort en service, il laisse la moitié de sa pension à qui il avait épousé un an
    plus tôt, sans enfant. Passé au privé en 2015, il lui fallait deux ans de services depuis le
    mariage (a) : la cessation d'activité que lit le modèle est alors son décès, non le départ
    qu'il n'a pas pris."""
    requete = {**MORT_AVANT, "statut": statut, "mariage": mariage}
    if ensuite:
        requete |= {"metier2_debut": "2015-01", "metier2_statut": ensuite}
    lignes = saisies.simuler(requete).dictionnaire()["reversion"]["regimes"]
    assert {ligne["regime"]: ligne["motif"] for ligne in lignes}[regime] == motif


@pytest.mark.parametrize("statut", ["militaire", "militaire_officier"])
@pytest.mark.parametrize("naissance, deces, mariage", [
    ("1960", "1998-05", "1997-05"), ("1980", "2016-05", "2015-05")])
def test_au_conjoint_du_militaire_mort_en_activite_aussi(
        saisies, statut, naissance, deces, mariage):
    """Il suffit « que le mariage ait été contracté avant l'événement qui a amené la radiation des
    cadres ou la mort du mari » (L. 47, b, du code des pensions jusqu'en 2003 ; L. 39, b, que
    L. 47 applique aux militaires depuis)."""
    lignes = saisies.simuler({
        "naissance": naissance, "statut": statut, "debut": "24", "liquidation": "62",
        "deces": deces, "mariage": mariage, "conjoint": naissance,
    }).dictionnaire()["reversion"]["regimes"]
    assert {ligne["regime"]: ligne["motif"] for ligne in lignes} == {
        "fonction_publique_etat": "servie"}


@pytest.mark.parametrize("depart", ["50", "62"], ids=["parti", "avant_son_depart"])
@pytest.mark.parametrize("mariage, motif", [("2014-08", "servie"), ("2015-06", "mariage")])
def test_l_invalide_marie_avant_sa_radiation(saisies, mariage, motif, depart):
    """Le même b : né le 15 janvier 1965, radié des cadres pour invalidité en janvier 2015, mort en
    mai 2016, l'agent laisse la moitié de sa pension à qui il avait épousé cinq mois avant sa
    radiation, et rien à qui il a épousé après elle, sans enfant ni quatre ans de mariage ; que son
    départ saisi, celui de ses autres régimes, suive la radiation ou vienne bien plus tard."""
    lignes = saisies.simuler({
        "naissance": "1965-01-15", "statut": "fonctionnaire_etat", "liquidation": depart,
        "conjoint": "1967", "radiation_invalidite": "2015-01", "taux_invalidite": "50",
        "metier2_debut": "2015-01", "metier2_statut": "sans_activite", "mariage": mariage,
        "deces": "2016-05"}).dictionnaire()["reversion"]["regimes"]
    assert {ligne["regime"]: ligne["motif"] for ligne in lignes}["fonction_publique_etat"] == motif


#: Un salarié né en 1913, mort en février 1972 ; son épouse, née en janvier 1921,
#: a cinquante-cinq ans en janvier 1976.
MORT_EN_1972 = {"naissance": "1913", "liquidation": "65", "conjoint": "1921",
                "deces": "1972-02"}

#: Les revalorisations des pensions de vieillesse du 1er avril 1972 au
#: 1er janvier 1976 (arrêtés du 14 mars 1972 au 4 juillet 1975, décret
#: n° 73-1212) : ce qui sépare les montants du décès de ceux de la réversion.
REVALORISATIONS_1972_1976 = (1.115, 1.109, 1.082, 1.067, 1.063, 1.096, 1.083)


def test_la_pension_eue_prend_les_regles_de_la_date_d_effet_de_la_reversion(saisies):
    """« Dans le cas où l'assuré n'était pas titulaire d'une pension de vieillesse
    ou d'une rente à la date de son décès, il est fait application, pour
    déterminer le montant de la pension principale servant de base au calcul de
    la pension de réversion des dispositions en vigueur à la date d'effet de
    cette dernière pension » (décret n° 45-0179, article 81 b, version du
    30 décembre 1973 ; R. 353-3, version du 21 décembre 1985). Mort en 1972, le
    défunt voit sa pension liquidée au 1er février 1976, date d'effet de la
    réversion de sa veuve, sur sa carrière arrêtée au décès — les mêmes
    trimestres —, au taux de l'inaptitude, sans que l'âge plus élevé ne joue ;
    la réversion la lit aux montants de 1972, que les revalorisations
    publiées séparent de ceux de 1976. Les règles de 1976 prennent les dix
    meilleures années du salaire annuel moyen (décret n° 72-1229), celles de
    1972 les dix dernières : la pension principale du régime général n'est plus
    celle du décès."""
    from outils_sorties import sortie_figee

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    sortie = saisies.simuler(MORT_EN_1972).dictionnaire()["reversion"]
    assert (sortie["avant_le_depart"], sortie["annee"]) == (True, 1972)
    general = next(l for l in sortie["regimes"] if l["regime"] == "regime_general")
    assert general["date_effet"] == "1976-02-01"
    figee, = sortie_figee("comparer-liquidation.mjs", [MORT_EN_1972])
    liquidations = {l["ouverture"]["date_effet"]: l for l in figee["liquidations"]}
    au_deces, aux_regles = liquidations["1972-01-01"], liquidations["1976-02-01"]
    assert {e["id"] for e in figee["journal"]} >= {
        "liquidation_deces_assure", "liquidation_regles_deces_assure"}
    assert aux_regles["ouverture"]["trimestres_cotises"] == au_deces["ouverture"][
        "trimestres_cotises"]
    assert aux_regles["pensions"]["taux"] == 0.5

    def pension(liquidee, regime):
        return next(p["montant"] for p in liquidee["pensions"]["regimes"]
                    if p["regime"] == regime)

    coefficient = 1.0
    for revalorisation in REVALORISATIONS_1972_1976:
        coefficient *= revalorisation
    assert general["base"] == pytest.approx(pension(aux_regles, "regime_general") / coefficient)
    assert general["base"] > 1.15 * pension(au_deces, "regime_general")
    # Les complémentaires, que le texte ne vise pas, gardent la pension du décès.
    arrco = next(l for l in sortie["regimes"] if l["regime"] == "arrco")
    assert arrco["base"] == pytest.approx(pension(au_deces, "arrco"))


def test_avant_1974_la_pension_eue_reste_celle_du_deces(saisies):
    """Le texte de 1973 ne vaut que pour les réversions qui prennent effet à
    partir du 1er janvier 1974 : celle qui part en 1973, sous les règles du
    décès de 1972, garde la pension que le défunt eût obtenue à son décès. Sa
    veuve, née en janvier 1917, a cinquante-cinq ans en janvier 1972, l'âge que
    la réversion requiert depuis le 1er janvier 1973."""
    requete = {**MORT_EN_1972, "conjoint": "1917"}
    sortie = saisies.simuler(requete).dictionnaire()["reversion"]
    general = next(l for l in sortie["regimes"] if l["regime"] == "regime_general")
    assert general["date_effet"] < "1974-01-01"
    fictive = _fictive(requete)
    assert general["base"] == pytest.approx(next(
        p["montant"] for p in fictive["pensions"]["regimes"]
        if p["regime"] == "regime_general"))


def test_la_page_dit_la_reversion_d_un_assure_mort_avant_son_depart():
    """La carte dit le décès avant le départ, et que la réversion se calcule
    sur la pension que l'assuré aurait obtenue à son décès, sans décote."""
    from retraite_notionnelle.web.site import rendre

    _, page = rendre("/simuler", MORT_AVANT)
    assert "À votre décès, en mai 2024, avant votre départ," in page
    assert "Mort avant votre départ, vous n'auriez pas de pension" in page


# -- le partage entre conjoints et le remariage -------------------------------------

#: Un salarié né en 1958, parti à soixante-deux ans, mort en mai 2023 : marié à
#: son conjoint en juin 2000, il l'avait été de juin 1980 à juin 1995 à un autre.
PARTAGE = {"naissance": "1958", "liquidation": "62", "conjoint": "1960",
           "mariage": "2000-06", "deces": "2023-05", "ex1": "1959",
           "ex1_mariage": "1980-06", "ex1_divorce": "1995-06"}


def _sortie(saisies, requete):
    return saisies.simuler(requete).dictionnaire()["reversion"]


def test_la_duree_d_un_mariage_se_compte_en_mois_de_date_a_date():
    """« Cette durée, déterminée de date à date, est arrondie au nombre de mois
    inférieur » (R. 353-4)."""
    mois_de_mariage = regles_de_la_reversion.mois_de_mariage
    assert mois_de_mariage("1990-06-15", "2000-03-10") == 116
    assert mois_de_mariage("1990-06-15", "2000-03-15") == 117
    assert mois_de_mariage("2000-06-01", "2023-05-01") == 275


def test_la_reversion_se_partage_au_prorata_des_mariages(saisies):
    """275 mois de mariage avec le survivant, 180 avec le précédent conjoint :
    le survivant reçoit 275/455 de la réversion de chaque régime (L. 353-3,
    R. 353-4), et du minimum du régime général (circulaire Cnav n° 105/90,
    § 3)."""
    seul = _sortie(saisies, {cle: valeur for cle, valeur in PARTAGE.items()
                              if not cle.startswith("ex1")})
    partage = _sortie(saisies, PARTAGE)
    part = 275 / 455
    assert [l["regime"] for l in partage["regimes"]] == [l["regime"] for l in seul["regimes"]]
    for avant, apres in zip(seul["regimes"], partage["regimes"]):
        assert apres["part"] == pytest.approx(part), apres["regime"]
        assert apres["montant"] == pytest.approx(avant["montant"] * part), apres["regime"]
    general = next(l for l in partage["regimes"] if l["regime"] == "regime_general")
    avant = next(l for l in seul["regimes"] if l["regime"] == "regime_general")
    assert general["minimum"] == pytest.approx(avant["minimum"] * part)


def test_le_precedent_conjoint_remarie_avant_le_deces(saisies):
    """Remarié en 1998, le précédent conjoint ne partage plus la réversion de
    l'Agirc-Arrco, qui la retire au remariage, mais toujours celle du régime
    général, ouverte au conjoint divorcé « remarié ou non » depuis juillet
    2004 (L. 353-3)."""
    parts = {l["regime"]: l["part"]
             for l in _sortie(saisies, {**PARTAGE, "ex1_remariage": "1998-01"})["regimes"]}
    assert parts["regime_general"] == pytest.approx(275 / 455)
    assert parts["arrco"] == parts["agirc_arrco"] == 1.0


def test_le_conjoint_marie_avant_1998_garde_l_agirc_arrco_entiere(saisies):
    """« Le conjoint marié avant le 13 janvier 1998 » reçoit la réversion de
    l'Agirc-Arrco entière « à condition que le mariage précédent de la personne
    décédée ait été dissous avant le 1er juillet 1980 » (fédération
    Agirc-Arrco) ; le régime général la partage toujours."""
    requete = {"naissance": "1940", "liquidation": "60", "conjoint": "1945",
               "mariage": "1985-06", "deces": "2010-05", "ex1": "1941",
               "ex1_mariage": "1962-06", "ex1_divorce": "1979-06"}
    parts = {l["regime"]: l["part"] for l in _sortie(saisies, requete)["regimes"]}
    assert parts["regime_general"] == pytest.approx(299 / (299 + 204))
    assert parts["arrco"] == 1.0
    apres = {l["regime"]: l["part"]
             for l in _sortie(saisies, {**requete, "ex1_divorce": "1980-07"})["regimes"]}
    assert apres["arrco"] == pytest.approx(299 / (299 + 217))


def test_le_precedent_conjoint_remarie_partage_le_rafp_mais_pas_la_pension_civile(
        saisies):
    """Le conjoint divorcé remarié « perd son droit à pension » civile (L. 46
    du code des pensions) ; au RAFP, son paiement seul est « suspendu », et la
    prestation se partage toujours avec lui (arrêté du 26 novembre 2004,
    article 4)."""
    parts = {l["regime"]: l["part"] for l in _sortie(saisies, {
        **PARTAGE, "statut": "fonctionnaire_etat", "primes": "0.2",
        "ex1_remariage": "1998-01"})["regimes"]}
    assert parts["fonction_publique_etat"] == 1.0
    assert parts["rafp"] == pytest.approx(275 / 455)


@pytest.mark.parametrize("ex, part", [
    ({"naissance": "1932", "mariage": "1955-06", "divorce": "1965-06"}, 360 / 480),
    ({"naissance": "1932", "mariage": "1955-06", "divorce": "1965-06",
      "remariage": "1970-01"}, 1.0),
    ({"naissance": "1932", "mariage": "1955-06", "divorce": "1956-12"}, 1.0),
])
def test_avant_juillet_2004_le_conjoint_divorce_non_remarie_et_marie_deux_ans(
        simulateur, ex, part):
    """Avant juillet 2004, seuls partagent « le ou les précédents conjoints
    divorcés non remariés », dont le mariage « a duré au moins deux ans sauf
    lorsqu'un enfant au moins en est issu » (L. 353-3 et R. 353-4, rédactions
    de 1985) : 360 mois avec le survivant, 120 avec un précédent conjoint."""
    carriere = _carriere(simulateur, 1930, 65.0, "1935", "2003-06", mariage="1973-06",
                         ex_conjoints=({"remariage": None, **ex},))
    general, = reversion(simulateur.scenario_actuel, [("regime_general", 10_000.0, HAUTE)],
                         carriere, 2003).regimes
    assert (general.version, general.part) == ("taux_54", pytest.approx(part))


def test_le_remariage_du_survivant_eteint_les_reversions_qui_le_disent(saisies):
    """Remarié en mars 2025, le survivant perd la réversion de l'Agirc-Arrco au
    mois qui suit, et garde celle du régime général, qui ne mesure le ménage
    qu'à sa date d'effet ; remarié dès le décès, il ne reçoit rien de
    l'Agirc-Arrco, et le régime général compte le ménage ; pacsé, il garde
    tout."""
    base = {"naissance": "1958", "liquidation": "62", "conjoint": "1960",
            "deces": "2023-05", "ressources_conjoint": "15000"}
    seul = {l["regime"]: l for l in _sortie(saisies, base)["regimes"]}
    plus_tard = {l["regime"]: l for l in _sortie(saisies, {
        **base, "nouvelle_union": "mariage", "nouvelle_union_depuis": "2025-03"})["regimes"]}
    assert (plus_tard["arrco"]["fin"], plus_tard["arrco"]["montant"]) == (
        "2025-04-01", seul["arrco"]["montant"])
    assert plus_tard["regime_general"]["plafond"] == seul["regime_general"]["plafond"]
    assert plus_tard["regime_general"]["fin"] is None
    des_le_deces = {l["regime"]: l for l in _sortie(saisies, {
        **base, "nouvelle_union": "mariage"})["regimes"]}
    assert (des_le_deces["arrco"]["motif"], des_le_deces["arrco"]["montant"]) == (
        "remariage", 0.0)
    assert des_le_deces["regime_general"]["plafond"] == pytest.approx(
        1.6 * seul["regime_general"]["plafond"])
    pacse = {l["regime"]: l for l in _sortie(saisies, {
        **base, "nouvelle_union": "pacs", "nouvelle_union_depuis": "2024-01"})["regimes"]}
    assert (pacse["arrco"]["fin"], pacse["arrco"]["montant"]) == (
        None, seul["arrco"]["montant"])


@pytest.mark.parametrize("union, motif", [("concubinage", "remariage"), ("pacs", "servie")])
def test_le_concubinage_eteint_la_reversion_de_la_fonction_publique(saisies, union, motif):
    """« Le conjoint survivant ou le conjoint divorcé, qui contracte un nouveau
    mariage ou vit en état de concubinage notoire, perd son droit à pension »
    (L. 46 du code des pensions) ; le pacs, que le texte ne nomme pas, non."""
    lignes = {l["regime"]: l for l in _sortie(saisies, {
        "naissance": "1958", "liquidation": "62", "conjoint": "1960", "deces": "2023-05",
        "statut": "fonctionnaire_etat", "nouvelle_union": union})["regimes"]}
    assert lignes["fonction_publique_etat"]["motif"] == motif


def test_la_page_dit_la_reversion_figee_par_le_remariage():
    """La carte dit d'où le remariage fige la réversion de la loi de 1948, et
    d'où la loi n° 64-1339 la rend entière (article 10)."""
    from retraite_notionnelle.web.site import rendre

    _, page = rendre("/simuler", {
        "naissance": "1900", "liquidation": "55", "conjoint": "1910", "mariage": "1952-12",
        "deces": "1960-03", "statut": "fonctionnaire_etat", "nouvelle_union": "mariage",
        "nouvelle_union_depuis": "1962-05", "nouvelle_union_fin": "1963-06"})
    assert ("figée à partir de mai 1962 par son union nouvelle, sans revalorisation, "
            "puis entière de nouveau à partir de décembre 1964") in page


def test_l_adresse_garde_les_precedents_conjoints():
    from urllib.parse import parse_qsl

    saisie = saisie_du_portage({**PARTAGE, "ex1_remariage": "1998-01",
                                "nouvelle_union": "mariage",
                                "nouvelle_union_depuis": "2025-03"})
    relue = saisie_du_portage(dict(parse_qsl(saisie.requete())))
    assert relue.ex_conjoints == saisie.ex_conjoints
    assert relue.nouvelle_union_depuis == "2025-03"


@pytest.mark.parametrize("profit, declare", [("oui", True), ("non", False), (None, None)])
def test_la_saisie_dit_en_faveur_de_qui_le_divorce_a_ete_prononce(profit, declare):
    """La femme divorcée d'un fonctionnaire n'a droit, avant 1980, que si le
    divorce a été prononcé à son profit (loi de 1924, article 26 ; loi de 1948,
    article 35 ; code de 1964, L. 44) : la saisie le demande (« ex1_profit »),
    le garde dans l'adresse et le donne à la chronologie ; sans réponse, rien."""
    from urllib.parse import parse_qsl

    requete = {**PARTAGE, **({"ex1_profit": profit} if profit else {})}
    saisie = saisie_du_portage(requete)
    relue = saisie_du_portage(dict(parse_qsl(saisie.requete())))
    assert relue.ex_conjoints == saisie.ex_conjoints
    ex, = saisie.conjointDeclare()["ex_conjoints"]
    assert ex.get("divorce_a_son_profit") == declare


def test_la_page_dit_le_partage_et_le_remariage():
    """La carte dit la part du survivant et la fin de la réversion que son
    union nouvelle arrête ; le formulaire demande les précédents conjoints."""
    from retraite_notionnelle.web.site import rendre

    _, page = rendre("/simuler", {**PARTAGE, "nouvelle_union": "mariage",
                                  "nouvelle_union_depuis": "2025-03"})
    assert "au prorata des mariages" in page
    assert "jusqu'en avril 2025, que son union nouvelle arrête" in page
    assert 'name="ex1_mariage" value="1980-06"' in page
    assert 'name="ex1_profit"' in page
    assert "aucun précédent mariage" not in page



def test_la_page_dit_le_cumul_et_les_majorations_forfaitaires():
    """La carte dit la réversion réduite par la limite de cumul d'avant 2004,
    à sa date d'effet ou quand la retraite du survivant la suit, les
    majorations forfaitaires de 1982 et 1995, à leur date, et la majoration
    pour enfants à charge, jusqu'à ce que le dernier enfant ne le soit plus ou
    que la retraite du survivant commence."""
    from retraite_notionnelle.web.site import rendre

    cumul_de_1999 = {"naissance": "1925", "liquidation": "65", "conjoint": "1930",
                     "deces": "1999-05", "ressources_conjoint": "6000"}
    _, cumul = rendre("/simuler", cumul_de_1999)
    assert "avec ses propres retraites, elle dépasserait la limite de cumul" in cumul
    _, revue = rendre("/simuler", {**cumul_de_1999, "conjoint": "1940",
                                   "conjoint_retraite": "2001-03"})
    assert "de moins à partir de mars 2001, limite de cumul avec sa propre retraite" in revue
    _, ancienne = rendre("/simuler", {"naissance": "1906", "liquidation": "65",
                                      "conjoint": "1916", "deces": "1971-03"})
    assert "de plus à partir de décembre 1982, majoration forfaitaire" in ancienne
    assert "de plus à partir de janvier 1995, majoration forfaitaire" in ancienne
    enfants_de_2012 = {"naissance": "1970", "liquidation": "64", "conjoint": "1972",
                       "deces": "2024-05", "sexe": "F", "conjoint_sexe": "H", "enfants": "2",
                       "naissances": "2012, 2014"}
    _, enfants = rendre("/simuler", enfants_de_2012)
    assert "de majoration pour enfants à charge" in enfants
    assert "à partir de février 2030, plus rien à partir de février 2032" in enfants
    _, retraite = rendre("/simuler", {**enfants_de_2012, "conjoint_retraite": "2029-01"})
    assert "de majoration pour enfants à charge, plus rien à partir de février 2029" in retraite


# -- l'hypothèse de décès et la page ------------------------------------------------

@pytest.mark.parametrize("requete, deces, annee", [
    # Né le 15 janvier 1975 : il part au 1er février 2039.
    ({"naissance": "1975-01-15", "liquidation": "64", "conjoint": "1977"}, "2039-02-01", 2039),
    ({"naissance": "1955", "liquidation": "62", "conjoint": "1957"}, "2026-01-01", 2026),
])
def test_sans_deces_declare_le_deces_est_suppose_au_depart(saisies, requete, deces, annee):
    """Personne ne déclare la date de sa mort : sans elle, le conjoint déclaré
    reçoit la réversion d'un décès supposé juste après le départ, ou au 1er
    janvier de l'année courante pour qui est déjà parti (présomption
    ``deces_apres_le_depart``). Elle ne s'inscrit pas au journal, qui ne tient
    que ce qui arrive."""
    comparaison = saisies.simuler(requete)
    sortie = comparaison.dictionnaire()["reversion"]
    assert (sortie["deces"], sortie["deces_suppose"], sortie["annee"]) == (deces, True, annee)
    assert sortie["total"] > 0
    assert not any(e.sorte == "reversion" for e in comparaison.journal)


def test_la_page_montre_la_reversion_du_conjoint_declare():
    """Le bloc « Conjoint » rempli, la page dit ce que le conjoint recevrait du
    système actuel, que les systèmes 2 et 3 n'en servent aucune et que la
    proposition n'en ouvre plus à un décès d'après la bascule ; sans conjoint,
    ni la section ni le montant."""
    from retraite_notionnelle.web.site import rendre

    _, page = rendre("/simuler", {"naissance": "1962-03-15", "liquidation": "2026-10",
                                  "conjoint": "1964", "ressources_conjoint": "14000"})
    assert 'id="resultats-reversion"' in page
    assert "Si vous décédiez juste après votre départ, en octobre 2026" in page
    dit = " ".join(re.sub(r"<[^>]+>", "", page).split())
    assert "Les systèmes 2 et 3 n'en servent aucune" in dit
    assert "Notre proposition n'en ouvre plus" in dit
    assert 'name="conjoint" value="1964"' in page
    assert "que la réversion ne compte pas" not in page
    _, sans = rendre("/simuler", {"naissance": "1962-03-15", "liquidation": "2026-10"})
    assert 'id="resultats-reversion"' not in sans
    assert 'name="conjoint"' in sans


def test_la_page_dit_le_minimum_contributif_que_la_reversion_ne_compte_pas():
    """La pension du défunt portée au minimum contributif : la ligne du régime
    général dit la part du minimum, que les 54 % ne multiplient pas."""
    from retraite_notionnelle.web.site import rendre

    _, page = rendre("/simuler", {"naissance": "1955", "liquidation": "67",
                                  "conjoint": "1962", "deces": "2024-05",
                                  "unite_revenu": "moyen", "salaire": "0.3"})
    assert "de minimum contributif, que la réversion ne compte pas" in page


@pytest.mark.parametrize("naissance, liquidation, dit, tait", [
    ("1952-05-10", "62", "que la décote en retirait, que la réversion reprend",
     "la caisse y comptant une majoration minimale"),
    ("1957-05-10", "63",
     "que la réversion y ajoute, la caisse y comptant une majoration minimale",
     "que la décote en retirait"),
])
def test_la_page_dit_ce_que_la_reversion_du_medecin_reprend_de_son_coefficient(
        naissance, liquidation, dit, tait):
    """Parti avant 2017, sa minoration ; depuis, ce qui manque à sa majoration : la
    pension de la ligne, multipliée par le taux, ne ferait pas le montant sans elle."""
    from retraite_notionnelle.web.site import rendre

    _, page = rendre("/simuler", {
        "naissance": naissance, "liquidation": liquidation, "statut": "medecin_liberal",
        "debut": "30", "conjoint": "1955", "mariage": "1985-06", "deces": "2026-09-10"})
    assert page.count(dit) == 2, "la complémentaire et l'ASV"
    assert tait not in page


def test_la_page_dit_le_menage_du_conjoint():
    """Le bloc « Conjoint » demande le ménage où le conjoint vivrait, ses
    revenus d'activité et les ressources de son nouveau conjoint ; la carte ne
    suppose plus qu'il vit seul quand la saisie dit le contraire, et dit la
    ressource qu'elle prête au nouveau conjoint faute de l'avoir dite. Le
    survivant pacsé dont le ménage dépasse le plafond voit sa réversion
    réduite « avec les ressources du ménage »."""
    from retraite_notionnelle.web.site import rendre

    requete = {"naissance": "1958", "liquidation": "62", "conjoint": "1960",
               "deces": "2023-05", "ressources_conjoint": "15000"}
    _, seul = rendre("/simuler", requete)
    assert "un conjoint qui vivrait seul après votre décès" in seul
    for nom in ("activite_conjoint", "nouvelle_union", "ressources_nouveau_conjoint"):
        assert f'name="{nom}"' in seul
    _, pacse = rendre("/simuler", {**requete, "nouvelle_union": "pacs"})
    assert "un conjoint qui vivrait seul" not in pacse
    assert "aucune ressource à son nouveau conjoint, faute de l'avoir dite" in pacse
    assert '<option value="pacs" selected' in pacse
    _, menage = rendre("/simuler", {**requete, "nouvelle_union": "pacs",
                                    "ressources_nouveau_conjoint": "30000"})
    assert "réduite : avec les ressources du ménage, elle dépasserait le plafond" in menage


def test_avant_1973_le_deces_d_avant_mars_1971_retient_les_ressources_de_la_demande(simulateur):
    """« Lorsque le décès est antérieur à la date prévue au premier alinéa
    [le 1er mars 1971], les ressources du conjoint survivant sont appréciées à
    la date de la demande de pension de réversion en négligeant les avantages
    de réversion acquis du chef du conjoint décédé ; le plafond de ressources
    applicables est celui en vigueur au 1er janvier de l'année où cette
    demande à été formulée » (décret n° 71-123 du 11 février 1971, article 5,
    texte de la base de législation de la Cnav) ; « pour les décès antérieurs
    au 1er mars 1971, la condition de ressources [...] doit toujours être
    appréciée à la date de la demande » (circulaire Cnav n° 4/73). Le mari
    meurt le 10 juin 1970 ; sa veuve, née le 15 janvier 1907, gagne alors
    3 000 € par an, au-dessus du plafond de 1970, 2 080 fois le SMIC horaire,
    et cesse son activité le 30 juin 1971. Sa réversion part le 1er février
    1972, à soixante-cinq ans ; sa demande, présumée en janvier, ne porte plus
    de salaire : elle la reçoit, à 50 %. Le décès de mars 1971 ou d'après
    garde la règle de l'article 2, les ressources du décès."""
    carriere = _carriere(simulateur, 1905, 60.0, "1907-01-15", "1970-06-10",
                         mariage="1930-05-01", ressources=3000.0, activite=3000.0,
                         fin_d_activite="1971-06-30")
    ligne = _servies(simulateur, carriere, [("regime_general", 4000.0)],
                     1970)["regime_general"]
    assert 3000.0 > _plafond(simulateur, 1970)
    assert (ligne.version, ligne.date_effet) == ("avant_1973", "1972-02-01")
    assert ligne.moments_examines == ("demande",)
    assert ligne.ressources_examinees_au == "demande"
    assert ligne.ressources_retenues == 0.0
    assert ligne.motif != "ressources" and ligne.montant > 0.0
    # Le même décès un an plus tard, en juin 1971 : la règle de l'article 2.
    apres = _carriere(simulateur, 1905, 60.0, "1907-01-15", "1971-06-10",
                      mariage="1930-05-01", ressources=3000.0, activite=3000.0,
                      fin_d_activite="1971-06-30")
    ligne = _servies(simulateur, apres, [("regime_general", 4000.0)],
                     1971)["regime_general"]
    assert ligne.moments_examines == ("deces",)
    assert ligne.motif == "ressources"


@pytest.mark.parametrize("deces, refusee", [("1978-05-10", True), ("1981-05-10", False)])
def test_l_enfant_issu_du_mariage_ne_leve_la_duree_qu_apres_le_18_juillet_1980(
        simulateur, deces, refusee):
    """« Aucune condition de durée de mariage n'est désormais exigée lorsqu'un
    enfant au moins est issu du mariage » ; « La disposition susvisée
    s'applique aux pensions de réversion ou aux secours viagers prenant effet
    postérieurement au 18 juillet 1980, quelle que soit la date du décès de
    l'assuré » (circulaire Cnav n° 88/80 du 19 septembre 1980, qui applique
    l'article 10 de la loi n° 80-546). Avant, depuis le 1er juillet 1974, « il
    suffit maintenant que le mariage ait duré au moins deux ans, cette durée
    étant appréciée à la date du décès » (circulaire Cnav n° 31/75, § 232), sans
    exception. La veuve, née en 1920, épouse l'assuré un an avant sa mort ; un
    enfant est né du mariage : la réversion de 1978 lui est refusée, celle de
    1981 servie."""
    mariage = f"{int(deces[:4]) - 1}{deces[4:]}"
    carriere = _carriere(simulateur, 1915, 60.0, "1920-03-15", deces, mariage=mariage,
                         enfants=1, naissances=(f"{int(deces[:4]) - 1}-12-01",))
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)],
                     int(deces[:4]))["regime_general"]
    assert (ligne.motif == "mariage", ligne.montant == 0.0) == (refusee, refusee)


@pytest.mark.parametrize("naissance, depart, mariage, deces, refusee", [
    # L'ordonnance de 1945 : le mariage d'après les soixante ans de l'assuré.
    (1900, 65.0, "1962-06-01", "1968-03-10", True),
    (1900, 65.0, "1958-06-01", "1968-03-10", False),
    # Le décret de 1971 : moins de deux ans avant sa pension, moins de quatre au décès.
    (1905, 65.0, "1969-06-01", "1972-03-10", True),
    (1905, 65.0, "1967-06-01", "1972-03-10", False),
])
def test_avant_1974_la_condition_de_mariage_de_l_ordonnance_puis_du_decret_de_1971(
        simulateur, naissance, depart, mariage, deces, refusee):
    """L'ordonnance n° 45-2454, article 76 (base de législation de la Cnav) :
    la réversion « à la condition que le mariage ait été contracté avant que
    celui-ci ait atteint l'âge de soixante ans et que, dans le cas où
    l'intéressé a demandé la liquidation de ses droits avant l'âge de
    soixante-cinq ans, il ait duré au moins deux ans avant l'attribution de la
    pension ou rente ». Le décret n° 71-280 du 7 avril 1971 la remplace, au 1er
    mai 1971, par « la condition que le mariage ait été contracté deux ans au
    moins avant l'entrée en jouissance de la pension ou de la rente attribuée à
    l'assuré décédé ou qu'il ait duré au moins quatre ans à la date du décès »
    (circulaire Cnav n° 23/71). La veuve a soixante-cinq ans au décès : le
    mariage de 1962, l'assuré de 1900 ayant soixante-deux ans, ne l'ouvre pas en
    1968, celui de 1958 l'ouvre ; en 1972, le mariage de juin 1969, six mois
    avant la pension de l'assuré et moins de quatre ans avant sa mort, ne
    l'ouvre pas, celui de 1967 l'ouvre."""
    carriere = _carriere(simulateur, naissance, depart, f"{int(deces[:4]) - 65}-01-15", deces,
                         mariage=mariage)
    ligne = _servies(simulateur, carriere, [("regime_general", 1000.0)],
                     int(deces[:4]))["regime_general"]
    assert (ligne.motif == "mariage", ligne.montant == 0.0) == (refusee, refusee)
