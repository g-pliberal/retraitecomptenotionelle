/**
 * Le pilote (docs/architecture.md, § 7.7) : ce que le droit ne décide pas.
 *
 * Le moteur ne devine rien : il liquide la demande qu'on lui fait. Hors de
 * lui, un pilote fixe le reste — LES COMPORTEMENTS : partir au taux plein, à
 * l'âge où le droit s'ouvre. Il interroge le moteur, au besoin plusieurs fois,
 * jusqu'à un point fixe ; il ne lui faut qu'un âge, et l'étape « ouvrir le
 * droit » (`droit/ouvrir.js`) le lui donne sans rien liquider. Il date aussi
 * les départs que « Mon estimation retraite » chiffre, pour la carrière d'une
 * saisie, régime par régime (`agesDeLEstimation`) : là, l'âge du taux plein se
 * lit sur la pension elle-même, liquidée (`sansMinoration`).
 *
 * Le départ des cas types (`ageDeDepart`) date la grille du coût, que la
 * fabrique fait dater ici par le pont (`pont.mjs` ; action 161, étape 6) : il
 * avait quitté le portage le 11 octobre 2026 avec le portage du coût (action
 * 150), et y revient pour que le coût ne date plus ses cas types par le moteur
 * Python. Ses jumeaux, `age_de_depart`, `descendre` et `point_fixe`
 * (pilote.py), le suivent au bit près jusqu'à leur retrait : le Python en date
 * encore les cas types sous un modèle modifié et dans ses études. Les départs
 * de l'estimation, eux, n'ont que cet exemplaire depuis l'action 161, étape 6 :
 * seul le site les chiffre, et leur moitié Python, qui ne servait plus qu'à
 * confronter les deux moteurs, est retirée.
 */

import { DateMois, enMois, MOIS_PAR_AN } from "./calendrier.js";
import { unitesDeLaCarriere } from "./droit/departs.js";
import * as limiteAge from "./droit/limite_age.js";
import { sansMinoration } from "./droit/liquidation.js";
import * as ouvrir from "./droit/ouvrir.js";

/**
 * Nombre de fois que l'âge de liquidation est rapproché de son âge de
 * référence. Il en faut plus d'une : l'âge qu'une fiche de régime oppose dépend
 * de l'ANNÉE de liquidation — celle de la SNCF et celle des IEG montent d'un
 * trimestre par millésime —, si bien que déplacer l'âge déplace la réponse.
 */
export const PASSES_LIQUIDATION = 4;

/**
 * Les deux façons de dater le départ d'un cas type : `droit`, l'âge que le
 * droit de sa génération lui ouvre, celle des résultats affichés ; `absolu`,
 * l'âge écrit dans la grille, le même pour toutes les générations, gardé comme
 * variante. Voir `VARIANTES_LIQUIDATION` (pilote.py).
 */
export const VARIANTES_LIQUIDATION = Object.freeze(["droit", "absolu"]);

/**
 * L'âge auquel le cas type `cas` liquide, `batir(age)` rendant sa carrière
 * liquidée à `age` : le départ des cas types de la grille du coût, que la
 * fabrique fait dater au portage (`pont.mjs`). `cas` porte ce que sa règle lit
 * — l'âge écrit (`age_liquidation`), d'où la recherche part ; la règle
 * (`regle_liquidation`) : le taux plein, l'ouverture du droit, ou une durée de
 * services, `ecart_liquidation` années après l'âge d'entrée (`age_debut`) ; et
 * le décalage que la règle applique à son âge de référence
 * (`ecart_liquidation`).
 *
 * Un cas type décrit une carrière, pas une date : il part quand la loi le lui
 * permet. L'âge que le droit oppose dépend de la carrière, laquelle dépend de
 * l'âge : un point fixe (`pointFixe`), parti de l'âge écrit. Quand la montée du
 * taux plein s'arrête sur un âge où la carrière ne l'a pas — une carrière qui
 * ne valide plus —, la recherche reprend de l'âge d'annulation de la décote ;
 * puis elle descend d'un an en un an tant que le départ s'y ouvre
 * (`descendre`). Voir `age_de_depart` (pilote.py), qui dit pourquoi. Le droit se
 * lit sur la carrière que `ScenarioActuel.calculer` chiffre, celle dont la limite
 * d'âge arrête les services.
 */
