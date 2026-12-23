#!/usr/bin/env python3
"""La liste de contrôle des textes : les rédactions d'articles qui touchent les retraites.

    python scripts/textes.py                    # la liste : par statut, par texte, et le cliquet
    python scripts/textes.py --sans-statut css  # les rédactions sans statut d'un texte
    python scripts/textes.py --non-lues         # par fiche, les rédactions non lues des articles qu'elle cite
    python scripts/textes.py --non-lues reversion  # celles d'une fiche en vigueur ou à venir, et leur mot à mot
    python scripts/textes.py --non-lues reversion --toutes  # les passées aussi
    python scripts/textes.py --inscrire         # les rédactions nouvelles de l'index, « à examiner »
    python scripts/textes.py --poser            # une fois : la liste initiale, depuis l'index

``docs/architecture.md``, § 6.6 : la carte part des textes, pas de la mémoire.
Le périmètre est déclaré dans ``data/reference/textes/perimetre.yaml`` : les
codes, aux chapitres qui touchent les retraites ; tout article dont une fiche
de la carte cite une rédaction, avec toutes ses rédactions ; et, en entier,
tout décret, loi ou arrêté dont une fiche cite une rédaction, sauf les textes
généraux qu'il déclare, qui n'entrent que par leurs articles cités. La liste est
``redactions.csv``, une ligne par rédaction ; ``textes.csv`` donne le titre de
chaque texte sous sa clé ; ``inscription.yaml`` dit jusqu'où l'index a été lu.

Le statut d'une rédaction ne s'écrit pas ici : il se lit dans les fiches
(``src/retraite_notionnelle/noyau/textes.py``). Ce script ne fait qu'apporter
les rédactions. ``--inscrire`` ajoute celles que l'index porte et que la liste
n'a pas encore — une loi parue depuis, un texte qu'une fiche vient de citer —
datées du jour, et donc « à examiner » : le cliquet des rédactions sans statut
ne monte jamais. Il met aussi à jour la fin des rédactions qu'une suivante a
remplacées. Il lit l'index LEGI du dépôt (``scripts/fetch/dila_index.py legi
--recuperer``, puis ``--mettre-a-jour``) ; les tests, eux, ne lisent que la
liste. Les accords Agirc-Arrco ne sont pas dans LEGI mais dans KALI, la base
des conventions collectives : ``--inscrire`` lit aussi l'index de KALI s'il
est là (``dila_index.py kali --recuperer``), et apporte les articles des
accords que ``perimetre.yaml`` déclare, avec ceux des avenants rangés sous
eux. Sans cet index, les rédactions de KALI déjà inscrites restent telles
quelles.
"""

from __future__ import annotations

import argparse
import collections
import csv
import io
import re
import sys
import unicodedata
from datetime import date
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE / "scripts" / "fetch"))

from retraite_notionnelle.somme import somme_ordonnee
from retraite_notionnelle.noyau import carte, textes  # noqa: E402

DOSSIER = textes.TEXTES
EN_VIGUEUR = "2999-01-01"
MOIS = {m: i for i, m in enumerate(
    ("janvier", "fevrier", "mars", "avril", "mai", "juin", "juillet", "aout",
     "septembre", "octobre", "novembre", "decembre"), 1)}


def _simple(texte: str) -> str:
    sans_accent = unicodedata.normalize("NFKD", texte).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "_", sans_accent.lower()).strip("_")


def cle_de(titre: str) -> str:
    """La clé d'un texte, tirée de son titre : ``decret_2003_1306``,
    ``loi_2023_270``, ``arrete_1970_12_30``, ou le titre d'un code."""
    simple = _simple(titre)
    numero = re.match(r"(decret|loi|arrete|ordonnance)_n_?(\d+)_(\d+)", simple)
    if numero:
        return f"{numero.group(1)}_{numero.group(2)}_{numero.group(3)}"
    datee = re.match(r"(arrete|decret)_du_(\d+)(?:er)?_([a-z]+)_(\d{4})", simple)
    if datee and datee.group(3) in MOIS:
        return f"{datee.group(1)}_{datee.group(4)}_{MOIS[datee.group(3)]:02d}_{int(datee.group(2)):02d}"
    return simple[:60].rstrip("_")


