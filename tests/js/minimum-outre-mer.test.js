/**
 * Le minimum vieillesse hors de la métropole et des départements d'outre-mer.
 *
 * L'allocation de solidarité aux personnes âgées n'est servie qu'à qui réside « sur
 * le territoire métropolitain ou dans une collectivité mentionnée à l'article
 * L. 751-1 » (L. 815-1 du code de la sécurité sociale) : ni en Nouvelle-Calédonie, ni
 * en Polynésie française, ni à Wallis-et-Futuna, ni à Mayotte avant 2028. Chacune a
 * son minimum, ou n'en a pas (fiches `complement_retraite_de_solidarite_nouvelle_caledonie`,
 * `cafat_minimum_de_pension`, `allocation_complementaire_de_retraite_polynesie`,
 * `allocation_speciale_personnes_agees_mayotte`, `aspa_saint_pierre_et_miquelon`).
 *
 * Les montants attendus viennent des textes et des caisses, et se refont à la main :
 *
 * - la CAFAT, notice du complément de retraite de solidarité et fiche des paramètres
 *   de 2026, en francs CFP par mois : « 99 337,03 F.cfp – montant de vos retraites de
 *   base + 1 103,74 F.cfp par année pleine d'activité supplémentaire au-delà des
 *   5 premières », sans porter les ressources personnelles au-delà de 165 560 F ; et
 *   des ressources de 1 650 270 F par an au plus, 3 300 540 F pour un ménage ;
 * - la Polynésie, délibération n° 82-33 et arrêté n° 2525 CM de 2022 : 85 000 F par
 *   mois, la moitié en sus pour le conjoint à charge de 45 ans, un huitième en moins
 *   à chacun de deux allocataires ; 127 500 et 148 750 F au formulaire de la caisse ;
 * - Mayotte, décret n° 2003-589, articles 24 et 25 : 7 566,60 € par an au
 *   1er septembre 2023, 11 056,08 € pour un couple ;
 * - Saint-Pierre-et-Miquelon, décret n° 2017-1000, article 6 : 14 014,18 € et
 *   22 022,19 € au 1er janvier 2020 ; avant juillet 2016, deux étages, décret
 *   n° 89-110, articles 24, 33 et 34, au 1er août 1987 : 16 300 F, puis 22 300 F
 *   au plus, 31 000 F pour un couple, sous 38 600 et 63 600 F de ressources.
 *
 * Mille francs CFP font 8,38 euros.
 *
 *     node --test tests/js/minimum-outre-mer.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { RESIDENCES_EN_FRANCE } from "../../moteur/js/chronologie.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { foyerEtNet } from "../../moteur/js/droit/foyer.js";
import {
  COLLECTIVITES, METROPOLE, collectiviteDeResidence,
} from "../../moteur/js/droit/outre_mer.js";
import { actuelAujourdhui } from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });
const moteur = simulateur.scenarioActuel;

/** Un franc CFP par mois, en euros par an. */
const PAR_AN = 12 * 0.00838;

const CAFAT = "cafat_nouvelle_caledonie";
const CLR = "fonctionnaires_pacifique";
const CPS = "cps_polynesie";
const ARRCO = "agirc_arrco";

/** Un assuré né en janvier, sauf `mois`, dont `metiers` donne `[âge de début, statut]`. */
function assure({ ne, mois = 1, depart, metiers, sexe = "F", niveau = 0.4, conjoint = null,
  etranger = null, inapte = false }) {
  return Carriere.depuisParcours({
    annee_naissance: ne, mois_naissance: mois, jour_naissance: 1, sexe,
    metiers: metiers.map(([age_debut, affiliation]) => ({
      affiliation, age_debut, niveau_salaire: affiliation === "sans_activite" ? 0.0 : niveau })),
    age_liquidation: depart, macro: simulateur.macro, conjoint, etranger,
    invalidite: inapte ? { inaptitude: true } : null,
  });
}

/**
 * Ce que la CAFAT sert, en euros par an, d'un complément calculé en francs par mois : « montant
 * arrondi […] à la dizaine la plus proche - la fraction de dizaine de francs égale à 5 est
 * comptée pour 10 » (fiche des paramètres de juillet 2026). `pensions`, en euros par an.
 */
const complement = (minimum, pensions) => (
  10 * Math.floor((minimum - pensions / PAR_AN) / 10 + 0.5) * PAR_AN);

/**
 * Le foyer de cette carrière le 31 décembre de l'année, ou le `jour` dit, avec ces pensions,
 * `[régime, euros, date d'effet, euros à cette date]`, celle du départ sans elle.
 */
