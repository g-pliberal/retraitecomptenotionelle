/**
 * Liquider : `liquider(demande, état, contexte)` (docs/architecture.md, § 7.3).
 *
 * Une FONCTION
 * PURE, qui ne lit rien d'autre que ses trois entrées — la demande, l'état (la
 * chronologie par sa vue, la carrière, et le journal de l'échéancier), le
 * contexte (l'univers, dont le moteur du scénario 1 tient les tables, et ce
 * qu'une couche d'un seul calcul neutralise). Elle fait l'acquisition, ouvre
 * le droit, liquide chaque régime, mesure par des liquidations d'essai ce
 * qu'apportent les trimestres des enfants, l'AVPF et les points gratuits, puis
 * complète tous régimes. L'ASPA vient après, de l'étape « foyer et net ». Ce
 * qu'elle rend, `Liquidation`, suit le contrat C.6. Chaque appel est compté.
 */

import { formatFixe } from "../format.js";
import { Fiabilite } from "../serie.js";
import { dateDEffet, partsCommencees } from "./commun.js";
import { FICHES, agesDesEnfants, completer } from "./completer.js";
import { GENERALE } from "./etranger.js";
import { liquiderChaqueRegime } from "./liquider.js";
import { ouvrir } from "./ouvrir.js";
import { construire } from "./releve.js";
import { REGIMES_FERMES_AU_DROIT_COMMUN } from "./coordonner.js";

import { DateMois } from "../calendrier.js";
import { AnneeCarriere } from "../carriere.js";

/** Le régime de base que les reconstituées ramènent aux salaires de la fin du régime. */
const REGIME_GENERAL = "regime_general";

/** La version du contrat C.6. */
export const SCHEMA_VERSION = 1;

/**
 * Ce que dit, régime par régime, la ligne des points attribués sans cotisation
 * à la création d'une complémentaire : son libellé, les années qui les ouvrent
 * et le texte. Les points d'INTÉGRATION des sages-femmes à la CARCDSF en sont.
 */
const POINTS_GRATUITS = {
  msa_rco: ["Points gratuits de la complémentaire agricole", "de chef d'exploitation", ""],
  carcdsf_complementaire: [
    "Points d'intégration des sages-femmes à la complémentaire de la CARCDSF",
    "libérales des sages-femmes", " (décret n° 2008-1423, article 3)"],
  cnbf_complementaire: ["Points gratuits des avocats à la création de leur complémentaire",
    "de barreau", " (règlement annexé au décret n° 79-316, articles 15 et 16)"],
};

/** Ce que chaque dispositif s'appelle dans la cascade des avantages. */
const LIBELLE_MAJORATION = {
  mda: "Majoration de durée d'assurance",
  bonifications: "Bonification pour enfants",
  enfants_sncf: "Majoration de durée d'assurance de la SNCF",
  enfants_ratp: "Trimestres pour enfants de la RATP",
  enfants_ieg: "Trimestres pour enfants des IEG",
  enfants_crpcen: "Trimestres pour enfants de la CRPCEN",
  enfants_comedie_francaise: "Trimestres pour enfants de la Comédie-Française",
  enfants_banque_de_france: "Trimestres pour enfants de la Banque de France",
  enfants_cci_paris: "Bonification pour enfants de la CCI de Paris",
  enfants_mayotte: "Majoration de durée d'assurance de Mayotte",
};

/**
 * Le libellé des trimestres d'enfants : celui du dispositif, ou des deux quand
 * les enfants relèvent de deux régimes. Voir `_libelle_majoration` du Python.
 */
function libelleMajoration(dispositifs) {
  const libelles = dispositifs.map((d) => LIBELLE_MAJORATION[d]);
  return [libelles[0], ...libelles.slice(1).map((l) => l[0].toLowerCase() + l.slice(1))]
    .join(" et ");
}

/** « au titre du régime « X » », ou des régimes quand il y en a plusieurs. */
function auTitreDesRegimes(regimes) {
  const noms = regimes.map((regime) => `« ${regime} »`);
  if (noms.length === 1) {
    return `au titre du régime ${noms[0]}`;
  }
  return `au titre des régimes ${noms.slice(0, -1).join(", ")} et ${noms[noms.length - 1]}`;
}

/** Ce que chaque mesure de la cascade neutralise de plus que la précédente. */
export const NEUTRALISATION_MESUREE = {
  majoration_duree_assurance: "avantages_non_contributifs",
  avpf: "avpf",
  points_gratuits_rco: "points_gratuits",
};

