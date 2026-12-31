/**
 * Le départ de chaque régime (docs/architecture.md, § 7.4).
 *
 * Le droit ne connaît pas de départ « tous régimes » : chaque régime
 * sert sa pension quand l'assuré la demande et remplit SES conditions (fiche
 * `liquidation_regime_par_regime`). Cette étape dit, pour une carrière et son
 * départ déclaré, QUAND chaque régime liquide : une UNITÉ est un régime de
 * base ou intégré, ou le groupe que la loi fait liquider ensemble ; chaque
 * complémentaire suit l'unité avec laquelle ses années sont routées, et le
 * RAFP n'ouvre qu'à l'âge légal (fiche `rafp_age_d_ouverture`). La présomption
 * `depart_de_chaque_regime` date la demande : au départ déclaré ; à
 * l'ouverture, pour l'unité qui n'ouvre pas encore ; à la sortie de l'armée,
 * pour la pension militaire. La personne peut DIRE la date où elle demande une
 * pension : une date plus tardive remplace la présumée, une plus précoce ne
 * l'avance pas, et `DemandeExaminee` dit pourquoi. Le départ reste UNIQUE
 * quand toutes les unités liquident au départ déclaré, et quand aucune n'y est
 * ouverte sans que rien soit demandé plus tard.
 *
 * `liquiderLesDeparts` liquide ensuite chaque départ, dans l'ordre des dates,
 * chacun sur la carrière arrêtée à sa date et voyant les pensions déjà
 * servies. Voir le Python.
 */

import { DateMois, premierMoisDepuis } from "../calendrier.js";
import { finDeLaLigne } from "../carriere.js";
import { PENSION_MILITAIRE } from "../pension-militaire.js";
import { FICHE_DE_L_AGE_LEGAL } from "../regimes.js";
import { menerAuMois } from "../revalorisation.js";
import {
  SANS_LEUR_BASE, ageLegalDeLAssure, auTrimestreCivil, derniereAnnee, ligneCotisee,
  periodeDeLiquidation, premierJour,
} from "./commun.js";
import { auPlafond } from "./completer.js";
import * as compter from "./compter.js";
import * as coordonner from "./coordonner.js";
import * as etranger from "./etranger.js";
import * as invalidite from "./invalidite.js";
import * as limiteAge from "./limite_age.js";
import * as liquidation from "./liquidation.js";
import * as minimumIeg from "./minimum_ieg.js";
import * as ouvrirLeDroit from "./ouvrir.js";
import * as lesProgressives from "./progressive.js";
import * as retrep from "./retrep.js";
import * as sncfRatp from "./sncf_ratp.js";

/** L'étage des régimes qui forment une unité. */
export const ETAGES_DES_UNITES = new Set(["base", "integre"]);

/** Le RAFP, que l'article 6 du décret n° 2004-569 n'ouvre qu'à l'âge légal. */
export const RAFP = "rafp";

/** Le régime général, que l'avantage temporaire du RETREP précède. */
const REGIME_GENERAL = "regime_general";

export { SANS_LEUR_BASE };

/** Ce qui date un départ, par rapport au départ déclaré. */
export const MOTIF_DEPART = "depart";
export const MOTIF_OUVERTURE = "ouverture";
export const MOTIF_SORTIE = "sortie";
/** Une date que la personne demande, plus tardive que la présumée. */
export const MOTIF_DEMANDE = "demande";
/** La pension de vieillesse qui remplace la pension d'invalidité. */
export const MOTIF_INVALIDITE = "invalidite";
/** La pension du fonctionnaire radié des cadres pour invalidité, à la radiation. */
export const MOTIF_RADIATION = "radiation";
/** La pension du fonctionnaire ou du militaire radié par limite d'âge. */
export const MOTIF_LIMITE = "limite_d_age";
/**
 * La complémentaire que son texte sert « au premier jour du trimestre civil
 * qui suit » la demande, reportée du premier du mois à ce jour.
 */
export const MOTIF_TRIMESTRE = "trimestre_civil";
/**
 * La pension du régime général du maître de l'enseignement privé, qui ne
 * part qu'à la fin de son avantage temporaire (`retrep.js`).
 */
export const MOTIF_AVANTAGE_TEMPORAIRE = "avantage_temporaire";

/**
 * Ce qu'une demande devient quand elle ne date pas sa pension : servie avec la
 * pension que la loi lui attache, ou sans pension de ce régime.
 */
export const ENSEMBLE = "ensemble";
export const SANS_PENSION = "sans_pension";

/** Un départ : le mois où il prend effet, et les régimes qui y liquident. */
export class Depart {
  constructor(date, regimes = new Set(), motif = MOTIF_DEPART) {
    this.date = date;
    // Vide pour le départ unique, où tous liquident ensemble.
    this.regimes = regimes;
    this.motif = motif;
  }

  /** La date d'effet (AAAA-MM-JJ) : le premier jour du mois. */
  get dateEffet() {
    return `${String(this.date.annee).padStart(4, "0")}-`
      + `${String(this.date.mois).padStart(2, "0")}-01`;
  }

  /** Le départ unique, où tous les régimes liquident ensemble. */
  get unique() {
    return this.regimes.size === 0;
  }
}

/**
 * Une pension dont la personne dit la date de demande, et la date où le modèle
 * la sert : la demandée quand elle vient après la présumée, la présumée sinon,
 * avec sa raison. Voir `DemandeExaminee` du Python.
 */
export class DemandeExaminee {
  constructor(regime, demandee, retenue, motif) {
    this.regime = regime;
    this.demandee = demandee;
    // Le mois où la pension commence ; `null` sans pension de ce régime.
    this.retenue = retenue;
    // `demande`, `depart`, `ouverture`, `sortie`, `trimestre_civil`, `ensemble` ou
    // `sans_pension`.
    this.motif = motif;
  }

