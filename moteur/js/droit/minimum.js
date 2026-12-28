/**
 * Le minimum contributif et ce qui le borne : la règle est écrite en Catala, article par
 * article, dans `catala/minimum_contributif/src/`, et compilée dans `minimum-compile.js`. Ce
 * module ne fait que l'appeler : il donne un nom à ce que la règle compilée reçoit et rend en
 * tableaux de nombres, les montants en centimes. Aucune règle de droit ne s'écrit ici.
 *
 * Les montants sont en euros, `date` est `[année, mois]`, le premier jour du mois, et
 * `montants` est `[non majoré, majoré]`, par an, à cette date.
 */

import regle from "./minimum-compile.js";

const enCentimes = (euros) => Math.round(euros * 100);
const enEuros = (centimes) => centimes / 100;
const oui = (condition) => (condition ? 1 : 0);

/**
 * Le minimum d'une pension prenant effet depuis le 1er avril 1983, sur les durées du régime et
 * celles de tous les régimes : ce qu'il ajoute à la pension, `complement`, et si la majoration
 * des périodes cotisées y entre. `cotisesDuSeuil` et `avpfDuSeuil` se comptent à quatre
 * trimestres par an au plus, tous régimes confondus (D. 351-2-2) ; `pension` est sans la
 * surcote ni la majoration pour handicap.
 */
export function minimumContributif({ date, dureeRegime, dureeTousRegimes, cotiseeRegime,
  cotiseeTousRegimes, avpfDuRegime = 0, cotisesDuSeuil, avpfDuSeuil = 0, requis, maximum,
  pension, surcote = 0.0, handicap = 0.0, montants }) {
  const [majoree, du, complement] = regle.minimum([...date, 1, 1, dureeRegime,
    dureeTousRegimes, cotiseeRegime, cotiseeTousRegimes, avpfDuRegime, cotisesDuSeuil,
    avpfDuSeuil, 0, requis, maximum, enCentimes(pension), enCentimes(surcote),
    enCentimes(handicap), ...montants.map(enCentimes)]);
  return { majoree: majoree === 1, du: enEuros(du), complement: enEuros(complement) };
}

/** Les régimes que la pension minimum d'avant le 1er avril 1983 distingue. */
export const AVANT_1983 = Object.freeze({ regime_general: 0, msa_salaries: 1, cancava: 2,
  organic: 2 });

/**
 * Ce que la pension minimum d'avant le 1er avril 1983 ajoute à la pension d'un `regime`, au
 * montant de l'allocation aux vieux travailleurs salariés, `entier`.
 */
export function complementAvant1983({ date, regime, trimestres, exInvalide, entier, pension }) {
  return enEuros(regle.avant1983([...date, 1, AVANT_1983[regime], 1, trimestres,
    oui(exInvalide), enCentimes(entier), enCentimes(pension)])[1]);
}

/**
 * Ce qu'il reste d'un `complement` à l'artisan ou au commerçant qui a des périodes d'avant
 * 1973, `avant1973`, à côté des siennes, `depuis1973` : chacune `{duree, cotisee, pension}`.
 */
export function complementAvecAvant1973({ date, avant1973, depuis1973, maximum, montants,
  majoree, complement }) {
  return enEuros(regle.avant1973([...date, 1, avant1973.duree, depuis1973.duree,
    avant1973.cotisee, depuis1973.cotisee, maximum, ...montants.map(enCentimes), oui(majoree),
    enCentimes(avant1973.pension), enCentimes(depuis1973.pension),
    enCentimes(complement)])[1]);
}

/**
 * Le minimum d'une pension proratisée avec des périodes à l'étranger, `dureeTotale` et
 * `cotiseeTotale` comptant toute la carrière. Le total se ramène à la durée maximale : aucun
 * accord lu n'y échappe (`accords_internationaux.yaml`, `prorata`).
 */
export function minimumProratise({ date, dureeRegime, cotiseeRegime, dureeTotale,
  cotiseeTotale, avpfDuRegime = 0, avpfDuSeuil = 0, requis, maximum, montants }) {
  const [majoree, du] = regle.proratise([...date, 1, dureeRegime, cotiseeRegime, dureeTotale,
    cotiseeTotale, avpfDuRegime, avpfDuSeuil, 0, requis, maximum, 1,
    ...montants.map(enCentimes)]);
  return { majoree: majoree === 1, du: enEuros(du) };
}

