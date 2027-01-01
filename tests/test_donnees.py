"""Tests du socle de données : chargement, fiabilité, cohérence du catalogue."""

from __future__ import annotations

import csv
import math
import shutil

import pytest

from pathlib import Path

from retraite_notionnelle.castypes import CAS_TYPES
from retraite_notionnelle.config import RACINE_DONNEES
from retraite_notionnelle.donnees.chargement import (
    DonneeInsuffisante,
    Fiabilite,
    SerieAnnuelle,
    charger_serie_annuelle,
)
from retraite_notionnelle.donnees import forfaits_verses
from retraite_notionnelle.donnees.depenses import DepensesRetraite
from retraite_notionnelle.donnees.effectifs import EffectifsRetraites
from retraite_notionnelle.donnees.equilibre import ComptesRetraite
from retraite_notionnelle.donnees.population import (AGE_MINIMAL, ArriveesTardives,
                                                    Population, VARIANTES_DEMOGRAPHIQUES)
from retraite_notionnelle.donnees.macro import DonneesMacro
from retraite_notionnelle.donnees.mortalite import DonneesMortalite
from retraite_notionnelle.donnees.axes import en_vigueur_au_jour
from retraite_notionnelle.donnees.regimes import (
    BORNES_ASSIETTE,
    CatalogueRegimes,
    ContributionsEmployeurPubliques,
    PartRetraiteSeuleEtat,
    lire_fiche_de_regime,
)


@pytest.fixture(scope="module")
def macro() -> DonneesMacro:
    return DonneesMacro(RACINE_DONNEES)


@pytest.fixture(scope="module")
def catalogue() -> CatalogueRegimes:
    return CatalogueRegimes(RACINE_DONNEES)


@pytest.fixture(scope="module")
def mortalite() -> DonneesMortalite:
    return DonneesMortalite(RACINE_DONNEES, cache_disque=False)


@pytest.fixture(scope="module")
def quotients() -> dict[tuple[int, str, int], float]:
    """Table des quotients de mortalité observés, clé (année, sexe, âge)."""
    import csv

    chemin = RACINE_DONNEES / "reference" / "mortalite" / "quotients_periode.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = (l for l in flux if not l.lstrip().startswith("#"))
        return {
            (int(l["annee"]), l["sexe"], int(l["age"])): float(l["qx"])
            for l in csv.DictReader(lignes)
        }


@pytest.fixture(scope="module")
def esperances() -> dict[tuple[int, str, str], float]:
    """Fichier des espérances de vie relu tel quel, clé (année, sexe, mesure)."""
    import csv

    chemin = RACINE_DONNEES / "reference" / "mortalite" / "esperances_vie.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = (l for l in flux if not l.lstrip().startswith("#"))
        return {
            (int(l["annee"]), l["sexe"], l["mesure"]): float(l["valeur"])
            for l in csv.DictReader(lignes)
        }


# -- séries macro ------------------------------------------------------------


def test_series_macro_couvrent_toute_la_periode(macro):
    for serie in (macro.inflation, macro.salaire_moyen, macro.productivite,
                  macro.masse_salariale):
        assert serie.premiere_annee <= 1941, f"{serie.nom} commence trop tard"
        assert serie.derniere_annee >= 2070, f"{serie.nom} ne va pas assez loin"


def test_annees_projetees_sont_de_fiabilite_minimale(macro):
    """Une projection ne doit jamais se faire passer pour une observation."""
    assert macro.inflation.fiabilite(2050) == Fiabilite.ESTIMEE
    assert macro.inflation.fiabilite(2000) > Fiabilite.ESTIMEE


def test_projection_applique_le_scenario_choisi():
    """Les trois taux du COR : 0,4 % et 1,0 % en variante, 0,7 % en référence."""
    reference = DonneesMacro(RACINE_DONNEES, scenario_projection="cor_reference")
    haute = DonneesMacro(RACINE_DONNEES, scenario_projection="cor_productivite_haute")
    basse = DonneesMacro(RACINE_DONNEES, scenario_projection="cor_productivite_basse")
    assert reference.productivite(2050) == pytest.approx(0.007)
    assert haute.productivite(2050) == pytest.approx(0.010)
    assert basse.productivite(2050) == pytest.approx(0.004)


def test_la_trajectoire_d_emploi_du_cor_compose_les_assiettes():
    """L'emploi n'entre que dans la masse salariale et le PIB, par composition.

    Sous ``constant`` la masse salariale projetée est le salaire moyen du
    scénario ; sous ``cor_2026`` elle en est le composé avec la croissance de
    l'emploi lue dans ``emploi_projete.csv`` — positive jusque vers 2040,
    négative ensuite, nulle au-delà de 2070 où le COR s'arrête. Le salaire
    moyen, l'inflation et la productivité ne bougent pas : le système 1, qui
    ne lit qu'eux, ne peut pas voir la trajectoire.
    """
    cor = DonneesMacro(RACINE_DONNEES, scenario_projection="cor_reference",
                       trajectoire_emploi="cor_2026")
    constant = DonneesMacro(RACINE_DONNEES, scenario_projection="cor_reference",
                            trajectoire_emploi="constant")
    assert constant.masse_salariale(2040) == pytest.approx(0.0245)
    assert constant.emploi(2040) == 0.0
    assert cor.emploi(2033) > 0.0 > cor.emploi(2050)
    assert cor.emploi(2071) == 0.0
    assert cor.masse_salariale(2040) == pytest.approx(
        1.0245 * (1 + cor.emploi(2040)) - 1)
    # Le TCAM de PIB en volume 2045–2070 inclut déjà la variation d'emploi.
    emploi_moyen = math.prod(1 + cor.emploi(a) for a in range(2046, 2071)) ** (1 / 25)
    assert cor.pib_nominal(2050) == pytest.approx(
        1.0028638 * 1.0175 * (1 + cor.emploi(2050)) / emploi_moyen - 1)
    assert cor.masse_salariale(2100) == pytest.approx(0.0245)
    for annee in (2030, 2050, 2080):
        assert cor.salaire_moyen(annee) == constant.salaire_moyen(annee)
        assert cor.inflation(annee) == constant.inflation(annee)
        assert cor.productivite(annee) == constant.productivite(annee)
    # Le recoupement sur le rapport lui-même : 30,6 millions de cotisants en
    # 2025, 28,9 en 2070, soit −5,6 % ; la série dérivée donne −6,0 %.
    cumul = 1.0
    for annee in range(2026, 2071):
        cumul *= 1 + cor.emploi(annee)
    assert cumul == pytest.approx(0.94, abs=0.01)
    assert max(cor.emploi(a) for a in range(2026, 2071)) < 0.01


def test_la_trajectoire_d_emploi_par_defaut_est_celle_du_cor(macro):
    """Le défaut du fichier est lu, et il est nommé dans les hypothèses."""
    assert macro.trajectoire["code"] == "cor_2026"
    assert macro.emploi(2035) > 0.0


def test_trajectoire_d_emploi_inconnue_est_rejetee():
    with pytest.raises(KeyError):
        DonneesMacro(RACINE_DONNEES, trajectoire_emploi="inexistante").masse_salariale(2050)


def test_derniere_annee_observee_coincide_avec_la_declaration(macro):
    """La déclaration du fichier d'hypothèses doit dire vrai.

    ``annee_derniere_observation`` est écrite à la main dans
    ``hypotheses_projection.yaml`` ; la page de résultats s'en sert pour dire au
    lecteur à partir de quelle année son chiffre repose sur un scénario. Une
    déclaration que rien ne contrôle finit par mentir — le jour où une série
    gagne une année observée sans que le fichier suive.
    """
    assert macro.derniere_annee_observee == macro.annee_derniere_observation_declaree


def test_scenario_de_projection_inconnu_est_rejete():
    with pytest.raises(KeyError):
        DonneesMacro(RACINE_DONNEES, scenario_projection="inexistant").productivite(2050)


# Le jeu d'hypothèses de l'OCDE, que la convention de l'OCDE des indicateurs de
# cycle de vie projette (``moteur/js/cycle-de-vie.js``) : ses deux tests
# viennent de ``tests/test_cycle_de_vie.py``, au retrait de son module Python
# (action 161).


def test_le_jeu_de_l_ocde_se_nomme_comme_un_scenario_de_projection():
    """Prix +2 %, salaires réels +1,25 % : 3,275 % de salaire nominal, le
    produit que l'OCDE écrit, et non la somme des scénarios du COR."""
    macro = DonneesMacro(RACINE_DONNEES, scenario_projection="ocde_2025")
    assert macro.inflation(2050) == pytest.approx(0.02)
    assert macro.salaire_moyen(2050) == pytest.approx(0.03275)
    assert macro.inflation(2020) == DonneesMacro(RACINE_DONNEES).inflation(2020)


def test_un_scenario_inconnu_reste_refuse():
    with pytest.raises(KeyError, match="ocde_2025"):
        DonneesMacro(RACINE_DONNEES, scenario_projection="inexistant").inflation(2050)


def test_coefficient_prix_est_reversible(macro):
    aller = macro.coefficient_prix(1975, 2020)
    retour = macro.coefficient_prix(2020, 1975)
    assert aller * retour == pytest.approx(1.0)
    assert aller > 1.0


def test_le_minimum_garanti_servi_est_sous_sa_projection(macro):
    """Ce que la revalorisation par décision a coûté au minimum garanti.

    `limites.md` en tire une règle qui vaut pour les trois minima : le montant
    SERVI prime sur la projection. La loi ne fixe pas ces montants chaque
    année, elle les revalorise « comme les pensions » — une décision annuelle,
    gelée en 2014 et sous-indexée plusieurs fois depuis. Projeter sur les prix
    l'ancre certifiée de 2004 donne donc, pour 2024, un montant que l'État n'a
    pas payé, et l'écart est ce que la prose annonce. Il est tenu ici parce
    qu'aucune sonde de `verifier_prose.py` ne chaîne vingt années d'indice.
    """
    chemin = (RACINE_DONNEES / "reference" / "legislation"
              / "minimum_garanti_montants.csv")
    with chemin.open(encoding="utf-8") as flux:
        lignes = (ligne for ligne in flux if not ligne.lstrip().startswith("#"))
        montants = {int(l["annee"]): float(l["valeur"])
                    for l in csv.DictReader(lignes)}
    projete = montants[2004] * macro.coefficient_prix(2004, 2024)
    ecart = (projete / montants[2024] - 1) * 100
    assert round(ecart, 1) == 4.6, (
        f"l'écart du minimum garanti de 2024 vaut {ecart:.1f} % et non 4,6 : "
        "corriger la phrase de docs/limites.md que cette valeur tient")


def test_plafond_croit_apres_la_derniere_valeur_publiee(macro):
    assert macro.plafond_securite_sociale(2040) > macro.plafond_securite_sociale(2026)


def test_serie_refuse_une_fiabilite_insuffisante(macro):
    with pytest.raises(DonneeInsuffisante):
        macro.inflation(1941, fiabilite_minimale=Fiabilite.HAUTE)


# -- certification des séries ------------------------------------------------


def test_series_macro_certifiees_depuis_1950(macro):
    """Ce que les sources automatisables couvrent doit être au niveau certifiee.

    1950 est la première année où l'indice des prix, les comptes nationaux et
    l'emploi sont tous trois publiés en série continue par l'INSEE.
    """
    for serie in (macro.inflation, macro.salaire_moyen, macro.productivite,
                  macro.masse_salariale):
        assert all(serie.brut(annee).fiabilite == Fiabilite.CERTIFIEE
                   for annee in range(1950, 2026)), serie.nom


def test_ce_qui_precede_1950_reste_annonce_comme_estime(macro):
    """Aucune source n'existe pour l'avant-guerre : le dire, plutôt que l'oublier."""
    for serie in (macro.inflation, macro.salaire_moyen, macro.productivite,
                  macro.masse_salariale):
        assert serie.fiabilite(1935) == Fiabilite.ESTIMEE, serie.nom


def test_plafond_certifie_sur_la_periode_publiee_par_l_insee(macro):
    assert macro.plafond_securite_sociale.fiabilite(2010) == Fiabilite.CERTIFIEE


def test_plafond_ancien_vient_d_une_transcription_pas_du_producteur(macro):
    """Les années d'avant 2002 dont le décret n'a pas été lu valent « haute ».

    Elles viennent d'OpenFisca-France, transcription du Journal officiel :
    publiée, sourcée, reprise automatiquement — mais pas de la main du
    producteur : 1962 et avant, dont le décret ne nomme pas l'année qu'il
    commande ; 1982-1983 et 1989, dont le texte n'écrit pas le montant ;
    1985-1986, sans notice ; 1994-1995, dont le tableau est resté en image.
    """
    for annee in (1945, 1960, 1962, 1985, 1989, 1994):
        assert macro.plafond_securite_sociale.fiabilite(annee) == Fiabilite.HAUTE, annee


def test_plafond_ancien_certifie_la_ou_le_decret_a_ete_lu(macro):
    """Trente et une années d'avant 2002 sont lues dans le Journal officiel.

    Le plafond n'est pas une statistique mais un décret : la base JORF de la
    DILA en est le producteur, là où l'INSEE ne commence qu'en 2002. La chaîne
    y est complète depuis 1963 — avant 1982 le titre du décret porte à lui seul
    l'année et le montant annuel.
    """
    for annee in (1963, 1969, 1981, 1984, 1987, 1988, 1990, 1993, 1996, 2001):
        assert macro.plafond_securite_sociale.fiabilite(annee) == Fiabilite.CERTIFIEE, annee


def test_plafond_est_strictement_croissant(macro):
    """Un plafond qui recule trahirait une conversion de francs manquée."""
    serie = macro.plafond_securite_sociale
    annees = [a for a in serie.annees() if a <= 2026]
    for precedente, courante in zip(annees, annees[1:]):
        assert serie(courante) >= serie(precedente), courante


def test_esperances_de_vie_annuelles_sans_interpolation(esperances):
    """Une valeur observée par année : le chargeur n'a plus rien à interpoler."""
    for sexe in ("H", "F"):
        annees = {a for (a, s, m) in esperances if s == sexe and m == "e60"}
        assert set(range(1946, 2026)) <= annees


def test_esperance_a_65_ans_certifiee_depuis_1960(mortalite):
    """L'INSEE ne publie pas e65 : la certification s'arrête où l'OCDE commence."""
    assert mortalite.loi(2010, "H").fiabilite == Fiabilite.CERTIFIEE
    assert mortalite.loi(1960, "H").fiabilite == Fiabilite.CERTIFIEE
    assert mortalite.loi(1950, "H").fiabilite < Fiabilite.CERTIFIEE


def test_le_modele_utilise_les_tables_de_mortalite_observees(mortalite):
    assert mortalite.utilise_tables_reelles


def test_les_quotients_observes_priment_sur_la_calibration(mortalite, quotients):
    """Là où une table existe, c'est elle qui sort — pas la loi paramétrique."""
    assert mortalite.survie_annuelle(70, 2015, "H") == pytest.approx(
        1 - quotients[(2015, "H", 70)]
    )
    # Au-delà du dernier âge publié, la loi paramétrique reprend la main sans
    # rupture : la survie doit rester dans une plage plausible.
    assert 0.5 < mortalite.survie_annuelle(96, 2015, "H") < 0.95


def _esperance_de_la_table_lue(mortalite, age, annee, sexe):
    """Espérance du moment reconstituée par le SEUL chemin que le moteur emprunte.

    ``survie_annuelle`` est le point de passage obligé : quotients observés là
    où ils existent, loi paramétrique ailleurs. Passer par lui, et non par
    ``esperance_residuelle(..., generation=False)``, est ce qui rend le contrôle
    ci-dessous réel — cette branche-là n'a longtemps consulté aucun quotient,
    si bien qu'elle comparait la calibration à sa propre cible et ne pouvait pas
    échouer.
    """
    probabilites, courante, courant = [1.0], 1.0, age
    while courant < 120 and courante > 1e-10:
        courante *= mortalite.survie_annuelle(courant, annee, sexe)
        probabilites.append(courante)
        courant += 1
    return sum(0.5 * (probabilites[t] + probabilites[t + 1])
               for t in range(len(probabilites) - 1))


def test_les_tables_observees_reproduisent_les_esperances_publiees(mortalite, esperances):
    """Deux sources indépendantes doivent décrire la même mortalité.

    Les quotients viennent d'Eurostat et de l'INED, les espérances de l'INSEE et
    de l'OCDE. La table que le moteur LIT — quotients observés puis queue
    paramétrique — doit retomber sur l'espérance publiée, faute de quoi le
    diviseur de conversion ne décrit pas la longévité que le pays mesure.

    Le raccord au-dessus du dernier âge publié a longtemps fait déborder cette
    table de 2,5 ans : les millésimes 1998-2013 s'arrêtent à 84 ans, et la loi
    prenait le relais avec une queue calibrée sur elle-même — 11,3 ans
    d'espérance résiduelle à 85 ans pour une femme en 2010, là où la cible en
    implique 7,5.

    La loi se recalait ensuite sur cette espérance même, et le contrôle ne
    pouvait guère échouer après 1986. Depuis le 18 octobre 2026, la table va
    jusqu'à 98 ans, la loi s'y raccorde au dernier quotient, et rien n'y vise
    plus l'espérance de l'INSEE : la table la rend à 0,12 an près chaque année
    de 1986 à 2024. L'INSEE arrondit au dixième, et ses valeurs les plus
    récentes précèdent la révision des données : pour 2022, Eurostat publie
    23,0 et 27,3 ans, la table en rend 22,99 et 27,28, l'INSEE en écrit 23,1
    et 27,4.
    """
    for annee in range(1986, 2025):
        for sexe in ("H", "F"):
            recalculee = _esperance_de_la_table_lue(mortalite, 60, annee, sexe)
            assert recalculee == pytest.approx(
                esperances[(annee, sexe, "e60")], abs=0.15
            ), (annee, sexe)


def test_une_annee_non_mesuree_ne_se_dit_pas_certifiee():
    """Un TROU dans une enquête n'est pas une année sans changement.

    La DREES dénombre les retraités caisse par caisse, chaque année, et ne
    publie pas la coordination RATP en 2022 : 2020, 2021, 2023, 2024, et rien
    entre les deux. Reconduire 2021 est une estimation raisonnable — c'est ce
    que le dépôt fait, et la valeur ne change pas. La dire ``certifiee`` serait
    autre chose : ce niveau veut dire « recontrôlée contre le fichier de
    l'institution qui la produit », et il n'y a pas de fichier.

    C'est pourquoi les séries d'ENQUÊTE se chargent en ``ponctuelle`` et non en
    escalier. La distinction tient à ce qu'une année absente veut dire : rien
    n'a changé pour un barème, rien n'a été mesuré pour une enquête. Elle n'est
    pas décorative, la fiabilité se propageant jusqu'au résultat affiché.
    """
    effectifs = EffectifsRetraites(RACINE_DONNEES)
    # Les années publiées gardent leur niveau, y compris de part et d'autre.
    assert effectifs.fiabilite("ratp_coordination", 2021) == Fiabilite.CERTIFIEE
    assert effectifs.fiabilite("ratp_coordination", 2023) == Fiabilite.CERTIFIEE
    # Le trou, lui, se déclare — et la valeur reconduite ne bouge pas.
    assert effectifs.fiabilite("ratp_coordination", 2022) == Fiabilite.ESTIMEE
    assert effectifs.effectif("ratp_coordination", 2022) == effectifs.effectif(
        "ratp_coordination", 2021)
    # Une caisse sans trou n'est pas touchée : le mode ne dégrade que ce qui
    # n'a pas été publié.
    assert effectifs.fiabilite("cnav", 2022) == Fiabilite.CERTIFIEE

    # Et un BARÈME garde son niveau entre deux changements : la loi de 2016 est
    # celle de 2015, et c'est la loi qui le dit, pas une interpolation. La
    # série de l'ASPA n'a plus de trou depuis le 3 novembre 2026 (action 178,
    # étape 5) : le maximum de pension des cultes, dont la table saute 1998.
    minimum = charger_serie_annuelle(
        RACINE_DONNEES / "reference" / "legislation" / "cultes_maximum_pension.csv",
        "valeur", nom="cultes_maximum_pension")
    annees = list(minimum.annees())
    trou = next(a + 1 for a, b in zip(annees, annees[1:]) if b - a > 1)
    assert minimum.fiabilite(trou) == minimum.fiabilite(trou - 1)


def test_le_paquet_et_le_modele_lisent_les_series_de_la_meme_facon():
    """Une série déclarée deux fois doit l'être deux fois pareil.

    Treize séries sont chargées DEUX FOIS : une fois par le modèle, une fois
    par ``construire_donnees.py`` pour le paquet du navigateur. Le paquet porte
    l'interpolation de chacune, et le portage JavaScript l'applique telle
    quelle. Deux déclarations qui ne s'accorderaient pas feraient dire deux
    choses aux deux portages sur une année absente.

    AUCUN TÉMOIN NE LE VERRAIT. Les témoins comparent le HTML des pages, et le
    site n'affiche aucune des années absentes en question : la divergence
    resterait invisible jusqu'à ce que quelqu'un lise une de ces années-là.
    D'où ce test, qui apparie les séries par leurs VALEURS — un nom peut
    différer d'un côté à l'autre, une série d'années et de valeurs identiques
    ne trompe pas.
    """
    import json

    # Le paquet VERSIONNÉ, et non un paquet reconstruit : le reconstruire
    # coûterait trente secondes, et `test_le_paquet_est_a_jour` garantit déjà
    # qu'il reflète le dépôt.
    paquet = json.loads(
        (Path(__file__).resolve().parents[1] / "moteur" / "donnees.json")
        .read_text(encoding="utf-8"))
    du_paquet: dict[tuple, set[str]] = {}
    for groupe in ("series", "depenses", "comptes_retraite"):
        for entree in paquet.get(groupe, {}).values():
            if not isinstance(entree, dict) or "interpolation" not in entree:
                continue
            cle = (tuple(entree["annees"]), tuple(entree["valeurs"]))
            du_paquet.setdefault(cle, set()).add(entree["interpolation"])

    racine = RACINE_DONNEES
    objets = [DepensesRetraite(racine), ComptesRetraite(racine),
              Population(racine), EffectifsRetraites(racine)]
    vues = 0
    for objet in objets:
        candidates = []
        for valeur in vars(objet).values():
            if isinstance(valeur, SerieAnnuelle):
                candidates.append(valeur)
            elif isinstance(valeur, dict):
                candidates.extend(v for v in valeur.values()
                                  if isinstance(v, SerieAnnuelle))
        for serie in candidates:
            annees = tuple(serie.annees())
            cle = (annees, tuple(serie.brut(a).valeur for a in annees))
            modes = du_paquet.get(cle)
            if not modes:
                continue
            vues += 1
            assert modes == {serie.interpolation}, (
                f"{serie.nom} : le modèle lit en {serie.interpolation!r}, "
                f"le paquet en {sorted(modes)}")
    # Le test ne vaut que s'il apparie vraiment : une refonte des noms ou des
    # groupes du paquet le viderait sans rien casser.
    assert vues >= 8, f"seulement {vues} séries appariées"


