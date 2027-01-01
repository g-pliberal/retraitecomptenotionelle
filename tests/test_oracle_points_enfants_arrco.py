"""L'oracle au-delà des carrières simples, sixième famille : les points enfants
de l'Arrco et de l'Agirc et la minoration qui les frappe, confrontés à
OpenFisca-France-Pension (action 153, étape 2).

Le frère de ``tests/test_oracle_minima.py``, dont il reprend la méthode : la
convention de traduction d'abord, écrite dans
``scripts/fetch/openfisca_points_enfants_arrco.py`` et portée par le témoin,
puis chaque règle ; un écart connu est déclaré avec le texte qui le tranche, et
chacun des deux modèles doit rendre exactement ce que SA règle commande.

* **Les enfants nés ou élevés** : 5 % des points de 1999 à 2011, 10 % depuis,
  quel que soit le nombre au-delà de trois. Les deux concordent au centime.
* **Le plafond** : 1 000 € au 1er janvier 2012, par régime, revalorisé comme
  le point. L'écart était le nôtre, corrigé le 16 octobre 2026.
* **La génération** : aucun plafond avant le 2 août 1951, chez l'un et l'autre.
* **Les enfants à charge** : 5 % par enfant, la plus forte des deux
  majorations, sur les droits bruts, sans le coefficient, dès 1999 : l'écart
  est celui d'OpenFisca.
* **La minoration** : le coefficient d'anticipation frappe l'allocation, chez
  l'un et l'autre. La caisse calcule la majoration de l'Arrco sans lui, avant
  2012 (guide réglementaire de l'Agirc-Arrco, mise à jour du 10 mars 2016,
  X.4.2) comme depuis (guide n° 9 de mars 2017) ; OpenFisca la minore encore :
  l'écart est le sien, et il a été le nôtre avant 2012 jusqu'au 31 décembre
  2026. OpenFisca tronque le coefficient à l'année, l'écart que
  ``tests/test_oracle.py`` tranche déjà.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from outils_pont import droit_au_taux_minimal
from retraite_notionnelle import pont
from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere
from retraite_notionnelle.config import Parametres

from facade import Carriere, Simulateur, liquider

pytestmark = pytest.mark.autre_modele("OpenFisca-France-Pension")

TEMOIN = Path(__file__).resolve().parent / "temoins" / "openfisca_points_enfants_arrco.json"

NES_OU_ELEVES = "nes_ou_eleves"
SANS_MAJORATION = "sans_majoration"
PLAFOND = "plafond"
GENERATION = "generation"
A_CHARGE = "a_charge"
DROITS_BRUTS = "droits_bruts"
MINORATION = "minoration"
TRONCATURE = "troncature"

#: Les entrées d'OpenFisca que la convention doit dire, au témoin.
CONVENTION_ATTENDUE = {
    "date_de_naissance", "sexe", "liquidation_date", "salaire_de_base",
    "categorie_salarie", "nombre_enfants", "nombre_enfants_a_charge",
    "naissances", "comparaison", "non_traduit",
}

#: Les régimes du dépôt qui servent, chacun, l'Arrco et l'Agirc d'avant 2019.
REGIMES = {"arrco": ("arrco", "arrco_tranche_2"), "agirc": ("agirc",)}

#: L'accord du 18 mars 2011 : 1 000 € par an et par régime, pour les
#: allocations prenant effet à compter du 1er janvier 2012, « revalorisé comme
#: le point de retraite ». Les taux de chaque période d'acquisition.
PLAFOND_EN_2012 = 1000.0
TAUX_1999_2011, TAUX_DEPUIS_2012, TAUX_PAR_ENFANT_A_CHARGE = 0.05, 0.10, 0.05

_COEFFICIENT = re.compile(r"coefficient d'anticipation ([\d.]+)")
_PAR_AN = 4
#: OpenFisca rend ses coefficients en simple précision.
SIMPLE_PRECISION = 1e-6


@pytest.fixture(scope="module")
def temoin() -> dict:
    return json.loads(TEMOIN.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur(Parametres())


def naissances(profil: dict) -> tuple[str, ...]:
    """Les naissances que la convention date."""
    nes = tuple(f"{profil['naissance'] + 25 + i}-06-01" for i in range(profil["enfants"]))
    charge = tuple(f"{profil['liquidation'] - 12 + 2 * i}-06-01"
                   for i in range(profil["a_charge"]))
    return nes + charge


def carriere(profil: dict) -> Carriere:
    affiliation = ("salarie_prive_cadre" if profil.get("cadre")
                   else "salarie_prive_non_cadre")
    lignes = [AnneeCarriere(annee=annee, revenu=profil["salaire"],
                            affiliation=affiliation, trimestres_valides=4)
              for annee in range(profil["debut"], profil["liquidation"])]
    enfants = naissances(profil)
    return Carriere(annee_naissance=profil["naissance"], sexe="H", lignes=lignes,
                    age_liquidation=float(profil["liquidation"] - profil["naissance"]),
                    identifiant=profil["code"], jour_naissance=1,
                    nombre_enfants=len(enfants), naissances_enfants=enfants)


def _le_droit(resultat: dict) -> dict:
    """Ce que le scénario 1 rend, régime par régime : la pension, son
    coefficient d'anticipation, sa part de la majoration pour enfants."""
    parts: dict[str, float] = {}
    for avantage in resultat["avantages_appliques"]:
        if avantage["code"] == "majoration_enfants":
            for code, part in avantage["par_regime"]:
                parts[code] = parts.get(code, 0.0) + part
    sortie = {}
    for regime, codes in REGIMES.items():
        pensions = [p for p in resultat["pensions_par_regime"]
                    if p["regime"] in codes and p["montant"] > 0]
        if not pensions:
            continue
        lecture = _COEFFICIENT.search(pensions[0]["detail"])
        sortie[regime] = {
            "pension": sum(p["montant"] for p in pensions),
            "coefficient": float(lecture.group(1)) if lecture else 1.0,
            "majoration": sum(parts.get(code, 0.0) for code in codes),
        }
    return sortie


