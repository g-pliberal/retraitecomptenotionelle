"""Un seul plafond de la sécurité sociale pour tous les employeurs à la fois.

« Pour tout assuré qui travaille régulièrement et simultanément pour le compte
de deux ou plusieurs employeurs, la part des cotisations incombant à chacun des
employeurs est déterminée au prorata des rémunérations qu'ils ont
respectivement versées dans la limite des maxima » (code de la sécurité
sociale, L. 242-3 ; avant lui, décret n° 46-1378 du 8 juin 1946, article 147,
paragraphe 4). L'Agirc et l'Arrco découpent leurs tranches « suivant le
principe adopté par le régime général » (guide réglementaire du 10 mars 2016,
V.1.2.3.1 ; circulaire 2019-1-DRJ, fiche 3, II.1.2.4) ; l'Ircantec a sa règle
propre (décret n° 70-1277, article 7, paragraphe 6, devenu le VIII puis le IX).

Un employeur n'a donc du plafond que la part que son salaire fait du total, et
les tranches de tous réunies sont celles d'un emploi unique au même salaire.
Fiche ``plafond_partage_entre_employeurs``.
"""

from __future__ import annotations

import pytest

from facade import (
    Carriere, Simulateur, acquerir, compter, contributions_d_une_carriere, coordonner)
from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, Metier

AGIRC = {"agirc"}
ARRCO = {"arrco", "arrco_tranche_2"}


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(annee: int, *emplois, **reste) -> Carriere:
    """Une seule année, un emploi par couple ``(statut, salaire)``, ou par
    ligne toute faite."""
    return Carriere(
        annee_naissance=annee - 40, mois_naissance=1, jour_naissance=15, sexe="H",
        age_liquidation=70.0,
        lignes=[emploi if isinstance(emploi, AnneeCarriere)
                else AnneeCarriere(annee=annee, revenu=emploi[1], affiliation=emploi[0])
                for emploi in emplois],
        **reste)


def _points(simulateur, carriere, regimes) -> list[float]:
    """Les points de ces régimes, tranche par tranche, dans l'ordre des emplois."""
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination, compter.compter(actuel, coordination))
    return [points for regime, _, points, _ in droits.points if regime in regimes]


def _plafond(simulateur, annee: int) -> float:
    return simulateur.macro.plafond_securite_sociale(annee)


# -- les exemples que les caisses publient -----------------------------------------


@pytest.mark.exterieure(
    "Ircantec, « Le calcul des cotisations des salariés à employeurs multiples »")
@pytest.mark.parametrize("ici, ailleurs, attendus", [
    pytest.param(19_250, 30_500, [178, 28], id="employeur A"),
    pytest.param(30_500, 19_250, [282, 44], id="employeur B"),
])
def test_l_exemple_de_l_ircantec(simulateur, ici, ailleurs, attendus):
    """« Le calcul des cotisations des salariés à employeurs multiples »
    (ircantec.retraites.fr), au plafond de 47 100 € de 2025 : l'employeur A
    verse 19 250 €, l'employeur B 30 500 €. Tranche A de A, 47 100 / 49 750 ×
    19 250 = 18 225 €, et 1 025 € en tranche B, soit 178 et 28 points ; de B,
    28 875 € et 1 625 €, 282 et 44 points. L'autre employeur est ici du privé :
    il compte comme s'il relevait du régime (article 7, IX)."""
    carriere = _carriere(2025, ("contractuel_public", ici),
                         ("salarie_prive_non_cadre", ailleurs))
    assert [round(p) for p in _points(simulateur, carriere, {"ircantec"})] == attendus


@pytest.mark.exterieure(
    "Ircantec, « Le calcul des cotisations des salariés à employeurs multiples »")
def test_deux_employeurs_de_l_ircantec_font_532_points_et_non_486(simulateur):
    """Le même exemple, les deux employeurs au régime : « Le nombre total de
    points de retraite est de 532 au lieu de 486. »"""
    carriere = _carriere(2025, ("contractuel_public", 19_250),
                         ("maitre_enseignement_prive", 30_500))
    assert sum(_points(simulateur, carriere, {"ircantec"})) == pytest.approx(532, abs=0.5)


