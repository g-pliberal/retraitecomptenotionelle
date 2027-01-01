"""Les saisies des tests, lues par le portage : la saisie n'a qu'un
exemplaire, le JavaScript (action 161, étape 6).

Un test qui éprouve une règle du moteur par une saisie en demande la carrière
au pont (:func:`retraite_notionnelle.pont.carrieres_des_saisies`) : le portage
lit la requête comme le site, en bâtit la carrière nue et les paramètres, et
le simulateur de la façade des tests la simule, que le portage sert. C'est le chemin des témoins
(``scripts/construire_temoins.py``), sur le même paquet, celui du dépôt : une
donnée retouchée n'y entre qu'à la fabrique suivante
(``python scripts/regenerer.py``). Un test qui éprouve la saisie elle-même —
un refus, une date, l'adresse qu'elle écrit — la lit dans le portage, par
``site()`` (:func:`saisie_du_portage`).

    saisies = Saisies()
    comparaison = saisies.simuler({"naissance": "1965-03-15", "liquidation": "2029-04"})
    carriere = saisies.carriere(requete)
    simulateur = saisies.simulateur(requete)

Ce module n'est pas un fichier de tests, et pytest ne le collecte pas.
"""

from __future__ import annotations

import dataclasses
import datetime as dt
import functools
import hashlib
import json
import math
import os
import platform
import sys
from pathlib import Path

from retraite_notionnelle import pont
from retraite_notionnelle.config import Parametres
from retraite_notionnelle.types_du_pont.comparaison import Comparaison
from retraite_notionnelle.web.site import module, site

#: La confrontation du moteur Python au portage, qui fait foi (note de
#: décision 0005) et calcule partout comme la libm de Linux
#: (``moteur/js/libm.js``) : au bit près sous Linux x86_64, où GitHub la joue ;
#: ailleurs, la libm du système déplace la dernière décimale de quelques
#: flottants, et elle tolère 10⁻¹² en écart relatif, les types et les textes
#: restant exacts, comme ``_fichier_a_jour`` (``tests/test_web.py``). Les
#: témoins (``tests/test_pont.py``) et les confrontations aux références
#: extérieures la partagent.
TOLERANCE_DU_MOTEUR_PYTHON = (
    0.0 if sys.platform == "linux" and platform.machine() == "x86_64" else 1e-12)


def periode_a_l_effet(code: str, carriere) -> "pont.Periode":
    """Les paramètres de ``code`` au jour où la pension de ``carriere`` prend
    effet, le 1er de son mois de liquidation, comme le moteur les lit."""
    effet = carriere.date_liquidation
    return pont.Periode(code, f"{effet.annee:04d}-{effet.mois:02d}-01")


def ecarts_d_ecriture(relu, attendu, chemin: tuple = (), tolerance: float = 0.0) -> list[str]:
    """Les endroits où ``relu`` ne s'écrit pas comme ``attendu`` : une clé, une
    longueur, un nombre, un texte, un type — « 0 » pour « 0.0 » en est un. Avec
    une ``tolerance``, deux flottants égaux à elle près, en écart relatif,
    s'écrivent de même. Une suite se compare élément par élément, liste ou
    n-uplet, comme JSON les écrit ; un dataclass, de même type, champ par
    champ."""
    if any(dataclasses.is_dataclass(valeur) and not isinstance(valeur, type)
           for valeur in (relu, attendu)):
        if type(relu) is not type(attendu):
            return [f"{'.'.join(map(str, chemin))} : attendu un {type(attendu).__name__}, "
                    f"lu un {type(relu).__name__}"]
        relu, attendu = ({champ.name: getattr(valeur, champ.name)
                          for champ in dataclasses.fields(valeur)} for valeur in (relu, attendu))
    if isinstance(attendu, dict) and isinstance(relu, dict) and sorted(relu) == sorted(attendu):
        return [ecart for cle in attendu
                for ecart in ecarts_d_ecriture(relu[cle], attendu[cle], (*chemin, cle),
                                               tolerance)]
    if (isinstance(attendu, (list, tuple)) and isinstance(relu, (list, tuple))
            and len(relu) == len(attendu)):
        return [ecart for rang, (lu, element) in enumerate(zip(relu, attendu))
                for ecart in ecarts_d_ecriture(lu, element, (*chemin, f"[{rang}]"), tolerance)]
    if json.dumps(relu) == json.dumps(attendu):
        return []
    if (tolerance and type(relu) is float and type(attendu) is float
            and math.isclose(relu, attendu, rel_tol=tolerance)):
        return []
    return [f"{'.'.join(map(str, chemin))} : attendu {json.dumps(attendu)[:60]}, "
            f"lu {json.dumps(relu)[:60]}"]


