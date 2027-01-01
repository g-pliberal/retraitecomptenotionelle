"""La limite d'âge des agents publics et ses exceptions (action 151, étapes 3
et 4 ;
fiches ``limite_age_fonction_publique``, ``limite_age_militaires``,
``recul_limite_age_enfants``, ``prolongation_activite_carriere_incomplete``,
``prolongation_activite_categorie_active``,
``maintien_en_fonctions_jusqu_a_70_ans`` et
``plafond_limite_age_fonction_publique``).

Le fonctionnaire dont le départ saisi passe sa limite d'âge est radié des
cadres à la limite, reculée de droit pour ses enfants, et prolongée — présumée
demandée et accordée autant que le départ le demande — pour carrière
incomplète, pour l'actif jusqu'à la limite des sédentaires, et pour le
sédentaire jusqu'à soixante-dix ans ; sa pension part de ce jour, et ce qui
suit n'est plus du service. Le militaire prend la limite la plus haute de sa
catégorie. Le portage JavaScript se compare par les témoins de simulation
(``limite_age_*``, ``scripts/construire_temoins.py``).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import LigneRelevee, Metier
from retraite_notionnelle.noyau import carte

import facade
from facade import Carriere, Simulateur, departs, limite_age

PRIVE = "salarie_prive_non_cadre"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _simple(simulateur: Simulateur, statut: str, naissance: int, depart: float,
            **kwargs) -> Carriere:
    """Un assuré né le 15 de son mois, que le test déclare au lieu de le
    présumer (action 135, levier 2) : né un 1er, ses âges se compteraient du
    mois de sa naissance (R. 351-37), et chaque date racontée reculerait d'un
    mois."""
    kwargs.setdefault("jour_naissance", 15)
    return simulateur.carriere_simple(naissance, "H", statut, 22, depart, **kwargs)


def _reculs(radiation) -> list[tuple[str, float, float, bool]]:
    return [(r.nom, r.depuis, round(r.jusqu_a, 4), r.presumee) for r in radiation.reculs]


def test_le_sedentaire_est_maintenu_jusqu_a_soixante_dix_ans_puis_radie(simulateur):
    """Né en 1990, il atteint soixante-sept ans en 2057 : le maintien de L.
    556-1, que le départ à soixante-quinze ans demande, est présumé accordé, et
    il est radié à soixante-dix ans, sa pension partant de ce jour."""
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "fonctionnaire_etat", 1990, 75)
    radiation = limite_age.radiation(moteur, carriere)
    assert (radiation.limite, radiation.age, radiation.version) == (67.0, 70.0, "reforme_2023")
    assert radiation.forcee and radiation.date == carriere.date_de_l_age(70)
    assert _reculs(radiation) == [(limite_age.MAINTIEN, 67.0, 70.0, True)]
    assert [(d.date, sorted(d.regimes), d.motif) for d in departs.departs(moteur, carriere)] \
        == [(radiation.date, ["fonction_publique_etat"], departs.MOTIF_LIMITE)]


def test_la_pension_radiee_ne_compte_pas_les_services_d_apres_la_limite(simulateur):
    """Partir à soixante-quinze ou à quatre-vingt-dix ans sert la pension d'un
    départ à soixante-dix : les services s'arrêtent à la radiation."""
    moteur = simulateur.scenario_actuel

    def a_l_effet(depart: float) -> float:
        resultat = moteur.calculer(_simple(simulateur, "fonctionnaire_etat", 1990, depart))
        return sum(p.montant_a_l_effet or p.montant for p in resultat.pensions_par_regime)

    assert a_l_effet(75) == pytest.approx(a_l_effet(70))
    assert a_l_effet(90) == pytest.approx(a_l_effet(70))
    assert a_l_effet(69) < a_l_effet(70)


def test_avant_la_limite_rien_ne_change(simulateur):
    moteur = simulateur.scenario_actuel
    for depart in (62, 67):
        carriere = _simple(simulateur, "fonctionnaire_etat", 1990, depart)
        assert limite_age.radiation(moteur, carriere) is None
        assert limite_age.radier(moteur, carriere) is carriere


def test_le_maintien_n_est_presume_que_jusqu_au_depart(simulateur):
    """Parti à soixante-neuf ans, le sédentaire n'est pas radié par la limite :
    le maintien présumé le garde jusqu'à son départ, qui date sa pension."""
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "fonctionnaire_etat", 1990, 69)
    radiation = limite_age.radiation(moteur, carriere)
    assert not radiation.forcee and radiation.age == 69.0
    assert _reculs(radiation) == [(limite_age.MAINTIEN, 67.0, 69.0, True)]
    assert departs.departs(moteur, carriere)[0].unique


def test_le_policier_est_prolonge_jusqu_a_la_limite_des_sedentaires(simulateur):
    """Cinquante-sept ans pour la police (L. 556-8), la prolongation pour
    carrière incomplète, dix trimestres, puis celle de l'actif jusqu'à
    soixante-sept ans (L. 556-7) ; pas de maintien jusqu'à soixante-dix."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(moteur, _simple(simulateur, "policier", 1990, 75))
    assert (radiation.classe, radiation.limite, radiation.age) == (
        "police", 57.0, 67.0)
    assert _reculs(radiation) == [
        (limite_age.CARRIERE_INCOMPLETE, 57.0, 59.5, True),
        (limite_age.PROLONGATION_ACTIVE, 59.5, 67.0, True)]


def test_le_parent_de_trois_enfants_a_un_an_de_droit(simulateur):
    """Trois enfants nés à ses trente ans, présumés : aucun n'est à charge à
    soixante-sept ans, mais il en avait trois vivants à cinquante, et son
    recul est de droit ; le maintien le mène ensuite jusqu'à soixante-dix ans,
    sans le dépasser (L. 556-1)."""
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "fonctionnaire_etat", 1990, 75, nombre_enfants=3)
    radiation = limite_age.radiation(moteur, carriere)
    assert radiation.age == 70.0
    assert _reculs(radiation) == [
        (limite_age.RECUL_PARENT_DE_TROIS, 67.0, 68.0, False),
        (limite_age.MAINTIEN, 68.0, 70.0, True)]
    assert [r.nom for r in radiation.presumees] == [limite_age.MAINTIEN]


def test_un_enfant_a_charge_recule_la_limite_d_un_an(simulateur):
    """Un enfant de seize ans quand la limite est atteinte : un an de droit."""
    moteur = simulateur.scenario_actuel
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F", metiers=[Metier("fonctionnaire_etat", 22.0)],
        age_liquidation=75, macro=simulateur.macro, nombre_enfants=1,
        naissances_enfants=("2011-05-01",))
    radiation = limite_age.radiation(moteur, carriere)
    assert _reculs(radiation)[0] == (limite_age.RECUL_ENFANTS, 67.0, 68.0, False)


def test_avant_2023_le_sedentaire_est_radie_a_sa_limite(simulateur):
    """Né en 1952, sa limite est soixante-cinq ans et neuf mois (loi n°
    2010-1330, article 28) : en 2017, aucun maintien jusqu'à soixante-dix ans,
    et sa carrière complète n'ouvre aucune prolongation."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(moteur, _simple(simulateur, "fonctionnaire_etat", 1952, 70))
    assert (radiation.limite, radiation.age, radiation.version, radiation.reculs) == (
        65.75, 65.75, "loi_de_2010", ())


def test_la_loi_de_1975_ramene_la_limite_a_soixante_huit_ans(simulateur):
    """Né en 1912, le sédentaire du corps le plus haut, soixante-dix ans avant
    1976, atteint en 1980 la limite de soixante-huit ans (loi n° 75-1280)."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(moteur, _simple(simulateur, "fonctionnaire_etat", 1912, 72))
    assert (radiation.age, radiation.version) == (68.0, "loi_de_1975")


def test_le_militaire_prend_la_limite_presumee_de_sa_categorie(simulateur):
    """Sans grade saisi, le non-officier a la limite du sous-officier de
    gendarmerie, cinquante-huit ans, et l'officier celle de l'officier des
    armes, cinquante-neuf (L. 4139-16), les corps les plus nombreux ; deux de
    moins avant la loi de 2010, et aucun recul. Décision du propriétaire du
    24 novembre 2026, fiche limite_age_militaires."""
    moteur = simulateur.scenario_actuel
    for statut, naissance, attendue in (("militaire", 1990, 58.0),
                                        ("militaire_officier", 1990, 59.0),
                                        ("militaire_officier", 1940, 57.0)):
        radiation = limite_age.radiation(moteur, _simple(simulateur, statut, naissance, 75))
        assert (radiation.age, radiation.reculs) == (attendue, ()), statut


# --- Action 191, correction n° 5 : le statut général des militaires de 1972
# (loi n° 72-662 du 13 juillet 1972, article 33 et annexe, lus au Journal
# officiel du 14 juillet 1972, p. 7433 et 7440 à 7442).

def test_sous_le_statut_de_1972_le_non_officier_est_radie_a_cinquante_cinq_ans(simulateur):
    """L'annexe du statut, II, écrit les limites des militaires non officiers
    par grade et par corps : « Militaire non officier de la gendarmerie »,
    55 ans. Sans grade ni corps saisis, le modèle présume le sous-officier de
    gendarmerie (fiche ``limite_age_militaires``, présomptions), et non plus la
    plus haute limite de la catégorie, soixante ans, celle des maîtres
    ouvriers.

    Né le 15 janvier 1931, entré à vingt-deux ans, départ saisi à
    cinquante-quatre ans : le 1er février 1985. Il n'aura cinquante-cinq ans
    que le 15 janvier 1986 : il n'est pas radié, et sa pension part de son
    départ. Saisi parti à soixante-deux ans, il est radié à cinquante-cinq
    ans, et sa pension part du 1er février 1986."""
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "militaire", 1931, 54)
    assert carriere.date_liquidation == DateMois(1985, 2)
    assert limite_age.radiation(moteur, carriere) is None
    assert limite_age.radier(moteur, carriere) is carriere
    assert [(d.date, d.motif) for d in departs.departs(moteur, carriere)] == [
        (DateMois(1985, 2), departs.MOTIF_DEPART)]

    radiation = limite_age.radiation(moteur, _simple(simulateur, "militaire", 1931, 62))
    assert (radiation.fiche, radiation.version, radiation.limite, radiation.age,
            radiation.reculs) == ("limite_age_militaires", "statut_de_1972", 55.0, 55.0, ())
    assert radiation.forcee and radiation.date == DateMois(1986, 2)


def test_le_statut_de_1972_vaut_du_14_juillet_1972(simulateur):
    """Article 111, I : « les dispositions de la présente loi entrent en
    vigueur soit immédiatement, soit pour celles d'entre elles dont les
    conditions d'application doivent être fixées par décrets, à la date
    d'entrée en vigueur de ces décrets » ; la loi est publiée le 14 juillet
    1972, jour dont LEGI date ses articles. Né le 13 juillet 1917, le
    non-officier a cinquante-cinq ans la veille : c'est la version d'avant le
    statut, supposée à la même limite, qui le radie. Né le 14 juillet 1917, il
    les a le jour du statut, qui le radie. Leur pension part du 1er août
    1972."""
    moteur = simulateur.scenario_actuel
    veille = limite_age.radiation(moteur, _simple(
        simulateur, "militaire", 1917, 62, mois_naissance=7, jour_naissance=13))
    assert (veille.version, veille.limite, veille.age, veille.date) \
        == ("avant_1972", 55.0, 55.0, DateMois(1972, 8))
    jour_meme = limite_age.radiation(moteur, _simple(
        simulateur, "militaire", 1917, 62, mois_naissance=7, jour_naissance=14))
    assert (jour_meme.version, jour_meme.limite, jour_meme.age, jour_meme.date) \
        == ("statut_de_1972", 55.0, 55.0, DateMois(1972, 8))


def test_le_statut_de_1972_vaut_jusqu_a_son_abrogation_le_1er_juillet_2005(simulateur):
    """La loi n° 2005-270 du 24 mars 2005, article 92, 21°, abroge « La loi n°
    72-662 du 13 juillet 1972 portant statut général des militaires » ; LEGI
    arrête ses articles au 1er juillet 2005. Né le 15 juin 1950, le non-officier
    a cinquante-cinq ans le 15 juin 2005, sous le statut de 1972 encore : radié
    à cinquante-cinq ans, sa pension part du 1er juillet 2005. Né le 15 juillet
    1950, il ne les a que sous le statut de 2005, dont la limite présumée est
    cinquante-six ans : radié le 15 juillet 2006, sa pension part du 1er août
    2006."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(moteur, _simple(
        simulateur, "militaire", 1950, 62, mois_naissance=6))
    assert (radiation.version, radiation.limite, radiation.age, radiation.date) \
        == ("statut_de_1972", 55.0, 55.0, DateMois(2005, 7))
    radiation = limite_age.radiation(moteur, _simple(
        simulateur, "militaire", 1950, 62, mois_naissance=7))
    assert (radiation.version, radiation.limite, radiation.age, radiation.date) \
        == ("loi_de_2005", 56.0, 56.0, DateMois(2006, 8))


