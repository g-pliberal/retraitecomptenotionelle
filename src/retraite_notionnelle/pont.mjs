/**
 * Le pont : ce que la fabrique fait calculer au moteur JavaScript, par node
 * (action 161, étape 5 ; note de décision 0003). `pont.py` le lance.
 *
 * Il lit sur son entrée standard `{paquet, demande}`. `paquet` est celui sur
 * lequel calculer : celui que la fabrique s'apprête à écrire, sans ses
 * agrégats, pour que le portage calcule sur les données du jour, et non sur
 * le paquet qu'elle va remplacer ; `null` lit `moteur/donnees.json`. `demande`
 * en porte une seule de ces lectures :
 *
 * - `carrieres` : `{cas: [{cle, options}], scenarios, univers, parametres}` —
 *   chaque carrière d'un seul statut, aux options de `carriereSimple`, simulée
 *   sous les réglages de référence, ou sous les `parametres` d'une étude quand
 *   la demande en porte (`simulateurSous`) : l'année de son départ et celle
 *   de chaque scénario, l'écart de chacun au système actuel, pilier
 *   capitalisé compris (`variationTotale`) ou non (`variation`), la pension
 *   du système actuel et la durée qu'il requiert ; la pension de chaque
 *   scénario, pilier capitalisé compris, et la rente des points volontaires ;
 *   la pension de l'étalon et de chaque scénario, hors du pilier, en euros
 *   constants ; et, pour qui est déjà parti, ce que le système actuel et
 *   chaque scénario lui servent aujourd'hui (`aujourd_hui`), sinon `null`.
 * - `saisies` : `{cas: [{cle, saisie}], scenarios}` — chaque saisie, simulée
 *   comme le site la simule (`Contexte.simuler`) : la fiche de paie de l'année
 *   de référence sous le droit en vigueur, ou `null` sans fiche, le passage
 *   aux euros constants, la pension du système actuel et celle de chaque
 *   scénario.
 * - `grille_du_cout` : `{cas: [{cle, carriere, propositions}], scenarios,
 *   parametres, univers, comptes}` — chaque case de la grille du coût, sa
 *   carrière passée en données (`carriere_en_donnees` de `pont.py`), simulée
 *   sous les paramètres de la projection : ce que le coût lit de la
 *   comparaison, la proposition seule sur chacune des carrières nommées de
 *   `propositions`, et les lignes du compte de chaque scénario que `comptes`
 *   nomme (`lignesDuCompte`) ; et, de chaque scénario que `capitaux` nomme,
 *   le capital de son compte et ses droits acquis (`capitauxDuCompte`).
 *
 * Dans ces deux lectures, `univers` porte les variantes d'une étude, que le
 * paquet ne porte pas — la proposition prospective, à la place du scénario 6
 * (`proposition/data/reference/variantes/`, action 161) : chacune, sous sa clé, son
 * calcul tel que la fabrication le résout (`CalculNotionnel.donnees`), à la
 * place de celui du paquet (`simulateurSous`).
 * - `carrieres_des_saisies` : `{cas: [{cle, requete, prolonger}]}` — chaque
 *   requête du simulateur, lue par la saisie du portage : ses paramètres, et
 *   la carrière que le site simulerait, en données, pour que le Python la
 *   simule de son moteur (`carriere_des_donnees` de `pont.py`) — celle d'une
 *   saisie par la pension, que l'inversion trouve ; un relevé avec
 *   `prolonger: false` s'en tient à ses années.
 * - `simulations` : `{cas: [{cle, requete}]}` — chaque requête d'un témoin de
 *   simulations, simulée comme `tests/js/moteur.test.js` la simule
 *   (`Contexte.simuler`) : son résultat, `Comparaison.dictionnaire()`, et les
 *   appels de `liquider` qu'il a faits, liquidations d'essai comprises, que
 *   `pont.py` relit sous la table des types du résultat.
 * - `scenario_actuel` : `{cas: [{cle, requete, prolonger}]}` — chaque requête
 *   du simulateur, simulée comme le site la simule, un relevé avec
 *   `prolonger: false` s'en tenant à ses années : ce que les confrontations
 *   aux références extérieures lisent de son scénario 1
 *   (`scenarioActuelEnDonnees`), dont une part qu'aucun témoin n'écrit.
 * - `droit` : `{appels: [{cle, fonction, arguments}], carrieres, parametres}` —
 *   chaque appel d'une fonction du droit que le pont porte
 *   (`FONCTIONS_DU_DROIT`), sur des carrières que le Python a bâties, passées
 *   en données, sous les paramètres du simulateur : ce qu'elle rend.
 * - `ages_de_depart` : `{cas: [{cle, regle, options}], parametres, variante,
 *   primes}` — chaque cas type de la grille, ce que sa règle de départ lit et
 *   les options de sa carrière d'un seul statut sans l'âge
 *   (`CasType.pour_le_portage` de `castypes.py`), daté par le pilote du
 *   portage (`ageDeDepart`) sous les paramètres de la demande, sa paie et ses
 *   primes projetées quand `primes` porte le traitement relatif de chaque
 *   statut, chaque année (`primesProjetees`) : l'âge de son départ.
 * - `carrieres_de_la_grille` : `{cas: [{cle, regle, options, entree, rendre}],
 *   parametres, variante, primes}` — chaque case de la grille du coût, datée
 *   comme `ages_de_depart` la date, et bâtie : d'un seul statut, ou de deux
 *   métiers quand `entree` décrit l'entrée tardive d'un fonctionnaire ; écartée
 *   sous le motif du Python quand le droit l'écarte. Selon `rendre`, l'année
 *   et le mois de son départ (`depart`), ou la carrière, en données, et les
 *   deux que l'âge légal de la proposition en dérive (`carriere`).
 *   Un cas type de la grille élargie (`CasTypeLarge` de
 *   `scripts/grille_large.py`, étape 7) y ajoute, dans ces deux lectures,
 *   son `parcours`, que le portage bâtit au lieu de la carrière d'un seul
 *   statut, et l'`attente` de son départ, qu'il pose sur l'âge que le pilote
 *   fixe (`ageDuCas`) ; un âge qu'elle fixe est marqué `attendu`.
 * - `departs_des_cas` : `{cas: [{cle, regle, options, parcours, entree,
 *   attente, lire}], parametres, primes}` — chaque cas type daté comme
 *   `ages_de_depart` le date, puis, sauf sous `lire: "age"`, ce que
 *   l'échéancier lit à son départ : les mesures de `scripts/grille_large.py`.
 *   Sous `lire: "liquidation"`, une case de la grille, écartée comme le droit
 *   l'écarte, avec l'année de son départ et ce que le journal garde de sa
 *   liquidation : `scripts/flux_fonction_publique.py`.
 * - `debuts_de_la_surcote` : `{cas: [{cle, …, plein, recherche}], parametres,
 *   primes}` — le premier âge d'où le modèle sert une surcote à la pension de
 *   fonctionnaire de chaque cas type, cherché autour de `plein`.
 * - `avantages` : `{cas: [{cle, options, carriere, scenario}], parametres}` —
 *   chaque case du coût des avantages non contributifs, bâtie de ses options
 *   (`optionsDeCarriere`), écartée comme le droit l'écarte,
 *   liquidée au scénario 1 : ce que la décomposition en lit ; et la pension
 *   et la durée requise de chaque contrefactuelle demandée — ses périodes non
 *   travaillées changées (`carriere`), un scénario neutralisé (`scenario`,
 *   `scenariosNeutralises`) —, sauf celle qui n'a rien à perdre. Un appel du
 *   `droit` liquide de même sous un scénario neutralisé (`neutralise`).
 * - `garantie` : `{distributions, appels: [{cle, fonction, arguments}]}` —
 *   chaque appel d'une fonction de la garantie d'une population
 *   (`FONCTIONS_DE_LA_GARANTIE`, `moteur/js/garantie.js`, qui n'a plus de
 *   jumeau Python : note de décision 0007), que le coût fait par lot ; ses
 *   distributions de pensions passent une fois, chacune la suite de ses
 *   tranches, `[borne inférieure, borne supérieure, part]`, et un argument
 *   les désigne par leur rang. Le barème ne lit que ses arguments : la
 *   demande se passe du paquet.
 * - `impot` : `{parametres, derniere, indexation, appels: [{cle, annee,
 *   foyer}]}` — l'impôt sur le revenu de chaque foyer (`impot-revenu.js`, que
 *   le coût ne calcule plus en Python : note de décision 0007), au barème de
 *   l'année, lu au paquet puis projeté jusqu'à `derniere` ; l'effet retour du
 *   coût le demande par lot, une année à la fois.
 * - `revalorisation_servie` : `{parametres, premiere, derniere, series,
 *   appels: [{cle, methode, arguments}]}` — la revalorisation servie d'un jeu
 *   de paramètres (`RevalorisationServie` de `revalorisation.js`, que le
 *   Python ne calcule plus : note de décision 0007) : avec `series`, sous
 *   `series`, l'index du compte, la valeur de service convenue de chaque
 *   régime et le régime convenu de chaque régime du catalogue, que la classe
 *   Python du même nom lit ; puis chaque lecture demandée, pour confronter
 *   celles que le Python garde.
 * - `indexation` : `{parametres, appels: [{cle, methode, arguments}]}` — le
 *   taux d'une année ou le rendement cumulé d'une cotisation (`indexation.js`),
 *   que le coût demande d'un lot sous une variante démographique.
 *
 * Il écrit `{resultats, echecs}` : une carrière que le portage refuse en est
 * absente, et son motif est dans `echecs`. Un nombre non fini s'écrit `null`,
 * comme `_fini` de `scripts/construire_temoins.py` l'écrit, et `pont.py` le
 * relit en NaN, sauf dans le résultat d'un témoin, où il reste `null`.
 *
 * Lancé avec `--servir`, il reste ouvert, sur `moteur/donnees.json`, lu une
 * fois : une demande par ligne, `{demande}`, et une réponse par ligne,
 * `{reponse}`, ou `{erreur}` quand le programme a failli. `pont.py` le garde
 * pour les demandes sans paquet, qu'un test fait une à une (action 161,
 * étape 6).
 */

import { appendFileSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { createInterface } from "node:readline";
import { fileURLToPath } from "node:url";

import { premierJanvier } from "../../moteur/js/axes.js";
import { DateMois, enMois, origineDesAges } from "../../moteur/js/calendrier.js";
import {
  AnneeCarriere, Carriere, ancrageSalaireMoyen, prolongerReleve, salaireMoyenAnnuel,
} from "../../moteur/js/carriere.js";
import { ConstructeurCapitalisation, MATURITE_MAXIMALE } from "../../moteur/js/capitalisation.js";
import { valeur as valeurPresumee } from "../../moteur/js/chronologie.js";
import { ConstructeurCompte, tauxDuBareme } from "../../moteur/js/compte.js";
import { PARAMETRES_DEFAUT, avec } from "../../moteur/js/config.js";
import { niveauRelatif } from "../../moteur/js/conversion.js";
import { Contexte } from "../../moteur/js/contexte.js";
import { contributionsDUneCarriere } from "../../moteur/js/contributions-equilibre.js";
import { sansLesTiers } from "../../moteur/js/cotisations-de-tiers.js";
import { Echeancier, departDe } from "../../moteur/js/echeancier.js";
import { Entree, Journal } from "../../moteur/js/journal.js";
import * as garantie from "../../moteur/js/garantie.js";
import * as impotRevenu from "../../moteur/js/impot-revenu.js";
import {
  FICHE_DE_L_APPRENTISSAGE, FICHE_DES_MILITAIRES, FICHE_DES_SERVICES_DES_IEG,
  FICHE_DU_SERVICE_NATIONAL, FICHES_DE_LA_SNCF_ET_DE_LA_RATP, FICHES_DES_EMPLOIS, contrats,
} from "../../moteur/js/droit/compter.js";
import * as acquerirEtape from "../../moteur/js/droit/acquerir.js";
import * as compterEtape from "../../moteur/js/droit/compter.js";
import * as coordonnerEtape from "../../moteur/js/droit/coordonner.js";
import { REGIMES_CODE_DES_PENSIONS } from "../../moteur/js/droit/coordonner.js";
import * as categories from "../../moteur/js/droit/categories.js";
import * as commun from "../../moteur/js/droit/commun.js";
import * as completer from "../../moteur/js/droit/completer.js";
import * as cultes from "../../moteur/js/droit/cultes.js";
import * as cumul from "../../moteur/js/droit/cumul.js";
import * as departs from "../../moteur/js/droit/departs.js";
import * as foyerEtape from "../../moteur/js/droit/foyer.js";
import { foyerEtNet } from "../../moteur/js/droit/foyer.js";
import * as invalidite from "../../moteur/js/droit/invalidite.js";
import * as limiteAge from "../../moteur/js/droit/limite_age.js";
import {
  Contexte as ContexteDeLiquidation, Demande, Etat, appels, demandeDeDepart,
  liquider as liquiderLaDemande,
} from "../../moteur/js/droit/liquidation.js";
import * as liquider from "../../moteur/js/droit/liquider.js";
import * as ouvrir from "../../moteur/js/droit/ouvrir.js";
import * as progressive from "../../moteur/js/droit/progressive.js";
import * as releve from "../../moteur/js/droit/releve.js";
import * as reversion from "../../moteur/js/droit/reversion.js";
import * as seconde from "../../moteur/js/droit/seconde.js";
import { ageDeDepart } from "../../moteur/js/pilote.js";
import {
  CritereTaux, REGLE_FUSION_DEFAUT, fusionner, tauxTotal,
} from "../../moteur/js/fusion.js";
import { BORNES_ASSIETTE, CarriereLongue } from "../../moteur/js/regimes.js";
import {
  BlocRetraite, ComposanteRetraite, ConstructeurFiche, blocDroitEnVigueur, blocTauxUnique,
  ficheDepuisBrut, smicAnnuel,
} from "../../moteur/js/remuneration.js";
import { Restitution } from "../../moteur/js/restitution.js";
import {
  derniereValeurPubliee, faireVivre, produit, RevalorisationServie, RevalorisationsPensions,
} from "../../moteur/js/revalorisation.js";
import * as revalorisation from "../../moteur/js/revalorisation.js";
import { Saisie } from "../../moteur/js/saisie.js";
import { Fiabilite } from "../../moteur/js/serie.js";
import { ScenarioActuel } from "../../moteur/js/scenario-actuel.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
/** Le contexte sur le paquet de la demande, ou sur celui du dépôt. */
let contexte;

/** Le paquet du dépôt, `moteur/donnees.json`. */
function paquetDuDepot() {
  return JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8"));
}

/**
 * Les valeurs que la garde des présomptions fait dire au vocabulaire du
 * Python (`DECALAGES` de `tests/conftest.py` ; action 135, levier 2) : le 1er
 * du mois, les enfants trois ans plus tôt, le mariage trois ans plus tard.
 */
const DECALAGES = { jour_de_naissance: 1, naissance_des_enfants: 27, mariage_des_conjoints: 30 };

/**
 * Le paquet, ses présomptions décalées quand `PRESOMPTIONS_DECALEES` est
 * posée : le portage lit alors ce que lit le Python, et un test qui écrit une
 * valeur présumée en dur échoue d'un côté comme de l'autre.
 */
function sousLaGarde(paquet) {
  if (!process.env.PRESOMPTIONS_DECALEES) return paquet;
  const presomptions = { ...paquet.presomptions };
  for (const [nom, valeur] of Object.entries(DECALAGES)) {
    presomptions[nom] = { ...presomptions[nom], valeur };
  }
  return { ...paquet, presomptions };
}

/**
 * Le paquet, dont chaque clé que le moteur lit s'écrit, la première fois, sur
 * sa ligne du fichier que nomme `RELEVE_DU_PAQUET`, quand elle est posée :
 * le relevé des lectures du modèle (`scripts/lectures_du_modele.py`) ne
 * retient de la fabrique que ce que lit le moteur JavaScript (action 161).
 */
function sousLeReleve(paquet) {
  const fichier = process.env.RELEVE_DU_PAQUET;
  if (!fichier) return paquet;
  const lues = new Set();
  return new Proxy(paquet, {
    get(cible, cle, recepteur) {
      if (typeof cle === "string" && Object.hasOwn(cible, cle) && !lues.has(cle)) {
        lues.add(cle);
        appendFileSync(fichier, `${cle}\n`);
      }
      return Reflect.get(cible, cle, recepteur);
    },
  });
}

/** Une erreur du programme, que le pont ne range pas parmi les refus. */
function erreurDuProgramme(erreur) {
  return erreur instanceof TypeError || erreur instanceof ReferenceError
    || erreur instanceof RangeError || erreur instanceof SyntaxError;
}

/** Chaque cas, ou son motif dans `echecs` quand le portage le refuse. */
function parCas(cas, calculer) {
  const resultats = {};
  const echecs = {};
  for (const un of cas) {
    try {
      resultats[un.cle] = calculer(un);
    } catch (erreur) {
      if (erreurDuProgramme(erreur)) {
        throw erreur;
      }
      echecs[un.cle] = String(erreur.message ?? erreur);
    }
  }
  return { resultats, echecs };
}

/** Ce que `lire` rend de chaque scénario, sous sa clé. */
function parScenario(scenarios, lire) {
  return Object.fromEntries(scenarios.map((scenario) => [scenario, lire(scenario)]));
}

function carrieres({ cas, scenarios, univers = {}, parametres = null }) {
  const simulateur = parametres === null
    ? sousLesUnivers(contexte.base, univers) : simulateurSous(parametres, univers);
  return parCas(cas, ({ options }) => {
    const interruptions = new Map(Object.entries(options.interruptions ?? {})
      .map(([annee, motif]) => [Number(annee), motif]));
    const comparaison = simulateur.simuler(simulateur.carriereSimple({ ...options, interruptions }));
    const aujourdHui = comparaison.aujourd_hui;
    return {
      annee_liquidation: comparaison.carriere.anneeLiquidation,
      annees_liquidation: parScenario(scenarios,
        (scenario) => comparaison.carriereDe(scenario).anneeLiquidation),
      variations: parScenario(scenarios, (scenario) => comparaison.variationTotale(scenario)),
      ecarts: parScenario(scenarios, (scenario) => comparaison.variation(scenario)),
      pension_annuelle: comparaison.actuel.pension_annuelle,
      trimestres_requis: comparaison.actuel.trimestres_requis,
      pensions_totales: parScenario(scenarios, (scenario) => comparaison.pensionTotale(scenario)),
      rentes_volontaires: parScenario(scenarios,
        (scenario) => comparaison.renteCapitaliseeVolontaire(scenario)),
      // La pension de l'étalon et de chaque scénario, hors du pilier, en euros
      // constants : ce que `proposition/scripts/stock_age_legal.py` lit de ses cas types.
      pensions_euros_constants: parScenario(["actuel", ...scenarios],
        (scenario) => comparaison.enEurosConstants(comparaison[scenario].pension_annuelle,
          scenario)),
      aujourd_hui: aujourdHui === null ? null : {
        pension_annuelle: aujourdHui.pension("actuel"),
        pensions_totales: parScenario(scenarios, (scenario) => aujourdHui.pensionTotale(scenario)),
        rente_capitalisee_volontaire: aujourdHui.rente_capitalisee_volontaire,
      },
    };
  });
}

/**
 * La carrière telle que `pont.py` la relit (`carriere_des_donnees`), le chemin
 * inverse de `carriereDesDonnees` : chacun de ses champs, chacune de ses
 * lignes entière, et la chronologie dont elle est la vue. Les mémoires du
 * portage, ses champs privés, ne passent pas.
 */
function carriereEnDonnees(carriere) {
  const publics = (objet) => Object.fromEntries(Object.entries(objet)
    .filter(([nom]) => !nom.startsWith("_")));
  return {
    ...publics(carriere),
    lignes: carriere.lignes.map(publics),
    lignes_apres_depart: carriere.lignes_apres_depart.map(publics),
    dates_entree: Object.fromEntries(Object.entries(carriere.dates_entree)
      .map(([statut, date]) => [statut, [date.annee, date.mois]])),
  };
}

/**
 * Le simulateur d'une saisie par le relevé, et la carrière du relevé tel
 * quel : un relevé que l'appelant a déjà prolongé à sa façon ne se prolonge
 * pas une seconde fois jusqu'au départ (`scripts/estimation_officielle.py`).
 */
function releveTelQuel(saisie) {
  const simulateur = contexte.simulateur(saisie.parametres(contexte.base));
  return [simulateur, contexte.carriereRelevee(simulateur, saisie,
    Object.keys(contexte.paquet.periodes_non_travaillees ?? {}), false)];
}

/**
 * Chaque requête du simulateur, lue par la saisie du portage, la seule, comme
 * `tests/js/moteur.test.js` lit celle d'un témoin — ou chaque saisie aux champs
 * de `Saisie`, comme `saisies` les lit : les paramètres de la saisie, et la
 * carrière que le site simulerait (`Contexte.carriere`), que `pont.py` relit
 * sous les types du Python pour les simuler de son moteur.
 */
function carrieresDesSaisies({ cas }) {
  return parCas(cas, ({ requete, saisie: champs, prolonger = true }) => {
    const saisie = champs === undefined
      ? Saisie.depuisRequete(requete, false, contexte.paquet.presomptions)
      : new Saisie(champs);
    const parametres = saisie.parametres(contexte.base);
    let carriere;
    if (saisie.releveActif && !prolonger) {
      [, carriere] = releveTelQuel(saisie);
    } else if (saisie.parPension && !saisie.releveActif) {
      // La carrière d'une saisie par la pension est celle que le contexte
      // trouve en inversant la pension, en la simulant.
      carriere = contexte.simuler(saisie).carriere;
    } else {
      carriere = contexte.carriere(saisie);
    }
    return { parametres, carriere: carriereEnDonnees(carriere) };
  });
}

function saisies({ cas, scenarios }) {
  return parCas(cas, ({ saisie }) => {
    const comparaison = contexte.simuler(new Saisie(saisie));
    const fiche = comparaison.remuneration?.reference.droitEnVigueur ?? null;
    return {
      fiche: fiche === null ? null : {
        annee: fiche.annee,
        brut: fiche.brut,
        net: fiche.net,
        retraite_totale: fiche.retraiteTotale,
        retraite_employeur: fiche.retraiteEmployeur,
      },
      coefficient_euros_constants: comparaison.coefficient_euros_constants,
      pension_annuelle: comparaison.actuel.pension_annuelle,
      pensions: parScenario(scenarios, (scenario) => comparaison[scenario].pension_annuelle),
    };
  });
}

/**
 * La carrière que `pont.py` a passée en données : ses champs, ses lignes
 * entières, la chronologie dont elle est la vue, telle que le Python la tient
 * — celle que le portage a bâtie (`carrieresDeLaGrille`) et que le Python a
 * relue, ou celle qu'il bâtit encore, pour la grille large, dont les cas types
 * datent et bâtissent autrement leurs carrières. Elle se lit ici telle quelle.
 */
function carriereDesDonnees({ lignes, lignes_apres_depart, dates_entree, ...champs }) {
  const ligne = (donnees) => new AnneeCarriere(donnees);
  return new Carriere({
    ...champs,
    lignes: lignes.map(ligne),
    lignes_apres_depart: lignes_apres_depart.map(ligne),
    dates_entree: Object.fromEntries(Object.entries(dates_entree)
      .map(([statut, [annee, mois]]) => [statut, new DateMois(annee, mois)])),
  });
}

/**
 * Le simulateur sous les paramètres que `pont.py` a passés en données : ceux
 * du Python, que le portage connaît tous. Un paramètre qu'il ne connaîtrait pas
 * arrête le pont, au lieu de se perdre. `univers` porte les variantes d'une
 * étude, que le paquet ne porte pas (`Simulateur.univers_de_la_demande` de
 * `simulateur.py`, action 161) : chacune, son calcul tel que la fabrication
 * le résout, à la place du calcul que le paquet porte sous sa clé ; une clé
 * qui n'y nomme aucun univers de la proposition arrête le pont.
 */
function simulateurSous(parametres, univers = {}) {
  const inconnus = Object.keys(parametres)
    .filter((nom) => !Object.hasOwn(PARAMETRES_DEFAUT, nom));
  if (inconnus.length > 0) {
    throw new Error(`paramètres que le portage ne connaît pas : ${inconnus.join(", ")}`);
  }
  return sousLesUnivers(avec(PARAMETRES_DEFAUT, parametres), univers);
}

/** Le simulateur sous `retenus`, et sous les variantes `univers` d'une étude
 *  (`simulateurSous`) : sans elles, celui du contexte. */
function sousLesUnivers(retenus, univers) {
  if (Object.keys(univers).length === 0) {
    return contexte.simulateur(retenus);
  }
  const { paquet } = contexte;
  const sansUnivers = Object.keys(univers)
    .filter((cle) => !paquet.univers.some((u) => u.id === cle && u.calcul !== null));
  if (sansUnivers.length > 0) {
    throw new Error(`variantes qui ne remplacent aucun univers notionnel : `
      + sansUnivers.join(", "));
  }
  return new Simulateur({
    ...paquet,
    univers: paquet.univers.map((u) => (Object.hasOwn(univers, u.id)
      ? { ...u, calcul: univers[u.id] } : u)),
  }, retenus);
}

/**
 * La pension de la proposition calculée sur `carriere`, caisse par caisse : des
 * triplets de la caisse, `null` pour la base, de ce qu'elle en sert elle-même et
 * de ce que ses cotisations en vaudraient au compte. Ce qu'elle en sert, le
 * calcul ne le dit que d'une carrière que l'une de ses caisses paie encore ; le
 * coût en a besoin dès que c'est le cas d'une des cohortes que cette carrière
 * représente, qui partent jusqu'à `marge` années avant ou après elle.
 */
function caissesDuCout(simulateur, resultat, carriere, marge) {
  const { transition, scenarioLiberal } = simulateur;
  const caisses = resultat.caisses.map(({ caisse, droit, compte }) => [caisse, droit, compte]);
  const depart = carriere.anneeLiquidation;
  const premier = Math.max(transition.bascule, depart - marge);
  if (caisses.some(([, droit]) => droit > 0.0) || depart + marge < premier
      || !caisses.some(([caisse]) => premier < transition.entreeDe(caisse))) {
    return caisses;
  }
  for (const [regime, montant] of scenarioLiberal.droitsParRegime(carriere)) {
    const servie = caisses.find(([caisse]) => caisse === transition.caisseDe(regime));
    if (servie !== undefined) servie[1] += montant;
  }
  return caisses;
}

/**
 * Ce que la carrière verse aux caisses que la proposition laisse à part, chaque
 * année travaillée où elles n'ont pas encore leur place au compte : l'année, la
 * caisse, ce qu'elle en reçoit, et ce que l'assuré et son employeur versent en tout
 * au-dessus du taux unique, partagé entre ses caisses à part à proportion de ce que
 * chacune reçoit.
 */
function versementsAPart(simulateur, resultat, carriere) {
  const { transition, parametres } = simulateur;
  const lignes = [];
  for (const { annee, revenu, cotisation, par_regime: parRegime } of resultat.compte.cotisations) {
    if (annee < transition.bascule
        || !carriere.lignesDe(annee).every((ligne) => ligne.cotise)) continue;
    const verses = new Map();
    let total = 0.0;
    for (const [regime, montant] of parRegime) {
      const caisse = transition.caisseDe(regime);
      if (caisse === null || transition.auCompte(regime, annee)) continue;
      verses.set(caisse, (verses.get(caisse) ?? 0.0) + montant);
      total += montant;
    }
    const auDela = cotisation - parametres.taux_cotisation_liberal * revenu;
    for (const [caisse, verse] of verses) {
      lignes.push([annee, caisse, verse, auDela * verse / total]);
    }
  }
  return lignes;
}

/** Ce que le coût lit de la proposition calculée sur `carriere` (`_volet` de
 *  `cout.py`), dont les cohortes partent jusqu'à `marge` années avant ou après. */
function voletDuCout(simulateur, resultat, carriere, marge) {
  const garantie = resultat.garantie_vieillesse;
  const pilier = resultat.capitalisation;
  // Le régime paie la pension entière : ce que le fonds des mauvaises années en
  // retient, le coût le prend année par année.
  const retenu = resultat.contribution_fonds;
  return {
    annee_liquidation: carriere.anneeLiquidation,
    revenus: carriere.lignes.filter((ligne) => ligne.cotise)
      .map((ligne) => [ligne.annee, ligne.revenu]),
    garantie: {
      annee_ouverture: garantie.annee_ouverture,
      pension_contributive: garantie.pension_contributive + retenu,
      ressources: garantie.ressources + retenu,
      rente_capitalisee: garantie.rente_capitalisee,
    },
    caisses: caissesDuCout(simulateur, resultat, carriere, marge),
    cotisations: resultat.compte.cotisations.map((ligne) => [ligne.annee, ligne.cotisation]),
    par_un_tiers: resultat.compte.cotisations.filter((ligne) => ligne.verse_par_un_tiers > 0)
      .map((ligne) => [ligne.annee, ligne.verse_par_un_tiers]),
    a_part: versementsAPart(simulateur, resultat, carriere),
    pilier: pilier === null || !pilier.actif ? null : {
      annees: pilier.annees.map((annee) => [annee.annee, annee.versement_brut,
        annee.frais_versement, annee.frais_gestion, annee.encours]),
      capital: pilier.capital,
      diviseur: pilier.conversion.diviseur,
      rente_annuelle: pilier.rente_annuelle,
    },
  };
}

/** Les lignes d'un compte, année par année : ce que l'assuré et son employeur y
 *  versent, et sur quels revenus (`_lignes_du_compte` de `cout.py`). */
function lignesDuCompte(compte) {
  return {
    cotisations: compte.cotisations.map((ligne) => [ligne.annee, sansLesTiers(ligne)]),
    revenus: compte.cotisations.map((ligne) => [ligne.annee, ligne.revenu]),
  };
}

// -- ce que l'étude de la mortalité demande (action 161) --------------------------

/** Le capital du compte d'un scénario à la liquidation, et ce qu'en portent
 *  les droits acquis à la bascule : ce que `scripts/mortalite_population.py`
 *  lit des scénarios que la demande de la grille nomme sous `capitaux`
 *  (`CAPITAUX_DU_COMPTE` de `pont.py`). */
function capitauxDuCompte(resultat) {
  return {
    capital_droits_acquis: resultat.capital_droits_acquis,
    capital_notionnel: resultat.capital_notionnel,
  };
}

// Le motif d'ouverture distingue la carrière longue de l'inaptitude.
// Une prolongation n'est une surcote que si la pension en porte le montant.
function conditionsDeDepart(depart) {
  return {
    motif: depart.motif_ouverture, taux: depart.taux_liquidation,
    surcote: depart.pensions_par_regime.reduce(
      (total, pension) => total + (pension.surcote ?? 0), 0),
  };
}

/**
 * Les pensions directes du scénario 1 dans les euros constants de la grille.
 * Un départ déclaré peut précéder la liquidation d'une autre caisse. Conserver
 * alors le montant à sa date d'effet, avant toute revalorisation de service.
 */
function droitsParCaisse(simulateur, carriere, actuel) {
  const { annee_euros_constants: euros, isoler_capitalisation: isoler } = simulateur.parametres;
  const droits = [];
  for (const p of actuel.pensions_par_regime) {
    if (p.montant <= 0 || (isoler && simulateur.catalogue.obtenir(p.regime).hors_repartition)) {
      continue;
    }
    const [annee, mois] = p.date_effet
      ? p.date_effet.split("-").map(Number)
      : [carriere.anneeLiquidation, carriere.moisLiquidation];
    const montant = (p.montant_a_l_effet ?? p.montant)
      * simulateur.macro.coefficientPrix(annee, euros);
    droits.push([p.regime, annee, mois, montant]);
  }
  return droits;
}

/**
 * Chaque case de la grille du coût : ce que `cout.py` lit de la comparaison
 * (`_simulations`), la proposition seule sur
 * chaque carrière nommée de `propositions`, et les lignes du compte de chaque
 * scénario que `comptes` nomme. `marge` dit de combien d'années les cohortes
 * qu'une case représente partent avant ou après elle. Seule la comparaison peut
 * refuser une case,
 * comme `calculer_cas_types` ne range parmi les échecs que ce que la
 * simulation refuse.
 */
function grilleDuCout({
  cas, scenarios, parametres, univers = {}, comptes = [], capitaux = [], marge = 0,
}) {
  const simulateur = simulateurSous(parametres, univers);
  const resultats = {};
  const echecs = {};
  for (const { cle, carriere: donnees, propositions } of cas) {
    const carriere = carriereDesDonnees(donnees);
    let comparaison;
    try {
      comparaison = simulateur.simuler(carriere);
    } catch (erreur) {
      if (erreurDuProgramme(erreur)) {
        throw erreur;
      }
      echecs[cle] = String(erreur.message ?? erreur);
      continue;
    }
    const actuel = comparaison.actuel;
    resultats[cle] = {
      pensions: parScenario(scenarios, (scenario) => comparaison.enEurosConstants(
        comparaison[scenario].pension_annuelle, scenario)),
      depart_reporte: comparaison.departReporte,
      liberal: voletDuCout(simulateur, comparaison.notionnel_liberal,
        comparaison.carriereDe("notionnel_liberal"), marge),
      coefficient_liberal: comparaison.coefficientDe("notionnel_liberal"),
      prelevement: simulateur.constructeurPrelevement.construire(
        carriere, carriere.anneeLiquidation, carriere.premiereAnnee,
      ).cotisations.map((ligne) => [ligne.annee, sansLesTiers(ligne)]),
      pension_actuelle: actuel.pension_annuelle,
      droits: droitsParCaisse(simulateur, carriere, actuel),
      conditions: conditionsDeDepart(actuel),
      trimestres_valides: actuel.trimestres_valides,
      pensions_par_regime: actuel.pensions_par_regime
        .map((pension) => [pension.regime, pension.montant]),
      population: simulateur.convertisseur.populationPourPension(
        actuel.pension_annuelle, carriere.anneeLiquidation, carriere),
      propositions: Object.fromEntries(Object.entries(propositions).map(([nom, lue]) => {
        const autre = carriereDesDonnees(lue);
        return [nom, voletDuCout(simulateur, simulateur.proposition(autre), autre, marge)];
      })),
      comptes: parScenario(comptes, (scenario) => lignesDuCompte(comparaison[scenario].compte)),
      capitaux: parScenario(capitaux, (scenario) => capitauxDuCompte(comparaison[scenario])),
    };
  }
  return { resultats, echecs };
}

/**
 * La carrière d'un cas type de fonctionnaire, son traitement et ses primes
 * portés comme ils ont évolué, puis comme le COR les projette
 * (`primes_projetees` de `castypes.py`) : le traitement d'une année est celui
 * du cas type, fois le traitement relatif — `relatif`, statut par statut et
 * année par année, que le Python lit (`primes_projetees_en_donnees`) — ; la
 * paie est sa somme avec les primes du cas type, sans tomber sous la paie du
 * cas type. Une ligne sans primes, ou d'une année où le traitement suit le
 * salaire moyen, reste la même, et la carrière aussi quand aucune ne change.
 */
function primesProjetees(carriere, relatif) {
  const lignes = carriere.lignes.map((ligne) => {
    if (!(ligne.part_primes > 0)) {
      return ligne;
    }
    const rapport = relatif[ligne.affiliation]?.[ligne.annee];
    if (rapport === undefined) {
      throw new RangeError(
        `traitement relatif absent de la demande : ${ligne.affiliation}, ${ligne.annee}`);
    }
    if (rapport === 1) {
      return ligne;
    }
    const traitement = (1 - ligne.part_primes) * rapport;
    const paie = Math.max(1, traitement + ligne.part_primes);
    return new AnneeCarriere({
      ...ligne, revenu: ligne.revenu * paie, part_primes: 1 - traitement / paie,
    });
  });
  return lignes.every((ligne, rang) => ligne === carriere.lignes[rang])
    ? carriere : carriere.avecLignes(lignes);
}

/**
 * La carrière d'un seul statut d'un cas type, liquidée à l'âge qu'on lui
 * demande (`CasType._carriere` de `castypes.py`) : ses options, sans l'âge,
 * et, quand `primes` porte le traitement relatif de chaque statut — sous les
 * conventions du COR —, sa paie et ses primes projetées. Ou, pour un cas type de la
 * grille élargie qui en décrit un (`CasTypeLarge._carriere` de
 * `scripts/grille_large.py`, action 161, étape 7), son parcours : ses
 * métiers bout à bout, son temps partiel, sans primes projetées.
 */
function carriereDuCasType(simulateur, options, primes, parcours = null) {
  if (parcours !== null) {
    const etapes = optionsDeCarriere(parcours);
    return (age) => simulateur.carriereParcours({ ...etapes, age_liquidation: age });
  }
  const lues = optionsDeCarriere(options);
  return (age) => {
    const carriere = simulateur.carriereSimple({ ...lues, age_liquidation: age });
    return primes === null ? carriere : primesProjetees(carriere, primes);
  };
}

/**
 * La carrière d'un cas type liquidée à `age` (`CasType.carriere_a` de
 * `castypes.py`) : celle que son pilote date (`batir`), ou, quand `entree`
 * décrit l'entrée tardive d'un fonctionnaire sous les conventions du COR, ses
 * deux métiers.
 */
function carriereFinale(simulateur, entree, batir, primes) {
  return (age) => (entree === null ? batir(age)
    : carriereEntreeTardive(simulateur, entree, age, primes));
}

/**
 * Le premier âge d'où le modèle sert une surcote à la pension de
 * fonctionnaire d'un cas type, au trimestre près, sur les trimestres comptés
 * de l'âge `plein` de son taux plein, sa carrière bâtie à chaque âge par
 * `construire` : celui qui précède le premier départ qu'il surcote, cherché
 * en doublant le pas, puis par dichotomie, sur `recherche` trimestres de part
 * et d'autre ; `null` quand le modèle n'en sert aucune dans ceux qui suivent.
 * Portage de `debut_de_la_surcote` de `scripts/grille_large.py` (étape 7).
 */
function debutDeLaSurcote(simulateur, construire, plein, recherche) {
  const surcote = (trimestres) => simulateur.echeancier(construire(plein + trimestres / 4.0))
    .auDepart.pensions_par_regime
    .some((pension) => REGIMES_CODE_DES_PENSIONS.has(pension.regime) && pension.surcote > 0.0);
  let bas;
  let haut;
  if (surcote(0)) {
    [bas, haut] = [-1, 0];
    while (bas > -recherche && surcote(bas)) {
      [bas, haut] = [Math.max(2 * bas, -recherche), bas];
    }
  } else {
    [bas, haut] = [0, 1];
    while (!surcote(haut)) {
      if (haut >= recherche) {
        return null;
      }
      [bas, haut] = [haut, Math.min(2 * haut, recherche)];
    }
  }
  while (haut - bas > 1) {
    const milieu = Math.floor((bas + haut) / 2);
    if (surcote(milieu)) {
      haut = milieu;
    } else {
      bas = milieu;
    }
  }
  return plein + (haut - 1) / 4.0;
}

/**
 * L'âge du départ d'un cas type, `{regle, options, parcours, entree,
 * attente}` (`CasType.pour_le_portage` de `castypes.py`) : celui que le
 * pilote fixe (`ageDeDepart`) sur la carrière que ses options ou son parcours
 * décrivent, puis, hors de la variante « absolu », l'attente d'un cas type de
 * la grille élargie (`CasTypeLarge.age_liquidation_pour` de
 * `scripts/grille_large.py`, étape 7) : le plancher que l'âge légal de sa
 * génération et l'attente lui posent, l'attente qui court du premier âge
 * où le modèle sert une surcote à sa carrière (`debutDeLaSurcote`), ou celle
 * d'un inapte, qui court de l'âge que le pilote fixe. Avec
 * l'âge, `attendu`, quand l'attente le fixe — le Python le tient alors pour
 * un flottant (`castypes.age_lu`) —, et la carrière que le pilote date.
 */
function ageDuCas(simulateur, cas, primes, variante) {
  const batir = carriereDuCasType(simulateur, cas.options, primes, cas.parcours ?? null);
  const age = ageDeDepart(simulateur.scenarioActuel, batir, cas.regle, variante);
  const attente = cas.attente ?? null;
  if (attente === null || variante === "absolu") {
    return { age, attendu: false, batir };
  }
  let depart;
  if (Object.hasOwn(attente, "depuis_la_surcote")) {
    const debut = debutDeLaSurcote(simulateur,
      carriereFinale(simulateur, cas.entree ?? null, batir, primes), age, attente.recherche);
    depart = debut === null ? age : Math.max(age, debut + attente.depuis_la_surcote);
  } else if (Object.hasOwn(attente, "apres_le_taux_plein")) {
    depart = age + attente.apres_le_taux_plein;
  } else {
    depart = Math.max(age, attente.plancher);
  }
  return { age: depart, attendu: depart > age, batir };
}

/**
 * Ce que le journal de l'échéancier garde de la liquidation d'une carrière
 * (`Simulateur.echeancier`, docs/architecture.md, § 7.4), pour
 * `scripts/flux_fonction_publique.py` (action 161, lot B) : l'année du
 * départ, et, de chaque liquidation inscrite avec son résultat, dans l'ordre
 * du journal, chaque pension du code des pensions, `[regime, montant,
 * traitement]` — la pension avant tout complément, et le traitement ou la
 * solde de l'article L. 15 qui la liquide, que la liquidation garde pour le
 * plafond de la majoration pour enfants (L. 18).
 */
function liquidationAuJournal(carriere, journal) {
  const liquidation = [];
  for (const entree of journal) {
    const pensions = entree.sorte === "liquidation" ? entree.contenu.pensions : undefined;
    for (const { indice, traitement } of pensions?.plafonds ?? []) {
      liquidation.push([pensions.regimes[indice].regime, pensions.regimes[indice].montant,
        traitement]);
    }
  }
  return { annee: carriere.anneeLiquidation, liquidation };
}

/**
 * Ce que `scripts/part_minimum_contributif.py` lit d'un départ (action 161,
 * étape 6d) : l'année et le mois de la liquidation de la carrière ; chaque
 * pension de régime, `[regime, montant, date_effet]`, la date `null` quand
 * le départ est unique ; de chaque minimum contributif appliqué, la part de
 * chaque régime et le détail ; le minimum avant écrêtement (R. 173-8), `null`
 * sans écrêtement.
 */
function minimumAuDepart(carriere, depart) {
  return {
    annee: carriere.anneeLiquidation,
    mois: carriere.moisLiquidation,
    pensions: depart.pensions_par_regime
      .map(({ regime, montant, date_effet }) => [regime, montant, date_effet ?? null]),
    minima: depart.avantages_appliques
      .filter(({ code }) => code === "minimum_contributif")
      .map(({ par_regime, detail }) => ({
        par_regime: (par_regime ?? []).map(([regime, part]) => [regime, part]), detail,
      })),
    avant_ecretement: depart.minimum_ecrete?.avant_ecretement ?? null,
  };
}

/**
 * Le départ de chaque cas type, `{cle, regle, options, parcours, entree,
 * attente, lire}`, sous `parametres` — ce que lisent les mesures de
 * `scripts/grille_large.py` (`Departs`, étape 7) : l'âge que son pilote fixe
 * sous la variante du droit (`ageDuCas`), `attendu` quand l'attente le fixe ;
 * et, sauf sous `lire: "age"`, ce que l'échéancier lit à ce départ
 * (`Simulateur.echeancier`) — le taux, la durée requise et la durée validée,
 * le motif de l'ouverture, chaque avantage appliqué, `[code, montant]`,
 * chaque pension de régime, `[regime, montant, surcote]` —, ou le motif qui
 * le refuse (`refus`), l'âge gardé, comme le Python lit l'âge sans le départ.
 * Sous `lire: "liquidation"`, le cas est une case de la grille, que le droit
 * peut écarter (`verifierLaCase`), et son départ porte de plus ce que le
 * journal garde de sa liquidation (`liquidationAuJournal`). Sous
 * `lire: "minimum"`, il porte de plus ce que la mesure du minimum contributif
 * en lit (`minimumAuDepart`).
 */
function departsDesCas({ parametres, primes, cas }) {
  const simulateur = simulateurSous(parametres);
  return parCas(cas, (un) => {
    const { age, attendu, batir } = ageDuCas(simulateur, un, primes, "droit");
    const lu = attendu ? { age, attendu } : { age };
    if (un.lire === "age") {
      return lu;
    }
    const construire = carriereFinale(simulateur, un.entree ?? null, batir, primes);
    const duJournal = un.lire === "liquidation";
    if (duJournal) {
      verifierLaCase(simulateur, construire(age), un.options.affiliation);
    }
    let depart;
    let journal = {};
    try {
      const carriere = construire(age);
      const echeancier = simulateur.echeancier(carriere);
      depart = echeancier.auDepart;
      if (duJournal) {
        journal = liquidationAuJournal(carriere, echeancier.journal);
      } else if (un.lire === "minimum") {
        journal = { minimum: minimumAuDepart(carriere, depart) };
      }
    } catch (erreur) {
      if (erreurDuProgramme(erreur)) {
        throw erreur;
      }
      return { ...lu, refus: String(erreur.message ?? erreur) };
    }
    return {
      ...lu,
      taux_liquidation: depart.taux_liquidation,
      trimestres_requis: depart.trimestres_requis,
      trimestres_valides: depart.trimestres_valides,
      motif_ouverture: depart.motif_ouverture,
      avantages_appliques: depart.avantages_appliques.map(({ code, montant }) => [code, montant]),
      pensions_par_regime: depart.pensions_par_regime
        .map(({ regime, montant, surcote }) => [regime, montant, surcote]),
      ...journal,
    };
  });
}

/**
 * Le premier âge d'où le modèle sert une surcote à la pension de
 * fonctionnaire de chaque cas type, `{cle, regle, options, parcours, entree,
 * plein, recherche}`, sur les trimestres comptés de l'âge `plein`
 * (`debutDeLaSurcote`), ou `null` : `debut_de_la_surcote` de
 * `scripts/grille_large.py` (étape 7).
 */
function debutsDeLaSurcote({ parametres, primes, cas }) {
  const simulateur = simulateurSous(parametres);
  return parCas(cas, (un) => debutDeLaSurcote(simulateur, carriereFinale(simulateur,
    un.entree ?? null, carriereDuCasType(simulateur, un.options, primes, un.parcours ?? null),
    primes), un.plein, un.recherche));
}

/**
 * L'âge de départ de chaque cas type, `{cle, regle, options, parcours,
 * attente}` (`ageDuCas`) : le coût fait dater ici les cas types de sa grille
 * (action 161, étape 6), dont le Python garde les définitions, et ceux de la
 * grille élargie (étape 7). Avec les âges, les clés de ceux que l'attente fixe
 * (`attendus`).
 */
function agesDeDepart({ parametres, variante, primes, cas }) {
  const simulateur = simulateurSous(parametres);
  const attendus = [];
  const { resultats, echecs } = parCas(cas, (un) => {
    const { age, attendu } = ageDuCas(simulateur, un, primes, variante);
    if (attendu) {
      attendus.push(un.cle);
    }
    return age;
  });
  return { resultats, echecs, attendus };
}

/**
 * La carrière d'un fonctionnaire entré tard dans son régime, sous les
 * conventions du COR (`CasType._carriere_entree_tardive` de `castypes.py`) :
 * ses deux métiers, l'un après l'autre, que le Python décrit (`entree`), et ses
 * primes projetées. Le départ est celui que le pilote a fixé sur la carrière
 * d'un seul statut : l'entrée tardive ne fait partir personne plus tard.
 */
function carriereEntreeTardive(simulateur, entree, age, primes) {
  const carriere = simulateur.carriereParcours({
    ...optionsDeCarriere(entree), age_liquidation: age,
  });
  return primes === null ? carriere : primesProjetees(carriere, primes);
}

/**
 * Ce qui écarte une case de la grille (`carriere_de_la_grille` de
 * `castypes.py`), sous le motif du Python : une liquidation avant l'origine de
 * la répartition, un régime de son affiliation qui n'existait pas encore.
 */
function verifierLaCase(simulateur, carriere, affiliation) {
  if (carriere.anneeLiquidation <= simulateur.parametres.annee_debut_repartition) {
    throw new Error("liquidation antérieure à la répartition");
  }
  if (!carriere.lignes.some((ligne) => simulateur.affiliations.regimes(affiliation,
    ligne.annee).length > 0)) {
    throw new Error("aucun régime actif sur la période");
  }
}

/**
 * Chaque case de la grille du coût, `{cle, regle, options, entree, rendre}`,
 * datée par le pilote du portage (`ageDeDepart`) et bâtie comme le Python la
 * bâtissait (`carriere_de_la_grille` de `castypes.py`) : l'âge de son départ
 * et, selon `rendre`, l'année et le mois de ce départ (`depart`) — ce que le
 * coût lit d'une cohorte voisine — ou la carrière, en données, et les deux que
 * l'âge légal de la proposition en dérive (`Carriere.prolongee`), poursuivie
 * jusqu'à lui ou attendue sans activité, `null` quand il ne la reporte pas
 * (`carriere`). Le coût choisit lesquelles simuler (`_propositions` de
 * `cout.py`).
 */
function carrieresDeLaGrille({ parametres, variante, primes, cas }) {
  const simulateur = simulateurSous(parametres);
  const ageLegal = simulateur.parametres.age_legal_liberal ?? null;
  return parCas(cas, (un) => {
    const { options, entree, rendre } = un;
    const { age, attendu, batir } = ageDuCas(simulateur, un, primes, variante);
    const carriere = carriereFinale(simulateur, entree ?? null, batir, primes)(age);
    verifierLaCase(simulateur, carriere, options.affiliation);
    // L'âge que l'attente d'un cas type de la grille élargie fixe (étape 7).
    const marque = attendu ? { attendu } : {};
    if (rendre === "depart" || rendre === "droits") {
      const annee = carriere.anneeLiquidation;
      const date = { age, annee, mois: carriere.moisLiquidation, ...marque };
      // La carrière existe déjà. Seule la répartition doit être liquidée
      // sur les cohortes voisines, sans rejouer les cinq autres scénarios.
      if (rendre === "droits" && annee <= un.horizon) {
        const echeancier = new Echeancier(simulateur);
        echeancier.parcourir(carriere);
        date.droits = droitsParCaisse(simulateur, carriere, echeancier.auDepart);
        date.trimestres_valides = echeancier.auDepart.trimestres_valides;
        date.conditions = conditionsDeDepart(echeancier.auDepart);
      }
      return date;
    }
    if (rendre !== "carriere") {
      throw new RangeError(`lecture d'une case inconnue : ${rendre}`);
    }
    const reportee = ageLegal === null ? carriere : carriere.prolongee(ageLegal, simulateur.macro);
    const reporte = reportee !== carriere;
    return {
      age,
      carriere: carriereEnDonnees(carriere),
      reportee: reporte ? carriereEnDonnees(reportee) : null,
      attente: reporte
        ? carriereEnDonnees(carriere.prolongee(ageLegal, simulateur.macro, false)) : null,
      ...marque,
    };
  });
}

/**
 * Chaque requête d'un témoin de simulations, lue et simulée comme
 * `tests/js/moteur.test.js` la lit et la simule : le résultat entier, et les
 * appels de `liquider` que sa simulation a faits, liquidations d'essai
 * comprises (docs/architecture.md, § 7.8).
 */
function simulations({ cas }) {
  return parCas(cas, ({ requete }) => {
    const saisie = Saisie.depuisRequete(requete, false, contexte.paquet.presomptions);
    const avant = appels();
    const resultat = contexte.simuler(saisie).dictionnaire();
    return { resultat, appels_liquider: appels() - avant };
  });
}

/**
 * Le résultat du scénario 1 — celui d'une comparaison, ou celui que rend
 * `ScenarioActuel.calculer` — tel que les confrontations le lisent : la
 * pension, et à part ce qui est hors de la répartition ; chaque pension de
 * régime, son montant, son type de calcul et son détail ; chaque avantage
 * appliqué, son montant, son détail, la part de chaque régime, celle que la
 * réversion reprend et les étapes de la majoration ; la durée
 * validée et la durée requise, le taux ; l'ouverture et son motif ; chaque
 * départ que l'échéancier inscrit, sa date d'effet et son motif.
 */
function actuelEnDonnees(actuel) {
  return {
    pension_annuelle: actuel.pension_annuelle,
    pension_hors_repartition: actuel.pension_hors_repartition,
    pensions_par_regime: actuel.pensions_par_regime
      .map(({ regime, montant, type_calcul, detail }) => ({ regime, montant, type_calcul, detail })),
    avantages_appliques: actuel.avantages_appliques.map(({
      code, montant, detail, par_regime, par_regime_sans_anticipation, a_charge, a_venir, lue_au,
    }) => ({
      code, montant, detail,
      par_regime: (par_regime ?? []).map(([regime, part]) => [regime, part]),
      par_regime_sans_anticipation: (par_regime_sans_anticipation ?? [])
        .map(([regime, part]) => [regime, part]),
      a_charge: (a_charge ?? []).map(([depuis, parts]) => [
        depuis, parts.map(([regime, part]) => [regime, part])]),
      ...((a_venir ?? []).length > 0 ? { a_venir: a_venir.map(([depuis, parts]) => [
        depuis, parts.map(([regime, part]) => [regime, part])]) } : {}),
      ...(lue_au ? { lue_au } : {}),
    })),
    trimestres_valides: actuel.trimestres_valides,
    trimestres_requis: actuel.trimestres_requis,
    taux_liquidation: actuel.taux_liquidation,
    liquidation_ouverte: actuel.liquidation_ouverte,
    motif_ouverture: actuel.motif_ouverture,
    departs: actuel.departs.map(({ date_effet, motif, regimes }) => ({ date_effet, motif, regimes })),
  };
}

/**
 * Ce que les confrontations aux références extérieures lisent du scénario 1
 * d'une comparaison — l'estimation officielle (`scripts/estimation_officielle.py`),
 * Destinie 2 (`tests/test_destinie.py`) —, et que `dictionnaire()` n'écrit pas
 * entier : la date du départ et le passage aux euros constants ; la pension,
 * et à part ce qui est hors de la répartition ; chaque pension de régime, son
 * montant et son détail ; chaque avantage appliqué, son montant et la part de
 * chaque régime ; la durée validée et le taux ; l'ouverture et son motif ; la
 * réversion, son année, et ce que chaque régime en sert, de quelle date.
 */
function scenarioActuelEnDonnees(comparaison) {
  const { actuel, reversion } = comparaison;
  const date = comparaison.carriere.dateLiquidation;
  return {
    annee_liquidation: date.annee,
    mois_liquidation: date.mois,
    coefficient_euros_constants: comparaison.coefficient_euros_constants,
    actuel: actuelEnDonnees(actuel),
    reversion: reversion === null ? null : {
      annee: reversion.annee,
      regimes: reversion.regimes
        .map(({ regime, montant, date_effet }) => ({ regime, montant, date_effet })),
    },
  };
}

/**
 * Chaque requête du simulateur, lue par la saisie du portage et simulée comme
 * le site la simule (`Contexte.simuler`) — tel quel un relevé que l'appelant a
 * prolongé, avec `prolonger: false` : ce que les confrontations lisent de son
 * scénario 1 (`scenarioActuelEnDonnees`).
 */
function scenarioActuel({ cas }) {
  return parCas(cas, ({ requete, prolonger = true }) => {
    const saisie = Saisie.depuisRequete(requete, false, contexte.paquet.presomptions);
    if (saisie.releveActif && !prolonger) {
      const [simulateur, carriere] = releveTelQuel(saisie);
      return scenarioActuelEnDonnees(simulateur.simuler(carriere));
    }
    return scenarioActuelEnDonnees(contexte.simuler(saisie));
  });
}

/**
 * Les options d'une carrière que le Python a écrites (`carriere_simple`), sous
 * les types du portage : une table par année — les interruptions, le temps
 * partiel, les dispenses — en `Map`, ses années en nombres, comme
 * `carrieres` les lit.
 */
function optionsDeCarriere(options) {
  const parAnnee = (table) => (table === null || table === undefined ? table
    : new Map(Object.entries(table).map(([annee, valeur]) => [Number(annee), valeur])));
  return {
    ...options,
    interruptions: parAnnee(options.interruptions),
    temps_partiel: parAnnee(options.temps_partiel),
    dispenses: parAnnee(options.dispenses),
  };
}

/**
 * Les fonctions du droit que le pont fait appeler (`droit`), sous le nom de
 * leur jumeau Python (`module.fonction`) : les exemples d'OpenFisca et des
 * caisses (`tests/test_oracle.py`) éprouvent le droit fonction par fonction.
 * Une fonction de plus s'y déclare, et ce qu'elle rend dans
 * `LECTURES_DU_DROIT` de `pont.py`, sous le type de son jumeau.
 */
const FONCTIONS_DU_DROIT = {
  "invalidite.exigences_du_handicap": invalidite.exigencesDuHandicap,
  // La version, une fiche du paquet, reste dans le portage : aucune pension
  // sans elle.
  "invalidite.retraite_pour_invalidite.pension_du_fonctionnaire_invalide":
    (moteur, regime, carriere, pension, traitement, annee) => {
      const version = invalidite.retraitePourInvalidite(moteur, regime, carriere);
      return version === null ? null : invalidite.pensionDuFonctionnaireInvalide(
        moteur, carriere, version, pension, traitement, annee);
    },
  // Le cumul de l'activité après le départ, ses champs sous les noms du
  // Python (`cumul_des_donnees` de `pont.py`) : sous les pensions prêtées,
  // `{regime: montant}`, chaque année, sans majoration pour enfants, sur le
  // scénario 1 de la carrière liquidée, que le portage refait ; ou tel que
  // l'échéancier le calcule.
  "cumul.cumuler.pensions_pretees": (moteur, carriere, liquidee, pretees, anneeCourante) => cumul
    .cumuler(moteur, carriere, moteur.calculer(liquidee), () => [{ ...pretees }, 0.0,
      Object.values(pretees).reduce((somme, pension) => somme + pension, 0.0) / 12.0],
    anneeCourante),
  "echeancier.parcourir.au_depart.cumul":
    (simulateur, carriere) => parcourue(simulateur, carriere).auDepart.cumul,
  // Ce que lisent les exemples de quatre étapes : le minimum vieillesse du
  // foyer ; les majorations exceptionnelles que « faire vivre » sert, sur le
  // scénario 1 que le portage refait, sans leur montant à l'échéance, que le
  // Python dérive ; les lignes de retraite de la fiche de paie d'un revenu,
  // `[code, part du salarié]` ; la cotisation de l'année de chaque régime,
  // sous les paramètres de la demande.
  "foyer.foyer_et_net.minimum_vieillesse": (...valeurs) => foyerEtNet(...valeurs)
    .minimumVieillesse,
  "revalorisation.faire_vivre.majorations": (simulateur, carriere, annee) => faireVivre(
    simulateur, carriere, simulateur.scenarioActuel.calculer(carriere), annee).majorations
    .map(({ a_l_echeance: _derive, ...majoration }) => majoration),
  "remuneration.fiche_depuis_brut.lignes_de_retraite": (simulateur, statut, annee, brut) => {
    const fiche = ficheDepuisBrut(simulateur.baremePrelevements, simulateur.macro,
      simulateur.catalogue, simulateur.affiliations, statut, annee, brut);
    return fiche === null ? null
      : fiche.lignes.filter((ligne) => ligne.retraite).map(({ code, salarie }) => [code, salarie]);
  },
  "compte.cotisation_annuelle.par_regime": (simulateur, carriere, annee) => new ConstructeurCompte(
    simulateur.macro, simulateur.catalogue, simulateur.affiliations, simulateur.indexation,
    simulateur.parametres).cotisationAnnuelle(carriere, annee).par_regime,
  "calendrier.en_mois": enMois,
  "calendrier.origine_des_ages":
    ({ annee, mois }, jour) => origineDesAges(new DateMois(annee, mois), jour),
  "carriere.date_de_l_age": (carriere, age) => carriere.dateDeLAge(age),
  "departs.age_legal": departs.ageLegal,
  "chronologie.valeur": (presomption) => valeurPresumee(presomption, contexte.paquet.presomptions),
  "ouvrir.age_ouverture": ouvrir.ageOuverture,
  "ouvrir.age_ouverture_droit": ouvrir.ageOuvertureDroit,
  // L'âge légal que la version de la date d'effet oppose à la pension, que
  // l'assuré l'ait atteint ou non (fiche age_legal_par_generation).
  "ouvrir.age_legal_a_l_effet": (moteur, carriere) => moteur.agesOuverture
    .aLEffet(commun.dateDEffet(carriere)).age(carriere.generation)[0],
  "ouvrir.duree_requise": ouvrir.dureeRequise,
  "periode.capital_seuil_points": (periode) => periode.capital_seuil_points ?? null,
  "liquider.duree_proratisation": liquider.dureeProratisation,
  "liquider.annuites_au_taux_de_leur_annee": liquider.annuitesAuTauxDeLeurAnnee,
  // Le RAFP lit le rang de sa date d'effet : une vraie `DateMois`.
  "liquider.majoration_rafp":
    (age, { annee, mois }) => liquider.majorationRafp(age, new DateMois(annee, mois)),
  "liquider.mois_apres_le_depart": liquider.moisApresLeDepart,
  "liquider.nombre_d_annees_retenues": liquider.nombreDAnneesRetenues,
  "liquider.prestation_rafp": (rente, points, seuil, age, { annee, mois }, ecart) => liquider
    .prestationRafp(rente, points, seuil, age, new DateMois(annee, mois), ecart),
  "liquider.decote_opposable": liquider.decoteOpposable,
  "liquider.salaire_de_reference": liquider.salaireDeReference,
  "liquider.maternite_au_compte": liquider.materniteAuCompte,
  "liquider.trimestres_de_decote": liquider.trimestresDeDecote,
  "liquider.valeur_du_point": liquider.valeurDuPoint,
  "regimes.BORNES_ASSIETTE": () => BORNES_ASSIETTE,
  // Le relevé des droits, par ce que les exemples en lisent : les points de
  // chaque régime, `[code, annee, points, taux]` ; la fiche et les services de
  // chaque emploi classé ; les services liquidables de régimes nommés.
  "releve.construire.droits.points":
    (moteur, carriere) => releve.construire(moteur, carriere).droits.points,
  "releve.construire.durees.emplois": (moteur, carriere) => releve.construire(moteur, carriere)
    .durees.emplois.map(({ fiche, services }) => [fiche, services]),
  "releve.construire.durees.services_liquidables": (moteur, carriere, membres) => releve
    .construire(moteur, carriere).durees.servicesLiquidables(membres),
  // Chaque ligne du relevé, `[id, fiche, version]`, `null` sans fiche ou sans
  // version : ce que le tableau de bord en compte.
  "releve.construire.lignes.citations": (moteur, carriere) => releve.construire(moteur, carriere)
    .lignes().map(({ id, fiche = null, version = null }) => [id, fiche, version]),
  // La réversion, ses champs sous les noms du Python (`reversion_des_donnees`
  // de `pont.py`) ; les régimes servis en capital, un ensemble.
  "reversion.reversion": (moteur, pensions, carriere, annee, decesSuppose = null,
    enCapital = [], ...autres) => reversion.reversion(
    moteur, pensions, carriere, annee, decesSuppose, new Set(enCapital), ...autres),
  // Ce que l'échéancier liquide de la carrière : la réversion au décès de
  // l'assuré, et le plafond de chaque nouvelle pension de l'activité après le
  // départ, `[regime, plafond]`.
  "echeancier.parcourir.reversion": (simulateur, carriere) => parcourue(simulateur, carriere)
    .reversion,
  "echeancier.parcourir.au_depart.droits_apres_depart.pensions": (simulateur, carriere) => {
    const droits = parcourue(simulateur, carriere).auDepart.droits_apres_depart;
    return droits === null ? null
      : droits.pensions.map(({ regime, plafond }) => [regime, plafond ?? null]);
  },
  // Ce que le droit fait de l'activité après le départ, période après
  // période, et la version de la fiche qui le dit : `[motif, regle]`.
  "echeancier.parcourir.au_depart.droits_apres_depart.periodes": (simulateur, carriere) => {
    const droits = parcourue(simulateur, carriere).auDepart.droits_apres_depart;
    return droits === null ? null : droits.periodes.map(({ motif, regle }) => [motif, regle]);
  },
  "scenario_actuel.ages_annulation_decote.age":
    (moteur, generation) => moteur.agesAnnulationDecote.age(generation),
  "scenario_actuel.ages_ouverture.age": (moteur, generation) => moteur.agesOuverture.age(generation),
  // Les drapeaux de `calculer` suivent la carrière dans l'ordre du jumeau :
  // `ignorer_penalite_age`, `avantages_non_contributifs`, `avpf`,
  // `liquider_successions`…
  "scenario_actuel.calculer": (moteur, carriere, ...drapeaux) => actuelEnDonnees(
    moteur.calculer(carriere, ...drapeaux)),
  // L'étage d'un régime : la base, le régime intégré, la complémentaire…
  "scenario_actuel.catalogue.etage": (moteur, code) => moteur.catalogue.obtenir(code).etage,
  // Ce que les confrontations lisent des lignes de cotisation d'un régime
  // pour rejouer ses cotisations (`periodes_des_donnees` de `pont.py`), sous
  // leurs années.
  "scenario_actuel.catalogue.periodes": (moteur, code) => moteur.catalogue.obtenir(code)
    .cotisation.map(({ du, au, assiette, taux_cotisation_retraite, part_salariale }) => ({
      debut: du, fin: au, assiette, taux_cotisation_retraite, part_salariale,
    })),
  "scenario_actuel.macro.plafond_securite_sociale":
    (moteur, annee) => moteur.macro.plafond_securite_sociale.valeur(annee),
  "scenario_actuel.minimum_garanti.montant":
    (moteur, ...valeurs) => moteur.minimumGaranti.montant(...valeurs),
  "scenario_actuel.valeurs_point.achat":
    (moteur, ...valeurs) => moteur.valeursPoint.achat(...valeurs),
  "scenario_actuel.valeurs_point.service":
    (moteur, ...valeurs) => moteur.valeursPoint.service(...valeurs),
  // Ses lignes de relevé, `LigneRelevee` du Python, passent par leurs champs.
  "simulateur.carriere_parcours": (simulateur, options) => carriereEnDonnees(
    simulateur.carriereParcours(optionsDeCarriere(options))),
  "simulateur.carriere_releve":
    (simulateur, options) => carriereEnDonnees(simulateur.carriereReleve(options)),
  "simulateur.carriere_simple":
    (simulateur, options) => carriereEnDonnees(simulateur.carriereSimple(optionsDeCarriere(options))),
};

/** L'échéancier du simulateur, la carrière parcourue. */
function parcourue(simulateur, carriere) {
  const echeancier = new Echeancier(simulateur);
  echeancier.parcourir(carriere);
  return echeancier;
}

/**
 * Les règles que les sondes de la prose et les mesures de l'accueil appelaient
 * une à une au moteur Python (`scripts/mesures_prose.py`,
 * `proposition/scripts/solde_fusion.py` ; action 161, lot A), sous le nom de leur jumeau :
 * elles s'ajoutent aux fonctions du droit, et `pont.droit` les fait appeler
 * sur le simulateur de la demande, sous ses paramètres.
 */
const FONCTIONS_DES_SONDES = {
  "age_reference.age": (simulateur, annee) => simulateur.ageReference.age(annee),
  "conversion.coefficient.esperance_residuelle": (simulateur, age, annee) => simulateur
    .convertisseur.coefficient(age, annee).esperance_residuelle,
  // Le diviseur d'une liquidation, sous sa table de mortalité : celle de la
  // population nommée, ou celle du simulateur (action 161, étape 9b).
  "conversion.coefficient.diviseur": (simulateur, age, annee, sexe, mois, population) =>
    simulateur.convertisseur.coefficient(age, annee, sexe, mois, population).diviseur,
  "conversion.effet_anticipation": (simulateur, age, reference, annee) => simulateur
    .convertisseur.effetAnticipation(age, reference, annee),
  "indexation.coefficient": (simulateur, depart, arrivee) => simulateur.indexation
    .coefficient(depart, arrivee),
  // Le taux d'une année sous la règle d'indexation, et les trois séries dont
  // une règle le tire : l'inflation, le salaire moyen, la productivité.
  "indexation.taux": (simulateur, annee) => {
    const taux = simulateur.indexation.taux(annee);
    return [taux.taux, taux.inflation, taux.salaire_moyen, taux.productivite];
  },
  "capitalisation.facteur_encours_rente": (simulateur, frais, age, annee) => simulateur
    .constructeurCapitalisation._facteurEncoursRente(frais, age, annee, null, null),
  "carriere.ancrage_salaire_moyen": (simulateur) => ancrageSalaireMoyen(simulateur.macro),
  "carriere.salaire_moyen_annuel":
    (simulateur, annee) => salaireMoyenAnnuel(simulateur.macro, annee),
  "restitution.part_du_poste": (simulateur, annee) => restitutionDe(simulateur).partDuPoste(annee),
  "restitution.annuelle.points_csg":
    (simulateur, annee) => restitutionDe(simulateur).annuelle(annee).pointsCsg,
  // La part du taux de l'État portée au compte : celle du civil, celle du
  // militaire, et celle du militaire rapportée au taux civil, d'avant 2006.
  "compte.parts_retraite_seule": (simulateur) => {
    const parts = simulateur.constructeurEmployeur.partsRetraiteSeule;
    return [parts.civil, parts.militaire, parts.militaireSurTauxCivil];
  },
  // Le régime unique d'une année, sous la règle de fusion du modèle ou sous
  // un autre critère de taux ; un critère que la fusion ne connaît pas est
  // refusé, au lieu de tomber sur la moyenne.
  "fusion.fusionner": (simulateur, annee, critere) => {
    if (critere !== null && !Object.values(CritereTaux).includes(critere)) {
      throw new Error(`critère de taux inconnu « ${critere} »`);
    }
    return fusionner(simulateur.catalogue, annee, critere === null ? REGLE_FUSION_DEFAUT
      : { ...REGLE_FUSION_DEFAUT, critere_taux: critere });
  },
  // Ce que la fusion compte d'un régime pivot : le taux de sa tranche 1,
  // celle qui s'applique à l'ensemble des rémunérations, cotisation
  // déplafonnée comprise.
  "fusion.taux_total.tranche_1": (simulateur, code, annee) => {
    const actives = simulateur.catalogue.obtenir(code).deLAnnee(annee);
    if (actives.length === 0) {
      throw new Error(`« ${code} » n'a pas de période active en ${annee}`);
    }
    return tauxTotal(actives.reduce((retenue, periode) => (
      periode.bornesAssietteEnPass()[0] < retenue.bornesAssietteEnPass()[0] ? periode : retenue)));
  },
  // La carrière simulée, telle que les sondes la lisent : son résultat comme
  // les témoins l'écrivent, et ce qu'il ne porte pas — le diviseur de chaque
  // scénario, la fiche de paie de l'année de référence, `null` pour qui ne
  // cotise plus.
  "simulateur.simuler": (simulateur, carriere) => {
    const comparaison = simulateur.simuler(carriere);
    const resultat = comparaison.dictionnaire();
    const remuneration = comparaison.remuneration;
    const fiche = (lue) => ({
      brut: lue.brut,
      net: lue.net,
      retraite_salarie: lue.retraiteSalarie,
      retraite_employeur: lue.retraiteEmployeur,
    });
    return {
      resultat,
      diviseurs: parScenario(Object.keys(resultat.scenarios).filter((cle) => cle !== "actuel"),
        (scenario) => comparaison[scenario].conversion.diviseur),
      remuneration: remuneration === null ? null : {
        annee: remuneration.reference.annee,
        gain_net: remuneration.reference.gainNet,
        droit_en_vigueur: fiche(remuneration.reference.droitEnVigueur),
        proposition: fiche(remuneration.reference.proposition),
        entree: remuneration.entree,
        avant_l_entree: remuneration.cible === null
          ? null : fiche(remuneration.premiere.proposition),
        indemnite_csg_mensuelle: remuneration.indemniteCsgMensuelle,
      },
    };
  },
  // La garantie vieillesse que la proposition sert à une pension annuelle,
  // sur une carrière et dans la situation de foyer des paramètres : son
  // plancher et son complément.
  "notionnel.garantie_vieillesse": (simulateur, carriere, pension) => {
    const garantie = simulateur.scenarioLiberal._garantieVieillesse(carriere, pension);
    return { plancher_annuel: garantie.plancher_annuel, complement: garantie.complement };
  },
  // Le pilier capitalisé d'une suite d'assiettes, `{année: montant}`, sous la
  // règle d'allocation du moteur, ou sous une autre, que la demande décrit en
  // données : par horizon, ses maturités et leurs poids, aucune à l'horizon
  // qu'elle ne nomme pas.
  "capitalisation.construire": (simulateur, assiettes, anneeNaissance, ageLiquidation,
    anneeLiquidation, repartitions) => {
    const modele = simulateur.constructeurCapitalisation;
    const constructeur = repartitions === null ? modele : new ConstructeurCapitalisation(
      modele.courbe, modele.mortalite, modele.convertisseur, modele.parametres,
      (horizon) => repartitions[horizon] ?? []);
    const pilier = constructeur.construire({
      assiettes: new Map(Object.entries(assiettes).map(([annee, montant]) => [Number(annee), montant])),
      anneeNaissance,
      ageLiquidation,
      anneeLiquidation,
    });
    return {
      capital: pilier.capital,
      rente_mensuelle: pilier.rente_mensuelle,
      annees_cotisees: pilier.annees_cotisees,
    };
  },
};
Object.assign(FONCTIONS_DU_DROIT, FONCTIONS_DES_SONDES);

/**
 * La règle que l'étude de la mortalité appelait au moteur Python
 * (`scripts/mortalite_population.py` ; action 161) : le niveau de salaire
 * d'une carrière, en multiples du salaire moyen. Ce qu'elle rend se déclare
 * dans `LECTURES_DE_LA_MORTALITE` de `pont.py`.
 */
const FONCTIONS_DE_LA_MORTALITE = {
  "conversion.niveau_relatif":
    (simulateur, carriere) => niveauRelatif(carriere, simulateur.macro),
};
Object.assign(FONCTIONS_DU_DROIT, FONCTIONS_DE_LA_MORTALITE);

/** Le partage de la restitution sous les paramètres du simulateur
 *  (`part_rendue_aux_salaires`), sur le paquet de la demande. */
function restitutionDe(simulateur) {
  return new Restitution(contexte.paquet, simulateur.parametres.part_rendue_aux_salaires);
}

/** Un nom du Python en casse de chameau : celui de son jumeau. */
function enChameau(nom) {
  return nom.replace(/_([a-z0-9])/g, (_, lettre) => lettre.toUpperCase());
}

/**
 * Le moteur du scénario 1, chaque table prêtée par une autre (`Moteur.pretant`
 * de `pont.py`, sous les noms du Python), sur une copie : le moteur du
 * simulateur, que les autres appels lisent, n'en garde rien. Une table que le
 * moteur ne porte pas arrête l'appel, au lieu qu'un prêt se perde.
 */
function moteurPretant(moteur, prets) {
  if (prets.length === 0) {
    return moteur;
  }
  const copie = Object.create(moteur);
  for (const [table, preteuse] of prets.map((pret) => pret.map(enChameau))) {
    if (!(table in moteur) || !(preteuse in moteur)) {
      throw new Error(`tables que le moteur ne porte pas : ${table}, ${preteuse}`);
    }
    copie[table] = moteur[preteuse];
  }
  return copie;
}

/**
 * Une copie du moteur dont le minimum vieillesse sert le barème d'un autre
 * modèle, `[seule, couple]` chaque année, sans les deux étages d'avant 2007
 * (`Moteur.au_bareme_de_l_aspa` de `pont.py`) ; le moteur lui-même sans lui.
 */
function moteurAuBaremeDeLAspa(moteur, bareme) {
  if (bareme === null) {
    return moteur;
  }
  const [seule, couple] = bareme;
  const copie = Object.create(moteur);
  copie.minimumVieillesse = {
    plafond: () => [seule, Fiabilite.HAUTE],
    plafondCouple: () => [couple, Fiabilite.HAUTE],
    deuxEtages: () => null,
  };
  return copie;
}

/**
 * Les fiches que retire chacune des neutralisations des bonifications de
 * service : celles des emplois classés de la fonction publique, celle des
 * militaires, celle des électriciens et gaziers, celles des agents de la SNCF et de
 * la RATP. Celle du service national tombe avec lui, que l'inventaire retire de la
 * carrière.
 */
const FICHES_RETIREES = {
  bonification_cinquieme_services_actifs: FICHES_DES_EMPLOIS.filter((nom) => ![
    FICHE_DES_MILITAIRES, FICHE_DU_SERVICE_NATIONAL, FICHE_DES_SERVICES_DES_IEG,
    ...FICHES_DE_LA_SNCF_ET_DE_LA_RATP].includes(nom)),
  bonification_cinquieme_militaires: [FICHE_DES_MILITAIRES],
  bonification_services_classes_ieg: [FICHE_DES_SERVICES_DES_IEG],
  bonifications_regimes_speciaux: FICHES_DE_LA_SNCF_ET_DE_LA_RATP,
};

/** Les scénarios neutralisés de chaque simulateur, bâtis une fois. */
const NEUTRALISES = new WeakMap();

/**
 * Un scénario 1 par avantage retiré, que la mesure des avantages non
 * contributifs liquide (action 161, étape 6) : celui du simulateur, bâti sur un catalogue privé de
 * la déclaration du classement de l'emploi, que la jouissance militaire
 * partage ; la règle du salaire de référence des parents repoussée hors de
 * portée ; un barème de carrière longue lu sur un paquet qui n'en porte pas,
 * vide comme le Python le lit d'un fichier absent ; la fiche du départ
 * anticipé des assurés handicapés retirée ; celles des bonifications de
 * service (`FICHES_RETIREES`) ; celle de l'apprentissage.
 */
function scenariosNeutralises(simulateur) {
  if (NEUTRALISES.has(simulateur)) {
    return NEUTRALISES.get(simulateur);
  }
  const { paquet, macro, catalogue, affiliations, parametres } = simulateur;
  const scenario = (sur = catalogue) => new ScenarioActuel(
    paquet, macro, sur, affiliations, parametres);
  const sansClassement = catalogue.sansDeclaration("categorie_active");
  const variantes = {
    categorie_active: scenario(sansClassement),
    age_jouissance_militaire: scenario(sansClassement),
  };
  const parents = scenario();
  parents.parentsMeilleuresAnneesDepuis = new DateMois(2999, 1).rang;
  variantes.salaire_de_reference_des_parents = parents;
  const longue = scenario();
  longue.carriereLongue = new CarriereLongue({});
  variantes.carriere_longue = longue;
  const handicap = scenario();
  handicap.invalidites = handicap.invalidites.sans("handicap").sans("handicap_special");
  variantes.retraite_anticipee_handicap = handicap;
  for (const [code, noms] of Object.entries(FICHES_RETIREES)) {
    const emplois = scenario();
    emplois.fichesDatees = emplois.fichesDatees.sans(...noms);
    variantes[code] = emplois;
  }
  const apprentissage = scenario();
  apprentissage.fichesDatees = apprentissage.fichesDatees.sans(FICHE_DE_L_APPRENTISSAGE);
  variantes.apprentissage = apprentissage;
  NEUTRALISES.set(simulateur, variantes);
  return variantes;
}

/** Le scénario 1 du simulateur, ou celui que la mesure des avantages neutralise. */
function moteurNeutralise(simulateur, code) {
  if (code === undefined) {
    return simulateur.scenarioActuel;
  }
  const variantes = scenariosNeutralises(simulateur);
  if (!Object.hasOwn(variantes, code)) {
    throw new RangeError(`avantage que la mesure ne neutralise pas : ${code}`);
  }
  return variantes[code];
}

/**
 * Les statuts que bonifie une version des fiches que la neutralisation `code`
 * retire (`FICHES_RETIREES`) : les seules carrières que le retrait peut
 * toucher.
 */
function statutsDesEmplois(moteur, code) {
  const fiches = moteur.fichesDatees.fiches();
  return new Set(FICHES_RETIREES[code].filter((nom) => Object.hasOwn(fiches, nom))
    .flatMap((nom) => fiches[nom].versions.flatMap((version) => version.parametres.statuts ?? [])));
}

/**
 * La carrière que bâtissent ces options n'a-t-elle rien à perdre au retrait de
 * l'avantage `code` ? Qu'aucune fiche retirée ne bonifie son statut, qu'elle ne
 * déclare aucune incapacité, aucun contrat d'apprentissage : des gardes que
 * le Python ne peut tenir sans le moteur ni la carrière bâtie. Rien à perdre,
 * la carrière n'est pas liquidée ; sinon, la voici, bâtie pour chaque retrait.
 */
function carriereQuiPerd(simulateur, options, code) {
  if (Object.hasOwn(FICHES_RETIREES, code)
    && !statutsDesEmplois(simulateur.scenarioActuel, code).has(options.affiliation)) {
    return null;
  }
  const carriere = simulateur.carriereSimple(optionsDeCarriere(options));
  if (code === "retraite_anticipee_handicap" && carriere.incapacitePermanente === null) {
    return null;
  }
  if (code === "apprentissage" && !(carriere.chronologie && contrats(carriere).length > 0)) {
    return null;
  }
  return carriere;
}

/**
 * Chaque case du coût des avantages non contributifs, `{cle, options,
 * carriere, scenario}` (`avantages.decomposer`, dont le Python garde le
 * jumeau) : la carrière d'un seul statut de ses options
 * (`carriere_variante`), écartée sous le motif du Python quand le droit
 * l'écarte (`verifierLaCase`), liquidée au scénario 1 — ce que la
 * décomposition en lit — ; puis la pension et la durée requise de chaque
 * contrefactuelle que le Python demande, `[pension, durée]` sous son code : la
 * carrière rebâtie, ses périodes non travaillées changées (`carriere`, sous
 * chaque code, ses interruptions), ou liquidée sous un scénario neutralisé
 * (`scenario`, des codes ; `scenariosNeutralises`), sauf celle qui n'a rien à
 * perdre (`carriereQuiPerd`). Seules la carrière et sa liquidation au scénario
 * 1 écartent une case : une contrefactuelle qui faillit arrête la demande,
 * comme elle arrête le Python.
 */
function avantages({ parametres, cas }) {
  const simulateur = simulateurSous(parametres);
  const moteur = simulateur.scenarioActuel;
  const resultats = {};
  const echecs = {};
  for (const { cle, options, carriere: deCarriere, scenario: deScenario } of cas) {
    let carriere;
    let actuel;
    try {
      carriere = simulateur.carriereSimple(optionsDeCarriere(options));
      verifierLaCase(simulateur, carriere, options.affiliation);
      actuel = moteur.calculer(carriere);
    } catch (erreur) {
      if (erreurDuProgramme(erreur)) {
        throw erreur;
      }
      echecs[cle] = String(erreur.message ?? erreur);
      continue;
    }
    const sans = {};
    for (const [code, interruptions] of Object.entries(deCarriere)) {
      const variante = moteur.calculer(simulateur.carriereSimple(
        optionsDeCarriere({ ...options, interruptions })));
      sans[code] = [variante.pension_annuelle, variante.trimestres_requis];
    }
    for (const code of deScenario) {
      const perd = carriereQuiPerd(simulateur, options, code);
      if (perd !== null) {
        const variante = moteurNeutralise(simulateur, code).calculer(perd);
        sans[code] = [variante.pension_annuelle, variante.trimestres_requis];
      }
    }
    resultats[cle] = {
      annee_liquidation: carriere.anneeLiquidation,
      age_liquidation: carriere.age_liquidation,
      pension_annuelle: actuel.pension_annuelle,
      total_contributif: actuel.total_contributif,
      trimestres_requis: actuel.trimestres_requis,
      motif_ouverture: actuel.motif_ouverture,
      avantages_appliques: actuel.avantages_appliques.map(({ code, montant }) => [code, montant]),
      sans,
    };
  }
  return { resultats, echecs };
}

/**
 * Un argument d'un appel du droit, tel que `pont.py` l'écrit : le simulateur,
 * la carrière qu'il bâtit d'options (`CarriereSimple`), sans qu'elle passe,
 * le moteur du scénario 1 (`simulateur.scenarioActuel`), ou sa variante que la
 * mesure des avantages neutralise (`neutralise`, `scenariosNeutralises`), et
 * les tables qu'on lui prête, la période d'un régime à une année, une carrière
 * de la demande, par son rang, la ligne d'une carrière de la demande, par
 * leurs rangs, ou une valeur.
 */
/** Les carrières bâties d'options, par simulateur, sous leur texte. */
const CARRIERES_BATIES = new WeakMap();

/**
 * La carrière que `simulateur.carriereSimple` bâtit de ces options, bâtie une
 * fois par simulateur : un balayage des départs la porte à chacun.
 */
function carriereBatieUneFois(simulateur, options) {
  if (!CARRIERES_BATIES.has(simulateur)) {
    CARRIERES_BATIES.set(simulateur, new Map());
  }
  const baties = CARRIERES_BATIES.get(simulateur);
  const cle = JSON.stringify(options);
  if (!baties.has(cle)) {
    baties.set(cle, simulateur.carriereSimple(optionsDeCarriere(options)));
  }
  return baties.get(cle);
}

/** La dernière carrière portée à un départ. */
let portee = { carriere: null, age: null, rendue: null };

/**
 * La même carrière, ses lignes gardées, partie à `age` : ce que
 * `dataclasses.replace(carriere, age_liquidation=age)` fait en Python
 * (`CarriereSimple.depart`, `pont.py`). Un balayage demande de suite, pour un
 * même départ, l'âge et la durée de chaque régime : la dernière se garde, avec
 * ce que le droit a déjà lu d'elle.
 */
function auDepart(carriere, age) {
  if (portee.carriere !== carriere || portee.age !== age) {
    portee = { carriere, age, rendue: partieA(carriere, age) };
  }
  return portee.rendue;
}

function partieA(carriere, age) {
  return new carriere.constructor({
    annee_naissance: carriere.annee_naissance,
    sexe: carriere.sexe,
    lignes: carriere.lignes,
    mois_naissance: carriere.mois_naissance,
    age_liquidation: age,
    jour_naissance: carriere.jour_naissance,
    nombre_enfants: carriere.nombre_enfants,
    naissances_enfants: carriere.naissances_enfants,
    identifiant: carriere.identifiant,
    dates_entree: { ...carriere.dates_entree },
    chronologie: carriere.chronologie,
    personne: carriere.personne,
    lignes_apres_depart: carriere.lignes_apres_depart,
    au_deces: carriere.au_deces,
  });
}

function argumentDuDroit(simulateur, carrieres, argument) {
  if (Object.hasOwn(argument, "simulateur")) {
    return simulateur;
  }
  if (Object.hasOwn(argument, "carriere_simple")) {
    if (argument.depart === undefined) {
      return simulateur.carriereSimple(optionsDeCarriere(argument.carriere_simple));
    }
    return auDepart(carriereBatieUneFois(simulateur, argument.carriere_simple),
      argument.depart);
  }
  if (Object.hasOwn(argument, "moteur")) {
    return moteurAuBaremeDeLAspa(moteurPretant(moteurNeutralise(simulateur,
      argument.neutralise), argument.prets ?? []), argument.bareme_aspa ?? null);
  }
  if (Object.hasOwn(argument, "periode")) {
    const [code, jour] = argument.periode;
    return simulateur.catalogue.obtenir(code).aLaDate(
      typeof jour === "number" ? premierJanvier(jour) : jour);
  }
  if (Object.hasOwn(argument, "carriere")) {
    return carrieres[argument.carriere];
  }
  if (Object.hasOwn(argument, "ligne")) {
    const [carriere, rang] = argument.ligne;
    return carrieres[carriere].lignes[rang];
  }
  if (Object.hasOwn(argument, "durees_du_releve")) {
    return releve.construire(simulateur.scenarioActuel,
      carrieres[argument.durees_du_releve]).durees;
  }
  if (Object.hasOwn(argument, "droits_du_releve")) {
    return releve.construire(simulateur.scenarioActuel,
      carrieres[argument.droits_du_releve]).droits;
  }
  return argument.valeur;
}

/**
 * Chaque appel d'une fonction du droit, `{cle, fonction, arguments}`, sous les
 * paramètres que `pont.py` a passés en données, sur les carrières de la
 * demande, que le Python a bâties : ce que la fonction rend. Une fonction que
 * le pont ne porte pas arrête la demande, au lieu de se perdre.
 */
function droit({ parametres, carrieres, appels }) {
  const inconnues = [...new Set(appels.map(({ fonction }) => fonction))]
    .filter((nom) => !Object.hasOwn(FONCTIONS_DU_DROIT, nom));
  if (inconnues.length > 0) {
    throw new Error(`fonctions du droit que le pont ne fait pas appeler : ${inconnues.join(", ")}`);
  }
  const simulateur = simulateurSous(parametres);
  const lues = carrieres.map(carriereDesDonnees);
  return parCas(appels, ({ fonction, arguments: valeurs }) => FONCTIONS_DU_DROIT[fonction](
    ...valeurs.map((argument) => argumentDuDroit(simulateur, lues, argument))));
}

/** Le coût d'un plancher, ses champs sous les noms du Python (`CoutGarantie`). */
function coutEnDonnees(cout) {
  return {
    plancher_mensuel: cout.plancherMensuel,
    facteur: cout.facteur,
    part_beneficiaires: cout.partBeneficiaires,
    beneficiaires: cout.beneficiaires,
    complement_moyen_mensuel: cout.complementMoyenMensuel,
    cout_annuel_meur: cout.coutAnnuelMeur,
  };
}

/**
 * Les fonctions de la garantie d'une population que le pont fait appeler
 * (`garantieDePopulation`), sous le nom que le Python leur donnait, leurs
 * arguments dans l'ordre du portage. Une fonction de plus s'y déclare, et ce
 * qu'elle rend dans `LECTURES_DE_LA_GARANTIE` de `pont.py`.
 */
const FONCTIONS_DE_LA_GARANTIE = {
  cout_garantie: (...valeurs) => coutEnDonnees(garantie.coutGarantie(...valeurs)),
  cout_garantie_par_sexe:
    (...valeurs) => coutEnDonnees(garantie.coutGarantieParSexe(...valeurs)),
  facteurs_par_sexe: garantie.facteursParSexe,
  manque_moyen: garantie.manqueMoyen,
  pension_moyenne: garantie.pensionMoyenne,
};

/**
 * Chaque appel d'une fonction de la garantie d'une population, `{cle,
 * fonction, arguments}` : ce qu'elle rend, ou le motif de son refus. Un
 * argument est une valeur (`valeur`) ou l'une des distributions de la demande,
 * par son rang (`distribution`). Une fonction que le pont ne porte pas arrête
 * la demande, au lieu de se perdre.
 */
function garantieDePopulation({ distributions, appels }) {
  const inconnues = [...new Set(appels.map(({ fonction }) => fonction))]
    .filter((nom) => !Object.hasOwn(FONCTIONS_DE_LA_GARANTIE, nom));
  if (inconnues.length > 0) {
    throw new Error(
      `fonctions de la garantie que le pont ne fait pas appeler : ${inconnues.join(", ")}`);
  }
  const lues = distributions.map((tranches) => ({
    tranches: tranches.map(([borneInferieure, borneSuperieure, part]) => (
      { borneInferieure, borneSuperieure, part })),
  }));
  return parCas(appels, ({ fonction, arguments: valeurs }) => FONCTIONS_DE_LA_GARANTIE[fonction](
    ...valeurs.map((argument) => (Object.hasOwn(argument, "distribution")
      ? lues[argument.distribution] : argument.valeur))));
}

// -- l'impôt sur le revenu (action 161, note de décision 0007) ------------------

/** Les barèmes de chaque année, par simulateur, puis par indexation et dernière année. */
const CHRONIQUES_DE_L_IMPOT = new WeakMap();

/**
 * Les paramètres de l'impôt de chaque année, lus au paquet puis projetés
 * jusqu'à `derniere` par `indexation`, sur le scénario de projection du
 * simulateur (`BaremesImpotRevenu.chronique`) : une `Map`, bâtie une fois.
 */
function chroniqueDeLImpot(simulateur, indexation, derniere) {
  if (!CHRONIQUES_DE_L_IMPOT.has(simulateur)) CHRONIQUES_DE_L_IMPOT.set(simulateur, new Map());
  const memoire = CHRONIQUES_DE_L_IMPOT.get(simulateur);
  const cle = `${indexation}:${derniere}`;
  if (!memoire.has(cle)) {
    const baremes = impotRevenu.chargerBaremesImpotRevenu(simulateur.paquet);
    if (baremes === null) {
      throw new Error("le paquet ne porte pas les barèmes de l'impôt sur le revenu "
        + "(`impot_revenu`) : l'impôt ne se calcule pas");
    }
    memoire.set(cle, baremes.chronique(derniere, indexation,
      impotRevenu.croissanceMacro(simulateur.macro, indexation)));
  }
  return memoire.get(cle);
}

/**
 * L'impôt sur le revenu de chaque appel, `{cle, annee, foyer}` — le foyer en
 * données, sous les noms de `Foyer` et de `Declarant` : son montant, dans la
 * monnaie de l'année, et s'il est mis en recouvrement ; `null` pour une année
 * sans barème ; ou le motif du refus du foyer. Le coût le demande pour son
 * effet retour (`EffetRetour._impots` de `effet_retour.py`), un lot par année.
 */
function impotsDesFoyers({ parametres, derniere, indexation, appels }) {
  const chronique = chroniqueDeLImpot(simulateurSous(parametres), indexation, derniere);
  return parCas(appels, ({ annee, foyer }) => {
    const bareme = chronique.get(annee);
    if (bareme === undefined) return null;
    const calcul = impotRevenu.impotAuxParametres(new impotRevenu.Foyer({
      ...foyer,
      declarants: foyer.declarants.map((declarant) => new impotRevenu.Declarant(declarant)),
    }), bareme);
    return { impot: calcul.impot, mis_en_recouvrement: calcul.mis_en_recouvrement };
  });
}

// -- la revalorisation servie et l'indexation (action 161, note de décision 0007) --

/** Les revalorisations servies déjà bâties, par simulateur, puis par bornes. */
const REVALORISATIONS_SERVIES = new WeakMap();

/** La revalorisation servie du simulateur, de `premiere` à `derniere`, bâtie une fois. */
function revalorisationServieDe(simulateur, premiere, derniere) {
  if (!REVALORISATIONS_SERVIES.has(simulateur)) {
    REVALORISATIONS_SERVIES.set(simulateur, new Map());
  }
  const memoire = REVALORISATIONS_SERVIES.get(simulateur);
  const cle = `${premiere}:${derniere}`;
  if (!memoire.has(cle)) {
    memoire.set(cle, new RevalorisationServie(simulateur, premiere, derniere));
  }
  return memoire.get(cle);
}

/**
 * Les lectures de la revalorisation servie que le pont fait appeler, sous le
 * nom que le Python leur donne : celles que sa classe garde, pour les
 * confronter. Une lecture de plus s'y déclare, et ce qu'elle rend dans
 * `LECTURES_DE_LA_REVALORISATION_SERVIE` de `pont.py`.
 */
const LECTURES_DE_LA_REVALORISATION_SERVIE = {
  coefficient: (servie, ...valeurs) => servie.coefficient(...valeurs),
  coefficient_stock: (servie, ...valeurs) => servie.coefficientStock(...valeurs),
  coefficient_points: (servie, ...valeurs) => servie.coefficientPoints(...valeurs),
  coefficient_soutenu: (servie, ...valeurs) => servie.coefficientSoutenu(...valeurs),
  coefficients_de_la_proposition: (servie, caisse, depart, annee, fonds) => (
    servie.coefficientsDeLaProposition(caisse, depart, annee, { fonds })),
  regime_convenu: (servie, ...valeurs) => servie.regimeConvenu(...valeurs),
};

/** Les lectures de l'indexation que le pont fait appeler (`LECTURES_DE_L_INDEXATION` de `pont.py`). */
const LECTURES_DE_L_INDEXATION = {
  taux: (indexation, annee) => indexation.taux(annee),
  coefficient: (indexation, depart, arrivee) => indexation.coefficient(depart, arrivee),
};

/** Arrête la demande qui nomme une lecture que le pont ne porte pas. */
function lecturesConnues(appels, lectures, quoi) {
  const inconnues = [...new Set(appels.map(({ methode }) => methode))]
    .filter((nom) => !Object.hasOwn(lectures, nom));
  if (inconnues.length > 0) {
    throw new Error(`lectures ${quoi} que le pont ne fait pas appeler : ${inconnues.join(", ")}`);
  }
}

/**
 * La revalorisation servie d'un jeu de paramètres, de `premiere` à
 * `derniere` (`RevalorisationServie` de `revalorisation.js`, que le portage
 * seul calcule). Avec `series`, ce que la classe Python du même nom lit pour
 * le coût : l'index du compte et la valeur de service convenue de chaque
 * régime, en euros constants, année par année depuis `premiere`, et, de chaque
 * régime du catalogue, le régime convenu, la caisse que la proposition laisse à
 * part et l'année où elle entre au compte (`transition.js`) ; et le fonds des
 * mauvaises années : ce qu'il
 * retient et, chaque année après la bascule, la hausse de l'indice et la part
 * d'une baisse qu'il comble (`fonds`). Puis chaque appel, `{cle, methode,
 * arguments}`, d'une lecture de la classe du portage, pour confronter celles
 * que le Python garde.
 */
function revalorisationServie({ parametres, premiere, derniere, series, appels }) {
  lecturesConnues(appels, LECTURES_DE_LA_REVALORISATION_SERVIE, "de la revalorisation servie");
  const simulateur = simulateurSous(parametres);
  const servie = revalorisationServieDe(simulateur, premiere, derniere);
  const reponse = parCas(appels, ({ methode, arguments: valeurs }) => (
    LECTURES_DE_LA_REVALORISATION_SERVIE[methode](servie, ...valeurs)));
  if (series) {
    reponse.series = {
      premiere: servie.premiereAnnee,
      derniere: servie.derniereAnnee,
      index: [...servie._index.values()],
      points: Object.fromEntries([...servie._series()].map(
        ([regime, serie]) => [regime, [...serie.values()]])),
      convenus: Object.fromEntries(simulateur.scenarioActuel.catalogue.codes.map(
        (code) => [code, servie.regimeConvenu(code)])),
      annees_de_baisse: servie.transition.annees,
      caisses: Object.fromEntries(simulateur.scenarioActuel.catalogue.codes.map(
        (code) => [code, [servie.transition.caisseDe(code), servie.transition.entreeDe(code)]])),
      taux_fonds: simulateur.tauxDuFonds(simulateur.calculs.notionnel_liberal),
      fonds: [...servie.fonds.annees].map(
        ([annee, { part }]) => [annee, servie.fonds.hausses.get(annee), part]),
    };
  }
  return reponse;
}

/**
 * Chaque appel, `{cle, methode, arguments}`, d'une lecture de l'indexation
 * d'un jeu de paramètres (`Indexation` de `indexation.js`) : le taux d'une
 * année, tel quel, ou le rendement cumulé d'une cotisation. Le coût le
 * demande sous une variante démographique (`_sous_la_demographie` de
 * `cout.py`), d'un lot.
 */
function indexationDuCompte({ parametres, appels }) {
  lecturesConnues(appels, LECTURES_DE_L_INDEXATION, "de l'indexation");
  const { indexation } = simulateurSous(parametres);
  return parCas(appels, ({ methode, arguments: valeurs }) => (
    LECTURES_DE_L_INDEXATION[methode](indexation, ...valeurs)));
}

// -- la fin de la revalorisation servie et de l'indexation ----------------------

// -- l'histoire du droit (action 161, note de décision 0007) --------------------

/**
 * Les règles du moteur que l'histoire du droit appelle (`RevalorisationServie`
 * du Python, `coefficient_historique` : ce que le droit a servi aux pensions
 * liquidées, que le coût seul lit), sous le nom de leur jumeau, sur le moteur
 * du scénario 1 : le coefficient de l'article L. 161-23-1 entre deux dates
 * ISO, le produit des décrets de la fonction publique entre deux dates, ce
 * que devient un traitement indiciaire entre deux années, le changement
 * d'unité d'un point entre deux années. Elles s'ajoutent aux fonctions du
 * droit, et le coût les demande par lot, avec la valeur de service du point
 * (`liquider.valeur_du_point`). Ce qu'elles rendent se déclare dans
 * `LECTURES_DE_L_HISTOIRE_DU_DROIT` de `pont.py`.
 */
const FONCTIONS_DE_L_HISTOIRE_DU_DROIT = {
  "scenario_actuel.revalorisations_pensions.generale":
    (moteur, ...valeurs) => moteur.revalorisationsPensions.generale(...valeurs),
  "scenario_actuel.revalorisations_pensions.retenues.fonction_publique.produit":
    (moteur, ...valeurs) => produit(RevalorisationsPensions.retenues(
      moteur.revalorisationsPensions.fonction_publique, ...valeurs)),
  "scenario_actuel.minimum_garanti.ratio_point_indice":
    (moteur, ...valeurs) => moteur.minimumGaranti.ratioPointIndice(...valeurs),
  "scenario_actuel.conversions_points.echelle":
    (moteur, ...valeurs) => moteur.conversionsPoints.echelle(...valeurs),
  "revalorisation.derniere_valeur_publiee": derniereValeurPubliee,
};
Object.assign(FONCTIONS_DU_DROIT, FONCTIONS_DE_L_HISTOIRE_DU_DROIT);

// -- la fin de l'histoire du droit ----------------------------------------------

// -- la fiche de paie (action 161, étape 6e) ------------------------------------

/**
 * Le bloc retraite qu'un appel nomme, en données : `"droit_en_vigueur"`, celui
 * du statut à l'année (`blocDroitEnVigueur`, sans primes) ; ou le bloc de la
 * proposition, `{part_salariale, part_salariale_capitalisation}`, ses deux
 * taux pris aux paramètres — le pilier capitalisé partagé à part quand
 * `part_salariale_capitalisation` n'est pas `null`, hors de la réduction
 * générale, que `partage_taux_unique.py` compare.
 */
function blocDeLaFiche(simulateur, statut, annee, bloc) {
  const { parametres, macro, catalogue, affiliations } = simulateur;
  if (bloc === "droit_en_vigueur") {
    return blocDroitEnVigueur(catalogue, affiliations, statut, annee, 0, macro);
  }
  const { part_salariale: part, part_salariale_capitalisation: partCapitalisee } = bloc;
  const propose = blocTauxUnique(parametres.taux_cotisation_liberal,
    parametres.taux_capitalisation_obligatoire, part);
  if (partCapitalisee === null || partCapitalisee === undefined) return propose;
  const taux = parametres.taux_capitalisation_obligatoire;
  return new BlocRetraite({
    libelle: propose.libelle,
    composantes: propose.composantes.map((composante) => (
      composante.code !== "capitalisation" ? composante : new ComposanteRetraite({
        code: composante.code,
        libelle: composante.libelle,
        salarie: [{ bas: 0, haut: null, taux: taux * partCapitalisee }],
        employeur: [{ bas: 0, haut: null, taux: taux * (1 - partCapitalisee) }],
        dansLaReductionGenerale: false,
      }))),
    remplaceLesContributionsDEquilibre: true,
  });
}

/** La fiche en données, sous les noms du Python : ses montants et ses lignes. */
function ficheEnDonnees(fiche) {
  return {
    brut: fiche.brut,
    net: fiche.net,
    cout_du_travail: fiche.coutDuTravail,
    reduction_generale: fiche.reductionGenerale,
    lignes: fiche.lignes.map(({ code, salarie, employeur, retraite }) => (
      { code, salarie, employeur, retraite })),
  };
}

/**
 * Les lectures de la fiche de paie que le pont fait appeler
 * (`LECTURES_DE_LA_FICHE` de `pont.py`) : la fiche d'un brut, le brut qui
 * épuise un coût du travail, et les taux de chaque étage d'un bloc.
 */
const LECTURES_DE_LA_FICHE = {
  fiche: (lire, brut, bloc, cadre) => ficheEnDonnees(
    lire.constructeur.fiche(lire.annee, brut, lire.plafond, lire.smic, lire.bloc(bloc), cadre)),
  brut_a_cout_donne: (lire, cout, bloc, cadre) => (
    lire.constructeur.brutACoutDonne(cout, lire.plafond, lire.smic, lire.bloc(bloc), cadre)),
  taux_du_bloc: (lire, bloc) => {
    const { composantes } = lire.bloc(bloc);
    return {
      salarie: composantes.flatMap((c) => c.salarie.map((s) => s.taux)),
      employeur: composantes.flatMap((c) => c.employeur.map((s) => s.taux)),
    };
  },
};

/**
 * Les fiches de paie d'un profil (`ConstructeurFiche` de `remuneration.js`,
 * dont le Python garde le jumeau pour le coût) : sous `parametres`, à
 * `annee`, au plafond de la Sécurité sociale et au Smic de l'année, qui
 * reviennent avec la réponse, chaque appel `{cle, methode, arguments}` d'une
 * lecture de la fiche, le bloc retraite nommé en données (`blocDeLaFiche`).
 * `partage_taux_unique.py` le demande d'un lot.
 */
function fichesDePaie({ parametres, profil, statut, annee, appels }) {
  lecturesConnues(appels, LECTURES_DE_LA_FICHE, "de la fiche de paie");
  const simulateur = simulateurSous(parametres);
  const lire = {
    annee,
    constructeur: new ConstructeurFiche(simulateur.baremePrelevements.profil(profil)),
    plafond: simulateur.macro.plafond_securite_sociale.valeur(annee),
    smic: smicAnnuel(simulateur.macro, annee),
    bloc: (bloc) => blocDeLaFiche(simulateur, statut, annee, bloc),
  };
  const reponse = parCas(appels, ({ methode, arguments: valeurs }) => (
    LECTURES_DE_LA_FICHE[methode](lire, ...valeurs)));
  reponse.reperes = { plafond: lire.plafond, smic: lire.smic };
  return reponse;
}

// -- la fin de la fiche de paie --------------------------------------------------

const LECTURES = {
  carrieres, saisies, grille_du_cout: grilleDuCout, carrieres_des_saisies: carrieresDesSaisies,
  simulations, scenario_actuel: scenarioActuel, droit, ages_de_depart: agesDeDepart,
  carrieres_de_la_grille: carrieresDeLaGrille, avantages, departs_des_cas: departsDesCas,
  debuts_de_la_surcote: debutsDeLaSurcote, garantie: garantieDePopulation,
  impot: impotsDesFoyers, revalorisation_servie: revalorisationServie,
  indexation: indexationDuCompte, fiches_de_paie: fichesDePaie,
};

// -- la façade des tests (action 161, note de décision 0007) -------------------

/**
 * Un objet du portage écrit tel qu'il est, pour que `pont.py` le relise sous
 * le type de son jumeau, champ par champ (`lu_strictement`) : chacun de ses
 * champs publics, sous son nom ; une suite ou un ensemble en liste, une table
 * (`Map`) en objet ; une carrière comme le pont l'écrit partout
 * (`carriereEnDonnees`) ; un nombre non fini par son nom, que JSON n'écrit
 * pas. Les mémoires de l'objet, ses champs privés, ne passent pas, ni une
 * méthode qu'il tient en champ (`donnees` d'un départ), que le type du Python
 * porte lui-même : s'il attendait là une donnée, sa lecture s'arrête. Ailleurs,
 * une fonction arrête le pont, au lieu de se perdre.
 */
function telQuel(valeur) {
  if (valeur === null || valeur === undefined) return null;
  if (typeof valeur === "number") return Number.isFinite(valeur) ? valeur : String(valeur);
  if (typeof valeur === "function") {
    throw new TypeError("une fonction ne passe pas le pont");
  }
  if (typeof valeur !== "object") return valeur;
  if (Array.isArray(valeur)) return valeur.map(telQuel);
  if (valeur instanceof Set) return [...valeur].map(telQuel);
  if (valeur instanceof Carriere) return carriereEnDonnees(valeur);
  const champs = valeur instanceof Map ? [...valeur]
    : Object.entries(valeur)
      .filter(([nom, element]) => !nom.startsWith("_") && typeof element !== "function");
  return Object.fromEntries(champs.map(([nom, element]) => [nom, telQuel(element)]));
}

/** Les options d'un bâtisseur de carrière que le Python a écrites
 *  (`optionsDeCarriere`), le département d'outre-mer de chaque année compris,
 *  une table lui aussi. */
function optionsDeLaFacade(options) {
  const { outre_mer: outreMer = null } = options;
  return {
    ...optionsDeCarriere(options),
    ...(outreMer === null ? {} : {
      outre_mer: new Map(Object.entries(outreMer).map(([annee, lieu]) => [Number(annee), lieu])),
    }),
  };
}

/**
 * Les sortes d'entrées du journal dont le contenu ne passe pas le pont : une
 * liquidation tient son contexte, les tables du moteur, et pèserait cent
 * mégaoctets. `pont.py` refuse qu'on le lise (`ContenuNonLu`).
 */
const CONTENUS_QUI_NE_PASSENT_PAS = new Set(["liquidation"]);

/**
 * La comparaison telle que le portage la tient (`telQuel`), et son journal
 * entrée par entrée, dans l'ordre de leur inscription : ce qui date chacune,
 * et son contenu, quand il passe.
 */
function comparaisonTelleQuelle({ journal, ...comparaison }) {
  return {
    ...telQuel(comparaison),
    // Une règle de la carrière, que la carrière nue du Python ne porte pas.
    trimestres_actuels: comparaison.carriere.trimestresActuels,
    journal: journalTelQuel(journal),
  };
}

/**
 * Le journal entrée par entrée, dans l'ordre de leur inscription : ce qui
 * date chacune, et son contenu, quand il passe (`journal_des_donnees` de
 * `pont.py`).
 */
function journalTelQuel(journal) {
  return journal === null ? null : [...journal].map(({ contenu, ...entree }) => ({
    ...telQuel(entree),
    contenu: CONTENUS_QUI_NE_PASSENT_PAS.has(entree.sorte) ? null : telQuel(contenu),
  }));
}

/**
 * Les faits que la carrière lit de sa chronologie et que la façade sert
 * (`carriere.fait`) : le nom de la lecture du jumeau, celui du portage.
 */
const FAITS_DE_LA_CARRIERE = Object.freeze({
  pension_d_invalidite: "pensionDInvalidite",
  radiation_pour_invalidite: "radiationPourInvalidite",
  incapacite_permanente: "incapacitePermanente",
  inaptitude: "inaptitude",
  periodes_a_l_etranger: "periodesALEtranger",
  pensions_etrangeres: "pensionsEtrangeres",
  residence: "residence",
  mois_en_france: "moisEnFrance",
  collectivite: "collectivite",
  reversion_agricole: "reversionAgricole",
  emploi_retraite: "emploiRetraite",
  retraite_progressive: "retraiteProgressive",
  naissances_des_enfants: "naissancesDesEnfants",
  enfant_invalide: "enfantInvalide",
  annees_declarees: "anneesDeclarees",
  conjoint: "conjoint",
  ex_conjoints: "exConjoints",
  deces: "deces",
});

/**
 * Les entrées du moteur que les tests appellent, sous le nom de leur jumeau
 * Python (`tests/facade.py`) : la comparaison entière d'une carrière ; les
 * bâtisseurs de carrière, du simulateur — qui vérifient l'affiliation — et de
 * la carrière, sur les séries du simulateur ; le scénario 1, son résultat
 * entier ; la réversion. Une entrée de plus s'y déclare, et ce qu'elle rend
 * dans `LECTURES_DE_LA_FACADE` de `pont.py`.
 */
const ENTREES_DE_LA_FACADE = {
  "simulateur.simuler":
    (simulateur, carriere) => comparaisonTelleQuelle(simulateur.simuler(carriere)),
  "simulateur.carriere_simple": (simulateur, options) => carriereEnDonnees(
    simulateur.carriereSimple(optionsDeLaFacade(options))),
  "simulateur.carriere_parcours": (simulateur, options) => carriereEnDonnees(
    simulateur.carriereParcours(optionsDeLaFacade(options))),
  "simulateur.carriere_releve": (simulateur, options) => carriereEnDonnees(
    simulateur.carriereReleve(options)),
  "carriere.depuis_profil": (simulateur, options) => carriereEnDonnees(
    Carriere.depuisProfil({ ...optionsDeLaFacade(options), macro: simulateur.macro })),
  "carriere.depuis_parcours": (simulateur, options) => carriereEnDonnees(
    Carriere.depuisParcours({ ...optionsDeLaFacade(options), macro: simulateur.macro })),
  "carriere.depuis_releve": (simulateur, options) => carriereEnDonnees(
    Carriere.depuisReleve({ ...options, macro: simulateur.macro })),
  // La chronologie complétée, telle quelle : le portage en tire les années.
  "carriere.depuis_chronologie": (simulateur, { chronologie, personne, identifiant }) =>
    carriereEnDonnees(Carriere.depuisChronologie(chronologie, simulateur.macro, personne,
      identifiant)),
  // Les drapeaux de `calculer` suivent la carrière, tous, dans l'ordre du jumeau.
  "scenario_actuel.calculer": (moteur, carriere, ...drapeaux) => telQuel(
    moteur.calculer(carriere, ...drapeaux)),
  "reversion.reversion": (...valeurs) => FONCTIONS_DU_DROIT["reversion.reversion"](...valeurs),
  // Les drapeaux du relevé suivent la carrière, dans l'ordre du jumeau.
  "releve.construire": (moteur, carriere, avantages, gratuits, successions) => releveEnDonnees(
    releve.construire(moteur, carriere, {
      avantagesNonContributifs: avantages, pointsGratuits: gratuits,
      liquiderSuccessions: successions,
    }), carriere),
  "simulateur.regime_fusionne": (simulateur) => telQuel(simulateur.regimeFusionne),
  // Ce que la garantie vieillesse de la proposition ajoute à une pension
  // obligatoire, sur cette carrière (scénario 6).
  // Les contributions d'équilibre de l'Agirc-Arrco que verse la carrière, par
  // année : des paires [année, montant], dans l'ordre des années.
  "contributions.d_une_carriere": (simulateur, carriere) => [
    ...contributionsDUneCarriere(simulateur, carriere)].sort(([a], [b]) => a - b),
  "simulateur.garantie_vieillesse": (simulateur, carriere, pension, rente) => telQuel(
    simulateur.scenarioLiberal._garantieVieillesse(carriere, pension, rente)),
  // Le scénario 6 sur une carrière telle quelle, et la carrière que la
  // proposition fait liquider : `null` quand c'est la même, que la façade
  // rend alors elle-même.
  "simulateur.proposition": (simulateur, carriere) => telQuel(
    simulateur.proposition(carriere)),
  "simulateur.carriere_proposition": (simulateur, carriere) => {
    const reportee = simulateur.carriereProposition(carriere);
    return reportee === carriere ? null : carriereEnDonnees(reportee);
  },
  // La carrière poursuivie jusqu'à un départ plus tardif, sur les séries du
  // simulateur ; `null` quand c'est la même.
  "carriere.prolongee": (simulateur, carriere, age, attenteTravaillee) => {
    const prolongee = carriere.prolongee(age, simulateur.macro, attenteTravaillee);
    return prolongee === carriere ? null : carriereEnDonnees(prolongee);
  },
  // Ce que la carrière compte : les trimestres que chaque ligne fait entrer
  // dans la durée d'assurance, leur cumul sur des lignes données par leur
  // rang, l'année où l'exploitant agricole cesse, la date d'entrée d'un statut.
  "carriere.trimestres_retenus": (carriere) => carriere.lignes.map(
    (ligne) => carriere.trimestresRetenus(ligne)),
  "carriere.trimestres_cumules": (carriere, rangs) => carriere.trimestresCumules(
    rangs.map((rang) => carriere.lignes[rang])),
  "carriere.annee_de_cessation_agricole": (carriere) => carriere.anneeDeCessationAgricole,
  "carriere.date_entree": (carriere, affiliation) => carriere.dateEntree(affiliation),
  // Ce que la carrière lit de sa chronologie, par le nom de la lecture du
  // jumeau (`FAITS_DE_LA_CARRIERE` de `pont.py`) : son nom, et ce qu'elle rend.
  "carriere.fait": (carriere, nom) => {
    if (!Object.hasOwn(FAITS_DE_LA_CARRIERE, nom)) {
      throw new Error(`carriere.fait : fait inconnu, ${nom}`);
    }
    return { nom, valeur: telQuel(carriere[FAITS_DE_LA_CARRIERE[nom]]) };
  },
  // Ce que la carrière retient de chaque ligne, dans leur ordre ; la qualité
  // de l'exploitant agricole, année par année ; les services d'un statut.
  "carriere.parts_retenues": (carriere) => carriere.lignes.map(
    (ligne) => carriere.partRetenueLigne(ligne)),
  // La part de l'année que cotise chaque ligne, dans leur ordre.
  "carriere.parts_cotisees": (carriere) => carriere.lignes.map(
    (ligne) => carriere.partCotiseeLigne(ligne)),
  "carriere.qualites_agricoles": (carriere, annees) => annees.map(
    (annee) => carriere.qualiteAgricole(annee)),
  "carriere.duree_de_service": (carriere, affiliations, jusquA) => carriere.dureeDeService(
    affiliations, jusquA),
  "carriere.date_de_service": (carriere, affiliations, annees) => carriere.dateDeService(
    affiliations, annees),
  // Les copies de travail de la carrière : liquidée à une autre date, arrêtée
  // au décès, portant d'autres lignes — celles d'une seconde carrière, qui
  // les transmet ; `null` quand c'est la même.
  "carriere.liquidee_au": (carriere, { annee, mois }) => {
    const liquidee = carriere.liquideeAu(new DateMois(annee, mois));
    return liquidee === carriere ? null : carriereEnDonnees(liquidee);
  },
  "carriere.arretee_au_deces": (carriere, date, liquideeLe) => carriereEnDonnees(
    carriere.arreteeAuDeces(new DateMois(date.annee, date.mois), liquideeLe === null
      ? null : new DateMois(liquideeLe.annee, liquideeLe.mois))),
  "carriere.avec_lignes": (carriere, porteuse) => carriereEnDonnees(
    carriere.avecLignes(porteuse.lignes)),
  // Les paramètres qui liquident la pension, ceux que le moteur lit à la
  // date (`periodeDeLiquidation` de `droit/commun.js`), par les rangs de
  // leurs quatre lignes (`rangsDesLignes`), dont le Python les assemble.
  "commun.periode_de_liquidation": (simulateur, code, annee, mois) => {
    const regime = simulateur.catalogue.obtenir(code);
    const parametres = commun.periodeDeLiquidation(regime, new DateMois(annee, mois));
    return parametres === null ? null : rangsDesLignes(regime, parametres);
  },
  // « Faire vivre », sur le scénario 1 que le portage refait de la carrière.
  "revalorisation.faire_vivre": (simulateur, carriere, annee) => telQuel(faireVivre(
    simulateur, carriere, simulateur.scenarioActuel.calculer(carriere), annee)),
  // Le système 1 servi en `annee` : « faire vivre », puis « foyer et net ».
  "revalorisation.actuel_aujourd_hui": (simulateur, carriere, annee) => telQuel(
    revalorisation.actuelAujourdhui(
      simulateur, carriere, simulateur.scenarioActuel.calculer(carriere), annee)),
  // Les étapes du relevé, chacune seule, refaites de la carrière : bornée, la
  // carrière est celle que le relevé lit (`indemnisationBornee`).
  "coordonner.coordonner": (moteur, carriere) => coordinationEnDonnees(
    coordonnerEtape.coordonner(moteur, carriere), carriere),
  "compter.compter": (moteur, carriere, bornee, avantages) => dureesEnDonnees(
    etapes(moteur, carriere, bornee, avantages).durees, carriere),
  "acquerir.acquerir": (moteur, carriere, bornee, avantages, gratuits) => {
    const { coordination, durees } = etapes(moteur, carriere, bornee, avantages);
    return droitsEnDonnees(acquerirEtape.acquerir(moteur, coordination, durees, gratuits));
  },
  // `annees`, les années que le filtre du Python accepte, ou `null` sans filtre.
  "compter.cumul_plafonne": (moteur, carriere, bornee, avantages, table, membres,
    annees = null) => etapes(moteur, carriere, bornee, avantages).durees.cumulPlafonne(
    table, membres, annees === null ? null : (annee) => annees.includes(annee)),
  // Deux règles du compte des périodes assimilées, sur des jours depuis 1970 :
  // ce qu'elles rendent, année par année, en couples.
  "compter.trimestres_du_contrat": (debut, fin) => [
    ...compterEtape.trimestresDuContrat(debut, fin)],
  "compter.jours_par_annee": (debut, fin, jours) => [
    ...compterEtape.joursParAnnee(debut, fin, jours)],
  "compter.des_regimes": (moteur, carriere, bornee, avantages, membres) => {
    const { durees } = etapes(moteur, carriere, bornee, avantages);
    return {
      services_effectifs: durees.servicesEffectifs(membres),
      services_liquidables: durees.servicesLiquidables(membres),
      services: durees.servicesDesEmplois(membres),
      majorations: durees.majorationsDesEmplois(membres),
      bonifications: durees.bonificationsDesEmplois(membres),
      hors_surcote: durees.dureeHorsSurcote(membres),
    };
  },
};

/** La coordination et les durées de la carrière, bornée ou non. */
function etapes(moteur, carriere, bornee, avantages) {
  const coordination = coordonnerEtape.coordonner(
    moteur, bornee ? ouvrir.indemnisationBornee(moteur, carriere) : carriere);
  return { coordination, durees: compterEtape.compter(moteur, coordination, avantages) };
}

/**
 * La coordination en données : ce que son schéma décrit (`donnees`), les
 * régimes de chaque ligne, et la carrière rétablie, ou `inchangee` quand la
 * coordination a gardé celle qu'elle a reçue.
 */
function coordinationEnDonnees(coordination, carriere) {
  const inchangee = coordination.carriere === carriere;
  return {
    donnees: telQuel(coordination.donnees()),
    regimes: coordination.regimes.map((regimes) => [...regimes]),
    inchangee,
    carriere: inchangee ? null : carriereEnDonnees(coordination.carriere),
  };
}

/**
 * Les durées en données, par ce que les tests en lisent : par compte, régime
 * et année ; le plafond de chaque année de la carrière, de sa première à
 * celle de l'effet ; la durée de chaque régime et la durée tous régimes ; ce
 * qui se compte hors des années ; les trimestres des enfants ; et ce que leur
 * schéma décrit (`donnees`).
 */
function dureesEnDonnees(durees, carriere) {
  const premiere = Math.min(...carriere.lignes.map((ligne) => ligne.annee));
  const annees = [];
  for (let annee = premiere; annee <= carriere.dateLiquidation.annee; annee += 1) {
    annees.push(annee);
  }
  const comptes = Object.keys(durees.parAnnee);
  const { enfants } = durees;
  return {
    par_annee: Object.fromEntries(comptes.map((compte) => [compte,
      [...durees.parAnnee[compte]].map(([code, parAnnee]) => [code, [...parAnnee]])])),
    plafonds: Object.fromEntries(comptes.map((compte) => [compte,
      annees.map((annee) => [annee, durees.plafond(compte, annee)])])),
    trimestres_par_regime: [...durees.trimestresParRegime],
    trimestres: durees.trimestres,
    hors_annee: Object.fromEntries(Object.entries(durees.horsAnnee)
      .map(([compte, parRegime]) => [compte, [...parRegime]])),
    enfants: enfants === null ? null : {
      trimestres: enfants.trimestres, regimes: [...enfants.regimes],
      dispositifs: [...enfants.dispositifs],
      enfants: enfants.enfants.map(({ enfant, naissance, regime, dispositif, version }) => ({
        enfant, naissance, regime, dispositif, version,
      })),
      par_regime: [...enfants.parRegime()],
    },
    donnees: telQuel(durees.donnees()),
  };
}

/**
 * Les droits en données, par ce que les tests en lisent : les points,
 * `[code, annee, points, taux]`, et les cotisations revalorisées,
 * `[code, annee, montant]`, dans l'ordre ; les points acquis et la majoration
 * de chaque régime ; les plafonds de durée, `[code, total, avant, retenus]` ;
 * les points gratuits, `code → [points, avant]` ; et ce que leur schéma
 * décrit (`donnees`).
 */
function droitsEnDonnees(droits) {
  return {
    points: droits.points.map((point) => [...point]),
    cotisations: droits.cotisations.map((cotisation) => [...cotisation]),
    points_acquis: [...droits.pointsAcquis],
    majoration_points: [...droits.majorationPoints],
    plafonds: droits.plafonds.map((plafond) => [...plafond]),
    gratuits: [...droits.gratuits].map(([code, gratuit]) => [code, [...gratuit]]),
    donnees: telQuel(droits.donnees()),
  };
}

/**
 * Le relevé des droits en données, par ce que les tests en lisent : ses
 * durées et ses droits (`dureesEnDonnees`, `droitsEnDonnees`), sa
 * coordination (`coordinationEnDonnees`), les membres du groupe de chaque
 * régime qui liquide avec d'autres, et l'enveloppe du contrat C.5
 * (`donnees`). Ses durées repassent au portage par la carrière dont il vient
 * (`durees_du_releve`, `argumentDuDroit`).
 */
function releveEnDonnees(leReleve, carriere) {
  return {
    durees: dureesEnDonnees(leReleve.durees, carriere),
    droits: droitsEnDonnees(leReleve.droits),
    coordination: coordinationEnDonnees(leReleve.coordination, carriere),
    groupes: [...leReleve.groupes].map(([code, membres]) => [code, [...membres]]),
    donnees: telQuel(leReleve.donnees()),
  };
}

/**
 * Une entrée de la façade, `{entree, arguments}`, sous les paramètres et sur
 * les carrières de la demande, comme un appel du droit (`droit`) : ce qu'elle
 * rend (`rendu`), ou, quand le portage la refuse, la classe et le motif de
 * son erreur (`refus`), que `pont.py` lève sous le type du Python. Une entrée
 * que la façade ne sert pas arrête la demande.
 */
function facade({ parametres, carrieres, entree, arguments: valeurs }) {
  if (!Object.hasOwn(ENTREES_DE_LA_FACADE, entree)) {
    throw new Error(`entrée que la façade ne sert pas : ${entree}`);
  }
  const simulateur = simulateurSous(parametres);
  const lues = carrieres.map(carriereDesDonnees);
  try {
    return {
      rendu: ENTREES_DE_LA_FACADE[entree](
        ...valeurs.map((argument) => argumentDuDroit(simulateur, lues, argument))),
    };
  } catch (erreur) {
    if (erreurDuProgramme(erreur) || !(erreur instanceof Error)) {
      throw erreur;
    }
    return { refus: { classe: erreur.constructor.name, motif: erreur.message } };
  }
}
LECTURES.facade = facade;

// Les tables du moteur, par la façade : un bloc à part (action 161).

/**
 * Les blocs d'un régime dans l'ordre où le pont désigne des paramètres
 * assemblés par les rangs de leurs lignes : celui de `Regime._assembler`.
 */
const BLOCS_DES_RANGS = ["liquidation", "structure", "servi", "cotisation"];

/**
 * Les rangs, dans leurs blocs, des quatre lignes dont ces paramètres sont
 * assemblés (`Regime._assembler`), `null` pour une ligne absente : le Python,
 * dont les blocs ont les mêmes lignes, les assemble de même
 * (`Regime.par_rangs` de `donnees/regimes.py`).
 */
function rangsDesLignes(regime, parametres) {
  return parametres.lignes.map((ligne, rang) => (
    ligne === null ? null : regime[BLOCS_DES_RANGS[rang]].indexOf(ligne)));
}

/**
 * Un argument d'une méthode de table ou d'une règle du droit que la façade
 * sert (`_argument_de_la_facade` de `pont.py`). Six passent par leur
 * marque : les séries du simulateur, `{"@": "series"}` ; son régime unique,
 * `{"@": "regime_fusionne"}`, à un constructeur seulement ; un régime du
 * catalogue, `{"@": "regime", code}` ; des paramètres d'un régime du
 * catalogue, `{"@": "parametres", regime, liquidation, structure, servi,
 * cotisation}`, assemblés des lignes de ces rangs dans ses blocs
 * (`BLOCS_DES_RANGS`) ; une date au
 * mois, `{"@": "date_mois", annee, mois}`, une vraie `DateMois` ; une table,
 * `{"@": "table", entrees}`, une `Map` de ces entrées, leurs clés sous leur
 * type (`TABLES_DES_REGLES` de `pont.py`). Une ligne
 * que le catalogue ne tient pas arrête la demande, au lieu de passer pour un
 * refus du moteur.
 */
function argumentDeLaFacade(porteur, valeur) {
  const { macro, catalogue } = porteur;
  const marque = valeur !== null && typeof valeur === "object" && !Array.isArray(valeur)
    ? valeur["@"] : undefined;
  if (marque === "series") return macro;
  if (marque === "salaire_moyen") return (annee) => salaireMoyenAnnuel(macro, annee);
  if (marque === "durees_posees") {
    return { trimestresParRegime: new Map(valeur.trimestres_par_regime) };
  }
  if (marque === "regime_fusionne") {
    if (!(porteur instanceof Simulateur)) {
      throw new TypeError("régime unique passé à ce qui n'est pas un simulateur");
    }
    return porteur.regimeFusionne;
  }
  if (marque === "date_mois") return new DateMois(valeur.annee, valeur.mois);
  if (marque === "table") return new Map(valeur.entrees);
  if (marque === "contexte") {
    return new ContexteDeLiquidation(
      porteur instanceof Simulateur ? porteur.scenarioActuel : porteur, valeur.neutralisations);
  }
  if (marque === "regime") return catalogue.obtenir(valeur.code);
  if (marque === "parametres") {
    const regime = catalogue.obtenir(valeur.regime);
    const lignes = BLOCS_DES_RANGS.map((bloc) => (
      valeur[bloc] === null ? null : regime[bloc][valeur[bloc]]));
    if (lignes.includes(undefined)) {
      throw new TypeError(`ligne que le catalogue ne tient pas : ${JSON.stringify(valeur)}`);
    }
    return regime._assembler(...lignes);
  }
  return valeur;
}

/**
 * La méthode d'une table du moteur du scénario 1, sous les noms du Python
 * (`table_du_moteur` de `pont.py`, qui déclare celles que la façade sert) :
 * ce qu'elle rend sur ces arguments (`argumentDeLaFacade`), tel quel
 * (`telQuel`). Une table ou une méthode que le moteur ne tient pas arrête la
 * demande, au lieu de passer pour un refus du moteur.
 */
ENTREES_DE_LA_FACADE["scenario_actuel.table"] = (moteur, table, methode, ...valeurs) => {
  const tenue = moteur[enChameau(table)];
  // Une méthode privée au Python (`_portes`) est publique au portage, sous
  // son nom sans le tiret bas.
  const nom = enChameau(methode.replace(/^_(?=[a-z])/, ""));
  if (tenue === null || typeof tenue !== "object" || typeof tenue[nom] !== "function"
    || nom.startsWith("_")) {
    throw new TypeError(`table ou méthode que le moteur ne tient pas : ${table}.${methode}`);
  }
  return telQuel(tenue[nom](...valeurs.map((valeur) => argumentDeLaFacade(moteur, valeur))));
};

// Le constructeur du compte, par la façade : un bloc à part (action 161).

/**
 * La méthode d'un constructeur du compte du simulateur, sous les noms du
 * Python (`constructeur_du_compte` de `pont.py`, qui déclare celles que la
 * façade sert) : ce qu'elle rend sur ces arguments (`argumentDeLaFacade`),
 * tel quel (`telQuel`). Un constructeur ou une méthode que le simulateur ne
 * tient pas arrête la demande, au lieu de passer pour un refus du moteur.
 */
ENTREES_DE_LA_FACADE["simulateur.constructeur"] = (simulateur, constructeur, methode,
  ...valeurs) => {
  const tenu = constructeur.startsWith("constructeur") || constructeur === "convertisseur"
    ? simulateur[enChameau(constructeur)] : undefined;
  const nom = enChameau(methode);
  if (tenu === null || typeof tenu !== "object" || typeof tenu[nom] !== "function"
    || nom.startsWith("_")) {
    throw new TypeError(
      `constructeur ou méthode que le simulateur ne tient pas : ${constructeur}.${methode}`);
  }
  return telQuel(tenu[nom](...valeurs.map((valeur) => argumentDeLaFacade(simulateur, valeur))));
};

/**
 * La méthode des données de mortalité du simulateur, sous les noms du Python
 * (`mortalite_du_simulateur` de `pont.py`, qui déclare celles que la façade
 * sert) : ce qu'elle rend sur ces arguments, tel quel (`telQuel`). Une
 * méthode que les données ne tiennent pas arrête la demande.
 */
ENTREES_DE_LA_FACADE["simulateur.mortalite"] = (simulateur, nom, methode, ...valeurs) => {
  const tenue = nom === "mortalite" ? simulateur.mortalite : undefined;
  const methodeEnChameau = enChameau(methode);
  if (tenue === undefined || typeof tenue[methodeEnChameau] !== "function"
    || methodeEnChameau.startsWith("_")) {
    throw new TypeError(`méthode que la mortalité ne tient pas : ${nom}.${methode}`);
  }
  return telQuel(tenue[methodeEnChameau](
    ...valeurs.map((valeur) => argumentDeLaFacade(simulateur, valeur))));
};

// Les règles du droit, par la façade : un bloc à part (action 161).

/** Les modules du droit dont la façade sert des règles, sous leur nom. */
const MODULES_DU_DROIT = {
  // Hors du droit : le relevé prolongé et le salaire moyen d'une année.
  acquerir: acquerirEtape,
  carriere: { prolongerReleve, salaireMoyenAnnuel },
  // La plus longue maturité achetable, que les tests de la capitalisation lisent.
  capitalisation: { MATURITE_MAXIMALE },
  categories,
  // Le barème par tranches du régime unique.
  compte: { tauxDuBareme },
  commun,
  compter: compterEtape,
  // `pension_majoree` reçoit ses options par leur nom, que le Python passe
  // dans l'ordre de son jumeau.
  completer: {
    ...completer,
    pensionMajoree: (moteur, carriere, eligible, pension, ressources, quand, regle,
      tauxPleinRequis, surcoteComprise) => completer.pensionMajoree(
      moteur, carriere, eligible, pension, ressources,
      { quand, regle, tauxPleinRequis, surcoteComprise }),
  },
  cultes, cumul, departs, foyer: foyerEtape, invalidite, limite_age: limiteAge, liquider, ouvrir,
  progressive, releve, reversion,
  revalorisation, seconde,
};

/**
 * Une règle du droit, sous les noms du Python (`regle_du_droit` de `pont.py`,
 * qui déclare celles que la façade sert) : ce qu'elle rend sur ces arguments
 * (`argumentDeLaFacade`), dans l'ordre de son jumeau, tel quel (`telQuel`).
 * Un module ou une règle que le portage ne tient pas arrête la demande, au
 * lieu de passer pour un refus du moteur.
 */
ENTREES_DE_LA_FACADE["droit.regle"] = (simulateur, module, regle, ...valeurs) => {
  // Une règle privée au Python (`_cumuler`) est exportée par le portage sous
  // son nom sans le tiret bas, pour la façade seule.
  const nom = enChameau(regle.replace(/^_(?=[a-z])/, ""));
  if (!Object.hasOwn(MODULES_DU_DROIT, module) || nom.startsWith("_")
    || typeof MODULES_DU_DROIT[module][nom] !== "function") {
    throw new TypeError(`règle que le droit ne tient pas : ${module}.${regle}`);
  }
  return telQuel(MODULES_DU_DROIT[module][nom](
    ...valeurs.map((valeur) => argumentDeLaFacade(simulateur, valeur))));
};

/**
 * Une constante du droit, sous son nom (`constante_du_droit` de `pont.py`,
 * qui déclare celles que la façade lit) : une valeur simple, telle quelle, ou
 * une table de valeurs simples — un `Map` ou un objet —, en objet. Ce que le
 * module n'exporte pas, ou qui n'est ni l'une ni l'autre, arrête la demande.
 */
ENTREES_DE_LA_FACADE["droit.constante"] = (simulateur, module, nom) => {
  const valeur = Object.hasOwn(MODULES_DU_DROIT, module) ? MODULES_DU_DROIT[module][nom]
    : undefined;
  const simple = (v) => ["number", "string", "boolean"].includes(typeof v);
  if (simple(valeur)) {
    return valeur;
  }
  // Une liste de valeurs simples (`FICHES`), que le Python lit en tuple.
  if (Array.isArray(valeur) && valeur.every(simple)) {
    return [...valeur];
  }
  const table = valeur instanceof Map ? Object.fromEntries(valeur)
    : valeur !== null && Object.getPrototypeOf(valeur ?? 0) === Object.prototype ? { ...valeur }
      : null;
  if (table === null || !Object.values(table).every(simple)) {
    throw new TypeError(`constante que le droit ne tient pas : ${module}.${nom}`);
  }
  return table;
};

// La liquidation, par la façade : un bloc à part (action 161).

/**
 * La demande qu'un départ appelle (`demande_de_depart` du Python), ses champs
 * sous les noms de la classe `Demande` du Python.
 */
ENTREES_DE_LA_FACADE["liquidation.demande_de_depart"] = (carriere, nature) => {
  const demande = demandeDeDepart(carriere, nature);
  return {
    personne: demande.personne, date_effet: demande.dateEffet, evenement: demande.evenement,
    date_evenement: demande.dateEvenement, motif: demande.motif, nature: demande.nature,
    regimes: [...demande.regimes],
  };
};

/**
 * La liquidation d'une demande (`liquidation_des_donnees` de `pont.py`),
 * dans l'état d'une carrière seule, sous le contexte du moteur et ses
 * neutralisations : ce que les tests en lisent — le taux de ses pensions, la
 * pension de chaque régime, ses totaux, ses mesures et ses avantages, les
 * lignes du relevé qu'elle a lues, ce que le contrat C.6 en décrit
 * (`donnees`), et les appels de `liquider` qu'elle a coûtés, liquidations
 * d'essai comprises —, tel quel (`telQuel`). La liquidation entière tient son
 * contexte, les tables du moteur, et ne passe pas le pont
 * (`CONTENUS_QUI_NE_PASSENT_PAS`).
 */
ENTREES_DE_LA_FACADE["liquidation.liquider"] = (moteur, demande, carriere, neutralisations,
  avecJournal = false, servies = [], initiales = []) => {
  const avant = appels();
  const journal = avecJournal ? new Journal() : null;
  const liquidee = liquiderLaDemande(new Demande(demande),
    new Etat(carriere, journal, servies, initiales),
    new ContexteDeLiquidation(moteur, neutralisations));
  return liquidationTelleQuelle(liquidee, appels() - avant, journal);
};

/** Une demande de retraite progressive (`Progressive` du Python), de ses champs. */
function progressiveDeLaFacade({ date: [annee, mois], bases, complementaires, ...champs }) {
  return new progressive.Progressive({
    date: new DateMois(annee, mois), quotite: champs.quotite, motif: champs.motif,
    fraction: champs.fraction, bases: new Set(bases), complementaires: new Set(complementaires),
    ageMinimum: champs.age_minimum, dureeRequise: champs.duree_requise,
    trimestres: champs.trimestres,
  });
}

/**
 * La liquidation provisoire de la retraite progressive (`progressive.liquider`
 * du Python), sur la carrière arrêtée à sa date, sous le contexte du moteur et
 * ses neutralisations : ce que les tests en lisent, comme d'une liquidation.
 */
ENTREES_DE_LA_FACADE["progressive.liquider"] = (moteur, carriere, demande, neutralisations) => {
  const avant = appels();
  const liquidee = progressive.liquider(moteur, carriere,
    new ContexteDeLiquidation(moteur, neutralisations), progressiveDeLaFacade(demande));
  return liquidationTelleQuelle(liquidee, appels() - avant, null);
};

/**
 * Les pensions provisoires que la pension complète ne peut descendre sous
 * (`progressive.initiales` du Python), de la liquidation provisoire de cette
 * demande, refaite : elle est pure. `[[régime, montant, surcote], …]`.
 */
ENTREES_DE_LA_FACADE["progressive.initiales"] = (moteur, carriere, demande, neutralisations,
  [annee, mois], regimes = null) => {
  const lue = progressiveDeLaFacade(demande);
  const provisoire = progressive.liquider(moteur, carriere,
    new ContexteDeLiquidation(moteur, neutralisations), lue);
  return progressive.initiales(moteur, lue, provisoire, new DateMois(annee, mois),
    regimes === null ? null : new Set(regimes));
};

/**
 * Ce que les tests lisent d'une liquidation (`liquidation_des_donnees` de
 * `pont.py`), et la date et l'ouverture de la carrière qu'elle a liquidée.
 */
function liquidationTelleQuelle(liquidee, lesAppels, journal) {
  const { demande } = liquidee;
  const date = liquidee.carriere.dateLiquidation;
  return {
    taux: liquidee.pensions.taux, regimes: telQuel(liquidee.regimes),
    pensions: telQuel(liquidee.pensions.regimes), plafonds: telQuel(liquidee.pensions.plafonds),
    complements: telQuel(liquidee.complements.regimes),
    avantages_des_complements: telQuel(liquidee.complements.avantages),
    minimum_applique: liquidee.complements.minimumApplique,
    plancher: liquidee.complements.plancher,
    total: liquidee.total, hors_repartition: liquidee.horsRepartition,
    total_contributif: liquidee.totalContributif, mesures: telQuel(liquidee.mesures),
    avantages: telQuel(liquidee.avantages), lignes: telQuel(liquidee.releve.lignes()),
    donnees: telQuel(liquidee.donnees()), appels: lesAppels,
    fiabilite: liquidee.fiabilite, journal: journalTelQuel(journal),
    demande: {
      personne: demande.personne, date_effet: demande.dateEffet, evenement: demande.evenement,
      date_evenement: demande.dateEvenement, motif: demande.motif, nature: demande.nature,
      regimes: [...demande.regimes],
    },
    date_liquidation: [date.annee, date.mois], ouverte: liquidee.ouverture.ouverte,
  };
}

/**
 * Chaque départ liquidé (`liquider_les_departs` du Python), sur la carrière,
 * le contexte du moteur et ses neutralisations, et les départs que le test a
 * reçus — `[année, mois, régimes, motif]` —, ou ceux que le portage date :
 * chaque liquidation telle que `liquidation.liquider` la rend, et les appels
 * de `liquider` qu'elles ont coûtés ensemble.
 */
ENTREES_DE_LA_FACADE["departs.liquider_les_departs"] = (moteur, carriere, neutralisations,
  nature, liste) => {
  const avant = appels();
  const lesDeparts = liste === null ? null : liste.map(([annee, mois, regimes, motif]) =>
    new departs.Depart(new DateMois(annee, mois), new Set(regimes), motif));
  const liquidations = departs.liquiderLesDeparts(moteur, carriere,
    new ContexteDeLiquidation(moteur, neutralisations), nature, lesDeparts);
  return {
    liquidations: liquidations.map((liquidee) => liquidationTelleQuelle(liquidee, 0, null)),
    appels: appels() - avant,
  };
};

// La majoration exceptionnelle des petites pensions, par la façade : un bloc à
// part (action 161).

/**
 * La majoration exceptionnelle des petites pensions (`majorer_les_petites_pensions`
 * du Python), sur des pensions que le test a datées — `[pension, année de
 * liquidation, date d'effet AAAA-MM-JJ, montant]` —, ses régimes servis, ses
 * petites pensions et la règle de chaque régime du simulateur
 * (`PensionServie`) : les régimes, chacun avec sa majoration, et le calcul de
 * la caisse, sans ce que le Python dérive (`a_l_echeance`, `aujourd_hui`).
 */
ENTREES_DE_LA_FACADE["revalorisation.majorer_les_petites_pensions"] = (simulateur,
  petites, datees, regimes, aLEffet, mensuel2019, fin) => {
  const servis = regimes.map((regime) => ({ ...regime }));
  const majorations = revalorisation.majorerLesPetitesPensions(
    simulateur.scenarioActuel, { petites_pensions: petites, avantages_appliques: [] }, datees,
    servis, new revalorisation.PensionServie(simulateur), new Map(aLEffet), mensuel2019, fin);
  return {
    regimes: servis.map(({ aujourd_hui: _derive, ...regime }) => telQuel(regime)),
    majorations: majorations.map(({ a_l_echeance: _derive, ...majoration }) => telQuel(
      majoration)),
  };
};

// Le versement unique des petites pensions, par la façade (action 161, étape 9h).

/**
 * Le versement unique des petites pensions (`verser_en_capital` du Python)
 * sur des pensions que le test a posées : la fiabilité qu'il rend, et les
 * pensions telles qu'il les laisse, chacune remplacée ou non par un capital.
 */
ENTREES_DE_LA_FACADE["completer.verser_en_capital"] = (moteur, carriere, pensions,
  avantages, pointsAcquis, nature, premiereRetraite) => {
  const laissees = pensions.map((pension) => ({ ...pension }));
  const fiabilite = completer.verserEnCapital(moteur, carriere, laissees, avantages,
    new Map(Object.entries(pointsAcquis)), nature, premiereRetraite);
  return { fiabilite: fiabilite ?? null, pensions: laissees.map(telQuel) };
};

// La règle de chaque régime, par la façade (action 161, étape 9h).

/**
 * Le coefficient nominal d'une pension de régime (`PensionServie.coefficient`
 * du Python), de `depart` à `jusqua` (AAAA-MM-JJ), sous la règle de chaque
 * régime du simulateur : la pension n'y passe que par son régime et son type
 * de calcul.
 */
ENTREES_DE_LA_FACADE["pension_servie.coefficient"] = (simulateur, pension,
  anneeLiquidation, depart, jusqua, mensuel2019) => telQuel(
  new revalorisation.PensionServie(simulateur).coefficient(
    pension, anneeLiquidation, depart, jusqua, mensuel2019));

// Les étapes de la liquidation, chacune seule, par la façade : un bloc à part
// (action 161).

/**
 * L'étape au bout d'une chaîne (`etape_de_la_liquidation_des_donnees` de
 * `pont.py`) : le relevé de la carrière, sous ses drapeaux, puis chaque
 * étape de `etapes`, `[nom, options]` — `ouvrir`, ses régimes ; `liquider`,
 * les neutralisations de son contexte (`null` sans contexte), ses régimes et
 * `nationale` ; `completer`, les neutralisations de son contexte —, chacune
 * sur ce que la précédente a écrit. Ce que la dernière écrit revient par ce
 * que les tests en lisent. Une étape que la chaîne ne connaît pas arrête la
 * demande.
 */
ENTREES_DE_LA_FACADE["droit.etapes"] = (moteur, carriere, avantages, gratuits, successions,
  etapes) => {
  const leReleve = releve.construire(moteur, carriere, {
    avantagesNonContributifs: avantages, pointsGratuits: gratuits,
    liquiderSuccessions: successions,
  });
  const contexte = ({ neutralisations }) => (neutralisations === null ? null
    : new ContexteDeLiquidation(moteur, neutralisations));
  const regimes = ({ regimes: codes }) => (codes === null ? null : new Set(codes));
  let ouverture = null;
  let pensions = null;
  let rendu = null;
  for (const [etape, options] of etapes) {
    let ecrite;
    if (etape === "ouvrir") {
      ecrite = ouverture = ouvrir.ouvrir(moteur, leReleve, regimes(options));
      rendu = {
        requis: ouverture.requis, age: ouverture.age, motif: ouverture.motif,
        trimestres_cotises: ouverture.trimestresCotises,
      };
    } else if (etape === "liquider") {
      ecrite = pensions = liquider.liquiderChaqueRegime(moteur, leReleve, ouverture,
        contexte(options), regimes(options), options.nationale);
      rendu = { regimes: telQuel(pensions.regimes), taux: pensions.taux };
    } else if (etape === "completer") {
      ecrite = completer.completer(moteur, leReleve, ouverture, pensions, contexte(options));
      rendu = { regimes: telQuel(ecrite.regimes), total: ecrite.total };
    } else {
      throw new TypeError(`étape de la liquidation que la façade ne sert pas : ${etape}`);
    }
    rendu = { etape, ...rendu, donnees: telQuel(ecrite.donnees()) };
  }
  return rendu;
};

// L'échéancier, le journal et le pilote, par la façade : un bloc à part
// (action 161).

/**
 * Un échéancier parcouru, par ce que les tests en lisent : son journal
 * (`journalTelQuel`), et ce que le contrat décrit des contenus qui ne passent
 * pas, le scénario 1 au départ et aujourd'hui, et la réversion, tels quels, et
 * les appels de `liquider` que son parcours a coûtés depuis `avant`.
 */
function echeancierTelQuel(echeancier, avant) {
  return {
    journal: journalTelQuel(echeancier.journal),
    // Ce que le contrat de chaque entrée dont le contenu ne passe pas en
    // décrit (`Entree.donnees`), par son identifiant.
    decrites: Object.fromEntries([...echeancier.journal]
      .filter((entree) => CONTENUS_QUI_NE_PASSENT_PAS.has(entree.sorte))
      .map((entree) => [entree.id, telQuel(entree.donnees().contenu.donnee)])),
    au_depart: telQuel(echeancier.auDepart),
    aujourd_hui: telQuel(echeancier.aujourdhui),
    // La réversion qu'il liquide au décès de l'assuré, ses champs sous les
    // noms du Python, ou `null`.
    reversion: telQuel(echeancier.reversion), appels: appels() - avant,
  };
}

/** L'échéancier de la carrière, parcouru jusqu'à l'échéance `echeance`, ou sans elle. */
ENTREES_DE_LA_FACADE["echeancier.parcourir"] = (simulateur, carriere, echeance) => {
  const avant = appels();
  const echeancier = new Echeancier(simulateur);
  echeancier.parcourir(carriere, echeance);
  return echeancierTelQuel(echeancier, avant);
};

/** L'échéancier du simulateur (`Simulateur.echeancier`), qui date lui-même l'échéance. */
ENTREES_DE_LA_FACADE["simulateur.echeancier"] = (simulateur, carriere) => {
  const avant = appels();
  return echeancierTelQuel(simulateur.echeancier(carriere), avant);
};

/** Le départ que la carrière déclare, ou `null`. */
ENTREES_DE_LA_FACADE["echeancier.depart_de"] = (carriere) => telQuel(departDe(carriere));

/** Ce que chaque sorte d'événement appelle, tel que le paquet le tient. */
ENTREES_DE_LA_FACADE["echeancier.sortes"] = (simulateur) => telQuel(
  new Echeancier(simulateur).sortes);

/**
 * Le journal des entrées `entrees` — ce qui date chacune, sous les noms du
 * Python, sans son contenu —, inscrites dans l'ordre, et, sur lui,
 * l'opération : `inscrire`, rien de plus ; `servi`, `[debut, fin, sorte]`,
 * et `etat_au`, `[date]`, les rangs des entrées qu'elles rendent. Une
 * inscription que le journal refuse est un refus.
 */
ENTREES_DE_LA_FACADE["journal.operer"] = (entrees, operation, valeurs) => {
  const journal = new Journal();
  const rangs = new Map();
  entrees.forEach(({ inscrite_le: inscriteLe, ...entree }, rang) => {
    rangs.set(journal.inscrire(new Entree({ ...entree, inscriteLe, contenu: null })), rang);
  });
  if (operation === "inscrire") return null;
  if (operation === "servi") return journal.servi(...valeurs).map((e) => rangs.get(e));
  if (operation === "etat_au") return journal.etatAu(...valeurs).map((e) => rangs.get(e));
  throw new TypeError(`opération du journal que la façade ne sert pas : ${operation}`);
};

/**
 * L'âge de départ d'un cas type (`pilote.age_de_depart` du Python), `{regle,
 * options, parcours, entree, attente}` (`CasType.pour_le_portage`), sous la
 * variante, la part des primes projetée par `primes` (`ageDuCas`) ; et les
 * appels de `liquider` qu'il a coûtés.
 */
ENTREES_DE_LA_FACADE["pilote.age_de_depart"] = (simulateur, cas, variante, primes) => {
  const avant = appels();
  const { age } = ageDuCas(simulateur, cas, primes, variante);
  return { age, appels: appels() - avant };
};

// -- la fin de la façade des tests ----------------------------------------------

/** La réponse à une demande, qui porte une seule des `LECTURES`. */
function repondre(demande) {
  const [lecture] = Object.keys(demande);
  if (Object.keys(demande).length !== 1 || !(lecture in LECTURES)) {
    throw new Error(`demande attendue : une seule de ${Object.keys(LECTURES).join(", ")}`);
  }
  return LECTURES[lecture](demande[lecture]);
}

if (process.argv.includes("--servir")) {
  contexte = new Contexte(sousLeReleve(sousLaGarde(paquetDuDepot())));
  for await (const ligne of createInterface({ input: process.stdin, crlfDelay: Infinity })) {
    let sortie;
    try {
      sortie = { reponse: repondre(JSON.parse(ligne).demande) };
    } catch (erreur) {
      sortie = { erreur: String(erreur?.stack ?? erreur) };
    }
    process.stdout.write(`${JSON.stringify(sortie)}\n`);
  }
} else {
  const { paquet, demande } = JSON.parse(readFileSync(0, "utf8"));
  contexte = new Contexte(sousLeReleve(sousLaGarde(paquet ?? paquetDuDepot())));
  process.stdout.write(JSON.stringify(repondre(demande)));
}
