"""La prose du dépôt, confrontée au dépôt.

Le dépôt affirme deux mille cinq cents chiffres en prose, et une vingtaine
seulement étaient tenus par un test écrit exprès pour eux, un par un, après
coup — « 472 tests pour 485 », « 321 tests » puis « 390 », le paquet de
données. Chacun de ces tests répare une dérive constatée ; aucun n'empêche la
suivante, parce qu'il faut à chaque fois qu'un humain ait remarqué.

`scripts/verifier_prose.py` renverse la charge : c'est la prose qui porte, à
côté de chaque chiffre, la sonde qui le recalcule. Ce fichier-ci en fait une
obligation, et vérifie la mécanique elle-même — un contrôleur qui se tromperait
sur ce qu'est un chiffre serait pire qu'aucun contrôleur.

La distinction qui fonde tout est celle de l'ÉTAT et du RÉCIT. Le dépôt écrit
les deux dans les mêmes fichiers : « 263 Ko de modèle » est faux aujourd'hui et
était vrai du temps de Pyodide, une ligne plus haut. Corriger un chiffre de
récit serait réécrire l'histoire ; laisser dériver un chiffre d'état est ce qui
a donné « douze mille lignes » à un portage qui en fait 22 776. `zones.yaml`
tranche, section par section, et le cliquet fait que ce partage ne peut que
s'étendre.
"""

from __future__ import annotations

import json
import re
import importlib.util
import sys
from pathlib import Path

import pytest

from retraite_notionnelle import fabrique
from retraite_notionnelle.web.site import disponible

RACINE = Path(__file__).resolve().parents[1]
#: Ce que dit une sonde quand node manque : le pont vers le site
#: (``web/site.py``), ou le système, pour une sonde qui lance node elle-même.
SANS_NODE = ("node absent", "No such file or directory: 'node'")
#: Les mesures que seule la CI tient : la part des témoins que node retrouve
#: au bit près, et le pire écart, dépendent de la plateforme où il calcule —
#: 93,1 % sous Windows quand la CI, sous Linux, en comptait 93,0, en octobre
#: 2026. Le nombre de valeurs comparées, lui, n'en dépend pas.
PROPRES_A_LINUX = ("portage(identiques)", "portage(pire)")


def _charger():
    chemin = RACINE / "scripts" / "verifier_prose.py"
    specification = importlib.util.spec_from_file_location("verifier_prose", chemin)
    module = importlib.util.module_from_spec(specification)
    sys.modules["verifier_prose"] = module
    specification.loader.exec_module(module)
    return module


verifier_prose = _charger()


@pytest.fixture(scope="module")
def zonage():
    return verifier_prose.charger_zonage()


def controle_de_la_prose(zonage):
    """Les anomalies du contrôle de la prose. La fabrique vient de le passer, ou
    le passe au même moment (``fabrique.compare_ailleurs``) : le test se saute,
    car son étape « prose » échoue sur chaque anomalie qu'elle ne corrige pas."""
    if fabrique.compare_ailleurs("prose"):
        pytest.skip("la fabrique a contrôlé la prose, et rien n'a bougé depuis")
    return verifier_prose.controler(zonage, corriger=False)[0]


@pytest.fixture(scope="module")
def anomalies(zonage):
    """Les anomalies du contrôle de la prose, une fois par processus : quatre
    tests les lisent, et chaque contrôle recalculait les quatre cents mesures
    que la prose cite, près d'une minute sous Windows."""
    return controle_de_la_prose(zonage)


def tenue(derive, plateforme: str = sys.platform) -> bool:
    """Une dérive compte partout, sauf, hors de Linux, celle d'une mesure qui
    lui est propre : son échec n'y apprendrait rien, et la CI la tient."""
    return plateforme == "linux" or derive.mesure not in PROPRES_A_LINUX


# -- ce que le dépôt doit tenir ----------------------------------------------


def test_aucun_chiffre_ancre_n_a_derive(anomalies):
    """Chaque chiffre ancré est recalculé, et doit tomber juste.

    C'est le contrôle qui remplace les tests écrits un par un : là où un test
    tenait un chiffre et un seul, celui-ci tient tous ceux qu'on a ancrés, et
    le suivant sans rien écrire de plus que l'ancre. Hors de Linux, les mesures
    du portage propres à la plateforme ne comptent pas (``PROPRES_A_LINUX``).
    """
    derives = [a for a in anomalies if a.genre == "derive" and tenue(a)]
    assert not derives, "\n".join(
        f"{a.fichier}:{a.ligne}: {a.message}" for a in derives
    ) + "\n\nlancer : python scripts/verifier_prose.py --corriger"


def test_aucune_zone_d_etat_ne_porte_de_chiffre_nu(anomalies):
    """Une section déclarée « etat » décrit ce qui est vrai AUJOURD'HUI.

    Un chiffre nu y est une promesse que rien ne tient : c'est ainsi que la
    feuille de route a donné « plus de trois mille lignes » à un fichier qui en
    fait 4 251. La clause vaut aussi pour les chiffres écrits en toutes
    lettres, qui vieillissent exactement pareil et que l'ancre ne sait pas
    tenir — il faut les réécrire en chiffres.
    """
    nus = [a for a in anomalies if a.genre in ("nu", "lettres")]
    assert not nus, "\n".join(f"{a.fichier}:{a.ligne}: {a.message}" for a in nus)


def test_chaque_sonde_nommee_existe_et_repond(anomalies):
    """Une ancre qui nomme une sonde inconnue, ou un fichier disparu, échoue.

    Sans quoi l'ancre deviendrait décorative : le jour où le fichier qu'elle
    interroge est déplacé, elle cesserait de tenir quoi que ce soit en silence.
    """
    muettes = [a for a in anomalies if a.genre == "sonde"]
    if not disponible():
        # Une sonde qui lit le portage ou le texte du site ne répond que par
        # node : sans lui, elle se tait, et les autres restent tenues.
        muettes = [a for a in muettes
                   if not any(cause in a.message for cause in SANS_NODE)]
    assert not muettes, "\n".join(f"{a.fichier}:{a.ligne}: {a.message}" for a in muettes)


def test_zones_yaml_ne_declare_que_des_sections_qui_existent(anomalies):
    """Une section renommée doit être redéclarée, pas oubliée.

    C'est la mécanique d'`inventaire.yaml` : le catalogue et le document se
    tiennent l'un l'autre, et le divorce est une erreur, jamais un silence.
    """
    orphelines = [a for a in anomalies if a.genre == "section"]
    assert not orphelines, "\n".join(f"{a.fichier}: {a.message}" for a in orphelines)


def test_la_prose_que_la_fabrique_vient_de_controler_ne_se_recontrole_pas(monkeypatch):
    """L'étape « prose » de la fabrique est ce contrôle même : elle corrige les
    chiffres qui ont dérivé, et refuse toute autre anomalie. De front avec elle,
    et tant que rien n'a bougé depuis, le refaire coûtait six minutes à une
    tranche sans mémoire (mesure du 28 décembre 2026)."""
    for genre in ("nu", "lettres", "sonde", "section"):
        une = verifier_prose.Anomalie("README.md", 1, genre, "dit pour l'exemple")
        monkeypatch.setattr(verifier_prose, "controler", lambda *_, une=une, **__: ([une], []))
        monkeypatch.setattr(sys, "argv", ["verifier_prose.py", "--corriger"])
        assert verifier_prose.main() == 1, genre
        monkeypatch.delenv(fabrique.SANS_MEMOIRE, raising=False)
        monkeypatch.setenv(fabrique.DE_FRONT, "1")
        with pytest.raises(pytest.skip.Exception):
            controle_de_la_prose(None)
        monkeypatch.setenv(fabrique.SANS_MEMOIRE, "1")
        assert controle_de_la_prose(None) == [une]


def test_les_deux_cliquets_ne_remontent_jamais(zonage):
    """Ce qui fait avancer le dépôt sans qu'on y pense.

    Deux compteurs, dans `zones.yaml`, qui ne peuvent que décroître : les
    sections dont personne n'a encore dit ce qu'elles affirment, et les
    chiffres qui portent l'aveu `a_verifier`. Une section nouvelle dans un
    fichier non déclaré fait monter le premier et le test échoue jusqu'à ce
    qu'on ait tranché. Le jour où les deux tombent à zéro, plus un chiffre du
    dépôt n'est un souvenir.
    """
    anomalies = verifier_prose.controler_cliquet(zonage)
    assert not anomalies, "\n".join(a.message for a in anomalies)


def test_ce_qui_est_tenu_l_est_par_un_test_qui_le_lit(zonage):
    """Ni ancré ni gelé, un document `tenu` n'a que son test.

    Le parcours de présentation suit les pages, et `tests/test_parcours.py`,
    qui les rend, est tout ce qui le tient. Un `tenu` sans test, ou par un
    test qui ne le nomme pas, ne serait plus tenu par rien : la conservation
    le gèle alors comme un récit, et ce test dit pourquoi.
    """
    anomalies = verifier_prose.controler_tenus(zonage)
    assert not anomalies, "\n".join(f"{a.fichier}: {a.message}" for a in anomalies)


def test_un_tenu_que_son_test_ne_lit_pas_est_refuse(tmp_path, monkeypatch):
    """Le test nommé est un fichier `tests/test_*.py`, que la suite joue, et
    il nomme le document ; un test nommé pour un document où rien n'est
    `tenu` est un divorce."""
    monkeypatch.setattr(verifier_prose, "RACINE", tmp_path)
    (tmp_path / "tests").mkdir()
    (tmp_path / "scripts").mkdir()
    for chemin in ("tests/test_guide.py", "tests/guide.py", "scripts/test_guide.py"):
        (tmp_path / chemin).write_text("GUIDE = 'docs/guide.md'\n", encoding="utf-8")
    (tmp_path / "tests" / "test_autre.py").write_text("AUTRE = 'docs/autre.md'\n",
                                                      encoding="utf-8")

    def fautes(regle: dict) -> list[str]:
        zonage = verifier_prose.Zonage({"fichiers": {"docs/guide.md": regle}})
        return [a.message for a in verifier_prose.controler_tenus(zonage)]

    assert fautes({"defaut": "tenu", "test": "tests/test_guide.py"}) == []
    assert fautes({"defaut": "etat", "sections": {"Le parcours": "tenu"},
                   "test": "tests/test_guide.py"}) == []
    assert fautes({"defaut": "recit"}) == []
    for regle in ({"defaut": "tenu"},
                  {"defaut": "tenu", "test": "tests/test_absent.py"},
                  {"defaut": "tenu", "test": "tests/guide.py"},
                  {"defaut": "tenu", "test": "scripts/test_guide.py"},
                  {"defaut": "tenu", "test": "tests/test_autre.py"},
                  {"defaut": "recit", "test": "tests/test_guide.py"}):
        assert len(fautes(regle)) == 1, regle


