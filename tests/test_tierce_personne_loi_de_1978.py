"""La tierce personne : la loi n° 78-2 du 2 janvier 1978, article 15, lue sur
le fac-similé du Journal officiel et transcrite dans
``data/reference/textes/apportes/``.

Les deux fiches de la tierce personne la disaient « absente de l'index,
notice seule au JORF » : le texte est au fac-similé du projet
(``JORF_19780103_2.pdf``, vue 6). Il récrit le second alinéa de L. 244 : plus
d'allocation de l'infirme, mais un infirme « médicalement reconnu, dans des
conditions fixées par décret », avoir besoin de l'assistance constante d'une
tierce personne ; et il étend au nouveau public les articles 2 et 3 de la loi
n° 65-883, rachat compris. Le décret qui fixe ces conditions est le
n° 80-541 du 4 juillet 1980."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
REGLES = RACINE / "data" / "reference" / "regles"
APPORTES = RACINE / "data" / "reference" / "textes" / "apportes"
CLE = "loi_1978_01_02_tierce_personne"
ID = "JORFTEXT000000522722"
FICHES = ["assurance_volontaire_tierce_personne", "rachat_des_periodes_de_tierce_personne"]


def _plat(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.replace("’", "'")).strip()


def _corps() -> str:
    texte = (APPORTES / f"{CLE}.md").read_text(encoding="utf-8")
    return _plat(texte.split("\n---\n", 1)[1])


def _fiche(nom: str) -> dict:
    return yaml.safe_load((REGLES / f"{nom}.yaml").read_text(encoding="utf-8"))


def test_le_texte_est_transcrit():
    assert (APPORTES / f"{CLE}.md").is_file(), f"{CLE} : pas de transcription"


@pytest.mark.parametrize("passage", [
    "Le deuxième alinéa de l'article L. 244 du code de la sécurité sociale est abrogé et remplacé",
    "infirme ou invalide médicalement reconnu, dans des conditions fixées par décret, être dans "
    "l'obligation d'avoir recours, pour accomplir les actes ordinaires de la vie, à l'assistance "
    "constante d'une tierce personne",
    "Les articles 2 et 3 de la loi n° 65-883 du 20 octobre 1965 sont applicables aux personnes "
    "visées à l'article L. 244 second alinéa",
])
def test_les_passages_que_les_fiches_citent_sont_dans_le_texte(passage):
    assert _plat(passage) in _corps()


@pytest.mark.parametrize("nom", FICHES)
def test_aucune_fiche_ne_la_dit_plus_absente(nom):
    brut = _plat((REGLES / f"{nom}.yaml").read_text(encoding="utf-8"))
    assert "article 15, I, absent de l'index" not in brut
    assert "notice seule au JORF" not in brut
    assert "loi n° 78-2 du 2 janvier 1978, absent de l'index" not in brut


@pytest.mark.parametrize("nom, version", [
    ("assurance_volontaire_tierce_personne", "loi_65_883"),
    ("assurance_volontaire_tierce_personne", "decret_80_541"),
    ("rachat_des_periodes_de_tierce_personne", "decret_80_541"),
])
def test_la_version_cite_le_texte_et_sa_transcription(nom, version):
    (v,) = [v for v in _fiche(nom)["versions"] if v["id"] == version]
    cites = [t for t in v["textes"] if t.get("id") == ID]
    assert cites, f"{nom}#{version} ne cite pas {ID}"
    assert f"textes/apportes/{CLE}.md" in cites[0]["article"]
    assert _plat(cites[0]["citation"].strip("«» ")) in _corps()
