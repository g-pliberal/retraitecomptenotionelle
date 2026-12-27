"""Le fonctionnaire en congé avant de partir, ou au chômage après.

LE CONGÉ QUI FINIT LA CARRIÈRE. La durée de services qui ouvre la pension, quinze ans puis deux,
se lit à la radiation des cadres (L. 4 et R. 4-1 du code des pensions ; décret n° 2003-1306,
article 7). Le fonctionnaire en congé de maladie ou de maternité est en activité, celui en congé
parental dans une position statutaire : aucun n'est radié avant le bout de son congé. Le modèle
le disait parti au dernier jour travaillé, et opposait quinze ans à qui n'en devait que deux.

LE CHÔMAGE. « Les périodes de chômage ne sont pas prises en compte par le régime de retraite des
fonctionnaires territoriaux […] car celles-ci sont prises en compte par le régime général »
(réponse à la question n° 2280, JO du 12 février 2013, page 1635). Encore faut-il en avoir relevé
« antérieurement à la période de chômage » (circulaire Cnav n° 2017-1, fiche 3.2) : la lettre de
la Cnav du 8 janvier 1991 l'ouvre à l'agent radié des cadres sans droit à pension, que L. 65
rétablit au régime général, et au pensionné qui y a été affilié avant son régime spécial, à
personne d'autre. Depuis le 1er novembre 2019, l'avoir été à la sécurité sociale des indépendants
suffit (circulaire Cnav n° 2020-25 ; guide de la DGAFP sur le chômage, édition 2021, fiche 8).
Le modèle laissait ces années au régime de la fonction publique, qui n'en fait rien : perdues
dans la pension du régime général, elles comptaient dans la durée tous régimes de qui n'y a
jamais cotisé.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import rendre

from facade import Carriere, Simulateur, coordonner

PRIVE = "salarie_prive_non_cadre"
HOPITAL = "fonctionnaire_territorial_hospitalier"
ETAT = "fonctionnaire_etat"


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _carriere(s: Simulateur, metiers: list[tuple[str, int]], interruptions: dict[int, str],
              fin: int | None = None, naissance: int = 1960, depart: float = 64,
              **kwargs) -> Carriere:
    """`metiers` : les statuts et l'année où chacun commence ; plus rien depuis l'année `fin`."""
    sans_rien = range(fin, naissance + int(depart) + 1) if fin else ()
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe=kwargs.pop("sexe", "F"), jour_naissance=15,
        macro=s.macro, age_liquidation=depart,
        metiers=[Metier(affiliation=statut, age_debut=debut - naissance)
                 for statut, debut in metiers],
        interruptions={**interruptions, **{annee: "sans_activite" for annee in sans_rien}},
        **kwargs)


def _pensions(s: Simulateur, carriere: Carriere) -> dict:
    return {p.regime: p for p in s.scenario_actuel.calculer(carriere).pensions_par_regime
            if p.montant}


def _au_releve(s: Simulateur, annees: list[tuple[int, str, str, int]], naissance: int = 1960,
               depart: float = 64) -> Carriere:
    """Une carrière lue sur un relevé : l'année, le statut, la nature de la période, ses trimestres."""
    return Carriere.depuis_releve(
        annee_naissance=naissance, sexe="F", jour_naissance=15, macro=s.macro,
        age_liquidation=depart, releve=[
            {"annee": annee, "affiliation": statut, "type_periode": nature, "trimestres": trimestres,
             "revenu": 20000.0 if nature == "emploi" else 0.0}
            for annee, statut, nature, trimestres in annees])


def _validee_par(s: Simulateur, carriere: Carriere, annee: int) -> str:
    """Le régime qui valide le chômage de cette année, une fois les affiliations coordonnées."""
    lignes = coordonner.retablir(s.scenario_actuel, carriere).lignes
    return next(ligne.validee_par for ligne in lignes
                if ligne.annee == annee and ligne.type_periode != "emploi")


def _trimestres(pension) -> int:
    return int(re.search(r"× (\d+)/\d+", pension.detail).group(1))


