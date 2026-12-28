// La limite du cumul des minimums, de décembre 1984 à 2003 (L. 173-2 d'alors) : la pension que le
// moteur sert contre celle de la règle Catala, au privé et dans la fonction publique, départs
// successifs compris.
// Usage : DATES=1 NAISSANCES=1925-1943 node garanti.mjs <nombre> [graine] [famille]
// (DATES : des pensions demandées à des dates différentes ; MOTIF : une seule interruption)
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
const D = new URL((process.env.MOTEUR ?? "./moteur") + "/js/", import.meta.url);
const { Contexte } = await import(new URL("contexte.js", D));
const paquet = JSON.parse(readFileSync(new URL((process.env.MOTEUR ?? "./moteur") + "/donnees.json", import.meta.url), "utf8"));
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
const MOTIFS = process.env.MOTIF ? [process.env.MOTIF] : ["chomage_indemnise", "chomage_non_indemnise", "education_enfant", "maladie", "maternite", "service_militaire", "sans_activite", "invalidite", "chomage_solidarite"];
const REGIME = { salarie_prive_non_cadre: "regime_general", salarie_prive_cadre: "regime_general", artisan: "cancava",
  commercant: "organic", salarie_agricole: "msa_salaries", fonctionnaire_etat: "fonction_publique_etat",
  fonctionnaire_territorial_hospitalier: "cnracl" };