def test_tout_document_du_depot_est_declare(zonage):
    """Un document neuf ne peut pas entrer sans qu'on dise ce qu'il affirme."""
    connus = set(verifier_prose.documents(zonage))
    sur_disque = {"README.md", "CLAUDE.md"} | {
        c.relative_to(RACINE).as_posix()
        for dossier in (RACINE / "docs", RACINE / "docs" / "archives",
                        RACINE / "docs" / "limites", RACINE / "proposition",
                        RACINE / "proposition" / "docs")
        for c in dossier.glob("*.md")
    } | set(verifier_prose.consignes())
    assert not sur_disque - connus, (
        f"{sorted(sur_disque - connus)} : ajouter ces documents à "
        "data/reference/prose/zones.yaml, avec leur régime"
    )


def test_l_etape_prose_de_la_fabrique_lit_chaque_document(zonage):
    """« Juste après une régénération réussie, rien à refaire » : le contrôle
    des chiffres ancrés se saute tant que rien de ce que l'étape « prose » de
    la fabrique lit n'a changé (`test_aucun_chiffre_ancre_n_a_derive`). Un
    document hors de ses chemins dériverait donc sans que ce poste le voie :
    chacun y est, et une règle à portée de chemin aussi, qui loge sous
    `.claude/rules/` et non dans un dossier du dépôt (action 135,
    « `CLAUDE.md` sous 200 lignes »)."""
    lus = fabrique.ETAPES["prose"]
    for document in [*verifier_prose.documents(zonage), *verifier_prose.consignes(),
                     f"{verifier_prose.REGLES}/prose.md"]:
        assert any(document == chemin or document.startswith(f"{chemin}/")
                   for chemin in lus), document


def test_le_sommaire_des_limites_mene_a_chaque_partie():
    """Les limites tiennent en parties, une par fichier sous `docs/limites/`
    (action 135, étape 5 du contexte), et `docs/limites.md`, que le site et
    tout le dépôt citent, n'en garde que l'introduction et le sommaire. Une
    partie que le sommaire ne nomme pas serait introuvable pour qui suit un
    renvoi ; un lien vers une partie disparue ne mènerait nulle part ; une
    section écrite dans le sommaire referait, peu à peu, le fichier qu'aucune
    session ne pouvait lire en entier."""
    import re

    sommaire = (RACINE / "docs" / "limites.md").read_text(encoding="utf-8")
    liens = re.findall(r"^- \[(.+)\]\(limites/([\w.-]+\.md)\)$", sommaire, re.MULTILINE)
    parties = sorted(p.name for p in (RACINE / "docs" / "limites").glob("*.md"))
    assert sorted(nom for _, nom in liens) == parties, (
        "le sommaire de docs/limites.md et les fichiers de docs/limites/ ne "
        f"se répondent plus : {sorted(nom for _, nom in liens)} contre {parties}")
    for titre, nom in liens:
        premiere = (RACINE / "docs" / "limites" / nom).read_text(
            encoding="utf-8").split("\n", 1)[0]
        assert premiere == f"# {titre}", (
            f"docs/limites/{nom} s'ouvre sur « {premiere} », et le sommaire "
            f"l'annonce comme « {titre} »")
    sections = re.findall(r"^#{2,6} .*", sommaire, re.MULTILINE)
    assert not sections, (
        f"{sections} : une section des limites s'écrit dans sa partie, sous "
        "docs/limites/, et le sommaire ne garde que son lien")


# -- la mécanique elle-même --------------------------------------------------


def test_un_nombre_dans_du_code_n_est_pas_une_affirmation():
    """Les blocs et les incises de code portent des articles, des options et
    des sorties de programme : rien n'y est une affirmation, et tout y
    ressemble. Le masquage ne déplace aucun caractère, pour que les numéros de
    ligne restent justes."""
    texte = ("Le taux est de 18 %.\n"
             "`R. 351-9` et `--limite 20` n'affirment rien.\n"
             "```\n"
             "  pension  1 234 €\n"
             "```\n")
    masque = verifier_prose._nettoyer(texte)
    assert len(masque) == len(texte)
    assert [m.group(0) for m in verifier_prose.CHIFFRE.finditer(masque)] == ["18 %"]


def test_un_chiffre_coupe_par_un_retour_a_la_ligne_est_vu():
    """« plus de trois mille / lignes » enjambait la coupe, et passait entre
    les mailles — c'est exactement le chiffre qui avait vieilli de dix mille.
    Un blanc de paragraphe, en revanche, sépare deux phrases."""
    assert verifier_prose.CHIFFRE_LETTRES.search("plus de trois mille\nlignes)")
    assert verifier_prose.CHIFFRE.search("de 89\nrégimes")
    assert not verifier_prose.CHIFFRE.search("était 89\n\nlignes de plus")


def test_une_annee_n_est_pas_un_chiffre():
    """« de 1962 à 2070 » et « §5 bis » ne sont pas des affirmations chiffrées :
    sans unité, un nombre n'est pas une grandeur qui se périme."""
    for texte in ("de 1962 à 2070", "§5 bis", "l'article R. 351-45 II"):
        assert not verifier_prose.CHIFFRE.search(texte), texte


def test_une_correction_garde_la_typographie_du_chiffre_qu_elle_remplace():
    """Le dépôt écrit « 2874 » et « 10 615 » ; une correction qui changerait
    l'un en l'autre ferait un diff que personne ne veut relire."""
    ecrire = verifier_prose._ecrire_comme
    assert ecrire(2944, "2874") == "2944"
    assert ecrire(22776, "12 000") == "22 776"
    assert ecrire(79.5, "75,9") == "79,5"
    assert ecrire(-79.5, "−75,9") == "−79,5"


def test_un_nombre_en_lettres_s_ecrit_et_se_relit():
    """L'ancre écrit les lettres comme le dépôt, dans l'orthographe d'avant
    1990 — « soixante-deux », « vingt et un », « quatre-vingts », « quatre
    cent mille » —, et relit aussi les traits d'union de celle de 1990."""
    ecrire, lire = verifier_prose.en_lettres, verifier_prose.lettres_en_nombre
    attendus = {0: "zéro", 1: "un", 16: "seize", 17: "dix-sept", 21: "vingt et un",
                62: "soixante-deux", 71: "soixante et onze", 73: "soixante-treize",
                80: "quatre-vingts", 81: "quatre-vingt-un", 91: "quatre-vingt-onze",
                100: "cent", 200: "deux cents", 201: "deux cent un", 1000: "mille",
                80_000: "quatre-vingt mille", 400_000: "quatre cent mille"}
    assert {nombre: ecrire(nombre) for nombre in attendus} == attendus
    assert [n for n in [*range(3000), 71_080, 999_999] if lire(ecrire(n)) != n] == []
    assert (lire("vingt-et-un"), lire("deux-cents"), lire("Treize")) == (21, 200, 13)
    assert sorted(verifier_prose._MOTS_NOMBRE.split("|")) == sorted(verifier_prose._VALEURS_LETTRES)


def test_un_chiffre_en_lettres_s_ancre_comme_un_autre(monkeypatch):
    """« le statut dans la liste (soixante-deux) » : le menu en comptait 73 le
    18 octobre 2026, et rien ne le disait. L'ancre ne lisait que des chiffres,
    et le parcours écrit en lettres ses comptes, ses durées, ses points
    (action 163). Elle lit les lettres à la précision qu'elles se donnent —
    l'entier, la demie quand elles la disent —, et les récrit en lettres, la
    majuscule et l'unité gardées ; ce qui ne s'écrit pas en lettres se dit."""
    valeurs = {"statuts": 73.0, "report": 16.5, "points": 10.4, "lignes": 14.0,
               "age": 17.0, "solde": -3.0, "portage": 12_345.0}
    monkeypatch.setitem(verifier_prose.SONDES, "essai", lambda nom: valeurs[nom])
    texte = ("la liste (<!--chiffre:essai(statuts)-->soixante-deux<!--/-->), servie "
             "<!--chiffre:essai(report)-->seize ans et demi<!--/--> plus tard, avec "
             "<!--chiffre:essai(points)-->dix<!--/--> points de moins, sur "
             "<!--chiffre:essai(portage)~5%-->douze mille<!--/--> lignes. "
             "<!--chiffre:essai(lignes)-->Treize<!--/--> lignes, partie à "
             "<!--chiffre:essai(age)-->seize ans et demi<!--/-->, "
             "<!--chiffre:essai(solde)-->trois<!--/--> déficits.\n")
    corrige, derives = verifier_prose.verifier_ancres("exemple.md", texte)
    assert [d.mesure for d in derives] == ["essai(statuts)", "essai(lignes)", "essai(age)",
                                           "essai(solde)"]
    assert "ne s'écrit pas en lettres" in derives[-1].message
    assert corrige == texte.replace(
        "soixante-deux", "soixante-treize").replace("Treize", "Quatorze").replace(
        "partie à <!--chiffre:essai(age)-->seize ans et demi",
        "partie à <!--chiffre:essai(age)-->dix-sept ans")


def test_un_chiffre_deduit_de_deux_autres_s_ancre_sur_les_deux(monkeypatch):
    """« servie seize ans et demi plus tard » : 65 − 48,5, deux chiffres que le
    parcours ancre déjà, et la soustraction faite à la main ne les suivait pas
    (action 163). ``difference`` ôte la seconde sonde de la première ; une
    mesure qu'elle cite se calcule d'avance, avec les autres."""
    monkeypatch.setitem(verifier_prose.SONDES, "essai",
                        lambda nom: {"age": 65.0, "radiation": 48.5}[nom])
    assert verifier_prose.sonde_difference("essai:age;essai:radiation") == 16.5
    texte = ("<!--chiffre:difference(mesure:parametre?nom=a;valeur:x.json:b)-->dix<!--/--> "
             "et <!--chiffre:mesure(fiche?quoi=total)-->28<!--/-->\n")
    assert verifier_prose.mesures_citees(texte) == ["parametre?nom=a", "fiche?quoi=total"]