function foyer(carriere, annee, pensions, jour = `${annee}-12-31`) {
  const parRegime = pensions.map(([regime, montant, date_effet, au_depart]) => (
    { regime, montant, date_effet, au_depart }));
  return foyerEtNet(moteur, carriere.personne, jour, annee,
    parRegime.reduce((somme, { montant }) => somme + montant, 0.0), true, null, carriere,
    parRegime);
}

const proche = (valeur, attendu, message, ecart = 0.005) => assert.ok(
  Math.abs(valeur - attendu) <= ecart, `${message} : ${valeur} au lieu de ${attendu}`);

const conjointDe = (naissance, ressources = null) => ({
  naissance, sexe: "H", mariage: "1990-06-01", ressources });

const caledonienne = (options = {}) => assure({
  ne: 1959, depart: 67, metiers: [[45, "salarie_nouvelle_caledonie"]], ...options });

const polynesienne = (options = {}) => assure({
  ne: 1959, depart: 67, metiers: [[45, "salarie_polynesie"]], ...options });

// La Nouvelle-Calédonie : le complément de retraite de solidarité (CRS).

test("le complément calédonien compte la base, les années et les pensions de base", () => {
  // De 45 à 67 ans, 22 années pleines : 99 337,03 + 17 × 1 103,74 = 118 100,61 F par mois,
  // moins une pension de la CAFAT de 3 000 € par an.
  const servi = foyer(caledonienne(), 2026, [[CAFAT, 3000]]);
  // 3 000 € par an font 29 832,94 F par mois : 88 267,67 F, arrondis à 88 270.
  proche(servi.minimumVieillesse, 88270 * PAR_AN, "le complément");
  proche(servi.minimumVieillesse, 8876.43, "le même, en euros");
  const { code, libelle, montant } = servi.avantage();
  assert.equal(code, "minimum_vieillesse");
  assert.match(libelle, /^Complément de retraite de solidarité/u);
  assert.equal(montant, servi.minimumVieillesse);
  proche(servi.servieAvec(3000), 11876.43, "ses pensions et le complément");
});

test("la pension de fonctionnaire en vient en déduction, pas la complémentaire", () => {
  proche(foyer(caledonienne(), 2026, [[CAFAT, 3000], [CLR, 4000]]).minimumVieillesse,
    complement(118100.61, 7000), "avec une pension de fonctionnaire");
  proche(foyer(caledonienne(), 2026, [[CAFAT, 3000], [ARRCO, 2000]]).minimumVieillesse,
    complement(118100.61, 3000), "avec une complémentaire");
});

test("le complément ne porte pas les ressources personnelles au-delà du plafond mensuel", () => {
  // 165 560 F par mois, 16 648,71 € par an : 12 000 € de pensions n'en laissent que 4 648,71.
  proche(foyer(caledonienne(), 2026, [[CAFAT, 3000], [ARRCO, 9000]]).minimumVieillesse,
    165560 * PAR_AN - 12000, "sous le plafond mensuel");
});

test("au-delà du plafond de ressources, seul ou en ménage, le complément n'est pas servi", () => {
  // 1 650 270 F par an, 13 829,26 € ; 3 300 540 F pour un ménage, 27 658,53 €.
  proche(foyer(caledonienne(), 2026, [[CAFAT, 3000], [ARRCO, 10800]]).minimumVieillesse,
    165560 * PAR_AN - 13800, "juste sous le plafond d'une personne seule");
  assert.equal(foyer(caledonienne(), 2026,
    [[CAFAT, 3000], [ARRCO, 10900]]).minimumVieillesse, 0);
  const avec = (ressources) => foyer(
    caledonienne({ conjoint: conjointDe("1960-06-01", ressources) }), 2026, [[CAFAT, 3000]])
    .minimumVieillesse;
  proche(avec(20000), complement(118100.61, 3000),
    "les ressources du conjoint ne comptent qu'au plafond du ménage");
  assert.equal(avec(25000), 0);
});

test("il faut cinq années de CAFAT, et une pension d'elle", () => {
  const court = (debut) => caledonienne({
    metiers: [[25, "fonctionnaire_pacifique"], [debut, "salarie_nouvelle_caledonie"]] });
  assert.equal(foyer(court(63), 2026, [[CAFAT, 800], [CLR, 3000]]).minimumVieillesse, 0);
  proche(foyer(court(62), 2026, [[CAFAT, 800], [CLR, 3000]]).minimumVieillesse,
    complement(99337.03, 3800), "cinq années, la base seule");
  assert.equal(foyer(caledonienne({ metiers: [[45, "fonctionnaire_pacifique"]] }), 2026,
    [[CLR, 3000]]).minimumVieillesse, 0);
});