export function ageDeDepart(actuel, batir, cas, variante = "droit") {
  if (!VARIANTES_LIQUIDATION.includes(variante)) {
    throw new Error(`variante de liquidation inconnue : ${variante} `
      + `(attendu : ${VARIANTES_LIQUIDATION.join(", ")})`);
  }
  if (variante === "absolu") {
    return cas.age_liquidation;
  }
  if (cas.regle_liquidation === "services") {
    return cas.age_debut + cas.ecart_liquidation;
  }
  if (cas.regle_liquidation !== "ouverture" && cas.regle_liquidation !== "taux_plein") {
    throw new Error(`règle de liquidation inconnue : ${cas.regle_liquidation}`);
  }
  const tauxPlein = cas.regle_liquidation === "taux_plein";
  // Ce que la règle oppose à la carrière liquidée à `age`, décalé : la seule
  // question posée au moteur, à l'étape « ouvrir le droit », sans rien liquider.
  const decale = (reference) => (reference === null ? null : reference + cas.ecart_liquidation);
  const servie = (age) => limiteAge.radier(actuel, batir(age));
  const proposes = new Map();
  const proposer = (age) => {
    if (!proposes.has(age)) {
      const carriere = servie(age);
      proposes.set(age, decale(tauxPlein ? ouvrir.ageTauxPleinDroit(actuel, carriere)
        : ouvrir.ageOuvertureDroit(actuel, carriere)));
    }
    return proposes.get(age);
  };
  let age = pointFixe(cas.age_liquidation, proposer);
  if (tauxPlein) {
    const propose = proposer(age);
    if (propose !== null && propose > age + 1e-9) {
      const annulation = decale(ouvrir.ageAnnulationDroit(actuel, servie(age)));
      if (annulation !== null) {
        age = pointFixe(annulation, proposer);
      }
    }
  }
  return descendre(age, proposer);
}

/**
 * Le départ le plus précoce que `proposer` ouvre sous `depart` : tant qu'un
 * départ un an plus tôt s'ouvre — le droit lui oppose un âge qui ne le dépasse
 * pas —, la recherche en reprend (`pointFixe`). La descente du départ des cas
 * types (`ageDeDepart`) et du premier âge de l'estimation
 * (`agesDeLEstimation`). Voir `descendre` (pilote.py).
 */
export function descendre(depart, proposer) {
  let age = depart;
  for (;;) {
    const essai = pointFixe(age - 1, proposer);
    if (essai >= age - 1e-9) {
      return age;
    }
    const confirme = proposer(essai);
    if (confirme === null || confirme > essai + 1e-9) {
      return age;
    }
    age = essai;
  }
}

/**
 * L'âge que `proposer` confirme, en partant de `age` : la boucle de
 * `ageDeDepart`, que `agesDeLEstimation` emprunte. Une montée se suit ; une
 * descente ne se retient que si l'âge plus précoce se confirme lui-même. Voir
 * `point_fixe` (pilote.py).
 */
export function pointFixe(depart, proposer) {
  let age = depart;
  for (let passe = 0; passe < PASSES_LIQUIDATION; passe += 1) {
    const propose = proposer(age);
    if (propose === null || Math.abs(propose - age) < 1e-9) {
      break;
    }
    if (propose > age) {
      age = propose;
      continue;
    }
    const confirme = proposer(propose);
    if (confirme === null) {
      break;
    }
    if (confirme > propose + 1e-9) {
      // L'âge plus précoce n'est pas ouvert sous SES règles, mais le droit peut
      // s'ouvrir entre les deux (durée datée par la date d'effet depuis la
      // suspension de 2026) : on remonte les âges qu'il oppose alors, et on
      // ne retient que celui qui se confirme lui-même. Sans quoi une durée qui
      // monte d'un bloc au 1er janvier — l'année agricole — faisait passer la
      // recherche d'une année à l'autre jusqu'au bout des passes, sur un âge
      // où le droit n'est pas ouvert (action 192, étape 2).
      const ouvert = premierAgeOuvert(confirme, age, proposer);
      if (ouvert !== null) {
        age = ouvert;
        continue;
      }
      break;
    }
    age = propose;
  }
  return age;
}