def test_sous_le_statut_de_1972_l_officier_a_la_limite_du_colonel_des_armes(simulateur):
    """La loi n° 75-1000 du 30 octobre 1975, article 2, A, 1°, récrit le
    tableau des « Officiers des armes et services autres que les officiers
    techniciens » : à la colonne des « Officiers des armes de l'armée de
    terre », 57 ans à la ligne « Colonel ou capitaine de vaisseau » (Journal
    officiel du 31 octobre 1975, p. 11228). Sans grade saisi, le modèle présume
    l'officier des armes à sa limite la plus haute hors des généraux, et non
    plus le contrôleur général, soixante-quatre ans. Né le 15 janvier 1940,
    l'officier a cinquante-sept ans le 15 janvier 1997 : sa pension part du
    1er février 1997."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(moteur, _simple(simulateur, "militaire_officier", 1940, 75))
    assert (radiation.version, radiation.limite, radiation.age, radiation.date) \
        == ("statut_de_1972", 57.0, 57.0, DateMois(1997, 2))


def test_hors_du_statut_de_1972_la_limite_presumee_du_militaire(simulateur):
    """Avant le 14 juillet 1972, les limites supposées, celles que le statut
    de 1972 donne aux corps présumés : cinquante-cinq ans au non-officier (né
    en 1905, il les a en 1960) et cinquante-sept à l'officier (né en 1900, en
    1957). Depuis le 1er juillet 2005, les cinquante-six ans du sous-officier
    de gendarmerie (né en 1951, il a cinquante-cinq ans en 2006 et cinquante-six
    en 2007) ; depuis la loi de 2010, cinquante-huit ans (né en 1990)."""
    moteur = simulateur.scenario_actuel
    for statut, naissance, attendue in (("militaire", 1905, (55.0, DateMois(1960, 2))),
                                        ("militaire_officier", 1900, (57.0, DateMois(1957, 2))),
                                        ("militaire", 1951, (56.0, DateMois(2007, 2))),
                                        ("militaire", 1990, (58.0, DateMois(2048, 2)))):
        radiation = limite_age.radiation(moteur, _simple(simulateur, statut, naissance, 75))
        assert (radiation.age, radiation.date) == attendue, (statut, naissance)
        assert radiation.limite == radiation.age and radiation.reculs == ()


def test_le_metier_d_apres_la_radiation_part_au_depart_saisi(simulateur):
    """Né le 15 janvier 1990, fonctionnaire jusqu'à soixante-douze ans, puis
    salarié : radié à soixante-dix ans, il touche sa pension de fonctionnaire
    dès lors, et celle du régime général à son départ, à soixante-quinze ans.
    Les années de fonctionnaire d'après la radiation ne sont plus du service."""
    moteur = simulateur.scenario_actuel
    carriere = Carriere.depuis_parcours(
        annee_naissance=1990, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=75, macro=simulateur.macro,
        metiers=[Metier("fonctionnaire_etat", 22.0), Metier("salarie_prive_non_cadre", 72.0)])
    radiation = limite_age.radiation(moteur, carriere)
    assert radiation.forcee and radiation.age == 70.0
    liste = departs.departs(moteur, carriere)
    assert [(d.date, d.motif) for d in liste] == [
        (radiation.date, departs.MOTIF_LIMITE), (carriere.date_liquidation, departs.MOTIF_DEPART)]
    radiee = limite_age.radier(moteur, carriere)
    fonctionnaire = [l.annee for l in radiee.lignes if l.affiliation == "fonctionnaire_etat"]
    assert max(fonctionnaire) == radiation.date.annee
    assert any(l.affiliation == "salarie_prive_non_cadre" for l in radiee.lignes)


@pytest.mark.parametrize("naissance, metiers, depart, attendues", [
    (1980, (("fonctionnaire_territorial_hospitalier", 22.0), ("militaire", 35.0)), 67.0,
     [("cnracl", DateMois(2038, 2), departs.MOTIF_LIMITE),
      ("fonction_publique_etat", DateMois(2038, 2), departs.MOTIF_LIMITE)]),
    (1960, (("militaire", 20.0), ("fonctionnaire_territorial_hospitalier", 40.0)), 72.0,
     [("pension_militaire", DateMois(2000, 1), departs.MOTIF_SORTIE),
      ("cnracl", DateMois(2030, 2), departs.MOTIF_LIMITE)]),
], ids=["territorial_puis_militaire", "militaire_puis_territorial"])
def test_la_limite_d_age_ouvre_la_pension_qui_compte_ses_services(
        simulateur, naissance, metiers, depart, attendues):
    """Né le 15 janvier 1980, territorial puis militaire, radié de l'armée à cinquante-huit ans
    (L. 4139-16) : la pension militaire liquide aussi ses services de territorial (L. 11, 2°, du
    code des pensions), et tout s'ouvre à cette limite. Né le 15 janvier 1960, militaire vingt ans
    puis territorial, radié à soixante-dix ans : il a deux pensions (L. 77), et la militaire est
    servie depuis qu'il a quitté l'armée (L. 24, II), non depuis sa limite d'âge de
    territorial."""
    moteur = simulateur.scenario_actuel
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=depart, macro=simulateur.macro,
        metiers=[Metier(statut, debut) for statut, debut in metiers])
    assert [(regime, d.date, d.motif) for d in departs.departs(moteur, carriere)
            for regime in sorted(d.regimes)] == attendues


@pytest.mark.parametrize("sexe", ["F", "H"])
def test_l_officier_devenu_policier_est_prolonge_comme_un_policier(simulateur, sexe):
    """Né le 15 septembre 1966, officier de vingt-cinq à quarante ans, policier
    ensuite, trois enfants, parti à soixante-quatre ans : cinquante-sept ans (L.
    556-8), un an de droit pour ses trois enfants (L. 556-3), dix trimestres pour
    carrière incomplète (L. 556-5), puis la limite des sédentaires (L. 556-7). La
    durée qui manque à sa carrière se lisait sur son droit de militaire, qui
    relisait sa limite d'âge, sans fin : la page ne s'affichait pas."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1966, mois_naissance=9, jour_naissance=15, sexe=sexe,
        age_liquidation=64, macro=simulateur.macro, nombre_enfants=3,
        metiers=[Metier("militaire_officier", 25.0), Metier("policier", 40.0)])
    radiation = limite_age.radiation(simulateur.scenario_actuel, carriere)
    assert not radiation.forcee and radiation.age == 64.0
    assert _reculs(radiation) == [
        (limite_age.RECUL_PARENT_DE_TROIS, 57.0, 58.0, False),
        (limite_age.CARRIERE_INCOMPLETE, 58.0, 60.5, True),
        (limite_age.PROLONGATION_ACTIVE, 60.5, 64.0, True)]


def _embauche_tard(simulateur, statut: str, embauche: float, depart: float, *suite) -> Carriere:
    """Un salarié du privé né le 15 mai 1981, qui prend ce statut à cet âge."""
    return Carriere.depuis_parcours(
        annee_naissance=1981, mois_naissance=5, jour_naissance=15, sexe="H",
        age_liquidation=depart, macro=simulateur.macro,
        metiers=[Metier("salarie_prive_non_cadre", 22.0), Metier(statut, embauche), *suite])


def _effets(simulateur, carriere) -> dict[str, str]:
    """Le jour où chaque pension commence, « AAAA-MM-JJ »."""
    return {pension.regime: str(pension.date_effet) for pension
            in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}


def _la_pension(simulateur, carriere, regime: str) -> tuple[DateMois, str]:
    """Le mois où la pension de ce régime commence, et le détail de son calcul."""
    moteur = simulateur.scenario_actuel
    (debut,) = [d.date for d in departs.departs(moteur, carriere)
                if d.unique or regime in d.regimes]
    (pension,) = [p for p in moteur.calculer(carriere).pensions_par_regime if p.regime == regime]
    return debut, pension.detail


@pytest.mark.parametrize("de_plus", [0, 1], ids=["a_la_limite", "un_an_apres"])
@pytest.mark.parametrize("statut, embauche, regime, limite", [
    ("icna", 50.0, "fonction_publique_etat", 59.0),
    ("policier", 45.0, "fonction_publique_etat", 57.0),
    ("fonctionnaire_territorial_hospitalier_actif", 50.0, "cnracl", 62.0),
])
def test_la_limite_d_age_ouvre_la_pension_sans_les_services_actifs(
        simulateur, statut, embauche, regime, limite, de_plus):
    """La pension se liquide « Par atteinte de la limite d'âge » (L. 24, I, 6°,
    du code des pensions ; décret n° 2003-1306, article 25, I, 5°), sans les
    dix-sept ans de services actifs que demande le 1° : embauché tard, l'agent
    n'attend pas soixante-quatre ans. Et sa décote s'annule « à la limite d'âge
    de [son] emploi » (L. 14 bis, 4° ; décret n° 2003-1306, article 20-1, 5°).
    Prolongé un an, il part de même, « à la demande de l'agent » (décret n°
    2009-1744, article 6, 2°) ; l'ingénieur du contrôle, que rien ne prolonge
    (L. 556-10), garde la pension de sa limite."""
    carriere = _embauche_tard(simulateur, statut, embauche, limite + de_plus)
    debut, detail = _la_pension(simulateur, carriere, regime)
    assert debut == carriere.date_de_l_age(limite if statut == "icna" else limite + de_plus)
    assert "taux 75.000%" in detail


@pytest.mark.parametrize("statut, regime, annee, mois, taux", [
    # « la limite d'âge du grade détenu par le pensionné » (L. 14, I, 1°).
    ("fonctionnaire_etat_actif", "fonction_publique_etat", 1961, 5, "75.000%"),
    # L. 14 bis, du 1er septembre au 30 décembre 2023 : l'âge légal augmenté de
    # trois ans, pour tout fonctionnaire civil.
    ("fonctionnaire_etat_actif", "fonction_publique_etat", 1961, 10, "56.250%"),
    # Le 4° que la loi n° 2023-1322, article 261, y récrit.
    ("fonctionnaire_etat_actif", "fonction_publique_etat", 1962, 5, "75.000%"),
    # Décret n° 2003-1306, article 20, puis 20-1, sans son 5° jusqu'en 2025.
    ("fonctionnaire_territorial_hospitalier_actif", "cnracl", 1961, 5, "75.000%"),
    ("fonctionnaire_territorial_hospitalier_actif", "cnracl", 1962, 5, "56.250%"),
    ("fonctionnaire_territorial_hospitalier_actif", "cnracl", 1963, 5, "75.000%"),
])
def test_la_limite_d_age_n_annule_la_decote_que_la_ou_le_texte_le_dit(
        simulateur, statut, regime, annee, mois, taux):
    """Embauché à cinquante ans, radié à soixante-deux, l'agent n'a que douze ans
    de services : où la limite d'âge n'annule pas sa décote, elle compte jusqu'à
    soixante-sept ans, vingt trimestres : 75 % × (1 − 20 × 1,25 %) = 56,25 %."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, mois_naissance=mois, jour_naissance=15, sexe="H",
        age_liquidation=62.0, macro=simulateur.macro, metiers=[Metier(statut, 50.0)])
    assert simulateur.scenario_actuel.calculer(carriere).liquidation_ouverte
    debut, detail = _la_pension(simulateur, carriere, regime)
    assert debut == carriere.date_de_l_age(62)
    assert f"taux {taux}" in detail