@pytest.mark.exterieure("Agirc-Arrco, circulaire 2019-1-DRJ, fiche 3, II.1.2.4")
def test_l_exemple_de_l_agirc_arrco_en_2019(simulateur):
    """Circulaire 2019-1-DRJ, fiche 3, II.1.2.4 : 1 500 € par mois chez A et
    2 000 € chez B ; la tranche 1 vaut « Plafond mensuel de la sécurité sociale
    x 1500/3500 pour l'employeur A » et « x 2000/3500 pour l'employeur B ». Le
    reste du salaire est en tranche 2, dont le plafond est celui de la
    tranche 1 multiplié par huit. Plafond mensuel de 3 377 €, points à 6,20 % et
    17 %, valeur d'achat de 17,0571 €."""
    attendus = []
    for salaire in (1_500, 2_000):
        tranche_1 = 3_377 * salaire / 3_500
        attendus += [12 * tranche_1 * 0.062 / 17.0571,
                     12 * (salaire - tranche_1) * 0.17 / 17.0571]
    carriere = _carriere(2019, ("salarie_prive_non_cadre", 12 * 1_500),
                         ("salarie_prive_cadre", 12 * 2_000))
    assert _points(simulateur, carriere, {"agirc_arrco"}) == pytest.approx(attendus, rel=1e-3)


# -- la règle de l'Agirc et de l'Arrco avant 2019 ----------------------------------


def test_les_tranches_du_cadre_partent_du_plafond_reduit(simulateur):
    """Guide réglementaire Agirc-Arrco du 10 mars 2016, V.1.2.3.1, a et c : la
    fraction T1 de chaque emploi est « au prorata du salaire versé par chaque
    employeur relevant du régime général ou des assurances sociales agricoles
    par rapport à l'ensemble des rémunérations » ; les tranches B et C du cadre
    sont « fixées en fonction du plafond réduit déclaré pour chaque emploi ».

    En 2010, un cadre payé un plafond, et un demi-plafond comme contractuel : il
    a deux tiers du plafond chez le premier employeur, le tiers de son salaire en
    tranche B. Seul, il n'y aurait rien, que la garantie de 120 points."""
    plafond = _plafond(simulateur, 2010)
    deux = _carriere(2010, ("salarie_prive_cadre", plafond),
                     ("contractuel_public", plafond / 2))
    seul = _carriere(2010, ("salarie_prive_cadre", plafond))
    double = _carriere(2010, ("salarie_prive_cadre", 2 * plafond))
    assert sum(_points(simulateur, deux, {"arrco"})) == pytest.approx(
        2 / 3 * sum(_points(simulateur, seul, {"arrco"})), rel=1e-3)
    # La tranche B de deux plafonds est d'un plafond : ici, d'un tiers.
    assert sum(_points(simulateur, deux, AGIRC)) == pytest.approx(
        sum(_points(simulateur, double, AGIRC)) / 3, rel=1e-3)


def test_la_garantie_minimale_de_points_suit_le_plafond(simulateur):
    """Même guide, c : « la GMP (garantie minimale de points) est réduite dans
    les mêmes proportions que le plafond ». Un tiers des salaires, un tiers des
    120 points."""
    plafond = _plafond(simulateur, 2010)
    carriere = _carriere(2010, ("salarie_prive_cadre", 0.3 * plafond),
                         ("salarie_prive_non_cadre", 0.6 * plafond))
    assert sum(_points(simulateur, carriere, AGIRC)) == pytest.approx(40, rel=1e-3)


@pytest.mark.parametrize("quotite, points", [(0.5, 40), (0.2, 24)])
def test_la_garantie_du_temps_partiel_n_est_pas_reduite_deux_fois(
        simulateur, quotite, points):
    """Le temps partiel réduit aussi la garantie (même guide, V.2.1.2.2, 2, a).
    Un tiers des salaires laisse 40 points, qu'un mi-temps ne réduit pas
    encore ; un cinquième de temps n'en garde que 24."""
    plafond = _plafond(simulateur, 2010)
    carriere = _carriere(
        2010,
        AnneeCarriere(annee=2010, revenu=0.1 * plafond, affiliation="salarie_prive_cadre",
                      quotite=quotite),
        ("salarie_prive_non_cadre", 0.2 * plafond))
    assert sum(_points(simulateur, carriere, AGIRC)) == pytest.approx(points, rel=1e-3)


