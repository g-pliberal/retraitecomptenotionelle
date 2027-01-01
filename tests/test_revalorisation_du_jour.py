"""La revalorisation du jour du départ ne se sert pas deux fois (fiche
``revalorisation_des_pensions``, action 193).

Le même jour, le même coefficient porte les pensions déjà servies et les salaires de
celles qui commencent : « les pensions [...] liquidées avec entrée en jouissance
antérieure au 1er septembre 2008, les cotisations et salaires [...] qui servent de base
au calcul des pensions dont l'entrée en jouissance est postérieure à cette même date
[...] sont revalorisés au 1er septembre 2008 du coefficient de 1,008 » (loi
n° 2008-1330, article 6, JORFARTI000019943000) ; le 1er juillet 2022, « les montants des
prestations [...] ainsi que les éléments intervenant dans leur calcul » (loi
n° 2022-1158, article 9, JORFARTI000046186749). La pension qui commence ce jour-là, ou
plus tard dans l'année, a donc déjà reçu ce coefficient dans ses salaires : ses
revalorisations sont celles d'après.

Ainsi au régime général et dans les régimes alignés ; aux clercs de notaires, dont les
salaires et les « pensions déjà liquidées » ont les coefficients du régime général
(décret n° 90-1215, article 96, LEGIARTI000006775261) ; aux mines, dont la valeur du
trimestre, publiée à chaque hausse, est celle « de l'année de leur prise d'effet » (décret
n° 46-2769, article 131, LEGIARTI000031137562).

Le modèle servait à qui partait de juillet à décembre 2022 les 4 % de juillet en plus de
ceux de ses salaires, et aux clercs, aux mineurs et aux ministres du culte partis le jour
d'une hausse, un 1er janvier compris, celle de ce jour-là.
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, faire_vivre

#: Ce que les pensions ont reçu depuis juillet 2022, d'après les circulaires de la Cnav.
DEPUIS_JUILLET_2022 = 1.008 * 1.053 * 1.022 * 1.009


@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _partir(simulateur: Simulateur, statut: str, annee: int, mois: int, plus_tot: int = 0,
            niveau: float = 1.0):
    """Né le 10, cinq mois avant ce mois, au travail de vingt à soixante et un ans, puis
    sans activité, il part au 1er de ce mois, à soixante-quatre ans (soixante-cinq avant
    1984), ou `plus_tot` mois avant : sa carrière et son scénario 1."""
    naissance, ne_en = annee - (64 if annee > 1983 else 65), mois - 5
    if ne_en < 1:
        naissance, ne_en = naissance - 1, ne_en + 12
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, mois_naissance=ne_en, jour_naissance=10, sexe="H",
        metiers=[Metier(statut, 20.0, niveau)],
        interruptions={an: "sans_activite" for an in range(naissance + 61, annee + 1)},
        age_liquidation=annee - naissance + (mois - 1 - ne_en - plus_tot) / 12,
        macro=simulateur.macro, nombre_enfants=0)
    depart = carriere.date_liquidation
    assert 12 * depart.annee + depart.mois == 12 * annee + mois - plus_tot
    return carriere, simulateur.scenario_actuel.calculer(carriere)


def _servie(simulateur: Simulateur, depart, regime: str, annee: int):
    """Ce que ce régime lui sert en décembre de cette année."""
    carriere, resultat = depart
    return next(r for r in faire_vivre(simulateur, carriere, resultat, annee).regimes
                if r.regime == regime)


def test_le_depart_de_juillet_2022_a_deja_les_quatre_pour_cent_dans_ses_salaires(simulateur):
    """Le salarié parti le 1er juillet 2022 touche en décembre la pension de son départ ;
    celui de juin, la sienne et 4 % ; en 2026, celui de juillet a reçu les quatre
    revalorisations d'après."""
    juillet = _partir(simulateur, "salarie_prive_non_cadre", 2022, 7)
    juin = _partir(simulateur, "salarie_prive_non_cadre", 2022, 7, plus_tot=1)
    regime = "regime_general"
    assert _servie(simulateur, juin, regime, 2022).coefficient == pytest.approx(1.04, rel=1e-12)
    assert _servie(simulateur, juillet, regime, 2022).coefficient == pytest.approx(1.0, rel=1e-12)
    assert _servie(simulateur, juillet, regime, 2026).coefficient == pytest.approx(
        DEPUIS_JUILLET_2022, rel=1e-12)