@pytest.mark.parametrize("statut, regime", [
    ("fonctionnaire_etat_actif", "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier_actif", "cnracl"),
])
def test_la_decote_des_agents_nes_avant_1958_s_annule_comme_avant_la_reforme(
        simulateur, statut, regime):
    """« Par dérogation, pour ceux nés avant le 1er janvier 1958, l'âge
    d'annulation de la décote est celui applicable avant » la réforme (loi n°
    2023-270, article 10, XXIV, E, 1 ; décret n° 2023-435, article 13, II, E) :
    la limite d'âge du grade, que l'agent prolongé jusqu'en novembre 2023 a
    passée. Deux trimestres manquent à sa durée, et la décote lui en comptait la
    minoration : 75 % × (1 − 2 × 1,25 %) = 73,125 %."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1957, mois_naissance=10, jour_naissance=15, sexe="H",
        age_liquidation=66.0, macro=simulateur.macro,
        metiers=[Metier("salarie_prive_non_cadre", 38.0), Metier(statut, 53.0)])
    _, detail = _la_pension(simulateur, carriere, regime)
    assert "taux 75.000%" in detail


def test_qui_part_avant_sa_limite_d_age_attend_l_age_legal(simulateur):
    """La limite d'âge n'ouvre la pension qu'à l'agent qui l'atteint : parti un
    an plus tôt, l'aide-soignant embauché à cinquante ans, qui n'a pas ses
    dix-sept ans de services actifs, attend l'âge de L. 161-17-2, soixante-quatre
    ans, et sa décote compte douze trimestres jusqu'à soixante-sept : 75 % ×
    (1 − 12 × 1,25 %) = 63,75 %."""
    carriere = _embauche_tard(
        simulateur, "fonctionnaire_territorial_hospitalier_actif", 50.0, 61.0)
    debut, detail = _la_pension(simulateur, carriere, "cnracl")
    assert debut == carriere.date_de_l_age(64)
    assert "taux 63.750%" in detail


@pytest.mark.parametrize("reprise", [59.0, 59.0 + 1 / 12], ids=["le_mois_meme", "le_suivant"])
def test_un_metier_pris_a_la_limite_n_ote_pas_la_pension(simulateur, reprise):
    """L'ingénieur du contrôle embauché à quarante-cinq ans, qui prend un emploi
    privé à sa limite, cinquante-neuf ans, est radié par elle : sa pension de
    l'État, entière, est due dès cette cessation d'activité (L. 90 du code des
    pensions), sans attendre qu'il quitte l'autre emploi, à soixante ans."""
    carriere = _embauche_tard(simulateur, "icna", 45.0, 60.0,
                              Metier("salarie_prive_non_cadre", reprise))
    debut, detail = _la_pension(simulateur, carriere, "fonction_publique_etat")
    assert debut == carriere.date_de_l_age(59)
    assert "taux 75.000%" in detail


@pytest.mark.parametrize("statut, embauche, limite, regime", [
    ("policier", 33.0, 57.0, "fonction_publique_etat"),
    ("fonctionnaire_territorial_hospitalier_actif", 50.0, 62.0, "cnracl"),
])
@pytest.mark.parametrize("contrat", [3 / 12, 3.0], ids=["trois_mois", "trois_ans"])
def test_un_contrat_pris_a_la_limite_n_ote_pas_la_pension(
        simulateur, statut, embauche, limite, regime, contrat):
    """L'agent que sa limite d'âge atteint en service devient contractuel : son
    contrat a la sienne, soixante-sept ans, qui n'est pas celle de l'emploi que
    sa pension rémunère. Elle s'ouvre « Par atteinte de la limite d'âge » (L. 24,
    I, 6°, du code des pensions ; décret n° 2003-1306, article 25, I, 5°), et part
    au départ déclaré, sans attendre soixante-quatre ans."""
    carriere = _embauche_tard(simulateur, statut, embauche, limite + contrat,
                              Metier("contractuel_public", limite))
    debut, _ = _la_pension(simulateur, carriere, regime)
    assert debut == carriere.date_liquidation


def test_chaque_emploi_est_radie_a_sa_limite(simulateur):
    """Ingénieur du contrôle jusqu'à soixante et un ans, puis contractuel jusqu'à
    soixante-douze : l'État le radie à cinquante-neuf ans, « sans possibilité de
    report » (L. 556-10 du code général de la fonction publique), et son contrat
    prend fin à soixante-dix (L. 556-11, L. 556-1)."""
    carriere = _embauche_tard(simulateur, "icna", 45.0, 72.0,
                              Metier("contractuel_public", 61.0))
    debuts = {regime: depart.date for depart in departs.departs(
        simulateur.scenario_actuel, carriere) for regime in depart.regimes}
    assert debuts["fonction_publique_etat"] == carriere.date_de_l_age(59)
    assert debuts["regime_general"] == carriere.date_de_l_age(70)


def test_la_seconde_radiation_lit_les_services_que_la_premiere_a_laisses(simulateur):
    """Né le 15 avril 1947, salarié en juin 1974, fonctionnaire territorial de la
    catégorie active en décembre 1986, contractuel en décembre 2011. Sa collectivité
    le radie en novembre 2009, à soixante ans prolongés de dix trimestres (loi
    n° 84-834, article 1-1) ; il ne sert plus jusqu'au contrat. À ses soixante-cinq
    ans, il lui manque plus de dix trimestres sur cent soixante : le contrat se
    prolonge de dix, le plus que permette l'article 6-1, et le régime général part de
    sa fin, le 1er novembre 2014. Comptés avec les vingt-cinq mois d'après la
    radiation, ses services l'auraient arrêté en juin."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1947, mois_naissance=4, jour_naissance=15, sexe="H",
        age_liquidation=68.0, macro=simulateur.macro,
        metiers=[Metier(PRIVE, 27 + 2 / 12),
                 Metier("fonctionnaire_territorial_hospitalier_actif", 39 + 8 / 12),
                 Metier("contractuel_public", 64 + 8 / 12)])
    effets = _effets(simulateur, carriere)
    assert effets["cnracl"] == "2009-11-01"
    assert effets["regime_general"] == "2014-11-01"


def test_deux_emplois_tenus_ensemble_ont_chacun_leur_limite(simulateur):
    """Né le 15 juin 1960, fonctionnaire de l'État, et contractuel en même temps
    depuis ses quarante ans, départ déclaré à soixante et onze ans : les deux
    s'arrêtent à soixante-dix ans, l'un par les articles L. 556-1 et suivants du code
    général de la fonction publique, l'autre par l'article L. 556-11, et les trois
    pensions partent le 1er juillet 2030."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=71.0, macro=simulateur.macro,
        metiers=[Metier("fonctionnaire_etat", 24 + 3 / 12),
                 Metier("contractuel_public", 40 + 3 / 12, cumul=True)])
    effets = _effets(simulateur, carriere)
    assert {effets[regime] for regime in (
        "fonction_publique_etat", "regime_general", "ircantec")} == {"2030-07-01"}


@pytest.mark.parametrize("metiers", [
    [Metier("salarie_prive_cadre", 22 + 7 / 12), Metier("contractuel_public", 60.0, cumul=True)],
    [Metier("contractuel_public", 30.0), Metier(PRIVE, 70 + 1 / 12)],
    [Metier("contractuel_public", 30.0), Metier("profession_liberale", 70 + 1 / 12)],
], ids=["prive_en_meme_temps", "prive_ensuite", "liberal_ensuite"])
def test_la_fin_du_contrat_ne_date_pas_la_pension_de_qui_travaille_encore(simulateur, metiers):
    """« Chaque assuré indique la date à compter de laquelle il désire entrer en
    jouissance de sa pension » (R. 351-37 du code de la sécurité sociale). Né le 15
    février 1960, le contractuel part à soixante-dix ans, sa limite, mais garde ou prend
    un autre métier, et déclare son départ à soixante-douze : ses pensions partent à
    cette date, le 1er mars 2032."""
    moteur = simulateur.scenario_actuel
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=2, jour_naissance=15, sexe="H",
        age_liquidation=72.0, macro=simulateur.macro, metiers=metiers)
    assert limite_age.radiation(moteur, carriere).date == carriere.date_de_l_age(70)
    assert [(d.date, d.motif) for d in departs.departs(moteur, carriere)] \
        == [(DateMois(2032, 3), departs.MOTIF_DEPART)]


@pytest.mark.parametrize("statut, base, demandee, attendue", [
    ("contractuel_public", "regime_general", 71, (DateMois(2031, 7), departs.MOTIF_DEMANDE)),
    ("fonctionnaire_etat", "fonction_publique_etat", 71,
     (DateMois(2030, 7), departs.MOTIF_LIMITE)),
])
def test_la_date_demandee_apres_la_limite_vaut_pour_le_contractuel(
        simulateur, statut, base, demandee, attendue):
    """Né le 15 juin 1960 et entré à trente ans, l'agent public qui se déclare en
    service jusqu'à soixante-douze ans s'arrête à soixante-dix, sa limite, et demande sa
    pension pour ses soixante et onze ans. Celle du contractuel attend la date « à
    compter de laquelle il désire entrer en jouissance » (R. 351-37 du code de la
    sécurité sociale), l'Ircantec avec elle ; celle du fonctionnaire se liquide quand il
    « est radié des cadres par limite d'âge » (L. 24 du code des pensions)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=72.0, macro=simulateur.macro, metiers=[Metier(statut, 30.0)],
        demandes_de_pension={base: demandee})
    parti = next(d for d in departs.departs(simulateur.scenario_actuel, carriere)
                 if base in d.regimes)
    assert (parti.date, parti.motif) == attendue
    assert ("ircantec" in parti.regimes) == (statut == "contractuel_public")