def _periode(premiere: int, derniere: int, motif: str) -> dict[int, str]:
    return {annee: motif for annee in range(premiere, derniere + 1)}


# -- le congé qui finit la carrière -------------------------------------------------------------

@pytest.mark.parametrize("statut, regime", [
    (HOPITAL, "cnracl"), (ETAT, "fonction_publique_etat"), ("ouvrier_etat", "fspoeie")])
@pytest.mark.parametrize("motif", ["maladie", "maternite", "accident_travail"])
def test_le_conge_qui_finit_la_carriere_retarde_la_radiation(s, statut, regime, motif):
    """Trois ans de fonctions, 2007 à 2009, puis en congé jusqu'à la fin de 2011 : radié le
    1er janvier 2012, à qui deux ans suffisent. Cinq ans de services, vingt trimestres."""
    pensions = _pensions(s, _carriere(
        s, [(PRIVE, 1980), (statut, 2007), (PRIVE, 2012)], _periode(2010, 2011, motif)))
    assert _trimestres(pensions[regime]) == 20
    assert "ircantec" not in pensions


@pytest.mark.parametrize("derniere, trimestres", [(2011, 20), (2015, 24)])
def test_le_conge_parental_aussi(s, derniere, trimestres):
    """Le parent reste titulaire tout son congé, en disponibilité au besoin ; trois ans par enfant
    entrent en services (L. 9, 1°)."""
    pensions = _pensions(s, _carriere(
        s, [(PRIVE, 1995), (HOPITAL, 2007), (PRIVE, derniere + 1)],
        _periode(2010, derniere, "education_enfant"), naissance=1975, depart=67,
        sexe="H", nombre_enfants=1, naissances_enfants=("2009-06-10",)))
    assert _trimestres(pensions["cnracl"]) == trimestres


def test_elever_un_enfant_ne_retient_l_agent_que_jusqu_a_ses_huit_ans(s):
    """« Disponibilité pour élever un enfant de moins de 8 ans. Jusqu'aux 8 ans de l'enfant » (code
    des pensions, R. 9) ; non réintégré ensuite, l'agent est radié (loi n° 83-634, article 24).
    Six ans de fonctions, puis un enfant à élever depuis 1991 : radié avant 2011, sans quinze ans."""
    def pensions(enfants, *metiers):
        return _pensions(s, _carriere(s, list(metiers), _periode(
            metiers[-1][1] + (6 if len(metiers) == 1 else 3), 2024, "education_enfant"),
            sexe="H", nombre_enfants=enfants))

    assert "cnracl" not in pensions(1, (HOPITAL, 1985))
    # Radié de même, faute d'enfant, le jour où il cesse de travailler, à la fin de 2009.
    assert "cnracl" not in pensions(0, (PRIVE, 1985), (HOPITAL, 2007))
    assert "cnracl" in pensions(1, (PRIVE, 1985), (HOPITAL, 2007))


def test_le_conge_puis_le_chomage(s):
    """Malade en 2009 et 2010, au chômage en 2011 et 2012 : radié le 1er janvier 2011, après
    quatre ans de services."""
    pensions = _pensions(s, _carriere(
        s, [(PRIVE, 1980), (HOPITAL, 2007), (PRIVE, 2013)],
        {**_periode(2009, 2010, "maladie"), **_periode(2011, 2012, "chomage_indemnise")}))
    assert _trimestres(pensions["cnracl"]) == 16


@pytest.mark.parametrize("motif", ["chomage_indemnise", "sans_activite", "invalidite"])
def test_ce_qui_n_est_pas_un_conge_ne_retarde_rien(s, motif):
    """Le chômeur n'est plus fonctionnaire. L'invalide non plus : son régime le radie et le
    pensionne à la date que la saisie demande à part."""
    pensions = _pensions(s, _carriere(
        s, [(PRIVE, 1980), (HOPITAL, 2007), (PRIVE, 2012)], _periode(2010, 2011, motif)))
    assert "cnracl" not in pensions
    assert "ircantec" in pensions