def cle_libre(cle: str, titre: str, prises: dict[str, str]) -> str:
    """Une clé qu'aucun autre texte ne tient. Deux arrêtés du même jour ont la
    même clé datée : le 10 juillet 2026, un arrêté par section libérale en
    approuve les règlements. Le sigle entre parenthèses qui finit le titre les
    distingue (``arrete_2026_07_10_carmf``), et, à défaut, un rang."""
    sigle = re.search(r"\(([^()]*)\)\s*$", titre)
    base = f"{cle}_{_simple(sigle.group(1))}" if sigle and _simple(sigle.group(1)) else cle
    libre, rang = base, 2
    while prises.get(libre, titre) != titre:
        libre, rang = f"{base}_{rang}", rang + 1
    return libre


NATURES = {"accord_national_interprofessionnel": "ani", "avenant": "avenant",
           "deliberation": "deliberation", "accord": "accord",
           "protocole_d_accord": "protocole"}


def cle_d_accord(titre: str) -> str:
    """La clé d'un texte de KALI, tirée de son titre : ``ani_2017_11_17``,
    ``avenant_2024_12_18_n23`` — quatre avenants du même jour se distinguent
    par leur numéro."""
    simple = _simple(titre)
    trouve = re.match(r"(%s)(?:_n_(\w+?))?_du_(\d+)(?:er)?_([a-z]+)_(\d{4})"
                      % "|".join(sorted(NATURES, key=len, reverse=True)), simple)
    if not trouve or trouve.group(4) not in MOIS:
        return cle_de(titre)
    cle = (f"{NATURES[trouve.group(1)]}_{trouve.group(5)}_{MOIS[trouve.group(4)]:02d}"
           f"_{int(trouve.group(3)):02d}")
    return f"{cle}_n{trouve.group(2)}" if trouve.group(2) else cle


def _cle_d_article(article: str):
    """L351-4 avant L351-10 : les nombres se comparent en nombres."""
    return [(0, int(x)) if x.isdigit() else (1, x) for x in re.split(r"(\d+)", article or "")]


def _ligne(ident, cle, article, debut, fin, inscrite_le="") -> dict:
    return {"id": ident, "texte": cle, "article": article or "", "debut": debut or "",
            "fin": "" if fin in ("", None, EN_VIGUEUR) else fin, "inscrite_le": inscrite_le}


def selection(db, perimetre: dict, fiches: dict[str, dict],
              connus: dict[str, str] | None = None) -> tuple[dict[str, dict], dict[str, str]]:
    """Les rédactions du périmètre que l'index porte, par identifiant, et le
    titre de chaque texte, par clé. Un texte déjà inscrit (``connus``, clé →
    titre) garde sa clé ; un texte nouveau n'en prend jamais une déjà tenue."""
    lignes: dict[str, dict] = {}
    titres: dict[str, str] = {}
    connus = connus or {}
    cle_connue = {titre: cle for cle, titre in connus.items()}
    codes = {code["titre"]: code for code in perimetre["codes"]}
    generaux = {texte["titre"] for texte in perimetre.get("textes_generaux") or []}
    requete = "SELECT id, num, date, fin FROM doc WHERE titre = ? AND id LIKE 'LEGIARTI%'"
    for code in perimetre["codes"]:
        titres[code["cle"]] = code["titre"]
        motif = re.compile(code["articles"]) if code.get("articles") else None
        for ident, num, debut, fin in db.execute(requete, (code["titre"],)):
            if motif is None or motif.search(num or ""):
                lignes[ident] = _ligne(ident, code["cle"], num, debut, fin)
    if perimetre.get("textes_cites"):
        for ident in sorted(textes.citations(fiches)):
            trouve = db.execute("SELECT titre, num FROM doc WHERE id = ?", (ident,)).fetchone()
            if trouve is None:
                continue
            titre, num = trouve
            if titre in codes:
                cle = codes[titre]["cle"]
            else:
                cle = cle_connue.get(titre) or cle_de(titre)
            if titre in codes or titre in generaux or titre.startswith("Code "):
                rangs = db.execute(requete + " AND num = ?", (titre, num))
            else:
                rangs = db.execute(requete, (titre,))
            prises = {**connus, **titres}
            if prises.get(cle, titre) != titre:
                cle = cle_libre(cle, titre, prises)
            titres[cle] = titre
            for autre, numero, debut, fin in rangs:
                lignes.setdefault(autre, _ligne(autre, cle, numero, debut, fin))
    return lignes, titres


