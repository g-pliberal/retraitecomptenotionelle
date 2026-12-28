/**
 * Les deux tranches du salaire moyen des navigants (fiche
 * `crpn_pension_des_navigants`), servies par le moteur comme le texte l'écrit.
 *
 * « Le salaire moyen indexé de carrière […] est divisé en deux tranches […]. A
 * chacune d'elles est attribué, pour toute annuité validée à titre onéreux […],
 * un taux de pension égal à 1,85 % pour la première tranche et à 1,4 % pour la
 * seconde » (code des transports, R. 6527-43) ; la première s'arrête « à quatre
 * fois le plafond annuel […] en vigueur pour l'exercice considéré », la
 * deuxième à huit (R. 6527-44). C'est la moyenne qui se coupe, au plafond de
 * l'année d'effet, et non le salaire de chaque année au plafond de la sienne :
 * « Si Sqm ou Smimq > la limite de la 1ère tranche quotidienne soit k.PSSannuel
 * / 360 / IVSC », la caisse sert « [(Sqm x 1,40 %) + (k.PSSquotidien x (1,85 % -
 * 1,40 %))] » par annuité (notice 3124, « Calcul des pensions CRPN »). Chaque
 * salaire est d'abord « plafonné à la limite supérieure de la deuxième tranche »
 * (R. 426-5, a, puis R. 6527-36).
 *
 * Avant 2021, la première tranche s'arrête plus bas : 2,6 plafonds en 2005, 2,9 en
 * 2006, 3,2 en 2007, 3,5 depuis 2008 (R. 426-5, e), 3,55 en 2012 et 0,05 de plus
 * chaque année jusqu'à 3,95 en 2020 (décret n° 2011-1500, article 26, IV).
 *
 * Chaque attendu est posé à la main sur ces textes et les plafonds publiés, à vingt-cinq
 * annuités au plus : au-delà, les moins bonnes ne comptent qu'en partie
 * (`crpn-vingt-cinq-meilleures.test.js`).
 *
 *     node --test tests/js/crpn-tranches-du-salaire.test.js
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
 * Un pilote né en janvier `ne`, parti en janvier `depart` ; `salaires` : le mois de janvier où
 * chacun commence, et son multiple du salaire moyen.
 */
function pilote(ne, depart, salaires) {
  return Carriere.depuisParcours({
    annee_naissance: ne, mois_naissance: 1, jour_naissance: 1, sexe: "H",
    metiers: salaires.map(([annee, niveau]) => (
      { affiliation: "personnel_navigant", age_debut: annee - ne, niveau_salaire: niveau })),
    age_liquidation: depart - ne, macro,
  });
}

/** Ses deux tranches de pension, avant la décote, et ses annuités. */
function tranches(carriere) {
  const servies = new Map(moteur.calculer(carriere).pensions_par_regime
    .map((pension) => [pension.regime, pension]));
  const [trimestres, taux] = servies.get("crpnpac").navigants;
  return { annuites: trimestres / 4, premiere: servies.get("crpnpac").montant / taux,
    deuxieme: (servies.get("crpnpac_tranche_2")?.montant ?? 0) / taux };
}

/** Le salaire moyen, chaque année à huit plafonds au plus, aux euros de janvier `depart`. */
function salaireMoyen(carriere, depart) {
  const lignes = carriere.lignes.filter((ligne) => ligne.cotise && ligne.annee < depart);
  return lignes.reduce((somme, { annee, revenu }) => somme
    + Math.min(revenu, 8 * macro.plafond_securite_sociale.valeur(annee))
      * macro.coefficientRevalorisationPorteeAuCompte(annee, depart, 1), 0) / lignes.length;
}

const proche = (valeur, attendu, message, ecart = 0.5) => assert.ok(
  Math.abs(valeur - attendu) <= ecart, `${message} : ${valeur} au lieu de ${attendu}`);

test("le salaire moyen se coupe à quatre plafonds de l'année d'effet", () => {
  // Vingt-cinq annuités, de 2000 à 2024, à cinq fois le salaire moyen ; plafond de 2025, 47 100 €.
  const carriere = pilote(1970, 2025, [[2000, 5]]);
  const moyen = salaireMoyen(carriere, 2025);
  const { annuites, premiere, deuxieme } = tranches(carriere);
  assert.equal(annuites, 25);
  assert.ok(moyen > 4 * 47_100);
  proche(premiere, 0.0185 * 25 * 4 * 47_100, "la première tranche");
  proche(deuxieme, 0.014 * 25 * (moyen - 4 * 47_100), "la deuxième");
});

test("un salaire qui n'a passé quatre plafonds que sur la fin reste dans la première tranche", () => {
  // Deux fois le salaire moyen jusqu'en 2014, six fois ensuite : la moyenne tient sous quatre
  // plafonds, et toute la pension est à 1,85 %.
  const carriere = pilote(1970, 2025, [[2000, 2], [2015, 6]]);
  const moyen = salaireMoyen(carriere, 2025);
  assert.ok(carriere.lignes.at(-2).revenu > 4 * 46_368, "au-delà de quatre plafonds en 2024");
  assert.ok(moyen < 4 * 47_100);
  const { premiere, deuxieme } = tranches(carriere);
  proche(premiere, 0.0185 * 25 * moyen, "la première tranche");
  assert.equal(deuxieme, 0);
});

test("chaque salaire est plafonné à huit plafonds de son année", () => {
  const [douze, quinze] = [12, 15].map((niveau) => tranches(pilote(1970, 2025, [[2000, niveau]])));
  assert.deepEqual(douze, quinze);
  let huitPlafonds = 0;
  for (let annee = 2000; annee < 2025; annee += 1) {
    huitPlafonds += 8 * macro.plafond_securite_sociale.valeur(annee)
      * macro.coefficientRevalorisationPorteeAuCompte(annee, 2025, 1);
  }
  proche(quinze.deuxieme, 0.014 * (huitPlafonds - 25 * 4 * 47_100), "la deuxième tranche");
});

for (const [annee, limite, plafond] of [
  [2005, 2.6, 30_192], [2006, 2.9, 31_068], [2007, 3.2, 32_184], [2008, 3.5, 33_276],
  [2011, 3.5, 35_352], [2012, 3.55, 36_372], [2013, 3.6, 37_032], [2016, 3.75, 38_616],
  [2020, 3.95, 41_136], [2021, 4, 41_136], [2022, 4, 41_136], [2024, 4, 46_368],
]) {
  test(`en ${annee}, la première tranche s'arrête à ${limite} plafonds`, () => {
    const { annuites, premiere } = tranches(pilote(annee - 56, annee, [[annee - 24, 10]]));
    assert.equal(annuites, 24);
    proche(premiere, 0.0185 * 24 * limite * plafond, "la première tranche");
  });
}
