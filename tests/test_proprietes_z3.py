"""Le contrôle Z3 des propriétés du droit (action 194) : ce qu'il trouve, ce
qu'il excuse, et qu'il avertit sans bloquer.

`scripts/proprietes_z3.py` pose à Z3 des questions sur les fiches du droit —
la durée requise, l'âge légal, l'âge du taux plein, la carrière longue, la
pension du régime général avec sa décote, sa proratisation et sa surcote, la
couverture des dates de toutes les fiches datées — et rend, pour chaque
propriété fausse, un cas chiffré. Les baisses que la loi a voulues, lues au
texte, sont déclarées dans `tests/cliquets_de_justesse/proprietes_attendues.yaml`,
chacune avec sa source : le contrôle ne montre que les vraies surprises.

Les règles qu'il interroge sont écrites une fois, en Python, pour deux usages
(`scripts/regles_z3/`) : exécutées, elles sont comparées au moteur ; données à
Z3, elles deviennent des questions. Z3 (`z3-solver`) n'est installé que par le
workflow `.github/workflows/proprietes.yml` (`.[z3]`) : sans lui, les tests qui
l'emploient se sautent, et la suite complète n'en dépend pas.
"""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import pytest
import yaml

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts"))

ATTENDUS = RACINE / "tests" / "cliquets_de_justesse" / "proprietes_attendues.yaml"
WORKFLOW = RACINE / ".github" / "workflows" / "proprietes.yml"


def _attendus() -> list[dict]:
    return yaml.safe_load(ATTENDUS.read_text(encoding="utf-8"))["attendus"]


@pytest.fixture(scope="module")
def regles():
    """Les modules des règles, Z3 installé ; et ce que le moteur garde au code."""
    pytest.importorskip("z3")
    from regles_z3 import controle, duree, moteur, questions
    extrait = moteur.extraire(RACINE)
    return controle, duree, questions, extrait


# --------------------------------------------------------------- sans Z3
def test_chaque_cas_attendu_dit_sa_propriete_sa_nature_et_sa_source():
    attendus = _attendus()
    for a in attendus:
        assert {"propriete", "nature", "titre", "cas", "source"} <= set(a), a
        assert a["nature"] in {"legal", "ecart_connu"}, a
        assert str(a["source"]).strip(), a
        assert a["cas"], a
    # Les baisses que la loi a voulues, vérifiées au texte (consigne du 21 novembre 2026).
    legaux = " ".join(a["titre"] for a in attendus if a["nature"] == "legal")
    for mot in ("suspension", "décembre 1942", "160 trimestres", "juillet 2011"):
        assert mot in legaux, mot
    # Le 160 opposé aux nés avant 1900 du 28 août 1993 à 2003 est corrigé (150,
    # R. 351-45, II, écart A8 du 4 décembre 2026) : plus rien à excuser.
    assert not any("avant 1900" in a["titre"] for a in attendus)


def test_le_controle_tourne_a_part_apres_la_suite_et_n_echoue_pas_sur_une_surprise():
    texte = WORKFLOW.read_text(encoding="utf-8")
    flux = yaml.safe_load(texte)
    declencheurs = flux[True]          # « on », que YAML lit comme un booléen
    assert "push" not in declencheurs
    assert declencheurs["workflow_run"]["workflows"] == ["Tests"]
    assert "workflow_dispatch" in declencheurs
    etapes = [e for travail in flux["jobs"].values() for e in travail["steps"]]
    lancer = [e for e in etapes if "scripts/proprietes_z3.py" in e.get("run", "")]
    assert lancer, "le workflow ne lance pas le contrôle"
    # 1, une surprise : un avertissement, la course reste verte ; au-delà, le contrôle a cassé.
    assert '[ "$issue" -le 1 ]' in lancer[0]["run"]
    assert "::warning" in texte or "--github" in lancer[0]["run"]
    assert any("'.[dev,z3]'" in e.get("run", "") for e in etapes)
    # La suite complète n'installe pas Z3 : ses tests s'y sautent.
    assert "z3" not in (RACINE / ".github" / "workflows" / "tests.yml").read_text(encoding="utf-8")


