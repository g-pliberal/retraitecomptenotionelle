"""Veille hebdomadaire des modèles open source de retraite et de droit social.

Vérifie :
1. tous les modèles `publication: ouvert` de `data/reference/referents.yaml`
   (GitHub, instances GitLab, paquets npm comme Publicodes `modele-social`,
   et paquets PyPI comme `OpenFisca-France`) pour signaler ceux qui ont avancé
   depuis `version` ou `lu_le` ;
2. l'apparition de nouveaux dépôts publics sur GitHub et GitLab autour des
   retraites françaises et du droit calculable (Publicodes, Catala, OpenFisca,
   caisses…), hors ceux déjà recensés au dépôt.

Usage :
    python scripts/veille_open_source.py
    python scripts/veille_open_source.py --markdown
    python scripts/veille_open_source.py --json data/derive/veille_open_source.json
"""

from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import yaml

RACINE = Path(__file__).resolve().parents[1]
REFERENTS = RACINE / "data" / "reference" / "referents.yaml"
SOURCES_A_EXPLORER = RACINE / "data" / "sources_a_explorer.yaml"

HOTE_GITLAB_CONNUS = {
    "gitlab.com",
    "git.drees.fr",
    "git.leximpact.dev",
    "gitlab.adullact.net",
}

PAQUETS_NPM_PAR_ID = {
    "modele_social": "modele-social",
    "modele_ti": "modele-ti",
    "modele_as": "modele-as",
}

PAQUETS_PYPI_PAR_ID = {
    "openfisca_france": "OpenFisca-France",
    "openfisca_france_pension": "OpenFisca-France-Pension",
}

REQUETES_GITHUB = (
    "retraite france",
    "simulateur retraite",
    "publicodes retraite",
    "catala retraite",
    "openfisca pension",
    "agirc-arrco",
)

REQUETES_GITLAB = (
    "retraite",
    "pension france",
    "agirc",
)

SHA_HEX = re.compile(r"\b([0-9a-f]{7,40})\b")
SEMVER = re.compile(r"\bv?(\d+\.\d+(?:\.\d+)?)\b")


@dataclass(frozen=True)
class EtatDistant:
    """Dernier état observé sur la forge ou le registre de paquets."""

    version: str | None = None
    commit: str | None = None
    date_commit: str | None = None
    resume: str | None = None
    erreur: str | None = None


@dataclass(frozen=True)
class VerdictReferent:
    """Comparaison entre la ligne de referents.yaml et l'état distant."""

    id: str
    nom: str
    url: str
    version_locale: str
    lu_le: str
    statut: str  # "nouveau" | "a_jour" | "injoignable"
    version_distante: str
    commit_distant: str
    date_distante: str
    raison: str


@dataclass(frozen=True)
class DepotDecouvert:
    """Un dépôt public trouvé par la recherche et absent de nos registres."""

    nom: str
    url: str
    etoiles: int
    pousse_le: str
    description: str


def normaliser_cle_url(url: str) -> str:
    """Ramène une URL de dépôt à `hote/chemin` en minuscules, sans `.git`."""
    propre = url.strip().rstrip("/")
    if propre.endswith(".git"):
        propre = propre[:-4]
    analyse = urllib.parse.urlparse(propre)
    if not analyse.netloc:
        return propre.lower()
    return f"{analyse.netloc.lower()}{analyse.path.rstrip('/').lower()}"


def analyser_url(url: str | None) -> tuple[str, str, str] | None:
    """Reconnaît `(forge, base_url, chemin_depot)` pour GitHub et GitLab."""
    if not url or not isinstance(url, str):
        return None
    analyse = urllib.parse.urlparse(url.strip().rstrip("/"))
    hote = analyse.netloc.lower()
    chemin = analyse.path.strip("/")
    if chemin.endswith(".git"):
        chemin = chemin[:-4]
    if not hote or not chemin or "." in chemin.rsplit("/", 1)[-1]:
        return None
    if hote == "github.com":
        morceaux = chemin.split("/")
        if len(morceaux) >= 2:
            return ("github", "https://github.com", f"{morceaux[0]}/{morceaux[1]}")
        return None
    if hote in HOTE_GITLAB_CONNUS or "gitlab" in hote:
        return ("gitlab", f"{analyse.scheme or 'https'}://{analyse.netloc}", chemin)
    return None


