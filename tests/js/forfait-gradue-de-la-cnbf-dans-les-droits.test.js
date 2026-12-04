/**
 * Le forfait gradué de la CNBF, dans les cotisations que les droits portent
 * (`acquerir.js`), comme dans le compte (`compte.js`).
 *
 * La cotisation forfaitaire du régime de base des avocats croît avec
 * l'ancienneté d'exercice (L. 652-7 ; barème de la caisse, repris dans
 * `regimes/cnbf.yaml`) : en 2024, 337 € la première année, 677 € la
 * deuxième ; en 2025, 351 € puis 705 €, 1 106 € la troisième, 1 921 € la
 * sixième et au-delà, et la dernière valeur dès soixante-cinq ans. L'année
 * d'un accouchement, l'avocate en est remise d'un quart (L. 652-8) :
 * 705 × 0,75 = 528,75 €. Le compteur des droits lisait le forfait de
 * croisière (1 845 €, 1 921 €) dès la première année ; le relevé des
 * cotisations le portait ainsi.
 *
 * Attendus posés à la main sur le barème. Les droits portent la cotisation
 * revalorisée jusqu'au départ : chaque test compare donc deux carrières
 * parties la même année, que seul le forfait sépare, sur un revenu d'un euro
 * dont la part proportionnelle (3,2 centimes) ne pèse pas un millième, et le
 * rapport attendu est celui des deux forfaits du barème.
 *
 *     node --test tests/js/forfait-gradue-de-la-cnbf-dans-les-droits.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import { Contexte } from "../../moteur/js/contexte.js";
import { AnneeCarriere, Carriere } from "../../moteur/js/carriere.js";
import { acquerir } from "../../moteur/js/droit/acquerir.js";
import { compter } from "../../moteur/js/droit/compter.js";
import { coordonner } from "../../moteur/js/droit/coordonner.js";

const racine = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(racine, "moteur/donnees.json"), "utf8"));
const actuel = new Contexte(paquet).simulateur().scenarioActuel;

/** Les cotisations de la CNBF, année par année, toutes parts sommées. */
function cotisationsCnbf(options) {
  const carriere = new Carriere({
    sexe: "H", jour_naissance: 1, ...options,
    lignes: options.annees.map((annee) => new AnneeCarriere({
      annee, affiliation: "avocat", trimestres_valides: 4, revenu: 1,
    })),
  });
  const coordination = coordonner(actuel, carriere);
  const droits = acquerir(actuel, coordination, compter(actuel, coordination));
  const parAnnee = new Map();
  for (const [regime, annee, montant] of droits.cotisations) {
    if (regime === "cnbf") {
      parAnnee.set(annee, (parAnnee.get(annee) ?? 0) + montant);
    }
  }
  return parAnnee;
}

/** Le rapport de deux cotisations, à un millième près. */
const rapport = (obtenu, attendu) =>
  assert.ok(Math.abs(obtenu - attendu) < 1e-3, `${obtenu} au lieu de ${attendu}`);

test("le deuxième exercice coûte 705 € de forfait en 2025, le premier 351 €", () => {
  const premier = cotisationsCnbf({ annee_naissance: 1995, age_liquidation: 64, annees: [2025] });
  const deuxieme = cotisationsCnbf({
    annee_naissance: 1995, age_liquidation: 64, annees: [2024, 2025],
  });
  rapport(deuxieme.get(2025) / premier.get(2025), 705 / 351);
});

test("l'avocate est remise d'un quart du forfait l'année de l'accouchement", () => {
  const options = {
    annee_naissance: 1995, age_liquidation: 64, annees: [2024, 2025],
    nombre_enfants: 1, naissances_enfants: ["2025-03-15"],
  };
  const pere = cotisationsCnbf(options);
  const mere = cotisationsCnbf({ ...options, sexe: "F" });
  rapport(mere.get(2025) / pere.get(2025), 0.75);
});

test("passé soixante-cinq ans, le forfait de croisière dès la première année", () => {
  // 64 ans en 2024 : le premier rang ; 65 ans : le dernier (L. 652-7). L'un
  // et l'autre partent le 1er janvier 2026.
  const jeune = cotisationsCnbf({ annee_naissance: 1960, age_liquidation: 66, annees: [2024] });
  const age = cotisationsCnbf({ annee_naissance: 1959, age_liquidation: 67, annees: [2024] });
  rapport(jeune.get(2024) / age.get(2024), 337 / 1_845);
});

test("depuis 2023, le forfait gradué de l'année du départ suit ses mois", () => {
  // Le forfait entier l'année partielle ne vaut que jusqu'en 2022 (R. 652-19) ;
  // depuis, il suit la part de l'année. Né le 1er janvier 1961 : parti le
  // 1er juillet 2025 au deuxième exercice (705 € × 6/12), ou le 1er octobre
  // 2025 au premier (351 € × 9/12).
  const deuxieme = cotisationsCnbf({
    annee_naissance: 1961, age_liquidation: 64.5, annees: [2024, 2025],
  });
  const premier = cotisationsCnbf({
    annee_naissance: 1961, age_liquidation: 64.75, annees: [2025],
  });
  rapport(deuxieme.get(2025) / premier.get(2025), (705 * 6 / 12) / (351 * 9 / 12));
});