def test_journal_de_certification_decrit_les_series_certifiees():
    """La trace de certification doit rester en phase avec les fichiers.

    ``data/brut/`` n'est pas versionné : ce journal est la seule pièce qui
    permette, sur un dépôt fraîchement cloné, de savoir d'où viennent les
    valeurs marquées ``certifiee`` et combien elles sont.
    """
    import collections
    import csv
    import json

    journal = json.loads(
        (RACINE_DONNEES / "derive" / "certification.json").read_text(encoding="utf-8")
    )
    fichiers = {
        "inflation": "macro/ipc_annuel.csv",
        "salaire_moyen": "macro/salaire_moyen.csv",
        # Le même salaire moyen en niveau, d'où se cumulent les croissances,
        # et le salaire minimum annuel du cas type au SMIC (action 147, étape 16).
        "salaire_moyen_niveau": "macro/salaire_moyen_niveau.csv",
        "smic_annuel": "macro/smic_annuel.csv",
        "masse_salariale": "macro/masse_salariale.csv",
        "pib_nominal": "macro/pib_nominal.csv",
        "pib_courant": "macro/pib_courant.csv",
        "dette_publique": "macro/dette_publique.csv",
        "population_par_age": "macro/population_par_age.csv",
        "population_par_age_projetee": "macro/population_par_age.csv",
        "population_active": "macro/population_active.csv",
        "population_active_projetee": "macro/population_active.csv",
        # Les mêmes, sous les hypothèses d'espérance de vie basse et haute
        # (action 138, étape 7).
        "population_par_age_variantes": "macro/population_par_age_variantes.csv",
        "population_active_variantes": "macro/population_active_variantes.csv",
        "arrivees_tardives_variantes": "macro/arrivees_tardives_variantes.csv",
        # Les arrivées tardives, tirées du même classeur que la pyramide :
        # une reconstitution, au niveau `estimee` (action 147, étape 11).
        "arrivees_tardives": "macro/arrivees_tardives.csv",
        "depenses_retraite": "macro/depenses_retraite.csv",
        "depenses_retraite_regimes": "macro/depenses_retraite_regimes.csv",
        # Les deux moitiés du compte du système de retraite, observées puis
        # projetées : un même fichier, deux niveaux, comme la pyramide des âges.
        "comptes_retraite": "macro/comptes_retraite.csv",
        "comptes_retraite_projetes": "macro/comptes_retraite.csv",
        "comptes_retraite_variantes": "macro/comptes_retraite_variantes.csv",
        "structure_ressources_retraite": "macro/structure_ressources_retraite.csv",
        # Le taux de prélèvement du COR : observé et projeté dans le même
        # fichier, comme les deux colonnes du compte.
        "taux_prelevement_retraite": "macro/taux_prelevement_retraite.csv",
        "taux_prelevement_retraite_projete": "macro/taux_prelevement_retraite.csv",
        # Les mêmes ressources sous l'autre convention du COR : un fichier à
        # elles, et tout entier projeté.
        "ressources_eec_retraite": "macro/ressources_eec_retraite.csv",
        # Ce qui fait la dépense chez le COR, et ses taux de croissance par
        # sous-période : observés et projetés, chacun dans son fichier.
        "decomposition_depense_retraite": "macro/decomposition_depense_retraite.csv",
        "decomposition_depense_retraite_projetee":
            "macro/decomposition_depense_retraite.csv",
        "croissance_depense_retraite": "macro/croissance_depense_retraite.csv",
        "croissance_depense_retraite_projetee": "macro/croissance_depense_retraite.csv",
        # La durée d'assurance par génération : l'EIR de 2020, puis TRAJECTOiRE
        # (action 147, étape 14).
        "duree_assurance_generations": "macro/duree_assurance_generations.csv",
        "duree_assurance_generations_projetee": "macro/duree_assurance_generations.csv",
        # Le stock, à côté des flux : le tableau supplémentaire du SEC 2010,
        # transmis tous les trois ans.
        "engagements_retraite": "macro/engagements_retraite.csv",
        # La ventilation du poste « transferts » de ce compte, lue chez celui
        # qui paie : rapports à la CCSS, fiches CNAF, Agirc-Arrco, Ircantec.
        "transferts_retraite": "macro/transferts_retraite.csv",
        # Les deux impôts du poste « impôts et taxes affectés » qui sont assis
        # sur une rémunération : la proposition les rend au salaire.
        "impots_retraite_remuneration":
            "macro/impots_retraite_remuneration.csv",
        "productivite": "macro/productivite.csv",
        # La courbe sans risque : une ligne par date d'observation et par
        # maturité, et non par année. Elle n'alimente que le pilier capitalisé.
        "courbe_taux_sans_risque": "macro/courbe_taux_sans_risque.csv",
        "plafond": "macro/plafond_securite_sociale.csv",
        "plafond_ancien": "macro/plafond_securite_sociale.csv",
        "plafond_journal_officiel": "macro/plafond_securite_sociale.csv",
        "minimum_vieillesse": "legislation/minimum_vieillesse.csv",
        # Le couple : l'article certifie six années, la Cnav transcrit les autres.
        "minimum_vieillesse_couple": "legislation/minimum_vieillesse_couple.csv",
        "minimum_vieillesse_couple_cnav": "legislation/minimum_vieillesse_couple.csv",
        # La réversion du régime général : son minimum et le plafond de sa
        # majoration, que la Cnav transcrit (action 138, étape 4).
        "minimum_reversion_cnav": "legislation/minimum_reversion.csv",
        "plafond_majoration_reversion_cnav": "legislation/plafond_majoration_reversion.csv",
        # Sa limite forfaitaire de cumul d'avant 2004 et sa majoration pour
        # enfant à charge (action 138, étape 4).
        "limite_cumul_reversion_cnav": "legislation/limite_cumul_reversion.csv",
        "majoration_forfaitaire_enfant_reversion_cnav":
            "legislation/majoration_forfaitaire_enfant_reversion.csv",
        # Le salaire qui valide un trimestre de 1946 à 1971 (R. 351-9), que la
        # Cnav date texte par texte (action 138, étape 6).
        "salaire_validant_trimestre_cnav":
            "legislation/salaire_validant_trimestre_avant_1972.csv",
        # Le même seuil outre-mer, de 1948 à 1995, colonne par colonne
        # (action 138, étape 6).
        "salaire_validant_outre_mer_antilles_guyane_cnav":
            "legislation/salaire_validant_trimestre_outre_mer.csv",
        "salaire_validant_outre_mer_reunion_cnav":
            "legislation/salaire_validant_trimestre_outre_mer.csv",
        # Le minimum vieillesse d'avant l'ASPA, ses deux étages et leur
        # plafond, colonne par colonne (action 138, étape 6).
        "avts_cnav": "legislation/minimum_vieillesse_avant_2007.csv",
        "allocation_supplementaire_cnav": "legislation/minimum_vieillesse_avant_2007.csv",
        "allocation_supplementaire_menage_cnav":
            "legislation/minimum_vieillesse_avant_2007.csv",
        "plafond_minimum_vieillesse_cnav": "legislation/minimum_vieillesse_avant_2007.csv",
        "plafond_couple_minimum_vieillesse_cnav":
            "legislation/minimum_vieillesse_avant_2007.csv",
        # Les mêmes, relus au Journal officiel décret par décret, aux années dont
        # toute la ligne s'y retrouve ; et le seuil d'un trimestre, aux années
        # où R. 351-9 ou l'AVTS du 1er janvier se relisent (action 138, étape 6).
        "avts_journal_officiel": "legislation/minimum_vieillesse_avant_2007.csv",
        "allocation_supplementaire_journal_officiel":
            "legislation/minimum_vieillesse_avant_2007.csv",
        "allocation_supplementaire_menage_journal_officiel":
            "legislation/minimum_vieillesse_avant_2007.csv",
        "plafond_minimum_vieillesse_journal_officiel":
            "legislation/minimum_vieillesse_avant_2007.csv",
        "plafond_couple_minimum_vieillesse_journal_officiel":
            "legislation/minimum_vieillesse_avant_2007.csv",
        "salaire_validant_trimestre_journal_officiel":
            "legislation/salaire_validant_trimestre_avant_1972.csv",
        # L'AVTS à chacune de ses dates, la pension minimum d'avant 1983 et
        # le maximum de R. 732-70 : le Journal officiel ce qu'un texte redit,
        # la Cnav le reste (action 138, étape 6).
        "pension_minimum_avant_1983_cnav": "legislation/pension_minimum_avant_1983.csv",
        "pension_minimum_avant_1983_journal_officiel":
            "legislation/pension_minimum_avant_1983.csv",
        "minimum_garanti_reference": "legislation/minimum_garanti_montants.csv",
        "esperances_vie": "mortalite/esperances_vie.csv",
        "esperance_65_derivee": "mortalite/esperances_vie.csv",
        "esperances_projetees": "mortalite/esperances_vie.csv",
        # Les hypothèses d'espérance de vie basse et haute de l'INSEE : leurs
        # quotients, que le modèle lit en variante, et leurs espérances
        # publiées, qui les contrôlent (action 138, étape 7).
        "esperances_projetees_variantes": "mortalite/esperances_vie_variantes.csv",
        "minimum_contributif": "legislation/minimum_contributif.csv",
        # Entre les ancres du code, ce que la Cnav a servi, date par date.
        "minimum_contributif_cnav": "legislation/minimum_contributif.csv",
        # La table de chaque version de l'âge légal, et sa vue (note de
        # décision 0009, étape 2).
        "age_legal_par_version": "legislation/age_legal_par_version.csv",
        # La durée requise de chaque version, lue dans LEGI, et ses décrets
        # (note de décision 0009, étape 3).
        "duree_requise_par_version": "legislation/duree_requise_par_version.csv",
        "duree_requise_par_version_decrets": "legislation/duree_requise_par_version.csv",
        "age_ouverture_requis": "legislation/age_ouverture_requis.csv",
        "duree_assurance_requise": "legislation/duree_assurance_requise.csv",
        "duree_assurance_requise_decrets":
            "legislation/duree_assurance_requise.csv",
        "duree_assurance_requise_1993":
            "legislation/duree_assurance_requise.csv",
        # Les recoupements OpenFisca : transcription tierce, niveau `haute`,
        # sur les seules lignes que la base LEGI ne certifie pas.
        "duree_assurance_requise_openfisca":
            "legislation/duree_assurance_requise.csv",
        "age_annulation_decote_openfisca": "legislation/age_annulation_decote.csv",
        # La vue des versions de la fiche de l'âge du taux plein (note de
        # décision 0009, étape 3).
        "age_annulation_decote": "legislation/age_annulation_decote.csv",
        "duree_requise_fonction_publique_openfisca":
            "legislation/duree_requise_fonction_publique.csv",
        "coefficient_minoration": "legislation/coefficient_minoration.csv",
        "carriere_longue": "legislation/carriere_longue.csv",
        # La table de chaque version de l'âge du taux plein, de la durée
        # requise et de la carrière longue (note de décision 0009, étape 3).
        "age_annulation_decote": "legislation/age_annulation_decote.csv",
        "duree_requise_par_version": "legislation/duree_requise_par_version.csv",
        "carriere_longue_par_version": "legislation/carriere_longue_par_version.csv",
        "duree_proratisation": "legislation/duree_proratisation.csv",
        "annees_salaire_reference": "legislation/annees_salaire_reference.csv",
        "annees_revenu_annuel_moyen_independants":
            "legislation/annees_revenu_annuel_moyen_independants.csv",
        "validation_trimestres": "legislation/validation_trimestres.csv",
        "smic_horaire": "macro/smic_horaire.csv",
        # Les relèvements en cours d'année, que les mêmes décrets fixent (action 175,
        # étape 3).
        "smic_horaire_releves": "macro/smic_horaire_releves.csv",
        "decote_fonction_publique_coefficient":
            "legislation/decote_fonction_publique.csv",
        "minimum_garanti_indice": "legislation/minimum_garanti.csv",
        "minimum_garanti_part": "legislation/minimum_garanti.csv",
        "minimum_garanti_points_15_30": "legislation/minimum_garanti.csv",
        "minimum_garanti_points_30_40": "legislation/minimum_garanti.csv",
        "minimum_garanti_seuil": "legislation/minimum_garanti.csv",
        "minimum_garanti_bonifications": "legislation/minimum_garanti.csv",
        "decote_fonction_publique_trimestres":
            "legislation/decote_fonction_publique.csv",
        "point_indice_fonction_publique":
            "legislation/point_indice_fonction_publique.csv",
        "point_indice_journal_officiel":
            "legislation/point_indice_fonction_publique.csv",
        # Les grilles indiciaires de l'État, au Noyau RH du CISIRH : cinq
        # colonnes des mêmes échelons, et le barème (action 158, étape 2).
        **{f"grilles_etat_{colonne}": "grilles/etat/echelons.csv"
           for colonne in ("rang", "indice", "duree_min", "duree_moy", "duree_max")},
        "grilles_etat_indice_majore": "grilles/etat/indices.csv",
        # Celles de la territoriale, de l'hospitalière et des militaires, lues
        # au LEGI : le rang et l'indice des mêmes échelons, et ceux dont la
        # colonne est présumée, au niveau `estimee` (action 158, étape 2 et
        # étape des militaires) ; celles de l'État d'avant le Noyau RH, lues au
        # LEGI elles aussi (`etat_legi`, action 158, étape 2).
        **{f"grilles_{versant}_{serie}": f"grilles/{versant}/echelons.csv"
           for versant in ("territoriale", "hospitaliere", "militaires", "etat_legi")
           for serie in ("rang", "indice", "rang_presume", "indice_presume")},
        # Le barème du décret n° 82-1105 depuis 1983, transcrit par Épicycle :
        # `haute`, et ses valeurs corrigées, `estimee` (action 158).
        "bareme_indices": "grilles/bareme/indices.csv",
        "bareme_indices_corriges": "grilles/bareme/indices.csv",
        # Les reclassements d'une grille à la suivante, lus au LEGI : le rang
        # des échelons d'origine et d'accueil de chaque ligne (action 158).
        "reclassements_rang_origine": "grilles/reclassements/lignes.csv",
        "reclassements_rang_nouveau": "grilles/reclassements/lignes.csv",
        # La durée des échelons, lue au LEGI : le rang de l'échelon et ses
        # durées unique, moyenne, minimale et maximale (action 158).
        **{f"durees_echelon_{serie}": "grilles/durees/lignes.csv"
           for serie in ("rang", "duree", "duree_moyenne", "duree_minimale", "duree_maximale")},
        "quotients_mortalite": "mortalite/quotients_periode.csv",
        "quotients_mortalite_anciens": "mortalite/quotients_periode.csv",
        # Les quotients que l'INSEE projette, que le modèle lit au lieu de sa
        # loi de Gompertz-Makeham depuis l'action 138, étape 7.
        "quotients_mortalite_projetes": "mortalite/quotients_projetes.csv",
        "quotients_mortalite_projetes_basse": "mortalite/quotients_projetes_basse.csv",
        "quotients_mortalite_projetes_haute": "mortalite/quotients_projetes_haute.csv",
        "valeurs_point": "regimes/valeurs_point.csv",
        "valeurs_point_ircantec": "regimes/valeurs_point.csv",
        # La suite de la Caisse des dépôts, lue sur la page du régime.
        "valeurs_point_ircantec_publiees": "regimes/valeurs_point.csv",
        # Le forfait de la garantie minimale de points de l'Agirc, 1989-2018.
        "valeurs_point_gmp": "regimes/valeurs_point.csv",
        "valeurs_point_cnbf": "regimes/valeurs_point.csv",
        "valeurs_point_ircec_haute": "regimes/valeurs_point.csv",
        "valeurs_point_ircec_moyenne": "regimes/valeurs_point.csv",
        "valeurs_point_ircec_estimee": "regimes/valeurs_point.csv",
        "valeurs_point_cafat_haute": "regimes/valeurs_point.csv",
        "valeurs_point_cafat_moyenne": "regimes/valeurs_point.csv",
        "valeurs_point_cafat_estimee": "regimes/valeurs_point.csv",
        "valeurs_point_carmf": "regimes/valeurs_point.csv",
        "valeurs_point_carmf_saisies": "regimes/valeurs_point.csv",
        "valeurs_point_cipav_saisies": "regimes/valeurs_point.csv",
        "valeurs_point_cipav_estimees": "regimes/valeurs_point.csv",
        "valeurs_point_cavamac_estimees": "regimes/valeurs_point.csv",
        "valeurs_point_cavamac_saisies": "regimes/valeurs_point.csv",
        "valeurs_point_cavec_estimees": "regimes/valeurs_point.csv",
        "valeurs_point_cavec_saisies": "regimes/valeurs_point.csv",
        "valeurs_point_cavom_textes": "regimes/valeurs_point.csv",
        "valeurs_point_cnbf_haute": "regimes/valeurs_point.csv",
        "valeurs_point_cnbf_moyenne": "regimes/valeurs_point.csv",
        "valeurs_point_cnbf_estimee": "regimes/valeurs_point.csv",
        "valeurs_point_cavom_saisies": "regimes/valeurs_point.csv",
        "valeurs_point_cavom_estimees": "regimes/valeurs_point.csv",
        "valeurs_point_cavp_saisies": "regimes/valeurs_point.csv",
        "valeurs_point_cavp_estimees": "regimes/valeurs_point.csv",
        "valeurs_point_carpv_saisies": "regimes/valeurs_point.csv",
        "valeurs_point_carpv_estimees": "regimes/valeurs_point.csv",
        "valeurs_point_carcdsf_saisies": "regimes/valeurs_point.csv",
        "valeurs_point_carcdsf_estimees": "regimes/valeurs_point.csv",
        "valeurs_point_carpimko_haute": "regimes/valeurs_point.csv",
        "valeurs_point_carpimko_moyenne": "regimes/valeurs_point.csv",
        "valeurs_point_carpimko_estimee": "regimes/valeurs_point.csv",
        "valeurs_point_rafp": "regimes/valeurs_point.csv",
        "valeurs_point_cnavpl": "regimes/valeurs_point.csv",
        "valeurs_service_cnavpl": "regimes/valeurs_point.csv",
        # L'INSEE ne comble que la fin de série : depuis que la fédération
        # Agirc-Arrco est lue directement, elle n'a plus rien à ajouter, et sa
        # trace est retirée du journal plutôt que d'y affirmer une
        # certification qui n'a pas lieu. Elle y reparaîtra le jour où l'INSEE
        # publiera une année que le producteur n'a pas encore.
        "valeurs_point_agirc_arrco": "regimes/valeurs_point.csv",
        "valeurs_point_agirc_arrco_en_cours": "regimes/valeurs_point.csv",
        "valeurs_point_msa": "regimes/valeurs_point.csv",
        "valeurs_point_independants": "regimes/valeurs_point.csv",
        "valeurs_point_rci_cnav": "regimes/valeurs_point.csv",
        "valeurs_point_avant_1973": "regimes/valeurs_point.csv",
        "valeurs_point_unirs": "regimes/valeurs_point.csv",
        "valeurs_point_texte": "regimes/valeurs_point.csv",
        "valeurs_point_estimees": "regimes/valeurs_point.csv",
        # La section B des notaires, à trois niveaux (action 191, 5 décembre 2026).
        "valeurs_point_cprn_section_b_certifiee": "regimes/valeurs_point.csv",
        "valeurs_point_cprn_section_b_haute": "regimes/valeurs_point.csv",
        "valeurs_point_cprn_section_b_estimee": "regimes/valeurs_point.csv",
        # La section C, de même (action 193, 25 décembre 2026).
        "valeurs_point_cprn_section_c_certifiee": "regimes/valeurs_point.csv",
        "valeurs_point_cprn_section_c_haute": "regimes/valeurs_point.csv",
        "valeurs_point_cprn_section_c_estimee": "regimes/valeurs_point.csv",
        "employeur_public_etat":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_etat_implicite":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_cnracl":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_cnracl_journal_officiel":
            "legislation/contribution_employeur_public.csv",
        # Le tableau du gestionnaire : il relève au niveau `certifiee` les
        # années qu'OpenFisca ne pouvait que transcrire.
        "employeur_public_cnracl_gestionnaire":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_sncf":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_sncf_textes":
            "legislation/contribution_employeur_public.csv",
        # Les six régimes que le Journal officiel portait sans qu'on l'ait lu :
        # RATP, IEG, SNCF d'avant 2007, mines, Opéra, Comédie-Française.
        "employeur_public_sncf_avant_2007":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_ratp":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_ieg":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_mines":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_opera":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_comedie_francaise":
            "legislation/contribution_employeur_public.csv",
        # Le FSPOEIE depuis 2000, lu dans le tableau 14 du jaune pensions du
        # PLF 2027 (action 159, étape 3) ; avant, dans les décrets qui fixent
        # son taux, lus dans la base LEGI.
        "employeur_public_fspoeie":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_fspoeie_avant_2000":
            "legislation/contribution_employeur_public.csv",
        # Les chemins de fer secondaires, tirés de la fiche de leur cotisation
        # (action 191) : l'État « au moins » 1 % avant 1955, au niveau haute.
        "employeur_public_chemins_fer_secondaires":
            "legislation/contribution_employeur_public.csv",
        "employeur_public_chemins_fer_secondaires_avant_1955":
            "legislation/contribution_employeur_public.csv",
        # Le second taux de l'État, celui de ses militaires : un fichier à part,
        # lu dans les décrets qui le fixent.
        "employeur_public_etat_militaires":
            "legislation/contribution_employeur_militaires.csv",
        "effectifs_retraites": "regimes/effectifs_retraites.csv",
        # La pension moyenne que la page des caisses montre d'année en année, et
        # l'indice des prix du même jour, le 31 décembre (action 193).
        "pensions_moyennes": "regimes/pensions_moyennes.csv",
        "ipc_decembre": "macro/ipc_decembre.csv",
        # Les veuves et les veufs que la page des caisses compte à part.
        "effectifs_reversions": "regimes/effectifs_reversions.csv",
        # La part des nouveaux retraités au minimum contributif, et le montant
        # moyen qu'il leur sert, que le modèle ne lit pas : ses grilles s'y
        # confrontent (action 137).
        "minimum_contributif_liquidants": "regimes/minimum_contributif_liquidants.csv",
        "minimum_contributif_montant": "regimes/minimum_contributif_montant.csv",
        "droits_derives": "macro/droits_derives.csv",
        "prestations_non_contributives":
            "macro/prestations_non_contributives.csv",
        "distribution_pensions": "macro/distribution_pensions.csv",
        "caracteristiques_retraites": "macro/caracteristiques_retraites.csv",
        # Le même classeur, une autre feuille : la résidence des retraités,
        # que la garantie vieillesse lit pour ne servir que ceux de France.
        "pensions_residence": "macro/pensions_residence.csv",
        # La pension moyenne brute et la nette de tous les retraités, dont le
        # rapport est le taux que les prélèvements sociaux prennent à la masse
        # des pensions : la dépense nette de la page Coût (action 138, étape 3).
        "pensions_brutes_nettes": "macro/pensions_brutes_nettes.csv",
        # 2023 et 2024, du panorama de 2026 (fiche 5), en appoint du tableau
        # 2.1-a, qui s'arrête à 2022 (action 178, étape 2).
        "pensions_brutes_nettes_panorama": "macro/pensions_brutes_nettes.csv",
        "age_conjoncturel_depart": "macro/age_conjoncturel_depart.csv",
        # Le panorama de la DREES de 2026 : l'âge conjoncturel de 2023 et 2024,
        # en appoint, le cumul, la retraite progressive et l'invalidité
        # (action 178, étape 2).
        "age_conjoncturel_depart_panorama": "macro/age_conjoncturel_depart.csv",
        "cumul_emploi_retraite": "macro/cumul_emploi_retraite.csv",
        "retraite_progressive": "macro/cumul_emploi_retraite.csv",
        "pensions_invalidite": "macro/pensions_invalidite.csv",
        # Les séries de ses classeurs que le PDF ne chiffre pas (action 178,
        # étape 6).
        "retraite_progressive_cnav": "macro/cumul_emploi_retraite.csv",
        "pensions_invalidite_age": "macro/pensions_invalidite_age.csv",
        "minimum_vieillesse_regimes": "macro/minimum_vieillesse_regimes.csv",
        "minimum_vieillesse_effectifs": "macro/minimum_vieillesse_effectifs.csv",
        "cumul_profil_enquete_emploi": "macro/cumul_emploi_retraite_profil.csv",
        "cumul_profil_regimes": "macro/cumul_emploi_retraite_profil.csv",
        "rapport_emploi_retraites": "macro/rapport_emploi_retraites.csv",
        "rapport_emploi_retraites_emploi": "macro/rapport_emploi_retraites.csv",
        "retraites_generations": "macro/retraites_generations.csv",
        "retraites_generations_ancetre": "macro/retraites_generations.csv",
        "reversion_beneficiaires": "macro/reversion_beneficiaires.csv",
        "durees_validees_actifs": "macro/durees_validees_actifs.csv",
        "fins_de_carriere": "macro/fins_de_carriere.csv",
        "age_depart_csp": "macro/age_depart_csp.csv",
        "structure_financement_regimes": "regimes/structure_financement.csv",
        # Le compte de chaque complémentaire, du même classeur, que la
        # projection des décisions 36 à 48 déforme (action 186, chantier 6).
        "comptes_complementaires": "regimes/comptes_complementaires.csv",
        # Les dépenses et les ressources de chaque régime, même classeur, pour
        # leurs courbes sur la page « Les régimes de retraite » (action 193).
        "comptes_regimes": "regimes/comptes_regimes.csv",
        "cotisants_regimes": "regimes/cotisants.csv",
        "retraites_regimes": "regimes/retraites_projetes.csv",
        # Le taux moyen des entreprises, que la page Coût substitue au taux
        # minimal des fiches de l'Agirc-Arrco.
        "taux_moyens_agirc_arrco": "regimes/taux_moyens_agirc_arrco.csv",
        # La part de réversion et la ventilation qui la contrôle : deux
        # producteurs, deux fichiers, la même grandeur.
        "part_droits_derives": "macro/part_droits_derives.csv",
        "pensions_droits": "macro/pensions_droits.csv",
        # Le profil salarial : la forme vient d'un jeu, son évolution dans le
        # temps de l'autre, et aucun ne suffit seul.
        "profil_salaire_age": "macro/profil_salaire_age.csv",
        "profil_salaire_categorie": "macro/profil_salaire_categorie.csv",
        "profil_salaire_public": "macro/profil_salaire_statut_public.csv",
        # La dispersion, que la grille élargie de la page Coût emprunte : le
        # même jeu que le profil par âge, lu par ses centiles ; puis sexe par
        # sexe, pour la population de la page (action 136, étape 6).
        "dispersion_salaires": "macro/dispersion_salaires.csv",
        "dispersion_salaires_sexe": "macro/dispersion_salaires_sexe.csv",
        # Le temps partiel, que les centiles en équivalent temps plein n'ont
        # pas : l'enquête Emploi, par sexe et âge.
        "temps_partiel": "macro/temps_partiel.csv",
        # Et sa quotité, la durée d'un temps partiel rapportée à celle d'un
        # temps complet, qu'Eurostat seul publie en série par sexe.
        "quotite_temps_partiel": "macro/quotite_temps_partiel.csv",
        # Et qui reste au Smic : la cohorte de 2007, suivie six ans par la DG
        # Trésor, par sexe ou par âge.
        "persistance_smic": "macro/persistance_smic.csv",
        # Et combien d'une année se travaille : le volume moyen par sexe et
        # par âge, et la distribution des heures, celle des bas revenus.
        "volume_travail": "macro/volume_travail.csv",
        "heures_salariees": "macro/heures_salariees.csv",
        # Et les revenus des non-salariés, que l'artisan de la population prend
        # au lieu des salaires ; puis, pour l'en juger, la pension des anciens
        # non-salariés selon leur régime principal (action 138, étape 14).
        "revenus_non_salaries": "macro/revenus_non_salaries.csv",
        "pensions_non_salaries": "macro/pensions_non_salaries.csv",
        # Et ce qu'une carrière courte acquiert par année validée : les
        # quintiles de la pension en équivalent carrière complète, croisés avec
        # les tranches de durée.
        "quintiles_eqcc": "macro/quintiles_eqcc.csv",
        # Et les mêmes quintiles, des seuls résidents en France : la population
        # de la page ne compte qu'eux.
        "quintiles_eqcc_residents": "macro/quintiles_eqcc_residents.csv",
        # Et le même classeur, l'âge des résidents de chaque condition de
        # liquidation : la décote des générations d'avant 1950 (action 138,
        # étape 14).
        "conditions_selon_l_age_residents": "macro/conditions_selon_l_age_residents.csv",
        # Et les départs des nés en 1950 et en 1953, selon l'âge et la
        # condition de liquidation, contre lesquels la population juge ses
        # départs (action 138, étape 14).
        "departs_generations": "macro/departs_generations.csv",
        # Et les mêmes générations par quintile de leur pension en équivalent
        # carrière complète : la masse assimilée de chacune selon le rang.
        "quintiles_eqcc_generations": "macro/quintiles_eqcc_generations.csv",
        # Et l'âge du premier trimestre cotisé, génération par génération,
        # où la population fait entrer ses carrières pleines (action 138,
        # étape 14).
        "premier_trimestre": "macro/premier_trimestre.csv",
        # Et la nature des périodes assimilées, le service national et la
        # maladie, que la carrière longue répute cotisés (action 138, étape
        # 14).
        "natures_assimilees": "macro/natures_assimilees.csv",
        # Le seul qui vienne d'Eurostat : aucune source française ne ventile le
        # salaire par âge pour les régimes spéciaux.
        "profil_salaire_secteur": "macro/profil_salaire_secteur.csv",
        # L'assiette DÉPLAFONNÉE, chez l'Urssaf qui la produit : le champ n'est
        # pas celui des comptes nationaux ci-dessus — secteur privé du régime
        # général seul, et c'est ce qui la rend opposable à un taux de L. 241-3.
        "masse_salariale_privee": "macro/masse_salariale_privee.csv",
        "assiette_salaires": "macro/assiette_activite.csv",
        "assiette_revenu_mixte": "macro/assiette_activite.csv",
        "taux_cotisation_annuels": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_avant_1967": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_journal_officiel": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_non_salaries": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_mayotte": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_mayotte_presume": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_mayotte_salaries": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_mayotte_decret_2003": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_mayotte_notice": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_mayotte_montee": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_alignes": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_saint_pierre_et_miquelon": "regimes/taux_cotisation_annuels.csv",
        "taux_cotisation_saint_pierre_et_miquelon_analyse": "regimes/taux_cotisation_annuels.csv",
        "salaires_forfaitaires_marins": "regimes/salaires_forfaitaires.csv",
        # Les grilles des marins dont un texte non lu laisse un doute, au même
        # fichier, aux niveaux « haute » et « moyenne ».
        "salaires_forfaitaires_marins_haute": "regimes/salaires_forfaitaires.csv",
        "salaires_forfaitaires_marins_moyenne": "regimes/salaires_forfaitaires.csv",
        "employeur_public_texte":
            "legislation/contribution_employeur_public.csv",
        # Le jaune pensions, lu dans le PDF : deux contrôles sur le même
        # fichier et la même colonne, l'un pour les entiers (effectifs, euros),
        # l'autre pour les décimaux (durées, proportions).
        "bonifications_jaune_effectifs": "legislation/bonifications_jaune.csv",
        "bonifications_jaune_taux": "legislation/bonifications_jaune.csv",
        # Le stock et le flux de pensions de 2025 du même jaune, lus case par
        # case : un seul contrôle, chaque valeur écrite au plus court
        # (action 159, étape 4).
        "caracteristiques_fonction_publique": "macro/caracteristiques_fonction_publique.csv",
        # La figure 3B du même jaune, lue sur ses tracés : les crédits de
        # dix-sept ministères, décomposés (action 159, étape 8).
        # L'indice auquel la fonction publique liquide ses pensions, chaque année,
        # et la part qu'en porte le minimum garanti (action 197).
        "indice_liquidation_fonction_publique": "macro/indice_liquidation_fonction_publique.csv",
        "part_minimum_garanti_fonction_publique":
            "macro/part_minimum_garanti_fonction_publique.csv",
        "credits_ministeres": "macro/credits_ministeres.csv",
        # Les projets annuels de performances du PLF 2026, lus dans leurs PDF :
        # une transcription des caisses, donc `haute` ; les âges de départ,
        # que le lecteur ne sait pas lire, restent au niveau de la saisie.
        "pap_regimes_subventionnes": "regimes/pap_regimes_subventionnes.csv",
    }
    # Les séries d'APPOINT — celles qui ne comblent que ce que les autres ne
    # couvrent pas — peuvent n'avoir rien à dire, et sont alors absentes.
    appoint = {"valeurs_point_insee", "employeur_public_texte",
               # Depuis que le tableau du gestionnaire de la CNRACL est lu,
               # la transcription d'OpenFisca n'a plus rien à combler.
               "employeur_public_cnracl",
               # La valeur de l'année en cours, reconduite : rien à dire de la
               # parution de la compilation de novembre au 31 décembre.
               "valeurs_point_agirc_arrco_en_cours",
               # Le panorama de 2026 n'a plus rien à dire de l'âge conjoncturel
               # quand le portail porte 2023 et 2024.
               "age_conjoncturel_depart_panorama",
               # De même de la pension moyenne quand le tableau 2.1-a porte
               # 2023 et 2024.
               "pensions_brutes_nettes_panorama",
               # La vue des versions de l'âge du taux plein écrit toutes les
               # générations : OpenFisca n'a plus rien à combler (note de
               # décision 0009, étape 3).
               "age_annulation_decote_openfisca",
               # Aucun tableau des militaires ne laisse sa colonne présumée
               # (action 158, étape des militaires).
               "grilles_militaires_rang_presume", "grilles_militaires_indice_presume"}
    assert set(journal["series"]) <= set(fichiers)
    assert set(fichiers) - set(journal["series"]) <= appoint

    # Deux contrôles peuvent viser le même fichier à des niveaux différents —
    # le plafond en est le cas : INSEE certifie 2002-2025, OpenFisca renseigne
    # tout ce qui précède au niveau « haute ». On compare donc par (fichier,
    # niveau), pas contrôle par contrôle.
    #
    # Et deux contrôles peuvent viser les mêmes LIGNES par des COLONNES
    # différentes : l'article 66 de la loi de 2003 fixe, dans le même tableau,
    # le coefficient de la décote de la fonction publique et son âge
    # d'annulation. Leurs valeurs ne s'additionnent pas — c'est la colonne la
    # mieux couverte qui dit combien de lignes le fichier doit porter.
    par_colonne: dict[tuple[str, str, str], int] = collections.Counter()
    for nom, trace in journal["series"].items():
        par_colonne[(fichiers[nom], trace["niveau"], trace["colonne"])] += \
            trace["valeurs"]
    attendu: dict[tuple[str, str], int] = {}
    for (fichier, niveau, _), valeurs in par_colonne.items():
        attendu[(fichier, niveau)] = max(attendu.get((fichier, niveau), 0), valeurs)

    constate: dict[tuple[str, str], int] = collections.Counter()
    for chemin_relatif in set(fichiers.values()):
        chemin = RACINE_DONNEES / "reference" / chemin_relatif
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            for ligne in csv.DictReader(lignes):
                constate[(chemin_relatif, ligne["fiabilite"])] += 1

    for cle, nombre in attendu.items():
        assert constate[cle] == nombre, cle


def test_les_tables_par_generation_disent_le_droit_en_vigueur():
    """Les bornes des réformes, telles que les articles du code les écrivent.

    Ces trois tables sont désormais lues dans la base LEGI et non plus saisies
    (`scripts/fetch/dila_legi_parametres_retraite.py`). Le récupérateur n'étant
    pas rejoué à chaque exécution des tests — il lit l'index DILA du dépôt,
    qu'il faut avoir récupéré — c'est ici qu'on fige ce qu'il a trouvé : si un
    jour une passe le contredit, l'écart apparaîtra sur une borne connue et non
    au milieu d'une série.
    """
    import csv

    def table(nom, colonne):
        chemin = RACINE_DONNEES / "reference" / "legislation" / nom
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            return {
                float(ligne["generation"]): (float(ligne[colonne]),
                                             ligne["fiabilite"])
                for ligne in csv.DictReader(lignes)
            }

    ages = table("age_ouverture_requis.csv", "age")
    # Loi du 9 novembre 2010, puis loi du 14 avril 2023.
    assert ages[1950][0] == 60.0
    assert ages[1955][0] == 62.0
    # Loi du 30 décembre 2025 (suspension) : 64 ans à compter de 1969, et la
    # génération 1965 coupée au 1er avril.
    assert ages[1964][0] == 62.75 and ages[1965][0] == 62.75
    assert ages[1965.25][0] == 63.0 and ages[1968][0] == 63.75
    assert ages[1969][0] == 64.0
    # LES DEUX GÉNÉRATIONS QUE LES TEXTES COUPENT EN COURS D'ANNÉE. Elles
    # portent deux lignes chacune, et la clé décimale dit le mois : `1951.5`
    # pour le 1er juillet 1951, `1961.667` pour le 1er septembre 1961.
    assert ages[1951][0] == 60.0 and ages[1951.5][0] == 60.33
    assert ages[1961][0] == 62.0 and ages[1961.667][0] == 62.25
    # Les trois fractions viennent du texte au même titre : le récupérateur rend
    # un segment par valeur, et la confrontation les a trouvées identiques.
    # Les six lignes que la suspension de 2026 a réécrites (1964 à 1968) ont
    # été transcrites de la loi et de la circulaire Cnav 2026-07 le
    # 17 septembre 2026, au niveau « moyenne », puis relues le même jour dans
    # l'article L. 161-17-2 tel que l'index LEGI le porte depuis le
    # 31 décembre 2025 (action 27) : toute la table est certifiée.
    assert all(niveau == "certifiee" for _, niveau in ages.values())

    annulation = table("age_annulation_decote.csv", "age")
    assert annulation[1950][0] == 65.0
    assert annulation[1951][0] == 65.0 and annulation[1951.5][0] == 65.33

    durees = table("duree_assurance_requise.csv", "trimestres")
    assert durees[1943][0] == 160          # fin de la montée en charge Balladur
    assert durees[1958][0] == 167          # loi Touraine
    # Suspension de 2026 : 170 pour 1964 et le premier trimestre 1965, 171
    # du 1er avril 1965, la cible de 172 à compter de 1966 (au lieu de 1965).
    assert durees[1964][0] == 170 and durees[1965][0] == 170
    assert durees[1965.25][0] == 171 and durees[1966][0] == 172
    assert durees[1965][1] == "certifiee"  # L. 161-17-3 réécrit, relu (action 27)
    assert durees[1965.25][1] == "certifiee"
    assert durees[1943][1] == "haute"      # décrets non codifiés
    assert durees[1958][1] == "certifiee"  # article L. 161-17-3
    # Même coupure au 1er septembre 1961 : 168 trimestres avant, 169 après.
    assert durees[1961][0] == 168 and durees[1961.667][0] == 169

    coefficients = table("coefficient_minoration.csv", "coefficient")
    assert coefficients[1943][0] == 0.025
    assert coefficients[1952][0] == 0.01375
    assert coefficients[1953][0] == 0.0125
    assert all(niveau == "certifiee" for _, niveau in coefficients.values())
    # Aucun texte ne coupe une génération sur ce paramètre : la table reste
    # entièrement annuelle, et on le vérifie plutôt que de le supposer.
    assert all(float(g).is_integer() for g in coefficients)

    # La table est monotone : une génération plus jeune n'est jamais mieux
    # traitée que sa devancière sur l'âge et la durée, jamais plus mal sur le
    # coefficient. Une inversion signalerait une version d'article mal ordonnée.
    for serie, croissante in ((ages, True), (durees, True), (coefficients, False)):
        valeurs = [serie[g][0] for g in sorted(serie)]
        for avant, apres in zip(valeurs, valeurs[1:]):
            assert (apres >= avant) if croissante else (apres <= avant)



