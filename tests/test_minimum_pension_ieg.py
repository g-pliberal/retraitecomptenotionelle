"""Le minimum de pension des industries électriques et gazières (action 193).

« Sous réserve que les ressources des bénéficiaires, appréciées sur l'année civile précédente, non
compris la prestation susceptible d'être attribuée au titre du présent II, ne dépassent pas le montant
mentionné à l'article D. 353-1-1 du code de la sécurité sociale, les pensions de vieillesse de droit
direct et les pensions de réversion servies à compter du 1er juillet 2008 ne pourront être inférieures à
un minimum mensuel de huit cents euros bruts pour une durée de services de quinze ans minimum [...], de
neuf cents euros bruts pour une durée de services de trente ans minimum [...] et de mille euros bruts
pour une durée de services de trente-cinq ans minimum [...]. Ce minimum est revalorisé conformément aux
dispositions de l'article 20 » (annexe 3 au statut national, article 19, II).

Le plafond de D. 353-1-1 : « 2 080 fois le montant horaire du salaire minimum de croissance en vigueur au
1er janvier », 1,6 fois autant pour un ménage. Avant le 21 mars 2011, l'article 19 le disait lui-même :
le SMIC « en vigueur au 1er juillet de ladite année », celle des ressources, et 1,6 fois ce salaire pour
un couple.

L'agent, né le 15 janvier, part le 1er février qui suit son anniversaire. Il a commencé à vingt-cinq ans
et quitte la branche à quarante-deux, sans autre emploi : dix-sept ans de services, comme l'assuré des
exemples de la caisse (« 17 ans de durée de services »), dont aucun n'est actif. Calculée sur le salaire
minimal de la branche quand il y a droit (`tests/test_assiette_minimale_ieg.py`), sa pension reste sous le
minimum ; avec trois ans de bonification, elle le passerait.
"""

from __future__ import annotations

from math import prod

import pytest

from retraite_notionnelle.donnees.chargement import Fiabilite
from retraite_notionnelle.types_du_pont.carriere import Metier

import facade
from facade import Carriere, Simulateur

#: Les revalorisations du minimum (article 20) : l'arrêté du 30 avril 2009 pour ce régime, puis celles de
#: L. 161-23-1, la première tranche en 2020 (une retraite de 2 000 € par mois au plus).
REVALORISATIONS = [
    ("2009-04", 1.004), ("2010-04", 1.009), ("2011-04", 1.021), ("2012-04", 1.021), ("2013-04", 1.013),
    ("2015-10", 1.001), ("2017-10", 1.008), ("2019-01", 1.003), ("2020-01", 1.01), ("2021-01", 1.004),
    ("2022-01", 1.011), ("2022-07", 1.04), ("2023-01", 1.008), ("2024-01", 1.053), ("2025-01", 1.022),
    ("2026-01", 1.009),
]


def _minimum(annee: int, mois: int = 12, euros: float = 800.0) -> float:
    """Le minimum mensuel en vigueur un mois donné, posé à la main."""
    return euros * prod(taux for quand, taux in REVALORISATIONS if quand <= f"{annee}-{mois:02d}")


#: Aucun service actif : ni bonification, ni départ avant l'âge des sédentaires.
SEDENTAIRE = {"services_actifs_ieg": 0}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _agent(salaire: float = 0.5, fin: float = 42.0, debut: float = 25.0, apres: str = "sans_activite",
           salaire_apres: float = 0.0) -> list[Metier]:
    """L'agent, qui quitte la branche à ``fin``, et ce qu'il fait ensuite."""
    return [Metier(affiliation="agent_ieg", age_debut=debut, niveau_salaire=salaire),
            Metier(affiliation=apres, age_debut=fin, niveau_salaire=salaire_apres)]


def _liquider(simulateur: Simulateur, naissance: int, liquidation: float, metiers: list[Metier],
              enfants: int = 0, sexe: str = "H", invalidite=SEDENTAIRE, **options):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe=sexe, metiers=metiers,
        age_liquidation=liquidation, macro=simulateur.macro, nombre_enfants=enfants,
        invalidite=invalidite, **options)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    minimum = next((a for a in resultat.avantages_appliques if a.code == "minimum_pension_ieg"), None)
    return carriere, resultat, {p.regime: p for p in resultat.pensions_par_regime}, minimum


def _servie(simulateur, carriere, resultat, annee: int, regime: str = "ieg") -> float:
    """La pension mensuelle du régime en décembre de ``annee``."""
    vivante = facade.faire_vivre(simulateur, carriere, resultat, annee)
    return next(r for r in vivante.regimes if r.regime == regime).aujourd_hui / 12


# -- les montants que la caisse publie ------------------------------------------


@pytest.mark.exterieure("CNIEG, page « Minimum de retraite »")
@pytest.mark.parametrize("naissance, publies", [
    # « 1 001,73 euros » : la valeur du 1er janvier 2025, dans l'exemple de la page.
    (1963, {17: 1001.73}),
    # « 1 010,74 euros bruts » pour quinze ans, « 1 137,10 » pour trente, « 1 263,44 » pour trente-cinq,
    # « valeur au 1er janvier 2026 ».
    (1964, {17: 1010.74, 31: 1137.10, 36: 1263.44}),
])
def test_le_minimum_est_celui_que_la_caisse_publie(simulateur, naissance, publies):
    """Au cinquième du salaire moyen, la pension de l'agent est sous le minimum, et son dernier salaire
    sous le plafond de ressources : il a le minimum dès le premier mois."""
    for annees, publie in publies.items():
        _, _, pensions, minimum = _liquider(
            simulateur, naissance, 62.0, _agent(salaire=0.2, debut=25.0, fin=25.0 + annees))
        # À l'arrondi de la caisse près, un centime.
        assert pensions["ieg"].montant / 12 == pytest.approx(publie, abs=0.015), annees
        assert minimum is not None and minimum.libelle == (
            "Minimum de pension des industries électriques et gazières")
        assert pensions["ieg"].detail.endswith(
            f", porté au minimum de pension par + {minimum.montant:,.2f} €")


