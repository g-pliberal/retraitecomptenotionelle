"""Ce que la CNRACL applique, lu au texte.

La passe du 24 septembre 2026 sur la CNRACL (action 89) a lu les pages de la
caisse et sa documentation juridique (juris-cnracl.retraites.fr), interrogé
ses calculettes, puis relu les textes qu'elles appliquent : le décret
n° 2003-1306, le code des pensions (L. 13, L. 14, D. 16-1), le XXIV de
l'article 10 de la loi n° 2023-270. Trois exemples de la caisse entrent aux
témoins officiels ; ce fichier tient les deux règles qu'elle a corrigées, qui
valent pour les trois régimes du code des pensions — l'État, la CNRACL, le
FSPOEIE.

**La carrière longue ouverte avant soixante ans fait lire la durée à la date
d'ouverture.** Le C du XXIV vise « les fonctionnaires civils, autres que ceux
mentionnés aux A et B du présent XXIV, et les militaires remplissant les
conditions de liquidation de la pension avant l'âge de soixante ans » : 169
trimestres pour qui peut liquider à compter du 1er septembre 2023, un de plus
en 2025 et en 2027. Avant, L. 13, III, disait la même chose de tous les
fonctionnaires. Le modèle ne l'opposait qu'au militaire.

**La surcote se compte en durée, non en trimestres civils.** L. 14, III,
retient les « trimestres d'assurance effectués » au-delà de l'âge et de la
durée : la période s'ouvre quand les conditions sont réunies. Le modèle
appliquait la règle du régime général, qui attend le trimestre civil suivant.

**Le traitement d'une pension différée suit les pensions, non le point.** « Le
traitement ou la solde mentionnés à l'article L. 15 sont revalorisés pendant
la période comprise entre la radiation des cadres et la mise en paiement de la
pension, conformément aux dispositions de l'article L. 16 » (L. 25 du code des
pensions ; article 26 du décret n° 2003-1306, article 22 du décret
n° 2004-1056). Le modèle portait le traitement de l'agent parti avant l'âge au
point d'indice des actifs, gelé de 2010 à 2016 : un quart de revalorisations
perdu de 2012 à 2026.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from datetime import date

import pytest

from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.config import RACINE_PROJET

from facade import Carriere, Simulateur, ligne_de, liquider
from outils_traitement import point, point_moyen


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _calculer(simulateur: Simulateur, affiliation: str, naissance: int,
              debut: float, liquidation: float, mois: int = 1, sexe: str = "H",
              jour: int | None = None):
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance, mois_naissance=mois, sexe=sexe,
        affiliation=affiliation, age_debut=debut, age_liquidation=liquidation,
        jour_naissance=jour)
    return carriere, simulateur.scenario_actuel.calculer(carriere)


# -- la durée d'une carrière longue ouverte avant soixante ans ---------------

@pytest.mark.parametrize("affiliation, naissance, mois, liquidation, requis", [
    # Droit ouvert à 58 ans en 2025 : 170 (l'exemple de la CNRACL).
    ("fonctionnaire_territorial_hospitalier", 1967, 1, 58, 170),
    # Le même, parti à 62 ans : la durée reste celle de l'ouverture.
    ("fonctionnaire_territorial_hospitalier", 1967, 1, 62, 170),
    # Ouvert à 58 ans en juin 2024 : 169.
    ("fonctionnaire_etat", 1966, 6, 59, 169),
    ("ouvrier_etat", 1967, 1, 58, 170),
    # Ouvert en 2028 : la durée de la génération, 172.
    ("fonctionnaire_etat", 1970, 1, 58, 172),
    # Ouvert à 59 ans en 2020, avant la loi de 2023 : L. 13, III, la durée
    # des fonctionnaires qui ont soixante ans en 2020, génération 1960.
    ("fonctionnaire_etat", 1961, 1, 59, 167),
])
def test_la_carriere_longue_avant_soixante_ans_lit_la_duree_a_l_ouverture(
        simulateur, affiliation, naissance, mois, liquidation, requis):
    _, resultat = _calculer(simulateur, affiliation, naissance, 15, liquidation, mois)
    assert resultat.motif_ouverture == "carriere_longue"
    assert resultat.trimestres_requis == requis


@pytest.mark.parametrize("naissance, liquidation, ouvert", [
    (1946, 58, False), (1947, 58, False), (1950, 56, False), (1949, 59, True),
])
def test_l_ouvrier_de_l_etat_a_les_portes_des_fonctionnaires(
        simulateur, naissance, liquidation, ouvert):
    """Le jumeau Python : loi n° 2004-1484, article 119, II — L. 25 bis
    « applicable[s] aux ouvriers » de l'État à compter du 1er janvier 2005.
    Voir tests/test_oracle_carriere_longue_fonction_publique.py."""
    _, resultat = _calculer(simulateur, "ouvrier_etat", naissance, 15, liquidation)
    assert resultat.liquidation_ouverte is ouvert
    assert (resultat.motif_ouverture == "carriere_longue") is ouvert


def test_la_condition_de_la_carriere_longue_reste_la_duree_de_la_generation(simulateur):
    """D. 16-1, rédaction du décret n° 2026-345 : la carrière longue s'ouvre à
    qui a cotisé « au moins [la] durée mentionnée à l'article L. 161-17-3 »,
    celle de sa génération. Le fonctionnaire né en 1967 qui n'a que 171
    trimestres cotisés à cinquante-huit ans n'y a pas droit, même si la
    durée que ce droit lui ferait opposer est de 170."""
    _, resultat = _calculer(simulateur, "fonctionnaire_territorial_hospitalier",
                            1967, 15.25, 58)
    assert resultat.motif_ouverture == "non_ouverte"


def test_la_banque_de_france_garde_la_duree_de_sa_generation(simulateur):
    """Elle emprunte le barème de décote de la fonction publique, pas le code
    des pensions : le XXIV ne la vise pas."""
    _, resultat = _calculer(simulateur, "agent_banque_de_france", 1967, 15, 58)
    assert resultat.motif_ouverture == "carriere_longue"
    assert resultat.trimestres_requis == 172


# -- la surcote en durée ------------------------------------------------------

def test_la_surcote_de_la_fonction_publique_se_compte_en_duree(simulateur):
    """Née le 15 avril 1962, à l'âge légal de 62 ans et 6 mois le 15 octobre
    2024, partie le 1er février 2026, à 63 ans et 9 mois révolus : quinze mois
    de services au-delà, du 1er novembre 2024, cinq trimestres entiers de
    surcote, 6,25 %. La règle du régime général en comptait quatre — de
    janvier 2025, trimestre civil qui suit l'âge, à décembre 2025 —, et c'est
    ce que la salariée du privé née le même jour reçoit encore."""
    for affiliation in ("fonctionnaire_etat", "fonctionnaire_territorial_hospitalier",
                        "ouvrier_etat"):
        carriere, resultat = _calculer(simulateur, affiliation, 1962, 20,
                                       63 + 9 / 12, mois=4, sexe="F", jour=15)
        assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == (2026, 2)
        assert resultat.trimestres_requis == 169
        assert resultat.taux_liquidation == pytest.approx(0.75 * (1 + 5 * 0.0125)), affiliation
    _, prive = _calculer(simulateur, "salarie_prive_non_cadre", 1962, 20,
                         63 + 9 / 12, mois=4, sexe="F", jour=15)
    assert prive.taux_liquidation == pytest.approx(0.50 * (1 + 4 * 0.0125))


@pytest.mark.parametrize("affiliation", [
    "fonctionnaire_etat", "fonctionnaire_territorial_hospitalier", "ouvrier_etat"])
def test_les_deux_mois_de_l_annee_d_entree_comptent_dans_la_duree(simulateur, affiliation):
    """Née le 1er mars 1966, entrée en novembre 1988, partie le 1er août 2033. Les 172
    trimestres requis, quarante-trois ans, sont faits le 31 octobre 2031, après l'âge légal :
    restent vingt et un mois, sept trimestres de surcote. Novembre et décembre 1988 ne
    valident aucun trimestre, mais sont dans « la durée des services » (L. 14, I) ; le modèle
    les oubliait, et n'en servait que six."""
    carriere, resultat = _calculer(simulateur, affiliation, 1966, 22 + 8 / 12, 67 + 5 / 12,
                                   mois=3, sexe="F", jour=1)
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == (2033, 8)
    assert resultat.trimestres_requis == 172
    assert resultat.taux_liquidation == pytest.approx(0.75 * (1 + 7 * 0.0125))


