"""Le site sur tous les écrans : rien ne déborde, et ce qui va ensemble se voit ensemble.

Les témoins de pages figent ce que le site ÉCRIT ; ce qu'un écran en MONTRE
leur échappe. Le 23 octobre 2026, à 390 points de large, la page Coût
débordait de 140 points — la page entière glissait de gauche à droite —, et
quarante de ses cadres défilaient en largeur : chaque graphique, réduit d'un
tiers puis élargi à 30 rem pour rester lisible, chaque schéma, chaque tableau
de plus de trois colonnes. Les quatre montants du simulateur s'étageaient sur
1 400 pixels, près de deux écrans de téléphone : on ne pouvait pas les
comparer sans faire défiler. Le propriétaire l'a demandé en ces termes : que
tout tienne sur l'écran, sans que rien ne soit caché sur la largeur, et que
ce qui se lit ensemble — un graphique et sa légende, les scénarios du
simulateur — se voie en même temps.

Ces tests le vérifient dans un vrai moteur de rendu, Chromium sans fenêtre,
que pilote ``tests/js/ecrans.mjs`` : chaque page, à chaque largeur, dépliants
fermés puis ouverts. Sans Chromium sur la machine, ils sont passés ; GitHub
en a un. ``NAVIGATEUR`` désigne celui qu'on veut.
"""

from __future__ import annotations

import functools
import hashlib
import http.server
import json
import os
import re
import shutil
import subprocess
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest

from retraite_notionnelle import memoire
from retraite_notionnelle.donnees.caisses_du_site import bulles

RACINE = Path(__file__).resolve().parents[1]
PILOTE = RACINE / "tests" / "js" / "ecrans.mjs"

#: Les largeurs visitées, en points CSS, et la hauteur de l'écran qui va avec :
#: le plus petit téléphone encore vendu, le téléphone courant, la tablette en
#: hauteur puis en largeur, et le bureau.
ECRANS = [(320, 640), (390, 800), (768, 1024), (1024, 768), (1440, 900)]

#: Une carrière entière, telle que le simulateur la met dans l'adresse quand
#: on calcule le formulaire tel qu'il s'ouvre.
REQUETE = (
    "unite_revenu=euros_mois&montants=net&situation=actif"
    "&saisie_par=revenu&naissance=2000-01-01&liquidation=2064-01-01"
    "&debut=2021-01-01&statut=salarie_prive_non_cadre&salaire=2800"
    "&emploi_retraite_employeur=autre&sexe=H&profil=auto&primes=0&enfants=0"
    "&indexation=masse_salariale&lissage=1&table=unisexe&population=niveau_de_vie"
    "&rattachement=salaire&part_cotisation=salariale&contribution_etat=retraite_seule"
    "&foyer=seul&projection=cor_reference&esperance_vie=centrale&emploi=cor_2026"
    "&stock=prix&frais=paliers&taux=forwards&bascule=2026&euros=2026"
)

#: La page des résultats : le simulateur, la carrière derrière le `#`.
RESULTATS = f"simuler/#{REQUETE}"

#: Les dix routes, des adresses relatives à la racine du site : l'accueil, puis
#: chaque page dans son dossier (action 174), les résultats entre le
#: formulaire vierge et la page Coût.
ROUTES = ["./", "simuler/", RESULTATS, "cout/", "risque/", "partager/",
          "saviez-vous/", "regimes/", "cas-types/", "avantages/", "methode/"]

#: La fenêtre qu'on rétrécit sans changer de page, au large, sur une page qui
#: pose des schémas de front, d'un écran à l'autre : du bureau à la tablette en
#: largeur, où la demi-colonne passe de 532 à 432 points, sans que la page
#: toute faite, dessinée à 480, ait à changer ; puis à un écran de 900 points,
#: où elle tombe à 370 et où le dessin ne tient plus.
RETRECIR = {"depuis": 1440, "vers": [{"largeur": 1024, "hauteur": 768},
                                      {"largeur": 900, "hauteur": 700}]}

#: Les écrans où chaque route s'ouvre à neuf, comme Lighthouse l'ouvre en
#: mobile puis en bureau, pour mesurer ce qu'elle décale en se chargeant.
CHARGEMENTS = [(390, 800), (1440, 900)]

#: Les pages de l'édition neutre (action 200) : son accueil est le simulateur, vide
#: puis calculé ; les sept autres gardent le nom qu'elles ont chez le parti.
ROUTES_NEUTRES = ["neutre/", f"neutre/#{REQUETE}"] + [
    f"neutre/{route}" for route in ROUTES[3:] if route != "partager/"]


def navigateur() -> str | None:
    """Un Chromium ou un Chrome : celui que désigne ``NAVIGATEUR``, celui des
    sessions Claude Code (``PLAYWRIGHT_BROWSERS_PATH``), ou le premier du
    système."""
    if os.environ.get("NAVIGATEUR"):
        return os.environ["NAVIGATEUR"]
    for dossier in (os.environ.get("PLAYWRIGHT_BROWSERS_PATH"), "/opt/pw-browsers"):
        if dossier and Path(dossier).is_dir():
            # `chrome-linux`, ou `chrome-linux64` pour les Chromium récents de
            # Playwright : sans ce dernier, le test passait sans rien jouer.
            trouves = sorted(Path(dossier).glob("chromium-*/chrome-linux*/chrome"))
            if trouves:
                return str(trouves[-1])
    for nom in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable",
                "chrome"):
        if shutil.which(nom):
            return shutil.which(nom)
    for chemin in (r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                   "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"):
        if Path(chemin).exists():
            return chemin
    return None


