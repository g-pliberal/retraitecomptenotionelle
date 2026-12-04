/**
 * La limite des annuités de la pension des navigants (fiche
 * `crpn_pension_des_navigants`), servie par le moteur comme le texte l'écrit.
 *
 * Avant 2012, R. 426-16-1 du code de l'aviation civile, rédaction du 1er
 * juillet 1984 : « pour toute annuité validée [...], dans la limite de
 * vingt-cinq ». Depuis le 1er janvier 2012, sa rédaction du décret
 * n° 2011-1500 : « dans la limite d'une durée [...] égale à la valeur "a"
 * prévue au d de l'article R. 426-5 divisée par 360 », « a » valant le nombre
 * de jours cotisés ou rachetés dans la limite de 9 360 pour les pensions
 * prenant effet en 2012, 360 de plus chaque année, 14 400 en 2026 ; « à
 * compter de l'exercice 2027 », tous les jours cotisés ou rachetés (R. 426-5,
 * d, puis R. 6527-40 et R. 6527-43 du code des transports). La limite est
 * donc de vingt-six annuités en 2012, trente en 2016, quarante en 2026, et
 * aucune depuis 2027 ; le taux plein de la fiche de régime, 55,5 % pour
 * trente annuités (120 trimestres), reste le dénominateur, et chaque annuité
 * vaut 1,85 % de la première tranche.
 *
 *     node --test tests/js/crpn-limite-des-annuites.test.js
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

/**
 * Un navigant né le 1er février `annee`, navigant de `entree` ans à son départ
 * à `depart` ans, payé `niveau` fois le salaire moyen.
 */
function navigant(annee, entree, depart, niveau = 1.0) {
  return Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: 2, jour_naissance: 1, sexe: "H",
    metiers: [{ affiliation: "personnel_navigant", age_debut: entree, niveau_salaire: niveau }],
    age_liquidation: depart, macro,
  });
}

/** Les annuités cotisées, et les trimestres que la pension retient sur ceux du taux plein. */
function pensionDeLaCaisse(carriere) {
  const resultat = moteur.calculer(carriere);
  const pension = resultat.pensions_par_regime.find((p) => p.regime === "crpnpac");
  const retenus = /× (\d+(?:\.\d+)?)\/(\d+)/.exec(pension.detail);
  assert.notEqual(retenus, null, `la formule : ${pension.detail}`);
  return {
    annuites: pension.navigants[0] / 4,
    retenus: Number(retenus[1]),
    denominateur: Number(retenus[2]),
    pension,
  };
}

test("2026, quarante-deux annuités : quarante retenues, « a » de 14 400 jours", () => {
  const { annuites, retenus, denominateur } = pensionDeLaCaisse(navigant(1968, 16, 58));
  assert.equal(annuites, 42);
  assert.equal(denominateur, 120);
  assert.equal(retenus, 160);
});

test("2012, trente annuités : trente retenues, en attendant la lecture de la caisse", () => {
  // Le texte borne à vingt-six (« a » de 9 360 jours) ; la caisse, dans sa
  // notice 3125, simplifie « a » et pondère les annuités au-delà de
  // vingt-cinq par TV. La limite ne descend pas sous la durée du taux plein.
  const { annuites, retenus, denominateur } = pensionDeLaCaisse(navigant(1961, 21, 51));
  assert.equal(annuites, 30);
  assert.equal(denominateur, 120);
  assert.equal(retenus, 120);
});

test("2016, trente-deux annuités : trente retenues, « a » de 10 800 jours", () => {
  const { annuites, retenus } = pensionDeLaCaisse(navigant(1962, 22, 54));
  assert.equal(annuites, 32);
  assert.equal(retenus, 120);
});

test("2027, quarante-deux annuités : toutes retenues, « a » sans limite", () => {
  const { annuites, retenus, denominateur } = pensionDeLaCaisse(navigant(1969, 16, 58));
  assert.equal(annuites, 42);
  assert.equal(denominateur, 120);
  assert.equal(retenus, 168);
});

test("2026, quarante-deux annuités : la deuxième tranche suit la même limite", () => {
  // Au quadruple du salaire moyen, au-delà de la première tranche.
  const resultat = moteur.calculer(navigant(1968, 16, 58, 4.0));
  const tranche2 = resultat.pensions_par_regime.find((p) => p.regime === "crpnpac_tranche_2");
  assert.ok(tranche2.montant > 0, tranche2.detail);
  assert.match(tranche2.detail, /× 160\/120/);
});

test("2010, trente-deux annuités : vingt-cinq retenues, la limite de 1984", () => {
  const { annuites, retenus, denominateur } = pensionDeLaCaisse(navigant(1958, 20, 52));
  assert.equal(annuites, 32);
  assert.equal(denominateur, 100);
  assert.equal(retenus, 100);
});

test("2026, quarante-deux annuités : la pension vaut 40/30 de celle de trente", () => {
  // 1,85 % × 40 annuités = 74 % du salaire moyen de la première tranche,
  // contre 55,5 % pour trente : le rapport est de 4/3, à salaire égal. La
  // pension de trente annuités est celle du même navigant entré à vingt-huit
  // ans, au double du salaire moyen, que le talon ne relève pas.
  const quarante = pensionDeLaCaisse(navigant(1968, 16, 58, 2.0)).pension;
  const trente = pensionDeLaCaisse(navigant(1968, 28, 58, 2.0)).pension;
  assert.ok(!quarante.detail.includes("talon"), quarante.detail);
  const sr = (p) => Number(/SR ([\d,.]+) €/.exec(p.detail)[1].replace(/,/g, ""));
  const rapport = (quarante.montant / sr(quarante)) / (trente.montant / sr(trente));
  assert.ok(Math.abs(rapport - 4 / 3) <= 1e-6, `rapport ${rapport}`);
});