@pytest.mark.parametrize("premier, second", [
    ("contractuel_public", "policier"), ("policier", "contractuel_public")])
def test_la_fin_du_contrat_se_lit_dans_quelque_ordre_que_les_metiers_se_declarent(
        simulateur, premier, second):
    """Né le 15 février 1960, contractuel et policier en même temps, qui se déclare en
    service jusqu'à soixante-douze ans : sa limite d'âge arrête la police avant le
    contrat, qui finit donc le dernier, à soixante-dix ans, et date la pension du régime
    général, dans quelque ordre que les deux métiers se déclarent."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=2, jour_naissance=15, sexe="H",
        age_liquidation=72.0, macro=simulateur.macro,
        metiers=[Metier(premier, 30.0), Metier(second, 31.0, cumul=True)])
    parti = next(depart for depart in departs.departs(simulateur.scenario_actuel, carriere)
                 if "regime_general" in depart.regimes)
    assert (parti.date, parti.motif) == (DateMois(2030, 3), departs.MOTIF_LIMITE)


def test_un_contrat_pris_apres_sa_limite_ne_compte_pas(simulateur):
    """Né le 15 février 1960, cadre du privé qui prend en même temps un contrat
    public en septembre 2030, à soixante-dix ans et demi, l'âge d'où aucun report ne
    mène plus loin (L. 556-11 du code général de la fonction publique) : le contrat
    ne lui vaut aucun service, et le calcul finit."""
    metiers = [Metier("salarie_prive_cadre", 20.0)]
    seul, avec = (Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=2, jour_naissance=15, sexe="H",
        age_liquidation=72.0, macro=simulateur.macro, metiers=liste) for liste in (
            metiers, [*metiers, Metier("contractuel_public", 70 + 7 / 12, cumul=True)]))
    montants = [{pension.regime: round(pension.montant) for pension
                 in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}
                for carriere in (seul, avec)]
    assert "ircantec" not in montants[1]
    assert montants[1] == montants[0]


def test_l_emploi_d_avant_garde_sa_limite_quand_le_dernier_passe_la_sienne(simulateur):
    """Né le 15 mars 1945, policier depuis août 1972, que sa carrière déclare ensuite
    fonctionnaire de l'État en janvier 2011, passé soixante-cinq ans, la limite de cet
    emploi : il ne compte pour rien, et la police l'a radié à la sienne, cinquante-cinq
    ans. Sa pension part le 1er avril 2000, au montant qu'elle a sans l'autre emploi."""
    police = [Metier("policier", 27 + 5 / 12)]
    seul, suivi = (simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=1945, mois_naissance=3, jour_naissance=15, sexe="H",
        age_liquidation=67.0, macro=simulateur.macro, metiers=metiers)).pensions_par_regime
        for metiers in (police, [*police, Metier("fonctionnaire_etat", 65 + 10 / 12)]))
    assert [(p.regime, str(p.date_effet)) for p in suivi] \
        == [("fonction_publique_etat", "2000-04-01")]
    assert [p.montant for p in suivi] == [p.montant for p in seul]


def test_de_deux_emplois_publics_tenus_ensemble_le_second_a_encore_sa_limite(simulateur):
    """Né le 15 juin 1960, ouvrier de l'État depuis septembre 1984, policier en même
    temps depuis septembre 2000, départ déclaré à soixante et onze ans : la police le
    radie à soixante-sept ans, l'atelier à soixante-dix. Leurs services font une seule
    pension, qui part de la fin des derniers, le 1er juillet 2030."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=6, jour_naissance=15, sexe="H",
        age_liquidation=71.0, macro=simulateur.macro,
        metiers=[Metier("ouvrier_etat", 24 + 3 / 12),
                 Metier("policier", 40 + 3 / 12, cumul=True)])
    assert _effets(simulateur, carriere)["fspoeie"] == "2030-07-01"


def test_qui_change_de_metier_peu_avant_sa_limite_n_est_pas_radie_par_elle(simulateur):
    """Né en mai 1981, le même ingénieur prend l'emploi privé en janvier 2040,
    quatre mois avant sa limite : il a quitté l'État de lui-même, et attend
    l'âge de L. 161-17-2, soixante-quatre ans."""
    carriere = _embauche_tard(simulateur, "icna", 45.0, 60.0,
                              Metier("salarie_prive_non_cadre", 58.0 + 8 / 12))
    debut, _ = _la_pension(simulateur, carriere, "fonction_publique_etat")
    assert debut == carriere.date_de_l_age(64)


def test_la_limite_d_age_est_celle_du_dernier_emploi(simulateur):
    """Le militaire né en octobre 1981, engagé à trente ans, quitte l'armée à la
    fin de juillet 2039, avant sa limite de cinquante-huit ans : agent contractuel
    jusqu'en décembre, dont la limite est de soixante-sept ans, il n'est radié par
    aucune des deux. Sa pension militaire, ouverte par ses vingt-sept ans de
    services, part de sa sortie de l'armée (L. 24, II, et L. 90)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1981, mois_naissance=10, jour_naissance=15, sexe="H",
        age_liquidation=64.0, macro=simulateur.macro,
        metiers=[Metier("militaire", 30.0), Metier("contractuel_public", 57.0 + 10 / 12),
                 Metier(PRIVE, 58.0 + 3 / 12)])
    assert limite_age.radiation(simulateur.scenario_actuel, carriere) is None
    debut, _ = _la_pension(simulateur, carriere, "fonction_publique_etat")
    assert debut == DateMois(2039, 8)


def test_un_retour_l_annee_de_la_limite_garde_la_pension_de_la_limite(simulateur):
    """Policier depuis juin 2030, parti trois mois dans le privé, il revient en
    juin 2037 et atteint en fonctions, en octobre, sa limite de cinquante-sept
    ans : elle ouvre sa pension, entière."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1980, mois_naissance=10, jour_naissance=15, sexe="H",
        age_liquidation=57.0 + 1 / 12, macro=simulateur.macro,
        metiers=[Metier(PRIVE, 21.0 + 8 / 12), Metier("policier", 49.0 + 8 / 12),
                 Metier(PRIVE, 56.0 + 5 / 12), Metier("policier", 56.0 + 8 / 12)])
    debut, detail = _la_pension(simulateur, carriere, "fonction_publique_etat")
    assert debut == carriere.date_liquidation == DateMois(2037, 12)
    assert "taux 75.000%" in detail


@pytest.mark.parametrize("statut, limite", [("militaire_officier", 59.0), ("militaire", 58.0)])
def test_l_age_ou_s_ouvre_la_pension_du_militaire_radie_est_sa_limite(simulateur, statut, limite):
    """Resté au-delà, le militaire engagé à quarante-cinq ans est radié à sa
    limite : sa pension s'ouvre à cet âge (L. 24, II), et non à la fin de l'année
    où il l'atteint."""
    carriere = _embauche_tard(simulateur, statut, 45.0, 62.0)
    radiee = limite_age.radier(simulateur.scenario_actuel, carriere)
    ouverture = simulateur.scenario_actuel.calculer(
        facade.liquidee_au(radiee, radiee.date_de_l_age(limite)))
    assert ouverture.liquidation_ouverte
    assert ouverture.age_ouverture_opposable == limite


@pytest.mark.parametrize("premier, regime, attendu", [
    ("fonctionnaire_etat", "fonction_publique_etat", DateMois(1983, 11)),
    ("militaire", "fonction_publique_etat", DateMois(1983, 11)),
    ("militaire", "pension_militaire", DateMois(1974, 10))])
def test_quelques_mois_du_dernier_emploi_suffisent_a_sa_limite(
        simulateur, premier, regime, attendu):
    """Né le 15 octobre 1928, fonctionnaire seize ans, salarié, puis policier deux
    mois avant ses cinquante-cinq ans : sa pension s'ouvre à la limite de ce
    dernier emploi (L. 24, I, 1°), le 1er novembre 1983, bien que l'année aille
    au métier de salarié. Militaire et non fonctionnaire ces seize ans, il en touche la pension
    depuis sa sortie de l'armée, en octobre 1974, où commence le métier de salarié : ces deux mois
    de police n'en changent pas la date (L. 77), et lui en valent une autre, à leur limite."""
    metiers = [Metier(premier, 30.0), Metier(PRIVE, 46.0),
               Metier("policier", 54 + 10 / 12)]
    carriere = Carriere.depuis_parcours(
        annee_naissance=1928, mois_naissance=10, jour_naissance=15, sexe="H", metiers=metiers,
        age_liquidation=72.0, macro=simulateur.macro)
    radiee = limite_age.radier(simulateur.scenario_actuel, carriere)
    debut, _ = _la_pension(simulateur, radiee, regime)
    assert debut == attendu


@pytest.mark.parametrize("mois", [5, 12])
def test_le_releve_presume_radie_qui_change_de_metier_l_annee_de_sa_limite(simulateur, mois):
    """Un relevé ne dit que des années : de l'ingénieur du contrôle qu'il montre
    salarié du privé l'année de ses cinquante-neuf ans, il ne dit pas le mois du
    changement, et le modèle le présume radié par sa limite, qu'il soit né en mai
    ou en décembre."""
    metiers = [(PRIVE, 2003, 2026), ("icna", 2026, 2040), (PRIVE, 2040, 2041)]
    carriere = Carriere.depuis_releve(
        annee_naissance=1981, mois_naissance=mois, jour_naissance=15, sexe="H",
        age_liquidation=60.0, macro=simulateur.macro,
        releve=[LigneRelevee(annee=annee, affiliation=statut, revenu=40000.0, trimestres=4)
                for statut, debut, fin in metiers for annee in range(debut, fin)])
    debut, detail = _la_pension(simulateur, carriere, "fonction_publique_etat")
    assert debut == carriere.date_de_l_age(59)
    assert "taux 75.000%" in detail


@pytest.mark.parametrize("depart", [58.8, 59.4], ids=["la_meme_annee", "l_annee_suivante"])
def test_l_annee_de_la_radiation_n_a_que_les_mois_servis(simulateur, depart):
    """Officier depuis janvier 2002, né le 15 janvier 1956, il atteint sa limite d'âge,
    cinquante-huit ans et deux mois, en mars 2014, avant les quinze ans d'une pension militaire :
    ses services et sa solde s'arrêtent là, et le rétablissement au régime général et à l'Ircantec
    (L. 65) les lui compte comme à qui a quitté l'armée ce jour-là, quand sa carrière l'y montre
    encore jusqu'en novembre 2014, ou en juin 2015."""
    def droits(*ensuite) -> dict:
        carriere = Carriere.depuis_parcours(
            annee_naissance=1956, mois_naissance=1, jour_naissance=15, sexe="H",
            age_liquidation=depart, macro=simulateur.macro,
            metiers=[Metier("militaire_officier", 46.0), *ensuite])
        return {p.regime: p.detail.split(" × coefficient")[0] for p
                in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}

    assert droits() == droits(Metier("sans_activite", 58 + 3 / 12))


