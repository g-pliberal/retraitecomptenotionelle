/**
 * La bonification pour enfants des navigants (fiche
 * `crpn_bonification_enfants`), servie par le moteur comme le texte l'écrit.
 *
 * De 1984 à 2004, R. 426-16-1 du code de l'aviation civile : « Si l'affilié a
 * eu au moins trois enfants, la part de la pension correspondant à la
 * première tranche [...] est majorée de 2,5 p. 100. » Depuis le 1er janvier
 * 2005 : « la pension est majorée de 0,12 % du plafond mensuel de calcul des
 * cotisations de la sécurité sociale en vigueur, pour toute annuité validée
 * dans la limite de 25 » ; depuis 2013, les enfants élevés neuf ans comptent
 * aussi ; R. 6527-45 du code des transports, depuis le 1er novembre 2023, le
 * plafond « en vigueur à la date d'effet de la liquidation ». La caisse
 * retranche la décote de la bonification (notice 3125 : « B = PSSannuel / 12
 * x 0,12% x Min(9000,TT)/ 360 - décote éventuelle ») ; ses barèmes de 2026 :
 * « Bonification : montant mensuel brut pour 9 000 jours 120,15 € ». Chaque
 * montant attendu est posé à la main depuis le texte.
 *
 *     node --test tests/js/crpn-bonification-enfants.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { bonificationDesNavigants } from "../../moteur/js/droit/liquider.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { FichesDatees } from "../../moteur/js/regimes.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const fiches = new FichesDatees(paquet);
const macro = new DonneesMacro(paquet);
const moteur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT }).scenarioActuel;

/**
 * La bonification annuelle, avant décote, d'une pension prenant effet ce
 * jour : `trimestres` cotisés, `enfants`, le plafond annuel de l'année, la
 * pension de la première tranche.
 */
function bonification(jour, trimestres, enfants, plafond, premiereTranche = 0) {
  return bonificationDesNavigants(fiches.regle("crpn_bonification_enfants", jour),
    trimestres, enfants, plafond, premiereTranche);
}

test("2026, trois enfants, vingt-cinq annuités : 120,15 € par mois", () => {
  // 4 005 € × 0,12 % × 25 = 120,15 € par mois, 1 441,80 € par an.
  assert.ok(Math.abs(bonification("2026-03-01", 100, 3, 48_060) - 1_441.80) < 1e-6);
});

test("2026, trente annuités : vingt-cinq au plus", () => {
  assert.ok(Math.abs(bonification("2026-03-01", 120, 4, 48_060) - 1_441.80) < 1e-6);
});

test("2026, vingt annuités : 0,12 % du plafond mensuel par annuité", () => {
  // 4 005 € × 0,12 % × 20 × 12 = 1 153,44 €.
  assert.ok(Math.abs(bonification("2026-03-01", 80, 3, 48_060) - 1_153.44) < 1e-6);
});

test("deux enfants : aucune bonification", () => {
  assert.equal(bonification("2026-03-01", 100, 2, 48_060), null);
});

test("2007, vingt-cinq annuités : 80,46 € par mois (plafond de 2 682 €)", () => {
  assert.ok(Math.abs(bonification("2007-06-01", 100, 3, 32_184) - 965.52) < 1e-6);
});

test("de 1984 à 2004, 2,5 % de la part de la première tranche", () => {
  assert.ok(Math.abs(bonification("2000-03-01", 100, 3, 26_892, 20_000) - 500) < 1e-6);
});

test("avant le 1er juillet 1984, aucune bonification lue", () => {
  assert.equal(bonification("1983-03-01", 100, 3, 0, 20_000), null);
});

/**
 * Un navigant né le 1er février `annee`, navigant de `entree` ans à son départ
 * à `depart` ans, payé `niveau` fois le salaire moyen, parent de `enfants`.
 */
function navigant(annee, entree, depart, enfants, niveau = 1.0) {
  return Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: 2, jour_naissance: 1, sexe: "H",
    metiers: [{ affiliation: "personnel_navigant", age_debut: entree, niveau_salaire: niveau }],
    age_liquidation: depart, nombre_enfants: enfants, macro,
  });
}

function pensionDeLaCaisse(carriere) {
  return moteur.calculer(carriere).pensions_par_regime.find((p) => p.regime === "crpnpac");
}

test("2026, trente annuités et trois enfants : la pension majorée de 1 441,80 €, décote faite", () => {
  const sans = pensionDeLaCaisse(navigant(1971, 25, 55, 0, 2.0));
  const avec = pensionDeLaCaisse(navigant(1971, 25, 55, 3, 2.0));
  const facteurDecote = avec.navigants[1];
  assert.ok(facteurDecote > 0);
  assert.ok(Math.abs(avec.montant - sans.montant - 1_441.80 * facteurDecote) < 1e-6,
    `${avec.montant} contre ${sans.montant} : ${avec.detail}`);
  assert.match(avec.detail, /bonifiée pour 3 enfants/);
});

test("2000, trois enfants : la première tranche majorée de 2,5 %", () => {
  const sans = pensionDeLaCaisse(navigant(1950, 25, 50, 0));
  const avec = pensionDeLaCaisse(navigant(1950, 25, 50, 3));
  assert.ok(Math.abs(avec.montant - sans.montant * 1.025) < 1e-6,
    `${avec.montant} contre ${sans.montant} : ${avec.detail}`);
});

test("deux enfants : la pension ne bouge pas", () => {
  const sans = pensionDeLaCaisse(navigant(1971, 25, 55, 0, 2.0));
  const deux = pensionDeLaCaisse(navigant(1971, 25, 55, 2, 2.0));
  assert.equal(deux.montant, sans.montant);
});

test("2026, quatre annuités manquantes à 51 ans : la bonification décotée de 20 %", () => {
  // Article 26 du décret n° 2011-1500 et R. 6527-22 : 5 % par année
  // manquante ; 1 441,80 € × (1 − 4 × 5 %) = 1 153,44 €.
  const sans = pensionDeLaCaisse(navigant(1975, 25, 51, 0, 2.0));
  const avec = pensionDeLaCaisse(navigant(1975, 25, 51, 3, 2.0));
  assert.ok(Math.abs(avec.montant - sans.montant - 1_153.44) < 1e-6,
    `${avec.montant} contre ${sans.montant} : ${avec.detail}`);
});

test("2026, sous le talon : la bonification s'ajoute à la pension relevée", () => {
  // Talon : 0,21364 € × 12 × 360 × 30 annuités = 27 687,744 € ; plus 1 441,80 €.
  const avec = pensionDeLaCaisse(navigant(1971, 25, 55, 3, 0.8));
  assert.match(avec.detail, /talon/);
  assert.ok(Math.abs(avec.montant - (27_687.744 + 1_441.80)) < 1e-6, avec.detail);
  assert.match(avec.detail, /R\. 6527-45/);
});

test("2016 : l'article cité est R. 426-16-1, R. 6527-45 n'existant que depuis 2023", () => {
  const avec = pensionDeLaCaisse(navigant(1962, 22, 54, 3));
  assert.match(avec.detail, /bonifiée pour 3 enfants .*R\. 426-16-1\)/);
});
