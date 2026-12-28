/**
 * La limite du cumul des minimums de plusieurs régimes, du 1er décembre 1984 au
 * 31 décembre 2003 : qui a plusieurs pensions portées au minimum « ne peut
 * percevoir, du fait du cumul de telles pensions, une somme supérieure au montant
 * de la pension minimale la plus élevée susceptible d'être servie dans le régime le
 * plus favorable » (L. 173-2, LEGIARTI000006740908 ; R. 173-6 à R. 173-14, nés du
 * décret n° 84-995 du 5 novembre 1984).
 *
 * Les attendus des dix premiers essais sont les exemples de la circulaire
 * ministérielle n° 84/22 du 5 décembre 1984, en francs par mois au 1er juillet
 * 1984 ; les autres sont posés à la main, au-dessus de chacun.
 *
 *     node --test tests/js/cumul-des-minimums.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { limiterLeCumul } from "../../moteur/js/droit/minimum.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const macro = new DonneesMacro(paquet);
const moteur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT }).scenarioActuel;

// La caisse tronque au centime le minimum et sa majoration, chacun de son côté : deux centimes.
const proche = (valeur, attendu, message, tolerance = 0.02) =>
  assert.ok(Math.abs(valeur - attendu) <= tolerance + 1e-9,
    `${message} : ${valeur} au lieu de ${attendu}`);

/** Le minimum entier du régime général et des alignés, et celui des fonctionnaires. */
const GENERAL = 2288.87;
const FONCTIONNAIRES = 4009.16;

/**
 * Les exemples publiés : les pensions du même jour, `[minimum entier du régime,
 * années, pension calculée, pension portée au minimum]`, dans l'ordre des
 * affiliations ; celles que des départs d'avant servent déjà au minimum, `[minimum
 * entier, années, montant]` ; ce que chaque régime sert.
 */
const EXEMPLES = {
  "§ 211, 1er cas, sous la limite": [
    [[GENERAL, 15, 785, 915.54], [GENERAL, 20, 1040, 1220.73]], [], [915.54, 1220.73]],
  "§ 211, 2e cas, la limite atteinte par le seul régime agricole": [
    [[GENERAL, 35, 1832, 2136.27], [GENERAL, 40, 2080, 2288.87]], [], [1832, 2288.87]],
  "§ 211, 3e cas, la pension calculée ne se réduit pas": [
    [[GENERAL, 35, 1769, 2136.27], [GENERAL, 5, 261, 305.18]], [], [2136.27, 261]],
  "§ 211, 4e cas, un complément différentiel": [
    [[GENERAL, 20, 1040, 1220.73], [GENERAL, 18, 832, 1098.65]], [], [1220.73, 1068.14]],
  // La circulaire imprime 472,72 F pour les artisans, et pose 1 068,14 × 8 / 18, qui
  // fait 474,73.
  "§ 211, 5e exemple, trois régimes": [
    [[GENERAL, 20, 1040, 1220.73], [GENERAL, 10, 462, 610.36], [GENERAL, 8, 370, 488.29]], [],
    [1220.73, 593.41, 474.73]],
  "§ 212, 1er cas, vingt ans de fonction publique": [
    [[GENERAL, 10, 520, 610.36], [FONCTIONNAIRES, 20, 3175, 3207.32]], [], [610.36, 3207.32]],
  "§ 212, 2e cas, vingt-quatre ans de fonction publique": [
    [[GENERAL, 10, 520, 610.36], [FONCTIONNAIRES, 24, 3810, 3848.79]], [], [520, 3848.79]],
  "§ 222, 1er cas, après une pension entière de la SNCF": [
    [[GENERAL, 10, 520, 610.36], [GENERAL, 3, 165, 183.10]],
    [[FONCTIONNAIRES, 25, 4009.16]], [520, 165]],
  "§ 222, 2e cas, après quinze ans de CNRACL": [
    [[GENERAL, 15, 780, 915.54], [GENERAL, 10, 520, 610.36]],
    [[FONCTIONNAIRES, 15, 2405.49]], [915.54, 610.36]],
  "§ 222, 3e cas, après quinze ans de RATP": [
    [[GENERAL, 15, 780, 915.54], [GENERAL, 12, 625, 732.43]],
    [[FONCTIONNAIRES, 15, 2405.49]], [890.92, 712.74]],
};