/** La demande (contrat C.6, `demande`). */
export class Demande {
  constructor({ personne, dateEffet, evenement = "depart", dateEvenement = null,
    motif = "vieillesse", nature = "definitive", regimes = [] }) {
    this.personne = personne;
    this.dateEffet = dateEffet;
    this.evenement = evenement;
    this.dateEvenement = dateEvenement;
    this.motif = motif;
    this.nature = nature;
    this.regimes = regimes;
  }

  /** La demande, telle que le contrat C.6 la décrit. */
  donnees() {
    const donnee = {
      personne: this.personne, date_effet: this.dateEffet,
      evenement: { sorte: this.evenement, date: this.dateEvenement ?? this.dateEffet },
      motif: this.motif, nature: this.nature,
    };
    if (this.regimes.length > 0) {
      donnee.regimes = [...this.regimes];
    }
    return donnee;
  }
}

/** La demande qu'un départ en retraite appelle, à la date d'effet de la carrière. */
export function demandeDeDepart(carriere, nature = "definitive") {
  const date = dateDEffet(carriere);
  return new Demande({ personne: carriere.personne, dateEffet: date, dateEvenement: date,
    nature });
}

/**
 * L'état que la liquidation lit : la carrière, le journal de l'échéancier, et
 * les pensions que les départs précédents servent déjà, menées jusqu'à la date
 * d'effet (`{regime, montant, au_plafond, minimum}`, `droit/departs.js`) : le minimum
 * contributif s'écrête sur elles aussi (L. 173-2, R. 173-7), et, avant 2004, la limite
 * du cumul des minimums compte celles qui y sont portées. Après une retraite
 * progressive (`droit/progressive.js`), `initiales` porte la pension
 * provisoire de chacun de ses régimes de base, menée jusqu'à la date d'effet
 * (`[[régime, montant], …]`) : la pension complète ne descend pas sous elle,
 * et la vaut quand `recalcul` est faux.
 */
export class Etat {
  constructor(carriere, journal = null, servies = [], initiales = [], recalcul = true,
    recues = []) {
    this.carriere = carriere;
    this.journal = journal;
    this.servies = servies;
    this.initiales = initiales;
    this.recalcul = recalcul;
    // Ce que l'assuré recevait jusque-là, départ par départ (`minimumIeg.desLiquidations`).
    this.recues = recues;
  }

  /** Ce que les pensions déjà servies valent, par an, à la date d'effet. */
  get totalServi() {
    return this.servies.reduce((somme, servie) => somme + servie.montant, 0.0);
  }

  /** Ce que l'écrêtement du minimum contributif en compte (`departs.js`). */
  get serviAuPlafond() {
    return this.servies.reduce((somme, servie) => somme
      + (servie.au_plafond ?? servie.montant), 0.0);
  }

  /** Le même état, sur une autre carrière. */
  avecCarriere(carriere) {
    return new Etat(carriere, this.journal, this.servies, this.initiales, this.recalcul,
      this.recues);
  }
}

/**
 * Le contexte d'une liquidation : l'univers, la date d'observation,
 * l'hypothèse, et ce qu'une couche d'un seul calcul neutralise — la liste
 * `neutralisations` du vocabulaire, que le paquet porte. `periodes_assimilees`
 * n'y fait rien : elles se retirent avant, de la carrière que la liquidation lit
 * (`carriereFigee`, `scenario-notionnel.js`).
 */
export class Contexte {
  constructor(univers, neutralisations = [], observation = null, hypothese = null) {
    this.univers = univers;
    this.neutralisations = new Set(neutralisations);
    this.observation = observation;
    this.hypothese = hypothese;
    const connues = new Set(univers.macro.paquet.neutralisations ?? []);
    const inconnues = [...this.neutralisations].filter((nom) => !connues.has(nom));
    if (inconnues.length > 0) {
      throw new Error(`neutralisations inconnues du vocabulaire : ${inconnues.sort().join(", ")}`);
    }
  }

  neutralise(nom) {
    return this.neutralisations.has(nom);
  }

  /** Le même contexte, qui neutralise aussi `noms` : celui d'une liquidation d'essai. */
  neutralisant(...noms) {
    return new Contexte(this.univers, [...this.neutralisations, ...noms], this.observation,
      this.hypothese);
  }

  donnees() {
    return {
      univers: "droit_reel", observation: this.observation, hypothese: this.hypothese,
      neutralisations: [...this.neutralisations].sort(),
    };
  }
}

/** Ce que `liquider` rend (contrat C.6). */
export class Liquidation {
  constructor({ demande, contexte, releve, ouverture, pensions, complements, mesures,
    avantages, total, horsRepartition, totalContributif, fiabilite }) {
    this.demande = demande;
    this.contexte = contexte;
    this.releve = releve;
    this.ouverture = ouverture;
    this.pensions = pensions;
    this.complements = complements;
    this.mesures = mesures;
    this.avantages = avantages;
    this.total = total;
    this.horsRepartition = horsRepartition;
    this.totalContributif = totalContributif;
    this.fiabilite = fiabilite;
  }

