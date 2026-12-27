"""Le système 1 au format de « Mon estimation retraite », sur le site.

Les départs que la synthèse officielle chiffre — au plus tôt, au taux plein, au
taux plein automatique — sont datés par le pilote du portage
(``agesDeLEstimation``, ``moteur/js/pilote.js``), liquidés étage par étage
(``departEstime``, ``moteur/js/contexte.js``), et la page les montre en brut
mensuel, étage par étage, le net en second, à côté du total que le lecteur
recopie de son estimation (``estimationOfficielle``, ``moteur/js/pages.js``).
Ils n'ont que cet exemplaire depuis l'action 161, étape 6. Ces tests tiennent
chaque âge du pilote à celui que l'étape « ouvrir le droit » oppose à la
carrière liquidée à cet âge, chaque départ à la liquidation que l'échéancier
simule de cette carrière, étage par étage posé à la main sur elle, et la page
à ce qu'elle promet. Règles et échéancier sont ceux du portage, que la façade
des tests sert (action 161, étape 9b) : rien n'y tourne plus en Python. Les
carrières sont fictives.
"""

from __future__ import annotations

import html
import json
import re
import shutil
import subprocess
import tempfile
from dataclasses import asdict, dataclass
from functools import cache
from pathlib import Path

import pytest

from retraite_notionnelle.remuneration import assiette_maladie, charger_prelevements
from retraite_notionnelle.web.site import ErreurSite, module, site
from facade import Simulateur, ouvrir
from outils_pont import Saisies, refus_de_la_saisie, saisie_du_portage
from outils_web import montants_du_portage, page  # noqa: F401 — les fixtures partagées

RACINE = Path(__file__).resolve().parents[1]

#: Des carrières fictives qui traversent les cas du bloc : un départ légal
#: confondu avec le taux plein, trois âges distincts, la carrière longue, le
#: régime intégré et l'additionnel, les enfants, un petit salaire, un relevé,
#: deux métiers ; puis ceux qui n'ont aucun départ à chiffrer.
REQUETES = {
    "defaut": {},
    "trois_ages": {"naissance": "1968-05-01", "debut": "1990-09", "liquidation": "2032-01"},
    "carriere_longue": {"naissance": "1966-02-01", "debut": "1984-09",
                        "liquidation": "2030-01"},
    # La même, coupée de deux ans de chômage indemnisé, dont D. 351-1-2 répute
    # cotisés quatre trimestres, sous chaque état du droit.
    "carriere_longue_chomage": {"naissance": "1966-02-01", "debut": "1984-09",
                                "liquidation": "2030-01",
                                "interruptions": "2008:2009:chomage_indemnise"},
    "fonctionnaire": {"naissance": "1975-01-01", "statut": "fonctionnaire_etat",
                      "debut": "1998-09", "primes": "0.2"},
    "cadre": {"naissance": "1976-04-01", "statut": "salarie_prive_cadre", "debut": "1999-09"},
    "mere": {"naissance": "1980-06-01", "sexe": "F", "enfants": "3", "debut": "2003-09"},
    "petit_salaire": {"naissance": "1985-01-01", "debut": "2010-01",
                      "unite_revenu": "euros_mois", "salaire": "1100"},
    "releve": {"naissance": "1975-01-01", "liquidation": "2039-01", "releve": "\n".join(
        f"{annee}:salarie_prive_non_cadre:{20_000 + 500 * (annee - 1997)}"
        for annee in range(1997, 2026))},
    # Le même relevé, prolongé jusqu'à chaque départ, mais coupé de chômage,
    # puis d'une période en Allemagne, que la prolongation respecte.
    "releve_interrompu": {"naissance": "1975-01-01", "liquidation": "2039-01",
                          "releve": "\n".join(
                              f"{annee}:salarie_prive_non_cadre:{20_000 + 500 * (annee - 1997)}"
                              for annee in range(1997, 2026)),
                          "interruptions": "2028:2029:chomage_indemnise",
                          "etranger1_pays": "DE", "etranger1_debut": "2031-01",
                          "etranger1_fin": "2033-07", "etranger1_activite": "salariee"},
    # Un relevé qui s'arrête en 2018, d'un né en 1966 : prolongé, il atteint
    # la durée requise avant 67 ans ; arrêté, il ne le faisait jamais, et le
    # taux plein attendait l'âge où il est automatique.
    "releve_ancien": {"naissance": "1966-09-01", "releve": "\n".join(
        f"{annee}:salarie_prive_cadre:{30_000 + 900 * (annee - 1990)}"
        for annee in range(1990, 2019))},
    # Le départ anticipé des assurés handicapés, une incapacité d'au moins
    # 50 % depuis le premier emploi : il ouvre le premier départ, au taux plein.
    "handicap": {"naissance": "1975-01-01", "debut": "1996-01", "handicap": "1996-01"},
    "deux_metiers": {"unite_revenu": "euros_mois", "salaire": "2900",
                     "metier2_debut": "40", "metier2_statut": "artisan",
                     "metier2_salaire": "4200"},
    "parti": {"naissance": "1955-01-01", "liquidation": "2017-01"},
    "par_pension": {"situation": "retraite", "pension": "1500"},
    # La radiation pour invalidité ouvre la pension du fonctionnaire à tout
    # âge : la saisie date elle-même ce départ.
    "radiation": {"naissance": "1975", "statut": "fonctionnaire_etat",
                  "radiation_invalidite": "2010-06", "invalidite_imputable": "oui",
                  "taux_invalidite": "60", "metier2_debut": "2010-06",
                  "metier2_statut": "salarie_prive_non_cadre"},
}


#: Les départs que la synthèse de « Mon estimation retraite » chiffre, dans son
#: ordre — au plus tôt, l'âge légal ou la carrière longue qui le devance ; au
#: taux plein ; au taux plein automatique —, et la règle de l'étape « ouvrir le
#: droit » qui en date un ; le taux plein se lit sur la pension (`_minorees`).
REGLES = {"legal": ouvrir.age_ouverture_droit, "taux_plein": None,
          "automatique": ouvrir.age_annulation_droit}

#: Le droit qui s'applique, puis les deux droits contrefactuels du scénario 1
#: (action 138, étape 10) : la loi de 2023 sans la suspension, et le droit au
#: 31 août 2023.
DROITS = (None, "loi_2023_sans_suspension", "au_31_aout_2023")


@pytest.fixture(scope="module")
def saisies() -> Saisies:
    """Les saisies du portage, et un simulateur de la façade, que le portage
    sert : ces tests ne simulent plus rien au moteur Python (action 161)."""
    return Saisies(Simulateur)


def _au_depart(requete: dict, age: float) -> dict:
    """La requête liquidée à ``age`` : la saisie lit un âge nu, comme ceux des
    adresses d'avant le calendrier, à sa valeur exacte."""
    return {**requete, "liquidation": repr(age)}


@dataclass(frozen=True)
class Depart:
    """Un départ, tel que le portage le date et le chiffre (``departEstime``,
    ``moteur/js/contexte.js``) : ses montants sont bruts, annuels, en euros
    constants de l'année de référence."""

    quoi: tuple[str, ...]
    age: float
    date: str
    etages: dict[str, float]
    total: float
    minimum_vieillesse: float
    trimestres: int
    trimestres_requis: int
    motif_ouverture: str
    assiette_maladie: float
    assiette_regime_general: float
    #: Ce que chaque régime atteint à cet âge, quand ils n'ont pas tous les
    #: mêmes : ses codes, le ou les âges, la durée qu'il oppose, ce qui l'ouvre.
    par_regime: list[dict] | None
    #: Le champ où le lecteur recopie son estimation, ``None`` sans champ.
    recopie: str | None


def _departs_du_portage(requetes: list[dict], droit: str | None = None,
                        ) -> list[tuple[Depart, ...]]:
    """Les départs de chaque requête, datés et chiffrés par le portage
    (``departsDeLEstimation``, ``moteur/js/contexte.js``), sous le droit
    contrefactuel ``droit`` s'il en nomme un (``tests/js/comparer-estimation.mjs``).
    Vides où le bloc se tait : une saisie par la pension, des pensions que la
    saisie date elle-même, un départ d'une année passée, une carrière que la
    saisie ou le modèle refusent au départ déclaré."""
    if shutil.which("node") is None:
        pytest.skip("node absent : le portage JavaScript n'est pas vérifiable ici")
    with tempfile.NamedTemporaryFile("w", suffix=".json", encoding="utf-8",
                                     delete=False) as fichier:
        json.dump(requetes, fichier)
        chemin = fichier.name
    try:
        execution = subprocess.run(
            ["node", str(RACINE / "tests" / "js" / "comparer-estimation.mjs"), chemin,
             *([droit] if droit else [])],
            cwd=RACINE, capture_output=True, text=True, encoding="utf-8", check=False)
    finally:
        Path(chemin).unlink()
    assert execution.returncode == 0, execution.stderr[-2000:]
    lus = json.loads(execution.stdout)
    assert not [lu for lu in lus if isinstance(lu, dict)], lus
    return [tuple(Depart(**{**depart, "quoi": tuple(depart["quoi"])}) for depart in departs)
            for departs in lus]


@cache
def _estimation(droit: str | None = None) -> dict[str, tuple[Depart, ...]]:
    """Les départs de chaque requête du fichier, sous ``droit`` : un appel de
    node par état du droit."""
    return dict(zip(REQUETES, _departs_du_portage(list(REQUETES.values()), droit)))


