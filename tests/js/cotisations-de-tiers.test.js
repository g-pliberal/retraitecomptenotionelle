/**
 * Ce qu'un tiers cotise pour qui ne travaille pas entre au compte : la branche famille pour
 * le parent au foyer (R. 381-3), le fonds de solidarité vieillesse pour le chômeur et le malade
 * (R. 135-16, R. 135-16-3 ; `legislation/cotisations_de_tiers.csv`, action 199). Décision du
 * 1er janvier 2027 : une cotisation compte, « quel que soit le payeur ».
 *
 * Chaque valeur attendue est posée à la main, du taux cumulé du régime général (D. 242-4) et
 * de l'assiette du texte :
 * - 2006 : 1 357,07 € par mois pour le parent au foyer (Cnav), 16,65 %, dont 6,75 à l'assuré ;
 * - 2010 : 90 % de 169 heures par mois à 8,86 €, 16,65 % ;
 * - 2016 : 90 % de 1 820 heures à 9,67 €, 17,65 %, dont 7,25 à l'assuré ;
 * - 2015 : pour le malade, 1 680 heures à 9,61 €, 17,45 %, dont 7,15 à l'assuré.
 *
 *     node --test tests/js/cotisations-de-tiers.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(
  join(RACINE, "moteur", "donnees.json"), "utf8"));
const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });

const ASSURE = "notionnel_retroactif";
const TOTAL = "notionnel_retroactif_employeur";
const PROPOSITION = "notionnel_liberal";

const proche = (lu, attendu, message, ecart = 0.01) => assert.ok(
  Math.abs(lu - attendu) <= ecart, `${message} : ${lu} au lieu de ${attendu}`);

/** Née en 1975, salariée depuis 1996, sans travail pour `motif` les années dites. */
const comparer = (motif, annees, plus = {}) => simulateur.simuler(simulateur.carriereSimple({
  sexe: "F", annee_naissance: 1975, affiliation: "salarie_prive_non_cadre", age_debut: 21,
  age_liquidation: 64, niveau_salaire: 1.0,
  interruptions: new Map(annees.map((annee) => [annee, motif])), ...plus }));

/** Ce que le régime général a reçu cette année-là au compte d'un scénario. */
const recu = (comparaison, scenario, annee, regime = "regime_general") => new Map(
  comparaison[scenario].compte.cotisations.find((l) => l.annee === annee).par_regime)
  .get(regime) ?? 0.0;

test("la branche famille cotise pour le parent au foyer", () => {
  const foyer = comparer("education_enfant", [2005, 2006, 2007], { nombre_enfants: 2 });
  const assiette = 12 * 1357.07;
  proche(recu(foyer, TOTAL, 2006), 0.1665 * assiette, "les deux parts");
  proche(recu(foyer, ASSURE, 2006), 0.0675 * assiette, "la part de l'assuré");
});

test("le fonds de solidarité vieillesse cotise pour le chômeur, avec ou sans allocation", () => {
  for (const motif of ["chomage_indemnise", "chomage_solidarite", "chomage_non_indemnise"]) {
    const chomeur = comparer(motif, [2010]);
    proche(recu(chomeur, TOTAL, 2010), 0.1665 * 0.9 * 169 * 12 * 8.86, motif);
    proche(recu(chomeur, ASSURE, 2010), 0.0675 * 0.9 * 169 * 12 * 8.86, motif);
    proche(recu(comparer(motif, [2016]), TOTAL, 2016), 0.1765 * 0.9 * 1820 * 9.67, motif);
  }
});

test("il ne cotise pour le malade que depuis juillet 2010", () => {
  proche(recu(comparer("maladie", [2015]), TOTAL, 2015), 0.1745 * 1680 * 9.61, "2015");
  proche(recu(comparer("maladie", [2015]), ASSURE, 2015), 0.0715 * 1680 * 9.61, "2015");
  proche(recu(comparer("maladie", [2010]), TOTAL, 2010), 0.1665 * 840 * 8.86, "six mois de 2010");
  proche(recu(comparer("maladie", [2009]), TOTAL, 2009), 0.0, "2009");
});

test("avant que quelqu'un ne cotise, l'année reste vide", () => {
  const ne = { annee_naissance: 1955 };
  proche(recu(comparer("chomage_indemnise", [1990], ne), TOTAL, 1990), 0.0, "1990");
  const mere = { ...ne, nombre_enfants: 2 };
  assert.ok(recu(comparer("education_enfant", [1980], mere), TOTAL, 1980) > 0.0);
  proche(recu(comparer("education_enfant", [1980], { ...mere, sexe: "H" }), TOTAL, 1980), 0.0,
    "un père, avant 1985");
});

test("la cotisation va au régime de base de l'assuré, et à lui seul s'il est nommé", () => {
  const agricole = comparer("chomage_indemnise", [2010], { affiliation: "salarie_agricole" });
  proche(recu(agricole, TOTAL, 2010, "msa_salaries"), 0.1665 * 0.9 * 169 * 12 * 8.86, "agricole");
  const agent = comparer("maladie", [2015], { affiliation: "fonctionnaire_etat" });
  assert.equal(agent[TOTAL].compte.cotisations.find((l) => l.annee === 2015).verse_par_un_tiers,
    0.0, "aucun texte ne fait cotiser le fonds pour le fonctionnaire malade");
});

test("la proposition compte ces années au taux unique après la bascule", () => {
  const foyer = comparer("education_enfant", [2030, 2031], { annee_naissance: 1995,
    nombre_enfants: 2 });
  const assiette = simulateur.macro.revenuAvpf(2030);
  proche(recu(foyer, PROPOSITION, 2030, "regime_unifie"), 0.18 * assiette, "18 %");
  assert.equal(foyer[PROPOSITION].compte.cotisations.find((l) => l.annee === 2030)
    .assiette_unique, 0.0, "les 5 % capitalisés ne se prennent que sur ce qu'on gagne");
});
