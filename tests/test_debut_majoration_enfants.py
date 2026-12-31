"""Le jour où la majoration pour enfants commence (fiche
``majoration_enfants_debut``, action 193).

Le code des pensions ne la sert pas au départ à qui élève encore ses enfants :
« Le bénéfice de la majoration est accordé : Soit au moment où l'enfant atteint
l'âge de seize ans ; Soit au moment où, postérieurement à l'âge de seize ans, il
remplit la condition visée au paragraphe III ci-dessus » (L. 18, IV,
LEGIARTI000006362713 à LEGIARTI000047453210) ; le Service des retraites de l'État
le dit de chaque enfant : « La majoration est accordée lorsque le troisième
enfant, élevé pendant au moins neuf années, a atteint l'âge de 16 ans [...]. De
même, les suppléments de 5 % par enfant, à partir du quatrième, sont dus lorsque
l'enfant concerné a atteint l'âge de 16 ans » (« La majoration pour enfants »,
janvier 2024). Les règlements de la CNRACL (décret n° 2003-1306, article 24), des
ouvriers de l'État (décret n° 2004-1056, article 20), de l'Opéra (décret
n° 68-382, article 18), de la Comédie-Française (décret n° 68-960, article 16),
de la Banque de France (décret n° 2007-262, annexe, article 35, III) et des
députés (règlement de 2018, article 25, 4) l'écrivent aussi ; celui des clercs de
notaires accorde la majoration « aux retraités dont les enfants atteignent seize
ans après la liquidation de leur pension » (décret n° 90-1215, article 94) ; la
SEITA et le statut des électriciens et gaziers de 1946 majorent la pension de qui
a élevé ses enfants « jusqu'à l'âge de seize ans ».

Depuis juillet 2008, les industries électriques et gazières comptent l'enfant
élevé neuf ans : « Le droit est ouvert le 1er jour du mois qui suit la date à
laquelle l'ensemble des conditions exigées est réalisé » (circulaire de la CNIEG
n° 2024/02, § 4).

Le régime général, les mines et la complémentaire comptent l'enfant dès sa
naissance (« ayant eu au moins trois enfants », décret n° 46-2769, article 139).

Le modèle servait la majoration entière dès le départ.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle import chronologie
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.types_du_pont.droit import AvantageApplique

from facade import Carriere, Simulateur, commun, faire_vivre

FICHE = "majoration_enfants_debut"

#: Trois enfants, dont le dernier a seize ans le 20 septembre 2024.
TROIS = ("1995-03-10", "1998-07-02", "2008-09-20")


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _partir(simulateur: Simulateur, statut: str, naissance: int, entree: float, depart: float,
            enfants: tuple[str, ...] = (), **faits):
    """Le père né le 15 janvier de cette année, ses enfants nés à ces jours, et son
    scénario 1."""
    faits.setdefault("nombre_enfants", len(enfants))
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
        metiers=faits.pop("metiers", [Metier(statut, entree, 1.0)]), age_liquidation=depart,
        macro=simulateur.macro, naissances_enfants=enfants, **faits)
    return carriere, simulateur.scenario_actuel.calculer(carriere)


def _majoration(resultat):
    return next((a for a in resultat.avantages_appliques if a.code == "majoration_enfants"), None)


def _taux_servi(simulateur, carriere, resultat, annee: int) -> float:
    """La majoration servie au 31 décembre de cette année, en part des pensions
    servies ce jour-là."""
    vivante = faire_vivre(simulateur, carriere, resultat, annee)
    return vivante.majoration_servie / sum(r.aujourd_hui for r in vivante.regimes
                                           if not r.hors_repartition)


@pytest.mark.parametrize("statut, naissance, entree, depart", [
    ("fonctionnaire_etat", 1960, 22, 62),
    ("fonctionnaire_territorial_hospitalier", 1960, 22, 62),
    ("ouvrier_etat", 1960, 22, 62),
    # Le sous-officier parti à quarante ans, en février 2020.
    ("militaire", 1980, 20, 40),
    ("personnel_opera", 1960, 22, 62),
    ("personnel_comedie_francaise", 1960, 22, 62),
    ("parlementaire", 1960, 40, 62),
    ("membre_cese", 1960, 40, 62),
    ("agent_statutaire_canssm", 1960, 22, 62),
])
def test_la_majoration_attend_les_seize_ans_du_troisieme_enfant(
        simulateur, statut, naissance, entree, depart):
    """Rien au départ ni à la fin de 2023 ; dix pour cent depuis le 20 septembre
    2024."""
    carriere, resultat = _partir(simulateur, statut, naissance, entree, depart, TROIS)
    majoration = _majoration(resultat)
    assert majoration is not None and majoration.montant == 0.0
    assert majoration.par_regime == ()
    assert _taux_servi(simulateur, carriere, resultat, 2023) == 0.0
    assert _taux_servi(simulateur, carriere, resultat, 2024) == pytest.approx(0.10, abs=1e-9)
    assert _taux_servi(simulateur, carriere, resultat, 2026) == pytest.approx(0.10, abs=1e-9)
    assert "dès septembre 2024, " in majoration.detail, majoration.detail
    assert "en euros du départ, l'enfant ne comptant qu'à ses 16 ans" in majoration.detail


@pytest.mark.parametrize("troisieme, debut", [
    ("2008-09-20", "2024-10-01"),
    # Les seize ans de décembre : rien en 2024.
    ("2008-12-10", "2025-01-01"),
])
def test_le_clerc_de_notaire_attend_le_mois_qui_suit_les_seize_ans(simulateur, troisieme, debut):
    """« Elle prend effet au premier jour du mois suivant la date à laquelle les
    conditions sont remplies » (décret n° 90-1215, article 94)."""
    carriere, resultat = _partir(simulateur, "clerc_de_notaire", 1960, 22, 62,
                                 (*TROIS[:2], troisieme))
    majoration = _majoration(resultat)
    assert majoration.montant == 0.0
    assert [jour for jour, _ in majoration.a_venir][1:] == [debut]
    annee = int(debut[:4])
    assert _taux_servi(simulateur, carriere, resultat, annee - 1) == 0.0
    assert _taux_servi(simulateur, carriere, resultat, annee) == pytest.approx(0.10, abs=1e-9)


@pytest.mark.parametrize("statut, regime, naissance", [
    # « Pour les titulaires ayant élevé au moins trois enfants jusqu'à l'âge de seize
    # ans » (décret n° 62-766, article 118).
    ("agent_seita", "seita", 1935),
    # « pour tout agent ayant élevé trois enfants jusqu'à l'âge de seize ans »
    # (règlement de la chambre, titre A, article 6).
    ("agent_cci_paris", "cci_paris", 1935),
    # Loi du 22 juillet 1922, article 12, 4°.
    ("agent_chemins_fer_secondaires", "chemins_fer_secondaires", 1925),
])
def test_les_regimes_fermes_attendent_aussi_les_seize_ans(simulateur, statut, regime, naissance):
    """Le troisième enfant, né le 20 septembre 1984, a seize ans après le départ."""
    _, resultat = _partir(simulateur, statut, naissance, 20, 62,
                          ("1965-03-10", "1968-07-02", "1984-09-20"))
    majoration = _majoration(resultat)
    assert regime in {p.regime for p in resultat.pensions_par_regime if p.montant > 0}
    assert regime not in dict(majoration.par_regime)
    [(depuis, parts)] = majoration.a_venir[1:]
    assert depuis == "2000-09-20"
    assert regime in dict(parts)


def test_la_banque_de_france_attend_aussi_les_seize_ans(simulateur):
    """8,5 % pour trois enfants (article 35, IV), « ultérieurement, au moment où
    l'enfant atteint l'âge de seize ans » (III)."""
    carriere, resultat = _partir(simulateur, "agent_banque_de_france", 1960, 22, 62, TROIS)
    assert _majoration(resultat).montant == 0.0
    assert _taux_servi(simulateur, carriere, resultat, 2023) == 0.0
    assert _taux_servi(simulateur, carriere, resultat, 2024) == pytest.approx(0.085, abs=1e-9)


def test_chaque_enfant_de_plus_compte_a_ses_seize_ans(simulateur):
    """Trois enfants de plus de seize ans au départ, en février 2022 : dix pour cent ;
    cinq de plus pour le quatrième, qui les a en mars 2023, et pour le cinquième, en
    septembre 2024."""
    enfants = ("1990-01-01", "1992-01-01", "1995-01-01", "2007-03-04", "2008-09-20")
    carriere, resultat = _partir(simulateur, "fonctionnaire_etat", 1960, 22, 62, enfants)
    majoration = _majoration(resultat)
    pension = resultat.pensions_par_regime[0]
    assert pension.regime == "fonction_publique_etat"
    assert majoration.montant == pytest.approx(0.10 * pension.montant, abs=0.01)
    assert dict(majoration.par_regime) == {
        "fonction_publique_etat": pytest.approx(0.10 * pension.montant, abs=0.01)}
    for annee, taux in ((2022, 0.10), (2023, 0.15), (2024, 0.20), (2026, 0.20)):
        assert _taux_servi(simulateur, carriere, resultat, annee) == pytest.approx(
            taux, abs=1e-9), annee


def test_l_enfant_qui_a_seize_ans_le_jour_du_depart_compte(simulateur):
    """Le jour même de ses seize ans, le 1er février 2022 ; pas le lendemain."""
    for troisieme, au_depart in (("2006-02-01", 0.10), ("2006-02-02", 0.0)):
        _, resultat = _partir(simulateur, "fonctionnaire_etat", 1960, 22, 62,
                              (*TROIS[:2], troisieme))
        pension = resultat.pensions_par_regime[0]
        assert _majoration(resultat).montant == pytest.approx(
            au_depart * pension.montant, abs=0.01), troisieme


def test_les_naissances_presumees_donnent_les_seize_ans(simulateur):
    """Sans date déclarée, les trois enfants sont nés à l'âge que le vocabulaire présume,
    trente ans : le sous-officier né en janvier 1978 et parti à quarante-deux ans reçoit
    la majoration à quarante-six ans, en janvier 2024."""
    carriere, resultat = _partir(simulateur, "militaire", 1978, 20, 42, nombre_enfants=3)
    seize_ans = 1978 + chronologie.valeur("naissance_des_enfants") + 16
    assert _majoration(resultat).montant == 0.0
    assert _taux_servi(simulateur, carriere, resultat, seize_ans - 1) == 0.0
    assert _taux_servi(simulateur, carriere, resultat, seize_ans) == pytest.approx(0.10, abs=1e-9)


@pytest.mark.parametrize("naissance, depart, troisieme, debut", [
    # Depuis juillet 2008, neuf ans, au 1er du mois suivant : l'enfant né le 10
    # décembre 2015 les a le 10 décembre 2024, et la majoration commence en janvier.
    (1960, 60, "2015-12-10", "2025-01-01"),
    # Né un 1er du mois, il les a ce jour-là, et le droit s'ouvre au mois suivant.
    (1960, 60, "2015-11-01", "2024-12-01"),
    # Sous le statut de 1946, l'enfant élevé « jusqu'à l'âge de seize ans ».
    (1948, 58, "1995-04-07", "2011-04-07"),
])
def test_l_electricien_compte_l_enfant_eleve_neuf_ans_depuis_2008(
        simulateur, naissance, depart, troisieme, debut):
    carriere, resultat = _partir(simulateur, "agent_ieg", naissance, 25, depart,
                                 ("1980-01-01", "1982-01-01", troisieme))
    majoration = _majoration(resultat)
    assert majoration.montant == 0.0
    assert [jour for jour, _ in majoration.a_venir][1:] == [debut]
    annee = int(debut[:4])
    assert _taux_servi(simulateur, carriere, resultat, annee - 1) == 0.0
    assert _taux_servi(simulateur, carriere, resultat, annee) == pytest.approx(0.10, abs=1e-9)


def test_l_enfant_invalide_reconnu_apres_le_depart_donne_sa_part_le_mois_suivant(simulateur):
    """Aux industries électriques et gazières, l'enfant invalide à 80 % avant ses vingt
    ans compte pour deux : deux enfants élevés n'ouvrent rien, l'invalidité du second,
    reconnue le 12 mai 2023, les dix pour cent de trois, au 1er juin."""
    carriere, resultat = _partir(
        simulateur, "agent_ieg", 1960, 25, 60, ("1990-01-01", "2006-04-01"),
        enfants_invalides=[{"enfant": 2, "depuis": "2023-05-12"}])
    majoration = _majoration(resultat)
    assert majoration.montant == 0.0
    assert [jour for jour, _ in majoration.a_venir][1:] == ["2023-06-01"]
    assert _taux_servi(simulateur, carriere, resultat, 2022) == 0.0
    assert _taux_servi(simulateur, carriere, resultat, 2023) == pytest.approx(0.10, abs=1e-9)


def test_le_plafond_borne_chaque_etape(simulateur):
    """Le fonctionnaire né en 1950 qui part avec ses 162 trimestres de services a 75 % de
    son traitement : sept enfants de plus de seize ans lui donnent 30 % de plus, soit
    97,5 % du traitement ; le huitième, à ses seize ans, 35 %, que le plafond arrête à
    100 % (L. 18, V) : un tiers de la pension."""
    ages = tuple(f"{annee}-01-01" for annee in range(1985, 1992))
    carriere, resultat = _partir(simulateur, "fonctionnaire_etat", 1950, 21.5, 62,
                                 (*ages, "2000-06-15"))
    assert _taux_servi(simulateur, carriere, resultat, 2015) == pytest.approx(0.30, abs=1e-6)
    assert _taux_servi(simulateur, carriere, resultat, 2016) == pytest.approx(1 / 3, abs=1e-6)


@pytest.mark.parametrize("statut, regime", [
    ("salarie_prive_non_cadre", "regime_general"),
    ("mineur", "mines"),
])
def test_ailleurs_l_enfant_compte_des_sa_naissance(simulateur, statut, regime):
    """« majorées d'un dixième pour tout bénéficiaire [...] ayant eu au moins trois
    enfants » (décret n° 46-2769, article 139 ; code de la sécurité sociale, L. 351-12)."""
    carriere, resultat = _partir(simulateur, statut, 1960, 22, 62, TROIS)
    majoration = _majoration(resultat)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == regime)
    assert dict(majoration.par_regime)[regime] == pytest.approx(0.10 * pension.montant, abs=0.01)
    assert majoration.a_venir == ()


def test_la_reversion_lit_la_majoration_entiere(simulateur):
    """« la moitié de la majoration [...] obtenue ou qu'il aurait pu obtenir » (L. 38) :
    les parts que la réversion lit comptent les trois enfants."""
    _, resultat = _partir(simulateur, "fonctionnaire_etat", 1960, 22, 62, TROIS)
    pension = resultat.pensions_par_regime[0]
    assert commun.parts_de_la_majoration(resultat.avantages_appliques) == []
    assert dict(commun.parts_de_la_majoration(
        resultat.avantages_appliques, a_charge=False)) == {
            "fonction_publique_etat": pytest.approx(0.10 * pension.montant, abs=0.01)}
    assert dict(commun.parts_de_la_majoration(
        resultat.avantages_appliques, "2024-09-20")) == {
            "fonction_publique_etat": pytest.approx(0.10 * pension.montant, abs=0.01)}


def test_au_meme_depart_chaque_regime_garde_ses_etapes(simulateur):
    """Le fonctionnaire passé au privé à quarante-cinq ans prend ses deux pensions
    ensemble : ses trois enfants majorent celle de l'État en septembre 2024, celle du
    régime général dès le départ."""
    carriere, resultat = _partir(
        simulateur, "", 1960, 22, 64, TROIS,
        metiers=[Metier("fonctionnaire_etat", 22, 1.0),
                 Metier("salarie_prive_non_cadre", 45, 1.0)])
    parts = dict(_majoration(resultat).par_regime)
    assert "fonction_publique_etat" not in parts and parts["regime_general"] > 0
    vivante = faire_vivre(simulateur, carriere, resultat, 2025)
    servies = {r.regime: r.aujourd_hui for r in vivante.regimes}
    attendue = 0.10 * (servies["fonction_publique_etat"] + servies["regime_general"])
    complementaire = sum(part for code, part in parts.items() if code.startswith("a"))
    assert vivante.majoration_servie == pytest.approx(attendue + complementaire, rel=2e-3)


def _militaire_puis_salarie(simulateur, naissance, depart, enfants):
    """Le militaire de vingt à quarante ans, dont la pension commence alors, puis
    salarié jusqu'à ce départ."""
    return _partir(simulateur, "", naissance, 20, depart, enfants,
                   metiers=[Metier("militaire", 20, 1.0),
                            Metier("salarie_prive_non_cadre", 40, 1.0)])


