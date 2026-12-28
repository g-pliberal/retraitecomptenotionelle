// Rejoue une carrière d'un fichier d'écarts et montre ce que le moteur en fait. Usage : node un.mjs <fichier> <rang>
import { readFileSync } from "node:fs";
const D = new URL("./moteur/js/", import.meta.url);
const { Contexte } = await import(new URL("contexte.js", D));
const paquet = JSON.parse(readFileSync(new URL("./moteur/donnees.json", import.meta.url), "utf8"));
const e = JSON.parse(readFileSync(process.argv[2]))[Number(process.argv[3])];
const simulateur = new Contexte(paquet).simulateur();
globalThis.journalDuMinimum = [];
const options = { ...e.options, interruptions: new Map(e.options.interruptions) };
const r = simulateur.scenarioActuel.calculer(simulateur.carriereParcours(options));
for (const j of globalThis.journalDuMinimum) {
  console.log("nature", j.nature, "servies", j.servies, "au plafond", j.serviesAuPlafond, "plafond annuel", j.plafond, "mensuel", (j.plafond / 12).toFixed(2));
  const entier = j.servi.entierDuMinimum ?? j.servi;
  for (const [nom, x] of [["avant", { regimes: j.pensionsAvant, avantages: [] }], ["entier", entier], ["servi", j.servi]]) {
    console.log("--", nom, x.total?.toFixed(2));
    for (const p of x.regimes) if (p.montant > 0) console.log("   ", p.regime.padEnd(26), p.montant.toFixed(2).padStart(10), "hors", (p.hors_ecretement ?? 0).toFixed(2), " ", String(p.detail).slice(0, 230));
    for (const a of x.avantages) console.log("   +", a.code, a.montant.toFixed(2), JSON.stringify(a.par_regime ?? null)?.slice(0, 260));
  }
  console.log("minimumEcrete", j.servi.minimumEcrete);
}