def paquet_npm_de(entree: dict) -> str | None:
    """Nom du paquet npm associé à un référent, s'il en a un."""
    identifiant = entree.get("id", "")
    if identifiant in PAQUETS_NPM_PAR_ID:
        return PAQUETS_NPM_PAR_ID[identifiant]
    for doc in entree.get("documentation") or ():
        if isinstance(doc, str) and "npmjs.com/package/" in doc:
            return doc.split("npmjs.com/package/", 1)[1].strip("/")
    return None


def paquet_pypi_de(entree: dict) -> str | None:
    """Nom du paquet PyPI associé à un référent, s'il en a un."""
    identifiant = entree.get("id", "")
    return PAQUETS_PYPI_PAR_ID.get(identifiant)


def _requete_json(url: str, *, github: bool = False, delai: float = 12.0):
    entetes = {
        "Accept": "application/json",
        "User-Agent": "retraitecomptenotionelle-veille-open-source/1.0",
    }
    if github:
        jeton = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
        if jeton:
            entetes["Authorization"] = f"Bearer {jeton}"
    req = urllib.request.Request(url, headers=entetes)
    with urllib.request.urlopen(req, timeout=delai) as reponse:
        return json.loads(reponse.read().decode("utf-8"))


def interroger_distant(entree: dict) -> EtatDistant:
    """Lit le dernier commit et la dernière étiquette/version d'un référent."""
    npm = paquet_npm_de(entree)
    version_paquet = None
    date_paquet = None
    if npm:
        try:
            donnees = _requete_json(f"https://registry.npmjs.org/{npm}/latest")
            version_paquet = donnees.get("version")
        except (OSError, urllib.error.URLError, ValueError):
            pass

    pypi = paquet_pypi_de(entree)
    if pypi and not version_paquet:
        try:
            donnees = _requete_json(f"https://pypi.org/pypi/{pypi}/json")
            version_paquet = (donnees.get("info") or {}).get("version")
            fichiers = (donnees.get("releases") or {}).get(version_paquet or "") or []
            if fichiers:
                date_paquet = (fichiers[-1].get("upload_time_iso_8601") or "")[:10] or None
        except (OSError, urllib.error.URLError, ValueError):
            pass

    cible = analyser_url(entree.get("code"))
    if cible is None:
        if version_paquet:
            return EtatDistant(version=version_paquet, date_commit=date_paquet)
        return EtatDistant(erreur="adresse non interrogeable par API git")

    forge, base, chemin = cible
    try:
        if forge == "github":
            commits = _requete_json(
                f"https://api.github.com/repos/{chemin}/commits?per_page=1", github=True
            )
            commit_sha = commits[0]["sha"] if commits else None
            info_commit = (commits[0].get("commit") or {}) if commits else {}
            date_iso = ((info_commit.get("committer") or {}).get("date") or "")[:10] or None
            resume = (info_commit.get("message") or "").splitlines()[0][:90] if info_commit else None
            etiquette = version_paquet
            if not etiquette:
                try:
                    tags = _requete_json(
                        f"https://api.github.com/repos/{chemin}/tags?per_page=1", github=True
                    )
                    if tags:
                        etiquette = tags[0].get("name")
                except (OSError, urllib.error.URLError, ValueError):
                    pass
            return EtatDistant(
                version=etiquette,
                commit=commit_sha,
                date_commit=date_iso or date_paquet,
                resume=resume,
            )

        encode = urllib.parse.quote(chemin, safe="")
        commits = _requete_json(
            f"{base}/api/v4/projects/{encode}/repository/commits?per_page=1"
        )
        commit_sha = commits[0].get("id") if commits else None
        date_iso = (commits[0].get("committed_date") or "")[:10] if commits else None
        resume = (commits[0].get("title") or "")[:90] if commits else None
        etiquette = version_paquet
        if not etiquette:
            try:
                tags = _requete_json(
                    f"{base}/api/v4/projects/{encode}/repository/tags?per_page=1"
                )
                if tags:
                    etiquette = tags[0].get("name")
            except (OSError, urllib.error.URLError, ValueError):
                pass
        return EtatDistant(
            version=etiquette,
            commit=commit_sha,
            date_commit=date_iso or date_paquet,
            resume=resume,
        )
    except (OSError, urllib.error.URLError, ValueError, KeyError, IndexError) as exc:
        if version_paquet:
            return EtatDistant(version=version_paquet, date_commit=date_paquet)
        return EtatDistant(erreur=str(exc)[:120])


