/**
 * Compléter tous régimes (docs/architecture.md, § 7.3).
 *
 * Ce que le droit ajoute aux pensions de régime en les regardant
 * toutes ensemble, dans l'ordre où il l'applique — le minimum contributif et
 * son écrêtement (`complementMinimum`), le minimum garanti de la fonction
 * publique, la surcote parentale, la majoration pour enfants, plafonnée en
 * euros à la complémentaire (`plafondMajoration`) et au traitement dans les
 * régimes du code des pensions et des régimes spéciaux
 * (`majorationSousLeTraitement`), les deux minima des
 * exploitants agricoles (`pensionMajoree`, `complementDifferentiel`), les
 * versements uniques enfin, qui remplacent les petites pensions par un capital
 * (`verserEnCapital`). L'ASPA n'en est pas :
 * c'est l'étape « foyer et net » (`foyer.js`). Ce que l'étape écrit,
 * `Complements`, suit son schéma, `data/reference/etapes/completer_tous_regimes.yaml`.
 */

import { DateMois, MOIS_PAR_AN } from "../calendrier.js";
import { AFFILIATIONS_AGRICOLES } from "../carriere.js";
import { plusAns } from "../chronologie.js";
import { formatFixe, formatG, formatPourcentage } from "../format.js";
import { Fiabilite, fiabiliteDepuisTexte, nomFiabilite } from "../serie.js";
import {
  MAJORATION_ENFANTS, dateDEffet, derniereAnnee, etapeAu, ligneCotisee, majorationDuConjoint,
  majorationDuRegime, partsDeLaMajoration, periodeDeLiquidation,
} from "./commun.js";
import { pointsGratuits } from "./acquerir.js";
import { dernieresAnnees, titreDeLaCciParis, trimestresAvpf } from "./compter.js";
import * as etranger from "./etranger.js";
import { plancherDeLaSubstitution, substitution } from "./invalidite.js";
import * as liquider from "./liquider.js";
import * as ouvrir from "./ouvrir.js";

/** La version du schéma de l'étape. */
export const SCHEMA_VERSION = 1;

/** La fiche de la carte que chaque dispositif applique. */
export const FICHES = {
  minimum_contributif: "minimum_contributif",
  minimum_garanti: "minimum_garanti",
  minimum_pension_sncf: "minimum_pension_sncf",
  minimum_de_mayotte: "mayotte_pension_de_base",
  surcote_parentale: "surcote_parentale",
  majoration_enfants: "majoration_dix_pour_cent",
  pension_majoree_reference: "pension_majoree_reference",
  complement_differentiel_rco: "complement_differentiel_rco",
  majoration_conjoint_a_charge: "majoration_conjoint_a_charge",
  majoration_retraite_proportionnelle: "majoration_retraite_proportionnelle",
};

/** Le régime de la retraite complémentaire des non-salariés agricoles. */
export const RCO = "msa_rco";

/** Les heures de SMIC d'une année, que le complément de la RCO multiplie. */
export const HEURES_DU_COMPLEMENT = 1820;

/**
 * Les points de RCO d'une carrière complète au minimum, que la formule du
 * complément retranche de 2015 à octobre 2021 (D. 732-166-4).
 */
export const POINTS_D_UNE_CARRIERE_COMPLETE = 3750;

/**
 * La fiche du plafond de L. 18, que `FichesDatees` lit à la date d'effet
 * (`plafondsDeLaMajoration`).
 */
export const FICHE_DU_PLAFOND_L18 = "majoration_enfants_plafond_fonction_publique";

/**
 * La fiche qui dit à quel âge l'enfant compte dans la majoration de chaque régime
 * qui ne le compte pas dès sa naissance (`agesDesEnfants`), et le jour où sa part
 * commence quand il a cet âge après le départ : son anniversaire, ou le premier
 * jour du mois qui le suit.
 */
export const FICHE_DU_DEBUT_DE_LA_MAJORATION = "majoration_enfants_debut";
export const DEBUTS_DE_LA_MAJORATION = ["anniversaire", "mois_suivant"];

/** Les plafonds qu'une version de ces fiches peut nommer : le traitement. */
export const PLAFONDS_DE_L18 = ["traitement"];

/**
 * Ce qu'elles peuvent dire de la surcote : comptée dans la pension qu'on compare au
 * traitement, ou laissée hors du plafond et servie au-delà (Conseil d'État,
 * 29 décembre 2020, n° 428626).
 */
export const SURCOTES_DE_L18 = ["dans_le_plafond", "hors_du_plafond"];

/**
 * Les fiches des versements uniques, que `FichesDatees` lit à la date d'effet
 * (`verserEnCapital`) : le régime général, l'Agirc-Arrco et ses deux
 * devancières, l'Ircantec, le RCI, l'IRCEC, la CAVAMAC.
 */
export const FICHE_DU_VERSEMENT_FORFAITAIRE = "versement_forfaitaire_unique";
export const FICHE_DU_VERSEMENT_AGIRC_ARRCO = "versement_unique_agirc_arrco";
export const FICHE_DU_VERSEMENT_IRCANTEC = "versement_unique_ircantec";
export const FICHE_DU_VERSEMENT_RCI = "versement_unique_rci";
export const FICHE_DU_VERSEMENT_IRCEC = "versement_unique_ircec";
export const FICHE_DU_CAPITAL_CAVAMAC = "capital_unique_cavamac";

/**
 * La majoration pour conjoint à charge, que `FichesDatees` lit à la date d'effet
 * (`majorationPourConjointACharge`), et les proratas qu'une version peut écrire
 * outre un nombre de trimestres : aucun, ou la durée qui proratise la pension.
 */
export const FICHE_DU_CONJOINT = "majoration_conjoint_a_charge";
export const PRORATAS_DU_CONJOINT = ["aucun", "duree_requise"];

/**
 * La majoration de l'Agirc-Arrco pour enfants à charge, que `FichesDatees` lit à
 * la date d'effet (`majorationPourEnfantsACharge`), et les assiettes qu'une
 * version peut nommer : l'allocation servie, ou les droits de l'ensemble de la
 * carrière sans le coefficient d'anticipation.
 */
export const FICHE_DES_ENFANTS_A_CHARGE = "majoration_enfants_a_charge_agirc_arrco";
export const ASSIETTES_DES_ENFANTS_A_CHARGE = ["allocation", "droits_bruts"];

/**
 * La majoration de l'Agirc-Arrco pour enfants nés ou élevés, dont `FichesDatees`
 * lit les versions à la date d'effet (`regimesSansAnticipation`).
 */
export const FICHE_DES_ENFANTS_NES_OU_ELEVES = "majoration_enfants_agirc_arrco";

/**
 * Les régimes qui calculent la majoration pour enfants nés ou élevés sur les
 * droits « sans tenir compte des coefficients d'anticipation éventuellement
 * appliqués » (circulaire Agirc-Arrco 2020-02-DRJ, fiche 4, II.2.1) pour une
 * pension prenant effet à `dateEffet` (AAAA-MM-JJ) : l'Arrco de 2012 à 2018,
 * toute la complémentaire depuis 2019 (`sans_anticipation`). La version des
 * points acquis à la date d'effet les nomme, comme toutes celles de cette
 * date ; aucun sans la fiche. Voir `regimes_sans_anticipation` du Python.
 */
export function regimesSansAnticipation(moteur, dateEffet) {
  const version = moteur.fichesDatees.versionAuxDates(FICHE_DES_ENFANTS_NES_OU_ELEVES,
    { "liquidation.date_effet": dateEffet, "periode.debut": dateEffet });
  return new Set(version === null ? [] : version.parametres.sans_anticipation ?? []);
}

/**
 * Les régimes dont la majoration pour enfants nés ou élevés suit, après la date
 * d'effet `dateEffet` (AAAA-MM-JJ), le pourcentage de service de chaque année
 * (`pourcentage_de_service`) : l'Agirc, pour une retraite liquidée du 1er mars
 * 1994 au 31 décembre 1996 (accord du 9 février 1994, article 2 ; avenant
 * A-159) ; aucun avant, que la Cour de cassation a gardée entière (Cass. soc.,
 * 23 novembre 1999, n° 97-18.980). Voir `regimes_suivant_le_service` du Python.
 */
export function regimesSuivantLeService(moteur, dateEffet) {
  const version = moteur.fichesDatees.versionAuxDates(FICHE_DES_ENFANTS_NES_OU_ELEVES,
    { "liquidation.date_effet": dateEffet, "periode.debut": dateEffet });
  return new Set(version === null ? [] : version.parametres.pourcentage_de_service ?? []);
}

/**
 * Ce à quoi une version de l'Agirc-Arrco compare son seuil : le nombre de points
 * de l'allocation (avant 2019), ou son montant, coefficients et majorations
 * compris (accord du 17 novembre 2017, article 107).
 */
export const MESURES_DU_VERSEMENT = ["points", "montant"];

/**
 * La date où chaque enfant à charge à `dateEffet` cesse de l'être, dans
 * l'ordre : l'anniversaire de l'âge que la version écrit. Voir
 * `fins_de_charge` du Python.
 */
export function finsDeCharge(carriere, regle, dateEffet) {
  const age = Math.trunc(Number(regle.age));
  const fins = [];
  for (const [, naissance] of carriere.naissancesDesEnfants) {
    const fin = `${String(Number(naissance.slice(0, 4)) + age).padStart(4, "0")}${naissance.slice(4)}`;
    if (naissance <= dateEffet && dateEffet < fin) {
      fins.push(fin);
    }
  }
  return fins.sort();
}

/**
 * Ce que les enfants à charge à la date d'effet ajoutent à la majoration pour
 * enfants de la complémentaire, date par date : `{enfants, taux, etapes}`, les
 * étapes `[[date, [[régime, part], ...]], ...]` ; `null` quand rien ne s'y
 * ajoute. Voir `majoration_pour_enfants_a_charge` du Python.
 */
export function majorationPourEnfantsACharge(moteur, carriere, dateEffet, pensions,
  anticipations, nesEleves) {
  const version = moteur.fichesDatees.version(FICHE_DES_ENFANTS_A_CHARGE, dateEffet);
  if (version === null || !version.parametres.existe) {
    return null;
  }
  const regle = version.parametres;
  if (!ASSIETTES_DES_ENFANTS_A_CHARGE.includes(regle.assiette)) {
    throw new Error(`${FICHE_DES_ENFANTS_A_CHARGE}.${version.id} : assiette inconnue, `
      + `${JSON.stringify(regle.assiette)}`);
  }
  const fins = finsDeCharge(carriere, regle, dateEffet);
  if (fins.length === 0) {
    return null;
  }
  const montants = new Map();
  for (const pension of pensions) {
    const regime = moteur.catalogue.obtenir(pension.regime);
    const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
    if (pension.montant > 0.0 && periode !== null
        && periode.avantages_non_contributifs.includes(MAJORATION_ENFANTS)) {
      montants.set(pension.regime, pension.montant);
    }
  }
  const coefficients = regle.assiette === "droits_bruts" ? anticipations : new Map();
  const allocations = [];
  for (const allocation of regle.allocations) {
    const assiettes = allocation.regimes
      .filter((code) => (montants.get(code) ?? 0.0) > 0.0)
      .map((code) => [code, montants.get(code) / (coefficients.get(code) ?? 1.0)]);
    let masse = 0.0;
    for (const [, assiette] of assiettes) masse += assiette;
    if (masse > 0.0) {
      let nes = 0.0;
      for (const [code] of assiettes) nes += nesEleves.get(code) ?? 0.0;
      allocations.push([assiettes, masse, nes]);
    }
  }
  const taux = Number(regle.taux_par_enfant);
  const etapes = [];
  for (const depuis of [dateEffet, ...new Set(fins)]) {
    const nombre = fins.filter((fin) => fin > depuis).length;
    const parts = [];
    for (const [assiettes, masse, nes] of allocations) {
      const surplus = taux * nombre * masse - nes;
      if (surplus > 1e-9) {
        for (const [code, assiette] of assiettes) parts.push([code, surplus * assiette / masse]);
      }
    }
    etapes.push([depuis, parts]);
    if (parts.length === 0) {
      break;
    }
  }
  if (etapes[0][1].length === 0) {
    return null;
  }
  return { enfants: fins.length, taux, etapes };
}

/** Le premier jour du mois qui suit celui de `jour` (AAAA-MM-JJ). */
function moisSuivant(jour) {
  const annee = Number(jour.slice(0, 4));
  const mois = Number(jour.slice(5, 7));
  return `${String(annee + Math.trunc(mois / 12)).padStart(4, "0")}-`
    + `${String((mois % 12) + 1).padStart(2, "0")}-01`;
}

/**
 * La majoration pour conjoint à charge d'une pension du régime général, depuis
 * chaque date où elle change : `[[date, montant], ...]`, en euros courants ;
 * vide sans elle. Voir `majoration_pour_conjoint_a_charge` du Python.
 */
export function majorationPourConjointACharge(moteur, carriere, dateEffet, trimestres,
  proratisation, substituee, pension = 0.0) {
  const version = moteur.fichesDatees.version(FICHE_DU_CONJOINT, dateEffet);
  const conjoint = carriere.conjoint;
  if (version === null || !version.parametres.existe || conjoint === null
      || conjoint.ressources === null || conjoint.ressources === undefined) {
    return [];
  }
  const regle = version.parametres;
  const prorata = regle.prorata;
  if (!PRORATAS_DU_CONJOINT.includes(prorata) && typeof prorata !== "number") {
    throw new Error(`${FICHE_DU_CONJOINT}.${version.id} : prorata inconnu, `
      + `${JSON.stringify(prorata)}`);
  }
  const naissance = conjoint.naissance;
  const anniversaire = `${String(Number(naissance.slice(0, 4)) + Math.trunc(Number(regle.age)))
    .padStart(4, "0")}${naissance.slice(4)}`;
  const condition = anniversaire > conjoint.mariage ? anniversaire : conjoint.mariage;
  const ouverte = condition <= dateEffet ? dateEffet : moisSuivant(condition);
  if (ouverte >= String(regle.droits_ouverts_avant)) {
    return [];
  }
  let part = 1.0;
  if (!substituee && prorata !== "aucun") {
    part = Math.min(1.0, trimestres / (prorata === "duree_requise"
      ? proratisation : Math.trunc(Number(prorata))));
  }
  const ressources = Number(conjoint.ressources);
  let etapes = [];
  for (const [depuis, montant] of regle.montants) {
    const servie = Math.max(0.0, Number(montant) * part - ressources);
    if (String(depuis) <= ouverte) {
      etapes = [[ouverte, servie]];
    } else {
      etapes.push([String(depuis), servie]);
    }
  }
  // AVANT SES SOIXANTE-CINQ ANS, de 1948 à 1975 : la pension « est majorée, le
  // cas échéant, de moitié, sans que cette majoration puisse être supérieure à
  // 5.000 F par an, lorsque le conjoint à charge du titulaire n'est pas
  // bénéficiaire d'un avantage au titre d'une législation de sécurité sociale »
  // (loi n° 48-1306, nouvel article 68, § 2). Tout ou rien : des ressources
  // dites l'excluent.
  const avant = regle.avant_l_age ?? null;
  if (avant !== null && ressources <= 0.0) {
    const debut = conjoint.mariage <= dateEffet ? dateEffet : moisSuivant(conjoint.mariage);
    const servie = Math.min(Number(avant.part) * pension, Number(avant.plafond));
    if (debut < ouverte && servie > 0.0) {
      etapes = [[debut, servie], ...etapes];
    }
  }
  return etapes.some(([, servie]) => servie > 0.0) ? etapes : [];
}

/** La fiche de la majoration du commerçant dont le conjoint a l'âge. */
export const FICHE_DES_CONJOINTS_COMMERCANTS = "organic_conjoints_prestations";

/**
 * La majoration de la pension alignée du commerçant, ouverte à sa date d'effet
 * par son conjoint de soixante-cinq ans (soixante s'il est inapte), de 1973 à
 * 2003 : 50 % (règlement approuvé le 12 janvier 1976, article 2), puis 25 % à
 * 50 % selon la durée (règlement approuvé le 29 décembre 1998, article 2) ;
 * le mariage de deux ans, et, sans quinze ans de cotisations, les avantages
 * du conjoint déduits (décret n° 66-248, articles 21 et 22). Celle qui
 * s'ouvrirait après la date d'effet n'est pas servie. Le montant, en euros
 * de la date d'effet, et son taux ; null sans elle.
 */
export function majorationDesConjointsCommercants(moteur, carriere, dateEffet, pension,
  trimestresParRegime, deduite = 0.0) {
  const regle = moteur.fichesDatees.regle(FICHE_DES_CONJOINTS_COMMERCANTS, dateEffet);
  const conjoint = carriere.conjoint;
  if (!regle || !regle.existe || conjoint === null || conjoint === undefined
      || !conjoint.naissance || !(pension > 0.0)) {
    return null;
  }
  const naissance = String(conjoint.naissance);
  const anneeMoisJour = naissance.length === 4 ? `${naissance}-01-01`
    : naissance.length === 7 ? `${naissance}-01` : naissance;
  const plus = (jour, annees) => `${String(Number(jour.slice(0, 4)) + annees)
    .padStart(4, "0")}${jour.slice(4)}`;
  const invalidite = conjoint.invalidite ?? null;
  const aLAge = (age) => moisSuivant(plus(anneeMoisJour, age)) <= dateEffet;
  const inapte = !aLAge(Number(regle.age)) && invalidite !== null
    && String(invalidite) <= dateEffet;
  if (!aLAge(Number(inapte ? regle.age_inapte : regle.age))) {
    return null;
  }
  if (conjoint.mariage && plus(String(conjoint.mariage).padEnd(10, "-01").slice(0, 10),
    Number(regle.mariage_minimal_annees)) > dateEffet) {
    return null;
  }
  let trimestres = 0;
  for (const code of regle.regimes_de_duree) trimestres += trimestresParRegime.get(code) ?? 0;
  let taux = Number(regle.taux ?? 0.0);
  if (regle.bareme) {
    const b = regle.bareme;
    taux = Math.min(Number(b.taux_maximum), Number(b.taux_minimum)
      + Number(b.par_trimestre_au_dela) * Math.max(0, trimestres - Number(b.jusqu_a_trimestres)));
  }
  let montant = taux * pension - deduite;
  if (trimestres < Number(regle.cumul_libre_trimestres)) {
    montant -= Number(conjoint.ressources ?? 0.0);
  }
  return montant > 0.0 ? { montant, taux, inapte } : null;
}

/**
 * Les plafonds de la pension majorée pour enfants qui valent à la date d'effet :
 * celui de L. 18, aux régimes du code des pensions, et celui que d'autres
 * règlements spéciaux écrivent de même ; chacun, ses paramètres, qui nomment les
 * régimes qu'il borne, et ce que le détail en dit. Un plafond ou une surcote que
 * le moteur ne connaît pas l'arrête.
 */
export function plafondsDeLaMajoration(moteur, carriere) {
  const plafonds = [];
  for (const [fiche, borne] of [
    [FICHE_DU_PLAFOND_L18, "bornée au traitement dans la fonction publique"],
    ...liquider.FICHES_DU_PLAFOND_DES_REGIMES_SPECIAUX.map(
      (fiche) => [fiche, "bornée au salaire de la pension dans un régime spécial"]),
  ]) {
    const version = moteur.fichesDatees.version(
      fiche, dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET);
    if (version === null || !version.parametres.existe) {
      continue;
    }
    const parametres = version.parametres;
    if (!PLAFONDS_DE_L18.includes(parametres.plafond)) {
      throw new Error(`${fiche}.${version.id} : plafond inconnu, `
        + `${JSON.stringify(parametres.plafond)}`);
    }
    if (!SURCOTES_DE_L18.includes(parametres.surcote)) {
      throw new Error(`${fiche}.${version.id} : surcote inconnue, `
        + `${JSON.stringify(parametres.surcote)}`);
    }
    plafonds.push({ ...parametres, borne });
  }
  return plafonds;
}

/**
 * L'âge auquel chaque régime compte l'enfant dans sa majoration, à la date d'effet,
 * et le jour où il la commence : une `Map` du régime à `{age_de_l_enfant, commence}`.
 * Un régime absent compte l'enfant dès sa naissance.
 */
export function agesDesEnfants(moteur, carriere) {
  const version = moteur.fichesDatees.version(FICHE_DU_DEBUT_DE_LA_MAJORATION,
    dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET);
  const ages = new Map();
  for (const regle of version?.parametres.ages ?? []) {
    if (!DEBUTS_DE_LA_MAJORATION.includes(regle.commence)) {
      throw new Error(`${FICHE_DU_DEBUT_DE_LA_MAJORATION}.${version.id} : début inconnu, `
        + `${JSON.stringify(regle.commence)}`);
    }
    for (const regime of regle.regimes) ages.set(regime, regle);
  }
  return ages;
}

/**
 * Le taux de la majoration au fil des âges des enfants, `[[jour, taux, attendu], ...]` :
 * celui de la date d'effet, où ne comptent que les enfants qui ont l'âge que leur régime
 * demande, puis celui de chaque jour où un autre l'atteint, ou voit son invalidité
 * reconnue là où elle le fait compter pour deux ; `attendu` dit lequel des deux.
 */
function tauxAuFilDesEnfants(regime, carriere, periode, { age_de_l_enfant: age, commence },
  dateEffet) {
  const compter = (jour) => {
    if (jour <= dateEffet) return dateEffet;
    return commence === "mois_suivant" ? moisSuivant(jour) : jour;
  };
  const regle = periode.majoration_enfant_invalide ?? null;
  const invalidites = regle === null ? []
    : carriere.invaliditesDesEnfantsAvant(regle.avant_l_age);
  const enfants = carriere.naissancesDesEnfants.map(([, naissance], rang) => {
    const compte = compter(plusAns(naissance, age));
    const invalide = invalidites[rang] ? compter(invalidites[rang]) : null;
    // L'invalidité ne le fait compter pour deux que s'il compte déjà.
    return { compte, invalide: invalide !== null && invalide < compte ? compte : invalide };
  });
  const jours = [...new Set([dateEffet, ...enfants.flatMap(
    ({ compte, invalide }) => (invalide === null ? [compte] : [compte, invalide]))])].sort();
  return jours.map((jour) => [jour, tauxDeCesEnfants(regime, carriere, periode,
    enfants.filter(({ compte }) => compte <= jour).length,
    enfants.filter(({ invalide }) => invalide !== null && invalide <= jour).length),
  enfants.some(({ compte }) => compte === jour) ? `à ses ${age} ans`
    : "une fois son invalidité reconnue"]);
}

