"""L'agent non titulaire de soixante-trois ans, au taux plein dès le 1er juillet 1982
(fiche ``taux_plein_agents_non_titulaires_de_1982``).

Ordonnance n° 82-270 du 26 mars 1982, article 9 (LEGIARTI000006275868) : « Les
dispositions de la présente ordonnance entreront en vigueur le 1er avril 1983.
Toutefois, les personnels visés aux articles L. 351-16 et L. 351-17 du code du
travail, âgés d'au moins soixante-trois ans et justifiant d'une durée d'assurance
de 150 trimestres, bénéficient, dès le 1er juillet 1982, du taux plein défini à
l'article 1er de la présente ordonnance. » Ce sont « les agents non titulaires de
l'Etat, des collectivités locales, des établissements et entreprises publiques qui
n'ont pas accès actuellement au dispositif de la garantie de ressources » (rapport
au Président de la République, LEGIARTI000006759661). Le décret n° 82-1054 du 13
décembre 1982, article 2 (LEGIARTI000006272103), l'écrit pour les salariés
agricoles.

Avant le 1er avril 1983, le taux des autres ne croît qu'avec l'âge : 25 % à
soixante ans, 1,25 point par trimestre (fiche ``decote_avant_1983``), 40 % à
soixante-trois ans.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import LigneRelevee, Metier

from facade import Simulateur, categories, commun

FRANCS_PAR_EURO = 6.55957
AGENT, SALARIE = "contractuel_public", "salarie_prive_non_cadre"
FICHE = "taux_plein_agents_non_titulaires_de_1982"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _depart(simulateur, naissance: int, mois: int, age: float, *, avant: int,
            derniers: int, statut: str = AGENT, dernier: str | None = None,
            artisan=(), part: float = 0.5):
    """L'assuré né le 15 du mois ``mois`` de ``naissance``, affilié à ``statut``
    quatre trimestres par an les ``avant`` années qui précèdent celle de son départ,
    hors celles d'``artisan``, puis ``derniers`` trimestres l'année du départ, sous
    ``dernier`` s'il est dit : la date d'effet de sa pension, le résultat, et ses
    pensions par régime. Il gagne chaque année ``part`` du plafond."""
    plafond = simulateur.macro.plafond_securite_sociale
    annee = naissance + int((mois + 12 * age) // 12)
    lignes = [LigneRelevee(an, "artisan" if an in artisan else statut, part * plafond(an), 4)
              for an in range(annee - avant, annee)]
    lignes.append(LigneRelevee(annee, dernier or statut,
                               part * plafond(annee) * derniers / 4, derniers))
    carriere = simulateur.carriere_releve(naissance, "H", lignes, age,
                                          mois_naissance=mois, jour_naissance=15)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return (commun.date_d_effet(carriere), resultat,
            {p.regime: p for p in resultat.pensions_par_regime})


def test_la_fiche_date_la_mesure(simulateur):
    """« dès le 1er juillet 1982 », soixante-trois ans, cent cinquante trimestres ; le
    1er avril 1983, l'ordonnance vaut pour tous, dès soixante ans."""
    fiches = simulateur.scenario_actuel.fiches_datees
    assert categories.FICHE_DES_AGENTS_DE_1982 == FICHE
    assert not fiches.regle(FICHE, "1982-06-01")["existe"]
    for date in ("1982-07-01", "1983-03-01"):
        regle = fiches.regle(FICHE, date)
        assert regle["existe"] and (regle["age"], regle["trimestres"]) == (63, 150)
        assert set(regle["regimes"]) == {"regime_general", "msa_salaries"}
    assert not fiches.regle(FICHE, "1983-04-01")["existe"]


def test_l_agent_de_soixante_trois_ans_a_le_taux_plein_en_juillet_1982(simulateur):
    """Né le 15 juin 1919, agent non titulaire de 1945 à juin 1982 : trente-sept
    années de quatre trimestres et deux en 1982, cent cinquante. Salaire annuel moyen
    de 40 000 F, pension du 1er juillet 1982, à soixante-trois ans :

        40 000 F × 50 % × 150/150 = 20 000 F par an (3 048,98 €).

    Le salarié du privé de la même carrière a le taux de son âge, 40 % : 16 000 F
    (2 439,18 €). Il donne aussi le salaire annuel moyen, proportionnel à la part du
    plafond que l'un et l'autre gagnent."""
    juin_1919 = dict(avant=37, derniers=2)
    _, _, etalon = _depart(simulateur, 1919, 6, 63.0, statut=SALARIE, **juin_1919)
    part = 0.5 * (40_000 / FRANCS_PAR_EURO) / (etalon["regime_general"].montant / 0.40)
    assert part < 1.0

    for statut, taux, francs in ((SALARIE, 0.40, 16_000), (AGENT, 0.50, 20_000)):
        effet, resultat, pensions = _depart(simulateur, 1919, 6, 63.0, statut=statut,
                                            part=part, **juin_1919)
        assert (effet, resultat.trimestres_valides) == ("1982-07-01", 150)
        assert resultat.taux_liquidation == pytest.approx(taux)
        assert pensions["regime_general"].montant == pytest.approx(francs / FRANCS_PAR_EURO)