def _departs(nom: str, droit: str | None = None) -> tuple[Depart, ...]:
    return _estimation(droit)[nom]


def _parametres(saisies, requete: dict, droit: str | None = None):
    """Les paramètres de la requête, sous le droit contrefactuel ``droit`` s'il
    en nomme un."""
    parametres = saisies.parametres(requete)
    return parametres if droit is None else parametres.avec(droit_contrefactuel=droit)


def _liquidation_de_l_echeancier(saisies, requete: dict, depart: Depart,
                                 droit: str | None = None) -> dict:
    """Ce que l'échéancier simule de la carrière que le portage bâtit de la
    requête à l'âge de ``depart`` : la liquidation de son échéancier sous le
    scénario 1, posée à la main étage par étage — la pension de chaque régime,
    minima compris, et la part qu'il sert de la majoration pour enfants, à
    l'étage que le catalogue lui donne —, en euros constants de l'année de
    référence ; le minimum vieillesse, qu'aucun régime ne sert, à part ; ce
    que frappent la cotisation maladie de 1 % et, pour un non-résident, le
    taux du régime général (:func:`~retraite_notionnelle.remuneration.assiette_maladie`)."""
    parametres = _parametres(saisies, requete, droit)
    simulateur = saisies.simulateur(parametres)
    carriere = saisies.carriere(_au_depart(requete, depart.age))
    resultat = simulateur.echeancier(carriere).au_depart
    passage = simulateur.macro.coefficient_prix(carriere.annee_liquidation,
                                                parametres.annee_euros_constants)
    etages: dict[str, float] = {}

    def porter(regime: str, montant: float) -> None:
        etage = simulateur.catalogue[regime].etage
        etages[etage] = etages.get(etage, 0.0) + montant * passage

    for pension in resultat.pensions_par_regime:
        porter(pension.regime, pension.montant)
    for avantage in resultat.avantages_appliques:
        if avantage.code == "majoration_enfants":
            for regime, part in avantage.par_regime:
                porter(regime, part)
    pensions = charger_prelevements(parametres.racine_donnees).pensions
    date = carriere.date_liquidation
    return {
        "age": carriere.age_liquidation, "date": f"{date.annee:04d}-{date.mois:02d}",
        "etages": etages, "total": sum(etages.values()),
        "minimum_vieillesse": passage * sum(avantage.montant
                                            for avantage in resultat.avantages_appliques
                                            if avantage.code == "minimum_vieillesse"),
        "trimestres": resultat.trimestres_valides,
        "trimestres_requis": resultat.trimestres_requis,
        "motif_ouverture": resultat.motif_ouverture,
        "assiette_maladie": passage * assiette_maladie(pensions.regimes_maladie, resultat)[0],
        "assiette_regime_general": passage * assiette_maladie(
            pensions.regimes_generaux, resultat)[0],
    }


def _ecarts(obtenu, attendu, chemin: str, ecarts: list[str]) -> None:
    """Un milliardième au plus sur un nombre, comme les témoins ; rien ailleurs."""
    if isinstance(attendu, bool) or not isinstance(attendu, (int, float)):
        if isinstance(attendu, dict) and isinstance(obtenu, dict):
            for cle in sorted(set(attendu) | set(obtenu)):
                _ecarts(obtenu.get(cle), attendu.get(cle), f"{chemin}.{cle}", ecarts)
        elif isinstance(attendu, list) and isinstance(obtenu, list) and len(attendu) == len(obtenu):
            for rang, (o, a) in enumerate(zip(obtenu, attendu)):
                _ecarts(o, a, f"{chemin}[{rang}]", ecarts)
        elif obtenu != attendu:
            ecarts.append(f"{chemin} : echeancier={str(attendu)[:80]} pilote={str(obtenu)[:80]}")
        return
    if isinstance(obtenu, bool) or not isinstance(obtenu, (int, float)):
        ecarts.append(f"{chemin} : echeancier={attendu} pilote={obtenu}")
        return
    if abs(obtenu - attendu) / max(abs(attendu), 1e-300) > 1e-9 and abs(obtenu - attendu) > 1e-12:
        ecarts.append(f"{chemin} : echeancier={attendu} pilote={obtenu}")


def _coefficient(detail: str, taux_plein: float) -> float:
    """La part du taux plein que le détail d'une pension dit : son taux, en
    annuités ; son coefficient d'anticipation, en points."""
    taux = re.search(r"× taux ([\d.]+)%", detail)
    if taux is not None:
        return float(taux.group(1)) / taux_plein
    anticipation = re.search(r"coefficient d'anticipation ([\d.]+)", detail)
    return 1.0 if anticipation is None else float(anticipation.group(1))


def _minorees(saisies, requete: dict, age: float, droit: str | None = None) -> set[str]:
    """Les régimes qui servent leur pension avec une décote, ou un coefficient
    d'anticipation, à qui part à `age`."""
    simulateur = saisies.simulateur(_parametres(saisies, requete, droit))
    pensions = simulateur.echeancier(
        saisies.carriere(_au_depart(requete, age))).au_depart.pensions_par_regime
    return {pension.regime for pension in pensions if _coefficient(
        pension.detail, 75.0 if pension.regime == "fonction_publique_etat" else 50.0) < 1.0}


@pytest.mark.parametrize("droit", DROITS)
def test_chaque_depart_est_a_l_age_que_le_droit_oppose_a_sa_carriere(saisies, droit):
    """Le pilote du portage date l'ouverture et le taux plein automatique au
    point fixe de leur règle : l'âge que l'étape « ouvrir le droit » oppose à la
    carrière que le portage bâtit à cet âge est l'âge du départ. Le taux plein
    est le premier mois dont aucune pension n'est minorée. Les âges que le
    départ réunit, la page les confondant, y sont déjà atteints. Sous le droit
    qui s'applique et sous les deux droits contrefactuels."""
    for nom, requete in REQUETES.items():
        actuel = saisies.simulateur(_parametres(saisies, requete, droit)).scenario_actuel
        for depart in _departs(nom, droit):
            carriere = saisies.carriere(_au_depart(requete, depart.age))
            premier, *reunis = depart.quoi
            if "taux_plein" in depart.quoi:
                assert not _minorees(saisies, requete, depart.age, droit), nom
            if premier == "taux_plein":
                assert _minorees(saisies, requete, depart.age - 1 / 12, droit), nom
            else:
                assert REGLES[premier](actuel, carriere) == pytest.approx(
                    depart.age, abs=1e-9), (nom, premier)
            for quoi in reunis:
                assert quoi == "taux_plein" or REGLES[quoi](
                    actuel, carriere) <= depart.age + 1e-9, (nom, quoi)


@pytest.mark.parametrize("droit", DROITS)
def test_chaque_depart_est_la_liquidation_que_l_echeancier_simule_de_sa_carriere(
        saisies, droit):
    """Chaque départ du pilote est ce que l'échéancier simule de la carrière
    que le portage bâtit à cet âge (:func:`_liquidation_de_l_echeancier`) : son
    mois, ses trimestres et ceux que le droit requiert, ce qui l'ouvre, et sa pension
    étage par étage, à un milliardième près, comme les témoins. Sous chaque
    état du droit ; et les droits contrefactuels ne datent pas comme celui qui
    s'applique le né en 1968, que les deux lois ont touché : sa première
    pension s'ouvre à soixante-quatre ans sous la loi de 2023 sans la
    suspension, à soixante-deux ans sous le droit au 31 août 2023
    (``tests/test_droits_contrefactuels.py``)."""
    ecarts: list[str] = []
    for nom, requete in REQUETES.items():
        for rang, depart in enumerate(_departs(nom, droit)):
            obtenu = {cle: valeur for cle, valeur in asdict(depart).items()
                      if cle not in ("quoi", "par_regime", "recopie")}
            _ecarts(obtenu, _liquidation_de_l_echeancier(saisies, requete, depart, droit),
                    f"{nom}[{rang}]", ecarts)
    assert not ecarts, f"{len(ecarts)} écarts :\n" + "\n".join(ecarts[:20])
    assert sum(len(_departs(nom, droit)) for nom in REQUETES) >= 15
    premier = _departs("trois_ages", droit)[0]
    assert premier.age == pytest.approx(
        {None: 63.75, "loi_2023_sans_suspension": 64.0, "au_31_aout_2023": 62.0}[droit])


def test_chaque_age_est_atteint_une_fois_dans_l_ordre_de_la_synthese():
    for droit in DROITS:
        for nom in REQUETES:
            departs = _departs(nom, droit)
            if not departs:
                continue
            reunis = [quoi for depart in departs for quoi in depart.quoi]
            assert tuple(reunis) == tuple(REGLES), (nom, droit)
            ages = [depart.age for depart in departs]
            assert ages == sorted(ages) and len(set(ages)) == len(ages), (nom, droit)


def test_les_ages_sont_ceux_que_le_droit_oppose(saisies):
    """Trois âges distincts : l'âge légal avec décote, le taux plein quand la
    durée est atteinte, soixante-sept ans ; chacun est l'âge que l'étape
    « ouvrir le droit » oppose à la carrière liquidée à cet âge."""
    requete = REQUETES["trois_ages"]
    actuel = saisies.simulateur(requete).scenario_actuel
    legal, plein, automatique = _departs("trois_ages")
    assert (legal.quoi, plein.quoi, automatique.quoi) == (
        ("legal",), ("taux_plein",), ("automatique",))

    def carriere(age):
        return saisies.carriere(_au_depart(requete, age))

    assert legal.age == pytest.approx(ouvrir.age_ouverture_droit(actuel, carriere(legal.age)))
    assert plein.age == pytest.approx(ouvrir.age_taux_plein_droit(actuel, carriere(plein.age)))
    assert automatique.age == pytest.approx(67.0)
    assert legal.trimestres < legal.trimestres_requis <= plein.trimestres
    assert legal.total < plein.total < automatique.total