# -- les dates et le cercle des employeurs de l'Ircantec ---------------------------


@pytest.mark.parametrize("annee, partage", [
    (1978, False), (1979, False), (1980, True), (1985, True), (1993, True), (1994, True)])
def test_deux_employeurs_du_regime_partagent_depuis_1979(simulateur, annee, partage):
    """Décret n° 70-1277, article 7, paragraphe 6, en vigueur le 29 juin 1979
    (LEGIARTI000006368122) : le partage vaut entre « plusieurs collectivités
    relevant du champ d'application du régime ». Rien avant lui. L'année se lit
    à son 1er janvier."""
    plafond = _plafond(simulateur, annee)
    deux = _carriere(annee, ("contractuel_public", 0.6 * plafond),
                     ("contractuel_public_non_cadre", 0.9 * plafond))
    un = _carriere(annee, ("contractuel_public", 1.5 * plafond))
    sous_le_plafond = _carriere(annee, ("contractuel_public", plafond))
    attendus = (sum(_points(simulateur, un, {"ircantec"})) if partage
                else 1.5 * sum(_points(simulateur, sous_le_plafond, {"ircantec"})))
    assert sum(_points(simulateur, deux, {"ircantec"})) == pytest.approx(attendus, rel=1e-3)


@pytest.mark.parametrize("annee, partage", [(1985, False), (1993, False), (1994, True)])
def test_un_employeur_hors_du_regime_compte_depuis_septembre_1993(
        simulateur, annee, partage):
    """Décret n° 93-1042 du 31 août 1993, publié le 7 septembre
    (LEGIARTI000006368126) : « plusieurs employeurs relevant ou non du champ
    d'application du régime », « comme si l'ensemble des employeurs relevaient
    du régime ». La mesure « bénéficie aux agents recrutés à temps partiel par
    une collectivité publique et qui ont par ailleurs une activité salariée pour
    le compte d'employeurs privés » (résumé du Journal officiel)."""
    plafond = _plafond(simulateur, annee)
    deux = _carriere(annee, ("contractuel_public", 0.6 * plafond),
                     ("salarie_prive_non_cadre", 0.9 * plafond))
    seul = _carriere(annee, ("contractuel_public", 0.6 * plafond))
    tout = _carriere(annee, ("contractuel_public", 1.5 * plafond))
    attendus = (0.4 * sum(_points(simulateur, tout, {"ircantec"})) if partage
                else sum(_points(simulateur, seul, {"ircantec"})))
    assert sum(_points(simulateur, deux, {"ircantec"})) == pytest.approx(attendus, rel=1e-3)


# -- les élus locaux ----------------------------------------------------------------


@pytest.mark.parametrize("emploi", ["contractuel_public", "salarie_prive_non_cadre"])
def test_l_ircantec_ne_partage_pas_entre_un_emploi_et_un_mandat(simulateur, emploi):
    """« Pas de proratisation entre activité professionnelle et mandat électif »
    (Ircantec, présentation aux élus du 10 février 2026) : chacun a son plafond
    entier au régime."""
    plafond = _plafond(simulateur, 2025)
    mandat = ("elu_local", 0.9 * plafond)
    deux = _carriere(2025, (emploi, 0.9 * plafond), mandat)
    separes = sum(sum(_points(simulateur, _carriere(2025, seul), {"ircantec"}))
                  for seul in ((emploi, 0.9 * plafond), mandat))
    assert sum(_points(simulateur, deux, {"ircantec"})) == pytest.approx(separes, rel=1e-3)