test("à l'âge légal de la CAFAT le jour de l'admission, jamais après un abattement", () => {
  // Admise en janvier 2026, où l'âge légal est de 62 ans, avec 40 ans de carrière : à 61 ans
  // elle attend janvier 2027.
  const longue = assure({ ne: 1965, depart: 61, metiers: [[18, "salarie_nouvelle_caledonie"]] });
  assert.equal(foyer(longue, 2026, [[CAFAT, 3000]]).minimumVieillesse, 0);
  assert.ok(foyer(longue, 2027, [[CAFAT, 3000]]).minimumVieillesse > 0);
  // Admise en janvier 2024 à 59 ans après quatorze années : l'abattement l'écarte pour toujours.
  const abattue = assure({ ne: 1965, depart: 59, metiers: [[45, "salarie_nouvelle_caledonie"]] });
  assert.equal(foyer(abattue, 2027, [[CAFAT, 3000]]).minimumVieillesse, 0);
  // « admis à la retraite avec abattement, à compter du 1er décembre 2012 » : en janvier 2010 à
  // 58 ans, non ; elle l'a depuis 2012, à 60 ans, après 18 années : 90 000 + 13 × 1 000 F.
  const ancienne = assure({ ne: 1952, depart: 58, metiers: [[40, "salarie_nouvelle_caledonie"]] });
  assert.equal(foyer(ancienne, 2011, [[CAFAT, 1000]]).minimumVieillesse, 0);
  proche(foyer(ancienne, 2012, [[CAFAT, 1000]]).minimumVieillesse, complement(103000, 1000),
    "admise avant décembre 2012");
});

test("c'est la date de la pension de la CAFAT qui décide, non celle du départ déclaré", () => {
  // Partie de la fonction publique à 57 ans, en 2021 : sa pension de la CAFAT prise à 58 ans l'est
  // avec un abattement, prise à 62 ans, en janvier 2026, sans lui.
  const agente = assure({ ne: 1964, depart: 57,
    metiers: [[40, "fonctionnaire_pacifique"], [45, "salarie_nouvelle_caledonie"]] });
  const prise = (effet) => foyer(agente, 2026, [[CLR, 2000], [CAFAT, 2000, effet]])
    .minimumVieillesse;
  assert.equal(prise("2022-01-01"), 0);
  // Douze années pleines à la CAFAT : 99 337,03 + 7 × 1 103,74 F.
  proche(prise("2026-01-01"), complement(107063.21, 4000), "prise à l'âge légal");
});

test("l'inapte, qui part sans abattement, a le complément dès son admission", () => {
  // « Toutefois vous pouvez avoir droit au CRS dès votre admission à la retraite (avant l'âge
  // légal), si vous avez obtenu votre pension sans abattement pour inaptitude » (notice de
  // novembre 2024). À 55 ans en 2026, 20 années d'activité : 99 337,03 + 15 × 1 103,74 F.
  const partie = (inapte, depart = 55) => foyer(assure({ ne: 1971, depart, inapte,
    metiers: [[35, "salarie_nouvelle_caledonie"]] }), 2026, [[CAFAT, 2000]]).minimumVieillesse;
  proche(partie(true), complement(115893.13, 2000), "inapte");
  assert.equal(partie(false), 0);
});

test("de 2007 à 2011, le complément va à qui a pris sa pension à soixante ans ou après", () => {
  // « toute personne ayant pris sa retraite à 60 et plus », jusqu'à la réforme de janvier 2012 :
  // ni l'inapte parti à 55 ans, ni la carrière longue partie à 58 ans sans abattement.
  const inapte = assure({ ne: 1955, depart: 55, inapte: true,
    metiers: [[30, "salarie_nouvelle_caledonie"]] });
  const longue = assure({ ne: 1950, depart: 58, metiers: [[20, "salarie_nouvelle_caledonie"]] });
  for (const partie of [inapte, longue]) {
    assert.equal(foyer(partie, 2011, [[CAFAT, 1500]]).minimumVieillesse, 0);
    assert.ok(foyer(partie, 2012, [[CAFAT, 1500]]).minimumVieillesse > 0);
  }
  assert.ok(foyer(assure({ ne: 1950, depart: 60, metiers: [[20, "salarie_nouvelle_caledonie"]] }),
    2011, [[CAFAT, 1500]]).minimumVieillesse > 0);
});