def _date_texte(valeur) -> str:
    if isinstance(valeur, (dt.date, dt.datetime)):
        return valeur.strftime("%Y-%m-%d")
    return str(valeur or "")[:10]


def comparer_referent(entree: dict, distant: EtatDistant) -> VerdictReferent:
    """Détermine si le modèle distant a bougé depuis `version` / `lu_le`."""
    identifiant = str(entree.get("id", ""))
    nom = str(entree.get("nom", identifiant))
    url = str(entree.get("code", ""))
    version_locale = str(entree.get("version") or "—")
    lu_le = _date_texte(entree.get("lu_le"))

    if distant.erreur and not distant.commit and not distant.version:
        return VerdictReferent(
            id=identifiant,
            nom=nom,
            url=url,
            version_locale=version_locale,
            lu_le=lu_le,
            statut="injoignable",
            version_distante="—",
            commit_distant="—",
            date_distante="—",
            raison=distant.erreur,
        )

    sha_court = (distant.commit or "")[:7]
    shas_locaux = SHA_HEX.findall(version_locale.lower())
    semvers_locaux = SEMVER.findall(version_locale)
    semver_distant = SEMVER.findall(distant.version or "")

    raisons: list[str] = []
    # 1. Version sémantique explicite (npm / PyPI / tag) changée
    if semver_distant and semvers_locaux and semver_distant[0] not in semvers_locaux:
        raisons.append(f"version {distant.version} (locale : {version_locale})")

    # 2. Commit épinglé dans `version` dépassé
    commit_cite = bool(sha_court) and any(
        (distant.commit or "").lower().startswith(s) or s.startswith(sha_court.lower())
        for s in shas_locaux
    )
    if sha_court and shas_locaux and not commit_cite:
        # Si le modèle a plusieurs commits cités, vérifier aussi la date
        if not lu_le or not distant.date_commit or distant.date_commit > lu_le or not raisons:
            raisons.append(f"commit {sha_court} ({distant.date_commit or '?'})")

    # 3. Tout commit postérieur à `lu_le` est neuf, hors celui que la ligne cite
    if not commit_cite and distant.date_commit and lu_le and distant.date_commit > lu_le:
        mention = f"activité du {distant.date_commit} > lu_le {lu_le}"
        if not raisons:
            raisons.append(mention)

    statut = "nouveau" if raisons else "a_jour"
    return VerdictReferent(
        id=identifiant,
        nom=nom,
        url=url,
        version_locale=version_locale,
        lu_le=lu_le,
        statut=statut,
        version_distante=distant.version or "—",
        commit_distant=sha_court or "—",
        date_distante=distant.date_commit or "—",
        raison=" ; ".join(raisons) if raisons else "aucun changement détecté",
    )


def charger_referents_ouverts(chemin: Path = REFERENTS) -> list[dict]:
    """Les entrées `publication: ouvert` de referents.yaml qui portent `code`."""
    donnees = yaml.safe_load(chemin.read_text(encoding="utf-8")) or {}
    return [
        entree
        for entree in (donnees.get("referents") or ())
        if entree.get("publication") == "ouvert" and entree.get("code")
    ]


def urls_connues_du_depot() -> set[str]:
    """Toutes les URLs déjà connues dans referents.yaml et sources_a_explorer.yaml."""
    connues = {
        normaliser_cle_url("https://github.com/g-pliberal/retraitecomptenotionelle"),
    }
    for chemin in (REFERENTS, SOURCES_A_EXPLORER):
        if not chemin.is_file():
            continue
        texte = chemin.read_text(encoding="utf-8")
        for correspondance in re.findall(r"https?://[^\s\"')>\]]+", texte):
            connues.add(normaliser_cle_url(correspondance))
    return connues