def test_l_ircantec_partage_entre_deux_mandats(simulateur):
    """Circulaire du 14 mai 2013 (DSS/5B/DGCL/2013/193), question 10, qui
    chiffre 2 090 € et 1 520 € par mois au plafond de 3 086 € : « en cas de
    cumul de mandats, les collectivités et EPCI concernés additionnent les
    indemnités versées afin d'une part d'évaluer si la tranche A de la
    cotisation IRCANTEC est dépassée et d'autre part de se répartir les
    cotisations IRCANTEC au prorata »."""
    deux = _carriere(2013, ("elu_local", 12 * 2_090),
                     ("elu_local_affilie_en_1992", 12 * 1_520))
    un = _carriere(2013, ("elu_local", 12 * 3_610))
    assert sum(_points(simulateur, deux, {"ircantec"})) == pytest.approx(
        sum(_points(simulateur, un, {"ircantec"})), rel=1e-3)


@pytest.mark.parametrize("annee, indemnite, partage", [
    pytest.param(2012, 0.9, False, id="avant 2013"),
    pytest.param(2025, 0.9, True, id="au régime général"),
    pytest.param(2025, 0.4, False, id="sous la moitié du plafond"),
])
def test_le_salarie_elu_partage_le_plafond_du_regime_general(
        simulateur, annee, indemnite, partage):
    """Même question : la règle est « une faculté ouverte en droit au titre des
    activités professionnelles et électives pour lesquelles l'élu est rattaché
    au régime général », depuis 2013 et au-delà d'un demi-plafond ; pas « en cas
    d'affiliation simultanée au régime général et à un autre régime ». La
    tranche 1 du salarié suit."""
    plafond = _plafond(simulateur, annee)
    regimes = ARRCO | {"agirc_arrco"}
    deux = _carriere(annee, ("salarie_prive_non_cadre", 0.9 * plafond),
                     ("elu_local", indemnite * plafond))
    seul = _carriere(annee, ("salarie_prive_non_cadre", 0.9 * plafond))
    tout = _carriere(annee, ("salarie_prive_non_cadre", (0.9 + indemnite) * plafond))
    attendus = (0.9 / (0.9 + indemnite) * sum(_points(simulateur, tout, regimes))
                if partage else sum(_points(simulateur, seul, regimes)))
    assert sum(_points(simulateur, deux, regimes)) == pytest.approx(attendus, rel=1e-3)


# -- qui ne partage pas -------------------------------------------------------------


@pytest.mark.parametrize("autre", [
    "artisan", "medecin_liberal", "exploitant_agricole", "artiste_auteur",
    "parlementaire", "fonctionnaire_etat", "salarie_nouvelle_caledonie"])
def test_seuls_les_employeurs_du_regime_general_partagent(simulateur, autre):
    """L'indépendant n'a pas d'employeur ; celui du parlementaire, du
    fonctionnaire ou du salarié calédonien ne relève pas du régime général : « il
    n'est pas possible de proratiser le montant du plafond [...] en cas
    d'affiliation simultanée au régime général et à un autre régime » (même
    circulaire)."""
    plafond = _plafond(simulateur, 2025)
    salaire = ("salarie_prive_cadre", 0.9 * plafond)
    avec = _points(simulateur, _carriere(2025, salaire, (autre, 0.8 * plafond)),
                   {"agirc_arrco"})
    seul = _points(simulateur, _carriere(2025, salaire), {"agirc_arrco"})
    assert avec[:len(seul)] == seul


def test_l_employeur_du_fonctionnaire_titulaire_ne_compte_pas_a_l_ircantec(simulateur):
    """« Il est tenu compte des rémunérations versées à un même salarié par tous
    ses employeurs, que ceux-ci relèvent de l'Ircantec, de l'Arrco et de l'Agirc,
    ou d'un autre régime de retraite complémentaire obligatoire » (résumé du
    décret n° 93-1042 au Journal officiel) : le fonctionnaire titulaire n'en a
    pas."""
    plafond = _plafond(simulateur, 2010)
    contrat = ("contractuel_public", 0.8 * plafond)
    # Vingt ans de services : il aura sa pension, et rien ne le rétablit au
    # régime général et à l'Ircantec.
    services = [AnneeCarriere(annee=annee, revenu=0.8 * _plafond(simulateur, annee),
                              affiliation="fonctionnaire_etat")
                for annee in range(1995, 2015)]
    avec = _carriere(2010, contrat, *services)
    assert _points(simulateur, avec, {"ircantec"}) == _points(
        simulateur, _carriere(2010, contrat), {"ircantec"})


