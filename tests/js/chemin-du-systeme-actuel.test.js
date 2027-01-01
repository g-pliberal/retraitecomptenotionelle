/**
 * CE QUE LE SYSTÈME ACTUEL VERSE, UNE ANNÉE APRÈS L'AUTRE
 * (`cheminDuSystemeActuel`, cycle-de-vie.js) : la courbe que la page Simuler
 * pose à côté de celle de la proposition (`cheminDeLaProposition`,
 * revalorisation.js), pour montrer la pension d'un retraité autrement que par
 * un seul montant (action 186).
 *
 * Les attendus se posent à la main : une pension servie suit les prix (L. 161-23-1
 * du code de la sécurité sociale), l'ASPA complète les ressources jusqu'à son
 * plafond, 1 043,59 € par mois pour une personne seule au 1er janvier 2026,
 * que les prix mènent aussi (L. 816-2), et ne se sert qu'à partir de 65 ans.
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { cheminDuSystemeActuel } from "../../moteur/js/cycle-de-vie.js";
import { cheminDeLaProposition } from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8"));
const simulateur = new Simulateur(paquet, PARAMETRES_DEFAUT);
const { macro } = simulateur;
const ASPA_2026 = 12 * 1043.59;

const proche = (lu, attendu, message) => assert.ok(
  Math.abs(lu - attendu) <= Math.max(0.01, 1e-9 * Math.abs(attendu)),
  `${message} : ${lu} au lieu de ${attendu}`);
const simple = (champs) => simulateur.simuler(simulateur.carriereSimple({
  sexe: "F", affiliation: "salarie_prive_non_cadre", age_debut: 20, niveau_salaire: 1.0, ...champs,
}));
const annees = (chemin) => chemin.map(({ annee }) => annee);
const de = (premiere, derniere) => Array.from(
  { length: derniere - premiere + 1 }, (_, rang) => premiere + rang);

test("du départ à venir, la pension affichée suit les prix", () => {
  const comparaison = simple({ annee_naissance: 1964, age_liquidation: 64 });
  const depart = comparaison.carriere.anneeLiquidation;
  const chemin = cheminDuSystemeActuel(simulateur, comparaison, 2059);
  assert.deepEqual(annees(chemin), de(depart, 2059));
  for (const { annee, pension, minimum } of chemin) {
    proche(pension, comparaison.actuel.pension_annuelle * macro.coefficientPrix(depart, annee),
      String(annee));
    assert.equal(minimum, 0.0);
  }
});

test("d'un retraité, la pension d'aujourd'hui suit les prix, de la bascule où la proposition commence", () => {
  const comparaison = simple({ annee_naissance: 1950, age_liquidation: 62 });
  const chemin = cheminDuSystemeActuel(simulateur, comparaison, 2045);
  assert.deepEqual(annees(chemin), de(2026, 2045));
  assert.deepEqual(annees(chemin), annees(cheminDeLaProposition(simulateur, comparaison, 2045)));
  const { pension_annuelle: aujourdhui } = comparaison.aujourd_hui.actuel;
  for (const { annee, pension } of chemin) {
    proche(pension, aujourdhui * macro.coefficientPrix(2026, annee), String(annee));
  }
});

test("le minimum vieillesse la complète jusqu'à son plafond, à partir de soixante-cinq ans", () => {
  // Née en 1962, partie à soixante-trois ans en 2025 après dix ans à la moitié du
  // salaire moyen : 259 € par mois, et rien de plus avant 2027.
  const comparaison = simple({
    annee_naissance: 1962, age_debut: 53, age_liquidation: 63, niveau_salaire: 0.5,
  });
  const chemin = new Map(cheminDuSystemeActuel(simulateur, comparaison, 2057)
    .map((ligne) => [ligne.annee, ligne]));
  assert.equal(chemin.get(2026).minimum, 0.0);
  assert.ok(chemin.get(2026).pension < 12 * 300);
  for (const annee of [2027, 2034, 2057]) {
    const { pension, minimum } = chemin.get(annee);
    proche(pension + minimum, ASPA_2026 * macro.coefficientPrix(2026, annee), String(annee));
  }
});

test("partie avec l'allocation, son premier point est le montant affiché", () => {
  const comparaison = simple({
    annee_naissance: 1963, age_debut: 50, age_liquidation: 66, niveau_salaire: 0.5,
  });
  const [premier] = cheminDuSystemeActuel(simulateur, comparaison, 2030);
  assert.ok(premier.minimum > 0.0);
  proche(premier.pension + premier.minimum, comparaison.actuel.pension_annuelle, "au départ");
});
