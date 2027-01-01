"""Ce que les règlements des sections de santé servent, lus au texte.

La passe du 23 septembre 2026 sur les professions de santé (action 89) a lu au
Journal officiel les statuts et les règlements de la CARMF, de la CARCDSF, de
la CAVP, de la CARPIMKO et de la CARPV, du plus ancien que l'index porte en
entier au règlement que l'arrêté du 10 juillet 2026 approuve. Ce fichier tient
ce qu'elle a corrigé.

**Trois de ces cinq complémentaires minorent par l'âge seul.** La CARCDSF, la
CAVP et la CARPV comptent les trimestres — ou les années — qui séparent de
l'âge de leur taux plein, et la durée d'assurance n'y change rien. Les fiches
leur opposaient la décote du régime de base, que la durée annule : un
dentiste, un pharmacien ou un vétérinaire parti à soixante-quatre ans avec sa
durée ne perdait rien de sa complémentaire, quand sa caisse lui en retire 15,
9 ou 5 %. Deux fiches croyaient le dire en laissant leur durée requise vide ;
le moteur lisait celle de la carrière.

**Les taux sont les leurs, et ont bougé.** La CARCDSF minore de 5 % par année
jusqu'en 2010, de 1,50 % par trimestre les nés depuis 1955 de 2011 à 2023, de
1,25 % depuis dans la limite de 15 %. La CAVP compte deux pentes depuis 2011 :
1,25 % par trimestre jusqu'à 65 ans, 0,5 % de 65 ans à l'âge du taux plein. La
CARMF, de 2000 à 2016, comptait des années d'âge.

**Les mères de la CARCDSF partent plus tôt au taux plein** — une année par
enfant, cinq au plus —, et la voie est exclusive de la minoration : l'âge
dont celle-ci se compte ne bouge pas.

**La CARPIMKO a ses âges** depuis 2015 : taux plein à 65 ans pour les
générations 1955 et antérieures, quatre mois de plus par génération jusqu'à
67 ans en 1961.

**Trois enfants majorent de 10 % les cinq complémentaires** — la CARMF depuis
1964, l'ASV depuis 1981, la CARCDSF et la CAVP depuis leurs premiers statuts
lus, la CARPV depuis août 1999, la CARPIMKO depuis 2024. Aucune fiche ne la
portait.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, ouvrir, Simulateur


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _calculer(simulateur: Simulateur, affiliation: str, naissance: int,
              liquidation: float, debut: float = 21.0, sexe: str = "H",
              enfants: int = 0, jour: int | None = None):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance,
        sexe=sexe,
        metiers=[Metier(affiliation=affiliation, age_debut=debut,
                        niveau_salaire=1.0)],
        age_liquidation=liquidation,
        macro=simulateur.macro,
        nombre_enfants=enfants,
        jour_naissance=jour,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return resultat, {p.regime: p for p in resultat.pensions_par_regime}


def _coefficient(detail: str) -> float:
    """Le coefficient écrit dans le détail d'une pension en points, 1 sans."""
    for marque in ("coefficient d'anticipation ", "coefficient de majoration "):
        if marque in detail:
            return float(detail.split(marque)[1].split()[0])
    return 1.0


# -- la CARCDSF ----------------------------------------------------------------


@pytest.mark.parametrize("naissance,liquidation,coefficient", [
    # 2008-2010, statuts de 2007 : 5 % par année d'âge jusqu'à 65 ans, l'année
    # entamée comptant entière — 63 ans et 3 mois laissent deux années.
    (1945, 64.0, 0.95),
    (1945, 63.25, 0.90),
    # 2011-2023 : 1,50 % par trimestre pour les nés depuis 1955, jusqu'à 67 ans.
    (1955, 64.0, 0.82),
    # Depuis 2024 : 1,25 % par trimestre, dans la limite de 15 %.
    (1975, 64.0, 0.85),
    (1965, 63.0, 0.85),
    (1975, 67.0, 1.0),
])
def test_la_carcdsf_minore_par_l_age_seul(simulateur, naissance, liquidation,
                                         coefficient):
    """Carrière commencée à 21 ans : la durée est réunie partout, et c'est
    précisément le cas où la fiche ne minorait rien."""
    resultat, pensions = _calculer(simulateur, "chirurgien_dentiste_ou_sage_femme",
                                   naissance, liquidation)
    assert resultat.liquidation_ouverte
    assert _coefficient(pensions["carcdsf_complementaire"].detail) == pytest.approx(
        coefficient)


@pytest.mark.parametrize("naissance,mois,liquidation,coefficient", [
    # Le tableau de l'arrêté du 9 juillet 2012 (JO n° 168 du 21 juillet 2012,
    # texte 3), lu sur l'image du Journal officiel : un pourcentage par
    # trimestre d'anticipation et par génération, depuis l'âge légal majoré de
    # cinq ans, le trimestre entamé comptant entier. Née en janvier 1953, taux
    # plein à 66 ans et 2 mois : à 63 ans, treize trimestres, 18,20 % (1,25 %
    # par trimestre en tenait lieu : 0,8375) ; à 62 ans, dix-sept, 23,50 %.
    (1953, 1, 63.0, 0.818),
    (1953, 1, 62.0, 0.765),
    # Née en 1952, taux plein à 65 ans et 9 mois : onze trimestres, 15,00 %.
    (1952, 1, 63.0, 0.85),
    # Née en 1954, taux plein à 66 ans et 7 mois : onze trimestres, 16,05 %.
    (1954, 1, 64.0, 0.8395),
    # Née en septembre 1951, taux plein à 65 ans et 4 mois : six trimestres,
    # 10,00 %.
    (1951, 9, 64.0, 0.90),
    # Née avant juillet 1951 : « 5 % par année d'anticipation », que le
    # tableau compte entière dès le premier trimestre — un trimestre, 5,00 %
    # (1,25 % au modèle jusqu'ici).
    (1950, 1, 64.75, 0.95),
    # Le tableau des statuts de 2011 (JO n° 98 du 27 avril 2011), pour les
    # pensions du 1er juillet 2011 au 21 juillet 2012 : née en janvier 1947,
    # partie à 64 ans et 6 mois, deux trimestres, 5,00 % ; née en juillet
    # 1951, partie le 1er juillet 2012 à 61 ans, dix-huit trimestres, 25,00 %.
    (1947, 1, 64.5, 0.95),
    (1951, 7, 61.0, 0.75),
])
def test_la_carcdsf_minore_au_tableau_de_2011_et_2012(simulateur, naissance, mois,
                                                      liquidation, coefficient):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="chirurgien_dentiste_ou_sage_femme",
                        age_debut=21.0, niveau_salaire=1.0)],
        age_liquidation=liquidation, macro=simulateur.macro, mois_naissance=mois,
    )
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.liquidation_ouverte
    [pension] = [p for p in resultat.pensions_par_regime
                 if p.regime == "carcdsf_complementaire"]
    assert _coefficient(pension.detail) == pytest.approx(coefficient)


@pytest.mark.parametrize("naissance,liquidation,enfants,coefficient", [
    # « Si vous avez eu 2 enfants, vous pouvez bénéficier du taux plein pour ce
    # régime dès 65 ans » — la page de la caisse, lue le 23 septembre 2026.
    (1960, 65.0, 2, 1.0),
    # Trois mois plus tôt, la voie particulière est fermée, et la minoration se
    # compte depuis 67 ans : neuf trimestres, 11,25 %.
    (1960, 64.75, 2, 0.8875),
    # Cinq années au plus : sept enfants n'avancent pas davantage que cinq.
    (1960, 62.0, 7, 1.0),
    # Les statuts de 2007 l'écrivaient déjà : « à partir de 63 ans pour deux
    # enfants », quand le taux plein était à 65.
    (1945, 63.0, 2, 1.0),
])
def test_la_mere_part_au_taux_plein_une_annee_plus_tot_par_enfant(
        simulateur, naissance, liquidation, enfants, coefficient):
    _, pensions = _calculer(simulateur, "chirurgien_dentiste_ou_sage_femme",
                            naissance, liquidation, sexe="F", enfants=enfants)
    assert _coefficient(pensions["carcdsf_complementaire"].detail) == pytest.approx(
        coefficient)


def test_le_pere_n_a_pas_l_anticipation_des_meres(simulateur):
    """« Aux affiliées […] au titre de l'incidence sur leur vie professionnelle
    de la maternité » : le même dentiste, père de deux enfants, est minoré."""
    _, pensions = _calculer(simulateur, "chirurgien_dentiste_ou_sage_femme",
                            1960, 65.0, sexe="H", enfants=2)
    assert _coefficient(pensions["carcdsf_complementaire"].detail) == pytest.approx(0.90)


def test_la_carcdsf_majore_apres_son_age(simulateur):
    """Sept trimestres civils entiers après celui des 67 ans, 1,25 % chacun
    depuis 2024 : né en janvier 1957, parti en janvier 2026, d'avril 2024 à
    décembre 2025 — le trimestre « incluant l'âge » ne compte pas.

    Avant 2011 la caisse ne majorait pas ; de 2011 à 2023, 1 % par trimestre :
    né en janvier 1948, 65 ans en janvier 2013, parti en janvier 2015, sept
    trimestres d'avril 2013 à décembre 2014.
    """
    _, pensions = _calculer(simulateur, "chirurgien_dentiste_ou_sage_femme",
                            1957, 69.0)
    assert _coefficient(pensions["carcdsf_complementaire"].detail) == pytest.approx(1.0875)
    _, pensions = _calculer(simulateur, "chirurgien_dentiste_ou_sage_femme",
                            1948, 67.0)
    assert _coefficient(pensions["carcdsf_complementaire"].detail) == pytest.approx(1.07)
    _, pensions = _calculer(simulateur, "chirurgien_dentiste_ou_sage_femme",
                            1943, 67.0)
    assert _coefficient(pensions["carcdsf_complementaire"].detail) == pytest.approx(1.0)


#: LES MONTANTS DE LA CARCDSF qui suivent sont refaits le 5 décembre 2026 : les
#: cotisations y achètent depuis des points au prix de l'année, servis à la valeur
#: de service (décret n° 50-28, article 2 ; tests/test_carcdsf_complementaire.py),
#: et non plus au rendement. Seul le taux plein a bougé ; les coefficients, que
#: chaque test éprouve, non. Les montants « du modèle » cités, d'avant les
#: corrections du 14 novembre 2026, restent à l'échelle du rendement d'alors.
#: (naissance, âge à la liquidation, sexe, enfants) : la retraite
#: complémentaire de la CARCDSF, par an en euros de 2026, sa majoration pour
#: enfants, et le coefficient du détail. Dentiste au double du salaire moyen
#: depuis ses 20 ans ; les points ne dépendent pas du texte qui liquide, et
#: chaque montant est celui du taux plein (12 756,7947 €, 12 757,0906 €,
#: 12 221,5912 €, 12 756,4988 €) multiplié à la main par le coefficient de
#: l'article 20 des statuts de 2007.
CARCDSF_A_L_AUTOMNE_2007 = {
    # Né le 1er août 1945, pension au 1er novembre 2007, à 62 ans et 3 mois,
    # « au cours de la 63e année » : 15 %. 12 756,7947 × 0,85 = 10 843,28 €.
    ("1945-08-01", "62.25", "H", "0"): (10_843.28, 0.0, 0.85),
    # Né le 1er septembre 1945, pension au 1er décembre 2007 : de même,
    # 12 757,0906 × 0,85 = 10 843,53 €.
    ("1945-09-01", "62.25", "H", "0"): (10_843.53, 0.0, 0.85),
    # Né le 1er août 1947, pension au 1er novembre 2007, à 60 ans et 3 mois,
    # « au cours de la 61e année » : 25 %. 12 221,5912 × 0,75 = 9 166,19 €.
    ("1947-08-01", "60.25", "H", "0"): (9_166.19, 0.0, 0.75),
    # Née le 1er août 1945, mère de trois enfants : « à partir de 62 ans pour
    # trois enfants », sans minoration (article 20, II, b), et « majoré de
    # 10 % » (article 23) : 12 756,79 €, et 0,10 × 12 756,7947 = 1 275,68 €.
    ("1945-08-01", "62.25", "F", "3"): (12_756.79, 1_275.68, 1.0),
    # Né le 1er juillet 1945, pension au 1er octobre 2007, dix jours avant les
    # statuts : le règlement de 1955, que nul texte lu ne dit ; le modèle y
    # présume la décote de la base, que la durée annule, ce que la fiche déclare.
    ("1945-07-01", "62.25", "H", "0"): (12_756.50, 0.0, 1.0),
}


def test_la_carcdsf_sert_ses_statuts_de_2007_des_le_11_octobre_2007():
    """L'arrêté du 1er octobre 2007 (JORFTEXT000000252172), publié le 10, ne
    fixe aucune date et ne porte aucune disposition transitoire : ses statuts
    entrent en vigueur le 11 octobre 2007, et l'article 2 abroge le règlement de
    1955. Article 20 (JORFARTI000001859980) : « b) Avec application d'un
    coefficient de minoration, fonction de l'âge à la date à laquelle la
    pension prend effet pour les assurés âgés entre 60 et 65 ans […] : - 25 %
    pour un départ en retraite au cours de la 61e année ; […] - 15 % pour un
    départ en retraite au cours de la 63e année ». Une pension qui prend effet
    le 1er novembre ou le 1er décembre 2007 se liquide à ces statuts ; le
    modèle ne les servait qu'aux pensions de 2008 (corrigé le 14 novembre
    2026). Servi par le portage, confronté au témoin des servis."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_DENTISTE, "debut": "20", "naissance": cle[0],
                        "liquidation": cle[1], "sexe": cle[2], "enfants": cle[3]}}
           for cle in CARCDSF_A_L_AUTOMNE_2007]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    for cle, (montant, majoration, coefficient) in CARCDSF_A_L_AUTOMNE_2007.items():
        actuel = servis["|".join(cle)]["actuel"]
        [pension] = [p for p in actuel["pensions_par_regime"]
                     if p["regime"] == "carcdsf_complementaire"]
        assert _coefficient(pension["detail"]) == pytest.approx(coefficient), cle
        assert pension["montant"] == pytest.approx(montant, abs=0.005), cle
        parts = [dict(a["par_regime"]).get("carcdsf_complementaire", 0.0)
                 for a in actuel["avantages_appliques"] if a["code"] == "majoration_enfants"]
        assert sum(parts) == pytest.approx(majoration, abs=0.005), cle


#: (naissance, âge au départ, sexe, enfants) : la pension de la CARCDSF par an
#: et son coefficient. Dentiste au double du salaire moyen depuis ses 20 ans,
#: euros de 2026. Les points ne dépendent pas du texte qui liquide : chaque
#: montant est celui du taux plein (12 909,2781 €, 14 803,9852 €, 12 837,3078 €,
#: 12 912,9377 €) multiplié à la main par le coefficient du texte en vigueur.
CARCDSF_EN_2011 = {
    # Né le 1er septembre 1950, pension au 1er mars 2011, à 60 ans et 6 mois :
    # statuts de 2007, article 20, « 25 % pour un départ en retraite au cours
    # de la 61e année ». 12 909,2781 × 0,75 = 9 681,96 €.
    ("1950-09-01", "60.5", "H", "0"): (9_681.96, 0.75),
    # Né le 1er octobre 1950, pension au 1er janvier 2011, à 60 ans et 3 mois :
    # de même, 12 837,3078 × 0,75 = 9 627,98 €.
    ("1950-10-01", "60.25", "H", "0"): (9_627.98, 0.75),
    # Né le 1er janvier 1944, pension au 1er avril 2011, à 67 ans et 3 mois :
    # les statuts de 2007 ne majorent pas la pension prise après 65 ans.
    # 14 803,9852 × 1 = 14 803,99 €.
    ("1944-01-01", "67.25", "H", "0"): (14_803.99, 1.0),
    # Né le 1er janvier 1951, pension au 1er juillet 2011, à 60 ans et 6 mois,
    # le jour où les statuts de 2011 entrent en vigueur : leur article 19, « 5 %
    # par année d'anticipation », dix-huit trimestres, que leur tableau compte
    # 25 %, l'année entamée entière. 12 912,9377 × 0,75 = 9 684,70 €.
    ("1951-01-01", "60.5", "H", "0"): (9_684.70, 0.75),
}


def test_la_carcdsf_sert_ses_statuts_de_2007_jusqu_au_30_juin_2011():
    """Arrêté du 13 avril 2011 (JORFTEXT000023909782), publié le 27 : article 3
    (JORFARTI000023909788), « Les dispositions du présent arrêté entrent en
    vigueur à compter du 1er juillet 2011. » ; article 2 (JORFARTI000023909786),
    l'arrêté du 1er octobre 2007 « est abrogé ». Aucune disposition transitoire
    ne touche la liquidation. Une pension qui prend effet de janvier à juin 2011
    se liquide donc aux statuts de 2007 : la minoration par année d'âge entamée,
    aucune majoration après 65 ans ; le modèle y servait les statuts de 2011, six
    mois trop tôt (corrigé le 14 novembre 2026). Servi par le portage, confronté au témoin des servis."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_DENTISTE, "debut": "20", "naissance": cle[0],
                        "liquidation": cle[1], "sexe": cle[2], "enfants": cle[3]}}
           for cle in CARCDSF_EN_2011]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    for cle, (montant, coefficient) in CARCDSF_EN_2011.items():
        actuel = servis["|".join(cle)]["actuel"]
        [pension] = [p for p in actuel["pensions_par_regime"]
                     if p["regime"] == "carcdsf_complementaire"]
        assert _coefficient(pension["detail"]) == pytest.approx(coefficient), cle
        assert pension["montant"] == pytest.approx(montant, abs=0.005), cle