def test_une_carriere_qui_ne_valide_plus_n_a_le_taux_plein_qu_a_l_age_d_annulation():
    """Née le 15 janvier 1966 et sans activité de 2026 à 2045, une carrière
    entrée en novembre 1983 a 42 × 4 + 2 = 170 trimestres — ses deux mois de
    1983 au salaire moyen valent plus de 400 heures de SMIC, non 600
    (R. 351-9) —, 169 entrée en décembre, des 172 de sa génération, qui
    ouvre son droit à 63 ans et 3 mois (L. 161-17-2 et L. 161-17-3, après la
    suspension de la loi n° 2025-1403, article 105), et n'en gagne plus : elle
    n'a le taux plein qu'à l'âge d'annulation de la décote, 67 ans pour les
    nés depuis 1955 (L. 351-8, 1°), où il est aussi automatique. Le pilote
    datait sa durée comme si elle validait encore quatre trimestres par an
    (``ageTauxPleinDroit``), et s'arrêtait au bout de ses passes
    (``PASSES_LIQUIDATION``) : il la disait au taux plein, décotée, à 65 ans
    et 3 mois, et à 66 ans et 3 mois (action 138, étape 14)."""
    requetes = [{"naissance": "1966-01-15", "debut": debut,
                 "interruptions": "2026:2045:sans_activite"} for debut in ("1983-11", "1983-12")]
    for departs, trimestres in zip(_departs_du_portage(requetes), (170, 169)):
        assert [(depart.quoi, depart.age, depart.trimestres, depart.trimestres_requis)
                for depart in departs] == [
            (("legal",), pytest.approx(63.25), trimestres, 172),
            (("taux_plein", "automatique"), pytest.approx(67.0), trimestres, 172)], trimestres


def _departs_dits(requetes: list[dict], droit: str | None = None) -> list[list[tuple]]:
    """Ce que le portage dit de chaque départ de chaque requête : ce qu'il
    réunit, son âge, ses trimestres, ceux que le droit requiert, ce qui
    l'ouvre."""
    return [[(depart.quoi, depart.age, depart.trimestres, depart.trimestres_requis,
              depart.motif_ouverture) for depart in departs]
            for departs in _departs_du_portage(requetes, droit)]


def test_une_carriere_qui_ne_valide_plus_part_a_l_age_ou_la_carriere_longue_l_ouvre():
    """Né le 15 janvier 1966, entré en janvier 1982, à seize ans, et sans
    activité de 2025 à 2045, un salarié a 43 × 4 = 172 trimestres cotisés à la
    fin de 2024, ceux de sa génération. Il en a validé cinq avant la fin de
    l'année de ses dix-huit ans, non de ses seize — 1982 n'en compte que
    quatre — : la carrière longue lui ouvre son départ à 60 ans, au taux plein
    (L. 351-1-1 et D. 351-1-1, version du 1er septembre 2023), avant l'âge
    légal de 63 ans et 3 mois. Elle date sa durée cotisée comme s'il cotisait
    encore quatre trimestres par an (``CarriereLongue.agePropose``) : à tout
    âge passé 2024, elle la disait atteinte à cet âge même, et la descente du
    pilote, partie des 64 ans que la saisie demande, s'arrêtait à l'âge légal.
    Sous le droit au 31 août 2023, qui ne leur en requiert que 169, les deux
    carrières entrées à la fin de 1983 du test précédent ont de même leur durée cotisée
    à 60 ans, que leur début avant vingt ans leur ouvre (D. 351-1-1, rédaction
    du décret du 2 juillet 2012) : la descente s'arrêtait à 61 ans et 3 mois,
    au bout de ses passes, et à 62 ans, l'âge légal (action 138, étape 14)."""
    salarie = {"naissance": "1966-01-15", "debut": "1982-01",
               "interruptions": "2025:2045:sans_activite"}
    assert _departs_dits([salarie]) == [[
        (("legal", "taux_plein"), pytest.approx(60.0), 172, 172, "carriere_longue"),
        (("automatique",), pytest.approx(67.0), 172, 172, "age_legal")]]
    requetes = [{"naissance": "1966-01-15", "debut": debut,
                 "interruptions": "2026:2045:sans_activite"} for debut in ("1983-11", "1983-12")]
    assert _departs_dits(requetes, "au_31_aout_2023") == [[
        (("legal", "taux_plein"), pytest.approx(60.0), trimestres, 169, "carriere_longue"),
        (("automatique",), pytest.approx(67.0), trimestres, 169, "age_legal")]
        for trimestres in (170, 169)]


def test_une_carriere_longue_arretee_avec_un_trimestre_de_trop_y_descend_aussi():
    """Née le 15 janvier 1968, entrée en décembre 1983, à quinze ans et onze
    mois, et sans activité depuis 2027, une salariée a validé cinq trimestres
    avant la fin de l'année de ses seize ans, un en 1983 — son mois de salaire
    vaut plus de 200 heures de SMIC, non 400 (R. 351-9) — et quatre en 1984 : la
    carrière longue lui ouvre son départ à 58 ans (D. 351-1-1, version du
    1er septembre 2023) dès qu'elle a les 172 trimestres cotisés de sa
    génération, à la fin de septembre 2026, avant ses 59 ans. Elle en a 173
    quand elle s'arrête : la descente ne gagnait qu'un trimestre par passe, et
    s'arrêtait au bout des siennes, à 63 ans. Une recherche qui ne retiendrait
    que les âges que le droit confirme s'y arrêterait encore : la carrière
    liquidée à 61 ans s'ouvre à 60 ans et 9 mois, non à 61 ans (action 138,
    étape 14)."""
    [[(quoi, age, trimestres, requis, motif), _]] = _departs_dits([{
        "naissance": "1968-01-15", "debut": "1983-12",
        "interruptions": "2027:2045:sans_activite"}])
    assert (quoi, trimestres, requis, motif) == (
        ("legal", "taux_plein"), 172, 172, "carriere_longue")
    assert 58.0 < age < 59.0


@pytest.mark.parametrize("requete, declarees, jusqu_au_bout", [
    ("trois_ages", "2028:2031:sans_activite", "2028:2045:sans_activite"),
    ("releve", "2026:2038:sans_activite", "2026:2045:sans_activite"),
    # Ce que le champ dit d'une année d'après le départ demandé garde le dernier mot.
    ("trois_ages", "2031:2031:chomage_indemnise, 2033:2045:sans_activite",
     "2031:2032:chomage_indemnise, 2033:2045:sans_activite"),
])
def test_qui_ne_travaille_pas_au_depart_demande_ne_reprend_pas_ensuite(
        requete, declarees, jusqu_au_bout):
    """Au départ demandé, la situation se prolonge jusqu'aux départs plus tardifs, comme celle d'une
    période sans emploi du formulaire ou de la dernière année d'un relevé : l'interruption déclarée
    jusque-là s'arrêtait à sa dernière année, et l'estimation remettait l'assuré au travail."""
    dits, attendus = _departs_du_portage([
        {**REQUETES[requete], "interruptions": plages} for plages in (declarees, jusqu_au_bout)])
    assert len(dits) > 1
    assert dits == attendus


@pytest.mark.parametrize("passage", ["2031-09", "2032-09"], ids=["avant", "apres"])
def test_un_metier_pris_apres_un_depart_n_en_est_pas(passage):
    """Partir à un âge, c'est ne pas avoir pris les métiers d'après. Salariée
    cadre à compter de septembre 2031, ou de 2032, avant ou après son âge légal,
    celle des trois âges garde ses trois départs, aux mêmes âges et avec les
    mêmes trimestres — passer cadre ne change ni le régime de base ni la durée
    validée —, et, à l'âge légal que le métier suit, la même pension. La saisie
    refusant un départ avant un métier, la recherche d'un départ plus précoce,
    puis l'âge légal lui-même, faisaient taire le bloc."""
    cadre = {**REQUETES["trois_ages"], "liquidation": "2035-05", "metier2_debut": passage,
             "metier2_statut": "salarie_prive_cadre"}
    departs, reference = _departs_du_portage([cadre, REQUETES["trois_ages"]])
    assert len(reference) == 3
    assert [(d.quoi, d.age, d.trimestres, d.trimestres_requis) for d in departs] == [
        (d.quoi, d.age, d.trimestres, d.trimestres_requis) for d in reference]
    assert (departs[0].total == pytest.approx(reference[0].total)) == (passage == "2032-09")


def test_la_carriere_longue_part_au_taux_plein_avant_l_age_legal():
    """Né en février 1966, entré à dix-huit ans : la carrière longue ouvre son
    premier départ, au taux plein, avant l'âge légal de sa génération, 63 ans
    et 3 mois (L. 161-17-2, après la suspension de la loi n° 2025-1403,
    article 105)."""
    premier, *_ = _departs("carriere_longue")
    assert premier.quoi == ("legal", "taux_plein")
    assert premier.motif_ouverture == "carriere_longue"
    assert premier.age < 63.25