def test_un_proces_verbal_enclave_reste_gele():
    """« **Ce que ça a déplacé.** » ouvre, dans une action de la feuille de
    route, un paragraphe qui date : ses chiffres sont ceux du jour où l'action
    a été faite. Les rafraîchir serait réécrire l'histoire."""
    lignes = ["### 12. Une action", "", "Le catalogue compte 72 régimes.", "",
              "**Ce que ça a déplacé.** Le cumul passait de 75,9 % à 79,5 %.",
              "et la suite du paragraphe, toujours gelée", "",
              "Le texte d'après ne l'est plus."]
    geles = verifier_prose.paragraphes_geles(lignes, ["**Ce que ça a déplacé"])
    assert geles == {5, 6}


def test_une_dette_avouee_doit_dire_pourquoi():
    """`a_verifier` est l'aveu, pas l'échappatoire : sans raison lisible, ce ne
    serait qu'un moyen commode de faire taire le contrôle."""
    with pytest.raises(ValueError):
        verifier_prose.sonde_a_verifier("plus tard")
    assert verifier_prose.sonde_a_verifier(
        "le compte demande de lancer node --test") is None


def test_un_chiffre_tenu_ailleurs_nomme_un_test_qui_existe():
    """Sinon l'ancre survivrait au test qu'elle invoque, et ne tiendrait
    plus rien en silence."""
    assert verifier_prose.sonde_tenu("test_aucun_chiffre_ancre_n_a_derive") is None
    with pytest.raises(ValueError):
        verifier_prose.sonde_tenu("test_qui_n_a_jamais_existe")


def test_les_sondes_comptent_ce_qu_elles_disent_compter():
    """Le vocabulaire est fermé, et chacun de ses mots doit être juste."""
    assert verifier_prose.sonde_lignes("README.md") == len(
        (RACINE / "README.md").read_text(encoding="utf-8").splitlines())
    inventaire = "data/reference/regimes/inventaire.yaml:inventaire"
    total = verifier_prose.sonde_entrees(inventaire)
    calcules = verifier_prose.sonde_entrees(
        f"{inventaire}?couverture=modelise|partiel")
    assert 0 < calcules < total, "le filtre ne filtre rien"
    assert verifier_prose.sonde_poids("moteur/donnees.json") > 0


def test_la_somme_et_les_filtres_croises_comptent_ce_que_les_pages_comptent():
    """Ce que les pages Données et Avantages tirent du paquet, et que le
    parcours cite (action 163) : la somme des valeurs recontrôlées, série par
    série ; les dispositifs en vigueur, hors écarts structurels et sans date de
    fin, deux conditions qu'un filtre croise. Compté ici sur le paquet même."""
    import json

    paquet = json.loads((RACINE / "moteur" / "donnees.json").read_text(encoding="utf-8"))
    series = paquet["certification"]["series"].values()
    assert verifier_prose.sonde_somme(
        "moteur/donnees.json:certification.series.*.valeurs") == sum(
            int(trace["valeurs"]) for trace in series)
    avantages = paquet["avantages"]["avantages"]
    en_vigueur = [a for a in avantages
                  if a["famille"] != "ecarts_structurels" and a["fin"] is None]
    assert 0 < len(en_vigueur) < len(avantages)
    assert verifier_prose.sonde_entrees(
        "moteur/donnees.json:avantages.avantages?famille!=ecarts_structurels&fin=None"
    ) == len(en_vigueur)


#: Une page Simuler réduite à ce que la mesure ``simulateur`` en lit : la ligne
#: de référence, celle de la proposition, et le gain du salaire net jusqu'au
#: départ. Les chiffres sont posés à la main, avec les espaces fines du site.
PAGE_SIMULEE = """
<div class="scenario">
  <div class="entete">
    <span class="titre">1. Système de répartition actuel</span>
    <span class="montant">
      <span class="chiffre salaire"><span class="categorie">salaire</span>
        <span class="somme">3 840</span><span class="unite">€ net/mois</span></span>
      <span class="chiffre principal"><span class="categorie">retraite</span>
        <span class="somme">2 754</span><span class="unite">€ net/mois</span></span>
      <span class="chiffre finance"><span class="categorie">vraiment payé</span>
        <span class="somme">2 510</span><span class="unite">€ net/mois</span></span>
    </span>
  </div>
  <div class="glose">le droit en vigueur · écart au système actuel :
    <span class="discret">référence</span> · les recettes du système n'en paient
    que 91 %</div>
</div>
<div class="scenario">
  <div class="entete">
    <span class="titre">4. La proposition du Parti libéral français</span>
    <span class="montant">
      <span class="chiffre salaire"><span class="categorie">salaire</span>
        <span class="somme">4 137</span><span class="unite">€ net/mois</span>
        <span class="ecart">+297 € par mois</span></span>
      <span class="chiffre principal"><span class="categorie">retraite jusqu'à</span>
        <span class="somme">2 194</span><span class="unite">€ net/mois</span></span>
    </span>
  </div>
  <div class="glose">la proposition · écart au système actuel :
    <strong>-20,4 %</strong> · les recettes du système couvrent ce montant 1,1 fois</div>
</div>
<h2 id="salaire-net">Et pendant que vous cotisez</h2>
<p>Sur les 13 années qui vous séparent de la retraite : +48 886 € en euros de 2026.</p>
"""


def test_le_simulateur_se_mesure_comme_la_page_l_affiche(monkeypatch):
    """Les carrières du parcours, ancrées sur ce que la page Simuler affiche
    (action 163) : ligne par ligne, la pension, le salaire, ce que les recettes
    paient et l'écart au système actuel ; puis le gain du salaire net. La page
    est ici posée à la main ; la saisie lui passe telle quelle, et elle ne se
    rend qu'une fois pour toutes les mesures d'une même saisie."""
    from functools import lru_cache

    from retraite_notionnelle.web import site

    mesures = verifier_prose._mesures()
    demandes = []

    def rendre(chemin, requete=None):
        demandes.append((chemin, requete))
        return "Simuler", PAGE_SIMULEE

    monkeypatch.setattr(site, "rendre", rendre)
    monkeypatch.setattr(mesures, "_page_simulee",
                        lru_cache(maxsize=None)(mesures._page_simulee.__wrapped__))

    def mesurer(reglages: str) -> float:
        return mesures.mesurer(f"simulateur?{reglages}&naissance=1975-01-01&montants=net")

    assert mesurer("systeme=1") == 2754
    assert mesurer("systeme=1&quoi=salaire") == 3840
    assert mesurer("systeme=1&quoi=finance") == 2510
    assert mesurer("systeme=1&quoi=financee") == 91
    assert mesurer("systeme=4&quoi=pension") == 2194
    assert mesurer("systeme=4&quoi=ecart") == -20.4
    assert mesurer("systeme=4&quoi=gain") == 297
    assert mesurer("quoi=gain_cumule") == 48886
    assert mesurer("quoi=annees") == 13
    assert demandes == [("/simuler", {"naissance": "1975-01-01", "montants": "net"})]
    # Ce que la page n'affiche pas ne se mesure pas.
    for absent in ("systeme=1&quoi=ecart", "systeme=4&quoi=financee", "systeme=2"):
        with pytest.raises(ValueError):
            mesurer(absent)


#: Les repères d'une page, réduits à ce que la mesure ``repere`` en lit : trois
#: fiches de tête, dont une sans précision, puis une fiche hors d'eux. Les
#: chiffres sont posés à la main, avec les espaces fines du site.
PAGE_REPERES = (
    '<div class="fiches reperes">'
    '<div class="fiche"><div class="valeur">422 Md €</div>'
    '<div class="etiquette">Versé aux retraités en 2025</div>'
    '<div class="precision">à 17,3 millions de personnes</div></div>'
    '<div class="fiche"><div class="valeur">33 %</div>'
    '<div class="etiquette">Promis au-delà de ce que VOS cotisations achèteraient</div></div>'
    '<div class="fiche"><div class="valeur">5,1 Md €</div>'
    '<div class="etiquette">Manquant</div>'
    '<div class="precision">1,2 % de la facture</div></div>'
    '</div>\n'
    '<div class="fiches"><div class="fiche"><div class="valeur">999 €</div>'
    '<div class="etiquette">Plus bas sur la page</div></div></div>\n'
)


def test_les_reperes_d_une_page_se_mesurent_comme_elle_les_affiche(monkeypatch):
    """Les trois chiffres en tête des pages Coût et Pourquoi changer, que le
    parcours fait lire dans l'ordre (action 163) : la valeur d'une fiche, ou
    le premier nombre de sa précision, par son rang. La page se rend une fois
    pour toutes ses fiches ; une fiche qu'elle n'a pas, ou une précision qui
    lui manque, se disent plutôt que de rendre un autre chiffre."""
    from functools import lru_cache

    from retraite_notionnelle.web import site

    mesures = verifier_prose._mesures()
    demandes = []

    def rendre(chemin, requete=None):
        demandes.append((chemin, requete))
        return "Coût", PAGE_REPERES

    monkeypatch.setattr(site, "rendre", rendre)
    monkeypatch.setattr(mesures, "_page", lru_cache(maxsize=None)(mesures._page.__wrapped__))

    def mesurer(reglages: str) -> float:
        return mesures.mesurer(f"repere?chemin=/cout&{reglages}")

    assert mesurer("rang=1") == 422
    assert mesurer("rang=1&quoi=precision") == 17.3
    assert mesurer("rang=2") == 33
    assert mesurer("rang=3") == 5.1
    assert mesurer("rang=3&quoi=precision") == 1.2
    # L'année que l'étiquette écrit, que la page récrit avec les données
    # (action 163) : le parcours la cite avec l'étiquette.
    assert mesurer("rang=1&quoi=etiquette") == 2025
    assert demandes == [("/cout", {})]
    for absent in ("rang=2&quoi=precision", "rang=4", "rang=2&quoi=etiquette",
                   "rang=1&quoi=libelle"):
        with pytest.raises(ValueError):
            mesurer(absent)


def test_une_baisse_dite_sans_signe_se_lit_par_un_facteur_negatif():
    """L'accueil dit de combien la proposition baisse les retraites, sans
    signe : la phrase porte le sens, et la page écrit l'opposé des médianes
    que le paquet range. Le parcours les cite de même, par un facteur négatif
    (action 163)."""
    import json

    paquet = json.loads((RACINE / "moteur" / "donnees.json").read_text(encoding="utf-8"))
    baisse = paquet["bilan_equilibre"]["ecarts_medians"]["a_venir"]
    assert baisse < 0
    assert verifier_prose.sonde_valeur(
        "moteur/donnees.json:bilan_equilibre.ecarts_medians.a_venir*-100"
    ) == pytest.approx(-100 * baisse)


