/**
 * Le minimum contributif, écrit en Catala (`catala/minimum_contributif/`) et compilé, tel que
 * le moteur l'appelle (`moteur/js/droit/minimum.js`).
 *
 * Trois sources : les exemples publiés par la Cnav ; les textes, chiffrés à la main ; et les
 * résultats du calcul que la version Catala a remplacé le 28 décembre 2026, figés dans
 * `ancien-minimum.json` sur des appels tirés de sept mille carrières. Aucun script ne refait
 * ce fichier : il garde ce que l'ancien calcul rendait, et, sous `corriges`, là où il
 * s'écartait d'un texte, ce qu'il rendait et ce que le texte demande.
 *
 *     node --test tests/js/minimum-catala.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import regle from "../../moteur/js/droit/minimum-compile.js";
import {
  dureesDesParts, majorationsDesCultes, minimumContributif, minimumProratise,
} from "../../moteur/js/droit/minimum.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const lire = (...chemin) => JSON.parse(readFileSync(join(RACINE, ...chemin), "utf8"));
const { figes, corriges } = lire("tests", "js", "ancien-minimum.json");

const proche = (valeur, attendu, tolerance, message) => assert.ok(
  Math.abs(valeur - attendu) <= tolerance + 1e-9, `${message} : ${valeur} au lieu de ${attendu}`);

/** Ce que chaque règle compilée rend, en euros : les compléments, ou ce que chacun sert. */
const RENDUS = {
  minimum: (r) => [r[2] / 100], avant1983: (r) => [r[1] / 100], avant1973: (r) => [r[1] / 100],
  proratise: (r) => [r[1] / 100], cultes: (r) => [(r[0] + r[4]) / 100],
  cumul: (r) => r.map((x) => x / 100), reduit: (r) => [r[0] / 100], parts: (r) => r,
};

for (const [nom, cas] of Object.entries(figes)) {
  test(`les résultats de l'ancien calcul : ${nom}`, () => {
    assert.ok(cas.length > 30);
    for (const [entree, attendus] of cas) {
      const rendus = RENDUS[nom](regle[nom](entree));
      // Trois centimes par an : la Cnav tronque chaque part au centime, l'ancien calcul non.
      attendus.forEach((attendu, rang) => proche(
        rendus[rang], attendu, 0.031, JSON.stringify(entree)));
    }
  });
}

test("là où l'ancien calcul s'écartait d'un texte, le texte est suivi", () => {
  for (const { regle: nom, cas, ancien, attendu, texte } of corriges) {
    const [rendu] = RENDUS[nom](regle[nom](cas));
    proche(rendu, attendu, 0.005, texte);
    assert.ok(Math.abs(rendu - ancien) > 0.03, texte);
  }
});

/** Le minimum dû, sans la pension, pour un assuré né en 1945, 160 requis, sur 154. */
const du = ([dureeRegime, cotiseeRegime, autres, cotiseeAutres], plus = {}) => minimumContributif({
  date: [2005, 7], dureeRegime, cotiseeRegime, dureeTousRegimes: dureeRegime + autres,
  cotiseeTousRegimes: cotiseeRegime + cotiseeAutres,
  cotisesDuSeuil: cotiseeRegime + cotiseeAutres, requis: 160, maximum: 154, pension: 0,
  montants: [6641.28, 6840.51], ...plus });

test("les exemples de la circulaire Cnav 2005/30, points 511 à 513", () => {
  for (const [durees, attendu] of [
    [[162, 156, 0, 0], 6840.51], [[140, 140, 0, 0], 6218.63], [[140, 40, 0, 0], 6089.26],
    [[100, 90, 56, 54], 4428.94], [[60, 50, 140, 130], 2052.14], [[142, 110, 30, 30], 5632.43],
  ]) {
    proche(du(durees).du, attendu, 0.03, durees.join("/"));
  }
});

test("la circulaire Cnav 2009/17 : 120 trimestres cotisés ouvrent la majoration", () => {
  const en2009 = { date: [2009, 4], montants: [584.48, 638.68] };
  const ouverte = du([100, 90, 56, 54], { ...en2009, requis: 161, maximum: 161 });
  assert.equal(ouverte.majoree, true);
  proche(ouverte.du, 393.32, 0.01, "point 22, polypensionné");
  const fermee = du([150, 118, 0, 0], { ...en2009, maximum: 152 });
  assert.equal(fermee.majoree, false);
  proche(fermee.du, 576.78, 0.01, "point 22, 118 trimestres");
});

test("de janvier 2004 à juin 2005, le minimum majoré à tous (lettre du 25 mars 2004)", () => {
  const en2004 = { date: [2004, 1], maximum: 152, montants: [6511.06, 6706.39] };
  proche(du([140, 40, 0, 0], en2004).du, 6706.39 * 140 / 152, 0.01, "un seul régime");
  proche(du([60, 10, 140, 130], en2004).du, 6706.39 * 60 / 200, 0.01, "deux régimes");
});