def test_le_contractuel_radie_valide_l_annee_sur_son_salaire(simulateur):
    """Cheminot, puis contractuel depuis janvier 1990 et artisan à côté, né en mars 1948, il est
    radié à soixante-cinq ans, en mars 2013, et part en décembre. Son salaire de janvier et
    février, 7 122 €, vaut trois trimestres, un par 1 886 €, deux cents heures de salaire minimum
    à 9,43 € (R. 351-9 du code de la sécurité sociale), et non aucun pour ces deux mois : 95
    trimestres depuis 1990."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1948, mois_naissance=3, jour_naissance=1, sexe="H",
        age_liquidation=65 + 9 / 12, macro=simulateur.macro,
        metiers=[Metier("agent_sncf", 19 + 10 / 12), Metier("contractuel_public", 41 + 10 / 12),
                 Metier("artisan", 46 + 10 / 12, 0.5, cumul=True)])
    generale = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                    if p.regime == "regime_general")
    assert "× 95/160" in generale.detail


def test_deux_emplois_radies_ensemble_ne_se_suivent_pas(simulateur):
    """Contractuel depuis juillet 1987, titulaire d'un second emploi, de front, depuis juin 1988, né
    en août 1952 : radié de l'un et de l'autre, il part en novembre 2020. Les mêmes dix mois font
    trois trimestres, et non trois par emploi : quatre en 1987, trente-deux années, 135."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1952, mois_naissance=8, jour_naissance=1, sexe="H",
        age_liquidation=69 + 4 / 12, macro=simulateur.macro,
        metiers=[Metier("contractuel_public", 34 + 11 / 12, 0.8), Metier(
            "fonctionnaire_territorial_hospitalier", 35 + 10 / 12, 0.2, cumul=True)])
    assert simulateur.scenario_actuel.calculer(carriere).trimestres_valides == 135


def test_radier_est_idempotent(simulateur):
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "fonctionnaire_etat", 1990, 80,
                       mois_naissance=1, jour_naissance=15)
    radiee = limite_age.radier(moteur, carriere)
    assert radiee is not carriere
    assert max(l.annee for l in radiee.lignes) == 2060
    assert limite_age.radier(moteur, radiee) is radiee
    assert limite_age.radiation(moteur, radiee).date == DateMois(2060, 2)
    assert limite_age.radiation(moteur, radiee).forcee


def test_les_statuts_sans_limite_au_modele_n_en_ont_pas(simulateur):
    """Le salarié, l'agent des IEG, le cheminot, l'agent de la Banque de France
    et le mineur recrutés depuis la fermeture de leur régime spécial, salariés
    de droit commun, ne sont pas radiés, ni les régimes spéciaux dont le statut
    n'est pas lu ou n'a pas de limite (étape 6)."""
    moteur = simulateur.scenario_actuel
    for statut, naissance in (("salarie_prive_non_cadre", 1990), ("agent_ieg", 2005),
                              ("agent_sncf", 2000), ("agent_banque_de_france", 2005),
                              ("clerc_de_notaire", 1960), ("mineur", 1995), ("marin", 1990),
                              ("personnel_comedie_francaise", 1990),
                              ("agent_port_strasbourg", 1990)):
        carriere = _simple(simulateur, statut, naissance, 75)
        assert limite_age.radiation(moteur, carriere) is None, statut


# --- Action 151, étape 4 : les contractuels, les ouvriers de l'État, la SNCF
# et la RATP (fiches ``limite_age_contractuels``, ``limite_age_ouvriers_etat``
# et ``limite_age_sncf_ratp``).

def test_le_contractuel_est_maintenu_jusqu_a_soixante_dix_ans(simulateur):
    """L. 556-11 : soixante-sept ans, et, depuis le 14 juin 2023, le maintien
    sur autorisation jusqu'à soixante-dix ans ; ses pensions du régime général
    et de l'Ircantec partent de la fin du contrat."""
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "contractuel_public", 1990, 75)
    radiation = limite_age.radiation(moteur, carriere)
    assert (radiation.fiche, radiation.limite, radiation.age, radiation.version) \
        == (limite_age.FICHE_DES_CONTRACTUELS, 67.0, 70.0, "reforme_2023")
    assert _reculs(radiation) == [(limite_age.MAINTIEN, 67.0, 70.0, True)]
    assert [(d.date, sorted(d.regimes), d.motif) for d in departs.departs(moteur, carriere)] \
        == [(carriere.date_de_l_age(70), ["ircantec", "regime_general"], departs.MOTIF_LIMITE)]


def test_avant_2023_le_contractuel_part_a_sa_limite(simulateur):
    """Né en 1950, il atteint soixante-cinq ans en 2015 : sa limite n'est pas
    relevée (il a eu soixante ans en 2010), et rien ne la prolonge ; avant 2012,
    le maintien de la loi de 1947 s'arrêtait aussi à soixante-cinq ans."""
    moteur = simulateur.scenario_actuel
    for naissance, version in ((1950, "loi_de_2012"), (1940, "loi_de_1947")):
        radiation = limite_age.radiation(
            moteur, _simple(simulateur, "contractuel_public", naissance, 70))
        assert (radiation.limite, radiation.age, radiation.version, radiation.reculs) \
            == (65.0, 65.0, version, ())


def test_en_2022_le_contractuel_ne_en_1955_part_a_soixante_sept_ans(simulateur):
    """Loi n° 2010-1330, article 28, I : « nés à compter du 1er janvier 1955, la
    limite d'âge est fixée à soixante-sept ans » ; né le 15 avril 1955, il
    l'atteint en avril 2022, sous le code général de la fonction publique, avant
    le maintien jusqu'à soixante-dix ans ouvert le 14 juin 2023."""
    radiation = limite_age.radiation(simulateur.scenario_actuel, _simple(
        simulateur, "contractuel_public", 1955, 70, mois_naissance=4))
    assert (radiation.limite, radiation.age, radiation.version, radiation.reculs) \
        == (67.0, 67.0, "code_general_2022", ())


def test_la_limite_atteinte_en_decembre_fait_partir_la_pension_en_janvier(simulateur):
    """Né le 15 août 1951, le contractuel a soixante ans en 2011 : sa limite
    est de soixante-cinq ans et quatre mois (L. 556-11 CGFP, marche du décret
    prévu au II de l'article 28 de la loi n° 2010-1330), atteinte le 15
    décembre 2016 ; ses pensions partent le 1er janvier 2017, comme celles du
    contractuel né le 15 juillet partent le 1er décembre. Le fonctionnaire né
    le 15 décembre 1950, limité à soixante-cinq ans le 15 décembre 2015, est
    radié et pensionné au 1er janvier 2016. La radiation tombée en janvier ne
    doit pas disparaître de la carrière arrêtée à la radiation (balayage de
    l'action 194, piste 4)."""
    moteur = simulateur.scenario_actuel
    for statut, naissance, mois, effet in (
            ("contractuel_public", 1951, 7, "2016-12-01"),
            ("contractuel_public", 1951, 8, "2017-01-01"),
            ("fonctionnaire_etat", 1950, 12, "2016-01-01")):
        carriere = _simple(simulateur, statut, naissance, 70, mois_naissance=mois)
        resultat = moteur.calculer(carriere)
        assert {p.date_effet for p in resultat.pensions_par_regime} == {effet}, \
            (statut, naissance, mois)


def test_l_ouvrier_suit_les_paliers_du_decret_de_2004(simulateur):
    """Né en 1945, l'ouvrier a soixante et un ans et demi en 2006, la limite de
    cette année-là (décret n° 2004-1057, article 2) ; l'insalubre, soixante ans
    en 2005, la sienne (article 3)."""
    moteur = simulateur.scenario_actuel
    for statut, limite in (("ouvrier_etat", 61.5), ("ouvrier_etat_actif", 60.0)):
        radiation = limite_age.radiation(moteur, _simple(simulateur, statut, 1945, 68))
        assert (radiation.fiche, radiation.limite, radiation.age, radiation.version) \
            == (limite_age.FICHE_DES_OUVRIERS, limite, limite, "decret_de_2004")
        assert sorted(radiation.regimes) == ["fspoeie"]


@pytest.mark.parametrize("statut, naissance, mois, limite", [
    ("ouvrier_etat", 1950, 3, 65),
    ("ouvrier_etat", 1951, 8, 65 + 4 / 12),
    ("ouvrier_etat", 1952, 3, 65 + 9 / 12),
    ("ouvrier_etat", 1953, 3, 66 + 2 / 12),
    ("ouvrier_etat", 1954, 3, 66 + 7 / 12),
    ("ouvrier_etat", 1955, 3, 67),
    ("ouvrier_etat_actif", 1956, 3, 60),
    ("ouvrier_etat_actif", 1956, 9, 60 + 4 / 12),
    ("ouvrier_etat_actif", 1957, 3, 60 + 9 / 12),
    ("ouvrier_etat_actif", 1958, 3, 61 + 2 / 12),
    ("ouvrier_etat_actif", 1959, 3, 61 + 7 / 12),
    ("ouvrier_etat_actif", 1960, 3, 62),
])
def test_la_loi_de_2010_releve_la_limite_de_l_ouvrier_par_generation(
        simulateur, statut, naissance, mois, limite):
    """Loi n° 2010-1330, articles 28 et 31 : la limite de soixante-cinq ans
    passe à soixante-sept, celle de soixante à soixante-deux, à raison de quatre
    mois pour qui atteint l'ancien âge d'ouverture, soixante ou cinquante-cinq
    ans, au second semestre 2011, puis de cinq mois par génération jusqu'en
    2014. Une limite atteinte de 2013 à août 2023."""
    radiation = limite_age.radiation(simulateur.scenario_actuel, _simple(
        simulateur, statut, naissance, 72, mois_naissance=mois))
    assert (radiation.fiche, radiation.version) \
        == (limite_age.FICHE_DES_OUVRIERS, "loi_de_2010")
    assert radiation.limite == pytest.approx(limite)


def test_depuis_2023_l_ouvrier_insalubre_est_prolonge_jusqu_a_la_limite_des_autres(simulateur):
    """Né en 1990, l'ouvrier insalubre atteint soixante-deux ans en 2052 : la
    prolongation pour carrière incomplète, puis celle de L. 556-7, que le décret
    lui ouvre depuis le 1er septembre 2023, le mènent à soixante-sept ans ; le
    sédentaire est maintenu jusqu'à soixante-dix ans."""
    moteur = simulateur.scenario_actuel
    actif = limite_age.radiation(moteur, _simple(simulateur, "ouvrier_etat_actif", 1990, 75))
    assert (actif.limite, actif.age) == (62.0, 67.0)
    assert [r.nom for r in actif.reculs] == [limite_age.CARRIERE_INCOMPLETE,
                                            limite_age.PROLONGATION_ACTIVE]
    sedentaire = limite_age.radiation(moteur, _simple(simulateur, "ouvrier_etat", 1990, 75))
    assert (sedentaire.limite, sedentaire.age) == (67.0, 70.0)


def _ouvrier(simulateur, annee: int, mois: int, depart: float, *metiers, **options) -> Carriere:
    """Un ouvrier de l'État né le 15 de ce mois : ses statuts, et l'âge où il les prend."""
    return Carriere.depuis_parcours(
        annee_naissance=annee, mois_naissance=mois, jour_naissance=15, sexe="H",
        age_liquidation=depart, macro=simulateur.macro,
        metiers=[metier if isinstance(metier, Metier) else Metier(*metier) for metier in metiers],
        **options)


