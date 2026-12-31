/**
 * La minoration que la caisse locale de retraites de Nouvelle-Calédonie (CLR)
 * retient sur toutes ses pensions servies : « Les pensionnés relevant du
 * présent régime supportent sur le montant de leur pension [...] une minoration
 * dont le taux est fixé par voie de délibération » (code des pensions de
 * retraite des fonctionnaires de Nouvelle-Calédonie, Lp. 232-5 ; fiche
 * `clr_nouvelle_caledonie_minoration_des_pensions`).
 *
 * Les taux attendus sont ceux que les délibérations écrivent (R. 232-7), au
 * jour de l'ÉCHÉANCE, et la date d'effet de la pension ne décide que pour
 * celles d'avant le 1er avril 2006 :
 *
 * - « 1 % à compter du 1er avril 2006 », un point de plus chaque 1er avril,
 *   « 5 % à compter du 1er avril 2010 » (délibération n° 169 du 29 mars 2006,
 *   article 12) ;
 * - les pensions concédées avant le 1er avril 2006 : « 1.6 % à compter du
 *   1er mars 2014 », « 3.3 % à compter du 1er mars 2015 », « 5 % à compter du
 *   1er mars 2016 » (délibération n° 116 du 18 février 2014, article 26) ;
 * - 6 % au 1er octobre 2023 (délibération n° 346), 9 % du 1er août 2024 au
 *   31 décembre 2025 (n° 422), « 8% pour la période comprise entre le
 *   1er janvier 2026 et le 31 décembre 2027 » (n° 534 du 23 décembre 2025),
 *   puis de nouveau 6 %.
 *
 * Aucun exemple publié : chaque pension attendue est celle du même calcul sans
 * la fiche, multipliée à la main par ce que ces taux laissent.
 *
 *     node --test tests/js/minoration-clr.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { DateMois } from "../../moteur/js/calendrier.js";
import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { fluxDesSystemes } from "../../moteur/js/cycle-de-vie.js";
import { minorationSuivante } from "../../moteur/js/droit/commun.js";
import {
  actuelAujourdhui, faireVivre, menerAuMois, servieALEcheance,
} from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const FICHE = "clr_nouvelle_caledonie_minoration_des_pensions";
const REGIME = "fonctionnaires_pacifique";
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const { [FICHE]: _, ...autresFiches } = paquet.fiches_datees;

/** Le moteur, puis le même sans la fiche : ce que la pension serait sans minoration. */
const moteurs = (parametres = {}) => [paquet, { ...paquet, fiches_datees: autresFiches }]
  .map((donnees) => new Simulateur(donnees, { ...PARAMETRES_DEFAUT, ...parametres }));
const [simulateur, sansLaFiche] = moteurs();

/** Un fonctionnaire calédonien, né le 1er d'un mois, parti le 1er du même mois. */
function fonctionnaire({ ne, mois = 1, depart, avant = null }) {
  return Carriere.depuisParcours({
    annee_naissance: ne, mois_naissance: mois, jour_naissance: 1, sexe: "H",
    metiers: [
      ...(avant === null ? [] : [{ affiliation: avant, age_debut: 20, niveau_salaire: 1.0 }]),
      { affiliation: "fonctionnaire_pacifique", age_debut: avant === null ? 22 : 35,
        niveau_salaire: 1.0 }],
    age_liquidation: depart, macro: simulateur.macro,
  });
}

const proche = (valeur, attendu, message, rel = 1e-12) => assert.ok(
  Math.abs(valeur - attendu) <= rel * Math.abs(attendu),
  `${message} : ${valeur} au lieu de ${attendu}`);

const pensionDe = (resultat) => resultat.pensions_par_regime.find((p) => p.regime === REGIME);

/** Le droit en vigueur d'une carrière, avec la fiche et sans elle. */
function lesDeux(carriere) {
  return [simulateur, sansLaFiche].map((s) => s.scenarioActuel.calculer(carriere));
}

test("parti en janvier 2026, il touche 92 % de la pension que ses services lui ouvrent", () => {
  // Cinquante-huit ans, de vingt-deux à cinquante-huit ans de services : 144
  // trimestres sur 160, le taux que l'abattement par l'âge laisse, et 8 % de
  // minoration sur le tout.
  const [resultat, sans] = lesDeux(fonctionnaire({ ne: 1968, depart: 58 }));
  const pension = pensionDe(resultat);
  const [, reference, taux] = pensionDe(sans).detail
    .match(/^SR ([\d,.]+) € × taux ([\d.]+)% × 144\/160$/u);
  proche(pension.montant,
    Number(reference.replaceAll(",", "")) * Number(taux) / 100 * 144 / 160 * 0.92,
    "le salaire de référence, le taux, la durée, moins 8 %", 1e-6);
  proche(pension.montant, pensionDe(sans).montant * 0.92, "la pension");
  proche(resultat.pension_annuelle, sans.pension_annuelle * 0.92, "le total");
  // Le taux de liquidation reste celui du décompte de la caisse : la
  // minoration est retenue sur la pension, elle n'en change pas le calcul.
  assert.equal(resultat.taux_liquidation, sans.taux_liquidation);
  assert.match(pension.detail,
    / × 144\/160, moins 8% que la caisse retient de toutes ses pensions$/u);
  assert.doesNotMatch(pensionDe(sans).detail, /que la caisse retient/u);
});