#: (naissance, âge au départ, titre déclaré) : la pension de la CARCDSF par an
#: et son coefficient. Dentiste au double du salaire moyen depuis ses 20 ans,
#: euros de 2026. Le titre ne change pas les points : chaque montant est celui
#: du taux plein (12 297,0034 €, 13 379,8904 €, 13 109,1686 €, 12 912,9377 €,
#: 14 354,3526 €, 15 600,7712 €, 18 635,5515 €, 20 087,6593 €) multiplié à la
#: main par le coefficient du texte en vigueur.
CARCDSF_SANS_MINORATION = {
    # Statuts de 2007, article 20, I, a : « A taux plein sans application de
    # coefficients de minoration : […] - à partir de 60 ans pour les adhérents :
    # - reconnus atteints d'inaptitude à l'exercice de la profession […] ; -
    # titulaires de la carte d'ancien déporté, ancien interné ». Né le
    # 1er janvier 1948, pension au 1er janvier 2008, à 60 ans : « 25 % pour un
    # départ en retraite au cours de la 61e année » au valide,
    # 12 297,0034 × 0,75 = 9 222,75 € ; rien à l'inapte ni au déporté, 12 297,00 €.
    ("1948-01-01", "60", ""): (9_222.75, 0.75),
    ("1948-01-01", "60", "inaptitude"): (12_297.00, 1.0),
    ("1948-01-01", "60", "deporte"): (12_297.00, 1.0),
    # Article 20, II, a : sans minoration « entre 60 et moins de 65 ans », « les
    # anciens prisonniers de guerre et anciens combattants qui remplissent les
    # conditions d'âge et de durée de service » de D. 351-2 — « soixante-deux
    # ans pour ceux dont la durée de captivité et des services militaires en
    # temps de guerre a été de trente à quarante et un mois », « soixante-trois
    # ans » de dix-huit à vingt-neuf mois, « soixante-quatre ans » de six à
    # dix-sept. Né le 1er janvier 1944, trente mois, pension au 1er janvier 2008,
    # à 64 ans : 13 379,89 €, au lieu de 13 379,8904 × 0,95 = 12 710,90 €.
    ("1944-01-01", "64", "guerre=30"): (13_379.89, 1.0),
    # Né le 1er janvier 1945, pension au 1er janvier 2008, à 63 ans : dix-huit
    # mois suffisent, 13 109,17 € ; douze n'ouvrent qu'à 64 ans, « 10 % pour un
    # départ en retraite au cours de la 64e année », 13 109,1686 × 0,90 =
    # 11 798,25 €.
    ("1945-01-01", "63", "guerre=18"): (13_109.17, 1.0),
    ("1945-01-01", "63", "guerre=12"): (11_798.25, 0.90),
    # Statuts de 2011, article 19, I, a : sans minoration « à partir de l'âge
    # prévu à l'article L. 161-17-2 » pour l'inapte, le grand invalide de guerre
    # et l'ancien déporté ou interné. Né le 1er janvier 1951, inapte, pension au
    # 1er juillet 2011, à 60 ans et 6 mois : 12 912,94 €.
    ("1951-01-01", "60.5", "inaptitude"): (12_912.94, 1.0),
    # Né le 1er janvier 1955, pension au 1er janvier 2017, à 62 ans, vingt
    # trimestres avant 67 ans, « 1,50 % par trimestre manquant » :
    # 14 354,3526 × 0,70 = 10 048,05 € au valide ; 14 354,35 € à l'inapte et au
    # déporté. L'ancien combattant, que les statuts de 2011 ne nomment plus,
    # garde la minoration.
    ("1955-01-01", "62", ""): (10_048.05, 0.70),
    ("1955-01-01", "62", "inaptitude"): (14_354.35, 1.0),
    ("1955-01-01", "62", "deporte"): (14_354.35, 1.0),
    ("1955-01-01", "62", "guerre=60"): (10_048.05, 0.70),
    # Statuts de 2017, article 35, I, a, les mêmes mots : né le 1er janvier
    # 1958, inapte, pension au 1er janvier 2020, à 62 ans, 15 600,77 €.
    ("1958-01-01", "62", "inaptitude"): (15_600.77, 1.0),
    # Statuts de 2024, article 35, II : sans minoration « à l'âge prévu au IV de
    # l'article L. 643-3 », 62 ans (D. 643-14, D. 351-1-14), « pour les affiliés
    # relevant du 2° de l'article L. 643-4 » — l'inapte, le grand invalide,
    # l'ancien déporté ou interné, les « personnes mentionnées au 5° de l'article
    # L. 351-8 ». Né le 1er janvier 1962, pension au 1er juillet 2024, à 62 ans
    # et 6 mois : « 1,25 % par trimestre manquant […] dans la limite de 15 % »
    # au valide, 18 635,5515 × 0,85 = 15 840,22 € ; 18 635,55 € à l'inapte.
    ("1962-01-01", "62.5", ""): (15_840.22, 0.85),
    ("1962-01-01", "62.5", "inaptitude"): (18_635.55, 1.0),
    # Règlement de 2026, article 3, II, mot pour mot. Né le 1er janvier 1965,
    # pension au 1er octobre 2027, à 62 ans et 9 mois, l'âge de L. 161-17-2 :
    # 20 088,7679 × 0,85 = 17 075,45 € au valide ; 20 088,77 € à l'inapte, au
    # déporté, et à l'ancien combattant de soixante mois, que D. 351-2 sert dès
    # « l'âge prévu à l'article L. 161-17-2 » ; celui de douze mois attend
    # « l'âge prévu au 1° de l'article L. 351-8 minoré d'un an », 66 ans.
    ("1965-01-01", "62.75", ""): (17_075.45, 0.85),
    ("1965-01-01", "62.75", "inaptitude"): (20_088.77, 1.0),
    ("1965-01-01", "62.75", "deporte"): (20_088.77, 1.0),
    ("1965-01-01", "62.75", "guerre=60"): (20_088.77, 1.0),
    ("1965-01-01", "62.75", "guerre=12"): (17_075.45, 0.85),
}


def test_la_carcdsf_sert_sans_minoration_l_inapte_et_les_categories_de_ses_statuts():
    """Statuts de 2007, article 20 (JORFARTI000001859980) ; de 2011, article 19
    (JORFARTI000023909792), devenu 35 en 2017 (JORFARTI000036251928) ; de 2024,
    article 35, II (JORFARTI000048880707) ; règlement de 2026, article 3, II
    (JORFARTI000054435749). L'inapte et l'ancien déporté ou interné sont servis
    « sans application de coefficients de minoration » dès 60 ans, puis dès
    l'âge de L. 161-17-2, puis à 62 ans ; l'ancien combattant ou prisonnier de
    guerre, aux âges de D. 351-2, sous les statuts de 2007 et depuis ceux de
    2024. Le modèle leur opposait la minoration de l'assuré valide (corrigé le
    14 novembre 2026). Servi par le portage, confronté au
    témoin des servis."""
    from outils_pont import servi_et_fige

    def titre(declare):
        if not declare:
            return {}
        nom, _, valeur = declare.partition("=")
        return {nom: valeur or "oui"}

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_DENTISTE, "debut": "20", "naissance": cle[0],
                        "liquidation": cle[1], "sexe": "H", "enfants": "0",
                        **titre(cle[2])}}
           for cle in CARCDSF_SANS_MINORATION]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    ecarts = {}
    for cle, (montant, coefficient) in CARCDSF_SANS_MINORATION.items():
        actuel = servis["|".join(cle)]["actuel"]
        [pension] = [p for p in actuel["pensions_par_regime"]
                     if p["regime"] == "carcdsf_complementaire"]
        if (_coefficient(pension["detail"]) != pytest.approx(coefficient)
                or pension["montant"] != pytest.approx(montant, abs=0.005)):
            ecarts[cle] = (_coefficient(pension["detail"]), round(pension["montant"], 2))
    assert ecarts == {}, ecarts


#: (naissance, âge au départ, années sans activité) : la pension de la CARCDSF
#: par an et son coefficient. Dentiste au double du salaire moyen depuis ses
#: 20 ans, euros de 2026. Le décompte ne change pas les points : chaque montant
#: est celui du taux plein (15 570,8473 €, 13 931,4013 €, 15 225,7709 €,
#: 18 707,2363 €, 18 640,3229 €, 23 348,9200 €) multiplié à la main par la
#: majoration du texte.
CARCDSF_MAJOREE = {
    # Né le 1er janvier 1948, 65 ans le 1er janvier 2013, pension au 1er janvier
    # 2015 : « 1 % par trimestre civil entier d'exercice libéral suivant le
    # dernier jour du trimestre civil incluant l'âge ». Le premier trimestre de
    # 2013 inclut l'âge ; sept trimestres civils entiers le suivent, d'avril
    # 2013 à décembre 2014. 15 570,8473 × 1,07 = 16 660,81 € ; le modèle
    # comptait les huit trimestres écoulés, 11 166,56 €.
    ("1948-01-01", "67", ""): (16_660.81, 1.07),
    # Le même, sans activité de 2010 à 2014 : aucun trimestre « d'exercice
    # libéral », aucune majoration. 13 931,40 € ; le modèle, 9 247,91 €.
    ("1948-01-01", "67", "2010:2014:sans_activite"): (13_931.40, 1.0),
    # Le même, qui cesse d'exercer le 31 décembre 2013 : trois trimestres
    # civils entiers d'exercice, d'avril à décembre 2013.
    # 15 225,7709 × 1,03 = 15 682,54 €.
    ("1948-01-01", "67", "2014:2014:sans_activite"): (15_682.54, 1.03),
    # Né le 1er janvier 1953, taux plein à 66 ans et 2 mois, le 1er mars 2019,
    # en cours de trimestre ; pension au 1er mars 2022 : onze trimestres civils
    # entiers, d'avril 2019 à décembre 2021, les mois de janvier et de février
    # 2022 ne faisant pas un trimestre civil. 18 707,2363 × 1,11 = 20 765,03 € ;
    # le modèle comptait douze fois trois mois depuis l'âge, 1,12.
    ("1953-01-01", "69.1667", ""): (20_765.03, 1.11),
    # Le même au 1er janvier 2022 : les mêmes onze trimestres, que le temps
    # écoulé donnait déjà. 18 640,3229 × 1,11 = 20 690,76 €, inchangé.
    ("1953-01-01", "69", ""): (20_690.76, 1.11),
    # Né le 1er janvier 1958, 67 ans le 1er janvier 2025, pension au 1er janvier
    # 2028, sous le règlement de 2026 : « 1,25 % par trimestre civil entier
    # d'exercice libéral […] accompli à compter du 1er janvier 2024 », onze,
    # d'avril 2025 à décembre 2027. 23 348,9200 × 1,1375 = 26 559,40 € ; le
    # modèle, 1,15.
    ("1958-01-01", "70", ""): (26_559.40, 1.1375),
}


def test_la_carcdsf_majore_par_trimestre_civil_entier_d_exercice_liberal():
    """Statuts de 2011, article 19, I, c (JORFARTI000023909792) ; de 2024,
    article 35, I, c (JORFARTI000048880707) ; règlement de 2026, article 3, I, c
    (JORFARTI000054435749) : « Les adhérents qui poursuivent leur activité
    libérale au-delà de l'âge […] bénéficient d'une majoration de leur pension.
    Cette majoration est égale à 1 % par trimestre civil entier d'exercice
    libéral suivant le dernier jour du trimestre civil incluant l'âge ». Le
    modèle comptait le temps écoulé depuis l'âge, que l'affilié exerce ou non
    (corrigé le 14 novembre 2026). Servi par le portage, confronté au témoin des servis."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_DENTISTE, "debut": "20", "naissance": cle[0],
                        "liquidation": cle[1], "sexe": "H", "enfants": "0",
                        "interruptions": cle[2]}}
           for cle in CARCDSF_MAJOREE]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    ecarts = {}
    for cle, (montant, coefficient) in CARCDSF_MAJOREE.items():
        actuel = servis["|".join(cle)]["actuel"]
        [pension] = [p for p in actuel["pensions_par_regime"]
                     if p["regime"] == "carcdsf_complementaire"]
        if (_coefficient(pension["detail"]) != pytest.approx(coefficient)
                or pension["montant"] != pytest.approx(montant, abs=0.005)):
            ecarts[cle] = (_coefficient(pension["detail"]), round(pension["montant"], 2))
    assert ecarts == {}, ecarts


#: (naissance, âge au départ) : la pension de la CARCDSF par an et son
#: coefficient, aux statuts de 2024. Dentiste au double du salaire moyen depuis
#: ses 20 ans, euros de 2026. Chaque montant est celui du taux plein
#: (21 925,6821 €, 21 852,1537 €, 21 482,4313 €, 23 072,2196 €) multiplié à la
#: main par la majoration du texte.
CARCDSF_MAJOREE_DEPUIS_2024 = {
    # Né le 1er janvier 1955, 67 ans le 1er janvier 2022, pension au 1er janvier
    # 2025 : sept trimestres « accompli[s] avant le 1er janvier 2024 », d'avril
    # 2022 à décembre 2023, à 1 %, et quatre depuis, à 1,25 %.
    # 21 925,6821 × 1,12 = 24 556,76 € ; le modèle, onze à 1,25 %, 17 870,23 €.
    ("1955-01-01", "70"): (24_556.76, 1.12),
    # Né le 1er janvier 1953, pension au 1er avril 2024 : l'âge « prévu au 1° de
    # l'article L. 351-8 », 67 ans pour toutes les générations, le 1er janvier
    # 2020, et non les 66 ans et 2 mois des statuts de 2017 ; quinze trimestres
    # d'avril 2020 à décembre 2023 à 1 %, un à 1,25 %.
    # 21 852,1537 × 1,1625 = 25 403,13 € ; le modèle, 1,25, 19 656,70 €.
    ("1953-01-01", "71.25"): (25_403.13, 1.1625),
    # Né le 1er janvier 1954, pension au 1er avril 2024 : 67 ans le 1er janvier
    # 2021, et non 66 ans et 7 mois ; onze trimestres d'avril 2021 à décembre
    # 2023 à 1 %, un à 1,25 %. 21 482,4313 × 1,1225 = 24 114,03 € ; le modèle,
    # 1,175.
    ("1954-01-01", "70.25"): (24_114.03, 1.1225),
    # Né le 1er janvier 1950, pension au 1er juillet 2024 : 67 ans le 1er
    # janvier 2017, vingt-sept trimestres d'avril 2017 à décembre 2023, « dans
    # la limite de 20 % », et deux à 1,25 %. 23 072,2196 × 1,225 = 28 263,47 € ;
    # le modèle, 1,25.
    ("1950-01-01", "74.5"): (28_263.47, 1.225),
}


def test_la_carcdsf_majore_de_1_pour_cent_les_trimestres_d_avant_2024_depuis_67_ans():
    """Statuts de 2024, article 35, I, a et c (JORFARTI000048880707) ; règlement
    de 2026, article 3, I, a et c (JORFARTI000054435749) : taux plein « à partir
    de l'âge prévu au 1° de l'article L. 351-8 », « l'âge prévu au premier
    alinéa de l'article L. 161-17-2 augmenté de trois années » (LEGIARTI000047452736),
    67 ans pour toutes les générations ; « 1 % par trimestre civil entier
    d'exercice libéral […] accompli avant le 1er janvier 2024, dans la limite
    de 20 % », « 1,25 % par trimestre […] accompli à compter du 1er janvier
    2024, dans la limite de 25 % ». Le modèle servait 1,25 % à tous les
    trimestres, comptés depuis l'âge des statuts de 2017 pour les nés avant
    1955 (corrigé le 14 novembre 2026). Servi par le portage, confronté au témoin des servis."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_DENTISTE, "debut": "20", "naissance": cle[0],
                        "liquidation": cle[1], "sexe": "H", "enfants": "0"}}
           for cle in CARCDSF_MAJOREE_DEPUIS_2024]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    ecarts = {}
    for cle, (montant, coefficient) in CARCDSF_MAJOREE_DEPUIS_2024.items():
        actuel = servis["|".join(cle)]["actuel"]
        [pension] = [p for p in actuel["pensions_par_regime"]
                     if p["regime"] == "carcdsf_complementaire"]
        if (_coefficient(pension["detail"]) != pytest.approx(coefficient)
                or pension["montant"] != pytest.approx(montant, abs=0.005)):
            ecarts[cle] = (_coefficient(pension["detail"]), round(pension["montant"], 2))
    assert ecarts == {}, ecarts


#: (naissance, âge au départ, titre déclaré) : la pension de la CARCDSF par an
#: et son coefficient, autour du 10 janvier 2024. Dentiste au double du salaire
#: moyen depuis ses 20 ans, euros de 2026. Le texte qui liquide ne change pas
#: les points : chaque montant est celui du taux plein (18 506,1845 €,
#: 19 892,6430 €, 21 741,2550 €, 18 512,3406 €) multiplié à la main par le
#: coefficient des statuts en vigueur à la date d'effet.
CARCDSF_AU_1ER_JANVIER_2024 = {
    # Né le 1er octobre 1961, pension au 1er janvier 2024, à 62 ans et 3 mois,
    # l'âge de L. 161-17-2 : cinquante-sept mois avant 67 ans, dix-neuf
    # trimestres entiers, « 1,50 % par trimestre manquant », sans limite :
    # 28,5 %. 18 506,1845 × 0,715 = 13 231,92 €.
    ("1961-10-01", "62.25", ""): (13_231.92, 0.715),
    # Le même, inapte : sans minoration « à partir de l'âge prévu à l'article
    # L. 161-17-2 » ; ancien combattant, que les statuts de 2017 ne nomment
    # pas : la minoration du valide.
    ("1961-10-01", "62.25", "inaptitude"): (18_506.18, 1.0),
    ("1961-10-01", "62.25", "guerre=60"): (13_231.92, 0.715),
    # Né le 1er janvier 1958, pension au 1er janvier 2024, à 66 ans : quatre
    # trimestres, 6 %. 19 892,6430 × 0,94 = 18 699,08 €.
    ("1958-01-01", "66", ""): (18_699.08, 0.94),
    # Né le 1er janvier 1953, pension au 1er janvier 2024, à 71 ans : taux plein
    # à « 66 ans et 2 mois pour les assurés nés à compter du 1er janvier 1953 »,
    # le 1er mars 2019 ; dix-neuf trimestres civils d'exercice, d'avril 2019 à
    # décembre 2023, à 1 %, « dans la limite de 20 % ». 21 741,2550 × 1,19 =
    # 25 872,09 €.
    ("1953-01-01", "71", ""): (25_872.09, 1.19),
    # Né le 1er novembre 1961, pension au 1er février 2024, à 62 ans et 3 mois :
    # les statuts de 2024, « 1,25 % par trimestre manquant […] dans la limite
    # de 15 % ». 18 512,3406 × 0,85 = 15 735,49 €.
    ("1961-11-01", "62.25", ""): (15_735.49, 0.85),
}


def test_la_carcdsf_sert_ses_statuts_de_2017_jusqu_au_9_janvier_2024():
    """Arrêté du 27 décembre 2023 (JORFTEXT000048880697), publié le 9 janvier
    2024 : ni ses articles ni son annexe (JORFARTI000048880707) ne portent de
    date d'application, et il entre en vigueur le lendemain, le 10. Une pension
    qui prend effet le 1er janvier 2024 se liquide donc aux statuts de 2017
    (article 35, JORFARTI000036251928) : « 1,50 % par trimestre manquant » sans
    limite pour les nés depuis 1955, la majoration de 1 % depuis l'âge du taux
    plein de la génération, l'ancien combattant non nommé. Le modèle y servait
    les statuts de 2024, neuf jours trop tôt (corrigé le 14 novembre 2026).
    Servi par le portage, confronté au témoin des servis."""
    from outils_pont import servi_et_fige

    def titre(declare):
        if not declare:
            return {}
        nom, _, valeur = declare.partition("=")
        return {nom: valeur or "oui"}

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_DENTISTE, "debut": "20", "naissance": cle[0],
                        "liquidation": cle[1], "sexe": "H", "enfants": "0",
                        **titre(cle[2])}}
           for cle in CARCDSF_AU_1ER_JANVIER_2024]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    ecarts = {}
    for cle, (montant, coefficient) in CARCDSF_AU_1ER_JANVIER_2024.items():
        actuel = servis["|".join(cle)]["actuel"]
        [pension] = [p for p in actuel["pensions_par_regime"]
                     if p["regime"] == "carcdsf_complementaire"]
        if (_coefficient(pension["detail"]) != pytest.approx(coefficient)
                or pension["montant"] != pytest.approx(montant, abs=0.005)):
            ecarts[cle] = (_coefficient(pension["detail"]), round(pension["montant"], 2))
    assert ecarts == {}, ecarts


# -- la CAVP -------------------------------------------------------------------