def test_la_proratisation_et_l_assiette_du_trimestre_sont_lues_dans_le_code():
    """Deux tables de plus lues dans LEGI, et une ligne qui n'y est pas.

    R. 351-6 II donne la durée maximale prise en compte par la proratisation —
    à ne pas confondre avec la durée requise — et s'arrête à la génération
    1947 : la ligne 1948 est la jonction avec `duree_assurance_requise.csv`,
    qu'aucun article n'écrit, et reste donc au niveau `haute`. R. 351-9 donne
    l'assiette d'un trimestre, en heures de SMIC.
    """
    import csv

    def lire(nom, cle, colonne):
        chemin = RACINE_DONNEES / "reference" / "legislation" / nom
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            return {
                float(ligne[cle]): (float(ligne[colonne]), ligne["fiabilite"])
                for ligne in csv.DictReader(lignes)
            }

    proratisation = lire("duree_proratisation.csv", "generation", "trimestres")
    assert proratisation[1900] == (150.0, "certifiee")   # « nés avant 1944 »
    assert proratisation[1945] == (154.0, "certifiee")
    assert proratisation[1947] == (158.0, "certifiee")
    assert proratisation[1948] == (160.0, "haute")       # la jonction, hors texte

    trimestre = lire("validation_trimestres.csv", "annee", "heures")
    assert trimestre[1972] == (200.0, "certifiee")
    assert trimestre[2014] == (150.0, "certifiee")

    # R. 351-29-1 : le II donne les générations 1934 à 1947, le I la cible et
    # la première génération qu'elle vise, « nés après 1947 ».
    salaire = lire("annees_salaire_reference.csv", "generation", "annees")
    assert salaire[1900] == (10.0, "certifiee")
    assert salaire[1944] == (21.0, "certifiee")   # « Vingt et une années »
    assert salaire[1948] == (25.0, "certifiee")


# -- catalogue des régimes ---------------------------------------------------


def test_catalogue_couvre_les_grandes_familles(catalogue):
    familles = {regime.famille for regime in catalogue}
    assert {"base_prive", "complementaire_prive", "fonction_publique",
            "special", "non_salarie", "agricole"} <= familles


def test_catalogue_contient_des_regimes_disparus(catalogue):
    """Le cahier des charges impose les régimes passés, pas seulement actuels."""
    for code in ("agirc", "arrco", "cancava", "organic", "rsi", "seita", "mines"):
        assert code in catalogue, f"régime disparu manquant : {code}"
        assert catalogue[code].fermeture is not None


def test_periodes_de_regime_sont_ordonnees_et_jointives(catalogue):
    for regime in catalogue:
        # Les régimes à tranches ont plusieurs périodes simultanées : on ne
        # teste la continuité que pour les autres.
        assiettes = {l["assiette"] for l in regime.cotisation}
        if len(assiettes) > 1 and len(regime.cotisation) > len(assiettes):
            continue
        precedente = None
        for ligne in regime.cotisation:
            if precedente is not None and precedente["au"] is not None:
                assert ligne["du"] >= precedente["du"], regime.code
            precedente = ligne


#: Les régimes servis sans retenue sur le traitement, et l'année qui y met fin.
SANS_RETENUE = {"cultes_alsace_moselle": math.inf, "port_strasbourg": 1984}


def test_taux_de_cotisation_plausibles(catalogue):
    """Un taux nul n'est admis que si autre chose prélève à sa place.

    Deux formes le justifient, et deux seulement. Un régime PUREMENT
    FORFAITAIRE — le complémentaire de la CARCDSF avant l'institution de la
    cotisation proportionnelle en 1997 — prélève un montant. Un régime PAR
    CLASSES — la Cipav d'avant 2023 — prélève le montant d'un palier. Dans les
    deux cas le taux nul est la bonne écriture ; sans l'un ou l'autre, la
    période ne prélèverait rien, et c'est exactement le silence que ce test
    traque.

    Une période postérieure à la FERMETURE du régime ne prélève rien, et ne le
    doit pas : elle ne fait que liquider les droits acquis avant — les points
    d'avant 1973 des artisans et des commerçants, servis selon l'âge et la
    durée de chaque époque (action 138, étape 18).

    Une période antérieure à la CRÉATION du régime ne prélève rien non plus :
    elle ne donne que le prix des points des services passés, validés sans
    cotisation — les années d'avant 1958 de l'UNIRS (fiche
    ``services_passes_unirs``).

    Un régime dont CHAQUE PROFESSION a sa somme, une par an, la tient de
    ``legislation/forfaits_verses.csv`` : la base des professions libérales
    d'avant 2004 (action 199). Il lui faut alors toutes les années de sa ligne.

    Un régime SANS RETENUE, enfin, que l'employeur paie de son budget : la
    pension des ministres des cultes d'Alsace-Moselle, qu'aucun texte lu ne
    finance par une retenue sur le traitement (fiche
    ``cultes_alsace_moselle_pension``, ``lectures_divergentes``) ; celle du port
    de Strasbourg avant 1984, par déduction (``test_port_de_strasbourg.py``).
    """
    sommes = forfaits_verses.charger(RACINE_DONNEES)
    for regime in catalogue:
        for ligne in regime.cotisation:
            forfait = ligne["cotisation_forfaitaire_euros"] or 0.0
            if ligne["du"] < SANS_RETENUE.get(regime.code, 0):
                assert ligne["taux_cotisation_retraite"] == 0.0, regime.code
                continue
            if (ligne["taux_cotisation_retraite"] == 0.0 and regime.fermeture is not None
                    and ligne["du"] > regime.fermeture):
                continue
            if (ligne["taux_cotisation_retraite"] == 0.0 and regime.creation is not None
                    and ligne["du"] < regime.creation):
                continue
            if ligne["taux_cotisation_retraite"] == 0.0:
                if regime.code in sommes:
                    annees = set(range(ligne["du"], ligne["au"]))
                    for profession, serie in sommes[regime.code].items():
                        assert annees <= set(serie), (
                            f"{regime.code} {ligne['du']} : {profession} sans somme "
                            f"en {sorted(annees - set(serie))}")
                    continue
                assert forfait > 0.0 or ligne["cotisation_par_classes"], (
                    f"{regime.code} {ligne['du']} : taux nul sans forfait "
                    f"ni grille de classes"
                )
                continue
            assert 0.0 < ligne["taux_cotisation_retraite"] < 0.60, (
                f"{regime.code} {ligne['du']} : taux hors plage plausible"
            )


def test_ages_ouverture_inferieurs_au_taux_plein(catalogue):
    for regime in catalogue:
        for ligne in regime.liquidation:
            assert ligne["age_ouverture"] <= ligne["age_taux_plein"], (
                f"{regime.code} {ligne['du']}"
            )


def test_regimes_capitalises_sont_marques(catalogue):
    assert catalogue["rafp"].hors_repartition is True
    assert catalogue["assurances_sociales"].hors_repartition is True
    assert catalogue["regime_general"].hors_repartition is False


def test_les_assurances_sociales_passent_en_repartition_en_1941(catalogue):
    """« Les retraites et pensions de vieillesse des assurances sociales sont
    constituées sous le régime de la répartition », au 1er janvier 1941 (loi du
    14 mars 1941, articles 9 et 22) : ce qui s'y verse est provisionné jusqu'en
    1940, et paie ensuite les pensions de l'année. La RAFP l'est toujours, le
    régime général jamais."""
    assert [catalogue["assurances_sociales"].provisionne(annee)
            for annee in (1930, 1940, 1941, 1944)] == [True, True, False, False]
    assert catalogue["rafp"].provisionne(2026) is True
    assert catalogue["regime_general"].provisionne(1945) is False
    # Une année de passage n'a de sens que pour un régime qui a provisionné.
    for regime in catalogue:
        assert regime.repartition_depuis is None or regime.hors_repartition, regime.code


def test_chaque_regime_dit_son_etage(catalogue):
    """La page Simuler écrit sous le système 1 ce que sont ses pensions :
    tant de retraite de base, tant de complémentaire. La famille ne le dit
    pas — la CNAVPL et la CARMF sont toutes deux `liberal` —, l'étage le dit,
    et le chargeur refuse une fiche qui n'en porte pas un des quatre."""
    import yaml

    from retraite_notionnelle.donnees.regimes import ETAGES

    assert {regime.etage for regime in catalogue} == ETAGES
    attendus = {"regime_general": "base", "agirc_arrco": "complementaire",
                "cnavpl": "base", "carmf_complementaire": "complementaire",
                "asv_conventionnes": "additionnel", "rafp": "additionnel",
                "fonction_publique_etat": "integre", "sncf": "integre",
                "cavimac": "base", "arrco_cultes": "complementaire",
                # Spécial, mais pas intégré : ses assurés ont une
                # complémentaire, que le routage ne porte pas encore.
                "mines": "base"}
    assert {code: catalogue[code].etage for code in attendus} == attendus

    chemin = RACINE_DONNEES / "reference" / "regimes" / "regime_general.yaml"
    fiche = lire_fiche_de_regime(chemin)
    for fausse in ({**fiche, "etage": "premier"},
                   {cle: valeur for cle, valeur in fiche.items() if cle != "etage"}):
        with pytest.raises(ValueError, match="étage inconnu"):
            CatalogueRegimes._construire(fausse, chemin, RACINE_DONNEES, {})


def test_un_regime_integre_n_est_route_avec_aucune_base_ni_complementaire(catalogue):
    """Un régime intégré sert UNE pension, qui tient lieu de base et de
    complémentaire : la page l'écrit ainsi. S'il était routé avec l'une ou
    l'autre, elle dirait d'une pension qu'elle est les deux à la fois quand
    l'assuré en touche une autre à côté. Qui lui trouverait une
    complémentaire — celle des mineurs, par exemple — change son étage en
    `base`."""
    affiliations = _affiliations()
    ecarts = []
    for statut in affiliations.codes:
        for periode in affiliations.periodes(statut):
            codes = periode["regimes"] or ()
            etages = {catalogue[code].etage for code in codes}
            if "integre" in etages and not etages <= {"integre", "additionnel"}:
                ecarts.append(f"{statut} {periode['debut']} : {', '.join(codes)}")
    assert not ecarts, "régimes intégrés routés avec une base ou une complémentaire : " + (
        "; ".join(ecarts))


def test_resolution_de_succession(catalogue):
    assert catalogue.resoudre_succession("organic", 2010) == "rsi"
    assert catalogue.resoudre_succession("organic", 2020) == "regime_general"
    assert catalogue.resoudre_succession("regime_general", 2020) == "regime_general"


def test_regime_inconnu_leve_une_erreur_explicite(catalogue):
    with pytest.raises(KeyError, match="régime inconnu"):
        catalogue["nexiste_pas"]


def test_un_fichier_par_regime_nomme_de_son_code(catalogue):
    """Un régime, un fichier, qui porte le code qui le nomme (phase 6).

    Tout fichier YAML du dossier est un régime, calculé ou non, hors le schéma,
    le référentiel des gestionnaires (action 188), les listes officielles
    (action 193), l'inventaire et les pivots : un fichier d'une autre nature
    qu'on y poserait serait chargé comme un régime. Le catalogue — les régimes calculés — suit
    l'ordre des rangs, qui départage la fusion ; un rang pris deux fois
    laisserait le chargeur choisir sans le dire.
    """
    from retraite_notionnelle.donnees.regimes import (
        FICHIERS_HORS_REGIMES, fiches_de_regimes, fichiers_de_regimes)

    dossier = RACINE_DONNEES / "reference" / "regimes"
    tous = fichiers_de_regimes(RACINE_DONNEES)
    autres = {c.name for c in dossier.glob("*.yaml")} - {c.name for c, _ in tous}
    assert autres == {"_schema.yaml", "_gestionnaires.yaml", "_listes_officielles.yaml",
                      *FICHIERS_HORS_REGIMES}
    assert all(chemin.stem == fiche["code"] for chemin, fiche in tous)
    fiches = fiches_de_regimes(RACINE_DONNEES)
    rangs = [fiche["rang"] for _, fiche in fiches]
    assert rangs == sorted(set(rangs))
    assert [fiche["code"] for _, fiche in fiches] == [r.code for r in catalogue]
    assert all("rang" not in fiche for _, fiche in tous if "liquidation" not in fiche)


def test_l_inventaire_est_la_vue_des_fichiers_de_regimes():
    """`inventaire.yaml` ne s'écrit plus à la main : chaque régime porte sa
    ligne, et `scripts/construire_inventaire.py` les réunit (phase 6). Ce test
    refuse un inventaire qui ne serait plus celui que le script produit."""
    import importlib.util

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "construire_inventaire.py"
    specification = importlib.util.spec_from_file_location("construire_inventaire", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    assert module.produire() == module.INVENTAIRE.read_text(encoding="utf-8"), (
        "inventaire.yaml est périmé : lancer python scripts/construire_inventaire.py"
    )


def test_le_yaml_est_relu_a_taille_et_date_identiques(tmp_path):
    import os

    from retraite_notionnelle.donnees.chargement import charger_yaml

    chemin = tmp_path / "effectifs.yaml"
    chemin.write_bytes(b"valeurs: [14, 11]\n")
    debut = chemin.stat()
    charge = charger_yaml(chemin)
    charge["valeurs"][0] = 50
    assert charger_yaml(chemin) == {"valeurs": [14, 11]}

    chemin.write_bytes(b"valeurs: [14, 12]\n")
    os.utime(chemin, ns=(debut.st_atime_ns, debut.st_mtime_ns))
    assert chemin.stat().st_size == debut.st_size
    assert chemin.stat().st_mtime_ns == debut.st_mtime_ns
    assert charger_yaml(chemin) == {"valeurs": [14, 12]}
    chemin.unlink()
    with pytest.raises(FileNotFoundError):
        charger_yaml(chemin)


def test_le_chargeur_refuse_une_ligne_d_inventaire_qui_ment(tmp_path):
    """Un régime calculé porte des périodes, un régime qui ne l'est pas n'en
    porte pas ; un champ inconnu dans la ligne serait perdu sans bruit."""
    import shutil

    import yaml

    from retraite_notionnelle.donnees.regimes import fichiers_de_regimes

    source = RACINE_DONNEES / "reference" / "regimes"
    dossier = tmp_path / "reference" / "regimes"
    dossier.mkdir(parents=True)
    for nom in ("avts.yaml", "ortf.yaml", "_schema.yaml"):
        shutil.copy(source / nom, dossier / nom)
    assert [c.stem for c, _ in fichiers_de_regimes(tmp_path)] == ["avts", "ortf"]
    ortf = yaml.safe_load((source / "ortf.yaml").read_text(encoding="utf-8"))
    for ecart, message in (
        ({"liquidation": []}, "porte des blocs de paramètres"),
        ({"inventaire": {**ortf["inventaire"], "couverture": "partiel"}}, "sans bloc de liquidation"),
        ({"inventaire": {**ortf["inventaire"], "manques": "x"}}, "champs inconnus"),
    ):
        chemin = dossier / "ortf.yaml"
        chemin.write_text(
            yaml.safe_dump({**ortf, **ecart}, allow_unicode=True), encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            fichiers_de_regimes(tmp_path)


def test_le_chargeur_refuse_un_rang_pris_ou_un_fichier_mal_nomme(tmp_path):
    import shutil

    from retraite_notionnelle.donnees.regimes import fiches_de_regimes

    source = RACINE_DONNEES / "reference" / "regimes"
    dossier = tmp_path / "reference" / "regimes"
    dossier.mkdir(parents=True)
    for nom in ("regime_general.yaml", "avts.yaml", "inventaire.yaml", "_schema.yaml"):
        shutil.copy(source / nom, dossier / nom)
    # L'ordre est celui des rangs, et non celui des noms.
    assert [c.stem for c, _ in fiches_de_regimes(tmp_path)] == ["avts", "regime_general"]
    texte = (dossier / "avts.yaml").read_text(encoding="utf-8")
    (dossier / "avts.yaml").write_text(
        texte.replace("rang: 20\n", "rang: 30  # celui du régime général\n"),
        encoding="utf-8")
    with pytest.raises(ValueError, match="déjà pris"):
        fiches_de_regimes(tmp_path)
    (dossier / "avts.yaml").unlink()
    (dossier / "avts_bis.yaml").write_text(texte, encoding="utf-8")
    with pytest.raises(ValueError, match="porte le code qui le nomme"):
        fiches_de_regimes(tmp_path)


# -- cohérence entre le catalogue et le routage ------------------------------
#
# Ce sont deux fichiers séparés — `regimes/*.yaml` dit ce qu'est un régime,
# `legislation/affiliations.yaml` dit qui y cotise — et rien ne les confrontait.
# Trois désaccords y vivaient sans bruit : un statut routé vers un régime qui
# n'existait pas encore cette année-là (la cotisation tombait alors à zéro sans
# un mot, cf. `moteur/compte.py`), cinq fiches qu'aucun statut n'atteignait, et
# deux successions désignant des régimes absents du catalogue.


def _simulateur():
    """Le simulateur de la façade : ses données lues par leurs chargeurs
    Python, les tables du moteur servies par le portage (action 161)."""
    from facade import Simulateur
    from retraite_notionnelle.config import Parametres
    return Simulateur(Parametres())


def _affiliations():
    return _simulateur().affiliations


def _rang_borne(borne: int | str) -> int:
    """Une borne d'entrée du routage en rang de mois : ``2020`` se lit janvier
    2020, ``"2023-09"`` septembre 2023."""
    from retraite_notionnelle.calendrier import DateMois
    if isinstance(borne, int):
        return DateMois(borne, 1).rang
    annee, mois = str(borne).split("-")
    return DateMois(int(annee), int(mois)).rang


def _cles_de_la_legislation(fichier: str, colonne: str) -> set[str]:
    """Les clés d'une table de ``reference/legislation/``, lues dans le fichier."""
    chemin = RACINE_DONNEES / "reference" / "legislation" / fichier
    with chemin.open(encoding="utf-8") as flux:
        lignes = (ligne for ligne in flux if not ligne.lstrip().startswith("#"))
        return {ligne[colonne] for ligne in csv.DictReader(lignes)}


def test_chaque_statut_a_sa_famille_dans_le_menu():
    """Soixante-deux statuts à la file ne se parcourent pas ; sept groupes, si.

    Chaque statut du routage porte une ``famille`` — une clé de
    ``FAMILLES_STATUT`` —, et c'est elle qui le range dans le menu du
    simulateur. Un statut sans famille tomberait hors du menu, ce que le
    chargement refuse ; ce test dit en plus qu'aucune famille n'est vide, et
    que la table des libellés n'a pas de clé que le YAML n'emploie pas.
    """
    from retraite_notionnelle.donnees.affiliations import FAMILLES_STATUT

    affiliations = _affiliations()
    par_famille = {famille: [] for famille in FAMILLES_STATUT}
    for statut in affiliations.codes:
        assert affiliations.famille(statut) in FAMILLES_STATUT, statut
        par_famille[affiliations.famille(statut)].append(statut)
    vides = [famille for famille, statuts in par_famille.items() if not statuts]
    assert not vides, f"familles sans statut : {vides}"
    # Les deux statuts les plus communs sont dans le premier groupe : c'est
    # celui qu'on voit en ouvrant le menu.
    assert par_famille["prive"][:1] and "salarie_prive_non_cadre" in par_famille["prive"]
    assert "fonctionnaire_etat" in par_famille["public"]
    assert "artisan" in par_famille["independant"]
    assert "agent_sncf" in par_famille["special"]


def test_toute_annee_routee_trouve_une_periode_de_regime(catalogue):
    """Un statut ne peut pas router vers un régime qui ne tourne pas encore.

    `Compte.taux_effectif` parcourt les lignes de cotisation de l'année : quand ce
    parcours est vide, la boucle n'ajoute rien et l'année ne porte AUCUNE
    cotisation au compte notionnel — sans exception, sans avertissement, sans
    trace dans le journal. Trois routages faisaient exactement cela : l'artisan
    de 1979 à 2005 et le commerçant de 2004 à 2005, envoyés vers un RCI créé en
    2013, et le mineur passé au privé en 2011, envoyé vers une Agirc-Arrco née
    en 2019. Vingt-sept années de complémentaire perdues pour le premier.
    """
    affiliations = _affiliations()
    manquants = []
    for statut in affiliations.codes:
        for periode in affiliations.periodes(statut):
            fin = periode["fin"]
            # Une année que tous ses régimes valident SANS COTISATION — l'activité
            # cultuelle d'avant 1979, que la CAVIMAC valide gratuitement — ne
            # porte rien au compte : elle n'a pas besoin des taux d'une période.
            regimes = set(periode["regimes"] or ())
            gratuits = set((periode.get("services_passes") or {}).get("regimes") or ())
            if regimes and regimes <= gratuits:
                continue
            for code in periode["regimes"] or ():
                regime = catalogue[code]
                if fin is None and not any(l["au"] is None for l in regime.cotisation):
                    manquants.append(
                        f"{statut}/{code} : routage ouvert vers un régime clos"
                    )
                    continue
                for annee in range(periode["debut"], (fin or 2026) + 1):
                    if not regime.de_l_annee(annee):
                        manquants.append(f"{statut}/{code} : {annee}")
                        break
    assert not manquants, "années routées sans période de régime : " + "; ".join(
        manquants
    )


def test_un_statut_ferme_dit_qui_le_releve_et_ne_route_rien_d_autre():
    """La clause du grand-père se lit dans le routage, et le formulaire s'en sert.

    Un statut dont une période porte `entres_avant` est fermé aux nouveaux
    entrants depuis cette borne : il doit nommer `releve_par`, le statut de
    droit commun, et router EXACTEMENT les mêmes régimes que lui pour qui
    entre après la fermeture — sans quoi le refus du formulaire (« choisir ce
    statut ») enverrait vers un autre calcul. Un statut ouvert ne nomme
    personne. Les bornes s'écrivent en année ou en année-mois, et rien
    d'autre.
    """
    from retraite_notionnelle.calendrier import DateMois

    affiliations = _affiliations()
    ecarts = []
    for statut in affiliations.codes:
        fermeture = affiliations.fermeture_entrants(statut)
        releve = affiliations.releve_par(statut)
        for periode in affiliations.periodes(statut):
            for cle in ("entres_avant", "entres_depuis"):
                borne = periode.get(cle)
                if borne is None:
                    continue
                if not (isinstance(borne, int)
                        or (isinstance(borne, str)
                            and len(borne) == 7 and borne[4] == "-")):
                    ecarts.append(f"{statut}.{cle} : borne illisible {borne!r}")
                _rang_borne(borne)
        if fermeture is None:
            # Un statut dont les régimes changent pour les nouveaux entrants
            # sans qu'il cesse d'exister : il doit router quelque chose à qui
            # entre après la borne, sans quoi c'est une fermeture qui ne dit
            # pas son nom.
            bornes = [periode["entres_avant"] for periode in affiliations.periodes(statut)
                      if periode.get("entres_avant") is not None]
            for borne in bornes:
                entree = DateMois.depuis_rang(_rang_borne(borne))
                if not affiliations.regimes(statut, entree.annee, entree):
                    ecarts.append(
                        f"{statut} : entré en {entree}, ne route rien — "
                        "déclarer releve_par"
                    )
            continue
        if releve is None:
            ecarts.append(f"{statut} : fermé depuis {fermeture}, sans releve_par")
            continue
        if releve not in affiliations.codes:
            ecarts.append(f"{statut} : releve_par inconnu {releve!r}")
            continue
        entree = DateMois.depuis_rang(fermeture.rang)
        for annee in range(fermeture.annee, 2027):
            attendus = affiliations.regimes(releve, annee, entree)
            obtenus = affiliations.regimes(statut, annee, entree)
            if attendus != obtenus:
                ecarts.append(
                    f"{statut}/{annee} : entré en {entree}, route {obtenus}, "
                    f"{releve} route {attendus}"
                )
                break
    assert not ecarts, "\n".join(ecarts)
    assert affiliations.fermeture_entrants("mineur") == DateMois(2010, 9)
    # Le libéral non réglementé change de régimes en 2019 sans se fermer.
    assert affiliations.fermeture_entrants("liberal_non_reglemente") is None
    assert affiliations.regimes("liberal_non_reglemente", 2020, DateMois(2018, 6)) == (
        "cnavpl", "cipav_complementaire")
    assert affiliations.regimes("liberal_non_reglemente", 2020, DateMois(2019, 1)) == (
        "regime_general", "rci")
    assert affiliations.fermeture_entrants("agent_sncf") == DateMois(2020, 1)
    assert affiliations.fermeture_entrants("salarie_prive_non_cadre") is None


def test_la_seita_ferme_a_la_promulgation_de_la_loi_du_2_juillet_1980():
    """Le régime garde ceux qui étaient là ce jour-là, et eux seuls.

    « Les agents titulaires du S.E.I.T.A., en fonctions à la date de
    promulgation de la loi n° 80-495 du 2 juillet 1980 […], sont
    obligatoirement affiliés au régime de retraite » (décret n° 62-766,
    article 107, LEGIARTI000006324542). Le routage fermait en janvier 1981, et
    prêtait le régime aux recrutés du second semestre de 1980.
    """
    from retraite_notionnelle.calendrier import DateMois
    affiliations = _affiliations()
    assert affiliations.fermeture_entrants("agent_seita") == DateMois(1980, 7)
    for annee in (1980, 1990, 2005):
        assert affiliations.regimes("agent_seita", annee, DateMois(1980, 6)) == ("seita",)
        assert affiliations.regimes("agent_seita", annee, DateMois(1980, 9)) == (
            "regime_general", "arrco", "arrco_tranche_2"), annee


def test_la_cotisation_est_celle_de_chaque_annee_et_non_une_moyenne(catalogue):
    """Le compte notionnel reçoit le taux de l'année, lu dans la table annuelle.

    La fiche du régime général porte une moyenne par période — 11,19 % de
    1972 à 1982 — quand le droit cotisait 8,75 % en 1972 et 12,9 % en 1979.
    `taux_cotisation_annuels.csv` date chaque année, et le chargeur découpe
    la période : la liquidation, elle, ne bouge pas.
    """
    from retraite_notionnelle.donnees.regimes import charger_taux_annuels

    table = charger_taux_annuels(RACINE_DONNEES)
    assert set(table) == {"regime_general", "msa_salaries", "cancava", "organic", "rsi",
                          "cavimac", "cssm_mayotte", "cps_saint_pierre_et_miquelon"}
    for regime, annees in table.items():
        assert min(annees) >= catalogue[regime].creation, regime
        assert all(0 < v["taux_cotisation_retraite"] < 0.5
                   for v in annees.values() if "taux_cotisation_retraite" in v), regime
        # Aucun trou : chaque année entre la première et la dernière est là.
        assert set(annees) == set(range(min(annees), max(annees) + 1)), regime

    general = catalogue["regime_general"]
    assert general.de_l_annee(1972)[0].taux_cotisation_retraite == pytest.approx(0.0875)
    assert general.de_l_annee(1979)[0].taux_cotisation_retraite == pytest.approx(0.129)
    assert general.de_l_annee(1979)[0].part_salariale == pytest.approx(0.047 / 0.129)
    # La cotisation déplafonnée naît le 1er février 1991 (décret n° 91-91) :
    # au 1er janvier de cette année-là elle n'existe pas encore, et 1991 porte
    # donc les 15,8 % plafonnés d'avant la réforme.
    assert general.de_l_annee(1991)[0].taux_cotisation_deplafonnee == 0.0
    assert general.de_l_annee(1991)[0].taux_cotisation_retraite == pytest.approx(0.158)
    assert general.de_l_annee(1992)[0].taux_cotisation_deplafonnee == pytest.approx(0.016)
    assert general.de_l_annee(1992)[0].taux_cotisation_retraite == pytest.approx(0.1475)
    assert general.de_l_annee(1985)[0].taux_cotisation_deplafonnee == 0.0
    # Avant 1967, la part vieillesse conventionnelle des assurances sociales,
    # datée d'après le COR : 6 + 10 de 1947 à 1958, dont 8,5/21 pour la vieillesse.
    assert general.de_l_annee(1950)[0].taux_cotisation_retraite == pytest.approx(0.16 * 8.5 / 21, abs=1e-6)
    # La liquidation se lit à la date.
    assert general.a_la_date("1972-01-01").duree_requise_trimestres == 150
    assert general.a_la_date("1979-01-01").duree_requise_trimestres == 150
    assert general.a_la_date("1994-01-01").salaire_reference == "25_meilleures_annees"
    # Une période ouverte reste ouverte, au dernier taux connu.
    assert general.cotisation[-1]["au"] is None
    assert general.a_la_date("2040-01-01") is not None
    # Avant 1980, les salariés agricoles n'ont que la série du régime général
    # faute de mieux ; à partir de 1980, ils ont la leur, lue dans leur décret.
    assert catalogue["msa_salaries"].de_l_annee(1979)[0].taux_cotisation_retraite == pytest.approx(0.129)
    assert catalogue["cancava"].de_l_annee(1973)[0].taux_cotisation_retraite == pytest.approx(0.0875)
    # Avant 1973, les années d'artisan sont des points (action 138, étape 18).
    assert not catalogue["cancava"].de_l_annee(1960)
    assert catalogue["cancava_avant_1973"].de_l_annee(1960)[0].taux_cotisation_retraite == pytest.approx(0.085)
    assert catalogue["rsi"].de_l_annee(2015)[0].taux_cotisation_deplafonnee == pytest.approx(0.0035)


def test_la_grille_des_marins_est_lue_et_le_marin_range_dans_sa_categorie(catalogue):
    """Vingt forfaits par an depuis 1948, croissants, lus au Journal officiel,
    sauf une année dont le texte n'est pas lu ; chaque montant lu porte le
    niveau de sa ligne. Le moteur prend la catégorie la plus proche du revenu,
    et ramène la grille lue la plus proche par le salaire moyen ailleurs, et
    avant 1948."""
    from retraite_notionnelle.donnees.chargement import Fiabilite
    from retraite_notionnelle.donnees.regimes import SalairesForfaitaires

    grilles = SalairesForfaitaires(RACINE_DONNEES)
    assert grilles.regimes == ("marins",)
    annees = grilles.annees("marins")
    assert annees[0] == 1948 and annees[-1] >= 2025
    assert set(annees) == set(range(annees[0], annees[-1] + 1)) - {1951}
    for annee in annees:
        grille = grilles._table["marins"][annee]
        assert [c.categorie for c in grille] == list(range(1, 21)), annee
        assert all(a.montant < b.montant for a, b in zip(grille, grille[1:])), annee
    # 2008 : 11 549,33 € pour la 1re catégorie, 59 899,76 € pour la 20e.
    forfait, categorie, fiabilite = grilles.forfait("marins", 2008, 12000.0, lambda a: 1.0)
    assert (forfait, categorie, fiabilite) == (11549.33, 1, Fiabilite.CERTIFIEE)
    forfait, categorie, _ = grilles.forfait("marins", 2008, 200000.0, lambda a: 1.0)
    assert (forfait, categorie) == (59899.76, 20)
    # 2005 : 11 023,26 € pour la 1re catégorie (arrêté du 29 décembre 2004).
    forfait, categorie, fiabilite = grilles.forfait("marins", 2005, 12000.0, lambda a: 1.0)
    assert (forfait, categorie, fiabilite) == (11023.26, 1, Fiabilite.CERTIFIEE)
    # 1949 : 60 000 anciens francs pour la 1re catégorie (décret n° 48-1709),
    # 91,47 €, au niveau haut, le décret n° 51-326 n'étant pas lu ; 1953 : la
    # grille du décret n° 53-456, qui arrondit la majoration de 23 % de la loi
    # n° 53-306, 125 280 anciens francs, certifiée.
    assert grilles.forfait("marins", 1949, 100.0, lambda a: 1.0) == (91.47, 1, Fiabilite.HAUTE)
    assert grilles.forfait("marins", 1953, 200.0, lambda a: 1.0) == (190.99, 1, Fiabilite.CERTIFIEE)
    # 1951, sans grille lue : celle de 1950, la plus ancienne des deux plus
    # proches, ramenée par l'indice fourni, estimée.
    forfait, categorie, fiabilite = grilles.forfait(
        "marins", 1951, 150.0, lambda a: {1950: 1.0, 1951: 2.0}[a])
    assert (forfait, categorie, fiabilite) == pytest.approx((182.94, 1, Fiabilite.ESTIMEE))
    assert catalogue["marins"].de_l_annee(2024)[0].assiette_grille == "marins"


def test_les_taux_d_avant_1967_sont_dates_par_convention_nommee(catalogue):
    """La part vieillesse des assurances sociales, 8,5/21 des taux que le COR
    date d'après la Cnav : 6 + 6 en 1945, 6 + 10 de 1947 à 1958, 6 + 15 en 1966."""
    general = catalogue["regime_general"]
    assert general.de_l_annee(1945)[0].taux_cotisation_retraite == pytest.approx(0.12 * 8.5 / 21, abs=1e-6)
    assert general.de_l_annee(1950)[0].taux_cotisation_retraite == pytest.approx(0.16 * 8.5 / 21, abs=1e-6)
    assert general.de_l_annee(1950)[0].part_salariale == pytest.approx(6 / 16, abs=1e-6)
    assert general.de_l_annee(1962)[0].taux_cotisation_retraite == pytest.approx(0.2025 * 8.5 / 21, abs=1e-6)
    assert general.de_l_annee(1966)[0].taux_cotisation_retraite == pytest.approx(0.085)
    assert catalogue["msa_salaries"].de_l_annee(1950)[0].taux_cotisation_retraite == pytest.approx(0.16 * 8.5 / 21, abs=1e-6)


def test_le_manifeste_dit_pourquoi_deux_series_ne_se_certifient_pas():
    """Ce que le dépôt affirme de ses deux séries non certifiées doit être écrit.

    Le régime général d'avant 1982 et les complémentaires du privé restent
    transcrits. Une session qui relit ce dépôt doit trouver, sans refaire la
    recherche, POURQUOI : l'article d'avant 1982 n'a qu'une version dans LEGI, et
    les taux des complémentaires sont dans des accords que le Journal officiel
    n'imprime pas. Les deux raisons sont dans `data/sources.yaml`, et ce test
    refuse qu'elles disparaissent.
    """
    import yaml

    manifeste = yaml.safe_load(
        (RACINE_DONNEES / "sources.yaml").read_text(encoding="utf-8"))
    par_id = {
        jeu["id"]: jeu
        for institution in manifeste["institutions"].values()
        for jeu in institution.get("jeux", [])
    }

    ancrage = par_id["ipp_taux_cotisation"]
    assert ancrage["statut_integration"] == "controle", (
        "cette source ne verse aucune valeur : elle en contrôle une autre")
    for attendu in ("79-650", "avis d'extension", "81-1013", "70-680"):
        assert attendu in ancrage["note"], attendu

    lecture = par_id["dila_legi_taux_cotisation"]
    assert lecture["statut_integration"] == "certifie"
    for attendu in ("67-803", "D. 242-4", "D. 741-35", "87-453"):
        assert attendu in lecture["note"], attendu


def test_la_retenue_des_fonctionnaires_passe_a_8_9_pour_cent_en_1989(catalogue):
    """Loi n° 89-18, article 23 : « majoré d'un point » pour les traitements
    perçus après le 31 décembre 1988.

    Et les quatre autres marches de l'article L. 61 sont datées AU 1er JANVIER,
    comme le reste du dépôt : 7,7 % au 1er août 1986 commande 1987, 7,9 % au
    1er juillet 1987 commande 1988, et la baisse à 7,85 % du 1er février 1991
    ne commande que 1992. Seule celle de 1989 tombe un 1er janvier.
    """
    for code in ("fonction_publique_etat", "cnracl", "fspoeie"):
        assert catalogue[code].de_l_annee(1986)[0].taux_cotisation_retraite == pytest.approx(0.07), code
        assert catalogue[code].de_l_annee(1987)[0].taux_cotisation_retraite == pytest.approx(0.077), code
        assert catalogue[code].de_l_annee(1988)[0].taux_cotisation_retraite == pytest.approx(0.079), code
        assert catalogue[code].de_l_annee(1989)[0].taux_cotisation_retraite == pytest.approx(0.089), code
        assert catalogue[code].de_l_annee(1990)[0].taux_cotisation_retraite == pytest.approx(0.089), code
        assert catalogue[code].de_l_annee(1991)[0].taux_cotisation_retraite == pytest.approx(0.089), code
        assert catalogue[code].de_l_annee(1992)[0].taux_cotisation_retraite == pytest.approx(0.0785), code


def test_les_taux_du_journal_officiel_sont_certifies_et_dates_au_1er_janvier(catalogue):
    """Ce que la lecture des décrets a mis dans la table annuelle.

    Article D. 242-4 du code de la sécurité sociale pour le régime général
    depuis 1982, article D. 741-35 du code rural pour les salariés agricoles
    depuis 1980 — et, avant la codification de chacun, l'article 2 des décrets
    n° 81-1013 et n° 50-444. Trois choses s'y vérifient : la date, le régime,
    et le taux qui n'est pas dans l'article.
    """
    import csv

    lignes = [
        l for l in csv.DictReader(
            ligne for ligne in
            (RACINE_DONNEES / "reference" / "regimes" / "taux_cotisation_annuels.csv")
            .read_text(encoding="utf-8").splitlines()
            if not ligne.startswith("#"))
    ]
    certifiees = {
        (l["regime"], int(l["annee"]), l["mesure"]): float(l["valeur"])
        for l in lignes if l["fiabilite"] == "certifiee"
    }
    # Les bornes de ce que la base LEGI sait dater, et rien de plus : avant
    # 1982, l'article 3 du décret n° 67-803 n'a qu'une version de quatorze ans.
    annees = {regime: sorted(a for r, a, _ in certifiees if r == regime)
              for regime in ("regime_general", "msa_salaries")}
    assert (min(annees["regime_general"]), max(annees["regime_general"])) == (1982, 2026)
    assert (min(annees["msa_salaries"]), max(annees["msa_salaries"])) == (1980, 2026)
    # Ailleurs, les taux de Mayotte : celui de l'indépendant depuis 2019
    # (décret n° 2011-2085, article 4-2), ceux du salarié depuis 2003 (décret
    # n° 2003-589, article 21, puis l'article 4 du décret de 2011,
    # `test_mayotte.py`) ; et les taux de Saint-Pierre-et-Miquelon depuis 1987,
    # que leurs arrêtés et décrets fixent (correction n° 11,
    # `test_cotisation_saint_pierre_et_miquelon.py`).
    assert sorted({(r, m) for r, a, m in certifiees
                   if r not in ("regime_general", "msa_salaries")}) == [
        ("cps_saint_pierre_et_miquelon", "part_salariale"),
        ("cps_saint_pierre_et_miquelon", "part_salariale_deplafonnee"),
        ("cps_saint_pierre_et_miquelon", "taux_deplafonne"),
        ("cps_saint_pierre_et_miquelon", "taux_plafonne"),
        ("cssm_mayotte", "part_salariale"),
        ("cssm_mayotte", "part_salariale_deplafonnee"),
        ("cssm_mayotte", "taux_deplafonne"),
        ("cssm_mayotte", "taux_deplafonne_non_salarie"),
        ("cssm_mayotte", "taux_plafonne"),
        ("cssm_mayotte", "taux_plafonne_non_salarie")]
    assert min(a for r, a, _ in certifiees if r == "cps_saint_pierre_et_miquelon") == 1987
    assert min(a for r, a, m in certifiees
               if r == "cssm_mayotte" and m.endswith("_non_salarie")) == 2019
    assert min(a for r, a, m in certifiees
               if r == "cssm_mayotte" and not m.endswith("_non_salarie")) == 2003

    # LA DATE. La hausse du 30 juillet 1986 ne commande que 1987.
    assert certifiees[("regime_general", 1986, "taux_plafonne")] == pytest.approx(0.139)
    assert certifiees[("regime_general", 1987, "taux_plafonne")] == pytest.approx(0.146)
    # LE TAUX QUI N'EST PAS DANS L'ARTICLE. Le décret n° 87-453 du 29 juin 1987
    # a relevé la part salariale de 0,2 point du 1er juillet 1987 au 30 juin
    # 1988 sans réécrire D. 242-4 : au 1er janvier 1988 elle vaut 6,6 %.
    assert certifiees[("regime_general", 1988, "taux_plafonne")] == pytest.approx(0.148)
    assert certifiees[("msa_salaries", 1988, "taux_plafonne")] == pytest.approx(0.138)
    # LE RÉGIME. L'employeur agricole a payé un point de moins que celui du
    # privé jusqu'en 2013 ; depuis 2014, D. 741-35 renvoie à D. 242-4.
    assert certifiees[("msa_salaries", 1984, "taux_plafonne")] == pytest.approx(0.129)
    assert certifiees[("regime_general", 1984, "taux_plafonne")] == pytest.approx(0.139)
    assert certifiees[("msa_salaries", 2013, "taux_plafonne")] == pytest.approx(0.1416)
    for annee in range(2014, 2027):
        assert (certifiees[("msa_salaries", annee, "taux_plafonne")]
                == certifiees[("regime_general", annee, "taux_plafonne")]), annee
    # Et le catalogue sert bien ces taux-là.
    assert catalogue["msa_salaries"].de_l_annee(1984)[0].taux_cotisation_retraite == pytest.approx(0.129)
    assert catalogue["msa_salaries"].de_l_annee(2020)[0].taux_cotisation_retraite == pytest.approx(0.1545)


def test_tout_regime_du_catalogue_est_route_ou_declare(catalogue):
    """Une fiche que personne n'atteint est une fiche jamais calculée.

    Cinq l'étaient. Trois ont reçu leur statut — SEITA, port de Strasbourg,
    chemins de fer secondaires ; les deux autres sont nommées, avec leur
    raison, sous `regimes_sans_affiliation`. Le silence n'est plus une option :
    une sixième fiche orpheline fait échouer ce test.
    """
    affiliations = _affiliations()
    routes = {
        code
        for statut in affiliations.codes
        for periode in affiliations.periodes(statut)
        for code in periode["regimes"] or ()
    }
    declares = set(affiliations.hors_routage)
    orphelins = {r.code for r in catalogue} - routes - declares
    assert not orphelins, (
        "régimes qu'aucune affiliation n'atteint et que rien ne déclare : "
        + ", ".join(sorted(orphelins))
    )
    assert not (declares & routes), (
        "déclarés hors routage mais pourtant routés : "
        + ", ".join(sorted(declares & routes))
    )
    for code, raison in affiliations.hors_routage.items():
        assert code in catalogue, f"{code} déclaré hors routage mais absent"
        assert len(raison.split()) >= 10, f"{code} : raison trop courte pour être une raison"


@pytest.mark.skipif(shutil.which("node") is None,
                    reason="node absent : le lecteur PDF ne tourne pas sans lui")
def test_le_lecteur_pdf_ne_colle_pas_les_pages_entre_elles():
    """Deux pages, deux lignes — et non une seule qui les empile.

    Chaque page d'un PDF a son propre repère : l'ordonnée 700 y désigne le même
    endroit de la feuille, page 1 comme page 60. `lignes_pdf` regroupait ses
    fragments sur la SEULE ordonnée, si bien que la ligne du haut de chaque
    page du document se retrouvait collée à celle de toutes les autres. Sur un
    document d'une page le défaut est invisible ; sur la chronologie de la
    CARMF, cent pages de tableaux, il rendait huit lignes pour cent
    quatre-vingt mille caractères — et l'on en concluait que la mise en page
    « ne se reconstituait pas ». Elle se reconstitue : c'était le lecteur qui
    empilait les pages.
    """
    import sys
    from pathlib import Path as _Path

    sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "scripts" / "fetch"))
    from lecture_pdf import lignes_pdf

    def flux(texte: str) -> bytes:
        corps = f"BT /F1 12 Tf 100 700 Td ({texte}) Tj ET".encode("latin-1")
        return (b"<< /Length %d >>\nstream\n" % len(corps)) + corps + b"\nendstream"

    # Deux flux distincts, MÊME ordonnée : c'est exactement le cas que le
    # lecteur confondait.
    pdf = (b"%PDF-1.4\n"
           + b"1 0 obj\n" + flux("PAGE UN") + b"\nendobj\n"
           + b"2 0 obj\n" + flux("PAGE DEUX") + b"\nendobj\n"
           + b"trailer\n<< >>\n%%EOF\n")

    lignes = lignes_pdf(pdf)
    assert lignes == ["PAGE UN", "PAGE DEUX"], lignes