def selection_kali(db, perimetre: dict, connus: dict[str, str] | None = None
                   ) -> tuple[dict[str, dict], dict[str, str]]:
    """Les rédactions des accords que le périmètre déclare (``accords``), lues
    dans l'index de KALI : chaque article rangé sous l'accord — le sien, et
    ceux des avenants et délibérations qui le modifient —, chaque texte sous
    sa clé. Un texte déjà inscrit garde la sienne."""
    lignes: dict[str, dict] = {}
    titres: dict[str, str] = {}
    connus = connus or {}
    cle_connue = {titre: cle for cle, titre in connus.items()}
    requete = ("SELECT id, titre, num, date, fin FROM doc "
               "WHERE id LIKE 'KALIARTI%' AND convention = ?")
    for accord in perimetre.get("accords") or []:
        for ident, titre, num, debut, fin in db.execute(requete, (accord["titre"],)):
            cle = cle_connue.get(titre)
            if cle is None:
                cle = cle_d_accord(titre)
                prises = {**connus, **titres}
                if prises.get(cle, titre) != titre:
                    cle = cle_libre(cle, titre, prises)
                cle_connue[titre] = cle
            titres[cle] = titre
            lignes[ident] = _ligne(ident, cle, num, debut, fin)
    return lignes, titres


def ecrire(lignes: list[dict], titres: dict[str, str], source: str, jour: str,
           kali: str | None = None) -> None:
    lignes = sorted(lignes, key=lambda l: (l["texte"], _cle_d_article(l["article"]),
                                           l["debut"], l["id"]))
    flux = io.StringIO()
    ecrivain = csv.DictWriter(flux, fieldnames=textes.COLONNES, lineterminator="\n")
    ecrivain.writeheader()
    ecrivain.writerows(lignes)
    (DOSSIER / "redactions.csv").write_text(flux.getvalue(), encoding="utf-8", newline="\n")
    flux = io.StringIO()
    ecrivain = csv.writer(flux, lineterminator="\n")
    ecrivain.writerow(["texte", "titre"])
    ecrivain.writerows(sorted(titres.items()))
    (DOSSIER / "textes.csv").write_text(flux.getvalue(), encoding="utf-8", newline="\n")
    (DOSSIER / "inscription.yaml").write_text(
        "# Écrit par scripts/textes.py : l'index LEGI sur lequel la liste a été lue\n"
        "# en dernier, et le jour de cette lecture.\n"
        f"index: \"{source}\"\n"
        + (f"kali: \"{kali}\"\n" if kali else "")
        + f"lu_le: {jour}\n", encoding="utf-8", newline="\n")


def poser(db, source: str, jour: str) -> int:
    if (DOSSIER / "redactions.csv").exists():
        print("la liste est déjà posée : --inscrire y apporte les rédactions nouvelles",
              file=sys.stderr)
        return 1
    lignes, titres = selection(db, textes.perimetre(), carte.fiches())
    ecrire(list(lignes.values()), titres, source, jour)
    print(f"{len(lignes)} rédactions posées, de {len(titres)} textes. Poser le cliquet :"
          f" redactions_sans_statut: {len(textes.sans_statut())}")
    return 0


