/**
 * Les annuités du chef d'exploitation agricole d'avant 1981 (action 131) :
 * quinze points au moins par annuité, chaque barème de ces années commençant
 * à quinze (décret n° 67-570, articles 3 et 4 ; décret n° 74-443, article
 * 1er), seize pour une pension prise depuis 1994 (R. 732-73), et une annuité de
 * plus en 1968, 1969 et 1970, égale à celle du barème (décret n° 68-571,
 * article 1er). Posé à la main, à 6 % de rendement et 3 € de valeur de
 * service : 100 € de cotisation valent 6 € (2 points), 1 000 € valent 60 €
 * (20 points) ; quinze points valent 45 €, seize 48 €.
 */

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  anneesDeLaMajorationDe1952A1972, pensionsDesAnneesAgricoles,
} from "../../moteur/js/droit/liquider.js";
import { DateMois } from "../../moteur/js/calendrier.js";

test("l'année de chef vaut au moins son plancher, et 1968 à 1970 une annuité de plus", () => {
  const annuites = new Map([
    [1952, [7.5, 7.5, false]],
    [1960, [15, 15, false]],
    [1961, [15, 15, false]],
    [1968, [15, 15, true]],
    [1969, [15, 15, true]],
    [1975, [15, 16, false]],
    [1970, [15, 16, true]],
  ]);
  const pensions = pensionsDesAnneesAgricoles([
    [1952, 100], [1960, 100], [1961, 1000], [1968, 100], [1969, 1000],
    [1975, 100], [1970, 100], [1980, 100],
  ], annuites, 0.06, 3.0);
  const attendu = new Map([
    [1952, 22.5], [1960, 45], [1961, 60], [1968, 90], [1969, 120],
    [1975, 48], [1970, 48 + 45], [1980, 6],
  ]);
  for (const [annee, pension] of attendu) {
    assert.ok(Math.abs(pensions.get(annee) - pension) < 1e-9, `${annee} : ${pensions.get(annee)}`);
  }
});

test("avant mai 2005, la majoration écarte les années des annuités supplémentaires", () => {
  const annuites = new Map([[1968, [15, 16, true]], [1971, [15, 16, false]]]);
  assert.deepEqual(anneesDeLaMajorationDe1952A1972([1967, 1968, 1971], annuites,
    new DateMois(1995, 2)), [1967, 1971]);
  assert.deepEqual(anneesDeLaMajorationDe1952A1972([1967, 1968, 1971], annuites,
    new DateMois(2005, 5)), [1967, 1968, 1971]);
});
