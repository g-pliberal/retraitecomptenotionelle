/**
 * Le forfait des complémentaires libérales, au prorata de l'année incomplète,
 * dans les droits comme dans le compte.
 *
 * La CARCDSF : « L'année de l'affiliation, de la radiation ou de la cessation
 * d'activité, la cotisation forfaitaire et la cotisation proportionnelle sont
 * calculées au prorata du nombre réel de trimestres d'affiliation » (statuts
 * du régime complémentaire, article 10 ; arrêté du 13 avril 2011,
 * LEGIARTI000023910336, et statuts de décembre 2023) ; « Les points sont
 * attribués au prorata des cotisations versées ». Le compte (`compte.js`)
 * proratisait déjà le forfait ; le compteur des droits (`acquerir.js`) le
 * prenait entier l'année du départ, et la CARMF d'avant 1996 et la CARPIMKO
 * d'avant 2026, dont les points suivent aussi la cotisation, avec elle.
 *
 * Les attendus sont posés à la main : un départ au 1er juillet 2025 laisse
 * deux trimestres de 2025 ; le forfait de 2025 vaut 3 178,80 € à la CARCDSF
 * (mémento 2025 de la caisse, « 6 points ») et 2 312 € à la CARPIMKO (décret
 * n° 2025-1076) ; un revenu de 10 000 € reste sous la borne basse de la part
 * proportionnelle de l'une et de l'autre, qui n'appellent alors que le
 * forfait. 2025 : 1 589,40 € et 1 156 €. L'une et l'autre convertissent leur
 * cotisation en points au prix de l'année : à la CARCDSF, le forfait divisé
 * par ses six points (décret n° 50-28, article 2), 1 589,40 € à 529,80 €,
 * trois points ; à la CARPIMKO, « 8 points au titre de la cotisation
 * forfaitaire » de 1996 à 2025 (règlement de 2026, III, article 1er,
 * JORFARTI000054435915), soit 289 € le point, et 1 156 € en donnent quatre.
 *
 *     node --test tests/js/forfait-des-liberaux-annee-partielle.test.js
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

/** Les droits du départ au 1er juillet 2025. */
function droitsDuDepart(affiliation) {
  // Né le 1er janvier 1959, parti à 66 ans et demi : le 1er juillet 2025.
  const carriere = new Carriere({
    annee_naissance: 1959, sexe: "H", age_liquidation: 66.5, jour_naissance: 1,
    lignes: [2023, 2024, 2025].map((annee) => new AnneeCarriere({
      annee, affiliation, trimestres_valides: 4, revenu: 10_000,
    })),
  });
  assert.equal(carriere.anneeLiquidation, 2025);
  assert.equal(carriere.fractionAnneeLiquidation, 0.5);
  const coordination = coordonner(actuel, carriere);
  return acquerir(actuel, coordination, compter(actuel, coordination));
}

/** Les points de 2025 que les droits portent à ce régime. */
function pointsDuDepart(affiliation, code) {
  return droitsDuDepart(affiliation).points
    .filter(([regime, annee]) => regime === code && annee === 2025)
    .reduce((somme, [, , points]) => somme + points, 0);
}

test("la CARCDSF ne compte que deux trimestres du forfait de l'année du départ", () => {
  const points = pointsDuDepart("chirurgien_dentiste_ou_sage_femme", "carcdsf_complementaire");
  assert.ok(Math.abs(points - 1_589.40 / 529.80) < 1e-6, `${points}`);
});

test("la CARPIMKO ne compte que deux trimestres du forfait de l'année du départ", () => {
  const points = pointsDuDepart("auxiliaire_medical", "carpimko_complementaire");
  assert.ok(Math.abs(points - 4) < 1e-6, `${points}`);
});
