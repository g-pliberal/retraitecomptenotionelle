"""Les points des libéraux invalides, ou malades plus de six mois (action 193).

Leurs années sans exercice comptaient à la durée d'assurance, mais ne donnaient
aucun point. Chaque nombre attendu vient du texte :

- à la retraite de base des libéraux, « Sont exonérées du paiement des
  cotisations les personnes reconnues atteintes d'une incapacité d'exercice de
  leur profession pour plus de six mois » (L. 642-3 ; décret n° 49-456, article
  16, depuis 1949), et l'année exonérée vaut 400 points depuis 2004 (D. 643-1) ;
  l'invalide « bénéficie des mêmes droits » (statuts de la CNAVPL, article 36).
  Les trimestres d'avant 2004 valent cent points (loi n° 2003-775, article 96) ;
  ceux qu'une exonération couvre sont de l'assurance à une pension prise depuis
  1983 (décret n° 83-677, article 6 ter, 2° ; R. 643-12, 2°), et non de juillet
  1978 à 1982, où la majoration va « par trimestre de cotisation versé » ;
- à la complémentaire des médecins, l'année d'invalidité et la cotisation
  exonérée pour incapacité donnent « droit à attribution de 4 points » (décret
  n° 49-579, article 4-1 ; statuts de la CARMF, article 19), 5,32 depuis la
  réforme de 1991 pour les années d'avant ;
- à leur retraite conventionnée, l'ASV, les années d'invalidité « sont assimilées
  à des années d'exercice et de cotisations », pour une pension d'après le 31
  décembre 1980 et un médecin affilié quand il a cessé d'exercer (règlement
  approuvé le 10 juillet 2026, III, article 4) : 30,16 points par an du 1er
  juillet 1972 à 1993, 27 depuis (décret n° 72-968, article 2). La maladie n'en
  exonère pas : ses cotisations « restent dues même en cas d'arrêt de travail »
  (La CARMF en 2025, p. 57), et donnent leurs points ;
- l'invalide n'a ces droits que « n'exerçant aucune activité professionnelle
  l'assujettissant à un quelconque régime d'assurance vieillesse de base »
  (statuts de la CNAVPL, article 36).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.regimes import CatalogueRegimes
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, acquerir, compter, coordonner

MEDECIN = "medecin_liberal"
LIBERAUX = (
    "agent_general_assurance", "auxiliaire_medical", "biologiste_liberal",
    "chirurgien_dentiste_ou_sage_femme", "expert_comptable", MEDECIN,
    "medecin_liberal_secteur_2", "notaire", "officier_ministeriel", "pharmacien",
    "profession_liberale", "sage_femme", "veterinaire",
)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur, statut: str, naissance: int, incapacite: dict[int, str],
              debut: float = 30.0, age: float = 65.0, mois: int = 6,
              a_cote: tuple[Metier, ...] = ()) -> Carriere:
    """Le libéral né le 15 juin, parti le 1er juillet de ses `age` ans."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=mois, jour_naissance=15, sexe="H",
        metiers=[Metier(affiliation=statut, age_debut=debut, niveau_salaire=2.0), *a_cote],
        age_liquidation=age, macro=simulateur.macro, interruptions=incapacite)


def _points(simulateur, code: str, annees, *args, **options) -> dict[int, float]:
    """Les points que le régime crédite à chacune de ces années."""
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, _carriere(simulateur, *args, **options))
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    credites: dict[int, float] = {}
    for regime, annee, points, _ in droits.points:
        if regime == code and annee in annees:
            credites[annee] = credites.get(annee, 0.0) + points
    return credites


def _pension(simulateur, code: str, *args, **options):
    resultat = simulateur.scenario_actuel.calculer(_carriere(simulateur, *args, **options))
    return next(p for p in resultat.pensions_par_regime if p.regime == code)


def _annees(debut: int, fin: int, motif: str = "invalidite") -> dict[int, str]:
    return {annee: motif for annee in range(debut, fin + 1)}


