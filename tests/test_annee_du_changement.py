"""L'année où l'on change de métier : chaque métier y garde ses mois, son revenu et son régime.

Le modèle donnait l'année entière au métier qui en occupait le plus de mois. Les textes comptent
les services de date à date (code des pensions civiles et militaires, article R. 26 ; SNCF, décret
n° 2008-639, article 12), les trimestres du régime général sur le salaire de l'année, tous emplois
réunis (code de la sécurité sociale, article R. 351-9), ceux des autres régimes sur leurs mois, et
rien au non-salarié agricole d'un statut pris après le 1er janvier (code rural, article R. 731-57).

Chaque cas est posé à la main, au mois.
"""

from __future__ import annotations

import re

import pytest

from retraite_notionnelle.calendrier import DateMois
from retraite_notionnelle.types_du_pont.carriere import Metier

import facade
from facade import Carriere, Simulateur

pytestmark = pytest.mark.rapide

PRIVE, AGENT, ARTISAN = "salarie_prive_non_cadre", "contractuel_public", "artisan"
NAVIGANT, LIBERAL = "personnel_navigant", "liberal_non_reglemente"
MEDECIN, SECTEUR_2, AUXILIAIRE = "medecin_liberal", "medecin_liberal_secteur_2", "auxiliaire_medical"
ETAT, TERRITORIAL = "fonctionnaire_etat", "fonctionnaire_territorial_hospitalier"
CHEMINOT, IEG = "agent_sncf", "agent_ieg"
COLLABORATEUR, EXPLOITANT = "collaborateur_agricole", "exploitant_agricole"


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _carriere(simulateur, *emplois, depart=(2024, 1), naissance=(1960, 1), **options):
    """Celle de qui prend ces emplois, et sa retraite, au 1er de ces mois ; un emploi dit son
    statut, le mois où il commence, et au besoin son niveau, et ce que `Metier` prend d'autre."""
    ne = DateMois(*naissance)

    def age(date):
        return (DateMois(*date).rang - ne.rang) / 12

    return Carriere.depuis_parcours(
        annee_naissance=ne.annee, mois_naissance=ne.mois, jour_naissance=1, sexe="H",
        age_liquidation=age(depart), macro=simulateur.macro, **options,
        metiers=[Metier(statut, age(debut), *niveau, **dict(*plus))
                 for statut, debut, niveau, *plus in emplois])


def _lignes(carriere, annee) -> dict:
    return {ligne.affiliation: ligne for ligne in carriere.lignes if ligne.annee == annee}


def _pensions(simulateur, carriere) -> dict:
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return {pension.regime: pension for pension in resultat.pensions_par_regime}


def _trimestres(pension) -> int:
    return int(re.search(r"× (\d+)/\d", pension.detail).group(1))


def test_chacun_garde_ses_mois_et_son_revenu(simulateur):
    """Salarié du privé jusqu'en août 2000, au service de l'État depuis septembre, à deux fois
    le salaire moyen : huit douzièmes de l'année de l'un, quatre douzièmes de celle de l'autre."""
    carriere = _carriere(simulateur, (PRIVE, (1980, 1), [1.0]), (ETAT, (2000, 9), [2.0]))
    entier = {statut: _lignes(_carriere(simulateur, (statut, (1980, 1), [niveau])), 2000)[statut]
              for statut, niveau in ((PRIVE, 1.0), (ETAT, 2.0))}
    lignes = _lignes(carriere, 2000)
    assert list(lignes) == [PRIVE, ETAT]
    for statut, mois in ((PRIVE, 8), (ETAT, 4)):
        assert lignes[statut].fraction_annee == pytest.approx(mois / 12)
        assert lignes[statut].revenu == pytest.approx(entier[statut].revenu * mois / 12)


def test_un_metier_repris_dans_l_annee_n_y_a_qu_une_ligne(simulateur):
    """L'État jusqu'en mars 2000, le privé d'avril à juin, l'État depuis juillet : neuf mois."""
    carriere = _carriere(simulateur, (ETAT, (1980, 1), []), (PRIVE, (2000, 4), []),
                         (ETAT, (2000, 7), []))
    lignes = _lignes(carriere, 2000)
    assert {statut: round(ligne.fraction_annee * 12) for statut, ligne in lignes.items()} \
        == {ETAT: 9, PRIVE: 3}
    assert facade.duree_de_service(carriere, [ETAT]) == pytest.approx(44 - 3 / 12)