def test_un_trimestre_de_duree_prend_le_taux_de_son_dernier_mois(simulateur):
    """Né le 15 janvier 1948, à soixante ans le 15 janvier 2008, parti le 1er
    février 2011 : douze trimestres depuis février 2008, dont trois achevés
    en 2008 à 0,75 % et neuf à 1,25 % — celui de novembre 2008 à janvier
    2009 compris, accompli sous la LFSS pour 2009."""
    _, resultat = _calculer(simulateur, "fonctionnaire_etat", 1948, 20, 63, jour=15)
    assert resultat.taux_liquidation == pytest.approx(0.75 * (1 + 3 * 0.0075 + 9 * 0.0125))


@pytest.mark.parametrize("affiliation", [
    "fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"])
@pytest.mark.parametrize("mois_apres_64_ans, trimestres", [(1, 1), (4, 2), (7, 3), (12, 4)])
def test_de_2004_a_2008_le_trimestre_entame_de_surcote_compte(simulateur, affiliation,
                                                               mois_apres_64_ans, trimestres):
    """L. 14, III, rédaction de la loi n° 2003-775 (LEGIARTI000006362704), en
    vigueur du 1er janvier 2004 au 18 décembre 2008 : le nombre de trimestres
    « de services effectués après le 1er janvier 2004, au-delà de l'âge de
    soixante ans et en sus du nombre de trimestres nécessaires » ; « Le nombre
    de trimestres correspondant est arrondi à l'entier supérieur ». De même le
    décret n° 2003-1306, article 20, II (LEGIARTI000006400883), pour la CNRACL
    (et le décret n° 2004-1056, article 16, pour les ouvriers de l'État). Né le
    1er janvier 1940, entré à vingt ans, il a sa durée depuis 2000 : parti le
    1er août 2004, ses sept mois de services de 2004 font trois trimestres, et
    non les deux entiers qu'en comptent les « trimestres entiers cotisés » de
    la loi n° 2008-1330."""
    carriere, resultat = _calculer(simulateur, affiliation, 1940, 20,
                                   64 + mois_apres_64_ans / 12, jour=1)
    assert (carriere.date_liquidation.annee,
            carriere.date_liquidation.mois) == (2004 + mois_apres_64_ans // 12,
                                                1 + mois_apres_64_ans % 12)
    assert resultat.taux_liquidation == pytest.approx(0.75 * (1 + trimestres * 0.0075))