@pytest.mark.exterieure("CNIEG, page « Minimum de retraite »")
def test_l_exemple_de_la_caisse(simulateur):
    """L'assuré de la page « Minimum de retraite » : dix-sept ans de services, seul, une retraite de 500
    euros depuis le 1er février 2015, sans autre ressource. Elle est portée à « 1 001,73 euros » en 2025, et
    suit le minimum chaque année. À temps plein, le salaire minimal de la branche lui en donne un peu plus de
    600, qui n'y changent rien."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1953, 62.0, _agent())
    calculee = pensions["ieg"].montant - minimum.montant
    assert 600 < calculee / 12 < 700
    assert pensions["ieg"].montant / 12 == pytest.approx(_minimum(2015, 2), abs=0.01)
    for annee in (2015, 2016, 2019, 2024, 2026):
        assert _servie(simulateur, carriere, resultat, annee) == pytest.approx(
            _minimum(annee), abs=0.01), annee
    assert _servie(simulateur, carriere, resultat, 2025) == pytest.approx(1001.73, abs=0.015)


def test_sous_quinze_ans_de_services_pas_de_minimum(simulateur):
    """Quatorze ans et demi : « une durée de services de quinze ans minimum »."""
    carriere, resultat, pensions, minimum = _liquider(
        simulateur, 1953, 62.0, _agent(debut=27.5, fin=42.0))
    assert minimum is None
    assert 0 < pensions["ieg"].montant / 12 < _minimum(2015, 2)
    assert _servie(simulateur, carriere, resultat, 2026) < _minimum(2026)


# -- les ressources de l'année civile précédente --------------------------------


def test_les_salaires_de_l_annee_d_avant_le_refusent_la_premiere_annee(simulateur):
    """Parti de la branche en février 2024, à sept dixièmes du salaire moyen : ses salaires de 2023
    dépassent 2 080 fois le SMIC du 1er janvier 2024 (24 232 €), et l'année du départ se paie sans le
    minimum. En 2025, ses ressources sont celles de 2024, un mois de salaire et onze de pension : il l'a."""
    carriere, resultat, pensions, minimum = _liquider(
        simulateur, 1962, 62.0,
        [Metier(affiliation="agent_ieg", age_debut=45.0, niveau_salaire=0.7)])
    assert minimum is None
    assert pensions["ieg"].montant / 12 < _minimum(2024)
    assert _servie(simulateur, carriere, resultat, 2024) < _minimum(2024)
    assert _servie(simulateur, carriere, resultat, 2025) == pytest.approx(_minimum(2025), abs=0.01)
    assert _servie(simulateur, carriere, resultat, 2026) == pytest.approx(_minimum(2026), abs=0.01)


def test_les_autres_pensions_comptent_dans_les_ressources(simulateur):
    """Dix-sept ans dans la branche, puis vingt au privé. Au sixième du salaire moyen, ses pensions restent
    sous le plafond : la pension de la branche seule est portée au minimum, et les autres s'y ajoutent. À
    une fois et demie, elles le dépassent : pas de minimum, l'année du départ ni les suivantes."""
    carriere, resultat, pensions, minimum = _liquider(
        simulateur, 1957, 62.0, _agent(apres="salarie_prive_non_cadre", salaire_apres=0.5, salaire=0.4))
    assert minimum is not None
    assert pensions["ieg"].montant / 12 == pytest.approx(_minimum(2019, 2), abs=0.01)
    assert pensions["regime_general"].montant > 0
    carriere, resultat, pensions, minimum = _liquider(
        simulateur, 1957, 62.0, _agent(apres="salarie_prive_cadre", salaire_apres=2.5, salaire=0.4))
    assert minimum is None
    assert sum(p.montant for p in resultat.pensions_par_regime) > 2080 * 10.03
    assert _servie(simulateur, carriere, resultat, 2026) < _minimum(2026)


def test_l_emploi_repris_apres_le_depart_le_suspend(simulateur):
    """L'assuré de l'exemple reprend un emploi au salaire moyen de février 2016 à janvier 2018 : ses salaires
    de 2016 et de 2017 passent le plafond, et il perd le minimum en 2017 et en 2018. En 2019, il n'a plus de
    2018 qu'un mois de salaire et sa pension : il le retrouve."""
    carriere, resultat, _, minimum = _liquider(
        simulateur, 1953, 62.0, _agent(), emploi_retraite={
            "age": 63.0, "fin": 65.0, "affiliation": "salarie_prive_non_cadre", "niveau_salaire": 1.0,
            "employeur": "autre"})
    assert minimum is not None
    portees = {annee: _servie(simulateur, carriere, resultat, annee) / _minimum(annee)
               for annee in range(2015, 2021)}
    assert {annee for annee, part in portees.items() if part < 0.8} == {2017, 2018}
    assert all(part == pytest.approx(1.0, abs=1e-4) for annee, part in portees.items()
               if annee not in (2017, 2018))


