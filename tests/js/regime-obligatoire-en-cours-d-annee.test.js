/**
 * L'année où un régime devient obligatoire en cours d'année
 * (`obligatoire_depuis`) ne cotise que depuis ce jour : l'ASV des médecins,
 * « à compter du 1er juillet 1972 », qui n'appelle pour 1972 qu'un semestre
 * (CARMF, rapport du directeur de 2012, p. 65 et 66) ; celle des auxiliaires
 * médicaux, le 1er juillet 1975 (décret n° 75-891), et des directeurs de
 * laboratoire, le 1er juillet 1981 (décret n° 81-1046). Le compte, les points
 * et la fiche de paie en font autant.
 *
 * Les attendus sont comptés sur le calendrier : les mois d'exercice qui
 * tombent de juillet à décembre. L'année où l'exercice commence, ses mois sont
 * les derniers de l'année ; celle où il cesse, les premiers.
 *
 *     node --test tests/js/regime-obligatoire-en-cours-d-annee.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import { AnneeCarriere, Carriere } from "../../moteur/js/carriere.js";
import { Contexte } from "../../moteur/js/contexte.js";
import { partDepuis, partObligatoire } from "../../moteur/js/droit/acquerir.js";
import { ficheDepuisBrut, partDuSalarie } from "../../moteur/js/remuneration.js";

const racine = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const simulateur = new Contexte(
  JSON.parse(readFileSync(join(racine, "moteur/donnees.json"), "utf8"))).simulateur();

/** Les mois cotisés depuis juillet, pour des mois d'exercice dans l'année. */
const depuisJuillet = (mois, avant, apres) => Math.round(partDepuis(mois / 12, avant, apres, 7) * 12);

test("l'année entière ne cotise que son second semestre", () => {
  assert.equal(depuisJuillet(12, true, true), 6);
  assert.equal(depuisJuillet(12, false, true), 6);
});

test("installé avant juillet, le second semestre ; après, ses mois", () => {
  assert.equal(depuisJuillet(10, false, true), 6); // depuis mars
  assert.equal(depuisJuillet(7, false, true), 6); // depuis juin
  assert.equal(depuisJuillet(4, false, true), 4); // depuis septembre
});

/**
 * L'ASV que la fiche de paie de l'année prélève au médecin de secteur 1 : sa part,
 * le tiers du total, le reste à l'assurance maladie. Trente consultations par an,
 * appelées à 60 % : à 20 F, 360 F l'année en 1972, soit 54,88 € ; à 22 F, 396 F en
 * 1973, soit 60,37 € (CARMF, Chronologie des chiffres 2017, pages 15 et 29 ; décret
 * n° 72-968, articles 6 et 10).
 */
function asvDuMedecin(annee, { macro, catalogue, affiliations, baremePrelevements } = simulateur) {
  const fiche = ficheDepuisBrut(baremePrelevements, macro, catalogue, affiliations,
    "medecin_liberal", annee, 60_000);
  return fiche.lignes.find((ligne) => ligne.code === "asv_conventionnes").salarie;
}

test("la fiche de paie du médecin prélève un semestre en 1972, l'année entière en 1973", () => {
  assert.ok(Math.abs(asvDuMedecin(1972) - 54.88 / 2) < 0.01, `${asvDuMedecin(1972)}`);
  assert.ok(Math.abs(asvDuMedecin(1973) - 60.37) < 0.01, `${asvDuMedecin(1973)}`);
});

test("au revenu annualisé d'une ligne, la fiche prélève la part de ses mois depuis juillet", () => {
  const asv = { obligatoire_depuis: "1972-07-01" };
  // Installé en septembre 1972 : ses quatre mois sont tous dus ; en avril, six sur neuf.
  const part = (fraction_annee) => {
    const lignes = [1972, 1973].map((annee) => new AnneeCarriere({ annee, affiliation: "medecin_liberal",
      trimestres_valides: 4, revenu: 60_000, fraction_annee: annee === 1972 ? fraction_annee : 1 }));
    const carriere = new Carriere({
      sexe: "H", annee_naissance: 1940, jour_naissance: 1, age_liquidation: 65, lignes });
    const [premiere] = carriere.lignes;
    assert.equal(partObligatoire(asv, 1972, carriere, premiere),
      partDuSalarie(simulateur.affiliations, carriere, premiere, 1972)("asv_conventionnes", asv));
    return partObligatoire(asv, 1972, carriere, premiere);
  };
  assert.ok(Math.abs(part(4 / 12) - 1) < 1e-9);
  assert.ok(Math.abs(part(9 / 12) - 6 / 9) < 1e-9);
});

test("qui cesse avant juillet ne doit rien ; après, ses mois depuis juillet", () => {
  assert.equal(depuisJuillet(6, true, false), 0); // jusqu'en juin
  assert.equal(depuisJuillet(5, true, false), 0); // jusqu'en mai
  assert.equal(depuisJuillet(9, true, false), 3); // jusqu'en septembre
});

test("entre deux emplois salariés, les mois comptent à leur date", () => {
  const asv = { obligatoire_depuis: "1972-07-01" };
  // Médecin de mars à août 1972 : juillet et août sont dus, deux mois sur six.
  const ligne = (annee, affiliation, mois_des_statuts, fraction_annee = 1) => new AnneeCarriere({
    annee, affiliation, trimestres_valides: 4, revenu: 60_000, fraction_annee, mois_des_statuts });
  const carriere = new Carriere({ sexe: "H", annee_naissance: 1940, jour_naissance: 1,
    age_liquidation: 65, lignes: [ligne(1971, "salarie_prive_non_cadre", []),
      ligne(1972, "salarie_prive_non_cadre",
        [["salarie_prive_non_cadre", 1, 2], ["salarie_prive_non_cadre", 9, 4]], 0.5),
      ligne(1972, "medecin_liberal", [["medecin_liberal", 3, 6]], 0.5),
      ligne(1973, "salarie_prive_non_cadre", [])] });
  const medecin = carriere.lignes.find(({ affiliation }) => affiliation === "medecin_liberal");
  assert.ok(Math.abs(partObligatoire(asv, 1972, carriere, medecin) - 2 / 6) < 1e-9,
    `${partObligatoire(asv, 1972, carriere, medecin)}`);
});