def interdire(monkeypatch, cibles) -> None:
    """Les fonctions nommées, ``(objet, nom)`` ou un chemin pointé, qu'on
    empêche de calculer : ce qu'un test attend du portage, elles ne le
    rendent pas en douce."""
    def interdit(*_, **__):
        raise AssertionError("une fonction interdite calcule ce que le portage doit rendre")

    for cible in cibles:
        if isinstance(cible, str):
            monkeypatch.setattr(cible, interdit)
        else:
            monkeypatch.setattr(*cible, interdit)


class RefusDuPortage(Exception):
    """Le portage refuse la requête : sa saisie, ou le modèle quand il en
    bâtit la carrière. Le message est son motif, tel que le site l'écrit."""


def _chaines(requete: dict) -> dict[str, str]:
    """Une requête d'adresse ne porte que des chaînes, comme
    ``URLSearchParams`` ; une valeur absente n'y est pas."""
    return {str(cle): str(valeur) for cle, valeur in requete.items() if valeur is not None}


class Saisies:
    """Ce que le contexte du site fait d'une requête, la carrière nue que
    bâtit le portage, et un simulateur par jeu de paramètres, comme lui :
    celui que ``fabrique`` bâtit, par défaut le simulateur de la façade des
    tests (``facade.Simulateur``), que le portage sert."""

    def __init__(self, fabrique=None) -> None:
        if fabrique is None:
            from facade import Simulateur as fabrique
        self._fabrique = fabrique
        self._simulateurs: dict[Parametres, object] = {}

    def lire(self, requete: dict, prolonger: bool = True):
        """Les paramètres de la saisie, et la carrière que le site simulerait ;
        ``prolonger=False`` s'en tient aux années d'un relevé."""
        cas = {"cle": "saisie", "requete": _chaines(requete)}
        if not prolonger:
            cas["prolonger"] = False
        lus, refus = pont.carrieres_des_saisies([cas])
        if refus:
            raise RefusDuPortage(refus["saisie"])
        return lus["saisie"]

    def parametres(self, requete: dict) -> Parametres:
        return self.lire(requete)[0]

    def carriere(self, requete: dict, prolonger: bool = True):
        return self.lire(requete, prolonger)[1]

    def simulateur(self, de: dict | Parametres | None = None):
        """Le simulateur des paramètres d'une requête, de ``de`` lui-même, ou
        des réglages de référence."""
        parametres = (Parametres() if de is None
                      else self.parametres(de) if isinstance(de, dict) else de)
        if parametres not in self._simulateurs:
            self._simulateurs[parametres] = self._fabrique(parametres)
        return self._simulateurs[parametres]

    def simuler(self, requete: dict) -> Comparaison:
        """Les quatre systèmes sur la carrière de la saisie : pour une saisie
        par la pension, celle que le portage trouve en l'inversant, sans le
        niveau trouvé (``niveau_inverse``)."""
        parametres, carriere = self.lire(requete)
        return self.simulateur(parametres).simuler(carriere)


#: Le pont du scénario 1 tel quel, que :func:`servi_et_fige` appelle quand
#: une confrontation la met à sa place.
SCENARIO_ACTUEL_DU_PORTAGE = pont.scenario_actuel

#: Le témoin des servis : ce que le portage sert à chaque cas que les
#: confrontations du scénario 1 demandent, sous l'empreinte du cas
#: (:func:`empreinte_du_cas`), avec sa clé, sa requête et ce qui en est servi,
#: ou le motif de son refus. ``scripts/construire_temoins.py`` le refait de
#: ses propres requêtes (action 161, étape 8b).
TEMOIN_DES_SERVIS = Path(__file__).resolve().parent / "temoins" / "servis.json"