class _Silencieux(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def copyfile(self, source, outputfile):
        """Le fichier d'un trait, ou en deux temps quand l'adresse porte
        ``?coupe=<octets>`` : le navigateur peint le début avant que la suite
        n'arrive, comme sur une ligne lente ou une machine chargée."""
        coupe = parse_qs(urlsplit(self.path).query).get("coupe")
        if coupe:
            outputfile.write(source.read(int(coupe[0])))
            time.sleep(0.4)
        super().copyfile(source, outputfile)

    def do_GET(self):
        """Le fichier d'emblée, sauf une police que demande une page ouverte
        avec ``?polices=<millisecondes>`` : elle attend d'autant, comme sur une
        ligne lente ou une machine chargée, et la page suivante la redemande."""
        retard = parse_qs(urlsplit(self.headers.get("Referer", "")).query).get("polices")
        self.police_en_retard = bool(retard) and self.path.endswith(".woff2")
        if self.police_en_retard:
            time.sleep(int(retard[0]) / 1000)
        super().do_GET()

    def end_headers(self):
        if getattr(self, "police_en_retard", False):
            self.send_header("Cache-Control", "no-store")
        super().end_headers()


def mesures() -> tuple:
    """Ce que le navigateur a mesuré : chaque route à chaque largeur,
    dépliants fermés puis ouverts."""
    return tuple(_pilote()["visites"])


@functools.lru_cache(maxsize=None)
def mesures_neutres() -> tuple:
    """Les pages de l'édition neutre, au téléphone et au bureau : le même code,
    d'autres couleurs, trois systèmes au lieu de quatre."""
    rendus = jouer_ensemble(
        *({"ecrans": [{"largeur": l, "hauteur": h}], "routes": ROUTES_NEUTRES}
          for l, h in CHARGEMENTS))
    return tuple(visite for rendu in rendus for visite in rendu["visites"])


def mesures_des_deux_editions() -> tuple:
    """Ce qui vaut de toute page du site, quelle qu'en soit l'édition."""
    return mesures() + mesures_neutres()


def chargements() -> tuple:
    """Chaque route ouverte à neuf, à chaque écran de ``CHARGEMENTS`` : les
    décalages de mise en page notés jusqu'à la fin du rendu, et leur CLS."""
    return tuple(_pilote()["chargements"])


def jouer(plan_du_pilote: dict) -> dict:
    """Le pilote du navigateur, joué sur le dépôt servi tel quel : ``plan_du_pilote``
    dit ce qu'il visite (``tests/js/ecrans.mjs``), le serveur et l'adresse de la
    racine sont ajoutés ici."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le pilote du navigateur ne tourne pas sans lui")
    chemin = navigateur()
    if chemin is None:
        pytest.skip("aucun Chromium sur cette machine : NAVIGATEUR en désigne un")
    serveur = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(_Silencieux, directory=str(RACINE)))
    threading.Thread(target=serveur.serve_forever, daemon=True).start()
    # Un plan par processus : la suite se répartit sur plusieurs, et chacun a
    # son serveur, sur son port.
    plan = RACINE / ".cache" / f"ecrans-{os.getpid()}.json"
    racine = f"http://127.0.0.1:{serveur.server_address[1]}/"
    try:
        plan.parent.mkdir(exist_ok=True)
        plan.write_text(json.dumps({
            "racine": racine, **plan_du_pilote,
        }), encoding="utf-8")
        execution = subprocess.run(
            ["node", str(PILOTE), chemin, str(plan)], cwd=RACINE,
            capture_output=True, text=True, encoding="utf-8", timeout=900, check=False)
    finally:
        serveur.shutdown()
        plan.unlink(missing_ok=True)
    assert execution.returncode == 0, execution.stderr[-3000:]
    return json.loads(execution.stdout)


def partager(plans: list[dict], dossier: Path | None, jouer_un=jouer) -> list[dict]:
    """Ce que le pilote rend de chaque plan, dans leur ordre, chacun joué une
    fois pour tous les processus de la suite.

    Ils jouaient chacun la même visite, côte à côte : quatre fois le même
    travail, dix minutes de la course de GitHub le 23 décembre 2026. Chacun
    prend maintenant un plan que personne ne joue, laisse ce qu'il en mesure
    dans ``dossier``, puis relit les autres. Un plan qui échoue le dit à tous,
    sans se rejouer. Sans dossier commun, tout se joue ici."""
    if dossier is None:
        return [jouer_un(plan) for plan in plans]
    dossier.mkdir(parents=True, exist_ok=True)
    rendus: dict[int, dict] = {}
    while len(rendus) < len(plans):
        avance = False
        for rang, plan in enumerate(plans):
            if rang in rendus:
                continue
            nom = hashlib.sha256(json.dumps(plan, sort_keys=True).encode()).hexdigest()[:20]
            rendu = dossier / f"{nom}.json"
            if not rendu.exists():
                descripteur = os.open(dossier / f"{nom}.verrou", os.O_RDWR | os.O_CREAT)
                try:
                    if not memoire._verrouiller(descripteur):
                        continue
                    try:
                        if not rendu.exists():
                            _garder(rendu, plan, jouer_un)
                    finally:
                        memoire._deverrouiller(descripteur)
                finally:
                    os.close(descripteur)
            rendus[rang] = json.loads(rendu.read_text(encoding="utf-8"))
            avance = True
        if not avance:
            time.sleep(0.1)
    echecs = [rendu["echec"] for rendu in rendus.values() if "echec" in rendu]
    assert not echecs, "\n".join(echecs)
    return [rendus[rang]["mesure"] for rang in range(len(plans))]


def _garder(rendu: Path, plan: dict, jouer_un) -> None:
    """Joue le plan et pose ce qu'il rend, ou son échec, d'un seul geste : un
    autre processus ne lit jamais un fichier à moitié écrit. Un saut
    (``pytest.skip``) n'est pas une ``Exception`` : il passe, sans rien laisser."""
    try:
        contenu = {"mesure": jouer_un(plan)}
    except Exception as erreur:  # noqa: BLE001 — l'échec est rendu à chacun
        contenu = {"echec": f"{type(erreur).__name__} : {erreur}"}
    provisoire = rendu.with_suffix(".provisoire")
    provisoire.write_text(json.dumps(contenu), encoding="utf-8")
    os.replace(provisoire, rendu)


def _dossier_de_la_suite() -> Path | None:
    """Le dossier que partagent les processus d'une même suite, et elle seule ;
    aucun quand elle tourne en série."""
    suite = os.environ.get("PYTEST_XDIST_TESTRUNUID")
    return Path(tempfile.gettempdir()) / f"ecrans-{suite}" if suite else None


def jouer_ensemble(*plans: dict) -> list[dict]:
    """Chaque plan joué dans un vrai navigateur, une fois pour toute la suite."""
    return partager([{"ecrans": [], "routes": [], "chargements": [], **plan} for plan in plans],
                    _dossier_de_la_suite())


@functools.lru_cache(maxsize=None)
def _pilote() -> dict:
    """Le pilote du navigateur sur les écrans : un plan par écran, et un par
    écran de chargement, que les processus de la suite se partagent."""
    rendus = jouer_ensemble(
        *({"ecrans": [{"largeur": l, "hauteur": h}], "routes": ROUTES, "retrecir": RETRECIR}
          for l, h in ECRANS),
        *({"chargements": [{"largeur": l, "hauteur": h}], "routes": ROUTES}
          for l, h in CHARGEMENTS))
    return {quoi: [mesure for rendu in rendus for mesure in rendu[quoi]]
            for quoi in ("visites", "chargements")}


def test_les_processus_de_la_suite_se_partagent_les_visites(tmp_path):
    """Quatre processus qui veulent les six mêmes visites en jouent six à eux
    tous, non vingt-quatre, et chacun les reçoit toutes, dans leur ordre."""
    joues = []

    def jouer_un(plan):
        joues.append(plan["rang"])
        time.sleep(0.05)
        return {"rang": plan["rang"]}

    plans = [{"rang": rang} for rang in range(6)]
    with ThreadPoolExecutor(4) as processus:
        rendus = list(processus.map(lambda _: partager(plans, tmp_path / "suite", jouer_un),
                                    range(4)))
    assert sorted(joues) == [0, 1, 2, 3, 4, 5]
    assert rendus == [plans] * 4


def test_une_visite_qui_echoue_echoue_pour_tous_sans_se_rejouer(tmp_path):
    joues = []

    def jouer_un(plan):
        joues.append(plan)
        raise AssertionError("la page ne s'est pas rendue à temps")

    for _ in range(2):
        with pytest.raises(AssertionError, match="rendue à temps"):
            partager([{"rang": 0}], tmp_path, jouer_un)
    assert len(joues) == 1


def _ou(visite: dict, etat: str) -> str:
    return f"{visite['route'][:40]} à {visite['largeur']} points, dépliants {etat}"


def test_aucune_page_ne_deborde_en_largeur():
    """Ni la page, ni aucun de ses cadres : rien ne se lit en glissant de
    gauche à droite, et rien ne sort de l'écran, à aucune largeur.

    Un tableau trop large ne défile plus dans sa boîte : il se recompose, une
    ligne par fiche ; un graphique se redessine à la largeur du téléphone au
    lieu d'être réduit puis élargi ; une carte à publier se lit à la taille de
    l'écran.
    """
    fautes = []
    for visite in mesures_des_deux_editions():
        for etat in ("replie", "deplie"):
            mesure = visite[etat]
            lieu = _ou(visite, "fermés" if etat == "replie" else "ouverts")
            if mesure["deborde"]:
                fautes.append(f"{lieu} : la page fait {mesure['deborde']} points de large")
            for cadre in mesure["defilants"]:
                fautes.append(f"{lieu} : défile en largeur — {cadre}")
            for element in mesure["sortants"]:
                fautes.append(f"{lieu} : sort de l'écran — {element}")
    assert not fautes, f"{len(fautes)} débordements :\n" + "\n".join(fautes[:80])


def test_aucune_case_de_tableau_ne_deborde_sur_sa_voisine():
    """Une valeur qui ne se coupe pas tient dans sa case, à toute largeur.

    Le 24 octobre 2026, à 390 points, le tableau de la page Pourquoi changer
    qui dit ce que le système verse et encaisse se repliait en rangée, ses
    trois valeurs côte à côte : « 14,1 % · 422 Md € » ne tenait pas dans sa
    colonne et passait sur la suivante, qu'on lisait « 422 Md€13,9 % ». La
    page n'en était pas plus large, ni le tableau : rien ne le voyait (action
    173, étape 6).
    """
    fautes = [f"{_ou(visite, 'fermés' if etat == 'replie' else 'ouverts')} : {case}"
              for visite in mesures_des_deux_editions() for etat in ("replie", "deplie")
              for case in visite[etat]["chevauchees"]]
    assert not fautes, f"{len(fautes)} cases débordent :\n" + "\n".join(fautes[:60])


#: Le CLS admis au chargement : 100 au Lighthouse en demande 0,04 au plus, et
#: rien ne doit bouger.
CLS_MAXIMAL = 0.01


def test_aucune_page_ne_se_decale_en_se_chargeant():
    """Ouverte à neuf, une page ne bouge pas sous les yeux de qui la lit.

    Le 25 octobre 2026, Lighthouse comptait à presque toutes un CLS proche de
    1, le quart de la note de Performance (action 174) : l'en-tête, posé vide
    sous l'écran d'attente, se remplissait avec la page et poussait tout
    ``<main>`` ; le pied, posé sous l'attente, plongeait de plusieurs écrans ;
    le serif du chapeau, demandé au rendu seulement, arrivait après coup et
    lui ôtait une ligne. Chaque route s'ouvre ici à neuf, en mobile puis en
    bureau, comme Lighthouse l'ouvre.
    """
    fautes = [f"{c['route'][:40]} à {c['largeur']} points : CLS {c['cls']:.3f} — "
              + " ; ".join(f"{d['valeur']:.3f} à {d['instant']} ms : {', '.join(d['sources'])}"
                           for d in c["decalages"])
              for c in chargements() if c["cls"] > CLS_MAXIMAL]
    assert not fautes, f"{len(fautes)} chargements décalent :\n" + "\n".join(fautes)


#: Où couper chaque page qui s'ouvre sur une grille : avant la case qui achève
#: sa première rangée au large, la deuxième ou la troisième — la première carte
#: sur « Le saviez-vous ? », où le titre du thème commence la rangée —, puis au
#: milieu de cette carte-là.
COUPES = [
    ("cout/", '<div class="fiche">', 3), ("risque/", '<div class="fiche">', 3),
    ("cas-types/", '<div class="fiche">', 3), ("avantages/", '<div class="fiche">', 3),
    ("methode/", '<div class="point">', 3), ("partager/", '<figure class="carte">', 2),
    ("saviez-vous/", '<figure class="carte">', 1), ("saviez-vous/", '<div class="phrase">', 1),
]


def test_ce_qui_est_peint_garde_sa_place_quand_la_suite_de_la_page_arrive():
    """Une case prend sa place d'emblée, que les suivantes soient là ou non.

    Le 25 décembre 2026, la suite de GitHub comptait à la page Partager un CLS
    de 0,090, une fois sur des dizaines, et la mise en ligne attendait : la
    première carte se peignait seule, sur toute la largeur, puis se réduisait
    de moitié à l'arrivée de la deuxième. Chaque page arrive ici en deux temps,
    comme sur une ligne lente ou une machine chargée.
    """
    routes = []
    for page, marque, rang in COUPES:
        html = (RACINE / page / "index.html").read_bytes()
        coupe = [trouve.start() for trouve in re.finditer(marque.encode(), html)][rang - 1]
        routes.append(f"{page}?coupe={coupe}")
    [rendu] = jouer_ensemble(
        {"chargements": [{"largeur": 1440, "hauteur": 900}], "routes": routes})
    fautes = [f"{c['route']} : CLS {c['cls']:.3f} — "
              + " ; ".join(", ".join(d["sources"]) for d in c["decalages"])
              for c in rendu["chargements"] if c["cls"] > CLS_MAXIMAL]
    assert not fautes, f"{len(fautes)} pages bougent :\n" + "\n".join(fautes)


#: Ce qu'attendent les polices dans le test qui suit, en millisecondes : la page
#: est peinte quand elles arrivent, et la demi-seconde où Chromium ne compte
#: aucun décalage, après le passage à l'écran d'un téléphone, est finie.
RETARD_DES_POLICES = 800


def test_une_police_en_retard_ne_deplace_rien():
    """Un texte prend d'emblée sa place, que sa police soit là ou non.

    Le 26 décembre 2026, la suite de GitHub comptait à l'accueil un CLS de
    0,252, une fois sur des dizaines, et la mise en ligne attendait : la page se
    peignait dans la police du système, plus large, puis remontait d'une ligne
    à l'arrivée de la sienne. Un lecteur dont la ligne est lente le voyait sur
    les dix pages, de 0,3 à 0,5 au bureau. La police de repli a maintenant la
    chasse et la hauteur de celle qu'elle attend (``moteur/style.css``).
    """
    routes = []
    for route in ROUTES:
        page, diese, saisie = route.partition("#")
        routes.append(f"{page}?polices={RETARD_DES_POLICES}{diese}{saisie}")
    rendus = jouer_ensemble(*({"chargements": [{"largeur": l, "hauteur": h}], "routes": routes}
                              for l, h in CHARGEMENTS))
    fautes = [f"{c['route'][:40]} à {c['largeur']} points : CLS {c['cls']:.3f} — "
              + " ; ".join(", ".join(d["sources"]) for d in c["decalages"])
              for rendu in rendus for c in rendu["chargements"] if c["cls"] > CLS_MAXIMAL]
    assert not fautes, f"{len(fautes)} chargements décalent :\n" + "\n".join(fautes)


#: La charte du Parti Libéral Français, celle de son site « Fonction publique :
#: les chiffres » : la page sur le fond clair, le bandeau de tête en pétrole,
#: les titres en Jost.
CHARTE = {"fond": "rgb(244, 247, 247)", "bandeau": "rgb(0, 51, 64)", "titre": "Jost"}


def test_chaque_page_porte_la_charte_du_parti():
    """Le 8 novembre 2026, le propriétaire trouvait le site « très austère et
    très compliqué à comprendre pour l'électeur », et voulait le style de son
    autre site, qui « ressemble beaucoup plus au style du parti » : le fond
    vert profond de l'affiche de septembre cède à la charte du parti — la page
    claire, le bandeau pétrole qui porte le logo et le nom du parti, les
    titres en Jost, le safran pour ce qui compte. Chaque page, à chaque
    largeur, la porte.
    """
    fautes = []
    for visite in mesures():
        charte = visite["replie"]["charte"]
        ou = _ou(visite, "fermés")
        if charte["fond"] != CHARTE["fond"]:
            fautes.append(f"{ou} : fond {charte['fond']}")
        if charte["bandeau"] != CHARTE["bandeau"]:
            fautes.append(f"{ou} : bandeau {charte['bandeau']}")
        if (charte["titre"] or "").split(",")[0].strip().strip('"') != CHARTE["titre"]:
            fautes.append(f"{ou} : titre en {charte['titre']}")
        if not charte["logo"]:
            fautes.append(f"{ou} : pas de logo dans le bandeau")
        if not charte["parti"]:
            fautes.append(f"{ou} : pas le nom du parti dans le bandeau")
    assert not fautes, f"{len(fautes)} écarts à la charte :\n" + "\n".join(fautes[:60])


#: La coquille du site « Fonction publique : les chiffres », lue dans sa feuille
#: de style (``g-pliberal/Nombre-de-fonctionnaires``, ``assets/css/style.css``) :
#: la lueur turquoise de l'en-tête (``.entete``, ``#0a5a62``), le surtitre du
#: bandeau en capitales safran (``.bandeau__surtitre``), le titre à 700, le
#: mot surligné au safran (``.souligne``), le pied en pétrole foncé, aux
#: titres safran (``.pied``).
COQUILLE = {"lueur": "rgb(10, 90, 98)", "safran": "rgb(233, 197, 61)",
            "surlignage": "rgba(233, 197, 61, 0.55)", "blanc": "rgb(255, 255, 255)",
            "graisse": "700", "pied": "rgb(0, 36, 46)", "colonnes": 3}


def test_la_coquille_est_celle_du_site_du_parti():
    """Le 9 novembre 2026, le propriétaire : « J'aimerais que le site reprenne
    encore plus l'aspect de mon autre site ». La charte du 8 novembre en avait
    pris les couleurs, la police et le logo ; la coquille en prend la mise en
    page : le bandeau et l'affiche sous une même lueur turquoise, le surtitre
    en capitales safran espacées, le titre en gras, dont un passage est
    surligné au safran plutôt qu'écrit en safran, et le pied de page en bande
    pétrole foncé d'un bord à l'autre, rangé en trois colonnes au large, en
    une seule sur un téléphone.
    """
    fautes = []
    for visite in mesures():
        coquille = visite["replie"]["coquille"]
        ou = _ou(visite, "fermés")
        for nom in ("lueurDuBandeau", "lueurDeLAffiche"):
            if COQUILLE["lueur"] not in (coquille[nom] or ""):
                fautes.append(f"{ou} : {nom}, {coquille[nom]}")
        surtitre = coquille["surtitre"]
        if (not surtitre or surtitre["casse"] != "uppercase" or surtitre["espace"] <= 0
                or surtitre["couleur"] != COQUILLE["safran"]):
            fautes.append(f"{ou} : surtitre, {surtitre}")
        if coquille["graisseDuTitre"] != COQUILLE["graisse"]:
            fautes.append(f"{ou} : titre à {coquille['graisseDuTitre']}")
        surlignage = coquille["surlignage"]
        if surlignage and (surlignage["couleur"] != COQUILLE["blanc"]
                           or COQUILLE["surlignage"] not in surlignage["fond"]):
            fautes.append(f"{ou} : surlignage, {surlignage}")
        pied = coquille["pied"] or {}
        if pied.get("fond") != COQUILLE["pied"]:
            fautes.append(f"{ou} : pied sur {pied.get('fond')}")
        if abs(pied.get("largeur", 0) - visite["largeur"]) > 1:
            fautes.append(f"{ou} : pied large de {pied.get('largeur')}")
        if pied.get("titres") != COQUILLE["colonnes"]:
            fautes.append(f"{ou} : {pied.get('titres')} titres au pied")
        elif pied["couleurDesTitres"] != COQUILLE["safran"]:
            fautes.append(f"{ou} : titres du pied en {pied['couleurDesTitres']}")
        attendues = COQUILLE["colonnes"] if visite["largeur"] >= 1024 else None
        if visite["largeur"] <= 390:
            attendues = 1
        if attendues and pied.get("colonnes") != attendues:
            fautes.append(f"{ou} : pied en {pied.get('colonnes')} colonnes")
    assert not fautes, f"{len(fautes)} écarts à la coquille :\n" + "\n".join(fautes[:60])


#: Le corps des pages du site « Fonction publique : les chiffres », lu dans la
#: même feuille de style : la carte de chiffre (``.chiffre`` : surface blanche,
#: barre safran de 6 points, valeur en Jost à 700, libellé à 600, détail en
#: ``--texte-doux``), le surtitre de section (``.surtitre`` : capitales
#: espacées à 700, en ``--accent``, tiret safran), les titres à 700, la bande
#: alternée (``.section--alt``, ``--surface-2``), les encadrés (``.encadre`` :
#: barre de 5 points, ``--info-fond`` et ``--info-bord``, ``--alerte-fond`` et
#: ``--alerte-bord`` pour l'attention), le plan (``.sommaire-page`` : une carte
#: blanche aux liens nus), l'appel (``.appel``, ici ``.carte-appel`` : pétrole, lueur ``#0f6f72``,
#: bouton safran) et les boutons de l'affiche (``.bouton--safran``,
#: ``.bouton--clair``).
CORPS = {
    "blanc": "rgb(255, 255, 255)", "safran": "rgb(233, 197, 61)",
    "barre": "6px rgb(233, 197, 61)", "graisse": "700", "libelle": "600",
    "doux": "rgb(68, 96, 106)", "accent": "rgb(0, 105, 95)",
    "appui": "rgb(233, 240, 241)",
    "information": ("rgb(227, 244, 241)", "5px rgb(0, 105, 95)"),
    "attention": ("rgb(255, 246, 219)", "5px rgb(184, 134, 11)"),
    "petrole": "rgb(0, 51, 64)", "lueur": "rgb(15, 111, 114)",
    "filet": "rgba(255, 255, 255, 0.55)", "nu": "rgba(0, 0, 0, 0)",
}

#: Ce qui sépare au moins le bord d'une carte de chiffre de sa valeur, en
#: points : la barre de 6 points, et de quoi la détacher du texte.
RETRAIT_D_UN_CHIFFRE = 16

#: Les boutons que l'affiche de l'accueil porte sous son chapeau.
ACTIONS_DE_L_ACCUEIL = 2


def test_le_corps_des_pages_est_celui_du_site_du_parti():
    """Le 9 novembre 2026, la coquille prise (étape 4), les deux sites
    s'écartaient encore par le corps des pages (action 189, étape 5) : six
    engagements en pile de lignes numérotées, la valeur à droite ; des cartes
    de chiffres au libellé posé sur la valeur ; un fond uni d'un bout à l'autre,
    des intertitres de graisses inégales, des surtitres en casse de phrase ;
    un « En clair » blanc à barre safran ; un plan en pastilles ; un appel
    final en carte blanche ; une affiche sans bouton.

    Le propriétaire a tranché : les six engagements passent en grille de
    cartes, trois par deux au large, au gabarit des « Quatre chiffres pour
    commencer ». Le reste se lit dans la feuille de style du site du parti.
    """
    fautes = []
    for visite in mesures():
        accueil = visite["route"] == "./"
        for etat in ("replie", "deplie"):
            corps = visite[etat]["corps"]
            ou = _ou(visite, "fermés" if etat == "replie" else "ouverts")
            for carte in corps["chiffres"]:
                attendu = {"fond": CORPS["blanc"], "barre": CORPS["barre"],
                           "graisse": CORPS["graisse"], "valeurDAbord": True,
                           "graisseDuLibelle": CORPS["libelle"]}
                ecarts = {cle: carte[cle] for cle, valeur in attendu.items()
                          if carte[cle] != valeur}
                if "Jost" not in (carte["police"] or ""):
                    ecarts["police"] = carte["police"]
                if carte["couleurDuDetail"] not in (None, CORPS["doux"]):
                    ecarts["couleurDuDetail"] = carte["couleurDuDetail"]
                # Sur un téléphone, la valeur et son libellé passaient sous la
                # barre, coupés par le bord de la carte.
                if carte["retrait"] < RETRAIT_D_UN_CHIFFRE:
                    ecarts["retrait"] = carte["retrait"]
                if ecarts:
                    fautes.append(f"{ou} : chiffre {carte['nom']}, {ecarts}")
            for surtitre in corps["surtitres"]:
                # Sur le pétrole de la carte d'appel, le surtitre est en
                # safran, comme celui de l'affiche.
                couleur = CORPS["safran" if surtitre["surLePetrole"] else "accent"]
                if (surtitre["casse"] != "uppercase" or surtitre["espace"] <= 0
                        or surtitre["couleur"] != couleur
                        or surtitre["graisse"] != CORPS["graisse"]
                        or surtitre["tiret"] != CORPS["safran"]):
                    fautes.append(f"{ou} : surtitre, {surtitre}")
            fautes += [f"{ou} : intertitre {titre}" for titre in corps["intertitres"]]
            for bande in corps["bandes"]:
                if (bande["fond"] != CORPS["appui"] or bande["fondDuDebord"] != CORPS["appui"]
                        or bande["gauche"] > 0 or bande["droite"] < visite["largeur"]):
                    fautes.append(f"{ou} : bande, {bande}")
            for encadre in corps["encadres"]:
                attendu = CORPS["attention" if encadre["attention"] else "information"]
                if (encadre["fond"], encadre["barre"]) != attendu:
                    fautes.append(f"{ou} : encadré {encadre}")
            for plan in corps["plans"]:
                if (plan["fond"] != CORPS["blanc"] or plan["barre"] != "1px"
                        or plan["titre"] != "Jost 700" or plan["fondDuLien"] != CORPS["nu"]
                        or plan["bordDuLien"] != "0px"):
                    fautes.append(f"{ou} : plan, {plan}")
            for appel in corps["appels"]:
                if (appel["fond"] != CORPS["petrole"] or CORPS["lueur"] not in appel["lueur"]
                        or appel["titre"] != CORPS["blanc"]
                        or appel["bouton"] != CORPS["safran"]):
                    fautes.append(f"{ou} : appel, {appel}")
            actions = corps["actionsDeLAffiche"]
            if actions and (actions[0]["fond"] != CORPS["safran"] or any(
                    (action["fond"], action["bord"]) != (CORPS["nu"], CORPS["filet"])
                    for action in actions[1:]) or not corps["sousLeChapeau"]):
                fautes.append(f"{ou} : boutons de l'affiche, {actions}")
            if not accueil:
                continue
            if len(actions) != ACTIONS_DE_L_ACCUEIL:
                fautes.append(f"{ou} : {len(actions)} boutons à l'affiche")
            if len(corps["bandes"]) < 2:
                fautes.append(f"{ou} : {len(corps['bandes'])} bandes alternées")
            if len(corps["appels"]) != 1:
                fautes.append(f"{ou} : {len(corps['appels'])} appels")
            grille = (corps["colonnesDesEngagements"], corps["rangeesDesEngagements"])
            if visite["largeur"] >= 1024 and grille != (3, 2):
                fautes.append(f"{ou} : engagements en {grille[0]} colonnes, {grille[1]} rangées")
            if visite["largeur"] <= 390 and grille != (1, 6):
                fautes.append(f"{ou} : engagements en {grille[0]} colonnes, {grille[1]} rangées")
    assert not fautes, f"{len(fautes)} écarts au corps des pages :\n" + "\n".join(fautes[:60])


#: Les figures et la saisie du site du parti, lues dans sa feuille de style
#: (``assets/css/style.css`` : ``.figure``, ``.choix``, ``.tableau-defilant``,
#: ``thead th``, ``tbody tr:hover``, ``input``, ``select``). Le bord fort est
#: celui de ce site, ``--trait-champ``, un ton plus sombre que le
#: ``--bordure-forte`` du parti : il tient 3 pour 1 sur les trois fonds clairs.
FIGURES = {
    "blanc": "rgb(255, 255, 255)", "filet": "1px rgb(195, 211, 214)",
    "petrole": "rgb(0, 51, 64)", "bord": "2px rgb(107, 133, 140)",
    "cadre": "1px rgb(195, 211, 214) 8px", "entete": "rgb(233, 240, 241)",
    "survol": "rgb(253, 244, 210)", "rayon": "8px",
}

#: La cible tactile d'une pastille et la hauteur d'un champ, en points.
HAUTEUR_D_UN_CONTROLE = 44

#: Ce qu'un texte de treize unités d'un tracé fait à l'écran, en pixels : en
#: deçà il ne se lit plus, au-delà le tracé est une image agrandie.
TEXTE_D_UN_TRACE = (11, 16)


def test_les_figures_et_la_saisie_sont_celles_du_site_du_parti():
    """Le 9 novembre 2026, le corps des pages pris (étape 5), les deux sites
    s'écartaient encore par leurs figures et par la saisie (action 189,
    étape 6). Chez le parti : une carte de figure blanche sans filet de
    couleur, la légende au-dessus du tracé, en ligne, le tracé sur toute la
    largeur de la carte ; des choix en pastilles rondes de 44 points, la
    cochée pleine de pétrole ; des tableaux dans un cadre arrondi, l'en-tête
    teinté, la ligne survolée surlignée ; des champs de 44 points à bord fort
    et au rayon de 8 points. Ici : un filet safran sur la carte, la légende à
    droite d'un tracé aux deux tiers de la carte, des bascules carrées dont la
    cochée est pleine de safran, des tableaux nus, des champs de 54 points.
    """
    fautes = []
    for visite in mesures():
        large = visite["largeur"] >= 1024
        for etat in ("replie", "deplie"):
            figures = visite[etat]["figures"]
            ou = _ou(visite, "fermés" if etat == "replie" else "ouverts")
            for carte in figures["cartes"]:
                if (carte["fond"], carte["filet"]) != (FIGURES["blanc"], FIGURES["filet"]):
                    fautes.append(f"{ou} : carte de figure, {carte}")
            for trace in figures["traces"]:
                ecarts = []
                if not trace["legendeAuDessus"]:
                    ecarts.append("légende hors du dessus")
                if large and not trace["enLigne"]:
                    ecarts.append("légende en colonne")
                if trace["largeur"] < trace["place"] - 2:
                    ecarts.append("tracé plus étroit que sa carte")
                if large and not (TEXTE_D_UN_TRACE[0] <= trace["texte"] <= TEXTE_D_UN_TRACE[1]):
                    ecarts.append("textes hors de la taille de lecture")
                if ecarts:
                    fautes.append(f"{ou} : tracé, {', '.join(ecarts)}, {trace}")
            for pastille in figures["pastilles"]:
                attendu = ({"fond": FIGURES["petrole"], "couleur": FIGURES["blanc"]}
                           if pastille["cochee"]
                           else {"fond": FIGURES["blanc"], "bord": FIGURES["bord"]})
                if (any(pastille[cle] != valeur for cle, valeur in attendu.items())
                        or pastille["rayon"] < HAUTEUR_D_UN_CONTROLE / 2
                        or pastille["hauteur"] < HAUTEUR_D_UN_CONTROLE):
                    fautes.append(f"{ou} : pastille, {pastille}")
            for tableau in figures["tableaux"]:
                if (tableau["cadre"] != FIGURES["cadre"] or tableau["fond"] != FIGURES["blanc"]
                        or (not tableau["plie"]
                            and tableau["entete"] not in (None, FIGURES["entete"]))):
                    fautes.append(f"{ou} : tableau, {tableau}")
            if figures["survolDesLignes"] != FIGURES["survol"]:
                fautes.append(f"{ou} : ligne survolée, {figures['survolDesLignes']}")
            for champ in figures["champs"]:
                if (champ["hauteur"] != HAUTEUR_D_UN_CONTROLE
                        or champ["bord"] != FIGURES["bord"]
                        or champ["rayon"] != FIGURES["rayon"]):
                    fautes.append(f"{ou} : champ, {champ}")
    assert not fautes, (f"{len(fautes)} écarts aux figures et à la saisie :\n"
                        + "\n".join(sorted(set(fautes))[:80]))


def test_tout_texte_se_detache_de_son_fond():
    """Un texte se lit sur son fond : 4,5 pour 1 au moins entre leurs
    luminances, 3 pour 1 en grand — 24 px, ou 18,66 px en gras. WCAG 1.4.3, et
    la règle ``color-contrast`` d'axe, que joue Lighthouse (action 174) : le
    25 octobre 2026, le manque en euros des cartes de résultats, écrit en
    ``--manque`` sur le fond des cartes, n'y faisait que 3,75. La couleur du
    texte se fond sur le premier fond opaque de ses ancêtres ; sur une image
    ou un dégradé, elle ne se calcule pas, et le texte est laissé de côté,
    comme axe le laisse.
    """
    fautes = [f"{_ou(visite, 'fermés' if etat == 'replie' else 'ouverts')} : {texte}"
              for visite in mesures_des_deux_editions() for etat in ("replie", "deplie")
              for texte in visite[etat]["contrastes"]]
    assert not fautes, f"{len(fautes)} textes trop pâles :\n" + "\n".join(fautes[:60])


#: Le plus grand vide admis entre deux blocs qui se suivent : quarante points
#: sur un téléphone, où chaque ligne de blanc repousse la suivante hors de
#: l'écran, cinquante-six au large.
VIDE_MAXIMAL = {320: 40, 390: 40, 768: 56, 1024: 56, 1440: 56}


def test_aucune_page_ne_laisse_de_grand_vide():
    """Un blanc sépare deux blocs ; au-delà, il ne sépare plus, il éloigne.

    Le 23 octobre 2026, le propriétaire trouvait « beaucoup d'espaces sans
    justification » : soixante-quatre points entre le formulaire de l'accueil
    et les engagements, quarante-huit au-dessus de chaque titre de section sur
    un téléphone, une ligne vide réservée sous chaque graphique à une aide au
    clavier invisible. Le plus grand vide de chaque page est tenu.
    """
    fautes = []
    for visite in mesures_des_deux_editions():
        seuil = VIDE_MAXIMAL[visite["largeur"]]
        for vide in visite["replie"]["vides"]:
            if vide["vide"] > seuil:
                fautes.append(f"{_ou(visite, 'fermés')} : {vide['vide']} points entre "
                              f"{vide['entre']}")
    assert not fautes, f"{len(fautes)} vides :\n" + "\n".join(fautes[:60])


#: Les tailles de police que l'accueil emploie au large, en points : le texte
#: et ses deux voisins, le chapeau, l'intertitre, les chiffres et le titre.
TAILLES_ACCUEIL = 9

#: Ce que la coquille du site du parti a rendu à l'accueil le 9 novembre 2026,
#: et rien d'autre : le surtitre en capitales, et le gras de ses titres.
SURTITRE_DE_L_AFFICHE = "p.surtitre"
GRAISSE_MAXIMALE = 700


def test_l_accueil_se_compose_sur_une_seule_echelle():
    """L'accueil retouché le 5 novembre 2026 (compétence unslop) : la
    hiérarchie vient de la taille et de la couleur, plus des capitales ni de la
    graisse. Il comptait 32 libellés en capitales espacées, cinq graisses, de
    400 à 900, 22 tailles, dont des fractionnaires (14,4 et 15,6 points), un
    italique d'insistance, et des centaines de marges hors de la grille de
    4 points — 9,6, 11,2, 13,6 dans les cases et les lignes de questions.

    Aucune capitale par le style, aucun italique, aucune graisse au-delà de
    600, à toute largeur ; au large, une échelle courte de tailles entières, et
    chaque marge, retrait ou écart sur la grille de 4 points.

    Le 9 novembre 2026, le propriétaire a voulu que le site « reprenne encore
    plus l'aspect » de celui du parti, dont le surtitre est en capitales
    espacées et les titres à 700 : ces deux points lui sont rendus, le reste de
    la règle tient.
    """
    fautes = []
    accueil = [visite for visite in mesures() if visite["route"] == "./"]
    assert accueil, "l'accueil n'a pas été visité"
    for visite in accueil:
        for etat in ("replie", "deplie"):
            ou = _ou(visite, "fermés" if etat == "replie" else "ouverts")
            typo = visite[etat]["typographie"]
            fautes += [f"{ou} : en capitales, {nom}" for nom in typo["capitales"]
                       if not nom.startswith(SURTITRE_DE_L_AFFICHE)]
            fautes += [f"{ou} : en italique, {nom}" for nom in typo["italiques"]]
            lourdes = sorted(g for g in typo["graisses"] if int(g) > GRAISSE_MAXIMALE)
            if lourdes:
                fautes.append(f"{ou} : graisses {lourdes}")
            if visite["largeur"] != 1440:
                continue
            tailles = sorted(float(t) for t in typo["tailles"])
            if len(tailles) > TAILLES_ACCUEIL or any(t != round(t) for t in tailles):
                fautes.append(f"{ou} : {len(tailles)} tailles, {tailles}")
            fautes += [f"{ou} : hors grille, {cote}" for cote in typo["horsGrille"]]
    assert not fautes, f"{len(fautes)} écarts :\n" + "\n".join(fautes[:80])


def test_aucune_page_ne_leve_d_erreur_a_aucune_largeur():
    """Redessiner un graphique à la largeur de l'écran passe par le script :
    une exception y laisserait la page à moitié rendue."""
    fautes = [f"{_ou(visite, 'fermés')} : {erreur}"
              for visite in mesures_des_deux_editions() for erreur in visite["erreurs"]]
    assert not fautes, "\n".join(fautes)


#: Les alertes de l'onglet « Issues » qu'on garde, chacune pour sa raison.
#: `bday` est la valeur que la norme HTML et le critère 1.3.5 des WCAG (RGAA
#: 11.13) donnent à une date de naissance entière
#: (`test_les_champs_qui_decrivent_la_personne_sont_reconnaissables`) ;
#: l'autoremplissage de Chrome ne connaît que `bday-day`, `bday-month` et
#: `bday-year`, et dit « non standard » toute autre valeur où se lit « bday ».
ALERTES_ADMISES = {
    'FormInputHasWrongButWellIntendedAutocompleteValueError input#naissance[autocomplete="bday"]',
}


def test_aucune_page_ne_porte_d_alerte_dans_l_onglet_issues():
    """Ce que l'onglet « Issues » des outils de développement de Chrome
    signale — un champ sans `id` ni `name`, une valeur d'`autocomplete` qu'il
    ne connaît pas — se voit de qui ouvre la console : chaque alerte se
    corrige, ou se déclare dans `ALERTES_ADMISES` avec sa raison."""
    fautes = sorted({f"{visite['route'][:40]} : {alerte}"
                     for visite in mesures_des_deux_editions() for alerte in visite["alertes"]
                     if alerte not in ALERTES_ADMISES})
    assert not fautes, f"{len(fautes)} alertes :\n" + "\n".join(fautes)


def test_un_trace_et_sa_legende_se_voient_ensemble():
    """La légende touche son tracé, au-dessus ou à côté, et les deux tiennent
    dans un seul écran : la lecture au survol écrit ses valeurs dans la
    légende, qu'il faut donc voir en même temps que la courbe qu'on touche."""
    fautes = []
    for visite in mesures_des_deux_editions():
        for trace in visite["deplie"]["traces"]:
            lieu = f"{_ou(visite, 'ouverts')}, « {trace['nom'][:60]} »"
            if trace["ecart"] > 24:
                fautes.append(f"{lieu} : {trace['ecart']} points entre le tracé et sa légende")
            if trace["etendue"] > trace["place"]:
                fautes.append(f"{lieu} : tracé et légende font {trace['etendue']} points, "
                              f"l'écran en montre {trace['place']}")
    assert not fautes, f"{len(fautes)} tracés loin de leur légende :\n" + "\n".join(fautes[:60])


#: Les pages dont les rangées repliées gardent côte à côte leurs valeurs
#: courtes. Chaque page des étapes 4 à 10 de l'action 173 s'y ajoute quand on
#: la reprend : le 23 octobre 2026, à 320 points, Droits non cotisés et les
#: résultats du simulateur empilaient encore, en fiche, deux valeurs courtes
#: que la colonne minimale de 8,5 rem ne laisse pas tenir ensemble. Simuler,
#: le formulaire et ses résultats, à l'étape 4 ; Coût, à l'étape 5 ;
#: Pourquoi changer, à l'étape 6 ; Partager et Le saviez-vous ?, à l'étape 7 ;
#: Carrières types, à l'étape 8, où une rangée en porte sept ; Droits non
#: cotisés, à l'étape 9 ; Méthode et sources, à l'étape 10 : toutes les pages
#: du site.
COTE_A_COTE = ROUTES


def test_deux_valeurs_courtes_d_une_rangee_repliee_se_lisent_cote_a_cote():
    """Un tableau replié garde côte à côte les valeurs courtes d'une rangée,
    qu'on lit ensemble — aujourd'hui, avec notre programme ; les sept
    générations d'une carrière type — : deux par ligne au moins, jamais une.

    Le pli comptait dans leur longueur le texte des bulles du glossaire, qu'on
    ne voit pas tant qu'on ne les ouvre pas : sur l'accueil, à 390 points, une
    case qui portait « trimestres » ou « décote » passait pour une phrase,
    prenait la ligne entière et rejetait sa voisine dessous — trois rangées sur
    dix, quand les sept autres restaient côte à côte (action 173, étape 3).
    La règle ne comptait que les rangées de deux valeurs ; à 320 points, une
    fiche de trois et plus les mettait une par ligne, la colonne de 8,5 rem
    n'en laissant pas tenir deux : chaque carrière de Carrières types sur sept
    lignes, la grille sur 5 199 pixels (action 173, étape 8).
    """
    fautes = [f"{_ou(visite, 'fermés' if etat == 'replie' else 'ouverts')} : {rangee}"
              for visite in mesures() if visite["route"] in COTE_A_COTE
              for etat in ("replie", "deplie")
              for rangee in visite[etat]["empilees"]]
    assert not fautes, f"{len(fautes)} rangées empilées :\n" + "\n".join(fautes[:60])


def test_une_grille_repliee_garde_ses_colonnes():
    """Une grille se lit en colonnes : la génération 1940 d'une carrière type
    sous celle de la carrière d'avant, sous l'en-tête qui la nomme.

    Une grille, c'est plus de trois colonnes de nombres courts sous des
    en-têtes courts : les écarts de Carrières types, une génération par
    colonne. Repliée, elle met sur une ligne autant de valeurs d'une rangée que
    la largeur en tient. À 390 points, elle passait en fiche, deux valeurs par
    ligne : sept générations sur quatre lignes, chaque carrière sur 247 pixels
    et la grille sur 3 210, quand ses sept valeurs tiennent sur une ligne de
    351 (action 173, étape 8).
    """
    fautes = [f"{_ou(visite, 'fermés' if etat == 'replie' else 'ouverts')} : {rangee}"
              for visite in mesures_des_deux_editions() for etat in ("replie", "deplie")
              for rangee in visite[etat]["grilles"]]
    assert not fautes, f"{len(fautes)} rangées de grille éparpillées :\n" + "\n".join(fautes[:60])


#: Dès cette largeur, les schémas de Sankey qu'une carte compare vont de front.
#: À 1 440 points, ceux de la carte « Qui paie quoi », le système actuel et la
#: proposition, s'empilaient sur 1 340 pixels, pour un écran de 900 : on ne
#: voyait jamais le second avec le premier (action 173, étape 5).
DEUX_SCHEMAS_DE_FRONT = 1024


def test_les_schemas_qu_une_carte_compare_se_voient_ensemble():
    """Deux schémas à la même échelle se comparent d'un regard : de front dès
    qu'il y a la place, à la même hauteur, et au bureau tous deux dans un seul
    écran, de leurs titres au bas du plus haut. Un milliard y a la même
    épaisseur ; encore faut-il voir les deux épaisseurs en même temps.

    Sur la tablette en largeur, sous un bandeau de deux rangées, ils prennent à
    peu près toute la hauteur de l'écran : la borne n'y est pas tenue, que le
    moindre nœud de plus ferait tomber, et leurs caisses, alignées en haut, s'y
    comparent quand même. Sur un téléphone et une tablette en hauteur, ils
    restent l'un sous l'autre, chacun à la largeur de la colonne.
    """
    fautes = []
    for visite in mesures():
        lieu = _ou(visite, "fermés")
        if visite["route"] == "cout/":
            assert visite["replie"]["schemas"], f"{lieu} : la carte des flux n'a plus deux schémas"
        if visite["largeur"] < DEUX_SCHEMAS_DE_FRONT:
            continue
        for carte in visite["replie"]["schemas"]:
            if carte["colonnes"] < carte["nombre"] or carte["rangees"] > 1:
                fautes.append(f"{lieu}, carte {carte['carte']} : {carte['nombre']} schémas sur "
                              f"{carte['colonnes']} colonne(s) et {carte['rangees']} rangée(s)")
            au_bureau = (visite["largeur"], visite["hauteur"]) == ECRANS[-1]
            if au_bureau and carte["etendue"] > carte["place"]:
                fautes.append(f"{lieu}, carte {carte['carte']} : les schémas s'étagent sur "
                              f"{carte['etendue']} points, pour {carte['place']} à l'écran")
    assert not fautes, f"{len(fautes)} schémas loin l'un de l'autre :\n" + "\n".join(fautes)


#: Les neuf pages toutes faites, aux deux écrans que Lighthouse émule, et une page
#: dont le pilote ôte l'``onload`` de la feuille entière.
STYLES = [{"route": route, "largeur": largeur, "hauteur": hauteur}
          for route in ROUTES if "#" not in route
          for largeur, hauteur in CHARGEMENTS] + [
    {"route": "risque/", "largeur": 390, "hauteur": 800, "sans_onload": True}]


@functools.lru_cache(maxsize=None)
def _styles() -> list[dict]:
    """Chaque page ouverte deux fois : avec la feuille entière, puis la feuille
    refusée au navigateur, la page n'ayant que le style de son en-tête."""
    rendus = jouer_ensemble(*({"styles": STYLES[debut:debut + 4]}
                               for debut in range(0, len(STYLES), 4)))
    return [cas for rendu in rendus for cas in rendu["styles"]]


def test_chaque_page_se_peint_avec_son_seul_style():
    """Le style qu'une page porte en tête suffit à la peindre telle que la
    feuille entière la peint : chaque élément à la même place, de la même taille,
    dans la même couleur et la même police — routeur passé, tableaux repliés. Il
    ne lui manque rien qu'on verrait arriver avec la feuille entière (action 174,
    proposition du 27 octobre 2026)."""
    fautes = [f"{cas['route']} à {cas['largeur']} points : " + " ; ".join(cas["ecarts"])
              for cas in _styles() if cas.get("ecarts")]
    assert not fautes, "\n".join(fautes)


def test_le_style_d_une_page_ne_tient_pas_aux_boites_que_chromium_donne_aux_mots():
    """Un élément en ligne sans décor, le mot du glossaire, n'a pas de boîte à
    lui : son cadre est celui de ce qu'il porte, le mot souligné de pointillé.
    Chromium lui en donne parfois une en chargeant la page, et la garde ; son
    cadre perd alors le point du pointillé. La suite rougissait ainsi une fois
    sur dix, un point sur Coût ou sur Carrières types, la page peinte pareil.
    Le pilote force ici ces boîtes sur la page au seul style : la comparaison
    doit n'y rien voir, et le forçage avoir bougé au moins un cadre. Carrières
    types a quitté l'essai le 16 novembre 2026 : son mot du glossaire est passé
    dans une bulle (action 189, étape 2), et Pourquoi changer, qui en montre,
    l'a remplacée."""
    cas = jouer({"ecrans": [], "routes": [], "chargements": [], "adresses": [],
                 "styles": [{"route": route, "largeur": 390, "hauteur": 800,
                             "boites_forcees": True}
                            for route in ("cout/", "risque/")]})["styles"]
    for page in cas:
        assert page["boites_forcees"] > 0, f"{page['route']} : aucune boîte forcée n'a bougé"
        assert not page["ecarts"], f"{page['route']} : " + " ; ".join(page["ecarts"])


def test_la_feuille_entiere_devient_effective_meme_sans_son_onload():
    """Déclarée pour l'impression, la feuille entière ne bloque pas l'affichage ;
    son ``onload`` la rend effective une fois chargée. Une politique de sécurité
    qui refuse les gestionnaires en ligne le neutraliserait : le routeur le fait
    alors, sans quoi les gestes et les résultats resteraient sans style."""
    for cas in _styles():
        assert cas["media"] == "all", (
            f"{cas['route']} à {cas['largeur']} points"
            f"{' sans son onload' if cas.get('sans_onload') else ''} : "
            f"la feuille entière reste en « {cas['media']} »")


def _retrecissements(largeur: int):
    """Les pages de schémas de front, rétrécies à cet écran : la visite et ce
    que la page a fait de la fenêtre qui rétrécit."""
    retrecies = [(visite, retrecie) for visite in mesures() for retrecie in visite["retrecie"] or []
                 if retrecie["largeur"] == largeur]
    assert retrecies, f"aucune page de schémas rétrécie de {RETRECIR['depuis']} à {largeur} points"
    return retrecies


def test_une_fenetre_retrecie_redessine_ses_schemas_a_leur_demi_colonne():
    """Une fenêtre qu'on rétrécit au large garde ses schémas de front à leur
    taille : la page se redessine sur place, chacun à sa nouvelle demi-colonne,
    ses textes à la taille que la feuille de style leur donne.

    Le redimensionnement ne redessinait une page qu'en passant les 720 points,
    où ses courbes changent de cadre ; un schéma dessiné à la demi-colonne du
    bureau, 532 unités, se serait montré sur 432 points sur la tablette,
    réduit d'un cinquième. Ici la fenêtre tombe à 900 points : la demi-colonne
    à 370, loin des 480 du dessin tout fait.
    """
    fautes = []
    for visite, retrecie in _retrecissements(900):
        lieu = f"{visite['route'][:40]}, de {visite['largeur']} à {retrecie['largeur']} points"
        if not retrecie["redessinee"]:
            fautes.append(f"{lieu} : la page ne s'est pas redessinée")
        for schema in retrecie["schemas"]:
            if abs(schema["dessin"] - schema["montre"]) > 4:
                fautes.append(f"{lieu} : un schéma dessiné sur {schema['dessin']} unités "
                              f"se montre sur {schema['montre']} points")
    assert not fautes, "\n".join(fautes)


def test_une_page_toute_faite_garde_son_dessin_dans_la_tolerance_de_la_colonne():
    """Le dessin tout fait des schémas de front, 480 unités, convient aux
    demi-colonnes de 432 à 532 points : la fenêtre qui passe de 1 440 à
    1 024 points ne redessine pas la page, dont le moteur n'a pas à charger ;
    ses schémas se montrent à moins de 12 % de leur dessin."""
    fautes = []
    for visite, retrecie in _retrecissements(1024):
        lieu = f"{visite['route'][:40]}, de {visite['largeur']} à {retrecie['largeur']} points"
        if "#" not in visite["route"] and retrecie["redessinee"]:
            fautes.append(f"{lieu} : la page toute faite s'est redessinée pour 11 % d'écart")
        for schema in retrecie["schemas"]:
            if abs(schema["dessin"] - schema["montre"]) > 0.12 * schema["dessin"] + 4:
                fautes.append(f"{lieu} : un schéma dessiné sur {schema['dessin']} unités "
                              f"se montre sur {schema['montre']} points")
    assert not fautes, "\n".join(fautes)


def test_l_image_d_une_carte_pose_de_front_les_schemas_qu_elle_compare():
    """L'image que compose « Partager » a 1 200 pixels de large, quel que soit
    l'écran qui la compose : les schémas qu'une carte compare s'y posent de
    front, chacun sur sa moitié, à la même hauteur, quand ils y tiennent sans
    rétrécir — dessinés à la demi-colonne, ou à la largeur d'un téléphone.
    Aucun n'y rétrécit : ses textes y gardent au moins la taille que la page
    leur donne. Ceux que la tablette en hauteur dessine sur sa colonne
    entière s'y empilent, chacun à toute sa largeur.

    Elle les empilait toujours : ceux qu'un téléphone de 320 points dessine y
    prenaient près de quatre fois leur taille, et l'image près de cinq mille
    pixels de haut. Posés de front sans y regarder, ceux de la tablette en
    hauteur y auraient eu des textes de dix pixels.
    """
    fautes = []
    for visite in mesures():
        if visite["route"] != "cout/":
            continue
        lieu = _ou(visite, "ouverts")
        image = visite["image"]
        assert image and image["largeur"], f"{lieu} : « Partager » n'a composé aucune image"
        traces = image["traces"]
        if len(traces) != 2:
            fautes.append(f"{lieu} : {len(traces)} schémas dans l'image, deux attendus")
            continue
        for trace, dessin in zip(traces, image["dessins"]):
            if trace["largeur"] < dessin:
                fautes.append(f"{lieu} : un schéma dessiné sur {dessin} unités rétrécit "
                              f"à {trace['largeur']} pixels dans l'image")
        if visite["largeur"] < 768 or visite["largeur"] >= DEUX_SCHEMAS_DE_FRONT:
            gauche, droite = sorted(traces, key=lambda trace: trace["x"])
            if gauche["y"] != droite["y"] or gauche["x"] + gauche["largeur"] > droite["x"]:
                fautes.append(f"{lieu} : les schémas de l'image ne sont pas de front — {traces}")
    assert not fautes, f"{len(fautes)} images :\n" + "\n".join(fautes)


def test_les_quatre_systemes_se_comparent_d_un_seul_regard():
    """Les quatre pensions que la carrière vaudrait, dans un seul écran : du
    titre du premier système au montant du dernier, rien à faire défiler."""
    fautes = []
    for visite in mesures():
        if visite["route"] != RESULTATS:
            continue
        montants = visite["replie"]["montants"]
        assert montants and montants["nombre"] == 4, f"{_ou(visite, 'fermés')} : {montants}"
        if montants["etendue"] > montants["place"]:
            fautes.append(f"{_ou(visite, 'fermés')} : les quatre montants s'étagent sur "
                          f"{montants['etendue']} points, pour {montants['place']} à l'écran")
    assert not fautes, "\n".join(fautes)


def test_les_trois_systemes_de_l_edition_neutre_se_comparent_d_un_seul_regard():
    """Comme les quatre du parti, et de front au bureau : trois colonnes, sans la
    place vide du quatrième."""
    vues = [visite for visite in mesures_neutres() if "#" in visite["route"]]
    assert len(vues) == len(CHARGEMENTS)
    for visite in vues:
        montants = visite["replie"]["montants"]
        assert montants and montants["nombre"] == 3, f"{_ou(visite, 'fermés')} : {montants}"
        assert montants["etendue"] <= montants["place"], f"{_ou(visite, 'fermés')} : {montants}"
        if visite["largeur"] >= 768:
            assert montants["colonnes"] == 3, f"{_ou(visite, 'fermés')} : {montants}"


#: Dès cette largeur, les cartes à publier vont deux par ligne. À 1 024 points,
#: la tablette en largeur, la grille les rangeait une par une, sur 944 points :
#: un chiffre de 110 pixels, une carte par écran, et Le saviez-vous ? sur près
#: de onze mille pixels, deux fois plus qu'au bureau (action 173, étape 7).
DEUX_CARTES_DE_FRONT = 1024

#: La plus petite taille, en pixels, de ce qu'on lit sur une carte : sa phrase
#: et son détail. L'aperçu réduit l'image ; il ne la réduit pas sous ce qui se
#: lit.
TAILLE_LUE_MINIMALE = 12


def test_les_cartes_a_publier_vont_deux_par_ligne_et_se_lisent():
    """Les cartes se comparent, deux par ligne dès qu'il y a la place, et chacune
    se lit : sa phrase et son détail ne tombent jamais sous douze pixels.

    Deux de front à 1 024 points, dans l'image réduite, porteraient leur détail
    à neuf pixels : les cartes y prennent les tailles de lecture du
    téléphone, et ne reprennent le format de l'image que le temps de la
    composer.
    """
    fautes = []
    for visite in mesures():
        lieu = _ou(visite, "fermés")
        if visite["route"] in ("partager/", "saviez-vous/"):
            assert visite["replie"]["cartes"], f"{lieu} : aucune grille de cartes"
        for grille in visite["replie"]["cartes"]:
            if visite["largeur"] >= DEUX_CARTES_DE_FRONT and grille["colonnes"] < 2:
                fautes.append(f"{lieu} : une carte par ligne, sur {grille['largeur']} points")
            if grille["plusPetite"] < TAILLE_LUE_MINIMALE:
                fautes.append(f"{lieu} : une carte se lit à {grille['plusPetite']} pixels")
    assert not fautes, f"{len(fautes)} grilles de cartes :\n" + "\n".join(fautes)


def test_l_adresse_d_une_carte_ne_se_coupe_que_faute_de_place():
    """Le pied d'une carte porte le compte et l'adresse, un seul mot de
    trente-six signes. Quand les deux ne tiennent pas sur une ligne, l'adresse
    passe sous le compte, entière ; elle ne se coupe en plein mot que si elle ne
    tient pas, seule, sur une ligne du pied. Le compte allongé en @pliberalfr
    (28 octobre 2026), elle se coupait à 390 points, le téléphone le plus
    courant : « …/#simulateu », puis « r »."""
    fautes = []
    for visite in mesures():
        for grille in visite["replie"]["cartes"]:
            fautes += [f"{_ou(visite, 'fermés')} : {adresse}"
                       for adresse in grille["adressesCoupees"]]
    assert not fautes, f"{len(fautes)} adresses coupées :\n" + "\n".join(fautes)


# -- les gestes qui se chevauchent -------------------------------------------

#: Ce que les courses retiennent : le paquet de données, que le premier calcul
#: charge, et le lecteur des PDF, qu'un relevé déposé charge.
PAQUET = "moteur/donnees.json"
LECTURE_PDF = "moteur/js/lecture-pdf.js"

#: La page a fini — rendue, ou en échec.
PRETE = '"pret" in document.body.dataset'

#: Un relevé du régime général, tel qu'on le télécharge en texte.
RELEVE = """Relevé de carrière
Régime général
Année Employeur ou situation Revenu d'activité Trimestres
1998 GARAGE MARTIN 94 500 4
1999 GARAGE MARTIN 98 200 4
2001 SOCIETE DUPONT SA 112 400 4
"""


def _releve_ratp(periode: str) -> str:
    """Un relevé d'info-retraite qui entre à la RATP en 2023."""
    return ("Relevé de carrière\nDétail de votre carrière\n"
            "Employeur/activité Date début Date fin Revenus* Régime(s)\nTRANSPORTS\n"
            f"{periode}\n01/01/2024 31/12/2024 32 000 € CRP RATP\n")


#: Le mois d'entrée que le formulaire porte après le dépôt, et ce qu'il en dit.
MOIS_D_ENTREE = """(() => {
  const menu = document.querySelector('#contenu select[name="entree_agent_ratp"]');
  return { mois: menu && menu.value, menus: document.querySelectorAll(
             '#contenu select[name^="entree_"]').length,
           rapport: document.querySelector("#contenu .rapport-releve").textContent };
})()"""


def _deposer(nom: str, texte: str) -> str:
    """Le geste de qui dépose un fichier sur l'encadré du relevé."""
    return f"""(() => {{
      const transfert = new DataTransfer();
      transfert.items.add(new File([{json.dumps(texte)}], {json.dumps(nom)}));
      document.querySelector("#contenu .depot").dispatchEvent(new DragEvent("drop",
        {{ dataTransfer: transfert, bubbles: true, cancelable: true }}));
      return true;
    }})()"""


#: Les messages d'erreur que la page porte en tête.
MESSAGES = ('({messages: [...document.querySelectorAll("#contenu > .erreur")]'
            '.map((m) => m.textContent.slice(0, 60))})')


def _rendus(nom: str, gestes: list[dict]) -> dict:
    """Le simulateur ouvert sur une carrière, que le moteur doit calculer ; le
    paquet refusé une demi-seconde après sa demande, les ``gestes`` faits
    entre-temps."""
    return {
        "nom": nom, "depart": "simuler/#naissance=1980", "retenir": [PAQUET],
        "etapes": [{"attendre": PAQUET}, *gestes, {"pause": 500}, {"refuser": PAQUET},
                   {"jusqua": PRETE}, {"pause": 300}],
        "rendre": MESSAGES,
    }


#: L'option « agent de conduite » du deuxième métier est-elle grisée, après un tri du menu ?
NOTER_LA_CONDUITE = """(() => {
  const menu = document.querySelector('select[name="metier2_statut"]');
  menu.dispatchEvent(new Event("input", { bubbles: true }));
  window.conduite = [...window.conduite ?? [],
    menu.querySelector('option[value="agent_sncf_conduite"]').disabled];
})()"""

#: Ce qui se lit sous le menu du métier, une fois choisi.
SOUS_LE_METIER = ('document.getElementById("statut-non-calcules").innerText.trim()'
                  '.replace(/\\s/g, " ")')


def _changer_de_metier(statut: str) -> list[dict]:
    """Le lecteur prend un autre métier au menu ; ce qui se lit alors dessous."""
    return [{"geste": f"""(() => {{
      const menu = document.querySelector('select[name="statut"]');
      menu.value = {json.dumps(statut)};
      menu.dispatchEvent(new Event("input", {{ bubbles: true }}));
    }})()"""}, {"noter": statut, "valeur": SOUS_LE_METIER}]


COURSES = [
    *({
        "nom": f"le métier choisi sur {depart}", "depart": depart, "retenir": [],
        "etapes": [{"jusqua": PRETE}, {"noter": "l'exemple", "valeur": SOUS_LE_METIER},
                   *_changer_de_metier("marin"), *_changer_de_metier("artisan"),
                   *_changer_de_metier("salarie_prive_cadre")],
    } for depart in ("simuler/", "./")),
    _rendus("un rendu", []),
    _rendus("deux rendus", [{"geste": 'location.hash = "naissance=1981"'}]),
    {
        # La page Coût toute faite, recalculée sur place sous un réglage, deux
        # fois de suite, le paquet refusé chaque fois.
        "nom": "deux échecs de suite", "depart": "cout/", "retenir": [PAQUET],
        "etapes": [
            {"jusqua": PRETE},
            {"geste": 'location.hash = "indexation=prix"'},
            {"refuser": PAQUET}, {"jusqua": PRETE},
            {"geste": 'location.hash = "indexation=masse_salariale"'},
            {"refuser": PAQUET}, {"jusqua": PRETE}, {"pause": 300},
        ],
        "rendre": MESSAGES,
    },
    *({
        # Un relevé qui entre à la RATP l'année de sa fermeture, daté puis non.
        "nom": nom, "depart": "simuler/#naissance=1995-01-01&liquidation=2059-02",
        "retenir": [],
        "etapes": [{"jusqua": PRETE}, *(etape for texte in textes for etape in (
            {"geste": _deposer("releve.txt", texte)},
            {"jusqua": 'document.querySelector("#contenu .rapport-releve")'
                       '.textContent.includes("années lues")'}, {"pause": 500}))],
        "rendre": MOIS_D_ENTREE,
    } for nom, textes in (
        ("relevé daté", [_releve_ratp("02/10/2023 31/12/2023 9 000 € CRP RATP")]),
        ("relevé sans date", [_releve_ratp("02/10/2023 31/12/2023 9 000 € CRP RATP"),
                              _releve_ratp("2023 9 000 € 4 trimestres CRP RATP")]))),
    {
        # L'agent de la SNCF depuis 2012, puis le salarié du privé, qui prendraient la conduite en 2022.
        "nom": "changement d'emploi", "depart": "simuler/#naissance=1985-01-01&debut=2012-01-01"
            "&statut=agent_sncf&metier2_debut=2022-01-01&metier2_statut=salarie_prive_non_cadre"
            "&metier2_salaire=1", "retenir": [],
        "etapes": [{"jusqua": PRETE}, {"geste": NOTER_LA_CONDUITE}, {"geste": """(() => {
          const statut = document.querySelector('select[name="statut"]');
          statut.value = "salarie_prive_non_cadre";
          statut.dispatchEvent(new Event("input", { bubbles: true }));
        })()"""}, {"geste": NOTER_LA_CONDUITE}],
        "rendre": "({ grisees: window.conduite })",
    },
    {
        # Le bilan d'une vie au salaire moyen, sa section ouverte par l'adresse.
        "nom": "d'une génération à l'autre", "depart": "simuler/#bilan-de-vie&naissance=1982"
            "&debut=22&liquidation=64&unite_revenu=moyen&salaire=1.0", "retenir": [],
        "etapes": [{"jusqua": PRETE}, {"pause": 300}],
        "rendre": """(() => {
          const table = [...document.querySelectorAll("#bilan-de-vie table")]
            .find((t) => t.tHead.textContent.includes("Total sur la vie"));
          return { large: table.getBoundingClientRect().width > 0,
                   colonnes: table.tHead.rows[0].cells.length, plie: "plie" in table.dataset };
        })()""",
    },
    {
        # Un PDF déposé, dont la lecture attend son module ; puis un relevé en
        # texte, lu jusqu'au bout pendant ce temps ; puis le module du PDF.
        "nom": "deux relevés", "depart": "simuler/", "retenir": [LECTURE_PDF],
        "etapes": [
            {"jusqua": PRETE},
            {"geste": _deposer("scan.pdf", "%PDF-1.4\n%%EOF\n")},
            {"attendre": LECTURE_PDF},
            {"geste": _deposer("releve.txt", RELEVE)},
            {"jusqua": 'document.querySelector("#contenu .rapport-releve")'
                       '.textContent.includes("années lues")'},
            {"laisser": LECTURE_PDF},
            {"jusqua": 'performance.getEntriesByType("resource")'
                       f'.some((e) => e.name.endsWith("{LECTURE_PDF}"))'},
            {"pause": 1000},
        ],
        "rendre": """(() => {
          const rapport = document.querySelector("#contenu .rapport-releve");
          return { rapport: rapport.textContent, echec: rapport.classList.contains("echec"),
                   releve: document.querySelector('#contenu textarea[name="releve"]').value };
        })()""",
    },
]


@functools.lru_cache(maxsize=None)
def _courses() -> dict:
    """Chaque course jouée, par son nom."""
    rendus = jouer_ensemble(*({"courses": [course]} for course in COURSES))
    return {course["nom"]: course for rendu in rendus for course in rendu["courses"]}


@pytest.mark.parametrize("depart", ["simuler/", "./"])
def test_les_regimes_non_calcules_suivent_le_metier_choisi(depart):
    """Le simulateur prévient à l'instant du choix : la ligne du métier paraît au
    premier geste, change avec lui, et s'efface quand rien ne manque. Devant
    l'exemple, que personne n'a choisi, il ne dit rien."""
    course = _courses()[f"le métier choisi sur {depart}"]
    assert not course["fautes"], course["fautes"]
    notes = course["notes"]
    assert notes["l'exemple"] == notes["artisan"] == "", notes
    assert notes["marin"] == "Régime non calculé : Pilotes maritimes.", notes
    assert notes["salarie_prive_cadre"].startswith("Régimes non calculés : Salariés d'avocats"), notes


def test_le_menu_laisse_changer_d_emploi_dans_l_entreprise():
    """Le régime de la SNCF est fermé aux recrutés depuis 2020 : l'agent d'avant peut encore y prendre
    la conduite des trains, le salarié du privé non."""
    course = _courses()["changement d'emploi"]
    assert not course["fautes"] and course["grisees"] == [False, True], course


def test_les_generations_se_comparent_en_colonnes_au_bureau():
    """Le tableau du bilan d'une vie se lit de haut en bas, une génération sous
    l'autre. Ses onze colonnes tiennent tout juste sur un écran d'ordinateur : deux
    âges écrits d'un seul tenant le faisaient replier, une fiche par génération."""
    course = _courses()["d'une génération à l'autre"]
    assert not course["fautes"], course["fautes"]
    assert (course["large"], course["colonnes"], course["plie"]) == (True, 11, False), course


def test_un_moteur_qui_ne_se_charge_pas_ne_le_dit_qu_une_fois():
    """Deux rendus se chevauchent — l'adresse change pendant que le paquet se
    charge — et le paquet ne vient pas : seul le dernier rendu le dit. Le
    9 novembre 2026, chacun posait son message, le second devant le premier,
    l'échec passant avant la garde du numéro de rendu (action 190, étape 2).
    Deux échecs l'un après l'autre, sur une page recalculée sur place, ne
    posent pas non plus deux messages : le second remplace le premier."""
    for nom in ("un rendu", "deux rendus", "deux échecs de suite"):
        course = _courses()[nom]
        assert not course["fautes"], f"{nom} : {course['fautes']}"
        assert len(course["messages"]) == 1, f"{nom} : {course['messages']}"


def test_le_dernier_releve_depose_l_emporte():
    """Un second relevé déposé pendant que le premier se lit l'emporte, même
    lu le premier : la lecture d'avant s'efface sans rien écrire. Sans garde,
    la plus lente écrivait la dernière — le compte rendu d'un PDF illisible
    sous une carrière remplie par le relevé suivant (action 190, étape 2)."""
    course = _courses()["deux relevés"]
    assert not course["fautes"], course["fautes"]
    assert "années lues" in course["rapport"] and not course["echec"], course["rapport"]
    assert "1998" in course["releve"], course["releve"]


def test_le_releve_depose_porte_le_mois_d_entree_ou_le_demande():
    """L'année où la RATP ferme aux recrutés, le mois d'entrée décide du
    régime. Le relevé d'info-retraite date ses périodes : le mois en est repris,
    et l'assuré n'a pas à le redire. Un relevé sans dates le laisse à préciser,
    et n'hérite pas du mois du relevé déposé avant lui."""
    date, muet = _courses()["relevé daté"], _courses()["relevé sans date"]
    assert not date["fautes"] and not muet["fautes"], (date["fautes"], muet["fautes"])
    assert (date["mois"], date["menus"]) == ("2023-10", 1), date["rapport"]
    assert "octobre 2023, repris du relevé" in date["rapport"]
    assert (muet["mois"], muet["menus"]) == ("", 1), muet["rapport"]
    assert "à préciser sous le relevé" in muet["rapport"]


# -- le panneau « Affichage » ------------------------------------------------

#: Le panneau « Affichage » du site « Fonction publique : les chiffres », lu
#: dans son panneau (``index.html``, ``#options-affichage``) et dans sa feuille
#: de style (« Options d'affichage choisies par le visiteur ») : le texte
#: courant, de 1,0625 rem, passe à 1,25 rem puis à 1,5 rem — de 17 points à 20
#: puis à 24 ; la police très lisible est Atkinson Hyperlegible ; le texte aéré
#: a un interligne de 1,9, des lettres espacées de 0,02 em et des mots de
#: 0,08 em. Le thème sombre n'est pas repris (décision du 9 novembre 2026).
AFFICHAGE = {
    "choix": {"taille": ["normal", "grand", "tres-grand"],
              "police": ["standard", "lisible"], "interligne": ["normal", "large"]},
    "texte": {"grand": 1.25 / 1.0625, "tres-grand": 1.5 / 1.0625},
    "police": "Atkinson Hyperlegible",
    "aere": {"interligne": 1.9, "lettres": 0.02, "mots": 0.08},
}

#: Le texte courant du site, en points : 17 au large, 16 sur un téléphone. Le
#: réglage de la taille le grandit dans la proportion du parti.
TEXTE_COURANT = {390: 16, 1440: 17}

#: Où le navigateur du lecteur garde ses choix.
MEMOIRE_DE_L_AFFICHAGE = "retraite-notionnelle.affichage"

#: Les neuf pages, sans carrière derrière le ``#``.
PAGES = [route for route in ROUTES if route != RESULTATS]

#: Ce que la page montre de ses réglages d'affichage, et de son panneau.
ETAT_DE_L_AFFICHAGE = """document.fonts.ready.then(() => {
  const racine = document.documentElement;
  const corps = getComputedStyle(document.body);
  const taille = parseFloat(corps.fontSize);
  const dialogue = document.querySelector("dialog#affichage");
  const boite = (el) => {
    const b = el.getBoundingClientRect();
    return { gauche: b.left, droite: b.right, haut: b.top, bas: b.bottom };
  };
  const choix = {};
  for (const champ of document.querySelectorAll('dialog#affichage input[type="radio"]')) {
    (choix[champ.name] ||= []).push(champ.value);
  }
  return {
    reglages: { taille: racine.dataset.taille ?? null, police: racine.dataset.police ?? null,
      interligne: racine.dataset.interligne ?? null },
    texte: taille,
    police: corps.fontFamily.split(",")[0].trim().replace(/"/g, ""),
    chargee: document.fonts.check(`${taille}px ${corps.fontFamily.split(",")[0]}`),
    interligne: parseFloat(corps.lineHeight) / taille,
    lettres: (parseFloat(corps.letterSpacing) || 0) / taille,
    mots: (parseFloat(corps.wordSpacing) || 0) / taille,
    ouvert: Boolean(dialogue && dialogue.open),
    panneau: dialogue && dialogue.open ? boite(dialogue) : null,
    choix,
    coches: Object.fromEntries([...document.querySelectorAll("dialog#affichage input:checked")]
      .map((champ) => [champ.name, champ.value])),
    pastilles: dialogue && dialogue.open
      ? [...dialogue.querySelectorAll("label, button")]
        .map((el) => Math.round(el.getBoundingClientRect().height)) : [],
    retablir: Boolean(document.querySelector("dialog#affichage button[data-retablir]")),
    memoire: localStorage.getItem(%(memoire)s),
    ecran: innerWidth,
    decalages: window.decalagesDuChargement,
  };
})""" % {"memoire": json.dumps(MEMOIRE_DE_L_AFFICHAGE)}

#: Le bouton du bandeau, et ses voisins : la marque à sa gauche, le bouton du
#: menu, que seul un téléphone montre, la navigation.
BANDEAU_DE_L_AFFICHAGE = """(() => {
  const boite = (selecteur) => {
    const el = document.querySelector(selecteur);
    const b = el ? el.getBoundingClientRect() : null;
    return b && b.width ? { gauche: b.left, droite: b.right, haut: b.top, bas: b.bottom } : null;
  };
  const bouton = document.querySelector("header.bandeau button.affichage");
  const mot = bouton ? bouton.querySelector("span") : null;
  return {
    bouton: boite("header.bandeau button.affichage"),
    marque: boite("header.bandeau .nom a"),
    menu: boite("header.bandeau button.menu"),
    navigation: boite("header.bandeau nav"),
    // Les rangées d'onglets : une par hauteur distincte des liens du bandeau.
    rangees: new Set([...document.querySelectorAll("header.bandeau nav a")]
      .filter((a) => a.getBoundingClientRect().width)
      .map((a) => Math.round(a.getBoundingClientRect().top))).size,
    nom: bouton ? bouton.textContent.trim() : null,
    pictogramme: Boolean(bouton && bouton.querySelector("svg.icone")),
    motVisible: Boolean(mot) && getComputedStyle(mot).clipPath === "none"
      && mot.getBoundingClientRect().width > 1,
  };
})()"""


def _aller(route: str) -> list[dict]:
    """Le lecteur suit un lien vers une page du site, et l'attend rendue, ses
    polices arrivées."""
    racine = 'document.querySelector("header.bandeau .nom a")'
    return [
        {"geste": f"location.assign(new URL({json.dumps(route)}, {racine}.href))"},
        {"jusqua": f"""(() => {{
          const racine = {racine};
          return Boolean(racine) && !window.__quittee
            && location.pathname === new URL({json.dumps(route)}, racine.href).pathname
            && {PRETE} && !document.body.classList.contains("calcul-en-cours")
            && document.fonts.status === "loaded";
        }})()"""},
        {"pause": 400},
    ]


def _choisir(nom: str, valeur: str) -> dict:
    return {"geste": f"""document.querySelector('dialog#affichage input[name="{nom}"]"""
                     f"""[value="{valeur}"]').click()"""}


def _course_de_l_affichage(largeur: int, hauteur: int) -> dict:
    """Le lecteur ouvre le panneau sur l'accueil, y règle tout au plus fort, le
    ferme, lit les neuf pages, puis revient rétablir les réglages par défaut."""
    ouvrir = {"geste": 'document.querySelector("header.bandeau button.affichage").click()'}
    etat = lambda nom: {"noter": nom, "valeur": ETAT_DE_L_AFFICHAGE}  # noqa: E731
    etapes = [
        {"jusqua": PRETE},
        {"noter": "bandeau", "valeur": BANDEAU_DE_L_AFFICHAGE},
        ouvrir, etat("ouvert"),
        _choisir("taille", "grand"), etat("grand"),
        _choisir("taille", "tres-grand"), etat("tres-grand"),
        _choisir("police", "lisible"),
        {"jusqua": f"""document.fonts.check('17px "{AFFICHAGE["police"]}"')"""},
        etat("lisible"),
        _choisir("interligne", "large"), etat("large"),
        {"geste": 'document.querySelector("dialog#affichage button[data-fermer]").click()'},
        etat("ferme"),
    ]
    for route in PAGES[1:] + PAGES[:1]:
        etapes += [{"geste": "window.__quittee = true"}, *_aller(route), etat(f"page {route}"),
                   {"noter": f"mesure {route}"}]
    etapes += [
        ouvrir, etat("rouvert"),
        {"geste": 'document.querySelector("dialog#affichage button[data-retablir]").click()'},
        etat("retabli"),
        # Un clic sur le fond, au coin de l'écran, hors du panneau, le ferme.
        {"cliquer": {"x": 4, "y": hauteur - 4}}, {"pause": 200}, etat("fond"),
    ]
    return {"nom": f"affichage à {largeur}", "depart": "./",
            "ecran": {"largeur": largeur, "hauteur": hauteur}, "etapes": etapes}


@functools.lru_cache(maxsize=None)
def _affichages() -> tuple:
    """Le panneau joué sur un téléphone puis au bureau."""
    rendus = jouer_ensemble(*({"courses": [_course_de_l_affichage(l, h)]} for l, h in CHARGEMENTS))
    return tuple(course for rendu in rendus for course in rendu["courses"])


def test_les_onglets_tiennent_sur_une_rangee_au_bureau():
    """Le 18 novembre 2026, le propriétaire veut voir « Les régimes de retraite » au
    bandeau (action 193). Ses dix onglets tiennent sur une rangée au bureau :
    sur deux, le bandeau poussait la carte des flux de Coût hors de l'écran."""
    for course in _affichages():
        bandeau = course["notes"]["bandeau"]
        if bandeau["menu"]:  # un téléphone : les onglets sont derrière « Menu »
            continue
        assert bandeau["rangees"] == 1, f"{course['nom']} : {bandeau['rangees']} rangées d'onglets"


def test_le_bandeau_ouvre_le_panneau_affichage():
    """Le 9 novembre 2026, le propriétaire retient, du panneau « Affichage » de
    son autre site, la taille du texte, la police très lisible et
    l'espacement, sans le thème sombre (action 189, étape 7). Un bouton
    « Affichage », à droite de la marque dans le bandeau, ouvre le panneau :
    trois réglages, chacun sur sa valeur par défaut, et de quoi y revenir."""
    for course in _affichages():
        ou = course["nom"]
        assert not course["fautes"] and not course["erreurs"], (ou, course["fautes"],
                                                                 course["erreurs"])
        bandeau, ouvert = course["notes"]["bandeau"], course["notes"]["ouvert"]
        bouton, marque = bandeau["bouton"], bandeau["marque"]
        assert bouton and bandeau["nom"] == "Affichage" and bandeau["pictogramme"], (ou, bandeau)
        assert bouton["gauche"] >= marque["droite"], f"{ou} : le bouton n'est pas à droite"
        assert bouton["haut"] < marque["bas"] and bouton["bas"] > marque["haut"], (
            f"{ou} : le bouton n'est pas sur la rangée de la marque")
        assert bouton["droite"] <= ouvert["ecran"] and bouton["gauche"] >= 0, (ou, bouton)
        for cote in (bouton["bas"] - bouton["haut"], bouton["droite"] - bouton["gauche"]):
            assert cote >= HAUTEUR_D_UN_CONTROLE - 0.5, f"{ou} : bouton de {cote} points"
        if bandeau["menu"]:
            assert bouton["droite"] <= bandeau["menu"]["gauche"], f"{ou} : le menu d'abord"
        else:
            assert bandeau["motVisible"], f"{ou} : le bouton ne dit pas son nom"
        assert ouvert["ouvert"], f"{ou} : le panneau ne s'ouvre pas"
        assert ouvert["choix"] == AFFICHAGE["choix"], (ou, ouvert["choix"])
        assert ouvert["coches"] == {nom: valeurs[0]
                                    for nom, valeurs in AFFICHAGE["choix"].items()}, ou
        assert ouvert["retablir"], f"{ou} : rien ne rétablit les réglages par défaut"
        assert ouvert["texte"] == TEXTE_COURANT[course["ecran"]] and ouvert["memoire"] is None, ou
        for etat in ("ouvert", "large"):
            note = course["notes"][etat]
            panneau = note["panneau"]
            assert panneau["gauche"] >= 0 and panneau["droite"] <= note["ecran"], (ou, panneau)
            assert min(note["pastilles"]) >= HAUTEUR_D_UN_CONTROLE, (ou, etat, note["pastilles"])
        assert not course["notes"]["ferme"]["ouvert"], f"{ou} : le panneau ne se ferme pas"
        assert course["notes"]["retabli"]["ouvert"], ou
        assert not course["notes"]["fond"]["ouvert"], f"{ou} : le fond ne ferme pas le panneau"


def test_chaque_reglage_de_l_affichage_s_applique_aussitot():
    """Un choix du panneau change la page sous les yeux du lecteur, aux
    valeurs du site du parti : le texte courant grandi de 17 à 20 puis à 24
    points au large, et d'autant sur un téléphone, Atkinson Hyperlegible,
    chargée, et le texte aéré."""
    for course in _affichages():
        ou, notes = course["nom"], course["notes"]
        for taille in ("grand", "tres-grand"):
            attendu = TEXTE_COURANT[course["ecran"]] * AFFICHAGE["texte"][taille]
            assert notes[taille]["reglages"]["taille"] == taille, (ou, notes[taille]["reglages"])
            assert notes[taille]["texte"] == pytest.approx(attendu, abs=0.05), (
                f"{ou} : texte {taille} de {notes[taille]['texte']} points")
        lisible, large = notes["lisible"], notes["large"]
        assert lisible["police"] == AFFICHAGE["police"] and lisible["chargee"], (ou, lisible["police"])
        assert notes["tres-grand"]["police"] != AFFICHAGE["police"], ou
        assert notes["lisible"]["interligne"] < AFFICHAGE["aere"]["interligne"] - 0.1, ou
        for nom, attendu in AFFICHAGE["aere"].items():
            assert large[nom] == pytest.approx(attendu, abs=0.005), f"{ou} : {nom}, {large[nom]}"
        assert large["reglages"] == {"taille": "tres-grand", "police": "lisible",
                                     "interligne": "large"}, (ou, large["reglages"])


def test_les_reglages_de_l_affichage_suivent_le_lecteur_sur_les_neuf_pages():
    """Les choix se gardent dans le navigateur du lecteur, et chaque page les
    porte dès sa première peinture : rien ne s'y décale, alors qu'un réglage
    posé après coup grandirait le texte sous ses yeux. Au plus fort — texte
    très grand, police très lisible, texte aéré —, aucune page ne déborde en
    largeur, et un texte de tracé reste à sa taille de lecture. Rétablir les
    réglages par défaut les ôte de la page, du panneau et du navigateur."""
    fautes = []
    plus_fort = {"taille": "tres-grand", "police": "lisible", "interligne": "large"}
    for course in _affichages():
        notes = course["notes"]
        for route in PAGES:
            ou = f"{route} à {course['ecran']} points"
            etat, mesure = notes[f"page {route}"], notes[f"mesure {route}"]
            if etat["reglages"] != plus_fort or etat["police"] != AFFICHAGE["police"]:
                fautes.append(f"{ou} : réglages perdus, {etat['reglages']}, {etat['police']}")
            attendu = TEXTE_COURANT[course["ecran"]] * AFFICHAGE["texte"]["tres-grand"]
            if abs(etat["texte"] - attendu) > 0.05:
                fautes.append(f"{ou} : texte de {etat['texte']} points")
            cls = sum(decalage["valeur"] for decalage in etat["decalages"])
            if cls > CLS_MAXIMAL:
                fautes.append(f"{ou} : CLS {cls:.3f} — " + " ; ".join(
                    f"{d['valeur']:.3f} à {d['instant']} ms : {', '.join(d['sources'])}"
                    for d in etat["decalages"]))
            if mesure["deborde"]:
                fautes.append(f"{ou} : la page fait {mesure['deborde']} points de large")
            fautes += [f"{ou} : défile en largeur — {cadre}" for cadre in mesure["defilants"]]
            fautes += [f"{ou} : sort de l'écran — {element}" for element in mesure["sortants"]]
            for trace in mesure["figures"]["traces"]:
                if not TEXTE_D_UN_TRACE[0] <= trace["texte"] <= TEXTE_D_UN_TRACE[1]:
                    fautes.append(f"{ou} : texte de tracé hors de la taille de lecture, {trace}")
        ou = course["nom"]
        if notes["rouvert"]["coches"] != plus_fort:
            fautes.append(f"{ou} : le panneau rouvert ne dit pas les réglages, "
                          f"{notes['rouvert']['coches']}")
        retabli = notes["retabli"]
        if (any(retabli["reglages"].values()) or retabli["memoire"] is not None
                or retabli["texte"] != TEXTE_COURANT[course["ecran"]]
                or retabli["coches"] != {nom: valeurs[0]
                                         for nom, valeurs in AFFICHAGE["choix"].items()}):
            fautes.append(f"{ou} : réglages non rétablis, {retabli['reglages']}, "
                          f"{retabli['memoire']}, {retabli['texte']}, {retabli['coches']}")
    assert not fautes, f"{len(fautes)} écarts :\n" + "\n".join(fautes[:60])


# -- le lancement du navigateur ----------------------------------------------

#: Le module par lequel le pilote lance Chromium et attend son protocole, et
#: un programme qui l'appelle comme lui, sur un faux navigateur : l'adresse du
#: protocole sur sa sortie, ou l'erreur, qui l'arrête.
LANCEUR = RACINE / "tests" / "js" / "navigateur.mjs"
OUVRIR = """
const [lanceur, chemin, delai] = process.argv.slice(1);
const { ouvrirLeNavigateur } = await import(lanceur);
const { adresse, fermer } = await ouvrirLeNavigateur(chemin, { delai: Number(delai) });
fermer();
process.stdout.write(adresse);
"""

_FAUX_NAVIGATEUR = pytest.mark.skipif(
    shutil.which("node") is None or os.name == "nt",
    reason="le faux navigateur est un script sh, que node lance")


def _ouvrir(chemin: Path, delai: int, timeout: float = 60) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["node", "--input-type=module", "-e", OUVRIR, LANCEUR.as_uri(), str(chemin), str(delai)],
        cwd=RACINE, capture_output=True, text=True, encoding="utf-8", timeout=timeout,
        check=False)


