/**
 * Acquérir les droits (docs/architecture.md, § 7.2).
 *
 * Ce que chaque année verse aux régimes qui la reçoivent — des
 * points, chacun avec le taux de majoration pour enfants de son année
 * d'acquisition, ou des cotisations revalorisées aux prix de l'année de
 * liquidation —, la durée qu'un régime plafonne, et les points attribués
 * sans cotisation à la liquidation. Ce que l'étape écrit, `Droits`, suit son
 * schéma, `data/reference/etapes/acquerir_les_droits.yaml`.
 */

import { DateMois, MOIS_PAR_AN, moisDeSuite, trimestresCivils } from "../calendrier.js";
import {
  CONJOINTS_COLLABORATEURS, assietteMinimale as assietteMinimaleDe, chomageComplementaires,
  dispenseLesComplementaires, finDeLaLigne, forfaitMicro, montantAssietteMinimale,
  partAvantLeMois, salaireMoyenAnnuel,
} from "../carriere.js";
import { nomFiabilite, Fiabilite } from "../serie.js";
import { primesSoumises } from "../primes.js";
import {
  FICHE_DES_ENFANTS_NES_OU_ELEVES, SANS_DATE_D_EFFET, ageLegalDeLAssure, dateDEffet,
  ligneCotisee, periodeDeLiquidation,
  porteLesParentsAuFoyer,
} from "./commun.js";
import * as compter from "./compter.js";
import * as liquider from "./liquider.js";
import * as ouvrir from "./ouvrir.js";

/** La version du schéma de l'étape. */
export const SCHEMA_VERSION = 1;

/** Au point le plus proche, le demi-point vers le haut. */
const auPointLePlusProche = (points) => Math.floor(points + 0.5 + 1e-6);

/** Au point supérieur ; un entier, à l'erreur d'arrondi près, ne monte pas. */
const auPointSuperieur = (points) => Math.ceil(points - 1e-6);

/**
 * Les régimes qui arrondissent les points de chaque année, et comment.
 * Le RAFP, au point supérieur : le décret n° 2004-569, article 5, fait des
 * points de l'année le « rapport entre les cotisations versées […] et la
 * valeur d'acquisition du point », sans dire d'arrondi ; la caisse arrondit le
 * total de l'année au point supérieur, comme sa page des cotisations l'écrit et
 * comme sa calculette de points le fait (rafp.fr, saisie du 21 novembre 2026 :
 * 359,76 points rendent 360, 314,36 rendent 315, 246,64 rendent 247).
 * La complémentaire des avocats, au plus proche : « Le nombre de points inscrits
 * chaque année au compte de chaque avocat est arrondi à l'unité la plus proche »
 * (règlement annexé au décret n° 79-316, article 9, article 13 depuis 2015).
 */
export const POINTS_ARRONDIS_A_L_ANNEE = Object.freeze(new Map([
  ["rafp", auPointSuperieur],
  ["cnbf_complementaire", auPointLePlusProche],
]));

/** Au plus proche, à l'unité (`parts` vaut 1) ou au centième (100). */
const auPlusProche = (parts) => (points) => Math.floor(points * parts + 0.5 + 1e-6) / parts;

/**
 * Les crédits de points, ceux des régimes de `POINTS_ARRONDIS_A_L_ANNEE`, et
 * ceux des années dont la fiche du régime écrit l'arrondi (`parts`, de
 * « régime|année » à `arrondi_des_points_de_l_annee`), regroupés par année et
 * arrondis, les autres tels quels. Un total entier, à l'erreur d'arrondi près,
 * ne monte pas d'un point.
 */
export function arrondirLesPointsDeLAnnee(credits, parts = new Map()) {
  const arrondi = (code, annee) => POINTS_ARRONDIS_A_L_ANNEE.get(code)
    ?? (parts.has(`${code}|${annee}`) ? auPlusProche(parts.get(`${code}|${annee}`)) : null);
  const rendus = [];
  const parAnnee = new Map();
  for (const credit of credits) {
    const [code, annee, points] = credit;
    if (arrondi(code, annee) === null) {
      rendus.push(credit);
      continue;
    }
    const cle = `${code}|${annee}`;
    const deja = parAnnee.get(cle);
    if (deja === undefined) {
      const regroupe = [...credit];
      parAnnee.set(cle, regroupe);
      rendus.push(regroupe);
    } else {
      deja[2] += points;
    }
  }
  for (const regroupe of parAnnee.values()) {
    const [code, annee, points] = regroupe;
    regroupe[2] = arrondi(code, annee)(points);
  }
  return rendus;
}

/**
 * La part de la rémunération de la ligne qu'est la prime soumise à retenue de
 * son statut, que le RAFP ne compte ni dans ses primes ni dans le traitement
 * qui les plafonne. Voir acquerir.py.
 */
export function partSoumise(moteur, ligne) {
  return primesSoumises(moteur.macro.paquet).parts(
    ligne.affiliation, ligne.annee, ligne.part_primes).soumise;
}

/**
 * Le revenu d'une autre année que la cotisation lit : celui des lignes
 * cotisées de la même affiliation, nul s'il n'y en a pas. Jumeau de
 * `revenu_de_l_annee`.
 */
export function revenuDeLAnnee(carriere, affiliation, annee) {
  let total = 0.0;
  for (const l of carriere.lignesDe(annee)) {
    if (l.affiliation === affiliation && l.cotise) {
      total += l.revenu;
    }
  }
  return total;
}

/**
 * Le revenu d'une autre année du conjoint collaborateur À L'OPTION : celui de
 * ses lignes cotisées sur une fraction du revenu du chef, et non sur le
 * forfait ; nul s'il n'y en a pas. Jumeau de `revenu_a_l_option`.
 */
export function revenuALOption(carriere, affiliation, annee) {
  let total = 0.0;
  for (const l of carriere.lignesDe(annee)) {
    if (l.affiliation === affiliation && l.cotise && !l.forfait_conjoint) {
      total += l.revenu;
    }
  }
  return total;
}

/**
 * Les années d'exercice qui précèdent celle-ci sans interruption, au plus
 * `maximum` : 0 l'année qui commence un exercice, qu'aucune ligne cotisée de
 * la même affiliation ne précède l'année d'avant ; 1 la suivante. Jumeau de
 * `annees_deja_exercees`.
 */
export function anneesDejaExercees(carriere, affiliation, annee, maximum) {
  let rang = 0;
  while (rang < maximum && carriere.lignesDe(annee - rang - 1).some(
    (l) => l.affiliation === affiliation && l.cotise)) {
    rang += 1;
  }
  return rang;
}

/**
 * L'assiette de l'exercice quand elle n'est pas le revenu de l'année.
 *
 * L'AVANT-DERNIÈRE ANNÉE (`assiette_annee_de_revenu`) : jusqu'aux cotisations
 * de 2008, le RCO des artisans et celui des commerçants sont assis sur le
 * revenu de l'avant-dernière année, sans ajustement, l'exercice ouvert depuis
 * deux ans ; celui du conjoint collaborateur à l'option, de 2007 à 2012, sur
 * la fraction du revenu du chef de l'avant-dernière année, que porte sa ligne
 * de cette année-là, et au forfait sur celui de l'année ; l'avocat à la CNBF
 * jusqu'en 2012 (R. 723-19). LE DÉBUT D'EXERCICE (`assiette_de_debut`,
 * `assiette_de_debut_en_bases_mensuelles`) : l'artisan qui commence cotise au
 * RCO sur un tiers, puis sur la moitié du plafond, jusqu'en 2008, l'avocat de
 * même à la CNBF de 1992 à 2012 ; le commerçant au NRCO, sur dix-huit puis
 * vingt-sept bases mensuelles des prestations familiales, de 2004 à 2008.
 * Les points (`acquerirLesDroits`) et le compte (`ConstructeurCompte`) la
 * lisent tous deux : le compte porte ce qui a été versé.
 *
 * @returns {{base: number, forfaitDeDebut: boolean}}
 */
export function assietteDeLExercice(macro, periode, carriere, ligne, base, part, passPlein) {
  const decalage = periode.assiette_annee_de_revenu?.[ligne.affiliation];
  if (decalage && ligne.cotise && CONJOINTS_COLLABORATEURS.has(ligne.affiliation)) {
    const anterieur = ligne.forfait_conjoint ? 0.0
      : revenuALOption(carriere, ligne.affiliation, ligne.annee - decalage);
    if (anterieur > 0) {
      base = anterieur * part;
    }
  } else if (decalage && ligne.cotise) {
    // L'exercice plus jeune que le décalage : le revenu de l'année visée,
    // nul s'il n'y en a pas — le forfait du début, qui suit, le remplace là
    // où le régime en a un (RCO, CNBF jusqu'en 2012) ; la contribution
    // équivalente aux droits de plaidoirie n'a rien à prélever (R. 652-31).
    // Les commissions de la CAVAMAC de l'année d'avant : le facteur les
    // reconstitue de son revenu, comme celles de l'année (le forfait du
    // début, lui, est le plafond même).
    base = revenuDeLAnnee(carriere, ligne.affiliation, ligne.annee - decalage) * part
      * (periode.assiette_facteur_revenu ?? 1);
  }
  let forfaitDeDebut = false;
  const diviseurs = periode.assiette_de_debut?.[ligne.affiliation];
  if (diviseurs && ligne.cotise) {
    const rang = anneesDejaExercees(carriere, ligne.affiliation, ligne.annee,
      diviseurs.length);
    if (rang < diviseurs.length) {
      base = passPlein / diviseurs[rang] * part;
      forfaitDeDebut = true;
    }
  }
  const multiples = periode.assiette_de_debut_en_bases_mensuelles?.[ligne.affiliation];
  if (multiples && ligne.cotise) {
    const rang = anneesDejaExercees(carriere, ligne.affiliation, ligne.annee,
      multiples.length);
    if (rang < multiples.length) {
      base = multiples[rang]
        * macro.base_mensuelle_prestations_familiales.valeur(ligne.annee - 1)
        * part;
      forfaitDeDebut = true;
    }
  }
  return { base, forfaitDeDebut };
}

/**
 * La part de l'année que cotise l'exercice d'un régime : celle de la ligne,
 * sauf L'ANNÉE DE CESSATION DUE ENTIÈRE (`cotisation_entiere_l_annee_de_cessation`)
 * — la CAVAMAC, dont la cotisation « de l'exercice civile de cessation est due
 * intégralement jusqu'au 31 décembre de l'année de cessation » (statuts de
 * 2011, article 6, en vigueur le 1er juillet 2011) : l'assiette, les bornes et
 * les droits d'une année pleine. L'année de cessation est celle d'une ligne
 * cotisée incomplète que précède, l'année d'avant, une ligne cotisée du même
 * statut, et que ne suit aucune l'année d'après (une demi-année entre deux
 * années d'exercice ne dit pas que l'activité a cessé) ; l'activité, tenue depuis janvier, cesse le mois que ses mois
 * atteignent, et la règle couvre la cessation de ce mois s'il n'est pas
 * antérieur à celui de la date de la table. L'année où l'activité commence
 * garde ses mois. Et sauf LA PREMIÈRE ET LA DERNIÈRE ANNÉE AU TRIMESTRE CIVIL
 * (`prorata_au_trimestre_civil`, la CARPV) : `partAuTrimestreCivil`. Et sauf
 * L'ANNÉE OÙ LE RÉGIME DEVIENT OBLIGATOIRE (`obligatoire_depuis`, l'ASV des
 * médecins en 1972) : ses mois depuis ce jour, à leur date quand un métier y succède à un
 * autre, sinon `partDepuis`. Enfin sans LES PREMIERS TRIMESTRES DISPENSÉS
 * (`premiers_trimestres_dispenses`, la CARPV, la Cipav et la CAVEC) :
 * `partHorsDispense`. Les points (`acquerirLesDroits`) et le compte
 * (`ConstructeurCompte`) la lisent tous deux, et nomment le régime `code`, dont
 * la dispense compte l'entrée.
 *
 * @returns {number}
 */
export function partDeLExercice(periode, carriere, ligne, part, moteur = null, code = null) {
  const due = partDue(periode, carriere, ligne, part);
  const dispense = periode.premiers_trimestres_dispenses;
  return dispense && ligne.cotise && code !== null
    ? partHorsDispense(dispense, carriere, ligne, due, entreeAuRegime(moteur, carriere, code))
    : due;
}

/**
 * La date d'entrée au régime : la première entrée dans un statut qu'il affilie, `null` sans
 * aucune. Passer de l'un à l'autre ne recommence rien.
 */
function entreeAuRegime(moteur, carriere, code) {
  let premiere = null;
  for (const ligne of carriere.lignes) {
    if (!ligne.cotise || !moteur.affiliations.periodes(ligne.affiliation).some(
      (tranche) => (tranche.regimes ?? []).includes(code))) {
      continue;
    }
    const entree = carriere.dateEntree(ligne.affiliation);
    if (entree !== null && (premiere === null || entree.rang < premiere.rang)) {
      premiere = entree;
    }
  }
  return premiere;
}

/**
 * Ce que l'année cotise une fois ôtés les premiers trimestres civils de l'exercice, dont la
 * CARPV dispensait des vétérinaires « lors de leur inscription à la caisse entre 1997 et
 * 2005 » (statuts captés en 2013, titre II, article 8 bis) : ceux que l'affiliation prend
 * avant l'âge de la règle, SUPPOSÉ. Elle prend effet au trimestre que l'installation ouvre,
 * ou au suivant (`partAuTrimestreCivil`). Quand la dispense « prend fin en cours d'année, la
 * cotisation est calculée au prorata du nombre de trimestres restant à courir » (article 4) :
 * les mois d'après, à leur date quand un métier y succède à un autre, sinon comptés de
 * janvier, comme `tranchesDeLaLigne` le fait d'une activité menée de front. À la Cipav et à la
 * CAVEC, la caisse nationale dit l'âge, trente ans, et l'effet, « Pas de points » (Conseil
 * d'orientation des retraites, 8 avril 2009, document n° 11, annexe 3).
 */
function partHorsDispense(regle, carriere, ligne, part, entree) {
  if (entree === null) {
    return part;
  }
  const effet = trimestreCivilOuvert(entree);
  if (effet.annee < regle.affilies_depuis || effet.annee >= regle.affilies_avant
      || effet.rang >= carriere.dateDeLAge(regle.avant_l_age).rang) {
    return part;
  }
  const dispenses = effet.plusMois(3 * regle.trimestres).rang - new DateMois(ligne.annee, 1).rang;
  if (dispenses <= 0) {
    return part;
  }
  const avant = partAvantLeMois(ligne, dispenses + 1);
  return avant === null ? Math.max(0.0, part - dispenses / 12) : part * (1 - avant);
}

/** Le premier mois du trimestre civil que ce mois ouvre, sinon celui du suivant. */
function trimestreCivilOuvert(date) {
  return date.plusMois((13 - date.mois) % 3);
}

