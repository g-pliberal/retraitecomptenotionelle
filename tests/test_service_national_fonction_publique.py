"""Le service national dans la pension de la fonction publique.

« Les services pris en compte dans la constitution du droit à pension sont : […]
2° Les services militaires » (L. 5 du code des pensions, LEGIARTI000047453644), et L. 11
les liquide, sauf déjà rémunérés par une pension ou une solde de réforme ; la CNRACL et
les ouvriers de l'État les prennent de L. 5 (décrets n° 2003-1306, articles 8 et 13, et
n° 2004-1056, article 4). Rien n'y demande d'être déjà en fonctions.

Un seul régime les compte (lettre ministérielle du 3 mai 2002, citée par la réponse à la
question écrite n° 4376, Assemblée nationale, 12e législature) : le premier régime de base
d'après le service ; « par dérogation […], en cas d'affiliation ultérieure à un régime
spécial, dès lors qu'une pension peut être liquidée au titre dudit régime, c'est à ce
dernier qu'il incombe de prendre en compte les périodes de service national », celui du
code des pensions avant les autres. Il revient au premier régime quand le régime spécial
n'attribue pas de pension, ou que l'année ne change rien au montant de la sienne (Cnav,
lettre du 16 mars 2004 et fiche 3.16 de la circulaire 2017-1).

Les prorata se posent à la main : quatre trimestres par année, 169 requis en 1962.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, coordonner, ouvrir

PRIVE = "salarie_prive_non_cadre"
ETAT = "fonctionnaire_etat"
HOPITAL = "fonctionnaire_territorial_hospitalier"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur, metiers, interruptions, naissance=1962, liquidation=64.0):
    """Né un 15 janvier ; `metiers` : le statut et l'année de son 1er janvier, à peu près."""
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", jour_naissance=15,
        metiers=[Metier(affiliation=statut, age_debut=float(annee - naissance))
                 for statut, annee in metiers],
        age_liquidation=liquidation, macro=simulateur.macro, interruptions=interruptions)


def _pensions(simulateur, *arguments, **options):
    resultat = simulateur.scenario_actuel.calculer(_carriere(simulateur, *arguments, **options))
    return {p.regime: p.detail for p in resultat.pensions_par_regime if p.montant}


@pytest.mark.parametrize("statut, regime", [
    (ETAT, "fonction_publique_etat"), (HOPITAL, "cnracl"), ("ouvrier_etat", "fspoeie")])
def test_le_service_d_avant_l_entree_compte_dans_la_pension(simulateur, statut, regime):
    """Salarié en 1982, sous les drapeaux en 1984, fonctionnaire de 1986 à 2025 : quarante
    ans de services et un an de service national, 164 trimestres. Le régime général garde
    1982, 1983 et 1985, et perd l'année qu'un autre compte."""
    metiers = [(PRIVE, 1982), (statut, 1986)]
    pensions = _pensions(simulateur, metiers, {1984: "service_militaire"})
    assert "× 164/169" in pensions[regime]
    assert "× 12/169" in pensions["regime_general"]


def test_le_service_ouvre_le_droit_a_pension(simulateur):
    """Quatorze ans d'hôpital, de 1984 à 1997, et le service de 1983 : les quinze ans de
    « services civils et militaires effectifs » sont là, et rien n'est rétabli."""
    metiers = [(PRIVE, 1982), (HOPITAL, 1984), (PRIVE, 1998)]
    pensions = _pensions(simulateur, metiers, {1983: "service_militaire"})
    assert "× 60/169" in pensions["cnracl"]
    assert "× 116/169" in pensions["regime_general"]
    assert "cnracl" not in _pensions(simulateur, metiers, {1983: "sans_activite"})


def test_le_service_en_fonctions_ouvre_aussi_le_droit(simulateur):
    """Le même agent, appelé en 1985, déjà hospitalier : quatorze ans d'emploi, un de service."""
    pensions = _pensions(simulateur, [(HOPITAL, 1984), (PRIVE, 1999)],
                         {1985: "service_militaire"})
    assert "× 60/169" in pensions["cnracl"]