@pytest.mark.skipif(shutil.which("node") is None,
                    reason="node absent : le lecteur PDF ne tourne pas sans lui")
def test_le_lecteur_pdf_applique_l_echelle_de_la_matrice_de_texte():
    """« 9 0 0 9 … Tm » ne pose pas une position mais un REPÈRE.

    Les décalages `Td` qui suivent sont exprimés dans ce repère, pas en points
    de la page : les additionner tels quels écrase les interlignes d'un facteur
    neuf. Des lignes distantes de 14,4 points sur la feuille se retrouvaient
    alors à 1,6 l'une de l'autre, donc sous la tolérance de regroupement, donc
    fondues en une seule. C'est ce qui rendait illisibles les tableaux de la
    chronologie de la CARMF : trente-six lignes ramenées à quatre.
    """
    import sys
    from pathlib import Path as _Path

    sys.path.insert(0, str(_Path(__file__).resolve().parents[1] / "scripts" / "fetch"))
    from lecture_pdf import lignes_pdf

    # Deux lignes séparées de 1,6 dans un repère d'échelle 9 : 14,4 points sur
    # la feuille, bien au-delà de la tolérance de 3.
    corps = (b"BT /F1 1 Tf 9 0 0 9 80 700 Tm (PREMIERE) Tj "
             b"0 -1.6 Td (SECONDE) Tj ET")
    entete = b"%PDF-1.4\n1 0 obj\n<< /Length " + str(len(corps)).encode()
    pdf = (entete + b" >>\nstream\n" + corps
           + b"\nendstream\nendobj\ntrailer\n<< >>\n%%EOF\n")

    assert lignes_pdf(pdf) == ["PREMIERE", "SECONDE"], lignes_pdf(pdf)


def test_la_cavimac_ne_derive_jamais_du_regime_general(catalogue):
    """Le régime des cultes n'a aucun taux à lui, et ne doit pas en prendre un.

    R. 382-89 : « le taux de la cotisation d'assurance vieillesse des assurés
    est celui de la cotisation mise à la charge des salariés affiliés au régime
    général » ; R. 382-90 dit la même chose de la congrégation pour la part
    employeur. La fiche RECOPIE donc des chiffres qui appartiennent à une autre
    fiche — et une recopie qu'on ne surveille pas finit par diverger, le jour
    où le régime général est corrigé et pas celle-ci. Ce test est la
    surveillance : il relit les deux fiches année par année.
    """
    cultes = catalogue["cavimac"]
    general = catalogue["regime_general"]
    for annee in range(cultes.cotisation[0]["du"], 2027):
        chez_cultes = next(iter(cultes.de_l_annee(annee)), None)
        chez_general = next(iter(general.de_l_annee(annee)), None)
        assert chez_cultes is not None, annee
        assert chez_general is not None, annee
        assert chez_cultes.taux_cotisation_retraite == chez_general.taux_cotisation_retraite, (
            f"{annee} : cultes {chez_cultes.taux_cotisation_retraite}, "
            f"régime général {chez_general.taux_cotisation_retraite}"
        )
        assert chez_cultes.part_salariale == chez_general.part_salariale, (
            f"{annee} : cultes {chez_cultes.part_salariale}, "
            f"régime général {chez_general.part_salariale}"
        )


def test_l_assiette_forfaitaire_suppose_un_repere(catalogue):
    """Sans repère, `assiette_forfaitaire` mettrait l'assiette à zéro.

    `repere_assiette` renvoie 0 quand la fiche ne porte ni repère en heures de
    SMIC ni borne haute d'assiette. Le drapeau remplaçant l'assiette par le
    repère sans condition, une fiche mal réglée ne prélèverait plus rien.
    """
    for regime in catalogue:
        for ligne in regime.cotisation:
            if not ligne["assiette_forfaitaire"]:
                continue
            borne_haute = BORNES_ASSIETTE.get(ligne["assiette"], (0.0, None))[1]
            assert ligne["assiette_repere_smic"] or borne_haute, (
                f"{regime.code} {ligne['du']} : assiette forfaitaire sans repère"
            )


def test_toute_assiette_ecrite_dans_une_fiche_est_une_assiette_connue(catalogue):
    """Une étiquette d'assiette inconnue vaut « le revenu entier, sans plafond ».

    `bornes_assiette_en_pass` lit `BORNES_ASSIETTE.get(assiette, (0.0, None))` :
    une faute de frappe dans une fiche ne lève rien, elle déplafonne. Le
    paramétrage le plus prudent — écrire une tranche — devient alors le plus
    dangereux, et le régime prélève sur tout le revenu sans que rien ne le dise.

    Le schéma énumère les valeurs autorisées ; ce test vérifie qu'il dit la même
    chose que le moteur, et que les fiches s'y tiennent.
    """
    import yaml

    from retraite_notionnelle.donnees.regimes import BORNES_ASSIETTE

    schema = yaml.safe_load(
        (RACINE_DONNEES / "reference" / "regimes" / "_schema.yaml")
        .read_text(encoding="utf-8")
    )
    declarees = set(schema["champs_periode"]["assiette"]["valeurs"])
    assert declarees == set(BORNES_ASSIETTE), (
        "le schéma et le moteur ne connaissent pas les mêmes assiettes : "
        f"{declarees ^ set(BORNES_ASSIETTE)}"
    )
    for regime in catalogue:
        for ligne in regime.cotisation:
            assert ligne["assiette"] in BORNES_ASSIETTE, (
                f"{regime.code} {ligne['du']} : assiette « {ligne['assiette']} » "
                "inconnue du moteur, donc déplafonnée sans le dire"
            )


def test_tout_regime_en_points_sait_convertir_ses_points(catalogue):
    """Un régime en points sans barème ni rendement sert une pension NULLE.

    `Rendements.rendement` renvoie `0.0` pour un régime que
    `regimes/rendements_points.csv` ne couvre pas — pas une exception, zéro.
    Un régime en points a donc besoin de l'une de ces trois choses, sans quoi
    le scénario 1 lui compte des cotisations et ne lui rend rien :

    * un prix d'achat et une valeur de service dans `valeurs_point.csv` ;
    * un barème en points (`points_maximum`), pour les régimes dont le
      règlement attribue un nombre de points plutôt qu'un prix ;
    * un barème NOMMÉ (`bareme_points`), dont la formule vit dans le moteur ;
    * les cent points par trimestre validé (`points_par_trimestre_valide`) ;
    * le barème d'un AUTRE régime (`points_de`), pour une tranche que tous les
      affiliés ne cotisent pas et qui forme une fiche à part ;
    * à défaut, une ligne de rendement instantané, qui s'assume approximative.

    Les régimes HORS RÉPARTITION sont dispensés : leur pension est servie dans
    un compartiment à part, à l'identique dans les cinq scénarios.
    """
    import csv

    def _codes(fichier: str) -> set[str]:
        chemin = RACINE_DONNEES / "reference" / "regimes" / fichier
        with chemin.open(encoding="utf-8") as flux:
            lignes = (l for l in flux if not l.lstrip().startswith("#"))
            return {ligne["regime"] for ligne in csv.DictReader(lignes)}

    avec_point = _codes("valeurs_point.csv")
    avec_rendement = _codes("rendements_points.csv")
    muets = []
    for regime in catalogue:
        if regime.hors_repartition:
            continue
        if not any(l["type_calcul"] == "points" for l in regime.structure):
            continue
        if any(l["points_maximum"] is not None for l in regime.cotisation):
            continue
        if (any(l["bareme_points"] or l["points_par_trimestre_valide"] is not None
                for l in regime.cotisation)
                or any(l["valeur_point_euros"] is not None for l in regime.servi)):
            continue
        # Le barème emprunté à un autre régime compte, à condition que celui-là
        # en ait un : c'est le cas de la tranche 2 de l'Arrco, dont les points
        # sont des points Arrco.
        empruntes = {l["points_de"] for l in regime.structure if l["points_de"]}
        if empruntes and empruntes <= (avec_point | avec_rendement):
            continue
        if regime.code in avec_point or regime.code in avec_rendement:
            continue
        muets.append(regime.code)
    assert not muets, (
        "régimes en points qui serviraient une pension nulle sans le dire : "
        + ", ".join(sorted(muets))
    )


def test_deux_complementaires_du_prive_ne_couvrent_pas_la_meme_part(catalogue):
    """Un salarié ne cotise pas deux fois sur la même part de son salaire.

    L'Arrco et l'Agirc se partagent le salaire d'un cadre : l'Arrco jusqu'au
    plafond, l'Agirc au-dessus. La tranche 2 de l'Arrco, d'un à trois plafonds,
    n'est due QUE par les non-cadres — et elle avait été écrite dans la fiche
    `arrco`, que l'affiliation donne aussi aux cadres. Le modèle servait donc au
    cadre deux pensions sur la même part de salaire : à deux plafonds de
    rémunération, 8 374 € par an qu'aucun régime ne lui devait.

    Le contrôle ne vaut que pour la famille `complementaire_prive`, où tous les
    régimes sont du même étage. Ailleurs, un régime de BASE et le
    complémentaire de sa section couvrent légitimement la même part — c'est même
    la règle chez les libéraux et les non-salariés.
    """
    from retraite_notionnelle.donnees.regimes import BORNES_ASSIETTE

    affiliations = _affiliations()
    #: Assiettes qui ne se comparent pas en plafonds : elles découpent la
    #: rémunération autrement (primes, traitement indiciaire, forfait).
    sans_borne = {"hors_primes", "primes_uniquement", "sans_objet", "forfaitaire"}
    doublons = []
    for statut in affiliations.codes:
        for annee in range(1930, 2027):
            tranches = []
            for code in affiliations.regimes(statut, annee):
                if code not in catalogue:
                    continue
                regime = catalogue[code]
                if regime.famille != "complementaire_prive":
                    continue
                for periode in regime.de_l_annee(annee):
                    if periode.assiette in sans_borne:
                        continue
                    basse, haute = BORNES_ASSIETTE[periode.assiette]
                    tranches.append((code, basse, 99.0 if haute is None else haute))
            for indice, premiere in enumerate(tranches):
                for seconde in tranches[indice + 1:]:
                    if premiere[0] == seconde[0]:
                        continue
                    bas = max(premiere[1], seconde[1])
                    haut = min(premiere[2], seconde[2])
                    if haut - bas > 1e-9:
                        doublons.append(
                            f"{statut} {annee} : {premiere[0]} et {seconde[0]} "
                            f"couvrent tous deux [{bas}–{haut}] plafonds"
                        )
    assert not doublons, "\n".join(sorted(set(doublons))[:8])


def test_toute_succession_designe_un_regime_du_catalogue(catalogue):
    """`succede_a` et `integre_dans` ne peuvent pas pointer dans le vide.

    Le RCI déclarait succéder au complémentaire des artisans et au NRCI — deux
    codes absents du catalogue. La fiche disait donc juste ce que les données
    ne portaient pas.
    """
    pendantes = []
    for regime in catalogue:
        for code in regime.succede_a:
            if code not in catalogue:
                pendantes.append(f"{regime.code}.succede_a -> {code}")
        if regime.integre_dans is not None and regime.integre_dans not in catalogue:
            pendantes.append(f"{regime.code}.integre_dans -> {regime.integre_dans}")
    assert not pendantes, "successions vers un régime absent : " + "; ".join(pendantes)


# -- mortalité ---------------------------------------------------------------


def test_calibration_reproduit_les_esperances_publiees(mortalite, esperances):
    """Là où la loi est seule, elle doit retomber sur ses cibles.

    C'est le cas des années projetées, pour lesquelles aucun quotient n'est
    observé. La loi paramétrique y décrivait seule toute la plage d'âges
    jusqu'au 7 octobre 2026 ; les quotients projetés de l'INSEE l'y ont
    remplacée, mais elle y reste calibrée, pour 2025, que rien ne couvre, et
    pour qu'une table sans quotients projetés rende encore un résultat. Les
    cibles sont relues dans le fichier de référence plutôt que recopiées ici :
    c'est la source qui fait foi, et une recertification ne doit pas demander de
    retoucher le test.

    Pour les années OBSERVÉES, la loi ne décrit plus que la queue de la table,
    au-dessus du dernier âge publié : son espérance à 60 ans n'a plus de sens en
    propre, et c'est la table raccordée qu'il faut interroger — ce que fait
    ``test_les_tables_observees_reproduisent_les_esperances_publiees``.
    """
    for annee, sexe in [(2030, "H"), (2030, "F"), (2050, "H"), (2070, "F")]:
        loi = mortalite.loi(annee, sexe)
        assert loi.esperance(60) == pytest.approx(esperances[(annee, sexe, "e60")], abs=0.05)
        assert loi.esperance(65) == pytest.approx(esperances[(annee, sexe, "e65")], abs=0.05)


def test_la_table_du_modele_reproduit_les_esperances_publiees(esperances):
    """Le même contrôle, sur la table que le modèle et le site LISENT.

    La fixture ``mortalite`` recalibre tout, sans la mémoire sur disque : elle
    validait une loi que personne n'utilisait. Jusqu'au 23 septembre 2026, la
    table servie gardait pour 2025 à 2080 des lois calées sur d'anciennes
    projections — l'espérance à 65 ans d'une femme en 2040 y valait 25,2 ans
    quand l'INSEE en projette 24,1 —, et ce test-ci l'aurait dit. Il porte sur
    toutes les années projetées, pas sur quatre.
    """
    production = DonneesMortalite(RACINE_DONNEES)
    ecarts = []
    for (annee, sexe, mesure), cible in sorted(esperances.items()):
        if annee < 2026 or mesure not in ("e60", "e65"):
            continue
        age = 60 if mesure == "e60" else 65
        obtenue = production.loi(annee, sexe).esperance(age)
        if abs(obtenue - cible) > 0.05:
            ecarts.append((annee, sexe, mesure, round(obtenue, 2), cible))
    assert not ecarts, ecarts[:10]


def test_la_memoire_des_calibrations_est_a_jour():
    """Chaque loi mémorisée porte l'empreinte des données d'aujourd'hui.

    ``data/derive/calibrations_mortalite.json`` est indexé sur « année|sexe » :
    rien ne le liait aux cibles dont ses lois sont tirées, et il a survécu au
    remplacement des projections d'espérance de vie. Chaque entrée porte
    désormais l'empreinte de ses entrées ; une empreinte qui ne correspond plus
    est une loi périmée. S'il échoue : ``python scripts/construire_donnees.py``.
    """
    import json

    chemin = RACINE_DONNEES / "derive" / "calibrations_mortalite.json"
    table = json.loads(chemin.read_text(encoding="utf-8"))
    modele = DonneesMortalite(RACINE_DONNEES, cache_disque=False)
    attendues = {
        f"{annee}|{sexe}"
        for sexe in DonneesMortalite.SEXES
        for annee in range(modele._e60[sexe].premiere_annee,
                           modele._e60[sexe].derniere_annee + 1)
    }
    assert set(table) == attendues
    perimees = [
        cle for cle, entree in table.items()
        if len(entree) != 3
        or entree[2] != modele.empreinte(int(cle.split("|")[0]), cle.split("|")[1])
    ]
    assert not perimees, perimees[:10]


def test_les_quotients_projetes_remplacent_la_loi_aux_annees_projetees(mortalite):
    """De 2026 à 2125, le modèle lit la table de l'INSEE âge par âge.

    La loi de Gompertz-Makeham, calée sur deux espérances, y rendait la durée
    de service à 60 et 65 ans, mais pas la forme de la mortalité : elle faisait
    vivre les très vieux trop longtemps (action 138, étape 7). Au-delà de 2125,
    ce sont les quotients de 2125 ; en 2025, que ni l'observation ni la
    projection ne couvrent, la loi garde la main.
    """
    projetes = mortalite._quotients_projetes
    assert mortalite.annees_projetees == (2026, 2125)
    for annee, sexe, age in ((2026, "F", 64), (2050, "H", 70), (2125, "F", 95)):
        assert mortalite.survie_annuelle(age, annee, sexe) == pytest.approx(
            1 - projetes[(annee, sexe)][age]), (annee, sexe, age)
    assert mortalite.survie_annuelle(90, 2140, "H") == pytest.approx(
        1 - projetes[(2125, "H")][90])
    assert mortalite.survie_annuelle(70, 2025, "H") == pytest.approx(
        mortalite.loi(2025, "H").survie(70.0, 1.0))


def test_l_annee_sans_table_est_declaree_dans_la_fiche_du_diviseur(mortalite):
    """Une année qu'Eurostat ne publie pas encore et que la projection de
    l'INSEE ne couvre pas, la loi la tient seule, à tous les âges : 2025, le
    19 octobre 2026. Le classement du 9 octobre range l'écart au léger, que la
    coupe du 14 déclare sans le faire (action 138, étape 7) : la fiche du
    diviseur le dit tant que l'année reste sans table, et plus du tout après."""
    from retraite_notionnelle.noyau import carte

    derniere_observee = max(annee for annee, _ in mortalite._quotients_observes)
    sans_table = list(range(derniere_observee + 1, mortalite.annees_projetees[0]))
    fiche = carte.fiches_de_la_theorie()["coefficient_de_conversion"]
    declarees = [a["ecart"] for a in fiche.get("approximations") or []
                 if "Gompertz-Makeham seule" in a["ecart"]]
    if not sans_table:
        assert declarees == [], "l'année a sa table : l'approximation est à retirer"
    else:
        assert len(declarees) == 1, f"{sans_table} sans table, et la fiche ne le dit pas"
        assert all(str(annee) in declarees[0] for annee in sans_table), sans_table


def test_la_table_projetee_reproduit_les_esperances_publiees(mortalite, esperances):
    """Le contrôle du récupérateur, refait sur la table que le modèle LIT.

    L'INSEE indexe ses quotients par âge atteint dans l'année, et le modèle
    lit des âges exacts : la conversion doit rendre, à 60 et 65 ans, les
    espérances que l'INSEE publie sous chaque table, chaque année projetée.
    Elle les rend à deux centièmes d'année près.
    """
    ecarts = []
    for annee in range(2026, 2126):
        for sexe in ("H", "F"):
            for age in (60, 65):
                obtenue = _esperance_de_la_table_lue(mortalite, age, annee, sexe)
                publiee = esperances[(annee, sexe, f"e{age}")]
                if abs(obtenue - publiee) > 0.05:
                    ecarts.append((annee, sexe, age, round(obtenue, 3), publiee))
    assert not ecarts, ecarts[:10]


@pytest.fixture(scope="module")
def variantes() -> dict[str, DonneesMortalite]:
    """Les tables des hypothèses d'espérance de vie basse et haute."""
    return {hypothese: DonneesMortalite(RACINE_DONNEES, cache_disque=False,
                                        hypothese=hypothese)
            for hypothese in ("basse", "haute")}