def chercher_candidats_distants(depuis_jours: int = 180) -> list[DepotDecouvert]:
    """Cherche sur GitHub et GitLab.com les dépôts actifs liés aux retraites."""
    seuil = (dt.date.today() - dt.timedelta(days=depuis_jours)).strftime("%Y-%m-%d")
    trouves: dict[str, DepotDecouvert] = {}

    for requete in REQUETES_GITHUB:
        q = urllib.parse.quote(f"{requete} pushed:>={seuil}")
        url = (
            f"https://api.github.com/search/repositories"
            f"?q={q}&sort=updated&order=desc&per_page=8"
        )
        try:
            donnees = _requete_json(url, github=True)
            for item in donnees.get("items") or ():
                html_url = item.get("html_url") or ""
                cle = normaliser_cle_url(html_url)
                if not cle or cle in trouves:
                    continue
                trouves[cle] = DepotDecouvert(
                    nom=item.get("full_name") or cle,
                    url=html_url,
                    etoiles=int(item.get("stargazers_count") or 0),
                    pousse_le=(item.get("pushed_at") or "")[:10],
                    description=(item.get("description") or "").strip()[:140],
                )
        except (OSError, urllib.error.URLError, ValueError):
            continue

    for requete in REQUETES_GITLAB:
        q = urllib.parse.quote(requete)
        url = (
            f"https://gitlab.com/api/v4/projects"
            f"?search={q}&order_by=last_activity_at&sort=desc&per_page=6"
        )
        try:
            items = _requete_json(url)
            for item in items or ():
                web_url = item.get("web_url") or ""
                pousse = (item.get("last_activity_at") or "")[:10]
                if not web_url or (pousse and pousse < seuil):
                    continue
                cle = normaliser_cle_url(web_url)
                if cle not in trouves:
                    trouves[cle] = DepotDecouvert(
                        nom=item.get("path_with_namespace") or cle,
                        url=web_url,
                        etoiles=int(item.get("star_count") or 0),
                        pousse_le=pousse,
                        description=(item.get("description") or "").strip()[:140],
                    )
        except (OSError, urllib.error.URLError, ValueError):
            continue

    return list(trouves.values())


MOTS_PERTINENTS = re.compile(
    r"\b(retraite|retraites|pension|pensions|agirc|arrco|cnav|cor|openfisca|publicodes|catala|cotisation|cotisations|urssaf)\b",
    re.IGNORECASE,
)


def filtrer_nouveaux_depots(
    candidats: list[DepotDecouvert], connus: set[str]
) -> list[DepotDecouvert]:
    """Écarte les dépôts déjà connus et garde ceux dont le nom/description est pertinent."""
    retenus = []
    vus = set()
    for depot in candidats:
        cle = normaliser_cle_url(depot.url)
        if cle in connus or cle in vus:
            continue
        texte = f"{depot.nom} {depot.description}"
        if not MOTS_PERTINENTS.search(texte):
            continue
        vus.add(cle)
        retenus.append(depot)
    return sorted(retenus, key=lambda d: (d.pousse_le, d.etoiles), reverse=True)


def executer_veille(chercher_nouveaux: bool = True) -> tuple[list[VerdictReferent], list[DepotDecouvert]]:
    """Exécute en parallèle la vérification des référents et la découverte."""
    referents = charger_referents_ouverts()
    verdicts_par_id: dict[str, VerdictReferent] = {}

    with ThreadPoolExecutor(max_workers=8) as pool:
        futurs = {pool.submit(interroger_distant, entree): entree for entree in referents}
        futur_decouverte = pool.submit(chercher_candidats_distants) if chercher_nouveaux else None

        for futur in as_completed(futurs):
            entree = futurs[futur]
            distant = futur.result()
            verdicts_par_id[entree["id"]] = comparer_referent(entree, distant)

        nouveaux = (
            filtrer_nouveaux_depots(futur_decouverte.result(), urls_connues_du_depot())
            if futur_decouverte is not None
            else []
        )

    verdicts = [verdicts_par_id[e["id"]] for e in referents]
    return verdicts, nouveaux


def texte_d_autrui(texte: str, longueur: int = 160) -> str:
    """Un texte écrit par un inconnu (description d'un dépôt, nom d'une
    étiquette, message d'erreur), rendu en bout de code sur une ligne : dans le
    ticket, GitHub n'y lit ni mention, ni renvoi, ni lien, ni balise, ni colonne."""
    ligne = " ".join(texte.replace("`", "'").replace("|", "/").split())
    if len(ligne) > longueur:
        ligne = ligne[:longueur - 1].rstrip() + "…"
    return f"`{ligne}`" if ligne else "—"


