/**
 * Le talon des navigants (fiche `crpn_talon`) : avec vingt-cinq annuités
 * cotisées ou rachetées, la pension de la caisse, avant décote, ne peut être
 * inférieure à 2 % du plafond annuel par annuité de 2012 à 2018 (R. 426-16-3
 * du code de l'aviation civile, rédaction de 2012), puis à 795 € par annuité
 * en 2019, revalorisés depuis 2020 (rédaction du décret n° 2018-337,
 * R. 6527-47 du code des transports) ; la caisse publie la valeur de l'année
 * par mois et par jour cotisé, 0,21364 € en 2026. Chaque montant attendu est
 * posé à la main depuis le texte.
 *
 *     node --test tests/js/crpn-talon.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import { talonDesNavigants } from "../../moteur/js/droit/liquider.js";
import { FichesDatees } from "../../moteur/js/regimes.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8"));
const fiches = new FichesDatees(paquet);

/** Le talon annuel d'une pension prenant effet ce jour, `trimestres` cotisés. */
function talon(jour, trimestres, plafond = 0) {
  return talonDesNavigants(fiches.regle("crpn_talon", jour), Number(jour.slice(0, 4)),
    trimestres, plafond);
}

test("avant 2012, aucun minimum", () => {
  assert.equal(talon("2011-12-01", 120, 35_352), null);
});

test("de 2012 à 2018, 2 % du plafond annuel par annuité", () => {
  // 0,02 × 38 040 € × 25 = 19 020 €, en 2015.
  assert.ok(Math.abs(talon("2015-06-01", 100, 38_040) - 19_020) < 1e-6);
});

test("en 2019, 795 € par annuité", () => {
  assert.ok(Math.abs(talon("2019-03-01", 100) - 19_875) < 1e-6);
});

test("en 2026, 0,21364 € par mois et par jour cotisé, sans borne d'annuités", () => {
  // 0,21364 × 12 × 9 000 = 23 073,12 € ; quarante annuités, 36 916,99 €.
  assert.ok(Math.abs(talon("2026-03-01", 100) - 23_073.12) < 1e-6);
  assert.ok(Math.abs(talon("2026-03-01", 160) - 36_916.992) < 1e-6);
});

test("en 2025, 0,21184 €, la valeur que la caisse publie", () => {
  assert.ok(Math.abs(talon("2025-03-01", 100) - 22_878.72) < 1e-6);
});

test("sous vingt-cinq annuités, aucun minimum", () => {
  assert.equal(talon("2026-03-01", 99), null);
});