def test_la_majoration_commencee_avant_le_second_depart_y_est_servie(simulateur):
    """Sa pension militaire commence en janvier 2010, celle du privé en février 2034 :
    le troisième enfant, qui a eu seize ans en septembre 2019, majore les deux au
    second départ, et la première depuis 2019."""
    carriere, resultat = _militaire_puis_salarie(
        simulateur, 1970, 64, ("1998-03-10", "2000-07-02", "2003-09-20"))
    assert [d.date_effet for d in resultat.departs] == ["2010-01-01", "2034-02-01"]
    pensions = {p.regime: p.montant for p in resultat.pensions_par_regime}
    majoration = _majoration(resultat)
    parts = dict(majoration.par_regime)
    for regime in ("fonction_publique_etat", "regime_general"):
        assert parts[regime] == pytest.approx(0.10 * pensions[regime], abs=0.01), regime
    assert majoration.montant == pytest.approx(sum(parts.values()), abs=0.01)
    assert resultat.pension_annuelle == pytest.approx(
        sum(pensions.values()) + majoration.montant, abs=0.01)
    assert "depuis septembre 2019" in majoration.detail, majoration.detail
    assert "rien au départ" not in majoration.detail and "dès" not in majoration.detail
    for annee, taux in ((2018, 0.0), (2019, 0.10), (2026, 0.10)):
        assert _taux_servi(simulateur, carriere, resultat, annee) == pytest.approx(
            taux, abs=1e-9), annee


