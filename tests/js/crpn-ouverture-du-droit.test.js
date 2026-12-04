/**
 * L'ouverture du droit à la pension des navigants depuis 2012 (fiche
 * `crpn_ouverture_du_droit`, version `vingt_annuites_de_2012`), servie par le
 * moteur comme le texte l'écrit.
 *
 * R. 426-11, I du code de l'aviation civile, rédaction du 1er janvier 2012,
 * puis R. 6527-21 du code des transports : la pension est servie à l'affilié
 * qui réunit « à la date d'effet de la pension » deux conditions, « 1° Avoir
 * atteint l'âge de cinquante ans ; 2° Justifier de vingt annuités acquises au
 * titre des services valables pour la retraite. Cette condition n'est pas
 * requise lorsque l'assuré a atteint l'âge prévu à l'article R. 426-12 »,
 * celui du premier alinéa de L. 6521-4 du code des transports, soixante ans ;
 * à cet âge, « il n'est pas appliqué de décote » (R. 426-12, puis R. 6527-23).
 * L'article 26, I du décret n° 2011-1500 fixe les annuités des pensions
 * prenant effet de 2012 à 2019 : seize en 2012, un demi de plus chaque année,
 * dix-neuf et demie en 2019.
 *
 * Chaque attendu est posé à la main sur ces textes. Le navigant naît le
 * 1er février ; sa pension prend effet le jour de son anniversaire, et il
 * compte une annuité par année de navigation.
 *
 *     node --test tests/js/crpn-ouverture-du-droit.test.js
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

/** Un navigant né le 1er février `annee`, navigant de `entree` ans à son départ à `depart` ans. */
function navigant(annee, entree, depart) {
  return Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: 2, jour_naissance: 1, sexe: "H",
    metiers: [{ affiliation: "personnel_navigant", age_debut: entree, niveau_salaire: 1.0 }],
    age_liquidation: depart, macro,
  });
}

/** La pension de la caisse au départ demandé, ou `null` si elle ne s'y ouvre pas. */
function pensionDeLaCaisse(carriere) {
  const resultat = moteur.calculer(carriere);
  const pension = (resultat.pensions_par_regime ?? []).find((p) => p.regime === "crpnpac");
  if (!resultat.liquidation_ouverte || pension === undefined || !pension.navigants) {
    return null;
  }
  return { annuites: pension.navigants[0] / 4, facteur: pension.navigants[1] };
}

const CAS = [
  // [titre, naissance, entrée, départ, annuités, ouverte]
  ["2012, cinquante ans et seize annuités : les seize de 2012", 1962, 34, 50, 16, true],
  ["2012, cinquante ans et quinze annuités : une de moins que seize", 1962, 35, 50, 15, false],
  ["2019, cinquante-cinq ans et vingt annuités : plus que dix-neuf et demie", 1964, 35, 55, 20, true],
  ["2019, cinquante-cinq ans et dix-neuf annuités : moins que dix-neuf et demie", 1964, 36, 55, 19,
    false],
  ["2019, cinquante-cinq ans et quinze annuités : l'exemple de la fiche", 1964, 40, 55, 15, false],
  ["2022, cinquante-deux ans et vingt annuités : les vingt de R. 426-11", 1970, 32, 52, 20, true],
  ["2022, cinquante-deux ans et dix-neuf annuités : une de moins que vingt", 1970, 33, 52, 19, false],
  ["2026, cinquante-cinq ans et dix-neuf annuités : R. 6527-21", 1971, 36, 55, 19, false],
  // Les bornes de l'article 26, I : dix-neuf et demie ouvrent en 2019, non en 2020.
  ["2019, dix-neuf annuités et demie : le seuil de 2019, atteint", 1964, 35.5, 55, null, true],
  ["2020, dix-neuf annuités et demie : les vingt de R. 426-11", 1965, 35.5, 55, null, false],
];

for (const [titre, naissance, entree, depart, annuites, ouverte] of CAS) {
  test(titre, () => {
    const pension = pensionDeLaCaisse(navigant(naissance, entree, depart));
    if (!ouverte) {
      assert.equal(pension, null, `la caisse ne s'ouvre pas : ${JSON.stringify(pension)}`);
      return;
    }
    assert.notEqual(pension, null, "la caisse s'ouvre");
    if (annuites !== null) {
      assert.equal(pension.annuites, annuites);
    }
  });
}

test("2024, soixante ans et quinze annuités : sans condition de durée, ni décote", () => {
  // R. 426-11, I, dernière phrase, et R. 426-12 : à soixante ans, la condition
  // des vingt annuités n'est pas requise, et la pension n'a pas de décote.
  const pension = pensionDeLaCaisse(navigant(1964, 45, 60));
  assert.notEqual(pension, null, "la caisse s'ouvre");
  assert.equal(pension.annuites, 15);
  assert.ok(Math.abs(pension.facteur - 1.0) <= 1e-9, `le facteur de décote : ${pension.facteur}`);
});
