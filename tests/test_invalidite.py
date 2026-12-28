"""L'invalidité et l'inaptitude : le quatrième domaine (docs/architecture.md, § 11).

Trois fiches le portent, ouvertes le 30 septembre 2026 :
``pension_d_invalidite_substituee`` — la pension d'invalidité remplacée à l'âge
légal par la pension de vieillesse de l'inapte —, ``inaptitude_au_travail`` et
``retraite_pour_invalidite_fonction_publique``. Ce fichier tient d'abord les
faits : ce que la saisie lit, ce que la chronologie en garde, ce que la
carrière en présume, et ce qui se refuse.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle import chronologie as chrono
from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import ErreurSite

import facade
from facade import Carriere, Parametres, Simulateur, faire_vivre, invalidite, ouvrir
from outils_pont import (RefusDuPortage, Saisies, base_au_depart_declare, refus_de_la_saisie,
                         saisie_du_portage)


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request)


@pytest.fixture(scope="module")
def saisies() -> Saisies:
    return Saisies()


#: Les simulateurs de la façade, un par jeu de paramètres.
_SIMULATEURS: dict = {}


def _simulateur(saisies: Saisies, requete: dict) -> Simulateur:
    """Le simulateur de la façade des paramètres que le portage lit de la
    saisie."""
    parametres = saisies.parametres(requete)
    if parametres not in _SIMULATEURS:
        _SIMULATEURS[parametres] = Simulateur(parametres)
    return _SIMULATEURS[parametres]


def _simuler(saisies: Saisies, requete: dict):
    """La comparaison de la carrière que le portage bâtit de la saisie,
    simulée par la façade."""
    parametres, carriere = saisies.lire(requete)
    return _simulateur(saisies, requete).simuler(carriere)


def _requete(**champs) -> dict:
    return {"naissance": "1965-06-15", "debut": "1986-09", "liquidation": "2029-01", **champs}


def _saisie(**champs):
    """La saisie du portage, qui lit la requête comme le site."""
    return saisie_du_portage(_requete(**champs))


def _mois(date) -> tuple[int, int]:
    return date.annee, date.mois


# -- la saisie -------------------------------------------------------------------

def test_la_saisie_lit_l_invalidite_et_la_rend_a_l_adresse():
    """Les trois faits se disent par l'adresse, en dates comme un début
    d'activité, et l'adresse les rend tels qu'elle les a reçus."""
    saisie = _saisie(statut="fonctionnaire_territorial_hospitalier",
                     invalidite="2019-03", inaptitude="oui",
                     radiation_invalidite="2018-11", invalidite_imputable="oui",
                     taux_invalidite="65")
    assert _mois(saisie.date_de(saisie.invalidite)) == (2019, 3)
    assert saisie.inaptitude and saisie.invalidite_imputable
    assert _mois(saisie.date_de(saisie.radiation_invalidite)) == (2018, 11)
    assert saisie.invalidite_declaree() == {
        "pension": saisie.invalidite, "inaptitude": True,
        "radiation": {"age": saisie.radiation_invalidite, "imputable": True, "taux": 65},
        "handicap": None}
    relue = saisie_du_portage(dict(
        pair.split("=", 1) for pair in saisie.requete().split("&")))
    assert relue.invalidite_declaree() == saisie.invalidite_declaree()
    assert _saisie().invalidite_declaree() is None


def test_la_saisie_lit_la_categorie_de_la_pension_d_invalidite():
    """La catégorie de la pension d'invalidité, qui en fixe le taux (L. 341-4),
    se dit avec elle : 1, 2 ou 3, que la chronologie reçoit
    (``invalidite.categorie``), et l'adresse la rend telle qu'elle l'a reçue.
    Non dite, la déclaration n'en porte pas : la présomption
    ``categorie_de_la_pension_d_invalidite`` la pose."""
    saisie = _saisie(invalidite="2019-03", categorie_invalidite="3")
    assert saisie.categorie_invalidite == 3
    assert saisie.invalidite_declaree() == {
        "pension": saisie.invalidite, "inaptitude": False, "radiation": None,
        "handicap": None, "categorie": 3}
    requete = dict(pair.split("=", 1) for pair in saisie.requete().split("&"))
    assert requete["categorie_invalidite"] == "3"
    assert saisie_du_portage(requete).invalidite_declaree() == saisie.invalidite_declaree()
    sans = _saisie(invalidite="2019-03")
    assert sans.categorie_invalidite is None
    assert "categorie" not in sans.invalidite_declaree()
    assert "categorie_invalidite" not in sans.requete()


def test_la_saisie_lit_l_assistance_d_une_tierce_personne():
    """Le maître radié pour invalidité « dans l'obligation d'avoir recours
    d'une manière constante à l'assistance d'une tierce personne » a une
    majoration spéciale (R. 914-136) : la saisie le dit avec la radiation
    (``invalidite_tierce_personne``), que la chronologie reçoit, et l'adresse
    le rend. Non dit, la radiation n'en porte rien."""
    saisie = _saisie(radiation_invalidite="2018-11", invalidite_tierce_personne="oui")
    assert saisie.invalidite_declaree()["radiation"] == {
        "age": saisie.radiation_invalidite, "imputable": False, "taux": None,
        "tierce_personne": True}
    requete = dict(pair.split("=", 1) for pair in saisie.requete().split("&"))
    assert requete["invalidite_tierce_personne"] == "oui"
    assert saisie_du_portage(requete).invalidite_declaree() == saisie.invalidite_declaree()
    assert "tierce_personne" not in _saisie(
        radiation_invalidite="2018-11").invalidite_declaree()["radiation"]


@pytest.mark.parametrize("champs, refus", [
    ({"taux_invalidite": "50"},
     "« taux_invalidite » ne sert qu'à la retraite pour invalidité d'un fonctionnaire"),
    ({"invalidite_imputable": "oui"},
     "« invalidite_imputable » ne sert qu'à la retraite pour invalidité"),
    ({"invalidite_tierce_personne": "oui"},
     "« invalidite_tierce_personne » ne sert qu'à la retraite pour invalidité"),
    ({"inaptitude": "peut-être"}, "n'est pas une réponse possible"),
    ({"radiation_invalidite": "2010-01", "taux_invalidite": "0"},
     "Taux d'invalidité : en pour cent, entre 1 et 100."),
    ({"invalidite": "1986-09"}, "elle suit le début de la carrière"),
    ({"invalidite": "2029-01"}, "elle précède le départ à la retraite"),
    ({"radiation_invalidite": "2029-02"}, "elle ne suit pas le départ"),
    ({"handicap": "1965-06"}, "Incapacité d'au moins 50 % en juin 1965 : elle suit la naissance"),
    ({"handicap": "2029-02"}, "Incapacité d'au moins 50 % en février 2029 : elle ne suit pas"),
    # La catégorie : sans la pension qu'elle qualifie, même présumée d'une
    # période d'invalidité, que la chronologie ne date pas ; hors de L. 341-4.
    ({"categorie_invalidite": "2"},
     "« categorie_invalidite » ne sert qu'à la pension d'invalidité : dites aussi le "
     "mois où elle a commencé"),
    ({"interruptions": "2019:2028:invalidite", "categorie_invalidite": "2"},
     "« categorie_invalidite » ne sert qu'à la pension d'invalidité"),
    ({"invalidite": "2019-03", "categorie_invalidite": "4"},
     r"Catégorie de la pension d'invalidité : 1, 2 ou 3 \(reçu : 4\)\."),
    ({"invalidite": "2019-03", "categorie_invalidite": "0"},
     r"Catégorie de la pension d'invalidité : 1, 2 ou 3 \(reçu : 0\)\."),
    ({"invalidite": "2019-03", "categorie_invalidite": "deux"}, "doit être un nombre entier"),
])
def test_la_saisie_refuse_ce_qui_ne_tient_pas(champs, refus):
    with pytest.raises(ErreurSite, match=refus_de_la_saisie(refus)):
        _saisie(**champs)


def test_la_radiation_peut_tomber_au_depart():
    """Le fonctionnaire dont la radiation est le départ : la même date."""
    saisie = _saisie(statut="fonctionnaire_etat", radiation_invalidite="2029-01")
    assert _mois(saisie.date_de(saisie.radiation_invalidite)) == (2029, 1)


# -- la chronologie et la carrière -----------------------------------------------

def _carriere(simulateur, metiers, invalidite=None, interruptions=None,
              liquidation=62.0) -> Carriere:
    """La carrière d'un assuré né le 15 juin 1965 : le jour se déclare,
    puisque la date du départ, où l'inaptitude se constate, se compte depuis
    lui ; celui que la présomption pose a son test (``test_chronologie.py`` ;
    feuille de route, action 135, levier 2)."""
    return Carriere.depuis_parcours(
        annee_naissance=1965, sexe="H", mois_naissance=6, jour_naissance=15, metiers=metiers,
        age_liquidation=liquidation, macro=simulateur.macro,
        interruptions=interruptions, invalidite=invalidite)


def test_la_chronologie_porte_deux_decisions_medicales_et_une_radiation(simulateur):
    carriere = _carriere(
        simulateur,
        [Metier("fonctionnaire_etat", 22.0), Metier("salarie_prive_non_cadre", 50.0)],
        invalidite={"pension": 55.0, "inaptitude": True,
                    "radiation": {"age": 50.0, "imputable": True, "taux": 70}})
    pension = chrono.decision_medicale(carriere.chronologie, carriere.personne,
                                       "pension_d_invalidite")
    assert pension["debut"] == "2020-06-01" and pension["origine"] == "declare"
    inaptitude = chrono.decision_medicale(carriere.chronologie, carriere.personne,
                                          "inaptitude")
    # L'inaptitude est constatée au départ : juillet 2027, le mois qui suit
    # les soixante-deux ans.
    assert carriere.date_liquidation == DateMois(2027, 7)
    assert inaptitude["debut"] == "2027-07-01"
    radiation = chrono.radiation_pour_invalidite(carriere.chronologie, carriere.personne)
    assert radiation["debut"] == "2015-06-01"
    assert radiation["attributs"] == {"motif": "invalidite", "age": 50.0,
                                      "imputable": True, "taux": 70}
    pension = facade.fait(carriere, "pension_d_invalidite")
    assert pension.debut == DateMois(2020, 6)
    assert pension.presomption is None
    assert pension.affiliations == ("salarie_prive_non_cadre",)
    assert facade.fait(carriere, "inaptitude")
    radiation = facade.fait(carriere, "radiation_pour_invalidite")
    assert radiation.date == DateMois(2015, 6)
    # Juin 2015 : l'emploi qu'elle clôt, tenu jusqu'en mai, vient avant
    # celui qui le suit, même s'il occupe moins de mois de l'année.
    assert radiation.affiliations == ("fonctionnaire_etat", "salarie_prive_non_cadre")
    assert radiation.taux == 70