  donnees() {
    return {
      regime: this.regime, demandee: new Depart(this.demandee).dateEffet,
      retenue: this.retenue === null ? null : new Depart(this.retenue).dateEffet,
      motif: this.motif,
    };
  }
}

/** La cotisation de l'année au régime, sa première tranche, bornée à sa dernière année. */
function cotisationDe(moteur, code, annee) {
  if (!moteur.catalogue.contient(code)) {
    return null;
  }
  const regime = moteur.catalogue.obtenir(code);
  return regime.deLAnnee(Math.min(annee, derniereAnnee(regime)))[0] ?? null;
}

/** Les paramètres du régime qui liquident la pension de la carrière à sa date d'effet. */
function liquidationDe(moteur, code, carriere) {
  if (!moteur.catalogue.contient(code)) {
    return null;
  }
  return periodeDeLiquidation(moteur.catalogue.obtenir(code), carriere.dateLiquidation);
}

/**
 * Chaque ligne jusqu'au départ déclaré, et les régimes qui la reçoivent : le
 * routage que toute l'acquisition lit.
 */
function routage(moteur, carriere) {
  const anneeLiquidation = carriere.anneeLiquidation;
  return carriere.lignes
    .filter((ligne) => ligne.annee <= anneeLiquidation)
    .map((ligne) => [ligne, [...coordonner.regimesDe(
      moteur, ligne, ligne.annee,
      moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
      ligne.cotise ? ligne.revenu : ligne.revenu_reference,
      moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
    )]]);
}

/**
 * Une ligne au moins ouvre-t-elle un droit dans ce régime ? Une période
 * validée sans cotisation en ouvre ; une année cotisée, si l'assiette du
 * régime n'y est pas nulle. Voir `_acquiert` dans le Python.
 */
function acquiert(moteur, code, routes) {
  for (const [ligne, regimes] of routes) {
    if (!regimes.includes(code)) {
      continue;
    }
    if (!ligne.cotise) {
      // Une période qui ne valide rien — celle « sans activité » qui suit une
      // radiation — n'ouvre pas de droit.
      if (ligne.trimestres_valides > 0) {
        return true;
      }
      continue;
    }
    const periode = cotisationDe(moteur, code, ligne.annee);
    if (periode === null || periode.partDuRevenu(ligne.revenu, ligne.part_primes) > 0) {
      return true;
    }
  }
  return false;
}

/**
 * Les unités : chaque régime de base ou intégré, ceux que le droit fait
 * liquider ensemble réunis, dans l'ordre de leur premier membre.
 */
function unitesDe(moteur, carriere, bases, routes) {
  const fin = new Map();
  for (const [ligne, regimes] of routes) {
    for (const code of regimes) {
      fin.set(code, Math.max(fin.get(code) ?? 0, finDeLaLigne(ligne)));
    }
  }
  const groupes = coordonner.groupesDeSuccession(
    moteur, bases, carriere.anneeLiquidation, fin, carriere);
  const unites = [];
  const vus = new Set();
  for (const code of bases) {
    if (vus.has(code)) {
      continue;
    }
    const unite = new Set(groupes.get(code) ?? [code]);
    for (const membre of unite) {
      vus.add(membre);
    }
    unites.push(unite);
  }
  return unites;
}

/**
 * Les régimes où la carrière acquiert un droit que sa date liquide, dans
 * l'ordre de leurs codes, lus dans son `routage`.
 */
function regimesAcquis(moteur, carriere, routes) {
  return [...new Set(routes.flatMap(([, regimes]) => regimes))].sort().filter((code) =>
    liquidationDe(moteur, code, carriere) !== null && acquiert(moteur, code, routes));
}

/** Parmi `codes`, les régimes de base et intégrés, qui forment les unités. */
function basesDe(moteur, codes) {
  return codes.filter(
    (code) => ETAGES_DES_UNITES.has(moteur.catalogue.obtenir(code).etage));
}

/**
 * Les unités dont l'estimation donne les âges, « selon les régimes » (code de
 * la sécurité sociale, D. 161-2-1-7) : celles que `departsEtDemandes` date,
 * les régimes de base et intégrés de la carrière, ceux que le droit fait
 * liquider ensemble réunis, puis la caisse des navigants, complémentaire en
 * annuités, ses deux tranches ensemble. Les complémentaires en points qui se
 * demandent à leur âge (`SANS_LEUR_BASE`) n'y sont pas : l'estimation ne donne
 * encore que les âges de leur base.
 *
 * `regimes`, les codes de l'unité ; `sortie`, le mois où l'assuré a quitté
 * l'armée, quand l'unité lui sert une pension militaire depuis cette sortie ou
 * son ouverture (`sortieDeLArmee`) : elle n'attend aucun taux plein.
 *
 * @returns {{regimes: Set<string>, sortie: DateMois|null}[]}
 */
export function unitesDeLaCarriere(moteur, carriereSaisie) {
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const routes = routage(moteur, carriere);
  const codes = regimesAcquis(moteur, carriere, routes);
  const navigants = codes.filter((code) => SANS_LEUR_BASE.has(code)
    && liquidationDe(moteur, code, carriere).type_calcul === "annuites");
  return [...unitesDe(moteur, carriere, basesDe(moteur, codes), routes),
    ...(navigants.length > 0 ? [new Set(navigants)] : [])]
    .map((regimes) => ({ regimes, sortie: sortieDeLArmee(moteur, carriere, regimes) }));
}

/**
 * Les régimes de l'unité et la période de chacun qui liquide une pension
 * demandée pour le 1er du mois `date`, lue au jour où elle prend effet
 * ({@link auTrimestreCivil}). Voir `_periodes_de_l_unite`.
 */