@pytest.mark.parametrize("naissance,liquidation,coefficient", [
    # Deux pentes : quatre trimestres à 1,25 % jusqu'à 65 ans, huit à 0,5 %
    # de 65 à 67 ans.
    (1975, 64.0, 0.91),
    (1975, 66.0, 0.98),
    (1960, 62.0, 0.81),
    # 66 ans pour les générations 1953 à 1955 : quatre et quatre.
    (1954, 64.0, 0.93),
    # Avant 2012, 65 ans pour tous et 1,25 % par trimestre, depuis les statuts
    # du 11 mai 2009, en vigueur le 7 juin : né en 1946, parti en 2010.
    (1946, 64.0, 0.95),
    (1975, 67.0, 1.0),
    # Le tableau annexé à l'article 15 par l'arrêté du 23 juin 2011
    # (JORFARTI000024270214) : nés avant le 30 juin 1951 inclus, « 62 ―
    # 15,00 % » ; nés de 1953 à 1955, « 62 ― 17,00 % », et la majoration,
    # « 68 4,00 % » ; les nés avant juillet 1951, « Pas de majoration de
    # pension pour un départ après 65 ans » — l'article 12 de 2011 leur donne
    # une majoration jusqu'à 66 ans, non tranché de 2011 à 2026, le règlement
    # de 2026 suivant le tableau ; depuis 1956, « jusqu'à cet âge augmenté de
    # 3 ans », douze trimestres à 0,5 %.
    (1950, 62.0, 0.85),
    (1955, 62.0, 0.83),
    (1954, 68.0, 1.04),
    (1950, 67.0, 1.0),
    (1960, 70.0, 1.06),
])
def test_la_cavp_minore_a_deux_pentes(simulateur, naissance, liquidation,
                                      coefficient):
    resultat, pensions = _calculer(simulateur, "pharmacien", naissance, liquidation)
    assert resultat.liquidation_ouverte
    assert _coefficient(pensions["cavp_complementaire"].detail) == pytest.approx(
        coefficient)


# -- la CARPV et la CARMF --------------------------------------------------------


@pytest.mark.parametrize("naissance,liquidation,coefficient", [
    (1975, 64.0, 0.95),
    (1945, 64.0, 0.95),
    (1925, 64.0, 0.95),
    (1975, 65.0, 1.0),
])
def test_le_veterinaire_est_minore_jusqu_a_soixante_cinq_ans(
        simulateur, naissance, liquidation, coefficient):
    """« 1,25 % par trimestre manquant avant l'âge de soixante-cinq ans », que
    la durée d'assurance n'annule pas."""
    _, pensions = _calculer(simulateur, "veterinaire", naissance, liquidation)
    assert _coefficient(pensions["carpv_complementaire"].detail) == pytest.approx(
        coefficient)


@pytest.mark.parametrize("naissance,liquidation,coefficient", [
    (1945, 64.0, 0.95),
    # 2012 : deux ans et demi avant 65 ans, trois années, 0,85.
    (1950, 62.5, 0.85),
])
def test_la_carmf_de_2000_a_2016_compte_des_annees_d_age(
        simulateur, naissance, liquidation, coefficient):
    """« 0,75 à 60 ans, 0,80 à 61 ans, 0,85 à 62 ans, 0,90 à 63 ans, 0,95 à
    64 ans » : la durée n'y joue aucun rôle, et la fiche le disait sans que le
    moteur le lise."""
    _, pensions = _calculer(simulateur, "medecin_liberal", naissance, liquidation)
    assert _coefficient(pensions["carmf_complementaire"].detail) == pytest.approx(
        coefficient)


@pytest.mark.parametrize("naissance,liquidation", [(1945, 68.0), (1946, 70.0)])
def test_la_carmf_avant_2017_ne_majore_pas_apres_65_ans(
        simulateur, naissance, liquidation):
    """« Avant réforme », 100 % de 65 à 70 ans (CARMF, réunions de formation
    2018, diapositive 18) : le « différé » de l'article 32 suppose la
    cessation, et le modèle part en cessant."""
    _, pensions = _calculer(simulateur, "medecin_liberal", naissance, liquidation)
    assert _coefficient(pensions["carmf_complementaire"].detail) == pytest.approx(1.0)


# -- la CARPIMKO -----------------------------------------------------------------


def test_la_carpimko_arrete_sa_minoration_a_son_propre_age(simulateur):
    """Né en 1958, taux plein à 66 ans : la décote d'une carrière commencée à
    30 ans s'arrête à seize trimestres, là où l'âge du régime général en
    comptait vingt."""
    _, pensions = _calculer(simulateur, "auxiliaire_medical", 1958, 62.0, debut=30.0)
    assert _coefficient(pensions["carpimko_complementaire"].detail) == pytest.approx(0.80)


def test_la_carpimko_majore_depuis_son_age(simulateur):
    """Née le 15 janvier 1960, taux plein à 66 ans et 8 mois, en septembre 2026,
    pour qui n'a pas la durée du régime de base ; demandée à 67 ans, en janvier
    2027, la pension prend effet « au premier jour du trimestre civil qui suit
    la demande » (règlement de 2026, article 7), le 1er avril 2027 : deux
    trimestres civils entiers d'ajournement, d'octobre 2026 à mars 2027, 2,5 %
    — un seul, 1,25 %, tant que le modèle la servait le 1er février, jusqu'au
    14 novembre 2026. Qui a la durée plus tôt est majoré dès qu'il l'atteint
    (article 12 ter). Le jour se déclare : la date d'effet se compte depuis
    lui."""
    _, pensions = _calculer(simulateur, "auxiliaire_medical", 1960, 67.0, debut=30.0,
                            jour=15)
    assert _coefficient(pensions["carpimko_complementaire"].detail) == pytest.approx(1.025)


@pytest.mark.parametrize("commerce", [False, True])
def test_un_second_metier_ne_retarde_pas_la_majoration_de_la_carpimko(simulateur, commerce):
    """Né en janvier 1962, auxiliaire médical dès dix-neuf ans : à soixante-deux ans et demi, l'âge légal
    de sa génération, il a 174 trimestres pour 169 requis, et la pension est majorée dès lors, jusqu'à
    ses soixante-cinq ans, dix trimestres civils à 1,25 %. Le commerce qu'il tient aussi depuis 2005 n'y
    change rien, une année civile ne valant que quatre trimestres : le modèle comptait deux fois les
    trimestres d'après l'âge légal, et ne trouvait la durée atteinte qu'à soixante-trois ans et trois
    mois."""
    metiers = [Metier(affiliation="auxiliaire_medical", age_debut=19.0)]
    if commerce:
        metiers.append(Metier(affiliation="commercant", age_debut=43.0, cumul=True))
    carriere = Carriere.depuis_parcours(
        annee_naissance=1962, mois_naissance=1, jour_naissance=1, sexe="H", age_liquidation=65.0,
        macro=simulateur.macro, metiers=metiers)
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "carpimko_complementaire")
    assert _coefficient(pension.detail) == pytest.approx(1.125)


def test_l_annee_ou_l_exploitant_cesse_n_avance_pas_la_majoration_de_la_carpimko(simulateur):
    """Né en janvier 1962, auxiliaire médical de janvier 1983 à 2024, puis exploitant agricole : à
    soixante-deux ans et demi, en juillet 2024, il a 166 trimestres pour 169 requis, qu'il atteint en
    avril 2025. De là à son départ, en juillet 2026, cinq trimestres civils à 1,25 %. Les quatre
    trimestres que l'exploitant valide l'année où il cesse, dont deux ne sont pas encore faits, ne
    comptent pas dans la durée d'avant : le modèle la trouvait atteinte dès octobre 2024."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1962, mois_naissance=1, jour_naissance=1, sexe="H", age_liquidation=64.5,
        macro=simulateur.macro, metiers=[
            Metier(affiliation="auxiliaire_medical", age_debut=21.0),
            Metier(affiliation="exploitant_agricole", age_debut=63.0)])
    pension = next(p for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
                   if p.regime == "carpimko_complementaire")
    assert _coefficient(pension.detail) == pytest.approx(1.0625)


def test_la_majoration_de_la_carpimko_part_du_mois_ou_la_duree_est_atteinte(simulateur):
    """Né en juin 1960, auxiliaire médical depuis avril 1981 : trois trimestres en 1981 et 164 de 1982 à
    2022, les 167 de sa génération, qu'il a le 1er janvier 2023, sept mois après son âge légal. Parti le
    1er octobre 2023, il a trois trimestres civils entiers d'ajournement à 1,25 %. Le modèle cherchait la
    durée de trois mois en trois mois depuis l'âge légal, ne la trouvait qu'en mars 2023, et perdait un
    trimestre."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1960, mois_naissance=6, jour_naissance=1, sexe="H", age_liquidation=63 + 4 / 12,
        macro=simulateur.macro,
        metiers=[Metier(affiliation="auxiliaire_medical", age_debut=20 + 10 / 12)])
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.trimestres_valides == 170
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "carpimko_complementaire")
    assert _coefficient(pension.detail) == pytest.approx(1.0375)


def test_la_majoration_de_la_carpimko_suit_le_chomage_dont_la_moitie_de_l_annee_est_validee(simulateur):
    """Né en mars 1957, installé en décembre 1978, au chômage non indemnisé en 2018 et en 2020 : six trimestres en
    tout, quatre puis deux, ceux du début de 2020. Il a 164 trimestres fin 2019 et les 166 de sa génération le
    1er juillet 2020. Il demande en décembre 2024 : sa pension commence le 1er janvier 2025, premier jour du
    trimestre civil qui suit (statuts d'août 2022, article 13), après dix-huit trimestres civils entiers
    d'ajournement, du troisième de 2020 au quatrième de 2024 ; le modèle étalait les deux de 2020 sur l'année,
    et en comptait deux de moins."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1957, mois_naissance=3, jour_naissance=1, sexe="H", age_liquidation=67.75,
        macro=simulateur.macro, metiers=[Metier(affiliation="auxiliaire_medical", age_debut=21.75)],
        interruptions={2018: "chomage_non_indemnise", 2020: "chomage_non_indemnise"})
    assert [ligne.trimestres_valides for ligne in carriere.lignes if ligne.annee in (2018, 2020)] == [4, 2]
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == "carpimko_complementaire")
    assert _coefficient(pension.detail) == pytest.approx(1.0 + 18 * 0.0125)


#: Ce que le modèle ne porte pas d'une version lue de la CARPIMKO, et que sa
#: fiche déclare : les statuts du 31 juillet 2015 entrent en vigueur le
#: 3 octobre 2015, la table `carpimko_2016` le 1er janvier 2016
#: (`liquidation_regime_par_regime`, l'âge de la complémentaire sans la base).
CARPIMKO_HORS_DU_MODELE = {("statuts_de_2015", "2015-10-03", "2016-01-01")}


@pytest.mark.parametrize("fiche,date_qui_decide", [
    ("carpimko_ages_2015", "liquidation.date_effet"),
    ("carpimko_assiette_2026", "revenu.annee"),
])
def test_chaque_version_de_la_carpimko_est_portee_par_le_modele(
        simulateur, fiche, date_qui_decide):
    """Lues au droit le 5 novembre 2026 (action 130) : statuts de 1984
    (articles 10 à 12, LEGI), de 2015, de 2019 et de 2024, règlement de 2026,
    pour les âges ; décret n° 84-143, article 2, rédaction du décret
    n° 2025-1076, pour l'assiette. Chaque premier du mois de 1984 à 2040 que
    couvre une version, la période qui liquide une pension prenant effet ce
    jour — ou, pour l'assiette, la période de l'année du revenu — porte chacun
    des paramètres que la version lit, hors de ce que la fiche déclare
    (`CARPIMKO_HORS_DU_MODELE`). Les écarts au texte que ces paramètres ne
    disent pas — la durée qui annule l'abattement, l'âge seul de 1984, les
    4 % par année des générations 1955 et antérieures de 2015 à 2024 — sont
    déclarés dans les fiches ; la date d'effet au trimestre civil, corrigée le
    14 novembre 2026, a son paramètre et ses essais
    (`tests/test_sections_liberales.py`)."""
    _chaque_version_est_portee(simulateur, "carpimko_complementaire", fiche,
                               date_qui_decide, CARPIMKO_HORS_DU_MODELE, 1984)


#: Ce que le modèle ne porte pas d'une version de la CAVP, et que sa fiche
#: déclare : la période de 2009 sert la règle des statuts du 11 mai 2009 dès
#: le 1er janvier 2009, quand ils n'entrent en vigueur que le 7 juin ; celle
#: de 2012, les deux pentes et la majoration de l'arrêté du 23 juin 2011, en
#: vigueur le 30 juin 2011 — sans effet sur aucune pension de 2011 dans la
#: lecture du tableau annexé, nul né après le 30 juin 1951 n'ayant alors
#: soixante-cinq ans, ni né après 1952 l'âge d'ouverture ; l'article 12 majore
#: aussi les nés jusqu'au 30 juin 1951, ce que la fiche déclare non tranché.
CAVP_HORS_DU_MODELE = {("statuts_d_avant_2009", "2009-01-01", "2009-06-07"),
                       ("statuts_de_2011", "2011-06-30", "2012-01-01")}


def test_chaque_version_de_la_cavp_est_portee_par_le_modele(simulateur):
    """Lue au droit le 5 novembre 2026 (action 130) : statuts du 11 mai 2009,
    articles 12, 14, 15 et 17 ; leurs articles 12 et 15 récrits par l'arrêté du
    23 juin 2011, son annexe à l'article 15 comprise ; l'article 15 récrit par
    l'arrêté du 19 décembre 2023 ; règlement de 2026, articles 8, 12, 14 et 15.
    Chaque premier du mois de 1949 à 2040, la période qui liquide une pension
    prenant effet ce jour porte les paramètres que chaque version lit, hors de
    ce que la fiche déclare (`CAVP_HORS_DU_MODELE`). L'écart que ces
    paramètres ne disent pas — la valeur de service par génération — est
    déclaré dans la fiche ; la carrière longue depuis 2024, corrigée le
    14 novembre 2026, y est un paramètre, et la date d'effet au trimestre
    civil, corrigée le même jour, a le sien et ses essais
    (`tests/test_sections_liberales.py`)."""
    _chaque_version_est_portee(simulateur, "cavp_complementaire",
                               "cavp_minoration_deux_pentes", "liquidation.date_effet",
                               CAVP_HORS_DU_MODELE, 1949)


@pytest.mark.parametrize("regime,fiche,date_qui_decide,depuis", [
    ("carmf_complementaire", "carmf_asv_minoration_enfants", "liquidation.date_effet", 1949),
    ("asv_conventionnes", "carmf_asv_minoration_enfants", "liquidation.date_effet", 1972),
    ("asv_conventionnes", "asv_medecins_ajustement", "revenu.annee", 1949),
])
def test_chaque_version_de_la_carmf_est_portee_par_le_modele(
        simulateur, regime, fiche, date_qui_decide, depuis):
    """Lue au droit le 6 novembre 2026 (action 130) : l'article 15 des statuts
    du régime complémentaire et l'article 12 de ceux de l'ASV, récrits par les
    arrêtés des 30 novembre et 1er décembre 2016, puis par ceux du 22 mars
    2017 et du 21 février 2024 ; le règlement de 2026, I, articles 2, 23 et
    24, et III, articles 2 et 8 ; le décret n° 2011-1644, articles 1er à 3 et
    9. Avant 2017, des statuts que le Journal officiel ne publie pas, et la
    règle que la caisse en donne en 2008 et en 2015. Chaque premier du mois de
    1949 à 2040, ou de 1972 à l'ASV, qui naît cette année-là, la période qui
    liquide une pension prenant effet ce jour — ou celle de l'année du revenu —
    porte les paramètres que chaque version lit.
    L'écart que ces paramètres ne disent pas — le revenu de l'avant-dernière
    année — est déclaré dans la fiche ; l'âge légal de janvier à mars 2017,
    corrigé le 14 novembre 2026, a son paramètre et ses essais
    (`CARMF_AU_TEXTE_DE_JANVIER_A_MARS_2017`), comme la date d'effet au
    trimestre civil de la complémentaire, corrigée le même jour
    (`tests/test_sections_liberales.py`)."""
    _chaque_version_est_portee(simulateur, regime, fiche, date_qui_decide, set(), depuis)


#: Ce que l'article 15 des statuts du régime complémentaire de la CARMF et
#: l'article 12 de ceux de l'ASV servent depuis le 30 mars 2017, lu au texte,
#: joué dans les deux moteurs sur la requête du formulaire (médecin libéral,
#: entré à 22 ans, deux salaires moyens) : (naissance, âge demandé) → le
#: coefficient que dit le détail des deux régimes. « 1,25 % par trimestre
#: séparant le premier jour du trimestre civil suivant celui où le médecin
#: atteint [62 ans] de la date d'effet », « réduit à 0,75 % » du premier jour
#: du trimestre civil qui suit ses 65 ans, rien au-delà de celui qui suit ses
#: 70 ans.
CARMF_AU_TEXTE = {
    # Né le 10 mars 1955 : 62 ans le 10 mars 2017, le 1er avril 2017 ; parti à
    # 64 ans, la pension le 1er avril 2019 : 8 trimestres × 1,25 % = 10 %.
    ("1955-03-10", "64"): "coefficient de majoration 1.1000",
    # Né le 10 mars 1952 : du 1er avril 2014 au 1er avril 2017 (65 ans le 10
    # mars 2017), 12 × 1,25 % = 15 % ; parti à 65 ans et un mois, la pension le
    # 1er mai 2017 : aucun trimestre entier à 0,75 %.
    ("1952-03-10", "65.0833"): "coefficient de majoration 1.1500",
    # Né le 10 mars 1950 : du 1er avril 2012 au 1er avril 2015, 12 × 1,25 % ;
    # du 1er avril 2015 au 1er avril 2020 (70 ans), 20 × 0,75 % ; 30 %, quel
    # que soit le départ au-delà, ici le 1er avril 2021.
    ("1950-03-10", "71"): "coefficient de majoration 1.3000",
}


#: Du 1er janvier au 29 mars 2017, les mêmes articles, dans la rédaction des
#: arrêtés des 30 novembre et 1er décembre 2016 (JORFARTI000033521562,
#: JORFARTI000033538061), majorent « après cet âge », celui du premier alinéa
#: de L. 351-1 : l'âge légal de la génération (D. 161-2-1-9,
#: LEGIARTI000025089933), non 62 ans, que l'arrêté du 22 mars 2017, en vigueur
#: le 30 mars, écrit sans rétroagir (JORFARTI000034298521). Ligne 13 de la
#: file des corrections (action 130), posée à la main : (naissance, âge
#: demandé, et ses mois quand il ne s'écrit pas en décimales exactes).
CARMF_AU_TEXTE_DE_JANVIER_A_MARS_2017 = {
    # Née le 10 mars 1952 : 60 ans et 9 mois le 10 décembre 2012, le décompte
    # part du 1er janvier 2013 ; la pension le 1er janvier 2017, avant ses 65
    # ans : 16 trimestres × 1,25 % = 20 %.
    ("1952-03-10", "64.75"): "coefficient de majoration 1.2000",
    # La même, la pension le 1er mars 2017, dernière date d'effet de cette
    # rédaction : deux mois de plus ne font pas un trimestre, 20 % encore.
    ("1952-03-10", "64", "11"): "coefficient de majoration 1.2000",
    # La même, la pension le 1er avril 2017, sous l'arrêté du 22 mars : de
    # 62 ans, du 1er avril 2014 au 1er avril 2017, 12 × 1,25 % = 15 %.
    ("1952-03-10", "65"): "coefficient de majoration 1.1500",
    # Né le 10 mars 1948 : 60 ans le 10 mars 2008, du 1er avril 2008 au 1er
    # avril 2013 (65 ans le 10 mars 2013), 20 × 1,25 % ; puis 15 × 0,75 %
    # jusqu'au 1er janvier 2017 : 25 % + 11,25 % = 36,25 %.
    ("1948-03-10", "68.75"): "coefficient de majoration 1.3625",
    # Né le 10 août 1951 : 60 ans et 4 mois le 10 décembre 2011, du 1er
    # janvier 2012 ; 65 ans le 10 août 2016, 0,75 % du 1er octobre 2016 ; la
    # pension le 1er janvier 2017 : 19 × 1,25 % + 1 × 0,75 % = 24,5 %.
    ("1951-08-10", "65", "4"): "coefficient de majoration 1.2450",
}


#: Les mêmes articles comptent du « premier jour du trimestre civil suivant
#: celui où le médecin atteint cet âge » à la date d'effet, et non du mois où
#: l'âge est atteint : né le premier jour d'un trimestre civil, ce trimestre-là
#: ne compte pas ; né un autre jour, les mois qui séparent l'âge du trimestre
#: civil suivant non plus. Le passage à 0,75 % se lit de même au trimestre
#: civil qui suit les 65 ans. Ligne 18 de la file des corrections (action
#: 130), posée à la main depuis le texte (JORFARTI000033521562,
#: JORFARTI000033538061, JORFARTI000034298521).
CARMF_AU_TRIMESTRE_CIVIL = {
    # Né le 1er janvier 1958 : 62 ans le 1er janvier 2020, le décompte part du
    # 1er avril 2020 ; 65 ans le 1er janvier 2023, 0,75 % du 1er avril 2023 ;
    # la pension le 1er janvier 2025 : 12 × 1,25 % + 7 × 0,75 % = 20,25 %.
    ("1958-01-01", "67"): "coefficient de majoration 1.2025",
    # Né le 10 février 1955 : 62 ans le 10 février 2017, du 1er avril 2017 ; la
    # pension le 1er mars 2019, vingt-trois mois après : 7 × 1,25 % = 8,75 %.
    ("1955-02-10", "64"): "coefficient de majoration 1.0875",
    # Né le 10 septembre 1951, pension au 1er janvier 2017, de l'âge légal :
    # 60 ans et 4 mois le 10 janvier 2012, du 1er avril 2012 ; 65 ans le
    # 10 septembre 2016, 0,75 % du 1er octobre 2016 : 18 × 1,25 % + 1 × 0,75 %
    # = 23,25 %.
    ("1951-09-10", "65.25"): "coefficient de majoration 1.2325",
    # Né le 1er janvier 1950 : du 1er avril 2012 au 1er avril 2015, 12 ×
    # 1,25 % ; puis jusqu'au 1er avril 2020, premier jour du trimestre civil
    # qui suit ses 70 ans, 20 × 0,75 % ; 30 %, la pension le 1er avril 2021.
    ("1950-01-01", "71.25"): "coefficient de majoration 1.3000",
}


@pytest.mark.parametrize("au_texte", [
    CARMF_AU_TEXTE, CARMF_AU_TEXTE_DE_JANVIER_A_MARS_2017, CARMF_AU_TRIMESTRE_CIVIL,
], ids=["depuis_le_30_mars_2017", "de_janvier_a_mars_2017", "au_trimestre_civil"])
def test_la_carmf_sert_ses_coefficients_dans_les_deux_moteurs(au_texte):
    from outils_pont import servi_et_fige

    requete = {
        "age_reference": "fixe_apres_bascule", "bascule": "2026",
        "conversion_acquis": "reference", "debut": "22", "emploi": "cor_2026",
        "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
        "primes": "0", "profil": "plat", "projection": "cor_reference",
        "salaire": "2", "sexe": "H", "stock": "prix", "table": "unisexe",
        "statut": "medecin_liberal",
    }
    cas = [{"cle": "|".join(cle),
            "requete": {**requete, "naissance": cle[0], "liquidation": cle[1],
                        **({"liquidation_mois": cle[2]} if len(cle) > 2 else {})}}
           for cle in au_texte]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    for cle, coefficient in au_texte.items():
        pensions = {p["regime"]: p for p in servis["|".join(cle)]["actuel"]["pensions_par_regime"]}
        for regime in ("carmf_complementaire", "asv_conventionnes"):
            assert coefficient in pensions[regime]["detail"], (
                cle, regime, pensions[regime]["detail"])


# -- les écarts de la relecture R-E7, corrigés (action 130, E6-bis) ---------------


def _a_plat(texte: str) -> str:
    """Un texte sans guillemets, ses espaces ramenées à une : la forme où une
    citation de la fiche et le texte de l'index se comparent."""
    import re

    return " ".join(re.sub(r"[«»\"]", " ", texte).split())