@pytest.mark.parametrize("mois", [7, 8])
def test_la_decision_clot_l_emploi_tenu_la_veille(simulateur, mois):
    """Maître de l'enseignement privé, il est radié pour invalidité un 1er janvier, ou un
    1er février, et salarié du privé de ce jour. L'emploi que la radiation clôt est celui de la
    veille : la circulaire Cnav n° 2025-9 (point 3.2) lui présume l'inaptitude, et le taux plein à
    soixante-deux ans. En janvier, le modèle lisait l'emploi de l'année qui commence."""
    age = 45 + mois / 12
    carriere = _carriere(
        simulateur, [Metier("maitre_enseignement_prive", 22.0),
                     Metier("salarie_prive_non_cadre", age)],
        invalidite={"pension": age, "radiation": {"age": age, "taux": 70}})
    for nom, date in (("radiation_pour_invalidite", "date"), ("pension_d_invalidite", "debut")):
        decision = facade.fait(carriere, nom)
        assert getattr(decision, date) == DateMois(2011, mois - 6)
        assert decision.affiliations == ("maitre_enseignement_prive", "salarie_prive_non_cadre")
    generale = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                    if p.regime == "regime_general")
    assert "× taux 50.000%" in generale.detail


def test_une_carriere_qui_finit_en_invalidite_presume_la_pension(simulateur):
    """Présomption ``pension_d_invalidite_de_la_periode`` : la pension depuis
    le 1er janvier de la première année de l'invalidité finale."""
    carriere = _carriere(
        simulateur, [Metier("salarie_prive_non_cadre", 21.0)],
        interruptions={annee: "invalidite" for annee in range(2019, 2028)})
    pension = facade.fait(carriere, "pension_d_invalidite")
    assert pension.debut == DateMois(2019, 1)
    assert pension.presomption == "pension_d_invalidite_de_la_periode"
    # Le régime qui la sert : celui de l'emploi qu'elle a interrompu.
    assert pension.affiliations == ("salarie_prive_non_cadre",)
    assert not facade.fait(carriere, "inaptitude")
    assert facade.fait(carriere, "radiation_pour_invalidite") is None


def test_une_invalidite_suivie_d_une_reprise_a_pris_fin(simulateur):
    """Une période d'invalidité que l'activité suit : la pension a été
    supprimée, et rien n'est présumé."""
    carriere = _carriere(
        simulateur, [Metier("salarie_prive_non_cadre", 21.0)],
        interruptions={annee: "invalidite" for annee in range(2005, 2008)})
    assert facade.fait(carriere, "pension_d_invalidite") is None


# -- ce que le contexte refuse ---------------------------------------------------

def test_la_radiation_clot_un_emploi_de_fonctionnaire_civil(saisies):
    with pytest.raises(RefusDuPortage, match="elle clôt un emploi de fonctionnaire civil"):
        _simuler(saisies, _requete(radiation_invalidite="2015-06"))
    with pytest.raises(RefusDuPortage,
                       match="la carrière reste dans la fonction publique en 2016"):
        _simuler(saisies, _requete(statut="fonctionnaire_etat", radiation_invalidite="2015-06"))
    # Radiée en janvier, l'emploi clos ne touche pas son année.
    with pytest.raises(RefusDuPortage,
                       match="la carrière reste dans la fonction publique en 2015"):
        _simuler(saisies, _requete(statut="fonctionnaire_etat", radiation_invalidite="2015-01"))
    # Radiée en juin 2015, sans activité ensuite : la carrière tient.
    _simuler(saisies, _requete(statut="fonctionnaire_etat", radiation_invalidite="2015-06",
                             metier2_debut="2015-06", metier2_statut="sans_activite"))


# -- le portage ------------------------------------------------------------------

#: Des saisies du formulaire qui portent les trois faits, déclarés ou présumés.
REQUETES = [
    {"naissance": "1965-06-15", "debut": "1986-09", "liquidation": "2029-01",
     "invalidite": "2019-03", "inaptitude": "oui"},
    {"naissance": "1965-06-15", "debut": "1986-09", "liquidation": "2029-01",
     "interruptions": "2019:2028:invalidite"},
    {"naissance": "1975", "statut": "fonctionnaire_etat", "radiation_invalidite": "2010-06",
     "invalidite_imputable": "oui", "taux_invalidite": "60",
     "metier2_debut": "2010-06", "metier2_statut": "salarie_prive_non_cadre"},
    {"naissance": "1975", "statut": "fonctionnaire_territorial_hospitalier",
     "radiation_invalidite": "2012-01", "metier2_debut": "2012-01",
     "metier2_statut": "sans_activite"},
    {"naissance": "1970-06-01", "debut": "2004-01", "liquidation": "2027-06",
     "handicap": "1990-03"},
    {"naissance": "1920-03-15", "debut": "1936-09", "liquidation": "1982-07",
     "interruptions": "1975:1982:invalidite", "invalidite": "1975-01",
     "categorie_invalidite": "1"},
]

#: Ce que le portage lit de la carrière que la saisie bâtit.
LECTURE_JS = """
import { readFileSync } from "node:fs";
import { Contexte } from "./moteur/js/contexte.js";
import { Saisie } from "./moteur/js/saisie.js";
import { Simulateur } from "./moteur/js/simulateur.js";

const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
let vue = null;
const simuler = Simulateur.prototype.simuler;
Simulateur.prototype.simuler = function (carriere, ...reste) {
  vue ??= carriere;
  return simuler.call(this, carriere, ...reste);
};
const mois = (date) => `${date.annee}-${String(date.mois).padStart(2, "0")}`;
const sortie = JSON.parse(readFileSync(0, "utf8")).map((requete) => {
  vue = null;
  contexte.simuler(Saisie.depuisRequete(requete, false, contexte.paquet.presomptions));
  const pension = vue.pensionDInvalidite;
  const radiation = vue.radiationPourInvalidite;
  return {
    pension: pension === null ? null : {
      debut: mois(pension.debut), presomption: pension.presomption,
      affiliations: [...pension.affiliations], categorie: pension.categorie },
    inaptitude: vue.inaptitude,
    radiation: radiation === null ? null : {
      date: mois(radiation.date), affiliations: [...radiation.affiliations],
      imputable: radiation.imputable, taux: radiation.taux },
    incapacite: vue.incapacitePermanente === null ? null : {
      debut: mois(vue.incapacitePermanente.debut), taux: vue.incapacitePermanente.taux },
  };
});
process.stdout.write(JSON.stringify(sortie));
"""


def _lu_par_python(saisies: Saisies, requete: dict) -> dict:
    """Ce que le moteur Python lit de la carrière que le portage bâtit, et
    simule."""
    parametres, vue = saisies.lire(requete)
    _simulateur(saisies, requete).simuler(vue)
    pension = facade.fait(vue, "pension_d_invalidite")
    radiation = facade.fait(vue, "radiation_pour_invalidite")
    incapacite = facade.fait(vue, "incapacite_permanente")
    mois = "{0.annee}-{0.mois:02d}".format
    return {
        "pension": None if pension is None else {
            "debut": mois(pension.debut), "presomption": pension.presomption,
            "affiliations": list(pension.affiliations), "categorie": pension.categorie},
        "inaptitude": facade.fait(vue, "inaptitude"),
        "radiation": None if radiation is None else {
            "date": mois(radiation.date), "affiliations": list(radiation.affiliations),
            "imputable": radiation.imputable, "taux": radiation.taux},
        "incapacite": None if incapacite is None else {
            "debut": mois(incapacite.debut), "taux": incapacite.taux},
    }


def test_le_portage_lit_les_memes_faits(saisies):
    """La carrière des deux moteurs lit les mêmes faits de la même saisie :
    la pension d'invalidité, déclarée ou présumée, et sa catégorie, quand elle
    est dite, l'inaptitude, la radiation et les affiliations qui les
    entourent."""
    import json
    import shutil
    import subprocess
    from pathlib import Path

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    racine = Path(__file__).resolve().parents[1]
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", LECTURE_JS], cwd=racine,
        input=json.dumps(REQUETES), capture_output=True, text=True, encoding="utf-8",
        check=False)
    assert execution.returncode == 0, execution.stderr
    attendus = [_lu_par_python(saisies, requete) for requete in REQUETES]
    assert json.loads(execution.stdout) == attendus
    # Chaque fait y est au moins une fois.
    assert attendus[0]["pension"]["presomption"] is None and attendus[0]["inaptitude"]
    assert attendus[1]["pension"]["presomption"] == "pension_d_invalidite_de_la_periode"
    assert attendus[2]["radiation"]["taux"] == 60
    assert attendus[3]["radiation"]["affiliations"] == ["fonctionnaire_territorial_hospitalier"]
    assert attendus[4]["incapacite"] == {"debut": "1990-03", "taux": 50}
    assert attendus[0]["pension"]["categorie"] is None
    assert attendus[5]["pension"]["categorie"] == 1


# -- le moteur : le taux plein de l'inapte, la substitution ----------------------

def _actuel(saisies, **champs):
    """Le scénario 1 d'une saisie : ce que la page lit du système actuel."""
    return _simuler(saisies, champs).actuel


def _pension(actuel, regime):
    return next(p for p in actuel.pensions_par_regime if p.regime == regime)


def test_l_inapte_part_a_soixante_deux_ans_au_taux_plein(saisies):
    """Né en 1965, l'âge légal de sa génération ne lui ouvre pas sa pension
    à soixante-deux ans ; reconnu inapte, il part à cet âge au taux plein,
    huit trimestres manquants et sans coefficient d'anticipation à
    l'Agirc-Arrco (L. 351-1-5, L. 351-8, 2° ; accord de 2017, article 84, 3).
    Entré en décembre 1986 au salaire moyen, il gagne cette année-là 1 070 €,
    qui valent un trimestre de 200 heures au SMIC du 1er janvier 1986,
    3,969772 € (R. 351-9 CSS : 1 070 / 793,95 = 1,3) ; puis 160 de 1987 à
    2026 et deux en 2027 : 163 des 171 de sa génération."""
    champs = {"naissance": "1965-06-15", "debut": "1986-12", "liquidation": "2027-07"}
    inapte = _actuel(saisies, **champs, inaptitude="oui")
    assert inapte.liquidation_ouverte and inapte.motif_ouverture == "inaptitude"
    assert inapte.age_ouverture_opposable == 62.0
    assert inapte.trimestres_valides < inapte.trimestres_requis
    assert "taux 50.000%" in _pension(inapte, "regime_general").detail
    assert "coefficient" not in _pension(inapte, "arrco").detail
    # Sans l'inaptitude, le régime général attend l'âge légal ; l'Arrco, que
    # l'assuré peut demander dix ans avant soixante-sept ans (accord de 2017,
    # article 84, 2), part seule au départ déclaré, au coefficient de son âge.
    autre = _actuel(saisies, **champs)
    assert not base_au_depart_declare(autre)["liquidation_ouverte"]
    assert "coefficient d'anticipation 0.7800" in _pension(autre, "arrco").detail