function periodesDeLUnite(moteur, unite, date) {
  const periodes = [];
  for (const code of [...unite].sort()) {
    const periode = moteur.catalogue.contient(code)
      ? periodeDeLiquidation(moteur.catalogue.obtenir(code), auTrimestreCivil(moteur, code, date))
      : null;
    if (periode !== null) {
      periodes.push([code, periode]);
    }
  }
  return periodes;
}

/**
 * Le premier mois où ces périodes ouvrent la pension à cet assuré sous UN âge
 * légal, celui que porte `moteur.agesOuverture`, ou `null` quand aucune
 * n'oppose d'âge : l'âge que l'étape « ouvrir le droit » oppose à chacun des
 * régimes, ou celui de la carrière longue acquise au départ déclaré. La date
 * se déduit ici de l'âge : {@link premiereOuvertureSous} l'éprouve version
 * par version de l'âge légal. Voir `_ouverture_sous` dans le Python.
 */
function ouvertureSous(moteur, carriere, periodes) {
  // L'Ircantec, dix ans au plus avant l'âge normal, sans la base.
  const auPlusTot = periodes.map(
    ([, periode]) => ouvrirLeDroit.ageAuPlusTotSansLaBase(moteur, periode, carriere));
  if (periodes.length > 0 && auPlusTot.every((age) => age !== null)) {
    return carriere.dateDeLAge(Math.min(...auPlusTot));
  }
  const annuites = periodes.filter(([, p]) => p.type_calcul === "annuites");
  const autres = periodes.filter(([, p]) => p.type_calcul !== "annuites");
  const retenues = annuites.length > 0 ? annuites : ouvrirLeDroit.sansAgesPropres(moteur, autres);
  if (retenues.length === 0) {
    return null;
  }
  let age = Math.min(...retenues.map(
    ([, periode]) => ouvrirLeDroit.ageOuverture(moteur, periode, carriere)));
  const opposent = annuites.length > 0
    ? annuites : ouvrirLeDroit.periodesOpposantUneDuree(autres);
  const ouvertes = ouvertesALaCarriereLongue(opposent);
  for (const anticipe of [carriereLongueAcquise(moteur, carriere, ouvertes),
    handicapAcquis(moteur, carriere, opposent)]) {
    if (anticipe !== null && anticipe < age) {
      age = anticipe;
    }
  }
  return carriere.dateDeLAge(age);
}

/**
 * Les périodes que la carrière longue ouvre : elle n'ouvre pas le régime dont
 * les statuts ne la nomment pas (`fermee_a_la_carriere_longue`), la CARPIMKO,
 * servie à son âge.
 */
function ouvertesALaCarriereLongue(opposent) {
  return opposent.filter(([, periode]) => !periode.fermee_a_la_carriere_longue);
}

/**
 * Le premier mois où ces périodes ouvrent la pension à cet assuré, ou `null`
 * quand aucune n'oppose d'âge. L'âge légal dépend de la date d'effet de la
 * pension (fiche `age_legal_par_generation`) : le moteur ne déduit donc plus
 * cette date d'un âge par génération, il cherche la première dont la version
 * ouvre le droit (note de décision 0009). Sous chaque version de l'âge légal,
 * dans l'ordre de leurs dates, il date l'ouverture à l'âge qu'elle oppose
 * ({@link ouvertureSous}) et la retient si elle tombe avant la fin de cette
 * version, au plus tôt à son premier jour : chaque premier du mois, essayé un
 * à un, rendrait la même date. Une ouverture qui ne lit pas l'âge légal, ou
 * qui y lit ce qu'une version précédente lisait déjà, ne se recalcule pas.
 * Quand aucune date n'ouvre le droit, le calcul s'arrête et le dit.
 */
function premiereOuvertureSous(moteur, carriere, periodes) {
  const dejaVues = [];
  for (const { debut, fin, ages } of moteur.agesOuverture.fenetres()) {
    let vue = dejaVues.find(({ lus }) => [...lus].every(([generation, lu]) => {
      const ici = ages.age(generation);
      return ici === lu || (ici !== null && lu !== null && ici[0] === lu[0]);
    }));
    if (vue === undefined) {
      // Le moteur sous l'âge légal de cette seule version.
      const sous = Object.create(moteur, { agesOuverture: { value: ages } });
      ages.lus.clear();
      const date = ouvertureSous(sous, carriere, periodes);
      vue = { date, lus: new Map(ages.lus) };
      dejaVues.push(vue);
    }
    if (vue.date === null || vue.lus.size === 0) {
      // Aucun âge opposé, ou aucun qui tienne à l'âge légal.
      return vue.date;
    }
    const date = debut === null || premierJour(vue.date) >= debut
      ? vue.date : premierMoisDepuis(debut);
    if (fin === null || premierJour(date) < fin) {
      return date;
    }
  }
  throw new Error(`${FICHE_DE_L_AGE_LEGAL} : aucune date n'ouvre le droit de l'assuré né en `
    + `${premierJour(carriere.dateNaissance).slice(0, 7)}, sous aucune de ses versions`);
}

/**
 * Ce que les textes d'une date d'effet opposent à l'anticipation, pour ces
 * périodes : les portes de la carrière longue, la durée requise, l'âge des
 * emplois classés et celui de la SNCF et de la RATP, qui tient aux fonctions
 * que l'agent garde, lus sur la carrière vue à cette date. Deux dates qui
 * rendent la même chaîne ouvrent le droit de la même façon.
 */
