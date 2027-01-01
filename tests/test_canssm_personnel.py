"""Le personnel statutaire de la CANSSM au texte : son statut, sa pension, ses cotisations.

Fiche préparée le 24 novembre 2026 hors du dépôt (dossier du projet
`architecture/canssm-personnel/`), intégrée le 2 décembre. Chaque valeur
attendue vient d'un texte, jamais de ce que rend le code :

- « Les dispositions applicables aux agents réunissant quinze ans de services
  à la caisse autonome nationale sont, par référence, celles du code des
  pensions civiles et militaires de retraite. Les agents ayant accompli une
  durée de services inférieure [...] sont soumis aux dispositions des articles
  D. 173-1 et suivants du code de la sécurité sociale. Ils perçoivent de la
  caisse autonome nationale, outre une pension de coordination, calculée
  selon les règles du régime général, une pension complémentaire de retraite
  du type IRCANTEC » (statut, titre II, article 40, annexé à l'arrêté du
  13 novembre 2009, JORFARTI000021334678). Pas de bascule à deux ans en 2011 :
  la durée est celle du statut, non du code.
- D. 173-2 : les périodes comptent au régime général au salaire de CHAQUE
  année, limité au plafond, et non au dernier traitement du rétablissement.
- Retenue de l'agent : 7,85 % depuis le 1er juillet 1991 (décret n° 91-613,
  article 14, II) ; l'État monte à 11,10 %, la caisse non.
- Contribution de l'employeur, aux taux de R. 81 (décret n° 46-2769,
  article 104, I, 2°, depuis le 14 décembre 2006), figés « au titre de
  l'année 2008 » depuis le 26 septembre 2009 (article 99, I, 11°) : 33 % en
  2007, 50 % en 2008, 60,14 % en 2009, 50 % ensuite ; rien avant 2007.
- Aucun RAFP : l'agent est un salarié sous statut (ordonnance n° 2005-389,
  article 1er ; loi n° 2003-775, article 76).
- Plus de recrutement sous le statut depuis le 1er mai 2005 (ordonnance
  n° 2005-389, article 4).
"""

from __future__ import annotations

import pytest

from retraite_notionnelle.donnees.regimes import ContributionsEmployeurPubliques
from retraite_notionnelle.types_du_pont.carriere import Metier

from facade import Carriere, Simulateur, coordonner
from retraite_notionnelle.config import RACINE_DONNEES

STATUT = "agent_statutaire_canssm"
REGIME = "canssm_personnel"


@pytest.fixture(scope="module")
def s() -> Simulateur:
    return Simulateur()


def _carriere(s, naissance, metiers, depart, part_primes=0.0):
    return Carriere.depuis_parcours(
        annee_naissance=naissance, sexe="H", jour_naissance=15,
        metiers=[Metier(affiliation=a, age_debut=d) for a, d in metiers],
        age_liquidation=depart, macro=s.macro, part_primes=part_primes)


def _pensions(s, c) -> dict:
    return {p.regime: p for p in s.scenario_actuel.calculer(c).pensions_par_regime if p.montant}


# -- quinze ans et plus : la pension du code ------------------------------------

def test_cas_a_la_pension_du_code_sans_rafp(s):
    """Né en 1955, agent de 1975 à 2017 : 75 % du traitement des six derniers
    mois, 166 trimestres sur 166 (article 40 ; L. 13 et L. 15 du code). Ni
    Ircantec ni RAFP, même avec des primes (article 35 du statut)."""
    pensions = _pensions(s, _carriere(s, 1955, [(STATUT, 20)], 62, part_primes=0.15))
    assert set(pensions) == {REGIME}
    assert "taux 75.000% × 166/166" in pensions[REGIME].detail


# -- moins de quinze ans : la coordination ---------------------------------------

def test_cas_c_douze_ans_vont_au_regime_general_et_a_l_ircantec(s):
    """Né en 1954, salarié de 1974 à 2004, agent de 2004 à 2016 : douze ans,
    sous les quinze du statut. Le code des pensions lui ouvrirait une pension
    à deux ans (R. 4-1) ; le statut, non : coordination."""
    pensions = _pensions(s, _carriere(
        s, 1954, [("salarie_prive_non_cadre", 20), (STATUT, 50)], 62))
    assert REGIME not in pensions
    assert "ircantec" in pensions
    assert "× 165/165" in pensions["regime_general"].detail


def test_la_coordination_porte_le_salaire_de_chaque_annee(s):
    """D. 173-2 : chaque année au régime général à son propre traitement
    (primes exclues, article 36), non au dernier, comme le rétablissement."""
    c = _carriere(s, 1954, [("salarie_prive_non_cadre", 20), (STATUT, 50)], 62,
                  part_primes=0.10)
    retablie = coordonner.retablir(s.scenario_actuel, c)
    lignes = [l for l in retablie.lignes if l.affiliation == STATUT]
    assert len(lignes) == 13  # de 2004 à 2016, l'année du départ comprise
    for ligne in lignes:
        assert ligne.revenu_retabli == pytest.approx(ligne.revenu * (1.0 - ligne.part_primes))
    assert lignes[0].revenu_retabli < lignes[-2].revenu_retabli


def test_quinze_ans_ouvrent_la_pension(s):
    """Agent de 1990 à 2005, quinze ans tout juste, puis salarié : la pension
    du code, au prorata."""
    pensions = _pensions(s, _carriere(
        s, 1960, [("salarie_prive_non_cadre", 20), (STATUT, 30),
                  ("salarie_prive_non_cadre", 45)], 64))
    assert REGIME in pensions
    assert "ircantec" not in pensions