@pytest.mark.parametrize("affiliation", [
    "fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"])
def test_de_2004_a_2008_le_trimestre_entame_compte_meme_au_dela_de_la_duree_arrondie(
        simulateur, affiliation):
    """Le même texte, quand la durée requise vient d'être atteinte. Né le 1er
    juillet 1941, entré à vingt-cinq ans le 1er juillet 1966, il a ses 150
    trimestres le 1er janvier 2004 ; parti le 1er novembre 2004, il a dix mois
    de services « après le 1er janvier 2004, au-delà de l'âge de soixante ans
    et en sus du nombre de trimestres nécessaires », « arrondi à l'entier
    supérieur » : quatre trimestres. Sa durée d'assurance, 153 trimestres (la
    fraction de trente jours négligée), n'en borne pas le nombre : elle n'est
    que la condition, « supérieure au nombre de trimestres nécessaires »."""
    carriere, resultat = _calculer(simulateur, affiliation, 1941, 25, 60 + 40 / 12,
                                   mois=7, jour=1)
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == (2004, 11)
    assert resultat.trimestres_requis == 150
    assert resultat.taux_liquidation == pytest.approx(0.75 * (1 + 4 * 0.0075))
    # Né le 1er janvier 1944, entré à vingt-deux ans : ses 152 trimestres au
    # 1er janvier 2004, parti le 1er février, un mois de plus ne fait pas une
    # durée « supérieure » : aucune surcote.
    _, juste = _calculer(simulateur, affiliation, 1944, 22, 60 + 1 / 12, jour=1)
    assert juste.trimestres_requis == 152
    assert juste.taux_liquidation == pytest.approx(0.75)