/** Ce que l'année doit, dispense à part : voir `partDeLExercice`. */
function partDue(periode, carriere, ligne, part) {
  const depuis = periode.cotisation_entiere_l_annee_de_cessation?.[ligne.affiliation];
  const auTrimestre = Boolean(periode.prorata_au_trimestre_civil);
  const obligation = moisDObligation(periode, ligne.annee);
  if (!ligne.cotise || part <= 0.0
      || (obligation === null && ((!depuis && !auTrimestre) || part >= 1.0))) {
    return part;
  }
  const avantLObligation = obligation === null ? null : partAvantLeMois(ligne, obligation);
  if (avantLObligation !== null) {
    return part * (1 - avantLObligation);
  }
  const exerce = (annee) => carriere.lignesDe(annee).some(
    (autre) => autre.affiliation === ligne.affiliation && autre.cotise
      && carriere.partRetenueLigne(autre) > 0.0);
  const avant = exerce(ligne.annee - 1);
  const apres = exerce(ligne.annee + 1);
  if (obligation !== null) {
    return partDepuis(part, avant, apres, obligation);
  }
  if (auTrimestre) {
    return partAuTrimestreCivil(part, avant, apres);
  }
  if (!avant || apres) {
    return part;
  }
  const [an, mois] = String(depuis).split("-").map(Number);
  const dernierMois = Math.round(part * 12);
  return ligne.annee * 12 + dernierMois >= an * 12 + mois ? 1.0 : part;
}

/**
 * Le mois de l'année `annee` où le régime devient obligatoire
 * (`obligatoire_depuis`), `null` les autres années.
 */
export function moisDObligation(periode, annee) {
  const [an, mois] = String(periode.obligatoire_depuis ?? "").split("-").map(Number);
  return an === annee ? mois : null;
}

/**
 * Ce que l'année `annee` cotise de ses mois quand le régime y devient
 * obligatoire, 1 les autres années : la fiche de paie, au revenu annualisé, y
 * proratise ses taux et ses forfaits, comme le compte les siens
 * (`partDeLExercice`). Les mois de la ligne d'une carrière ; sans elle, douze.
 */
export function partObligatoire(periode, annee, carriere = null, ligne = null) {
  const mois = moisDObligation(periode, annee);
  if (mois === null) {
    return 1.0;
  }
  if (ligne === null) {
    return (13 - mois) / 12;
  }
  const part = carriere.partCotiseeLigne(ligne);
  return part > 0.0 ? partDeLExercice(periode, carriere, ligne, part) / part : 0.0;
}

/**
 * L'ANNÉE OÙ LE RÉGIME DEVIENT OBLIGATOIRE, le premier jour du mois `mois` :
 * la part qu'elle cotise, ses mois d'exercice depuis ce jour. L'ASV des
 * médecins, « à compter du 1er juillet 1972 », n'appelle pour 1972 qu'un
 * semestre. Les mois de l'année où l'exercice cesse sont les premiers de
 * l'année, ceux de l'année où il commence les derniers ; une année isolée, ou
 * entre deux autres, garde ses mois, dans la limite de ceux qui restent.
 */
export function partDepuis(part, avant, apres, mois) {
  const exerces = Math.round(part * 12);
  return (avant && !apres
    ? Math.max(0, exerces - (mois - 1)) : Math.min(exerces, 13 - mois)) / 12;
}

/**
 * LA PREMIÈRE ET LA DERNIÈRE ANNÉE AU TRIMESTRE CIVIL
 * (`prorata_au_trimestre_civil`) : la CARPV, dont la cotisation « est due à
 * compter du premier jour du trimestre civil suivant son début d'activité
 * libérale » et « proratisée au nombre de trimestres » (statuts, article 44 ;
 * décret n° 50-1318, article 2, depuis le 1er juillet 2026). La première
 * année, ses mois comptés jusqu'à décembre, commence le premier jour d'un
 * mois : elle compte les trimestres qui suivent, et celui où elle commence
 * s'il commence ce jour-là, comme le livret de 2026 le dit de
 * l'invalidité-décès. Les statuts d'avant 2021 (article 4) le disent déjà,
 * captés en 2013 : la règle vaut depuis les périodes de 2013. La dernière compte
 * ses trimestres commencés, « tout trimestre commencé étant dû » ; depuis
 * 2021, « jusqu'au dernier jour du trimestre civil suivant la date de
 * cessation » ne tranche pas un trimestre de plus : lecture déclarée, lot du
 * 4 décembre 2026, Q11. Une année isolée, ou entre deux autres, garde ses mois.
 */
export function partAuTrimestreCivil(part, avant, apres) {
  const mois = Math.round(part * 12);
  if (!avant && apres) {
    const debut = 13 - mois;
    const trimestre = Math.ceil(debut / 3);
    const premier = debut % 3 === 1 ? trimestre : trimestre + 1;
    return (5 - premier) / 4;
  }
  if (avant && !apres) {
    return Math.ceil(mois / 3) / 4;
  }
  return part;
}

/** Le dernier palier atteint : `paliers`, des couples d'un seuil et de sa valeur, croissants. */
const palierAtteint = (paliers, valeur) => paliers.filter(([seuil]) => seuil <= valeur).at(-1)[1];

/**
 * Le forfait de l'année, en euros de cette année, avant la part qui en est
 * due : `cotisation_forfaitaire_euros`, ou, GRADUÉ, le montant du rang de
 * l'année parmi celles que l'assuré a cotisées au même statut — selon
 * l'ancienneté (`cotisation_forfaitaire_par_annee_d_exercice`), la dernière
 * valeur au-delà et dès soixante-cinq ans (L. 652-7), ou selon l'âge
 * d'inscription aussi (`cotisation_forfaitaire_par_age_d_inscription`, le
 * barème de 1978) ; moins la part remise l'année d'un accouchement
 * (`reduction_du_forfait_a_l_accouchement`, L. 652-8). Sans carrière, le
 * forfait de croisière. Il suit les prix depuis `cotisation_forfaitaire_annee`,
 * ou va au barème lu ensuite (`cotisation_forfaitaire_rejoint`) :
 * `montantEntreDeuxLus`. `verse`, la somme que la caisse a appelée cette
 * année-là quand la table la dit (`ForfaitsVerses`), remplace celui de la fiche.
 * `null` : aucun forfait.
 */
export function forfaitDeLExercice(macro, periode, annee, carriere = null, ligne = null,
  verse = null) {
  const forfait = verse ?? forfaitDeLaFiche(macro, periode, annee, carriere, ligne);
  const remise = periode.reduction_du_forfait_a_l_accouchement;
  return forfait !== null && remise && carriere !== null && carriere.sexe === "F"
      && carriere.naissancesDesEnfants.some(
        ([, naissance]) => Number(String(naissance).slice(0, 4)) === annee)
    ? forfait * (1 - remise) : forfait;
}

/** Le forfait que la fiche écrit, avant toute remise : voir `forfaitDeLExercice`. */
function forfaitDeLaFiche(macro, periode, annee, carriere, ligne) {
  let montant = periode.cotisation_forfaitaire_euros ?? null;
  if (montant === null) {
    return null;
  }
  let duBareme = (bareme) => bareme.at(-1);
  const gradue = periode.cotisation_forfaitaire_par_annee_d_exercice;
  const parAge = periode.cotisation_forfaitaire_par_age_d_inscription;
  if (carriere !== null && (gradue || parAge)) {
    const annees = new Set([annee]);
    for (const l of carriere.lignes) {
      if (l.annee < annee && l.affiliation === ligne.affiliation && l.cotise) {
        annees.add(l.annee);
      }
    }
    if (annee - carriere.annee_naissance < 65) {
      duBareme = (bareme) => bareme[Math.min(annees.size, bareme.length) - 1];
    }
    if (parAge) {
      const mois = carriere.dateEntree(ligne.affiliation).rang - carriere.dateNaissance.rang;
      montant = palierAtteint(palierAtteint(parAge, Math.floor(mois / MOIS_PAR_AN)), annees.size);
    } else {
      montant = duBareme(gradue);
    }
  }
  const rejoint = periode.cotisation_forfaitaire_rejoint ?? null;
  return macro.montantEntreDeuxLus(montant, periode.cotisation_forfaitaire_annee || annee,
    rejoint && { annee: rejoint.annee, euros: duBareme(rejoint.par_annee_d_exercice) }, annee);
}

/**
 * LA DISPENSE DE DÉBUT D'EXERCICE (`dispense_de_debut`) : ce que cette ligne
 * est dispensée de cotiser à ce régime, sans points — `"entiere"`, toute la
 * cotisation ; `"proportionnelle"`, sa seule part proportionnelle, le forfait
 * restant dû ; `null`, rien. « Tout médecin
 * obligatoirement affilié à la caisse est dispensé du paiement de la
 * cotisation afférente au présent régime pendant les deux premières années
 * d'exercice de la profession libérale si cet exercice débute alors qu'il n'a
 * pas atteint l'âge de 40 ans » (CARMF, décret n° 49-579, article 4, I, depuis
 * le 1er juillet 2026), et ces cotisations « ne donnent pas lieu à acquisition
 * de points » (article 4-1, II). L'exercice débute à la première entrée dans
 * un statut que le régime affilie : passer du secteur 1 au secteur 2 ne le
 * recommence pas. À la CARCDSF, sans condition d'âge, « Les nouveaux affiliés
 * sont dispensés de la cotisation proportionnelle au titre des deux premières
 * années civiles de leur exercice » (décret n° 50-28, article 3-1 ; statuts
 * approuvés par l'arrêté du 13 avril 2011, article 11, puis 13), ce qui
 * entraîne « la suppression […] des droits correspondants » (article 3-5 ;
 * statuts, article 16, puis 18). À la Cipav, de 2009 à 2018, à tout âge, « En
 * 1re année d'activité : une réduction de 100 % vous est attribuée » (guide de
 * 2018, page 38) : l'année où prend effet l'affiliation, le « premier jour du
 * trimestre civil suivant la date de début » (statuts, article 1.4 ;
 * `au_trimestre_civil`). En 2019, la caisse n'en dispense que les bénéficiaires
 * de l'Acre, et l'annule au revenu « supérieur » au plafond de l'année (guide de
 * 2019, page 45 ; `sous_le_plafond`). Le micro-entrepreneur
 * n'y a pas part, ses points étant proportionnels « aux cotisations
 * effectivement réglées » (article 3.12 bis). Jumeau de `dispense_de_debut`.
 */
export function dispenseDeDebut(moteur, periode, carriere, code, ligne) {
  const regle = periode.dispense_de_debut;
  if (!regle || !ligne.cotise || ligne.micro || ligne.annee < regle.depuis
      || (regle.sous_le_plafond
        && ligne.revenu > moteur.macro.plafond_securite_sociale.valeur(ligne.annee))) {
    return null;
  }
  let debut = entreeAuRegime(moteur, carriere, code);
  if (debut !== null && regle.au_trimestre_civil) {
    debut = trimestreCivilOuvert(debut);
  }
  if (debut === null || ligne.annee >= debut.annee + regle.annees) {
    return null;
  }
  if (regle.avant_l_age !== null && regle.avant_l_age !== undefined
      && debut.rang >= carriere.dateDeLAge(regle.avant_l_age).rang) {
    return null;
  }
  return regle.part ?? "entiere";
}

/**
 * L'EXEMPTION PASSÉ UN ÂGE (`exemption_passe_l_age`) : la ligne n'est plus
 * cotisée à ce régime, sans points. « Tout médecin qui continue d'exercer en
 * qualité de non salarié est exempté du versement de la cotisation à partir
 * du premier jour du semestre civil qui suit son soixante-quinzième
 * anniversaire » (CARMF, décret n° 49-579, article 4, II, depuis le
 * 1er juillet 2026), et ces cotisations « ne donnent pas lieu à acquisition
 * de points » (article 4-1, II). Le semestre qui suit l'anniversaire s'ouvre
 * le 1er juillet de son année ou le 1er janvier de la suivante : sont
 * exemptées, sous toute lecture, les années civiles d'après celle de
 * l'anniversaire. Le second semestre de l'année d'un anniversaire tombé au
 * premier reste cotisé : le texte ne dit pas si la cotisation, annuelle, se
 * partage au semestre. Jumeau de `exemption_passe_l_age`.
 */
export function exemptionPasseLAge(periode, carriere, ligne) {
  const regle = periode.exemption_passe_l_age;
  return Boolean(regle) && ligne.cotise && ligne.annee >= regle.depuis
    && ligne.annee > carriere.annee_naissance + regle.age;
}

/**
 * LE SEUIL D'AFFILIATION (`seuil_d_affiliation_smic`) : sous lui, la ligne
 * n'est pas cotisée à ce régime, ni cotisation ni points. Au RAAP depuis les
 * revenus de 2016, « Seules sont tenues de cotiser les personnes […] qui, au
 * cours de la dernière année civile, ont tiré de leur activité un revenu […]
 * d'un montant au moins égal à 900 fois la valeur horaire brute du salaire
 * minimum de croissance en vigueur le 1er janvier de l'année civile
 * considérée » (décret n° 62-420, article 2, I) ; « Les personnes dont les
 * revenus ne dépassent pas ce seuil sont exonérées du paiement de la
 * cotisation » (règlement, article 20, arrêté du 13 juillet 2017). Le seuil
 * est annuel : le revenu s'y compare tel quel, sans prorata des mois. Il tient
 * à la personne : le revenu comparé est celui de toutes ses lignes cotisées
 * de l'année dont un régime a le même barème de points (`points_de`) — les
 * arts graphiques au RAAP et les droits de la SACEM au taux aménagé
 * s'additionnent. Au-dessus, la cotisation porte sur tout le revenu. La
 * cotisation volontaire, sur demande, n'est pas présumée.
 */
export function sousLeSeuilDAffiliation(macro, catalogue, affiliations, carriere,
  code, periode, ligne) {
  const heures = periode.seuil_d_affiliation_smic;
  if (heures === null || heures === undefined || !ligne.cotise) {
    return false;
  }
  const revenu = lignesDuBareme(catalogue, affiliations, carriere, code, periode, ligne)
    .reduce((somme, l) => somme + l.revenu, 0.0);
  return revenu < heures * macro.smic_horaire.valeur(ligne.annee);
}

/**
 * Les lignes cotisées de l'année dont un régime a le barème de points de cette
 * période (`points_de`) : une seule personne, une seule cotisation, quels que
 * soient ses métiers.
 */
function lignesDuBareme(catalogue, affiliations, carriere, code, periode, { annee }) {
  const bareme = periode.points_de ?? code;
  const memeBareme = (c) => catalogue.contient(c)
    && catalogue.obtenir(c).deLAnnee(annee).some((p) => (p.points_de ?? c) === bareme);
  return carriere.lignesDe(annee).filter(
    (l) => l.cotise && affiliations.regimes(l.affiliation, annee).some(memeBareme));
}

/**
 * L'EXERCICE QUI APPELLE la cotisation de la ligne : l'année du revenu, ou la
 * suivante quand la période le dit (`cotisation_appelee_l_annee_suivante`, le
 * RAAP et le RACL) ; `null` si elle suit l'année du départ, et que le revenu
 * n'est jamais appelé. La cotisation « est due et exigible à compter du 1er
 * janvier suivant la date de début d'activité », pour l'année entière, « jusqu'à
 * la fin de l'année » du départ (règlement du RAAP, article 23) ; au RACL, à
 * compter du 1er janvier d'après, l'adhérent ne doit plus qu'une cotisation
 * « non attributive de point » (règlement, article 17).
 */
