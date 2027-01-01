"""Rejeu des droits par version, date d'effet et réserves de conversion."""
import csv
import json
from pathlib import Path

import pytest

RACINE = Path(__file__).resolve().parents[1]
NOTE = RACINE / "docs" / "mesures" / "197" / "2026-12-30-trajectoire-droits"


@pytest.fixture(scope="module")
def audit():
    with pytest.MonkeyPatch.context() as chemins:
        chemins.syspath_prepend(str(RACINE / "scripts"))
        import diagnostic_droits_trajectoire

        yield diagnostic_droits_trajectoire


def _lire(nom):
    with NOTE.with_name(f"{NOTE.name}-{nom}.csv").open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def test_deux_versions_du_meme_code_de_cas_ne_signifient_pas_deux_carrieres_identiques(audit):
    mesures = _lire("cas")
    quantites = _lire("quantites")
    sources = {}
    for temoin in audit.TEMOINS:
        document = json.loads(temoin.read_text(encoding="utf-8"))
        cle = document["commit"][:7]
        sources[cle] = document["cas"]
        lignes = [l for l in mesures if l["commit"] == cle]
        details = [l for l in quantites if l["commit"] == cle]
        assert [l["cas"] for l in lignes] == sorted(document["cas"])
        assert [l["depart"] for l in lignes] == [
            c["trajectoire"]["liquidation"]["date"] for _, c in sorted(document["cas"].items())]
        for champ in ("accords", "ecarts"):
            assert sum(int(l[champ]) for l in lignes) == sum(int(l[champ]) for l in details)
        assert all(not l["ecart_total_pct"] for l in lignes if l["depart"][:4] > "2026")
    ancien, recent = sources.values()
    commun = ancien.keys() & recent.keys()
    assert len(commun) == 75
    assert sum(ancien[c]["requete"] == recent[c]["requete"] for c in commun) == 2


def test_retrait_des_reports_et_des_reserves_sans_double_compte(audit):
    doc = json.loads(audit.comparaison.TEMOIN.read_text(encoding="utf-8"))
    mesure = json.loads(audit.comparaison.REFERENCE.read_text(encoding="utf-8"))
    cas = {l["cas"]: l for l in audit.lignes(doc, mesure)}
    assert cas["cor_10_1964"]["champ_total"] == "report_base"
    assert cas["cor_10_1964"]["caisses_differees_r"] == "Rafp"
    assert cas["cor_10_1964"]["reserves_conversion"]
    assert cas["cor_8_1955"]["champ_total"] == "autre_date_ou_capital"
    assert cas["cor_3_1964"]["champ_total"] == "conversion"
    assert cas["rg_cadre"]["champ_total"] == "restreint"
    assert cas["cor_10_1970"]["champ_total"] == "hors_montants"
    assert sum(l["champ_total"] == "restreint" for l in cas.values()) == 35
    del mesure["cas"]["cor_10_1964"]["quantites"]["pension_totale"]["autre_date"]
    with pytest.raises(ValueError, match="base"):
        list(audit.lignes(doc, mesure))


def test_un_ecart_attendu_de_points_n_est_pas_un_accord_a_un_demi_pour_cent(audit):
    doc = {"commit": "abc"}
    v = {"cas": {"cas": {"quantites": {
        "points_arrco": {"statut": "concorde", "ecart": -0.22},
        "points_agirc_arrco": {"statut": "concorde", "ecart": 0.005},
        "minimum": {"statut": "concorde", "ecart": 0},
    }}}}
    q = {ligne["quantite"]: ligne for ligne in audit.quantites(doc, v)}
    assert q["points_arrco"]["accords"] == 1
    assert q["points_arrco"]["points_aa_a_0_5_pct"] == 0
    assert q["points_agirc_arrco"]["points_aa_a_0_5_pct"] == 1
    assert q["minimum"]["points_aa_a_0_5_pct"] == ""