def _faux_navigateur(dossier: Path, muets: int) -> Path:
    """Un faux Chromium : il note chaque lancement, son processus et ses
    arguments, et écrit d'abord, comme le vrai, une erreur de D-Bus ; puis il se
    tait à ses ``muets`` premiers lancements, et ouvre son protocole aux
    suivants."""
    journal = dossier / "lancements"
    faux = dossier / "chrome"
    faux.write_text(
        "#!/bin/sh\n"
        f"echo \"$$ $*\" >> '{journal}'\n"
        "echo '[1:2:1025/135455.621031:ERROR:dbus/bus.cc:405] Failed to connect to the bus' >&2\n"
        f"if [ $(wc -l < '{journal}') -gt {muets} ]; then\n"
        "  echo \"DevTools listening on ws://127.0.0.1:9/devtools/browser/$$\" >&2\n"
        "fi\n"
        "exec sleep 60\n", encoding="utf-8")
    faux.chmod(0o755)
    return faux


def _lancements(dossier: Path) -> list[tuple[int, str]]:
    """Chaque lancement du faux navigateur : son processus, son profil."""
    journal = dossier / "lancements"
    if not journal.exists():
        return []
    lancements = []
    for ligne in journal.read_text(encoding="utf-8").splitlines():
        processus, *arguments = ligne.split()
        lancements.append((int(processus), next(
            argument.split("=", 1)[1] for argument in arguments
            if argument.startswith("--user-data-dir="))))
    return lancements


