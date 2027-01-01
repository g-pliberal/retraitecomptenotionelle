/**
 * La garantie vieillesse de la proposition en Nouvelle-Calédonie, en Polynésie française et
 * à Wallis-et-Futuna (décision 160 du programme, le 1er janvier 2027 : « Non, comme l'ASPA »).
 * Elle ne s'y sert pas ; l'aide que chaque territoire sert à la place de l'ASPA y reste due,
 * au même barème qu'au système 1. À Mayotte et à Saint-Pierre-et-Miquelon, dont la branche
 * vieillesse nationale paie le minimum, la garantie le remplace, au montant de la métropole.
 *
 * Les montants attendus se refont à la main, des textes que `minimum-outre-mer.test.js`
 * cite : 99 337,03 F CFP par mois et 1 103,74 F par année au-delà de cinq, moins les pensions
 * de base, en Nouvelle-Calédonie ; un revenu porté à 85 000 F en Polynésie. Mille francs CFP
 * font 8,38 euros.
 *
 *     node --test tests/js/garantie-territoires.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { cheminDuSystemeActuel } from "../../moteur/js/cycle-de-vie.js";
import { cheminDeLaProposition } from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });

/** Un franc CFP par mois, en euros par an. */
const PAR_AN = 12 * 0.00838;

/** Le plancher de la garantie pour qui vit seul, par an, en euros de 2026. */
const PLANCHER = 12 * 1050;

/** Le complément calédonien, arrondi à la dizaine de francs (`minimum-outre-mer.test.js`). */
const complementCaledonien = (minimum, base) => (
  10 * Math.floor((minimum - base / PAR_AN) / 10 + 0.5) * PAR_AN);

/** Née en janvier 1959, de 45 à 67 ans au cinquième du salaire moyen : elle part en 2026. */
const simuler = (statut, {
  ne = 1959, debut = 45, depart = 67, niveau = 0.2, etranger = null,
} = {}) => simulateur.simuler(Carriere.depuisParcours({
  annee_naissance: ne, mois_naissance: 1, jour_naissance: 1, sexe: "F",
  metiers: [{ affiliation: statut, age_debut: debut, niveau_salaire: niveau }],
  age_liquidation: depart, macro: simulateur.macro, etranger,
}));

const proche = (valeur, attendu, message, ecart = 0.005) => assert.ok(
  Math.abs(valeur - attendu) <= ecart, `${message} : ${valeur} au lieu de ${attendu}`);

/** La pension du compte d'une caisse, `null` pour la base, le centième du fonds ôté. */
const auCompte = (liberal, cherchee) => 0.99 * liberal.caisses
  .find(({ caisse }) => caisse === cherchee).compte;

test("en Nouvelle-Calédonie, le complément de la CAFAT, et non la garantie", () => {
  const { notionnel_liberal: liberal } = simuler("salarie_nouvelle_caledonie", { debut: 52 });
  const garantie = liberal.garantie_vieillesse;
  assert.equal(garantie.territoire, "NC");
  assert.equal(garantie.condition_de_residence, false);
  // 15 années pleines : 99 337,03 + 10 × 1 103,74 = 110 374,43 F par mois, moins la base. Ce
  // que l'Agirc-Arrco a fait entrer au compte reste une complémentaire, que le texte ne
  // déduit pas.
  const base = auCompte(liberal, null);
  assert.ok(auCompte(liberal, "agirc_arrco") > 100);
  proche(garantie.pension_contributive, base + auCompte(liberal, "agirc_arrco"), "la pension");
  proche(garantie.complement, complementCaledonien(110374.43, base), "le complément");
  assert.ok(garantie.servie_a_la_liquidation && !garantie.differee);
  proche(liberal.pension_annuelle, garantie.pension_contributive + garantie.complement,
    "la pension et le complément");
});

test("en Polynésie, l'allocation qui porte le revenu à 85 000 francs par mois", () => {
  const { actuel, notionnel_liberal: liberal } = simuler("salarie_polynesie");
  assert.equal(liberal.garantie_vieillesse.territoire, "PF");
  // 85 000 F font 8 547,60 € par an, sous le plancher de la garantie.
  proche(liberal.pension_annuelle, 8547.60, "le revenu minimum");
  proche(actuel.pension_annuelle, 8547.60, "le même qu'au système 1");
});

test("à Wallis-et-Futuna, ni garantie, ni aide que le calcul connaisse", () => {
  const { notionnel_liberal: liberal } = simuler("salarie_wallis_et_futuna");
  assert.equal(liberal.garantie_vieillesse.territoire, "WF");
  assert.equal(liberal.garantie_vieillesse.complement, 0);
  assert.equal(liberal.pension_annuelle, liberal.garantie_vieillesse.pension_contributive);
});

test("partie en métropole, ou à Mayotte et à Saint-Pierre-et-Miquelon, elle a la garantie", () => {
  for (const [statut, etranger] of [
    ["salarie_nouvelle_caledonie", { collectivite: "metropole" }],
    ["salarie_polynesie", { collectivite: "metropole" }],
    ["salarie_mayotte", null], ["salarie_saint_pierre_et_miquelon", null]]) {
    const { garantie_vieillesse: garantie } = simuler(statut, { etranger }).notionnel_liberal;
    assert.equal(garantie.territoire, null, statut);
    // Sous la moitié du plancher, la garantie comble tout l'écart.
    assert.ok(garantie.pension_contributive < PLANCHER / 2, statut);
    proche(garantie.complement, PLANCHER - garantie.pension_contributive, statut);
  }
});

