"""Le chômeur de 1982 au taux plein (correction n° 16 des lectures du Journal
officiel, action 191 ; fiche ``taux_plein_chomeurs_de_1982``).

Ordonnance n° 82-270 du 26 mars 1982, article 9 (LEGIARTI000006275868) : « En
outre, à compter du 1er juillet 1982 et jusqu'au 1er avril 1983, les assurés,
âgés d'au moins soixante ans et inscrits comme demandeur d'emploi à la date du
1er février 1982, peuvent bénéficier des dispositions de l'article L. 332 b du
code de la sécurité sociale sans avoir à satisfaire aux conditions posées par
l'article L. 333, dès lors qu'ils justifient, dans le régime général ou dans ce
régime et un ou plusieurs autres régimes obligatoires de base, d'une durée
d'assurance au moins égale à quarante trimestres. » L. 332 b est la pension de
l'inapte au travail, au taux de soixante-cinq ans dès soixante ans. Le
décret n° 82-628 du 21 juillet 1982, article 14 (LEGIARTI000006763436), la
réserve aux assurés « en situation de chômage constaté à la date d'entrée en
jouissance de leur pension et qui étaient inscrits comme demandeur d'emploi à
la date du 1er février 1982 » ; le décret n° 82-1054 du 13 décembre 1982,
article 2 (LEGIARTI000006272103), l'écrit pour les salariés agricoles.

Avant le 1er avril 1983, la pension du régime général liquidée à soixante ans
est de 25 % du salaire annuel moyen, et « majorée de 5 p. 100 du salaire annuel
moyen de base par année postérieure à cet âge » (décret n° 45-0179, article
70), ce que la caisse compte par trimestre, 1,25 point chacun, jusqu'à 50 % à
soixante-cinq ans : 30 % à soixante et un ans (fiche ``decote_avant_1983``).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import LigneRelevee

from facade import Simulateur, categories, commun

FRANCS_PAR_EURO = 6.55957
STATUT = "salarie_prive_non_cadre"
FICHE = "taux_plein_chomeurs_de_1982"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _depart(simulateur, naissance: int, mois: int, age: float, *, emploi=range(1952, 1982),
            chomage=(1982,), part: float = 0.5, affiliation: str = STATUT,
            motif: str = "chomage_indemnise", artisan=(), **options):
    """L'assuré né le 15 du mois ``mois`` de ``naissance``, salarié de chaque année
    d'``emploi`` à ``part`` du plafond, quatre trimestres chacune, artisan de même
    chaque année d'``artisan``, puis chômeur (``motif``) chaque année de
    ``chomage``, sans trimestre ni salaire, qui part à ``age`` : la date d'effet de
    sa pension, le résultat et ses pensions par régime."""
    plafond = simulateur.macro.plafond_securite_sociale
    lignes = [LigneRelevee(an, affiliation, part * plafond(an), 4) for an in emploi]
    lignes += [LigneRelevee(an, "artisan", part * plafond(an), 4) for an in artisan]
    lignes += [LigneRelevee(an, affiliation, 0.0, 0, motif) for an in chomage]
    carriere = simulateur.carriere_releve(naissance, "H", lignes, age,
                                          mois_naissance=mois, jour_naissance=15, **options)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return (commun.date_d_effet(carriere), resultat,
            {p.regime: p for p in resultat.pensions_par_regime})


def test_la_fiche_date_la_mesure(simulateur):
    """« à compter du 1er juillet 1982 et jusqu'au 1er avril 1983 », jour où
    l'ordonnance entre en vigueur ; soixante ans, quarante trimestres,
    l'inscription du 1er février 1982."""
    fiches = simulateur.scenario_actuel.fiches_datees
    assert categories.FICHE_DES_CHOMEURS_DE_1982 == FICHE
    assert not fiches.regle(FICHE, "1982-06-01")["existe"]
    for date in ("1982-07-01", "1983-03-01"):
        regle = fiches.regle(FICHE, date)
        assert regle["existe"] and (regle["age"], regle["trimestres"]) == (60, 40)
        assert set(regle["regimes"]) == {"regime_general", "msa_salaries"}
        assert str(regle["chomage"]["inscrit_le"]) == "1982-02-01"
    assert not fiches.regle(FICHE, "1983-04-01")["existe"]