@pytest.mark.parametrize("affiliation", [
    "fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"])
def test_une_pension_du_1er_janvier_2009_arrondit_ses_trimestres_de_2008(
        simulateur, affiliation):
    """Loi n° 2008-1330, article 89, III (JORFARTI000019943457) : les « trimestres
    entiers cotisés » et le 1,25 % (2° et 3° du II) « sont applicables aux
    trimestres d'assurance cotisés et effectués à compter du 1er janvier 2009 » ;
    seul le 1° du II (« d'assurance » au lieu « de service ») attend les
    pensions prenant effet au 1er avril 2009. Les trimestres effectués avant
    2009 gardent donc « arrondi à l'entier supérieur ». Né le 1er février 1948,
    entré à vingt ans, il a ses 160 trimestres à soixante ans, le 1er février
    2008 ; pension du 1er janvier 2009 : onze mois de services en 2008, tous
    effectués avant 2009, font quatre trimestres à 0,75 %, et non trois."""
    carriere, resultat = _calculer(simulateur, affiliation, 1948, 20, 60 + 11 / 12,
                                   mois=2, jour=1)
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == (2009, 1)
    assert resultat.trimestres_requis == 160
    assert resultat.taux_liquidation == pytest.approx(0.75 * (1 + 4 * 0.0075))


# -- la pension différée ------------------------------------------------------

#: Le coefficient du portage, sous un point d'indice qui vaut 1 et note chaque
#: mois où il est lu : ``[coefficient, mois lus]`` pour chaque cas.
_COEFFICIENT_DU_PORTAGE = """
import { readFileSync } from "node:fs";
import { moisDe } from "./moteur/js/chronologie.js";
import { RevalorisationsPensions, coefficientDuDernierTraitement }
  from "./moteur/js/revalorisation.js";
const paquet = JSON.parse(readFileSync("./moteur/donnees.json", "utf8"));
const revalorisationsPensions = new RevalorisationsPensions(paquet);
const rendu = JSON.parse(process.argv[1]).map(([perception, radiation, paiement]) => {
  const lus = [];
  const minimumGaranti = { pointMoyen: () => 1.0,
    pointDuMois: (annee, mois) => { lus.push([annee, mois]); return [1.0, 0]; } };
  return [coefficientDuDernierTraitement({ minimumGaranti, revalorisationsPensions },
    perception, 12, moisDe(radiation), moisDe(paiement)), lus];
});
process.stdout.write(JSON.stringify(rendu));
"""


