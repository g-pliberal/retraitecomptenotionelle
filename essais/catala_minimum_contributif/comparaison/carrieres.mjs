// Des carrières entières, tirées au hasard : le complément servi par le moteur contre celui de la
// règle Catala, sur les durées et les pensions que le moteur a établies avant le minimum.
// Usage : node carrieres.mjs <nombre> [graine] [famille]
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
const D = new URL("./moteur/js/", import.meta.url);
const { Contexte } = await import(new URL("contexte.js", D));
const paquet = JSON.parse(readFileSync(new URL("./moteur/donnees.json", import.meta.url), "utf8"));
createRequire(import.meta.url)("../js/regle.js");
const { cumul } = globalThis.regleCatala;
const minimum = (x) => { const y = x.map((v, i) => { if (!Number.isInteger(v)) { nonEntiers.set(i, (nonEntiers.get(i) ?? 0) + 1); if (Number.isNaN(v) || v === undefined) throw new Error(`argument ${i} : ${x}`); return Math.round(v); } return v; }); return globalThis.regleCatala.minimum(y); };
const nonEntiers = new Map();
const [combien = "500", graine = "1", famille = "toutes"] = process.argv.slice(2);
const contexte = new Contexte(paquet);
const simulateur = contexte.simulateur();
const COMPLEMENTAIRES = new Set(paquet.regimes.filter((r) => r.etage === "complementaire").map((r) => r.code));
let etat = (Number(graine) * 7919 + 13) >>> 0;
const hasard = () => { // mulberry32
  etat = (etat + 0x6D2B79F5) >>> 0; let t = etat;
  t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
  return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const entre = (a, b) => a + Math.floor(hasard() * (b - a + 1));
const parmi = (l) => l[Math.floor(hasard() * l.length)];
const PRIVE = ["salarie_prive_non_cadre", "salarie_prive_non_cadre", "salarie_prive_non_cadre", "salarie_prive_cadre"];
const ALIGNES = ["artisan", "commercant", "salarie_agricole", "ministre_du_culte"];
const AUTRES = ["fonctionnaire_etat", "fonctionnaire_territorial_hospitalier", "exploitant_agricole", "auxiliaire_medical",
  "contractuel_public_non_cadre", "marin", "agent_sncf", "profession_liberale", "artiste_auteur", "clerc_de_notaire", "agent_ieg", "avocat"];
const MOTIFS = process.env.MOTIF ? [process.env.MOTIF] : ["chomage_indemnise", "chomage_non_indemnise", "education_enfant", "maladie", "maternite", "service_militaire", "sans_activite", "invalidite", "chomage_solidarite"];
function tirer() {
  const f = famille === "toutes" ? parmi(["seul", "alignes", "autres", "cumul"]) : famille;
  const annee_naissance = process.env.NAISSANCES ? entre(...process.env.NAISSANCES.split('-').map(Number)) : entre(1918, 1964), sexe = parmi(["F", "H"]);
  const debut = entre(16, 34), age = parmi([entre(60, 70), 65, 67, 62, 60 + entre(0, 90) / 12]);
  const niveau = () => Math.round((0.12 + 1.1 * hasard() ** 2) * 100) / 100;
  const metiers = [{ affiliation: f === "alignes" && hasard() < 0.4 ? parmi(ALIGNES) : parmi(PRIVE), age_debut: debut, niveau_salaire: niveau() }];
  if (f === "alignes" || f === "autres") {
    let a = debut;
    for (let i = 0; i < entre(1, 3); i += 1) {
      a += entre(2, 16); if (a >= age - 1) break;
      metiers.push({ affiliation: parmi(hasard() < 0.35 ? PRIVE : f === "alignes" ? ALIGNES : AUTRES), age_debut: a, niveau_salaire: niveau() });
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
const bilan = { tirees: 0, refus: 0, departs: 0, pensions: 0, minimum: 0, ecretes: 0, cumuls: 0, nationales: 0 };
const ecarts = []; const motifs = new Map(); let pire = 0; const refus = new Map();
const t0 = performance.now();
for (let k = 0; k < Number(combien); k += 1) {
  const options = tirer();
  globalThis.journalDuMinimum = [];
  bilan.tirees += 1;
  try { simulateur.scenarioActuel.calculer(simulateur.carriereParcours(options)); }
  catch (e) { bilan.refus += 1; const m = String(e.message).slice(0, 70); refus.set(m, (refus.get(m) ?? 0) + 1); continue; }
  for (const j of globalThis.journalDuMinimum) {
    if (j.sansContributif || j.pensionMinimum !== null || j.nature === "fictive") continue;
    bilan.departs += 1;
    if (j.nationales !== null) { bilan.nationales += 1; continue; }
    const { carriere, servi } = j, entier = servi.entierDuMinimum ?? servi;
    const annee = carriere.anneeLiquidation, mois = carriere.moisLiquidation;
    const date = `${annee}-${String(mois).padStart(2, "0")}-01`;
    if (date > "2026-11-01") { bilan.futurs = (bilan.futurs ?? 0) + 1; continue; }
    const enfantsDe = (etape) => { const m = new Map(); for (const a of etape.avantages) if (a.code === "majoration_enfants") for (const [r, p] of a.par_regime ?? []) m.set(r, (m.get(r) ?? 0) + p); return m; };
    const enfants = enfantsDe(entier), complementsServis = new Map();
    for (const a of servi.avantages) if (a.code === "minimum_contributif") for (const [r, p] of a.par_regime ?? []) complementsServis.set(r, (complementsServis.get(r) ?? 0) + p);
    const complementsEntiers = new Map();
    for (const a of entier.avantages) if (a.code === "minimum_contributif") for (const [r, p] of a.par_regime ?? []) complementsEntiers.set(r, (complementsEntiers.get(r) ?? 0) + p);
    // L'AVPF, comptée ici sans passer par le moteur : au seuil, dans la place que laissent
    // les cotisés de tous les régimes ; au calcul, celle des régimes liquidés avec le général.
    const lignesAvpf = carriere.trimestresParAnnee(carriere.lignes.filter((l) => l.revenu_avpf > 0 && l.annee <= annee));
    const place = (cotises) => Math.round([...lignesAvpf].reduce((s, [a, n]) => s + Math.min(n, Math.max(0, carriere.plafondTrimestres(a) - cotises(a))), 0));
    const avpfBrute = place((a) => { let n = 0; for (const [regime, annees] of j.durees.parAnnee.cotises) if (!COMPLEMENTAIRES.has(regime)) n += annees.get(a) ?? 0; return n; });
    const alignes = ["regime_general", "msa_salaries", "cancava", "organic", "rsi", "ssi", "assurances_sociales"];
    const avecLeGeneral = (regime) => regime === "regime_general" || (alignes.includes(regime) && !j.pensionsAvant.some((q) => q.regime === regime));
    const avpfAuGeneral = place((a) => { let n = 0; for (const [regime, annees] of j.durees.parAnnee.cotises) if (avecLeGeneral(regime)) n += annees.get(a) ?? 0; return n; });
    // la surcote de chaque pension, que le total de L. 173-2 ne compte pas
    const surcoteDe = new Map();
    for (const e of j.eligibles) { const p = j.pensionsAvant[e.indice]; surcoteDe.set(p.regime, (p.montant - (e.horsMinimum ?? 0)) * (1 - 1 / e.surcote)); }
    const avant2004 = date < "2004-01-01";
    const lignes = [];
    // le minimum garanti et les pensions déjà servies : la limite du cumul se compare dans garanti.mjs
    if (avant2004 && j.regle.cumul_des_minima && (j.garantis.size > 0 || j.pensionsServies.some((p) => p.minimum))) { bilan.ailleurs = (bilan.ailleurs ?? 0) + 1; continue; }
    // bornée : un artisan ou un commerçant qui a des droits d'avant 1973 (D. 634-6), hors de la règle
    const bornee = (e) => (e.borneeAvec ?? []).some((c) => (j.durees.trimestresParRegime.get(c) ?? 0) > 0
      || j.pensionsAvant.some((p) => p.regime === c && p.montant > 0)) || (e.borneeAuMinimumEntier && (e.borneeAvec ?? []).length > 0 && (j.durees.trimestresParRegime.get(e.borneeAvec[0]) ?? 0) > 0);
    if (avant2004 && j.eligibles.some((e) => bornee(e) || e.parts)) { bilan.cumulsBornes = (bilan.cumulsBornes ?? 0) + 1; continue; }
    if (j.eligibles.some((e) => j.pensionsAvant[e.indice].regime === "cavimac")) { bilan.cultes = (bilan.cultes ?? 0) + 1; continue; }
    for (const e of j.eligibles) {
      const p = j.pensionsAvant[e.indice];
      bilan.pensions += 1;
      const hors = e.horsMinimum ?? 0, nue = (p.montant - hors) / e.surcote, surcote = p.montant - hors - nue;
      if (nue <= 0) continue;
      if (bornee(e)) { bilan.bornees = (bilan.bornees ?? 0) + 1; continue; }
      if (e.parts) {
        bilan.parts = (bilan.parts ?? 0) + 1;
        let somme = 0;
        for (const { part, ...propre } of e.parts) {
          const x = { ...e, ...propre }, v = Math.max(x.dureeRegime, Math.round(x.prorataAssurance * x.proratisation));
          if (part <= 0) continue;
          const q = minimum([annee, mois, 1, e.tauxPlein ? 1 : 0, v, x.dureeTousRegimes, x.cotiseeRegime, x.cotiseeTousRegimes,
            p.regime === "regime_general" && x.avpfDuRegime !== 0 ? avpfAuGeneral : 0, j.trimestresCotises, avpfBrute, 0, e.requis, e.proratisation, cents(nue * part), cents(surcote * part), 0, 0, 1, 0, 0,
            cents(j.montantBase), cents(j.montantMajore)]);
          somme += q[5] / 100;
        }
        const ecart = (complementsEntiers.get(p.regime) ?? 0) - somme;
        if (Math.abs(ecart) > 0.6 && !(avant2004 && j.eligibles.length > 1)) { const cle = `parts ${date.slice(0, 4)}`; motifs.set("parts", (motifs.get("parts") ?? 0) + 1);
          ecarts.push({ cle: "parts", date, regime: p.regime, ecart: ecart.toFixed(2), moteur: (complementsEntiers.get(p.regime) ?? 0).toFixed(2), catala: somme.toFixed(2), eligible: e, nue: nue.toFixed(2), options: { ...options, interruptions: [...options.interruptions] } }); }
        continue;
      }
      let autres = j.serviesAuPlafond;
      for (const q of entier.regimes) {
        if (q.regime === p.regime || q.capital) continue; // un versement forfaitaire unique ne compte pas
        autres += q.montant - (surcoteDe.get(q.regime) ?? q.hors_ecretement ?? 0);
      }
      const enCapital = new Set(entier.regimes.filter((q) => q.capital).map((q) => q.regime));
      for (const [r, part] of enfants) if (r !== p.regime && !enCapital.has(r)) autres += part;
      let autresComplements = 0;
      for (const [r, part] of complementsEntiers) if (r !== p.regime) autresComplements += part;
      // la durée au régime comprend la majoration de L. 351-6 (circulaire Cnav 2005/30, annexe)
      const majoree = Math.round(e.prorataAssurance * e.proratisation);
      const valides = Math.max(e.dureeRegime, majoree);
      const r = minimum([annee, mois, 1, e.tauxPlein ? 1 : 0, valides, e.dureeTousRegimes + (process.env.TOTAL_MAJORE ? valides - e.dureeRegime : 0), e.cotiseeRegime, e.cotiseeTousRegimes,
        p.regime === "regime_general" ? avpfAuGeneral : 0, j.trimestresCotises, avpfBrute, 0, e.requis, e.proratisation, cents(nue), cents(surcote), cents(hors),
        (enfants.get(p.regime) ?? 0) > 0 ? 1 : 0, 1, cents(autres / 12), cents(autresComplements / 12), cents(j.montantBase), cents(j.montantMajore)]);
      lignes.push({ e, p, nue, r, autres, moteurEntier: complementsEntiers.get(p.regime) ?? 0, moteur: complementsServis.get(p.regime) ?? 0 });
    }
    // La limitation du cumul, de décembre 1984 à 2003, entre plusieurs minimums.
    if (date >= "1984-12-01" && avant2004 && lignes.filter((l) => l.r[5] > 0).length >= 2) {
      bilan.cumuls += 1;
      const portees = lignes.filter((l) => l.r[5] > 0);
      // à durées égales, le régime de la dernière affiliation (R. 173-11, 1°)
      const derniere = (regime) => Math.max(0, ...[...(j.durees.parAnnee.assurance.get(regime) ?? new Map())].filter(([, n]) => n > 0).map(([a]) => a));
      const servies = cumul(portees.map((l) => [l.e.dureeRegime, derniere(l.p.regime), cents(l.nue * l.e.surcote), cents(j.montantBase), cents(l.nue * l.e.surcote) + l.r[5]]), []);
      portees.forEach((l, i) => { l.catala = (servies[i] - cents(l.nue * l.e.surcote)) / 100; });
    }
    for (const l of lignes) {
      const catala = l.catala ?? l.r[6] / 100 * 12;
      if (l.moteur > 0 || catala > 0) bilan.minimum += 1;
      if (l.r[7] > 0 && l.r[5] > 0) bilan.ecretes += 1;
      const ecart = l.moteur - catala;
      pire = Math.max(pire, Math.abs(ecart));
      if (Math.abs(ecart) > 0.6) {
        const cle = `${date < "2004" ? "1983-2003" : date < "2012" ? "2004-2011" : date < "2023-09" ? "2012-08/2023" : "depuis 09/2023"} ${l.catala !== undefined ? "cumul" : l.r[7] > 0 ? "plafond" : "minimum"}`;
        motifs.set(cle, (motifs.get(cle) ?? 0) + 1);
        ecarts.push({ cle, date, regime: l.p.regime, ecart: ecart.toFixed(2), moteur: l.moteur.toFixed(2), catala: catala.toFixed(2), moteurEntier: l.moteurEntier.toFixed(2), catalaEntier: (l.r[5] / 100).toFixed(2),
          nue: l.nue.toFixed(2), surcote: l.e.surcote, autres: l.autres.toFixed(2), eligible: l.e, avpfBrute, avpfAuGeneral, avpf: j.avpf, cotisesSeuil: j.trimestresCotises, enfants: options.nombre_enfants,
          plafond: (j.plafond / 12).toFixed(2), depassement: (l.r[7] / 100).toFixed(2), rangs: lignes.map((x) => [x.p.regime, x.e.dureeRegime, x.nue.toFixed(2), (x.r[5] / 100).toFixed(2), x.catala?.toFixed(2), x.moteur.toFixed(2)]),
          regimes: j.pensionsAvant.map((q) => `${q.regime}:${q.montant.toFixed(0)}`).join(" "), options: { ...options, interruptions: [...options.interruptions] } });
      }
    }
  }
}
console.log(JSON.stringify({ ...bilan, pire: pire.toFixed(2), ecarts: ecarts.length, secondes: ((performance.now() - t0) / 1000).toFixed(1) }));
console.log(Object.fromEntries(motifs)); console.log(Object.fromEntries([...refus].sort((a, b) => b[1] - a[1]).slice(0, 6)));
writeFileSync(new URL(`./ecarts_${famille}_${graine}.json`, import.meta.url), JSON.stringify(ecarts, null, 1));
for (const e of ecarts.slice(0, 3)) console.log(JSON.stringify(e).slice(0, 900));
