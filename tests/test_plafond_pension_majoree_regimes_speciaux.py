"""La pension majorée pour enfants, et son plafond, dans les régimes spéciaux
(fiches ``majoration_enfants_plafond_regimes_speciaux`` et
``majoration_enfants_plafond_crpcen``, action 193).

Chacun de ces règlements majore la pension de qui a élevé trois enfants, et
borne la pension ainsi majorée au salaire qui l'a liquidée :

- SEITA : « Le total de la pension et des majorations pour enfants ne peut
  excéder le montant des émoluments soumis à retenue » (décret n° 62-766,
  article 118, LEGIARTI000006324645) ;
- Opéra : « sans que le montant de la pension majorée puisse excéder le montant
  des émoluments de base déterminés à l'article 15 » (décret n° 68-382,
  article 18, LEGIARTI000006765568 à LEGIARTI000019138600) ;
- Comédie-Française : la même phrase, aux émoluments de l'article 13 (décret
  n° 68-960, article 16, LEGIARTI000006765449 et LEGIARTI000006765450) ;
- Banque de France : « sans que le montant de la pension majorée puisse excéder
  celui la rémunération cotisable déterminée à l'article 30 » (décret
  n° 2007-262, annexe, article 35, IV, LEGIARTI000006778516 à
  LEGIARTI000047909725) ;
- députés : « à 10 % de son montant pour les trois premiers enfants et à 5 % par
  enfant au-delà du troisième, sans que le montant de la pension majorée puisse
  excéder le montant défini au 1 de l'article 37 », l'indemnité d'un député en
  activité (règlement de leur caisse, article 25, JO du 4 janvier 2018,
  JORFARTI000036376125) ;
- industries électriques et gazières : « Ces majorations ne pourront porter la
  prestation pension au-delà du montant total du salaire ou traitement » (statut
  de 1946, annexe 3, article 5, LEGIARTI000006632496) ; « La majoration visée au
  présent article ne peut porter les pensions visées à la présente annexe
  au-delà du salaire de référence » (même annexe, article 21, depuis juillet
  2008, LEGIARTI000019226006 à LEGIARTI000052046924) ;
- SNCF, depuis juillet 2008 : « elle ne peut, en s'ajoutant à la pension, porter
  le montant de celle-ci au-delà de la rémunération servant de base au calcul de
  la pension » (décret n° 2008-639, article 16, LEGIARTI000019108321 à
  LEGIARTI000048240189) ;
- RATP, depuis juillet 2008 : « sans que le total de la pension majorée ne puisse
  excéder le montant des éléments de rémunération déterminés à l'article 22 »
  (décret n° 2008-637, article 25, LEGIARTI000019104837 à LEGIARTI000047910443) ;
- clercs de notaires : « sans que le total de la pension majorée puisse excéder
  le montant du salaire annuel de base déterminé à l'article 22 » (décret
  n° 51-721 du 8 juin 1951, article 25, JO du 9 juin 1951, lu sur fac-similé,
  puis LEGIARTI000006773234) ; « Le montant total de la pension et des
  majorations visées aux articles 85, deuxième alinéa, et 94 ne peut être
  supérieur au montant du salaire annuel de base déterminé à l'article 89 »
  (décret n° 90-1215, article 97, LEGIARTI000006775262, puis
  LEGIARTI000024573582).

La pension que le plafond compare au salaire porte sa surcote. La caisse des
industries électriques et gazières le chiffre (circulaire n° 2024/04, § 4,
« Monsieur C ») : 75 % de taux, 25 % de surcote, 10 % pour trois enfants, soit
103,125 %, « ramené à 100 % ». Celle de la SNCF l'écrit : « La pension augmentée
de la majoration pour enfants ne peut pas dépasser la rémunération de base. Dans
le cas d'un dépassement, une réduction proportionnelle de la pension et de la
majoration pour enfants est opérée ». Le modèle rend le même total, la pension
entière et la majoration réduite. L'article 97 des
clercs de notaires nomme les majorations qu'il borne, sans la surcote de
l'article 85-1 ; leur caisse la compte dans la pension, « salaire annuel moyen x
taux de pension x éventuel taux de décote ou de surcote », dont « le montant […],
augmenté de la majoration enfants, ne peut pas dépasser le montant du salaire
servant au calcul de votre pension de retraite » (« Le montant de votre pension »,
et l'annexe « Les majorations de la pension de retraite CRPCEN » de mars 2024,
lues le 28 décembre 2026).

Le modèle servait la majoration entière. Les parts attendues se posent à la main.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur

FICHE = "majoration_enfants_plafond_regimes_speciaux"
FICHE_DES_CLERCS = "majoration_enfants_plafond_crpcen"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _parts(simulateur: Simulateur, statut: str, naissance: int, entree: float, depart: float,
           enfants: int, jour: int = 1, **faits) -> tuple[float, float, str]:
    """La pension du père né en janvier, puis sa majoration pour enfants, en
    parts du salaire qui l'a liquidée ; et ce que le détail dit de la majoration."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=jour, sexe="H",
        metiers=[Metier(statut, entree, 1.0)], age_liquidation=depart,
        macro=simulateur.macro, nombre_enfants=enfants, **faits)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = resultat.pensions_par_regime[0]
    # Le salaire et la pension aux mêmes euros : elle est servie au départ demandé.
    assert "servie depuis" not in pension.detail, pension.detail
    salaire = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    majoration = next((a for a in resultat.avantages_appliques
                       if a.code == "majoration_enfants"), None)
    servie = 0.0 if majoration is None else dict(majoration.par_regime)[pension.regime]
    return pension.montant / salaire, servie / salaire, "" if majoration is None else majoration.detail