@pytest.mark.parametrize("annee", [1983, 1985])
def test_sans_droit_a_pension_le_regime_general_le_compte(simulateur, annee):
    """Parti de l'hôpital en 1997 avant quinze ans : tout va au régime général, l'année de
    service comprise, qu'elle précède l'entrée ou qu'elle la suive : 1982 à 2025, 176."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), (HOPITAL, 1984), (PRIVE, 1997)],
                         {annee: "service_militaire"})
    assert "cnracl" not in pensions
    assert "× 169/169" in pensions["regime_general"]


def test_sans_droit_a_pension_la_duree_du_regime_general_est_entiere(simulateur):
    """Le même, entré en 1984 et appelé en 1985 : 168 trimestres, et non 164."""
    pensions = _pensions(simulateur, [(HOPITAL, 1984), (PRIVE, 1997)],
                         {1985: "service_militaire"})
    assert "× 168/169" in pensions["regime_general"]


def test_sans_effet_sur_la_pension_de_l_etat_il_reste_au_regime_general(simulateur):
    """Quarante-quatre ans à l'État font déjà le maximum : l'année « n'a pas d'incidence
    sur le montant », et le régime général garde ses deux ans."""
    pensions = _pensions(simulateur, [(PRIVE, 1980), (ETAT, 1982)],
                         {1981: "service_militaire"})
    assert "× 169/169" in pensions["fonction_publique_etat"]
    assert "× 8/169" in pensions["regime_general"]


def test_le_service_d_apres_la_radiation_n_est_pas_a_l_etat(simulateur):
    """Seize ans à l'État dès 1980, puis le privé, et un service en 1997 : l'affiliation au
    régime spécial ne le suit pas, et le régime général le compte."""
    pensions = _pensions(simulateur, [(ETAT, 1980), (PRIVE, 1996)],
                         {1997: "service_militaire"})
    assert "× 64/169" in pensions["fonction_publique_etat"]
    assert "× 120/169" in pensions["regime_general"]


def test_l_engage_compte_son_service_national(simulateur):
    """L. 11, 2° : « pour les militaires, les services énumérés aux articles L. 5 ». Le
    régime général ne garde que 1982 et les années d'après l'armée."""
    metiers = [(PRIVE, 1982), ("militaire", 1984), (PRIVE, 2004)]
    avec = simulateur.scenario_actuel.calculer(
        _carriere(simulateur, metiers, {1983: "service_militaire"}))
    sans = simulateur.scenario_actuel.calculer(
        _carriere(simulateur, metiers, {1983: "sans_activite"}))
    etat = [next(p for p in r.pensions_par_regime if p.regime == "fonction_publique_etat")
            for r in (avec, sans)]
    assert etat[0].montant > etat[1].montant, [p.detail for p in etat]
    general = next(p for p in avec.pensions_par_regime if p.regime == "regime_general")
    assert "× 92/169" in general.detail


def test_un_seul_regime_special_le_compte_celui_du_code_des_pensions(simulateur):
    """« Prioritairement » : appelé pendant ses années à la SNCF, puis fonctionnaire."""
    carriere = _carriere(simulateur, [("agent_sncf", 1982), (ETAT, 1990)],
                         {1984: "service_militaire"})
    coordination = coordonner.coordonner(simulateur.scenario_actuel, carriere)
    [regimes] = [regimes for ligne, regimes in zip(coordination.carriere.lignes,
                                                   coordination.regimes)
                 if ligne.annee == 1984]
    assert "fonction_publique_etat" in regimes and "sncf" not in regimes


def test_l_annee_de_maladie_ouvre_le_droit_a_pension(simulateur):
    """L. 9 excepte les congés de maladie du fonctionnaire en activité « dans la
    constitution du droit à pension » : quatorze ans d'emploi et un de maladie."""
    pensions = _pensions(simulateur, [(HOPITAL, 1984), (PRIVE, 1999)], {1990: "maladie"})
    assert "× 60/169" in pensions["cnracl"]


