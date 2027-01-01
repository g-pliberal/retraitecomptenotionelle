/**
 * Ce que les professions libérales ont versé à leur retraite de base avant 2004 :
 * une somme fixe par profession, la même à tous les revenus, et depuis 1993 1,4 %
 * du revenu de l'avant-dernière année (`legislation/forfaits_verses.csv`, action
 * 199). Le compte leur prêtait 8,5 % du revenu jusqu'à cinq plafonds.
 *
 * Chaque valeur attendue est posée à la main sur les textes :
 *
 * - le médecin de 1990, 12 320 F (décret n° 90-310) ; le notaire de 1984, 9 900 F
 *   (n° 84-849) ; l'officier ministériel de 1985, 11 428 F (n° 85-1084) ; le
 *   vétérinaire de 2003, 2 404 € (n° 2003-1214) ;
 * - le médecin de 1970, 99,09 € (CARMF, Chronologie 2017, page 15) ;
 * - l'architecte de 1995, 11 200 F et 1,4 % de son revenu de 1993 (n° 95-525,
 *   articles 3 et 4) ; sa première année, rien que la somme fixe ;
 * - la mère de 2002, moins un quart de la somme fixe (L. 642-3, du 18 janvier 2002
 *   au 31 décembre 2003) ;
 * - l'ASV du médecin de 1980 : 30 consultations à 40 F, appelées à 60 %, et le
 *   double à la charge des caisses ; au secteur 2, le tout (CARMF, page 25).
 *
 *     node --test tests/js/forfaits-verses.test.js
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

const FRANC = 6.55957;
const ASSURE = "notionnel_retroactif";
const TOTAL = "notionnel_retroactif_employeur";

const proche = (lu, attendu, message, ecart = 0.01) => assert.ok(
  Math.abs(lu - attendu) <= ecart, `${message} : ${lu} au lieu de ${attendu}`);

const carriere = (affiliation, ne, niveau = 1.0, plus = {}) => simulateur.carriereSimple({
  sexe: "H", annee_naissance: ne, affiliation, age_debut: 25, age_liquidation: 65,
  niveau_salaire: niveau, ...plus });

/** Ce que le régime a reçu cette année-là sous un scénario, et le revenu de l'année. */
function recu(carriereLue, scenario, annee, code = "cnavpl") {
  const ligne = simulateur.simuler(carriereLue)[scenario].compte.cotisations
    .find((l) => l.annee === annee);
  return { montant: new Map(ligne.par_regime).get(code) ?? 0, revenu: ligne.revenu };
}

test("chaque profession verse sa somme fixe, quel que soit le revenu", () => {
  for (const [affiliation, ne, annee, euros] of [
    ["medecin_liberal", 1940, 1970, 99.09],
    ["medecin_liberal", 1940, 1990, 12_320 / FRANC],
    ["medecin_liberal_secteur_2", 1940, 1990, 12_320 / FRANC],
    ["notaire", 1940, 1984, 9_900 / FRANC],
    ["officier_ministeriel", 1940, 1985, 11_428 / FRANC],
    ["profession_liberale", 1940, 1992, 13_520 / FRANC],
  ]) {
    for (const niveau of [0.6, 3.0]) {
      for (const scenario of [ASSURE, TOTAL]) {
        proche(recu(carriere(affiliation, ne, niveau), scenario, annee).montant, euros,
          `${affiliation} ${annee}, ${niveau} fois le salaire moyen, ${scenario}`);
      }
    }
  }
});

test("depuis 1993 s'y ajoutent 1,4 % du revenu de l'avant-dernière année", () => {
  const architecte = carriere("profession_liberale", 1950);
  const avant = recu(architecte, TOTAL, 1993).revenu;
  proche(recu(architecte, TOTAL, 1995).montant, 11_200 / FRANC + 0.014 * avant, "1995");
  const veterinaire = carriere("veterinaire", 1950);
  proche(recu(veterinaire, TOTAL, 2003).montant,
    2_404 + 0.014 * recu(veterinaire, TOTAL, 2001).revenu, "2003");
});

test("qui s'installe n'a pas encore de revenu de l'avant-dernière année", () => {
  const debutant = carriere("profession_liberale", 1970);
  proche(recu(debutant, TOTAL, 1995).montant, 11_200 / FRANC, "la première année");
});

test("la mère de 2002 est exonérée d'un quart de la somme fixe", () => {
  const mere = carriere("profession_liberale", 1972, 1.0,
    { sexe: "F", nombre_enfants: 1, naissances_enfants: ["2002-03-01"] });
  const sans = carriere("profession_liberale", 1972, 1.0, { sexe: "F" });
  const proportionnelle = 0.014 * recu(sans, TOTAL, 2000).revenu;
  proche(recu(sans, TOTAL, 2002).montant, 1_815 + proportionnelle, "sans enfant");
  proche(recu(mere, TOTAL, 2002).montant, 0.75 * 1_815 + proportionnelle, "la mère");
});

test("l'ASV du médecin est celle que la CARMF a appelée, et les caisses en paient le double", () => {
  const code = "asv_conventionnes";
  const secteur1 = carriere("medecin_liberal", 1940);
  const tiers = 0.60 * 30 * 40 / FRANC;
  proche(recu(secteur1, ASSURE, 1980, code).montant, tiers, "sa part", 0.02);
  proche(recu(secteur1, TOTAL, 1980, code).montant, 3 * tiers, "avec les caisses", 0.05);
  const secteur2 = carriere("medecin_liberal_secteur_2", 1940);
  proche(recu(secteur2, ASSURE, 1980, code).montant, 3 * tiers, "secteur 2", 0.05);
});