def test_le_manque_d_un_coefficient_est_ce_que_ses_recettes_ne_couvrent_pas(monkeypatch):
    """« Il manquerait 16 % de la facture en 2070 », « jusqu'à 17 % en 2048 » :
    le coefficient d'équilibre dit ce que les recettes couvrent de la dépense,
    son manque, ``1 − c``, ce qu'elles n'en couvrent pas — pour le système
    actuel, la part que les pages Coût et Pourquoi changer écrivent ; pour la
    proposition, de combien il abaisserait les cases de Cas types (action
    163). Sur un bilan posé à la main : une année observée, deux projetées."""
    mesures = verifier_prose._mesures()

    class Ligne:
        def __init__(self, annee, coefficient):
            self.annee, self._coefficient = annee, coefficient

        def coefficient(self, _scenario):
            return self._coefficient

    class Solde:
        derniere_annee = 2070
        lignes = [Ligne(2025, 0.988), Ligne(2048, 0.83), Ligne(2070, 0.844)]

        def annee(self, annee):
            return next((ligne for ligne in self.lignes if ligne.annee == annee), None)

        def projetees(self):
            return self.lignes[1:]

    class Cout:
        solde = Solde()

    monkeypatch.setattr(mesures, "_cout_de", lambda _reglages: Cout())
    assert mesures.mesurer("coefficient?scenario=1&en=manque") == pytest.approx(15.6)
    assert mesures.mesurer("coefficient?scenario=1&annee=2025&en=manque") == pytest.approx(1.2)
    assert mesures.mesurer("coefficient?scenario=6&quoi=minimum&en=manque") == pytest.approx(17)
    assert mesures.mesurer("coefficient?scenario=6&quoi=minimum") == pytest.approx(0.83)
    # L'année où il se lit, l'horizon qu'on l'omet : « en 2070 » (action 163).
    assert mesures.mesurer("coefficient?scenario=1&quoi=annee") == 2070
    assert mesures.mesurer("coefficient?scenario=1&annee=2025&quoi=annee") == 2025
    for sans_manque in ("quoi=annee_minimum&en=manque", "quoi=economie&en=manque",
                        "en=milliards"):
        with pytest.raises(ValueError):
            mesures.mesurer(f"coefficient?scenario=6&{sans_manque}")