def test_l_agent_radie_par_limite_d_age_n_a_plus_ce_salaire(simulateur):
    """Il déclare son emploi jusqu'à son départ de février 2017, à soixante-sept ans ; la limite d'âge l'a radié
    en 2016, et sa pension ne compte rien d'après. Ses ressources de 2016 non plus : ses quatre dixièmes du
    salaire moyen passeraient le plafond de 2017, et le minimum que ce départ lui sert, il l'a encore en
    décembre, et en 2018."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1950, 67.0, [
        Metier(affiliation="salarie_prive_non_cadre", age_debut=25.0, niveau_salaire=0.3),
        Metier(affiliation="agent_ieg", age_debut=49.0, niveau_salaire=0.4)])
    assert (pensions["ieg"].date_effet, minimum is not None) == ("2016-02-01", True)
    declare, = [ligne.revenu for ligne in carriere.lignes if ligne.annee == 2016]
    assert declare + pensions["ieg"].montant - minimum.montant > 2080 * 9.76
    for annee in (2017, 2018):
        assert _servie(simulateur, carriere, resultat, annee) == pytest.approx(_minimum(annee), abs=0.01)


@pytest.mark.parametrize("salaire_du_prive, porte", [(1.0, False), (0.6, True)])
def test_la_retraite_progressive_compte_dans_les_ressources(simulateur, salaire_du_prive, porte):
    """Entré dans la branche à quarante-sept ans, il y passe à mi-temps en août 2024, et touche la moitié de ses
    pensions provisoires jusqu'à son départ de février 2027. En 2026, ses 15 287 euros de salaire et cette
    moitié passent ou non les 26 021 euros du plafond de 2027, au départ comme en décembre."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1962, mois_naissance=1, jour_naissance=15, sexe="H", age_liquidation=65.0,
        macro=simulateur.macro, retraite_progressive={"age": 62.5, "quotite": 0.5}, metiers=[
            Metier(affiliation="salarie_prive_non_cadre", age_debut=18.0, niveau_salaire=salaire_du_prive),
            Metier(affiliation="agent_ieg", age_debut=47.0, niveau_salaire=0.6)])
    resultat = simulateur.scenario_actuel.calculer(carriere)
    salaire, = [ligne.revenu for ligne in carriere.lignes if ligne.annee == 2026]
    # Les pensions provisoires de 2024 ont pris 2,2 % en 2025 et 0,9 % en 2026, celle de l'Agirc-Arrco moins.
    ressources = salaire + resultat.retraite_progressive.montant_servi * 1.022
    assert (ressources < 2080 * 12.51 - 1000.0) if porte else (ressources > 2080 * 12.51 + 1000.0)
    ieg = next(p for p in resultat.pensions_par_regime if p.regime == "ieg")
    assert (ieg.minimum_ieg > 0) == porte
    servie = _servie(simulateur, carriere, resultat, 2027)
    if porte:
        assert servie == pytest.approx(800.0 * prod(t for _, t in REVALORISATIONS) * 1.018, abs=1.0)
    else:
        assert servie == pytest.approx(ieg.montant / 12, abs=0.01)


def test_la_retraite_progressive_s_arrete_avec_l_activite(simulateur):
    """« Le service de la fraction de pension est suspendu lorsque [...] les conditions pour en bénéficier ne
    sont plus réunies » (code de la sécurité sociale, L. 161-22-1-8). Ancien de la branche, il cesse son mi-temps
    du privé en janvier 2022, et attend février 2023 pour sa retraite du privé : en 2022, un mois de salaire et
    sa pension de la branche, loin des 23 442 euros du plafond de 2023. Il a donc le minimum cette année-là."""
    carriere, resultat, pensions, _ = _liquider(simulateur, 1958, 64.0, [
        Metier(affiliation="agent_ieg", age_debut=20.0, niveau_salaire=0.5),
        Metier(affiliation="salarie_prive_non_cadre", age_debut=36.0, niveau_salaire=2.5)],
        retraite_progressive={"age": 63.0, "quotite": 0.6}, demandes_de_pension={"regime_general": 65.0})
    progressive = resultat.retraite_progressive
    assert progressive.motif == "ouverte" and "ieg" not in progressive.regimes
    assert (pensions["ieg"].date_effet, pensions["regime_general"].date_effet) == ("2022-02-01", "2023-02-01")
    salaire, = [ligne.revenu for ligne in carriere.lignes if ligne.annee == 2022]
    recues = salaire + pensions["ieg"].montant * 11 / 12
    assert recues < 15_000.0 < 2080 * 11.27 < recues + progressive.montant_servi * 11 / 12
    assert _servie(simulateur, carriere, resultat, 2023) == pytest.approx(_minimum(2023), abs=0.01)


@pytest.mark.parametrize("ressources, porte", [(20_000.0, True), (38_000.0, False)])
def test_en_couple_le_plafond_est_celui_du_menage(simulateur, ressources, porte):
    """1,6 fois 2 080 SMIC horaires, 31 990 € en 2015 : 20 000 € du conjoint et la pension tiennent dessous,
    au-dessus des 19 989 € d'une personne seule ; 38 000 €, non."""
    _, _, pensions, minimum = _liquider(simulateur, 1953, 62.0, _agent(), conjoint={
        "naissance": "1955-06-01", "sexe": "F", "mariage": "1980-06-01", "ressources": ressources,
        "invalidite": None})
    assert (minimum is not None) == porte
    assert (pensions["ieg"].montant / 12 >= _minimum(2015, 2) - 0.01) == porte


# -- les pensions d'avant juillet 2008, et le plafond d'avant mars 2011 ---------