def _vivant(processus: int) -> bool:
    try:
        os.kill(processus, 0)
    except ProcessLookupError:
        return False
    return True


@_FAUX_NAVIGATEUR
def test_un_navigateur_muet_a_son_premier_lancement_est_relance_sur_un_profil_neuf(tmp_path):
    """Le 25 octobre 2026, deux courses de suite, GitHub a perdu les tests des
    écrans : sur la machine neuve, chargée par les autres tests, le premier
    Chromium n'avait pas ouvert son protocole au bout de trente secondes. Un
    lancement suivant l'ouvrait, ce que les premiers avaient lu du disque resté
    en mémoire. Muet passé le délai, Chromium est tué et relancé, sur un profil
    neuf, que rien de ce que le mort a laissé n'encombre.
    """
    ouvert = _ouvrir(_faux_navigateur(tmp_path, muets=1), delai=2000)
    assert ouvert.returncode == 0, ouvert.stderr
    (muet, profil_du_muet), (relance, profil_relance) = _lancements(tmp_path)
    assert ouvert.stdout == f"ws://127.0.0.1:9/devtools/browser/{relance}"
    assert profil_du_muet != profil_relance
    assert not _vivant(muet), "le premier navigateur, muet, n'a pas été tué"
    assert not Path(profil_du_muet).exists() and not Path(profil_relance).exists()


