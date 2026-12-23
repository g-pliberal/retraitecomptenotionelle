"""Les prestations complémentaires de vieillesse des professions de santé
conventionnées (PCV, ex-ASV), des deux côtés (action 138, étape 18).

Le professionnel de santé conventionné cotise à un troisième étage, en
points, dont l'assurance maladie paie l'essentiel : les deux tiers du forfait
et de l'ajustement du médecin de secteur 1 (D. 645-3), les deux tiers du
forfait et 60 % de l'ajustement de l'auxiliaire médical, les deux tiers du
forfait et la moitié de l'ajustement du chirurgien-dentiste (guide de la
CNAVPL, 2025, p. 85 à 96). Le dépôt ne portait que le médecin, et sa seule
part ; l'infirmier, le kinésithérapeute et le dentiste n'avaient pas cet
étage. Ce fichier tient les deux fiches neuves, la part des caisses au compte
notionnel, et l'accord des deux moteurs.
"""

from __future__ import annotations

import json
import shutil

import pytest

from facade import Carriere, Simulateur
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.config import PartCotisation

from outils_pont import catalogue_du_portage, simulations_du_portage
from outils_valeurs import valeur_figee



@pytest.fixture(scope="module")
def simulateur() -> Simulateur:
    return Simulateur()


def _constructeur(simulateur, part: PartCotisation):
    """Le constructeur du compte sous cette part des cotisations : celui d'un
    simulateur de la façade bâti sous ces paramètres, comme
    ``Simulateur._constructeur_variante`` le dérivait."""
    return Simulateur(simulateur.parametres.avec(part_cotisation=part)).constructeur


def _carriere(simulateur, statut: str, niveau: float = 1.0) -> Carriere:
    return Carriere.depuis_parcours(
        annee_naissance=1960, sexe="F",
        metiers=[Metier(affiliation=statut, age_debut=25.0, niveau_salaire=niveau)],
        age_liquidation=65.0, macro=simulateur.macro)


def _pcv(simulateur, statut: str, niveau: float = 1.0):
    resultat = simulateur.scenario_actuel.calculer(_carriere(simulateur, statut, niveau))
    return {p.regime: p for p in resultat.pensions_par_regime}


@pytest.mark.parametrize("statut,code", [
    ("auxiliaire_medical", "asv_auxiliaires_medicaux"),
    ("chirurgien_dentiste_ou_sage_femme", "asv_chirurgiens_dentistes"),
    ("medecin_liberal", "asv_conventionnes"),
    ("medecin_liberal_secteur_2", "asv_conventionnes"),
    ("biologiste_liberal", "asv_directeurs_laboratoire"),
])
def test_chaque_profession_de_sante_a_son_etage(simulateur, statut, code):
    """L'infirmier et le dentiste ont désormais leurs PCV, et elles suivent le
    revenu par l'ajustement."""
    modeste, aise = _pcv(simulateur, statut, 1.0), _pcv(simulateur, statut, 2.0)
    assert modeste[code].montant > 0
    assert aise[code].montant > modeste[code].montant


def test_les_points_de_l_auxiliaire_medical(simulateur):
    """Quarante ans, de 1985 à 2024 : 44 points par an jusqu'en 2007 (décret
    n° 75-891, art. 3), 44 en 2008, 26,5 en 2009 et 24,5 depuis 2010 pour le
    forfait, plus l'ajustement depuis 2010, que le texte compte sur la
    cotisation totale — 40 % payés par l'auxiliaire, le tiers du forfait —.
    Les points d'avant 2006 à la valeur de leur tranche (décret n° 2008-1044,
    art. 5), les autres au point de 1,49 € en 2025."""
    pension = _pcv(simulateur, "auxiliaire_medical")["asv_auxiliaires_medicaux"]
    forfait = 23 * 44 + 44 + 26.5 + 15 * 24.5
    points = float(pension.detail.split(" points")[0].replace(",", ""))
    assert forfait < points < forfait + 15 * 9
    assert "132.00 points acquis de 1976 à 1987 × 2.2 €" in pension.detail
    assert "440.00 points acquis de 1988 à 1997 × 1.9 €" in pension.detail
    assert "352.00 points acquis de 1998 à 2005 × 1.6 €" in pension.detail
    assert f"{forfait - 924 + (points - forfait):,.2f} points × 1.49 €" in pension.detail


