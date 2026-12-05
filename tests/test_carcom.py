"""La complémentaire des ouvriers mineurs (CARCOM), servie à son âge.

Fiche préparée le 24 novembre 2026 hors du dépôt (dossier du projet
`architecture/complementaires-des-mines/`), relue le 29 novembre, intégrée le
3 décembre. Chaque valeur attendue vient d'un texte ou d'un calcul posé à la
main sur les séries du dépôt, jamais de ce que rend le code :

- Les ouvriers des Charbonnages ont un « régime complémentaire de retraite »
  depuis le protocole UNIRS–Charbonnages de France du 25 avril 1960 (avis de
  l'arrêté du 6 novembre 1967, JORFTEXT000000849607), en points de l'Arrco
  puis de l'Agirc-Arrco ; le régime des mines est fermé aux recrutés du
  1er septembre 2010 (décret n° 2010-975).
- Décision A, prise le 29 novembre 2026 : la complémentaire n'est servie qu'à
  soixante ans quand la pension des mines part à cinquante ou cinquante-cinq
  (reprise de 1971, question écrite n° 207 de 1993 : « prendre en charge les
  droits qu'à partir de l'âge de soixante ans » ; mission flash de 2021 :
  « entre 55 et 60 voire 62 ans », les mineurs « ne peuvent pas percevoir leur
  complémentaire retraite »).
- Accord du 8 décembre 1961, annexe A, article 19, « 4 - Mineurs de fond »
  (du 1er juillet 2011), et accord du 17 novembre 2017, article 85, 1 : « Les
  salariés, relevant du régime spécial de la sécurité sociale dans les mines,
  qui ont accompli 30 ans de services miniers validés par la CANSSM, dont 15
  ans au fond [...], peuvent bénéficier d'une retraite complémentaire
  liquidée sans application de coefficients d'anticipation à partir de 60
  ans. »

Le calcul à la main de l'ouvrier né en janvier 1960 : 4 319,87 points de
tranche 1 de 1976 à janvier 2015 (essai du 24 novembre, LISEZ-MOI.md, § 3),
au salaire moyen de la série du dépôt, × 1,2714 €, la valeur du point de
l'Agirc-Arrco au 1er janvier 2020 (`valeurs_point.csv`) = 5 492,28 €.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.calendrier import DateMois

from facade import Simulateur, departs

STATUT = "mineur"
REGIME = "carcom"
VALEUR_DU_POINT_2020 = 1.2714
POINTS_DE_1976_A_2015 = 4319.87


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _ouvrier(s, naissance: int, debut: float, depart: float):
    return s.carriere_simple(
        annee_naissance=naissance, sexe="H", affiliation=STATUT, mois_naissance=1,
        jour_naissance=15, age_debut=debut, age_liquidation=depart, niveau_salaire=1.0,
        profil_carriere="plat")


def _departs(s, carriere) -> list[tuple[DateMois, list[str], str]]:
    return [(d.date, sorted(d.regimes), d.motif)
            for d in departs.departs(s.scenario_actuel, carriere)]


def _date_de(s, carriere, regime: str) -> DateMois:
    """La date du départ qui sert `regime` ; un départ unique, qui ne nomme
    pas ses régimes, les sert tous."""
    liste = _departs(s, carriere)
    if len(liste) == 1:
        return liste[0][0]
    for date, regimes, _ in liste:
        if regime in regimes:
            return date
    raise AssertionError(f"{regime} n'est pas servi : {liste}")


# -- le routage ------------------------------------------------------------------

def test_avant_1961_les_mines_seules(s):
    assert set(s.affiliations.regimes(STATUT, 1955, 1950)) == {"mines"}


def test_de_1961_a_2018_la_carcom_et_la_tranche_2(s):
    assert set(s.affiliations.regimes(STATUT, 1980, 1976)) == {
        "mines", REGIME, "arrco_tranche_2"}


def test_depuis_2019_la_carcom_en_points_de_l_agirc_arrco(s):
    assert set(s.affiliations.regimes(STATUT, 2020, 1976)) == {"mines", REGIME}


def test_le_recrute_de_2011_releve_du_droit_commun(s):
    assert REGIME not in s.affiliations.regimes(STATUT, 2015, 2011)


# -- l'âge et le coefficient -----------------------------------------------------

def test_parti_a_cinquante_cinq_ans_la_carcom_attend_soixante_ans(s):
    """Né le 15 janvier 1960, à la mine de seize ans à cinquante-cinq : la
    pension des mines au 1er février 2015 ; la CARCOM, et la tranche 2 de
    l'Arrco qui partage ses années, au 1er février 2020, à soixante ans, et
    non à l'âge légal de sa génération, soixante-deux ans (article 85, 1)."""
    carriere = _ouvrier(s, 1960, 16.0, 55.0)
    assert _date_de(s, carriere, "mines") == DateMois(2015, 2)
    assert _date_de(s, carriere, REGIME) == DateMois(2020, 2)
    assert _date_de(s, carriere, "arrco_tranche_2") == DateMois(2020, 2)