/**
 * Ce que la majoration ajoute au départ, à chaque jour où un enfant se met à compter
 * (`a_venir` de l'avantage) : `[[date d'effet, []], [jour, [[régime, ajout], ...]], ...]`,
 * des `ajouts` de chaque pension, `[jour, rang, régime, ajout]`, dans l'ordre des jours.
 */
function etapesAVenir(dateEffet, ajouts) {
  const jours = [...new Set(ajouts.map(([jour]) => jour))].sort();
  return [[dateEffet, []], ...jours.map((jour) => {
    const servis = new Map();
    for (const [depuis, rang, code, ajout] of ajouts) {
      if (depuis <= jour) servis.set(rang, [code, ajout]);
    }
    return [jour, [...servis.values()]];
  })];
}

/** Le mois d'un jour (AAAA-MM-JJ), en lettres. */
const moisDuJour = (jour) => String(
  new DateMois(Number(jour.slice(0, 4)), Number(jour.slice(5, 7))));

/** Le détail de la majoration d'un départ où aucun enfant ne compte encore. */
const RIEN_AU_DEPART = "rien au départ";

/**
 * Le détail de `majoration` quand un enfant n'y compte qu'après la date d'effet : ce
 * qu'en disent à `quand` les `servies`, celles de chaque départ (`details`, étape par
 * étape), puis son montant entier à chaque étape qui reste, avec les plafonds et l'âge
 * attendu.
 */
export function detailAuFil(servies, majoration, quand) {
  const somme = (parts) => parts.reduce((total, [, part]) => total + part, 0.0);
  const auJour = servies.map(({ details }) => etapeAu(details, quand));
  const textes = new Set(auJour);
  if (majoration.montant > 0.0) textes.delete(RIEN_AU_DEPART);
  const suites = [];
  let precedente = somme(etapeAu(majoration.a_venir, quand));
  for (const [jour, parts] of majoration.a_venir) {
    if (jour > quand && somme(parts) !== precedente) {
      precedente = somme(parts);
      suites.push(`dès ${moisDuJour(jour)}, `
        + `${formatFixe(somme(partsDeLaMajoration([majoration], jour)), 2, true)} €`);
    }
  }
  if (suites.length > 0) {
    const bornes = new Set(servies.flatMap((servie, rang) => (
      auJour[rang] === RIEN_AU_DEPART ? servie.bornes : [])));
    const attendus = [...new Set(servies.flatMap((servie) => servie.attendus))]
      .sort((a, b) => a.localeCompare(b, "fr", { numeric: true }));
    textes.add([`${suites.join(", puis ")} par an en euros du départ`, ...bornes,
      `l'enfant ne comptant qu'${attendus.join(" ou ")}`].join(", "));
  }
  return [...textes].join(" ; ");
}

/**
 * La majoration pour enfants d'une pension du code des pensions ou d'un régime
 * spécial, sous son plafond (L. 18, V) : elle cède seule, la pension jamais ;
 * hors du plafond, la pension se compare au traitement sans sa surcote, servie
 * au-delà. Voir `majoration_sous_le_traitement` du Python.
 */
export function majorationSousLeTraitement(montant, majoration, traitement, surcote,
  horsDuPlafond) {
  const base = horsDuPlafond ? montant - surcote : montant;
  return Math.max(0.0, Math.min(majoration, traitement - base));
}

/**
 * La majoration pour enfants que `code` sert à cette pension au départ, sous le
 * salaire qui l'a liquidée quand son règlement la borne (`plafondsDeLaMajoration`).
 */
function majorationBornee(moteur, carriere, code, montant, [traitement, surcote]) {
  const regime = moteur.catalogue.obtenir(code);
  const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
  if (!periode?.avantages_non_contributifs.includes("majoration_enfants")) {
    return 0.0;
  }
  const majoration = montant * tauxDeSesEnfants(regime, carriere, periode);
  const plafond = plafondsDeLaMajoration(moteur, carriere).find((p) => p.regimes.includes(code));
  return plafond ? majorationSousLeTraitement(montant, majoration, traitement, surcote,
    plafond.surcote === "hors_du_plafond") : majoration;
}

/**
 * Ce que la réversion du régime des non-salariés agricoles sert par an à
 * l'assuré au mois `mois` (DateMois) : son montant de départ, déclaré,
 * revalorisé comme les pensions de base, hors la revalorisation du jour où elle
 * commence ; `[montant, fiabilité]`, ou null quand elle n'a pas commencé ou que
 * l'assuré n'en déclare pas. Voir `reversion_agricole_servie` du Python.
 */
export function reversionAgricoleServie(moteur, carriere, mois) {
  const reversion = carriere.reversionAgricole;
  if (reversion === null || reversion.debut.rang > mois.rang) {
    return null;
  }
  const premier = (date) => `${String(date.annee).padStart(4, "0")}-`
    + `${String(date.mois).padStart(2, "0")}-01`;
  const [coefficient, fiabilite] = moteur.revalorisationsPensions.generale(
    premier(reversion.debut), premier(mois), false, reversion.mensuel);
  return [reversion.mensuel * MOIS_PAR_AN * coefficient, fiabilite];
}

/**
 * Ce que la pension majorée de référence (PMR) ajoute à la pension de base des
 * non-salariés agricoles ; null quand elle n'y ajoute rien. La PMR de la date
 * d'effet au prorata de la durée sur DR, au taux plein, comparée avant surcote
 * et sans la majoration pour enfants, écrêtée de ce que `ressources` — toutes
 * les pensions et majorations pour enfants — dépassent du plafond ; la
 * réversion du régime que l'assuré déclare s'ajoute aux deux, et porte, de 2009
 * à 2021, toutes ses périodes au montant entier. Voir `pension_majoree` du
 * Python. Une pension déjà liquidée passe, dans `options`,
 * la `regle` des pensions qu'elle sert, le jour `quand` (DateMois) des montants,
 * `tauxPleinRequis` et `surcoteComprise`.
 */
export function pensionMajoree(moteur, carriere, eligible, pension, ressources,
  { quand = null, regle = null, tauxPleinRequis = true, surcoteComprise = false } = {}) {
  if (regle === null) {
    regle = moteur.pensionMajoreeReference.regle(dateDEffet(carriere));
  }
  if (!regle.existe || (tauxPleinRequis && !eligible.tauxPlein) || pension.montant <= 0.0) {
    return null;
  }
  const duree = eligible.duree + (regle.majorations_de_duree ? eligible.enfants : 0);
  // Les trimestres des enfants que le régime porte comptent toujours pour la durée exigée, « sauf
  // en ce qui concerne la majoration [...] prévue à l'article L. 351-4 » (D. 732-109) ; ceux des
  // années au foyer, et des enfants que le régime général porte avec elles, à celle des seules
  // pensions prises avant 2002 (même article, 1°).
  const auFoyer = tauxPleinRequis ? 0 : eligible.auFoyer ?? 0;
  if (eligible.duree + (eligible.enfants ?? 0) + auFoyer < (regle.duree_minimale ?? 0)) {
    return null;
  }
  const annee = quand === null ? carriere.anneeLiquidation : quand.annee;
  const mois = quand === null ? carriere.moisLiquidation : quand.mois;
  const lu = moteur.pensionMajoreeReference.montant(regle.montant, annee, mois);
  if (lu === null) {
    return null;
  }
  const entiere = lu[0];
  let fiabilite = lu[1];
  const retenue = Math.min(duree, eligible.reference);
  const servie = reversionAgricoleServie(moteur, carriere, new DateMois(annee, mois));
  let reversion = 0.0;
  if (servie !== null) {
    reversion = servie[0];
    fiabilite = Math.min(fiabilite, servie[1]);
  }
  // De 2009 à 2021, PMR = PMR1 × DM1 / DR + PMR2 × DM2 / DR : DM1, les
  // périodes de chef et celles du collaborateur de 1999 à 2008 qui a
  // régularisé sa situation, retenues en priorité ; DM2, les autres du conjoint
  // collaborateur et de l'aide familial, et, jusqu'en 2010, celles du chef qui
  // ne l'a pas été dix-sept ans et demi (D. 732-110, II, 1°, 3° et 4° ;
  // D. 732-111). Le 2° porte dans DM1 toutes les périodes de qui déclare une
  // réversion du régime, ouverte au mois des montants, nulle ou non.
  let reduite = null;
  let dureeReduite = 0;
  if (regle.montant_reduit) {
    const luReduite = moteur.pensionMajoreeReference.montant(regle.montant_reduit, annee, mois);
    if (luReduite === null) {
      return null;
    }
    reduite = luReduite[0];
    fiabilite = Math.min(fiabilite, luReduite[1]);
    if (servie === null) {
      const chef = eligible.chef >= (regle.seuil_chef ?? 0) ? eligible.chef : 0;
      dureeReduite = retenue - Math.min(chef + (eligible.collaborateurRegularise ?? 0), retenue);
    }
  }
  const pmr = (entiere * (retenue - dureeReduite) + (reduite ?? 0.0) * dureeReduite)
    / eligible.reference;
  const avant = Math.max(0.0, pmr - pension.montant / (surcoteComprise ? 1.0 : eligible.surcote)
    - reversion);
  if (avant <= 0.0) {
    return null;
  }
  let plafond;
  let fiabilitePlafond;
  if (regle.plafond === "minimum_contributif") {
    [, , plafond, fiabilitePlafond] = moteur.minimumContributif.valeurs(annee, mois);
  } else {
    [plafond, fiabilitePlafond] = moteur.pensionMajoreeReference.montant(
      regle.plafond, annee, mois);
  }
  return {
    entiere, duree: retenue, reference: eligible.reference, avantEcretement: avant,
    complement: Math.max(0.0, Math.min(avant, plafond - ressources - reversion)),
    plafond, fiabilite: Math.min(fiabilite, fiabilitePlafond), reduite, dureeReduite,
    reversion,
  };
}

/**
 * La fiche des plans de revalorisation de 1997 à 2008, et les minima qu'une
 * version peut nommer outre un nombre de points. Voir le Python.
 */
export const FICHE_DE_LA_MAJORATION_PROPORTIONNELLE = "majoration_retraite_proportionnelle";
export const MINIMA_DE_LA_MAJORATION_PROPORTIONNELLE = [
  "minimum_vieillesse_personne_seule", "differentiel_du_couple"];
export const ANNEES_DE_CHEF_DU_MINIMUM = 17.5;
export const ANNEES_DU_MINIMUM_AU_PLUS = 37.5;
export const ANNEES_SANS_MINORATION = 22.5;
export const PLANCHER_DES_POINTS_D_UNE_ANNEE = 16.0;
export const POINTS_D_UNE_ANNEE_DE_CONJOINT = 16.0;
export const CONJOINTS_DEPUIS = "1998-01-01";
export const PLANS_DE_2002 = "2002-01-01";
/**
 * Une pension prise avant n'a pas de minimum à la liquidation : les plans la
 * révisent depuis 1997, sur la durée de chef que ses points au compte, divisés
 * par seize, reconstituent. Voir `PLANS_DE_1997` du Python.
 */
export const PLANS_DE_1997 = "1997-01-01";
export const POINTS_D_UNE_ANNEE_RECONSTITUEE = 16.0;
/**
 * Les réversions du régime entrées en jouissance avant le 1er janvier de cette
 * année restent sous L. 732-46. Voir `REVERSIONS_DE_L_732_41_DEPUIS` du Python.
 */
export const REVERSIONS_DE_L_732_41_DEPUIS = 1995;

/**
 * Si l'assuré est titulaire, au mois `mois` (DateMois), d'une réversion du
 * régime : déclarée, ouverte, d'un montant non nul. Voir
 * `_titulaire_d_une_reversion` du Python.
 */
function titulaireDUneReversion(carriere, mois) {
  const reversion = carriere.reversionAgricole;
  return reversion !== null && reversion.debut.rang <= mois.rang && reversion.mensuel > 0.0;
}

/**
 * Le nombre minimal annuel moyen de points, figé, de qui peut bénéficier de la
 * revalorisation de la majoration forfaitaire de sa réversion d'avant 1995 :
 * vingt points aux pensions prises avant 1997, 26,933 à celles prises de 1997
 * à 2001 ; null pour un autre. Voir `_minimum_du_veuf` du Python.
 */
function minimumDuVeuf(regle, carriere, eligible, avant1997) {
  const veuf = regle.reversion_d_avant_1995;
  const reversion = carriere.reversionAgricole;
  if (!veuf || reversion === null || reversion.mensuel <= 0.0
      || reversion.debut.annee >= REVERSIONS_DE_L_732_41_DEPUIS) {
    return null;
  }
  const fixe = avant1997 ? veuf.minimum_points_avant_1997 : veuf.minimum_points;
  const agricole = eligible.duree / 4.0;
  if (fixe === null || fixe === undefined || (agricole < veuf.duree_minimale && (
    veuf.duree_minimale_des_conjoints === null || veuf.duree_minimale_des_conjoints === undefined
      || agricole < veuf.duree_minimale_des_conjoints
      || (eligible.conjointAvant1999 ?? 0) / 4.0 < veuf.annees_de_conjoint
      || !carriere.lignes.every((ligne) => Object.hasOwn(AFFILIATIONS_AGRICOLES,
        ligne.affiliation))))) {
    return null;
  }
  return Number(fixe);
}

/** L'année d'effet des revalorisations des conjoints. Voir le Python. */
function anneeDEffetDesConjoints(dateEffet) {
  const annee = Number(dateEffet.slice(0, 4));
  return dateEffet.slice(5) === "01-01" ? annee - 1 : annee;
}

/**
 * Les années de conjoint et d'aide familial que les plans revalorisent, et les
 * points qu'elles ajoutent au minimum annuel `minimum` (B, ou C ; de 1998 à
 * 2001, le nombre du décret) ; [0, 0] quand rien. Voir `_points_des_conjoints`
 * du Python.
 */
function pointsDesConjoints(regle, carriere, eligible, dateEffet, minimum) {
  const conjoints = regle.conjoints;
  if (!conjoints || dateEffet < CONJOINTS_DEPUIS) {
    return [0.0, 0.0];
  }
  const chef = eligible.chef / 4.0;
  const agricole = eligible.duree / 4.0;
  const avant = (eligible.conjointAvant1999 ?? 0) / 4.0;
  const depuis = (eligible.collaborateurRegularise ?? 0) / 4.0;
  if (avant + depuis <= 0.0) {
    return [0.0, 0.0];
  }
  let minoration = 0.0;
  if (dateEffet < PLANS_DE_2002) {
    // Pas à qui est titulaire d'une réversion du régime à la date d'effet
    // (D. 732-118).
    if (titulaireDUneReversion(carriere, carriere.dateLiquidation)) {
      return [0.0, 0.0];
    }
    const anciens = conjoints.pensions_prises_avant_2002;
    let requise = anciens.duree_minimale;
    let plafonnee = false;
    if (anciens.duree_minimale_des_conjoints !== null
        && anciens.duree_minimale_des_conjoints !== undefined
        && avant + depuis >= anciens.annees_de_conjoint
        && carriere.lignes.every((ligne) => Object.hasOwn(AFFILIATIONS_AGRICOLES,
          ligne.affiliation))) {
      requise = Math.min(requise, anciens.duree_minimale_des_conjoints);
      plafonnee = agricole < anciens.duree_minimale;
    }
    if (agricole < requise) {
      return [0.0, 0.0];
    }
    const manque = Math.max(0.0, ANNEES_DU_MINIMUM_AU_PLUS - agricole);
    if (anciens.minorations) {
      const coefficients = plafonnee
        ? anciens.minorations.slice(0, anciens.minorations_des_conjoints_au_plus)
        : anciens.minorations;
      coefficients.forEach((coefficient, rang) => {
        if (manque > rang) {
          minoration += coefficient * Math.min(1.0, manque - rang);
        }
      });
    } else if (anciens.minoration_par_annee) {
      minoration = anciens.minoration_par_annee * manque;
    }
  } else if (!eligible.tauxPlein || agricole < ANNEES_DE_CHEF_DU_MINIMUM) {
    return [0.0, 0.0];
  }
  const an = anneeDEffetDesConjoints(dateEffet);
  let restant = Math.max(0.0, ANNEES_DU_MINIMUM_AU_PLUS
    - Math.min(chef, ANNEES_DU_MINIMUM_AU_PLUS));
  const retenuesDepuis = Math.min(depuis, restant);
  restant -= retenuesDepuis;
  const retenuesAvant = Math.max(0.0, Math.min(
    avant - Math.max(0, an - liquider.ANNEE_DU_CONJOINT_COLLABORATEUR),
    ANNEES_DU_MINIMUM_AU_PLUS - Math.max(0, an - 1998), restant));
  const annees = retenuesDepuis + retenuesAvant;
  const points = Math.max(0.0, minimum - POINTS_D_UNE_ANNEE_DE_CONJOINT) * annees
    * Math.max(0.0, 1.0 - minoration);
  return points > 0.0 ? [annees, points] : [0.0, 0.0];
}

/**
 * Pour chacune des années de l'écart `manque`, son coefficient ; la fraction
 * d'année manquante, au prorata. Voir `_minoration_des_annees` du Python.
 */
function minorationDesAnnees(coefficients, manque) {
  let taux = 0;
  (coefficients ?? []).forEach((coefficient, rang) => {
    if (manque > rang) {
      taux += coefficient * Math.min(1.0, manque - rang);
    }
  });
  return taux;
}

/**
 * La révision d'une pension de chef prise avant 1997 : [n, d, points ajoutés,
 * minorés, avant la part servie], ou null quand elle ne s'ouvre pas. Voir
 * `_points_d_avant_1997` du Python.
 */
function pointsDAvant1997(avant1997, points, agricole, minimum) {
  if (agricole < avant1997.duree_minimale) {
    return null;
  }
  let reconstituee = points / POINTS_D_UNE_ANNEE_RECONSTITUEE;
  if (reconstituee > agricole) {
    reconstituee = Math.min(agricole, avant1997.duree_ramenee_au_plus || agricole);
  }
  if (reconstituee < ANNEES_DE_CHEF_DU_MINIMUM) {
    return null;
  }
  const moyenne = points / reconstituee;
  const duree = Math.min(reconstituee, ANNEES_DU_MINIMUM_AU_PLUS);
  const manque = Math.max(0.0, ANNEES_DU_MINIMUM_AU_PLUS - agricole);
  const deLaDuree = avant1997.minorations && avant1997.minorations.length
    ? minorationDesAnnees(avant1997.minorations, manque)
    : (avant1997.minoration_par_annee || 0.0) * manque;
  const taux = Math.max(minorationDesAnnees(avant1997.minorations_du_chef,
    ANNEES_SANS_MINORATION - reconstituee), deLaDuree);
  return [moyenne, duree, Math.max(0.0, minimum - moyenne) * duree * Math.max(0.0, 1.0 - taux)];
}

/**
 * La valeur du point des non-salariés agricoles, celle d'une année de la durée
 * requise `requis`, la retraite forfaitaire d'une carrière complète au jour
 * `quand` (DateMois) de l'année `an`, et leur fiabilité ; null sans valeur du
 * point. Voir `_service_et_forfait` du Python.
 */
function serviceEtForfait(moteur, periode, regime, requis, quand, an) {
  let valeur = liquider.valeurDuPoint(moteur, periode.points_de ?? regime, quand);
  if (valeur === null && periode.valeur_point_euros !== null
      && periode.valeur_point_euros !== undefined) {
    valeur = [liquider.valeurPointFiche(moteur, periode, an), Fiabilite.MOYENNE];
  }
  if (valeur === null || valeur[0] <= 0.0) {
    return null;
  }
  // La retraite forfaitaire de la liquidation (`forfaitAgricoleEntier`).
  const [forfait, fiabiliteForfait] = liquider.forfaitAgricoleEntier(
    moteur, periode, an, quand.annee === an ? quand.mois : 1);
  return [valeur[0], valeur[0] * (requis > 0 ? 37.5 / (requis / 4.0) : 1.0), forfait,
    fiabiliteForfait === null ? valeur[1] : Math.min(valeur[1], fiabiliteForfait)];
}

/**
 * La retraite proportionnelle de la liquidation : la pension avant surcote,
 * moins la part forfaitaire qu'elle porte, `forfait` au prorata de ses
 * `trimestres` hors ceux des années de chef à titre secondaire. Voir
 * `_retraite_proportionnelle` du Python.
 */
function retraiteProportionnelle(moteur, periode, carriere, eligible, pension, trimestres,
  requis, forfait) {
  const [proratisation] = liquider.dureeProratisation(moteur, periode, carriere, requis);
  const auForfait = Math.min(Math.max(0, trimestres - (eligible.horsForfait ?? 0)),
    proratisation);
  const partForfaitaire = proratisation > 0 ? forfait * auForfait / proratisation : 0.0;
  return Math.max(0.0, pension.montant / eligible.surcote - partForfaitaire);
}

/** Les points qu'une année de chef à titre secondaire sans forfait retranche
 * des points au compte (D. 732-110, III). Voir le Python. */
export const POINTS_D_UNE_ANNEE_SECONDAIRE = 15.0;

/**
 * La durée de chef d'une pension prise avant 1997, en trimestres, que la
 * pension majorée de référence retient : les points au compte, moins quinze
 * par année de chef à titre secondaire sans le forfait, divisés par seize,
 * ramenés à la durée agricole quand ils la dépassent, DR au plus ; null pour
 * une autre. Voir `duree_de_chef_reconstituee` du Python.
 */