def test_une_pension_d_avant_2008_y_a_droit_depuis_juillet_2008(simulateur):
    """« les pensions [...] servies à compter du 1er juillet 2008 » : la pension prise en février 2005 n'a
    pas de minimum en 2007 ; en décembre 2008, elle est de 800 €."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1943, 62.0, _agent())
    assert minimum is None
    assert _servie(simulateur, carriere, resultat, 2007) < 800
    assert _servie(simulateur, carriere, resultat, 2008) == pytest.approx(800.0, abs=0.01)
    assert _servie(simulateur, carriere, resultat, 2009) == pytest.approx(803.2, abs=0.01)
    assert _servie(simulateur, carriere, resultat, 2026) == pytest.approx(1010.74, abs=0.015)


def test_le_montant_de_decembre_2019_le_compte(simulateur):
    """La hausse de 2020 dépend du « montant total » des pensions de décembre 2019 (loi n° 2019-1446, article
    81) : le minimum ouvert depuis le départ y est, 866,11 €, et non la pension calculée."""
    carriere, resultat, _, _ = _liquider(simulateur, 1943, 62.0, _agent())
    vivante = facade.faire_vivre(simulateur, carriere, resultat, 2026)
    assert vivante.mensuel_decembre_2019 == pytest.approx(_minimum(2019), abs=0.01)
    assert _minimum(2019) == pytest.approx(866.11, abs=0.01)


# -- la majoration pour enfants, l'ASPA, et ce qui le neutralise ----------------


def test_la_majoration_pour_enfants_compte_dans_la_comparaison(simulateur):
    """Trois enfants : la pension et sa majoration de 10 % font ensemble le minimum, comme la caisse
    compare la réversion « majoration pour enfants [...] éventuellement comprise »."""
    _, resultat, pensions, minimum = _liquider(simulateur, 1953, 62.0, _agent(), enfants=3)
    calculee = pensions["ieg"].montant - minimum.montant
    assert pensions["ieg"].montant + 0.10 * calculee == pytest.approx(12 * _minimum(2015, 2), abs=0.1)


def _au_plafond(simulateur, carriere, resultat, annee: int | None = None) -> float:
    """Ce que le plafond du minimum contributif compte par mois, au départ ou en décembre de ``annee``."""
    if annee is None:
        return sum(p.montant for p in resultat.pensions_par_regime) / 12
    return sum(r.aujourd_hui for r in facade.faire_vivre(
        simulateur, carriere, resultat, annee).regimes) / 12


def test_le_plafond_du_minimum_contributif_le_compte(simulateur):
    """Le minimum contributif « est versé sous réserve que le montant mensuel total de [ses] pensions [...]
    portées le cas échéant au minimum de pension, n'excède pas un montant fixé par décret » (L. 173-2) :
    1 128,96 € en février 2015. Avec les 855,81 € de la branche, il ne reste que de quoi l'atteindre."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1953, 62.0, [
        Metier(affiliation="salarie_prive_non_cadre", age_debut=20.0, niveau_salaire=0.22),
        *_agent(debut=30.0, fin=47.0, salaire=0.2, apres="salarie_prive_non_cadre", salaire_apres=0.22)])
    assert pensions["ieg"].montant / 12 == pytest.approx(_minimum(2015, 2), abs=0.01)
    contributif = next(a for a in resultat.avantages_appliques if a.code == "minimum_contributif")
    assert contributif.montant > 0
    assert _au_plafond(simulateur, carriere, resultat) == pytest.approx(1128.96, abs=0.01)


def test_le_minimum_contributif_est_revise_quand_celui_de_la_branche_s_ouvre(simulateur):
    """« Elle est révisée lorsque le montant des avantages personnels de retraite a varié » (R. 173-8). Ses
    salaires de 2014 lui refusent le minimum de la branche en 2015, et le minimum contributif porte ses
    pensions au plafond. En 2016, il a le premier : le second cède ce qui passe ce plafond, « revalorisé »,
    de 0,1 %."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1953, 62.0, [
        Metier(affiliation="salarie_prive_non_cadre", age_debut=20.75, niveau_salaire=0.25),
        Metier(affiliation="agent_ieg", age_debut=45.0, niveau_salaire=0.55)])
    assert minimum is None
    assert pensions["ieg"].montant / 12 < _minimum(2015, 2) - 50
    assert _au_plafond(simulateur, carriere, resultat) == pytest.approx(1128.96, abs=0.01)
    assert _servie(simulateur, carriere, resultat, 2016) == pytest.approx(_minimum(2016), abs=0.01)
    # La complémentaire, elle, n'a pas eu ces 0,1 %.
    assert _au_plafond(simulateur, carriere, resultat, 2016) == pytest.approx(
        1128.96 * 1.001, abs=0.1)


def test_une_retraite_prise_plus_tard_compte_le_minimum_de_ce_mois_la(simulateur):
    """Le même ne demande sa retraite du privé que pour février 2017 : « les montants [...] à prendre en
    compte [...] sont ceux afférents au mois civil de la date d'effet » (R. 173-7), et la branche lui sert
    alors son minimum, ouvert en 2016. Le plafond de janvier 2017 : 1 145,95 €."""
    _, resultat, pensions, _ = _liquider(simulateur, 1953, 62.0, [
        Metier(affiliation="salarie_prive_non_cadre", age_debut=20.75, niveau_salaire=0.3),
        Metier(affiliation="agent_ieg", age_debut=45.0, niveau_salaire=0.55)],
        demandes_de_pension={"regime_general": 64.0, "arrco": 64.0})
    assert pensions["ieg"].minimum_ieg == 0.0
    du_prive = [p.montant_a_l_effet for code, p in pensions.items() if code != "ieg"]
    assert "minimum_contributif" in {a.code for a in resultat.avantages_appliques}
    assert _minimum(2017, 2) + sum(du_prive) / 12 == pytest.approx(1145.95, abs=0.01)


def test_les_garanties_des_exploitants_agricoles_le_comptent(simulateur):
    """La pension majorée de référence compte « l'ensemble des pensions de retraite [...] servies à l'assuré »
    (code rural, D. 732-114) : au gazier devenu exploitant, 980,17 € de la branche et sa pension agricole
    passent son plafond de janvier 2024, 1 073,05 € (12 732,96 € par an en septembre 2023, qui suivent le
    SMIC). Elle ne lui ajoute rien au départ, et rien ne change ensuite."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1960, 64.0, _agent(
        debut=20.0, fin=38.0, salaire=0.4, apres="exploitant_agricole", salaire_apres=0.18))
    assert pensions["ieg"].montant / 12 == pytest.approx(_minimum(2024, 2), abs=0.01)
    assert minimum is not None
    assert pensions["ieg"].montant + pensions["msa_non_salaries"].montant > 12876.65
    assert "pension_majoree_reference" not in {a.code for a in resultat.avantages_appliques}
    vivante = facade.faire_vivre(simulateur, carriere, resultat, 2026)
    assert all(r.aujourd_hui == pytest.approx(r.au_depart * r.coefficient, abs=0.05)
               for r in vivante.regimes)


