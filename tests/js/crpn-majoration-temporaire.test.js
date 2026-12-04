/**
 * La majoration temporaire des navigants (fiche `crpn_majoration_temporaire`),
 * servie par le moteur à côté de la pension de la caisse, de son âge de début
 * à son âge de fin, comme prestation temporaire (`droit/temporaire.js`).
 *
 * Depuis 2005, 0,8 % du plafond mensuel de la sécurité sociale par annuité,
 * vingt-cinq au plus (R. 426-16-1 du code de l'aviation civile, puis R. 6527-46
 * du code des transports) : de cinquante ans à soixante ans de 2005 à 2011 ;
 * depuis 2012, à la pension sans décote, de l'âge de l'article 26, II du
 * décret n° 2011-1500 (cinquante-cinq ans depuis 2021) à l'âge légal, si
 * l'affilié a les annuités de l'ouverture de l'année d'effet (article 26, I :
 * seize en 2012, un demi de plus chaque année, vingt depuis 2020). Le plafond
 * est celui « en vigueur » de chaque mois servi jusqu'en novembre 2023, puis
 * celui de la date de liquidation ; de soixante-deux ans à l'âge légal, la
 * majoration est doublée, dans la limite de 40 % du plafond mensuel, pour qui a
 * la durée du taux plein sans avoir droit à la carrière longue.
 *
 * Les plafonds mensuels sont ceux que l'arrêté de chaque année publie : 2 682 €
 * en 2007, 2 773 € en 2008, 3 170 € en 2015, 3 218 € en 2016, 3 269 € en
 * 2017, 3 311 € en 2018, 3 377 € en 2019, 3 428 € de 2020 à 2022, 4 005 € en
 * 2026. Chaque montant attendu est posé à la main.
 *
 *     node --test tests/js/crpn-majoration-temporaire.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { DateMois } from "../../moteur/js/calendrier.js";
import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { majorationDesNavigants } from "../../moteur/js/droit/temporaire.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { FichesDatees } from "../../moteur/js/regimes.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const macro = new DonneesMacro(paquet);
const moteur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT }).scenarioActuel;
const fiches = new FichesDatees(paquet);
const MAJORATION = "crpn_majoration_temporaire";

/** Un navigant né le 1er du mois (février par défaut), navigant de `entree` ans à son départ à `depart` ans. */
function navigant(annee, entree, depart, mois = 2) {
  return Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: mois, jour_naissance: 1, sexe: "H",
    metiers: [{ affiliation: "personnel_navigant", age_debut: entree, niveau_salaire: 1.0 }],
    age_liquidation: depart, macro,
  });
}

function majorationDe(carriere) {
  const resultat = moteur.calculer(carriere);
  return (resultat.prestations_temporaires ?? []).find((p) => p.code === MAJORATION) ?? null;
}

const proche = (valeur, attendu, message) =>
  assert.ok(Math.abs(valeur - attendu) <= 0.011, `${message} : ${valeur} au lieu de ${attendu}`);

test("2026 : 801 € par mois de cinquante-cinq ans à l'âge légal, soixante-quatre ans", () => {
  // Né le 1er février 1971, navigant de 25 à 55 ans : trente annuités, parti
  // sans décote le 1er février 2026 (version `doublement_de_2023`). 0,8 % ×
  // 4 005 € × 25 = 801 € par mois, au plafond de la date de liquidation, de
  // février 2026 à février 2035, ses soixante-quatre ans : 108 mois, 86 508 €.
  // Avec 120 trimestres pour 172, pas de doublement.
  const majoration = majorationDe(navigant(1971, 25, 55));
  assert.notEqual(majoration, null, "la majoration est servie");
  assert.equal(majoration.regime, "crpnpac");
  assert.equal(majoration.version, "doublement_de_2023");
  assert.equal(String(majoration.debut), String(new DateMois(2026, 2)));
  assert.equal(String(majoration.fin), String(new DateMois(2035, 2)));
  assert.equal(majoration.mois, 108);
  assert.equal(majoration.paliers.length, 1);
  proche(majoration.paliers[0].mensualite, 801, "la mensualité");
  proche(majoration.total, 86_508, "le total");
  assert.deepEqual(majoration.annuites[0], [2026, 801 * 11]);
});

test("2015 : le plafond en vigueur de chaque mois, de cinquante-cinq ans à soixante-deux", () => {
  // Né le 1er février 1960, navigant de 22 à 55 ans : trente-trois annuités,
  // vingt-cinq retenues, parti sans décote le 1er février 2015 (version
  // `age_du_taux_plein_de_2012`) ; l'âge de l'article 26, II est de cinquante-
  // deux ans en 2015, les annuités de l'ouverture dix-sept et demie. De
  // février 2015 à février 2022, ses soixante-deux ans, 20 % du plafond
  // mensuel de chaque mois : 0,2 × (11 × 3 170 + 12 × (3 218 + 3 269 + 3 311 +
  // 3 377 + 3 428 + 3 428) + 3 428) = 55 734 €.
  const majoration = majorationDe(navigant(1960, 22, 55));
  assert.notEqual(majoration, null, "la majoration est servie");
  assert.equal(majoration.version, "age_du_taux_plein_de_2012");
  assert.equal(String(majoration.debut), String(new DateMois(2015, 2)));
  assert.equal(String(majoration.fin), String(new DateMois(2022, 2)));
  proche(majoration.paliers[0].mensualite, 634, "la mensualité de 2015");
  proche(majoration.total, 55_734, "le total");
});