def test_l_etape_qui_suit_le_second_depart_dit_toute_la_majoration(simulateur):
    """Le troisième enfant a seize ans en septembre 2024, après le second départ, en
    février 2022 : le régime général et la complémentaire majorent dès ce départ, la
    pension militaire depuis lors. Le détail dit la majoration entière, en euros de
    ce départ."""
    carriere, resultat = _militaire_puis_salarie(simulateur, 1960, 62, TROIS)
    assert len(resultat.departs) == 2
    majoration = _majoration(resultat)
    pensions = {p.regime: p.montant for p in resultat.pensions_par_regime}
    assert "fonction_publique_etat" not in dict(majoration.par_regime)
    entiere = majoration.montant + 0.10 * pensions["fonction_publique_etat"]
    assert f"dès septembre 2024, {entiere:,.2f} € par an en euros du départ" \
        in majoration.detail, majoration.detail
    assert "rien au départ" not in majoration.detail
    # Un an plus tard, la part de chaque régime a suivi sa pension.
    vivante = faire_vivre(simulateur, carriere, resultat, 2025)
    menees = {r.regime: r.aujourd_hui / pensions[r.regime] for r in vivante.regimes
              if r.aujourd_hui}
    attendue = sum(part * menees[regime] for regime, part in (
        *majoration.par_regime,
        ("fonction_publique_etat", 0.10 * pensions["fonction_publique_etat"])))
    assert vivante.majoration_servie == pytest.approx(attendue, abs=0.01)


