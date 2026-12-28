"""Ce que les emplois classés de la fonction publique ajoutent à la pension.

Action 138, étape 17 : le dépôt ne servait aucune bonification de service, et
TRAJECTOiRE servait celle des policiers (registre, 138.17). La loi n° 57-444
du 8 avril 1957 accorde aux policiers des services actifs « une bonification
pour la liquidation de ladite pension, égale à un cinquième du temps qu'ils
ont effectivement passé en position d'activité dans des services actifs de
police », cinq annuités au plus ; la loi n° 96-452 la même aux surveillants
pénitentiaires. Fiche ``bonification_cinquieme_police_penitentiaire``.

Elle entre aux services liquidés, mais « dans la limite du taux maximal de
75 % » (service des retraites de l'État) ; à la durée d'assurance, qui
« totalise la durée des services et bonifications admissibles en
liquidation » (L. 14, I), et non à celle de la surcote (L. 14, III).

Et l'article 78 de la loi n° 2003-775 majore la durée d'assurance du
fonctionnaire hospitalier de catégorie active d'« un an par période de dix
années de services effectifs », pour la seule décote de la CNRACL : fiche
``majoration_duree_hospitaliers_actifs``, au statut ``fonctionnaire_hospitalier_actif``
qui naît avec elle. Et le sapeur-pompier professionnel, de catégorie active et
non super-active, a sa bonification du cinquième depuis 1986 : fiche
``bonification_cinquieme_sapeurs_pompiers``, au statut ``sapeur_pompier_professionnel``.

Et le militaire a la sienne, au i de L. 12, « dans la limite de cinq annuités à
tous les militaires à la condition qu'ils aient accompli au moins dix-sept ans
de services militaires effectifs » : fiche ``bonification_cinquieme_militaires``,
la seule de ces bonifications qui porte le taux au-delà de 75 %.
"""

from __future__ import annotations

import pytest

from facade import Carriere, Simulateur, releve
from retraite_notionnelle.types_du_pont.carriere import Metier

POLICIER = "fonctionnaire_etat_super_actif"
ETAT = ("fonction_publique_etat",)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _calculer(simulateur: Simulateur, metiers: list[Metier], naissance: int,
              liquidation: float, avantages: bool = True, jour: int | None = None):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", metiers=metiers,
        age_liquidation=liquidation, macro=simulateur.macro, mois_naissance=1,
        jour_naissance=jour, part_primes=0.15)
    durees = releve.construire(simulateur.scenario_actuel, carriere,
                               avantages_non_contributifs=avantages).durees
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pensions = {p.regime: p for p in resultat.pensions_par_regime}
    return durees, resultat, pensions


def test_vingt_trimestres_au_policier_de_trente_trois_ans_de_services(simulateur):
    """Le policier du cas type 8 du COR, né en 1960 : trente-trois ans de
    services actifs, départ à cinquante-deux ans en janvier 2012. Un cinquième
    de trente-trois ans, six ans et sept mois, borné à cinq annuités : vingt
    trimestres, aux services liquidés — 152/162 de 75 % — et à la durée."""
    durees, resultat, pensions = _calculer(
        simulateur, [Metier(POLICIER, 19.0, 1.0)], naissance=1960, liquidation=52.0)
    (emploi,) = durees.emplois
    assert (emploi.fiche, emploi.version) == (
        "bonification_cinquieme_police_penitentiaire", "loi_du_9_novembre_2010")
    assert (emploi.services, emploi.duree, emploi.majoration) == (20, 20, 0)
    assert durees.services_des_emplois(ETAT) == 20
    assert resultat.trimestres_valides == 132 + 20
    assert "× 152/162" in pensions["fonction_publique_etat"].detail


def test_avant_2004_elle_s_arrondit_au_semestre_avec_les_services(simulateur):
    """Policier depuis novembre 1980, parti à la limite d'âge, cinquante-cinq ans atteints en
    cours de janvier 2002 : deux cent cinquante-cinq mois de services, et leur cinquième,
    cinquante et un. Ensemble, trois cent six mois, cinquante et un semestres (R. 26, avant
    2004) : cent deux trimestres."""
    _, _, pensions = _calculer(
        simulateur, [Metier(POLICIER, 33 + 10 / 12, 1.0)], naissance=1947, liquidation=55.0)
    assert "× 102/150" in pensions["fonction_publique_etat"].detail