@pytest.mark.parametrize("statut, naissance, entree, depart, enfants, jour, pension", [
    # Le clerc parti à soixante-dix ans en février 2000 : 75 %, et 5 % de pension
    # par année cotisée après soixante-cinq ans, cinq années, soit 93,75 % ; trois
    # enfants la porteraient à 103,125 %.
    ("clerc_de_notaire", 1930, 20, 70, 3, 15, 0.9375),
    # Le même en février 1985, sous l'article 25 du décret de 1951.
    ("clerc_de_notaire", 1915, 22.5, 70, 3, 15, 0.9375),
    # L'Opéra et la Comédie-Française : vingt trimestres de surcote, de soixante à
    # soixante-cinq ans, 93,75 % aussi.
    ("personnel_opera", 1950, 20, 65, 3, 1, 0.9375),
    ("personnel_comedie_francaise", 1950, 20, 65, 3, 1, 0.9375),
    # La SNCF, la RATP et les industries électriques et gazières, partis en janvier
    # 2020, aussi : le « Monsieur C » de la circulaire.
    ("agent_sncf", 1955, 20, 65, 3, 1, 0.9375),
    ("agent_ratp", 1955, 20, 65, 3, 1, 0.9375),
    ("agent_ieg", 1955, 20, 65, 3, 1, 0.9375),
    # Sans surcote, 75 % : huit enfants, 35 %, la porteraient à 101,25 %.
    ("agent_sncf", 1950, 20, 60, 8, 1, 0.75),
    ("agent_ratp", 1950, 20, 60, 8, 1, 0.75),
    ("agent_ieg", 1955, 20, 60, 8, 1, 0.75),
    # Le même agent des IEG en janvier 1990, sous le statut de 1946.
    ("agent_ieg", 1935, 20, 55, 8, 1, 0.75),
    ("personnel_opera", 1930, 20, 60, 8, 1, 0.75),
    ("personnel_comedie_francaise", 1930, 20, 60, 8, 1, 0.75),
    # Le clerc parti à soixante ans en février 2010, sans surcote, aussi.
    ("clerc_de_notaire", 1950, 20, 60, 8, 15, 0.75),
    # Le député de quarante annuités à 2,11 %, 84,4 % : cinq enfants, 20 %, la
    # porteraient à 101,28 %.
    ("parlementaire", 1945, 23, 63, 5, 1, 0.844),
])
def test_la_pension_majoree_ne_depasse_pas_le_salaire(
        simulateur, statut, naissance, entree, depart, enfants, jour, pension):
    part, majoration, detail = _parts(simulateur, statut, naissance, entree, depart, enfants, jour)
    assert part == pytest.approx(pension, abs=1e-5)
    assert majoration == pytest.approx(1.0 - pension, abs=1e-5)
    assert "bornée au salaire de la pension dans un régime spécial" in detail