def test_decembre_2019_lit_la_majoration_de_ce_mois(simulateur):
    """Le troisième enfant a seize ans en mars 2021, entre les deux départs : en
    décembre 2019, la pension militaire était seule, sans majoration, et la tranche de
    la revalorisation de 2020 se lit sur elle."""
    carriere, resultat = _militaire_puis_salarie(
        simulateur, 1960, 62, (*TROIS[:2], "2005-03-10"))
    [militaire] = [r for r in faire_vivre(simulateur, carriere, resultat, 2019).regimes
                   if r.regime == "fonction_publique_etat"]
    vivante = faire_vivre(simulateur, carriere, resultat, 2022)
    assert vivante.mensuel_decembre_2019 == pytest.approx(militaire.aujourd_hui / 12, abs=0.01)


def test_une_part_finie_avant_le_depart_declare_n_en_sort_pas_deux_fois():
    """Les parts se lisent au départ déclaré (`lue_au`), où l'enfant à charge ne l'est
    plus et où celui qui attendait compte : ni la réversion ni une échéance n'y
    retirent ou n'y ajoutent rien."""
    avantage = AvantageApplique(
        "majoration_enfants", "Majoration pour enfants", 300.0,
        par_regime=(("arrco", 100.0), ("fonction_publique_etat", 200.0)), lue_au="2022-02-01",
        a_charge=(("2010-02-01", (("arrco", 50.0),)), ("2015-07-01", ())),
        a_venir=(("2010-02-01", ()), ("2019-09-20", (("fonction_publique_etat", 200.0),))))
    parts = {"arrco": 100.0, "fonction_publique_etat": 200.0}
    assert dict(commun.parts_de_la_majoration([avantage], a_charge=False)) == parts
    assert dict(commun.parts_de_la_majoration([avantage], "2024-12-31")) == parts
    avant = {}
    for regime, part in commun.parts_de_la_majoration([avantage], "2012-12-31"):
        avant[regime] = avant.get(regime, 0.0) + part
    assert avant == {"arrco": 150.0, "fonction_publique_etat": 0.0}