  get carriere() {
    return this.releve.carriere;
  }

  /** Les pensions de régime, complétées. */
  get regimes() {
    return this.complements.regimes;
  }

  /**
   * Ses composantes : la pension de chaque régime, puis la majoration pour
   * enfants, dont l'identifiant porte la date d'un départ qui ne liquide
   * qu'une part des régimes.
   */
  composantes() {
    const moteur = this.contexte.univers;
    const isoler = moteur.parametres.isoler_capitalisation;
    const debut = this.demande.dateEffet;
    const majoration = this.demande.regimes.length === 0
      ? "majoration_enfants" : `majoration_enfants_${debut}`;
    const composantes = this.regimes.map((p) => ({
      id: `pension_${p.regime}`, beneficiaire: this.demande.personne,
      montant: { annuel: p.montant, monnaie: "EUR" }, debut, regime: p.regime,
      detail: p.detail,
      hors_repartition: Boolean(isoler && moteur.catalogue.obtenir(p.regime).hors_repartition),
    }));
    for (const avantage of this.complements.avantages) {
      if (avantage.code === "majoration_enfants") {
        composantes.push({
          id: majoration, fiche: FICHES[avantage.code],
          beneficiaire: this.demande.personne,
          montant: { annuel: avantage.montant, monnaie: "EUR" }, debut,
          detail: avantage.detail,
        });
      }
    }
    return composantes;
  }

  /** La liquidation, telle que le contrat C.6 la décrit. */
  donnees() {
    return {
      schema_version: SCHEMA_VERSION,
      demande: this.demande.donnees(),
      contexte: this.contexte.donnees(),
      composantes: this.composantes(),
      lignes_consommees: this.releve.lignes().map((ligne) => ligne.id),
      origine: "calculee",
      mesures: this.mesures.map((m) => ({
        code: m.code, neutralisation: m.neutralisation, montant: m.montant,
      })),
    };
  }
}

/**
 * Les pensions de ces `regimes`, liquidées à la date de la carrière, sont-elles
 * servies « au taux plein ou sans coefficient d'abattement » (code de la
 * sécurité sociale, D. 161-2-1-7, 1°, b) ? Chacune se compare à elle-même, la
 * décote et la surcote neutralisées : c'est la seule réponse qui vaille pour
 * tous, car chaque régime compte sa décote à sa façon — sur la durée de tous
 * les régimes, sur ses seules annuités, sur les services du militaire. Une
 * carrière courte la proratise encore, sans la minorer. Le maximum des pensions
 * non plus ne fait pas un taux plein : les deux se comparent avant lui, sans quoi
 * la pension de 1978, à 43,75 %, passait pour entière dès qu'il la ramenait.
 */
export function sansMinoration(moteur, carriere, regimes) {
  const releve = construire(moteur, carriere);
  const ouverture = ouvrir(moteur, releve, regimes);
  const contexte = new Contexte(moteur);
  const montants = (sous) => new Map(
    liquiderChaqueRegime(moteur, releve, ouverture, sous, regimes).regimes
      .map((p) => [p.regime, p.montant + (p.ecretement_du_maximum ?? 0.0)]));
  const servis = montants(contexte);
  return [...montants(contexte.neutralisant("decote_surcote"))].every(
    ([code, entier]) => (servis.get(code) ?? 0.0) > entier - 0.005);
}

let nombreDAppels = 0;

/** Combien de liquidations ont été calculées : le budget de calcul les compte. */
export function appels() {
  return nombreDAppels;
}