def test_l_ircantec_sert_l_inapte_sans_coefficient(saisies):
    """« Toutefois, ce coefficient de réduction n'est pas applicable : […]
    aux agents atteints d'une inaptitude au travail » (arrêté du 30 décembre
    1970, article 16)."""
    champs = {"naissance": "1964-02-10", "statut": "contractuel_public",
              "debut": "1992-09", "liquidation": "2026-03"}
    assert "coefficient" not in _pension(
        _actuel(saisies, **champs, inaptitude="oui"), "ircantec").detail
    assert "coefficient d'anticipation 0.7800" in _pension(
        _actuel(saisies, **champs), "ircantec").detail


def test_l_inapte_de_2010_a_le_taux_plein_a_soixante_ans(saisies):
    champs = {"naissance": "1950-03-15", "debut": "1975-09", "liquidation": "2010-04"}
    assert "taux 50.000%" in _pension(
        _actuel(saisies, **champs, inaptitude="oui"), "regime_general").detail
    assert "taux 33.750%" in _pension(_actuel(saisies, **champs), "regime_general").detail


def test_l_ex_invalide_est_substitue_a_soixante_deux_ans(saisies):
    """La pension de vieillesse remplace d'office la pension d'invalidité au
    premier jour du mois qui suit soixante-deux ans, avant le départ déclaré
    à soixante-quatre : le régime général et ses complémentaires y
    liquident, au taux plein (L. 341-15, R. 341-22)."""
    actuel = _actuel(saisies, naissance="1965-06-15", debut="1986-09",
                     liquidation="2029-07", interruptions="2019:2029:invalidite")
    [depart] = actuel.departs
    assert (depart.date_effet, depart.motif) == ("2027-07-01", "invalidite")
    assert set(depart.regimes) == {"regime_general", "agirc_arrco", "arrco",
                                   "arrco_tranche_2"}
    assert actuel.motif_ouverture == "inaptitude"
    assert "taux 50.000%" in _pension(actuel, "regime_general").detail


def test_l_invalide_qui_travaille_part_a_sa_demande(saisies):
    """L'invalide qui travaille à l'âge légal garde sa pension d'invalidité
    jusqu'à sa demande (L. 341-16) : sa pension de vieillesse commence à son
    départ, un seul, au taux plein de l'inapte."""
    actuel = _actuel(saisies, naissance="1965-06-15", debut="1990-09",
                     liquidation="2029-07", invalidite="2015-03")
    assert not actuel.departs
    assert "taux 50.000%" in _pension(actuel, "regime_general").detail


def test_le_demandeur_d_emploi_garde_six_mois_sa_pension_d_invalidite(saisies):
    """Indemnisé à l'âge légal, il la garde six mois de plus (D. 341-1,
    depuis le 1er septembre 2017) : né en mars 1960, soixante-deux ans en
    avril 2022, sa pension de vieillesse commence en octobre."""
    actuel = _actuel(saisies, naissance="1960-03-15", debut="1980-09",
                     liquidation="2024-07", interruptions="2012:2024:chomage_indemnise",
                     invalidite="2014-01")
    [depart] = actuel.departs
    assert (depart.date_effet, depart.motif) == ("2022-10-01", "invalidite")


def test_une_invalidite_nee_apres_l_age_ne_se_substitue_pas(saisies):
    """Une pension d'invalidité qui commencerait après l'âge de la
    substitution n'en a pas : la pension de vieillesse commence au départ."""
    actuel = _actuel(saisies, naissance="1965-06-15", debut="1986-09",
                     liquidation="2029-07", invalidite="2027-12")
    assert not actuel.departs


def test_avant_1983_l_ex_invalide_a_le_taux_de_soixante_cinq_ans(saisies):
    """En 1980, la pension de vieillesse qui remplace la pension d'invalidité
    à soixante ans est calculée au taux de soixante-cinq ans : 50 %, et non
    les 25 % de soixante ans (loi Boulin)."""
    actuel = _actuel(saisies, naissance="1920-03-15", debut="1936-09",
                     liquidation="1982-07", interruptions="1975:1982:invalidite")
    assert actuel.departs[0].date_effet == "1980-04-01"
    assert "taux 50.000%" in _pension(actuel, "regime_general").detail


def test_l_inapte_a_l_aspa_des_son_age(saisies):
    """« L'âge mentionné à l'article L. 815-1 est fixé à soixante-cinq ans. Il
    est abaissé à l'âge prévu à l'article L. 161-17-2 pour les personnes
    mentionnées aux 2° à 5° de l'article L. 351-8 » (R. 815-1, de 2011 à
    2023) : né en 1960, l'inapte parti à soixante-deux ans en 2022 a l'ASPA,
    que l'autre n'aura qu'à soixante-cinq."""
    champs = {"naissance": "1960-03-15", "debut": "1999-09", "liquidation": "2022-04",
              "salaire": "0.5"}
    inapte = _actuel(saisies, **champs, inaptitude="oui")
    assert any(a.code == "minimum_vieillesse" for a in inapte.avantages_appliques)
    autre = _actuel(saisies, **champs)
    assert not any(a.code == "minimum_vieillesse" for a in autre.avantages_appliques)


def test_l_age_de_l_aspa_suit_la_version(simulateur):
    """Soixante ans avant 2011, l'âge légal de 2011 à 2023, soixante-deux ans
    depuis ; soixante-cinq ans pour qui n'est pas inapte."""
    moteur = simulateur.scenario_actuel
    for naissance, liquidation, attendu in ((1945, 60.0, 60.0), (1952, 62.0, 60.75),
                                            (1965, 62.0, 62.0)):
        carriere = Carriere.depuis_parcours(
            annee_naissance=naissance, sexe="H", mois_naissance=6,
            metiers=[Metier("salarie_prive_non_cadre", 21.0)],
            age_liquidation=liquidation, macro=simulateur.macro,
            invalidite={"pension": None, "inaptitude": True, "radiation": None})
        assert invalidite.age_de_l_aspa(moteur, carriere) == attendu, naissance
        valide = Carriere.depuis_parcours(
            annee_naissance=naissance, sexe="H", mois_naissance=6,
            metiers=[Metier("salarie_prive_non_cadre", 21.0)],
            age_liquidation=liquidation, macro=simulateur.macro)
        assert invalidite.age_de_l_aspa(moteur, valide) == 65.0


# -- le plancher de la pension substituée ----------------------------------------

#: L'allocation aux vieux travailleurs salariés du 1er janvier 2022, 3 566,43 €
#: par an (circulaire Cnav n° 2022/3, barème de la Cnav).
AVTS_JANVIER_2022 = 3_566.43