export function exerciceDAppel(periode, carriere, ligne) {
  if (!periode.cotisation_appelee_l_annee_suivante || !ligne.cotise) {
    return ligne.annee;
  }
  return ligne.annee < carriere.anneeLiquidation ? ligne.annee + 1 : null;
}

/**
 * La part que la ligne prend d'une COTISATION ANNUELLE, appelée l'année
 * suivante : la classe d'office du RAAP, ses six points et le plafond de son
 * assiette valent une fois par personne et par an, sans égard aux mois
 * d'activité, et se partagent entre ses métiers au prorata de leurs revenus.
 * `null` : la cotisation suit les mois de la ligne.
 */
export function partDeLaCotisationAnnuelle(catalogue, affiliations, carriere,
  code, periode, ligne) {
  if (!periode.cotisation_appelee_l_annee_suivante || !ligne.cotise) {
    return null;
  }
  const lignes = lignesDuBareme(catalogue, affiliations, carriere, code, periode, ligne);
  const total = lignes.reduce((somme, l) => somme + l.revenu, 0.0);
  return total > 0.0 ? ligne.revenu / total : 1.0 / Math.max(1, lignes.length);
}

/**
 * LES BORNES EN POINTS (`bornes_en_points`), en euros de l'exercice : l'assiette
 * sous laquelle rien n'est dû, et celle au-delà de laquelle la cotisation ne
 * croît plus. Le RACL, « dans les limites d'une attribution annuelle de 20
 * points au minimum et de 2 750 points au maximum » (règlement, article 17) :
 * 3 170,46 € et 435 938,46 € de droits en 2026. Le RACD, 10 000 points, 597 500 €.
 */
export function bornesDesPoints(valeursPoint, macro, code, periode, exercice) {
  const bornes = periode.bornes_en_points;
  const achat = bornes
    ? valeursPoint.achatProlonge(periode.points_de ?? code, exercice, macro) : null;
  if (achat === null) {
    return [0.0, Infinity];
  }
  const droitsDUnPoint = achat[0] * achat[1] / periode.taux_cotisation_retraite;
  return [bornes.minimum * droitsDUnPoint, bornes.maximum * droitsDUnPoint];
}

/** La fiche du plafond que se partagent plusieurs employeurs à la fois. */
const FICHE_DU_PLAFOND_PARTAGE = "plafond_partage_entre_employeurs";

/**
 * LE PLAFOND PARTAGÉ ENTRE EMPLOYEURS : la part du plafond de la sécurité
 * sociale qui revient, dans ce régime, à l'employeur de la ligne. « La part
 * des cotisations incombant à chacun des employeurs est déterminée au prorata
 * des rémunérations qu'ils ont respectivement versées dans la limite des
 * maxima » (L. 242-3) ; l'Agirc et l'Arrco en tirent leurs tranches, et
 * l'Ircantec a sa règle (décret n° 70-1277, article 7, IX). La fiche dit,
 * régime par régime, les employeurs dont les salaires s'additionnent
 * (`employeurs` : ceux dont le salarié relève d'un des régimes nommés), et où
 * un mandat d'élu ne se compte pas avec un emploi (`mandats_a_part`).
 *
 * Le plafond se comptant par mois (R. 242-2), l'employeur garde entier celui
 * des mois où il est seul : la part est la moyenne de ses mois, 1 à qui n'a
 * qu'un employeur à la fois.
 */
export function partDuPlafond(moteur, carriere, code, ligne) {
  const { annee } = ligne;
  const lignes = carriere.lignesDe(annee);
  if (lignes.length < 2) {
    return 1.0;
  }
  const { employeurs, mandats_a_part: aPart } = moteur.fichesDatees.versionAuxDates(
    FICHE_DU_PLAFOND_PARTAGE, { "revenu.annee": `${annee}-01-01` })?.parametres ?? {};
  const regimes = employeurs?.[code];
  if (regimes === undefined) {
    return 1.0;
  }
  const { affiliations } = moteur;
  const plafond = moteur.macro.plafond_securite_sociale.valeur(annee);
  const mandat = ({ affiliation }) => affiliations.famille(affiliation) === "elus";
  const payeurs = lignes.filter((autre) => autre.remuneree
    && !affiliations.sansEmployeur(autre.affiliation)
    && !affiliations.partSalarialeSeule(autre.affiliation)
    && (!aPart.includes(code) || mandat(autre) === mandat(ligne))
    && affiliations.regimes(autre.affiliation, annee,
      affiliations.dateEntree(carriere, autre.affiliation, annee), autre.revenu, plafond)
      .some((c) => regimes.includes(c)));
  // Deux lignes d'une même année ne partagent jamais leur statut.
  const rang = payeurs.findIndex(({ affiliation }) => affiliation === ligne.affiliation);
  if (rang < 0 || payeurs.length < 2) {
    return 1.0;
  }
  const dernier = carriere.dernierMoisRetenu(annee);
  const payes = payeurs.map((autre) => new Set(carriere.tranchesDeLaLigne(autre)
    .flatMap(({ debut, mois }) => moisDeSuite(debut, mois)).filter((mois) => mois <= dernier)));
  const salaire = payeurs[rang].revenuAnnualise;
  let parts = 0.0;
  for (const mois of payes[rang]) {
    const total = payeurs.reduce(
      (somme, autre, i) => somme + (payes[i].has(mois) ? autre.revenuAnnualise : 0.0), 0.0);
    parts += total > 0.0 ? salaire / total : 1.0;
  }
  return payes[rang].size > 0 ? parts / payes[rang].size : 1.0;
}

/**
 * L'AFFILIATION À PARTIR D'UN ÂGE (`affiliation_des_l_age`) : la part de
 * l'année que la ligne cotise à ce régime, et qui lui donne des points. À
 * l'UNIRS, « L'adhésion prenait effet au premier jour du contrat de travail
 * et au plus tôt à partir du 21e anniversaire de l'intéressé » (règlement,
 * décrit par l'étude de la CEE de 1967, p. 50) : rien les années d'avant
 * celle de l'anniversaire, les mois depuis celui de l'anniversaire dans son
 * année, l'année entière ensuite. 1 sans condition d'âge. Ne vaut pas pour
 * les services passés qu'une période sert de barème (le Calédonien, que
 * l'Arrco valide depuis 1995) : l'appelant l'écarte. Le Python ne fait que
 * porter le champ au paquet.
 *
 * LA BORNE HAUTE (`affiliation_age_au_plus`) : l'affilié « âgé d'au plus
 * soixante-cinq ans » (Arrco, accord de 1961, annexe I, art. 4, jusqu'à
 * l'avenant n° 7 de 1973) l'est jusqu'à son 65e anniversaire, l'âge se
 * comptant en continu : l'année entière avant celle de l'anniversaire, les
 * mois d'avant lui dans son année, rien ensuite. Les mois de la ligne y sont
 * présumés les premiers de l'année, à l'inverse de la borne basse : ceux
 * d'un salarié qui travaille jusqu'à l'âge.
 */
export function partAffiliee(periode, carriere, ligne) {
  return partDepuisLAge(periode, carriere, ligne)
    * partJusquALAge(periode, carriere, ligne);
}

function partJusquALAge(periode, carriere, ligne) {
  const age = periode.affiliation_age_au_plus;
  if (age === null || age === undefined) {
    return 1.0;
  }
  const fin = carriere.moisDeLAnniversaire(Number(age));
  if (ligne.annee < fin.annee) {
    return 1.0;
  }
  if (ligne.annee > fin.annee) {
    return 0.0;
  }
  const moisDeLaLigne = 12 * (ligne.fraction_annee > 0 ? ligne.fraction_annee : 1.0);
  return partAvantLeMois(ligne, fin.mois) ?? Math.min(1.0, (fin.mois - 1) / moisDeLaLigne);
}

function partDepuisLAge(periode, carriere, ligne) {
  const age = periode.affiliation_des_l_age;
  return age === null || age === undefined ? 1.0
    : partDepuisLAnniversaire(carriere, ligne, age);
}

/** La part de la ligne depuis l'anniversaire de cet âge. */
function partDepuisLAnniversaire(carriere, ligne, age) {
  const anniversaire = carriere.moisDeLAnniversaire(Number(age));
  if (ligne.annee < anniversaire.annee) {
    return 0.0;
  }
  if (ligne.annee > anniversaire.annee) {
    return 1.0;
  }
  return partDepuisLeMois(ligne, anniversaire.mois);
}

/**
 * La part de la ligne depuis le mois `mois` de son année : la sienne quand ses mois sont
 * placés (`partAvantLeMois`) ; sinon ils sont présumés les derniers de l'année, comme ceux
 * d'une première embauche : une ligne de six mois commencée le mois des 21 ans est entière.
 * La ligne porte déjà sa part de l'année.
 */
function partDepuisLeMois(ligne, mois) {
  const avant = partAvantLeMois(ligne, mois);
  const moisDeLaLigne = 12 * (ligne.fraction_annee > 0 ? ligne.fraction_annee : 1.0);
  return avant === null ? Math.min(1.0, (13 - mois) / moisDeLaLigne) : 1.0 - avant;
}

/**
 * La fiche qui dit ce que valent, à la date d'effet de la pension, les services
 * d'avant l'âge d'affiliation : la même à l'UNIRS et à l'Arrco.
 */
export const FICHES_DES_SERVICES_PASSES = Object.fromEntries(
  ["unirs", "arrco", "arrco_tranche_2"].map((code) => [code, "services_passes_unirs"]));

/**
 * LES SERVICES PASSÉS AVANT UN ÂGE : la part des points de la ligne que vaut
 * une année validée sans cotisation. Entière depuis l'âge d'affiliation
 * (`age`) ; avant lui, et depuis `age_minimal` s'il y en a un,
 * `coefficient_avant_l_age` : rien au règlement de l'UNIRS de 1958 (supposé :
 * CEE 1967, p. 50), 75 % depuis sa rédaction d'avril 1982, et au régime unique
 * de 1999, depuis 16 ans. Les mois de l'année d'un anniversaire se comptent
 * comme dans `partAffiliee`. `null` sans fiche, sans version ou sans départ.
 */
export function partDesServicesPasses(moteur, regime, carriere, ligne) {
  const nom = FICHES_DES_SERVICES_PASSES[regime.code] ?? null;
  const date = dateDEffet(carriere);
  if (nom === null || date === null) {
    return null;
  }
  const regle = moteur.fichesDatees.versionAuxDates(nom, {
    "liquidation.date_effet": date, "revenu.annee": `${ligne.annee}-01-01`,
  })?.parametres ?? {};
  if (regle.age === undefined) {
    return null;
  }
  const depuis = (age) => partDepuisLAnniversaire(carriere, ligne, age);
  const affiliee = depuis(regle.age);
  const admise = regle.age_minimal === undefined ? 1.0 : depuis(regle.age_minimal);
  return affiliee + regle.coefficient_avant_l_age * (admise - affiliee);
}

/**
 * La part de la ligne dont le régime sert des points. Les services passés
 * (`passes`) : ce que la caisse en valide. Une année cotisée : sa part affiliée
 * (`partAffiliee`), et, quand le régime n'affiliait qu'à partir d'un âge, ce que
 * la caisse valide des mois d'avant — « les services passés effectués entre 16
 * et 65 ans, avant que l'affiliation soit obligatoire » (accord du 8 décembre
 * 1961, annexe A, art. 21, § 2). Le compte notionnel ne porte que la première.
 */
function partServie(moteur, regime, periode, carriere, ligne, passes) {
  const validee = passes || periode.affiliation_des_l_age
    ? partDesServicesPasses(moteur, regime, carriere, ligne) : null;
  if (passes) {
    return validee ?? 1.0;
  }
  return validee === null ? partAffiliee(periode, carriere, ligne)
    : validee * partJusquALAge(periode, carriere, ligne);
}

/**
 * L'assiette minimale que la ligne oppose à l'un de ces régimes : celle du
 * régime de BASE d'un indépendant (D. 633-2, D. 642-4) ; jusqu'en 2015, celle
 * de la COMPLÉMENTAIRE des artisans et des commerçants, qui tombe avec celle de
 * la base, sous les mêmes conditions (D. 635-4, D. 635-2 : voir acquerir.py) ;
 * nulle ailleurs.
 */
export function assietteMinimale(moteur, codes, ligne) {
  if (!(ligne.assiette_minimale_base > 0)) {
    return 0.0;
  }
  const paquet = moteur.macro.paquet;
  const regle = assietteMinimaleDe(paquet, ligne.affiliation, ligne.annee);
  if (regle === null) {
    return 0.0;
  }
  if (codes.some((c) => regle[1].includes(c))) {
    return ligne.assiette_minimale_base;
  }
  const complementaire = assietteMinimaleDe(paquet, ligne.affiliation, ligne.annee, codes);
  if (complementaire === null) {
    return 0.0;
  }
  return montantAssietteMinimale(complementaire,
    moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
    moteur.macro.smicHoraireDe(ligne.annee, moteur.macro.statutsDeMayotte.has(ligne.affiliation)),
    ligne.fraction_annee);
}

/** Points de retraite proportionnelle agricole d'une année (R. 732-71).
 *
 * Escalier à quatre marches : quinze points jusqu'à 400 SMIC horaires, une
 * pente jusqu'à trente à 800 SMIC, un plateau à trente jusqu'à deux fois le
 * minimum contributif, puis une pente jusqu'au maximum M de l'année, que
 * R. 732-70 définit par (PM − AVTS) / (37,5 × valeur du point).
 */
export function pointsMsa(moteur, periode, annee, revenu) {
  const smic = moteur.macro.smic_horaire.valeur(annee);
  const passAnnuel = moteur.macro.plafond_securite_sociale.valeur(annee);
  const valeurPoint = liquider.valeurPointFiche(moteur, periode, annee);
  if (smic <= 0 || passAnnuel <= 0 || valeurPoint <= 0) {
    return 0.0;
  }
  // L'allocation aux vieux travailleurs salariés au 1er janvier de l'année
  // (R. 732-70), et non la retraite forfaitaire, figée depuis 2014.
  const lue = moteur.minimumContributif.avts(annee);
  const avts = lue !== null ? lue[0] : (periode.pension_forfaitaire_annuelle ?? 0.0)
    * moteur.macro.coefficientPrix(periode.pension_forfaitaire_annee ?? annee, annee);
  // Le minimum en vigueur au 1er janvier de l'année : R. 732-71 ne dit pas à
  // quelle date le lire.
  const minimumContributif = moteur.minimumContributif.valeurs(annee)[0];
  const maximum = (0.5 * passAnnuel - avts) / (37.5 * valeurPoint);
  let points;
  if (revenu <= 400 * smic) {
    points = 15.0;
  } else if (revenu <= 800 * smic) {
    points = Math.min(30.0, 15.0 + 15.0 * (revenu - 400 * smic) / (400 * smic));
  } else if (revenu <= 2 * minimumContributif || passAnnuel <= 2 * minimumContributif) {
    points = 30.0;
  } else {
    points = Math.min(maximum, 30.0 + (maximum - 30.0)
      * (revenu - 2 * minimumContributif)
      / (passAnnuel - 2 * minimumContributif));
  }
  // Arrondi « au nombre entier le plus proche » (R. 732-71, dernier alinéa).
  return Math.floor(points + 0.5 + 1e-9);
}