def test_l_aspa_se_calcule_apres_lui(simulateur):
    """Le minimum entre dans les ressources de l'ASPA, qu'il réduit d'autant : à soixante-cinq ans, une
    personne seule au minimum de 855 € par mois n'a plus d'ASPA (800 € en 2018)."""
    _, resultat, pensions, minimum = _liquider(simulateur, 1953, 65.0, _agent())
    assert minimum is not None
    assert pensions["ieg"].montant / 12 == pytest.approx(_minimum(2018, 2), abs=0.01)
    assert "minimum_vieillesse" not in {a.code for a in resultat.avantages_appliques}
    assert resultat.pension_annuelle == pytest.approx(pensions["ieg"].montant, abs=0.01)


def test_une_pension_demandee_plus_tard_a_le_minimum_de_sa_date(simulateur):
    """Parti en février 2019 avec sa retraite du privé, il ne demande celle de la branche que pour février
    2021 : elle y vaut le minimum de 2021, sur ses ressources de 2020."""
    carriere, resultat, pensions, minimum = _liquider(
        simulateur, 1957, 62.0,
        _agent(apres="salarie_prive_non_cadre", salaire_apres=0.5, salaire=0.4),
        demandes_de_pension={"ieg": 64.0})
    ieg = pensions["ieg"]
    assert (ieg.date_effet, minimum is not None) == ("2021-02-01", True)
    assert ieg.montant_a_l_effet / 12 == pytest.approx(_minimum(2021, 2), abs=0.01)
    assert minimum.montant == pytest.approx(ieg.minimum_ieg)
    assert _servie(simulateur, carriere, resultat, 2021) == pytest.approx(_minimum(2021), abs=0.01)
    assert _servie(simulateur, carriere, resultat, 2026) == pytest.approx(_minimum(2026), abs=0.01)


def test_une_pension_prise_avant_le_depart_dit_ce_que_sa_date_servait(simulateur):
    """La limite d'âge les radie avant le départ qu'ils déclarent. L'un, en février 2003 : aucun minimum
    n'existe, ni de salaire minimal que le modèle connaisse, et sa pension vaut ce qu'elle vaudra en 2010 sans
    eux, moins sept ans de revalorisations. L'autre, en février 2016, sous le plafond : 856,66 € par mois ; ses
    salaires de 2016 le lui retirent au départ de 2017, et sa seule pension le lui rend ensuite."""
    _, resultat, pensions, minimum = _liquider(
        simulateur, 1943, 67.0, [Metier(affiliation="agent_ieg", age_debut=43.0, niveau_salaire=0.3)])
    ieg = pensions["ieg"]
    assert (ieg.date_effet, ieg.montant) == ("2003-02-01", pytest.approx(800.0 * 1.004 * 12))
    garanties = sum(a.montant for a in resultat.avantages_appliques)
    assert garanties > minimum.montant
    assert ieg.montant_a_l_effet == pytest.approx((ieg.montant - garanties) / prod(
        [1.017, 1.02, 1.018, 1.018, 1.011, 1.008, 1.004]))
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1950, 67.0, [
        Metier(affiliation="salarie_prive_non_cadre", age_debut=25.0, niveau_salaire=0.3),
        Metier(affiliation="agent_ieg", age_debut=49.0, niveau_salaire=0.3),
        Metier(affiliation="salarie_prive_non_cadre", age_debut=66.25, niveau_salaire=1.0)])
    ieg = pensions["ieg"]
    assert (ieg.date_effet, minimum) == ("2016-02-01", None)
    assert ieg.montant_a_l_effet / 12 == pytest.approx(_minimum(2016, 2), abs=0.01)
    # Rien n'a revalorisé les pensions de février 2016 à février 2017.
    assert ieg.montant < ieg.montant_a_l_effet - 1000.0
    assert _servie(simulateur, carriere, resultat, 2017) == pytest.approx(ieg.montant * 1.008 / 12)
    assert _servie(simulateur, carriere, resultat, 2026) == pytest.approx(_minimum(2026), abs=0.01)