def test_ses_services_se_liquident_au_mois(simulateur):
    """À l'État d'octobre 1982 à avril 2000, dix-sept ans et sept mois : 70 trimestres et trente
    jours, moins des quarante-cinq qui en font un de plus (R. 26). Le modèle donnait 1982 et 2000
    entières au privé : 68."""
    pension = _pensions(simulateur, _carriere(
        simulateur, (PRIVE, (1980, 1), []), (ETAT, (1982, 10), []),
        (PRIVE, (2000, 5), [])))["fonction_publique_etat"]
    assert _trimestres(pension) == 70


def test_les_salaires_de_l_annee_se_reunissent_au_regime_general(simulateur):
    """« Autant de trimestres que le salaire annuel […] représente de fois » deux cents heures de
    Smic (R. 351-9) : 1 522 euros en 2005. Deux emplois à temps très partiel, l'un jusqu'en mai,
    l'autre depuis juin : trois trimestres, et non un et un."""
    lignes = _lignes(_carriere(simulateur, (PRIVE, (1980, 1), [0.16]), (AGENT, (2005, 6), [0.16])),
                     2005)
    par_emploi = [lignes[statut].revenu / (200 * 7.61) for statut in (PRIVE, AGENT)]
    assert [int(nombre) for nombre in par_emploi] == [1, 1]
    assert int(sum(par_emploi)) == 3
    assert sum(ligne.trimestres_valides for ligne in lignes.values()) == 3


def test_l_emploi_quitte_l_annee_du_depart_garde_ses_trimestres(simulateur):
    """Les cotisations sont « arrêtées au dernier jour du trimestre civil précédant » la pension
    (R. 351-1). Salarié jusqu'en mai 2024, fonctionnaire en juin et juillet, retraité en août :
    les deux trimestres que son salaire de l'année vaut au 30 juin. De même à la pension de qui
    meurt en août, liquidée l'année d'après."""
    emplois = (PRIVE, (2004, 1), []), (ETAT, (2024, 6), [])
    pension = _pensions(simulateur, _carriere(simulateur, *emplois, depart=(2024, 8)))
    assert _trimestres(pension["regime_general"]) == 20 * 4 + 2
    mort = facade.arretee_au_deces(_carriere(simulateur, *emplois, depart=(2030, 1)),
                                   DateMois(2024, 8), DateMois(2025, 1))
    assert _lignes(mort, 2024)[PRIVE].trimestres_valides == 2


@pytest.mark.parametrize("premier, second, regime", [
    pytest.param(CHEMINOT, IEG, None, id="d_un_regime_a_l_autre"),
    pytest.param(COLLABORATEUR, EXPLOITANT, "msa_non_salaries", id="au_meme_regime"),
])
def test_quatre_mois_et_huit_font_quatre_trimestres(simulateur, premier, second, regime):
    """Un emploi jusqu'en avril 1980, un autre depuis mai : une année de travail, quatre
    trimestres, tous régimes comme au régime que les deux ont en commun."""
    carriere = _carriere(simulateur, (premier, (1970, 1), []), (second, (1980, 5), []),
                         naissance=(1940, 1), depart=(2000, 1))
    assert facade.trimestres_actuels(carriere) == 30 * 4
    if regime is not None:
        assert "(120/150)" in _pensions(simulateur, carriere)[regime].detail


def test_l_installation_en_cours_d_annee_ne_vaut_aucun_trimestre(simulateur):
    """« La situation des exploitants agricoles est appréciée au premier jour de l'année civile »
    (R. 731-57 du code rural). Cheminot jusqu'en juin 1990, exploitant depuis juillet : deux
    trimestres en 1990, ceux du cheminot."""
    carriere = _carriere(simulateur, (CHEMINOT, (1980, 1), []), (EXPLOITANT, (1990, 7), []),
                         depart=(2000, 1))
    assert facade.trimestres_actuels(carriere) == 10 * 4 + 2 + 9 * 4


def _msa(simulateur, *emplois, depart=(2020, 1)) -> str:
    """Les points et la retraite forfaitaire de l'exploitant qui a tenu ces emplois."""
    pensions = _pensions(simulateur, _carriere(simulateur, *emplois, depart=depart))
    return (pensions["msa_non_salaries"].detail.split(" × coefficient")[0]
            if "msa_non_salaries" in pensions else "ni points ni forfait")