@pytest.mark.parametrize("statut", ["agent_sncf", "agent_ratp"])
def test_a_la_sncf_et_a_la_ratp_le_plafond_commence_en_juillet_2008(simulateur, statut):
    """Nés en juin et en juillet 1948, entrés à vingt ans et partis à soixante, le 1er juin et le
    1er juillet 2008, pères de huit enfants : 75 % et 35 % de majoration, 101,25 % du salaire au
    premier, dont le règlement n'est pas lu ; le second s'arrête au salaire. Sept enfants, 30 %,
    ne l'atteignent pas : 97,5 %."""
    def total(mois: int, enfants: int) -> float:
        carriere = Carriere.depuis_parcours(
            annee_naissance=1948, mois_naissance=mois, jour_naissance=1, sexe="H",
            metiers=[Metier(statut, 20, 1.0)], age_liquidation=60, macro=simulateur.macro,
            nombre_enfants=enfants)
        resultat = simulateur.scenario_actuel.calculer(carriere)
        [pension] = resultat.pensions_par_regime
        salaire = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
        return resultat.pension_annuelle / salaire

    assert total(6, 8) == pytest.approx(1.0125, abs=1e-5)
    assert total(7, 8) == pytest.approx(1.0, abs=1e-5)
    assert total(7, 7) == pytest.approx(0.975, abs=1e-5)


def test_le_monsieur_z_de_la_caisse_des_ieg(simulateur):
    """« Monsieur Z bénéficie d'une pension au taux maximum de 75 %. Il a 7 enfants
    dont un handicapé. Il bénéficie d'une majoration de pension pour enfants élevés
    de 35 %. Son taux de pension avant plafonnement serait de […] 101.25 %. Après
    plafonnement, son taux de pension sera ramené à 100 %. » (circulaire n° 2024/02,
    § 5). Elle ne dit ni sa naissance ni sa carrière : né ici en janvier 1955, entré
    à vingt ans et parti à soixante."""
    part, majoration, detail = _parts(
        simulateur, "agent_ieg", 1955, 20, 60, 7, naissances_enfants=tuple(range(1980, 1987)),
        enfants_invalides=[{"enfant": 1, "depuis": None}])
    assert part == pytest.approx(0.75, abs=1e-5)
    assert majoration == pytest.approx(0.25, abs=1e-5)
    assert "35" in detail and "bornée" in detail


@pytest.mark.parametrize("enfants", [3, 8])
@pytest.mark.parametrize("statut", ["agent_ieg", "personnel_opera"])
def test_la_pension_provisoire_garde_le_salaire_qui_l_a_liquidee(simulateur, statut, enfants):
    """Né en janvier 1961 et en retraite progressive à soixante-deux ans et neuf mois, puis payé
    moitié moins, il part à soixante-sept ans : sa pension complète, plus faible, est portée à la
    provisoire, « servant de base » au plafond avec le salaire qui l'a liquidée, revalorisés l'un
    et l'autre. Trois enfants : 10 % de cette pension, que ce salaire laisse passer. Huit
    enfants : ce qui y manque. Comparée au dernier salaire, la majoration n'était plus servie."""
    provisoire, _, _ = _parts(simulateur, statut, 1961, 20, 62.75, 0)
    assert 0.75 < provisoire < 0.85
    carriere = Carriere.depuis_parcours(
        annee_naissance=1961, mois_naissance=1, jour_naissance=1, sexe="H",
        metiers=[Metier(statut, 20, 1.0), Metier(statut, 62.75, 0.5)], age_liquidation=67,
        macro=simulateur.macro, nombre_enfants=enfants,
        retraite_progressive={"age": 62.75, "quotite": 0.5})
    resultat = simulateur.scenario_actuel.calculer(carriere)
    [pension] = resultat.pensions_par_regime
    assert "porté à la pension provisoire revalorisée" in pension.detail
    [majoration] = [a.montant for a in resultat.avantages_appliques if a.code == "majoration_enfants"]
    assert majoration / pension.montant == pytest.approx(
        0.10 if enfants == 3 else 1.0 / provisoire - 1.0, abs=1e-5)