def test_le_malade_qui_a_change_d_employeur_etait_parti(s):
    """Le même congé, dans l'emploi privé d'après : radié à la fin de 2009, sans ses quinze ans."""
    pensions = _pensions(s, _carriere(
        s, [(PRIVE, 1980), (HOPITAL, 2007), (PRIVE, 2010)], _periode(2010, 2011, "maladie")))
    assert "cnracl" not in pensions


# -- le chômage ---------------------------------------------------------------------------------

CHOMAGES = ["chomage_indemnise", "chomage_solidarite"]


@pytest.mark.parametrize("statut", [HOPITAL, ETAT, "ouvrier_etat", "militaire", "agent_seita"])
@pytest.mark.parametrize("motif", CHOMAGES)
def test_le_chomage_du_retabli_compte_au_regime_general(s, statut, motif):
    """Dix ans de fonctions, 1980 à 1989, deux ans de chômage, huit ans dans le privé :
    40 trimestres rétablis, 8 de chômage, 32 d'emploi, 80 au régime général."""
    pensions = _pensions(s, _carriere(
        s, [(statut, 1980), (PRIVE, 1992)], _periode(1990, 1991, motif), fin=2000))
    assert set(pensions) >= {"regime_general", "ircantec"}
    assert _trimestres(pensions["regime_general"]) == 80


@pytest.mark.parametrize("statut, regime", [
    (HOPITAL, "cnracl"), (ETAT, "fonction_publique_etat"), ("ouvrier_etat", "fspoeie")])
def test_le_chomage_du_pensionne_compte_au_regime_general_s_il_en_a_releve(s, statut, regime):
    """Quatre ans dans le privé, vingt de fonctions, deux de chômage, six dans le privé : 80
    trimestres à son régime, 16 + 8 + 24 = 48 au régime général."""
    pensions = _pensions(s, _carriere(
        s, [(PRIVE, 1978), (statut, 1982), (PRIVE, 2004)],
        _periode(2002, 2003, "chomage_indemnise"), fin=2010))
    assert _trimestres(pensions[regime]) == 80
    assert _trimestres(pensions["regime_general"]) == 48


def test_le_chomage_de_qui_n_a_jamais_cotise_au_regime_general_ne_compte_nulle_part(s):
    """Vingt ans de fonctions, deux de chômage, puis le privé : faute d'affiliation antérieure, ni
    trimestre au régime général, ni durée tous régimes ; la pension est celle de deux ans sans
    rien."""
    def pensions(motif):
        return _pensions(s, _carriere(
            s, [(HOPITAL, 1982), (PRIVE, 2004)], _periode(2002, 2003, motif)))

    chomeur, sans_rien = pensions("chomage_indemnise"), pensions("sans_activite")
    assert _trimestres(chomeur["regime_general"]) == _trimestres(sans_rien["regime_general"])
    assert {code: round(p.montant, 2) for code, p in chomeur.items()} == {
        code: round(p.montant, 2) for code, p in sans_rien.items()}


def test_quelques_mois_au_prive_juste_avant_suffisent(s):
    """« dès lors qu'un versement de cotisations, si minime soit-il, est intervenu avant la période »
    (circulaire 2017-1, fiche 3.2) : cinq mois dans le privé en 1981, l'année où l'hôpital
    l'embauche. Seize ans et neuf mois de fonctions, puis deux ans de chômage : huit trimestres."""
    def trimestres(motif):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1960, sexe="F", jour_naissance=1, macro=s.macro, age_liquidation=64,
            metiers=[Metier(affiliation=PRIVE, age_debut=21), Metier(HOPITAL, 21 + 5 / 12),
                     Metier(PRIVE, 44)],
            interruptions=_periode(2002, 2003, motif))
        return _trimestres(_pensions(s, carriere)["regime_general"])

    assert trimestres("chomage_indemnise") == trimestres("sans_activite") + 8


