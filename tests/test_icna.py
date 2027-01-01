"""L'ingénieur du contrôle de la navigation aérienne (ICNA) à la saisie.

Action 191, après la fiche ``atc_icna_allocation`` : le corps ne se saisissait
que sous le statut super-actif de la police, qui lui opposait vingt-cinq puis
vingt-sept ans de services, la limite d'âge de la police et sa bonification,
refusée sous vingt-sept ans. Le statut ``icna`` porte ce que les textes lui
donnent :

- l'âge minoré de la super-active (L. 24, I, 1°), mais après quinze ans de
  services actifs, relevés à dix-sept selon l'année où les quinze sont
  atteints (loi n° 89-1007, article 4, puis loi n° 2010-1330, article 35 :
  la marche ``active`` de ``duree_services_actifs.csv``) ;
- la limite d'âge de cinquante-sept ans (loi n° 89-1007, article 3,
  rédaction de 1995), cinquante-neuf dès la génération 1963 (loi
  n° 2010-1330, article 31), « sans possibilité de report » (L. 556-10 CGFP) ;
- l'âge d'annulation de la décote : la limite d'âge du grade (L. 14, I),
  puis cinquante-neuf ans (L. 14 bis, 6°) ;
- la bonification du cinquième des services d'ICNA, cinq ans au plus, sans
  condition de durée (loi n° 89-1007, article 5).

Le cas chiffré est le cas 5 du dossier ``architecture/atc-icna/`` du projet,
posé à la main sur les textes.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, limite_age, releve

ICNA = "icna"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _cas_5(simulateur: Simulateur, depart: float = 52.0) -> Carriere:
    """Né le 1er avril 1966, salarié du privé de vingt-deux à trente ans, ICNA
    du 1er avril 1996 à sa radiation sur demande."""
    return Carriere.depuis_parcours(
        annee_naissance=1966, sexe="H", mois_naissance=4,
        metiers=[Metier("salarie_prive_cadre", 22.0, 1.0), Metier(ICNA, 30.0, 1.0)],
        age_liquidation=depart, macro=simulateur.macro)


@pytest.mark.exterieure("Guide des retraites des ingénieurs du contrôle aérien, cas 5")
def test_le_cas_5_part_a_cinquante_deux_ans_avec_sa_bonification(simulateur):
    """Quinze ans de services actifs atteints en 2011, avant le 1er juillet :
    la durée reste de quinze ans (décret n° 2011-2103, article 6), et l'âge
    minoré de la génération 1966, cinquante-deux ans, est ouvert. Vingt-deux ans
    d'ICNA, 88 trimestres. Un cinquième, 4,4 ans, dix-huit trimestres (un
    demi-trimestre et plus comptant pour un), sans les vingt-sept ans que la
    police exige : 106 trimestres liquidables, ceux que le guide publie. La durée
    requise est celle de l'année de ses
    cinquante-deux ans, 2018 : 167 trimestres (L. 13, III), et non les 169 de
    sa génération. Décote : l'âge d'annulation est la limite d'âge,
    cinquante-neuf ans, moins deux trimestres en 2018 (L. 14, I) ; vingt-six
    trimestres d'écart, bien plus de vingt manquants : le coefficient est de
    0,75, et le taux de 75 % × 0,75 = 56,25 %."""
    carriere = _cas_5(simulateur)
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    (emploi,) = durees.emplois
    assert (emploi.fiche, emploi.version, emploi.services, emploi.duree) == (
        "bonification_cinquieme_icna", "loi_de_1989", 18, 18)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == pytest.approx(52.0)
    etat = {p.regime: p for p in resultat.pensions_par_regime}["fonction_publique_etat"]
    assert "taux 56.250% × 106/167" in etat.detail


def test_sous_le_statut_de_la_police_le_meme_cas_n_a_rien(simulateur):
    """Le témoin de l'écart : sous le statut super-actif, vingt-deux ans ne
    font ni l'âge minoré ni la bonification."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1966, sexe="H", mois_naissance=4,
        metiers=[Metier("salarie_prive_cadre", 22.0, 1.0),
                 Metier("fonctionnaire_etat_super_actif", 30.0, 1.0)],
        age_liquidation=52.0, macro=simulateur.macro)
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    assert durees.emplois == ()


@pytest.mark.parametrize(("debut", "ouverture"), [(38.0, 64.0), (37.0, 54.0)])
def test_dix_sept_ans_atteints_apres_2015(simulateur, debut, ouverture):
    """Né en 1990, ICNA depuis ses trente-huit ans : ses quinze ans sont
    atteints en 2043, quand la loi en demande dix-sept (loi n° 2010-1330,
    article 35). À cinquante-quatre ans, l'âge minoré de sa génération, seize
    ans ne lui ouvrent pas cet âge, et l'âge légal lui reste opposé ; entré un
    an plus tôt, il les a. La bonification, elle, n'en dépend pas."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1990, sexe="H",
        metiers=[Metier("salarie_prive_cadre", 22.0, 1.0), Metier(ICNA, debut, 1.0)],
        age_liquidation=54.0, macro=simulateur.macro)
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    assert [e.fiche for e in durees.emplois] == ["bonification_cinquieme_icna"]
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == pytest.approx(ouverture)


@pytest.mark.parametrize(("naissance", "limite"), [
    (1958, 57.0),
    (1960, 57.75),
    (1962, 58 + 7 / 12),
    (1966, 59.0),
    (1990, 59.0),
])
def test_la_limite_d_age_de_l_icna(simulateur, naissance, limite):
    """Cinquante-sept ans (loi n° 89-1007, article 3, depuis 1995), relevés de
    quatre puis cinq mois par génération (loi n° 2010-1330, article 31, II ;
    décret n° 2011-2103, article 8) jusqu'à cinquante-neuf ans dès 1963."""
    carriere = simulateur.carriere_simple(naissance, "H", ICNA, 25, 66, jour_naissance=15)
    radiation = limite_age.radiation(simulateur.scenario_actuel, carriere)
    assert radiation.classe == "icna"
    assert radiation.limite == pytest.approx(limite)