def test_le_salarie_agricole_partage_avec_le_salarie_du_regime_general(simulateur):
    """« Au prorata du salaire versé par chaque employeur relevant du régime
    général ou des assurances sociales agricoles » (guide, V.1.2.3.1, a)."""
    plafond = _plafond(simulateur, 2025)
    deux = _carriere(2025, ("salarie_agricole", 0.8 * plafond),
                     ("salarie_prive_cadre", 0.7 * plafond))
    un = _carriere(2025, ("salarie_prive_cadre", 1.5 * plafond))
    assert sum(_points(simulateur, deux, {"agirc_arrco"})) == pytest.approx(
        sum(_points(simulateur, un, {"agirc_arrco"})), rel=1e-3)


# -- les mois où les deux emplois se recouvrent -------------------------------------


def test_le_plafond_ne_se_partage_que_les_mois_communs(simulateur):
    """Le plafond se compte par mois (R. 242-2) : l'emploi de toute l'année, payé
    1,2 plafond l'an, garde seul celui du premier semestre et n'a que 1,2 / 2 de
    celui du second, où s'ajoute un contrat payé 0,8 plafond l'an. Il lui revient
    0,8 plafond, et 0,2 à l'autre."""
    plafond = _plafond(simulateur, 2010)
    carriere = _carriere(
        2010, ("salarie_prive_cadre", 1.2 * plafond),
        AnneeCarriere(annee=2010, revenu=0.4 * plafond, affiliation="contractuel_public",
                      fraction_annee=0.5, cumulee=True),
        dates_entree={"contractuel_public": DateMois(2010, 7)})
    reference = {
        regime: sum(_points(simulateur, _carriere(2010, (statut, plafond)), {regime}))
        for regime, statut in (("arrco", "salarie_prive_cadre"),
                               ("ircantec", "contractuel_public"))}
    assert sum(_points(simulateur, carriere, {"arrco"})) == pytest.approx(
        0.8 * reference["arrco"], rel=1e-3)
    tranche_a, tranche_b = _points(simulateur, carriere, {"ircantec"})
    assert tranche_a == pytest.approx(0.2 * reference["ircantec"], rel=1e-3)
    # 0,2 plafond en tranche B, aux taux théoriques de 14 % et de 4,5 %.
    assert tranche_b == pytest.approx(tranche_a * 14 / 4.5, rel=1e-3)


def test_deux_emplois_qui_se_suivent_ont_chacun_le_plafond_de_leurs_mois(simulateur):
    """Six mois chez l'un, six mois chez l'autre : rien à partager. Chacun a un
    demi-plafond, que son salaire dépasse ou non."""
    plafond = _plafond(simulateur, 2010)
    carriere = simulateur.carriere_parcours(
        annee_naissance=1970, sexe="H", age_liquidation=67.0,
        metiers=[Metier(affiliation="salarie_prive_cadre", age_debut=22.0,
                        niveau_salaire=1.0),
                 Metier(affiliation="contractuel_public", age_debut=40.5,
                        niveau_salaire=3.0)])
    lignes = [ligne for ligne in carriere.lignes if ligne.annee == 2010]
    assert [ligne.fraction_annee for ligne in lignes] == [0.5, 0.5]
    assert lignes[1].revenu > plafond / 2
    ensemble = _carriere(2010, *lignes, dates_entree=carriere.dates_entree)
    for ligne in lignes:
        seule = _carriere(2010, ligne, dates_entree=carriere.dates_entree)
        for regimes in (AGIRC, ARRCO, {"ircantec"}):
            attendus = _points(simulateur, seule, regimes)
            if attendus:
                assert _points(simulateur, ensemble, regimes) == pytest.approx(attendus)


