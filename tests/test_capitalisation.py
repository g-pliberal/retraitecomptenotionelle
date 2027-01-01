"""Tests du pilier de capitalisation obligatoire.

Ce compartiment est le seul du modèle où de l'argent est réellement placé :
une erreur de convention y produit un capital plausible et faux, que rien ne
signale. Les tests ci-dessous vérifient donc, d'abord, des IDENTITÉS — des
égalités que l'arithmétique impose, indépendamment des données —, et seulement
ensuite des ordres de grandeur.
"""

from __future__ import annotations

import functools
import math
import shutil

import pytest
import yaml

from retraite_notionnelle import pont
from retraite_notionnelle.config import (
    Parametres,
    RACINE_DONNEES,
    TableConversion,
)
from retraite_notionnelle.donnees.chargement import Fiabilite
from retraite_notionnelle.donnees.frais import FraisEpargneRetraite
from retraite_notionnelle.donnees.taux import CourbeTauxSansRisque
from retraite_notionnelle.web.site import ErreurSite, module

from facade import Simulateur
from outils_pont import sous_le_reglage


@pytest.fixture(scope="module")
def courbe() -> CourbeTauxSansRisque:
    return CourbeTauxSansRisque(RACINE_DONNEES)


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur(Parametres())


#: Les frais figés à leur niveau de départ : les tests d'identité vérifient la
#: convention de date et l'ordre des prélèvements, pas la trajectoire des frais.
FRAIS_FIGES = dict(
    frais_versement_paliers=(), frais_gestion_paliers=(),
    frais_arrerages_paliers=(), frais_encours_rente_paliers=(),
)


def _frais(parametres: Parametres, poste: str, annee: int) -> float:
    """Le taux d'un poste de frais du pilier l'année ``annee``, par le site."""
    return module("config").frais_capitalisation(
        pont.parametres_en_donnees(parametres), poste, annee)


def _capitalise(parametres: Parametres) -> float:
    """Le taux que le pilier reçoit, obligatoire et volontaire, par le site."""
    return module("config").taux_capitalisation_applique(pont.parametres_en_donnees(parametres))


# -- la courbe et ses forwards ------------------------------------------------


def test_la_courbe_lue_est_la_plus_recente_publiee(courbe):
    """Une courbe est un instantané : deux dates ne se mélangent pas."""
    assert courbe.date.startswith("20")
    assert courbe.annee == int(courbe.date[:4])
    assert courbe.maturites[0] == 1
    assert courbe.maturite_maximale >= pont.constante_du_droit("capitalisation", "MATURITE_MAXIMALE")
    assert courbe.fiabilite_publiee == Fiabilite.CERTIFIEE


def test_le_taux_annuel_est_le_taux_continu_compose(courbe):
    """La BCE publie en composition continue ; le modèle accumule en annuel."""
    for maturite in (1, 5, 10, 30):
        attendu = math.exp(courbe.zero_continu(maturite)) - 1.0
        assert courbe.placement(courbe.annee, maturite).taux == pytest.approx(attendu)


def test_les_forwards_se_chainent_exactement(courbe):
    """Dix ans puis dix ans doivent valoir vingt ans, au centime près.

    C'est l'identité qui définit un taux forward : si elle était fausse, le
    modèle offrirait — ou retirerait — un rendement d'arbitrage à qui replace
    son capital à l'échéance, ce qui est précisément ce que fait l'échelle.
    """
    for depart, duree in ((10, 10), (5, 15), (1, 4), (12, 18)):
        direct = courbe.placement(courbe.annee, depart + duree).taux
        premier = courbe.placement(courbe.annee, depart).taux
        second = courbe.placement(courbe.annee + depart, duree).taux
        assert (1 + premier) ** depart * (1 + second) ** duree == pytest.approx(
            (1 + direct) ** (depart + duree), rel=1e-12
        )


def test_au_dela_de_la_courbe_le_taux_est_prolonge_a_plat_et_declare_estime(courbe):
    maximum = courbe.maturite_maximale
    assert courbe.zero_continu(maximum + 40) == pytest.approx(courbe.zero_continu(maximum))
    assert courbe.placement(courbe.annee, maximum).fiabilite == Fiabilite.CERTIFIEE
    assert courbe.placement(courbe.annee + 1, maximum).fiabilite == Fiabilite.ESTIMEE


def test_une_duree_nulle_est_refusee(courbe):
    with pytest.raises(ValueError):
        courbe.forward_continu(0, 0)


# -- l'allocation des maturités -----------------------------------------------

# L'adossement, et ce que l'allocation vaut sous une prime de terme,
# s'éprouvent sur le portage : ``tests/js/capitalisation.test.js`` (action 161,
# quatrième vague).


def _repartitions(regle, horizons: int) -> dict[int, list[list[float]]]:
    """Une allocation, décrite en données pour le pont : par horizon, ses
    maturités et leurs poids."""
    return {horizon: [[maturite, poids] for maturite, poids in regle(horizon)]
            for horizon in range(1, horizons + 1)}