def test_la_limite_d_age_de_l_icna_est_sans_report(simulateur):
    """« Sans possibilité de report » (L. 556-10) : ni les enfants, ni la
    carrière incomplète, ni la prolongation de l'actif ne le gardent au-delà
    de cinquante-neuf ans ; parti à soixante-cinq ans, il est radié à
    cinquante-neuf."""
    carriere = simulateur.carriere_simple(
        1980, "H", ICNA, 35, 65, jour_naissance=15, nombre_enfants=3)
    radiation = limite_age.radiation(simulateur.scenario_actuel, carriere)
    assert (radiation.limite, radiation.age, radiation.reculs) == (59.0, 59.0, ())
    assert radiation.forcee


def test_l_age_d_annulation_de_la_decote_est_de_cinquante_neuf_ans(simulateur):
    """L. 14 bis, 6° : pour l'ICNA, cinquante-neuf ans. Né en 1980, ICNA de
    vingt-cinq à cinquante-neuf ans, radié par limite d'âge en 2039 : 136
    trimestres de services, vingt de bonification, et aucune décote — le taux
    plein de 75 %, sur 156 des 172 trimestres requis. Parti à cinquante-huit
    ans, un an avant, sur 152 trimestres, il a quatre trimestres de décote,
    1,25 % chacun : 75 % × 0,95 = 71,25 %."""
    resultat = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(1980, "H", ICNA, 25, 59, jour_naissance=15))
    etat = {p.regime: p for p in resultat.pensions_par_regime}["fonction_publique_etat"]
    assert "taux 75.000% × 156/172" in etat.detail
    resultat = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(1980, "H", ICNA, 25, 58, jour_naissance=15))
    etat = {p.regime: p for p in resultat.pensions_par_regime}["fonction_publique_etat"]
    assert "taux 71.250% × 152/172" in etat.detail


@pytest.mark.parametrize(("naissance", "depart", "ouverture"), [
    (1966, 52.0, 57.0),
    (1975, 53.0, 52.75),
])
def test_l_ancien_icna_n_a_l_age_minore_que_depuis_septembre_2023(
        simulateur, naissance, depart, ouverture):
    """L'âge minoré va aux ICNA qui l'ont atteint « à la date de radiation des
    cadres » (loi n° 89-1007, article 4) : l'ingénieur en fonction. Né en
    1966, ICNA de vingt-cinq à quarante-cinq ans puis sédentaire, parti en
    2018 : vingt ans de services actifs lui ouvrent l'âge de la catégorie
    active, cinquante-sept ans, et non cinquante-deux. Depuis
    le 1er septembre 2023, L. 24 l'ouvre aussi à « l'ancien ingénieur » : né
    en janvier 1975, parti en 2028, il a l'âge minoré de sa génération,
    cinquante-deux ans et neuf mois."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(ICNA, 25.0, 1.0), Metier("fonctionnaire_etat", 45.0, 1.0)],
        age_liquidation=depart, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == pytest.approx(ouverture)


def test_les_services_actifs_d_un_autre_emploi_comptent_pour_les_quinze_ans(simulateur):
    """« Quinze années de services actifs » (loi n° 89-1007, article 4) :
    né en 1960, fonctionnaire de l'État actif de trente à trente-huit ans,
    puis ICNA de trente-huit à cinquante ans, en 2010 : douze ans d'ICNA,
    vingt de services actifs, et l'ICNA, le corps qu'il quitte, lui ouvre
    cinquante ans."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, sexe="H",
        metiers=[Metier("salarie_prive_cadre", 22.0, 1.0),
                 Metier("fonctionnaire_etat_actif", 30.0, 1.0), Metier(ICNA, 38.0, 1.0)],
        age_liquidation=50.0, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == pytest.approx(50.0)


@pytest.mark.parametrize("dernier", [
    "fonctionnaire_etat", "fonctionnaire_territorial_hospitalier", "ouvrier_etat"])
@pytest.mark.parametrize(("naissance", "depart", "version", "trimestres"), [
    (1966, 52.0, None, None),
    (1975, 53.0, "loi_du_14_avril_2023", 16),
])
def test_la_bonification_de_l_ancien_icna(
        simulateur, dernier, naissance, depart, version, trimestres):
    """Jusqu'au 31 août 2023, l'article 5 ne vise que « les ingénieurs » :
    l'ancien ICNA, sédentaire à sa radiation, n'a rien. Depuis, « les
    ingénieurs et anciens ingénieurs » : vingt ans d'ICNA, quatre ans de
    bonification, seize trimestres. La CNRACL et le régime des ouvriers de
    l'État ne la reprennent aussi que depuis (décret n° 2003-1306, article 15,
    I, 8° ; décret n° 2004-1056, article 12, I, 7°)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(ICNA, 25.0, 1.0), Metier(dernier, 45.0, 1.0)],
        age_liquidation=depart, macro=simulateur.macro)
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    if version is None:
        assert durees.emplois == ()
    else:
        assert [(e.version, e.services) for e in durees.emplois] == [(version, trimestres)]