@pytest.fixture(scope="module")
def esperances_variantes() -> dict[tuple[str, int, str, str], float]:
    """Les espérances publiées sous les hypothèses basse et haute, relues
    telles quelles, clé (hypothèse, année, sexe, mesure)."""
    import csv

    chemin = RACINE_DONNEES / "reference" / "mortalite" / "esperances_vie_variantes.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = (l for l in flux if not l.lstrip().startswith("#"))
        return {(l["hypothese"], int(l["annee"]), l["sexe"], l["mesure"]): float(l["valeur"])
                for l in csv.DictReader(lignes)}


def test_les_variantes_reproduisent_leurs_esperances_publiees(variantes, esperances_variantes):
    """Le contrôle du récupérateur, refait sur les tables que le modèle lit
    sous les hypothèses basse et haute : à 60 et 65 ans, chaque année
    projetée, les espérances que l'INSEE publie sous la même feuille, à
    0,05 an près (action 138, étape 7)."""
    ecarts = []
    for hypothese, mortalite_variante in variantes.items():
        assert mortalite_variante.annees_projetees == (2026, 2125)
        for annee in range(2026, 2126):
            for sexe in ("H", "F"):
                for age in (60, 65):
                    obtenue = _esperance_de_la_table_lue(mortalite_variante, age, annee, sexe)
                    publiee = esperances_variantes[(hypothese, annee, sexe, f"e{age}")]
                    if abs(obtenue - publiee) > 0.05:
                        ecarts.append((hypothese, annee, sexe, age, round(obtenue, 3), publiee))
    assert not ecarts, ecarts[:10]


def test_les_variantes_ne_changent_que_les_annees_projetees(
        mortalite, variantes, esperances, esperances_variantes):
    """Sous les trois hypothèses, la même mortalité jusqu'en 2025 : l'observé,
    et la loi de 2025. Ensuite, chaque année et à 60 comme à 65 ans, la basse
    sous la centrale, elle-même sous la haute ; et, en 2070, l'espérance à la
    naissance de la basse et de la haute à trois ans de celle de la centrale,
    comme l'INSEE l'écrit (Insee Première n° 2108, juin 2026)."""
    for mortalite_variante in variantes.values():
        for annee, sexe, age in ((1990, "H", 70), (2024, "F", 64), (2025, "H", 70),
                                 (2025, "F", 100)):
            assert mortalite_variante.survie_annuelle(age, annee, sexe) == \
                mortalite.survie_annuelle(age, annee, sexe), (annee, sexe, age)
    for annee in range(2026, 2126):
        for sexe in ("H", "F"):
            for mesure in ("e60", "e65"):
                assert (esperances_variantes[("basse", annee, sexe, mesure)]
                        < esperances[(annee, sexe, mesure)]
                        < esperances_variantes[("haute", annee, sexe, mesure)]), \
                    (annee, sexe, mesure)
    for sexe in ("H", "F"):
        centrale = esperances[(2070, sexe, "e0")]
        assert esperances_variantes[("basse", 2070, sexe, "e0")] == pytest.approx(
            centrale - 3.0, abs=0.01)
        assert esperances_variantes[("haute", 2070, sexe, "e0")] == pytest.approx(
            centrale + 3.0, abs=0.01)


def test_la_pyramide_suit_l_hypothese_d_esperance_de_vie():
    """Sous les trois hypothèses, la même pyramide jusqu'en 2025 ; ensuite,
    chaque année, moins de 65 ans ou plus sous la basse que sous la centrale,
    et plus sous la haute, l'écart croissant d'une décennie à l'autre ; les
    moins de 65 ans bougent à peine (action 138, étape 7). Une hypothèse
    inconnue est refusée, une variante dont la pyramide manque aussi."""
    pyramides = {h: Population(RACINE_DONNEES, h) for h in ("basse", "centrale", "haute")}
    for annee, age in ((1990, 70), (2023, 90), (2025, 100), (2025, 50)):
        assert len({p.effectif(age, annee) for p in pyramides.values()}) == 1, (annee, age)
    assert len({p.actifs(2025) for p in pyramides.values()}) == 1
    ecarts = []
    for annee in range(2026, 2071):
        basse, centrale, haute = (pyramides[h].effectif_tranche(65, 104, annee)
                                  for h in ("basse", "centrale", "haute"))
        assert basse < centrale < haute, annee
        ecarts.append(haute - basse)
        jeunes = [pyramides[h].effectif_tranche(50, 64, annee) for h in pyramides]
        assert max(jeunes) / min(jeunes) < 1.02, annee
    assert ecarts[::10] == sorted(ecarts[::10])
    with pytest.raises(ValueError, match="inconnue"):
        Population(RACINE_DONNEES, "moyenne")


def test_la_pyramide_suit_la_fecondite_et_les_migrations():
    """Sous la fécondité basse ou haute, la pyramide des 50 ans et plus est
    celle du central, et les 20-64 ans n'en diffèrent qu'à partir de 2046 ;
    sous les migrations, l'une et l'autre diffèrent dès 2026, et les arrivées
    tardives aussi (action 138, étape 7). Deux composantes croisées, que
    l'INSEE ne publie pas, sont refusées."""
    centrale = Population(RACINE_DONNEES)
    pyramides = {d: Population(RACINE_DONNEES, demographie=d)
                 for d in VARIANTES_DEMOGRAPHIQUES}
    for nom in ("fecondite_basse", "fecondite_haute"):
        pyramide = pyramides[nom]
        assert all(pyramide.effectif(age, annee) == centrale.effectif(age, annee)
                   for annee in (2030, 2070) for age in (50, 65, 90))
        assert pyramide.facteur_actifs(2045) == 1.0
    assert (pyramides["fecondite_basse"].facteur_actifs(2070) < 1.0
            < pyramides["fecondite_haute"].facteur_actifs(2070))
    for annee in (2026, 2050, 2070):
        basse, haute = pyramides["migrations_basse"], pyramides["migrations_haute"]
        assert basse.facteur_actifs(annee) < 1.0 < haute.facteur_actifs(annee)
        assert (basse.effectif_tranche(65, 104, annee)
                < centrale.effectif_tranche(65, 104, annee)
                < haute.effectif_tranche(65, 104, annee)), annee
    assert {p.facteur_actifs(2025) for p in pyramides.values()} == {1.0}
    manques = {d: 1.0 - ArriveesTardives(RACINE_DONNEES, d).completude(1990)
               for d in ("migrations_basse", "centrale", "fecondite_haute",
                         "migrations_haute")}
    assert manques["fecondite_haute"] == manques["centrale"]
    assert manques["migrations_basse"] < manques["centrale"] < manques["migrations_haute"]
    with pytest.raises(ValueError, match="une composante"):
        Population(RACINE_DONNEES, "haute", "migrations_haute")
    with pytest.raises(ValueError, match="inconnue"):
        Population(RACINE_DONNEES, demographie="guerre")


def test_la_pyramide_commence_a_48_ans_l_age_ou_part_le_militaire():
    """Le militaire de la grille du coût, radié à 48 ans et demi (action 152),
    part l'année de ses 48 ans : la pyramide, qui compte les retraités,
    commence à cet âge, et non plus à 50 ans (action 138, étape 3). Ses
    effectifs sont ceux de l'onglet ``population`` des classeurs de l'INSEE :
    au 1er janvier 2024, 830 132 personnes de 48 ans et 871 081 de 49 ans au
    scénario central ; 870 848 et 912 473 au 1er janvier 2023, observées ; à 48
    ans en 2070, 844 389 sous l'espérance de vie basse, 851 238 sous la haute,
    781 506 sous les migrations basses, 915 255 sous les hautes, et 848 380
    sous la fécondité, comme au central."""
    centrale = Population(RACINE_DONNEES)
    assert AGE_MINIMAL == 48
    assert (centrale.effectif(48, 2024), centrale.effectif(49, 2024)) == (830132, 871081)
    assert (centrale.effectif(48, 2023), centrale.effectif(49, 2023)) == (870848, 912473)
    assert centrale.effectif(47, 2024) == 0.0
    assert centrale.effectif(48, 2070) == 848380
    for hypothese, attendu in (("basse", 844389), ("haute", 851238)):
        assert Population(RACINE_DONNEES, hypothese).effectif(48, 2070) == attendu
    for demographie, attendu in (("migrations_basse", 781506), ("migrations_haute", 915255),
                                 ("fecondite_basse", 848380), ("fecondite_haute", 848380)):
        assert Population(RACINE_DONNEES, demographie=demographie).effectif(
            48, 2070) == attendu, demographie


def test_une_pyramide_de_variante_absente_est_refusee(tmp_path):
    import shutil

    macro = tmp_path / "reference" / "macro"
    macro.mkdir(parents=True)
    for nom in ("population_par_age.csv", "population_active.csv"):
        shutil.copy(RACINE_DONNEES / "reference" / "macro" / nom, macro)
    assert Population(tmp_path).hypothese_esperance_vie == "centrale"
    with pytest.raises(ValueError, match="aucune pyramide"):
        Population(tmp_path, "haute")


def test_esperance_decroit_avec_l_age(mortalite):
    precedente = None
    for age in (55, 60, 65, 70, 75):
        actuelle = mortalite.esperance_residuelle(age, 2026)
        if precedente is not None:
            assert actuelle < precedente
        precedente = actuelle


def test_table_de_generation_donne_plus_que_table_du_moment(mortalite):
    """La longévité progresse : ignorer la génération sous-estime la durée servie."""
    moment = mortalite.esperance_residuelle(62, 2026, generation=False)
    generation = mortalite.esperance_residuelle(62, 2026, generation=True)
    assert generation > moment


def test_esperance_progresse_dans_le_temps(mortalite):
    assert (mortalite.esperance_residuelle(65, 2020, generation=False)
            > mortalite.esperance_residuelle(65, 1960, generation=False))


def test_courbe_de_survie_est_decroissante(mortalite):
    courbe = mortalite.courbe_survie(60.0, 2020, "H")
    assert courbe[0] == pytest.approx(1.0)
    assert all(courbe[t] >= courbe[t + 1] for t in range(len(courbe) - 1))


def test_femmes_vivent_plus_longtemps_que_hommes(mortalite):
    assert (mortalite.esperance_residuelle(65, 2020, "F")
            > mortalite.esperance_residuelle(65, 2020, "H"))


def test_unisexe_est_entre_les_deux_sexes(mortalite):
    unisexe = mortalite.esperance_residuelle(65, 2020, None)
    homme = mortalite.esperance_residuelle(65, 2020, "H")
    femme = mortalite.esperance_residuelle(65, 2020, "F")
    assert homme < unisexe < femme


def test_une_population_reproduit_l_esperance_que_son_regime_publie(mortalite):
    """La variante de l'action 14 : un facteur sur la force de mortalité, calé
    sur la table du moment de l'année observée, qui rend à la population
    l'espérance à 65 ans que son régime publie — et rien d'autre.

    Le Service des retraites de l'État donne 24,68 ans aux femmes et 21,16 aux
    hommes de ses pensionnés civils en 2024, un an de plus que l'INSEE à la
    population générale. Le facteur est donc inférieur à un — on vit plus
    longtemps —, et il est le même pour toutes les années, ce qui est une
    hypothèse et non une observation.
    """
    assert "fonctionnaires_civils_etat" in mortalite.populations
    for sexe in mortalite.SEXES:
        annee, publiee = mortalite.esperance_publiee("fonctionnaires_civils_etat", sexe)
        reproduite = mortalite.esperance_residuelle(
            65, annee, sexe, generation=False, population="fonctionnaires_civils_etat",
        )
        assert reproduite == pytest.approx(publiee, abs=0.01), sexe
        generale = mortalite.esperance_residuelle(65, annee, sexe, generation=False)
        assert publiee > generale, sexe
        assert 0.5 < mortalite.facteur_population("fonctionnaires_civils_etat", sexe) < 1.0
    # La population générale n'a pas bougé : ``None`` est la table de toujours.
    assert (mortalite.courbe(64, 2040.0, None, True, None)
            == mortalite.courbe(64, 2040.0, None, True))
    with pytest.raises(KeyError, match="population inconnue"):
        mortalite.esperance_residuelle(65, 2024, "H", population="cadres")


#: L'espérance de vie de 2017 à 62, 65, 70, 75, 80 et 85 ans des retraités du
#: régime général, par type de pension et par sexe, que la Cnav publie (Goujon,
#: Cadr'@ge n° 40, juin 2019, données chiffrées du graphique 2).
AGES_CADRAGE_40 = (62, 65, 70, 75, 80, 85)
ESPERANCES_CADRAGE_40 = {
    ("cnav_pension_normale", "H"): (22.9, 20.4, 16.5, 12.9, 9.5, 6.7),
    ("cnav_inaptitude", "H"): (18.2, 16.5, 13.9, 11.2, 8.5, 6.3),
    ("cnav_ex_invalide", "H"): (16.7, 15.1, 12.5, 10.1, 7.8, 5.7),
    ("cnav_pension_normale", "F"): (27.5, 24.7, 20.2, 16.0, 11.9, 8.4),
    ("cnav_inaptitude", "F"): (23.4, 21.2, 17.7, 14.2, 10.9, 8.2),
    ("cnav_ex_invalide", "F"): (23.1, 20.8, 17.0, 13.4, 10.2, 7.3),
}


def test_les_inaptes_de_la_cnav_vivent_au_moins_quatre_ans_de_moins(mortalite):
    """La mortalité des retraités du régime général par type de pension, que
    la Cnav mesure sur ses fichiers et que son modèle Prisme leur applique
    (action 138, étape 7) : l'espérance de vie de 2017 des pensions normales,
    pour inaptitude et d'ex-invalide, relue telle que le Cadr'@ge n° 40 la
    publie. À 62 ans, les inaptes vivent 4,7 ans de moins que les pensions
    normales chez les hommes, 4,1 chez les femmes ; les ex-invalides, 6,2 et
    4,4.

    Chaque type est une population, appliquée telle quelle à la table
    générale de 2017, comme celle des pensionnés civils de l'État ; mais la
    Cnav la publie à six âges, et chacun compte. Un facteur constant, calé à
    65 ans, rendait l'espérance des inaptes à 62 ans à quatre dixièmes près,
    et les faisait mourir trop vite au-delà de quatre-vingts ans, où la Cnav
    les voit rejoindre la population générale : 4,8 ans à 85 ans pour les
    hommes, quand elle en mesure 6,3. Le modèle rend désormais les six
    espérances publiées, de chaque type et de chaque sexe, au centième."""
    chemin = RACINE_DONNEES / "reference" / "mortalite" / "esperances_vie_pensions_cnav.csv"
    with chemin.open(encoding="utf-8") as flux:
        lignes = list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))
    lues = {(l["population"], l["sexe"], l["mesure"]): float(l["valeur"])
            for l in lignes if l["annee"] == "2017"}
    assert lues == {(population, sexe, f"e{age}"): valeur
                    for (population, sexe), valeurs in ESPERANCES_CADRAGE_40.items()
                    for age, valeur in zip(AGES_CADRAGE_40, valeurs)}
    for sexe in mortalite.SEXES:
        normale = ESPERANCES_CADRAGE_40[("cnav_pension_normale", sexe)]
        for population in ("cnav_inaptitude", "cnav_ex_invalide"):
            assert normale[0] - ESPERANCES_CADRAGE_40[(population, sexe)][0] >= 4.0
        for population in ("cnav_pension_normale", "cnav_inaptitude", "cnav_ex_invalide"):
            publiees = ESPERANCES_CADRAGE_40[(population, sexe)]
            assert mortalite.esperance_publiee(population, sexe) == (2017, publiees[1])
            for age, publiee in zip(AGES_CADRAGE_40, publiees):
                assert mortalite.esperance_residuelle(
                    age, 2017, sexe, generation=False, population=population,
                ) == pytest.approx(publiee, abs=0.01), (population, sexe, age)


def test_la_surmortalite_des_inaptes_et_des_ex_invalides_suit_l_age(mortalite):
    """La forme de la surmortalité des types de pension de la Cnav (action
    138, étape 7, onzième partie, point 2) : un facteur sur la force de
    mortalité de la table générale par tranche d'âge, de chaque âge publié au
    suivant — le premier dès la naissance, le dernier jusqu'au bout de la
    table —, calé de la tranche la plus âgée à la plus jeune, chacun sur
    l'espérance publiée à son âge, les tranches plus âgées étant déjà calées.
    Prisme a des quotients à chaque âge ; la Cnav n'en publie que six
    espérances, et le modèle n'en suppose pas davantage.

    La règle, posée à la main sur la table du modèle. Une cellule (âge entier
    × millésime) voit sa survie élevée au facteur de la tranche de son âge,
    chaque année de la table de génération comme celle de 2017 ; une année
    qui franchit l'âge d'une tranche en partage l'exposition : de 64 ans et
    demi à 65 ans et demi en 2040, la moitié de la force de 64 ans au facteur
    de la première tranche, la moitié de celle de 65 ans au facteur de la
    seconde. Avant 70 ans, la force de mortalité des inaptes et des
    ex-invalides vaut plus d'une fois et demie celle de la population
    générale ; après 85 ans, elle la rejoint à un sixième près : la Cnav leur
    mesure 6,3 et 5,7 ans à 85 ans chez les hommes, 8,2 et 7,3 chez les
    femmes, quand la table générale de 2017 en donne 6,2 et 7,7.

    Le paquet du navigateur n'en porte rien : le portage ne sert qu'un
    facteur par population, celui du diviseur, et seul le coût, que le
    navigateur ne calcule pas, fait vivre l'inapte et l'ex-invalide de la
    grille (`CasType.mortalite`). Une telle population n'a pas de facteur
    unique, et le dit."""
    for sexe in mortalite.SEXES:
        for population in ("cnav_pension_normale", "cnav_inaptitude", "cnav_ex_invalide"):
            facteurs = mortalite.facteurs_par_age(population, sexe)
            assert tuple(age for age, _ in facteurs) == (0, *AGES_CADRAGE_40[1:]), population
            with pytest.raises(ValueError, match="plusieurs âges"):
                mortalite.facteur_population(population, sexe)
            assert f"{population}|{sexe}" not in mortalite.facteurs_populations()
        for population in ("cnav_inaptitude", "cnav_ex_invalide"):
            facteurs = dict(mortalite.facteurs_par_age(population, sexe))
            assert facteurs[0] > 1.5 and facteurs[65] > 1.5, (population, sexe)
            assert abs(facteurs[85] - 1.0) < 1 / 6, (population, sexe)
    # Les populations publiées au seul âge de 65 ans gardent leur facteur
    # unique, dès la naissance, que le paquet porte au navigateur.
    assert mortalite.facteurs_par_age("fonctionnaires_civils_etat", "H") == (
        (0, mortalite.facteur_population("fonctionnaires_civils_etat", "H")),)
    assert "fonctionnaires_civils_etat|H" in mortalite.facteurs_populations()

    # La règle, cellule par cellule, en 2040 et au-delà.
    facteurs = mortalite.facteurs_par_age("cnav_inaptitude", "H")
    par_age = dict(facteurs)
    sous_65, des_65 = par_age[0], par_age[65]
    assert mortalite.survie_annuelle(70.0, 2040.0, "H", facteurs) == pytest.approx(
        mortalite.survie_annuelle(70.0, 2040.0, "H") ** par_age[70], rel=1e-12)
    force_64 = -math.log(mortalite.survie_annuelle(64.0, 2040.0, "H"))
    force_65 = -math.log(mortalite.survie_annuelle(65.0, 2040.0, "H"))
    assert mortalite.survie_annuelle(64.5, 2040.0, "H", facteurs) == pytest.approx(
        math.exp(-(0.5 * force_64 * sous_65 + 0.5 * force_65 * des_65)), rel=1e-12)
    courbe = mortalite.courbe(62.0, 2030.0, "H", True, "cnav_inaptitude")
    attendue = 1.0
    for rang in range(30):
        age = 62 + rang
        facteur = par_age[max(debut for debut in par_age if debut <= age)]
        attendue *= mortalite.survie_annuelle(float(age), 2030.0 + rang, "H") ** facteur
        assert courbe[rang + 1] == pytest.approx(attendue, rel=1e-12), rang


#: Les tranches d'âge du tableau A-2 du jaune pensions annexé au PLF 2027, âge
#: atteint au 31 décembre : « < 35 » est prise à partir de vingt ans, « > 94 »
#: jusqu'à cent cinq.
TRANCHES_JAUNE = ((20, 34), (35, 39), (40, 44), (45, 49), (50, 54), (55, 59),
                  (60, 64), (65, 69), (70, 74), (75, 79), (80, 84), (85, 89),
                  (90, 94), (95, 105))


def test_les_deces_de_2025_recoupent_le_facteur_des_pensionnes_civils(mortalite):
    """La mortalité que le modèle prête aux pensionnés civils de l'État, confrontée
    à leurs décès.

    Le facteur de la population ``fonctionnaires_civils_etat`` est calé sur UNE
    espérance à 65 ans, celle que le Service des retraites de l'État publie pour
    2024, et tenu constant ailleurs : une hypothèse. Le jaune pensions annexé au
    PLF 2027 en donne une observation indépendante, l'année suivante et sur une
    autre grandeur : les décès de 2025 des pensionnés civils de droit direct, La
    Poste et Orange comprises (tableau B-13), et leur stock au 31 décembre par
    tranche d'âge et par sexe (tableau A-2). Sous la table générale de 2025, ce
    stock aurait perdu 51 900 pensionnés ; il en a perdu 45 591, 12 % de moins.
    Sous la table corrigée du facteur, 44 200 : à 3 % près.

    LA BANDE DIT LA MÉTHODE. Chaque tranche est répartie entre ses âges comme la
    population de l'INSEE au 1er janvier 2026 ; chaque âge meurt au quotient du
    modèle pris à mi-chemin de l'année, rapporté à la survie, le stock étant
    compté après les décès. Une répartition uniforme dans les tranches de cinq
    ans, ou une table de 2025 interpolée entre celles de 2024 et de 2026 —
    celle du modèle est une loi de Makeham, l'année n'étant ni observée ni
    projetée —, déplace le rapport d'un à trois points.
    """
    population = Population(RACINE_DONNEES)
    # Pensions civiles de droit direct en paiement au 31 décembre 2025, par
    # tranche (tableau A-2, « FPE - Toutes pensions civiles »), et décès de 2025
    # (tableau B-13, « FPE civils, y compris La Poste et Orange »).
    stock = {
        "H": (15, 29, 126, 362, 1_136, 9_378, 54_266, 141_248, 157_657, 164_316,
              91_499, 53_897, 21_112, 5_059),
        "F": (22, 76, 227, 679, 2_253, 10_901, 82_696, 182_736, 192_561, 215_804,
              131_716, 84_479, 38_004, 14_145),
    }
    deces = {"H": 22_679, "F": 22_912}
    assert sum(stock["H"]) == 700_100 and sum(stock["F"]) == 956_299

    def attendus(sexe: str, facteur: float) -> float:
        total = 0.0
        for (debut, fin), effectif in zip(TRANCHES_JAUNE, stock[sexe]):
            ages = range(debut, fin + 1)
            poids = [population.effectif(age, 2026) for age in ages]
            if not any(poids):
                # Sous cinquante ans, la pyramide ne compte personne : la
                # tranche est répartie également, ce qui ne pèse rien.
                poids = [1.0] * len(ages)
            for age, part in zip(ages, poids):
                quotient = 1.0 - mortalite.survie_annuelle(age - 0.5, 2025.0, sexe, facteur)
                total += effectif * part / sum(poids) * quotient / (1.0 - quotient)
        return total

    generale = {sexe: attendus(sexe, 1.0) for sexe in deces}
    corrigee = {sexe: attendus(sexe, mortalite.facteur_population(
        "fonctionnaires_civils_etat", sexe)) for sexe in deces}
    # Les pensionnés civils meurent nettement moins que la population générale.
    for sexe in deces:
        assert deces[sexe] / generale[sexe] < 0.93, sexe
    assert sum(deces.values()) / sum(generale.values()) < 0.92
    # Et le facteur calé sur l'espérance de 2024 retrouve leurs décès de 2025.
    for sexe in deces:
        assert deces[sexe] / corrigee[sexe] == pytest.approx(1.0, abs=0.07), sexe
    assert sum(deces.values()) / sum(corrigee.values()) == pytest.approx(1.0, abs=0.05)


def test_les_vingtiles_de_niveau_de_vie_sont_cales_sur_leur_rapport_a_l_ensemble(mortalite):
    """L'axe du revenu de l'action 14 : les vingt vingtiles de l'INSEE sont
    des populations, et chacun est calé non sur sa valeur brute mais sur son
    RAPPORT à l'ensemble de l'étude, appliqué à la table générale — parce que
    cet ensemble vit un à trois dixièmes de moins que la population générale
    certifiée (champ et méthode de l'échantillon démographique permanent).

    Ce que le test tient : les vingt populations existent ; la cible est la
    valeur publiée corrigée du rapport, et la table corrigée la reproduit ;
    le facteur décroît du vingtile le plus modeste au plus aisé, au-dessus de
    un pour les premiers (on y vit moins), au-dessous pour les derniers ; et
    l'écart publié à 65 ans — sept ans chez les hommes, cinq chez les femmes —
    se retrouve dans le modèle à un dixième près.
    """
    vingtiles = [f"niveau_de_vie_v{v:02d}" for v in range(1, 21)]
    assert all(v in mortalite.populations for v in vingtiles)
    for sexe in mortalite.SEXES:
        annee, _ = mortalite.esperance_publiee(vingtiles[0], sexe)
        assert annee == 2022
        facteurs = [mortalite.facteur_population(v, sexe) for v in vingtiles]
        assert facteurs == sorted(facteurs, reverse=True), sexe
        assert facteurs[0] > 1.0 > facteurs[-1], sexe
        for v in vingtiles:
            annee, cible = mortalite.cible_population(v, sexe)
            _, publiee = mortalite.esperance_publiee(v, sexe)
            assert abs(cible - publiee) < 0.3, (v, sexe)
            reproduite = mortalite.esperance_residuelle(65, annee, sexe, generation=False,
                                                        population=v)
            assert reproduite == pytest.approx(cible, abs=0.01), (v, sexe)
        ecart_publie = (mortalite.esperance_publiee(vingtiles[-1], sexe)[1]
                        - mortalite.esperance_publiee(vingtiles[0], sexe)[1])
        ecart_modele = (mortalite.esperance_residuelle(65, 2022, sexe, False, vingtiles[-1])
                        - mortalite.esperance_residuelle(65, 2022, sexe, False, vingtiles[0]))
        assert ecart_modele == pytest.approx(ecart_publie, abs=0.1), sexe
    assert (mortalite.esperance_publiee("niveau_de_vie_v20", "H")[1]
            - mortalite.esperance_publiee("niveau_de_vie_v01", "H")[1]) > 6.5


def test_le_rattachement_par_le_salaire_suit_le_niveau_de_vie_moyen(mortalite):
    """La convention qui place un cas type dans un vingtile : son salaire
    rapporté au salaire moyen, appliqué au niveau de vie moyen. Elle est
    monotone, le salaire moyen tombe au-dessus de la médiane — le niveau de vie
    moyen est tiré vers le haut par le dernier vingtile —, et les deux bouts de
    la grille touchent les bouts de la distribution."""
    rangs = [int(mortalite.population_niveau_de_vie(r)[-2:])
             for r in (0.3, 0.5, 0.55, 0.85, 1.0, 1.2, 2.2, 2.5, 4.0)]
    assert rangs == sorted(rangs)
    assert rangs[0] == 1 and rangs[-1] == 20
    assert 11 <= rangs[4] <= 14, "le salaire moyen tombe au-dessus de la médiane"


def test_e65_ancienne_derive_des_quotients_certifies(mortalite):
    """Avant 1960, l'espérance de vie à 65 ans n'est plus saisie mais calculée.

    Personne ne la publie avant l'OCDE, et le dépôt la tirait de quatre valeurs
    saisies dans les tables TD/TV, les treize autres années étant interpolées
    entre elles. Il a mieux depuis qu'il porte les quotients du moment de Vallin
    et Meslé : une espérance de vie est leur somme cumulée.

    Le contrôle qui autorise la méthode est ici : appliquée à e60, que l'INSEE
    publie et que le dépôt certifie, elle retrouve la valeur publiée à moins
    d'un dixième d'année.
    """
    import csv

    chemin = RACINE_DONNEES / "reference" / "mortalite" / "quotients_periode.csv"
    lignes = [l for l in chemin.read_text(encoding="utf-8").splitlines()
              if not l.startswith("#")]
    quotients: dict[tuple[int, str], dict[int, float]] = {}
    for ligne in csv.DictReader(lignes):
        quotients.setdefault(
            (int(ligne["annee"]), ligne["sexe"]), {}
        )[int(ligne["age"])] = float(ligne["qx"])

    def esperance(table: dict[int, float], depart: int) -> float:
        total, survie, age = 0.0, 1.0, depart
        while age in table:
            survie *= 1.0 - table[age]
            total += survie
            age += 1
        return total + 0.5

    for annee in (1946, 1950, 1955, 1960, 1970, 1980):
        for sexe in ("H", "F"):
            table = quotients[(annee, sexe)]
            # e60 est certifiée par l'INSEE : c'est l'étalon de la méthode, et
            # il vaut sur toute la période, pas seulement là où l'on dérive.
            publiee = mortalite._e60[sexe].brut(annee).valeur
            assert esperance(table, 60) == pytest.approx(publiee, abs=0.12), (annee, sexe)

            derivee = round(esperance(table, 65), 2)
            portee = mortalite._e65[sexe].brut(annee).valeur
            if annee < 1960:
                # Avant l'OCDE, le fichier porte exactement ce calcul.
                assert portee == pytest.approx(derivee, abs=0.005), (annee, sexe)
            else:
                # À partir de 1960, il porte l'OCDE — et la dérivation la
                # retrouve dans la même marge que pour e60. C'est ce second
                # recoupement qui autorise à s'en servir en deçà.
                assert portee == pytest.approx(derivee, abs=0.4), (annee, sexe)

    # Et plus aucune valeur d'avant 1960 n'est interpolée : toutes sont au
    # fichier, année par année.
    for annee in range(1946, 1960):
        for sexe in ("H", "F"):
            assert mortalite._e65[sexe].brut(annee).annee == annee, (annee, sexe)


def _tables_observees(quotients) -> dict[tuple[int, str], dict[int, float]]:
    tables: dict[tuple[int, str], dict[int, float]] = {}
    for (annee, sexe, age), quotient in quotients.items():
        tables.setdefault((annee, sexe), {})[age] = quotient
    return tables


