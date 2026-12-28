/**
 * L'année où un régime devient obligatoire en cours d'année
 * (`obligatoire_depuis`) ne cotise que depuis ce jour : l'ASV des médecins,
 * « à compter du 1er juillet 1972 », qui n'appelle pour 1972 qu'un semestre
 * (CARMF, rapport du directeur de 2012, p. 65 et 66) ; celle des auxiliaires
 * médicaux, le 1er juillet 1975 (décret n° 75-891), et des directeurs de
 * laboratoire, le 1er juillet 1981 (décret n° 81-1046).
 *
 * Les attendus sont comptés sur le calendrier : les mois d'exercice qui
 * tombent de juillet à décembre. L'année où l'exercice commence, ses mois sont
 * les derniers de l'année ; celle où il cesse, les premiers.
 *
 *     node --test tests/js/regime-obligatoire-en-cours-d-annee.test.js
 */

import assert from "node:assert/strict";
import { test } from "node:test";

import { partDepuis } from "../../moteur/js/droit/acquerir.js";

/** Les mois cotisés depuis juillet, pour des mois d'exercice dans l'année. */
const depuisJuillet = (mois, avant, apres) => Math.round(partDepuis(mois / 12, avant, apres, 7) * 12);

test("l'année entière ne cotise que son second semestre", () => {
  assert.equal(depuisJuillet(12, true, true), 6);
  assert.equal(depuisJuillet(12, false, true), 6);
});

test("installé avant juillet, le second semestre ; après, ses mois", () => {
  assert.equal(depuisJuillet(10, false, true), 6); // depuis mars
  assert.equal(depuisJuillet(7, false, true), 6); // depuis juin
  assert.equal(depuisJuillet(4, false, true), 4); // depuis septembre
});

test("qui cesse avant juillet ne doit rien ; après, ses mois depuis juillet", () => {
  assert.equal(depuisJuillet(6, true, false), 0); // jusqu'en juin
  assert.equal(depuisJuillet(5, true, false), 0); // jusqu'en mai
  assert.equal(depuisJuillet(9, true, false), 3); // jusqu'en septembre
});