export const FICHE_DES_POINTS_TABAC = "ravgdt_allocation_viagere";

/**
 * LES POINTS TABAC d'un exercice : les remises corrigées de l'article 15,
 * divisées par cent fois un prix (arrêté du 13 novembre 1963, article 14).
 * Les remises corrigées comptent chaque fraction des remises de l'exercice pour
 * le coefficient de sa tranche, et rien au-delà de la dernière. Depuis
 * l'exercice 2005, le prix est la « valeur d'achat du point », fixée au 1er
 * janvier suivant ; au-delà de la dernière lue, elle suit les prix (hypothèse,
 * fiabilité moyenne). Avant, `pointsTabacEnFrancs`. Rend [points, fiabilité],
 * ou null si la fiche ne compte pas cet exercice.
 */
export function pointsTabac(moteur, annee, remises) {
  const parametres = moteur.fichesDatees.versionAuxDates(FICHE_DES_POINTS_TABAC,
    { "revenu.annee": `${annee}-01-01` })?.parametres ?? {};
  if (parametres.tranches_des_remises_francs) {
    return [pointsTabacEnFrancs(parametres, annee, remises * FRANCS_PAR_EURO),
      Fiabilite.ESTIMEE];
  }
  const tranches = parametres.tranches_des_remises_euros;
  if (!tranches) {
    return null;
  }
  const lues = parametres.valeur_d_achat_par_exercice ?? {};
  let achat = lues[annee];
  let fiabilite = Fiabilite.CERTIFIEE;
  if (achat === undefined) {
    const derniere = Math.max(...Object.keys(lues).map(Number));
    achat = lues[derniere] * moteur.macro.coefficientPrix(derniere, annee);
    fiabilite = Fiabilite.MOYENNE;
  }
  return [remisesCorrigees(tranches, remises) / (100 * achat), fiabilite];
}

/** Les remises corrigées de l'article 15 : chaque fraction pour son coefficient. */
function remisesCorrigees(tranches, remises) {
  let corrigees = 0.0;
  for (const [bas, haut, coefficient] of tranches) {
    corrigees += Math.max(0.0, Math.min(remises, haut ?? Infinity) - bas) * coefficient;
  }
  return corrigees;
}

/**
 * Les points tabac d'un exercice de 1963 à 2004, sur ses remises en francs :
 * « (Remises corrigées x 1) / (100 x coefficient de référence) » (article 14).
 * Les tranches sont celles du dernier arrêté qui vaut à l'exercice ; jusqu'en
 * 1974, des remises sous un seuil comptent « pour moitié » et sont majorées.
 * Le coefficient, que rien ne publie, est estimé par le prix du tabac (fiche,
 * approximations).
 */
export function pointsTabacEnFrancs(parametres, annee, remises) {
  if (!(remises > 0)) {
    return 0.0;
  }
  const redaction = Math.max(...Object.keys(parametres.tranches_des_remises_francs)
    .map(Number).filter((debut) => debut <= annee));
  const [seuil, majoration] = parametres.petites_remises_francs?.[redaction] ?? [0, 0];
  const corrigees = remises < seuil ? remises / 2 + majoration
    : remisesCorrigees(parametres.tranches_des_remises_francs[redaction], remises);
  return corrigees / (100 * parametres.coefficient_de_reference_par_exercice[annee]);
}

/**
 * La fiche des points de retraite proportionnelle de 1981 à 1989, au revenu
 * cadastral : ses versions portent le barème du décret n° 80-808 (article 8
 * et annexe, repris par R. 732-69 du code rural « pour les années 1981 et
 * suivantes ») et le rapport qui déduit le revenu cadastral du revenu.
 */
export const FICHE_DES_POINTS_AU_REVENU_CADASTRAL = "points_agricoles_au_revenu_cadastral";

/** Les francs d'un euro : le barème de 1981 est écrit en francs. */
const FRANCS_PAR_EURO = 6.55957;

/**
 * Le revenu cadastral, en francs, déduit d'un revenu annuel en euros : « 5,54 F
 * de revenu professionnel pour 1 F de revenu cadastral » (décret n° 92-793,
 * article 20), que la version de la fiche porte. Le texte l'écrit pour la
 * cotisation de solidarité de 1992 ; le lire en arrière est une CONVENTION,
 * que le propriétaire a retenue le 20 novembre 2026 : le simulateur ne
 * connaît que des revenus.
 */
export function revenuCadastralDeduit(parametres, revenu) {
  return Math.max(0.0, revenu) * FRANCS_PAR_EURO
    / parametres.revenu_professionnel_pour_un_franc_cadastral;
}

/**
 * Les points de retraite proportionnelle d'une année, selon le « revenu
 * cadastral servant de base aux cotisations », en francs. « Au plus égal à »
 * le premier seuil et « supérieur » au dernier rangent chaque seuil dans la
 * tranche du bas ; le seuil que deux lignes nomment se lit de même.
 */
export function pointsAuRevenuCadastral(parametres, revenuCadastral) {
  const seuils = parametres.seuils_en_francs;
  for (let i = 0; i < seuils.length; i += 1) {
    if (revenuCadastral <= seuils[i]) {
      return parametres.points[i];
    }
  }
  return parametres.points[seuils.length];
}

/** Le plancher de R. 732-73, seize points par an, pour les retraites
 * proportionnelles qui prennent effet après 1993. Abrogé le 1er janvier 2026,
 * il vaut encore pour les pensions qui prennent effet depuis : R. 732-66 lit
 * les points de la part du b du 2° de L. 732-24 « en application des articles
 * R. 732-69 à R. 732-77 [...] dans leur rédaction antérieure au décret
 * n° 2025-1409 », R. 732-73 compris ; et l'article 6 de ce décret garde la
 * section entière aux pensions de 2026 et 2027, points de 2016 à 2025 compris
 * dans leur calcul provisoire. */
export const POINTS_MSA_MINIMUM = 16.0;

/** Les points de R. 732-69 à R. 732-72 portés au plancher de R. 732-73. */
export function pointsMsaRetenus(points, anneeLiquidation) {
  if (anneeLiquidation >= 1994) {
    return Math.max(points, POINTS_MSA_MINIMUM);
  }
  return points;
}

/**
 * LES ANNUITÉS DU CHEF D'AVANT 1981, restées au rendement de leurs
 * cotisations faute du revenu cadastral qui les rangerait dans leur barème :
 * chaque barème de ces années commence à quinze points (décret n° 67-570,
 * articles 3 et 4 ; décret n° 74-443, article 1er), qu'R. 732-69 garde, et
 * 1968, 1969 et 1970 valident une annuité de plus (décret n° 68-571). La
 * version de la fiche `points_agricoles_au_revenu_cadastral` de l'année porte
 * `points_au_moins`, `annuite_supplementaire`, `sans_plancher_du_bareme` et
 * `part_de_l_annee`. Rend, par
 * année de chef, [plancher du barème, plancher retenu — seize pour une
 * pension prise depuis 1994 (R. 732-73 ; R. 732-66 depuis 2026) —, annuité supplémentaire], en points.
 */
export function annuitesDuChefDAvant1981(moteur, carriere) {
  const parts = new Map();
  for (const ligne of carriere.lignes) {
    if (ligne.affiliation !== "exploitant_agricole") {
      continue;
    }
    const version = moteur.fichesDatees.versionAuxDates(FICHE_DES_POINTS_AU_REVENU_CADASTRAL,
      { "revenu.annee": `${ligne.annee}-01-01` });
    const parametres = version === null ? null : version.parametres;
    if (parametres === null || parametres.existe
        || parametres.points_au_moins === null || parametres.points_au_moins === undefined) {
      continue;
    }
    const part = carriere.partCotiseeLigne(ligne);
    if (part <= 0) {
      continue;
    }
    const deja = parts.get(ligne.annee);
    parts.set(ligne.annee, [Math.min(1.0, (deja === undefined ? 0.0 : deja[0]) + part),
      parametres]);
  }
  const annuites = new Map();
  for (const [annee, [part, parametres]] of parts) {
    // 1952 : les points du barème attendent une décision du propriétaire
    // (`sans_plancher_du_bareme`) ; R. 732-73 la compte « pour une
    // demi-année » au plancher de seize (`part_de_l_annee`).
    const moitie = (parametres.part_de_l_annee ?? {})[annee] ?? 1.0;
    const sansBareme = (parametres.sans_plancher_du_bareme ?? []).includes(annee);
    const bareme = sansBareme ? 0.0 : parametres.points_au_moins * part;
    const seize = pointsMsaRetenus(0.0, carriere.anneeLiquidation) * part * moitie;
    const retenu = Math.max(bareme, seize);
    if (retenu <= 0) {
      continue;
    }
    annuites.set(annee, [
      bareme, retenu, (parametres.annuite_supplementaire ?? []).includes(annee),
    ]);
  }
  return annuites;
}

/** La fiche de la retraite proportionnelle des non-salariés agricoles. */
export const FICHE_DE_LA_RETRAITE_PROPORTIONNELLE_MSA = "retraite_proportionnelle_msa";

/**
 * Vrai quand l'année de la ligne n'ouvre AUCUNE RETRAITE PROPORTIONNELLE à
 * son statut, au régime de base des non-salariés agricoles : avant le
 * 1er janvier 1994, le conjoint et les membres de la famille du chef n'ont
 * que la retraite forfaitaire (code rural ancien, art. 1122 et 1122-1) — ni
 * points ni cotisation portée au rendement ; leurs trimestres, que compte
 * `compter`, restent. Les statuts sont ceux de la version de la fiche que
 * choisit l'année (`affiliations_sans_proportionnelle`).
 */
export function sansRetraiteProportionnelle(fichesDatees, code, ligne) {
  if (code !== "msa_non_salaries") {
    return false;
  }
  const version = fichesDatees.versionAuxDates(FICHE_DE_LA_RETRAITE_PROPORTIONNELLE_MSA,
    { "revenu.annee": `${ligne.annee}-01-01` });
  return version !== null
    && (version.parametres.affiliations_sans_proportionnelle ?? []).includes(ligne.affiliation);
}

/**
 * L'assiette FORFAITAIRE du collaborateur d'exploitation et de l'aide
 * familial, en SMIC horaires, ou `null` : 400 SMIC au régime de base depuis
 * 2004 (D. 731-123, D. 731-120), 600 depuis 2026 ; 1 200 SMIC à la RCO depuis
 * 2011 (D. 732-155, II). Voir acquerir.py.
 */
export function assietteDuCollaborateur(code, ligne) {
  if (ligne.affiliation !== "collaborateur_agricole") {
    return null;
  }
  if (code === "msa_non_salaries" && ligne.annee >= 2004) {
    return ligne.annee < 2026 ? 400.0 : 600.0;
  }
  if (code === "msa_rco" && ligne.annee >= 2011) {
    return 1200.0;
  }
  return null;
}

/**
 * La fiche de la cotisation de retraite complémentaire du chef d'exploitation
 * agricole, en deux parts depuis 2026.
 */
export const FICHE_DE_LA_COTISATION_RCO = "cotisation_rco_agricole_2026";

/**
 * La version de cette fiche qui donne deux parts à la cotisation de la ligne, et
 * ses points à « la cotisation acquittée par l'assuré pour l'année considérée »
 * (D. 732-155, I), ou `null` : hors de la RCO, avant 2026, et pour le collaborateur
 * et l'aide familial, au forfait (D. 732-165, IV).
 */
function rcoEnDeuxParts(fichesDatees, code, ligne) {
  if (code !== "msa_rco" || assietteDuCollaborateur(code, ligne) !== null) {
    return null;
  }
  const version = fichesDatees.versionAuxDates(FICHE_DE_LA_COTISATION_RCO,
    { "revenu.annee": `${ligne.annee}-01-01` });
  return version?.parametres.existe ? version : null;
}

/**
 * La SECONDE PART de la cotisation de retraite complémentaire du chef
 * d'exploitation agricole, en euros, pour les périodes courant depuis le
 * 1er janvier 2026 (D. 732-165, I, 2°, rédaction du décret n° 2024-688) : une
 * part sur l'assiette, avant qu'elle soit relevée au minimum, au taux qui
 * croît avec elle — de zéro à 1 % quand elle va de zéro à 40 % du plafond de
 * la sécurité sociale, de 1 % à 1,3 % jusqu'à 60 %, de 1,3 % à 1,8 % jusqu'au
 * plafond, de 1,8 % à 3 % jusqu'à deux plafonds, 3 % au-delà. Les seuils et
 * les taux sont ceux de la version de la fiche que choisit l'année de la
 * cotisation ; `plafond` est celui des mois de la ligne. Nulle où la
 * cotisation n'a pas deux parts : `rcoEnDeuxParts`. Voir acquerir.py.
 */
export function secondePartDeRco(fichesDatees, code, ligne, assiette, plafond) {
  const version = assiette > 0 && plafond > 0
    ? rcoEnDeuxParts(fichesDatees, code, ligne) : null;
  if (version === null) {
    return 0.0;
  }
  const seuils = version.parametres.seuils_en_plafonds;
  const taux = version.parametres.taux_aux_seuils;
  let seuilBas = 0.0;
  let tauxBas = 0.0;
  for (let i = 0; i < seuils.length; i += 1) {
    if (assiette < seuils[i] * plafond) {
      return (tauxBas + (taux[i] - tauxBas) * (assiette - seuilBas * plafond)
        / ((seuils[i] - seuilBas) * plafond)) * assiette;
    }
    seuilBas = seuils[i];
    tauxBas = taux[i];
  }
  return tauxBas * assiette;
}

/** La fiche des points du trimestre d'un accouchement, à la CNAVPL. */
export const FICHE_DES_POINTS_D_ACCOUCHEMENT = "cnavpl_points_d_accouchement";

/**
 * LES POINTS DU TRIMESTRE D'UN ACCOUCHEMENT au régime de base des libéraux,
 * `[régime, année, points]` : « Les femmes ayant accouché au cours d'une année
 * civile d'affiliation [...] bénéficient de points supplémentaires au titre du
 * trimestre civil au cours duquel survient l'accouchement » (L. 643-1,
 * troisième alinéa), cent (D. 643-1), depuis 2004 ; depuis le décret
 * n° 2012-138, en vigueur le 1er mars 2012 (sa notice vise les pensions prenant
 * effet depuis le 1er avril 2010 ; le modèle le lit, lecture retenue et
 * déclarée, pour les accouchements depuis son entrée en vigueur), « sans que cette attribution puisse avoir
 * pour effet de porter le nombre de points acquis dans le présent régime pour
 * l'année considérée au-delà de 550 », 582 depuis 2025. Une année d'affiliation
 * est une année où la CNAVPL crédite des points ; deux naissances du même
 * trimestre civil n'en font qu'un. Les paramètres sont ceux de la version de
 * la fiche que choisit la date du premier accouchement du trimestre, le
 * plafond celui de l'année.
 */
