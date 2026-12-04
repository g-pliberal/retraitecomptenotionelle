/**
 * Les prestations temporaires du scénario 1 : servies à partir d'une date,
 * pendant une durée bornée, à côté de la pension viagère et hors d'elle.
 *
 * Le moteur ne servait que des pensions viagères. Certaines prestations ne le
 * sont pas : l'allocation temporaire complémentaire des ingénieurs du contrôle
 * de la navigation aérienne (loi n° 89-1007, article 6-1), huit puis treize
 * ans après la radiation ; l'avantage temporaire de retraite des maîtres du
 * privé (RETREP), jusqu'au taux plein. Chacune se calcule dans sa fonction, et
 * `servir` les rassemble dans `prestations_temporaires`, une entrée par
 * prestation :
 *
 *   { code, regime, version, debut, fin, mois, paliers, annuites, total, detail }
 *
 * `debut` est le premier mois servi, `fin` le premier qui ne l'est plus
 * (`DateMois`) ; `paliers`, les mois de même mensualité,
 * `{ du, au, taux, base, mensualite }`, `au` compris ; `annuites`, ce que
 * chaque année civile reçoit, `[annee, montant]` ; `total`, leur somme. LES
 * MONTANTS SONT EN EUROS COURANTS de chaque mois servi : une prestation qui suit
 * une indemnité d'activité se lit au mois de perception, non au départ.
 * `pension_annuelle` ne les compte pas.
 *
 * Une prestation de plus s'ajoute à `PRESTATIONS` : une fonction
 * `(moteur, carriere, sortie) => entrée ou null`, `sortie` étant le résultat
 * du scénario 1 déjà calculé.
 */

import * as coordonner from "./coordonner.js";
import * as limiteAge from "./limite_age.js";
import * as retrep from "./retrep.js";

/** La fiche de l'allocation, lue à la date de radiation. */
export const FICHE_ALLOCATION_ICNA = "atc_icna_allocation";
/** L'indemnité d'un premier contrôleur, lue au mois de perception. */
export const FICHE_ISQ = "indemnite_speciale_qualification_icna";

const ICNA = "icna";
const REGIME_ICNA = "atc_icna";
const PENSION_CIVILE = "fonction_publique_etat";
/** Un franc vaut 1/6,55957 euro (règlement (CE) n° 2866/98 du Conseil). */
const FRANCS_PAR_EURO = 6.55957;

/**
 * Au centime, le demi-centime montant : sur la valeur décimale du produit, que
 * l'écriture binaire peut placer d'un rien sous la moitié (75 % × 721,34 € =
 * 541,005 €, servis 541,01 €).
 */
const auCentime = (montant) => Math.round(Number((montant * 100).toPrecision(12))) / 100;
const jour = (date) => `${date.annee}-${String(date.mois).padStart(2, "0")}-01`;

/** Les dates qui décident d'une fiche, toutes à ce jour. */
function aux(dates, jourDit) {
  return Object.fromEntries(dates.map((nom) => [nom, jourDit]));
}

/**
 * La radiation des cadres d'un ICNA : la date à laquelle sa limite d'âge le
 * radie, quand elle vient avant le départ déclaré, ou ce départ ; et si la
 * limite l'a forcée.
 */
function radiationDe(moteur, carriere) {
  const radiee = limiteAge.radiation(moteur, carriere);
  const depart = carriere.dateLiquidation;
  if (radiee !== null && radiee.forcee && radiee.date.rang <= depart.rang) {
    return { date: radiee.date, limite: true };
  }
  return { date: depart, limite: false };
}

/**
 * L'ingénieur est-il dans le corps à sa radiation : ses dernières années de
 * services de la pension civile sont servies comme ICNA, jusqu'à l'année de
 * la radiation. Qui a quitté la fonction publique avant n'est pas radié du
 * corps.
 */
function icnaALaRadiation(moteur, carriere, borne) {
  const publics = moteur.affiliations.codes.filter(
    (code) => coordonner.regimesRoutes(moteur, [code]).has(PENSION_CIVILE));
  const publiques = carriere.bornesDeService(publics, borne);
  const dansLeCorps = carriere.bornesDeService([ICNA], borne);
  return publiques !== null && dansLeCorps !== null && dansLeCorps[1] >= publiques[1]
    && dansLeCorps[1] >= borne;
}

/** Le montant mensuel de l'indemnité d'un premier contrôleur ce mois-là, en euros. */
function indemniteDuMois(moteur, mois) {
  const version = moteur.fichesDatees.versionAuxDates(FICHE_ISQ, { "pension.echeance": jour(mois) });
  if (version === null) {
    return null;
  }
  const { montant_mensuel: montant, devise } = version.parametres;
  if (montant === null || montant === undefined) {
    return null;
  }
  return devise === "FRF" ? montant / FRANCS_PAR_EURO : montant;
}

/** Le taux du `rang`-ième mois servi, perçu au mois `mois` ; null hors des lignes. */
function tauxDuMois(lignes, rang, mois) {
  const jourDit = jour(mois);
  const ligne = lignes.find((l) => {
    if (rang < l.du_mois || rang >= l.au_mois) {
      return false;
    }
    const [debut, fin] = l.perception ?? [null, null];
    return (debut === null || jourDit >= debut) && (fin === null || jourDit < fin);
  });
  return ligne === undefined ? null : ligne.taux;
}

