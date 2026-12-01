// Ce que le moteur fait de l'activité cumulée d'un agent, année par année :
// pour chaque statut principal, chaque statut cumulé et chaque année de 1946 à
// 2030, une carrière (né le 1er janvier de l'année moins 40, statut principal
// de 22 à 62 ans, activité cumulée de 40 à 41 ans, soit l'année civile), passée
// par `coordonner.retablir`, l'étape qui écarte l'activité accessoire.
//   node moteur_aa.mjs <racine du dépôt> > moteur_aa.tsv
// Colonnes : statut principal, statut cumulé, année, régimes de la ligne
// principale, « ecartee » (1 : la ligne cumulée est marquée accessoire d'un
// régime spécial), régimes de la ligne cumulée, trimestres qu'elle valide ; ou
// « refus » et le message quand le moteur refuse la carrière.
import { readFileSync } from "node:fs";
import { join } from "node:path";
const racine = process.argv[2];
const { Contexte } = await import(join(racine, "moteur/js/contexte.js"));
const coordonner = await import(join(racine, "moteur/js/droit/coordonner.js"));
const paquet = JSON.parse(readFileSync(join(racine, "moteur/donnees.json"), "utf8"));
const simulateur = new Contexte(paquet).simulateur();
const moteur = simulateur.scenarioActuel;
const principaux = Object.keys(paquet.affiliations).filter((s) => s !== "sans_activite");
const cumules = ["salarie_prive_non_cadre", "contractuel_public", "salarie_agricole"];
const out = [];
for (const principal of principaux) for (const cumule of cumules) {
  if (principal === cumule) continue;
  for (let annee = 1946; annee <= 2030; annee += 1) {
    try {
      const carriere = simulateur.carriereParcours({
        annee_naissance: annee - 40, mois_naissance: 1, sexe: "H", age_liquidation: 62,
        nombre_enfants: 0,
        metiers: [{ affiliation: principal, age_debut: 22, niveau_salaire: 1.0 },
          { affiliation: cumule, age_debut: 40, age_fin: 41, cumul: true, niveau_salaire: 0.3 }],
      });
      const retablie = coordonner.retablir(moteur, carriere);
      const regimes = (l) => coordonner.regimesDe(moteur, l, l.annee,
        moteur.affiliations.dateEntree(retablie, l.affiliation, l.annee)).join(",");
      const lignes = retablie.lignes.filter((l) => l.annee === annee);
      const tete = lignes.find((l) => !l.cumulee) ?? null;
      const ligne = lignes.find((l) => l.cumulee) ?? null;
      if (ligne === null) {
        out.push([principal, cumule, annee, tete ? regimes(tete) : "", "sans_ligne", "", ""].join("\t"));
        continue;
      }
      out.push([principal, cumule, annee, tete ? `${tete.affiliation}:${regimes(tete)}` : "",
        ligne.accessoire_d_un_regime_special ? 1 : 0, regimes(ligne),
        ligne.trimestres_valides].join("\t"));
    } catch (erreur) {
      out.push([principal, cumule, annee, "", "refus",
        String(erreur.message ?? erreur).replace(/\s+/g, " ").slice(0, 120), ""].join("\t"));
    }
  }
}
process.stdout.write(out.join("\n") + "\n");
