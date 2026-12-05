"""Le régime des gérants de débits de tabac (RAVGDT) : ses fiches citent les
arrêtés lus au Journal officiel, que LEGI ne consolide pas, dans leur
transcription (``data/reference/textes/apportes/``). Chaque passage cité
« … » s'y retrouve mot pour mot, aux blancs près."""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
REGLES = RACINE / "data" / "reference" / "regles"
APPORTES = RACINE / "data" / "reference" / "textes" / "apportes"
FICHES = ["ravgdt_age_et_reduction", "ravgdt_cotisation", "ravgdt_rente_ou_capital",
          "ravgdt_reversion"]


def _plat(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.replace("’", "'")).strip()


def _corps(cle: str) -> str:
    texte = (APPORTES / f"{cle}.md").read_text(encoding="utf-8")
    return _plat(texte.split("\n---\n", 1)[1])


def _citations_des_transcriptions(nom: str):
    fiche = yaml.safe_load((REGLES / f"{nom}.yaml").read_text(encoding="utf-8"))
    for version in fiche["versions"]:
        for texte in version.get("textes") or []:
            if (APPORTES / f"{texte['id']}.md").is_file():
                for passage in re.findall(r"«\s*(.+?)\s*»", _plat(texte.get("citation") or "")):
                    yield version["id"], texte["id"], passage


@pytest.mark.rapide
@pytest.mark.parametrize("nom", FICHES)
def test_chaque_passage_cite_d_un_arrete_lu_au_journal_officiel_y_est(nom):
    citations = list(_citations_des_transcriptions(nom))
    assert citations, f"{nom} ne cite aucune transcription"
    absents = [(v, cle, p[:60]) for v, cle, p in citations
               if _plat(p.replace("[…]", "")) not in _corps(cle) and
               not all(_plat(m) in _corps(cle) for m in p.split("[…]") if m.strip())]
    assert absents == []


@pytest.mark.rapide
@pytest.mark.parametrize("nom", FICHES)
def test_les_versions_se_suivent_sans_trou_ni_chevauchement(nom):
    fiche = yaml.safe_load((REGLES / f"{nom}.yaml").read_text(encoding="utf-8"))
    (date,) = fiche["dates_qui_decident"]
    bornes = [version["bornes"][date] for version in fiche["versions"]]
    assert bornes[-1][1] is None
    for (_, fin), (debut, _) in zip(bornes, bornes[1:]):
        assert fin == debut


#: Les décrets du taux de 2005 à 2010, lus au Journal officiel : chacun dit
#: sa date d'application, ou, sans elle, vaut le lendemain de sa publication.
DECRETS_DU_TAUX = {
    "remise_de_l_article_570": {"JORFTEXT000000266426", "JORFTEXT000017762830"},
    "taux_par_produit": {"JORFTEXT000020284206", "JORFTEXT000021574282", "JORFTEXT000023335026"},
}


@pytest.mark.rapide
@pytest.mark.parametrize("version", sorted(DECRETS_DU_TAUX))
def test_les_taux_de_2006_a_2016_sont_lus_dans_leurs_decrets(version):
    fiche = yaml.safe_load((REGLES / "ravgdt_cotisation.yaml").read_text(encoding="utf-8"))
    (lue,) = [v for v in fiche["versions"] if v["id"] == version]
    cites = {texte["id"].rsplit("/", 1)[-1] for texte in lue["textes"]}
    assert lue["statut"] == "lue" and DECRETS_DU_TAUX[version] <= cites