/** La liquidation de `demande`, dans `etat`, sous `contexte`. Voir le Python. */
export function liquider(demande, etat, contexte) {
  nombreDAppels += 1;
  const moteur = contexte.univers;
  const avantagesNonContributifs = !contexte.neutralise("avantages_non_contributifs");
  const avpf = !contexte.neutralise("avpf");
  const avecPointsGratuits = !contexte.neutralise("points_gratuits");
  const releve = construire(moteur, etat.carriere, {
    avantagesNonContributifs, pointsGratuits: avecPointsGratuits,
    liquiderSuccessions: !contexte.neutralise("successions"),
  });
  const carriere = releve.carriere;
  // Les régimes que la demande vise, quand ils ne liquident pas tous au même
  // départ : les autres attendent le leur (`droit/departs.js`).
  const cible = demande.regimes.length > 0 ? new Set(demande.regimes) : null;
  const majorationEnfants = releve.durees.enfants;
  const gratuitsAttribues = releve.droits.gratuits;
  let fiabilite = Fiabilite.CERTIFIEE;
  if (majorationEnfants !== null) {
    fiabilite = Math.min(fiabilite, majorationEnfants.fiabilite);
  }

  const ouverture = ouvrir(moteur, releve, cible);
  const provisoire = demande.nature === "provisoire";
  const liquidees = liquiderChaqueRegime(
    moteur, releve, ouverture, contexte, cible, false, provisoire, etat.servies);
  // LA PENSION NATIONALE, quand un accord la compare à la pension proratisée :
  // la même liquidation, sans les trimestres des périodes qu'il compare.
  // « Compléter tous régimes » sert la plus élevée des deux, chacune portée à
  // son minimum. Voir le Python.
  const etranger = releve.durees.etranger;
  const nationales = etranger !== null && etranger.compare(GENERALE)
    ? liquiderChaqueRegime(moteur, releve, ouverture, contexte, cible, true, provisoire,
      etat.servies) : null;
  const pensions = liquidees.regimes;

  const total = pensions.reduce((somme, p) => somme + p.montant, 0.0);
  // LA PART DU RÉGIME FERMÉ : ce que la chambre de Paris garantit, au-delà
  // du droit commun rétabli, sur les années de son régime spécial. Elle est
  // contributive : la cascade des avantages la compte des deux côtés.
  const ferme = avecLaPrestationTransitoire(moteur, prestationDuRegimeFerme(moteur, demande,
    etat.carriere, carriere, ouverture, cible, contexte), pensions,
  () => liquiderChaqueRegime(moteur, releve, ouverture, contexte.neutralisant("decote_surcote"),
    cible, false, provisoire, etat.servies).regimes, etat.carriere, carriere);
  const partDuFerme = ferme === null ? 0.0 : ferme.montant;

  // CE QUI N'EST PAS DE LA RÉPARTITION EST SERVI À PART. Le RAFP et les
  // anciennes assurances sociales sont des régimes PROVISIONNÉS : leur rente
  // sort d'un placement, pas de la cotisation des actifs. Une réforme qui
  // remplace la répartition par des comptes notionnels ne les atteint pas, et
  // les scénarios notionnels les isolent déjà. Les laisser dans le total du
  // scénario 1 revenait à comparer un total qui les contient à quatre totaux
  // qui ne les contiennent pas.
  //
  // Le calcul lui-même n'est pas touché : l'écrêtement du minimum contributif
  // et l'ASPA continuent de regarder TOUTES les pensions, comme le fait le
  // droit. Seul le total rendu est celui de la répartition.
  const horsRepartition = moteur.parametres.isoler_capitalisation
    ? pensions.reduce(
      (somme, p) => somme + (moteur.catalogue.obtenir(p.regime).hors_repartition
        ? p.montant : 0.0), 0.0)
    : 0.0;

  let totalContributif = total + partDuFerme - horsRepartition;
  const avantages = [];

  // Avantages non contributifs du droit positif, DANS L'ORDRE OÙ LE DROIT
  // LES APPLIQUE, et l'ordre commande le résultat : les points gratuits de la
  // RCO et l'AVPF d'abord, qui déplacent le compte de points et le salaire
  // annuel moyen ; la majoration de durée d'assurance ensuite, qui change la
  // décote et la proratisation ; puis le minimum
  // contributif, qui porte la pension de base à son plancher ; puis seulement
  // la majoration pour enfants, qui se calcule SUR CE plancher ; l'ASPA
  // enfin, qui est différentielle et complète tout le reste.

  if (avantagesNonContributifs && majorationEnfants !== null) {
    // Effet des trimestres accordés au titre des enfants : la même carrière
    // sans eux, tout le reste égal.
    const sansMda = liquider(demande, etat.avecCarriere(carriere),
      contexte.neutralisant("avantages_non_contributifs"));
    // Les deux termes doivent porter sur le même périmètre : celui d'en
    // face est déjà net de la capitalisation.
    const effet = (total + partDuFerme - horsRepartition) - sansMda.totalContributif;
    // Ces trimestres sont déjà incorporés aux pensions de régime : la base
    // contributive de la cascade est celle d'AVANT.
    totalContributif = sansMda.totalContributif;
    if (Math.abs(effet) > 1e-9) {
      avantages.push({
        code: "majoration_duree_assurance",
        libelle: libelleMajoration(majorationEnfants.dispositifs),
        montant: effet,
        detail: `${majorationEnfants.trimestres} trimestres pour `
          + `${carriere.nombre_enfants} enfant`
          + `${carriere.nombre_enfants > 1 ? "s" : ""}, `
          + auTitreDesRegimes(majorationEnfants.regimes),
      });
    }
  }

  if (avantagesNonContributifs && avpf
      && carriere.lignes.some((ligne) => ligne.revenu_avpf > 0)) {
    // Effet de l'AVPF, mesuré comme celui de la MDA : la même carrière sans
    // le salaire forfaitaire porté au compte. Il joue en amont de tout le
    // reste, et peut jouer dans les deux sens — il relève une carrière longue
    // à bas salaire, il abaisse la moyenne d'une carrière courte et bien
    // payée, où les années au SMIC s'ajoutent aux années retenues.
    const sansAvpf = liquider(demande, etat.avecCarriere(carriere),
      contexte.neutralisant("avantages_non_contributifs", "avpf"));
    const effetAvpf = totalContributif - sansAvpf.totalContributif;
    totalContributif = sansAvpf.totalContributif;
    if (Math.abs(effetAvpf) > 1e-9) {
      avantages.unshift({
        code: "avpf",
        libelle: "Assurance vieillesse des parents au foyer",
        montant: effetAvpf,
        detail: "salaire forfaitaire au SMIC porté au compte",
      });
    }
  }

  if (avantagesNonContributifs && avecPointsGratuits && gratuitsAttribues.size > 0) {
    // Effet des POINTS GRATUITS de la RCO agricole et de la complémentaire des
    // avocats, et des points d'intégration de la CARCDSF, mesuré comme celui de
    // l'AVPF : la même carrière sans eux, la MDA et l'AVPF déjà retirées. Si
    // retirer la MDA les a fait tomber, leur effet est dans celui de la MDA,
    // qui les a ouverts, et ce recalcul n'en trouve plus rien.
    const sansGratuits = liquider(demande, etat.avecCarriere(carriere), contexte.neutralisant(
      "avantages_non_contributifs", "avpf", "points_gratuits"));
    const effetGratuits = totalContributif - sansGratuits.totalContributif;
    totalContributif = sansGratuits.totalContributif;
    if (Math.abs(effetGratuits) > 1e-9) {
      const attribues = [...gratuitsAttribues].map(([regime, [points, avant]]) => {
        const [libelle, annees, texte] = POINTS_GRATUITS[regime] ?? POINTS_GRATUITS.msa_rco;
        return [libelle, `${formatFixe(points, 2, true)} points pour les années ${annees} `
          + `d'avant ${avant}${texte}`];
      });
      avantages.unshift({
        code: "points_gratuits_rco",
        libelle: attribues.length === 1 ? attribues[0][0] : "Points gratuits des complémentaires",
        montant: effetGratuits,
        detail: attribues.map(([, detail]) => detail).join(" ; "),
      });
    }
  }

  // La première pension de base qu'un départ précédent sert déjà : le versement
  // forfaitaire unique ne reste, depuis 2016, qu'à qui a pris sa première
  // retraite avant (fiche versement_forfaitaire_unique).
  const premieres = etat.servies
    .filter((servie) => servie.date_effet !== undefined && servie.date_effet !== null
      && ["base", "integre"].includes(moteur.catalogue.obtenir(servie.regime).etage))
    .map((servie) => servie.date_effet).sort();
  const complements = completer(moteur, releve, ouverture, liquidees, contexte,
    etat.totalServi, etat.initiales, etat.recalcul, nationales, demande.nature,
    premieres.length > 0 ? premieres[0] : null, etat.serviAuPlafond, etat.servies,
    etat.recues);
  // La pension provisoire que la pension complète garde est un droit acquis
  // par cotisation : elle entre au total contributif, comme la pension.
  totalContributif += complements.plancher;
  if (ferme !== null) {
    complements.regimes.push(ferme);
    complements.total += ferme.montant;
  }
  const mesures = [];
  for (const code of Object.keys(NEUTRALISATION_MESUREE)) {
    for (const avantage of avantages) {
      if (avantage.code === code) {
        mesures.push({ code, neutralisation: NEUTRALISATION_MESUREE[code],
          montant: avantage.montant });
      }
    }
  }
  return new Liquidation({
    demande, contexte, releve, ouverture, pensions: liquidees, complements, mesures,
    avantages: [...avantages, ...complements.avantages],
    total: complements.total,
    horsRepartition,
    totalContributif,
    fiabilite: Math.min(fiabilite, ouverture.fiabilite, liquidees.fiabilite,
      complements.fiabilite),
  });
}