def test_l_annee_du_depart_ne_partage_que_ses_mois(simulateur):
    """Partie au 1er octobre 2025, l'assurée a deux employeurs depuis juillet :
    des neuf mois retenus, le premier garde seul les six premiers, et la moitié
    du plafond des trois autres. Il a 0,625 plafond de l'année, non les 0,5625
    qu'une année entière lui laisserait."""
    plafond = _plafond(simulateur, 2025)
    carriere = Carriere(
        annee_naissance=1961, mois_naissance=9, jour_naissance=15, sexe="F",
        age_liquidation=64.0,
        lignes=[AnneeCarriere(annee=2025, revenu=2.0 * plafond,
                              affiliation="salarie_prive_cadre"),
                AnneeCarriere(annee=2025, revenu=1.0 * plafond,
                              affiliation="contractuel_public", fraction_annee=0.5,
                              cumulee=True)],
        dates_entree={"contractuel_public": DateMois(2025, 7)})
    seul = _carriere(2025, ("salarie_prive_cadre", plafond))
    un_plafond = _points(simulateur, seul, {"agirc_arrco"})[0]
    tranche_1, tranche_2 = _points(simulateur, carriere, {"agirc_arrco"})
    assert tranche_1 == pytest.approx(0.625 * un_plafond, rel=1e-3)
    # Des 1,5 plafond de ces neuf mois, le reste est en tranche 2, à 17 %.
    assert tranche_2 == pytest.approx((1.5 - 0.625) * un_plafond * 17 / 6.2, rel=1e-3)


# -- la loi : à deux ce qu'un seul emploi aurait donné ------------------------------


#: Deux statuts aux mêmes régimes et aux mêmes taux, les années où on les prend, sauf un : en
#: 2010, l'entreprise récente cotise à l'Arrco aux 6 % de l'accord, l'autre aux 6,45 % de la
#: moyenne.
NON_CADRES = ("salarie_prive_non_cadre", "salarie_prive_non_cadre_generalise_en_1973")
CADRES = ("salarie_prive_cadre", "salarie_prive_cadre_entreprise_recente")


@pytest.mark.parametrize("annee, statuts", [
    (1950, CADRES), (1965, CADRES), (1985, NON_CADRES), (1994, NON_CADRES),
    (2005, NON_CADRES), (2010, CADRES), (2018, NON_CADRES), (2019, NON_CADRES),
    (2025, NON_CADRES), (2030, NON_CADRES)])
@pytest.mark.parametrize("premier, second", [(0.3, 0.4), (0.9, 0.6), (1.4, 0.2), (3.0, 7.0)])
def test_deux_emplois_valent_un_seul_au_meme_salaire(
        simulateur, annee, statuts, premier, second):
    """Deux employeurs qui se partagent le plafond prélèvent à deux ce qu'un
    seul aurait prélevé sur la somme des salaires, et le salarié a les mêmes
    points, garantie minimale du cadre comprise : « comme si l'ensemble des
    employeurs relevaient du régime »."""
    plafond = _plafond(simulateur, annee)
    deux = _carriere(annee, *zip(statuts, (premier * plafond, second * plafond)))
    un = _carriere(annee, (statuts[0], (premier + second) * plafond))
    cotisations = [simulateur.constructeur.cotisation_annuelle(carriere, annee)
                   for carriere in (deux, un)]
    # La part du plafond de l'entreprise récente, en 2010, à son taux.
    moins = second / (premier + second) * (1 - 6 / 6.45) if annee == 2010 else 0.0
    a_l_arrco = dict(cotisations[1].par_regime).get("arrco", 0.0)
    assert cotisations[0].cotisation == pytest.approx(
        cotisations[1].cotisation - moins * a_l_arrco, rel=1e-9)
    for regimes, part in ((ARRCO, 1 - moins),
                          (AGIRC | {"agirc_entreprises_nouvelles", "agirc_arrco"}, 1.0)):
        assert sum(_points(simulateur, deux, regimes)) == pytest.approx(
            part * sum(_points(simulateur, un, regimes)), rel=1e-3)


# -- le compte notionnel porte ce qui a été versé -----------------------------------