# --------------------------------------------------------------- avec Z3
def test_une_faute_de_frappe_dans_la_duree_requise_est_une_surprise_chiffree(regles):
    controle, duree, questions, extrait = regles
    versions = duree.lire_versions(RACINE)
    v = next(v for v in versions if v["id"] == "loi_de_2023")
    # 168 au lieu de 170 pour les nés en 1963 : la faute de l'essai du 21 novembre.
    v["table"] = [(a, b, 168 if (a, t) == (1963 * 12, 170) else t) for (a, b, t) in v["table"]]
    props = {p.id: p for p in questions.de_la_duree(versions, extrait["durees_avant_le_decret"])}
    r = controle.verifier(props["duree.naitre_plus_tard"], _attendus())
    assert r.statut == "surprise"
    (cas, *_) = r.surprises
    assert cas["champs"]["ne_apres"].startswith("1963-"), cas
    assert "168" in cas["texte"], cas


def test_un_cas_attendu_n_excuse_que_ses_propres_contre_exemples(regles):
    controle, duree, questions, extrait = regles
    versions = duree.lire_versions(RACINE)
    props = {p.id: p for p in questions.de_la_duree(versions, extrait["durees_avant_le_decret"])}
    prop = props["duree.naitre_plus_tard"]
    attendus = _attendus()
    r = controle.verifier(prop, attendus)
    assert r.statut == "attendue", r.surprises
    exemples = {a["titre"]: ex for a, ex in r.attendus}
    decembre = next(ex for t, ex in exemples.items() if "décembre 1942" in t)
    assert decembre["champs"]["date_effet"] == "2003-01-01"
    assert decembre["champs"]["ne_apres"] == "1942-12"
    # Sans les déclarations, la même propriété est une surprise.
    assert controle.verifier(prop, []).statut == "surprise"
    # Une déclaration que plus rien ne réalise se signale.
    faux = {"propriete": prop.id, "nature": "legal", "titre": "rien", "source": "aucune",
            "cas": {"date_effet": "1990-01-01", "ne_apres": "1950-01"}}
    r = controle.verifier(prop, attendus + [faux])
    assert [a["titre"] for a in r.disparus] == ["rien"]


def test_chaque_cas_attendu_nomme_une_propriete_du_controle_et_s_y_realise(regles):
    controle, _duree, questions, extrait = regles
    props = {p.id: p for p in questions.catalogue(RACINE, extrait)}
    for a in _attendus():
        assert a["propriete"] in props, a["propriete"]
        prop = props[a["propriete"]]
        assert set(a["cas"]) <= set(prop.champs), (a["titre"], sorted(prop.champs))
        assert controle.realise(prop, a) is not None, a["titre"]


def test_travailler_plus_longtemps_se_prouve_par_etapes(regles, monkeypatch):
    """« Partir plus tard en travaillant » et « un mois de plus depuis 2004 » :
    d'un bloc, Z3 ne répond pas en dix minutes. Facteur par facteur, le taux, la
    durée retenue et la surcote se prouvent en quelques secondes, et leur
    produit avec eux."""
    controle, _, questions, extrait = regles
    import z3
    from regles_z3.pension import Modele
    monkeypatch.setattr(controle, "DELAI_MS", 20_000)
    props = [p for p in questions.de_la_pension(Modele(RACINE, extrait)) if p.etapes]
    assert {p.id: controle.verifier(p, _attendus()).statut for p in props} == {
        "pension.partir_plus_tard_en_travaillant": "attendue",
        "pension.un_mois_de_plus_depuis_2004": "prouvee"}
    # Des carrières y répondent : sur un champ vide, tout se prouverait.
    for p in props:
        exclus = [z3.Not(controle.contrainte(p, a)) for a in _attendus() if a["propriete"] == p.id]
        champ = z3.Solver()
        champ.add(*p.hypotheses[:-1], *exclus)
        assert champ.check() == z3.sat, p.id