export function dureeDeChefReconstituee(moteur, carriere, eligible, pension, trimestres) {
  const dateEffet = dateDEffet(carriere);
  if (dateEffet === null || dateEffet >= PLANS_DE_1997 || pension.montant <= 0.0) {
    return null;
  }
  const periode = periodeDeLiquidation(moteur.catalogue.obtenir(pension.regime),
    carriere.dateLiquidation);
  if (periode === null || periode.pension_forfaitaire_annuelle === null
      || periode.pension_forfaitaire_annuelle === undefined) {
    return null;
  }
  const [requis] = ouvrir.dureeRequise(moteur, periode, carriere);
  const lus = serviceEtForfait(moteur, periode, pension.regime, requis,
    carriere.dateLiquidation, carriere.anneeLiquidation);
  if (lus === null) {
    return null;
  }
  const points = retraiteProportionnelle(moteur, periode, carriere, eligible, pension,
    trimestres, requis, lus[2]) / lus[0]
    - POINTS_D_UNE_ANNEE_SECONDAIRE * (eligible.anneesHorsForfait ?? 0);
  let reconstituee = 4.0 * Math.max(0.0, points) / POINTS_D_UNE_ANNEE_RECONSTITUEE;
  if (reconstituee > eligible.duree) {
    reconstituee = Math.min(eligible.duree, eligible.reference);
  }
  return reconstituee;
}

/** Le détail de la majoration. Voir `detail_des_plans` du Python. */
export function detailDesPlans(plans) {
  const parties = [];
  if (plans.duree > 0.0) {
    parties.push(`(${formatFixe(plans.minimum, 3)} - ${formatFixe(plans.moyenne, 3)})`
      + ` × ${plans.duree} ans de chef`);
  }
  if (plans.conjointPoints > 0.0) {
    parties.push(`(${formatFixe(plans.conjointMinimum, 3)} - ${POINTS_D_UNE_ANNEE_DE_CONJOINT})`
      + ` × ${plans.conjointAnnees} ans de conjoint`);
  }
  return `${formatFixe(plans.points, 2, true)} points : ${parties.join(" + ")}`;
}

/**
 * Le minimum vieillesse d'une personne seule (MV1), ou l'écart entre celui d'un
 * couple et celui d'une personne seule (MV2), au 1er janvier de `annee`. Voir
 * `_minimum_vieillesse` du Python.
 */
function minimumVieillesse(moteur, nom, annee) {
  const etages = moteur.minimumVieillesse.deuxEtages(annee);
  if (etages !== null) {
    const seule = etages.avts + etages.supplementaire;
    if (nom === "minimum_vieillesse_personne_seule") {
      return [seule, etages.fiabilite];
    }
    if (etages.supplementaireMenage === null || etages.supplementaireMenage === undefined) {
      return null;
    }
    return [2 * etages.avts + etages.supplementaireMenage - seule, etages.fiabilite];
  }
  const seule = moteur.minimumVieillesse.plafond(annee);
  if (seule === null) {
    return null;
  }
  if (nom === "minimum_vieillesse_personne_seule") {
    return seule;
  }
  const couple = moteur.minimumVieillesse.plafondCouple(annee);
  if (couple === null) {
    return null;
  }
  return [couple[0] - seule[0], Math.min(seule[1], couple[1])];
}

/**
 * Le minimum de pension ANNUEL de la SNCF à la date d'effet `annee` et `mois`,
 * et sa fiabilité, `[montant, fiabilité]` : l'ancre de l'année que le décret
 * n° 2008-639 écrit (article 15, IV), revalorisée depuis le 31 décembre de la
 * sienne comme les pensions de l'État (article 30) ; `null` avant le 1er
 * juillet 2008. Voir `minimum_de_pension_sncf` du Python.
 */
export function minimumDePensionSncf(moteur, annee, mois) {
  const ancre = moteur.reversions.minimumPensionSncf(annee);
  if (ancre === null) {
    return null;
  }
  const [depuis, montant, fiabilite] = ancre;
  const [coefficient, fiabiliteDuCoefficient] = moteur.revalorisationsPensions.generale(
    `${String(depuis).padStart(4, "0")}-12-31`,
    `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`,
    false, montant / 12);
  return [montant * coefficient, Math.min(fiabilite, fiabiliteDuCoefficient)];
}

/**
 * Ce que les plans de revalorisation ajoutent à la retraite proportionnelle
 * d'un chef d'exploitation parti de 1997 à 2008 ; null quand ils n'y ajoutent
 * rien : P = (A - n) × DCE, minoré sous vingt-deux ans et demi de 1997 à 2000
 * et réduit à la part servie. `quand` (AAAA-01-01), la révision d'une pension
 * déjà liquidée : la règle des pensions dues cette année-là, A aux montants du
 * 1er janvier, n celui de la liquidation ; celle d'une pension prise avant
 * 1997, `pensions_prises_avant_1997` (`pointsDAvant1997`). La réversion du
 * régime : le minimum figé du veuf d'avant 1995 (`minimumDuVeuf`), les points
 * des conjoints refusés au titulaire d'une réversion à la date d'effet, et
 * plafonnés quand elle vient après. Voir `majoration_retraite_proportionnelle`
 * du Python.
 */
export function majorationRetraiteProportionnelle(moteur, carriere, eligible, pension,
  trimestres, quand = null) {
  const dateEffet = dateDEffet(carriere);
  if (dateEffet === null || pension.montant <= 0.0) {
    return null;
  }
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_MAJORATION_PROPORTIONNELLE,
    quand ?? dateEffet);
  if (!regle || !regle.existe || trimestres <= 0) {
    return null;
  }
  let avant1997 = null;
  if (dateEffet < PLANS_DE_1997) {
    avant1997 = regle.pensions_prises_avant_1997 ?? null;
    if (quand === null || !avant1997) {
      return null;
    }
  }
  const periode = periodeDeLiquidation(moteur.catalogue.obtenir(pension.regime),
    carriere.dateLiquidation);
  if (periode === null || periode.pension_forfaitaire_annuelle === null
      || periode.pension_forfaitaire_annuelle === undefined) {
    return null;
  }
  const annee = carriere.anneeLiquidation;
  const chef = eligible.chef / 4.0;
  const agricole = eligible.duree / 4.0;
  let reduit = regle.minimum_reduit;
  if (reduit && dateEffet < String(regle.minimum_reduit_depuis ?? dateEffet)) {
    reduit = null;
  }
  // Les années de chef, au taux plein ; celles de conjoint, selon la règle de
  // leur date d'effet (`pointsDesConjoints`) ; la révision d'une pension prise
  // avant 1997 ne veut pas le taux plein.
  let minimumNomme = null;
  let chefOuvert = eligible.tauxPlein;
  if (avant1997 !== null) {
    minimumNomme = avant1997.minimum;
    chefOuvert = true;
  } else if (chefOuvert && chef >= ANNEES_DE_CHEF_DU_MINIMUM) {
    minimumNomme = regle.minimum;
  } else if (chefOuvert && reduit && chef > 0.0 && agricole >= ANNEES_DE_CHEF_DU_MINIMUM) {
    minimumNomme = reduit;
  } else {
    chefOuvert = false;
  }
  if (!chefOuvert && !regle.conjoints) {
    return null;
  }
  const fige = chefOuvert && dateEffet < PLANS_DE_2002
    ? minimumDuVeuf(regle, carriere, eligible, avant1997 !== null) : null;
  const [requis] = ouvrir.dureeRequise(moteur, periode, carriere);
  const lus = serviceEtForfait(moteur, periode, pension.regime, requis,
    carriere.dateLiquidation, annee);
  if (lus === null) {
    return null;
  }
  const [pointAuDepart, service, forfait] = lus;
  let fiabilite = lus[3];
  let point = lus[0];
  let serviceServi = service;
  let forfaitServi = forfait;
  let anServi = annee;
  if (quand !== null) {
    anServi = Number(quand.slice(0, 4));
    const servis = serviceEtForfait(moteur, periode, pension.regime, requis,
      new DateMois(anServi, 1), anServi);
    if (servis === null) {
      return null;
    }
    [point, serviceServi, forfaitServi] = servis;
    fiabilite = Math.min(fiabilite, servis[3]);
  }
  // Le nombre minimal annuel moyen de points que `nomme` désigne.
  const minimumDe = (nomme) => {
    if (!MINIMA_DE_LA_MAJORATION_PROPORTIONNELLE.includes(nomme)) {
      throw new Error(`${FICHE_DE_LA_MAJORATION_PROPORTIONNELLE} : minimum `
        + `'${nomme}' inconnu`);
    }
    const lu = minimumVieillesse(moteur, nomme, anServi);
    if (lu === null) {
      return null;
    }
    return [(lu[0] - forfaitServi) / (ANNEES_DU_MINIMUM_AU_PLUS * point), lu[1]];
  };
  let conjointMinimum = 0.0;
  let conjointAnnees = 0.0;
  let conjointPoints = 0.0;
  const conjoints = regle.conjoints;
  if (conjoints) {
    // Le nombre de points que fixe le décret des pensions dues de 1998 à
    // 2001 ; depuis 2002, B au minimum du couple.
    const lu = conjoints.minimum_points !== null && conjoints.minimum_points !== undefined
      ? [Number(conjoints.minimum_points), fiabilite]
      : minimumDe(conjoints.minimum);
    if (lu !== null) {
      [conjointAnnees, conjointPoints] = pointsDesConjoints(
        regle, carriere, eligible, dateEffet, lu[0]);
      if (conjointPoints > 0.0) {
        conjointMinimum = lu[0];
        fiabilite = Math.min(fiabilite, lu[1]);
      }
    }
  }
  // La réversion obtenue après la date d'effet d'une pension prise avant 2002
  // plafonne ses points, depuis l'année qui suit, au niveau de l'année où elle
  // a pris effet (L. 732-54-2, II).
  const reversion = carriere.reversionAgricole;
  if (conjointPoints > 0.0 && quand !== null && dateEffet < PLANS_DE_2002
      && reversion !== null && reversion.mensuel > 0.0
      && carriere.dateLiquidation.rang < reversion.debut.rang
      && reversion.debut.annee < anServi) {
    const atteint = majorationRetraiteProportionnelle(moteur, carriere, eligible, pension,
      trimestres, reversion.debut.annee <= annee ? null
        : `${String(reversion.debut.annee).padStart(4, "0")}-01-01`);
    if (atteint === null || atteint.conjointPoints <= 0.0) {
      conjointMinimum = 0.0;
      conjointAnnees = 0.0;
      conjointPoints = 0.0;
    } else if (atteint.conjointPoints < conjointPoints) {
      conjointMinimum = atteint.conjointMinimum;
      conjointAnnees = atteint.conjointAnnees;
      conjointPoints = atteint.conjointPoints;
      fiabilite = Math.min(fiabilite, atteint.fiabilite);
    }
  }
  if (!chefOuvert) {
    if (conjointPoints <= 0.0) {
      return null;
    }
    return {
      minimum: 0.0, moyenne: 0.0, duree: 0.0, points: conjointPoints,
      complement: conjointPoints * serviceServi, fiabilite,
      conjointMinimum, conjointAnnees, conjointPoints,
    };
  }
  let minimum;
  if (fige !== null) {
    minimum = fige;
  } else if (minimumNomme === null || minimumNomme === undefined) {
    minimum = Number((avant1997 ?? regle).minimum_points);
  } else {
    const lu = minimumDe(minimumNomme);
    if (lu === null) {
      return null;
    }
    minimum = lu[0];
    fiabilite = Math.min(fiabilite, lu[1]);
  }
  // La retraite proportionnelle, en points de la liquidation par année
  // agricole, trente-sept et demie au plus.
  const proportionnelle = retraiteProportionnelle(moteur, periode, carriere, eligible, pension,
    trimestres, requis, forfait);
  let moyenne;
  let duree;
  let points;
  if (avant1997 !== null) {
    // Les points au compte, à la valeur du point de la liquidation.
    const revises = pointsDAvant1997(avant1997, proportionnelle / pointAuDepart, agricole,
      minimum);
    if (revises === null) {
      return null;
    }
    [moyenne, duree, points] = revises;
  } else {
    // « sur la période » de chef (D. 732-113) : sans les trimestres des enfants
    // ni les points qu'ils donnent.
    moyenne = Math.max(PLANCHER_DES_POINTS_D_UNE_ANNEE,
      (proportionnelle - (eligible.pensionDesEnfants ?? 0.0)) / service
        / Math.min((trimestres - (eligible.enfants ?? 0)) / 4.0, ANNEES_DU_MINIMUM_AU_PLUS));
    duree = Math.min(chef, ANNEES_DU_MINIMUM_AU_PLUS);
    points = Math.max(0.0, minimum - moyenne) * duree;
    if (regle.minorations && chef < ANNEES_SANS_MINORATION) {
      points *= Math.max(0.0, 1.0 - minorationDesAnnees(regle.minorations,
        ANNEES_SANS_MINORATION - chef));
    }
  }
  points *= regle.part_servie;
  if (points + conjointPoints <= 0.0) {
    return null;
  }
  return {
    minimum, moyenne, duree, points: points + conjointPoints,
    complement: (points + conjointPoints) * serviceServi, fiabilite,
    conjointMinimum, conjointAnnees, conjointPoints,
  };
}

/**
 * Les points de RCO que la formule du complément différentiel retranche depuis
 * novembre 2021, N : ceux des seules années de chef, à titre exclusif ou
 * principal, et secondaire depuis 2026, les points gratuits compris
 * (D. 732-166-4). Voir `points_rco_de_chef` du Python.
 */
export function pointsRcoDeChef(droits, carriere) {
  const acquis = droits.pointsAcquis.get(RCO) ?? 0.0;
  const gratuits = droits.gratuits.has(RCO) ? droits.gratuits.get(RCO)[0] : 0.0;
  let total = 0;
  let deChef = 0;
  for (const [code, annee, points] of droits.points) {
    if (code !== RCO) {
      continue;
    }
    total += points;
    const qualite = carriere.qualiteAgricole(annee);
    if (qualite === "chef"
        || (annee >= liquider.ANNEE_DU_TITRE_SECONDAIRE && qualite === "chef_secondaire")) {
      deChef += points;
    }
  }
  if (deChef >= total) {
    return acquis;
  }
  return gratuits + (acquis - gratuits) * deChef / total;
}

/**
 * Les points de RCO que le complément différentiel ajoute (L. 732-63) ; null
 * quand il n'en ajoute pas. La cible, un pourcentage de 1 820 SMIC nets
 * agricoles, la formule de D. 732-166-4 — une carrière complète jusqu'en
 * octobre 2021, différentielle depuis —, le plafond des pensions agricoles
 * (D. 732-166-5) et, depuis novembre 2021, celui de toutes les pensions
 * personnelles, `personnelles` ; des points arrondis à l'entier le plus
 * proche. Voir `complement_differentiel` du Python.
 */
export function complementDifferentiel(moteur, carriere, eligible, base, rco, pointsRco,
  valeurPoint, personnelles, quand = null, smicLu = null, pmrLu = null) {
  // `quand`, `smicLu` et `pmrLu` lisent la règle, le SMIC net agricole et la PMR
  // du 1er septembre 2023, pour une pension prise avant que le taux plein ouvre
  // depuis (`releverLesExploitants`).
  const dateEffet = dateDEffet(carriere);
  const regle = moteur.complementDifferentielRco.regle(quand ?? dateEffet);
  if (!regle.existe || valeurPoint <= 0.0) {
    return null;
  }
  // La durée de chef, DCE, ouvre et proratise ; la durée agricole, Dnsa, qui
  // compte aussi le conjoint collaborateur et l'aide familial, borne
  // (D. 732-166-1, II ; D. 732-166-5).
  const enfants = regle.majorations_de_duree ? eligible.enfants : 0;
  const duree = eligible.duree + enfants;
  const chef = eligible.chef + enfants;
  const ouvert = regle.condition === "taux_plein"
    ? eligible.tauxPlein : eligible.dureeRequiseAtteinte;
  if (chef < (regle.seuil_chef ?? 0) || !ouvert) {
    return null;
  }
  const annee = carriere.anneeLiquidation;
  const smic = smicLu ?? moteur.complementDifferentielRco.smicNet(annee);
  const pmr = pmrLu ?? moteur.pensionMajoreeReference.montant(
    moteur.pensionMajoreeReference.regle(dateEffet).montant || "pmr_chef",
    annee, regle.pmr_au_mois || 1);
  if (smic === null || pmr === null) {
    return null;
  }
  const [smicNet, fiabilite] = smic;
  const cible = regle.pourcentage * HEURES_DU_COMPLEMENT * smicNet;
  const retenue = Math.min(chef, eligible.reference);
  const prorata = retenue / eligible.reference;
  const formule = regle.formule === "carriere_complete"
    ? (cible - (pmr[0] + POINTS_D_UNE_CARRIERE_COMPLETE * valeurPoint)) * prorata
    : (cible - pmr[0]) * prorata - pointsRco * valeurPoint;
  let montant = Math.min(formule,
    cible * Math.min(duree, eligible.reference) / eligible.reference - (base + rco));
  if (regle.plafond_tous_regimes) {
    montant = Math.min(montant, cible - personnelles);
  }
  montant = Math.max(0.0, montant);
  const points = Math.floor(montant / valeurPoint + 0.5 + 1e-9);
  if (points <= 0) {
    return null;
  }
  return {
    pourcentage: regle.pourcentage, smicNet, cible, duree: retenue,
    reference: eligible.reference, points, valeurPoint, montant: points * valeurPoint,
    plafonne: montant < formule - 1e-9, fiabilite: Math.min(fiabilite, pmr[1]),
  };
}

/**
 * Première date d'effet, [année, mois], où la surcote s'AJOUTE au minimum
 * contributif au lieu d'entrer dans la pension qu'on lui compare : décret
 * n° 2008-1509, dernier alinéa de D. 351-2-1.
 */
const SURCOTE_AJOUTEE_AU_MINIMUM_DEPUIS = [2009, 4];

/**
 * La majoration au titre des périodes cotisées est-elle due ? Pas avant 2004,
 * sans condition jusqu'en mars 2009, à 120 trimestres cotisés tous régimes
 * depuis — l'AVPF et l'AVA comprises depuis septembre 2023. Voir
 * `majoration_ouverte` du Python.
 */
export function majorationOuverte(regle, cotises) {
  if (regle.majoration === "aucune") {
    return false;
  }
  const seuil = regle.seuil_trimestres_cotises;
  return seuil === null || seuil === undefined || cotises >= seuil;
}

/**
 * Les trimestres d'AVPF et d'AVA qui comptent parmi les 120 cotisés de la majoration depuis
 * le 1er septembre 2023, dans la limite de `plafond` : quatre par an au plus avec ceux que
 * l'assuré a cotisés, tous régimes confondus (circulaires Cnav n° 2009/17 et 2024/28).
 */
export function avpfRetenue(moteur, carriere, plafond) {
  if (!(plafond > 0)) {
    return 0;
  }
  const cotises = carriere.trimestresParAnnee(carriere.lignes.filter(
    (ligne) => ligneCotisee(moteur, carriere, ligne)
      && ligne.annee <= carriere.anneeLiquidation));
  return Math.min(plafond, trimestresAvpf(carriere, (annee) => cotises.get(annee) ?? 0));
}

/**
 * Le minimum auquel la pension d'un régime est portée, majoration comprise :
 * au prorata de la durée du régime, ou, depuis 2004, de la durée tous régimes
 * quand elle dépasse la durée requise. Voir `plancher_du_regime` du Python.
 */
export function plancherDuRegime(eligible, montantBase, montantMajore, majoration,
  tousRegimes) {
  const dureeTotale = eligible.dureeTousRegimes ?? 0;
  if (tousRegimes && dureeTotale > eligible.requis && dureeTotale > eligible.dureeRegime) {
    const part = eligible.dureeRegime / dureeTotale;
    let plancher = montantBase * part;
    if (majoration) {
      plancher += (montantMajore - montantBase) * part
        * Math.min(1.0, eligible.cotiseeTousRegimes / eligible.proratisation);
    }
    return plancher;
  }
  let plancher = montantBase * Math.min(1.0, eligible.prorataAssurance);
  if (majoration) {
    plancher += (montantMajore - montantBase) * Math.min(1.0, eligible.prorataCotise);
  }
  return plancher;
}

/**
 * La pension minimum d'avant le 1er avril 1983 due au régime : le montant de
 * l'AVTS entier à l'ex-invalide et à soixante trimestres dans le régime, en
 * soixantièmes en dessous (décret n° 45-0179, article 70-5, et avant lui
 * l'article 70-2, II, du décret n° 75-109), selon la version de la fiche
 * `minimum_contributif` en vigueur à la date d'effet (`regle`) et le régime
 * de la pension.
 */
export function plancherDAvant1983(eligible, montant, regle, exInvalide, anneeEffet = null,
  regime = null) {
  if (exInvalide && regle.entier_a_l_ex_invalide) {
    return montant;
  }
  // AVANT LE 1er JUILLET 1974, rien en dessous du seuil : seules les pensions
  // de quinze ans d'assurance au moins sont portées au minimum, de cinq à
  // quinze ans l'assuré n'a qu'une rente (ordonnance du 19 octobre 1945,
  // articles 66 et 119, rédaction de la loi n° 48-1306).
  // De 1945 à 1954, le seuil est abaissé par périodes (article 118) : la
  // première [année de fin exclue, trimestres] que la date d'effet précède.
  // DU 1er JUILLET 1974 AU 11 MAI 1976, le régime général réduit déjà le
  // minimum en soixantièmes (décret n° 75-109, articles 8 et 20) : la règle
  // présumée ne reste qu'aux régimes dont le texte n'est pas lu, hors de
  // `soixantiemes_lus_pour`.
  if (regle.en_dessous === "rien" && !(regle.soixantiemes_lus_pour ?? []).includes(regime)) {
    const transitoire = (regle.seuils_transitoires ?? [])
      .find(([fin]) => anneeEffet !== null && anneeEffet < Number(fin));
    const seuil = transitoire === undefined
      ? regle.trimestres_du_minimum_entier : Number(transitoire[1]);
    return eligible.dureeRegime >= seuil ? montant : 0.0;
  }
  return montant * Math.min(1.0, eligible.dureeRegime / regle.trimestres_du_minimum_entier);
}