/**
 * LA PRESTATION COMPLÉMENTAIRE D'UN RÉGIME FERMÉ AU DROIT COMMUN, servie à
 * l'agent qui n'avait pas liquidé quand le régime a pris fin : la chambre de
 * commerce et d'industrie de Paris « pourvoit […] aux couvertures
 * complémentaires nécessaires » (loi n° 2005-882, article 70, IV), « une
 * obligation de compensation intégrale des droits antérieurement détenus »
 * (Conseil d'État, 3 octobre 2008, n° 289896). Son dispositif
 * d'accompagnement (rédaction du 30 janvier 2017, copie non officielle),
 * article 9, A : le « maintien de droits de référence » est la pension du
 * RSAV au 31 décembre 2005 — l'ancienneté, le salaire des cinq meilleures
 * années et le point connus ce jour-là — moins les prestations reconstituées
 * au régime général et à l'Arrco pour les mêmes années, « à taux plein »,
 * « sans tenir compte des majorations et abattements » ; C, versée au départ
 * à taux plein, ou, à l'agent d'au moins soixante ans qui ne l'a pas, « sans
 * abattement dès qu'il cesse son activité ». Les deux termes sont deux
 * liquidations fictives au 1er janvier de la fin du régime, des seules années
 * du régime, l'une les gardant à lui (`au_regime_ferme`), l'autre les
 * rétablissant ; la première, ramenée aux salaires de la dernière année du
 * régime, où la valeur du point est « celle […] connu[e] au 31/12/2005 ». Approché (fiche `cci_paris_transfert_2006`) : la prestation
 * n'est pas revalorisée du 31 décembre 2005 au départ comme le salaire moyen
 * (article 9, B), la garantie de l'annexe II (D) et les départs anticipés
 * (article 11) ne sont pas servis ; la prestation transitoire (article 10)
 * s'y ajoute à part (`avecLaPrestationTransitoire`), ni
 * la bonification pour enfants. Nulle quand il n'y a rien à servir.
 */
