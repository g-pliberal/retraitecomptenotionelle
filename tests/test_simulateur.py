"""Tests des scénarios et du simulateur, au niveau du comportement attendu."""

from __future__ import annotations

import math
import re

import csv
from pathlib import Path

import pytest

from retraite_notionnelle.calendrier import date_d_effet
from retraite_notionnelle.donnees.axes import en_vigueur_au_jour
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere, LigneRelevee, Metier
from retraite_notionnelle.config import (
    RACINE_DONNEES,
    AgeConversionDroitsAcquis,
    ContributionEtat,
    ModeAgeReference,
    PartCotisation,
    ModeIndexation,
    Neutralisations,
    Parametres,
    SituationFoyer,
    SourceCotisations,
)
from retraite_notionnelle.donnees.chargement import Fiabilite, charger_yaml
from retraite_notionnelle.donnees.simulateur import SCENARIOS_NOTIONNELS

# Les entrées du moteur passent par la façade des tests (action 161) : le
# portage les calcule, et aucun test n'entre plus dans le moteur Python : les
# deux derniers, ceux du solveur de l'inversion, sont à ``tests/js/inversion.test.js``.
import facade
from facade import Carriere, Simulateur, completer, liquider, ouvrir, releve
from outils_pont import base_au_depart_declare, catalogue_du_portage

#: Témoins versionnés : ce que des sources extérieures ont réellement publié.
RACINE_TEMOINS = Path(__file__).resolve().parent / "temoins"


@pytest.fixture
def simulateur(request) -> Simulateur:
    return facade.simulateur_du_test(request, Parametres())


def test_la_trajectoire_d_emploi_ne_deplace_que_les_systemes_reformes():
    """Le système 1 ne lit ni la masse salariale ni le PIB : il ne bouge pas.

    Les systèmes 2 à 6 sont indexés sur la masse salariale, que la trajectoire
    d'emploi compose : pour une carrière qui s'achève dans la bosse d'emploi
    du COR (années 2030-2040), leur pension monte ; elle monte moins, ou
    baisse, pour qui liquide après le recul. Le système 1 est identique au
    centime dans les deux cas.
    """
    cor = Simulateur(Parametres(trajectoire_emploi="cor_2026"))
    constant = Simulateur(Parametres(trajectoire_emploi="constant"))
    pensions = {}
    for nom, sim in (("cor", cor), ("constant", constant)):
        carriere = sim.carriere_simple(
            annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=22, age_liquidation=64,
        )
        comparaison = sim.simuler(carriere)
        pensions[nom] = {
            scenario: getattr(comparaison, scenario).pension_annuelle
            for scenario in ("actuel", "notionnel_retroactif",
                             "notionnel_retroactif_employeur", "notionnel_liberal")
        }
    assert pensions["cor"]["actuel"] == pensions["constant"]["actuel"]
    for scenario in ("notionnel_retroactif", "notionnel_retroactif_employeur",
                     "notionnel_liberal"):
        assert pensions["cor"][scenario] > pensions["constant"][scenario]
        assert pensions["cor"][scenario] / pensions["constant"][scenario] < 1.06


@pytest.fixture
def salarie_moyen(simulateur) -> Carriere:
    """Né le 15 janvier 1960 : le jour se déclare, puisque les années de sa
    carrière se comptent depuis lui ; celui que la présomption pose a son
    test (``test_chronologie.py`` ; feuille de route, action 135, levier 2)."""
    return simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=62, identifiant="salarié moyen",
        jour_naissance=15,
    )


# -- construction de carrière ------------------------------------------------


def test_carriere_couvre_les_bonnes_annees(salarie_moyen):
    # Né le 15 janvier 1960, il a 62 ans au 1er février 2022 : janvier 2022
    # est travaillé.
    assert salarie_moyen.premiere_annee == 1981
    assert salarie_moyen.derniere_annee == 2022
    assert salarie_moyen.annee_liquidation == 2022
    assert salarie_moyen.ligne(2022).fraction_annee == pytest.approx(1 / 12)


def test_interruptions_ne_produisent_aucune_cotisation(simulateur):
    carriere = simulateur.carriere_simple(
        annee_naissance=1970, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
        interruptions={annee: "education_enfant" for annee in range(2000, 2005)},
    )
    for annee in range(2000, 2005):
        ligne = carriere.ligne(annee)
        assert ligne is not None and not ligne.cotise and ligne.revenu == 0.0


# -- plusieurs métiers dans une vie ------------------------------------------


def test_un_seul_metier_donne_exactement_la_carriere_simple(simulateur):
    """Le chemin général et le raccourci ne peuvent pas diverger.

    ``carriere_simple`` n'est plus qu'un appel à ``carriere_parcours`` avec un
    métier unique : si les deux ne rendaient pas la même carrière au centime
    près, tout le passé du modèle aurait bougé sans que personne le demande.
    """
    commun = dict(annee_naissance=1975, sexe="H", age_liquidation=64)
    simple = simulateur.carriere_simple(
        affiliation="salarie_prive_non_cadre", age_debut=21,
        niveau_salaire=1.3, profil_carriere="ascendant", **commun,
    )
    parcours = simulateur.carriere_parcours(
        metiers=[Metier("salarie_prive_non_cadre", 21, 1.3)],
        profil_carriere="ascendant", **commun,
    )
    assert [ligne.revenu for ligne in parcours.lignes] == [
        ligne.revenu for ligne in simple.lignes
    ]
    assert parcours.lignes == simple.lignes


def test_chaque_metier_couvre_ses_annees(simulateur):
    carriere = simulateur.carriere_parcours(
        annee_naissance=1975, sexe="H", age_liquidation=64,
        metiers=[
            Metier("salarie_prive_non_cadre", 21),
            Metier("fonctionnaire_etat", 40),
            Metier("artisan", 55),
        ],
    )
    assert carriere.ligne(1996).affiliation == "salarie_prive_non_cadre"
    assert carriere.ligne(2014).affiliation == "salarie_prive_non_cadre"
    assert carriere.ligne(2015).affiliation == "fonctionnaire_etat"
    assert carriere.ligne(2029).affiliation == "fonctionnaire_etat"
    assert carriere.ligne(2030).affiliation == "artisan"
    assert carriere.affiliations_utilisees() == (
        "salarie_prive_non_cadre", "fonctionnaire_etat", "artisan",
    )


def test_l_annee_du_changement_laisse_a_chacun_son_revenu(simulateur):
    """Un an à deux métiers a deux lignes : chacune, ce que le sien a versé, au
    prorata des mois. L'activité principale, première de l'année, est celle qui
    l'occupe le plus longtemps. L'année allait entière à celle-là, au revenu
    des deux.
    """
    commun = dict(annee_naissance=1975, sexe="H", mois_naissance=5,
                  age_liquidation=64, profil_carriere="plat")
    carriere = simulateur.carriere_parcours(
        metiers=[Metier("salarie_prive_non_cadre", 21, 1.0),
                 Metier("artisan", 42, 3.0)], **commun)
    # Né en mai 1975, il change de métier en mai 2017 : quatre mois au premier
    # niveau, huit au second. Les deux carrières de référence n'ont ni le même
    # statut ni le même niveau, mais la même année et le même profil : ce qui
    # les sépare est exactement ce que le prorata doit retrouver.
    premier = simulateur.carriere_parcours(
        metiers=[Metier("salarie_prive_non_cadre", 21, 1.0)], **commun)
    second = simulateur.carriere_parcours(
        metiers=[Metier("artisan", 21, 3.0)], **commun)
    artisan, salarie = carriere.lignes_de(2017)

    assert (artisan.affiliation, salarie.affiliation) == ("artisan", "salarie_prive_non_cadre")
    assert artisan.revenu == pytest.approx(second.ligne(2017).revenu * 8 / 12)
    assert salarie.revenu == pytest.approx(premier.ligne(2017).revenu * 4 / 12)
    assert (artisan.fraction_annee, salarie.fraction_annee) == pytest.approx((8 / 12, 4 / 12))


def test_a_egalite_de_mois_l_activite_principale_est_celle_qui_ouvre_l_annee(simulateur):
    """Six mois contre six mois : chacun sa ligne, et la première est celle du
    métier qui commence l'année. La fiche de paie, qui n'en montre qu'une, lit
    celle-là.
    """
    carriere = simulateur.carriere_parcours(
        annee_naissance=1975, sexe="H", mois_naissance=7, age_liquidation=64,
        metiers=[
            Metier("salarie_prive_non_cadre", 21),
            Metier("artisan", 42),
        ],
    )
    assert carriere.ligne(2017).affiliation == "salarie_prive_non_cadre"
    assert carriere.ligne(2018).affiliation == "artisan"


def test_changer_pour_un_regime_plus_cotise_remplit_davantage_le_compte(simulateur):
    """C'est ce que la carrière multiple sert à mesurer.

    Un artisan verse une cotisation retraite plus lourde qu'un salarié non
    cadre, part patronale mise à part : une seconde moitié de carrière sous ce
    statut porte donc plus au compte notionnel qu'une carrière entière sous le
    premier.
    """
    commun = dict(annee_naissance=1975, sexe="H", age_liquidation=64)
    salarie = simulateur.simuler(simulateur.carriere_parcours(
        metiers=[Metier("salarie_prive_non_cadre", 21)], **commun))
    reconverti = simulateur.simuler(simulateur.carriere_parcours(
        metiers=[Metier("salarie_prive_non_cadre", 21),
                 Metier("artisan", 42)], **commun))
    artisan = simulateur.simuler(simulateur.carriere_parcours(
        metiers=[Metier("artisan", 21)], **commun))

    cotise = lambda resultat: resultat.notionnel_retroactif.compte.cotisations_versees
    assert cotise(salarie) < cotise(reconverti) < cotise(artisan)


def test_des_metiers_qui_ne_se_suivent_pas_sont_rejetes(simulateur):
    commun = dict(annee_naissance=1975, sexe="H", age_liquidation=64)
    with pytest.raises(ValueError, match="se suivre"):
        simulateur.carriere_parcours(
            metiers=[Metier("salarie_prive_non_cadre", 21),
                     Metier("artisan", 20)], **commun)
    with pytest.raises(ValueError, match="après la liquidation"):
        simulateur.carriere_parcours(
            metiers=[Metier("salarie_prive_non_cadre", 21),
                     Metier("artisan", 70)], **commun)
    with pytest.raises(ValueError, match="au moins un métier"):
        simulateur.carriere_parcours(metiers=[], **commun)


def test_un_metier_de_statut_inconnu_est_rejete(simulateur):
    with pytest.raises(KeyError, match="affiliation inconnue"):
        simulateur.carriere_parcours(
            annee_naissance=1975, sexe="H", age_liquidation=64,
            metiers=[Metier("salarie_prive_non_cadre", 21),
                     Metier("boulanger_lunaire", 40)],
        )


def test_affiliation_inconnue_est_rejetee(simulateur):
    with pytest.raises(KeyError, match="affiliation inconnue"):
        simulateur.carriere_simple(1970, "H", "boulanger_lunaire", 20, 64)


def test_liquidation_avant_debut_est_rejetee(simulateur):
    with pytest.raises(ValueError, match="antérieur"):
        simulateur.carriere_simple(1970, "H", "salarie_prive_non_cadre", 40, 30)


def test_carriere_sans_age_de_liquidation_est_signalee():
    carriere = Carriere(
        annee_naissance=1960, sexe="H",
        lignes=[AnneeCarriere(1990, 20000.0, "salarie_prive_non_cadre")],
    )
    with pytest.raises(ValueError, match="âge de liquidation"):
        _ = carriere.annee_liquidation


# -- la carrière lue sur un relevé -------------------------------------------


def _releve(premiere: int, derniere: int,
            statut: str = "salarie_prive_non_cadre") -> list[LigneRelevee]:
    return [LigneRelevee(annee=annee, affiliation=statut,
                         revenu=20000.0 + 500 * (annee - premiere), trimestres=4)
            for annee in range(premiere, derniere + 1)]


def test_le_releve_porte_les_revenus_tels_qu_ils_sont_declares(simulateur):
    """Rien n'est reconstitué : ni le revenu, ni les trimestres de l'année."""
    carriere = simulateur.carriere_releve(
        annee_naissance=1960, sexe="H", releve=_releve(1985, 2021),
        age_liquidation=62,
    )
    assert carriere.premiere_annee == 1985
    assert carriere.derniere_annee == 2021
    assert carriere.ligne(1985).revenu == 20000.0
    assert carriere.ligne(2000).revenu == 27500.0
    assert all(ligne.trimestres_valides == 4 for ligne in carriere.lignes)
    # Une ligne vaut une année civile pleine : le relevé donne l'année, pas le
    # mois, et le modèle ne peut rien annualiser qu'il ne sache pas.
    assert all(ligne.fraction_annee == 1.0 for ligne in carriere.lignes)


def test_les_trimestres_omis_se_deduisent_du_montant(simulateur):
    """Sans quatrième champ, le relevé retombe sur la règle du montant cotisé.

    Un revenu dérisoire ne valide pas quatre trimestres — 150 fois le SMIC
    horaire en vaut un —, et c'est ce que le modèle recalcule quand le relevé
    se tait.
    """
    carriere = simulateur.carriere_releve(
        annee_naissance=1960, sexe="H", age_liquidation=62,
        releve=[LigneRelevee(annee=2000, affiliation="salarie_prive_non_cadre",
                             revenu=1500.0)],
    )
    assert carriere.ligne(2000).trimestres_valides < 4


def test_une_annee_posterieure_au_depart_est_rejetee(simulateur):
    with pytest.raises(ValueError, match="postérieure au départ"):
        simulateur.carriere_releve(
            annee_naissance=1960, sexe="H", age_liquidation=62,
            releve=_releve(1985, 2023),
        )


def test_un_releve_vide_est_rejete(simulateur):
    with pytest.raises(ValueError, match="au moins une ligne"):
        simulateur.carriere_releve(
            annee_naissance=1960, sexe="H", age_liquidation=62, releve=[],
        )


def test_la_periode_non_cotisee_du_releve_suit_les_memes_regles(simulateur):
    """Le chemin lu et le chemin paramétrique partagent la règle, pas le code.

    Ce qu'une période assimilée ouvre — des trimestres gratuits, des points
    complémentaires financés par l'UNEDIC — est écrit une seule fois : une
    ligne de relevé déclarée au chômage doit donc en sortir comme l'année
    qu'une plage d'interruption aurait produite.
    """
    carriere = simulateur.carriere_releve(
        annee_naissance=1960, sexe="H", age_liquidation=62,
        releve=[LigneRelevee(annee=2000, affiliation="salarie_prive_non_cadre",
                             revenu=30000.0, trimestres=4,
                             type_periode="chomage_indemnise")],
    )
    ligne = carriere.ligne(2000)
    assert not ligne.cotisations_versees
    assert ligne.revenu == 0.0
    assert ligne.revenu_reference == 30000.0
    assert ligne.familles_cotisantes == ("complementaire_prive",)
    assert ligne.familles_financees == ("complementaire_prive",)


def test_le_compte_notionnel_ne_porte_que_ce_qu_un_tiers_verse(simulateur):
    """Trois ans de chômage indemnisé portent ce que l'Unédic verse ; trois ans de maladie, rien.

    L'Unédic verse de vraies cotisations à l'Agirc-Arrco sur le salaire
    d'avant ; l'Agirc-Arrco attribue les points de la maladie « sans
    contrepartie de cotisations » (guide n° 6, février 2017, p. 4). Le compte
    notionnel ne porte que ce qui a été versé : les premières, pas les seconds,
    avant la bascule comme après. Il portait jusqu'au 23 septembre 2026 les
    points gratuits comme payés, et après la bascule l'année entière au taux
    unifié sur le salaire d'avant, dix points au pilier capitalisé en plus :
    trois ans de chômage y valaient alors trois ans de travail, et personne ne
    les payait. Le scénario 1, lui, sert les points gratuits : c'est le droit.
    """
    commun = dict(annee_naissance=1985, sexe="H", affiliation="salarie_prive_non_cadre",
                  age_debut=22, age_liquidation=64, profil_carriere="plat")

    def resultat(motif, debut):
        interruptions = {} if motif is None else {a: motif for a in range(debut, debut + 3)}
        return simulateur.simuler(simulateur.carriere_simple(
            **commun, interruptions=interruptions))

    def complementaires(comparaison):
        return sum(p.montant for p in comparaison.actuel.pensions_par_regime
                   if p.type_calcul == "points")

    for debut in (2016, 2030):  # avant la bascule, puis après
        annees = range(debut, debut + 3)

        def porte(comparaison):
            return sum(c.cotisation for c in comparaison.notionnel_liberal.compte.cotisations
                       if c.annee in annees)

        def pilier(comparaison):
            return sum(a.versement_brut
                       for a in comparaison.notionnel_liberal.capitalisation.annees
                       if a.annee in annees)

        travail = resultat(None, debut)
        chomage = resultat("chomage_indemnise", debut)
        maladie = resultat("maladie", debut)
        sans = resultat("chomage_non_indemnise", debut)

        assert 0.0 < porte(chomage) < 0.6 * porte(travail), debut
        assert all("regime_unifie" not in c.regimes
                   for c in chomage.notionnel_liberal.compte.cotisations
                   if c.annee in annees), debut
        assert porte(maladie) == 0.0, debut
        assert pilier(chomage) == 0.0 and pilier(maladie) == 0.0, debut
        assert (debut < 2026) or pilier(travail) > 0.0
        # Le droit en vigueur sert les points gratuits de la maladie.
        assert complementaires(maladie) > complementaires(sans), debut


# -- les trois scénarios -----------------------------------------------------


def test_les_trois_scenarios_sont_calcules(simulateur, salarie_moyen):
    comparaison = simulateur.simuler(salarie_moyen)
    assert comparaison.actuel.pension_annuelle > 0
    assert comparaison.notionnel_retroactif.pension_annuelle > 0
    assert comparaison.notionnel_prospectif.pension_annuelle > 0


def test_retraite_deja_liquidee_est_inchangee_dans_le_scenario_prospectif(simulateur):
    """Un retraité de 2005 ne peut pas voir ses droits recalculés en 2026."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1945, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=60,
    )
    comparaison = simulateur.simuler(carriere)
    assert comparaison.notionnel_prospectif.pension_annuelle == pytest.approx(
        comparaison.actuel.pension_annuelle
    )
    assert comparaison.variation("notionnel_prospectif") == pytest.approx(0.0)


def test_convertir_les_droits_acquis_a_l_age_de_depart_les_preserve(simulateur):
    """La convention de conversion est le seul abattement sur des droits ouverts.

    Converti au diviseur de l'âge de référence, un droit déjà acquis perd le
    rapport des deux diviseurs dès lors que l'assuré liquide avant cet âge.
    Converti à l'âge de départ effectif, il ne perd rien : la sanction
    d'anticipation ne joue plus que sur les cotisations, comme prévu.

    Les deux conventions ne se séparent que si les deux âges diffèrent : le
    cliquet est donc nommé ici, là où le défaut fixe la référence à 64 ans et
    fait coïncider les deux sur un départ à 64 ans. C'est le sujet du test, pas
    un détail de montage.
    """
    cliquet = Parametres().avec(mode_age_reference=ModeAgeReference.CLIQUET_LEGAL)
    simulateur = Simulateur(cliquet)
    neutre = Simulateur(
        cliquet.avec(
            age_conversion_droits_acquis=AgeConversionDroitsAcquis.LIQUIDATION
        )
    )
    carriere = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=64,
    )
    reference = simulateur.simuler(carriere).notionnel_prospectif
    liquidation = neutre.simuler(carriere).notionnel_prospectif

    assert reference.droits_acquis.age_conversion == pytest.approx(67.0)
    assert liquidation.droits_acquis.age_conversion == pytest.approx(64.0)
    # Un diviseur plus élevé à 64 ans qu'à 67 : le capital d'ouverture monte.
    assert liquidation.capital_droits_acquis > reference.capital_droits_acquis
    assert liquidation.pension_annuelle > reference.pension_annuelle
    # Les cotisations postérieures à la bascule, elles, ne bougent pas.
    assert liquidation.compte.capital == pytest.approx(reference.compte.capital)


def test_le_pot_des_droits_acquis_ne_depend_que_du_passe():
    """La raison pour laquelle l'action 24 a été abandonnée, tenue par un test.

    Les droits d'avant la bascule sont une pension annuelle ; la convertir en
    capital demande un âge. Sous le défaut ``REFERENCE``, cet âge ne dépend pas
    de l'assuré : un même passé constitue donc le MÊME pot, qu'on parte à 60 ans
    ou à 67. Sous ``LIQUIDATION``, l'âge est celui du départ, et le pot enfle
    quand on part tôt — 28 % d'écart pour un passé identique, ce qu'aucune
    différence de carrière ne justifie.

    La conséquence est l'incitation, et c'est elle qui a tranché : le pot
    rétrécissant avec l'âge à peu près au rythme où les cotisations nouvelles le
    remplissent, les deux s'annulent, et sept années de travail de plus ne font
    presque plus monter le capital. Les bornes ci-dessous sont larges exprès —
    c'est un ORDRE DE GRANDEUR qu'on tient, pas un instantané, et un test qui
    fige un chiffre au centime finit par être relâché plutôt que lu.
    """
    reference = Simulateur(Parametres())
    liquidation = Simulateur(Parametres().avec(
        age_conversion_droits_acquis=AgeConversionDroitsAcquis.LIQUIDATION))

    def mesure(sim, age):
        carriere = sim.carriere_simple(
            annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=21, age_liquidation=age,
        )
        resultat = sim.simuler(carriere).notionnel_prospectif
        return resultat.droits_acquis.capital_a_la_bascule, resultat.capital_notionnel

    pots_reference = [mesure(reference, age)[0] for age in (60, 62, 64, 67)]
    pots_liquidation = [mesure(liquidation, age)[0] for age in (60, 62, 64, 67)]

    # Le passé est le même dans les quatre cas : seul l'âge de départ change.
    assert pots_reference[0] == pytest.approx(pots_reference[-1])
    assert all(p == pytest.approx(pots_reference[0]) for p in pots_reference)

    # Sous l'autre convention, il enfle quand on part tôt, et strictement.
    assert all(a > b for a, b in zip(pots_liquidation, pots_liquidation[1:]))
    assert pots_liquidation[0] / pots_liquidation[-1] > 1.20

    # Et c'est ce qui annule l'incitation à travailler plus longtemps.
    capital_reference = [mesure(reference, age)[1] for age in (60, 67)]
    capital_liquidation = [mesure(liquidation, age)[1] for age in (60, 67)]
    gain_reference = capital_reference[1] / capital_reference[0] - 1.0
    gain_liquidation = capital_liquidation[1] / capital_liquidation[0] - 1.0
    assert gain_reference > 0.20, gain_reference
    assert gain_liquidation < 0.05, gain_liquidation


def test_la_cascade_des_droits_acquis_reconstitue_le_capital(simulateur):
    """Les étapes publiées doivent redonner le capital, sinon elles mentent."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=64,
    )
    prospectif = simulateur.simuler(carriere).notionnel_prospectif
    acquis = prospectif.droits_acquis

    assert acquis.capital_a_la_bascule == pytest.approx(
        acquis.pension_figee * acquis.diviseur
    )
    assert acquis.capital == pytest.approx(
        acquis.capital_a_la_bascule * acquis.coefficient_revalorisation
    )
    assert prospectif.capital_notionnel == pytest.approx(
        acquis.capital + prospectif.compte.capital
    )
    assert prospectif.pension_annuelle == pytest.approx(
        prospectif.capital_notionnel / prospectif.conversion.diviseur
    )


def test_sans_carriere_avant_la_bascule_il_n_y_a_aucun_droit_acquis(simulateur):
    """Une carrière entièrement postérieure à 2026 n'a rien à convertir."""
    carriere = simulateur.carriere_simple(
        annee_naissance=2010, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
    )
    prospectif = simulateur.simuler(carriere).notionnel_prospectif
    assert prospectif.droits_acquis is None
    assert prospectif.capital_droits_acquis == 0.0


def test_une_carriere_sans_aucune_cotisation_ne_produit_pas_de_capital(simulateur):
    """Des droits acquis existent formellement, mais ils valent zéro.

    Le cas est réel — une carrière intégralement interrompue — et la page de
    simulation doit le traverser sans diviser par le capital.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=64,
        interruptions={annee: "sans_activite" for annee in range(1996, 2040)},
    )
    prospectif = simulateur.simuler(carriere).notionnel_prospectif
    assert prospectif.droits_acquis is not None
    assert prospectif.capital_notionnel == 0.0
    assert prospectif.pension_annuelle == 0.0


def test_le_motif_de_l_interruption_change_les_droits_ouverts(simulateur):
    """Chômage indemnisé et non indemnisé n'ouvrent pas les mêmes droits.

    Pendant un chômage indemnisé, l'Unédic verse de vraies cotisations aux
    régimes complémentaires : des points sont acquis. Le régime de base, lui,
    ne reçoit rien — la période y est seulement assimilée. Le modèle
    enregistrait le motif sans jamais le lire, et traitait les deux à
    l'identique.
    """
    commun = dict(annee_naissance=1975, sexe="F",
                  affiliation="salarie_prive_non_cadre",
                  age_debut=22, age_liquidation=64)
    resultats = {}
    for motif in ("chomage_indemnise", "chomage_non_indemnise", "sans_activite"):
        carriere = simulateur.carriere_simple(
            **commun,
            interruptions={annee: motif for annee in range(2000, 2005)},
        )
        resultats[motif] = simulateur.simuler(carriere)

    def complementaires(comparaison):
        return sum(p.montant for p in comparaison.actuel.pensions_par_regime
                   if p.type_calcul == "points")

    # Le chômage indemnisé préserve les points complémentaires, pas les autres.
    assert complementaires(resultats["chomage_indemnise"]) > complementaires(
        resultats["chomage_non_indemnise"]
    )
    # Et il alimente le compte notionnel, puisque des cotisations sont versées.
    assert (resultats["chomage_indemnise"].notionnel_retroactif.capital_notionnel
            > resultats["chomage_non_indemnise"].notionnel_retroactif.capital_notionnel)
    # « sans_activite » ne valide même pas de trimestre assimilé.
    assert (resultats["sans_activite"].actuel.trimestres_valides
            < resultats["chomage_non_indemnise"].actuel.trimestres_valides)


def test_le_chomage_non_indemnise_ne_valide_que_dans_les_limites_de_r_351_12(
        simulateur):
    """Quatre trimestres par an sans limite : c'est ce que le modèle validait.

    L'article R. 351-12, 4°, d, ne retient que « des périodes postérieures au
    31 décembre 1979 » ; celles d'avant relèvent du b, sans limite que les
    quatre trimestres de l'année. La première période, « qu'elle soit continue ou non »,
    vaut un an et demi et six trimestres au plus — un an pour les périodes
    d'avant 2011, le décret n° 2011-934 ne visant que celles « postérieures au
    31 décembre 2010 ». Celle qui suit sans interruption un chômage indemnisé
    vaut un an au plus, cinq pour qui a cinquante-cinq ans à la fin de son
    indemnisation et vingt ans de cotisations, jusqu'à ce qu'il retravaille,
    et il n'y a plus de première période ensuite (circulaire Cnav n° 2017-1,
    fiche 3.3, point 2).
    """
    def valides(annee_naissance, interruptions, age_liquidation=64):
        carriere = simulateur.carriere_simple(
            annee_naissance=annee_naissance, sexe="H",
            affiliation="salarie_prive_non_cadre", age_debut=20,
            age_liquidation=age_liquidation, interruptions=interruptions)
        return {ligne.annee: ligne.trimestres_valides for ligne in carriere.lignes
                if ligne.annee in interruptions}

    def non_indemnise(debut, fin):
        return {annee: "chomage_non_indemnise" for annee in range(debut, fin + 1)}

    # Avant 1980, le b : « des périodes antérieures au 1er janvier 1980 durant
    # lesquelles l'assuré était en situation de chômage involontaire
    # constaté », un trimestre par cinquante jours, quatre par an, sans les
    # limites du d, qui ne visent que les périodes postérieures ; la première
    # période du d prend ensuite sa limite d'avant 2011.
    assert valides(1955, non_indemnise(1977, 1981)) == {
        1977: 4, 1978: 4, 1979: 4, 1980: 4, 1981: 0}
    # Six trimestres depuis 2011, quatre avant — l'année de la PÉRIODE choisit.
    assert sum(valides(1975, non_indemnise(2012, 2015)).values()) == 6
    assert sum(valides(1975, non_indemnise(2003, 2005)).values()) == 4
    assert valides(1975, non_indemnise(2009, 2012)) == {
        2009: 4, 2010: 0, 2011: 2, 2012: 0}
    # Une période ultérieure qui ne suit pas un chômage indemnisé ne prend que
    # ce qui reste de l'enveloppe de la première.
    assert valides(1975, {2003: "chomage_non_indemnise",
                          **non_indemnise(2015, 2016)}) == {2003: 4, 2015: 2, 2016: 0}
    # Celle qui suit un chômage indemnisé prend un an…
    assert valides(1975, {2003: "chomage_non_indemnise", 2008: "chomage_indemnise",
                          **non_indemnise(2009, 2011)}) == {
        2003: 4, 2008: 4, 2009: 4, 2010: 0, 2011: 0}
    # … même quand c'est son premier chômage sans indemnité, et il n'a plus la
    # première période ensuite : « si l'intéressé n'a pas obtenu auparavant la
    # validation d'une période de chômage non indemnisé faisant suite à une
    # période de chômage indemnisé ».
    assert valides(1975, {2012: "chomage_indemnise", **non_indemnise(2013, 2015),
                          2018: "chomage_non_indemnise"}) == {
        2012: 4, 2013: 4, 2014: 0, 2015: 0, 2018: 0}
    # … et cinq pour l'assuré de 55 ans qui a vingt ans de cotisations : né en
    # janvier 1955, le 15 faute de jour dit, il part au 1er février 2017, et
    # reste au chômage jusque-là.
    senior = {2012: "chomage_indemnise", **non_indemnise(2013, 2017)}
    for avant in ({}, {1990: "chomage_non_indemnise"}):
        assert sum(valides(1955, {**avant, **senior}, age_liquidation=62)[a]
                   for a in range(2013, 2017)) == 16
        assert sum(valides(1965, {**avant, **senior}, age_liquidation=62)[a]
                   for a in range(2013, 2017)) == 4
    # Cinquante-cinq ans « à la date de cessation de l'indemnisation », ici le
    # 31 décembre 2012 : né en 1957, il les a ; né en 1958, non.
    assert sum(valides(1957, senior)[a] for a in range(2013, 2018)) == 20
    assert sum(valides(1958, senior)[a] for a in range(2013, 2018)) == 4
    # Qui reprend un travail « cesse alors de bénéficier des trimestres
    # assimilés » : il garde ceux d'avant.
    assert valides(1955, {2012: "chomage_indemnise", **non_indemnise(2013, 2014)}) == {
        2012: 4, 2013: 4, 2014: 4}


def _fin_de_droits(simulateur, naissance, depuis, emploi=(1987, 2011), indemnite="chomage_indemnise",
                   depart=64.0, second=(), mois=1):
    """Les trimestres de chaque année sans indemnité d'un relevé : au privé, puis une année indemnisée, puis
    `depuis`, ce que le relevé dit des trimestres de chaque année qui suit ; `second`, les années où un commerce
    double l'emploi."""
    prive, fin = "salarie_prive_non_cadre", emploi[1] + 1
    ligne = {"affiliation": prive, "revenu": 0.0}
    travail = {**ligne, "type_periode": "emploi", "trimestres": 4, "revenu": 15000.0}
    releve = [{**travail, "annee": an, "affiliation": statut} for an in range(emploi[0], fin)
              for statut in ([prive, "commercant"] if an in second else [prive])]
    releve.append({**ligne, "annee": fin, "type_periode": indemnite, "trimestres": 4})
    releve += [{**ligne, "annee": fin + rang, "type_periode": "chomage_non_indemnise",
                **({} if dit is None else {"trimestres": dit})} for rang, dit in enumerate(depuis, 1)]
    carriere = Carriere.depuis_releve(
        annee_naissance=naissance, mois_naissance=mois, sexe="H", jour_naissance=15,
        macro=simulateur.macro, age_liquidation=depart, releve=releve)
    return [ligne.trimestres_valides for ligne in carriere.lignes
            if ligne.type_periode == "chomage_non_indemnise"]


def test_les_trimestres_que_le_releve_porte_entrent_dans_la_limite(simulateur):
    """2013 est au relevé, avec ses trimestres ; la suite, à venir, n'en a pas : c'est la même période, qui
    suit la même indemnisation, et la même limite, un an, ou cinq à cinquante-cinq ans."""
    assert _fin_de_droits(simulateur, 1970, [4, None, None, None]) == [4, 0, 0, 0]
    assert _fin_de_droits(simulateur, 1970, [1, None, None, None]) == [1, 3, 0, 0]
    assert _fin_de_droits(simulateur, 1957, [4, *[None] * 5]) == [4, 4, 4, 4, 4, 0]


def test_le_chomage_ne_valide_plus_apres_l_age_du_taux_plein(simulateur):
    """« L'assuré dont l'âge est inférieur à celui prévu au 1° de l'article L. 351-8 » (R. 351-12, 4°, d) :
    soixante-sept ans, en janvier ou en juillet 2024, cent quatre-vingt-quinze jours et trois trimestres."""
    for mois, atteints in ((1, 0), (7, 3)):
        assert _fin_de_droits(simulateur, 1957, [None] * 5, emploi=(1995, 2020), depart=70.0,
                              mois=mois) == [4, 4, atteints, 0, 0]


def test_les_vingt_ans_de_cotisations_se_comptent_a_quatre_trimestres_par_an(simulateur):
    """« Au moins 20 années (80 trimestres) » : quinze ans d'emploi, dont dix à deux, n'en font que soixante."""
    assert _fin_de_droits(simulateur, 1957, [None] * 3, emploi=(1997, 2011),
                          second=range(2002, 2012)) == [4, 0, 0]
    assert _fin_de_droits(simulateur, 1957, [None] * 3, emploi=(1992, 2011)) == [4, 4, 4]


def test_la_preretraite_du_fne_est_une_indemnisation(simulateur):
    """Elle est l'une des allocations du c (R. 351-12, 4°) : le chômage sans indemnité qui la suit vaut jusqu'à
    cinq ans, et non la première période."""
    assert _fin_de_droits(simulateur, 1950, [None] * 3, emploi=(1970, 2007),
                          indemnite="preretraite_fne") == [4, 4, 4]


def test_l_activite_reprise_arrete_la_fin_de_droits(simulateur):
    """« Si l'assuré reprend une activité avant l'expiration de ces délais, il cesse alors de bénéficier des
    trimestres assimilés, et ce même si l'activité professionnelle retrouvée est insuffisante pour lui
    permettre de valider un trimestre » (circulaire Cnav n° 2017-1, fiche 3.3) : une activité cumulée ouverte
    en 2014, au 1er janvier, au 1er juillet, ou deux, dans un ordre ou dans l'autre ; ouverte en juillet 2012,
    pendant l'indemnisation, même si une maladie la coupe, et gardée ensuite, elle ne laisse rien. Celle qui
    s'arrête avec l'indemnisation, celle d'avant le chômage, qu'une dispense de cotisation coupe ou non, et le
    mandat d'un élu n'arrêtent rien."""
    def suite(*activites, statuts=("artisan", "commercant"), avant=None, **options):
        carriere = simulateur.carriere_parcours(
            annee_naissance=1957, sexe="H", age_liquidation=65, metiers=[
                Metier("salarie_prive_non_cadre", 30.0),
                *[Metier(statut, debut, niveau_salaire=0.05, cumul=True, age_fin=fin)
                  for statut, (debut, fin) in zip(statuts, activites)]],
            interruptions={**(avant or {}), 2012: "chomage_indemnise",
                           **{an: "chomage_non_indemnise" for an in range(2013, 2022)}}, **options)
        return [ligne.trimestres_valides for ligne in carriere.lignes
                if ligne.type_periode == "chomage_non_indemnise"][:5]

    assert suite((57.0, None)) == [4, 0, 0, 0, 0]
    assert suite((57.5, None)) == [4, 3, 0, 0, 0]
    assert suite((57.5, None), (57.25, 58.0)) == suite((57.25, 58.0), (57.5, None)) == [4, 1, 0, 0, 0]
    assert suite((55.5, None)) == [0, 0, 0, 0, 0]
    assert suite((53.5, None), avant={2010: "chomage_indemnise", 2011: "maladie"}) == [0, 0, 0, 0, 0]
    for sans_reprise in (suite((55.5, 56.0)), suite((50.0, None)), suite((57.0, None), statuts=["elu_local"]),
                         suite((50.0, None), dispenses={2014: "rsa", 2015: "rsa"})):
        assert sans_reprise == [4, 4, 4, 4, 4]


def test_un_temps_tres_partiel_ne_valide_pas_quatre_trimestres(simulateur):
    """Un trimestre s'acquiert par un montant cotisé, pas par le temps.

    150 fois le SMIC horaire depuis 2014, 200 avant. Le modèle validait quatre
    trimestres par année travaillée quelle que soit la rémunération.
    """
    trimestres = {}
    for niveau in (0.10, 0.20, 1.0):
        carriere = simulateur.carriere_simple(
            annee_naissance=1975, sexe="F",
            affiliation="salarie_prive_non_cadre", age_debut=22,
            age_liquidation=64, niveau_salaire=niveau, profil_carriere="plat",
        )
        trimestres[niveau] = facade.trimestres_actuels(carriere)
    assert trimestres[0.10] < trimestres[0.20] < trimestres[1.0]
    # Une carrière au salaire moyen valide bien quatre trimestres par an.
    assert trimestres[1.0] == 4 * 42


def test_un_depart_plus_tardif_ameliore_la_pension_notionnelle(simulateur):
    """Double effet : plus de cotisations, et un diviseur plus faible."""
    pensions = []
    for age in (60, 62, 64, 67):
        carriere = simulateur.carriere_simple(
            annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=22, age_liquidation=age,
        )
        pensions.append(
            simulateur.simuler(carriere).notionnel_retroactif.pension_annuelle
        )
    assert pensions == sorted(pensions)


def test_carriere_interrompue_perd_davantage_en_notionnel(simulateur):
    """Les périodes non cotisées n'ouvrent aucun droit : c'est le principe."""
    commun = dict(annee_naissance=1975, sexe="F",
                  affiliation="salarie_prive_non_cadre", age_debut=22,
                  age_liquidation=64)
    complete = simulateur.simuler(simulateur.carriere_simple(**commun))
    interrompue = simulateur.simuler(simulateur.carriere_simple(
        **commun, interruptions={annee: "education_enfant" for annee in range(2005, 2013)}
    ))
    assert (interrompue.notionnel_retroactif.pension_annuelle
            < complete.notionnel_retroactif.pension_annuelle)


def test_regime_special_a_depart_precoce_est_le_plus_touche(simulateur):
    """Le cas emblématique : quinze ans d'anticipation."""
    sncf = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1955, sexe="H", affiliation="agent_sncf_conduite",
        age_debut=20, age_liquidation=50,
    ))
    prive = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1955, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=62,
    ))
    assert sncf.notionnel_retroactif.ecart_age.ecart == pytest.approx(15.0)
    assert (sncf.variation("notionnel_retroactif")
            < prive.variation("notionnel_retroactif"))


def test_sans_cotisation_aucun_droit_notionnel(simulateur):
    """Suppression des minima : peu cotisé, peu de retraite, sans plancher."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64, niveau_salaire=0.3,
    )
    riche = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64, niveau_salaire=3.0,
    )
    faible = simulateur.simuler(carriere).notionnel_retroactif.pension_annuelle
    forte = simulateur.simuler(riche).notionnel_retroactif.pension_annuelle
    # Strictement proportionnel au salaire tant que le plafond n'est pas atteint :
    # aucun effet de seuil ne subsiste.
    assert forte > faible * 5


def test_capitalisation_reste_dans_un_compartiment_separe(simulateur):
    """Les droits RAFP ne rejoignent jamais le capital notionnel."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1980, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=25, age_liquidation=64, part_primes=0.20,
    )
    resultat = simulateur.simuler(carriere).notionnel_retroactif
    assert resultat.capital_capitalisation > 0
    assert resultat.rente_capitalisation_annuelle > 0
    assert resultat.rente_capitalisation_annuelle not in (resultat.pension_annuelle,)


# -- neutralisations ---------------------------------------------------------


def test_les_avantages_familiaux_ne_jouent_que_dans_le_systeme_actuel(simulateur):
    commun = dict(annee_naissance=1975, sexe="F",
                  affiliation="salarie_prive_non_cadre",
                  age_debut=22, age_liquidation=64)
    sans = simulateur.simuler(simulateur.carriere_simple(**commun, nombre_enfants=0))
    avec = simulateur.simuler(simulateur.carriere_simple(**commun, nombre_enfants=3))
    assert (avec.notionnel_retroactif.pension_annuelle
            == pytest.approx(sans.notionnel_retroactif.pension_annuelle))


def test_le_systeme_actuel_applique_ses_avantages_sans_condition(simulateur):
    """Le scénario 1 est le droit positif : ses minima s'appliquent toujours.

    Les drapeaux :class:`Neutralisations` décrivent ce que les scénarios
    notionnels RETIRENT. Les lire dans le scénario 1 amputait l'étalon de la
    majoration pour trois enfants, de la MDA et du minimum contributif —
    c'est-à-dire précisément de ce qui protège les carrières que le notionnel
    pénalise le plus, ce qui minorait l'écart mesuré.
    """
    commun = dict(annee_naissance=1975, sexe="F",
                  affiliation="salarie_prive_non_cadre",
                  age_debut=22, age_liquidation=64)
    sans = simulateur.simuler(
        simulateur.carriere_simple(**commun, nombre_enfants=0)
    ).actuel
    avec = simulateur.simuler(
        simulateur.carriere_simple(**commun, nombre_enfants=3)
    ).actuel

    # Majoration de 10 % pour trois enfants, et huit trimestres par enfant.
    assert avec.trimestres_valides == sans.trimestres_valides + 24
    assert avec.pension_annuelle > sans.pension_annuelle * 1.09

    # Les neutralisations ne doivent rien y changer : elles ne concernent que
    # les scénarios notionnels.
    neutralise = Simulateur(
        Parametres(neutralisations=Neutralisations(majoration_enfants=False))
    )
    autre = neutralise.simuler(
        neutralise.carriere_simple(**commun, nombre_enfants=3)
    ).actuel
    assert autre.pension_annuelle == pytest.approx(avec.pension_annuelle)


def test_a_salaire_egal_le_statut_est_compare_a_la_meme_grandeur(simulateur):
    """Un compte notionnel ne connaît que des euros cotisés.

    Les fiches publiques ne portent que la retenue de l'agent, les fiches
    privées le total salarié + employeur. Les comparer telles quelles faisait
    apparaître entre un fonctionnaire et un salarié de même rémunération un
    écart de 37 % qui ne traduisait aucune règle de retraite, mais un périmètre
    comptable.

    La `part_salariale` des fiches referme cet écart de périmètre : les deux
    scénarios comparent maintenant la même grandeur des deux côtés. Ce qui reste
    est réel — les taux salariaux ne sont pas identiques d'un régime à l'autre —
    et se compte en points, non en dizaines de points.
    """
    # Le profil est NOMMÉ, et plat : ce test isole le périmètre de cotisation,
    # ce qui suppose la même trajectoire de salaire des deux côtés. Le défaut la
    # choisit sur l'affiliation — profil de l'État contre profil des employés du
    # privé —, et comparerait alors deux carrières au lieu de deux barèmes.
    commun = dict(annee_naissance=1975, sexe="H", age_debut=22, age_liquidation=64,
                  profil_carriere="plat")

    def pension(affiliation, scenario):
        carriere = simulateur.carriere_simple(affiliation=affiliation, **commun)
        return getattr(simulateur.simuler(carriere), scenario).pension_annuelle

    public = pension("fonctionnaire_etat", "notionnel_retroactif")
    prive = pension("salarie_prive_non_cadre", "notionnel_retroactif")
    # Quelques points d'écart, là où le périmètre comptable en faisait 37.
    assert 0.90 < public / prive < 1.10


def test_l_ancienne_convention_egalise_les_statuts(simulateur):
    """`TOTALE_ALIGNEE` prête au public le taux du privé : les deux se rejoignent."""
    aligne = Simulateur(Parametres().avec(
        part_cotisation=PartCotisation.TOTALE_ALIGNEE
    ))
    # Profil nommé, et plat : ce que ce test veut voir se rejoindre est le
    # TAUX, et deux profils différents feraient diverger les deux carrières
    # avant même qu'on prélève.
    commun = dict(annee_naissance=1975, sexe="H", age_debut=22, age_liquidation=64,
                  profil_carriere="plat")
    pensions = [
        aligne.simuler(
            aligne.carriere_simple(affiliation=affiliation, **commun)
        ).notionnel_retroactif.pension_annuelle
        for affiliation in ("salarie_prive_non_cadre", "fonctionnaire_etat")
    ]
    assert pensions[1] == pytest.approx(pensions[0], rel=1e-9)


def test_l_ancienne_convention_d_alignement_reste_accessible():
    """`TOTALE_ALIGNEE` prête au public la part employeur du privé.

    C'est ce que le modèle faisait par défaut avant que la répartition
    salarié/employeur soit dans les fiches. Conservée comme contrefactuel, elle
    doit rester entre la part salariale seule et la contribution publique
    réelle, qui est bien plus lourde.
    """
    profil = dict(annee_naissance=1975, sexe="H", affiliation="fonctionnaire_etat",
                  age_debut=22, age_liquidation=64)

    def pension(part):
        sim = Simulateur(Parametres().avec(part_cotisation=part))
        return sim.simuler(
            sim.carriere_simple(**profil)
        ).notionnel_retroactif.pension_annuelle

    salariale = pension(PartCotisation.SALARIALE)
    alignee = pension(PartCotisation.TOTALE_ALIGNEE)
    totale = pension(PartCotisation.TOTALE)
    assert salariale < alignee < totale


# -- scénarios 4 et 5 : les cotisations employeur du public -------------------


def test_les_six_scenarios_sont_calcules(simulateur, salarie_moyen):
    comparaison = simulateur.simuler(salarie_moyen)
    for cle, _, _ in SCENARIOS_NOTIONNELS:
        assert getattr(comparaison, cle).pension_annuelle > 0, cle


def test_sans_employeur_les_quatre_scenarios_se_reduisent_a_deux(simulateur):
    """Un artisan paie tout : il n'y a pas de part patronale à ajouter.

    Un non-salarié relève pourtant souvent d'un régime partagé avec des
    salariés — un artisan cotise au régime général, dont la fiche porte la
    répartition 41/59 d'un salarié. Sans le drapeau `sans_employeur` du statut,
    les scénarios 4 et 5 lui prêteraient un employeur qu'il n'a pas.
    """
    for affiliation in ("artisan", "profession_liberale", "exploitant_agricole"):
        carriere = simulateur.carriere_simple(
            annee_naissance=1975, sexe="H", affiliation=affiliation,
            age_debut=27, age_liquidation=64,
        )
        comparaison = simulateur.simuler(carriere)
        assert (comparaison.notionnel_retroactif_employeur.pension_annuelle
                == pytest.approx(comparaison.notionnel_retroactif.pension_annuelle)), affiliation
        assert (comparaison.notionnel_prospectif_employeur.pension_annuelle
                == pytest.approx(comparaison.notionnel_prospectif.pension_annuelle)), affiliation
        assert not comparaison.contribution_employeur.a_un_employeur, affiliation


def test_les_auteurs_ne_portent_que_leur_part_salariale(simulateur):
    """Un auteur paie la part du salarié, et personne ne paie l'autre.

    Le cas inverse de l'artisan, et la même conséquence : aucune part
    patronale au compte. L'auteur relève du régime général, dont la fiche
    porte la répartition d'un salarié ; mais son diffuseur ne verse qu'une
    contribution de 1 %, toutes branches confondues (article L. 382-4 du code
    de la sécurité sociale). Sans le drapeau `part_salariale_seule`, les
    scénarios 4 et 5 lui prêtaient la part patronale d'un salarié — 54 % du
    compte du témoin, le 22 septembre 2026.
    """
    for affiliation in ("artiste_auteur", "ecrivain", "auteur_dramatique", "auteur_lyrique"):
        carriere = simulateur.carriere_simple(
            annee_naissance=1975, sexe="F", affiliation=affiliation,
            age_debut=27, age_liquidation=64,
        )
        comparaison = simulateur.simuler(carriere)
        assert (comparaison.notionnel_retroactif_employeur.pension_annuelle
                == pytest.approx(comparaison.notionnel_retroactif.pension_annuelle)), affiliation
        assert (comparaison.notionnel_prospectif_employeur.pension_annuelle
                == pytest.approx(comparaison.notionnel_prospectif.pension_annuelle)), affiliation
        assert not comparaison.contribution_employeur.a_un_employeur, affiliation


def test_le_prive_aussi_a_une_part_patronale(simulateur, salarie_moyen):
    """L'axe n'est pas public/privé : il est salarial/patronal, pour tous.

    La fiche du régime général porte le total ; sa `part_salariale` dit combien
    l'employeur y met. Les scénarios 4 et 5 doivent donc déplacer un salarié du
    privé, et pas seulement un fonctionnaire.
    """
    comparaison = simulateur.simuler(salarie_moyen)
    assert (comparaison.notionnel_retroactif_employeur.pension_annuelle
            > comparaison.notionnel_retroactif.pension_annuelle * 1.5)
    employeur = comparaison.contribution_employeur
    assert employeur.a_un_employeur
    # Aucune série publique n'intervient : la fiche porte la répartition.
    assert not employeur.concerne_un_regime_public
    assert 0.5 < employeur.part < 0.65


def test_le_scenario_4_est_le_2_avec_les_cotisations_employeur(simulateur):
    """82 % de contribution employeur portés au compte, cela se voit."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1975, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=23, age_liquidation=64, part_primes=0.20,
    )
    comparaison = simulateur.simuler(carriere)
    assert (comparaison.notionnel_retroactif_employeur.pension_annuelle
            > comparaison.notionnel_retroactif.pension_annuelle * 1.5)


def test_le_scenario_5_est_le_3_avec_les_cotisations_employeur(simulateur):
    """Les droits acquis sont ceux du scénario 3 ; seul le flux postérieur change.

    Le régime unique applique après la bascule un taux unique qui efface toute
    trace de l'employeur public : sans le traitement du taux unifié, ce scénario
    serait rigoureusement identique au scénario 3, et ne servirait à rien.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1990, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=23, age_liquidation=64, part_primes=0.20,
    )
    comparaison = simulateur.simuler(carriere)
    prospectif = comparaison.notionnel_prospectif
    avec_employeur = comparaison.notionnel_prospectif_employeur

    assert avec_employeur.pension_annuelle > prospectif.pension_annuelle * 1.2
    # Les droits figés à la bascule, eux, sont les mêmes des deux côtés.
    assert (avec_employeur.droits_acquis.capital
            == pytest.approx(prospectif.droits_acquis.capital))


def test_le_scenario_5_reste_inferieur_au_scenario_4(entiere):
    """Le 5 ne compte l'employeur qu'à partir de la bascule, le 4 depuis 1995.

    Sous le taux entier de l'État. Sous sa part « retraite seule », le défaut
    depuis le 24 septembre 2026, les deux se rejoignent à un demi-point près :
    ce que le 4 gagne à compter l'employeur plus tôt, il le perd à n'en porter
    au compte qu'un peu plus de la moitié.
    """
    carriere = entiere.carriere_simple(
        annee_naissance=1975, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=23, age_liquidation=64, part_primes=0.20,
    )
    comparaison = entiere.simuler(carriere)
    assert (comparaison.notionnel_prospectif_employeur.pension_annuelle
            < comparaison.notionnel_retroactif_employeur.pension_annuelle)


def test_le_regime_unique_herite_de_la_repartition_de_ses_pivots(simulateur):
    """Après la bascule, plus de fonction publique : un seul régime, un seul taux.

    Son taux est celui du statut pivot privé, et il en hérite la répartition.
    C'est elle, et non une contribution publique retrouvée décret par décret,
    qui sépare le scénario 5 du scénario 3 après la bascule.
    """
    fusionne = simulateur.regime_fusionne
    carriere = simulateur.carriere_simple(
        annee_naissance=1990, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=23, age_liquidation=64, part_primes=0.25,
    )
    comparaison = simulateur.simuler(carriere)

    salariale = next(c for c in comparaison.notionnel_prospectif.compte.cotisations
                     if c.annee == 2030)
    totale = next(c for c in comparaison.notionnel_prospectif_employeur.compte.cotisations
                  if c.annee == 2030)
    assert salariale.taux_effectif == pytest.approx(fusionne.taux_cotisation_salarie)
    assert totale.taux_effectif == pytest.approx(fusionne.taux_cotisation_retraite)
    assert totale.taux_effectif > salariale.taux_effectif


def test_le_repli_est_compte_quand_aucune_serie_n_existe(simulateur):
    """Aucun taux employeur SNCF avant 1992 : le modèle estime, et il le dit.

    La part patronale est alors celle d'un salarié du privé de la même année.
    C'est une estimation, pas une somme retrouvée : elle est comptée comme telle
    dans le décompte des années, et la fiabilité du scénario retombe.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1940, sexe="H", affiliation="agent_sncf_conduite",
        age_debut=20, age_liquidation=50,
    )
    comparaison = simulateur.simuler(carriere)
    employeur = comparaison.contribution_employeur
    assert set(employeur.annees_par_origine) == {"repli"}
    assert employeur.annees_trouvees == 0
    assert employeur.a_un_employeur
    assert (comparaison.notionnel_retroactif_employeur.fiabilite
            < comparaison.notionnel_retroactif.fiabilite)


def test_une_carriere_sncf_a_cheval_sur_1992_melange_les_deux(simulateur):
    """Le II de l'article 8 du décret de 1991 coupe cette carrière en deux.

    Elle était entièrement en repli tant que le dépôt n'avait pas lu ce texte.
    La moitié qui l'a quitté vaut 28,44 % de contribution employeur là où le
    repli lui prêtait l'effort d'un salarié du privé.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1955, sexe="H", affiliation="agent_sncf_conduite",
        age_debut=20, age_liquidation=50, jour_naissance=15,
    )
    employeur = simulateur.simuler(carriere).contribution_employeur
    assert set(employeur.annees_par_origine) == {"repli", "appelee"}
    # 1975-1991 estimées, 1992-2005 lues dans le décret : né le 15 janvier
    # 1955 — le jour déclaré, puisque les années en dépendent —, l'agent a
    # cinquante ans au 1er février 2005, et janvier 2005 compte.
    assert employeur.annees_par_origine["repli"] == 17
    assert employeur.annees_trouvees == 14


def test_la_part_employeur_est_decomposee(simulateur, entiere):
    """Agent + employeur = total, et l'employeur pèse le plus lourd.

    Sous le taux entier, l'origine de chaque année dit d'où vient le taux de
    l'État : implicite jusqu'en 2005, appelé ensuite. Sous sa part « retraite
    seule », le défaut, ces mêmes années la disent, et l'agent verse autant.
    """
    commun = dict(annee_naissance=1975, sexe="F", affiliation="fonctionnaire_etat",
                  age_debut=23, age_liquidation=64, part_primes=0.20)
    employeur = entiere.simuler(entiere.carriere_simple(**commun)).contribution_employeur
    assert employeur.concerne_un_regime_public
    assert employeur.agent + employeur.employeur == pytest.approx(employeur.total)
    assert 0.7 < employeur.part < 0.95
    # Carrière 1998-2038 : taux implicite jusqu'en 2005, appelé ensuite.
    assert set(employeur.annees_par_origine) == {"implicite", "appelee"}
    assert employeur.annees_par_origine["implicite"] == 8
    assert employeur.annees_repli == 0

    defaut = simulateur.simuler(simulateur.carriere_simple(**commun)).contribution_employeur
    assert defaut.agent + defaut.employeur == pytest.approx(defaut.total)
    assert defaut.agent == pytest.approx(employeur.agent)
    assert defaut.employeur < employeur.employeur
    assert 0.5 < defaut.part < employeur.part
    assert set(defaut.annees_par_origine) == {"retraite_seule"}
    assert (defaut.annees_par_origine["retraite_seule"]
            == sum(employeur.annees_par_origine.values()))
    assert defaut.annees_repli == 0


def test_les_scenarios_4_et_5_ne_qualifient_pas_la_fiabilite_d_ensemble(simulateur):
    """Un repli du scénario 4 ne doit pas dégrader l'étalon ni le scénario 2."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1955, sexe="H", affiliation="agent_sncf_conduite",
        age_debut=20, age_liquidation=50,
    )
    comparaison = simulateur.simuler(carriere)
    assert comparaison.fiabilite == min(
        comparaison.actuel.fiabilite,
        comparaison.notionnel_retroactif.fiabilite,
        comparaison.notionnel_prospectif.fiabilite,
    )
    assert (comparaison.notionnel_retroactif_employeur.fiabilite
            <= comparaison.notionnel_retroactif.fiabilite)


# -- la part « retraite seule » du taux de l'État ----------------------------


@pytest.fixture
def retraite_seule(request) -> Simulateur:
    return facade.simulateur_du_test(request, Parametres().avec(
        contribution_etat=ContributionEtat.RETRAITE_SEULE))


@pytest.fixture
def entiere(request) -> Simulateur:
    """Le taux de l'État porté entier : le défaut jusqu'au 24 septembre 2026."""
    return facade.simulateur_du_test(
        request, Parametres().avec(contribution_etat=ContributionEtat.ENTIERE))


def _part_employeur_etat(simulateur, annee, militaire=False):
    """Le taux employeur que le scénario 4 porte au compte d'un agent de l'État."""
    periode = next(iter(
        simulateur.catalogue["fonction_publique_etat"].de_l_annee(annee)))
    _, employeur, origine, fiabilite = simulateur.constructeur_employeur.taux_effectif(
        "fonction_publique_etat", periode, annee, militaire=militaire)
    return employeur, origine, fiabilite


def test_le_taux_de_l_etat_est_ramene_a_sa_part_retraite_par_defaut(simulateur):
    """Le défaut depuis le 24 septembre 2026 : ce qui n'est pas contributif se
    finance par l'impôt, non par le compte, et le compte d'un agent de l'État
    ne reçoit que ce que la Cour des comptes rattache à sa retraite."""
    assert Parametres().contribution_etat is ContributionEtat.RETRAITE_SEULE
    employeur, origine, _ = _part_employeur_etat(simulateur, 2025)
    assert employeur == pytest.approx(0.441)
    assert origine == "retraite_seule"


def test_le_taux_entier_reste_un_reglage(entiere):
    """Sous ``entiere``, le compte reçoit ce que l'État a versé, tel quel —
    pour un militaire, le taux des militaires : 126,07 % de la solde en 2025."""
    employeur, origine, _ = _part_employeur_etat(entiere, 2025)
    assert employeur == pytest.approx(0.7828)
    assert origine == "appelee"
    militaire, origine, fiabilite = _part_employeur_etat(entiere, 2025, militaire=True)
    assert militaire == pytest.approx(1.2607)
    assert origine == "appelee" and fiabilite is Fiabilite.CERTIFIEE
    # 2010 : le décret n° 2010-53, et non la fiche du Service des retraites.
    assert _part_employeur_etat(entiere, 2010, militaire=True)[0] == pytest.approx(1.0863)
    # Avant 2006, pas de taux propre : le taux implicite de tout l'État.
    assert (_part_employeur_etat(entiere, 2005, militaire=True)
            == _part_employeur_etat(entiere, 2005))


def test_la_part_retraite_seule_est_celle_de_la_cour_l_annee_mesuree(retraite_seule):
    """44,1 % pour un civil, 51,2 % pour un militaire : le tableau n° 15.

    C'est la seule année que la Cour des comptes a mesurée, et le compte y
    reçoit exactement ses deux taux, chacun pris sur le taux de sa population :
    78,28 % pour le civil, 126,07 % pour le militaire.
    """
    civil, origine, fiabilite = _part_employeur_etat(retraite_seule, 2025)
    militaire, _, _ = _part_employeur_etat(retraite_seule, 2025, militaire=True)
    assert civil == pytest.approx(0.441)
    assert militaire == pytest.approx(0.512)
    assert origine == "retraite_seule"
    assert fiabilite is Fiabilite.HAUTE


def test_les_autres_annees_recoivent_la_meme_proportion_supposee(retraite_seule):
    """Hors de 2025, la proportion est une hypothèse, et le résultat le dit.

    Le taux implicite d'avant 2006 comme le taux appelé ensuite, et la
    projection au-delà de 2026 : 56 % de ce que l'État a versé pour un civil.
    """
    proportion = 0.441 / 0.7828
    for annee, verse in ((2000, 0.492), (2006, 0.499), (2020, 0.7428),
                         (2026, 0.8228), (2040, 0.8228)):
        employeur, origine, fiabilite = _part_employeur_etat(retraite_seule, annee)
        assert employeur == pytest.approx(verse * proportion), annee
        assert origine == "retraite_seule", annee
        assert fiabilite is Fiabilite.ESTIMEE, annee


def test_le_militaire_recoit_la_meme_proportion_de_son_propre_taux(retraite_seule):
    """51,2 / 126,07 de ce que l'État verse pour ses militaires, chaque année.

    Son taux n'a pas bougé depuis 2013 : le compte y reçoit donc 51,2 % chaque
    année. Avant, la même proportion d'un taux plus bas — 40,6 % de la solde en
    2006. Avant 2006, il n'a pas de taux propre : il reçoit le taux implicite
    de tout l'État, dont sa part est prise sur le taux civil de 2025, 51,2 /
    78,28, ce qui garde le rapport que la Cour mesure entre les deux parts.
    """
    for annee in (2013, 2020, 2026, 2040):
        employeur, origine, _ = _part_employeur_etat(retraite_seule, annee, militaire=True)
        assert employeur == pytest.approx(0.512), annee
        assert origine == "retraite_seule"
    assert _part_employeur_etat(retraite_seule, 2006, militaire=True)[0] == pytest.approx(
        1.0 * 0.512 / 1.2607)
    assert _part_employeur_etat(retraite_seule, 2010, militaire=True)[0] == pytest.approx(
        1.0863 * 0.512 / 1.2607)
    assert _part_employeur_etat(retraite_seule, 2005, militaire=True)[0] == pytest.approx(
        0.594 * 0.512 / 0.7828)
    # Le civil ne bouge pas.
    assert _part_employeur_etat(retraite_seule, 2010)[0] == pytest.approx(
        0.6214 * 0.441 / 0.7828)


def test_la_part_retraite_seule_ne_touche_que_l_etat_et_la_part_patronale(
        entiere, retraite_seule):
    """Le privé, la CNRACL, le scénario 1 et la part salariale ne bougent pas.

    La CNRACL verse un taux de cotisation, pas un taux d'équilibre : la Cour ne
    le décompose pas, et le réglage ne le touche pas.
    """
    commun = dict(annee_naissance=1975, sexe="F", age_debut=23, age_liquidation=64)
    for affiliation in ("salarie_prive_non_cadre", "fonctionnaire_territorial_hospitalier"):
        avant = entiere.simuler(entiere.carriere_simple(
            affiliation=affiliation, **commun))
        apres = retraite_seule.simuler(retraite_seule.carriere_simple(
            affiliation=affiliation, **commun))
        for cle in ("actuel", *(cle for cle, _, _ in SCENARIOS_NOTIONNELS)):
            assert (getattr(apres, cle).pension_annuelle
                    == pytest.approx(getattr(avant, cle).pension_annuelle)), (affiliation, cle)

    avant = entiere.simuler(entiere.carriere_simple(
        affiliation="fonctionnaire_etat", **commun))
    apres = retraite_seule.simuler(retraite_seule.carriere_simple(
        affiliation="fonctionnaire_etat", **commun))
    for cle in ("actuel", "notionnel_retroactif", "notionnel_prospectif"):
        assert (getattr(apres, cle).pension_annuelle
                == pytest.approx(getattr(avant, cle).pension_annuelle)), cle
    for cle in ("notionnel_retroactif_employeur", "notionnel_liberal"):
        assert getattr(apres, cle).pension_annuelle < getattr(avant, cle).pension_annuelle, cle


def test_le_prelevement_du_droit_en_vigueur_ne_depend_pas_du_reglage(
        entiere, retraite_seule):
    """Le réglage change ce qui est PORTÉ AU COMPTE, non ce qui est PRÉLEVÉ.

    Le dénominateur du rapport de recettes de la page Coût — ce que le droit
    en vigueur prélève sur une carrière — se calcule sur le taux entier de
    l'État sous les deux réglages. Il a été calculé un moment sur la seule
    part « retraite » : la recette que la proposition garde des agents de
    l'État en était gonflée, et quatre tests de ``test_cout.py`` l'ont vu.
    """
    carriere = retraite_seule.carriere_simple(
        annee_naissance=1975, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=23, age_liquidation=64)

    def cotisations(constructeur):
        compte = constructeur.construire(
            carriere, annee_liquidation=carriere.annee_liquidation,
            annee_debut=carriere.premiere_annee)
        return {c.annee: c.cotisation for c in compte.cotisations}

    prelevees = cotisations(entiere.constructeur_prelevement)
    assert entiere.constructeur_prelevement is entiere.constructeur_employeur
    assert cotisations(retraite_seule.constructeur_prelevement) == pytest.approx(prelevees)
    portees = cotisations(retraite_seule.constructeur_employeur)
    assert sum(portees.values()) < 0.8 * sum(prelevees.values())


def test_avant_la_serie_de_l_etat_le_repli_ne_change_pas(entiere, retraite_seule):
    """Avant 1995, l'État n'a pas de série : le compte reçoit l'effort du privé.

    Cette estimation-là n'est pas un taux d'équilibre, et le réglage n'a rien
    à en retirer. Une carrière commencée en 1978 le montre : ses dix-sept
    premières années sont les mêmes sous les deux conventions.
    """
    commun = dict(annee_naissance=1955, sexe="H", affiliation="fonctionnaire_etat",
                  age_debut=23, age_liquidation=62)
    avant = entiere.simuler(entiere.carriere_simple(**commun))
    apres = retraite_seule.simuler(retraite_seule.carriere_simple(**commun))
    origines = apres.contribution_employeur.annees_par_origine
    assert set(origines) == {"repli", "retraite_seule"}
    assert origines["repli"] == avant.contribution_employeur.annees_repli == 17
    cotisations_avant = {c.annee: c for c in
                         avant.notionnel_retroactif_employeur.compte.cotisations}
    for cotisation in apres.notionnel_retroactif_employeur.compte.cotisations:
        if cotisation.annee < 1995:
            assert cotisation.cotisation == pytest.approx(
                cotisations_avant[cotisation.annee].cotisation), cotisation.annee


# -- scénario 6 : la proposition libérale --------------------------------------


def _carriere_modeste(simulateur, age_liquidation: float, **kwargs) -> Carriere:
    """Quatre dixièmes du salaire moyen, entré à 21 ans : sous le plancher,
    avec de la marge. Un demi-salaire moyen l'était à peine, et l'a franchi
    à 65 ans quand les lois de mortalité projetées ont été recalées sur
    l'INSEE : le diviseur a baissé, la pension notionnelle monté de 4 %."""
    return simulateur.carriere_simple(
        annee_naissance=1960, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=age_liquidation, niveau_salaire=0.4,
        **kwargs,
    )


def test_le_scenario_6_preleve_18_pour_cent_pour_tous_a_compter_de_la_bascule(simulateur):
    """Les taux réels avant la bascule, 18 % pour tous à compter d'elle.

    Une personne née en 1975 a cotisé sous le système actuel de 1996 à 2025 :
    ces années sont portées au compte telles qu'elles ont été prélevées, à
    l'euro près celles du scénario 4. De 2026 à son départ, un seul taux,
    salariale et patronale confondues, prélevé une fois sur la rémunération —
    le même pour le salarié et pour le fonctionnaire.
    """
    bascule = simulateur.parametres.annee_bascule
    for affiliation in ("salarie_prive_non_cadre", "fonctionnaire_etat"):
        comparaison = simulateur.simuler(simulateur.carriere_simple(
            annee_naissance=1975, sexe="F", affiliation=affiliation,
            age_debut=21, age_liquidation=64, niveau_salaire=0.5, jour_naissance=15,
        ))
        liberal = {c.annee: c for c in comparaison.notionnel_liberal.compte.cotisations}
        quatre = {c.annee: c for c in
                  comparaison.notionnel_retroactif_employeur.compte.cotisations}
        # La proposition la fait partir à 65 ans et non à 64 : son compte a
        # les années du scénario 4, et celle que l'âge légal ajoute. Née le
        # 15 janvier 1975 — le jour déclaré, puisque les années en dépendent —,
        # elle part au 1er février : l'année ajoutée est celle du départ, dont
        # janvier est travaillé.
        assert comparaison.depart_reporte
        assert set(quatre) <= set(liberal)
        assert set(liberal) - set(quatre) == {
            comparaison.carriere_de("notionnel_liberal").annee_liquidation}
        avant = [a for a in liberal if a < bascule and not liberal[a].nulle]
        apres = [a for a in liberal if a >= bascule and not liberal[a].nulle]
        assert avant and apres, affiliation
        for annee in avant:
            assert liberal[annee].cotisation == pytest.approx(quatre[annee].cotisation), (
                affiliation, annee)
        for annee in apres:
            assert liberal[annee].taux_effectif == pytest.approx(0.18), (affiliation, annee)
            assert liberal[annee].cotisation == pytest.approx(
                0.18 * liberal[annee].assiette_retenue)


def test_avant_la_bascule_le_scenario_6_est_le_scenario_4(simulateur):
    """Qui a liquidé avant la bascule n'a aucune année à 18 % : son compte est
    exactement celui du scénario 4, et seule la garantie peut l'en séparer."""
    comparaison = simulateur.simuler(_carriere_modeste(simulateur, 62))
    assert comparaison.carriere.annee_liquidation < simulateur.parametres.annee_bascule
    liberal = comparaison.notionnel_liberal
    employeur = comparaison.notionnel_retroactif_employeur
    assert liberal.capital_notionnel == pytest.approx(employeur.capital_notionnel)
    assert liberal.conversion.diviseur == employeur.conversion.diviseur
    assert liberal.ecart_age == employeur.ecart_age
    assert liberal.garantie_vieillesse is not None
    assert liberal.garantie_vieillesse.pension_contributive == pytest.approx(
        employeur.pension_annuelle
    )


def _forme_suedoise(plancher: float, ressources: float) -> float:
    """La décision 100 du programme, posée à la main : « Jusqu'à la moitié du
    plancher […], la pension est retirée en entier […] ; au-delà, de moitié
    seulement, et le complément s'éteint à une fois et demie le plancher »."""
    pivot = 0.5 * plancher
    if ressources <= pivot:
        return plancher - ressources
    return max(0.0, pivot - 0.5 * (ressources - pivot))


def test_la_garantie_reproduit_le_tableau_de_la_proposition(simulateur):
    """Les cinq lignes du tableau de la proposition, en euros de 2026, sous la
    garantie dégressive (décision 100 du programme, 9 novembre 2026).

    300 € et 300 € → 1 000 € ; 300 € et 1 500 € → 500 € ; 300 € et 5 000 € →
    500 € ; une personne seule à 300 € → 750 € : sous le pivot — 400 € à deux,
    525 € seul —, la pension est retirée en entier, comme avant, et 1 500 €
    dépassent la sortie de 1 200 €. Une ligne change, 900 € et 900 € : chacun
    est au-dessus du pivot et sous la sortie, et reçoit 400 − 0,5 × (900 − 400)
    = 150 €, soit 300 € à deux, là où la garantie différentielle ne servait
    rien. La garantie étant individualisée, un couple est deux personnes
    calculées séparément, chacune contre le plancher de 800 €.
    """
    carriere = _carriere_modeste(simulateur, 66)   # liquide en 2026 : coefficient 1
    assert carriere.annee_liquidation == 2026

    def aide(simulateur_, pension_mensuelle: float) -> float:
        garantie = simulateur_.scenario_liberal._garantie_vieillesse(
            carriere, pension_mensuelle * 12.0
        )
        assert garantie.coefficient_prix == pytest.approx(1.0)
        return garantie.complement / 12.0

    en_couple = Simulateur(Parametres(situation_foyer=SituationFoyer.COUPLE))
    assert aide(en_couple, 300) + aide(en_couple, 300) == pytest.approx(1000)
    assert aide(en_couple, 300) + aide(en_couple, 1500) == pytest.approx(500)
    assert aide(en_couple, 900) + aide(en_couple, 900) == pytest.approx(300)
    assert aide(en_couple, 300) + aide(en_couple, 5000) == pytest.approx(500)
    assert aide(simulateur, 300) == pytest.approx(750)


def test_la_garantie_n_est_servie_qu_a_partir_de_65_ans(simulateur):
    """Avant 65 ans on ne touche rien ; à 65 ans on touche, même parti plus tôt.

    C'est la règle de l'ASPA qu'elle remplace, et le modèle la sert désormais
    en entier : qui liquide à 62 ans perçoit sa seule pension contributive
    pendant trois ans, puis la garantie s'ouvre. Le complément est donc
    CALCULÉ dans les deux cas — il est dû —, et il n'entre dans la pension
    affichée que lorsqu'il est dû dès le départ.
    """
    avant = simulateur.simuler(_carriere_modeste(simulateur, 62)).notionnel_liberal
    garantie_avant = avant.garantie_vieillesse
    assert not garantie_avant.age_atteint
    assert not garantie_avant.servie_a_la_liquidation
    assert garantie_avant.differee and garantie_avant.servie
    assert garantie_avant.complement > 0.0
    # La pension affichée reste la contributive : à 62 ans, rien de plus.
    assert avant.pension_annuelle == pytest.approx(garantie_avant.pension_contributive)
    # Et l'ouverture est datée : l'année des 65 ans, pas celle du départ.
    assert garantie_avant.annee_ouverture == (
        simulateur.simuler(_carriere_modeste(simulateur, 62)).carriere.annee_naissance + 65
    )

    apres = simulateur.simuler(_carriere_modeste(simulateur, 65)).notionnel_liberal
    garantie = apres.garantie_vieillesse
    assert garantie.age_atteint and garantie.servie_a_la_liquidation
    assert not garantie.differee
    assert apres.pension_annuelle == pytest.approx(
        garantie.pension_contributive + garantie.complement
    )
    # Sa pension dépasse la moitié du plancher : la garantie n'en retire plus
    # que la moitié au-delà, et le total passe le plancher (décision 100).
    assert garantie.ressources > 0.5 * garantie.plancher_annuel
    assert garantie.complement == pytest.approx(
        _forme_suedoise(garantie.plancher_annuel, garantie.ressources))
    assert apres.pension_annuelle > garantie.plancher_annuel


def test_la_garantie_regarde_les_deux_etages_obligatoires(simulateur):
    """18 % de répartition et 5 % capitalisés : le plancher voit les deux.

    Une allocation sous condition de ressources les compte toutes, non leur
    origine. La rente du pilier obligatoire réduit donc le complément comme la
    pension du compte — en entier sous la moitié du plancher, de moitié
    au-delà (décision 100 du programme) — dès qu'elle existe, c'est-à-dire
    pour les carrières qui cotisent après la bascule.
    """
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1975, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=30, age_liquidation=67, niveau_salaire=0.45,
    ))
    liberal = comparaison.notionnel_liberal
    garantie = liberal.garantie_vieillesse
    assert liberal.capitalisation is not None
    assert garantie.rente_capitalisee == pytest.approx(
        liberal.capitalisation.rente_annuelle)
    assert garantie.rente_capitalisee > 0.0
    assert garantie.ressources == pytest.approx(
        garantie.pension_contributive + garantie.rente_capitalisee)
    if garantie.servie:
        assert garantie.complement == pytest.approx(
            _forme_suedoise(garantie.plancher_annuel, garantie.ressources))
        # Sans le pilier, le complément aurait été plus gros.
        assert garantie.complement < _forme_suedoise(
            garantie.plancher_annuel, garantie.pension_contributive)


def test_la_rente_du_pilier_ne_se_revalorise_pas_d_ici_l_ouverture(simulateur):
    """Partie à 62 ans, la retraitée n'a sa garantie qu'à 65 : d'ici là, la
    pension notionnelle suit la masse salariale, la rente du pilier ne suit rien.

    La rente est un contrat à taux technique nul, nominal et constant : le
    compte des flux du pilier la sert ainsi, et les prix seuls la déprécient
    en euros de la liquidation. La garantie la revalorisait jusqu'au 23
    septembre 2026 comme la pension, sur la masse salariale : elle lui prêtait
    des ressources que le contrat ne verse pas, et sous-estimait le complément.

    L'âge légal de 65 ans de la proposition la fait partir à 65 ans, où la
    garantie est due dès le départ : le cas se construit donc sans lui. La
    règle reste celle du moteur dès que l'âge légal est levé.
    """
    simulateur = Simulateur(Parametres(age_legal_liberal=None))
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1975, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=30, age_liquidation=62, niveau_salaire=0.45,
    ))
    garantie = comparaison.notionnel_liberal.garantie_vieillesse
    annee = comparaison.carriere.annee_liquidation
    assert not garantie.age_atteint and garantie.rente_capitalisee > 0.0
    erosion = simulateur.macro.coefficient_prix(garantie.annee_ouverture, annee)
    assert garantie.erosion_rente == pytest.approx(erosion)
    assert erosion < 1.0 < garantie.revalorisation_differee
    assert garantie.ressources_a_l_ouverture == pytest.approx(
        garantie.pension_contributive * garantie.revalorisation_differee
        + garantie.rente_capitalisee * erosion)
    assert garantie.complement == pytest.approx(
        _forme_suedoise(garantie.plancher_annuel, garantie.ressources_a_l_ouverture))


def test_le_plancher_suit_les_prix_depuis_2026(simulateur):
    """800 € et 250 € sont des euros de 2026 : une liquidation de 2025 les
    déflate par l'indice des prix, exactement comme l'ASPA entre deux ancres."""
    comparaison = simulateur.simuler(_carriere_modeste(simulateur, 65))
    garantie = comparaison.notionnel_liberal.garantie_vieillesse
    assert comparaison.carriere.annee_liquidation == 2025
    coefficient = simulateur.macro.coefficient_prix(2026, 2025)
    assert garantie.coefficient_prix == pytest.approx(coefficient)
    assert garantie.base_annuelle == pytest.approx(800 * 12 * coefficient)
    assert garantie.isolement_annuel == pytest.approx(250 * 12 * coefficient)


def test_une_grosse_pension_ne_recoit_aucune_garantie(simulateur):
    """Différentielle : au-dessus du plancher, rien — et le scénario 6 est un
    compte notionnel à taux unique, sans plus."""
    comparaison = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="salarie_prive_cadre",
        age_debut=23, age_liquidation=65, niveau_salaire=2.5,
    ))
    garantie = comparaison.notionnel_liberal.garantie_vieillesse
    assert garantie.age_atteint and not garantie.servie
    assert garantie.pension_contributive > garantie.plancher_annuel


# -- taux d'acquisition commun (paramètre, pas scénario) ----------------------


def test_le_taux_uniforme_ne_compte_pas_deux_fois_la_meme_tranche():
    """Régime général et Arrco découpent la même première tranche.

    Sous un taux unique, les additionner prélèverait deux fois sur les mêmes
    euros. Le compte d'un cadre ne doit donc pas dépasser ce que le taux
    prélève sur sa rémunération plafonnée.
    """
    simulateur = Simulateur(Parametres().avec(
        source_cotisations=SourceCotisations.TAUX_UNIFORME
    ))
    carriere = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_cadre",
        age_debut=23, age_liquidation=64,
    )
    compte = simulateur.simuler(carriere).notionnel_retroactif.compte
    taux = simulateur.parametres.taux_cotisation_uniforme
    for cotisation in compte.cotisations:
        if cotisation.nulle:
            continue
        assert cotisation.cotisation <= cotisation.revenu * taux + 1e-6, cotisation.annee


def test_le_taux_uniforme_par_defaut_est_l_effort_du_prive_en_2025():
    """Le taux uniforme par défaut dit ce qu'il est : l'effort contributif
    retraite d'un salarié du privé non cadre sous le plafond en 2025, salarié et
    employeur. Il est donc égal à ce que le compte d'un tel salarié porte cette
    année-là, part patronale comprise — et le dépôt écrivait 25,31 % quand le
    compte en portait 25,74."""
    simulateur = Simulateur(Parametres())
    carriere = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=23, age_liquidation=64, niveau_salaire=0.9,
    )
    compte = simulateur.simuler(carriere).notionnel_retroactif_employeur.compte
    annee = next(c for c in compte.cotisations if c.annee == 2025)
    assert annee.revenu < simulateur.macro.plafond_securite_sociale(2025)
    assert Parametres().taux_cotisation_uniforme == pytest.approx(
        annee.cotisation / annee.revenu, abs=5e-5)


def test_le_taux_uniforme_est_bien_le_taux_retenu():
    """Un salarié non cadre sous le plafond doit voir exactement le taux choisi."""
    simulateur = Simulateur(Parametres().avec(
        source_cotisations=SourceCotisations.TAUX_UNIFORME,
        taux_cotisation_uniforme=0.20,
    ))
    carriere = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=23, age_liquidation=64, niveau_salaire=0.9,
    )
    compte = simulateur.simuler(carriere).notionnel_retroactif.compte
    annee = next(c for c in compte.cotisations if c.annee == 2010)
    assert annee.cotisation == pytest.approx(annee.revenu * 0.20)


def test_le_compartiment_de_capitalisation_garde_ses_taux():
    """Le RAFP n'est pas un compte notionnel : le taux unique ne s'y applique pas."""
    reference = Simulateur(Parametres())
    uniforme = Simulateur(Parametres().avec(
        source_cotisations=SourceCotisations.TAUX_UNIFORME
    ))
    profil = dict(
        annee_naissance=1975, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=23, age_liquidation=64, part_primes=0.20,
    )
    attendu = reference.simuler(
        reference.carriere_simple(**profil)
    ).notionnel_retroactif.capital_capitalisation
    obtenu = uniforme.simuler(
        uniforme.carriere_simple(**profil)
    ).notionnel_retroactif.capital_capitalisation
    assert obtenu == pytest.approx(attendu)


def test_la_cascade_des_avantages_est_exactement_additive(simulateur):
    """Sous-total contributif + avantages = pension. Sinon la page ment."""
    for enfants, salaire, debut in ((0, 1.0, 22), (1, 1.0, 22), (3, 2.0, 22),
                                    (3, 0.4, 37), (4, 0.8, 25)):
        carriere = simulateur.carriere_simple(
            annee_naissance=1965, sexe="F",
            affiliation="salarie_prive_non_cadre", age_debut=debut,
            age_liquidation=62, niveau_salaire=salaire, nombre_enfants=enfants,
            profil_carriere="plat",
        )
        actuel = simulateur.simuler(carriere).actuel
        somme = actuel.total_contributif + sum(
            a.montant for a in actuel.avantages_appliques
        )
        assert somme == pytest.approx(actuel.pension_annuelle), (
            f"cascade non additive pour {enfants} enfants, salaire {salaire}"
        )


def test_sans_enfant_aucun_avantage_familial_n_est_cite(simulateur):
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=62,
    )
    actuel = simulateur.simuler(carriere).actuel
    codes = {a.code for a in actuel.avantages_appliques}
    assert "majoration_enfants" not in codes
    assert "majoration_duree_assurance" not in codes
    assert actuel.total_contributif == pytest.approx(actuel.pension_annuelle)


def test_les_regimes_speciaux_majorent_par_enfant_au_dela_de_trois(simulateur):
    """Leurs textes ajoutent un supplément par enfant, et le modèle l'ignorait.

    Le module servait 10 % à trois enfants comme à cinq dans tous les régimes
    spéciaux, et rien aux mineurs, à l'Opéra ni à la Comédie-Française. Lus le
    23 septembre 2026 : SNCF (décret n° 2008-639, article 16), RATP
    (n° 2008-637, article 25), IEG (statut national, annexe 3, article 21),
    CRPCEN (n° 90-1215, article 94), Opéra (n° 68-382, article 18),
    Comédie-Française (n° 68-960, article 16) : 10 % pour trois enfants, 5 %
    par enfant au-delà. Banque de France (n° 2007-262, annexe, article 35) :
    8,5 % puis 4,25 %. Mines (n° 46-2769, article 139) : « un dixième », sans
    supplément.
    """
    def taux(affiliation, enfants, annee_naissance=1960):
        resultat = simulateur.scenario_actuel.calculer(simulateur.carriere_simple(
            annee_naissance=annee_naissance, sexe="F", affiliation=affiliation,
            age_debut=22, age_liquidation=62, nombre_enfants=enfants))
        majoration = next(a for a in resultat.avantages_appliques
                          if a.code == "majoration_enfants")
        pensions = {p.regime: p.montant for p in resultat.pensions_par_regime}
        return {code: part / pensions[code] for code, part in majoration.par_regime}

    for affiliation, regime in (("agent_sncf", "sncf"), ("agent_ratp", "ratp"),
                                ("agent_ieg", "ieg"), ("clerc_de_notaire", "crpcen"),
                                ("personnel_opera", "opera_de_paris"),
                                ("personnel_comedie_francaise", "comedie_francaise")):
        assert taux(affiliation, 3)[regime] == pytest.approx(0.10), affiliation
        assert taux(affiliation, 5)[regime] == pytest.approx(0.20), affiliation
    assert taux("agent_banque_de_france", 3)["banque_de_france"] == pytest.approx(0.085)
    assert taux("agent_banque_de_france", 5)["banque_de_france"] == pytest.approx(0.17)
    assert taux("mineur", 5, annee_naissance=1950)["mines"] == pytest.approx(0.10)


def test_la_majoration_agirc_arrco_suit_la_periode_d_acquisition(simulateur):
    """Chaque point à son taux, celui de son année d'acquisition.

    Accord du 17 novembre 2017, article 94 : 10 à 30 % pour l'Arrco d'avant
    1999 quand le règlement de la caisse la prévoyait, 5 % pour l'Arrco de 1999
    à 2011, 8 à 24 % pour l'Agirc d'avant 2012, 10 % depuis. Le modèle servait
    10 % à tous les points.

    L'exemple du dépliant de la caisse (« Décrypter la majoration pour
    enfants », mars 2025) : Justine, non-cadre, trois enfants, point à
    1,4386 €. 900 points AGRR de 1979 à 1989 à 10 %, 1 260 points Arrco de 1999
    à 2011 à 5 %, 720 de 2012 à 2018 et 630 depuis 2019 à 10 % : 129,47 +
    90,63 + 103,58 + 90,63. Ses 828 points Capaves de 1989 à 1998 n'ont rien,
    cette caisse ne servant pas de majoration : le modèle, qui ne connaît pas
    la caisse, la présume — c'est la seule ligne de l'exemple qu'il ne peut pas
    rejouer, et il la sert au barème de l'accord.
    """
    table = simulateur.scenario_actuel.majorations_enfants_points
    point = 1.4386
    justine = [("arrco", 1985, 900), ("arrco", 2005, 1260),
               ("arrco", 2015, 720), ("agirc_arrco", 2022, 630)]
    montants = [round(points * table.taux(regime, annee, 3) * point, 2)
                for regime, annee, points in justine]
    assert montants == [129.47, 90.63, 103.58, 90.63]
    assert sum(montants) + 0.0 == pytest.approx(414.31)
    assert table.taux("arrco", 1993, 3) == 0.10       # la Capaves n'en servait pas
    # Le barème par enfant d'avant 2012 à l'Agirc, et d'avant 1999 à l'Arrco.
    assert [table.taux("agirc", 2005, n) for n in (2, 3, 4, 7, 9)] == [
        0.0, 0.08, 0.12, 0.24, 0.24]
    assert [table.taux("arrco", 1990, n) for n in (3, 5, 8)] == [0.10, 0.20, 0.30]

    # Dans le calcul : une non-cadre née en 1962, entrée à 22 ans, trois
    # enfants. Ses points Arrco de 1984 à 2018 se majorent en moyenne de 7,9 %,
    # ceux du régime unifié de 10 %, sa pension de base de 10 %.
    carriere = simulateur.carriere_simple(
        annee_naissance=1962, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64, nombre_enfants=3)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    majoration = next(a for a in resultat.avantages_appliques
                      if a.code == "majoration_enfants")
    pensions = {p.regime: p.montant for p in resultat.pensions_par_regime}
    taux = {code: part / pensions[code] for code, part in majoration.par_regime}
    assert taux["regime_general"] == pytest.approx(0.10)
    assert taux["agirc_arrco"] == pytest.approx(0.10)
    assert taux["arrco"] == pytest.approx(0.079, abs=0.0005)
    assert sum(part for _, part in majoration.par_regime) == pytest.approx(
        majoration.montant)


def test_les_exploitants_agricoles_ont_la_majoration_de_trois_enfants(simulateur):
    """« À compter du 1er juillet 1974 », la retraite des non-salariés
    agricoles est « augmentée d'une bonification d'un dixième » pour les
    parents de trois enfants (décret n° 55-753, article 37 ; D. 732-38 du code
    rural ; L. 351-12 depuis 2026). Aucune période de la fiche ne la déclarait :
    l'exploitante de trois enfants partie en 2024 n'en recevait rien."""
    def majoration(naissance, depart):
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="F", affiliation="exploitant_agricole",
            age_debut=20, age_liquidation=depart, nombre_enfants=3)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        pensions = {p.regime: p.montant for p in resultat.pensions_par_regime}
        majorations = [a for a in resultat.avantages_appliques
                       if a.code == "majoration_enfants"]
        parts = dict(majorations[0].par_regime) if majorations else {}
        return parts.get("msa_non_salaries", 0.0) / pensions["msa_non_salaries"]

    assert majoration(1960, 64) == pytest.approx(0.10)
    # Partie en 1973, avant la bonification : rien.
    assert majoration(1908, 65) == 0.0


def test_la_fonction_publique_majore_de_cinq_points_par_enfant_au_dela_de_trois():
    """10 % à trois enfants, puis 5 % par enfant supplémentaire.

    Le taux se lit sur la pension qu'il majore, celle du régime de la fonction
    publique. Le test le lisait sur le total des pensions, RAFP compris, que
    la majoration ne touche pas : le rapport ne valait deux qu'à condition que
    la part du RAFP ne bouge pas avec le nombre d'enfants — ce qu'elle fait dès
    que les bonifications portent la pension au-delà de 75 %.
    """
    simulateur = Simulateur(Parametres())
    taux = {}
    for enfants in (3, 5):
        carriere = simulateur.carriere_simple(
            annee_naissance=1965, sexe="F", affiliation="fonctionnaire_etat",
            age_debut=22, age_liquidation=62, nombre_enfants=enfants,
        )
        actuel = simulateur.simuler(carriere).actuel
        majoration = next(
            a for a in actuel.avantages_appliques if a.code == "majoration_enfants"
        )
        fonction_publique = next(
            p.montant for p in actuel.pensions_par_regime
            if p.type_calcul == "annuites")
        taux[enfants] = majoration.montant / fonction_publique
    assert taux[3] == pytest.approx(0.10)
    assert taux[5] == pytest.approx(0.20)


def test_la_surcote_suit_l_age_legal_de_la_generation():
    """Né en 1968, l'âge légal est 64 : partir à 64 ans ne surcote pas.

    Né en 1958, il est de 62 : les deux dernières années surcotent. Lire l'âge
    à l'année de liquidation donnait 64 ans à tout le monde depuis 2023.
    """
    simulateur = Simulateur(Parametres())
    taux = {}
    for naissance in (1958, 1968):
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H",
            affiliation="salarie_prive_non_cadre", age_debut=18,
            age_liquidation=64,
        )
        taux[naissance] = simulateur.simuler(carriere).actuel.taux_liquidation
    assert taux[1958] > 0.50  # surcote de huit trimestres
    assert taux[1968] == pytest.approx(0.50)  # aucun trimestre au-delà de l'âge légal


def test_le_minimum_contributif_est_ecrete_pour_les_grosses_pensions(simulateur):
    """Un cadre à carrière complète ne doit jamais toucher le minimum."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H", affiliation="salarie_prive_cadre",
        age_debut=22, age_liquidation=64, niveau_salaire=3.0,
    )
    assert simulateur.simuler(carriere).actuel.minimum_applique is False


def test_le_minimum_contributif_releve_les_petites_pensions(simulateur):
    """Une carrière courte au SMIC relève du minimum : c'est son objet.

    À condition d'être liquidée au taux plein : ici par l'âge, la génération
    1965 l'obtenant sans condition de durée à 67 ans.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=37, age_liquidation=67, niveau_salaire=0.4,
        profil_carriere="plat",
    )
    resultat = simulateur.simuler(carriere).actuel
    assert resultat.minimum_applique is True


def test_la_surcote_s_ajoute_au_minimum_comme_la_circulaire_le_calcule():
    """Les deux exemples de la circulaire Cnav 2018-04, point 3.4, rejoués.

    Depuis le 1er avril 2009, la surcote se calcule sur la pension AVANT
    qu'elle soit portée au minimum, et s'y ajoute (D. 351-2-1) : 621 € portés
    à un minimum majoré de 645,07 €, plus 2,5 % de 621 €, font 660,59 €.
    Jusqu'au 1er mars 2009, elle entrait dans la pension comparée au minimum :
    621 × 1,015 = 630,31 € < 633,61 €, portés à 633,61 €. Le modèle servait
    le minimum surcoté — 661,20 € et 643,11 € —, ce qu'aucune règle ne fait.

    Et le point 3.5 : la majoration pour enfants se calcule sur l'ensemble,
    10 % × (693,51 + 22,50) = 71,60 € pour une pension de 600 € surcotée de
    3,75 % et portée au minimum majoré de 2017.
    """
    servie = 621 * 1.025 + completer.complement_minimum(621, 645.07, 1.025, (2009, 10))
    assert servie == pytest.approx(660.59, abs=0.01)
    servie = 621 * 1.015 + completer.complement_minimum(621, 633.61, 1.015, (2008, 1))
    assert servie == pytest.approx(633.61, abs=0.01)
    # Au-dessus du minimum, rien n'est ajouté, quelle que soit la date.
    assert completer.complement_minimum(700, 645.07, 1.025, (2009, 10)) == 0.0
    assert completer.complement_minimum(630, 633.61, 1.015, (2008, 1)) == 0.0
    servie = 600 * 1.0375 + completer.complement_minimum(600, 693.51, 1.0375, (2017, 1))
    assert servie == pytest.approx(716.01, abs=0.01)
    assert 0.10 * servie == pytest.approx(71.60, abs=0.01)


def test_le_minimum_contributif_est_refuse_a_une_pension_decotee(simulateur):
    """L'article L. 351-10 réserve le minimum aux pensions au taux plein.

    La même carrière liquidée cinq ans plus tôt n'a ni la durée requise ni
    l'âge d'annulation de la décote : le droit ne la relève pas. Le modèle la
    relevait, et faisait ainsi garantir par le système actuel un départ que le
    droit sanctionne — sur le segment même où l'écart avec les comptes
    notionnels se mesure.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=37, age_liquidation=62, niveau_salaire=0.4,
        profil_carriere="plat",
    )
    resultat = simulateur.simuler(carriere).actuel
    assert resultat.trimestres_valides < resultat.trimestres_requis
    assert resultat.minimum_applique is False


def test_la_majoration_du_minimum_suit_la_seule_duree_cotisee(simulateur):
    """Deux durées proratisent le minimum, et ce ne sont pas les mêmes.

    Le montant de base suit la durée d'ASSURANCE acquise dans le régime, sa
    majoration la seule durée COTISÉE (D. 351-2-2). Deux carrières de même
    durée d'assurance, dont l'une est pour moitié du chômage indemnisé, ne
    reçoivent donc pas le même plancher.
    """
    commun = dict(
        annee_naissance=1965, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=42, age_liquidation=67, niveau_salaire=0.4,
        profil_carriere="plat",
    )
    entierement_cotisee = simulateur.simuler(
        simulateur.carriere_simple(**commun)
    ).actuel
    moitie_chomee = simulateur.simuler(simulateur.carriere_simple(
        interruptions={annee: "chomage_indemnise"
                       for annee in range(1965 + 42, 1965 + 54)},
        **commun,
    )).actuel

    # Même durée d'assurance — le chômage indemnisé valide ses trimestres.
    assert entierement_cotisee.trimestres_valides == moitie_chomee.trimestres_valides
    assert entierement_cotisee.minimum_applique
    assert moitie_chomee.minimum_applique
    minimum = {r.code: r.montant for r in entierement_cotisee.avantages_appliques}
    minimum_chome = {r.code: r.montant for r in moitie_chomee.avantages_appliques}
    assert (minimum["minimum_contributif"]
            > minimum_chome["minimum_contributif"])


# -- restitution -------------------------------------------------------------


def test_le_tableau_mentionne_l_ecart_d_age(simulateur, salarie_moyen):
    texte = simulateur.simuler(salarie_moyen).tableau()
    # La ligne ne nomme plus un mode : le dépôt en a quatre, et le défaut
    # n'est plus le cliquet.
    assert "Âge de référence :" in texte
    assert "anticipation" in texte


def test_dictionnaire_est_serialisable(simulateur, salarie_moyen):
    import json

    donnees = simulateur.simuler(salarie_moyen).dictionnaire()
    json.dumps(donnees, ensure_ascii=False)
    assert set(donnees["scenarios"]) == {
        "actuel", "notionnel_retroactif", "notionnel_prospectif",
        "notionnel_retroactif_employeur", "notionnel_prospectif_employeur",
        "notionnel_liberal",
    }
    # La garantie vieillesse n'existe que dans le scénario 6, et y est
    # toujours décrite, servie ou non.
    assert donnees["scenarios"]["notionnel_retroactif_employeur"]["garantie_vieillesse"] is None
    garantie = donnees["scenarios"]["notionnel_liberal"]["garantie_vieillesse"]
    assert garantie["situation"] == "seul"
    assert garantie["plancher_annuel"] == pytest.approx(
        garantie["base_annuelle"] + garantie["isolement_annuel"]
    )
    assert donnees["unite"]["euros_constants_de"] == 2026


def test_euros_constants_rendent_les_generations_comparables(simulateur):
    """Deux liquidations éloignées doivent être ramenées à la même unité."""
    ancienne = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1940, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=62,
    ))
    recente = simulateur.simuler(simulateur.carriere_simple(
        annee_naissance=1990, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=62,
    ))
    assert ancienne.coefficient_euros_constants > 1.0   # euros de 2002 -> 2026
    assert recente.coefficient_euros_constants < 1.0    # euros de 2052 -> 2026


def test_l_ecart_entre_regles_d_indexation_croit_avec_l_anciennete_de_la_carriere():
    """L'effet du mélange réel/nominal se concentre sur les décennies inflationnistes.

    Pour une carrière liquidée dans les années 2010, l'essentiel du capital a
    été constitué après 1990, période où les deux règles se rejoignent : l'écart
    reste modeste. Pour une carrière des années 1950-1980, il devient massif.
    C'est pourquoi le choix de la règle pèse surtout sur le scénario rétroactif
    appliqué aux générations anciennes.
    """
    litteral = Simulateur(
        Parametres(mode_indexation=ModeIndexation.TRIPLE_LOCK_INVERSE)
    )
    nominal = Simulateur(Parametres(
        mode_indexation=ModeIndexation.TRIPLE_LOCK_INVERSE_NOMINAL
    ))

    def rapport(annee_naissance: int) -> float:
        commun = dict(annee_naissance=annee_naissance, sexe="H",
                      affiliation="salarie_prive_non_cadre",
                      age_debut=20, age_liquidation=62)
        a = litteral.simuler(litteral.carriere_simple(**commun))
        b = nominal.simuler(nominal.carriere_simple(**commun))
        return (b.notionnel_retroactif.pension_annuelle
                / a.notionnel_retroactif.pension_annuelle)

    ancienne = rapport(1925)   # carrière 1945-1986
    recente = rapport(1970)    # carrière 1990-2031
    assert ancienne > recente > 1.0


# -- régimes en points -------------------------------------------------------


def test_les_complementaires_sont_calculees_en_points(simulateur, salarie_moyen):
    """La retraite complémentaire ne passe plus par un rendement estimé.

    Depuis l'intégration des valeurs d'achat et de service du point, la pension
    Arrco est le produit de points réellement acquis par la valeur de service
    de l'année de liquidation. Le libellé le dit, et c'est ce libellé qui
    distingue les deux modes de calcul.
    """
    pensions = {p.regime: p for p in simulateur.simuler(salarie_moyen).actuel.pensions_par_regime}
    assert "arrco" in pensions
    assert "points × valeur de service" in pensions["arrco"].detail
    assert pensions["arrco"].montant > 0


def test_les_points_d_un_regime_fusionne_sont_convertis(simulateur):
    """Un régime fermé ne sert plus ses points : son successeur les sert.

    Et il les sert au coefficient que l'accord de fusion a fixé, non au rapport
    de deux valeurs de service prises où les séries s'arrêtent. L'accord national
    interprofessionnel du 17 novembre 2017 convertit les points Arrco UN POUR UN
    et les points Agirc au rapport des valeurs de service AU 31 DÉCEMBRE 2018,
    soit 0,4378 ÷ 1,2588 = 0,347791548 — celui qui figure sur les relevés de
    carrière, et que le calculateur public de la caisse applique.

    Ce test opposait auparavant le rapport `arrco(2018) / agirc_arrco(2019)`,
    qui vaut 0,990 : la valeur du régime unifié y était prise au 31 décembre
    2019, après la revalorisation de novembre, quand la conversion s'opère au
    1er janvier. Un pour cent de moins sur tous les points d'avant 2019.
    """
    valeurs = simulateur.scenario_actuel.valeurs_point
    scenario = simulateur.scenario_actuel
    derniere_arrco = valeurs.derniere_annee_servie("arrco")
    assert derniere_arrco == 2018

    avant, _ = valeurs.service("arrco", derniere_arrco)
    apres, _ = liquider.valeur_du_point(scenario, "arrco", 2022)
    assert apres > avant, "les points Arrco n'ont pas suivi la fusion de 2019"

    service_2022, _ = valeurs.service("agirc_arrco", 2022)
    assert apres == pytest.approx(service_2022), "un point Arrco vaut un point Agirc-Arrco"

    # Le coefficient ne se recopie pas : c'est le rapport des valeurs de
    # service au 31 décembre 2018. Cette ligne portait 0,347798289, qui n'est
    # pas ce rapport — voir l'action 99 et
    # test_les_coefficients_de_fusion_se_recalculent_depuis_les_valeurs_de_point.
    service_agirc_2018, _ = valeurs.service("agirc", 2018)
    service_arrco_2018, _ = valeurs.service("arrco", 2018)
    agirc, _ = liquider.valeur_du_point(scenario, "agirc", 2022)
    assert agirc / service_2022 == pytest.approx(
        service_agirc_2018 / service_arrco_2018, rel=1e-6)


def test_un_regime_ferme_ne_vaut_jamais_plus_que_son_successeur(simulateur):
    """Une conversion aux fusions préserve les droits : elle ne les multiplie pas.

    Ce test attrape d'un coup les trois défauts de la chaîne de succession, tous
    dus à une date de reprise mal choisie : le point UNIRS valorisé quinze fois
    trop cher pour toute liquidation postérieure à 1998, les points IPACTE et
    IGRANTE cinquante-quatre fois trop chers au-delà de 2022, et le pour cent
    perdu à la fusion de 2019 parce que la valeur du régime unifié était prise au
    31 décembre et non au 1er janvier.
    """
    scenario = simulateur.scenario_actuel
    chaines = (
        ("unirs", "arrco"), ("ipacte", "ircantec"), ("igrante", "ircantec"),
        ("agirc", "agirc_arrco"), ("arrco", "agirc_arrco"),
    )
    for code, successeur in chaines:
        reprise = scenario.conversions_points.fusion(code, successeur)
        assert reprise is not None, f"aucun coefficient déclaré : {code} -> {successeur}"
        assert 0 < reprise.coefficient <= 1.0, (code, reprise.coefficient)
        # La comparaison n'a de sens qu'à compter de la reprise : avant elle, le
        # successeur n'existe pas et sa « valeur » n'est qu'un repli sur les prix.
        for annee in range(reprise.annee_effet, 2061):
            valeur = liquider.valeur_du_point(scenario, code, annee)
            reference = liquider.valeur_du_point(scenario, successeur, annee)
            if valeur is None or reference is None:
                continue
            assert valeur[0] <= reference[0] * 1.001, (code, annee, valeur[0], reference[0])


def test_le_rendement_du_point_ne_saute_pas_d_une_annee_sur_l_autre(simulateur):
    """Cent euros cotisés une année ou la suivante donnent des pensions voisines.

    Une rupture signale un changement d'ÉCHELLE que le moteur n'a pas traité.
    C'était le cas de l'Arrco en 1999 : les valeurs d'avant sont celles de
    l'UNIRS, celles d'après celles du régime unifié, et le moteur accumulait des
    points dans la première unité pour les liquider dans la seconde. Cent euros
    cotisés en 1998 produisaient 30,31 € de pension annuelle, les mêmes cent
    euros de 1999 n'en produisaient que 11,15 — un facteur 2,7 en une année,
    pour une unification qui, par construction, ne changeait aucun droit.
    """
    scenario = simulateur.scenario_actuel
    liquidation = 2029
    # La borne est large à dessein : elle vise les changements d'UNITÉ, qui se
    # comptent en facteurs, et non les mouvements de barème, qui peuvent être
    # brusques sans être faux — le taux d'appel de l'Ircantec passe de 0,60 à
    # 0,80 en 1983, et c'est le droit.
    for code in ("arrco", "agirc", "ircantec"):
        valeur_service = liquider.valeur_du_point(scenario, code, liquidation)
        assert valeur_service is not None
        precedent = None
        for annee in range(1962, 2019):
            achat = scenario.valeurs_point.achat(code, annee)
            if achat is None:
                continue
            reference, appel, _ = achat
            echelle, _ = scenario.conversions_points.echelle(code, annee, liquidation)
            rendu = 100.0 / (appel * reference) * echelle * valeur_service[0]
            if precedent is not None:
                assert 0.5 < rendu / precedent < 2.0, (code, annee, precedent, rendu)
            precedent = rendu


def test_la_duree_de_proratisation_n_est_pas_la_duree_requise(simulateur):
    """Article R. 351-6 : deux durées, et elles ne montent pas ensemble.

    La loi du 22 juillet 1993 fait passer la durée REQUISE de 150 à 160
    trimestres pour les générations 1934-1943. Elle ne touche à la durée
    maximale prise en compte par la PRORATISATION que pour les générations
    1944-1948, et de deux trimestres par génération.

    Le modèle n'en avait qu'une, et divisait donc par 160 la carrière d'un
    assuré né en 1945 auquel le droit oppose 154.
    """
    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["regime_general"].a_la_date("2010-01-01")
    assert periode.duree_requise_par_generation

    attendu = {1940: 150, 1943: 150, 1944: 152, 1945: 154,
               1946: 156, 1947: 158, 1948: 160}
    for generation, trimestres in attendu.items():
        carriere = simulateur.carriere_simple(
            annee_naissance=generation, sexe="H",
            affiliation="salarie_prive_non_cadre", age_debut=25, age_liquidation=62,
        )
        requis, _ = ouvrir.duree_requise(scenario, periode, carriere)
        proratisation, _ = liquider.duree_proratisation(scenario, periode, carriere, requis)
        assert proratisation == trimestres, generation
        assert proratisation <= requis, generation

    # À compter de 1949 il n'y a plus deux paramètres : la table s'arrête, et
    # c'est la durée requise qui répond. La prolonger en escalier rendrait
    # l'erreur dans l'autre sens — 160 trimestres à qui en doit 172.
    for generation in (1949, 1955, 1965, 1975):
        carriere = simulateur.carriere_simple(
            annee_naissance=generation, sexe="H",
            affiliation="salarie_prive_non_cadre", age_debut=25, age_liquidation=62,
        )
        requis, _ = ouvrir.duree_requise(scenario, periode, carriere)
        proratisation, _ = liquider.duree_proratisation(scenario, periode, carriere, requis)
        assert proratisation == requis, generation


def test_la_proratisation_ne_penalise_pas_une_carriere_qui_atteint_sa_duree(simulateur):
    """Le cas qui a révélé le défaut : né en 1945, 156 trimestres, parti en 2007.

    Le droit lui oppose 160 trimestres pour le taux — il est décoté de quatre —
    mais 154 pour la proratisation : son coefficient vaut 1. Le modèle divisait
    par 160 et lui retirait 2,5 % de pension de base en plus de la décote.
    """
    lignes = [
        AnneeCarriere(annee=annee, revenu=25000.0,
                      affiliation="salarie_prive_non_cadre", trimestres_valides=4)
        for annee in range(1968, 2007)
    ]
    carriere = Carriere(annee_naissance=1945, sexe="H", lignes=lignes,
                        age_liquidation=62.0)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.trimestres_valides == 156
    base = next(p for p in resultat.pensions_par_regime
                if p.regime == "regime_general")
    assert "154/154" in base.detail, base.detail


def test_les_trimestres_de_decote_sont_des_entiers(simulateur):
    """Article R. 351-27 : le nombre de trimestres est arrondi à l'entier supérieur.

    Les âges d'annulation de la décote des générations 1951 à 1954 valent 65,33,
    65,75, 66,17 et 66,58 ans. Sans arrondi, on opposait 13,32 trimestres à un
    assuré né en 1951 parti à 62 ans, quand le droit lui en oppose 14 : un taux
    de 40,01 % au lieu de 39,50 %.
    """
    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["regime_general"].a_la_date("2015-01-01")
    arrondis = 0
    for generation in range(1945, 1976):
        for age_depart in (60.0, 61.0, 62.0, 63.0, 64.0, 65.0):
            carriere = simulateur.carriere_simple(
                annee_naissance=generation, sexe="H",
                affiliation="salarie_prive_non_cadre",
                age_debut=30, age_liquidation=age_depart,
            )
            _, age_annulation, _ = liquider.decote_opposable(scenario,
                periode, carriere, carriere.annee_liquidation
            )
            actuels = facade.trimestres_actuels(carriere)
            retenus = liquider.trimestres_de_decote(scenario,
                periode, carriere, actuels, 168, age_depart,
                age_annulation,
            )
            assert retenus == int(retenus), (generation, age_depart, retenus)
            # Et arrondis À L'ENTIER SUPÉRIEUR, recalculés ici : un arrondi à
            # l'entier inférieur, ou au plus proche, passait le test
            # d'intégrité seul jusqu'au 23 septembre 2026.
            par_age = math.ceil(round((age_annulation - age_depart) * 4, 6))
            par_duree = max(0, 168 - actuels)
            attendu = max(0, min(par_age, par_duree))
            if periode.decote_trimestres_maximum is not None:
                attendu = min(attendu, periode.decote_trimestres_maximum)
            assert retenus == attendu, (generation, age_depart, retenus, attendu)
            brut = (age_annulation - age_depart) * 4
            if abs(brut - round(brut)) > 1e-6 and 0 < par_age < par_duree:
                arrondis += 1
    # La grille passe bien par l'arrondi : des âges d'annulation qui ne tombent
    # pas sur un trimestre entier, et que la durée ne couvre pas.
    assert arrondis > 0


def test_les_neutralisations_ne_commandent_rien(simulateur):
    """Elles DÉCLARENT ce que les scénarios notionnels retirent, sans le piloter.

    La suppression n'est pas une option qu'on active : elle est la conséquence
    mécanique de la règle d'accumulation. Ce test fige la propriété, pour qu'on
    ne redonne pas à ces drapeaux un pouvoir qu'ils n'ont pas — et pour que la
    documentation cesse de le laisser croire.
    """
    carriere = dict(
        annee_naissance=1975, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64, niveau_salaire=0.45, nombre_enfants=3,
    )
    tous_actifs = Simulateur(Parametres()).simuler(
        Simulateur(Parametres()).carriere_simple(**carriere)
    )
    aucun = Simulateur(
        Parametres(neutralisations=Neutralisations(
            minimum_contributif=False, majoration_enfants=False,
            majoration_duree_assurance=False, minimum_vieillesse_aspa=False,
        ))
    )
    resultat = aucun.simuler(aucun.carriere_simple(**carriere))
    for cle, _, _ in SCENARIOS_NOTIONNELS:
        assert (getattr(resultat, cle).pension_annuelle
                == pytest.approx(getattr(tous_actifs, cle).pension_annuelle))
    assert resultat.actuel.pension_annuelle == pytest.approx(
        tous_actifs.actuel.pension_annuelle
    )


def test_rendement_instantane_reproduit_le_repere_publie(simulateur):
    """Agirc-Arrco 2025 : le régime publie un rendement de 5,61 %.

    C'est le seul chiffre que la caisse communique directement, et il enchaîne
    les trois grandeurs du fichier. S'il tombe juste, elles sont cohérentes.
    """
    valeurs = simulateur.scenario_actuel.valeurs_point
    reference, taux_appel, _ = valeurs.achat("agirc_arrco", 2025)
    service, _ = valeurs.service("agirc_arrco", 2025)
    assert service / (reference * taux_appel) == pytest.approx(0.0561, abs=0.0002)


def test_un_regime_sans_valeur_de_point_garde_le_rendement(simulateur):
    """La bascule est régime par régime, pas globale.

    La part proportionnelle de la MSA n'a pas de prix d'achat du point dans le
    dépôt : elle doit continuer d'être calculée au rendement instantané, sans
    que rien ne casse. Le régime de base des libéraux tenait ce rôle jusqu'à ce
    que ses deux façons d'acquérir des points soient toutes deux paramétrées —
    cent points par trimestre validé avant 2004, un barème en points depuis —
    et il ne passe donc plus par le rendement. Depuis le 20 novembre 2026, les
    années 1981 à 1989 ont les points du barème au revenu cadastral (décret
    n° 80-808) : le rendement ne sert plus que les années d'avant 1981, que
    l'exploitante née en 1950 a de 1975 à 1980.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1950, sexe="F", affiliation="exploitant_agricole",
        age_debut=25, age_liquidation=64,
    )
    pensions = {p.regime: p for p in simulateur.simuler(carriere).actuel.pensions_par_regime}
    assert "msa_non_salaries" in pensions
    assert "rendement" in pensions["msa_non_salaries"].detail
    assert pensions["msa_non_salaries"].montant > 0


def test_le_prix_du_point_n_est_pas_prolonge_au_dela_du_publie(simulateur):
    """Un barème inconnu ne doit pas être supposé gelé.

    Prolonger le dernier prix d'achat connu ferait acheter les points trop bon
    marché et gonflerait la pension sans que rien ne le signale. Ces années
    retombent sur le rendement instantané, qui, lui, s'annonce approximatif, ou
    sur le prolongement qu'un texte écrit (le test suivant) — jamais sur le
    dernier prix recopié.
    """
    valeurs = simulateur.scenario_actuel.valeurs_point
    assert valeurs.achat("agirc", 2018) is not None
    assert valeurs.achat("agirc", 2019) is None, "barème Agirc prolongé après sa fermeture"
    assert valeurs.achat_prolonge("agirc", 2019, simulateur.scenario_actuel.macro) is None
    assert valeurs.achat("rafp", 2005) is not None


def test_le_prix_d_achat_agirc_arrco_suit_le_salaire_moyen_au_dela_du_bareme(simulateur):
    """La valeur d'achat de l'Agirc-Arrco « évolue au premier janvier de chaque
    année [...] comme le salaire annuel moyen des ressortissants du régime tel
    qu'estimé pour l'exercice précédent » (accord du 5 octobre 2023, article
    5.1), et l'accord du 17 novembre 2017 la détermine « en fonction du taux
    d'évolution du salaire moyen des ressortissants du régime » (article 28).

    Au-delà du dernier barème, le moteur gardait le rendement de 2026 : le prix
    d'achat suivait les prix, et la complémentaire d'une carrière à trente ans
    du départ ressortait de 9 % au-dessus de « Mon estimation retraite », dont
    la retraite de base concordait à l'euro (action 142). Le dernier prix publié
    suit désormais le salaire moyen du modèle, avec un an de retard, au même
    taux d'appel. Dès 2038, il suit, comme la valeur de service, le salaire
    moyen moins 0,86 point : la convention du COR (rapport de juin 2026,
    encadré « Le pilotage de l'Agirc-Arrco »), que ``conventions_points``
    porte ; la valeur de service suit le salaire moyen moins 1,16 point de
    2027 à 2037, sur l'année en cours. Ces conventions ne valent que pour la
    page Coût (``Parametres.conventions_cor``) : le simulateur individuel
    garde le salaire moyen pour le prix d'achat, et les prix pour la valeur de
    service, comme « Mon estimation retraite ».
    """
    individuel = simulateur.scenario_actuel
    assert not individuel.valeurs_point.regimes_convenus("valeur_service")
    reference_individuelle = individuel.valeurs_point.achat("agirc_arrco", 2026)[0]
    prolonge_individuel = individuel.valeurs_point.achat_prolonge(
        "agirc_arrco", 2046, individuel.macro)[0]
    assert prolonge_individuel == pytest.approx(
        reference_individuelle * individuel.macro.coefficient_salaire_moyen(2025, 2045),
        rel=1e-12)
    scenario = simulateur.pour_la_projection().scenario_actuel
    macro, valeurs = scenario.macro, scenario.valeurs_point
    derniere = max(a for a in range(2019, 2101)
                   if valeurs.achat("agirc_arrco", a) is not None)
    reference, appel, _ = valeurs.achat("agirc_arrco", derniere)

    def convenu(depuis: int, jusqu_a: int, retard: int, ecarts) -> float:
        coefficient = 1.0
        for annee in range(depuis + 1, jusqu_a + 1):
            ecart = next((e for debut, e in ecarts if annee >= debut), 0.0)
            coefficient *= (macro.coefficient_salaire_moyen(annee - retard - 1,
                                                            annee - retard) + ecart)
        return coefficient

    for annee in (derniere + 1, derniere + 4, derniere + 20):
        assert valeurs.achat("agirc_arrco", annee) is None
        prolonge, taux, fiabilite = valeurs.achat_prolonge("agirc_arrco", annee, macro)
        assert taux == appel
        attendu = convenu(derniere, annee, 1, ((2038, -0.0086),))
        if annee < 2038:
            assert attendu == pytest.approx(
                macro.coefficient_salaire_moyen(derniere - 1, annee - 1), rel=1e-12)
        assert prolonge == pytest.approx(reference * attendu, rel=1e-12)
        # Plus cher que par les prix, puisque le salaire moyen les devance.
        assert prolonge > reference * macro.coefficient_prix(derniere, annee)
        assert fiabilite == Fiabilite.MOYENNE
    # L'Ircantec n'est pas prolongé : son plan quadriennal revalorise le
    # salaire de référence comme les pensions (test suivant).
    assert valeurs.achat_prolonge("ircantec", derniere + 4, macro) is None
    # La valeur de service d'une liquidation de décembre suit la convention.
    from retraite_notionnelle.calendrier import DateMois

    servie = valeurs.derniere_annee_servie("agirc_arrco")
    base = valeurs.service("agirc_arrco", servie)[0]
    for annee in (2030, 2045):
        valeur, _ = liquider.valeur_du_point(scenario, "agirc_arrco", DateMois(annee, 12))
        assert valeur == pytest.approx(
            base * convenu(servie, annee, 0, ((2038, -0.0086), (2027, -0.0116))),
            rel=1e-12)


def test_l_ircantec_prolonge_le_rendement_de_son_dernier_bareme(simulateur):
    """Depuis 2018, la valeur de service, le salaire de référence et le
    rendement réel de l'Ircantec « sont fixés [...] en application de la règle
    d'évolution arrêtée dans le cadre du plan quadriennal » (arrêté du 30
    décembre 1970, article 9 bis), et ce plan les revalorise tous deux comme
    les pensions, sur l'inflation, à rendement réel constant (fiche
    ``ircantec_valeurs_point``). Au-delà du dernier barème, le moteur convertit
    donc les cotisations au rendement de ce barème, à son taux d'appel : un
    barème nouveau qui laisserait la ligne de prolongation en place servirait
    aux années suivantes le rendement d'un barème périmé.
    """
    scenario = simulateur.scenario_actuel
    valeurs = scenario.valeurs_point
    derniere = max(a for a in range(1971, 2101)
                   if valeurs.achat("ircantec", a) is not None)
    reference, appel, _ = valeurs.achat("ircantec", derniere)
    service, _ = valeurs._en_vigueur("ircantec", "valeur_service", derniere)
    for annee in (derniere + 1, derniere + 30):
        assert valeurs.achat_prolonge("ircantec", annee, scenario.macro) is None
        rendement, _ = scenario.rendements.rendement("ircantec", annee)
        assert rendement == pytest.approx(service / (appel * reference), abs=5e-5)


def test_les_annees_apres_le_dernier_bareme_agirc_arrco_ont_des_points(simulateur):
    """Une carrière qui cotise au-delà du dernier barème liquide des POINTS, et
    non des cotisations au rendement : la formule affichée n'en dit plus rien,
    et chaque année en achète au prix prolongé de son année."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1990, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=22, age_liquidation=64,
    )
    resultat = simulateur.simuler(carriere).actuel
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "agirc_arrco")
    assert "rendement" not in pension.detail
    assert "points × valeur de service" in pension.detail


def test_rafp_et_rci_sont_calcules_en_points(simulateur):
    """Les deux régimes que la recherche de sources a permis d'ajouter."""
    fonctionnaire = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H", affiliation="fonctionnaire_etat",
        age_debut=23, age_liquidation=64, part_primes=0.20,
    )
    artisan = simulateur.carriere_simple(
        annee_naissance=1965, sexe="F", affiliation="artisan",
        age_debut=25, age_liquidation=64,
    )
    for carriere, code in ((fonctionnaire, "rafp"), (artisan, "rci")):
        pensions = {p.regime: p for p in simulateur.simuler(carriere).actuel.pensions_par_regime}
        assert code in pensions, code
        assert "points × valeur de service" in pensions[code].detail, code


def test_les_primes_au_dela_du_plafond_ne_cotisent_pas_au_rafp(simulateur):
    """Le RAFP prend les primes « dans la limite de 20 % du traitement
    indiciaire brut total » (décret n° 2004-569, art. 2, toutes versions).

    Deux agentes au même traitement : les primes de l'une en font exactement
    le cinquième, un sixième de sa rémunération ; celles de l'autre en font
    le tiers, un quart de sa rémunération. Au-delà du plafond, une prime
    n'ajoute aucun point : les deux retraites additionnelles sont égales, et
    les deux compartiments de capitalisation aussi. Le moteur servait à la
    seconde cinq tiers de la première.
    """
    periode = simulateur.catalogue["rafp"].de_l_annee(2026)[0]
    assert periode.plafond_primes_traitement == pytest.approx(0.20)
    assert periode.part_du_revenu(40_000, 0.10) == pytest.approx(4_000)
    assert periode.part_du_revenu(40_000, 0.25) == pytest.approx(6_000)

    profil = dict(annee_naissance=1975, sexe="F", affiliation="fonctionnaire_etat",
                  age_debut=23, age_liquidation=64)
    au_plafond = simulateur.carriere_simple(niveau_salaire=0.9, part_primes=1 / 6,
                                            **profil)
    au_dela = simulateur.carriere_simple(niveau_salaire=1.0, part_primes=0.25,
                                         **profil)

    def retraite_additionnelle(carriere):
        resultat = simulateur.simuler(carriere)
        pension = next(p for p in resultat.actuel.pensions_par_regime
                       if p.regime == "rafp")
        return pension.montant, resultat.notionnel_retroactif.capital_capitalisation

    pension, capital = retraite_additionnelle(au_plafond)
    assert pension > 0 and capital > 0
    assert retraite_additionnelle(au_dela) == pytest.approx((pension, capital))


def test_le_producteur_prime_sur_la_transcription(simulateur):
    """L'Ircantec est le seul régime dont on ait les deux sources.

    Ses barèmes viennent de la Caisse des dépôts, qui gère le régime, et non
    d'OpenFisca qui les transcrit. Là où le producteur publie, ses valeurs
    doivent être certifiées ; ailleurs, la transcription reprend au niveau
    « haute ».
    """
    import csv

    from retraite_notionnelle.donnees.chargement import Fiabilite

    chemin = (simulateur.parametres.racine_donnees / "reference" / "regimes"
              / "valeurs_point.csv")
    with chemin.open(encoding="utf-8") as flux:
        lignes = [l for l in csv.DictReader(
            x for x in flux if not x.lstrip().startswith("#"))
            if l["regime"] == "ircantec"]

    niveaux = {int(l["annee"]): l["fiabilite"] for l in lignes}
    assert niveaux[1971] == "certifiee"
    assert niveaux[2021] == "certifiee"
    assert niveaux[2022] == "haute", "hors couverture du producteur, la transcription"
    assert Fiabilite.depuis_texte("certifiee") > Fiabilite.depuis_texte("haute")


def test_les_baremes_d_avant_la_fusion_viennent_de_la_federation(simulateur):
    """L'Agirc, l'Arrco et l'UNIRS sont lus dans la compilation Agirc-Arrco.

    Ces barèmes pèsent, dans la pension d'un salarié du privé, plus lourd que
    tous les autres réunis, et ils venaient d'une transcription. La fédération
    publie les siens depuis 1947 : ce qu'elle couvre est certifié.

    Les lignes `arrco` d'avant 1999 font exception, et c'est voulu : leur
    VALEUR est celle de l'UNIRS, certifiée sous ce nom, mais la substitution
    d'une caisse au régime est une décision du dépôt, que nulle source ne
    porte. Elles restent donc au niveau « moyenne », à la valeur près, qui doit
    être exactement celle du producteur.
    """
    import csv

    chemin = (simulateur.parametres.racine_donnees / "reference" / "regimes"
              / "valeurs_point.csv")
    with chemin.open(encoding="utf-8") as flux:
        lignes = [l for l in csv.DictReader(
            x for x in flux if not x.lstrip().startswith("#"))]
    table = {(l["regime"], int(l["annee"]), l["mesure"]): l for l in lignes}

    for cle in (("agirc", 1947, "valeur_service"), ("agirc", 2018, "valeur_service"),
                ("arrco", 1999, "salaire_reference"), ("unirs", 1961, "valeur_service"),
                ("unirs", 1998, "salaire_reference")):
        assert table[cle]["fiabilite"] == "certifiee", cle

    for annee in (1961, 1998):
        for mesure in ("valeur_service", "salaire_reference"):
            substituee = table[("arrco", annee, mesure)]
            assert substituee["fiabilite"] == "moyenne"
            assert substituee["valeur"] == table[("unirs", annee, mesure)]["valeur"]

    # 26,00 anciens francs de 1947, à la parité irrévocable : la conversion est
    # exacte, et c'est elle qui distingue la lecture du producteur de l'arrondi
    # à quatre décimales que portait la transcription.
    assert float(table[("agirc", 1947, "salaire_reference")]["valeur"]) == pytest.approx(
        0.26 / 6.55957, abs=5e-7)


def test_valeurs_du_point_des_avocats_sont_sourcees(simulateur):
    """Les barèmes de la CNBF, seule source qui porte la valeur du point des avocats.

    Elles sont rangées sous ``cnbf_complementaire``, et **le moteur s'en sert
    depuis que la fiche est scindée** : le régime de base des avocats est
    forfaitaire, le complémentaire est en points, et les agréger en un seul taux
    au rendement instantané effaçait les deux règles à la fois.
    """
    import csv

    chemin = (simulateur.parametres.racine_donnees / "reference" / "regimes"
              / "valeurs_point.csv")
    with chemin.open(encoding="utf-8") as flux:
        lignes = [l for l in csv.DictReader(
            x for x in flux if not x.lstrip().startswith("#"))
            if l["regime"] == "cnbf_complementaire"]

    valeurs = {(int(l["annee"]), l["mesure"]): float(l["valeur"]) for l in lignes}
    assert {l["fiabilite"] for l in lignes} == {"certifiee"}
    assert valeurs[(2026, "salaire_reference")] == pytest.approx(12.5229)
    assert valeurs[(2026, "valeur_service")] == pytest.approx(1.0262)

    # Le rendement d'un régime complémentaire décroît : c'est ce qui permet de
    # détecter une lecture de travers dans le PDF du barème.
    annees = sorted({a for a, _ in valeurs})
    rendements = [valeurs[(a, "valeur_service")] / valeurs[(a, "salaire_reference")]
                  for a in annees]
    assert all(apres < avant for avant, apres in zip(rendements, rendements[1:]))
    assert 0.08 < rendements[-1] < 0.11

    # Le catalogue porte ce code, et le prix d'achat lui est attaché — pas au
    # régime de base, qui n'a pas de point.
    assert "cnbf_complementaire" in simulateur.catalogue
    valeurs_point = simulateur.scenario_actuel.valeurs_point
    assert valeurs_point.achat("cnbf", 2026) is None
    assert valeurs_point.achat("cnbf_complementaire", 2026) is not None


def test_valeur_du_point_des_liberaux_est_sourcee(simulateur):
    """La CNAVPL publie sa valeur du point, et elle seule.

    Le décret annuel ne fixe qu'un coefficient de revalorisation : ni le
    Journal officiel ni la législation consolidée ne portent le montant, ce que
    quatre dépouillements ont établi. Ces valeurs viennent donc de la caisse :
    de ses recueils depuis 2021, de sa page « Cotiser pour sa retraite » depuis
    2004, chaque valeur avec sa date d'effet.

    Le moteur ne s'en sert pas encore : le prix d'acquisition d'un point se
    déduit du taux de tranche et d'un plafond de points que le recueil ne
    livre pas sous une forme relisible. Tant qu'il manque, la CNAVPL reste au
    rendement instantané.
    """
    import csv

    chemin = (simulateur.parametres.racine_donnees / "reference" / "regimes"
              / "valeurs_point.csv")
    with chemin.open(encoding="utf-8") as flux:
        lignes = [l for l in csv.DictReader(
            x for x in flux if not x.lstrip().startswith("#"))
            if l["regime"] == "cnavpl"]

    valeurs = {(int(l["annee"]), l["mesure"]): float(l["valeur"]) for l in lignes}
    assert {l["fiabilite"] for l in lignes} == {"certifiee"}
    assert valeurs[(2025, "valeur_service")] == pytest.approx(0.6540)
    # 8,73 % en 2025 : le taux de T1 a été relevé avec la réforme de l'assiette
    # des indépendants, et le barème en points a suivi — 557 points au plafond
    # au lieu de 525, soit le rapport exact des deux taux. Les recueils 2024 et
    # 2025 portent l'un et l'autre ce tableau, et ils concordent. La série le
    # lisait à 8,23 %, taux pris dans une phrase de l'historique qui décrit la
    # réforme de 2015 et non l'année du recueil.
    assert valeurs[(2025, "taux_t1")] == pytest.approx(0.0873)
    assert valeurs[(2024, "taux_t1")] == pytest.approx(0.0823)
    assert valeurs[(2025, "taux_t2")] == pytest.approx(0.0187)

    # La valeur ne baisse jamais, et ne stagne que les trois années où le régime
    # général n'a pas revalorisé non plus : 2014 et 2016, revalorisations nulles
    # d'octobre, et 2018, dont la revalorisation a été reportée au 1er janvier
    # 2019. Une quatrième année plate serait une valeur mal datée.
    services = {a: v for (a, m), v in valeurs.items() if m == "valeur_service"}
    annees = sorted(services)
    assert all(services[apres] >= services[avant]
               for avant, apres in zip(annees, annees[1:]))
    assert [apres for avant, apres in zip(annees, annees[1:])
            if services[apres] == services[avant]] == [2014, 2016, 2018]

    # Faute de prix d'acquisition, le moteur doit rester sur le rendement.
    assert simulateur.scenario_actuel.valeurs_point.achat("cnavpl", 2025) is None


def test_valeur_du_point_agirc_arrco_est_recoupee_par_l_insee(simulateur):
    """Deux transcriptions publiques indépendantes, et elles concordent.

    Les barèmes de l'Agirc et de l'Arrco pèsent plus lourd que tous les autres
    réunis dans la pension d'un salarié du privé, et leur seule source était
    jusqu'ici OpenFisca — invérifiable, la caisse ne publiant pas de série.
    L'INSEE en diffuse la valeur de service depuis 2001 sous trois idbanks ;
    ``controle_vraisemblance_point_insee`` compare les deux à chaque exécution.

    Ce test garde ce que ce recoupement a rapporté : l'année 2025, que seule
    la série INSEE couvre, la transcription s'arrêtant à 2024. Sans elle une
    liquidation de 2025 convertissait ses points au barème de 2024.
    """
    import csv

    chemin = (simulateur.parametres.racine_donnees / "reference" / "regimes"
              / "valeurs_point.csv")
    with chemin.open(encoding="utf-8") as flux:
        lignes = [l for l in csv.DictReader(
            x for x in flux if not x.lstrip().startswith("#"))
            if l["mesure"] == "valeur_service"]

    par_regime: dict[str, dict[int, float]] = {}
    for ligne in lignes:
        par_regime.setdefault(ligne["regime"], {})[int(ligne["annee"])] = float(
            ligne["valeur"])

    # Les valeurs de part et d'autre de la fusion, au 31 décembre — la
    # convention du fichier. La dernière de l'Arrco, 1,2588 €, est celle que
    # l'Agirc-Arrco reprend au 1er janvier 2019 avant de la revaloriser en
    # novembre : la continuité du point est vérifiable, l'Agirc restant à part
    # puisque ses points ont été convertis dans le rapport des deux valeurs.
    assert par_regime["arrco"][2018] == pytest.approx(1.2588, abs=1e-4)
    assert par_regime["agirc"][2018] == pytest.approx(0.4378, abs=1e-4)
    assert par_regime["agirc_arrco"][2019] == pytest.approx(1.2714, abs=1e-4)

    # Ce que le recoupement a ajouté : la dernière année, absente d'OpenFisca.
    assert par_regime["agirc_arrco"][2025] == pytest.approx(1.4386, abs=1e-4)

    # La valeur de service ne recule jamais : elle est gelée, jamais rabotée.
    for regime in ("arrco", "agirc", "agirc_arrco"):
        annees = sorted(a for a in par_regime[regime] if a >= 2001)
        valeurs = [par_regime[regime][a] for a in annees]
        assert all(apres >= avant for avant, apres in zip(valeurs, valeurs[1:]))


def test_valeur_du_point_de_la_complementaire_agricole_est_sourcee(simulateur):
    """La dernière caisse en points sans série a fini par en avoir une.

    Elle ne vient ni de la MSA ni de son service statistique — les « Chiffres
    utiles » sont un annuaire d'effectifs — mais du code rural lui-même, dont
    l'article D. 732-166 fixe la valeur chaque année depuis 2005. La base LEGI
    de la DILA en garde toutes les versions datées ; c'est la publication
    officielle, d'où le niveau du producteur.

    Les valeurs sont rangées sous ``msa_rco``, code qui a désormais sa propre
    fiche : la RCO a été scindée du régime de base, faute de quoi tout verser
    dans le complémentaire aurait fait disparaître la base. Ce test garde cette
    séparation autant que les valeurs.
    """
    import csv

    from retraite_notionnelle.donnees import CatalogueRegimes

    chemin = (simulateur.parametres.racine_donnees / "reference" / "regimes"
              / "valeurs_point.csv")
    with chemin.open(encoding="utf-8") as flux:
        lignes = [l for l in csv.DictReader(
            x for x in flux if not x.lstrip().startswith("#"))
            if l["regime"] == "msa_rco"]

    valeurs = {int(l["annee"]): float(l["valeur"]) for l in lignes}
    assert {l["fiabilite"] for l in lignes} == {"certifiee"}
    assert {l["mesure"] for l in lignes} == {"valeur_service"}

    # Bornes de la série, et l'année 2019 — que seul un décret fixant deux
    # années d'un coup fait entrer : aucun texte ne lui est propre.
    assert valeurs[2005] == pytest.approx(0.2972)
    assert valeurs[2019] == pytest.approx(0.3392)
    assert valeurs[2024] == pytest.approx(0.3835)

    annees = sorted(valeurs)
    assert annees == list(range(annees[0], annees[-1] + 1)), "la série a un trou"
    assert all(valeurs[b] >= valeurs[a] for a, b in zip(annees, annees[1:]))

    # La fiche est désormais scindée : la RCO a la sienne, et c'est elle qui
    # porte le barème en points ; la base garde la sienne, et son étage
    # proportionnel reste au rendement instantané faute de barème publié.
    catalogue = CatalogueRegimes(simulateur.parametres.racine_donnees)
    assert "msa_rco" in catalogue
    assert "msa_non_salaries" in catalogue
    rco = catalogue["msa_rco"].de_l_annee(2020)[0]
    assert rco.type_calcul == "points"
    # Le barème est en POINTS : le minimum d'assiette de l'année ouvre N
    # points, et les points sont proportionnels au-delà (D. 732-155, « P = N
    # x RP/1820 SMIC »). Le nombre de points ne dépend donc pas du taux de
    # cotisation — ce qui est heureux, puisque c'est le barème qui est
    # publié, pas le prix d'achat. Le minimum et N, année par année : décret
    # n° 2003-146, article 5 (2003), décret n° 2004-1068 (2004), D. 732-155
    # dans ses rédactions de 2005, 2006 et 2017 ; le taux, D. 732-165.
    attendu = {2003: (2028, 100, 0.0297), 2004: (1957, 100, 0.0297),
               2005: (1888, 100, 0.0297), 2009: (1820, 100, 0.0297),
               2010: (1820, 100, 0.03), 2016: (1820, 100, 0.03),
               2017: (1820, 117, 0.035), 2018: (1820, 133, 0.04),
               2020: (1820, 133, 0.04)}
    for annee, (repere, points, taux) in attendu.items():
        periode = catalogue["msa_rco"].de_l_annee(annee)[0]
        assert (periode.assiette_repere_smic, periode.points_maximum,
                periode.taux_cotisation_retraite) == (repere, points, taux), annee
    assert rco.assiette_plancher is True


# -- montée en charge des réformes, lue à la génération ----------------------


def test_les_salaires_anciens_sont_revalorises_sur_les_salaires(simulateur):
    """Le compte n'a pas toujours été revalorisé sur les prix.

    Les arrêtés annuels de revalorisation ont suivi les SALAIRES jusqu'en 1986
    avant de suivre les prix. Sur les Trente Glorieuses, les salaires ont crû
    nettement plus vite que les prix : appliquer la règle des prix à ces
    années-là ramenait au compte des salaires très en dessous de ce que le
    droit y a inscrit, et minorait le salaire de référence d'autant.
    """
    macro = simulateur.macro
    salaires = macro.coefficient_revalorisation_salaires(1960, 2025)
    prix = macro.coefficient_prix(1960, 2025)
    assert salaires > prix

    # À partir de 1987, les deux règles ne font plus qu'une.
    assert macro.coefficient_revalorisation_salaires(1990, 2025) == pytest.approx(
        macro.coefficient_prix(1990, 2025)
    )
    # Et le coefficient reste réversible, comme celui des prix.
    assert macro.coefficient_revalorisation_salaires(2025, 1960) == pytest.approx(
        1.0 / salaires
    )


def test_les_coefficients_de_revalorisation_reproduisent_les_circulaires(simulateur):
    """Le contrôle qui compte : ce que la CAISSE a publié, colonne par colonne.

    La Cnav publie, à chaque revalorisation, la table entière des coefficients
    des salaires portés au compte. Le témoin en fige dix, de 2017 à 2026 ; ce
    test oppose au modèle chacune d'elles, année de perception par année de
    perception.

    C'est une vérification par la SOURCE, pas par une seconde implémentation
    — à condition que la source ait été lue juste, ce que le témoin ne dit pas
    à lui seul : voir la fin du test. La table d'OpenFisca, que le dépôt a
    d'abord reprise, s'écarte de la
    circulaire de 2023 de −3 % à −5,5 % après 1990 (il lui manque la
    revalorisation exceptionnelle de 4 % du 1er juillet 2022) et de −17 % à
    +10 % sur les années 1950.

    Les colonnes dont la date d'effet n'est pas le 1er janvier sont comparées
    hors de leur propre année : le modèle raisonne à l'année et retient l'état
    au 1er janvier, quand ces colonnes portent déjà la revalorisation de leur
    millésime.
    """
    import json

    temoin = json.loads(
        (RACINE_TEMOINS / "cnav_revalorisation_salaires.json").read_text(
            encoding="utf-8"
        )
    )
    colonnes = temoin["colonnes"]
    assert len(colonnes) >= 8
    macro = simulateur.macro
    pire = (0.0, None, None)
    for effet, publiee in colonnes.items():
        annee = int(effet[:4])
        if not effet.endswith("-01-01"):
            continue
        for perception, publie in publiee.items():
            perception = int(perception)
            if perception >= annee:
                continue
            nous = macro.coefficient_revalorisation_portee_au_compte(perception, annee)
            ecart = abs(nous - publie) / publie
            if ecart > pire[0]:
                pire = (ecart, effet, perception)
    # Le modèle sert la colonne publiée quand elle existe : sur ces années-là
    # l'écart est nul. Il ne reste que les colonnes que le témoin porte sans que
    # le CSV les serve — aucune aujourd'hui, d'où une borne très serrée.
    assert pire[0] < 1e-9, f"{pire[1]}, perception {pire[2]} : {pire[0]:.3%}"
    # CE QUI PRÉCÈDE EST UNE IDENTITÉ, et il faut le dire : le témoin et le
    # fichier de données sortent de la même lecture des mêmes PDF, et
    # coïncident valeur pour valeur. Ce qui les contrôle, c'est une lecture
    # À LA MAIN : trois coefficients recopiés de la circulaire Cnav 2025-29 du
    # 22 décembre 2025, « Revalorisation à compter du 1er janvier 2026 », qu'un
    # défaut de l'analyseur du PDF ne pourrait pas reproduire.
    for perception, lu in ((1975, 5.535), (1990, 1.704), (2000, 1.48)):
        assert macro.coefficient_revalorisation_portee_au_compte(perception, 2026) \
            == pytest.approx(lu), perception


def test_la_reconstruction_entre_colonnes_reste_dans_sa_derive(simulateur):
    """Ce que coûte une année de liquidation SANS colonne publiée.

    Toutes les liquidations n'ont pas leur circulaire : le modèle reconstruit
    alors depuis la colonne la plus proche, par rapport de deux de ses valeurs.
    Ce test mesure ce que cette reconstruction coûte, en la faisant sur des
    années dont on a justement la colonne — le seul endroit où l'erreur est
    observable.

    La dérive vient de la caisse elle-même : elle arrondit sa table à trois
    décimales et repart chaque année de la précédente, si bien que les arrondis
    s'accumulent. Ce test en prend le PIRE, toutes colonnes et toutes années de
    perception confondues, et exige deux choses : qu'il reste sous deux
    millièmes depuis la colonne voisine, et sous ce qu'il vaut depuis la plus
    récente — sans quoi ancrer sur la plus proche ne vaudrait plus sa
    complexité. Le gain est d'un facteur deux au pire, bien plus en moyenne :
    ``docs/limites.md`` en donne le tableau, que la prose recalcule
    (``derive_revalorisation`` dans ``scripts/mesures_prose.py``).
    """
    import json

    colonnes = json.loads(
        (RACINE_TEMOINS / "cnav_revalorisation_salaires.json").read_text(
            encoding="utf-8"
        )
    )["colonnes"]
    tables = {
        int(effet[:4]): {int(a): v for a, v in table.items()}
        for effet, table in colonnes.items() if effet.endswith("-01-01")
    }
    pire_voisine, pire_lointaine = 0.0, 0.0
    for annee, publiee in tables.items():
        voisines = sorted(
            (abs(a - annee), a) for a in tables
            if a != annee and annee in tables[a]
        )
        if not voisines:
            continue
        for ancre, garder in ((voisines[0][1], "voisine"), (max(tables), "lointaine")):
            if ancre == annee or annee not in tables[ancre]:
                continue
            diviseur = tables[ancre][annee]
            for perception, publie in publiee.items():
                if perception >= annee or perception not in tables[ancre]:
                    continue
                ecart = abs(tables[ancre][perception] / diviseur - publie) / publie
                if garder == "voisine":
                    pire_voisine = max(pire_voisine, ecart)
                else:
                    pire_lointaine = max(pire_lointaine, ecart)
    assert pire_voisine < 2e-3, f"reconstruction depuis la voisine : {pire_voisine:.3%}"
    # Et la plus proche doit rester nettement meilleure que la plus récente,
    # sans quoi la règle d'ancrage ne vaudrait plus la complexité qu'elle coûte.
    assert pire_voisine < pire_lointaine


def test_le_coefficient_de_revalorisation_est_le_rapport_de_deux_valeurs(simulateur):
    """Une colonne, deux valeurs, un rapport — et la neutralité sur place.

    Le modèle ne stocke pas un coefficient par couple d'années mais une colonne
    par circulaire. Cela suppose que la revalorisation d'une année soit un
    coefficient UNIQUE, appliqué à tous les salaires déjà portés au compte
    quelle que soit leur année de perception ; les deux tests précédents le
    vérifient contre la source, celui-ci vérifie que le modèle applique bien la
    règle, et qu'il reste réversible et neutre sur place.
    """
    macro = simulateur.macro
    colonnes = macro.revalorisation_portee_au_compte
    assert [annee for annee, _, _ in colonnes] == sorted(
        annee for annee, _, _ in colonnes
    )
    assert macro.derniere_liquidation_revalorisee == colonnes[-1][0]

    lu = macro.coefficient_revalorisation_portee_au_compte
    derniere, _, recente = colonnes[-1]
    assert lu(1970, derniere) == pytest.approx(recente[1970])

    # Une liquidation d'avant 2017 lit la colonne ANCIENNE en vigueur à sa
    # date, telle quelle : celle du 1er janvier 1990 pour un départ de mars,
    # celle du 1er juillet pour un départ d'août. Le rapport des colonnes
    # récentes surestimait de 3,8 % le salaire de 1970 d'un départ de janvier
    # 1990 : la revalorisation de janvier ne touchait pas encore le salaire de
    # l'année tout juste close, et la caisse l'appliquait aux autres.
    anciennes = macro.revalorisation_portee_au_compte_anciennes
    janvier = next(t for a, m, t in anciennes if (a, m) == (1990, 1))
    juillet = next(t for a, m, t in anciennes if (a, m) == (1990, 7))
    assert lu(1970, 1990, 3) == janvier[1970]
    assert lu(1970, 1990, 8) == juillet[1970]
    # Une colonne vaut jusqu'à la suivante, d'une année sur l'autre : celle
    # d'avril 1953 jusqu'en mars 1955. Un salaire plus récent qu'elle n'a
    # encore rien reçu.
    avril_1953 = next(t for a, m, t in anciennes if (a, m) == (1953, 4))
    assert lu(1950, 1955, 2) == avril_1953[1950]
    assert lu(1954, 1955, 2) == 1.0

    # Le rapport de deux valeurs ne sert plus qu'hors de toute colonne et au
    # mode d'indexation : par la PLUS PROCHE des colonnes récentes, et non par
    # la plus récente — ce qui réduit la dérive des arrondis, que le test
    # précédent mesure.
    par_rapport = macro.coefficient_revalorisation_par_rapport
    proche = min(colonnes, key=lambda c: abs(c[0] - 1990))[2]
    assert par_rapport(1970, 1990) == pytest.approx(proche[1970] / proche[1990])
    assert par_rapport(1970, 1990) != pytest.approx(recente[1970] / recente[1990])

    assert lu(2000, 2000) == 1.0
    assert lu(2018, 1970) == pytest.approx(1.0 / lu(1970, 2018))


def test_les_coefficients_lus_corrigent_l_ancienne_approximation(simulateur):
    """« Les salaires jusqu'en 1986, les prix depuis » sur-revalorisait.

    L'approximation décrit les arrêtés dans les grandes lignes, mais ignore
    leurs revalorisations semestrielles, leurs gels, leurs revalorisations
    exceptionnelles et leurs changements de délai d'application. Elle reste en
    vigueur hors de la plage publiée : ce test mesure ce qu'elle coûte là où
    elle ne l'est plus.
    """
    macro = simulateur.macro
    for depart, arrivee in ((1970, 2018), (1980, 2018), (1960, 2026)):
        approche = macro.coefficient_revalorisation_salaires(depart, arrivee)
        lu = macro.coefficient_revalorisation_portee_au_compte(depart, arrivee)
        assert approche > lu, (depart, arrivee)
        assert approche / lu < 1.30, (depart, arrivee)


def test_le_coefficient_de_revalorisation_s_ancre_sur_la_derniere_circulaire(
        simulateur):
    """Une liquidation postérieure aux circulaires lit quand même les arrêtés.

    Les circulaires publiées s'arrêtent à une année ; au-delà, tout approcher
    rendrait la table inutile là où le site simule le plus. Le modèle ancre donc
    sur la dernière colonne et n'approche que le bout du chemin.
    """
    macro = simulateur.macro
    colonnes = macro.revalorisation_portee_au_compte
    derniere, _, table = colonnes[-1]

    attendu = table[1970] * macro.coefficient_revalorisation_salaires(
        derniere, derniere + 4
    )
    assert macro.coefficient_revalorisation_portee_au_compte(
        1970, derniere + 4
    ) == pytest.approx(attendu)

    # En deçà de la première année publiée, il n'y a rien sur quoi ancrer :
    # l'approximation reprend toute la main, et le modèle ne fait pas semblant.
    avant = min(min(t) for _, _, t in colonnes) - 5
    assert macro.coefficient_revalorisation_portee_au_compte(avant, derniere) == (
        pytest.approx(macro.coefficient_revalorisation_salaires(avant, derniere))
    )


def test_le_dernier_traitement_ne_recoit_pas_les_coefficients_du_regime_general(
        simulateur):
    """Les arrêtés ne valent que pour un salaire PORTÉ AU COMPTE.

    Une pension civile se liquide sur le traitement des six derniers mois de
    service : rien n'y est porté à un compte, et rien n'y est donc revalorisé
    par les coefficients de la CNAV. Leur appliquer serait une erreur de
    catégorie. Ce qui ramène le traitement de l'année d'avant à l'année du
    départ, c'est le POINT D'INDICE : le fonctionnaire garde son indice, et
    c'est ce que la confrontation à OpenFisca-France-Pension a fait voir — le
    modèle passait par les prix, et s'en écartait de 0,5 à 0,8 %.
    """
    lignes = [
        AnneeCarriere(annee=annee, revenu=30000.0,
                      affiliation="fonctionnaire_etat", trimestres_valides=4)
        for annee in range(1980, 2020)
    ]
    carriere = Carriere(annee_naissance=1958, sexe="H", lignes=lignes,
                        age_liquidation=62.0, identifiant="fp")
    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["fonction_publique_etat"].a_la_date(date_d_effet(carriere))
    assert periode.salaire_reference == "derniers_6_mois"
    assert periode.assiette == "hors_primes"
    reference = liquider.salaire_de_reference(scenario,
        "fonction_publique_etat", carriere, periode, 2020, False, 1958, True,
    )
    # Le dernier traitement, primes exclues, ramené en euros de l'année de
    # liquidation par le POINT D'INDICE — gelé de 2019 à 2020, donc inchangé —
    # et non par l'arrêté de la CNAV, qui donne 1,01 pour ce même passage, ni
    # par les prix, qui donnaient 1,0048.
    derniere = carriere.lignes[-1]
    traitement = derniere.revenu * (1.0 - derniere.part_primes)
    macro = simulateur.macro
    point = scenario.minimum_garanti.ratio_point_indice(derniere.annee, 2020)
    assert point == pytest.approx(1.0)
    assert reference == pytest.approx(traitement * point)
    assert reference != pytest.approx(
        traitement * macro.coefficient_revalorisation_salaires(derniere.annee, 2020)
    )
    assert reference != pytest.approx(
        traitement * macro.coefficient_revalorisation_portee_au_compte(
            derniere.annee, 2020,
        )
    )


def test_le_nombre_d_annees_du_salaire_de_reference_suit_la_generation(simulateur):
    """Dix à vingt-cinq années, à raison d'une par génération, de 1934 à 1948.

    Lu à l'année de liquidation, le paramètre opposait vingt-cinq années à des
    assurés auxquels la loi n'en a jamais demandé plus de dix — et étendre la
    moyenne aux années les plus faibles ne peut que l'abaisser.
    """
    table = simulateur.scenario_actuel.annees_salaire_reference
    assert table.annees(1930)[0] == 10
    assert table.annees(1938)[0] == 15
    assert table.annees(1948)[0] == 25
    assert table.annees(1975)[0] == 25

    # Deux générations qui liquident à trente ans d'écart, même carrière type :
    # la plus ancienne relève de dix années, la plus récente de vingt-cinq.
    scenario = simulateur.scenario_actuel
    ancien = simulateur.carriere_simple(
        annee_naissance=1930, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=64, profil_carriere="ascendant",
    )
    recent = simulateur.carriere_simple(
        annee_naissance=1975, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=64, profil_carriere="ascendant",
    )
    catalogue = simulateur.catalogue
    periode_ancienne = catalogue["regime_general"].a_la_date(date_d_effet(ancien))
    periode_recente = catalogue["regime_general"].a_la_date(date_d_effet(recent))
    dix = liquider.salaire_de_reference(scenario,
        "regime_general", ancien, periode_ancienne,
        ancien.annee_liquidation, True, 1930)
    vingt_cinq = liquider.salaire_de_reference(scenario,
        "regime_general", ancien, periode_ancienne,
        ancien.annee_liquidation, True, 1975)
    assert dix > vingt_cinq
    assert periode_recente.salaire_reference_par_generation


def test_le_coefficient_de_minoration_suit_la_generation(simulateur):
    """2,5 % par trimestre avant 1944, 1,25 % à partir de 1953.

    La table de l'article R. 351-27 vaut aussi bien pour l'ancien droit —
    1,25 point retiré au taux de 50 %, soit 2,5 % de ce taux — que pour la
    montée en charge de la loi Fillon.
    """
    table = simulateur.scenario_actuel.coefficients_minoration
    assert table.coefficient(1940)[0] == pytest.approx(0.025)
    assert table.coefficient(1944)[0] == pytest.approx(0.02375)
    assert table.coefficient(1952)[0] == pytest.approx(0.01375)
    assert table.coefficient(1953)[0] == pytest.approx(0.0125)
    assert table.coefficient(1990)[0] == pytest.approx(0.0125)


def test_la_decote_est_plafonnee_a_vingt_trimestres(simulateur):
    """Le taux ne descend pas sous 37,5 %, quelle que soit l'anticipation.

    Sans ce plafond, un départ dix ans avant l'heure retirait la moitié de la
    pension de base là où le droit n'en retire que le quart. Né en 1965, le
    salarié parti à cinquante-sept ans ou plus demande déjà son Agirc-Arrco
    (accord du 17 novembre 2017, article 84, 2), et le scénario décrit alors
    sa base à l'âge légal, à dix-sept trimestres de décote : le plafond se
    voit avant, au départ que rien n'ouvre.
    """
    resultats = {}
    for age in (52, 56):
        carriere = simulateur.carriere_simple(
            annee_naissance=1965, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=25, age_liquidation=age,
        )
        resultats[age] = simulateur.scenario_actuel.calculer(carriere)

    # 50 % × (1 − 1,25 % × 20) = 37,5 %, et pas moins.
    assert resultats[52].taux_liquidation == pytest.approx(0.375)
    assert resultats[56].taux_liquidation == pytest.approx(0.375)


def test_l_age_d_annulation_de_la_decote_suit_la_generation(simulateur):
    """65 ans jusqu'à la génération 1950, 67 à partir de 1955.

    Les fiches portaient l'âge CIBLE de la loi de 2010 dès son entrée en
    vigueur, opposant 67 ans à des générations auxquelles la loi n'a jamais
    demandé plus de 65.
    """
    table = simulateur.scenario_actuel.ages_annulation_decote
    assert table.age(1940)[0] == pytest.approx(65.0)
    # 66 ans et 2 mois (D. 161-2-1-9, 4°, et L. 351-8, 1°), au mois près.
    assert table.age(1953)[0] == pytest.approx(66 + 2 / 12, abs=1e-12)
    assert table.age(1960)[0] == pytest.approx(67.0)

    # Une carrière courte liquidée à 65 ans : la génération 1945 y est au taux
    # plein d'office, la génération 1960 non.
    taux = {}
    for generation in (1945, 1960):
        carriere = simulateur.carriere_simple(
            annee_naissance=generation, sexe="H",
            affiliation="salarie_prive_non_cadre",
            age_debut=40, age_liquidation=65,
        )
        taux[generation] = simulateur.scenario_actuel.calculer(carriere).taux_liquidation
    assert taux[1945] == pytest.approx(0.50)
    assert taux[1960] < 0.50


# -- abattement propre aux complémentaires -----------------------------------


def test_les_coefficients_d_anticipation_sont_ceux_de_l_agirc_arrco():
    """Le barème du régime, et non la décote du régime de base.

    Deux tables — trimestres manquants, et âge — dont la plus avantageuse est
    retenue. L'exemple que la caisse publie elle-même : un participant né en
    1959 qui demande sa retraite à 63 ans et 2 mois (0,83 par l'âge) et totalise
    155 trimestres sur 167 requis (0,88 pour douze trimestres manquants) se voit
    appliquer 0,88.
    """
    _coefficient_anticipation = liquider._coefficient_anticipation

    # Table des trimestres manquants : un point par trimestre jusqu'à douze,
    # un point et quart ensuite, et rien au-delà de vingt.
    assert _coefficient_anticipation(0, 20) == pytest.approx(1.0)
    assert _coefficient_anticipation(1, 20) == pytest.approx(0.99)
    assert _coefficient_anticipation(12, 20) == pytest.approx(0.88)
    assert _coefficient_anticipation(20, 20) == pytest.approx(0.78)
    assert _coefficient_anticipation(21, 20) is None

    # Table des âges : elle descend un palier plus bas, jusqu'à 0,43.
    assert _coefficient_anticipation(40, 40) == pytest.approx(0.43)

    # Les trimestres sont arrondis AU SUPÉRIEUR : trois ans et dix mois
    # d'anticipation valent seize trimestres, pas quinze.
    assert _coefficient_anticipation(15 + 1 / 3, 40) == pytest.approx(0.83)


def test_l_abattement_de_la_complementaire_n_est_pas_celui_de_la_base(simulateur):
    """À dix ans d'anticipation, 0,43 chez l'Agirc-Arrco, 0,75 à la base.

    Les deux barèmes ne se recoupent pas : le régime complémentaire est plus
    doux sur les carrières courtes et beaucoup plus dur sur l'âge. Retenir la
    décote de la base, comme le faisait le modèle, était faux dans les deux
    sens.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=25, age_liquidation=57,
    )
    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["agirc_arrco"].a_la_date("2019-01-01")
    requis = scenario.durees_requises.trimestres(1965)[0]
    abattement = liquider.abattement_points(scenario,
        periode, carriere, 100, requis, 57.0, 2022)
    assert abattement == pytest.approx(0.43)

    # Avec la durée, aucun abattement dès l'âge légal. Avant lui, en 2022, la
    # durée n'exonère pas : l'exonération suit la pension du régime général
    # obtenue au taux plein (accord du 17 novembre 2017, article 84, 3), qui
    # ne s'obtient avant cet âge que par la carrière longue, le handicap ou
    # l'incapacité, et la table des trimestres manquants ne s'ouvre qu'à l'âge
    # légal (article 85, 3, jusqu'à l'avenant n° 15 du 16 mars 2023). Seule la
    # carrière longue lève ici le coefficient de l'âge.
    assert liquider.abattement_points(scenario,
        periode, carriere, requis, requis, 57.0, 2022) == pytest.approx(0.43)
    assert liquider.abattement_points(scenario, periode, carriere, requis, requis, 57.0,
                                      2022, 0, False, None, None, True) == pytest.approx(1.0)


def test_avant_juillet_2011_la_duree_n_exonere_la_complementaire_qu_a_soixante_ans(simulateur):
    """Jusqu'au 30 juin 2011, la complémentaire ne se sert sans coefficient
    avec la durée du taux plein qu'aux participants « âgés de 60 à 65 ans »
    (arrêté du 21 mars 1983, son résumé ; accord du 23 décembre 1996, article
    2 ; accord du 13 novembre 2003, article 1er, prorogé jusqu'au 30 juin 2011),
    et avant soixante ans à la seule carrière longue (même article). Né en
    janvier 1950, parti à cinquante-huit ans en 2008, l'assuré n'a que la table
    des âges, avec la durée comme sans elle : 0,43 à cinquante-cinq ans, majoré
    de 0,0175 par trimestre, 0,64 (accord Arrco du 25 avril 1996, article 10).
    À soixante ans et six mois, en 2010, la durée l'exonère."""
    scenario = simulateur.scenario_actuel
    requis = scenario.durees_requises.trimestres(1950)[0]
    parti_tot = simulateur.carriere_simple(
        annee_naissance=1950, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=58)
    periode = simulateur.catalogue["arrco"].a_la_date("2008-01-01")
    assert liquider.abattement_points(
        scenario, periode, parti_tot, requis, requis, 58.0, 2008) == pytest.approx(0.64)
    assert liquider.abattement_points(
        scenario, periode, parti_tot, requis - 10, requis, 58.0, 2008) == pytest.approx(0.64)
    assert liquider.abattement_points(scenario, periode, parti_tot, requis, requis, 58.0,
                                      2008, 0, False, None, None, True) == pytest.approx(1.0)
    a_soixante_ans = simulateur.carriere_simple(
        annee_naissance=1950, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=60.5)
    assert liquider.abattement_points(
        scenario, simulateur.catalogue["arrco"].a_la_date("2010-01-01"), a_soixante_ans, requis, requis,
        60.5, 2010) == pytest.approx(1.0)


def test_la_majoration_pour_enfants_de_la_complementaire_est_plafonnee(simulateur):
    """10 % à la base, mais au plus 2 367,48 € par an à l'Agirc-Arrco.

    Sans ce plafond, les familles très nombreuses de salariés du privé étaient
    surestimées : le cadre qui touche 30 000 € de complémentaire s'en voyait
    majorer de 3 000 € au lieu des 2 367,48 € que le régime sert au maximum.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="F", affiliation="salarie_prive_cadre",
        age_debut=23, age_liquidation=64, niveau_salaire=3.0,
        profil_carriere="fortement_ascendant", nombre_enfants=4,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    majoration = next(a for a in resultat.avantages_appliques
                      if a.code == "majoration_enfants")
    complementaire = sum(
        p.montant for p in resultat.pensions_par_regime
        if p.regime in ("agirc", "arrco", "agirc_arrco")
    )
    assert "plafonnée" in majoration.detail
    assert majoration.montant < 0.10 * (
        complementaire + sum(p.montant for p in resultat.pensions_par_regime
                             if p.regime == "regime_general")
    )
    # ET LE PLAFOND EST LE BON, au centime : 2 367,48 € pour les pensions
    # servies depuis le 1er novembre 2024, gelés en 2025 (circulaires
    # 2024-12-DT et 2025-16-SG-DRJ), revalorisés comme la valeur de service du
    # point jusqu'à la date d'effet — la valeur de ce jour-là, non celle du
    # 31 décembre de l'année (étape 138.20). L'inégalité seule passait un
    # plafond multiplié par 0,01 comme par 1,2 jusqu'au 23 septembre 2026 ; le
    # dépôt l'arrondissait à 2 367 € jusqu'au 5 octobre 2026.
    actuel = simulateur.scenario_actuel
    plafond = (2367.48 * liquider.valeur_du_point(actuel, "agirc_arrco",
                                                  carriere.date_liquidation)[0]
               / liquider.valeur_du_point(actuel, "agirc_arrco", 2025)[0])
    par_regime = dict(majoration.par_regime)
    base = next(p.montant for p in resultat.pensions_par_regime
                if p.regime == "regime_general")
    assert par_regime["regime_general"] == pytest.approx(0.10 * base)
    servie = sum(montant for code, montant in par_regime.items()
                 if code in ("agirc", "arrco", "agirc_arrco"))
    assert servie == pytest.approx(plafond, rel=1e-9)


def test_la_mda_compte_dans_la_proratisation_du_regime_qui_la_porte(simulateur):
    """Le droit attribue les trimestres DANS un régime, pas au-dessus d'eux.

    Ils jouaient sur la décote tous régimes confondus mais restaient hors du
    rapport durée acquise / durée requise du régime qui les accorde, ce qui
    amputait la mère de famille de la part que la MDA est censée lui rendre.
    """
    commun = dict(annee_naissance=1975, sexe="F",
                  affiliation="salarie_prive_non_cadre",
                  age_debut=30, age_liquidation=64)
    sans = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(**commun, nombre_enfants=0))
    avec = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(**commun, nombre_enfants=2))

    base_sans = next(p for p in sans.pensions_par_regime
                     if p.regime == "regime_general")
    base_avec = next(p for p in avec.pensions_par_regime
                     if p.regime == "regime_general")
    assert avec.trimestres_valides == sans.trimestres_valides + 16
    # La carrière est trop courte pour le taux plein : les seize trimestres
    # relèvent le taux ET la proratisation, et la pension de base monte plus
    # que du seul effet de décote.
    assert base_avec.montant > base_sans.montant
    assert "/" in base_avec.detail


def test_les_trimestres_pour_enfants_suivent_la_date_le_sexe_et_le_regime(simulateur):
    """Huit trimestres par enfant, à tout le monde et de tout temps : c'est ce
    que le module servait, et le droit n'en a jamais servi autant.

    La majoration de durée d'assurance naît en 1972 à un an par enfant, passe à
    deux ans en 1975, et va à la mère. La fonction publique ne l'applique pas :
    elle a sa bonification, un an par enfant né avant 2004 et deux trimestres
    pour les enfants nés depuis. Un père de trois enfants recevait douze
    trimestres — trois ans de durée d'assurance — que la loi ne lui a jamais
    donnés.
    """
    def trimestres(**kw):
        reglages = dict(affiliation="salarie_prive_non_cadre", age_debut=30,
                        age_liquidation=60, nombre_enfants=2, sexe="F")
        reglages.update(kw)
        carriere = simulateur.carriere_simple(**reglages)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        sans = simulateur.scenario_actuel.calculer(simulateur.carriere_simple(
            **{**reglages, "nombre_enfants": 0, "naissances_enfants": ()}))
        return resultat.trimestres_valides - sans.trimestres_valides

    # La MDA se lit à l'ANNÉE DE LIQUIDATION : rien avant la loi Boulin, un an
    # par enfant jusqu'en 1974, deux ans ensuite.
    assert trimestres(annee_naissance=1910) == 0     # liquidation en 1970
    assert trimestres(annee_naissance=1913) == 8     # en 1973, 4 par enfant
    assert trimestres(annee_naissance=1920) == 16    # en 1980, 8 par enfant
    assert trimestres(annee_naissance=1960) == 16

    # Elle va à la mère : l'attribution par défaut des quatre trimestres
    # d'éducation ouverts en 2010 est la sienne, faute d'accord des parents.
    assert trimestres(annee_naissance=1960, sexe="H") == 0

    # La fonction publique sert sa propre bonification, lue à l'année de
    # naissance de l'enfant : le test la déclare, aux trente ans de sa mère,
    # plutôt que de la tenir de la présomption (action 135, levier 2).
    fonctionnaire = dict(affiliation="fonctionnaire_etat")
    assert trimestres(annee_naissance=1960, naissances_enfants=("1990", "1990"),
                      **fonctionnaire) == 8
    assert trimestres(annee_naissance=1985, naissances_enfants=("2015", "2015"),
                      **fonctionnaire) == 4

    # Les régimes alignés appliquent les règles familiales du régime général
    # (article L. 634-2), ce que leur fiche ne disait pas.
    assert trimestres(annee_naissance=1950, affiliation="artisan") == 16


def test_les_trimestres_pour_enfants_nomment_le_dispositif_qui_les_accorde(simulateur):
    """La cascade doit dire ce qu'elle applique : la fonction publique ne sert
    pas une MDA, mais une bonification, et le montant n'est pas le même."""
    commun = dict(annee_naissance=1960, sexe="F", age_debut=30,
                  age_liquidation=62, nombre_enfants=3)
    privee = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(affiliation="salarie_prive_non_cadre", **commun))
    publique = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(affiliation="fonctionnaire_etat", **commun))

    def avantage(resultat):
        return next(a for a in resultat.avantages_appliques
                    if a.code == "majoration_duree_assurance")

    assert avantage(privee).libelle == "Majoration de durée d'assurance"
    assert "24 trimestres" in avantage(privee).detail
    assert avantage(publique).libelle == "Bonification pour enfants"
    assert "12 trimestres" in avantage(publique).detail


def test_la_loi_boulin_ne_visait_que_les_meres_de_deux_enfants(simulateur):
    """Le seuil de trois enfants du projet a été abaissé à deux au débat, pas à
    un : jusqu'en 1974, une mère d'un enfant unique n'avait droit à rien."""
    def trimestres(nombre_enfants, annee_naissance):
        commun = dict(annee_naissance=annee_naissance, sexe="F",
                      affiliation="salarie_prive_non_cadre",
                      age_debut=30, age_liquidation=60)
        avec = simulateur.scenario_actuel.calculer(
            simulateur.carriere_simple(**commun, nombre_enfants=nombre_enfants))
        sans = simulateur.scenario_actuel.calculer(
            simulateur.carriere_simple(**commun, nombre_enfants=0))
        return avec.trimestres_valides - sans.trimestres_valides

    # Liquidation en 1973, sous la loi Boulin.
    assert trimestres(1, 1913) == 0
    assert trimestres(2, 1913) == 8
    # Liquidation en 1980 : la loi du 3 janvier 1975 sert dès le premier enfant.
    assert trimestres(1, 1920) == 8


def test_la_loi_boulin_ne_retient_que_128_136_puis_144_trimestres(simulateur):
    """« Pour les pensions dont l'entrée en jouissance se situe en 1972, la
    durée maximum d'assurance prise en compte est fixée à trente-deux années
    (soit 128 trimestres) et la pension est égale à autant de cent
    cinquantièmes de la pension calculée selon les taux prévus […], dans la
    limite de 128 » ; 136 en 1973, 144 en 1974 (décret n° 45-0179, article
    72-1 ; décret n° 50-1225, article 59-1, aux salariés agricoles). Une mère
    de huit enfants, dont la majoration de durée porte le compte au-delà, n'en
    voit retenir que 128, 136 puis 144 ; en 1975, les 150 du dénominateur. Le
    salaire de référence ne dépend pas des enfants : le rapport des deux
    pensions est celui des trimestres retenus. Au salaire moyen, le maximum
    des pensions ramènerait la mère de 1973 à 1975 (fiche
    ``pension_maximale_regime_general``) : à 0,7 fois ce salaire, il ne mord pas.
    """
    def pension(affiliation, regime, annee, enfants):
        carriere = simulateur.carriere_simple(
            annee_naissance=annee - 65, sexe="F", affiliation=affiliation,
            age_debut=1945 - (annee - 65), age_liquidation=65.0, niveau_salaire=0.7,
            nombre_enfants=enfants,
        )
        resultat = simulateur.scenario_actuel.calculer(carriere)
        return next(p for p in resultat.pensions_par_regime if p.regime == regime)

    for affiliation, regime in (("salarie_prive_non_cadre", "regime_general"),
                                ("salarie_agricole", "msa_salaries")):
        for annee, retenus in ((1972, 128), (1973, 136), (1974, 144), (1975, 150)):
            # La carrière commence en 1945, sans année aux assurances sociales,
            # que le régime compterait aussi : quatre trimestres par année,
            # sans enfant.
            sans = 4 * (annee - 1945)
            mere = pension(affiliation, regime, annee, 8)
            assert mere.detail.endswith(f"× {retenus}/150"), (regime, annee)
            assert mere.montant / pension(affiliation, regime, annee, 0).montant == (
                pytest.approx(retenus / sans)), (regime, annee)

def test_la_surcote_parentale_recompense_l_annee_imposee_par_la_reforme_de_2023(
        simulateur):
    """L'avantage familial le plus récent, et le modèle l'ignorait.

    La loi du 14 avril 2023 a reculé l'âge légal à 64 ans : qui avait sa durée
    requise à 63 ans s'est vu imposer une année de travail de plus qui ne lui
    rapportait rien, la surcote ordinaire ne comptant qu'au-delà de l'âge légal.
    L'article L. 351-1-2-1 abaisse d'un an l'âge de la surcote, 1,25 % par
    trimestre, à qui détient un trimestre de majoration de durée d'assurance
    pour enfants.
    """
    # Nées le 1er du mois.
    def surcote(**kw):
        reglages = dict(annee_naissance=1969, sexe="F",
                        affiliation="salarie_prive_non_cadre",
                        age_debut=18, age_liquidation=64, nombre_enfants=2,
                        jour_naissance=1)
        reglages.update(kw)
        resultat = simulateur.scenario_actuel.calculer(
            simulateur.carriere_simple(**reglages))
        return next((a for a in resultat.avantages_appliques
                     if a.code == "surcote_parentale"), None)

    # Génération 1969 : soixante-trois ans le 1er janvier 2032, et les trimestres
    # civils entiers qui suivent celui de cet anniversaire (D. 351-1-4) : trois
    # au 1er janvier 2033, à soixante-quatre ans, quatre au 1er avril.
    acquise = surcote()
    assert "3 trimestres" in acquise.detail and "3.75%" in acquise.detail
    acquise = surcote(age_liquidation=64.25)
    assert "4 trimestres" in acquise.detail and "5.00%" in acquise.detail
    # L'ANNÉE COMPTÉE EST CELLE QUI PRÉCÈDE L'ÂGE LÉGAL, non la plage de 63 ans à
    # l'âge légal : les générations dont l'âge légal atteint 63 ans sans
    # atteindre 64 ont leurs quatre trimestres. Le module en servait zéro à celle
    # de 1965 née après mars, un à 1966, deux à 1967 et trois à 1968, dont la
    # suspension de 2026 fixe l'âge légal à 63 ans et 9 mois.
    for annee_naissance in (1966, 1967, 1968):
        assert "4 trimestres" in surcote(annee_naissance=annee_naissance).detail
    assert "4 trimestres" in surcote(annee_naissance=1965, mois_naissance=6).detail

    # Sans trimestre pour enfants, pas de surcote parentale : c'est ce trimestre
    # qui ouvre le droit, et il va par défaut à la mère.
    assert surcote(sexe="H") is None
    assert surcote(nombre_enfants=0) is None

    # Sans la durée requise dans l'année qui précède l'âge légal, pas de
    # surcote parentale non plus.
    assert surcote(age_debut=30) is None

    # Avant le 1er septembre 2023, le dispositif n'existe pas.
    assert surcote(annee_naissance=1955) is None

    # Génération 1958 : l'âge légal est de 62 ans, sous les 63 ans que la loi
    # exige, et la surcote ordinaire prend seule le relais.
    assert surcote(annee_naissance=1958) is None


def test_la_surcote_parentale_ne_compte_que_les_trimestres_au_dela_de_la_duree(
        simulateur):
    """« accomplie après l'âge […] et au-delà de la limite » (L. 351-1-2), l'âge
    abaissé d'un an.

    L. 351-1-2-1 ne demande pas la durée requise à soixante-trois ans : il
    compte les trimestres cotisés de l'année d'avant l'âge légal qui la
    DÉPASSENT. Le module servait tout ou rien — quatre trimestres si la durée
    était atteinte à 63 ans, aucun sinon. Entrée à vingt-quatre ans, elle a la
    durée : les trois trimestres civils qui suivent celui de ses soixante-trois
    ans, le 1er janvier 2032. Une mère de deux enfants née le 1er janvier 1969,
    entrée le 1er novembre 1993, dont les deux mois de salaire moyen,
    2 764 €, valent deux fois deux cents heures de SMIC (5,19 € de l'heure au
    1er janvier 1993, 1 038,48 € : 2,66 fois),
    et non trois (R. 351-9), a 170 trimestres fin 2031 pour 172 requis : les
    deux derniers de l'année sont au-delà.
    """
    def surcote(age_debut):
        resultat = simulateur.scenario_actuel.calculer(simulateur.carriere_simple(
            annee_naissance=1969, sexe="F", affiliation="salarie_prive_non_cadre",
            age_debut=age_debut, age_liquidation=64, nombre_enfants=2,
            jour_naissance=1))
        return next((a.detail for a in resultat.avantages_appliques
                     if a.code == "surcote_parentale"), None)

    assert "3 trimestres" in surcote(24)
    assert "2 trimestres" in surcote(24 + 10 / 12)
    assert surcote(25) is None


@pytest.mark.parametrize("mois, entree, chomage, attendus", [
    # Née en janvier, 172 requis : 152 trimestres avec ceux de ses enfants, et aucun droit.
    (1, (1999, 1), (), 0),
    # 170 à l'ouverture de la fenêtre : les deux derniers de l'année.
    (1, (1993, 11), (), 2),
    # Née en juillet, 174 trimestres à soixante-quatre ans : les deux en sus sont ceux de 2033.
    (7, (1994, 1), (), 2),
    # Elle est alors au chômage : aucun n'est cotisé.
    (7, (1994, 1), (2033,), 0),
])
@pytest.mark.parametrize("commerce", [False, True])
def test_la_surcote_parentale_ne_compte_ni_deux_fois_l_annee_ni_le_chomage(
        simulateur, mois, entree, chomage, attendus, commerce):
    """La mère de deux enfants née en 1969 et partie à soixante-quatre ans a la même surcote, qu'elle
    tienne ou non un commerce depuis 2005 en plus de son emploi : une année civile ne vaut que quatre
    trimestres (R. 351-5), et le modèle, qui les comptait deux fois, lui croyait la durée requise. Seule
    compte « la durée d'assurance ayant donné lieu à cotisations à la charge de l'assuré accomplie après
    l'âge », abaissé d'un an, « et au-delà de la limite » (L. 351-1-2 et L. 351-1-2-1)."""
    def age(date) -> float:
        return date[0] - 1969 + (date[1] - mois) / 12

    metiers = [Metier(affiliation="salarie_prive_non_cadre", age_debut=age(entree))]
    if commerce:
        metiers.append(Metier(affiliation="commercant", age_debut=age((2005, 1)), cumul=True))
        if chomage:
            # Le commerce cotise l'année du chômage.
            attendus = 2
    carriere = Carriere.depuis_parcours(
        annee_naissance=1969, mois_naissance=mois, jour_naissance=1, sexe="F", nombre_enfants=2,
        age_liquidation=64.0, macro=simulateur.macro, metiers=metiers,
        interruptions={an: "chomage_non_indemnise" for an in chomage} or None)
    servie = next((a.detail for a in simulateur.scenario_actuel.calculer(carriere).avantages_appliques
                   if a.code == "surcote_parentale"), None)
    assert (servie is None) if attendus == 0 else (f"pour {attendus} trimestres" in servie)


@pytest.mark.parametrize("statut, entree, au_depart, ensuite", [
    # 172 trimestres requis, qu'elle a depuis longtemps : les trimestres civils entiers depuis juillet 2033, qui suit
    # celui de ses soixante-trois ans (D. 351-1-4), jusqu'à juin 2034, celui de ses soixante-quatre ans.
    ("salarie_prive_non_cadre", (1990, 1), 3, 4),
    # 172 trimestres fin 2033, avec les seize de ses enfants : les deux premiers de 2034.
    ("salarie_prive_non_cadre", (1995, 3), 1, 2),
    # Les douze mois d'avant ses soixante-quatre ans (L. 643-3, I), en trimestres validés.
    ("profession_liberale", (1990, 1), 3, 4),
    # Le code des pensions compte une durée : douze mois, quatre trimestres, à toute date.
    ("fonctionnaire_etat", (1990, 1), 4, 4),
])
@pytest.mark.parametrize("depart", [(2034, 6), (2034, 7), (2034, 8), (2034, 9), (2034, 11), (2034, 12), (2035, 1)])
def test_la_surcote_parentale_ne_depend_pas_du_mois_du_depart(
        simulateur, statut, entree, au_depart, ensuite, depart):
    """L'année qui précède l'âge légal est la même à toute date d'effet qui la suit : à la salariée mère de
    deux enfants née le 15 mai 1970, le modèle donnait quatre trimestres si elle partait en juillet 2034 et
    trois en août, l'année du départ ne validant que des trimestres civils entiers, qu'il étalait sur tous
    ses mois. Partie à l'âge légal, le 1er juin, elle n'a pas encore le trimestre civil en cours."""
    def age(date) -> float:
        return date[0] - 1970 + (date[1] - 5) / 12

    carriere = Carriere.depuis_parcours(
        annee_naissance=1970, mois_naissance=5, jour_naissance=15, sexe="F", nombre_enfants=2,
        age_liquidation=age(depart) - 1 / 12, macro=simulateur.macro,
        metiers=[Metier(affiliation=statut, age_debut=age(entree))])
    assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == depart
    servie = next((a.detail for a in simulateur.scenario_actuel.calculer(carriere).avantages_appliques
                   if a.code == "surcote_parentale"), None)
    attendus = au_depart if depart == (2034, 6) else ensuite
    assert servie is not None and f"pour {attendus} trimestre" in servie


@pytest.mark.parametrize("mois, depart", [(1, (2031, 7)), (3, (2031, 12))])
def test_la_surcote_parentale_compte_le_second_metier_apres_l_indemnisation(simulateur, mois, depart):
    """La mère de quatre enfants née en 1966, salariée depuis 1990 et commerçante aussi depuis 2018, est au
    chômage en 2029. Son indemnisation s'arrête à l'âge légal, où elle a la durée requise ; son commerce
    cotise toute l'année, et les douze mois d'avant cet âge donnent quatre trimestres."""
    def age(date) -> float:
        return date[0] - 1966 + (date[1] - mois) / 12

    carriere = Carriere.depuis_parcours(
        annee_naissance=1966, mois_naissance=mois, jour_naissance=1, sexe="F", nombre_enfants=4,
        age_liquidation=age(depart), macro=simulateur.macro,
        interruptions={2029: "chomage_indemnise"},
        metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=age((1990, 1))),
                 Metier(affiliation="commercant", age_debut=age((2018, 1)), cumul=True)])
    servie = next((a.detail for a in simulateur.scenario_actuel.calculer(carriere).avantages_appliques
                   if a.code == "surcote_parentale"), None)
    assert servie is not None and "pour 4 trimestres" in servie


def _trimestres_parentaux(simulateur, naissance, statut, entree, depart, enfants, **faits):
    """Les trimestres de surcote parentale d'une mère née le 1er du mois, et le résultat entier."""
    def age(date) -> float:
        return date[0] - naissance[0] + (date[1] - naissance[1]) / 12

    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance[0], mois_naissance=naissance[1], jour_naissance=1, sexe="F",
        nombre_enfants=enfants, age_liquidation=age(depart), macro=simulateur.macro,
        metiers=[Metier(affiliation=statut, age_debut=age(entree))], **faits)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    servie = next((a.detail for a in resultat.avantages_appliques
                   if a.code == "surcote_parentale"), None)
    return (0 if servie is None else int(re.search(r"pour (\d+) trimestre", servie).group(1))), resultat


@pytest.mark.parametrize("statut", ["salarie_prive_non_cadre", "salarie_agricole"])
@pytest.mark.parametrize("naissance, enfants, entree, depart, parentaux, ordinaires", [
    # Soixante-trois ans le 1er avril 2033, premier jour d'un trimestre civil qui ne compte donc pas : juillet 2033 à
    # mars 2034, le deuxième trimestre de 2034 n'étant pas fini.
    ((1970, 4), 2, (1990, 1), (2034, 5), 3, 0),
    ((1970, 4), 2, (1990, 1), (2034, 7), 4, 0),
    # 180 trimestres pour 172, atteints fin 2036 : 2037 et 2038 entiers, dont le troisième de 2037, où tombent ses
    # soixante-quatre ans, et que la surcote ordinaire, qui part du suivant, ne compte pas.
    ((1973, 8), 1, (1996, 3), (2039, 3), 3, 5),
])
def test_la_surcote_parentale_des_salaries_court_depuis_l_age_abaisse_d_un_an(
        simulateur, statut, naissance, enfants, entree, depart, parentaux, ordinaires):
    """« l'âge mentionné au premier alinéa de l'article L. 351-1-2, sous réserve qu'il soit égal ou supérieur à
    soixante-trois ans, est abaissé d'un an » (L. 351-1-2-1, depuis le 1er janvier 2025) : une seule surcote, dont les
    trimestres sont les « trimestres civils entiers suivant celui au cours duquel cet âge a été atteint »
    (D. 351-1-4). Le modèle comptait à part les douze mois d'avant l'âge légal, la rédaction de 2023 : un trimestre
    de trop à qui est née le premier jour d'un trimestre civil, un de moins à qui l'atteint en cours de trimestre."""
    servis, resultat = _trimestres_parentaux(simulateur, naissance, statut, entree, depart, enfants)
    assert servis == parentaux
    assert resultat.taux_liquidation == pytest.approx(0.5 * (1 + ordinaires * 0.0125))


@pytest.mark.parametrize("statut", ["fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"])
@pytest.mark.parametrize("mois, attendus", [(5, 1), (8, 2), (11, 3)])
def test_la_surcote_parentale_du_fonctionnaire_compte_les_mois_de_son_entree(
        simulateur, statut, mois, attendus):
    """Entrée le 1er février 1993 et partie à soixante-quatre ans, la mère de deux enfants née le 1er mai 1970 a
    quarante et un ans et trois mois de services, 165 trimestres, et huit de bonification : 173 pour 172, un en sus.
    Le modèle, qui réduisait à trois trimestres les onze mois de 1993 et à un les quatre de 2034, n'en voyait
    aucun, quand la surcote de droit commun lit ces mois."""
    servis, _ = _trimestres_parentaux(
        simulateur, (1970, mois), statut, (1993, 2), (2034, mois), 2)
    assert servis == attendus


@pytest.mark.parametrize("statut, enfants, depart, faits, attendus", [
    # Trois enfants et quinze ans de services avant 2012 : elle aurait pu partir bien avant (loi n° 2010-1330,
    # article 44).
    ("fonctionnaire_etat", 3, (2033, 7), {}, 4),
    ("fonctionnaire_territorial_hospitalier", 3, (2033, 7), {}, 4),
    # Inapte, elle aurait pu partir à soixante-deux ans (L. 351-1-5).
    ("salarie_prive_non_cadre", 2, (2033, 7), {"invalidite": {"inaptitude": True}}, 4),
    # Radiée pour invalidité à soixante-trois ans et demi : six mois depuis ses soixante-trois ans.
    ("fonctionnaire_etat", 2, (2032, 7), {"invalidite": {"radiation": {"age": 63.5}}}, 2),
])
def test_la_surcote_parentale_se_compte_avant_l_age_legal_de_la_generation(
        simulateur, statut, enfants, depart, faits, attendus):
    """L'année majorée précède « l'âge mentionné à l'article L. 161-17-2 du code de la sécurité sociale » (L. 14, IV),
    soixante-quatre ans pour la mère née en janvier 1969, et non celui d'un départ anticipé qui lui était ouvert : la
    fonctionnaire de trois enfants n'avait aucune surcote parentale, quand celle de deux enfants avait la sienne."""
    servis, _ = _trimestres_parentaux(
        simulateur, (1969, 1), statut, (1990, 1), depart, enfants, **faits)
    assert servis == attendus


@pytest.mark.parametrize("statut, attendus", [
    # Les trimestres civils entiers d'après celui de ses soixante-deux ans : le deuxième de 2026.
    ("salarie_prive_non_cadre", [1, 1, 0]),
    # Les trimestres cotisés de l'année qui précède ses soixante-trois ans, depuis janvier 2026.
    ("fonctionnaire_etat", [2, 2, 0]), ("fonctionnaire_territorial_hospitalier", [2, 2, 0]),
    ("ouvrier_etat", [2, 2, 0]), ("profession_liberale", [2, 2, 0]),
    # La pension que l'avocate demande en août part au trimestre civil suivant, le 1er octobre.
    ("avocat", [2, 0, 0])])
def test_la_surcote_parentale_suit_l_age_legal_de_la_date_d_effet(simulateur, statut, attendus):
    """Née le 1er janvier 1964 et entrée en janvier 1981, la mère de deux enfants part en carrière longue, en
    juillet, en août ou en septembre 2026. Aux pensions d'avant septembre 2026, l'âge légal de sa génération est de
    soixante-trois ans (loi n° 2023-270) ; il est ensuite de soixante-deux ans et neuf mois, sous les « soixante-trois
    ans » que les textes demandent. Hors du régime général, le modèle lisait le second à toute date, et ne servait
    rien."""
    servis = [_trimestres_parentaux(simulateur, (1964, 1), statut, (1981, 1), (2026, mois), 2)[0]
              for mois in (7, 8, 9)]
    assert servis == attendus


@pytest.mark.parametrize("statut, naissance, entree, depart, parentaux, ordinaires", [
    # Le calendrier que les cinq règlements écrivent : soixante-deux ans et neuf mois pour 1965, « lorsque celui-ci est
    # égal ou supérieur à soixante-trois ans », et trois mois de plus par génération jusqu'à soixante-quatre ans pour
    # 1970. La caisse de la SNCF l'écrit : « Vous êtes né(e) à compter du 1er janvier 1966 ».
    ("clerc_de_notaire", (1965, 6), (1985, 1), (2031, 1), 0, 11),
    ("agent_banque_de_france", (1965, 6), (1985, 1), (2031, 1), 0, 11),
    ("agent_sncf", (1965, 1), (1985, 1), (2028, 1), 0, 1),
    ("agent_sncf", (1966, 1), (1986, 1), (2029, 1), 4, 0),
    ("agent_ieg", (1966, 1), (1986, 1), (2029, 1), 4, 0),
    # Soixante-trois ans et demi le 1er juillet 2031 : juillet 2030 à juin 2031, puis juillet à décembre.
    ("clerc_de_notaire", (1968, 1), (1988, 1), (2032, 1), 4, 2),
    ("agent_banque_de_france", (1968, 1), (1988, 1), (2032, 1), 4, 2),
    ("agent_sncf", (1968, 1), (1988, 1), (2032, 1), 4, 2),
    ("agent_ieg", (1968, 1), (1988, 1), (2032, 1), 4, 2),
    # L'exemple de la caisse de la SNCF, soixante-trois ans au printemps 2033 : « 1,25% par trimestre effectué au delà ».
    ("agent_sncf", (1970, 4), (1990, 1), (2034, 4), 4, 0),
    # La conductrice de la RATP née en 1974 ouvre son droit à cinquante-deux ans et demi, en juillet 2026.
    ("agent_ratp", (1974, 1), (1994, 1), (2038, 1), 4, 0),
    # L'exemple de la CNIEG, « 16 trimestres » de soixante-trois à soixante-sept ans, pour une génération dont l'âge est
    # de soixante-quatre ans, et à temps plein : quatre avant lui et douze après.
    ("agent_ieg", (1970, 7), (1990, 1), (2037, 7), 4, 12),
    # 166 trimestres et les huit de ses enfants : deux au-delà des 172, les derniers.
    ("clerc_de_notaire", (1970, 1), (1992, 7), (2034, 1), 2, 0),
    ("agent_banque_de_france", (1970, 1), (1992, 7), (2034, 1), 2, 0),
    ("agent_ieg", (1970, 1), (1992, 7), (2034, 1), 2, 0),
    # La durée en mois : quarante et un ans et trois mois, 165 trimestres, et huit.
    ("clerc_de_notaire", (1970, 5), (1993, 2), (2034, 5), 1, 0),
    # « il convient de cumuler les périodes pour déterminer le coefficient de surcote retenu » (CNIEG, circulaire
    # n° 2024-04, § 5) : neuf mois au-delà de la durée, cinq avant soixante-quatre ans et quatre après, trois trimestres.
    ("agent_ieg", (1970, 1), (1992, 8), (2034, 5), 2, 1),
    ("clerc_de_notaire", (1970, 1), (1992, 8), (2034, 5), 2, 1),
    ("agent_banque_de_france", (1970, 1), (1992, 8), (2034, 5), 2, 1),
])
def test_la_surcote_parentale_des_regimes_speciaux(
        simulateur, statut, naissance, entree, depart, parentaux, ordinaires):
    """« la durée d'assurance ayant donné lieu à cotisations à la charge de l'assuré, accomplie l'année précédant l'âge
    mentionné » par le règlement, « lorsque celui-ci est égal ou supérieur à soixante-trois ans », et au-delà de la
    durée requise, « ouvre droit à une majoration de pension dans les mêmes conditions » que la surcote, depuis le
    1er janvier 2025 : SNCF, décret n° 2008-639, article 13, IV ; RATP, n° 2008-637, article 24, IV ; IEG, annexe 3 du
    décret n° 46-1541, article 10, IV ; clercs de notaire, n° 90-1215, article 85-1, IV ; Banque de France,
    n° 2007-262, article 33. Le modèle ne la servait à aucun des cinq."""
    faits = {"invalidite": {"services_actifs_ieg": 0}} if statut == "agent_ieg" else {}
    servis, resultat = _trimestres_parentaux(simulateur, naissance, statut, entree, depart, 2, **faits)
    assert servis == parentaux
    pension, = resultat.pensions_par_regime
    # Un seul coefficient, sur la pension au pourcentage maximal, soixante-quinze pour cent du dernier salaire. À la
    # Banque de France, les huit trimestres de bonification des enfants s'ajoutent à ceux des services : 180 pour 172 à
    # qui a fait toute sa carrière (article 31, I).
    pourcentage = 0.75
    if statut == "agent_banque_de_france":
        requis = 171 if naissance[0] == 1965 else 172
        services = 4 * (depart[0] - entree[0]) + (depart[1] - entree[1]) / 3
        pourcentage *= (min(requis, services) + 8) / requis
    dernier_salaire = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant == pytest.approx(
        dernier_salaire * pourcentage * (1 + 0.0125 * (parentaux + ordinaires)), abs=0.02)


def _coefficients_des_surcotes(pension) -> tuple[float, float]:
    """Les trimestres de surcote parentale et d'ordinaire que porte une pension au taux plein de soixante-quinze pour
    cent, lus dans son détail."""
    taux = float(re.search(r"× taux ([\d.]+)%", pension.detail).group(1))
    parentale = re.search(r"surcote parentale ([\d.]+)%", pension.detail)
    return (0 if parentale is None else round(float(parentale.group(1)) / 1.25, 2),
            round((taux / 75 - 1) / 0.0125, 2))


@pytest.mark.parametrize("metiers, faits, parentaux, ordinaires", [
    # Le droit de la conductrice s'ouvre à cinquante ans, en janvier 2016, et ses vingt-sept ans de services sont
    # faits : huit trimestres depuis soixante-deux ans.
    ([("agent_ratp", 1986)], {}, 0, 8),
    # Entrée à la Régie en janvier 2000, elle ne les a qu'en 2026 : l'âge de sa génération, soixante-trois ans.
    ([("salarie_prive_non_cadre", 1986), ("agent_ratp", 2000)], {}, 4, 4),
    # Dix-sept ans de services actifs ouvrent le droit de l'agente des IEG à cinquante-sept ans, en janvier 2023.
    ([("agent_ieg", 1986)], {"invalidite": {"services_actifs_ieg": 17}}, 0, 8),
    ([("agent_ieg", 1986)], {"invalidite": {"services_actifs_ieg": 0}}, 4, 4),
])
def test_qui_pouvait_partir_avant_2025_garde_l_age_de_la_surcote_d_avant(
        simulateur, metiers, faits, parentaux, ordinaires):
    """« Par dérogation », « l'âge d'ouverture des droits [...] pour les assurés remplissant les conditions de
    liquidation de la pension avant le 1er janvier 2025 » est celui d'avant les décrets de 2023 (RATP, décret
    n° 2008-637, article 51-1, IX ; IEG, annexe 3, article 45, I ter) : soixante-deux ans, d'où court la surcote, et
    qui n'atteint pas les soixante-trois ans que demande celle des parents. Mère de deux enfants, née le 1er janvier
    1966 et partie en janvier 2030."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1966, mois_naissance=1, jour_naissance=1, sexe="F", nombre_enfants=2,
        age_liquidation=64, macro=simulateur.macro,
        metiers=[Metier(affiliation=statut, age_debut=annee - 1966) for statut, annee in metiers], **faits)
    regime = metiers[-1][0].removeprefix("agent_")
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime if p.regime == regime)
    assert _coefficients_des_surcotes(pension) == (parentaux, ordinaires)


@pytest.mark.parametrize("statut", ["agent_banque_de_france", "clerc_de_notaire"])
def test_travailler_un_mois_de_plus_ne_fait_pas_perdre_un_trimestre_de_surcote_parentale(simulateur, statut):
    """Née le 1er avril 1970, entrée en janvier 1993 et passée au privé en janvier 2010, elle a 176 trimestres pour 172
    le 1er janvier 2035 : ceux d'avril à décembre 2034, après ses soixante-quatre ans, et le premier de 2034. Janvier et
    février 2035 n'en valident pas un cinquième au privé, et ne lui en ôtent aucun."""
    for mois in (1, 2, 3):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1970, mois_naissance=4, jour_naissance=1, sexe="F", nombre_enfants=2,
            age_liquidation=65 + (mois - 4) / 12, macro=simulateur.macro,
            metiers=[Metier(affiliation=statut, age_debut=22.75),
                     Metier(affiliation="salarie_prive_non_cadre", age_debut=39.75)])
        assert (carriere.date_liquidation.annee, carriere.date_liquidation.mois) == (2035, mois)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        assert resultat.trimestres_valides == 176
        regime = {"clerc_de_notaire": "crpcen"}.get(statut, "banque_de_france")
        pension = next(p for p in resultat.pensions_par_regime if p.regime == regime)
        assert _coefficients_des_surcotes(pension) == (1, 3), mois


@pytest.mark.parametrize("statut, naissance, depart", [
    ("agent_banque_de_france", (1970, 1), (2034, 1)), ("clerc_de_notaire", (1970, 1), (2034, 1)),
    ("agent_sncf", (1970, 1), (2034, 1)), ("agent_ratp", (1974, 1), (2038, 1))])
def test_la_surcote_parentale_des_regimes_speciaux_veut_un_trimestre_d_enfant(simulateur, statut, naissance, depart):
    """« Pour les assurés qui bénéficient d'au moins un trimestre » de bonification ou de majoration pour enfant."""
    entree = (naissance[0] + 20, 1)
    assert _trimestres_parentaux(simulateur, naissance, statut, entree, depart, 0)[0] == 0
    assert _trimestres_parentaux(simulateur, naissance, statut, entree, depart, 1)[0] == 4


def test_la_surcote_est_passee_a_1_25_pour_cent_au_1er_janvier_2009(simulateur):
    """La fiche servait 0,75 % jusqu'en 2010, la loi 1,25 % depuis 2009 — pour
    les trimestres accomplis depuis 2009, les autres gardant leur taux.

    Le taux de la loi Fillon a été relevé par la loi de financement de la
    sécurité sociale pour 2009 : deux années de liquidations recevaient ici une
    surcote deux tiers trop faible. Puis le modèle a appliqué le taux de
    l'année du départ à tous les trimestres ; il lit maintenant le taux à la
    date de chacun.
    """
    def taux(annee_liquidation):
        carriere = simulateur.carriere_simple(
            annee_naissance=annee_liquidation - 62, sexe="H",
            affiliation="salarie_prive_non_cadre", age_debut=18,
            age_liquidation=62,
        )
        resultat = simulateur.scenario_actuel.calculer(carriere)
        return next(p.detail for p in resultat.pensions_par_regime
                    if p.regime == "regime_general")

    # Le barème est DATÉ, trimestre par trimestre (D. 351-1-4, circulaire Cnav
    # 2018-04) : la période de référence part du trimestre civil qui suit
    # l'âge légal — sept trimestres pour qui part à soixante-deux ans, né en
    # janvier —, et chaque trimestre garde le taux en vigueur quand il a été
    # accompli. Parti en janvier 2009 : quatre trimestres à 0,75 % puis trois
    # à 1 % (barème de 2007-2008), 6 %. Parti en janvier 2010 : trois de 2008
    # à 0,75 % et quatre de 2009 à 1,25 %, 7,25 %. Le modèle servait 8 × 0,75 %
    # jusqu'en 2010 ; puis 8 × 1,25 % à tous, y compris aux trimestres de 2008.
    assert "taux 53.000%" in taux(2008)
    assert "taux 53.000%" in taux(2009)
    assert "taux 53.625%" in taux(2010)


def test_la_liquidation_unique_reunit_les_regimes_alignes(simulateur):
    """Une carrière moitié privée moitié agricole n'a qu'une retraite de base.

    Depuis le 1er juillet 2017, un assuré né à compter de 1953 qui a cotisé à
    deux des trois régimes alignés — régime général, salariés agricoles,
    indépendants — reçoit UNE retraite : un revenu annuel moyen formé de la
    somme des salaires et revenus d'une même année, sur les vingt-cinq
    meilleures, et une proratisation qui tient compte de tous les trimestres
    des trois régimes (`L. 173-1-2` et `R. 173-4-4-1` CSS, circulaire Cnav
    2017/27). Le modèle y arrivait pour le couple régime général /
    indépendants, par la chaîne d'absorption ; il coupait en deux la carrière
    qui passe par la MSA, dont le régime existe toujours.
    """
    def base(naissance, age, second, mois=1):
        carriere = simulateur.carriere_parcours(
            annee_naissance=naissance, mois_naissance=mois, sexe="H",
            age_liquidation=age,
            metiers=[Metier("salarie_prive_non_cadre", age_debut=22),
                     Metier(second, age_debut=42)])
        resultat = simulateur.scenario_actuel.calculer(carriere)
        return [p for p in resultat.pensions_par_regime
                if p.type_calcul != "points" and p.montant]

    # Né en 1960, parti à 64 ans : la LURA s'applique, et les deux régimes
    # alignés liquident ensemble sous les règles de la caisse qui a le dossier.
    unique = base(1960, 64, "salarie_agricole")
    assert len(unique) == 1, [p.regime for p in unique]
    assert "2 caisses liquidées ensemble" in unique[0].detail
    assert "167/167" in unique[0].detail

    # Né en 1950 : la loi ne le vise pas, et le modèle ne le réunit pas.
    assert len(base(1950, 62, "salarie_agricole")) == 2

    # Et la borne du 1er juillet 2017 est opposée au MOIS près : né en janvier
    # 1955, parti à 62 ans, la pension prend effet en janvier 2017 — la LURA
    # ne s'applique pas ; né en septembre, elle prend effet en septembre, et
    # elle s'applique.
    assert len(base(1955, 62, "salarie_agricole", mois=1)) == 2
    assert len(base(1955, 62, "salarie_agricole", mois=9)) == 1


@pytest.mark.parametrize("statut, regime", [("artisan", "rsi"), ("salarie_agricole", "msa_salaries")])
@pytest.mark.parametrize("naissance, depart, apport", [(1957, 67, 12), (1950, 65, 0)])
def test_la_liquidation_unique_compte_le_chomage_qu_un_autre_regime_valide(
        simulateur, statut, regime, naissance, depart, apport):
    """« L'ensemble des périodes d'assurance retenues pour la détermination du droit à pension dans
    l'un de ces régimes » (L. 173-1-2, I, 2°) : trois ans de chômage que le régime général valide
    entrent dans la retraite unique de qui n'y a jamais cotisé, sauf né avant 1953. Le modèle ne
    réunissait que les régimes où l'assuré avait cotisé, et les perdait."""
    def trimestres(*chomage):
        carriere = Carriere.depuis_releve(
            annee_naissance=naissance, sexe="H", jour_naissance=15, macro=simulateur.macro,
            age_liquidation=depart, releve=[
                *[{"annee": annee, "affiliation": statut, "type_periode": "emploi", "trimestres": 4,
                   "revenu": 25000.0} for annee in range(1982, 2010)],
                *[{"annee": annee, "affiliation": "salarie_prive_non_cadre", "revenu": 0.0,
                   "type_periode": "chomage_indemnise", "trimestres": 4} for annee in chomage]])
        pensions = {p.regime: p for p in simulateur.scenario_actuel.calculer(
            carriere).pensions_par_regime if p.montant and p.type_calcul != "points"}
        assert "regime_general" not in pensions
        return int(re.search(r"× (\d+)/\d+", pensions[regime].detail).group(1))

    assert trimestres() == 112
    assert trimestres(2010, 2011, 2012) == 112 + apport


def test_la_liquidation_unique_ne_recompte_pas_une_retraite_deja_obtenue(simulateur):
    """« Les droits personnels ne peuvent pas être attribués dans le cadre de la Lura, si l'assuré
    a déjà obtenu une de ses retraites personnelles, dans l'un des trois régimes visés, avant le
    1er juillet 2017 » (circulaire Cnav 2017/27, point 1.3.1). Salariée vingt ans, artisane de 1996
    à février 2017, l'assurée née en janvier 1954 prend sa retraite du régime général en mars 2017
    et demande celle des indépendants pour janvier 2018 : cette dernière ne paie que ses années
    d'artisane, 84 trimestres, et non une seconde fois celles de salariée. Hors de la liquidation
    unique, les vingt-cinq années du salaire moyen se partagent (R. 173-4-3), 25 × 80/164, soit
    douze au régime général, et 25 × 84/164, soit treize au RSI, qui reste un des « régimes » de
    l'article quand le régime général sert sa pension, depuis 2018."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1954, mois_naissance=1, jour_naissance=1, sexe="F",
        metiers=[Metier("salarie_prive_non_cadre", 22.0), Metier("artisan", 42.0)],
        age_liquidation=63 + 2 / 12, macro=simulateur.macro, demandes_de_pension={"rsi": 64.0})
    pensions = {p.regime: p.detail
                for p in simulateur.echeancier(carriere).au_depart.pensions_par_regime}
    assert "× 80/165" in pensions["regime_general"]
    assert "× 84/165" in pensions["rsi"] and "regime_general" not in pensions["rsi"]
    partage = "{} années au plus au salaire annuel moyen (R. 173-4-3)"
    assert partage.format(12) in pensions["regime_general"]
    assert partage.format(13) in pensions["rsi"]


def test_la_retraite_progressive_d_avant_juillet_2017_exclut_la_liquidation_unique(simulateur):
    """« Lorsque la retraite progressive a été attribuée, avant le 1er juillet 2017, la retraite
    définitive doit être examinée dans les mêmes conditions et ne doit pas être déterminée dans le
    cadre de la Lura » (circulaire Cnav 2017/27, point 1.3.1). Salariée de 1977 à 1996, puis
    salariée agricole, l'assurée née en janvier 1955 prend une retraite progressive en 2016 et
    part en janvier 2019 : chaque régime sert la sienne. Demandée en août 2017, la progressive
    laisse la liquidation unique aux deux."""
    def regimes(progressive):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1955, mois_naissance=1, jour_naissance=1, sexe="F",
            metiers=[Metier("salarie_prive_non_cadre", 22.0), Metier("salarie_agricole", 42.0)],
            age_liquidation=64.0, macro=simulateur.macro,
            retraite_progressive={"age": progressive, "quotite": 0.5})
        return {p.regime for p in simulateur.echeancier(carriere).au_depart.pensions_par_regime
                if p.montant and p.regime in ("regime_general", "msa_salaries")}

    assert regimes(61.0) == {"regime_general", "msa_salaries"}
    assert regimes(62 + 7 / 12) == {"msa_salaries"}


@pytest.mark.parametrize("premiere_annee", [1984, 1985])
def test_la_liquidation_unique_prend_le_salaire_de_la_mere_au_foyer(simulateur, premiere_annee):
    """« Les salaires et revenus annuels de base de chacun des régimes » (L. 173-1-2, I, 3°) : le
    salaire que la CNAF cotise au régime général pour la mère au foyer (L. 381-1) entre dans la
    moyenne, artisane ensuite ou salariée. Le modèle n'en prenait que les trimestres, et ne
    moyennait que ses onze ans d'artisane. L'année cotisée au privé, en 1984, n'y change rien."""
    def base(metier):
        carriere = Carriere.depuis_releve(
            annee_naissance=1960, sexe="F", jour_naissance=15, macro=simulateur.macro,
            age_liquidation=67, nombre_enfants=3, releve=[
                {"annee": annee, "affiliation": metier if annee >= 2005 else "salarie_prive_non_cadre",
                 "type_periode": "education_enfant" if 1985 <= annee < 2005 else "emploi",
                 "trimestres": 4, "revenu": 0.0 if 1985 <= annee < 2005 else 25000.0}
                for annee in range(premiere_annee, 2016)])
        return sum(p.montant for p in simulateur.scenario_actuel.calculer(
            carriere).pensions_par_regime if p.type_calcul != "points")

    assert base("artisan") == pytest.approx(base("salarie_prive_non_cadre"), abs=0.01)


def test_le_bareme_2007_de_la_surcote_majore_au_dela_de_65_ans(simulateur):
    """L'âge du barème de 2007-2008 est un paramètre des versions de la fiche.

    Depuis la note de décision 0009, étape 3, la fiche `surcote_regime_general`
    porte les taux de D. 351-1-4, rédaction par rédaction, et l'âge au-delà
    duquel un trimestre prend 1,25 % quel que soit son rang (« après le
    soixante-cinquième anniversaire », décret n° 2006-1611) : `age_majore`. Ce
    test tient que les versions qui le portent ont une ligne, et une seule,
    pour ces trimestres, et que la rédaction de 2004 n'en a pas.
    """
    fiche = charger_yaml(RACINE_DONNEES / "reference" / "regles" / "surcote_regime_general.yaml")
    versions = {v["id"]: v["contenu"]["parametres"] for v in fiche["versions"]}
    assert versions["loi_de_2003"]["age_majore"] is None
    for nom in ("decret_de_2006", "lfss_2009"):
        assert versions[nom]["age_majore"] == 65
        majores = [l for l in versions[nom]["lignes"] if l["apres_l_age_majore"]]
        assert [l["taux"] for l in majores] == [0.0125], (
            "le barème de 2007-2008 doit porter une ligne, et une seule, pour les "
            "trimestres acquis au-delà de l'âge majoré")
        assert {l["taux"] for l in versions[nom]["lignes"]
                if l not in majores and l["depuis"] == "2004-01-01"} == {0.0075, 0.01}


def test_la_surcote_parentale_se_cumule_avec_la_surcote_ordinaire(simulateur):
    """Les deux ne comptent pas les mêmes trimestres : l'une dans l'année qui
    précède l'âge légal, l'autre au-delà. Elles s'ajoutent sans se recouvrir."""
    commun = dict(annee_naissance=1969, sexe="F",
                  affiliation="salarie_prive_non_cadre",
                  age_debut=18, nombre_enfants=2)
    tardive = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(**commun, age_liquidation=67))
    base = next(p for p in tardive.pensions_par_regime
                if p.regime == "regime_general")
    # Taux plein majoré de la surcote ordinaire — onze trimestres civils
    # entiers entre 64 et 67 ans, celui de l'anniversaire ne comptant pas
    # (D. 351-1-4) —, puis surcote parentale de 5 %.
    assert "taux 56.875%" in base.detail
    assert "surcote parentale 5.00%" in base.detail


def test_la_surcote_parentale_du_fonctionnaire_entre_dans_le_coefficient_de_l_article_l14(
        simulateur):
    """« La majoration mentionnée au III et celle mentionnée au IV ne peuvent
    pas être cumulées » (L. 14, V, loi n° 2023-1250, article 92).

    La CNRACL lit le V période par période : les deux surcotes « ne sont pas
    cumulables au titre d'une même période », et l'agent qui surcote dans
    l'année qui précède son âge légal, puis au-delà, reçoit l'une et l'autre en
    un seul coefficient, « (4 X 1.25%) + (2 X 1.25%) = 7.5 % » de la pension
    (« Calcul de la surcote », surcote au titre des enfants, exemple 1). Son
    agent, né en 1966, a l'âge légal d'avant la suspension de 2026 ; celle-ci,
    née le 1er janvier 1969, a soixante-quatre ans sous les deux calendriers :
    quatre trimestres d'enfants de 63 à 64 ans, deux de droit commun jusqu'à
    64 ans et demi. Le moteur appliquait la surcote parentale à la pension déjà
    surcotée : 1,025 × 1,05, soit 7,625 %.
    """
    resultat = simulateur.scenario_actuel.calculer(simulateur.carriere_simple(
        annee_naissance=1969, mois_naissance=1, jour_naissance=1, sexe="F",
        affiliation="fonctionnaire_territorial_hospitalier", age_debut=21,
        age_liquidation=64.5, nombre_enfants=2))
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "cnracl")
    parentale = next(a for a in resultat.avantages_appliques
                     if a.code == "surcote_parentale")
    assert "4 trimestres" in parentale.detail
    # Deux trimestres de surcote de droit commun, de 64 ans à 64 ans et demi.
    assert resultat.taux_liquidation == pytest.approx(0.75 * (1 + 2 * 0.0125))
    avant_surcote = (pension.montant - parentale.montant) / (1 + 2 * 0.0125)
    assert pension.montant == pytest.approx(avant_surcote * (1 + 6 * 0.0125))


def test_la_surcote_parentale_du_regime_general_est_la_surcote_ouverte_un_an_plus_tot(
        simulateur):
    """Pour le parent, l'âge de la surcote « est abaissé d'un an » (L. 351-1-2-1,
    rédaction de la loi n° 2025-199) : les trimestres de l'année qui précède
    l'âge légal sont des trimestres de la surcote de L. 351-1-2, qui entrent
    dans le même coefficient que les autres, et qui se calculent comme eux « sur
    la base du montant de pension avant qu'il ne soit porté au montant
    minimum » (D. 351-2-1). Le moteur appliquait la surcote parentale à la
    pension déjà surcotée, et relevée au minimum contributif.
    """
    def calcul(trimestres, **reglages):
        resultat = simulateur.scenario_actuel.calculer(simulateur.carriere_simple(
            annee_naissance=1969, mois_naissance=1, jour_naissance=1, sexe="F",
            affiliation="salarie_prive_non_cadre", nombre_enfants=2, **reglages))
        pension = next(p for p in resultat.pensions_par_regime
                       if p.regime == "regime_general")
        parentale = next(a for a in resultat.avantages_appliques
                         if a.code == "surcote_parentale")
        assert f"{trimestres} trimestres" in parentale.detail
        return resultat, pension, parentale

    # Quinze trimestres civils entiers de 63 à 67 ans, celui de l'anniversaire ne
    # comptant pas : onze de surcote ordinaire, depuis 64 ans, et quatre avant.
    resultat, pension, parentale = calcul(4, age_debut=18, age_liquidation=67)
    assert resultat.taux_liquidation == pytest.approx(0.5 * (1 + 11 * 0.0125))
    avant_surcote = (pension.montant - parentale.montant) / (1 + 11 * 0.0125)
    assert pension.montant == pytest.approx(avant_surcote * (1 + 15 * 0.0125))

    # Une petite pension, liquidée à l'âge légal et portée au minimum
    # contributif : trois trimestres civils depuis 63 ans, 3,75 % de la pension
    # d'avant le minimum, qui s'ajoutent à lui.
    resultat, pension, parentale = calcul(3, age_debut=21, age_liquidation=64,
                                          niveau_salaire=0.3)
    assert resultat.taux_liquidation == pytest.approx(0.5)
    minimum = next(a for a in resultat.avantages_appliques
                   if a.code == "minimum_contributif")
    assert parentale.montant == pytest.approx(
        0.0375 * (pension.montant - parentale.montant - minimum.montant))


def test_le_minimum_garanti_se_compare_a_la_pension_qui_porte_les_deux_surcotes(
        simulateur):
    """« Le montant normal de votre pension est donc comparé à celui du minimum
    garanti. Dans tous les cas, c'est le montant le plus favorable qui vous est
    payé » (service des retraites de l'État, « Le minimum garanti ») : L. 17 ne
    dit que « le montant de la pension ne peut être inférieur », et la surcote
    parentale majore la pension « dans les mêmes conditions que celles prévues
    au III » (L. 14, IV). La pension normale porte les deux surcotes ; le
    minimum, quand il l'emporte, les efface l'une et l'autre. Le moteur servait
    la surcote parentale en sus du minimum garanti, et calculée sur lui.

    La fonctionnaire de la CNRACL née le 1er janvier 1969, quatre trimestres
    d'enfants et deux de droit commun, quarante-trois ans de services : le
    minimum entier.
    """
    from facade import liquidation

    garanti = simulateur.scenario_actuel.minimum_garanti

    def liquider_la_mere(niveau_salaire):
        carriere = simulateur.carriere_simple(
            annee_naissance=1969, mois_naissance=1, jour_naissance=1, sexe="F",
            affiliation="fonctionnaire_territorial_hospitalier", age_debut=21,
            age_liquidation=64.5, nombre_enfants=2, niveau_salaire=niveau_salaire)
        liquidee = liquidation.liquider(
            liquidation.demande_de_depart(carriere), liquidation.Etat(carriere),
            liquidation.Contexte(simulateur.scenario_actuel, frozenset()))
        indice, avant = next((i, p) for i, p in enumerate(liquidee.pensions.regimes)
                             if p.regime == "cnracl")
        surcote = next(e.surcote for e in liquidee.pensions.plafonds if e.indice == indice)
        # La pension de L. 13, et la même au coefficient des deux surcotes.
        normale = (avant.montant - surcote) * (1 + 6 * 0.0125)
        assert avant.montant == pytest.approx((avant.montant - surcote) * (1 + 2 * 0.0125))
        minimum = garanti.montant(carriere.annee_liquidation, 40 * 4, None,
                                  carriere.mois_liquidation)[0]
        servis = {a.code: a.montant for a in liquidee.complements.avantages}
        return (liquidee.complements.regimes[indice].montant, avant.montant, normale,
                minimum, servis)

    # Trop petite, même avec ses deux surcotes : le minimum, et lui seul.
    servie, liquidee, normale, minimum, servis = liquider_la_mere(0.3)
    assert normale < minimum
    assert servie == pytest.approx(minimum)
    assert servis["minimum_garanti"] == pytest.approx(minimum - liquidee)
    assert "surcote_parentale" not in servis

    # Sous le minimum avec la seule surcote de L. 14, III, au-dessus avec les
    # deux : la pension normale, que le minimum ne relève pas.
    servie, liquidee, normale, minimum, servis = liquider_la_mere(0.4)
    assert liquidee < minimum < normale
    assert servie == pytest.approx(normale)
    assert "minimum_garanti" not in servis
    assert servis["surcote_parentale"] == pytest.approx(normale - liquidee)


def test_la_surcote_parentale_du_liberal_entre_dans_le_coefficient_de_sa_surcote(simulateur):
    """Au régime des libéraux, la durée cotisée de l'année qui précède l'âge
    légal « ouvre droit à une majoration de pension dans les mêmes conditions
    que celles prévues à la première phrase du quatrième alinéa » de L. 643-3,
    I, la surcote, que R. 643-8 fixe à 1,25 % « par trimestre accompli » depuis
    le 1er septembre 2023 : un seul coefficient, sur la pension d'avant la
    surcote, comme au régime général. Le moteur majorait la pension surcotée.

    La libérale née le 1er janvier 1969, partie à 66 ans : sept trimestres de
    surcote, d'avril 2033 à décembre 2034, et les quatre de l'année d'avant.
    Depuis le 23 novembre 2026, la base des libéraux date ses trimestres comme
    le régime général (fiche `cnavpl_surcote`) : la période court du trimestre
    civil qui suit celui de l'âge légal, atteint le 1er janvier 2033, et non
    de l'année entière des 64 ans.
    """
    resultat = simulateur.scenario_actuel.calculer(simulateur.carriere_simple(
        annee_naissance=1969, mois_naissance=1, jour_naissance=1, sexe="F",
        affiliation="profession_liberale", age_debut=21, age_liquidation=66,
        nombre_enfants=2))
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "cnavpl")
    parentale = next(a for a in resultat.avantages_appliques
                     if a.code == "surcote_parentale")
    assert "coefficient de majoration 1.0875" in pension.detail
    assert "4 trimestres" in parentale.detail
    avant_surcote = (pension.montant - parentale.montant) / (1 + 7 * 0.0125)
    assert pension.montant == pytest.approx(avant_surcote * (1 + 11 * 0.0125))


def test_la_surcote_parentale_de_l_avocate_entre_dans_le_coefficient_de_sa_surcote(simulateur):
    """L. 653-2, I, renvoie comme L. 643-3 à la surcote, « dans les mêmes conditions », et R. 653-3 fixe « cette
    majoration » à 1,25 % « par trimestre accompli » : un seul coefficient, sur le forfait. Le modèle majorait la
    pension déjà surcotée. L'avocate née le 1er janvier 1969, installée en 1992 et partie à soixante-six ans : sept
    trimestres de surcote, d'avril 2033 à décembre 2034, et les quatre de l'année 2032."""
    servis, resultat = _trimestres_parentaux(simulateur, (1969, 1), "avocat", (1992, 1), (2035, 1), 2)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "cnbf")
    forfait = float(re.match(r"forfait ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert servis == 4
    assert pension.montant == pytest.approx(forfait * (1 + (7 + 4) * 0.0125), abs=0.02)


def test_le_minimum_de_la_banque_de_france_se_compare_a_la_pension_qui_porte_les_deux_surcotes(simulateur):
    """« le montant de la pension ne peut [...] être inférieur » au minimum garanti (règlement de la Banque de France,
    article 34), et la surcote parentale majore la pension « dans les mêmes conditions que celles prévues au premier
    alinéa » de l'article 33. Née le 1er janvier 1969 et partie en juillet 2033, l'agente a quatre trimestres au titre de
    ses deux enfants, d'octobre 2031 à septembre 2032, et trois de surcote ordinaire, d'octobre 2032, l'âge de son
    règlement, à juin 2033 : 8,75 % sur 180 cent soixante-douzièmes de soixante-quinze pour cent de son traitement."""
    garanti = simulateur.scenario_actuel.minimum_garanti

    def liquider_l_agente(niveau_salaire):
        carriere = simulateur.carriere_simple(
            annee_naissance=1969, mois_naissance=1, jour_naissance=1, sexe="F", nombre_enfants=2,
            affiliation="agent_banque_de_france", age_debut=21, age_liquidation=64.5, niveau_salaire=niveau_salaire)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        pension, = resultat.pensions_par_regime
        traitement = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
        minimum = garanti.montant(carriere.annee_liquidation, 40 * 4, None, carriere.mois_liquidation)[0]
        return (pension.montant, traitement * 0.75 * 180 / 172, minimum,
                {avantage.code for avantage in resultat.avantages_appliques})

    # Sous le minimum avec sa seule surcote ordinaire, au-dessus avec les deux : la pension.
    servie, base, minimum, servis = liquider_l_agente(0.36)
    assert base * 1.0375 < minimum < base * 1.0875
    assert servie == pytest.approx(base * 1.0875, abs=0.02)
    assert "surcote_parentale" in servis and "minimum_garanti" not in servis
    # Dessous avec les deux : le minimum, et lui seul.
    servie, base, minimum, servis = liquider_l_agente(0.28)
    assert base * 1.0875 < minimum
    assert servie == pytest.approx(minimum)
    assert "minimum_garanti" in servis and "surcote_parentale" not in servis


@pytest.mark.parametrize("enfants, pourcentage", [
    (0, 0.75),
    # Quatre trimestres de bonification par enfant né avant avril 2007.
    (1, 0.75 * 175 / 171), (2, 0.75 * 179 / 171),
    # 183 trimestres en donneraient 80,3 %.
    (3, 0.80), (4, 0.80)])
def test_les_bonifications_d_enfants_portent_la_pension_de_la_banque_de_france_a_80_pour_cent(
        simulateur, enfants, pourcentage):
    """« Ce pourcentage maximum est fixé à 75 % [...]. Il peut être porté à 80 % du chef des bonifications prévues à
    l'article 12 », un an « pour chacun de leurs enfants nés antérieurement au 1er avril 2007 » (règlement annexé au
    décret n° 2007-262, articles 12 et 31, I). Le modèle s'arrêtait à 75 %. Née le 1er janvier 1965, entrée en janvier
    1984 et partie à l'âge de sa génération, en octobre 2027, l'agente a 175 trimestres de services pour 171."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, mois_naissance=1, jour_naissance=1, sexe="F", nombre_enfants=enfants,
        affiliation="agent_banque_de_france", age_debut=19, age_liquidation=62.75)
    pension, = simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
    traitement = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant == pytest.approx(traitement * pourcentage, abs=0.02)


def test_le_minimum_de_la_sncf_se_compare_a_la_pension_qui_porte_les_deux_surcotes(simulateur):
    """« Lorsque la pension a été calculée, il convient ensuite de la comparer au minimum » (caisse de prévoyance et de
    retraite du personnel de la SNCF), et la surcote parentale majore la pension « dans les mêmes conditions » que
    l'ordinaire (décret n° 2008-639, article 13, IV). Née le 1er janvier 1966 et partie en janvier 2030, l'agente a
    quatre trimestres au titre de ses deux enfants, en 2028, et quatre de surcote ordinaire, en 2029."""
    def liquider_l_agente(niveau_salaire):
        carriere = simulateur.carriere_simple(
            annee_naissance=1966, mois_naissance=1, jour_naissance=1, sexe="F", nombre_enfants=2,
            affiliation="agent_sncf", age_debut=20, age_liquidation=64, niveau_salaire=niveau_salaire)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        pension, = resultat.pensions_par_regime
        traitement = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
        return pension.montant, traitement * 0.75, {a.code for a in resultat.avantages_appliques}

    # Dessous avec les deux surcotes : le minimum, et lui seul.
    minimum, base, servis = liquider_l_agente(0.30)
    assert base * 1.10 < minimum
    assert "minimum_pension_sncf" in servis and "surcote_parentale" not in servis
    # Sous le minimum avec sa seule surcote ordinaire, au-dessus avec les deux : la pension.
    servie, base, servis = liquider_l_agente(0.43)
    assert base * 1.05 < minimum < base * 1.10
    assert servie == pytest.approx(base * 1.10, abs=0.02)
    assert "surcote_parentale" in servis and "minimum_pension_sncf" not in servis


def test_la_surcote_parentale_du_personnel_de_la_caisse_des_mines_s_ajoute_a_l_ordinaire(simulateur):
    """Le personnel statutaire de la caisse des mines a la surcote du code des pensions, dont le IV de l'article L. 14
    majore la pension « dans les mêmes conditions que celles prévues au III » : un seul coefficient, 1,25 % par
    trimestre, sur la pension d'avant la surcote. Le modèle majorait la pension déjà surcotée. Née le 1er janvier 1969,
    entrée en janvier 1990 et partie à soixante-six ans, elle a huit trimestres après ses soixante-quatre ans, et les
    quatre de l'année 2032."""
    servis, resultat = _trimestres_parentaux(
        simulateur, (1969, 1), "agent_statutaire_canssm", (1990, 1), (2035, 1), 2)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "canssm_personnel")
    traitement = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert servis == 4
    assert pension.montant == pytest.approx(traitement * 0.75 * 180 / 172 * (1 + (8 + 4) * 0.0125), abs=0.02)


def test_les_deux_moteurs_servent_la_meme_surcote_parentale():
    """Le jumeau JavaScript de l'étape qui complète calcule la surcote
    parentale sur la même pension que le Python, celle d'avant la surcote :
    à la fonctionnaire de l'État et de la CNRACL, à la salariée, portée ou non
    au minimum contributif, à la libérale ; et il compare comme lui au minimum
    garanti la pension qui porte les deux surcotes."""
    import json
    import shutil

    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    from outils_sorties import sortie_figee

    mere = {"naissance": "1969", "naissance_mois": "1", "sexe": "F", "enfants": "2",
            "unite_revenu": "moyen", "salaire": "1"}
    requetes = [
        {**mere, "statut": "fonctionnaire_territorial_hospitalier", "debut": "21",
         "liquidation": "64.5"},
        {**mere, "statut": "fonctionnaire_etat", "debut": "21", "liquidation": "64.5"},
        {**mere, "statut": "salarie_prive_non_cadre", "debut": "18", "liquidation": "67"},
        {**mere, "statut": "salarie_prive_non_cadre", "debut": "21", "liquidation": "64",
         "salaire": "0.3"},
        {**mere, "statut": "fonctionnaire_territorial_hospitalier", "debut": "21",
         "liquidation": "64.5", "salaire": "0.3"},
        {**mere, "statut": "fonctionnaire_territorial_hospitalier", "debut": "21",
         "liquidation": "64.5", "salaire": "0.41"},
        {**mere, "statut": "profession_liberale", "debut": "21", "liquidation": "66"},
    ]
    obtenus = sortie_figee("comparer-liquidation.mjs", requetes)
    # Le minimum garanti efface la surcote parentale de la plus petite pension.
    assert all("surcote_parentale" in json.dumps(obtenu)
               for rang, obtenu in enumerate(obtenus) if rang != 4), obtenus
    assert "avec la surcote parentale" in json.dumps(obtenus[4]), obtenus[4]


# -- régimes que le barème en points fait sortir du rendement instantané -----


def test_le_regime_de_base_des_liberaux_est_calcule_en_points(simulateur):
    """525 points au plafond, 25 sur la seconde tranche : c'est un barème.

    Le régime n'attribue pas un nombre de points proportionnel à la cotisation
    mais un nombre PLAFONNÉ de points par tranche. C'est cette règle — et non
    un prix d'achat, que la caisse ne publie pas — qui convertit le revenu en
    droits, et c'est elle qui manquait au moteur.
    """
    tranches = simulateur.catalogue["cnavpl"].de_l_annee(2020)
    assert [p.points_maximum for p in tranches] == [525.0, 25.0]
    assert [p.assiette for p in tranches] == ["plafonnee", "plafonnee_5_pass"]

    carriere = simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="profession_liberale",
        age_debut=27, age_liquidation=66, niveau_salaire=2.5,
    )
    pension = next(p for p in simulateur.scenario_actuel.calculer(
        carriere).pensions_par_regime if p.regime == "cnavpl")
    assert "points × valeur de service" in pension.detail

    # Un revenu au-dessus du plafond n'ouvre pas plus de 525 points par an sur
    # la première tranche : c'est tout l'objet du plafonnement.
    riche = simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="profession_liberale",
        age_debut=27, age_liquidation=66, niveau_salaire=8.0,
    )
    # La formule s'ouvre par une parenthèse quand un coefficient d'anticipation
    # multiplie la somme de ses termes : elle se retire avant de lire le nombre.
    points_riche = float(next(p for p in simulateur.scenario_actuel.calculer(
        riche).pensions_par_regime if p.regime == "cnavpl"
    ).detail.split(" points")[0].lstrip("(").replace(",", ""))
    annees = 66 - 27
    assert points_riche < 550 * annees


def test_la_complementaire_agricole_ouvre_ses_points_a_l_assiette_minimale(simulateur):
    """L'assiette minimale ouvre 100 points par an jusqu'en 2016, 117 en 2017
    et 133 depuis 2018, et l'assiette ne descend pas plus bas (D. 732-155 du
    code rural : « égal à 100 par an pour les périodes postérieures au 31
    décembre 2002 et antérieures au 1er janvier 2017, à 117 par an pour
    l'année 2017, à 133 par an à compter de l'année 2018 »).

    Le nombre de points ne dépend pas du taux de cotisation : c'est le barème
    qui est publié, pas le prix d'achat — et c'est ce qui débloque le calcul,
    la valeur d'achat du point de RCO restant introuvable. Jusqu'au 27
    septembre 2026, le modèle servait 100 points toutes les années. Le chef
    est né le 1er janvier 1960, et part le 1er janvier 2024.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="exploitant_agricole",
        age_debut=20, age_liquidation=64, niveau_salaire=0.2, jour_naissance=1,
    )
    pension = next(p for p in simulateur.scenario_actuel.calculer(
        carriere).pensions_par_regime if p.regime == "msa_rco")
    points = float(pension.detail.split(" points")[0].replace(",", ""))
    # 2003 à 2023 inclus, au minimum : cent points de 2003 à 2016, 117 en
    # 2017, 133 de 2018 à 2023. Pas un point gratuit pour les années d'avant :
    # à ce revenu, trois trimestres validés par an ne font pas le taux plein
    # à 64 ans (voir le test suivant).
    assert points == pytest.approx(100 * 14 + 117 + 133 * 6, rel=0.01)
    assert pension.montant > 0


def test_la_base_agricole_ouvre_seize_points_au_minimum_avant_2004(simulateur):
    """Le minimum d'assiette de la retraite proportionnelle agricole est de 400
    SMIC horaires jusqu'au décret n° 2004-783, de 600 ensuite : quinze points,
    puis 22,5, au chef dont le revenu est plus bas (décret n° 90-498, article
    9, II : « 800 et 400 fois le montant du salaire minimum de croissance » ;
    décret n° 2001-584, article 11, II ; D. 731-120), « arrondi au nombre
    entier le plus proche » : 23 (R. 732-71, dernier alinéa). Jusqu'au 27
    septembre 2026, le modèle relevait le revenu à 600 SMIC dès 1990, et
    servait 22,5 points. L'année 2004, que le décret ne date pas, est prise à
    600 SMIC, comme la fiche `assiette_minimale_agricole` le déclare. Les
    quinze points sont portés à seize pour une pension prenant effet de 1994 à
    2025 (R. 732-73), depuis le 16 octobre 2026.
    """
    from facade import acquerir, compter, coordonner

    carriere = simulateur.carriere_simple(
        annee_naissance=1945, sexe="H", affiliation="exploitant_agricole",
        age_debut=45, age_liquidation=65, niveau_salaire=0.05,
    )
    actuel = simulateur.scenario_actuel
    coordination = coordonner.coordonner(actuel, carriere)
    droits = acquerir.acquerir(actuel, coordination,
                               compter.compter(actuel, coordination))
    base = {annee: points for regime, annee, points, _ in droits.points
            if regime == "msa_non_salaries"}
    assert all(base[annee] == pytest.approx(16.0) for annee in range(1990, 2004))
    assert all(base[annee] == pytest.approx(23.0) for annee in range(2004, 2010))
    assert acquerir.points_msa_retenus(15.0, 1993) == 15.0
    assert acquerir.points_msa_retenus(15.0, 2026) == 16.0

def _rco(resultat):
    """La pension de RCO et la ligne de cascade de ses points gratuits."""
    pension = next((p for p in resultat.pensions_par_regime
                    if p.regime == "msa_rco"), None)
    ligne = next((a for a in resultat.avantages_appliques
                  if a.code == "points_gratuits_rco"), None)
    return pension, ligne


def test_le_chef_d_exploitation_recoit_ses_points_gratuits_de_rco(simulateur):
    """Cent points par année de chef d'avant 2003, dans la limite de 37,5 ans
    moins les années de RCO (D. 732-154 du code rural).

    La page de la MSA l'écrit : « 100 points pour les années de chef
    d'exploitation accomplies avant le 1er janvier 2003 dans la limite de la
    différence entre 37,5 ans et le nombre d'années d'affiliation à la RCO ». Le
    modèle ne les servait pas : le chef installé en 1975 et parti en 2019 ne
    touchait que ses 1 708 points cotisés, quand le droit lui en donne 2 150 de
    plus — plus de la moitié de sa complémentaire.
    """
    scenario = simulateur.scenario_actuel

    # Des chefs nés le 1er janvier, qui partent au 1er janvier de l'année dite.
    def chef(naissance, debut, depart):
        return simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="exploitant_agricole",
            age_debut=debut, age_liquidation=depart, niveau_salaire=0.5,
            jour_naissance=1,
        )

    # Installé en 1975, parti en janvier 2019 : 28 années d'avant 2003, 16 de
    # RCO, donc 37,5 - 16 = 21,5 années retenues, 2 150 points.
    carriere = chef(1955, 20, 64)
    resultat = scenario.calculer(carriere)
    pension, ligne = _rco(resultat)
    assert "(dont 2,150.00 points gratuits)" in pension.detail
    sans_points = scenario.calculer(carriere, points_gratuits=False)
    sans, _ = _rco(sans_points)
    assert "gratuits" not in sans.detail

    # Le complément différentiel de la RCO (L. 732-63) s'ajoute aux points,
    # et comble, différentiel, ce que les points gratuits ne donnent plus : il
    # se retire des deux côtés.
    def points_seuls(calcul, rco) -> float:
        return rco.montant - sum(a.montant for a in calcul.avantages_appliques
                                 if a.code == "complement_differentiel_rco")

    # La cascade isole exactement ce que les points ajoutent à la RCO, et le
    # sous-total contributif ne les compte pas.
    assert ligne.montant == pytest.approx(
        points_seuls(resultat, pension) - points_seuls(sans_points, sans), abs=1e-6)
    assert ligne.montant > 0.5 * points_seuls(resultat, pension)
    assert resultat.pension_annuelle - resultat.total_contributif == pytest.approx(
        sum(a.montant for a in resultat.avantages_appliques), abs=1e-6)
    # Les droits acquis du scénario prospectif sont du contributif pur.
    contributif, _ = _rco(scenario.calculer(carriere, avantages_non_contributifs=False))
    assert contributif.montant == pytest.approx(points_seuls(sans_points, sans), abs=1e-9)

    # Parti en janvier 2003, avant d'avoir rien cotisé à la RCO : 44 années de
    # chef, retenues dans la limite de 37,5.
    pension, ligne = _rco(scenario.calculer(chef(1939, 20, 64)))
    assert pension.detail.startswith("3,750.00 points")
    assert "(dont 3,750.00 points gratuits)" in pension.detail

    # Liquidé en 2025 à 67 ans, sans la durée requise : le taux plein par l'âge
    # suffit depuis le 1er septembre 2023 (loi n° 2023-270, art. 18, VI). Quinze
    # années d'avant 2003, 22 de RCO : 15 retenues, sous le plafond de 15,5.
    pension, _ = _rco(scenario.calculer(chef(1958, 30, 67)))
    assert "(dont 1,500.00 points gratuits)" in pension.detail

    # Liquidé en 2019 à 64 ans sans la durée requise : avant le 1er septembre
    # 2023, il fallait l'avoir réunie. Huit années d'avant 2003, rien.
    pension, ligne = _rco(scenario.calculer(chef(1955, 40, 64)))
    assert "gratuits" not in pension.detail and ligne is None

    # Dix années de chef, de 1975 à 1984, puis salarié : il manque les dix-sept
    # ans et demi comme chef que demande D. 732-151, et rien n'est attribué.
    carriere = simulateur.carriere_parcours(
        annee_naissance=1955, sexe="H", age_liquidation=64,
        metiers=[Metier("exploitant_agricole", 20, 0.5),
                 Metier("salarie_prive_non_cadre", 30, 0.8)],
    )
    resultat = scenario.calculer(carriere)
    assert _rco(resultat) == (None, None)


def test_le_ministre_du_culte_remunere_cotise_a_l_arrco_sur_le_forfait(simulateur):
    """L'Arrco depuis 2006 pour qui perçoit une rémunération individuelle.

    « Ces dispositions sont applicables aux personnes mentionnées à l'article
    L. 382-15 qui bénéficient d'un revenu d'activité perçu individuellement »
    (L. 921-1, complété par la loi n° 2005-1579, art. 75, VII). La CAVIMAC
    recouvre la cotisation sur le SMIC mensuel, l'assiette forfaitaire de
    toutes ses cotisations (circulaire n° 2026/03). Le statut confondait le
    ministre rémunéré et le religieux qui vit de sa communauté, et ne routait
    l'Arrco à aucun des deux.
    """
    affiliations = simulateur.affiliations
    assert affiliations.regimes("ministre_du_culte", 2005) == ("cavimac",)
    assert affiliations.regimes("ministre_du_culte", 2006) == ("cavimac", "arrco_cultes")
    assert affiliations.regimes("membre_congregation", 2026) == ("cavimac",)

    scenario = simulateur.scenario_actuel

    # Né le 1er janvier 1961, il part le 1er janvier 2026.
    def rco(statut, niveau):
        carriere = simulateur.carriere_simple(
            annee_naissance=1961, sexe="H", affiliation=statut, age_debut=25,
            age_liquidation=65, niveau_salaire=niveau, jour_naissance=1,
        )
        return next((p for p in scenario.calculer(carriere).pensions_par_regime
                     if p.regime == "arrco_cultes"), None)

    assert rco("membre_congregation", 1.0) is None
    pension = rco("ministre_du_culte", 0.5)
    # Le forfait : le revenu déclaré n'entre pas dans l'assiette.
    assert rco("ministre_du_culte", 2.0).montant == pytest.approx(pension.montant, abs=1e-9)
    # Parti en janvier 2026 : vingt années, de 2006 à 2025, de 1 820 heures de
    # SMIC à 7,5 % puis 7,87 %, achetées au prix de l'Arrco puis de
    # l'Agirc-Arrco, dont les points sont empruntés. Le SMIC est celui de
    # chaque mois (R. 382-89, circulaire de la CAVIMAC n° 2025/01) : le barème
    # de janvier, puis les relèvements en cours d'année, (mois, valeur), des
    # décrets et arrêtés lus (tests/test_cultes_smic_du_mois.py).
    releves = {2006: {7: 8.27}, 2007: {7: 8.44}, 2008: {5: 8.63, 7: 8.71},
               2009: {7: 8.82}, 2011: {12: 9.19}, 2012: {7: 9.40}, 2021: {10: 10.48},
               2022: {5: 10.85, 8: 11.07}, 2023: {5: 11.52}, 2024: {11: 11.88}}

    def smic_des_mois(annee):
        smic, somme = simulateur.macro.smic_horaire(annee), 0.0
        for mois in range(1, 13):
            smic = releves.get(annee, {}).get(mois, smic)
            somme += smic
        return somme / 12

    attendus = 0.0
    for annee in range(2006, 2026):
        periode = simulateur.catalogue["arrco_cultes"].de_l_annee(annee)[0]
        reference, appel, _ = scenario.valeurs_point.achat(periode.points_de, annee)
        echelle, _ = scenario.conversions_points.echelle(periode.points_de, annee, 2026)
        attendus += (1820 * smic_des_mois(annee)
                     * periode.taux_cotisation_retraite / (appel * reference) * echelle)
    points = float(pension.detail.split(" points")[0].replace(",", ""))
    assert points == pytest.approx(attendus, abs=0.005)
    assert attendus > 1000


# -- minimum contributif, désormais sourcé dans le code ----------------------


def test_le_minimum_contributif_distingue_le_montant_majore(simulateur):
    """Deux montants, pas un : le majoré vaut près d'un cinquième de plus.

    Le majoré ne récompense que les périodes COTISÉES. Le modèle servait le
    montant de base à tout le monde — c'est-à-dire le plus faible des deux, et
    précisément pas celui qui s'applique à la carrière complète que le minimum
    est fait de protéger.
    """
    minimum = simulateur.scenario_actuel.minimum_contributif
    base, majore, plafond, _ = minimum.valeurs(2025)

    assert majore > base * 1.15
    # Les montants de la circulaire Cnav 2025/8, qui a corrigé ceux de la
    # 2024/40 : le dépôt portait ceux-là, 747,69 € et un plafond de 1 394,86 €.
    assert base == pytest.approx(747.47 * 12, abs=0.05)
    assert majore == pytest.approx(893.39 * 12, abs=0.05)
    assert plafond == pytest.approx(1394.44 * 12)


def test_le_minimum_contributif_suit_chaque_revalorisation(simulateur):
    """Le montant en vigueur le premier jour du mois de la date d'effet.

    Le dépôt ne portait que six ANCRES, reliées par les prix : le majoré de 2004
    sortait 7,9 % trop haut, celui de 2019 4,7 %. Il porte désormais chaque
    revalorisation que la Cnav a appliquée depuis le 1er avril 1983 — au 1er
    janvier, au 1er juillet, au 1er avril ou au 1er octobre selon les années.
    """
    minimum = simulateur.scenario_actuel.minimum_contributif
    # 1984 : le 1er janvier, puis le 1er juillet (26 875,20 F, 27 466,44 F).
    assert minimum.valeurs(1984, 6)[0] == pytest.approx(26_875.20 / 6.55957)
    assert minimum.valeurs(1984, 7)[0] == pytest.approx(27_466.44 / 6.55957)
    # 2009 : le 1er avril, et non le 1er janvier.
    assert minimum.valeurs(2009, 3)[:2] == pytest.approx((7013.87, 7664.23))
    assert minimum.valeurs(2009, 4)[:2] == pytest.approx((7084.00, 7740.87))
    # 2019 : 636,56 € et 695,59 € par mois, et non les 8 741 € que projetaient
    # les prix depuis l'ancre de 2008.
    assert minimum.valeurs(2019, 6)[:2] == pytest.approx((7638.78, 8347.09))

    # Depuis 2024, le 1er janvier, « d'un taux au moins égal à l'évolution,
    # depuis le 1er janvier précédent, du salaire minimum de croissance »
    # (L. 351-10) : 1,0337, 1,0197, 1,0118 puis 1,0408 (circulaires 2024/3,
    # 2025/8, 2025/33 et 2026/43), sur le mensuel arrondi au centime.
    for annee, coefficient in ((2024, 1.0337), (2025, 1.0197), (2026, 1.0118), (2027, 1.0408)):
        avant = minimum.valeurs(annee - 1, 12)
        apres = minimum.valeurs(annee, 1)
        assert apres[0] / avant[0] == pytest.approx(coefficient, abs=1e-4), annee
        assert apres[1] / avant[1] == pytest.approx(coefficient, abs=1e-4), annee

    # Le plafond suit le SMIC à chacun de ses relèvements : le 1er novembre
    # 2024, le 1er juin et le 1er décembre 2026 (circulaires 2026/16 et
    # 2026/38), et non au 1er janvier seul.
    assert minimum.valeurs(2024, 10)[2] == pytest.approx(1367.51 * 12)
    assert minimum.valeurs(2024, 11)[2] == pytest.approx(1394.44 * 12)
    assert minimum.valeurs(2026, 5)[2] == pytest.approx(1410.89 * 12)
    assert minimum.valeurs(2026, 11)[2] == pytest.approx(1444.89 * 12)
    assert minimum.valeurs(2026, 12)[2] == pytest.approx(1468.00 * 12)

    # Au-delà du dernier montant publié, le SMIC de chaque année traversée.
    macro = simulateur.macro
    connu, porte = minimum.valeurs(2027, 1), minimum.valeurs(2029, 1)
    assert porte[0] == pytest.approx(connu[0] * macro.coefficient_smic(2027, 2029))
    assert porte[1] == pytest.approx(connu[1] * macro.coefficient_smic(2027, 2029))


def test_les_montants_sont_ceux_que_la_cnav_a_servis(simulateur):
    """Les ancres du code au centime, et ce que l'État a rappelé.

    Le fichier porte les ancres certifiées depuis la base LEGI — R. 351-25
    pour 1983, D. 351-2-1 pour 2004, 2006, 2008 et septembre 2023 — et entre
    elles le barème de la Cnav, que le récupérateur refuse s'il ne les redonne
    pas. La réponse ministérielle à la question écrite n° 32630 recoupe 2020 à
    un centime près par mois : 642,93 €, 702,55 € et un plafond de 1 191,57 €
    (le barème : 702,54 € et 1 191,56 €).
    """
    minimum = simulateur.scenario_actuel.minimum_contributif
    ancres = {
        (1983, 4): (26_400 / 6.55957, None),
        (2004, 1): (6511.06, 6706.39),
        (2006, 1): (6760.82, 7172.54),
        (2008, 1): (6958.21, 7603.41),
        (2023, 9): (8509.61, 10170.86),
    }
    for (annee, mois), (base, majore) in ancres.items():
        lu = minimum.valeurs(annee, mois)
        assert lu[0] == pytest.approx(base), (annee, mois)
        if majore is not None:
            assert lu[1] == pytest.approx(majore), (annee, mois)
    base, majore, plafond, _ = minimum.valeurs(2020, 6)
    assert (base / 12, majore / 12, plafond / 12) == pytest.approx(
        (642.93, 702.55, 1191.57), abs=0.015)


def test_une_reforme_ne_glisse_pas_dans_le_passe(simulateur):
    """Chaque marche reste à sa date, et rien n'existe avant sa création.

    La réforme du 14 avril 2023 a relevé le majoré de 100 € par mois au 1er
    septembre 2023 ; le décret n° 2007-1899, de 4,1 % au 1er janvier 2008, que
    l'ancre « 2007 » du dépôt faisait glisser d'un an. Le majoré n'existe que
    depuis 2004, le minimum que depuis le 1er avril 1983, le plafond
    d'écrêtement que depuis 2012 : le dépôt les servait dès 1983.
    """
    minimum = simulateur.scenario_actuel.minimum_contributif
    assert minimum.valeurs(2023, 8)[1] == pytest.approx(8970.86)
    assert minimum.valeurs(2023, 9)[1] == pytest.approx(10170.86)
    assert minimum.valeurs(2007, 12)[1] == pytest.approx(7301.64)
    assert minimum.valeurs(2008, 1)[1] == pytest.approx(7603.41)
    base, majore, plafond, _ = minimum.valeurs(2003, 12)
    assert (majore, plafond) == (base, 0.0)
    assert minimum.valeurs(2011, 12)[2] == 0.0
    assert minimum.valeurs(1983, 3)[:3] == (0.0, 0.0, 0.0)


def test_la_regle_du_minimum_suit_la_date_d_effet(simulateur):
    """Huit versions, que la fiche ``minimum_contributif`` date et que le
    moteur lit : chaque bascule se joue au premier jour de son mois."""
    minimum = simulateur.scenario_actuel.minimum_contributif
    bascules = {
        # date d'effet : (existe, majoration, seuil, plafond AVPF, écrêtement,
        #                 cumul des minima, durée tous régimes)
        "1983-03-01": (False, "aucune", None, 0, False, False, False),
        "1983-04-01": (True, "aucune", None, 0, False, False, False),
        "1984-12-01": (True, "aucune", None, 0, False, True, False),
        "2004-01-01": (True, "sans_distinction", None, 0, False, False, True),
        "2005-06-01": (True, "sans_distinction", None, 0, False, False, True),
        "2005-07-01": (True, "periodes_cotisees", None, 0, False, False, True),
        "2009-03-01": (True, "periodes_cotisees", None, 0, False, False, True),
        "2009-04-01": (True, "periodes_cotisees", 120, 0, False, False, True),
        "2012-01-01": (True, "periodes_cotisees", 120, 0, True, False, True),
        "2023-08-01": (True, "periodes_cotisees", 120, 0, True, False, True),
        "2023-09-01": (True, "periodes_cotisees", 120, 24, True, False, True),
    }
    champs = ("existe", "majoration", "seuil_trimestres_cotises", "plafond_avpf",
              "ecretement", "cumul_des_minima", "duree_tous_regimes")
    for jour, attendu in bascules.items():
        regle = minimum.regle(jour)
        assert tuple(regle[c] for c in champs) == attendu, jour


def _eligible(regime: int, cotisee_regime: int, proratisation: int, requis: int,
              autres: int = 0, cotisee_autres: int = 0):
    """Un régime porteur du minimum, tel que la circulaire le décrit."""
    from retraite_notionnelle.types_du_pont.droit import EligibleMinimum

    return EligibleMinimum(
        indice=0, prorata_assurance=regime / proratisation,
        prorata_cotise=min(cotisee_regime, proratisation) / proratisation,
        taux_plein=True, duree_regime=regime, cotisee_regime=cotisee_regime,
        proratisation=proratisation, requis=requis,
        duree_tous_regimes=regime + autres,
        cotisee_tous_regimes=cotisee_regime + cotisee_autres)


def test_les_exemples_des_circulaires_de_2005_et_2009_sont_rejoues():
    """Les huit exemples chiffrés des circulaires Cnav 2005/30 (points 511 à
    513) et 2009/17 (point 22), au centime : les circulaires tronquent, le
    modèle arrondit.

    Les montants entiers sont ceux du 1er janvier 2005 (6 641,28 € et
    6 840,51 € par an) et du 1er septembre 2008 (584,48 € et 638,68 € par
    mois). Un assuré né en 1945 a une durée de proratisation de 154 trimestres
    et une durée requise de 160 ; né en 1949, 161 et 161 ; né en 1944, 152.
    """
    base, majore = 6641.28, 6840.51
    cas_2005 = [
        # (régime, dont cotisés, autres régimes, dont cotisés) : minimum majoré
        ((162, 156, 0, 0), 6840.51),      # 511, exemple 1
        ((140, 140, 0, 0), 6218.63),      # 511, exemple 2 (inapte)
        ((140, 40, 0, 0), 6089.26),       # 511, exemple 3 (inapte)
        ((100, 90, 56, 54), 4428.94),     # 512, régime agricole
        ((60, 50, 140, 130), 2052.14),    # 5132, professions libérales
        ((142, 110, 30, 30), 5632.43),    # 5133, artisans
    ]
    for (regime, cotise, autres, cotise_autres), attendu in cas_2005:
        eligible = _eligible(regime, cotise, 154, 160, autres, cotise_autres)
        plancher = completer.plancher_du_regime(eligible, base, majore, True, True)
        assert plancher == pytest.approx(attendu, abs=0.03), (regime, cotise, autres)

    # 2009/17 : le seuil de 120 trimestres cotisés, tous régimes.
    regle = {"majoration": "periodes_cotisees", "seuil_trimestres_cotises": 120}
    base, majore = 584.48, 638.68
    poly = _eligible(100, 90, 161, 161, 56, 54)
    assert completer.majoration_ouverte(regle, 144)
    assert completer.plancher_du_regime(poly, base, majore, True, True) == pytest.approx(
        393.32, abs=0.01)
    mono = _eligible(150, 118, 152, 160)
    assert not completer.majoration_ouverte(regle, 118)
    assert completer.plancher_du_regime(mono, base, majore, False, True) == pytest.approx(
        576.78, abs=0.01)


def test_la_majoration_de_2004_ne_distinguait_pas_les_periodes_cotisees():
    """De janvier 2004 à juin 2005, « le montant afférent aux périodes
    cotisées » à toute pension au taux plein, au prorata de la durée
    d'assurance (lettre ministérielle du 25 mars 2004, point 2) ; pour un
    pluriactif au-delà de 160 trimestres, au prorata de la durée du régime sur
    la durée tous régimes."""
    regle = {"majoration": "sans_distinction"}
    base, majore = 6511.06, 6706.39
    mono = completer.selon_la_regle(_eligible(140, 40, 152, 160), regle)
    assert completer.plancher_du_regime(mono, base, majore, True, True) == pytest.approx(
        majore * 140 / 152)
    poly = completer.selon_la_regle(_eligible(60, 10, 152, 160, 140, 130), regle)
    assert completer.plancher_du_regime(poly, base, majore, True, True) == pytest.approx(
        majore * 60 / 200)


def test_la_majoration_compte_l_avpf_depuis_septembre_2023(simulateur):
    """Depuis le 1er septembre 2023, les trimestres d'AVPF et d'AVA comptent
    parmi les périodes cotisées de la majoration, pour le seuil de 120
    trimestres comme pour son prorata, dans la limite de 24 (L. 351-10,
    D. 351-2-2, circulaire Cnav 2024/28, point 3.3). Le dépôt ne comptait que
    les trimestres cotisés : une mère qui a élevé ses enfants dix-huit ans sous
    l'AVPF n'avait pas les 120 trimestres, ni donc la majoration."""
    moteur = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1962, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=20, age_liquidation=64.5, niveau_salaire=0.3, profil_carriere="plat",
        interruptions={annee: "education_enfant" for annee in range(1985, 2003)},
    )
    cotises = facade.trimestres_cumules(carriere, [
        ligne for ligne in carriere.lignes
        if facade.commun.ligne_cotisee(moteur, carriere, ligne)
        and ligne.annee <= carriere.annee_liquidation])
    assert completer.avpf_retenue(moteur, carriere, 24) == 24
    assert completer.avpf_retenue(moteur, carriere, 0) == 0
    assert cotises < 120 <= cotises + 24
    resultat = simulateur.simuler(carriere).actuel
    minimum = [a for a in resultat.avantages_appliques if a.code == "minimum_contributif"]
    assert minimum and "majoration des périodes cotisées comprise" in minimum[0].detail


# -- mortalité observée avant 1986 -------------------------------------------


def test_les_quotients_observes_remontent_avant_eurostat(simulateur):
    """Eurostat s'arrête à 1986 ; l'INED, lui, remonte au XIXe siècle.

    `docs/limites.md` tenait la Human Mortality Database pour la seule source à
    remonter plus haut, et donc la série pour hors de portée puisqu'elle exige
    une inscription. Les tables de Vallin et Meslé, que l'INED sert librement,
    la remplacent : le modèle a désormais de vrais quotients là où il n'avait
    que sa loi de Gompertz-Makeham.
    """
    quotients = simulateur.mortalite._quotients_observes
    assert quotients is not None

    annees = sorted({annee for annee, _ in quotients})
    assert annees[0] <= 1899
    assert 1950 in annees and 1985 in annees and 2020 in annees

    # Avant 1986, les âges vont jusqu'à 104 ans : le raccord paramétrique ne
    # sert plus sur ces années-là.
    ages_1950 = quotients[(1950, "H")]
    assert max(ages_1950) >= 104
    # Un quotient reste une probabilité, et croît en tendance avec l'âge.
    assert all(0 < q <= 1 for q in ages_1950.values())
    assert ages_1950[90] > ages_1950[60] > ages_1950[30]

    # Et le moteur les emploie : la survie d'une année couverte ne passe plus
    # par la loi paramétrique.
    attendu = 1.0 - ages_1950[70]
    assert simulateur.mortalite.survie_annuelle(70, 1950, "H") == pytest.approx(attendu)


# -- ce que le droit positif fait, et que l'étalon ne faisait pas -------------


def test_le_salaire_de_reference_ne_retient_que_les_annees_du_regime(simulateur):
    """Un régime ne liquide que ce qui lui a été déclaré.

    Le salaire de référence portait sur TOUTE la carrière, régime par régime
    confondu : un polypensionné passé de la fonction publique au privé
    liquidait sa pension civile sur son dernier salaire privé — pendant que le
    prorata de durée, lui, restait celui du régime. Le modèle rapportait donc
    une part de carrière publique à une assiette qui ne l'était pas.
    """
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere
    from facade import Carriere

    publiques = [AnneeCarriere(annee=a, revenu=20_000.0,
                               affiliation="fonctionnaire_etat")
                 for a in range(1980, 2000)]
    privees = [AnneeCarriere(annee=a, revenu=60_000.0,
                             affiliation="salarie_prive_cadre")
               for a in range(2000, 2022)]

    melangee = simulateur.scenario_actuel.calculer(Carriere(
        annee_naissance=1960, sexe="H", lignes=publiques + privees,
        age_liquidation=62,
    ))
    publique_seule = simulateur.scenario_actuel.calculer(Carriere(
        annee_naissance=1960, sexe="H", lignes=list(publiques), age_liquidation=62,
    ))

    pension = {p.regime: p for p in melangee.pensions_par_regime}
    seule = {p.regime: p for p in publique_seule.pensions_par_regime}
    # Même assiette des deux côtés : la pension civile ne connaît que le
    # traitement des années passées dans la fonction publique — celui de 1999.
    # Radié à la fin de 1999 et payé en 2022, c'est une pension DIFFÉRÉE : son
    # traitement suit le point jusqu'en 2003, la péréquation, puis les
    # revalorisations des pensions jusqu'à la mise en paiement (L. 25 du code
    # des pensions). Le test attendait 22 361,92 €, le point jusqu'en 2022.
    assert "SR 25,484.49 €" in pension["fonction_publique_etat"].detail
    assert "SR 25,484.49 €" in seule["fonction_publique_etat"].detail
    # Et le salaire annuel moyen du régime général ne connaît que les années
    # privées : y verser les années publiques, plus faibles, l'abaissait.
    privee_seule = simulateur.scenario_actuel.calculer(Carriere(
        annee_naissance=1960, sexe="H", lignes=list(privees), age_liquidation=62,
    ))
    reference = {p.regime: p for p in privee_seule.pensions_par_regime}
    assert (pension["regime_general"].detail.split("×")[0]
            == reference["regime_general"].detail.split("×")[0])


def test_les_annees_posterieures_a_la_liquidation_n_ouvrent_rien(simulateur):
    """On ne cotise pas après être parti.

    La boucle d'acquisition ne bornait pas à l'année de liquidation : des
    années postérieures achetaient des points et validaient des trimestres,
    ce qui annulait jusqu'à la décote de qui, précisément, part tôt.
    """
    from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere
    from facade import Carriere

    avant = [AnneeCarriere(annee=a, revenu=40_000.0,
                           affiliation="salarie_prive_non_cadre")
             for a in range(1985, 2022)]
    apres = [AnneeCarriere(annee=a, revenu=40_000.0,
                           affiliation="salarie_prive_non_cadre")
             for a in range(2022, 2030)]

    # Né le 1er janvier 1960, il part le 1er janvier 2022 : aucun mois de 2022
    # n'est travaillé.
    borne = simulateur.scenario_actuel.calculer(Carriere(
        annee_naissance=1960, sexe="H", lignes=list(avant), age_liquidation=62,
        jour_naissance=1))
    prolongee = simulateur.scenario_actuel.calculer(Carriere(
        annee_naissance=1960, sexe="H", lignes=avant + apres, age_liquidation=62,
        jour_naissance=1))

    assert borne.pension_annuelle == pytest.approx(prolongee.pension_annuelle)
    assert borne.trimestres_valides == prolongee.trimestres_valides


def test_la_decote_de_la_fonction_publique_est_celle_de_l_article_l14(simulateur):
    """Ni le coefficient du privé, ni son âge d'annulation.

    Trois écarts, tous dans le même sens. La décote n'existe qu'à compter de
    2006 ; son coefficient monte d'un huitième de point par an, de 0,125 % en
    2006 à 1,25 % en 2015 ; et son âge d'annulation n'est pas un âge en propre
    mais la LIMITE D'ÂGE du grade, diminuée d'un nombre décroissant de
    trimestres jusqu'en 2020.
    """
    scenario = simulateur.scenario_actuel

    # 2005 : la décote n'existe pas encore dans la fonction publique.
    carriere = simulateur.carriere_simple(
        annee_naissance=1945, sexe="H", affiliation="fonctionnaire_etat",
        age_debut=25, age_liquidation=60, niveau_salaire=1.2,
    )
    resultat = scenario.calculer(carriere)
    assert resultat.trimestres_valides < resultat.trimestres_requis
    assert resultat.taux_liquidation == pytest.approx(0.75)

    # 2012 : coefficient de 0,875 %, âge d'annulation à la limite d'âge moins
    # huit trimestres — 63 ans et neuf mois pour la génération 1952, dont la
    # limite d'âge est de 65 ans et neuf mois.
    periode = simulateur.catalogue["fonction_publique_etat"].a_la_date("2012-01-01")
    carriere = simulateur.carriere_simple(
        annee_naissance=1952, sexe="H", affiliation="fonctionnaire_etat",
        age_debut=25, age_liquidation=60, niveau_salaire=1.2,
    )
    coefficient, age_annulation, _ = liquider.decote_opposable(scenario, periode, carriere, 2012)
    assert coefficient == pytest.approx(0.00875)
    assert age_annulation == pytest.approx(65.75 - 2.0)

    # 2020 : la montée en charge est finie, l'âge d'annulation EST la limite
    # d'âge et le coefficient vaut 1,25 %.
    periode = simulateur.catalogue["fonction_publique_etat"].a_la_date("2020-01-01")
    carriere = simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="fonctionnaire_etat",
        age_debut=25, age_liquidation=60, niveau_salaire=1.2,
    )
    coefficient, age_annulation, _ = liquider.decote_opposable(scenario, periode, carriere, 2020)
    assert coefficient == pytest.approx(0.0125)
    assert age_annulation == pytest.approx(67.0)


def test_le_marin_parti_avant_cinquante_cinq_ans_plafonne_a_vingt_cinq_annuites(
        simulateur):
    """L'âge y borne la durée, et c'est le seul régime où cela se voit.

    Article R. 13 du code des pensions de retraite des marins : « le maximum
    des annuités liquidables dans les pensions d'ancienneté dont la liquidation
    est demandée avant cinquante-cinq ans est fixé à vingt-cinq annuités ».
    Trente ans de mer ne valent donc pas 60 % du salaire forfaitaire à cinquante
    ans, mais 50 %.
    """
    scenario = simulateur.scenario_actuel
    avant = scenario.calculer(simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="marin",
        age_debut=20, age_liquidation=54, niveau_salaire=1.0,
    ))
    apres = scenario.calculer(simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="marin",
        age_debut=20, age_liquidation=55, niveau_salaire=1.0,
    ))
    assert "100/150" in avant.pensions_par_regime[0].detail
    assert "140/150" in apres.pensions_par_regime[0].detail
    # Le plafond ne joue que sous l'âge : la pension de cinquante-cinq ans vaut
    # plus de la moitié de plus, pour une année de mer de plus.
    assert apres.pension_annuelle > avant.pension_annuelle * 1.35


def test_les_droits_acquis_du_marin_comptent_toutes_ses_annuites(simulateur):
    """Le plafond de vingt-cinq annuités ne frappe que la pension « dont la
    liquidation est demandée avant cinquante-cinq ans » (R. 13) : c'est l'âge qu'il
    pénalise. Des droits valorisés à une date, sans pénalité d'âge, comptent les
    trente-quatre ans de mer, à cinquante-quatre ans : 136 trimestres, 68 % du
    salaire forfaitaire et non 50 %. Les comptes notionnels qui reprennent les
    droits acquis lui en retiraient un quart."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1960, sexe="H", affiliation="marin",
        age_debut=20, age_liquidation=54, niveau_salaire=1.0)
    scenario = simulateur.scenario_actuel
    demandee = scenario.calculer(carriere).pensions_par_regime[0]
    acquise = scenario.calculer(carriere, ignorer_penalite_age=True).pensions_par_regime[0]
    assert "100/150" in demandee.detail and "136/150" in acquise.detail
    assert acquise.montant == pytest.approx(demandee.montant * 136 / 100)


def test_le_marin_cotise_et_liquide_sur_le_forfait_de_sa_categorie(simulateur):
    """R. 11 : la pension est calculée sur « le salaire forfaitaire de la
    catégorie dans laquelle le marin a été classé », non sur sa paie.

    Un marin à 40 000 € en 2024 est de treizième catégorie, 41 467,86 € ; c'est
    ce forfait, et non les 40 000 €, que le compte notionnel reçoit et que le
    scénario 1 liquide.
    """
    # Profil plat : ce test vise la GRILLE des forfaits, et un marin à
    # 40 000 € doit tomber dans la treizième catégorie. Le défaut déformerait
    # ce salaire avec l'âge et le ferait changer de catégorie.
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H", affiliation="marin",
        age_debut=20, age_liquidation=60, niveau_salaire=1.0,
        profil_carriere="plat", jour_naissance=1,
    )
    ligne = carriere.ligne(2024)
    forfait = simulateur.scenario_actuel.grilles.forfait(
        "marins", 2024, ligne.revenu_annualise,
        facade.SALAIRE_MOYEN,
    )
    assert forfait[1] == 13
    assert forfait[0] == pytest.approx(41467.86)
    assert abs(ligne.revenu - 40000.0) < 2000.0
    cotisation = simulateur.constructeur.cotisation_annuelle(carriere, 2024)
    assert cotisation.assiette_retenue == pytest.approx(41467.86)
    actuel = simulateur.scenario_actuel.calculer(carriere)
    assert "150/150" in actuel.pensions_par_regime[0].detail
    # 2 % par annuité, 37,5 annuités : 75 % du forfait de la dernière année de
    # mer, 2024 — né le 1er janvier 1965, le marin part en janvier 2025 —,
    # ramené en euros de 2025.
    forfait_depart = forfait[0] * simulateur.macro.coefficient_prix(2024, 2025)
    assert actuel.pension_annuelle == pytest.approx(0.75 * forfait_depart, rel=1e-6)


def test_les_points_carmf_d_avant_1991_valent_un_tiers_de_plus(simulateur):
    """Statuts de la CARMF : les points acquis avant la réforme de 1991 sont
    servis affectés d'un coefficient de 1,33."""
    conversions = simulateur.scenario_actuel.conversions_points
    assert conversions.echelle("carmf_complementaire", 1985, 2020)[0] == pytest.approx(1.33)
    assert conversions.echelle("carmf_complementaire", 1995, 2020)[0] == 1.0
    assert conversions.echelle("carmf_complementaire", 1985, 1990)[0] == 1.0


def test_la_decote_des_regimes_speciaux_arrive_quatre_ans_apres(simulateur):
    """La réforme de 2008 leur donne la décote de la fonction publique, en 2010.

    Le V des décrets de réforme est écrit mot pour mot à l'identique dans les
    six régimes concernés : « le coefficient de minoration […] n'est applicable
    qu'aux personnes remplissant les conditions […] à compter du 1er juillet
    2010 […] il est fixé par trimestre manquant à un dixième du taux prévu ».
    Servir 1,25 % dès 2009, comme le faisaient les fiches, c'est décoter dix
    fois trop — et retirer un quart de la pension au lieu d'un quarantième.

    Et le barème se lit à l'année où l'assuré RÉUNIT LES CONDITIONS — l'âge
    d'ouverture du régime —, non à celle du départ : c'est la lettre du texte,
    et c'est ce que la confrontation de la pension civile à
    OpenFisca-France-Pension a fait voir. Chaque contrôle prend donc l'agent
    dont le droit s'ouvre l'année visée.
    """
    scenario = simulateur.scenario_actuel

    def agent(annee_naissance: int):
        return simulateur.carriere_simple(
            annee_naissance=annee_naissance, sexe="H", affiliation="agent_sncf_conduite",
            age_debut=25, age_liquidation=55, niveau_salaire=1.2,
        )

    # 2009 : le régime n'a pas encore de décote — droit ouvert à 50 ans en 2009.
    periode = simulateur.catalogue["sncf"].a_la_date("2009-01-01")
    coefficient, _, _ = liquider.decote_opposable(scenario, periode, agent(1959), 2009)
    assert coefficient is None

    # Un droit ouvert en 2005 n'en acquiert pas une parce que le départ a lieu
    # en 2012 : les conditions étaient réunies avant le 1er juillet 2010.
    periode = simulateur.catalogue["sncf"].a_la_date("2012-01-01")
    coefficient, _, _ = liquider.decote_opposable(scenario, periode, agent(1955), 2012)
    assert coefficient is None

    # Droit ouvert en 2012 : deux dixièmes du taux plein, soit 0,25 % — la
    # marche du 1er juillet 2011, que la table porte au millésime suivant pour
    # ne jamais opposer à l'assuré plus que le droit. C'est le taux de la
    # fonction publique quatre ans plus tôt, et le septième de celui que la
    # fiche servait. L'âge d'annulation est l'âge de référence du régime,
    # 55 ans, diminué de quatorze trimestres.
    coefficient, age_annulation, _ = liquider.decote_opposable(scenario, periode, agent(1962), 2012)
    assert coefficient == pytest.approx(0.0025)
    assert age_annulation == pytest.approx(55.0 - 14.0 / 4.0)

    # 2025 : la montée en charge est finie. L'âge de référence ne suit PAS le
    # relèvement de l'âge d'ouverture de la loi du 14 avril 2023 : le 1° du I
    # de l'article 13, dans sa rédaction du décret n° 2023-967, le fixe à
    # cinquante-sept ans pour les agents de conduite. La fiche le faisait
    # monter cinq ans au-dessus de l'âge d'ouverture — 57,25 ans en 2025,
    # 59 ans à partir de 2034.
    periode = simulateur.catalogue["sncf"].a_la_date("2025-01-01")
    coefficient, age_annulation, _ = liquider.decote_opposable(scenario, periode, agent(1973), 2025)
    assert coefficient == pytest.approx(0.0125)
    assert age_annulation == pytest.approx(57.0)
    periode = simulateur.catalogue["sncf"].a_la_date("2034-01-01")
    _, age_annulation, _ = liquider.decote_opposable(scenario, periode, agent(1980), 2034)
    assert age_annulation == pytest.approx(57.0)


def test_la_decote_des_regimes_speciaux_se_lit_au_mois_et_borne_la_duree(simulateur):
    """Deux règles des décrets de 2008, écrites dans chacun.

    LES MARCHES TOMBENT AU 1er JUILLET. Un agent de conduite né en avril
    1967 ouvre son droit à cinquante ans et quatre mois, en août 2017 : il a
    la marche du 1er juillet 2017, 1 % par trimestre et sept trimestres de
    diminution, et non celle de 2016, que la lecture à l'année lui servait.

    LE DÉCOMPTE PAR LA DURÉE EST BORNÉ : il « ne peut excéder la différence
    entre ledit nombre de trimestres […] et 150, ce maximum étant réduit […]
    du nombre de trimestres d'assurance […] cotisés et effectués au-delà de
    l'âge auquel le droit à pension est ouvert ». Un agent des IEG né en
    juillet 1967, entré à vingt-cinq ans, qui part à l'ouverture de son droit,
    en juillet 2024, avec 139 trimestres pour 169 requis — 128 de services, et
    onze que lui ajoutent dix-sept ans de services actifs —, en perd dix-neuf
    et non vingt ; un an plus tard, quatre trimestres cotisés depuis
    l'ouverture ramènent la borne à quinze.
    """
    scenario = simulateur.scenario_actuel

    # Des agents nés le 1er du mois : leurs âges tombent au 1er du mois dit.
    def agent(affiliation: str, annee: int, mois: int, age_debut: float, age: float):
        return simulateur.carriere_simple(
            annee_naissance=annee, mois_naissance=mois, sexe="H", affiliation=affiliation,
            age_debut=age_debut, age_liquidation=age, niveau_salaire=1.0,
            jour_naissance=1,
        )

    carriere = agent("agent_sncf_conduite", 1967, 4, 20, 52.0)
    periode = simulateur.catalogue["sncf"].a_la_date(date_d_effet(carriere))
    coefficient, age_annulation, _ = liquider.decote_opposable(
        scenario, periode, carriere, carriere.annee_liquidation)
    assert coefficient == pytest.approx(0.01)
    assert age_annulation == pytest.approx(55 + 4 / 12 - 7 / 4, abs=1e-12)

    for age, borne in ((57.0, 19), (58.0, 15)):
        carriere = agent("agent_ieg", 1967, 7, 25, age)
        periode = simulateur.catalogue["ieg"].a_la_date(date_d_effet(carriere))
        requis = ouvrir.duree_requise(scenario, periode, carriere)[0]
        assert requis == 169
        assert liquider.borne_de_la_duree(scenario, periode, carriere, requis) == borne
        _, age_annulation, _ = liquider.decote_opposable(
            scenario, periode, carriere, carriere.annee_liquidation)
        trimestres = scenario.calculer(carriere).trimestres_valides
        assert trimestres == 4 * (age - 25) + 11
        assert liquider.trimestres_de_decote(
            scenario, periode, carriere, trimestres, requis, age, age_annulation) == borne


def test_la_surcote_des_regimes_speciaux_ne_compte_que_depuis_juillet_2008(simulateur):
    """« cotisés et effectués après le 1er juillet 2008, au-delà de l'âge […] et
    en sus » de la durée requise, et rien sous cent soixante trimestres : le
    même alinéa dans les six décrets de la réforme. Un agent né en janvier
    1945 parti à soixante-quatre ans, en janvier 2009, n'a que les deux
    trimestres du second semestre 2008 ; la règle du régime général, que le
    moteur lui appliquait, lui comptait ceux d'après son âge propre. L'agent
    des IEG né en 1945 n'est plus là en 2008 : admis d'office à la retraite à
    l'ouverture de son droit (décret n° 54-50, ``test_limite_age.py``).
    """
    scenario = simulateur.scenario_actuel
    for affiliation, regime in (("agent_sncf", "sncf"), ("clerc_de_notaire", "crpcen")):
        carriere = simulateur.carriere_simple(
            annee_naissance=1945, sexe="H", affiliation=affiliation,
            age_debut=21, age_liquidation=64.0, niveau_salaire=1.0,
        )
        periode = simulateur.catalogue[regime].a_la_date(date_d_effet(carriere))
        trimestres = scenario.calculer(carriere).trimestres_valides
        requis = ouvrir.duree_requise(scenario, periode, carriere)[0]
        age = ouvrir.age_surcote(scenario, periode, carriere)
        assert trimestres - requis > 2, affiliation
        assert liquider.trimestres_de_surcote_regimes_speciaux(
            carriere, trimestres, requis, age) == 2, affiliation
        # Sous cent soixante trimestres, rien, même au-delà de la durée requise.
        assert liquider.trimestres_de_surcote_regimes_speciaux(
            carriere, 159, 150, age) == 0


def test_le_ballet_de_l_opera_a_l_age_d_annulation_que_le_v_ecrit(simulateur):
    """« l'âge minimum d'ouverture du droit à pension qui leur est applicable
    majoré de quatre trimestres pour la période du 1er juillet 2010 au 30 juin
    2011 inclus, six trimestres pour la période du 1er juillet 2011 au 30 juin
    2012 inclus et huit trimestres pour les périodes postérieures au 30 juin
    2012 » (décret n° 68-382, article 14, V). Le danseur ouvre son droit à
    quarante ans : l'âge d'annulation est de quarante et un ans, puis de
    quarante et un ans et demi, puis de quarante-deux ans, aux dates où il a
    quarante ans, avec le taux de la même marche.
    """
    scenario = simulateur.scenario_actuel
    attendu = [  # naissance, taux par trimestre, âge d'annulation
        ((1970, 9), 0.00125, 41.0), ((1971, 1), 0.00125, 41.0),
        ((1971, 9), 0.0025, 41.5), ((1972, 3), 0.0025, 41.5),
        ((1972, 9), 0.00375, 42.0), ((1980, 1), 0.0125, 42.0),
    ]
    for (annee, mois), taux, annulation in attendu:
        carriere = simulateur.carriere_simple(
            annee_naissance=annee, mois_naissance=mois, sexe="F",
            affiliation="personnel_opera", age_debut=18, age_liquidation=40.0,
            niveau_salaire=1.0,
        )
        periode = simulateur.catalogue["opera_de_paris"].a_la_date(date_d_effet(carriere))
        coefficient, age, _ = liquider.decote_opposable(
            scenario, periode, carriere, carriere.annee_liquidation)
        assert coefficient == pytest.approx(taux), (annee, mois)
        assert age == pytest.approx(annulation), (annee, mois)

def test_la_crpcen_rend_la_table_de_decote_qu_elle_publie(simulateur):
    """La page « La décote » de la CRPCEN, génération par génération.

    L'âge d'ouverture est celui de l'article 84, écrit par génération, et non
    celui de la génération qui l'atteint l'année de la liquidation ; la durée
    est celle de l'article 85-2, et non la table commune ; depuis 2025, l'âge
    de référence est de soixante-sept ans, mais qui a réuni les conditions
    avant le 1er juillet 2024 garde celui d'avant, l'âge d'ouverture majoré de
    cinq ans, moins la diminution de l'année. La caisse publie le résultat :
    de 65 ans et 4 mois pour les nés de janvier et février 1960 à 67 ans à
    compter du second semestre 1962.
    """
    scenario = simulateur.scenario_actuel
    publie = [  # naissance, trimestres requis, âge d'annulation
        ((1960, 1), 167, 65 + 4 / 12), ((1960, 3), 167, 65 + 7 / 12),
        ((1961, 1), 168, 66 + 2 / 12), ((1961, 11), 168, 66 + 5 / 12),
        ((1962, 1), 168, 66 + 9 / 12), ((1962, 7), 168, 67.0),
        ((1963, 1), 169, 67.0), ((1964, 1), 170, 67.0), ((1965, 1), 171, 67.0),
        ((1966, 1), 172, 67.0),
    ]
    for (annee, mois), requis, annulation in publie:
        carriere = simulateur.carriere_simple(
            annee_naissance=annee, mois_naissance=mois, sexe="F",
            affiliation="clerc_de_notaire", age_debut=22, age_liquidation=64.0,
            niveau_salaire=1.0,
        )
        periode = simulateur.catalogue["crpcen"].a_la_date(date_d_effet(carriere))
        assert ouvrir.duree_requise(scenario, periode, carriere)[0] == requis, (annee, mois)
        _, age, _ = liquider.decote_opposable(
            scenario, periode, carriere, carriere.annee_liquidation)
        assert age == pytest.approx(annulation, abs=1e-3), (annee, mois)
    # L'âge d'ouverture de l'article 84, que la suspension de 2026 ne touche
    # pas : soixante-trois ans pour la génération 1966, non les soixante-trois
    # ans et trois mois de la table commune.
    carriere = simulateur.carriere_simple(
        annee_naissance=1966, sexe="F", affiliation="clerc_de_notaire",
        age_debut=22, age_liquidation=64.0, niveau_salaire=1.0,
    )
    periode = simulateur.catalogue["crpcen"].a_la_date(date_d_effet(carriere))
    assert ouvrir.age_ouverture(scenario, periode, carriere) == pytest.approx(63.0)


def test_la_crpcen_liquide_les_dix_meilleures_annees_ecretees(simulateur):
    """Décret n° 90-1215, article 89 : « le salaire annuel moyen correspondant
    aux périodes de cotisations versées au cours des dix années civiles
    d'assurance dont la prise en compte est la plus avantageuse », « compté que
    pour moitié pour la part excédant trois fois le plafond », et pour rien
    au-delà de sept. La fiche liquidait les six derniers mois, sans plafond.
    """
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

    scenario = simulateur.scenario_actuel
    macro = simulateur.macro

    def reference(multiples: dict[int, float]) -> float:
        lignes = [LigneRelevee(annee, "clerc_de_notaire",
                               k * macro.plafond_securite_sociale(annee))
                  for annee, k in multiples.items()]
        carriere = simulateur.carriere_releve(1962, "F", lignes, 62.0)
        periode = simulateur.catalogue["crpcen"].a_la_date(date_d_effet(carriere))
        return liquider.salaire_de_reference(
            scenario, "crpcen", carriere, periode, carriere.annee_liquidation, False)

    annees = range(1985, 2024)
    plat = reference({a: 3.0 for a in annees})
    # Cinq plafonds comptent pour quatre ; neuf, pour cinq.
    assert reference({a: 5.0 for a in annees}) == pytest.approx(plat * 4 / 3)
    assert reference({a: 9.0 for a in annees}) == pytest.approx(plat * 5 / 3)
    # Une dernière année triple ne fait pas le salaire : elle compte pour une
    # des dix.
    un = reference({a: 1.0 for a in annees})
    hausse = reference({a: (3.0 if a == 2023 else 1.0) for a in annees})
    assert 1.1 < hausse / un < 1.3


def test_l_agent_des_ieg_qui_ouvre_son_droit_avant_2025_garde_les_regles_d_avant(simulateur):
    """Deux règles que la CNIEG applique, et que le moteur ne suivait pas.

    LA DURÉE EST CELLE DE LA GÉNÉRATION QUI ATTEINT SOIXANTE ANS À L'OUVERTURE.
    L'article 9-1 de l'annexe 3, du 1er janvier 2017 au 31 décembre 2024,
    oppose à l'agent qui peut liquider avant soixante ans « celle exigée des
    agents atteignant l'âge de soixante ans l'année à compter de laquelle la
    liquidation peut intervenir ». Monsieur A, né en décembre 1964, dont le
    droit s'ouvre à cinquante-six ans en décembre 2020, doit 167 trimestres —
    c'est l'exemple 1 de la circulaire CNIEG n° 2024/15 —, non les 169 de sa
    génération.

    ET L'ÂGE D'ANNULATION D'AVANT 2025 SE GARDE. La CNIEG garde à qui a ouvert
    son droit avant le 1er janvier 2025 l'âge de référence d'avant le décret
    n° 2023-692, l'âge d'ouverture majoré de cinq ans, « quelle que soit la
    date d'effet » ; soixante-deux ans ne vaut que pour qui l'ouvre ensuite.
    """
    scenario = simulateur.scenario_actuel

    def agent(annee: int, mois: int, age_liquidation: float):
        return simulateur.carriere_simple(
            annee_naissance=annee, mois_naissance=mois, sexe="H",
            affiliation="agent_ieg", age_debut=21, age_liquidation=age_liquidation,
            niveau_salaire=1.0,
        )

    def requis(carriere) -> int:
        periode = simulateur.catalogue["ieg"].a_la_date(date_d_effet(carriere))
        return ouvrir.duree_requise(scenario, periode, carriere)[0]

    assert requis(agent(1964, 12, 57.0)) == 167
    # La table de 2014 s'ouvre en juillet 2019, à la génération de juillet
    # 1959 : l'agent né en novembre 1963, dont le droit s'ouvre ce mois-là à
    # cinquante-cinq ans et huit mois, doit 167 trimestres, non 168 ; un mois
    # plus tôt, c'est le calendrier de 2008 qui répond, 166.
    assert requis(agent(1963, 11, 58.0)) == 167
    assert requis(agent(1963, 10, 58.0)) == 166
    # Le dernier droit ouvert avant 2025, en décembre 2024 : la génération
    # 1964, 169 trimestres, non les 170 de 1967.
    assert requis(agent(1967, 12, 57.0)) == 169
    # Ouvert à compter de 2025, quand l'article est abrogé : la table des
    # dix-sept ans de services actifs, à la génération de l'agent.
    assert requis(agent(1968, 1, 59.0)) == 170

    # Né en janvier 1965, droit ouvert à cinquante-six ans et quatre mois en
    # mai 2021, parti à soixante ans en janvier 2025 : la référence reste
    # soixante et un ans et quatre mois, dont le barème retranche les quatre
    # trimestres de 2021, et non soixante-deux ans.
    carriere = agent(1965, 1, 60.0)
    periode = simulateur.catalogue["ieg"].a_la_date("2025-01-01")
    assert ouvrir.age_taux_plein(scenario, periode, carriere) == pytest.approx(
        61 + 4 / 12, abs=1e-12)
    _, age_annulation, _ = liquider.decote_opposable(scenario, periode, carriere, 2025)
    assert age_annulation == pytest.approx(60 + 4 / 12, abs=1e-12)
    # Né en janvier 1968, droit ouvert en avril 2025 : soixante-deux ans.
    carriere = agent(1968, 1, 59.0)
    periode = simulateur.catalogue["ieg"].a_la_date("2027-01-01")
    _, age_annulation, _ = liquider.decote_opposable(scenario, periode, carriere, 2027)
    assert age_annulation == pytest.approx(62.0)


def test_l_age_d_annulation_du_ballet_de_l_opera_est_quarante_deux_ans(simulateur):
    """Le seul âge de référence qui ne soit pas l'âge d'ouverture plus cinq ans.

    Le II de l'article 14 du décret n° 68-382 déroge pour deux catégories :
    « toutefois, pour les artistes du ballet, l'âge de référence est fixé à
    42 ans et, pour les musiciens de l'orchestre, les chefs de chant et les
    pianistes, il est fixé à 62 ans ». Un danseur qui part à quarante ans se
    voit donc opposer huit trimestres de décote, non vingt.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1980, sexe="F", affiliation="personnel_opera",
        age_debut=18, age_liquidation=40, niveau_salaire=1.0,
    )
    periode = simulateur.catalogue["opera_de_paris"].a_la_date("2020-01-01")
    coefficient, age_annulation, _ = liquider.decote_opposable(scenario, periode, carriere, 2020)
    assert coefficient == pytest.approx(0.0125)
    assert age_annulation == pytest.approx(42.0)

    trimestres = liquider.trimestres_de_decote(scenario,
        periode, carriere, trimestres=88, requis=172, age_liquidation=40.0,
        age_annulation=age_annulation,
    )
    assert trimestres == 8


def test_le_taux_d_avant_1983_ne_depend_que_de_l_age(simulateur):
    """Le taux plein par la durée est une création de 1982.

    Le régime général servait 20 % à 60 ans, majorés de quatre points par année
    différée jusqu'à 40 % à 65 ans ; la loi Boulin a porté ces bornes à 25 % et
    50 %. Aucune durée, si longue fût-elle, n'ouvrait le taux plein avant
    l'âge — et le modèle servait pourtant le taux plein à tout âge.
    """
    scenario = simulateur.scenario_actuel

    def taux(naissance, age):
        return scenario.calculer(simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H",
            affiliation="salarie_prive_non_cadre",
            age_debut=20, age_liquidation=age,
        )).taux_liquidation

    # Ordonnances de 1945 : 20 % à 60 ans, 40 % à 65.
    assert taux(1905, 60) == pytest.approx(0.20)
    assert taux(1905, 65) == pytest.approx(0.40)
    # Loi Boulin : 25 % à 60 ans, 50 % à 65 — malgré quarante ans de carrière.
    assert taux(1915, 60) == pytest.approx(0.25)
    assert taux(1915, 65) == pytest.approx(0.50)


def test_avant_avril_1983_le_taux_croissait_encore_apres_65_ans(simulateur):
    """« En application de la législation en vigueur jusqu'au 31 mars 1983, le
    taux de 50 % augmente, sans limitation, de 2,5 % par trimestre d'âge après
    65 ans » (circulaire Cnav n° 22/83, point 313) ; jusqu'en 1971, les 20 %
    croissaient d'un point par trimestre, au-delà de 40 % comme en deçà. Le
    moteur arrêtait le taux au taux plein. Et qui avait passé soixante-cinq
    ans au 1er avril 1983 garde le taux acquis au 31 mars : né en mars 1917,
    « Coefficient acquis au 31-3-83 : 55 % », que sa pension prenne effet en
    septembre 1983 ou plus tard ; né en juin 1918, rien.
    """
    scenario = simulateur.scenario_actuel

    def taux(naissance, age, mois=1, debut=20):
        return scenario.calculer(simulateur.carriere_simple(
            annee_naissance=naissance, mois_naissance=mois, sexe="H",
            affiliation="salarie_prive_non_cadre", age_debut=debut,
            age_liquidation=age,
        )).taux_liquidation

    # 1970 : 40 % à 65 ans, puis un point par trimestre.
    assert taux(1903, 67) == pytest.approx(0.48)
    # 1982 : 50 % à 65 ans, puis 1,25 point par trimestre.
    assert taux(1915, 67) == pytest.approx(0.60)
    assert taux(1915, 66.25) == pytest.approx(0.5625)
    # Le taux acquis au 31 mars 1983 ne croît plus, et ne se perd pas.
    assert taux(1917, 66.5, mois=3, debut=30) == pytest.approx(0.55)
    assert taux(1917, 70, mois=3, debut=30) == pytest.approx(0.55)
    assert taux(1918, 65.5, mois=6, debut=30) == pytest.approx(0.50)


def test_avant_1983_les_femmes_de_150_trimestres_avaient_le_taux_de_65_ans(simulateur):
    """« La pension est également calculée au taux normalement applicable à
    soixante-cinq ans au profit : […] c) Des femmes assurées […] qui réunissent
    trente-sept ans et demi d'assurance dans le régime général ou dans ce
    régime et celui des salariés agricoles » : dès soixante-trois ans pour une
    pension qui prend effet en 1978, dès soixante ans ensuite (décret
    n° 45-0179, article 70-2 ; décret n° 51-727, article 1er bis, chez les
    salariés agricoles). La durée compte les assurances sociales d'avant 1945,
    que le modèle tient à part : née en 1919 et assurée dès seize ans, une
    femme en a 176 en 1979, dont 136 au régime général.
    """
    scenario = simulateur.scenario_actuel

    def taux(naissance, age, sexe="F", debut=16, affiliation="salarie_prive_non_cadre"):
        return scenario.calculer(simulateur.carriere_simple(
            annee_naissance=naissance, sexe=sexe, affiliation=affiliation,
            age_debut=debut, age_liquidation=age,
        )).taux_liquidation

    assert taux(1919, 60) == pytest.approx(0.50)
    assert taux(1919, 60, affiliation="salarie_agricole") == pytest.approx(0.50)
    assert taux(1919, 60, sexe="H") == pytest.approx(0.25)
    # Trente années d'assurance ne suffisent pas.
    assert taux(1919, 60, debut=30) == pytest.approx(0.25)
    # 1978 : soixante-trois ans ; 1977 : rien.
    assert taux(1915, 63) == pytest.approx(0.50)
    assert taux(1916, 62) == pytest.approx(0.35)
    assert taux(1915, 62) == pytest.approx(0.35)


def test_avant_1951_l_ajournement_se_comptait_en_annees_d_assurance(simulateur):
    """L'article 63 de l'ordonnance du 19 octobre 1945 majorait les 20 % « de
    4 p. 100 du salaire annuel de base par année d'assurance accomplie
    postérieurement à cet âge » ; la loi n° 51-374 n'en fait des années d'âge
    que pour une entrée en jouissance postérieure au 31 décembre 1950. Né en
    1883, un assuré qui cesse de cotiser en 1947 n'a à soixante-cinq ans que
    quatre années d'assurance après soixante ans, 36 %, et 40 % à
    soixante-sept ans s'il reprend en 1949 ; qui a cotisé jusqu'au bout a
    40 %, puis 48 %.
    """
    scenario = simulateur.scenario_actuel

    def taux(age, interruptions=None):
        return scenario.calculer(simulateur.carriere_simple(
            annee_naissance=1883, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=16, age_liquidation=age, interruptions=interruptions,
        )).taux_liquidation

    arret = {1947: "sans_activite", 1948: "sans_activite"}
    assert taux(65) == pytest.approx(0.40)
    assert taux(67) == pytest.approx(0.48)
    assert taux(65, arret) == pytest.approx(0.36)
    assert taux(67, arret) == pytest.approx(0.40)


def test_apres_l_age_du_taux_plein_la_duree_est_majoree(simulateur):
    """« Une majoration de sa durée d'assurance dans ce régime égale à 2,5 p.
    100 par trimestre postérieur à son soixante-cinquième anniversaire »,
    pour qui n'a pas la durée (décret n° 45-0179, article 70-6, puis R.
    351-7 ; décret n° 50-1225, article 55-6), en trimestres entiers, du
    1er du mois qui suit l'anniversaire — de l'anniversaire même pour qui est
    né un 1er — à la date d'effet (circulaire Cnav n° 8/89, point 12), la
    durée majorée arrondie au trimestre supérieur. Depuis 2011, l'âge est
    celui du taux plein de la génération : né en mai 1960, entré en mai 1998,
    dont le salaire valide les quatre trimestres de l'année (R. 351-9), et
    parti à soixante-neuf ans, en juin 2029, avec 125 trimestres (de 1998 à
    2028, et le premier de 2029), un assuré en a huit d'ajournement après
    soixante-sept ans, 125 × 1,2 = 150 — qu'il soit né le 1er ou le 15. Le modèle lui en comptait sept jusqu'au 28 septembre 2026 :
    il retranchait le mois de l'anniversaire à qui est né un 1er. Né en
    1950, entré en mai 1990 et parti à soixante-dix ans avec 121 trimestres,
    vingt d'ajournement après soixante-cinq ans, il en aurait 121 × 1,5 =
    181,5, soit 182, que la durée de proratisation borne à 162.
    """
    scenario = simulateur.scenario_actuel

    def detail(naissance, age, debut, affiliation="salarie_prive_non_cadre",
               jour=None):
        resultat = scenario.calculer(simulateur.carriere_simple(
            annee_naissance=naissance, mois_naissance=5, sexe="H",
            affiliation=affiliation, age_debut=debut, age_liquidation=age,
            jour_naissance=jour,
        ))
        return next(p.detail for p in resultat.pensions_par_regime
                    if p.type_calcul == "annuites")

    majoree = "× 150/167, 125 trimestres majorés après l'âge du taux plein"
    assert detail(1960, 69, 38).endswith(majoree)
    assert detail(1960, 69, 38, jour=1).endswith(majoree)
    assert detail(1960, 69, 38, "salarie_agricole").endswith(majoree)
    assert "× 162/162, 121 trimestres majorés" in detail(1950, 70, 40)
    # À l'âge du taux plein, rien encore.
    assert "majorés" not in detail(1960, 67, 38)
    # Les artisans et commerçants liquidés à part des salariés, depuis 1990
    # (D. 634-5) : entré en mai 1973, quatre trimestres l'année même, par son
    # revenu (D. 634-1), 125 jusqu'au premier de 2004, et quatre trimestres
    # d'ajournement : 125 × 1,1 = 137,5, soit 138.
    assert detail(1938, 66, 35, "artisan").endswith(
        "× 138/150, 125 trimestres majorés après l'âge du taux plein")
    # Entré en mai 1975 : 133 trimestres, de 1975 à 2007 et le premier de
    # 2008 ; douze d'ajournement, 133 × 1,3, que la proratisation borne à 150.
    assert "× 150/150, 133 trimestres majorés" in detail(1940, 68, 35, "commercant")


def test_depuis_2004_la_duree_majoree_regarde_tous_les_regimes(simulateur):
    """Depuis 2004, la majoration n'est due que « tant qu'ils n'ont pas
    accompli dans le régime général et, le cas échéant, dans un ou plusieurs
    autres régimes obligatoires, une durée totale d'assurance au moins égale à
    la limite » (L. 351-6), et un régime aligné liquidé à part ne reçoit que
    sa part de ce qui manque aux régimes alignés (R. 173-4-2). Les cinq
    exemples de la circulaire Cnav n° 2004/20 (point 45) : un assuré de
    soixante-cinq ans et six mois, deux trimestres d'ajournement, 5 %.
    """
    from retraite_notionnelle import pont
    from retraite_notionnelle.calendrier import DateMois

    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["regime_general"].a_la_date("2004-01-01")
    carriere = Carriere(annee_naissance=1938, sexe="H", mois_naissance=10,
                        jour_naissance=1, age_liquidation=65 + 7 / 12)
    assert carriere.date_liquidation == DateMois(2004, 5)

    def majores(**durees):
        return liquider.duree_majoree_apres_taux_plein(
            scenario, periode, carriere, pont.DureesPosees(durees),
            ("regime_general",), durees["regime_general"], 150, 65.0)

    # 130 + 6,5 : 137, et 147 tous régimes, sous la limite.
    assert majores(regime_general=130, msa_salaries=10) == 137
    # Un régime spécial ne partage rien : 62 et 90, quand bien même 152.
    assert majores(regime_general=59, sncf=90) == 62
    # 147 et 5 dépassent 150 : (150 − 145) × 140/145 = 4,8, soit 5.
    assert majores(regime_general=140, msa_salaries=5) == 145
    # Les professions libérales comptent dans la limite, non dans le partage.
    assert majores(regime_general=136, msa_salaries=10, cnavpl=2) == 140
    assert majores(regime_general=136, msa_salaries=2, cnavpl=10) == 143
    # La durée tous régimes atteint la limite : aucune majoration.
    assert majores(regime_general=100, sncf=50) == 100


def _durees_majorees_en_deux_moteurs(simulateur, construites: list[dict]) -> list[str]:
    """Le détail de la pension en annuités de chacune des carrières
    ``construites``, des chronologies complétées, dans les deux moteurs : le
    JavaScript rend le même, ou le test échoue ; sans node, le Python seul."""
    import json
    import shutil
    import subprocess

    details = [next(
        p.detail for p in simulateur.scenario_actuel.calculer(
            Carriere.depuis_chronologie(construite, simulateur.macro)).pensions_par_regime
        if p.type_calcul == "annuites") for construite in construites]
    if shutil.which("node") is None:
        return details
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
process.stdout.write(JSON.stringify(JSON.parse(process.argv[1]).map((construite) =>
  simulateur.scenarioActuel.calculer(Carriere.depuisChronologie(construite, simulateur.macro))
    .pensions_par_regime.find((p) => p.type_calcul === "annuites").detail)));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construites)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == details
    return details


def test_les_annees_d_avant_1973_bornent_la_duree_majoree_des_independants(simulateur):
    """La majoration des artisans et commerçants « est applicable aux
    trimestres d'assurance postérieurs au 31 décembre 1972 », « sans que cette
    majoration puisse avoir pour effet de porter au-delà de 150 trimestres la
    durée totale des périodes d'assurance antérieures au 1er janvier 1973 et
    postérieures au 31 décembre 1972 », le total arrondi au trimestre
    supérieur (D. 634-5, rédaction du 1er janvier 1990) ; au-delà de la durée
    du troisième alinéa de L. 351-1 depuis 2009. L'artisan né en mai 1928,
    entré à trente-sept ans et parti le 1er juin 1996 : 93 trimestres d'après
    1972, douze d'ajournement, 93 × 1,3 = 120,9, soit 121, quand ses 30
    trimestres d'avant 1973 n'en laissent que 120 ; de même du commerçant. La
    borne suit les régimes qui leur succèdent : le commerçant né en 1940,
    entré en 1965, sans activité de 1973 à 1984 et parti à soixante-dix ans,
    au RSI, 101 trimestres majorés de 50 % et 30 d'avant 1973, 120 et non
    150 ; l'artisan né en 1952, entré à dix-huit ans, sans activité de 1973 à
    1989, que le régime général liquide en 2022, 129 trimestres et 10 d'avant
    1973, 154 et non 164. Le régime général ne la connaît pas : l'artisan
    d'avant 1973 devenu salarié garde ses 121 trimestres. Dans les deux
    moteurs."""
    from retraite_notionnelle import chronologie

    def construite(naissance, metiers, age, sans_activite=()):
        return chronologie.completer(chronologie.du_parcours(
            annee_naissance=naissance, sexe="H", mois_naissance=5, age_liquidation=age,
            metiers=[Metier(affiliation, debut, 1.0) for affiliation, debut in metiers],
            interruptions={annee: "inactivite" for annee in sans_activite} or None))

    details = _durees_majorees_en_deux_moteurs(simulateur, [
        construite(1928, [("artisan", 37)], 68),
        construite(1928, [("commercant", 37)], 68),
        construite(1940, [("commercant", 25)], 70, range(1973, 1985)),
        construite(1952, [("artisan", 18)], 70, range(1973, 1990)),
        construite(1928, [("artisan", 37), ("salarie_prive_non_cadre", 44 + 8 / 12)], 68),
    ])
    majores = "trimestres majorés après l'âge du taux plein"
    assert details[0].endswith(f"× 120/150, 93 {majores}")
    assert details[1].endswith(f"× 120/150, 93 {majores}")
    assert details[2].endswith(
        f"× 120/150, 101 {majores}, 2 caisses liquidées ensemble (organic puis rsi)")
    assert details[3].endswith(
        f"× 154/164, 129 {majores}, 3 caisses liquidées ensemble "
        "(cancava, rsi puis regime_general)")
    assert details[4].endswith(f"× 121/150, 93 {majores}")


def _pensions_en_deux_moteurs(simulateur, construites: list[dict]) -> list[dict]:
    """Le montant et le détail de chaque pension de chacune des carrières
    ``construites``, par régime, dans les deux moteurs : le JavaScript rend les
    mêmes, à un milliardième près sur les montants, ou le test échoue ; sans
    node, le Python seul."""
    import json
    import shutil
    import subprocess

    pensions = [{p.regime: [p.montant, p.detail] for p in simulateur.scenario_actuel.calculer(
        Carriere.depuis_chronologie(construite, simulateur.macro)).pensions_par_regime}
        for construite in construites]
    if shutil.which("node") is None:
        return pensions
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
process.stdout.write(JSON.stringify(JSON.parse(process.argv[1]).map((construite) =>
  Object.fromEntries(simulateur.scenarioActuel.calculer(
    Carriere.depuisChronologie(construite, simulateur.macro))
    .pensions_par_regime.map((p) => [p.regime, [p.montant, p.detail]])))));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construites)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    for portees, attendues in zip(json.loads(execution.stdout), pensions, strict=True):
        assert sorted(portees) == sorted(attendues)
        for regime, (montant, detail) in attendues.items():
            assert portees[regime] == [pytest.approx(montant, rel=1e-9), detail], regime
    return pensions


def test_les_annees_d_avant_1973_bornent_le_minimum_des_independants(simulateur):
    """Le minimum de l'artisan ou du commerçant « est attribué au titre des
    périodes d'assurance postérieures au 31 décembre 1972 » ; « Toutefois,
    lorsque l'assuré justifie également de périodes d'assurance ou d'activité
    professionnelle non salariée antérieures au 1er janvier 1973 […],
    l'application dudit article L. 351-10 ne peut avoir pour effet de porter le
    total des pensions allouées au titre des périodes d'assurance antérieures et
    postérieures au 1er janvier 1973 à un montant supérieur au minimum de
    pension calculé au prorata de la durée totale d'assurance par rapport à 150
    trimestres » (D. 634-6, rédaction du 1er janvier 1990), « par rapport à la
    durée d'assurance prévue au troisième alinéa de l'article L. 351-1 » depuis
    2009 ; jusqu'au 31 décembre 1989, « à un montant supérieur à celui du
    minimum de base entier » (décret n° 73-937, article 7, rédaction de 1976).
    Les années d'avant 1973 ont leur pension, en points : chaque artisan entre
    dans le métier au double du salaire moyen, puis gagne le dixième dès 1973,
    et son minimum ne relève plus que ce que le total laisse sous la borne.
    L'artisan né en mai 1922, entré en 1950 et parti à soixante-cinq ans en
    juin 1987 : le minimum entier, 4 612,79 €, moins 4 270,71 € de points et
    161,62 € de pension, laisse 180,47 € au minimum, et non 730,19 €. Né en
    1928, entré en 1953 et parti en 1993 :
    41 trimestres d'après 1972 et 78 d'avant, et la pension en points dépasse
    déjà les 119/150 du minimum, qui ne relève plus rien. Le commerçant né en
    1940, sans activité de 1973 à 1984, que le RSI liquide en 2010 à
    soixante-dix ans : 75 trimestres majorés et 30 d'avant 1973, les 105/150 du
    minimum, 5 003,43 €, moins 1 904,22 € et 824,66 €, laissent 2 274,54 € et
    non 2 749,22 €. L'artisan né en 1952, entré à trois fois le salaire moyen,
    sans activité de 1973 à 1989, que le régime général liquide en 2022 : 90
    et 10, les 100/164 du minimum, 4 775,13 €, moins 945,60 € et 1 077,05 €,
    laissent 2 752,49 € et non 3 220,57 €. Le régime
    général ne connaît pas la borne : l'artisan d'avant 1973 devenu salarié a
    son minimum entier sur ses 40 trimestres. Dans les deux moteurs."""
    from retraite_notionnelle import chronologie

    def construite(naissance, metier, debut, age, sans_activite=(), ensuite=None,
                   niveau=2.0):
        # Né en mai : le 1er janvier 1973 tombe à huit mois de l'anniversaire.
        en_1973 = 1973 - naissance - 1 + 8 / 12
        return chronologie.completer(chronologie.du_parcours(
            annee_naissance=naissance, sexe="H", mois_naissance=5, age_liquidation=age,
            metiers=[Metier(metier, debut, niveau), Metier(ensuite or metier, en_1973, 0.1)],
            interruptions={annee: "inactivite" for annee in sans_activite} or None))

    pensions = _pensions_en_deux_moteurs(simulateur, [
        construite(1922, "artisan", 28, 65),
        construite(1928, "artisan", 25, 65),
        construite(1940, "commercant", 25, 70, range(1973, 1985)),
        construite(1952, "artisan", 18, 70, range(1973, 1990), niveau=3.0),
        construite(1928, "artisan", 25, 65, ensuite="salarie_prive_non_cadre"),
    ])
    minimum = simulateur.scenario_actuel.minimum_contributif

    def entier(annee):
        return minimum.valeurs(annee, 6)[0]

    porte = "porté au minimum contributif par"
    artisan_1987, artisan_1993, commercant, artisan_2022, salarie = pensions
    assert artisan_1987["cancava"][1].endswith("× 29/150 = 161.62 €, " + porte + " + 180.47 €")
    assert (artisan_1987["cancava"][0] + artisan_1987["cancava_avant_1973"][0]
            == pytest.approx(entier(1987)))
    assert artisan_1993["cancava"][1].endswith("× 41/150")
    assert artisan_1993["cancava_avant_1973"][0] > entier(1993) * 119 / 150
    assert "× 75/150" in commercant["rsi"][1]
    assert commercant["rsi"][1].endswith("= 824.66 €, " + porte + " + 2,274.54 €")
    assert (commercant["rsi"][0] + commercant["organic_avant_1973"][0]
            == pytest.approx(entier(2010) * 105 / 150))
    assert "× 90/164" in artisan_2022["regime_general"][1]
    assert artisan_2022["regime_general"][1].endswith(
        "= 1,077.05 €, " + porte + " + 2,752.49 €")
    assert (artisan_2022["regime_general"][0] + artisan_2022["cancava_avant_1973"][0]
            == pytest.approx(entier(2022) * 100 / 164))
    assert salarie["regime_general"][1].endswith("× 40/150 = 573.15 €, " + porte + " + 889.39 €")
    assert salarie["regime_general"][0] == pytest.approx(entier(1993) * 40 / 150)


def test_sans_annees_d_avant_1973_la_borne_ne_joue_pas():
    """La borne ne vaut que « lorsque l'assuré justifie également de périodes
    d'assurance ou d'activité professionnelle non salariée antérieures au 1er
    janvier 1973 » (D. 634-6). Sans elles, le minimum de l'artisane que la
    règle tous régimes proratise sur ses 167 trimestres, 100 dans le régime,
    reste le sien, 7 831,22 € × 100/167 + 726,16 € × 100/167 × 120/166 ; le
    minimum recalculé sur la durée de proratisation, sa majoration au prorata
    de ses 53 trimestres cotisés sur 166, serait plus bas. Dans les deux
    moteurs."""
    import json
    import shutil
    import subprocess

    from retraite_notionnelle.types_du_pont.droit import EligibleMinimum

    base, majore = 7_831.22, 8_557.38
    eligible = EligibleMinimum(
        indice=0, prorata_assurance=100 / 166, prorata_cotise=53 / 166, taux_plein=True,
        duree_regime=100, cotisee_regime=53, proratisation=166, requis=166,
        duree_tous_regimes=167, cotisee_tous_regimes=120, bornee_avec=("cancava_avant_1973",))
    regle = {"majoration": "periodes_cotisees"}
    plancher = completer.plancher_du_regime(eligible, base, majore, True, True)
    assert plancher == pytest.approx(base * 100 / 167 + (majore - base) * 100 / 167 * 120 / 166)
    assert completer.borne_avec_les_droits_d_avant_1973(
        plancher, eligible, 0.0, 0, 0, base, majore, True, regle) == plancher
    if shutil.which("node") is None:
        return
    script = """
import { borneAvecLesDroitsDAvant1973, plancherDuRegime } from "./moteur/js/droit/completer.js";
const [base, majore] = [7831.22, 8557.38];
const eligible = {
  prorataAssurance: 100 / 166, prorataCotise: 53 / 166, dureeRegime: 100, cotiseeRegime: 53,
  proratisation: 166, requis: 166, dureeTousRegimes: 167, cotiseeTousRegimes: 120,
  borneeAvec: ["cancava_avant_1973"], borneeAuMinimumEntier: false };
const plancher = plancherDuRegime(eligible, base, majore, true, true);
process.stdout.write(JSON.stringify([plancher, borneAvecLesDroitsDAvant1973(
  plancher, eligible, 0.0, 0, 0, base, majore, true, { majoration: "periodes_cotisees" })]));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == [plancher, plancher]


def test_la_tranche_c_d_avant_2016_garde_le_coefficient_pour_age(simulateur):
    """L'exonération au taux plein ne vaut que « sur les tranches A et B des
    rémunérations » (accords du 13 novembre 2003 et du 18 mars 2011) : les
    points de l'Agirc constitués sur la tranche C jusqu'au 31 décembre 2015
    gardent le coefficient pour âge avant l'âge du 1° de l'article L. 351-8,
    et « ne peuvent pas être attribués à taux plein avant l'âge de 67 ans »
    (Agirc-Arrco). Un cadre né le 15 janvier 1955 — le jour déclaré, puisque
    le mois du départ en dépend —, payé huit fois le salaire moyen et parti à
    soixante-deux ans avec la durée, a 41 % de ses points Agirc sur la
    tranche C d'avant 2016 : ils prennent 0,78, cinq ans avant soixante-sept
    ans, les autres rien.
    """
    scenario = simulateur.scenario_actuel

    def agirc(age, niveau=8.0, naissance=1955):
        resultat = scenario.calculer(simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="salarie_prive_cadre",
            age_debut=20, age_liquidation=age, niveau_salaire=niveau,
            profil_carriere="plat", jour_naissance=15,
        ))
        return next(p for p in resultat.pensions_par_regime if p.regime == "agirc")

    pension = agirc(62)
    assert pension.detail.endswith(
        "× coefficient d'anticipation 0.9093, dont 77,442.08 points de la tranche C "
        "d'avant 2016 au coefficient pour âge 0.7800")
    part = 77_442.08 / 187_836.66
    assert pension.montant == pytest.approx(
        187_836.66 * 0.4352 * (1 - part + 0.78 * part), rel=1e-6)
    # À soixante-sept ans, plus rien ; sous quatre plafonds, pas de tranche C.
    assert "coefficient" not in agirc(67).detail
    assert "coefficient" not in agirc(62, niveau=1.0).detail
    # À travers la fusion de 2019 : l'accord la convertit au quotient des
    # valeurs de service du 31 décembre 2018 (article 52), et en nomme encore
    # les points de tranche C d'avant 2016 « dans l'ancien régime AGIRC »
    # (article 102). Un cadre de 1960 parti à soixante-deux ans en 2022 garde
    # 0,78 sur ces points, servis à 1,2841 € × 0,347798.
    apres = agirc(62, naissance=1960)
    assert apres.detail.endswith(
        "dont 77,442.08 points de la tranche C d'avant 2016 au coefficient "
        "pour âge 0.7800")
    assert "valeur de service 0.446599 €" in apres.detail

def test_l_age_agirc_arrco_de_2011_a_2018_est_celui_de_la_caisse(simulateur):
    """De 2011 à 2018, l'accord du 18 mars 2011 (article 3) fige l'âge de
    référence à la rédaction de L. 161-17-2 de cette date, quatre mois par
    génération ; la caisse a servi l'âge accéléré de la loi n° 2011-1906,
    cinq mois : sa table de décembre 2018 met le coefficient 1 à « 66 ans 2
    mois » pour 1953 et à « 66 ans 7 mois » pour 1954, 0,8175 à « 61 ans 11
    mois » (1953), 0,7925 à « 61 ans 10 mois » et 0,805 à « 62 ans 1 mois »
    (1954). Un non-cadre entré à trente ans, loin de la durée, part à
    soixante-deux ans : la table de l'âge atteint, celle de la caisse. La
    rédaction figée aurait donné 0,83 et 0,805.
    """
    scenario = simulateur.scenario_actuel

    def arrco(naissance, age):
        resultat = scenario.calculer(simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=30, age_liquidation=age, niveau_salaire=1.0,
            profil_carriere="plat", jour_naissance=15,
        ))
        return next(p for p in resultat.pensions_par_regime if p.regime == "arrco")

    assert arrco(1953, 62).detail.endswith("coefficient d'anticipation 0.8175")
    assert arrco(1954, 62).detail.endswith("coefficient d'anticipation 0.7925")
    assert arrco(1954, 62 + 1 / 12).detail.endswith(
        "coefficient d'anticipation 0.8050")

def test_la_reforme_agricole_rend_l_exemple_de_la_msa(simulateur):
    """L'exemple de la MSA (« Réforme de la retraite des exploitants : 25
    meilleures années », section 3). Un salarié agricole de 1984 à 1993,
    exploitant de 1994 à 2026 : dix ans, vingt-deux avant 2016, onze depuis,
    qui retiennent « 6 ans sur les 25 meilleures années », « 13 ans » et
    « 6 ans » (R. 173-3-2). Ses points de 1994 à 2015 font « TOTAL 22 ans
    633 pts » à l'ancien calcul ; « 403 pts / 13 ans = 31 pts », puis
    « 31 pts x 22 ans = 682 pts » au nouveau (R. 732-66).
    """
    premiere = liquider.repartir_les_annees(
        25, {"alignes": 40, "msa_non_salaries": 132},
        minimums={"msa_non_salaries": 2}, priorite=("msa_non_salaries", "alignes"))
    assert premiere == {"alignes": 6, "msa_non_salaries": 19}
    assert liquider.repartir_les_annees(
        19, {"avant": 88, "apres": 44}, priorite=("avant", "apres"),
    ) == {"avant": 13, "apres": 6}
    points = [30, 30, 30, 29, 30, 30, 24, 30, 30, 33, 40, 30, 30, 24, 30, 30, 23,
              30, 16, 24, 30, 30]
    assert len(points) == 22 and sum(points) == 633
    assert sum(sorted(points, reverse=True)[:13]) == 403
    moyenne = liquider.moyenne_des_meilleures_annees(points, 13)
    assert moyenne == 31 and moyenne * 22 == 682

    # La même carrière dans le moteur : ses propres points, mais les mêmes
    # années retenues. Partie le 1er janvier 2027, après l'année 2026 : partie
    # en février, elle compterait les quatre trimestres de 2027, l'année où
    # elle cesse (L. 731-10-1), et une douzième année depuis 2016.
    carriere = simulateur.carriere_parcours(
        annee_naissance=1963, sexe="H", age_liquidation=63 + 11 / 12,
        mois_naissance=1, jour_naissance=15,
        metiers=[Metier("salarie_agricole", 21), Metier("exploitant_agricole", 31)],
    )
    assert carriere.annee_liquidation == 2027
    pension = next(
        p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
        if p.regime == "msa_non_salaries")
    assert "moyenne arrondie des 13 meilleures années d'avant 2016, sur 88 trimestres" \
        in pension.detail
    assert "revenu des 6 meilleures années depuis 2016" in pension.detail
    # Le forfait de D. 732-62, 3 905,37 € de 2025 × 1,009 en 2026 (L. 161-23-1),
    # puis aux prix projetés pour 2027 (× 1,0175), sur 88/170.
    assert "forfait 2,075.49 € (88/170)" in pension.detail
    # Et le salarié agricole n'a plus que ses six meilleures années sur dix :
    # la part que la première répartition laisse aux régimes alignés.
    salarie = next(
        p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
        if p.regime == "msa_salaries")
    assert salarie.detail == (
        "SR 27,923.66 € × taux 51.250% × 40/170, "
        "6 années au plus au salaire annuel moyen (R. 173-3-2)")
    # Avant 2026, rien ne se partage : ses dix années.
    avant = simulateur.carriere_parcours(
        annee_naissance=1960, sexe="H", age_liquidation=64,
        metiers=[Metier("salarie_agricole", 21), Metier("exploitant_agricole", 31)],
    )
    assert "R. 173-3-2" not in next(
        p for p in simulateur.scenario_actuel.calculer(avant).pensions_par_regime
        if p.regime == "msa_salaries").detail


def test_les_regimes_alignes_hors_liquidation_unique_se_partagent_les_annees(simulateur):
    """R. 173-4-3, depuis les pensions de 2004 : le polypensionné du régime
    général, des salariés agricoles et des artisans et commerçants que la
    liquidation unique ne réunit pas retient dans chaque régime le nombre
    d'années « multipli[é] par le rapport entre la durée d'assurance accomplie
    au sein de ce régime et le total des durées », arrondi au plus proche sans
    descendre sous un. Les deux exemples de la circulaire Cnav n° 2004/29 : né
    en 1944, 21 années, 126 trimestres au régime général et 48 chez les
    artisans, « 21 x 126 / 174 = 15,2 arrondi à 15 » ; née en 1943, 20 années,
    28 trimestres contre 107 à l'ORGANIC, « 4,14 arrondi à 4 ».
    """
    assert liquider.annees_au_prorata(21, 126, 174) == 15
    assert liquider.annees_au_prorata(20, 28, 135) == 4
    assert liquider.annees_au_prorata(25, 1, 400) == 1
    assert liquider.annees_au_prorata(25, 400, 400) == 25

    def details(naissance, second, age_second, age):
        carriere = simulateur.carriere_parcours(
            annee_naissance=naissance, sexe="H", age_liquidation=age,
            metiers=[Metier("salarie_prive_non_cadre", 20), Metier(second, age_second)])
        return {p.regime: p.detail for p in
                simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}

    # Né en 1944, parti en 2008 : 128 trimestres au régime général et 48 chez
    # les artisans, quinze années et quatre. Le nombre que chaque régime
    # multiplie est le sien : vingt et un au régime général (R. 351-29-1),
    # seize chez les artisans (R. 634-1-1), soit 16 × 48 / 176 = 4,4 ; le
    # modèle leur prêtait celui des salariés, et en retenait six.
    artisan = details(1944, "artisan", 52, 64)
    assert artisan["regime_general"].endswith(
        "15 années au plus au salaire annuel moyen (R. 173-4-3)")
    assert "4 années au plus au salaire annuel moyen (R. 173-4-3)" in artisan["rsi"]
    # Né en 1960, parti en 2022 : la liquidation unique ne fait qu'un régime.
    assert "R. 173-4-3" not in " ".join(details(1960, "artisan", 45, 62).values())
    # Parti en 2003 : la règle n'est pas encore née.
    assert "R. 173-4-3" not in " ".join(details(1941, "artisan", 45, 62).values())



def _stagiaire_de_2016() -> dict:
    """Né en 1952, salarié de 1972 à 2000, artisan de 2001 à 2015, en stage de
    formation de janvier à mai 2016, parti le 1er juin : le stage valide deux
    trimestres en 2016, dont le seul premier précède le trimestre civil de
    l'effet."""
    from retraite_notionnelle import chronologie

    return chronologie.completer(chronologie.avec_periodes_assimilees(
        chronologie.du_releve(
            annee_naissance=1952, sexe="H", age_liquidation=64.35, releve=[
                LigneRelevee(annee=annee, affiliation="salarie_prive_non_cadre"
                             if annee < 2001 else "artisan", revenu=20000.0)
                for annee in range(1972, 2016)]),
        [{"motif": "stage_de_formation_professionnelle", "debut": "2016-01-01",
          "fin": "2016-12-31", "jours": 300}]))


def test_r_173_4_3_arrete_les_durees_au_trimestre_civil_qui_precede_l_effet(simulateur):
    """Les durées que R. 173-4-3 compare sont « arrêtée[s] au dernier jour du
    trimestre civil précédant la date d'effet » (circulaire Cnav n° 2004/29,
    points 2121 et 2122). Le stagiaire de 2016 (:func:`_stagiaire_de_2016`) :
    le régime général compare 117 trimestres, et non 118, dans les deux
    moteurs."""
    import json
    import shutil
    import subprocess

    construite = _stagiaire_de_2016()
    carriere = Carriere.depuis_chronologie(construite, simulateur.macro)
    assert str(carriere.date_liquidation) == "juin 2016"
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    assert durees.par_annee["assurance"]["regime_general"][2016] == 2
    assert liquider.duree_du_regime_aligne(carriere, durees, ("regime_general",)) == 117
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
import { dureeDuRegimeAligne } from "./moteur/js/droit/liquider.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const carriere = Carriere.depuisChronologie(JSON.parse(process.argv[1]), simulateur.macro);
const durees = construire(simulateur.scenarioActuel, carriere).durees;
process.stdout.write(String(dureeDuRegimeAligne(carriere, durees, ["regime_general"])));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construite)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert execution.stdout == "117"


def test_la_duree_qui_proratise_s_arrete_au_trimestre_civil_qui_precede_l_effet(simulateur):
    """La durée d'assurance du régime général, celle de L. 351-1 qui
    proratise, est « arrêtée au dernier jour du trimestre civil précédant la
    date d'effet de la pension », trimestres assimilés compris (R. 351-1 ;
    circulaire Cnav n° 2004/29, point 2121) : le stagiaire de 2016
    (:func:`_stagiaire_de_2016`), sans ligne de carrière en 2016, voit sa
    pension proratisée sur 117/164, et non 118/164. Et la durée que
    R. 173-4-3 compare est celle-là, année partielle comprise : née en 1995,
    en stage de janvier à septembre 2015, salariée depuis décembre, dont le
    mois de salaire ne valide qu'un trimestre (R. 351-9), l'assurée compte
    quatre trimestres en 2015 (R. 351-12) dans l'une et l'autre, et non un
    seul dans la seconde. Dans les deux moteurs."""
    import json
    import shutil
    import subprocess

    from retraite_notionnelle import chronologie
    partielle = chronologie.completer(chronologie.avec_periodes_assimilees(
        chronologie.du_parcours(
            annee_naissance=1995, sexe="F", age_liquidation=64.0, jour_naissance=15,
            metiers=[Metier("salarie_prive_non_cadre", 20 + 11 / 12, 1.0)]),
        [{"motif": "stage_de_formation_professionnelle", "debut": "2015-01-01",
          "fin": "2015-09-30"}]))
    construites = [_stagiaire_de_2016(), partielle]
    carrieres = [Carriere.depuis_chronologie(c, simulateur.macro) for c in construites]
    durees = [releve.construire(simulateur.scenario_actuel, c).durees for c in carrieres]
    stagiaire, salariee = durees
    assert stagiaire.trimestres_par_regime["regime_general"] == 117
    assert stagiaire.plafond("assurance", 2016) == 1
    pension = next(p for p in simulateur.scenario_actuel.calculer(carrieres[0]).pensions_par_regime
                   if p.regime == "regime_general")
    assert "× 117/164" in pension.detail
    assert salariee.par_annee["assurance"]["regime_general"][2015] == 6
    assert salariee.plafond("assurance", 2015) == 4
    assert salariee.trimestres_par_regime["regime_general"] == 176
    attendu = [[d.trimestres_par_regime["regime_general"],
                liquider.duree_du_regime_aligne(c, d, ("regime_general",))]
               for c, d in zip(carrieres, durees)]
    assert attendu == [[117, 117], [176, 176]]
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
import { dureeDuRegimeAligne } from "./moteur/js/droit/liquider.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const obtenus = JSON.parse(process.argv[1]).map((construite) => {
  const carriere = Carriere.depuisChronologie(construite, simulateur.macro);
  const durees = construire(simulateur.scenarioActuel, carriere).durees;
  return [durees.trimestresParRegime.get("regime_general"),
    dureeDuRegimeAligne(carriere, durees, ["regime_general"])];
});
process.stdout.write(JSON.stringify(obtenus));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construites)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == attendu


def _exploitant_parti_en_aout_2024(derniere: str = "exploitant_agricole",
                                    depuis: int = 1990) -> dict:
    """Né en 1962, salarié de 1985 à ``depuis``, exploitant agricole ensuite,
    jusqu'à son départ du 1er août 2024 ; ``derniere`` est l'activité de 2024."""
    from retraite_notionnelle import chronologie

    def affiliation(annee: int) -> str:
        if annee == 2024:
            return derniere
        return "salarie_prive_non_cadre" if annee < depuis else "exploitant_agricole"

    return chronologie.completer(chronologie.du_releve(
        annee_naissance=1962, sexe="H", age_liquidation=62.5, releve=[
            LigneRelevee(annee=annee, affiliation=affiliation(annee), revenu=20000.0)
            for annee in range(1985, 2025)]))


def test_l_exploitant_agricole_compte_les_quatre_trimestres_de_l_annee_ou_il_cesse(simulateur):
    """Le chef d'exploitation qui cesse en cours d'année doit les cotisations
    « au titre de l'année civile entière » (L. 731-10-1 du code rural), et le
    régime en compte « les 4 trimestres de l'année de cessation d'activité
    même s'il s'agit de l'année d'arrêt du compte » (circulaire Cnav
    n° 2004/8, point 3232 ; exposé « Durée d'assurance pour le taux plein »
    de la Cnav). Parti le 1er août 2024 après vingt-quatre ans d'exploitation,
    l'exploitant compte quatre trimestres en 2024, et non deux, dans la durée
    de son régime (140) comme dans la durée tous régimes du taux (160). Ni le
    salarié qui part la même année, ni l'exploitant installé l'année de son
    départ (L. 731-10-1 lit sa situation au 1er janvier), ni celui qui quitte
    l'agriculture pour un autre métier (R. 731-83). Dans les deux moteurs."""
    import json
    import shutil
    import subprocess

    construites = [_exploitant_parti_en_aout_2024(),
                   _exploitant_parti_en_aout_2024("salarie_prive_non_cadre"),
                   _exploitant_parti_en_aout_2024(depuis=2024)]
    carrieres = [Carriere.depuis_chronologie(c, simulateur.macro) for c in construites]
    assert str(carrieres[0].date_liquidation) == "août 2024"
    assert [facade.annee_de_cessation_agricole(c) for c in carrieres] == [2024, None, None]
    durees = [releve.construire(simulateur.scenario_actuel, c).durees for c in carrieres]
    assert durees[0].plafond("assurance", 2024) == 4
    attendu = [[d.trimestres_par_regime.get("msa_non_salaries", 0),
                d.trimestres_par_regime.get("regime_general", 0), d.trimestres]
               for d in durees]
    assert attendu == [[140, 20, 160], [136, 22, 158], [2, 156, 158]]
    pension = next(p for p in simulateur.scenario_actuel.calculer(carrieres[0]).pensions_par_regime
                   if p.regime == "msa_non_salaries")
    assert "(140/169)" in pension.detail
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const obtenus = JSON.parse(process.argv[1]).map((construite) => {
  const carriere = Carriere.depuisChronologie(construite, simulateur.macro);
  const durees = construire(simulateur.scenarioActuel, carriere).durees;
  return [durees.trimestresParRegime.get("msa_non_salaries") ?? 0,
    durees.trimestresParRegime.get("regime_general") ?? 0, durees.trimestres];
});
process.stdout.write(JSON.stringify(obtenus));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construites)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == attendu


def _exploitant_en_stage_l_annee_ou_il_cesse() -> dict:
    """Né en 1966, salarié de 1989 à 1995, exploitant agricole de 1996 à son
    départ du 1er juin 2030, en stage de formation de janvier à mai 2030 : le
    stage, sans ligne de carrière au régime général, y valide trois
    trimestres en 2030 de ses cent cinquante jours, dont le seul premier
    précède le trimestre civil de l'effet."""
    from retraite_notionnelle import chronologie

    return chronologie.completer(chronologie.avec_periodes_assimilees(
        chronologie.du_releve(
            annee_naissance=1966, sexe="H", age_liquidation=64.35, releve=[
                LigneRelevee(annee=annee, affiliation="salarie_prive_non_cadre"
                             if annee < 1996 else "exploitant_agricole", revenu=20000.0)
                for annee in range(1989, 2031)]),
        [{"motif": "stage_de_formation_professionnelle", "debut": "2030-01-01",
          "fin": "2030-05-31"}]))


def test_r_173_3_2_arrete_les_regimes_alignes_au_trimestre_civil_l_annee_ou_l_exploitant_cesse(
        simulateur):
    """R. 173-3-2, II, arrête les durées qu'il répartit « pour les régimes
    mentionnés à l'article L. 173-1-2, au dernier jour du trimestre civil
    précédant l'entrée en jouissance de la pension et, pour le régime des
    personnes non salariées des professions agricoles, au 31 décembre de
    l'année civile de l'entrée en jouissance de la pension » ; R. 351-1
    arrête de même au trimestre civil la durée qui proratise la pension du
    régime général. L'année où l'exploitant cesse, cotisée entière
    (L. 731-10-1 du code rural), vaut ses quatre trimestres à son régime et à
    la durée tous régimes, non aux régimes alignés. L'exploitant en stage de
    janvier à mai 2030 (:func:`_exploitant_en_stage_l_annee_ou_il_cesse`)
    compte 29 trimestres au régime général, les 28 de son salariat et le
    premier de 2030, et non 31 ; 140 au sien, 168 en tout. Des vingt-cinq
    années, 4 vont aux régimes alignés et 21 au sien (25 × 29/169 = 4,29 ;
    25 × 140/169 = 20,71), et non 5 et 20 (25 × 31/171 = 4,53 ;
    25 × 140/171 = 20,47) ; les 21 se partagent en 12 d'avant 2016 et 9
    depuis (21 × 80/140 ; 21 × 60/140). Dans les deux moteurs."""
    import json
    import shutil
    import subprocess

    construite = _exploitant_en_stage_l_annee_ou_il_cesse()
    carriere = Carriere.depuis_chronologie(construite, simulateur.macro)
    assert str(carriere.date_liquidation) == "juin 2030"
    assert facade.annee_de_cessation_agricole(carriere) == 2030
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    assert durees.par_annee["assurance"]["regime_general"][2030] == 3
    attendu = [durees.trimestres_par_regime["regime_general"],
               durees.trimestres_par_regime["msa_non_salaries"], durees.trimestres,
               liquider.duree_du_regime_aligne(carriere, durees, ("regime_general",))]
    assert attendu == [29, 140, 168, 29]
    assert durees.plafond("assurance", 2030) == 4
    details = {p.regime: p.detail
               for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}
    assert "× 29/" in details["regime_general"]
    assert "4 années au plus au salaire annuel moyen (R. 173-3-2)" in details["regime_general"]
    assert ("moyenne arrondie des 12 meilleures années d'avant 2016, sur 80 trimestres"
            in details["msa_non_salaries"])
    assert "revenu des 9 meilleures années depuis 2016" in details["msa_non_salaries"]
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
import { dureeDuRegimeAligne } from "./moteur/js/droit/liquider.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const carriere = Carriere.depuisChronologie(JSON.parse(process.argv[1]), simulateur.macro);
const durees = construire(simulateur.scenarioActuel, carriere).durees;
const details = Object.fromEntries(simulateur.scenarioActuel.calculer(carriere)
  .pensions_par_regime.map((p) => [p.regime, p.detail]));
process.stdout.write(JSON.stringify({
  durees: [durees.trimestresParRegime.get("regime_general"),
    durees.trimestresParRegime.get("msa_non_salaries"), durees.trimestres,
    dureeDuRegimeAligne(carriere, durees, ["regime_general"])],
  details: [details.regime_general, details.msa_non_salaries] }));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construite)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    obtenus = json.loads(execution.stdout)
    assert obtenus["durees"] == attendu
    assert obtenus["details"] == [details["regime_general"], details["msa_non_salaries"]]


def _points_agricoles_de_l_annee(points, annee: int) -> dict[str, float]:
    """Les points que les deux régimes des non-salariés agricoles portent au
    compte d'une année, depuis les crédits ``(régime, année, points, …)``."""
    cumul: dict[str, float] = {}
    for code, annee_credit, nombre, *_ in points:
        if annee_credit == annee and code in ("msa_non_salaries", "msa_rco"):
            cumul[code] = cumul.get(code, 0.0) + nombre
    return {code: round(nombre, 6) for code, nombre in cumul.items()}


def _agricole_parti_en_aout_2024(affiliation: str) -> dict:
    """Né en 1962, salarié de 1985 à 1990, ``affiliation`` agricole ensuite à
    12 000 € par an, jusqu'à son départ du 1er août 2024 : 7 000 € pour les
    sept mois de 2024."""
    from retraite_notionnelle import chronologie

    return chronologie.completer(chronologie.du_releve(
        annee_naissance=1962, sexe="H", age_liquidation=62.5, releve=[
            LigneRelevee(annee=annee,
                         affiliation=affiliation if annee >= 1990 else "salarie_prive_non_cadre",
                         revenu=7000.0 if annee == 2024 else 12000.0)
            for annee in range(1985, 2025)]))


def test_l_annee_ou_l_exploitant_agricole_cesse_lui_vaut_les_points_d_une_annee(simulateur):
    """Les cotisations de l'année où l'exploitant cesse sont dues « au titre de
    l'année civile entière » (L. 731-10-1 du code rural), sur un revenu annuel,
    la moyenne de ceux des trois années qui précèdent (L. 731-15), et elles
    donnent droit, « pour l'année au titre de laquelle elles sont dues », aux
    points de la retraite proportionnelle (R. 732-70) comme à ceux de la RCO
    (D. 732-155) : ceux d'une année, et non ceux de ses mois. Parti le
    1er août 2024, le chef à 12 000 € par an, 7 000 € pour ses sept mois de
    2024, a en 2024 les 30 points du 3° de R. 732-71 (entre 800 SMIC horaires,
    9 320 €, et deux fois le minimum contributif, 17 592,76 €), et non les 23
    de ses 7 000 € (2°), comptés pour sept douzièmes ; et les 133 points de
    l'assiette minimale de la RCO (1 820 SMIC, 21 203 €, D. 732-155, I, 1°).
    Le collaborateur, sur ses forfaits : 16 points (400 SMIC, 1° de R. 732-71,
    porté au plancher de R. 732-73) et 88 (D. 732-155, II), et non leurs sept
    douzièmes. Dans les deux moteurs."""
    import json
    import shutil
    import subprocess

    construites = [_agricole_parti_en_aout_2024("exploitant_agricole"),
                   _agricole_parti_en_aout_2024("collaborateur_agricole")]
    carrieres = [Carriere.depuis_chronologie(c, simulateur.macro) for c in construites]
    assert [facade.annee_de_cessation_agricole(c) for c in carrieres] == [2024, 2024]
    attendu = [{"msa_non_salaries": 30.0, "msa_rco": 133.0},
               {"msa_non_salaries": 16.0, "msa_rco": 88.0}]
    assert [_points_agricoles_de_l_annee(
        releve.construire(simulateur.scenario_actuel, c).droits.points, 2024)
        for c in carrieres] == attendu
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const obtenus = JSON.parse(process.argv[1]).map((construite) => {
  const carriere = Carriere.depuisChronologie(construite, simulateur.macro);
  return [...construire(simulateur.scenarioActuel, carriere).droits.points];
});
process.stdout.write(JSON.stringify(obtenus));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construites)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert [_points_agricoles_de_l_annee(points, 2024)
            for points in json.loads(execution.stdout)] == attendu


def _annee_agricole_en_deux_moteurs(simulateur, naissance: dict, lignes: list[dict],
                                    annee: int) -> dict:
    """Ce que la carrière de ces ``lignes`` fait de l'``annee``, dans les deux
    moteurs : la part cotisée et les trimestres de chacune de ses lignes, la
    qualité agricole de l'année et les points qu'elle porte aux deux régimes
    des non-salariés agricoles. Le JavaScript rend la même chose, ou le test
    échoue ; sans node, le Python seul."""
    import json
    import shutil
    import subprocess

    carriere = Carriere(**naissance, lignes=[AnneeCarriere(**ligne) for ligne in lignes])
    de_l_annee = [rang for rang, ligne in enumerate(carriere.lignes) if ligne.annee == annee]
    parts, trimestres = facade.parts_cotisees(carriere), facade.trimestres_retenus(carriere)
    obtenu = {
        "parts": [round(parts[rang], 6) for rang in de_l_annee],
        "trimestres": [trimestres[rang] for rang in de_l_annee],
        "qualite": facade.qualites_agricoles(carriere, [annee])[annee],
        "points": _points_agricoles_de_l_annee(
            releve.construire(simulateur.scenario_actuel, carriere).droits.points, annee),
    }
    if shutil.which("node") is None:
        return obtenu
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const [naissance, lignes, annee] = JSON.parse(process.argv[1]);
const carriere = new Carriere({
  ...naissance, lignes: lignes.map((ligne) => new AnneeCarriere(ligne)) });
process.stdout.write(JSON.stringify({
  parts: carriere.lignesDe(annee).map((ligne) => carriere.partCotiseeLigne(ligne)),
  trimestres: carriere.lignesDe(annee).map((ligne) => carriere.trimestresRetenus(ligne)),
  qualite: carriere.qualiteAgricole(annee),
  points: [...construire(simulateur.scenarioActuel, carriere).droits.points] }));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps([naissance, lignes, annee])],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    porte = json.loads(execution.stdout)
    porte["parts"] = [round(part, 6) for part in porte["parts"]]
    porte["points"] = _points_agricoles_de_l_annee(porte["points"], annee)
    assert porte == obtenu
    return obtenu


def test_l_annee_ou_l_exploitant_cesse_reste_au_statut_du_1er_janvier(simulateur):
    """Les cotisations des non-salariés agricoles « sont fixées pour chaque
    année civile », la situation du chef « appréciée au premier jour de l'année
    civile au titre de laquelle elles sont dues », et qui cesse en cours
    d'année les doit « au titre de l'année civile entière » (L. 731-10-1 du
    code rural ; R. 731-57) ; le statut pris après le 1er janvier ne doit rien
    avant l'année suivante (MSA, « Cotisations sociales des nouveaux
    installés »). Chef de 1990 à 12 000 € par an, parti le 1er août 2024, chef
    encore de janvier à mars 2024 (3 000 €), collaborateur d'avril à juillet :
    l'année est celle du chef, entière, ses quatre trimestres, les 30 points
    du 3° de R. 732-71 et les 133 de l'assiette minimale de la RCO
    (D. 732-155, I, 1°), et la ligne du collaborateur n'a rien — quand les
    deux lignes se partageaient les douze mois, trois septièmes et quatre
    septièmes, et 183 points de RCO. Dans les deux moteurs."""
    naissance = dict(annee_naissance=1962, sexe="H", jour_naissance=15, age_liquidation=62.5)
    lignes = ([dict(annee=annee, revenu=12000.0, affiliation="exploitant_agricole")
               for annee in range(1990, 2024)]
              + [dict(annee=2024, revenu=3000.0, affiliation="exploitant_agricole",
                      fraction_annee=3 / 12, trimestres_valides=1),
                 dict(annee=2024, revenu=4000.0, affiliation="collaborateur_agricole",
                      fraction_annee=4 / 12, trimestres_valides=1)])
    carriere = Carriere(**naissance, lignes=[AnneeCarriere(**ligne) for ligne in lignes])
    assert str(carriere.date_liquidation) == "août 2024"
    assert facade.annee_de_cessation_agricole(carriere) == 2024
    assert _annee_agricole_en_deux_moteurs(simulateur, naissance, lignes, 2024) == {
        "parts": [1.0, 0.0], "trimestres": [4, 0], "qualite": "chef",
        "points": {"msa_non_salaries": 30.0, "msa_rco": 133.0}}


def test_l_annee_du_deces_du_chef_d_exploitation_se_cotise_au_prorata(simulateur):
    """En cas de décès du chef d'exploitation, les cotisations « dues au titre
    de l'année au cours de laquelle est survenu le décès sont calculées au
    prorata de la fraction de l'année considérée comprise entre le 1er janvier
    et la date du décès » (L. 731-10-1 du code rural, depuis le 19 décembre
    2008 ; réponse à la question écrite n° 10883, JO du 3 février 2026), sauf
    option du conjoint survivant pour l'année entière (D. 731-57-1), que le
    modèle ne lit pas. L'année n'est plus cotisée entière, comme celle où il
    cesse, mais au prorata, comme celle où il prend un autre métier
    (R. 731-83). Mort le 15 août 2024, le chef de 1990 à 12 000 € par an, dont
    la carrière s'arrête au 1er juillet, premier jour du trimestre civil du
    décès (exposé de la Cnav, « Retraite de l'assuré décédé »), cotise les six
    mois de 2024, et non douze ; ses trimestres, ceux de ses mois, deux et non
    quatre ; ses points, ceux d'une année au prorata : à la proportionnelle,
    les 30 points du 3° de R. 732-71 pour les 12 000 € de son année (entre
    800 SMIC horaires à 11,65 € et deux fois le minimum contributif), comptés
    pour six mois, 15 ; à la RCO, le « nombre annuel de points » de D. 732-155, les 133 de
    l'assiette minimale. Mort en août 2005, avant la loi, il cotise l'année
    entière ; le collaborateur mort en août 2024 aussi : le prorata est celui
    du décès du chef. Dans les deux moteurs."""
    from retraite_notionnelle.calendrier import DateMois

    def au_deces(annee: int, affiliation: str) -> tuple[dict, list[dict]]:
        lignes = [dict(annee=a, revenu=12000.0, affiliation=affiliation)
                  for a in range(1990, annee + 1)]
        vivante = Carriere(annee_naissance=1962, sexe="H", jour_naissance=15,
                           age_liquidation=64.0,
                           lignes=[AnneeCarriere(**ligne) for ligne in lignes])
        arretee = facade.arretee_au_deces(vivante, DateMois(annee, 7))
        assert str(arretee.date_liquidation) == f"juillet {annee}"
        return dict(annee_naissance=1962, sexe="H", jour_naissance=15,
                    age_liquidation=arretee.age_liquidation, au_deces=True), lignes

    cas = {"chef 2024": (2024, "exploitant_agricole"), "chef 2005": (2005, "exploitant_agricole"),
           "collaborateur 2024": (2024, "collaborateur_agricole")}
    obtenus = {}
    for nom, (annee, affiliation) in cas.items():
        naissance, lignes = au_deces(annee, affiliation)
        carriere = Carriere(**naissance, lignes=[AnneeCarriere(**ligne) for ligne in lignes])
        obtenus[nom] = (facade.annee_de_cessation_agricole(carriere),
                        _annee_agricole_en_deux_moteurs(simulateur, naissance, lignes, annee))
    assert obtenus["chef 2024"] == (None, {
        "parts": [0.5], "trimestres": [2], "qualite": "chef",
        "points": {"msa_non_salaries": 15.0, "msa_rco": 133.0}})
    cessation, annee_2005 = obtenus["chef 2005"]
    assert (cessation, annee_2005["parts"], annee_2005["trimestres"]) == (2005, [1.0], [4])
    assert obtenus["collaborateur 2024"] == (2024, {
        "parts": [1.0], "trimestres": [4], "qualite": "collaborateur",
        "points": {"msa_non_salaries": 16.0, "msa_rco": 88.0}})


def _exploitant_parti_en_aout_2028(revenu_2028: float) -> dict:
    """Né en 1964, exploitant agricole de 1990 à son départ du 1er août 2028,
    à 15 000 € par an, et à ``revenu_2028`` pour les sept mois de 2028."""
    from retraite_notionnelle import chronologie

    return chronologie.completer(chronologie.du_releve(
        annee_naissance=1964, sexe="H", age_liquidation=64.5, releve=[
            LigneRelevee(annee=annee, affiliation="exploitant_agricole",
                         revenu=revenu_2028 if annee == 2028 else 15000.0)
            for annee in range(1990, 2029)]))


def test_le_revenu_de_l_annee_ou_l_exploitant_cesse_entre_dans_sa_moyenne(simulateur):
    """Depuis 2026, les droits des non-salariés agricoles « sont déterminés en
    tenant compte des cotisations versées et arrêtées au dernier jour de
    l'année civile de l'entrée en jouissance de la pension » (R. 732-60, 1°,
    par dérogation à R. 351-1), et celles de l'année où l'exploitant cesse
    sont dues pour l'année entière (L. 731-10-1) : le revenu de cette année,
    celui de ses mois porté à douze, entre dans le revenu annuel moyen du 1° de
    L. 732-24, sous le plafond de l'année entière. Parti le 1er août 2028,
    l'exploitant de 1990 a 52 de ses 156 trimestres depuis 2016, donc huit de
    ses vingt-cinq années (R. 173-3-2) : 24 500 € au lieu de 21 000 € pour les
    sept mois de 2028, l'année de sa liquidation, soit 42 000 € l'an au lieu de
    36 000 €, ajoutent 750 € à la moyenne. Dans les deux moteurs."""
    import json
    import re
    import shutil
    import subprocess

    def moyenne(detail: str) -> float:
        trouve = re.search(r"revenu annuel moyen ([\d,]+\.\d+) €", detail)
        assert trouve is not None, detail
        return float(trouve.group(1).replace(",", ""))

    construites = [_exploitant_parti_en_aout_2028(revenu) for revenu in (21000.0, 24500.0)]
    carrieres = [Carriere.depuis_chronologie(c, simulateur.macro) for c in construites]
    assert [str(c.date_liquidation) for c in carrieres] == ["août 2028"] * 2
    assert [facade.annee_de_cessation_agricole(c) for c in carrieres] == [2028, 2028]
    details = [next(p.detail for p in simulateur.scenario_actuel.calculer(c).pensions_par_regime
                    if p.regime == "msa_non_salaries") for c in carrieres]
    assert all("× 52/170" in d and "8 meilleures années depuis 2016" in d for d in details)
    assert moyenne(details[1]) - moyenne(details[0]) == pytest.approx(750.0, abs=0.01)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const obtenus = JSON.parse(process.argv[1]).map((construite) => {
  const carriere = Carriere.depuisChronologie(construite, simulateur.macro);
  return simulateur.scenarioActuel.calculer(carriere).pensions_par_regime
    .find((p) => p.regime === "msa_non_salaries").detail;
});
process.stdout.write(JSON.stringify(obtenus));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construites)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert [moyenne(d) for d in json.loads(execution.stdout)] == pytest.approx(
        [moyenne(d) for d in details], abs=0.01)


def _installe_en_juillet(installation: int, naissance: int, depart: int,
                         revenu_du_semestre: float = 6000.0) -> list[dict]:
    """Salarié de ses vingt-trois ans à 20 000 € par an, encore de janvier à
    juin de l'``installation`` (10 000 €) ; exploitant agricole de juillet à
    décembre (``revenu_du_semestre``), puis à 12 000 € par an jusqu'à
    l'année de son ``depart``."""
    return ([dict(annee=annee, revenu=20000.0, affiliation="salarie_prive_non_cadre")
             for annee in range(naissance + 23, installation)]
            + [dict(annee=installation, revenu=10000.0,
                    affiliation="salarie_prive_non_cadre",
                    fraction_annee=0.5, trimestres_valides=2),
               dict(annee=installation, revenu=revenu_du_semestre,
                    affiliation="exploitant_agricole",
                    fraction_annee=0.5, trimestres_valides=2)]
            + [dict(annee=annee, revenu=12000.0, affiliation="exploitant_agricole")
               for annee in range(installation + 1, depart + 1)])


def test_l_exploitant_installe_apres_le_1er_janvier_ne_cotise_rien_pour_l_annee(simulateur):
    """Les cotisations des non-salariés agricoles « sont fixées pour chaque
    année civile », et la situation de l'exploitant « est appréciée au premier
    jour de l'année civile au titre de laquelle elles sont dues » (L. 731-10-1
    du code rural ; R. 731-57 ; article 2 du décret n° 84-936 du 22 octobre
    1984, depuis le 23 octobre 1984) : « si vous vous installez après le
    1er janvier d'une année, vous ne serez redevable de cotisations et
    contributions qu'à partir de l'année suivante » (MSA, « Cotisations
    sociales des nouveaux installés » ; réponses ministérielles aux questions
    écrites n° 42225 de 2004 et n° 10883 de 2026). Sans cotisation, l'année ne
    porte au compte ni points de retraite proportionnelle (R. 732-70, « pour
    l'année au titre de laquelle elles sont dues »), ni points de RCO
    (D. 732-155, III), ni trimestres (R. 732-48 : l'année « au cours de
    laquelle l'assuré s'est acquitté de l'ensemble des cotisations dont il
    était redevable »). Installé le 1er juillet 2010, l'exploitant n'a rien au
    régime agricole en 2010, où le régime général garde ses deux trimestres
    salariés ; en 2011, sa première année cotisée, les 30 points du 3° de
    R. 732-71 (12 000 €, entre 800 SMIC horaires, 7 200 €, et deux fois le
    minimum contributif) et les 100 de l'assiette minimale de la RCO (1 820
    SMIC, 16 380 €). Installé en juillet 1984, avant le décret, il garde les
    deux trimestres de ses mois : la règle n'est lue que depuis les
    cotisations de 1985. Dans les deux moteurs."""
    import json
    import shutil
    import subprocess

    cas = {"2010": dict(lignes=_installe_en_juillet(2010, 1962, 2024), naissance=1962,
                        age=62.5, annee=2010),
           "1984": dict(lignes=_installe_en_juillet(1984, 1940, 2000), naissance=1940,
                        age=60.0, annee=1984)}

    def carriere(entree: dict) -> Carriere:
        return Carriere(annee_naissance=entree["naissance"], mois_naissance=1,
                        jour_naissance=15, sexe="H", age_liquidation=entree["age"],
                        lignes=[AnneeCarriere(**ligne) for ligne in entree["lignes"]])

    carrieres = {nom: carriere(entree) for nom, entree in cas.items()}
    trimestres = {nom: [retenus for ligne, retenus in zip(c.lignes, facade.trimestres_retenus(c))
                        if ligne.annee == cas[nom]["annee"]]
                  for nom, c in carrieres.items()}
    attendus = {"2010": [2, 0], "1984": [2, 2]}
    assert trimestres == attendus
    points = releve.construire(simulateur.scenario_actuel, carrieres["2010"]).droits.points
    assert _points_agricoles_de_l_annee(points, 2010) == {}
    assert _points_agricoles_de_l_annee(points, 2011) == {"msa_non_salaries": 30.0,
                                                          "msa_rco": 100.0}
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const obtenus = {};
for (const [nom, cas] of Object.entries(JSON.parse(process.argv[1]))) {
  const carriere = new Carriere({
    annee_naissance: cas.naissance, mois_naissance: 1, jour_naissance: 15, sexe: "H",
    age_liquidation: cas.age, lignes: cas.lignes.map((ligne) => new AnneeCarriere(ligne)) });
  obtenus[nom] = {
    trimestres: carriere.lignesDe(cas.annee).map((ligne) => carriere.trimestresRetenus(ligne)),
    points: [...construire(simulateur.scenarioActuel, carriere).droits.points] };
}
process.stdout.write(JSON.stringify(obtenus));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(cas)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    obtenus = json.loads(execution.stdout)
    assert {nom: obtenu["trimestres"] for nom, obtenu in obtenus.items()} == attendus
    assert [_points_agricoles_de_l_annee(obtenus["2010"]["points"], annee)
            for annee in (2010, 2011)] == [{}, {"msa_non_salaries": 30.0, "msa_rco": 100.0}]


def test_l_annee_d_installation_n_entre_pas_dans_le_revenu_moyen_agricole(simulateur):
    """Depuis 2026, le revenu annuel moyen de l'exploitant est fait de ses
    meilleures années de revenus cotisés depuis 2016 (L. 732-24, 1° ;
    R. 173-3-2). L'année où il s'installe après le 1er janvier, il ne cotise
    rien (L. 731-10-1) : le revenu de ses mois n'y entre pas. Installé le
    1er juillet 2017, parti le 1er août 2030, l'exploitant a la même moyenne
    que son semestre de 2017 lui ait rapporté 6 000 € ou 30 000 €, quand ces
    30 000 € comptaient parmi ses meilleures années. Dans les deux moteurs."""
    import json
    import re
    import shutil
    import subprocess

    def moyenne(detail: str) -> float:
        trouve = re.search(r"revenu annuel moyen ([\d,]+\.\d+) €", detail)
        assert trouve is not None, detail
        return float(trouve.group(1).replace(",", ""))

    lignes = [_installe_en_juillet(2017, 1966, 2030, revenu) for revenu in (6000.0, 30000.0)]
    carrieres = [Carriere(annee_naissance=1966, mois_naissance=1, jour_naissance=15, sexe="H",
                          age_liquidation=64.5,
                          lignes=[AnneeCarriere(**ligne) for ligne in liste])
                 for liste in lignes]
    assert [str(c.date_liquidation) for c in carrieres] == ["août 2030"] * 2
    details = [next(p.detail for p in simulateur.scenario_actuel.calculer(c).pensions_par_regime
                    if p.regime == "msa_non_salaries") for c in carrieres]
    assert moyenne(details[1]) == pytest.approx(moyenne(details[0]), abs=0.01)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const obtenus = JSON.parse(process.argv[1]).map((lignes) => {
  const carriere = new Carriere({
    annee_naissance: 1966, mois_naissance: 1, jour_naissance: 15, sexe: "H",
    age_liquidation: 64.5, lignes: lignes.map((ligne) => new AnneeCarriere(ligne)) });
  return simulateur.scenarioActuel.calculer(carriere).pensions_par_regime
    .find((p) => p.regime === "msa_non_salaries").detail;
});
process.stdout.write(JSON.stringify(obtenus));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(lignes)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert [moyenne(d) for d in json.loads(execution.stdout)] == pytest.approx(
        [moyenne(d) for d in details], abs=0.01)


#: Le SMIC horaire brut au 1er janvier, de 2016 à 2025 (décrets annuels de
#: revalorisation), sur lequel D. 731-120 assied les cotisations minimales.
_SMIC_AU_1ER_JANVIER = {2016: 9.67, 2017: 9.76, 2018: 9.88, 2019: 10.03, 2020: 10.15,
                        2021: 10.25, 2022: 10.57, 2023: 11.27, 2024: 11.65, 2025: 11.88}


def _chef_de_1990_a_2025(revenus: dict[int, float]) -> list[dict]:
    """Chef d'exploitation à titre principal de 1990 à 2025, à 12 000 € par an
    jusqu'en 2015, puis aux ``revenus`` de chaque année ; salarié en 2026 et en
    2027, à 20 000 € par an."""
    return ([dict(annee=annee, revenu=12000.0, affiliation="exploitant_agricole")
             for annee in range(1990, 2016)]
            + [dict(annee=annee, revenu=revenus[annee], affiliation="exploitant_agricole")
               for annee in range(2016, 2026)]
            + [dict(annee=annee, revenu=20000.0, affiliation="salarie_prive_non_cadre")
               for annee in (2026, 2027)])


def test_le_revenu_des_annees_cotisees_au_minimum_se_tire_des_cotisations(simulateur):
    """De 2016 à 2025, le chef d'exploitation dont l'AVI, la cotisation du 1° de
    L. 731-42, a été « portée à [sa] valeur minimale », 3,32 % de 800 SMIC
    horaires (D. 731-120, 1° ; D. 731-121), entre dans le revenu annuel moyen du
    1° de L. 732-24 pour « le rapport entre les montants totaux des cotisations
    qu'[il a] acquittées au titre de l'assurance vieillesse de base et les taux
    des cotisations en vigueur pour l'année considérée », et non pour son
    revenu relevé à 600 SMIC : l'AVA plafonnée, 11,55 % (D. 731-122), et
    l'AVA déplafonnée, 2,14 % en 2016 et 2,24 % depuis (D. 731-124), ont
    600 SMIC pour assiette minimale (D. 731-120, 2°). Au minimum,
    (3,32 % × 800 + 13,79 % × 600) / 17,11 % = 638,81 SMIC ; à 700 SMIC,
    (3,32 % × 800 + 13,79 % × 700) / 17,11 % = 719,40. En 2016, à 3 000 €
    et 9,67 € de SMIC, (3,32 % × 800 + 13,69 % × 600) / 17,01 % × 9,67 =
    6 179,48 € ; en 2020, à 10,15 €, 7 000 € valent 7 217,32 € et 9 000 €,
    au-dessus de 800 SMIC, restent 9 000 €. Le chef de 1990 à 2025, parti
    le 1er janvier 2028 après deux ans de salariat, retient sept années
    depuis 2016 (R. 173-3-2), les mêmes à 2 000 € par an, à 700 et à
    1 000 SMIC de chaque année : sa moyenne vaut 0,638 81 et 0,719 40 fois
    celle du chef à 1 000 SMIC, et non 0,6 et 0,7. Dans les deux moteurs."""
    import json
    import re
    import shutil
    import subprocess

    def moyenne(detail: str) -> float:
        trouve = re.search(r"revenu annuel moyen ([\d,]+\.\d+) €", detail)
        assert trouve is not None, detail
        return float(trouve.group(1).replace(",", ""))

    annuels = [(liquider.revenu_des_cotisations_minimales(2016, 3000.0, 9.67)),
               liquider.revenu_des_cotisations_minimales(2020, 7000.0, 10.15),
               liquider.revenu_des_cotisations_minimales(2020, 9000.0, 10.15)]
    attendus = [6179.48, 7217.32, 9000.0]
    assert annuels == pytest.approx(attendus, abs=0.005)
    lignes = [_chef_de_1990_a_2025({annee: revenu for annee in _SMIC_AU_1ER_JANVIER})
              for revenu in (2000.0,)]
    lignes += [_chef_de_1990_a_2025({annee: multiple * smic
                                     for annee, smic in _SMIC_AU_1ER_JANVIER.items()})
               for multiple in (700, 1000)]
    carrieres = [Carriere(annee_naissance=1963, mois_naissance=12, jour_naissance=15,
                          sexe="H", age_liquidation=64.0,
                          lignes=[AnneeCarriere(**ligne) for ligne in liste])
                 for liste in lignes]
    assert [str(c.date_liquidation) for c in carrieres] == ["janvier 2028"] * 3
    details = [next(p.detail for p in simulateur.scenario_actuel.calculer(c).pensions_par_regime
                    if p.regime == "msa_non_salaries") for c in carrieres]
    assert all("× 40/" in d and "7 meilleures années depuis 2016" in d for d in details)
    moyennes = [moyenne(d) for d in details]
    rapports = [moyennes[0] / moyennes[2], moyennes[1] / moyennes[2]]
    assert rapports == pytest.approx([0.6388077, 0.7194039], abs=5e-6)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { revenuDesCotisationsMinimales } from "./moteur/js/droit/liquider.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const details = JSON.parse(process.argv[1]).map((lignes) => {
  const carriere = new Carriere({
    annee_naissance: 1963, mois_naissance: 12, jour_naissance: 15, sexe: "H",
    age_liquidation: 64.0, lignes: lignes.map((ligne) => new AnneeCarriere(ligne)) });
  return simulateur.scenarioActuel.calculer(carriere).pensions_par_regime
    .find((p) => p.regime === "msa_non_salaries").detail;
});
const annuels = [revenuDesCotisationsMinimales(2016, 3000.0, 9.67),
  revenuDesCotisationsMinimales(2020, 7000.0, 10.15),
  revenuDesCotisationsMinimales(2020, 9000.0, 10.15)];
process.stdout.write(JSON.stringify({ details, annuels }));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(lignes)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    obtenus = json.loads(execution.stdout)
    assert obtenus["annuels"] == pytest.approx(attendus, abs=0.005)
    assert [moyenne(d) for d in obtenus["details"]] == pytest.approx(moyennes, abs=0.01)


def test_les_points_de_chef_de_1952_a_1972_se_majorent_annee_par_annee():
    """Pour les pensions qui prennent effet depuis 2026, les majorations des
    points acquis du 1er juillet 1952 au 31 décembre 1972, fixées selon « le
    nombre moyen de leurs points au titre de l'ensemble de la période »,
    « s'appliquent séparément pour chacune des années civiles comprises dans
    cette période », et « sauf si le résultat est déjà entier, les nombres de
    points annuels ainsi obtenus sont arrondis aux entiers supérieurs »
    (R. 732-67). Leur taux est celui de D. 732-77 dans sa rédaction
    antérieure au décret n° 2025-1409, qui codifiait l'article 2 du décret
    n° 86-1084 (la majoration de 17 % de D. 732-76 n'est pas appliquée,
    faute d'un texte qui dise son cumul) : sur les points « acquis par les chefs
    d'exploitation ou d'entreprise agricole », 5 % quand leur nombre annuel
    moyen P est « compris entre 15 et 19,51 » ; « T p. 100 = 3,19 P - 57,23 »
    jusqu'à 27,34 ; « T p. 100 = 1,93 P - 22,74 » au-delà, « dans la limite
    d'une majoration de 45 % » (R. 732-67) ; rien sous quinze points. À
    22,5 points, 3,19 × 22,5 - 57,23 = 14,545 % ; à 27,34, 29,9846 % ; à 30,
    1,93 × 30 - 22,74 = 35,16 % ; à 40, 54,46 %, ramenés à 45 %. Le chef à
    quinze points de 1961 à 1966 et à trente de 1967 à 1973 a 22,5 points de
    moyenne sur les douze années de la période : 15 × 1,145 45 = 17,18 en
    font 18, et 30 × 1,145 45 = 34,36 en font 35 ; 1973, après la période,
    garde ses 30 points, et ses années de conjoint collaborateur, de 1955 à
    1960, leurs 40, hors de la moyenne. À 20 et 15 points, la moyenne de 17,5
    donne 5 % : 21 points tout ronds, et 15,75 en font 16. Sous quinze points
    de moyenne, rien ne bouge. Dans les deux moteurs."""
    import json
    import shutil
    import subprocess

    moyennes = [14.9, 15.0, 19.5, 22.5, 27.34, 30.0, 40.0]
    taux_attendus = [0.0, 0.05, 0.05, 0.14545, 0.299846, 0.3516, 0.45]
    assert [liquider.taux_de_majoration_de_1952_a_1972(p) for p in moyennes] == pytest.approx(
        taux_attendus, abs=1e-9)
    cas = [
        ({**{annee: 40.0 for annee in range(1955, 1961)},
          **{annee: 15.0 for annee in range(1961, 1967)},
          **{annee: 30.0 for annee in range(1967, 1974)}}, list(range(1961, 1974))),
        ({1960: 20.0, 1961: 15.0}, [1960, 1961]),
        ({1960: 14.5, 1961: 13.25}, [1960, 1961]),
    ]
    attendus = [
        ({**{annee: 40.0 for annee in range(1955, 1961)},
          **{annee: 18.0 for annee in range(1961, 1967)},
          **{annee: 35.0 for annee in range(1967, 1973)}, 1973: 30.0}, 0.14545, 22.5),
        ({1960: 21.0, 1961: 16.0}, 0.05, 17.5),
        ({1960: 14.5, 1961: 13.25}, 0.0, 13.875),
    ]
    for (points, chef), (majores, taux, moyenne) in zip(cas, attendus):
        obtenu = liquider.majorer_les_points_de_1952_a_1972(points, chef)
        assert obtenu[0] == majores
        assert obtenu[1:] == pytest.approx((taux, moyenne), abs=1e-9)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { majorerLesPointsDe1952A1972, tauxDeMajorationDe1952A1972 }
  from "./moteur/js/droit/liquider.js";
const { moyennes, cas } = JSON.parse(process.argv[1]);
const taux = moyennes.map((p) => tauxDeMajorationDe1952A1972(p));
const majores = cas.map(([points, chef]) => {
  const [resultat, t, moyenne] = majorerLesPointsDe1952A1972(
    new Map(Object.entries(points).map(([annee, p]) => [Number(annee), p])), chef);
  return [Object.fromEntries(resultat), t, moyenne];
});
process.stdout.write(JSON.stringify({ taux, majores }));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script,
         json.dumps({"moyennes": moyennes, "cas": cas})],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    obtenus = json.loads(execution.stdout)
    assert obtenus["taux"] == pytest.approx(taux_attendus, abs=1e-9)
    for (resultat, taux, moyenne), (majores, attendu, moyenne_attendue) in zip(
            obtenus["majores"], attendus):
        assert resultat == {str(annee): points for annee, points in majores.items()}
        assert (taux, moyenne) == pytest.approx((attendu, moyenne_attendue), abs=1e-9)


def test_la_pension_agricole_de_2026_majore_les_points_de_chef_de_1952_a_1972(simulateur):
    """Le chef d'exploitation de 1968 à 1972, salarié ensuite jusqu'en 2012,
    qui ne liquide qu'en février 2028, à soixante-dix-huit ans, retient au
    régime trois années d'avant 2016 (R. 173-3-2) : ses années de chef y
    entrent majorées (R. 732-67). Son revenu vaut chaque année 14 000 € de
    2028, ramenés par les prix, sous le plafond de 1968 à 1972 : le moteur,
    qui n'a pas le barème d'avant 1981, lui donne chaque année les mêmes
    points p, ceux que vaut leur rendement, au-dessus des quinze du plancher,
    et une annuité de plus en 1968, 1969 et 1970 (décret n° 68-571) : leur
    moyenne P = (3 × 2p + 2p) / 5 = 1,6 p, qu'il affiche, fixe la majoration,
    que le test refait à la main : T = 3,19 P - 57,23 % pour P de 19,51 à
    27,34, puis 2p × (1 + T) arrondi à l'entier supérieur, que valent ses
    trois meilleures années, 1968 à 1970. Le conjoint collaborateur des
    mêmes années n'a, avant 1994, que la retraite forfaitaire (code rural
    ancien, art. 1122 et 1122-1) : aucun point, ni majoré ni retenu. Dans
    les deux moteurs."""
    import json
    import re
    import shutil
    import subprocess

    def moyenne_arrondie(detail: str) -> tuple[int, int]:
        trouve = re.search(r"(\d+) points par an, moyenne arrondie des (\d+) meilleures "
                           r"années d'avant 2016", detail)
        assert trouve is not None, detail
        return int(trouve.group(1)), int(trouve.group(2))

    macro = simulateur.scenario_actuel.macro
    lignes = [[dict(annee=annee, revenu=14000.0 / macro.coefficient_prix(annee, 2028),
                    affiliation=affiliation if annee < 1973 else "salarie_prive_non_cadre")
               for annee in range(1968, 2013)]
              for affiliation in ("exploitant_agricole", "collaborateur_agricole")]
    carrieres = [Carriere(annee_naissance=1950, mois_naissance=1, jour_naissance=15, sexe="H",
                          age_liquidation=78.0,
                          lignes=[AnneeCarriere(**ligne) for ligne in liste])
                 for liste in lignes]
    assert [str(c.date_liquidation) for c in carrieres] == ["février 2028"] * 2
    assert all(ligne["revenu"] < macro.plafond_securite_sociale(ligne["annee"])
               for ligne in lignes[0][:5])
    chef, collaborateur = [
        next(p.detail for p in simulateur.scenario_actuel.calculer(c).pensions_par_regime
             if p.regime == "msa_non_salaries") for c in carrieres]
    trouve = re.search(r"points de chef de 1952 à 1972 majorés de ([\d.]+)%, pour une "
                       r"moyenne de ([\d.]+) points par an \(R\. 732-67\)", chef)
    assert trouve is not None, chef
    taux, moyenne = float(trouve.group(1)) / 100, float(trouve.group(2))
    assert 19.51 < moyenne <= 27.34
    assert taux == pytest.approx((3.19 * moyenne - 57.23) / 100, abs=2e-4)
    par_an = moyenne / 1.6
    assert par_an > 15.0
    majores = 2 * par_an * (1 + (3.19 * moyenne - 57.23) / 100)
    # Loin d'un entier : la moyenne affichée à deux décimales suffit à l'arrondir.
    assert abs(majores - round(majores)) > 0.02
    assert moyenne_arrondie(chef) == (math.ceil(majores), 3)
    assert "majorés" not in collaborateur
    assert "points" not in collaborateur, collaborateur
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const details = JSON.parse(process.argv[1]).map((lignes) => {
  const carriere = new Carriere({
    annee_naissance: 1950, mois_naissance: 1, jour_naissance: 15, sexe: "H",
    age_liquidation: 78.0, lignes: lignes.map((ligne) => new AnneeCarriere(ligne)) });
  return simulateur.scenarioActuel.calculer(carriere).pensions_par_regime
    .find((p) => p.regime === "msa_non_salaries").detail;
});
process.stdout.write(JSON.stringify(details));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(lignes)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == [chef, collaborateur]


def test_les_points_de_chef_de_1952_a_1972_se_majorent_d_un_seul_taux_avant_2026():
    """Pour les pensions prises du 1er juillet 1986 au 31 décembre 2025, « le
    nombre de points acquis par les chefs d'exploitation ou d'entreprise
    agricole au titre de la période comprise entre le 1er juillet 1952 et le
    31 décembre 1972 est majoré de : 1° 5 % lorsque le nombre annuel moyen de
    points acquis par les intéressés au cours de cette période est compris
    entre 15 et 19,51 [...] 2° 5 à 30 % et de 30 à 45 % selon que [ce
    nombre] est compris entre 19,51 et 27,34 ou est supérieur à 27,34 »
    (D. 732-77, LEGIARTI000006597491, du 22 avril 2005 au 1er janvier 2026 ;
    avant, le décret n° 86-1084, article 2, LEGIARTI000006769405, « pour le
    calcul des retraites proportionnelles prenant effet postérieurement au
    30 juin 1986 ») : un seul taux sur les points de la période, sans
    l'arrondi par année que R. 732-67 n'écrit que depuis 2026. Le moteur, qui
    n'a pas le barème d'avant 1990, compte en points le rendement des
    cotisations de chaque année (cotisation × rendement / valeur de service),
    et majore du taux la pension qu'elles valent. Posé à la main, à 6 % de
    rendement et 3 € de valeur de service : 1 000 € font 20 points ; dix
    années de chef de 1960 à 1969, P = 20, T = 3,19 × 20 - 57,23 = 6,57 %, sur
    10 × 1 000 × 6 % = 600 €, soit 39,42 € ; 1965 versé en deux fois
    (600 € et 400 €) compte pour une année ; les années de conjoint
    collaborateur (1955 à 1959) et celles d'après 1972 (1973 et 1974) restent
    hors de la moyenne et de la majoration. 800 € font 16 points : 5 % de
    2 × 48 €, 4,80 €. 700 € font 14 points : rien. 1 500 € font 30 points :
    1,93 × 30 - 22,74 = 35,16 % de 3 × 90 €, 94,932 €. 2 000 € font 40 points :
    54,46 %, ramenés aux 45 % que le 2° donne pour plus haut taux, de 120 €,
    54 €. Une année de chef sans cotisation n'entre pas dans la moyenne :
    1 000 € en 1960 et rien en 1961 font P = 20, et 6,57 % de 60 €, 3,942 €.
    Dans les deux moteurs."""
    import json
    import shutil
    import subprocess

    cas = [
        ([(annee, 5000.0) for annee in range(1955, 1960)]
         + [(annee, 1000.0) for annee in range(1960, 1970) if annee != 1965]
         + [(1965, 600.0), (1965, 400.0), (1973, 1000.0), (1974, 1000.0)],
         list(range(1960, 1975))),
        ([(1952, 800.0), (1953, 800.0)], [1952, 1953]),
        ([(1960, 700.0), (1961, 700.0)], [1960, 1961]),
        ([(1970, 1500.0), (1971, 1500.0), (1972, 1500.0)], [1970, 1971, 1972]),
        ([(1972, 2000.0)], [1972]),
        ([(1960, 1000.0), (1961, 0.0)], [1960, 1961]),
        ([(1960, 1000.0)], []),
    ]
    attendus = [
        (39.42, 0.0657, 20.0),
        (4.80, 0.05, 16.0),
        (0.0, 0.0, 14.0),
        (94.932, 0.3516, 30.0),
        (54.0, 0.45, 40.0),
        (3.942, 0.0657, 20.0),
        (0.0, 0.0, 0.0),
    ]
    for (cotisations, chef), attendu in zip(cas, attendus):
        assert liquider.majoration_des_points_de_1952_a_1972_d_avant_2026(
            cotisations, chef, 0.06, 3.0) == pytest.approx(attendu, abs=1e-9)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { majorationDesPointsDe1952A1972DAvant2026 } from "./moteur/js/droit/liquider.js";
const cas = JSON.parse(process.argv[1]);
process.stdout.write(JSON.stringify(cas.map(([cotisations, chef]) =>
  majorationDesPointsDe1952A1972DAvant2026(cotisations, chef, 0.06, 3.0))));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(cas)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    obtenus = json.loads(execution.stdout)
    for obtenu, attendu in zip(obtenus, attendus):
        assert obtenu == pytest.approx(list(attendu), abs=1e-9)


def test_la_pension_agricole_de_1986_a_2025_majore_les_points_de_chef_de_1952_a_1972(
        simulateur):
    """La majoration des points de chef de 1952 à 1972 (décret n° 86-1084,
    article 2, puis D. 732-77) dans la pension que le moteur liquide, posée
    à la main. Le chef d'exploitation de 1971 à 1972, salarié ensuite, part
    à soixante-cinq ans ; son revenu vaut chaque année R € de son année de
    départ, ramenés par les prix, sous le plafond : chaque année lui vaut au
    régime R × 8,5 % de cotisation, revalorisée aux prix du départ, et
    R × 8,5 % × 6 % de pension. Le moteur la compte en points à la valeur de
    service de la fiche, 4,589 € de 2025 ramenés aux prix du départ, au
    rapport de 37,5 années à la durée requise depuis 1990 : P = R × 0,51 % /
    valeur, le taux T de D. 732-77, et la majoration T × 2 × R × 0,51 %.
    Le chef commence en 1971, après les annuités supplémentaires de 1968 à
    1970 (décret n° 68-571), que tient tests/test_points_agricoles_d_avant_1981.py.
    Le conjoint collaborateur des mêmes années n'a, avant 1994, que la
    retraite forfaitaire (code rural ancien, art. 1122 et 1122-1) : l'écart
    des deux pensions est le rendement des cotisations du chef et sa
    majoration, au coefficient d'âge près.
    Parti le 1er juin 1986, avant le 1er juillet, le chef n'a pas de majoration
    (article 2, « prenant effet postérieurement au 30 juin 1986 ») ; parti
    le 1er juillet 1986, à 9 000 € : P = 45,9 / 2,254 = 20,36 points, 7,72 %.
    Parti en février 1999 à 12 000 €, chef jusqu'en 1975 : P = 61,2 / 2,982 =
    20,52, 8,23 % sur ses seules années de 1971 et 1972. Parti en février
    2009 à 15 000 €, sous D. 732-77 : P = 76,5 / (3,539 × 150 / 152) = 21,90,
    12,63 %. Dans les deux moteurs."""
    import json
    import re
    import shutil
    import subprocess

    macro = simulateur.scenario_actuel.macro
    scenario = simulateur.scenario_actuel
    regime = simulateur.catalogue["msa_non_salaries"]
    # (naissance, mois, revenu, dernière année de chef, texte attendu, ou None)
    departs = [
        (1921, 5, 9000.0, 1972, None),
        (1921, 6, 9000.0, 1972, "décret n° 86-1084, article 2"),
        (1934, 1, 12000.0, 1975, "décret n° 86-1084, article 2"),
        (1944, 1, 15000.0, 1972, "D. 732-77"),
    ]
    motif = re.compile(
        r"majoration des points de chef de 1952 à 1972 ([\d,.]+) € \(([\d.]+)% pour une "
        r"moyenne de ([\d.]+) points par an, (décret n° 86-1084, article 2|D\. 732-77)\)")

    def carriere(naissance, mois, revenu, fin, affiliation):
        depart = naissance + 65 + (1 if mois == 12 else 0)
        lignes = [dict(annee=annee, revenu=revenu / macro.coefficient_prix(annee, depart),
                       affiliation=affiliation if annee <= fin else "salarie_prive_non_cadre")
                  for annee in range(1971, depart)]
        assert all(ligne["revenu"] < macro.plafond_securite_sociale(ligne["annee"])
                   for ligne in lignes if ligne["annee"] <= fin)
        return lignes, Carriere(annee_naissance=naissance, mois_naissance=mois,
                                jour_naissance=15, sexe="H", age_liquidation=65.0,
                                lignes=[AnneeCarriere(**ligne) for ligne in lignes])

    entrees, sorties = [], []
    for naissance, mois, revenu, fin, texte in departs:
        pensions = []
        for affiliation in ("exploitant_agricole", "collaborateur_agricole"):
            lignes, liquidee = carriere(naissance, mois, revenu, fin, affiliation)
            entrees.append([naissance, mois, lignes])
            pension = next(p for p in scenario.calculer(liquidee).pensions_par_regime
                           if p.regime == "msa_non_salaries")
            pensions.append(pension)
            sorties.append([pension.detail, pension.montant])
        chef, collaborateur = pensions
        cotisees = (fin - 1970) * revenu * 0.085
        assert f"cotisations revalorisées {cotisees:,.0f} €" in chef.detail
        assert "majoration des points" not in collaborateur.detail
        assert "rendement" not in collaborateur.detail, collaborateur.detail
        age = re.search(r"coefficient de majoration ([\d.]+)", chef.detail)
        coefficient_age = float(age.group(1)) if age else 1.0
        trouve = motif.search(chef.detail)
        if texte is None:
            assert trouve is None, chef.detail
            assert chef.montant - collaborateur.montant == pytest.approx(
                cotisees * 0.06 * coefficient_age, rel=1e-4)
            continue
        assert trouve is not None, chef.detail
        depart = naissance + 65
        periode = regime.a_la_date(date_d_effet(liquidee))
        assert (periode.valeur_point_euros, periode.valeur_point_annee) == (4.589, 2025)
        requis = ouvrir.duree_requise(scenario, periode, liquidee)[0]
        coefficient = (37.5 / (requis / 4.0)
                       if periode.bareme_points == "msa_proportionnelle" else 1.0)
        service = 4.589 * macro.coefficient_prix(2025, depart) * coefficient
        par_an = revenu * 0.085 * 0.06
        moyenne = par_an / service
        assert 19.51 < moyenne <= 27.34
        taux = (3.19 * moyenne - 57.23) / 100
        majoration = taux * 2 * par_an
        assert trouve.group(4) == texte
        assert float(trouve.group(3)) == pytest.approx(moyenne, abs=0.005)
        assert float(trouve.group(2)) == pytest.approx(taux * 100, abs=0.005)
        assert float(trouve.group(1).replace(",", "")) == pytest.approx(majoration, abs=0.005)
        assert chef.montant - collaborateur.montant == pytest.approx(
            (cotisees * 0.06 + majoration) * coefficient_age, rel=1e-4)
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const sorties = JSON.parse(process.argv[1]).map(([naissance, mois, lignes]) => {
  const carriere = new Carriere({
    annee_naissance: naissance, mois_naissance: mois, jour_naissance: 15, sexe: "H",
    age_liquidation: 65.0, lignes: lignes.map((ligne) => new AnneeCarriere(ligne)) });
  const pension = simulateur.scenarioActuel.calculer(carriere).pensions_par_regime
    .find((p) => p.regime === "msa_non_salaries");
  return [pension.detail, pension.montant];
});
process.stdout.write(JSON.stringify(sorties));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(entrees)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == sorties


def test_l_annee_ou_l_exploitant_cesse_avant_son_depart_compte_entiere(simulateur):
    """L. 731-10-1 du code rural ne vise pas la seule année du départ : qui
    cesse en cours d'année, laquelle que ce soit, doit les cotisations « au
    titre de l'année civile entière », qui lui font « valider 4 trimestres
    supplémentaires » (réponse à la question écrite n° 10883, JO du 3 février
    2026 ; R. 732-48) et les points de l'année « au titre de laquelle elles
    sont dues » (R. 732-70 ; D. 732-155). Chef de 1990 à 12 000 € par an, qui
    cesse le 1er juillet 2020 (6 000 € pour ses six mois) et part le 1er août
    2024 sans autre activité : 2020 lui vaut quatre trimestres, et non deux,
    124 au régime ; les 30 points du 3° de R. 732-71 (12 000 €, entre
    800 SMIC horaires, 8 120 €, et deux fois le minimum contributif,
    15 430,32 €), et non onze, la moitié des 22 que valent ses 6 000 € (2°) ;
    et les 133 de l'assiette minimale de la RCO (1 820 SMIC, 18 473 €). Dans
    les deux moteurs."""
    naissance = dict(annee_naissance=1962, sexe="H", jour_naissance=15, age_liquidation=62.5)
    lignes = ([dict(annee=annee, revenu=12000.0, affiliation="exploitant_agricole")
               for annee in range(1990, 2020)]
              + [dict(annee=2020, revenu=6000.0, affiliation="exploitant_agricole",
                      fraction_annee=0.5, trimestres_valides=2)])
    carriere = Carriere(**naissance, lignes=[AnneeCarriere(**ligne) for ligne in lignes])
    assert str(carriere.date_liquidation) == "août 2024"
    assert facade.annee_de_cessation_agricole(carriere) is None
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    assert durees.trimestres_par_regime.get("msa_non_salaries") == 124
    assert _annee_agricole_en_deux_moteurs(simulateur, naissance, lignes, 2020) == {
        "parts": [1.0], "trimestres": [4], "qualite": "chef",
        "points": {"msa_non_salaries": 30.0, "msa_rco": 133.0}}


def test_le_conjoint_collaborateur_devenu_chef_garde_son_annee_de_collaborateur(simulateur):
    """La situation que fixent les cotisations de l'année est celle du
    1er janvier (L. 731-10-1 du code rural ; R. 731-57) : le chef qui cesse
    les doit pour l'année entière, celles de son collaborateur comprises, et
    le conjoint collaborateur qui devient chef en cours d'année ne cotise en
    chef qu'à partir de l'année suivante — affilié chef « à effet en juin
    2026 », ses « premières cotisations » sont celles de 2027 (MSA de
    Bourgogne, questions-réponses du webinaire du 23 avril 2026).
    Collaboratrice de 1990 à juin 2015, cheffe de juillet 2015 à son départ
    du 1er août 2024 : 2015 est son année de collaboratrice, entière, ses
    quatre trimestres, 140 au régime, les 16 points de son forfait de
    400 SMIC horaires (R. 732-71, 1° ; R. 732-73) et les 66 de la RCO
    (1 200 SMIC, D. 732-155, II), et non deux trimestres à chaque ligne, que
    le plafond de l'année réduisait à deux en tout (138 au régime),
    19,5 points de retraite proportionnelle, huit et onze et demi, et 133 de
    RCO, 33 et cent ; la ligne de cheffe n'y a rien, et l'année n'est pas de
    cheffe pour les minima (D. 732-110), même quand sa ligne vient en tête.
    Dans les deux moteurs."""
    naissance = dict(annee_naissance=1962, sexe="F", jour_naissance=15, age_liquidation=62.5)
    lignes = ([dict(annee=annee, revenu=4000.0, affiliation="collaborateur_agricole")
               for annee in range(1990, 2015)]
              + [dict(annee=2015, revenu=6000.0, affiliation="exploitant_agricole",
                      fraction_annee=0.5, trimestres_valides=2),
                 dict(annee=2015, revenu=2000.0, affiliation="collaborateur_agricole",
                      fraction_annee=0.5, trimestres_valides=2)]
              + [dict(annee=annee, revenu=12000.0, affiliation="exploitant_agricole")
                 for annee in range(2016, 2025)])
    carriere = Carriere(**naissance, lignes=[AnneeCarriere(**ligne) for ligne in lignes])
    durees = releve.construire(simulateur.scenario_actuel, carriere).durees
    assert durees.trimestres_par_regime.get("msa_non_salaries") == 140
    assert _annee_agricole_en_deux_moteurs(simulateur, naissance, lignes, 2015) == {
        "parts": [0.0, 1.0], "trimestres": [0, 4], "qualite": "collaborateur",
        "points": {"msa_non_salaries": 16.0, "msa_rco": 66.0}}


def _compte_de_l_annee_en_deux_moteurs(simulateur, naissance: dict, lignes: list[dict],
                                       annee: int) -> dict[str, float]:
    """Ce que le compte du droit en vigueur, sans bascule, porte à chaque
    régime l'``annee`` de la carrière de ces ``lignes``, au centime, dans les
    deux moteurs. Le JavaScript rend la même chose, ou le test échoue ; sans
    node, le Python seul."""
    import json
    import shutil
    import subprocess

    carriere = Carriere(**naissance, lignes=[AnneeCarriere(**ligne) for ligne in lignes])
    obtenu = {code: round(montant, 2) for code, montant in
              simulateur.constructeur_employeur.cotisation_annuelle(carriere, annee).par_regime}
    if shutil.which("node") is None:
        return obtenu
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const [naissance, lignes, annee] = JSON.parse(process.argv[1]);
const carriere = new Carriere({
  ...naissance, lignes: lignes.map((ligne) => new AnneeCarriere(ligne)) });
process.stdout.write(JSON.stringify(
  simulateur.constructeurEmployeur.cotisationAnnuelle(carriere, annee).par_regime));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps([naissance, lignes, annee])],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert {code: round(montant, 2) for code, montant in json.loads(execution.stdout)} == obtenu
    return obtenu


def test_le_compte_porte_ce_que_l_exploitant_verse_pour_l_annee(simulateur):
    """Le compte porte ce qui a été versé, et l'exploitant verse pour l'année
    civile entière, dans sa situation du 1er janvier (L. 731-10-1 du code
    rural ; R. 731-57) : qui cesse en cours d'année doit l'année entière, et
    qui s'installe ou prend un autre statut après le 1er janvier ne doit rien
    pour l'année dans ce statut (MSA, « Cotisations sociales des nouveaux
    installés » ; MSA de Bourgogne, webinaire du 23 avril 2026). Le compte du
    droit en vigueur — celui des scénarios 4 et 5, les cotisations des
    indicateurs du cycle de vie — les lisait aux mois de ses lignes. Chef de
    1990 à 12 000 € par an, parti le 1er août 2024 après sept mois à 7 000 € :
    son compte reçoit pour 2024 les 17,37 % de 12 000 € au régime de base,
    2 084,40 €, et les 4 % de l'assiette minimale de la RCO, 1 820 SMIC
    horaires à 11,65 €, 848,12 €, et non leurs sept douzièmes, 1 215,90 € et
    494,74 €. De même, chef de janvier à mars (3 000 €) puis collaborateur
    d'avril à juillet : la ligne du collaborateur ne verse rien. Salarié
    installé le 1er juillet 2010, il ne verse rien au régime agricole pour
    2010, et le régime général garde ce que son semestre de salarié y a
    versé. Dans les deux moteurs."""
    naissance = dict(annee_naissance=1962, sexe="H", jour_naissance=15, age_liquidation=62.5)
    avant = [dict(annee=annee, revenu=12000.0, affiliation="exploitant_agricole")
             for annee in range(1990, 2024)]
    annee_entiere = {"msa_non_salaries": 2084.40, "msa_rco": 848.12}
    cesse = avant + [dict(annee=2024, revenu=7000.0, affiliation="exploitant_agricole",
                          fraction_annee=7 / 12, trimestres_valides=2)]
    assert _compte_de_l_annee_en_deux_moteurs(simulateur, naissance, cesse, 2024) == annee_entiere
    change = avant + [dict(annee=2024, revenu=3000.0, affiliation="exploitant_agricole",
                           fraction_annee=3 / 12, trimestres_valides=1),
                      dict(annee=2024, revenu=4000.0, affiliation="collaborateur_agricole",
                           fraction_annee=4 / 12, trimestres_valides=1)]
    assert _compte_de_l_annee_en_deux_moteurs(simulateur, naissance, change, 2024) == annee_entiere
    installe = _compte_de_l_annee_en_deux_moteurs(
        simulateur, dict(naissance, mois_naissance=1), _installe_en_juillet(2010, 1962, 2024),
        2010)
    assert installe.get("regime_general", 0.0) > 0
    assert not {"msa_non_salaries", "msa_rco"} & set(installe)


def test_le_compte_porte_la_cotisation_du_collaborateur_sur_son_forfait(simulateur):
    """Le collaborateur et l'aide familial ne cotisent pas sur un revenu, mais
    sur un forfait : à la base, depuis 2004, « l'assiette minimale prévue à
    l'article D. 731-120 » (D. 731-123), 400 SMIC horaires (D. 731-120, 3°),
    600 depuis 2026 (D. 731-123 dans sa rédaction de 2026) ; à la RCO, qui
    les affilie depuis 2011, 1 200 SMIC (D. 732-155, II). La MSA l'applique :
    l'AVA « Assise sur 400 SMIC soit 4 228€ pour les collaborateurs et les
    aides familiaux », la RCO sur une « Assiette forfaitaire de 1200 SMIC »
    (barème des non-salariés agricoles de 2022). Les droits lisent ce forfait
    depuis le 16 octobre 2026 ; le compte, qui porte ce que le régime
    prélève, prenait le revenu de la ligne, et le plancher du chef.
    Collaboratrice à 12 000 € par an depuis 1990 : son compte reçoit pour
    2023 les 17,37 % de 400 SMIC horaires à 11,27 €, 783,04 €, et les 4 % de
    1 200 SMIC, 540,96 €, et non 2 084,40 € et les 4 % des 1 820 SMIC du
    chef, 820,46 € ; pour 2026, 600 SMIC à 12,02 €, 1 252,72 € et 576,96 € ;
    pour 2003, avant le forfait, les 17,37 % de son revenu. Dans les deux
    moteurs."""
    naissance = dict(annee_naissance=1964, sexe="F", jour_naissance=15, age_liquidation=64.0)
    lignes = [dict(annee=annee, revenu=12000.0, affiliation="collaborateur_agricole")
              for annee in range(1990, 2027)]
    assert _compte_de_l_annee_en_deux_moteurs(simulateur, naissance, lignes, 2023) == {
        "msa_non_salaries": 783.04, "msa_rco": 540.96}
    assert _compte_de_l_annee_en_deux_moteurs(simulateur, naissance, lignes, 2026) == {
        "msa_non_salaries": 1252.72, "msa_rco": 576.96}
    assert _compte_de_l_annee_en_deux_moteurs(simulateur, naissance, lignes, 2003) == {
        "msa_non_salaries": 2084.40}


def _chef_d_exploitation_jusqu_en_2027(revenu: float, affiliation: str = "exploitant_agricole"):
    """Née en 1964, partie à 64 ans, ``affiliation`` agricole de 1990 à 2027
    au même ``revenu`` : sa naissance et ses lignes."""
    naissance = dict(annee_naissance=1964, sexe="F", jour_naissance=15, age_liquidation=64.0)
    return naissance, [dict(annee=annee, revenu=revenu, affiliation=affiliation)
                       for annee in range(1990, 2028)]


@pytest.mark.parametrize("revenu,cotisation,points", [
    (12000.0, 949.96, 144.385039),
    (25000.0, 1295.07, 196.837839),
    (48060.0, 2787.48, 423.669845),
    (72090.0, 4613.76, 701.246640),
    (120150.0, 8410.50, 1278.314188),
])
def test_la_cotisation_de_rco_du_chef_a_deux_parts_depuis_2026(
        simulateur, revenu, cotisation, points):
    """Pour les périodes courant depuis le 1er janvier 2026, la cotisation de
    retraite complémentaire du chef d'exploitation « est constituée de deux
    parts » (D. 732-165, I, rédaction du décret n° 2024-688,
    LEGIARTI000049904700) : 4 % de l'assiette relevée à 1 820 SMIC, et une
    part sur l'assiette, non relevée, au taux qui croît avec elle — 1 % × A /
    (0,4 plafond) sous 40 % du plafond de la sécurité sociale, de 1 % à 1,3 %
    jusqu'à 60 %, de 1,3 % à 1,8 % jusqu'au plafond, de 1,8 % à 3 % jusqu'à
    deux plafonds, 3 % au-delà. Les points sont ceux de « la cotisation
    acquittée » : P = C / [(1 820 SMIC × T) / N], T valant 4 % et N 133
    (D. 732-155, I, LEGIARTI000049904715). Posé à la main, au SMIC de 12,02 €
    (1 820 SMIC, 21 876,40 € ; 875,056 € à 4 %) et au plafond de 48 060 € de
    2026 :

    - 12 000 € : 875,056 € au minimum, et 0,62422 % (1 % × 12 000 / 19 224)
      de 12 000 €, 74,906 € ; 949,96 € et 133 × 949,962 / 875,056 points ;
    - 25 000 € : 1 000 €, et 1 % + 0,3 % × (25 000 − 19 224) / 9 612, soit
      1,180275 %, 295,07 € ; 1 295,07 € ;
    - un plafond : 1 922,40 € et 1,8 %, 865,08 € ; 2 787,48 €, 423,67 points
      et non les 292 des seuls 4 % ;
    - un plafond et demi : 2 883,60 € et 2,4 %, 1 730,16 € ; 4 613,76 € ;
    - deux plafonds et demi : 4 806 € et 3 %, 3 604,50 € ; 8 410,50 €.

    Le scénario 1 en sert les points et le compte du droit en vigueur en
    reçoit la cotisation ; le modèle gardait 4 % et 133 points par 1 820 SMIC.
    Dans les deux moteurs."""
    naissance, lignes = _chef_d_exploitation_jusqu_en_2027(revenu)
    assert _compte_de_l_annee_en_deux_moteurs(
        simulateur, naissance, lignes, 2026)["msa_rco"] == cotisation
    assert _annee_agricole_en_deux_moteurs(
        simulateur, naissance, lignes, 2026)["points"]["msa_rco"] == pytest.approx(
            points, abs=2e-6)


def test_la_seconde_part_de_rco_ne_touche_ni_les_annees_d_avant_ni_le_collaborateur(simulateur):
    """Le décret n° 2024-688 s'applique « au titre des périodes courant à
    compter du 1er janvier 2026 » (article 6) : l'année 2025 garde la seule
    cotisation de 4 % sur 1 820 SMIC au moins (D. 732-165, LEGIARTI000041404706)
    et P = 133 × RP / 1 820 SMIC (D. 732-155, LEGIARTI000034578860) — à
    48 060 €, au SMIC de 11,88 €, 1 922,40 € et 133 × 48 060 / 21 621,60,
    295,63 points. Le collaborateur garde en 2026 les 4 % de son forfait de
    1 200 SMIC, 576,96 €, et ses 88 points (D. 732-165, IV ; D. 732-155, II).
    Dans les deux moteurs."""
    naissance, lignes = _chef_d_exploitation_jusqu_en_2027(48060.0)
    assert _compte_de_l_annee_en_deux_moteurs(
        simulateur, naissance, lignes, 2025)["msa_rco"] == 1922.40
    assert _annee_agricole_en_deux_moteurs(
        simulateur, naissance, lignes, 2025)["points"]["msa_rco"] == pytest.approx(
            295.629371, abs=2e-6)
    naissance, lignes = _chef_d_exploitation_jusqu_en_2027(12000.0, "collaborateur_agricole")
    assert _compte_de_l_annee_en_deux_moteurs(
        simulateur, naissance, lignes, 2026)["msa_rco"] == 576.96
    assert _annee_agricole_en_deux_moteurs(
        simulateur, naissance, lignes, 2026)["points"]["msa_rco"] == 88.0


def test_l_exercice_1952_ne_preleve_que_la_moitie_de_la_cotisation_annuelle(simulateur):
    """« Pour l'exercice 1952, les cotisations professionnelles visées aux
    articles 20 et 21 de la loi du 10 juillet 1952 sont égales à la moitié des
    cotisations annuelles » (décret n° 52-1166 du 18 octobre 1952, article 45,
    LEGIARTI000019272803, sans distinguer le chef de sa famille). Le modèle
    prélevait en 1952 la cotisation d'une année entière, au compte comme au
    scénario 1. Chef de 1952 à 1972 à 100 € par an, sous le plafond, parti en
    1990 : son compte reçoit pour 1952 la moitié des 8,5 % de 100 €, 4,25 €, et
    pour 1953 les 8,50 € d'une année ; le collaborateur de même. Au scénario 1,
    la cotisation que le rendement change en points, ramenée aux prix de son
    année : 4,25 € pour 1952, 8,50 € pour 1953. Dans les deux moteurs."""
    import json
    import shutil
    import subprocess

    naissance = dict(annee_naissance=1925, mois_naissance=1, jour_naissance=15, sexe="H",
                     age_liquidation=65.0)
    chef = [dict(annee=annee, revenu=100.0, affiliation="exploitant_agricole")
            for annee in range(1952, 1973)]
    collaborateur = [dict(ligne, affiliation="collaborateur_agricole") for ligne in chef]
    for lignes in (chef, collaborateur):
        assert _compte_de_l_annee_en_deux_moteurs(simulateur, naissance, lignes, 1952) == {
            "msa_non_salaries": 4.25}
        assert _compte_de_l_annee_en_deux_moteurs(simulateur, naissance, lignes, 1953) == {
            "msa_non_salaries": 8.50}
    carriere = Carriere(**naissance, lignes=[AnneeCarriere(**ligne) for ligne in chef])
    assert dict(simulateur.constructeur.cotisation_annuelle(carriere, 1952).par_regime) == {
        "msa_non_salaries": pytest.approx(4.25)}
    cotisations = releve.construire(simulateur.scenario_actuel, carriere).droits.cotisations
    attendu = {1952: 4.25, 1953: 8.50}
    assert {annee: round(montant / simulateur.macro.coefficient_prix(annee, 1990), 2)
            for code, annee, montant in cotisations
            if code == "msa_non_salaries" and annee in attendu} == attendu
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    script = """
import { readFileSync } from "node:fs";
import { AnneeCarriere, Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
import { construire } from "./moteur/js/droit/releve.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const [naissance, lignes] = JSON.parse(process.argv[1]);
const carriere = new Carriere({
  ...naissance, lignes: lignes.map((ligne) => new AnneeCarriere(ligne)) });
const obtenus = {};
for (const [code, annee, montant] of
  construire(simulateur.scenarioActuel, carriere).droits.cotisations) {
  if (code === "msa_non_salaries" && (annee === 1952 || annee === 1953)) {
    obtenus[annee] = Math.round(100 * montant / simulateur.macro.coefficientPrix(annee, 1990))
      / 100;
  }
}
process.stdout.write(JSON.stringify(obtenus));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps([naissance, chef])],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert {int(annee): montant for annee, montant in json.loads(execution.stdout).items()} \
        == attendu


def test_la_repartition_des_annees_suit_r_173_3_2():
    """« Arrondis à chaque étape à l'entier non nul le plus proche, la fraction
    d'année égale à 0,5 étant comptée pour une année » ; les années
    surnuméraires retranchées à la durée la plus longue, et, à égalité, aux
    non-salariés agricoles, en leur sein à la période d'avant 2016 ; une
    première répartition jamais inférieure au nombre de sous-périodes que la
    seconde partagera. Un total inférieur au nombre à répartir reste tel."""
    # 12,5 et 12,5 : deux fois treize, une année de trop, retranchée à égalité
    # à la période d'avant 2016.
    assert liquider.repartir_les_annees(
        25, {"avant": 2, "apres": 2}, priorite=("avant", "apres"),
    ) == {"avant": 12, "apres": 13}
    # 0,29 année, portée à l'entier non nul, puis aux deux sous-périodes ;
    # les deux années de trop retranchées à la durée la plus longue.
    assert liquider.repartir_les_annees(
        25, {"alignes": 170, "msa_non_salaries": 2},
        minimums={"msa_non_salaries": 2}, priorite=("msa_non_salaries", "alignes"),
    ) == {"alignes": 23, "msa_non_salaries": 2}
    # Trois tiers de vingt-cinq : huit chacun, vingt-quatre en tout.
    assert liquider.repartir_les_annees(
        25, {"a": 50, "b": 50, "c": 50}) == {"a": 8, "b": 8, "c": 8}
    # Une durée nulle ne reçoit rien.
    assert liquider.repartir_les_annees(
        25, {"alignes": 0, "msa_non_salaries": 100}) == {"msa_non_salaries": 25}


def test_la_pension_agricole_de_2026_prend_le_plus_favorable_des_deux_calculs(simulateur):
    """Les pensions de 2026 et 2027 sont liquidées par l'ancienne section, la
    moyenne des points d'avant 2016 en plus, puis recalculées au plus tard le
    31 mars 2028 : « Si le montant issu de ce nouveau calcul est supérieur
    [...], le niveau de la pension est révisé » (loi n° 2025-199, article 87,
    VIII, B). Un exploitant payé au salaire moyen gagne au recalcul ; au tiers
    du salaire moyen, ses années depuis 2016 valent plus en points qu'en
    revenu, et il garde le calcul provisoire. Depuis 2028, le seul nouveau
    calcul ; avant 2026, l'ancienne formule, intacte.
    """
    scenario = simulateur.scenario_actuel

    def pension(naissance, niveau=1.0, debut=21):
        # Né un 15 janvier : le jour déclaré, puisque le mois du départ, et
        # les points qu'il compte, en dépendent.
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="exploitant_agricole",
            age_debut=debut, age_liquidation=64, niveau_salaire=niveau,
            jour_naissance=15)
        return next(p for p in scenario.calculer(carriere).pensions_par_regime
                    if p.regime == "msa_non_salaries")

    assert "recalcul de 2028, plus fort que le calcul provisoire" in pension(1962).detail
    modeste = pension(1962, niveau=0.3)
    assert "calcul provisoire de 2026 et 2027, que le recalcul de 2028 ne dépasse pas" \
        in modeste.detail
    # 1 290 points jusqu'en 2025, et les trente de 2026, l'année entière où il
    # cesse (L. 731-10-1), au palier de R. 732-71, 3°, comme ses autres années.
    assert modeste.detail.startswith("(1,320.00 points × valeur de service")
    assert "calcul provisoire" not in pension(1975).detail
    assert pension(1975).detail.startswith("revenu annuel moyen")
    assert "revenu annuel moyen" not in pension(1955).detail
    # La moitié du plafond borne le recalcul avant la surcote : une longue
    # carrière au triple du salaire moyen la dépasse, par ses points d'avant
    # 2016, que la proratisation ne borne pas. Installée à dix-sept ans : le
    # maximum de points de R. 732-70, qui lit l'AVTS depuis le 14 octobre 2026,
    # en donne moins qu'avec la retraite forfaitaire, et dix-huit n'y suffisent
    # plus. Le calcul provisoire, à l'ancienne section, n'a pas cette borne :
    # avec le maximum de points de 2026, l'année entière où le chef cesse
    # (L. 731-10-1), et non son seul mois de janvier, il la passe, et il est
    # servi.
    # Sa surcote, cinq trimestres et non quatre : à 62 ans et demi le 15
    # juillet 2024, il compte au titre de cette année « un nombre de
    # trimestres égal au nombre de trimestres civils entiers suivant celui au
    # cours duquel est survenu cet anniversaire » (D. 732-42), le quatrième,
    # puis les quatre de 2025 : 6,25 %, et 25 231,50 € × 1,0625 / 1,05.
    haut = pension(1962, niveau=3.0, debut=17)
    assert "coefficient de majoration 1.0625" in haut.detail
    assert haut.detail.endswith(
        "calcul provisoire de 2026 et 2027, que le recalcul de 2028 ne dépasse pas "
        "(25,531.88 €)")
    assert haut.montant > 24_030.0 * 1.05


def test_le_minimum_garanti_de_la_fonction_publique_est_servi(simulateur):
    """Le plancher de la fonction publique, déclaré mais jamais appliqué.

    Barème de l'article L. 17 : 57,5 % de la référence à quinze ans de
    services, 95 % à trente, la totalité à quarante. La référence est le
    traitement de l'indice majoré 227 au 1er janvier 2004 — 997,96 € par mois,
    soit exactement 227 fois le point d'indice de cette année-là — revalorisé
    comme les pensions depuis.
    """
    minimum = simulateur.scenario_actuel.minimum_garanti

    # 997,96 € est la valeur du traitement à l'indice majoré 227, celle que
    # l'article désigne comme référence. En 2004 le barème n'en était encore
    # qu'à l'indice 217 : la montée en charge court jusqu'en 2013.
    assert minimum.reference(2004)[0] / 12 == pytest.approx(
        997.96 * 217 / 227, rel=0.001)
    assert minimum.reference(2013)[0] / 12 > minimum.reference(2004)[0] / 12
    assert minimum.reference(2024)[0] / 12 == pytest.approx(1325.01, rel=0.001)
    assert minimum.reference(2025)[0] / 12 == pytest.approx(1354.16, rel=0.001)

    plein = minimum.reference(2025)[0]
    assert minimum.montant(2025, 15 * 4)[0] == pytest.approx(plein * 0.575)
    assert minimum.montant(2025, 30 * 4)[0] == pytest.approx(plein * 0.95)
    assert minimum.montant(2025, 40 * 4)[0] == pytest.approx(plein)
    assert minimum.montant(2025, 45 * 4)[0] == pytest.approx(plein)

    # Et il relève réellement une petite pension publique liquidée au taux
    # plein — ici par l'âge, la décote étant nulle à 67 ans.
    carriere = simulateur.carriere_simple(
        annee_naissance=1962, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=40, age_liquidation=67, niveau_salaire=0.5, part_primes=0.15,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    applique = {a.code: a.montant for a in resultat.avantages_appliques}
    assert applique["minimum_garanti"] > 0


def test_le_minimum_garanti_suppose_le_taux_plein_depuis_2011(simulateur):
    """La loi du 9 novembre 2010 l'a conditionné, et le modèle l'ignorait."""
    commun = dict(
        annee_naissance=1962, sexe="F", affiliation="fonctionnaire_etat",
        age_debut=40, niveau_salaire=0.5, part_primes=0.15,
    )
    decotee = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(age_liquidation=64, **commun))
    taux_plein = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(age_liquidation=67, **commun))

    assert all(a.code != "minimum_garanti" for a in decotee.avantages_appliques)
    assert any(a.code == "minimum_garanti" for a in taux_plein.avantages_appliques)


def test_le_droit_dit_si_la_liquidation_est_ouverte(simulateur):
    """Le modèle servait une pension à un âge où la loi n'en sert aucune.

    Un salarié du privé né en 1965 n'a pas le droit de liquider à 58 ans, sauf
    carrière longue — et la carrière longue exige d'avoir commencé tôt ET
    d'avoir la durée cotisée requise. Le montant reste calculé, parce qu'il
    faut comparer les trois scénarios sur la même carrière, mais le résultat
    dit désormais qu'il ne décrit aucune pension servie.
    """
    scenario = simulateur.scenario_actuel

    def ouverture(age_debut, age_liquidation):
        return scenario.calculer(simulateur.carriere_simple(
            annee_naissance=1965, sexe="H",
            affiliation="salarie_prive_non_cadre",
            age_debut=age_debut, age_liquidation=age_liquidation,
        ))

    tardif = ouverture(23, 60)
    assert base_au_depart_declare(tardif) == {"motif_ouverture": "non_ouverte",
                                              "liquidation_ouverte": False}
    # 62 ans et 9 mois depuis la suspension de la réforme (LFSS 2026).
    assert tardif.age_ouverture_opposable == pytest.approx(62.75)

    # À l'âge légal de sa génération, elle l'est.
    legal = ouverture(23, 64)
    assert legal.liquidation_ouverte is True
    assert legal.motif_ouverture == "age_legal"

    # Entré à seize ans et fort de plus de trimestres cotisés que la durée
    # requise, le même assuré part à 60 ans : c'est la carrière longue.
    precoce = ouverture(16, 60)
    assert precoce.liquidation_ouverte is True
    assert precoce.motif_ouverture == "carriere_longue"
    assert precoce.age_ouverture_opposable == pytest.approx(60.0)

    # Mais pas à 58 ans : la durée cotisée n'y est pas encore.
    assert not base_au_depart_declare(ouverture(16, 58))["liquidation_ouverte"]


def test_l_avpf_porte_un_salaire_au_compte(simulateur):
    """Une période assimilée ne porte aucun salaire ; l'AVPF, si.

    C'est toute la différence, et le modèle ne la faisait pas : les années
    d'éducation d'un enfant validaient des trimestres sans jamais ajouter de
    salaire au compte, alors que la CNAF y cotise sur une assiette forfaitaire
    égale au SMIC. Le cas type « carrière interrompue » annonçait cette
    compensation sans que rien ne la calcule.
    """
    from retraite_notionnelle.donnees.chargement import (
        charger_periodes_non_travaillees,
    )

    motifs = charger_periodes_non_travaillees(
        simulateur.parametres.racine_donnees
    )
    assert motifs["education_enfant"].avpf is True
    assert motifs["chomage_indemnise"].avpf is False

    carriere = simulateur.carriere_simple(
        annee_naissance=1970, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=42, age_liquidation=64, niveau_salaire=1.2,
        profil_carriere="plat", nombre_enfants=2,
        interruptions={a: "education_enfant" for a in range(2014, 2019)},
    )
    interrompues = [l for l in carriere.lignes if l.revenu_avpf > 0]
    assert len(interrompues) == 5
    # L'assiette est de 169 heures par mois au SMIC du 1er juillet de l'année
    # précédente (R. 381-3) : 1 593,67 € par mois en 2014, 169 × 9,43 €, que
    # le barème de la Cnav publie. Le modèle portait 1 820 heures au SMIC de
    # janvier de l'année, 9,3 % de moins.
    assert interrompues[0].revenu_avpf == pytest.approx(12 * 169 * 9.43)
    assert interrompues[0].revenu_avpf == pytest.approx(12 * 1_593.67)

    # Sur une carrière de moins de vingt-cinq années portées au compte, ces
    # années au SMIC entrent dans la moyenne au lieu de la remplacer : le
    # salaire annuel moyen BAISSE. C'est la règle, et le modèle la montre.
    resultat = simulateur.scenario_actuel.calculer(carriere)
    applique = {a.code: a.montant for a in resultat.avantages_appliques}
    assert applique["avpf"] < 0


def test_le_minimum_vieillesse_complete_les_toutes_petites_pensions(simulateur):
    """L'ASPA, dernier plancher du système actuel, jamais servie jusqu'ici.

    Allocation différentielle : elle porte les ressources au barème d'une
    personne seule, 1 034,28 € par mois en 2025. Et elle ne s'ouvre qu'à
    65 ans, ce que le modèle respecte — il ne suit pas l'assuré au-delà de sa
    liquidation.
    """
    plafond = simulateur.scenario_actuel.minimum_vieillesse.plafond(2025)
    assert plafond[0] / 12 == pytest.approx(1034.28, rel=0.001)

    commun = dict(
        annee_naissance=1960, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=50, niveau_salaire=0.5,
    )
    avant = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(age_liquidation=64, **commun))
    apres = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(age_liquidation=65, **commun))

    assert all(a.code != "minimum_vieillesse" for a in avant.avantages_appliques)
    applique = {a.code: a.montant for a in apres.avantages_appliques}
    assert applique["minimum_vieillesse"] > 0
    assert apres.pension_annuelle == pytest.approx(
        simulateur.scenario_actuel.minimum_vieillesse.plafond(2025)[0]
    )

    # Et le paramètre la retire d'un seul geste : ce n'est pas une pension.
    from facade import Simulateur

    sans = Simulateur(simulateur.parametres.avec(
        minimum_vieillesse_dans_le_scenario_actuel=False
    ))
    depouillee = sans.scenario_actuel.calculer(
        sans.carriere_simple(age_liquidation=65, **commun))
    assert depouillee.pension_annuelle < apres.pension_annuelle


def test_la_garantie_minimale_de_points_agirc_est_servie(simulateur):
    """Ce que le forfait de l'année achète, même quand la tranche B est nulle.

    Un cadre payé sous le plafond de la Sécurité sociale n'acquérait aucun
    point à l'Agirc, quand l'accord du 8 décembre 1988 lui en garantissait
    144 par an au taux de 16 %, au prorata du taux de son entreprise, puis 120
    en 1997. La fiche du régime le déclarait ; le moteur ne le servait pas. Il
    servit ensuite 120 points dès 1989, puis 144 jusqu'en 1996 quel que fût le
    taux, jusqu'au 2 octobre 2026.
    """
    import re

    commun = dict(
        annee_naissance=1958, sexe="H", affiliation="salarie_prive_cadre",
        age_debut=32, age_liquidation=64, profil_carriere="plat",
    )
    sous_plafond = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(niveau_salaire=0.8, **commun))
    agirc = {p.regime: p for p in sous_plafond.pensions_par_regime}["agirc"]

    # Vingt-neuf années cotisées de 1990 à 2018, toutes garanties : neuf au
    # taux minimal, de 8 % à 15 % — de 72 à 113 points —, vingt à 120.
    assert agirc.montant > 0
    attendus = sum(_points_de_la_garantie(simulateur, annee)
                   for annee in range(1990, 2019))
    assert 20 * 120 + 9 * 72 < attendus < 29 * 120
    # Les points s'affichent au centième depuis que la formule doit se refaire.
    affiches = re.search(r"([\d,]+\.\d+) points", agirc.detail).group(1)
    assert float(affiches.replace(",", "")) == pytest.approx(attendus, abs=0.006)


def _points_de_la_garantie(simulateur, annee, part=1.0, quotite=1.0):
    """Les points qu'achète, l'année dite, le forfait publié de la garantie."""
    valeurs = simulateur.scenario_actuel.valeurs_point
    (tranche_b,) = [p for p in simulateur.catalogue["agirc"].de_l_annee(annee)
                    if p.assiette == "tranche_b"]
    reference, appel, _ = valeurs.achat("agirc", annee)
    cotisation, _ = valeurs.garantie("agirc", tranche_b, annee, part, quotite)
    return cotisation / (appel * reference)


def _tranche_b(simulateur, regime, annee):
    (periode,) = [p for p in simulateur.catalogue[regime].de_l_annee(annee)
                  if p.assiette == "tranche_b"]
    return periode


def _points_du_forfait_publie(simulateur, annee):
    """Les points qu'achète le forfait publié, celui du taux de 16 %."""
    valeurs = simulateur.scenario_actuel.valeurs_point
    reference, appel, _ = valeurs.achat("agirc", annee)
    forfait, _ = valeurs._en_vigueur("agirc", "cotisation_garantie", annee)
    return forfait / (appel * reference)


def test_la_garantie_est_proportionnelle_au_taux_de_l_entreprise(simulateur):
    """« Le participant peut bénéficier chaque année d'un nombre de points
    proportionnel au taux de cotisations de l'entreprise sur tranche B
    calculé sur la base de : 72 points pour un taux contractuel de 8 % […]
    108 points pour un taux contractuel de 12 % […] 144 points pour un taux
    contractuel de 16 % » (G. Briens, L'Entreprise et le droit de la
    protection sociale complémentaire, Litec, 1990, n° 219, lisant l'accord du
    8 décembre 1988). L'accord du 25 avril 1996, article 7, la « ramène, à
    compter du 1er janvier 1997, à 120 points pour un taux de cotisation de
    16 % » ; le taux minimal atteint 16 % en 1999 (article 11).

    Le forfait publié est celui du taux de 16 % : au prix de l'année, il
    achète 144 points en 1989 et en 1990, 120 de 1999 à 2018. Le modèle, qui
    prête à l'entreprise le taux minimal de la tranche B, en sert la part :
    72 points de 1989 à 1993 au régime des entreprises anciennes, 108 à celui
    des entreprises nouvelles, à 12 %. Il servait 144 points quel que fût le
    taux jusqu'au 2 octobre 2026.

    1996 reste à part, et le forfait l'explique : 549,64 €, soit 144 points au
    salaire de référence de 1995, quand le même accord, signé en avril, majora
    de 4 % celui de 1996 (article 1er) — 136,31 points au taux de 16 %. L'Agirc
    l'avait dit le 22 décembre 1995 : « Le salaire de référence définitif pour
    1995 est fixé à 20,03 F. Il permet de calculer la garantie minimale de
    points » (Actualités sociales hebdomadaires, n° 1955).
    """
    valeurs = simulateur.scenario_actuel.valeurs_point
    for annee in (1989, 1990):
        assert _points_du_forfait_publie(simulateur, annee) == pytest.approx(144, abs=0.005)
        assert _points_de_la_garantie(simulateur, annee) == pytest.approx(72, abs=0.005)
        nouvelle = _tranche_b(simulateur, "agirc_entreprises_nouvelles", annee)
        reference, appel, _ = valeurs.achat("agirc", annee)
        cotisation, _ = valeurs.garantie("agirc", nouvelle, annee, 1.0, 1.0)
        assert cotisation / (appel * reference) == pytest.approx(108, abs=0.005)
    # Le taux minimal monte de 10 % en 1994 à 15 % en 1998 (accords du
    # 9 février 1994, art. 10, et du 25 avril 1996, art. 11).
    for annee, taux in ((1994, 0.10), (1995, 0.12), (1996, 0.13), (1997, 0.14),
                        (1998, 0.15)):
        assert _points_de_la_garantie(simulateur, annee) == pytest.approx(
            _points_du_forfait_publie(simulateur, annee) * taux / 0.16, rel=1e-12)
    assert _points_de_la_garantie(simulateur, 1997) == pytest.approx(105, abs=0.3)
    for annee in range(1999, 2019):
        assert _points_de_la_garantie(simulateur, annee) == pytest.approx(
            _points_du_forfait_publie(simulateur, annee), rel=1e-12)
        assert _points_de_la_garantie(simulateur, annee) == pytest.approx(120, abs=0.3)
    reference_1995, appel_1995, _ = valeurs.achat("agirc", 1995)
    assert reference_1995 * 6.55957 == pytest.approx(20.03, abs=0.005)
    forfait_1996, _ = valeurs._en_vigueur("agirc", "cotisation_garantie", 1996)
    assert forfait_1996 == pytest.approx(144 * reference_1995 * appel_1995, abs=0.01)
    assert _points_du_forfait_publie(simulateur, 1996) == pytest.approx(136.31, abs=0.005)
    # L'objectif de la fiche, au taux de 16 %, que le forfait publié remplace.
    assert _tranche_b(simulateur, "agirc", 1996).points_garantis(1.0, 1.0) == 144
    assert _tranche_b(simulateur, "agirc", 1997).points_garantis(1.0, 1.0) == 120


def test_la_garantie_se_fixait_avant_le_salaire_de_reference(simulateur):
    """Le forfait d'une année était fixé avant le salaire de référence qui
    achète ses points : « le montant des points à inscrire sera calculé sur la
    base du salaire de référence de l'exercice 2004 (qui sera connu en avril
    2004) » (circulaire Agirc 2003-9-DRE du 5 décembre 2003, qui fixe 648 €) ;
    le forfait de 2005, 664 €, est décidé le 9 décembre 2004 (circulaire
    2004-7-DRE). Les deux achètent donc un peu plus de 120 points, au salaire
    de référence publié en mars (circulaires 2004-1-DT et 2005-2-DT).

    Ceux de 1991 à 1995 sont, au dixième de franc, 144 fois un salaire de
    référence en francs ronds, au taux d'appel : 18,97, 19,45, 19,63, 19,31 et
    20,07 F, quand le salaire de référence fixé ensuite valut 18,80, 19,23,
    19,28, 19,52 et 20,03 F. D'où les 142,45 à 146,62 points qu'ils achètent
    au taux de 16 %. En 1989 et en 1990, l'acompte calculé « à partir d'un
    salaire de référence provisoire » était régularisé « sur la base du
    salaire de référence définitif » (G. Briens, 1990) : 144 points exacts.
    """
    valeurs = simulateur.scenario_actuel.valeurs_point
    reference_2004, appel_2004, _ = valeurs.achat("agirc", 2004)
    assert reference_2004 == pytest.approx(4.3128, abs=1e-6)
    assert _points_du_forfait_publie(simulateur, 2004) == pytest.approx(
        648 / (4.3128 * 1.25), abs=1e-6)
    assert 120.1 < _points_du_forfait_publie(simulateur, 2005) < 120.3
    prevus = {1991: 18.97, 1992: 19.45, 1993: 19.63, 1994: 19.31, 1995: 20.07}
    for annee, prevu in prevus.items():
        reference, appel, _ = valeurs.achat("agirc", annee)
        forfait, _ = valeurs._en_vigueur("agirc", "cotisation_garantie", annee)
        assert forfait * 6.55957 == pytest.approx(144 * prevu * appel, abs=0.05)
        assert abs(reference * 6.55957 - prevu) > 0.03


def _cotisation_agirc(simulateur, carriere, annee, part):
    """Ce que le compte notionnel reçoit de l'Agirc une année, et la ligne."""
    from facade import ConstructeurCompte

    constructeur = ConstructeurCompte(
        simulateur.macro, simulateur.catalogue, simulateur.affiliations,
        simulateur.indexation, simulateur.parametres.avec(part_cotisation=part))
    ligne = constructeur.cotisation_annuelle(carriere, annee)
    return dict(ligne.par_regime).get("agirc", 0.0), ligne


def test_la_cotisation_de_la_garantie_minimale_va_au_compte(simulateur):
    """Les 120 points de l'Agirc n'étaient pas gratuits : une cotisation
    forfaitaire les achetait, « en contrepartie de cotisations » (convention
    du 14 mars 1947, art. 6, § 2, F) — 872,52 € pour 2018, 72,71 € par mois,
    dont 27,60 € pour le cadre. Le compte notionnel, qui porte ce qui a été
    versé, la reçoit sous le plafond, et entre le plafond et le salaire
    charnière, où elle complète la tranche B. Au-dessus, la tranche B achète
    seule ses points, et rien ne s'y ajoute. Il ne la recevait pas jusqu'au
    2 octobre 2026.
    """
    from retraite_notionnelle.config import PartCotisation

    def carriere(niveau):
        return simulateur.carriere_simple(
            annee_naissance=1975, sexe="F", affiliation="salarie_prive_cadre",
            mois_naissance=1, age_debut=22, age_liquidation=64,
            niveau_salaire=niveau, profil_carriere="plat")

    plafond = simulateur.macro.plafond_securite_sociale(2018)
    (tranche_b,) = [p for p in simulateur.catalogue["agirc"].de_l_annee(2018)
                    if p.assiette == "tranche_b"]
    forfait, _ = simulateur.scenario_actuel.valeurs_point.garantie(
        "agirc", tranche_b, 2018, 1.0, 1.0)
    assert forfait == pytest.approx(872.52, abs=1e-9)

    # Sous le plafond : le forfait entier, partagé comme la tranche B.
    totale, ligne = _cotisation_agirc(simulateur, carriere(0.8), 2018, PartCotisation.TOTALE)
    assert ligne.revenu < plafond
    assert totale == pytest.approx(forfait, abs=1e-6)
    salariale, _ = _cotisation_agirc(simulateur, carriere(0.8), 2018,
                                     PartCotisation.SALARIALE)
    assert salariale == pytest.approx(27.60 * 12, abs=0.05)

    # Entre le plafond et le salaire charnière, puis au-dessus.
    _, un = _cotisation_agirc(simulateur, carriere(1.0), 2018, PartCotisation.TOTALE)
    entre, ligne = _cotisation_agirc(simulateur, carriere(1.05 * plafond / un.revenu),
                                     2018, PartCotisation.TOTALE)
    assert plafond < ligne.revenu < plafond + forfait / tranche_b.taux_cotisation_retraite
    assert entre == pytest.approx(forfait, abs=1e-6)
    dessus, ligne = _cotisation_agirc(simulateur, carriere(1.2 * plafond / un.revenu),
                                      2018, PartCotisation.TOTALE)
    assert dessus == pytest.approx(
        (ligne.revenu - plafond) * tranche_b.taux_cotisation_retraite, abs=1e-6)
    assert dessus > forfait

    # La garantie s'éteint avec l'Agirc : rien en 2019. « Suppression de la GMP
    # (maintien des points inscrits jusqu'au 31 décembre 2018) » (circulaire
    # Agirc-Arrco 2019-1-DRJ du 9 janvier 2019, fiche 4).
    assert _cotisation_agirc(simulateur, carriere(0.8), 2019, PartCotisation.TOTALE)[0] == 0


def test_la_garantie_minimale_se_proratise(simulateur):
    """La garantie est celle d'une année entière à temps plein : « En cas de
    travail à temps partiel, la GMP est proratisée » (Audiens Retraite Agirc,
    2018), et selon la durée de présence en cas d'embauche ou de départ en
    cours d'année. Une cadre entrée en juillet 1997 n'acquiert, cette
    année-là, que la moitié des 105 points que la garantie donne au taux
    minimal de 14 %, et son compte la moitié de la cotisation. Le plancher
    valait 120 points entiers jusqu'au 2 octobre 2026.

    Le prorata du temps partiel est « le rapport entre les rémunérations
    perçues en temps partiel et les rémunérations qui auraient été obtenues
    si le participant avait travaillé à temps plein » (guide réglementaire
    Agirc-Arrco, titre V-2.1.2.2, cité par ses services le 19 avril 2013) :
    LégiSocial en tire 795,12 € × 18 000 / 31 499,48 = 454,36 € pour 2013.
    """
    import re

    from retraite_notionnelle.config import PartCotisation

    # La tranche B porte la garantie, la tranche C non : pas de double compte.
    tranches = {p.assiette: p for p in simulateur.catalogue["agirc"].de_l_annee(2018)}
    assert tranches["tranche_c"].points_garantis(1.0, 1.0) is None
    periode = tranches["tranche_b"]
    assert periode.points_garantis(1.0, 1.0) == 120
    assert periode.points_garantis(0.5, 1.0) == periode.points_garantis(1.0, 0.5) == 60
    assert periode.points_garantis(0.5, 0.5) == 30
    assert next(iter(simulateur.catalogue["agirc_arrco"].de_l_annee(2019))
                ).points_garantis(1.0, 1.0) is None
    partiel, _ = simulateur.scenario_actuel.valeurs_point.garantie(
        "agirc", _tranche_b(simulateur, "agirc", 2013), 2013, 1.0, 18_000 / 31_499.48)
    assert partiel == pytest.approx(454.36, abs=0.005)

    def carriere(age_debut):
        return simulateur.carriere_simple(
            annee_naissance=1975, sexe="F", affiliation="salarie_prive_cadre",
            mois_naissance=1, age_debut=age_debut, age_liquidation=64,
            niveau_salaire=0.8, profil_carriere="plat")

    def points_agirc(carriere):
        resultat = simulateur.scenario_actuel.calculer(carriere)
        detail = {p.regime: p for p in resultat.pensions_par_regime}["agirc"].detail
        return float(re.search(r"([\d,]+\.\d+) points", detail).group(1).replace(",", ""))

    janvier, juillet = carriere(22.0), carriere(22.5)
    (premiere,) = juillet.lignes_de(1997)
    assert premiere.fraction_annee == pytest.approx(0.5)
    # Tout le reste de la carrière est le même : l'écart est la première année.
    assert points_agirc(janvier) - points_agirc(juillet) == pytest.approx(
        _points_de_la_garantie(simulateur, 1997, part=0.5), abs=0.011)
    assert _points_de_la_garantie(simulateur, 1997, part=0.5) == pytest.approx(52.5, abs=0.15)
    entiere = _cotisation_agirc(simulateur, janvier, 1997, PartCotisation.TOTALE)[0]
    moitie = _cotisation_agirc(simulateur, juillet, 1997, PartCotisation.TOTALE)[0]
    assert entiere > 0
    assert moitie == pytest.approx(entiere / 2, rel=1e-9)


def test_la_garantie_minimale_vaut_pour_une_annee_de_chomage(simulateur):
    """L'Agirc valide une période que l'Unédic indemnise « sur la base du taux
    minimum applicable à chaque exercice, assorti de la GMP (garantie minimale
    de points) correspondante » (guide réglementaire Agirc-Arrco, titre
    VII.3.1.6.2, mis à jour le 10 mars 2016), et l'Unédic lui versait des
    « contributions [...] au titre de la garantie minimale de points »
    (protocole du 2 janvier 2004, art. 3) : le scénario 1 sert la garantie à
    l'année de chômage, et le compte notionnel en reçoit la cotisation. Un
    arrêt de travail reprend les points de l'année précédente (art. 8),
    garantie comprise. Le modèle la retirait au chômage le 2 octobre 2026, sur
    une lecture de l'article 8 bis que le guide dément, et la lui rendit le
    même jour.
    """
    import re

    from retraite_notionnelle.config import PartCotisation

    def carriere(interruptions):
        return simulateur.carriere_simple(
            annee_naissance=1975, sexe="F", affiliation="salarie_prive_cadre",
            mois_naissance=1, age_debut=22, age_liquidation=64,
            niveau_salaire=0.8, profil_carriere="plat", interruptions=interruptions)

    def points_agirc(interruptions):
        resultat = simulateur.scenario_actuel.calculer(carriere(interruptions))
        detail = {p.regime: p for p in resultat.pensions_par_regime}["agirc"].detail
        return float(re.search(r"([\d,]+\.\d+) points", detail).group(1).replace(",", ""))

    travaillees = points_agirc({})
    assert travaillees == pytest.approx(
        sum(_points_de_la_garantie(simulateur, annee) for annee in range(1997, 2019)),
        abs=0.006)
    # Un salaire de référence sous le plafond : la tranche B est nulle, et la
    # garantie fait seule les points de l'année, chômée comme travaillée.
    assert points_agirc({2005: "chomage_indemnise"}) == pytest.approx(travaillees)
    assert points_agirc({2005: "maladie"}) == pytest.approx(travaillees)

    # Le compte reçoit pour l'année chômée ce que l'Unédic versait : 60 % du
    # forfait de 2005 que porte l'année travaillée, plus 0,8 % d'une tranche B
    # nulle (action 141, point 2) ; rien pour l'arrêt maladie, dont les points
    # sont donnés sans contrepartie.
    (tranche_b,) = [p for p in simulateur.catalogue["agirc"].de_l_annee(2005)
                    if p.assiette == "tranche_b"]
    forfait, _ = simulateur.scenario_actuel.valeurs_point.garantie(
        "agirc", tranche_b, 2005, 1.0, 1.0)
    chomee, ligne = _cotisation_agirc(
        simulateur, carriere({2005: "chomage_indemnise"}), 2005, PartCotisation.TOTALE)
    assert ligne.revenu < simulateur.macro.plafond_securite_sociale(2005)
    assert chomee == pytest.approx(0.6 * forfait, abs=1e-6)
    assert _cotisation_agirc(simulateur, carriere({}), 2005,
                             PartCotisation.TOTALE)[0] == pytest.approx(forfait, abs=1e-6)
    assert _cotisation_agirc(simulateur, carriere({2005: "maladie"}), 2005,
                             PartCotisation.TOTALE)[0] == 0


@pytest.mark.parametrize("annee, mensuelle, salariale, source", [
    (1999, 308.63 / 6.55957, None,
     "ASH n° 2164 du 28 avril 2000 : le niveau de 1999, gardé au premier trimestre 2000"),
    (2000, 329.88 / 6.55957, 123.70 / 6.55957,
     "UCANSS, lettre du 8 janvier 2001 : le niveau de 2000, en francs"),
    (2001, 334.88 / 6.55957, 125.58 / 6.55957,
     "ASH n° 2208 du 30 mars 2001 : décision de l'Agirc du 20 mars 2001"),
    (2007, 58.92, 22.35, "circulaire Agirc 2007-1-DT du 14 mars 2007"),
    (2008, 60.92, 23.11, "circulaire Agirc 2008-4-DT du 14 mars 2008"),
    (2009, 62.00, 23.52, "UCANSS, lettre circulaire 004-10"),
    (2010, 62.81, 23.82, "UCANSS, lettre circulaire 003-11, niveau 2010 maintenu"),
    (2013, 66.26, 25.13, "circulaire 2013-6-DT, citée par LégiSocial"),
    (2017, 70.38, 26.71, "circulaire Agirc-Arrco 2016-11-DRJ"),
    (2018, 72.71, 27.60, "circulaires Agirc-Arrco 2017-07-DT et 2017-12-DRJ"),
])
def test_le_prix_de_la_garantie_suit_les_montants_publies(simulateur, annee, mensuelle,
                                                          salariale, source):
    """La cotisation de la garantie que le modèle prélève — le forfait annuel
    du barème IPP, transcrit dans `valeurs_point.csv` — doit retomber sur ce
    que d'autres que l'IPP ont publié, au centime de chaque mensualité près,
    part du salarié comprise. Et c'est bien le prix de 120 points : salaire de
    référence de l'année, au taux d'appel, à la mensualité arrondie près. Les
    montants de janvier, fixés « dans l'attente de la fixation du salaire de
    référence », étaient provisoires : ce sont les définitifs qui se comparent.
    Celui de 1999 n'est connu que par sa mensualité, sans la part du salarié.
    """
    reference, appel, _ = simulateur.scenario_actuel.valeurs_point.achat("agirc", annee)
    (tranche_b,) = [p for p in simulateur.catalogue["agirc"].de_l_annee(annee)
                    if p.assiette == "tranche_b"]
    forfait, _ = simulateur.scenario_actuel.valeurs_point.garantie(
        "agirc", tranche_b, annee, 1.0, 1.0)
    prix = forfait / 12
    assert prix == pytest.approx(mensuelle, abs=0.005), source
    if salariale is not None:
        assert prix * tranche_b.part_salariale == pytest.approx(salariale, abs=0.015), source
    assert 120 * reference * appel / 12 == pytest.approx(mensuelle, abs=0.015), source


@pytest.mark.parametrize("annee, mensuelle, salariale, source", [
    (2002, 622.50 / 12, 19.45,
     "ASH n° 2243 du 28 décembre 2001 : 622,50 € par an, 51,88 € par mois ; UCANSS"),
    (2003, 52.75, 19.78, "UCANSS, lettre du 21 janvier 2003, montant « fixé par l'Agirc »"),
    (2004, 54.00, 20.25, "circulaire Agirc 2003-9-DRE du 5 décembre 2003"),
    (2005, 55.33, 20.75, "circulaire Agirc 2004-7-DRE du 15 décembre 2004"),
    (2006, 56.83, 21.56, "circulaire Agirc 2006-2-DRE du 19 mai 2006"),
])
def test_la_garantie_suit_les_circulaires_de_l_agirc(simulateur, annee, mensuelle,
                                                     salariale, source):
    """Les forfaits d'avant 2008, que le barème IPP tient « de barèmes
    communiqués par l'Agirc-Arrco », confrontés à ce que l'Agirc publiait
    elle-même, au centime de la mensualité, part du salarié comprise. Ceux de
    2002 à 2005, fixés en décembre, avant le salaire de référence, achètent
    un peu plus de 120 points ; celui de 2006, arrondi à l'euro (682 €), à
    peine plus : la mensualité ne retombe pas au centime sur le prix de
    120 points, et ne le doit pas.
    """
    tranche_b = _tranche_b(simulateur, "agirc", annee)
    forfait, _ = simulateur.scenario_actuel.valeurs_point.garantie(
        "agirc", tranche_b, annee, 1.0, 1.0)
    prix = forfait / 12
    assert prix == pytest.approx(mensuelle, abs=0.005), source
    assert prix * tranche_b.part_salariale == pytest.approx(salariale, abs=0.015), source
    assert 120 <= _points_du_forfait_publie(simulateur, annee) < 120.3, source


def test_le_regime_de_base_des_avocats_est_forfaitaire(simulateur):
    """La pension de base d'un avocat ne dépend pas de son revenu.

    C'est la particularité du régime, et c'est ce qu'un compte notionnel
    supprime le plus radicalement. La fiche agrégeait pourtant la base et le
    complémentaire en un seul taux calculé au rendement instantané : la pension
    y était intégralement proportionnelle au revenu, exactement l'inverse de la
    règle. Depuis la scission, seul le complémentaire l'est.
    """
    commun = dict(
        annee_naissance=1975, sexe="H", affiliation="avocat",
        age_debut=25, age_liquidation=64, profil_carriere="fortement_ascendant",
    )
    modeste = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(niveau_salaire=0.8, **commun))
    aise = simulateur.scenario_actuel.calculer(
        simulateur.carriere_simple(niveau_salaire=4.0, **commun))

    base = {r.regime: r for r in modeste.pensions_par_regime}
    base_aise = {r.regime: r for r in aise.pensions_par_regime}
    assert base["cnbf"].montant == pytest.approx(base_aise["cnbf"].montant)
    assert "forfait" in base["cnbf"].detail
    # Le complémentaire, lui, suit le revenu.
    assert (base_aise["cnbf_complementaire"].montant
            > 4 * base["cnbf_complementaire"].montant)


def test_les_tranches_des_avocats_sont_en_euros_non_en_plafonds(simulateur):
    """La CNBF fixe ses tranches en euros et ne les indexe pas.

    42 507 € en 2023, en 2025 et en 2026, quand le plafond de la Sécurité
    sociale passait de 43 992 à 48 060 €. Les exprimer en plafonds, comme le
    fait le reste du catalogue, les ferait dériver d'année en année — d'où un
    champ écrit pour ce cas, et utilisable par tout régime qui ferait de même.
    """
    regime = simulateur.catalogue["cnbf_complementaire"]
    tranches = [p for p in regime.de_l_annee(2026)
                if p.borne_haute_euros is not None]
    assert len(tranches) == 5
    assert [p.borne_haute_euros for p in tranches] == [
        42507, 85014, 127521, 170028, 212535]
    assert [p.taux_cotisation_retraite for p in tranches] == [
        pytest.approx(t) for t in (0.07, 0.104, 0.122, 0.14, 0.158)]

    # Et les bornes restent en euros quel que soit le plafond de l'année.
    catalogue = catalogue_du_portage()
    premiere = next(p for p in catalogue.obtenir("cnbf_complementaire").de_l_annee(2026)
                    if p.borne_haute_euros == 42507)
    assert premiere.bornes_assiette_en_euros(48_060) == [0.0, 42507]
    assert premiere.bornes_assiette_en_euros(30_000) == [0.0, 42507]

    # Un régime ordinaire, lui, garde des bornes en plafonds.
    tranche_2 = next(p for p in catalogue.obtenir("agirc_arrco").de_l_annee(2026)
                     if p.assiette == "tranche_2")
    assert tranche_2.bornes_assiette_en_euros(48_060) == [48_060.0, 8 * 48_060.0]


def test_la_pension_ne_fait_plus_de_marche_au_milieu_de_l_annee(simulateur):
    """Deux mois d'écart déplaçaient la pension de six à sept pour cent.

    L'âge de liquidation était arrondi à l'année civile la plus proche : tout
    basculait entre 64 ans et 5 mois et 64 ans et 7 mois — une année entière de
    carrière gagnée ou perdue d'un coup, dans un sens pour le scénario 1, dans
    l'autre pour le scénario 3. La date étant désormais lue au mois, la pension
    progresse mois par mois.
    """

    # Né le 1er janvier 1962 : ses douze départs tombent en 2026. Le compte se
    # revalorise au 1er janvier, et ce pas-là, d'une année à l'autre, n'est
    # pas la marche que le test tient.
    pensions = []
    for mois in range(12):
        carriere = Carriere.depuis_profil(
            1962, "H", "salarie_prive_cadre", 22, 64 + mois / 12,
            simulateur.macro, niveau_salaire=1.5, profil_carriere="plat",
            jour_naissance=1,
        )
        pensions.append(
            simulateur.simuler(carriere).notionnel_retroactif.pension_annuelle
        )

    assert pensions == sorted(pensions)
    ecarts = [apres / avant - 1 for avant, apres in zip(pensions, pensions[1:])]
    # Aucun mois ne pèse plus de 1,5 % : la marche en valait plus de quatre à
    # lui seul, et elle tombait toujours au même endroit de l'année.
    assert max(ecarts) < 0.015
    # Douze mois de plus valent tout de même un gain net : les mois cotisés de
    # l'année du départ vont au compte, et le diviseur baisse.
    assert pensions[-1] / pensions[0] > 1.05


def test_les_generations_coupees_en_cours_d_annee_sont_lues_au_mois(simulateur):
    """La loi vise « les assurés nés à compter du 1er septembre 1961 ».

    Le modèle ne connaissait que l'année de naissance et opposait à toute la
    génération la valeur couvrant le plus de mois. L'approximation valait un
    trimestre d'âge légal et un trimestre de durée requise ; le mois de
    naissance la lève.
    """
    from facade import Carriere

    # Entré à vingt-deux ans, l'assuré n'a aucune porte de carrière longue :
    # entré à vingt ans, en octobre 1981, le né d'octobre 1961 validerait par
    # son salaire les quatre trimestres de 1981 (R. 351-9), qu'il suffit au né
    # du dernier trimestre d'avoir à la fin de l'année de ses vingt ans
    # (D. 351-1-3), et partirait à soixante ans.
    def opposables(naissance, mois):
        carriere = Carriere.depuis_profil(
            naissance, "H", "salarie_prive_non_cadre", 22, 62.0,
            simulateur.macro, mois_naissance=mois,
        )
        resultat = simulateur.scenario_actuel.calculer(carriere)
        return resultat.age_ouverture_opposable, resultat.trimestres_requis

    # Loi du 9 novembre 2010 : 60 ans avant le 1er juillet 1951, 60 ans et
    # quatre mois à compter.
    assert opposables(1951, 6)[0] == pytest.approx(60.0)
    assert opposables(1951, 8)[0] == pytest.approx(60 + 4 / 12, abs=1e-12)
    # Loi du 14 avril 2023 : 62 ans et 168 trimestres avant le 1er septembre
    # 1961, 62 ans et trois mois et 169 trimestres à compter.
    assert opposables(1961, 8) == (pytest.approx(62.0), 168)
    assert opposables(1961, 10) == (pytest.approx(62.25), 169)
    # Une génération que nul texte ne coupe ne bouge pas avec le mois.
    assert opposables(1960, 2) == opposables(1960, 11)


def test_avant_l_asf_de_1983_l_abattement_se_lit_a_l_age_seul(simulateur):
    """Jusqu'au 31 mars 1983, l'Agirc et l'Arrco servaient le taux plein à
    soixante-cinq ans et abattaient toute anticipation, quelle que soit la
    durée. Une période sans durée requise porte ce droit : à soixante-deux
    ans, douze trimestres d'anticipation valent 0,88 même au taux plein du
    régime de base. Depuis le 1er avril 1983, la durée lue à la génération rend
    le taux plein dès soixante ans — à une pension qui prend effet depuis : la
    date d'effet décide, non la période (fiche
    ``coefficients_anticipation_agirc_arrco``, ses versions).
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1920, sexe="H", affiliation="salarie_prive_cadre",
        age_debut=20, age_liquidation=62,
    )
    scenario = simulateur.scenario_actuel
    avant = simulateur.catalogue["agirc"].a_la_date("1980-01-01")
    assert avant.duree_requise_trimestres is None
    assert not avant.duree_requise_par_generation
    assert liquider.abattement_points(scenario,
        avant, carriere, 168, 150, 62.0, 1982) == pytest.approx(0.88)

    apres = simulateur.catalogue["agirc"].a_la_date("1984-01-01")
    assert apres.duree_requise_par_generation
    en_1984 = simulateur.carriere_simple(
        annee_naissance=1922, sexe="H", affiliation="salarie_prive_cadre",
        age_debut=20, age_liquidation=62,
    )
    assert liquider.abattement_points(scenario,
        apres, en_1984, 168, 150, 62.0, 1984) == pytest.approx(1.0)
    assert liquider.abattement_points(scenario,
        apres, carriere, 168, 150, 62.0, 1984) == pytest.approx(0.88)


def test_la_surcote_ircantec_suit_les_deux_taux_de_l_arrete(simulateur):
    """Le IV de l'article 16, taux par taux, sur une carrière écrite à la main.

    Son 1° majore de 0,75 % « par trimestre entier écoulé entre le
    soixante-cinquième anniversaire de l'assuré et la date d'entrée en
    jouissance » : du TEMPS, que rien ne conditionne. Son 2° majore de 0,625 %
    « par trimestre accompli » de durée cotisée au-delà de l'âge légal et de
    la durée requise, en deçà de ce même âge — et « en aucun cas une même
    période ne peut donner lieu à la fois » aux deux.
    """
    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["ircantec"].a_la_date("2012-01-01")
    assert periode.surcote_points == "ircantec"

    # Un agent né en 1945 — âge du taux plein 65 ans — qui liquide à 67 ans :
    # huit trimestres écoulés, et rien d'autre.
    carriere = simulateur.carriere_simple(
        annee_naissance=1945, sexe="H", affiliation="contractuel_public",
        age_debut=26, age_liquidation=67,
    )
    assert ouvrir.age_taux_plein(scenario, periode, carriere) == pytest.approx(65.0)
    assert liquider.abattement_points(scenario,
        periode, carriere, 164, 160, 67.0, 2012) == pytest.approx(1.06)

    # Le même, liquidé À l'âge du taux plein, n'a encore que 156 trimestres : le
    # 1° ne donne rien, et le 2° non plus.
    assert liquider.abattement_points(scenario,
        periode, carriere, 156, 160, 65.0, 2010) == pytest.approx(1.0)


def test_la_surcote_ircantec_ne_paie_pas_deux_fois_la_meme_periode(simulateur):
    """Le 2° ne compte que ce que le 1° ne compte pas.

    Une carrière commencée à vingt ans atteint ses 160 trimestres à soixante,
    et tout ce qu'elle cotise ensuite est « accompli après l'âge et la limite
    prévus à l'article L. 351-1 ». Liquidée à soixante-cinq ans, elle reçoit
    vingt trimestres au 2° et rien au 1° ; liquidée deux ans plus tard, elle
    garde ces vingt trimestres — bornés par l'âge du taux plein — et reçoit
    huit trimestres de plus au 1°, non vingt-huit.
    """
    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["ircantec"].a_la_date("2012-01-01")
    carriere = simulateur.carriere_simple(
        annee_naissance=1945, sexe="H", affiliation="contractuel_public",
        age_debut=20, age_liquidation=67,
    )
    a_l_age_du_taux_plein = liquider.abattement_points(scenario,
        periode, carriere, 180, 160, 65.0, 2010)
    assert a_l_age_du_taux_plein == pytest.approx(1.0 + 0.00625 * 20)
    deux_ans_plus_tard = liquider.abattement_points(scenario,
        periode, carriere, 188, 160, 67.0, 2012)
    assert deux_ans_plus_tard == pytest.approx(1.0 + 0.00625 * 20 + 0.0075 * 8)



def test_la_surcote_ircantec_compte_sa_fenetre_au_mois(simulateur):
    """Le 2° se compte d'anniversaire à anniversaire, comme le 1°, « un
    trimestre équiva[lant] à une période de 90 jours » (article 16, IV,
    rédaction du 14 septembre 2023). Né le 1er juillet 1955 et parti à
    soixante-six ans et demi, en janvier 2022, un agent a cotisé dix-huit
    trimestres depuis ses soixante-deux ans, en juillet 2017 : 11,25 %. Compté
    par année civile, de 2017 à 2021, il en avait vingt.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1955, mois_naissance=7, sexe="H",
        affiliation="contractuel_public", age_debut=20, age_liquidation=66.5,
        jour_naissance=1,
    )
    resultat = scenario.calculer(carriere)
    # Entré en juillet 1975, il en valide les quatre trimestres par son
    # salaire (R. 351-9) : 47 années pleines, de 1975 à 2021, pour 166 requis.
    assert resultat.trimestres_valides - resultat.trimestres_requis == 22
    periode = simulateur.catalogue["ircantec"].a_la_date(date_d_effet(carriere))
    assert liquider.abattement_points(
        scenario, periode, carriere, resultat.trimestres_valides,
        resultat.trimestres_requis, 66.5, carriere.annee_liquidation,
    ) == pytest.approx(1.0 + 0.00625 * 18)


def test_le_racl_minorait_les_generations_d_avant_1955_par_leur_annexe(simulateur):
    """Arrêté du 21 novembre 2013, article 21 du RACL : « pour les adhérents nés
    antérieurement au 1er janvier 1953, le coefficient de minoration est égal à
    6 % par année d'anticipation » avant soixante-cinq ans ; nés en 1953 et
    1954, « Le tableau joint en annexe » — 15 % à trois ans d'anticipation
    avant 65 ans et 8 mois, 13 % avant 66 ans et 4 mois. Le moteur leur
    opposait 5 % par année avant l'âge d'annulation de leur génération. Les
    nés à compter de 1955 gardent 5 % par année manquante.
    """
    scenario = simulateur.scenario_actuel

    def coefficient(annee, age):
        carriere = simulateur.carriere_simple(
            annee_naissance=annee, sexe="H", affiliation="auteur_lyrique",
            age_debut=25, age_liquidation=age,
        )
        periode = simulateur.catalogue["ircec_racl"].a_la_date(date_d_effet(carriere))
        return liquider.abattement_points(
            scenario, periode, carriere, 150, 166, age, carriere.annee_liquidation)

    assert coefficient(1950, 64) == pytest.approx(0.94)
    assert coefficient(1952, 62) == pytest.approx(0.82)
    assert coefficient(1953, 63) == pytest.approx(0.85)
    assert coefficient(1954, 64) == pytest.approx(0.87)
    assert coefficient(1955, 62) == pytest.approx(0.75)

def test_la_surcote_ircantec_n_existe_pas_avant_2010(simulateur):
    """« À compter du 1er janvier 2010 », dit le paragraphe 4, et c'est ce qui
    coupe la fiche en deux au milieu de sa période 2009-2010. Une liquidation
    de 2009 ne reçoit rien ; la même, un an plus tard, reçoit la majoration
    entière. Aucun autre régime en points du catalogue ne porte CE barème-là :
    les neuf autres qui servent une majoration ont le leur, `regime_general`
    ou `par_age_seul`.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1944, sexe="H", affiliation="contractuel_public",
        age_debut=26, age_liquidation=66,
    )
    avant = simulateur.catalogue["ircantec"].a_la_date("2009-01-01")
    assert avant.surcote_points == "aucune"
    assert liquider.abattement_points(scenario,
        avant, carriere, 160, 160, 66.0, 2009) == pytest.approx(1.0)

    apres = simulateur.catalogue["ircantec"].a_la_date("2010-01-01")
    assert apres.surcote_points == "ircantec"
    assert liquider.abattement_points(scenario,
        apres, carriere, 160, 160, 66.0, 2010) == pytest.approx(1.03)

    porteurs = {
        regime.code
        for regime in simulateur.catalogue
        for ligne in regime.liquidation
        if ligne["surcote_points"] == "ircantec"
    }
    assert porteurs == {"ircantec"}, porteurs


def test_un_abattement_ircantec_ne_se_transforme_jamais_en_majoration(simulateur):
    """Abattu et majoré ne se rencontrent pas.

    Les deux majorations supposent l'une l'âge du taux plein dépassé, l'autre
    la durée requise dépassée : dans les deux cas, le coefficient
    d'anticipation est déjà revenu à 1. Une liquidation anticipée et
    incomplète reste donc abattue, et le barème de l'arrêté n'y ajoute rien.
    """
    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["ircantec"].a_la_date("2012-01-01")
    carriere = simulateur.carriere_simple(
        annee_naissance=1950, sexe="H", affiliation="contractuel_public",
        age_debut=30, age_liquidation=62,
    )
    assert liquider.abattement_points(scenario,
        periode, carriere, 128, 162, 62.0, 2012) < 1.0


# -- action 22 : la surcote des régimes en points ----------------------------


def _periode(simulateur, code, annee):
    return simulateur.catalogue[code].a_la_date(f"{annee}-01-01")


def test_la_cnavpl_sert_la_surcote_du_regime_general(simulateur):
    """R. 643-8 : « au titre des périodes d'activité ayant donné lieu à
    cotisations à la charge de l'assuré accomplies à compter du 1er janvier
    2004 après l'âge prévu au premier alinéa de l'article L. 351-1 et au-delà
    de la limite mentionnée au deuxième alinéa du même article », 0,75 % par
    trimestre — et 1,25 % pour les trimestres accomplis à compter du
    1er septembre 2023, que la fiche applique aux liquidations de 2024.
    """
    scenario = simulateur.scenario_actuel
    periode = _periode(simulateur, "cnavpl", 2015)
    assert periode.surcote_points == "regime_general"
    # Né en 1953, entré à vingt-deux ans, parti à soixante-quatre : huit
    # trimestres cotisés au-delà de l'âge légal ET de la durée requise.
    carriere = simulateur.carriere_simple(
        annee_naissance=1953, sexe="H", affiliation="profession_liberale",
        age_debut=22, age_liquidation=64,
    )
    assert liquider.abattement_points(scenario,
        periode, carriere, 173, 165, 64.0, 2017) == pytest.approx(1.0 + 0.0075 * 8)
    # Le même, sans excédent de durée : rien.
    assert liquider.abattement_points(scenario,
        periode, carriere, 165, 165, 64.0, 2017) == pytest.approx(1.0)
    apres = _periode(simulateur, "cnavpl", 2024)
    assert apres.surcote_par_trimestre == pytest.approx(0.0125)


def test_la_msa_des_non_salaries_date_sa_surcote_comme_d_732_42(simulateur):
    """D. 732-42, rédaction du 1er janvier 2009 (LEGIARTI000020090088), pour
    les assurés « dont la pension prend effet postérieurement au 31 décembre
    2008 » : « A. Pour les trimestres accomplis avant le 1er janvier 2009 : a)
    3 % par année pour la première année ou 0,75 % par trimestre » ; « B. Pour
    les trimestres accomplis à compter du 1er janvier 2009, 5 % par année après
    le soixantième anniversaire de l'assuré ou 1, 25 % par trimestre ». Le taux
    plat de 1,25 % de la période comptait au même taux les trimestres de 2008.
    """
    scenario = simulateur.scenario_actuel
    for annee in (2004, 2010, 2020):
        periode = _periode(simulateur, "msa_non_salaries", annee)
        assert periode.surcote_points == "regime_general"
        assert periode.surcote_bareme == "regime_general"
    periode = _periode(simulateur, "msa_non_salaries", 2010)
    # Né en 1948, entré à dix-huit ans, parti à soixante-deux ans, le 1er
    # janvier 2010 : trois trimestres de 2008 après ses soixante ans, la
    # première année, à 0,75 % ; quatre de 2009 à 1,25 %.
    carriere = simulateur.carriere_simple(
        annee_naissance=1948, sexe="H", affiliation="exploitant_agricole",
        age_debut=18, age_liquidation=62,
    )
    assert liquider.abattement_points(scenario,
        periode, carriere, 176, 160, 62.0, 2010) == pytest.approx(1.0 + 0.0075 * 3 + 0.0125 * 4)


def test_la_msa_compte_sa_surcote_de_2007_et_2008_au_dela_de_164_trimestres(simulateur):
    """D. 732-42, rédaction du décret n° 2006-1611 (LEGIARTI000006597433),
    « applicables aux pensions prenant effet à compter du 1er janvier 2007 » :
    « 1° Pour les assurés nés avant 1949 et dont la pension prend effet avant
    le 1er janvier 2009 », « a) 3 % par année jusqu'à ce que l'assuré justifie
    d'une durée d'assurance et de périodes reconnues équivalentes égale à cent
    soixante-quatre trimestres ou 0,75 % par trimestre » ; « b) 4 % par année
    au-delà de cent soixante-quatre trimestres ou 1 % par trimestre » ; « c) 5 %
    par année après le soixante-cinquième anniversaire de l'assuré ou 1,25 % par
    trimestre ». Le seuil est la durée totale, et non le rang du trimestre de
    surcote, que D. 351-1-4 compte au régime général.
    """
    scenario = simulateur.scenario_actuel

    def coefficient(naissance, debut, depart):
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="exploitant_agricole",
            age_debut=debut, age_liquidation=depart, jour_naissance=15,
        )
        pension = next(p for p in scenario.calculer(carriere).pensions_par_regime
                       if p.regime == "msa_non_salaries")
        return float(re.search(r"coefficient de majoration ([0-9.]+)", pension.detail).group(1))

    # Né le 15 janvier 1940, installé en 1958, pension au 1er février 2007 :
    # 184 trimestres dès la fin de 2003. Douze trimestres de surcote, de 2004
    # à 2006 : cinq jusqu'à ses soixante-cinq ans, tous au-delà de 164, à 1 % ;
    # sept après, à 1,25 %. Le rang en donnait quatre à 0,75 % : 12,75 %.
    assert coefficient(1940, 18, 67) == pytest.approx(1.0 + 0.01 * 5 + 0.0125 * 7)
    # Né le 15 janvier 1944, installé en 1965, pension au 1er février 2008 :
    # 156 trimestres à la fin de 2003, la durée minimale de 152 atteinte, la
    # surcote court du deuxième trimestre de 2004 (soixante ans en janvier) à
    # la fin de 2007, quinze trimestres : les sept qui portent la durée de 158
    # à 164, à 0,75 %, les huit suivants à 1 %. Le rang donnait 14 %.
    assert coefficient(1944, 21, 64) == pytest.approx(1.0 + 0.0075 * 7 + 0.01 * 8)


def test_la_carmf_majore_des_62_ans_puis_moins_apres_65_et_plus_rien_a_70(simulateur):
    """Article 15 des statuts depuis le 1er janvier 2017 : « 1,25 % par
    trimestre séparant le premier jour du trimestre civil suivant celui où le
    médecin atteint cet âge de la date d'effet de la retraite », « réduit à
    0,75 % par trimestre » après soixante-cinq ans, « sans pouvoir s'appliquer
    au-delà du premier jour du trimestre civil suivant le soixante-dixième
    anniversaire ». Ni durée ni cotisation : le temps seul.
    """
    scenario = simulateur.scenario_actuel
    periode = _periode(simulateur, "carmf_complementaire", 2020)
    assert periode.surcote_points == "par_age_seul"
    assert periode.decote_par_trimestre is None
    carriere = simulateur.carriere_simple(
        annee_naissance=1954, sexe="H", affiliation="medecin_liberal",
        age_debut=30, age_liquidation=66,
    )
    # Né le 1er janvier 1954, 62 ans le 1er janvier 2016 : douze trimestres à
    # 1,25 % du 1er avril 2016 au 1er avril 2019, premier jour du trimestre
    # civil qui suit ses 65 ans, puis trois à 0,75 % jusqu'au 1er janvier 2020
    # — quatre tant que le modèle comptait le trimestre civil où tombe l'âge
    # (action 130, ligne 18 de la file, corrigée le 14 novembre 2026).
    assert liquider.abattement_points(scenario,
        periode, carriere, 144, 165, 66.0, 2020) == pytest.approx(1.0 + 0.0125 * 12 + 0.0075 * 3)
    # À soixante-douze ans, le compte s'arrête à soixante-dix : 15 % + 15 %.
    assert liquider.abattement_points(scenario,
        periode, carriere, 168, 165, 72.0, 2026) == pytest.approx(1.30)
    # À soixante-deux ans, rien — et pas de décote non plus, quelle que soit
    # la durée : c'est la retraite en temps choisi.
    assert liquider.abattement_points(scenario,
        periode, carriere, 100, 165, 62.0, 2016 + 1) == pytest.approx(1.0)
    # Avant 2017, le taux plein est à soixante-cinq ans, l'anticipation abat
    # 1,25 % par trimestre, et rien ne majore au-delà : « Avant réforme »,
    # 100 % de 65 à 70 ans (CARMF, réunions de formation 2018).
    avant = _periode(simulateur, "carmf_complementaire", 2015)
    assert avant.surcote_points == "aucune"
    assert liquider.abattement_points(scenario,
        avant, carriere, 140, 165, 66.5, 2015) == pytest.approx(1.0)
    assert liquider.abattement_points(scenario,
        avant, carriere, 140, 165, 63.0, 2015) == pytest.approx(0.90)
    # L'ASV suit les mêmes mots.
    asv = _periode(simulateur, "asv_conventionnes", 2020)
    assert liquider.abattement_points(scenario,
        asv, carriere, 144, 165, 66.0, 2020) == pytest.approx(1.0 + 0.0125 * 12 + 0.0075 * 3)


def test_la_cavec_majore_vingt_trimestres_au_plus_apres_65_ans(simulateur):
    """Article 13 des statuts : « une majoration de 0,75 % par trimestre plein
    de prorogation au-delà de cet âge, dans la limite maximale de 15 % » de
    2019 à 2025 ; 1,25 % et 25 % avant 2019 et depuis 2026. Le taux plein est
    « à 65 ans », sans durée.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1953, sexe="H", affiliation="expert_comptable",
        age_debut=25, age_liquidation=67,
    )
    periode = _periode(simulateur, "cavec_complementaire", 2020)
    assert periode.age_taux_plein == 65.0 and periode.duree_requise_trimestres is None
    assert liquider.abattement_points(scenario,
        periode, carriere, 120, 165, 67.0, 2020) == pytest.approx(1.06)
    assert liquider.abattement_points(scenario,
        periode, carriere, 120, 165, 71.0, 2024) == pytest.approx(1.15)
    assert liquider.abattement_points(scenario,
        _periode(simulateur, "cavec_complementaire", 2027), carriere, 120, 165, 67.0, 2027,
    ) == pytest.approx(1.10)
    assert liquider.abattement_points(scenario,
        _periode(simulateur, "cavec_complementaire", 2000), carriere, 120, 165, 67.0, 2000,
    ) == pytest.approx(1.0)


def test_la_carpimko_majore_depuis_l_age_du_taux_plein_lu_a_la_generation(simulateur):
    """Article 12 ter, inséré par l'arrêté du 31 juillet 2015 : « 1,25 % par
    trimestre civil entier d'ajournement postérieur à l'âge du taux plein dans
    la limite de vingt trimestres ». Rien avant l'arrêté.

    L'âge du taux plein est celui que l'article 12 quater écrit pour la
    génération, et non celui du régime général : 65 ans et 4 mois pour les
    nés en 1956 (table `carpimko_2016`, lue le 23 septembre 2026). Née en
    janvier 1956, elle l'atteint en mai 2021 ; de juillet 2021 à son départ,
    dix trimestres civils entiers.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1956, sexe="F", affiliation="auxiliaire_medical",
        age_debut=25, age_liquidation=68,
    )
    periode = _periode(simulateur, "carpimko_complementaire", 2024)
    assert ouvrir.age_taux_plein(scenario, periode, carriere) == pytest.approx(65 + 4 / 12)
    assert liquider.abattement_points(scenario,
        periode, carriere, 172, 169, 68.0, 2024) == pytest.approx(1.125)
    assert liquider.abattement_points(scenario,
        periode, carriere, 172, 169, 73.0, 2029) == pytest.approx(1.25)
    assert liquider.abattement_points(scenario,
        _periode(simulateur, "carpimko_complementaire", 2014), carriere, 172, 169, 68.0, 2014,
    ) == pytest.approx(1.0)


def test_la_cavp_majore_trois_ans_au_plus_a_un_demi_pour_cent(simulateur):
    """Article 12 des statuts (arrêté du 23 juin 2011) : « majorée lorsqu'elle
    est liquidée au-delà de l'âge permettant d'obtenir une retraite à taux
    plein et jusqu'à cet âge augmenté de 3 ans […]. Cette majoration est égale
    à 0,5 % par trimestre. »
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1956, sexe="H", affiliation="pharmacien",
        age_debut=25, age_liquidation=69,
    )
    periode = _periode(simulateur, "cavp_complementaire", 2025)
    assert liquider.abattement_points(scenario,
        periode, carriere, 176, 169, 69.0, 2025) == pytest.approx(1.04)
    assert liquider.abattement_points(scenario,
        periode, carriere, 176, 169, 72.0, 2028) == pytest.approx(1.06)


def test_la_cprn_majore_un_demi_pour_cent_jusqu_a_70_ans_puis_un_pour_cent_sans_borne(simulateur):
    """Arrêté du 16 décembre 2013 : « 0,5 % par trimestre au-delà de l'âge du
    taux plein, jusqu'à l'âge de 70 ans » ; arrêté du 29 novembre 2023, en
    vigueur le 1er janvier 2024 : « 1 % » et « fin d'activité ».
    """
    scenario = simulateur.scenario_actuel
    # Né en 1956 : de 2014 à 2023, l'âge du taux plein est l'âge légal
    # « différé de vingt-quatre mois » et « augmenté de cinq ans », soit 69
    # ans (article 15 des statuts de 2013) ; depuis 2024, 67 ans.
    carriere = simulateur.carriere_simple(
        annee_naissance=1956, sexe="H", affiliation="notaire",
        age_debut=28, age_liquidation=72,
    )
    avant = _periode(simulateur, "cprn_complementaire", 2020)
    assert avant.surcote_age_maximum == 70.0
    # À 68 ans, un an AVANT le taux plein de 2014 : quatre trimestres de
    # décote, que la durée d'assurance n'annule pas.
    assert liquider.abattement_points(scenario,
        avant, carriere, 176, 169, 68.0, 2023) == pytest.approx(0.95)
    # À 72 ans : de 69 à 70 ans seulement, quatre trimestres à 0,5 %.
    assert liquider.abattement_points(scenario,
        avant, carriere, 176, 169, 72.0, 2028) == pytest.approx(1.02)
    apres = _periode(simulateur, "cprn_complementaire", 2025)
    assert apres.surcote_age_maximum is None
    assert liquider.abattement_points(scenario,
        apres, carriere, 176, 169, 72.0, 2028) == pytest.approx(1.20)
    assert liquider.abattement_points(scenario,
        _periode(simulateur, "cprn_complementaire", 2010), carriere, 176, 165, 72.0, 2010,
    ) == pytest.approx(1.0)


def test_la_cipav_majore_par_annees_pleines_a_qui_a_trente_ans_de_caisse(simulateur):
    """Fiche pratique 2022 : « 5 % par année pleine de différé si, à 67 ans,
    vous réunissez 30 années d'affiliation à la Cipav ». Une année et demie
    vaut une année ; vingt-neuf ans de caisse ne valent rien.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1956, sexe="F", affiliation="profession_liberale",
        age_debut=25, age_liquidation=68,
    )
    periode = _periode(simulateur, "cipav_complementaire", 2024)
    assert periode.surcote_affiliation_minimale_trimestres == 120
    assert liquider.abattement_points(scenario,
        periode, carriere, 172, 169, 68.5, 2024, trimestres_regime=160,
    ) == pytest.approx(1.05)
    assert liquider.abattement_points(scenario,
        periode, carriere, 172, 169, 69.0, 2025, trimestres_regime=160,
    ) == pytest.approx(1.10)
    assert liquider.abattement_points(scenario,
        periode, carriere, 172, 169, 69.0, 2025, trimestres_regime=116,
    ) == pytest.approx(1.0)



def test_la_cavp_borne_sa_majoration_par_generation(simulateur):
    """Annexe à l'article 15 des statuts (arrêté du 23 juin 2011), reprise par
    l'article 12 du règlement de 2026 : nés jusqu'au 30 juin 1951, « Pas de
    majoration de pension pour un départ après 65 ans » ; du 1er juillet 1951
    à 1952, rien « après 66 ans » ; de 1953 à 1955, rien « après 68 ans », le
    taux plein étant à 66 ans. Le moteur leur servait douze trimestres.
    """
    scenario = simulateur.scenario_actuel

    def coefficient(annee, mois, age):
        carriere = simulateur.carriere_simple(
            annee_naissance=annee, mois_naissance=mois, sexe="H",
            affiliation="pharmacien", age_debut=25, age_liquidation=age,
        )
        return liquider.abattement_points(
            scenario, _periode(simulateur, "cavp_complementaire", carriere.annee_liquidation),
            carriere, 176, 166, age, carriere.annee_liquidation)

    assert coefficient(1951, 6, 67.0) == pytest.approx(1.0)
    assert coefficient(1951, 7, 67.0) == pytest.approx(1.02)
    assert coefficient(1952, 1, 68.0) == pytest.approx(1.02)
    assert coefficient(1954, 1, 69.0) == pytest.approx(1.04)
    assert coefficient(1957, 1, 71.0) == pytest.approx(1.06)


def test_la_cipav_borne_le_report_a_cinq_ans_et_le_comptait_de_65_ans(simulateur):
    """« peut différer la date d'entrée en jouissance de la pension de retraite
    complémentaire de 1 à 5 ans » (statuts, article 3.15, et décret
    n° 79-262, article 5-2, depuis le 1er juillet 2026) ; jusqu'au 31 décembre
    2021, l'article visait l'adhérent « âgé de 65 ans », que l'arrêté du 16
    décembre 2021 remplace par l'âge du taux plein.
    """
    scenario = simulateur.scenario_actuel

    def coefficient(annee, age):
        carriere = simulateur.carriere_simple(
            annee_naissance=annee, sexe="F", affiliation="profession_liberale",
            age_debut=25, age_liquidation=age,
        )
        return liquider.abattement_points(
            scenario, _periode(simulateur, "cipav_complementaire", carriere.annee_liquidation),
            carriere, 176, 166, age, carriere.annee_liquidation, trimestres_regime=160)

    # 2019 : deux années pleines depuis 65 ans, non depuis l'âge de la génération.
    assert coefficient(1952, 67.0) == pytest.approx(1.10)
    # 2021 : six ans depuis 65 ans, cinq retenus.
    assert coefficient(1950, 71.0) == pytest.approx(1.25)
    # 2032 : sept ans depuis 67 ans, cinq retenus.
    assert coefficient(1958, 74.0) == pytest.approx(1.25)


def test_la_cprn_ne_majore_que_les_trimestres_d_exercice(simulateur):
    """« un coefficient de majoration est appliqué à la pension des notaires
    ayant continué à exercer et à cotiser » (statuts de 2013, article 16 ;
    règlement de 2026, article 9) : la caisse écrit « une surcote de 1 % par
    trimestre d'exercice supplémentaire ». Le notaire qui cesse d'exercer à
    l'âge du taux plein et liquide trois ans plus tard n'a rien ; celui qui
    exerce jusqu'au bout a ses douze trimestres.
    """
    scenario = simulateur.scenario_actuel

    def coefficient(interruptions):
        carriere = simulateur.carriere_simple(
            annee_naissance=1956, sexe="H", affiliation="notaire", age_debut=27,
            age_liquidation=70, interruptions=interruptions,
        )
        return liquider.abattement_points(
            scenario, _periode(simulateur, "cprn_complementaire", 2026),
            carriere, 172, 169, 70.0, 2026)

    assert coefficient(None) == pytest.approx(1.12)
    assert coefficient({annee: "sans_activite" for annee in range(2023, 2027)}) == (
        pytest.approx(1.0))


def test_la_carpimko_majore_des_que_la_duree_du_regime_de_base_est_atteinte(simulateur):
    """Article 12 ter des statuts, puis article 5 du règlement de 2026 : la
    majoration court « au-delà de l'âge auquel elle aurait pu être liquidée
    sans abattement », et la retraite est à taux plein « à partir de l'âge
    prévu à l'article L. 161-17-2 […] au profit des assurés remplissant les
    conditions leur permettant de liquider leur pension du régime de base sans
    abattement » (article 3). Né en 1961 et assuré dès vingt ans, un
    masseur-kinésithérapeute a sa durée avant 62 ans : parti à 64 ans, il a
    huit trimestres de majoration, et non rien, faute des 67 ans de la table.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1961, sexe="H", affiliation="auxiliaire_medical",
        age_debut=20, age_liquidation=64,
    )
    periode = _periode(simulateur, "carpimko_complementaire", 2025)
    assert liquider.age_de_la_duree_atteinte(scenario, periode, carriere, 176, 168, 64.0) == (
        pytest.approx(62.0))
    assert liquider.abattement_points(
        scenario, periode, carriere, 176, 168, 64.0, 2025) == pytest.approx(1.10)
    # Sans la durée, l'âge du taux plein de la table, 67 ans : l'abattement.
    assert liquider.age_de_la_duree_atteinte(scenario, periode, carriere, 150, 168, 64.0) is None

def test_les_exploitants_agricoles_ont_la_surcote_du_regime_general(simulateur):
    """D. 732-42 : la durée « accomplie à compter du 1er janvier 2004, au-delà
    de l'âge fixé à l'article L. 732-18 et au-delà de la durée minimale prévue
    à l'article L. 732-25 », 1,25 % par trimestre depuis 2009 — servie, enfin,
    par la branche en points qui liquide ce régime mixte.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1953, sexe="H", affiliation="exploitant_agricole",
        age_debut=22, age_liquidation=64, jour_naissance=15,
    )
    periode = _periode(simulateur, "msa_non_salaries", 2017)
    assert periode.type_calcul == "mixte" and periode.surcote_points == "regime_general"
    # Entré en 1975, il atteint les 165 trimestres requis au premier trimestre
    # de 2016 : seuls les trois suivants sont « au-delà de la durée minimale ».
    # Le taux plat de la période en comptait huit, les huit trimestres cotisés
    # depuis l'âge légal, sans dater la durée.
    assert liquider.abattement_points(scenario,
        periode, carriere, 172, 165, 64.0, 2017) == pytest.approx(1.0 + 0.0125 * 3)


def test_toute_surcote_ecrite_par_une_fiche_en_points_est_servie(simulateur):
    """Le garde-fou qui manquait : une période en points qui porte un taux de
    surcote porte aussi le barème qui le lit, et réciproquement. C'est ce
    test qui aurait signalé, sans qu'on le cherche, les neuf fiches dont la
    surcote n'était jamais servie.
    """
    orphelines = [
        (regime.code, ligne["du"])
        for regime in simulateur.catalogue
        for ligne in regime.liquidation
        if (en_vigueur_au_jour(regime.structure, ligne["du"]) or {}).get("type_calcul")
        in ("points", "mixte")
        and bool(ligne["surcote_par_trimestre"]) != (
            ligne["surcote_points"] not in ("aucune", "ircantec", "rafp"))
        and not (ligne["surcote_points"] == "ircantec" and not ligne["surcote_par_trimestre"])
    ]
    assert not orphelines, orphelines
    servies = {
        regime.code
        for regime in simulateur.catalogue
        for ligne in regime.liquidation
        if ligne["surcote_points"] in ("regime_general", "par_age_seul")
    }
    # La CARCDSF majore depuis ses statuts de 2011 (article 19, I, c), lus
    # le 23 septembre 2026 : 1 % par trimestre, 1,25 % depuis 2024. La CAVAMAC
    # aussi, depuis les siens (article 16) : 5 % par année pleine différée
    # au-delà du taux plein, par année pleine COTISÉE depuis 2024. L'Agirc,
    # de 1947 à 1954 : 5 % par année révolue au-delà de soixante-cinq ans,
    # jusqu'à 1,25 à soixante-dix (convention du 14 mars 1947, annexe I,
    # article 6, lue le 13 octobre 2026).
    assert servies == {
        "cnavpl", "msa_non_salaries", "carmf_complementaire", "asv_conventionnes",
        "cavec_complementaire", "cipav_complementaire", "carpimko_complementaire",
        "cavp_complementaire", "cprn_complementaire", "cprn_section_b", "cprn_colmar_metz",
        "carcdsf_complementaire",
        "cavamac_complementaire", "agirc",
    }, servies



# -- catégorie active et pension militaire -----------------------------------


def _pension_actuelle(simulateur, statut, generation, age, age_debut=22, jour=None):
    carriere = simulateur.carriere_simple(
        annee_naissance=generation, sexe="H", affiliation=statut,
        age_debut=age_debut, age_liquidation=age, niveau_salaire=1.1,
        part_primes=0.22, jour_naissance=jour,
    )
    return simulateur.scenario_actuel.calculer(carriere)


def test_la_categorie_active_oppose_l_age_anticipe_et_non_l_age_legal(simulateur):
    """« Cinquante-sept ans s'il a accompli dix-sept ans de services dans des
    emplois classés dans la catégorie active » (L. 24, I, 1°), et cinquante-deux
    pour la super-active. Le drapeau existait dans `config.py` sans qu'aucun
    statut le porte : l'aide-soignant et le policier étaient calculés comme des
    sédentaires, et le modèle déclarait leur départ NON OUVERT.
    """
    sedentaire = _pension_actuelle(
        simulateur, "fonctionnaire_territorial_hospitalier", 1965, 57)
    assert sedentaire.motif_ouverture == "non_ouverte"

    actif = _pension_actuelle(
        simulateur, "fonctionnaire_territorial_hospitalier_actif", 1965, 57)
    assert actif.motif_ouverture == "age_legal"
    assert actif.age_ouverture_opposable == pytest.approx(57.0)

    super_actif = _pension_actuelle(
        simulateur, "fonctionnaire_etat_super_actif", 1965, 52)
    assert super_actif.motif_ouverture == "age_legal"
    assert super_actif.age_ouverture_opposable == pytest.approx(52.0)


def test_les_ages_classes_suivent_les_deux_montees_en_charge(simulateur):
    """Loi du 9 novembre 2010 : 55 -> 57 ans à compter du 1er juillet 1956,
    quatre mois puis cinq par génération (décret n° 2011-2103, article 2). Loi
    du 14 avril 2023 : 57 -> 59 ans à compter du 1er septembre 1966, trois mois
    par génération (article 10, XXIV, F).
    """
    def age(generation, mois=1):
        carriere = simulateur.carriere_simple(
            annee_naissance=generation, mois_naissance=mois, sexe="H",
            affiliation="fonctionnaire_etat_actif",
            age_debut=22, age_liquidation=62,
        )
        periode = simulateur.catalogue["fonction_publique_etat"].a_la_date("2023-01-01")
        return ouvrir.age_ouverture(simulateur.scenario_actuel, periode, carriere)

    assert age(1950) == pytest.approx(55.0)
    assert age(1956, 3) == pytest.approx(55.0)
    assert age(1956, 9) == pytest.approx(55 + 4 / 12, abs=1e-12)
    assert age(1957) == pytest.approx(55.75)
    assert age(1960) == pytest.approx(57.0)
    assert age(1966, 3) == pytest.approx(57.0)
    assert age(1966, 10) == pytest.approx(57.25)
    # Suspension de 2026 (décret n° 2026-344, art. 3 D) : un trimestre de
    # moins des nés de septembre 1968 au 31 mars 1970, 59 ans à compter de 1974.
    assert age(1969) == pytest.approx(57.75)
    assert age(1970, 2) == pytest.approx(57.75)
    assert age(1970, 6) == pytest.approx(58.0)
    assert age(1973) == pytest.approx(58.75)
    assert age(1974) == pytest.approx(59.0)
    assert age(1980) == pytest.approx(59.0)


def test_sans_la_duree_de_services_classes_le_droit_commun_reprend(simulateur):
    """« Cette faculté est ouverte à la condition que le fonctionnaire puisse se
    prévaloir, au total, d'au moins dix-sept ans de services accomplis […] dits
    services actifs. » Dix ans d'emploi classé en fin de carrière ne l'ouvrent
    donc pas, et le statut déclaré n'y change rien.
    """
    def ouverture(age_bascule):
        carriere = simulateur.carriere_parcours(
            annee_naissance=1965, sexe="H", age_liquidation=57,
            metiers=[
                Metier("salarie_prive_non_cadre", 22, 1.1),
                Metier("fonctionnaire_territorial_hospitalier_actif",
                       age_bascule, 1.1),
            ],
        )
        return base_au_depart_declare(
            simulateur.scenario_actuel.calculer(carriere))["motif_ouverture"]

    assert ouverture(47) == "non_ouverte"   # dix ans de services actifs
    assert ouverture(37) == "age_legal"     # vingt ans


def test_l_age_d_annulation_de_la_decote_d_un_actif_est_sa_limite_d_age(simulateur):
    """L'article L. 14 retranche ses trimestres de la LIMITE D'ÂGE du grade :
    soixante-deux ans en catégorie active, non soixante-sept. Un agent classé
    parti à soixante ans subit huit trimestres de décote quand un sédentaire du
    même âge en subit vingt — vingt pour cent de pension d'écart, et un peu plus
    par les dénominateurs, là où le plafond de vingt trimestres éteint l'écart
    de TAUX à cinquante-sept ans.

    Le départ tombe en janvier 2025 : la durée requise du sédentaire est celle
    de la loi de 2023, 172 trimestres. Le test la prenait à 170 — la table de
    la suspension, que la loi réserve aux pensions de septembre 2026 et après —
    et comptait dix-huit trimestres de décote.
    """
    periode = simulateur.catalogue["cnracl"].a_la_date("2023-01-01")
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H",
        affiliation="fonctionnaire_territorial_hospitalier_actif",
        age_debut=22, age_liquidation=60,
    )
    assert ouvrir.age_taux_plein(simulateur.scenario_actuel, periode, carriere) == (
        pytest.approx(62.0))

    sedentaire = _pension_actuelle(
        simulateur, "fonctionnaire_territorial_hospitalier", 1965, 60)
    actif = _pension_actuelle(
        simulateur, "fonctionnaire_territorial_hospitalier_actif", 1965, 60)
    assert actif.pension_annuelle / sedentaire.pension_annuelle == (
        pytest.approx(0.9 / 0.75 * 172 / 168, abs=0.01))
    # À cinquante-sept ans, les deux décotes butent sur le plafond de vingt
    # trimestres : l'écart de TAUX disparaît, et il ne reste que celui des
    # durées requises — 168 trimestres pour l'actif, la durée de la génération
    # qui a soixante ans en 2022, l'année où son droit s'ouvre (L. 13, III ;
    # le tableau n° 20 de la Cour des comptes donne la même), 169 pour le
    # sédentaire parti en 2022 : celle de sa génération dans la version de
    # 2014 de L. 161-17-3, la loi de 2023 ne valant qu'à compter de septembre
    # 2023. Le test en attendait 172, la table de 2023. Un trimestre de
    # dénominateur.
    classe = _pension_actuelle(
        simulateur, "fonctionnaire_territorial_hospitalier_actif", 1965, 57)
    non_classe = _pension_actuelle(
        simulateur, "fonctionnaire_territorial_hospitalier", 1965, 57)
    assert classe.trimestres_requis == 168
    assert non_classe.trimestres_requis == 169
    assert classe.pension_annuelle / non_classe.pension_annuelle == (
        pytest.approx(169 / 168, abs=1e-4))


def test_le_classement_oppose_sa_propre_duree_requise(simulateur):
    """L'accélération de 2023 ne s'applique pas aux emplois classés à la date où
    elle s'applique aux autres : c'est la contrepartie du recul de leur âge.

    Le B du XXIV de l'article 10 de la loi n° 2023-270, pour les fonctionnaires
    de l'État, et le II, B de l'article 13 du décret n° 2023-435 dans sa
    rédaction issue du décret n° 2026-344 du 7 mai 2026, pour la CNRACL et le
    fonds des ouvriers, portent le même escalier : la durée d'avant la réforme
    jusqu'aux nés du 31 août 1966, puis 169 trimestres jusqu'à la fin de 1967,
    170 jusqu'au 31 mars 1970, 171 jusqu'à la fin de 1970, 172 à compter de
    1971 — cinq ans plus tard pour la super-active.

    Deux choses s'y vérifient. La première : un actif né en 1967 doit 169
    trimestres quand le droit commun en oppose 172. La seconde : avant ces
    marches, la durée « applicable avant l'entrée en vigueur » n'est pas celle
    de la génération de l'agent mais celle de la génération qui a soixante ans
    l'année où son droit s'ouvre (L. 13, III, version de 2014) — 167 pour un
    actif né en 1963, parti à cinquante-sept ans en 2020. Ce test croyait voir
    l'escalier redescendre pour la super-active, 171 trimestres en août 1971
    puis 169 en septembre ; le tableau n° 20 de la Cour des comptes (septembre
    2026) donne 168 puis 169, et c'est ce que le texte dit.

    La dérogation ne vaut que pour qui EXERCE le droit au départ anticipé : le
    sédentaire du même régime et de la même génération reste au droit commun.
    """
    def requis(affiliation, generation, mois=1):
        carriere = simulateur.carriere_simple(
            annee_naissance=generation, sexe="H", affiliation=affiliation,
            age_debut=22, age_liquidation=60, mois_naissance=mois,
        )
        return simulateur.scenario_actuel.calculer(carriere).trimestres_requis

    actif = "fonctionnaire_territorial_hospitalier_actif"
    super_actif = "fonctionnaire_etat_super_actif"
    sedentaire = "fonctionnaire_territorial_hospitalier"

    # L'escalier de la catégorie active, marche par marche.
    assert requis(actif, 1963) == 167
    assert requis(actif, 1967) == 169
    assert requis(actif, 1969) == 170
    assert requis(actif, 1971) == 172
    # Et le droit commun, qui ne le suit pas : c'est là qu'est la dérogation.
    assert requis(sedentaire, 1967) == 172
    assert requis(sedentaire, 1969) == 172

    # La super-active, et la marche du 1er septembre 1971, qui monte.
    assert requis(super_actif, 1971, mois=8) == 168
    assert requis(super_actif, 1971, mois=9) == 169
    assert requis(super_actif, 1974) == 170
    assert requis(super_actif, 1976) == 172


def test_la_surcote_d_un_actif_se_compte_depuis_l_age_legal_de_droit_commun(simulateur):
    """Le III de l'article L. 14 ne donne la majoration qu'« au-delà de l'âge
    mentionné à l'article L. 161-17-2 », et le D du XXIV de l'article 10 de la
    loi de 2023 le confirme pour les emplois classés : l'âge anticipé majoré de
    cinq années, c'est-à-dire l'âge légal. La compter depuis cinquante-sept ans
    paierait deux fois l'avantage du classement.
    """
    periode = simulateur.catalogue["cnracl"].a_la_date("2023-01-01")
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H",
        affiliation="fonctionnaire_territorial_hospitalier_actif",
        age_debut=22, age_liquidation=60,
    )
    scenario = simulateur.scenario_actuel
    assert ouvrir.age_ouverture(scenario, periode, carriere) == pytest.approx(57.0)
    assert ouvrir.age_ouverture_commun(scenario, periode, carriere) == pytest.approx(62.75)


def test_la_pension_militaire_s_ouvre_a_une_duree_et_non_a_un_age(simulateur):
    """« Lorsqu'un militaire non officier […] réunit, à la date de son admission
    à la retraite, dix-sept ans de services effectifs » (L. 24, II, 2°), et
    vingt-sept ans pour un officier. C'est le départ le plus précoce du
    système : un engagé à dix-huit ans liquide à trente-cinq.
    """
    non_officier = _pension_actuelle(simulateur, "militaire", 1990, 40,
                                     age_debut=18)
    assert non_officier.motif_ouverture == "age_legal"
    assert non_officier.age_ouverture_opposable == pytest.approx(34.92, abs=0.1)

    officier = _pension_actuelle(simulateur, "militaire_officier", 1990, 50,
                                 age_debut=22)
    assert officier.age_ouverture_opposable == pytest.approx(48.92, abs=0.1)
    # Le même officier parti avant ses vingt-sept ans de services n'a pas la
    # jouissance immédiate : l'article L. 25 la lui diffère.
    tot = _pension_actuelle(simulateur, "militaire_officier", 1990, 45,
                            age_debut=22)
    assert tot.age_ouverture_opposable == pytest.approx(54.0)
    assert tot.motif_ouverture == "non_ouverte"


def test_la_duree_militaire_se_lit_a_l_annee_ou_l_ancienne_est_atteinte(simulateur):
    """Le relèvement de quinze à dix-sept ans est indexé sur « l'année au cours
    de laquelle sont atteintes les limites de durée de services […]
    antérieurement applicables » (décret n° 2011-2103, article 4), non sur la
    génération. Un engagé à dix-huit ans en 1990 réunit ses quinze ans en 2004
    et les garde ; engagé en 2000, il les réunit fin 2014 et en doit seize ans
    et sept mois ; engagé en 2003, fin 2017, et il en doit dix-sept. Né un
    1er janvier, ses âges se comptent de son mois de naissance, et sa pension
    s'ouvre le mois qui suit ses services (le test suivant) : à 33 ans, à
    34 ans et 7 mois, à 35 ans.
    """
    def ouverture(generation):
        return _pension_actuelle(
            simulateur, "militaire", generation, 45, age_debut=18, jour=1,
        ).age_ouverture_opposable

    assert ouverture(1972) == pytest.approx(33.0, abs=0.02)         # quinze ans
    assert ouverture(1982) == pytest.approx(34 + 7 / 12, abs=0.02)  # seize ans sept
    assert ouverture(1985) == pytest.approx(35.0, abs=0.02)         # dix-sept ans


def test_la_pension_militaire_s_ouvre_le_mois_qui_suit_ses_services(simulateur):
    """Elle s'ouvre à qui « réunit, à la date de son admission à la retraite »,
    ses années de services (L. 24, II, 2°), et sa jouissance « ne peut être
    antérieure à la date de la décision de radiation des cadres » (L. 26) :
    depuis le 1er juillet 2011, elle « est due à compter du premier jour du
    mois suivant la cessation de l'activité » (L. 90, I). Né le 1er janvier
    1972 et engagé à dix-huit ans, en janvier 1990, un sous-officier réunit
    ses quinze ans à la fin de décembre 2004, avant le 1er juillet 2011 : sa
    pension s'ouvre au 1er janvier 2005, à 33 ans, à quelque âge qu'il parte
    ensuite. Liquidée au 1er décembre 2004, sa carrière n'a que quatorze ans
    et onze mois de services, et le droit ne l'ouvre pas. Le droit la datait
    du mois même où les services s'achèvent, un mois avant le premier départ
    qui les a : aucun âge ne se confirmait, et la recherche du départ le plus
    précoce (``agesDeLEstimation``, ``moteur/js/pilote.js``) ne l'atteignait
    pas."""
    actuel = simulateur.scenario_actuel

    def ouverture(age):
        carriere = simulateur.carriere_simple(
            annee_naissance=1972, sexe="H", affiliation="militaire", age_debut=18,
            age_liquidation=age, niveau_salaire=1.1, part_primes=0.22, jour_naissance=1)
        return ouvrir.age_ouverture_droit(actuel, carriere)

    assert ouverture(33.0) == pytest.approx(33.0)
    assert ouverture(45.0) == pytest.approx(33.0)
    assert ouverture(33.0 - 1 / 12) > 33.0


def test_la_duree_du_militaire_se_lit_a_l_annee_ou_ses_services_s_achevent(simulateur):
    """Jusqu'en 2008, le nombre de trimestres qui donne le pourcentage maximum
    se lit à l'« Année au cours de laquelle sont réunies les conditions
    mentionnées au I et au II de l'article L. 24 » (loi n° 2003-775, article
    66, II) : 2004 pour le sous-officier né le 1er janvier 1972, engagé en
    janvier 1990, dont les quinze ans s'achèvent fin décembre 2004, et 152
    trimestres, quand sa pension ne s'ouvre qu'au 1er janvier 2005 (le test
    précédent). L'année se lisait au mois de l'anniversaire de son âge
    d'ouverture, que le jour de naissance déplace d'un mois."""
    for jour in (1, 15):
        carriere = simulateur.carriere_simple(
            annee_naissance=1972, sexe="H", affiliation="militaire", age_debut=18,
            age_liquidation=45, niveau_salaire=1.1, part_primes=0.22, jour_naissance=jour)
        assert simulateur.scenario_actuel.calculer(carriere).trimestres_requis == 152, jour


def test_le_militaire_de_moins_de_quinze_ans_reste_au_droit_commun(simulateur):
    """Le 5° de l'article L. 25 : « lorsqu'ils ont accompli […] moins de quinze
    ans de services effectifs », la pension n'est due qu'à l'âge légal. Le
    militaire qui repart dans le privé après dix ans est alors un assuré comme
    un autre.
    """
    carriere = simulateur.carriere_parcours(
        annee_naissance=1975, sexe="H", age_liquidation=64,
        metiers=[Metier("militaire", 19, 1.0),
                 Metier("salarie_prive_non_cadre", 29, 1.0)],
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.age_ouverture_opposable == pytest.approx(64.0)


def test_la_decote_du_militaire_est_celle_du_II_de_l_article_L_14(simulateur):
    """Elle ne compte pas des âges mais des SERVICES : les trimestres manquants
    pour atteindre la durée d'ouverture augmentée de dix trimestres, dans la
    limite de dix. Un sous-officier parti à quarante ans avec dix-sept ans de
    services perd dix trimestres, non les vingt du barème des civils.
    """
    scenario = simulateur.scenario_actuel
    periode = simulateur.catalogue["fonction_publique_etat"].a_la_date("2023-01-01")
    carriere = simulateur.carriere_simple(
        annee_naissance=1990, sexe="H", affiliation="militaire",
        age_debut=18, age_liquidation=35,
    )
    _, age_annulation, _ = liquider.decote_opposable(scenario, periode, carriere,
                                            carriere.annee_liquidation)
    trimestres = liquider.trimestres_de_decote(scenario,
        periode, carriere, trimestres=68, requis=172, age_liquidation=35.0,
        age_annulation=age_annulation,
    )
    assert trimestres == 10

    # Dix-neuf ans et demi de services : plus aucun trimestre manquant.
    longue = simulateur.carriere_simple(
        annee_naissance=1990, sexe="H", affiliation="militaire",
        age_debut=18, age_liquidation=38,
    )
    assert liquider.trimestres_de_decote(scenario,
        periode, longue, trimestres=80, requis=172, age_liquidation=38.0,
        age_annulation=age_annulation,
    ) == 0


def _pension_militaire(simulateur, statut, generation, entree, depart):
    carriere = Carriere.depuis_parcours(
        annee_naissance=generation, sexe="H", metiers=[Metier(statut, entree, 1.0)],
        age_liquidation=depart, macro=simulateur.macro, mois_naissance=1,
        jour_naissance=15, part_primes=0.15)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return next(p for p in resultat.pensions_par_regime
                if p.regime == "fonction_publique_etat")


def test_le_militaire_a_limite_haute_parti_a_52_ans_a_la_decote_des_civils(simulateur):
    """L. 14, II : « Les dispositions du I sont applicables aux militaires dont
    la limite d'âge est supérieure ou égale à cinquante-sept ans lorsqu'ils
    sont mis à la retraite à compter de l'âge de cinquante-deux ans » ; au I,
    le plus petit des trimestres qui séparent la liquidation de « la limite
    d'âge du grade détenu par le pensionné » (L. 14 bis, 4°, depuis 2023), et
    de ceux qui manquent à la durée du maximum, vingt au plus ; jusqu'en 2019,
    l'âge d'annulation est la limite diminuée des trimestres de la loi
    n° 2003-775, article 66, III, à l'année où les conditions de L. 24 sont
    réunies. Grade non saisi : l'officier des armes, 59 ans, et le
    sous-officier de gendarmerie, 58 ans (fiche ``limite_age_militaires``).
    Cas posés à la main (pensions-des-militaires, 24 novembre 2026).
    """
    # B. Officier né en janvier 1969, entré à 22 ans, ses 27 ans réunis en
    # 2017 (limite moins trois trimestres, 58 ans et 3 mois), parti à 55 ans
    # avec 152 trimestres pour 166 : treize trimestres, et non aucun.
    b = _pension_militaire(simulateur, "militaire_officier", 1969, 22.0, 55.0)
    assert b.montant == pytest.approx(39253.06 * 0.75 * 152 / 166 * (1 - 13 * 0.0125),
                                      rel=1e-4)
    # E. Officier né en janvier 1966, entré à 34 ans, radié à sa limite de
    # 59 ans : aucune décote, et non les dix trimestres du II ; la durée
    # requise de 2025, année de sa radiation, où sont réunies les conditions
    # du II de L. 24 (loi n° 2003-775, article 66, II), 170 trimestres, et non
    # celle de ses cinquante-deux ans, âge de L. 25 (167).
    e = _pension_militaire(simulateur, "militaire_officier", 1966, 34.0, 59.0)
    assert e.montant == pytest.approx(42206.36 * 0.75 * 120 / 170, rel=1e-4)
    # D. Officier né en janvier 1971, entré à 30 ans, parti à 55 ans en 2026,
    # son droit ouvert en 2023, après la montée en charge : seize trimestres
    # jusqu'à 59 ans (48 manquent à la durée), 20 %, et non 12,5 %.
    d = _pension_militaire(simulateur, "militaire_officier", 1971, 30.0, 55.0)
    assert d.montant == pytest.approx(40926.56 * 0.75 * 120 / 168 * (1 - 16 * 0.0125),
                                      rel=1e-4)
    # A. Sous-officier né en janvier 1972, engagé à 20 ans, ses quinze ans
    # réunis en 2006 (0,125 %, limite moins seize trimestres : 54 ans), parti
    # à 53 ans avec 152 trimestres pour 156 : quatre trimestres.
    a = _pension_militaire(simulateur, "militaire", 1972, 20.0, 53.0)
    assert a.montant == pytest.approx(39037.22 * 0.75 * 152 / 156 * (1 - 4 * 0.00125),
                                      rel=1e-4)


@pytest.mark.parametrize("naissance, entree, depart, services, requis, decote", [
    # Entré à 22 ans, son droit ouvert en 2015 (166 trimestres requis, limite
    # de 59 ans moins cinq trimestres), parti en 2022 à 55 ans avec 33 ans et
    # cinq de bonification : onze trimestres jusqu'à 57 ans et 9 mois,
    # quatorze jusqu'à la durée.
    (1967, 22.0, 55.0, 152, 166, 11),
    # Le même, né en 1968, son droit ouvert en 2017 (limite moins trois
    # trimestres), parti en 2020 à 52 ans et demi : vingt-trois trimestres
    # jusqu'à 58 ans et 3 mois, vingt-quatre jusqu'à la durée ; vingt retenus.
    (1968, 22.0, 52.5, 142, 166, 20),
    # Entré à 34 ans, son droit ouvert en 2023 à 52 ans, parti en 2024 à
    # 53 ans : vingt-quatre trimestres jusqu'à 59 ans ; vingt retenus.
    (1971, 34.0, 53.0, 91, 168, 20),
])
def test_la_decote_des_civils_du_militaire_s_arrete_a_vingt_trimestres(
        simulateur, naissance, entree, depart, services, requis, decote):
    """L. 14, I : « un coefficient de minoration de 1,25 % s'applique au montant
    de la pension [...] dans la limite de vingt trimestres », que le II étend
    au militaire radié à partir de 52 ans quand sa limite d'âge est d'au moins
    57 ans. Le plus petit des deux comptes, posé à la main, pour l'officier
    parti avant puis depuis le 1er septembre 2023 (action 194, les règles que
    rien ne gardait)."""
    pension = _pension_militaire(simulateur, "militaire_officier", naissance, entree, depart)
    traitement = float(re.search(r"SR ([\d,]+\.\d\d) €", pension.detail)
                       .group(1).replace(",", ""))
    assert pension.montant == pytest.approx(
        traitement * 0.75 * services / requis * (1 - decote * 0.0125), abs=0.01)


def test_le_militaire_se_classe_a_l_age_de_sa_radiation(simulateur):
    """« Mis à la retraite à compter de l'âge de cinquante-deux ans » (L. 14,
    II) : l'âge de la radiation des cadres, non celui où la pension différée
    entre en jouissance. L'officier né en janvier 1975, servi de 22 à 42 ans
    puis salarié, liquidé à 55 ans, a été radié à 42 ans : la décote des
    militaires, dix trimestres au plus (12,5 %), et non vingt (25 %)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1975, sexe="H", mois_naissance=1, part_primes=0.15,
        metiers=[Metier("militaire_officier", 22.0, 1.0),
                 Metier("salarie_prive_non_cadre", 42.0, 1.0)],
        age_liquidation=55.0, macro=simulateur.macro)
    etat = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                if p.regime == "fonction_publique_etat")
    assert "taux 65.625%" in etat.detail, etat.detail


def test_le_militaire_radie_par_limite_d_age_liquide_des_sa_radiation(simulateur):
    """L. 24, II : « La liquidation de la pension militaire intervient : [...]
    2° Lorsqu'un militaire non officier est radié des cadres par limite d'âge
    ou par limite de durée de services, ou par suite d'infirmités, ou encore
    s'il réunit, à la date de son admission à la retraite, dix-sept ans de
    services effectifs » (1° pour l'officier) : la radiation par limite d'âge
    ouvre la pension sans la durée. Le non-officier né en janvier 1968, engagé
    en janvier 2014 à 46 ans (deux ans suffisent au droit à pension, loi
    n° 2014-40, art. 42), radié à sa limite présumée de 58 ans avec douze ans
    de services, liquide dès sa radiation, sans décote (L. 14, II : limite
    d'au moins 57 ans, radié à 52 ou plus, la décote des civils s'annule à la
    limite), sur la durée requise de l'année de sa radiation, 170 trimestres
    en 2026, et non 172 (fiche ``ouverture_pension_militaire``, cas C) ; parti
    à 57 ans, avant sa limite, il attend l'âge légal (L. 25, 5°)."""
    def calculer(depart):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1968, sexe="H", mois_naissance=1, jour_naissance=15,
            part_primes=0.15, metiers=[Metier("militaire", 46.0, 1.0)], age_liquidation=depart,
            macro=simulateur.macro)
        return simulateur.scenario_actuel.calculer(carriere)

    radie = calculer(58.0)
    assert radie.liquidation_ouverte, radie.motif_ouverture
    assert radie.age_ouverture_opposable == pytest.approx(58.0, abs=1 / 12)
    etat = next(p for p in radie.pensions_par_regime if p.regime == "fonction_publique_etat")
    assert "taux 75.000% × 48/170" in etat.detail, etat.detail
    avant = calculer(57.0)
    assert not avant.liquidation_ouverte
    assert avant.age_ouverture_opposable > 63.0


def test_le_militaire_radie_par_limite_d_age_puis_salarie_liquide_des_sa_radiation(simulateur):
    """L. 24, II : la radiation par limite d'âge ouvre la pension, même quand
    un autre métier suit, et même quand le militaire a changé de catégorie.
    Le non-officier né le 15 juin 1968, engagé à 46 ans, radié à sa limite
    présumée de 58 ans, puis salarié : ouvert à 58 ans, 75 % sur la durée
    requise de 2026, 170 trimestres, servie dès juillet 2026, et non à l'âge
    légal. Le sous-officier
    devenu officier à 52 ans, radié à 59 ans, sa limite d'officier : de
    même, dès sa radiation."""
    def ouverture(metiers, depart):
        carriere = Carriere.depuis_parcours(
            annee_naissance=1968, sexe="H", mois_naissance=6, jour_naissance=15,
            part_primes=0.15, metiers=metiers, age_liquidation=depart,
            macro=simulateur.macro)
        return simulateur.scenario_actuel.calculer(carriere)

    salarie = ouverture([Metier("militaire", 46.0, 1.0),
                         Metier("salarie_prive_non_cadre", 58.0, 1.0)], 60.0)
    etat = next(p for p in salarie.pensions_par_regime if p.regime == "fonction_publique_etat")
    assert "taux 75.000%" in etat.detail and "/170" in etat.detail, etat.detail
    assert "servie depuis le 1er juillet 2026" in etat.detail, etat.detail
    promu = ouverture([Metier("militaire", 46.0, 1.0),
                       Metier("militaire_officier", 52.0, 1.0)], 59.0)
    assert promu.liquidation_ouverte, promu.motif_ouverture
    assert promu.age_ouverture_opposable < 59.5, promu.age_ouverture_opposable


def test_le_militaire_n_a_pas_de_surcote(simulateur):
    """Le III de l'article L. 14 ne la donne qu'au « fonctionnaire civil ». Sans
    cette réserve, l'âge d'ouverture très bas d'un militaire aurait fait
    surcoter chaque trimestre passé au-delà de trente-cinq ans.
    """
    carriere = simulateur.carriere_simple(
        annee_naissance=1990, sexe="H", affiliation="militaire",
        age_debut=18, age_liquidation=58,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    civile = next(pension for pension in resultat.pensions_par_regime
                  if pension.regime == "fonction_publique_etat")
    # Le taux plein de la fonction publique est de 75 % : une surcote le
    # dépasserait, et c'est ce que l'âge d'ouverture très bas d'un militaire
    # aurait produit sur chaque trimestre passé au-delà de trente-cinq ans.
    assert "taux 75.000%" in civile.detail


def test_la_derogation_ne_deborde_pas_sur_un_regime_special(simulateur):
    """Plusieurs régimes SPÉCIAUX servent eux aussi une catégorie active, et
    leur fiche le déclare — la SNCF a ses agents de conduite. Ce n'est pas la
    même : le droit dérogatoire ne vaut que dans les régimes que le statut
    classé route. Sans cette garde, un cheminot devenu agent territorial classé
    aurait vu sa pension SNCF liquidée à l'âge de la fonction publique et
    décotée sur une limite d'âge de grade qu'il n'a jamais eue.
    """
    carriere = simulateur.carriere_parcours(
        annee_naissance=1965, sexe="H", age_liquidation=57,
        metiers=[Metier("agent_sncf_conduite", 20, 1.1),
                 Metier("fonctionnaire_territorial_hospitalier_actif", 35, 1.1)],
    )
    scenario = simulateur.scenario_actuel
    sncf = simulateur.catalogue["sncf"].a_la_date("2023-01-01")
    cnracl = simulateur.catalogue["cnracl"].a_la_date("2023-01-01")
    assert "categorie_active" in sncf.avantages_non_contributifs
    # L'âge SNCF est celui de SA génération — cinquante ans et cinquante-cinq
    # pour un agent de conduite né avant 1967 —, non celui de la génération
    # qui atteint l'âge en 2023, que la fiche portait par année (51,67).
    assert ouvrir.age_ouverture(scenario, sncf, carriere) == pytest.approx(50.0)
    assert ouvrir.age_ouverture(scenario, cnracl, carriere) == pytest.approx(57.0)
    assert ouvrir.age_taux_plein(scenario, sncf, carriere) == pytest.approx(55.0)
    assert ouvrir.age_taux_plein(scenario, cnracl, carriere) == pytest.approx(62.0)


# -- un régime et celui qui lui succède (action 10 de la feuille de route) ------


def _carriere_par_statuts(*tranches: tuple[int, int, str], naissance: int,
                          liquidation: int, revenu: float = 40000.0) -> Carriere:
    lignes = [
        AnneeCarriere(annee=annee, revenu=revenu, affiliation=affiliation,
                      trimestres_valides=4)
        for debut, fin, affiliation in tranches
        for annee in range(debut, fin + 1)
    ]
    return Carriere(annee_naissance=naissance, sexe="H", lignes=lignes,
                    age_liquidation=float(liquidation - naissance))


def _pensions_de_base(resultat) -> dict[str, object]:
    return {p.regime: p for p in resultat.pensions_par_regime
            if p.regime in ("cancava", "organic", "rsi", "regime_general")}


def test_les_trois_noms_du_regime_de_l_artisan_liquident_ensemble(simulateur):
    """CANCAVA, RSI, régime général : trois noms, une pension.

    Un artisan de 1976 à 2020, parti en 2021, a cotisé sous trois caisses ;
    sa pension de base est UNE ligne, sous le nom de la dernière — le régime
    général, qui a le dossier —, avec un seul salaire de référence sur toute
    la carrière et une seule proratisation, et la ligne dit la succession.
    """
    carriere = _carriere_par_statuts(
        (1976, 2020, "artisan"), naissance=1956, liquidation=2021,
    )
    pensions = _pensions_de_base(simulateur.scenario_actuel.calculer(carriere))
    assert list(pensions) == ["regime_general"], list(pensions)
    ligne = pensions["regime_general"]
    assert "3 caisses liquidées ensemble (cancava, rsi puis regime_general)" in ligne.detail
    # 45 années validées, plafonnées à la durée de proratisation de la
    # génération 1956 : 166 trimestres, et non 40 + 48 + 12 en trois morceaux.
    assert "× 166/166" in ligne.detail, ligne.detail
    # Le salarié du privé payé pareil touche la même pension de base : c'est
    # l'alignement de l'article L. 634-2, et il ne tient qu'à cette fusion.
    salarie = simulateur.scenario_actuel.calculer(_carriere_par_statuts(
        (1976, 2020, "salarie_prive_non_cadre"), naissance=1956, liquidation=2021,
    ))
    assert ligne.montant == pytest.approx(
        _pensions_de_base(salarie)["regime_general"].montant, rel=1e-9
    )


def test_la_variante_coupee_garde_un_morceau_par_caisse(simulateur):
    """``liquider_successions=False`` retrouve le découpage d'avant, pour mesurer."""
    carriere = _carriere_par_statuts(
        (1976, 2020, "artisan"), naissance=1956, liquidation=2021,
    )
    entier = simulateur.scenario_actuel.calculer(carriere)
    coupe = simulateur.scenario_actuel.calculer(carriere, liquider_successions=False)
    assert sorted(_pensions_de_base(coupe)) == ["cancava", "regime_general", "rsi"]
    assert all("liquidées ensemble" not in p.detail
               for p in _pensions_de_base(coupe).values())
    # Trois morceaux de quarante, quarante-huit et douze trimestres sur 166.
    assert "× 120/166" in _pensions_de_base(coupe)["cancava"].detail
    assert "× 48/166" in _pensions_de_base(coupe)["rsi"].detail
    assert "× 12/166" in _pensions_de_base(coupe)["regime_general"].detail
    # Et la somme des morceaux n'est pas la pension entière : c'est l'écart
    # que la correction a fermé.
    somme = sum(p.montant for p in _pensions_de_base(coupe).values())
    assert somme != pytest.approx(entier.pension_annuelle, rel=1e-3)
    assert entier.trimestres_valides == coupe.trimestres_valides


def test_la_succession_ne_se_suit_qu_a_partir_de_la_fermeture(simulateur):
    """Un salarié devenu artisan a deux pensions en 2010, une seule en 2021.

    Le RSI ne ferme à ses affiliés qu'en 2018 : avant, le régime général et
    lui sont deux régimes distincts, et un polypensionné a une pension de
    chacun — la coordination entre régimes alignés distincts reste hors du
    modèle. Après, le RSI EST le régime général, et la carrière entière est
    liquidée d'un seul tenant. La CANCAVA, fermée en 2006, suit le RSI dans
    les deux cas.
    """
    tot = simulateur.scenario_actuel.calculer(_carriere_par_statuts(
        (1970, 1989, "salarie_prive_non_cadre"), (1990, 2009, "artisan"),
        naissance=1948, liquidation=2010,
    ))
    pensions = _pensions_de_base(tot)
    assert sorted(pensions) == ["regime_general", "rsi"], sorted(pensions)
    assert "2 caisses liquidées ensemble (cancava puis rsi)" in pensions["rsi"].detail
    assert "liquidées ensemble" not in pensions["regime_general"].detail
    assert "× 80/160" in pensions["regime_general"].detail
    assert "× 80/160" in pensions["rsi"].detail

    tard = simulateur.scenario_actuel.calculer(_carriere_par_statuts(
        (1981, 2000, "salarie_prive_non_cadre"), (2001, 2020, "artisan"),
        naissance=1959, liquidation=2021,
    ))
    pensions = _pensions_de_base(tard)
    assert list(pensions) == ["regime_general"], list(pensions)
    assert "3 caisses liquidées ensemble (cancava, rsi puis regime_general)" in (
        pensions["regime_general"].detail
    )
    assert "× 160/167" in pensions["regime_general"].detail, pensions["regime_general"].detail


def test_un_artisan_d_une_seule_caisse_n_est_pas_touche(simulateur):
    """Qui n'a connu qu'un nom garde sa ligne, sans mention de succession."""
    resultat = simulateur.scenario_actuel.calculer(_carriere_par_statuts(
        (1965, 2004, "artisan"), naissance=1945, liquidation=2005,
    ))
    pensions = _pensions_de_base(resultat)
    assert list(pensions) == ["cancava"]
    assert "liquidées ensemble" not in pensions["cancava"].detail


def test_carriere_longue_quatre_trimestres_pour_qui_est_ne_au_dernier_trimestre(simulateur):
    """D. 351-1-1 : cinq trimestres avant la fin de l'année civile des dix-huit
    ans, ou QUATRE pour qui est né entre le 1er octobre et le 31 décembre. Le
    modèle retenait cinq pour tout le monde tant qu'il ne connaissait que
    l'année de naissance. Deux assurés entrés le même mois de janvier 1983 avec
    quatre trimestres cette année-là : né en septembre, la porte des dix-huit
    ans reste fermée ; né en novembre, elle s'ouvre, et c'est le droit."""
    actuel = simulateur.scenario_actuel

    def carriere(mois, age_debut):
        return simulateur.carriere_simple(
            annee_naissance=1965, sexe="H", affiliation="salarie_prive_non_cadre",
            age_debut=age_debut, age_liquidation=60.25, niveau_salaire=1.0,
            mois_naissance=mois,
        )

    septembre = carriere(9, 17 + 4 / 12)
    novembre = carriere(11, 17 + 2 / 12)
    for c in (septembre, novembre):
        assert min(ligne.annee for ligne in c.lignes) == 1983
        assert sum(l.trimestres_valides for l in c.lignes if l.annee == 1983) == 4
    assert base_au_depart_declare(actuel.calculer(septembre))["motif_ouverture"] == "non_ouverte"
    assert actuel.calculer(novembre).motif_ouverture == "carriere_longue"
    # Né en septembre, la porte des vingt ans reste la seule : 60 ans et
    # 9 mois pour la génération 1965 (D. 351-1-1, II). Né en novembre, celle
    # des dix-huit ans s'ouvre, mais à 60 ans et 3 mois, en février 2026 : à
    # cette date, c'est la durée de la loi de 2023 qui vaut, 172 trimestres,
    # et non les 171 de la suspension, réservée aux pensions de septembre 2026
    # et après (loi n° 2025-1403, article 105 VI). Le test attendait soixante
    # ans, sous la règle d'une date à venir.
    assert ouvrir.age_ouverture_droit(actuel, septembre) == pytest.approx(60.75)
    assert ouvrir.age_ouverture_droit(actuel, novembre) == pytest.approx(60.25)


def _motifs_d_ouverture_en_deux_moteurs(simulateur, construites: list[dict]) -> list[str]:
    """Le motif d'ouverture de la base au départ déclaré de chacune des
    carrières ``construites``, des chronologies complétées, dans les deux
    moteurs : le JavaScript rend le même, ou le test échoue ; sans node, le
    Python seul (``base_au_depart_declare`` : l'Agirc-Arrco qui part seule
    n'ouvre pas la base)."""
    import json
    import shutil
    import subprocess

    motifs = [base_au_depart_declare(simulateur.scenario_actuel.calculer(
        Carriere.depuis_chronologie(construite, simulateur.macro)))["motif_ouverture"]
        for construite in construites]
    if shutil.which("node") is None:
        return motifs
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
process.stdout.write(JSON.stringify(JSON.parse(process.argv[1]).map((construite) =>
  simulateur.scenarioActuel.calculer(Carriere.depuisChronologie(construite, simulateur.macro)))
  .map(({ motif_ouverture, liquidation_ouverte, departs }) => ({
    motif_ouverture, liquidation_ouverte,
    departs: departs.map(({ motif, regimes }) => ({ motif, regimes })) }))));
"""
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps(construites)],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert [base_au_depart_declare(lu)["motif_ouverture"]
            for lu in json.loads(execution.stdout)] == motifs
    return motifs


def _trimestres_cotises(carriere) -> int:
    """Les trimestres que les lignes cotisées de ``carriere`` font entrer dans
    la durée d'assurance, par le portage."""
    return facade.trimestres_cumules(
        carriere, [ligne for ligne in carriere.lignes if ligne.cotise])


def test_le_debut_d_activite_compte_les_periodes_assimilees(simulateur):
    """D. 351-1-3 pose la condition de début d'activité sur « une durée
    d'assurance d'au moins cinq trimestres », et non sur la durée cotisée que
    D. 351-1-1 exige ensuite ; la Cnav y compte « les périodes de cotisations
    à l'assurance vieillesse obligatoire ou volontaire […] ainsi que les
    périodes assimilées à des périodes d'assurance », de sa première
    circulaire (n° 2003-46 du 18 novembre 2003, point 113) à la dernière
    (n° 2026-29 du 4 septembre 2026, point 1.1.4). Le modèle n'y comptait que
    les trimestres cotisés. L'assuré né en février 1965, entré en décembre
    1984 et sous les drapeaux toute l'année 1985, celle de ses vingt ans : un
    mois de salaire moyen, plus de deux cents heures de SMIC et moins de
    quatre cents, lui valide un trimestre en 1984 (R. 351-9) ; un trimestre
    cotisé à la fin de 1985, cinq avec les quatre du service
    national, et la porte des vingt ans s'ouvre ; à soixante-deux ans et demi,
    il a 167 trimestres cotisés, 171 avec le service national réputé cotisé,
    pour 170 requis. Sans le service, l'année d'inactivité ne valide rien, et
    la porte reste fermée. Dans les deux moteurs."""
    from retraite_notionnelle import chronologie

    def construite(motif_1985):
        return chronologie.completer(chronologie.du_parcours(
            annee_naissance=1965, sexe="H", mois_naissance=2, age_liquidation=62.5,
            metiers=[Metier("salarie_prive_non_cadre", 19 + 10 / 12, 1.0)],
            interruptions={1985: motif_1985}))

    service = Carriere.depuis_chronologie(construite("service_militaire"), simulateur.macro)
    assert [(l.type_periode, l.cotise, l.trimestres_valides)
            for l in service.lignes if l.annee in (1984, 1985)] == [
        ("emploi", True, 1), ("service_militaire", False, 4)]
    cotises = _trimestres_cotises(service)
    assert cotises == 167
    assert simulateur.scenario_actuel.carriere_longue.cotises_reputes(
        service, cotises, 0) == 171

    assert _motifs_d_ouverture_en_deux_moteurs(simulateur, [
        construite("service_militaire"), construite("inactivite"),
    ]) == ["carriere_longue", "non_ouverte"]


def test_avant_novembre_2012_le_ne_au_dernier_trimestre_reunit_ses_quatre_trimestres_dans_l_annee(
        simulateur):
    """Jusqu'aux pensions prenant effet le 1er novembre 2012, l'assuré né au
    dernier trimestre qui n'avait pas cinq trimestres à la fin de l'année de
    ses seize ans devait en justifier quatre « au titre de l'année au cours de
    laquelle est survenu » cet anniversaire (D. 351-1-3, 2°, rédactions de 2003
    et de 2011) : « 4 trimestres dans l'année civile du 16ème anniversaire »
    (circulaire Cnav n° 2003-46, point 113). Le décret n° 2012-847 les compte
    « à la fin de l'année » pour les pensions prenant effet à compter du
    1er novembre 2012 (circulaire n° 2012-60, points 211 et 5) ; le modèle
    lisait cette règle-là à toute date. Deux assurés nés en novembre 1949
    partent à cinquante-huit ans, en 2007, par la porte des seize ans : l'un a
    travaillé toute l'année 1964 et rien en 1965, l'année de ses seize ans ;
    l'autre est entré en janvier 1965. Chacun a quatre trimestres à la fin de
    1965, mais le second seul les a dans l'année : la porte ne s'ouvre qu'à
    lui. Le premier n'a que celle des dix-sept ans, à cinquante-neuf ans. Dans
    les deux moteurs."""
    from retraite_notionnelle import chronologie
    from retraite_notionnelle.calendrier import DateMois

    def construite(age_debut, interruptions):
        return chronologie.completer(chronologie.du_parcours(
            annee_naissance=1949, sexe="H", mois_naissance=11, age_liquidation=58.0,
            metiers=[Metier("salarie_prive_non_cadre", age_debut, 1.0)],
            interruptions=interruptions))

    des_1964 = construite(14 + 2 / 12, {1965: "inactivite"})
    en_1965 = construite(15 + 2 / 12, {})
    for parcours, attendus in ((des_1964, {1964: 4, 1965: 0}), (en_1965, {1964: 0, 1965: 4})):
        carriere = Carriere.depuis_chronologie(parcours, simulateur.macro)
        assert carriere.date_liquidation.rang < DateMois(2012, 11).rang
        assert {annee: sum(l.trimestres_valides for l in carriere.lignes if l.annee == annee)
                for annee in attendus} == attendus

    assert _motifs_d_ouverture_en_deux_moteurs(simulateur, [des_1964, en_1965]) == [
        "non_ouverte", "carriere_longue"]


def test_l_artisan_ne_au_dernier_trimestre_a_l_option_des_quatre_trimestres_a_dix_huit_ans(
        simulateur):
    """De juillet 2011 à octobre 2012, l'assuré né au dernier trimestre qui
    n'avait pas cinq trimestres à la fin de l'année de ses dix-huit ans en
    justifiait quatre « au titre de l'année » de cet anniversaire (D. 351-1-3,
    2°, rédaction de 2011). Le décret n° 2010-1734 l'écrit pour les artisans
    et les commerçants par la même phrase (article 2, II, JORFARTI000023334266) :
    « L'article D. 351-1-3 du code de la sécurité sociale et le III de
    l'article 3 bis du décret n° 73-937 du 2 octobre 1973 susvisé sont ainsi
    modifiés : [...] 2° Les mots : « seizième ou dix-septième » sont remplacés
    par les mots : « seizième, dix-septième ou dix-huitième » ». La version
    consolidée du 3 bis (LEGIARTI000023397572) ne l'a reporté qu'au 1° de son
    III, et son 2° ne nomme, à la lettre de Légifrance, que les seizième et
    dix-septième anniversaires. Le RSI l'applique comme le décret : « la
    condition des 4 trimestres acquis au cours de l'année des 16,17 ou 18
    ans » (circulaire RSI n° 2011/014 du 31 mai 2011, annexe 1, remarque 1).

    Nés le 15 novembre 1951 et entrés le 1er janvier 1969, un artisan, un
    commerçant et un salarié ont les quatre trimestres de 1969, l'année de
    leurs dix-huit ans, et aucun avant : ils partent le 1er décembre 2011, à
    soixante ans, par la porte des dix-huit ans des nés du second semestre
    1951 (D. 351-1-1, II, 4°, rédaction du 1er juillet 2011), avec 171
    trimestres cotisés pour 163 requis, et 171 d'assurance pour 163 + 8. Né
    le 15 septembre, le salarié du même parcours n'a pas la porte. Dans les
    deux moteurs."""
    from retraite_notionnelle import chronologie

    def construite(mois_naissance, metier):
        return chronologie.completer(chronologie.du_parcours(
            annee_naissance=1951, sexe="H", mois_naissance=mois_naissance,
            jour_naissance=15, age_liquidation=60.0,
            metiers=[Metier(metier, 17 + (12 - mois_naissance + 0.5) / 12, 1.0)]))

    construites = [construite(11, metier)
                   for metier in ("artisan", "commercant", "salarie_prive_non_cadre")]
    construites.append(construite(9, "salarie_prive_non_cadre"))
    for parcours, effet in zip(construites, ["décembre 2011"] * 3 + ["octobre 2011"]):
        carriere = Carriere.depuis_chronologie(parcours, simulateur.macro)
        assert str(carriere.date_liquidation) == effet
        assert {annee: sum(l.trimestres_valides for l in carriere.lignes if l.annee == annee)
                for annee in (1968, 1969)} == {1968: 0, 1969: 4}
        assert _trimestres_cotises(carriere) == 171

    assert _motifs_d_ouverture_en_deux_moteurs(simulateur, construites) == [
        "carriere_longue"] * 3 + ["non_ouverte"]


def test_le_non_salarie_agricole_debute_avec_quatre_trimestres_a_son_regime(simulateur):
    """Le non-salarié agricole est tenu pour entré avant la borne avec QUATRE
    trimestres validés à son régime « à la fin de l'année au cours de laquelle
    est survenu » l'anniversaire, quel que soit son mois de naissance : le
    III de l'article 28 ter du décret n° 55-753 dès 2004 (LEGIARTI000006763597),
    puis l'article D. 732-40 du code rural, de sa rédaction de 2005
    (LEGIARTI000006597425, « soit des conditions définies à l'article
    D. 351-1-3 du code de la sécurité sociale, soit ») à celle de 2026
    (LEGIARTI000053365409, « par dérogation à l'article D. 351-1-3 »). La MSA
    le dit de même : « au moins quatre trimestres si vous étiez non-salarié
    agricole ; cinq trimestres si vous étiez salarié (quatre trimestres si
    vous êtes né au cours du dernier trimestre) » (guide « La retraite
    anticipée pour longue carrière », réf. 11342, janvier 2020). Le modèle lui
    en demandait cinq, comme au salarié. Trois aides familiaux devenus chefs
    d'exploitation, chacun entré le 15 décembre de l'année d'avant celle de
    la borne, qui ne valide rien au régime, présent au 1er janvier suivant :
    quatre trimestres à la fin de l'année de l'anniversaire, aucun n'est né
    au dernier trimestre.

    - Né le 15 juin 1965, quatre trimestres en 1983, l'année de ses dix-huit
      ans ; il part le 1er janvier 2026, à soixante ans et six mois, avec les
      172 trimestres cotisés de 1983 à 2025 pour 172 requis : la porte des
      dix-huit ans, à soixante ans (D. 351-1-1, I), sous la rédaction de 2026.
    - Né le 15 septembre 1964, quatre trimestres en 1982 ; il part le
      1er janvier 2025, à soixante ans et trois mois, avec les 172 trimestres
      de 1982 à 2024 pour 171 requis : la même porte, sous la rédaction de
      2023 (LEGIARTI000047634525).
    - Né le 15 juin 1950, quatre trimestres en 1967, l'année de ses dix-sept
      ans ; il part le 1er janvier 2010, à cinquante-neuf ans et six mois,
      avec les 172 trimestres de 1967 à 2009, pour 162 requis et 170
      d'assurance : la porte des dix-sept ans, à cinquante-neuf ans, sous la
      rédaction de 2005.

    Le salarié entré au 1er janvier de l'année de la borne, quatre trimestres à
    sa fin et né avant octobre, n'a pas la porte (D. 351-1-3). Entré le
    15 décembre comme l'aide familial, son salaire de décembre lui validerait
    déjà un trimestre de plus (R. 351-9). Dans les deux moteurs."""
    from retraite_notionnelle import chronologie

    def construite(annee_naissance, mois_naissance, age_debut, age, agricole=True):
        metiers = ([Metier("collaborateur_agricole", age_debut, 1.0),
                    Metier("exploitant_agricole", age_debut + 4.0, 1.0)] if agricole
                   else [Metier("salarie_prive_non_cadre", age_debut + 1 / 12, 1.0)])
        return chronologie.completer(chronologie.du_parcours(
            annee_naissance=annee_naissance, sexe="H", mois_naissance=mois_naissance,
            jour_naissance=15, age_liquidation=age, metiers=metiers))

    cas = [(1965, 6, 17.5, 60.5, "janvier 2026", 1983),
           (1964, 9, 17.25, 60.25, "janvier 2025", 1982),
           (1950, 6, 16.5, 59.5, "janvier 2010", 1967)]
    construites = []
    for annee_naissance, mois, age_debut, age, effet, annee_de_la_borne in cas:
        for agricole in (True, False):
            parcours = construite(annee_naissance, mois, age_debut, age, agricole)
            carriere = Carriere.depuis_chronologie(parcours, simulateur.macro)
            assert str(carriere.date_liquidation) == effet
            # Quatre trimestres à la fin de l'année de la borne, aucun avant.
            assert sum(l.trimestres_valides for l in carriere.lignes
                       if l.annee <= annee_de_la_borne) == 4
            assert _trimestres_cotises(carriere) == 172
            construites.append(parcours)

    assert _motifs_d_ouverture_en_deux_moteurs(simulateur, construites) == [
        "carriere_longue", "non_ouverte"] * 3


def _entre_tot(annee_naissance: int, mois_naissance: int, age_debut: float, age: float,
               inactif: tuple[int, ...] = (), motif: str = "inactivite",
               affiliation: str = "salarie_prive_non_cadre") -> dict:
    """Un ouvrier entré tôt, au salaire moyen, né le 15 de son mois, qui part
    à ``age`` : la chronologie complétée, les années ``inactif`` sous
    ``motif`` ; un fonctionnaire, sous son ``affiliation``. Le jour est dit :
    né le 1er, sa pension prendrait effet un mois plus tôt (R. 351-37), et ses
    durées ne seraient plus celles du test."""
    from retraite_notionnelle import chronologie

    return chronologie.completer(chronologie.du_parcours(
        annee_naissance=annee_naissance, sexe="H", mois_naissance=mois_naissance,
        jour_naissance=15, age_liquidation=age,
        metiers=[Metier(affiliation, age_debut, 1.0)],
        interruptions={annee: motif for annee in inactif}))


def test_les_portes_de_2012_ne_valent_que_pour_les_generations_que_le_texte_nomme(simulateur):
    """Le décret du 2 juillet 2012 (D. 351-1-1, LEGIARTI000026139949, pensions
    prenant effet du 1er novembre 2012 au 31 août 2023) ouvre la carrière
    longue à soixante ans à qui a débuté avant vingt ans (I), et ne donne ses
    portes plus précoces qu'aux générations qu'il nomme (II) : celle des
    débuts avant dix-sept ans, à cinquante-neuf ans et huit mois, aux nés de
    1953 (B, 3°) ; celle des débuts avant seize ans à cinquante-neuf ans et
    quatre mois, quatre trimestres au-delà de la durée requise, aux nés de
    1956 (E, 2°) ; à cinquante-neuf ans et huit mois, sans trimestre de plus,
    aux nés de 1957 (F, 2°) ; ensuite, la seule porte des huit trimestres de
    plus, à cinquante-sept ans et quatre mois pour les nés de 1958 (G). Le
    moteur retenait pour chaque porte la ligne de la plus haute génération
    qui ne dépassait pas celle de l'assuré, et l'étendait ainsi à toutes les
    suivantes. Le né en janvier 1955 entré à seize ans, en janvier 1971, n'a
    que quatre trimestres à la fin de l'année de ses seize ans : il part à
    soixante ans, et non à cinquante-neuf ans et huit mois ; le né en juin
    1953 entré au même âge, à cinquante-neuf ans et huit mois. Le né de 1957
    entré avant seize ans, sept trimestres au-delà de ses 166 requis à
    cinquante-neuf ans et quatre mois, n'y part pas ; à cinquante-neuf ans et
    huit mois, cinq trimestres au-delà, si. Celui de 1958, à 167 trimestres
    cotisés pour 167 requis, attend soixante ans. Dans les deux moteurs."""
    cas = [
        (_entre_tot(1955, 1, 16.0, 59 + 8 / 12), "non_ouverte"),
        (_entre_tot(1955, 1, 16.0, 60.0), "carriere_longue"),
        (_entre_tot(1953, 6, 16.0, 59 + 8 / 12), "carriere_longue"),
        (_entre_tot(1957, 1, 15.0, 59 + 4 / 12, (1990,)), "non_ouverte"),
        (_entre_tot(1957, 1, 15.0, 59 + 8 / 12, (1990, 1991)), "carriere_longue"),
        (_entre_tot(1958, 1, 15.0, 59 + 8 / 12, (1990, 1991, 1992)), "non_ouverte"),
    ]
    actuel = simulateur.scenario_actuel
    cotises = []
    for construite, _ in cas:
        carriere = Carriere.depuis_chronologie(construite, simulateur.macro)
        cotises.append((_trimestres_cotises(carriere),
                        actuel.calculer(carriere).trimestres_requis))
    # Le né de juin 1953, entré en juin 1969, en valide les quatre trimestres
    # par son salaire (R. 351-9) : 44 années pleines, de 1969 à 2012, à son
    # départ du 1er mars 2013.
    assert cotises == [(175, 166), (176, 166), (176, 165), (173, 166), (171, 166), (167, 167)]
    assert _motifs_d_ouverture_en_deux_moteurs(simulateur, [c for c, _ in cas]) == [
        motif for _, motif in cas]
    # L'âge que le droit propose : soixante ans, l'âge de la porte du I.
    for rang in (0, 5):
        carriere = Carriere.depuis_chronologie(cas[rang][0], simulateur.macro)
        assert ouvrir.age_ouverture_droit(actuel, carriere) == pytest.approx(60.0)


def test_avant_novembre_2012_la_duree_d_assurance_passait_de_huit_trimestres_la_duree_requise(
        simulateur):
    """Les rédactions de 2003 et de 2010 de D. 351-1-1 (LEGIARTI000006736521,
    LEGIARTI000023397567) n'ouvrent la carrière longue qu'aux assurés « qui
    justifient, dans le régime général et, le cas échéant, dans un ou
    plusieurs autres régimes obligatoires, d'une durée minimale d'assurance ou
    de périodes reconnues équivalentes au moins égale à la limite fixée en
    application du deuxième alinéa de l'article L. 351-1 majorée de huit
    trimestres », avant la durée cotisée que chaque porte demande ; la Cnav y
    compte « tous les trimestres retenus pour déterminer le taux de la
    pension » (circulaire n° 2003-46, point 111). Le moteur ne lisait que la
    durée cotisée. Le né en mars 1950 entré à seize ans, en mars 1966, dont
    le salaire lui valide les quatre trimestres de l'année (R. 351-9), deux
    années sans rien valider, a 165 trimestres cotisés à cinquante-neuf ans,
    en avril 2009 (41 années pleines de 1966 à 2008, et le premier trimestre
    de 2009) : assez pour la porte des débuts avant dix-sept ans, qui ne
    demande que les 162 requis ; mais il n'a que 165 trimestres d'assurance
    quand il lui en faut 170, et il attend soixante ans. Les deux années au
    chômage indemnisé, que la rédaction de 2003 ne répute pas cotisées, lui
    donnent 173 trimestres d'assurance : la porte s'ouvre. Dans les deux
    moteurs."""
    sans_rien = _entre_tot(1950, 3, 16.0, 59.0, (1980, 1981))
    au_chomage = _entre_tot(1950, 3, 16.0, 59.0, (1980, 1981), "chomage_indemnise")
    actuel = simulateur.scenario_actuel
    durees = []
    for construite in (sans_rien, au_chomage):
        carriere = Carriere.depuis_chronologie(construite, simulateur.macro)
        assert str(carriere.date_liquidation) == "avril 2009"
        durees.append((_trimestres_cotises(carriere),
                       actuel.calculer(carriere).trimestres_requis,
                       actuel.calculer(carriere).trimestres_valides))
    assert durees == [(165, 162, 165), (165, 162, 173)]
    assert _motifs_d_ouverture_en_deux_moteurs(simulateur, [sans_rien, au_chomage]) == [
        "non_ouverte", "carriere_longue"]
    carriere = Carriere.depuis_chronologie(sans_rien, simulateur.macro)
    assert ouvrir.age_ouverture_droit(actuel, carriere) == pytest.approx(60.0)


def test_jusqu_en_juin_2011_les_fonctionnaires_gardaient_les_portes_de_l_ancien_l_25_bis(
        simulateur):
    """D. 16-1, la rédaction par génération que le décret n° 2010-1748 insère
    au code des pensions sans date d'application, vaut dans la base au
    1er janvier 2011 (LEGIARTI000023383582). Mais il n'est pris qu'« en
    application de l'article L. 25 bis » que récrit l'article 43 de la loi
    n° 2010-1330, et cet article « entre en vigueur le 1er juillet 2011 et est
    applicable aux demandes de pension déposées à compter de cette date »
    (article 118, III) : jusque-là, l'État ouvrait les portes de la rédaction
    du 19 décembre 2008 de L. 25 bis (LEGIARTI000019959540), « à cinquante-neuf
    ans » à qui avait débuté avant dix-sept ans, sur la durée de l'année de ses
    soixante ans majorée de huit trimestres, et la CNRACL celles de l'article 57
    de la loi n° 2004-1370, que le même article 43 abroge. Le fonctionnaire né
    en mai 1952, entré à quinze ans et neuf mois, 172 trimestres cotisés et
    d'assurance pour les 164 de 2012, part à cinquante-neuf ans en juin 2011 ;
    D. 16-1, III, 3°, ne lui ouvrirait que cinquante-neuf ans et quatre mois.
    Dans les deux régimes et les deux moteurs."""
    actuel = simulateur.scenario_actuel
    construites = [_entre_tot(1952, 5, 15.75, 59.0, affiliation=affiliation)
                   for affiliation in ("fonctionnaire_etat",
                                       "fonctionnaire_territorial_hospitalier")]
    for construite in construites:
        carriere = Carriere.depuis_chronologie(construite, simulateur.macro)
        resultat = actuel.calculer(carriere)
        assert str(carriere.date_liquidation) == "juin 2011"
        assert _trimestres_cotises(carriere) == 172
        # La durée d'assurance annoncée se compte au jour (L. 14, I) : de
        # février 1968 à mai 2011, 520 mois, 173 trimestres et un mois ; les
        # années civiles n'en comptaient que 172.
        assert resultat.trimestres_valides == 173
        assert sorted(porte[2] for porte in actuel.carriere_longue._portes(carriere, True)) == [
            56.0, 58.0, 59.0]
        assert ouvrir.age_ouverture_droit(actuel, carriere) == pytest.approx(59.0)
    assert _motifs_d_ouverture_en_deux_moteurs(simulateur, construites) == [
        "carriere_longue", "carriere_longue"]


def test_des_juillet_2011_la_date_d_effet_decide_quelle_que_soit_la_demande(simulateur):
    """L'article 118, III, de la loi n° 2010-1330 parle des demandes déposées à
    compter du 1er juillet 2011. Le SRE l'a lu autrement, le 7 avril 2011 : la
    réforme vaut pour toute demande qui prend effet à compter de cette date,
    « quelle que soit la date de dépôt de cette demande » (actualité de
    pensions.bercy.gouv.fr, lue à l'archive du web) ; le décret n° 2010-1740
    dit de même, pour la CNRACL, « pensions liquidées à compter du 1er juillet
    2011 ». Le né en juin 1952, entré à quinze ans et neuf mois, qui aurait
    demandé en juin sa pension de juillet 2011, n'a donc plus la porte de
    cinquante-neuf ans de l'ancien L. 25 bis : D. 16-1, III, 3°, lui ouvre
    cinquante-neuf ans et quatre mois. Le modèle, qui n'a pas de date de
    demande, n'a pas à en présumer une. Dans les deux régimes."""
    actuel = simulateur.scenario_actuel
    for affiliation in ("fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"):
        construite = _entre_tot(1952, 6, 15.75, 59.0, affiliation=affiliation)
        carriere = Carriere.depuis_chronologie(construite, simulateur.macro)
        assert str(carriere.date_liquidation) == "juillet 2011"
        assert ouvrir.age_ouverture_droit(actuel, carriere) == pytest.approx(59 + 4 / 12)


# --- Les périodes que le droit RÉPUTE cotisées (D. 351-1-2) ----------------

def _carriere_hachee(simulateur, interruptions: dict[int, str],
                     annee_naissance: int = 1965, age_liquidation: float = 60.0) -> Carriere:
    """Un ouvrier entré à seize ans et demi, qui liquide à soixante ans.

    Sans interruption, la carrière longue lui est ouverte : c'est l'étalon
    dont chaque motif s'écarte.
    """
    return Carriere.depuis_parcours(
        annee_naissance=annee_naissance,
        sexe="H",
        metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=16.5,
                        niveau_salaire=0.8)],
        age_liquidation=age_liquidation,
        macro=simulateur.macro,
        interruptions=interruptions,
    )


def _cotises(simulateur, interruptions: dict[int, str], annee_naissance: int = 1965,
             age_liquidation: float = 60.0) -> tuple[int, int]:
    """Durée réellement cotisée, puis celle que la carrière longue oppose."""
    carriere = _carriere_hachee(simulateur, interruptions, annee_naissance, age_liquidation)
    cotises = _trimestres_cotises(carriere)
    dispositif = simulateur.scenario_actuel.carriere_longue
    return cotises, dispositif.cotises_reputes(carriere, cotises, 0)


def test_la_maternite_est_reputee_cotisee_sans_limite(simulateur):
    """Le 4° du I de D. 351-1-2 ne lui oppose aucun plafond.

    Il vise « les périodes comptées comme périodes d'assurance en application
    du 2° de l'article R. 351-12 » — l'indemnisation de la maternité — et,
    seul de la liste, sans « dans la limite de ».
    """
    cotises, opposes = _cotises(
        simulateur, {annee: "maternite" for annee in range(1990, 1993)})
    assert opposes - cotises == 12, "trois années pleines, aucune écrêtée"


def test_le_chomage_indemnise_est_reputte_cotise_dans_la_limite_de_quatre(simulateur):
    """Le 3° du I plafonne à quatre trimestres, sur toute la carrière.

    La limite se compte « auprès de l'ensemble des régimes obligatoires » et
    pour toute la vie, non année par année : trois ans de chômage n'en ouvrent
    pas plus qu'un.
    """
    _, un_an = _cotises(simulateur, {1990: "chomage_indemnise"})
    cotises_trois, trois_ans = _cotises(
        simulateur, {annee: "chomage_indemnise" for annee in range(1990, 1993)})
    assert trois_ans - cotises_trois == 4
    assert un_an - trois_ans == 8, (
        "le plafond est atteint dès la première année ; les deux suivantes "
        "ne coûtent que leurs trimestres cotisés"
    )


def test_le_chomage_NON_indemnise_n_est_jamais_repute_cotise(simulateur):
    """Le 3° ne cite que les b et c du 4° de R. 351-12, jamais le d.

    Le d est le chômage involontaire NON indemnisé : il valide des trimestres
    d'assurance, il n'en répute aucun cotisé. C'est le contrôle qui empêche
    d'élargir la liste au-delà de ce qu'elle dit.
    """
    cotises, opposes = _cotises(
        simulateur,
        {annee: "chomage_non_indemnise" for annee in range(1990, 1993)})
    assert opposes == cotises


def test_maladie_et_accident_du_travail_partagent_la_meme_enveloppe(simulateur):
    """Le 2° du I vise l'INCAPACITÉ TEMPORAIRE, non l'un ou l'autre motif.

    Il renvoie aux 1° et 5° de R. 351-12 — indemnités journalières de maladie,
    et celles de l'accident du travail — « dans la limite de quatre
    trimestres », une seule fois pour les deux. Les traiter séparément en
    aurait rendu huit.
    """
    cotises, opposes = _cotises(simulateur, {
        1990: "maladie", 1991: "maladie",
        1992: "accident_travail", 1993: "accident_travail",
    })
    assert opposes - cotises == 4


def test_l_invalidite_s_arrete_a_deux_trimestres(simulateur):
    """Le 5° du I : « dans la limite de deux trimestres », et c'est la seule.

    Le 3° de R. 351-12 compte un trimestre par échéance d'arrérages ; le
    décret n'en répute cotisés que deux.
    """
    cotises, opposes = _cotises(
        simulateur, {annee: "invalidite" for annee in range(1990, 1993)})
    assert opposes - cotises == 2


def test_une_annee_de_chomage_rouvre_la_carriere_longue(simulateur):
    """Ce que la correction change pour l'assuré, et non pour le compte.

    Le modèle ne comptait que les trimestres réellement cotisés : une seule
    année de chômage suffisait à fermer un départ que le droit ouvre.
    """
    actuel = simulateur.scenario_actuel
    interrompue = _carriere_hachee(simulateur, {1990: "chomage_indemnise"})
    assert actuel.calculer(interrompue).motif_ouverture == "carriere_longue"


# Chaque rédaction de D. 351-1-2, à une date d'effet qu'elle régit : le modèle
# lisait celle du 1er janvier 2026 à toute date. Les dates d'application sont
# celles des décrets — n° 2003-1036, « pensions prenant effet postérieurement
# au 31-12-2003 » ; n° 2012-847, article 14, au 1er novembre 2012 ; n° 2014-350,
# article 5, au 1er avril 2014 ; n° 2023-436, article 9, au 1er septembre 2023 —
# et les circulaires Cnav 2003-46, 2012-60, 2014-26 et 2023-14 les appliquent.
# Une liquidation à soixante ans prend effet en février.
_REPUTES_SELON_LA_REDACTION = [
    # LEGIARTI000006736522 (février 2009) : le service national, quatre
    # trimestres ; l'incapacité temporaire — maladie, maternité, accident du
    # travail —, quatre pour toutes ensemble ; ni chômage, ni invalidité, ni
    # assurance des parents au foyer.
    ("2009-chomage", 1950, 59.0, {1980: "chomage_indemnise"}, 0),
    ("2009-invalidite", 1950, 59.0, {1980: "invalidite"}, 0),
    ("2009-avpf", 1950, 59.0, {1980: "education_enfant"}, 0),
    ("2009-service", 1950, 59.0, {1980: "service_militaire"}, 4),
    ("2009-maladie-et-maternite", 1950, 59.0, {1980: "maladie", 1981: "maternite"}, 4),
    # LEGIARTI000026139944 (février 2013) : deux trimestres de chômage
    # indemnisé ; six de maladie, de maternité et d'accident du travail, dont
    # quatre au plus de maladie et d'accident du travail.
    ("2013-chomage", 1953, 60.0, {1980: "chomage_indemnise", 1981: "chomage_indemnise"}, 2),
    ("2013-maladie-puis-maternite", 1953, 60.0,
     {1980: "maladie", 1981: "maladie", 1982: "maternite"}, 6),
    ("2013-maternite-puis-incapacite", 1953, 60.0,
     {1980: "maternite", 1981: "maladie", 1982: "accident_travail"}, 6),
    ("2013-maternite", 1953, 60.0, {1980: "maternite", 1981: "maternite"}, 6),
    ("2013-invalidite", 1953, 60.0, {1980: "invalidite"}, 0),
    # LEGIARTI000028751938 (février 2015) : quatre de chômage, la maternité
    # sans limite, deux d'invalidité ; pas encore l'AVPF.
    ("2015-chomage", 1955, 60.0, {annee: "chomage_indemnise" for annee in range(1980, 1983)}, 4),
    ("2015-maternite", 1955, 60.0, {annee: "maternite" for annee in range(1980, 1983)}, 12),
    ("2015-invalidite", 1955, 60.0, {annee: "invalidite" for annee in range(1980, 1983)}, 2),
    ("2015-avpf", 1955, 60.0, {1980: "education_enfant"}, 0),
    # LEGIARTI000047634564 (février 2024) : l'AVPF, quatre trimestres.
    ("2024-avpf", 1964, 60.0, {1990: "education_enfant", 1991: "education_enfant"}, 4),
]


@pytest.mark.parametrize("annee_naissance, age, interruptions, reputes",
                         [cas[1:] for cas in _REPUTES_SELON_LA_REDACTION],
                         ids=[cas[0] for cas in _REPUTES_SELON_LA_REDACTION])
def test_les_periodes_reputees_cotisees_sont_celles_de_la_redaction_a_la_date_d_effet(
        simulateur, annee_naissance, age, interruptions, reputes):
    """D. 351-1-2 a eu quatre rédactions qui changent ce que la carrière
    longue répute cotisé, chacune pour les pensions prenant effet à compter de
    sa date. Le nombre réputé ne dépend pas de l'ordre des périodes : la
    circulaire 2012-60 retient d'abord la maladie et l'accident du travail,
    puis complète par la maternité, jusqu'à six."""
    cotises, opposes = _cotises(simulateur, interruptions, annee_naissance, age)
    assert opposes - cotises == reputes


def test_avant_novembre_2012_le_chomage_ne_rouvrait_pas_la_carriere_longue(simulateur):
    """Ce que la date change pour l'assuré. Né en 1950, entré à seize ans et
    demi, en juillet 1966, dont le salaire lui valide les quatre trimestres de
    l'année (R. 351-9), trois années de chômage indemnisé : 160 trimestres
    cotisés à cinquante-neuf ans, en février 2009 (43 années de 1966 à 2008,
    moins trois), quand la rédaction de 2003 ne répute pas le chômage cotisé.
    La porte reste fermée : il lui faut cotiser les deux trimestres qui lui
    manquent pour les 162 requis, et le droit ne lui propose que cinquante-neuf
    ans et demi. Trois années de maladie à la place, réputées cotisées dans
    leur limite de quatre trimestres, lui ouvrent cinquante-neuf ans. Le
    modèle comptait au chômeur les quatre trimestres de la rédaction de 2026,
    et le faisait partir à cinquante-neuf ans."""
    actuel = simulateur.scenario_actuel
    chomeur, malade = (
        _carriere_hachee(simulateur, {annee: motif for annee in range(1980, 1983)},
                         annee_naissance=1950, age_liquidation=59.0)
        for motif in ("chomage_indemnise", "maladie"))
    assert actuel.calculer(malade).motif_ouverture == "carriere_longue"
    assert actuel.calculer(chomeur).motif_ouverture == "non_ouverte"
    assert _trimestres_cotises(chomeur) == 160
    # Deux trimestres manquent, une année de cotisation en rend quatre.
    assert ouvrir.age_ouverture_droit(actuel, chomeur) == pytest.approx(59.5)


def test_le_portage_lit_la_redaction_a_la_date_d_effet(simulateur):
    """Les mêmes trimestres réputés cotisés dans les deux moteurs, rédaction
    par rédaction, et le même départ fermé au chômeur de 2009 : le JavaScript
    lit la fiche datée que le paquet porte. Sans node, le Python seul."""
    import json
    import shutil
    import subprocess

    from retraite_notionnelle import chronologie

    cas = [(naissance, age, interruptions)
           for _, naissance, age, interruptions, _ in _REPUTES_SELON_LA_REDACTION]
    cas += [(1950, 59.0, {annee: motif for annee in range(1980, 1983)})
            for motif in ("chomage_indemnise", "maladie")]
    construites = [chronologie.completer(chronologie.du_parcours(
        annee_naissance=naissance, sexe="H", age_liquidation=age,
        metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=16.5,
                        niveau_salaire=0.8)],
        interruptions=interruptions)) for naissance, age, interruptions in cas]
    attendus = [[reputes, None] for *_, reputes in _REPUTES_SELON_LA_REDACTION]
    attendus += [[0, "non_ouverte"], [4, "carriere_longue"]]

    actuel = simulateur.scenario_actuel
    rendus = []
    for rang, construite in enumerate(construites):
        carriere = Carriere.depuis_chronologie(construite, simulateur.macro)
        cotises = _trimestres_cotises(carriere)
        rendus.append([actuel.carriere_longue.cotises_reputes(carriere, cotises, 0) - cotises,
                       actuel.calculer(carriere).motif_ouverture
                       if attendus[rang][1] is not None else None])
    assert rendus == attendus
    if shutil.which("node") is None:
        return
    script = """
import { readFileSync } from "node:fs";
import { Carriere } from "./moteur/js/carriere.js";
import { Contexte } from "./moteur/js/contexte.js";
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const simulateur = contexte.simulateur();
const actuel = simulateur.scenarioActuel;
const [construites, ouvertures] = JSON.parse(process.argv[1]);
process.stdout.write(JSON.stringify(construites.map((construite, rang) => {
  const carriere = Carriere.depuisChronologie(construite, simulateur.macro);
  const cotises = carriere.lignes.filter((ligne) => ligne.cotise)
    .reduce((somme, ligne) => somme + carriere.trimestresRetenus(ligne), 0);
  return [actuel.carriereLongue.cotisesReputes(carriere, cotises, 0) - cotises,
    ouvertures[rang] ? actuel.calculer(carriere).motif_ouverture : null];
})));
"""
    ouvertures = [attendu[1] is not None for attendu in attendus]
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", script, json.dumps([construites, ouvertures])],
        cwd=RACINE_TEMOINS.parent.parent, capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    assert json.loads(execution.stdout) == attendus


# --- La durée requise des emplois classés (XXIV, B de la loi de 2023) ------

def _actif(simulateur, naissance: int, affiliation: str, age: float) -> tuple[int, float]:
    """Durée requise opposée à un emploi classé, et pension servie."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance,
        sexe="H",
        metiers=[Metier(affiliation=affiliation, age_debut=22.0,
                        niveau_salaire=1.0)],
        age_liquidation=age,
        macro=simulateur.macro,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return resultat.trimestres_requis, resultat.pension_annuelle


def test_la_categorie_active_n_a_pas_la_duree_de_sa_generation(simulateur):
    """« Par dérogation à l'article L. 13 » — et le modèle l'ignorait.

    Le XXIV, B de l'article 10 de la loi du 14 avril 2023 donne aux emplois
    classés leur propre calendrier : 169 trimestres des nés entre le
    1er septembre 1966 et le 31 décembre 1967, 170 jusqu'au 31 mars 1970, 171
    jusqu'à la fin de 1970, 172 à compter de 1971. La table des sédentaires en
    oppose 172 dès la génération 1966 : trois trimestres de trop à un actif né
    en 1967.
    """
    assert _actif(simulateur, 1967, "fonctionnaire_etat_actif", 60.0)[0] == 169
    assert _actif(simulateur, 1969, "fonctionnaire_etat_actif", 60.0)[0] == 170
    assert _actif(simulateur, 1971, "fonctionnaire_etat_actif", 60.0)[0] == 172


def test_la_super_active_suit_les_memes_marches_cinq_ans_plus_tard(simulateur):
    """Le 2° du B décale tout de cinq générations, et rien d'autre."""
    assert _actif(simulateur, 1972, "fonctionnaire_etat_super_actif", 55.0)[0] == 169
    assert _actif(simulateur, 1974, "fonctionnaire_etat_super_actif", 55.0)[0] == 170
    assert _actif(simulateur, 1976, "fonctionnaire_etat_super_actif", 55.0)[0] == 172


def test_avant_la_reforme_l_emploi_classe_garde_l_ancienne_table(simulateur):
    """« Celle applicable avant l'entrée en vigueur du présent XXIV ».

    C'est le III de l'article L. 13 du code des pensions dans sa version du
    22 janvier 2014 : pour qui peut liquider avant soixante ans, « celle exigée
    des fonctionnaires atteignant cet âge l'année à compter de laquelle la
    liquidation peut intervenir ». Un actif né en 1962 ouvre son droit à
    cinquante-sept ans, en 2019 : il doit les 167 trimestres de la génération
    1959, non les 168 que L. 161-17-3 donnait à la sienne ; né en 1965, les 168
    de la génération 1962 — ce que le tableau n° 20 de la Cour des comptes
    publie. La lecture du 22 septembre 2026 s'était arrêtée à L. 161-17-3.
    """
    assert _actif(simulateur, 1962, "fonctionnaire_etat_actif", 60.0)[0] == 167
    assert _actif(simulateur, 1965, "fonctionnaire_etat_actif", 60.0)[0] == 168


def test_le_sedentaire_garde_la_duree_de_sa_generation(simulateur):
    """La dérogation ne déborde pas : elle tient au CLASSEMENT.

    Un fonctionnaire non classé né la même année que l'actif se voit opposer
    la durée de sa génération, et c'est le droit.
    """
    assert _actif(simulateur, 1967, "fonctionnaire_etat", 64.0)[0] == 172
    assert _actif(simulateur, 1962, "fonctionnaire_etat", 64.0)[0] == 169


def test_la_derogation_suppose_la_duree_de_services_classes(simulateur):
    """Dix-sept ans de services classés, ou rien de tout cela.

    L'article L. 24 ouvre l'âge anticipé « à la condition que le fonctionnaire
    puisse se prévaloir, au total, d'au moins dix-sept ans de services […] dits
    services actifs ». La durée requise suit la même porte : qui n'a pas la
    durée de services reste au droit commun, durée de sa génération comprise.
    """
    carriere = Carriere.depuis_parcours(
        annee_naissance=1967,
        sexe="H",
        metiers=[
            Metier(affiliation="fonctionnaire_etat", age_debut=22.0,
                   niveau_salaire=1.0),
            Metier(affiliation="fonctionnaire_etat_actif", age_debut=55.0,
                   niveau_salaire=1.0),
        ],
        age_liquidation=64.0,
        macro=simulateur.macro,
    )
    assert simulateur.scenario_actuel.calculer(carriere).trimestres_requis == 172


# -- l'inversion : de la pension au revenu -----------------------------------


#: Les statuts sur lesquels la croissance de la pension est balayée. Un de
#: chaque famille, parce que c'est la famille qui décide des plafonds de
#: tranche et donc de la forme de la courbe : le privé non cadre plafonne à
#: trois fois le plafond de la Sécurité sociale, le cadre à huit, le
#: fonctionnaire n'a pas de tranche du tout, l'indépendant a les siennes.
STATUTS_BALAYES = (
    "salarie_prive_non_cadre",
    "salarie_prive_cadre",
    "fonctionnaire_etat",
    "artisan",
    "profession_liberale",
)


#: Les niveaux, en multiples du salaire moyen, sur lesquels la croissance de
#: la pension se balaie : trente, de 0,1 à 10, les bornes de l'inversion.
NIVEAUX_BALAYAGE = tuple(round(0.1 + rang * (10.0 - 0.1) / 29, 4) for rang in range(30))


@pytest.mark.parametrize("affiliation", STATUTS_BALAYES)
def test_la_pension_ne_decroit_jamais_quand_le_revenu_monte(simulateur, affiliation):
    """L'hypothèse sur laquelle toute l'inversion repose, vérifiée.

    ``niveauPourPension`` (``moteur/js/simulateur.js``, éprouvé par
    ``tests/js/inversion.test.js``) cherche par dichotomie le plus petit niveau dont la
    pension atteint une cible : le résultat n'a de sens que si la pension est
    CROISSANTE en ce niveau. C'est ce que le droit assure — cotiser plus n'a
    jamais acquis moins —, mais rien dans le code ne l'impose, et une règle
    ajoutée un jour pourrait le démentir sans qu'aucun autre test ne bronche :
    la dichotomie rendrait alors un revenu qui n'est pas celui du lecteur, sans
    rien signaler.

    Le balayage est GROSSIER À DESSEIN — trente points par statut — : il ne
    cherche pas à mesurer la courbe mais à attraper une inversion, et une
    inversion franche se voit à cette maille.
    """
    precedente = -1.0
    for niveau in NIVEAUX_BALAYAGE:
        carriere = simulateur.carriere_simple(
            annee_naissance=1960, sexe="H", affiliation=affiliation,
            age_debut=21, age_liquidation=64, niveau_salaire=niveau,
        )
        pension = simulateur.scenario_actuel.calculer(carriere).pension_annuelle
        assert pension >= precedente - 1e-6, (
            f"{affiliation} : la pension décroît entre le niveau précédent et "
            f"{niveau} — {precedente:.2f} puis {pension:.2f}"
        )
        precedente = pension


def test_les_ages_des_marins_suivent_la_duree_de_leurs_services(simulateur):
    """Trois pensions, trois âges, et c'est la durée de services qui choisit.

    Vingt-cinq ans de services ouvrent la pension d'ancienneté à cinquante ans
    (R. 2 du code des pensions de retraite des marins) ; quinze, la
    proportionnelle à cinquante-cinq (R. 3) ; moins de quinze, une pension
    SPÉCIALE qui suit l'entrée en jouissance d'une autre pension de base, sans
    autre pension à soixante ans (L. 5552-12 du code des transports, R. 5).
    Le plafond de vingt-cinq annuités avant cinquante-cinq ans est levé à
    cinquante-deux ans et demi pour trente-sept annuités et demie (R. 13 b).
    Les cinq règles ont été lues le 22 septembre 2026 dans l'index LEGI et sur
    les pages de l'ENIM.
    """
    from retraite_notionnelle.types_du_pont.carriere import Metier

    scenario = simulateur.scenario_actuel

    def marin(age_debut, age, naissance=1966):
        return simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="marin",
            age_debut=age_debut, age_liquidation=age, niveau_salaire=1.0,
            profil_carriere="plat")

    # Vingt-cinq ans de mer : l'ancienneté s'ouvre à cinquante ans, pas avant.
    assert scenario.calculer(marin(25, 50)).liquidation_ouverte
    assert not scenario.calculer(marin(25.25, 50)).liquidation_ouverte
    # Vingt ans : la proportionnelle attend cinquante-cinq ans.
    assert ouvrir.age_ouverture_droit(scenario, marin(30, 50)) == 55
    # Dix ans et aucune autre pension : soixante ans.
    assert not scenario.calculer(marin(49.75, 59.75)).liquidation_ouverte
    assert scenario.calculer(marin(50, 60)).liquidation_ouverte
    # Dix ans de mer puis le privé : la spéciale suit la pension du régime
    # général, et le polypensionné ne liquide plus à cinquante-cinq ans.
    poly = simulateur.carriere_parcours(
        annee_naissance=1966, sexe="H", age_liquidation=55,
        metiers=[Metier("marin", 20, 1.0), Metier("salarie_prive_non_cadre", 30, 1.0)])
    assert ouvrir.age_ouverture_droit(scenario, poly) > 60
    assert not scenario.calculer(poly).liquidation_ouverte

    # Le plafond de vingt-cinq annuités, et sa levée à cinquante-deux ans et
    # demi pour trente-sept annuités et demie.
    plafonne = scenario.calculer(marin(15.25, 52.5, naissance=1970))
    leve = scenario.calculer(marin(15, 52.5, naissance=1970))
    assert "100/150" in plafonne.pensions_par_regime[0].detail
    assert "150/150" in leve.pensions_par_regime[0].detail


def test_le_marin_est_bonifie_des_deux_enfants(simulateur):
    """R. 14 : « 5 % de son montant pour deux enfants, 10 % pour trois enfants
    et 15 % au-delà ». Le seul barème du catalogue qui commence à deux, et le
    salarié du privé père de deux enfants n'en reçoit toujours rien."""
    scenario = simulateur.scenario_actuel

    def taux(affiliation, enfants):
        resultat = scenario.calculer(simulateur.carriere_simple(
            annee_naissance=1966, sexe="H", affiliation=affiliation,
            age_debut=25, age_liquidation=60 if affiliation == "marin" else 64,
            niveau_salaire=1.0, nombre_enfants=enfants))
        majoration = sum(a.montant for a in resultat.avantages_appliques
                         if a.code == "majoration_enfants")
        return majoration / sum(p.montant for p in resultat.pensions_par_regime)

    assert taux("marin", 1) == 0
    assert taux("marin", 2) == pytest.approx(0.05)
    assert taux("marin", 3) == pytest.approx(0.10)
    assert taux("marin", 5) == pytest.approx(0.15)
    assert taux("salarie_prive_non_cadre", 2) == 0


# -- action 89 : la minoration des trois régimes de l'IRCEC -------------------


def test_l_ircec_compte_des_annees_et_non_des_trimestres(simulateur):
    """Règlement du RAAP, art. 27 b : « 2,5 % par année pour chacune des deux
    premières années manquantes ; 5 % par année manquante supplémentaire » —
    et, « si cela est plus favorable à l'adhérent », les coefficients du
    régime de base. À soixante-deux ans, cinq années manquent jusqu'à
    soixante-sept : 20 %, là où la décote du régime de base en retire 25.
    Une année entamée compte entière, comme dans l'annexe de l'arrêté du
    21 novembre 2013 : deux ans et demi d'anticipation en valent trois, 10 %
    — mais à quatre trimestres de la durée, le régime de base n'en retire que
    5, et c'est lui qui est servi. À un trimestre de l'âge, 1,25 % contre
    2,5 % : le régime de base encore.
    """
    scenario = simulateur.scenario_actuel
    periode = _periode(simulateur, "ircec_raap", 2026)
    assert periode.abattement_points == "ircec"
    carriere = simulateur.carriere_simple(
        annee_naissance=1960, sexe="F", affiliation="artiste_auteur",
        age_debut=30, age_liquidation=62,
    )
    assert ouvrir.age_taux_plein(scenario, periode, carriere) == pytest.approx(67.0)
    assert liquider.abattement_points(scenario,
        periode, carriere, 140, 172, 62.0, 2022) == pytest.approx(0.80)
    assert liquider.abattement_points(scenario,
        periode, carriere, 168, 172, 64.5, 2024) == pytest.approx(0.95)
    assert liquider.abattement_points(scenario,
        periode, carriere, 100, 172, 64.5, 2024) == pytest.approx(0.90)
    assert liquider.abattement_points(scenario,
        periode, carriere, 100, 172, 66.75, 2026) == pytest.approx(0.9875)
    # La durée réunie ouvre le taux plein dès l'âge légal.
    assert liquider.abattement_points(scenario,
        periode, carriere, 172, 172, 62.0, 2022) == pytest.approx(1.0)


def test_le_racl_n_a_rejoint_les_deux_autres_qu_en_2025(simulateur):
    """De 2014 à 2024, le RACL minorait de « 5 % par année manquante », sans
    renvoi au régime de base, et seul l'âge ouvrait le taux plein : une
    compositrice partie à soixante-deux ans avec toute sa durée perdait le
    quart de sa pension. L'arrêté du 13 mai 2025 l'aligne sur le RAAP et le
    RACD. Avant 2014, le coefficient actuel de l'annexe de 2013, par l'âge
    seul (`tests/test_ircec_auteurs.py`).
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1960, sexe="F", affiliation="artiste_auteur",
        age_debut=20, age_liquidation=62,
    )
    ancien = _periode(simulateur, "ircec_racl", 2020)
    assert ancien.abattement_points == "ircec_age_seul"
    assert liquider.abattement_points(scenario,
        ancien, carriere, 180, 172, 62.0, 2022) == pytest.approx(0.75)
    assert liquider.abattement_points(scenario,
        ancien, carriere, 180, 172, 64.5, 2024) == pytest.approx(0.85)

    # La fiche liquide sous l'arrêté du 13 mai 2025 depuis le 16 mai 2025.
    nouveau = simulateur.catalogue["ircec_racl"].a_la_date("2025-05-16")
    assert nouveau.abattement_points == "ircec"
    assert liquider.abattement_points(scenario,
        nouveau, carriere, 180, 172, 62.0, 2022) == pytest.approx(1.0)

    avant_2014 = _periode(simulateur, "ircec_racd", 2010)
    assert avant_2014.abattement_points == "ircec_avant_2014"
    assert _periode(simulateur, "ircec_racd", 2014).abattement_points == "ircec"


# -- action 89 : les barèmes annuels de la CNBF ------------------------------


def test_les_avocats_cotisent_au_bareme_de_leur_annee(simulateur):
    """Le taux de première tranche du complémentaire, classe C1, a doublé en
    dix ans : 3,20 % en 2016, 5,00 % en 2024, 7,00 % en 2026. La fiche portait
    la grille de 2026 depuis 2019. Chaque année a désormais la sienne, avec les
    bornes en euros de son barème — 41 674 € jusqu'en 2020, 42 507 € ensuite.
    La base porte, elle, la pension forfaitaire de l'année : 16 664 € en 2017,
    19 154 € en 2026.
    """
    def premiere_tranche(annee):
        periodes = [p for p in simulateur.catalogue["cnbf_complementaire"].de_l_annee(annee)
                    if p.borne_basse_euros == 0]
        assert len(periodes) == 1, annee
        return periodes[0]

    assert premiere_tranche(2016).taux_cotisation_retraite == pytest.approx(0.032)
    assert premiere_tranche(2019).taux_cotisation_retraite == pytest.approx(0.038)
    assert premiere_tranche(2024).taux_cotisation_retraite == pytest.approx(0.050)
    assert premiere_tranche(2026).taux_cotisation_retraite == pytest.approx(0.070)
    assert premiere_tranche(2020).borne_haute_euros == 41674
    assert premiere_tranche(2021).borne_haute_euros == 42507
    taux = [premiere_tranche(a).taux_cotisation_retraite for a in range(2016, 2027)]
    assert taux == sorted(taux)

    base = simulateur.catalogue["cnbf"]
    assert base.a_la_date("2017-01-01").pension_forfaitaire_annuelle == 16664
    assert base.a_la_date("2017-01-01").pension_forfaitaire_annee == 2017
    assert base.a_la_date("2026-01-01").pension_forfaitaire_annuelle == 19154
    assert base.de_l_annee(2020)[0].cotisation_forfaitaire_euros == 1190


# -- action 89 : la décote des navigants de l'aviation civile -----------------


def test_la_crpn_decote_par_la_duree_seule_jusqu_a_soixante_ans(simulateur):
    """R. 6527-22 du code des transports : « une décote égale à 5 % par annuité
    manquante » sous trente annuités, sans condition d'âge depuis 2022 ; et
    R. 6527-23 : aucune décote à partir de l'âge du premier alinéa de
    L. 6521-4, soixante ans — non soixante-cinq, comme la fiche le portait.
    Un navigant de cinquante-sept ans avec vingt-cinq annuités perd vingt
    trimestres, 25 % ; le plus petit des deux manques ne lui en retirait que
    douze. À soixante ans, plus rien. Né en 1971, il n'a pas le dispositif
    transitoire du test suivant.
    """
    scenario = simulateur.scenario_actuel
    carriere = simulateur.carriere_simple(
        annee_naissance=1971, sexe="H", affiliation="personnel_navigant",
        age_debut=32, age_liquidation=57,
    )
    for code in ("crpnpac", "crpnpac_tranche_2"):
        recente = _periode(simulateur, code, 2026)
        assert recente.decote_par_la_duree_seule
        assert recente.age_taux_plein == pytest.approx(60.0)
        # 21,30 % appelé à 111 %, chaque part arrondie au centième comme la
        # caisse le fait : 8,51 % et 15,13 % (notice des cotisations 2026).
        assert recente.taux_cotisation_retraite == pytest.approx(0.0851 + 0.1513, abs=1e-5)
        assert liquider.trimestres_de_decote(scenario,
            recente, carriere, 100, 120, 57.0, 60.0) == pytest.approx(20.0)
        assert liquider.trimestres_de_decote(scenario,
            recente, carriere, 100, 120, 60.0, 60.0) == 0.0
        avant = _periode(simulateur, code, 2018)
        assert not avant.decote_par_la_duree_seule
        assert avant.age_taux_plein == pytest.approx(60.0)


def test_la_crpn_abaisse_la_cible_des_nes_avant_1971_partis_a_55_ans(simulateur):
    """Décret n° 2011-1500, article 26, III, depuis le 1er janvier 2022 :
    « pour les personnes nées avant le 1er janvier 1971, lorsque la
    liquidation est effectuée à compter de l'âge de cinquante-cinq ans », le
    taux plein demande 21 annuités jusqu'à la génération 1962, puis une de
    plus par génération, 29 pour 1970. La table `crpn_2022` les retranche de
    la cible de la décote, la proratisation gardant ses trente annuités.
    Né en 1965 et parti en 2022 à cinquante-sept ans avec vingt-cinq
    annuités, le navigant n'a plus de décote ; né en 1970, il en a seize
    trimestres au lieu de vingt ; né en 1963 et parti à cinquante-neuf ans
    avec vingt annuités, huit ; parti à cinquante-quatre ans, il compte
    encore sur trente annuités.
    """
    scenario = simulateur.scenario_actuel
    # (naissance, âge, trimestres) : trimestres de décote attendus.
    attendus = {(1965, 57, 100): 0.0, (1970, 57, 100): 16.0,
                (1963, 59, 80): 8.0, (1968, 54, 100): 20.0}
    for code in ("crpnpac", "crpnpac_tranche_2"):
        for (naissance, age, trimestres), attendu in attendus.items():
            carriere = simulateur.carriere_simple(
                annee_naissance=naissance, sexe="H",
                affiliation="personnel_navigant",
                age_debut=age - trimestres // 4, age_liquidation=age,
            )
            periode = _periode(simulateur, code, naissance + age)
            assert periode.duree_requise_table == ("crpn_2022",)
            assert liquider.trimestres_de_decote(scenario, periode, carriere,
                trimestres, 120, float(age), 60.0) == pytest.approx(attendu), (
                code, naissance, age)
        # Trente annuités, quatre-vingt-quatre trimestres de cible : la
        # proratisation, elle, ne bouge pas.
        assert liquider.retranche_decote(scenario, _periode(
            simulateur, code, 2022), simulateur.carriere_simple(
                annee_naissance=1962, sexe="H",
                affiliation="personnel_navigant",
                age_debut=35, age_liquidation=60)) == 36


def test_la_comedie_francaise_lit_l_age_et_la_duree_de_son_decret(simulateur):
    """Décret n° 68-960 : l'âge de soixante-deux ans de l'article 6 ne vaut
    qu'à compter de la génération 1962, abaissé à soixante ans avant 1957 et
    relevé de quatre mois par génération entre les deux (article 51, I, A) ;
    la décote s'annule cinq ans au-dessus (article 12, II, 1°). La durée se
    lit au calendrier de 2008, à la date où les conditions sont réunies,
    puis, à compter du 1er juillet 2019, à la génération (article 12, V) ;
    pour les pensions de 2017 et après, c'est celle en vigueur quand
    l'assurée atteint soixante ans (article 12, VI) : 165 trimestres, et non
    166, à la sociétaire née en janvier 1958, qui les a en janvier 2018 et
    dont le droit s'ouvre en septembre, après la marche de juillet.
    La fiche donnait soixante-deux ans à tous dès 2012 et lisait la table
    commune de la durée.
    """
    scenario = simulateur.scenario_actuel
    # (naissance, âge de départ) : âge d'ouverture, de référence, durée.
    attendus = {(1955, 60.0): (60.0, 65.0, 162),
                (1958, 61.0): (60.0 + 8 / 12, 65.0 + 8 / 12, 165),
                (1961, 62.0): (61.0 + 8 / 12, 66.0 + 8 / 12, 168),
                (1975, 62.0): (62.0, 67.0, 172)}
    for (naissance, age), (ouverture, reference, duree) in attendus.items():
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="F",
            affiliation="personnel_comedie_francaise",
            age_debut=22, age_liquidation=age,
        )
        periode = _periode(simulateur, "comedie_francaise",
                           carriere.annee_liquidation)
        assert ouvrir.age_ouverture(scenario, periode, carriere) == (
            pytest.approx(ouverture, abs=1e-4)), naissance
        assert ouvrir.age_taux_plein(scenario, periode, carriere) == (
            pytest.approx(reference, abs=1e-4)), naissance
        assert ouvrir.duree_requise(scenario, periode, carriere)[0] == duree, (
            naissance)


def test_les_deputes_lisent_l_age_a_la_generation_et_la_duree_a_l_ouverture(
        simulateur):
    """Règlement de la Caisse de pensions des députés : l'âge d'ouverture
    suit la génération (article 8) et le nombre maximal d'annuités se lit
    « à l'âge d'ouverture de leur droit à pension » (article 21 ter, 2), et
    non à l'année de la liquidation. Un député né en 1953, dont le droit
    s'ouvre à soixante et un ans et deux mois en 2014, doit 41,25 annuités
    même s'il part en 2018, quand la fiche lui en opposait 41,75 ; né en
    1964, la suspension de 2026 lui garde soixante-deux ans et neuf mois.
    """
    scenario = simulateur.scenario_actuel
    # (naissance, âge de départ) : âge d'ouverture, durée requise.
    attendus = {(1948, 62.0): (60.0, 160), (1953, 65.0): (61.0 + 2 / 12, 165),
                (1962, 63.0): (62.5, 169), (1964, 63.0): (62.75, 170),
                (1969, 64.0): (64.0, 172)}
    for (naissance, age), (ouverture, duree) in attendus.items():
        carriere = simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H", affiliation="parlementaire",
            age_debut=38, age_liquidation=age,
        )
        periode = _periode(simulateur, "assemblees_parlementaires",
                           carriere.annee_liquidation)
        assert ouvrir.age_ouverture(scenario, periode, carriere) == (
            pytest.approx(ouverture, abs=1e-4)), naissance
        assert ouvrir.duree_requise(scenario, periode, carriere)[0] == duree, (
            naissance)


def test_le_salaire_de_reference_des_cultes_est_fait_du_forfait(simulateur):
    """Le salaire annuel moyen de la CAVIMAC ne dépend pas du revenu déclaré.

    Le régime des cultes liquide aux règles du régime général (L. 382-27) : son
    salaire annuel moyen est fait des salaires qui ont porté cotisation, et la
    cotisation porte sur le forfait du SMIC (R. 382-89). La caisse l'écrit :
    « le salaire annuel est égal à la moyenne des salaires des 25 meilleures
    années. Ces salaires correspondent à une base SMIC pour tous les assurés
    cultuels. » Le moteur prenait le revenu saisi : à une fois et demie le
    salaire moyen, la pension de base sortait 2,17 fois trop haute.
    """
    def cavimac(statut, niveau):
        carriere = simulateur.carriere_simple(
            annee_naissance=1965, sexe="H", affiliation=statut, age_debut=25,
            age_liquidation=65, niveau_salaire=niveau,
        )
        return next(p for p in simulateur.scenario_actuel.calculer(
            carriere).pensions_par_regime if p.regime == "cavimac")

    reference = cavimac("ministre_du_culte", 1.0)
    for statut, niveau in (("ministre_du_culte", 0.3), ("ministre_du_culte", 1.5),
                           ("membre_congregation", 2.0)):
        assert cavimac(statut, niveau).montant == pytest.approx(reference.montant, abs=1e-9)
    # Vingt-cinq années de 1 820 heures de SMIC, revalorisées : autour du SMIC
    # annuel de 2029, loin du salaire moyen.
    salaire = float(reference.detail.split("SR ")[1].split(" €")[0].replace(",", ""))
    smic_annuel = 1820 * simulateur.macro.smic_horaire(2029)
    assert 0.85 * smic_annuel < salaire < 1.05 * smic_annuel


# -- l'âge légal de la proposition -------------------------------------------


def test_la_carriere_prolongee_garde_le_passe_et_travaille_jusqu_a_l_age_legal(simulateur):
    """Rien de ce qui précède le départ initial ne bouge ; l'année du départ
    se complète, les suivantes s'ajoutent, et le salaire relatif se prolonge au
    rythme du salaire moyen. L'assuré est né le 1er janvier 1965."""
    from facade import salaire_moyen_annuel

    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=62.5, jour_naissance=1)
    prolongee = facade.prolongee(carriere, 65.0, simulateur.macro)

    assert prolongee.age_liquidation == 65.0
    assert str(prolongee.date_liquidation) == "janvier 2030"
    assert prolongee.lignes[:-3] == carriere.lignes[:-1]
    # L'année du départ initial — juillet 2027 — était de six mois : elle
    # devient pleine, au même revenu annualisé.
    initiale, pleine = carriere.lignes[-1], prolongee.lignes[-3]
    assert (initiale.annee, pleine.annee) == (2027, 2027)
    assert initiale.fraction_annee == pytest.approx(0.5)
    assert pleine.fraction_annee == pytest.approx(1.0)
    assert pleine.revenu == pytest.approx(initiale.revenu_annualise)
    # Puis 2028 et 2029, au salaire relatif de 2027 ; janvier 2030 est le
    # mois du départ, et n'est pas travaillé.
    assert [l.annee for l in prolongee.lignes[-2:]] == [2028, 2029]
    macro = simulateur.macro
    for ligne in prolongee.lignes[-2:]:
        assert ligne.affiliation == initiale.affiliation
        assert ligne.revenu == pytest.approx(
            initiale.revenu_annualise * salaire_moyen_annuel(macro, ligne.annee)
            / salaire_moyen_annuel(macro, 2027))


def test_la_carriere_n_est_prolongee_que_vers_un_depart_plus_tardif(simulateur):
    carriere = simulateur.carriere_simple(
        annee_naissance=1965, sexe="F", affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=66.0)
    assert facade.prolongee(carriere, 65.0, simulateur.macro) is carriere
    assert facade.prolongee(carriere, 66.0, simulateur.macro) is carriere


def test_un_releve_qui_s_arrete_avant_le_depart_n_est_pas_prolonge(simulateur):
    """Une carrière qui finissait sans activité continue sans activité : le
    report ne fabrique pas d'années travaillées qu'elle n'avait pas."""
    releve = [LigneRelevee(annee=annee, affiliation="salarie_prive_non_cadre",
                           revenu=30_000.0) for annee in range(1990, 2020)]
    carriere = simulateur.carriere_releve(1965, "H", releve, age_liquidation=63.0)
    prolongee = facade.prolongee(carriere, 65.0, simulateur.macro)
    assert prolongee.age_liquidation == 65.0
    assert prolongee.lignes == carriere.lignes


def test_la_prolongation_poursuit_aussi_l_activite_cumulee(simulateur):
    """Le salarié qui exerce aussi en libéral garde SES DEUX revenus pendant
    les années du report, l'activité principale en tête. Jusqu'au 23
    septembre 2026, seule la dernière ligne de l'année se prolongeait — la
    libérale — et le salaire disparaissait. L'assuré est né le 1er janvier
    1975."""
    from facade import salaire_moyen_annuel

    carriere = simulateur.carriere_parcours(
        annee_naissance=1975, sexe="H",
        metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=21.0),
                 Metier(affiliation="medecin_liberal", age_debut=35.0,
                        niveau_salaire=0.8, cumul=True)],
        age_liquidation=64.0, jour_naissance=1)
    assert str(carriere.date_liquidation) == "janvier 2039"
    prolongee = facade.prolongee(carriere, 65.0, simulateur.macro)
    assert str(prolongee.date_liquidation) == "janvier 2040"
    avant = carriere.lignes_de(2038)
    apres = prolongee.lignes_de(2039)
    assert [l.affiliation for l in apres] == [l.affiliation for l in avant] == [
        "salarie_prive_non_cadre", "medecin_liberal"]
    rythme = (salaire_moyen_annuel(simulateur.macro, 2039)
              / salaire_moyen_annuel(simulateur.macro, 2038))
    for ancienne, nouvelle in zip(avant, apres):
        assert nouvelle.revenu == pytest.approx(ancienne.revenu * rythme)


def test_une_activite_cumulee_arretee_avant_le_depart_ne_reprend_pas(simulateur):
    """Arrêtée en juillet 2038, six mois avant le départ initial : elle ne
    court plus au départ, et le report ne la ranime pas."""
    carriere = simulateur.carriere_parcours(
        annee_naissance=1975, sexe="H",
        metiers=[Metier(affiliation="salarie_prive_non_cadre", age_debut=21.0),
                 Metier(affiliation="medecin_liberal", age_debut=35.0,
                        niveau_salaire=0.8, cumul=True, age_fin=63.5)],
        age_liquidation=64.0)
    assert [l.affiliation for l in carriere.lignes_de(2038)] == [
        "salarie_prive_non_cadre", "medecin_liberal"]
    prolongee = facade.prolongee(carriere, 65.0, simulateur.macro)
    assert [l.affiliation for l in prolongee.lignes_de(2039)] == [
        "salarie_prive_non_cadre"]


def test_la_prolongation_d_un_releve_ne_depend_pas_de_l_ordre_des_lignes(simulateur):
    """Deux activités la même dernière année : les deux se prolongent, dans
    quelque ordre que le relevé les donne. Né le 1er janvier 1965, l'assuré
    part le 1er janvier 2027 : le relevé court jusqu'au départ."""
    def releve(ordre):
        lignes = []
        for annee in range(1987, 2027):
            for affiliation, revenu in ordre:
                lignes.append(LigneRelevee(annee=annee, affiliation=affiliation,
                                           revenu=revenu))
        return simulateur.carriere_releve(1965, "H", lignes, age_liquidation=62.0,
                                          jour_naissance=1)

    activites = [("fonctionnaire_etat", 40_000.0), ("salarie_prive_non_cadre", 2_000.0)]
    un = facade.prolongee(releve(activites), 65.0, simulateur.macro)
    autre = facade.prolongee(releve(activites[::-1]), 65.0, simulateur.macro)
    for annee in (2027, 2028, 2029):
        assert len(un.lignes_de(annee)) == 2
        assert (sum(l.revenu for l in un.lignes_de(annee))
                == pytest.approx(sum(l.revenu for l in autre.lignes_de(annee))))


def test_une_attente_sans_activite_n_ajoute_aucune_ligne(simulateur):
    """L'autre hypothèse de la page Coût : le reporté attend sans activité. La
    carrière garde ses lignes, part à l'âge légal, et son compte n'y gagne que
    sa revalorisation — une pension plus faible que s'il avait travaillé."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1970, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=62.0)
    attente = facade.prolongee(carriere, 65.0, simulateur.macro, attente_travaillee=False)
    travaillee = facade.prolongee(carriere, 65.0, simulateur.macro)
    assert attente.lignes == carriere.lignes
    assert attente.age_liquidation == travaillee.age_liquidation == 65.0
    assert (simulateur.proposition(attente).pension_annuelle
            < simulateur.proposition(travaillee).pension_annuelle)
    assert facade.prolongee(carriere, 62.0, simulateur.macro,
                            attente_travaillee=False) is carriere


def test_l_age_legal_ne_reporte_que_les_departs_qu_il_regit(simulateur):
    """Avant 65 ans et à compter de la bascule : reporté. Avant la bascule,
    ou à 65 ans et plus : la carrière elle-même."""
    def carriere(naissance: int, age: float):
        return simulateur.carriere_simple(
            annee_naissance=naissance, sexe="H",
            affiliation="salarie_prive_non_cadre", age_debut=21,
            age_liquidation=age)

    avant_bascule = carriere(1962, 63.0)          # janvier 2025
    assert simulateur.carriere_proposition(avant_bascule) is avant_bascule
    a_65_ans = carriere(1970, 65.0)
    assert simulateur.carriere_proposition(a_65_ans) is a_65_ans
    precoce = carriere(1970, 62.0)
    reportee = simulateur.carriere_proposition(precoce)
    assert reportee.age_liquidation == 65.0
    assert reportee.annee_liquidation == 2035

    sans_age = Simulateur(Parametres(age_legal_liberal=None))
    assert sans_age.carriere_proposition(precoce) is precoce


def test_le_report_ne_touche_que_la_proposition(simulateur):
    """Les scénarios 1 à 5 partent à l'âge saisi ; le 6 part à 65 ans, et ses
    montants se comparent aux autres en euros constants."""
    carriere = simulateur.carriere_simple(
        annee_naissance=1970, sexe="H", affiliation="salarie_prive_non_cadre",
        age_debut=21, age_liquidation=62.0)
    comparaison = simulateur.simuler(carriere)
    sans_age = Simulateur(Parametres(age_legal_liberal=None)).simuler(carriere)

    assert comparaison.depart_reporte and not sans_age.depart_reporte
    assert comparaison.carriere_de("notionnel_liberal").age_liquidation == 65.0
    assert comparaison.carriere_de("notionnel_retroactif_employeur") == carriere
    for cle in ("notionnel_retroactif", "notionnel_prospectif",
                "notionnel_retroactif_employeur", "notionnel_prospectif_employeur"):
        assert getattr(comparaison, cle).pension_annuelle == pytest.approx(
            getattr(sans_age, cle).pension_annuelle)
    assert comparaison.actuel.pension_annuelle == pytest.approx(
        sans_age.actuel.pension_annuelle)

    # Trois ans de cotisations en plus et un diviseur plus petit : la pension
    # MENSUELLE de la proposition monte, en euros constants.
    avant = sans_age.en_euros_constants(
        sans_age.notionnel_liberal.pension_annuelle, "notionnel_liberal")
    apres = comparaison.en_euros_constants(
        comparaison.notionnel_liberal.pension_annuelle, "notionnel_liberal")
    assert apres > avant * 1.1
    assert (comparaison.notionnel_liberal.conversion.diviseur
            < sans_age.notionnel_liberal.conversion.diviseur)

    # L'écart se lit en euros constants, chaque montant ramené de son année.
    attendu = apres / comparaison.en_euros_constants(
        comparaison.actuel.pension_annuelle) - 1.0
    assert comparaison.variation("notionnel_liberal") == pytest.approx(attendu)
    assert comparaison.coefficient_de("notionnel_liberal") != (
        comparaison.coefficient_euros_constants)

    # À 65 ans, la garantie est due dès le départ : elle n'est plus différée.
    assert comparaison.notionnel_liberal.garantie_vieillesse.age_atteint
    sortie = comparaison.dictionnaire()["liquidation_liberal"]
    assert sortie["reportee"] and sortie["age_liquidation"] == 65.0
    assert sortie["annee_liquidation"] == 2035