@_FAUX_NAVIGATEUR
def test_un_navigateur_toujours_muet_n_est_relance_qu_une_fois(tmp_path):
    """Muet deux fois, il échoue, et dit ce qu'il a écrit à chaque lancement."""
    ouvert = _ouvrir(_faux_navigateur(tmp_path, muets=2), delai=1000)
    assert ouvert.returncode == 1
    assert "n'a pas ouvert son protocole" in ouvert.stderr, ouvert.stderr
    assert ouvert.stderr.count("Failed to connect to the bus") == 2, ouvert.stderr
    lancements = _lancements(tmp_path)
    assert len(lancements) == 2
    assert not any(_vivant(processus) or Path(profil).exists()
                   for processus, profil in lancements)


@_FAUX_NAVIGATEUR
@pytest.mark.parametrize("cas", ["absent", "casse"])
def test_un_navigateur_absent_ou_casse_echoue_aussitot_avec_son_message(tmp_path, cas):
    """Ni attendu ni relancé : ce qui manque est sur la machine, et son message
    le dit."""
    chemin = tmp_path / "chrome"
    if cas == "casse":
        chemin.write_text(
            "#!/bin/sh\n"
            f"echo \"$$ $*\" >> '{tmp_path / 'lancements'}'\n"
            "echo \"chrome: error while loading shared libraries: libnss3.so\" >&2\n"
            "exit 127\n", encoding="utf-8")
        chemin.chmod(0o755)
    # Aussitôt : bien avant le délai, que le processus n'attendrait pas.
    ouvert = _ouvrir(chemin, delai=120_000, timeout=30)
    assert ouvert.returncode == 1
    attendu = (f"spawn {chemin} ENOENT" if cas == "absent"
               else "error while loading shared libraries: libnss3.so")
    assert attendu in ouvert.stderr, ouvert.stderr
    assert len(_lancements(tmp_path)) == (1 if cas == "casse" else 0)