export function prestationDuRegimeFerme(moteur, demande, saisie, carriere, ouverture, cible,
  contexte) {
  if (demande.nature === "fictive" || !ouverture.ouverte
      || (cible !== null && !cible.has("regime_general"))) {
    return null;
  }
  for (const code of REGIMES_FERMES_AU_DROIT_COMMUN.keys()) {
    const extinction = moteur.catalogue.obtenir(code).extinction;
    if (extinction === null || carriere.anneeLiquidation < extinction) {
      continue;
    }
    const lignes = saisie.lignes.filter((ligne) => ligne.cotise && ligne.annee < extinction
      && moteur.affiliations.regimes(ligne.affiliation, ligne.annee,
        moteur.affiliations.dateEntree(saisie, ligne.affiliation, ligne.annee)).includes(code));
    // « chaque agent en activité le 01/01/2006 » (article 9) : à la chambre la
    // dernière année du régime, et nulle part ailleurs depuis, avant le départ.
    const derniere = lignes.find((ligne) => ligne.annee === extinction - 1);
    if (derniere === undefined || saisie.lignes.some((ligne) => ligne.cotise
        && ligne.annee >= extinction && ligne.annee <= carriere.anneeLiquidation
        && ligne.affiliation !== derniere.affiliation)) {
      continue;
    }
    const fin = new DateMois(extinction, 1);
    const maintenue = saisie.avecLignes(lignes.map((ligne) => new AnneeCarriere({
      ...ligne, revenu_retabli: 0.0, au_regime_ferme: true,
    }))).liquideeAu(fin);
    const { regime, droitCommun } = lesDeuxLiquidationsDuRegimeFerme(moteur, contexte,
      maintenue, () => ({
        regime: liquider(demandeDeDepart(maintenue, "fictive"), new Etat(maintenue),
          contexte.neutralisant("decote_surcote")),
        droitCommun: (() => {
          const reconstituee = saisie.avecLignes(lignes.map((ligne) => new AnneeCarriere({
            ...ligne, revenu_retabli: 0.0,
          }))).liquideeAu(fin);
          return liquider(demandeDeDepart(reconstituee, "fictive"), new Etat(reconstituee),
            contexte.neutralisant("decote_surcote", "avantages_non_contributifs"));
        })(),
      }));
    const pension = regime.regimes.find((p) => p.regime === code);
    if (pension === undefined) {
      continue;
    }
    // « La valeur du point de retraite est celle du point CCIP connu au
    // 31/12/2005 » : la pension liquidée au 1er janvier revalorise les
    // salaires de l'année qui commence ; ramenée aux euros de la fin du régime.
    const auDernierJour = moteur.macro.coefficientRevalorisationSalaires(
      extinction - 1, extinction);
    const auRegime = (regime.total
      + majorationProjetee(moteur, carriere, maintenue, regime, code)) / auDernierJour;
    // Les reconstituées, « sur la base de la valeur et du nombre de points
    // acquis au 31 décembre 2005 » : le régime général ramené de même ; les
    // points, à la valeur du 1er janvier, qui est encore celle de 2005.
    const reconstituees = droitCommun.regimes.reduce((somme, p) => somme
      + (p.regime === REGIME_GENERAL ? p.montant / auDernierJour : p.montant), 0.0);
    const maintien = auRegime - reconstituees;
    if (!(maintien > 0.0)) {
      continue;
    }
    return {
      regime: code, montant: maintien, type_calcul: pension.type_calcul,
      fiabilite: Fiabilite.ESTIMEE,
      detail: `prestation complémentaire de la chambre (dispositif, article 9) : `
        + `pension du régime au 31 décembre ${extinction - 1}, ${pension.detail}, `
        + `÷ ${formatFixe(auDernierJour, 5, true)} aux salaires de ${extinction - 1}, `
        + `${formatFixe(auRegime, 2, true)} €, moins les prestations reconstituées `
        + `à taux plein, aux salaires de ${extinction - 1}, ${formatFixe(reconstituees, 2, true)} €`,
    };
  }
  return null;
}