test("la pension de moins de 7 000 francs, payée en une fois, n'ouvre pas le complément", () => {
  // « Si le montant mensuel brut de la pension est inférieur à 7 000 FCFP, la pension de
  // retraite est payée en une seule fois […]. Dans ce cas, l'assuré ne peut pas bénéficier du
  // complément de retraite de solidarité » (CLEISS, 2026).
  const de = (francs, ...suite) => foyer(caledonienne(), 2026,
    [[CAFAT, francs * PAR_AN, ...suite]]).minimumVieillesse;
  assert.equal(de(6990), 0);
  proche(de(7000), complement(118100.61, 7000 * PAR_AN), "7 000 F");
  // C'est le montant du jour où elle a été prise.
  assert.equal(de(7400, "2026-01-01", 6990 * PAR_AN), 0);
  // Le seuil est de l'arrêté n° 2009-1627 du 31 mars 2009.
  const partie = (effet) => foyer(caledonienne({ ne: 1949, depart: 60 }), 2012,
    [[CAFAT, 5000 * PAR_AN, effet]]).minimumVieillesse;
  assert.ok(partie("2009-01-01") > 0);
  assert.equal(partie("2009-05-01"), 0);
});

test("dix années de résidence continue, qui courent encore après le départ", () => {
  // En métropole jusqu'à 58 ans, puis neuf ans de CAFAT : dix ans de résidence en janvier 2027.
  const venue = caledonienne({
    metiers: [[25, "salarie_prive_non_cadre"], [58, "salarie_nouvelle_caledonie"]] });
  const pensions = [["regime_general", 2000], [CAFAT, 1000]];
  assert.equal(foyer(venue, 2026, pensions).minimumVieillesse, 0);
  assert.ok(foyer(venue, 2027, pensions).minimumVieillesse > 0);
});

test("une pension de la CAFAT d'avant 2007 n'ouvre pas le complément", () => {
  const ancienne = assure({ ne: 1945, depart: 60, metiers: [[30, "salarie_nouvelle_caledonie"]] });
  assert.equal(foyer(ancienne, 2006, [[CAFAT, 1000]]).minimumVieillesse, 0);
  assert.equal(foyer(ancienne, 2026, [[CAFAT, 1000]]).minimumVieillesse, 0);
});

// La pension de la CAFAT prise avant 2007 porte elle-même un minimum, sans condition de
// ressources ni de résidence : en points par an, 1 995 de cinq à neuf années de cotisation,
// 2 394 de dix à quatorze, 2 793 de quinze à dix-neuf, 4 788 dès quarante (délibération n° 111 du
// 24 juillet 1985), à 190,02 F le point en 2006.

const deCafat = (options) => {
  const { pensions_par_regime: pensions, avantages_appliques: avantages } = moteur.calculer(
    assure({ depart: 60, niveau: 0.1, ...options,
      metiers: [[options.debut, "salarie_nouvelle_caledonie"]] }));
  return { montant: pensions.find(({ regime }) => regime === CAFAT).montant,
    minimum: avantages.find(({ code }) => code === "minimum_de_pension_cafat") ?? null };
};

test("la pension de la CAFAT prise en 2006 est portée au minimum de ses années", () => {
  // « le premier minima actuellement versé à une personne ayant travaillé 5 ans est de
  // 31590 F » (conseil économique et social, 2006).
  const partie = (debut) => deCafat({ ne: 1946, debut });
  for (const [debut, francs] of [[55, 31590], [51, 31590], [50, 37910], [45, 44230]]) {
    const { montant, minimum } = partie(debut);
    proche(montant, francs * PAR_AN, `de ${debut} à 60 ans`);
    assert.match(minimum.libelle, /CAFAT/u);
    assert.ok(minimum.montant > 0 && minimum.montant < montant);
  }
  assert.equal(partie(56).minimum, null, "quatre années n'en ouvrent aucun");
  // Partie à 58 ans après treize années : après l'abattement, le même minimum.
  proche(deCafat({ ne: 1948, depart: 58, debut: 45 }).montant, 37910 * PAR_AN, "abattue");
});

test("ni la pension plus haute que lui, ni celle prise depuis 2007, ne sont relevées", () => {
  assert.equal(deCafat({ ne: 1946, debut: 20, niveau: 1.5 }).minimum, null);
  const { montant, minimum } = deCafat({ ne: 1948, debut: 45 });
  assert.equal(minimum, null);
  assert.ok(montant < 44230 * PAR_AN);
});

test("d'octobre 1969 à mai 1985, le minimum est en francs de mars 1969, qui suivent les prix", () => {
  const enFrancsDe1969 = (options, annee, francs) => proche(deCafat(options).montant,
    francs * PAR_AN * moteur.macro.coefficientPrix(1969, annee), `${francs} F en ${annee}`);
  assert.equal(deCafat({ ne: 1909, debut: 40 }).minimum, null, "aucun en janvier 1969");
  // 6 000 F par mois de dix à dix-neuf années (délibération n° 107 du 29 octobre 1969).
  enFrancsDe1969({ ne: 1910, debut: 45 }, 1970, 6000);
  // 7 000 F de quinze à dix-neuf, 8 000 F de vingt à vingt-quatre (n° 270 du 3 décembre 1970).
  enFrancsDe1969({ ne: 1920, debut: 45 }, 1980, 7000);
  enFrancsDe1969({ ne: 1920, debut: 40 }, 1980, 8000);
  assert.equal(deCafat({ ne: 1920, debut: 51 }).minimum, null, "neuf années n'en ouvrent aucun");
});

