/**
 * Le minimum de pension de la caisse locale de retraites de Nouvelle-Calédonie
 * (CLR) : la pension de ses annuités « ne peut être inférieure [...] au minimum
 * vital », « 80 p. 100 du traitement brut afférent à l'indice minimum dans
 * l'échelle locale des traitements » (décret n° 54-48 du 4 janvier 1954,
 * articles 13, II, et 43 ; code des pensions de retraite des fonctionnaires de
 * Nouvelle-Calédonie, Lp. 232-3 et Lp. 232-7 ; fiche
 * `clr_nouvelle_caledonie_minimum_de_pension`).
 *
 * Les montants attendus viennent de la page de la caisse, « Les retraites versées
 * aux fonctionnaires retraités » (clr.nc) :
 *
 * - « Le minimum vital correspond à 80 % de l'indice INM 230, soit la somme de
 *   102.891 XPF », au point de 56,2323 € d'avant juillet 2023 ; « Avec
 *   l'application de l'indemnité temporaire de résidence, le minimum vital est
 *   porté à la somme de 179.782 FCP indexé », au point de 56,7946 € ;
 * - pensions concédées depuis le 1er mars 2014 : le minimum vital dès 33,5
 *   annuités (loi du pays n° 2014-5, article 14), « 3 % du minimum vital par
 *   annuité liquidable » en deçà ; avant, dès vingt-cinq annuités, 4 % en deçà.
 *
 * Ce que la caisse retient de toutes ses pensions s'arrête à ce minimum : « En
 * aucun cas, le montant de la pension, minorée [...] ne peut être inférieur aux
 * minima prévus à l'article Lp. 232-3 » (Lp. 232-6).
 *
 * Mille francs CFP font 8,38 euros.
 *
 *     node --test tests/js/minimum-clr.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { fluxDesSystemes } from "../../moteur/js/cycle-de-vie.js";
import { minorationSuivante } from "../../moteur/js/droit/commun.js";
import { faireVivre } from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const FICHE = "clr_nouvelle_caledonie_minimum_de_pension";
const REGIME = "fonctionnaires_pacifique";
const CODE = "minimum_de_pension_clr";
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const { [FICHE]: _, ...autresFiches } = paquet.fiches_datees;

/** Le moteur, puis le même sans la fiche : ce que la pension serait sans minimum. */
const [simulateur, sansLaFiche] = [paquet, { ...paquet, fiches_datees: autresFiches }]
  .map((donnees) => new Simulateur(donnees, { ...PARAMETRES_DEFAUT }));

/** Un franc CFP, en euros. */
const FRANC = 0.00838;

/** Le minimum vital mensuel avec l'indemnité de résidence, en francs, au point de ce jour. */
const vital = (point) => 0.8 * 230 * point * 1.73 / 12 / FRANC;

/**
 * Un fonctionnaire calédonien, de `debut` à `quitte` ou au départ, né le `jour` du mois. À
 * deux cinquièmes du salaire moyen, chaque année valide quatre trimestres, et la pension de
 * ses services reste sous le minimum.
 */
function fonctionnaire({ ne, mois = 1, jour = 1, debut = 22, depart, niveau = 0.4, quitte = null,
  interruptions = new Map() }) {
  return Carriere.depuisParcours({
    annee_naissance: ne, mois_naissance: mois, jour_naissance: jour, sexe: "H",
    metiers: [{ affiliation: "fonctionnaire_pacifique", age_debut: debut, niveau_salaire: niveau },
      ...(quitte === null ? []
        : [{ affiliation: "sans_activite", age_debut: quitte, niveau_salaire: 0.0 }])],
    interruptions, age_liquidation: depart, macro: simulateur.macro,
  });
}

const proche = (valeur, attendu, message, rel = 1e-12) => assert.ok(
  Math.abs(valeur - attendu) <= rel * Math.abs(attendu),
  `${message} : ${valeur} au lieu de ${attendu}`);

const pensionDe = (resultat) => resultat.pensions_par_regime.find((p) => p.regime === REGIME);

/** La pension annuelle au départ, en francs par mois. */
const enFrancs = (montant) => montant / 12 / FRANC;