def test_sous_les_anticipations_pures_l_echelle_est_sans_effet():
    """Le capital ne dépend PAS de la façon dont les maturités coupent l'horizon.

    C'est une identité, pas une approximation, et c'est elle qui a fait tomber
    l'échelle glissante 2/10/30 : enchaîner des placements courts ou bloquer un
    long accumule exactement ``exp(z(T)·T − z(t)·t)``, parce que c'est ce que
    l'arbitrage impose au forward. Tant que ``prime_terme_trente_ans`` est nul,
    toute règle qui pave l'horizon sans le dépasser donne le MÊME capital.

    Le portage le vérifie (``capitalisation.construire``, par le pont) sur
    quatre règles que tout sépare — l'adossement du moteur, l'ancienne
    échelle, un roulement à un an, une moitié roulée et une moitié adossée —,
    sur les 31 années de versement d'une assurée née en 1996, partie à 64 ans
    en 2060."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le pont ne se vérifie pas ici")

    def echelle_glissante(horizon: int) -> tuple[tuple[int, float], ...]:
        """L'allocation par glide path, telle qu'elle servait jusqu'en 2026."""
        borner = lambda v: min(1.0, max(0.0, v))  # noqa: E731
        longue = 0.75 * borner((horizon - 10) / 20)
        courte = 0.75 * borner((10 - horizon) / 8)
        cumul: dict[int, float] = {}
        for maturite, part in zip((2, 10, 30), (courte, 1.0 - courte - longue, longue)):
            if part > 0:
                effective = min(maturite, horizon)
                cumul[effective] = cumul.get(effective, 0.0) + part
        return tuple(sorted(cumul.items()))

    maturite_maximale = pont.constante_du_droit("capitalisation", "MATURITE_MAXIMALE")

    def moitie_moitie(horizon: int) -> tuple[tuple[int, float], ...]:
        if horizon == 1:
            return ((1, 1.0),)
        return ((1, 0.5), (min(horizon, maturite_maximale), 0.5))

    assiettes = {annee: 30_000.0 for annee in range(2030, 2066)}
    regles = {"adosse": None,
              "echelle": _repartitions(echelle_glissante, 30),
              "roule": _repartitions(lambda horizon: ((1, 1.0),), 30),
              "moitie": _repartitions(moitie_moitie, 30)}
    lus, refus = pont.droit({nom: ("capitalisation.construire", pont.SIMULATEUR, assiettes,
                                   1996, 64.0, 2060, repartitions)
                             for nom, repartitions in regles.items()}, Parametres())
    assert refus == {}
    assert lus["adosse"]["annees_cotisees"] == 31
    assert lus["adosse"]["capital"] > 0
    for nom in ("echelle", "roule", "moitie"):
        assert lus[nom]["capital"] == pytest.approx(lus["adosse"]["capital"], abs=0.01), (
            "sans prime de terme, l'allocation est un paramètre libre sans effet")


def test_la_prime_de_terme_ne_retouche_pas_la_courbe_du_jour():
    """Un placement comptant rend le taux coté, prime ou pas.

    C'est ce qui rend le paramètre honnête : il ne corrige que ce qui n'est pas
    encore acheté. Ce qu'on achète aujourd'hui est un fait.
    """
    nue = CourbeTauxSansRisque(RACINE_DONNEES)
    primee = CourbeTauxSansRisque(RACINE_DONNEES, 0.005)
    for maturite in nue.maturites:
        assert primee.placement(primee.annee, maturite).taux == pytest.approx(
            nue.placement(nue.annee, maturite).taux, abs=1e-15
        )
        assert primee.zero_neutre(maturite) < nue.zero_continu(maturite)
    assert nue.prime(30) == 0.0
    assert primee.prime(30) == pytest.approx(0.005)
    assert primee.prime(15) == pytest.approx(0.0025), "proportionnelle à la maturité"
    assert primee.prime(60) == pytest.approx(0.005), "plafonnée au bout de courbe"


# -- l'accumulation ------------------------------------------------------------

# Les identités sur une courbe plate — la forme close du capital, les frais,
# leur trajectoire, la transmission — s'éprouvent sur le portage :
# ``tests/js/capitalisation.test.js``.


def test_les_frais_coutent_plus_que_ce_qu_ils_prelevent(simulateur):
    """Le coût complet des frais dépasse les frais prélevés.

    La différence est le rendement que les sommes prélevées n'ont pas produit.
    L'afficher évite la lecture naïve « 0,76 % par an, donc 0,76 % en moins ».
    """
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1995, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=23, age_liquidation=64,
    ))
    pilier = comparaison.notionnel_liberal.capitalisation
    assert pilier.frais_preleves > 0
    assert pilier.cout_des_frais > pilier.frais_preleves
    assert pilier.capital_hors_frais > pilier.capital


def test_le_taux_de_rendement_interne_reconstitue_le_capital(simulateur):
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1995, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=23, age_liquidation=64,
    ))
    pilier = comparaison.notionnel_liberal.capitalisation
    taux = pilier.taux_rendement_annuel
    reconstitue = sum(
        annee.versement_brut * (1 + taux) ** (pilier.annee_liquidation - annee.annee)
        for annee in pilier.annees
    )
    assert reconstitue == pytest.approx(pilier.capital, rel=1e-6)
    # Frais compris, le pilier rend moins que le taux sans risque à dix ans.
    assert 0.0 < taux < 0.04


# -- la rente et sa table -----------------------------------------------------


