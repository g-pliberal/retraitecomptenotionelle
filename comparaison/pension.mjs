// La pension du scénario 1 d'une carrière, régime par régime, sur une racine donnée.
//   node pension.mjs <racine> '<json des options de carriereParcours>'
import { readFileSync } from "node:fs";
import { join } from "node:path";
const racine = process.argv[2];
const options = JSON.parse(process.argv[3]);
const { Contexte } = await import(join(racine, "moteur/js/contexte.js"));
const paquet = JSON.parse(readFileSync(join(racine, "moteur/donnees.json"), "utf8"));
const simulateur = new Contexte(paquet).simulateur();
const carriere = simulateur.carriereParcours(options);
const depart = simulateur.echeancier(carriere).auDepart;
const parRegime = depart.pensions_par_regime.filter((p) => p.montant > 0 || p.regime === "regime_general")
  .map((p) => `${p.regime}=${p.montant.toFixed(2)} [${p.detail}]`);
console.log(`total ${Number(depart.pension_annuelle).toFixed(2)} | ${parRegime.join(" ; ")}`);
if (process.argv[4]) console.log(JSON.stringify(depart, null, 1).slice(0, Number(process.argv[4])));