# -- le statut fermé -----------------------------------------------------------

def test_entre_apres_le_1er_mai_2005_au_regime_general(s):
    """Recruté en 2010 : plus sous le statut (ordonnance n° 2005-389, art. 4)."""
    c = _carriere(s, 1985, [(STATUT, 25)], 64)
    regimes = s.affiliations.regimes(STATUT, 2015, 2010)
    assert set(regimes) == {"regime_general", "ircantec"}
    assert REGIME not in _pensions(s, c)


# -- les cotisations -------------------------------------------------------------

@pytest.mark.parametrize("annee", [1995, 2016, 2017])
def test_la_retenue_de_l_agent_est_de_7_85(s, annee):
    """7,85 % du traitement (décret n° 91-613, art. 14, II), quand l'État
    prélève 9,94 % en 2016 et 10,29 % en 2017 ; moins 42 F par mois jusqu'en
    août 1995 (article 17)."""
    c = _carriere(s, 1955, [(STATUT, 20)], 62)
    detail = s.constructeur.cotisation_annuelle(c, annee)
    remise = round(8 * 42 / 6.55957, 2) if annee == 1995 else 0.0
    assert dict(detail.par_regime)[REGIME] == pytest.approx(
        detail.assiette_retenue * 0.0785 - remise)


@pytest.mark.parametrize("annee, taux", [
    (2007, 0.33), (2008, 0.50), (2009, 0.6014), (2010, 0.50), (2016, 0.50), (2026, 0.50),
])
def test_la_contribution_de_l_employeur(annee, taux):
    contribution = ContributionsEmployeurPubliques(RACINE_DONNEES).taux(REGIME, annee)
    assert contribution is not None and contribution.taux == pytest.approx(taux)


def test_pas_de_contribution_avant_2007():
    """La caisse inscrivait les pensions à son budget (statut, art. 40)."""
    assert ContributionsEmployeurPubliques(RACINE_DONNEES).taux(REGIME, 2006) is None


def test_le_traitement_et_la_pension_sont_ceux_de_l_etat(s):
    """« Le classement, les indices et traitements des personnels titulaires
    sont ceux des fonctionnaires des administrations centrales de l'Etat »
    (statut, article 34), et la pension, à quinze ans, celle du code
    (article 40) : sans primes, l'agent de la caisse a la pension du
    fonctionnaire de l'État de même carrière. Cas A de la fiche préparée :
    44 126,42 € touchés au point moyen de 2017, 43 885,04 € à celui de janvier,
    le dernier mois travaillé (5 589,69 € sur 5 620,435 € ; L. 15 du code), dont
    75 % font 32 913,78 €."""
    agent = _pensions(s, _carriere(s, 1955, [(STATUT, 20)], 62))[REGIME]
    etat = _pensions(s, _carriere(s, 1955, [("fonctionnaire_etat", 20)], 62))
    assert agent.montant == pytest.approx(etat["fonction_publique_etat"].montant)
    assert agent.montant == pytest.approx(32913.78, abs=0.01)


def test_le_minimum_garanti_est_celui_du_code_sans_les_annees_d_enfants(s):
    """Le statut renvoie au code (article 40), donc à L. 17, dont le minimum ne compte plus
    aucune bonification depuis 2009 (loi n° 2003-775, article 66, V). Née en janvier 1950,
    à la caisse de vingt-cinq à quarante-cinq ans, où naissent ses deux enfants, partie en
    janvier 2015 : 22 ans liquidés, vingt de services effectifs, soit 57,5 % et cinq fois 2,5
    points, 70 % de 13 882,80 €, 9 717,96 €, et non les 75 % de vingt-deux ans."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1950, sexe="F", mois_naissance=1, jour_naissance=1,
        metiers=[Metier("salarie_prive_non_cadre", 22.0, 0.3), Metier(STATUT, 25.0, 0.3),
                 Metier("salarie_prive_non_cadre", 45.0, 0.3)],
        age_liquidation=65.0, macro=s.macro, part_primes=0.0, nombre_enfants=2,
        naissances_enfants=("1976-03-01", "1978-03-01"))
    pension = _pensions(s, carriere)[REGIME]
    assert "× 88/" in pension.detail
    assert pension.montant == pytest.approx(9717.96, abs=0.02)


@pytest.mark.parametrize("depart, servi", [(60.5, False), (63.0, True)])
def test_le_minimum_garanti_s_y_ouvre_aussi_a_l_age_minore(s, depart, servi):
    """Né en août 1951, il ouvre son droit en 2011. Sa décote s'annule à 63 ans et un mois,
    neuf trimestres avant la limite d'âge de 65 ans et 4 mois, et le minimum s'ouvre neuf
    trimestres plus tôt encore, à 60 ans et 10 mois (décret n° 2010-1744, article 3, que le
    renvoi du statut au code emporte) : à 63 ans, avec une décote, il l'a."""
    carriere = Carriere.depuis_parcours(
        annee_naissance=1951, sexe="H", mois_naissance=8, jour_naissance=1,
        metiers=[Metier(STATUT, 40.0, 0.4)], age_liquidation=depart, macro=s.macro,
        part_primes=0.0)
    pension = _pensions(s, carriere)[REGIME]
    assert ("porté au minimum garanti" in pension.detail) is servi
