/**
 * L'AVPF ET L'AVA DANS LA MAJORATION DU MINIMUM CONTRIBUTIF, depuis le 1er
 * septembre 2023 : elle compte les périodes cotisées « et, dans la limite d'un
 * plafond fixé par décret, [les] périodes validées en application des articles
 * L. 381-1 et L. 381-2 » (L. 351-10, LEGIARTI000047453225), vingt-quatre trimestres
 * au plus (D. 351-2-2). Deux comptes, que la limite de quatre trimestres par an ne
 * borne pas de même :
 *
 *   - le seuil de 120 trimestres : quatre au plus « par année civile tous régimes de
 *     base confondus » (circulaire Cnav n° 2009/17, point 21) ;
 *   - le calcul : la durée cotisée au seul régime général (circulaire Cnav n° 2005/30,
 *     points 511 et 512) ; entre deux régimes, « il n'y a pas lieu de limiter à quatre le
 *     nombre de trimestres cotisés » d'une même année (point 513). Ceux d'un autre régime
 *     n'ôtent rien à l'AVPF du régime général, les siens lui laissent la place qui reste.
 *
 *     node --test tests/js/avpf-au-minimum.test.js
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

/** Le minimum et sa majoration, par an, au 1er janvier 2026 et au 1er janvier 2023. */
const EN_2026 = { base: 9075.50, majoration: 10847.22 - 9075.50 };
const EN_2023 = { base: 8209.61, majoration: 8970.86 - 8209.61 };

/**
 * La pension du régime général d'un salarié à petit salaire depuis le 1er janvier de
 * l'année de ses 37 ans, au foyer sous l'AVPF de 1998 à `fin`, qui exerce ces années-là
 * un second métier, parti à 67 ans, le 1er juillet : 122 trimestres au régime général.
 */
function pensionDuGeneral(second, { naissance = 1959, fin = 2003 } = {}) {
  const foyer = new Map();
  for (let annee = 1998; annee <= fin; annee += 1) {
    foyer.set(annee, "education_enfant");
  }
  const age = (annee) => annee - naissance - 0.45;
  const carriere = Carriere.depuisParcours({
    annee_naissance: naissance, mois_naissance: 6, jour_naissance: 15, sexe: "H",
    age_liquidation: 67, macro, interruptions: foyer,
    metiers: [
      { affiliation: "salarie_prive_non_cadre", age_debut: age(naissance + 37),
        niveau_salaire: 0.35 },
      { affiliation: second, age_debut: age(1998), age_fin: age(fin + 1), niveau_salaire: 0.5,
        cumul: true },
    ],
  });
  return moteur.calculer(carriere).pensions_par_regime
    .find((pension) => pension.regime === "regime_general").montant;
}

// La caisse tronque au centime le minimum et sa majoration, chacun de son côté : deux centimes.
const proche = (valeur, attendu) => assert.ok(Math.abs(valeur - attendu) <= 0.02,
  `${valeur} au lieu de ${attendu}`);

// Des 122 trimestres, 24 d'AVPF ; la durée de la génération 1959 est de 167.
for (const second of ["exploitant_agricole", "auxiliaire_medical", "avocat"]) {
  test(`les trimestres cotisés au régime de l'${second} n'ôtent rien à l'AVPF`, () => {
    // 98 trimestres cotisés et 24 d'AVPF : le minimum majoré sur toute la durée.
    proche(pensionDuGeneral(second), (EN_2026.base + EN_2026.majoration) * 122 / 167);
  });
}

test("vingt-quatre trimestres d'AVPF au plus entrent dans le calcul", () => {
  // Sept ans au foyer : 94 trimestres cotisés, et 24 des 28 d'AVPF.
  proche(pensionDuGeneral("exploitant_agricole", { fin: 2004 }),
    EN_2026.base * 122 / 167 + EN_2026.majoration * 118 / 167);
});

for (const second of ["artiste_auteur", "commercant"]) {
  test(`les trimestres cotisés du ${second}, liquidés avec ceux du salarié, prennent la place de l'AVPF`, () => {
    // Les droits d'auteur cotisent au régime général, et le commerce se liquide avec lui :
    // quatre trimestres cotisés chaque année, que l'AVPF ne porte pas à huit.
    proche(pensionDuGeneral(second), (EN_2026.base + EN_2026.majoration) * 122 / 167);
  });
}

test("avant le 1er septembre 2023, l'AVPF n'entre pas dans la majoration", () => {
  // Né en 1956, parti le 1er juillet 2023 : 98 trimestres cotisés, sur 166.
  proche(pensionDuGeneral("exploitant_agricole", { naissance: 1956 }),
    EN_2023.base * 122 / 166 + EN_2023.majoration * 98 / 166);
});
