"""Les cotisations fixes de chaque profession, lues deux fois.

Jusqu'en 2003, la retraite de base des professions libérales coûtait une somme
fixe par profession, et non un taux du revenu : ``legislation/forfaits_verses.csv``
la porte, décret par décret, et le compte notionnel la lit (action 199). Le
médecin a deux sources, les décrets annuels et la chronologie que publie sa
caisse : elles doivent dire la même somme.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from retraite_notionnelle.donnees import forfaits_verses
from retraite_notionnelle.donnees.affiliations import Affiliations
from retraite_notionnelle.donnees.regimes import CatalogueRegimes

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data"
FRANC = 6.55957

#: CARMF, Chronologie des chiffres 2017, page 16 : la cotisation forfaitaire du
#: régime de base, en euros, les années où le décret est lu aussi.
CARMF = {
    1984: 1_135.44, 1985: 1_306.79, 1987: 1_539.74, 1988: 1_600.71, 1990: 1_878.17,
    1991: 1_869.63, 1992: 1_993.42, 1993: 1_433.02, 1994: 1_463.51, 1995: 1_509.25,
    1997: 1_631.20, 1998: 1_676.94, 1999: 1_737.92, 2000: 1_737.92, 2001: 1_737.92,
    2002: 1_740.00, 2003: 1_580.00,
}


@pytest.fixture(scope="module")
def forfaits():
    return forfaits_verses.charger_forfaits_verses(DONNEES)


@pytest.mark.parametrize("annee", CARMF)
def test_le_decret_et_la_caisse_disent_la_meme_somme(forfaits, annee):
    montant, _ = forfaits.de("cnavpl", annee, "medecin_liberal")
    assert montant == pytest.approx(CARMF[annee], abs=0.01)


def test_chaque_liberal_a_sa_somme_de_1949_a_2003(forfaits):
    """Une affiliation que la table oublierait ne verserait rien à sa base."""
    catalogue = CatalogueRegimes(DONNEES)
    affiliations = Affiliations(DONNEES)
    liberaux = [(statut, annee) for statut in affiliations.codes
                for annee in (1949, 1957, 1975, 1984, 1996, 2003)
                if "cnavpl" in affiliations.regimes(statut, annee)]
    assert len({statut for statut, _ in liberaux}) > 12
    for statut, annee in liberaux:
        lu = forfaits.de("cnavpl", annee, statut)
        assert lu is not None and lu[0] > 0, (statut, annee)
        assert forfaits.de("cnavpl", 2004, statut) is None, statut
    assert catalogue["cnavpl"].de_l_annee(1984)[0].taux_cotisation_retraite == 0.0


def test_la_profession_sans_ligne_suit_le_medecin(forfaits):
    """1989, entre deux années lues : 11 500 F au médecin, au rapport moyen de 1988
    (9 932 F contre 10 500) et de 1990 (12 100 contre 12 320). 1970, avant la
    première : 99,09 € au rapport de 1984 (6 492 F contre 7 448)."""
    dentiste, fiabilite = forfaits.de("cnavpl", 1989, "chirurgien_dentiste_ou_sage_femme")
    assert dentiste == pytest.approx(
        11_500 / FRANC * (9_932 / 10_500 + 12_100 / 12_320) / 2, abs=0.05)
    assert fiabilite.name == "MOYENNE"
    kine, fiabilite = forfaits.de("cnavpl", 1970, "auxiliaire_medical")
    assert kine == pytest.approx(99.09 * 6_492 / 7_448, abs=0.01)
    assert fiabilite.name == "ESTIMEE"


@pytest.mark.parametrize("statut, somme", [
    ("artiste_auteur", 970), ("auteur_lyrique", 1_668), ("auteur_dramatique", 1_668)])
def test_l_artiste_d_avant_1977_verse_la_somme_de_sa_section(forfaits, statut, somme):
    """L'allocation de base en 1975 : 970 F aux arts graphiques et plastiques, 1 668 F
    aux musiciens, auteurs et compositeurs (Sénat, rapport n° 111, 1975-1976, pages 14
    et 16). En 1970, au même rapport à celle du médecin, 1 416 F en 1975."""
    montant, fiabilite = forfaits.de("cnavpl", 1975, statut)
    assert montant == pytest.approx(somme / FRANC, abs=0.01)
    assert fiabilite.name == "HAUTE"
    montant, fiabilite = forfaits.de("cnavpl", 1970, statut)
    assert montant == pytest.approx(99.09 * somme / FRANC / 215.87, abs=0.01)
    assert fiabilite.name == "ESTIMEE"


def test_la_remise_de_42_francs_compte_ses_mois(forfaits):
    """Décret n° 91-91, articles 4 à 7 : 42 F par mois de février 1991 à août 1995,
    à qui cotise à titre obligatoire ; l'ancienne chambre de Roubaix depuis
    septembre 1992 seulement (décret n° 91-613, article 17)."""
    for annee, mois in {1990: 0, 1991: 11, 1992: 12, 1994: 12, 1995: 8, 1996: 0}.items():
        for regime in ("regime_general", "fonction_publique_etat", "cancava"):
            assert forfaits.remise(regime, annee, None) == pytest.approx(
                42 * mois / FRANC, abs=0.01), (regime, annee)
    assert forfaits.remise("cci_roubaix", 1992, None) == pytest.approx(42 * 4 / FRANC, abs=0.01)
    assert forfaits.remise("msa_non_salaries", 1993, "exploitant_agricole") > 0
    assert forfaits.remise("msa_non_salaries", 1993, "collaborateur_agricole") == 0
    assert forfaits.remise("cnavpl", 1993, "medecin_liberal") == 0


def test_une_somme_sans_texte_est_refusee(tmp_path):
    dossier = tmp_path / "reference" / "legislation"
    dossier.mkdir(parents=True)
    (dossier / "forfaits_verses.csv").write_text(
        "regime,profession,annee,montant,monnaie,fiabilite,texte\n"
        "cnavpl,medecins,1984,7448,F,haute,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="sans texte"):
        forfaits_verses.charger(tmp_path)