/**
 * Le même tableau, posé à la main sur les montants de la circulaire, pour les départs
 * qu'elle ne chiffre pas : « Dans le cas où plusieurs liquidations ultérieures ont la même
 * date d'effet, les dispositions des articles R. 173-11 et R. 173-12 sont applicables »
 * (R. 173-14), et le premier régime se cherche parmi toutes les pensions, servies comprises.
 */
const APRES_UNE_PENSION = {
  // La fonction publique est la plus favorable : elle « est portée au minimum garanti par ce
  // régime » (R. 173-12), et il reste 4 009,16 − 610,36 − 3 207,32 aux salariés agricoles.
  "le plus favorable, parti le second, sert son minimum": [
    [[FONCTIONNAIRES, 20, 3000, 3207.32], [GENERAL, 5, 150, 305.18]],
    [[GENERAL, 10, 610.36]], [3207.32, 191.48]],
  // R. 173-11, 1° : « le régime auquel l'intéressé a été affilié le plus longtemps » ; il
  // reste 2 288,87 − 305,18 − 1 220,73 à l'autre.
  "à règles identiques, la plus longue durée sert son minimum": [
    [[GENERAL, 20, 1040, 1220.73], [GENERAL, 18, 700, 1098.65]],
    [[GENERAL, 5, 305.18]], [1220.73, 762.96]],
  // La plus longue durée est servie depuis le premier départ : 2 288,87 − 1 220,73 se
  // partagent, douze ans et huit ans.
  "la plus longue durée est déjà servie, les autres se partagent le reste": [
    [[GENERAL, 12, 500, 732.43], [GENERAL, 8, 300, 488.29]],
    [[GENERAL, 20, 1220.73]], [640.88, 427.26]],
  // R. 173-14, 1re phrase : le complément reste « dans les limites du montant le plus
  // favorable », 4 009,16 − 1 831,10.
  "le plus favorable, parti seul, complète jusqu'à la limite": [
    [[FONCTIONNAIRES, 20, 1500, 3207.32]], [[GENERAL, 30, 1831.10]], [2178.06]],
  "le plus favorable ne la passe pas non plus à plusieurs": [
    [[FONCTIONNAIRES, 20, 1500, 3207.32], [GENERAL, 5, 150, 305.18]],
    [[GENERAL, 30, 1831.10]], [2178.06, 150]],
};

for (const [source, exemples] of [["circulaire n° 84/22", EXEMPLES],
  ["après une première pension", APRES_UNE_PENSION]]) {
  for (const [nom, [pensions, servies, attendues]] of Object.entries(exemples)) {
    test(`${source}, ${nom}`, () => {
      const dujour = pensions.map(([entier, duree, calculee, portee], indice) => (
        { indice, duree, calculee, complement: portee - calculee, entier }));
      const limites = limiterLeCumul([1984, 12], [...servies.map(([entier, duree, montant]) => (
        { servie: true, duree, calculee: montant, complement: 0, entier })), ...dujour]);
      dujour.forEach(({ indice, calculee, complement }) => proche(
        calculee + (limites.get(indice) ?? complement), attendues[indice],
        `pension ${indice + 1}`));
    });
  }
}