@pytest.mark.parametrize("depart, trimestres", [(62, 8), (63, 16)])
@pytest.mark.parametrize("activite", ["artisan", "profession_liberale", "exploitant_agricole"])
def test_l_independant_perdait_sa_qualite_d_assure_jusqu_en_novembre_2019(
        s, activite, depart, trimestres):
    """Deux ans dans le privé, deux à son compte, vingt de fonctions, deux de chômage. L'activité
    non salariée faisait « perdre la qualité d'assuré social au régime général » (circulaire
    2017-1, fiche 3.2). Elle ne le fait plus pour les pensions prises depuis le 1er novembre 2019 :
    la dernière activité « salariée » décide (code de la sécurité sociale, D. 173-21-3-1, 4°). Né en
    janvier 1957 : pension en 2019, puis en 2020."""
    carriere = _carriere(
        s, [(PRIVE, 1978), (activite, 1980), (HOPITAL, 1982)],
        _periode(2002, 2003, "chomage_indemnise"), fin=2004, naissance=1957, depart=depart)
    lignes = coordonner.coordonner(s.scenario_actuel, carriere).donnees()["lignes"]
    au_regime_general = sum(
        source.trimestres_valides for source, ligne in zip(carriere.lignes, lignes)
        if source.annee < 1980 or (source.annee in (2002, 2003)
                                   and "regime_general" in ligne["regimes"]))
    assert au_regime_general == trimestres


@pytest.mark.parametrize("depart, regime, trimestres", [(62, "", 16), (63, "regime_general", 24)])
def test_l_artisan_qui_n_a_jamais_ete_salarie_du_prive(s, depart, regime, trimestres):
    """« soit en tant que salarié […], soit en tant que travailleur indépendant » (guide de la
    DGAFP, 2021, fiche 8) : la seconde branche ne vaut que depuis le 1er novembre 2019. Ces deux
    ans de chômage s'ajoutent alors aux quatre d'artisan, dans sa retraite unique (L. 173-1-2)."""
    carriere = _carriere(
        s, [("artisan", 1978), (HOPITAL, 1982)], _periode(2002, 2003, "chomage_indemnise"),
        fin=2004, naissance=1957, depart=depart)
    assert _validee_par(s, carriere, 2002) == regime
    assert _trimestres(_pensions(s, carriere)["cancava"]) == trimestres


def test_deux_activites_la_meme_annee_gardent_la_qualite(s):
    """Artisan et salarié à la fois, jusqu'à l'hôpital, sur un relevé : l'activité non salariée ne
    fait perdre la qualité qu'entre « la date à laquelle l'assuré a cessé de cotiser au régime
    général et le début de la période ». L'ordre des lignes du relevé n'y change rien."""
    def validee(*statuts):
        carriere = _au_releve(s, [
            *[(annee, statut, "emploi", 4) for annee in range(1978, 1982) for statut in statuts],
            *[(annee, HOPITAL, "emploi", 4) for annee in range(1982, 2002)],
            *[(annee, HOPITAL, "chomage_indemnise", 4) for annee in (2002, 2003)],
            *[(annee, PRIVE, "emploi", 4) for annee in range(2004, 2016)]], naissance=1957, depart=62)
        return _validee_par(s, carriere, 2002)

    assert validee("artisan", PRIVE) == validee(PRIVE, "artisan") == "regime_general"


def test_l_emploi_d_apres_ne_donne_pas_la_qualite(s):
    """La qualité s'apprécie « antérieurement à la période de chômage » : le premier emploi privé
    prend la suite d'un chômage commencé l'année d'avant, qui reste perdu en entier."""
    carriere = _au_releve(s, [
        *[(annee, HOPITAL, "emploi", 4) for annee in range(1982, 2002)],
        (2002, HOPITAL, "chomage_indemnise", 4), (2003, HOPITAL, "chomage_indemnise", 2),
        (2003, PRIVE, "emploi", 2), *[(annee, PRIVE, "emploi", 4) for annee in range(2004, 2024)]])
    assert [_validee_par(s, carriere, annee) for annee in (2002, 2003)] == ["", ""]