def test_la_rente_est_le_capital_divise_puis_ampute_des_frais_d_arrerages(simulateur):
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1992, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
    ))
    pilier = comparaison.notionnel_liberal.capitalisation
    attendu = (pilier.capital / pilier.conversion.diviseur) * (
        pilier.facteur_encours_rente * (1 - pilier.frais_arrerages)
    )
    assert pilier.rente_annuelle == pytest.approx(attendu)
    assert pilier.rente_mensuelle == pytest.approx(pilier.rente_annuelle / 12)
    # Les deux tarifs sont ceux de l'année de la liquidation, pas ceux du départ.
    assert pilier.frais_arrerages == _frais(
        simulateur.parametres, "arrerages", pilier.annee_liquidation)
    assert pilier.frais_encours_rente == _frais(
        simulateur.parametres, "encours_rente", pilier.annee_liquidation)
    assert 0.8 < pilier.facteur_encours_rente < 1.0


# -- la trajectoire des frais -------------------------------------------------


def test_un_palier_vaut_de_son_annee_au_suivant():
    parametres = Parametres(
        frais_gestion_capitalisation=0.0076,
        frais_gestion_paliers=((2046, 0.0039), (2036, 0.0054)),
    )
    assert _frais(parametres, "gestion", 2026) == 0.0076
    assert _frais(parametres, "gestion", 2035) == 0.0076
    assert _frais(parametres, "gestion", 2036) == 0.0054
    assert _frais(parametres, "gestion", 2045) == 0.0054
    assert _frais(parametres, "gestion", 2100) == 0.0039
    assert _frais(Parametres(**FRAIS_FIGES), "gestion", 2100) == 0.0076


def test_les_frais_par_defaut_baissent_et_ne_remontent_jamais():
    parametres = Parametres()
    for poste in ("versement", "gestion", "arrerages", "encours_rente"):
        taux = [_frais(parametres, poste, annee) for annee in range(2026, 2080)]
        assert taux == sorted(taux, reverse=True), poste
        assert taux[-1] < taux[0], poste
    assert _frais(parametres, "versement", 2079) == 0.0
    assert _frais(parametres, "arrerages", 2079) == 0.0
    assert _frais(parametres, "gestion", 2079) == pytest.approx(0.0020)


def test_au_taux_technique_nul_les_deux_diviseurs_sont_le_meme(simulateur):
    """La rente du PER et la pension notionnelle partagent alors leur table.

    C'est ce qui rend les deux lignes comparables : à capital égal, elles
    servent le même montant, et tout écart vient d'ailleurs — des frais, du
    rendement, de la date des versements.
    """
    assert simulateur.parametres.taux_technique_rente_capitalisation == 0.0
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1992, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
    ))
    resultat = comparaison.notionnel_liberal
    assert resultat.capitalisation.conversion.diviseur == pytest.approx(
        resultat.conversion.diviseur
    )


def test_un_taux_technique_positif_augmente_la_rente_initiale():
    """Il verse davantage au début et moins ensuite, à coût inchangé."""
    base = Simulateur(Parametres())
    anticipe = Simulateur(Parametres(taux_technique_rente_capitalisation=0.0125))
    carriere = dict(annee_naissance=1992, sexe="H",
                    affiliation="salarie_prive_non_cadre",
                    age_debut=22, age_liquidation=64)
    sans = base.simuler(base.carriere_simple(**carriere)).notionnel_liberal
    avec = anticipe.simuler(anticipe.carriere_simple(**carriere)).notionnel_liberal
    assert avec.capitalisation.capital == pytest.approx(sans.capitalisation.capital)
    assert avec.capitalisation.rente_annuelle > sans.capitalisation.rente_annuelle
    # La pension de répartition, elle, n'a pas bougé d'un centime.
    assert avec.pension_annuelle == pytest.approx(sans.pension_annuelle)


# -- l'héritage ---------------------------------------------------------------


def test_le_capital_transmissible_est_l_encours_de_chaque_annee(simulateur):
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1995, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=23, age_liquidation=64,
    ))
    pilier = comparaison.notionnel_liberal.capitalisation
    assert all(a.capital_transmissible == a.encours for a in pilier.annees)
    encours = [a.encours for a in pilier.annees]
    assert encours == sorted(encours), "l'encours d'un placement sans risque ne recule pas"
    assert pilier.annees[-1].encours == pytest.approx(pilier.capital)


def test_l_esperance_de_capital_transmis_est_encadree(simulateur):
    """Elle vaut au plus le capital, et au moins zéro — et elle croît avec l'âge.

    Deux carrières identiques, l'une liquidée à 62 ans, l'autre à 67 : la
    seconde accumule plus longtemps et meurt plus souvent avant d'avoir
    liquidé. Les deux effets vont dans le même sens, et l'espérance transmise
    doit donc croître.
    """
    def pilier(age_liquidation: float):
        return simulateur.simuler(simulateur.carriere_simple(
            annee_naissance=1995, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=23, age_liquidation=age_liquidation,
        )).notionnel_liberal.capitalisation

    tot = pilier(62.0)
    tard = pilier(67.0)
    for p in (tot, tard):
        assert 0 < p.esperance_capital_transmis < p.capital
        assert 0 < p.probabilite_deces_avant_liquidation < 0.5
    assert tard.esperance_capital_transmis > tot.esperance_capital_transmis
    assert (tard.probabilite_deces_avant_liquidation
            > tot.probabilite_deces_avant_liquidation)


