// Ce que le moteur fait de la limite d'âge d'un fonctionnaire, par statut et par
// date de naissance : la carrière (statut tenu de 20 ans jusqu'au départ saisi,
// 70 ans, plus tard que toute limite) passée par `limite_age.radiation`.
//   node moteur_pa.mjs <racine du dépôt> [enfants] > moteur_pa.tsv
// Colonnes : statut, année et mois de naissance, enfants, classe, limite de
// l'emploi (mois), âge de la radiation (mois), date de la radiation, « forcée »,
// reculs et prolongations (nom:depuis-jusqu'à, en mois) ; ou « refus » et le
// message, ou « sans_radiation ».
import { readFileSync } from "node:fs";
import { join } from "node:path";
const racine = process.argv[2];
const enfants = Number(process.argv[3] ?? 0);
const { Contexte } = await import(join(racine, "moteur/js/contexte.js"));
const limiteAge = await import(join(racine, "moteur/js/droit/limite_age.js"));
const paquet = JSON.parse(readFileSync(join(racine, "moteur/donnees.json"), "utf8"));
const simulateur = new Contexte(paquet).simulateur();
const moteur = simulateur.scenarioActuel;
const statuts = ["fonctionnaire_etat", "fonctionnaire_etat_actif", "fonctionnaire_etat_super_actif",
  "policier", "fonctionnaire_territorial_hospitalier", "fonctionnaire_territorial_hospitalier_actif",
  "fonctionnaire_territorial_hospitalier_super_actif", "fonctionnaire_hospitalier_actif",
  "aide_soignant", "sapeur_pompier_professionnel"];
const mois = (annees) => Math.round(annees * 12);
const out = [];
for (const statut of statuts) {
  for (let naissance = 1870; naissance <= 1965; naissance += 1) {
    for (let moisNaissance = 1; moisNaissance <= 12; moisNaissance += 1) {
      const tete = [statut, naissance, moisNaissance, enfants];
      try {
        const carriere = simulateur.carriereParcours({
          annee_naissance: naissance, mois_naissance: moisNaissance, sexe: "H",
          age_liquidation: 70, nombre_enfants: enfants,
          metiers: [{ affiliation: statut, age_debut: 20, niveau_salaire: 1.0 }],
        });
        const r = limiteAge.radiation(moteur, carriere);
        if (r === null) {
          out.push([...tete, "sans_radiation"].join("\t"));
          continue;
        }
        out.push([...tete, r.classe, mois(r.limite), mois(r.age),
          `${r.date.annee}-${String(r.date.mois).padStart(2, "0")}`, r.forcee ? 1 : 0,
          r.reculs.map((x) => `${x.nom}:${mois(x.depuis)}-${mois(x.jusqu_a)}`).join(",")].join("\t"));
      } catch (erreur) {
        out.push([...tete, "refus",
          String(erreur.message ?? erreur).replace(/\s+/g, " ").slice(0, 140)].join("\t"));
      }
    }
  }
}
process.stdout.write(out.join("\n") + "\n");