test("les années d'après 60 ans ne mènent qu'aux deux premiers paliers", () => {
  // « lorsqu'elles sont nécessaires pour permettre aux travailleurs de bénéficier du montant
  // minimum de pension affecté à la première ou à la deuxième tranche » (délibération n° 362 du
  // 9 décembre 1971).
  const en1975 = 7000 * PAR_AN * moteur.macro.coefficientPrix(1969, 1975);
  proche(deCafat({ ne: 1910, depart: 65, debut: 48 }).montant, en1975, "douze années puis cinq");
  proche(deCafat({ ne: 1910, depart: 65, debut: 45 }).montant, en1975, "quinze années puis cinq");
  // Depuis juin 1985, toutes comptent : vingt années au départ, 3 192 points.
  proche(deCafat({ ne: 1941, depart: 65, debut: 45 }).montant, 50550 * PAR_AN, "en 2006");
});

test("d'août 1983 à mai 1985, nul versement sous 5 000 francs par mois", () => {
  // « quel que soit le nombre d'années de salariat » (délibération n° 571 du 23 juin 1983).
  proche(deCafat({ ne: 1924, debut: 54, niveau: 0.05 }).montant, 5000 * PAR_AN, "en 1984");
  proche(deCafat({ ne: 1924, debut: 45 }).montant,
    7000 * PAR_AN * moteur.macro.coefficientPrix(1969, 1984), "quinze années");
});

// La Polynésie française : l'allocation complémentaire de retraite.

test("la Polynésie complète les retraites jusqu'à 85 000 francs par mois", () => {
  const servi = foyer(polynesienne(), 2026, [[CPS, 3000]]);
  proche(servi.minimumVieillesse, 85000 * PAR_AN - 3000, "l'allocation");
  proche(servi.minimumVieillesse, 5547.60, "la même, en euros");
  assert.match(servi.avantage().libelle, /^Allocation complémentaire de retraite/u);
  // Le montant de l'année : 74 000 F de septembre 2008 à juin 2013.
  const partie2010 = assure({ ne: 1945, depart: 65, metiers: [[45, "salarie_polynesie"]] });
  proche(foyer(partie2010, 2010, [[CPS, 3000]]).minimumVieillesse, 74000 * PAR_AN - 3000,
    "en 2010");
  proche(foyer(partie2010, 2013, [[CPS, 3000]]).minimumVieillesse, 80000 * PAR_AN - 3000,
    "en 2013");
});

test("la Polynésie ajoute la moitié pour le conjoint à charge de quarante-cinq ans", () => {
  const avec = (conjoint, pension = 3000) => foyer(
    polynesienne({ conjoint }), 2026, [[CPS, pension]]).minimumVieillesse;
  proche(avec(conjointDe("1970-06-01")), 127500 * PAR_AN - 3000, "un conjoint à charge de 56 ans");
  proche(avec(conjointDe("1985-06-01")), 85000 * PAR_AN - 3000, "un conjoint de 41 ans");
  proche(avec(conjointDe("1970-06-01", 1200)), 85000 * PAR_AN - 4200,
    "un conjoint de 56 ans qui a ses revenus");
  proche(avec(conjointDe("1958-06-01", 2000)), (148750 * PAR_AN - 5000) / 2,
    "deux allocataires, chacun la moitié");
  assert.equal(avec(conjointDe("1958-06-01", 14000)), 0);
});

test("la Polynésie la sert à l'âge légal de l'année, et le garde à qui l'a eu", () => {
  // L'âge légal est de 62 ans depuis 2023, de 60 ans jusqu'en 2019.
  const nee = (ne) => assure({ ne, depart: 60, metiers: [[40, "salarie_polynesie"]] });
  assert.equal(foyer(nee(1965), 2026, [[CPS, 3000]]).minimumVieillesse, 0);
  assert.ok(foyer(nee(1964), 2026, [[CPS, 3000]]).minimumVieillesse > 0);
  // Née en janvier 1959, soixante ans en janvier 2019 : l'âge légal d'alors.
  assert.ok(foyer(nee(1959), 2019, [[CPS, 3000]]).minimumVieillesse > 0);
  assert.ok(foyer(nee(1959), 2020, [[CPS, 3000]]).minimumVieillesse > 0);
});

