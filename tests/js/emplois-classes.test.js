/**
 * Le premier mois où la pension d'un emploi classé de la fonction publique
 * s'ouvre (`departs.ouvertureDe`), quand l'agent est parti avant l'âge, et la
 * durée requise (`ouvrir.dureeRequise`) de qui n'a pas dit son départ.
 *
 *     node --test tests/js/emplois-classes.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { ouvertureDe } from "../../moteur/js/droit/departs.js";
import { dureeRequise } from "../../moteur/js/droit/ouvrir.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const simulateur = new Simulateur(
  JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8")), { ...PARAMETRES_DEFAUT });

test("le policier parti à quarante-sept ans en 1987 attend l'âge de la catégorie B", () => {
  // Vingt-cinq ans de police : l'âge minoré, cinquante ans, ne va qu'aux
  // « personnels des services actifs » à cinq ans au plus de leur limite d'âge
  // (loi n° 57-444, article 2) ; radié avant, il a cinquante-cinq ans (L. 24).
  const carriere = simulateur.carriereSimple({
    sexe: "H", niveau_salaire: 1.0, annee_naissance: 1940, mois_naissance: 1, jour_naissance: 15,
    affiliation: "policier", age_debut: 22, age_liquidation: 47,
  });
  const { annee, mois } = ouvertureDe(
    simulateur.scenarioActuel, carriere, new Set(["fonction_publique_etat"]));
  assert.deepEqual([annee, mois], [1995, 2]);
});

/** La carrière de police d'un assuré né en 1965, de ses vingt-deux ans, sans départ. */
function policeSansDepart(sexe, enfants) {
  const { annee_naissance, mois_naissance, jour_naissance, lignes } = simulateur.carriereSimple({
    sexe, niveau_salaire: 1.0, annee_naissance: 1965, mois_naissance: 1, jour_naissance: 15,
    affiliation: "policier", age_debut: 22, age_liquidation: 57,
  });
  return new Carriere({
    annee_naissance, mois_naissance, jour_naissance, sexe, lignes: [...lignes],
    age_liquidation: null, nombre_enfants: enfants.length,
    naissances_enfants: enfants,
  });
}

test("le policier sans départ déclaré a la durée de l'année où son droit s'ouvre", () => {
  const moteur = simulateur.scenarioActuel;
  const periode = moteur.catalogue.obtenir("fonction_publique_etat").aLaDate("2026-01-01");
  const requise = (carriere) => dureeRequise(moteur, periode, carriere)[0];
  // Cinquante-deux ans en 2017, et « la durée […] exigée des fonctionnaires atteignant »
  // soixante ans cette année-là (L. 13, III), nés en 1957 : 166 trimestres (décret
  // n° 2013-1155, article 1).
  assert.equal(requise(policeSansDepart("H", [])), 166);
  // Mère de trois enfants, à moins de cinq ans de ses cinquante ans au 1er janvier 2011 :
  // la durée de l'année de ses quinze ans de services, 2002, avant la loi de 2003 : 150.
  assert.equal(requise(policeSansDepart("F", ["1990-03", "1992-03", "1994-03"])), 150);
});
