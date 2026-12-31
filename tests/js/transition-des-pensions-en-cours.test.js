/**
 * La transition des pensions déjà servies à la bascule : la règle de la
 * proposition du parti (le scénario 6), et d'elle seule.
 *
 * Les valeurs attendues sont posées à la main depuis les décisions du
 * propriétaire (`docs/feuille_de_route_programme.md`), jamais lues au moteur :
 *
 * - 87 et 109 : « Un cinquième en 2026, la baisse entière en 2030 », pour tout
 *   le stock. De 1 000 € à 600 €, l'écart de 400 € se parcourt par 80 € :
 *   920, 840, 760, 680, 600 ;
 * - 113 : « La règle joue dans les deux sens » : de 500 € à 1 000 €, 600 € la
 *   première année ;
 * - 37 et 43 : une caisse entre au compte quand elle n'a plus de réserve ;
 *   l'Agirc-Arrco, qui fixe ses pensions, les garde jusque-là. Son entrée est
 *   en 2030, celle des avocats en 2049 ; l'Ircantec, les indépendants, les
 *   libéraux et les navigants tiennent au-delà de 2070 (projection des
 *   réserves, relue par `tests/test_integration_complementaires_baisse.py`) ;
 * - 153 : dès l'entrée de sa caisse, la masse salariale, sans limite de durée ;
 *   jusque-là, sa règle : les prix, ou la valeur de service de l'Agirc-Arrco
 *   (71), que le COR projette au salaire moyen moins 1,16 point de 2027 à 2037,
 *   soit 1,29 % contre 1,75 % de prix (`tests/test_pont.py`) ;
 * - 129 : la baisse se compte sur ce que le retraité touche en 2026.
 *
 *     node --test tests/js/transition-des-pensions-en-cours.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { fluxDesSystemes } from "../../moteur/js/cycle-de-vie.js";
import {
  faireVivre, finDeToutesLesBaisses, RevalorisationServie,
} from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8"));

// La transition seule : le centième que le fonds des mauvaises années retient
// de ces pensions a ses essais à lui (`fonds-des-mauvaises-annees.test.js`).
const SANS_FONDS = { ...PARAMETRES_DEFAUT, taux_fonds_mauvaises_annees: 0.0 };
const simulateur = new Simulateur(paquet, SANS_FONDS);
const sousLeCor = new Simulateur(paquet, {
  ...SANS_FONDS, conventions_cor: true, minimum_vieillesse_dans_le_scenario_actuel: false,
});
const servieDe = (sur) => new RevalorisationServie(
  sur, sur.parametres.annee_debut_repartition, 2075);
const servie = servieDe(simulateur);

/** Comme `pytest.approx` : 10⁻⁹ relatif, un millionième absolu. */
const proche = (lu, attendu, message, rel = 1e-9) => assert.ok(
  Math.abs(lu - attendu) <= Math.max(1e-6, rel * Math.abs(attendu)),
  `${message} : ${lu} au lieu de ${attendu}`);

/** L'indice du compte de `depuis` à `jusqua`, en euros constants : le produit
 *  des taux du compte, déflaté des prix. */
function indice(depuis, jusqua, sur = simulateur) {
  let produit = 1.0;
  for (let annee = depuis + 1; annee <= jusqua; annee += 1) {
    produit *= 1.0 + sur.indexation.taux(annee).taux;
  }
  return produit / sur.macro.coefficientPrix(depuis, jusqua);
}

const seule = (regime) => new Map([[regime, 1000]]);

test("au régime général, l'écart se parcourt par cinquièmes, et la masse salariale mène le tout", () => {
  const attendus = { 2026: 920, 2027: 840, 2028: 760, 2029: 680, 2030: 600, 2031: 600, 2050: 600 };
  for (const [annee, niveau] of Object.entries(attendus)) {
    proche(servie.pensionEnCours(seule("regime_general"), 1000, 600, Number(annee)),
      niveau * indice(2026, Number(annee)), annee);
  }
  // La même, la baisse faite d'un coup : ce qui reste à parcourir est nul dès 2026.
  for (const annee of [2026, 2028, 2050]) {
    proche(servie.pensionEnCours(seule("regime_general"), 1000, 600, annee, { entiere: true }),
      600 * indice(2026, annee), `entière ${annee}`);
  }
});

test("une pension que le compte relève monte par cinquièmes", () => {
  assert.equal(servie.pensionEnCours(seule("regime_general"), 500, 1000, 2026), 600);
  proche(servie.pensionEnCours(seule("regime_general"), 500, 1000, 2030),
    1000 * indice(2026, 2030), "2030");
});