def empreinte_du_cas(cas: dict) -> str:
    """L'empreinte de ce que le portage lit d'un cas, sa clé ôtée : deux
    fichiers qui nomment autrement le même cas le partagent."""
    lu = {cle: valeur for cle, valeur in cas.items() if cle != "cle"}
    texte = json.dumps(lu, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:16]


@functools.cache
def servis_figes() -> dict[str, dict]:
    """Le témoin des servis, tel que le fichier le porte."""
    return json.loads(TEMOIN_DES_SERVIS.read_text(encoding="utf-8"))


def _figer(entrees: dict[str, dict]) -> None:
    """Ajoute des entrées au témoin, sous verrou, et le remplace d'un coup :
    les processus de la suite peuvent figer, et le lire, en même temps."""
    import fcntl  # POSIX seul : figer ne se fait que sous Linux ou macOS

    import tempfile

    verrou = Path(tempfile.gettempdir()) / "temoin_des_servis.verrou"
    with open(verrou, "a", encoding="utf-8") as tenu:
        fcntl.flock(tenu, fcntl.LOCK_EX)
        figes = json.loads(TEMOIN_DES_SERVIS.read_text(encoding="utf-8"))
        figes.update(entrees)
        provisoire = TEMOIN_DES_SERVIS.with_suffix(f".{os.getpid()}.provisoire")
        provisoire.write_text(json.dumps(figes, ensure_ascii=False, sort_keys=True, indent=1)
                              + "\n", encoding="utf-8")
        os.replace(provisoire, TEMOIN_DES_SERVIS)
    servis_figes.cache_clear()


def servi_et_fige(cas: list[dict], paquet: bytes | None = None,
                  ) -> tuple[dict[str, dict], dict[str, str]]:
    """Ce que le portage sert de chaque cas (:func:`pont.scenario_actuel`),
    confronté au témoin des servis (:data:`TEMOIN_DES_SERVIS`) : chaque cas
    doit y être, servi ou refusé de même, au bit près sous Linux x86_64
    (:data:`TOLERANCE_DU_MOTEUR_PYTHON`). Il tient la place du moteur Python
    qui refaisait chaque cas tant qu'il gardait ses jumeaux (action 161,
    étape 8b) : ce que les assertions d'un test ne disent pas, le témoin le
    garde. Sous ``FIGER_SERVIS=1``, un cas absent s'y ajoute. Sur un autre
    paquet que celui du dépôt, il n'y a rien à confronter."""
    servis, refus = SCENARIO_ACTUEL_DU_PORTAGE(cas, paquet)
    if paquet is not None:
        return servis, refus
    figes = servis_figes()
    absents, ecarts = {}, []
    for un_cas in cas:
        cle, empreinte = un_cas["cle"], empreinte_du_cas(un_cas)
        lu = ({"refus": refus[cle]} if cle in refus else {"servi": servis[cle]})
        if empreinte not in figes:
            absents[empreinte] = {"cle": cle, "cas": {k: v for k, v in un_cas.items()
                                                       if k != "cle"}, **lu}
            continue
        fige = {k: v for k, v in figes[empreinte].items() if k in ("servi", "refus")}
        ecarts += [f"{cle}, {ecart}" for ecart in ecarts_d_ecriture(
            json.loads(json.dumps(lu)), fige, tolerance=TOLERANCE_DU_MOTEUR_PYTHON)]
    if absents and os.environ.get("FIGER_SERVIS") == "1":
        _figer(absents)
    elif absents:
        raise AssertionError(
            f"{len(absents)} cas absent(s) du témoin des servis, dont "
            f"{[entree['cle'] for entree in absents.values()][:5]} : les y ajouter par "
            "FIGER_SERVIS=1 python -m pytest <ce fichier>")
    if ecarts:
        raise AssertionError(
            f"le portage ne sert plus ce que le témoin des servis porte ({len(ecarts)} "
            "écart(s)) ; si le déplacement est voulu, le témoin se refait par python "
            "scripts/construire_temoins.py --servis : " + " ; ".join(ecarts[:5]))
    return servis, refus