@pytest.fixture(scope="module")
def nous(temoin) -> dict[str, dict]:
    """Le calcul du dépôt pour chaque profil, fait une fois, les entreprises au
    taux obligatoire : le seul qu'OpenFisca connaisse."""
    lus, refus = droit_au_taux_minimal({
        code: ("scenario_actuel.calculer", pont.MOTEUR, carriere(entree["profil"]))
        for code, entree in temoin["profils"].items()})
    assert refus == {}, refus
    return {code: _le_droit(resultat) for code, resultat in lus.items()}


def _de_la_regle(temoin: dict, *regles: str) -> list[tuple[str, dict]]:
    return [(code, entree) for code, entree in temoin["profils"].items()
            if entree["profil"]["regle"] in regles]


def _servie(eux: dict) -> float:
    """La majoration qu'OpenFisca sert : ses points, minorés avec l'allocation."""
    return eux["majoration_pension"] * eux["coefficient_de_minoration"]


def _plafond(simulateur: Simulateur, regime: str, liquidation: int) -> float:
    """1 000 € au point du 1er janvier 2012, au point de la date d'effet."""
    scenario = simulateur.scenario_actuel
    servie = liquider.valeur_du_point(scenario, regime, DateMois(liquidation, 1))
    publiee = liquider.valeur_du_point(scenario, regime, DateMois(2012, 1))
    return PLAFOND_EN_2012 * servie[0] / publiee[0]


# -- la convention ---------------------------------------------------------------

def test_le_temoin_suit_sa_convention_de_traduction(temoin, nous):
    """Le témoin dit d'où il vient et porte sa convention ; chaque profil reste
    dans ce qu'OpenFisca sait faire — carrière depuis 1999, liquidation avant
    2019 —, les deux servent la même allocation de l'Arrco, et le même
    coefficient d'anticipation quand la décote tombe sur des années pleines."""
    assert temoin["source"] == "OpenFisca-France-Pension"
    assert temoin["version"]
    assert CONVENTION_ATTENDUE <= set(temoin["convention"])
    assert {e["profil"]["regle"] for e in temoin["profils"].values()} == {
        NES_OU_ELEVES, SANS_MAJORATION, PLAFOND, GENERATION, A_CHARGE,
        DROITS_BRUTS, MINORATION, TRONCATURE}
    for code, entree in temoin["profils"].items():
        profil, eux, moi = entree["profil"], entree["openfisca"], nous[code]
        assert profil["debut"] >= 1999 and profil["liquidation"] <= 2018, code
        assert all(n < "2010-01-01" for n in naissances(profil)), code
        arrco = eux["arrco"]
        assert moi["arrco"]["pension"] / moi["arrco"]["coefficient"] == pytest.approx(
            arrco["pension_brute"], rel=1e-4), code
        if eux["decote_trimestres_regime_general"] % _PAR_AN == 0:
            assert moi["arrco"]["coefficient"] == pytest.approx(
                arrco["coefficient_de_minoration"], abs=SIMPLE_PRECISION), code


# -- les enfants nés ou élevés ----------------------------------------------------