def test_sans_la_duree_de_l_age_minore_pas_de_bonification(simulateur):
    """Vingt-deux ans de services actifs, quand la génération 1960 en demande
    vingt-sept pour l'âge minoré : ni l'un ni l'autre."""
    durees, _, _ = _calculer(
        simulateur, [Metier(POLICIER, 30.0, 1.0)], naissance=1960, liquidation=52.0)
    assert durees.emplois == ()


@pytest.mark.parametrize("interruptions, trimestres", [
    ({1995: "service_militaire"}, [20]), ({1995: "chomage_non_indemnise"}, [])],
    ids=["appele_un_an", "sans_service_militaire"])
def test_le_service_militaire_obligatoire_complete_la_duree(
        simulateur, interruptions, trimestres):
    """Vingt-six ans de police, de 1996 à 2021, et un an sous les drapeaux. La
    bonification est « accordée sous réserve de la condition de durée de services
    mentionnée au onzième alinéa du 1° du I de l'article L. 24 » (loi n° 57-444,
    article 1er), vingt-sept ans, « déduction faite, le cas échéant, de la durée
    des services militaires obligatoires » : un cinquième de vingt-six ans, borné à
    cinq annuités."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1975, sexe="H", mois_naissance=1, age_liquidation=64.0,
        metiers=[Metier(POLICIER, 20.0, 1.0), Metier("salarie_prive_non_cadre", 47.0, 1.0)],
        interruptions=interruptions, macro=simulateur.macro)
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    assert [emploi.services for emploi in durees.emplois] == trimestres


@pytest.mark.parametrize("naissance, fin_des_egouts, liquidation, trimestres", [
    (1980, 49.0, 64.0, [16]), (1980, 48.0, 64.0, []), (1960, 49.0, 62.0, []),
], ids=["vingt_sept_ans", "vingt_six_ans", "parti_en_2022"])
def test_depuis_2023_les_egouts_comptent_aux_vingt_sept_ans_de_la_police(
        simulateur, naissance, fin_des_egouts, liquidation, trimestres):
    """Vingt ans de police, puis sept aux égouts : « vingt-sept années de services
    super-actifs », au « onzième alinéa du 1° du I de l'article L. 24 », les
    comptent « indifféremment », et la bonification est le cinquième des seules
    années de police, quatre ans. Avant septembre 2023, la durée se faisait « dans
    ces corps »."""
    metiers = [Metier(POLICIER, 22.0, 1.0),
               Metier("fonctionnaire_territorial_hospitalier_super_actif", 42.0, 1.0),
               Metier("salarie_prive_non_cadre", fin_des_egouts, 1.0)]
    durees, _, _ = _calculer(simulateur, metiers, naissance, liquidation)
    assert [e.services for e in durees.emplois] == trimestres


@pytest.mark.parametrize("naissance, entree, limite, trimestres", [
    # Cinquante-cinq ans, vingt ans de services ; cinquante-sept ans pour les
    # policiers nés depuis 1965, vingt-quatre ans : un cinquième, 4 ans et 4,8.
    (1960, 35.0, 55.0, 16),
    (1985, 33.0, 57.0, 19),
])
def test_la_limite_d_age_l_ouvre_sans_la_duree(simulateur, naissance, entree, limite, trimestres):
    """« s'ils ont droit à une pension d'ancienneté ou à une pension
    proportionnelle pour invalidité ou par limite d'âge » (loi n° 57-444,
    article 1er, jusqu'en 2023) ; « Cette condition n'est pas opposable aux
    fonctionnaires radiés des cadres pour invalidité ou par limite d'âge »
    (depuis). Un mois avant sa limite, le même agent n'a rien."""
    metiers = [Metier(POLICIER, entree, 1.0)]
    durees, _, _ = _calculer(simulateur, metiers, naissance, limite)
    assert [e.services for e in durees.emplois] == [trimestres]
    durees, _, _ = _calculer(simulateur, metiers, naissance, limite - 1 / 12)
    assert durees.emplois == ()