def test_la_loi_prend_le_relais_au_dernier_quotient_observe(mortalite, quotients):
    """Au-delà du dernier âge observé, la loi de Gompertz-Makeham reprend la
    main, et elle la reprend sans marche : son quotient au dernier âge de la
    table est celui de la table, et celui de l'âge suivant ne le dépasse que
    de ce que sa pente y ajoute.

    Jusqu'au 18 octobre 2026, son niveau se recalait pour que la table qu'elle
    prolonge rende l'espérance de vie publiée à 60 ans, arrondie au dixième.
    Quand la table va jusqu'à 98 ou 104 ans, la queue ne pèse presque plus
    rien, et la bissection, pour gagner quelques centièmes d'année, poussait le
    niveau à l'absurde : multiplié par 700, tous mouraient l'année suivante ;
    ramené à zéro, plus personne ne mourait. Soixante et une des lois de 1946 à
    1985 l'étaient. Le niveau se raccorde désormais au dernier quotient observé
    qui ne vaille ni zéro ni un ; la forme reste celle que les espérances à 60
    et 65 ans donnent à la loi seule (action 138, étape 7)."""
    from retraite_notionnelle.donnees.mortalite import _calibrer

    for (annee, sexe), table in sorted(_tables_observees(quotients).items()):
        if annee < mortalite._e60[sexe].premiere_annee:
            continue
        loi = mortalite.loi(annee, sexe)
        dernier = max(age for age, quotient in table.items() if 0.0 < quotient < 1.0)
        assert 1.0 - loi.survie(dernier, 1.0) == pytest.approx(table[dernier], rel=1e-9), (
            annee, sexe)
        suivant = 1.0 - loi.survie(dernier + 1, 1.0)
        assert 1.0 < suivant / table[dernier] < 1.3, (annee, sexe, suivant, table[dernier])
        pure = _calibrer(mortalite._e60[sexe].brut(annee).valeur,
                         mortalite._e65[sexe].brut(annee).valeur, annee, sexe, loi.fiabilite)
        assert loi.k == pure.k, (annee, sexe)


_CALIBRER_JS = """
import { calibrer } from "./moteur/js/mortalite.js";
import { Fiabilite } from "./moteur/js/serie.js";
const cas = JSON.parse(process.argv[1]);
console.log(JSON.stringify(cas.map(([e60, e65, annee, sexe, quotients]) => {
  const loi = calibrer(e60, e65, annee, sexe, Fiabilite.CERTIFIEE, quotients);
  return [loi.b, loi.k];
})));
"""


@pytest.mark.skipif(shutil.which("node") is None,
                    reason="node absent : le portage JavaScript n'est pas vérifiable ici")
def test_le_portage_raccorde_la_loi_comme_le_python(mortalite, quotients):
    """Le navigateur lit les lois que le paquet lui livre et ne calibre qu'à
    défaut ; son portage de la calibration rend alors les paramètres du
    Python : une table de 1946, que l'INED mène jusqu'à 104 ans, celles de
    1990 et de 2022, qui vont jusqu'à 98 ans, et 2025, sans table."""
    import json
    import subprocess

    from retraite_notionnelle.donnees.mortalite import _calibrer

    tables = _tables_observees(quotients)
    cas = []
    for annee, sexe in ((1946, "H"), (1990, "F"), (2022, "H"), (2025, "F")):
        table = tables.get((annee, sexe))
        cas.append([mortalite._e60[sexe].brut(annee).valeur,
                    mortalite._e65[sexe].brut(annee).valeur, annee, sexe,
                    {str(age): quotient for age, quotient in table.items()} if table else None])
    execution = subprocess.run(
        ["node", "--input-type=module", "-e", _CALIBRER_JS, json.dumps(cas)],
        cwd=Path(__file__).resolve().parents[1], capture_output=True, text=True,
        encoding="utf-8", check=False)
    assert execution.returncode == 0, execution.stderr[-2000:]
    for (e60, e65, annee, sexe, table), (b, k) in zip(cas, json.loads(execution.stdout)):
        loi = _calibrer(e60, e65, annee, sexe, Fiabilite.CERTIFIEE,
                        {int(age): quotient for age, quotient in table.items()} if table else None)
        assert (b, k) == pytest.approx((loi.b, loi.k), rel=1e-9), (annee, sexe)


def test_la_queue_raccordee_rend_les_quotients_de_l_ined_de_99_a_104_ans(mortalite, quotients):
    """Ce que vaut la queue de la loi, mesuré là où l'on observe au-delà de
    98 ans.

    Les décès et les populations d'Eurostat s'arrêtent à 98 ans ; les tables
    de Vallin et Meslé vont jusqu'à 104 ans de 1986 à 1997 : ces douze années
    sont le seul endroit où confronter la queue de la loi à l'observation. On
    y raccorde la loi au quotient de 98 ans d'Eurostat, comme elle se raccorde
    à toutes les tables qui s'arrêtent là, et l'on compare ses quotients de 99
    à 104 ans à ceux de l'INED.

    Calée sur elle-même, la loi y sous-estimait la mortalité d'un cinquième ;
    recalée sur l'espérance à 60 ans, de moins de trois pour cent, de 95 à
    104 ans. Raccordée à 98 ans, elle la surestime de cinq pour cent en
    moyenne et de trois en médiane : une loi de Gompertz ne ralentit pas, et
    la mortalité des très vieux croît moins vite qu'elle ne le dit. Ce test ne
    corrige rien : il FIGE l'écart, pour qu'il ne dérive pas en silence et que
    le chiffre cité dans la méthodologie reste vrai."""
    import statistics

    from retraite_notionnelle.donnees.mortalite import _calibrer

    tables = _tables_observees(quotients)
    ecarts = []
    for annee in range(1986, 1998):
        for sexe in ("H", "F"):
            table = tables[(annee, sexe)]
            loi = _calibrer(mortalite._e60[sexe].brut(annee).valeur,
                            mortalite._e65[sexe].brut(annee).valeur, annee, sexe,
                            mortalite.loi(annee, sexe).fiabilite,
                            quotients={age: q for age, q in table.items() if age <= 98})
            for age in range(99, 105):
                observe = table[age]
                ecarts.append((1.0 - loi.survie(age, 1.0) - observe) / observe)

    assert len(ecarts) == 144
    assert 0.02 < statistics.mean(ecarts) < 0.08, statistics.mean(ecarts)
    assert 0.0 < statistics.median(ecarts) < 0.05, statistics.median(ecarts)


def test_les_quotients_observes_ne_font_pas_de_marche_aux_generations_de_guerre(quotients):
    """La table qu'Eurostat publie, que le dépôt lisait telle quelle jusqu'au
    10 octobre 2026, suppose que chaque génération passe une demi-année dans
    chaque carré de Lexis. Celles des deux guerres, nées surtout en début ou
    en fin d'année, le démentent, et la table de génération qu'on en lit le
    long de la diagonale faisait des marches : de 60 à 94 ans, les quotients
    des générations 1915 et 1920 dépassaient de 10 % ceux de leurs voisines,
    ceux de 1916 et de 1919 leur restaient inférieurs de 10 %, et ceux de 1941
    de 5 à 6 % — son espérance de vie à 60 ans dépassait de 0,3 an celle de
    l'INSEE. Les quotients se calculent désormais
    génération par génération, comme l'INSEE (scripts/fetch/eurostat_mortalite.py) :
    chacune de ces diagonales suit ses voisines à 2 % près, en moyenne sur les
    années observées par Eurostat. Une table refaite à l'ancienne échoue ici.
    Le contrôle va jusqu'à 98 ans, comme la table depuis le 18 octobre 2026."""
    import statistics

    for generation in (1915, 1916, 1919, 1920, 1940, 1941, 1942):
        for sexe in ("H", "F"):
            rapports = []
            for age in range(60, 99):
                cellules = [quotients.get((generation + decalage + age, sexe, age))
                            for decalage in (-1, 0, 1)]
                if (generation - 1 + age < 1986 or generation + 1 + age > 2024
                        or None in cellules):
                    continue
                rapports.append(cellules[1] / (0.5 * (cellules[0] + cellules[2])))
            assert len(rapports) >= 10, (generation, sexe, len(rapports))
            assert abs(statistics.mean(rapports) - 1.0) < 0.02, (
                generation, sexe, statistics.mean(rapports))


def test_les_quotients_observes_vont_jusqu_a_98_ans_depuis_1986(quotients):
    """La table d'Eurostat s'arrête à 84 ans jusqu'en 2013, à 94 ensuite ; ses
    décès par année de naissance et ses populations au 1er janvier vont
    jusqu'à 99 ans atteints, et le carré de 98 ans est le dernier qui s'en
    tire (scripts/fetch/eurostat_mortalite.py). Jusqu'au 18 octobre 2026, la
    loi de Gompertz-Makeham tenait les âges de 85 ou de 95 à 98 ans ; elle ne
    tient plus que ceux d'au-delà. La France entière n'a pas de population de
    99 ans au 1er janvier 2006, 2007 et 2010 : ses tables de 2005, 2006 et
    2009 s'arrêtent à 97 ans. De 1986 à 1997, l'INED prolonge à partir de
    99 ans, jusqu'à 104."""
    ages: dict[tuple[int, str], set[int]] = {}
    for annee, sexe, age in quotients:
        ages.setdefault((annee, sexe), set()).add(age)
    for annee in range(1986, 2025):
        dernier = 97 if annee in (2005, 2006, 2009) else 98
        attendus = set(range(dernier + 1)) | (set(range(99, 105)) if annee <= 1997 else set())
        for sexe in ("H", "F"):
            assert ages[(annee, sexe)] == attendus, (
                annee, sexe, sorted(ages[(annee, sexe)] ^ attendus))


def test_la_queue_d_eurostat_s_aboute_a_celle_de_l_ined(quotients):
    """De 1986 à 1997, la table passe d'Eurostat à l'INED entre 98 et 99 ans :
    deux chaînes de production, qui doivent décrire la même mortalité là où
    elles se relaient. Le quotient de 99 ans de l'INED rapporté à celui de
    98 ans d'Eurostat croît comme les quotients d'Eurostat d'un âge au
    suivant, à 3 points près en moyenne sur les vingt-quatre tables (1,062
    contre 1,056 le 18 octobre 2026), et aucun ne fait de marche de plus d'un
    quart. Les deux se recouvraient aussi de 95 à 98 ans, où ils concordaient à
    0,7 % près en médiane : l'INED n'y donne plus rien, Eurostat y étant
    producteur."""
    import statistics

    relais, suivants = [], []
    for annee in range(1986, 1998):
        for sexe in ("H", "F"):
            relais.append(quotients[(annee, sexe, 99)] / quotients[(annee, sexe, 98)])
            suivants.append(quotients[(annee, sexe, 98)] / quotients[(annee, sexe, 97)])
    assert abs(statistics.mean(relais) - statistics.mean(suivants)) < 0.03
    assert all(0.75 < rapport < 1.25 for rapport in relais), relais


# -- contribution employeur des régimes publics -------------------------------


@pytest.fixture(scope="module")
def employeurs() -> ContributionsEmployeurPubliques:
    return ContributionsEmployeurPubliques(RACINE_DONNEES)


def test_les_regimes_publies_sont_charges(employeurs):
    """Trois régimes hier, onze aujourd'hui : cinq sont venus du Journal
    officiel, le FSPOEIE du jaune pensions, le personnel de la CANSSM des
    articles 99 et 104 du décret n° 46-2769 (le 2 décembre 2026), les chemins
    de fer secondaires de la fiche de leur cotisation (le 5 décembre 2026)."""
    assert employeurs.regimes == (
        "canssm_personnel", "chemins_fer_secondaires", "cnracl", "comedie_francaise",
        "fonction_publique_etat", "fspoeie", "ieg", "mines", "opera_de_paris", "ratp", "sncf",
    )


def test_le_fspoeie_vient_des_decrets_puis_du_jaune_pensions(employeurs):
    """Le tableau 14 du jaune pensions annexé au PLF 2027 depuis 2000 : 24 %
    jusqu'en 2008, les trois marches du décret n° 2008-1328, puis le taux
    arrimé à celui d'un non-cadre du privé. Avant, les textes lus dans la base
    LEGI : 9 % au IV de l'article 28 du décret n° 65-836 depuis le décret
    n° 82-301, pour les rémunérations dues à compter du 1er avril 1982 ;
    10,34 % à compter du 1er février 1991 (décret n° 91-239, article 3), que la
    règle du 1er janvier fait commencer en 1992 ; 24 % à compter du 1er janvier
    1999 (décret n° 98-1169). Le taux d'avant 1982 n'est pas dans la base, et
    la part patronale y reste estimée."""
    reperes = ((1983, 0.09), (1990, 0.09), (1991, 0.09), (1992, 0.1034), (1998, 0.1034),
               (1999, 0.24),
               (2000, 0.24), (2008, 0.24), (2009, 0.27), (2010, 0.30), (2011, 0.33),
               (2012, 0.33), (2013, 0.3323), (2018, 0.3463), (2019, 0.3501), (2026, 0.3501))
    for annee, attendu in reperes:
        contribution = employeurs.taux("fspoeie", annee)
        assert contribution.taux == pytest.approx(attendu), annee
        assert contribution.nature == "appelee", annee
        assert contribution.fiabilite is Fiabilite.CERTIFIEE, annee
    assert employeurs.couverture("fspoeie") == (1983, 2026)
    assert employeurs.taux("fspoeie", 1982) is None


def test_les_six_series_lues_au_journal_officiel_sont_certifiees(employeurs):
    """Repères tirés des textes eux-mêmes, un par série.

    Ils tiennent lieu de recette : si un récupérateur se met à lire le taux
    provisionnel au lieu du définitif, ou la part salariale au lieu de la part
    patronale, c'est ici que cela se voit — les deux erreurs sont arrivées en
    écrivant ``dila_legi_contribution_employeur.py``.
    """
    reperes = (
        # RATP : arrêté du 21 février 2024, taux DÉFINITIF de l'exercice 2023.
        # Le même arrêté porte 19,19 % en provisionnel pour 2024.
        ("ratp", 2023, 0.1902),
        # RATP : l'arrêté du 23 juin 2020 corrige celui du 3 mars, qui disait
        # 19,20 % — c'est le plus récent qui l'emporte.
        ("ratp", 2019, 0.1918),
        # IEG : arrêté du 9 avril 2021, délibération de la caisse pour 2020.
        ("ieg", 2020, 0.2970),
        # SNCF : II de l'article 8 du décret n° 91-613, « 36,29 p. 100, soit
        # 28,44 p. 100 à la charge de l'employeur ».
        ("sncf", 2000, 0.2844),
        # Mines : « 7,75 % à la charge des employeurs et 7,85 % à la charge des
        # salariés » — c'est le premier des deux qu'on veut.
        ("mines", 1990, 0.0775),
        ("mines", 2020, 0.0775),
        # Opéra et Comédie-Française : II des articles 6 et 7 du même décret.
        ("opera_de_paris", 1995, 0.0880),
        ("opera_de_paris", 2026, 0.0956),
        ("comedie_francaise", 2019, 0.0930),
    )
    for regime, annee, attendu in reperes:
        contribution = employeurs.taux(regime, annee)
        assert contribution.taux == pytest.approx(attendu), (regime, annee)
        assert contribution.nature == "appelee", (regime, annee)
        assert contribution.fiabilite is Fiabilite.CERTIFIEE, (regime, annee)
        assert not contribution.projetee, (regime, annee)


def test_les_taux_appeles_par_l_etat_sont_ceux_des_decrets(employeurs):
    """Repères tirés de la fiche du Service des retraites de l'État."""
    for annee, attendu in ((2006, 0.4990), (2013, 0.7428), (2024, 0.7428),
                           (2025, 0.7828), (2026, 0.8228)):
        contribution = employeurs.taux("fonction_publique_etat", annee)
        assert contribution.taux == pytest.approx(attendu), annee
        assert contribution.nature == "appelee"
        assert contribution.fiabilite is Fiabilite.CERTIFIEE


def test_le_taux_de_l_etat_d_avant_2006_est_annonce_comme_implicite(employeurs):
    """Reconstitution budgétaire, pas cotisation appelée : elle doit le dire."""
    contribution = employeurs.taux("fonction_publique_etat", 2005)
    assert contribution.taux == pytest.approx(0.594)
    assert contribution.nature == "implicite"
    assert contribution.fiabilite is Fiabilite.HAUTE


def test_avant_la_premiere_annee_rien_n_est_invente(employeurs):
    """L'État ne versait aucune cotisation en 1960 : ne pas lui en prêter une."""
    assert employeurs.taux("fonction_publique_etat", 1994) is None
    assert employeurs.taux("cnracl", 1947) is None
    # La SNCF est couverte depuis 1992 seulement : avant, le taux employeur
    # n'est dans aucun texte que la base garde.
    assert employeurs.taux("sncf", 1991) is None
    # La RATP payait les pensions sans qu'aucun texte fixe un taux, jusqu'à
    # l'adossement de 2006 — le cas de l'État avant son compte d'affectation.
    assert employeurs.taux("ratp", 2006) is None
    # Les IEG s'arrêtent en 2020, où le texte cesse de chiffrer ; mais un taux
    # prolongé n'est pas rien, et c'est le contrôle d'à côté qui le dit.
    assert employeurs.taux("ieg", 2004) is None


def test_au_dela_de_la_serie_le_dernier_taux_est_prolonge(employeurs):
    """Une carrière qui court jusqu'en 2060 ne doit pas changer de convention
    au milieu — mais la prolongation ne se fait pas passer pour une observation."""
    contribution = employeurs.taux("fonction_publique_etat", 2050)
    assert contribution.taux == pytest.approx(0.8228)
    assert contribution.projetee
    assert contribution.fiabilite is Fiabilite.ESTIMEE


def test_la_cnracl_remonte_a_1948(employeurs):
    """La fonction publique territoriale n'a jamais eu le problème de l'État."""
    debut, fin = employeurs.couverture("cnracl")
    assert debut == 1948
    assert fin >= 2025
    assert employeurs.taux("cnracl", 1948).taux == pytest.approx(0.12)


def test_les_taux_employeur_publics_restent_plausibles(employeurs):
    """Aucune erreur de virgule : entre 5 % et 100 % du traitement."""
    for regime in employeurs.regimes:
        debut, fin = employeurs.couverture(regime)
        for annee in range(debut, fin + 1):
            taux = employeurs.taux(regime, annee).taux
            assert 0.05 < taux < 1.0, (regime, annee, taux)


def test_l_etat_a_un_taux_propre_pour_ses_militaires(employeurs):
    """Le 1° de l'article L. 61 fixe deux taux : 82,28 % et 126,07 % en 2026.

    Le second vient des décrets qui le fixent, lus dans LEGI : 100 % en 2006,
    108,63 % en 2010 — et non les 106,83 % de la fiche du Service des retraites
    de l'État —, 126,07 % depuis 2013. Il n'est pas un régime de plus : la
    table en compte toujours huit.
    """
    assert employeurs.couverture_militaires() == (2006, 2026)
    for annee, attendu in ((2006, 1.0), (2007, 1.0105), (2010, 1.0863),
                           (2012, 1.2155), (2013, 1.2607), (2026, 1.2607)):
        contribution = employeurs.taux("fonction_publique_etat", annee, militaire=True)
        assert contribution.taux == pytest.approx(attendu), annee
        assert contribution.militaire and contribution.nature == "appelee"
        assert contribution.fiabilite is Fiabilite.CERTIFIEE, annee
    # Le civil garde le sien, et le drapeau le dit.
    civil = employeurs.taux("fonction_publique_etat", 2026)
    assert civil.taux == pytest.approx(0.8228) and not civil.militaire
    # Aucun autre régime n'a de taux militaire.
    assert employeurs.taux("cnracl", 2026, militaire=True) == employeurs.taux("cnracl", 2026)
    # Au-delà de 2026, le dernier taux est prolongé, comme partout.
    projete = employeurs.taux("fonction_publique_etat", 2040, militaire=True)
    assert projete.taux == pytest.approx(1.2607)
    assert projete.projetee and projete.militaire
    assert projete.fiabilite is Fiabilite.ESTIMEE


def test_avant_2006_le_militaire_recoit_le_taux_de_tout_l_etat(employeurs):
    """Pas de taux militaire avant le compte d'affectation spéciale : l'État ne
    versait rien, et le taux implicite reconstitué est un seul taux."""
    militaire = employeurs.taux("fonction_publique_etat", 2005, militaire=True)
    assert militaire == employeurs.taux("fonction_publique_etat", 2005)
    assert militaire.nature == "implicite" and not militaire.militaire


def test_le_taux_des_militaires_reste_plausible(employeurs):
    """Entre une et une fois et demie la solde : ni virgule ni ligne civile."""
    debut, fin = employeurs.couverture_militaires()
    for annee in range(debut, fin + 1):
        taux = employeurs.taux("fonction_publique_etat", annee, militaire=True).taux
        civil = employeurs.taux("fonction_publique_etat", annee).taux
        assert 1.0 <= taux < 1.5, (annee, taux)
        assert taux > 1.4 * civil, (annee, taux, civil)


# -- la part « retraite seule » de la contribution de l'État ------------------


def test_le_tableau_de_la_cour_tombe_juste_a_l_arrondi_pres():
    """Chaque sous-total est le précédent moins la déduction qui les sépare.

    Le tableau n° 15 imprime des arrondis au dixième : la chaîne tombe juste à
    un ou deux dixièmes près, en milliards comme en points. Une ligne mal
    recopiée — un signe, une virgule, deux postes intervertis — la ferait
    dévier bien au-delà.
    """
    table = PartRetraiteSeuleEtat(RACINE_DONNEES)
    assert table.annee == 2025
    for population in ("civils", "militaires"):
        postes = [p for p in table.postes if p.population == population]
        assert [p.poste for p in postes] == [
            "depenses_totales", "invalidite", "depenses_vieillesse", "solidarite",
            "vieillesse_hors_majorations", "avantages_professionnels",
            "vieillesse_hors_majorations_et_avantages",
            "desequilibre_demographique", "retraite_stricto_sensu",
        ], population
        for total, deduction, reste in zip(postes[::2], postes[1::2], postes[2::2]):
            assert deduction.montant < 0 and deduction.taux < 0, deduction.poste
            assert reste.montant == pytest.approx(
                total.montant + deduction.montant, abs=0.15), reste.poste
            assert reste.taux == pytest.approx(
                total.taux + deduction.taux, abs=0.002), reste.poste
    assert table.taux("civils") == pytest.approx(0.441)
    assert table.taux("militaires") == pytest.approx(0.512)
    # Les départs anticipés, que l'État garde sur la fiche de paie : négatifs,
    # comme la Cour imprime ce qu'elle retire.
    assert table.taux("civils", "avantages_professionnels") == pytest.approx(-0.015)
    assert table.taux("militaires", "avantages_professionnels") == pytest.approx(-0.338)


def test_l_annee_mesuree_par_la_cour_a_son_taux_verse(employeurs):
    """La proportion se prend sur le taux que l'État a VERSÉ l'année mesurée.

    Un taux publié, non prolongé : si la série de l'État s'arrêtait avant
    l'année de la Cour, la proportion se calculerait sur une projection.
    """
    table = PartRetraiteSeuleEtat(RACINE_DONNEES)
    contribution = employeurs.taux("fonction_publique_etat", table.annee)
    assert not contribution.projetee
    assert contribution.nature == "appelee"
    assert contribution.taux == pytest.approx(0.7828)


# -- répartition salarié / employeur ------------------------------------------


def test_toute_periode_de_salaries_porte_sa_part_salariale(catalogue):
    """Le défaut 1.0 dit « cotisation intégralement personnelle ».

    Vrai d'un artisan et d'une période `agent_seul`, dont le taux est déjà la
    seule retenue de l'agent. Faux de toute période dont le taux est un total
    employeur compris : l'oublier ferait porter au compte, sous les scénarios 2
    et 3, une part patronale qui n'a rien à y faire.
    """
    familles = {"base_prive", "complementaire_prive", "additionnel_capitalise"}
    oublies = [
        f"{regime.code} {ligne['du']}-{ligne['au']}"
        for regime in catalogue
        for ligne in regime.cotisation
        if (regime.famille in familles or regime.code == "msa_salaries")
        and ligne["perimetre_taux"] != "agent_seul"
        and ligne["part_salariale"] >= 1.0
    ]
    assert oublies == []


def test_la_retenue_de_l_agent_est_deja_la_part_salariale(catalogue):
    """Une période `agent_seul` ne porte que ce que l'agent verse."""
    for regime in catalogue:
        for ligne in regime.cotisation:
            if ligne["perimetre_taux"] == "agent_seul":
                assert ligne["part_salariale"] == 1.0, regime.code


def test_les_non_salaries_cotisent_seuls(catalogue):
    """Sans employeur, la cotisation est intégralement personnelle.

    UNE SECTION FAIT EXCEPTION, et ce n'est pas une faute de saisie. Le
    complémentaire des agents généraux d'assurance est financé depuis 1952 par
    un « CONCOURS CONVENTIONNEL DES COMPAGNIES MANDANTES » : sur les 7,66 % de
    commissions appelés en 2026, la caisse écrit que 2,50 points sont à la
    charge des compagnies et 5,16 à celle de l'assuré. Les compagnies ne sont
    pas l'employeur d'un agent général — il est libéral, et son statut reste
    marqué `sans_employeur` —, mais elles paient une part de sa retraite, ce
    qu'aucune autre section libérale ne connaît. La fiche porte le partage
    exact ; le moteur, lui, ne s'en sert pas tant que le statut dit que
    l'assuré cotise seul.
    """
    for regime in catalogue:
        if regime.famille in ("non_salarie", "liberal"):
            for ligne in regime.cotisation:
                if regime.code == "cavamac_complementaire":
                    continue
                assert ligne["part_salariale"] == 1.0, regime.code
    concours = [l for l in catalogue["cavamac_complementaire"].cotisation
                if l["part_salariale"] < 1.0]
    assert concours, "le concours des compagnies mandantes a disparu de la fiche"
    for ligne in concours:
        assert abs(ligne["part_salariale"] - 5.16 / 7.66) < 1e-6


def test_les_parts_salariales_sont_plausibles(catalogue):
    """Entre un cinquième et la totalité : aucune erreur de virgule ni
    d'inversion. La plus basse est celle du personnel de la CCI de Paris
    depuis 1999, « 29,43 %, soit 22,48 % à la charge de l'employeur et 6,95 %
    à la charge de l'agent » (décret n° 91-613, art. 16, II, b) : 23,6 %.

    Sans exception : celle de Wallis-et-Futuna tenait aux six points de
    prestations familiales que la fiche comptait dans la retraite, à la charge
    de l'employeur ; la retraite seule y est payée pour un tiers par le
    salarié (action 145, ``tests/test_caisses_du_pacifique.py``).
    """
    for regime in catalogue:
        for ligne in regime.cotisation:
            assert 0.20 <= ligne["part_salariale"] <= 1.0, (
                f"{regime.code} {ligne['du']}: {ligne['part_salariale']}"
            )


def test_les_statuts_sans_employeur_sont_marques():
    """Un artisan cotise au régime général, dont la fiche porte 41/59.

    Le taux y est le bon, la répartition ne l'est pas : c'est le STATUT qui dit
    qu'il n'a pas d'employeur, pas le régime.
    """

    affiliations = _affiliations()
    sans = {code for code in affiliations.codes
            if affiliations.sans_employeur(code)}
    assert sans == {"artisan", "commercant", "profession_liberale", "avocat",
                    "exploitant_agricole", "collaborateur_agricole", "medecin_liberal",
                    "chirurgien_dentiste_ou_sage_femme", "expert_comptable",
                    "sage_femme", "biologiste_liberal", "medecin_liberal_secteur_2",
                    "pharmacien", "auxiliaire_medical", "veterinaire",
                    "officier_ministeriel", "notaire", "notaire_alsace_moselle",
                    "liberal_non_reglemente",
                    "gerant_debit_tabac", "micro_entrepreneur",
                    "conjoint_collaborateur_artisan", "conjoint_collaborateur_commercant",
                    "independant_mayotte",
                    # L'assuré volontaire expatrié paie seul sa cotisation
                    # (R. 742-6) : aucun employeur n'en prend part.
                    "assure_volontaire_expatrie"}
    # L'AGENT GÉNÉRAL D'ASSURANCE EST LE SEUL LIBÉRAL QUI N'Y EST PAS, et ce
    # n'est pas un oubli : un tiers de son complémentaire est payé par les
    # compagnies mandantes, « depuis 1952 » et par accords de branche
    # successifs, rappelait le gouvernement au Sénat en 2021. Il a donc un
    # cofinanceur, à défaut d'un employeur.
    assert not affiliations.sans_employeur("agent_general_assurance")
    assert not affiliations.sans_employeur("salarie_prive_non_cadre")
    assert not affiliations.sans_employeur("fonctionnaire_etat")


def test_les_statuts_a_part_salariale_seule_sont_les_auteurs():
    """L'auteur paie la part du salarié, et personne ne paie l'autre.

    Le drapeau est l'inverse de `sans_employeur`, et les deux s'excluent : on
    ne peut pas à la fois tout payer et n'en payer qu'une part. La liste est
    un contrat, comme la précédente — le routage des quatre statuts d'auteur
    passe par le régime général, dont la fiche porte la répartition d'un
    salarié, et c'est le statut qui dit que cette répartition est à moitié
    fausse pour eux.
    """

    affiliations = _affiliations()
    seule = {code for code in affiliations.codes
             if affiliations.part_salariale_seule(code)}
    assert seule == {"artiste_auteur", "ecrivain", "auteur_dramatique", "auteur_lyrique"}
    for code in seule:
        assert not affiliations.sans_employeur(code), code
        assert "regime_general" in affiliations.regimes(code, 2026), code


def test_les_statuts_classes_et_militaires_sont_ceux_qu_on_attend():
    """Le classement d'un emploi ne se devine pas : il se déclare.

    Un aide-soignant et un rédacteur territorial cotisent à la même CNRACL, et
    l'un liquide cinq ans avant l'autre. Le drapeau est donc porté par le
    STATUT, comme `sans_employeur`, et la liste ci-dessous en est le contrat :
    l'ajouter ailleurs, ou le retirer d'ici, doit se voir.
    """

    affiliations = _affiliations()
    assert affiliations.classements_actifs == {
        "fonctionnaire_etat_actif": "active",
        "fonctionnaire_etat_super_actif": "super_active",
        "policier": "super_active",
        "icna": "icna",
        "fonctionnaire_territorial_hospitalier_actif": "active",
        "fonctionnaire_hospitalier_actif": "active",
        "aide_soignant": "active",
        "fonctionnaire_territorial_hospitalier_super_actif": "egoutier",
        "sapeur_pompier_professionnel": "active",
        "ouvrier_etat_actif": "active",
        "agent_chemins_fer_secondaires_actif": "chemins_fer_secondaires_actif",
    }
    assert affiliations.categories_militaires == {
        "militaire": "non_officier",
        "militaire_officier": "officier",
    }
    # Un statut classé route exactement les mêmes régimes que son statut de
    # droit commun : la catégorie active ne change ni la caisse ni la formule,
    # elle avance l'âge.
    for classe, commun in (
        ("fonctionnaire_etat_actif", "fonctionnaire_etat"),
        ("fonctionnaire_etat_super_actif", "fonctionnaire_etat"),
        ("policier", "fonctionnaire_etat"),
        ("fonctionnaire_territorial_hospitalier_actif",
         "fonctionnaire_territorial_hospitalier"),
        ("fonctionnaire_hospitalier_actif", "fonctionnaire_territorial_hospitalier"),
        ("aide_soignant", "fonctionnaire_territorial_hospitalier"),
        ("fonctionnaire_territorial_hospitalier_super_actif",
         "fonctionnaire_territorial_hospitalier"),
        ("sapeur_pompier_professionnel", "fonctionnaire_territorial_hospitalier"),
        ("ouvrier_etat_actif", "ouvrier_etat"),
        ("agent_chemins_fer_secondaires_actif", "agent_chemins_fer_secondaires"),
        ("militaire", "fonctionnaire_etat"),
        ("militaire_officier", "fonctionnaire_etat"),
    ):
        for annee in (1950, 1980, 2004, 2005, 2026):
            assert (affiliations.regimes(classe, annee)
                    == affiliations.regimes(commun, annee)), (classe, annee)
    # Le corps des ICNA naît le 2 janvier 1990 : rien avant, l'État ensuite.
    assert not affiliations.regimes("icna", 1980)
    for annee in (1990, 2004, 2005, 2026):
        assert (affiliations.regimes("icna", annee)
                == affiliations.regimes("fonctionnaire_etat", annee)), annee