/**
 * L'allocation temporaire complémentaire de l'ICNA (fiche
 * `atc_icna_allocation`) : la version se choisit à la date de radiation, la
 * ligne de taux et l'indemnité au mois de perception. Présumés : la radiation
 * sur demande ou par limite d'âge (l'invalidité n'est pas saisie),
 * l'indemnité perçue à la radiation, aucune activité après elle ; la
 * titularisation au 1er janvier de la première année servie dans le corps
 * (la saisie ne dit ni l'école ni le stage) ; hors de la pratique de la DGAC
 * (d'octobre 2011 à 2016), la condition d'âge seule, la pension civile
 * fût-elle encore fermée, comme la loi l'écrit.
 */
export function allocationIcna(moteur, carriere, sortie) {
  const fiche = moteur.fichesDatees.fiches()[FICHE_ALLOCATION_ICNA] ?? null;
  if (fiche === null || carriere.age_liquidation === null
    || carriere.age_liquidation === undefined) {
    return null;
  }
  const { date: radiation, limite } = radiationDe(moteur, carriere);
  const borne = radiation.annee - (radiation.mois === 1 ? 1 : 0);
  if (!icnaALaRadiation(moteur, carriere, borne)) {
    return null;
  }
  const version = moteur.fichesDatees.versionAuxDates(
    FICHE_ALLOCATION_ICNA, aux(fiche.dates_qui_decident, jour(radiation)));
  if (version === null || !version.parametres.duree_mois) {
    return null;
  }
  const p = version.parametres;
  // Sur sa demande, l'âge : le cinquantième anniversaire, le cinquante-deuxième
  // depuis 2017 ; et, de la pratique de la DGAC, l'âge d'ouverture du droit à
  // pension (instruction de 2011, note de 2014).
  if (!limite) {
    if (radiation.rang < carriere.dateDeLAge(p.age_minimum).rang) {
      return null;
    }
    const ouverture = sortie.age_ouverture_opposable;
    if (p.age_d_ouverture_depuis && jour(radiation) >= p.age_d_ouverture_depuis
      && ouverture !== null && ouverture !== undefined
      && radiation.rang < carriere.dateDeLAge(ouverture).rang) {
      return null;
    }
  }
  // Les années de services effectifs dans le corps, pour qui y est titularisé
  // depuis 2007, puis depuis 2017.
  const bornesDuCorps = carriere.bornesDeService([ICNA], borne);
  const titularisation = `${bornesDuCorps[0]}-01-01`;
  const requises = (p.services_requis ?? [])
    .filter((regle) => titularisation >= regle.titularises_depuis)
    .reduce((plus, regle) => Math.max(plus, regle.annees), 0);
  if (carriere.dureeDeService([ICNA], borne) + 1e-9 < requises) {
    return null;
  }
  const lignes = p.percoit_l_isq ?? p.paliers ?? [];
  const paliers = [];
  const annuites = new Map();
  let total = 0.0;
  for (let rang = 0; rang < p.duree_mois; rang += 1) {
    const mois = radiation.plusMois(rang);
    const taux = tauxDuMois(lignes, rang, mois);
    const base = indemniteDuMois(moteur, mois);
    if (taux === null || base === null) {
      continue;
    }
    const mensualite = auCentime(taux * base);
    total += mensualite;
    annuites.set(mois.annee, (annuites.get(mois.annee) ?? 0.0) + mensualite);
    const dernier = paliers.at(-1);
    if (dernier && dernier.taux === taux && dernier.mensualite === mensualite
      && dernier.au.rang + 1 === mois.rang) {
      dernier.au = mois;
    } else {
      paliers.push({ du: mois, au: mois, taux, base, mensualite });
    }
  }
  const fin = radiation.plusMois(p.duree_mois);
  return {
    code: FICHE_ALLOCATION_ICNA,
    regime: REGIME_ICNA,
    version: version.id,
    debut: radiation,
    fin,
    mois: p.duree_mois,
    paliers,
    annuites: [...annuites.entries()].map(([annee, montant]) => [annee, auCentime(montant)]),
    total: auCentime(total),
    detail: `allocation temporaire complémentaire, ${p.duree_mois / 12} ans du 1er ${radiation}`
      + ` au 1er ${fin}, sur l'indemnité d'un premier contrôleur`
      + ` (version ${version.id})`,
  };
}

/** Les prestations temporaires que le scénario 1 sait servir. */
export const PRESTATIONS = [allocationIcna, retrep.prestation];

/** Les prestations temporaires de cette carrière, dans l'ordre de `PRESTATIONS`. */
export function servir(moteur, carriere, sortie) {
  return PRESTATIONS.map((prestation) => prestation(moteur, carriere, sortie))
    .filter((entree) => entree !== null);
}

/**
 * Une entrée telle que le simulateur la donne : chaque date en
 * `{ annee, mois }`, chaque annuité en `{ annee, montant }`, que la table des
 * types du résultat sait lire champ par champ.
 */
export function donnees(entree) {
  const date = (d) => ({ annee: d.annee, mois: d.mois });
  return {
    code: entree.code, regime: entree.regime, version: entree.version,
    debut: date(entree.debut), fin: date(entree.fin), mois: entree.mois,
    paliers: entree.paliers.map((pal) => ({ du: date(pal.du), au: date(pal.au),
      taux: pal.taux, base: pal.base, mensualite: pal.mensualite })),
    annuites: entree.annuites.map(([annee, montant]) => ({ annee, montant })),
    total: entree.total, detail: entree.detail,
  };
}