@pytest.mark.parametrize("naissance, mois, age, effet, taux", [
    (1919, 5, 63.0, "1982-06-01", 0.40),      # la veille de la mesure
    (1919, 6, 63.0, "1982-07-01", 0.50),
    (1920, 2, 63.0, "1983-03-01", 0.50),      # la dernière pension d'avant avril 1983
    (1920, 2, 62.75, "1982-12-01", 0.3875),   # soixante-deux ans et neuf mois
])
def test_la_mesure_a_ses_dates_et_son_age(simulateur, naissance, mois, age, effet, taux):
    """« dès le 1er juillet 1982 », « âgés d'au moins soixante-trois ans » : hors de là,
    le taux de l'âge, 25 % et 1,25 point par trimestre depuis soixante ans."""
    lu, resultat, _ = _depart(simulateur, naissance, mois, age, avant=38, derniers=2)
    assert lu == effet and resultat.trimestres_valides >= 150
    assert resultat.taux_liquidation == pytest.approx(taux)


def test_il_faut_cent_cinquante_trimestres_et_etre_encore_agent(simulateur):
    """« justifiant d'une durée d'assurance de 150 trimestres » : à cent quarante-neuf,
    40 %. L'ancien agent, salarié du privé l'année de son départ, a accès à la garantie
    de ressources et n'est plus de ces « personnels » : 40 % ; l'ancien salarié devenu
    agent, 50 %."""
    _, courte, _ = _depart(simulateur, 1919, 6, 63.0, avant=37, derniers=1)
    assert courte.trimestres_valides == 149
    assert courte.taux_liquidation == pytest.approx(0.40)
    _, ancien, _ = _depart(simulateur, 1919, 6, 63.0, avant=37, derniers=2, dernier=SALARIE)
    assert ancien.taux_liquidation == pytest.approx(0.40)
    _, devenu, _ = _depart(simulateur, 1919, 6, 63.0, avant=37, derniers=2, statut=SALARIE,
                           dernier=AGENT)
    assert devenu.taux_liquidation == pytest.approx(0.50)


@pytest.mark.parametrize("lignes", [
    # Agent jusqu'en 1975, ou jusqu'à la fin de 1981, sans emploi ensuite : il ne l'est
    # plus en juillet 1982.
    [(AGENT, range(1938, 1976))],
    [(AGENT, range(1938, 1982))],
    # Salarié, puis maire : affilié à l'Ircantec, mais élu, et non agent.
    [(SALARIE, range(1940, 1977)), ("elu_local", range(1977, 1983))],
    # Salarié, puis fonctionnaire cinq ans : un titulaire, que l'État rétablit au régime
    # général et à l'Ircantec faute de quinze ans de services.
    [(SALARIE, range(1940, 1977)), ("fonctionnaire_etat", range(1977, 1982))],
])
def test_qui_n_est_pas_agent_non_titulaire_a_son_depart_a_le_taux_de_son_age(
        simulateur, lignes):
    """« les agents non titulaires de l'Etat, des collectivités locales, des établissements
    et entreprises publiques » : né le 15 juin 1919, cent cinquante trimestres au moins,
    l'assuré part à soixante-trois ans, en juillet 1982, à 40 %."""
    plafond = simulateur.macro.plafond_securite_sociale
    carriere = simulateur.carriere_releve(1919, "H", [
        LigneRelevee(an, statut, 0.5 * plafond(an), 4) for statut, annees in lignes
        for an in annees], 63.0, mois_naissance=6, jour_naissance=15)
    assert _taux_du_regime_general(simulateur, carriere) == "40.000%"


def _taux_du_regime_general(simulateur, carriere) -> str:
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.trimestres_valides >= 150
    general = {p.regime: p for p in resultat.pensions_par_regime}["regime_general"]
    return general.detail.split("taux ")[1].split(" ")[0]