export function pointsDAccouchement(fichesDatees, carriere, credits) {
  if (carriere.sexe !== "F") {
    return [];
  }
  const pointsDeLAnnee = new Map();
  for (const [code, annee, points] of credits) {
    if (code === "cnavpl") {
      pointsDeLAnnee.set(annee, (pointsDeLAnnee.get(annee) ?? 0.0) + points);
    }
  }
  // Le premier accouchement de chaque trimestre civil, dont la date choisit
  // la version (le plafond de 2012 suit la date de l'accouchement).
  const premiers = new Map();
  for (const [, naissance] of carriere.naissancesDesEnfants) {
    const texte = String(naissance);
    const date = texte.length === 7 ? `${texte}-01` : texte;
    const annee = Number(date.slice(0, 4));
    const trimestre = Math.floor((Number(date.slice(5, 7)) - 1) / 3);
    if (!pointsDeLAnnee.has(annee)) {
      continue;
    }
    const cle = annee * 4 + trimestre;
    if (!premiers.has(cle) || date < premiers.get(cle)) {
      premiers.set(cle, date);
    }
  }
  const accordes = new Map();
  for (const [cle, date] of [...premiers].sort(([a], [b]) => a - b)) {
    const annee = Math.floor(cle / 4);
    const parametres = fichesDatees.versionAuxDates(FICHE_DES_POINTS_D_ACCOUCHEMENT,
      { "enfant.naissance": date })?.parametres ?? null;
    if (parametres === null || !(parametres.points_par_accouchement > 0)
        || annee < parametres.premiere_annee) {
      continue;
    }
    let points = parametres.points_par_accouchement;
    let plafond = null;
    for (const ligne of parametres.plafonds_par_annee ?? []) {
      if (annee >= ligne.depuis) {
        plafond = ligne.points;
      }
    }
    const deja = accordes.get(annee) ?? 0.0;
    if (plafond !== null) {
      points = Math.min(points, Math.max(0.0, plafond - pointsDeLAnnee.get(annee) - deja));
    }
    accordes.set(annee, deja + points);
  }
  const attribues = [];
  for (const [annee, points] of [...accordes].sort(([a], [b]) => a - b)) {
    if (points > 0) {
      attribues.push(["cnavpl", annee, points]);
    }
  }
  return attribues;
}

/**
 * Points que ce régime attribue sans cotisation à la liquidation, et la
 * fiabilité de la durée requise qui les conditionne : cent points par année
 * de chef d'exploitation d'avant 2003 à la RCO agricole (D. 732-154), dans
 * la limite de 37,5 ans moins les années de RCO, à qui a dix-sept ans et
 * demi comme chef (D. 732-151) et le taux plein de son régime de base
 * (L. 732-56, II, 2°) — la durée requise jusqu'au 31 août 2023, la pension
 * liquidée au taux plein depuis. `auTauxPlein` les ouvre au taux plein quelle
 * que soit la date d'effet : ceux que le relèvement de septembre 2023 attribue
 * aux pensions prises avant. Voir `points_gratuits` dans le Python.
 */
export function pointsGratuits(moteur, periode, carriere, assurance, trimestres, ageLiquidation,
  auTauxPlein = false) {
  const regle = periode.points_gratuits;
  if (regle.statuts !== null && regle.statuts !== undefined) {
    return [pointsDIntegration(regle, carriere), null];
  }
  const base = moteur.catalogue.obtenir(regle.regime);
  const periodeBase = periodeDeLiquidation(base, carriere.dateLiquidation);
  if (periodeBase === null) {
    return [0.0, null];
  }
  // Seules les années de chef à titre exclusif ou principal (L. 732-56, II ;
  // D. 732-151) : `Carriere.qualiteAgricole`.
  const valides = (code, avant = null, chef = false) => {
    let total = 0;
    for (const [annee, nombre] of assurance.get(code) ?? []) {
      if ((avant === null || annee < avant)
          && (!chef || carriere.qualiteAgricole(annee) === "chef")) {
        total += Math.min(nombre, carriere.plafondTrimestres(annee));
      }
    }
    return total;
  };
  if (valides(regle.regime, null, true) < regle.annees_minimum * 4) {
    return [0.0, null];
  }
  const [requis, fiabilite] = ouvrir.dureeRequise(moteur, periodeBase, carriere);
  let tauxPlein = trimestres >= requis;
  const [anneeDepuis, moisDepuis] = regle.taux_plein_depuis;
  if (!tauxPlein && (auTauxPlein
      || carriere.dateLiquidation.rang >= new DateMois(anneeDepuis, moisDepuis).rang)) {
    tauxPlein = ageLiquidation >= ouvrir.ageTauxPlein(moteur, periodeBase, carriere);
  }
  if (!tauxPlein) {
    return [0.0, fiabilite];
  }
  const retenus = Math.min(
    valides(regle.regime, regle.avant, true),
    Math.max(0.0, regle.annees_maximum * 4 - valides(periode.regime)),
  );
  return [regle.points_par_annee * retenus / 4, fiabilite];
}

/**
 * Les points d'INTÉGRATION d'une population qui rejoint le régime : à la
 * complémentaire de la CARCDSF, « 1,5 point par année civile complète
 * d'exercice de l'activité libérale antérieure au 1er janvier 2009 dans la
 * limite de 45 points » aux sages-femmes (décret n° 2008-1423, article 3),
 * attribués à leur affiliation, sans condition de taux plein ni de durée.
 * À celle des avocats, « 120 points par année d'ancienneté » d'avant 1979 aux
 * « avocats en activité à la date de mise en oeuvre du régime » (règlement
 * annexé au décret n° 79-316, article 15), `en_activite_a_la_creation`.
 * Une année compte quand l'une de ses lignes, sous l'un des `statuts`, couvre
 * l'année civile entière ; rien n'est dû à qui n'a exercé sous aucun d'eux
 * depuis `avant`, jamais affilié, ni à qui avait liquidé avant `avant` sa
 * pension du régime de base `regime` (article 3, seconde phrase). Voir
 * `PointsGratuits.statuts` dans le Python.
 */
function pointsDIntegration(regle, carriere) {
  // « Cette disposition n'est pas applicable aux sages-femmes qui, au
  // 1er janvier 2009, ont liquidé leur pension au titre du régime de base. »
  const demande = carriere.demandesDePension.get(regle.regime);
  if (demande !== undefined && demande.rang < new DateMois(regle.avant, 1).rang) {
    return 0.0;
  }
  const statuts = new Set(regle.statuts);
  const siennes = carriere.lignes.filter((ligne) => statuts.has(ligne.affiliation)
    && ligne.type_periode === "emploi" && carriere.partRetenueLigne(ligne) > 0.0);
  if (!siennes.some((ligne) => (regle.en_activite_a_la_creation
    ? ligne.annee === regle.avant : ligne.annee >= regle.avant))) {
    return 0.0;
  }
  const anterieures = siennes.filter((ligne) => ligne.annee < regle.avant);
  const completes = anterieures.filter(
    (ligne) => carriere.partRetenueLigne(ligne) >= 1.0 - 1e-9).length;
  const points = regle.points_par_annee * Math.min(completes, regle.annees_maximum);
  const tranche = regle.tranche_superieure;
  return tranche === null || tranche === undefined ? points : points
    + pointsDeLaTrancheSuperieure(tranche, regle.avant, anterieures)
      * Math.min(completes, tranche.annees_maximum);
}

/**
 * Les points gratuits qu'une année d'ancienneté ouvre de plus à qui cotisait
 * « dans la tranche supérieure de revenus », « en fonction du revenu
 * professionnel moyen des trois années précédant la mise en vigueur du régime »
 * (règlement de la complémentaire des avocats, article 16). Voir
 * `TrancheSuperieure` dans le Python.
 */
function pointsDeLaTrancheSuperieure(tranche, avant, lignes) {
  const revenus = new Map();
  for (const ligne of lignes) {
    if (ligne.annee >= avant - tranche.annees_de_revenu) {
      revenus.set(ligne.annee, (revenus.get(ligne.annee) ?? 0.0) + ligne.revenu);
    }
  }
  const { borne_basse_euros: basse, borne_haute_euros: haute } = tranche;
  const moyen = [...revenus.values()].reduce(
    (somme, revenu) => somme + Math.min(revenu, haute), 0.0) / tranche.annees_de_revenu;
  return auPointLePlusProche(
    tranche.points_maximum * Math.max(0.0, moyen - basse) / (haute - basse));
}

/** « Établi à la seconde décimale » : au centième le plus proche. */
export function arrondiAuCentieme(valeur) {
  return Math.floor(valeur * 100 + 0.5 + 1e-9) / 100;
}

/**
 * La part des mois de l'année que le forfait des points d'invalidité couvre :
 * un, zéro, ou celle des mois qui suivent `forfait_depuis` l'année où il
 * commence. Voir `PointsInvalidite.part_au_forfait` dans le Python.
 */
function partAuForfait(regle, annee) {
  if (regle.forfait_depuis === null || regle.forfait_depuis === undefined) {
    return 1.0;
  }
  const [debut, mois] = regle.forfait_depuis;
  return Math.min(1.0, Math.max(0.0, (12 * (annee - debut) + 13 - mois) / 12));
}

/**
 * Les trimestres d'une année sans exercice que le régime d'un libéral paie en
 * points (`par: trimestre_valide`) : ceux que la ligne compte à l'assurance,
 * jusqu'au trimestre civil qui suit l'âge où l'allocation d'invalidité s'arrête
 * quand la règle en écrit un, ou l'âge légal de la génération s'il vient plus
 * tôt. La maladie doit durer les mois que la règle demande dans l'année, ou
 * davantage d'affilée : ceux des années `depuis` à la sienne que `lignes` porte.
 */
function trimestresExoneres(moteur, carriere, regle, ligne, lignes, depuis) {
  const mois = (concernees) => concernees.reduce(
    (somme, autre) => somme + carriere.partRetenueLigne(autre) * 12, 0);
  const requis = regle.maladie_mois ?? null;
  if (requis !== null && ligne.type_periode === "maladie"
      && mois([ligne]) < requis - 1e-9
      && mois(lignes.filter(({ annee }) => annee >= depuis && annee <= ligne.annee))
        <= requis + 1e-9) {
    return 0;
  }
  const trimestres = carriere.trimestresRetenus(ligne);
  if (regle.jusqu_a_l_age === undefined) {
    return trimestres;
  }
  const legal = ageLegalDeLAssure(moteur, carriere);
  const terme = carriere.dateDeLAge(Math.min(regle.jusqu_a_l_age, legal?.[0] ?? Infinity));
  // `terme` est le premier du mois qui suit l'âge ; deux mois de plus mènent au
  // moins au trimestre civil suivant, que `trimestresCivils` arrondit.
  return Math.min(trimestres, trimestresCivils(
    Math.max(0, Math.min(12, 12 * (terme.annee - ligne.annee) + terme.mois + 1))));
}

/** Un autre métier cotise-t-il l'année de cette ligne ? */
function cotiseACote(moteur, carriere, ligne) {
  return carriere.lignes.some((autre) => autre !== ligne && autre.annee === ligne.annee
    && ligneCotisee(moteur, carriere, autre));
}

/**
 * Les points attribués sans cotisation à l'assuré invalide : [régime, année,
 * points, fiabilité], dans l'ordre des lignes.
 *
 * Aux complémentaires des artisans et des commerçants, pour chaque mois
 * d'invalidité. Au RCI, le quotient au centième des points cotisés avant
 * l'invalidité par les mois entiers d'activité qui les ont cotisés, deux points
 * par mois à qui n'en a cotisé aucun depuis l'arrêté du 19 juin 2024 (règlement
 * du RCI, article 9) ; avant 2013, seize points par trimestre ou le quotient par
 * trimestre à l'artisan, deux points par mois au commerçant (annexe 1, 3).
 *
 * Aux régimes des libéraux, pour chaque trimestre d'assurance de l'invalide, ou
 * du malade que son incapacité exonère : cent points à la base (D. 643-1), un à la
 * complémentaire des médecins (statuts de la CARMF, article 19), et ceux de la
 * cotisation forfaitaire à l'ASV du médecin affilié avant son invalidité
 * (règlement du 10 juillet 2026, III, article 4). L'invalide qui travaille à côté
 * ne les a pas (`sans_autre_activite` ; statuts de la CNAVPL, article 36) ; le
 * médecin malade les a sans autre condition, sa cotisation restant due
 * (`malade_cotise`). Voir `PointsInvalidite` dans le Python.
 */
export function pointsDInvalidite(moteur, coordination, credits) {
  const carriere = coordination.carriere;
  const lignes = carriere.lignes;
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const attribues = [];
  lignes.forEach((ligne, i) => {
    if (ligne.type_periode !== "invalidite" && ligne.type_periode !== "maladie") {
      return;
    }
    const part = carriere.partRetenueLigne(ligne);
    if (part <= 0) {
      return;
    }
    for (const code of coordination.regimes[i]) {
      if (!moteur.catalogue.contient(code)) {
        continue;
      }
      const regime = moteur.catalogue.obtenir(code);
      const porteuse = regime.deLAnnee(ligne.annee).find(
        (periode) => periode.points_invalidite !== null
          && periode.points_invalidite !== undefined);
      if (porteuse === undefined) {
        continue;
      }
      const regle = porteuse.points_invalidite;
      const cotise = ligne.type_periode === "maladie" && regle.malade_cotise === true;
      const motifs = regle.motifs ?? ["invalidite"];
      if (!cotise && (!motifs.includes(ligne.type_periode)
          || effet < (regle.liquidation_depuis ?? "")
          || (regle.sans_autre_activite && ligne.type_periode === "invalidite"
            && cotiseACote(moteur, carriere, ligne)))) {
        continue;
      }
      const sansExercice = lignes.filter((autre) => motifs.includes(autre.type_periode));
      let debut = ligne.annee;
      while (sansExercice.some(({ annee }) => annee === debut - 1)) {
        debut -= 1;
      }
      if (!cotise && regle.apres_cotisation
          && !credits.some(([credite, annee]) => credite === code && annee < debut)) {
        continue;
      }
      const moisParUnite = regle.par === "mois" ? 1 : 3;
      let unites = part * 12 / moisParUnite;
      if (regle.par === "trimestre_valide") {
        unites = cotise ? carriere.trimestresRetenus(ligne)
          : trimestresExoneres(moteur, carriere, regle, ligne, sansExercice, debut);
      }
      let parUnite = 0.0;
      if (regle.proportionnels) {
        // Le régime et ceux qu'il reprend, à leur coefficient.
        const repris = new Map([[code, 1.0]]);
        for (const ancien of regime.succede_a) {
          const fusion = moteur.conversionsPoints.fusion(ancien, code);
          if (fusion !== null) {
            repris.set(ancien, fusion.coefficient);
          }
        }
        let cotises = 0;
        for (const [regimeCredite, annee, points] of credits) {
          if (repris.has(regimeCredite) && annee < debut) {
            cotises += points * repris.get(regimeCredite);
          }
        }
        let mois = 0;
        lignes.forEach((autre, j) => {
          if (autre.cotise && autre.annee < debut
              && coordination.regimes[j].some((c) => repris.has(c))) {
            mois += carriere.partRetenueLigne(autre) * 12;
          }
        });
        const entieres = Math.floor(Math.floor(mois + 1e-9) / moisParUnite);
        if (cotises > 0 && entieres > 0) {
          parUnite = arrondiAuCentieme(cotises / entieres);
        }
      }
      if (parUnite <= 0 && regle.forfait !== null && regle.forfait !== undefined) {
        parUnite = regle.forfait * partAuForfait(regle, ligne.annee);
      }
      if (parUnite * unites > 0) {
        const [echelle] = moteur.conversionsPoints.echelle(
          porteuse.points_de ?? code, ligne.annee, carriere.anneeLiquidation);
        attribues.push([code, ligne.annee, parUnite * unites * echelle, regime.fiabilite]);
      }
    }
  });
  return attribues;
}