def _coefficient_traitement_differe(perception: int, radiation: date,
                                    paiement: date) -> tuple[float, list]:
    """Le coefficient du traitement différé, calculé par le portage, et les
    mois où il lit le point d'indice."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage ne se vérifie pas ici")
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", _COEFFICIENT_DU_PORTAGE,
         json.dumps([[perception, radiation.isoformat(), paiement.isoformat()]])],
        cwd=RACINE_PROJET, capture_output=True, text=True, encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr
    ((coefficient, lus),) = json.loads(execution.stdout)
    return coefficient, [tuple(mois) for mois in lus]


def test_le_traitement_differe_prend_les_revalorisations_des_pensions(simulateur):
    """De la radiation au 1er janvier 2012 à la mise en paiement au 1er janvier
    2026 : chaque revalorisation des pensions de l'article L. 161-23-1, celle
    du jour de la mise en paiement comprise — « si la pension est due à compter
    de la date de revalorisation, le traitement servant au calcul de la
    pension bénéficie de la revalorisation des pensions » (CNRACL) —, et en
    2020 le coefficient de L. 161-25, 1 %, la dérogation de 0,3 % ne visant que
    les pensions servies."""
    attendu = 1.0
    for coefficient in (1.021, 1.013, 1.001, 1.008, 1.003, 1.01, 1.004, 1.011,
                        1.04, 1.008, 1.053, 1.022, 1.009):
        attendu *= coefficient
    assert _coefficient_traitement_differe(
        2011, date(2012, 1, 1), date(2026, 1, 1))[0] == pytest.approx(attendu, rel=1e-12)
    # Celle du jour de la radiation n'est pas due, celle du jour de la mise
    # en paiement l'est.
    assert _coefficient_traitement_differe(
        2023, date(2024, 1, 1), date(2025, 1, 1))[0] == pytest.approx(1.022, rel=1e-12)
    assert _coefficient_traitement_differe(
        2018, date(2019, 1, 1), date(2021, 1, 1))[0] == pytest.approx(1.01 * 1.004, rel=1e-12)


def test_avant_2004_la_perequation_puis_les_decrets(simulateur):
    """Radié en 1996, payé en 2005 : le point de décembre 2003 — la péréquation
    faisait suivre le traitement des actifs à toute pension civile —, puis les
    décrets de 2004 et de 2005, celui du 1er janvier 2004 compris."""
    coefficient, lus = _coefficient_traitement_differe(
        1995, date(1996, 1, 1), date(2005, 1, 1))
    assert coefficient == pytest.approx(1.015 * 1.02, rel=1e-12)
    assert lus == [(2003, 12)]


def test_la_pension_differee_est_celle_du_depart_revalorisee(simulateur):
    """Un fonctionnaire de l'État né en 1962, entré à vingt-deux ans, passé au
    privé à cinquante ans, liquide en janvier 2026 : son traitement de
    référence est celui d'une liquidation en janvier 2012, multiplié par les
    revalorisations des pensions depuis. Le modèle le portait au point
    d'indice, 14,9 % plus bas."""
    actuel = simulateur.scenario_actuel
    code = "fonction_publique_etat"
    # Né le 1er janvier : il liquide le jour de ses âges, en janvier.
    differee = Carriere.depuis_parcours(
        annee_naissance=1962, sexe="H", age_liquidation=64, macro=simulateur.macro,
        jour_naissance=1,
        metiers=[Metier(affiliation="fonctionnaire_etat", age_debut=22),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=50)])
    immediate = Carriere.depuis_parcours(
        annee_naissance=1962, sexe="H", age_liquidation=50, macro=simulateur.macro,
        jour_naissance=1,
        metiers=[Metier(affiliation="fonctionnaire_etat", age_debut=22)])
    en_2026 = liquider.salaire_de_reference(actuel,
        code, differee, simulateur.catalogue[code].a_la_date(date_d_effet(differee)), 2026, False)
    en_2012 = liquider.salaire_de_reference(actuel,
        code, immediate, simulateur.catalogue[code].a_la_date(date_d_effet(immediate)), 2012, False)
    revalorisations, _ = actuel.revalorisations_pensions.generale(
        date(2012, 1, 1), date(2026, 1, 1), False, 0.0)
    assert en_2026 == pytest.approx(en_2012 * revalorisations, rel=1e-12)
    point = actuel.minimum_garanti.ratio_point_indice(2012, 2026)
    assert revalorisations / point == pytest.approx(1.149, abs=5e-4)


