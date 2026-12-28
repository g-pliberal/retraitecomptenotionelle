import { createRequire } from "node:module";
const t0 = performance.now();
createRequire(import.meta.url)("./regle.js");
const t1 = performance.now();
const { minimum, cumul } = globalThis.regleCatala;
// fiche service-public / R467 : petit contrôle
const cas = [2026, 1, 1, 1, 170, 170, 170, 170, 0, 170, 0, 0, 170, 170, 800000, 0, 0, 0, 1, 0, 0];
console.log(minimum(cas));
const t2 = performance.now();
let n = 0;
for (let i = 0; i < 20000; i += 1) { cas[14] = 600000 + i; n += minimum(cas)[9]; }
const t3 = performance.now();
console.log("chargement", (t1 - t0).toFixed(1), "ms ; un appel", ((t3 - t2) / 20000 * 1000).toFixed(1), "µs");
console.log(cumul([[80, 1, 34000, 116270, 59341], [40, 2, 20000, 116270, 29670], [32, 3, 20000, 116270, 23736]], []));