def test_neutralise_il_n_est_pas_servi(simulateur):
    """Sans les avantages non contributifs, aucun minimum ; avec eux, la cascade compte celui-ci, et ses
    lignes font ensemble l'écart de la pension au total contributif."""
    carriere, resultat, pensions, minimum = _liquider(simulateur, 1953, 62.0, _agent())
    sans = simulateur.scenario_actuel.calculer(carriere, avantages_non_contributifs=False)
    assert sans.avantages_appliques == [] or "minimum_pension_ieg" not in {
        a.code for a in sans.avantages_appliques}
    assert sans.pensions_par_regime[0].montant <= pensions["ieg"].montant - minimum.montant
    assert resultat.pension_annuelle - resultat.total_contributif == pytest.approx(
        sum(a.montant for a in resultat.avantages_appliques), abs=1e-6)


# -- la réversion -----------------------------------------------------------------

#: Le plafond de 2027, 2 080 fois 12,51 €, ramené aux euros de 2026, où se chiffre la réversion d'un décès
#: de 2026 : les pensions sont revalorisées de 1,8 % au 1er janvier 2027.
PLAFOND_2026 = 2080 * 12.02
PLAFOND_2027 = 2080 * 12.51 / 1.018


def _survivant(simulateur, pensions: dict[str, float], deces: str = "2026-03-10",
               metiers: list[Metier] | None = None, majorations=None, **conjoint) -> dict:
    """Les lignes de la réversion que le décès de l'agent ouvre à sa femme, mariée avant son départ, quand
    ses pensions valent ``pensions`` par an, en euros de l'année du décès."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=int(deces[:4]) - 73, mois_naissance=1, jour_naissance=15, sexe="H",
        metiers=metiers or _agent(), age_liquidation=62.0, macro=simulateur.macro, deces=deces,
        conjoint={"naissance": f"{int(deces[:4]) - 71}-06-15", "sexe": "F",
                  "mariage": f"{int(deces[:4]) - 46}-06-14", **conjoint})
    rendue = facade.reversion(
        simulateur.scenario_actuel, [(regime, base, Fiabilite.HAUTE) for regime, base in pensions.items()],
        carriere, int(deces[:4]), majorations=majorations)
    return {ligne.regime: ligne for ligne in rendue.regimes}


@pytest.mark.exterieure("CNIEG, page « Minimum de retraite »")
def test_l_exemple_de_reversion_de_la_caisse(simulateur):
    """« Un assuré, comptant 17 ans de durée de services », avait 1 000 euros de pension : la réversion est
    de 540 euros avec la « prestation complémentaire de réversion » de 4 %, et le minimum la porte à
    « 1 010,74 euros bruts » en 2026, soit 470,74 euros de plus. Ses neuf mois de 2026 ne passent pas le
    plafond de 2027 : rien ne change ensuite."""
    ligne = _survivant(simulateur, {"ieg": 12000.0})["ieg"]
    assert (ligne.date_effet, ligne.motif) == ("2026-04-01", "minimum")
    assert ligne.prestation_complementaire / 12 == pytest.approx(40.0)
    assert ligne.montant / 12 == pytest.approx(1010.74, abs=0.015)
    assert ligne.montant / 12 - 540 == pytest.approx(470.74, abs=0.015)
    assert ligne.minimum == pytest.approx(ligne.montant)
    assert (ligne.plafond, ligne.ressources_retenues) == (pytest.approx(PLAFOND_2026), 0.0)
    assert (ligne.revisions, ligne.revision_effet) == ((), None)


def test_le_minimum_de_la_reversion_compte_la_majoration_pour_enfants(simulateur):
    """« majoration pour enfants et prestation complémentaire éventuellement comprises » (CNIEG) : la moitié
    de celle de l'agent réduit d'autant ce que le minimum ajoute ; les 4 % se comptent sur la pension."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, majorations={"ieg": 1200.0})["ieg"]
    assert (ligne.majoration, ligne.prestation_complementaire) == (600.0, pytest.approx(480.0))
    assert ligne.montant / 12 == pytest.approx(1010.74, abs=0.015)


def test_sous_quinze_ans_de_services_le_survivant_n_a_que_les_quatre_pour_cent(simulateur):
    ligne = _survivant(simulateur, {"ieg": 12000.0}, metiers=_agent(debut=27.5))["ieg"]
    assert (ligne.motif, ligne.minimum) == ("servie", 0.0)
    assert (ligne.montant, ligne.prestation_complementaire) == (
        pytest.approx(6480.0), pytest.approx(480.0))


@pytest.mark.parametrize("ressources, la_premiere_annee", [
    (PLAFOND_2026, True), (PLAFOND_2026 + 1.0, False)])
