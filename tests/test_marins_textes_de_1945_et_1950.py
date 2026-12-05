"""Les marins : l'ordonnance n° 45-2050 du 8 septembre 1945 et la loi
n° 50-1028 du 22 août 1950, lues sur les fac-similés du Journal officiel et
transcrites dans ``data/reference/textes/apportes/``.

Les fiches des marins en tiraient des questions (« non lue ») : ce que chacune
change à la loi du 12 avril 1941. Les réponses tiennent aux articles que le
texte modifie, relevés dans la transcription, et aux passages que les fiches
en citent, qui s'y retrouvent mot pour mot."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
REGLES = RACINE / "data" / "reference" / "regles"
APPORTES = RACINE / "data" / "reference" / "textes" / "apportes"
ORDONNANCE = "ordonnance_1945_09_08_pensions_des_marins"
LOI_DE_1950 = "loi_1950_08_22_pensions_des_marins"
IDS = {ORDONNANCE: "JORFTEXT000000513977", LOI_DE_1950: "JORFTEXT000000878182"}
FICHES = ["marins_ouverture_cinquante_ans", "marins_salaire_de_reference",
          "marins_bonification_enfants"]


def _plat(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.replace("’", "'")).strip()


def _corps(cle: str) -> str:
    texte = (APPORTES / f"{cle}.md").read_text(encoding="utf-8")
    return _plat(texte.split("\n---\n", 1)[1])


def _fiche(nom: str) -> dict:
    return yaml.safe_load((REGLES / f"{nom}.yaml").read_text(encoding="utf-8"))


def _articles_de_1941_modifies(cle: str) -> set[int]:
    """Les articles de la loi du 12 avril 1941 que le texte modifie, complète,
    remplace ou abroge : « l'article 14 de la loi du 12 avril 1941 », « Le
    paragraphe 1° de l'article 8 de la loi du 12 avril 1941 », « l'article 55,
    paragraphe 2, de la loi du 12 avril 1941 »…"""
    motif = r"l'article (\d+)(?: \([^)]*\)| [a-z]|, [^,]{1,20},)? de la loi (?:validée )?du 12 avril 1941"
    return {int(n) for n in re.findall(motif, _corps(cle), re.I)}


@pytest.mark.parametrize("cle", [ORDONNANCE, LOI_DE_1950])
def test_le_texte_est_transcrit(cle):
    assert (APPORTES / f"{cle}.md").is_file(), f"{cle} : pas de transcription"


def test_l_ordonnance_de_1945_ne_touche_pas_a_la_bonification_pour_enfants():
    """La question de `marins_bonification_enfants` : l'ordonnance touche-t-elle
    à l'article 16 de la loi de 1941 ? Non : ses articles 3 à 12 modifient les
    articles 4, 5, 8, 9, 13 à 15, 23, 51 et 55."""
    assert _articles_de_1941_modifies(ORDONNANCE) == {4, 5, 8, 9, 13, 14, 15, 23, 51, 55}


def test_la_loi_de_1950_ne_touche_ni_le_salaire_ni_la_formule():
    """La réserve de la note du 2 décembre 2026 : la loi n° 50-1028 a-t-elle
    introduit avant 1968 la catégorie des trois dernières années ou le plafond
    du salaire (articles 12 à 14) ? Non : elle modifie les articles 4, 8 et 22,
    abroge le 17, et retouche l'article 6 de la loi de 1948 (veuves)."""
    assert _articles_de_1941_modifies(LOI_DE_1950) == {4, 8, 17, 22}
    assert "pour compter du 1er juillet 1950" in _corps(LOI_DE_1950)


@pytest.mark.parametrize("cle, passage", [
    (ORDONNANCE, "au cours des dix années précédant la date de dépôt de leur demande de pension"),
    (ORDONNANCE, "de naviguer ou d'accomplir des services entrant en compte pour la pension"),
    (ORDONNANCE, "auront effet pour compter du 1er avril 1945"),
    (ORDONNANCE, "« 1re catégorie .......... 30.000 F"),
    (ORDONNANCE, "Un tiers de la partie dépassant 80.000 F."),
    (LOI_DE_1950, "à une pêche saisonnière en deuxième zone"),
    (LOI_DE_1950, "Entrent en compte pour le double de leur durée"),
    (LOI_DE_1950, "si le mariage a duré six ans"),
])
def test_les_passages_que_les_fiches_citent_sont_dans_le_texte(cle, passage):
    assert _plat(passage) in _corps(cle)


@pytest.mark.parametrize("nom", FICHES)
def test_aucune_fiche_ne_les_dit_plus_non_lus(nom):
    brut = (REGLES / f"{nom}.yaml").read_text(encoding="utf-8")
    fiche = _fiche(nom)
    a_relire = {t["id"] for t in fiche.get("textes_a_relire") or []}
    assert not a_relire & set(IDS.values())
    assert "JORF_19450909_212 demandé" not in brut
    assert "JORF_19500824_200 demandé" not in brut


@pytest.mark.parametrize("nom, version, cle", [
    ("marins_ouverture_cinquante_ans", "loi_du_12_avril_1941", ORDONNANCE),
    ("marins_salaire_de_reference", "loi_du_12_avril_1941", ORDONNANCE),
    ("marins_ouverture_cinquante_ans", "loi_n_48_1469", LOI_DE_1950),
])
def test_la_version_cite_le_texte_et_sa_transcription(nom, version, cle):
    (v,) = [v for v in _fiche(nom)["versions"] if v["id"] == version]
    cites = [t for t in v["textes"] if t["id"] == IDS[cle]]
    assert cites, f"{nom}#{version} ne cite pas {IDS[cle]}"
    assert f"textes/apportes/{cle}.md" in cites[0]["article"]