def test_un_depart_anticipe_se_dit_par_ce_qui_l_ouvre(page):
    """La carrière longue et le handicap ouvrent le premier départ avant l'âge
    légal, au taux plein : la rangée le dit, et non « âge légal »."""
    for nom, mot in (("carriere_longue", "carrière longue"), ("handicap", "handicap")):
        premier, *_ = _departs(nom)
        assert premier.quoi == ("legal", "taux_plein"), nom
        assert premier.motif_ouverture == nom, nom
        assert f"{mot}, taux plein" in _bloc(page("/simuler", **REQUETES[nom])), nom


@pytest.mark.parametrize("nom", ["parti", "par_pension", "radiation"])
def test_sans_depart_a_choisir_le_bloc_se_tait(page, nom):
    """Qui est parti, qui saisit sa pension, ou dont la saisie date elle-même un
    départ : rien à chiffrer, et la page calcule comme avant, sans le bloc ni un
    refus."""
    assert _departs(nom) == ()
    corps = page("/simuler", **REQUETES[nom])
    assert '<h2 id="estimation-officielle"' not in corps
    assert 'id="resultats"' in corps


def test_les_etages_font_la_pension_du_scenario_1_sans_le_minimum_vieillesse(saisies):
    """Chaque départ est la liquidation que la saisie ferait à cette date : ses
    étages et le minimum vieillesse font la pension du scénario 1, régimes
    provisionnés compris, en euros constants."""
    for nom in ("trois_ages", "fonctionnaire", "mere", "petit_salaire"):
        for depart in _departs(nom):
            comparaison = saisies.simuler(_au_depart(REQUETES[nom], depart.age))
            actuel = comparaison.actuel
            attendu = ((actuel.pension_annuelle + actuel.pension_hors_repartition)
                       * comparaison.coefficient_euros_constants)
            assert depart.total + depart.minimum_vieillesse == pytest.approx(attendu), nom
    fonctionnaire = _departs("fonctionnaire")
    assert all(set(d.etages) == {"integre", "additionnel"} for d in fonctionnaire)
    assert all(d.etages["additionnel"] > 0 for d in fonctionnaire)


def test_l_estimation_recopiee_voyage_dans_l_adresse_et_n_entre_dans_aucun_calcul():
    recopie = {**REQUETES["trois_ages"], "estimation_legal": "2500",
               "estimation_automatique": "3300.5"}
    saisie = saisie_du_portage(recopie)
    assert (saisie.estimation_legal, saisie.estimation_taux_plein,
            saisie.estimation_automatique) == (2500.0, None, 3300.5)
    adresse = dict(pair.split("=", 1) for pair in saisie.requete().split("&"))
    assert {nom: adresse.get(nom) for nom in module("saisie").CHAMPS_ESTIMATION} == {
        "estimation_legal": "2500", "estimation_taux_plein": None,
        "estimation_automatique": "3300.5"}
    assert _departs_du_portage([recopie]) == [_departs("trois_ages")]
    for valeur in ("0", "0.5", "-12"):
        with pytest.raises(ErreurSite, match=refus_de_la_saisie("estimation officielle")):
            saisie_du_portage({**REQUETES["trois_ages"], "estimation_taux_plein": valeur})


def _nombres(cellule: str) -> int:
    texte = re.sub(r"<[^>]+>", "", html.unescape(cellule))
    chiffres = re.sub(r"[^\d\-−]", "", texte.split("(")[0]).replace("−", "-")
    return int(chiffres)


def _bloc(corps: str) -> str:
    debut = corps.index('<h2 id="estimation-officielle"')
    return corps[debut:corps.index("</table>", debut)]


def test_la_page_montre_le_brut_par_etage_le_net_puis_l_ecart(page):
    requete = {**REQUETES["trois_ages"], "estimation_legal": "2500",
               "estimation_automatique": "3300"}
    bloc = _bloc(page("/simuler", **requete))
    departs, = _departs_du_portage([requete])
    entetes = re.findall(r'<th class="[^"]*" scope="col">([^<]*)</th>', bloc)
    assert entetes == ["Départ", "Base", "Complémentaire", "Total brut", "Net avant impôt",
                       "Votre estimation", "Écart"]
    rangees = re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>(.*?)</tr>', bloc)
    assert len(rangees) == len(departs) == 3
    # Le net de chaque âge, à SA tranche : sous la présomption, son revenu
    # fiscal est fait de cette pension seule ; et 1 % de sa propre part
    # complémentaire aux deux derniers taux (action 138, étape 2).
    montants = montants_du_portage(requete, simuler=False)
    for (tete, cellules), depart, recopie in zip(rangees, departs, (2500, None, 3300)):
        valeurs = re.findall(r"<td[^>]*>(.*?)</td>", cellules)
        base, complementaire, total, net = (_nombres(v) for v in valeurs[:4])
        assert base + complementaire == total == round(depart.total / 12)
        assert 0 < depart.assiette_maladie < depart.total
        assert net == round(montants.net_d_un_depart(
            depart.total, depart.assiette_maladie, depart.minimum_vieillesse) / 12)
        assert 'form="simulateur"' in valeurs[4]
        assert f'name="estimation_{depart.quoi[0]}"' in valeurs[4]
        if recopie is None:
            assert valeurs[5] == "—"
        else:
            assert f'value="{recopie}"' in valeurs[4]
            assert _nombres(valeurs[5]) == round(depart.total / 12 - recopie)
    assert "avec décote" in rangees[0][0] and "taux plein automatique" in rangees[2][0]


def test_sans_estimation_recopiee_la_page_n_a_pas_de_colonne_d_ecart(page):
    corps = page("/simuler", **REQUETES["trois_ages"])
    assert "Écart" not in _bloc(corps)
    assert '<form class="carte" id="simulateur"' in corps
    assert '<h2 id="estimation-officielle"' not in page("/simuler", **REQUETES["parti"])


def test_chaque_depart_dit_ses_trimestres_comme_l_estimation_officielle(page):
    """« Mon estimation retraite » donne, à chaque âge, ses trimestres et son
    montant (registre, ``marel``, chantier 138.10) : chaque rangée dit la durée
    tous régimes du départ, enfants compris, et celle que sa génération
    requiert (L. 161-17-3). Le départ légal du né en mai 1968 entré à
    vingt-deux ans tombe sous la durée requise, d'où sa décote ; son taux plein
    vient au mois où la durée l'atteint (L. 351-1, R. 351-27) ; il la dépasse
    au taux plein automatique. La carrière longue part au taux plein, la durée
    atteinte ; la mère de trois enfants la dépasse dès l'âge légal."""
    for nom in ("trois_ages", "carriere_longue", "mere"):
        departs = _departs(nom)
        rangees = re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>',
                             _bloc(page("/simuler", **REQUETES[nom])))
        assert len(rangees) == len(departs) >= 2, nom
        for tete, depart in zip(rangees, departs):
            texte = re.sub(r"[ \xa0]", " ", html.unescape(re.sub(r"<[^>]+>", " ", tete)))
            assert (f"{depart.trimestres} trimestres pour {depart.trimestres_requis} requis"
                    in texte), (nom, texte)
    tot, plein, automatique = _departs("trois_ages")
    assert tot.trimestres < tot.trimestres_requis == 172
    assert plein.trimestres == plein.trimestres_requis
    assert automatique.trimestres > automatique.trimestres_requis
    longue, _ = _departs("carriere_longue")
    assert longue.motif_ouverture == "carriere_longue"
    assert longue.trimestres >= longue.trimestres_requis
    mere, _ = _departs("mere")
    assert mere.trimestres > mere.trimestres_requis


def _ages_de_depart(corps: str) -> str:
    debut = corps.index("Partir plus tôt ou plus tard")
    return corps[debut:corps.index("</details>", debut)]


def test_plusieurs_ages_de_depart_cote_a_cote(saisies, page):
    """Le dépliant « Partir plus tôt ou plus tard » (action 138, étape 10) :
    la carrière de la saisie liquidée chaque année, de l'âge d'ouverture au
    taux plein automatique, et ses pensions nettes sous les quatre systèmes,
    puis après impôt (étape 5), celles que le portage tire de
    ``balayageDeLEstimation`` (``contexte.js``), sous l'impôt d'une personne
    seule que la bulle dit ; rien pour qui n'a pas de départ à chiffrer. Le
    cycle de vie et le pilote de l'estimation n'ont qu'un exemplaire, le
    portage (action 161) : le premier et le dernier âge se confrontent à
    l'étape « ouvrir le droit », l'âge d'ouverture et celui du taux plein automatique que
    l'étape « ouvrir le droit » oppose à la carrière du pont liquidée à cet
    âge. La requête date la naissance au jour : aucune présomption n'y entre,
    et la saisie du portage se lit sans leur table."""
    requete = REQUETES["trois_ages"]
    saisie = module("saisie").Saisie.depuis_requete(requete, False, None)
    balayage = site().contexte.balayage_de_l_estimation(saisie)
    departs = [un.depart for un in balayage]
    actuel = saisies.simulateur(requete).scenario_actuel
    for quoi, age in (("legal", departs[0].age), ("automatique", departs[-1].age)):
        assert REGLES[quoi](actuel, saisies.carriere(_au_depart(requete, age))) == pytest.approx(
            age, abs=1e-9), quoi
    bloc = _ages_de_depart(page("/simuler", **REQUETES["trois_ages"]))
    tableau = bloc[:bloc.index("</table>")]
    rangees = re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>(.*?)</tr>', tableau)
    assert len(rangees) == len(departs) >= 2
    systemes = ("actuel", "notionnel_retroactif", "notionnel_retroactif_employeur",
                "notionnel_liberal")
    apres = bloc[bloc.index("La pension après impôt du premier mois"):]
    rangees_apres = re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>(.*?)</tr>',
                               apres[:apres.index("</table>")])
    assert len(rangees_apres) == len(departs)
    for (tete, cellules), (tete_apres, cellules_apres), un in zip(
            rangees, rangees_apres, balayage):
        depart = un.depart
        assert f"en {depart.annee}" in tete and f"en {depart.annee}" in tete_apres
        for lues, pensions in ((cellules, depart.pensions_nettes),
                               (cellules_apres, depart.pensions_apres_impot)):
            valeurs = [_nombres(v) for v in re.findall(r"<td[^>]*>(.*?)</td>", lues)]
            attendus = [round(un.comparaison.en_euros_constants(
                pensions[scenario], scenario) / 12) for scenario in systemes]
            assert valeurs == attendus
    assert any(depart.pensions_apres_impot["actuel"] < depart.pensions_nettes["actuel"]
               for depart in departs)
    assert "une personne seule, sans enfant à charge" in bloc
    # Le tableau des rendements est sorti du site (action 186, décision 127).
    assert bloc.count("<table") == 3 and "rendement" not in bloc
    assert "Partir plus tôt ou plus tard" not in page("/simuler", **REQUETES["parti"])