def _valant(attendus: dict[int, float]):
    return {annee: pytest.approx(points, abs=0.01) for annee, points in attendus.items()}


# --- La retraite de base -----------------------------------------------------


@pytest.mark.parametrize("motif", ["invalidite", "maladie"])
@pytest.mark.parametrize("statut", LIBERAUX)
def test_l_annee_d_incapacite_vaut_400_points_depuis_2004(simulateur, statut, motif):
    """De 2002 à 2007 : cent points par trimestre, puis quatre cents par an."""
    incapacite = _annees(2002, 2007, motif)
    assert _points(simulateur, "cnavpl", incapacite, statut, 1950, incapacite) == _valant(
        dict.fromkeys(incapacite, 400.0))


def test_l_annee_du_depart_compte_ses_trimestres(simulateur):
    """Parti le 1er juillet 2018, invalide depuis 2016 : deux trimestres en 2018."""
    incapacite = _annees(2016, 2018)
    assert _points(simulateur, "cnavpl", incapacite, MEDECIN, 1953, incapacite) == _valant(
        {2016: 400.0, 2017: 400.0, 2018: 200.0})


def test_six_mois_de_maladie_au_moins(simulateur):
    """« Soit pour une durée continue supérieure à six mois, soit pour une durée
    totale de six mois au cours de la même année civile » (statuts de la CNAVPL,
    article 28). Parti le 1er avril, malade depuis janvier : trois mois, rien ;
    malade depuis l'année d'avant : un trimestre. L'invalidité ne se mesure pas."""
    avril = 65.0 - 2 / 12  # le 1er avril de ses soixante-cinq ans, né le 15 juin 1953
    def en_2018(incapacite):
        return _points(simulateur, "cnavpl", {2018}, MEDECIN, 1953, incapacite, age=avril)
    assert en_2018({2018: "maladie"}) == {}
    assert en_2018(_annees(2017, 2018, "maladie")) == _valant({2018: 100.0})
    assert en_2018({2018: "invalidite"}) == _valant({2018: 100.0})


def test_l_allocation_d_avant_2004_compte_les_trimestres_exoneres(simulateur):
    """Trente-cinq ans, dont dix d'invalidité, partis en juillet 2003 : autant de
    soixantièmes de l'allocation que sans l'invalidité (R. 643-10, R. 643-12, 2°)."""
    actif = _pension(simulateur, "cnavpl", MEDECIN, 1938, {})
    for motif in ("invalidite", "maladie"):
        exonere = _pension(simulateur, "cnavpl", MEDECIN, 1938, _annees(1990, 1999, motif))
        assert exonere.montant == pytest.approx(actif.montant, abs=0.01)
    vacant = _pension(simulateur, "cnavpl", MEDECIN, 1938, _annees(1990, 1999, "sans_activite"))
    assert vacant.montant / actif.montant == pytest.approx(100 / 140, abs=0.005)


def test_de_1978_a_1982_seuls_les_trimestres_verses_majorent(simulateur):
    """« par trimestre de cotisation versé au-delà du soixantième » (décret n°
    78-446) : l'invalide de 1965 à 1970, parti en juillet 1980, n'a que ceux qu'il
    a payés ; parti en juillet 1983, les vingt-quatre exonérés s'y ajoutent."""
    def ecart(naissance):
        invalide, vacant = (
            _pension(simulateur, "cnavpl", MEDECIN, naissance, _annees(1965, 1970, motif))
            for motif in ("invalidite", "sans_activite"))
        return invalide.montant - vacant.montant
    assert ecart(1915) == pytest.approx(0.0, abs=0.01)
    allocation = _pension(simulateur, "cnavpl", MEDECIN, 1918, {}).detail
    assert "/60 de l'allocation" in allocation
    # L'allocation aux vieux travailleurs salariés de juillet 1983 : 11 700 F.
    assert ecart(1918) == pytest.approx(24 / 60 * 11_700 / 6.55957, rel=0.01)


# --- La complémentaire des médecins ------------------------------------------