def test_la_part_de_l_assurance_maladie_est_au_compte(simulateur):
    """Le compte porte, sous la convention totale, ce que les caisses versent
    en plus du professionnel : le double de son forfait, une fois et demie
    son ajustement s'il est auxiliaire, autant s'il est dentiste ; sous la
    convention salariale, rien."""
    for statut, code in (("auxiliaire_medical", "asv_auxiliaires_medicaux"),
                         ("chirurgien_dentiste_ou_sage_femme", "asv_chirurgiens_dentistes"),
                         ("medecin_liberal", "asv_conventionnes"),
                         ("sage_femme", "asv_sages_femmes"),
                         ("biologiste_liberal", "asv_directeurs_laboratoire")):
        carriere = _carriere(simulateur, statut)
        lignes = {}
        for part in (PartCotisation.SALARIALE, PartCotisation.TOTALE):
            constructeur = _constructeur(simulateur, part)
            lignes[part] = constructeur.cotisation_annuelle(carriere, 2020)
        seule = dict(lignes[PartCotisation.SALARIALE].par_regime)[code]
        totale = dict(lignes[PartCotisation.TOTALE].par_regime)[code]
        assert lignes[PartCotisation.SALARIALE].part_employeur == 0.0
        assert totale == pytest.approx(
            seule + lignes[PartCotisation.TOTALE].part_employeur), statut
        # Entre une fois et demie et deux fois ce que paie le professionnel —
        # au millionième près, les deux tiers s'écrivant 0,666667.
        assert 1.5 * seule * (1 - 1e-5) <= totale - seule <= 2.0 * seule * (1 + 1e-5), statut


def test_les_points_du_medecin_ne_changent_pas(simulateur):
    """Les deux tiers du forfait et de l'ajustement : le rapport des
    cotisations totales est celui des parts du médecin, et ses points
    d'ajustement restent ce qu'ils étaient."""
    periode = catalogue_du_portage().obtenir("asv_conventionnes").de_l_annee(2020)[0]
    assert periode.ajustement_total(1616.67, 600.0) == pytest.approx(600.0 / 1616.67,
                                                                     rel=1e-5)
    auxiliaire = catalogue_du_portage().obtenir(
        "asv_auxiliaires_medicaux").de_l_annee(2011)[0]
    # 0,16 % payés sur 0,40 %, 180 € sur 540 € : le rapport total est 0,40 %
    # du revenu sur 540 €.
    assert auxiliaire.ajustement_total(180.0, 0.0016 * 40000) == pytest.approx(
        0.004 * 40000 / 540.0, rel=1e-5)
    assert auxiliaire.prise_en_charge(180.0, 0.0016 * 40000) == pytest.approx(
        360.0 + 0.0024 * 40000, rel=1e-5)


def test_le_medecin_a_neuf_points_et_demi_d_ajustement_depuis_2026(simulateur):
    """Décret n° 2011-1644, article 3, rédaction du décret n° 2026-1179 (article
    8), qui vaut, dit son article 14, pour les cotisations « dues au titre des
    périodes courant à compter du 1er janvier 2026 » : « dans la limite de 9,5
    points par an », neuf auparavant. À 100 000 € de revenu en 2026, 18 × 4 000
    / 5 751 = 12,52 points d'ajustement, que le plafond ramène à 9,5 : 36,5
    points pour l'année, au lieu de 36."""
    catalogue = simulateur.catalogue["asv_conventionnes"]
    assert catalogue.de_l_annee(2025)[0].points_ajustement_maximum == 9
    assert catalogue.de_l_annee(2026)[0].points_ajustement_maximum == 9.5