def test_le_chomage_entre_deux_periodes_de_fonctions(s):
    """Cinq ans de chômage au milieu d'une carrière d'État : au régime général de qui a cotisé dans
    le privé avant, nulle part sinon."""
    chomage = _periode(2000, 2004, "chomage_indemnise")
    avant = _pensions(s, _carriere(s, [(PRIVE, 1980), (ETAT, 1984)], chomage))
    assert _trimestres(avant["regime_general"]) == 16 + 20
    assert "regime_general" not in _pensions(s, _carriere(s, [(ETAT, 1984)], chomage))


def test_le_chomage_d_avant_la_cnracl(s):
    """La caisse date de 1945 : le statut n'a pas de régime dans le modèle avant elle, et le chômage de
    1943 suit la même règle que celui de 1946."""
    def carriere(debut):
        return _carriere(s, [(PRIVE, 1931), (HOPITAL, 1934)] if debut else [(HOPITAL, 1934)],
                         {1943: "chomage_indemnise", 1946: "chomage_indemnise"},
                         fin=1961, naissance=1905, depart=65)

    assert [_validee_par(s, carriere(True), a) for a in (1943, 1946)] == ["regime_general"] * 2
    lignes = coordonner.retablir(s.scenario_actuel, carriere(False)).lignes
    assert [ligne.trimestres_valides for ligne in lignes if ligne.annee in (1943, 1946)] == [0, 0]


def test_le_chomage_non_indemnise_garde_la_borne_du_regime_general(s):
    """R. 351-12, 4°, d : la première période, dans la limite d'un an avant 2011. Dix ans de fonctions,
    trois sans allocation, sept dans le privé : 40 + 4 + 28 trimestres."""
    for statut in (HOPITAL, PRIVE):
        pensions = _pensions(s, _carriere(
            s, [(statut, 1980), (PRIVE, 1993)], _periode(1990, 1992, "chomage_non_indemnise"),
            fin=2000))
        assert _trimestres(pensions["regime_general"]) == 72


@pytest.mark.parametrize("metiers", [
    [(HOPITAL, 1980), (PRIVE, 1992)], [(PRIVE, 1975), (HOPITAL, 1980), (PRIVE, 2002)]])
def test_le_chomage_du_fonctionnaire_n_ouvre_aucun_point(s, metiers):
    """À l'Ircantec, le chômage doit être indemnisé « au titre d'un emploi relevant de
    l'institution » (arrêté du 30 décembre 1970, article 11 ter) ; à l'Agirc-Arrco, l'employeur
    public doit avoir passé convention (guide de la DGAFP, fiche 8, 2-3-1)."""
    premiere = metiers[-1][1] - 2

    def points(motif):
        pensions = _pensions(s, _carriere(
            s, metiers, _periode(premiere, premiere + 1, motif), fin=2010, depart=67))
        return {code: re.match(r"[\d,.]+ points", p.detail).group(0)
                for code, p in pensions.items() if "points" in p.detail}

    assert points("chomage_indemnise") == points("sans_activite") != {}


def test_la_carriere_dit_qui_valide_ce_chomage(s):
    """Ce que lisent les étapes suivantes : le régime qui valide l'année ; et, sans lui, une année
    qui ne valide rien et n'est pas réputée cotisée pour la carrière longue (D. 351-1-2)."""
    def annee(*metiers):
        carriere = _carriere(s, list(metiers), _periode(2002, 2003, "chomage_indemnise"))
        return next(ligne for ligne in coordonner.retablir(s.scenario_actuel, carriere).lignes
                    if ligne.annee == 2002)

    validee = annee((PRIVE, 1978), (HOPITAL, 1982), (PRIVE, 2004))
    assert (validee.validee_par, validee.trimestres_valides) == ("regime_general", 4)
    perdue = annee((HOPITAL, 1982), (PRIVE, 2004))
    assert (perdue.validee_par, perdue.trimestres_valides, perdue.reputes_cotises_nature) == (
        "", 0, "")


# -- la page de résultats -------------------------------------------------------------------------

def _notes(**saisie) -> list[str]:
    """Les notes du chômage que nul régime ne compte, sous les résultats."""
    corps = rendre("/simuler", {"naissance": "1960", "liquidation": "64", **saisie})[1]
    return [" ".join(trouvee.groups()) for trouvee in re.finditer(
        r'<div class="note"><strong>(Chômage [^<]*)</strong>(.*?)</div>', corps)]