test("2007 : de cinquante à soixante ans, sans condition de décote", () => {
  // Né le 1er février 1955, navigant de 25 à 52 ans, parti le 1er février
  // 2007 (version `plafond_mensuel_de_2005`) : 0,8 % × 2 682 € × 25 =
  // 536,40 € en 2007, 554,60 € en 2008, jusqu'à février 2015, ses soixante ans.
  const majoration = majorationDe(navigant(1955, 25, 52));
  assert.notEqual(majoration, null, "la majoration est servie");
  assert.equal(majoration.version, "plafond_mensuel_de_2005");
  assert.equal(String(majoration.debut), String(new DateMois(2007, 2)));
  assert.equal(String(majoration.fin), String(new DateMois(2015, 2)));
  proche(majoration.paliers[0].mensualite, 536.40, "la mensualité de 2007");
  proche(majoration.paliers[1].mensualite, 554.60, "la mensualité de 2008");
});

test("dès le 1er novembre 2023, le plafond de la date d'effet", () => {
  // Né le 1er novembre 1968, navigant de 25 à 55 ans, parti le 1er novembre
  // 2023 : R. 6527-46, dans sa rédaction de ce jour, prend le plafond « en
  // vigueur à la date d'effet de la liquidation », 3 666 € en 2023 ; 0,2 ×
  // 3 666 € = 733,20 € chaque mois, sans suivre le plafond de 2024.
  const majoration = majorationDe(navigant(1968, 25, 55, 11));
  assert.notEqual(majoration, null, "la majoration est servie");
  assert.equal(String(majoration.debut), String(new DateMois(2023, 11)));
  assert.equal(majoration.paliers.length, 1);
  proche(majoration.paliers[0].mensualite, 733.20, "la mensualité");
  proche(majoration.total, 733.20 * majoration.mois, "le total");
});

test("une pension décotée n'a pas de majoration depuis 2012", () => {
  // Né le 1er février 1971, navigant de 29 à 55 ans : vingt-six annuités pour
  // trente, la pension de 2026 est décotée de 20 % (R. 6527-22).
  assert.equal(majorationDe(navigant(1971, 29, 55)), null);
});

test("sans les annuités de l'ouverture de l'année d'effet, pas de majoration", () => {
  // Né le 1er février 1956, navigant de 45 à 60 ans : quinze annuités, quand
  // l'ouverture en demande dix-huit en 2016 (article 26, I, 5°).
  assert.equal(majorationDe(navigant(1956, 45, 60)), null);
});

test("avant 2005, la majoration n'est pas encore servie", () => {
  // La limite de la deuxième tranche de 1995 et le plafond de 1984 restent à
  // lire : la version ne s'exécute pas.
  assert.equal(majorationDe(navigant(1945, 25, 55)), null);
});

/** Les faits d'un navigant né le 1er février 1969, parti le 1er février 2024. */
function faits(autres = {}) {
  const naissance = new DateMois(1969, 2);
  return {
    effet: new DateMois(2024, 2), anneeEffet: 2024, annuites: 25, sansDecote: true,
    dateDeLAge: (age) => naissance.plusMois(Math.round(age * 12)), ageLegal: 64,
    dureeDuTauxPlein: false, carriereLongue: false,
    plafondMensuel: () => 3_864, ...autres,
  };
}

test("de soixante-deux ans à l'âge légal, la majoration est doublée", () => {
  // 0,8 % × 3 864 € × 25 = 772,80 € de 55 à 62 ans ; doublée, 1 545,60 €, au
  // plus 40 % × 3 864 € = 1 545,60 €, de février 2031 à février 2033.
  const regle = fiches.regle(MAJORATION, "2024-02-01");
  const servie = majorationDesNavigants(regle, faits({ dureeDuTauxPlein: true }));
  assert.equal(servie.paliers.length, 2);
  proche(servie.paliers[0].mensualite, 772.80, "avant soixante-deux ans");
  assert.equal(String(servie.paliers[1].du), String(new DateMois(2031, 2)));
  proche(servie.paliers[1].mensualite, 1_545.60, "doublée");
  proche(servie.total, 772.80 * 84 + 1_545.60 * 24, "le total");
});

test("ni sans la durée du taux plein, ni avec la carrière longue", () => {
  const regle = fiches.regle(MAJORATION, "2024-02-01");
  for (const autres of [{}, { dureeDuTauxPlein: true, carriereLongue: true }]) {
    const servie = majorationDesNavigants(regle, faits(autres));
    assert.equal(servie.paliers.length, 1);
    proche(servie.total, 772.80 * 108, "le total");
  }
});