def test_la_majoration_pour_enfants_nes_ou_eleves_concorde_au_centime(temoin, nous):
    """Accord du 17 novembre 2017, article 94, qui reprend les accords d'avant :
    5 % des points Arrco de 1999 à 2011, 10 % depuis, pour trois enfants et
    plus. Les deux la servent au centime ; le quatrième enfant n'y ajoute rien,
    et deux enfants qui ne sont plus à charge n'ouvrent rien."""
    profils = _de_la_regle(temoin, NES_OU_ELEVES)
    assert len(profils) == 3
    for code, entree in profils:
        eux, moi = entree["openfisca"]["arrco"], nous[code]["arrco"]
        assert eux["points_enfants"] == eux["points_enfants_nes_et_eleves"] > 0, code
        assert moi["majoration"] == pytest.approx(_servie(eux), abs=0.01), code
    avant = temoin["profils"]["trois_enfants_en_2012"]["openfisca"]["arrco"]
    assert avant["points_enfants"] == pytest.approx(TAUX_1999_2011 * avant["points"])
    trois, quatre = nous["trois_enfants_en_2018"], nous["quatre_enfants_en_2018"]
    assert quatre["arrco"]["majoration"] == trois["arrco"]["majoration"]
    (code, entree), = _de_la_regle(temoin, SANS_MAJORATION)
    assert entree["openfisca"]["arrco"]["majoration_pension"] == 0
    assert nous[code]["arrco"]["majoration"] == 0


# -- le plafond --------------------------------------------------------------------

def test_le_plafond_est_de_mille_euros_par_regime(temoin, nous, simulateur):
    """Accord du 18 mars 2011 : la majoration pour enfants nés ou élevés est
    « plafonnée à 1 000 € par an au titre de l'Agirc et à 1 000 € par an au
    titre de l'Arrco », pour les allocations prenant effet à compter du
    1er janvier 2012, et « revalorisé[e] comme le point de retraite »
    (circulaire Agirc-Arrco du 7 juillet 2011, point 3.3.1). Le non-cadre aux
    deux tranches de l'Arrco y est porté ; le cadre l'est à l'Agirc, et garde
    son Arrco entier, sous le sien. Le dépôt servait le plafond unifié de
    2025, commun aux deux régimes : 1 104 € au premier, au lieu de 1 031."""
    profils = _de_la_regle(temoin, PLAFOND)
    assert len(profils) == 2
    for code, entree in profils:
        eux, moi = entree["openfisca"], nous[code]
        for regime, sien in eux.items():
            if not isinstance(sien, dict):
                continue
            assert moi[regime]["majoration"] == pytest.approx(_servie(sien), abs=0.01), (
                code, regime)
    liquidation = 2018
    arrco = nous["plafond_arrco_en_2018"]["arrco"]["majoration"]
    assert arrco == pytest.approx(_plafond(simulateur, "arrco", liquidation), abs=0.01)
    cadre = nous["plafond_par_regime_en_2018"]
    assert cadre["agirc"]["majoration"] == pytest.approx(
        _plafond(simulateur, "agirc", liquidation), abs=0.01)
    assert cadre["arrco"]["majoration"] < _plafond(simulateur, "arrco", liquidation)
    points = temoin["profils"]["plafond_par_regime_en_2018"]["openfisca"]["agirc"]
    assert points["points_enfants"] * points["pension_brute"] / points["points"] > (
        cadre["agirc"]["majoration"])


def test_aucun_plafond_avant_le_2_aout_1951(temoin, nous):
    """Le plafond ne touche que les participants nés à compter du 2 août 1951 :
    le dépôt coupe à 1952, OpenFisca au jour. Le non-cadre né en 1950, parti en
    2015, garde chez l'un et l'autre une majoration au-delà du plafond."""
    (code, entree), = _de_la_regle(temoin, GENERATION)
    eux, moi = entree["openfisca"]["arrco"], nous[code]["arrco"]
    assert moi["majoration"] == pytest.approx(_servie(eux), abs=0.01)
    assert moi["majoration"] > PLAFOND_EN_2012 * 0.9


# -- les enfants à charge --------------------------------------------------------

def test_la_majoration_pour_enfants_a_charge_concorde(temoin, nous):
    """5 % par enfant à charge à la date d'effet, la plus forte des deux
    majorations. Sans décote, les deux concordent au centime."""
    (code, entree), = _de_la_regle(temoin, A_CHARGE)
    profil, eux, moi = entree["profil"], entree["openfisca"]["arrco"], nous[code]["arrco"]
    assert eux["points_enfants"] == eux["points_enfants_a_charge"] == pytest.approx(
        TAUX_PAR_ENFANT_A_CHARGE * profil["a_charge"] * eux["points"])
    assert moi["majoration"] == pytest.approx(_servie(eux), abs=0.01)