def _avec_ou_sans(corps: str) -> str:
    debut = corps.index("Avec ou sans la réforme de 2023")
    return corps[debut:corps.index("</details>", debut)]


def test_les_departs_sous_trois_etats_du_droit(page):
    """Le dépliant « Avec ou sans la réforme de 2023 » (action 138, étape 10) :
    au plus tôt et au taux plein, l'âge, le mois et le net du premier mois de
    la carrière saisie sous le droit qui s'applique, sous la loi de 2023 sans
    la suspension et sous le droit au 31 août 2023, avec l'écart au premier,
    et la durée requise : ceux que le portage date sous chaque droit, que
    l'étape « ouvrir le droit » confronte. Le né en mai 1968 part au plus tôt à 63 ans
    et 9 mois, 3 mois plus tard sans la suspension, 1 an et 9 mois plus tôt
    sans la réforme ; rien pour qui n'a pas de départ à chiffrer."""
    from retraite_notionnelle.calendrier import formater_age

    bloc = _avec_ou_sans(page("/simuler", **REQUETES["trois_ages"]))
    entetes = re.findall(r'<th class="[^"]*" scope="col">([^<]*)</th>', bloc)
    assert entetes == ["État du droit", "Au plus tôt", "Net au plus tôt", "Au taux plein",
                       "Net au taux plein", "Durée requise"]
    rangees = re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>(.*?)</tr>', bloc)
    assert len(rangees) == 3
    montants = montants_du_portage(REQUETES["trois_ages"], simuler=False)

    def net(depart) -> int:
        return round(montants.net_d_un_depart(
            depart.total, depart.assiette_maladie, depart.minimum_vieillesse) / 12)

    for (_, cellules), droit in zip(rangees, DROITS):
        departs = _departs("trois_ages", droit)
        tot = next(depart for depart in departs if "legal" in depart.quoi)
        plein = next(depart for depart in departs if "taux_plein" in depart.quoi)
        valeurs = re.findall(r"<td[^>]*>(.*?)</td>", cellules)
        assert valeurs[0].startswith(formater_age(tot.age)), droit
        assert valeurs[2].startswith(formater_age(plein.age)), droit
        assert [_nombres(valeurs[1]), _nombres(valeurs[3]), _nombres(valeurs[4])] == [
            net(tot), net(plein), tot.trimestres_requis], droit
    premiers = [re.findall(r"<td[^>]*>(.*?)</td>", cellules)[0] for _, cellules in rangees]
    assert premiers[0].startswith("63 ans et 9 mois")
    assert premiers[1].startswith("64 ans") and "3 mois plus tard" in premiers[1]
    assert premiers[2].startswith("62 ans") and "1 an et 9 mois plus tôt" in premiers[2]
    assert [html.unescape(tete) for tete, _ in rangees] == [
        "Le droit qui s'applique", "La loi de 2023, sans la suspension",
        "Le droit du 31 août 2023"]
    assert "Avec ou sans la réforme de 2023" not in page("/simuler", **REQUETES["parti"])


#: Des carrières qui mêlent des régimes dont les âges diffèrent : un agent de
#: conduite de la SNCF, entré à vingt-cinq ans, devenu libéral à quarante, ses
#: quinze ans de conduite faits (décret n° 2008-639, article 1er, I), né
#: en 1975, puis né en 1968 ; un militaire du rang devenu libéral à quarante ans.
#: Admis avant 2009, l'agent de conduite a trois mois de plus par an au-delà de la
#: troisième année (article 9, 1°) : trois ans, douze trimestres.
CONDUCTEUR = {"naissance": "1975-05-15", "statut": "agent_sncf_conduite", "debut": "2000-06",
              "metier2_debut": "2015-06", "metier2_statut": "profession_liberale",
              "liquidation": "2039-06"}
CONDUCTEUR_DE_1968 = {**CONDUCTEUR, "naissance": "1968-05-15", "debut": "1993-06",
                      "metier2_debut": "2008-06", "liquidation": "2032-06"}
MILITAIRE = {**CONDUCTEUR, "naissance": "1980-05-15", "statut": "militaire",
             "debut": "2002-06", "metier2_debut": "2020-06", "liquidation": "2044-06"}


def _par_regime(requete: dict) -> list[tuple]:
    """Chaque départ d'une carrière mixte : son âge, son mois, et ce que chaque
    régime y atteint."""
    departs, = _departs_du_portage([requete])
    return [(pytest.approx(depart.age), depart.date,
             [("+".join(un["regimes"]), *un["quoi"]) for un in depart.par_regime])
            for depart in departs]


def test_chaque_regime_d_une_carriere_mixte_a_ses_ages():
    """L'estimation donne « le montant de chacune des pensions » à l'âge légal,
    « à l'âge atteint à la date prévisible à laquelle la pension pourrait être
    liquidée, selon les régimes, au taux plein », puis à l'âge du 1° de
    L. 351-8 ; pour les régimes spéciaux, à leur âge d'ouverture, à l'âge
    « selon les régimes » sans coefficient d'abattement (code de la sécurité
    sociale, D. 161-2-1-7, 1° et 2°). Né en mai 1975, l'agent de conduite de la
    SNCF ouvre son droit à 52 ans et 9 mois, et sa décote s'annule à 57 ans
    (décrets n° 2008-639 et n° 2023-967, table ``sncf_conduite_2023``) ; la
    CNAVPL ouvre le sien à 64 ans (L. 643-3, I, et D. 161-2-1-9), donne le taux
    plein aux 172 trimestres de L. 161-17-3, et sans eux à 67 ans (L. 351-8,
    1°). Entré en juin 2000, il en a deux et un tiers cette année-là, puis quatre
    par an, et douze pour ses quinze ans de conduite : à la fin de 2039, 170 et un
    tiers, et les deux premiers de 2040 au 1er juillet, à 65 ans et 1 mois. Le plus
    précoce des deux régimes tenait lieu de tous : l'estimation s'arrêtait à 57 ans,
    avant que la pension de libéral ne s'ouvre."""
    assert _par_regime(CONDUCTEUR) == [
        (52.75, "2028-03", [("sncf", "legal")]),
        (57.0, "2032-06", [("sncf", "taux_plein", "automatique")]),
        (64.0, "2039-06", [("cnavpl", "legal")]),
        (65 + 1 / 12, "2040-07", [("cnavpl", "taux_plein")]),
        (67.0, "2042-06", [("cnavpl", "automatique")])]
    departs, = _departs_du_portage([CONDUCTEUR])
    assert [depart.par_regime[0]["trimestres_requis"] for depart in departs] == [
        170, 170, 172, 172, 172]
    assert [depart.trimestres for depart in departs] == [122, 139, 167, 172, 179]


def test_la_carriere_longue_ouvre_un_regime_sans_ouvrir_l_autre():
    """Le même agent de conduite, entré à vingt ans : ses six trimestres d'avant
    la fin de ses vingt et un ans en demandent cinq, et la carrière longue ouvre
    le droit à 63 ans à qui réunit la durée requise en trimestres cotisés
    (L. 351-1-1, D. 351-1-1, L. 643-3, II). Deux et un tiers en 1995, quatre par
    an ensuite : 170 et un tiers à la fin de 2037, 172 et un tiers au 1er juillet
    2038, à 63 ans et 1 mois. La SNCF, elle, ouvre à ses âges."""
    assert _par_regime({**CONDUCTEUR, "debut": "1995-06"}) == [
        (52.75, "2028-03", [("sncf", "legal")]),
        (57.0, "2032-06", [("sncf", "taux_plein", "automatique")]),
        (63 + 1 / 12, "2038-07", [("cnavpl", "legal", "taux_plein")]),
        (67.0, "2042-06", [("cnavpl", "automatique")])]
    departs, = _departs_du_portage([{**CONDUCTEUR, "debut": "1995-06"}])
    assert [depart.par_regime[0]["motif_ouverture"] for depart in departs] == [
        "age_legal", "age_legal", "carriere_longue", "age_legal"]