@pytest.mark.parametrize("affiliation, code", [
    ("fonctionnaire_etat", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier", "cnracl"),
    ("ouvrier_etat", "fspoeie"),
])
def test_le_traitement_differe_suit_les_prix_apres_la_derniere_revalorisation(
        simulateur, affiliation, code):
    """Le traitement est « revalorisé pendant la période comprise entre la date
    de la radiation des cadres et celle de la mise en paiement de la pension »
    comme les pensions (L. 25 du code des pensions, article 26 du décret
    n° 2003-1306, article 22 du décret n° 2004-1056) : né en 1980, parti au
    privé à trente-cinq ans, l'agent qui liquide en 2044 le voit suivre, après
    la revalorisation du 1er janvier 2026, dix-huit années de prix. Le modèle
    l'arrêtait à 2026 : 27 % de pension en moins."""
    actuel = simulateur.scenario_actuel

    def traitement(age: float) -> float:
        carriere = Carriere.depuis_parcours(
            annee_naissance=1980, sexe="H", age_liquidation=age, macro=simulateur.macro,
            jour_naissance=1,
            metiers=[Metier(affiliation=affiliation, age_debut=22),
                     Metier(affiliation="salarie_prive_non_cadre", age_debut=35)])
        return liquider.salaire_de_reference(
            actuel, code, carriere, simulateur.catalogue[code].a_la_date(date_d_effet(carriere)),
            1980 + age, False)

    assert traitement(64) == pytest.approx(
        traitement(46) * simulateur.macro.coefficient_prix(2025, 2043), rel=1e-12)


@pytest.mark.parametrize("affiliation, code", [
    ("fonctionnaire_territorial_hospitalier", "cnracl"),
    ("ouvrier_etat", "fspoeie"),
])
def test_la_cnracl_et_le_fspoeie_ont_la_meme_regle(simulateur, affiliation, code):
    """Article 26 du décret n° 2003-1306, article 22 du décret n° 2004-1056."""
    actuel = simulateur.scenario_actuel
    differee = Carriere.depuis_parcours(
        annee_naissance=1962, sexe="H", age_liquidation=64, macro=simulateur.macro,
        jour_naissance=1,
        metiers=[Metier(affiliation=affiliation, age_debut=22),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=50)])
    immediate = Carriere.depuis_parcours(
        annee_naissance=1962, sexe="H", age_liquidation=50, macro=simulateur.macro,
        jour_naissance=1,
        metiers=[Metier(affiliation=affiliation, age_debut=22)])
    en_2026 = liquider.salaire_de_reference(actuel,
        code, differee, simulateur.catalogue[code].a_la_date(date_d_effet(differee)), 2026, False)
    en_2012 = liquider.salaire_de_reference(actuel,
        code, immediate, simulateur.catalogue[code].a_la_date(date_d_effet(immediate)), 2012, False)
    revalorisations, _ = actuel.revalorisations_pensions.generale(
        date(2012, 1, 1), date(2026, 1, 1), False, 0.0)
    assert en_2026 == pytest.approx(en_2012 * revalorisations, rel=1e-12)


def test_l_ancien_agent_de_la_banque_de_france_a_un_salaire_mene_par_les_pensions(simulateur):
    """Le règlement de la Banque de France n'écrit pas ce que devient le
    salaire d'une pension différée : la règle de la SNCF, de la RATP et des
    industries électriques et gazières lui est prêtée, et non plus les prix
    de chaque année (fiche `dernier_salaire_regimes_speciaux`). Sorti fin
    2011, il part le 1er janvier 2026."""
    actuel = simulateur.scenario_actuel
    banque = Carriere.depuis_parcours(
        annee_naissance=1962, sexe="H", age_liquidation=64, macro=simulateur.macro,
        metiers=[Metier(affiliation="agent_banque_de_france", age_debut=22),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=50)])
    periode = simulateur.catalogue["banque_de_france"].a_la_date(date_d_effet(banque))
    ligne = next(l for l in banque.lignes if l.annee == 2011)
    hausses = (1.021 * 1.013 * 1.001 * 1.008 * 1.003 * 1.01 * 1.004 * 1.011 * 1.04 * 1.008 * 1.053 * 1.022
               * 1.009)
    assert liquider.salaire_de_reference(actuel, "banque_de_france", banque, periode, 2026, False
    ) == pytest.approx(liquider.assiette_de_reference(actuel, periode, ligne_de(banque, ligne)) * hausses)