# -- le branchement dans la proposition ---------------------------------------


def test_le_pilier_ne_touche_a_aucun_autre_scenario(simulateur):
    """Seule la proposition le porte ; les cinq autres scénarios l'ignorent."""
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1990, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
    ))
    for nom in ("notionnel_retroactif", "notionnel_prospectif",
                "notionnel_retroactif_employeur", "notionnel_prospectif_employeur"):
        resultat = getattr(comparaison, nom)
        assert resultat.capitalisation is None
        assert resultat.rente_capitalisation_obligatoire == 0.0
        assert resultat.pension_totale == resultat.pension_annuelle
    assert comparaison.notionnel_liberal.capitalisation is not None


def test_la_pension_de_repartition_ne_bouge_pas_avec_le_pilier():
    """Le retirer ne doit rien changer à ce que la répartition sert.

    C'est la garantie que le pilier s'AJOUTE : s'il déplaçait la pension
    notionnelle d'un centime, c'est qu'il aurait pris quelque chose au compte.
    La pension de répartition est la pension contributive : la garantie
    vieillesse, dégressive depuis le 9 novembre 2026 (décision 100 du
    programme), atteint une fois et demie le plancher, et sans les deux rentes
    cette carrière y entre.
    """
    avec = Simulateur(Parametres())
    sans = Simulateur(Parametres(capitalisation_obligatoire=False,
                                 capitalisation_volontaire=False))
    carriere = dict(annee_naissance=1990, sexe="F",
                    affiliation="salarie_prive_non_cadre",
                    age_debut=22, age_liquidation=64)
    resultat_avec = avec.simuler(avec.carriere_simple(**carriere)).notionnel_liberal
    resultat_sans = sans.simuler(sans.carriere_simple(**carriere)).notionnel_liberal

    assert resultat_sans.garantie_vieillesse.pension_contributive == pytest.approx(
        resultat_avec.garantie_vieillesse.pension_contributive)
    assert resultat_avec.garantie_vieillesse.complement == 0.0
    assert resultat_avec.pension_annuelle == pytest.approx(
        resultat_avec.garantie_vieillesse.pension_contributive)
    assert resultat_sans.capitalisation.capital == 0.0
    assert resultat_sans.pension_totale == pytest.approx(resultat_sans.pension_annuelle)
    assert resultat_avec.pension_totale > resultat_avec.pension_annuelle


@pytest.mark.parametrize("affiliation, ouverture", [
    ("fonctionnaire_etat", 2026), ("salarie_prive_non_cadre", 2030)])
def test_l_epargne_commence_quand_la_cotisation_passe_a_18_pour_cent(
        simulateur, affiliation, ouverture):
    """« Quand il passe à 18 %, en 2030 » (décision 156), pour un salarié du privé,
    que l'Agirc-Arrco garde jusque-là ; dès la bascule pour un fonctionnaire, qui
    n'a pas de complémentaire à part. Les années d'avant ne versent rien."""
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1970, sexe="H", affiliation=affiliation,
        age_debut=20, age_liquidation=64,
    ))
    liberal = comparaison.notionnel_liberal
    pilier = liberal.capitalisation
    assert pilier.annee_ouverture == ouverture
    assert min(a.annee for a in pilier.annees if a.versement_brut > 0) == ouverture
    a_18 = [c.annee for c in liberal.compte.cotisations
            if c.annee >= 2026 and c.taux_effectif == pytest.approx(0.18)]
    assert a_18 == [a.annee for a in pilier.annees if a.versement_brut > 0]


def test_le_pilier_s_ouvre_a_la_bascule_choisie():
    """Une bascule en 2040 ouvre le pilier en 2040, sur l'assiette du régime
    fusionné ; une bascule en 2026, en 2030, à l'entrée de l'Agirc-Arrco.

    Le pilier avait sa propre date, figée à 2026 : une bascule en 2040 lui
    laissait quatorze années prélevées sur l'assiette d'AVANT la bascule, la
    somme des assiettes des régimes, soit deux fois le salaire d'un cadre au
    salaire moyen — régime général et Agirc-Arrco sur la même première
    tranche. Sa rente dépassait alors de moitié celle d'une bascule en 2026,
    pour quatorze années de cotisation en moins.
    """
    carriere = dict(annee_naissance=1990, sexe="H", affiliation="salarie_prive_cadre",
                    age_debut=22, age_liquidation=64, niveau_salaire=1.0)
    rentes = {}
    for bascule in (2026, 2040):
        simulateur = Simulateur(Parametres(annee_bascule=bascule))
        resultat = simulateur.simuler(simulateur.carriere_simple(**carriere)).notionnel_liberal
        pilier = resultat.capitalisation
        assert pilier.annee_ouverture == max(bascule, 2030)
        assert min(a.annee for a in pilier.annees) == max(bascule, 2030)
        revenus = {c.annee: c.revenu for c in resultat.compte.cotisations}
        for annee in pilier.annees:
            # L'assiette du régime fusionné : le revenu, sous le plafond global.
            assert annee.assiette <= revenus.get(annee.annee, 0.0) * (1 + 1e-12)
        rentes[bascule] = pilier.rente_annuelle
    # Seize années versées, de 2040 à 2055, contre vingt-six depuis 2030, dont
    # les dix premières ont porté intérêt le plus longtemps.
    assert 0.0 < rentes[2040] < 16 / 26 * rentes[2026]


