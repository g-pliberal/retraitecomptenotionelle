"""Les complémentaires des médecins et des pharmaciens : les décrets n° 49-579
et 49-580 du 22 avril 1949, lus sur le fac-similé du Journal officiel du
24 avril 1949 (p. 4118) et transcrits dans ``data/reference/textes/apportes/``.

Ils créent chacun une cotisation complémentaire obligatoire et renvoient les
prestations aux statuts. Ils disent l'assiette de 1949 : pour les médecins,
la valeur d'un nombre d'actes, la même pour tous ; pour les pharmaciens, le
prix de vente de certains médicaments et le salaire du pharmacien assistant.
Les fiches des deux régimes se confrontent à ces articles 2."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
APPORTES = RACINE / "data" / "reference" / "textes" / "apportes"
REGIMES = RACINE / "data" / "reference" / "regimes"
MEDECINS = "decret_1949_04_22_complementaire_des_medecins"
PHARMACIENS = "decret_1949_04_22_complementaire_des_pharmaciens"
IDS = {MEDECINS: "JORFTEXT000000300433", PHARMACIENS: "JORFTEXT000000483996"}


def _plat(texte: str) -> str:
    return re.sub(r"\s+", " ", texte.replace("’", "'")).strip()


def _corps(cle: str) -> str:
    texte = (APPORTES / f"{cle}.md").read_text(encoding="utf-8")
    return _plat(texte.split("\n---\n", 1)[1])


def _regime(code: str) -> dict:
    return yaml.safe_load((REGIMES / f"{code}.yaml").read_text(encoding="utf-8"))


@pytest.mark.parametrize("cle", [MEDECINS, PHARMACIENS])
def test_le_decret_est_transcrit_avec_son_adresse(cle):
    chemin = APPORTES / f"{cle}.md"
    assert chemin.is_file(), f"{cle} : pas de transcription"
    assert IDS[cle] in chemin.read_text(encoding="utf-8")


@pytest.mark.parametrize("cle", [MEDECINS, PHARMACIENS])
def test_le_regime_est_obligatoire_et_ses_prestations_aux_statuts(cle):
    corps = _corps(cle)
    assert "fonctionnant à titre obligatoire" in corps
    assert "est établi par les statuts de la section professionnelle" in corps


def test_la_cotisation_des_medecins_est_la_meme_pour_tous():
    """Article 2 du décret n° 49-579 : « la valeur moyenne sur le plan national
    du nombre d'actes professionnels » ; aucune part ne suit le revenu. La
    fiche de la CARMF le tient : un forfait chaque année, aucun taux, jusqu'à
    ce que le décret n° 83-618 ajoute 2 % en 1983."""
    assert "la valeur moyenne sur le plan national du nombre d'actes professionnels" in _corps(MEDECINS)
    avant_1983 = [p for p in _regime("carmf_complementaire")["cotisation"]
                  if p["du"] < dt.date(1983, 1, 1)]
    assert avant_1983 and avant_1983[0]["du"] == dt.date(1949, 1, 1)
    for p in avant_1983:
        assert p["taux_cotisation_retraite"] == 0, p["du"]
        assert p["cotisation_forfaitaire_euros"] > 0, p["du"]


def test_la_fiche_des_pharmaciens_dit_l_assiette_de_1949():
    """Article 2 du décret n° 49-580 : la cotisation « est assise sur la somme
    du prix de vente au public de certains médicaments […] et au salaire du
    pharmacien assistant ». La fiche de la CAVP disait qu'aucune rédaction de
    l'article 2 n'était lue avant 1978 : elle cite désormais l'originale, et
    dit pourquoi le forfait reconduit reste une estimation."""
    assert "prix de vente au public de certains médicaments" in _corps(PHARMACIENS)
    premiere = _regime("cavp_complementaire")["cotisation"][0]
    assert premiere["du"] == dt.date(1949, 1, 1)
    notes = _plat(premiere["notes"])
    assert PHARMACIENS in notes
    assert "prix de vente au public" in notes
    assert "aucune version de l'article 2" not in notes