def test_les_points_des_carrieres_simples_de_la_version_3_sont_au_taux_moyen(audit):
    """Refaire les points sur les mêmes salaires, au taux moyen du témoin : ceux de
    TRAJECTOiRE, et les nôtres depuis le 1er janvier 2027. La mesure du 30 décembre
    2026, gardée telle quelle, disait les nôtres au taux obligatoire : aucun des 33
    comptes à un demi-point près (action 194).

    Reprendre la sélection du contrôle de la version 1. Une seule tranche,
    sans Agirc, ni chômage, ni AVPF, ni année partagée. Les noms de caisse
    peuvent contenir des espaces en version 3. Depuis 2019, TRAJECTOiRE garde
    la moyenne des entreprises restées au-dessus du taux unique, 6,61 %, et le
    dépôt prend ce taux, 6,20 % : il en a jusqu'à 1,1 % de moins.
    """
    import test_trajectoire as droit

    temoin = json.loads(audit.comparaison.TEMOIN.read_text(encoding="utf-8"))
    parametres = droit._parametres(temoin)
    achats = {}
    for ligne in temoin["parametres_trajectoire"]["valeur_achat"]:
        annee, *nom, prix = ligne.split()
        achats.setdefault(" ".join(nom), {})[int(annee)] = float(prix.split("=")[1])

    observations = _lire("points")
    assert len(observations) == 33
    assert all(abs(float(l["ecart_individuel_pct"])) > 0.5 for l in observations)
    ecarts = [l for l in observations if abs(float(l["ecart_cout_pct"])) > 0.5]
    assert len(ecarts) == 13
    assert {l["cas"].split("_")[1] for l in ecarts} == {"1", "3", "4", "10"}
    saisies = droit.Saisies()
    controles = []
    for code, cas in temoin["cas"].items():
        points = cas["trajectoire"]["points"]
        if (not points or points.keys() - {"Arrco", "Agirc-Arrco"} or cas.get("requete_reserves")
                or code.startswith(("cor_1_", "cor_3_", "cor_4_", "cor_10_", "rg_cadre"))
                or not droit.montants_confrontes(cas)):
            continue
        moyen = unique = 0.0
        for an, revenu, *_ in droit._annees_cnav(cas):
            tarifs = achats["Arrco" if an < 2019 else "Agirc-Arrco"]
            assiette = min(revenu, parametres[an]["pss"])
            prix = tarifs[max(a for a in tarifs if a <= an)]
            moyen += assiette * parametres[an]["txCotARRCOsalempl_t1"] / prix
            unique += assiette * parametres[an][
                "txCotARRCOsalempl_t1" if an < 2019 else "txCotMIN_ARRCOsalempl_t1"] / prix
        depot = droit.mesures_du_depot(saisies, cas["requete"])
        simules = sum(p for r, p in depot["points"].items() if r in droit.COMPLEMENTAIRES)
        assert sum(points.values()) == pytest.approx(moyen, rel=0.005), code
        assert simules == pytest.approx(unique, rel=0.005), code
        assert 0.988 < simules / sum(points.values()) < 1.002, code
        ligne, = [l for l in observations if l["cas"] == code]
        assert float(ligne["points_cout"]) == pytest.approx(moyen, rel=0.005)
        assert float(ligne["points_individuel"]) < 0.9 * simules
        controles.append(code)
    assert len(controles) == 14


def test_le_rejeu_du_cadre_rejoint_le_reglage_de_projection(audit):
    """Avant 2019, le simulateur et la page Coût ont les mêmes points : la moyenne des
    entreprises. La mesure du 30 décembre 2026 les disait à 20 % l'un de l'autre."""
    document = json.loads(audit.comparaison.TEMOIN.read_text(encoding="utf-8"))
    document["cas"] = {c: document["cas"][c] for c in ("rg_cadre", "cor_3_1964")}
    points = [{k: str(v) for k, v in ligne.items()} for ligne in audit.points(document)]
    assert [l["regime"] for l in points] == ["agirc_arrco", "arrco", "agirc"]
    mesures = [l for l in _lire("points") if l["cas"] in document["cas"]]
    fixes = ("cas", "regime", "points_trajectoire", "points_cout", "ecart_cout_pct")
    assert [[l[c] for c in fixes] for l in points] == [[l[c] for c in fixes] for l in mesures]
    for avant, apres in zip(mesures, points):
        individuel, cout = float(apres["points_individuel"]), float(apres["points_cout"])
        assert float(avant["points_individuel"]) < 0.88 * cout, apres["regime"]
        if apres["regime"] == "agirc_arrco":     # né en 1964 : le taux unique depuis 2019
            assert 0.98 * cout < individuel < cout
        else:
            assert individuel == pytest.approx(cout, rel=1e-6), apres["regime"]
