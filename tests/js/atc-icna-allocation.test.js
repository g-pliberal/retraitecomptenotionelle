/**
 * L'allocation temporaire complémentaire des ingénieurs du contrôle de la
 * navigation aérienne (ICNA), servie par le moteur à côté de la pension
 * civile : la première prestation temporaire du scénario 1
 * (`moteur/js/droit/temporaire.js`), servie de la radiation pendant huit ou
 * treize ans, hors de la pension viagère.
 *
 * Les attendus sont ceux du dossier du projet `architecture/atc-icna/`
 * (`cas_chiffres.py`), posés à la main sur la loi n° 89-1007, article 6-1,
 * dans ses six rédactions, et sur les arrêtés de l'indemnité spéciale de
 * qualification d'un premier contrôleur (fiche
 * `indemnite_speciale_qualification_icna`) : la version se choisit à la date
 * de radiation, le taux et l'indemnité au mois de perception, chaque
 * mensualité arrondie au centime. L'exemple de la DGAC (note technique du
 * 29 septembre 2017, NOR TRAA1726303N, § 5.1) donne les taux par période
 * d'un ICNA radié le 1er juillet 2015.
 *
 * L'arrondi au centime monte au demi-centime : 75 % × 721,34 € = 541,005 €,
 * servis 541,01 €. Le dossier du projet, calculé en flottants Python, rendait
 * 541,00 € pour certaines : ses cas 2 et 4 sont ici plus hauts de 0,24 € et
 * 0,30 €, recalculés en décimal exact au demi-centime montant.
 *
 *     node --test tests/js/atc-icna-allocation.test.js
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
const ALLOCATION = "atc_icna_allocation";

function moteurSur(donnees) {
  return new Simulateur(donnees, { ...PARAMETRES_DEFAUT }).scenarioActuel;
}
const moteur = moteurSur(paquet);

/** Un ICNA né le 1er du mois, ICNA de `debutIcna` ans à sa radiation à `depart` ans. */
function icna({ annee, mois = 1, debutIcna, depart, avant = null }) {
  const metiers = [];
  if (avant !== null) {
    metiers.push({ affiliation: avant.affiliation, age_debut: avant.age, niveau_salaire: 1.0 });
  }
  metiers.push({ affiliation: "icna", age_debut: debutIcna, niveau_salaire: 1.4 });
  return Carriere.depuisParcours({
    annee_naissance: annee, mois_naissance: mois, jour_naissance: 1, sexe: "H",
    metiers, age_liquidation: depart, macro,
  });
}

function allocationDe(resultat) {
  return (resultat.prestations_temporaires ?? []).find((p) => p.code === ALLOCATION) ?? null;
}

const proche = (valeur, attendu, message) =>
  assert.ok(Math.abs(valeur - attendu) <= 0.011, `${message} : ${valeur} au lieu de ${attendu}`);

test("le cas 5 : radié en 2018 à cinquante-deux ans, treize ans à 150, 118 puis 64 %", () => {
  // Né le 1er avril 1966, salarié de 22 à 30 ans, ICNA de 30 à 52 ans : radié
  // sur sa demande le 1er avril 2018 (version `cinquante_deux_ans`). Treize
  // ans, d'avril 2018 à mars 2031 : 237 626,73 € au texte, l'indemnité tenue
  // à 1 976,11 € après 2026.
  const carriere = icna({ annee: 1966, mois: 4, debutIcna: 30, depart: 52,
    avant: { affiliation: "salarie_prive_cadre", age: 22 } });
  const allocation = allocationDe(moteur.calculer(carriere));
  assert.notEqual(allocation, null, "l'allocation est servie");
  assert.equal(allocation.regime, "atc_icna");
  assert.equal(allocation.version, "cinquante_deux_ans");
  assert.deepEqual([allocation.debut.annee, allocation.debut.mois], [2018, 4]);
  assert.deepEqual([allocation.fin.annee, allocation.fin.mois], [2031, 4]);
  assert.equal(allocation.mois, 156);
  proche(allocation.total, 237626.73, "le total sur treize ans");
  // Le premier mois : 150 % × 1 185,54 € = 1 778,31 €.
  proche(allocation.paliers[0].mensualite, 1778.31, "la première mensualité");
  // Les annuités couvrent les treize ans, et leur somme est le total.
  proche(allocation.annuites.reduce((s, [, m]) => s + m, 0), allocation.total, "les annuités");
  assert.equal(allocation.annuites[0][0], 2018);
  assert.equal(allocation.annuites.at(-1)[0], 2031);
});