def test_le_chomeur_de_soixante_et_un_ans_a_le_taux_plein_en_novembre_1982(simulateur):
    """L'exemple de la lecture du Journal officiel. Né le 15 octobre 1921,
    salarié de 1952 à 1981, 120 trimestres, chômeur indemnisé depuis janvier
    1982, soixante et un ans, pension du 1er novembre 1982 ; salaire annuel
    moyen de 40 000 F. Au taux de l'inapte, 50 %, sur 120 trimestres de 150 :

        40 000 F × 50 % × 120/150 = 16 000 F par an (2 439,18 €).

    L'assuré qui n'est pas chômeur a le taux de son âge, 30 % :
    40 000 F × 30 % × 120/150 = 9 600 F (1 463,51 €), ce que le modèle
    servait aussi au chômeur.

    Le salaire annuel moyen est proportionnel à la part du plafond tant
    qu'elle reste sous le plafond : la part se règle sur l'assuré qui n'est
    pas chômeur."""
    _, _, etalon = _depart(simulateur, 1921, 10, 61.0, chomage=())
    moyen = etalon["regime_general"].montant / (0.30 * 120 / 150)
    part = 0.5 * (40_000 / FRANCS_PAR_EURO) / moyen
    assert part < 1.0

    effet, salarie, pensions = _depart(simulateur, 1921, 10, 61.0, chomage=(), part=part)
    assert (effet, salarie.trimestres_valides) == ("1982-11-01", 120)
    assert salarie.taux_liquidation == pytest.approx(0.30)
    assert pensions["regime_general"].montant == pytest.approx(9_600 / FRANCS_PAR_EURO)

    effet, chomeur, pensions = _depart(simulateur, 1921, 10, 61.0, part=part)
    assert (effet, chomeur.trimestres_valides) == ("1982-11-01", 120)
    assert chomeur.taux_liquidation == pytest.approx(0.50)
    assert pensions["regime_general"].montant == pytest.approx(16_000 / FRANCS_PAR_EURO)


def test_la_mesure_vaut_du_1er_juillet_1982_au_1er_mars_1983(simulateur):
    """Le chômeur de soixante ans : la pension du 1er juin 1982, d'avant la
    mesure, a le taux de son âge, 25 % ; celle du 1er juillet, 50 %. Le
    chômeur de soixante et un ans, encore chômeur en 1983 : 50 % pour la
    pension du 1er mars 1983, la dernière d'avant le 1er avril ; celle du
    1er avril 1983 relève de l'ordonnance, qui demande cent cinquante
    trimestres à soixante ans, et a sa décote, 30 %."""
    effet, juin, _ = _depart(simulateur, 1922, 5, 60.0)
    assert effet == "1982-06-01" and juin.taux_liquidation == pytest.approx(0.25)
    effet, juillet, _ = _depart(simulateur, 1922, 6, 60.0)
    assert effet == "1982-07-01" and juillet.taux_liquidation == pytest.approx(0.50)
    effet, mars, _ = _depart(simulateur, 1922, 2, 61.0, chomage=(1982, 1983))
    assert effet == "1983-03-01" and mars.taux_liquidation == pytest.approx(0.50)
    effet, avril, _ = _depart(simulateur, 1922, 3, 61.0, chomage=(1982, 1983))
    assert effet == "1983-04-01" and avril.taux_liquidation == pytest.approx(0.30)


def test_il_faut_etre_inscrit_le_1er_fevrier_1982_et_chomeur_au_depart(simulateur):
    """Le chômeur de 1981 qui ne l'est plus en 1982, et le chômeur de 1982 qui
    a repris un emploi en 1983 avant sa pension du 1er mars : ni l'un ni
    l'autre n'est « en situation de chômage constaté à la date d'entrée en
    jouissance » inscrit le 1er février 1982 ; le taux de leur âge, 30 %."""
    _, ancien, _ = _depart(simulateur, 1921, 10, 61.0, emploi=range(1951, 1981),
                           chomage=(1981,))
    assert ancien.taux_liquidation == pytest.approx(0.30)
    _, repris, _ = _depart(simulateur, 1922, 2, 61.0, emploi=[*range(1952, 1982), 1983])
    assert repris.taux_liquidation == pytest.approx(0.30)


@pytest.mark.parametrize("motif", ["chomage_solidarite", "chomage_non_indemnise"])
def test_le_chomeur_que_l_assurance_chomage_n_indemnise_pas_aussi(simulateur, motif):
    """L'article 9 ne demande que l'inscription comme demandeur d'emploi, et
    l'article 14 du décret n° 82-628 la « situation de chômage constaté » : le
    chômeur que l'assurance chômage n'indemnise pas, ou plus, a lui aussi le
    taux de soixante-cinq ans, 50 %."""
    _, chomeur, _ = _depart(simulateur, 1921, 10, 61.0, motif=motif)
    assert chomeur.taux_liquidation == pytest.approx(0.50)