def test_l_annee_de_maladie_se_retablit_avec_les_autres(simulateur):
    """D. 173-16 rétablit « la période où il a été soumis à son régime », congés compris."""
    pensions = _pensions(simulateur, [(HOPITAL, 1984), (PRIVE, 1997)], {1990: "maladie"})
    assert "× 168/169" in pensions["regime_general"]


def test_le_service_de_la_derniere_annee_en_fonctions_compte(simulateur):
    """L. 5, 2° ne met aucun ordre entre le service et l'emploi : hospitalier de 1984 à
    1997, appelé en 1998, encore hospitalier."""
    pensions = _pensions(simulateur, [(HOPITAL, 1984), (PRIVE, 1999)],
                         {1998: "service_militaire"})
    assert "× 60/169" in pensions["cnracl"]


def test_l_ouvrier_de_l_etat_ne_prend_pas_l_annee_de_la_sncf(simulateur):
    """La lettre de 2002 ne met devant les autres régimes spéciaux que le code des pensions
    et la CNRACL, et le règlement de la SNCF ne cède l'année qu'à eux (décret n° 2008-639,
    article 7, II, 1°, LEGIARTI000054622844) : 26 ans d'ouvrier, et rien de plus."""
    pensions = _pensions(simulateur, [("agent_sncf", 1982), ("ouvrier_etat", 2000)],
                         {1984: "service_militaire"})
    assert "× 104/169" in pensions["fspoeie"]


def test_l_annee_qui_passe_le_maximum_reste_au_regime_general(simulateur):
    """168 trimestres à l'État, de 1983 à 2024 : l'année 1981 les porte à 169, 1982 n'y
    change rien, et le régime général la garde avec 1979 et 1980."""
    pensions = _pensions(simulateur, [(PRIVE, 1979), (ETAT, 1983)],
                         dict.fromkeys([1981, 1982], "service_militaire"), liquidation=63.0)
    assert "× 169/169" in pensions["fonction_publique_etat"]
    assert "× 12/169" in pensions["regime_general"]


# -- les services militaires de l'engagé ------------------------------------------

def _militaire(simulateur, metiers, interruptions):
    resultat = simulateur.scenario_actuel.calculer(_carriere(simulateur, metiers, interruptions))
    return next(p for p in resultat.pensions_par_regime if p.regime == "fonction_publique_etat")


@pytest.mark.parametrize("metiers, appel", [
    ([(PRIVE, 1982), ("militaire", 1984), (PRIVE, 1998)], 1983),
    ([("militaire", 1984), (PRIVE, 1999)], 1985)])
def test_quinze_ans_d_armee_service_compris_ouvrent_la_pension_a_la_sortie(
        simulateur, metiers, appel):
    """Quatorze ans d'engagement et un d'appel : quinze ans de « services militaires
    effectifs », jouissance immédiate (L. 24, II, 2°, LEGIARTI000006362725), et leur
    cinquième en plus (L. 12, i) : 60 et 12 trimestres sur 150."""
    pension = _militaire(simulateur, metiers, {appel: "service_militaire"})
    assert "× 72/150" in pension.detail
    assert f"depuis le 1er janvier {metiers[-1][1]}" in pension.detail


def test_le_cinquieme_porte_sur_le_service_national(simulateur):
    """Vingt ans d'engagement et un d'appel : 84 trimestres, et leur cinquième, 17."""
    pension = _militaire(simulateur, [(PRIVE, 1982), ("militaire", 1984), (PRIVE, 2004)],
                         {1983: "service_militaire"})
    assert "× 101/150" in pension.detail


# -- le relevé, qui a plusieurs lignes par année et des trimestres incomplets ------

def _releve(simulateur, lignes):
    return Carriere.depuis_releve(
        annee_naissance=1962, sexe="H", releve=lignes, age_liquidation=64.0,
        macro=simulateur.macro)


def _annee(annee, statut, trimestres=4, motif="emploi"):
    return {"annee": annee, "affiliation": statut, "revenu": 20_000.0 if motif == "emploi" else 0.0,
            "trimestres": trimestres, "type_periode": motif}