#: Le pont du droit tel quel, que :func:`droit_et_fige` appelle : un test
#: le remplace par un portage simulé.
DROIT_DU_PORTAGE = pont.droit


#: Le témoin du droit : sous l'empreinte de chaque demande que les tests font
#: au droit à travers le pont (:func:`empreinte_de_la_demande`), les fonctions
#: qu'elle appelle et l'empreinte de ce que le portage en rend et en refuse
#: (action 161, étape 8e). ``construire_temoins.py --droit`` le refait à part.
TEMOIN_DU_DROIT = Path(__file__).resolve().parent / "temoins" / "droit.json"


def empreinte_de_la_demande(appels: dict[str, tuple], parametres=None) -> str:
    """L'empreinte de ce que :func:`pont.droit` envoie au portage : chaque
    appel sous sa clé, ses arguments mis en données comme le pont les écrit,
    les carrières qu'ils nomment, et les paramètres, ``None`` pour les
    réglages de référence."""
    carrieres: list = []
    demandes = [[cle, fonction, *(pont._argument_du_droit(argument, carrieres)
                                  for argument in arguments)]
                for cle, (fonction, *arguments) in appels.items()]
    texte = json.dumps({
        "appels": demandes,
        "carrieres": [pont.carriere_en_donnees(carriere) for carriere in carrieres],
        "parametres": None if parametres is None else pont.parametres_en_donnees(parametres),
    }, ensure_ascii=False, sort_keys=True)
    return hashlib.sha256(texte.encode("utf-8")).hexdigest()[:16]


@functools.cache
def droit_fige() -> dict[str, dict]:
    """Le témoin du droit, tel que le fichier le porte."""
    if not TEMOIN_DU_DROIT.exists():
        return {}
    return json.loads(TEMOIN_DU_DROIT.read_text(encoding="utf-8"))


def _figer_le_droit(empreinte: str, entree: dict) -> None:
    """Écrit une demande au témoin du droit, sous verrou, et le remplace d'un
    coup : les processus de la suite peuvent figer, et le lire, en même
    temps."""
    import fcntl  # POSIX seul : figer ne se fait que sous Linux ou macOS

    import tempfile

    verrou = Path(tempfile.gettempdir()) / "temoin_du_droit.verrou"
    with open(verrou, "a", encoding="utf-8") as tenu:
        fcntl.flock(tenu, fcntl.LOCK_EX)
        figes = (json.loads(TEMOIN_DU_DROIT.read_text(encoding="utf-8"))
                 if TEMOIN_DU_DROIT.exists() else {})
        figes[empreinte] = entree
        provisoire = TEMOIN_DU_DROIT.with_suffix(f".{os.getpid()}.provisoire")
        provisoire.write_text(json.dumps(figes, ensure_ascii=False, sort_keys=True, indent=1)
                              + "\n", encoding="utf-8")
        os.replace(provisoire, TEMOIN_DU_DROIT)
    droit_fige.cache_clear()


def _figer_a_la_suite(demandes: Path, empreinte: str, entree: dict) -> None:
    """Ajoute une demande au fichier ``demandes``, sur sa ligne, sous verrou :
    ce que coûte de refaire le témoin est alors ce que coûtent ses tests."""
    import fcntl  # POSIX seul : figer ne se fait que sous Linux ou macOS

    with open(demandes, "a", encoding="utf-8") as tenu:
        fcntl.flock(tenu, fcntl.LOCK_EX)
        tenu.write(json.dumps([empreinte, entree], ensure_ascii=False) + "\n")