def test_un_regime_dont_les_ages_sont_passes_ne_tait_pas_les_autres():
    """L'agent de conduite né en mai 1968 a passé ses deux âges, 50 ans et
    8 mois et 55 ans et 8 mois (même table) ; le militaire du rang touche sa
    pension depuis qu'il a quitté l'armée à quarante ans, après dix-sept ans de
    services (L. 24, II, du code des pensions). Il leur reste ceux de la CNAVPL :
    63 ans et 9 mois pour le premier, 64 ans pour le second (L. 161-17-2 du code
    de la sécurité sociale, après la suspension de la loi n° 2025-1403), et
    67 ans. Le premier, entré en juin 1993, a 170 trimestres et un tiers à la fin
    de 2032, dont douze pour ses quinze ans de conduite, et les 172 requis au
    1er juillet 2033 ; le second les a déjà, avec la bonification du cinquième
    (L. 12, i). Le bloc restait vide."""
    assert _par_regime(CONDUCTEUR_DE_1968) == [
        (63.75, "2032-03", [("cnavpl", "legal")]),
        (65 + 1 / 12, "2033-07", [("cnavpl", "taux_plein")]),
        (67.0, "2035-06", [("cnavpl", "automatique")])]
    assert _par_regime(MILITAIRE) == [
        (64.0, "2044-06", [("cnavpl", "legal", "taux_plein")]),
        (67.0, "2047-06", [("cnavpl", "automatique")])]


@pytest.mark.parametrize("statut, age, mois", [
    ("agent_ieg", 61.0, "2027-04"),
    # Deux mois font un trimestre, dès quarante-cinq jours (code des pensions, R. 26).
    ("fonctionnaire_etat", 60 + 11 / 12, "2027-03")])
def test_un_taux_plein_passe_et_perdu_depuis_se_redonne_a_venir(page, statut, age, mois):
    """Née en mars 1966, entrée en janvier 1988, mère de trois enfants nés de 1990 à 1995, elle
    peut partir depuis ses quinze ans de services, à trente-six ans : le premier départ que la
    saisie accepte, à quarante ans, donnait en 2006 une pension entière. Elle ne l'est plus : la
    durée requise se lit désormais à l'année de ses soixante ans, 169 trimestres (statut national
    des IEG, annexe 3, article 45, VII ; loi n° 2010-1330, article 44, IV). Elle en a 157 à la fin
    de mars 2027, et douze de bonification pour ses enfants : le taux plein est au 1er avril. Le
    premier, passé, tenait lieu du second, que la page taisait. Les départs côte à côte, eux,
    partent toujours de cette année, où elle peut déjà partir."""
    mere = {"naissance": "1966-03-15", "sexe": "F", "statut": statut, "debut": "1988-01",
            "enfants": "3", "naissances": "1990-05, 1992-05, 1995-05",
            "services_actifs_ieg": "0", "liquidation": "2026-10"}
    departs, = _departs_du_portage([mere])
    assert [(depart.age, depart.date, depart.quoi) for depart in departs] == [
        (pytest.approx(age), mois, ("taux_plein",)), (67.0, "2033-04", ("automatique",))]
    assert departs[0].trimestres_requis == 169
    ages = _ages_de_depart(page("/simuler", **mere))
    rangees = _textes(re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>',
                                 ages[:ages.index("</table>")]))
    assert rangees[0].startswith("60 ans") and rangees[-1].startswith("67 ans")


def test_l_agent_sans_pension_de_son_regime_a_les_ages_du_regime_general():
    """Le même agent de conduite, parti en juin 2003 après treize ans : il en fallait quinze
    (SNCF, décret n° 2008-639, article 3). Ses années valent une pension de coordination, aux
    règles du régime général (code de la sécurité sociale, D. 173-2) ; ses âges et sa durée sont
    ceux de la CNAVPL, et aucun régime n'est à nommer."""
    departs, = _departs_du_portage([{**CONDUCTEUR_DE_1968, "debut": "1990-06",
                                     "metier2_debut": "2003-06"}])
    assert [(depart.quoi, pytest.approx(depart.age), depart.par_regime) for depart in departs] == [
        (("legal",), 63.75, None), (("taux_plein",), 65 + 1 / 12, None),
        (("automatique",), 67.0, None)]


def test_des_regimes_qui_ont_les_memes_ages_font_les_memes_departs():
    """Salarié du privé puis libéral : l'âge légal, la durée requise et l'âge
    du 1° de L. 351-8 sont les mêmes au régime général et à la CNAVPL
    (L. 643-3, I). Les départs sont ceux d'une carrière d'un seul régime, et
    aucun n'est à nommer."""
    departs, = _departs_du_portage([{
        **REQUETES["trois_ages"], "metier2_debut": "2010-01",
        "metier2_statut": "profession_liberale"}])
    assert [(depart.quoi, depart.age, depart.par_regime) for depart in departs] == [
        (depart.quoi, depart.age, None) for depart in _departs("trois_ages")]


def test_un_metier_repris_apres_l_age_d_un_regime_ne_le_cache_pas():
    """Le même agent de conduite, entré à vingt-deux ans, sans activité de 2013 à 2030, s'installe
    en janvier 2031, à 55 ans et 7 mois : à 52 ans et 9 mois, il n'a que sa pension
    de la SNCF, celle de qui ne s'installerait jamais. La saisie refusant un
    départ avant un métier, l'âge et la pension manquaient. Il a trop peu de
    trimestres pour avoir le taux plein de la CNAVPL avant 67 ans."""
    arrete = {**CONDUCTEUR, "debut": "1997-06", "metier2_debut": "2012-06",
              "interruptions": "2013:2030:sans_activite"}
    installe = {**arrete, "metier2_debut": "2031-01"}
    assert _par_regime(installe) == [
        (52.75, "2028-03", [("sncf", "legal")]),
        (57.0, "2032-06", [("sncf", "taux_plein", "automatique")]),
        (64.0, "2039-06", [("cnavpl", "legal")]),
        (67.0, "2042-06", [("cnavpl", "taux_plein", "automatique")])]
    seul = {nom: valeur for nom, valeur in arrete.items() if not nom.startswith("metier2")}
    (premier, *_), (attendu, *_) = _departs_du_portage([installe, seul])
    assert premier.total == pytest.approx(attendu.total)


@pytest.mark.parametrize("sortie, attendu", [
    # Vingt ans de services : les dix trimestres de plus y sont.
    ("2032-06", (42.0, "2032-06", [("fonction_publique_etat", "legal", "taux_plein")])),
    # Dix-neuf ans : il en manque deux.
    ("2031-06", (41.0, "2031-06", [("fonction_publique_etat", "legal")])),
])
def test_la_pension_militaire_a_venir_se_dit_a_la_sortie_de_l_armee(sortie, attendu):
    """La pension militaire de qui a dix-sept ans de services est servie dès
    qu'il quitte l'armée (L. 24, II, 2°, du code des pensions), entière dix
    trimestres plus tard (L. 14, II). Né en mai 1990, engagé en juin 2012, il
    s'installe en juin. L'estimation taisait cet âge, que la saisie refusait."""
    requete = {**MILITAIRE, "naissance": "1990-05-15", "debut": "2012-06",
               "metier2_debut": sortie, "liquidation": "2054-06"}
    assert _par_regime(requete) == [
        attendu,
        (64.0, "2054-06", [("cnavpl", "legal", "taux_plein")]),
        (67.0, "2057-06", [("cnavpl", "automatique")])]


def test_un_age_que_la_saisie_refuse_n_ote_que_lui():
    """Né en mai 1980, engagé à vingt ans et jamais parti, le militaire du rang
    a ses dix-sept ans de services à trente-sept ans (L. 24, II, 2°, du code des
    pensions) et sa pension entière dix trimestres plus tard (L. 14, II), l'un
    et l'autre avant quarante ans, le premier départ que la saisie accepte.
    Reste sa limite d'âge, cinquante-huit ans. L'âge refusé vidait tout le
    bloc."""
    militaire = {"naissance": "1980-05-15", "statut": "militaire", "debut": "2000-06"}
    assert [(depart.age, depart.date, depart.quoi) for depart in _departs_du_portage(
        [{**militaire, "liquidation": "2044-06"}])[0]] == [
            (58.0, "2038-06", ("automatique",))]


def test_la_pension_militaire_part_au_plus_tard_de_la_limite_d_age():
    """Le même déclare l'armée jusqu'à soixante ans, puis un emploi salarié :
    il en est radié à cinquante-huit ans, et sa pension part de là, entière, non
    de la fin déclarée de ses services (L. 4139-16 du code de la défense ;
    L. 24, II, 2°, et L. 14 bis, 4°, du code des pensions)."""
    assert _par_regime({
        "naissance": "1980-05-15", "statut": "militaire", "debut": "2000-06",
        "metier2_debut": "2040-06", "metier2_statut": "salarie_prive_non_cadre",
        "liquidation": "2047-06"}) == [
        (58.0, "2038-06", [("fonction_publique_etat", "legal", "taux_plein")]),
        (64.0, "2044-06", [("regime_general", "legal", "taux_plein")]),
        (67.0, "2047-06", [("regime_general", "automatique")])]