@pytest.mark.parametrize("mois, recu", [(10, 1.0), (12, 1.0), (1, 1.04), (6, 1.04)])
def test_le_mois_du_depart_dit_ce_qui_reste_a_recevoir_en_2022(simulateur, mois, recu):
    depart = _partir(simulateur, "salarie_prive_non_cadre", 2022, mois)
    assert _servie(simulateur, depart, "regime_general", 2022).coefficient == pytest.approx(
        recu, rel=1e-12)


#: Une revalorisation en cours d'année de chaque époque, et le régime de chacun. La CPS de
#: Polynésie n'en est pas : ses salaires de référence restent en francs de leur année
#: (délibération n° 87-11 AT, art. 4), sans coefficient qui porte la hausse du jour.
EN_COURS_D_ANNEE = [
    ("salarie_prive_non_cadre", "regime_general", 1974, 7),
    ("salarie_prive_non_cadre", "regime_general", 1985, 7),
    ("salarie_prive_non_cadre", "regime_general", 1995, 7),
    ("salarie_prive_non_cadre", "regime_general", 2008, 9),
    ("salarie_prive_non_cadre", "regime_general", 2013, 4),
    ("salarie_prive_non_cadre", "regime_general", 2017, 10),
    ("salarie_prive_non_cadre", "regime_general", 2022, 7),
    ("salarie_agricole", "msa_salaries", 2013, 4),
    ("artisan", "cancava", 1985, 7),
    ("commercant", "organic", 1995, 7),
    ("artisan", "rsi", 2013, 4),
    ("salarie_saint_pierre_et_miquelon", "cps_saint_pierre_et_miquelon", 2013, 4),
    ("salarie_wallis_et_futuna", "wallis_et_futuna", 2013, 4),
    ("clerc_de_notaire", "crpcen", 2013, 4),
    ("ministre_du_culte", "cavimac", 2013, 4),
    ("parlementaire", "assemblees_parlementaires", 2013, 4),
    ("senateur", "senateurs", 2013, 4),
    ("membre_cese", "cese_membres", 2013, 4),
]


@pytest.mark.parametrize("statut, regime, annee, mois", EN_COURS_D_ANNEE)
def test_partir_la_veille_ou_le_jour_de_la_revalorisation_donne_la_meme_pension(
        simulateur, statut, regime, annee, mois):
    """Le même assuré, parti le mois d'avant ou ce jour-là : au premier départ, il reçoit la
    revalorisation sur sa pension ; au second, il l'a dans ses salaires. En décembre, il
    touche la même pension, aux arrondis des coefficients près. Sa paie, 60 % du salaire
    moyen, laisse sa pension sous le maximum, que le plafond de l'année fixe, et il n'a pas de
    salaire l'année d'avant, que l'arrêté laisse sans hausse de 1955 à 1973."""
    veille, jour = (
        _servie(simulateur, _partir(simulateur, statut, annee, mois, plus_tot, niveau=0.6),
                regime, annee)
        for plus_tot in (1, 0))
    assert jour.aujourd_hui == pytest.approx(veille.aujourd_hui, rel=1.2e-3)
    assert jour.coefficient == pytest.approx(1.0, rel=1e-12)