def test_qui_a_liquide_avant_la_bascule_n_a_pas_de_pilier(simulateur):
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1940, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=60,
    ))
    pilier = comparaison.notionnel_liberal.capitalisation
    assert pilier.annees == ()
    assert pilier.capital == 0.0
    assert pilier.rente_annuelle == 0.0
    assert comparaison.notionnel_liberal.pension_totale == pytest.approx(
        comparaison.notionnel_liberal.pension_annuelle
    )


def test_la_cotisation_capitalisee_s_ajoute_a_la_meme_assiette(simulateur):
    """Cinq points EN PLUS, sur la même base, la même année.

    Le versement de chaque année doit valoir exactement 5 % de l'assiette sur
    laquelle la cotisation notionnelle a été prélevée. C'est ce qui interdit
    au pilier de se construire une assiette à lui — plafonnée autrement, ou
    servie les années d'interruption.
    """
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1990, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
    ))
    resultat = comparaison.notionnel_liberal
    assiettes = {c.annee: c.assiette_retenue for c in resultat.compte.cotisations}
    for annee in resultat.capitalisation.annees:
        attendue = assiettes.get(annee.annee, 0.0)
        assert annee.assiette == pytest.approx(attendue)
        assert annee.versement_brut == pytest.approx(
            attendue * _capitalise(simulateur.parametres)
        )


def test_le_pilier_porte_la_fiabilite_de_ses_frais(simulateur):
    """Un barème saisi plafonne le résultat à ``haute``, comme toute série."""
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1990, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
    ))
    assert comparaison.notionnel_liberal.capitalisation.fiabilite <= Fiabilite.HAUTE


# -- le barème de frais -------------------------------------------------------


def test_les_frais_du_calcul_sont_ceux_du_fichier_de_reference():
    """Le calcul et la page Données ne peuvent pas dire deux choses.

    Les valeurs sont dans :class:`Parametres`, comme tout ce qui se fait
    varier ; leur source est dans ``frais_epargne_retraite.yaml``. Ce test est
    le seul lien entre les deux, et il doit rester.
    """
    frais = FraisEpargneRetraite(RACINE_DONNEES)
    parametres = Parametres()
    assert frais.valeur_retenue("versement") == parametres.frais_versement_capitalisation
    assert frais.valeur_retenue("gestion") == parametres.frais_gestion_capitalisation
    assert frais.valeur_retenue("arrerages") == parametres.frais_arrerages_capitalisation
    assert frais.valeur_retenue("encours_rente") == (
        parametres.frais_encours_rente_capitalisation)
    # La valeur publiée des arrérages est celle des seuls facturants ; la
    # retenue est la moyenne sur tous les déclarants, et le fichier dit les deux.
    assert frais.valeur("arrerages") == 0.0220
    assert frais.valeur("versement") == frais.valeur_retenue("versement")
    assert frais.fiabilite == Fiabilite.HAUTE
    assert frais.annee_reference >= 2025
    # Les paliers du calcul sont ceux que le fichier documente.
    for poste in ("versement", "gestion", "arrerages", "encours_rente"):
        assert frais.paliers(poste) == getattr(parametres, f"frais_{poste}_paliers"), poste


def test_le_manifeste_porte_les_deux_sources_du_pilier():
    """La courbe et les frais ont chacun leur entrée, et disent leurs réserves."""
    manifeste = yaml.safe_load(
        (RACINE_DONNEES / "sources.yaml").read_text(encoding="utf-8"))
    par_id = {
        jeu["id"]: jeu
        for institution in manifeste["institutions"].values()
        for jeu in institution.get("jeux", [])
    }

    courbe = par_id["bce_courbe_taux_aaa"]
    assert courbe["statut_integration"] == "certifie"
    assert courbe["acces"] == "api"
    assert "AAA" in courbe["note"] and "risque de crédit" in courbe["note"]

    frais = par_id["opef_rapport_annuel"]
    assert frais["statut_integration"] == "saisi"
    assert "haute" in frais["note"]


# -- vraisemblance ------------------------------------------------------------


def test_le_pilier_pese_ce_qu_une_carriere_entiere_a_cinq_pour_cent_peut_peser(simulateur):
    """Ordre de grandeur, sur une carrière complète cotisée dès la bascule.

    Une personne entrée dans la vie active en 2026 verse 5 % pendant plus de
    quarante ans : la rente de ces cinq points doit peser une fraction
    notable de la pension, sans jamais s'en approcher — le compte notionnel
    porte, lui, dix-huit points.

    CE TEST MESURAIT DIX POINTS, et le disait cinq, jusqu'au 23 septembre 2026 :
    ``rente_capitalisation_obligatoire`` réunit les cinq points imposés et les
    cinq points volontaires que le site suppose placés, et sa borne haute était
    passée de 0,40 à 0,45 le jour où les frais avaient baissé. Il mesure
    désormais les cinq points imposés, sur deux bornes qui ne suivent pas le
    modèle : la rente de cinq points ne peut peser moins que leur poids dans
    les vingt-huit points versés — 5/28 —, puisque le pilier rapporte le marché
    quand le compte notionnel rapporte le salaire moyen ; et le pilier entier,
    dix points, pèse moins que la moitié de la pension.
    """
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=2004, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
    ))
    resultat = comparaison.notionnel_liberal
    pilier = resultat.rente_capitalisation_obligatoire
    volontaire = resultat.rente_capitalisation_volontaire
    imposee = pilier - volontaire
    parametres = simulateur.parametres
    # Les deux moitiés du pilier ont le même taux : elles servent la même rente.
    assert parametres.taux_capitalisation_volontaire == parametres.taux_capitalisation_obligatoire
    assert imposee == pytest.approx(volontaire)
    verse = (parametres.taux_cotisation_liberal + parametres.taux_capitalisation_obligatoire
             + parametres.taux_capitalisation_volontaire)
    part = imposee / resultat.pension_totale
    assert parametres.taux_capitalisation_obligatoire / verse < part < 0.25
    assert pilier / resultat.pension_totale < 0.5
    assert resultat.capitalisation.rendement_cumule > 1.3