def _ex_invalide(simulateur, naissance, debut, salaire, invalidite, liquidation,
                 declaree=None) -> Carriere:
    """Un salarié du privé né le 15 mars, que sa carrière finit en invalidité
    (``invalidite``, les années), ou dont la pension se déclare (``declaree``)."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=3, jour_naissance=15, sexe="H",
        metiers=[Metier("salarie_prive_non_cadre", debut, niveau_salaire=salaire)],
        age_liquidation=liquidation, macro=simulateur.macro,
        interruptions={annee: "invalidite" for annee in invalidite},
        invalidite=declaree)


def _general(simulateur, carriere):
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return resultat, next(p for p in resultat.pensions_par_regime
                          if p.regime == "regime_general")


def _pension_d_invalidite_a_la_main(simulateur, carriere, debut: int, effet, taux: float):
    """La pension d'invalidité que l'invalide touchait à la date d'effet de sa
    pension de vieillesse, refaite depuis les textes : « 30 % [ou 50 %] du
    salaire annuel moyen correspondant aux cotisations versées au cours des
    dix années civiles d'assurance dont la prise en considération est la plus
    avantageuse », comprises entre 1947 et l'interruption de travail (R. 341-4,
    R. 341-5 ; décret n° 45-0179, article 59), chaque salaire « dans la limite
    du plafond » et revalorisé par les coefficients des salaires (article 59,
    2) ; puis revalorisée comme les pensions, de son année à la date d'effet
    (L. 341-6)."""
    from datetime import date

    macro = simulateur.macro
    revalorises = sorted(
        (min(ligne.revenu, macro.plafond_securite_sociale(ligne.annee) * ligne.fraction_annee)
         * macro.coefficient_revalorisation_portee_au_compte(ligne.annee, debut, 1)
         for ligne in carriere.lignes
         if 1948 <= ligne.annee < debut and ligne.type_periode == "emploi"),
        reverse=True)[:10]
    # Aucune de ces fenêtres ne passe janvier 2020, la seule revalorisation
    # par tranche : le montant de décembre 2019 n'y a pas à se dire.
    coefficient, _ = simulateur.scenario_actuel.revalorisations_pensions.generale(
        date(debut, 1, 1), date(*effet, 1), False, None)
    return taux * sum(revalorises) / len(revalorises) * coefficient


def test_l_ex_invalide_est_porte_a_l_avts(simulateur):
    """« La pension de vieillesse substituée à une pension d'invalidité ne peut
    être inférieure au montant de l'allocation aux vieux travailleurs
    salariés » (L. 341-15) : la retraite au taux de 50 %, portée au minimum
    contributif, « est comparée au montant entier de l'AVTS, si la date
    d'effet de la pension d'invalidité se situe à partir du 31 mai 1983 [...]
    Le montant le plus élevé est servi » (circulaire Cnav n° 2018-18, 1.3).
    Seize mois au demi-salaire, puis invalide de 2009 à ses soixante-deux ans :
    58 trimestres, une pension et un minimum contributif sous l'AVTS, servie
    entière le 1er avril 2022."""
    carriere = _ex_invalide(simulateur, 1960, 47.5, 0.5, range(2009, 2023), 62.0)
    assert facade.fait(carriere, "pension_d_invalidite").debut == DateMois(2009, 1)
    resultat, general = _general(simulateur, carriere)
    assert carriere.date_liquidation == DateMois(2022, 4)
    assert general.montant == pytest.approx(AVTS_JANVIER_2022, abs=0.01)
    assert "plancher de la pension substituée" in general.detail
    plancher, = (a for a in resultat.avantages_appliques
                 if a.libelle == "Plancher de la pension substituée")
    # Le plancher est un minimum : la réversion se calcule sans lui, comme
    # sans le minimum contributif (MINIMA_REVERSES).
    assert plancher.code == "minimum_contributif"
    assert plancher.par_regime == (("regime_general", pytest.approx(plancher.montant)),)
    contributif = next(a for a in resultat.avantages_appliques
                       if a.libelle == "Minimum contributif")
    assert general.montant - plancher.montant - contributif.montant < AVTS_JANVIER_2022


def test_la_pension_d_invalidite_d_avant_juin_1983_reste_un_plancher(simulateur):
    """« Les titulaires d'une pension d'invalidité liquidée avant le 31 mai 1983
    peuvent prétendre à une pension de vieillesse qui ne peut être inférieure
    à la pension d'invalidité dont bénéficiait l'invalide à cet âge »
    (L. 341-15 ; loi n° 84-575, article 5 ; circulaire Cnav n° 94/84). Né en
    1942, salarié de vingt à quarante ans, invalide depuis 1982 : sa pension
    de vieillesse de 2002 porte sur ses dix-neuf meilleures années, sa pension
    d'invalidité sur ses dix meilleures, à 50 % en deuxième catégorie — qu'il
    n'a pas dite : il ne travaille plus. Déclarée en première catégorie, à
    30 %, elle reste sous sa pension de vieillesse."""
    carriere = _ex_invalide(simulateur, 1942, 20.0, 1.0, range(1982, 2003), 60.0)
    resultat, general = _general(simulateur, carriere)
    assert carriere.date_liquidation == DateMois(2002, 4)
    attendue = _pension_d_invalidite_a_la_main(simulateur, carriere, 1982, (2002, 4), 0.5)
    assert general.montant == pytest.approx(attendue, abs=0.01)
    assert "plancher de la pension substituée" in general.detail
    premiere = _ex_invalide(simulateur, 1942, 20.0, 1.0, range(1982, 2003), 60.0,
                            declaree={"pension": 39 + 10 / 12, "categorie": 1})
    pension = facade.fait(premiere, "pension_d_invalidite")
    assert pension.debut == DateMois(1982, 1)
    assert pension.categorie == 1
    _, servie = _general(simulateur, premiere)
    assert "plancher" not in servie.detail
    assert _pension_d_invalidite_a_la_main(
        simulateur, premiere, 1982, (2002, 4), 0.3) < servie.montant < attendue


def test_la_pension_d_invalidite_de_l_annee_du_depart_n_est_revalorisee_qu_une_fois(simulateur):
    """Né le 15 juin 1918, salarié depuis ses trente-cinq ans, invalide en janvier 1978,
    substitué le 1er juillet : la pension d'invalidité de janvier a reçu la revalorisation du
    1er juillet 1978, une fois, et ses 50 % du salaire annuel moyen restent au-dessus d'une
    pension de vieillesse de cent trimestres (L. 341-6, L. 341-15). Le modèle lit le salaire au
    mois du départ, dont le coefficient a déjà cette revalorisation, à son arrondi près."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1918, mois_naissance=6, jour_naissance=15, sexe="H",
        metiers=[Metier("salarie_prive_non_cadre", 35.0)],
        age_liquidation=60.0, macro=simulateur.macro, interruptions={1978: "invalidite"})
    assert facade.fait(carriere, "pension_d_invalidite").debut == DateMois(1978, 1)
    assert carriere.date_liquidation == DateMois(1978, 7)
    _, general = _general(simulateur, carriere)
    assert "plancher de la pension substituée" in general.detail
    assert general.montant == pytest.approx(
        _pension_d_invalidite_a_la_main(simulateur, carriere, 1978, (1978, 7), 0.5), rel=1e-4)


def test_la_categorie_se_declare_ou_se_presume(simulateur):
    """La catégorie de la pension d'invalidité fixe son taux : « 1°) invalides
    capables d'exercer une activité rémunérée ; 2°) invalides absolument
    incapables d'exercer une profession quelconque ; 3°) [ceux qui ont] recours
    à l'assistance d'une tierce personne » (L. 341-4). Déclarée, elle vaut ;
    sinon, la présomption ``categorie_de_la_pension_d_invalidite`` donne la
    première à qui travaille à l'âge de la substitution, la deuxième à l'autre."""
    categorie_de_la_pension = invalidite.categorie_de_la_pension
    moteur = simulateur.scenario_actuel
    presumee = "categorie_de_la_pension_d_invalidite"
    sans_activite = _ex_invalide(simulateur, 1942, 20.0, 1.0, range(1982, 2003), 60.0)
    assert categorie_de_la_pension(moteur, sans_activite) == (2, presumee)
    qui_travaille = _ex_invalide(simulateur, 1942, 20.0, 1.0, (), 62.0,
                                 declaree={"pension": 39 + 10 / 12})
    assert categorie_de_la_pension(moteur, qui_travaille) == (1, presumee)
    declaree = _ex_invalide(simulateur, 1942, 20.0, 1.0, range(1982, 2003), 60.0,
                            declaree={"pension": 39 + 10 / 12, "categorie": 3})
    assert categorie_de_la_pension(moteur, declaree) == (3, None)
    with pytest.raises(ValueError, match="la catégorie de la pension d'invalidité"):
        _ex_invalide(simulateur, 1942, 20.0, 1.0, range(1982, 2003), 60.0,
                     declaree={"pension": 39 + 10 / 12, "categorie": 4})


#: L'ex-invalide de 1975 substitué en avril 1980 (témoin de simulation
#: ``invalidite_substituee_en_1980``), qui date sa pension d'invalidité.
_SUBSTITUE_EN_1980 = {"naissance": "1920-03-15", "debut": "1936-09", "liquidation": "1982-07",
                      "interruptions": "1975:1982:invalidite", "invalidite": "1975-01"}


def test_la_categorie_dite_au_site_fixe_le_plancher_de_la_pension_substituee(saisies):
    """Né en 1920, salarié depuis 1936, invalide depuis 1975, substitué en
    avril 1980 : il ne travaille plus, et sa pension d'invalidité, présumée de
    deuxième catégorie, à 50 % du salaire annuel moyen de ses dix meilleures
    années d'après 1947 (R. 341-4 ; décret n° 45-0179, article 59), refaite à la
    main, est le plancher de sa pension de vieillesse. La catégorie que la
    saisie dit va au modèle : de troisième, au taux de la deuxième, le même
    plancher, sans présomption ; de première, à 30 %, la pension d'invalidité
    reste sous la pension de vieillesse, servie seule (L. 341-4, L. 341-15)."""
    simulateur = _simulateur(saisies, _SUBSTITUE_EN_1980)
    carriere = saisies.carriere(_SUBSTITUE_EN_1980)
    attendue = _pension_d_invalidite_a_la_main(simulateur, carriere, 1975, (1980, 4), 0.5)

    def servie(**categorie):
        """La pension du régime général à sa date d'effet, et le détail de son
        plancher."""
        actuel = _actuel(saisies, **_SUBSTITUE_EN_1980, **categorie)
        pension = _pension(actuel, "regime_general")
        assert pension.date_effet == "1980-04-01"
        plancher = [a.detail for a in actuel.avantages_appliques
                    if a.libelle == "Plancher de la pension substituée"]
        return pension.montant_a_l_effet, plancher

    presumee, plancher = servie()
    assert presumee == pytest.approx(attendue, abs=0.01)
    assert "de deuxième catégorie présumée :" in plancher[0]
    troisieme, plancher = servie(categorie_invalidite="3")
    assert troisieme == pytest.approx(attendue, abs=0.01)
    assert "de troisième catégorie :" in plancher[0]
    premiere, plancher = servie(categorie_invalidite="1")
    assert plancher == []
    assert _pension_d_invalidite_a_la_main(
        simulateur, carriere, 1975, (1980, 4), 0.3) < premiere < attendue


def test_la_deuxieme_categorie_passe_de_40_a_50_pour_cent_en_1961(simulateur):
    """« Pour les invalides du deuxième groupe, la pension est égale à 40 p 100
    du salaire » (ordonnance de 1945, article 56) ; « à 50 p. 100 » depuis le
    décret n° 61-272 du 28 mars 1961 (article 3), qui majore les pensions
    servies. La troisième catégorie a le taux de la deuxième, sa majoration
    pour tierce personne à part."""
    moteur = simulateur.scenario_actuel
    for jour, taux in (("1960-06-01", [0.3, 0.4, 0.4]), ("1962-01-01", [0.3, 0.5, 0.5]),
                       ("2002-04-01", [0.3, 0.5, 0.5]), ("2027-07-01", [0.3, 0.5, 0.5])):
        version = moteur.invalidites.version("substitution", jour)
        assert version["parametres"]["taux_des_categories"] == taux, jour


# -- les majorations forfaitaires de 1972 à 1982, comparées au plancher --------------

def _servie(simulateur, carriere, resultat, annee: int) -> float:
    """La pension du régime général que « faire vivre » sert au 31 décembre de
    ``annee``."""
    vivante = faire_vivre(simulateur, carriere, resultat, annee)
    return next(r.aujourd_hui for r in vivante.regimes if r.regime == "regime_general")


def _revalorisee(simulateur, effet: DateMois, annee: int) -> float:
    """Ce que les revalorisations des pensions du régime général, seules, font
    d'une pension prise au mois ``effet``, au 31 décembre de ``annee`` : celles
    d'après ce mois, dont ses salaires et son minimum ont déjà le montant."""
    from datetime import date

    return simulateur.scenario_actuel.revalorisations_pensions.generale(
        date(effet.annee, effet.mois, 1), date(annee, 12, 31), False, None)[0]


def _sur_la_duree_maximum(request) -> Simulateur:
    """Le simulateur d'une copie des données où la ligne de liquidation de 1951
    à 1971 du régime général retient au plus quatre-vingt-seize trimestres : une
    carrière qui les a y est liquidée sur la durée maximum de sa date, que
    les majorations forfaitaires de 1972 à 1982 lisent. Aucune carrière du
    modèle, comptée au régime général depuis 1945, n'atteint avant 1975 les
    cent vingt trimestres des données du dépôt."""
    ligne = "  - du: 1951-01-01\n    au: 1972-01-01\n"

    def plafonner(texte: str) -> str:
        liquidation, cotisation = texte.split("\ncotisation:\n")
        assert liquidation.count(ligne) == 1
        return (liquidation.replace(ligne, ligne + "    trimestres_retenus_maximum: 96\n")
                + "\ncotisation:\n" + cotisation)

    copie = facade.donnees_retouchees(
        request, ("96 trimestres retenus de 1951 à 1971",),
        {"reference/regimes/regime_general.yaml": plafonner})
    return facade.simulateur_du_test(request, Parametres(racine_donnees=copie))