def test_une_surcote_perdue_ressort_malgre_les_etapes(regles):
    """La surcote annulée pour les départs depuis le 1er janvier 2009 : un mois
    de plus au travail coûte alors tout ce qu'elle avait donné, et le contrôle
    rend une carrière qui part de décembre 2008 à janvier 2009."""
    controle, _, questions, extrait = regles
    from regles_z3 import fiches
    from regles_z3.pension import Modele
    paquet = copy.deepcopy(fiches.charger(RACINE))
    derniere = fiches.versions_triees(paquet["surcote_regime_general"])[-1]
    assert derniere["bornes"]["liquidation.date_effet"] == ["2009-01-01", None]
    for ligne in derniere["parametres"]["lignes"]:
        ligne["taux"] = 0
    props = {p.id: p for p in questions.de_la_pension(Modele(RACINE, extrait, paquet=paquet))}
    r = controle.verifier(props["pension.un_mois_de_plus_depuis_2004"], _attendus(), maximum=1)
    assert r.statut == "surprise"
    assert r.surprises[0]["champs"]["depart"] == "2008-12", r.surprises
    assert r.surprises[0]["champs"]["report"] == "2009-01", r.surprises


def test_une_preuve_par_etapes_ne_cache_pas_un_contre_exemple(regles):
    """« Un nombre plus grand a un carré plus grand » : vrai des positifs, faux
    dès qu'un négatif est permis. Une étape fausse, ou des étapes qui ne
    suffisent pas à la conclusion, ne prouvent rien : le contrôle rend le
    contre-exemple, comme sans étapes."""
    controle, _, questions, _ = regles
    import z3
    x, y = z3.Ints("carre_x carre_y")

    def carre(plancher, etapes):
        return questions.Propriete(
            "essai.carre", "essai", [x >= plancher, y > x, y * y < x * x],
            {"x": (x, "entier"), "y": (y, "entier")}, lambda mod: "",
            etapes=etapes, termes=[x, y])

    positif, plus_grand = ("x n'est pas négatif", x >= 0), ("y est plus grand", y > x)
    assert controle.verifier(carre(0, [positif, plus_grand]), []).statut == "prouvee"
    for etapes in ([positif, plus_grand], [plus_grand], []):
        r = controle.verifier(carre(-3, etapes), [], maximum=1)
        assert r.statut == "surprise", etapes
        assert r.surprises[0]["champs"]["x"] < 0


def test_une_question_enlisee_se_repose_sous_une_autre_graine(regles, monkeypatch):
    """La même question répond en une seconde, ou pas en dix minutes, selon ce
    que Z3 a rangé avant elle : trois courses de la nuit du 1er janvier 2027 y
    ont passé leurs dix minutes, dont deux pour finir « indécises ». Un essai
    court resté sans réponse se repose sous une autre graine, et le délai
    entier ne revient qu'au dernier."""
    controle, _, questions, _ = regles
    import z3
    x = z3.Int("enlisee_x")
    prop = questions.Propriete("essai.enlisee", "essai", [x >= 0, x > 3],
                               {"x": (x, "entier")}, lambda mod: "")
    attendu = {"propriete": prop.id, "cas": {"x": [5, 7]}}
    repondre, regler, delais, graines = z3.Solver.check, z3.Solver.set, [], []
    enlisees = 1

    def note(solveur, cle, valeur):
        {"timeout": delais, "random_seed": graines}[cle].append(valeur)
        regler(solveur, cle, valeur)

    def repond_ou_s_enlise(solveur, *a):
        return z3.unknown if len(delais) <= enlisees else repondre(solveur, *a)

    monkeypatch.setattr(z3.Solver, "set", note)
    monkeypatch.setattr(z3.Solver, "check", repond_ou_s_enlise)
    assert controle.verifier(prop, [], maximum=1).statut == "surprise"
    assert len(set(graines)) == len(graines) == 2
    delais.clear()
    assert controle.realise(prop, attendu)["champs"]["x"] in (5, 6, 7)
    assert sum(delais) <= 60_000, "un exemple enlisé attend tout le délai"
    enlisees = 1_000
    delais.clear()
    assert controle.verifier(prop, [], maximum=1).statut == "indecise"
    assert delais[-1] == controle.DELAI_MS and sum(delais[:-1]) <= 60_000, delais