def test_l_annee_ou_il_s_installe_ne_doit_rien_a_l_exploitant(simulateur):
    """De même l'année d'avant son départ, celle où il quitte la terre avant décembre, et celle
    où il y revient après l'avoir quittée la veille du 1er janvier."""
    def msa(*emplois, **depart) -> str:
        return _msa(simulateur, *emplois, **depart)

    cheminot, terre = (CHEMINOT, (1980, 1), []), (EXPLOITANT, (1980, 1), [])
    rien = msa(cheminot)
    assert msa(cheminot, (EXPLOITANT, (2023, 7), []), depart=(2024, 1)) == rien
    assert msa(cheminot, (EXPLOITANT, (2000, 3), []), (CHEMINOT, (2000, 11), [])) == rien
    parti = (CHEMINOT, (2000, 1), [])
    assert (msa(terre, parti, (EXPLOITANT, (2000, 9), []))
            == msa(terre, parti, (EXPLOITANT, (2001, 1), [])))


@pytest.mark.parametrize("annee, depart", [(2000, (2020, 1)), (2016, (2028, 1))])
def test_il_cotise_jusqu_a_la_cessation_dans_son_statut_de_janvier(simulateur, annee, depart):
    """À qui prend un autre métier, les cotisations sont dues « au prorata de la fraction de
    l'année comprise entre le 1er janvier et le premier jour du mois civil suivant la date de
    cessation de l'activité agricole » (R. 731-83), dans sa situation du 1er janvier (R. 731-57) :
    le statut agricole qu'il prend entre-temps n'y met pas fin, et le retour de l'automne n'y ajoute
    rien. En points, ou au revenu annuel moyen des années depuis 2016."""
    def msa(*ensuite) -> str:
        return _msa(simulateur, (EXPLOITANT, (1988, 1), []), *(
            (statut, (annee, mois), []) for statut, mois in ensuite),
            (CHEMINOT, (annee + 1, 1), []), depart=depart)

    assert msa((COLLABORATEUR, 4), (CHEMINOT, 9)) == msa((CHEMINOT, 9))
    assert msa((CHEMINOT, 4), (EXPLOITANT, 9)) == msa((CHEMINOT, 4))


def test_le_metier_qui_suit_ne_rend_pas_l_exploitation_accessoire(simulateur):
    """La retraite forfaitaire se refuse à l'activité agricole exercée « concurremment avec une
    activité salariée » (L. 732-28 du code rural), non à celle qui la précède. Exploitant de
    janvier 1982 à avril 2000, puis cheminot : dix-huit ans et un trimestre civil, 73."""
    pension = _pensions(simulateur, _carriere(
        simulateur, (EXPLOITANT, (1982, 1), []), (CHEMINOT, (2000, 5), []),
        naissance=(1958, 1), depart=(2020, 1)))["msa_non_salaries"]
    assert "(73/167)" in pension.detail


def test_les_points_de_la_rco_suivent_la_cotisation_de_ses_mois(simulateur):
    """L'exploitant qui prend un autre métier ne cotise que ses mois (code rural, article
    R. 731-83), et depuis 2026 ses points sont ceux de « la cotisation acquittée » (D. 732-155) :
    de janvier à mai 2027, cinq douzièmes de ceux de l'année. Le modèle les donnait tous."""
    def points(debut) -> float:
        pension = _pensions(simulateur, _carriere(
            simulateur, (EXPLOITANT, (1990, 1), (0.5,)), (PRIVE, debut, ()),
            depart=(2032, 1), naissance=(1968, 1)))["msa_rco"]
        return float(pension.detail.split(" points")[0].replace(",", ""))

    avant = points((2027, 1))
    assert points((2027, 6)) - avant == pytest.approx(
        5 / 12 * (points((2028, 1)) - avant), abs=0.02)


def test_ses_points_gratuits_suivent_sa_qualite_du_1er_janvier(simulateur):
    """La RCO donne cent points gratuits par année de chef d'exploitation d'avant 2003 (L. 732-56,
    II, du code rural), et la qualité d'une année est celle de son premier jour (R. 731-57). Chef
    d'avril 1979 à février 1999, collaborateur jusqu'en juillet, puis salarié : ses quatre-vingt-un
    trimestres en valent 2 025, ceux de juillet 1999 compris."""
    pension = _pensions(simulateur, _carriere(
        simulateur, (EXPLOITANT, (1979, 4), (0.8,)), (COLLABORATEUR, (1999, 3), (0.8,)),
        (PRIVE, (1999, 8), []), naissance=(1963, 11), depart=(2027, 7)))["msa_rco"]
    assert "dont 2,025.00 points gratuits" in pension.detail