@pytest.mark.parametrize("motif", ["invalidite", "maladie"])
def test_quatre_points_par_an_a_la_complementaire_des_medecins(simulateur, motif):
    """5,32 pour les années d'avant 1991, « 5,32 par an au lieu de 4 »
    (chronologie de la CARMF, p. 20), à une pension prise depuis ; quatre après."""
    incapacite = _annees(1988, 1993, motif)
    assert _points(simulateur, "carmf_complementaire", incapacite, MEDECIN, 1945,
                   incapacite) == _valant({1988: 5.32, 1989: 5.32, 1990: 5.32,
                                           1991: 4.0, 1992: 4.0, 1993: 4.0})
    # Partis en juillet 1990, avant la réforme : quatre points.
    assert _points(simulateur, "carmf_complementaire", {1988}, MEDECIN, 1925,
                   _annees(1987, 1989, motif)) == _valant({1988: 4.0})


# --- L'ASV des médecins ------------------------------------------------------


@pytest.mark.parametrize("statut", [MEDECIN, "medecin_liberal_secteur_2"])
def test_l_asv_compte_l_invalidite_comme_une_annee_cotisee(simulateur, statut):
    incapacite = _annees(1978, 1995)
    attendus = {annee: 30.16 if annee < 1994 else 27.0 for annee in incapacite}
    assert _points(simulateur, "asv_conventionnes", incapacite, statut, 1945,
                   incapacite) == _valant(attendus)


def test_le_medecin_malade_cotise_a_l_asv(simulateur):
    """Sa cotisation reste due, sans l'âge ni l'affiliation d'avant qu'on demande à
    l'invalide : malade de 2014 à 2017, passé ses soixante et un ans et deux mois."""
    malade = _annees(2014, 2017, "maladie")
    assert _points(simulateur, "asv_conventionnes", malade, MEDECIN, 1953,
                   malade) == _valant(dict.fromkeys(malade, 27.0))
    # À une pension prise depuis 1981, l'année d'avant vaut 30,16 points.
    malade = _annees(1978, 1979, "maladie")
    assert _points(simulateur, "asv_conventionnes", malade, MEDECIN, 1945,
                   malade) == _valant(dict.fromkeys(malade, 30.16))


def test_l_asv_ne_compte_pas_l_invalidite_aux_pensions_d_avant_1981(simulateur):
    """« Pour les prestations complémentaires liquidées avec une date d'effet
    postérieure au 31 décembre 1980. »"""
    invalide = _annees(1973, 1974)
    for naissance, attendus in ((1915, {}), (1916, dict.fromkeys(invalide, 30.16))):
        assert _points(simulateur, "asv_conventionnes", invalide, MEDECIN, naissance,
                       invalide) == _valant(attendus)


@pytest.mark.parametrize("naissance, mois, age, attendus", [
    # Soixante ans le 15 juin 2005, l'âge légal de sa génération : le 1er juillet.
    (1945, 6, 65.0, {2003: 27.0, 2004: 27.0, 2005: 13.5}),
    # Le 15 avril 2005 : le 1er juillet encore, le trimestre civil qui suit.
    (1945, 4, 65.0, {2003: 27.0, 2004: 27.0, 2005: 13.5}),
    # Soixante et un ans et deux mois le 15 août 2014 (L. 161-17-2) : le 1er octobre.
    (1953, 6, 65.0, {2012: 27.0, 2013: 27.0, 2014: 20.25}),
    # Soixante-deux ans le 15 juin 2024 (L. 643-3, IV), et non son âge légal, plus tardif.
    (1962, 6, 64.0, {2022: 27.0, 2023: 27.0, 2024: 13.5}),
])
def test_l_asv_s_arrete_avec_l_allocation_d_invalidite(simulateur, naissance, mois, age,
                                                       attendus):
    """Servie « jusqu'au premier jour du trimestre civil qui suit son soixantième
    anniversaire », puis « jusqu'à l'âge à partir duquel seront établis ses droits à
    la retraite » (statuts du régime invalidité-décès, article 4, avant et après
    l'arrêté du 28 septembre 2011), que la retraite prend au trimestre civil ; la
    complémentaire, elle, continue."""
    debut = min(attendus)
    invalide = _annees(debut, debut + 3)
    assert _points(simulateur, "asv_conventionnes", invalide, MEDECIN, naissance,
                   invalide, age=age, mois=mois) == _valant(attendus)
    assert _points(simulateur, "carmf_complementaire", {debut + 3}, MEDECIN, naissance,
                   invalide, age=age, mois=mois) == _valant({debut + 3: 4.0})