/** Les catégories de la pension d'invalidité, comme le détail les nomme. */
export const ORDINAUX_DES_CATEGORIES = Object.freeze({ 1: "première", 2: "deuxième",
  3: "troisième" });

/**
 * Ce que la pension minimum d'avant le 1er avril 1983 ajoute à la pension d'un
 * artisan ou d'un commerçant : le minimum proratisé sur les seuls trimestres
 * d'après 1972, relevant la part de la pension qui leur revient, sans porter le
 * cumul au-delà du minimum entier quand l'assuré a des périodes d'avant 1973
 * (décret n° 73-937, article 7), la pension des droits d'avant 1973 comprise
 * (`DROITS_D_AVANT_1973`). Voir `complement_des_alignes` du Python.
 */
export const DROITS_D_AVANT_1973 = new Map([
  ["cancava", "cancava_avant_1973"], ["organic", "organic_avant_1973"]]);

export function complementDesAlignes(pension, eligible, montant, regle, exInvalide,
  depuis1973, avant1973 = 0.0) {
  if (!eligible.tauxPlein || pension <= 0.0 || eligible.dureeRegime <= 0) {
    return 0.0;
  }
  const plancher = plancherDAvant1983({ ...eligible, dureeRegime: depuis1973 },
    montant, { ...regle, en_dessous: undefined }, exInvalide);
  let complement = Math.max(0.0, plancher - pension * depuis1973 / eligible.dureeRegime);
  if (depuis1973 < eligible.dureeRegime || avant1973 > 0.0) {
    complement = Math.min(complement, Math.max(0.0, montant - pension - avant1973));
  }
  return complement;
}

/**
 * Le minimum d'un artisan ou d'un commerçant qui a des années d'avant 1973,
 * borné avec la pension qu'elles lui valent : le total des deux pensions ne
 * passe pas le minimum que le régime calcule sur ses durées augmentées de
 * celles d'avant 1973 (D. 634-6), ni, de 1983 à 1989, le minimum entier
 * (décret n° 73-937, article 7) ; sans années d'avant 1973, rien ne le borne.
 * Voir `borne_avec_les_droits_d_avant_1973` du Python.
 */
export function borneAvecLesDroitsDAvant1973(plancher, eligible, avant1973, dureeAvant1973,
  cotiseeAvant1973, montantBase, montantMajore, majoration, regle) {
  if (dureeAvant1973 <= 0 && avant1973 <= 0.0) {
    return plancher;
  }
  let borne;
  if (eligible.borneeAuMinimumEntier) {
    borne = montantBase;
  } else {
    const cotisee = eligible.cotiseeRegime + cotiseeAvant1973;
    const totale = {
      ...eligible,
      prorataAssurance: eligible.prorataAssurance + dureeAvant1973 / eligible.proratisation,
      cotiseeRegime: cotisee,
      prorataCotise: Math.min(cotisee, eligible.proratisation) / eligible.proratisation,
    };
    borne = plancherDuRegime(selonLaRegle(totale, regle), montantBase, montantMajore,
      majoration, false);
  }
  return Math.min(plancher, borne - avant1973);
}

/**
 * Les durées cotisées de l'éligible, telles que la majoration de cette date les
 * lit : la durée d'assurance de janvier 2004 à juin 2005, l'AVPF et l'AVA en
 * plus au régime général depuis septembre 2023, dans la limite que la règle fixe.
 */
export function selonLaRegle(eligible, regle) {
  if (regle.majoration === "sans_distinction") {
    return {
      ...eligible, cotiseeRegime: eligible.dureeRegime,
      prorataCotise: Math.min(1.0, eligible.prorataAssurance),
      cotiseeTousRegimes: eligible.dureeTousRegimes,
    };
  }
  const avpf = Math.min(eligible.avpfDuRegime ?? 0, regle.plafond_avpf ?? 0);
  if (avpf > 0) {
    const cotisee = eligible.cotiseeRegime + avpf;
    return {
      ...eligible, cotiseeRegime: cotisee,
      prorataCotise: Math.min(cotisee, eligible.proratisation) / eligible.proratisation,
      cotiseeTousRegimes: eligible.cotiseeTousRegimes + avpf,
    };
  }
  return eligible;
}

/**
 * La limite du cumul des minimums de plusieurs régimes, de décembre 1984 à 2003 : le
 * total des pensions portées au minimum « ne peut excéder » le minimum entier du régime
 * le plus favorable (L. 173-2 d'avant 2004, R. 173-6 à R. 173-14 ; circulaire
 * ministérielle n° 84/22). `pensions`, dans l'ordre des affiliations : `{indice, duree,
 * calculee, complement, entier}`, `entier` étant le minimum de leur régime pour une
 * carrière entière ; celles qu'un départ précédent sert déjà au minimum y sont à leur
 * montant, `servie`, sans complément. Rend, par son indice, le complément de chaque
 * pension que la limite réduit, et d'elle seule.
 *
 * Le régime le plus favorable sert son minimum ; s'ils sont plusieurs, celui de la plus
 * longue durée, le dernier à égalité, qu'il soit de ce départ ou d'un précédent. Les
 * autres se partagent, au prorata de leurs durées, ce qu'il laisse sous la limite, sans
 * passer leur propre minimum ni descendre sous la pension calculée.
 */
export function limiterLeCumul(pensions) {
  const total = pensions.reduce((somme, p) => somme + p.calculee + p.complement, 0.0);
  const limite = Math.max(0.0, ...pensions.map(({ entier }) => entier));
  const limites = new Map();
  if (total <= limite) {
    return limites;
  }
  // Porte la pension à `part`, ou à son minimum s'il est plus bas ; rend ce qu'elle sert.
  const porter = ({ indice, calculee, complement }, part) => {
    const laisse = Math.max(0.0, part - calculee);
    if (laisse < complement) {
      limites.set(indice, laisse);
    }
    return calculee + Math.min(laisse, complement);
  };
  const premiere = pensions.filter(({ entier }) => entier === limite)
    .reduce((choisie, pension) => (pension.duree >= choisie.duree ? pension : choisie));
  let reste = pensions.filter(({ servie }) => servie)
    .reduce((somme, { calculee }) => somme - calculee, limite);
  if (!premiere.servie) {
    reste -= porter(premiere, reste);
  }
  const autres = pensions.filter((pension) => !pension.servie && pension !== premiere);
  const durees = autres.reduce((somme, { duree }) => somme + duree, 0);
  for (const pension of autres) {
    porter(pension, durees > 0 ? reste * pension.duree / durees : 0.0);
  }
  return limites;
}

/**
 * Le minimum garanti de la pension d'un régime, à la durée de ses services, ou, à la
 * RATP, à ses annuités liquidables : `[montant, fiabilité]`, ou null sans barème.
 */
function plancherGaranti(moteur, carriere, eligible) {
  const { annuites, trimestresServices, dureeMaximum, anneeDuBareme } = eligible;
  const [annee, mois] = [carriere.anneeLiquidation, carriere.moisLiquidation];
  return annuites === null
    ? moteur.minimumGaranti.montant(annee, trimestresServices, dureeMaximum, mois, anneeDuBareme)
    : moteur.minimumGaranti.montantDAnnuites(annuites, trimestresServices, annee, mois,
      anneeDuBareme);
}

/**
 * Les pensions d'un départ que la limite du cumul réduit (`limiterLeCumul`), lues dans
 * `pensions`, avant tout minimum : `contributifs`, celles que porte le minimum
 * contributif ; `garantis`, le minimum garanti de chaque pension qui en ouvre le droit,
 * et n'y entre que si elle est au-dessous (« le régime en question n'entre à aucun
 * titre » sans cela, circulaire n° 84/22, § 11). `servies` : les pensions que des
 * départs précédents servent, `{regime, montant, minimum}` ; celles qu'ils ont portées
 * au minimum s'y comparent au minimum entier du jour (§ 222).
 */
function limitesDuCumul(moteur, carriere, pensions, contributifs, garantis, servies) {
  const [annee, mois] = [carriere.anneeLiquidation, carriere.moisLiquidation];
  const entiers = {
    contributif: moteur.minimumContributif.valeurs(annee, mois)[0],
    garanti: moteur.minimumGaranti.reference(annee, mois)?.[0] ?? 0.0,
  };
  const auGaranti = [...garantis]
    .map(([indice, { plancher, duree }]) => ({ indice, duree, regle: "garanti",
      calculee: pensions[indice].montant, complement: plancher[0] - pensions[indice].montant }))
    .filter(({ calculee, complement }) => calculee > 0 && complement > 0);
  const dejaLa = servies.filter(({ minimum }) => minimum)
    .map(({ regime, montant, minimum }) => (
      { ...minimum, regime, servie: true, calculee: montant, complement: 0.0 }));
  const dernieres = dernieresAnnees(moteur, carriere, annee);
  const derniere = ({ indice, regime }) => (
    dernieres.get(regime ?? pensions[indice].regime) ?? 0);
  return limiterLeCumul(
    [...dejaLa, ...contributifs.map((pension) => ({ ...pension, regle: "contributif" })),
      ...auGaranti].map((pension) => ({ ...pension, entier: entiers[pension.regle] }))
      .sort((a, b) => derniere(a) - derniere(b)));
}

/** Ce que le détail d'une pension dit du minimum que la limite du cumul réduit ou retire. */
function ditLaLimite(complement, entier) {
  const du = `${formatFixe(entier, 2, true)} €`;
  return complement > 0 ? ` au lieu de ${du}, par la limite du cumul des minimums (L. 173-2)`
    : ` ; ${du} de minimum retirés par la limite du cumul des minimums (L. 173-2)`;
}

/**
 * Le minimum d'une pension proratisée se proratise-t-il sur la durée totale non
 * limitée (fiche `minimum_contributif_international`, depuis 2004) ? Voir
 * `_minimum_international` du Python.
 */
function minimumInternational(moteur, carriere) {
  const version = moteur.carrieresHorsDeFrance.version(
    "minimum", { "liquidation.date_effet": dateDEffet(carriere) });
  return version !== null
    && version.parametres.prorata_du_minimum === "duree_totale_non_limitee";
}

/**
 * Le minimum d'une pension proratisée et sa majoration, théoriques puis
 * proratisés. Voir `plancher_international` du Python.
 */
export function plancherInternational(eligible, montantBase, montantMajore, dureeTotale,
  cotiseeTotale, majorationOuverte) {
  const maximum = eligible.proratisation;
  const dureeRegime = Math.min(eligible.dureeRegime, maximum);
  const theorique = montantBase * Math.min(1.0, dureeTotale / maximum);
  // Jusqu'à la « limite de déclenchement » (la durée requise), la durée
  // totale est « éventuellement ramenée à la " durée de proratisation " » ;
  // au-delà, « la répartition s'effectue sur l'ensemble des périodes »
  // (circulaires Cnav n° 2004/8, point 42, et n° 2005/36, points 331 et 333).
  const repartition = dureeTotale > eligible.requis ? dureeTotale
    : Math.min(dureeTotale, maximum);
  let plancher = theorique * dureeRegime / repartition;
  if (majorationOuverte) {
    const majoration = montantMajore - montantBase;
    if (dureeTotale > eligible.requis) {
      plancher += majoration * Math.min(1.0, cotiseeTotale / maximum)
        * dureeRegime / dureeTotale;
    } else if (cotiseeTotale < maximum) {
      plancher += majoration * cotiseeTotale / maximum
        * dureeRegime / Math.min(dureeTotale, maximum);
    } else {
      plancher += majoration * Math.min(eligible.cotiseeRegime, maximum) / maximum;
    }
  }
  return plancher;
}

/** Ce que l'étape « compléter tous régimes » écrit. */
export class Complements {
  constructor({ personne, regimes, avantages, total, minimumApplique, fiabilite,
    plancher = 0.0, minimumEcrete = null, petitesPensions = [], chef = null,
    exploitant = null, enfantsAuFil = null, auMinimum = new Map() }) {
    this.personne = personne;
    this.regimes = regimes;
    this.avantages = avantages;
    this.total = total;
    this.minimumApplique = minimumApplique;
    this.fiabilite = fiabilite;
    // Ce que la pension provisoire d'une retraite progressive ajoute à la
    // pension complète qui descendrait sous elle : un droit acquis, qui entre
    // au total contributif.
    this.plancher = plancher;
    // Le minimum contributif servi, et ce que sa révision relit après le
    // départ (R. 173-8) : `{avant_ecretement, marge, poids, par_regime}`, en euros
    // de la liquidation ; `null` sans lui. Voir `MinimumEcrete` du Python.
    this.minimumEcrete = minimumEcrete;
    // Ce que la majoration exceptionnelle de septembre 2023 relit de chaque
    // pension que le minimum contributif regarde : `{regime, taux_plein,
    // cotisee, validee, maximum, cotises_tous_regimes}`. Voir
    // `PetitePension` du Python.
    this.petitesPensions = petitesPensions;
    // Ce que le relèvement des exploitants de septembre 2023 relit : `{regime,
    // eligible, points, gratuits, complement}` ; `null` sans RCO. Voir
    // `ChefDExploitation` du Python.
    this.chef = chef;
    // Ce que la révision des pensions agricoles déjà liquidées relit :
    // `{regime, carriere, eligible, trimestres, pension, plans}` ; `null` sans
    // pension de base agricole. Voir `ExploitantAgricole` du Python.
    this.exploitant = exploitant;
    // Ce que le détail de la majoration pour enfants relit au départ déclaré, quand
    // un enfant compte après la date d'effet (`detailAuFil`) ; `null` sinon.
    this.enfantsAuFil = enfantsAuFil;
    // Le minimum auquel chaque régime a porté sa pension, `contributif` ou `garanti` :
    // la limite du cumul des minimums le relit aux départs suivants (R. 173-14).
    this.auMinimum = auMinimum;
  }

  /** Les compléments, tels que le schéma de l'étape les décrit. */
  donnees() {
    return {
      schema_version: SCHEMA_VERSION,
      personne: this.personne,
      dispositifs: this.avantages.map((a) => ({
        code: a.code, fiche: FICHES[a.code], montant: a.montant,
        parts: (a.par_regime ?? []).map(([regime, montant]) => ({ regime, montant })),
      })),
      fiabilite: nomFiabilite(this.fiabilite),
    };
  }
}

/**
 * Les pensions de `liquidees`, complétées de ce que le droit y ajoute. Le
 * contexte dit ce que le calcul neutralise : les avantages non contributifs,
 * la décote et la surcote. `servies` est ce que valent, par an, à la date
 * d'effet, les pensions que des départs précédents servent déjà
 * (`departs.js`) : l'écrêtement du minimum contributif les compte.
 * `initiales` sont, après une retraite progressive, les pensions provisoires
 * de ses régimes de base menées à la date d'effet (`progressive.js`) : la
 * pension complète ne descend pas sous elles, et les vaut quand `recalcul` est
 * faux. `nationales` sont les pensions nationales de qui a des périodes qu'un
 * accord compare : la pension proratisée de chaque régime porté au minimum
 * contributif se compare à elle, chacune à son minimum, et la plus élevée est
 * servie. Voir le Python.
 *
 * L'ÉCRÊTEMENT DU MINIMUM CONTRIBUTIF, depuis 2012, compare au plafond de
 * L. 173-2 un total qui compte ce que l'étape n'ajoute qu'après ce minimum :
 * les autres pensions « portées, le cas échéant, au minimum de pension », et
 * « la majoration pour enfants » (Cour de cassation, 2e chambre civile,
 * 30 novembre 2023, n° 21-20.287), dont une part se calcule sur lui. L'étape se
 * mène donc aussi pour la seule mesure de ce total : la part servie du minimum
 * baisse de ce qui passe le plafond, rapporté à ce que le minimum entier y prend. Elle
 * se cherche d'abord sans les planchers que la pension rejoint après lui ; quand un
 * régime sert le sien, le total le compte, et seul le minimum des autres baisse encore.
 */
export function completer(...etape) {
  const entier = completerAvecLeMinimum(1.0, {}, ...etape);
  if (entier.minimumEcrete === null) {
    return entier;
  }
  const mesurer = (part, planchers) => completerAvecLeMinimum(
    part, { mesure: true, planchers }, ...etape).minimumEcrete;
  let part = 1.0;
  let mesure = mesurer(part, false);
  let planchers;
  do {
    planchers = mesure.planchers;
    if (mesure.marge < 0.0 && mesure.prise > 0.0) {
      part = Math.max(0.0, part + mesure.marge / mesure.prise);
    }
    mesure = mesurer(part, true);
  } while (mesure.planchers > planchers);
  const servi = part === 1.0 ? entier : completerAvecLeMinimum(part, {}, ...etape);
  const { avant_ecretement, par_regime } = servi.minimumEcrete;
  // Ce que relit la révision du minimum (R. 173-8) : rien, quand chaque pension
  // qu'il porterait est servie à son plancher.
  servi.minimumEcrete = par_regime.length === 0 ? null : {
    avant_ecretement, marge: mesure.marge + part * mesure.prise,
    poids: mesure.prise / avant_ecretement, par_regime,
  };
  return servi;
}

/**
 * L'étape, avec la part `partDuMinimum` du minimum contributif, de zéro à un.
 * `mesure` : pour le seul total de L. 173-2, où les minima des exploitants agricoles
 * que ce même total borne valent zéro ; ils se calculent après lui.
 * `planchers` : avec ceux que la pension rejoint après ce minimum, la pension
 * provisoire d'une retraite progressive et l'AVTS de l'ex-invalide.
 * `serviesAuPlafond` : ce que ce total compte des pensions déjà servies, et
 * `pensionsServies`, chacune d'elles, `{regime, montant, minimum}` (`limitesDuCumul`).
 */