def test_les_majorations_de_1972_a_1977_ne_relevent_pas_la_pension_d_invalidite(request):
    """« La majoration forfaitaire de 5 % s'applique uniquement à la pension de
    vieillesse résultant des cotisations. En conséquence, pour les ex-invalides,
    une nouvelle comparaison devrait, en principe, être faite entre cette
    pension de vieillesse majorée et la pension d'invalidité afin de servir le
    montant le plus élevé » (circulaires Cnav n° 2/72, IV, B, n° 15/76 et
    n° 64/77, B) ; les 6 % et les 4 % de 1982 vont à « tous les ex-invalides
    (quel que soit leur groupe) » (n° 79/82, B, 1°). Né en 1909, salarié au
    tiers du salaire moyen depuis 1945, invalide de 1960 à ses soixante ans : sa pension
    de vieillesse d'avril 1969 est portée à sa pension d'invalidité de deuxième
    catégorie. Liquidée sur la durée maximum de sa date — ici quatre-vingt-seize
    trimestres, en copie des données (:func:`_sur_la_duree_maximum`) —, elle
    reçoit les trois 5 %, qui la laissent sous son plancher : le plancher est servi, revalorisé sans eux ; puis les 6 %
    de 1982, qui le relèvent. Déclarée de première catégorie, à 30 %, la pension
    d'invalidité est sous la pension de vieillesse, qui reçoit les quatre."""
    simulateur = _sur_la_duree_maximum(request)
    carriere = _ex_invalide(simulateur, 1909, 36.0, 0.3, range(1960, 1970), 60.0)
    resultat, general = _general(simulateur, carriere)
    assert carriere.date_liquidation == DateMois(1969, 4)
    plancher, = (a for a in resultat.avantages_appliques
                 if a.libelle == "Plancher de la pension substituée")
    base = general.montant - plancher.montant
    trois = 1.05 * 1.05 * 1.05
    assert general.sur_la_duree_maximum
    assert base * trois < general.montant
    assert _servie(simulateur, carriere, resultat, 1978) == pytest.approx(
        general.montant * _revalorisee(simulateur, DateMois(1969, 4), 1978))
    assert _servie(simulateur, carriere, resultat, 1983) == pytest.approx(
        general.montant * 1.06 * _revalorisee(simulateur, DateMois(1969, 4), 1983))

    premiere = _ex_invalide(simulateur, 1909, 36.0, 0.3, range(1960, 1970), 60.0,
                            declaree={"pension": 50 + 10 / 12, "categorie": 1})
    resultat, servie = _general(simulateur, premiere)
    assert "plancher" not in servie.detail
    assert servie.sur_la_duree_maximum
    assert _servie(simulateur, premiere, resultat, 1983) == pytest.approx(
        servie.montant * trois * 1.06 * _revalorisee(simulateur, DateMois(1969, 4), 1983))


def test_les_six_pour_cent_de_1982_ne_relevent_pas_l_avts_de_l_ex_invalide(simulateur):
    """Les majorations forfaitaires « s'appliquaient au montant de base, avant
    comparaison au minimum et au maximum » (exposé de la Cnav « Montant de la
    retraite personnelle ») ; elles ne jouent pas « sur le minimum des
    pensions » (circulaire Cnav n° 2/72, IV, A). Né en 1909, salarié depuis 1945
    à 12 % du salaire moyen, invalide de 1960 à ses soixante ans : sa pension de
    vieillesse d'avril 1969, sur quatre-vingt-six trimestres, est portée au
    minimum entier de l'ex-invalide, l'AVTS, au-dessus de sa pension
    d'invalidité de deuxième catégorie. Les 6 % de décembre 1982 relèvent l'une
    et l'autre, qui restent sous l'AVTS : servie, elle n'a pas les 6 %."""
    moteur = simulateur.scenario_actuel
    carriere = _ex_invalide(simulateur, 1909, 36.0, 0.12, range(1960, 1970), 60.0)
    resultat, general = _general(simulateur, carriere)
    assert carriere.date_liquidation == DateMois(1969, 4)
    avts = moteur.minimum_contributif.avts(1969, 4)[0]
    assert general.montant == pytest.approx(avts, abs=0.01)
    minimum, = (a for a in resultat.avantages_appliques
                if a.libelle == "Pension minimum (AVTS)")
    plancher = invalidite.plancher_de_la_substitution(moteur, carriere, ["regime_general"])
    assert plancher.categorie == 2
    assert max(general.montant - minimum.montant,
               plancher.pension_d_invalidite) * 1.06 < avts
    assert _servie(simulateur, carriere, resultat, 1981) == pytest.approx(
        avts * _revalorisee(simulateur, DateMois(1969, 4), 1981))
    assert _servie(simulateur, carriere, resultat, 1983) == pytest.approx(
        avts * _revalorisee(simulateur, DateMois(1969, 4), 1983))


#: Ce que les requêtes du plancher ne disent pas : les réglages des témoins.
REQUETE_DU_PLANCHER = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "emploi": "cor_2026", "enfants": "0",
    "euros": "2026", "indexation": "triple_lock_inverse", "primes": "0",
    "profil": "ascendant", "projection": "cor_reference", "sexe": "H",
    "statut": "salarie_prive_non_cadre", "stock": "prix", "table": "unisexe",
}


#: Les requêtes que les deux moteurs liquident : le plancher de l'AVTS, deux
#: ans d'emploi d'une carrière que la saisie fait commencer à quarante ans, et
#: la pension d'invalidité de 1982, de deuxième catégorie présumée.
REQUETES_DU_PLANCHER = [
    {"naissance": "1960-03-15", "debut": "2000-03", "liquidation": "2022-04",
     "interruptions": "2000:2006:sans_activite,2009:2022:invalidite", "salaire": "0.5"},
    {"naissance": "1942-03-15", "debut": "1962-03", "liquidation": "2002-04",
     "interruptions": "1982:2002:invalidite", "salaire": "1"},
]


def _les_deux_moteurs(cas: list[dict]) -> list[str]:
    """Ce que le portage écrit de chaque requête — la liquidation, ses étapes
    et le journal, échéance comprise —, en texte, une fois vérifié que c'est
    ce que le témoin des sorties fige (action 161, étape 8c)."""
    import json
    import shutil

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    from outils_sorties import sortie_figee

    requetes = [{**REQUETE_DU_PLANCHER, **requete} for requete in cas]
    obtenus = sortie_figee("comparer-liquidation.mjs", requetes)
    assert not any("erreur" in obtenu for obtenu in obtenus), obtenus
    return [json.dumps(obtenu, ensure_ascii=False) for obtenu in obtenus]


def test_les_deux_moteurs_servent_le_meme_plancher():
    """Chaque étape de la liquidation écrit la même donnée en Python et en
    JavaScript, et chaque requête est portée au plancher."""
    for rang, attendu in enumerate(_les_deux_moteurs(REQUETES_DU_PLANCHER)):
        assert "plancher de la pension substituée" in attendu, rang


def test_les_deux_moteurs_lisent_la_categorie_que_la_saisie_dit():
    """La catégorie que la saisie dit (action 138, étape 4), sur la pension
    d'invalidité de 1982 : chaque étape de la liquidation écrit la même donnée
    en Python et en JavaScript. Dite de troisième, au taux de la deuxième, elle
    reste le plancher ; dite de première, à 30 %, elle n'en est plus un."""
    troisieme, premiere = _les_deux_moteurs([
        {**REQUETES_DU_PLANCHER[1], "invalidite": "1982-01", "categorie_invalidite": categorie}
        for categorie in ("3", "1")])
    assert "plancher de la pension substituée" in troisieme
    assert "plancher de la pension substituée" not in premiere


#: Les requêtes des majorations de 1972 à 1982 comparées au plancher :
#: l'ex-invalide de 1969 porté à l'AVTS ; celui que sa pension d'invalidité de
#: deuxième catégorie relève, et que les 6 % de 1982 relèvent avec elle ; le
#: salarié de 1970 porté à la pension minimum.
REQUETES_DES_MAJORATIONS = [
    {"naissance": "1909-03-15", "debut": "1945-03", "liquidation": "1969-04",
     "interruptions": "1960:1969:invalidite", "salaire": "0.12"},
    {"naissance": "1909-03-15", "debut": "1945-03", "liquidation": "1969-04",
     "interruptions": "1960:1969:invalidite", "salaire": "0.3"},
    {"naissance": "1905-03-15", "debut": "1945-03", "liquidation": "1970-04",
     "salaire": "0.18"},
]


def test_les_deux_moteurs_comparent_les_majorations_au_plancher():
    """Chaque étape de la liquidation et de l'échéance écrit la même donnée en
    Python et en JavaScript : les 6 % de décembre 1982 ne relèvent ni l'AVTS de
    l'ex-invalide ni la pension minimum, et relèvent la pension d'invalidité.
    Le portage lit les planchers de chaque majoration dans son paquet : le cas
    est du niveau ``complet``, que GitHub joue sur le paquet qu'il refait."""
    retire = "plancher sans les majorations forfaitaires de 1972 à 1982"
    a_l_avts, a_l_invalidite, au_minimum = _les_deux_moteurs(REQUETES_DES_MAJORATIONS)
    assert retire in a_l_avts and retire in au_minimum
    assert "plancher de la pension substituée" in a_l_invalidite
    assert retire not in a_l_invalidite


# -- la retraite pour invalidité des fonctionnaires ------------------------------

def test_le_fonctionnaire_radie_pour_invalidite_liquide_a_sa_radiation(saisies):
    """À trente-quatre ans, sept ans de services, invalide à 80 % : la pension
    de la CNRACL à la radiation, sans condition de durée ni décote, portée à
    la moitié du traitement (L. 4, L. 24, L. 30 ; décret n° 2003-1306,
    articles 7, 30, 34 et 39)."""
    actuel = _actuel(saisies, naissance="1985", statut="fonctionnaire_territorial_hospitalier",
                     debut="2012-09", radiation_invalidite="2019-09", taux_invalidite="80",
                     metier2_debut="2019-09", metier2_statut="sans_activite")
    assert actuel.motif_ouverture == "invalidite"
    [depart] = actuel.departs
    assert (depart.date_effet, depart.motif, depart.regimes) == (
        "2019-09-01", "radiation", ("cnracl",))
    detail = _pension(actuel, "cnracl").detail
    assert "taux 75.000%" in detail and "la moitié du traitement (L. 30)" in detail