@pytest.mark.parametrize("annee, mois, metiers, limite", [
    # « ayant effectivement accompli dix-sept ans de services dans des emplois
    # comportant des risques particuliers d'insalubrité » : embauché à quarante-cinq
    # ans, il les a à soixante-deux ; à cinquante et un, à soixante-huit.
    (1960, 3, [(PRIVE, 22), ("ouvrier_etat_actif", 45)], 62),
    (1960, 3, [(PRIVE, 22), ("ouvrier_etat_actif", 51)], 67),
    # Il les achève à soixante-trois ans, et passe alors sa limite.
    (1960, 3, [(PRIVE, 22), ("ouvrier_etat_actif", 46 + 1 / 12)], 63),
    # Un emploi du privé tenu en même temps n'y change rien.
    (1960, 3, [(PRIVE, 22), Metier("ouvrier_etat_actif", 45.0, cumul=True)], 62),
    # Revenu aux travaux insalubres, il ajoute sept ans aux dix d'avant, à soixante-cinq ans.
    (1960, 3, [("ouvrier_etat_actif", 22), ("ouvrier_etat", 32),
               ("ouvrier_etat_actif", 58 + 1 / 12)], 65),
    # Quel que soit son dernier emploi. Ses quinze ans finissent en février 1997 :
    # la durée « reste fixée à quinze ans » (article 3-1).
    (1960, 3, [("ouvrier_etat_actif", 22), ("ouvrier_etat", 37)], 62),
    (1960, 3, [("ouvrier_etat_actif", 22), ("ouvrier_etat", 36 + 11 / 12)], 67),
    # Quinze ans atteints en 2012, quinze ans et neuf mois exigés (décret n° 2011-2103,
    # article 6) ; atteints en 2015, dix-sept ans.
    (1975, 3, [("ouvrier_etat_actif", 22), ("ouvrier_etat", 37 + 9 / 12)], 62),
    (1975, 3, [("ouvrier_etat_actif", 22), ("ouvrier_etat", 37 + 8 / 12)], 67),
    (1978, 3, [("ouvrier_etat_actif", 22), ("ouvrier_etat", 39)], 62),
    (1978, 3, [("ouvrier_etat_actif", 22), ("ouvrier_etat", 38 + 11 / 12)], 67),
    # Jusqu'en 2012, soixante et un ans et demi en 2006, et soixante en 2005 après
    # quinze ans de travaux insalubres (articles 2 et 3).
    (1945, 6, [(PRIVE, 22), ("ouvrier_etat_actif", 40)], 60),
    (1945, 6, [(PRIVE, 22), ("ouvrier_etat_actif", 50)], 61.5),
    (1945, 6, [("ouvrier_etat_actif", 22), ("ouvrier_etat", 40)], 60),
    # Cinquante-huit ans en 2008 ; il a ses quinze ans à soixante.
    (1948, 3, [(PRIVE, 22), ("ouvrier_etat_actif", 45 + 1 / 12)], 60),
])
def test_la_limite_de_l_ouvrier_tient_a_ses_annees_de_travaux_insalubres(
        simulateur, annee, mois, metiers, limite):
    """« Toutefois, pour le personnel ayant effectivement accompli dix-sept ans de
    services dans des emplois comportant des risques particuliers d'insalubrité, la
    limite d'âge est fixée à soixante-deux ans » (décret n° 2004-1057, article 1er) :
    soixante-sept ans pour qui ne les a pas, fût-il dans un tel emploi, et
    soixante-deux pour qui les a, l'eût-il quitté."""
    radiation = limite_age.radiation(
        simulateur.scenario_actuel, _ouvrier(simulateur, annee, mois, 72, *metiers))
    assert radiation.fiche == limite_age.FICHE_DES_OUVRIERS
    assert radiation.limite == pytest.approx(limite)


@pytest.mark.parametrize("derniere, limite", [(2011, 67.0), (2012, 62.0)])
def test_le_releve_dit_les_annees_de_travaux_insalubres_de_l_ouvrier(
        simulateur, derniere, limite):
    """Un relevé ne dit que des années. Né en 1975, l'ouvrier d'un emploi insalubre depuis
    1997 a ses quinze ans à la fin de 2011, où il en faut quinze et quatre mois (décret
    n° 2011-2103, article 6) : à l'atelier dès 2012, il ne les a pas ; dès 2013, il les a."""
    metiers = [("ouvrier_etat_actif", 1997, derniere + 1), ("ouvrier_etat", derniere + 1, 2045)]
    carriere = Carriere.depuis_releve(
        annee_naissance=1975, mois_naissance=3, jour_naissance=15, sexe="H",
        age_liquidation=70.0, macro=simulateur.macro,
        releve=[LigneRelevee(annee=annee, affiliation=statut, revenu=30000.0, trimestres=4)
                for statut, debut, fin in metiers for annee in range(debut, fin)])
    assert limite_age.radiation(simulateur.scenario_actuel, carriere).limite == limite


def test_la_limite_que_l_ouvrier_atteint_en_achevant_ses_travaux_insalubres_a_ses_reculs(
        simulateur):
    """Né en mars 1970, père de trois enfants, il a ses dix-sept ans de travaux insalubres à
    soixante-trois ans. Sa limite recule d'un an de droit, puis de dix trimestres pour
    carrière incomplète, puis va, à sa demande, jusqu'à soixante-sept ans (L. 556-3,
    L. 556-5 et L. 556-7 du code général de la fonction publique)."""
    carriere = _ouvrier(simulateur, 1970, 3, 72, (PRIVE, 22), ("ouvrier_etat_actif", 46 + 1 / 12),
                        nombre_enfants=3)
    radiation = limite_age.radiation(simulateur.scenario_actuel, carriere)
    assert _reculs(radiation) == [
        (limite_age.RECUL_PARENT_DE_TROIS, 63.0, 64.0, False),
        (limite_age.CARRIERE_INCOMPLETE, 64.0, 66.5, True),
        (limite_age.PROLONGATION_ACTIVE, 66.5, 67.0, True)]


@pytest.mark.parametrize("metiers, limite, radie", [
    ([("ouvrier_etat_actif", 22), ("ouvrier_etat", 42)], 62.0, 67.0),
    ([(PRIVE, 22), ("ouvrier_etat_actif", 55)], 67.0, 70.0),
])
def test_le_maintien_jusqu_a_soixante_dix_ans_suit_la_limite_de_l_ouvrier(
        simulateur, metiers, limite, radie):
    """Depuis le 1er septembre 2023, l'ouvrier dont la limite est de soixante-deux ans
    est prolongé, à sa demande, jusqu'à soixante-sept (L. 556-7 du code général de la
    fonction publique) ; celui dont elle est de soixante-sept ans peut être maintenu
    jusqu'à soixante-dix (L. 556-1). Nés en 1990."""
    radiation = limite_age.radiation(
        simulateur.scenario_actuel, _ouvrier(simulateur, 1990, 3, 75, *metiers))
    assert (radiation.limite, radiation.age) == (limite, radie)


def test_l_ouvrier_reste_a_l_atelier_apres_ses_travaux_insalubres_part_a_leur_limite(simulateur):
    """Né le 15 mars 1955, vingt ans de travaux insalubres, puis l'atelier jusqu'à
    soixante-six ans : sa limite est de soixante ans, ses cinquante-cinq ans tombant avant
    juillet 2011. Il a trente-huit ans et un mois de services, et son droit, ouvert en 2010,
    en demande cent soixante-deux trimestres : il est prolongé des vingt-neuf mois qui
    manquent (loi n° 84-834, article 1-1). Sa pension part le 1er septembre 2017."""
    carriere = _ouvrier(simulateur, 1955, 3, 66, ("ouvrier_etat_actif", 22), ("ouvrier_etat", 42))
    assert _effets(simulateur, carriere) == {"fspoeie": "2017-09-01"}


def test_l_ouvrier_sans_ses_dix_sept_ans_insalubres_attend_l_age_legal(simulateur):
    """Né en mai 1981, salarié à trente ans, embauché à cinquante et parti à soixante-deux,
    douze ans de travaux insalubres : ni l'âge anticipé, ni la limite de soixante-deux ans,
    qui demandent chacun dix-sept ans (décrets n° 2004-1056, article 21, I, 1°, et
    n° 2004-1057, article 1er). Sa pension s'ouvre à soixante-quatre ans, et sa décote
    compte douze trimestres jusqu'à soixante-sept, moins qu'il n'en manque à sa durée :
    75 % × (1 − 12 × 1,25 %) = 63,75 %."""
    carriere = _ouvrier(simulateur, 1981, 5, 62, (PRIVE, 30), ("ouvrier_etat_actif", 50))
    debut, detail = _la_pension(simulateur, carriere, "fspoeie")
    assert debut == carriere.date_de_l_age(64)
    assert "taux 63.750%" in detail


def test_le_cheminot_recrute_avant_2020_a_la_limite_de_sa_generation(simulateur):
    """Né en 1950, il est admis à la retraite à soixante-cinq ans ; né en 1960,
    sa limite est relevée de seize mois (présumé), et le maintien jusqu'à
    soixante-dix ans lui est ouvert depuis le 1er septembre 2023 ; sa pension du
    régime spécial part de la limite."""
    moteur = simulateur.scenario_actuel
    ancien = limite_age.radiation(moteur, _simple(simulateur, "agent_sncf", 1950, 68))
    assert (ancien.fiche, ancien.limite, ancien.age, sorted(ancien.regimes)) \
        == (limite_age.FICHE_SNCF_RATP, 65.0, 65.0, ["sncf"])
    carriere = _simple(simulateur, "agent_sncf", 1960, 75)
    recent = limite_age.radiation(moteur, carriere)
    assert (round(recent.limite, 4), recent.age) == (round(65 + 16 / 12, 4), 70.0)
    assert [d.motif for d in departs.departs(moteur, carriere)] == [departs.MOTIF_LIMITE]


def test_de_1954_a_2010_l_emploi_dit_l_age_de_l_admission_d_office(simulateur):
    """Décrets n° 54-24 et n° 54-23 du 9 janvier 1954, article 3, lus au Journal
    officiel du 10 janvier 1954, p. 421 : l'admission à la retraite est
    prononcée « obligatoirement d'office » à soixante ans pour le roulant de la
    SNCF et l'actif du tableau B de la RATP, à soixante-cinq ans pour les
    autres. Né en 1930, le cheminot les a en 1990, ou en 1995 ; né en 1940,
    l'agent de la RATP en 2000, ou en 2005 : il n'attend plus le 31 janvier 2010."""
    moteur = simulateur.scenario_actuel
    for statut, naissance, regime, limite in (
            ("agent_sncf_conduite", 1930, "sncf", 60), ("agent_sncf", 1930, "sncf", 65),
            ("agent_ratp", 1940, "ratp", 60), ("agent_ratp_tableau_a", 1940, "ratp", 65),
            ("agent_ratp_sedentaire", 1940, "ratp", 65)):
        radiation = limite_age.radiation(moteur, _simple(simulateur, statut, naissance, 72))
        assert (radiation.fiche, radiation.limite, radiation.age, radiation.version,
                sorted(radiation.regimes)) \
            == (limite_age.FICHE_SNCF_RATP, limite, limite, "decrets_de_1954", [regime]), statut
        assert radiation.date == DateMois(naissance + limite, 2), statut



