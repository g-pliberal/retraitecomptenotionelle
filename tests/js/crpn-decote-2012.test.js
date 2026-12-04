/**
 * La décote des navigants de 2012 à 2021 (fiche `decote_crpn`, version
 * `decote_age_et_duree`), servie par le moteur comme le texte l'écrit.
 *
 * R. 426-11, II, A du code de l'aviation civile, rédaction du 1er janvier
 * 2012 : la pension est à taux plein si l'affilié a « atteint l'âge » du 1° ou
 * « justifi[e] » de ses annuités, et si « la somme de l'âge et du nombre
 * d'annuités » atteint celle du 2°. Sinon, 5 % de décote « par année
 * manquante » : avant cinquante-cinq ans, « la plus grande valeur » des deux
 * écarts, à l'âge et aux annuités du 1° ; à cinquante-cinq ans ou plus,
 * l'écart à la somme du 2°. L'article 26, II du décret n° 2011-1500 fixe l'âge,
 * les annuités et la somme de chaque année d'effet, de cinquante ans et six
 * mois, vingt-six annuités et 76 en 2012 à cinquante-quatre ans et six mois,
 * trente annuités et 80 en 2020 ; en 2021, ceux de R. 426-11 : cinquante-cinq
 * ans, trente annuités et 80. La majoration temporaire, servie à la seule
 * pension sans décote, en dépend.
 *
 * Chaque attendu est posé à la main sur ces textes, et sur les plafonds
 * mensuels de la sécurité sociale publiés chaque année : 3 031 € en 2012,
 * 3 086 € en 2013, 3 129 € en 2014, 3 170 € en 2015, 3 218 € en 2016, 3 269 €
 * en 2017, 3 311 € en 2018, 3 377 € en 2019, 3 428 € de 2020 à 2022, 3 666 €
 * en 2023.
 *
 *     node --test tests/js/crpn-decote-2012.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const macro = new DonneesMacro(paquet);
const moteur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT }).scenarioActuel;

/** Un navigant né le 1er février `annee`, navigant de `entree` ans à son départ à `depart` ans. */
function navigant(annee, entree, depart) {
  return Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: 2, jour_naissance: 1, sexe: "H",
    metiers: [{ affiliation: "personnel_navigant", age_debut: entree, niveau_salaire: 1.0 }],
    age_liquidation: depart, macro,
  });
}

/** Les annuités et le facteur de décote de la pension de la caisse. */
function navigants(carriere) {
  const resultat = moteur.calculer(carriere);
  const pension = resultat.pensions_par_regime.find((p) => p.regime === "crpnpac");
  return { annuites: pension.navigants[0] / 4, facteur: pension.navigants[1], resultat };
}

const proche = (valeur, attendu, message) =>
  assert.ok(Math.abs(valeur - attendu) <= 1e-9, `${message} : ${valeur} au lieu de ${attendu}`);

test("2016, cinquante-trois ans et vingt-cinq annuités : le taux plein", () => {
  // Âge du 1° en 2016 : cinquante-deux ans et six mois, atteint ; somme :
  // 53 + 25 = 78, celle de 2016. Aucune décote.
  const { annuites, facteur } = navigants(navigant(1963, 28, 53));
  assert.equal(annuites, 25);
  proche(facteur, 1.0, "le facteur de décote");
});

test("2012, cinquante ans et vingt annuités : le plus grand des deux écarts", () => {
  // Âge du 1° en 2012 : cinquante ans et six mois ; annuités : vingt-six. Sous
  // cinquante-cinq ans, le plus grand écart : six annuités, 30 %.
  const { annuites, facteur } = navigants(navigant(1962, 30, 50));
  assert.equal(annuites, 20);
  proche(facteur, 0.70, "le facteur de décote");
});

