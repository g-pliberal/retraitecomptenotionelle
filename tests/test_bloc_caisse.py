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
import yaml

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
    ratp = fiche_de_regime(DONNEES, "ratp")
    assert ratp["population"] == "Les agents embauchés avant septembre 2023."
    assert [t["id"] for t in ratp["inventaire"]["textes"] if t.get("fiche")] == [
        "LEGIARTI000048031379", "JORFTEXT000047445077", "JORFTEXT000019103570"]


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


def test_les_109_bulles_sont_dans_les_fiches_de_leur_regime():
    lues = bulles(DONNEES)
    assert len(lues) == 109
    assert list(lues)[:3] == ["cnav", "agirc_arrco", "caisse_francais_etranger"]
    assert len({b["rang"] for b in lues.values()}) == 109
    cnav = fiche_de_regime(DONNEES, "regime_general")["caisse"]
    assert cnav["ident"] == "cnav"
    assert cnav["gere_par"] == "la Cnav"
    assert lues["cnav"]["textes"][0][1] == "LEGIARTI000023035688"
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


# Lot 8 de l'évaluation du dossier GPT (23 décembre 2026) : un taux, un âge ou
# un montant que la règle porte ne se tape pas dans la phrase, qui le lit.


def test_une_phrase_lit_dans_la_regle_le_nombre_qu_elle_cite():
    brut = fiche_de_regime(DONNEES, "cipav_complementaire")["caisse"]["droits"]
    assert "{regle.cotisation.1.taux_cotisation_retraite} %" in brut
    lue = bulles(DONNEES)["cipav"]["droits"]
    # 11 % sous le plafond, 21 % au-delà : décret n° 2025-1076 du 10 novembre 2025.
    assert "11 %" in lue and "21 %" in lue
    assert "{" not in lue
    # Un montant au centime garde ses deux décimales (Pcv des dentistes, 2026).
    assert "1 648,76 €" in bulles(DONNEES)["asv_chirurgiens_dentistes"]["droits"]
    assert "6,10 €" in bulles(DONNEES)["asv_sages_femmes"]["calcul"]


def test_une_phrase_suit_la_ligne_en_vigueur_de_sa_regle():
    from retraite_notionnelle.donnees.caisses_du_site import phrase_ecrite

    fiche = {"cotisation": [{"du": "2020-01-01", "tranche": 1, "taux": 0.08},
                            {"du": "2026-01-01", "tranche": 1, "taux": 0.0875},
                            {"du": "2026-01-01", "tranche": 2, "taux": 0.2}]}
    assert phrase_ecrite("{regle.cotisation.1.taux} % puis {regle.cotisation.2.taux} %",
                         fiche) == "8,75 % puis 20 %"
    # Une ligne écrite d'avance attend son tour.
    d_avance = {**fiche, "caisse": {"relue": {"le": "2025-12-23"}}}
    assert phrase_ecrite("{regle.cotisation.1.taux} %", d_avance) == "8 %"
    with pytest.raises(ValueError, match="cotisation.3.taux"):
        phrase_ecrite("{regle.cotisation.3.taux} %", fiche)


def test_aucun_nombre_de_la_regle_n_est_retape_dans_une_phrase():
    """Un taux de cotisation ou une valeur du point retapé se périme le jour où
    la règle change : la phrase le lit."""
    from retraite_notionnelle.donnees.caisses_du_site import ligne_en_vigueur, nombre_ecrit

    fautes = []
    for chemin, fiche in fichiers_de_regimes(DONNEES):
        caisse = fiche.get("caisse", {})
        for bloc, champ, unite in (("cotisation", "taux_cotisation_retraite", " %"),
                                   ("cotisation", "cotisation_forfaitaire_euros", " €"),
                                   ("servi", "valeur_point_euros", " €"),
                                   ("liquidation", "taux_plein", " %"),
                                   ("liquidation", "age_ouverture", " ans")):
            for tranche in {l.get("tranche", 1) for l in fiche.get(bloc) or []}:
                valeur = ligne_en_vigueur(fiche, bloc, tranche).get(champ)
                if not valeur:
                    continue
                ecrit = nombre_ecrit(valeur, unite) + unite
                for cle in ("droits", "calcul", "argent", "fait"):
                    if re.search(rf"(?<![\d,]){re.escape(ecrit)}", str(caisse.get(cle, ""))):
                        fautes.append(f"{chemin.name}, {cle} : {ecrit}")
    assert not fautes


def test_la_valeur_du_point_de_la_rco_est_la_derniere_publiee():
    """La seule valeur de point que `valeurs_point.csv` porte et qu'une phrase tape."""
    import csv

    with (DONNEES / "reference" / "regimes" / "valeurs_point.csv").open(encoding="utf-8") as lu:
        lignes = [l for l in csv.DictReader(x for x in lu if not x.startswith("#"))
                  if (l["regime"], l["mesure"]) == ("msa_rco", "valeur_service")]
    derniere = max(lignes, key=lambda l: int(l["annee"]))
    valeur = f"{float(derniere['valeur']):.4f}".replace(".", ",")
    assert f"{valeur} € en {derniere['annee']}" in bulles(DONNEES)["msa_rco"]["calcul"]