def _chaines(valeur):
    """Toutes les chaînes d'une fiche, à plat."""
    if isinstance(valeur, str):
        yield valeur
    elif isinstance(valeur, dict):
        for sous in valeur.values():
            yield from _chaines(sous)
    elif isinstance(valeur, (list, tuple)):
        for sous in valeur:
            yield from _chaines(sous)


def _textes_cites(fiche: dict) -> dict[str, str]:
    """Pour chaque identifiant que la fiche cite (ses versions et ses textes
    sans effet), les citations et les motifs mis bout à bout, à plat."""
    cites: dict[str, str] = {}
    for version in fiche.get("versions") or []:
        for texte in version.get("textes") or []:
            cites[texte["id"]] = cites.get(texte["id"], "") + " " + _a_plat(texte.get("citation") or "")
    for texte in fiche.get("textes_sans_effet") or []:
        cites[texte["id"]] = cites.get(texte["id"], "") + " " + _a_plat(texte.get("motif") or "")
    return cites


#: Ce que l'index JORF dit, lu le 6 novembre 2026 (index à jour au 3 novembre),
#: mot pour mot : l'article 12 ter des statuts de l'ASV, que l'arrêté du 28
#: septembre 2011 nomme et que celui du 1er décembre 2016 abroge, et l'article
#: 41 de la complémentaire, son jumeau pour la réversion.
DU_JORF_SUR_L_ARTICLE_12_TER = {
    "JORFARTI000024612007": (
        "Article 12 ter Au premier alinéa de l'article 12 ter, les mots : « dès l'âge de 60 "
        "ans » sont remplacés par les mots : « dès l'âge prévu à l'article L. 161-17-2 du "
        "code de la sécurité sociale »"),
    "JORFARTI000033538061": (
        "4° L'article 12 ter est abrogé ; 5° L'article 15 est ainsi modifié : a. Au dernier "
        "alinéa, les mots : « au titre de l'article 12 ter » sont remplacés par les mots : "
        "« avant le 1er janvier 2017 »"),
    "JORFARTI000033521562": (
        "4° L'article 41 est ainsi modifié : a) Au deuxième alinéa, les mots : « demandé la "
        "liquidation de ses droits par anticipation au titre de l'article 15 » sont "
        "remplacés par les mots : « liquidé ses droits par anticipation avant le 1er "
        "janvier 2017 au titre de l'article 15 »"),
}

#: Le rectificatif du 8 août 2026 (JORFARTI000054642802), tout ce qu'il dit.
RECTIFICATIF_DU_8_AOUT_2026 = (
    "Dans l'annexe, au lieu de lire : « Article 6 « Chapitre 2 « Médecins en cumul "
    "activité/retraite « Le conseil d'administration détermine, chaque année, la valeur "
    "du point de retraite. », lire : « Article 6 « Le conseil d'administration détermine, "
    "chaque année, la valeur du point de retraite. « Chapitre 2 « Médecins en cumul "
    "activité/retraite »")


def test_la_fiche_de_la_carmf_cite_l_article_12_ter_de_l_asv():
    """R-E7, point 5 : l'ASV avait, avant 2017, un article 12 ter, que
    l'arrêté du 28 septembre 2011 récrit (« dès l'âge de 60 ans ») et que celui
    du 1er décembre 2016 abroge ; sa réversion le citait, comme celle de la
    complémentaire citait la liquidation par anticipation de l'article 15. La
    fiche cite ces trois phrases, mot pour mot, à leur place."""
    from retraite_notionnelle.noyau import carte

    cites = _textes_cites(carte.fiches()["carmf_asv_minoration_enfants"])
    for identifiant, phrase in DU_JORF_SUR_L_ARTICLE_12_TER.items():
        assert _a_plat(phrase) in cites.get(identifiant, ""), identifiant


def test_le_rectificatif_du_8_aout_2026_est_lu_et_sans_effet():
    """R-E7, point 3 : l'index porte l'article du rectificatif ; il ne déplace
    qu'un intitulé de chapitre, et la fiche ne le dit plus « pas lu »."""
    from retraite_notionnelle.noyau import carte

    fiche = carte.fiches()["carmf_asv_minoration_enfants"]
    sans_effet = {t["id"] for t in fiche["textes_sans_effet"]}
    assert "JORFARTI000054642802" in sans_effet
    assert _a_plat(RECTIFICATIF_DU_8_AOUT_2026) in _textes_cites(fiche)["JORFARTI000054642802"]
    approximations = _a_plat(" ".join(_chaines(fiche["approximations"])))
    assert "Le rectificatif du 8 août 2026 n'est pas lu" not in approximations
    assert "JORFTEXT000054642801" not in approximations
    assert not any("rectificatif" in a for a in _chaines(fiche["sources"]["a_relire"]))


def test_l_age_legal_des_nes_en_1964_est_celui_de_l_161_17_2():
    """R-E7, point 4 : pour les pensions prenant effet depuis le 1er septembre
    2026, L. 161-17-2, rédaction de la loi n° 2025-1403 (LEGIARTI000053280889),
    fixe « 3° Soixante-deux ans et neuf mois, pour les assurés nés entre le 1
    er janvier 1963 et le 31 mars 1965 » ; D. 161-2-1-9, 10°, qui disait 63
    ans, n'est plus le texte. La fiche cite le premier ; le modèle ouvre déjà
    à 62 ans et 9 mois (62,75) les nés en 1964, non à 62,5 — dans les deux
    moteurs —, si bien que les cas de la fiche, partis à 63 ans et au-delà,
    n'en changent pas."""
    from outils_pont import servi_et_fige
    from retraite_notionnelle.noyau import carte

    fiche = carte.fiches()["carmf_asv_minoration_enfants"]
    tout = _a_plat(" ".join(_chaines(fiche)))
    assert "LEGIARTI000053280889" in tout
    assert _a_plat("3° Soixante-deux ans et neuf mois, pour les assurés nés entre le 1 er "
                   "janvier 1963 et le 31 mars 1965") in tout

    requete = {
        "age_reference": "fixe_apres_bascule", "bascule": "2026",
        "conversion_acquis": "reference", "debut": "22", "emploi": "cor_2026",
        "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
        "primes": "0", "profil": "plat", "projection": "cor_reference",
        "salaire": "2", "sexe": "H", "stock": "prix", "table": "unisexe",
        "statut": "medecin_liberal", "naissance": "1964-05-10",
    }
    ages = ("62.5", "62.75", "63")
    servis, refus = servi_et_fige(
        [{"cle": age, "requete": {**requete, "liquidation": age}} for age in ages])
    assert refus == {}, refus
    assert [servis[age]["actuel"]["liquidation_ouverte"] for age in ages] == [False, True, True]
    assert servis["62.75"]["actuel"]["motif_ouverture"] == "age_legal"


def test_l_ajustement_de_l_avant_derniere_annee_se_chiffre_a_la_main():
    """R-E7, point 7. Exercice 2026, taux de 4 % (décret n° 2011-1644, article
    2, rédaction du décret n° 2025-1076), forfait total 5 751 € (3 × 1 917 €),
    valeur de service de 11,82 € (article 4, II, 3°). Revenu de 40 000 € en
    2024, que le décret prend (« la deuxième année précédant »), de 42 000 € en
    2026, que le modèle prend. Le décret : 18 × 1 600 / 5 751 = 5,0078 points,
    5,01 arrondis. Le modèle : 18 × 1 680 / 5 751 = 5,2582. L'assiette seule :
    18 × 80 / 5 751 = 0,2504 point, 0,2504 × 11,82 = 2,96 € de pension par
    exercice. Les 0,2482 point qu'on avait (5,2582 − 5,01) mêlaient à
    l'assiette l'arrondi du décret, 5,0078 → 5,01 (0,0022 point, 0,03 €), et
    faisaient 2,93 €."""
    from fractions import Fraction as F

    from retraite_notionnelle.noyau import carte

    forfait, taux, valeur = 3 * 1917, F(4, 100), F(1182, 100)
    decret = 18 * taux * 40_000 / forfait
    modele = 18 * taux * 42_000 / forfait
    assiette = modele - decret
    assert (round(float(decret), 4), round(float(modele), 4)) == (5.0078, 5.2582)
    assert round(float(assiette), 4) == 0.2504
    assert round(float(assiette * valeur), 2) == 2.96
    arrondi = F(501, 100) - decret
    assert round(float(arrondi), 4) == 0.0022 and round(float(arrondi * valeur), 2) == 0.03
    assert round(float(modele - F(501, 100)), 4) == 0.2482
    assert round(float((modele - F(501, 100)) * valeur), 2) == 2.93

    premiere = carte.fiches()["asv_medecins_ajustement"]["approximations"][0]
    assert "0,2504" in premiere["ecart"] and "0,2504 × 11,82 = 2,96 €" in premiere["effet"]
    assert "2,93" not in premiere["effet"]
    assert "0,2482" not in premiere["effet"]


def test_la_fiche_de_l_ajustement_cite_l_arrete_du_7_janvier_2025():
    """R-E7, point 8 : l'arrêté du 7 janvier 2025 (JORFARTI000050962838), IV,
    statuts de l'ASV, 3°, dit « l'avant dernière année » à l'article 8, dont
    le contenu n'est pas publié ; le décret n° 2011-1644 prime, et
    l'approximation demeure."""
    from retraite_notionnelle.noyau import carte

    fiche = carte.fiches()["asv_medecins_ajustement"]
    tout = _a_plat(" ".join(_chaines(fiche)))
    assert "JORFARTI000050962838" in tout
    assert _a_plat("3° Au premier alinéa de l'article 8, les mots : « l'année » sont "
                   "remplacés par les mots : « l'avant dernière année »") in tout


def _chaque_version_est_portee(simulateur, regime, fiche, date_qui_decide, hors_du_modele,
                               depuis):
    """Chaque premier du mois depuis ``depuis`` jusqu'en 2040 que couvre une
    version de la fiche, la période du régime qui liquide une pension prenant
    effet ce jour — ou, sur l'année du revenu, la période de cette année —
    porte chacun des paramètres que la version lit, hors de ``hors_du_modele``
    (version, premier jour, jour de fin exclu)."""
    from datetime import date

    from retraite_notionnelle.noyau import carte

    caisse = simulateur.catalogue[regime]
    versions = carte.fiches()[fiche].get("versions") or []
    assert versions
    for version in versions:
        lus = {cle: tuple(valeur) if isinstance(valeur, list) else valeur
               for cle, valeur in ((version.get("contenu") or {}).get("parametres") or {}).items()}
        debut, fin = version["bornes"][date_qui_decide]
        jour = max(debut or date(depuis, 1, 1), date(depuis, 1, 1))
        while jour < (fin or date(2041, 1, 1)):
            hors = any(v == version["id"] and date.fromisoformat(d) <= jour < date.fromisoformat(f)
                       for v, d, f in hors_du_modele)
            if lus and not hors:
                periode = (caisse.a_la_date(jour.isoformat())
                           if date_qui_decide == "liquidation.date_effet"
                           else caisse.de_l_annee(jour.year)[0])
                assert {cle: getattr(periode, cle) for cle in lus} == lus, (version["id"], jour)
            jour = date(jour.year + jour.month // 12, jour.month % 12 + 1, 1)


# -- trois enfants ---------------------------------------------------------------


@pytest.mark.parametrize("statut", [
    "medecin_liberal", "chirurgien_dentiste_ou_sage_femme", "pharmacien",
    "auxiliaire_medical", "veterinaire",
])
def test_trois_enfants_majorent_toute_la_pension_en_2027(simulateur, statut):
    """En 2027, la base (L. 643-1-1) et chaque complémentaire majorent de 10 %.

    Les prestations complémentaires de vieillesse des auxiliaires médicaux
    n'ont aucune majoration que le guide de la CNAVPL nomme (2025, p. 95-96) :
    elles restent hors du compte.
    """
    resultat, pensions = _calculer(simulateur, statut, 1960, 67.0, sexe="F",
                                   enfants=3)
    majoration = sum(a.montant for a in resultat.avantages_appliques
                     if a.code == "majoration_enfants")
    majorees = [p.montant for code, p in pensions.items()
                if code != "asv_auxiliaires_medicaux"]
    assert majoration == pytest.approx(0.10 * sum(majorees))


def test_trois_enfants_majoraient_deja_les_complementaires_du_medecin(simulateur):
    """En 2010, la base ne majorait pas encore ; la CARMF (1964) et l'ASV
    (1981) le faisaient."""
    resultat, pensions = _calculer(simulateur, "medecin_liberal", 1945, 65.0,
                                   sexe="F", enfants=3)
    majoration = sum(a.montant for a in resultat.avantages_appliques
                     if a.code == "majoration_enfants")
    assert majoration == pytest.approx(0.10 * (pensions["carmf_complementaire"].montant
                                               + pensions["asv_conventionnes"].montant))


# -- l'âge du droit ---------------------------------------------------------------


@pytest.mark.parametrize("statut,naissance,age", [
    ("officier_ministeriel", 1955, 62.0),
    ("auxiliaire_medical", 1955, 62.0),
    ("pharmacien", 1950, 60.0),
])
def test_une_complementaire_qui_a_ses_ages_n_ouvre_pas_le_droit(
        simulateur, statut, naissance, age):
    """La CAVOM et la CARPIMKO s'ouvrent à 60 ans aux générations d'avant
    1956 ; le droit, lui, s'ouvre à l'âge du régime de base. Les règles d'âge
    des cas types proposaient soixante ans que le calcul refusait."""
    carriere = simulateur.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=statut,
        age_debut=22.0, age_liquidation=64.0)
    actuel = simulateur.scenario_actuel
    assert ouvrir.age_ouverture_droit(actuel, carriere) == pytest.approx(age)
    # Et le taux plein de la carrière est celui de la base, non les 65 ans de
    # la complémentaire.
    assert ouvrir.age_taux_plein_droit(actuel, carriere) >= age


# -- la CARMF : la dispense des deux premières années (action 130, la file) --------

REQUETE_DE_MEDECIN = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "liquidation": "67", "primes": "0", "profil": "plat",
    "projection": "cor_reference", "salaire": "2", "sexe": "F", "stock": "prix",
    "table": "unisexe", "statut": "medecin_liberal",
}