def _apres_la_demande(simulateur, statut, naissance, niveaux, coupe, depart, demande=True):
    """L'agent né en janvier, entré à vingt ans, père de trois enfants, payé `niveaux[0]` fois le
    salaire moyen, puis `niveaux[1]` à partir de l'âge de `coupe`, où il a demandé ou non la
    retraite progressive."""
    return simulateur.scenario_actuel.calculer(Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=1, jour_naissance=1, sexe="H",
        metiers=[Metier(statut, 20, niveaux[0]), Metier(statut, coupe, niveaux[1])],
        age_liquidation=depart, macro=simulateur.macro, nombre_enfants=3,
        naissances_enfants=(1986, 1988, 1991),
        retraite_progressive={"age": coupe, "quotite": 0.5} if demande else None))


@pytest.mark.parametrize("apres, gagne", [(0.7, "provisoire"), (0.8, "provisoire"), (0.9, "complete")])
def test_la_provisoire_et_la_complete_se_comparent_avec_leur_majoration(simulateur, apres, gagne):
    """La caisse compare « le montant entier ayant servi de base au calcul de la fraction de
    retraite, revalorisé, soit : le montant calculé […] ; la majoration pour enfants (10 %) ; la
    surcote […] à la somme de ces éléments calculés à la date d'effet de la retraite définitive »
    (circulaire Cnav 2018/31, 8.2). L'électricien né en 1961 gagne moins après sa demande. La
    provisoire garde ses 10 % ; le dernier salaire n'en laisse que la moitié à la complète. À 80 %
    de son salaire, la complète est plus forte seule, la provisoire avec ses 10 %."""
    def calculer(niveau, demande):
        return _apres_la_demande(simulateur, "agent_ieg", 1961, (1.0, niveau), 62.75, 67, demande)

    # Payé moitié moins, il a sa provisoire à coup sûr : ce qui la mène du départ de la demande à
    # celui de la complète.
    moitie = calculer(0.5, True)
    revalorisation = moitie.pension_annuelle / moitie.retraite_progressive.montant_provisoire
    avec = calculer(apres, True)
    sommes = {"complete": calculer(apres, False).pension_annuelle,
              "provisoire": avec.retraite_progressive.montant_provisoire * revalorisation}
    assert max(sommes, key=sommes.get) == gagne
    assert avec.pension_annuelle == pytest.approx(sommes[gagne], abs=0.01)


def test_a_pension_egale_la_complete_garde_son_salaire(simulateur):
    """Le minimum garanti de l'Opéra donne la même pension à la demande et au départ. La complète
    n'est pas « inférieure » (D. 161-2-24-7) : c'est son salaire qui borne sa majoration, et la
    retraite progressive ne change rien au total."""
    sans, avec = (_apres_la_demande(simulateur, "personnel_opera", 1966, (0.35, 0.35), 62.5, 64.5,
                                    demande) for demande in (False, True))
    [pension] = avec.pensions_par_regime
    assert "minimum garanti" in pension.detail
    assert "provisoire" not in pension.detail
    assert avec.pension_annuelle == pytest.approx(sans.pension_annuelle)


def test_a_la_banque_de_france_aussi(simulateur):
    """Né en janvier 1955, entré à vingt ans et parti en octobre 2019, huit
    enfants : 8,5 % pour trois et 4,25 % pour chacun des cinq autres, 29,75 %, que
    le plafond arrête ; sa pension, surcote comprise, reste entière."""
    part, majoration, detail = _parts(simulateur, "agent_banque_de_france", 1955, 20, 64.75, 8)
    assert 0.75 < part < 1.0 < part * 1.2975
    assert part + majoration == pytest.approx(1.0, abs=1e-5)
    assert "jusqu'à 29.75% selon le régime" in detail and "bornée" in detail