test("au départ, le taux est celui de la première échéance", () => {
  for (const [ne, mois, depart, taux] of [
    [1946, 3, 60, 0], [1946, 4, 60, 1], [1947, 3, 60, 1], [1947, 4, 60, 2], [1948, 4, 60, 3],
    [1949, 4, 60, 4], [1950, 4, 60, 5], [1958, 1, 60, 5], [1963, 9, 60, 5], [1963, 10, 60, 6],
    [1964, 7, 60, 6], [1964, 8, 60, 9], [1965, 12, 60, 9], [1966, 1, 60, 8], [1967, 12, 60, 8],
    [1968, 1, 60, 6], [1970, 1, 62, 6],
  ]) {
    const [resultat, sans] = lesDeux(fonctionnaire({ ne, mois, depart }));
    proche(pensionDe(resultat).montant, pensionDe(sans).montant * (100 - taux) / 100,
      `parti à ${depart} ans, né le 1er ${mois}/${ne}`);
    // Une pension que rien ne minore ne le dit pas.
    assert.equal(/que la caisse retient/u.test(pensionDe(resultat).detail), taux > 0,
      `${mois}/${ne}`);
  }
});

test("la pension servie suit le taux de chaque échéance", () => {
  // Au 31 décembre de chaque année, ce que les taux laissent de la pension.
  const cas = [
    // Partie en janvier 2005, avant la minoration : exemptée jusqu'en mars 2014.
    [{ ne: 1945, depart: 60 }, { 2005: 100, 2006: 100, 2013: 100, 2014: 98.4, 2015: 96.7,
      2016: 95, 2022: 95, 2023: 94, 2024: 91, 2025: 91, 2026: 92 }],
    // Partie le 1er avril 2006, le jour de la première : un point de plus par an.
    [{ ne: 1946, mois: 4, depart: 60 }, { 2006: 99, 2007: 98, 2008: 97, 2009: 96, 2010: 95,
      2014: 95, 2022: 95, 2023: 94, 2025: 91, 2026: 92 }],
    [{ ne: 1958, depart: 60 }, { 2018: 95, 2023: 94, 2024: 91, 2026: 92 }],
  ];
  for (const [parcours, annees] of cas) {
    const carriere = fonctionnaire(parcours);
    const [resultat, sans] = lesDeux(carriere);
    for (const [annee, reste] of Object.entries(annees)) {
      const [avec] = faireVivre(simulateur, carriere, resultat, Number(annee)).regimes;
      const [entiere] = faireVivre(sansLaFiche, carriere, sans, Number(annee)).regimes;
      const cle = `parti en ${carriere.anneeLiquidation}, servi en ${annee}`;
      proche(avec.aujourd_hui, entiere.aujourd_hui * reste / 100, cle);
      proche(servieALEcheance(avec), avec.aujourd_hui, `${cle}, refait`);
      // La revalorisation reste celle du texte : la minoration se dit à part.
      assert.equal(avec.coefficient, entiere.coefficient, cle);
      proche(1 - avec.minoration, reste / 100, `${cle}, le taux`);
      proche(1 - avec.minoration_au_depart,
        resultat.pension_annuelle / sans.pension_annuelle, `${cle}, le taux du départ`);
    }
  }
});

test("menée d'un mois à l'autre, elle passe du taux de l'un à celui de l'autre", () => {
  // Ce qu'un départ suivant lit d'une pension déjà servie : partie en décembre
  // 2025 à 9 %, elle est retenue de 8 % dès janvier.
  const carriere = fonctionnaire({ ne: 1965, mois: 12, depart: 60 });
  const [resultat, sans] = lesDeux(carriere);
  for (const [annee, mois, reste] of [[2025, 12, 91], [2026, 1, 92], [2026, 6, 92]]) {
    const [avec, entiere] = [[simulateur, resultat], [sansLaFiche, sans]].map(([s, r]) =>
      menerAuMois(s.scenarioActuel, r.pensions_par_regime, carriere.dateLiquidation,
        new DateMois(annee, mois))[0]);
    proche(avec, entiere * reste / 100, `${mois}/${annee}`);
  }
});