def _au_minimum(simulateur, *metiers):
    """Le salarié à 0,3 fois le salaire moyen une partie de sa vie, fonctionnaire l'autre,
    parti en février 2022 avec le minimum contributif que le plafond de tous ses régimes
    réduit ; son troisième enfant a seize ans le 20 septembre 2024."""
    return _partir(simulateur, "", 1960, 20, 62, ("2001-03-10", "2003-07-02", "2008-09-20"),
                   metiers=[Metier(*metier) for metier in metiers])


def _general(simulateur, carriere, resultat, annee):
    """La pension du régime général à la fin de cette année."""
    [general] = [r for r in faire_vivre(simulateur, carriere, resultat, annee).regimes
                 if r.regime == "regime_general"]
    return general


def test_la_majoration_qui_commence_revise_le_minimum_contributif(simulateur):
    """« Elle est révisée lorsque le montant des avantages personnels de retraite a
    varié » (code de la sécurité sociale, R. 173-8). Au départ, le total des pensions
    est au plafond, 14 890,56 € par an en 2022, dont 1 019,62 € de minimum et sa
    majoration de 10 %. En septembre 2024, la pension de l'État gagne 828,22 € : le
    minimum tombe à (1 121,58 - 828,22) / 1,1 = 266,69 €, et le total ne bouge pas.
    La majoration exceptionnelle de 2023, sous le plafond de 1 352,23 € par mois,
    revalorisé de 5,3 % en janvier 2024, se mesure à ce même total : 1 423,90 - 1 369,63."""
    carriere, resultat = _au_minimum(
        simulateur, ("fonctionnaire_etat", 20, 1.0), ("salarie_prive_non_cadre", 35, 0.3))
    [minimum] = [a for a in resultat.avantages_appliques if a.code == "minimum_contributif"]
    assert resultat.pension_annuelle == pytest.approx(14890.56, abs=0.01)
    assert minimum.montant == pytest.approx(1019.62, abs=0.01)
    avant, apres = (_general(simulateur, carriere, resultat, annee) for annee in (2023, 2024))
    assert avant.revision == 0.0
    assert apres.revision == pytest.approx((1019.62 - 266.69) * 1.1 * apres.coefficient, abs=0.01)
    assert apres.majoration / 12 == pytest.approx(54.27, abs=0.02)