@pytest.mark.parametrize("naissance, trimestres", [(1950, []), (1970, [16])])
@pytest.mark.parametrize("dernier", [
    "fonctionnaire_etat", "fonctionnaire_territorial_hospitalier", "ouvrier_etat"])
def test_l_ancien_policier_l_a_a_la_limite_de_son_dernier_emploi_depuis_2023(
        simulateur, dernier, naissance, trimestres):
    """Vingt ans de police, puis un emploi sédentaire tenu jusqu'à sa limite
    d'âge. La loi de 1957 ne nommait que « les agents des services actifs de
    police » ; elle nomme « les agents et les anciens agents » depuis le
    1er septembre 2023, et la durée n'est opposable à aucun fonctionnaire radié
    par limite d'âge. La CNRACL et le régime des ouvriers de l'État reprennent
    ces bonifications (décret n° 2003-1306, article 15, I, 8° ; décret
    n° 2004-1056, article 12, I, 7°)."""
    metiers = [Metier(POLICIER, 25.0, 1.0), Metier(dernier, 45.0, 1.0)]
    durees, _, _ = _calculer(simulateur, metiers, naissance, 67.0)
    assert [e.services for e in durees.emplois] == trimestres


def test_un_contrat_pris_a_la_limite_ne_la_retire_pas(simulateur):
    """Policier de trente-trois à cinquante-sept ans, sa limite d'âge, puis agent
    contractuel : radié par elle, il a le cinquième de ses vingt-quatre ans, quatre
    ans et neuf mois et demi, dix-neuf trimestres, quoi qu'il fasse ensuite."""
    metiers = [Metier(POLICIER, 33.0, 1.0), Metier("contractuel_public", 57.0, 1.0)]
    durees, _, _ = _calculer(simulateur, metiers, naissance=1985, liquidation=64.0)
    assert [e.services for e in durees.emplois] == [19]


@pytest.mark.parametrize("statut, entree, limite", [(POLICIER, 45.0, 55.0), ("icna", 45.0, 57.0)])
def test_sans_droit_a_pension_pas_de_bonification(simulateur, statut, entree, limite):
    """« s'ils ont droit à une pension » : né en 1950, l'agent radié à sa limite
    d'âge avant 2011 sans quinze ans de services n'en a pas (L. 4, 1°). Rétabli
    au régime général, il n'y porte aucun trimestre de bonification."""
    durees, resultat, pensions = _calculer(
        simulateur, [Metier(statut, entree, 1.0)], naissance=1950, liquidation=limite)
    assert "fonction_publique_etat" not in pensions
    assert durees.emplois == ()
    assert resultat.trimestres_valides == 4 * (limite - entree)


def test_les_services_au_dela_de_cinquante_sept_ans_la_reduisent_jusqu_en_2023(simulateur):
    """Né en janvier 1953, policier de vingt à soixante ans, départ en janvier
    2013 : les trois années servies depuis ses cinquante-sept ans, de janvier
    2010 à décembre 2012, retirent trois annuités — huit trimestres, et non
    vingt (« réduite à concurrence de la durée des services accomplis au-delà de
    cinquante-sept ans »). Comptées à l'année, l'année de l'anniversaire
    réputée servie avant lui, elles n'en retiraient que deux. Et sous le
    maximum : 150/150, non 168/150."""
    durees, _, pensions = _calculer(
        simulateur, [Metier(POLICIER, 20.0, 1.0)], naissance=1953, liquidation=60.0)
    assert [e.services for e in durees.emplois] == [8]
    assert "× 150/150" in pensions["fonction_publique_etat"].detail
    # Depuis le 1er septembre 2023, aucune réduction : vingt trimestres.
    durees, _, _ = _calculer(
        simulateur, [Metier(POLICIER, 20.0, 1.0)], naissance=1964, liquidation=62.0)
    assert [(e.version, e.services) for e in durees.emplois] == [("loi_du_14_avril_2023", 20)]


def test_rien_avant_la_loi_de_1957(simulateur):
    """La loi l'accorde « à compter du 1er janvier 1957 »."""
    durees, _, _ = _calculer(
        simulateur, [Metier(POLICIER, 20.0, 1.0)], naissance=1900, liquidation=54.0)
    assert durees.emplois == ()


