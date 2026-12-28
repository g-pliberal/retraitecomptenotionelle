// Les fonctions du moteur contre la règle Catala, sur un tirage au hasard : le minimum dû et
// le complément, une pension à la fois. Usage : node fonctions.mjs <dépôt> <nombre> [graine]
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
const [racine, combien = "20000", graine = "1"] = process.argv.slice(2);
const js = (f) => import(pathToFileURL(join(racine, "moteur/js", f)));
const R = await js("regimes.js");
const C = await js("droit/completer.js");
const paquet = JSON.parse(readFileSync(join(racine, "moteur/donnees.json"), "utf8"));
createRequire(import.meta.url)("../js/regle.js");
const { minimum } = globalThis.regleCatala;
const mc = new R.MinimumContributif(paquet, { coefficientSmic: () => 1, coefficientPrix: () => 1 });
let etat = Number(graine);
const hasard = () => { etat = (etat * 1103515245 + 12345) % 2147483648; return etat / 2147483648; };
const entre = (a, b) => a + Math.floor(hasard() * (b - a + 1));
const ecarts = []; let pire = 0; const parPeriode = new Map();
for (let k = 0; k < Number(combien); k += 1) {
  const annee = entre(1983, 2026), mois = entre(annee === 1983 ? 4 : 1, 12);
  const date = `${annee}-${String(mois).padStart(2, "0")}-01`;
  const regle = mc.regle(date);
  const [base, majore] = mc.valeurs(annee, mois);
  const requise = annee < 1994 ? 150 : entre(150, 172);
  const maximale = annee < 2004 ? 150 : entre(150, requise);
  const vReg = entre(1, 200), autres = hasard() < 0.4 ? 0 : entre(0, 120);
  const cReg = entre(0, vReg), cAutres = entre(0, autres);
  const place = Math.min(vReg - cReg, 40);
  const pa = hasard() < 0.5 ? 0 : entre(0, place);          // AVPF ou AVA, comprise dans les validés
  const cSeuil = Math.max(0, cReg + cAutres - (hasard() < 0.3 ? entre(0, 12) : 0));
  const tauxPlein = hasard() < 0.95;
  const nue = entre(1, 1400000) / 100, sur = hasard() < 0.6 ? 0 : entre(1, 20) * 0.0125;
  const surcoteC = Math.round(nue * sur * 100);
  // moteur
  const avpf = Math.min(regle.plafond_avpf ?? 0, pa);
  const majoree = C.majorationOuverte(regle, cSeuil + avpf);
  const eligible = { indice: 0, tauxPlein, surcote: 1 + sur, dureeRegime: vReg, cotiseeRegime: cReg,
    proratisation: maximale, requis: requise, prorataAssurance: Math.min(1, vReg / maximale),
    prorataCotise: Math.min(cReg, maximale) / maximale, dureeTousRegimes: vReg + autres,
    cotiseeTousRegimes: cReg + cAutres, porteAvpf: true };
  const plancher = C.plancherDuRegime(C.selonLaRegle(eligible, regle, avpf), base, majore, majoree,
    regle.duree_tous_regimes);
  const complement = tauxPlein ? C.complementMinimum(nue, plancher, 1 + sur, [annee, mois]) : 0;
  // Catala
  const r = minimum([annee, mois, 1, tauxPlein ? 1 : 0, vReg, vReg + autres, cReg, cReg + cAutres, pa,
    cSeuil, pa, 0, requise, maximale, Math.round(nue * 100), surcoteC, 0, 0, 1, 0, 0]);
  const dMin = plancher - r[4] / 100, dComp = complement - r[5] / 100;
  const ecart = Math.max(Math.abs(dMin), Math.abs(dComp));
  const periode = date < "2004-01-01" ? "1983-2003" : date < "2005-07-01" ? "2004-06/2005"
    : date < "2009-04-01" ? "07/2005-03/2009" : date < "2012-01-01" ? "04/2009-2011"
      : date < "2023-09-01" ? "2012-08/2023" : "09/2023-2026";
  const p = parPeriode.get(periode) ?? { cas: 0, complement: 0, max: 0, plus: 0 };
  p.cas += 1; p.complement += complement > 0 ? 1 : 0; p.max = Math.max(p.max, ecart); p.plus += ecart > 0.05 ? 1 : 0;
  parPeriode.set(periode, p);
  pire = Math.max(pire, ecart);
  if (ecart > 0.05) ecarts.push({ date, requise, maximale, vReg, autres, cReg, cAutres, pa, cSeuil, nue, sur,
    plancher: plancher.toFixed(2), catala: (r[4] / 100).toFixed(2), complement: complement.toFixed(2), complementC: (r[5] / 100).toFixed(2) });
}
console.log("cas", combien, "; plus grand écart", pire.toFixed(4), "€ par an ; au-delà de cinq centimes :", ecarts.length);
for (const [p, v] of [...parPeriode].sort()) console.log(p.padEnd(18), v);
console.log(ecarts.slice(0, 8));