# --- Action 151, étape 6 : les industries électriques et gazières, l'Opéra
# national de Paris et la SEITA (fiches ``limite_age_ieg``,
# ``limite_age_opera`` et ``limite_age_seita``).

def test_l_agent_des_ieg_est_mis_en_inactivite_a_sa_limite(simulateur):
    """Né en 1953, il a soixante-cinq ans en 2018 ; né en 1960, sa limite est
    de soixante-six ans et quatre mois (dispositions transitoires de 2011), et
    le maintien jusqu'à soixante-dix ans lui est ouvert depuis le 1er
    septembre 2023. Né en 1950, il avait cinquante-cinq ans en 2005 : le
    décret n° 54-50 le mettait alors en inactivité (test suivant)."""
    moteur = simulateur.scenario_actuel
    ancien = limite_age.radiation(moteur, _simple(simulateur, "agent_ieg", 1953, 68))
    assert (ancien.fiche, ancien.limite, ancien.age, ancien.version, sorted(ancien.regimes)) \
        == (limite_age.FICHE_IEG, 65.0, 65.0, "decret_de_2011", ["ieg"])
    recent = limite_age.radiation(moteur, _simple(simulateur, "agent_ieg", 1960, 75))
    assert (round(recent.limite, 4), recent.age, recent.version) \
        == (round(66 + 4 / 12, 4), 70.0, "decret_de_2023")
    assert [r.nom for r in recent.reculs] == [limite_age.MAINTIEN]


def test_avant_2008_l_agent_des_ieg_est_mis_en_inactivite_a_l_ouverture_de_ses_droits(simulateur):
    """Décret n° 54-50, article 2 : « l'admission à la retraite est prononcée
    d'office quand l'intéressé a atteint l'âge d'ouverture du droit à pension
    d'ancienneté » s'il a les vingt-cinq ans de services que le statut requiert
    (annexe 3, article 3), et, sinon, à l'âge des sédentaires, soixante ans.
    L'agent des IEG, que le modèle liquide comme actif, ouvre son droit à
    cinquante-cinq ans. Né le 1er janvier 1945 et entré à vingt-deux ans, il a
    cinquante-cinq ans le 1er janvier 2000 : sa pension part de janvier 2000,
    l'âge d'un assuré né le 1er se comptant du mois de sa naissance. Né le 1er
    janvier 1940 et entré le 1er janvier 1972, il réunit ses vingt-cinq ans de
    services le 31 décembre 1996 : sa pension part de janvier 1997, à
    cinquante-sept ans. Entré en 1980, il ne les a pas à soixante ans : il est
    mis en inactivité à soixante ans, en janvier 2000."""
    moteur = simulateur.scenario_actuel
    for naissance, debut, date, age in ((1945, 22, DateMois(2000, 1), 55.0),
                                        (1940, 32, DateMois(1997, 1), 57.0),
                                        (1940, 40, DateMois(2000, 1), 60.0)):
        carriere = simulateur.carriere_simple(naissance, "H", "agent_ieg", debut, 68,
                                              jour_naissance=1)
        radiation = limite_age.radiation(moteur, carriere)
        assert (radiation.fiche, radiation.version, radiation.date, radiation.reculs) \
            == (limite_age.FICHE_IEG, "decret_de_1954", date, ()), (naissance, debut)
        assert (round(radiation.limite, 4), round(radiation.age, 4)) \
            == (round(age, 4), round(age, 4)), (naissance, debut)
        assert radiation.forcee and sorted(radiation.regimes) == ["ieg"]
        assert [(d.date, d.motif) for d in departs.departs(moteur, carriere)] \
            == [(date, departs.MOTIF_LIMITE)]


def test_depuis_le_28_novembre_2007_l_agent_des_ieg_poursuit_s_il_le_souhaite(simulateur):
    """La recommandation patronale du 28 novembre 2007 laisse l'agent qui le
    souhaite poursuivre au-delà de l'ouverture de ses droits (réponse
    ministérielle, JO AN du 14 octobre 2008) : né en novembre 1952, il a
    cinquante-cinq ans le 15 novembre 2007 et il est mis en inactivité ; né un
    mois plus tard, il part à soixante-deux ans, comme il le demande, avant la
    limite de soixante-cinq ans du statut de 2008."""
    moteur = simulateur.scenario_actuel
    avant = limite_age.radiation(moteur, _simple(simulateur, "agent_ieg", 1952, 62,
                                                 mois_naissance=11))
    assert (avant.version, avant.date, avant.limite) == ("decret_de_1954", DateMois(2007, 12), 55.0)
    apres = _simple(simulateur, "agent_ieg", 1952, 62, mois_naissance=12)
    assert limite_age.radiation(moteur, apres) is None


def test_la_prolongation_de_l_agent_des_ieg_s_arrete_a_cent_cinquante_trimestres(simulateur):
    """La carrière incomplète ne prolonge pas au-delà de la durée du taux
    maximum moins cent cinquante trimestres : quatre trimestres pour le né en
    1955, à qui le modèle demande 154 trimestres ; rien pour le né en 1950 entré
    à quarante ans, à qui il en demande 150 ; trois pour celui qui entre à
    quarante-cinq ans, qui n'a ses quinze ans de services que fin 2009, et en
    doit 153 ; le né en 1965 est arrêté à soixante-dix ans par le plafond de
    2023."""
    moteur = simulateur.scenario_actuel
    for naissance, debut, depart, age in ((1955, 40, 72, 66.0), (1950, 40, 70, 65.0),
                                          (1950, 45, 70, 65.75), (1965, 45, 75, 70.0)):
        carriere = simulateur.carriere_simple(naissance, "H", "agent_ieg", debut, depart)
        radiation = limite_age.radiation(moteur, carriere)
        assert radiation.age == age, naissance
        assert all(r.fiche == limite_age.FICHE_IEG for r in radiation.reculs)


def test_le_personnel_de_l_opera_cesse_ses_fonctions_a_sa_limite(simulateur):
    """Soixante-cinq ans pour le né en 1950, soixante-sept pour le né en 1990
    (décret n° 2008-240, article 2) ; entré à quarante-cinq ans, sa carrière
    incomplète le maintient dix trimestres de plus."""
    moteur = simulateur.scenario_actuel
    for naissance, debut, depart, limite, age in ((1950, 22, 68, 65.0, 65.0),
                                                  (1990, 22, 75, 67.0, 67.0),
                                                  (1950, 45, 70, 65.0, 67.5)):
        carriere = simulateur.carriere_simple(naissance, "H", "personnel_opera", debut, depart)
        radiation = limite_age.radiation(moteur, carriere)
        assert (radiation.fiche, radiation.limite, radiation.age, sorted(radiation.regimes)) \
            == (limite_age.FICHE_OPERA, limite, age, ["opera_de_paris"]), naissance


def test_la_limite_de_l_opera_ne_vaut_que_du_1er_juillet_2008(simulateur):
    """« Le présent décret entre en vigueur au 1er juillet 2008 » (décret
    n° 2008-240, article 3) : son article 2 aussi, que LEGI date du 10 mars.
    Né le 15 mai 1943, l'agent a soixante-cinq ans le 15 mai 2008 et cesse ses
    fonctions le 1er juillet, sa pension partant de juillet ; né le 15 janvier
    1938 et parti en mai 2008, il n'a pas de limite. Avant, seul l'artiste du
    ballet, que la saisie ne distingue pas, pouvait être mis à la retraite
    (décret n° 68-382, article 6, IV, depuis 2002)."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(
        moteur, _simple(simulateur, "personnel_opera", 1943, 67, mois_naissance=5))
    assert (radiation.version, radiation.date) == ("decret_de_2008", DateMois(2008, 7))
    parti = _simple(simulateur, "personnel_opera", 1938, 70 + 4 / 12)
    assert DateMois(2008, 3) < parti.date_liquidation < DateMois(2008, 7)
    assert limite_age.radiation(moteur, parti) is None


def test_l_agent_de_la_seita_est_retraite_a_soixante_cinq_ans(simulateur):
    """Le statut de 1962 (article 111) : soixante-cinq ans, sans exception."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(moteur, _simple(simulateur, "agent_seita", 1940, 68))
    assert (radiation.fiche, radiation.limite, radiation.age, radiation.version,
            radiation.reculs) == (limite_age.FICHE_SEITA, 65.0, 65.0, "statut_de_1962", ())


# --- Action 151, étape 8 : la Banque de France (fiche
# ``limite_age_banque_de_france``), statut du personnel, articles 241 à 242-1.

def test_l_agent_de_la_banque_de_france_prend_sa_retraite_a_sa_limite(simulateur):
    """Le tableau de l'article 241 : soixante-quatre ans et neuf mois pour le
    né au premier semestre de 1955, soixante-six ans et trois mois pour celui
    de 1958, soixante-sept ans depuis le second semestre de 1959 ; le né en
    1950 avait passé la sienne quand l'article est né, le 26 juillet 2012."""
    moteur = simulateur.scenario_actuel
    for naissance, depart, limite, version in ((1955, 70, 64.75, "statut_de_2019"),
                                               (1958, 70, 66.25, "statut_de_2019"),
                                               (1960, 72, 67.0, "statut_de_2019")):
        radiation = limite_age.radiation(
            moteur, _simple(simulateur, "agent_banque_de_france", naissance, depart))
        assert (radiation.fiche, radiation.limite, radiation.age, radiation.version,
                sorted(radiation.regimes), radiation.reculs) == (
            limite_age.FICHE_BANQUE_DE_FRANCE, limite, limite, version,
            ["banque_de_france"], ()), naissance
    premier = limite_age.radiation(moteur, _simple(simulateur, "agent_banque_de_france",
                                                   1950, 68, mois_naissance=1,
                                                   jour_naissance=15))
    assert (premier.version, premier.date) == ("statut_de_2012", DateMois(2012, 8))


def test_la_banque_de_france_proroge_pour_enfants_selon_son_statut(simulateur):
    """Article 242 : deux ans pour trois enfants à charge, ou deux à charge et
    un autre élevé ; un an pour deux à charge ; rien pour un seul ; et la
    prolongation pour carrière incomplète, qui ne s'y cumule pas, la remplace
    quand elle mène plus loin."""
    moteur = simulateur.scenario_actuel

    def radiation(naissances, debut=22.0):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1960, sexe="F", metiers=[Metier("agent_banque_de_france", debut)],
            age_liquidation=75, macro=simulateur.macro, nombre_enfants=len(naissances),
            naissances_enfants=naissances)
        return limite_age.radiation(moteur, carriere)

    for naissances, age in ((("2012-01-01", "2014-01-01", "2016-01-01"), 69.0),
                            (("1990-01-01", "2014-01-01", "2016-01-01"), 69.0),
                            (("2014-01-01", "2016-01-01"), 68.0),
                            (("1985-01-01", "1990-01-01", "2016-01-01"), 68.0),
                            (("2016-01-01",), 67.0)):
        lue = radiation(naissances)
        assert lue.age == age, naissances
        assert all(r.fiche == limite_age.FICHE_BANQUE_DE_FRANCE and not r.presumee
                   for r in lue.reculs)
    incomplete = radiation(("2014-01-01", "2016-01-01"), debut=45.0)
    assert [(r.nom, r.depuis, r.jusqu_a) for r in incomplete.reculs] == [
        (limite_age.CARRIERE_INCOMPLETE, 67.0, 69.5)]