def test_l_asv_veut_un_medecin_affilie_quand_il_a_cesse(simulateur):
    """Invalide depuis 1970, avant le régime obligatoire du 1er juillet 1972 : rien."""
    invalide = _annees(1970, 1980)
    assert _points(simulateur, "asv_conventionnes", invalide, MEDECIN, 1930, invalide) == {}


# --- L'invalide qui travaille à côté -----------------------------------------


def test_l_invalide_qui_travaille_a_cote_n_a_pas_ces_points(simulateur):
    """Invalide de 2012 à 2018, salarié à côté depuis 2015 : les trois premières
    années seules. Le malade, que l'article 28 ne juge que sur son activité
    libérale, garde les siennes à la base."""
    salarie = Metier(affiliation="salarie_prive_non_cadre", age_debut=62.0,
                     niveau_salaire=0.5, cumul=True)
    invalide = _annees(2012, 2017)
    for code, par_an in (("cnavpl", 400.0), ("carmf_complementaire", 4.0),
                         ("asv_conventionnes", 27.0)):
        credites = _points(simulateur, code, invalide, MEDECIN, 1953, invalide,
                           a_cote=(salarie,))
        assert credites == _valant(
            {annee: points for annee, points in {
                2012: par_an, 2013: par_an,
                2014: 20.25 if code == "asv_conventionnes" else par_an}.items()}), code
    malade = _annees(2012, 2017, "maladie")
    assert _points(simulateur, "cnavpl", malade, MEDECIN, 1953, malade,
                   a_cote=(salarie,)) == _valant(dict.fromkeys(malade, 400.0))


# --- La pension entière ------------------------------------------------------


def test_le_medecin_invalide_six_ans_et_demi(simulateur):
    """Né le 15 juin 1956, parti le 1er juillet 2018 à 62 ans, invalide depuis 2012 :
    2 600 points à 0,5672 € et 26 points à 68,30 € de plus, 175,5 points à 11,31 €."""
    def montant(code, motif):
        return _pension(simulateur, code, MEDECIN, 1956, _annees(2012, 2018, motif), age=62.0)
    for code, points in (("cnavpl", 2_600), ("carmf_complementaire", 26),
                         ("asv_conventionnes", 175.5)):
        invalide, vacant = montant(code, "invalidite"), montant(code, "sans_activite")
        def compte(pension):
            return float(pension.detail.split(" points")[0].replace(",", ""))
        assert compte(invalide) - compte(vacant) == pytest.approx(points, abs=0.02)
        assert invalide.montant > vacant.montant


# --- Les fiches --------------------------------------------------------------


@pytest.mark.parametrize("code, creation, attendus", [
    ("cnavpl", 1949, lambda annee: 100.0),
    ("carmf_complementaire", 1949, lambda annee: 1.0),
    ("asv_conventionnes", 1972,
     lambda annee: 6.03 if annee < 1981 else 7.54 if annee < 1994 else 6.75),
])
def test_une_seule_periode_de_chaque_annee_porte_la_regle(code, creation, attendus):
    regime = CatalogueRegimes(RACINE_DONNEES)[code]
    for annee in range(creation, 2028):
        regles = [p.points_invalidite for p in regime.de_l_annee(annee)
                  if p.points_invalidite is not None]
        assert len(regles) == 1, (code, annee)
        assert regles[0].par == "trimestre_valide" and not regles[0].proportionnels
        assert regles[0].forfait == attendus(annee), (code, annee)