def test_la_table_par_sexe_change_la_rente_et_pas_le_capital():
    """La table ne joue qu'à la liquidation : le capital, lui, est le même."""
    unisexe = Simulateur(Parametres())
    sexuee = Simulateur(Parametres(table_conversion=TableConversion.PAR_SEXE))
    carriere = dict(annee_naissance=1995, sexe="F",
                    affiliation="salarie_prive_non_cadre",
                    age_debut=23, age_liquidation=64)
    a = unisexe.simuler(unisexe.carriere_simple(**carriere)).notionnel_liberal
    b = sexuee.simuler(sexuee.carriere_simple(**carriere)).notionnel_liberal
    assert b.capitalisation.capital == pytest.approx(a.capitalisation.capital)
    # Une femme vit plus longtemps : sa rente baisse sur table sexuée.
    assert b.capitalisation.rente_annuelle < a.capitalisation.rente_annuelle


# -- les cinq points volontaires ---------------------------------------------


def test_le_pilier_se_partage_au_prorata_exact_des_deux_taux(simulateur):
    """La proportionnalité, qui est ce qui autorise le partage par division.

    Rien dans le pilier ne dépend du niveau du versement : les frais sont des
    pourcentages, l'échelle de placement ne dépend que de l'horizon, aucun
    seuil n'intervient. Le capital et la rente sont donc exactement
    proportionnels au taux, et `part_volontaire` suffit à dire ce que chaque
    cotisation sert. Si ce test tombait, toutes les lignes « dont volontaire »
    du site deviendraient fausses, sans qu'aucune autre ne bouge.
    """
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1995, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=23, age_liquidation=64,
    ))
    pilier = comparaison.notionnel_liberal.capitalisation
    attendue = (simulateur.parametres.taux_capitalisation_volontaire
                / _capitalise(simulateur.parametres))
    assert pilier.part_volontaire == pytest.approx(attendue)
    assert pilier.rente_volontaire + pilier.rente_obligatoire == pytest.approx(
        pilier.rente_annuelle)
    assert pilier.capital_volontaire + pilier.capital_obligatoire == pytest.approx(
        pilier.capital)
    assert pilier.taux_cotisation_obligatoire == pytest.approx(
        simulateur.parametres.taux_capitalisation_obligatoire)


def test_les_cinq_points_volontaires_valent_le_pilier_obligatoire():
    """À taux égal, la cotisation volontaire sert la même rente que l'imposée.

    C'est la vérification par le calcul complet de ce que la proportionnalité
    fait dire par une division : on retire les cinq points volontaires, et le
    pilier tombe exactement de moitié.
    """
    avec = Simulateur(Parametres())
    sans = Simulateur(Parametres(capitalisation_volontaire=False))
    carriere = dict(annee_naissance=1995, sexe="F",
                    affiliation="salarie_prive_non_cadre",
                    age_debut=23, age_liquidation=64)
    pilier_avec = avec.simuler(
        avec.carriere_simple(**carriere)).notionnel_liberal.capitalisation
    pilier_sans = sans.simuler(
        sans.carriere_simple(**carriere)).notionnel_liberal.capitalisation

    assert pilier_sans.rente_annuelle == pytest.approx(
        pilier_avec.rente_obligatoire)
    assert pilier_sans.capital == pytest.approx(pilier_avec.capital_obligatoire)
    assert pilier_sans.rente_volontaire == 0.0
    # Le rendement, lui, ne dépend pas du montant versé : c'est le même compte.
    assert pilier_sans.taux_rendement_annuel == pytest.approx(
        pilier_avec.taux_rendement_annuel)


def test_le_volontaire_ne_touche_pas_a_la_repartition():
    """Le retirer ne doit rien changer à la pension notionnelle elle-même.

    La garantie vieillesse est la seule exception, et elle est voulue : une
    allocation différentielle compte les ressources sans regarder leur origine,
    de sorte qu'une épargne volontaire la réduit comme le ferait une pension.
    Cette carrière-là n'y touche pas, sa pension étant au-dessus du plancher.
    """
    avec = Simulateur(Parametres())
    sans = Simulateur(Parametres(capitalisation_volontaire=False))
    carriere = dict(annee_naissance=1995, sexe="F",
                    affiliation="salarie_prive_non_cadre",
                    age_debut=23, age_liquidation=64)
    resultat_avec = avec.simuler(avec.carriere_simple(**carriere)).notionnel_liberal
    resultat_sans = sans.simuler(sans.carriere_simple(**carriere)).notionnel_liberal

    assert resultat_avec.garantie_vieillesse.complement == 0.0
    assert resultat_sans.pension_annuelle == pytest.approx(
        resultat_avec.pension_annuelle)
    assert resultat_avec.pension_totale > resultat_sans.pension_totale