function completerAvecLeMinimum(partDuMinimum, { mesure = false, planchers = true }, moteur,
  releve, ouverture, liquidees, contexte = null, servies = 0.0, initiales = [], recalcul = true,
  nationales = null, nature = "definitive", premiereRetraite = null, serviesAuPlafond = servies,
  pensionsServies = []) {
  const carriere = releve.carriere;
  const { durees, droits } = releve;
  const anneeLiquidation = carriere.anneeLiquidation;
  const avantagesNonContributifs = contexte === null
    || !contexte.neutralise("avantages_non_contributifs");
  const ignorerPenaliteAge = contexte !== null && contexte.neutralise("decote_surcote");
  const trimestresCotises = ouverture.trimestresCotises;
  const majorationEnfants = durees.enfants;
  const pointsAcquis = droits.pointsAcquis;
  const majorationPoints = droits.majorationPoints;
  const pointsMajores = droits.pointsMajores;
  const pensions = [...liquidees.regimes];
  const eligiblesMinimum = liquidees.minimum;
  const eligiblesGaranti = liquidees.garanti;
  // Ce que la surcote ajoute à chaque pension que le plafond de L. 18, ou celui d'un
  // régime spécial, borne : le minimum garanti l'efface, la surcote parentale s'y
  // ajoute, quand il ne l'efface pas aussi.
  const surcotesL18 = new Map(
    (liquidees.plafonds ?? []).map((eligible) => [eligible.indice, eligible.surcote]));
  let total = pensions.reduce((somme, p) => somme + p.montant, 0.0);
  const avantages = [];
  let fiabiliteGlobale = Fiabilite.CERTIFIEE;
  let minimumApplique = false;
  let minimumEcrete = null;
  // Les pensions que porte un plancher qui vient après le minimum contributif.
  const aLeurPlancher = new Set();
  // Ce que le minimum contributif ajoute à chaque pension, par son indice.
  let ajoutsDuMinimum = new Map();
  let chef = null;
  let exploitant = null;
  let enfantsAuFil = null;
  // Les pensions portées à un minimum, par régime : sa règle, et la durée qu'elle lit.
  const auMinimum = new Map();

  // La règle du minimum que la date d'effet fait valoir (fiche
  // `minimum_contributif`) : il n'existe que depuis le 1er avril 1983, sa
  // majoration depuis 2004, son seuil depuis avril 2009, son écrêtement depuis
  // 2012, l'AVPF dans sa majoration depuis septembre 2023. Avant lui, la
  // pension minimum de L. 345, au montant de l'AVTS (`pension_minimum`).
  const regle = moteur.minimumContributif.regle(dateDEffet(carriere));
  const pensionMinimum = regle.pension_minimum ?? null;
  // Le minimum garanti de chaque pension qui en ouvre le droit, `[montant, fiabilité]`, et
  // sa durée de services : la limite du cumul le lit avec le minimum contributif.
  const garantis = new Map();
  for (const eligible of avantagesNonContributifs ? eligiblesGaranti : []) {
    const plancher = eligible.ouvert ? plancherGaranti(moteur, carriere, eligible) : null;
    if (plancher !== null) {
      garantis.set(eligible.indice, { plancher, duree: eligible.trimestresServices });
    }
  }
  // Les pensions que la limite du cumul réduit, de décembre 1984 à 2003 ; aucune ailleurs.
  const laLimite = (contributifs) => (regle.cumul_des_minima
    ? limitesDuCumul(moteur, carriere, pensions, contributifs, garantis, pensionsServies)
    : new Map());
  let limites = null;
  if (avantagesNonContributifs && eligiblesMinimum.length > 0
    && (regle.existe || pensionMinimum !== null)) {
    // Le minimum contributif ne relève que les pensions liquidées AU TAUX
    // PLEIN (L. 351-10). Sa majoration au titre des périodes cotisées se
    // proratise sur la durée cotisée DANS le régime, quand le montant de base
    // se proratise sur sa durée d'assurance. Les montants sont ceux du mois de
    // la date d'effet.
    let montantBase;
    let montantMajore;
    let plafond;
    let fiabiliteMinimum;
    let exInvalide = false;
    if (pensionMinimum !== null) {
      // Avant le 1er avril 1983, ni majoration ni écrêtement : le montant de
      // l'AVTS, que les mêmes décrets fixent.
      [montantBase, fiabiliteMinimum] = moteur.minimumContributif.pensionMinimum(
        anneeLiquidation, carriere.moisLiquidation);
      [montantMajore, plafond] = [montantBase, 0.0];
      exInvalide = substitution(moteur, carriere) !== null;
    } else {
      [montantBase, montantMajore, plafond, fiabiliteMinimum] = moteur
        .minimumContributif.valeurs(anneeLiquidation, carriere.moisLiquidation);
    }
    const avpf = avpfRetenue(moteur, carriere, regle.plafond_avpf);
    const majoree = majorationOuverte(regle, trimestresCotises + avpf);
    const dateEffet = [anneeLiquidation, carriere.moisLiquidation];
    // Le minimum se compare à la pension AVANT surcote, et la surcote,
    // calculée sur cette pension nue, s'ajoute au minimum (D. 351-2-1) : voir
    // `complementMinimum`, qui porte aussi la règle d'avant 2009. La fraction
    // d'avant 1998 des cultes a ses propres majorations (`cultes.js`) : le
    // minimum ne relève que l'autre.
    const complementDu = (pension, eligible, plancher) => (!eligible.tauxPlein ? 0.0
      : complementMinimum((pension.montant - (eligible.horsMinimum ?? 0.0)) / eligible.surcote,
        plancher, eligible.surcote, dateEffet));
    // Les années d'avant 1973 des artisans et des commerçants bornent leur
    // minimum : voir `borneAvecLesDroitsDAvant1973`.
    const borne = (eligible, plancher, majoration) => ((eligible.borneeAvec ?? []).length === 0
      ? plancher
      : borneAvecLesDroitsDAvant1973(plancher, eligible,
        pensions.filter((p) => eligible.borneeAvec.includes(p.regime))
          .reduce((somme, p) => somme + p.montant, 0.0),
        eligible.borneeAvec.reduce(
          (somme, code) => somme + (durees.trimestresParRegime.get(code) ?? 0), 0),
        eligible.borneeAvec.reduce(
          (somme, code) => somme + durees.cumulPlafonne("cotises", [code]), 0),
        montantBase, montantMajore, majoration, regle));
    const plancherNational = (eligible, majoration, regime) => (pensionMinimum !== null
      ? plancherDAvant1983(eligible, montantBase, pensionMinimum, exInvalide, anneeLiquidation,
        regime)
      : borne(eligible, plancherDuRegime(selonLaRegle(eligible, regle), montantBase,
        montantMajore, majoration, regle.duree_tous_regimes), majoration));
    // LA PENSION PRORATISÉE ET LA PENSION NATIONALE : quand un accord les
    // compare, chacune est portée à SON minimum, puis la plus élevée est
    // servie — la proratisée à égalité.
    const alternatives = new Map();
    for (const eligible of nationales === null ? [] : nationales.minimum) {
      const nationale = nationales.regimes[eligible.indice];
      alternatives.set(nationale.regime, [nationale, eligible]);
    }
    const international = nationales === null || pensionMinimum !== null ? null
      : minimumInternational(moteur, carriere);
    let cotisesFrancais = 0;
    let dureeTotale = 0;
    if (nationales !== null) {
      // La pension nationale ne compte que les trimestres cotisés en France
      // pour la majoration.
      cotisesFrancais = carriere.trimestresCumules(carriere.lignes.filter(
        (ligne) => ligneCotisee(moteur, carriere, ligne)
          && ligne.annee <= anneeLiquidation));
      dureeTotale = durees.pourLeTaux(etranger.GENERALE);
    }
    const complements = new Map();
    // Le minimum servi compte-t-il la majoration des périodes cotisées ?
    let majore = false;
    for (const eligible of eligiblesMinimum) {
      const pension = pensions[eligible.indice];
      if (pensionMinimum !== null && !pensionMinimum.regimes.includes(pension.regime)) {
        continue;
      }
      const alternative = alternatives.get(pension.regime);
      let complement;
      let avecMajoration = majoree;
      if (pensionMinimum !== null
        && (pensionMinimum.alignes_en_1973 ?? []).includes(pension.regime)) {
        complement = complementDesAlignes(
          pension.montant - (eligible.horsMinimum ?? 0.0), eligible, montantBase,
          pensionMinimum, exInvalide,
          durees.cumulPlafonne("assurance", [pension.regime], (annee) => annee >= 1973),
          pensions.filter((p) => p.regime === DROITS_D_AVANT_1973.get(pension.regime))
            .reduce((somme, p) => somme + p.montant, 0.0));
      } else if (alternative === undefined) {
        // La part que paie un régime spécial au titre de la coordination est portée à son
        // minimum à part de celle du régime général (`partsDuMinimum`, `liquider.js`).
        complement = (pensionMinimum === null && eligible.parts ? eligible.parts : [{ part: 1.0 }])
          .reduce((somme, { part, ...propre }) => {
            const sienne = { ...eligible, ...propre,
              horsMinimum: (eligible.horsMinimum ?? 0.0) * part };
            return somme + complementDu({ ...pension, montant: pension.montant * part }, sienne,
              plancherNational(sienne, majoree, pension.regime));
          }, 0.0);
      } else {
        const plancher = international
          ? borne(eligible, plancherInternational(selonLaRegle(eligible, regle),
            montantBase, montantMajore, dureeTotale,
            regle.majoration === "sans_distinction" ? dureeTotale : trimestresCotises + avpf,
            majoree), majoree)
          : plancherNational(eligible, majoree, pension.regime);
        complement = complementDu(pension, eligible, plancher);
        const [nationale, eligibleNational] = alternative;
        const majoreeNationale = majorationOuverte(regle, cotisesFrancais + avpf);
        const complementNational = complementDu(nationale, eligibleNational,
          plancherNational(eligibleNational, majoreeNationale, nationale.regime));
        const proratisee = pension.montant + complement;
        if (nationale.montant + complementNational > proratisee) {
          pensions[eligible.indice] = {
            ...nationale,
            detail: "pension nationale, plus élevée que la pension proratisée "
              + `(${formatFixe(proratisee, 2, true)} €) : ${nationale.detail}`,
          };
          complement = complementNational;
          avecMajoration = majoreeNationale;
        } else {
          pensions[eligible.indice] = {
            ...pension,
            detail: "pension proratisée, au moins égale à la pension nationale "
              + `(${formatFixe(nationale.montant + complementNational, 2, true)} €) : `
              + pension.detail,
          };
        }
      }
      if (complement > 0) {
        complements.set(eligible.indice, complement);
        majore = majore || avecMajoration;
      }
    }
    limites = laLimite(eligiblesMinimum.filter(({ indice }) => complements.get(indice) > 0)
      .map(({ indice, dureeRegime, horsMinimum }) => ({ indice, duree: dureeRegime,
        calculee: pensions[indice].montant - (horsMinimum ?? 0.0),
        complement: complements.get(indice) })));
    const limitations = new Map();
    for (const [indice, complement] of limites) {
      const du = complements.get(indice);
      if (du === undefined) {
        continue;
      }
      if (complement > 0) {
        complements.set(indice, complement);
        limitations.set(indice, ditLaLimite(complement, du));
      } else {
        complements.delete(indice);
        pensions[indice] = { ...pensions[indice],
          detail: pensions[indice].detail + ditLaLimite(complement, du) };
      }
    }
    total = pensions.reduce((somme, p) => somme + p.montant, 0.0);
    let releveMinimum = [...complements.values()].reduce((a, b) => a + b, 0.0);
    if (releveMinimum > 0 && regle.ecretement) {
      // Écrêtement de l'article L. 173-2, pour les pensions qui prennent effet
      // depuis le 1er janvier 2012 : le complément est rogné de ce qui
      // dépasse le plafond, tous régimes confondus, et jamais au-delà
      // (`completer`). Le plafond se compare aux pensions PERSONNELLES, celles
      // que d'autres départs servent déjà comprises, au montant du mois de la
      // date d'effet (R. 173-7), et les pensions étrangères aussi, hors celles
      // des règlements européens et de six conventions.
      const entiers = [...complements];
      for (const [indice, complement] of entiers) {
        complements.set(indice, complement * partDuMinimum);
      }
      minimumEcrete = {
        entiers,
        marge: plafond - serviesAuPlafond - etranger.pensionsALEcretement(moteur, carriere),
      };
      releveMinimum *= partDuMinimum;
    }
    if (releveMinimum > 0) {
      ajoutsDuMinimum = new Map(complements);
      for (const [indice, complement] of complements) {
        if (complement > 0) {
          auMinimum.set(pensions[indice].regime, { regle: "contributif",
            duree: eligiblesMinimum.find((e) => e.indice === indice).dureeRegime });
        }
        // Le complément est DIT, pas seulement annoncé : sans lui, refaire la
        // formule donnait la pension d'avant le minimum et l'écart restait
        // inexpliqué — deux mille euros par an sur une petite retraite, ce
        // qui n'est pas un détail.
        pensions[indice] = {
          ...pensions[indice],
          montant: pensions[indice].montant + complement,
          ...(complement > 0 && surcoteAbsorbee(dateEffet) ? { hors_ecretement: 0.0 } : {}),
          detail: `${pensions[indice].detail} = `
            + `${formatFixe(pensions[indice].montant, 2, true)} €, porté `
            + (pensionMinimum !== null ? "à la pension minimum" : "au minimum contributif")
            + ` par + ${formatFixe(complement, 2, true)} €${limitations.get(indice) ?? ""}`,
          // La pension minimum est un plancher, que les majorations
          // forfaitaires de 1972 à 1982 ne relèvent pas.
          ...(pensionMinimum !== null ? {
            planchers: [["minimum", pensions[indice].montant + complement]],
            avant_les_planchers: pensions[indice].montant,
          } : {}),
        };
      }
      total += releveMinimum;
      minimumApplique = true;
      // Le niveau d'une règle présumée (`fiabilite` de la version) ne suit que
      // les pensions des régimes où elle l'est : celle d'un régime dont le
      // texte est lu (`soixantiemes_lus_pour`) ne le prend pas.
      if (pensionMinimum !== null && regle.fiabilite
        && [...complements].some(([indice, complement]) => complement > 0
          && !(pensionMinimum.soixantiemes_lus_pour ?? []).includes(pensions[indice].regime))) {
        fiabiliteMinimum = Math.min(fiabiliteMinimum, fiabiliteDepuisTexte(regle.fiabilite));
      }
      fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabiliteMinimum);
      // Le même article, L. 345, porte la pension minimum d'avant le 1er avril
      // 1983 et le minimum contributif qui la remplace : un seul code.
      avantages.push({
        code: "minimum_contributif",
        libelle: pensionMinimum !== null ? "Pension minimum (AVTS)" : "Minimum contributif",
        montant: releveMinimum,
        detail: pensionMinimum !== null
          ? "porté au montant de l'allocation aux vieux travailleurs salariés, "
            + `entier à ${pensionMinimum.trimestres_du_minimum_entier} `
            + "trimestres dans le régime, au prorata en dessous"
          : "porté au plancher, au prorata de la durée acquise"
            + (majore ? ", majoration des périodes cotisées comprise" : ""),
        // La part de chaque pension : la réversion du régime général se
        // calcule sans elle (`droit/reversion.js`).
        par_regime: [...complements].filter(([, complement]) => complement > 0)
          .map(([indice, complement]) => [pensions[indice].regime, complement]),
      });
    }
  }

  // LE PLANCHER DE LA PENSION SUBSTITUÉE (L. 341-15) : la retraite de
  // l'ex-invalide, portée au minimum contributif, est comparée au montant entier
  // de l'AVTS, ou à la pension d'invalidité liquidée avant le 31 mai 1983 ; le
  // plus élevé est servi, et la majoration pour enfants s'y ajoute. Ce qu'il
  // ajoute est un minimum, que la réversion ne compte pas. Voir le Python.
  const plancherSubstitue = avantagesNonContributifs && planchers
    ? plancherDeLaSubstitution(moteur, carriere, pensions.map((p) => p.regime))
    : null;
  const indiceSubstitue = plancherSubstitue === null ? -1
    : pensions.findIndex((p) => p.regime === plancherSubstitue.regime);
  if (indiceSubstitue >= 0) {
    // Ses deux planchers, que les majorations forfaitaires de 1972 à 1982
    // comparent à la pension d'avant eux, qu'elles relèvent.
    const avant = pensions[indiceSubstitue];
    const deja = avant.planchers ?? [];
    const pension = {
      ...avant,
      planchers: [...deja, ["avts", plancherSubstitue.avts],
        ...(plancherSubstitue.pension_d_invalidite !== null
          ? [["pension_d_invalidite", plancherSubstitue.pension_d_invalidite]] : [])],
      avant_les_planchers: deja.length > 0 ? avant.avant_les_planchers : avant.montant,
    };
    pensions[indiceSubstitue] = pension;
    const ecart = plancherSubstitue.montant - pension.montant;
    if (ecart > 0) {
      const quoi = plancherSubstitue.montant > plancherSubstitue.avts
        ? "la pension d'invalidité d'avant le 31 mai 1983, revalorisée"
        : "l'allocation aux vieux travailleurs salariés";
      pensions[indiceSubstitue] = {
        ...pension,
        montant: plancherSubstitue.montant,
        detail: `${pension.detail} = ${formatFixe(pension.montant, 2, true)} €, porté au `
          + `plancher de la pension substituée, ${quoi}, par + ${formatFixe(ecart, 2, true)} €`,
      };
      ajoutsDuMinimum.set(indiceSubstitue, (ajoutsDuMinimum.get(indiceSubstitue) ?? 0.0) + ecart);
      aLeurPlancher.add(indiceSubstitue);
      total += ecart;
      fiabiliteGlobale = Math.min(fiabiliteGlobale, plancherSubstitue.fiabilite);
      const categorie = plancherSubstitue.categorie === null ? ""
        : `, de ${ORDINAUX_DES_CATEGORIES[plancherSubstitue.categorie]} catégorie`
          + (plancherSubstitue.presomption !== null ? " présumée" : "");
      // Le code du minimum, dont la réversion et la cascade lisent la part.
      avantages.push({
        code: "minimum_contributif",
        libelle: "Plancher de la pension substituée",
        montant: ecart,
        detail: `la pension de vieillesse de l'ex-invalide portée à ${quoi}${categorie} : `
          + "elle ne peut lui être inférieure (L. 341-15)",
        par_regime: [[pension.regime, ecart]],
      });
    }
  }

  // LA MAJORATION EXCEPTIONNELLE DE SEPTEMBRE 2023 relève les pensions que le
  // minimum contributif regarde, portées ou non à lui ; elle se calcule le mois
  // où elle est due (`majorerLesPetitesPensions`). Ce qu'elle relit de chacune
  // s'écrit ici : ses durées, son taux plein et sa surcote. Une pension d'avant
  // le 1er avril 1983, que la pension minimum regarde, n'en relève pas.
  let petitesPensions = [];
  if (avantagesNonContributifs && regle.existe) {
    petitesPensions = eligiblesMinimum.map((eligible) => ({
      regime: pensions[eligible.indice].regime,
      taux_plein: eligible.tauxPlein,
      cotisee: eligible.cotiseeRegime,
      validee: eligible.dureeRegime,
      maximum: eligible.proratisation,
      cotises_tous_regimes: trimestresCotises,
    }));
  }

  // LES TRIMESTRES DE SURCOTE PARENTALE de chaque pension, qui ne dépendent que
  // de la carrière : le minimum garanti se compare à la pension qui les porte,
  // et le bloc de la surcote parentale, plus bas, les sert.
  const parametresParentale = (avantagesNonContributifs
    && majorationEnfants !== null && !ignorerPenaliteAge)
    ? moteur.surcoteParentale.parametres(anneeLiquidation)
    : null;
  // Les trimestres de surcote parentale, par indice de la pension, et ce que la
  // pension surcotée ne passe pas.
  const parentaux = new Map();
  const maximums = new Map();
  let tauxParental = 0.0;
  let fiabiliteParentale = Fiabilite.CERTIFIEE;
  if (parametresParentale !== null) {
    let ageLegalMinimal;
    let maximum;
    [ageLegalMinimal, tauxParental, maximum, fiabiliteParentale] = parametresParentale;
    for (const { indice, duree, seuil, maximum: plusHaut = Infinity } of liquidees.surcotes) {
      const acquis = trimestresDeSurcoteParentale(
        moteur, releve, pensions[indice].regime, duree, seuil, ageLegalMinimal, maximum);
      if (acquis > 0) {
        parentaux.set(indice, acquis);
        maximums.set(indice, plusHaut);
      }
    }
  }

  // Les pensions que le minimum contributif regarde, par leur indice.
  const regardeesDuMinimum = new Map(
    eligiblesMinimum.map((eligible) => [eligible.indice, eligible]));
  // Le coefficient de surcote des régimes en points, par leur code.
  const surcotesDesPoints = new Map(liquidees.surcotesDesPoints ?? []);
  // Ce que la majoration des assurés handicapés ajoute à une pension, par son indice.
  const majorationsDuHandicap = new Map(liquidees.majorationsDuHandicap ?? []);
  // La pension que le coefficient de la surcote parentale majore, celle d'avant
  // la surcote ordinaire et la majoration du handicap : la pension civile moins ce
  // que la surcote de L. 14, III, y ajoute ; celle d'un régime que le minimum
  // contributif regarde, d'avant sa surcote et d'avant le minimum ; celle des
  // libéraux, d'avant la surcote de leurs points ; les autres, avocats et régimes
  // spéciaux, moins ce que leur surcote y ajoute.
  const avantLaSurcote = (indice, pension) => {
    const majoration = majorationsDuHandicap.get(indice) ?? 0.0;
    if (surcotesL18.has(indice)) {
      return pension.montant - surcotesL18.get(indice) - majoration;
    }
    if (regardeesDuMinimum.has(indice)) {
      const eligible = regardeesDuMinimum.get(indice);
      return (pension.montant - (ajoutsDuMinimum.get(indice) ?? 0.0)
        - (eligible.horsMinimum ?? 0.0)) / eligible.surcote
        + (eligible.avantSurcoteHorsMinimum ?? 0.0);
    }
    if (surcotesDesPoints.has(pension.regime)) {
      return pension.montant / surcotesDesPoints.get(pension.regime);
    }
    return pension.montant - (pension.surcote ?? 0.0) - majoration;
  };
  // La surcote parentale de cette pension ; aux IEG, elle s'arrête au salaire comme
  // l'autre, avec laquelle elle fait un seul coefficient (`pension_surcotee_maximum`).
  const surcoteParentale = (indice, pension) => (parentaux.has(indice)
    ? Math.min(avantLaSurcote(indice, pension) * tauxParental * parentaux.get(indice),
      Math.max(0.0, maximums.get(indice) - pension.montant)) : 0.0);

  if (garantis.size > 0) {
    // Le minimum garanti n'est pas un minimum proratisé mais un BARÈME sur la
    // durée de services : quinze ans en ouvrent 57,5 % de la référence,
    // trente ans 95 %, quarante ans la totalité. Il ne s'ajoute pas à la
    // pension, il s'y substitue quand il lui est supérieur.
    let releveGaranti = 0.0;
    limites ??= laLimite([]);
    for (const [indice, { plancher, duree }] of garantis) {
      const pension = pensions[indice];
      // LE MONTANT NORMAL, que le minimum relève, porte les deux surcotes :
      // voir le Python, qui cite le service des retraites de l'État et L. 14,
      // IV. Le module servait la surcote parentale en sus du minimum.
      const parentale = surcoteParentale(indice, pension);
      const normale = pension.montant + parentale;
      if (normale > 0 && normale < plancher[0]) {
        const limite = limites.has(indice)
          ? ditLaLimite(limites.get(indice), plancher[0] - pension.montant) : "";
        if (limites.get(indice) === 0.0) {
          pensions[indice] = { ...pension, detail: pension.detail + limite };
          continue;
        }
        const montant = limites.has(indice) ? pension.montant + limites.get(indice) : plancher[0];
        const complement = montant - pension.montant;
        releveGaranti += complement;
        fiabiliteGlobale = Math.min(fiabiliteGlobale, plancher[1]);
        auMinimum.set(pension.regime, { regle: "garanti", duree });
        pensions[indice] = {
          ...pension,
          montant,
          hors_ecretement: 0.0,
          // Le complément est DIT, comme pour le minimum contributif :
          // sans lui, refaire la formule donnait la pension d'avant le
          // plancher, et l'écart restait sans explication.
          detail: `${pension.detail} = `
            + `${formatFixe(pension.montant, 2, true)} €, `
            + (parentale
              ? `${formatFixe(normale, 2, true)} € avec la surcote parentale, `
              : "")
            + `porté au minimum garanti par + ${formatFixe(complement, 2, true)} €${limite}`,
        };
        if (surcotesL18.has(indice)) {
          surcotesL18.set(indice, 0.0);
        }
        // Il efface la surcote parentale comme celle de L. 14, III.
        parentaux.delete(indice);
      }
    }
    if (releveGaranti > 0) {
      total += releveGaranti;
      avantages.push({
        code: "minimum_garanti",
        libelle: "Minimum garanti",
        montant: releveGaranti,
        detail: "barème du code des pensions (article L. 17) ou du régime, sur la durée de services",
      });
    }
  }

  const ouverts = liquidees.minimaDePension.filter((eligible) => eligible.ouvert);
  if (avantagesNonContributifs && ouverts.length > 0) {
    // LE MINIMUM DE PENSION DE LA SNCF : la pension d'ancienneté ne peut être
    // inférieure au montant de l'article 15, IV ; il se compare à la pension
    // et à ses deux surcotes, s'y substitue, et la majoration pour enfants se
    // calcule sur lui. Voir le Python.
    let releveSncf = 0.0;
    const partsSncf = [];
    const plancher = minimumDePensionSncf(moteur, anneeLiquidation, carriere.moisLiquidation);
    for (const eligible of ouverts) {
      const pension = pensions[eligible.indice];
      const parentale = surcoteParentale(eligible.indice, pension);
      const normale = pension.montant + parentale;
      if (plancher !== null && normale > 0 && normale < plancher[0]) {
        const complement = plancher[0] - pension.montant;
        releveSncf += complement;
        partsSncf.push([pension.regime, complement]);
        fiabiliteGlobale = Math.min(fiabiliteGlobale, plancher[1]);
        pensions[eligible.indice] = {
          ...pension,
          montant: plancher[0],
          hors_ecretement: 0.0,
          detail: `${pension.detail} = `
            + `${formatFixe(pension.montant, 2, true)} €, `
            + (parentale
              ? `${formatFixe(normale, 2, true)} € avec la surcote parentale, `
              : "")
            + `porté au minimum de pension par + ${formatFixe(complement, 2, true)} €`,
        };
        parentaux.delete(eligible.indice);
      }
    }
    if (releveSncf > 0) {
      total += releveSncf;
      avantages.push({
        code: "minimum_pension_sncf",
        libelle: "Minimum de pension de la SNCF",
        montant: releveSncf,
        detail: "article 15 du décret n° 2008-639, sur la pension d'ancienneté",
        // La pension relevée : sa réversion est portée à 54 % du minimum
        // (article 18), quoi que sa revalorisation en fasse.
        par_regime: partsSncf,
      });
    }
  }

  const deMayotte = liquidees.minimaDeMayotte ?? [];
  if (avantagesNonContributifs && deMayotte.length > 0) {
    // LE MINIMUM DE MAYOTTE (décret n° 2003-589, article 15) : la pension de
    // vieillesse « ne peut être inférieure » au minimum, qui la remplace ; la
    // majoration pour enfants vient après. Voir `minimumDeMayotte`.
    let releveMayotte = 0.0;
    for (const eligible of deMayotte) {
      const pension = pensions[eligible.indice];
      const { montant: minimum, fiabilite, detail } = eligible.minimum;
      if (pension.montant < minimum) {
        const complement = minimum - pension.montant;
        releveMayotte += complement;
        fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabilite);
        pensions[eligible.indice] = {
          ...pension,
          montant: minimum,
          hors_ecretement: 0.0,
          detail: `${pension.detail} = ${formatFixe(pension.montant, 2, true)} €, porté au `
            + `minimum de Mayotte par + ${formatFixe(complement, 2, true)} € (${detail} = `
            + `${formatFixe(minimum, 2, true)} €)`,
        };
      }
    }
    if (releveMayotte > 0) {
      total += releveMayotte;
      avantages.push({
        code: "minimum_de_mayotte",
        libelle: "Minimum de pension de Mayotte",
        montant: releveMayotte,
        detail: "article 15 du décret n° 2003-589, aux conditions du taux plein",
      });
    }
  }

  // LA PENSION COMPLÈTE D'UNE RETRAITE PROGRESSIVE (droit/progressive.js) :
  // elle ne peut être inférieure à la pension provisoire, revalorisée ; avant
  // le décret du 8 juin 2006, elle l'était. Le plancher se compare à la
  // pension qui porte sa surcote parentale, et l'efface quand il l'emporte :
  // voir le Python, qui cite la circulaire Cnav 2018/31. La caisse compare les
  // deux avec leur majoration pour enfants : au même taux, elle ne départage que
  // des pensions dont le salaire borne la majoration, chacune sous le sien.
  let plancherProgressive = 0.0;
  // Le salaire qui a liquidé chaque pension, celui de la provisoire pour celle qui la rejoint.
  const traitements = new Map(
    (liquidees.plafonds ?? []).map((eligible) => [eligible.indice, eligible.traitement]));
  for (const [regime, initiale, sienne = 0.0, sousPlafond = null] of planchers ? initiales : []) {
    pensions.forEach((pension, indice) => {
      if (pension.regime !== regime) {
        return;
      }
      const parentale = surcoteParentale(indice, pension);
      const normale = pension.montant + parentale;
      const bornee = avantagesNonContributifs && sousPlafond !== null && traitements.has(indice);
      const deLaComplete = bornee ? majorationBornee(moteur, carriere, regime, normale,
        [traitements.get(indice), surcotesL18.get(indice) + parentale]) : 0.0;
      const deLaProvisoire = bornee
        ? majorationBornee(moteur, carriere, regime, initiale, sousPlafond) : 0.0;
      // Au centime : le minimum garanti donne deux fois la même pension.
      if (recalcul && normale + deLaComplete > initiale + deLaProvisoire - 0.005) {
        return;
      }
      const ecart = initiale - pension.montant;
      plancherProgressive += ecart;
      total += ecart;
      aLeurPlancher.add(indice);
      if (sousPlafond !== null) {
        traitements.set(indice, sousPlafond[0]);
        surcotesL18.set(indice, sousPlafond[1]);
      }
      pensions[indice] = {
        ...pension,
        montant: initiale,
        hors_ecretement: sienne,
        detail: recalcul
          ? `${pension.detail} = ${formatFixe(pension.montant, 2, true)} €, `
            + (parentale
              ? `${formatFixe(normale, 2, true)} € avec la surcote parentale, `
              : "")
            + (initiale - normale > 0.005
              ? `porté à la pension provisoire revalorisée par + ${formatFixe(ecart, 2, true)} €`
              : `remplacé par la pension provisoire revalorisée, ${formatFixe(initiale, 2, true)} €, `
                + "plus forte avec sa majoration pour enfants")
          : "la pension provisoire de la retraite progressive, revalorisée : "
            + `${formatFixe(initiale, 2, true)} €, qui ne se recalcule pas avant le `
            + "8 juin 2006",
      };
      parentaux.delete(indice);
    });
  }

  // Surcote parentale (L. 351-1-2-1, L. 14, IV) : après les minima, avant la
  // majoration pour enfants qui se calcule sur la pension surcotée ; au code
  // des pensions, le minimum garanti se compare à la pension qui la porte, et
  // l'efface quand il l'emporte (voir plus haut), comme le plancher de la
  // retraite progressive. Elle ne
  // compte pas les mêmes trimestres que la surcote ordinaire — celle-ci
  // au-delà de l'âge légal, celle-là dans l'année qui le précède — et les deux
  // se cumulent, en UN coefficient sur la pension d'avant la surcote : voir le
  // Python, qui cite la CNRACL et D. 351-2-1.
  // Celle de l'exploitante, que ses minima retirent avec l'autre.
  let surcoteDeLExploitante = 0.0;
  if (parentaux.size > 0) {
    let gainParental = 0.0;
    let trimestresParentaux = 0;
    for (const [indice, trimestres] of parentaux) {
      const pension = pensions[indice];
      const avantSurcote = avantLaSurcote(indice, pension);
      const supplement = surcoteParentale(indice, pension);
      const arrete = avantSurcote * tauxParental * trimestres - supplement;
      pensions[indice] = {
        ...pension,
        montant: pension.montant + supplement,
        // Les derniers trimestres cèdent les premiers, ceux d'après l'âge légal.
        hors_ecretement: Math.max(0.0, (pension.hors_ecretement ?? 0.0) - arrete),
        detail: `${pension.detail}, surcote parentale `
          + `${formatPourcentage(tauxParental * trimestres, 2)} de `
          + `${formatFixe(avantSurcote, 2, true)} €`
          + (arrete > 0.0 ? ", arrêtée au salaire" : ""),
      };
      if (liquidees.agricole?.indice === indice) {
        surcoteDeLExploitante = tauxParental * trimestres;
      }
      gainParental += supplement;
      trimestresParentaux = Math.max(trimestresParentaux, trimestres);
      if (surcotesL18.has(indice)) {
        // La surcote parentale du fonctionnaire majore la pension « dans les
        // mêmes conditions que celles prévues au III » (L. 14, IV).
        surcotesL18.set(indice, surcotesL18.get(indice) + supplement);
      }
    }
    if (gainParental > 0) {
      total += gainParental;
      fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabiliteParentale);
      avantages.push({
        code: "surcote_parentale",
        libelle: "Surcote parentale",
        montant: gainParental,
        detail: `${formatPourcentage(tauxParental * trimestresParentaux, 2)} pour `
          + `${trimestresParentaux} trimestre`
          + `${trimestresParentaux > 1 ? "s" : ""} dans `
          + "l'année qui précède l'âge légal",
      });
    }
  }

  if (avantagesNonContributifs && carriere.nombre_enfants > 0) {
    let majoration = 0.0;
    let enfantInvalide = false;
    // Le plafond de l'Agirc-Arrco s'oppose à la majoration du RÉGIME qui le
    // porte, pas à celle de chacune de ses fiches : un seau par régime du
    // plafond (`plafond_majoration_regime`), l'Arrco et l'Agirc chacun le
    // leur de 2012 à 2018, toute la complémentaire le même depuis 2019.
    // régime du plafond -> [majoration, plafond].
    const seaux = new Map();
    // [régime, part, seau ou null], dans l'ordre des pensions.
    const parts = [];
    // Le plafond de L. 18, au traitement qui a liquidé la pension de chaque
    // régime du code des pensions, et celui des régimes spéciaux qui l'écrivent.
    const plafonds = plafondsDeLaMajoration(moteur, carriere);
    // La pension proportionnelle du code de 1948 n'est pas majorée (art. 18, V).
    const proportionnelles = new Set((liquidees.plafonds ?? [])
      .filter((eligible) => eligible.proportionnelle).map((eligible) => eligible.indice));
    // L'allocation viagère du CESE non plus : son règlement ne majore que « les
    // pensions normales et les pensions de réversion » (article 18).
    for (const indice of liquidees.allocationsViageres ?? []) {
      proportionnelles.add(indice);
    }
    const de1922 = new Map(liquidees.pensionsDe1922 ?? []);
    const bornes = new Set();
    // LE JOUR OÙ L'ENFANT COMPTE : à ses seize ans dans la fonction publique et la
    // plupart des régimes spéciaux, après le départ s'il le faut. La majoration
    // servie au départ est celle des enfants qui ont cet âge ; la part des autres
    // s'écrit en étapes (`a_venir`).
    const ages = agesDesEnfants(moteur, carriere);
    const attendus = new Set();
    const ajouts = [];
    // Le taux de chaque régime, au fil des mêmes jours.
    const tauxAuFil = [];
    // SANS LE COEFFICIENT D'ANTICIPATION, là où la caisse la calcule ainsi :
    // la majoration se pose sur l'allocation que le coefficient n'a pas
    // réduite, et le plafond la borne ensuite. Voir le Python.
    const anticipations = new Map(liquidees.anticipations ?? []);
    const sansAnticipation = regimesSansAnticipation(
      moteur, dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET);
    // LE POURCENTAGE DE SERVICE DE L'AGIRC, de 1995 à 1997 : la part de la date
    // d'effet, puis celle de chaque 1er janvier où il change ; la dernière,
    // celle de 1997, reste. Ce qu'elles servent au-delà d'elle s'écrit en
    // étapes (`a_charge`), que la revalorisation suit et que la réversion ne
    // reprend pas. Aucune majoration pour enfants à charge n'est servie avant
    // 1999 : leurs étapes ne s'y mêlent pas. Voir le Python.
    const suitLeService = regimesSuivantLeService(
      moteur, dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET);
    // date -> [[régime, ce que la part sert au-delà de celle de 1997], …].
    const auDelaDuService = new Map();
    for (const [indice, pension] of pensions.entries()) {
      if (pension.montant <= 0.0 || proportionnelles.has(indice)) {
        continue;
      }
      const regime = moteur.catalogue.obtenir(pension.regime);
      const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
      if (periode === null
          || !periode.avantages_non_contributifs.includes("majoration_enfants")) {
        continue;
      }
      // Le titre B de la CCI de Paris n'a « ni bonification ni majoration »
      // (titre B, article 3).
      if (titreDeLaCciParis(moteur, periode, carriere,
        dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET)?.titreA === false) {
        continue;
      }
      const age = ages.get(pension.regime) ?? null;
      const auFil = age === null ? [] : tauxAuFilDesEnfants(regime, carriere, periode, age,
        dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET);
      let taux = age === null ? tauxDeSesEnfants(regime, carriere, periode)
        : auFil[auFil.length - 1][1];
      const points = pointsAcquis.get(pension.regime) ?? 0.0;
      const majores = pointsMajores.get(pension.regime) ?? 0.0;
      if (majores > 0.0 && points > 0.0) {
        // CHAQUE POINT À SON TAUX, celui de son année d'acquisition.
        taux = (majorationPoints.get(pension.regime) + taux * (points - majores)) / points;
      }
      if (taux <= 0) {
        continue;
      }
      const coefficient = sansAnticipation.has(pension.regime)
        ? (anticipations.get(pension.regime) ?? 1.0) : 1.0;
      // Le coefficient qui reste dans la part, que la réversion ne garde pas.
      const restant = sansAnticipation.has(pension.regime)
        ? 1.0 : (anticipations.get(pension.regime) ?? 1.0);
      let part = (pension.montant / coefficient) * taux;
      // LES CHEMINS DE FER SECONDAIRES (loi du 22 juillet 1922, article 12,
      // 4°) : la pension d'ancienneté seule pour l'agent parti avant le
      // 1er octobre 1968, et jamais au-delà du dernier salaire d'activité.
      if (de1922.has(indice)) {
        part = liquider.majorationDe1922(moteur, carriere, pension.montant, part,
          de1922.get(indice));
        if (part <= 0.0) {
          continue;
        }
      }
      const plafondDuTraitement = plafonds.find((p) => p.regimes.includes(pension.regime));
      if (plafondDuTraitement && traitements.has(indice)) {
        const sous = majorationSousLeTraitement(
          pension.montant, part, traitements.get(indice), surcotesL18.get(indice),
          plafondDuTraitement.surcote === "hors_du_plafond");
        if (sous < part) {
          fiabiliteGlobale = Math.min(fiabiliteGlobale,
            fiabiliteDepuisTexte(plafondDuTraitement.fiabilite));
          part = sous;
          // Au centime : 80 % du salaire et 25 % de surcote en font tout juste le tout.
          if (part < 0.005) {
            pensions[indice] = {
              ...pension,
              detail: `${pension.detail} ; pas de majoration pour enfants, la pension `
                + "atteint déjà le salaire",
            };
            continue;
          }
          bornes.add(plafondDuTraitement.borne);
        }
      }
      if (auFil.length > 1) {
        // Chaque étape sous le plafond que la dernière a rencontré, s'il a mordu.
        const servie = (duJour) => Math.min((pension.montant / coefficient) * duJour, part);
        const auDepart = servie(auFil[0][1]);
        for (const [jour, duJour, attendu] of auFil.slice(1)) {
          if (servie(duJour) > auDepart) {
            ajouts.push([jour, indice, pension.regime, servie(duJour) - auDepart]);
            attendus.add(attendu);
          }
        }
        [[, taux]] = auFil;
        part = auDepart;
      }
      let auDela = 0.0;
      const servis = suitLeService.has(pension.regime)
        ? moteur.majorationsEnfantsPoints.etapes(
          pension.regime, anneeLiquidation, carriere.nombre_enfants, anneeLiquidation)
        : [];
      const aLEffet = servis.length > 0 ? moteur.majorationsEnfantsPoints.taux(
        pension.regime, anneeLiquidation, carriere.nombre_enfants, anneeLiquidation) : null;
      if (aLEffet) {
        const finale = part * (servis[servis.length - 1][1] / aLEffet);
        auDela = part - finale;
        const debut = dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET;
        for (const [depuis, servi] of [[debut, part], ...servis.map(
          ([annee, taux]) => [`${annee}-01-01`, part * (taux / aLEffet)])]) {
          const deLaDate = auDelaDuService.get(depuis) ?? [];
          if (servi - finale !== 0.0) {
            deLaDate.push([pension.regime, servi - finale]);
          }
          auDelaDuService.set(depuis, deLaDate);
        }
      }
      const [codeDuPlafond, periodeDuPlafond] = regimeDuPlafond(
        moteur, pension.regime, periode, carriere.dateLiquidation);
      const plafond = periodeDuPlafond === null ? null : plafondMajoration(
        moteur, codeDuPlafond, periodeDuPlafond, carriere, anneeLiquidation,
      );
      let seau = null;
      if (plafond === null) {
        majoration += part;
      } else {
        seau = periodeDuPlafond.plafond_majoration_regime ?? "";
        const cumul = seaux.get(seau) ?? [0.0, plafond, 0.0];
        cumul[0] += part;
        cumul[1] = Math.max(cumul[1], plafond);
        cumul[2] += (part - auDela) / restant;
        seaux.set(seau, cumul);
      }
      if (part > 0.0) {
        parts.push([pension.regime, part, seau, (part - auDela) / restant]);
      }
      tauxAuFil.push(auFil.length > 1 ? auFil : [["", taux]]);
      enfantInvalide ||= Boolean(periode.majoration_enfant_invalide);
    }
    const plafonnee = seaux.size > 0;
    const retenues = new Map();
    const retenuesSans = new Map();
    for (const [seau, [cumul, plafond, cumulSans]] of seaux) {
      majoration += Math.min(cumul, plafond);
      retenues.set(seau, cumul > plafond ? plafond / cumul : 1.0);
      retenuesSans.set(seau, cumulSans > plafond ? plafond / cumulSans : 1.0);
    }
    if (majoration > 0 || ajouts.length > 0) {
      total += majoration;
      // Les taux de la Banque de France ne sont pas ronds : 8,5 %, puis 4,25 %.
      const enDire = (jour, depuis = "") => {
        const taux = Math.max(...tauxAuFil.map((sien) => etapeAu(sien, jour)));
        return [`jusqu'à ${formatG(taux * 100, 4)}% selon le régime${depuis}`,
          ...(plafonnee ? ["plafonnée en euros à la complémentaire"] : []), ...bornes].join(", ");
      };
      const depart = dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET;
      const detail = majoration > 0 ? enDire(depart) : RIEN_AU_DEPART;
      const aVenir = ajouts.length === 0 ? [] : etapesAVenir(depart, ajouts);
      avantages.push({
        code: "majoration_enfants",
        libelle: libelleDeLaMajoration(carriere, enfantInvalide),
        montant: majoration,
        detail,
        par_regime: parts.map(([code, part, seau]) => [
          code, part * (seau === null ? 1.0 : retenues.get(seau)),
        ]),
        // LA MÊME, SANS LE COEFFICIENT D'ANTICIPATION, sous le même plafond :
        // ce que la réversion reprend quand sa version le dit
        // (`majoration_sans_anticipation`, fiche `reversion_agirc_arrco`).
        // Voir le Python.
        par_regime_sans_anticipation: parts.map(([code, , seau, sans]) => [
          code, sans * (seau === null ? 1.0 : retenuesSans.get(seau)),
        ]),
        ...(auDelaDuService.size > 0
          ? { a_charge: [...auDelaDuService.entries()].sort(([a], [b]) => (a < b ? -1 : 1)) }
          : {}),
        ...(aVenir.length > 0 ? { a_venir: aVenir } : {}),
      });
      if (aVenir.length > 0) {
        enfantsAuFil = {
          details: aVenir.map(([jour], rang) => [jour,
            rang === 0 ? detail : enDire(jour, ` depuis ${moisDuJour(jour)}`)]),
          attendus: [...attendus], bornes: [...bornes],
        };
      }
    }
  }

  // LA MAJORATION POUR ENFANTS À CHARGE de la complémentaire, qui remplace
  // celle des enfants nés ou élevés quand elle est plus forte, tant qu'ils
  // restent à charge : ce qu'elle y ajoute s'écrit dans la même majoration, et
  // ses étapes disent jusqu'à quand. Voir le Python.
  if (avantagesNonContributifs && carriere.nombre_enfants > 0) {
    const rang = avantages.findIndex((a) => a.code === MAJORATION_ENFANTS);
    const nesEleves = new Map();
    for (const [code, part] of (rang >= 0 ? avantages[rang].par_regime : [])) {
      nesEleves.set(code, (nesEleves.get(code) ?? 0.0) + part);
    }
    const aCharge = majorationPourEnfantsACharge(
      moteur, carriere, dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET,
      pensions, new Map(liquidees.anticipations ?? []), nesEleves);
    if (aCharge !== null) {
      const ajouts = new Map(aCharge.etapes[0][1]);
      let ajout = 0.0;
      for (const valeur of ajouts.values()) ajout += valeur;
      total += ajout;
      const fin = aCharge.etapes[aCharge.etapes.length - 1][0];
      const texte = `${aCharge.enfants} enfant${aCharge.enfants > 1 ? "s" : ""} à charge, `
        + `${formatPourcentage(aCharge.taux, 0)} par enfant à la complémentaire jusqu'en `
        + `${new DateMois(Number(fin.slice(0, 4)), Number(fin.slice(5, 7)))}`;
      if (rang < 0) {
        avantages.push({
          code: MAJORATION_ENFANTS,
          libelle: "Majoration pour enfants à charge",
          montant: ajout,
          detail: texte,
          par_regime: aCharge.etapes[0][1],
          a_charge: aCharge.etapes,
        });
      } else {
        const ancienne = avantages[rang];
        const vus = new Set(ancienne.par_regime.map(([code]) => code));
        avantages[rang] = {
          ...ancienne,
          montant: ancienne.montant + ajout,
          detail: `${ancienne.detail} ; ${texte}`,
          par_regime: [
            ...ancienne.par_regime.map(([code, part]) => [
              code, ajouts.has(code) ? part + ajouts.get(code) : part]),
            ...aCharge.etapes[0][1].filter(([code]) => !vus.has(code)),
          ],
          a_charge: aCharge.etapes,
        };
        if (enfantsAuFil !== null) {
          enfantsAuFil.details = enfantsAuFil.details.map(([jour, detail]) => [jour,
            detail === RIEN_AU_DEPART ? texte : `${detail} ; ${texte}`]);
        }
      }
    }
    if (enfantsAuFil !== null) {
      avantages[rang].detail = detailAuFil([enfantsAuFil], avantages[rang],
        dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET);
    }
  }

  // LA MAJORATION POUR CONJOINT À CHARGE de la pension du régime général : celle
  // de la date d'effet s'ajoute à la pension, et ses étapes s'y écrivent, que la
  // revalorisation sert à chaque échéance. Voir le Python.
  if (avantagesNonContributifs && carriere.conjoint !== null) {
    const dateEffet = dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET;
    const regle = moteur.fichesDatees.regle(FICHE_DU_CONJOINT, dateEffet);
    const indice = (!regle || !regle.existe) ? -1 : pensions.findIndex(
      (p) => regle.regimes.includes(p.regime) && p.montant > 0.0);
    if (indice >= 0) {
      const base = pensions[indice];
      const regime = moteur.catalogue.obtenir(base.regime);
      const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
      const proratisation = periode === null ? ouverture.requis
        : liquider.dureeProratisation(moteur, periode, carriere, ouverture.requis)[0];
      const etapes = majorationPourConjointACharge(
        moteur, carriere, dateEffet, durees.trimestresParRegime.get(base.regime) ?? 0,
        proratisation, substitution(moteur, carriere) !== null, base.montant);
      if (etapes.length > 0) {
        const auDepart = majorationDuConjoint(etapes, dateEffet);
        const [debut, premiere] = etapes[0];
        const texte = auDepart > 0.0
          ? `majoration pour conjoint à charge, ${formatFixe(auDepart, 2, true)} €`
          : `majoration pour conjoint à charge de ${formatFixe(premiere, 2, true)} € à compter de `
            + `${new DateMois(Number(debut.slice(0, 4)), Number(debut.slice(5, 7)))}`;
        pensions[indice] = {
          ...base, montant: base.montant + auDepart, detail: `${base.detail} ; ${texte}`,
          conjoint: etapes,
        };
        if (auDepart > 0.0) {
          total += auDepart;
          avantages.push({
            code: "majoration_conjoint_a_charge",
            libelle: "Majoration pour conjoint à charge",
            montant: auDepart,
            detail: `le conjoint a ${Math.trunc(Number(regle.age))} ans ; `
              + `${formatFixe(auDepart, 2, true)} € par an, sans revalorisation`,
            par_regime: [[base.regime, auDepart]],
          });
        }
      }
    }
  }

  // LA MAJORATION DU COMMERÇANT DONT LE CONJOINT A L'ÂGE (régime des conjoints
  // de l'Organic, 1973-2003) : une fraction de sa pension alignée, qui s'y
  // ajoute et se revalorise avec elle ; la réversion se compte sans elle
  // (`majoration_des_conjoints`).
  if (avantagesNonContributifs && carriere.conjoint !== null) {
    const dateEffet = dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET;
    const regle = moteur.fichesDatees.regle(FICHE_DES_CONJOINTS_COMMERCANTS, dateEffet);
    const indice = (!regle || !regle.existe) ? -1
      : pensions.findIndex((p) => p.regime === regle.regime_de_base && p.montant > 0.0);
    if (indice >= 0) {
      const base = pensions[indice];
      // La majoration pour conjoint à charge servie au départ, par quelque
      // pension que ce soit, s'en déduit (règlement de 1976, article 2).
      let aCharge = 0.0;
      for (const p of pensions) aCharge += majorationDuConjoint(p.conjoint, dateEffet);
      const majoration = majorationDesConjointsCommercants(moteur, carriere, dateEffet,
        base.montant - majorationDuConjoint(base.conjoint, dateEffet),
        durees.trimestresParRegime, aCharge);
      if (majoration !== null) {
        const texte = `majoration pour conjoint de ${majoration.inapte ? "soixante" : "soixante-cinq"} ans, `
          + `${formatPourcentage(majoration.taux, 2)}, ${formatFixe(majoration.montant, 2, true)} €`;
        pensions[indice] = {
          ...base, montant: base.montant + majoration.montant, detail: `${base.detail} ; ${texte}`,
          majoration_des_conjoints: majoration.montant,
        };
        total += majoration.montant;
      }
    }
  }

  // LES DEUX MINIMA DES EXPLOITANTS AGRICOLES, après la majoration pour
  // enfants, que leurs plafonds comptent : la pension majorée de référence
  // relève la pension de base, puis le complément différentiel ajoute des
  // points de RCO, en comptant la pension relevée. Voir le Python.
  const agricole = liquidees.agricole ? {
    ...liquidees.agricole,
    surcote: liquidees.agricole.surcote + surcoteDeLExploitante,
  } : null;
  if (avantagesNonContributifs && agricole !== null) {
    // Mesurer les met à zéro quand le total des pensions les borne.
    const etrangeres = mesure ? Infinity : etranger.pensionsEtrangeresServies(
      moteur.macro, carriere, carriere.dateLiquidation);
    let base = pensions[agricole.indice];
    // Avant 2009, les plans de revalorisation portent la retraite
    // proportionnelle du chef à un minimum de points (1997 à 2008).
    const proportionnelle = majorationRetraiteProportionnelle(
      moteur, carriere, agricole, base, durees.trimestresParRegime.get(base.regime) ?? 0);
    exploitant = {
      regime: base.regime, carriere, eligible: agricole,
      trimestres: durees.trimestresParRegime.get(base.regime) ?? 0,
      pension: base, plans: proportionnelle, pmr: 0.0,
      chefReconstitue: dureeDeChefReconstituee(moteur, carriere, agricole, base,
        durees.trimestresParRegime.get(base.regime) ?? 0),
    };
    if (proportionnelle !== null) {
      base = {
        ...base,
        montant: base.montant + proportionnelle.complement,
        detail: `${base.detail} = ${formatFixe(base.montant, 2, true)} €, retraite `
          + `proportionnelle majorée par + ${formatFixe(proportionnelle.complement, 2, true)} €`,
      };
      pensions[agricole.indice] = base;
      total += proportionnelle.complement;
      fiabiliteGlobale = Math.min(fiabiliteGlobale, proportionnelle.fiabilite);
      avantages.push({
        code: "majoration_retraite_proportionnelle",
        libelle: "Majoration de la retraite proportionnelle",
        montant: proportionnelle.complement,
        detail: detailDesPlans(proportionnelle),
        par_regime: [[base.regime, proportionnelle.complement]],
      });
    }
    const majoree = pensionMajoree(moteur, carriere, agricole, base,
      total + servies + etrangeres);
    if (majoree !== null && majoree.complement > 0.0) {
      pensions[agricole.indice] = {
        ...base,
        montant: base.montant + majoree.complement,
        detail: `${base.detail} = ${formatFixe(base.montant, 2, true)} €, porté à la pension `
          + `majorée de référence par + ${formatFixe(majoree.complement, 2, true)} €`,
      };
      total += majoree.complement;
      exploitant.pmr = majoree.complement;
      fiabiliteGlobale = Math.min(fiabiliteGlobale, majoree.fiabilite);
      avantages.push({
        code: "pension_majoree_reference",
        libelle: "Pension majorée de référence",
        montant: majoree.complement,
        detail: `PMR ${formatFixe(majoree.entiere, 2, true)} € × `
          + `${majoree.duree - majoree.dureeReduite}/${majoree.reference}`
          + (majoree.dureeReduite
            ? ` + ${formatFixe(majoree.reduite, 2, true)} € × ${majoree.dureeReduite}/`
              + `${majoree.reference}`
            : "")
          + ", au taux plein"
          + (majoree.reversion
            ? `, moins ${formatFixe(majoree.reversion, 2, true)} € de réversion du régime`
            : "")
          + (majoree.complement < majoree.avantEcretement - 1e-9
            ? `, écrêtée au plafond de ${formatFixe(majoree.plafond, 2, true)} € de toutes `
              + "les pensions"
            : ""),
        par_regime: [[base.regime, majoree.complement]],
      });
    }
    // Le complément ne s'ajoute qu'à la RCO dont la période le déclare.
    const indiceRco = pensions.findIndex((p) => p.regime === RCO);
    let periodeRco = null;
    if (indiceRco >= 0) {
      const regimeRco = moteur.catalogue.obtenir(RCO);
      periodeRco = periodeDeLiquidation(regimeRco, carriere.dateLiquidation);
    }
    const valeur = periodeRco !== null
      && periodeRco.avantages_non_contributifs.includes("complement_differentiel_rco")
      ? liquider.valeurDuPoint(moteur, RCO, carriere.dateLiquidation) : null;
    let differentiel = null;
    const pointsDeChef = pointsRcoDeChef(droits, carriere);
    if (indiceRco >= 0 && valeur !== null) {
      const rco = pensions[indiceRco];
      differentiel = complementDifferentiel(
        moteur, carriere, agricole, pensions[agricole.indice].montant, rco.montant,
        pointsDeChef, valeur[0], total + servies + etrangeres);
      if (differentiel !== null) {
        pensions[indiceRco] = {
          ...rco,
          montant: rco.montant + differentiel.montant,
          detail: `${rco.detail} = ${formatFixe(rco.montant, 2, true)} €, complément `
            + `différentiel de ${formatFixe(differentiel.points, 0, true)} points`,
        };
        total += differentiel.montant;
        fiabiliteGlobale = Math.min(fiabiliteGlobale, differentiel.fiabilite, valeur[1]);
        avantages.push({
          code: "complement_differentiel_rco",
          libelle: "Complément différentiel de la complémentaire agricole",
          montant: differentiel.montant,
          detail: `${formatFixe(differentiel.points, 0, true)} points : `
            + `${formatPourcentage(differentiel.pourcentage, 0)} de 1 820 heures au SMIC `
            + `net agricole de ${formatFixe(differentiel.smicNet, 4)} €, `
            + `${formatFixe(differentiel.cible, 2, true)} € par an, × ${differentiel.duree}/`
            + `${differentiel.reference}`
            + (differentiel.plafonne ? ", plafonné" : ""),
          par_regime: [[RCO, differentiel.montant]],
        });
      }
    }
    // LE RELÈVEMENT DE SEPTEMBRE 2023 ouvre au taux plein les points gratuits et
    // le complément de la RCO des pensions prises avant (`releverLesExploitants`) :
    // ce qu'il relira s'écrit ici.
    if (indiceRco >= 0) {
      let gratuits = 0.0;
      if (!droits.gratuits.has(RCO) && periodeRco !== null
          && periodeRco.points_gratuits !== null && periodeRco.points_gratuits !== undefined
          && !(contexte !== null && contexte.neutralise("points_gratuits"))) {
        gratuits = pointsGratuits(moteur, periodeRco, carriere, durees.parAnnee.assurance,
          durees.trimestres, carriere.age_liquidation || 0.0, true)[0];
      }
      chef = {
        regime: pensions[agricole.indice].regime, eligible: agricole,
        points: pointsDeChef, gratuits, complement: differentiel !== null,
      };
    }
  }

  // LES SUPPLÉMENTS DE PENSION des primes soumises à retenue — celui de
  // l'aide-soignant —, après le minimum garanti et les majorations, qui ne
  // les lisent pas. Voir le Python.
  for (const supplement of liquidees.supplements ?? []) {
    const pension = pensions[supplement.indice];
    pensions[supplement.indice] = {
      ...pension, montant: pension.montant + supplement.montant,
      detail: `${pension.detail} ; ${supplement.detail}`,
    };
    total += supplement.montant;
  }

  // LES VERSEMENTS UNIQUES, en dernier : ils lisent la pension complétée,
  // minimum, majorations et compléments compris.
  const fiabiliteVersee = verserEnCapital(moteur, carriere, pensions, avantages,
    pointsAcquis, nature, premiereRetraite,
    new Map([...(liquidees.anticipations ?? []), ...(liquidees.surcotesDesPoints ?? [])]),
    new Set([...droits.cumulCotisations].filter(([, cumul]) => cumul > 0.0)
      .map(([code]) => code)));
  if (fiabiliteVersee !== null) {
    fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabiliteVersee);
  }

  // Ce que toutes les pensions laissent sous le plafond du minimum contributif ;
  // celle qu'il porte y compte, même versée en capital. Et ce que lui-même y prend,
  // entier, avec la majoration pour enfants qui se calcule sur lui : celui d'une
  // pension servie à son plancher n'y prend rien.
  if (minimumEcrete !== null) {
    const libres = minimumEcrete.entiers.filter(([indice]) => !aLeurPlancher.has(indice));
    minimumEcrete = {
      planchers: aLeurPlancher.size,
      marge: minimumEcrete.marge - pensions.reduce((somme, pension, indice) => somme
        + auPlafond(regardeesDuMinimum.has(indice) ? { ...pension, capital: null } : pension,
          avantages), 0.0),
      prise: libres.reduce((somme, [indice, complement]) => somme + complement
        * (1.0 + majorationDuRegime(avantages, pensions[indice].regime) / pensions[indice].montant),
      0.0),
      avant_ecretement: libres.reduce((somme, [, complement]) => somme + complement, 0.0),
      par_regime: libres.map(([indice, complement]) => [
        pensions[indice].regime, complement * partDuMinimum]),
    };
  }

  return new Complements({
    personne: carriere.personne,
    regimes: pensions,
    avantages,
    total,
    minimumApplique,
    fiabilite: fiabiliteGlobale,
    plancher: plancherProgressive,
    minimumEcrete,
    petitesPensions,
    chef,
    exploitant,
    enfantsAuFil,
    auMinimum,
  });
}