/**
 * Ce que l'étape écrit. Son schéma :
 * `data/reference/etapes/acquerir_les_droits.yaml`. Les crédits de points et
 * de cotisations sont la source ; les comptes par régime que la liquidation
 * lit en sont les sommes, faites dans l'ordre des crédits, puis réduites par le
 * plafond de la durée, puis augmentées des points gratuits.
 */
export class Droits {
  constructor({ carriere, points, cotisations, plafonds, gratuits, abattus = [],
    finParRegime, fiabilitePoints, pointsAcquis, majorationPoints, pointsMajores,
    cumulCotisations, pointsAbattus = new Map() }) {
    this.carriere = carriere;
    /** Les points crédités, dans l'ordre : [régime, année, points, taux]. */
    this.points = points;
    /** Les cotisations revalorisées : [régime, année, montant]. */
    this.cotisations = cotisations;
    /** La durée plafonnée : [régime, trimestres, avant l'âge, retenus]. */
    this.plafonds = plafonds;
    /** Les points gratuits : régime -> [points, année avant laquelle]. */
    this.gratuits = gratuits;
    /**
     * Ceux des points crédités qui gardent le coefficient pour âge au taux
     * plein, [régime, année, points] : l'Agirc, tranche C, jusqu'en 2015.
     */
    this.abattus = abattus;
    /** La dernière année qui verse à chaque régime. */
    this.finParRegime = finParRegime;
    /** La fiabilité des points de chaque régime qui en crédite. */
    this.fiabilitePoints = fiabilitePoints;
    /** Les comptes que la liquidation lit. */
    this.pointsAcquis = pointsAcquis;
    this.majorationPoints = majorationPoints;
    this.pointsMajores = pointsMajores;
    this.cumulCotisations = cumulCotisations;
    /** Par régime, la somme des points abattus, plafond de la durée compris. */
    this.pointsAbattus = pointsAbattus;
  }

  /** Les régimes où un droit est acquis, points ou cotisations. */
  get codes() {
    return [...new Set([...this.cumulCotisations.keys(), ...this.pointsAcquis.keys()])].sort();
  }

  /** Les droits, tels que leur schéma les décrit. */
  donnees() {
    return {
      schema_version: SCHEMA_VERSION,
      personne: this.carriere.personne,
      regimes: [...this.finParRegime].map(([regime, fin]) => ({
        regime, derniere_annee: DateMois.depuisRang(fin).annee,
        fiabilite: this.fiabilitePoints.has(regime)
          ? nomFiabilite(this.fiabilitePoints.get(regime)) : null,
      })),
      points: this.points.map(([regime, annee, points, taux]) => ({
        regime, annee, points, majoration: taux,
      })),
      cotisations: this.cotisations.map(([regime, annee, montant]) => ({ regime, annee, montant })),
      plafonds: this.plafonds.map(([regime, total, avantAge, retenus]) => ({
        regime, trimestres: total, avant_age: avantAge, retenus,
      })),
      gratuits: [...this.gratuits].map(([regime, [points, avant]]) => ({ regime, points, avant })),
      abattus: this.abattus.map(([regime, annee, points]) => ({ regime, annee, points })),
    };
  }
}

/**
 * Combien d'enfants compte la majoration des points que `regime` a inscrits en `annee`,
 * selon la version de la fiche. Ceux qui sont nés avant un jour (`enfants_nes_avant`), pour
 * les points de l'Arrco d'avant 1999 d'une pension prise de 1999 à 2011 : « Seuls « les
 * enfants de l'ouvrant droit » nés avant le 1er janvier 1999 […] sont pris en
 * considération » (guide réglementaire Agirc-Arrco de mars 2016, X.4.2.3.1, a). Ceux qui
 * sont nés à la date d'effet (`enfants_nes_a_la_date_d_effet`) : « les enfants nés
 * postérieurement à cette date ne sont pas pris en compte » (X.3.1.3). Tous, sinon.
 */
export function enfantsDesPoints(moteur, carriere, regime, annee) {
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const regle = moteur.fichesDatees.versionAuxDates(FICHE_DES_ENFANTS_NES_OU_ELEVES, {
    "liquidation.date_effet": effet, "periode.debut": `${annee}-01-01`,
  })?.parametres;
  const nes = (compte) => carriere.naissancesDesEnfants.filter(([, jour]) => compte(jour)).length;
  if (regle?.enfants_nes_avant?.regimes.includes(regime)) {
    return nes((jour) => jour < regle.enfants_nes_avant.jour);
  }
  if (regle?.enfants_nes_a_la_date_d_effet?.includes(regime)) {
    return nes((jour) => jour <= effet);
  }
  return carriere.nombre_enfants;
}

/**
 * L'étape : les points et les cotisations de chaque année, puis la durée
 * qu'un régime plafonne, puis les points attribués sans cotisation.
 * `avecPointsGratuits` à faux retire ces derniers. Voir `acquerir` dans le
 * Python.
 */
