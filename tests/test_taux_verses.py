"""Ce que chaque régime a prélevé, changement de taux par changement de taux.

Les fiches rangent leurs taux par année, au taux du 1er janvier. Le compte
notionnel, lui, porte ce qui a été VERSÉ : `legislation/taux_verses.csv` donne
le jour de chaque changement tombé en cours d'année, et les taux que les fiches
n'ont pas (action 182). La moyenne de l'année pèse chaque mois également.

Les valeurs attendues sont posées à la main sur les textes : 1991, un mois à
8,9 % et onze à 7,85 % (loi n° 91-73, article 25), font 7,9375 %.
"""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from retraite_notionnelle.donnees import taux_verses
from retraite_notionnelle.donnees.regimes import (
    CatalogueRegimes, ContributionsEmployeurPubliques)

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data"

#: Régime, année, puis l'assuré et l'employeur sous le plafond, l'assuré et
#: l'employeur sur la totalité du salaire, en pour cent ; ``None`` : la fiche
#: du régime, ou la série des employeurs publics, le dit déjà.
A_LA_MAIN = (
    # Un mois, puis onze : décret n° 91-91 et loi n° 91-73, 1er février 1991.
    ("regime_general", 1991, 7.60 / 12 + 6.55 * 11 / 12, 8.20, 0.0, 1.60 * 11 / 12),
    ("fonction_publique_etat", 1991, 7.9375, None, None, None),
    # Les mines : l'exploitant, 7,75 %, et « une cotisation correspondant à 22 % des
    # salaires » de l'État (décret n° 46-2769, article 52), jusqu'au 31 décembre 1992.
    ("mines", 1985, None, 7.75 + 22, None, None),
    ("mines", 1991, 7.9375, 7.75 + 22, None, 1.60 * 11 / 12),
    ("mines", 1993, None, None, None, 1.60),
    ("marins", 1991, 10.9375, 230 / 12, None, None),
    # Sept mois, puis cinq : 1er août 1986.
    ("cancava", 1986, (13.9 * 7 + 14.6 * 5) / 12, 0.0, None, None),
    # Deux changements la même année : la CNRACL en 1983, le 25 janvier.
    ("cnracl", 1980, None, 12.0, None, None),
    ("cnracl", 1983, None, (12.5 * 24 / 31 + 10.7 * 7 / 31 + 10.7 * 11) / 12, None, None),
    # Le décret n° 91-159 du 12 février 1991 vaut « à compter du 1er février 1991 »
    # (article 8) : la CNRACL (article 2), les clercs de notaire, 15,75 et 23,05 %
    # moins 5,90 et 12,60 de maladie (article 1er), le personnel de la caisse des
    # mines (article 5), les théâtres, dont la contribution passe de 7,20 à 8,80 %.
    ("cnracl", 1991, 7.9375, (19.7 + 21.3 * 11) / 12, None, None),
    ("crpcen", 1991, (10.9 + 9.85 * 11) / 12, (8.85 + 10.45 * 11) / 12, None, None),
    ("canssm_personnel", 1991, 7.9375, None, None, None),
    ("opera_de_paris", 1990, None, 7.2, None, None),
    ("opera_de_paris", 1991, 7.9375, (7.2 + 8.8 * 11) / 12, None, None),
    ("comedie_francaise", 1986, (7 * 7 + 7.7 * 5) / 12, 7.2, None, None),
    # La Banque de France : décrets n° 86-884, article 2, et n° 91-240, article 3.
    ("banque_de_france", 1986, (7 * 7 + 7.7 * 5) / 12, None, None, None),
    ("banque_de_france", 1991, 7.9375, None, None, None),
    # Le premier prélèvement de la CAFAT, le 1er septembre 1961 ; 1983 en deux
    # moitiés, 5,75 puis 8,50 %.
    ("cafat_nouvelle_caledonie", 1960, 0.0, 0.0, None, None),
    ("cafat_nouvelle_caledonie", 1961, 1.67 / 3, 3.33 / 3, None, None),
    ("cafat_nouvelle_caledonie", 1983, (1.92 + 2.33) / 2, (3.83 + 6.17) / 2, None, None),
    # La Polynésie : trois mois à 5,25 %, neuf à 6 %.
    ("cps_polynesie", 1988, (1.75 * 3 + 2.0 * 9) / 12, (3.5 * 3 + 4.0 * 9) / 12, None, None),
    ("cps_polynesie_tranche_b", 1996, 1.07, 2.14, None, None),
    # Les assurances sociales : six mois de 1930 à 2 %, la moitié des 4 % de
    # chacun (loi du 5 avril 1928, article 2, paragraphe 3).
    ("assurances_sociales", 1930, 1.0, 1.0, 0.0, 0.0),
    # Le collaborateur agricole : en 2026, 14,15 + 0,72 % (décret n° 2025-1417).
    ("msa_non_salaries/collaborateur_agricole", 2026, 14.87, 0.0, 0.0, None),
)


@pytest.fixture(scope="module")
def marches():
    return taux_verses.charger(DONNEES)


