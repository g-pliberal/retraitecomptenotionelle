/**
 * Le navigant de plus de vingt-cinq annuités (fiche `crpn_pension_des_navigants`) : les
 * vingt-cinq meilleures comptent en entier, les autres en partie.
 *
 * « Lorsque l'affilié réunit plus de vingt-cinq annuités à titre onéreux, il est tenu compte
 * partiellement, pour le calcul de la pension, des périodes supplémentaires » (code de l'aviation
 * civile, R. 426-5, d, puis code des transports, R. 6527-39 à R. 6527-41), par la formule que le
 * Journal officiel publie en image (13 novembre 2011, texte 7) :
 *
 *     SMIM = 360 x [(SQM25 x (9 000 + NJV x TV) / a) + ((somme des SIC - 9 000 x SQM25) x TV / a)]
 *     TV = 0,4 + 0,02 x (Min(55, âge) - 50) + (0,02 + b) x Max(0, âge - 55)
 *        + 0,02 x (Min(30, TT/360) - 25) + (0,02 + b) x Max(0, (TT - 10 800)/360),
 *
 * « sans que sa valeur puisse excéder 1 ». SQM25 est « le salaire quotidien moyen indexé des
 * vingt-cinq meilleures annuités », SIC le salaire indexé de chaque année, TT « le temps total
 * validé en jours, à titre onéreux », b 0,002 en 2012, 0,002 de plus chaque année, 0,02 depuis
 * 2021. La pension est de 1,85 % de ce salaire « dans la limite d'une durée égale à la valeur "a"
 * divisée par 360 » (R. 6527-43) : « a » s'y simplifie, et ne joue plus que sur le partage du
 * salaire moyen en deux tranches. La caisse l'écrit de même (notices 3124 et 3125).
 *
 * De juillet 1995 à 2011 (Journal officiel du 1er juillet 1995, pages 9869 et 9870), « a » est de
 * 9 000 jours, et « TV = 0,4 + b. 0,002 (âge - 50) + 0,02 (TT - 9 000)/360 », où b vaut 1 en 1995,
 * et 10 depuis 2004. Avant juillet 1995, la part est de 0,4 à tout âge et à toute durée : « En
 * 1984, [...] les annuités au-delà de vingt-cinq ont été prises en compte à 0,4 pour tous », et la
 * réforme de 1995 est « l'adoption progressive du coefficient 1 au lieu de 0,4 » (Assemblée
 * nationale, question écrite n° 39733 et sa réponse du 8 juillet 1996).
 *
 * Chaque TV est posé à la main ; les salaires sont ceux de la carrière, aux euros du départ.
 *
 *     node --test tests/js/crpn-vingt-cinq-meilleures.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const macro = new DonneesMacro(paquet);
const moteur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT }).scenarioActuel;

const rang = ([annee, mois]) => annee * 12 + mois - 1;

/**
 * Un navigant né en janvier `ne` et parti au mois `depart`, une année ou une année et un mois ;
 * `salaires` : le mois où chacun commence, et son multiple du salaire moyen.
 */
function navigant({ ne, depart, salaires, sans = {} }) {
  const mois = (date) => (Array.isArray(date) ? date : [date, 1]);
  const age = (date) => (rang(mois(date)) - rang([ne, 1])) / 12;
  return Carriere.depuisParcours({
    annee_naissance: ne, mois_naissance: 1, jour_naissance: 1, sexe: "H",
    metiers: salaires.map(([debut, niveau]) => (
      { affiliation: "personnel_navigant", age_debut: age(debut), niveau_salaire: niveau })),
    age_liquidation: age(depart), macro,
    interruptions: new Map(Object.entries(sans).map(([annee, motif]) => [Number(annee), motif])),
  });
}

/** Ses pensions de la caisse avant la décote, tranche par tranche, et les annuités retenues. */
function servie(carriere) {
  const pensions = new Map(moteur.calculer(carriere).pensions_par_regime
    .map((pension) => [pension.regime, pension]));
  const premiere = pensions.get("crpnpac");
  assert.ok(!premiere.detail.includes("talon"), premiere.detail);
  const [, retenus, plein] = /× (\d+(?:\.\d+)?)\/(\d+)/.exec(premiere.detail);
  const taux = premiere.navigants[1];
  return {
    annuites: premiere.navigants[0] / 4,
    retenues: Number(retenus) / 4,
    tauxPlein: Number(plein) / 4,
    premiere: premiere.montant / taux,
    deuxieme: (pensions.get("crpnpac_tranche_2")?.montant ?? 0) / taux,
  };
}

