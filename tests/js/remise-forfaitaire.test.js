/**
 * La remise forfaitaire, née avec la CSG : 42 F par mois à temps plein, que l'assuré
 * déduisait de sa cotisation vieillesse de février 1991 à août 1995 (loi n° 91-73,
 * articles 25 et 28 ; loi n° 95-882, article 5 ; `legislation/remise_forfaitaire.csv`,
 * action 199). Le compte portait la cotisation avant la remise.
 *
 * Chaque valeur attendue est posée à la main sur les textes : onze mois en 1991, 462 F ;
 * douze en 1992, 1993 et 1994, 504 F ; huit en 1995, 336 F. À mi-temps, la moitié
 * (décret n° 91-91, article 4).
 *
 *     node --test tests/js/remise-forfaitaire.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });
const sansRemise = new Simulateur({ ...paquet, remise_forfaitaire: {} },
  { ...PARAMETRES_DEFAUT });

const FRANC = 6.55957;
const ASSURE = "notionnel_retroactif";
const TOTAL = "notionnel_retroactif_employeur";

const proche = (lu, attendu, message, ecart = 0.01) => assert.ok(
  Math.abs(lu - attendu) <= ecart, `${message} : ${lu} au lieu de ${attendu}`);

const carriere = (moteur, affiliation, plus = {}) => moteur.carriereSimple({
  sexe: "H", annee_naissance: 1950, affiliation, age_debut: 25, age_liquidation: 62,
  niveau_salaire: 1.0, ...plus });

/** L'année `annee` du compte d'un scénario. */
const ligneDe = (moteur, carriereLue, scenario, annee) => moteur.simuler(carriereLue)[scenario]
  .compte.cotisations.find((l) => l.annee === annee);

/** Ce que la remise ôte au compte, en francs. */
const remise = (affiliation, scenario, annee, plus) => FRANC * (
  ligneDe(sansRemise, carriere(sansRemise, affiliation, plus), scenario, annee).cotisation
  - ligneDe(simulateur, carriere(simulateur, affiliation, plus), scenario, annee).cotisation);

test("le salarié de 1992 verse 6,55 % de son salaire plafonné, moins 504 F", () => {
  const ligne = ligneDe(simulateur, carriere(simulateur, "salarie_prive_non_cadre"), ASSURE, 1992);
  const plafond = simulateur.macro.plafond_securite_sociale.valeur(1992);
  proche(new Map(ligne.par_regime).get("regime_general"),
    0.0655 * Math.min(ligne.revenu, plafond) - 504 / FRANC, "1992");
});

test("douze mois de remise une année pleine, onze en 1991, huit en 1995, aucun autour", () => {
  for (const [annee, francs] of [
    [1990, 0], [1991, 462], [1992, 504], [1993, 504], [1994, 504], [1995, 336], [1996, 0],
  ]) {
    for (const affiliation of ["salarie_prive_cadre", "salarie_agricole", "contractuel_public",
      "fonctionnaire_etat", "militaire", "aide_soignant", "ouvrier_etat", "agent_sncf",
      "agent_ratp", "agent_ieg", "mineur", "marin", "clerc_de_notaire", "artisan",
      "commercant", "exploitant_agricole"]) {
      for (const scenario of [ASSURE, TOTAL]) {
        proche(remise(affiliation, scenario, annee), francs, `${affiliation} ${annee}`, 0.05);
      }
    }
  }
});

test("à mi-temps, la moitié de la remise", () => {
  const verse = (moteur) => ligneDe(moteur, moteur.carriereReleve({
    sexe: "H", annee_naissance: 1950, age_liquidation: 62,
    releve: Array.from({ length: 30 }, (_, i) => ({
      annee: 1975 + i, affiliation: "salarie_prive_non_cadre", revenu: 9000, trimestres: 4,
      quotite: 0.5 })) }), ASSURE, 1992).cotisation;
  proche(FRANC * (verse(sansRemise) - verse(simulateur)), 252, "1992", 0.05);
});

test("elle ne passe pas ce que l'assuré verse", () => {
  const ligne = ligneDe(simulateur, carriere(simulateur, "salarie_prive_non_cadre",
    { niveau_salaire: 0.02 }), ASSURE, 1992);
  proche(new Map(ligne.par_regime).get("regime_general") ?? 0, 0, "deux centièmes du salaire moyen");
});

test("ni les libéraux, ni les cultes, ni le conjoint de l'exploitant, ni le Pacifique", () => {
  for (const affiliation of ["medecin_liberal", "avocat", "ministre_du_culte",
    "collaborateur_agricole", "assure_volontaire_expatrie", "salarie_nouvelle_caledonie",
    "salarie_polynesie"]) {
    proche(remise(affiliation, TOTAL, 1992), 0, affiliation);
  }
});