def test_les_statuts_classes_atteignent_un_regime_qui_sert_la_categorie_active(
        catalogue):
    """Le droit dérogatoire ne s'applique que là où la fiche le déclare.

    `avantages_non_contributifs` porte `categorie_active` sur les régimes du
    code des pensions, la CNRACL et le fonds des ouvriers de l'État, et nulle
    part ailleurs : c'est la garde qui empêche un statut classé d'emporter son
    âge anticipé dans un régime qui n'en connaît pas.
    """

    affiliations = _affiliations()
    particuliers = (set(affiliations.classements_actifs)
                    | set(affiliations.categories_militaires))
    for statut in sorted(particuliers):
        codes = {code for periode in affiliations.periodes(statut)
                 for code in periode["regimes"] or ()}
        servants = [
            code for code in codes
            if any("categorie_active" in ligne["avantages_non_contributifs"]
                   for ligne in catalogue[code].liquidation)
        ]
        assert servants, f"{statut} : aucun régime ne sert la catégorie active"


def test_l_age_differe_des_militaires_suit_le_tableau_de_2025():
    """L'âge de la pension militaire différée (L. 25, 2° à 4°) des nés depuis
    septembre 1971 : le tableau par génération que la loi n° 2025-1403,
    article 105, III, 6°, écrit au G du XXIV de l'article 10 de la loi de 2023,
    pour les pensions qui prennent effet depuis le 1er septembre 2026, et que
    la caisse appliquait déjà par génération ; non la lecture à la date, de
    trois à neuf mois plus tardive pour les nés de 1974 à 1978. Les valeurs
    sont celles du texte (legislation/age_jouissance_differee_militaires_par_version.csv,
    lignes de 2026)."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.tables_du_droit import AgesJouissanceMilitaire

    jouissance = AgesJouissanceMilitaire(RACINE_DONNEES)
    attendu = {1971.667: 52.25, 1972: 52.5, 1973: 52.75, 1974: 52.75, 1975: 52.75,
               1975.25: 53.0, 1976: 53.25, 1977: 53.5, 1978: 53.75, 1979: 54.0,
               1990: 54.0}
    for generation, age in attendu.items():
        assert jouissance.age(generation)[0] == pytest.approx(age), generation


def test_l_age_differe_des_militaires_passe_a_52_ans_sans_palier():
    """L. 25, 2° à 4°, dans sa rédaction du 1er juillet 2011
    (LEGIARTI000023031983) : « avant l'âge de cinquante-deux ans », pour les
    « pensions prenant effet à compter du 1er juillet 2011 » (loi n° 2010-1330,
    article 118, II). Les paliers de l'article 22 de la même loi ne visent que
    « les fonctionnaires relevant de la loi n° 83-634 », et le décret
    n° 2011-2103 ne relève par paliers, pour les militaires, que leurs limites
    d'âge et leurs durées de services : le militaire qui atteint cinquante ans
    depuis le 1er juillet 2011 attend cinquante-deux ans, et le service des
    retraites de l'État donne cet âge à tous ceux nés avant le 1er septembre
    1971."""
    from retraite_notionnelle.config import RACINE_DONNEES
    from retraite_notionnelle.donnees.tables_du_droit import AgesJouissanceMilitaire

    jouissance = AgesJouissanceMilitaire(RACINE_DONNEES)
    assert jouissance.age(1961.25)[0] == pytest.approx(50.0)
    for generation in (1961.5, 1962, 1963, 1964, 1965, 1971.5):
        age, fiabilite = jouissance.age(generation)
        assert age == pytest.approx(52.0), generation
        assert fiabilite.name == "HAUTE", generation


def test_les_tables_de_la_categorie_active_et_des_militaires_sont_completes():
    """Chaque classement déclaré a sa ligne, chaque catégorie militaire aussi.

    Une table qui ne répondrait pas pour un classement déclaré rendrait le
    statut inerte — l'assuré choisirait « catégorie active » et se verrait
    opposer l'âge du sédentaire, sans que rien ne le dise.
    """
    simulateur = _simulateur()
    affiliations = simulateur.affiliations
    actuel = simulateur.scenario_actuel
    actifs = actuel.durees_services_actifs
    ages = actuel.ages_categorie_active
    durees = actuel.durees_services_militaires
    jouissance = actuel.ages_jouissance_militaire
    classements = _cles_de_la_legislation("categorie_active.csv", "classement")
    categories = _cles_de_la_legislation("duree_services_militaires.csv", "categorie")

    assert classements == set(affiliations.classements_actifs.values())
    assert categories == set(affiliations.categories_militaires.values())

    for classement in sorted(classements):
        for generation in (1900, 1955, 1960, 1966.75, 1975, 2005):
            derogation = ages.derogation(classement, generation)
            assert derogation is not None, (classement, generation)
            # L'âge d'annulation de la décote est toujours au-dessus de l'âge
            # d'ouverture : c'est la limite d'âge du grade, ou l'âge anticipé
            # majoré de trois années depuis l'article L. 14 bis.
            assert derogation.age_annulation > derogation.age_ouverture
            # La durée de base, que le décret n° 2011-2103 relève selon
            # l'année où elle est atteinte, non selon la génération.
            assert derogation.services_requis == actifs.duree_de_base(classement)
    # Les deux âges cibles de la loi du 14 avril 2023.
    assert ages.derogation("active", 2000).age_ouverture == pytest.approx(59.0)
    assert ages.derogation("super_active", 2000).age_ouverture == pytest.approx(54.0)
    # Les deux durées cibles de la loi du 9 novembre 2010.
    assert durees.annees_requises("non_officier", 2020)[0] == pytest.approx(17.0)
    assert durees.annees_requises("officier", 2020)[0] == pytest.approx(27.0)
    assert durees.duree_de_base("non_officier") == pytest.approx(15.0)
    assert durees.duree_de_base("officier") == pytest.approx(25.0)
    # Les mêmes marches pour les emplois classés (article 6 du même décret), et
    # pour tous les services publics de l'égoutier.
    assert _cles_de_la_legislation("duree_services_actifs.csv", "classement") == (
        classements | {"egoutier_tous_services"})
    assert actifs.annees_requises("active", 2011.0)[0] == pytest.approx(15.0)
    assert actifs.annees_requises("active", 2012.5)[0] == pytest.approx(15.75)
    assert actifs.annees_requises("active", 2020)[0] == pytest.approx(17.0)
    assert actifs.annees_requises("super_active", 2020)[0] == pytest.approx(27.0)
    assert actifs.annees_requises("egoutier", 2020)[0] == pytest.approx(12.0)
    assert actifs.annees_requises("egoutier_tous_services", 2020)[0] == pytest.approx(32.0)
    # La jouissance différée de l'article L. 25 : l'âge légal moins dix ans.
    assert jouissance.age(1950)[0] == pytest.approx(50.0)
    assert jouissance.age(1965)[0] == pytest.approx(52.0)
    assert jouissance.age(2000)[0] == pytest.approx(54.0)


def test_les_deux_series_de_pib_disent_la_meme_chose():
    """``pib_courant`` donne le niveau, ``pib_nominal`` la variation annuelle.

    Les deux viennent du même idbank INSEE, et se recoupent de 1949 à 2025 : sur
    cette plage, la variation se déduit du niveau. C'est la seule redondance du
    dossier de données — elle existe parce que la variation, elle, remonte à
    1930, là où le niveau manque. Rien ne la vérifiait : une correction apportée
    à l'une des deux séries et pas à l'autre passerait inaperçue, et le modèle
    lirait deux PIB différents selon l'endroit où il regarde.

    La tolérance est celle de l'écriture : le taux est stocké à cinq décimales,
    donc un demi-millionième près.
    """
    import csv

    def serie(nom: str) -> dict[int, float]:
        chemin = RACINE_DONNEES / "reference" / "macro" / nom
        lignes = [
            ligne for ligne in chemin.read_text(encoding="utf-8").splitlines()
            if ligne and not ligne.lstrip().startswith("#")
        ]
        return {
            int(rang[0]): float(rang[1])
            for rang in csv.reader(lignes[1:]) if rang and rang[1]
        }

    niveau = serie("pib_courant.csv")
    taux = serie("pib_nominal.csv")
    recoupees = [a for a in sorted(niveau) if a - 1 in niveau and a in taux]
    assert len(recoupees) > 70, "les deux séries ne se recoupent plus"

    for annee in recoupees:
        attendu = niveau[annee] / niveau[annee - 1] - 1
        assert abs(taux[annee] - attendu) < 5e-6, (
            f"{annee} : pib_nominal dit {taux[annee]:.5f}, le niveau donne "
            f"{attendu:.5f} — les deux séries ont divergé"
        )


# ---------------------------------------------------------------------------
# L'inventaire : tous les régimes, et ce que le catalogue en calcule
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def inventaire():
    from retraite_notionnelle.donnees.regimes import charger_inventaire

    return charger_inventaire(RACINE_DONNEES)


def test_l_inventaire_et_le_catalogue_coincident_sur_les_regimes_calcules(catalogue, inventaire):
    """Le catalogue calcule, l'inventaire énumère ; ils doivent se répondre.

    `docs/limites.md` disait que la liste des régimes manquants n'était
    « dérivée d'aucun fichier, et c'est une limite en soi ». L'inventaire est
    ce fichier : tout régime du catalogue y est, sous son code, marqué
    `modelise` ou `partiel` ; et tout régime marqué ainsi a sa fiche. Une
    fiche ajoutée sans ligne d'inventaire, ou une ligne qui prétend calculer
    ce qu'aucune fiche ne calcule, fait échouer ce test.
    """
    calcules = {ligne.code for ligne in inventaire if ligne.au_catalogue}
    fiches = {regime.code for regime in catalogue}
    assert fiches - calcules == set(), (
        "fiches du catalogue absentes de l'inventaire : "
        + ", ".join(sorted(fiches - calcules))
    )
    assert calcules - fiches == set(), (
        "inventaire dit calculé, mais sans fiche : " + ", ".join(sorted(calcules - fiches))
    )
    absents = {ligne.code for ligne in inventaire if not ligne.au_catalogue}
    assert not (absents & fiches), (
        "marqués sans fiche alors qu'une fiche existe : " + ", ".join(sorted(absents & fiches))
    )


def test_l_inventaire_porte_les_dates_et_la_lignee_des_fiches(catalogue, inventaire):
    """Deux fichiers, une histoire : les dates ne doivent pas diverger."""
    ecarts = []
    for ligne in inventaire:
        if not ligne.au_catalogue:
            continue
        regime = catalogue[ligne.code]
        for champ in ("creation", "fermeture", "extinction", "integre_dans"):
            if getattr(ligne, champ) != getattr(regime, champ):
                ecarts.append(
                    f"{ligne.code}.{champ} : inventaire {getattr(ligne, champ)!r}, "
                    f"fiche {getattr(regime, champ)!r}"
                )
        if tuple(ligne.succede_a) != tuple(regime.succede_a):
            ecarts.append(
                f"{ligne.code}.succede_a : inventaire {ligne.succede_a}, fiche {regime.succede_a}"
            )
    assert not ecarts, "\n".join(ecarts)


def test_l_inventaire_dit_ce_qui_manque_ou_pourquoi_on_s_en_passe(inventaire):
    """Un régime non calculé sans raison écrite est un silence, pas une limite."""
    for ligne in inventaire:
        if ligne.couverture in ("partiel", "a_modeliser", "prestation"):
            assert len(ligne.manque.split()) >= 10, f"{ligne.code} : `manque` trop court"
            assert not ligne.raison_hors_champ, f"{ligne.code} : hors champ ET à modéliser ?"
        elif ligne.couverture == "routage":
            # Une affiliation, pas un régime : le statut qui la porte est
            # nommé, et `manque` dit ce que ce statut ne lit pas encore.
            assert ligne.statuts, f"{ligne.code} : routage sans statut"
            assert len(ligne.manque.split()) >= 10, f"{ligne.code} : `manque` trop court"
            assert not ligne.raison_hors_champ, f"{ligne.code} : routé ET hors champ ?"
        elif ligne.couverture == "hors_champ":
            assert len(ligne.raison_hors_champ.split()) >= 10, (
                f"{ligne.code} : `raison_hors_champ` trop courte"
            )
            assert not ligne.statuts, f"{ligne.code} : hors champ mais routé"
        else:
            assert not ligne.manque and not ligne.raison_hors_champ, (
                f"{ligne.code} : modélisé, mais avec un manque ou une raison d'exclusion"
            )
        for texte in ligne.textes:
            assert len(texte["reference"].split()) >= 3, f"{ligne.code} : référence vide"
            ident = texte["id"]
            assert ident is None or (
                isinstance(ident, str)
                and ident[:8] in ("LEGITEXT", "LEGIARTI", "JORFTEXT", "JORFARTI")
                and len(ident) == 20
            ), f"{ligne.code} : identifiant DILA mal formé {ident!r}"


def test_les_statuts_de_l_inventaire_routent_bien_vers_le_regime(catalogue, inventaire):
    """Les statuts cités sont ceux qui, une année au moins, atteignent le régime."""
    affiliations = _affiliations()
    attendus: dict[str, set[str]] = {}
    for statut in affiliations.codes:
        for periode in affiliations.periodes(statut):
            for code in periode["regimes"] or ():
                attendus.setdefault(code, set()).add(statut)
    ecarts = []
    for ligne in inventaire:
        cites = set(ligne.statuts)
        if ligne.au_catalogue:
            if cites != attendus.get(ligne.code, set()):
                ecarts.append(
                    f"{ligne.code} : inventaire {sorted(cites)}, "
                    f"routage {sorted(attendus.get(ligne.code, set()))}"
                )
        else:
            inconnus = cites - set(affiliations.codes)
            if inconnus:
                ecarts.append(f"{ligne.code} : statuts inconnus {sorted(inconnus)}")
    assert not ecarts, "\n".join(ecarts)


def test_le_document_des_regimes_suit_l_inventaire():
    """`docs/regimes.md` recopiait l'inventaire à la main, et il a vieilli.

    Vingt lignes y étaient encore « à modéliser » quand l'inventaire n'en
    avait plus aucune. Les tableaux et la phrase de compte sont produits par
    `scripts/construire_regimes_md.py` entre deux repères ; ce test refuse un
    document qui ne serait plus ce que le script produit.
    """
    import importlib.util
    from pathlib import Path

    chemin = Path(__file__).resolve().parents[1] / "scripts" / "construire_regimes_md.py"
    specification = importlib.util.spec_from_file_location("construire_regimes_md", chemin)
    module = importlib.util.module_from_spec(specification)
    specification.loader.exec_module(module)
    attendu = module.produire()
    assert attendu == module.DOCUMENT.read_text(encoding="utf-8"), (
        "docs/regimes.md est périmé : lancer python scripts/construire_regimes_md.py"
    )


def test_l_inventaire_couvre_les_regimes_que_le_code_enumere(inventaire):
    """R. 711-1 nomme les régimes spéciaux, D. 643-1 les sections libérales :
    chacun a sa ligne, et les grandes familles ont leurs manquants nommés."""
    codes = {ligne.code for ligne in inventaire}
    for code in ("marins", "mines", "sncf", "chemins_fer_secondaires", "ieg",
                 "banque_de_france", "opera_de_paris", "comedie_francaise",
                 "imprimerie_nationale", "fspoeie", "cnracl", "fonction_publique_etat",
                 "carmf_complementaire", "carcdsf_complementaire", "cavp_complementaire",
                 "carpimko_complementaire", "carpv_complementaire", "cavamac_complementaire",
                 "cavec_complementaire", "cavom_complementaire", "cipav_complementaire",
                 "cprn_complementaire", "cnbf", "micro_entrepreneurs", "asv_conventionnes",
                 "gerants_debits_tabac", "cssm_mayotte", "assemblees_parlementaires",
                 "senateurs", "personnel_assemblee_nationale", "personnel_senat",
                 # Le 25 décembre 2026, trouvé par la seconde analyse de Gemini.
                 "cprn_colmar_metz",
                 # Le 25 décembre 2026, lus sur les listes officielles
                 # (`_listes_officielles.yaml`).
                 "journaux_officiels", "pilotes_maritimes", "polynesie_milieu_rural",
                 "prefecture_haut_rhin", "chemins_fer_afrique_nord",
                 "transports_urbains_afrique_nord",
                 # Le 26 décembre 2026, nommés par la seconde analyse de ChatGPT
                 # et par les comptes de la Cnav.
                 "transports_lyonnais", "chemin_fer_la_mure",
                 # Le 28 décembre 2026, trouvés par la liste de la Cnav et par les
                 # comptes de l'Assemblée nationale, qui paie leurs pensions.
                 "personnel_union_francaise", "assemblee_algerienne",
                 # Le même jour, trouvée dans les comptes des sociétés d'auteurs.
                 "sacem_entraide",
                 # Le 25 décembre, les caisses de retraite supplémentaire.
                 "kerialis", "carco", "cpcea_retraite_supplementaire",
                 "ccpma_retraite_supplementaire", "caisses_entreprise_fermees",
                 "orpesc"):
        assert code in codes, f"{code} manque à l'inventaire"
    # Le 4 octobre 2026 (action 145), les listes des contributeurs au fonds
    # spécial d'allocation vieillesse et les mandats de la Caisse des dépôts ont
    # fait remonter des régimes que l'inventaire ne nommait pas : ils rouvrent la
    # couverture « à modéliser », que ce test fermait. Une telle ligne n'est pas
    # un silence : une fiche de règles la décrit, ou son `manque` dit longuement
    # ce qui bloque et où chercher.
    from retraite_notionnelle.noyau import carte

    decrits = {code for fiche in carte.fiches().values() for code in fiche.get("regimes") or ()}
    for ligne in inventaire:
        assert ligne.couverture in {
            "modelise", "partiel", "prestation", "routage", "hors_champ", "a_modeliser"}
        if ligne.couverture == "a_modeliser":
            assert ligne.code in decrits or len(ligne.manque.split()) >= 40, (
                f"{ligne.code} : à modéliser sans fiche de règles qui la décrive, ni "
                "`manque` qui dise ce qui bloque et où chercher"
            )


def test_le_seuil_d_affiliation_de_l_elu_local_est_lu():
    """L. 382-31 : le régime général n'est dû qu'au-dessus de la moitié du
    plafond ; en deçà, l'élu n'a que l'Ircantec. Sans revenu, la liste des
    régimes POSSIBLES est rendue, celle que l'inventaire attend."""

    affiliations = _affiliations()
    assert affiliations.regimes("elu_local", 2020) == ("regime_general", "ircantec")
    assert affiliations.regimes("elu_local", 2020, revenu=16_000.0, plafond=41_136.0) == (
        "ircantec",
    )
    assert affiliations.regimes("elu_local", 2020, revenu=24_000.0, plafond=41_136.0) == (
        "regime_general", "ircantec",
    )
    # Avant 2013, aucun seuil : l'Ircantec seule, quel que soit le revenu.
    assert affiliations.regimes("elu_local", 2010, revenu=100_000.0, plafond=34_620.0) == (
        "ircantec",
    )
    # Un statut sans seuil rend ses régimes quel que soit le revenu.
    assert affiliations.regimes("salarie_prive_non_cadre", 2020, revenu=1.0, plafond=41_136.0) == (
        "regime_general", "agirc_arrco",
    )


# ---------------------------------------------------------------------------
# Le calendrier des réformes et les articles pivots
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module")
def reformes():
    from retraite_notionnelle.donnees.regimes import charger_reformes

    return charger_reformes(RACINE_DONNEES)


@pytest.fixture(scope="module")
def pivots():
    from retraite_notionnelle.donnees.regimes import charger_pivots

    return charger_pivots(RACINE_DONNEES)


def test_toute_reforme_est_coupee_absorbee_ou_declaree(catalogue, reformes):
    """Une réforme qui touche un régime laisse une trace dans sa fiche.

    Une période qui commence l'année d'effet, ou un drapeau par génération
    qui la porte, ou une déclaration `non_appliquee` avec sa raison. C'est le
    test qui a fait apparaître que les exploitants agricoles se voyaient
    opposer 64 ans dès 2003, que le RAFP ouvrait à 62 ans dès 2005 et que
    l'Ircantec passait à 62 ans deux ans avant la loi Woerth.
    """
    from retraite_notionnelle.donnees.regimes import reformes_non_portees

    manques = reformes_non_portees(catalogue, reformes)
    assert not manques, "\n".join(f"{r} / {c} : {d}" for r, c, d in manques)


def test_une_reforme_de_la_cotisation_ne_se_lit_pas_a_la_liquidation(catalogue, reformes):
    """La SNCF coupe sa liquidation en 2008 et sa cotisation en 1992 puis 2014 :
    la réforme de 2008 est portée, mais une réforme de la retenue ne le serait pas."""
    from dataclasses import replace

    from retraite_notionnelle.donnees.regimes import reformes_non_portees

    reforme = replace(next(r for r in reformes if r.code == "regimes_speciaux_2008"),
                      regimes=("sncf",))
    assert reformes_non_portees(catalogue, (reforme,)) == []
    retenue = replace(reforme, parametres=("taux_cotisation_retraite",))
    assert [code for _, code, _ in reformes_non_portees(catalogue, (retenue,))] == ["sncf"]


def test_le_calendrier_des_reformes_est_coherent(catalogue, reformes):
    codes = {r.code for r in catalogue}
    for reforme in reformes:
        assert reforme.regimes, f"{reforme.code} ne touche aucun régime"
        inconnus = set(reforme.regimes) - codes
        assert not inconnus, f"{reforme.code} : régimes inconnus {sorted(inconnus)}"
        hors_liste = set(reforme.non_appliquee) - set(reforme.regimes)
        assert not hors_liste, f"{reforme.code} : déclarés sans être touchés {sorted(hors_liste)}"
        for code, raison in reforme.non_appliquee.items():
            assert len(raison.split()) >= 10, f"{reforme.code} / {code} : raison trop courte"
        assert reforme.parametres, f"{reforme.code} : aucun paramètre"
        assert len(reforme.texte["reference"].split()) >= 3, f"{reforme.code} : référence vide"
    dates = [r.date for r in reformes]
    assert dates == sorted(dates)


def test_tout_regime_calcule_a_ses_articles_pivots(catalogue, pivots):
    """Chaque fiche dit dans quel texte ses paramètres se lisent — ou pourquoi
    aucun texte de LEGI ne les porte."""
    par_regime, hors_legi = pivots
    codes = {r.code for r in catalogue}
    assert set(par_regime) == codes, (
        f"pivots sans fiche : {sorted(set(par_regime) - codes)} ; "
        f"fiches sans pivot : {sorted(codes - set(par_regime))}"
    )
    for code, liste in par_regime.items():
        if not liste:
            assert len(hors_legi[code].split()) >= 8, f"{code} : raison hors_legi trop courte"
            continue
        for pivot in liste:
            assert len(pivot.texte) >= 8, f"{code} : texte pivot illisible {pivot.texte!r}"
            assert pivot.parametres, f"{code} / {pivot.texte} : aucun paramètre"


# -- tranche B3 : les complémentaires du privé --------------------------------


def test_la_tranche_2_arrco_est_routee_aux_non_cadres_des_1961(catalogue):
    """L'accord de 1961 assied la cotisation jusqu'à trois plafonds : la tranche
    2 des non-cadres existe dès l'origine, et jamais pour un cadre. Il ne joue,
    au non-cadre de l'industrie et du commerce, qu'« avec effet du 1er janvier
    1962 » (art. 1er) : avant, l'UNIRS porte seule les trois plafonds."""

    affiliations = _affiliations()
    for statut, debut in (("salarie_prive_non_cadre", 1962), ("salarie_agricole", 1961)):
        for annee in range(debut, 2019):
            assert "arrco_tranche_2" in affiliations.regimes(statut, annee), (statut, annee)
    for statut in ("salarie_prive_cadre", "personnel_navigant"):
        for annee in range(1947, 2027):
            assert "arrco_tranche_2" not in affiliations.regimes(statut, annee), (statut, annee)
    assert catalogue["arrco_tranche_2"].creation == 1961


def test_les_complementaires_suivent_l_asf_de_1983(catalogue):
    """Avant l'accord du 4 février 1983, taux plein à soixante-cinq ans et
    anticipation abattue à l'âge seul : aucune durée requise. Depuis, la durée
    du régime de base, lue à la génération — jamais un nombre en dur."""
    for code in ("agirc", "arrco", "arrco_tranche_2"):
        for ligne in catalogue[code].liquidation:
            assert ligne["duree_requise_trimestres"] is None, (code, ligne["du"])
            assert ligne["duree_requise_par_generation"] is (ligne["du"] >= "1983"), (
                code, ligne["du"])
            assert ligne["age_ouverture_par_generation"] is (ligne["du"] >= "1983"), (
                code, ligne["du"])
            assert ligne["age_taux_plein_par_generation"] is (ligne["du"] >= "2011"), (
                code, ligne["du"])


def test_le_coefficient_de_solidarite_disparait_en_2024(catalogue):
    """Avenant n° 17 du 22 novembre 2023 : plus de malus temporaire."""
    for ligne in catalogue["agirc_arrco"].liquidation:
        attendu = ligne["du"] < "2024"
        assert ("coefficient_solidarite" in ligne["avantages_non_contributifs"]) is attendu, (
            ligne["du"], ligne["avantages_non_contributifs"])


def test_les_taux_des_complementaires_sont_contractuel_fois_appel(catalogue):
    """Chaque période porte « taux contractuel × taux d'appel », le taux
    d'appel étant celui de regimes/valeurs_point.csv que le moteur retire :
    le quotient doit retomber sur un taux contractuel à quatre décimales."""
    valeurs = _simulateur().scenario_actuel.valeurs_point
    verifiees = 0
    for code in ("agirc", "arrco", "arrco_tranche_2"):
        regime = catalogue[code]
        for ligne in regime.cotisation:
            annee = ligne["du"]
            bareme = en_vigueur_au_jour(regime.structure, f"{annee}-01-01")["points_de"] or code
            achat = valeurs.achat(bareme, annee)
            assert achat is not None, (code, annee)
            contractuel = ligne["taux_cotisation_retraite"] / achat[1]
            assert abs(contractuel * 10000 - round(contractuel * 10000)) < 1e-6, (
                code, annee, ligne["taux_cotisation_retraite"], achat[1])
            verifiees += 1
    assert verifiees >= 70


def test_les_precurseurs_de_l_ircantec_ne_se_recouvrent_pas(catalogue):
    """IPACTE au-dessus du plafond (décret 51-1445, art. 7), IGRANTE sous le
    plafond pour le même agent (décret 59-1569, art. 2) : le statut
    `contractuel_public` route les deux de 1960 à 1970 sur deux assiettes.
    L'IPACTE prend effet le 1er janvier 1949 (décret 51-1445, art. 3)."""

    affiliations = _affiliations()
    assert list(affiliations.regimes("contractuel_public", 1949)) == ["regime_general", "ipacte"]
    assert list(affiliations.regimes("contractuel_public", 1965)) == [
        "regime_general", "ipacte", "igrante"]
    assert catalogue["ipacte"].de_l_annee(1955)[0].assiette == "tranche_b"
    assert catalogue["igrante"].de_l_annee(1965)[0].assiette == "tranche_1"
    assert catalogue["ipacte"].creation == 1949
    assert catalogue["igrante"].creation == 1960


def test_les_entreprises_nouvelles_ont_leur_bareme_et_leurs_statuts(catalogue):
    """L'Agirc a imposé 12 % dès 1983 aux entreprises créées après 1981, l'Arrco
    14 % de tranche 2 dès 1997 à celles créées après 1997 : deux fiches
    parallèles, deux statuts, et le barème de tous avant la création."""

    affiliations = _affiliations()
    nouvelles = catalogue["agirc_entreprises_nouvelles"]
    anciennes = catalogue["agirc"]
    assert nouvelles.a_la_date("1985-01-01").points_de == "agirc"
    # 12 % × 106 % en 1986 contre 8 % × 106 %
    assert nouvelles.de_l_annee(1986)[0].taux_cotisation_retraite > anciennes.de_l_annee(1986)[0].taux_cotisation_retraite * 1.4
    # les deux barèmes se rejoignent en 1996
    assert nouvelles.de_l_annee(2000)[0].taux_cotisation_retraite == pytest.approx(
        anciennes.de_l_annee(2000)[0].taux_cotisation_retraite)
    tranche_2 = catalogue["arrco_tranche_2_entreprises_nouvelles"]
    assert tranche_2.creation == 1997 and not tranche_2.de_l_annee(1996)
    assert tranche_2.a_la_date("1997-01-01").points_de == "arrco"
    assert list(affiliations.regimes("salarie_prive_cadre_entreprise_recente", 1990)) == [
        "regime_general", "arrco", "agirc_entreprises_nouvelles"]
    assert list(affiliations.regimes("salarie_prive_non_cadre_entreprise_recente", 1990)) == [
        "regime_general", "arrco", "arrco_tranche_2"]
    assert list(affiliations.regimes("salarie_prive_non_cadre_entreprise_recente", 2000)) == [
        "regime_general", "arrco", "arrco_tranche_2_entreprises_nouvelles"]


def test_les_effectifs_de_retraites_ne_depassent_pas_le_tous_regimes_par_caisse():
    """Contrôle de cohérence interne de l'EACR, et de son piège.

    La ligne « tous régimes » compte des PERSONNES ; les autres comptent des
    droits, et un polypensionné en a plusieurs. Deux conséquences se
    vérifient : aucune caisse prise seule ne peut dépasser le total des
    personnes, et leur somme doit au contraire le dépasser — si elle ne le
    dépassait pas, c'est que la série aurait été mal lue.
    """
    from retraite_notionnelle.donnees.effectifs import EffectifsRetraites

    effectifs = EffectifsRetraites(RACINE_DONNEES)
    caisses = [c for c in effectifs.caisses() if c != EffectifsRetraites.TOUS_REGIMES]
    assert len(caisses) >= 25
    for annee in (2004, 2014, 2024):
        personnes = effectifs.effectif(EffectifsRetraites.TOUS_REGIMES, annee)
        droits = sum(effectifs.effectif(caisse, annee) for caisse in caisses)
        assert personnes > 10e6
        assert droits > personnes
        for caisse in caisses:
            assert effectifs.effectif(caisse, annee) < personnes, f"{caisse}/{annee}"


def test_les_effectifs_de_retraites_sont_estimes_hors_de_la_fenetre_publiee():
    """La reconduction du bord ne doit jamais se donner pour une observation.

    La DREES publie 2004-2024 ; le modèle a besoin de 1959 à 2070. Les années
    empruntées portent le niveau ``estimee``, et c'est lui qui, remontant par le
    maillon le plus faible, qualifie les agrégats de la page « Coût ».
    """
    from retraite_notionnelle.donnees.effectifs import EffectifsRetraites

    effectifs = EffectifsRetraites(RACINE_DONNEES)
    assert effectifs.fiabilite("cnav", 2024) == Fiabilite.CERTIFIEE
    assert effectifs.fiabilite("cnav", 1960) == Fiabilite.ESTIMEE
    assert effectifs.fiabilite("cnav", 2070) == Fiabilite.ESTIMEE
    assert effectifs.effectif("cnav", 1960) == effectifs.effectif(
        "cnav", effectifs.serie("cnav").premiere_annee)