def test_la_sage_femme_paie_260_euros_en_2026_comme_en_2025(simulateur):
    """Décret n° 2011-2002, article 1er, rédaction du décret n° 2026-1179
    (articles 9 et 14) : « 780 euros pour les exercices 2015 à 2026 », dont le
    tiers à la sage-femme, 260 € courants en 2026 comme en 2025, que le modèle
    ne projette plus sur les prix de 2025 à 2026."""
    catalogue = simulateur.catalogue["asv_sages_femmes"]
    for annee in (2025, 2026):
        periode = catalogue.de_l_annee(annee)[0]
        assert periode.cotisation_forfaitaire_euros == pytest.approx(260.0), annee
        assert periode.cotisation_forfaitaire_annee == annee


def test_le_dentiste_compte_ses_points_au_plafond(simulateur):
    """Au-delà de cinq plafonds, 1,93 point d'ajustement depuis 2019 ; dix
    points de forfait par an."""
    periode = simulateur.catalogue["asv_chirurgiens_dentistes"].de_l_annee(2019)[0]
    assert periode.points_ajustement_au_plafond == pytest.approx(1.93)
    assert periode.points_par_trimestre_valide * 4 == pytest.approx(10.0)


def test_la_sage_femme_a_ses_dix_huit_points(simulateur):
    """Quarante ans, de 1985 à 2024 : dix-huit points par an, sans
    ajustement, quel que soit le revenu, au point de 6,10 € en 2025 (décret
    n° 84-254, article 3) — et non plus les PCV du chirurgien-dentiste, près
    de trois fois les siennes. Sa complémentaire reste celle de la
    CARCDSF."""
    pensions = _pcv(simulateur, "sage_femme")
    assert "asv_chirurgiens_dentistes" not in pensions
    assert "carcdsf_complementaire" in pensions
    pension = pensions["asv_sages_femmes"]
    points = float(pension.detail.split(" points")[0].replace(",", ""))
    assert points == pytest.approx(40 * 18, abs=1)
    assert "valeur de service 6.1 €" in pension.detail
    aise = _pcv(simulateur, "sage_femme", 2.0)["asv_sages_femmes"]
    assert aise.montant == pytest.approx(pension.montant)
    dentiste = _pcv(simulateur, "chirurgien_dentiste_ou_sage_femme")
    assert dentiste["asv_chirurgiens_dentistes"].montant > 2.5 * pension.montant


def test_le_biologiste_a_ses_262_points(simulateur):
    """131 points par an jusqu'en 2007 (décret n° 81-1046), 262 de forfait
    depuis 2008, et jusqu'à cinquante d'ajustement, les points d'avant 2006 à
    la valeur de leur tranche (décret n° 2007-597, art. 3), les autres au
    point de 0,3927 € en 2025 ; le pharmacien d'officine n'a pas cet étage."""
    pension = _pcv(simulateur, "biologiste_liberal")["asv_directeurs_laboratoire"]
    points = float(pension.detail.split(" points")[0].replace(",", ""))
    forfait = 23 * 131 + 17 * 262
    assert forfait < points < forfait + 17 * 50
    assert "262.00 points acquis de 1982 à 1986 × " in pension.detail
    assert "524.00 points acquis de 2002 à 2005 × " in pension.detail
    assert " × 0.3927 €)" in pension.detail
    assert "asv_directeurs_laboratoire" not in _pcv(simulateur, "pharmacien")


