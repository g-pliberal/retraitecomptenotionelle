// Ce que le moteur rend pour le taux plein des travailleurs manuels, pour chaque
// date d'effet (1er du mois, 1970-1990) : la version de la fiche qui vaut
// (FichesDatees.regle), et la fonction `remplit` du moteur sur une grille
// d'âges, de durées et de travaux déclarés.
//   node moteur_tm.mjs <racine du dépôt> > moteur_tm.tsv
// Colonnes : date AAAAMMJJ, âge en mois, trimestres, travail (1 : pénible déclaré),
// exigence en trimestres de la version (-1 : pas de règle), bénéfice (0/1).
import { readFileSync } from "node:fs";
import { join } from "node:path";
const racine = process.argv[2];
const R = await import(join(racine, "moteur/js/regimes.js"));
const C = await import(join(racine, "moteur/js/droit/categories.js"));
const paquet = JSON.parse(readFileSync(join(racine, "moteur/donnees.json"), "utf8"));
const fiches = new R.FichesDatees(paquet);
const NOM = C.FICHE_DES_TRAVAILLEURS_MANUELS;
const out = [];
const ages = [];
for (let a = 708; a <= 792; a += 1) ages.push(a);
for (let an = 1970; an <= 1990; an += 1) for (let m = 1; m <= 12; m += 1) {
  const date = `${an}-${String(m).padStart(2, "0")}-01`;
  const regle = fiches.regle(NOM, date);
  const existe = Boolean(regle && regle.existe && regle.regimes.includes("regime_general"));
  const exigence = existe ? Math.trunc(Number(regle.trimestres)) : -1;
  for (const age of ages) for (let t = 150; t <= 180; t += 1) for (const travail of [1, 0]) {
    const carriere = { travailManuel: travail ? "penible" : null };
    const durees = { cumulPlafonne: () => t };
    const ok = existe && C.remplit({}, NOM, regle, carriere, durees, age / 12);
    out.push(`${an * 10000 + m * 100 + 1}\t${age}\t${t}\t${travail}\t${exigence}\t${ok ? 1 : 0}`);
  }
}
process.stdout.write(out.join("\n") + "\n");