test("l'âge est celui du texte le jour où la pension est prise", () => {
  // Née en juin 1960 : soixante ans et demi en décembre 2020, l'âge légal de 2020 ; partie en mars
  // 2021, où il est de soixante et un ans, elle attend juin.
  const partie = assure({ ne: 1960, mois: 6, depart: 60.75, metiers: [[40, "salarie_polynesie"]] });
  const servi = (jour) => foyer(partie, 2021, [[CPS, 3000]], jour).minimumVieillesse;
  assert.equal(servi("2021-03-01"), 0);
  assert.ok(servi("2021-06-01") > 0);
});

test("l'allocation complémentaire est aux retraités de la caisse polynésienne", () => {
  // « les retraités du régime des salariés, du régime des prestations sociales du monde rural et
  // du régime volontaire de retraite » (délibération n° 82-33, article 13). L'allocation de
  // solidarité exclut qui a déjà une pension (article 4).
  const partie2010 = (metiers) => assure({ ne: 1945, depart: 65, metiers,
    etranger: { collectivite: "PF" } });
  const metropole = [25, "salarie_prive_non_cadre"];
  assert.equal(foyer(partie2010([metropole]), 2026, [["regime_general", 3000]])
    .minimumVieillesse, 0);
  proche(foyer(partie2010([metropole, [58, "salarie_polynesie"]]), 2026,
    [["regime_general", 3000], [CPS, 500]]).minimumVieillesse, 85000 * PAR_AN - 3500,
  "avec une pension de la caisse");
});

test("la Polynésie demande plus de quinze ans de résidence, et rien avant août 1982", () => {
  const venue = (debut) => polynesienne({
    metiers: [[25, "salarie_prive_non_cadre"], [debut, "salarie_polynesie"]] });
  assert.equal(foyer(venue(55), 2026, [[CPS, 1000]]).minimumVieillesse, 0);
  assert.ok(foyer(venue(51), 2026, [[CPS, 1000]]).minimumVieillesse > 0);
  const ancienne = assure({ ne: 1915, depart: 65, metiers: [[53, "salarie_polynesie"]] });
  assert.equal(foyer(ancienne, 1981, [[CPS, 100]]).minimumVieillesse, 0);
  assert.ok(foyer(ancienne, 1983, [[CPS, 100]]).minimumVieillesse > 0);
});

// Mayotte, Saint-Pierre-et-Miquelon, Wallis-et-Futuna.

const mahoraise = (options = {}) => assure({
  ne: 1958, depart: 65, metiers: [[45, "salarie_mayotte"]], ...options });

test("Mayotte sert son allocation spéciale, non l'ASPA", () => {
  const servi = foyer(mahoraise(), 2023, [["cssm_mayotte", 2000]]);
  proche(servi.minimumVieillesse, 7566.60 - 2000, "en 2023");
  assert.match(servi.avantage().libelle, /^Allocation spéciale pour les personnes âgées/u);
  proche(foyer(mahoraise({ conjoint: conjointDe("1957-06-01", 1000) }), 2023,
    [["cssm_mayotte", 2000]]).minimumVieillesse, (11056.08 - 3000) / 2, "deux allocataires");
  // Elle suit l'ASPA (ordonnance n° 2002-411, article 29) : 12 523,08 € en 2026 pour
  // 11 532,96 € en 2023.
  proche(foyer(mahoraise(), 2026, [["cssm_mayotte", 2000]]).minimumVieillesse,
    7566.60 * 12523.08 / 11532.96 - 2000, "en 2026");
  assert.equal(foyer(mahoraise({ ne: 1962, depart: 62 }), 2026,
    [["cssm_mayotte", 2000]]).minimumVieillesse, 0);
});

test("Mayotte rejoint le montant de l'ASPA en 2035", () => {
  const seule = (annee) => foyer(mahoraise(), annee, [["cssm_mayotte", 2000]]).minimumVieillesse
    + 2000;
  const aspa = (annee) => moteur.minimumVieillesse.plafond(annee)[0];
  proche(seule(2035), aspa(2035), "en 2035");
  const parts = [2027, 2028, 2030, 2034, 2035].map((annee) => seule(annee) / aspa(annee));
  assert.ok(parts.every((part, rang) => rang === 0 || part > parts[rang - 1]), `${parts}`);
});

test("à Mayotte avant 2012, le maximum est plus bas que le plafond", () => {
  // 1 800 € au plus sous un plafond de 3 000 € en 2003, à 60 ans.
  const ancienne = assure({ ne: 1943, depart: 60, metiers: [[45, "salarie_mayotte"]] });
  proche(foyer(ancienne, 2003, [["cssm_mayotte", 500]]).minimumVieillesse, 1800, "le maximum");
  proche(foyer(ancienne, 2003, [["cssm_mayotte", 2000]]).minimumVieillesse, 1000, "le plafond");
  assert.equal(foyer(ancienne, 2002, [["cssm_mayotte", 500]]).minimumVieillesse, 0);
});