def test_la_majoration_qui_commence_revise_celle_de_septembre_2023(simulateur):
    """« La majoration [...] est révisée lorsque le montant des avantages personnels de
    retraite a varié » (décret n° 2023-754, article 3) : la pension de l'État gagne
    938,46 € par an, plus que les 274,76 € du minimum contributif et de sa majoration ;
    il cesse, et le total passe le plafond où la majoration exceptionnelle s'arrêtait."""
    carriere, resultat = _au_minimum(
        simulateur, ("salarie_prive_non_cadre", 20, 0.3), ("fonctionnaire_etat", 51, 1.0))
    avant, apres = (_general(simulateur, carriere, resultat, annee) for annee in (2023, 2024))
    assert avant.revision == 0.0 and avant.majoration > 0.0
    assert apres.revision == pytest.approx(274.76 * apres.coefficient, abs=0.01)
    assert apres.majoration == 0.0


def _exploitant(simulateur, naissance: int, depart: float, troisieme: str, *metiers):
    """L'exploitant agricole qui a d'abord cotisé à un régime où l'enfant attend son âge :
    sa carrière et son scénario 1. Ses deux aînés l'ont au départ."""
    return _partir(simulateur, "", naissance, 20, depart, ("1995-03-10", "1998-07-02", troisieme),
                   metiers=[Metier(*metier) for metier in metiers])


