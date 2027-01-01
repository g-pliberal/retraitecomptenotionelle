"""La théorie des comptes notionnels a son texte, et des sources publiques.

Action 200, étape 3. Les scénarios 2 à 5 sont des comptes notionnels purs : ils
ne sont la proposition de personne, et qui les reprend n'a pas à reprendre celle
d'un parti. Leurs règles ont donc leur dossier (``data/reference/regles/theorie/``),
leur texte (``docs/comptes_notionnels.md``) et leurs sources : le septième rapport
du COR, les lois de cinq pays (``data/reference/comptes_notionnels_etrangers.yaml``).
``noyau/univers.py`` contrôle qu'elles les citent ; ce test tient la frontière.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path

import pytest
import yaml

from retraite_notionnelle.config import (
    RACINE_DONNEES,
    AgeConversionDroitsAcquis,
    ContributionEtat,
    ModeIndexation,
    Parametres,
    RevalorisationStock,
    TableConversion,
)
from retraite_notionnelle.noyau import carte, univers

RACINE = Path(__file__).resolve().parents[1]
TEXTE = RACINE / "docs" / "comptes_notionnels.md"
LOIS = RACINE_DONNEES / "reference" / "comptes_notionnels_etrangers.yaml"

#: Les comptes purs, en quatre univers : depuis l'origine ou depuis la bascule,
#: la part salariale seule ou les deux parts.
PURS = ("notionnel_retroactif", "notionnel_prospectif",
        "notionnel_retroactif_employeur", "notionnel_prospectif_employeur")
#: Ce qui n'est pas de la théorie, et qu'aucun de ses textes ne nomme.
D_UN_PARTI = re.compile(
    r"parti libéral|libéral français|\bPLF\b|\bla proposition\b|\bdu parti\b|"
    r"scénarios? 6|scénarios 2 à 6|six scénarios|six totaux|garantie vieillesse|"
    r"taux unique|fonds des mauvaises années|README|\w+_proposition\b", re.IGNORECASE)


@pytest.fixture(scope="module")
def theorie() -> dict[str, dict]:
    return carte.fiches_de_la_theorie()


def test_les_comptes_purs_n_ajoutent_que_la_theorie(theorie):
    """Les scénarios 2 à 5 n'empruntent rien à la proposition, et chaque fiche de
    la théorie sert ; la proposition s'ajoute à la théorie sans la refaire."""
    tous = univers.charger()
    ajoutees = {f for cle in PURS for f in tous[cle].ajoutees}
    assert ajoutees == set(theorie)
    assert not set(theorie) & set(carte.fiches_de_la_proposition())


def test_chaque_fiche_de_la_theorie_cite_son_texte_et_une_source_publique(theorie):
    """Un passage de son texte, mot pour mot, et un passage d'une source que
    chacun peut ouvrir : son adresse, sa date de lecture, son empreinte."""
    for nom, fiche in theorie.items():
        textes = [t for v in fiche["versions"] for t in v["textes"]]
        references = [str(t["reference"]) for t in textes]
        assert any(r.startswith("docs/comptes_notionnels.md") for r in references), nom
        publics = [t for t in textes if not str(t["reference"]).startswith("docs/")]
        assert publics, f"{nom} : aucune source publique"
        for texte in publics:
            assert texte["citation"] and texte["lu_le"], (nom, texte["reference"])
            assert re.fullmatch(r"[0-9a-f]{64}", texte["empreinte"]), (nom, texte["reference"])
        adresses = [lecture.get("url") for lecture in fiche["sources"]["lectures"]]
        assert any(str(a).startswith("https://") for a in adresses), nom


def test_rien_de_la_theorie_ne_nomme_un_parti():
    """Ni son texte, ni ses fiches, ni le registre des lois, ni les comptes purs et
    les couches qui les font."""
    reference = RACINE_DONNEES / "reference"
    tous = univers.charger()
    piles = {couche for cle in PURS for couche in tous[cle].couches} - {univers.DROIT_REEL}
    chemins = (TEXTE, LOIS, *sorted(carte.THEORIE.glob("*.yaml")),
               *(reference / "univers" / f"{cle}.yaml" for cle in PURS),
               *(reference / "couches" / f"{couche}.yaml" for couche in sorted(piles)))
    trouves = {chemin.name: D_UN_PARTI.findall(" ".join(
        chemin.read_text(encoding="utf-8").split())) for chemin in chemins}
    assert {nom: mots for nom, mots in trouves.items() if mots} == {}


def test_le_controle_refuse_une_theorie_mal_sourcee(theorie):
    """Un passage que son texte ne contient pas, une fiche sans source
    publique, une fiche qui s'appuie sur le texte de la proposition."""
    texte = univers.texte_cite(TEXTE)
    fiche = theorie["compte_notionnel"]
    assert univers.erreurs_de_la_theorie("compte_notionnel", fiche, texte) == []

    invente = copy.deepcopy(fiche)
    invente["versions"][0]["textes"][0]["citation"] = "une promesse que la théorie ne fait pas"
    assert any("n'est pas dans docs/comptes_notionnels.md" in e
               for e in univers.erreurs_de_la_theorie("essai", invente, texte))

    seule = copy.deepcopy(fiche)
    for version in seule["versions"]:
        version["textes"] = [t for t in version["textes"] if str(t["reference"]).startswith("docs/")]
    assert any("aucune source publique" in e
               for e in univers.erreurs_de_la_theorie("essai", seule, texte))

    empruntee = copy.deepcopy(fiche)
    empruntee["versions"][0]["textes"][0]["reference"] = "README.md, le texte de la proposition"
    assert any("le texte de la proposition" in e
               for e in univers.erreurs_de_la_theorie("essai", empruntee, texte))


def test_le_texte_dit_les_reglages_du_modele():
    """Ce que le texte dit « par défaut » est le défaut du modèle : qui change
    l'un relit l'autre, au § 3."""
    parametres = Parametres()
    assert parametres.mode_indexation is ModeIndexation.MASSE_SALARIALE
    assert parametres.lissage_indexation == 1 and parametres.plancher_indexation is None
    assert parametres.table_conversion is TableConversion.UNISEXE
    assert parametres.population_conversion == "niveau_de_vie"
    assert parametres.taux_anticipe_conversion == 0
    assert parametres.annee_debut_repartition == 1941
    assert parametres.annee_bascule == 2026
    assert parametres.age_conversion_droits_acquis is AgeConversionDroitsAcquis.REFERENCE
    assert parametres.contribution_etat is ContributionEtat.RETRAITE_SEULE
    assert parametres.revalorisation_stock is RevalorisationStock.PRIX


def test_chaque_loi_etrangere_est_citee_article_par_article():
    """Le registre des lois : où la lire, quand elle l'a été, l'empreinte du
    fichier lu, et, pour chaque règle du compte, l'article et sa phrase."""
    pays = yaml.safe_load(LOIS.read_text(encoding="utf-8"))["pays"]
    assert set(pays) == {"suede", "italie", "pologne", "lettonie", "norvege"}
    for nom, loi in pays.items():
        assert loi["url"].startswith("https://") and loi["lu_le"], nom
        assert re.fullmatch(r"[0-9a-f]{64}", loi["empreinte"]), nom
        assert {"cotisation", "indice", "diviseur", "pension_servie",
                "minimum"} <= set(loi["regles"]), nom
        for regle, dite in loi["regles"].items():
            assert dite["dit"] and dite["article"] and dite["citation"], (nom, regle)