test("à Mayotte, l'inapte a l'allocation à l'âge du décret : cinquante ans, puis soixante", () => {
  // Article 23, III, et article 5 : cinquante ans de 2003 à 2005, un an de plus chaque année ;
  // article 23, I : soixante ans depuis 2010.
  const servi = (ne, annee, inapte = true) => foyer(assure({ ne, depart: annee - ne, inapte,
    metiers: [[30, "salarie_mayotte"]] }), annee, [["cssm_mayotte", 500]]).minimumVieillesse;
  proche(servi(1953, 2003), 1800, "à cinquante ans en 2003");
  assert.equal(servi(1953, 2003, false), 0);
  assert.equal(servi(1956, 2009), 0);
  assert.ok(servi(1955, 2009) > 0);
  assert.equal(servi(1951, 2010), 0);
  assert.ok(servi(1950, 2010) > 0);
});

test("à Saint-Pierre-et-Miquelon, deux étages d'août 1987 à juin 2016", () => {
  // L'allocation minimale porte la pension à 16 300 F ; la supplémentaire y ajoute 22 300 F au
  // plus, 31 000 F pour deux allocataires, sous 38 600 F de ressources, 63 600 F pour un couple.
  const francs = (montant) => montant / 6.55957;
  const servi = (pension, conjoint = null) => foyer(assure({ ne: 1927, depart: 60, conjoint,
    metiers: [[35, "salarie_saint_pierre_et_miquelon"]] }), 1987,
  [["cps_saint_pierre_et_miquelon", francs(pension)]]).minimumVieillesse;
  proche(servi(5000), francs(33600), "seule");
  proche(servi(20000), francs(18600), "seule, au-dessus du premier étage");
  const jeune = conjointDe("1935-06-01");
  const mariee = (pension) => servi(pension, { ...jeune, mariage: "1960-06-01" });
  proche(mariee(5000), francs(11300 + 22300), "seule allocataire d'un couple");
  proche(mariee(16300), francs(22300), "sans premier étage");
  proche(mariee(30000), francs(22300), "de même");
  proche(mariee(45000), francs(18600), "sous le plafond du couple");
  // Deux allocataires : à chacun son premier étage, et la moitié du second, 63 600 − 20 000 −
  // 16 300 F.
  proche(servi(20000, { ...conjointDe("1926-06-01"), mariage: "1960-06-01" }),
    francs(27300 / 2), "deux allocataires");
  // Depuis juillet 2016, l'allocation entière d'une personne seule, sous le plafond du couple.
  const partie2020 = assure({ ne: 1954, depart: 66, conjoint: conjointDe("1965-06-01"),
    metiers: [[30, "salarie_saint_pierre_et_miquelon"]] });
  proche(foyer(partie2020, 2020, [["cps_saint_pierre_et_miquelon", 6000]]).minimumVieillesse,
    14014.18, "en 2020");
});

test("Saint-Pierre-et-Miquelon sert l'ASPA à ses montants", () => {
  const nee = assure({ ne: 1954, depart: 66,
    metiers: [[30, "salarie_saint_pierre_et_miquelon"]] });
  const servi = foyer(nee, 2020, [["cps_saint_pierre_et_miquelon", 6000]]);
  proche(servi.minimumVieillesse, 14014.18 - 6000, "en 2020");
  assert.match(servi.avantage().libelle, /Saint-Pierre-et-Miquelon/u);
  // 1 372,86 € par mois au 1er janvier 2025 (CLEISS).
  proche(foyer(nee, 2025, [["cps_saint_pierre_et_miquelon", 6000]]).minimumVieillesse,
    1372.86 * 12 - 6000, "en 2025");
});

test("Wallis-et-Futuna n'a pas de minimum que l'on ait trouvé", () => {
  const nee = assure({ ne: 1958, depart: 66, metiers: [[30, "salarie_wallis_et_futuna"]] });
  const servi = foyer(nee, 2026, [["wallis_et_futuna", 2000]]);
  assert.equal(servi.minimumVieillesse, 0);
});

// Où l'on réside.

test("chaque résidence que la saisie accepte en France a sa règle", () => {
  assert.deepEqual(RESIDENCES_EN_FRANCE, [METROPOLE, ...Object.keys(COLLECTIVITES)]);
});