/**
 * Le seuil d'une date d'effet : le dernier du barème, `[[AAAA-MM-JJ, euros], ...]`,
 * dont la date ne la passe pas ; null avant le premier.
 */
export function seuilALaDate(seuils, dateEffet) {
  let retenu = null;
  for (const [debut, seuil] of seuils) {
    if (String(debut) <= dateEffet) {
      retenu = Number(seuil);
    }
  }
  return retenu;
}

/**
 * Le coefficient de la table d'une version, à l'âge révolu de `age`, et cet
 * âge ; un âge hors de la table prend celui de son bout. Voir
 * `coefficient_du_versement` du Python.
 */
export function coefficientDuVersement(regle, age) {
  const revolu = Math.trunc(age + 1e-9);
  const coefficients = regle.coefficients;
  const rang = Math.min(Math.max(revolu - Math.trunc(regle.coefficients_depuis), 0),
    coefficients.length - 1);
  return [Number(coefficients[rang]), revolu];
}

/**
 * Le salaire de référence, prix d'achat du point, de `regime` en `annee` :
 * publié, ou, au-delà du dernier barème, le dernier publié mené comme la valeur
 * de service du point. Voir `salaire_de_reference_points` du Python.
 */
export function salaireDeReferencePoints(moteur, regime, annee) {
  const achat = moteur.valeursPoint.achat(regime, annee);
  if (achat !== null) {
    return [achat[0], achat[2]];
  }
  const derniere = moteur.valeursPoint.derniereAnneeAchetee(regime);
  if (derniere === null || annee < derniere) {
    return null;
  }
  const publie = moteur.valeursPoint.achat(regime, derniere);
  const valeurAlors = liquider.valeurDuPoint(moteur, regime, derniere);
  const valeur = liquider.valeurDuPoint(moteur, regime, annee);
  if (publie === null || valeurAlors === null || valeur === null || valeurAlors[0] <= 0) {
    return null;
  }
  return [publie[0] * valeur[0] / valeurAlors[0],
    Math.min(publie[2], valeur[1], Fiabilite.MOYENNE)];
}