#: (naissance, âge du début d'exercice) : la retraite complémentaire que la
#: CARMF sert à 67 ans, par an, en euros de 2026.
DEBUTS_A_LA_CARMF = {
    # Née le 1er janvier 2001, installée le 1er janvier 2027, à 26 ans : 2027 et
    # 2028, ses deux premières années d'exercice, sont dispensées, sans points.
    # Posé à la main (note `130/2026-11-06-e10-decret-2026-418.md`) : le modèle
    # servait 990 651,9421 € de cotisations revalorisées, dont 20 997,0503 € de
    # 2027 (0,118 × 87 370,5656 € l'année même, × 2,0366) et 21 141,5017 € de
    # 2028 ; 990 651,9421 − 42 138,5520 = 948 513,3901 ; × 0,0448 =
    # 42 493,3999 ; × 1,2025 = 51 098,31 €. Née le premier jour d'un trimestre
    # civil, sa majoration part du 1er avril 2063 : douze trimestres à 1,25 %,
    # sept à 0,75 % jusqu'au 1er janvier 2068, 1,2025 et non 1,21 (ligne 18 de
    # la file, corrigée le 14 novembre 2026 ; 51 417,01 € jusque-là). Sans la
    # dispense : 990 651,9421 × 0,0448 × 1,2025 = 53 368,40 €, 2 270,09 € de
    # plus.
    ("2001-01-01", "26"): 51_098.31,
    # Née le 1er janvier 1987, installée le 1er janvier 2027, le jour de ses
    # 40 ans : elle a « atteint l'âge de 40 ans », rien n'est dispensé, et la
    # pension reste celle d'avant la correction de la dispense, 26 389,47 € au
    # coefficient 1,21, soit, à 1,2025 (ligne 18) : 26 389,47 / 1,21 × 1,2025.
    ("1987-01-01", "40"): 26_225.90,
    # Née le 1er janvier 1986, installée le 1er janvier 2025, à 39 ans : ses
    # deux premières années, 2025 et 2026, précèdent les cotisations que
    # l'article 4 du 1er juillet 2026 dispense de façon prouvée ; la pension
    # reste celle d'avant la correction de la dispense (limite déclarée à la
    # fiche), 26 506,51 € au coefficient 1,21, soit, à 1,2025 (ligne 18) :
    # 26 506,51 / 1,21 × 1,2025.
    # Depuis le 20 novembre 2026, 2025 et 2026 achètent des points au prix de
    # la caisse, au lieu du rendement : 26 346,40 €, 4,19 € de plus.
    ("1986-01-01", "39"): 26_346.40,
}