test("la résidence est présumée là où finit la carrière, sauf déclaration", () => {
  const code = (options) => collectiviteDeResidence(moteur, caledonienne(options));
  assert.equal(code(), "NC");
  assert.equal(code({ metiers: [[45, "fonctionnaire_pacifique"]] }), "NC");
  assert.equal(code({ metiers: [[45, "salarie_polynesie"]] }), "PF");
  assert.equal(code({ metiers: [[45, "salarie_nouvelle_caledonie"], [60, "sans_activite"]] }),
    "NC");
  assert.equal(code({ metiers: [[45, "salarie_nouvelle_caledonie"],
    [55, "salarie_prive_non_cadre"]] }), null);
  assert.equal(code({ etranger: { collectivite: "metropole" } }), null);
  assert.equal(code({ etranger: { collectivite: "PF" } }), "PF");
  assert.equal(code({ etranger: { residence: "MA" } }), null);
  assert.equal(code({ metiers: [[25, "salarie_prive_non_cadre"]] }), null);
});

test("de retour en métropole, la Calédonienne a l'ASPA, non le complément", () => {
  const rentree = caledonienne({ etranger: { collectivite: "metropole" } });
  const servi = foyer(rentree, 2026, [[CAFAT, 3000]]);
  proche(servi.minimumVieillesse, 12523.08 - 3000, "l'ASPA");
  assert.equal(servi.avantage().libelle, "Minimum vieillesse (ASPA)");
  // À l'étranger, ni l'une ni l'autre.
  const partie = caledonienne({ etranger: { residence: "MA" } });
  assert.equal(foyer(partie, 2026, [[CAFAT, 3000]]).minimumVieillesse, 0);
});

test("une retraitée de métropole installée en Calédonie n'a plus l'ASPA", () => {
  const installee = assure({ ne: 1959, depart: 67, metiers: [[45, "salarie_prive_non_cadre"]],
    etranger: { collectivite: "NC" } });
  assert.equal(foyer(installee, 2026, [["regime_general", 3000]]).minimumVieillesse, 0);
});

test("les mois passés en France se comptent pour l'ASPA, non pour le minimum d'un territoire", () => {
  // Plus de neuf mois par année civile (R. 111-2) ; les textes de Nouméa et de Papeete n'en
  // demandent aucun.
  const huitMois = (nee) => ({ ...nee, etranger: { mois_en_france: 8 } });
  const servi = (nee, regime) => foyer(nee, 2026, [[regime, 3000]]).minimumVieillesse;
  assert.ok(servi(caledonienne(huitMois({})), CAFAT) > 0);
  assert.ok(servi(polynesienne(huitMois({})), CPS) > 0);
  const aSaintPierre = { metiers: [[30, "salarie_saint_pierre_et_miquelon"]] };
  assert.ok(servi(caledonienne(aSaintPierre), "cps_saint_pierre_et_miquelon") > 0);
  assert.equal(servi(caledonienne(huitMois(aSaintPierre)), "cps_saint_pierre_et_miquelon"), 0);
  // À Mayotte, la résidence s'entend depuis janvier 2026 « dans les conditions prévues à
  // l'article L. 815-1 » (ordonnance n° 2002-411, article 28), neuf mois compris.
  const aMayotte = mahoraise(huitMois({}));
  const allocation = (annee) => foyer(aMayotte, annee, [["cssm_mayotte", 2000]]).minimumVieillesse;
  assert.ok(allocation(2025) > 0);
  assert.deepEqual([2026, 2027, 2028].map(allocation), [0, 0, 0]);
});

// Le scénario 1, au départ et chaque année.

test("le scénario 1 sert le minimum du territoire au départ comme aujourd'hui", () => {
  for (const [affiliation, plancher, libelle] of [
    ["salarie_nouvelle_caledonie", 118100.61 * PAR_AN, /^Complément de retraite/u],
    ["salarie_polynesie", 85000 * PAR_AN, /^Allocation complémentaire/u],
  ]) {
    const carriere = caledonienne({ metiers: [[45, affiliation]], niveau: 0.2 });
    const resultat = moteur.calculer(carriere);
    const minimum = resultat.avantages_appliques.find(({ code }) => code === "minimum_vieillesse");
    assert.match(minimum.libelle, libelle);
    // Le complément laisse la retraite complémentaire en sus ; l'allocation la compte. À la
    // dizaine de francs par mois la plus proche.
    const comptees = resultat.pensions_par_regime.filter(({ regime }) => regime !== ARRCO
      && moteur.catalogue.obtenir(regime).etage === "base")
      .reduce((somme, { montant }) => somme + montant, 0.0);
    proche(comptees + minimum.montant, plancher, `${affiliation}, au départ`, 5 * PAR_AN);
    const servi = actuelAujourdhui(simulateur, carriere, resultat, 2026);
    proche(servi.minimum_vieillesse, minimum.montant, `${affiliation}, en 2026`, 25);
  }
});