test("l'exemple de la DGAC : radié le 1er juillet 2015, les taux de chaque période", () => {
  // Note technique du 29 septembre 2017, § 5.1 : 118 % jusqu'au 31 décembre
  // 2016, 150 % du 1er janvier au 30 juin 2017, 118 % du 1er juillet 2017 au
  // 30 juin 2023, 64 % du 1er juillet 2023 au 30 juin 2028. 202 153,44 € au
  // texte.
  const carriere = icna({ annee: 1963, mois: 7, debutIcna: 27, depart: 52 });
  const allocation = allocationDe(moteur.calculer(carriere));
  assert.notEqual(allocation, null, "l'allocation est servie");
  assert.equal(allocation.version, "radies_2015_et_2016");
  const periodes = [];
  for (const palier of allocation.paliers) {
    const precedente = periodes.at(-1);
    if (precedente && precedente.taux === palier.taux) {
      precedente.au = palier.au;
    } else {
      periodes.push({ du: palier.du, au: palier.au, taux: palier.taux });
    }
  }
  assert.deepEqual(periodes.map(({ du, au, taux }) => [
    `${du.annee}-${du.mois}`, `${au.annee}-${au.mois}`, taux]), [
    ["2015-7", "2016-12", 1.18], ["2017-1", "2017-6", 1.5],
    ["2017-7", "2023-6", 1.18], ["2023-7", "2028-6", 0.64]]);
  proche(allocation.total, 202153.44, "le total");
});

test("le cas 4 : radié le 1er janvier 2000, 75 % pendant huit ans, francs puis euros", () => {
  const carriere = icna({ annee: 1950, debutIcna: 40, depart: 50 });
  const allocation = allocationDe(moteur.calculer(carriere));
  assert.notEqual(allocation, null, "l'allocation est servie");
  assert.equal(allocation.version, "huit_ans");
  assert.equal(allocation.mois, 96);
  // 75 % × 145 % × 2 598 F / 6,55957 = 430,72 € par mois au premier semestre.
  proche(allocation.paliers[0].mensualite, 430.72, "la première mensualité");
  // Le demi-centime monte : 75 % × 721,34 € = 541,005 €.
  proche(allocation.paliers[3].mensualite, 541.01, "la mensualité du second semestre 2001");
  proche(allocation.total, 62015.76, "le total (62 015,46 € au dossier, + 0,30 €)");
});

test("le cas 3 : radié le 1er juillet 2005, 108 % jusqu'en 2006, puis 118 et 64 %", () => {
  const carriere = icna({ annee: 1955, mois: 7, debutIcna: 35, depart: 50 });
  const allocation = allocationDe(moteur.calculer(carriere));
  assert.notEqual(allocation, null, "l'allocation est servie");
  assert.equal(allocation.version, "treize_ans_radies_2004_a_2006");
  proche(allocation.total, 154416.66, "le total");
});

test("la borne de 1998 : rien au radié de décembre 1997, l'allocation au radié de janvier 1998", () => {
  const decembre = icna({ annee: 1947, mois: 12, debutIcna: 43, depart: 50 });
  assert.equal(allocationDe(moteur.calculer(decembre)), null);
  const janvier = icna({ annee: 1948, debutIcna: 42, depart: 50 });
  const allocation = allocationDe(moteur.calculer(janvier));
  assert.notEqual(allocation, null, "l'allocation est servie");
  proche(allocation.total, 54640.08, "le total du cas 2 (54 639,84 € au dossier, + 0,24 €)");
});

test("titularisé en 2008, radié avant quinze ans de services dans le corps : rien", () => {
  // Article 6-1, rédaction de 2006 : « quinze années de services effectifs
  // accomplis dans ce corps pour ceux titularisés dans le corps à compter du
  // 1er janvier 2007 ». Né en 1966, ICNA de 42 à 52 ans : dix ans.
  const carriere = icna({ annee: 1966, mois: 4, debutIcna: 42, depart: 52,
    avant: { affiliation: "salarie_prive_cadre", age: 22 } });
  assert.equal(allocationDe(moteur.calculer(carriere)), null);
});