def droit_et_fige(appels: dict[str, tuple], parametres=None, paquet: bytes | None = None,
                  ) -> tuple[dict[str, object], dict[str, str]]:
    """Ce que le portage rend de chaque appel du droit (:func:`pont.droit`),
    et les motifs de ceux qu'il refuse, confrontés au témoin du droit
    (:data:`TEMOIN_DU_DROIT`) : la demande doit y être, sous l'empreinte de ce
    que le portage en rend aujourd'hui, chaque flottant lu à douze chiffres
    significatifs (``outils_valeurs.empreinte_de_la_valeur``). Il tient la
    place du jumeau Python qui refaisait chaque appel tant que le moteur
    Python restait (action 161, étape 8e) : ce que les assertions d'un test
    ne disent pas, le témoin le garde. Sous ``FIGER_DROIT=1``, une demande
    absente s'y ajoute, et un rendu qui a bougé s'y refait ; quand
    ``FIGER_DROIT`` nomme un fichier, chaque demande s'y écrit à la suite, et
    le témoin n'est ni lu ni touché. Sur un autre
    paquet que celui du dépôt, ni sous la garde des présomptions
    (``PRESOMPTIONS_DECALEES``, ``tests/conftest.py``), qui décale ce que le
    témoin a figé, il n'y a rien à confronter."""
    from outils_valeurs import empreinte_de_la_valeur

    lus, refus = DROIT_DU_PORTAGE(appels, parametres, paquet)
    if paquet is not None or os.environ.get("PRESOMPTIONS_DECALEES"):
        return lus, refus
    empreinte = empreinte_de_la_demande(appels, parametres)
    rendu = empreinte_de_la_valeur({"lus": lus, "refus": refus})
    fonctions = sorted({fonction for fonction, *_ in appels.values()})
    figer = os.environ.get("FIGER_DROIT")
    if figer and figer != "1":
        _figer_a_la_suite(Path(figer), empreinte, {"fonctions": fonctions, "rendu": rendu})
        return lus, refus
    fige = droit_fige().get(empreinte)
    if fige is not None and fige["rendu"] == rendu:
        return lus, refus
    if figer:
        _figer_le_droit(empreinte, {"fonctions": fonctions, "rendu": rendu})
        return lus, refus
    if fige is None:
        raise AssertionError(
            f"demande au droit absente du témoin ({', '.join(fonctions)[:200]}) : l'y "
            "ajouter par FIGER_DROIT=1 python -m pytest <ce fichier>")
    raise AssertionError(
        f"le portage ne rend plus ce que le témoin du droit porte ({', '.join(fonctions)[:200]}) ;"
        " si le déplacement est voulu, le témoin se refait par python "
        "scripts/construire_temoins.py --droit")


@functools.cache
def _paquet_au_taux_minimal() -> bytes:
    """Le paquet du portage, sans le taux moyen que les entreprises cotisaient
    à l'Arrco et à l'Agirc (fiche ``taux_des_entreprises_agirc_arrco``)."""
    paquet = json.loads((Path(__file__).resolve().parents[1] / "moteur" / "donnees.json")
                        .read_text(encoding="utf-8"))
    statuts = [profil for profil in paquet["affiliations"].values()
               if profil.get("taux_propres") == "taux_des_entreprises_agirc_arrco"]
    assert len(statuts) == 5, "les statuts du salarié du privé"
    for profil in statuts:
        profil["taux_propres"] = None
    return json.dumps(paquet, ensure_ascii=False).encode("utf-8")


def droit_au_taux_minimal(appels: dict[str, tuple], parametres=None):
    """Ce que le portage rend de chaque appel du droit, toutes les entreprises
    au taux obligatoire de l'Arrco et de l'Agirc : l'hypothèse d'OpenFisca, et
    des tests écrits avant le taux moyen (``tests/test_taux_des_entreprises.py``).
    Rien n'y est confronté au témoin du droit, dont le paquet n'est pas celui-là."""
    return DROIT_DU_PORTAGE(appels, parametres, _paquet_au_taux_minimal())


def fichiers_qui_appellent_le_droit() -> list[str]:
    """Les fichiers de tests qui appellent :func:`droit_et_fige`, nommés sous
    ``tests/`` : ceux où ``construire_temoins.py --droit`` cherche les tests à
    relancer. Ceux qui chargent ``scripts/simulateurs.py`` l'appellent aussi,
    par les fonctions de ``tests/test_oracle.py``, comme ceux qui les
    importent : la carte de justesse rejoue ses preuves par ``_confronter``."""
    racine = Path(__file__).resolve().parent
    return sorted(chemin.name for chemin in racine.glob("test_*.py")
                  if chemin.name != "test_droit_fige.py"
                  and any(marque in chemin.read_text(encoding="utf-8")
                          for marque in ("droit_et_fige", '"simulateurs.py"',
                                         "from test_oracle import")))