@pytest.fixture(scope="module")
def debuts_a_la_carmf():
    """Chaque cas, servi par le portage et confronté au
    témoin des servis (``servi_et_fige``)."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_MEDECIN, "naissance": cle[0], "debut": cle[1]}}
           for cle in DEBUTS_A_LA_CARMF]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    return {cle: {p["regime"]: p for p in servi["actuel"]["pensions_par_regime"]}
            for cle, servi in servis.items()}


@pytest.mark.parametrize("cle", DEBUTS_A_LA_CARMF,
                         ids=["|".join(cle) for cle in DEBUTS_A_LA_CARMF])
def test_la_carmf_dispense_sans_points_les_deux_premieres_annees_d_exercice(
        debuts_a_la_carmf, cle):
    """Décret n° 49-579, article 4, I, dans la rédaction du décret n° 2026-418
    (article 3), en vigueur le 1er juillet 2026 (LEGIARTI000054168136) : « Tout
    médecin obligatoirement affilié à la caisse est dispensé du paiement de la
    cotisation afférente au présent régime pendant les deux premières années
    d'exercice de la profession libérale si cet exercice débute alors qu'il
    n'a pas atteint l'âge de 40 ans. » Article 4-1, II (LEGIARTI000054168116) :
    « Les cotisations ou fractions de cotisations ayant fait l'objet d'une
    dispense au titre des I à III de l'article 4 ne donnent pas lieu à
    acquisition de points. » Jusqu'au 14 novembre 2026, le modèle faisait
    cotiser et acquérir ces deux années."""
    carmf = debuts_a_la_carmf["|".join(cle)]["carmf_complementaire"]
    assert carmf["montant"] == pytest.approx(DEBUTS_A_LA_CARMF[cle], abs=0.005)


@pytest.mark.photo
def test_la_dispense_de_la_carmf_retire_2_270_euros_a_la_medecin_de_26_ans(
        debuts_a_la_carmf):
    """Au cas posé, les cotisations revalorisées tombent de 990 652 € à
    948 513 €, et la pension de 53 368,40 € à 51 098,31 € : 2 270,09 € par an
    (53 701,26 €, 51 417,01 € et 2 284,25 € tant que le modèle comptait un
    trimestre de majoration de trop, jusqu'à la ligne 18 de la file).
    La base et l'ASV, que l'article ne vise pas, ne bougent pas. L'ASV, que
    le modèle servait 44 511,19 €, est depuis le 14 novembre 2026 à la valeur
    de service de 2026 portée aux prix, et non plus à celle de 2025 (1,75 % de
    hausse en 2026) : 44 511,19 / 1,0175 = 43 745,64 € au coefficient 1,21,
    soit, à 1,2025 (ligne 18) : 43 745,64 / 1,21 × 1,2025 = 43 474,49 €.
    Depuis le 22 décembre 2026, le plafond d'ajustement de 2026 est de 9,5
    points (décret n° 2026-1179, article 8) : quarante et une années au
    plafond, 41 × 36,5 = 1 496,5 points et non plus 41 × 36 = 1 476, soit
    43 474,49 × 1 496,5 / 1 476 = 44 078,30 €."""
    pensions = debuts_a_la_carmf["2001-01-01|26"]
    assert "cotisations revalorisées 948,513 €" in pensions["carmf_complementaire"]["detail"]
    assert 53_368.40 - pensions["carmf_complementaire"]["montant"] == pytest.approx(
        2_270.09, abs=0.005)
    assert pensions["asv_conventionnes"]["montant"] == pytest.approx(44_078.30, abs=0.005)
    assert pensions["cnavpl"]["montant"] == pytest.approx(31_730.21, abs=0.005)


def _versees_au_compte(naissance: str, debut: str, annee: int,
                       requete: dict = REQUETE_DE_MEDECIN) -> dict:
    """Les cotisations de l'année que le compte notionnel reçoit, régime par
    régime, rendues par le portage et confrontées au témoin du droit
    (``droit_et_fige``)."""
    from outils_pont import Saisies, droit_et_fige
    from retraite_notionnelle import pont

    requete = {**requete, "naissance": naissance, "debut": debut}
    saisies = Saisies()
    lus, refus = droit_et_fige(
        {"versees": ("compte.cotisation_annuelle.par_regime", pont.SIMULATEUR,
                     saisies.carriere(requete), annee)},
        saisies.simulateur(requete).parametres)
    assert refus == {}, refus
    return dict(lus["versees"])


def test_le_compte_ne_porte_pas_la_cotisation_que_la_carmf_dispense():
    """« Dispensé du paiement de la cotisation afférente au présent régime » :
    la médecin installée à 26 ans le 1er janvier 2027 ne verse rien à la
    complémentaire en 2027 ni en 2028 — 0,118 × 87 370,5656 = 10 309,73 € en
    2027, que le compte portait —, et le compte porte ce qui a été versé. La
    base et l'ASV, que l'article ne vise pas, restent dues ; la troisième
    année, la complémentaire l'est."""
    for annee in (2027, 2028):
        versees = _versees_au_compte("2001-01-01", "26", annee)
        assert "carmf_complementaire" not in versees, annee
        assert versees["cnavpl"] > 0 and versees["asv_conventionnes"] > 0
    assert _versees_au_compte("2001-01-01", "26", 2029)["carmf_complementaire"] > 0
    # Installée le jour de ses 40 ans : rien n'est dispensé.
    assert _versees_au_compte("1987-01-01", "40", 2027)["carmf_complementaire"] == (
        pytest.approx(10_309.73, abs=0.005))


# -- la CARCDSF : la part proportionnelle des deux premières années (action 130) ---

REQUETE_DE_DENTISTE = {**REQUETE_DE_MEDECIN, "statut": "chirurgien_dentiste_ou_sage_femme"}

#: (naissance, âge du début d'exercice) : la retraite complémentaire que la
#: CARCDSF sert à 67 ans, par an.
DEBUTS_A_LA_CARCDSF = {
    # DEPUIS LE 5 DÉCEMBRE 2026, la part proportionnelle s'assied sur le revenu
    # de l'avant-dernière année jusqu'aux cotisations de 2017 (statuts de 2011,
    # article 6), de la dernière depuis (version du 25 décembre 2017) : la
    # première année d'exercice n'a plus de revenu à prélever, et la dispense
    # ne retire que ce qu'elle aurait appelé ensuite. Les cas d'avant 2018 n'y
    # perdent rien.
    #
    # Née le 1er janvier 2001, installée le 1er janvier 2027 : la part
    # proportionnelle de 2027, sur le revenu de 2026, est nulle ; celle de
    # 2028, sur le revenu de 2027, est dispensée, sans droits : 0,1135 ×
    # (87 370,5656 − 0,65 × 50 098,0500) = 6 220,5756 €, × 2,0016 (les prix de
    # 2029 à 2068) = 12 451,09 € ; × 0,0595 = 740,84 € de moins que 50 209,14 €.
    # Le plafond de 2028 part de celui de 2027, 48 900 € (arrêté du 18 novembre
    # 2026), que le modèle estimait à 49 237,47 € : la part au-delà de 0,65
    # plafond grandit de 2028 à la dernière année.
    # Les années d'après 2026, sans prix d'achat publié, restent au rendement.
    ("2001-01-01", "26"): 49_468.30,
    # Née le 1er janvier 1987, installée le 1er janvier 2027, à 40 ans : la
    # CARCDSF ne pose aucune condition d'âge, à l'inverse de la CARMF. La même
    # part de 2028, revalorisée jusqu'en 2054 (6 220,5756 × 1,0175^26 =
    # 9 766,1960), × 0,0595 = 581,09 € de moins que 24 865,57 €.
    ("1987-01-01", "40"): 24_284.48,
    # Née le 1er janvier 1986, installée le 1er janvier 2012 : les statuts de
    # 2011 écrivent la même dispense (article 11), mais 2012 et 2013 s'asseyent
    # sur les revenus de 2010 et de 2011, qu'elle n'a pas : rien n'est retiré.
    ("1986-01-01", "26"): 34_245.24,
    # Née le 1er janvier 1985, installée le 1er janvier 2011 : 2012, sa
    # deuxième année, s'assied sur 2010, sans revenu ; rien n'est retiré.
    ("1985-01-01", "26"): 33_394.24,
    # Née le 1er janvier 1984, installée le 1er janvier 2010 : ses deux
    # premières années précèdent les statuts de 2011.
    ("1984-01-01", "26"): 32_563.28,
}


@pytest.fixture(scope="module")
def debuts_a_la_carcdsf():
    """Chaque cas, servi par le portage et confronté au
    témoin des servis (``servi_et_fige``)."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_DENTISTE, "naissance": cle[0], "debut": cle[1]}}
           for cle in DEBUTS_A_LA_CARCDSF]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    return {cle: {p["regime"]: p for p in servi["actuel"]["pensions_par_regime"]}
            for cle, servi in servis.items()}


@pytest.mark.parametrize("cle", DEBUTS_A_LA_CARCDSF,
                         ids=["|".join(cle) for cle in DEBUTS_A_LA_CARCDSF])
def test_la_carcdsf_dispense_la_part_proportionnelle_des_deux_premieres_annees(
        debuts_a_la_carcdsf, cle):
    """Décret n° 50-28, article 3-1, dans la rédaction du décret n° 2026-418
    (article 5), en vigueur le 1er juillet 2026 (LEGIARTI000054168193) : « Les
    nouveaux affiliés sont dispensés de la cotisation proportionnelle au titre
    des deux premières années civiles de leur exercice ». Article 3-5
    (LEGIARTI000054168184) : « Les dispenses ou réductions partielles
    mentionnées aux articles 3-1 à 3-4 entraînent respectivement la suppression
    ou la réduction des droits correspondants. » Avant, les statuts approuvés
    par l'arrêté du 13 avril 2011, en vigueur le 1er juillet 2011
    (LEGIARTI000023910336), article 11 : « Les nouveaux adhérents sont
    dispensés de la cotisation proportionnelle au titre des deux premières
    années civiles de leur exercice », et article 16, la suppression des droits
    correspondants ; articles 13 et 18 depuis le 25 décembre 2017
    (LEGIARTI000036540562). Jusqu'au 14 novembre 2026, le modèle faisait
    cotiser et acquérir la part proportionnelle de ces deux années."""
    carcdsf = debuts_a_la_carcdsf["|".join(cle)]["carcdsf_complementaire"]
    assert carcdsf["montant"] == pytest.approx(DEBUTS_A_LA_CARCDSF[cle], abs=0.005)


@pytest.mark.photo
def test_la_dispense_de_la_carcdsf_retire_741_euros_a_la_dentiste_de_26_ans(
        debuts_a_la_carcdsf):
    """Au cas posé, les cotisations revalorisées tombent de 843 851 € à
    831 400 € — les 12 451,09 € de la part de 2028 —, et la pension de
    50 209,14 € à 49 468,30 € : 740,84 € par an. La base et les prestations
    complémentaires de vieillesse, que l'article ne vise pas, ne bougent pas."""
    pensions = debuts_a_la_carcdsf["2001-01-01|26"]
    assert "cotisations revalorisées 831,400 €" in (
        pensions["carcdsf_complementaire"]["detail"])
    assert 50_209.14 - pensions["carcdsf_complementaire"]["montant"] == pytest.approx(
        740.84, abs=0.005)
    assert pensions["asv_chirurgiens_dentistes"]["montant"] == pytest.approx(
        26_406.45, abs=0.005)
    assert pensions["cnavpl"]["montant"] == pytest.approx(31_730.21, abs=0.005)


@pytest.mark.photo
def test_le_compte_ne_porte_que_le_forfait_des_deux_premieres_annees_de_la_dentiste():
    """« Dispensés de la cotisation proportionnelle » : la dentiste installée
    le 1er janvier 2027 ne verse à la complémentaire, en 2027, que la
    cotisation forfaitaire — 3 210,60 € de 2026, que le modèle porte à
    3 210,60 × 1,0175 = 3 266,79 € en 2027 —, sa part proportionnelle n'ayant
    pas de revenu de 2026 où s'asseoir ; de même en 2028 (3 210,60 × 1,0175² =
    3 323,95 €), où la dispense retire les 0,1135 × (87 370,5656 − 0,65 ×
    50 098,0500) = 6 220,58 € du revenu de 2027. La base et les
    prestations complémentaires de vieillesse restent dues ; la troisième
    année, la part proportionnelle l'est : en 2029, sur le revenu de 2028
    (dernière année, depuis les cotisations de 2018), 0,1135 × (89 511,1445 −
    0,65 × 51 325,4522) + 3 210,60 × 1,0175³ = 9 755,10 €."""
    for annee, forfait in ((2027, 3_266.79), (2028, 3_323.95)):
        versees = _versees_au_compte("2001-01-01", "26", annee,
                                     requete=REQUETE_DE_DENTISTE)
        assert versees["carcdsf_complementaire"] == pytest.approx(forfait, abs=0.005)
        assert versees["cnavpl"] > 0 and versees["asv_chirurgiens_dentistes"] > 0
    assert _versees_au_compte("2001-01-01", "26", 2029, requete=REQUETE_DE_DENTISTE)[
        "carcdsf_complementaire"] == pytest.approx(9_755.10, abs=0.005)


# -- la CARMF : l'exemption passé 75 ans (action 130, la file, ligne 7) ------------

#: (naissance, âge du départ) : la retraite complémentaire que la CARMF sert à
#: la médecin libérale au double du salaire moyen, installée à 30 ans, par an,
#: en euros de 2026.
DEPARTS_PASSE_75_ANS = {
    # Née le 1er janvier 1951, partie à 76 ans et 6 mois, le 1er juillet 2027 :
    # 75 ans le 1er janvier 2026, exemptée du 1er juillet 2026. Le semestre de
    # 2027 n'est pas dû sous toute lecture. Posé à la main (note
    # `130/2026-11-06-e10-decret-2026-418.md`) : le modèle servait
    # 324 443,6335 € de cotisations revalorisées, dont 5 154,8634 € du semestre
    # de 2027 (0,118 × 87 370,5656 € / 2) ; 324 443,6335 − 5 154,8634 =
    # 319 288,7701 ; × 0,0448 = 14 304,1369 ; × 1,30 = 18 595,38 €, 300,22 € de
    # moins que 18 895,60 €. L'année 2026 reste cotisée en entier (limite
    # déclarée à la fiche : le partage de la cotisation au semestre).
    # DEPUIS LE 20 NOVEMBRE 2026, les années 1996 à 2026 se comptent en points
    # (156,68 points), et les trois pensions montent de 2 487,95 € : 21 083,33 €
    # ici. Le semestre de 2027, sans prix publié, reste au rendement, et
    # l'exemption retire toujours 5 154,8634 × 0,0448 × 1,30 = 300,22 €.
    # Les années 1981 à 1995 se comptent à leur tour en points : 240,6479
    # points à 78,48995 €, majorés de 30 %, 24 554,97 €.
    ("1951-01-01", "76.5"): 24_554.97,
    # Née le 1er juillet 1951, partie à 76 ans, le 1er juillet 2027 : 75 ans le
    # 1er juillet 2026, exemptée du 1er janvier 2027, le semestre civil qui
    # suit. Les mêmes cotisations, le même semestre de 2027 : 18 595,38 €.
    # Installée le 1er juillet 1981, elle ne cotise que la moitié du forfait de
    # 1981 (guide du cotisant, « réduit au prorata de la durée
    # d'affiliation » ; depuis le 4 décembre 2026) : 237,9879 points,
    # 24 283,55 €.
    ("1951-07-01", "76"): 24_283.55,
    # Née le 1er janvier 1952, partie à 75 ans et 6 mois, le 1er juillet 2027 :
    # 75 ans le 1er janvier 2027, exemptée du 1er juillet 2027, le jour de son
    # départ. Rien n'est exempté, et la pension reste celle d'avant la
    # correction.
    ("1952-01-01", "75.5"): 24_251.76,
}


@pytest.fixture(scope="module")
def departs_passe_75_ans():
    """Chaque cas, servi par le portage et confronté au
    témoin des servis (``servi_et_fige``)."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_MEDECIN, "naissance": cle[0], "debut": "30",
                        "liquidation": cle[1]}}
           for cle in DEPARTS_PASSE_75_ANS]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    return {cle: {p["regime"]: p for p in servi["actuel"]["pensions_par_regime"]}
            for cle, servi in servis.items()}


@pytest.mark.parametrize("cle", DEPARTS_PASSE_75_ANS,
                         ids=["|".join(cle) for cle in DEPARTS_PASSE_75_ANS])
def test_la_carmf_exempte_sans_points_passe_le_semestre_des_75_ans(
        departs_passe_75_ans, cle):
    """Décret n° 49-579, article 4, II, dans la rédaction du décret
    n° 2026-418 (article 3), en vigueur le 1er juillet 2026
    (LEGIARTI000054168136) : « Tout médecin qui continue d'exercer en qualité
    de non salarié est exempté du versement de la cotisation à partir du
    premier jour du semestre civil qui suit son soixante-quinzième
    anniversaire. » Article 4-1, II (LEGIARTI000054168116) : « Les cotisations
    ou fractions de cotisations ayant fait l'objet d'une dispense au titre des
    I à III de l'article 4 ne donnent pas lieu à acquisition de points. »
    Jusqu'au 14 novembre 2026, le modèle faisait cotiser et acquérir jusqu'au
    départ."""
    carmf = departs_passe_75_ans["|".join(cle)]["carmf_complementaire"]
    assert carmf["montant"] == pytest.approx(DEPARTS_PASSE_75_ANS[cle], abs=0.005)


@pytest.mark.photo
def test_l_exemption_de_la_carmf_retire_300_euros_a_la_medecin_de_76_ans(
        departs_passe_75_ans):
    """Au cas posé, les cotisations revalorisées tombent de 324 444 € à
    319 289 €, et la pension de 18 895,60 € à 18 595,38 € : 300,22 € par an.
    La base et l'ASV, que l'article ne vise pas, ne bougent pas. L'ASV, que
    le modèle servait 22 383,12 €, est depuis le 14 novembre 2026 à la valeur
    de service de 2026 portée aux prix, et non plus à celle de 2025 (1,75 % de
    hausse en 2026) : 22 383,12 / 1,0175 = 21 998,15 €. Depuis le 22 décembre
    2026, le plafond d'ajustement de 2026 est de 9,5 points (décret
    n° 2026-1179, article 8) : un demi-point de plus en 2026, un quart au
    semestre de 2027, 0,75 × 12,02685 × 1,30 = 11,73 €, 22 009,87 €."""
    pensions = departs_passe_75_ans["1951-01-01|76.5"]
    # Depuis le 20 novembre 2026, toutes les années jusqu'en 2026 sont en
    # points : rien ne reste au rendement, le semestre exempté de 2027, seul
    # sans prix publié, n'étant pas cotisé. Sans exemption, ses 5 154,8634 €
    # seraient servis au rendement, 5 154,8634 × 0,0448 × 1,30 = 300,22 € de
    # plus : 24 554,97 + 300,22 = 24 855,19 €.
    assert "cotisations revalorisées" not in pensions["carmf_complementaire"]["detail"]
    assert 24_855.19 - pensions["carmf_complementaire"]["montant"] == pytest.approx(
        300.22, abs=0.005)
    assert pensions["asv_conventionnes"]["montant"] == pytest.approx(22_009.87, abs=0.005)
    # La base date ses vingt-trois trimestres de surcote (R. 643-8, depuis le
    # 23 novembre 2026) : huit, d'octobre 2021 à septembre 2023, à 0,75 %, et
    # quinze à 1,25 %, × 1,2475 et non plus × 1,2875 : 18 281,12 × 1,2475 /
    # 1,2875 = 17 713,16 €, et 17 713,19 € au plafond de 2027, 48 900 €.
    assert pensions["cnavpl"]["montant"] == pytest.approx(17_713.19, abs=0.005)


def test_le_compte_ne_porte_pas_la_cotisation_que_la_carmf_exempte_passe_75_ans():
    """« Exempté du versement de la cotisation » : la médecin née le 1er janvier
    1951 ne verse rien à la complémentaire au premier semestre de 2027 —
    0,118 × 87 370,5656 / 2 = 5 154,86 €, que le compte portait —, et le compte
    porte ce qui a été versé. La base et l'ASV, que l'article ne vise pas,
    restent dues ; l'année 2026, celle du semestre où l'exemption commence,
    reste cotisée. Née un an plus tard, elle doit encore ce semestre de 2027."""
    requete = {**REQUETE_DE_MEDECIN, "liquidation": "76.5"}
    versees = _versees_au_compte("1951-01-01", "30", 2027, requete=requete)
    assert "carmf_complementaire" not in versees
    assert versees["cnavpl"] > 0 and versees["asv_conventionnes"] > 0
    assert _versees_au_compte("1951-01-01", "30", 2026, requete=requete)[
        "carmf_complementaire"] > 0
    assert _versees_au_compte(
        "1952-01-01", "30", 2027, requete={**REQUETE_DE_MEDECIN, "liquidation": "75.5"})[
        "carmf_complementaire"] == pytest.approx(5_154.86, abs=0.005)


# -- l'ASV des médecins : la cotisation d'avant 2012 (action 130) ----------------

#: Année : le tarif de la consultation « au 1er janvier de l'année en cause »
#: (D. 645-2), en francs. Le dépôt n'en a pas la série : la somme que la CARMF a
#: appelée, divisée par le nombre de consultations du texte, le rend, rond chaque
#: année. Jusqu'au 31 décembre 2026 les tests prenaient 75 F en 1985, 100 F en
#: 1995 et 110 F en 1999, tarifs d'une hausse trop tôt ou trop tard.
TARIFS_DE_LA_CONSULTATION = {
    1982: 55, 1985: 70, 1987: 80, 1988: 85, 1989: 85, 1990: 85, 1991: 90,
    1992: 90, 1993: 100, 1994: 100, 1995: 105, 1999: 115}

#: Année : la cotisation du médecin, en euros de l'année ; un franc vaut
#: 1 / 6,55957 €. Les caisses versent « le double de la cotisation des
#: bénéficiaires » (D. 645-3, LEGIARTI000006738166, 168 et 169). Du 30 mars 1993
#: au 8 juillet 1994 le texte les mettait à égalité (LEGIARTI000006738167) ; la
#: CARMF les a pourtant appelées au double, 86,66 consultations pour 43,3332
#: (Chronologie des chiffres 2017, page 29).
COTISATIONS_DE_L_ASV_AU_TEXTE = {
    # D. 645-2 (LEGIARTI000006738371) : « pour les médecins, à trente fois la
    # valeur au 1er janvier de l'année en cause du tarif de la consultation »,
    # « appelée à concurrence de 75 p. 100 » (décret n° 72-968, article 6,
    # LEGIARTI000006765951). 30 × 70 F × 0,75 = 1 575 F.
    1985: 240.11,
    # Article 6, rédaction du 8 juillet 1994 (LEGIARTI000006765957) : « Pour
    # l'exercice 1993 […] la cotisation est fixée à 43,333 2 fois la valeur au
    # 1er janvier 1993 du tarif ». 43,3332 × 100 F = 4 333,32 F.
    1993: 660.61,
    # Décret n° 94-564, article 1er, II (JORFARTI000001585515) : « A compter du
    # 1er janvier 1994 […] cinquante-deux fois ». 52 × 100 F = 5 200 F.
    1994: 792.73,
    # 52 × 105 F = 5 460 F.
    1995: 832.37,
    # D. 645-2 (LEGIARTI000006738376) : « soixante fois ». 60 × 115 F = 6 900 F.
    1999: 1_051.90,
    # D. 645-2 (LEGIARTI000006738380) : « au titre de l'exercice 2004, à
    # soixante fois ». 60 × 20 € = 1 200 € : le cas posé de la note
    # `130/2026-11-13-relecture-asv-medecins-points.md`, 2 400 € des caisses.
    2004: 1_200.0,
}

#: Année : le nombre de consultations que le médecin verse, l'appel compris,
#: sous l'article 6 du décret n° 72-968 (LEGIARTI000006765951 à 955) : 75 %
#: de trente fois ; « pour l'année 1988 […] trente et une fois », « pour
#: l'année 1990 […] 33 fois », et pour l'année 1992 trente fois « majorée de
#: dix fois », chacune « appelée à concurrence de 100 p. 100 ».
CONSULTATIONS_DE_L_ASV_AU_TEXTE = {
    1982: 22.5, 1987: 22.5, 1988: 31.0, 1989: 22.5, 1990: 33.0, 1991: 22.5, 1992: 40.0}


@pytest.fixture(scope="module")
def versees_a_l_asv():
    """Ce que le compte reçoit de l'ASV, année par année, de la médecin née le
    1er janvier 1945 et installée à 27 ans, en 1972 : sa part seule
    (``salariale``), puis celle des caisses avec (``totale``)."""
    annees = sorted({*COTISATIONS_DE_L_ASV_AU_TEXTE, *CONSULTATIONS_DE_L_ASV_AU_TEXTE})
    return {
        part: {annee: _versees_au_compte(
            "1945-01-01", "27", annee,
            requete={**REQUETE_DE_MEDECIN, "liquidation": "68",
                     "part_cotisation": part})["asv_conventionnes"]
               for annee in annees}
        for part in ("salariale", "totale")}


@pytest.mark.parametrize("annee", COTISATIONS_DE_L_ASV_AU_TEXTE)
def test_le_medecin_verse_a_l_asv_les_consultations_du_texte_et_les_caisses_le_double(
        versees_a_l_asv, annee):
    """D. 645-2 fixe « la cotisation annuelle des bénéficiaires », D. 645-3
    celle des caisses, au double : le médecin paie N consultations, les caisses
    2 N. Jusqu'au 14 novembre 2026, la fiche prenait N consultations pour le
    total et n'en donnait que le tiers au médecin : 400 € en 2004 au lieu de
    1 200 €, et 1 200 € au compte au lieu de 3 600 €."""
    # La CARMF arrondit la somme au franc : 4 333 F en 1993.
    medecin = COTISATIONS_DE_L_ASV_AU_TEXTE[annee]
    assert versees_a_l_asv["salariale"][annee] == pytest.approx(medecin, abs=0.06)
    assert versees_a_l_asv["totale"][annee] == pytest.approx(3 * medecin, abs=0.2)


@pytest.mark.parametrize("annee", CONSULTATIONS_DE_L_ASV_AU_TEXTE)
def test_l_appel_de_l_asv_suit_l_article_6_du_decret_de_1972(
        simulateur, versees_a_l_asv, annee):
    """L'article 6 du décret n° 72-968 appelle la cotisation à 75 % de 1981 à
    1992, sauf en 1988, en 1990 et en 1992, que le texte fixe une à une. Le
    compte lit la somme que la CARMF a appelée : c'est, chaque année, le nombre
    de consultations du texte, à un tarif rond. Le modèle en prenait dix (le
    tiers de trente) chaque année, puis les portait par les prix depuis 1985."""
    consultation = TARIFS_DE_LA_CONSULTATION[annee] / 6.55957
    assert versees_a_l_asv["salariale"][annee] / consultation == pytest.approx(
        CONSULTATIONS_DE_L_ASV_AU_TEXTE[annee], abs=0.01)
    assert versees_a_l_asv["totale"][annee] == pytest.approx(
        3 * versees_a_l_asv["salariale"][annee], rel=1e-5)


#: (année de naissance) : la valeur de service du point de l'ASV des médecins à
#: la date d'effet de la pension, prise à 65 ans par un médecin né un 1er
#: janvier, telle que le texte la fixe, en euros courants.
VALEURS_DE_SERVICE_DE_L_ASV = {
    # Décret n° 72-968, article 2, du 28 mars 1999 au 1er janvier 2012
    # (LEGIARTI000006765945, 946 et 947) : « La valeur du point de retraite est
    # fixée à 102 F », que le décret n° 2011-1644 (article 4,
    # LEGIARTI000024853556) écrit « 15,55 euros pour le premier semestre de
    # l'exercice 2012 ».
    "1937": 15.55,   # pension de 2002
    "1940": 15.55,   # pension de 2005
    # Décret n° 2011-1644, article 4, II, 2° (LEGIARTI000052567955) : les
    # points liquidés à compter du 1er janvier 2011, « 13 euros à compter du
    # second semestre de l'exercice 2012 et jusqu'à l'exercice 2020 ».
    "1950": 13.0,    # pension de 2015
    # Même article, II, 3° : les points liquidés à compter du 1er janvier 2017,
    # « 11,31 euros jusqu'à l'exercice 2020, 11,36 euros pour l'exercice 2021,
    # 11,48 euros pour l'exercice 2022, 11,71 euros pour les exercices 2023 et
    # 2024 et 11,82 euros à compter de l'exercice 2025 ».
    "1953": 11.31,   # pension de 2018
    "1955": 11.31,   # pension de 2020
    "1956": 11.36,   # pension de 2021
    "1959": 11.71,   # pension de 2024
    "1960": 11.82,   # pension de 2025
    "1961": 11.82,   # pension de 2026
}


@pytest.fixture(scope="module")
def asv_a_65_ans():
    """La prestation de l'ASV de chaque cas, servie par le portage et confrontée au témoin des servis (``servi_et_fige``) : médecin libéral
    au salaire moyen depuis ses 30 ans, parti à 65 ans, euros courants."""
    from outils_pont import servi_et_fige

    cas = [{"cle": naissance,
            "requete": {"statut": "medecin_liberal", "salaire": "1", "debut": "30",
                        "liquidation": "65", "naissance": f"{naissance}-01-01"}}
           for naissance in (*VALEURS_DE_SERVICE_DE_L_ASV, "1962")]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    return {cle: next(p for p in servi["actuel"]["pensions_par_regime"]
                      if p["regime"] == "asv_conventionnes")
            for cle, servi in servis.items()}


def _points_valeur_et_majoration(detail: str) -> tuple[float, float, float]:
    """« 1,014.45 points × valeur de service 11.71 € × coefficient de
    majoration 1.1500 » : les points, la valeur, le coefficient (1 sans lui)."""
    import re

    lu = re.match(r"([\d,.]+) points × valeur de service ([\d.]+) €"
                  r"(?: × coefficient de majoration ([\d.]+))?", detail)
    assert lu, detail
    return (float(lu[1].replace(",", "")), float(lu[2]), float(lu[3] or 1.0))


@pytest.mark.parametrize("naissance", VALEURS_DE_SERVICE_DE_L_ASV)
def test_la_valeur_de_service_de_l_asv_des_medecins_est_celle_du_texte(
        asv_a_65_ans, naissance):
    """Les textes fixent la valeur de service du point en francs puis en euros
    courants, exercice par exercice, sans l'indexer : l'article 2 du décret
    n° 72-968 de 1999 à 2011, l'article 4 du décret n° 2011-1644 depuis.
    Jusqu'au 14 novembre 2026, le modèle portait aux prix de l'année d'effet
    une valeur ancrée à une autre année : 13,31 € en 2002 au lieu de 15,55 €,
    11,94 € en 2024 au lieu de 11,71 €, 12,03 € en 2026 au lieu de 11,82 €."""
    pension = asv_a_65_ans[naissance]
    points, valeur, majoration = _points_valeur_et_majoration(pension["detail"])
    assert valeur == VALEURS_DE_SERVICE_DE_L_ASV[naissance]
    # Les points du détail sont arrondis au centième : 0,005 point à 15,55 €.
    assert pension["montant"] == pytest.approx(
        points * VALEURS_DE_SERVICE_DE_L_ASV[naissance] * majoration, abs=0.1)


def test_l_asv_de_2002_et_de_2005_se_pose_a_la_main(asv_a_65_ans):
    """Né le 1er janvier 1937, médecin de 1967 à 2001 : le régime court depuis
    le 1er juillet 1972, une demi-année à 15,08 points, vingt et une années à
    30,16 points (1973 à 1993) et huit à 27 points (1994 à 2001), 15,08 +
    633,36 + 216 = 864,44 points ; × 15,55 € = 13 442,04 € par an. Né en 1940,
    trois années à 27 points de plus, 945,44 points ; × 15,55 € =
    14 701,59 €."""
    assert asv_a_65_ans["1937"]["montant"] == pytest.approx(13_442.04, abs=0.005)
    assert asv_a_65_ans["1940"]["montant"] == pytest.approx(14_701.59, abs=0.005)


def test_passe_le_dernier_exercice_fixe_la_valeur_de_l_asv_suit_les_prix(
        simulateur, asv_a_65_ans):
    """Le texte lu le 14 novembre 2026 fixe 11,82 € « à compter de l'exercice
    2025 » : 2026 est le dernier exercice échu sous cette valeur. Au-delà, le
    modèle projette, et la porte aux prix depuis 2026, non depuis 2025 : une
    seule année de hausse en 2027."""
    valeur = _points_valeur_et_majoration(asv_a_65_ans["1962"]["detail"])[1]
    assert valeur == pytest.approx(
        11.82 * simulateur.macro.coefficient_prix(2026, 2027), abs=5e-7)


# -- l'ASV des médecins : un an d'exercice au moins (action 130, la file) ----------

@pytest.fixture(scope="module")
def exercices_courts_a_l_asv():
    """Né le 1er janvier 1960, salarié du privé non cadre depuis ses 22 ans,
    médecin libéral conventionné de ses 40 ans à l'âge de la clé, salarié
    ensuite, parti à 65 ans : les pensions du droit actuel, servies par le
    portage et confrontées au témoin des servis."""
    from outils_pont import servi_et_fige

    requete = {"sexe": "H", "naissance": "1960-01-01", "debut": "22", "salaire": "1",
               "statut": "salarie_prive_non_cadre", "liquidation": "65",
               "metier2_debut": "40", "metier2_statut": "medecin_liberal",
               "metier3_statut": "salarie_prive_non_cadre"}
    cas = [{"cle": fin, "requete": {**requete, "metier3_debut": fin}}
           for fin in ("40.75", "41")]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    return {cle: {p["regime"]: p for p in servi["actuel"]["pensions_par_regime"]}
            for cle, servi in servis.items()}


@pytest.mark.photo
def test_l_asv_n_est_pas_attribuee_au_medecin_qui_a_exerce_moins_d_un_an(
        exercices_courts_a_l_asv):
    """Ligne 17 de la file des corrections (action 130) : la prestation « est
    attribuée aux médecins ayant exercé, pendant au moins un an, leur activité
    professionnelle non-salariée dans le cadre des conventions » (décret
    n° 72-968, article 7, LEGIARTI000006765959 depuis le 15 février 1985,
    LEGIARTI000054168425 depuis le 1er juillet 2026). Neuf mois d'exercice, de
    janvier à septembre 2000 : rien n'est dû, quand le modèle servait
    27 points × 11,82 € × 1,15 = 367,01 € par an. Douze mois, l'année 2000
    entière : 27 points (article 2), × 11,82 € (décret n° 2011-1644, article
    4, exercice 2025) × 1,1375 (62 ans le 1er janvier 2022, onze trimestres
    du 1er avril 2022 au 1er janvier 2025 ; 1,15 et 367,01 € jusqu'à la ligne
    18 de la file) = 363,02 €."""
    de_neuf_mois = exercices_courts_a_l_asv["40.75"]["asv_conventionnes"]
    assert de_neuf_mois["montant"] == 0.0
    assert "moins d'un an d'exercice" in de_neuf_mois["detail"]
    assert "article 7" in de_neuf_mois["detail"]
    d_un_an = exercices_courts_a_l_asv["41"]["asv_conventionnes"]
    assert d_un_an["montant"] == pytest.approx(363.02, abs=0.005)
    # La complémentaire de la CARMF, que l'article 7 ne régit pas, reste servie.
    assert exercices_courts_a_l_asv["40.75"]["carmf_complementaire"]["montant"] > 0


ASV_DES_PROFESSIONS = ("asv_conventionnes", "asv_auxiliaires_medicaux",
                       "asv_chirurgiens_dentistes", "asv_sages_femmes",
                       "asv_directeurs_laboratoire")


@pytest.mark.parametrize("regime", ASV_DES_PROFESSIONS)
def test_la_fiche_de_l_asv_porte_la_duree_d_exercice_de_l_article_7(simulateur, regime):
    """Dix ans jusqu'au 14 février 1985 (décret n° 71-542, article 7,
    LEGIARTI000006766682 : « La durée minimum d'exercice d'activité
    professionnelle mentionnée à l'article L. 682 du Code de la sécurité
    sociale est fixée à dix ans ») ; un an depuis le 15 février 1985 (même
    article, LEGIARTI000006766683, puis R. 645-1, LEGIARTI000006751850 ;
    pour les médecins, décret n° 72-968, article 7). Le décret vise les
    « praticiens et auxiliaires médicaux conventionnés » ; les décrets de
    chaque profession y renvoient (n° 75-891, article 9 ; n° 84-254,
    article 7), celui des directeurs de laboratoire aussi (n° 81-1046,
    article 2, LEGIARTI000006768391), puis pose son an (article 12,
    LEGIARTI000006768405)."""
    lignes = simulateur.catalogue[regime].liquidation
    assert {l["exercice_minimum_annees"] for l in lignes if l["du"] >= "1985-02-15"} == {1}
    assert {l["exercice_minimum_annees"] for l in lignes if l["du"] < "1985-02-15"} == {10}
    assert all(l["au"] is None or l["au"] <= "1985-02-15" or l["du"] >= "1985-02-15"
               for l in lignes), "une ligne enjambe le 15 février 1985"
    # Le décompte : tout l'exercice du métier depuis le 1er juillet 1946, le
    # plus que les dispositions transitoires puissent compter (décret
    # n° 71-544, article 6, LEGIARTI000006765935 ; n° 75-891, article 9,
    # LEGIARTI000006765975 ; n° 84-254, article 7, LEGIARTI000006767273).
    assert {l["exercice_compte_depuis"] for l in lignes} == {"1946-07-01"}


#: Ce que le texte dit de carrières courtes ou longues d'avant 1986 : salarié
#: du privé depuis ses 22 ans, puis praticien conventionné jusqu'à 65 ans.
#: (naissance, statut, âge du début d'exercice) : l'ASV servie (True) ou non
#: (False). Une durée d'exercice inférieure à dix ans depuis le 1er juillet
#: 1946 est refusée par tout décompte du texte ; au-delà, les dispositions
#: transitoires comptent les années d'avant le régime sous condition, que le
#: modèle présume remplie.
EXERCICES_D_AVANT_1985 = {
    # Médecin de 60 à 65 ans, pension au 1er janvier 1984 : cinq ans
    # d'exercice, moins des dix de l'article 7 ; le modèle servait 1 585,58 €.
    ("1919-01-01", "medecin_liberal", "60"): False,
    # De 57 à 65 ans : huit ans, rien ; le modèle servait 2 536,92 €.
    ("1919-01-01", "medecin_liberal", "57"): False,
    # De 50 à 65 ans : quinze ans, servie.
    ("1919-01-01", "medecin_liberal", "50"): True,
    # De 55 ans à 65 ans : dix ans pile, servie.
    ("1919-01-01", "medecin_liberal", "55"): True,
    # De 55 ans et 3 mois : neuf ans et trois trimestres, rien.
    ("1919-01-01", "medecin_liberal", "55.25"): False,
    # Né le 1er février 1920, de 60 à 65 ans, pension au 1er février 1985 :
    # cinq ans, rien ; né le 15 février 1920, pension au 1er mars 1985,
    # après le 15 février : cinq ans, plus d'un an, servie.
    ("1920-02-01", "medecin_liberal", "60"): False,
    ("1920-02-15", "medecin_liberal", "60"): True,
    # Auxiliaire médical de 25 à 65 ans, pension au 1er janvier 1980 : l'ASV
    # n'est obligatoire que depuis le 1er juillet 1975, mais il a 60 ans à
    # cette date, et le décret n° 75-891, article 9, compte au délai son
    # exercice sous convention depuis le 1er juillet 1946 : servie.
    ("1915-01-01", "auxiliaire_medical", "25"): True,
    # De 58 à 65 ans : sept ans, rien ; le modèle servait 202,31 €.
    ("1915-01-01", "auxiliaire_medical", "58"): False,
    # Chirurgien-dentiste de 60 à 65 ans, pension au 1er janvier 1982 :
    # cinq ans, rien ; le modèle servait 842,56 €.
    ("1917-01-01", "chirurgien_dentiste_ou_sage_femme", "60"): False,
    # Sage-femme de 58 à 65 ans, pension au 1er janvier 1985 : sept ans, rien.
    ("1920-01-01", "sage_femme", "58"): False,
    # Biologiste de 62 à 65 ans, pension au 1er janvier 1984 : trois ans,
    # moins des dix que le décret n° 81-1046, article 2, reprend, rien.
    ("1919-01-01", "biologiste_liberal", "62"): False,
}


def test_l_asv_d_avant_le_15_fevrier_1985_demande_dix_ans_d_exercice():
    """Décret n° 71-542, article 7, jusqu'au 14 février 1985 : dix ans
    d'exercice sous convention ; un an ensuite. Servi par le portage,
    confronté au témoin des servis."""
    from outils_pont import servi_et_fige

    requete = {"sexe": "F", "debut": "22", "salaire": "1",
               "statut": "salarie_prive_non_cadre", "liquidation": "65"}
    cas = [{"cle": "|".join(cle),
            "requete": {**requete, "naissance": cle[0], "metier2_statut": cle[1],
                        "metier2_debut": cle[2]}}
           for cle in EXERCICES_D_AVANT_1985]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    ecarts = {}
    for cle, servie in EXERCICES_D_AVANT_1985.items():
        [asv] = [p for p in servis["|".join(cle)]["actuel"]["pensions_par_regime"]
                 if p["regime"].startswith("asv_")]
        if (asv["montant"] > 0) != servie or (
                not servie and "moins de 10 ans d'exercice" not in asv["detail"]):
            ecarts[cle] = (round(asv["montant"], 2), asv["detail"][:100])
    assert ecarts == {}, ecarts


def test_l_asv_d_une_carriere_posee_ligne_a_ligne_compte_aussi_l_avant_regime(simulateur):
    """La même règle sur une carrière posée ligne à ligne, sans période
    déclarée (`anneesDExercice`, sa seconde branche). Auxiliaire médical né en
    1915, d'exercice depuis ses 50 ans, en 1965, parti à 65 ans en 1980 :
    quinze ans depuis 1965, dont dix avant le régime de 1975, que le décret
    n° 75-891, article 9, compte au délai : servie. Le même depuis ses 58 ans :
    sept ans, rien."""
    _, long = _calculer(simulateur, "auxiliaire_medical", 1915, 65.0, debut=50.0)
    _, court = _calculer(simulateur, "auxiliaire_medical", 1915, 65.0, debut=58.0)
    assert long["asv_auxiliaires_medicaux"].montant > 0
    assert court["asv_auxiliaires_medicaux"].montant == 0.0
    assert "moins de 10 ans d'exercice" in court["asv_auxiliaires_medicaux"].detail


# -- la CAVP : la carrière longue depuis le 10 janvier 2024 (action 130, la file) --

REQUETE_DE_PHARMACIEN = {**REQUETE_DE_MEDECIN, "sexe": "H", "statut": "pharmacien"}

#: (naissance, âge du début d'exercice, âge demandé) : le coefficient que le
#: texte oppose à la retraite complémentaire de la CAVP, posé à la main.
CARRIERES_LONGUES_A_LA_CAVP = {
    # Né le 10 mars 1965, entré à 19 ans, parti en carrière longue à 62 ans,
    # le 1er avril 2027, sous le règlement de 2026 : douze trimestres jusqu'à
    # 65 ans, 12 × 1,25 % = 15 %, et rien de 65 à 67 ans.
    ("1965-03-10", "19", "62"): 0.85,
    # Né le 10 mars 1966, entré à 20 ans, à 63 ans le 1er avril 2029 : huit
    # trimestres, 8 × 1,25 % = 10 %.
    ("1966-03-10", "20", "63"): 0.90,
    # Né le 10 mars 1966, entré à 15 ans, à 58 ans le 1er avril 2024, sous les
    # statuts de 2024 : vingt-huit trimestres « jusqu'à l'âge de 65 ans », sans
    # la limite de vingt que l'article 15 de 2009 posait : 28 × 1,25 % = 35 %.
    ("1966-03-10", "15", "58"): 0.65,
    # Né le 10 mars 1964, entré à 17 ans, à 60 ans le 1er avril 2024 : vingt
    # trimestres, 25 %.
    ("1964-03-10", "17", "60"): 0.75,
    # Né le 10 janvier 1962, entré à 18 ans, à 62 ans le 1er février 2024, la
    # première date d'effet qui suit le 10 janvier 2024 : 15 %.
    ("1962-01-10", "18", "62"): 0.85,
    # Né le 10 décembre 1961, entré à 18 ans, à 62 ans le 1er janvier 2024 :
    # les statuts de 2011, que l'arrêté publié le 9 janvier ne touche pas
    # encore, n'écrivent pas la dérogation. Le modèle y garde les deux pentes,
    # 12 × 1,25 % + 8 × 0,5 % = 19 % (la carrière longue d'avant 2024 est
    # renvoyée à la fiche `liquidation_regime_par_regime`).
    ("1961-12-10", "18", "62"): 0.81,
    # Né le 10 mars 1962, entré à 21 ans, parti à 63 ans le 1er avril 2025,
    # passé son âge légal, sans carrière longue : la règle générale, les deux
    # pentes, 8 × 1,25 % + 8 × 0,5 % = 14 %.
    ("1962-03-10", "21", "63"): 0.86,
    # Né le 10 mars 1965, entré à 19 ans, parti à 64 ans le 1er avril 2029,
    # passé son âge légal : la liquidation n'est plus anticipée, les deux
    # pentes, 4 × 1,25 % + 8 × 0,5 % = 9 %.
    ("1965-03-10", "19", "64"): 0.91,
}


@pytest.fixture(scope="module")
def carrieres_longues_a_la_cavp():
    """Chaque cas, servi par le portage et confronté au
    témoin des servis (``servi_et_fige``)."""
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_DE_PHARMACIEN, "naissance": cle[0],
                        "debut": cle[1], "liquidation": cle[2]}}
           for cle in CARRIERES_LONGUES_A_LA_CAVP]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    return {cle: {p["regime"]: p for p in servi["actuel"]["pensions_par_regime"]}
            for cle, servi in servis.items()}


@pytest.mark.parametrize("cle", CARRIERES_LONGUES_A_LA_CAVP,
                         ids=["|".join(cle) for cle in CARRIERES_LONGUES_A_LA_CAVP])
def test_la_cavp_minore_la_carriere_longue_jusqu_a_65_ans_seulement_depuis_2024(
        carrieres_longues_a_la_cavp, cle):
    """Statuts de la CAVP, article 15 (arrêté du 19 décembre 2023, annexe, II,
    6°, publié le 9 janvier 2024, en vigueur le 10) : « Par dérogation, en cas
    de liquidation anticipée dans les conditions prévues au II de l'article
    L. 643-3, sa pension de retraite complémentaire est affectée d'un
    coefficient de minoration égal à - 1,25 % par trimestre manquant jusqu'à
    l'âge de 65 ans. » ; le règlement de 2026 (arrêté du 10 juillet 2026,
    annexe I, article 12) le reprend, « par trimestre d'anticipation jusqu'à
    l'âge de 65 ans ». Jusqu'au 14 novembre 2026, le modèle opposait à la
    carrière longue les deux pentes de la règle générale, dans la limite de
    vingt trimestres."""
    cavp = carrieres_longues_a_la_cavp["|".join(cle)]["cavp_complementaire"]
    assert cavp["montant"] > 0
    assert _coefficient(cavp["detail"]) == pytest.approx(
        CARRIERES_LONGUES_A_LA_CAVP[cle])


def test_la_carriere_longue_de_la_cavp_se_pose_a_la_main(carrieres_longues_a_la_cavp):
    """Né le 10 mars 1965, parti à 62 ans le 1er avril 2027 : le modèle servait
    ses points × 0,81, 11 035,07 € par an ; le texte, × 0,85 : 11 035,07 / 0,81
    × 0,85 = 11 580,01 €, 544,94 € de plus. Né le 10 mars 1966, parti à 58 ans
    le 1er avril 2024 : 10 580,06 € sous 0,75 ; × 0,65 / 0,75 = 9 169,39 €,
    1 410,68 € de moins (euros de 2026). Depuis le 2 décembre 2026, les
    172 trimestres se comptent à la valeur du trimestre : 320,75 / 4 € en 2024
    (mémento 2024), × 0,65 = 8 964,96 € ; en 2027, 328,80 / 4 € de 2026 ramenés
    aux prix (83,6385 €), × 0,85 = 12 227,95 €."""
    a_62_ans = carrieres_longues_a_la_cavp["1965-03-10|19|62"]["cavp_complementaire"]
    a_58_ans = carrieres_longues_a_la_cavp["1966-03-10|15|58"]["cavp_complementaire"]
    assert a_62_ans["montant"] == pytest.approx(172 * 83.6385 * 0.85, abs=0.01)
    assert a_58_ans["montant"] == pytest.approx(172 * 320.75 / 4 * 0.65, abs=0.01)


# -- la CARMF : la complémentaire se compte en points (relecture du 20 novembre 2026) --

#: « La chronologie des chiffres de la CARMF 2025 », table « Régime
#: complémentaire, cotisations proportionnelles » (page 26) : la cotisation
#: maximale de l'année, qui attribue dix points, et table « Valeurs des points
#: de retraite » (pages 59 et 60) : la valeur du point du médecin, « à 65 ans »
#: jusqu'en 2016, « à 62 ans » depuis 2017. 2026 : les chiffres clés de la
#: caisse, 19 849 € pour 11,52 points, 77,14 € le point.
CHRONOLOGIE_DE_LA_CARMF = {
    1996: (6_860.21, 68.53), 1997: (7_527.57, 68.68), 1998: (7_626.35, 68.91),
    1999: (8_233.71, 67.38), 2000: (8_575.26, 67.38), 2001: (8_763.23, 67.38),
    2002: (8_892.00, 67.70), 2003: (9_054.00, 68.00), 2004: (9_243.00, 69.00),
    2005: (9_441.00, 70.00), 2006: (9_648.00, 70.85), 2007: (9_765.00, 71.70),
    2008: (10_019.00, 72.50), 2009: (10_433.00, 74.00), 2010: (10_396.00, 74.10),
    2011: (11_383.00, 75.00), 2012: (11_712.00, 76.00), 2013: (12_054.00, 77.40),
    2014: (12_353.00, 78.00), 2015: (12_648.00, 78.40), 2016: (12_975.00, 78.55),
    2017: (13_318.00, 68.30), 2018: (13_628.00, 68.30), 2019: (13_900.00, 69.00),
    2020: (14_110.00, 69.70), 2021: (14_110.00, 69.70), 2022: (14_398.00, 70.05),
    2023: (15_397.00, 73.35), 2024: (16_553.00, 75.25), 2025: (16_815.00, 76.15),
}


def test_le_point_de_la_carmf_s_achete_au_dixieme_de_la_cotisation_maximale():
    """Règlement du régime complémentaire, article 3 (arrêté du 10 juillet
    2026, LEGIARTI000054890209) : « Le montant de la retraite d'un médecin
    s'obtient en multipliant le nombre de points acquis, alloués ou rachetés,
    par la valeur du point ». La chronologie de la caisse attribue dix points
    à la cotisation maximale de chaque année de 1996 à 2025, et 11,52 points
    à celle de 2026."""
    import csv
    from pathlib import Path

    chemin = Path(__file__).resolve().parent.parent / "data/reference/regimes/valeurs_point.csv"
    with chemin.open(encoding="utf-8") as fichier:
        lignes = csv.DictReader(ligne for ligne in fichier if not ligne.startswith("#"))
        table = {(int(ligne["annee"]), ligne["mesure"]): float(ligne["valeur"])
                 for ligne in lignes if ligne["regime"] == "carmf_complementaire"}
    for annee, (maximale, service) in CHRONOLOGIE_DE_LA_CARMF.items():
        achat = table[annee, "salaire_reference"] * table[annee, "taux_appel"]
        assert achat == pytest.approx(maximale / 10, abs=0.0005), annee
        assert table[annee, "valeur_service"] == pytest.approx(service), annee
    assert (table[2026, "salaire_reference"] * table[2026, "taux_appel"]
            == pytest.approx(19_849 / 11.52, abs=0.0005))
    assert table[2026, "valeur_service"] == pytest.approx(77.14)


def _medecin_au_plafond(simulateur, naissance: int, debut: float, liquidation: float):
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="medecin_liberal", age_debut=debut, niveau_salaire=8.0)],
        age_liquidation=liquidation, macro=simulateur.macro, nombre_enfants=0,
        jour_naissance=10)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {p.regime: p for p in resultat.pensions_par_regime}["carmf_complementaire"]


def test_trente_annees_au_plafond_valent_trois_cents_points_a_la_carmf(simulateur):
    """Né le 10 janvier 1964, médecin libéral de janvier 1996 à janvier 2026, au
    plafond chaque année, parti à 62 ans le 1er février 2026 : trente années à
    dix points, et un mois de 2026 à 11,52 points l'an, 300,96 points, servis
    77,14 € l'un, 23 216,05 € par an. Jusqu'au 20 novembre 2026, le modèle
    portait les cotisations aux prix et leur appliquait le rendement de la
    seule année du départ : 19 515,26 €."""
    pension = _medecin_au_plafond(simulateur, 1964, 32.0, 62.0)
    # À cinq centimes : la caisse arrondit à l'euro sa cotisation maximale.
    assert pension.montant == pytest.approx((300 + 11.52 / 12) * 77.14, abs=0.05)
    assert "rendement" not in pension.detail


def test_vingt_annees_au_plafond_valent_deux_cents_points_a_65_ans_en_2016(simulateur):
    """Né le 10 janvier 1951, médecin libéral de janvier 1996 à janvier 2016, au
    plafond, parti à 65 ans le 1er février 2016, sans coefficient d'anticipation :
    vingt années à dix points et un mois de 2016, 200,83 points, servis 78,55 €
    l'un (la valeur « à 65 ans » de 2016), 15 775,46 € par an."""
    pension = _medecin_au_plafond(simulateur, 1951, 45.0, 65.0)
    assert pension.montant == pytest.approx((200 + 10 / 12) * 78.55, abs=0.05)