@pytest.mark.parametrize("l_annee_du_depart", [(AGENT, SALARIE), (SALARIE, AGENT)])
def test_deux_emplois_la_meme_annee_sans_leurs_mois(simulateur, l_annee_du_depart):
    """Un relevé ne dit que des années : agent non titulaire et salarié du privé l'année de
    son départ, l'assuré est de ces « personnels », dans quelque ordre qu'on les écrive."""
    plafond = simulateur.macro.plafond_securite_sociale
    carriere = simulateur.carriere_releve(1919, "H", [
        LigneRelevee(an, SALARIE, 0.5 * plafond(an), 4) for an in range(1940, 1982)] + [
        LigneRelevee(1982, statut, 0.1 * plafond(1982), 1) for statut in l_annee_du_depart],
        63.0, mois_naissance=6, jour_naissance=15)
    assert _taux_du_regime_general(simulateur, carriere) == "50.000%"


AGENT_EN_PLUS = Metier(AGENT, 50.0, 0.4, cumul=True)
AGENT_EN_PLUS_JUSQU_EN_MARS = Metier(AGENT, 50.0, 0.4, cumul=True, age_fin=62.75)


@pytest.mark.parametrize("metiers, taux", [
    # Il change d'emploi en mars 1982 : le second dit s'il est encore agent.
    ([Metier(AGENT, 20.0, 0.4), Metier(SALARIE, 62.75, 0.4)], "40.000%"),
    ([Metier(SALARIE, 20.0, 0.4), Metier(AGENT, 62.75, 0.4)], "50.000%"),
    # Salarié du privé, et agent en plus : jusqu'à son départ ; jusqu'en mars 1982
    # seulement, que le privé garde son statut ou en change ce mois-là.
    ([Metier(SALARIE, 20.0, 0.4), AGENT_EN_PLUS], "50.000%"),
    ([Metier(SALARIE, 20.0, 0.4), AGENT_EN_PLUS_JUSQU_EN_MARS], "40.000%"),
    ([Metier(SALARIE, 20.0, 0.4), Metier("salarie_prive_cadre", 62.75, 0.4),
      AGENT_EN_PLUS_JUSQU_EN_MARS], "40.000%"),
])
def test_le_dernier_emploi_date_dit_s_il_est_encore_agent(simulateur, metiers, taux):
    """Né le 15 juin 1919, l'assuré part en juillet 1982, à soixante-trois ans."""
    carriere = simulateur.carriere_parcours(1919, "H", metiers, 63.0,
                                            mois_naissance=6, jour_naissance=15)
    assert _taux_du_regime_general(simulateur, carriere) == taux


def test_le_releve_d_un_depart_de_fevrier_s_arrete_a_l_annee_d_avant(simulateur):
    """Né le 15 janvier 1920, soixante-trois ans, pension du 1er février 1983 : aucun
    trimestre civil de 1983 n'est écoulé, et le relevé de l'agent finit en 1982."""
    plafond = simulateur.macro.plafond_securite_sociale
    carriere = simulateur.carriere_releve(1920, "H", [
        LigneRelevee(an, AGENT, 0.5 * plafond(an), 4) for an in range(1940, 1983)], 63.0,
        mois_naissance=1, jour_naissance=15)
    assert commun.date_d_effet(carriere) == "1983-02-01"
    assert _taux_du_regime_general(simulateur, carriere) == "50.000%"


@pytest.mark.parametrize("motif, taux", [
    ("accident_travail", "50.000%"), ("sans_activite", "40.000%")])
def test_l_agent_en_conge_reste_agent(simulateur, motif, taux):
    """« Les agents non titulaires [...] bénéficient, en cas d'accident du travail ou de
    maladie professionnelle, d'un congé pendant toute la période d'incapacité de travail »
    (décret n° 80-552, article 9, LEGIARTI000006368486) : ils gardent leur emploi, que
    l'année sans activité suppose quitté."""
    plafond = simulateur.macro.plafond_securite_sociale
    carriere = simulateur.carriere_releve(1919, "H", [
        LigneRelevee(an, AGENT, 0.5 * plafond(an), 4) for an in range(1940, 1982)]
        + [LigneRelevee(1982, AGENT, 0.0, 2, type_periode=motif)], 63.0,
        mois_naissance=6, jour_naissance=15)
    assert _taux_du_regime_general(simulateur, carriere) == taux


def test_la_duree_se_compte_aussi_dans_les_autres_regimes_de_base(simulateur):
    """« dans le régime général ou dans ce régime et un ou plusieurs autres régimes de
    base obligatoires » (décret n° 82-628, article 13, LEGIARTI000006763435) : dix ans
    d'artisan, de 1950 à 1959, comptent dans les cent cinquante."""
    _, resultat, pensions = _depart(simulateur, 1919, 6, 63.0, avant=37, derniers=2,
                                    artisan=range(1950, 1960))
    assert resultat.trimestres_valides == 150
    assert "taux 50.000%" in pensions["regime_general"].detail