# « Quand une règle change, sa phrase doit avoir été relue depuis » : la fiche
# des agriculteurs disait encore, en décembre 2026, le calcul d'avant 2026.


def test_une_regle_qui_change_demande_de_relire_sa_phrase():
    from retraite_notionnelle.donnees.caisses_du_site import empreinte_de_la_regle

    ligne = {"du": "2020-01-01", "taux_plein": 0.5, "notes": "lue"}
    fiche = {"liquidation": [{"du": "1990-01-01", "au": "2020-01-01", "taux_plein": 0.4}, ligne]}
    lue = empreinte_de_la_regle(fiche, "2026-12-23")
    # Un taux corrigé, une période nouvelle, une couverture qui change : à relire.
    for change in ({"liquidation": [{**ligne, "taux_plein": 0.75}]},
                   {"liquidation": [ligne, {"du": "2027-01-01", "taux_plein": 0.5}]},
                   {**fiche, "inventaire": {"couverture": "partiel", "manque": "le minimum"}}):
        assert empreinte_de_la_regle(change, "2026-12-23") != lue
    # Une note, une période close avant la relecture : la phrase n'en dit rien.
    assert empreinte_de_la_regle({"liquidation": [{**ligne, "notes": "relue"}]}, "2026-12-23") == lue


def test_chaque_fiche_a_ete_relue_depuis_que_sa_regle_a_change():
    from retraite_notionnelle.donnees.caisses_du_site import empreinte_de_la_regle

    fautes = []
    for _, fiche in fichiers_de_regimes(DONNEES):
        if "caisse" not in fiche:
            continue
        relue = fiche["caisse"].get("relue") or {}
        if relue.get("regle") != empreinte_de_la_regle(fiche, str(relue.get("le", ""))):
            fautes.append(fiche["code"])
    assert not fautes, (
        "la règle de ces régimes a changé depuis la relecture de leur fiche : "
        "python scripts/relire_fiche.py <régime> montre la règle et les phrases ; "
        f"les corriger au besoin, puis relancer avec --relue. {fautes}")


def test_relire_une_fiche_y_inscrit_la_relecture(tmp_path):
    import subprocess
    import sys

    from retraite_notionnelle.donnees.caisses_du_site import empreinte_de_la_regle

    source = next(c for c, f in fichiers_de_regimes(DONNEES) if f["code"] == "ratp")
    copie = tmp_path / source.name
    copie.write_text(source.read_text(encoding="utf-8").replace(
        "taux_plein: 0.75", "taux_plein: 0.7"), encoding="utf-8")
    script = [sys.executable, str(DONNEES.parent / "scripts" / "relire_fiche.py"), str(copie)]
    montre = subprocess.run(script, capture_output=True, text=True, check=True).stdout
    assert "À RELIRE" in montre and "taux_plein: 0.7" in montre and "calcul" in montre
    subprocess.run([*script, "--relue", "--le", "2027-01-05"], capture_output=True, check=True)
    fiche = yaml.safe_load(copie.read_text(encoding="utf-8"))
    assert str(fiche["caisse"]["relue"]["le"]) == "2027-01-05"
    assert fiche["caisse"]["relue"]["regle"] == empreinte_de_la_regle(fiche, "2027-01-05")


# Étape C (23 décembre 2026) : un régime écrit ses textes une fois, dans sa
# ligne d'inventaire ; ceux que sa fiche cite y portent `fiche`. Jusque-là, un
# test comparait les deux listes à leurs 22 premiers signes, et « code de la
# sécurité sociale » lui suffisait.


def test_chaque_fiche_cite_des_textes_de_sa_ligne_d_inventaire():
    lues = {bulle["regime"]: bulle for bulle in bulles(DONNEES).values()}
    for _, fiche in fichiers_de_regimes(DONNEES):
        textes = fiche["inventaire"]["textes"]
        cites = [t for t in textes if "fiche" in t]
        assert all(set(t) <= {"reference", "id", "fiche"} for t in textes), fiche["code"]
        if "caisse" not in fiche:
            assert not cites, fiche["code"]
            continue
        assert cites, fiche["code"]
        # `fiche: true` cite la référence telle quelle ; une phrase la dit autrement.
        assert all(t["fiche"] is True or len(t["fiche"]) > 10 for t in cites), fiche["code"]
        assert lues[fiche["code"]]["textes"] == [
            [t["reference"] if t["fiche"] is True else t["fiche"], t.get("id")] for t in cites]