def inscrire(db, source: str, jour: str, kali=None, source_kali: str | None = None) -> int:
    """``kali`` : l'index de KALI, où sont les accords Agirc-Arrco ; absent,
    leurs rédactions inscrites restent telles quelles, et ``inscription.yaml``
    garde la date de la dernière lecture de KALI."""
    actuelles = {l["id"]: l for l in textes.redactions()}
    connus = textes.titres()
    lignes, titres = selection(db, textes.perimetre(), carte.fiches(), connus)
    if kali is not None:
        de_kali, titres_kali = selection_kali(kali, textes.perimetre(), {**connus, **titres})
        lignes.update(de_kali)
        titres.update(titres_kali)
    else:
        lu = DOSSIER / "inscription.yaml"
        trouve = re.search(r'^kali: "(.*)"$', lu.read_text(encoding="utf-8"), re.M) \
            if lu.exists() else None
        source_kali = trouve.group(1) if trouve else None
        print("Index de KALI absent : les accords Agirc-Arrco ne sont pas relus "
              "(python scripts/fetch/dila_index.py kali --recuperer)", file=sys.stderr)
    nouvelles = sorted(set(lignes) - set(actuelles))
    remplacees = 0
    for ident, ligne in lignes.items():
        if ident in actuelles:
            ancienne = actuelles[ident]
            if (ancienne["debut"], ancienne["fin"]) != (ligne["debut"], ligne["fin"]):
                remplacees += 1
            actuelles[ident] = {**ligne, "inscrite_le": ancienne["inscrite_le"]}
        else:
            actuelles[ident] = {**ligne, "inscrite_le": jour}
    ecrire(list(actuelles.values()), {**connus, **titres}, source, jour, source_kali)
    print(f"{len(nouvelles)} rédactions nouvelles inscrites « à examiner », {remplacees} "
          f"dont les dates ont changé ; index lu : {source}")
    for ident in nouvelles[:20]:
        ligne = actuelles[ident]
        print(f"  + {ligne['texte']} {ligne['article']} ({ligne['debut']}) {ident}")
    return 0


def etat(sans_statut_de: str | None) -> int:
    lignes = textes.redactions()
    statuts = textes.statuts()
    par_texte = collections.defaultdict(collections.Counter)
    for ligne in lignes:
        par_texte[ligne["texte"]][statuts[ligne["id"]] or "sans_statut"] += 1
    total = collections.Counter(s or "sans_statut" for s in statuts.values())
    ordre = list(textes.STATUTS) + ["sans_statut"]
    print(f"{len(lignes)} rédactions, de {len(par_texte)} textes : "
          + ", ".join(f"{s} {total[s]}" for s in ordre if total[s]))
    cliquet = (textes.perimetre().get("cliquet") or {}).get("redactions_sans_statut")
    print(f"Le cliquet admet {cliquet} rédactions sans statut.\n")
    titres = textes.titres()
    for cle, compte in sorted(par_texte.items(), key=lambda x: -somme_ordonnee(x[1].values())):
        print(f"  {cle:<22} {somme_ordonnee(compte.values()):>5}  "
              + ", ".join(f"{s} {compte[s]}" for s in ordre if compte[s])
              + f"  — {titres.get(cle, '?')[:70]}")
    if sans_statut_de:
        print()
        for ligne in lignes:
            if ligne["texte"] == sans_statut_de and statuts[ligne["id"]] is None:
                print(f"  {ligne['article']:<14} {ligne['debut']} → {ligne['fin'] or 'en vigueur'}"
                      f"  {ligne['id']}")
    return 0


def mot_a_mot(db, titre: str, num: str, ident: str) -> str:
    """Ce que la rédaction ``ident`` change à la dernière version de son
    article qui a été en vigueur avant elle, dans l'index (action 184,
    étape 2), comme ``dila_cherche.py legi --diff``."""
    from dila_cherche import _a_vecu, difference

    avant = None
    lignes = db.execute("SELECT id, date, fin, nature, num, titre, texte FROM doc "
                        "WHERE titre = ? AND num = ? ORDER BY date, id", (titre, num))
    for ligne in lignes:
        if ligne[0] == ident:
            if avant is None:
                return "(première version)"
            return difference(avant[6] or "", ligne[6] or "") or (
                "(texte inchangé) : à déclarer sans effet dans la fiche (textes_sans_effet)")
        if _a_vecu(ligne):
            avant = ligne
    return "(absente de l'index)"