/**
 * Ce que la pension du régime fermé garantit en plus pour les enfants qu'elle ne compte
 * pas encore à sa fin : « Les bonifications et majorations sont celles auxquelles peut
 * prétendre l'agent actif à sa date projetée de départ à la retraite à taux plein sur la
 * base de ses seuls enfants nés avant le 1er janvier 2006 » (dispositif, article 9, A).
 * Cette date est lue au départ ; un enfant né depuis la fin du régime n'a l'âge qu'après
 * `veille`, le dernier jour où l'un des autres l'atteint.
 */
function majorationProjetee(moteur, carriere, maintenue, regime, code) {
  const age = agesDesEnfants(moteur, maintenue).get(code)?.age_de_l_enfant ?? 0;
  const veille = `${maintenue.anneeLiquidation - 1 + age}-12-31`;
  const depart = dateDEffet(carriere);
  return partsCommencees(regime.avantages, depart < veille ? depart : veille)
    .reduce((somme, [, part]) => somme + part, 0.0);
}

/** Les deux liquidations fictives du régime fermé, déjà faites, par moteur. */
const LIQUIDATIONS_DU_REGIME_FERME = new WeakMap();

/**
 * Les deux liquidations fictives de `prestationDuRegimeFerme` ne dépendent
 * que des années du régime fermé, de la personne et des neutralisations : la
 * liquidation du départ et celles que la cascade refait pour mesurer ses
 * avantages les retrouvent ici au lieu de les recalculer, et le budget de
 * calcul (docs/architecture.md, § 7.8) n'en paie qu'une fois chacune.
 */
function lesDeuxLiquidationsDuRegimeFerme(moteur, contexte, maintenue, calculer) {
  let deja = LIQUIDATIONS_DU_REGIME_FERME.get(moteur);
  if (deja === undefined || deja.size > 64) {
    deja = new Map();
    LIQUIDATIONS_DU_REGIME_FERME.set(moteur, deja);
  }
  const cle = JSON.stringify([[...contexte.neutralisations].sort(), contexte.observation,
    contexte.hypothese, maintenue]);
  if (!deja.has(cle)) {
    deja.set(cle, calculer());
  }
  return deja.get(cle);
}

/**
 * LA PRESTATION TRANSITOIRE de la chambre de Paris : « la pension calculée
 * selon les règles du RSAV et versée au retraité de la CCIP qui ne bénéficie
 * pas du taux plein au régime général […] jusqu'à la date à laquelle le
 * bénéficiaire peut liquider sa retraite à taux plein au régime général » ;
 * alors, « la prestation de maintien de droits […] est recalculée par la CCIP,
 * de sorte que le total des pensions versées par la CNAV, l'ARRCO et l'AGIRC
 * au titre de la carrière CCIP, augmenté de la prestation de maintien de
 * droits, soit égal à la prestation transitoire » (dispositif, article 10).
 * L'agent ne liquide pas le droit commun décoté : il touche, en tout, ce que
 * le taux plein lui donnerait, s'il part dans les conditions de l'article
 * 11 (`auxConditionsDeLaPrestationTransitoire`). Le modèle, qui sert un montant par an, ajoute
 * à la prestation complémentaire ce que la décote du régime général et le
 * coefficient de l'Arrco retirent aux régimes de droit commun où ses années
 * ont été rétablies ; rien à l'agent au taux plein. Approché (fiche
 * `cci_paris_transfert_2006`) : le recalcul exact du maintien, la
 * revalorisation du régime général de 2005 au départ près, et les cotisations
 * que la chambre paie dès cinquante-cinq ans (A) ne sont pas portés.
 */