def lien_du_depot(depot: DepotDecouvert) -> str:
    """Le lien vers un dépôt trouvé, si son adresse n'est que celle de son nom
    chez une forge que la veille interroge ; sinon son nom seul, sans lien."""
    nom_simple = re.fullmatch(r"[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+", depot.nom)
    forges = (f"https://github.com/{depot.nom}", f"https://gitlab.com/{depot.nom}")
    if nom_simple and depot.url in forges:
        return f"[{depot.nom}]({depot.url})"
    return texte_d_autrui(depot.nom)


def rendre_markdown(
    verdicts: list[VerdictReferent], nouveaux: list[DepotDecouvert]
) -> str:
    """Produit un rapport Markdown synthétique."""
    date_jour = dt.date.today().strftime("%Y-%m-%d")
    bouges = [v for v in verdicts if v.statut == "nouveau"]
    a_jour = [v for v in verdicts if v.statut == "a_jour"]
    injoignables = [v for v in verdicts if v.statut == "injoignable"]

    lignes = [
        f"# Veille open source des modèles de retraite ({date_jour})",
        "",
        f"- **{len(bouges)} modèle(s) référent(s) ayant évolué** depuis la dernière lecture",
        f"- **{len(a_jour)} modèle(s) inchangé(s)**",
        f"- **{len(injoignables)} adresse(s) non interrogeable(s) automatiquement**",
        f"- **{len(nouveaux)} dépôt(s) public(s) récent(s) hors registre**",
        "",
        "> Rappel (`docs/architecture.md`, § 3.1) : aucun modèle externe ne fait autorité sur la loi.",
        "> Chaque mise à jour sert à repérer des corrections ou des écarts, toujours tranchés au texte officiel.",
        "",
    ]

    if bouges:
        lignes.extend([
            "## 1. Modèles référents ayant évolué (`referents.yaml`)",
            "",
            "| Modèle | Lu le | Version / état au dépôt | Dernier état distant | Détail |",
            "|---|---|---|---|---|",
        ])
        for v in bouges:
            distant_txt = (
                f"{texte_d_autrui(v.version_distante)} / `{v.commit_distant}` ({v.date_distante})"
            )
            lignes.append(
                f"| [{v.nom}]({v.url}) (`{v.id}`) | {v.lu_le} | `{v.version_locale}` | {distant_txt} | "
                f"{texte_d_autrui(v.raison)} |"
            )
        lignes.append("")

    if nouveaux:
        lignes.extend([
            "## 2. Dépôts publics actifs non présents dans `referents.yaml`",
            "",
            "| Dépôt | Dernier push | ★ | Description |",
            "|---|---|---:|---|",
        ])
        for d in nouveaux[:20]:
            lignes.append(
                f"| {lien_du_depot(d)} | {d.pousse_le} | {d.etoiles} | {texte_d_autrui(d.description)} |"
            )
        lignes.append("")

    if a_jour:
        noms = ", ".join(f"`{v.id}`" for v in a_jour)
        lignes.extend([f"**Modèles stables :** {noms}.", ""])

    if injoignables:
        noms = ", ".join(f"`{v.id}` ({texte_d_autrui(v.raison)})" for v in injoignables)
        lignes.extend([f"**Hors API git :** {noms}.", ""])

    return "\n".join(lignes)


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    analyseur.add_argument("--markdown", action="store_true",
                           help="affiche le rapport complet en Markdown")
    analyseur.add_argument("--sans-decouverte", action="store_true",
                           help="vérifie seulement les modèles de referents.yaml")
    analyseur.add_argument("--json", metavar="FICHIER",
                           help="écrit le résultat détaillé en JSON")
    args = analyseur.parse_args(argv)

    verdicts, nouveaux = executer_veille(chercher_nouveaux=not args.sans_decouverte)

    if args.json:
        cible = Path(args.json)
        cible.parent.mkdir(parents=True, exist_ok=True)
        charge = {
            "date": dt.date.today().strftime("%Y-%m-%d"),
            "referents": [asdict(v) for v in verdicts],
            "nouveaux_depots": [asdict(d) for d in nouveaux],
        }
        cible.write_text(
            json.dumps(charge, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )

    rapport = rendre_markdown(verdicts, nouveaux)
    sys.stdout.buffer.write((rapport + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