def test_sous_le_plancher_les_cinq_points_volontaires_ne_rapportent_rien():
    """Le résultat le plus désagréable du pilier volontaire, et il est voulu.

    Une allocation sous condition de ressources les compte sans regarder leur
    origine : la rente des cinq points rendus y entre comme le reste, et la
    garantie se retire d'autant. Pour qui reste SOUS LA MOITIÉ DU PLANCHER
    après avoir versé, où la garantie retire tout (décision 100 du programme,
    9 novembre 2026), le total ne bouge donc pas d'un centime — l'épargne est
    reprise euro pour euro, exactement comme une pension personnelle est
    reprise à qui touche l'ASPA. Le site doit le dire, parce que personne ne
    le devine, et le modèle doit le montrer, parce que c'est une conséquence
    de la règle et non un défaut de calcul. Avant cette décision, c'était vrai
    jusqu'au plancher entier.

    Ce qui reste à l'épargnant dans ce cas n'est pas nul pour autant, et c'est
    tout ce que la capitalisation a de propre : le capital se transmet s'il
    meurt avant d'avoir liquidé, là où la garantie ne laisse rien.
    """
    avec = Simulateur(Parametres())
    sans = Simulateur(Parametres(capitalisation_volontaire=False))
    carriere = dict(annee_naissance=1995, sexe="F",
                    affiliation="salarie_prive_non_cadre",
                    age_debut=23, age_liquidation=67, niveau_salaire=0.15)
    resultat_avec = avec.simuler(avec.carriere_simple(**carriere)).notionnel_liberal
    resultat_sans = sans.simuler(sans.carriere_simple(**carriere)).notionnel_liberal

    garantie = resultat_avec.garantie_vieillesse
    assert garantie.complement > 0
    assert garantie.ressources_a_l_ouverture < 0.5 * garantie.plancher_annuel
    # La garantie absorbe la rente entière, et le total est le même des deux
    # côtés : le plancher est atteint dans les deux cas.
    assert (resultat_sans.garantie_vieillesse.complement
            - resultat_avec.garantie_vieillesse.complement) == pytest.approx(
        resultat_avec.rente_capitalisation_volontaire)
    assert resultat_avec.pension_totale == pytest.approx(
        resultat_sans.pension_totale)
    # Ce qui reste, et qui ne se voit pas sur la pension : un capital qui se
    # transmet, et qui vaut le double avec les cinq points.
    assert resultat_avec.capitalisation.esperance_capital_transmis > (
        resultat_sans.capitalisation.esperance_capital_transmis)


def test_entre_le_pivot_et_la_sortie_les_cinq_points_volontaires_rapportent_la_moitie():
    """Au-delà de la moitié du plancher, la garantie ne retire plus que la
    moitié de chaque euro (décision 100 du programme, 9 novembre 2026) : la
    rente volontaire de qui reste dans la pente lui en laisse la moitié, là
    où la garantie différentielle la reprenait en entier jusqu'au plancher."""
    avec = Simulateur(Parametres())
    sans = Simulateur(Parametres(capitalisation_volontaire=False))
    carriere = dict(annee_naissance=1995, sexe="F",
                    affiliation="salarie_prive_non_cadre",
                    age_debut=23, age_liquidation=67, niveau_salaire=0.35)
    resultat_avec = avec.simuler(avec.carriere_simple(**carriere)).notionnel_liberal
    resultat_sans = sans.simuler(sans.carriere_simple(**carriere)).notionnel_liberal

    rente = resultat_avec.rente_capitalisation_volontaire
    for resultat in (resultat_avec, resultat_sans):
        garantie = resultat.garantie_vieillesse
        assert garantie.complement > 0
        assert garantie.ressources_a_l_ouverture > 0.5 * garantie.plancher_annuel
    assert (resultat_sans.garantie_vieillesse.complement
            - resultat_avec.garantie_vieillesse.complement) == pytest.approx(0.5 * rente)
    assert resultat_avec.pension_totale - resultat_sans.pension_totale == pytest.approx(
        0.5 * rente)


def test_au_dessus_du_plancher_la_rente_volontaire_revient_a_l_assure():
    """Dès que la pension dépasse le plancher, les cinq points se voient."""
    avec = Simulateur(Parametres())
    sans = Simulateur(Parametres(capitalisation_volontaire=False))
    carriere = dict(annee_naissance=1995, sexe="F",
                    affiliation="salarie_prive_non_cadre",
                    age_debut=23, age_liquidation=67)
    resultat_avec = avec.simuler(avec.carriere_simple(**carriere)).notionnel_liberal
    resultat_sans = sans.simuler(sans.carriere_simple(**carriere)).notionnel_liberal

    assert resultat_avec.garantie_vieillesse.complement == 0.0
    assert resultat_avec.pension_totale - resultat_sans.pension_totale == (
        pytest.approx(resultat_avec.rente_capitalisation_volontaire))