def test_a_soixante_ans_sans_coefficient_d_anticipation(s):
    """Trente-neuf ans de services miniers : ses points sans coefficient,
    4 319,87 × 1,2714 = 5 492,28 €, là où le moteur, qui la liquidait avec la
    base, les servait sous 0,43 dès 2015."""
    carriere = _ouvrier(s, 1960, 16.0, 55.0)
    resultat = s.scenario_actuel.calculer(carriere)
    [carcom] = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    assert carcom.montant_a_l_effet == pytest.approx(
        POINTS_DE_1976_A_2015 * VALEUR_DU_POINT_2020, abs=1.0)


def test_parti_a_soixante_deux_ans_un_seul_depart(s):
    carriere = _ouvrier(s, 1960, 16.0, 62.0)
    assert len(_departs(s, carriere)) == 1


def test_sans_trente_ans_de_services_l_age_legal(s):
    """Entré à la mine à trente-cinq ans, vingt ans de services à cinquante-
    cinq : pas de règle des mineurs de fond, l'âge légal de sa génération,
    soixante-deux ans, le 1er février 2022."""
    carriere = _ouvrier(s, 1960, 35.0, 55.0)
    assert _date_de(s, carriere, "mines") == DateMois(2015, 2)
    assert _date_de(s, carriere, REGIME) == DateMois(2022, 2)


def test_avant_2011_a_soixante_ans_aussi(s):
    """Né le 15 janvier 1945, parti à cinquante-cinq ans le 1er février 2000 :
    la CARCOM au 1er février 2005, comme l'Arrco reprenait les droits des
    employés des mines, « à partir de l'âge de soixante ans »."""
    carriere = _ouvrier(s, 1945, 16.0, 55.0)
    assert _date_de(s, carriere, "mines") == DateMois(2000, 2)
    assert _date_de(s, carriere, REGIME) == DateMois(2005, 2)


# -- ce que la relecture a trouvé ------------------------------------------------

def test_la_tranche_2_attend_la_carcom_et_ne_la_devance_pas(s):
    """Parti à cinquante-huit ans, le mineur n'a rien de sa complémentaire
    avant soixante ans (décision A) : la tranche 2 de l'Arrco, qui partage les
    années de la CARCOM, part avec elle, et non au départ sous le coefficient
    de cinquante-huit ans."""
    carriere = _ouvrier(s, 1960, 16.0, 58.0)
    assert _date_de(s, carriere, "mines") == DateMois(2018, 2)
    assert _date_de(s, carriere, "arrco_tranche_2") == DateMois(2020, 2)


def test_avant_2011_la_duree_du_taux_plein_est_celle_du_regime_general(s):
    """Né en janvier 1945, cent cinquante-six trimestres de mine quand sa
    génération en demande cent soixante pour le taux plein du régime général
    (L. 351-1, D. 351-1-1) : à soixante ans, en 2005, l'Arrco lui applique la
    table des trimestres manquants, un an, 0,96 (accord du 13 novembre 2003),
    et non l'exonération que les cent vingt trimestres du régime des mines lui
    prêteraient. 3 590,74 points × 1,0886 € × 0,96 = 3 752,52 €."""
    carriere = _ouvrier(s, 1945, 16.0, 55.0)
    resultat = s.scenario_actuel.calculer(carriere)
    [carcom] = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    assert carcom.montant_a_l_effet == pytest.approx(3590.74 * 1.0886 * 0.96, abs=1.0)


