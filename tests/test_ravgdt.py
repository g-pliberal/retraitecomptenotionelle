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


# --- Le moteur : la cotisation du gérant depuis 2006 ------------------------------

#: Le taux du gérant, en pour cent de la remise, de chaque année depuis 2006 (décret
#: n° 63-1104, article 2, rédactions de LEGIARTI000006775419 à LEGIARTI000048725388 ;
#: fiche ravgdt_cotisation) : 2 % en 2006 et 2007, puis celui des « autres produits du
#: tabac » de 2008 à 2016, le taux unique de 2017 à 2022, celui du continent depuis
#: 2023. Chaque date du texte en cours d'année est rendue au 1er janvier le plus proche
#: (fiche, approximations) : 1,984 % en 2008, 1,958 % en 2009, 1,586 % en 2023.
TAUX_DU_GERANT = {2006: 2.0, 2007: 2.0, 2008: 1.984, 2009: 1.958, 2010: 1.930,
                  2011: 1.90, 2012: 1.876, 2013: 1.852, 2014: 1.831, 2015: 1.820,
                  2016: 1.809, 2017: 1.695, 2018: 1.660, 2019: 1.610, 2020: 1.610,
                  2021: 1.610, 2022: 1.594, 2023: 1.586, 2024: 1.570, 2025: 1.555}


@pytest.fixture(scope="module")
def simulateur():
    import sys
    sys.path.insert(0, str(RACINE / "tests"))
    from facade import Simulateur
    return Simulateur()


def _carriere(simulateur, remises: dict[int, float], naissance=1961, age=65.0):
    from retraite_notionnelle.types_du_pont.carriere import LigneRelevee
    return simulateur.carriere_releve(
        naissance, "F", [LigneRelevee(annee, "gerant_debit_tabac", montant)
                         for annee, montant in sorted(remises.items())], age)


@pytest.mark.rapide
def test_le_gerant_cotise_au_taux_du_decret_depuis_2006(simulateur):
    """À 40 000 € de remises en 2025, « 1,555 % » sur le continent : 622,00 €, non
    800,00 € (fiche ravgdt_cotisation, version continent_et_corse)."""
    carriere = _carriere(simulateur, {annee: 40_000.0 for annee in TAUX_DU_GERANT})
    cotise = {annee: dict(simulateur.constructeur.cotisation_annuelle(
        carriere, annee).par_regime)["gerants_debits_tabac"] for annee in TAUX_DU_GERANT}
    assert cotise[2025] == pytest.approx(622.00)
    assert cotise == {annee: pytest.approx(400.0 * taux)
                      for annee, taux in TAUX_DU_GERANT.items()}