function droitDeLaDate(moteur, vue, periodes) {
  return JSON.stringify([moteur.carriereLongue.portes(vue),
    periodes.map(([, periode]) => ouvrirLeDroit.dureeRequise(moteur, periode, vue)[0]),
    periodes.map(([, periode]) => sncfRatp.ouvertureDuDroit(moteur, periode, vue)?.age ?? null),
    // Le départ des assurés handicapés, ses durées et le taux d'incapacité qu'il exige.
    periodes.map(([code]) => invalidite.versionDuHandicap(moteur, code, vue)?.id ?? null),
    // L'âge minoré d'avant septembre 2023 se perd à la radiation.
    periodes.map(([, periode]) => ouvrirLeDroit.derogationActive(
      moteur, periode, vue)?.ageOuverture ?? null),
    // L'âge que la fiche de l'anticipation ouvre, dont les seuils changent
    // dans une même période (la limite de la CAFAT, chaque 1er juillet de
    // 2009 à 2013).
    periodes.map(([, periode]) => ouvrirLeDroit.anticipationDeLaFiche(
      moteur, periode, vue)?.ageOuverture ?? null)]);
}

/**
 * Les mêmes règles d'un mois à l'autre : les mêmes lignes de liquidation, de
 * structure et de servi. La cotisation qu'elles portent n'y entre pas.
 */
function memesRegles(periode, autre) {
  return periode.lignes.slice(0, 3).every((ligne, i) => ligne === autre.lignes[i]);
}

/**
 * Le premier mois où l'unité peut servir sa pension à cet assuré. L'âge se lit
 * dans les règles du départ déclaré quand elles l'ouvrent déjà ; sinon dans
 * celles de chaque mois qui le suit, jusqu'au premier où l'assuré a l'âge que
 * les règles de ce mois-là lui opposent : la pension prend effet sous la
 * rédaction de sa date d'effet (fiche `liquidation_regime_par_regime` ; la
 * CPRN, que ses statuts de 2024 ouvrent le 1er janvier 2024 au notaire parti
 * en 2023 avant les 64 ans de ceux de 2017). Les règles d'un mois sont les
 * périodes de ses régimes, les portes de la carrière longue et la durée
 * requise de sa date d'effet (décret n° 2023-436, article 9 ; décret
 * n° 2026-345) : l'assurée partie en août 2026 avec les 171 trimestres que
 * L. 161-17-3 demande à compter de septembre est servie en septembre. Les
 * durées restent celles du départ déclaré. Un texte postérieur recule la date
 * de la carrière longue acquise au départ, sauf à qui la clause de sauvegarde
 * de 2023 garde l'âge de la rédaction d'avant (`ouvrir.sauvegardeDe2023`,
 * fiche `carriere_longue_sauvegarde_de_2023`). Voir `_ouverture` dans le Python.
 */
export function ouvertureDe(moteur, carriere, unite) {
  const declare = carriere.dateLiquidation;
  let courantes = periodesDeLUnite(moteur, unite, declare);
  let ouverture = premiereOuvertureSous(moteur, carriere, courantes) ?? declare;
  if (ouverture.rang <= declare.rang) {
    return ouverture;
  }
  let droit = droitDeLaDate(moteur, carriere, courantes);
  // Le mois même de l'ouverture se relit : la règle qui y vaut peut la
  // repousser (la CAFAT, dont l'âge de liquidation monte au 1er janvier).
  for (let mois = declare.plusMois(1); ouverture.rang >= mois.rang; mois = mois.plusMois(1)) {
    const periodes = periodesDeLUnite(moteur, unite, mois);
    const vue = carriere.liquideeAu(mois);
    const duMois = droitDeLaDate(moteur, vue, periodes);
    if (duMois !== droit || periodes.length !== courantes.length
        || periodes.some(([, periode], i) => !memesRegles(periode, courantes[i][1]))) {
      courantes = periodes;
      droit = duMois;
      const sous = premiereOuvertureSous(moteur, vue, periodes);
      if (sous !== null) {
        ouverture = sous.rang > mois.rang ? sous : mois;
      }
    }
  }
  return ouverture;
}

/**
 * Le premier mois où commence une pension de base de cette carrière, arrêtée au
 * départ qu'elle déclare : l'ouverture de chaque unité, portée au trimestre
 * civil dans les régimes qui la servent ainsi. `null` sans régime de base.
 */
export function premiereOuverture(moteur, carriereSaisie) {
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const mois = unitesDeLaCarriere(moteur, carriereSaisie).flatMap(({ regimes }) => {
    const ouverture = ouvertureDe(moteur, carriere, regimes);
    return [...regimes].map((code) => auTrimestreCivil(moteur, code, ouverture));
  });
  return mois.reduce((premier, date) => (
    premier === null || date.rang < premier.rang ? date : premier), null);
}

/**
 * L'âge que le départ anticipé des assurés handicapés ouvre aux régimes de
 * `periodes`, avant ou après le départ déclaré, sur la durée qui y est
 * accomplie, ou `null`. Voir `_handicap_acquis`.
 */
function handicapAcquis(moteur, carriere, periodes) {
  if (periodes.length === 0 || carriere.incapacitePermanente === null) {
    return null;
  }
  const requis = Math.max(...periodes.map(
    ([, periode]) => ouvrirLeDroit.dureeRequise(moteur, periode, carriere)[0])) || 160;
  const codes = periodes.map(([code]) => code);
  const famille = etranger.familleDesRegimes(moteur, codes);
  const etrangers = etranger.trimestresEtrangers(moteur, carriere);
  return invalidite.ageDuHandicap(moteur, carriere, requis, codes,
    [etrangers.cotises[famille], etrangers.pourLeTaux[famille]], Infinity);
}

/**
 * L'âge que la carrière longue ouvre aux régimes de `periodes` sur la durée
 * cotisée à la date de la carrière, ou `null` : celui du texte de cette date,
 * ou celui que la clause de sauvegarde de 2023 garde à l'assuré, quand il est
 * plus précoce.
 */
function carriereLongueAcquise(moteur, carriere, periodes) {
  const acquis = ouvrirLeDroit.carriereLongueAcquise(moteur, carriere, periodes);
  const garde = ouvrirLeDroit.sauvegardeDe2023(moteur, carriere, periodes);
  const ages = [acquis, garde].filter((lu) => lu !== null).map(([age]) => age);
  return ages.length === 0 ? null : Math.min(...ages);
}