def test_les_regles_de_l_arrco_nomment_la_carcom():
    """Ses points sont ceux de l'Arrco, puis de l'Agirc-Arrco : la majoration
    pour enfants de 5 % des points de 1999 à 2011 (accord de 1961, annexe A,
    article 94), la cotisation maladie de 1 % des complémentaires (L. 131-2),
    le versement unique sous cent points, les contributions d'équilibre."""
    import yaml
    from retraite_notionnelle.config import RACINE_DONNEES
    legislation = RACINE_DONNEES / "reference" / "legislation"
    lignes = [l.split(",") for l in (legislation / "majoration_enfants_points.csv")
              .read_text(encoding="utf-8").splitlines() if l and not l.startswith("#")]
    assert any(REGIME in l[0].split() and l[1:3] == ["1999", "2011"] and l[5].split()[-1] == "0.05"
               for l in lignes)
    prelevements = yaml.safe_load((legislation / "prelevements_remuneration.yaml")
                                  .read_text(encoding="utf-8"))
    assert REGIME in prelevements["pensions"]["maladie_complementaire"]["regimes"]
    contributions = yaml.safe_load((legislation / "contributions_equilibre_agirc_arrco.yaml")
                                   .read_text(encoding="utf-8"))
    assert {c["code"] for c in contributions["contributions"] if REGIME in c["regimes"]} >= {
        "agff", "ceg"}
    unique = yaml.safe_load((RACINE_DONNEES / "reference" / "regles"
                             / "versement_unique_agirc_arrco.yaml").read_text(encoding="utf-8"))
    assert all(any(REGIME in a["regimes"] for a in v["contenu"]["parametres"]["allocations"])
               for v in unique["versions"] if v["contenu"]["parametres"].get("allocations"))


# -- la pension du régime général, que l'Agirc-Arrco suit depuis 2011 --------------

def _mineur_puis(s, naissance: int, fin_mine: float, metier: str, depart: float,
                 debut: float = 16.0):
    from retraite_notionnelle.types_du_pont.carriere import Metier
    return s.carriere_parcours(
        annee_naissance=naissance, sexe="H", mois_naissance=1, jour_naissance=15,
        metiers=[Metier(affiliation=STATUT, age_debut=debut),
                 Metier(affiliation=metier, age_debut=fin_mine)],
        age_liquidation=depart)


def test_la_carriere_longue_du_regime_general_avance_la_carcom(s):
    """Né le 15 janvier 1960, à la mine de seize à quarante ans, vingt-quatre
    ans de services, puis salarié jusqu'à soixante ans : le régime général le
    sert au 1er février 2020 par la carrière longue, à taux plein. La CARCOM,
    et la tranche 2 qui partage ses années, se liquident alors avec lui, sans
    coefficient : « Le participant bénéficie de sa pension au titre du présent
    régime avant l'âge visé au paragraphe 1. et sans application des
    coefficients viagers [...] à l'âge auquel il a obtenu la pension
    d'assurance vieillesse du régime général [...] à taux plein » (accord du
    17 novembre 2017, article 84, 3 ; annexe E de 2011, article 2 bis), et non
    à soixante-deux ans, l'âge légal de sa génération."""
    carriere = _mineur_puis(s, 1960, 40.0, "salarie_prive_non_cadre", 60.0)
    assert _date_de(s, carriere, "regime_general") == DateMois(2020, 2)
    assert _date_de(s, carriere, REGIME) == DateMois(2020, 2)
    assert _date_de(s, carriere, "arrco_tranche_2") == DateMois(2020, 2)
    resultat = s.scenario_actuel.calculer(carriere)
    [carcom] = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    assert "anticipation" not in carcom.detail