export function acquerir(moteur, coordination, durees, avecPointsGratuits = true) {
  const carriere = coordination.carriere;
  const anneeLiquidation = carriere.anneeLiquidation;
  const ageLiquidation = carriere.age_liquidation || 0.0;
  // Cotisations des régimes en points dont on n'a pas le prix d'achat du
  // point : [régime, année, montant revalorisé].
  const cotisations = [];
  // La majoration pour enfants des points de l'Agirc-Arrco dépend de leur
  // année d'ACQUISITION : chaque point y entre avec son taux.
  const credits = [];
  // Ceux d'entre eux qui gardent le coefficient pour âge au taux plein.
  const abattus = [];
  // L'arrondi que la fiche écrit, par « régime|année » : `arrondirLesPointsDeLAnnee`.
  const arrondis = new Map();
  const crediter = (code, annee, points, abattu = false) => {
    // Servis à la date d'effet : l'Agirc y prend le pourcentage de service de
    // son année (accord du 9 février 1994, article 2).
    const tauxPour = (enfants) => moteur.majorationsEnfantsPoints.taux(
      code, annee, enfants, anneeLiquidation);
    let taux = tauxPour(carriere.nombre_enfants);
    if (taux) {
      taux = tauxPour(enfantsDesPoints(moteur, carriere, code, annee));
    }
    credits.push([code, annee, points, taux]);
    if (abattu) {
      abattus.push([code, annee, points]);
    }
  };
  const fiabilitePoints = new Map();
  // Les lignes dont un régime à la durée crédite les trimestres, sous son plafond.
  const trimestresPlafonnables = new Map();
  const acheverLesTrimestres = compter.trimestresQueLaLigneAcheve(carriere);
  // Le dernier mois cotisé dans chaque régime (`finDeLaLigne`) : il désigne, dans une
  // chaîne de succession, la caisse qui liquide.
  const finParRegime = new Map();
  const finir = (code, rang) => {
    finParRegime.set(code, Math.max(finParRegime.get(code) ?? 0, rang));
  };
  // Les régimes dont une année n'ouvre que la retraite forfaitaire.
  const forfaitairesSeuls = new Set();
  // Ceux que la CNAF cotise pour le parent au foyer : ce salaire ouvre une pension à lui seul.
  const parentsAuFoyer = new Set();
  // Le chômage aux régimes complémentaires : voir acquerir.py.
  const chomage = chomageComplementaires(moteur.macro.paquet);
  // La date que les lignes ne disent pas : convention ou rupture.
  const debuts = chomage.debuts(carriere.lignes);
  // LES ANNÉES D'INVALIDITÉ que chaque régime sert, par leur ligne : l'activité
  // cumulée avec elles n'y cotise pas où la période le dit (`invalide_exonere`,
  // D. 635-2).
  const invalidites = new Map();
  carriere.lignes.forEach((ligne, i) => {
    if (ligne.type_periode !== "invalidite") {
      return;
    }
    for (const code of coordination.regimes[i]) {
      if (!invalidites.has(code)) {
        invalidites.set(code, new Set());
      }
      invalidites.get(code).add(ligne.annee);
    }
  });
  carriere.lignes.forEach((ligne, i) => {
    // Une ligne postérieure à la liquidation décrit une activité exercée
    // APRÈS le départ : elle n'ouvre pas de droits dans la pension qu'on
    // liquide. L'année du départ, elle, ouvre ceux de ses mois qui l'ont
    // précédé — ni zéro ni douze, mais le compte juste. Sauf l'année où
    // l'exploitant agricole cesse, qu'il cotise entière (L. 731-10-1 du code
    // rural), dont il a les points (R. 732-70, D. 732-155), et dont l'assiette
    // est le revenu de ses mois porté à douze (L. 731-15) : voir le Python.
    const partDeLaLigne = carriere.partCotiseeLigne(ligne);
    if (partDeLaLigne <= 0) {
      return;
    }
    if (ligne.revenu_avpf > 0) {
      for (const code of coordination.regimes[i].filter((c) => (
        porteLesParentsAuFoyer(moteur, c, carriere.dateLiquidation)))) {
        parentsAuFoyer.add(code);
        finir(code, finDeLaLigne(ligne));
      }
    }
    const auxMines = coordination.regimes[i].includes("mines")
      && compter.compteAuxMines(moteur, ligne, dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
    if (!ligne.cotise && ligne.familles_cotisantes.length === 0 && !auxMines) {
      return;
    }
    // Pendant une période indemnisée, seuls les régimes complémentaires
    // encaissent, et sur le salaire d'avant l'interruption.
    let baseLigne = ligne.cotise ? ligne.revenu : ligne.revenu_reference;
    if (partDeLaLigne !== ligne.fraction_annee && ligne.fraction_annee > 0) {
      baseLigne *= partDeLaLigne / ligne.fraction_annee;
    }
    const famillesAdmises = ligne.cotise ? null : new Set(ligne.familles_cotisantes);
    // Assurance (l'Unédic), solidarité ou préretraite du FNE (l'État) ;
    // `null` pour le reste. Trente jours au moins jusqu'en 1973.
    const debut = debuts.get(`${ligne.annee}|${ligne.type_periode}`) ?? null;
    const nature = ligne.cotise ? null : chomage.nature(ligne.type_periode, ligne.annee, debut);
    if (nature !== null && !chomage.assezLong(ligne.annee, partDeLaLigne)) {
      return;
    }
    // Deux plafonds pour la préretraite d'une convention conclue depuis le
    // 5 mai 1997.
    const plafondFne = nature === "fne" ? chomage.plafondPreretraite(debut) : null;
    if (plafondFne !== null) {
      baseLigne = Math.min(baseLigne, plafondFne * partDeLaLigne
        * moteur.macro.plafond_securite_sociale.valeur(ligne.annee));
    }
    // Les services passés : les points d'une année cotisée, à une pension
    // prise depuis la généralisation de l'Arrco au statut seulement. Voir
    // acquerir.py.
    const [services, generalisation, ageDuRegime] = moteur.affiliations.servicesPasses(
      ligne.affiliation, ligne.annee,
      moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee));
    // LE FORFAIT DU MICRO-ENTREPRENEUR : ses points s'achètent avec la part
    // de base et la part complémentaire de son forfait (D. 613-6), chacune à
    // la période de sa tranche, et non au barème sur son revenu abattu
    // (règlement du RCI, article 3 ; D. 643-1). Voir acquerir.py.
    const partsDuForfait = new Map();
    const forfaitDuMicro = ligne.micro && ligne.cotise
      ? forfaitMicro(moteur.macro, ligne.micro, ligne.annee) : null;
    if (forfaitDuMicro !== null) {
      const [[deBase, complementaire], [tauxBase, tauxComplementaire, tauxSeconde]] =
        forfaitDuMicro;
      partsDuForfait.set(deBase,
        [baseLigne * (tauxBase - tauxSeconde), baseLigne * tauxSeconde]);
      partsDuForfait.set(complementaire, [baseLigne * tauxComplementaire]);
    }
    for (const code of coordination.regimes[i]) {
      if (!moteur.catalogue.contient(code)) {
        continue;
      }
      const regime = moteur.catalogue.obtenir(code);
      const minier = auxMines && code === "mines";
      if (famillesAdmises !== null && !famillesAdmises.has(regime.famille) && !minier) {
        continue;
      }
      if (services.has(code)) {
        if (anneeLiquidation < generalisation) {
          continue;
        }
        fiabilitePoints.set(code, Math.min(
          fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, Fiabilite.ESTIMEE));
      }
      // Le premier jour validé : 1er octobre 1967, 1er août 1977 à l'Ircantec,
      // 1er avril 1974 pour le salarié agricole.
      let validee = 1.0;
      if (nature !== null && !minier) {
        validee = chomage.partValidee(code, ligne.annee, ligne.affiliation);
        if (validee <= 0) {
          continue;
        }
      }
      finir(code, finDeLaLigne(ligne));
      // Le conjoint et l'aide familial d'avant 1994 : la retraite
      // forfaitaire seule. Voir `sansRetraiteProportionnelle`.
      if (sansRetraiteProportionnelle(moteur.fichesDatees, code, ligne)) {
        forfaitairesSeuls.add(code);
        continue;
      }
      // Au taux contractuel du statut ; le chômage, à celui de l'entreprise
      // dans la limite de l'accord. Voir `Affiliations.tranches`.
      const tranches = moteur.affiliations.tranches(
        regime, ligne.annee, ligne.affiliation, nature !== null);
      // Un seul plafond pour les employeurs du même mois : voir `partDuPlafond`.
      const partage = partDuPlafond(moteur, carriere, code, ligne);
      for (const [tranche, periode] of tranches.entries()) {
        // L'ANNÉE DE CESSATION DUE ENTIÈRE, celle où le régime devient
        // obligatoire : voir `partDeLExercice`.
        const part = partDeLExercice(periode, carriere, ligne, partDeLaLigne, moteur, code);
        // LE REVENU APPELÉ L'ANNÉE SUIVANTE, et celui de l'année du départ,
        // qui ne l'est pas : voir `exerciceDAppel`.
        const appel = exerciceDAppel(periode, carriere, ligne);
        if (part <= 0 || appel === null) {
          continue;
        }
        // LA DISPENSE DE DÉBUT D'EXERCICE : ni cotisation ni points, ou la
        // seule part proportionnelle, plus bas. Voir `dispenseDeDebut`.
        const dispensee = dispenseDeDebut(moteur, periode, carriere, code, ligne);
        // L'EXEMPTION PASSÉ UN ÂGE, de même. Voir `exemptionPasseLAge`.
        if (dispensee === "entiere" || exemptionPasseLAge(periode, carriere, ligne)) {
          continue;
        }
        // LE SEUIL D'AFFILIATION, de même. Voir `sousLeSeuilDAffiliation`.
        if (sousLeSeuilDAffiliation(moteur.macro, moteur.catalogue,
          moteur.affiliations, carriere, code, periode, ligne)) {
          continue;
        }
        // L'INVALIDE QUI TRAVAILLE : l'artisan invalide qui exerce un
        // commerce en 2016 n'achète aucun point du RCI ; ses points
        // d'invalidité le couvrent (D. 635-2, depuis 2013).
        if (periode.invalide_exonere && ligne.cotise
            && (invalidites.get(code)?.has(ligne.annee) ?? false)) {
          continue;
        }
        // L'AFFILIATION À PARTIR D'UN ÂGE, ET LES SERVICES PASSÉS. Voir
        // `partServie`. Ceux d'une année où le régime existait, quand la
        // règle le dit (`age_du_regime`), valent ceux d'une année cotisée,
        // âge compris : le non-cadre d'un secteur généralisé en 1973 (fiche
        // `services_passes_generalisation_1973`).
        const commeCotisee = ageDuRegime && ligne.annee >= regime.creation;
        const affiliee = partServie(moteur, regime, periode, carriere, ligne,
          services.has(code) && !commeCotisee);
        if (affiliee <= 0) {
          continue;
        }
        // BARÈME D'UN AUTRE RÉGIME : une tranche que tous les affiliés ne
        // cotisent pas forme une fiche à part, dont les points restent ceux
        // du régime d'origine. Voir `points_de`.
        const bareme = periode.points_de ?? code;
        if (periode.arrondi_des_points_de_l_annee) {
          arrondis.set(`${code}|${ligne.annee}`, periode.arrondi_des_points_de_l_annee);
        }
        // Les bornes d'assiette et le repère en points sont ANNUELS : une
        // année incomplète ne les atteint qu'à proportion de ses mois, comme
        // le plafond lui-même, et un employeur sur plusieurs, qu'à celle de
        // sa part. Celles d'une cotisation appelée l'année suivante ignorent
        // les mois : `partDeLaCotisationAnnuelle`.
        const annuelle = partDeLaCotisationAnnuelle(
          moteur.catalogue, moteur.affiliations, carriere, code, periode, ligne);
        const passPlein = moteur.macro.plafond_securite_sociale.valeur(appel);
        const pass = passPlein * part;
        let [borneBasse, borneHaute] = periode.bornesAssietteEnEuros(passPlein, appel);
        const partDesBornes = annuelle ?? part * partage;
        if (partDesBornes < 1.0) {
          borneBasse *= partDesBornes;
          borneHaute = borneHaute === null ? null : borneHaute * partDesBornes;
        }
        // Traitement seul, primes seules — celles du RAFP dans la limite de
        // 20 % du traitement, sans la prime soumise à retenue : voir
        // `partDuRevenu`.
        let base = periode.partDuRevenu(
          baseLigne, ligne.part_primes,
          periode.assiette === "primes_uniquement" ? partSoumise(moteur, ligne) : 0.0);
        if (ligne.revenu_retabli > 0 && periode.assiette !== "primes_uniquement") {
          // Une année RÉTABLIE : l'Ircantec valide le traitement de l'année,
          // les primes restent au RAFP.
          base = baseLigne * (1.0 - ligne.part_primes);
        }
        // Commissions de la CAVAMAC, produits de l'office de la CPRN : le
        // facteur reconstitue l'assiette depuis le revenu, avant les bornes.
        if (periode.assiette_facteur_revenu !== null
            && periode.assiette_facteur_revenu !== undefined) {
          base *= periode.assiette_facteur_revenu;
        }
        // L'AVANT-DERNIÈRE ANNÉE et LE DÉBUT D'EXERCICE : voir
        // `assietteDeLExercice`, qui garde le facteur à l'année lue.
        const exercice = assietteDeLExercice(
          moteur.macro, periode, carriere, ligne, base, part, passPlein);
        base = exercice.base;
        const forfaitDeDebut = exercice.forfaitDeDebut;
        // Le marin cotise sur le salaire forfaitaire de sa catégorie : voir
        // `ConstructeurCompte.cotisationAnnuelle`.
        if (periode.assiette_grille) {
          const forfaitGrille = moteur.grilles.forfait(
            periode.assiette_grille, ligne.annee, ligne.revenuAnnualise,
            (a) => salaireMoyenAnnuel(moteur.macro, a),
          );
          if (forfaitGrille !== null) {
            base = forfaitGrille[0] * part;
          }
        }
        // L'assiette minimale du régime de base d'un libéral : 450 SMIC
        // horaires depuis 2023 (D. 642-4), qui ouvrent leurs points ; le
        // minimum de la complémentaire des artisans et des commerçants,
        // jusqu'en 2015, hors du forfait de début : voir acquerir.py.
        if (!forfaitDeDebut) {
          base = Math.max(base, assietteMinimale(moteur, [code], ligne));
        }
        const plafond = borneHaute === null ? base : borneHaute;
        let assiette = Math.max(0.0, Math.min(base, plafond) - borneBasse);
        // L'assiette d'avant tout minimum, que lit la seconde part de la RCO.
        const assietteSansMinimum = assiette;
        const repere = periode.repereAssiette(
          pass, moteur.macro.smicHoraireDuForfait(ligne.annee, periode.smic_du_mois),
        ) * (periode.assiette_repere_smic !== null
          && periode.assiette_repere_smic !== undefined ? part : 1.0);
        if (periode.assiette_forfaitaire) {
          // Assiette FORFAITAIRE : le régime des cultes cotise sur un
          // forfait égal au SMIC mensuel, quel que soit le revenu —
          // inconditionnel, là où assiette_plancher ne relève que les
          // assiettes trop basses.
          assiette = repere;
        } else if (periode.assiette_plancher && assiette < repere) {
          // Assiette minimale : la complémentaire agricole cotise sur
          // 1 820 SMIC même quand le revenu est en dessous.
          assiette = repere;
        }
        if (!periode.assiette_forfaitaire && !dispenseLesComplementaires(
          moteur.macro.paquet, ligne.dispense_assiette_minimale)) {
          // Assiette minimale en plafonds : la CARPIMKO appelle depuis 2026
          // sa cotisation sur un demi-plafond au moins, et les points suivent
          // ce qui est appelé. Le plafond est déjà proratisé sur les mois.
          // Le libéral au RSA en est dispensé (L. 613-11).
          assiette = Math.max(assiette, periode.assietteMinimale(pass));
        }
        // Le collaborateur et l'aide familial cotisent sur un forfait, quel
        // que soit leur revenu : `assietteDuCollaborateur`.
        const forfaitCollaborateur = assietteDuCollaborateur(code, ligne);
        if (forfaitCollaborateur !== null) {
          assiette = forfaitCollaborateur * moteur.macro.smic_horaire.valeur(ligne.annee) * part;
        }
        // LA PART PROPORTIONNELLE DISPENSÉE au début de l'exercice : il ne
        // reste que le forfait, et ses points. Voir `dispenseDeDebut`.
        if (dispensee === "proportionnelle") {
          assiette = 0.0;
        }
        // LES BORNES EN POINTS : sous le minimum, ni cotisation ni points.
        const [minimum, maximum] = bornesDesPoints(
          moteur.valeursPoint, moteur.macro, code, periode, appel);
        if (assiette < minimum) {
          continue;
        }
        assiette = Math.min(assiette, maximum);
        // La cotisation forfaitaire s'ajoute à la proportionnelle, et elle est
        // due quel que soit le revenu — même convention que dans compte.js :
        // au prorata de l'année incomplète (CARCDSF, statuts, article 10 : « la
        // cotisation forfaitaire et la cotisation proportionnelle sont
        // calculées au prorata du nombre réel de trimestres d'affiliation »),
        // sauf là où le régime la veut entière.
        // `forfaitAnnuel`, celui de l'année pleine, reste le dénominateur des
        // points d'ajustement de l'ASV, plus bas, comme avant.
        // Le forfait gradué selon l'ancienneté et remis l'année d'un
        // accouchement (la CNBF) : `forfaitDeLExercice`, comme le compte.
        let forfait = 0.0;
        let forfaitAnnuel = 0.0;
        const forfaitDeLAnnee = forfaitDeLExercice(
          moteur.macro, periode, ligne.annee, carriere, ligne);
        if (forfaitDeLAnnee !== null) {
          forfaitAnnuel = forfaitDeLAnnee;
          forfait = forfaitAnnuel
            * (periode.forfait_entier_l_annee_partielle ? 1.0 : part);
        }
        let cotisation = assiette * periode.taux_cotisation_retraite + forfait;
        // COTISATION PAR CLASSES : la Cipav, avant 2023, appelait le montant
        // du palier où tombait le revenu, et non une fraction d'une assiette.
        // Ce montant achète des points comme n'importe quelle cotisation —
        // « 3 600 € / 47,40 € = 75,9 points », écrit la caisse —, et c'est
        // donc ici, avant la conversion, qu'il se substitue.
        if (periode.cotisation_par_classes) {
          const millesime = moteur.classes.anneeGrille(code, appel);
          const reference = millesime === null
            ? 0.0
            : moteur.macro.plafond_securite_sociale.valeur(millesime);
          // Le revenu de l'année que le texte désigne, et la classe du début
          // d'activité : `revenuRetenu`.
          const [revenuClasse, rang] = moteur.classes.revenuRetenu(
            code, appel, base / partDeLaLigne, carriere, ligne.affiliation);
          const parClasse = reference <= 0 ? null : moteur.classes.cotisation(
            code, appel, revenuClasse, passPlein / reference, rang,
          );
          if (parClasse !== null) {
            cotisation = parClasse[0] * (annuelle ?? part)
              * moteur.classes.majoration(code, appel, carriere, ligne.affiliation);
          }
          // LES POINTS DE LA CLASSE, quand le texte les écrit : la section B
          // des notaires ouvre dix points par rang de classe, quel que soit
          // le prix payé — le coefficient d'âge ou les 115 % du notaire
          // assermenté depuis 2014 ne majorent que la cotisation (fiche
          // `cprn_section_b_classes`). Au prorata des mois de l'année.
          const pointsDeLaClasse = reference <= 0 ? null : moteur.classes.points(
            code, appel, revenuClasse, passPlein / reference, rang,
          );
          if (pointsDeLaClasse !== null) {
            crediter(code, ligne.annee, pointsDeLaClasse * part,
              Boolean(periode.points_abattus_a_l_age));
            fiabilitePoints.set(code, Math.min(
              fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, regime.fiabilite,
              parClasse === null ? Fiabilite.ESTIMEE : parClasse[1],
            ));
            continue;
          }
        }
        if (partsDuForfait.has(code)) {
          // Le forfait, et non le barème : l'assiette que sa part achèterait
          // au taux de la tranche.
          const parts = partsDuForfait.get(code);
          cotisation = tranche < parts.length ? parts[tranche] : 0.0;
          assiette = periode.taux_cotisation_retraite > 0
            ? cotisation / periode.taux_cotisation_retraite : 0.0;
        }
        if (periode.bareme_points === "ravgdt_remises_corrigees") {
          // LES POINTS TABAC, sur les remises et non sur la cotisation :
          // `pointsTabac`. Le revenu saisi tient lieu de remises.
          const tabac = pointsTabac(moteur, ligne.annee, assiette);
          if (tabac !== null) {
            crediter(code, ligne.annee, tabac[0], Boolean(periode.points_abattus_a_l_age));
            fiabilitePoints.set(code, Math.min(
              fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, regime.fiabilite, tabac[1]));
            continue;
          }
        }
        if (periode.bareme_points === "msa_proportionnelle") {
          // BARÈME NOMMÉ : R. 732-71 écrit l'escalier, `pointsMsa` le sert.
          // C'est l'ASSIETTE qui y entre : la cotisation est due sur six
          // cents SMIC horaires au moins et sur un plafond au plus. Celle de
          // l'année, portée à douze mois comme plus bas le revenu cadastral ;
          // les points suivent la part de l'année.
          const [echelleMsa, fiabiliteEchelleMsa] = moteur.conversionsPoints
            .echelle(bareme, ligne.annee, anneeLiquidation);
          crediter(code, ligne.annee,
            pointsMsaRetenus(
              pointsMsa(moteur, periode, ligne.annee, part > 0 ? assiette / part : 0.0),
              anneeLiquidation) * part * echelleMsa,
            Boolean(periode.points_abattus_a_l_age));
          fiabilitePoints.set(code, Math.min(
            fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, regime.fiabilite,
            fiabiliteEchelleMsa,
          ));
          continue;
        }
        // BARÈME NOMMÉ, de 1981 à 1989 : `pointsAuRevenuCadastral`, pour le
        // seul chef d'exploitation, dont il compte les cotisations (« du 1°,
        // b, de l'article 1123 ») ; le conjoint et l'aide familial restent au
        // rendement des leurs, plus bas. Le revenu cadastral est celui de
        // l'exploitation, sans plafond : il se déduit du revenu entier de
        // l'année, porté à douze mois, et les points suivent la part de
        // l'année.
        const cadastral = periode.bareme_points === "msa_revenu_cadastral"
            && ligne.affiliation === "exploitant_agricole"
          ? moteur.fichesDatees.versionAuxDates(FICHE_DES_POINTS_AU_REVENU_CADASTRAL,
            { "revenu.annee": `${ligne.annee}-01-01` })
          : null;
        if (cadastral !== null && cadastral.parametres.existe) {
          const [echelleCadastrale, fiabiliteEchelleCadastrale] = moteur.conversionsPoints
            .echelle(bareme, ligne.annee, anneeLiquidation);
          const revenuCadastral = revenuCadastralDeduit(
            cadastral.parametres, part > 0 ? base / part : 0.0);
          crediter(code, ligne.annee,
            pointsMsaRetenus(pointsAuRevenuCadastral(cadastral.parametres, revenuCadastral),
              anneeLiquidation) * part * echelleCadastrale,
            Boolean(periode.points_abattus_a_l_age));
          fiabilitePoints.set(code, Math.min(
            fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, regime.fiabilite,
            fiabiliteEchelleCadastrale,
          ));
          continue;
        }
        if (periode.points_par_trimestre_valide !== null
            && periode.points_par_trimestre_valide !== undefined) {
          // POINTS PAR TRIMESTRE VALIDÉ, sans égard au montant. Le régime de
          // base des libéraux d'avant 2004 ne servait pas une pension
          // proportionnelle au revenu mais une ALLOCATION : un quinzième de
          // l'AVTS par année cotisée, la même pour tous. La réforme de 2003
          // l'a convertie en points « à raison de cent points par trimestre »
          // (D. 643-1), et c'est cette conversion qui porte le droit
          // d'avant 2004.
          const [echelleTrim, fiabiliteEchelleTrim] = moteur.conversionsPoints
            .echelle(bareme, ligne.annee, anneeLiquidation);
          let trimestres = carriere.trimestresRetenus(ligne) + acheverLesTrimestres(ligne, code);
          if (moisDObligation(periode, ligne.annee) !== null) {
            trimestres = Math.min(trimestres, trimestresCivils(Math.round(part * 12)));
          }
          let points = periode.points_par_trimestre_valide * trimestres;
          // Le plafond de la durée est une règle de liquidation : il se lit
          // sur la ligne de la date d'effet, comme son application plus bas
          // (note de décision 0009, amendement du 22 novembre 2026).
          const plafonnee = periodeDeLiquidation(regime, carriere.dateLiquidation);
          if (plafonnee !== null && plafonnee.trimestres_maximum !== null
              && plafonnee.trimestres_maximum !== undefined) {
            // Le plafond se lit sur toute la durée : on note ici ses lignes
            // (`compter.trimestresSousLeMaximum`).
            if (!trimestresPlafonnables.has(code)) {
              trimestresPlafonnables.set(code, []);
            }
            trimestresPlafonnables.get(code).push(ligne);
          }
          let ajustement = null;
          if (periode.points_ajustement_par_forfait !== null
              && periode.points_ajustement_par_forfait !== undefined
              && forfaitAnnuel > 0) {
            // Les points d'AJUSTEMENT de l'ASV des médecins : 18 fois la
            // cotisation proportionnelle sur le forfait, neuf au plus,
            // 9,5 depuis 2026 (décret n° 2011-1644, art. 3). Ils suivent le revenu, là où
            // les 27 points du forfait ne suivent que la durée. Le rapport
            // est celui des cotisations TOTALES, part de l'assurance maladie
            // comprise (décret n° 2008-1044, art. 4).
            ajustement = periode.points_ajustement_par_forfait
              * periode.ajustementTotal(
                forfaitAnnuel, assiette * periode.taux_cotisation_retraite);
          } else if (periode.points_ajustement_au_plafond !== null
              && periode.points_ajustement_au_plafond !== undefined
              && borneHaute) {
            // Ceux du chirurgien-dentiste : 1,93 au plafond de cinq plafonds,
            // au prorata en deçà (décret n° 2007-458, art. 2).
            ajustement = periode.points_ajustement_au_plafond * assiette / borneHaute;
          }
          if (ajustement !== null) {
            if (periode.points_ajustement_maximum !== null
                && periode.points_ajustement_maximum !== undefined) {
              ajustement = Math.min(ajustement,
                periode.points_ajustement_maximum * part);
            }
            points += ajustement;
          }
          crediter(code, ligne.annee, points * echelleTrim,
            Boolean(periode.points_abattus_a_l_age));
          fiabilitePoints.set(code, Math.min(
            fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, regime.fiabilite,
            fiabiliteEchelleTrim,
          ));
          continue;
        }
        if (periode.points_maximum !== null && periode.points_maximum !== undefined
            && repere > 0) {
          // Barème écrit en POINTS et non en prix d'achat : le régime annonce
          // combien de points ouvre une assiette donnée. Le nombre de points
          // ne dépend alors pas du taux de cotisation, et c'est heureux : ce
          // sont les barèmes qui sont publiés, pas les prix d'achat.
          const [echelleBareme, fiabiliteEchelleBareme] = moteur.conversionsPoints
            .echelle(bareme, ligne.annee, anneeLiquidation);
          // Les points du collaborateur sont ceux que le texte écrit, entiers :
          // 66, 77 et 88 (D. 732-155, II).
          // Les points de la cotisation ANNUELLE au repère : une année
          // incomplète n'en a que la part de ses mois (D. 643-1), à la RCO depuis
          // que ses points sont ceux de la cotisation acquittée ; la classe
          // d'office du RAAP, la part du métier (`partDeLaCotisationAnnuelle`).
          const auProrata = annuelle ?? (periode.points_au_prorata_des_cotisations
            || rcoEnDeuxParts(moteur.fichesDatees, code, ligne) !== null ? part : 1);
          let pointsAnnee = forfaitCollaborateur === null
            ? periode.points_maximum * assiette / repere * auProrata
            : Math.floor(periode.points_maximum * forfaitCollaborateur
              / periode.assiette_repere_smic + 0.5) * part;
          // LA SECONDE PART DE LA RCO du chef d'exploitation, depuis 2026 : les
          // points sont ceux de « la cotisation acquittée », P = C / [(1 820
          // SMIC × T) / N] (D. 732-155, I), et la seconde part en achète donc,
          // au prix de ceux du minimum. Voir `secondePartDeRco`.
          const secondePart = secondePartDeRco(
            moteur.fichesDatees, code, ligne, assietteSansMinimum, pass);
          if (secondePart > 0) {
            pointsAnnee += periode.points_maximum * secondePart
              / (repere * periode.taux_cotisation_retraite) * auProrata;
          }
          crediter(code, ligne.annee, pointsAnnee * echelleBareme,
            Boolean(periode.points_abattus_a_l_age));
          fiabilitePoints.set(code, Math.min(
            fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, regime.fiabilite,
            fiabiliteEchelleBareme,
          ));
          continue;
        }
        // Au-delà du dernier barème publié, le prix que le texte du régime
        // prolonge : la valeur d'achat de l'Agirc-Arrco suit le salaire moyen.
        // Voir acquerir.py.
        const achat = (periode.type_calcul === "points" || periode.type_calcul === "mixte")
          ? moteur.valeursPoint.achatProlonge(bareme, appel, moteur.macro)
          : null;
        if (achat !== null) {
          const [reference, tauxAppel] = achat;
          let fiabiliteAchat = achat[2];
          // La solidarité vaut 4 %, ou 8 % et 12 % à l'Agirc, sans garantie
          // minimale ; l'allocation du FNE, avec la garantie de son taux :
          // voir acquerir.py.
          const tauxSolidarite = nature === "solidarite" || nature === "fne"
            ? chomage.tauxSolidarite(code, ligne.annee, true, debut) : null;
          // Le taux de calcul des points, quand le régime le fixe à part de son
          // taux de cotisation (l'Agirc-Arrco : 6,20 % et 17 %, appelés à 127 %
          // arrondis) : voir acquerir.py. Il peut ne valoir que pour les
          // pensions qui prennent effet avant un jour : le régime des notaires
          // d'Alsace-Moselle, dont le règlement de 2026 sert les points de la
          // cotisation (`taux_calcul_points_jusqu_au`). Ou en avoir valu un
          // autre pour elles : la première tranche des avocats, dont les points
          // d'avant 1986 ont doublé cette année-là (`taux_calcul_points_avant`).
          const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
          const [doublement, tauxAncien] = periode.taux_calcul_points_avant ?? [null, null];
          const tauxCalcul = doublement !== null && effet < doublement ? tauxAncien
            : periode.taux_calcul_points_jusqu_au && effet >= periode.taux_calcul_points_jusqu_au
              ? null : periode.taux_calcul_points ?? null;
          let pointsAnnee;
          if (tauxSolidarite !== null) {
            pointsAnnee = assiette * tauxSolidarite / reference;
          } else if (tauxCalcul !== null) {
            pointsAnnee = assiette * tauxCalcul / reference;
          } else {
            pointsAnnee = cotisation / (tauxAppel * reference);
          }
          const garantie = tauxSolidarite !== null && nature !== "fne" ? null
            : moteur.valeursPoint.garantie(bareme, periode, ligne.annee, part,
              Math.min(ligne.quotite, partage), tauxSolidarite);
          // Une année de CHÔMAGE INDEMNISÉ a sa garantie, comme une année
          // travaillée : l'Agirc valide la période que l'Unédic indemnise au
          // taux minimum « assorti de la GMP (garantie minimale de points)
          // correspondante » (guide réglementaire, titre VII.3.1.6.2). Un
          // arrêt maladie reprend les points de l'année précédente (art. 8),
          // garantie comprise. Voir acquerir.py.
          if (garantie !== null) {
            // Garantie minimale de points de l'Agirc : tout cadre cotisant en
            // acquiert au moins ce que le forfait de l'année achète au taux
            // de son entreprise — 144 points en 1989 à 16 %, 72 au taux
            // minimal de 8 %, 120 de 1999 à 2018 —, même quand sa tranche B
            // est nulle. Le compte notionnel porte ce forfait, et les points
            // se proratisent comme lui, sur la durée de présence et la
            // quotité du temps partiel, ou la part du plafond quand plusieurs
            // employeurs se le partagent et qu'elle est plus petite : « réduite
            // dans les mêmes proportions que le plafond » (guide réglementaire
            // Agirc-Arrco de 2016, V.1.2.3.1).
            const garantis = garantie[0] / (tauxAppel * reference);
            if (garantis > pointsAnnee) {
              pointsAnnee = garantis;
              fiabiliteAchat = Math.min(fiabiliteAchat, garantie[1]);
            }
          }
          // Changement d'unité entre l'achat et le service : les points
          // Arrco d'avant 1999 sont ceux de l'UNIRS, et valent 0,387464 point
          // du régime unifié. Sans cette conversion, cent euros cotisés en
          // 1998 produisaient 30,31 € de pension quand les mêmes cent euros
          // de 1999 n'en produisaient que 11,15.
          const [echelle, fiabiliteEchelle] = moteur.conversionsPoints
            .echelle(bareme, ligne.annee, anneeLiquidation);
          crediter(code, ligne.annee, pointsAnnee * validee * affiliee * echelle,
            Boolean(periode.points_abattus_a_l_age));
          fiabilitePoints.set(code, Math.min(
            fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, fiabiliteAchat,
            fiabiliteEchelle,
          ));
        } else {
          // LES DROITS AU SEUL TAUX DE CALCUL (`droits_au_taux_de_calcul`) :
          // la CAVAMAC, dont la fraction du taux d'appel au-delà de 100 %
          // « n'ouvre pas de droit supplémentaire » (décret n° 92-1372,
          // article 1er) ; son rendement est celui de la part statutaire.
          const generatrice = periode.droits_au_taux_de_calcul
            && periode.taux_calcul_points && periode.taux_cotisation_retraite
            ? periode.taux_calcul_points / periode.taux_cotisation_retraite : 1.0;
          cotisations.push([code, ligne.annee,
            cotisation * generatrice * affiliee
              * moteur.macro.coefficientPrix(appel, anneeLiquidation)]);
        }
      }
    }
  });

  // LES POINTS D'INVALIDITÉ des complémentaires des artisans et des
  // commerçants, et des régimes des libéraux : voir `pointsDInvalidite`.
  for (const [code, annee, points, fiabilite] of pointsDInvalidite(
    moteur, coordination, credits)) {
    crediter(code, annee, points);
    finir(code, new DateMois(annee, 12).rang);
    fiabilitePoints.set(code, Math.min(
      fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE, fiabilite));
  }

  // LES POINTS DU TRIMESTRE D'UN ACCOUCHEMENT, à la CNAVPL, l'année exonérée
  // comprise : voir `pointsDAccouchement`.
  for (const [code, annee, points] of pointsDAccouchement(
    moteur.fichesDatees, carriere, credits)) {
    crediter(code, annee, points);
  }

  // Le relevé lui-même porte les points arrondis : la pension, le relevé et
  // la conversion inverse lisent les mêmes.
  credits.splice(0, credits.length, ...arrondirLesPointsDeLAnnee(credits, arrondis));
  const pointsAcquis = new Map();
  const majorationPoints = new Map();
  const pointsMajores = new Map();
  for (const [code, , points, taux] of credits) {
    pointsAcquis.set(code, (pointsAcquis.get(code) ?? 0.0) + points);
    if (taux !== null) {
      majorationPoints.set(code, (majorationPoints.get(code) ?? 0.0) + points * taux);
      pointsMajores.set(code, (pointsMajores.get(code) ?? 0.0) + points);
    }
  }
  const pointsAbattus = new Map();
  for (const [code, , points] of abattus) {
    pointsAbattus.set(code, (pointsAbattus.get(code) ?? 0.0) + points);
  }
  const cumulCotisations = new Map();
  for (const [code, , montant] of cotisations) {
    cumulCotisations.set(code, (cumulCotisations.get(code) ?? 0.0) + montant);
  }
  // Le régime où une année n'ouvre que la retraite forfaitaire se liquide
  // quand même, sur sa seule durée : `sansRetraiteProportionnelle` ; et celui
  // où la CNAF cotise pour le parent au foyer, sur ce seul salaire.
  for (const code of [...forfaitairesSeuls, ...parentsAuFoyer]) {
    if (!cumulCotisations.has(code)) {
      cumulCotisations.set(code, 0.0);
    }
  }

  const plafonds = [];
  // LE PLAFOND DE LA DURÉE, LEVÉ AVANT UN ÂGE : cent vingt trimestres au plus
  // aux mines, sauf ceux accomplis avant cinquante-cinq ans (article 136 du
  // décret n° 46-2769). Voir le Python.
  for (const [code, lignes] of trimestresPlafonnables) {
    const regime = moteur.catalogue.obtenir(code);
    const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
    const { total, avantAge, retenus } = compter.trimestresSousLeMaximum(
      periode, carriere, lignes);
    if (total <= 0) {
      continue;
    }
    plafonds.push([code, total, avantAge, retenus]);
    if (retenus < total && pointsAcquis.has(code)) {
      const rapport = retenus / total;
      pointsAcquis.set(code, pointsAcquis.get(code) * rapport);
      if (pointsAbattus.has(code)) {
        pointsAbattus.set(code, pointsAbattus.get(code) * rapport);
      }
      if (majorationPoints.has(code)) {
        majorationPoints.set(code, majorationPoints.get(code) * rapport);
        pointsMajores.set(code, pointsMajores.get(code) * rapport);
      }
    }
  }

  // LE MAXIMUM DE POINTS DE LA CARRIÈRE (`points_maximum_de_la_carriere`) : « le
  // nombre total des points pris en considération pour le calcul de la pension de
  // retraite ne peut excéder 120 000 » au RACD (règlement, article 19), 55 000 au
  // RACL (article 20). Le relevé, lui, garde les points acquis.
  for (const [code, points] of pointsAcquis) {
    const maximum = periodeDeLiquidation(
      moteur.catalogue.obtenir(code), carriere.dateLiquidation,
    )?.points_maximum_de_la_carriere ?? Infinity;
    if (points > maximum) {
      pointsAcquis.set(code, maximum);
    }
  }

  // POINTS GRATUITS : la RCO agricole attribue à la liquidation des points
  // pour les années de chef d'exploitation d'avant sa création. Ils entrent au
  // compte de points du régime comme des points acquis, et la cascade les
  // isole plus bas. Voir `pointsGratuits`.
  // Points attribués, et année avant laquelle comptent les années.
  const gratuitsAttribues = new Map();
  if (avecPointsGratuits) {
    for (const [base, attribuants] of moteur.pointsGratuitsParBase) {
      if (!durees.parAnnee.assurance.has(base)) {
        continue;
      }
      for (const code of attribuants) {
        const regime = moteur.catalogue.obtenir(code);
        const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
        if (periode === null || periode.points_gratuits === null
            || periode.points_gratuits === undefined) {
          continue;
        }
        const [gratuits, fiabiliteDuree] = pointsGratuits(
          moteur, periode, carriere, durees.parAnnee.assurance, durees.trimestres,
          ageLiquidation,
        );
        if (gratuits <= 0) {
          continue;
        }
        gratuitsAttribues.set(code, [gratuits, periode.points_gratuits.avant]);
        pointsAcquis.set(code, (pointsAcquis.get(code) ?? 0.0) + gratuits);
        fiabilitePoints.set(code, Math.min(
          fiabilitePoints.get(code) ?? Fiabilite.CERTIFIEE,
          regime.fiabilite,
          fiabiliteDuree === null ? Fiabilite.CERTIFIEE : fiabiliteDuree,
        ));
      }
    }
  }
  return new Droits({
    carriere, points: credits, cotisations, plafonds, gratuits: gratuitsAttribues, abattus,
    finParRegime, fiabilitePoints, pointsAcquis, majorationPoints, pointsMajores,
    cumulCotisations, pointsAbattus,
  });
}