def test_la_majoration_cede_seule_et_le_detail_le_dit(simulateur):
    """Né en avril 1951 et parti en novembre 2020, le comédien a déjà, par sa
    surcote, plus que son dernier salaire : la majoration de ses trois enfants ne
    lui est pas servie, et la ligne de sa pension le dit."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1951, mois_naissance=4, jour_naissance=1, sexe="H",
        metiers=[Metier("personnel_comedie_francaise", 18 + 5 / 12, 1.0)],
        age_liquidation=69 + 7 / 12, macro=simulateur.macro, nombre_enfants=3)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    [pension] = resultat.pensions_par_regime
    assert "× taux 110.625% ×" in pension.detail
    assert "pas de majoration pour enfants, la pension atteint déjà le salaire" in pension.detail
    assert not [a for a in resultat.avantages_appliques if a.code == "majoration_enfants"]
    assert resultat.pension_annuelle == pytest.approx(pension.montant)


def test_une_pension_egale_au_salaire_ne_laisse_rien_a_la_majoration(simulateur):
    """Née en novembre 1949, entrée en avril 1967 et partie en février 2016, la
    comédienne de trois enfants a 80 % du salaire par ses bonifications et vingt
    trimestres de surcote, 25 % : le salaire tout juste. Sa majoration n'est pas de
    zéro euro, elle n'a pas lieu, et la ligne de sa pension le dit."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1949, mois_naissance=11, jour_naissance=1, sexe="F",
        metiers=[Metier("personnel_comedie_francaise", 17 + 5 / 12, 1.0)],
        age_liquidation=66.25, macro=simulateur.macro, nombre_enfants=3)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    [pension] = resultat.pensions_par_regime
    salaire = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant / salaire == pytest.approx(1.0, abs=1e-6)
    assert "pas de majoration pour enfants, la pension atteint déjà le salaire" in pension.detail
    assert not [a for a in resultat.avantages_appliques if a.code == "majoration_enfants"]


def test_la_surcote_des_clercs_de_notaires_compte_sous_le_plafond(simulateur):
    """Né en janvier 1961, entré à vingt ans et parti à soixante-six ans, le clerc
    a 75 % et seize trimestres de surcote, 20 % : 90 %. Trois enfants, 10 % de
    cette pension, tiennent sous le salaire ; cinq, 20 %, n'ont plus que les 10 %
    qui manquent. Né en janvier 1955 et parti à soixante-sept ans, il a 75 %, 10 %
    de plus pour deux années après soixante-cinq ans et 35 % de surcote,
    111,375 % : la pension passe déjà le salaire, et la majoration n'a pas lieu."""
    part, majoration, detail = _parts(simulateur, "clerc_de_notaire", 1961, 20, 66, 3)
    assert part == pytest.approx(0.90, abs=1e-5)
    assert majoration == pytest.approx(0.09, abs=1e-5)
    assert "bornée" not in detail
    part, majoration, detail = _parts(simulateur, "clerc_de_notaire", 1961, 20, 66, 5)
    assert part == pytest.approx(0.90, abs=1e-5)
    assert majoration == pytest.approx(0.10, abs=1e-5)
    assert "bornée" in detail
    part, majoration, _ = _parts(simulateur, "clerc_de_notaire", 1955, 20, 67, 3)
    assert part == pytest.approx(1.11375, abs=1e-5)
    assert majoration == 0.0


@pytest.mark.parametrize("entree, pension", [(20, 0.72), (30, 0.54), (18, 0.75)])
def test_l_annuite_de_la_seita_vaut_deux_pour_cent_de_neuf_dixiemes_du_traitement(
        simulateur, entree, pension):
    """« La pension est égale à 2 p. 100 des émoluments de base par annuité
    liquidable. Elle ne peut toutefois dépasser 75 p. 100 du traitement statutaire »
    (décret n° 62-766, article 118), et les émoluments de base sont « 90 p. 100 »
    de ce traitement pour les ouvriers (article 117, LEGIARTI000006324635) : né en
    1935 et parti à soixante ans, quarante annuités en donnent 72 %, trente 54 %, et
    quarante-deux 75 %, le plafond, atteint après quarante et une annuités et deux
    tiers. Le modèle servait 75 % dès trente-sept annuités et demie."""
    part, _, _ = _parts(simulateur, "agent_seita", 1935, entree, 60, 0)
    assert part == pytest.approx(pension, abs=1e-5)