def test_les_points_de_l_exploitant_se_lisent_sur_le_revenu_de_l_annee(simulateur):
    """Le barème de la retraite proportionnelle se lit sur un revenu annuel (code rural, articles
    L. 731-15 et R. 732-71) : entre 800 fois le SMIC horaire, 5 125 € au plus en 2000, et deux fois
    le minimum contributif, 11 700 €, il vaut trente points. L'exploitant qui prend un autre métier
    le 1er juillet 2000 ne cotise que six mois (R. 731-83) : quinze points, la moitié de ceux de
    l'année, et non la moitié de ceux que vaudrait un revenu deux fois moindre."""
    def points(debut) -> float:
        carriere = _carriere(
            simulateur, (EXPLOITANT, (1990, 1), (0.3,)), (CHEMINOT, debut, ()), naissance=(1958, 1),
            depart=(2020, 1))
        assert debut == (2000, 1) or 5_125 < _lignes(
            carriere, 2000)[EXPLOITANT].revenu_annualise < 11_700
        detail = _pensions(simulateur, carriere)["msa_non_salaries"].detail
        return float(re.search(r"([\d,.]+) points", detail).group(1).replace(",", ""))

    sans = points((2000, 1))
    assert points((2001, 1)) - sans == pytest.approx(30.0)
    assert points((2000, 7)) - sans == pytest.approx(15.0)


def _navigant(simulateur, *emplois, **options) -> tuple[float, float]:
    """Le salaire moyen et les annuités que la caisse des navigants lui compte."""
    detail = _pensions(simulateur, _carriere(simulateur, *emplois, **options))["crpnpac"].detail
    salaire = float(detail.split("SR ")[1].split(" €")[0].replace(",", ""))
    return salaire, float(detail.split("/120")[0].split("× ")[-1]) / 4


def test_les_annuites_du_navigant_sont_ses_mois(simulateur):
    """La caisse des navigants compte des services « exprimés en jours, dans la limite de 360 »
    par année (code des transports, R. 6527-28), et divise « la somme des salaires indexés par le
    nombre d'annuités validées » (R. 6527-36). D'octobre 2000 à la fin de 2023, vingt-trois
    annuités et un quart, où 2000 pèse un quart de l'année entière. Le modèle en comptait une."""
    def navigant(depuis) -> tuple[float, float]:
        return _navigant(simulateur, (PRIVE, (1990, 1), []), (NAVIGANT, depuis, []),
                         naissance=(1968, 1))

    (entier, vingt_quatre), (sans, vingt_trois) = navigant((2000, 1)), navigant((2001, 1))
    salaire, annuites = navigant((2000, 10))
    assert (vingt_quatre, vingt_trois, annuites) == (24, 23, 23.25)
    assert salaire * 23.25 == pytest.approx(sans * 23 + (entier * 24 - sans * 23) / 4, abs=0.5)


@pytest.mark.parametrize("mois", [2, 3, 5, 12])
def test_ses_annuites_vont_jusqu_au_mois_de_son_depart(simulateur, mois):
    """Navigant depuis janvier 1996, il part en 2025 avec vingt-neuf annuités et les mois servis
    cette année-là, à trente jours chacun (R. 6527-28). Le modèle n'en gardait que les trimestres
    civils : neuf mois sur les onze de qui part en décembre."""
    _, annuites = _navigant(simulateur, (NAVIGANT, (1996, 1), []), naissance=(1975, 1),
                            depart=(2025, mois))
    assert annuites == pytest.approx(29 + (mois - 1) / 12, abs=0.002)


@pytest.mark.parametrize("mois", [3, 12])
@pytest.mark.parametrize("motif", ["maladie", "maternite", "chomage_indemnise"])
def test_ses_derniers_mois_sans_voler_aussi(simulateur, motif, mois):
    """Malade ou au chômage ses derniers mois : ces périodes sont, comme ses services, « exprimées
    en jours » (R. 6527-28, 3°, 4° et 15°). Le congé de maternité, validé sans cotisation, n'entre
    pas aux annuités « validées à titre onéreux » que la pension liquide (R. 6527-43)."""
    _, annuites = _navigant(simulateur, (NAVIGANT, (1996, 1), []), naissance=(1975, 1),
                            depart=(2025, mois), interruptions={2025: motif})
    cotises = 0 if motif == "maternite" else (mois - 1) / 12
    assert annuites == pytest.approx(29 + cotises, abs=0.002)