test("seule la pension de la caisse est minorée", () => {
  const carriere = fonctionnaire({ ne: 1964, depart: 62, avant: "salarie_prive_non_cadre" });
  const [resultat, sans] = lesDeux(carriere);
  assert.ok(resultat.pensions_par_regime.length > 1, "il a aussi une pension de salarié");
  const enAujourdhui = [[simulateur, resultat], [sansLaFiche, sans]]
    .map(([s, r]) => actuelAujourdhui(s, carriere, r));
  resultat.pensions_par_regime.forEach((pension, rang) => {
    const autre = sans.pensions_par_regime[rang];
    assert.equal(pension.regime, autre.regime);
    if (pension.regime === REGIME) {
      proche(pension.montant, autre.montant * 0.92, pension.regime);
    } else {
      assert.equal(pension.montant, autre.montant, pension.regime);
      assert.equal(enAujourdhui[0].regimes[rang].aujourd_hui,
        enAujourdhui[1].regimes[rang].aujourd_hui, pension.regime);
      assert.ok(!enAujourdhui[0].regimes[rang].minoration, pension.regime);
    }
  });
});

test("en 2028, la pension regagne ce que les 8 % lui prenaient de plus que les 6 %", () => {
  // La projection mène les pensions par les prix ; les taux déjà votés
  // s'y ajoutent : 92 % jusqu'en 2027, 94 % depuis 2028.
  for (const parcours of [{ ne: 1958, depart: 60 }, { ne: 1967, depart: 60 }]) {
    const carriere = fonctionnaire(parcours);
    const flux = fluxDesSystemes(simulateur, simulateur.simuler(carriere));
    const reel = (scenario, annee) => flux[scenario].niveaux.get(annee)
      / simulateur.macro.coefficientPrix(2027, annee);
    // Qui est parti avant une réforme prospective garde sa pension, et le
    // taux que la caisse en retient.
    const garde = carriere.anneeLiquidation <= PARAMETRES_DEFAUT.annee_bascule
      ? ["notionnel_prospectif"] : [];
    for (const scenario of ["actuel", ...garde]) {
      const depart = reel(scenario, 2027);
      for (const annee of [2028, 2029, 2040]) {
        proche(reel(scenario, annee), depart * 94 / 92,
          `parti en ${carriere.anneeLiquidation}, ${scenario}, ${annee}`);
      }
    }
  }
  const tard = fonctionnaire({ ne: 1970, depart: 62 });
  const { niveaux } = fluxDesSystemes(simulateur, simulateur.simuler(tard)).actuel;
  proche(niveaux.get(2040) / simulateur.macro.coefficientPrix(2032, 2040), niveaux.get(2032),
    "parti en 2032, le taux ne bouge plus");
});

test("les droits acquis à la bascule portent le taux durable, non les 9 puis 8 % votés", () => {
  // Leur capital vaut toutes les pensions à venir, dont la caisse ne retiendra que 6 % dès
  // 2028 : un taux provisoire, à la bascule ou l'année du départ, n'y pèse pas à vie.
  for (const [annee_bascule, ne, depart] of [
    [2026, 1970, 62], [2026, 1967, 60], [2024, 1965, 60],
  ]) {
    const carriere = fonctionnaire({ ne, depart });
    const [avec, sans] = moteurs({ annee_bascule }).map((s) =>
      s.calculerUnivers("notionnel_prospectif", carriere).droits_acquis);
    const cle = `bascule de ${annee_bascule}, parti en ${ne + depart}`;
    proche(avec.pension_figee, sans.pension_figee * 0.94, cle);
    proche(avec.capital, sans.capital * 0.94, `${cle}, le capital`);
  }
});

test("demandée après les autres, elle suit les taux depuis sa propre date", () => {
  // Fonctionnaire de vingt à quarante-deux ans, puis salarié : parti du privé en janvier 2027,
  // sous les 8 %, il ne demande la pension de la caisse qu'en janvier 2029, à 6 %. Au double
  // du salaire moyen, elle reste au-dessus du minimum de la caisse.
  const carriere = Carriere.depuisParcours({
    annee_naissance: 1963, mois_naissance: 1, jour_naissance: 1, sexe: "H",
    metiers: [{ affiliation: "fonctionnaire_pacifique", age_debut: 20, niveau_salaire: 2.0 },
      { affiliation: "salarie_prive_non_cadre", age_debut: 42, niveau_salaire: 1.0 }],
    age_liquidation: 64, demandes_de_pension: { [REGIME]: 66 }, macro: simulateur.macro,
  });
  const [avec, sans] = [simulateur, sansLaFiche].map((s) => s.simuler(carriere));
  const [sienne, entiere] = [avec, sans].map(({ actuel }) => pensionDe(actuel));
  assert.equal(sienne.date_effet, "2029-01-01");
  proche(sienne.montant_a_l_effet, entiere.montant_a_l_effet * 0.94, "à sa date d'effet");
  const [niveaux, entiers] = [[simulateur, avec], [sansLaFiche, sans]]
    .map(([s, comparaison]) => fluxDesSystemes(s, comparaison).actuel.niveaux);
  for (const annee of [2029, 2030, 2040]) {
    proche(entiers.get(annee) - niveaux.get(annee),
      entiere.montant * 0.06 * simulateur.macro.coefficientPrix(2027, annee), `en ${annee}`, 1e-9);
  }
});

