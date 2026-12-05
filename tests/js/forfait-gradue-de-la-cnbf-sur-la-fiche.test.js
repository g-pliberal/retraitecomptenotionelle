/**
 * Le forfait gradué de la CNBF, sur la fiche de paie que la carrière compare
 * à la proposition (`remunerationDeLaCarriere`), comme dans le compte et les
 * droits (`forfaitDeLExercice`, `acquerir.js`).
 *
 * La cotisation forfaitaire du régime de base des avocats croît avec
 * l'ancienneté d'exercice (L. 652-7 ; barème de la caisse, repris dans
 * `regimes/cnbf.yaml`) : en 2025, 351 € la première année, 705 € la
 * deuxième. L'année d'un accouchement, l'avocate en est remise d'un quart
 * (L. 652-8) : 705 × 0,25 = 176,25 €. La fiche prenait le forfait de
 * croisière (1 921 €) dès la première année, sans remise.
 *
 * Attendus posés à la main sur le barème : deux carrières du même revenu, la
 * même année, que seul le forfait sépare ; la différence de ce que leur fiche
 * de 2025 retient pour la retraite est celle des deux forfaits. Le net de
 * l'année, que le cycle de vie lit (`revenusNets`), en suit autant.
 *
 *     node --test tests/js/forfait-gradue-de-la-cnbf-sur-la-fiche.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import { Contexte } from "../../moteur/js/contexte.js";
import { AnneeCarriere, Carriere } from "../../moteur/js/carriere.js";
import { avec } from "../../moteur/js/config.js";
import { revenusNets } from "../../moteur/js/cycle-de-vie.js";
import { remunerationDeLaCarriere } from "../../moteur/js/remuneration.js";

const racine = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(racine, "moteur/donnees.json"), "utf8"));
const simulateur = new Contexte(paquet).simulateur();

/** L'avocat né en 1995, au revenu de 40 000 € chacune des `annees`. */
function avocat(options) {
  return new Carriere({
    sexe: "H", jour_naissance: 1, annee_naissance: 1995, age_liquidation: 64,
    ...options,
    lignes: options.annees.map((annee) => new AnneeCarriere({
      annee, affiliation: "avocat", trimestres_valides: 4, revenu: 40_000,
    })),
  });
}

/** Ce que la fiche de 2025 retient à l'avocat pour sa retraite. */
function retraiteDe2025(options) {
  const carriere = avocat(options);
  const remuneration = remunerationDeLaCarriere(
    carriere, simulateur.macro, simulateur.catalogue, simulateur.affiliations,
    avec(simulateur.parametres, { annee_bascule: 2024 }),
    simulateur.baremePrelevements, simulateur.paquet);
  return remuneration.annees.find((a) => a.annee === 2025).droitEnVigueur.retraiteSalarie;
}

const egal = (obtenu, attendu) =>
  assert.ok(Math.abs(obtenu - attendu) < 0.01, `${obtenu} au lieu de ${attendu}`);

test("la fiche du deuxième exercice retient 705 € de forfait en 2025, la première 351 €", () => {
  const premier = retraiteDe2025({ annees: [2025] });
  const deuxieme = retraiteDe2025({ annees: [2024, 2025] });
  egal(deuxieme - premier, 705 - 351);
});

test("la fiche de l'avocate remet un quart du forfait l'année de l'accouchement", () => {
  const options = { annees: [2024, 2025], nombre_enfants: 1, naissances_enfants: ["2025-03-15"] };
  const pere = retraiteDe2025(options);
  const mere = retraiteDe2025({ ...options, sexe: "F" });
  egal(pere - mere, 705 * 0.25);
});

test("le net de 2025 du premier exercice garde 354 € de plus que celui du deuxième", () => {
  const net = (annees) => revenusNets(simulateur, avocat({ annees })).get(2025);
  egal(net([2025]) - net([2024, 2025]), 705 - 351);
});