def test_le_militaire_n_a_pas_d_age_apres_sa_limite_d_age():
    """La limite d'âge met le militaire à la retraite, à cinquante-huit ans pour
    celui du rang (L. 4139-16 du code de la défense, au grade que présume la
    fiche ``limite_age_militaires``) : c'est le dernier des âges que l'estimation
    donne à un régime spécial (D. 161-2-1-7, 2°, du code de la sécurité
    sociale), et celui où sa décote s'annule (L. 14 bis, 4°, du code des
    pensions). Libéral, puis engagé en janvier 2015, il a dix-sept ans de
    services à la fin de 2031 (L. 24, II). Parti après cinquante-deux ans, il a
    la décote des civils (L. 14, II), que seules la limite d'âge ou la durée
    requise annulent. Ses services s'arrêtent là : deux trimestres en 2002, 48
    de 2003 à 2014, 92 de 2015 à 2037, quatre en 2038, que la carrière compte
    entière, et dix-neuf pour le cinquième de ses vingt-trois ans et demi
    d'armée (L. 12, i) n'en font que 165, et la CNAVPL attend 67 ans.
    L'estimation comptait des services jusqu'à 64 ans, et l'y disait au taux plein."""
    assert _par_regime({
        "naissance": "1980-05-15", "statut": "profession_liberale", "debut": "2002-06",
        "metier2_debut": "2015-01", "metier2_statut": "militaire",
        "liquidation": "2044-06"}) == [
        (51 + 7 / 12, "2032-01", [("fonction_publique_etat", "legal")]),
        (58.0, "2038-06", [("fonction_publique_etat", "taux_plein", "automatique")]),
        (64.0, "2044-06", [("cnavpl", "legal")]),
        (67.0, "2047-06", [("cnavpl", "taux_plein", "automatique")])]


def test_un_navigant_n_a_le_taux_plein_qu_a_ses_trente_annuites_ou_a_soixante_ans():
    """« La pension est dite à taux plein si l'affilié justifie […] d'au moins
    trente annuités », celles de la caisse seule, et chacune qui manque en
    retire 5 % (R. 6527-22 du code des transports) ; à soixante ans, « il n'est
    pas appliqué de décote » (R. 6527-23, L. 6521-4). Le salarié devenu navigant
    en janvier 2015 a ses vingt annuités, qui ouvrent le droit après cinquante
    ans (R. 6527-21), en janvier 2035, et n'en aura trente qu'en 2045 : à 54 ans
    et 7 mois, sa pension est de moitié, et l'estimation la disait au taux
    plein, sur les trimestres de tous ses régimes. Au régime général, 169 de ses
    172 trimestres à 64 ans, et les trois derniers à la fin de 2044."""
    navigant = "crpnpac+crpnpac_tranche_2"
    assert _par_regime({
        "naissance": "1980-05-15", "statut": "salarie_prive_non_cadre", "debut": "2002-06",
        "metier2_debut": "2015-01", "metier2_statut": "personnel_navigant",
        "liquidation": "2044-06"}) == [
        (54 + 7 / 12, "2035-01", [(navigant, "legal")]),
        (60.0, "2040-06", [(navigant, "taux_plein", "automatique")]),
        (64.0, "2044-06", [("regime_general", "legal")]),
        (64 + 7 / 12, "2045-01", [("regime_general", "taux_plein")]),
        (67.0, "2047-06", [("regime_general", "automatique")])]


def test_une_duree_de_services_ouvre_le_droit_le_mois_ou_elle_est_reunie():
    """L'agent hospitalier de la catégorie active part dès dix-sept ans de
    services actifs, après 59 ans (décret n° 2003-1306, article 25, I, 1°).
    Entré en janvier 2023, à 42 ans, il les a à la fin de 2039, et sa pension
    s'ouvre au 1er janvier 2040, à 59 ans et 7 mois ; sa décote s'annule à 62 ans
    (L. 14 bis, 2°, du code des pensions). Deux trimestres en 2002, quatre par
    an ensuite : les 172 de la CNAVPL sont réunis au 1er juillet 2045, à 65 ans
    et 1 mois. La recherche descendait d'un an en un an, et s'arrêtait à 60 ans."""
    assert _par_regime({
        "naissance": "1980-05-15", "statut": "profession_liberale", "debut": "2002-06",
        "metier2_debut": "2023-01",
        "metier2_statut": "fonctionnaire_territorial_hospitalier_actif",
        "liquidation": "2044-06"}) == [
        (59 + 7 / 12, "2040-01", [("cnracl", "legal")]),
        (62.0, "2042-06", [("cnracl", "taux_plein", "automatique")]),
        (64.0, "2044-06", [("cnavpl", "legal")]),
        (65 + 1 / 12, "2045-07", [("cnavpl", "taux_plein")]),
        (67.0, "2047-06", [("cnavpl", "automatique")])]


def test_l_age_cherche_mois_par_mois_ouvre_le_depart_qu_il_date():
    """Aide-soignant depuis ses quarante-six ans, l'ancien salarié né en mai 1964
    part à sa limite d'âge, soixante-deux ans (L. 24, I, 6°, du code des pensions).
    La recherche descend de mois en mois : au bout de douze soustractions elle
    datait 61,99999999999998, et le moteur disait non ouvert le départ qu'elle
    annonçait."""
    departs, = _departs_du_portage([{
        "naissance": "1964-05-15", "statut": "salarie_prive_non_cadre", "debut": "30",
        "metier2_debut": "46", "metier2_statut": "aide_soignant", "liquidation": "64"}])
    assert (departs[0].age, departs[0].date, departs[0].motif_ouverture) == (
        62.0, "2026-06", "age_legal")


def test_les_services_d_un_metier_pris_en_cours_d_annee_courent_de_son_mois():
    """Aide-soignant depuis juin 2018, l'ancien salarié né en mai 1975 a ses
    dix-sept ans de services actifs à la fin de mai 2035, et part à soixante ans
    (décret n° 2003-1306, article 25, I, 1°). L'année du changement va entière
    au métier qui en occupe le plus de mois : les services s'y comptaient depuis
    janvier 2018, et l'estimation, au mois près, le disait parti à 59 ans et
    7 mois."""
    premier, *_ = _par_regime({
        "naissance": "1975-05-15", "statut": "salarie_prive_non_cadre", "debut": "1997-06",
        "metier2_debut": "2018-06", "metier2_statut": "aide_soignant",
        "liquidation": "2039-06"})
    assert premier == (60.0, "2035-06", [("cnracl", "legal")])


def test_l_ancien_policier_a_l_age_anticipe_de_la_categorie_active():
    """Vingt-deux ans de police, puis le privé. « Les services super-actifs peuvent
    être comptabilisés comme services actifs » (L. 24, I, 1°, du code des
    pensions) : l'État ouvre sa pension à 59 ans, et annule sa décote à 62 (L. 14
    bis, 2°). Le régime général ouvre la sienne à 64 ans, et les 172 trimestres
    y sont le 1er juillet 2045 : deux en 2002, quatre par an ensuite, et les deux
    premiers de 2045. L'estimation lui disait 64 ans pour l'une et pour l'autre."""
    assert _par_regime({
        "naissance": "1980-05-15", "statut": "policier", "debut": "2002-06",
        "metier2_debut": "2024-06", "metier2_statut": "salarie_prive_non_cadre",
        "liquidation": "2044-06"}) == [
            (59.0, "2039-06", [("fonction_publique_etat", "legal")]),
            (62.0, "2042-06", [("fonction_publique_etat", "taux_plein", "automatique")]),
            (64.0, "2044-06", [("regime_general", "legal")]),
            (65 + 1 / 12, "2045-07", [("regime_general", "taux_plein")]),
            (67.0, "2047-06", [("regime_general", "automatique")])]


def test_l_ancien_militaire_fonctionnaire_de_l_etat_part_comme_un_civil():
    """Dix-huit ans d'armée, puis l'État : une pension unique, acquise au
    titre de l'emploi civil (L. 77 du code des pensions), à 64 ans (L. 24, I, 1°).
    Quarante-deux ans de services, 168 trimestres, et la bonification du
    cinquième (L. 12, i) passent les 172 requis. L'estimation la disait au taux
    plein à 58 ans, sur les services militaires."""
    departs, = _departs_du_portage([{**MILITAIRE, "metier2_statut": "fonctionnaire_etat"}])
    assert [(depart.age, depart.date, *depart.quoi) for depart in departs] == [
        (64.0, "2044-06", "legal", "taux_plein"), (67.0, "2047-06", "automatique")]


@pytest.mark.parametrize("statut, age, mois", [
    ("policier", 57.0, "2037-06"), ("icna", 59.0, "2039-06"),
    ("fonctionnaire_territorial_hospitalier_actif", 62.0, "2042-06")])
def test_la_limite_d_age_ouvre_un_age_au_taux_plein(statut, age, mois):
    """Embauché à cinquante ans, l'agent d'un emploi classé atteint sa limite
    d'âge avant ses dix-sept ans de services actifs : elle ouvre sa pension
    (L. 24, I, 6°, du code des pensions) et annule sa décote (L. 14 bis, 4° et
    6°). L'estimation lui disait 64 ans, puis 67."""
    premier, *suivants = _par_regime({
        "naissance": "1980-05-15", "statut": "salarie_prive_non_cadre", "debut": "2002-06",
        "metier2_debut": "2030-06", "metier2_statut": statut, "liquidation": "2044-06"})
    regime = "cnracl" if statut.startswith("fonctionnaire") else "fonction_publique_etat"
    assert premier == (age, mois, [(regime, "legal", "taux_plein", "automatique")])
    assert {code for _, _, regimes in suivants for code, *_ in regimes} == {"regime_general"}