def test_la_bonification_n_ouvre_pas_la_surcote(simulateur):
    """Né en 1964, policier de vingt-cinq à soixante-quatre ans : 156 trimestres
    de services, vingt de bonification. Sa durée efface la décote et sa
    pension atteint le maximum ; mais « les bonifications de durée de services
    […] ne sont pas prises en compte » pour la surcote (L. 14, III) : ses huit
    trimestres d'après soixante-deux ans n'en ouvrent aucune."""
    durees, resultat, pensions = _calculer(
        simulateur, [Metier(POLICIER, 25.0, 1.0)], naissance=1964, liquidation=64.0)
    assert durees.duree_hors_surcote == 20
    assert resultat.trimestres_valides >= resultat.trimestres_requis
    assert resultat.taux_liquidation == pytest.approx(0.75)
    assert f"× {resultat.trimestres_requis}/{resultat.trimestres_requis}" in (
        pensions["fonction_publique_etat"].detail)


def test_le_contributif_pur_ne_la_sert_pas(simulateur):
    """La valorisation des droits acquis ne mesure que le contributif : la
    bonification, que rien n'a cotisé, en sort avec les trimestres des
    enfants."""
    durees, _, _ = _calculer(simulateur, [Metier(POLICIER, 19.0, 1.0)],
                             naissance=1960, liquidation=52.0, avantages=False)
    assert durees.emplois == ()
    assert durees.trimestres == 132


# -- la majoration de durée des hospitaliers actifs ----------------------------

HOSPITALIER = "fonctionnaire_hospitalier_actif"
CNRACL = ("cnracl",)


def _durees_de(simulateur: Simulateur, metiers: list[Metier], naissance: int,
               liquidation: float):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="F", metiers=metiers,
        age_liquidation=liquidation, macro=simulateur.macro, mois_naissance=1,
        part_primes=0.15)
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    return durees, simulateur.scenario_actuel.calculer(carriere)


def test_quinze_trimestres_a_l_aide_soignante_de_trente_huit_ans_de_services(simulateur):
    """L'aide-soignante du cas type 9 du COR, née en 1960, entrée à dix-huit ans
    et demi, partie à cinquante-sept ans en janvier 2017 : « un an par période de
    dix années de services effectifs », au prorata, soit quinze trimestres pour
    trente-huit ans et demi. Ils effacent sa décote, sans entrer ni aux services
    liquidés (154/166) ni à la durée tous régimes, qui reste de 154 trimestres :
    la majoration ne vaut que « pour l'application des dispositions du I de
    l'article L. 14 »."""
    durees, resultat = _durees_de(simulateur, [Metier(HOSPITALIER, 18.5, 1.0)],
                                  naissance=1960, liquidation=57.0)
    (emploi,) = durees.emplois
    assert (emploi.fiche, emploi.version) == (
        "majoration_duree_hospitaliers_actifs", "loi_du_9_novembre_2010")
    assert (emploi.services, emploi.duree, emploi.majoration) == (0, 0, 15)
    assert durees.majorations_des_emplois(CNRACL) == 15
    assert resultat.trimestres_valides == 154
    assert resultat.taux_liquidation == pytest.approx(0.75)
    # Le statut qui ne dit pas le versant n'a rien : sa décote demeure.
    durees, resultat = _durees_de(
        simulateur, [Metier("fonctionnaire_territorial_hospitalier_actif", 18.5, 1.0)],
        naissance=1960, liquidation=57.0)
    assert durees.emplois == ()
    assert resultat.taux_liquidation < 0.75


def test_rien_avant_2008(simulateur):
    """Les droits « s'ouvrent à compter du 1er janvier 2008 au plus tôt »."""
    durees, _ = _durees_de(simulateur, [Metier(HOSPITALIER, 20.0, 1.0)],
                           naissance=1950, liquidation=55.0)
    assert durees.emplois == ()