test("l'ICNA qui a quitté le corps des années avant son départ n'a pas d'allocation", () => {
  // Article 6-1 : « les ingénieurs [...] radiés des cadres » ; né en 1960,
  // ICNA de 25 à 40 ans, salarié ensuite, parti à 62 ans : il n'est pas radié
  // du corps, qu'il a quitté à 40 ans.
  const carriere = Carriere.depuisParcours({
    annee_naissance: 1960, jour_naissance: 1, sexe: "H", macro, age_liquidation: 62,
    metiers: [{ affiliation: "icna", age_debut: 25, niveau_salaire: 1.4 },
      { affiliation: "salarie_prive_cadre", age_debut: 40, niveau_salaire: 1.0 }],
  });
  assert.equal(allocationDe(moteur.calculer(carriere)), null);
});

test("sur sa demande avant cinquante-deux ans, depuis 2017 : rien", () => {
  // Rédaction de la loi n° 2016-1917 : « sur leur demande à compter de leur
  // cinquante-deuxième anniversaire ». Né en avril 1966, parti à 51 ans.
  const carriere = icna({ annee: 1966, mois: 4, debutIcna: 30, depart: 51,
    avant: { affiliation: "salarie_prive_cadre", age: 22 } });
  assert.equal(allocationDe(moteur.calculer(carriere)), null);
});

test("titularisé en 2017, seize ans dans le corps ne suffisent pas", () => {
  // « dix-sept années [...] pour ceux titularisés dans le corps à compter du
  // 1er janvier 2017 » : né en 1981, ICNA de 36 à 52 ans (2017 à 2033), seize
  // ans, que les quinze des titularisés de 2007 à 2016 auraient admis.
  const seize = icna({ annee: 1981, debutIcna: 36, depart: 52,
    avant: { affiliation: "salarie_prive_cadre", age: 22 } });
  assert.equal(allocationDe(moteur.calculer(seize)), null);
  const dixSept = icna({ annee: 1981, debutIcna: 35, depart: 52,
    avant: { affiliation: "salarie_prive_cadre", age: 22 } });
  assert.notEqual(allocationDe(moteur.calculer(dixSept)), null, "dix-sept ans, entré en 2016");
});

test("qui n'est pas ICNA n'a pas d'allocation, et le résultat le dit vide", () => {
  const carriere = Carriere.depuisParcours({
    annee_naissance: 1966, mois_naissance: 4, jour_naissance: 1, sexe: "H", macro,
    metiers: [{ affiliation: "policier", age_debut: 25, niveau_salaire: 1.2 }],
    age_liquidation: 57,
  });
  assert.deepEqual(moteur.calculer(carriere).prestations_temporaires, []);
});

test("la fiche pilote : un taux retouché dans une copie du paquet déplace l'allocation", () => {
  const copie = structuredClone(paquet);
  const version = copie.fiches_datees[ALLOCATION].versions
    .find((v) => v.id === "cinquante_deux_ans");
  version.parametres.percoit_l_isq[0].taux = 1.0;
  const carriere = icna({ annee: 1966, mois: 4, debutIcna: 30, depart: 52,
    avant: { affiliation: "salarie_prive_cadre", age: 22 } });
  const allocation = allocationDe(moteurSur(copie).calculer(carriere));
  proche(allocation.paliers[0].mensualite, 1185.54, "100 % de l'indemnité");
});

test("le simulateur dit l'allocation au scénario 1, et ne dit rien sans elle", () => {
  const carriere = icna({ annee: 1966, mois: 4, debutIcna: 30, depart: 52,
    avant: { affiliation: "salarie_prive_cadre", age: 22 } });
  const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });
  const donnees = simulateur.simuler(carriere).dictionnaire();
  const [allocation] = donnees.scenarios.actuel.prestations_temporaires;
  assert.equal(allocation.code, ALLOCATION);
  proche(allocation.total, 237626.73, "le total");
  const prive = Carriere.depuisParcours({
    annee_naissance: 1966, sexe: "H", macro, age_liquidation: 64,
    metiers: [{ affiliation: "salarie_prive_cadre", age_debut: 22, niveau_salaire: 1.0 }],
  });
  assert.equal("prestations_temporaires" in simulateur.simuler(prive).dictionnaire().scenarios.actuel,
    false);
});