test("la surcote s'ajoute au minimum depuis avril 2009 (circulaire Cnav 2018/4, 3.4)", () => {
  const avec = (date, pension, surcote, minimum) => minimumContributif({ date,
    dureeRegime: 160, dureeTousRegimes: 160, cotiseeRegime: 160, cotiseeTousRegimes: 160,
    cotisesDuSeuil: 160, requis: 160, maximum: 160, pension, surcote: pension * surcote,
    montants: [minimum, minimum] }).complement;
  proche(621 * 1.025 + avec([2009, 10], 621, 0.025, 645.07), 660.59, 0.01, "octobre 2009");
  proche(621 * 1.015 + avec([2008, 1], 621, 0.015, 633.61), 633.61, 0.01, "janvier 2008");
  proche(600 * 1.0375 + avec([2017, 1], 600, 0.0375, 693.51), 716.01, 0.01, "janvier 2017");
  assert.equal(avec([2009, 10], 700, 0.025, 645.07), 0);
  assert.equal(avec([2008, 1], 630, 0.015, 633.61), 0);
});

/**
 * En janvier 2008, la majoration pour handicap entre dans la pension comparée : L. 351-10 ne
 * l'ajoute au minimum que depuis le 1er avril 2009 (LEGIARTI000019959492).
 */
test("la majoration pour handicap ne s'ajoute au minimum que depuis avril 2009", () => {
  const complement = (date) => minimumContributif({ date, dureeRegime: 160,
    dureeTousRegimes: 160, cotiseeRegime: 160, cotiseeTousRegimes: 160, cotisesDuSeuil: 160,
    requis: 160, maximum: 154, pension: 6000, handicap: 1000,
    montants: [6955.41, 7603.41] }).complement;
  proche(complement([2008, 1]), 603.41, 0.005, "janvier 2008");
  proche(complement([2009, 4]), 1603.41, 0.005, "avril 2009");
});

/** Circulaires Cnav 2004/8 (point 4241) et 2005/36 (points 331, 3331, 3332), sur 9 000 € et 11 000 €. */
test("les exemples d'une pension proratisée avec des périodes à l'étranger", () => {
  for (const [date, maximum, dureeTotale, cotiseeTotale, dureeRegime, cotiseeRegime, attendu] of [
    [[2003, 12], 152, 155, 155, 140, 140, 9000 * 140 / 152],
    [[2005, 10], 154, 100, 80, 40, 30, 9000 * 40 / 154 + 2000 * 80 / 154 * 40 / 100],
    [[2005, 10], 154, 157, 156, 135, 134, 9000 * 135 / 154 + 2000 * 134 / 154],
    [[2005, 10], 154, 176, 154, 36, 30, 9000 * 36 / 176 + 2000 * 36 / 176],
  ]) {
    proche(minimumProratise({ date, maximum, dureeTotale, cotiseeTotale, dureeRegime,
      cotiseeRegime, requis: 160, montants: [9000, 11000] }).du, attendu, 0.02,
    `${dureeRegime} sur ${dureeTotale}`);
  }
});

test("la part d'un régime spécial s'arrête à la durée maximale (circulaire Cnav 2007/3)", () => {
  assert.deepEqual(dureesDesParts(144, 156, [[36, 36]]), [[12, 12]]);
  assert.deepEqual(dureesDesParts(163, 156, [[20, 20]]), [[0, 0]]);
  assert.deepEqual(dureesDesParts(101, 150, [[40, 40], [40, 20]]), [[25, 25], [24, 20]]);
  // Circulaire Cnav n° 79/76 : le « nombre entier le plus proche » de 16,39, 16,39 et 17,21.
  assert.deepEqual(dureesDesParts(100, 150, [[20, 0], [20, 0], [21, 0]]),
    [[16, 0], [16, 0], [17, 0]]);
  assert.deepEqual(dureesDesParts(150, 150, []), []);
});

/** Décret n° 2006-1325, article 2, V : 20 % de l'écart né en 1939, un cinquième de plus par an. */
test("la part de l'écart des cultes monte avec la génération", () => {
  const part = (naissance) => majorationsDesCultes({ date: [2008, 1], naissance,
    tauxPlein: true, cotisesDuSeuil: 0, maximum: 150, avant1979: 0, cotises1979A1997: 150,
    forfait: 4000, montants: [6000, 7000] }).cotisee.montant / 3000;
  assert.deepEqual([1937, 1938, 1939, 1940, 1941, 1942, 1943, 1944].map(part),
    [0, 0, 0.2, 0.4, 0.6, 0.8, 1, 1]);
});

const paquet = lire("moteur", "donnees.json");
const macro = new DonneesMacro(paquet);
const moteur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT }).scenarioActuel;

/**
 * Le V d'avant 2010 prend le forfait et le minimum « en vigueur au 1er janvier de chaque
 * année » : né en septembre 1943, le ministre du culte parti en octobre 2008 les a de janvier,
 * non ceux que la revalorisation de septembre a portés plus haut.
 */
test("jusqu'en janvier 2010, la majoration des cultes suit les montants du 1er janvier", () => {
  const servie = moteur.calculer(Carriere.depuisProfil({ macro, annee_naissance: 1943,
    mois_naissance: 9, sexe: "H", affiliation: "ministre_du_culte", age_debut: 36,
    age_liquidation: 65, niveau_salaire: 0.3 }));
  const { detail } = servie.pensions_par_regime.find(({ regime }) => regime === "cavimac");
  const [, montant, trimestres] = detail.match(
    / \+ ([\d,.]+) € pour (\d+) trimestres cotisés de 1979 à 1997/);
  const [, majore] = moteur.minimumContributif.valeurs(2008, 1);
  const [forfait] = moteur.maximumDesCultes.valeur(2008, 1);
  const proratisation = Number(detail.match(/ × \d+\/(\d+)/g).at(-1).split("/")[1]);
  proche(Number(montant.replaceAll(",", "")),
    (majore - forfait) * trimestres / proratisation, 0.02, detail);
});