@pytest.mark.parametrize("cas", A_LA_MAIN, ids=lambda cas: f"{cas[0]}-{cas[1]}")
def test_la_moyenne_de_l_annee_pese_chaque_taux_de_ses_mois(marches, cas):
    code, annee, *attendus = cas
    lus = taux_verses.de_l_annee(marches[code], annee)
    for lu, attendu in zip(lus[:4], attendus, strict=True):
        if attendu is None:
            assert lu is None
        else:
            assert 100.0 * lu == pytest.approx(attendu, abs=1e-6)


@pytest.mark.parametrize("code, annee", (
    ("regime_general", 1990), ("regime_general", 1992), ("regime_general", 2030),
    ("fonction_publique_etat", 2013), ("seita", 1992),
))
def test_hors_des_annees_qu_un_texte_coupe_la_fiche_parle(marches, code, annee):
    assert taux_verses.de_l_annee(marches[code], annee)[:4] == (None, None, None, None)


#: Où la fiche et la table se lisent autrement au 1er janvier, et pourquoi.
PAS_LE_MEME_TAUX = {
    "msa_non_salaries/avi": "une part du taux de la fiche",
    "msa_non_salaries/collaborateur_agricole": "la fiche porte les taux du chef",
    "cafat_nouvelle_caledonie": "14 %, le taux auquel se lit le prix de ses points",
    "cps_polynesie_tranche_b": "17,43 %, le taux de 2016, à toutes ses années",
    ("cps_polynesie", 1968): "aucune cotisation avant le 1er avril",
    ("assurances_sociales", 1930): "aucune cotisation avant le 1er juillet",
    ("regime_general", 1966): "la fiche prend le taux du 1er septembre",
    ("regime_general", 1967): "la fiche prend le partage du 1er octobre",
    ("msa_salaries", 1966): "id.",
    ("msa_salaries", 1967): "id.",
    **{("mines", annee): "la table ajoute les 22 % de l'État" for annee in range(1984, 1993)},
    ("seita", 1987): "la fiche prend le taux du 1er juillet",
    ("seita", 1995): "la fiche prend le taux du 2 février",
    **{("crpcen", annee): "11 % dans la fiche, sans texte" for annee in range(1937, 1984)},
}


def test_au_1er_janvier_la_table_dit_le_taux_des_fiches(marches):
    """Les deux ont été écrites séparément, sur les mêmes textes : la fiche, et
    la série des employeurs publics, au 1er janvier de chaque année, la table au
    jour de chaque changement."""
    catalogue = CatalogueRegimes(DONNEES)
    employeurs = ContributionsEmployeurPubliques(DONNEES)
    ecarts, compares = {}, 0
    for code, lignes in marches.items():
        if code in PAS_LE_MEME_TAUX:
            continue
        for annee in range(lignes[0].jour.year, lignes[-1].jour.year + 2):
            if (code, annee) in PAS_LE_MEME_TAUX:
                continue
            table = [m for m in lignes if m.jour <= date(annee, 1, 1)][-1].taux
            fiche, = [l for l in catalogue[code].cotisation
                      if l["du"] <= annee <= (l["au"] or annee)]
            taux, part = fiche["taux_cotisation_retraite"], fiche["part_salariale"]
            totalite, part_totalite = (
                fiche["taux_cotisation_deplafonnee"], fiche["part_salariale_deplafonnee"])
            agent_seul = fiche["perimetre_taux"] == "agent_seul"
            serie = employeurs.taux(code, annee) if agent_seul else None
            attendus = (
                taux * part,
                (serie.taux if serie else None) if agent_seul else taux * (1.0 - part),
                totalite * part_totalite,
                None if agent_seul else totalite * (1.0 - part_totalite))
            for rang, (lu, attendu) in enumerate(zip(table, attendus, strict=True)):
                if lu is None or attendu is None:
                    continue
                compares += 1
                # La fiche arrondit la part du salarié au dix-millième.
                if lu != pytest.approx(attendu, abs=2e-5):
                    ecarts[code, annee, taux_verses.COLONNES[rang]] = (lu, attendu)
    assert ecarts == {}
    assert compares > 300


def _ecrire(dossier: Path, *lignes: str) -> Path:
    chemin = dossier / "reference" / "legislation"
    chemin.mkdir(parents=True)
    entete = ("regime,date_effet,assure,employeur,assure_totalite,employeur_totalite,"
              "assiette_smic,fiabilite,texte\n")
    (chemin / "taux_verses.csv").write_text(entete + "\n".join(lignes) + "\n",
                                            encoding="utf-8")
    return dossier


@pytest.mark.parametrize("lignes, message", (
    (("x,1986-08-01,7.7,,,,,haute,un texte",), "1er janvier"),
    (("x,1986-01-01,7,,,,,haute,un texte", "x,1986-08-01,,,,,,haute,un autre"), "1986"),
    (("x,1986-08-01,7,,,,,haute,un texte", "x,1986-01-01,7,,,,,haute,un autre"), "ordre"),
    (("x,1986-01-01,7,,,,,haute,",), "texte"),
))
def test_une_table_mal_ecrite_arrete_la_fabrique(tmp_path, lignes, message):
    with pytest.raises(ValueError, match=message):
        taux_verses.pour_le_paquet(_ecrire(tmp_path, *lignes), polynesie=False)