test("à durée égale, le dernier régime sert son minimum entier (R. 173-11, 1°)", () => {
  // Vingt ans dans chacun : 1 220,73 F au second, 2 288,87 − 1 220,73 au premier.
  const dujour = [0, 1].map((indice) => (
    { indice, duree: 20, calculee: 1000, complement: 220.73, entier: GENERAL }));
  const limites = limiterLeCumul([1984, 12], dujour);
  assert.equal(limites.has(1), false);
  proche(1000 + limites.get(0), 1068.14, "le premier régime");
});

test("à durée égale, une pension déjà servie passe première si son régime est le dernier", () => {
  // Vingt ans dans un régime qui sert déjà 1 220,73 F, vingt dans un autre, huit dans un
  // troisième, partis ensemble : il reste 2 288,87 − 1 220,73. L'autre les prend s'il est le
  // dernier des deux ; sinon le troisième en a huit vingt-huitièmes, et l'autre, dont la part
  // ferait 762,96 F, garde sa pension calculée.
  const servie = { servie: true, duree: 20, calculee: 1220.73, complement: 0, entier: GENERAL };
  const autre = { indice: 0, duree: 20, calculee: 1000, complement: 220.73, entier: GENERAL };
  const court = { indice: 1, duree: 8, calculee: 300, complement: 188.29, entier: GENERAL };
  for (const [ordre, attendues] of [
    [[servie, autre, court], [1068.14, 300]],
    [[autre, servie, court], [1000, 305.18]],
  ]) {
    const limites = limiterLeCumul([1984, 12], ordre);
    [autre, court].forEach(({ indice, calculee }) => proche(
      calculee + limites.get(indice), attendues[indice], `pension ${indice + 1}`));
  }
});

// -- des carrières entières -------------------------------------------------------

/** Les minimums entiers de juillet 2002, en euros par an : celui du régime général, et le
 * traitement de l'indice majoré 216 dans la fonction publique, « 5 212,84 Euros à compter du
 * 1er mars 2002 » pour cent points (décret n° 85-1148, article 3, LEGIARTI000006454453). */
const GENERAL_2002 = 6307.62;
const FONCTIONNAIRES_2002 = 216 * 52.1284;

/**
 * Les pensions d'une personne née un 1er juillet, sauf mention, et partie à soixante-cinq ans,
 * par régime, et ce que les minimums y ajoutent. `metiers` : `[affiliation, âge de début,
 * salaire en parts du salaire moyen]`.
 */
function partir(naissance, metiers, options = {}) {
  const resultat = moteur.calculer(Carriere.depuisParcours({
    annee_naissance: naissance, mois_naissance: 7, jour_naissance: 1, sexe: "H",
    age_liquidation: 65, macro, ...options,
    metiers: metiers.map(([affiliation, age_debut, niveau_salaire]) => (
      { affiliation, age_debut, niveau_salaire })),
  }));
  return {
    ...Object.fromEntries(resultat.pensions_par_regime.map(({ regime, montant }) => (
      [regime, montant]))),
    minimums: Object.fromEntries(resultat.avantages_appliques.map(({ code, montant }) => (
      [code, montant]))),
    details: Object.fromEntries(resultat.pensions_par_regime.map(({ regime, detail }) => (
      [regime, detail]))),
  };
}

const PRIVE = "salarie_prive_non_cadre";
const AGRICOLE = "salarie_agricole";
const ETAT = "fonctionnaire_etat";

test("vingt-deux ans à l'État : le régime général complète jusqu'à la limite", () => {
  // Le minimum garanti fait 4 % de l'entier par année, 88 % ; le minimum contributif, 51 / 150
  // de 6 307,62 €, 2 144,59 €. Les deux passent la limite : il en reste 12 % de l'entier.
  const servies = partir(1937, [[PRIVE, 31, 0.25], [ETAT, 43, 0.45]]);
  proche(servies.fonction_publique_etat, 0.88 * FONCTIONNAIRES_2002, "l'État");
  proche(servies.regime_general, 0.12 * FONCTIONNAIRES_2002, "le régime général");
  assert.match(servies.details.regime_general, /limite du cumul des minimums/);
});

