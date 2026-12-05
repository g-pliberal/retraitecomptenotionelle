"""La fiche de l'affiliation des élus locaux (`elus_locaux_affiliation`).

Ses versions se coupent aux dates que ses textes nomment, et non à celles
que LEGI donne à leurs rédactions (note de décision 0009) :

- la loi n° 72-1201 affilie les maires et adjoints à l'Ircantec, « à partir
  du 1er janvier 1973 » (D. 2123-25 du CGCT) ;
- l'article 41 de la loi n° 92-108 applique son titre IV, la retraite des
  élus locaux, « depuis le 30 mars 1992 », au renouvellement des conseils
  généraux et régionaux (réponse ministérielle n° 334, JO AN du 2 août
  1993) ; L. 2123-30 codifie en « avant le 30 mars 1992 » la « date d'effet »
  que dit l'article 32 ; LEGI date les rédactions du 5 février 1992, jour de
  la publication ;
- la loi n° 99-586, publiée au Journal officiel du 13 juillet 1999, étend aux
  membres des établissements de coopération intercommunale (L. 5211-14) le
  régime général des élus qui ont cessé leur activité ; LEGI date ses
  rédactions du jour de la publication, et l'Ircantec du 12 juillet, jour de
  la loi, qui ne peut s'appliquer avant d'être publiée ;
- l'article 12 de la loi n° 2000-295, publiée au Journal officiel du 6 avril
  2000, récrit L. 2123-9 : le maire de toute commune, l'adjoint d'une commune
  de 20 000 habitants au moins (notice du décret n° 2002-684) ;
- la loi n° 2002-276, publiée au Journal officiel du 28 février 2002,
  récrit le régime général des élus qui ont cessé leur activité ; l'Ircantec
  applique ses affiliations « à compter du 1er mars 2002 » ;
- le décret n° 2013-362 applique L. 382-31 du code de la sécurité sociale
  aux mandats « débutant à compter du 1er janvier 2013 », et à ceux en cours
  « au titre de la période du mandat postérieure à cette date » ;
- l'assujettissement sur demande, que l'article 23 de la loi n° 2023-270
  ajoute à L. 382-31, vaut pour les « pensions prenant effet à compter du
  1er septembre 2023 » (son IV), et le décret n° 2023-838 l'applique aux
  mandats « débutant à compter du 1er septembre 2023 », et à ceux en cours
  « au titre de la période postérieure à cette date » (son article 3) : deux
  dates qui décident, celle de la période et celle de la pension ;
- l'article 99 de la loi n° 2023-1250, publiée au Journal officiel du
  27 décembre 2023, l'ouvre au délégué d'un établissement de coopération
  intercommunale ; LEGI date la rédaction du lendemain.
"""

from __future__ import annotations

from datetime import date

import yaml
from facade import Carriere, Simulateur

from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.noyau import carte
from retraite_notionnelle.types_du_pont.carriere import Metier

FICHE = "elus_locaux_affiliation"


def _fiche() -> dict:
    return carte.fiches()[FICHE]


def test_les_versions_des_elus_locaux_se_coupent_aux_dates_de_leurs_textes():
    periode, pension = "periode.debut", "liquidation.date_effet"
    septembre_2023 = date(2023, 9, 1)
    assert _fiche()["dates_qui_decident"] == [periode, pension]
    assert [version["bornes"] for version in _fiche()["versions"]] == [
        {periode: [None, date(1973, 1, 1)]},
        {periode: [date(1973, 1, 1), date(1992, 3, 30)]},
        {periode: [date(1992, 3, 30), date(1999, 7, 13)]},
        {periode: [date(1999, 7, 13), date(2000, 4, 6)]},
        {periode: [date(2000, 4, 6), date(2002, 3, 1)]},
        {periode: [date(2002, 3, 1), date(2013, 1, 1)]},
        {periode: [date(2013, 1, 1), septembre_2023]},
        # la pension prise avant septembre 2023 ne connaît pas la demande
        {periode: [septembre_2023, None], pension: [None, septembre_2023]},
        {periode: [septembre_2023, date(2023, 12, 28)], pension: [septembre_2023, None]},
        {periode: [date(2023, 12, 28), None], pension: [septembre_2023, None]},
    ]