def test_jusqu_en_2023_il_faut_etre_dans_l_emploi_a_la_radiation(simulateur):
    """Vingt ans d'emploi hospitalier actif, puis un emploi sédentaire. Jusqu'en
    août 2023, l'agent doit être « titulaire d'un emploi classé en catégorie
    active au moment de la radiation des cadres » ; depuis, il suffit d'avoir eu
    « la qualité de fonctionnaire hospitalier » et dix-sept ans de services
    actifs : seize trimestres pour quarante et un ans de services."""
    metiers = [Metier(HOSPITALIER, 22.0, 1.0),
               Metier("fonctionnaire_territorial_hospitalier", 42.0, 1.0)]
    durees, _ = _durees_de(simulateur, metiers, naissance=1955, liquidation=60.0)
    assert durees.emplois == ()
    durees, _ = _durees_de(simulateur, metiers, naissance=1962, liquidation=63.0)
    assert [(e.version, e.majoration) for e in durees.emplois] == [
        ("loi_du_14_avril_2023", 16)]


@pytest.mark.parametrize("premier, trimestres", [
    ("fonctionnaire_etat_actif", [16]), ("ouvrier_etat_actif", [])])
def test_les_travaux_insalubres_ne_sont_pas_des_services_actifs(simulateur, premier, trimestres):
    """La majoration demande les dix-sept ans de services « accomplis
    indifféremment dans de tels emplois, dits services actifs » (L. 24, I, 1°).
    Onze ans d'hôpital les font avec sept ans d'un emploi actif de l'État : un
    dixième de quarante et un ans de services. Avec sept ans de travaux insalubres,
    que le code des ouvriers de l'État compte seul, ils ne les font pas."""
    durees, _ = _durees_de(simulateur, [
        Metier(premier, 22.0, 1.0), Metier(HOSPITALIER, 29.0, 1.0),
        Metier("fonctionnaire_territorial_hospitalier", 40.0, 1.0)],
        naissance=1962, liquidation=63.0)
    assert [emploi.majoration for emploi in durees.emplois] == trimestres


def test_bonification_et_majoration_dans_la_limite_de_vingt_trimestres(simulateur):
    """Policier vingt-huit ans, puis aide-soignant : sa bonification du cinquième,
    vingt trimestres, épuise la limite que l'article 21 du décret n° 2003-1306
    pose depuis septembre 2023 ; la majoration ne s'y ajoute pas."""
    durees, _ = _durees_de(
        simulateur, [Metier(POLICIER, 20.0, 1.0), Metier(HOSPITALIER, 48.0, 1.0)],
        naissance=1970, liquidation=60.0)
    assert [(e.fiche, e.services, e.duree, e.majoration) for e in durees.emplois] == [
        ("bonification_cinquieme_police_penitentiaire", 20, 20, 0)]


# -- la bonification du cinquième des sapeurs-pompiers professionnels ----------

POMPIER = "sapeur_pompier_professionnel"


def test_vingt_trimestres_au_sapeur_pompier_sous_le_maximum(simulateur):
    """Né en 1960, sapeur-pompier de vingt à cinquante-sept ans, départ en
    janvier 2017 : trente-sept ans de services, dont autant en cette qualité,
    l'âge anticipé de sa génération atteint ; vingt trimestres, qui « ne
    peuvent avoir pour effet de porter le nombre des trimestres liquidables
    dans la pension au-delà du maximum » : 166/166, non 168/166."""
    durees, resultat, pensions = _calculer(
        simulateur, [Metier(POMPIER, 20.0, 1.0)], naissance=1960, liquidation=57.0)
    assert [(e.fiche, e.version, e.services) for e in durees.emplois] == [
        ("bonification_cinquieme_sapeurs_pompiers", "decret_du_30_decembre_2010", 20)]
    assert resultat.trimestres_valides == 148 + 20
    assert "× 166/166" in pensions["cnracl"].detail
    # Le statut est de catégorie active, non super-active : l'âge anticipé.
    assert resultat.age_ouverture_opposable == pytest.approx(57.0)