def test_les_ressources_de_l_annee_d_avant_ouvrent_et_ferment_les_deux(
        simulateur, ressources, la_premiere_annee):
    """Celles de 2025, au plafond de 2026 : « ne dépassent pas ». Celles de 2026 comptent en plus neuf mois
    de réversion, sans les 4 % ni le minimum, et le passent toujours en 2027."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, ressources=ressources)["ieg"]
    if not la_premiere_annee:
        assert (ligne.montant, ligne.motif) == (6000.0, "servie")
        assert (ligne.prestation_complementaire, ligne.revisions) == (0.0, ())
        return
    assert (ligne.motif, ligne.ressources_retenues) == ("minimum", pytest.approx(ressources))
    (jour, retire), = ligne.revisions
    assert (jour, ligne.montant - retire) == ("2027-01-01", pytest.approx(6000.0))
    assert ligne.ressources_des_revisions == ((jour, pytest.approx(ressources + 4500.0)),)
    assert (ligne.revision_effet, ligne.reduction_de_la_revision) == (jour, retire)


def test_la_reversion_d_une_forte_pension_perd_les_quatre_pour_cent_la_deuxieme_annee(simulateur):
    """La moitié de 60 000 euros passe à elle seule le plafond : pas en 2027, qui lit les neuf mois de 2026,
    mais à partir de 2028."""
    ligne = _survivant(simulateur, {"ieg": 60000.0})["ieg"]
    assert (ligne.montant, ligne.motif) == (pytest.approx(32400.0), "servie")
    assert ligne.revisions == (("2028-01-01", pytest.approx(2400.0)),)
    assert ligne.ressources_des_revisions == (("2028-01-01", pytest.approx(30000.0)),)


def test_les_quatre_pour_cent_comptent_dans_les_ressources_du_minimum(simulateur):
    """L'article 23 écarte de ses ressources le complément et le minimum ; l'article 19, le seul minimum. Avec
    19 300 euros de retraite, la réversion entière laisse le survivant sous le plafond, et le complément
    l'y fait passer : il garde l'un en 2028, et perd l'autre."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, ressources=19300.0)["ieg"]
    assert 19300.0 + 6000.0 < PLAFOND_2027 < 19300.0 + 6480.0
    (jour, retire), = ligne.revisions
    assert (jour, ligne.montant - retire) == ("2028-01-01", pytest.approx(6480.0))
    assert ligne.ressources_des_revisions == ((jour, pytest.approx(19300.0 + 6480.0)),)


def test_le_minimum_se_partage_comme_la_reversion(simulateur):
    """« En cas de partage de la réversion [...], le minimum est versé aux bénéficiaires selon les
    proportions prévues par cet article » : au prorata des mariages."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, ex_conjoints=[
        {"naissance": "1954", "mariage": "1970-06-14", "divorce": "1980-01-10"}])["ieg"]
    assert 0.7 < ligne.part < 0.9
    assert ligne.montant / 12 == pytest.approx(1010.74 * ligne.part, abs=0.015)
    assert ligne.prestation_complementaire == pytest.approx(480.0 * ligne.part)


def test_le_salaire_du_survivant_les_retarde(simulateur):
    """Elle cesse de travailler fin 2027 : ses ressources de 2028, sa seule réversion, les ouvrent en 2029."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, ressources=30000.0, revenus_d_activite=30000.0,
                       fin_d_activite="2028-01-01")["ieg"]
    assert (ligne.montant, ligne.motif, ligne.prestation_complementaire) == (6000.0, "servie", 0.0)
    (jour, retire), = ligne.revisions
    assert (jour, (ligne.montant - retire) / 12) == ("2029-01-01", pytest.approx(1010.74, abs=0.015))


@pytest.mark.parametrize("apport, garde", [(20000.0, True), (50000.0, False)])
def test_le_couple_que_le_survivant_forme_a_son_plafond(simulateur, apport, garde):
    """Pacsé en juin 2026, il garde sa réversion, que le mariage seul suspend ; ses ressources et celles de
    son partenaire se comparent à 1,6 fois le plafond."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, nouvelle_union="pacs",
                       nouvelle_union_depuis="2026-06-01", ressources_du_nouveau_conjoint=apport)["ieg"]
    assert 20000.0 < 1.6 * PLAFOND_2027 < 50000.0
    assert [(jour, round(ligne.montant - retire)) for jour, retire in ligne.revisions] == (
        [] if garde else [("2027-01-01", 6000)])


def test_le_couple_forme_en_decembre_compte_toute_l_annee_civile(simulateur):
    """Elle gagne 40 000 euros par an jusqu'en novembre 2012, et se pacse le 12 décembre : ses ressources
    « appréciées sur l'année civile précédente » sont en 2013 celles de 2012 entière, onze mois de salaire
    compris, et passent 1,6 fois 2 080 fois 9,43 €. Le régime général, lui, ne lirait que les jours d'après
    l'union. Celles de 2013, sa seule réversion, ouvrent les 4 % et le minimum en 2014."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, deces="2010-03-10", ressources=40000.0,
                       revenus_d_activite=40000.0, fin_d_activite="2012-12-01", nouvelle_union="pacs",
                       nouvelle_union_depuis="2012-12-12")["ieg"]
    assert 40000.0 * 11 / 12 > 1.6 * 2080 * 9.43
    assert ligne.montant == 6000.0
    (jour, retire), = ligne.revisions
    assert (jour, (ligne.montant - retire) * 1.021 ** 2 * 1.013 / 12) == (
        "2014-01-01", pytest.approx(_minimum(2014), abs=0.01))


def test_le_couple_forme_au_printemps_2008_se_lit_en_juillet(simulateur):
    """Pacsée en mars 2008, elle vit en couple quand la règle s'ouvre, le 1er juillet : les 50 000 euros de
    son partenaire en 2007 passent 1,6 fois 2 080 fois 8,44 €, et rien ne s'ouvre."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, deces="2005-03-10", nouvelle_union="pacs",
                       nouvelle_union_depuis="2008-03-15", ressources_du_nouveau_conjoint=50000.0)["ieg"]
    assert (ligne.montant, ligne.revisions) == (6000.0, ())


def test_le_plafond_de_mars_2011_s_applique_des_avril(simulateur):
    """Le 1er janvier 2011, le plafond du minimum est encore de 1 820 fois le SMIC de juillet 2010, 8,86 € ; à
    compter du 21 mars, de 2 080 fois celui de janvier, 9 €. Avec 10 000 euros de retraite, sa réversion et ses
    4 % de 2010, le survivant de 2009 perd le minimum en janvier, et le retrouve à la mensualité d'avril."""
    ligne = _survivant(simulateur, {"ieg": 12000.0}, deces="2009-03-10", ressources=10000.0)["ieg"]
    en_euros_de_2009 = 1.009 * 1.021
    assert 1820 * 8.86 / en_euros_de_2009 < 10000.0 + 6480.0 < 2080 * 9.0 / en_euros_de_2009
    assert ligne.montant == pytest.approx(9600.0 * 1.004)
    assert [(jour, ligne.montant - retire) for jour, retire in ligne.revisions] == [
        ("2011-01-01", pytest.approx(6480.0)), ("2011-04-01", pytest.approx(9600.0 * 1.004))]


