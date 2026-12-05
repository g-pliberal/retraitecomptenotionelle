"""La pension de l'État des ministres des cultes d'Alsace-Moselle, servie.

Loi locale du 15 novembre 1909, article 10, et loi du 31 mars 1873, article
41, dans la traduction publiée par le décret n° 2013-395 (fiche
``cultes_alsace_moselle_pension``) : après dix années de services, et
l'incapacité que l'âge présume — soixante ans depuis l'arrêté du 29 mai 2001
—, le ministre reçoit 20/60 de son traitement, 1/60 de plus par année
entière de la onzième à la trentième, 1/120 au-delà, 45/60 au plus ; rien
sous dix années. Depuis le décret n° 2007-1341, le traitement est celui de
la grille indiciaire de l'arrêté du 8 octobre 2007.

Cas posés à la main (fiche, version ``decret_2007``) : un curé de quarante
années à l'indice majoré 565, traitement de 33 376,47 € par an (point
d'indice : 5 907,34 € pour l'indice 100), reçoit 45/60, 25 032,35 € ; un
pasteur de vingt-cinq années, 35/60 ; un desservant de douze années, 22/60 ;
un ministre parti après huit années, rien. Le traitement de la carrière est
celui que la saisie donne : la grille n'est pas lue par le modèle.
"""

from __future__ import annotations

import shutil

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import AnneeCarriere

STATUT = "ministre_culte_concordataire"
REGIME = "cultes_alsace_moselle"
TRAITEMENT_DU_CURE = 565 * 5_907.34 / 100


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage ne se fait pas tourner ici")
    return Simulateur()


def _pension(simulateur, annees: int, traitement: float = TRAITEMENT_DU_CURE) -> float:
    """La pension du régime d'un ministre né le 15 janvier 1966, parti à
    soixante ans, en février 2026, après ``annees`` années de services
    entières, les dernières avant son départ."""
    lignes = [AnneeCarriere(annee=a, revenu=traitement, affiliation=STATUT)
              for a in range(2026 - annees, 2026)]
    carriere = Carriere(annee_naissance=1966, mois_naissance=1, jour_naissance=15,
                        sexe="H", age_liquidation=60.0, lignes=lignes)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    return sum(p.montant for p in resultat.pensions_par_regime if p.regime == REGIME)


def test_le_cure_de_quarante_annees_recoit_les_quarante_cinq_soixantiemes(simulateur):
    assert _pension(simulateur, 40) == pytest.approx(25_032.35, abs=0.01)


@pytest.mark.parametrize(("annees", "soixantiemes"), [(25, 35), (12, 22), (10, 20), (30, 40),
                                                      (35, 42.5), (45, 45)])
def test_le_bareme_de_la_loi_de_1873(simulateur, annees, soixantiemes):
    assert _pension(simulateur, annees) == pytest.approx(
        TRAITEMENT_DU_CURE * soixantiemes / 60, abs=0.01)


def test_rien_sous_dix_annees_de_services(simulateur):
    assert _pension(simulateur, 8) == 0.0


@pytest.mark.parametrize(("mois_naissance", "ouverte"), [(3, False), (7, True)])
def test_soixante_ans_suffisent_depuis_le_25_juin_2001(simulateur, mois_naissance, ouverte):
    """L'arrêté du 29 mai 2001 remplace « 65 » par « 60 » à l'article 7 du
    règlement du 19 mars 1910, à compter du 25 juin 2001 : le ministre né en
    mars 1941, à soixante ans en avril 2001, ne peut encore partir ; celui né
    en juillet 1941, à soixante ans en août, le peut, à 40/60 pour trente
    années."""
    lignes = [AnneeCarriere(annee=a, revenu=20_000.0, affiliation=STATUT)
              for a in range(1971, 2001)]
    carriere = Carriere(annee_naissance=1941, mois_naissance=mois_naissance, jour_naissance=15,
                        sexe="H", age_liquidation=60.0, lignes=lignes)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    assert resultat.liquidation_ouverte is ouverte
    assert resultat.age_ouverture_opposable == (60.0 if ouverte else 65.0)
    pension = next(p for p in resultat.pensions_par_regime if p.regime == REGIME)
    assert "× taux 66.667% (barème de 1873, 30 années entières" in pension.detail


# LA RÉVERSION AUX VEUVES (fiche ``cultes_alsace_moselle_reversion``, version
# ``decret_1966``) : l'article 11 de la loi locale du 15 novembre 1909 donne aux
# veuves des ministres les pensions des veuves des fonctionnaires
# d'Alsace-Lorraine ; depuis le décret du 1er juillet 1930, « 50 p. 100 de la
# pension obtenue par leur mari ou qu'il aurait obtenue le jour de son décès » ;
# la veuve d'un mariage contracté à la retraite n'a rien (loi sur les veuves et
# orphelins, article 2), sauf, pour un décès postérieur au 30 novembre 1964, un
# enfant issu du mariage ou quatre années de mariage (L. 39, dernier alinéa,
# que le décret n° 66-807 applique). Cas posé à la main dans la fiche : le
# pasteur de vingt-cinq années, pension de 18 780,42 € par an, laisse 50 %,
# 9 390,21 €, à sa veuve.

