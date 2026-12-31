"""Du résultat du simulateur aux fiches des régimes, et retour.

Lot 8 de l'évaluation du dossier GPT (action 196, 23 décembre 2026) : le
statut est dans le simulateur, les régimes ont leur page, et les fiches relient
les deux. Le résultat nomme le RÉGIME, sa caisse à côté ; un ancien régime mène
à la fiche de celui qui l'a repris, et se range sous sa ligne.
"""

from __future__ import annotations

import html
import re
from pathlib import Path
from urllib.parse import parse_qsl

import pytest
import yaml

from facade import Carriere, Simulateur
from retraite_notionnelle.donnees.caisses_du_site import bulles
from retraite_notionnelle.donnees.regimes import fichiers_de_regimes
from retraite_notionnelle.types_du_pont.carriere import Metier
from retraite_notionnelle.web.site import disponible, rendre

DONNEES = Path(__file__).resolve().parents[1] / "data"
sans_node = pytest.mark.skipif(not disponible(), reason="node absent")

#: Les premiers mots d'un nom d'ORGANISME : ce que le lecteur lisait à la
#: place de son régime dans 23 des 88 lignes que le simulateur calcule.
ORGANISME = re.compile(
    r"^(L'|La |Les )?(Association|Caisses?|Institution|Union|Organisation|"
    r"Établissement|Fonds|Assurance retraite|MSA)\b")

#: Salariée du privé née en 1975, embauchée en 1995 : l'Arrco, sa tranche 2
#: quand le salaire l'atteint, puis l'Agirc-Arrco depuis 2019.
SALARIEE = {"naissance": "1975", "sexe": "F", "debut": "20", "liquidation": "64",
            "statut": "salarie_prive_non_cadre", "unite_revenu": "moyen", "salaire": "2"}


def _fiches() -> dict[str, dict]:
    return {fiche["code"]: fiche for _, fiche in fichiers_de_regimes(DONNEES)}