def detail(fiche: str, vue: list[dict], titres: dict[str, str], db=None,
           toutes: bool = False) -> list[str]:
    """Les rédactions non lues d'une fiche, en lignes, chacune suivie de son
    mot à mot quand l'index est là : celles en vigueur ou à venir, que la
    veille compte ; les passées, comptées, et montrées si ``toutes``."""
    vivantes = [r for r in vue if r["vivante"]]
    passees = len(vue) - len(vivantes)
    lignes = [f"{fiche} : {len(vue)} rédaction{'s' * (len(vue) > 1)} non lue{'s' * (len(vue) > 1)} "
              f"des articles qu'elle cite, dont {len(vivantes)} en vigueur ou à venir."]
    montrees = vue if toutes else vivantes
    if montrees:
        lignes.append("")
    for r in montrees:
        etiquette = ("en vigueur ou à venir" if r["vivante"] else "passée") + (
            ", même numéro qu'un autre article" if r["homonyme"] else "")
        lignes.append(f"  {r['texte']} {r['article']}  {r['debut']} → {r['fin'] or 'en vigueur'}  "
                      f"{r['id']}  [{etiquette} ; {r['statut'] or 'sans statut'}]")
        if db is not None:
            lignes.append("      " + mot_a_mot(db, titres.get(r["texte"], ""), r["article"], r["id"]))
    if passees and not toutes:
        pluriel = "s" * (passees > 1)
        lignes += ["", f"{passees} rédaction{pluriel} passée{pluriel}, non montrée{pluriel} : "
                       f"python scripts/textes.py --non-lues {fiche} --toutes"]
    return lignes


def reponses_dues(fiche: str, vue: list[dict], titres: dict[str, str], db=None) -> list[str]:
    """Les rédactions sans réponse d'une fiche (``textes.sans_reponse``,
    note de décision 0009, sixième cliquet), en lignes, chacune suivie de son
    mot à mot quand l'index est là."""
    apres = len([r for r in vue if r["echeance"] is not None])
    lignes = [f"{fiche} : {len(vue)} rédaction{'s' * (len(vue) > 1)} en vigueur ou à venir "
              f"sans réponse de la fiche, dont {apres} inscrite{'s' * (apres > 1)} après la "
              "pose du cliquet.", ""]
    rien = "la fiche n'en dit rien"
    for r in vue:
        quand = (f"inscrite le {r['inscrite_le']}, la suite avertit après le {r['echeance']}"
                 if r["echeance"] is not None else "d'avant la pose")
        lignes.append(f"  {r['texte']} {r['article']}  {r['debut']} → {r['fin'] or 'en vigueur'}  "
                      f"{r['id']}  [{quand} ; {r['dit'] or rien}]")
        if db is not None:
            lignes.append("      " + mot_a_mot(db, titres.get(r["texte"], ""), r["article"], r["id"]))
    return lignes + ["", "Deux réponses possibles : une version qui la compte parmi ses textes, "
                         "ou une déclaration sans effet, avec le mot à mot qui le montre "
                         "(textes_sans_effet)."]


def sans_reponse(fiche: str | None, index: str | None) -> int:
    """Sans fiche : le compte par fiche des rédactions sans réponse, celles
    que la veille montre d'abord. Avec : leur détail, et leur mot à mot si
    l'index est là."""
    vues = textes.sans_reponse()
    if fiche is None:
        compte = {nom: (len([r for r in vue if r["echeance"] is not None or r["dit"] is None]),
                        len(vue)) for nom, vue in vues.items()}
        print(f"{somme_ordonnee(n for _, n in compte.values())} rédactions en vigueur ou à venir "
              f"sans réponse, sur {len(vues)} fiches ; la veille en montre "
              f"{len([d for d, _ in compte.values() if d])}, celles qui ne disent rien d'une "
              "rédaction ou en doivent une inscrite après la pose :")
        for nom, (dues, tout) in sorted(compte.items(), key=lambda x: (-x[1][0], -x[1][1], x[0])):
            print(f"  {nom:<52} {dues:>3} montrées, {tout:>4} en tout")
        print("\nLe détail d'une fiche : python scripts/textes.py --sans-reponse <fiche>")
        return 0
    from dila_index import chemin_index, ouvrir_lecture

    db = None
    if chemin_index("legi", index).exists():
        db, source = ouvrir_lecture("legi", index)
        print(f"Mot à mot lu dans l'{source}.")
    print("\n".join(reponses_dues(fiche, vues.get(fiche, []), textes.titres(), db)))
    return 0