test("l'Agirc-Arrco garde ses pensions et sa valeur de service jusqu'en 2030, puis baisse par cinquièmes", () => {
  const cor = servieDe(sousLeCor);
  // Le salaire moyen moins 1,16 point : 1,29 %, contre 1,75 % de prix.
  const service = (1.0129 / 1.0175);
  const attendus = {
    2026: 1000, 2027: 1000 * service, 2029: 1000 * service ** 3,
    2030: 920 * service ** 4,
    2031: 840 * service ** 4 * indice(2030, 2031, sousLeCor),
    2034: 600 * service ** 4 * indice(2030, 2034, sousLeCor),
    2050: 600 * service ** 4 * indice(2030, 2050, sousLeCor),
  };
  for (const [annee, attendu] of Object.entries(attendus)) {
    // Les caisses fondues dans l'Agirc-Arrco, et celles qui servent son point, suivent son sort.
    for (const regime of ["agirc_arrco", "arrco", "agirc"]) {
      proche(cor.pensionEnCours(seule(regime), 1000, 600, Number(annee)), attendu,
        `${regime} ${annee}`, 1e-6);
    }
  }
  // Sans les conventions du COR, sa règle est celle des prix.
  assert.equal(servie.pensionEnCours(seule("agirc_arrco"), 1000, 600, 2029), 1000);
  assert.equal(servie.pensionEnCours(seule("arrco_cultes"), 1000, 600, 2029), 1000);
});

test("une complémentaire que l'État règle baisse dès la bascule, et garde les prix tant qu'elle reste à part", () => {
  for (const regime of ["ircantec", "igrante", "rci", "rco_artisans", "cipav_complementaire",
    "carmf_complementaire", "crpnpac", "banque_de_france"]) {
    assert.equal(servie.pensionEnCours(seule(regime), 1000, 600, 2026), 920, regime);
    assert.equal(servie.pensionEnCours(seule(regime), 1000, 600, 2030), 600, regime);
    assert.equal(servie.pensionEnCours(seule(regime), 1000, 600, 2070), 600, regime);
  }
  // Les avocats : les prix jusqu'en 2049, la masse salariale ensuite.
  assert.equal(servie.pensionEnCours(seule("cnbf_complementaire"), 1000, 600, 2049), 600);
  proche(servie.pensionEnCours(seule("cnbf_complementaire"), 1000, 600, 2050),
    600 * indice(2049, 2050), "avocats 2050");
  // La complémentaire agricole n'a plus de réserve dès 2026 : elle entre à la bascule.
  proche(servie.pensionEnCours(seule("msa_rco"), 1000, 600, 2030), 600 * indice(2026, 2030), "RCO");
});

test("la baisse se partage entre les régimes, à proportion de ce que chacun sert", () => {
  const deux = new Map([["regime_general", 750], ["agirc_arrco", 250]]);
  // En 2026, un cinquième de l'écart sur les trois quarts de la pension : 1 000 − 60.
  proche(servie.pensionEnCours(deux, 1000, 600, 2026), 940, "2026");
  // En 2030, le régime général a fait la sienne, l'Agirc-Arrco son premier cinquième.
  proche(servie.pensionEnCours(deux, 1000, 600, 2030),
    0.75 * 600 * indice(2026, 2030) + 0.25 * 920, "2030");
  // Ce que les régimes servent peut ne pas faire le total : la majoration pour
  // enfants, comptée à part, suit la proportion.
  proche(servie.pensionEnCours(new Map([["regime_general", 675], ["agirc_arrco", 225]]),
    1000, 600, 2026), 940, "majoration");
  // Sans rien savoir des régimes, celui de tous : absorbé à la bascule.
  proche(servie.pensionEnCours(new Map(), 1000, 600, 2026), 920, "sans régime");
});

test("une bascule plus tardive que l'entrée d'une caisse la fait entrer à la bascule", () => {
  const plusTard = servieDe(new Simulateur(paquet, { ...PARAMETRES_DEFAUT, annee_bascule: 2035 }));
  assert.equal(plusTard.pensionEnCours(seule("agirc_arrco"), 1000, 600, 2035), 920);
  proche(plusTard.pensionEnCours(seule("agirc_arrco"), 1000, 600, 2039),
    600 * indice(2035, 2039), "2039");
  assert.equal(plusTard.pensionEnCours(seule("ircantec"), 1000, 600, 2060), 600);
});