/**
 * L'unité sert-elle une pension militaire ? Celle que l'État sert à part à qui a
 * pris un emploi public depuis l'armée, ou celle de qui a fini sous l'uniforme, ses
 * services civils d'avant compris (`coordonner.droitAPension`, dont la `cle` le dit).
 */
function pensionMilitaire(moteur, carriere, unite) {
  return ["fonction_publique_etat", PENSION_MILITAIRE].some((code) => unite.has(code)
    && coordonner.droitAPension(moteur, code, carriere, carriere.anneeLiquidation)?.cle
      === "militaires");
}

/**
 * Le mois où l'assuré a quitté l'armée, quand l'unité lui sert une pension
 * militaire et qu'il l'a quittée avant le départ de la carrière ; `null` sinon.
 * Cette pension ne se choisit pas : elle est servie à la sortie, ou dès qu'elle
 * s'ouvre après elle.
 */
function sortieDeLArmee(moteur, carriere, unite) {
  if (!pensionMilitaire(moteur, carriere, unite)) {
    return null;
  }
  const militaires = moteur.affiliations.categoriesMilitaires;
  const sortie = carriere.finDeService((statut) => Object.hasOwn(militaires, statut),
    carriere.anneeLiquidation);
  return sortie !== null && sortie.rang < carriere.dateLiquidation.rang ? sortie : null;
}

/**
 * Les régimes de base et intégrés où `carriere` acquiert un droit jusqu'à sa
 * liquidation, dans l'ordre de leurs codes, et, pour chaque complémentaire,
 * ceux de ces régimes avec lesquels ses années sont routées : ce qu'une
 * retraite progressive liquide à sa date (`progressive.js`).
 *
 * @returns {[string[], Map<string, Set<string>>]}
 */
export function regimesDeLaCarriere(moteur, carriereSaisie) {
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const routes = routage(moteur, carriere);
  const codes = regimesAcquis(moteur, carriere, routes);
  const bases = basesDe(moteur, codes);
  const deBase = new Set(bases);
  const retenus = new Set(codes);
  const suivies = new Map();
  for (const [, regimes] of routes) {
    const routees = regimes.filter((code) => deBase.has(code));
    for (const code of regimes) {
      if (retenus.has(code) && !deBase.has(code)) {
        if (!suivies.has(code)) {
          suivies.set(code, new Set());
        }
        for (const base of routees) {
          suivies.get(code).add(base);
        }
      }
    }
  }
  return [bases, suivies];
}

/**
 * Les régimes de base et intégrés où `carriere` exerce une activité l'année de
 * sa liquidation : ceux du temps partiel qu'une retraite progressive garde
 * (`droit/progressive.js`). Aucun quand elle ne travaille pas cette année-là.
 */
export function regimesActifs(moteur, carriereSaisie) {
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const actifs = new Set();
  for (const [ligne, regimes] of routage(moteur, carriere)) {
    if (ligne.annee !== carriere.anneeLiquidation || ligne.type_periode !== "emploi"
        || !(ligne.revenu > 0)) {
      continue;
    }
    for (const code of regimes) {
      if (ETAGES_DES_UNITES.has(moteur.catalogue.obtenir(code).etage)) {
        actifs.add(code);
      }
    }
  }
  return actifs;
}

/** L'âge de L. 161-17-2 de l'assuré : celui du RAFP. */
export function ageLegal(moteur, carriere) {
  const lu = ageLegalDeLAssure(moteur, carriere);
  return lu !== null ? lu[0] : 60.0;
}

/**
 * Les départs de `carriere`, dans l'ordre des dates : un seul, le départ
 * déclaré, quand tous les régimes y liquident ou qu'aucune unité n'y est
 * ouverte ; sinon, un par date. Aucun pour une carrière sans départ.
 *
 * @returns {Depart[]}
 */
export function departs(moteur, carriereSaisie) {
  return departsEtDemandes(moteur, carriereSaisie)[0];
}

/** Les pensions dont `carriere` dit la date de demande, examinées. */
export function demandes(moteur, carriereSaisie) {
  return departsEtDemandes(moteur, carriereSaisie)[1];
}

/**
 * Les départs de `carriere`, et ce que devient chaque date de demande qu'elle
 * dit, en un calcul. Voir `departs_et_demandes` du Python.
 *
 * @returns {[Depart[], DemandeExaminee[]]}
 */
export function departsEtDemandes(moteur, carriereSaisie) {
  if (carriereSaisie.age_liquidation === null) {
    return [[], []];
  }
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const lus = departsDe(moteur, carriereSaisie, carriere);
  // LA PENSION QUE JUILLET 2008 OUVRE à l'agent des IEG, un an de services suffisant dès lors
  // (annexe 3 du statut, article 1er) : c'est la date où le régime général liquide qui dit si
  // ses années y vont. Quand elle n'est pas celle du départ et le change, les départs se datent
  // à nouveau.
  const general = lus[0].find(({ regimes }) => regimes.has(REGIME_GENERAL));
  if (general === undefined) {
    return lus;
  }
  const { lignes } = coordonner.retablir(moteur, carriereSaisie.liquideeAu(general.date));
  return lignes.every((ligne, i) => ligne.coordonne_par === carriere.lignes[i].coordonne_par)
    ? lus : departsDe(moteur, carriereSaisie, carriere.avecLignes(lignes));
}

/**
 * Les dates que la personne demande, par régime. La pension de l'État est la
 * militaire quand il ne lui en sert pas d'autre : la CNRACL paie ses services civils.
 */