@pytest.mark.parametrize("requete, attendus", [
    # L'officier part dès vingt-sept ans de services, et avant cinquante-deux
    # ans sa décote ne lui compte que les trimestres qui manquent à cette durée
    # augmentée de dix (L. 24, II, et L. 14, II, du code des pensions). Entré en
    # janvier 2002, il a les uns à la fin de 2028, les autres à celle de juin
    # 2031. La limite de son grade est présumée à cinquante-neuf ans.
    ({"naissance": "1980-05-15", "statut": "militaire_officier", "debut": "2002-01",
      "liquidation": "2039-06"},
     [(48 + 7 / 12, "2029-01", "legal"), (51 + 1 / 12, "2031-07", "taux_plein"),
      (59.0, "2039-06", "automatique")]),
    # L'exploitant cotise par année civile, selon sa situation au premier jour,
    # et pour l'année entière où il cesse (L. 731-10-1 du code rural) : installé
    # en juin 2002, il commence en 2003, et sa quarante-troisième année lui donne
    # les 172 trimestres requis dès qu'il l'entame : en exercice au 1er janvier
    # 2045, il part le 1er février.
    ({"naissance": "1980-05-15", "statut": "exploitant_agricole", "debut": "2002-06",
      "liquidation": "2044-06"},
     [(64.0, "2044-06", "legal"), (64 + 8 / 12, "2045-02", "taux_plein"),
      (67.0, "2047-06", "automatique")]),
    # Le marin part dès cinquante ans et vingt-cinq ans de services, mais « le
    # maximum des annuités liquidables » est de vingt-cinq avant cinquante-cinq
    # ans (R. 2 et R. 13 de son code) : ce n'est qu'à cet âge que toutes les
    # siennes comptent.
    ({"naissance": "1980-05-15", "statut": "marin", "debut": "2002-06",
      "liquidation": "2035-06"},
     [(50.0, "2030-06", "legal"), (55.0, "2035-06", "taux_plein", "automatique")]),
    # Le salarié d'une banque dont le régime est intégré au régime général : la
    # pension du régime général ne s'ouvre qu'à l'âge légal de sa génération,
    # 63 ans et 9 mois, non aux soixante ans de l'ancien régime. Quatre
    # trimestres en 1990, 168 à la fin de 2031, 172 un an plus tard.
    ({"naissance": "1968-05-15", "statut": "salarie_regime_professionnel_integre",
      "debut": "1990-06", "liquidation": "2032-06"},
     [(63.75, "2032-03", "legal"), (64 + 7 / 12, "2033-01", "taux_plein"),
      (67.0, "2035-06", "automatique")])],
    ids=["officier", "exploitant", "marin", "banque_integree"])
def test_le_taux_plein_est_la_premiere_pension_entiere(requete, attendus):
    """L'âge « au taux plein ou sans coefficient d'abattement » (D. 161-2-1-7,
    1°, b) se lit sur la pension qu'il donne, régime par régime et à ses propres
    règles de décote, non sur une durée tous régimes qui les ignore."""
    departs, = _departs_du_portage([requete])
    assert [(depart.age, depart.date, *depart.quoi) for depart in departs] == [
        (pytest.approx(age), date, *quoi) for age, date, *quoi in attendus]


def test_un_liberal_a_une_duree_requise(page):
    """La CNAVPL oppose « la durée d'assurance fixée en application du deuxième
    alinéa de l'article L. 351-1 » (L. 643-3, I), 172 trimestres pour la
    génération 1980 (L. 161-17-3) : une carrière sans régime en annuités
    disait « pour 0 requis », dans l'estimation comme dans la note des périodes
    hors de France."""
    liberal = {"naissance": "1980-05-15", "statut": "profession_liberale", "debut": "2005-01"}
    departs, = _departs_du_portage([liberal])
    assert {depart.trimestres_requis for depart in departs} == {172}
    corps = page("/simuler", **liberal, etranger1_pays="ES", etranger1_debut="2002-01",
                 etranger1_fin="2005-01")
    note = " ".join(corps[corps.index("Vos périodes hors de France comptent"):][:700].split())
    assert "trimestres en tout, pour 172 requis" in note


@pytest.mark.parametrize("regime, taux_plein, metiers", [
    # Un fonctionnaire de l'État, d'un seul régime : ses services au jour.
    ("fonction_publique_etat", 75.0, {"statut": "fonctionnaire_etat", "debut": "2002-06"}),
    # Un militaire devenu libéral, arrêté trois ans : sa bonification.
    ("cnavpl", None, {
        "statut": "militaire", "debut": "2002-06", "metier2_debut": "2020-06",
        "metier2_statut": "profession_liberale", "interruptions": "2021:2023:sans_activite"}),
    # Un agent de la SNCF devenu salarié : son régime est plein depuis longtemps.
    ("regime_general", 50.0, {
        "statut": "agent_sncf", "debut": "2002-12", "metier2_debut": "2020-06",
        "metier2_statut": "salarie_prive_non_cadre"})])
def test_le_taux_plein_d_un_regime_est_l_age_ou_sa_pension_est_entiere(
        saisies, regime, taux_plein, metiers):
    """À l'âge du taux plein d'un régime, la pension qu'il sert n'a pas de
    coefficient, et un mois plus tôt elle en a un, d'un seul trimestre
    manquant : 1,25 %. Le pilote lisait les trimestres bruts de la carrière,
    sans la bonification du militaire (L. 12, i, du code des pensions) ni les
    services comptés au jour (L. 14, I), et datait le taux plein après lui."""
    requete = {"naissance": "1980-05-15", "liquidation": "2044-06", **metiers}
    departs, = _departs_du_portage([requete])
    plein, = (depart for depart in departs if any(
        "taux_plein" in un["quoi"] and regime in un["regimes"]
        for un in depart.par_regime or [{"quoi": depart.quoi, "regimes": [regime]}]))
    assert 64.0 < plein.age < 67.0
    simulateur = saisies.simulateur(requete)

    def coefficient(age: float) -> float:
        pensions = simulateur.echeancier(
            saisies.carriere(_au_depart(requete, age))).au_depart.pensions_par_regime
        detail, = (pension.detail for pension in pensions if pension.regime == regime)
        return _coefficient(detail, taux_plein)

    # Le détail arrondit le taux au millième : 74,063 % pour 74,0625 %.
    assert coefficient(plein.age) == 1.0
    assert coefficient(plein.age - 1 / 12) == pytest.approx(0.9875, abs=1e-5)


def _textes(cellules: list[str]) -> list[str]:
    return [re.sub(r"[ \xa0\s]+", " ", html.unescape(re.sub(r"<[^>]+>", " ", cellule))).strip()
            for cellule in cellules]


def test_la_page_nomme_le_regime_de_chaque_age(page):
    """Chaque rangée d'une carrière mixte dit quel régime y atteint quoi, et la
    durée qu'il oppose ; la page prévient que le total compte aussi les
    pensions qui ne commencent que plus tard. Une estimation recopiée ne va
    qu'à une rangée : la première ouverture, le départ où toutes les pensions
    sont entières, le dernier âge. Rien n'est nommé quand les régimes ont les
    mêmes âges."""
    corps = page("/simuler", **CONDUCTEUR)
    bloc = _bloc(corps)
    rangees = re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>(.*?)</tr>', bloc)
    tetes = _textes([tete for tete, _ in rangees])
    assert [tete.split(", ", 1)[1] for tete in tetes] == [
        "SNCF : âge légal, avec décote, 122 trimestres pour 170 requis",
        "SNCF : taux plein automatique, 139 trimestres pour 170 requis",
        "Libéraux : âge légal, avec décote, 167 trimestres pour 172 requis",
        "Libéraux : taux plein, 172 trimestres pour 172 requis",
        "Libéraux : taux plein automatique, 179 trimestres pour 172 requis"]
    champs = re.findall(r'<input[^>]*name="(estimation_[^"]*)"', bloc)
    assert champs == ["estimation_legal", "estimation_taux_plein", "estimation_automatique"]
    assert ["<input" in cellules for _, cellules in rangees] == [True, False, False, True, True]
    assert "Vos régimes n'ont pas tous les mêmes âges" in _textes([corps])[0]
    seul = page("/simuler", **REQUETES["trois_ages"])
    assert "Vos régimes n'ont pas tous les mêmes âges" not in _textes([seul])[0]
    assert "SNCF" not in _bloc(seul)


def test_les_autres_tableaux_vont_jusqu_au_taux_plein_de_tous_les_regimes(page):
    """« Partir plus tôt ou plus tard » va de la première ouverture, 52 ans et
    9 mois, au dernier taux plein automatique, 67 ans ; « Avec ou sans la
    réforme de 2023 » lit au taux plein l'âge où toutes les pensions sont
    entières, comme le texte qui n'en demande qu'un : « la date à laquelle
    elles peuvent faire liquider au taux plein l'ensemble des pensions
    auxquelles elles peuvent prétendre » (décret n° 98-1024, article 3)."""
    corps = page("/simuler", **CONDUCTEUR)
    premier = _ages_de_depart(corps)
    rangees = _textes(re.findall(r'<tr><th[^>]*scope="row">(.*?)</th>',
                                 premier[:premier.index("</table>")]))
    assert rangees[0].startswith("52 ans et 9 mois") and rangees[-1].startswith("67 ans")
    reforme = _avec_ou_sans(corps)
    cellules = _textes(re.findall(r"<td[^>]*>(.*?)</td>", reforme))
    assert cellules[0].startswith("52 ans et 9 mois")
    assert cellules[2].startswith("65 ans et 1 mois") and cellules[4] == "172 trimestres"
    assert "au taux plein de toutes vos pensions" in " ".join(reforme.split())
    assert "de toutes vos pensions" not in _avec_ou_sans(page(
        "/simuler", **REQUETES["trois_ages"]))