def test_chaque_version_des_elus_locaux_garde_la_trace_de_sa_lecture():
    """Chaque texte cité l'est avec sa date de lecture et la citation exacte ;
    faute d'exemple officiel, la version dit ce qui a été cherché."""
    for version in _fiche()["versions"]:
        assert version.get("statut", "lue") == "lue", version["id"]
        assert version["textes"], version["id"]
        for texte in version["textes"]:
            assert texte.get("lu_le") and texte.get("citation"), (version["id"], texte)
        assert version["exemples"] == "aucun trouvé", version["id"]
        assert version["exemples_cherches"].strip(), version["id"]


def test_le_routage_de_l_elu_local_tombe_aux_bornes_de_la_fiche():
    """Le statut `elu_local` route l'Ircantec à compter de 1973 et le régime
    général, au-dessus de « la moitié du plafond » (D. 382-34), à compter de
    2013 : les années du modèle sont celles où les versions de la fiche
    commencent."""
    lu = yaml.safe_load((RACINE_DONNEES / "reference" / "legislation" / "affiliations.yaml")
                        .read_text(encoding="utf-8"))
    periodes = lu["affiliations"]["elu_local"]["periodes"]
    assert [(p["debut"], p["fin"], p["regimes"], p.get("sans_regime_de_base", False))
            for p in periodes] == [
        (1900, 1972, [], True),
        (1973, 2012, ["ircantec"], True),
        (2013, None, ["regime_general", "ircantec"], False),
    ]
    assert periodes[2]["seuil_pass"] == {"regime_general": 0.5}
    debuts = [version["bornes"]["periode.debut"][0] for version in _fiche()["versions"]]
    assert date(1973, 1, 1) in debuts and date(2013, 1, 1) in debuts


def test_l_indemnite_egale_a_la_moitie_du_plafond_n_est_pas_assujettie():
    """D. 382-34 : les indemnités sont assujetties « lorsque leur montant total
    dépasse la moitié du plafond » ; L. 382-31 : « supérieur à une fraction ».
    En 2020, le plafond est de 41 136 € : 20 568 € n'est pas au-dessus.
    Rouge : le moteur compare par « ≥ » (Affiliations.regimes)."""
    affiliations = Simulateur().affiliations
    assert affiliations.regimes("elu_local", 2020, revenu=20_568.0, plafond=41_136.0) == (
        "ircantec",)
    assert affiliations.regimes("elu_local", 2020, revenu=20_569.0, plafond=41_136.0) == (
        "regime_general", "ircantec")


def test_une_annee_d_ircantec_seule_ne_compte_pas_dans_la_duree_d_assurance():
    """L. 351-1 : la durée d'assurance se compte dans le régime général et les
    autres régimes obligatoires de base ; l'Ircantec, complémentaire, n'en
    valide aucun trimestre, et elle exige de l'élu « le relevé de trimestres du
    régime de base de l'élu local (régime général, agricole ou spécial) »
    (Ircantec, « Anticipation de la liquidation des droits à retraite sans
    minoration », 15 janvier 2024). Une adjointe d'une commune de moins de
    20 000 habitants, sans autre activité de 2002 à 2012, n'est pas au régime
    général (L. 2123-25-2 et L. 2123-26, rédactions de 2002) : 27 années de
    salariat, 108 trimestres, et rien pour le mandat.
    Rouge : le moteur compte 152 trimestres (ligneAnnuelle, compter)."""
    s = Simulateur()
    metiers = [Metier("salarie_prive_non_cadre", 20.0, 1.0), Metier("elu_local", 47.0, 0.3),
               Metier("sans_activite", 58.0, 0.0)]
    carriere = Carriere.depuis_parcours(annee_naissance=1955, sexe="F", metiers=metiers,
                                        age_liquidation=62.0, macro=s.macro, mois_naissance=1)
    resultat = s.scenario_actuel.calculer(carriere)
    assert resultat.trimestres_valides == 108