@pytest.mark.parametrize("taux, au_plancher", [(60, True), (59, False)])
def test_des_1964_soixante_pour_cent_d_invalidite_garantissent_la_moitie_du_traitement(
        saisies, taux, au_plancher):
    """L. 30, du 1er décembre 1964 à 2003 : « Lorsque le fonctionnaire est
    atteint d'une invalidité d'un taux au moins égal à 60 %, le montant de la
    pension [...] ne peut être inférieur à 50 % des émoluments de base ». Radié
    en septembre 1973 après sept ans de services."""
    actuel = _actuel(saisies, naissance="1939", statut="fonctionnaire_territorial_hospitalier",
                     debut="1966-09", radiation_invalidite="1973-09",
                     taux_invalidite=str(taux), metier2_debut="1973-09",
                     metier2_statut="sans_activite")
    pension = _pension(actuel, "cnracl")
    traitement = float(pension.detail.split("SR ")[1].split(" €")[0].replace(",", ""))
    if au_plancher:
        assert pension.montant_a_l_effet == pytest.approx(0.5 * traitement, abs=0.01)
    else:
        assert "(L. 30)" not in pension.detail
        assert pension.montant_a_l_effet < 0.5 * traitement


def test_la_rente_viagere_d_invalidite_et_le_plafond_du_traitement(saisies):
    """Invalide à 70 % du fait du service : la rente viagère s'ajoute à la
    pension portée à la moitié du traitement, et le total, qui le dépasse,
    est ramené au traitement (L. 28, L. 30 ter)."""
    actuel = _actuel(saisies, naissance="1975", statut="fonctionnaire_etat",
                     radiation_invalidite="2020-06", invalidite_imputable="oui",
                     taux_invalidite="70", metier2_debut="2020-06",
                     metier2_statut="sans_activite")
    pension = _pension(actuel, "fonction_publique_etat")
    assert "rente viagère d'invalidité" in pension.detail
    assert "réduite au traitement (L. 30 ter)" in pension.detail
    traitement = float(pension.detail.split("SR ")[1].split(" €")[0].replace(",", ""))
    assert pension.montant_a_l_effet == pytest.approx(traitement)


def test_la_rente_compte_pour_le_tiers_au_dela_du_seuil():
    rente_viagere_d_invalidite = invalidite.rente_viagere_d_invalidite
    assert rente_viagere_d_invalidite(30_000.0, 0.5, 40_000.0) == pytest.approx(15_000.0)
    assert rente_viagere_d_invalidite(70_000.0, 0.5, 40_000.0) == pytest.approx(
        0.5 * (40_000.0 + 30_000.0 / 3.0))
    # Au-delà de dix fois le seuil, rien ne compte plus.
    assert rente_viagere_d_invalidite(900_000.0, 1.0, 40_000.0) == pytest.approx(
        40_000.0 + 360_000.0 / 3.0)


def test_le_minimum_garanti_de_l_invalidite_en_quinziemes(saisies):
    """Dix ans de services, radiée pour invalidité : le minimum garanti est
    dû sans condition de taux plein, en quinzièmes (L. 17, c ; article 22 du
    décret de la CNRACL) ; la même, partie sans invalidité, est décotée et ne
    l'a pas."""
    champs = {"naissance": "1980", "statut": "fonctionnaire_territorial_hospitalier",
              "debut": "2005-09", "salaire": "0.5", "metier2_debut": "2015-09",
              "metier2_statut": "sans_activite"}
    radiee = _pension(_actuel(saisies, **champs, radiation_invalidite="2015-09",
                              taux_invalidite="30"), "cnracl")
    assert "porté au minimum garanti" in radiee.detail
    partie = _pension(_actuel(saisies, **champs), "cnracl")
    assert "minimum garanti" not in partie.detail and "taux 63.750%" in partie.detail


def test_le_fonctionnaire_radie_puis_salarie_a_deux_departs(saisies):
    """Sa pension de fonctionnaire dès la radiation ; le régime général et
    l'Agirc-Arrco à son départ, avec le RAFP, qui n'ouvre qu'à l'âge légal
    (décret n° 2004-569, article 6)."""
    actuel = _actuel(saisies, naissance="1975", statut="fonctionnaire_etat", primes="0.2",
                     radiation_invalidite="2020-06", metier2_debut="2020-06",
                     metier2_statut="salarie_prive_non_cadre")
    premier, second = actuel.departs
    assert (premier.date_effet, premier.motif, premier.regimes) == (
        "2020-06-01", "radiation", ("fonction_publique_etat",))
    assert {"regime_general", "rafp"} <= set(second.regimes)


# -- le départ anticipé des assurés handicapés -------------------------------------

def test_la_saisie_lit_l_incapacite_meme_avant_la_carriere():
    """L'incapacité se date comme un début d'activité, et peut précéder la
    carrière — un handicap de l'enfance — ; l'adresse la rend telle quelle."""
    saisie = _saisie(handicap="1980-03")
    assert _mois(saisie.date_de(saisie.handicap)) == (1980, 3)
    assert saisie.invalidite_declaree() == {
        "pension": None, "inaptitude": False, "radiation": None,
        "handicap": saisie.handicap}
    relue = saisie_du_portage(dict(
        pair.split("=", 1) for pair in saisie.requete().split("&")))
    assert relue.invalidite_declaree() == saisie.invalidite_declaree()
    au_depart = _saisie(handicap="2029-01")
    assert _mois(au_depart.date_de(au_depart.handicap)) == (2029, 1)


#: Un salarié né le 1er juin 1973, handicapé depuis ses vingt et un ans, qui
#: part à cinquante-cinq ans en juin 2028 : entré en avril 2000, il a cotisé
#: 3 + 27 × 4 + 1 = 112 trimestres, la durée requise de sa génération, 172,
#: moins 60 (D. 351-1-5 du 1er septembre 2026).
#: Entrée en octobre 2000 au salaire moyen : 4 798 € valent trois trimestres
#: de 200 heures au SMIC du 1er janvier 2000, 6,207724 € (R. 351-9 CSS :
#: 4 798 / 1 241,54 = 3,9) ; puis 108 de 2001 à 2027, et un en 2028.
NE_EN_1973 = {"naissance": "1973-06-01", "debut": "2000-10", "liquidation": "2028-06",
              "handicap": "1995-01"}


def test_le_handicap_ouvre_le_depart_des_cinquante_cinq_ans_au_taux_plein(saisies):
    """La durée cotisée en situation de handicap ouvre le départ à cinquante-
    cinq ans (L. 351-1-3), au taux plein malgré soixante trimestres manquants
    (L. 351-8, 4° bis), la pension majorée du tiers du rapport de la durée
    cotisée en situation de handicap à la durée d'assurance, 112/112/3 = 0,33
    (D. 351-1-5, II), l'Agirc-Arrco sans coefficient (accord du 17 novembre
    2017, article 84, 3). Un trimestre de moins, et rien ne s'ouvre : entrée
    en novembre 2000, ses 3 199 € n'en valent que deux (3 199 / 1 241,54 =
    2,6)."""
    actuel = _actuel(saisies, **NE_EN_1973)
    assert actuel.liquidation_ouverte and actuel.motif_ouverture == "handicap"
    assert actuel.age_ouverture_opposable == 55.0
    assert (actuel.trimestres_valides, actuel.trimestres_requis) == (112, 172)
    detail = _pension(actuel, "regime_general").detail
    assert "taux 50.000%" in detail and "majoration des assurés handicapés 0.33" in detail
    assert "écrêtée" not in detail
    assert "coefficient" not in _pension(actuel, "arrco").detail
    un_de_moins = _actuel(saisies, **{**NE_EN_1973, "debut": "2000-11"})
    assert un_de_moins.trimestres_valides == 111
    assert un_de_moins.motif_ouverture == "non_ouverte"
    assert "majoration des assurés handicapés" not in _pension(
        un_de_moins, "regime_general").detail
    sans = _actuel(saisies, **{k: v for k, v in NE_EN_1973.items() if k != "handicap"})
    assert sans.motif_ouverture == "non_ouverte"


#: Né le 15 mai 1980, handicapé depuis mai 2005, parti à cinquante-cinq ans en
#: juin 2035, salarié du privé depuis ses trente-cinq ans : 2005 à 2034 et un
#: trimestre de 2035 cotisés en situation de handicap, 121 des 112 qu'il faut
#: (172 moins 60, D. 351-1-5), dont 81 au régime général.
DEVENU_SALARIE = {"naissance": "1980-05-15", "debut": "22", "metier2_debut": "35",
                  "metier2_statut": "salarie_prive_non_cadre", "liquidation": "55"}


def test_le_handicap_ouvre_le_regime_general_que_la_sncf_devance(saisies):
    """La pension de la SNCF s'ouvre à cinquante-quatre ans, l'âge de son
    règlement ; celle du régime général, par la seule durée cotisée en situation
    de handicap (L. 351-1-3) : au taux plein (L. 351-8, 4° bis), majorée de
    81/81/3 = 0,33 (D. 351-1-5, II), l'Agirc-Arrco sans coefficient (accord du 17
    novembre 2017, article 84, 3). Celle de la SNCF garde sa décote : son
    règlement ne lit pas cette incapacité-là."""
    actuel = _actuel(saisies, **DEVENU_SALARIE, statut="agent_sncf", handicap="25")
    detail = _pension(actuel, "regime_general").detail
    assert "taux 50.000% × 81/172, majoration des assurés handicapés 0.33" in detail
    for complementaire in ("arrco", "agirc_arrco"):
        assert "coefficient" not in _pension(actuel, complementaire).detail
    valide = _actuel(saisies, **DEVENU_SALARIE, statut="agent_sncf")
    assert _pension(actuel, "sncf").montant == pytest.approx(_pension(valide, "sncf").montant)


