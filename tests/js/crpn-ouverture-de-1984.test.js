/**
 * L'ouverture du droit à la pension des navigants de 1984 à 1995 (fiche
 * `crpn_ouverture_du_droit`, version `cinquante_ans_de_1984`), et la
 * minoration de la pension prise avant cinquante ans (fiche `decote_crpn`,
 * version `minoration_de_1984`), servies par le moteur comme le texte l'écrit.
 *
 * Code de l'aviation civile, rédactions du 1er juillet 1984 :
 * - R. 426-15-1 : « L'entrée en jouissance de la pension [...] ne peut être
 *   antérieure à la date à laquelle l'intéressé a atteint l'âge de cinquante
 *   ans. Toutefois, l'entrée en jouissance prend effet immédiatement lorsque la
 *   cessation d'activité est postérieure à l'âge de quarante-cinq ans
 *   accomplis, pour l'affilié qui compte vingt-cinq annuités valables pour la
 *   retraite et qui demande la liquidation anticipée de sa pension, sous
 *   réserve des réductions prévues » ;
 * - R. 426-18 : la pension ainsi anticipée est « affectée des coefficients de
 *   minoration suivants », selon l'« âge atteint par l'intéressé à la date
 *   d'entrée en jouissance » : 0,65 à 45 ans, 0,73 à 46, 0,81 à 47, 0,88 à 48,
 *   0,95 à 49 ;
 * - R. 426-15-2 : « Lorsque l'intéressé ne réunit pas quinze ans de services,
 *   l'entrée en jouissance de la pension proportionnelle [...] ne peut être
 *   antérieure à [...] soixante ans », sauf, pour les « affiliés en activité de
 *   navigant », à cinquante ans s'ils ont « été affiliés pour la première fois
 *   [...] à une date antérieure d'au moins quinze ans à la date d'entrée en
 *   jouissance ».
 *
 * Chaque attendu est posé à la main sur ces textes. L'affilié naît le
 * 1er février ; sa pension prend effet le jour de son anniversaire, et il
 * compte une annuité par année de navigation.
 *
 *     node --test tests/js/crpn-ouverture-de-1984.test.js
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

/**
 * Un affilié né le 1er février `annee`, parti à `depart` ans ; `metiers` est
 * une liste de [statut, âge d'entrée], « N » pour navigant, « S » pour salarié.
 */
function affilie(annee, metiers, depart) {
  return Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: 2, jour_naissance: 1, sexe: "H",
    metiers: metiers.map(([statut, age]) => ({
      affiliation: statut === "N" ? "personnel_navigant" : "salarie_prive_non_cadre",
      age_debut: age, niveau_salaire: 1.0,
    })),
    age_liquidation: depart, macro,
  });
}

/** La pension de la caisse au départ demandé, ou `null` si elle ne s'y ouvre pas. */
function pensionDeLaCaisse(carriere) {
  const resultat = moteur.calculer(carriere);
  const pension = (resultat.pensions_par_regime ?? []).find((p) => p.regime === "crpnpac");
  if (!resultat.liquidation_ouverte || pension === undefined || !pension.navigants) {
    return null;
  }
  return {
    annuites: pension.navigants[0] / 4, facteur: pension.navigants[1],
    effet: pension.date_effet ?? null,
  };
}

const CAS = [
  // [titre, naissance, métiers, départ, coefficient attendu, ou null si refusé]
  ["1989, quarante-cinq ans et vingt-cinq annuités : 0,65", 1944, [["N", 20]], 45, 0.65],
  ["1990, quarante-six ans et vingt-cinq annuités : 0,73", 1944, [["N", 21]], 46, 0.73],
  ["1990, quarante-sept ans et vingt-six annuités : 0,81", 1943, [["N", 21]], 47, 0.81],
  ["1990, quarante-huit ans et vingt-six annuités : 0,88", 1942, [["N", 22]], 48, 0.88],
  ["1990, quarante-neuf ans et vingt-sept annuités : 0,95", 1941, [["N", 22]], 49, 0.95],
  ["1988, cinquante ans et vingt-huit annuités : aucun coefficient", 1938, [["N", 22]], 50, 1.0],
  ["1989, quarante-six ans et vingt-quatre annuités : refusé", 1943, [["N", 22]], 46, null],
  // La cessation d'activité doit suivre les quarante-cinq ans accomplis.
  ["1991, vingt-cinq annuités, cessation à quarante-quatre ans : refusé à quarante-sept",
    1944, [["N", 19], ["S", 44]], 47, null],
  ["1994, vingt-cinq annuités, cessation à quarante-quatre ans : ouvert à cinquante",
    1944, [["N", 19], ["S", 44]], 50, 1.0],
  // Quinze ans de services, ou quinze ans depuis la première affiliation.
  ["1988, cinquante ans et quinze annuités : ouvert", 1938, [["N", 35]], 50, 1.0],
  ["1988, cinquante ans et treize annuités, affilié depuis treize ans : refusé",
    1938, [["N", 37]], 50, null],
  ["1990, douze annuités en activité, affilié depuis vingt-deux ans : ouvert",
    1938, [["N", 30], ["S", 35], ["N", 45]], 52, 1.0],
  ["1990, dix annuités, sorti de la caisse à trente-cinq ans : refusé à cinquante-cinq",
    1935, [["N", 25], ["S", 35]], 55, null],
  ["1995, dix annuités, sorti de la caisse à trente-cinq ans : ouvert à soixante",
    1935, [["N", 25], ["S", 35]], 60, 1.0],
  // L'exception de l'affilié en activité avance l'âge, sans jamais le porter
  // au-delà des soixante ans de R. 426-15-2.
  ["1990, quatorze annuités, navigant depuis quarante-sept ans : ouvert à soixante",
    1930, [["S", 20], ["N", 46]], 60, 1.0],
  // Hors de la version, rien ne change : ces deux cas ne disent pas le droit
  // (la version d'avant 1984 est supposée ; de 1995 à 2011, l'anticipation
  // attend la valeur N), ils gardent le modèle d'y toucher.
  ["1982, quarante-huit ans et vingt-six annuités : avant 1984, refusé", 1934, [["N", 22]], 48,
    null],
  ["1998, quarante-huit ans et vingt-six annuités : après 1995, refusé", 1950, [["N", 22]], 48,
    null],
];

for (const [titre, naissance, metiers, depart, coefficient] of CAS) {
  test(titre, () => {
    const pension = pensionDeLaCaisse(affilie(naissance, metiers, depart));
    if (coefficient === null) {
      assert.equal(pension, null, `la caisse ne s'ouvre pas : ${JSON.stringify(pension)}`);
      return;
    }
    assert.notEqual(pension, null, "la caisse s'ouvre");
    // Au départ demandé, et non plus tard.
    assert.equal(pension.effet ?? `${naissance + depart}-02-01`, `${naissance + depart}-02-01`);
    assert.ok(Math.abs(pension.facteur - coefficient) <= 1e-9,
      `le coefficient : ${pension.facteur}, attendu ${coefficient}`);
  });
}