def test_les_tableaux_produits_ne_sont_pas_perimes():
    """Ce que le modèle calcule ne se recopie pas à la main.

    Le site rend le tableau des règles d'indexation à chaque affichage ; la
    prose en portait deux copies, dans le README et dans la méthodologie, et
    elles donnaient le PIB nominal à 1 068,6 % quand le modèle en calcule
    1 068,3. `scripts/construire_tableaux_md.py` les écrit désormais entre
    deux repères, et ce test refuse une prose qui ne serait plus la sienne.
    Les règles comparées se lisent dans le texte du site, par node.
    """
    import subprocess

    if not disponible():
        pytest.skip("node absent : le site ne se lit pas sans lui")

    rendu = subprocess.run(
        [sys.executable, "-X", "utf8", "scripts/construire_tableaux_md.py", "--verifier"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8")
    assert rendu.returncode == 0, rendu.stdout + rendu.stderr


def test_les_exemples_du_README_donnent_l_adresse_du_site_qu_ils_simulent():
    """Le README ne montre plus d'appel au simulateur Python : chacun de ses
    deux exemples donne l'adresse du simulateur du site pour sa carrière, et
    son tableau est ce que le portage simule de cette adresse-là (note de
    décision 0008, action 161). Les sondes de la prose, qui citent ces
    exemples ailleurs, lisent la même carrière : le résultat de l'adresse est
    celui de la sonde, à l'octet."""
    if not disponible():
        pytest.skip("node absent : le portage ne tourne pas sans lui")
    sys.path.insert(0, str(RACINE / "scripts"))
    import construire_tableaux_md as tableaux
    from mesures_prose import _simulation_de

    readme = (RACINE / "README.md").read_text(encoding="utf-8")
    for repere, exemple in ((tableaux.REPERE_SNCF, "sncf"),
                            (tableaux.REPERE_EXEMPLE, "fonctionnaire")):
        adresse = tableaux.adresse_du_site(exemple)
        assert adresse.startswith(
            "https://g-pliberal.github.io/retraitecomptenotionelle/simuler/#"), adresse
        bloc = readme.split(f"<!-- {repere}:debut -->")[1].split(f"<!-- {repere}:fin -->")[0]
        assert f"]({adresse})" in bloc, f"l'exemple {exemple} ne donne pas son adresse"
        assert tableaux.simulation(exemple) == _simulation_de({"exemple": exemple})["resultat"]
    # Ni l'introduction ni le § 3 n'appellent plus le moteur Python.
    avant_le_site = readme.split("## Ouvrir le simulateur")[0]
    assert "carriere_simple(" not in avant_le_site
    assert "comparaison = simulateur.simuler" not in readme


def test_le_tableau_de_bord_n_est_pas_perime():
    """Où en est le dépôt ne s'écrit pas à la main.

    `docs/etat.md` répond à trois questions — où en est-on, ce qui ne va pas
    encore, ce qui reste à faire — et `scripts/tableau_de_bord.py` l'écrit en
    entier depuis les registres : la veille, l'inventaire et les effectifs,
    les exemples officiels, les réformes, les sources à explorer, la feuille
    de route. Une règle qui change d'état dans la veille change la page ; ce
    test refuse une page qui ne serait plus celle que les registres disent.
    """
    import subprocess

    rendu = subprocess.run(
        [sys.executable, "-X", "utf8", "scripts/tableau_de_bord.py", "--verifier"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8")
    assert rendu.returncode == 0, rendu.stdout + rendu.stderr


def test_le_cout_du_travail_s_affiche_a_la_demande_et_hors_de_la_page():
    """Le coût du travail se relève sur l'historique git : ses chiffres
    changent à chaque commit, et une page qui les porterait serait périmée dès
    le suivant. `--cout` l'affiche sans rien écrire ; `docs/etat.md` n'en
    porte que le renvoi."""
    import subprocess

    rendu = subprocess.run(
        [sys.executable, "-X", "utf8", "scripts/tableau_de_bord.py", "--cout"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8")
    assert rendu.returncode == 0, rendu.stdout + rendu.stderr
    assert rendu.stdout.startswith("## Le coût du travail"), rendu.stdout[:200]
    page = (RACINE / "docs" / "etat.md").read_text(encoding="utf-8")
    assert "## Le coût du travail" not in page
    assert "--cout" in page


def test_le_chiffrage_plf_n_est_pas_perime():
    """Un chiffrage budgétaire est le document qu'on oublie de relire.

    `proposition/docs/chiffrage_plf.md` porte les dépenses, les recettes et le solde de la
    proposition année par année, et sa prose est datée — régime `recit`. Ses
    tableaux, eux, sont ceux que le modèle calcule aujourd'hui : une
    modification du modèle les déplace, et personne ne pense à rouvrir un avis
    rendu. `proposition/scripts/chiffrage_plf.py --verifier` le refuse, document et série
    annuelle comprises.

    Le contrôle coûte deux exécutions de `calculer_cout` — la variante
    rétroactive et la prospective —, une minute sur une machine sans mémoire :
    il se saute quand la fabrique vient de le faire, ou le fait au même moment.
    """
    import subprocess

    if fabrique.compare_ailleurs("chiffrage"):
        pytest.skip("chiffrage inchangé depuis la dernière fabrication")

    rendu = subprocess.run(
        [sys.executable, "-X", "utf8", "proposition/scripts/chiffrage_plf.py", "--verifier"],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8")
    assert rendu.returncode == 0, rendu.stdout + rendu.stderr


def test_un_bloc_produit_est_exempt_de_l_ancre():
    """Un tableau qu'un script écrit n'a pas à porter une ancre par cellule.

    C'est le régime `produit`, mais sur un BLOC au lieu d'une section entière,
    parce qu'un document mêle la prose et ce qui se calcule : la phrase qui
    commente le tableau reste tenue par une ancre, le tableau par son script.
    """
    lignes = ["Le pouvoir d'achat conservé :", "<!-- indexation:debut -->",
              "| Règle | ×4,9 | 1,5 % |", "<!-- indexation:fin -->",
              "et 12 lignes de prose ensuite"]
    produites = verifier_prose.lignes_produites(lignes, ["indexation"])
    assert produites == {2, 3, 4}
    assert verifier_prose.lignes_produites(lignes, []) == set()


def test_un_commentaire_de_code_n_est_pas_un_titre_de_section():
    """Le README écrit ses exemples en Python, commentaires compris.

    « # Le cas général : grille cas type × génération » est une ligne de
    programme ; le découpage y voyait un titre, et ouvrait une section
    fantôme. Elles gonflaient le cliquet — neuf pour le seul README — et
    coupaient la section réelle qui les contient : un régime déclaré sur elle
    ne valait plus que jusqu'au premier commentaire.
    """
    texte = ("## En Python\n"
             "```python\n"
             "# Le cas général : grille cas type × génération\n"
             "print(calculer_cas_types(simulateur))\n"
             "```\n"
             "## En bibliothèque\n")
    assert [s.titre for s in verifier_prose.decouper(texte)] == [
        "En Python", "En bibliothèque"]


def test_le_tableau_de_certification_dit_le_niveau_que_ses_sondes_lisent():
    """La période et le niveau d'une série doivent parler du même fichier.

    Le tableau du §1 des limites (`docs/limites/1-certification.md`) donne,
    série par série, la période couverte et le niveau de fiabilité qui y
    règne. Les deux sont désormais liés : la période se lit par une sonde qui
    filtre le fichier sur un niveau, et la colonne « Niveau » doit dire ce
    niveau-là. Sans ce test, une ligne pourrait annoncer « certifiée » en
    lisant les bornes des années estimées, et personne ne le verrait — c'est
    même la forme la plus probable de l'erreur, puisque les deux colonnes se
    modifient séparément.
    """
    import re

    en_clair = {"certifiee": "certifiée", "haute": "haute", "moyenne": "moyenne",
                "estimee": "estimée", "projetee": "projetée", "saisie": "saisie"}
    texte = (RACINE / "docs" / "limites" / "1-certification.md").read_text(
        encoding="utf-8").split("\n")
    assert texte[0].startswith("# 1. État de certification"), texte[0]

    verifiees = 0
    for ligne in texte:
        if not ligne.startswith("| ") or ligne.startswith("| Donnée"):
            continue
        cases = [c.strip() for c in ligne.strip("|").split("|")]
        niveaux = set(re.findall(r"fiabilite=(\w+)", cases[1]))
        if not niveaux:
            continue
        assert len(niveaux) == 1, f"deux niveaux dans une même période : {cases[0]}"
        attendu = en_clair[niveaux.pop()]
        assert cases[2].strip("*") == attendu, (
            f"« {cases[0]} » annonce « {cases[2]} » et lit les années "
            f"« {attendu} » : les deux colonnes ne parlent pas du même fichier")
        verifiees += 1
    assert verifiees >= 30, (
        f"{verifiees} lignes du tableau lisent leur période dans les données ; "
        "le compte ne doit pas reculer")


def test_un_nombre_a_decimale_et_a_separateur_est_un_seul_nombre():
    """« 7 603,41 » se lisait comme deux nombres, 7 603 et 41.

    Le premier motif ne prévoyait pas la décimale après le séparateur de
    milliers : l'ancre refusait un montant comme celui du minimum contributif
    majoré — « elle entoure 2 nombres, il en faut un » — et une correction en
    aurait fait « 7 603 ».
    """
    import re
    assert re.findall(verifier_prose._NOMBRE, "7 603,41") == ["7 603,41"]
    assert re.findall(verifier_prose._NOMBRE, "11 975,57 €") == ["11 975,57"]
    assert re.findall(verifier_prose._NOMBRE, "4 251 lignes") == ["4 251"]


def test_les_sondes_de_csv_lisent_les_tables_de_droit():
    """Une cellule, deux bornes, un compte de valeurs différentes.

    C'est ce qui manquait pour qu'un paramètre de DROIT cesse d'être recopié à
    la main : la durée requise d'une génération vit dans une table certifiée,
    et `limites.md` la redisait de mémoire.
    """
    table = "data/reference/legislation/duree_assurance_requise.csv:trimestres"
    assert verifier_prose.sonde_cellule(f"{table}?generation=1966") == 172
    assert verifier_prose.sonde_maximum(table) == 172
    assert verifier_prose.sonde_minimum(table) < 172
    minoration = ("data/reference/legislation/coefficient_minoration.csv"
                  ":coefficient*100")
    assert verifier_prose.sonde_minimum(minoration) == pytest.approx(1.25)
    revalorisation = ("data/reference/legislation/revalorisation_salaires.csv"
                      ":date_effet")
    assert verifier_prose.sonde_distinctes(revalorisation) >= 10


def test_une_cellule_doit_etre_designee_sans_ambiguite():
    """Deux lignes pour une cellule, c'est une désignation qui se croit
    précise : le barème de la surcote porte deux lignes de la fonction
    publique, et les confondre donnerait le taux d'une autre époque."""
    surcote = "data/reference/legislation/surcote_baremes.csv:taux"
    with pytest.raises(ValueError):
        verifier_prose.sonde_cellule(f"{surcote}?bareme=fonction_publique")
    with pytest.raises(ValueError):
        verifier_prose.sonde_cellule(f"{surcote}?bareme=nexiste_pas")


def test_partout_refuse_une_valeur_qui_ne_l_est_plus():
    """`partout` dit « toutes les entrées portent ce nombre », et c'est une
    affirmation : le jour où l'une s'en écarte, la prose qui l'annonce une
    fois est devenue fausse, et la sonde doit le dire plutôt que choisir. Le
    plafond de la majoration familiale de l'Agirc-Arrco en est l'exemple : un
    seul, 2 367,48 €, dans toutes les fiches, jusqu'au 16 octobre 2026, où
    celles d'avant 2019 ont pris le leur, 1 000 € (action 153, étape 2)."""
    assert verifier_prose.sonde_partout(
        "data/reference/regimes/agirc_arrco.yaml:servi.*.plafond_majoration_enfants"
    ) == 2367.48
    fiches = ("data/reference/regimes/agirc*.yaml + data/reference/regimes/arrco*.yaml"
              " + data/reference/regimes/unirs.yaml")
    with pytest.raises(ValueError, match="valeurs différentes"):
        verifier_prose.sonde_partout(f"{fiches}:servi.*.plafond_majoration_enfants")


def test_une_sonde_peut_traverser_un_cran_d_entrees():
    """`institutions.*.jeux` réunit les jeux de toutes les institutions.

    Le manifeste des sources range ses jeux par institution, et leur nombre —
    le seul que la méthodologie cite — ne se lit nulle part sans ce passage :
    elle en annonçait « cent vingt » en toutes lettres.
    """
    manifeste = "data/sources.yaml:institutions"
    institutions = verifier_prose.sonde_entrees(manifeste)
    jeux = verifier_prose.sonde_entrees(f"{manifeste}.*.jeux")
    assert jeux > institutions > 0


def test_une_ancre_citee_dans_un_bloc_de_code_n_est_pas_evaluee():
    """`docs/fraicheur.md` montre la forme de l'ancre dans un bloc de code.

    Le contrôle allait chercher le fichier que cette citation nomme, et
    échouait de n'y rien trouver : une documentation de la syntaxe n'est pas
    une affirmation, et n'a rien à tenir.
    """
    texte = ("```markdown\n"
             "<!--chiffre:lignes(src/.../actuel.py)-->4 251<!--/--> lignes\n"
             "```\n")
    _, anomalies = verifier_prose.verifier_ancres("exemple.md", texte)
    assert not anomalies


def test_hors_de_linux_seul_le_bit_pres_du_portage_ne_derive_pas(monkeypatch):
    """Le README dit ce que la CI compte, sous Linux. Ailleurs, la part que
    node retrouve au bit près peut s'en écarter d'un dixième, et cette
    dérive-là n'apprend rien ; le nombre de valeurs comparées, lui, ne dépend
    que des témoins, et sa dérive compte partout, comme toutes les autres."""
    monkeypatch.setitem(verifier_prose.SONDES, "portage",
                        lambda quoi: {"valeurs": 130715.0, "identiques": 93.1}[quoi])
    texte = ("<!--chiffre:portage(valeurs)-->130 714<!--/--> nombres, dont "
             "<!--chiffre:portage(identiques)-->93,0<!--/--> % identiques\n")
    _, derives = verifier_prose.verifier_ancres("exemple.md", texte)
    assert [d.mesure for d in derives] == ["portage(valeurs)", "portage(identiques)"]
    assert [tenue(d, "linux") for d in derives] == [True, True]
    assert [tenue(d, "win32") for d in derives] == [True, False]


# --- L'outillage d'interface : la prose et le script qui l'installe --------

def test_l_outillage_annonce_les_versions_qu_il_installe():
    """`docs/outillage_interface.md` cite les versions qu'il décrit, et le dépôt
    les porte.

    C'est la dérive que l'action 41 poursuit, dans un coin où le contrôle par
    ancre ne peut rien : `verifier_prose.py` ne lit pas un numéro de version —
    « 0.1.20 » n'est pas un chiffre au sens de son motif. Les poids en
    mégaoctets que ces versions portent, eux, sont tenus par le test suivant.
    Les VERSIONS sont dans le dépôt : la compétence porte la
    sienne dans son en-tête, le moteur dans son fichier `VERSION`, le CLI
    Playwright dans le script d'installation, et Lighthouse dans le script qui
    le lance (action 174). Une prose qui les cite et un script qui en installe
    d'autres se seraient séparés sans bruit.
    """
    doc = (RACINE / "docs" / "outillage_interface.md").read_text(encoding="utf-8")

    skill = (RACINE / ".claude" / "skills" / "impeccable" / "SKILL.md").read_text(
        encoding="utf-8")
    competence = re.search(r"^version: (\S+)$", skill, re.MULTILINE).group(1)
    moteur = (RACINE / ".claude" / "skills" / "impeccable" / "scripts"
              / "VERSION").read_text(encoding="utf-8").strip()
    installe = (RACINE / "scripts" / "setup_ui_tools.sh").read_text(encoding="utf-8")
    playwright = re.search(r"^PLAYWRIGHT_CLI_VERSION=(\S+)$", installe,
                           re.MULTILINE).group(1)
    lighthouse = re.search(r'^VERSION = "(\S+)"$', (RACINE / "scripts" / "notes_lighthouse.py")
                           .read_text(encoding="utf-8"), re.MULTILINE).group(1)

    attendus = {
        f"{competence} (compétence), moteur {moteur}":
            "la ligne Impeccable du tableau « Ce qu'un clone frais contient déjà »",
        f"`~/.impeccable/bin/{moteur}/`":
            "le cache du moteur, versionné par son numéro",
        f"(tag `engine-v{moteur}`)":
            "le tag de la release d'où le lanceur tire le binaire",
        f"`@playwright/cli` {playwright}":
            "la ligne Playwright CLI du même tableau",
        f"**`@playwright/cli@{playwright}`**":
            "la puce « Ce qui demande le réseau »",
        f"| Lighthouse | {lighthouse} |":
            "la ligne Lighthouse du tableau « Ce qu'un clone frais contient déjà »",
        f"**`lighthouse@{lighthouse}`**":
            "sa puce « Ce qui demande le réseau »",
    }
    manquants = [f"{quoi} : « {texte} »"
                 for texte, quoi in attendus.items() if texte not in doc]
    assert manquants == [], (
        "docs/outillage_interface.md ne dit plus les versions que le dépôt "
        "porte — " + " ; ".join(manquants)
    )


#: Ce que `docs/outillage_interface.md` affirme de logiciels installés HORS du
#: dépôt, et la version figée sur laquelle chaque chiffre a été lu. Aucune
#: sonde n'atteint un binaire qu'un clone n'a pas ; mais une version publiée ne
#: change plus, et ce qu'on a mesuré sur elle reste vrai tant que le dépôt la
#: fige. Chaque ligne : la phrase du document, l'outil, la version mesurée, et
#: comment la mesure a été faite.
MESURES_HORS_DEPOT = (
    ("le moteur natif (16 Mo)", "moteur", "0.1.5",
     "16 089 424 octets, le binaire linux-x64 de ~/.impeccable/bin/0.1.5/, "
     "le 23 septembre 2026"),
    ("(« Chrome for Testing », une archive de ~190 Mo)", "playwright", "0.1.20",
     "196 289 395 octets : l'archive linux64 de Chrome for Testing "
     "154.0.8037.0, la révision 1244 que playwright-core 1.64.0-alpha-2026-09-14 "
     "attend, lue sur cdn.playwright.dev le 23 septembre 2026"),
)


def test_les_chiffres_de_l_outillage_sont_ceux_des_versions_figees():
    """Deux chiffres du document décrivent des logiciels que le dépôt n'a pas.

    Le poids du moteur d'Impeccable, celui du Chromium que le CLI Playwright
    télécharge : `verifier_prose.py` ne peut en recalculer aucun depuis un
    clone, et ils sont restés trois jours dans des sections que personne ne
    déclarait. Ils ne sont pourtant pas des souvenirs, puisqu'ils décrivent une
    VERSION, et qu'une version publiée ne change plus. Ce test lie chacun à la sienne : il échoue dès que le dépôt
    en fige une autre, et c'est le moment de remesurer — puis d'écrire ici le
    nouveau chiffre et la nouvelle version. Le document les ancre sur lui.
    """
    doc = re.sub(r"<!--chiffre:[^>]*-->|<!--/-->", "",
                 (RACINE / "docs" / "outillage_interface.md").read_text(encoding="utf-8"))
    installe = (RACINE / "scripts" / "setup_ui_tools.sh").read_text(encoding="utf-8")
    figees = {
        "moteur": (RACINE / ".claude" / "skills" / "impeccable" / "scripts"
                   / "VERSION").read_text(encoding="utf-8").strip(),
        "playwright": re.search(r"^PLAYWRIGHT_CLI_VERSION=(\S+)$", installe,
                                re.MULTILINE).group(1),
    }
    for phrase, outil, mesuree, comment in MESURES_HORS_DEPOT:
        assert figees[outil] == mesuree, (
            f"« {phrase} » a été mesuré sur {outil} {mesuree} ({comment}), et le "
            f"dépôt fige désormais {figees[outil]} : remesurer, puis mettre à jour "
            "MESURES_HORS_DEPOT et docs/outillage_interface.md"
        )
        assert phrase in doc, f"docs/outillage_interface.md ne dit plus « {phrase} »"


def test_unslop_est_la_copie_conforme_de_sa_provenance():
    """La compétence unslop est une copie figée, octet pour octet, de
    `skills/unslop` du dépôt `heydamir/unslop` au commit que nomme
    `provenance.yaml`, plus la licence CC BY 4.0 du même commit, qui exige d'en
    garder le crédit.

    Comme les règles des Web Interface Guidelines, elle ne se rafraîchit que
    volontairement : un fichier retouché, ajouté ou perdu se voit ici, et
    `docs/outillage_interface.md` doit dire le commit que le dépôt porte.
    """
    import hashlib
    import yaml

    dossier = RACINE / ".claude" / "skills" / "unslop"
    provenance = yaml.safe_load((dossier / "provenance.yaml").read_text(encoding="utf-8"))
    attendus = provenance["fichiers"]
    presents = {
        chemin.relative_to(dossier).as_posix()
        for chemin in dossier.rglob("*")
        if chemin.is_file() and chemin.name != "provenance.yaml"
    }
    assert presents == set(attendus), (
        "la copie d'unslop n'a plus les fichiers de sa provenance — en trop : "
        f"{sorted(presents - set(attendus))} ; manquants : "
        f"{sorted(set(attendus) - presents)}"
    )
    differents = sorted(
        chemin for chemin, somme in attendus.items()
        if hashlib.sha256((dossier / chemin).read_bytes()).hexdigest() != somme
    )
    assert differents == [], (
        f"ces fichiers d'unslop ne sont plus ceux du commit amont : {differents}"
        " — pour rafraîchir la copie, suivre docs/outillage_interface.md"
    )
    assert "Damir Sokolovsky" in (dossier / "SKILL.md").read_text(encoding="utf-8")

    doc = (RACINE / "docs" / "outillage_interface.md").read_text(encoding="utf-8")
    court = provenance["upstream_commit"][:7]
    assert f"`{court}`" in doc, (
        f"docs/outillage_interface.md ne dit pas le commit d'unslop figé ({court})"
    )


def test_aucun_paragraphe_n_est_repete_a_la_suite():
    """Une résolution de conflit qui garde les deux côtés laisse deux fois le
    même paragraphe, et rien ne le voit : les chiffres ancrés de chaque copie
    sont justes, `verifier_prose.py` les corrige tous. Le 21 septembre 2026,
    deux résolutions successives ont ainsi porté à quatre exemplaires la phrase
    de la feuille de route sur le coût transversal d'un changement du modèle,
    et elle y est restée une journée entière. Quand un conflit ne porte que
    sur des chiffres ancrés, on garde UN côté et l'on relance le script."""
    doublons = []
    for chemin in [RACINE / "README.md", RACINE / "CLAUDE.md",
                   *sorted((RACINE / "docs").glob("*.md")),
                   *sorted((RACINE / "docs" / "limites").glob("*.md")),
                   *sorted((RACINE / "proposition").rglob("*.md")),
                   *(RACINE / c for c in verifier_prose.consignes())]:
        paragraphes = [p.strip() for p in
                       re.split(r"\n\s*\n", chemin.read_text(encoding="utf-8"))]
        for rang in range(1, len(paragraphes)):
            courant = paragraphes[rang]
            if len(courant) > 40 and courant == paragraphes[rang - 1]:
                doublons.append(f"{chemin.name} : « {courant[:60]}… »")
    assert not doublons, doublons


def test_une_action_close_passe_a_l_archive_de_la_feuille_de_route():
    """La feuille de route ne porte que ce qui vit (docs/architecture.md, § 9.3).

    Une action faite, archivée ou abandonnée passe, telle quelle, à la fin de
    `docs/archives/feuille_de_route.md` ; une action en cours reste dans la
    feuille de route, où les sessions ouvrent les leurs. Deux numéros servent
    deux fois, 37 et 38 : une action se reconnaît à son numéro et à son
    titre, et n'est jamais des deux côtés.
    """
    reprise = _script("reprise")
    vivantes = reprise.TITRE_D_ACTION.findall(
        (RACINE / reprise.FEUILLE).read_text(encoding="utf-8"))
    closes = reprise.TITRE_D_ACTION.findall(
        (RACINE / reprise.ARCHIVE).read_text(encoding="utf-8"))
    etats_clos = reprise.CLOS
    restees = [f"{n}. {t}" for n, t, etat in vivantes if etat in etats_clos]
    assert not restees, (
        f"{restees} : une action close passe, telle quelle, à la fin de "
        "docs/archives/feuille_de_route.md")
    rouvertes = [f"{n}. {t}" for n, t, etat in closes if etat not in etats_clos]
    assert not rouvertes, f"{rouvertes} : une action ouverte n'est pas dans l'archive"
    assert not {(n, t) for n, t, _ in vivantes} & {(n, t) for n, t, _ in closes}


def _script(nom: str):
    if nom in sys.modules:
        return sys.modules[nom]
    chemin = RACINE / "scripts" / f"{nom}.py"
    specification = importlib.util.spec_from_file_location(nom, chemin)
    module = importlib.util.module_from_spec(specification)
    sys.modules[nom] = module
    specification.loader.exec_module(module)
    return module


def test_un_bloc_reprise_se_mesure_en_mots_et_en_lignes_ordinaires():
    """La règle du 11 novembre 2026 (action 135 ; CLAUDE.md, « Économiser le
    contexte ») : un bloc « Reprise » tient en 150 mots au plus, en lignes de
    largeur ordinaire, 100 caractères au plus. Les « dix lignes au plus »
    d'avant se tenaient à la lettre par des lignes démesurées : le bloc de
    l'action 130 faisait 913 mots en huit lignes, dont une de 1 578
    caractères. La ponctuation isolée — « : », « ; », les guillemets — ne
    compte pas pour un mot. Un bloc daté d'avant la règle garde ses dix
    lignes, jusqu'à ce que la session qui avance son action le récrive, daté
    du jour : il tombe alors sous la règle."""
    reprise = _script("reprise")
    fautes = reprise.fautes_d_un_bloc

    def bloc(date: str, mots: int, par_ligne: int = 10) -> list[str]:
        # L'ouverture fait cinq mots ; le reste se remplit, `par_ligne` mots
        # par ligne.
        suite = (f"**Reprise, au {date}.**".split() + ["mots"] * mots)[:mots]
        return [" ".join(suite[i:i + par_ligne]) for i in range(0, len(suite), par_ligne)]

    # Depuis la règle, les mots comptent, et plus les lignes : 150 mots en
    # quinze lignes passent, le cent cinquante et unième est de trop.
    assert len(bloc("11 novembre 2026", 150)) == 15
    assert fautes(bloc("11 novembre 2026", 150)) == []
    trop = fautes(bloc("1er décembre 2026", 151))
    assert len(trop) == 1 and "151 mots" in trop[0] and "150 au plus" in trop[0], trop
    ponctue = bloc("11 novembre 2026", 150)
    ponctue[-1] += " : « ; » — ?"
    assert fautes(ponctue) == []

    # Une ligne de largeur ordinaire : 100 caractères passent, 101 non.
    large = bloc("11 novembre 2026", 40)
    large[1] = "x" * 100
    assert fautes(large) == []
    large[1] = "x" * 101
    trop = fautes(large)
    assert len(trop) == 1 and "101 caractères" in trop[0] and "100 au plus" in trop[0], trop

    # Avant la règle, les dix lignes, quels que soient leurs mots et leur
    # largeur : le bloc de l'action 130 reste toléré, un bloc de onze lignes
    # reste refusé.
    ancien = bloc("6 novembre 2026", 913, par_ligne=115)
    assert len(ancien) == 8 and max(map(len, ancien)) > 500
    assert fautes(ancien) == []
    trop = fautes(bloc("10 novembre 2026", 110))
    assert len(trop) == 1 and "11 lignes" in trop[0], trop

    # Sans date lisible, on ne sait pas quelle règle il suit : c'est une faute.
    for ouverture in ("**Reprise, au plus tôt.** Tout.", "**Reprise.** Tout.",
                      "**Reprise, au 31 février 2026.** Tout.", "Rien."):
        sans_date = fautes([ouverture])
        assert len(sans_date) == 1 and "ne s'ouvre pas sur" in sans_date[0], ouverture
    assert len(fautes([])) == 1


def test_la_regle_ecrite_du_bloc_reprise_est_celle_que_le_test_tient():
    """`CLAUDE.md`, que toute session lit, et la carte du dépôt disent la
    limite que `scripts/reprise.py` porte et que le test ci-dessous tient :
    une consigne qui en dirait une autre se suivrait quand même."""
    reprise = _script("reprise")
    assert (reprise.MOTS_AU_PLUS, reprise.LARGEUR_AU_PLUS) == (150, 100)
    for document in ("CLAUDE.md", "docs/carte_du_depot.md"):
        texte = " ".join((RACINE / document).read_text(encoding="utf-8").split())
        assert f"{reprise.MOTS_AU_PLUS} mots au plus" in texte, document
        assert "dix lignes au plus" not in texte, document


def test_chaque_action_en_cours_s_ouvre_sur_son_bloc_reprise():
    """Une session qui cherche quoi faire ne lit que les blocs « Reprise »
    (CLAUDE.md, « Économiser le contexte ») : chaque action `en cours`
    s'ouvre, sous son titre, sur le sien, de 150 mots au plus, en lignes de
    largeur ordinaire (`reprise.fautes_d_un_bloc`, et le test ci-dessus).
    Quand les étapes d'une action se mènent en parallèle, chacune tient le
    sien, en tête de sa note, tant qu'elle n'est pas finie (action 148) : deux
    sessions ne récrivent pas le même. `scripts/reprise.py` les met bout à
    bout."""
    reprise = _script("reprise")
    texte = (RACINE / reprise.FEUILLE).read_text(encoding="utf-8")
    en_cours = [a for a in reprise.actions(texte) if a.etat == reprise.EN_COURS]
    assert en_cours, "aucune action en cours"
    fautes = []
    for action in en_cours:
        fautes += [f"l'action {action.numero} : {faute}"
                   for faute in reprise.fautes_d_un_bloc(action.ouverture)]
        for chemin in reprise.notes(action.numero):
            paragraphes = re.split(r"\n\s*\n", chemin.read_text(encoding="utf-8"))
            for rang, paragraphe in enumerate(paragraphes):
                if not paragraphe.startswith("**Reprise"):
                    continue
                if rang != 1:
                    fautes.append(f"{chemin.name} : le bloc « **Reprise, au <date>.** » "
                                  "se place sous le titre de la note")
                    continue
                fautes += [f"{chemin.name} : {faute}"
                           for faute in reprise.fautes_d_un_bloc(paragraphe.split("\n"))]
    assert not fautes, fautes


def _feuille_de_route_d_essai(reprise, racine: Path) -> Path:
    """Trois actions, dont deux en cours ; la 7 a trois notes, dont une étape
    inachevée. Rend le dossier des notes de la 7."""
    feuille = racine / reprise.FEUILLE
    feuille.parent.mkdir(parents=True)
    feuille.write_text(
        "# Feuille de route\n\n"
        "### 7. Les pensions de réversion — `en cours`\n\n"
        "**Reprise, au 12 novembre 2026.** Le calcul est fait.\nReste la page.\n\n"
        "La demande.\n\n"
        "### 8. Le minimum contributif — `en cours`\n\n"
        "**Reprise, au 1er novembre 2026.** Rien n'est commencé.\n\n"
        "### 9. Le rachat de trimestres — `à faire`\n\nPlus tard.\n",
        encoding="utf-8")
    dossier = racine / reprise.NOTES / "7"
    dossier.mkdir(parents=True)
    (dossier / "2026-11-10-etape-1.md").write_text(
        "# Le calcul de la réversion\n\nFait.\n", encoding="utf-8")
    (dossier / "2026-11-11-etape-2.md").write_text(
        "# Le plafond de ressources\n\nFait.\n", encoding="utf-8")
    (dossier / "2026-11-12-etape-3.md").write_text(
        "# La page de la réversion\n\n"
        "**Reprise, au 12 novembre 2026.** Le gabarit est posé.\n\nLe détail.\n",
        encoding="utf-8")
    return dossier


def test_sans_numero_reprise_n_imprime_qu_un_sommaire(tmp_path, capsys):
    """Sans numéro, `scripts/reprise.py` imprime le sommaire des actions en
    cours, une ligne chacune : son numéro, son titre, la date de son bloc
    « Reprise », ses notes et ses étapes inachevées. Les blocs se lisent
    ensuite par numéro. L'outil Bash d'une session écarte une sortie de
    30 000 caractères, dont il ne montre que les deux premiers kilo-octets :
    le 13 novembre 2026, les blocs de vingt-huit actions en faisaient 70 916,
    et 190 477 avec les listes de notes (action 135, notes de ce jour)."""
    reprise = _script("reprise")
    _feuille_de_route_d_essai(reprise, tmp_path)

    assert reprise.main([], racine=tmp_path) == 0
    assert capsys.readouterr().out == (
        "Actions en cours : 2. Le bloc « Reprise » d'une action, ses notes et les blocs\n"
        "de ses étapes : `python scripts/reprise.py <numéro>`.\n"
        "\n"
        "7. Les pensions de réversion — au 12 novembre 2026 ; 3 notes, 1 étape en cours\n"
        "8. Le minimum contributif — au 1er novembre 2026 ; aucune note\n")

    # Sur le dépôt, le sommaire entre en entier dans le contexte d'une session :
    # sous le plafond que le dépôt règle depuis le 14 novembre 2026
    # (`bashOutputMaxChars`, 10 000 caractères), avec un quart de marge.
    reglages = json.loads((RACINE / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert reprise.SORTIE_AU_PLUS == reglages.get("bashOutputMaxChars") == 10_000
    assert reprise.main([]) == 0
    assert len(capsys.readouterr().out) < reprise.SORTIE_AU_PLUS * 3 / 4


def test_avec_un_numero_reprise_imprime_les_blocs_et_les_dernieres_notes(tmp_path, capsys):
    """Avec un numéro, `scripts/reprise.py` imprime le bloc « Reprise » de
    l'action, la liste de ses notes et les blocs de ses étapes inachevées. Il
    ne liste que les trente notes les plus récentes, et compte les autres :
    le 13 novembre 2026, les 272 notes de l'action 138 portaient sa sortie à
    58 916 caractères, que l'outil Bash écarte. `--toutes` les liste toutes."""
    reprise = _script("reprise")
    dossier = _feuille_de_route_d_essai(reprise, tmp_path)

    assert reprise.main(["7"], racine=tmp_path) == 0
    assert capsys.readouterr().out == (
        "### 7. Les pensions de réversion — `en cours`\n"
        "(docs/feuille_de_route.md:3)\n"
        "\n"
        "**Reprise, au 12 novembre 2026.** Le calcul est fait.\n"
        "Reste la page.\n"
        "\n"
        "Notes, dans docs/feuille_de_route/7/ :\n"
        "  2026-11-10-etape-1.md — Le calcul de la réversion\n"
        "  2026-11-11-etape-2.md — Le plafond de ressources\n"
        "  2026-11-12-etape-3.md — La page de la réversion\n"
        "\n"
        "Étape en cours, docs/feuille_de_route/7/2026-11-12-etape-3.md :\n"
        "**Reprise, au 12 novembre 2026.** Le gabarit est posé.\n")

    # Trente notes plus anciennes s'ajoutent : trente-trois, dont les trois
    # premières ne sont plus listées. La dernière, une étape inachevée, reste.
    assert reprise.NOTES_LISTEES == 30
    for jour in range(1, 31):
        (dossier / f"2026-09-{jour:02d}-ancienne.md").write_text(
            f"# L'ancienne note du {jour}\n\nFait.\n", encoding="utf-8")
    assert reprise.main(["7"], racine=tmp_path) == 0
    courte = capsys.readouterr().out
    assert ("Notes, dans docs/feuille_de_route/7/ : les 30 dernières de 33 "
            "(`--toutes` les liste toutes).\n"
            "  2026-09-04-ancienne.md — L'ancienne note du 4\n") in courte
    assert "2026-09-03-ancienne.md" not in courte
    assert courte.count(" — L'ancienne note du ") == 27
    assert "  2026-11-12-etape-3.md — La page de la réversion\n" in courte
    assert "Étape en cours, docs/feuille_de_route/7/2026-11-12-etape-3.md :" in courte

    assert reprise.main(["7", "--toutes"], racine=tmp_path) == 0
    entiere = capsys.readouterr().out
    assert ("Notes, dans docs/feuille_de_route/7/ :\n"
            "  2026-09-01-ancienne.md — L'ancienne note du 1\n") in entiere
    assert entiere.count(" — L'ancienne note du ") == 30


def test_reprise_tient_une_action_sous_le_plafond_de_bash(tmp_path, capsys):
    """Ce que `scripts/reprise.py <numéro>` imprime entre en entier dans le
    contexte d'une session : sous le plafond de la sortie de Bash, compté en
    octets, qui majorent les caractères. Quand les blocs des étapes inachevées
    n'y tiennent pas, chacune se réduit à une ligne — sa note, la date de son
    bloc — et son bloc s'imprime à la demande, par un mot du nom de sa note,
    avec les notes qui le portent. Le 14 novembre 2026, les seize blocs
    d'étape de l'action 138 portaient sa sortie à 20 466 caractères, les
    vingt et un de la 186 à 17 315, et presque aucun ne dit son étape finie :
    les ôter aurait perdu ce qui reste à faire (action 135, note de ce jour)."""
    reprise = _script("reprise")
    dossier = _feuille_de_route_d_essai(reprise, tmp_path)
    phrase = "Le chantier attend la réponse du propriétaire sur ce qui reste à faire.\n"
    for rang in range(1, 21):
        (dossier / f"2026-11-13-chantier-{rang}.md").write_text(
            f"# Le chantier {rang}\n\n**Reprise, au 13 novembre 2026.** Chantier {rang}.\n"
            + phrase * 8 + "\nLe détail.\n", encoding="utf-8")
    entete = ("### 7. Les pensions de réversion — `en cours`\n"
              "(docs/feuille_de_route.md:3)\n"
              "\n"
              "**Reprise, au 12 novembre 2026.** Le calcul est fait.\n"
              "Reste la page.\n"
              "\n")

    # Vingt et un blocs d'étape, plus de 12 000 caractères : une ligne chacun.
    assert reprise.main(["7"], racine=tmp_path) == 0
    sortie = capsys.readouterr().out
    assert len(sortie.encode("utf-8")) < reprise.SORTIE_AU_PLUS
    assert sortie.startswith(entete + "Notes, dans docs/feuille_de_route/7/ :\n")
    assert "  2026-11-13-chantier-9.md — Le chantier 9\n" in sortie
    assert (
        "\n"
        "Étapes en cours : 21, une ligne chacune, leurs blocs ne tenant pas en une sortie. Le bloc\n"
        "d'une étape et ses notes : `python scripts/reprise.py 7 <mots du nom de sa note>`.\n"
        "  2026-11-12-etape-3.md — au 12 novembre 2026\n"
        "  2026-11-13-chantier-1.md — au 13 novembre 2026\n") in sortie
    assert sortie.endswith("  2026-11-13-chantier-9.md — au 13 novembre 2026\n")
    assert "Le gabarit est posé." not in sortie and "Étape en cours," not in sortie

    # Un mot du nom d'une note, entier : « chantier-2 » n'est pas « chantier-20 ».
    assert reprise.main(["7", "chantier-2"], racine=tmp_path) == 0
    assert capsys.readouterr().out == (
        entete
        + "Notes, dans docs/feuille_de_route/7/, dont le nom porte « chantier-2 » :\n"
        "  2026-11-13-chantier-2.md — Le chantier 2\n"
        "\n"
        "Étape en cours, docs/feuille_de_route/7/2026-11-13-chantier-2.md :\n"
        "**Reprise, au 13 novembre 2026.** Chantier 2.\n" + phrase * 8)

    # Une étape finie n'a plus de bloc : ses notes seules.
    assert reprise.main(["7", "etape-2"], racine=tmp_path) == 0
    assert capsys.readouterr().out == (
        entete
        + "Notes, dans docs/feuille_de_route/7/, dont le nom porte « etape-2 » :\n"
        "  2026-11-11-etape-2.md — Le plafond de ressources\n")

    assert reprise.main(["7", "absent"], racine=tmp_path) == 0
    assert capsys.readouterr().out == (
        entete + "Aucune note de docs/feuille_de_route/7/ ne porte « absent » dans son nom.\n")

    # Un mot sans le numéro de son action ne désigne rien.
    with pytest.raises(SystemExit):
        reprise.main(["chantier-2"], racine=tmp_path)
    capsys.readouterr()

    # Sur le dépôt, chaque action en cours.
    texte = (RACINE / reprise.FEUILLE).read_text(encoding="utf-8")
    trop = {}
    for action in reprise.actions(texte):
        if action.etat == reprise.EN_COURS:
            assert reprise.main([action.numero]) == 0
            octets = len(capsys.readouterr().out.encode("utf-8"))
            if octets >= reprise.SORTIE_AU_PLUS:
                trop[action.numero] = octets
    assert not trop, f"sorties de `reprise.py <numéro>` au-dessus du plafond de Bash : {trop}"


def test_pousser_joue_les_deux_tests_de_la_feuille_de_route():
    """``scripts/pousser.sh`` joue, avant d'envoyer un commit qui touche la
    feuille de route, ce test-ci et le suivant (action 163) : renommés, l'envoi
    les chercherait en vain. Ce test vit ici, et non dans ``test_pousser.py``,
    isolé, dont l'empreinte ne lit pas ce fichier."""
    texte = (RACINE / "scripts" / "pousser.sh").read_text(encoding="utf-8")
    noms = re.findall(r"tests/test_prose\.py::(test_\w+)", texte)
    assert sorted(noms) == ["test_chaque_action_en_cours_s_ouvre_sur_son_bloc_reprise",
                            "test_les_notes_de_la_feuille_de_route_se_rangent_par_action"]
    assert all(callable(globals().get(nom)) for nom in noms)


def test_les_notes_de_la_feuille_de_route_se_rangent_par_action():
    """Une note de la feuille de route par fichier (action 148) : deux
    sessions sur deux étapes d'une même action n'écrivent plus au même
    endroit. Le dossier d'une action ouverte est sous
    `docs/feuille_de_route/`, et passe avec elle, close, sous
    `docs/archives/feuille_de_route/`, où ses notes sont gelées. Chaque note
    se nomme de sa date et de son sujet, et s'ouvre sur son titre ; aucune ne
    porte de titre d'action, qui ne se déclare que dans la feuille de route
    ou son archive, dont le tableau de bord tire ses comptes. L'état d'une
    action, des deux côtés, est l'un de ceux que `scripts/reprise.py`
    déclare (action 190, étape 4) : un autre, `en-cours`, la rangerait parmi
    les ouvertes sans qu'aucun outil la voie."""
    reprise = _script("reprise")
    fautes, vues = [], 0

    def numeros(chemin: str, garder) -> set[str]:
        texte = (RACINE / chemin).read_text(encoding="utf-8")
        fautes.extend(f"{chemin} : « {titre} » : l'état d'une action est l'un de "
                      f"{', '.join(reprise.ETATS)}" for titre in reprise.etats_inconnus(texte))
        return {n for n, _, etat in reprise.TITRE_D_ACTION.findall(texte) if garder(etat)}

    rangements = (
        (reprise.NOTES, numeros(reprise.FEUILLE, lambda e: e not in reprise.CLOS),
         "ouverte de la feuille de route"),
        (reprise.ARCHIVE_DES_NOTES,
         numeros(reprise.ARCHIVE, lambda e: e in reprise.CLOS),
         "close de l'archive"),
    )
    for dossier, attendues, quelle in rangements:
        base = RACINE / dossier
        if not base.is_dir():
            continue
        for action in sorted(base.iterdir()):
            if not action.is_dir() or action.name not in attendues:
                fautes.append(f"{dossier}/{action.name} : pas le dossier d'une action {quelle}")
                continue
            for note in sorted(action.iterdir()):
                vues += 1
                if not reprise.NOM_DE_NOTE.fullmatch(note.name):
                    fautes.append(f"{dossier}/{action.name}/{note.name} : AAAA-MM-JJ-sujet.md, "
                                  "sans majuscule ni accent")
                    continue
                texte = note.read_text(encoding="utf-8")
                if not texte.startswith("# "):
                    fautes.append(f"{note.name} : une note s'ouvre sur son titre")
                if reprise.TITRE_D_ACTION.search(texte):
                    fautes.append(f"{note.name} : un titre d'action, qui ne se déclare que "
                                  "dans la feuille de route")
    assert vues, "aucune note rangée : le dossier des notes a disparu"
    assert not fautes, fautes


def test_un_etat_d_action_hors_du_vocabulaire_se_refuse():
    """Les états d'une action forment une liste fermée, déclarée une fois
    dans `scripts/reprise.py` (action 190, étape 4) : à faire, en cours, puis
    fait, abandonnée ou archivée. Un état mal écrit, ou qui ne s'écrit pas
    entre accents graves, ferait une action ni ouverte ni close, que ni
    `reprise.py`, ni le bloc « Reprise », ni le tableau de bord ne verraient :
    le test des notes, que l'envoi joue, la refuse, de ce que lit
    `reprise.etats_inconnus`."""
    reprise = _script("reprise")
    assert reprise.ETATS == ("à faire", "en cours", "fait", "abandonnée", "archivée")
    texte = ("### 1. Une action à mener — `à faire`\n\n"
             "### 2. Une action menée — `en-cours`\n"
             "### 3. Une action sans accents graves — en cours\n"
             "### 4. Une action close — `faite`\n"
             "### 5. Une action menée — `en cours`\n"
             "#### 6. Un intertitre — `brouillon`\n"
             "### 7. Une action abandonnée — `abandonnée`\n")
    assert reprise.etats_inconnus(texte) == [
        "### 2. Une action menée — `en-cours`",
        "### 3. Une action sans accents graves — en cours",
        "### 4. Une action close — `faite`",
    ]


#: Les mois d'une date écrite, pour lire celle d'un titre de version.
MOIS = ("janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août",
        "septembre", "octobre", "novembre", "décembre")


def test_les_versions_de_l_architecture_se_rangent_une_par_fichier():
    """Deux sessions qui ajoutent chacune une version de l'architecture
    n'écrivent plus au même endroit (action 149). Jusqu'à la 5.37, chaque
    version s'ajoutait en tête de la liste et récrivait la ligne d'en-tête :
    rejoués deux à deux comme menés en parallèle, les 33 couples de versions
    successives entraient tous en conflit, et auraient pris le même numéro.
    Une version a désormais son fichier, sous `docs/architecture/versions/`,
    nommé de sa date et de son sujet, qui s'ouvre sur « # Version du <date> :
    <sujet> » ; elle ne porte pas de numéro, l'en-tête du document n'en nomme
    aucun, et la liste numérotée, close à la 5.37, ne s'allonge plus."""
    conservation = _script("conservation")
    texte = (RACINE / "docs" / "architecture.md").read_text(encoding="utf-8")
    en_tete = texte[: texte.index("\n## ")]
    liste = texte[texte.index("\n## Les versions\n"):]
    fautes = []
    if re.search(r"\b[Vv]ersion \d+\.\d+", en_tete):
        fautes.append("l'en-tête de docs/architecture.md nomme une version : "
                      "il n'en nomme aucune, chacune a son fichier")
    numeros = sorted(re.findall(r"^- \*\*5\.(\d+)\*\*", liste, re.M), key=int)
    if numeros != [str(n) for n in range(1, 38)]:
        fautes.append(f"« Les versions » porte {len(numeros)} versions numérotées : "
                      "la liste est close à la 5.37, une version neuve a son fichier")
    nom = re.compile(r"(\d{4})-(\d{2})-(\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md")
    dossier = RACINE / conservation.VERSIONS
    versions = sorted(dossier.iterdir()) if dossier.is_dir() else []
    assert versions, f"{conservation.VERSIONS} : aucune version rangée"
    for chemin in versions:
        forme = nom.fullmatch(chemin.name)
        if not forme:
            fautes.append(f"{chemin.name} : AAAA-MM-JJ-sujet.md, sans majuscule ni accent")
            continue
        annee, mois, jour = (int(morceau) for morceau in forme.groups())
        date = f"{'1er' if jour == 1 else jour} {MOIS[mois - 1]} {annee}"
        titre = chemin.read_text(encoding="utf-8").split("\n", 1)[0]
        if not titre.startswith(f"# Version du {date} : "):
            fautes.append(f"{chemin.name} : s'ouvre sur « # Version du {date} : <sujet> »")
        elif re.search(r"\d+\.\d+", titre):
            fautes.append(f"{chemin.name} : une version ne porte pas de numéro")
    assert not fautes, fautes