@pytest.mark.parametrize("handicap, coefficient", [
    # « ( 30 / 30 ) x 1 / 3 = 0,33 », l'exemple du Service des retraites de l'État.
    ("1992-01", 0.33),
    # Vingt-cinq de ses trente ans : cent trimestres, des 97 qu'il faut à 58 ans.
    ("1997-01", 0.28),
    # Vingt ans : quatre-vingts trimestres, des 87 qu'il faut à 59 ans.
    ("2002-01", None),
])
def test_le_fonctionnaire_handicape_parti_a_l_age_legal_a_la_majoration(
        saisies, handicap, coefficient):
    """« Une majoration de pension est accordée aux fonctionnaires handicapés visés à l'alinéa
    précédent » (L. 24, I, 5°, du code des pensions), ceux qui « totalisent » la durée ; elle s'ajoute à
    la pension « même si vous ne partez pas de façon anticipée au titre du handicap » (Service des
    retraites de l'État, page du fonctionnaire atteint d'un handicap). Né en janvier 1960, trente ans de
    services, parti à soixante-deux ans : 120/167, sans décote."""
    import re

    pension = _pension(_actuel(
        saisies, naissance="1960-01-01", statut="fonctionnaire_etat", debut="1992-01",
        liquidation="2022-01", handicap=handicap), "fonction_publique_etat")
    assert "taux 75.000% × 120/167" in pension.detail
    traitement = float(re.search(r"SR ([0-9,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert ("majoration des assurés handicapés" in pension.detail) == (coefficient is not None)
    assert pension.montant == pytest.approx(
        traitement * 0.75 * 120 / 167 * (1 + (coefficient or 0)), abs=0.02)


def test_le_policier_parti_a_son_age_a_aussi_la_majoration_du_handicap(saisies):
    """Né en 1975, policier de vingt-deux à cinquante ans, il part à cinquante-cinq ans sans décote (L. 14,
    I) : vingt-huit ans de services et cinq de bonification. Reconnu à vingt-cinq ans, il en a servi
    vingt-cinq en situation de handicap, et le tiers de 25/33 fait 0,25. Le régime général, où il a fini,
    ne lui ouvre que par le handicap : au taux plein, majoré."""
    actuel = _actuel(saisies, naissance="1975-05-15", statut="fonctionnaire_etat_super_actif",
                     debut="22", metier2_debut="50", metier2_statut="salarie_prive_non_cadre",
                     handicap="25", liquidation="55")
    police = _pension(actuel, "fonction_publique_etat").detail
    assert "taux 75.000%" in police and "majoration des assurés handicapés 0.25" in police
    general = _pension(actuel, "regime_general").detail
    assert "taux 50.000% × 21/172, majoration des assurés handicapés 0.33" in general
    assert "coefficient" not in _pension(actuel, "agirc_arrco").detail


@pytest.mark.parametrize("enfants, maximum", [
    # Quatre trimestres de bonification par enfant (L. 12, b) : 152/167, et 0,32.
    ({"enfants": "2", "naissances": "1988-06,1990-06"}, 0.80),
    # Sans enfant, 144/167 et 0,33.
    ({}, 0.75),
])
def test_les_bonifications_portent_a_quatre_vingts_pour_cent_la_pension_majoree(
        saisies, enfants, maximum):
    """« Le total du montant de votre pension avec la majoration ne pourra toutefois pas être supérieur à
    75 % de votre traitement ou 80 % si vous bénéficiez de certaines bonifications » (même page), celles
    de l'article L. 12, dont le dernier alinéa ajoute cinq points au maximum. Trente-six ans de services
    en situation de handicap : la majoration porterait la pension à 90 ou 86 % du traitement."""
    import re

    pension = _pension(_actuel(
        saisies, naissance="1960-01-01", sexe="F", statut="fonctionnaire_etat", debut="1986-01",
        liquidation="2022-01", handicap="1986-01", **enfants), "fonction_publique_etat")
    traitement = float(re.search(r"SR ([0-9,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert "écrêtée à la pension entière" in pension.detail
    assert pension.montant == pytest.approx(maximum * traitement, abs=0.02)


def _fonctionnaire_handicape(simulateur, naissance, metiers, depart, handicap, sexe="H", **options):
    """La pension de l'État de cette carrière, et le traitement dont elle part."""
    import re

    pension = _pension(simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=1, sexe=sexe, metiers=metiers,
        age_liquidation=depart, macro=simulateur.macro, invalidite={"handicap": handicap}, **options)),
        "fonction_publique_etat")
    return pension, float(re.search(r"SR ([0-9,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))


def test_les_annees_a_temps_partiel_comptent_entieres_a_la_majoration_du_fonctionnaire(simulateur):
    """« Un tiers du quotient obtenu en divisant la durée des services accomplis au sens de l'article L. 5
    […] par la durée de services et bonifications admise en liquidation » (R. 33 bis) : « les périodes de
    services accomplies à temps partiel sont comptées pour la totalité de leur durée » à la première
    (L. 5), pour leur fraction à la seconde (L. 11). Trente ans de services, handicapé dès le premier jour,
    dont vingt à mi-temps : vingt ans liquidés, et le tiers de 30/20, 0,50."""
    pension, traitement = _fonctionnaire_handicape(
        simulateur, 1960, [Metier("fonctionnaire_etat", 32.0)], 62.0, 32.0,
        temps_partiel=dict.fromkeys(range(2000, 2020), 0.5))
    assert "× 80/167, majoration des assurés handicapés 0.50" in pension.detail
    assert pension.montant == pytest.approx(traitement * 0.75 * 80 / 167 * 1.5, abs=0.02)


def test_la_majoration_du_fonctionnaire_compte_ses_services_du_mois_de_l_incapacite(simulateur):
    """« La durée des services accomplis […] durant laquelle l'intéressé était atteint d'une
    incapacité permanente » (R. 33 bis). Vingt ans à l'État, de 1985 à 2004, handicapé depuis juillet
    1989 : quinze ans et demi, et le tiers de 62/80, 0,26. Le modèle comptait 1989 entière : 0,27."""
    pension, traitement = _fonctionnaire_handicape(
        simulateur, 1960, [Metier("fonctionnaire_etat", 25.0), Metier("salarie_prive_non_cadre", 45.0)],
        62.0, 29.5)
    assert "× 80/167, majoration des assurés handicapés 0.26" in pension.detail
    assert pension.montant == pytest.approx(traitement * 0.75 * 80 / 167 * 1.26, abs=0.02)


def test_le_conge_d_un_enfant_compte_trois_ans_a_la_majoration_du_fonctionnaire(simulateur):
    """« Dans la limite de trois ans par enfant », le congé parental entre « dans la constitution du droit à
    pension » (L. 9, 1°), que le Service des retraites de l'État met au numérateur, et dans les services
    liquidés. Vingt-quatre ans au service de l'État depuis janvier 2015, dont six en congé, de 2017 à 2022,
    pour un enfant né en 2016 : vingt et un ans, 84 trimestres, sur ces 84 et celui dont l'enfant bonifie
    la pension de sa mère (L. 12, b ter) ; le tiers, 0,33."""
    pension, traitement = _fonctionnaire_handicape(
        simulateur, 1975, [Metier("salarie_prive_non_cadre", 25.0), Metier("fonctionnaire_etat", 40.0)],
        64.0, 30.0, sexe="F", nombre_enfants=1, naissances_enfants=("2016-06-01",),
        interruptions=dict.fromkeys(range(2017, 2023), "education_enfant"))
    assert "× 85/172, majoration des assurés handicapés 0.33" in pension.detail
    assert pension.montant == pytest.approx(traitement * 0.75 * 85 / 172 * 1.33, abs=0.02)


def test_a_temps_plein_la_majoration_du_fonctionnaire_ne_passe_pas_le_tiers(simulateur):
    """Handicapé dès avant son recrutement, il a servi à temps plein de mars 1982 à décembre 1997 : tous ses
    services sont des services accomplis depuis l'incapacité, et le quotient vaut un (R. 33 bis). Ils font
    soixante-trois trimestres et trente jours, que R. 26 néglige aux deux termes : comptés au seul
    numérateur, ils donneraient 0,34."""
    pension, traitement = _fonctionnaire_handicape(
        simulateur, 1960, [Metier("fonctionnaire_etat", 22 + 2 / 12),
                           Metier("salarie_prive_non_cadre", 38.0)], 62.0, 22.0)
    assert "× 63/167, majoration des assurés handicapés 0.33" in pension.detail
    assert pension.montant == pytest.approx(traitement * 0.75 * 63 / 167 * 1.33, abs=0.02)


@pytest.mark.parametrize("entree, trimestres, coefficient", [
    # Trente-six ans de services : la pension majorée d'un tiers passerait 75 % du traitement.
    (30.0, 144, None),
    (40.0, 104, 0.33),
])
def test_la_surcote_s_ajoute_a_la_pension_majoree_du_handicap(
        simulateur, entree, trimestres, coefficient):
    """La surcote « s'applique au montant de la pension liquidée en application des articles L. 13 et
    L. 15 » (L. 14, III), que ne majore pas L. 24 ; et la pension majorée du handicap se compare à celle
    du « pourcentage maximum mentionné à l'article L. 13 » (R. 33 bis, II), que ne porte pas la surcote.
    Né en 1957, au travail et handicapé dès vingt ans, il a ses 166 trimestres avant soixante-deux ans et
    part à soixante-six : seize trimestres de surcote, 20 % de sa pension."""
    pension, traitement = _fonctionnaire_handicape(
        simulateur, 1957, [Metier("salarie_prive_non_cadre", 20.0),
                           Metier("fonctionnaire_etat", entree)], 66.0, 20.0)
    base = traitement * 0.75 * trimestres / 166
    majoree = 0.75 * traitement if coefficient is None else base * (1 + coefficient)
    assert f"× {trimestres}/166, majoration des assurés handicapés 0.33" in pension.detail
    assert "hors surcote" in pension.detail
    assert pension.montant == pytest.approx(majoree + 0.2 * base, abs=0.03)


def test_la_surcote_des_parents_ne_compte_pas_la_majoration_du_handicap(simulateur):
    """Elle se sert « dans les mêmes conditions que celles prévues au III » (L. 14, IV) : sur la pension de
    L. 13. Née en 1975, au travail dès vingt ans, handicapée à trente, fonctionnaire de quarante à
    soixante-quatre ans, deux enfants nés quand elle était salariée : elle a ses 172 trimestres à
    soixante-trois ans, et quatre trimestres de cette surcote, 5 %."""
    pension, traitement = _fonctionnaire_handicape(
        simulateur, 1975, [Metier("salarie_prive_non_cadre", 20.0), Metier("fonctionnaire_etat", 40.0)],
        64.0, 30.0, sexe="F", nombre_enfants=2, naissances_enfants=("2005-06-01", "2007-06-01"))
    assert "× 96/172, majoration des assurés handicapés 0.33, surcote parentale 5.00%" in pension.detail
    assert pension.montant == pytest.approx(traitement * 0.75 * 96 / 172 * (1.33 + 0.05), abs=0.03)


def test_la_pension_entiere_ne_dit_pas_une_majoration_qui_n_ajoute_rien(saisies):
    """Né en 1960, quarante-deux ans de services, tous en situation de handicap, il part à soixante-quatre
    ans : 168 trimestres pour 167, et un de surcote. Sa pension passe déjà le pourcentage maximum de
    L. 13, que la majoration ne peut dépasser (R. 33 bis, II) : elle n'en a pas, et le détail n'en dit
    rien."""
    import re

    pension = _pension(_actuel(
        saisies, naissance="1960-01-01", statut="fonctionnaire_etat", debut="1982-01",
        liquidation="2024-01", handicap="1982-01"), "fonction_publique_etat")
    traitement = float(re.search(r"SR ([0-9,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant == pytest.approx(0.75 * 1.0125 * traitement, abs=0.02)
    assert "handicapés" not in pension.detail


def test_la_majoration_est_ecretee_a_la_pension_entiere(saisies):
    """Cent soixante et un trimestres, tous cotisés en situation de handicap :
    le coefficient vaut 0,33, mais la pension majorée ne dépasse pas celle
    d'une durée entière (D. 351-1-5, II ; circulaire Cnav n° 2026-18, 3.3.1),
    la moitié du salaire annuel moyen."""
    import re

    actuel = _actuel(saisies, naissance="1973-06-01", debut="1992-01",
                     liquidation="2032-06", handicap="1992-01")
    assert actuel.motif_ouverture == "handicap" and actuel.trimestres_valides == 161
    pension = _pension(actuel, "regime_general")
    assert "majoration des assurés handicapés 0.33 écrêtée à la pension entière" in (
        pension.detail)
    sam = float(re.search(r"SR ([0-9,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant == pytest.approx(0.5 * sam, abs=0.01)


def test_avant_2015_l_incapacite_declaree_n_etablit_pas_les_80_pour_cent(saisies):
    """Jusqu'au 31 décembre 2014, le taux exigé est celui de la carte
    d'invalidité, 80 % (D. 351-1-6) : la saisie, qui dit au moins 50 %, ne
    l'établit pas, et rien ne s'ouvre. Trois ans plus tard, la même carrière
    d'une autre génération part : 167 − 80 = 87 trimestres cotisés et
    167 − 60 = 107 validés suffisent à cinquante-sept ans (version de 2015)."""
    en_2012 = _actuel(saisies, naissance="1955-06-01", debut="1985-01",
                      liquidation="2012-06", handicap="1985-01")
    assert base_au_depart_declare(en_2012)["motif_ouverture"] == "non_ouverte"
    en_2015 = _actuel(saisies, naissance="1958-06-01", debut="1988-01",
                      liquidation="2015-06", handicap="1988-01")
    assert en_2015.trimestres_valides == 109
    assert en_2015.motif_ouverture == "handicap" and en_2015.age_ouverture_opposable == 57.0


def test_l_incapacite_donne_le_taux_plein_a_soixante_deux_ans(saisies):
    """Sans la durée du départ anticipé, l'incapacité d'au moins 50 % fait
    partir à soixante-deux ans au taux plein, comme l'inapte (L. 351-1-5,
    L. 351-8, 2°, R. 351-24-3), quand l'âge légal de la génération 1965 ne
    l'ouvre pas encore."""
    champs = {"naissance": "1965-06-15", "debut": "2000-09", "liquidation": "2027-07"}
    actuel = _actuel(saisies, **champs, handicap="2020-01")
    assert actuel.motif_ouverture == "inaptitude" and actuel.age_ouverture_opposable == 62.0
    assert actuel.trimestres_valides < actuel.trimestres_requis
    assert "taux 50.000%" in _pension(actuel, "regime_general").detail
    assert "coefficient" not in _pension(actuel, "arrco").detail
    assert base_au_depart_declare(_actuel(saisies, **champs))["motif_ouverture"] == "non_ouverte"


def test_le_depart_des_handicapes_passe_avant_l_inaptitude(saisies):
    """Entre soixante-deux ans et l'âge légal, les deux portes s'ouvrent ; le
    départ des assurés handicapés, « entre cinquante-neuf ans et l'âge prévu à
    l'article L. 161-17-2 » (D. 351-1-5), majore la pension, que l'inaptitude
    ne majore pas : il l'emporte."""
    actuel = _actuel(saisies, naissance="1966-06-01", debut="1995-01",
                     liquidation="2028-06", handicap="1995-01")
    assert actuel.motif_ouverture == "handicap"
    assert "majoration des assurés handicapés" in _pension(actuel, "regime_general").detail


def test_le_fonctionnaire_handicape_n_a_pas_de_decote(saisies):
    """« Le coefficient de minoration n'est pas applicable aux fonctionnaires
    handicapés dont l'incapacité permanente est au moins égale à un taux fixé
    par décret » (L. 14, I ; D. 14 : 50 %), à tout âge : parti à soixante-
    quatre ans, trois ans avant l'âge d'annulation, sans la durée du départ
    anticipé, il garde 75 % quand l'autre perd douze trimestres de décote."""
    champs = {"naissance": "1966-06-01", "statut": "fonctionnaire_etat",
              "debut": "2000-01", "liquidation": "2030-06"}
    handicape = _actuel(saisies, **champs, handicap="2020-01")
    assert handicape.motif_ouverture == "age_legal"
    assert "taux 75.000%" in _pension(handicape, "fonction_publique_etat").detail
    autre = _actuel(saisies, **champs)
    assert "taux 63.750%" in _pension(autre, "fonction_publique_etat").detail


def test_l_ircantec_sert_le_handicape_sans_coefficient(saisies):
    """« b) Les agents et anciens agents handicapés admis à faire liquider
    leur retraite au régime général en application de l'article L. 351-1-3 »
    n'ont pas de coefficient de réduction (arrêté du 30 décembre 1970,
    article 16)."""
    actuel = _actuel(saisies, **NE_EN_1973, statut="contractuel_public")
    assert actuel.motif_ouverture == "handicap"
    assert "coefficient" not in _pension(actuel, "ircantec").detail


def test_l_age_au_plus_tot_compte_le_depart_des_handicapes(simulateur):
    """L'âge que les cas types et « Mon estimation retraite » lisent : celui
    où la durée cotisée en situation de handicap est réunie, cinquante-cinq
    ans pour qui en a 140 à soixante-deux — au taux plein aussi."""
    def carriere(invalidite=None):
        return Carriere.depuis_parcours(
            1973, "H", [Metier("salarie_prive_non_cadre", 26.0 + 10 / 12, 1.0)], 62.0,
            simulateur.macro, mois_naissance=6, jour_naissance=1, invalidite=invalidite)

    actuel = simulateur.scenario_actuel
    handicape = carriere({"pension": None, "inaptitude": False, "radiation": None,
                          "handicap": 21.0 + 7 / 12})
    assert ouvrir.age_ouverture_droit(actuel, handicape) == pytest.approx(55.0)
    assert ouvrir.age_taux_plein_droit(actuel, handicape) == pytest.approx(55.0)
    assert ouvrir.age_ouverture_droit(actuel, carriere()) > 62.0


@pytest.mark.parametrize("statut, regime", [("artisan", "cancava_avant_1973"),
                                            ("commercant", "organic_avant_1973")])
def test_avant_le_1er_juillet_1984_l_inapte_recoit_ses_droits_d_avant_1973_a_soixante_ans(
        saisies, statut, regime):
    """« au soixantième anniversaire en cas d'inaptitude au travail »
    (décret n° 64-994, article 19, LEGIARTI000006764521, et article 22) ; « à
    soixante ans lorsque le requérant est reconnu inapte au travail » (décret
    n° 66-248, article 15, LEGIARTI000006763977). Né en mars 1918, à son compte
    depuis 1958, parti à soixante ans en avril 1978 sans la durée : reconnu
    inapte, il reçoit ses droits d'avant 1973 dès son départ, entiers ; sinon,
    à soixante-cinq ans, le 1er avril 1983."""
    champs = {"naissance": "1918-03-15", "statut": statut, "debut": "1958-03",
              "liquidation": "1978-04"}
    inapte = _pension(_actuel(saisies, **champs, inaptitude="oui"), regime)
    assert inapte.date_effet is None
    assert inapte.montant > 0 and "coefficient" not in inapte.detail, inapte.detail
    autre = _pension(_actuel(saisies, **champs), regime)
    assert autre.date_effet == "1983-04-01"


@pytest.mark.parametrize("statut, regime", [("artisan", "cancava_avant_1973"),
                                            ("commercant", "organic_avant_1973")])
def test_l_ancien_prisonnier_recoit_ses_droits_d_avant_1973_a_l_age_de_sa_captivite(
        saisies, statut, regime):
    """Décret n° 74-434 du 15 mai 1974 (JO du 16 mai, p. 5257), article 2 :
    les avantages des décrets n° 74-432 et 74-433 (article 2-1 des décrets
    n° 64-993 et 66-247) sont alloués « à partir de : […] Soixante-deux ans
    pour ceux dont la durée de captivité et des services militaires en temps de
    guerre a été de trente à quarante et un mois » ; en 1974, 1975 et 1976,
    pas avant « Soixante-trois ans […] en 1974 ; Soixante deux ans […] en
    1975 ; Soixante et un ans […] en 1976 » (II). Né en mars 1915, parti à
    soixante-deux ans en avril 1977 après trente mois de captivité : ses droits
    d'avant 1973 dès son départ, et non à soixante-cinq ans. Né en mars 1912,
    parti à soixante-deux ans en avril 1974 après cinquante-quatre mois : en
    1974, il lui fallait soixante-trois ans ; en 1975, soixante-deux, qu'il a :
    ses droits entrent en jouissance le 1er janvier 1975, l'année d'entrée en
    jouissance décidant du plancher."""
    def pension(naissance, liquidation, mois):
        champs = {"naissance": naissance, "statut": statut, "debut": "1950-03",
                  "liquidation": liquidation, **({"guerre": str(mois)} if mois else {})}
        return _pension(_actuel(saisies, **champs), regime)
    prisonnier = pension("1915-03-15", "1977-04", 30)
    assert prisonnier.date_effet is None
    assert prisonnier.montant > 0 and "coefficient" not in prisonnier.detail
    assert pension("1915-03-15", "1977-04", 0).date_effet == "1980-04-01"
    assert pension("1912-03-15", "1974-04", 54).date_effet == "1975-01-01"
