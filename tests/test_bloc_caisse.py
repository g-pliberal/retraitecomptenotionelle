"""Le bloc ``caisse`` d'un fichier de régime : la bulle de « Les régimes de retraite ».

Décidé par le propriétaire le 7 décembre 2026 (action 196, étude « une fiche
unique par régime ») : ce que la page « Les régimes de retraite » dit d'une caisse s'écrit
dans le fichier de son régime principal, à côté de ses règles, et non plus dans
``moteur/js/pages.js``. Les chiffres de la caisse restent dans leurs tableaux
annuels ; le calcul ne lit pas ce bloc. La RATP migre la première, en pilote :
sa bulle est celle que la page montrait le 7 décembre 2026, mot pour mot.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from retraite_notionnelle.donnees.caisses_du_site import bulles
from retraite_notionnelle.donnees.regimes import fiche_de_regime, fichiers_de_regimes
from retraite_notionnelle.web.site import disponible, rendre

RACINE = Path(__file__).resolve().parents[1]
DONNEES = RACINE / "data"


def test_la_ratp_porte_sa_bulle_dans_sa_fiche():
    caisse = fiche_de_regime(DONNEES, "ratp")["caisse"]
    assert caisse["ident"] == "ratp"
    assert caisse["court"] == "RATP"
    # Son titre est le nom du régime (lot 8, 23 décembre 2026).
    assert "nom" not in caisse
    assert caisse["famille"] == "special"
    assert caisse["pour"] == "Les agents embauchés avant septembre 2023."
    assert [t["id"] for t in caisse["textes"]] == [
        "LEGIARTI000048031379", "JORFTEXT000047445077"]


def test_la_bulle_de_la_ratp_n_est_plus_recopiee_dans_le_portage():
    pages = (RACINE / "moteur" / "js" / "pages.js").read_text(encoding="utf-8")
    assert not re.search(r"^  ratp: [{\[]$", pages, re.M)


def _depot(tmp_path: Path, caisse: dict) -> Path:
    dossier = tmp_path / "reference" / "regimes"
    dossier.mkdir(parents=True)
    fiche = {"code": "essai", "inventaire": {"couverture": "hors_champ"}, "caisse": caisse}
    (dossier / "essai.yaml").write_text(json.dumps(fiche, ensure_ascii=False), encoding="utf-8")
    return tmp_path


def test_un_champ_inconnu_du_bloc_caisse_est_refuse(tmp_path):
    racine = _depot(tmp_path, {"ident": "essai", "rang": 10, "couleur": "rouge"})
    with pytest.raises(ValueError, match="champs inconnus dans `caisse`"):
        fichiers_de_regimes(racine)


@pytest.mark.parametrize("champ, valeur", [("famille", "Régimes spéciaux"), ("role", "divers")])
def test_une_famille_ou_un_role_inconnu_est_refuse(tmp_path, champ, valeur):
    caisse = {"ident": "essai", "rang": 10, "famille": "special", champ: valeur}
    with pytest.raises(ValueError, match=f"`caisse.{champ}` inconnu"):
        fichiers_de_regimes(_depot(tmp_path, caisse))


def test_les_bulles_se_lisent_dans_les_fiches_rangees_par_rang():
    lues = bulles(DONNEES)
    assert lues["ratp"]["regime"] == "ratp"
    assert lues["ratp"]["nom"] == "Régime spécial de retraite du personnel de la RATP (CRP RATP)"
    assert lues["ratp"]["textes"][1] == [
        "loi n° 2023-270 du 14 avril 2023, article 1er : fermeture aux embauchés "
        "du 1er septembre 2023", "JORFTEXT000047445077"]
    rangs = [b["rang"] for b in lues.values()]
    assert rangs == sorted(rangs)


def test_le_paquet_porte_les_bulles():
    paquet = json.loads((RACINE / "moteur" / "donnees.json").read_text(encoding="utf-8"))
    assert paquet["bulles_des_caisses"] == bulles(DONNEES)


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_ratp_garde_sa_place_et_son_texte_sur_la_page():
    _, corps = rendre("/regimes")
    ordre = re.findall(r'data-vers="caisse-(\w+)"', corps)
    assert ordre.index("sncf") + 1 == ordre.index("ratp") == ordre.index("cnieg") - 1
    ratp = corps[corps.index('id="caisse-ratp"'):corps.index('id="caisse-cnieg"')]
    ratp = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", ratp))
    assert "Régime spécial de retraite du personnel de la RATP (CRP RATP)" in ratp
    assert "Les agents embauchés avant septembre 2023." in ratp
    assert "Fermée aux embauchés depuis septembre 2023" in ratp
    assert "R. 711-1" in ratp


# Étape B (7 décembre 2026) : les 45 autres bulles quittent `pages.js` pour la
# fiche de leur régime, mot pour mot, à leur rang. Un `fait` qui compte nomme
# ses chiffres par des codes entre accolades, que la page remplit.


def test_le_portage_ne_porte_plus_aucune_bulle():
    pages = (RACINE / "moteur" / "js" / "pages.js").read_text(encoding="utf-8")
    assert "TEXTE_DES_CAISSES" not in pages
    assert "TEXTES_DES_CAISSES" not in pages


def test_les_89_bulles_sont_dans_les_fiches_de_leur_regime():
    lues = bulles(DONNEES)
    assert len(lues) == 89
    assert list(lues)[:3] == ["cnav", "agirc_arrco", "caisse_francais_etranger"]
    assert len({b["rang"] for b in lues.values()}) == 89
    cnav = fiche_de_regime(DONNEES, "regime_general")["caisse"]
    assert cnav["ident"] == "cnav"
    assert cnav["gere_par"] == "la Cnav"
    assert cnav["textes"][0]["id"] == "LEGIARTI000023035688"
    assert lues["fpe"]["gerePar"] == "le SRE (DGFiP)"
    assert fiche_de_regime(DONNEES, "ieg")["caisse"]["ident"] == "cnieg"


def test_un_fait_qui_compte_nomme_ses_chiffres():
    lues = bulles(DONNEES)
    assert "{part.non_finance} € sur 100 de ses dépenses" in lues["cnracl"]["fait"]
    assert lues["ircantec"]["fait"] == "{ans_de_reserves} ans de pensions en réserve."
    assert set(lues["cavp"]["fait"]) == {"si_plus_de_retraites_que_de_cotisants", "sinon"}


@pytest.mark.skipif(not disponible(), reason="node absent")
def test_la_page_remplit_les_codes_des_chiffres():
    _, corps = rendre("/regimes")
    fiches = corps[corps.index('id="caisse-cnav"'):]
    assert not re.search(r"\{[a-z_.]+\}", fiches)
    cnracl = corps[corps.index('id="caisse-cnracl"'):corps.index('id="caisse-ircantec"')]
    assert re.search(r"\d+ € sur 100 de ses dépenses", re.sub(r"<[^>]+>", " ", cnracl))