def test_l_exception_se_lit_au_jour_ou_la_limite_nait(simulateur):
    """Né le 15 janvier 1950, l'agent de la Banque avait passé sa limite,
    soixante-deux ans et trois mois, quand le statut l'a créée, le 26 juillet
    2012 : il l'atteint ce jour-là, à soixante-deux ans et six mois, et les
    exceptions se lisent ce jour-là, dans ce statut, et non à l'anniversaire du
    15 juillet, qui précède. Ses deux enfants, nés en 2000 et en 2002, sont à
    sa charge : un an de prorogation (article 242), et il prend sa retraite en
    août 2013, à soixante-trois ans et six mois (action 151, étape 10)."""
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "agent_banque_de_france", 1950, 68, nombre_enfants=2,
                       naissances_enfants=("2000-01-01", "2002-01-01"))
    radiation = limite_age.radiation(moteur, carriere)
    assert (radiation.version, radiation.limite, radiation.age, radiation.date) \
        == ("statut_de_2012", 62.5, 63.5, DateMois(2013, 8))
    assert _reculs(radiation) == [(limite_age.RECUL_ENFANTS, 62.5, 63.5, False)]
    assert radiation.reculs[0].fiche == limite_age.FICHE_BANQUE_DE_FRANCE


# --- Action 151, étape 10 : le mineur (fiche ``limite_age_mines``), décret
# n° 54-51 du 16 janvier 1954, articles 2 et 3.

def test_le_mineur_passe_sa_limite_dans_l_interet_du_service(simulateur):
    """Article 2 : « L'âge limite de maintien en activité » du mineur « est
    l'âge fixé pour l'ouverture du droit à rente ou pension de retraite par les
    dispositions du premier alinéa de l'article 146 » du décret n° 46-2769, qui
    la garantit « aux affiliés âgés de cinquante-cinq ans » ; depuis 1993,
    l'article 125 la leur garantit au même âge. Article 3 : « Tout agent peut,
    dans l'intérêt du service, être admis à rester en activité au delà de l'âge
    limite », maintien sans borne, présumé accordé autant que le départ saisi
    le demande. Né en 1930, il a cinquante-cinq ans en 1985, et né en 1950, en
    2005 : parti à soixante ans, il n'est pas radié, et sa pension part de son
    départ, avec sa complémentaire, la CARCOM, que le statut route depuis
    1961 (tests/test_carcom.py)."""
    moteur = simulateur.scenario_actuel
    for naissance, version in ((1930, "decret_de_1954"), (1950, "article_125_de_1993")):
        carriere = _simple(simulateur, "mineur", naissance, 60)
        radiation = limite_age.radiation(moteur, carriere)
        assert (radiation.fiche, radiation.version, radiation.limite, radiation.age,
                sorted(radiation.regimes)) \
            == (limite_age.FICHE_MINES, version, 55.0, 60.0,
                ["arrco_tranche_2", "carcom", "mines"]), naissance
        assert not radiation.forcee and radiation.date == carriere.date_liquidation
        assert _reculs(radiation) == [
            (limite_age.MAINTIEN_DANS_L_INTERET_DU_SERVICE, 55.0, 60.0, True)]
        assert departs.departs(moteur, carriere)[0].unique
        assert limite_age.radier(moteur, carriere) is carriere


def test_avant_le_decret_de_1954_le_mineur_n_a_pas_de_limite(simulateur):
    """Le décret n° 54-51 vaut du 18 janvier 1954 : né le 15 janvier 1898, le
    mineur parti en août 1953, à cinquante-cinq ans et demi, n'a pas de limite ;
    parti à cinquante-huit ans, il atteint la sienne ce jour-là, à cinquante-six
    ans, et le maintien le garde jusqu'à son départ."""
    moteur = simulateur.scenario_actuel
    avant = _simple(simulateur, "mineur", 1898, 55.5)
    assert avant.date_liquidation == DateMois(1953, 8)
    assert limite_age.radiation(moteur, avant) is None
    apres = limite_age.radiation(moteur, _simple(simulateur, "mineur", 1898, 58))
    assert (apres.version, apres.limite, apres.forcee) == ("decret_de_1954", 56.0, False)
    assert _reculs(apres) == [
        (limite_age.MAINTIEN_DANS_L_INTERET_DU_SERVICE, 56.0, 58.0, True)]


def test_la_fiche_des_mines_cite_l_article_2_du_journal_officiel():
    """L'article 2 du décret n° 54-51, au Journal officiel du 17 janvier 1954
    (vue 6, transcrit dans ``decrets_1954_01_16_ieg_mines``), recule la limite
    des « employés, techniciens, agents de maîtrise, ingénieurs et assimilés »
    affiliés à une caisse complémentaire, et ne dit pas « soixante ans » : la
    phrase de l'ingénieur à soixante ans n'est que dans le texte consolidé de
    Légifrance, d'une modification non datée. La version de 1954 cite le texte
    paru, mot pour mot, et ne dit pas l'ingénieur à soixante ans depuis 1954."""
    import re
    fiche = carte.charger_yaml(carte.REGLES / "limite_age_mines.yaml")
    version = next(v for v in fiche["versions"] if v["id"] == "decret_de_1954")
    texte = (carte.RACINE_DONNEES / "reference" / "textes" / "apportes"
             / "decrets_1954_01_16_ieg_mines.md").read_text(encoding="utf-8")
    paru = " ".join(texte.split("Décret n° 54-51", 1)[1].split())
    droit = " ".join(version["contenu"]["droit"].split())
    citations = [c for c in re.findall(r"« (.+?) »", droit)
                 if c.startswith(("L'âge limite", "Tout agent"))]
    assert len(citations) == 2
    for citation in citations:
        assert citation in paru, citation
    assert "soixante ans" not in droit
    assert "soixante" not in fiche["intitule"]


# --- Action 130, la carte des fiches : les quinze fiches que ce module lit,
# mûres (contrat C.2, ``data/reference/contrats/fiche.yaml``).

def test_les_fiches_de_la_limite_d_age_sont_mures():
    """Rien ne manque aux quinze fiches de ce que leur contrat exige. Chaque
    approchée dit ses approximations, dans des versions qu'elle porte. Le code
    de chacune nomme, dans chaque moteur, des fonctions qui sont dans les
    fichiers qu'il nomme (« fichier : fonction, Classe.méthode ; … »), les
    paramètres que ses versions portent, tous et rien d'autre, et des tests qui
    existent."""
    from outils_carte import ecarts

    fiches = carte.fiches()
    manques = carte.manques()
    assert {nom: manques[nom] for nom in limite_age.FICHES if nom in manques} == {}
    assert [e for nom in limite_age.FICHES for e in ecarts(fiches[nom])] == []


# -- la prolongation de deux ans du décret n° 48-1907 (correction n° 13 des JO) --------
#
# Décret n° 48-1907 du 18 décembre 1948 (JO du 19 décembre 1948, p. 12326),
# article 2 : « Une prolongation d'activité de deux ans pourra être accordée
# aux intéressés qui en feront la demande avant d'être atteints par la limite
# d'âge [...]. En aucun cas, l'application [de ces dispositions] ne pourra
# avoir pour effet de porter le maintien en fonction au delà de soixante-dix
# ans » ; article 3, b : pas aux fonctionnaires de police. Décret n° 53-711,
# article 1er (JO du 10 août 1953, p. 7055) : les emplois de la catégorie B
# dont la limite « est inférieure à soixante-cinq ans » continuent d'en
# bénéficier « sur leur demande ». Abrogé par le décret n° 2009-1744, au
# 1er janvier 2010. La demande est présumée, autant que le départ saisi la
# demande ; les fonctionnaires de l'État seuls.

def test_de_1948_a_2009_l_actif_de_l_etat_sert_deux_ans_de_plus(simulateur):
    """Né le 15 mars 1945, limite de soixante ans le 15 mars 2005, départ saisi
    à soixante-quatre ans : radié à soixante-deux ans, et non à soixante."""
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "fonctionnaire_etat_actif", 1945, 64, mois_naissance=3)
    radiation = limite_age.radiation(moteur, carriere)
    assert (radiation.limite, radiation.age) == (60.0, 62.0)
    assert radiation.forcee and radiation.date == carriere.date_de_l_age(62)
    assert _reculs(radiation) == [(limite_age.PROLONGATION_ACTIVE, 60.0, 62.0, True)]
    assert radiation.reculs[0].version == "surveillance_penitentiaire_exclue_en_1996"


def test_la_prolongation_n_est_presumee_que_jusqu_au_depart(simulateur):
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "fonctionnaire_etat_actif", 1945, 61, mois_naissance=3)
    radiation = limite_age.radiation(moteur, carriere)
    assert not radiation.forcee and radiation.age == 61.0
    assert _reculs(radiation) == [(limite_age.PROLONGATION_ACTIVE, 60.0, 61.0, True)]


def test_le_policier_n_a_pas_la_prolongation_de_1948(simulateur):
    """Décret n° 48-1907, article 3, b : radié à sa limite de cinquante-cinq ans."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(moteur, _simple(simulateur, "policier", 1945, 64))
    assert (radiation.limite, radiation.age, radiation.reculs) == (55.0, 55.0, ())


def test_l_actif_territorial_ou_hospitalier_reste_radie_a_sa_limite(simulateur):
    """Le décret vise les fonctionnaires de l'État ; les territoriaux et les
    hospitaliers restent à leur limite, faute de décision (déclaré)."""
    moteur = simulateur.scenario_actuel
    radiation = limite_age.radiation(
        moteur, _simple(simulateur, "fonctionnaire_territorial_hospitalier_actif", 1945, 64))
    assert (radiation.limite, radiation.age, radiation.reculs) == (60.0, 60.0, ())


def test_le_recul_pour_enfants_vient_avant_la_prolongation(simulateur):
    """Né le 15 octobre 1920, trois enfants : limite de soixante ans en 1980,
    reculée d'un an de droit, puis prolongée de deux : soixante-trois ans."""
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "fonctionnaire_etat_actif", 1920, 64,
                       mois_naissance=10, nombre_enfants=3)
    radiation = limite_age.radiation(moteur, carriere)
    assert radiation.age == 63.0
    assert _reculs(radiation) == [
        (limite_age.RECUL_PARENT_DE_TROIS, 60.0, 61.0, False),
        (limite_age.PROLONGATION_ACTIVE, 61.0, 63.0, True)]


@pytest.mark.parametrize("naissance, mois_naissance, age", [
    # Limite atteinte le 15 novembre 1948 : avant le décret, radié à soixante ans.
    (1888, 11, 60.0),
    # Le 15 janvier 1949 : prolongé jusqu'à soixante-deux ans.
    (1889, 1, 62.0),
    # Le 15 juin 2009 : prolongé, le décret n'étant abrogé qu'au 1er janvier 2010.
    (1949, 6, 62.0),
])
def test_la_prolongation_vaut_pour_les_limites_atteintes_de_1948_a_2009(
        simulateur, naissance, mois_naissance, age):
    moteur = simulateur.scenario_actuel
    carriere = _simple(simulateur, "fonctionnaire_etat_actif", naissance, 64,
                       mois_naissance=mois_naissance)
    assert limite_age.radiation(moteur, carriere).age == age