def test_les_annuites_de_la_seita_n_allongent_pas_la_duree_des_autres_regimes(simulateur):
    """Vingt ans à la SEITA puis vingt ans de salariat, à soixante ans en janvier
    1986 : cent soixante trimestres, quand cent cinquante ouvrent le taux plein au
    régime général et à l'Arrco. Que la SEITA paie des annuités jusqu'à la quarante
    et unième n'en demande pas davantage à la carrière."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1926, mois_naissance=1, jour_naissance=1, sexe="H",
        metiers=[Metier("agent_seita", 20, 1.0), Metier("salarie_prive_non_cadre", 40, 1.0)],
        age_liquidation=60, macro=simulateur.macro)
    details = {p.regime: p.detail
               for p in simulateur.scenario_actuel.calculer(carriere).pensions_par_regime}
    assert "taux 50.000%" in details["regime_general"], details["regime_general"]
    assert "coefficient d'anticipation" not in details["arrco"], details["arrco"]
    assert details["seita"].endswith("× taux 75.000% × 80/166.67"), details["seita"]


def test_a_la_seita_huit_enfants_atteignent_le_traitement(simulateur):
    """Quarante-deux annuités, 75 %, et 35 % pour huit enfants feraient 101 % du
    traitement soumis à retenue : le total s'y arrête."""
    part, majoration, detail = _parts(simulateur, "agent_seita", 1935, 18, 60, 8)
    assert part + majoration == pytest.approx(1.0, abs=1e-5)
    assert "bornée" in detail


@pytest.mark.parametrize("enfants, taux", [(3, 0.10), (4, 0.15)])
def test_les_deputes_ont_cinq_pour_cent_par_enfant_au_dela_du_troisieme(
        simulateur, enfants, taux):
    """Règlement de la Caisse de pensions des députés, article 25, 5. Le modèle
    servait 10 % à tous."""
    part, majoration, _ = _parts(simulateur, "parlementaire", 1945, 23, 63, enfants)
    assert part == pytest.approx(0.844, abs=1e-5)
    assert majoration == pytest.approx(taux * part)


@pytest.mark.parametrize("statut", ["personnel_opera", "personnel_comedie_francaise"])
@pytest.mark.parametrize("enfants, annuites", [(0, 37.5), (2, 39.5), (3, 40.0)])
def test_les_bonifications_d_enfants_portent_la_pension_des_theatres_a_quarante_annuites(
        simulateur, statut, enfants, annuites):
    """« Le maximum des annuités liquidables, dans la pension, est fixé à
    trente-sept annuités et demie et peut être porté à quarante annuités, du chef
    des bonifications prévues à l'article 12 », dont celles des « femmes
    fonctionnaires pour leurs enfants » (décret n° 68-382, articles 12 et 14,
    LEGIARTI000006765553 et LEGIARTI000006765560 ; décret n° 68-960, articles 11 et
    12, LEGIARTI000006765441 et LEGIARTI000006765442), jusqu'en juillet 2008. Née
    en 1940, entrée à vingt ans et partie en janvier 2000 : 2 % par annuité, et un an
    par enfant. Le modèle s'arrêtait à 75 %."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1940, mois_naissance=1, jour_naissance=1, sexe="F",
        metiers=[Metier(statut, 20, 1.0)], age_liquidation=60, macro=simulateur.macro,
        nombre_enfants=enfants)
    [pension] = simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
    salaire = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant / salaire == pytest.approx(0.02 * annuites, abs=1e-5)


@pytest.mark.parametrize("statut, annee, mois, part", [
    ("personnel_opera", 1948, 6, 0.79), ("personnel_opera", 1948, 7, 0.79),
    ("personnel_opera", 1948, 8, 0.75), ("personnel_opera", 1950, 1, 0.75),
    ("personnel_comedie_francaise", 1948, 6, 0.79),
    ("personnel_comedie_francaise", 1948, 7, 0.75 * 159 / 151),
    ("personnel_comedie_francaise", 1950, 1, 0.75 * 162 / 154),
])
def test_depuis_2008_les_enfants_ne_portent_a_80_pour_cent_qu_a_la_comedie_francaise(
        simulateur, statut, annee, mois, part):
    """À l'Opéra, l'article 14 dit encore, du 1er au 5 juillet 2008, que les 75 %
    peuvent « être porté[s] à 80 % du chef des bonifications prévues à l'article 12 »
    (LEGIARTI000018253858), où les mères ont la leur ; le décret n° 2008-659, au JO
    du 4 juillet, garde les cinq points aux « bénéfices de campagne » (article 12,
    LEGIARTI000019138612). À la Comédie-Française, l'article 11 bis continue : « Le
    pourcentage maximum […] peut être augmenté de cinq points du chef des
    bonifications prévues au présent article », celles des enfants
    (LEGIARTI000019122570, puis LEGIARTI000024579841, en vigueur). Entrée à vingt ans
    et partie à soixante, la mère de deux enfants : 150 trimestres requis avant
    juillet 2008, 151 ensuite, 154 en janvier 2010 (article 12, V)."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=annee, mois_naissance=mois, jour_naissance=1, sexe="F",
        metiers=[Metier(statut, 20, 1.0)], age_liquidation=60, macro=simulateur.macro,
        nombre_enfants=2)
    [pension] = simulateur.scenario_actuel.calculer(carriere).pensions_par_regime
    salaire = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant / salaire == pytest.approx(part, abs=1e-5)