def _texte(corps: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", corps)))


def _tableau(corps: str, titre: str) -> str:
    debut = corps.index(titre)
    return corps[debut:corps.index("</table>", debut)]


def test_chaque_regime_porte_le_nom_du_regime_et_non_de_sa_caisse():
    fautes = {code: fiche["nom"] for code, fiche in _fiches().items()
              if ("liquidation" in fiche or "caisse" in fiche) and ORGANISME.match(fiche["nom"])}
    assert not fautes
    titres = {ident: b["nom"] for ident, b in bulles(DONNEES).items()
              if ORGANISME.match(b["nom"])}
    assert not titres


def test_une_fiche_sans_titre_a_elle_prend_le_nom_de_son_regime():
    fiches = _fiches()
    assert "nom" not in fiches["ratp"]["caisse"]
    assert bulles(DONNEES)["ratp"]["nom"] == fiches["ratp"]["nom"]


@sans_node
def test_le_resultat_mene_a_la_fiche_de_chaque_regime():
    tableau = _tableau(rendre("/simuler", SALARIEE)[1], "de quoi votre pension actuelle est faite")
    liens = re.findall(r'<a href="([^"]*#caisse-(\w+)[^"]*)"', tableau)
    assert {ident for _, ident in liens} == {"cnav", "agirc_arrco"}
    assert all("regimes/" in adresse for adresse, _ in liens)
    _, regimes = rendre("/regimes")
    assert all(f'id="caisse-{ident}"' in regimes for _, ident in liens)


@sans_node
def test_une_seule_ligne_pour_la_complementaire_et_ses_anciens_regimes_derriere_un_clic():
    tableau = _tableau(rendre("/simuler", SALARIEE)[1], "de quoi votre pension actuelle est faite")
    anciens = re.search(r'<details class="anciens">.*?</details>', tableau, re.S)
    assert anciens
    dedans, dehors = _texte(anciens.group(0)), _texte(tableau.replace(anciens.group(0), ""))
    assert "Retraite complémentaire des salariés (Arrco)" in dedans
    assert "(Arrco)" not in dehors and "tranche 2" not in dehors
    assert dehors.count("Agirc-Arrco") == 1
    # La ligne est la somme des siennes, au centime.
    euros = r"(\d[\d   ]*,\d\d) €"
    nombre = lambda t: float(re.sub(r"[   ]", "", t).replace(",", "."))  # noqa: E731
    ligne = dehors[dehors.index("Agirc-Arrco"):]
    parts = [nombre(m) for m in re.findall(r": " + euros, dedans)]
    assert len(parts) == 3
    assert nombre(re.search(euros, ligne).group(1)) == pytest.approx(sum(parts), abs=0.001)


@sans_node
def test_un_ancien_regime_seul_garde_son_nom_et_dit_qui_l_a_repris():
    """Parti en 2005, un non-cadre ne touchait que l'Arrco : la ligne le dit, et
    mène à la fiche de l'Agirc-Arrco."""
    corps = rendre("/simuler", {**SALARIEE, "naissance": "1945", "debut": "20",
                                "liquidation": "60", "salaire": "0.8"})[1]
    tableau = _tableau(corps, "de quoi votre pension actuelle est faite")
    ligne = re.search(r'<a href="[^"]*#caisse-agirc_arrco[^"]*">([^<]+)</a>(.*?)</small>',
                      tableau, re.S)
    assert ligne and ligne.group(1) == "Retraite complémentaire des salariés (Arrco)"
    assert "repris par : Agirc-Arrco" in _texte(ligne.group(2))


@sans_node
def test_les_quatre_systemes_groupent_aussi_la_complementaire():
    corps = rendre("/simuler", SALARIEE)[1]
    debut = corps.index("Les quatre systèmes, régime par régime")
    tableau = corps[debut:corps.index("</table>", debut)]
    assert "(Arrco)" not in _texte(tableau)
    detail = corps[corps.index("</table>", debut) + 8:]
    detail = detail[:detail.index("</table>")]
    assert '<details class="anciens">' in detail
    assert "Retraite complémentaire des salariés (Arrco)" in _texte(detail)


@sans_node
def test_tout_regime_calcule_mene_a_une_fiche():
    """Les régimes sans fiche ont tous un repreneur qui en a une, au bout de
    leur chaîne : la Cancava par le RSI, l'UNIRS par l'Arrco."""
    fiches = _fiches()
    avec = {b["regime"] for b in bulles(DONNEES).values()}
    for code, fiche in fiches.items():
        if "liquidation" not in fiche:
            continue
        courant = code
        while courant not in avec:
            courant = fiches[courant].get("integre_dans")
            assert courant, f"{code} ne mène à aucune fiche"


# Ce que le simulateur calcule de chaque régime, et une situation à simuler.

#: Ce que la fiche dit, selon la couverture du régime dans l'inventaire.
DIT = {
    "modelise": "Le simulateur calcule la pension de ce régime, à toutes les époques.",
    "partiel": "Le simulateur calcule ce régime en partie.",
    "routage": "Le simulateur le calcule par un autre régime.",
    "a_modeliser": "Le simulateur ne le calcule pas encore.",
    "prestation": "Le simulateur calcule cette prestation, servie à côté de la pension.",
    "hors_champ": "Le simulateur ne le calcule pas.",
}


def _fiches_du_site() -> dict[str, tuple[str, dict]]:
    """L'ancre de chaque fiche, le code de son régime et ce qu'il porte."""
    return {f["caisse"]["ident"]: (code, f) for code, f in _fiches().items() if "caisse" in f}


def test_un_regime_que_le_simulateur_ne_calcule_pas_en_entier_dit_ce_qui_manque():
    """Et lui seul. Le 28 décembre 2026, la liste disait « calculés en entier »
    le régime général, les salariés agricoles, la RAFP et les électriciens et
    gaziers, quand leur fiche disait ce que le simulateur n'y compte pas."""
    fautes = [code for code, fiche in _fiches_du_site().values()
              if ("simulateur" in fiche["caisse"])
              != (fiche["inventaire"]["couverture"] != "modelise")]
    assert not fautes


def test_un_regime_calcule_en_entier_n_a_aucune_regle_a_lui_qui_manque():
    """Une règle d'un seul régime, que le dépôt a lue et ne calcule pas encore :
    ainsi du compte épargne-temps que le fonctionnaire verse à la RAFP. Aucun
    nom n'est exigé : la règle qu'on nommait, le salaire minimal des
    électriciens et gaziers, se calcule depuis le 31 décembre 2026."""
    siennes = set()
    for chemin in sorted((DONNEES / "reference" / "regles").glob("*.yaml")):
        regle = yaml.safe_load(chemin.read_text(encoding="utf-8"))
        if regle.get("etat") in ("pas_encore_modelisee", "manquante") and len(regle.get("regimes") or []) == 1:
            siennes.update(regle["regimes"])
    assert siennes
    fiches = _fiches()
    assert not [code for code in siennes
                if fiches[code]["inventaire"]["couverture"] == "modelise"]


def test_une_fiche_ne_dit_pas_absent_ce_que_le_simulateur_calcule():
    """Le 28 décembre 2026, deux fiches disaient absentes des règles calculées
    depuis des semaines : l'assurance volontaire du salarié expatrié, et la
    pension de la veuve d'un pasteur ou d'un rabbin d'Alsace-Moselle. Les
    montants sont essayés par ``tests/js/assurance-volontaire.test.js`` et
    ``tests/test_cultes_alsace_moselle.py``."""
    def etat(regle: str) -> str:
        chemin = DONNEES / "reference" / "regles" / f"{regle}.yaml"
        return yaml.safe_load(chemin.read_text(encoding="utf-8"))["etat"]

    def absent(code: str, bloc: str, champ: str) -> str:
        return " ".join(_fiches()[code][bloc][champ].split())

    # L. 742-1, 3° : le salarié expatrié ; les autres assurés volontaires, non.
    assert etat("assurance_volontaire_salaries_hors_de_france") == "approchee"
    assert etat("assurance_volontaire_parent_charge_de_famille") == "pas_encore_modelisee"
    assert ("l'assurance volontaire, sauf celle des salariés expatriés,"
            in absent("regime_general", "caisse", "simulateur"))
    # Loi locale du 15 novembre 1909, article 11 : la veuve est servie,
    # l'orphelin ne l'est pas.
    assert etat("cultes_alsace_moselle_reversion") == "approchee"
    for bloc, champ in (("caisse", "simulateur"), ("inventaire", "manque")):
        phrase = absent("cultes_alsace_moselle", bloc, champ)
        assert "orphelins" in phrase and "réversion" not in phrase, champ


@sans_node
def test_chaque_fiche_dit_ce_que_le_simulateur_calcule():
    _, corps = rendre("/regimes")
    for ident, (code, fiche) in _fiches_du_site().items():
        debut = corps.index(f'id="caisse-{ident}"')
        bloc = _texte(corps[debut:corps.index('class="caisse-textes"', debut)])
        couverture = fiche["inventaire"]["couverture"]
        assert DIT[couverture] in bloc, code
        if "simulateur" in fiche["caisse"]:
            assert _texte(fiche["caisse"]["simulateur"]) in bloc, code


@sans_node
def test_une_prestation_que_le_moteur_sert_ne_passe_pas_pour_non_calculee():
    """Le 26 décembre 2026, la fiche du RETREP disait encore « Le simulateur ne
    le calcule pas encore », et celle des contrôleurs aériens qu'il ne savait pas
    servir une prestation temporaire : il sert les deux depuis le 4 décembre."""
    s = Simulateur()

    def servies(statut, naissance, entree, depart, **options):
        return {p.regime for p in s.scenario_actuel.calculer(Carriere.depuis_parcours(
            annee_naissance=naissance, sexe="F", metiers=[Metier(statut, entree, 1.0)],
            age_liquidation=depart, macro=s.macro, **options)).prestations_temporaires}

    # Maîtresse née en 1949, partie à 60 ans ; contrôleuse aérienne née en 1966,
    # radiée à 52 ans.
    regimes = (servies("maitre_enseignement_prive", 1949, 28.0, 60.0,
                       mois_naissance=1, jour_naissance=15)
               | servies("icna", 1966, 30.0, 52.0, mois_naissance=4))
    assert regimes == {"retrep", "atc_icna"}
    assert regimes == {code for code, fiche in _fiches().items()
                       if fiche["inventaire"]["couverture"] == "prestation"}


def _exemples() -> dict[str, str]:
    """Le lien « à simuler » de chaque fiche qui en a un."""
    _, corps = rendre("/regimes")
    exemples = {}
    for ident in _fiches_du_site():
        debut = corps.index(f'id="caisse-{ident}"')
        bloc = corps[debut:corps.index('class="caisse-textes"', debut)]
        lien = re.search(r'<a class="caisse-exemple" href="([^"]+)"', bloc)
        if lien:
            exemples[ident] = html.unescape(lien.group(1))
    return exemples


@sans_node
def test_chaque_fiche_calculee_mene_a_une_situation_ou_son_regime_sert_une_pension():
    """Le lien d'une fiche ouvre une carrière qui y a droit : le simulateur la
    calcule, et son régime y paie. Qui n'est pas calculé n'a pas de lien."""
    exemples = _exemples()
    fiches = _fiches_du_site()
    calculees = {ident for ident, (_, f) in fiches.items() if "liquidation" in f}
    routees = {"micro_entrepreneurs", "elus_locaux_ircantec"}
    assert set(exemples) == calculees | routees
    for ident, adresse in exemples.items():
        chemin, requete = adresse.split("#")
        assert chemin.endswith("simuler/"), ident
        _, corps = rendre("/simuler", dict(parse_qsl(requete)))
        code = fiches[ident][0]
        if ident in routees:
            assert "de quoi votre pension actuelle est faite" in corps, ident
            continue
        resultats = html.unescape(corps[corps.index("Les résultats complets en JSON"):])
        servi = re.search(rf'"regime": "{code}",\s*"montant": ([\d.e+]+)', resultats)
        assert servi and float(servi.group(1)) > 1, (ident, adresse)


# Quatre détails relus le 23 décembre 2026.


@sans_node
def test_un_repreneur_ou_l_on_n_a_pas_cotise_dit_qui_il_a_repris():
    """Salarié agricole né en 1951, artisan à 52 ans, parti à 63 ans : ses parts
    de la Cancava et du RSI se rangent au régime général, où il n'a pas cotisé."""
    corps = rendre("/simuler", {
        "naissance": "1951", "sexe": "H", "debut": "20", "liquidation": "63",
        "statut": "salarie_agricole", "metier2_debut": "52", "metier2_statut": "artisan",
        "metier2_salaire": "1", "unite_revenu": "moyen", "salaire": "1"})[1]
    debut = corps.index("Les quatre systèmes, régime par régime")
    tableau = corps[debut:corps.index("</table>", debut)]
    ligne = re.search(r'#caisse-cnav[^"]*">[^<]+</a>(.*?)</small>', tableau, re.S)
    assert ligne and "a repris : " in _texte(ligne.group(1))
    assert "indépendants" in _texte(ligne.group(1))


@sans_node
def test_la_caisse_s_ecrit_apres_un_deux_points_et_ne_repete_pas_le_nom():
    _, regimes = rendre("/regimes")
    assert "gestion : CPSTI" in _texte(regimes[:regimes.index('id="caisse-')])
    situation = {"naissance": "1960", "sexe": "F", "debut": "25", "liquidation": "66",
                 "unite_revenu": "moyen", "salaire": "1"}
    artisan, liberal = (
        _texte(_tableau(rendre("/simuler", {**situation, "statut": statut})[1],
                        "de quoi votre pension actuelle est faite"))
        for statut in ("artisan", "profession_liberale"))
    assert "indépendants gestion : CPSTI" in artisan
    # « (CIPAV) » dit déjà « Cipav ».
    assert "(CIPAV)" in liberal and "gestion :" not in liberal


@sans_node
def test_la_saisie_et_la_methode_disent_que_les_rachats_ne_comptent_pas():
    """La règle `rachats_et_versements` n'est pas modélisée : qui a racheté des
    trimestres le lit avant de calculer. Le jour où elle le sera, la phrase part."""
    regle = yaml.safe_load((DONNEES / "reference" / "regles" / "rachats_et_versements.yaml")
                           .read_text(encoding="utf-8"))
    assert regle["etat"] == "pas_encore_modelisee"
    formulaire = rendre("/simuler")[1]
    formulaire = formulaire[formulaire.index('id="simulateur"'):]
    lisible = _texte(re.sub(r'<span class="bulle"[^>]*popover>.*?</span>', " ",
                            formulaire[:formulaire.index("</form>")], flags=re.S))
    assert "Rachats de trimestres non comptés" in lisible
    assert "versements pour la retraite" in _texte(formulaire)
    assert "rachats de trimestres" in _texte(rendre("/methode")[1])


# Un régime que le simulateur ne calcule pas se dit là où l'on choisit son métier.
#
# Le 28 décembre 2026, le propriétaire demande si le simulateur et la liste des
# régimes sont cohérents. La liste disait qu'un régime manque ; le simulateur
# laissait le salarié d'avocat choisir « salarié du privé » sans lui dire que sa
# retraite Kerialis n'est pas comptée.

#: Sous chaque métier du menu, les régimes non calculés de ceux qui le
#: choisiraient, faute d'y trouver le leur ; chacun sous le nom de sa bulle.
NON_CALCULES = {
    "salarie_prive_non_cadre": ["Salariés d'avocats", "Employés d'huissiers",
                                "Journaux officiels"],
    "salarie_prive_cadre": ["Salariés d'avocats", "Employés d'huissiers",
                            "Journaux officiels"],
    "salarie_agricole": ["Salariés agricoles, supplément", "Organismes agricoles, supplément"],
    "marin": ["Pilotes maritimes"],
    "fonctionnaire_etat": ["Personnel de l'Assemblée nationale", "Personnel du Sénat"],
    "elu_local_affilie_en_1992": ["Élus du Pacifique"],
    "parlementaire": ["Parlement européen"],
    "artisan": [],
}


def _avertissement(corps: str, menu: str = "statut") -> tuple[str, list[str]]:
    """Ce qu'on lit sous le menu d'un métier, et les fiches où ses liens mènent."""
    debut = corps.index(f'<div id="{menu}-non-calcules"')
    bloc = corps[debut:corps.index("</div></div>", debut)] + "</div>"
    vus = "".join(re.findall(r'<div data-statuts="[^"]*">(.*?)</div>', bloc, re.S))
    texte = re.sub(r"\s", " ", html.unescape(re.sub(r"<[^>]+>", "", vus)))
    return texte, re.findall(r"#caisse-(\w+)", vus)


@sans_node
def test_tout_regime_ouvert_que_le_simulateur_ne_calcule_pas_avertit_sous_un_metier():
    """Ni un régime fermé, ni une part d'un autre, ni une prestation ; et jamais
    un régime que le simulateur calcule."""
    menu = re.search(r'<select id="statut".*?</select>', rendre("/simuler")[1], re.S).group(0)
    metiers = set(re.findall(r'<option value="([^"]+)"', menu))
    for code, fiche in _fiches_du_site().values():
        avertis = fiche["caisse"].get("statuts_avertis", [])
        ouvert = fiche["caisse"].get("role") in (None, "renvoi")
        manque = fiche["inventaire"]["couverture"] in ("a_modeliser", "hors_champ")
        assert bool(avertis) == (ouvert and manque), code
        assert set(avertis) <= metiers, code


@sans_node
@pytest.mark.parametrize("statut, manquants", NON_CALCULES.items())
def test_le_simulateur_avertit_sous_le_metier_dont_un_regime_manque(statut, manquants):
    texte, _ = _avertissement(rendre("/simuler", {**SALARIEE, "statut": statut})[1])
    s = "s" if len(manquants) > 1 else ""
    assert texte == (f"Régime{s} non calculé{s} : {' ; '.join(manquants)}." if manquants else "")


@sans_node
def test_l_avertissement_mene_a_la_fiche_de_chaque_regime():
    _, liens = _avertissement(rendre("/simuler", SALARIEE)[1])
    assert liens == ["kerialis", "carco", "journaux_officiels"]
    _, regimes = rendre("/regimes")
    assert all(f'id="caisse-{ident}"' in regimes for ident in liens)


@sans_node
def test_chaque_periode_de_la_carriere_a_son_avertissement():
    corps = rendre("/simuler", {**SALARIEE, "statut": "artisan", "metier2_debut": "2005-01",
                                "metier2_statut": "marin", "metier2_salaire": "1"})[1]
    assert _avertissement(corps) == ("", [])
    assert _avertissement(corps, "metier2_statut") == (
        "Régime non calculé : Pilotes maritimes.", ["pilotes_maritimes"])


@sans_node
@pytest.mark.parametrize("page", ["/simuler", "/"])
def test_l_exemple_que_personne_n_a_choisi_n_avertit_de_rien(page):
    """Les lignes y sont, masquées : le script de la page montre celle du métier
    choisi au premier geste (``tests/test_ecrans.py``)."""
    corps = rendre(page)[1]
    assert _avertissement(corps) == ("", [])
    assert '<div data-statuts="marin" hidden>' in corps