def non_lues(fiche: str | None, index: str | None, toutes: bool = False) -> int:
    """Sans fiche : celles qui ont des rédactions non lues, les plus exposées
    d'abord. Avec : ses rédactions non lues en vigueur ou à venir, les passées
    aussi si ``toutes``, et leur mot à mot si l'index est là."""
    vues = textes.non_lues()
    if fiche is None:
        compte = {nom: (len([r for r in vue if r["vivante"] and not r["homonyme"]]), len(vue))
                  for nom, vue in vues.items()}
        total = somme_ordonnee(n for _, n in compte.values())
        print(f"{total} rédactions non lues, sur {len(vues)} fiches qui citent leur article, "
              f"dont {len([v for v, _ in compte.values() if v])} fiches avec une rédaction en "
              "vigueur ou à venir :")
        for nom, (vivantes, tout) in sorted(compte.items(), key=lambda x: (-x[1][0], -x[1][1], x[0])):
            print(f"  {nom:<52} {vivantes:>3} en vigueur ou à venir, {tout:>4} en tout")
        print("\nLe détail d'une fiche : python scripts/textes.py --non-lues <fiche>")
        return 0
    from dila_index import chemin_index, ouvrir_lecture

    db = None
    if chemin_index("legi", index).exists():
        db, source = ouvrir_lecture("legi", index)
        print(f"Mot à mot lu dans l'{source}.")
    else:
        print("Index LEGI absent, pas de mot à mot : "
              "python scripts/fetch/dila_index.py legi --recuperer")
    print("\n".join(detail(fiche, vues.get(fiche, []), textes.titres(), db, toutes)))
    return 0


def main(argv: list[str] | None = None) -> int:
    analyseur = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    analyseur.add_argument("--poser", action="store_true", help="pose la liste initiale")
    analyseur.add_argument("--inscrire", action="store_true",
                           help="apporte les rédactions nouvelles, « à examiner »")
    analyseur.add_argument("--sans-statut", metavar="TEXTE",
                           help="liste les rédactions sans statut de ce texte")
    analyseur.add_argument("--non-lues", metavar="FICHE", nargs="?", const="",
                           help="les rédactions qu'une fiche n'a pas lues des articles "
                                "qu'elle cite ; sans fiche, le compte par fiche")
    analyseur.add_argument("--sans-reponse", metavar="FICHE", nargs="?", const="",
                           help="les rédactions en vigueur ou à venir auxquelles une fiche "
                                "n'a pas répondu ; sans fiche, le compte par fiche")
    analyseur.add_argument("--toutes", action="store_true",
                           help="avec --non-lues FICHE : ses rédactions passées aussi")
    analyseur.add_argument("--date", help="le jour de l'inscription (AAAA-MM-JJ)")
    analyseur.add_argument("--index", help="chemin de l'index LEGI")
    analyseur.add_argument("--index-kali", help="chemin de l'index de KALI, où sont les "
                                                "accords Agirc-Arrco")
    args = analyseur.parse_args(argv)
    if args.sans_reponse is not None:
        return sans_reponse(args.sans_reponse or None, args.index)
    if args.non_lues is not None:
        return non_lues(args.non_lues or None, args.index, args.toutes)
    if not (args.poser or args.inscrire):
        return etat(args.sans_statut)
    from dila_index import chemin_index, ouvrir_lecture

    jour = args.date or date.today().isoformat()
    db, source = ouvrir_lecture("legi", args.index)
    if args.poser:
        return poser(db, source, jour)
    kali, source_kali = (ouvrir_lecture("kali", args.index_kali)
                         if chemin_index("kali", args.index_kali).exists() else (None, None))
    return inscrire(db, source, jour, kali, source_kali)


if __name__ == "__main__":
    sys.exit(main())