# -- la CARPV : la complémentaire se compte en points (fiche du 24 novembre 2026) --

#: Le prix d'achat du point de la CARPV (PA), appel compris : « PRIX D'ACHAT
#: DU POINT : 30 AMO depuis 1997 X taux d'appel » (site de la caisse, table de
#: 2001 à 2015), puis le décret annuel des cotisations (2016 à 2025 ; décret
#: n° 2018-1033, article 1er : « valeur d'achat du point : 460 euros » en
#: 2018), et 10 234 € pour 17 points en 2026 (livret de la caisse).
PRIX_D_ACHAT_DE_LA_CARPV = {
    2001: 260.00, 2002: 270.32, 2003: 280.32, 2004: 303.45, 2005: 316.85,
    2006: 334.53, 2007: 352.94, 2008: 368.93, 2009: 386.45, 2010: 397.50,
    2011: 402.60, 2012: 415.41, 2013: 426.00, 2014: 428.74, 2015: 441.17,
    2016: 446.00, 2017: 451.50, 2018: 460.00, 2019: 469.20, 2020: 473.44,
    2021: 487.64, 2022: 503.74, 2023: 539.00, 2024: 570.26, 2025: 591.36,
    2026: 10_234 / 17,
}
#: La valeur de service, fixée chaque 1er janvier par le conseil
#: d'administration : table « Point de retraite » de la caisse (1997 à 2013),
#: lexique de 2015, livrets et rapport annuel (2023 à 2026).
VALEUR_DE_SERVICE_DE_LA_CARPV = {
    1997: 30.70, 1998: 31.06, 1999: 31.21, 2000: 31.40, 2001: 32.03,
    2002: 32.16, 2003: 32.40, 2004: 32.70, 2005: 32.96, 2006: 33.26,
    2007: 33.22, 2008: 32.92, 2009: 33.32, 2010: 32.92, 2011: 33.34,
    2012: 33.89, 2013: 34.40, 2015: 34.62, 2023: 37.79, 2024: 39.42,
    2025: 39.50, 2026: 39.54,
}