test("la baisse est entière à la cinquième année de la dernière caisse à commencer la sienne", () => {
  const fin = (...regimes) => servie.finDeLaBaisse(new Map(regimes.map((code) => [code, 500])));
  assert.equal(fin("regime_general"), 2030);
  assert.equal(fin("regime_general", "ircantec"), 2030);
  assert.equal(fin("cnbf_complementaire"), 2030);
  assert.equal(fin("regime_general", "agirc_arrco"), 2034);
  assert.equal(fin(), 2030, "une pension dont aucun régime n'est connu");
  // Tous régimes réunis, ce que les pages lisent sans simulateur : l'Agirc-Arrco
  // finit la dernière.
  const transition = paquet.transition_des_pensions_en_cours;
  assert.equal(finDeToutesLesBaisses(transition, 2026), 2034);
  assert.equal(finDeToutesLesBaisses(transition, 2035), 2039);
});

// Né en 1950, parti à soixante ans en 2010 : seize ans avant la bascule.
const retraite = simulateur.simuler(simulateur.carriereSimple({
  sexe: "H", annee_naissance: 1950, affiliation: "salarie_prive_non_cadre",
  age_debut: 20, age_liquidation: 60, niveau_salaire: 1.0,
}));

test("la pension d'un retraité reste celle du droit jusqu'à la bascule, puis va par cinquièmes à celle du compte", () => {
  const flux = fluxDesSystemes(simulateur, retraite);
  const proposition = flux.notionnel_liberal.niveaux;
  const actuel = flux.actuel.niveaux;
  for (const annee of [2010, 2015, 2025]) {
    assert.equal(proposition.get(annee), actuel.get(annee), String(annee));
  }
  // La cible : la pension que le compte aurait servie en 2026.
  const { macro, indexation } = simulateur;
  let nominal = 1.0;
  for (let annee = 2011; annee <= 2026; annee += 1) nominal *= 1.0 + indexation.taux(annee).taux;
  const cible = retraite.notionnel_liberal.garantie_vieillesse.pension_contributive * nominal;
  // Ce que chaque régime lui sert en 2026.
  const { regimes } = faireVivre(simulateur, retraite.carriere, retraite.actuel, 2026);
  const sert = (code) => regimes.filter((r) => r.regime === code)
    .reduce((somme, r) => somme + r.aujourd_hui, 0.0);
  const general = sert("regime_general");
  const total = regimes.reduce((somme, r) => somme + r.aujourd_hui, 0.0);
  const part = general / total;
  assert.ok(part > 0.5 && part < 1.0, `le régime général en sert ${part}`);
  const aLaBascule = actuel.get(2026);
  assert.ok(cible < aLaBascule, "le compte lui sert moins");
  const attendu = (annee) => {
    const fait = Math.min(1.0, (annee - 2025) / 5);
    const faitAilleurs = Math.min(1.0, Math.max(0.0, (annee - 2029) / 5));
    return macro.coefficientPrix(2026, annee) * (
      part * indice(2026, annee) * ((1 - fait) * aLaBascule + fait * cible)
      + (1 - part) * indice(Math.min(2030, annee), annee)
        * ((1 - faitAilleurs) * aLaBascule + faitAilleurs * cible));
  };
  for (const annee of [2026, 2027, 2029, 2030, 2034, 2045]) {
    proche(proposition.get(annee), attendu(annee), String(annee));
  }
});

test("la pension d'aujourd'hui, sous la proposition, est la cible : celle que le retraité touche la baisse faite", () => {
  const { aujourd_hui: aujourdhui } = retraite;
  let nominal = 1.0;
  for (let annee = 2011; annee <= 2026; annee += 1) {
    nominal *= 1.0 + simulateur.indexation.taux(annee).taux;
  }
  proche(aujourdhui.notionnels.notionnel_liberal - aujourdhui.garantie_vieillesse,
    retraite.notionnel_liberal.garantie_vieillesse.pension_contributive * nominal, "2026");
});

test("qui part à compter de la bascule a la pension du compte dès le premier jour", () => {
  const futur = simulateur.simuler(simulateur.carriereSimple({
    sexe: "H", annee_naissance: 1964, affiliation: "salarie_prive_non_cadre",
    age_debut: 20, age_liquidation: 65, niveau_salaire: 1.0,
  }));
  const proposition = fluxDesSystemes(simulateur, futur).notionnel_liberal.niveaux;
  const rente = futur.notionnel_liberal.rente_capitalisation_obligatoire;
  const depart = futur.notionnel_liberal.garantie_vieillesse.pension_contributive;
  for (const annee of [2029, 2030, 2045]) {
    proche(proposition.get(annee) - rente, depart * indice(2029, annee)
      * simulateur.macro.coefficientPrix(2029, annee), String(annee));
  }
});
