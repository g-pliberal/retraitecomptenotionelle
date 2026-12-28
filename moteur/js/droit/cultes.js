/**
 * La pension du régime des cultes, en deux fractions (fiche
 * `cultes_fractions_de_pension`) : celle des périodes postérieures au
 * 31 décembre 1997 aux règles du régime général (L. 382-27), celle des
 * périodes antérieures aux règles du 31 décembre 1997 — le maximum de l'année
 * au prorata de la durée, les années d'activité cultuelle d'avant 1979
 * validées gratuitement —, adaptées depuis le 2 novembre 2006 par le décret
 * n° 2006-1325 (art. 2) : décote à taux minoré, surcote et majorations
 * jusqu'au minimum contributif au taux plein.
 */

import { formatFixe } from "../format.js";
import { majorationsDesCultes } from "./minimum.js";

/** L'alignement : les périodes d'avant gardent les règles de 1997. */
export const ALIGNEMENT = 1998;

/**
 * La création du régime : les années d'avant, D. 721-11 du code de 1985 les
 * prend en compte, et la caisse en dit les trimestres « validés à titre
 * gratuit » (sa page « Demander ma retraite de base »).
 */
export const CREATION = 1979;

/** D. 721-7 du code de 1985 : le maximum à cent cinquante trimestres, rien sous huit. */
export const DUREE_DU_MAXIMUM = 150;
export const DUREE_MINIMALE = 8;

/**
 * Le décret n° 2006-1325, puis son V bis : dates d'effet [année, mois]. Le
 * décret, publié le 1er novembre 2006 sans date propre, entre en vigueur le 2 :
 * la première pension qu'il régit prend effet le 1er décembre.
 */
export const DECRET_DE_2006 = [2006, 12];
export const DECRET_DE_2010 = [2010, 2];

/** [année, mois] < [année, mois] */
function avant(date, borne) {
  return date[0] < borne[0] || (date[0] === borne[0] && date[1] < borne[1]);
}

/**
 * Les trimestres de `membres`, fraction par fraction, chaque année plafonnée à
 * ses trimestres civils. `enfants` dit si les trimestres des enfants que le
 * régime porte entrent dans la fraction d'après 1997.
 */
export function durees(releveDurees, membres, enfants) {
  const carriere = releveDurees.carriere;
  const somme = (table, depuis, jusqua) => {
    const sommes = new Map();
    for (const membre of membres) {
      for (const [annee, trimestres] of releveDurees.parAnnee[table].get(membre) ?? []) {
        if ((depuis === null || annee >= depuis) && (jusqua === null || annee < jusqua)) {
          sommes.set(annee, (sommes.get(annee) ?? 0) + trimestres);
        }
      }
    }
    let total = 0;
    for (const [annee, valeur] of sommes) {
      total += Math.min(valeur, carriere.plafondTrimestres(annee));
    }
    return total;
  };
  const horsAnnee = enfants
    ? membres.reduce((total, membre) => total
      + (releveDurees.horsAnnee.assurance.get(membre) ?? 0), 0)
    : 0;
  const avant1979 = somme("assurance", null, CREATION);
  const de1979A1997 = somme("assurance", CREATION, ALIGNEMENT);
  return {
    avant1979,
    de1979A1997,
    cotisesDe1979A1997: somme("cotises", CREATION, ALIGNEMENT),
    depuis1998: somme("assurance", ALIGNEMENT, null) + horsAnnee,
    cotisesDepuis1998: somme("cotises", ALIGNEMENT, null),
    avant1998: avant1979 + de1979A1997,
  };
}

/**
 * La pension des périodes d'avant 1998 — `{ montant, detail, fiabilite }`, et
 * au taux plein ce que la surcote majore, `avantSurcote` —,
 * ou `null` s'il n'y en a pas. Voir `fraction_d_avant_1998` dans cultes.py.
 */
export function fractionDAvant1998(moteur, carriere, duree, proratisation, tauxPlein,
  decote, surcote, trimestresCotises, majorations = true) {
  const trimestres = duree.avant1998;
  if (trimestres < DUREE_MINIMALE) {
    return null;
  }
  const annee = carriere.anneeLiquidation;
  const lu = moteur.maximumDesCultes.valeur(annee, carriere.moisLiquidation);
  if (lu === null) {
    return null;
  }
  const [maximum] = lu;
  let fiabilite = lu[1];
  const dateEffet = [annee, carriere.moisLiquidation];
  if (avant(dateEffet, DECRET_DE_2006)) {
    const retenus = Math.min(trimestres, DUREE_DU_MAXIMUM);
    return {
      montant: maximum * retenus / DUREE_DU_MAXIMUM,
      detail: `avant 1998, maximum ${formatFixe(maximum, 2, true)} € `
        + `× ${retenus}/${DUREE_DU_MAXIMUM}`,
      fiabilite,
    };
  }
  const retenus = Math.min(trimestres, proratisation);
  const base = maximum * retenus / proratisation;
  let detail = `avant 1998, maximum ${formatFixe(maximum, 2, true)} € × ${retenus}/${proratisation}`;
  if (!tauxPlein) {
    if (decote < 1.0) {
      detail += ` × décote ${formatFixe(decote, 4)}`;
    }
    return { montant: base * decote, detail, fiabilite };
  }
  let montant = base * surcote;
  if (surcote > 1.0) {
    detail += ` × surcote ${formatFixe(surcote, 4)}`;
  }
  if (!majorations) {
    return { montant, detail, fiabilite, avantSurcote: base };
  }
  // Les deux majorations vers le minimum contributif, que la règle calcule sur les valeurs du
  // 1er janvier de l'année jusqu'au décret de 2010, de la date d'effet depuis.
  const mois = avant(dateEffet, DECRET_DE_2010) ? 1 : carriere.moisLiquidation;
  const [minimum, majore, , fiabiliteMinimum] = moteur.minimumContributif.valeurs(annee, mois);
  const [forfait, fiabiliteForfait] = moteur.maximumDesCultes.valeur(annee, mois) ?? lu;
  const { cotisee, anterieure } = majorationsDesCultes({
    date: dateEffet, naissance: carriere.annee_naissance, tauxPlein, forfait,
    cotisesDuSeuil: trimestresCotises, maximum: proratisation, avant1979: duree.avant1979,
    cotises1979A1997: duree.cotisesDe1979A1997, montants: [minimum, majore] });
  if (cotisee.montant > 0) {
    const part = cotisee.part < 100 ? `, ${cotisee.part}% de l'écart` : "";
    detail += ` + ${formatFixe(cotisee.montant, 2, true)} € pour ${cotisee.trimestres} `
      + `trimestres cotisés de 1979 à 1997 (minimum contributif${
        cotisee.majoree ? " majoré" : ""}${part})`;
  }
  if (anterieure.montant > 0) {
    detail += ` + ${formatFixe(anterieure.montant, 2, true)} € pour ${anterieure.trimestres} `
      + "trimestres d'avant 1979 (minimum contributif)";
  }
  if (cotisee.montant + anterieure.montant > 0) {
    montant += cotisee.montant + anterieure.montant;
    fiabilite = Math.min(fiabilite, fiabiliteMinimum, fiabiliteForfait);
  }
  return { montant, detail, fiabilite, avantSurcote: base };
}