# -- les bulles du glossaire, au navigateur ---------------------------------------
#
# Le 15 novembre 2026, sur la fiche « toggletip » de Modern Web Guidance : une
# bulle est un `popover`, que le navigateur tient — une seule ouverte, fermée
# par un clic ailleurs ou par Échap —, posée dans la couche du dessus, où ni un
# tableau qui défile ni une carte ne la rognent, et ancrée sous son mot.

#: Le mot du glossaire posé dans un tableau de l'accueil, et un autre.
MOT_DANS_UN_TABLEAU = "td .mot > .terme"
AUTRE_MOT = "p .mot > .terme"
APPEL = "label .mot > .terme.appel"

ETAT_DES_BULLES = """(() => {
  const boite = (el) => {
    const b = el.getBoundingClientRect();
    return { gauche: b.left, droite: b.right, haut: b.top, bas: b.bottom };
  };
  return [...document.querySelectorAll(".mot > .terme")]
    .filter((terme) => terme.getAttribute("aria-expanded") === "true"
      || terme.nextElementSibling.matches(":popover-open"))
    .map((terme) => {
      const bulle = terme.nextElementSibling;
      const b = bulle.getBoundingClientRect();
      const dessus = document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2);
      return { mot: terme.textContent, ouverte: bulle.matches(":popover-open"),
               etendu: terme.getAttribute("aria-expanded"), terme: boite(terme),
               bulle: boite(bulle), visible: Boolean(dessus && bulle.contains(dessus)),
               focus: document.activeElement === terme,
               champ: document.activeElement?.matches("input, select, textarea") };
    });
})()"""