def test_le_sapeur_pompier_de_quatorze_ans_n_a_rien(simulateur):
    """Vingt-trois ans d'emploi territorial sédentaire, puis quatorze de
    sapeur-pompier : moins des dix-sept années en cette qualité."""
    durees, _, _ = _calculer(
        simulateur, [Metier("fonctionnaire_territorial_hospitalier", 20.0, 1.0),
                     Metier(POMPIER, 43.0, 1.0)], naissance=1960, liquidation=57.0)
    assert durees.emplois == ()


def test_rien_avant_le_decret_de_1986_puis_trente_ans_de_services(simulateur):
    """Le décret n° 86-169 l'applique aux sapeurs-pompiers admis à la retraite
    après le 7 février 1986 ; de 2004 à 2011, cent vingt trimestres de
    services, dont soixante de sapeur-pompier, et cinquante-cinq ans."""
    durees, _, _ = _calculer(simulateur, [Metier(POMPIER, 25.0, 1.0)],
                             naissance=1928, liquidation=55.0)
    assert durees.emplois == ()
    durees, _, pensions = _calculer(simulateur, [Metier(POMPIER, 25.0, 1.0)],
                                    naissance=1950, liquidation=55.0)
    assert [(e.version, e.services) for e in durees.emplois] == [("decret_de_2003", 20)]
    assert "× 140/154" in pensions["cnracl"].detail


@pytest.mark.parametrize("metiers, trimestres", [
    # Trente ans de sapeur-pompier : le cinquième, six ans, borné à cinq.
    ([Metier(POMPIER, 30.0, 1.0)], [20]),
    # Quinze ans de sapeur-pompier sur trente : le cinquième de quinze, trois.
    ([Metier("fonctionnaire_territorial_hospitalier", 30.0, 1.0),
      Metier(POMPIER, 45.0, 1.0)], [12]),
    # Quatorze ans de sapeur-pompier sur trente ; vingt-sept ans de services.
    ([Metier("fonctionnaire_territorial_hospitalier", 30.0, 1.0),
      Metier(POMPIER, 46.0, 1.0)], []),
    ([Metier(POMPIER, 33.0, 1.0)], []),
])
def test_de_1986_a_2003_trente_ans_de_services_dont_quinze_de_pompier(
        simulateur, metiers, trimestres):
    """Décret n° 86-169 : « une bonification du cinquième du temps de service
    qu'ils ont effectivement accompli en qualité de sapeurs-pompiers
    professionnels, sans que cette bonification puisse dépasser cinq ans », à
    qui compte trente ans de services, dont quinze en cette qualité. Né en
    janvier 1943, parti à soixante ans en 2003."""
    durees, _, pensions = _calculer(simulateur, metiers, naissance=1943, liquidation=60.0)
    assert [e.services for e in durees.emplois] == trimestres
    services = 120 if metiers[0].age_debut == 30.0 else 108
    assert f"× {services + sum(trimestres)}/150" in pensions["cnracl"].detail


# -- la bonification du cinquième des militaires -------------------------------

MILITAIRE = "militaire"
OFFICIER = "militaire_officier"
MILITAIRES = "bonification_cinquieme_militaires"


def test_vingt_trimestres_au_sous_officier_de_la_grille(simulateur):
    """Le cas type militaire de la grille : engagé à vingt et un ans, radié à
    quarante-huit ans et demi, en 2024. Un cinquième de vingt-sept ans et
    demi, plafonné à cinq annuités : vingt trimestres, aux services liquidés et
    à la durée — 130 trimestres liquidés, non 110."""
    durees, resultat, pensions = _calculer(
        simulateur, [Metier(MILITAIRE, 21.0, 1.0)], naissance=1976, liquidation=48.5)
    (emploi,) = durees.emplois
    assert (emploi.fiche, emploi.version) == (MILITAIRES, "loi_du_14_avril_2023")
    assert (emploi.services, emploi.duree, emploi.majoration) == (20, 20, 0)
    assert emploi.au_dela_du_maximum
    assert resultat.trimestres_valides == 110 + 20
    assert f"× 130/{resultat.trimestres_requis}" in pensions["fonction_publique_etat"].detail