@pytest.mark.parametrize("second, regime", [
    (AUXILIAIRE, "cnavpl"), (SECTEUR_2, "cnavpl"), (SECTEUR_2, "asv_conventionnes")])
def test_deux_professions_liberales_achevent_ensemble_leurs_trimestres(simulateur, second, regime):
    """Les années d'avant 2004 valent aux libéraux « cent points par trimestre » (code de la
    sécurité sociale, D. 643-1), et les médecins conventionnés ont de même les leurs. Médecin
    jusqu'en avril 1990, puis auxiliaire médical ou en secteur 2 : quatre mois et huit font quatre
    trimestres, comme à qui ne change qu'en janvier 1991."""
    def points(depuis) -> float:
        detail = _pensions(simulateur, _carriere(
            simulateur, (MEDECIN, (1985, 1), []), (second, depuis, []),
            naissance=(1955, 1), depart=(2020, 1)))[regime].detail
        return float(detail.split(" points")[0].strip("(").replace(",", ""))

    assert points((1990, 5)) == pytest.approx(points((1991, 1)))


def test_la_classe_de_cotisation_se_lit_sur_l_annee_entiere(simulateur):
    """La Cipav range son adhérent dans une classe selon son revenu, et ses textes ne disent rien
    d'une année incomplète. Lue comme les cotisations provisionnelles des indépendants, dont le
    revenu est « rapporté à l'année entière, en cas de période d'affiliation incomplète » (code
    de la sécurité sociale, D. 131-2 de 2012, puis R. 131-3-1), elle ne lui demande que ses mois :
    neuf mois de 2010 au même revenu ouvrent les trois quarts des points de l'année, trois mois un
    quart. Le modèle réduisait et la classe et les mois."""
    def points(fin) -> float:
        detail = _pensions(simulateur, _carriere(
            simulateur, (LIBERAL, (2000, 1), []), (PRIVE, fin, []),
            naissance=(1978, 1), depart=(2043, 1)))["cipav_complementaire"].detail
        return float(detail.split(" points")[0].replace(",", ""))

    sans, annee = points((2010, 1)), points((2011, 1)) - points((2010, 1))
    assert annee > 0
    assert points((2010, 10)) - sans == pytest.approx(annee * 9 / 12)
    assert points((2010, 4)) - sans == pytest.approx(annee * 3 / 12)


def test_la_pension_est_celle_du_dernier_regime_au_mois(simulateur):
    """À l'État jusqu'en mai 2000, dans une commune de juin à août, puis dans le privé : la
    caisse des collectivités locales, la dernière à l'affilier, liquide ses vingt ans et huit
    mois, 82 trimestres et soixante jours, comptés pour 83 (R. 26)."""
    pensions = _pensions(simulateur, _carriere(
        simulateur, (ETAT, (1980, 1), []), (TERRITORIAL, (2000, 6), []), (PRIVE, (2000, 9), [])))
    assert "fonction_publique_etat" not in pensions
    assert _trimestres(pensions["cnracl"]) == 83


def test_l_activite_ajoutee_sous_le_statut_quitte_dans_l_annee(simulateur):
    """Salarié du privé, artisan depuis octobre 2000, il garde un emploi salarié à trois
    dixièmes du salaire moyen : l'an 2000 du salarié, neuf mois au salaire moyen et trois à
    trois dixièmes, est une seule ligne. Le modèle refusait cette carrière."""
    seul = _lignes(_carriere(simulateur, (PRIVE, (1980, 1), [1.0])), 2000)[PRIVE]
    carriere = _carriere(simulateur, (PRIVE, (1980, 1), [1.0]), (ARTISAN, (2000, 10), [1.0]),
                         (PRIVE, (2000, 10), [0.3], {"cumul": True}))
    lignes = _lignes(carriere, 2000)
    assert [ligne.affiliation for ligne in carriere.lignes_de(2000)] == [PRIVE, ARTISAN]
    assert lignes[PRIVE].revenu == pytest.approx(seul.revenu * (9 + 0.3 * 3) / 12)
    assert lignes[PRIVE].fraction_annee == 1.0
    assert _lignes(carriere, 2001)[PRIVE].cumulee