/**
 * Le premier âge, de `essai` en montant et avant `plafond`, que `proposer`
 * confirme lui-même — le droit ne lui oppose pas d'âge plus tardif —, ou
 * `null`. La montée suit les âges que le droit oppose, au plus
 * `PASSES_LIQUIDATION` fois. Voir `_premier_age_ouvert` (pilote.py).
 */
function premierAgeOuvert(essai, plafond, proposer) {
  for (let passe = 0; passe < PASSES_LIQUIDATION && essai < plafond - 1e-9; passe += 1) {
    const propose = proposer(essai);
    if (propose === null) {
      return null;
    }
    if (propose <= essai + 1e-9) {
      return essai;
    }
    essai = propose;
  }
  return null;
}

/**
 * Les départs que « Mon estimation retraite » chiffre, dans l'ordre de sa
 * synthèse : au plus tôt — l'âge légal, ou la carrière longue qui le devance —,
 * au taux plein, au taux plein automatique.
 */
export const DEPARTS_DE_L_ESTIMATION = Object.freeze(["legal", "taux_plein", "automatique"]);

/**
 * Les âges de « Mon estimation retraite », pour la carrière que `batir(age)`
 * rend liquidée à `age` : ceux de chaque unité de régimes que la carrière
 * traverse (`departs.unitesDeLaCarriere`), et leurs bornes.
 *
 * LE DROIT N'A PAS UN ÂGE DU TAUX PLEIN PAR CARRIÈRE, MAIS UN PAR RÉGIME :
 * l'estimation indicative globale donne « le montant total et le montant de
 * chacune des pensions » à l'âge légal, « à l'âge atteint à la date prévisible
 * à laquelle la pension pourrait être liquidée, selon les régimes, au taux
 * plein ou sans coefficient d'abattement », puis à l'âge du 1° de L. 351-8 ;
 * à l'âge d'ouverture et à la limite d'âge des régimes spéciaux (code de la
 * sécurité sociale, D. 161-2-1-7). Jusqu'au 24 décembre 2026, le plus précoce
 * des régimes en annuités donnait les siens à toute la carrière : celle d'un
 * agent de conduite de la SNCF devenu libéral s'arrêtait à cinquante-sept ans,
 * sept ans avant que sa pension de libéral ne s'ouvre.
 *
 * `unites`, une par unité : `regimes`, ses codes, `ages`, les siens
 * (`agesDesRegimes`), chacun `null` quand la saisie refuse la carrière à cet
 * âge — un départ avant quarante ans, une période à l'étranger qui finit après
 * lui — : les autres restent ; et `perdu`, un taux plein qu'elle a eu et n'a
 * plus. `premier` et `dernier` : du plus précoce de ces âges au plus tardif.
 * `null` quand il n'en reste aucun.
 */
export function agesDeLEstimation(actuel, batir, depart) {
  const baties = new Map();
  // La carrière que `ScenarioActuel.calculer` chiffre : la limite d'âge arrête
  // les services qui la passent.
  const carriere = (age) => {
    if (!baties.has(age)) {
      baties.set(age, limiteAge.radier(actuel, batir(age)));
    }
    return baties.get(age);
  };
  // Les unités, elles, se lisent sur la carrière telle qu'elle est dite : qui
  // sert jusqu'à sa limite d'âge n'a pas quitté l'armée avant de partir.
  const unites = unitesDeLaCarriere(actuel, batir(depart)).map((unite) => ({
    regimes: [...unite.regimes],
    ...agesDesRegimes(actuel, carriere, depart, unite),
  }));
  const ages = unites.flatMap((unite) => [...Object.values(unite.ages), unite.perdu])
    .filter((age) => age !== null);
  return ages.length === 0 ? null
    : { unites, premier: Math.min(...ages), dernier: Math.max(...ages) };
}

