/**
 * Essai, hors du modèle : ce que vaudrait une pension des scénarios 2 et 4 si le
 * compte recevait aussi les cotisations que d'autres versent pour qui ne
 * travaille pas (note 199, « Ce qui reste ouvert »).
 *
 * - Parent au foyer : la branche famille cotise, aux taux du régime général, sur
 *   169 heures de Smic par mois (R. 381-3 du code de la sécurité sociale). Le
 *   modèle porte déjà ce revenu, `revenu_avpf`, pour le système actuel.
 * - Chômeur, malade : le fonds de solidarité vieillesse, repris par la Cnav en
 *   2026, cotise aux mêmes taux sur 90 % de 1 820 heures de Smic par an
 *   (R. 135-16). Approché ici par 90 % du Smic annuel.
 *
 * Chaque cotisation est revalorisée comme le compte, puis divisée par le diviseur
 * du départ. `controle` refait le capital du moteur de la même façon : il doit
 * valoir 1.
 *
 *     node scripts/essais/cotisations_de_tiers.mjs
 */
import { readFileSync } from "node:fs";

import { Contexte } from "../../moteur/js/contexte.js";
import { Indexation } from "../../moteur/js/indexation.js";
import * as Lecture from "../../moteur/js/saisie.js";

const Saisie = Lecture.Saisie ?? Lecture;
const paquet = JSON.parse(readFileSync(new URL("../../moteur/donnees.json", import.meta.url), "utf8"));
const contexte = new Contexte(paquet);
const simulateur = contexte.simulateur();
const { macro } = simulateur;
const index = new Indexation(macro, simulateur.parametres);
const general = simulateur.catalogue.obtenir("regime_general");

/** Les taux du régime général une année : les deux parts, et celle du salarié. */
function taux(annee) {
  const ligne = (general.cotisation ?? general.cotisations)
    .filter((l) => l.du <= annee && !l.pour).sort((a, b) => a.du - b.du).at(-1);
  const plafonnee = ligne.taux_cotisation_retraite;
  const deplafonnee = ligne.taux_cotisation_deplafonnee ?? ligne.taux_deplafonne ?? 0;
  return {
    entier: plafonnee + deplafonnee,
    salarie: plafonnee * (ligne.part_salariale ?? 0)
      + deplafonnee * (ligne.part_salariale_deplafonnee ?? 0),
  };
}

const SANS_TRAVAIL = new Set([
  "chomage_indemnise", "chomage_non_indemnise", "chomage_solidarite", "maladie"]);
const BASE = {
  unite_revenu: "moyen", salaire: "1", statut: "salarie_prive_non_cadre", sexe: "F",
  naissance: "1975-01-01", debut: "1996-01-01", liquidation: "2039-01-01",
};
const DEPART = 2039;
const CAS = [
  ["Trois ans au foyer, deux enfants", { enfants: "2", interruptions: "2005:2007:education_enfant" }],
  ["Deux ans de chômage indemnisé", { interruptions: "2010:2011:chomage_indemnise" }],
  ["Cinq ans de chômage avant le départ", { interruptions: "2034:2038:chomage_indemnise" }],
  ["Au Smic, cinq ans au foyer, deux enfants", { enfants: "2", salaire: "0.5", interruptions: "2004:2008:education_enfant" }],
  ["Au Smic, dix ans au foyer, deux enfants", { enfants: "2", salaire: "0.5", interruptions: "2002:2011:education_enfant" }],
];

const mois = (annuel) => (annuel / 12).toFixed(0);
const pct = (x) => `${(100 * x).toFixed(1)} %`;
for (const [nom, plus] of CAS) {
  const simuler = (options) => contexte.simuler(Saisie.depuisRequete({ ...BASE, ...options }));
  const avec = simuler(plus);
  const sans = simuler({ ...plus, interruptions: "" });
  console.log(`\n${nom} (pension brute par mois)`);
  for (const [scenario, part] of [["notionnel_retroactif", "salarie"],
    ["notionnel_retroactif_employeur", "entier"]]) {
    const { compte, conversion, pension_annuelle: pension } = avec[scenario];
    const capital = compte.cotisations.reduce(
      (total, c) => total + c.cotisation * index.coefficient(c.annee, DEPART), 0);
    let verse = 0;
    for (const ligne of avec.carriere.lignes) {
      const k = taux(ligne.annee)[part] * index.coefficient(ligne.annee, DEPART);
      if (ligne.revenu_avpf > 0) verse += ligne.revenu_avpf * k;
      if (SANS_TRAVAIL.has(ligne.type_periode)) verse += 0.9 * macro.smicAnnuel(ligne.annee) * k;
    }
    const portee = pension + verse / conversion.diviseur;
    const actuel = pension / (1 + avec.variation(scenario));
    console.log(`  ${scenario.padEnd(31)} ${mois(pension)} € → ${mois(portee)} € ; écart au `
      + `système actuel ${pct(pension / actuel - 1)} → ${pct(portee / actuel - 1)}, sans `
      + `interruption ${pct(sans.variation(scenario))} ; controle `
      + `${(capital / avec[scenario].capital_notionnel).toFixed(4)}`);
  }
}