def test_sans_aucune_des_deux_cotisations_le_pilier_disparait():
    """Les deux interrupteurs se composent, et l'un n'efface pas l'autre."""
    parametres = Parametres(capitalisation_obligatoire=False,
                            capitalisation_volontaire=False)
    assert _capitalise(parametres) == 0.0
    simulateur = Simulateur(parametres)
    resultat = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1995, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=23, age_liquidation=64,
    )).notionnel_liberal
    assert resultat.capitalisation.capital == 0.0
    assert resultat.rente_capitalisation_obligatoire == 0.0
    assert resultat.pension_totale == pytest.approx(resultat.pension_annuelle)


def test_seuls_les_cinq_points_volontaires_alimentent_un_pilier_sans_obligatoire():
    """Retirer l'obligatoire laisse le volontaire debout, et tout est volontaire."""
    simulateur = Simulateur(Parametres(capitalisation_obligatoire=False))
    pilier = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1995, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=23, age_liquidation=64,
    )).notionnel_liberal.capitalisation
    assert pilier.capital > 0
    assert pilier.part_volontaire == pytest.approx(1.0)
    assert pilier.rente_obligatoire == pytest.approx(0.0)


# -- les régimes de frais du site ---------------------------------------------


def test_le_per_vendu_est_la_valeur_publiee_du_fichier_de_frais():
    """Le régime « detail » redit la moyenne des seuls facturants, telle que
    l'OPEF la publie et que le fichier de frais la porte."""
    frais = FraisEpargneRetraite(RACINE_DONNEES)
    assert module("config").FRAIS_ARRERAGES_VENDU == frais.valeur("arrerages")


def test_chaque_regime_de_frais_dit_ce_qu_il_fait():
    base = Parametres()
    sous = functools.partial(sous_le_reglage, "sous_regime_frais")
    assert sous("paliers") == base
    assert sous("plafond").convergence_frais_stock == 1.0
    assert sous("contrats").convergence_frais_stock == 0.0
    figes = sous("figes")
    assert figes.frais_gestion_paliers == () and figes.frais_gestion_capitalisation == 0.0076
    detail = sous("detail")
    assert detail.frais_arrerages_capitalisation == 0.0220
    assert detail.frais_encours_rente_capitalisation == 0.0
    assert detail.frais_versement_paliers == ()
    aucun = sous("aucun")
    assert all(_frais(aucun, poste, 2070) == 0.0
               for poste in ("versement", "gestion", "arrerages", "encours_rente"))
    assert module("config").REGIMES_FRAIS[0] == "paliers"
    with pytest.raises(ErreurSite, match="inconnu"):
        sous("gratuit")


def test_chaque_regime_de_taux_dit_ce_qu_il_fait():
    from retraite_notionnelle.config import PRIME_TERME_HAUTE, PRIME_TERME_MILIEU
    base = Parametres()
    sous = functools.partial(sous_le_reglage, "sous_regime_taux")
    assert sous("forwards") == base
    assert base.prime_terme_trente_ans == 0.0, "le site publie sous les forwards"
    assert sous("prime").prime_terme_trente_ans == PRIME_TERME_MILIEU
    assert (sous("prime_haute").prime_terme_trente_ans
            == PRIME_TERME_HAUTE)
    assert module("config").REGIMES_TAUX[0] == "forwards"
    assert 0.003 <= PRIME_TERME_MILIEU <= PRIME_TERME_HAUTE <= 0.010, (
        "les deux primes restent dans la fourchette que docs/limites.md cite"
    )
    with pytest.raises(ErreurSite, match="inconnu"):
        sous("gratuit")


def test_les_regimes_de_taux_s_ordonnent_sur_la_rente():
    """Plus la prime retirée est forte, plus la rente est basse.

    C'est le sens du réglage : il ne rend rien, il retire une hypothèse. Le
    montant est le prix de cette hypothèse, et le menu existe pour qu'il soit
    lu plutôt que caché.
    """
    carriere = dict(annee_naissance=2004, sexe="H",
                    affiliation="salarie_prive_non_cadre", age_debut=22, age_liquidation=64)
    rentes = {}
    for regime in ("forwards", "prime", "prime_haute"):
        simulateur = Simulateur(sous_le_reglage("sous_regime_taux", regime))
        comparaison = simulateur.simuler(simulateur.carriere_simple(**carriere))
        rentes[regime] = comparaison.notionnel_liberal.capitalisation.rente_annuelle
    assert rentes["forwards"] > rentes["prime"] > rentes["prime_haute"] > 0


def test_les_regimes_de_frais_s_ordonnent_sur_la_rente():
    """Sans frais on sert le plus ; le PER vendu et figé, presque le moins
    pour qui a toute sa carrière après la bascule ; le plafond rend plus que
    les contrats."""
    carriere = dict(annee_naissance=2004, sexe="H",
                    affiliation="salarie_prive_non_cadre", age_debut=22, age_liquidation=64)
    rentes = {}
    for regime in ("paliers", "plafond", "contrats", "figes", "detail", "aucun"):
        simulateur = Simulateur(sous_le_reglage("sous_regime_frais", regime))
        comparaison = simulateur.simuler(simulateur.carriere_simple(**carriere))
        rentes[regime] = comparaison.notionnel_liberal.capitalisation.rente_annuelle
    assert rentes["aucun"] > rentes["plafond"] > rentes["paliers"] > rentes["contrats"]
    assert rentes["contrats"] > rentes["detail"] > rentes["figes"]