def test_la_comparaison_au_moteur_signale_un_ecart(regles):
    controle, duree, _questions, extrait = regles
    from regles_z3.calcul import Py
    rg = duree.regle(duree.lire_versions(RACINE), Py, extrait["durees_avant_le_decret"])
    lignes = [(1960 * 12, 20220101, rg(1960 * 12, 20220101)),
              (1963 * 12, 20250101, rg(1963 * 12, 20250101) + 1)]
    n, ecarts = controle.comparer(lambda g, d: rg(g, d), lignes)
    assert n == 2
    assert ecarts == [((1963 * 12, 20250101), lignes[1][2], lignes[1][2] - 1)]


def test_un_renvoi_de_regime_qui_ne_vaut_pas_au_jour_qu_il_cite_est_une_surprise(regles):
    """Les renvois des régimes, cités au jour de leur texte (note 0009, étape 4) :
    la ligne qui ouvre le renvoi vaut depuis le jour cité, ni avant ni après,
    et une seule ligne vaut chaque jour. Sur le dépôt, aucun contre-exemple
    qu'un cas attendu ne déclare ; sur une ligne coupée à l'année quand le
    texte coupe au 7 octobre 2012, le contre-exemple tombe entre les deux."""
    controle, _, questions, _ = regles
    props = {p.id: p for p in questions.des_renvois_des_regimes(RACINE)}
    cle = "renvoi.organic_avant_1973.age_ouverture_par_generation"
    assert cle in props, sorted(props)
    for p in props.values():
        assert controle.verifier(p, _attendus()).statut in {"prouvee", "attendue"}, p.id
    cite = {"age_ouverture_par_generation": {"id": "LEGIARTI000026474703", "depuis": "2012-10-07"}}
    lignes = [
        {"du": "2004-01-01", "au": "2013-01-01", "age_ouverture": 60},
        {"du": "2013-01-01", "age_ouverture_par_generation": "age_legal_par_generation",
         "textes": cite},
    ]
    (faux,) = questions.des_renvois_des_regimes(RACINE, [("fictif", lignes)])
    r = controle.verifier(faux, _attendus())
    assert r.statut == "surprise"
    jour = r.surprises[0]["champs"]["date_effet"]
    assert "2012-10-07" <= str(jour) < "2013-01-01", r.surprises


def test_la_premiere_ligne_d_un_regime_cite_le_texte_qui_le_cree(regles):
    """La première ligne d'un régime peut citer le texte qui l'institue : la
    CAVOM complémentaire cotise par classes « A compter du 1er janvier 1979 »
    (décret n° 79-265, article 1er). Avant elle, aucune ligne n'est due : ce
    n'est pas une surprise. Une ligne qui s'ouvre un jour trop tard en reste
    une, comme un trou entre deux lignes."""
    controle, _, questions, _ = regles
    cite = {"cotisation_par_classes": {"id": "JORFTEXT000000337677", "depuis": "1979-01-01"}}
    juste = [{"du": "1979-01-01", "au": "1980-01-01", "cotisation_par_classes": "f",
              "textes": cite},
             {"du": "1980-01-01", "cotisation_par_classes": "f"}]
    (prop,) = questions.des_renvois_des_regimes(RACINE, [("fictif", juste)])
    assert controle.verifier(prop, _attendus()).statut == "prouvee"
    tard = [{**juste[0], "du": "1979-01-02"}, juste[1]]
    (faux,) = questions.des_renvois_des_regimes(RACINE, [("fictif", tard)])
    r = controle.verifier(faux, _attendus())
    assert r.statut == "surprise"
    assert str(r.surprises[0]["champs"]["date_effet"]) == "1979-01-01", r.surprises
    trou = [juste[0], {**juste[1], "du": "1980-02-01"}]
    (faux,) = questions.des_renvois_des_regimes(RACINE, [("fictif", trou)])
    assert controle.verifier(faux, _attendus()).statut == "surprise"