@pytest.mark.parametrize("statut, regime", [
    ("clerc_de_notaire", "crpcen"), ("mineur", "mines"), ("ministre_du_culte", "cavimac"),
    ("parlementaire", "assemblees_parlementaires"), ("senateur", "senateurs"),
    ("membre_cese", "cese_membres"), ("personnel_navigant", "crpnpac"),
    ("maitre_enseignement_prive", "enseignants_prive_additionnel"),
])
def test_un_1er_janvier_la_pension_portee_au_mois_du_depart_n_a_rien_de_plus(
        simulateur, statut, regime):
    """Partis le 1er janvier 2024, dont les 5,3 % sont dans la valeur ou les salaires de ce
    jour-là : la pension de décembre est celle du départ, et 2025 apporte 2,2 %."""
    depart = _partir(simulateur, statut, 2024, 1)
    assert _servie(simulateur, depart, regime, 2024).coefficient == pytest.approx(1.0, rel=1e-12)
    assert _servie(simulateur, depart, regime, 2025).coefficient == pytest.approx(1.022, rel=1e-12)


@pytest.mark.parametrize("statut, regime, annee, mois, hausse", [
    ("clerc_de_notaire", "crpcen", 1970, 4, 1.119),
    ("clerc_de_notaire", "crpcen", 1974, 7, 1.067),
    ("agent_cci_paris", "cci_paris", 2022, 7, 1.04),
    ("agent_cci_paris", "cci_paris", 2024, 1, 1.053),
])
def test_les_salaires_sans_coefficient_n_ont_pas_la_hausse(
        simulateur, statut, regime, annee, mois, hausse):
    """Jusqu'en janvier 1977, la pension du clerc de notaire se calcule sur « le salaire annuel
    moyen réellement perçu » (décret n° 51-721, article 22) ; depuis 2006, le modèle laisse aux
    euros de 2005 la prestation de l'agent de la chambre de commerce de Paris
    (`cci_paris_transfert_2006`). Ni l'une ni l'autre n'a la hausse du jour du départ : elle leur
    est servie."""
    depart = _partir(simulateur, statut, annee, mois)
    assert _servie(simulateur, depart, regime, annee).coefficient == pytest.approx(
        hausse, rel=1e-12)


def test_une_hausse_que_les_coefficients_publies_n_ont_pas_reste_servie(simulateur):
    """Le 1er avril 1958, 7,5 % aux pensions et aux salaires (arrêté du 14 avril 1958), mais la
    Cnav ne publie pas la colonne des salaires de ce jour-là : la pension prise d'avril 1958 à
    mars 1959 se calcule sur ceux d'avril 1957, et reçoit les 7,5 %. Elle est alors celle du
    départ de mars, au trimestre près qu'elle a en plus : 91 au lieu de 90."""
    veille, jour = (
        _servie(simulateur, _partir(simulateur, "salarie_prive_non_cadre", 1958, 4, plus_tot,
                                    niveau=0.6), "regime_general", 1958)
        for plus_tot in (1, 0))
    assert jour.coefficient == pytest.approx(1.075, rel=1e-12)
    assert jour.aujourd_hui == pytest.approx(veille.aujourd_hui * 91 / 90, rel=1e-5)


@pytest.mark.parametrize("statut, regime, en_2023", [
    ("fonctionnaire_pacifique", "fonctionnaires_pacifique", 56.7946 / 56.2323),
    ("ministre_culte_concordataire", "cultes_alsace_moselle", 1.008),
])
def test_un_dernier_traitement_ne_recoit_rien_d_avant_le_depart(
        simulateur, statut, regime, en_2023):
    """Parti en octobre 2022, sur son dernier traitement, il n'était pas pensionné le 1er
    juillet : les 4 % de ce jour-là, que reçoivent les pensions déjà servies, ne sont pas pour
    lui. Janvier 2023 lui apporte 0,8 % ; au fonctionnaire calédonien, dont la pension suit le
    point d'indice de son territoire, c'est juillet 2023, de 56,2323 à 56,7946 €."""
    depart = _partir(simulateur, statut, 2022, 10)
    assert _servie(simulateur, depart, regime, 2022).coefficient == pytest.approx(1.0, rel=1e-12)
    assert _servie(simulateur, depart, regime, 2023).coefficient == pytest.approx(
        en_2023, rel=1e-12)