def test_la_distribution_des_pensions_est_une_partition():
    """Des tranches contiguës de cent euros, et une seule tranche ouverte.

    Un trou ou un recouvrement dans les bornes ferait compter deux fois — ou
    zéro fois — une part de la population, et le coût d'un plancher
    différentiel s'en trouverait faux sans que rien ne le signale.
    """
    from retraite_notionnelle.donnees.distribution import DistributionPensions

    for sexe in ("ensemble", "H", "F"):
        distribution = DistributionPensions(RACINE_DONNEES, sexe=sexe)
        assert distribution.somme_des_parts == pytest.approx(1.0, abs=1e-3)
        assert distribution.fiabilite == Fiabilite.CERTIFIEE
        tranches = distribution.tranches
        assert tranches[0].borne_inferieure == 0.0
        assert tranches[-1].ouverte
        for precedente, suivante in zip(tranches, tranches[1:]):
            assert precedente.borne_superieure == suivante.borne_inferieure
            assert suivante.borne_inferieure - precedente.borne_inferieure == 100.0


# -- le patrimoine des ménages : ce qu'une succession couvre --------------------


def test_le_patrimoine_des_menages_dit_ce_qu_une_succession_couvre():
    """Le fichier porte les retraités du COR et les déciles de l'INSEE, et la
    couverture d'une avance en décroît : entière pour rien, faible pour une
    avance que peu de successions atteignent."""
    from retraite_notionnelle.donnees.patrimoine import (
        PatrimoineMenages, repartition_normale,
    )

    patrimoine = PatrimoineMenages(RACINE_DONNEES)
    assert {"retraites", "retraites_q1", "ensemble"} <= set(patrimoine.populations)
    modestes = patrimoine.distribution("retraites_q1")
    retraites = patrimoine.distribution("retraites")
    ensemble = patrimoine.distribution("ensemble")
    assert modestes.forme == "log-normale" and modestes.annee == 2018
    assert retraites.forme == "quantiles" and ensemble.forme == "quantiles"
    assert ensemble.annee >= 2024
    assert patrimoine.fiabilite("retraites") == Fiabilite.HAUTE
    for distribution in (modestes, retraites, ensemble):
        assert distribution.couverture(0.0) == 1.0
        precedente = 1.0
        for avance in (1e3, 1e4, 1e5, 1e6, 1e7):
            couverture = distribution.couverture(avance)
            assert 0.0 <= couverture <= precedente
            precedente = couverture
    # Les retraités modestes couvrent moins qu'un retraité quelconque, et la
    # log-normale rend sa médiane : la moitié des ménages est dessous.
    assert modestes.couverture(1e5) < retraites.couverture(1e5)
    assert repartition_normale(0.0) == pytest.approx(0.5)
    assert repartition_normale(1.96) == pytest.approx(0.975, abs=1e-4)
    # Sur les quantiles, une avance sous le premier point est presque toute
    # couverte, et une avance au-delà du dernier ne l'est qu'à hauteur de la
    # masse : la fonction de quantile est plate au-delà, pas prolongée.
    assert retraites.couverture(10_000) > 0.9
    assert retraites.couverture(1e7) < 0.05


def test_le_patrimoine_des_defunts_recoupe_celui_des_menages():
    """Le patrimoine des personnes décédées en 2018, par décile (Cour des
    comptes, graphique n° 18, d'après la DG Trésor), recoupe la reprise sur
    succession (action 47) sans qu'aucun calcul le lise.

    Le recoupement : chaque décile porté à sa moyenne, une succession couvre
    au plus ``Σ 0,1·min(avance, moyenne)`` d'une avance — une borne HAUTE, la
    fonction ``min`` étant concave. Elle reste pourtant sous la couverture
    que le modèle tire des ménages de retraités, à toute avance de 5 000 à
    150 000 € : un ménage n'est pas une personne, et un défunt sur dix ne
    laisse rien.
    """
    from retraite_notionnelle import memoire
    from retraite_notionnelle.donnees.patrimoine import PatrimoineMenages

    chemin = "data/reference/macro/patrimoine_defunts.csv"
    assert chemin in memoire.HORS_DU_MODELE
    with (RACINE_DONNEES.parent / chemin).open(encoding="utf-8") as flux:
        lignes = list(csv.DictReader(l for l in flux if not l.lstrip().startswith("#")))
    assert {ligne["annee"] for ligne in lignes} == {"2018"}
    assert {ligne["source_id"] for ligne in lignes} == {"cdc_successions_2024_donnees"}
    moyennes = [int(ligne["patrimoine_moyen"])
                for ligne in sorted(lignes, key=lambda l: int(l["decile"]))]
    assert len(moyennes) == 10 and moyennes == sorted(moyennes)
    # Les trois valeurs que le texte du rapport écrit (p. 65).
    assert (moyennes[0], moyennes[1], moyennes[9]) == (0, 7_000, 1_350_000)

    retraites = PatrimoineMenages(RACINE_DONNEES).distribution("retraites")
    assert retraites.annee == 2018
    for avance in (5_000, 10_000, 20_000, 50_000, 100_000, 150_000):
        defunts = sum(0.1 * min(avance, moyenne) for moyenne in moyennes) / avance
        assert defunts < retraites.couverture(avance), avance


# -- la veille du droit : ses sources et son journal ----------------------------


def _registre_de_veille() -> dict:
    import yaml

    chemin = RACINE_DONNEES / "reference" / "legislation" / "veille.yaml"
    return yaml.safe_load(chemin.read_text(encoding="utf-8"))


def _journal_de_veille() -> dict[str, dict]:
    import yaml

    dossier = RACINE_DONNEES / "reference" / "legislation" / "journal_de_veille"
    return {chemin.name: yaml.safe_load(chemin.read_text(encoding="utf-8"))
            for chemin in sorted(dossier.iterdir())}


def test_le_journal_de_veille_est_tenu():
    """Chaque veille consigne ce qu'elle a consulté, trouvé et laissé.

    Le 17 septembre 2026, les âges légaux certifiés du dépôt dataient d'un
    dump LEGI antérieur à la loi qui les avait changés, et rien ne le disait.
    Le registre de veille a été la réponse. Ses règles sont devenues les
    fiches de la carte (``tests/test_carte.py`` en tient la forme) ; il garde
    les sources à consulter à chaque session, et le journal des veilles, dont
    ce test impose la forme. `scripts/veille_droit.py` dit ce qui a vieilli ;
    `docs/veille_droit.md` dit la règle.

    Le journal est sorti du registre le 6 octobre 2026 (action 148) : une
    entrée par fichier, nommé de sa date et de son sujet. Dans le registre,
    deux sessions qui consignaient leur veille le même jour écrivaient à la
    même place ; le conflit mettait en commun leur ligne `- date:`, et le
    résoudre à la hâte collait la seconde entrée sous la première, que YAML
    effaçait sans erreur.
    """
    import re

    registre = _registre_de_veille()
    assert set(registre) == {"sources_a_consulter"}, sorted(registre)
    assert registre["sources_a_consulter"], "aucune source à consulter"
    for source in registre["sources_a_consulter"]:
        assert len(str(source["nom"]).split()) >= 2, source
        assert len(str(source["quoi"]).split()) >= 6, source["nom"]
    nom = re.compile(r"(\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.yaml")
    champs = {"date", "session", "consulte", "trouve", "reste", "prochaine_veille"}
    journal = _journal_de_veille()
    assert journal, "journal vide"
    vues = set()
    for fichier, consigne in journal.items():
        forme = nom.fullmatch(fichier)
        assert forme, f"{fichier} : AAAA-MM-JJ-sujet.yaml, sans majuscule ni accent"
        assert isinstance(consigne, dict) and set(consigne) <= champs, (
            f"{fichier} : des champs hors de {sorted(champs)}")
        assert str(consigne["date"]) == forme.group(1), (
            f"{fichier} : le nom ne porte pas la date de l'entrée")
        for champ in ("session", "consulte", "trouve", "reste"):
            assert len(str(consigne[champ]).split()) >= 3, (fichier, champ)
        cle = (str(consigne["date"]), consigne["session"])
        assert cle not in vues, f"{fichier} : une autre entrée a sa date et sa session"
        vues.add(cle)


def test_la_structure_de_financement_dit_qui_paie_chaque_regime():
    """Ce que le coefficient d'équilibre agrégé ne distingue pas.

    `equilibre.py` sait que l'État verse une contribution d'équilibre au
    système ; il ne sait pas à qui. Cette série le dit régime par régime, et
    c'est ce qui permet de séparer le coût d'une réforme pour l'État de son
    coût pour les caisses.
    """
    from retraite_notionnelle.donnees.financement_regimes import StructureFinancement

    structure = StructureFinancement(RACINE_DONNEES)

    # L'État finance l'essentiel du régime de ses propres fonctionnaires, et
    # rien du tout à la CNRACL, dont le déficit n'est couvert par personne.
    assert structure.part_etat("fonction_publique_etat", 2023) > 0.8
    assert structure.part_etat("cnracl", 2023) == 0.0
    assert structure.part_decouvert("cnracl", 2070) > 0.4

    # La SNCF bascule d'un régime cotisé à un régime subventionné.
    assert structure.part_etat("sncf", 2023) < structure.part_etat("sncf", 2070)

    # LES ANNÉES SONT ÉPARSES, et la classe refuse d'interpoler : le classeur
    # ne publie que six ou sept dates, et inventer la trajectoire entre elles
    # serait exactement ce que le dépôt s'interdit.
    assert 2024 not in structure.annees("cnracl")
    with pytest.raises(KeyError):
        structure.ventilation("cnracl", 2024)


def test_ce_que_l_etat_verse_recoupe_le_jaune_pensions_2027():
    """Les postes du COR que la page « Coût » lit, confrontés au jaune 2027.

    La page lit chez le COR ce que l'État verse au système — sa contribution
    d'équilibre, ses subventions — et, régime par régime, la part de chacun
    que l'État finance. Le jaune pensions annexé au PLF 2027 compte les mêmes
    flux à la source, en millions d'euros de 2025, et attrape une ERREUR
    D'ÉTIQUETTE, un poste lu sous un autre nom, que rien d'autre ne verrait :

    - les subventions d'équilibre de 2025, 6 009 M€ aux régimes spéciaux
      (tableau 5) et 1 654 M€ aux ouvriers de l'État (tableau 23), contre
      7 592 M€ dans les comptes du COR ;
    - la contribution d'équilibre de l'État, 48 006 M€ d'État-employeur au
      programme 741 (tableau D-3), contre 48 708 M€ ;
    - la part de l'État de la SNCF, de la RATP, des marins, des mines et des
      ouvriers de l'État, celle du COR de 2023 contre la subvention de 2025
      rapportée aux dépenses, à deux points et demi près : la bascule de
      2025, où la CNAV équilibre les régimes fermés et l'État la compense,
      n'a pas déplacé ces parts ;
    - et la fonction publique d'État, dont la « contribution d'équilibre de
      l'État » du COR, 86,0 % en 2023, est celle de TOUS ses employeurs —
      85,8 % au tableau D-3 —, dont 74,3 points de l'État lui-même. Le test le
      fige, pour que personne ne relise ce poste comme ce que l'État seul
      verse.

    LA BANDE DIT LE MILLÉSIME : deux exercices, deux années ; les écarts
    mesurés sont de 1,5 % au plus sur les montants et de 2,4 points sur les
    parts.
    """
    from retraite_notionnelle.donnees.financement_regimes import StructureFinancement

    comptes = ComptesRetraite(RACINE_DONNEES)
    ressources = comptes.ressource(2025) * comptes.pib(2025)
    subventions = comptes.part("subventions_equilibre", 2025) * ressources
    contribution = comptes.part("contribution_equilibre_etat", 2025) * ressources
    assert subventions == pytest.approx(6_009 + 1_653.8, rel=0.05)
    assert contribution == pytest.approx(48_006, rel=0.05)

    # Subvention de l'État et dépenses du régime en 2025, en millions d'euros :
    # tableau 5 du jaune, tableau 23 pour les ouvriers de l'État.
    jaune_2025 = {
        "sncf": (3_281, 5_616),
        "ratp": (886, 1_424),
        "enim": (799, 1_067),
        "canssm": (882, 1_094),
        "fspoeie": (1_653.8, 2_104.0),
    }
    structure = StructureFinancement(RACINE_DONNEES)
    for regime, (subvention, depenses) in jaune_2025.items():
        assert structure.part_etat(regime, 2023) == pytest.approx(
            subvention / depenses, abs=0.03), regime

    # Le programme 741 en 2023 (tableau D-3) : l'État-employeur, ses
    # établissements publics et autres employeurs, La Poste et Orange, sur le
    # total des recettes.
    etat, etablissements, poste, recettes = 44_439, 6_344, 499, 59_780
    part_etat = structure.part_etat("fonction_publique_etat", 2023)
    assert part_etat == pytest.approx((etat + etablissements + poste) / recettes, abs=0.01)
    assert part_etat - etat / recettes > 0.10


def test_les_cotisants_par_regime_sont_lus_et_projetes():
    """La série que le côté recette de la page « Coût » n'avait pas.

    Le classeur par régime du COR est la seule source publique qui donne les
    cotisants des treize caisses des cas types à la même maille, et qui les
    projette : les régimes fermés par la réforme de 2023 s'y éteignent.
    """
    from retraite_notionnelle.donnees.cotisants import (
        EffectifsCotisants, partage_fonction_publique_etat,
    )

    cotisants = EffectifsCotisants(RACINE_DONNEES)
    # Chaque caisse que la grille des cas types réclame est servie.
    for cas in CAS_TYPES:
        for caisse in cas.caisses:
            assert cotisants.effectif(caisse, 2030) > 0, (cas.code, caisse)
    # Les chiffres du classeur, à l'unité : la Cnav et la SNCF de 2023.
    assert cotisants.effectif("cnav", 2023) == 22_257_775
    assert cotisants.effectif("sncf", 2023) == 112_232
    assert cotisants.effectif("sncf", 2070) == 0.0
    assert cotisants.effectif("cnieg", 2070) == 51
    # Le CRPCEN est publié en milliers et rendu en personnes.
    assert cotisants.effectif("crpcen", 2023) == 60_378
    # La feuille du FSPOEIE l'annonce aussi, mais ses cotisants sont en
    # millions : 17 349 en 2024, que le jaune pensions annexé au PLF 2027
    # recoupe (16 079 au 31 décembre 2024, tableau D-5 bis), et non dix-sept.
    assert cotisants.effectif("fspoeie", 2024) == 17_349
    # Le partage civils/militaires somme à un, et ses deux lignes ne prétendent
    # pas à mieux qu'« estimée ».
    assert sum(partage_fonction_publique_etat().values()) == pytest.approx(1.0)
    assert cotisants.fiabilite("fonction_publique_etat_militaire", 2023) == Fiabilite.ESTIMEE
    # Hors de la fenêtre publiée, le bord est reconduit au niveau « estimée ».
    assert cotisants.fiabilite("cnav", 2000) == Fiabilite.ESTIMEE
    assert cotisants.effectif("cnav", 2000) == cotisants.effectif("cnav", 2010)
    with pytest.raises(KeyError):
        cotisants.serie("caisse_inconnue")


def test_les_cotisants_du_cor_recoupent_le_jaune_pensions_2027():
    """Les cotisants qui pèsent la recette de la page « Coût », à la source.

    Le COR projette en moyenne annuelle ; le jaune pensions annexé au PLF 2027
    compte au 31 décembre ce que les caisses ont constaté (tableaux D-5 et
    D-5 bis). Pour 2024, la moyenne des deux fins d'année encadre la valeur du
    COR à moins de 5 % pour les trois régimes de la fonction publique : 3,7 %
    de plus pour l'État, qui compte des cotisants distincts quand le jaune
    compte ses comptes individuels actifs, 1,0 % pour la CNRACL, 4,4 % pour
    les ouvriers de l'État. C'est le contrôle qui manquait quand la série
    comptait dix-sept cotisants au FSPOEIE.
    """
    from retraite_notionnelle.donnees.cotisants import EffectifsCotisants

    cotisants = EffectifsCotisants(RACINE_DONNEES)
    # Cotisants au 31 décembre 2023 puis 2024 : civils et militaires de
    # l'État, territoriaux et hospitaliers de la CNRACL, ouvriers de l'État.
    jaune = {
        "fonction_publique_etat": (1_650_992 + 323_701, 1_631_532 + 320_617),
        "cnracl": (1_379_496 + 815_785, 1_346_132 + 805_562),
        "fspoeie": (17_144, 16_079),
    }
    for caisse, (fin_2023, fin_2024) in jaune.items():
        assert cotisants.effectif(caisse, 2024) == pytest.approx(
            (fin_2023 + fin_2024) / 2, rel=0.05), caisse


def test_les_retraites_que_le_cor_projette_recoupent_le_jaune_pensions_2027():
    """Les retraités de la fonction publique au-delà de la dernière enquête.

    La grille pèse ses cas types par les retraités de chaque caisse que la DREES
    dénombre jusqu'en 2024, puis, pour les trois caisses de la fonction
    publique, par ceux que le COR leur projette (classeur par régime de juin
    2024, ``EffectifsRetraites.CAISSES_PROJETEES``) : c'est là que le
    vieillissement des agents, que le jaune pensions annexé au PLF 2027 décrit
    (graphiques 87 à 91), entre dans le modèle. Le jaune compte au 31 décembre
    ce qui s'est passé la première année (tableau A-3) : de 2024 à 2025, les
    pensionnés de droit direct de la CNRACL ont crû de 2,7 %, ceux de l'État de
    0,1 % pour les civils, La Poste et Orange comprises, et de 0,5 % pour les
    militaires ; le COR leur projetait 3,1, 0,3 et 1,1 %. Six dixièmes de point
    au plus.

    Et les trois tableaux du jaune bouclent : les pensions de droit direct
    entrées en paiement en 2025 (tableau B-12), moins les décès de pensionnés
    de l'année (tableau B-13), font la variation du stock à 0,03 % près. Les
    décès que confronte ``test_les_deces_de_2025_recoupent_le_facteur_des_pensionnes_civils``
    sont donc bien ceux de ce stock.
    """
    chemin = RACINE_DONNEES / "reference" / "regimes" / "retraites_projetes.csv"
    cor: dict[str, dict[int, float]] = {}
    with chemin.open(encoding="utf-8") as flux:
        for ligne in csv.DictReader(l for l in flux if not l.startswith("#")):
            cor.setdefault(ligne["caisse"], {})[int(ligne["annee"])] = float(ligne["retraites"])
    # Stock de droit direct au 31 décembre 2024 et 2025 (tableau A-3), entrées
    # de 2025 (tableau B-12) et décès de 2025 (tableau B-13).
    jaune = {
        "fonction_publique_etat_civile": (1_654_863, 1_656_399, 47_104, 45_591),
        "fonction_publique_etat_militaire": (406_645, 408_750, 10_691, 8_617),
        "cnracl": (1_430_982, 1_470_309, 69_650, 30_726),
    }
    for caisse, (fin_2024, fin_2025, entrees, deces) in jaune.items():
        assert caisse in EffectifsRetraites.CAISSES_PROJETEES, caisse
        assert fin_2024 + entrees - deces == pytest.approx(fin_2025, rel=3e-4), caisse
        projetee = cor[caisse][2025] / cor[caisse][2024] - 1.0
        constatee = fin_2025 / fin_2024 - 1.0
        assert projetee == pytest.approx(constatee, abs=0.01), caisse



def test_les_coefficients_de_fusion_se_recalculent_depuis_les_valeurs_de_point():
    """Un changement d'unité n'est pas un nombre à recopier, c'est un quotient.

    `conversions_points.csv` portait pour l'Agirc 0,347798289 alors que son
    propre commentaire prescrivait le rapport des valeurs de service au
    31 décembre 2018 — 0,4378 ÷ 1,2588 = 0,347791548. Rien ne recalculait le
    nombre, donc rien ne voyait l'écart : 1,9 × 10⁻⁵, soit huit centimes par
    tranche de mille points Agirc sur chaque pension complémentaire du
    scénario 1. Le calculateur public de la caisse l'a levé le 22 septembre
    2026 ; ce test le tiendrait sans lui, les deux valeurs de service étant
    certifiées dans le dépôt.

    Les deux quotients vérifiés ici sont ceux dont les DEUX bornes sont dans
    `valeurs_point.csv`. Les autres coefficients du fichier ne s'y ramènent
    pas — la CARMF tient le sien de ses statuts, l'Ircantec vaut un par
    construction — et leur commentaire le dit.
    """
    def valeur_service(regime, annee):
        chemin = RACINE_DONNEES / "reference" / "regimes" / "valeurs_point.csv"
        with chemin.open(encoding="utf-8") as f:
            for ligne in csv.DictReader(l for l in f if not l.startswith("#")):
                if (ligne["regime"] == regime and int(ligne["annee"]) == annee
                        and ligne["mesure"] == "valeur_service"):
                    return float(ligne["valeur"]), ligne["fiabilite"]
        raise AssertionError(f"valeur de service absente : {regime} {annee}")

    chemin = RACINE_DONNEES / "reference" / "regimes" / "conversions_points.csv"
    with chemin.open(encoding="utf-8") as f:
        conversions = {
            (l["regime"], int(l["annee_effet"])): float(l["coefficient"])
            for l in csv.DictReader(x for x in f if not x.startswith("#"))
        }

    # L'Agirc : le point vaut ce que son ancienne valeur de service pèse dans
    # celle du régime unifié. La caisse publie 437,80 € pour mille points.
    agirc, fiab_agirc = valeur_service("agirc", 2018)
    arrco, fiab_arrco = valeur_service("arrco", 2018)
    assert fiab_agirc == fiab_arrco == "certifiee"
    # Tolérance : l'unité du dernier chiffre écrit (neuf décimales). L'erreur
    # que ce test doit attraper valait 6,7 × 10⁻⁶, soit six mille fois plus.
    assert conversions[("agirc", 2019)] == pytest.approx(agirc / arrco, abs=1e-9)
    assert 1000 * conversions[("agirc", 2019)] * arrco == pytest.approx(437.80, abs=0.005)

    # L'Arrco garde son point : la valeur de service du régime unifié EST la
    # sienne, le quotient vaut donc exactement un.
    assert conversions[("arrco", 2019)] == pytest.approx(1.0, abs=1e-9)


def test_la_valeur_datee_du_31_decembre_est_celle_de_l_annee():
    """La table datée et la série annuelle disent la même chose.

    `valeurs_service_datees.csv` date chaque valeur de service au jour de son
    effet, celle que la liquidation sert ; `valeurs_point.csv` garde, par
    année, celle du 31 décembre, que la fédération certifie. La valeur datée
    en vigueur au 31 décembre de chaque année est donc la valeur annuelle, au
    millionième d'euro, à la même fiabilité — une année sans ligne datée, sans
    relèvement, garde celle d'avant. Au-delà de la dernière ligne datée, une
    valeur annuelle ne se certifie pas sans sa décision : la ligne du
    1er novembre manque."""
    dossier = RACINE_DONNEES / "reference" / "regimes"
    with (dossier / "valeurs_point.csv").open(encoding="utf-8") as f:
        annuelles = {
            (l["regime"], int(l["annee"])): (float(l["valeur"]), l["fiabilite"])
            for l in csv.DictReader(x for x in f if not x.startswith("#"))
            if l["mesure"] == "valeur_service"
        }
    datees: dict[str, list[tuple[tuple[int, int], float, str]]] = {}
    with (dossier / "valeurs_service_datees.csv").open(encoding="utf-8") as f:
        for l in csv.DictReader(x for x in f if not x.startswith("#")):
            annee, mois, jour = (int(n) for n in l["date_effet"].split("-"))
            assert jour == 1 and 1 <= mois <= 12, (l["regime"], l["date_effet"])
            datees.setdefault(l["regime"], []).append(
                ((annee, mois), float(l["valeur"]), l["fiabilite"]))
    assert {"agirc", "arrco", "unirs", "agirc_arrco"} <= set(datees)
    for regime, lignes in datees.items():
        dates = [d for d, _, _ in lignes]
        assert dates == sorted(set(dates)), f"{regime} : dates en double ou en désordre"
        derniere_datee = dates[-1][0]
        en_vigueur = None
        for annee in range(dates[0][0], derniere_datee + 1):
            for date_effet, valeur, fiabilite in lignes:
                if date_effet[0] == annee:
                    en_vigueur = (valeur, fiabilite)
            annuelle = annuelles.get((regime, annee))
            assert annuelle is not None, f"{regime} {annee} : sans valeur annuelle"
            assert en_vigueur[0] == pytest.approx(annuelle[0], abs=1.5e-6), (regime, annee)
            assert en_vigueur[1] == annuelle[1], (regime, annee)
        for (autre, annee), (valeur, fiabilite) in annuelles.items():
            if autre == regime and annee > derniere_datee:
                assert fiabilite != "certifiee" and valeur == pytest.approx(en_vigueur[0]), (
                    f"{regime} {annee} : la valeur annuelle change ou se certifie, "
                    "la décision qui la fixe manque à la table datée")
    # Les dates des relèvements, pour l'Agirc-Arrco : le régime naît au
    # 1er janvier 2019 avec la valeur de l'Arrco, puis se relève chaque
    # 1er novembre (accord du 17 novembre 2017, article 27).
    unifie = datees["agirc_arrco"]
    assert unifie[0][:2] == ((2019, 1), 1.2588)
    assert all(mois == 11 for (_, mois), _, _ in unifie[1:])


#: Les relèvements du point Agirc-Arrco, que la compilation de la fédération au
#: 1er novembre 2026 imprime en regard de chaque valeur (page 2), gels compris ;
#: celui de 2026, le conseil d'administration l'a décidé le 14 octobre 2026.
RELEVEMENTS_AGIRC_ARRCO = {
    "2019-11-01": 0.01, "2020-11-01": 0.0, "2021-11-01": 0.01, "2022-11-01": 0.0512,
    "2023-11-01": 0.049, "2024-11-01": 0.016, "2025-11-01": 0.0, "2026-11-01": 0.014,
}


def test_chaque_valeur_de_service_agirc_arrco_suit_le_relevement_publie():
    """Chaque valeur de service datée est la précédente relevée du taux que la
    fédération imprime en regard, arrondie au dix-millième d'euro — au plus
    près, non tronquée, ce qui eût donné 1,2713 € en 2019 et 1,4385 € en 2024.
    La dernière, 1,4587 € au 1er novembre 2026, est certifiée comme les
    autres."""
    with (RACINE_DONNEES / "reference" / "regimes" / "valeurs_service_datees.csv").open(
            encoding="utf-8") as f:
        unifie = {
            l["date_effet"]: (float(l["valeur"]), l["fiabilite"])
            for l in csv.DictReader(x for x in f if not x.startswith("#"))
            if l["regime"] == "agirc_arrco"
        }
    dates = sorted(unifie)
    assert dates[1:] == sorted(RELEVEMENTS_AGIRC_ARRCO)
    for avant, date_effet in zip(dates, dates[1:]):
        attendue = round(unifie[avant][0] * (1 + RELEVEMENTS_AGIRC_ARRCO[date_effet]), 4)
        assert unifie[date_effet][0] == attendue, date_effet
    assert unifie["2026-11-01"] == (1.4587, "certifiee")
    assert {fiabilite for _, fiabilite in unifie.values()} == {"certifiee"}


# -- les interrupteurs, renvois aux fiches (phase 6) -------------------------


def test_chaque_interrupteur_renvoie_a_une_fiche_qui_le_declare():
    """Un interrupteur ne porte plus de valeur : il nomme la fiche de la carte
    qui décrit la règle, et c'est elle qui déclare ce que le moteur lit
    (docs/architecture.md, phase 6). Le chargeur le refuse autrement ; ce test
    le dit fichier par fichier, et dit aussi qu'aucune fiche ne déclare un
    interrupteur que nulle ligne ne lui demande."""
    from retraite_notionnelle.donnees.regimes import (
        INTERRUPTEURS, fiches_de_regimes, interrupteurs_de_la_fiche)

    demandes: dict[str, set[str]] = {}
    for chemin, fiche in fiches_de_regimes(RACINE_DONNEES):
        lignes = [*fiche["liquidation"], *fiche["cotisation"], *fiche.get("servi", [])]
        for ligne in lignes:
            for champ in INTERRUPTEURS:
                renvoi = ligne.get(champ)
                if renvoi is None:
                    continue
                assert isinstance(renvoi, str), (chemin.name, ligne["du"], champ)
                assert champ in interrupteurs_de_la_fiche(RACINE_DONNEES, renvoi), (
                    chemin.name, ligne["du"], champ, renvoi)
                demandes.setdefault(renvoi, set()).add(champ)
    for chemin in sorted((RACINE_DONNEES / "reference" / "regles").glob("*.yaml")):
        declares = set(interrupteurs_de_la_fiche(RACINE_DONNEES, chemin.stem))
        assert declares <= set(INTERRUPTEURS), (chemin.stem, declares - set(INTERRUPTEURS))
        assert declares == demandes.get(chemin.stem, set()), (
            f"{chemin.stem} déclare {sorted(declares)}, les lignes lui demandent "
            f"{sorted(demandes.get(chemin.stem, set()))}")


def test_le_schema_dit_les_interrupteurs_que_le_chargeur_connait():
    """`_schema.yaml` marque `renvoi: true` les champs que le chargeur résout, avec
    le même défaut ; et toute valeur qu'une fiche déclare est l'une de celles que
    le schéma énumère."""
    import yaml

    from retraite_notionnelle.donnees.regimes import (
        INTERRUPTEURS, interrupteurs_de_la_fiche)

    schema = yaml.safe_load(
        (RACINE_DONNEES / "reference" / "regimes" / "_schema.yaml").read_text(
            encoding="utf-8"))["champs_periode"]
    marques = {c: v for c, v in schema.items() if isinstance(v, dict) and v.get("renvoi")}
    assert set(marques) == set(INTERRUPTEURS)
    for champ, entree in marques.items():
        assert entree.get("defaut") == INTERRUPTEURS[champ], champ
    for chemin in sorted((RACINE_DONNEES / "reference" / "regles").glob("*.yaml")):
        for champ, valeur in interrupteurs_de_la_fiche(RACINE_DONNEES, chemin.stem).items():
            assert valeur in marques[champ]["valeurs"], (chemin.stem, champ, valeur)
            assert valeur != INTERRUPTEURS[champ], (chemin.stem, champ, "le défaut")


def test_le_chargeur_refuse_un_interrupteur_qui_ne_renvoie_pas(tmp_path):
    """Une valeur écrite à la place du renvoi, une fiche qui n'existe pas, une
    fiche qui ne déclare pas le champ : aucun ne vaut le défaut en silence."""
    import shutil

    import yaml

    source = RACINE_DONNEES / "reference"
    dossier = tmp_path / "reference" / "regimes"
    dossier.mkdir(parents=True)
    shutil.copytree(source / "regles", tmp_path / "reference" / "regles")
    shutil.copy(source / "regimes" / "_schema.yaml", dossier / "_schema.yaml")
    regime = lire_fiche_de_regime(source / "regimes" / "avts.yaml")
    for renvoi, message in ((True, "et non à la valeur"),
                            ("nexiste_pas", "qui n'existe pas"),
                            ("salaire_annuel_moyen", "ne déclare pas")):
        fausse = {**regime, "liquidation": [{**l, "decote_par_generation": renvoi}
                                            for l in regime["liquidation"]]}
        (dossier / "avts.yaml").write_text(yaml.safe_dump(fausse, allow_unicode=True),
                                           encoding="utf-8")
        with pytest.raises(ValueError, match=message):
            CatalogueRegimes(tmp_path)