def _servi(simulateur, carriere, resultat, annee: int):
    """Tout ce qu'il touche par an à la fin de cette année, et ce que chaque régime sert."""
    vivante = faire_vivre(simulateur, carriere, resultat, annee)
    pensions = {r.regime: r for r in vivante.regimes}
    return sum(r.aujourd_hui for r in vivante.regimes) + vivante.majoration_servie, pensions


def test_la_majoration_qui_commence_revise_celle_de_l_exploitant_agricole(simulateur):
    """« Toute modification [...] du montant des ressources donne lieu à une révision de la
    majoration de pension », « à compter du premier jour du mois suivant », et les
    ressources comptent les « majorations pour enfants rattachées à ces pensions » (code
    rural, D. 732-114). Le troisième enfant a seize ans le 20 juin 2025 : la CRPCEN majore sa
    pension en juillet, et en août la pension majorée de référence cède ce qui passe son
    plafond, 12 732,96 € en septembre 2023, qui suit le SMIC (D. 732-113, II), de 11,52 € à
    11,88 € l'heure.

    Le complément différentiel, qui se calcule après elle, n'y compte pas, et se révise à
    son tour (D. 732-166-5-2) : au départ, le plafond des seules pensions agricoles le
    tenait à 2 128 points (D. 732-166-5) ; elles ont baissé, et il va jusqu'à sa formule,
    (85 % de 1 820 SMIC nets de 9,1302 € - 10 513,61 €) x 101/166, moins les 3 048 points
    de sa carrière à 0,3835 € : 2 681 points."""
    carriere, resultat = _exploitant(simulateur, 1957, 67, "2009-06-20",
                                     ("clerc_de_notaire", 20, 0.4), ("exploitant_agricole", 38, 0.18))
    [complement] = [a.montant for a in resultat.avantages_appliques
                    if a.code == "complement_differentiel_rco"]
    assert complement == pytest.approx(2128 * 0.3835, abs=0.01)
    assert _servi(simulateur, carriere, resultat, 2024)[1]["msa_non_salaries"].pmr == 0.0
    total, pensions = _servi(simulateur, carriere, resultat, 2025)
    rco = pensions["msa_rco"]
    assert pensions["msa_non_salaries"].pmr < 0.0
    assert -rco.revision == pytest.approx((2681 - 2128) * 0.3835 * rco.coefficient, abs=0.01)
    assert total - 2681 * 0.3835 * rco.coefficient == pytest.approx(
        12732.96 * 11.88 / 11.52, abs=0.5)