function pensionsDemandees(carriereSaisie, codes) {
  const demandees = carriereSaisie.demandesDePension;
  const etat = "fonction_publique_etat";
  if (!demandees.has(etat) || demandees.has(PENSION_MILITAIRE)
      || codes.includes(etat) || !codes.includes(PENSION_MILITAIRE)) {
    return demandees;
  }
  return new Map([...demandees].map(([code, date]) => (
    [code === etat ? PENSION_MILITAIRE : code, date])));
}

/** Les mêmes, sur la carrière saisie et ce que la coordination en fait, `carriere`. */
function departsDe(moteur, carriereSaisie, carriere) {
  const declare = carriereSaisie.dateLiquidation;
  const unique = [new Depart(declare)];
  const routes = routage(moteur, carriere);
  const codes = regimesAcquis(moteur, carriere, routes);
  const demandees = pensionsDemandees(carriereSaisie, codes);
  const bases = basesDe(moteur, codes);
  if (bases.length === 0) {
    return [unique, examiner(demandees, new Map(), new Set(), null)];
  }
  // La CARPV, la CAVEC, la CAVOM, la CARPIMKO, la CPRN et la CRPNPAC se
  // demandent à leur âge, sans la base : chacune est une unité, que sa date
  // sépare de la base quand elle s'ouvre avant elle ou après.
  const unites = [...unitesDe(moteur, carriere, bases, routes),
    ...codes.filter((code) => SANS_LEUR_BASE.has(code)).map((code) => new Set([code]))];
  const uniteDe = new Map();
  unites.forEach((unite, i) => {
    for (const code of unite) {
      uniteDe.set(code, i);
    }
  });

  // Chaque complémentaire suit les unités dont elle partage les années.
  const retenus = new Set(codes);
  const suivies = new Map();
  for (const [, regimes] of routes) {
    const indices = regimes.filter((code) => uniteDe.has(code)).map((code) => uniteDe.get(code));
    for (const code of regimes) {
      if (retenus.has(code) && !uniteDe.has(code)) {
        if (!suivies.has(code)) {
          suivies.set(code, new Set());
        }
        for (const i of indices) {
          suivies.get(code).add(i);
        }
      }
    }
  }

  // La date présumée de chaque unité, et ce qui la date ; puis la demande,
  // quand elle vient après : la plus tardive des régimes de l'unité.
  const ouvertures = unites.map((unite) => ouvertureDe(moteur, carriere, unite));
  // La pension de vieillesse de l'ex-invalide, quand elle commence au plus tard
  // au départ déclaré : d'office, elle ne s'avance ni ne se reporte ;
  // l'invalide qui travaille la demande, et sa demande la date.
  let substituee = invalidite.substitution(moteur, carriere);
  if (substituee !== null && substituee.date.rang > declare.rang) {
    substituee = null;
  }
  const substitues = moteur.invalidites.regimes("substitution");
  // Les radiations par limite d'âge qui tombent avant la fin des services
  // déclarés : la pension de l'emploi en part, à l'ouverture du droit si elle
  // vient après.
  const limites = limiteAge.radiations(moteur, carriere).filter(({ forcee }) => forcee);
  // L'avantage temporaire du maître de l'enseignement privé (`retrep.js`).
  const avantage = retrep.examiner(moteur, carriereSaisie);
  const dates = unites.map((unite, i) => {
    // La demande, quand elle vient après la date présumée.
    const demandeeApres = (presumee) => {
      let voulue = null;
      for (const code of unite) {
        const demandee = demandees.get(code);
        if (demandee !== undefined && (voulue === null || demandee.rang > voulue.rang)) {
          voulue = demandee;
        }
      }
      return voulue !== null && voulue.rang > presumee[0].rang ? [voulue, MOTIF_DEMANDE]
        : presumee;
    };
    // Le fonctionnaire radié des cadres pour invalidité liquide sa pension à la
    // radiation, à tout âge (L. 24, I, 2°).
    if ([...unite].some((code) => invalidite.radiationDuRegime(moteur, code, carriere) !== null)) {
      return [carriere.radiationPourInvalidite.date, MOTIF_RADIATION];
    }
    const limite = limites.find(({ regimes }) => [...unite].some((code) => regimes.has(code)));
    if (limite !== undefined) {
      const presumee = ouvertures[i].rang <= limite.date.rang
        ? [limite.date, MOTIF_LIMITE] : [ouvertures[i], MOTIF_OUVERTURE];
      // La pension du contractuel attend la date qu'il demande (R. 351-37 du code
      // de la sécurité sociale) ; celle de l'agent que la limite radie ou met à la
      // retraite n'attend pas.
      return limite.fiche === limiteAge.FICHE_DES_CONTRACTUELS ? demandeeApres(presumee)
        : presumee;
    }
    if (substituee !== null && [...unite].some((code) => substitues.has(code))) {
      const presumee = [substituee.date, MOTIF_INVALIDITE];
      return substituee.maintien === invalidite.ACTIVITE ? demandeeApres(presumee) : presumee;
    }
    let presumee;
    if (avantage !== null && unite.has(REGIME_GENERAL)
        && ouvertures[i].rang <= avantage.fin.rang) {
      // Le maître de l'enseignement privé touche l'avantage temporaire de
      // l'État jusqu'à sa fin, puis la pension du régime général.
      presumee = [avantage.fin, MOTIF_AVANTAGE_TEMPORAIRE];
    } else if (ouvertures[i].rang > declare.rang) {
      presumee = [ouvertures[i], MOTIF_OUVERTURE];
    } else {
      const sortie = sortieDeLArmee(moteur, carriere, unite);
      const plusTot = sortie !== null && sortie.rang > ouvertures[i].rang ? sortie : ouvertures[i];
      presumee = sortie !== null && plusTot.rang < declare.rang
        ? [plusTot, MOTIF_SORTIE] : [declare, MOTIF_DEPART];
    }
    return demandeeApres(presumee);
  });
  // LE TAUX PLEIN ANTICIPÉ DU RÉGIME GÉNÉRAL OU AGRICOLE avance la
  // complémentaire de l'Agirc-Arrco qui se demande à son âge, la CARCOM :
  // « avant l'âge visé au paragraphe 1. et sans application des coefficients
  // [...] à l'âge auquel il a obtenu la pension d'assurance vieillesse du
  // régime général ou du régime des assurances sociales agricoles à taux
  // plein » (accord du 17 novembre 2017, article 84, 3 ; annexe E de 2011,
  // article 2 bis ; accord du 13 novembre 2003, article 1er, pour la
  // carrière longue). Servi avant l'âge légal, ce régime l'est par la
  // carrière longue ou le handicap ; `ouvrir` vérifie le motif et l'y
  // exonère. Une demande plus tardive garde sa date.
  const legalDeLAssure = carriere.dateDeLAge(ageLegal(moteur, carriere));
  unites.forEach((unite, i) => {
    const [code] = unite;
    if (unite.size !== 1 || !SANS_LEUR_BASE.has(code) || dates[i][1] !== MOTIF_OUVERTURE) {
      return;
    }
    unites.forEach((autre, j) => {
      const [quand] = dates[j];
      if (![...autre].some((c) => ouvrirLeDroit.REGIMES_DE_L_ARTICLE_84.has(c))
          || quand.rang >= dates[i][0].rang || quand.rang >= legalDeLAssure.rang
          || ouvrirLeDroit.tauxPleinAnticipeDuRegimeGeneral(moteur, premierJour(quand)).size === 0
          || liquidationDe(moteur, code, carriere.liquideeAu(quand))?.abattement_points
            !== "agirc_arrco") {
        return;
      }
      const demandee = demandees.get(code);
      dates[i] = demandee !== undefined && demandee.rang > quand.rang
        ? [demandee, MOTIF_DEMANDE] : [quand, MOTIF_OUVERTURE];
    });
  });
  // L'Ircantec, et les points de l'IPACTE et de l'IGRANTE qu'elle liquide,
  // suivent la base, mais la devancent au départ déclaré quand elle n'ouvre
  // pas encore et qu'elles s'ouvrent déjà : « au plus tôt dix ans avant »
  // l'âge normal (article 16, I). Avant leur âge, elles suivent la base.
  // La tranche 2 de l'Arrco du mineur partage les années de la CARCOM, qui
  // n'est servie qu'à soixante ans (décision A du 29 novembre 2026) : elle
  // part avec elle, sans la devancer.
  const aLeurAge = new Set(unites.map((unite, i) => [unite, i])
    .filter(([unite]) => unite.size === 1 && SANS_LEUR_BASE.has([...unite][0]))
    .map(([, i]) => i));
  const propres = new Map();
  for (const [code, indices] of suivies) {
    if ([...indices].some((i) => aLeurAge.has(i))) {
      continue;
    }
    const periode = liquidationDe(moteur, code, carriere);
    if (periode !== null
        && ouvrirLeDroit.ageAuPlusTotSansLaBase(moteur, periode, carriere) !== null) {
      propres.set(code, ouvertureDe(moteur, carriere, new Set([code])));
    }
  }
  if (ouvertures.every((ouverture) => ouverture.rang > declare.rang)
      && dates.every(([, motif]) => motif !== MOTIF_DEMANDE
        && motif !== MOTIF_AVANTAGE_TEMPORAIRE)
      && [...propres.values()].every((ouverture) => ouverture.rang > declare.rang)) {
    return [unique, []];
  }

  const parRegime = new Map();
  for (const [code, i] of uniteDe) {
    parRegime.set(code, dates[i]);
  }
  for (const [code, indices] of suivies) {
    let quand = null;
    for (const i of [...indices].sort((a, b) => a - b)) {
      if (quand === null || dates[i][0].rang > quand[0].rang) {
        quand = dates[i];
      }
    }
    parRegime.set(code, quand ?? [declare, MOTIF_DEPART]);
  }
  // Le régime additionnel du maître part avec l'avantage temporaire, non avec
  // le régime général qui le suit (R. 914-139, `retrep.js`) ; sans avantage,
  // pas avant l'âge légal (R. 914-138, 1°).
  const additionnel = retrep.departDeLAdditionnel(moteur, carriereSaisie, avantage);
  if (parRegime.has(retrep.REGIME_ADDITIONNEL)) {
    if (additionnel !== null) {
      parRegime.set(retrep.REGIME_ADDITIONNEL, [additionnel, MOTIF_DEPART]);
    } else if (legalDeLAssure.rang > parRegime.get(retrep.REGIME_ADDITIONNEL)[0].rang
        && retrep.additionnelALAgeLegal(moteur, carriere)) {
      parRegime.set(retrep.REGIME_ADDITIONNEL, [legalDeLAssure, MOTIF_OUVERTURE]);
    }
  }
  for (const [code, propre] of propres) {
    const [quand, motif] = parRegime.get(code);
    if (motif === MOTIF_OUVERTURE && propre.rang <= declare.rang && declare.rang < quand.rang) {
      parRegime.set(code, [declare, MOTIF_DEPART]);
    }
  }
  let legal = null;
  if (parRegime.has(RAFP)) {
    legal = carriere.dateDeLAge(ageLegal(moteur, carriere));
    if (legal.rang > parRegime.get(RAFP)[0].rang) {
      parRegime.set(RAFP, [legal, MOTIF_OUVERTURE]);
    }
  }
  for (const [code, [quand]] of [...parRegime]) {
    const demandee = demandees.get(code);
    if (!uniteDe.has(code) && demandee !== undefined && demandee.rang > quand.rang) {
      parRegime.set(code, [demandee, MOTIF_DEMANDE]);
    }
  }
  // La CAVOM, la CARPIMKO, la CAVP et la CARMF servent leur complémentaire
  // « au premier jour du trimestre civil qui suit » la demande : la date
  // présumée ou demandée, un premier du mois, y est reportée.
  for (const [code, [quand]] of [...parRegime]) {
    const reportee = auTrimestreCivil(moteur, code, quand);
    if (reportee.rang > quand.rang) {
      parRegime.set(code, [reportee, MOTIF_TRIMESTRE]);
    }
  }

  const examens = examiner(demandees, parRegime, new Set(uniteDe.keys()), legal);
  const parDate = new Map();
  for (const [code, [quand]] of parRegime) {
    if (!parDate.has(quand.rang)) {
      parDate.set(quand.rang, [quand, new Set()]);
    }
    parDate.get(quand.rang)[1].add(code);
  }
  if (parDate.size === 1 && parDate.has(declare.rang)) {
    return [unique, examens];
  }
  // Ce qui date un départ : l'acte de la personne d'abord, puis la sortie de
  // l'armée ; l'ouverture d'un régime sinon, le RAFP à l'âge légal compris ;
  // le trimestre civil, quand lui seul le date.
  const motifDe = (rang, regimes) => {
    if (rang === declare.rang) {
      return MOTIF_DEPART;
    }
    const motifs = new Set([...regimes].map((code) => parRegime.get(code)[1]));
    for (const retenu of [MOTIF_DEMANDE, MOTIF_SORTIE, MOTIF_RADIATION, MOTIF_LIMITE,
      MOTIF_INVALIDITE, MOTIF_AVANTAGE_TEMPORAIRE, MOTIF_OUVERTURE, MOTIF_TRIMESTRE]) {
      if (motifs.has(retenu)) {
        return retenu;
      }
    }
    return MOTIF_OUVERTURE;
  };
  const liste = [...parDate.keys()].sort((a, b) => a - b).map((rang) => {
    const [quand, regimes] = parDate.get(rang);
    return new Depart(quand, regimes, motifDe(rang, regimes));
  });
  return [liste, examens];
}