def test_le_compte_porte_un_seul_plafond_du_regime_general(simulateur):
    """Salarié du privé et contractuel : le régime général n'a prélevé sa
    cotisation plafonnée que sur un plafond, et la déplafonnée sur le tout —
    comme sur un emploi unique payé la somme."""
    plafond = _plafond(simulateur, 2010)
    deux = _carriere(2010, ("salarie_prive_cadre", 0.9 * plafond),
                     ("contractuel_public", 0.6 * plafond))
    un = _carriere(2010, ("salarie_prive_cadre", 1.5 * plafond))
    versees = [dict(simulateur.constructeur.cotisation_annuelle(carriere, 2010).par_regime)
               for carriere in (deux, un)]
    assert versees[0]["regime_general"] == pytest.approx(versees[1]["regime_general"])


@pytest.mark.parametrize("annee, plafonds", [(1946, 1.5), (1947, 1.0)])
def test_le_regime_general_partage_depuis_le_decret_du_8_juin_1946(
        simulateur, annee, plafonds):
    """L'article 147, paragraphe 4, entre en vigueur le 9 juin 1946. L'année se
    lit à son 1er janvier : à 0,9 et 0,6 plafond, l'assuré cotise encore sur ses
    deux salaires entiers en 1946, et sur un seul plafond en 1947."""
    plafond = _plafond(simulateur, annee)
    deux = _carriere(annee, ("salarie_prive_cadre", 0.9 * plafond),
                     ("salarie_prive_non_cadre", 0.6 * plafond))
    un = _carriere(annee, ("salarie_prive_non_cadre", plafond))
    versees = [dict(simulateur.constructeur.cotisation_annuelle(carriere, annee).par_regime)
               for carriere in (deux, un)]
    assert versees[0]["regime_general"] == pytest.approx(
        plafonds * versees[1]["regime_general"])


def test_les_contributions_d_equilibre_suivent_les_memes_tranches(simulateur):
    """Circulaire 2019-1-DRJ, fiche 4, I.3 : la CEG, au taux de 2,15 % sur la
    tranche 1 et de 2,70 % sur la tranche 2, et la CET, de 0,35 % « dès le
    premier euro pour tous les salariés dont les revenus excèdent le plafond de
    la sécurité sociale (ou le cas échéant, le plafond de la sécurité sociale
    proratisé) ». À 0,6 et 0,9 plafond, chacun des deux dépasse sa part : un
    plafond en tranche 1, un demi en tranche 2, et la CET sur le tout. Séparés,
    ni tranche 2 ni CET."""
    plafond = _plafond(simulateur, 2023)
    deux = _carriere(2023, ("salarie_prive_non_cadre", 0.6 * plafond),
                     ("salarie_prive_cadre", 0.9 * plafond))
    assert contributions_d_une_carriere(simulateur, deux)[2023] == pytest.approx(
        plafond * (0.0215 + 0.5 * 0.0270 + 1.5 * 0.0035))


def test_le_compte_porte_la_garantie_reduite(simulateur):
    """La cotisation de la garantie minimale de points se réduit comme elle."""
    plafond = _plafond(simulateur, 2010)
    deux = _carriere(2010, ("salarie_prive_cadre", 0.3 * plafond),
                     ("salarie_prive_non_cadre", 0.6 * plafond))
    seul = _carriere(2010, ("salarie_prive_cadre", 0.3 * plafond))
    versees = [dict(simulateur.constructeur.cotisation_annuelle(carriere, 2010).par_regime)
               for carriere in (deux, seul)]
    assert versees[0]["agirc"] == pytest.approx(versees[1]["agirc"] / 3)


def test_le_compte_ne_reduit_pas_deux_fois_la_garantie_du_temps_partiel(simulateur):
    """Comme les points : un tiers des salaires, qu'un mi-temps ne réduit pas
    encore."""
    plafond = _plafond(simulateur, 2010)
    versees = [
        dict(simulateur.constructeur.cotisation_annuelle(carriere, 2010).par_regime)["agirc"]
        for carriere in (
            _carriere(2010, AnneeCarriere(annee=2010, revenu=0.1 * plafond, quotite=0.5,
                                          affiliation="salarie_prive_cadre"),
                      ("salarie_prive_non_cadre", 0.2 * plafond)),
            _carriere(2010, ("salarie_prive_cadre", 0.1 * plafond)))]
    assert versees[0] == pytest.approx(versees[1] / 3)