def test_le_remariage_les_arrete_avec_la_reversion(simulateur):
    """Mariée en juin 2027, elle perd sa réversion au mois suivant : rien ne se revoit après."""
    ligne = _survivant(simulateur, {"ieg": 60000.0}, nouvelle_union="mariage",
                       nouvelle_union_depuis="2027-06-12")["ieg"]
    assert (ligne.fin, ligne.revisions) == ("2027-07-01", ())


def test_une_reversion_d_avant_juillet_2008_les_recoit_a_cette_date(simulateur):
    """« Les pensions de réversion servies à compter du 1er juillet 2008 » : celle de 1999 aussi, qui valait
    la moitié de la pension. Les 800 euros de 2008 se lisent en euros de 1999, la pension ayant suivi les
    revalorisations du régime général, de janvier 2000 à septembre 2008."""
    ligne = _survivant(simulateur, {"ieg": 6000.0}, deces="1999-05-10")["ieg"]
    assert (ligne.version, ligne.montant, ligne.motif) == ("veuves_1946", 3000.0, "servie")
    revalorisation = prod([1.005, 1.022, 1.022, 1.015, 1.017, 1.02, 1.018, 1.018, 1.011, 1.008])
    (jour, retire), = ligne.revisions
    assert jour == "2008-07-01"
    assert ligne.montant - retire == pytest.approx(9600.0 / revalorisation)
    # Les 4 %, 240 euros, y sont : rien n'en était servi avant.
    assert ligne.prestation_complementaire == 0.0


def test_la_reversion_du_regime_general_lit_celle_de_la_branche_ce_jour_la(simulateur):
    """Avec 4 800 euros de réversion complémentaire, qui comptent pour la branche et non pour le régime
    général, le survivant de mars 2015 perd les 4 % en 2017. Quand sa retraite de 600 euros par an commence,
    en juillet 2018, le régime général revoit la sienne : le plafond de 2018, 2 080 fois 9,88 €, moins cette
    retraite et la moitié de la pension de la branche, sans les 4 % qu'elle ne sert plus."""
    lignes = _survivant(simulateur, {"ieg": 36000.0, "regime_general": 10000.0, "arrco": 8000.0},
                        deces="2015-03-10", naissance="1956-06-15", ressources=600.0, retraite="2018-07-01")
    ieg, general = lignes["ieg"], lignes["regime_general"]
    assert (ieg.montant, lignes["arrco"].montant) == (pytest.approx(18000.0 + 1440.0), 4800.0)
    assert ieg.revisions == (("2017-01-01", pytest.approx(1440.0)),)
    assert general.montant == pytest.approx(2080 * 9.61 - 19440.0)
    assert general.montant - general.reduction_de_la_revision == pytest.approx(
        2080 * 9.88 / 1.008 - 600.0 - 18000.0)


@pytest.mark.parametrize("deces, porte", [
    ("2018-05-10", False), ("2020-06-10", False), ("2020-07-10", True), ("2021-05-10", True)])
def test_les_services_de_l_agent_s_arretent_a_son_deces(simulateur, deces, porte):
    """Entré en juillet 2005, il déclare plus de seize ans dans la branche : mort en juin 2020, il en a fait
    quatorze et onze mois, et son conjoint n'a pas le minimum ; mort en juillet, quinze, et il l'a."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1980, mois_naissance=1, jour_naissance=15, sexe="H", metiers=_agent(debut=25.5),
        age_liquidation=62.0, macro=simulateur.macro, deces=deces,
        conjoint={"naissance": "1981-06-15", "sexe": "F", "mariage": "2005-06-14"})
    echeancier = facade.Echeancier(simulateur)
    echeancier.parcourir(carriere)
    ligne = next(r for r in echeancier.reversion.regimes if r.regime == "ieg")
    assert (ligne.minimum > 0, ligne.motif) == ((True, "minimum") if porte else (False, "servie"))
    assert ligne.prestation_complementaire == pytest.approx(0.04 * ligne.base)


def test_la_reversion_ne_se_compte_pas_sur_le_minimum_de_l_agent(simulateur):
    """L'assuré de l'exemple, servi au minimum, meurt en 2020 : son conjoint reverse la moitié de la pension
    calculée, un peu plus de 600 € par mois, et reçoit son propre minimum, le même."""
    metiers = _agent()
    carriere = Carriere.depuis_parcours(
        annee_naissance=1953, mois_naissance=1, jour_naissance=15, sexe="H", metiers=metiers,
        age_liquidation=62.0, macro=simulateur.macro, deces="2020-05-10", invalidite=SEDENTAIRE,
        conjoint={"naissance": "1955-06-15", "sexe": "F", "mariage": "1980-06-14"})
    echeancier = facade.Echeancier(simulateur)
    echeancier.parcourir(carriere)
    ligne, = [r for r in echeancier.reversion.regimes if r.regime == "ieg"]
    assert 600 < ligne.base / 12 < 720
    assert ligne.montant / 12 == pytest.approx(_minimum(2020), abs=0.01)
