/**
 * La décote des ouvriers de l'État dont le droit s'ouvre en 2008 : 0,325 %
 * par trimestre manquant, et non les 0,375 % des fonctionnaires.
 *
 * Décret n° 2004-1056 du 5 octobre 2004, article 50, III, dans sa version du
 * 5 octobre 2004 (LEGIARTI000006781529) comme dans celle du 1er juillet 2011
 * (LEGIARTI000023414063) : « 2008 0,325 % Limite d'âge moins 12 trimestres ».
 * La loi n° 2003-775 (article 66, III) écrit 0,375 % pour les fonctionnaires ;
 * le décret du fonds spécial n'a jamais été rectifié. Les autres années de son
 * tableau sont celles de la loi.
 *
 * Chaque attendu est posé à la main : un ouvrier né le 1er février 1948,
 * entré à vingt-deux ans, part à soixante ans en février 2008 avec 152
 * trimestres sur les 160 requis ; la limite d'âge de 65 ans moins douze
 * trimestres annule la décote à 62 ans, soit huit trimestres manquants par
 * l'âge comme par la durée. Taux : 75 % × (1 − 8 × 0,325 %) = 73,05 %, quand
 * le fonctionnaire de l'État, dans la même carrière, garde
 * 75 % × (1 − 8 × 0,375 %) = 72,75 %.
 *
 *     node --test tests/js/fspoeie-decote-2008.test.js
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

/** Le taux de la pension de `regime`, en pour cent, pour un départ à soixante ans. */
function taux(affiliation, regime, annee) {
  const carriere = Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: 2, jour_naissance: 1, sexe: "H",
    metiers: [{ affiliation, age_debut: 22, niveau_salaire: 1.0 }],
    age_liquidation: 60, macro,
  });
  const pension = moteur.calculer(carriere).pensions_par_regime.find((p) => p.regime === regime);
  return Number(/taux ([\d.]+)%/.exec(pension.detail)[1]);
}

const proche = (valeur, attendu, message) =>
  assert.ok(Math.abs(valeur - attendu) <= 1e-6, `${message} : ${valeur} au lieu de ${attendu}`);

test("droit ouvert en 2008 : l'ouvrier de l'État décoté de 0,325 % par trimestre", () => {
  proche(taux("ouvrier_etat", "fspoeie", 1948), 73.05, "le taux de l'ouvrier");
});

test("droit ouvert en 2008 : le fonctionnaire de l'État garde 0,375 %", () => {
  proche(taux("fonctionnaire_etat", "fonction_publique_etat", 1948), 72.75,
    "le taux du fonctionnaire");
});

test("droits ouverts en 2007 et 2009 : le décret reprend la loi", () => {
  // 2007 : 158 requis, 152 acquis ; limite d'âge moins 14 trimestres, 61 ans
  // et six mois : six trimestres par l'âge comme par la durée.
  // 75 % × (1 − 6 × 0,25 %) = 73,875 %.
  proche(taux("ouvrier_etat", "fspoeie", 1947), 73.875, "le taux de 2007");
  // 2009 : 161 requis pour la génération 1949, 152 acquis ; limite d'âge
  // moins 11 trimestres, 62 ans et trois mois : neuf trimestres par l'âge,
  // neuf par la durée. 75 % × (1 − 9 × 0,5 %) = 71,625 %.
  proche(taux("ouvrier_etat", "fspoeie", 1949), 71.625, "le taux de 2009");
});