/**
 * Les majorations de la fraction d'avant 1998 de la pension des cultes : `cotisee`, celle des
 * trimestres cotisés de 1979 à 1997, vers le minimum majoré ou non, `majoree`, pour la part de
 * l'écart que sa génération a, `part`, en centièmes ; `anterieure`, celle d'avant 1979.
 */
export function majorationsDesCultes({ date, naissance, tauxPlein, cotisesDuSeuil, maximum,
  avant1979, cotises1979A1997, forfait, montants }) {
  const [cotisee, de1979A1997, majoree, part, anterieure, davant1979] = regle.cultes([...date, 1, naissance, oui(tauxPlein), cotisesDuSeuil, maximum,
    avant1979, cotises1979A1997, enCentimes(forfait), ...montants.map(enCentimes)]);
  return { cotisee: { montant: enEuros(cotisee), trimestres: de1979A1997,
    majoree: majoree === 1, part },
  anterieure: { montant: enEuros(anterieure), trimestres: davant1979 } };
}

/**
 * Les trimestres que garde chaque régime spécial dans une pension de coordination, `[validés,
 * cotisés]`, de `regimes`, au même format, à côté de ceux du régime général.
 */
export function dureesDesParts(auRegimeGeneral, maximum, regimes) {
  const rendues = regle.parts([auRegimeGeneral, maximum, ...regimes.flat()]);
  return regimes.map((_, rang) => rendues.slice(2 * rang, 2 * rang + 2));
}

/**
 * La limite du cumul des minimums de plusieurs régimes, de décembre 1984 à 2003. `pensions`,
 * dans l'ordre des affiliations : `{indice, duree, calculee, complement, entier}`, `entier`
 * étant le minimum de leur régime pour une carrière entière ; celles qu'un départ précédent
 * sert déjà au minimum y sont à leur montant, `servie`. Rend, par son indice, le complément de
 * chaque pension que la limite réduit, et d'elle seule.
 */
export function limiterLeCumul(date, pensions) {
  const rangees = pensions.map((pension, rang) => ({ ...pension, rang }));
  const nouvelles = rangees.filter(({ servie }) => !servie);
  const cases = ({ duree, rang, calculee, complement, entier }) => [duree, rang,
    enCentimes(calculee), enCentimes(entier), enCentimes(calculee + complement)];
  const servies = nouvelles.length === 0 ? [] : regle.cumul([...date, 1, nouvelles.length,
    ...nouvelles.flatMap(cases), ...rangees.filter(({ servie }) => servie).flatMap(cases)]);
  return new Map(nouvelles.flatMap((pension, rang) => {
    const laisse = servies[rang] - enCentimes(pension.calculee);
    return servies[rang] < enCentimes(pension.calculee + pension.complement)
      ? [[pension.indice, enEuros(laisse)]] : [];
  }));
}

/**
 * Ce qu'il reste d'un minimum quand toutes les pensions passent le plafond de L. 173-2 de
 * `depassement` : `autres` sont les minimums des autres régimes, `tauxEnfants` la majoration
 * pour enfants que le minimum porte.
 */
export function reduitAuPlafond(complement, autres, depassement, tauxEnfants) {
  return enEuros(regle.reduit([enCentimes(complement), enCentimes(autres),
    enCentimes(depassement), tauxEnfants])[0]);
}

/**
 * Le minimum révisé quand d'autres pensions, `nouvelles`, s'ajoutent à celles que comptait le
 * plafond, dont `libre` restait pour lui (R. 173-8) ; `coefficient` mène ce reste à ce jour.
 */
export function minimumRevise({ complement, tauxEnfants, nouvelles, libre, coefficient }) {
  const revise = enEuros(regle.revision([enCentimes(complement), tauxEnfants, enCentimes(nouvelles),
    enCentimes(libre), coefficient])[0]);
  return enCentimes(complement) === enCentimes(revise) ? complement : revise;
}