def test_la_duree_se_compte_aussi_dans_les_autres_regimes_de_base(simulateur):
    """« dans le régime général ou dans ce régime et un ou plusieurs autres
    régimes obligatoires de base » : trente-deux trimestres de salarié, en 1972
    et 1973 puis de 1976 à 1981, et huit d'artisan, en 1974 et 1975, font les
    quarante, et le taux de soixante-cinq ans au régime général ; quatre
    d'artisan, en 1975 seulement, trente-six trimestres, et le taux de
    soixante et un ans."""
    salarie = [1972, 1973, *range(1976, 1982)]
    _, quarante, pensions = _depart(simulateur, 1921, 10, 61.0, emploi=salarie,
                                    artisan=(1974, 1975))
    assert quarante.trimestres_valides == 40
    assert "taux 50.000%" in pensions["regime_general"].detail
    _, trente_six, pensions = _depart(simulateur, 1921, 10, 61.0, emploi=salarie,
                                      artisan=(1975,))
    assert trente_six.trimestres_valides == 36
    assert "taux 30.000%" in pensions["regime_general"].detail


def test_l_ircantec_sert_l_ancien_agent_sans_coefficient(simulateur):
    """L'arrêté du 30 décembre 1970, article 16, 6°, dans la rédaction de
    l'arrêté du 26 juillet 1983, écarte le coefficient d'anticipation « b) A
    compter du 1er juillet 1982, aux anciens agents remplissant les conditions
    fixées par l'article 9, alinéa 3, de l'ordonnance du 26 mars 1982
    susvisée ». L'agent contractuel de 1952 à 1981, chômeur en 1982, a ses
    points de l'Ircantec sans le coefficient de soixante et un ans de la table
    de 1970, 0,83, que garde l'agent qui n'est pas chômeur."""
    _, _, agent = _depart(simulateur, 1921, 10, 61.0, chomage=(),
                          affiliation="contractuel_public")
    _, _, chomeur = _depart(simulateur, 1921, 10, 61.0, affiliation="contractuel_public")
    assert "coefficient d'anticipation 0.8300" in agent["ircantec"].detail
    assert "anticipation" not in chomeur["ircantec"].detail
    assert chomeur["ircantec"].montant == pytest.approx(agent["ircantec"].montant / 0.83)


def test_le_minimum_de_pension_comme_l_inapte(simulateur):
    """Le décret n° 82-628, article 14 : « Ces assurés peuvent bénéficier des
    dispositions des articles L. 343, L. 345, L. 356, L. 676 et L. 685 du code
    de la sécurité sociale, dans les conditions prévues pour les assurés
    reconnus inaptes au travail en application de l'article L. 333 dudit
    code. » Le chômeur payé 5 % du plafond a la pension de l'inapte de même
    carrière, portée au minimum de L. 345 (fiche ``minimum_contributif``)."""
    _, _, inapte = _depart(simulateur, 1921, 10, 61.0, chomage=(), part=0.05,
                           invalidite={"inaptitude": True})
    _, _, chomeur = _depart(simulateur, 1921, 10, 61.0, part=0.05)
    assert "pension minimum" in inapte["regime_general"].detail
    assert chomeur["regime_general"].detail == inapte["regime_general"].detail
    assert chomeur["regime_general"].montant == pytest.approx(inapte["regime_general"].montant)


def test_il_faut_quarante_trimestres(simulateur):
    """Trente-six trimestres, de 1973 à 1981 : le taux de soixante et un ans,
    30 % ; quarante, de 1972 à 1981 : 50 %."""
    _, trente_six, _ = _depart(simulateur, 1921, 10, 61.0, emploi=range(1973, 1982))
    assert trente_six.trimestres_valides == 36
    assert trente_six.taux_liquidation == pytest.approx(0.30)
    _, quarante, _ = _depart(simulateur, 1921, 10, 61.0, emploi=range(1972, 1982))
    assert quarante.trimestres_valides == 40
    assert quarante.taux_liquidation == pytest.approx(0.50)


def test_le_salarie_agricole_aussi_et_les_complementaires_gardent_leur_coefficient(
        simulateur):
    """Le décret n° 82-1054, article 2, donne la même mesure au salarié
    agricole. Les complémentaires n'en suivent pas : aucun texte lu ne les y
    aligne, et l'ARRCO garde son coefficient d'anticipation."""
    _, _, agricole = _depart(simulateur, 1921, 10, 61.0, affiliation="salarie_agricole")
    assert "taux 50.000%" in agricole["msa_salaries"].detail
    _, _, prive = _depart(simulateur, 1921, 10, 61.0)
    assert "taux 50.000%" in prive["regime_general"].detail
    assert "anticipation" in prive["arrco"].detail