/**
 * Ce que devient chaque date demandée : celle de sa pension, ou la date
 * retenue et sa raison. Voir `_examiner` du Python.
 */
function examiner(demandees, parRegime, unites, legal) {
  return [...demandees.keys()].sort().map((code) => {
    const demandee = demandees.get(code);
    if (!parRegime.has(code)) {
      return new DemandeExaminee(code, demandee, null, SANS_PENSION);
    }
    const [retenue, presume] = parRegime.get(code);
    let motif = presume;
    if (retenue.rang === demandee.rang) {
      motif = MOTIF_DEMANDE;
    } else if (code === RAFP && legal !== null && retenue.rang === legal.rang) {
      motif = MOTIF_OUVERTURE;
    } else if (presume !== MOTIF_TRIMESTRE
        && (presume === MOTIF_DEMANDE || !unites.has(code))) {
      motif = ENSEMBLE;
    }
    return new DemandeExaminee(code, demandee, retenue, motif);
  });
}

/**
 * Chaque départ liquidé, dans l'ordre des dates : sur la carrière arrêtée à
 * sa date, pour ses seuls régimes, en voyant servies les pensions des départs
 * qui le précèdent, menées jusqu'à lui (R. 173-7 : le minimum contributif
 * s'écrête sur les pensions du mois de sa date d'effet).
 */