def test_le_medecin_de_secteur_2_paie_seul_ses_pcv(simulateur):
    """Mêmes points qu'en secteur 1 ; mais les caisses ne paient rien : le
    compte porte toute la cotisation comme la sienne, sous la convention
    salariale comme sous la totale, et c'est la totale du secteur 1."""
    un = _pcv(simulateur, "medecin_liberal")["asv_conventionnes"]
    deux = _pcv(simulateur, "medecin_liberal_secteur_2")["asv_conventionnes"]
    assert deux.montant == pytest.approx(un.montant)
    cotisations = {}
    for statut in ("medecin_liberal", "medecin_liberal_secteur_2"):
        carriere = _carriere(simulateur, statut)
        for part in (PartCotisation.SALARIALE, PartCotisation.TOTALE):
            constructeur = _constructeur(simulateur, part)
            ligne = constructeur.cotisation_annuelle(carriere, 2020)
            cotisations[statut, part] = dict(ligne.par_regime)["asv_conventionnes"]
    secteur_1 = cotisations["medecin_liberal", PartCotisation.TOTALE]
    for part in (PartCotisation.SALARIALE, PartCotisation.TOTALE):
        assert cotisations["medecin_liberal_secteur_2", part] == pytest.approx(secteur_1)
    assert secteur_1 == pytest.approx(
        3 * cotisations["medecin_liberal", PartCotisation.SALARIALE], rel=1e-5)


CAS = [
    {"statut": "auxiliaire_medical", "naissance": "1960-03-15", "debut": "25",
     "liquidation": "2025-04"},
    {"statut": "chirurgien_dentiste_ou_sage_femme", "naissance": "1962-03-15",
     "debut": "26", "liquidation": "2029-04"},
    {"statut": "medecin_liberal", "naissance": "1958-03-15", "debut": "30",
     "liquidation": "2023-04"},
    {"statut": "medecin_liberal_secteur_2", "naissance": "1958-03-15", "debut": "30",
     "liquidation": "2023-04"},
    {"statut": "sage_femme", "naissance": "1961-03-15", "debut": "24",
     "liquidation": "2028-04"},
    {"statut": "biologiste_liberal", "naissance": "1959-03-15", "debut": "28",
     "liquidation": "2026-04"},
]


def test_les_deux_moteurs_servent_les_memes_pcv():
    """Le résultat entier — les pensions et les comptes des six scénarios, la
    part des caisses comprise — est le même en Python et en JavaScript.
    Ce que le portage en rend, vu identique à ce que le moteur Python
    calculait, est figé au témoin des valeurs (action 161, étape 8o)."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    sorties = simulations_du_portage(CAS)
    assert all("resultat" in sortie for sortie in sorties)
    texte = json.dumps(sorties, ensure_ascii=False)
    assert "asv_auxiliaires_medicaux" in texte and "asv_chirurgiens_dentistes" in texte
    assert "asv_sages_femmes" in texte and "asv_directeurs_laboratoire" in texte
    assert valeur_figee("pcv des professions de santé", sorties) == sorties


def _coefficient(detail: str) -> float:
    """Le coefficient d'anticipation que le détail écrit, 1 sans lui."""
    marque = "coefficient d'anticipation "
    if marque not in detail:
        return 1.0
    return float(detail.split(marque)[1].split()[0])


