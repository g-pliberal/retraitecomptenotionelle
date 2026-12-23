"""L'histoire des prélèvements sur les pensions et sur les salaires.

La fiche de paie du site et la pension nette qu'il affiche sont aux taux de
l'année courante (``prelevements_remuneration.yaml``). Les indicateurs de cycle
de vie nets (``moteur/js/cycle-de-vie.js``, par le jumeau de ce module,
``moteur/js/prelevements-historiques.js``) suivent une carrière et
une retraite sur des décennies : la CSG n'existait pas avant 1991, la
cotisation maladie des pensions a valu jusqu'à 3,8 % sur les complémentaires,
le salarié du privé payait 6,8 % de maladie en 1992. Ce module lit ces taux,
marche par marche, dans ``data/reference/legislation/prelevements_historiques.yaml``,
qu'écrit ``scripts/fetch/ipp_prelevements_sociaux.py`` depuis les barèmes de
l'IPP, et, pour la cotisation maladie des pensions des régimes de base que
l'IPP n'écrit pas — la fonction publique, les exploitants agricoles, les
régimes spéciaux —, depuis les textes (``scripts/fetch/maladie_des_pensions.py``).

Ce que ces taux prélèvent sur une pension ou un revenu, le portage seul le
calcule : une année qui change de taux y prélève la moyenne de ses douze mois.

L'indépendant a ses barèmes : la maladie des artisans et commerçants ou celle
des professions libérales, la cotisation d'allocations familiales des
travailleurs indépendants, et la CSG et la CRDS de l'activité, sans abattement,
sur son revenu augmenté de ses cotisations jusqu'en 2024. Un barème
d'indépendant s'écrit en tranches qui s'ajoutent (``TRANCHES`` du portage) et, depuis
2015, en paliers : en deçà d'un certain revenu, un taux réduit sur tout le
revenu, interpolé comme :class:`~retraite_notionnelle.remuneration.BaremeProgressif`
l'interpole pour la fiche de paie.

Le net imposable (action 138, étape 5) : l'impôt sur le revenu
(:mod:`~retraite_notionnelle.impot_revenu`) part du revenu que la loi laisse
imposer, le brut moins les cotisations et la part de la CSG que l'article 154
quinquies du code général des impôts admet en déduction — rien avant 1997, et
depuis, la colonne ``deductible`` de chaque marche de CSG. Le reste de la CSG,
la CRDS et la CASA restent imposables ; les cotisations, maladie des pensions
et contribution de solidarité des agents publics comprises, se déduisent
(art. 83).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .chargement import charger_yaml

CHEMIN = Path("reference") / "legislation" / "prelevements_historiques.yaml"

#: Les familles de la fiche de paie que l'histoire couvre, par le profil de la
#: fiche (``prelevements_remuneration.yaml``, ``profils``) : le salarié du privé,
#: l'agent non titulaire, salarié du régime général pour sa maladie et agent
#: public pour la solidarité, et l'agent à retenue — fonctionnaire ou agent d'un
#: régime spécial, dont les taux de maladie sont ceux des agents de l'État.
#: L'indépendant a la sienne selon ses régimes de base (:func:`famille_de_la_fiche`).
FAMILLES = {"salarie_prive": "prive", "salarie_ircantec": "contractuel",
            "agent_seul": "agent"}

#: Les régimes de base qui font d'un indépendant un avocat, un libéral, un
#: artisan ; les autres sont commerçants — l'Organic, le RSI, et depuis 2018 la
#: sécurité sociale des indépendants au régime général. Avant 1973, l'artisan
#: relève des droits en points de la CANCAVA (action 138, étape 18).
REGIMES_AVOCATS = frozenset({"cnbf"})
#: La famille de l'indépendant qu'aucun de ces régimes ne range ailleurs.
FAMILLE_PAR_DEFAUT = "commercant"
REGIMES_LIBERAUX = frozenset({"cnavpl"})
REGIMES_ARTISANS = frozenset({"cancava", "cancava_avant_1973"})


def famille_de_la_fiche(profil: str | None, regimes) -> str | None:
    """La famille dont l'histoire prélève une fiche de paie : celle du profil
    (:data:`FAMILLES`), ou, pour un indépendant, celle de ses régimes de base de
    l'année (``FAMILLES_INDEPENDANTES`` du portage). ``None`` hors de l'histoire."""
    if profil != "independant":
        return FAMILLES.get(profil)
    regimes = frozenset(regimes)
    if regimes & REGIMES_AVOCATS:
        return "avocat"
    if regimes & REGIMES_LIBERAUX:
        return "liberal"
    if regimes & REGIMES_ARTISANS:
        return "artisan"
    return FAMILLE_PAR_DEFAUT


@dataclass(frozen=True)
class Serie:
    """Les marches d'un prélèvement, de la plus ancienne à la plus récente."""

    nom: str
    #: Chaque marche : sa date, et ses taux — ses ``paliers`` en couples.
    marches: tuple[tuple[dt.date, dict[str, float | tuple]], ...]
    #: La première marche vaut-elle en deçà d'elle ? Vrai pour la maladie, que
    #: les barèmes de l'IPP ne prennent qu'en 1967 ; faux pour ce qui est né à
    #: sa première marche.
    tenue_avant: bool = False

    def en_vigueur(self, jour: dt.date) -> dict[str, float]:
        retenues: dict[str, float] = {}
        for debut, valeurs in self.marches:
            if debut > jour:
                break
            retenues = valeurs
        if not retenues and self.tenue_avant and self.marches:
            return self.marches[0][1]
        return retenues

    def valeur(self, jour: dt.date, cle: str = "taux") -> float:
        return self.en_vigueur(jour).get(cle, 0.0)