@pytest.mark.parametrize("naissance", [1955, 1960])
def test_sans_pension_du_regime_general_pas_de_table_des_trimestres(s, naissance):
    """À la mine de vingt-deux à cinquante ans, vingt-huit ans de services,
    puis fonctionnaire de l'État jusqu'à soixante-deux ans : cent soixante
    trimestres, six ou sept de moins que sa génération n'en demande, et aucune
    pension du régime général ni du régime agricole. La table des trimestres
    manquants est « subordonnée à la liquidation de la pension d'assurance
    vieillesse par les régimes de base visés » : le régime général et le
    régime agricole (annexe E de 2011, articles 2 et 4, en 2017 ; accord du
    17 novembre 2017, articles 84, 3, et 85, 3, en 2022). Reste le coefficient
    de l'âge, cinq ans avant soixante-sept : 0,78 (article 84, 2), et non 0,94
    ou 0,93."""
    carriere = _mineur_puis(s, naissance, 50.0, "fonctionnaire_etat", 62.0, debut=22.0)
    resultat = s.scenario_actuel.calculer(carriere)
    [carcom] = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    assert "coefficient d'anticipation 0.7800" in carcom.detail


def test_une_demande_plus_tardive_garde_sa_date_sans_coefficient(s):
    """Le même mineur demande sa CARCOM à soixante et un ans : elle part en
    février 2021, à sa demande, et toujours sans coefficient, le régime
    général l'ayant servi au taux plein un an plus tôt (article 84, 3)."""
    from retraite_notionnelle.types_du_pont.carriere import Metier
    carriere = s.carriere_parcours(
        annee_naissance=1960, sexe="H", mois_naissance=1, jour_naissance=15,
        metiers=[Metier(affiliation=STATUT, age_debut=16.0),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=40.0)],
        age_liquidation=60.0, demandes_de_pension={REGIME: 61.0})
    assert _date_de(s, carriere, REGIME) == DateMois(2021, 2)
    resultat = s.scenario_actuel.calculer(carriere)
    [carcom] = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    assert "anticipation" not in carcom.detail


def test_de_2004_a_2011_la_carriere_longue_avance_deja_la_carcom(s):
    """Né le 15 janvier 1950, à la mine de quinze à quarante ans, puis
    salarié : le régime général le sert en février 2008, à cinquante-huit ans,
    par la carrière longue. L'accord du 13 novembre 2003, article 1er, sert
    alors sans abattement l'Arrco de qui a liquidé sa pension à taux plein
    « en application de l'article 23 de la loi n° 2003-775 du 21 août 2003 » :
    la CARCOM part avec lui, et non à soixante ans, en février 2010."""
    carriere = _mineur_puis(s, 1950, 40.0, "salarie_prive_non_cadre", 58.0, debut=15.0)
    assert _date_de(s, carriere, "regime_general") == DateMois(2008, 2)
    assert _date_de(s, carriere, REGIME) == DateMois(2008, 2)
    resultat = s.scenario_actuel.calculer(carriere)
    [carcom] = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    assert "anticipation" not in carcom.detail


def test_le_salarie_agricole_devenu_salarie_se_calcule(s):
    """Une carrière au régime général et au régime agricole, qui demande l'un
    après l'autre : chacun s'ouvre une fois, sans s'interroger sans fin."""
    from retraite_notionnelle.types_du_pont.carriere import Metier
    carriere = s.carriere_parcours(
        annee_naissance=1955, sexe="H", mois_naissance=1, jour_naissance=15,
        metiers=[Metier(affiliation="salarie_agricole", age_debut=16.0),
                 Metier(affiliation="salarie_prive_non_cadre", age_debut=40.0)],
        age_liquidation=60.0, demandes_de_pension={"regime_general": 61.0})
    assert s.scenario_actuel.calculer(carriere).pension_annuelle > 0


def test_le_recrute_d_apres_septembre_2010_n_a_pas_de_services_miniers(s):
    """Né le 15 janvier 1990, entré à la mine à vingt-cinq ans, en 2015, et
    parti à soixante-quatre, en février 2054, avec cent cinquante-six
    trimestres des cent soixante-douze de sa génération. Recruté après le
    1er septembre 2010, il n'est pas affilié au régime des mines (décret
    n° 2010-975) mais au régime général et à l'Agirc-Arrco, comme le salarié
    non cadre : ses trente-neuf ans ne sont pas des « services miniers validés
    par la CANSSM » (accord du 17 novembre 2017, article 85, 1), et son
    Agirc-Arrco prend le coefficient de l'âge, trois ans avant soixante-sept,
    0,88 (article 84, 2), comme celle du salarié, et non aucun."""
    def agirc_arrco(statut):
        carriere = s.carriere_simple(
            annee_naissance=1990, sexe="H", affiliation=statut, mois_naissance=1,
            jour_naissance=15, age_debut=25.0, age_liquidation=64.0,
            niveau_salaire=1.0, profil_carriere="plat")
        resultat = s.scenario_actuel.calculer(carriere)
        [pension] = [p for p in resultat.pensions_par_regime if p.regime == "agirc_arrco"]
        return pension.detail
    assert "coefficient d'anticipation 0.8800" in agirc_arrco(STATUT)
    assert agirc_arrco(STATUT) == agirc_arrco("salarie_prive_non_cadre")