/** Le droit en vigueur d'une carrière, avec la fiche et sans elle. */
const lesDeux = (carriere) => [simulateur, sansLaFiche]
  .map((s) => s.scenarioActuel.calculer(carriere));

test("une pension complète partie en 2026 ne descend pas sous les 179 782 francs publiés", () => {
  // Trente-neuf ans de services, et un traitement trop faible pour que 2 % par annuité,
  // moins les 8 % de la caisse, y arrivent.
  const [resultat, sans] = lesDeux(fonctionnaire({ ne: 1965, depart: 61 }));
  const pension = pensionDe(resultat);
  assert.equal(Math.ceil(enFrancs(pension.montant)), 179782);
  const complement = pension.montant - pensionDe(sans).montant;
  assert.ok(complement > 0);
  const avantage = resultat.avantages_appliques.find(({ code }) => code === CODE);
  proche(avantage.montant, complement, "le complément", 1e-9);
  proche(resultat.pension_annuelle, sans.pension_annuelle + complement, "le total", 1e-9);
  assert.match(pension.detail, /, moins 8% que la caisse retient de toutes ses pensions = [\d,.]+ €, porté au minimum de pension par \+ [\d,.]+ € \(80 % de l'indice 230, indemnité de résidence comprise = 18,078\.86 €\)$/u);
});

test("en deçà de trente-trois annuités et demie, 3 % de ce minimum par annuité", () => {
  // Parti en janvier 2026 ou en janvier 2015, après 20, 33 ou 34 ans de services.
  for (const [ne, depart, debut, point, part] of [
    [1965, 61, 41, 56.7946, 0.60], [1965, 61, 28, 56.7946, 0.99], [1965, 61, 27, 56.7946, 1],
    [1955, 60, 40, 55.5635, 0.60], [1955, 60, 27, 55.5635, 0.99], [1955, 60, 26, 55.5635, 1],
  ]) {
    const { montant } = pensionDe(simulateur.scenarioActuel.calculer(
      fonctionnaire({ ne, depart, debut })));
    proche(enFrancs(montant), vital(point) * part, `né en ${ne}, entré à ${debut} ans`);
  }
});

test("avant le 1er mars 2014, le minimum entier dès vingt-cinq annuités, 4 % en deçà", () => {
  for (const [ne, mois, debut, part] of [
    [1954, 1, 40, 0.80], [1954, 1, 36, 0.96], [1954, 1, 35, 1], [1954, 2, 34, 1],
    // La même durée au 1er mars 2014, sous la loi du pays : 103 trimestres, soit vingt-cinq
    // annuités trois quarts à 3 %.
    [1954, 3, 34, 0.7725],
  ]) {
    const { montant } = pensionDe(simulateur.scenarioActuel.calculer(
      fonctionnaire({ ne, mois, depart: 60, debut })));
    proche(enFrancs(montant), vital(55.5635) * part, `né en ${mois}/${ne}, entré à ${debut} ans`);
  }
});

test("de juillet 2005 à 2013, l'indice minimum de l'époque, au point du jour du départ", () => {
  for (const [ne, mois, indice, point] of [
    // 159 871 F par mois : le montant que porte le Journal officiel de la Nouvelle-Calédonie du
    // 4 octobre 2006, à l'indice 218, au point de juillet 2005 (décret n° 85-1148, article 3).
    [1945, 7, 218, 53.2847],
    // L'indice 230 depuis janvier 2006 ; la caisse n'en retient rien, de 2 % en 2007 à 5 % en 2012.
    [1946, 1, 230, 53.7110], [1947, 9, 230, 54.4113], [1950, 1, 230, 55.2871],
    [1952, 12, 230, 55.5635],
  ]) {
    const { montant, detail } = pensionDe(simulateur.scenarioActuel.calculer(
      fonctionnaire({ ne, mois, depart: 60 })));
    proche(enFrancs(montant), 0.8 * indice * point * 1.73 / 12 / FRANC, detail);
    if (mois === 7) assert.equal(Math.floor(enFrancs(montant)), 159871);
  }
});

test("sous quinze ans de services, à qui a servi jusqu'à 65 ans seulement", () => {
  // « Sans condition de durée de service aux agents qui ont atteints [...] l'âge de 65 ans sans
  // pouvoir prétendre à une pension d'ancienneté » (chambre territoriale des comptes, 9 mars
  // 2011, p. 10) ; aux autres, la caisse rembourse les retenues.
  for (const [parcours, point, part] of [
    [{ ne: 1961, depart: 65, debut: 51 }, 56.7946, 14 * 0.03],
    [{ ne: 1945, depart: 65, debut: 51 }, 55.2871, 14 * 0.04],
    // Il ne demande sa pension qu'à 67 ans, né un 1er ou un 15 ; ou il finit en congé de maladie.
    [{ ne: 1959, depart: 67, debut: 51, quitte: 65 }, 56.7946, 14 * 0.03],
    [{ ne: 1959, jour: 15, depart: 67, debut: 51, quitte: 65 }, 56.7946, 14 * 0.03],
    [{ ne: 1961, depart: 65, debut: 51, interruptions: new Map([[2025, "maladie"]]) },
      56.7946, 14 * 0.03],
  ]) {
    const { montant, detail } = pensionDe(simulateur.scenarioActuel.calculer(
      fonctionnaire(parcours)));
    proche(enFrancs(montant), vital(point) * part, detail);
  }
});

test("rien aux autres, ni avant juillet 2003, où l'indice minimum manque", () => {
  for (const parcours of [{ ne: 1965, depart: 61, debut: 47 }, { ne: 1950, depart: 60, debut: 46 },
    { ne: 1961, depart: 65, debut: 46, quitte: 60 }, { ne: 1943, depart: 60 },
    // À 64 ans et onze mois, qu'il parte ce jour-là ou demande sa pension à 67 ans.
    { ne: 1961, jour: 15, depart: 64 + 11 / 12, debut: 51 },
    { ne: 1959, jour: 15, depart: 67, debut: 51, quitte: 64 + 11 / 12 }]) {
    const [resultat, sans] = lesDeux(fonctionnaire(parcours));
    assert.equal(pensionDe(resultat).montant, pensionDe(sans).montant);
    assert.equal(pensionDe(resultat).detail, pensionDe(sans).detail);
  }
  const [quinze, sans] = lesDeux(fonctionnaire({ ne: 1965, depart: 61, debut: 46 }));
  assert.ok(pensionDe(quinze).montant > pensionDe(sans).montant);
  const [juillet, avant] = lesDeux(fonctionnaire({ ne: 1943, mois: 7, depart: 60 }));
  assert.ok(pensionDe(juillet).montant > pensionDe(avant).montant);
});

/**
 * Le même fonctionnaire, au traitement qui met sa pension d'avant toute retenue à `rapport`
 * fois son minimum.
 */
function aCeRapport(parcours, rapport, retenueDuDepart) {
  const [resultat, sans] = lesDeux(fonctionnaire(parcours));
  const entiere = pensionDe(sans).montant / (1 - retenueDuDepart);
  const { niveau = 0.4 } = parcours;
  return fonctionnaire({ ...parcours,
    niveau: niveau * rapport * pensionDe(resultat).montant / entiere });
}

test("ce que la caisse retient s'arrête au minimum, à chaque échéance", () => {
  // Parti en janvier 2018 sous les 5 %. Sa pension entière passe le minimum de 4, de 7 ou de
  // 20 % : la caisse n'en retient jamais plus, quand elle prend 9 % aux autres en 2024.
  for (const [rapport, reste] of [
    [1 / 0.96, { 2018: 96, 2023: 96, 2024: 96, 2026: 96, 2028: 96 }],
    [1 / 0.93, { 2018: 95, 2023: 94, 2024: 93, 2026: 93, 2028: 94 }],
    [1.20, { 2018: 95, 2023: 94, 2024: 91, 2026: 92, 2028: 94 }],
    // Et rien d'une pension que le minimum relève.
    [0.80, { 2018: 125, 2024: 125, 2026: 125, 2028: 125 }],
  ]) {
    const carriere = aCeRapport({ ne: 1958, depart: 60 }, rapport, 0.05);
    const [resultat, sans] = lesDeux(carriere);
    const entiere = pensionDe(sans).montant / 0.95;
    for (const [annee, attendu] of Object.entries(reste)) {
      const [servie] = faireVivre(simulateur, carriere, resultat, Number(annee)).regimes;
      proche(servie.aujourd_hui / servie.coefficient, entiere * attendu / 100,
        `entière à ${rapport.toFixed(2)} fois le minimum, servie en ${annee}`, 1e-9);
      const retenue = rapport < 1 ? 0 : 1 - attendu / 100;
      assert.ok(Math.abs(servie.minoration - retenue) < 1e-9, `${annee} : ${servie.minoration}`);
    }
  }
});

test("la pension projetée s'arrête au même minimum quand le taux redescend en 2028", () => {
  const carriere = aCeRapport({ ne: 1958, depart: 60 }, 1 / 0.93, 0.05);
  const { niveaux } = fluxDesSystemes(simulateur, simulateur.simuler(carriere)).actuel;
  const reel = (annee) => niveaux.get(annee) / simulateur.macro.coefficientPrix(2027, annee);
  // 93 % en 2027, au minimum, puis les 94 % que laisse le taux de 2028.
  proche(reel(2028), reel(2027) * 94 / 93, "en 2028", 1e-9);
  proche(reel(2040), reel(2027) * 94 / 93, "en 2040", 1e-9);
});

test("les droits acquis d'un univers qui garde le minimum s'y arrêtent aussi", () => {
  // Leur capital porte la retenue durable, 6 % ; d'une pension au minimum, la caisse n'en garde
  // rien. Les univers du site neutralisent les avantages non contributifs, donc le minimum.
  const univers = paquet.univers.map((u) => (u.id !== "notionnel_prospectif" ? u
    : { ...u, calcul: { ...u.calcul, neutralisations: [] } }));
  const { droits_acquis: acquis } = new Simulateur({ ...paquet, univers },
    { ...PARAMETRES_DEFAUT, annee_bascule: 2026 })
    .calculerUnivers("notionnel_prospectif", fonctionnaire({ ne: 1965, depart: 64 }));
  proche(enFrancs(acquis.pension_figee), vital(56.7946), "la pension figée");
});

test("le prochain taux ne s'annonce que s'il change la pension", () => {
  const moteur = simulateur.scenarioActuel;
  const suivante = (rapport) => minorationSuivante(moteur, pensionDe(moteur.calculer(
    aCeRapport({ ne: 1958, depart: 60 }, rapport, 0.05))), "2026-12-31", "2018-01-01");
  assert.deepEqual(suivante(1.20), ["2028-01-01", 0.06]);
  assert.deepEqual(suivante(1 / 0.93), ["2028-01-01", 0.06]);
  assert.equal(suivante(1 / 0.96), null);
  assert.equal(suivante(0.80), null);
});

test("le minimum est un avantage non contributif : sans eux, il ne relève ni n'arrête rien", () => {
  for (const rapport of [0.80, 1 / 0.96]) {
    const carriere = aCeRapport({ ne: 1958, depart: 60 }, rapport, 0.05);
    const nue = simulateur.scenarioActuel.calculer(carriere, false, false);
    const [, sans] = lesDeux(carriere);
    proche(pensionDe(nue).montant, pensionDe(sans).montant, "la pension");
    const [servie] = faireVivre(simulateur, carriere, nue, 2024).regimes;
    proche(servie.minoration, 0.09, "la retenue de 2024");
  }
});

test("une pension au-dessus du minimum ne change pas d'un centime", () => {
  const carriere = fonctionnaire({ ne: 1958, depart: 60, niveau: 1.0 });
  const [resultat, sans] = lesDeux(carriere);
  assert.equal(pensionDe(resultat).montant, pensionDe(sans).montant);
  assert.equal(pensionDe(resultat).detail, pensionDe(sans).detail);
  assert.ok(!resultat.avantages_appliques.some(({ code }) => code === CODE));
});