/**
 * Les petites pensions que leur régime ne sert pas : un versement unique les
 * remplace, que `pensions` porte désormais (`capital`), chacune avec la formule
 * qui le dit ; son montant annuel reste celui de la pension remplacée. Rend la
 * fiabilité des barèmes lus quand un versement remplace une pension, null
 * sinon. Le versement forfaitaire unique du régime général, celui de
 * l'Agirc-Arrco (ou de l'Arrco et de l'Agirc), celui de l'Ircantec, ceux du RAAP
 * et du RACL de l'IRCEC, le capital unique de la CAVAMAC ; jamais la retraite
 * progressive. Voir `verser_en_capital` du Python.
 */
/**
 * Les pensions de `retenues` (des indices de `pensions`) que le versement
 * forfaitaire compare ensemble au seuil : la pension alignée d'un artisan ou
 * d'un commerçant, que `totalises` nomme, avec les avantages de ses périodes
 * d'avant 1973 qu'il lui associe (D. 634-9) ; chaque autre pension seule.
 * Chaque pension est d'un seul groupe.
 */
export function groupesDuVersement(pensions, retenues, totalises) {
  const pris = new Set();
  const groupes = [];
  for (const indice of retenues) {
    const compagnons = totalises[pensions[indice].regime];
    if (compagnons === undefined) {
      continue;
    }
    const groupe = [indice, ...retenues.filter((autre) => !pris.has(autre)
      && compagnons.includes(pensions[autre].regime))];
    for (const membre of groupe) pris.add(membre);
    groupes.push(groupe);
  }
  for (const indice of retenues) {
    if (!pris.has(indice)) groupes.push([indice]);
  }
  return groupes;
}

