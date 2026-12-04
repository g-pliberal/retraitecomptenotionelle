/**
 * La majoration de durée pour enfants de Mayotte (fiche `enfants_mayotte`) :
 * l'autre lecture de la limite de sept trimestres, de 2003 à 2011, que la
 * fiche peut choisir sans toucher au code.
 *
 * Décret n° 2003-589, article 4 : « dans la limite de sept trimestres pour
 * chaque bénéficiaire de la majoration de durée d'assurance [...], un
 * trimestre d'assurance supplémentaire par période de deux ans d'éducation ».
 * La fiche le lit par enfant ; lu tous enfants confondus, les aînés épuisent
 * les sept trimestres les premiers. Chaque valeur est posée à la main.
 *
 *     node --test tests/js/mayotte-enfants.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { MajorationsPourEnfants } from "../../moteur/js/regimes.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));

/** Les majorations, la version de 2003 lue tous enfants confondus. */
function tousEnfantsConfondus() {
  const copie = structuredClone(paquet.versions_des_fiches);
  for (const version of copie.enfants_mayotte.versions) {
    if (version.id === "ordonnance_de_2002") {
      version.parametres.trimestres_d_education_par_beneficiaire = 7;
    }
  }
  return new MajorationsPourEnfants({ versions_des_fiches: copie });
}

const NES = ["1975-01-01", "1978-01-01", "1985-01-01"];

function trimestres(majorations, naissance, effet = "2010-02-01", naissances = NES) {
  return majorations.parEnfant("enfants_mayotte", "F", naissance, effet, naissances)
    ?.trimestres ?? 0;
}

test("lue par enfant, la fiche : trois enfants majeurs valent 3 × (1 + 7)", () => {
  const majorations = new MajorationsPourEnfants(paquet);
  assert.deepEqual(NES.map((jour) => trimestres(majorations, jour)), [8, 8, 8]);
});

test("lue tous enfants confondus : 1 + 7, puis 1, puis 1", () => {
  const majorations = tousEnfantsConfondus();
  assert.deepEqual(NES.map((jour) => trimestres(majorations, jour)), [8, 1, 1]);
});

test("tous enfants confondus : l'aîné de douze ans ne laisse qu'un trimestre au cadet", () => {
  // Au 1er février 2010, l'aîné, né le 1er janvier 1998, a douze ans :
  // 1 + 6 ; le cadet, né le 1er janvier 2000, dix ans : 1 + min(5, 7 − 6) = 2.
  const majorations = tousEnfantsConfondus();
  const nes = ["1998-01-01", "2000-01-01"];
  assert.deepEqual(nes.map((jour) => trimestres(majorations, jour, "2010-02-01", nes)), [7, 2]);
});

test("la lecture ne touche pas aux pensions de 1995 ni de 2015", () => {
  const majorations = tousEnfantsConfondus();
  assert.deepEqual(NES.map((jour) => trimestres(majorations, jour, "1995-02-01")), [4, 4, 4]);
  assert.deepEqual(NES.map((jour) => trimestres(majorations, jour, "2015-02-01")), [8, 8, 8]);
});