/** Les salaires des années entières de vol, aux euros du départ, du meilleur au plus faible. */
function salairesDe(carriere) {
  const { annee: depart, mois } = carriere.dateLiquidation;
  return carriere.lignes.filter((ligne) => ligne.cotise && ligne.annee < depart)
    .map(({ annee, revenu }) => revenu
      * macro.coefficientRevalorisationPorteeAuCompte(annee, depart, mois))
    .sort((a, b) => b - a);
}

const somme = (valeurs) => valeurs.reduce((total, valeur) => total + valeur, 0);

const proche = (valeur, attendu, message, ecart = 0.05) => assert.ok(
  Math.abs(valeur - attendu) <= ecart, `${message} : ${valeur} au lieu de ${attendu}`);

for (const [ne, debut, depart, annuites, tv, calcul] of [
  [1970, 1996, 2026, 30, 0.64, "0,4 + 0,02 x 5 + 0,04 x 1 + 0,02 x 5"],
  [1966, 1986, 2021, 35, 0.8, "0,4 + 0,02 x 5 + 0,02 x 5 + 0,04 x 5"],
  [1958, 1984, 2016, 32, 0.75, "0,4 + 0,02 x 5 + 0,03 x 3 + 0,02 x 5 + 0,03 x 2"],
  [1961, 1982, 2012, 30, 0.52, "0,4 + 0,02 x 1 + 0,02 x 5"],
  [1970, 1998, 2027, 29, 0.66, "0,4 + 0,02 x 5 + 0,04 x 2 + 0,02 x 4"],
  [1958, 1978, 2010, 32, 0.58, "0,4 + 10 x 0,002 x 2 + 0,02 x 7"],
  [1944, 1966, 1998, 32, 0.572, "0,4 + 4 x 0,002 x 4 + 0,02 x 7"],
  [1964, 1982, 2011, 29, 0.42, "0,4 - 10 x 0,002 x 3 + 0,02 x 4"],
  [1934, 1959, 1994, 35, 0.4, "0,4"],
  [1940, 1960, 1990, 30, 0.4, "0,4"],
  [1930, 1954, 1983, 29, 0.4, "0,4"],
]) {
  test(`${depart}, ${annuites} annuités à ${depart - ne} ans : TV = ${calcul}`, () => {
    const carriere = navigant({ ne, depart, salaires: [[debut, 2]] });
    const salaires = salairesDe(carriere);
    assert.equal(salaires.length, annuites);
    const { premiere, deuxieme } = servie(carriere);
    assert.equal(deuxieme, 0);
    proche(premiere, 0.0185 * (somme(salaires.slice(0, 25)) + tv * somme(salaires.slice(25))),
      "1,85 % des vingt-cinq meilleurs salaires, et du reste à la part TV");
  });
}

test("vingt-cinq annuités ou moins : la moyenne de toutes", () => {
  const carriere = navigant({ ne: 1970, depart: 2026, salaires: [[2001, 1], [2011, 3]] });
  const salaires = salairesDe(carriere);
  assert.equal(salaires.length, 25);
  proche(servie(carriere).premiere, 0.0185 * somme(salaires), "1,85 % de leur somme");
});

test("vingt-cinq annuités au jour près : le service militaire n'ajoute rien au salaire moyen", () => {
  // De mars 1967 à mars 1993, l'année d'appel ôtée : dix mois, vingt-quatre ans et deux mois. Il
  // n'est majoré qu'au-delà de vingt-cinq annuités cotisées (R. 426-5, d).
  const carriere = navigant({ ne: 1941, depart: [1993, 3], salaires: [[[1967, 3], 2]],
    sans: { 1969: "service_militaire" } });
  const salaires = carriere.lignes.filter((ligne) => ligne.cotise).map(({ annee, revenu }) => (
    revenu * macro.coefficientRevalorisationPorteeAuCompte(annee, 1993, 3)));
  const { retenues, premiere } = servie(carriere);
  assert.equal(retenues, 25);
  proche(premiere, 0.0185 * somme(salaires), "1,85 % de la somme de ses salaires");
});