def test_le_point_de_la_carpv_s_achete_au_prix_de_l_annee():
    """Décret n° 50-1318, article 2 (version de 1997) : « Les cotisations des
    classes […] A, B, C et D donnent respectivement droit à […] 12, 16, 20 et
    24 points de retraite » ; la pension est le produit des points par la
    valeur de service, que fixe le conseil d'administration (statuts
    consolidés de 2013, article 27 ; règlement de 2026, article 4). La classe donne ses points quel que soit l'appel : le
    taux d'appel de la table est 1."""
    import csv
    from pathlib import Path

    chemin = Path(__file__).resolve().parent.parent / "data/reference/regimes/valeurs_point.csv"
    with chemin.open(encoding="utf-8") as fichier:
        lignes = csv.DictReader(ligne for ligne in fichier if not ligne.startswith("#"))
        table = {(int(ligne["annee"]), ligne["mesure"]): float(ligne["valeur"])
                 for ligne in lignes if ligne["regime"] == "carpv_complementaire"}
    for annee, prix in PRIX_D_ACHAT_DE_LA_CARPV.items():
        assert table[annee, "salaire_reference"] == pytest.approx(prix, abs=5e-7), annee
        assert table[annee, "taux_appel"] == 1.0, annee
    for annee, service in VALEUR_DE_SERVICE_DE_LA_CARPV.items():
        assert table[annee, "valeur_service"] == pytest.approx(service), annee
    # Avant 2001, la caisse ne publie pas le prix d'achat : pas de prix inventé.
    assert not any(cle[1] == "salaire_reference" and cle[0] < 2001 for cle in table)


#: La valeur de service que seules des pages de tiers donnent, au niveau
#: ``estimee`` : 2014, « La CARPV fixe le point retraite pour 2014 à 34,62 € »
#: (gestiondepatrimoine.com) ; 2018, 34,76 €, cité avec le point de base de
#: 0,5672 € (mon-assurance-madelin.fr) ; 2020, « 35,78 € en 2020 », avec les
#: cotisations de 2020 (la-retraite-en-clair.fr) ; 2021, 35,78 €, avec les
#: cotisations de 2021 (strategies-sociales.com, novembre 2021) ; 2022,
#: « Vétérinaire, Retraite complémentaire (CARPV), Valeur du point 36,16 € »
#: (Lefebvre Dalloz, EDIXIT, juillet 2022), que recoupe le rendement de 7,18 %
#: que la caisse publie pour 2022 (lettre des administrateurs, novembre 2025) :
#: 36,16 / 503,74 = 7,178 %. 2017 et 2019 restent introuvables ; les 36,42 € que
#: PagesJaunes donne pour 2016 ne sont pas repris.
VALEUR_DE_SERVICE_DE_TIERS_DE_LA_CARPV = {
    2014: 34.62, 2018: 34.76, 2020: 35.78, 2021: 35.78, 2022: 36.16,
}


def test_la_valeur_de_service_de_tiers_de_la_carpv_reste_estimee():
    """Une valeur de service lue chez un tiers entre dans la table au niveau
    ``estimee`` ; une année que personne ne publie n'y est pas."""
    import csv
    from pathlib import Path

    chemin = Path(__file__).resolve().parent.parent / "data/reference/regimes/valeurs_point.csv"
    with chemin.open(encoding="utf-8") as fichier:
        lignes = csv.DictReader(ligne for ligne in fichier if not ligne.startswith("#"))
        table = {int(ligne["annee"]): (float(ligne["valeur"]), ligne["fiabilite"])
                 for ligne in lignes if ligne["regime"] == "carpv_complementaire"
                 and ligne["mesure"] == "valeur_service"}
    for annee, service in VALEUR_DE_SERVICE_DE_TIERS_DE_LA_CARPV.items():
        assert table[annee] == (pytest.approx(service), "estimee"), annee
    # Le rendement que la caisse publie pour 2022 : 7,18 %.
    assert round(100 * table[2022][0] / PRIX_D_ACHAT_DE_LA_CARPV[2022], 2) == 7.18
    for annee in (2016, 2017, 2019):
        assert annee not in table


def test_un_veterinaire_parti_en_2022_est_servi_a_36_euros_16(simulateur):
    """Né le 10 janvier 1957, vétérinaire de janvier 2015 à janvier 2022, en
    classe B, parti à 65 ans le 1er février 2022 : sept années à 16 points et
    le trimestre commencé de 2022, 4 points (statuts, article 44), 116 points,
    servis 36,16 € l'un (EDIXIT, juillet 2022) : 4 194,56 € par an. Au mois,
    jusqu'au 5 décembre 2026 : 113,33 points, 4 098,13 €."""
    _, pensions = _calculer(simulateur, "veterinaire", 1957, 65.0, debut=58.0, jour=10)
    pension = pensions["carpv_complementaire"]
    assert pension.montant == pytest.approx((7 * 16 + 16 / 4) * 36.16, abs=0.05)


def test_sept_annees_en_classe_b_et_un_trimestre_commence_a_la_carpv(simulateur):
    """Né le 10 janvier 1961, vétérinaire de janvier 2019 à janvier 2026, en
    classe B, parti à 65 ans le 1er février 2026, sans minoration : sept années
    à 16 points (7 507,20 € pour 16 points en 2019, 469,20 € le point ; 9 461,76 €
    en 2025, 591,36 €), et, en 2026, le trimestre commencé de 17 points l'an
    (10 234 €), 4,25 points : 116,25 points, servis 39,54 € l'un, 4 596,53 € par
    an. Les statuts (article 44, arrêté du 18 octobre 2021) proratisent la
    cotisation « au nombre de trimestres » ; la lecture retenue, faute que le
    texte tranche « jusqu'au dernier jour du trimestre civil suivant la date de
    cessation », est celle d'avant 2021, « tout trimestre commencé étant dû »
    (lot du 4 décembre, Q11, déclarée). Au mois, jusqu'au 5 décembre 2026 :
    113,42 points, 4 484,50 €."""
    _, pensions = _calculer(simulateur, "veterinaire", 1961, 65.0, debut=58.0, jour=10)
    pension = pensions["carpv_complementaire"]
    assert pension.montant == pytest.approx((7 * 16 + 17 / 4) * 39.54, abs=0.05)
    assert "rendement" not in pension.detail


def test_le_veterinaire_installe_en_fevrier_cotise_du_trimestre_suivant(simulateur):
    """Le même, installé le 1er février 2019 : « la cotisation [...] est due à
    compter du premier jour du trimestre civil suivant son début d'activité
    libérale », le 1er avril, trois trimestres de classe B, 12 points, et non
    les onze mois du prorata au mois (14,67). Avec les six années pleines et le
    trimestre de 2026 : 112,25 points, 4 438,37 €."""
    _, pensions = _calculer(simulateur, "veterinaire", 1961, 65.0,
                            debut=58.0 + 1 / 12, jour=10)
    pension = pensions["carpv_complementaire"]
    assert pension.montant == pytest.approx((12 + 6 * 16 + 17 / 4) * 39.54, abs=0.05)


@pytest.mark.parametrize("mois,points_de_2019", [
    (3, 12),  # le 1er avril : le trimestre qu'elle ouvre compte (livret, Q11)
    (4, 8),   # le 1er mai : du 1er juillet, deux trimestres
    (10, 0),  # le 1er novembre : du 1er janvier suivant, rien en 2019
])
def test_l_installation_compte_du_trimestre_civil_qu_elle_ouvre_ou_du_suivant(
        simulateur, mois, points_de_2019):
    """Installé le premier jour d'un trimestre, le vétérinaire cotise dès ce
    trimestre ; sinon du suivant. 16 points l'an en classe B, six années
    pleines, le trimestre de 2026 : 112,25 points (4 438,37 €) installé le
    1er avril, 108,25 (4 280,21 €) le 1er mai, 100,25 (3 963,89 €) le
    1er novembre."""
    _, pensions = _calculer(simulateur, "veterinaire", 1961, 65.0,
                            debut=58.0 + mois / 12, jour=10)
    pension = pensions["carpv_complementaire"]
    assert pension.montant == pytest.approx(
        (points_de_2019 + 6 * 16 + 17 / 4) * 39.54, abs=0.05)


def test_le_veterinaire_qui_cesse_en_mai_doit_deux_trimestres(simulateur):
    """Parti le 1er juin 2026, il a exercé jusqu'au 31 mai : deux trimestres
    commencés, la moitié des 17 points de 2026, 8,5 points, et non les cinq mois
    du prorata au mois (7,08). Avec ses sept années pleines : 120,5 points,
    4 764,57 €."""
    _, pensions = _calculer(simulateur, "veterinaire", 1961, 65.0 + 4 / 12,
                            debut=58.0, jour=10)
    pension = pensions["carpv_complementaire"]
    assert pension.montant == pytest.approx((7 * 16 + 17 / 2) * 39.54, abs=0.05)


def test_la_carpv_proratise_au_trimestre_depuis_les_statuts_lus_de_2013():
    """Le trimestre est lu dans les statuts en vigueur en novembre 2013
    (capture de la caisse), les arrêtés de 2014 et 2015, l'article 44 des
    statuts de 2021, puis le décret n° 50-1318, article 2, depuis le 1er juillet
    2026 ; avant 2013, aucun texte lu : le prorata au mois du modèle reste."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.regimes import lire_fiche_de_regime

    fiche = lire_fiche_de_regime(
        RACINE_DONNEES / "reference" / "regimes" / "carpv_complementaire.yaml")
    au_trimestre = {ligne["du"].year: bool(ligne.get("prorata_au_trimestre_civil"))
                    for ligne in fiche["cotisation"]}
    assert au_trimestre == {1950: False, 1954: False, 1967: False, 1982: False,
                            1993: False, 1997: False, 2013: True, 2015: True,
                            2022: True, 2026: True}


# -- la CARMF avant 1996 : un forfait de quatre points, une proportionnelle au même prix --

#: « La chronologie des chiffres de la CARMF 2025 », table « Rendement du
#: régime complémentaire » (pages 95 et 96) : la cotisation forfaitaire de
#: l'année et la valeur du point. « Avant 1991 la cotisation du régime
#: complémentaire est uniquement forfaitaire et rapporte 4 points » (page 20) ;
#: le rendement que la table publie, 13,12 % en 1991 et 12,50 % en 1995, est
#: celui de quatre points pour le forfait.
FORFAIT_ET_POINT_DE_LA_CARMF = {
    1949: (16.01, 1.77), 1950: (32.01, 1.77), 1951: (42.69, 1.77),
    1952: (44.82, 1.77), 1953: (44.82, 1.77), 1954: (48.48, 1.89),
    1955: (48.48, 1.93), 1956: (57.63, 2.20), 1957: (65.86, 2.48),
    1958: (78.36, 2.99), 1959: (89.34, 3.30), 1960: (94.82, 3.35),
    1961: (100.62, 3.51), 1962: (114.34, 3.72), 1963: (121.96, 4.14),
    1964: (147.88, 4.57), 1965: (157.02, 5.25), 1966: (221.05, 6.52),
    1967: (321.67, 8.35), 1968: (336.61, 9.57), 1969: (402.47, 13.66),
    1970: (402.47, 14.03), 1971: (448.20, 16.01), 1972: (505.52, 18.90),
    1973: (551.26, 20.73), 1974: (608.27, 23.17), 1975: (698.83, 26.83),
    1976: (781.15, 29.88), 1977: (881.77, 33.54), 1978: (1_025.07, 36.59),
    1979: (1_125.07, 39.64), 1980: (1_211.05, 43.30), 1981: (1_309.84, 46.95),
    1982: (1_556.81, 55.49), 1983: (1_679.38, 60.06), 1984: (1_803.78, 64.64),
    1985: (1_864.15, 66.77), 1986: (1_975.74, 70.74), 1987: (2_037.94, 73.02),
    1988: (2_268.44, 74.47), 1989: (2_336.13, 76.68), 1990: (2_405.65, 78.97),
    1991: (1_871.46, 61.40), 1992: (1_937.32, 63.23), 1993: (1_997.69, 65.17),
    1994: (2_078.19, 66.54), 1995: (2_166.00, 67.69),
}

#: Même chronologie, table « Régime complémentaire, cotisations
#: proportionnelles » (page 26) : le revenu « plancher », le revenu
#: « plafond », le taux, la cotisation maximale et les points qu'elle attribue.
PROPORTIONNELLE_DE_LA_CARMF = {
    1983: (16_769.39, 38_112.25, 0.02, 426.86, 1.02),
    1984: (18_293.88, 41_161.23, 0.02, 457.35, 1.01),
    1985: (19_056.13, 42_685.72, 0.02, 472.59, 1.01),
    1986: (20_580.62, 45_734.71, 0.02, 503.08, 1.02),
    1987: (21_342.86, 53_357.16, 0.02, 640.29, 1.26),
    1988: (22_105.11, 54_881.65, 0.02, 655.53, 1.16),
    1989: (24_391.84, 60_979.61, 0.02, 731.76, 1.25),
    1990: (25_154.09, 68_602.06, 0.02, 868.96, 1.44),
    1991: (25_916.33, 70_126.55, 0.05, 2_210.51, 4.72),
    1992: (25_916.33, 73_175.53, 0.05, 2_362.96, 4.88),
    1993: (26_678.58, 83_846.96, 0.05, 2_858.42, 5.72),
    1994: (26_678.58, 91_469.41, 0.05, 3_239.54, 6.24),
    1995: (26_678.58, 91_469.41, 0.05, 3_239.54, 6.00),
}


def _valeurs_du_point_de_la_carmf() -> dict:
    import csv
    from pathlib import Path

    chemin = Path(__file__).resolve().parent.parent / "data/reference/regimes/valeurs_point.csv"
    with chemin.open(encoding="utf-8") as fichier:
        lignes = csv.DictReader(ligne for ligne in fichier if not ligne.startswith("#"))
        return {(int(ligne["annee"]), ligne["mesure"]): float(ligne["valeur"])
                for ligne in lignes if ligne["regime"] == "carmf_complementaire"}


@pytest.mark.exterieure("CARMF, chronologie, table des rendements, pages 95 et 96")
def test_le_forfait_de_la_carmf_achete_quatre_points_jusqu_en_1995():
    """Chronologie de la CARMF, page 20 : « Avant 1991 la cotisation du régime
    complémentaire est uniquement forfaitaire et rapporte 4 points ». Le point
    s'achète donc au quart du forfait de l'année, et la table des rendements
    (pages 95 et 96) le confirme jusqu'en 1995 : quatre fois la valeur du
    point, rapportées au forfait, rendent le rendement qu'elle publie (13,13 %
    en 1990, 13,12 % en 1991, 12,50 % en 1995)."""
    table = _valeurs_du_point_de_la_carmf()
    for annee, (forfait, valeur) in FORFAIT_ET_POINT_DE_LA_CARMF.items():
        achat = table[annee, "salaire_reference"] * table[annee, "taux_appel"]
        assert achat == pytest.approx(forfait / 4, abs=0.0005), annee
        assert table[annee, "valeur_service"] == pytest.approx(valeur), annee
    for annee, rendement in ((1990, 0.1313), (1991, 0.1312), (1995, 0.1250)):
        forfait, valeur = FORFAIT_ET_POINT_DE_LA_CARMF[annee]
        assert 4 * valeur / forfait == pytest.approx(rendement, abs=0.00005)


def test_la_proportionnelle_de_la_carmf_achete_au_prix_du_forfait_de_1983_a_1995(simulateur):
    """Chronologie de la CARMF, page 26 : la cotisation proportionnelle est
    assise sur le revenu « compris entre un minimum et un maximum » (page 20),
    et sa cotisation maximale attribue 1,02 point en 1983, 1,44 en 1990, 4,72
    en 1991, 6 en 1995 : ce qu'elle achète au quart du forfait de l'année.
    La fiche porte ce plancher, ce plafond et ce taux."""
    fiche = simulateur.catalogue["carmf_complementaire"]
    for annee, (plancher, plafond, taux, maximale, points) in PROPORTIONNELLE_DE_LA_CARMF.items():
        forfait = FORFAIT_ET_POINT_DE_LA_CARMF[annee][0]
        assert (plafond - plancher) * taux == pytest.approx(maximale, abs=0.006), annee
        # 1995 : la caisse écrit « 6 », sans décimale, quand le calcul rend 5,98.
        assert maximale / (forfait / 4) == pytest.approx(
            points, abs=0.02 if annee == 1995 else 0.005), annee
        periode = fiche.de_l_annee(annee)[0]
        assert periode.taux_cotisation_retraite == pytest.approx(taux), annee
        assert dict(periode.borne_basse_par_annee)[annee] == pytest.approx(plancher), annee
        assert dict(periode.borne_haute_par_annee)[annee] == pytest.approx(plafond), annee


def _points_de_la_carmf_au_plafond(annee: int, proportionnelle: bool) -> float:
    """Les points d'une année entière au plafond, à l'échelle d'après 1990 :
    quatre pour le forfait, ceux de la cotisation proportionnelle maximale au
    même prix, et le coefficient de 1,33 jusqu'en 1990 (« ce qui porte le
    nombre de points acquis avant 1991 à 5,32 par an au lieu de 4 », page 20)."""
    if annee >= 1996:
        return 10.0
    forfait = FORFAIT_ET_POINT_DE_LA_CARMF[annee][0]
    points = 4.0
    if proportionnelle and annee in PROPORTIONNELLE_DE_LA_CARMF:
        points += PROPORTIONNELLE_DE_LA_CARMF[annee][3] / (forfait / 4)
    return points * (1.33 if annee < 1991 else 1.0)


def test_le_medecin_installe_en_1983_compte_ses_points_d_avant_1996(simulateur):
    """Né le 10 janvier 1951, médecin libéral de janvier 1983 à janvier 2016, au
    plafond, parti à 65 ans le 1er février 2016. De 1983 à 1985, le forfait
    seul : la proportionnelle n'est due qu'« à partir de la 4e année
    d'affiliation » (page 20). De 1986 à 1995, le forfait et la proportionnelle
    maximale ; de 1996 à 2015, dix points ; un mois de 2016. Le tout servi
    78,55 € le point. Jusqu'à cette correction, les années d'avant 1996
    restaient au rendement de l'année du départ."""
    points = sum(_points_de_la_carmf_au_plafond(annee, proportionnelle=annee >= 1986)
                 for annee in range(1983, 2016)) + 10 / 12
    pension = _medecin_au_plafond(simulateur, 1951, 32.0, 65.0)
    assert pension.montant == pytest.approx(points * 78.55, abs=0.10)
    assert "rendement" not in pension.detail


def test_le_medecin_installe_en_1966_compte_trente_annees_de_forfait(simulateur):
    """Né le 10 janvier 1931, médecin libéral de janvier 1966 à janvier 1996, au
    plafond, parti à 65 ans le 1er février 1996 : quatre points par an de 1966
    à 1982, le forfait et la proportionnelle maximale de 1983 à 1995, les
    points d'avant 1991 portés par 1,33, et un mois de 1996 à dix points l'an,
    servis 68,53 € le point."""
    points = sum(_points_de_la_carmf_au_plafond(annee, proportionnelle=True)
                 for annee in range(1966, 1996)) + 10 / 12
    pension = _medecin_au_plafond(simulateur, 1931, 35.0, 65.0)
    assert pension.montant == pytest.approx(points * 68.53, abs=0.10)
    assert "rendement" not in pension.detail