def test_les_droits_bruts_sont_l_ecart_d_openfisca(temoin, nous):
    """La majoration pour enfants à charge ne subit pas le coefficient
    d'anticipation. De 1999 à 2011, « La majoration pour enfants à charge doit
    être calculée sur les droits de base du participant, sans tenir compte des
    coefficients d'anticipation ou d'ajournement » (guide réglementaire de
    l'Agirc-Arrco, mise à jour du 10 mars 2016, X.4.2.1.3, a) ; de 2012 à 2018,
    elle est « égale à 5 % des droits bruts de l'ensemble de la carrière par
    enfant à charge » (accord du 8 décembre 1961, annexe A, article 17, dans sa
    rédaction de l'accord du 18 mars 2011). Le dépôt la sert entière au
    non-cadre né en 1948, parti en 2011 avec un enfant à charge, et à celui né
    en 1951, parti en 2014 avec deux, l'un et l'autre à huit trimestres de
    décote ; OpenFisca la minore de 0,92."""
    profils = _de_la_regle(temoin, DROITS_BRUTS)
    assert {entree["profil"]["liquidation"] for _, entree in profils} == {2011, 2014}
    for code, entree in profils:
        eux, moi = entree["openfisca"]["arrco"], nous[code]["arrco"]
        assert moi["coefficient"] == pytest.approx(
            eux["coefficient_de_minoration"], abs=SIMPLE_PRECISION) and moi["coefficient"] < 1, code
        assert moi["majoration"] == pytest.approx(eux["majoration_pension"], abs=0.01), code
        assert _servie(eux) < moi["majoration"], code


# -- la minoration ---------------------------------------------------------------

def test_la_minoration_frappe_l_allocation_et_non_sa_majoration(temoin, nous):
    """Le coefficient d'anticipation frappe l'allocation, chez l'un et l'autre :
    0,92 pour deux années d'anticipation, 0,78 pour cinq, que le départ à
    soixante ans en 2004 tire de l'âge. OpenFisca en minore aussi la majoration
    pour trois enfants élevés ; le dépôt la sert entière, comme la caisse : « La
    majoration doit être calculée sur les droits de base du participant, sans
    tenir compte du coefficient d'anticipation dont ces droits ont pu être
    affectés » (guide réglementaire de l'Agirc-Arrco, mise à jour du 10 mars
    2016, X.4.2.2.2, a, pour les allocations liquidées de 1999 à 2011)."""
    profils = _de_la_regle(temoin, MINORATION)
    assert len(profils) == 2
    coefficients = set()
    for code, entree in profils:
        eux, moi = entree["openfisca"]["arrco"], nous[code]["arrco"]
        assert moi["coefficient"] == pytest.approx(
            eux["coefficient_de_minoration"], abs=SIMPLE_PRECISION) and moi["coefficient"] < 1, code
        assert moi["majoration"] == pytest.approx(eux["majoration_pension"], abs=0.01), code
        assert _servie(eux) < moi["majoration"], code
        assert moi["pension"] == pytest.approx(
            eux["pension_brute"] * eux["coefficient_de_minoration"], rel=1e-4), code
        coefficients.add(moi["coefficient"])
    assert coefficients == {0.92, 0.78}


def test_la_troncature_est_l_ecart_d_openfisca(temoin, nous):
    """Le barème d'anticipation s'écrit par trimestre ; OpenFisca le lit par
    année entière, en tronquant (``tests/test_oracle.py``). Quinze trimestres :
    0,8425 au dépôt, 0,88 chez lui, sur l'allocation. Sa majoration, que les
    deux comptent sur les mêmes points, OpenFisca la minore avec elle ; le
    dépôt, pour ce départ de 2014, la sert entière : « Lorsque la retraite est
    minorée : le régime Arrco ne tient pas compte du coefficient de minoration
    pour le calcul des majorations pour enfants » (guide des salariés n° 9 de
    l'Agirc-Arrco, mars 2017). Le second écart est celui d'OpenFisca."""
    (code, entree), = _de_la_regle(temoin, TRONCATURE)
    eux, moi = entree["openfisca"], nous[code]["arrco"]
    assert eux["decote_trimestres_regime_general"] == 15
    arrco = eux["arrco"]
    assert moi["coefficient"] == pytest.approx(0.8425)
    assert moi["coefficient"] < arrco["coefficient_de_minoration"]
    assert moi["majoration"] == pytest.approx(arrco["majoration_pension"], abs=0.01)
    assert _servie(arrco) < moi["majoration"]


# -- le portage -------------------------------------------------------------------