/**
 * Les trois âges d'une unité de régimes. `carriere(age)` est la carrière
 * liquidée à `age`.
 *
 * AU PLUS TÔT (`ageOuvertureDroit`) est un point fixe, comme le départ d'un cas
 * type, parti de `depart`, l'âge que la saisie demande : la carrière dépend de
 * l'âge, et ce que le droit lui oppose dépend de la carrière. La carrière longue
 * date la durée cotisée comme si la carrière validait encore quatre trimestres
 * par an : sans activité depuis qu'elle l'a réunie, la carrière la réunissait à
 * chaque passe à l'âge même du départ, et la recherche s'arrêtait au-dessus de
 * l'âge où elle ouvre le départ (action 138, étape 14). Tant qu'un départ un an
 * plus tôt s'ouvre encore, elle en reprend donc (`descendre`), puis finit au
 * mois près (`premierMois`) : vingt-sept ans de services se réunissent en cours
 * d'année.
 *
 * AU PLUS TARD, L'ÂGE DU TAUX PLEIN AUTOMATIQUE (`ageAnnulationDroit`), ou la
 * limite d'âge quand elle arrête les services avant lui (`auPlusTard`).
 *
 * ENTRE LES DEUX, LE TAUX PLEIN EST CELUI DE LA PENSION : de trimestre en
 * trimestre depuis l'ouverture, puis au mois près, le premier départ que le
 * régime sert sans minoration (`liquidation.sansMinoration`). Chaque régime
 * compte sa décote à sa façon, et aucune durée tous régimes ne le dit pour
 * tous : l'âge que `ageTauxPleinDroit` propose aux cas types donnait le taux
 * plein au navigant dont la pension était de moitié, et l'ôtait pendant huit
 * ans à l'officier.
 *
 * LE TAUX PLEIN PEUT SE PERDRE. La mère de trois enfants des régimes spéciaux et
 * de la fonction publique, qui part sans condition d'âge, l'avait aux règles de
 * l'année de ses quinze ans de services jusqu'en 2011 ou en 2016, et ne l'a plus
 * qu'à celles de l'année de ses soixante ans (IEG, annexe 3, article 45, VII ;
 * loi n° 2010-1330, article 44, IV) ; le militaire et le marin peuvent la perdre
 * aussi en attendant. Un départ passé ne se propose plus : quand la pension
 * entière alors ne l'est plus au premier départ de l'année courante, la
 * recherche reprend de lui, et l'âge d'avant est `perdu`.
 *
 * Deux âges peuvent se confondre : la page les réunit (`departsDeLEstimation`,
 * contexte.js). Un âge est `null` quand le droit n'en oppose aucun à ces
 * régimes, ou quand la saisie le refuse (`refuse`). La pension militaire de qui
 * a quitté l'armée est servie dès cette `sortie`, ou dès qu'elle s'ouvre après
 * elle : elle n'a que cet âge, entière ou minorée.
 */
function agesDesRegimes(actuel, carriere, depart, { regimes, sortie }) {
  const ages = Object.fromEntries(DEPARTS_DE_L_ESTIMATION.map((quoi) => [quoi, null]));
  const ouverture = sansRefus((age) => ouvrir.ageOuvertureDroit(actuel, carriere(age), regimes));
  if (ouverture(depart) === null) {
    return { ages, perdu: null };
  }
  const entiere = sansRefus((age) => sansMinoration(actuel, carriere(age), regimes));
  if (sortie !== null) {
    const servie = auPlusTard(actuel, carriere, regimes,
      Math.max(ouverture(depart), carriere(depart).ageAu(sortie)));
    if (ouverture(servie) !== null) {
      ages.legal = servie;
      ages.taux_plein = entiere(servie) ? servie : null;
    }
    return { ages, perdu: null };
  }
  const ouvert = descendre(pointFixe(depart, ouverture), ouverture);
  const premier = premierMois(ouvert, ouvert - 1, (age) => {
    const propose = ouverture(age);
    return propose !== null && propose <= age + 1e-9;
  });
  if (!refuse(premier, ouverture)) {
    ages.legal = premier;
  }
  const annulation = sansRefus((age) => ouvrir.ageAnnulationDroit(actuel, carriere(age), regimes));
  const dernier = Math.max(premier,
    auPlusTard(actuel, carriere, regimes, pointFixe(premier, annulation)));
  if (!refuse(dernier, annulation)) {
    ages.automatique = dernier;
  }
  const plein = premierEntier(premier, dernier, entiere);
  const anneeCourante = carriere(depart).ageAu(
    new DateMois(actuel.parametres.annee_courante, 1));
  if (plein !== null && plein < anneeCourante
      && entiere(Math.min(anneeCourante, dernier)) === false) {
    ages.taux_plein = premierEntier(anneeCourante, dernier, entiere);
    return { ages, perdu: plein };
  }
  // Entière dès le premier départ que la saisie accepte, après une ouverture
  // qu'elle refuse : le taux plein est passé, lui aussi.
  if (plein !== null && (plein > premier || ages.legal !== null)) {
    ages.taux_plein = plein;
  }
  return { ages, perdu: null };
}

