// Le cumul du minimum contributif et du minimum garanti, de décembre 1984 à 2003 : ce que la limite
// de L. 173-2 (rédaction d'avant 2004) laisse, sur des carrières au privé et dans la fonction publique.
// Usage : NAISSANCES=1925-1943 node garanti.mjs <nombre> [graine] fonction
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
const D = new URL("./moteur/js/", import.meta.url);
const { Contexte } = await import(new URL("contexte.js", D));
const paquet = JSON.parse(readFileSync(new URL("./moteur/donnees.json", import.meta.url), "utf8"));
createRequire(import.meta.url)("../js/regle.js");
const { minimum, cumul } = globalThis.regleCatala;
const [combien = "500", graine = "1", famille = "toutes"] = process.argv.slice(2);
const contexte = new Contexte(paquet);
const simulateur = contexte.simulateur();
let etat = (Number(graine) * 7919 + 13) >>> 0;
const hasard = () => { // mulberry32
  etat = (etat + 0x6D2B79F5) >>> 0; let t = etat;
  t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const entre = (a, b) => a + Math.floor(hasard() * (b - a + 1));
const parmi = (l) => l[Math.floor(hasard() * l.length)];
const PRIVE = ["salarie_prive_non_cadre", "salarie_prive_non_cadre", "salarie_prive_non_cadre", "salarie_prive_cadre"];
const ALIGNES = ["artisan", "commercant", "salarie_agricole", "ministre_du_culte"];
const FONCTIONS = ["fonctionnaire_territorial_hospitalier","fonctionnaire_territorial_hospitalier","fonctionnaire_etat","agent_ratp","agent_sncf"];
const AUTRES = ["fonctionnaire_etat", "fonctionnaire_territorial_hospitalier", "exploitant_agricole", "auxiliaire_medical",
  "contractuel_public_non_cadre", "marin", "agent_sncf", "profession_liberale", "artiste_auteur", "clerc_de_notaire", "agent_ieg", "avocat"];
const MOTIFS = ["chomage_indemnise", "chomage_non_indemnise", "education_enfant", "maladie", "maternite", "service_militaire", "sans_activite", "invalidite", "chomage_solidarite"];
function tirer() {
  const f = famille === "toutes" ? parmi(["seul", "alignes", "autres", "cumul"]) : famille;
  const annee_naissance = process.env.NAISSANCES ? entre(...process.env.NAISSANCES.split('-').map(Number)) : entre(1918, 1964), sexe = parmi(["F", "H"]);
  const debut = entre(16, 34), age = parmi([entre(60, 70), 65, 67, 62, 60 + entre(0, 90) / 12]);
  const niveau = () => Math.round((0.12 + 1.1 * hasard() ** 2) * 100) / 100;
  const metiers = [{ affiliation: f === "alignes" && hasard() < 0.4 ? parmi(ALIGNES) : parmi(PRIVE), age_debut: debut, niveau_salaire: niveau() }];
  if (f === "alignes" || f === "autres" || f === "fonction") {
    let a = debut;
    for (let i = 0; i < entre(1, 3); i += 1) {
      a += entre(2, 16); if (a >= age - 1) break;
      metiers.push({ affiliation: parmi(hasard() < 0.35 ? PRIVE : f === "alignes" ? ALIGNES : f === "fonction" ? FONCTIONS : AUTRES), age_debut: a, niveau_salaire: niveau() });
    }
  } else if (f === "cumul") {
    const a = debut + entre(1, 15);
    metiers.push({ affiliation: parmi([...ALIGNES, ...AUTRES]), age_debut: a, age_fin: Math.min(Math.floor(age), a + entre(2, 25)), niveau_salaire: niveau(), cumul: true });
  }
  const interruptions = new Map();
  for (let i = 0; i < entre(0, 3); i += 1) {
    const motif = parmi(MOTIFS), de = annee_naissance + debut + entre(1, 30);
    for (let a = de; a < Math.min(de + entre(1, 9), annee_naissance + Math.floor(age) - 1); a += 1) interruptions.set(a, motif);
  }
  return { annee_naissance, mois_naissance: entre(1, 12), sexe, age_liquidation: Math.round(age * 12) / 12, metiers, interruptions, nombre_enfants: hasard() < 0.4 ? 0 : entre(1, 5) };
}
const cents = (x) => Math.round(x * 100);

const mg = simulateur.scenarioActuel.minimumGaranti;
const bilan = { tirees: 0, refus: 0, avecDeuxMinimums: 0, limitees: 0, somme: 0, pire: 0 };
const exemples = [];
for (let k = 0; k < Number(combien); k += 1) {
  const options = tirer(); bilan.tirees += 1; globalThis.journalDuMinimum = [];
  try { simulateur.scenarioActuel.calculer(simulateur.carriereParcours(options)); } catch (e) { bilan.refus += 1; continue; }
  // les pensions portées au minimum garanti, départ après départ
  const garanties = [];
  for (const j of globalThis.journalDuMinimum) {
    if (j.nature === "fictive") continue;
    const { carriere, servi } = j, annee = carriere.anneeLiquidation, mois = carriere.moisLiquidation;
    const date = `${annee}-${String(mois).padStart(2, "0")}-01`;
    const ici = [];
    for (const g of j.liquidees.garanti ?? []) {
      const avant = j.pensionsAvant[g.indice], apres = servi.regimes[g.indice];
      if (g.ouvert && apres.montant > avant.montant + 0.01) ici.push({ regime: apres.regime, calculee: avant.montant, portee: apres.montant, duree: g.trimestresServices, date });
    }
    const regle = j.regle.cumul_des_minima && j.pensionMinimum === null;
    if (regle) {
      const rg = j.eligibles.map((e) => ({ e, p: j.pensionsAvant[e.indice], c: j.complements.get(e.indice) ?? 0 })).filter((x) => x.c > 0.01);
      if (rg.length > 0 && (ici.length > 0 || garanties.length > 0)) {
        bilan.avecDeuxMinimums += 1;
        const entier = mg.montant(annee, 100, 150, mois)[0];
        const rapport = garanties.length === 0 ? 1 : j.servies / garanties.reduce((s, g) => s + g.total, 0);
        const c = (x) => Math.round(x * 100);
        const simultanees = [...ici.map((g, i) => [g.duree, i, c(g.calculee), c(entier), c(g.portee)]), ...rg.map((x, i) => [x.e.dureeRegime, 10 + i, c(x.p.montant), c(j.montantBase), c(x.p.montant + x.c)])];
        const anterieures = garanties.map((g, i) => [g.duree, i, c(g.calculee * rapport), c(entier), c(g.portee * rapport)]);
        const r = cumul(simultanees, anterieures);
        const avant = rg.reduce((s, x) => s + x.c, 0);
        const apres = rg.reduce((s, x, i) => s + r[ici.length + i] / 100 - x.p.montant, 0);
        if (avant - apres > 0.6) { bilan.limitees += 1; bilan.somme += avant - apres; bilan.pire = Math.max(bilan.pire, avant - apres);
          exemples.push({ date, avant: avant.toFixed(2), apres: apres.toFixed(2), entier: entier.toFixed(2), base: j.montantBase.toFixed(2), garantis: [...ici, ...garanties].map((g) => `${g.regime} ${g.date} ${g.duree}t ${g.calculee.toFixed(0)}->${g.portee.toFixed(0)}`), rg: rg.map((x) => `${x.p.regime} ${x.e.dureeRegime}t ${x.p.montant.toFixed(0)}+${x.c.toFixed(0)}`), options: { ...options, interruptions: [...options.interruptions] } }); }
      }
    }
    const total = servi.regimes.reduce((s, p) => s + p.montant, 0);
    for (const g of ici) garanties.push({ ...g, total });
  }
}
bilan.moyenne = bilan.limitees ? (bilan.somme / bilan.limitees).toFixed(0) : 0;
console.log(JSON.stringify(bilan)); for (const e of exemples.slice(0, 5)) console.log(JSON.stringify(e));
writeFileSync(new URL(`./garanti_${graine}.json`, import.meta.url), JSON.stringify(exemples, null, 1));