def _serie(nom: str, marches, tenue_avant: bool) -> Serie:
    lues = []
    for marche in marches:
        valeurs = {cle: (tuple((float(seuil), float(taux)) for seuil, taux in valeur)
                         if cle == "paliers" else float(valeur))
                   for cle, valeur in marche.items()
                   if cle not in ("depuis", "texte", "jorf", "ancrage")}
        lues.append((dt.date.fromisoformat(str(marche["depuis"])), valeurs))
    return Serie(nom=nom, marches=tuple(sorted(lues, key=lambda m: m[0])),
                 tenue_avant=tenue_avant)


@dataclass(frozen=True)
class PrelevementsHistoriques:
    """Les prélèvements des pensions et des salaires, date par date."""

    pensions: dict[str, Serie]
    salaires: dict[str, Serie]
    lu_le: str
    independants: dict[str, Serie] = field(default_factory=dict)
    #: Les régimes dont chaque cotisation maladie des pensions prélève la part,
    #: hors des complémentaires, que ``prelevements_remuneration.yaml`` nomme.
    regimes_des_pensions: dict[str, frozenset[str]] = field(default_factory=dict)
    #: Les cotisations qu'un âge borne : avant le premier mois au premier jour
    #: duquel le pensionné l'a, chacune prélève la part de ses régimes, que les
    #: autres ne prélèvent pas ; à cet âge, plus rien — les chemins de fer
    #: secondaires « jusqu'à [leur] soixantième anniversaire ».
    avant_l_age: dict[str, float] = field(default_factory=dict)

    # -- les pensions ------------------------------------------------------

    def taux_csg_pension(self, jour: dt.date, taux: str) -> float:
        """La CSG d'une pension, au taux ``plein``, ``median`` ou ``reduit`` ;
        zéro pour un taux qui n'existe pas encore."""
        return self.pensions[f"csg_taux_{taux}"].valeur(jour)

    def csg_deductible_pension(self, jour: dt.date, taux: str = "plein") -> float:
        """La part de la CSG d'une pension, au taux ``plein``, ``median`` ou
        ``reduit``, que le revenu imposable déduit (CGI, art. 154 quinquies) :
        zéro avant 1997."""
        return self.pensions[f"csg_taux_{taux}"].valeur(jour, "deductible")


@lru_cache(maxsize=4)
def _charger(chemin: str, signature: tuple) -> PrelevementsHistoriques:
    contenu = charger_yaml(Path(chemin))
    tenues = set(contenu.get("tenues_avant_leur_premiere_marche") or ())
    return PrelevementsHistoriques(
        pensions={nom: _serie(nom, marches, nom in tenues)
                  for nom, marches in contenu["pensions"].items()},
        salaires={nom: _serie(nom, marches, nom in tenues)
                  for nom, marches in contenu["salaires"].items()},
        lu_le=str(contenu.get("lu_le", "")),
        independants={nom: _serie(nom, marches, nom in tenues)
                      for nom, marches in (contenu.get("independants") or {}).items()},
        regimes_des_pensions={serie: frozenset(regimes) for serie, regimes
                              in (contenu.get("regimes_des_pensions") or {}).items()},
        avant_l_age={serie: float(age) for serie, age
                     in (contenu.get("avant_l_age") or {}).items()},
    )


def charger_prelevements_historiques(racine_donnees: Path) -> PrelevementsHistoriques:
    """L'histoire des prélèvements, gardée tant que le fichier ne change pas."""
    chemin = Path(racine_donnees) / CHEMIN
    etat = chemin.stat()
    return _charger(str(chemin), (etat.st_mtime_ns, etat.st_size))