def _course_des_bulles(largeur: int, hauteur: int) -> dict:
    etat = lambda nom: {"noter": nom, "valeur": ETAT_DES_BULLES}  # noqa: E731
    pause = {"pause": 200}
    return {
        "nom": f"bulles à {largeur}", "depart": "./",
        "ecran": {"largeur": largeur, "hauteur": hauteur},
        "etapes": [
            {"jusqua": PRETE},
            {"cliquer": MOT_DANS_UN_TABLEAU}, pause, etat("ouverte"),
            {"cliquer": MOT_DANS_UN_TABLEAU}, pause, etat("refermee"),
            {"cliquer": MOT_DANS_UN_TABLEAU}, pause,
            {"cliquer": AUTRE_MOT}, pause, etat("l autre"),
            {"cliquer": {"x": largeur - 4, "y": 4}}, pause, etat("ailleurs"),
            {"cliquer": AUTRE_MOT}, pause, {"touche": "Escape"}, pause, etat("echap"),
            {"noter": "focus", "valeur": 'document.activeElement.matches(".mot > .terme")'},
            {"geste": "window.__quittee = true"}, *_aller("simuler/"),
            {"cliquer": APPEL}, pause, etat("appel"),
        ],
    }


@functools.lru_cache(maxsize=None)
def _bulles() -> tuple:
    rendus = jouer_ensemble(*({"courses": [_course_des_bulles(l, h)]} for l, h in CHARGEMENTS))
    return tuple(course for rendu in rendus for course in rendu["courses"])