def test_la_majoration_qui_commence_revise_le_complement_de_l_exploitant(simulateur):
    """« Le complément différentiel est révisé lorsque le montant des pensions de retraite de
    droit propre a varié [...]. Cette révision prend effet à compter du premier jour du mois
    suivant », et son plafond est « celui en vigueur lors de l'entrée en jouissance [...],
    revalorisé » comme les pensions (code rural, D. 732-166-5-2) : en 2023, 85 % de 1 820 SMIC
    nets agricoles de 8,8323 € ; 5,3 % de plus en janvier 2024, 2,2 % en janvier 2025. Le
    troisième enfant de l'électricien a neuf ans le 20 juin 2025 : sa majoration commence en
    juillet, et en août le total des pensions revient au plafond, à la moitié d'un point
    près. Il touche alors ce que touche celui dont le troisième enfant comptait au départ.
    Quatorze ans de services : le minimum de pension de la branche en demande quinze."""
    metiers = (("agent_ieg", 20, 0.5), ("exploitant_agricole", 34, 0.2))
    carriere, resultat = _exploitant(simulateur, 1961, 62, "2016-06-20", *metiers)
    jumeau = _exploitant(simulateur, 1961, 62, "2002-06-20", *metiers)
    assert _servi(simulateur, carriere, resultat, 2024)[1]["msa_rco"].revision == 0.0
    total, pensions = _servi(simulateur, carriere, resultat, 2025)
    assert pensions["msa_rco"].revision > 500.0
    assert total == pytest.approx(0.85 * 1820 * 8.8323 * 1.053 * 1.022, abs=0.25)
    assert total == pytest.approx(_servi(simulateur, *jumeau, 2025)[0], abs=0.5)


def test_le_complement_revise_ne_compte_pas_la_pension_versee_en_capital(simulateur):
    """Le plafond du complément différentiel porte sur les pensions « servies à l'assuré »
    (code rural, L. 732-63, V) : la complémentaire du privé, 81,76 € par an et 10 % pour les
    enfants, qu'un versement unique a remplacée au départ, n'en est pas une. Le troisième
    enfant du gazier a neuf ans en juin 2024 : en 2025, ses autres pensions sont revenues, à
    un demi-point près, au plafond que le relèvement de septembre 2023 leur a donné, 85 % de
    1 820 SMIC nets de 9,0282 €, 5,3 % de plus en janvier 2024 et 2,2 % en janvier 2025."""
    carriere, resultat = _exploitant(
        simulateur, 1956, 67, "2015-06-20", ("agent_ieg", 28, 0.6),
        ("salarie_prive_non_cadre", 41, 0.5), ("exploitant_agricole", 42, 0.2))
    [capital] = [p for p in resultat.pensions_par_regime if p.capital is not None]
    assert (capital.regime, capital.montant) == ("arrco", pytest.approx(81.76, abs=0.01))
    total, pensions = _servi(simulateur, carriere, resultat, 2025)
    assert pensions["msa_rco"].relevement > 0.0 and pensions["msa_rco"].revision > 0.0
    assert total - pensions["arrco"].aujourd_hui * 1.1 == pytest.approx(
        0.85 * 1820 * 9.0282 * 1.053 * 1.022, abs=0.25)


def test_l_enfant_qui_atteint_son_age_dans_le_mois_du_depart_revise_le_complement(simulateur):
    """Le jour compte, et non le mois : la Banque de France majore la pension du jour des
    seize ans, le 10 février 2024, quand le départ est du 1er. Les pensions ont varié depuis
    le calcul du complément différentiel : il se révise en mars (code rural, D. 732-166-5-2),
    et le total revient à 85 % de 1 820 SMIC nets agricoles de 9,1302 €, à la moitié d'un
    point près."""
    metiers = (("agent_banque_de_france", 20, 0.4), ("exploitant_agricole", 26, 0.22))
    carriere, resultat = _exploitant(simulateur, 1960, 64, "2008-02-10", *metiers)
    [(depart, _), (commence, _)] = _majoration(resultat).a_venir
    assert (depart, commence) == ("2024-02-01", "2024-02-10")
    total, pensions = _servi(simulateur, carriere, resultat, 2024)
    assert pensions["msa_rco"].revision > 0.0
    assert total == pytest.approx(0.85 * 1820 * 9.1302, abs=0.25)