function avecLaPrestationTransitoire(moteur, ferme, pensions, sansDecote, saisie, carriere) {
  if (ferme === null || !auxConditionsDeLaPrestationTransitoire(moteur, ferme.regime, saisie,
    carriere)) {
    return ferme;
  }
  const anneeLiquidation = carriere.anneeLiquidation;
  const extinction = moteur.catalogue.obtenir(ferme.regime).extinction;
  const statut = REGIMES_FERMES_AU_DROIT_COMMUN.get(ferme.regime);
  const droitCommun = new Set([
    ...moteur.affiliations.regimes(statut, extinction - 1),
    ...moteur.affiliations.regimes(statut, anneeLiquidation),
  ]);
  const montant = (liste, code) => liste.reduce(
    (somme, p) => somme + (p.regime === code ? p.montant : 0.0), 0.0);
  const auTauxPlein = sansDecote();
  if (!(montant(auTauxPlein, REGIME_GENERAL) > montant(pensions, REGIME_GENERAL) + 0.005)) {
    return ferme;
  }
  let transitoire = 0.0;
  for (const code of droitCommun) {
    transitoire += montant(auTauxPlein, code) - montant(pensions, code);
  }
  if (!(transitoire > 0.0)) {
    return ferme;
  }
  return {
    ...ferme, montant: ferme.montant + transitoire,
    detail: `${ferme.detail} ; et la prestation transitoire (article 10), jusqu'au taux `
      + `plein : le droit commun sans décote ni coefficient, moins le droit commun servi, `
      + `${formatFixe(transitoire, 2, true)} €`,
  };
}

/** La fiche qui porte les conditions de la prestation transitoire. */
const FICHE_DU_TRANSFERT_CCI_PARIS = "cci_paris_transfert_2006";

/**
 * L'agent part-il « dans les conditions prévues ci-après » (dispositif,
 * article 2) ? Article 11, E, 1 : de 2006 à 2015, à soixante ans, avec vingt
 * ans d'ancienneté à la chambre (jusqu'en 2014 : la ligne de 2015 ne dit que
 * l'âge et les trimestres) et les trimestres tous régimes de l'année du
 * départ ; « 2016 : Conditions CNAV ». Approché (fiche
 * `cci_paris_transfert_2006`) : l'ancienneté est le nombre d'années de la
 * saisie à la chambre, sans les bonifications ni le service militaire que le
 * RSAV y compte ; les trimestres tous régimes, ceux de la carrière ; ne sont
 * pas portés le A (les conditions du RSAV réunies au 31 décembre 2005), les
 * départs anticipés (D), les parents d'enfant handicapé (B), les mères de
 * trois enfants (C) ni le E, 2, de 2016 à 2019.
 */
function auxConditionsDeLaPrestationTransitoire(moteur, code, saisie, carriere) {
  const effet = dateDEffet(carriere);
  if (effet === null) {
    return false;
  }
  const conditions = moteur.fichesDatees.versionAuxDates(FICHE_DU_TRANSFERT_CCI_PARIS,
    { "liquidation.date_effet": effet })?.parametres?.prestation_transitoire;
  if (conditions === undefined) {
    return false;
  }
  const annee = String(Number(effet.slice(0, 4)));
  const trimestres = conditions.trimestres_tous_regimes_par_annee_de_depart[annee];
  if (trimestres === undefined || (carriere.age_liquidation ?? 0.0) + 1e-9
      < conditions.age_minimum || carriere.trimestresActuels + 1e-9 < trimestres) {
    return false;
  }
  if (Number(annee) > conditions.anciennete_exigee_jusqu_en) {
    return true;
  }
  const extinction = moteur.catalogue.obtenir(code).extinction;
  const auRegime = (ligne) => moteur.affiliations.regimes(ligne.affiliation, ligne.annee,
    moteur.affiliations.dateEntree(saisie, ligne.affiliation, ligne.annee)).includes(code);
  const statuts = new Set(saisie.lignes.filter((ligne) => ligne.cotise && ligne.annee < extinction
    && auRegime(ligne)).map((ligne) => ligne.affiliation));
  const annees = new Set(saisie.lignes.filter((ligne) => ligne.cotise
    && ligne.annee <= carriere.anneeLiquidation
    && (ligne.annee < extinction ? auRegime(ligne) : statuts.has(ligne.affiliation)))
    .map((ligne) => ligne.annee));
  return annees.size + 1e-9 >= conditions.anciennete_a_la_chambre;
}