test("la retraitée de métropole qui s'y installe n'a ni garantie, ni aide de leurs caisses", () => {
  for (const collectivite of ["NC", "PF", "WF"]) {
    const { notionnel_liberal: liberal } = simuler(
      "salarie_prive_non_cadre", { etranger: { collectivite } });
    assert.equal(liberal.garantie_vieillesse.territoire, collectivite);
    assert.equal(liberal.garantie_vieillesse.complement, 0, collectivite);
  }
});

test("l'aide se sert à l'âge du territoire, sans attendre 65 ans", () => {
  // Partie à 62 ans en 2024, l'âge légal de la Polynésie, où la garantie attendrait 2027.
  const comparaison = simuler("salarie_polynesie", { ne: 1962, debut: 40, depart: 62 });
  const { garantie_vieillesse: garantie } = comparaison.notionnel_liberal;
  assert.ok(garantie.servie_a_la_liquidation && !garantie.differee);
  proche(comparaison.notionnel_liberal.pension_annuelle, 8547.60, "en 2024");
  // Et aujourd'hui, sur la pension d'aujourd'hui.
  const { aujourd_hui: aujourdhui } = comparaison;
  assert.ok(aujourdhui.garantie_vieillesse > 0);
  proche(aujourdhui.notionnels.notionnel_liberal, aujourdhui.actuel.pension_annuelle,
    "le même revenu minimum dans les deux systèmes");
});

test("année après année, l'aide suit la pension que la proposition sert", () => {
  const annees = (statut) => {
    const comparaison = simuler(statut);
    const actuel = cheminDuSystemeActuel(simulateur, comparaison, 2040);
    return cheminDeLaProposition(simulateur, comparaison, 2040).map((ligne, rang) => {
      assert.equal(ligne.annee, actuel[rang].annee);
      return [ligne, actuel[rang]];
    });
  };
  // En Polynésie, les deux systèmes portent toutes les pensions au même revenu.
  const polynesie = annees("salarie_polynesie");
  assert.equal(polynesie.length, 15);
  for (const [{ annee, pension, garantie, rente }, actuel] of polynesie) {
    proche(pension + garantie + rente, actuel.pension + actuel.minimum, `en ${annee}`);
  }
  // En Nouvelle-Calédonie, à la même base ; une complémentaire s'y ajoute, et n'y vaut pas
  // plus de 1 500 € par an ici.
  for (const [{ annee, pension, garantie, rente }, actuel] of annees("salarie_nouvelle_caledonie")) {
    assert.ok(garantie > 0, `${annee}`);
    proche(pension + garantie + rente, actuel.pension + actuel.minimum, `en ${annee}`, 1500);
  }
});

test("une pension de la CAFAT de moins de 7 000 francs, payée en une fois, ferme l'aide", () => {
  // « Si le montant mensuel brut de la pension est inférieur à 7 000 FCFP, la pension de
  // retraite est payée en une seule fois […]. Dans ce cas, l'assuré ne peut pas bénéficier du
  // complément de retraite de solidarité » (CLEISS, 2026). Qui y a droit aujourd'hui le garde,
  // même si son compte sert moins ; qui n'y a pas droit ne le gagne pas.
  const seuil = 7000 * PAR_AN;
  const dixAnnees = (niveau) => {
    const comparaison = simuler("salarie_nouvelle_caledonie", { debut: 57, niveau });
    const { droit } = comparaison.notionnel_liberal.caisses.find(({ caisse }) => caisse === null);
    return [droit, comparaison.notionnel_liberal,
      cheminDeLaProposition(simulateur, comparaison, 2040)];
  };
  const [admise, liberal, chemin] = dixAnnees(0.15);
  assert.ok(admise > seuil && auCompte(liberal, null) < seuil);
  // Dix années : 99 337,03 + 5 × 1 103,74 = 104 855,73 F par mois.
  proche(liberal.garantie_vieillesse.complement,
    complementCaledonien(104855.73, auCompte(liberal, null)), "le complément gardé");
  assert.ok(chemin.every(({ garantie }) => garantie > 0));
  const [payeeEnUneFois, sans, sansAide] = dixAnnees(0.1);
  assert.ok(payeeEnUneFois < seuil);
  assert.equal(sans.garantie_vieillesse.complement, 0);
  assert.ok(sansAide.some(({ pension }) => pension > seuil));
  assert.ok(sansAide.every(({ garantie }) => garantie === 0));
});

test("le départ que la proposition reporte à 65 ans garde l'aide", () => {
  // Née en 1969, elle voulait partir à 62 ans : la proposition la fait partir en 2034, quand
  // toutes ses caisses sont au compte. Le minimum est celui du système 1 à cet âge, l'aide
  // comblant ce que la base laisse ; chacune s'arrondit à la dizaine de francs, un euro par an.
  const { notionnel_liberal: liberal } = simuler(
    "salarie_nouvelle_caledonie", { ne: 1969, depart: 62 });
  const { actuel } = simuler("salarie_nouvelle_caledonie", { ne: 1969, depart: 65 });
  const cafat = actuel.pensions_par_regime
    .find(({ regime }) => regime === "cafat_nouvelle_caledonie").montant;
  const aide = actuel.avantages_appliques.find(({ code }) => code === "minimum_vieillesse").montant;
  assert.ok(aide > 0 && auCompte(liberal, null) !== cafat);
  proche(liberal.garantie_vieillesse.complement + auCompte(liberal, null), aide + cafat,
    "le même minimum", 1.01);
});