def test_une_bulle_du_glossaire_est_tenue_par_le_navigateur():
    """Un clic ouvre la bulle, dans la couche du dessus et dans l'écran ; un
    second la referme ; une autre ouverte ferme la première ; un clic ailleurs
    ou Échap la ferment, Échap rendant le focus au mot ; l'appel posé dans un
    libellé ouvre sa bulle sans donner le focus au champ."""
    for course in _bulles():
        ou, notes = course["nom"], course["notes"]
        assert not course["fautes"] and not course["erreurs"], (ou, course["fautes"],
                                                                 course["erreurs"])
        ecran = course["ecran"]
        for etat in ("ouverte", "l autre", "appel"):
            assert len(notes[etat]) == 1, (ou, etat, notes[etat])
            bulle = notes[etat][0]
            assert bulle["ouverte"] and bulle["etendu"] == "true", (ou, etat, bulle)
            assert bulle["visible"], f"{ou}, {etat} : la bulle est cachée ou rognée"
            cadre = bulle["bulle"]
            assert cadre["gauche"] >= 0 and cadre["droite"] <= ecran, (ou, etat, cadre)
            if ecran > 800:
                # Au large, ancrée sous son mot, à moins qu'elle n'ait dû passer dessus.
                assert (cadre["haut"] >= bulle["terme"]["bas"]
                        or cadre["bas"] <= bulle["terme"]["haut"]), (ou, etat, bulle)
        assert notes["l autre"][0]["mot"] != notes["ouverte"][0]["mot"], ou
        assert notes["refermee"] == [], (ou, notes["refermee"])
        assert notes["ailleurs"] == [], (ou, notes["ailleurs"])
        assert notes["echap"] == [], (ou, notes["echap"])
        assert notes["focus"], f"{ou} : Échap n'a pas laissé le focus au mot"
        assert not notes["appel"][0]["champ"], f"{ou} : l'appel a donné le focus au champ"


#: Le texte de chaque bulle de la page des régimes, rapporté à son disque : ce
#: qui en sort, en points. Une bulle qui est elle-même le disque (`grande`)
#: tient son texte dedans ; une autre le porte à côté du sien, dans sa case.
NOMS_DES_REGIMES = """(() => [...document.querySelectorAll(".bulle-caisse")].map((lien) => {
  const petit = lien.querySelector(".disque");
  const rond = (petit || lien).getBoundingClientRect();
  const rayon = rond.width / 2, cx = rond.left + rayon, cy = rond.top + rayon;
  const hote = lien.closest("li").getBoundingClientRect();
  let sort = 0;
  const textes = document.createTreeWalker(lien, NodeFilter.SHOW_TEXT);
  while (textes.nextNode()) {
    const plage = document.createRange();
    plage.selectNodeContents(textes.currentNode);
    for (const r of plage.getClientRects()) {
      if (petit) {
        sort = Math.max(sort, rond.right - r.left, r.right - hote.right, r.bottom - hote.bottom,
                        hote.top - r.top);
      } else {
        for (const x of [r.left, r.right]) for (const y of [r.top, r.bottom])
          sort = Math.max(sort, Math.hypot(x - cx, y - cy) - rayon);
      }
    }
  }
  return { nom: lien.dataset.vers, sort, disque: rond.width };
}))()"""


def test_le_nom_de_chaque_regime_se_lit_a_cote_de_son_disque():
    """Le 22 décembre 2026, le nom de 59 des 89 bulles de la page des régimes
    mordait sur le bord de leur disque, et six perdaient une ligne entière,
    blanche sur le fond clair de la page. Un nom tient dans son disque ou
    s'écrit à côté, jamais à cheval ; et le disque des petits régimes,
    qu'un plancher faisait tous pareils, suit de nouveau leurs retraités."""
    resultat = jouer({"ecrans": [], "routes": [], "chargements": [], "courses": [{
        "nom": f"régimes à {l}", "depart": "regimes/",
        "ecran": {"largeur": l, "hauteur": h},
        "etapes": [{"jusqua": PRETE}, {"noter": "noms", "valeur": NOMS_DES_REGIMES}],
    } for l, h in ((320, 640), (390, 800), (1280, 900))]})
    for course in resultat["courses"]:
        noms = course["notes"]["noms"]
        assert len(noms) == len(bulles(RACINE / "data")), (course["nom"], len(noms))
        fautes = [f"{n['nom']} : {n['sort']:.0f} points" for n in noms if n["sort"] > 1]
        assert not fautes, f"{course['nom']} : {len(fautes)} noms à cheval\n" + "\n".join(fautes)
        disques = {n["nom"]: n["disque"] for n in noms}
        assert disques["caisse-cnav"] > disques["caisse-fpe"] > disques["caisse-sncf"]