def test_elle_porte_le_taux_au_dela_de_75_pour_cent(simulateur):
    """L'officier né en janvier 1960, entré à vingt-trois ans et parti à
    cinquante-neuf, sa limite d'âge présumée (fiche limite_age_militaires), en
    janvier 2019 : cent quarante-quatre trimestres de services, moins que les
    158 requis l'année de ses vingt-cinq ans de services, 2007, et le cinquième
    de trente-six ans, borné à cinq annuités. « Le pourcentage maximum fixé à
    l'article L 13 peut-être augmenté de cinq points du chef des
    bonifications » : 164/158 de 75 %, quand le policier, de bonification
    égale, reste au maximum."""
    durees, _, pensions = _calculer(
        simulateur, [Metier(OFFICIER, 23.0, 1.0)], naissance=1960, liquidation=59.0)
    assert [(e.version, e.services) for e in durees.emplois] == [("loi_du_9_novembre_2010", 20)]
    assert "× 164/158" in pensions["fonction_publique_etat"].detail


def test_une_annuite_de_moins_par_annee_entiere_puis_rien_apres_l_age_legal(simulateur):
    """« Le maximum de bonifications est donné aux militaires qui quittent le
    service à cinquante-neuf ans ; la bonification est diminuée d'une annuité
    pour chaque année supplémentaire de service jusqu'à l'âge mentionné à
    l'article L. 161-17-2 » : l'officier né en janvier 1952, parti à soixante
    ans et demi en juillet 2012, a servi un an et demi au-delà, et perd une
    annuité — seize trimestres. Parti six mois plus tard, après l'âge légal de
    sa génération, soixante ans et neuf mois, il n'en a aucune : « Aucune
    bonification du 1/5ème n'est accordée au delà de 62 ans » (service des
    retraites de l'État, pour la génération de soixante-deux ans)."""
    durees, _, _ = _calculer(simulateur, [Metier(OFFICIER, 22.0, 1.0)],
                             naissance=1952, liquidation=60.5)
    assert [e.services for e in durees.emplois] == [16]
    durees, _, _ = _calculer(simulateur, [Metier(OFFICIER, 22.0, 1.0)],
                             naissance=1952, liquidation=61.0)
    assert durees.emplois == ()


@pytest.mark.parametrize("naissance, liquidation", [(1958, 62.0), (1962, 63.0)])
def test_l_ancien_militaire_garde_la_sienne_dans_sa_pension_militaire(
        simulateur, naissance, liquidation):
    """Vingt-deux ans de services militaires, puis fonctionnaire civil de l'État
    jusqu'à la liquidation, en 2020 ou en 2025. « À tous les militaires »
    jusqu'en août 2023, « à tous les militaires et anciens militaires » depuis :
    il était militaire quand l'armée l'a pensionné, et le cinquième de ses
    vingt-deux ans, dix-huit trimestres, est à cette pension, qu'il garde
    (L. 77) ; la civile n'en a rien."""
    metiers = [Metier(MILITAIRE, 18.0, 1.0), Metier("fonctionnaire_etat", 40.0, 1.0)]
    durees, _, pensions = _calculer(simulateur, metiers, naissance, liquidation)
    assert [(e.regime, e.services) for e in durees.emplois] == [("pension_militaire", 18)]
    assert "× 106/150" in pensions["pension_militaire"].detail


def test_dix_sept_ans_de_services_depuis_2011_quinze_avant(simulateur):
    """Seize ans de services militaires : rien en 2026, où il en faut dix-sept ;
    en 1996, où il en fallait quinze, un cinquième de seize ans, treize
    trimestres."""
    durees, _, _ = _calculer(simulateur, [Metier(MILITAIRE, 20.0, 1.0)],
                             naissance=1990, liquidation=36.0)
    assert durees.emplois == ()
    durees, _, _ = _calculer(simulateur, [Metier(MILITAIRE, 20.0, 1.0)],
                             naissance=1960, liquidation=36.0)
    assert [(e.version, e.services) for e in durees.emplois] == [
        ("redaction_du_14_juillet_1982", 13)]