def test_ni_la_carriere_complete_ni_la_pension_d_avant_2004_ne_bougent(simulateur):
    """Qui liquide en sortant de service n'a pas de pension différée ; une
    pension payée avant 2004 relève de la péréquation."""
    actuel = simulateur.scenario_actuel
    complete = Carriere.depuis_parcours(
        annee_naissance=1962, sexe="H", age_liquidation=64, macro=simulateur.macro,
        jour_naissance=1, metiers=[Metier(affiliation="fonctionnaire_etat", age_debut=22)])
    periode = simulateur.catalogue["fonction_publique_etat"].a_la_date(date_d_effet(complete))
    ligne = next(l for l in complete.lignes if l.annee == 2025)
    assert liquider.salaire_de_reference(actuel,
        "fonction_publique_etat", complete, periode, 2026, False
    ) == pytest.approx(liquider.assiette_de_reference(actuel, periode, ligne_de(complete, ligne))
                       * point(2025, 12) / point_moyen(2025))
    ancienne = Carriere.depuis_parcours(
        annee_naissance=1940, sexe="H", age_liquidation=61, macro=simulateur.macro,
        jour_naissance=1,
        metiers=[Metier(affiliation="fonctionnaire_etat", age_debut=22),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=45)])
    periode_2001 = simulateur.catalogue["fonction_publique_etat"].a_la_date(date_d_effet(ancienne))
    ligne_1984 = next(l for l in ancienne.lignes if l.annee == 1984)
    assert liquider.salaire_de_reference(actuel,
        "fonction_publique_etat", ancienne, periode_2001, 2001, False
    ) == pytest.approx(liquider.assiette_de_reference(actuel, periode_2001, ligne_de(ancienne, ligne_1984))
                       * point(2001, 1) / point_moyen(1984), rel=2e-6)


@pytest.mark.parametrize("code", [
    "cnracl", "fonction_publique_etat", "fspoeie", "canssm_personnel"])
def test_de_2004_a_juin_2011_les_lignes_ne_portent_pas_de_taux_plat_de_decote(code):
    """Décret n° 2003-1306, article 65, III (LEGIARTI000006400937, en vigueur
    au 1er janvier 2004) ; pour l'État, loi n° 2003-775, article 66, III
    (LEGIARTI000006758610), auquel la CANSSM renvoie ; pour les ouvriers de
    l'État, décret n° 2004-1056, article 50, III (LEGIARTI000006781529) : le taux du coefficient de minoration est « Sans
    objet » jusqu'en 2005, puis 0,125 % en 2006, et monte par le tableau
    jusqu'en 2019. Le barème `decote_fonction_publique` le porte ; les
    lignes de 2004 et de 2009 n'ont pas de taux plat à écrire, et le 1,25 %
    qu'elles gardaient était celui de 2015, non le droit de leur temps (relecture du lot 2 de l'étape
    7 de l'action 191, 2 décembre 2026)."""
    import yaml

    fiche = yaml.safe_load(
        (RACINE_PROJET / "data" / "reference" / "regimes" / f"{code}.yaml")
        .read_text(encoding="utf-8"))
    for du in ("2004-01-01", "2009-01-01"):
        # De 2009 à juin 2011, le tableau donne 0,5 % puis 0,625 %, non 1,25 %.
        ligne = next(p for p in fiche["liquidation"] if str(p["du"]) == du)
        assert ligne["bareme_decote"] == "decote_fonction_publique", du
        assert ligne["decote_par_trimestre"] is None, du