@pytest.mark.parametrize("naissance,age,coefficient", [
    # Né en 1964, entré à 17 ans : sa durée est réunie et son régime de base
    # au taux plein à chacun de ces âges.
    (1964, 63.0, 0.90), (1964, 64.0, 0.95), (1964, 65.0, 1.0),
    # L'âge se lit en années révolues : à 62 ans et 9 mois, le coefficient de 62 ans.
    (1964, 62.75, 0.85),
    # Les générations que leur régime de base laisse partir à 60 ans.
    (1950, 60.0, 0.75), (1950, 61.0, 0.80), (1950, 62.0, 0.85),
])
def test_l_asv_de_l_auxiliaire_medical_n_a_le_taux_plein_qu_a_65_ans(
        simulateur, naissance, age, coefficient):
    """Règlement des prestations complémentaires de vieillesse de la CARPIMKO
    (arrêté du 10 juillet 2026, annexe, II, JORFARTI000054435915). Article 3,
    « Taux plein » : « Etre âgé de 65 ans révolus ou de 60 ans en cas
    d'inaptitude au travail dûment constatée ». Article 4, « Décote » : « à
    partir de l'âge de 60 ans, avec application des coefficients
    d'anticipation suivants : 0,75 si la pension est liquidée à l'âge de 60
    ans ; 0,80 […] 61 ans ; 0,85 […] 62 ans ; 0,90 […] 63 ans ; 0,95 […] 64
    ans ». Le règlement ne nomme ni la durée d'assurance ni le taux plein du
    régime de base : jusqu'au 20 novembre 2026, le moteur servait l'ASV sans
    coefficient à qui avait sa durée."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H",
        metiers=[Metier(affiliation="auxiliaire_medical", age_debut=17.0)],
        age_liquidation=age, macro=simulateur.macro)
    resultat = simulateur.scenario_actuel.calculer(carriere)
    pension = {p.regime: p for p in resultat.pensions_par_regime}[
        "asv_auxiliaires_medicaux"]
    assert pension.montant > 0
    assert _coefficient(pension.detail) == pytest.approx(coefficient)


#: La requête du formulaire d'un auxiliaire médical, au salaire d'un Smic et demi.
REQUETE_D_AUXILIAIRE_MEDICAL = {
    "age_reference": "fixe_apres_bascule", "bascule": "2026",
    "conversion_acquis": "reference", "emploi": "cor_2026",
    "enfants": "0", "euros": "2026", "indexation": "triple_lock_inverse",
    "primes": "0", "profil": "plat", "projection": "cor_reference",
    "salaire": "1.5", "sexe": "H", "stock": "prix", "table": "unisexe",
    "statut": "auxiliaire_medical",
}

#: Le coefficient attendu de chaque cas servi par le portage.
AUXILIAIRES_SERVIS = {
    # Né le 10 mars 1964, entré à 17 ans, parti à 63 ans, sa durée réunie :
    # « 0,90 si la pension est liquidée à l'âge de 63 ans » (article 4).
    ("1964-03-10", "17", "63", "non"): 0.90,
    # Né le 10 mars 1950, entré à 25 ans, inapte, parti à 60 ans : « ou de 60
    # ans en cas d'inaptitude au travail dûment constatée » (article 3).
    ("1950-03-10", "25", "60", "oui"): 1.0,
    # Le même, valide : « 0,75 si la pension est liquidée à l'âge de 60 ans ».
    ("1950-03-10", "25", "60", "non"): 0.75,
}


@pytest.fixture(scope="module")
def auxiliaires_servis():
    from outils_pont import servi_et_fige

    cas = [{"cle": "|".join(cle),
            "requete": {**REQUETE_D_AUXILIAIRE_MEDICAL, "naissance": cle[0],
                        "debut": cle[1], "liquidation": cle[2],
                        **({"inaptitude": "oui"} if cle[3] == "oui" else {})}}
           for cle in AUXILIAIRES_SERVIS]
    servis, refus = servi_et_fige(cas)
    assert refus == {}, refus
    return {cle: {p["regime"]: p for p in servi["actuel"]["pensions_par_regime"]}
            for cle, servi in servis.items()}


@pytest.mark.parametrize("cle", AUXILIAIRES_SERVIS,
                         ids=["|".join(cle) for cle in AUXILIAIRES_SERVIS])
def test_l_asv_de_l_auxiliaire_medical_au_coefficient_de_son_age(
        auxiliaires_servis, cle):
    """Les articles 3 et 4 du même règlement, servis par le portage : le
    coefficient de l'âge à qui a sa durée, aucun à l'inapte de 60 ans."""
    asv = auxiliaires_servis["|".join(cle)]["asv_auxiliaires_medicaux"]
    assert asv["montant"] > 0
    assert _coefficient(asv["detail"]) == pytest.approx(AUXILIAIRES_SERVIS[cle])
