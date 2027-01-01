/**
 * La courbe de survie que la page Simuler lit est celle du diviseur.
 *
 * Elle dit combien de ceux qui partent sont encore en vie à tel âge, « d'après
 * la même table » que celle qui a divisé le capital, et combien de temps les
 * comptes auront une pension à payer (« vraiment payé »). Un diviseur sans
 * avance EST la somme de cette courbe : elle doit le rendre, quels que soient la
 * table, la population et l'âge du départ. Du 21 septembre au 31 décembre 2026,
 * le diviseur suivait le niveau de vie et la courbe non : elle lisait la
 * population générale, sur la table d'une seule année.
 *
 *     node --test tests/js/courbe-du-diviseur.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Contexte } from "../../moteur/js/contexte.js";
import { diviseurDeCourbe } from "../../moteur/js/conversion.js";
import { courbeDeSurvie, financements } from "../../moteur/js/pages.js";
import { Saisie } from "../../moteur/js/saisie.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const contexte = new Contexte(
  JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8")));

const BASE = {
  unite_revenu: "moyen", naissance: "1975-01-01", debut: "1996-01-01", salaire: "1",
  liquidation: "2039-01-01", statut: "salarie_prive_non_cadre", sexe: "F",
};

for (const [nom, reglage] of [
  ["au réglage du site", {}],
  ["au Smic", { salaire: "0.45" }],
  ["pour un cadre, parti en cours d'année", { salaire: "2", liquidation: "2039-07-01" }],
  ["sous la table commune", { population: "commune" }],
  ["sous une population imposée", { population: "fonctionnaires_civils_etat" }],
  ["sous une table par sexe", { table: "par_sexe" }],
  ["sous une table par sexe, commune à tous", { table: "par_sexe", population: "commune" }],
  ["sous l'espérance de vie haute", { esperance_vie: "haute" }],
]) {
  test(`la courbe de survie rend le diviseur, ${nom}`, () => {
    const comparaison = contexte.simuler(Saisie.depuisRequete({ ...BASE, ...reglage }));
    for (const cle of ["notionnel_retroactif", "notionnel_liberal"]) {
      const { conversion } = comparaison[cle];
      const courbe = courbeDeSurvie(contexte, comparaison.carriereDe(cle), conversion.table,
        comparaison.parametres);
      assert.equal(diviseurDeCourbe(courbe), conversion.diviseur, `${cle} : ${conversion.table}`);
    }
  });
}

test("ce que les comptes paieront d'une pension ne dépend pas du diviseur, mais de qui la touche", () => {
  // Qui vit encore est un fait, le diviseur une règle : le même pour tous, ou
  // selon le niveau de vie, il ne change rien aux années où le système actuel
  // aura une pension à payer. Un cadre les compte plus loin qu'un salarié au
  // Smic, et la part payée baisse avec les années.
  const paye = (champs) => financements(contexte,
    contexte.simuler(Saisie.depuisRequete({ ...BASE, ...champs }))).actuel.coefficient;
  for (const salaire of ["0.45", "2"]) {
    const [defaut, ...autres] = ["selon_le_systeme", "niveau_de_vie", "commune"]
      .map((population) => paye({ salaire, population }));
    for (const autre of autres) assert.equal(autre, defaut, `à ${salaire} fois le salaire moyen`);
  }
  assert.ok(paye({ salaire: "2" }) < paye({ salaire: "0.45" }));
});