/**
 * Le premier âge, de `depuis` à `dernier`, où la pension est `entiere` : de
 * trimestre en trimestre, puis au mois près. `null` quand il n'y en a pas.
 */
function premierEntier(depuis, dernier, entiere) {
  for (let age = depuis; ; age += TRIMESTRE) {
    const essai = Math.min(age, dernier);
    if (entiere(essai)) {
      return premierMois(essai, Math.max(depuis, age - TRIMESTRE), entiere);
    }
    if (essai === dernier) {
      return null;
    }
  }
}

/** La décote se compte par trimestre, et l'âge s'affiche en mois. */
const TRIMESTRE = 1 / 4;
const MOIS = 1 / MOIS_PAR_AN;

/**
 * Le premier des mois qui suivent `avant` d'où `accepte` ne refuse plus aucun
 * départ jusqu'à `age`, qu'il accepte.
 */
function premierMois(age, avant, accepte) {
  let premier = sansDerive(age);
  for (let essai = sansDerive(premier - MOIS); essai > avant + 1e-9 && accepte(essai);
    essai = sansDerive(essai - MOIS)) {
    premier = essai;
  }
  return premier;
}

/**
 * `age`, sans ce que les additions de mois y laissent : 61,99999999999998, que
 * l'ouverture du droit refuse, est soixante-deux ans.
 */
function sansDerive(age) {
  const entier = enMois(age) / MOIS_PAR_AN;
  return Math.abs(entier - age) < 1e-9 ? entier : age;
}

/**
 * `age`, ou celui de la radiation quand la limite d'âge met fin avant lui aux
 * services de ces régimes (`limite_age.js`) : leur pension est servie depuis
 * elle, et la limite est le dernier âge de l'estimation (D. 161-2-1-7, 2°).
 */
function auPlusTard(actuel, carriere, regimes, age) {
  const radiee = (sansRefus((a) => limiteAge.radiations(actuel, carriere(a)))(age) ?? [])
    .find(({ forcee, regimes: siens }) => forcee && [...siens].some((code) => regimes.has(code)));
  return radiee === undefined ? age : Math.min(age, radiee.age);
}

/**
 * La saisie refuse-t-elle le départ que `proposer` date à `age` ? La carrière à
 * cet âge, ou, quand la règle en oppose un plus précoce, la carrière à
 * celui-là, que `pointFixe` n'a pas pu suivre.
 */
function refuse(age, proposer) {
  const oppose = proposer(age);
  return oppose === null || (oppose < age - 1e-9 && proposer(oppose) === null);
}

/**
 * `proposer`, qui répond `null` à un départ que la saisie ou le modèle
 * refusent — un départ qui précède l'un des métiers — : il n'ouvre rien. Une
 * faute de programme remonte, comme dans `departsDeLEstimation` (contexte.js).
 */
function sansRefus(proposer) {
  return (age) => {
    try {
      return proposer(age);
    } catch (erreur) {
      if (erreur instanceof TypeError || erreur instanceof ReferenceError
          || erreur instanceof RangeError || erreur instanceof SyntaxError) {
        throw erreur;
      }
      return null;
    }
  };
}