test("2014, cinquante-six ans et vingt annuités : l'écart à la somme", () => {
  // À cinquante-cinq ans ou plus, la somme seule : 56 + 20 = 76, quand 2014
  // demande 77. Une année, 5 %.
  const { annuites, facteur } = navigants(navigant(1958, 36, 56));
  assert.equal(annuites, 20);
  proche(facteur, 0.95, "le facteur de décote");
});

test("2021, cinquante-deux ans et vingt-huit annuités : les conditions de R. 426-11", () => {
  // L'article 26, II s'arrête en 2020 : cinquante-cinq ans, trente annuités,
  // 80. Écarts de trois ans à l'âge, de deux annuités : le plus grand, 15 %.
  const { annuites, facteur } = navigants(navigant(1969, 24, 52));
  assert.equal(annuites, 28);
  proche(facteur, 0.85, "le facteur de décote");
});

test("2012, cinquante et un ans et vingt-neuf annuités : sans décote, la majoration est servie", () => {
  // Âge du 1° atteint (cinquante ans et six mois), 51 + 29 = 80 ≥ 76 : le taux
  // plein. La majoration (version `age_du_taux_plein_de_2012`) court de février
  // 2012 à février 2023, ses soixante-deux ans : vingt-cinq annuités, 20 % du
  // plafond mensuel de chaque mois, 0,2 × (11 × 3 031 + 12 × (3 086 + 3 129 +
  // 3 170 + 3 218 + 3 269 + 3 311 + 3 377 + 3 428 × 3) + 3 666) = 86 227 €.
  const { facteur, resultat } = navigants(navigant(1961, 22, 51));
  proche(facteur, 1.0, "le facteur de décote");
  const majoration = (resultat.prestations_temporaires ?? []).find(
    (p) => p.code === "crpn_majoration_temporaire");
  assert.notEqual(majoration, undefined, "la majoration est servie");
  assert.equal(majoration.mois, 132);
  assert.ok(Math.abs(majoration.total - 86_227) <= 0.011, `le total : ${majoration.total}`);
});

/**
 * Depuis 2022 (version `trente_annuites_duree_seule`), la décote compte les
 * seules annuités de la caisse : « trente annuités acquises au titre des
 * services valables pour la retraite tels qu'ils sont définis à l'article
 * R. 426-13 » (R. 426-11, II, rédaction du décret n° 2021-1637), puis
 * « à l'article R. 6527-28 » (R. 6527-22 du code des transports). Les
 * trimestres d'un autre régime n'y entrent pas.
 */
function salariePuisNavigant(annee, salarie, entree, depart) {
  return Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: 2, jour_naissance: 1, sexe: "H",
    metiers: [
      { affiliation: "salarie_prive_non_cadre", age_debut: salarie, niveau_salaire: 1.0 },
      { affiliation: "personnel_navigant", age_debut: entree, niveau_salaire: 1.0 },
    ],
    age_liquidation: depart, macro,
  });
}

test("2026, vingt-quatre annuités de la caisse après huit ans de salariat : 30 % de décote", () => {
  // Né en 1972 : trente annuités (R. 6527-22). Vingt-quatre à la caisse, six
  // manquantes, 6 × 5 % = 30 %, quelles que soient ses huit années du régime
  // général.
  const { annuites, facteur } = navigants(salariePuisNavigant(1972, 22, 30, 54));
  assert.equal(annuites, 24);
  proche(facteur, 0.70, "le facteur de décote");
});

test("2022, né en 1965, vingt-trois annuités de la caisse à cinquante-sept ans : 5 %", () => {
  // Né en 1965, parti à cinquante-cinq ans ou plus : vingt-quatre annuités
  // (décret n° 2011-1500, article 26, III, 4°). Vingt-trois à la caisse, une
  // manquante, 5 %, malgré douze années de salariat.
  const { annuites, facteur } = navigants(salariePuisNavigant(1965, 22, 34, 57));
  assert.equal(annuites, 23);
  proche(facteur, 0.95, "le facteur de décote");
});