def test_l_indemnite_d_avant_1973_ne_valide_aucun_trimestre():
    """Loi n° 72-1201 : l'Ircantec n'affilie les maires et adjoints qu'« à partir
    du 1er janvier 1973 » (D. 2123-25) ; avant, aucun régime ne les couvre, et
    L. 351-1 (rédaction du 23 juillet 1993) ne compte que la durée d'assurance
    « tant dans le régime général que dans un ou plusieurs autres régimes
    obligatoires ». Salarié non cadre de 1960 à 1964, maire sans autre activité
    de 1965 à 1972, salarié de 1973 à 1999, né en 1940, parti à 60 ans : 32
    années de salariat, 128 trimestres, et rien pour le mandat.
    Rouge : le moteur compte 160 trimestres (ligneAnnuelle, compter)."""
    s = Simulateur()
    assert s.affiliations.regimes("elu_local", 1972) == ()
    metiers = [Metier("salarie_prive_non_cadre", 20.0, 1.0), Metier("elu_local", 25.0, 0.3),
               Metier("salarie_prive_non_cadre", 33.0, 1.0)]
    carriere = Carriere.depuis_parcours(annee_naissance=1940, sexe="H", metiers=metiers,
                                        age_liquidation=60.0, macro=s.macro, mois_naissance=1)
    resultat = s.scenario_actuel.calculer(carriere)
    assert resultat.trimestres_valides == 128


def test_l_elu_qui_a_cesse_son_activite_cotise_au_regime_general_de_1992_a_2012():
    """L. 2123-25-2 et L. 2123-26 (rédactions de 2002) : le maire qui a cessé
    toute activité professionnelle pour son mandat, et n'acquiert aucun droit
    à pension d'un régime obligatoire, est affilié à l'assurance vieillesse du
    régime général, sur les indemnités effectivement perçues.
    Rouge : aucun statut ne le porte ; le nom proposé est
    `elu_local_ayant_cesse_son_activite` (LISEZ-MOI, § 4)."""
    affiliations = Simulateur().affiliations
    assert affiliations.regimes("elu_local_ayant_cesse_son_activite", 2005) == (
        "regime_general", "ircantec")
    # Depuis 2013, sous la moitié du plafond aussi (L. 382-31, troisième phrase).
    assert affiliations.regimes("elu_local_ayant_cesse_son_activite", 2020,
                                revenu=16_000.0, plafond=41_136.0) == (
        "regime_general", "ircantec")


def test_le_conseiller_general_n_est_affilie_a_l_ircantec_qu_en_1992():
    """Loi du 10 août 1871, article 18, rédaction de la loi n° 92-108,
    appliquée depuis le 30 mars 1992 (article 41, réponse ministérielle
    n° 334) : avant, la loi n° 72-1201 n'affilie que les maires et adjoints.
    Rouge : aucun statut ne le porte ; le nom proposé est
    `elu_local_affilie_en_1992` (LISEZ-MOI, § 4)."""
    affiliations = Simulateur().affiliations
    assert affiliations.regimes("elu_local_affilie_en_1992", 1985) == ()
    assert affiliations.regimes("elu_local_affilie_en_1992", 1995) == ("ircantec",)


def test_l_annee_sous_la_moitie_du_plafond_ne_valide_aucun_trimestre():
    """Depuis 2013, l'indemnité n'est assujettie au régime général que
    « lorsque [son] montant total est supérieur à une fraction » du plafond
    (L. 382-31), la moitié (D. 382-34) : en deçà, l'Ircantec seule, qui ne
    valide aucun trimestre (L. 351-1). Salarié non cadre de 1980 à 2014, maire
    de 2015 à 2024 à 0,3 salaire moyen (moins de 14 000 €, sous la moitié du
    plafond), né en 1960, parti à 65 ans : 35 années de salariat, 140
    trimestres, et rien pour le mandat."""
    s = Simulateur()
    metiers = [Metier("salarie_prive_non_cadre", 20.0, 1.0), Metier("elu_local", 55.0, 0.3),
               Metier("sans_activite", 65.0, 0.0)]
    carriere = Carriere.depuis_parcours(annee_naissance=1960, sexe="H", metiers=metiers,
                                        age_liquidation=65.0, macro=s.macro, mois_naissance=1)
    resultat = s.scenario_actuel.calculer(carriere)
    assert resultat.trimestres_valides == 140