PENSION_DU_PASTEUR = 18_780.42


def _reversion(simulateur, deces: str, mariage: str, enfants: int = 0, sexe: str = "H",
               sexe_conjoint: str = "F", nouvelle_union: str | None = None,
               union_depuis: str | None = None, naissance: int = 1966):
    """La ligne de réversion du régime laissée par un ministre né en janvier
    ``naissance``, parti à soixante ans, mort le jour ``deces`` :
    (taux, montant arrondi, motif, version, date d'effet, fin)."""
    from facade import reversion
    from retraite_notionnelle.donnees.chargement import Fiabilite
    carriere = Carriere.depuis_profil(
        naissance, sexe, "salarie_prive_non_cadre", 21.0, 60.0, simulateur.macro,
        nombre_enfants=enfants,
        conjoint={"naissance": str(naissance + 2), "sexe": sexe_conjoint, "mariage": mariage,
                  "ressources": None, "nouvelle_union": nouvelle_union,
                  "nouvelle_union_depuis": union_depuis},
        deces=deces)
    resultat = reversion(simulateur.scenario_actuel,
                         [(REGIME, PENSION_DU_PASTEUR, Fiabilite.HAUTE)], carriere,
                         int(deces[:4]))
    ligne, = resultat.regimes
    assert ligne.regime == REGIME
    return (ligne.taux, round(ligne.montant, 2), ligne.motif, ligne.version, ligne.date_effet,
            ligne.fin)


def test_la_veuve_du_pasteur_recoit_la_moitie_de_sa_pension(simulateur):
    assert _reversion(simulateur, "2026-06-10", "1995-06") == (
        0.50, 9_390.21, "servie", "decret_1966", "2026-07-01", None)


@pytest.mark.parametrize(("mariage", "deces", "enfants", "servie"), [
    # Marié en service : la veuve a droit, quelle que soit la durée.
    ("2025-09", "2026-06-10", 0, True),
    # Marié à la retraite, mort deux ans plus tard, sans enfant : rien
    # (article 2 de la loi sur les veuves et orphelins).
    ("2027-03", "2029-06-10", 0, False),
    # Quatre années de mariage, ou un enfant du mariage : le droit est
    # reconnu (L. 39, dernier alinéa).
    ("2027-03", "2031-06-10", 0, True),
    ("2027-03", "2029-06-10", 1, True),
])
def test_la_condition_du_mariage_contracte_a_la_retraite(simulateur, mariage, deces,
                                                          enfants, servie):
    _, montant, motif, *_ = _reversion(simulateur, deces, mariage, enfants=enfants)
    assert (montant, motif) == ((9_390.21, "servie") if servie else (0.0, "mariage"))


def test_la_loi_ne_nomme_que_les_veuves(simulateur):
    """Article 11 de la loi sur les cultes : « Les veuves et les enfants » ;
    rien ne donne de pension au veuf d'une femme pasteur."""
    _, montant, motif, *_ = _reversion(simulateur, "2026-06-10", "1995-06", sexe="F",
                                       sexe_conjoint="H")
    assert (montant, motif) == (0.0, "veuve_seule")


@pytest.mark.parametrize(("union", "depuis"), [("mariage", "2028-04-20"),
                                               ("concubinage", "2028-04-20")])
def test_le_concubinage_eteint_aussi_la_pension(simulateur, union, depuis):
    """L. 46 : « nouveau mariage ou [...] concubinage notoire » ; le texte ne
    date pas la fin, que le modèle met au mois qui suit l'union."""
    *_, fin = _reversion(simulateur, "2026-06-10", "1995-06", nouvelle_union=union,
                         union_depuis=depuis)
    assert fin == "2028-05-01"


@pytest.mark.parametrize(("deces", "servie"), [("2031-03-01", True), ("2031-02-28", False)])
def test_quatre_annees_de_mariage_jour_pour_jour(simulateur, deces, servie):
    """Marié à la retraite le 1er mars 2027 : quatre années révolues au
    1er mars 2031, non la veille (L. 39, dernier alinéa)."""
    _, montant, *_ = _reversion(simulateur, deces, "2027-03-01")
    assert montant == (9_390.21 if servie else 0.0)


@pytest.mark.parametrize(("deces", "version", "motif"), [
    ("1960-06-10", "decret_1955", "non_portee"),
    ("1964-11-30", "decret_1955", "non_portee"),
    ("1964-12-01", "decret_1966", "servie"),
])
def test_la_borne_du_1er_decembre_1964(simulateur, deces, version, motif):
    """Décret n° 66-807, article 1er, I : les droits qui « s'ouvrent
    postérieurement au 30 novembre 1964 ». Les versions d'avant, en marks puis
    en francs, au maximum de l'article 8 non lu après 1933, ne sont pas
    servies, et la ligne le dit."""
    _, montant, motif_lu, version_lue, *_ = _reversion(simulateur, deces, "1930-06",
                                                       naissance=1900)
    assert (motif_lu, montant > 0) == (motif, motif == "servie")
    # Une ligne non portée ne dit pas sa version.
    assert version_lue == (version if motif == "servie" else None)