@pytest.mark.parametrize("trimestres, pensionne", [(0, False), (1, False), (4, True)])
def test_au_releve_le_service_ouvre_le_droit_pour_ses_trimestres(
        simulateur, trimestres, pensionne):
    """Quatorze ans d'hôpital : un trimestre d'appel fait quatorze ans et trois mois."""
    carriere = _releve(simulateur, [
        _annee(1982, PRIVE), _annee(1983, PRIVE, trimestres, "service_militaire"),
        *(_annee(annee, HOPITAL) for annee in range(1984, 1998)),
        *(_annee(annee, PRIVE) for annee in range(1998, 2026))])
    regimes = {p.regime for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
               if p.montant}
    assert ("cnracl" in regimes) is pensionne


def test_au_releve_l_appel_et_l_embauche_la_meme_annee(simulateur):
    """Deux trimestres d'appel puis deux d'hôpital en 1983 : la caisse les a tous les
    quatre, et ceux des quinze années qui suivent."""
    carriere = _releve(simulateur, [
        _annee(1982, PRIVE), _annee(1983, PRIVE, 2, "service_militaire"),
        _annee(1983, HOPITAL, 2),
        *(_annee(annee, HOPITAL) for annee in range(1984, 1999)),
        *(_annee(annee, PRIVE) for annee in range(1999, 2026))])
    pensions = {p.regime: p.detail for p in
                simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}
    assert "× 64/169" in pensions["cnracl"]
    assert "× 112/169" in pensions["regime_general"]


# -- ce que la seconde relecture a trouvé -------------------------------------------

@pytest.mark.parametrize("metiers, appel", [
    ([(ETAT, 1984), ("militaire", 1986), (PRIVE, 2002)], 1985),
    ([(PRIVE, 1982), (ETAT, 1984), ("militaire", 1985), (PRIVE, 2001)], 1983)])
def test_l_appel_est_un_service_militaire_meme_quand_un_emploi_civil_le_suit(
        simulateur, metiers, appel):
    """Seize ans d'engagement et un d'appel ouvrent le cinquième (L. 12, i) à qui fut aussi
    fonctionnaire un an ou deux : dix-huit ans de services, 72, et 14 de bonification."""
    pension = _militaire(simulateur, metiers, {appel: "service_militaire"})
    assert "× 86/150" in pension.detail


def test_l_appel_n_entre_qu_une_fois_dans_les_services_de_l_egoutier(simulateur):
    """Trente-deux ans de services, « déduction faite » du service national (décret
    n° 2003-1306, article 25) : l'appel ne s'y ajoute pas en plus de s'en déduire."""
    def droit(premier):
        carriere = _carriere(simulateur, [
            (PRIVE, 1986), (premier, 1988), (ETAT, 1990),
            ("fonctionnaire_territorial_hospitalier_super_actif", 1991)],
            {1987: "service_militaire"}, naissance=1965, liquidation=53.0)
        return ouvrir.age_ouverture_droit(simulateur.scenario_actuel, carriere)
    assert droit("militaire") == droit(ETAT)


@pytest.mark.parametrize("statut", ["militaire", ETAT])
def test_l_annee_saisie_sous_un_statut_public_jamais_exerce_ne_se_perd_pas(simulateur, statut):
    """L'appelé qui se dit militaire l'année de son service, et n'a servi l'État que
    là : le premier régime d'après, le régime général, la compte."""
    pensions = _pensions(simulateur, [(PRIVE, 1982), (statut, 1983), (PRIVE, 1984)],
                         {1983: "service_militaire"}, liquidation=62.0)
    assert "× 168/169" in pensions["regime_general"]


def test_l_annee_deja_pleine_a_l_hopital_reste_au_regime_general(simulateur):
    """Au relevé, une année d'emploi entière à la caisse ne reçoit rien de plus."""
    carriere = _releve(simulateur, [
        _annee(1982, PRIVE), *(_annee(annee, HOPITAL) for annee in range(1983, 2010)),
        _annee(1985, PRIVE, 4, "service_militaire"),
        *(_annee(annee, PRIVE) for annee in range(2010, 2026))])
    pensions = {p.regime: p.detail for p in
                simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}
    assert "× 108/169" in pensions["cnracl"]
    assert "× 72/169" in pensions["regime_general"]