def test_depuis_2019_la_duree_sans_pension_du_regime_general_n_exonere_plus(s):
    """Né le 15 janvier 1958, à la mine de vingt à quarante-cinq ans,
    vingt-cinq ans de services (pas les trente de l'article 85, 1), puis
    fonctionnaire de l'État jusqu'à soixante-deux ans, en février 2020 :
    cent soixante-huit trimestres, un de plus que sa génération n'en demande,
    mais aucune pension du régime général ni du régime agricole. Depuis 2019, la lettre de
    l'accord du 17 novembre 2017 ne sert sans coefficient avant soixante-sept
    ans qu'« à l'âge auquel il a obtenu la pension d'assurance vieillesse du
    régime général ou du régime des assurances sociales agricoles à taux
    plein » (article 84, 3) ; l'article 5 de l'annexe E de 2011, qui comptait
    ses services miniers dans la durée, n'y est plus (lot du 4 décembre 2026,
    Q55). Reste le coefficient de l'âge, cinq ans avant soixante-sept : 0,78
    (article 84, 2), et non aucun."""
    carriere = _mineur_puis(s, 1958, 45.0, "fonctionnaire_etat", 62.0, debut=20.0)
    resultat = s.scenario_actuel.calculer(carriere)
    [carcom] = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    assert "coefficient d'anticipation 0.7800" in carcom.detail


def test_de_2011_a_2018_la_duree_l_exonere_encore(s):
    """Le même, né en 1953, parti à soixante-deux ans en février 2015 : l'annexe
    E de 2011, article 5, l'exonère encore par la durée, services miniers
    compris ; sa CARCOM est servie sans coefficient."""
    carriere = _mineur_puis(s, 1953, 45.0, "fonctionnaire_etat", 62.0, debut=20.0)
    resultat = s.scenario_actuel.calculer(carriere)
    [carcom] = [p for p in resultat.pensions_par_regime if p.regime == REGIME]
    assert "anticipation" not in carcom.detail, carcom.detail


@pytest.mark.parametrize("metier, regimes", [
    ("artisan", ["rci", "rco_artisans"]), ("commercant", ["rci", "nric"])])
def test_le_rci_du_mineur_devenu_independant_suit_son_reglement(s, metier, regimes):
    """Né le 15 janvier 1958, à la mine de vingt à quarante-cinq ans, puis
    artisan ou commerçant jusqu'à soixante, parti à soixante-deux ans en
    février 2020 avec la durée de sa génération. Le RCI emprunte le barème de
    l'Agirc-Arrco, mais non son accord : son règlement l'exonère au taux plein
    du régime de base (fiche `abattement_rci`), et la lettre de l'article 84, 3
    de l'accord de 2017, qui ne vise que les régimes de l'accord, ne le touche
    pas. Ses points sont servis sans coefficient."""
    from retraite_notionnelle.types_du_pont.carriere import Metier
    carriere = s.carriere_parcours(
        annee_naissance=1958, sexe="H", mois_naissance=1, jour_naissance=15,
        metiers=[Metier(affiliation=STATUT, age_debut=20.0),
                 Metier(affiliation=metier, age_debut=45.0),
                 Metier(affiliation="sans_activite", age_debut=60.0)],
        age_liquidation=62.0)
    resultat = s.scenario_actuel.calculer(carriere)
    for pension in resultat.pensions_par_regime:
        if pension.regime in regimes:
            assert "anticipation" not in pension.detail, (pension.regime, pension.detail)