test("TV ne passe pas un : quarante-deux annuités à cinquante-huit ans comptent toutes", () => {
  // 0,4 + 0,02 x 5 + 0,04 x 3 + 0,02 x 5 + 0,04 x 12 = 1,2, ramené à un.
  const carriere = navigant({ ne: 1968, depart: 2026, salaires: [[1984, 2]] });
  const salaires = salairesDe(carriere);
  assert.equal(salaires.length, 42);
  proche(servie(carriere).premiere, 0.0185 * somme(salaires), "1,85 % de tous ses salaires");
});

test("de 2012 à 2016, « a » retient de vingt-six à trente annuités, sans changer la pension", () => {
  for (const [depart, retenues] of [[2012, 26], [2013, 27], [2014, 28], [2015, 29], [2016, 30]]) {
    const ne = depart - 54;
    const carriere = navigant({ ne, depart, salaires: [[ne + 22, 2]] });
    const { annuites, retenues: servies, tauxPlein } = servie(carriere);
    assert.equal(annuites, 32);
    assert.equal(servies, retenues, `en ${depart}`);
    assert.equal(tauxPlein, 30);
  }
});

test("la limite « a » élève le salaire moyen, dont la deuxième tranche prend le surplus", () => {
  // Trente annuités en 2012 : vingt-six retenues, première tranche à 3,55 plafonds de 36 372 €.
  const carriere = navigant({ ne: 1961, depart: 2012, salaires: [[1982, 6]] });
  const salaires = salairesDe(carriere);
  assert.ok(salaires[0] < 8 * 36_372, "sous huit plafonds");
  const moyen = (somme(salaires.slice(0, 25)) + 0.52 * somme(salaires.slice(25))) / 26;
  const limite = 3.55 * 36_372;
  assert.ok(moyen > limite);
  const { premiere, deuxieme } = servie(carriere);
  proche(premiere, 0.0185 * 26 * limite, "la première tranche");
  proche(deuxieme, 0.014 * 26 * (moyen - limite), "la deuxième");
});

test("les vingt-cinq meilleures annuités se comptent au mois", () => {
  // Navigant de juillet 1996 à mars 2026, vingt-neuf annuités et neuf mois, au salaire moyen
  // jusqu'en 2001, au double ensuite : ses vingt-quatre ans et trois mois au double, neuf mois de
  // 2001, et le reste à la part TV = 0,4 + 0,02 x 5 + 0,04 x 1,25 + 0,02 x 4,75 = 0,645.
  const carriere = navigant({ ne: 1970, depart: [2026, 4], salaires: [[[1996, 7], 1], [2002, 2]] });
  const aux2026 = carriere.lignes.map(({ annee, revenu }) => [annee, revenu
    * macro.coefficientRevalorisationPorteeAuCompte(annee, 2026, 4)]);
  const double = somme(aux2026.filter(([annee]) => annee >= 2002).map(([, salaire]) => salaire));
  const simple = new Map(aux2026.filter(([annee]) => annee < 2002));
  assert.equal(Math.max(...[1997, 1998, 1999, 2000, 2001].map((annee) => simple.get(annee)),
    2 * simple.get(1996)), simple.get(2001));
  const meilleures = double + 0.75 * simple.get(2001);
  const { annuites, premiere } = servie(carriere);
  assert.equal(annuites, 29.75);
  proche(premiere, 0.0185 * (meilleures + 0.645 * (somme([...simple.values()])
    - 0.75 * simple.get(2001))), "les neuf mille meilleurs jours, et le reste à TV");
});

test("une année que l'Unédic cotise peu n'abaisse pas la pension", () => {
  // Navigante de 1980 à 2009, sans emploi en 2000 et 2001 : l'Unédic verse pour ces deux années
  // un salaire de moins de la moitié du sien, qui ne prend pas la place d'une meilleure.
  for (const motif of ["chomage_indemnise", "maladie", "accident_travail"]) {
    const depuis = (sans) => servie(navigant({
      ne: 1958, depart: 2015, salaires: [[1980, 2]], sans: { 2000: sans, 2001: sans } }));
    const [payee, sans] = [depuis(motif), depuis("sans_activite")];
    assert.ok(payee.annuites > sans.annuites);
    assert.ok(payee.premiere > sans.premiere, `${motif} : ${payee.premiere}, ${sans.premiere}`);
  }
});