test("vingt-cinq ans et plus à la CNRACL : elle prend toute la limite", () => {
  const servies = partir(1939, [[PRIVE, 20.5, 0.35],
    ["fonctionnaire_territorial_hospitalier", 35, 0.45]], { age_liquidation: 62 + 1 / 12 });
  // En août 2001, « 33 754 F à compter du 1er mai 2001 » (LEGIARTI000006454450).
  proche(servies.cnracl, 216 * 337.54 / 6.55957, "la CNRACL");
  assert.equal(servies.minimums.minimum_contributif, undefined);
  assert.match(servies.details.regime_general, /limite du cumul des minimums/);
});

test("le reste se partage entre deux régimes au prorata de leurs durées", () => {
  // Vingt ans à l'État, 80 % de l'entier ; 43 trimestres au régime général et 41 aux salariés
  // agricoles se partagent les 20 % qui restent.
  const servies = partir(1937, [[PRIVE, 25, 0.25], [AGRICOLE, 35, 0.25], [ETAT, 45, 0.45]]);
  proche(servies.regime_general, 0.20 * FONCTIONNAIRES_2002 * 43 / 84, "le régime général");
  proche(servies.msa_salaries, 0.20 * FONCTIONNAIRES_2002 * 41 / 84, "les salariés agricoles");
});

test("une pension que son régime n'a pas à porter au minimum n'entre pas dans la limite", () => {
  // Circulaire, § 11 : « le régime en question n'entre à aucun titre […] dans le dispositif ».
  const servies = partir(1937, [[PRIVE, 31, 0.25], [ETAT, 43, 1.5]]);
  assert.ok(servies.fonction_publique_etat > FONCTIONNAIRES_2002);
  proche(servies.regime_general, GENERAL_2002 * 51 / 150, "le régime général");
});

test("après une pension militaire au minimum, le régime général complète ce qu'elle laisse", () => {
  // Seize ans sous l'uniforme, une pension portée au minimum garanti dès 1977 ; à soixante-cinq
  // ans, en juillet 2002, la limite est « celle en vigueur au moment de chacune des
  // liquidations » (circulaire, § 222).
  const servies = partir(1937, [["militaire", 24, 0.4], [PRIVE, 40, 0.25]]);
  proche(servies.fonction_publique_etat + servies.regime_general, FONCTIONNAIRES_2002,
    "les deux pensions");
});

test("le régime le plus favorable, parti avec un autre après un premier, sert son minimum", () => {
  // Le régime général à soixante ans, dix ans de cotisations au minimum ; à soixante-deux, en
  // juillet 1999, la CNRACL et les salariés agricoles. Vingt ans à la CNRACL font 80 % du
  // traitement de l'indice majoré 203, « 33 155 F à compter du 1er avril 1999 » pour cent
  // points (LEGIARTI000006454447) : 8 208,42 €. Avec le régime général, il ne reste qu'environ
  // 350 € sous la limite, 10 260,53 €, et la pension agricole les dépasse seule.
  const servies = partir(1937, [[PRIVE, 20, 0.25], [AGRICOLE, 30, 0.25],
    ["fonctionnaire_territorial_hospitalier", 40, 0.4]],
  { age_liquidation: 60, demandes_de_pension: { cnracl: 62, msa_salaries: 62 } });
  assert.match(servies.details.cnracl, /8,208\.42 € de 1999/);
  assert.match(servies.details.msa_salaries, /retirés par la limite du cumul/);
});

test("depuis le 1er janvier 2004, les minimums se cumulent", () => {
  // Loi n° 2003-775, article 26, II : 48 / 150 du minimum majoré, 6 706,39 €.
  const servies = partir(1939, [[PRIVE, 31, 0.25], [ETAT, 43, 0.45]], { mois_naissance: 1 });
  proche(servies.regime_general, 6706.39 * 48 / 150, "le régime général");
});