def tests_qui_appellent_le_droit() -> list[str]:
    """Les tests qui appellent :func:`droit_et_fige`, ``<fichier>::<test>``
    sous ``tests/`` : ceux que ``construire_temoins.py --droit`` relance, eux
    seuls. Une fonction de ``tests/test_oracle.py`` l'appelle pour le fichier
    qui l'importe ; un fichier qui charge ``scripts/simulateurs.py`` l'appelle
    à travers un script, que cette lecture ne suit pas : il se relance entier.
    Un test qui lui échapperait laisserait sa demande absente du témoin, et la
    suite le dirait."""
    import ast

    from outils_valeurs import noms_qui_passent_par, tests_qui_passent_par

    racine = Path(__file__).resolve().parent
    de_l_oracle = noms_qui_passent_par(
        (racine / "test_oracle.py").read_text(encoding="utf-8"), {"droit_et_fige"})
    tests = []
    for fichier in fichiers_qui_appellent_le_droit():
        source = (racine / fichier).read_text(encoding="utf-8")
        if '"simulateurs.py"' in source:
            tests.append(fichier)
            continue
        importes = {alias.asname or alias.name for noeud in ast.walk(ast.parse(source))
                    if isinstance(noeud, ast.ImportFrom) and noeud.module == "test_oracle"
                    for alias in noeud.names if alias.name in de_l_oracle}
        tests += [f"{fichier}::{nom}"
                  for nom in tests_qui_passent_par(source, {"droit_et_fige"} | importes)]
    return tests


@functools.cache
def _presomptions():
    """Les présomptions du paquet que le site a lu, lues une fois : le paquet
    entier passe le fil pour qu'on les y prenne."""
    return site().contexte.paquet.presomptions


def refus_de_la_saisie(fragment: str) -> str:
    """Ce que ``pytest.raises(ErreurSite, match=…)`` cherche d'un refus de la
    saisie du portage : ``fragment``, une expression régulière, dans la ligne
    de son motif, et non dans la pile qui la suit."""
    return r"\AErreurSaisie : .*" + fragment


def saisie_du_portage(requete: dict):
    """La saisie du portage, lue d'une requête comme le site la lit, sur les
    présomptions du paquet : un objet du portage, dont les champs se lisent
    et les méthodes s'appellent depuis le Python (``site.py``) ; un refus
    lève ``ErreurSite``, avec son motif."""
    return module("saisie").Saisie.depuis_requete(_chaines(requete), False, _presomptions())


#: Le portage simule chaque requête comme le site, ou dit qu'il la refuse.
_SIMULER_JS = """
import { readFileSync } from "node:fs";
import { Saisie } from "./moteur/js/saisie.js";
import { Contexte } from "./moteur/js/contexte.js";
const requetes = JSON.parse(readFileSync(process.argv[1], "utf8"));
const contexte = new Contexte(JSON.parse(readFileSync("moteur/donnees.json", "utf8")));
const sorties = requetes.map((requete) => {
  try {
    return { resultat: contexte.simuler(Saisie.depuisRequete(
      requete, false, contexte.paquet.presomptions)).dictionnaire() };
  } catch (erreur) {
    return { refus: true };
  }
});
process.stdout.write(JSON.stringify(sorties));
"""


def simulations_du_portage(requetes: list[dict]) -> list[dict]:
    """Ce que le portage rend de chaque requête, par node : ``{"resultat":
    …}``, le dictionnaire des six scénarios, ou ``{"refus": True}``. Les
    confrontations au moteur Python, qui passaient par ``comparer.mjs``, le
    figent au témoin des valeurs (action 161, étapes 8n et 8o)."""
    import subprocess
    import tempfile

    racine = Path(__file__).resolve().parents[1]
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8",
                                     delete=False) as fichier:
        json.dump([_chaines(requete) for requete in requetes], fichier, ensure_ascii=False)
        chemin = fichier.name
    try:
        execution = subprocess.run(
            ["node", "--input-type=module", "-e", _SIMULER_JS, chemin],
            cwd=racine, capture_output=True, text=True, encoding="utf-8", check=False)
    finally:
        Path(chemin).unlink(missing_ok=True)
    assert execution.returncode == 0, execution.stderr[-2000:]
    return json.loads(execution.stdout)