export function liquiderLesDeparts(moteur, carriere, contexte, nature = "definitive",
  liste = null, journal = null, progressive = null) {
  const lesDeparts = liste ?? departs(moteur, carriere);
  const dates = new Map(
    lesDeparts.flatMap(({ date, regimes }) => [...regimes].map((code) => [code, date])));
  // L'année de service national va à une seule pension, chacune lue à sa date.
  const rangee = coordonner.rangerLeServiceNational(
    moteur, carriere.avecLesDatesDesPensions(dates), dates);
  const liquidations = [];
  for (const depart of lesDeparts) {
    const demande = new liquidation.Demande({
      personne: carriere.personne, dateEffet: depart.dateEffet,
      dateEvenement: depart.dateEffet, nature,
      regimes: depart.unique ? [] : [...depart.regimes].sort(),
    });
    const servies = [];
    const recues = [...minimumIeg.desLiquidations(liquidations),
      ...minimumIeg.deLaProgressive(progressive, carriere.dateLiquidation)];
    for (const anterieure of liquidations) {
      const menes = menerAuMois(moteur, anterieure.regimes,
        anterieure.carriere.dateLiquidation, depart.date);
      anterieure.regimes.forEach((pension, i) => {
        const mener = pension.montant > 0 ? menes[i] / pension.montant : 0.0;
        // Au minimum de pension de ce mois-là, pour celle des industries électriques et gazières.
        const revision = minimumIeg.revision(moteur, rangee, recues, { regime: pension.regime,
          coefficient: mener, aujourd_hui: menes[i] }, depart.dateEffet);
        servies.push({ regime: pension.regime, montant: menes[i] - revision,
          au_plafond: mener * auPlafond(pension, anterieure.avantages, depart.dateEffet)
            - revision,
          minimum: anterieure.complements.auMinimum.get(pension.regime) ?? null,
          date_effet: anterieure.demande.dateEffet });
      });
    }
    let initiales = [];
    let recalcul = true;
    // Une pension servie avant la demande n'a pas eu de pension provisoire.
    if (progressive !== null && progressive[0].date.rang < depart.date.rang) {
      const [ouverte, provisoire] = progressive;
      initiales = lesProgressives.initiales(moteur, ouverte, provisoire, depart.date,
        depart.unique ? null : depart.regimes);
      recalcul = lesProgressives.recalculee(moteur, depart.date);
    }
    const etat = new liquidation.Etat(rangee.liquideeAu(depart.date), journal, servies,
      initiales, recalcul, recues);
    liquidations.push(liquidation.liquider(demande, etat, contexte));
  }
  return liquidations;
}