def _note(**saisie) -> str | None:
    """La seule note du chômage que nul régime ne compte ; rien sans elle."""
    notes = _notes(**saisie)
    assert len(notes) <= 1
    return notes[0] if notes else None


@pytest.mark.parametrize("interruptions, periode", [
    ("2002:2003:chomage_indemnise", "de 2002 à 2003"), ("2003:2003:chomage_solidarite", "en 2003")])
def test_les_resultats_disent_quel_chomage_ne_compte_pas(interruptions, periode):
    """Vingt ans de fonctions, puis au chômage avant un premier emploi dans le privé : la page dit
    pourquoi ces années manquent, et qu'un emploi oublié d'avant les rendrait."""
    note = _note(statut=HOPITAL, debut="22", metier2_statut=PRIVE, metier2_debut="44",
                 interruptions=interruptions)
    assert note is not None
    assert [dit for dit in (periode, "régime général", "avant", "même court", "commerçant")
            if dit not in note] == []


def test_les_resultats_disent_que_l_independant_avait_quitte_le_regime_general():
    """Pension de 2019 : salarié du privé, puis artisan, puis à l'hôpital. Il a cotisé avant, et un
    emploi de plus n'y changerait rien : la page ne le lui conseille pas."""
    note = _note(naissance="1957", liquidation="62", statut=PRIVE, debut="21",
                 metier2_statut="artisan", metier2_debut="23", metier3_statut=HOPITAL,
                 metier3_debut="25", interruptions="2002:2003:chomage_indemnise")
    assert note is not None and "activité indépendante" in note
    assert "ajoutez" not in note


def test_deux_chomages_perdus_ont_chacun_leur_raison():
    """Pension de 2019 : à l'hôpital, puis un premier chômage ; salarié du privé, artisan, de nouveau
    à l'hôpital, puis un second. Un emploi oublié ne rendrait que le premier."""
    avant, apres = _notes(
        naissance="1957", liquidation="62", statut=HOPITAL, debut="22", metier2_statut=PRIVE,
        metier2_debut="35", metier3_statut="artisan", metier3_debut="40", metier4_statut=HOPITAL,
        metier4_debut="45",
        interruptions="1990:1991:chomage_indemnise,2010:2011:chomage_indemnise")
    assert "de 1990 à 1991" in avant and "ajoutez" in avant and "indépendante" not in avant
    assert "de 2010 à 2011" in apres and "indépendante" in apres and "ajoutez" not in apres


def test_l_emploi_prive_pris_pendant_le_chomage_ne_fait_pas_un_independant():
    """À l'hôpital depuis 1982, avec un emploi privé en plus depuis 2016, au chômage en 2016 et 2017 :
    la page n'invente pas une activité indépendante."""
    note = _note(statut=HOPITAL, debut="22", metier2_statut=PRIVE, metier2_debut="56",
                 metier2_salaire="0.3", metier2_cumul="oui",
                 interruptions="2016:2017:chomage_indemnise")
    assert note is not None and "de 2016 à 2017" in note
    assert "ajoutez" in note and "indépendante" not in note


def test_le_chomage_qui_compte_n_a_pas_de_note():
    """Qui a cotisé au privé avant ses fonctions, qui y est rétabli, et qui n'a pas chômé."""
    fonctions = {"metier2_statut": HOPITAL, "metier2_debut": "22", "metier3_statut": PRIVE,
                 "metier3_debut": "44"}
    assert _note(statut=PRIVE, debut="18", interruptions="2002:2003:chomage_indemnise",
                 **fonctions) is None
    assert _note(statut=HOPITAL, debut="20", metier2_statut=PRIVE, metier2_debut="32",
                 interruptions="1990:1991:chomage_indemnise") is None
    assert _note(statut=HOPITAL, debut="22", metier2_statut=PRIVE, metier2_debut="44",
                 interruptions="2002:2003:sans_activite") is None