function tirer() {
  const options = tirerUne();
  // Des demandes à des dates différentes, dont souvent plusieurs le même jour après une première.
  const presents = [...new Set(options.metiers.map((m) => REGIME[m.affiliation]).filter(Boolean))];
  if (process.env.DATES && presents.length > 1 && hasard() < 0.8) {
    options.age_liquidation = parmi([60, 60, 61, 62, 65]);
    const premier = parmi(presents), plus = options.age_liquidation + entre(1, 5);
    options.demandes_de_pension = Object.fromEntries(presents.filter((r) => r !== premier).map((r) => [r, hasard() < 0.8 ? plus : plus + 1]));
  }
  return options;
}
function tirerUne() {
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


// La limite du cumul, de décembre 1984 à 2003 : chaque pension servie par le moteur contre
// celle de la règle Catala, sur les pensions calculées et les minimums de chaque régime.
const mg = simulateur.scenarioActuel.minimumGaranti;
const bilan = { tirees: 0, refus: 0, departs: 0, avecDeuxMinimums: 0, limitees: 0, comparees: 0, ecarts: 0, pire: 0, marques: 0 };
const exemples = [];
for (let k = 0; k < Number(combien); k += 1) {
  const options = tirer(); bilan.tirees += 1; globalThis.journalDuMinimum = [];
  try { simulateur.scenarioActuel.calculer(simulateur.carriereParcours(options)); } catch (e) { bilan.refus += 1; continue; }
  const auMinimum = new Set(); // les régimes déjà servis au minimum, relevés ici
  for (const j of globalThis.journalDuMinimum) {
    if (j.nature === "fictive") continue;
    if (j.sansContributif) {
      const d = `${j.carriere.anneeLiquidation}-${j.carriere.moisLiquidation}`;
      for (const g of j.liquidees.garanti ?? []) if (g.ouvert && j.servi.regimes[g.indice].montant > j.liquidees.regimes[g.indice].montant * (1 + 1e-9) + 1e-6) auMinimum.add(`${d}-${g.indice}`);
      continue;
    }
    const { carriere, servi } = j, annee = carriere.anneeLiquidation, mois = carriere.moisLiquidation;
    if (j.regle.cumul_des_minima && j.pensionMinimum === null) {
      bilan.departs += 1;
      const c = (x) => Math.round(x * 100), entier = mg.montant(annee, 100, 150, mois)[0];
      const derniere = (regime) => Math.max(0, ...[...(j.durees.parAnnee.assurance.get(regime) ?? new Map())].filter(([, n]) => n > 0).map(([a]) => a));
      const ici = [];
      for (const e of j.eligibles) { const m = j.complements.get(e.indice) ?? 0; if (m > 0) { const nue = j.pensionsAvant[e.indice].montant - (e.horsMinimum ?? 0); ici.push({ indice: e.indice, hors: e.horsMinimum ?? 0, duree: e.dureeRegime, nue, entier: j.montantBase, portee: nue + m, quoi: "contributif" }); } }
      for (const [indice, { plancher, duree }] of j.garantis) { const nue = j.pensionsAvant[indice].montant; if (nue > 0 && plancher[0] > nue) ici.push({ indice, hors: 0, duree, nue, entier, portee: plancher[0], quoi: "garanti" }); }
      const anterieures = j.pensionsServies.filter((p) => p.minimum);
      if (anterieures.length !== auMinimum.size) { bilan.marques += 1; if (process.env.MARQUES && bilan.marques <= 4) console.log("MARQUE", `${annee}-${mois}`, JSON.stringify(j.pensionsServies), [...auMinimum].join(" "), "|", globalThis.journalDuMinimum.map((x) => `${x.nature} ${x.carriere.anneeLiquidation}-${x.carriere.moisLiquidation} : ${x.servi.regimes.map((q, i) => `${q.regime} ${(x.pensionsAvant[i]?.montant ?? 0).toFixed(0)}->${q.montant.toFixed(0)}`).join(", ")}`).join(" || ")); }
      if (ici.length > 0 && ici.length + anterieures.length > 1) {
        bilan.avecDeuxMinimums += 1;
        const toutes = [...anterieures.map((p) => ({ servie: true, regime: p.regime, duree: p.minimum.duree, nue: p.montant,
          entier: p.minimum.regle === "garanti" ? entier : j.montantBase, portee: p.montant })),
          ...ici.map((p) => ({ ...p, regime: j.pensionsAvant[p.indice].regime }))].sort((a, b) => derniere(a.regime) - derniere(b.regime))
          .map((p, rang) => ({ ...p, rang }));
        const dujour = toutes.filter((p) => !p.servie), dejaLa = toutes.filter((p) => p.servie);
        const ligne = (p) => [p.duree, p.rang, c(p.nue), c(p.entier), c(p.portee)];
        const rendues = cumul(dujour.map(ligne), dejaLa.map(ligne)), parIndice = new Map(dujour.map((p, i) => [p.indice, rendues[i]]));
        const r = ici.map((p) => parIndice.get(p.indice));
        if (dejaLa.length && dujour.length > 1) bilan.plusieursApres = (bilan.plusieursApres ?? 0) + 1;
        const limitee = ici.some((p, i) => p.portee - r[i] / 100 > 0.02);
        if (limitee) bilan.limitees += 1;
        ici.forEach((p, i) => { bilan.comparees += 1; const servie = servi.regimes[p.indice].montant - p.hors, ecart = servie - r[i] / 100;
          bilan.pire = Math.max(bilan.pire, Math.abs(ecart));
          if (Math.abs(ecart) > 0.03) { bilan.ecarts += 1; exemples.push({ date: `${annee}-${mois}`, regime: servi.regimes[p.indice].regime, servie: servie.toFixed(2), catala: (r[i] / 100).toFixed(2), ici: ici.map((q) => `${q.quoi} ${q.duree}t ${q.nue.toFixed(2)}->${q.portee.toFixed(2)}`), anterieures, options: { ...options, interruptions: [...options.interruptions] } }); } });
      }
    }
    for (const [i, p] of servi.regimes.entries()) { const nue = j.pensionsAvant[i]?.montant ?? 0; const eligible = j.eligibles.some((e) => e.indice === i && (j.complements.get(i) ?? 0) > 0) || (j.garantis.has(i) && nue > 0 && j.garantis.get(i).plancher[0] > nue);
      if (eligible && p.montant > nue + 1e-6) auMinimum.add(`${annee}-${mois}-${i}`); }
  }
}
console.log(JSON.stringify(bilan)); for (const e of exemples.slice(0, 4)) console.log(JSON.stringify(e));
writeFileSync(new URL(`./garanti_${famille}_${graine}.json`, import.meta.url), JSON.stringify(exemples, null, 1));