@pytest.mark.parametrize("statut", ["personnel_comedie_francaise", "agent_banque_de_france"])
@pytest.mark.parametrize("naissances, trimestres", [
    (("2005-03-01", "2007-03-01"), 4 + 4),
    (("2010-03-01", "2012-03-01"), 0),
])
def test_seule_la_bonification_porte_la_pension_au_dela_de_75_pour_cent(
        simulateur, statut, naissances, trimestres):
    """Entrée à vingt ans en janvier 1995 et partie à soixante-quatre, en janvier 2039,
    la mère a ses 172 trimestres : 75 % du salaire. Ses enfants nés avant juillet 2008 à
    la Comédie-Française, avant avril 2007 à la Banque de France, lui valent « une
    bonification » de quatre trimestres chacun, que les cinq points de plus laissent
    passer : 180/172. Nés depuis, deux trimestres de « majoration de durée d'assurance »,
    qui n'entrent pas dans la liquidation (décret n° 68-960, article 11 bis, I, III et V ;
    règlement annexé au décret n° 2007-262, articles 12, 16 et 31)."""
    [pension] = simulateur.scenario_actuel.calculer(_mere_de_1975(
        simulateur, statut, 64, naissances)).pensions_par_regime
    assert f" × {172 + trimestres}/172" in pension.detail


@pytest.mark.parametrize("naissances, part", [
    (("2005-03-01", "2007-03-01"), 0.75 * (168 + 8) / 172),
    (("2010-03-01", "2012-03-01"), 0.75 * 168 / 172),
])
def test_a_soixante_deux_ans_la_mere_de_la_comedie_francaise(simulateur, naissances, part):
    """La même comédienne partie dès soixante-deux ans, en janvier 2037 : 168 trimestres
    de services, sans surcote ; et sans décote, les quatre trimestres d'assurance de ses
    enfants nés depuis 2008 complétant sa durée."""
    [pension] = simulateur.scenario_actuel.calculer(_mere_de_1975(
        simulateur, "personnel_comedie_francaise", 62, naissances)).pensions_par_regime
    salaire = float(re.match(r"SR ([\d,]+\.\d\d) €", pension.detail).group(1).replace(",", ""))
    assert pension.montant / salaire == pytest.approx(part, abs=1e-5), pension.detail


def _mere_de_1975(simulateur, statut: str, depart: int, naissances: tuple[str, str]) -> Carriere:
    return Carriere.depuis_parcours(
        annee_naissance=1975, mois_naissance=1, jour_naissance=1, sexe="F",
        metiers=[Metier(statut, 20, 1.0)], age_liquidation=depart, macro=simulateur.macro,
        nombre_enfants=2, naissances_enfants=naissances)