def test_trois_annuites_de_1972_a_1975_et_rien_avant(simulateur):
    """La loi de finances pour 1972 accorde aux militaires rayés des cadres
    depuis le 1er janvier 1972 un cinquième du temps accompli, « dans la limite
    de trois annuités », à vingt-cinq ans de services, hors de L. 12 : sous le
    maximum. La loi du 30 octobre 1975 la rend permanente, cinq annuités."""
    durees, _, _ = _calculer(simulateur, [Metier(MILITAIRE, 18.0, 1.0)],
                             naissance=1925, liquidation=46.0)
    assert durees.emplois == ()
    durees, _, _ = _calculer(simulateur, [Metier(MILITAIRE, 18.0, 1.0)],
                             naissance=1927, liquidation=46.0)
    assert [(e.version, e.services, e.au_dela_du_maximum) for e in durees.emplois] == [
        ("loi_de_finances_pour_1972", 12, False)]
    durees, _, _ = _calculer(simulateur, [Metier(MILITAIRE, 18.0, 1.0)],
                             naissance=1930, liquidation=46.0)
    assert [(e.version, e.services) for e in durees.emplois] == [("loi_du_30_octobre_1975", 20)]


@pytest.mark.parametrize("emploi, regime, naissance", [
    (POLICIER, "fonction_publique_etat", 1965), (POMPIER, "cnracl", 1978)])
def test_la_pension_militaire_ne_prend_rien_a_celle_de_l_emploi_civil(
        simulateur, emploi, regime, naissance):
    """Militaire dix-huit ans, puis policier ou sapeur-pompier professionnel vingt-sept : il a
    deux pensions, la militaire, qu'il garde (L. 77), et celle de l'État ou de la CNRACL. La
    limite de vingt trimestres est celle des bonifications d'une même pension (L. 12 ; décret
    n° 2003-1306, article 15, IV) : la sienne au militaire, quatorze trimestres, et son plein au
    policier ou au pompier, vingt."""
    metiers = [Metier(MILITAIRE, 19.0, 1.0), Metier(emploi, 37.0, 1.0)]
    durees, _, _ = _calculer(simulateur, metiers, naissance, liquidation=64.0)
    assert [(e.regime, e.services) for e in durees.emplois] == [
        ("pension_militaire", 14), (regime, 20)]


@pytest.mark.parametrize("statut, regime, taux", [
    ("salarie_prive_non_cadre", "regime_general", "47.500%"),
    ("fonctionnaire_territorial_hospitalier", "cnracl", "71.250%"),
    ("fonctionnaire_etat", "fonction_publique_etat", "71.250%"),
])
def test_les_pensions_suivantes_comptent_ce_que_la_premiere_a_compte(
        simulateur, statut, regime, taux):
    """Né le 15 janvier 1965, sous l'uniforme de février 1989 à février 2004 : quinze ans et un
    mois, dont le cinquième, douze trimestres, entre à sa pension de mars 2004, où quinze ans
    suffisaient. Il en faut dix-sept depuis juillet 2011, mais cette pension ne se refait pas : ses
    154 trimestres d'octobre 2027 en font 166 sur 170, quatre de décote et non seize."""
    _, _, pensions = _calculer(
        simulateur, [Metier(MILITAIRE, 24 + 1 / 12, 1.0), Metier(statut, 39 + 2 / 12, 1.0)],
        naissance=1965, liquidation=62 + 8 / 12, jour=15)
    assert f"× taux {taux} ×" in pensions[regime].detail


def test_la_pension_deja_servie_ne_gagne_rien_a_une_regle_plus_douce(simulateur):
    """Né en janvier 1968, salarié six ans, policier vingt ans, puis douze ans aux égouts : sa
    pension de 2022 ne compte aucune bonification, la police seule faisant alors les vingt-sept
    ans. Les égouts les complètent depuis septembre 2023, sans rien ajouter à une pension déjà
    servie : le régime général lit en 2031 152 trimestres sur 172, et sa décote est celle des
    treize trimestres qui précèdent les soixante-sept ans, non de quatre."""
    metiers = [Metier("salarie_prive_non_cadre", 16.0, 1.0), Metier(POLICIER, 22.0, 1.0),
               Metier("fonctionnaire_territorial_hospitalier_super_actif", 42.0, 1.0)]
    _, _, pensions = _calculer(simulateur, metiers, naissance=1968, liquidation=54.0)
    assert "× taux 41.875% ×" in pensions["regime_general"].detail