test("le journal, la sortie et la réversion disent ce que la caisse servait vraiment", () => {
  // Parti en janvier 2015 à 5 %, mort en mars 2025, sous les 9 % : la pension du
  // défunt est celle de cette année-là, et l'échéance de 2026 dit ses deux taux.
  const parti = (s) => s.simuler(s.carriereSimple({
    annee_naissance: 1955, sexe: "H", affiliation: "fonctionnaire_pacifique", age_debut: 22,
    age_liquidation: 60, niveau_salaire: 1.0, jour_naissance: 1, deces: "2025-03-10",
    conjoint: { naissance: "1955-06-01", sexe: "F", mariage: "1980-06-01", ressources: null },
  }));
  const [avec, sans] = [simulateur, sansLaFiche].map(parti);
  proche(avec.reversion.donnees().regimes[0].base, sans.reversion.donnees().regimes[0].base * 0.91,
    "la pension du défunt");
  const echeance = (comparaison) => [...comparaison.journal]
    .find((entree) => entree.id === `pension_${REGIME}_2026`).contenu.detail;
  assert.equal(echeance(avec),
    `${echeance(sans)}, minoration de 5% au départ et de 8% à l'échéance`);
  const [regime] = avec.dictionnaire().aujourd_hui.actuel.par_regime;
  assert.deepEqual([regime.minoration_au_depart, regime.minoration], [0.05, 0.08]);
  proche(regime.aujourd_hui, regime.au_depart * regime.coefficient * 0.92 / 0.95, "la sortie");
  assert.ok(!("minoration" in sans.dictionnaire().aujourd_hui.actuel.par_regime[0]));
});

test("une réforme prospective plus ancienne garde le taux retenu chaque année", () => {
  // La bascule en 2025, sous les 9 % ; en 2026, la caisse n'en retient plus que 8.
  const [basculee] = moteurs({ annee_bascule: 2025 });
  const comparaison = basculee.simuler(fonctionnaire({ ne: 1958, depart: 60 }));
  const { niveaux } = fluxDesSystemes(basculee, comparaison).notionnel_prospectif;
  const prix = basculee.macro.coefficientPrix(2025, 2026);
  proche(niveaux.get(2026), niveaux.get(2025) * prix * 92 / 91, "le niveau de 2026");
  proche(comparaison.aujourd_hui.notionnels.notionnel_prospectif, niveaux.get(2026),
    "la pension d'aujourd'hui");
});

test("un stock réindexé sur les salaires garde le taux de chaque année", () => {
  // Parti en 2018, il garde sa pension à la bascule de 2026 ; la réindexation multiplie ce
  // que la caisse lui verse, la retenue comprise.
  const carriere = fonctionnaire({ ne: 1958, depart: 60 });
  const [avec, sans] = moteurs({ revalorisation_stock: "reindexe" })
    .map((s) => fluxDesSystemes(s, s.simuler(carriere)).notionnel_prospectif.niveaux);
  assert.notEqual(sans.get(2040), sans.get(2026) * simulateur.macro.coefficientPrix(2026, 2040));
  for (const [annee, reste] of [[2026, 92], [2027, 92], [2028, 94], [2040, 94]]) {
    proche(avec.get(annee), sans.get(annee) * reste / 100, `en ${annee}`);
  }
});

test("le prochain taux déjà voté se dit avec son jour", () => {
  const moteur = simulateur.scenarioActuel;
  for (const [regime, echeance, effet, attendu] of [
    // Délibération n° 534 : 8 % jusqu'au 31 décembre 2027, puis les 6 % de R. 232-7.
    [REGIME, "2026-12-31", "2018-01-01", ["2028-01-01", 0.06]],
    [REGIME, "2028-01-01", "2028-01-01", null],
    // Une pension d'avant le 1er avril 2006, à 1,6 % : « 3.3 % à compter du 1er mars 2015 ».
    [REGIME, "2014-12-31", "2005-01-01", ["2015-03-01", 0.033]],
    ["regime_general", "2026-12-31", "2018-01-01", null],
  ]) {
    assert.deepEqual(minorationSuivante(moteur, { regime }, echeance, effet), attendu,
      `${regime}, ${echeance}`);
  }
});