@pytest.mark.parametrize("statut, naissance, depart, enfants, taux", [
    ("personnel_opera", 1930, 60, 7, 0.30), ("personnel_comedie_francaise", 1930, 60, 7, 0.30),
    ("agent_seita", 1935, 60, 7, 0.30), ("clerc_de_notaire", 1930, 60, 7, 0.30),
    ("agent_banque_de_france", 1955, 64.75, 3, 0.085),
])
def test_sous_le_salaire_la_majoration_est_entiere(simulateur, statut, naissance, depart,
                                                   enfants, taux):
    """Sept enfants, 30 %, à 75 % du salaire au plus, font 97,5 % : rien ne la borne,
    et le détail n'en dit rien."""
    part, majoration, detail = _parts(simulateur, statut, naissance, 20, depart, enfants)
    assert part + majoration < 1.0
    assert majoration == pytest.approx(taux * part)
    assert "bornée" not in detail


@pytest.mark.parametrize("depart, taux", [(61, 0.10), (62, 0.20)])
def test_avant_juillet_1951_cinq_enfants_ne_valent_que_dix_pour_cent(simulateur, depart, taux):
    """Le clerc né en janvier 1890, affilié en juillet 1937, père de cinq enfants :
    en janvier 1951, « la pension est augmentée de 10 p. 100 pour tout assuré […]
    ayant élevé au moins trois enfants » (décret du 30 juin 1939, article 28, JO du
    2 juillet 1939) ; en janvier 1952, 5 % de plus pour chacun des deux derniers
    (décret n° 51-721, article 25). Le modèle servait 20 % aux deux."""
    part, majoration, _ = _parts(simulateur, "clerc_de_notaire", 1890, 47.5, depart, 5)
    assert majoration == pytest.approx(taux * part)


@pytest.mark.parametrize("date_effet, regimes", [
    ("1946-05-01", {"assemblees_parlementaires"}),
    ("1946-06-01", {"assemblees_parlementaires", "ieg"}),
    ("1962-08-01", {"assemblees_parlementaires", "ieg", "seita"}),
    ("1968-05-01", {"assemblees_parlementaires", "ieg", "seita", "opera_de_paris"}),
    ("1968-12-01", {"assemblees_parlementaires", "ieg", "seita", "opera_de_paris",
                    "comedie_francaise"}),
    ("2007-04-01", {"assemblees_parlementaires", "ieg", "seita", "opera_de_paris",
                    "comedie_francaise", "banque_de_france"}),
    ("2008-07-01", {"assemblees_parlementaires", "ieg", "seita", "opera_de_paris",
                    "comedie_francaise", "banque_de_france", "sncf", "ratp"}),
])
def test_chaque_reglement_a_sa_date(simulateur, date_effet, regimes):
    """Le plafond part du règlement où il est lu, juillet 2008 à la SNCF et à la RATP,
    dont les règlements d'avant ne le sont pas ; celui des députés, lu dans leur
    règlement de 2018, est prêté aux dates d'avant, comme le reste de ce règlement."""
    regle = simulateur.scenario_actuel.fiches_datees.regle(FICHE, date_effet)
    assert set(regle["regimes"]) == regimes
    assert regle["surcote"] == "dans_le_plafond"


@pytest.mark.parametrize("date_effet, existe, surcote", [
    ("1951-06-01", False, None), ("1951-07-01", True, "dans_le_plafond"),
    ("2008-06-01", True, "dans_le_plafond"), ("2008-07-01", True, "dans_le_plafond"),
])
def test_le_plafond_des_clercs_de_notaires_date_de_1951(simulateur, date_effet, existe, surcote):
    """Aucun plafond avant le décret de 1951 ; la surcote naît en juillet 2008."""
    regle = simulateur.scenario_actuel.fiches_datees.regle(FICHE_DES_CLERCS, date_effet)
    assert regle["existe"] is existe
    assert regle.get("surcote") == surcote