export function verserEnCapital(moteur, carriere, pensions, avantages, pointsAcquis,
  nature = "definitive", premiereRetraite = null, coefficients = new Map(),
  auRendement = new Set()) {
  const dateEffet = dateDEffet(carriere);
  if (dateEffet === null || nature === "provisoire") {
    return null;
  }
  const enfants = new Map();
  for (const avantage of avantages) {
    if (avantage.code === "majoration_enfants") {
      for (const [code, part] of avantage.par_regime) {
        enfants.set(code, (enfants.get(code) ?? 0.0) + part);
      }
    }
  }
  const fiabilites = [];
  const sansCapital = (pension) => pension.capital === undefined || pension.capital === null;
  const annuelle = (pension) => pension.montant + (enfants.get(pension.regime) ?? 0.0);
  const remplacer = (indice, capital, formule) => {
    pensions[indice] = { ...pensions[indice], capital,
      detail: pensions[indice].detail + formule };
  };

  // LE RÉGIME GÉNÉRAL, et la base des artisans et des commerçants que L. 634-2
  // lui soumet : quinze annuités, sous le seuil de la date d'effet ; la pension
  // alignée de ceux-ci se compare au seuil avec l'avantage de leurs périodes
  // d'avant 1973 (D. 634-9).
  let regle = moteur.fichesDatees.regle(FICHE_DU_VERSEMENT_FORFAITAIRE, dateEffet);
  const avant = (regle === null || !regle.existe) ? null
    : (regle.premiere_retraite_avant ?? null);
  if (regle !== null && regle.existe
      && (avant === null || (premiereRetraite !== null && premiereRetraite < String(avant)))) {
    const seuil = seuilALaDate(regle.seuils, dateEffet);
    const multiple = Math.trunc(regle.multiple);
    const totalises = regle.totalises ?? {};
    const retenues = [];
    pensions.forEach((pension, indice) => {
      if (seuil !== null && regle.regimes.includes(pension.regime)
          && pension.montant > 0.0 && sansCapital(pension)) {
        retenues.push(indice);
      }
    });
    for (const groupe of groupesDuVersement(pensions, retenues, totalises)) {
      const total = groupe.reduce((somme, indice) => somme + annuelle(pensions[indice]), 0.0);
      if (total >= seuil) {
        continue;
      }
      for (const indice of groupe) {
        const pension = pensions[indice];
        const montant = annuelle(pension);
        let ensemble = "";
        if (groupe.length > 1) {
          ensemble = Object.hasOwn(totalises, pension.regime)
            ? `, ${formatFixe(total, 2, true)} € avec l'avantage d'avant 1973`
            : `, ${formatFixe(total, 2, true)} € avec la pension des périodes d'après 1972`;
        }
        remplacer(indice, multiple * montant,
          ` ; ${formatFixe(montant, 2, true)} € par an`
          + (enfants.has(pension.regime) ? ", majoration pour enfants comprise" : "")
          + ensemble
          + `, sous le seuil de ${formatFixe(seuil, 2, true)} € : remplacée par un versement `
          + `forfaitaire unique de ${formatFixe(multiple * montant, 2, true)} €, ${multiple} fois `
          + "la pension annuelle");
        fiabilites.push(fiabiliteDepuisTexte(regle.fiabilite));
      }
    }
  }

  // LE RCI : une seule pension de ses points et de ceux du RCO et du NRCO,
  // versée en une fois sous quarante points, ou quand la base l'a été.
  regle = moteur.fichesDatees.regle(FICHE_DU_VERSEMENT_RCI, dateEffet);
  if (regle !== null && regle.existe) {
    const points = new Map();
    pensions.forEach((pension, indice) => {
      if (!regle.regimes.includes(pension.regime) || pension.montant <= 0.0
          || !sansCapital(pension)) {
        return;
      }
      const periode = periodeDeLiquidation(moteur.catalogue.obtenir(pension.regime),
        carriere.dateLiquidation);
      const valeur = liquider.valeurDuPoint(moteur, periode?.points_de ?? pension.regime,
        carriere.dateLiquidation);
      if (valeur !== null && valeur[0] > 0) {
        points.set(indice, pension.montant / valeur[0]);
      }
    });
    // La base de l'artisan et du commerçant, ou le régime général qui la
    // liquide quand elle ne sert rien.
    let bases = pensions.filter((pension) => regle.bases.includes(pension.regime)
      && pension.montant > 0.0);
    if (bases.length === 0) {
      bases = pensions.filter((pension) => pension.regime === regle.base_alignee);
    }
    const baseVersee = bases.some((pension) => !sansCapital(pension));
    const total = [...points.values()].reduce((somme, nombre) => somme + nombre, 0);
    const seuilPoints = Number(regle.seuil_points);
    const annee = carriere.anneeLiquidation;
    const reference = points.size > 0
      ? salaireDeReferencePoints(moteur, regle.point, annee) : null;
    if (reference !== null && (baseVersee || total < seuilPoints)) {
      const raison = baseVersee ? "sa pension de base versée en une fois"
        : `${formatFixe(total, 2, true)} points en tout, moins de `
          + `${formatFixe(seuilPoints, 0, true)}`;
      for (const [indice, nombre] of points) {
        remplacer(indice, nombre * reference[0],
          ` ; ${raison} : versée en capital, un versement forfaitaire unique de `
          + `${formatFixe(nombre * reference[0], 2, true)} € (${formatFixe(nombre, 2, true)} `
          + `points × revenu de référence de ${annee}, ${formatFixe(reference[0], 3)} €)`);
      }
      fiabilites.push(reference[1], fiabiliteDepuisTexte(regle.fiabilite));
    }
  }

  // L'AGIRC-ARRCO, ou l'Arrco et l'Agirc : chaque allocation, un groupe de
  // régimes, sa valeur viagère au coefficient de l'âge révolu.
  regle = moteur.fichesDatees.regle(FICHE_DU_VERSEMENT_AGIRC_ARRCO, dateEffet);
  if (regle !== null && regle.existe) {
    if (!MESURES_DU_VERSEMENT.includes(regle.mesure)) {
      throw new Error(`${FICHE_DU_VERSEMENT_AGIRC_ARRCO} : la mesure ${regle.mesure} n'est `
        + `pas de celles que le moteur connaît, ${MESURES_DU_VERSEMENT}`);
    }
    const [coefficient, age] = coefficientDuVersement(regle, carriere.age_liquidation || 0.0);
    for (const allocation of regle.allocations) {
      const membres = [];
      pensions.forEach((pension, indice) => {
        if (allocation.regimes.includes(pension.regime) && pension.montant > 0.0
            && sansCapital(pension)) {
          membres.push(indice);
        }
      });
      if (membres.length === 0) {
        continue;
      }
      const seuilPoints = Number(allocation.seuil_points);
      let mesure;
      let seuil;
      let unite;
      let dit;
      if (regle.mesure === "points") {
        mesure = membres.reduce(
          (somme, i) => somme + (pointsAcquis.get(pensions[i].regime) ?? 0.0), 0.0);
        seuil = seuilPoints;
        unite = "points";
        dit = `${formatFixe(mesure, 2, true)} points`;
      } else {
        const valeur = liquider.valeurDuPoint(moteur, allocation.point,
          carriere.dateLiquidation);
        if (valeur === null) {
          continue;
        }
        mesure = membres.reduce((somme, i) => somme + annuelle(pensions[i]), 0.0);
        seuil = seuilPoints * valeur[0];
        unite = "€";
        dit = `${formatFixe(mesure, 2, true)} € par an`;
        fiabilites.push(valeur[1]);
      }
      const sous = allocation.seuil_compris ? mesure <= seuil : mesure < seuil;
      if (mesure <= 0.0 || !sous) {
        continue;
      }
      let borne = allocation.seuil_compris
        ? `au plus ${formatFixe(seuilPoints, 0, true)} points`
        : `moins de ${formatFixe(seuilPoints, 0, true)} points`;
      if (unite === "€") {
        borne += `, ${formatFixe(seuil, 2, true)} €`;
      }
      for (const indice of membres) {
        const montant = annuelle(pensions[indice]);
        remplacer(indice, montant * coefficient,
          ` ; allocation de ${dit}, ${borne} : versée en capital, `
          + `${formatFixe(montant * coefficient, 2, true)} € (${formatFixe(montant, 2, true)} € `
          + `× ${formatFixe(coefficient, 1)} à ${age} ans)`);
      }
      fiabilites.push(fiabiliteDepuisTexte(regle.fiabilite));
    }
  }

  // L'IRCANTEC, et l'IGRANTE avant elle : les points, par le salaire de
  // référence de l'année d'avant. « Le total des points de retraite » que
  // l'article 25 compte et paie est celui que l'article 16 affecte du
  // coefficient d'anticipation ou de surcote, et que l'article 15 majore pour
  // enfants : la caisse compare au seuil, et paie, les points ainsi affectés
  // (M@rel, 22 novembre 2026). Ce total est celui du participant (arrêté du
  // 17 février 1960, article 22 ; du 30 décembre 1970, article 25) : les
  // pensions des régimes de la version se comptent ensemble — les deux
  // tranches de l'IGRANTE, et, dès 1971, les points repris de l'IGRANTE et de
  // l'IPACTE avec ceux de l'Ircantec —, au salaire de référence du régime
  // `point` de la version, celui de chaque pension à défaut.
  regle = moteur.fichesDatees.regle(FICHE_DU_VERSEMENT_IRCANTEC, dateEffet);
  if (regle !== null && regle.existe) {
    const annee = carriere.anneeLiquidation - 1;
    const seuilPoints = Number(regle.seuil_points);
    const membres = [];
    pensions.forEach((pension, indice) => {
      if (!regle.regimes.includes(pension.regime) || pension.montant <= 0.0
          || !sansCapital(pension)) {
        return;
      }
      const acquis = pointsAcquis.get(pension.regime) ?? 0.0;
      const coefficient = coefficients.get(pension.regime) ?? 1.0;
      const majoration = annuelle(pension) / pension.montant;
      membres.push({ indice, acquis, coefficient, majoration,
        points: acquis * coefficient * majoration });
    });
    const total = membres.reduce((somme, membre) => somme + membre.points, 0.0);
    if (total > 0.0 && total < seuilPoints) {
      for (const { indice, acquis, coefficient, majoration, points } of membres) {
        if (!(points > 0.0)) {
          continue;
        }
        const reference = salaireDeReferencePoints(moteur,
          regle.point ?? pensions[indice].regime, annee);
        if (reference === null) {
          continue;
        }
        let affectes = "";
        if (coefficient !== 1.0 || majoration !== 1.0) {
          affectes = ` (${formatFixe(acquis, 2, true)} acquis`
            + (coefficient !== 1.0 ? ` × coefficient ${formatFixe(coefficient, 4)}` : "")
            + (majoration !== 1.0 ? ` × majoration pour enfants ${formatFixe(majoration, 2)}` : "")
            + ")";
        }
        const ensemble = membres.length > 1
          ? `, ${formatFixe(total, 2, true)} points en tout` : "";
        remplacer(indice, points * reference[0],
          ` ; ${formatFixe(points, 2, true)} points${affectes}${ensemble}, moins de `
          + `${formatFixe(seuilPoints, 0, true)} : versée en capital, `
          + `${formatFixe(points * reference[0], 2, true)} € (${formatFixe(points, 2, true)} points `
          + `× salaire de référence de ${annee}, ${formatFixe(reference[0], 4)} €)`);
        fiabilites.push(reference[1], fiabiliteDepuisTexte(regle.fiabilite));
      }
    }
  }
  // L'IRCEC, depuis 2014 : sous un minimum de points, le RAAP (ses deux taux
  // ensemble) et le RACL ne servent pas de pension, mais un versement unique de
  // quinze annuités (arrêté du 21 novembre 2013, règlements du RAAP, articles 27
  // et 32, et du RACL, article 23). Le RACL sert la pension à qui la demande
  // expressément : le modèle ne prête cette demande à personne.
  regle = moteur.fichesDatees.regle(FICHE_DU_VERSEMENT_IRCEC, dateEffet);
  if (regle !== null && regle.existe) {
    for (const groupe of regle.groupes) {
      const membres = [];
      pensions.forEach((pension, indice) => {
        if (groupe.regimes.includes(pension.regime) && pension.montant > 0.0
            && sansCapital(pension)) {
          membres.push(indice);
        }
      });
      // Un régime que le modèle sert, en tout ou en partie, au rendement de
      // cotisations sans prix d'achat lu — le RACL, dont la valeur de service
      // n'est pas lue, les années du RAAP sans barème — ne se compare pas au
      // seuil : son compte de points est inconnu, ou incomplet.
      const comptes = membres.every((indice) => pointsAcquis.has(pensions[indice].regime)
        && !auRendement.has(pensions[indice].regime));
      const total = membres.reduce(
        (somme, indice) => somme + (pointsAcquis.get(pensions[indice].regime) ?? 0.0), 0.0);
      const seuilPoints = Number(groupe.seuil_points);
      if (membres.length === 0 || !comptes || !(total < seuilPoints)) {
        continue;
      }
      const annuites = Math.trunc(groupe.annuites);
      const debut = ` ; ${formatFixe(total, 2, true)} points, moins de `
        + `${formatFixe(seuilPoints, 0, true)} : remplacée par un versement forfaitaire unique de `;
      for (const indice of membres) {
        const pension = pensions[indice];
        if (groupe.base === "points") {
          // Les points par la valeur de service, sans la minoration de la
          // pension ni sa majoration (« points × valeur du point × 15 »).
          const periode = periodeDeLiquidation(moteur.catalogue.obtenir(pension.regime),
            carriere.dateLiquidation);
          let valeur = liquider.valeurDuPoint(moteur, periode?.points_de ?? pension.regime,
            carriere.dateLiquidation);
          if (valeur === null && periode?.valeur_point_euros !== null
              && periode?.valeur_point_euros !== undefined) {
            // La valeur de service de la fiche, comme la liquidation la lit.
            valeur = [liquider.valeurPointFiche(moteur, periode, carriere.anneeLiquidation),
              Fiabilite.MOYENNE];
          }
          if (valeur === null) {
            continue;
          }
          const points = pointsAcquis.get(pension.regime);
          remplacer(indice, annuites * points * valeur[0], debut
            + `${formatFixe(annuites * points * valeur[0], 2, true)} €, `
            + `${formatFixe(points, 2, true)} points × valeur de service `
            + `${formatFixe(valeur[0], 4)} € × ${annuites}`);
          fiabilites.push(valeur[1]);
        } else {
          const montant = annuelle(pension);
          remplacer(indice, annuites * montant, debut
            + `${formatFixe(annuites * montant, 2, true)} €, ${annuites} fois `
            + `la pension annuelle de ${formatFixe(montant, 2, true)} €`);
        }
      }
      fiabilites.push(fiabiliteDepuisTexte(groupe.fiabilite));
    }
  }

  // LA CAVAMAC, depuis juillet 2011 : sous 1 500 points acquis, un capital
  // unique de dix-huit fois la pension annuelle de ces points, versé au plus tôt
  // à l'âge du taux plein (statuts de 2011, article 21 ; règlement de 2026,
  // article 10). Servie au rendement, la pension n'a pas de compte de points :
  // ils sont la pension sans le coefficient de l'article 16, par la valeur de
  // service de la date d'effet ; la majoration pour enfants (article 18), un
  // avantage à part, n'entre ni dans le seuil ni dans le capital (Q19, D3).
  regle = moteur.fichesDatees.regle(FICHE_DU_CAPITAL_CAVAMAC, dateEffet);
  if (regle !== null && regle.existe) {
    const seuilPoints = Number(regle.seuil_points);
    const annuites = Math.trunc(regle.annuites);
    pensions.forEach((pension, indice) => {
      if (!regle.regimes.includes(pension.regime) || pension.montant <= 0.0
          || !sansCapital(pension)) {
        return;
      }
      const periode = periodeDeLiquidation(moteur.catalogue.obtenir(pension.regime),
        carriere.dateLiquidation);
      let valeur = liquider.valeurDuPoint(moteur, periode?.points_de ?? pension.regime,
        carriere.dateLiquidation);
      if (valeur === null && periode?.valeur_point_euros !== null
          && periode?.valeur_point_euros !== undefined) {
        valeur = [liquider.valeurPointFiche(moteur, periode, carriere.anneeLiquidation),
          Fiabilite.MOYENNE];
      }
      if (valeur === null || !(valeur[0] > 0.0)) {
        return;
      }
      const coefficient = coefficients.get(pension.regime) ?? 1.0;
      const nue = pension.montant / coefficient;
      const points = nue / valeur[0];
      if (!(points < seuilPoints - 1e-9)) {
        return;
      }
      const sansCoefficient = coefficient !== 1.0
        ? `, sans le coefficient ${formatFixe(coefficient, 4)}` : "";
      remplacer(indice, annuites * nue,
        ` ; ${formatFixe(points, 2, true)} points acquis (${formatFixe(nue, 2, true)} € par an`
        + `${sansCoefficient}, à ${formatFixe(valeur[0], 4)} € le point), moins de `
        + `${formatFixe(seuilPoints, 0, true)} : remplacée par un capital unique de `
        + `${formatFixe(annuites * nue, 2, true)} €, ${annuites} fois la pension annuelle `
        + "de ces points, versé au plus tôt à l'âge du taux plein");
      fiabilites.push(valeur[1], fiabiliteDepuisTexte(regle.fiabilite));
    });
  }
  return fiabilites.length > 0 ? Math.min(...fiabilites) : null;
}

/**
 * Ce que le total des pensions de L. 173-2 compte de `pension` : elle, et la
 * majoration pour enfants qu'elle porte à sa date d'effet ou à `quand`, sans la
 * surcote que R. 173-7 écarte (`hors_ecretement`), celle « des périodes […] après
 * l'âge » légal et « au-delà de la durée d'assurance maximale » ; la surcote
 * parentale, d'avant cet âge, y compte. Rien d'une pension versée en capital, qui
 * n'est pas un « montant mensuel ».
 */
export function auPlafond(pension, avantages, quand = null) {
  return (pension.capital ?? null) !== null ? 0.0
    : pension.montant - (pension.hors_ecretement ?? 0.0)
      + majorationDuRegime(avantages, pension.regime, quand);
}

/**
 * Les trimestres de surcote parentale que la pension de `regime` porte : zéro
 * quand sa période ne la sert pas, ou quand l'âge légal de la génération, que
 * les départs anticipés n'abaissent pas, reste sous `ageLegalMinimal`. `duree`
 * et `seuil` sont ceux de la surcote de droit commun (`Pensions.surcotes`).
 */
export function trimestresDeSurcoteParentale(moteur, releve, regime, duree, seuil,
  ageLegalMinimal, maximum) {
  const { carriere, durees: { ajoutes } } = releve;
  const periode = periodeDeLiquidation(moteur.catalogue.obtenir(regime),
    carriere.dateLiquidation);
  if (periode === null
      || !periode.avantages_non_contributifs.includes("surcote_parentale")) {
    return 0;
  }
  if (periode.surcote_bareme === "regime_general") {
    // « l'âge mentionné au premier alinéa de l'article L. 351-1-2 [...] est
    // abaissé d'un an » (L. 351-1-2-1, depuis le 1er janvier 2025) : la surcote
    // de droit commun, moins ce qu'elle compte depuis l'âge légal.
    const age = ouvrir.ageSurcote(moteur, periode, carriere);
    if (age < ageLegalMinimal) {
      return 0;
    }
    const [depuisLAgeAbaisse, depuisLAgeLegal] = [age - 1, age].map(
      (debut) => liquider.trimestresDeSurcoteDatee(
        moteur, periode, carriere, duree, seuil, Math.max(0, duree - seuil), debut,
        ajoutes).length);
    return Math.min(maximum, depuisLAgeAbaisse - depuisLAgeLegal);
  }
  if (liquider.surcoteParmiLesDerniers(periode)) {
    // Les régimes spéciaux, « dans les mêmes conditions » que la surcote ordinaire, dont
    // l'âge avance d'un an : « il convient de cumuler les périodes pour déterminer le
    // coefficient de surcote retenu » (CNIEG, circulaire n° 2024-04, § 5).
    const age = ouvrir.ageSurcote(moteur, periode, carriere);
    if (age < ageLegalMinimal) {
      return 0;
    }
    const auJour = liquider.lignesSansCotisationAuJour(releve);
    const [depuisUnAnPlusTot, depuisLAge] = [age - 1, age].map(
      (debut) => liquider.trimestresDeSurcoteRegimesSpeciaux(
        carriere, duree, seuil, debut, auJour));
    return Math.min(maximum, depuisUnAnPlusTot - depuisLAge);
  }
  // Ailleurs, la durée cotisée « accomplie l'année précédant l'âge mentionné à
  // l'article L. 161-17-2 [...] et au delà de la limite » (L. 14, IV, du code
  // des pensions ; L. 643-3, I, et L. 653-2 du code de la sécurité sociale) :
  // celui de la date d'effet, sauf à l'emploi classé et au militaire, qui
  // ouvrent leur droit plus tôt.
  const ouverture = ouvrir.ageOuverture(moteur, periode, carriere, false, false);
  const ageLegal = ouverture < ouvrir.ageOuvertureCommun(moteur, periode, carriere)
    ? ouverture : ouvrir.ageLegalALaDateDEffet(moteur, periode, carriere);
  if (ageLegal < ageLegalMinimal) {
    return 0;
  }
  const dateLegale = carriere.dateDeLAge(ageLegal);
  const cotises = liquider.trimestresCotisesAuDelaDeLaDuree(
    periode, carriere, duree, seuil, dateLegale.plusMois(-12), dateLegale, ajoutes);
  return Math.min(maximum, Math.floor(cotises + 1e-9));
}

/**
 * Le régime dont le plafond de la majoration pour enfants borne la pension de
 * ``code`` prenant effet à ``date``, et sa période : le sien, ou, après sa
 * dernière année, celui du régime qui l'a intégré. Voir le Python.
 */
export function regimeDuPlafond(moteur, code, periode, date) {
  while (periode !== null && date.annee > derniereAnnee(moteur.catalogue.obtenir(code))) {
    const successeur = moteur.catalogue.obtenir(code).integre_dans;
    if (!successeur || !moteur.catalogue.contient(successeur)) {
      break;
    }
    code = successeur;
    periode = periodeDeLiquidation(moteur.catalogue.obtenir(code), date);
  }
  return [code, periode];
}

// La première date d'effet que le plafond borne : les allocations prenant effet
// à compter du 1er janvier 2012 (accord du 18 mars 2011).
const PREMIER_PLAFOND_MAJORATION = new DateMois(2012, 1);

/**
 * Plafond en euros de la majoration pour enfants, ou ``null``.
 *
 * Les régimes de base servent 10 % sans plafond ; l'Agirc-Arrco borne la
 * majoration en euros — 2 367,48 € par an depuis le 1er novembre 2024, 1 000 €
 * au 1er janvier 2012 par régime de 2012 à 2018 — et le plafond suit la valeur
 * de service du point du régime au titre duquel il s'oppose. Aucun avant 2012.
 * Il ne s'oppose qu'aux assurés nés à compter du 2 août 1951 ; le modèle ne
 * connaît que l'année de naissance et retient les générations à partir de 1952.
 */
export function plafondMajoration(moteur, code, periode, carriere, anneeLiquidation) {
  if (periode.plafond_majoration_enfants === null
      || periode.plafond_majoration_enfants === undefined) {
    return null;
  }
  if (carriere.annee_naissance < 1952) {
    return null;
  }
  if (carriere.dateLiquidation.rang < PREMIER_PLAFOND_MAJORATION.rang) {
    return null;
  }
  const plafond = periode.plafond_majoration_enfants;
  const anneeReference = periode.plafond_majoration_annee;
  if (anneeReference === null || anneeReference === undefined) {
    return plafond;
  }
  // Le plafond de la date d'effet, comme la valeur du point qu'il suit.
  const point = periode.plafond_majoration_regime ?? code;
  const servie = liquider.valeurDuPoint(moteur, point, carriere.dateLiquidation);
  const publiee = liquider.valeurDuPoint(moteur, point, anneeReference);
  if (servie === null || publiee === null || publiee[0] <= 0) {
    return plafond * moteur.macro.coefficientPrix(anneeReference, anneeLiquidation);
  }
  return plafond * servie[0] / publiee[0];
}

/**
 * Ce que le minimum contributif ajoute à une pension, surcote comprise —
 * portage de `complement_minimum` : depuis avril 2009, `plancher − nue` (la
 * surcote, calculée sur la pension nue, s'ajoute au minimum) ; avant,
 * `max(0, plancher − nue × coefficient)`. Circulaire Cnav 2018-04, 3.4.
 */
export function complementMinimum(nue, plancher, coefficientSurcote, dateEffet) {
  if (nue <= 0) {
    return 0.0;
  }
  return Math.max(0.0, plancher
    - (surcoteAbsorbee(dateEffet) ? nue * coefficientSurcote : nue));
}

/** Le minimum contributif de `dateEffet` absorbe-t-il la surcote de la pension qu'il relève ? */
function surcoteAbsorbee([annee, mois]) {
  const [anneeRegle, moisRegle] = SURCOTE_AJOUTEE_AU_MINIMUM_DEPUIS;
  return annee < anneeRegle || (annee === anneeRegle && mois < moisRegle);
}

/**
 * Le taux de la majoration que ses enfants donnent à l'assuré, l'enfant invalide
 * à 80 % compté pour deux là où la période le dit, et le parent d'un enfant
 * unique majoré de même (IEG, annexe 3, article 21, I ; circulaire de la CNIEG
 * n° 2024/02).
 */
function tauxDeSesEnfants(regime, carriere, periode) {
  const regle = periode.majoration_enfant_invalide ?? null;
  return tauxDeCesEnfants(regime, carriere, periode, carriere.nombre_enfants,
    regle === null ? 0 : carriere.enfantsInvalidesAvant(
      regle.avant_l_age, dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET));
}

/** Celui que lui donnent `nombre` d'entre eux, dont tant d'`invalides`. */
function tauxDeCesEnfants(regime, carriere, periode, nombre, invalides) {
  if (invalides === 0) {
    return tauxMajorationEnfants(regime, nombre, periode);
  }
  const regle = periode.majoration_enfant_invalide;
  return carriere.nombre_enfants === 1 ? regle.enfant_unique : tauxMajorationEnfants(
    regime, nombre + invalides * (regle.compte_pour - 1), periode);
}

/** Le nom de cette majoration, selon le nombre d'enfants, ou l'enfant invalide qui l'ouvre. */
function libelleDeLaMajoration({ nombre_enfants: nombre }, enfantInvalide) {
  if (nombre >= 3) {
    return "Majoration pour trois enfants et plus";
  }
  return enfantInvalide ? "Majoration pour enfant invalide" : "Bonification pour deux enfants";
}

/**
 * Taux de majoration pour enfants, régime par régime. Le régime général et les
 * régimes spéciaux servent 10 % à partir de trois enfants ; la fonction
 * publique y ajoute 5 % par enfant au-delà du troisième. Les complémentaires
 * servent 10 % aussi, mais plafonnés en euros : le taux est le même, c'est
 * `plafondMajoration` qui borne. Une fiche qui porte son propre barème — les
 * marins, qui bonifient dès deux enfants — l'emporte.
 */
export function tauxMajorationEnfants(regime, nombreEnfants, periode = null) {
  const bareme = periode?.taux_majoration_enfants;
  if (bareme && bareme.length > 0) {
    return bareme[Math.min(nombreEnfants, bareme.length - 1)];
  }
  if (nombreEnfants < 3) {
    return 0.0;
  }
  if (regime.famille === "fonction_publique") {
    return 0.1 + 0.05 * (nombreEnfants - 3);
  }
  return 0.1;
}