def test_aucun_regime_n_ecrit_deux_fois_le_meme_texte():
    """Le même identifiant, ou le même numéro, deux fois pour le même article :
    un décret entier et l'un de ses articles sont deux textes, deux rédactions
    d'un article aussi, chacune sous son identifiant."""
    ouvre = re.compile(r"(?:loi|décret|ordonnance|délibération)(?: organique)? n° ([\d-]+)")
    vise = re.compile(r"(?:\barticles? |\b[LRD]\. ?)([\w-]+)")
    fautes = []
    for _, fiche in fichiers_de_regimes(DONNEES):
        vus = []
        for texte in fiche["inventaire"]["textes"]:
            numero, article = ouvre.match(texte["reference"]), vise.search(texte["reference"])
            lu = (texte.get("id"), numero and numero[1], article and article[1])
            for autre in vus:
                meme_id = lu[0] and lu[0] == autre[0]
                meme_numero = lu[1] and lu[1] == autre[1] and not (lu[0] and autre[0])
                if (meme_id or meme_numero) and lu[2] == autre[2]:
                    fautes.append((fiche["code"], texte["reference"]))
            vus.append(lu)
    assert not fautes


@pytest.mark.parametrize("bloc, champ", [("caisse", "textes"), ("caisse", "pour"),
                                         ("inventaire", "population")])
def test_un_second_exemplaire_est_refuse(tmp_path, bloc, champ):
    racine = _depot(tmp_path, {"ident": "essai", "rang": 10})
    chemin = racine / "reference" / "regimes" / "essai.yaml"
    fiche = json.loads(chemin.read_text(encoding="utf-8"))
    fiche[bloc][champ] = "redit"
    chemin.write_text(json.dumps(fiche), encoding="utf-8")
    with pytest.raises(ValueError, match=f"champs inconnus dans `{bloc}`"):
        fichiers_de_regimes(racine)


def test_la_population_d_un_regime_ne_s_ecrit_qu_une_fois():
    """Le modèle, l'inventaire et la fiche du site lisent la même phrase ; ce
    qu'il faut savoir de plus est aux `notes` du régime."""
    from retraite_notionnelle.donnees.regimes import CatalogueRegimes, charger_inventaire

    dites = {fiche["code"]: " ".join(fiche["population"].split())
             for _, fiche in fichiers_de_regimes(DONNEES)}
    assert all(0 < len(dite) <= 200 for dite in dites.values()), [
        code for code, dite in dites.items() if not 0 < len(dite) <= 200]
    assert {l.code: l.population for l in charger_inventaire(DONNEES)} == dites
    for bulle in bulles(DONNEES).values():
        assert bulle["pour"] == dites[bulle["regime"]]
    for regime in CatalogueRegimes(DONNEES):
        assert regime.population == dites[regime.code]


# Étape B, fin (23 décembre 2026) : où lire les effectifs d'une caisse se dit
# dans sa fiche (`caisse.chiffres`), et non plus dans le code.


def test_chaque_fiche_dit_ou_lire_ses_effectifs_ou_pourquoi_ils_manquent():
    for _, fiche in fichiers_de_regimes(DONNEES):
        if "caisse" in fiche:
            assert ("chiffres" in fiche["caisse"]) != ("effectifs_manquent" in fiche["caisse"]), (
                fiche["code"])
    from retraite_notionnelle.donnees.caisses_du_site import caisses_de_la_page

    lues = {c.ident: c for c in caisses_de_la_page(DONNEES)}
    assert list(lues) == list(bulles(DONNEES))
    assert (lues["mines"].suivi, lues["mines"].code) == ("cor", "canssm")
    assert lues["cnav"].tete == ("CAISSE", "CAISSE")
    assert lues["rci"].observe_par_le_cor == 2022
    assert not lues["crpcen"].courbe_du_cor
    # Sans code à elle, une caisse prend celui de son régime.
    assert (lues["seita"].suivi, lues["seita"].code) == ("ccss", "seita")
    assert (lues["sudac"].suivi, lues["sudac"].code) == ("caisse", "sudac")
    assert lues["retrep"].suivi is None


@pytest.mark.parametrize("chiffres", [{"suivi": "insee"}, {"suivi": "cor", "cotisant": "x"}])
def test_un_chiffre_que_le_chargeur_ne_connait_pas_est_refuse(tmp_path, chiffres):
    from retraite_notionnelle.donnees.caisses_du_site import caisses_de_la_page

    with pytest.raises(ValueError, match="caisse.chiffres"):
        caisses_de_la_page(_depot(tmp_path, {"ident": "essai", "rang": 10, "chiffres": chiffres}))


def test_une_ligne_ecrite_d_avance_qui_entre_en_vigueur_se_signale():
    import importlib.util

    chemin = RACINE / "scripts" / "relire_fiche.py"
    spec = importlib.util.spec_from_file_location("relire_fiche", chemin)
    relire = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(relire)
    fiche = {"cotisation": [{"du": "2020-01-01", "au": "2027-01-01", "taux": 0.08},
                            {"du": "2027-01-01", "taux": 0.09}],
             "caisse": {"relue": {"le": "2026-12-23"}, "calcul": "Rien.",
                        "droits": "Une cotisation de {regle.cotisation.1.taux} %."}}
    assert relire.nombres_depasses(fiche, "2026-12-31") == []
    assert relire.nombres_depasses(fiche, "2027-01-01") == ["droits"]