test("le service militaire entre deux contrats compte à la part TV, avec vingt ans avant 1995", () => {
  // R. 426-5, d, puis R. 6527-39, 2° : « à titre gratuit au titre des services militaires […] pour
  // les affiliés justifiant, antérieurement au 1er juillet 1995, de vingt ans de services civils »,
  // « précédés et suivis de services civils ». Navigant depuis 1971, appelé en 1973, vingt-trois
  // ans et demi de vol au 1er juillet 1995 ; parti en 2012, à soixante ans, avec quarante
  // annuités : TV = 0,4 + 0,02 x 5 + 0,022 x 5 + 0,02 x 5 + 0,022 x 10 = 0,93. NJV vaut une
  // annuité, au salaire moyen des vingt-cinq meilleures.
  const appele = navigant({ ne: 1952, depart: 2012, salaires: [[1971, 2]],
    sans: { 1973: "service_militaire" } });
  const salaires = salairesDe(appele);
  assert.equal(salaires.length, 40);
  const [meilleurs, autres] = [somme(salaires.slice(0, 25)), somme(salaires.slice(25))];
  proche(servie(appele).premiere, 0.0185 * (meilleurs + 0.93 * (autres + meilleurs / 25)),
    "l'année d'appel à la part TV");
  // De 2005 à 2011, quinze ans suffisent, et TT est « le temps total validé », l'année d'appel
  // comprise. Appelé en 1981, seize ans et demi de vol au 1er juillet 1995, parti en 2011 à
  // cinquante-deux ans, trente-deux annuités cotisées : TV = 0,4 + 0,02 x 2 + 0,02 x 8 = 0,6.
  const cadet = navigant({ ne: 1959, depart: 2011, salaires: [[1978, 2]],
    sans: { 1981: "service_militaire" } });
  const siens = salairesDe(cadet);
  assert.equal(siens.length, 32);
  const [entiers, partiels] = [somme(siens.slice(0, 25)), somme(siens.slice(25))];
  proche(servie(cadet).premiere, 0.0185 * (entiers + 0.6 * (partiels + entiers / 25)),
    "quinze ans, de 2005 à 2011");
  // Parti en 2013, il lui en faudrait vingt : TV = 0,4 + 0,02 x 4 + 0,02 x 5 + 0,024 x 4 = 0,676.
  const plusTard = navigant({ ne: 1959, depart: 2013, salaires: [[1978, 2]],
    sans: { 1981: "service_militaire" } });
  const derniers = salairesDe(plusTard);
  assert.equal(derniers.length, 34);
  proche(servie(plusTard).premiere, 0.0185 * (somme(derniers.slice(0, 25))
    + 0.676 * somme(derniers.slice(25))), "rien sans vingt ans avant le 1er juillet 1995");
  // De 1984 à juin 1995, quinze ans de services à toute date, et la part de 0,4. Appelé en 1963,
  // parti en 1993, trente et une annuités cotisées.
  const aine = navigant({ ne: 1941, depart: 1993, salaires: [[1961, 2]],
    sans: { 1963: "service_militaire" } });
  const anciens = salairesDe(aine);
  assert.equal(anciens.length, 31);
  const [pleins, reduits] = [somme(anciens.slice(0, 25)), somme(anciens.slice(25))];
  proche(servie(aine).premiere, 0.0185 * (pleins + 0.4 * (reduits + pleins / 25)),
    "quinze ans, avant juillet 1995");
  // De juillet 1995 à 2004, il ne compte qu'à qui le rachète : trente-trois annuités cotisées en
  // 2000, à cinquante ans, TV = 0,4 + 0,02 x 8 = 0,56.
  const entreDeux = navigant({ ne: 1950, depart: 2000, salaires: [[1966, 2]],
    sans: { 1968: "service_militaire" } });
  const siensAussi = salairesDe(entreDeux);
  assert.equal(siensAussi.length, 33);
  proche(servie(entreDeux).premiere, 0.0185 * (somme(siensAussi.slice(0, 25))
    + 0.56 * somme(siensAussi.slice(25))), "rien de gratuit, de juillet 1995 à 2004");
});