#: Les complémentaires qui se demandent sans leur base, dix ans au plus avant
#: l'âge du taux plein (`ageAuPlusTotSansLaBase`, moteur/js/droit/ouvrir.js).
def dates_et_motifs(departs) -> list[dict]:
    """Chaque départ que le portage inscrit, sans les régimes qu'il sert : sa
    date d'effet et son motif."""
    return [{"date_effet": depart["date_effet"], "motif": depart["motif"]}
            for depart in departs]


COMPLEMENTAIRES_QUI_DEVANCENT = frozenset({
    "agirc", "agirc_arrco", "agirc_entreprises_nouvelles", "arrco", "arrco_tranche_2",
    "arrco_tranche_2_entreprises_nouvelles", "unirs", "ircantec", "ipacte", "igrante"})


def base_au_depart_declare(actuel: dict) -> dict:
    """Le motif et l'ouverture de la BASE au départ déclaré, dont parlent les
    exemples des caisses de base et les tests de l'âge légal. Quand la base
    ne s'y ouvre pas, l'assuré peut encore demander sa complémentaire,
    l'Agirc-Arrco ou l'Ircantec, dix ans au plus avant l'âge du taux plein
    (accord du 17 novembre 2017, article 84, 2 ; arrêté du 30 décembre 1970,
    article 16) : elle part seule au départ déclaré, la base suit à son
    ouverture, et le résumé du scénario 1 décrit ce second départ
    (`resultatDesDeparts`). Au départ déclaré, la base n'est pas ouverte."""
    lire = (lambda objet, cle: objet[cle]) if isinstance(actuel, dict) else getattr
    departs = list(lire(actuel, "departs") or ())
    if (len(departs) > 1 and lire(departs[0], "motif") == "depart"
            and set(lire(departs[0], "regimes")) <= COMPLEMENTAIRES_QUI_DEVANCENT
            and any(lire(depart, "motif") == "ouverture" for depart in departs[1:])):
        return {"motif_ouverture": "non_ouverte", "liquidation_ouverte": False}
    return {cle: lire(actuel, cle) for cle in ("motif_ouverture", "liquidation_ouverte")}


# -- les règles du portage, appelées une à une ---------------------------------


def catalogue_du_portage():
    """Le catalogue des régimes tel que le site le lit : ``.obtenir(code)``,
    puis ``.a_la_date(jour)`` ou ``.de_l_annee(annee)``. Ce que ses périodes
    calculent — les bornes d'une assiette, l'ajustement d'un forfait — n'est
    écrit que là."""
    return site().contexte.simulateur().catalogue


def macro_du_portage():
    """Les séries macroéconomiques telles que le site les lit, avec ce qu'il
    en calcule : ``.smic_horaire_des_mois(annee)``."""
    return site().contexte.simulateur().macro


class HistoireDuPortage:
    """L'histoire des prélèvements telle que le site la calcule
    (``moteur/js/prelevements-historiques.js``), une date Python partant sous
    la forme ISO que le portage range."""

    def __init__(self) -> None:
        self._objet = module("prelevements-historiques").charger_prelevements_historiques(
            site().contexte.paquet)

    def __getattr__(self, nom: str):
        methode = getattr(self._objet, nom)

        def appeler(*arguments):
            return methode(*(a.isoformat() if isinstance(a, dt.date) else a for a in arguments))

        return appeler


def sous_le_reglage(regle: str, regime: str, parametres: Parametres | None = None) -> Parametres:
    """Les paramètres sous un réglage du site, ``sous_regime_frais`` ou
    ``sous_regime_taux`` (``moteur/js/config.js``), rendus au Python."""
    donnees = pont.parametres_en_donnees(parametres or Parametres())
    return pont.parametres_des_donnees(dict(getattr(module("config"), regle)(donnees, regime)))
