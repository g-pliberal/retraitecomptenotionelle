/**
 * Le fonds des mauvaises années : 1 % de chaque pension, que la proposition du
 * parti (le scénario 6) met de côté, et elle seule.
 *
 * Les valeurs attendues sont posées à la main depuis les décisions du
 * propriétaire (`docs/feuille_de_route_programme.md`), jamais lues au moteur :
 *
 * - 147 : « il y a une contribution sur 1% de la pension qui sert à alimenter un
 *   fond en cas de baisse. On utilise seulement l'argent de ce fond […]. Si cela
 *   baisse plus que le montant du fond, cela signifie que c'est une baisse
 *   structurelle » ;
 * - 138 : « Toutes les pensions », celles d'aujourd'hui et celles à venir ;
 * - 73 : retenue dès la bascule, et placée au taux de la masse salariale.
 *
 * Le fonds ne protège que les pensions que l'indice du compte revalorise : une
 * caisse restée à part garde sa règle, et n'y verse rien avant d'entrer.
 *
 *     node --test tests/js/fonds-des-mauvaises-annees.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { fluxDesSystemes } from "../../moteur/js/cycle-de-vie.js";
import {
  baisseCouverte, menerLeFonds, RevalorisationServie,
} from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8"));

const servieDe = (sur) => new RevalorisationServie(
  sur, sur.parametres.annee_debut_repartition, 2075);
const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });
const servie = servieDe(simulateur);

const proche = (lu, attendu, message, rel = 1e-9) => assert.ok(
  Math.abs(lu - attendu) <= Math.max(1e-9, rel * Math.abs(attendu)),
  `${message} : ${lu} au lieu de ${attendu}`);
const hausses = (depuis, ...taux) => new Map(taux.map((t, rang) => [depuis + 1 + rang, t]));
const seule = (regime) => new Map([[regime, 1000]]);

test("tant que l'indice monte, rien ne sort : le fonds gagne 1 % d'une année de pensions par an", () => {
  // Placé comme la masse salariale, qui mène aussi les pensions : ce qu'il a
  // déjà garde sa valeur en années de pensions.
  const annees = menerLeFonds(0.01, hausses(2026, 0.03, 0.0, 0.05, 0.02));
  assert.deepEqual([...annees.keys()], [2027, 2028, 2029, 2030]);
  proche(annees.get(2027).contenu, 0.02, "2027");
  proche(annees.get(2030).contenu, 0.05, "2030");
  for (const { part } of annees.values()) assert.equal(part, 1.0);
});

test("une baisse que le fonds couvre : il la comble en entier, et paie l'écart à la règle", () => {
  // Trois hausses de 2 %, puis − 4 %, puis + 6 %. En 2030, la règle sert 0,96
  // d'une pension que l'on tient à 1 : il manque 1/0,96 − 1 = 4,1667 % de la
  // règle. Le fonds a 4 % en 2029, reçoit 1 % de la pension tenue, 1,0417 %, et
  // garde 0,875 %. En 2031, la règle repasse au-dessus : plus rien ne sort.
  const annees = menerLeFonds(0.01, hausses(2026, 0.02, 0.02, 0.02, -0.04, 0.06));
  proche(annees.get(2029).contenu, 0.04, "2029");
  assert.equal(annees.get(2030).part, 1.0);
  proche(annees.get(2030).contenu, 0.04 + 0.01 / 0.96 - (1 / 0.96 - 1), "2030");
  proche(annees.get(2030).contenu, 0.00875, "2030, posé à la main");
  proche(annees.get(2031).contenu, 0.01875, "2031");
});

test("au-delà du fonds, la pension baisse : il ne paie que ce qu'il a", () => {
  // − 4 % dès 2027. Il manque 4,1667 % de la règle ; le fonds a 1 % et reçoit
  // 1 % de ce qui est servi : il en paie 2,0202 %, soit 0,02/0,99, et se vide. La
  // pension passe de 1 à 0,96 × 1,020202 = 0,979394 : − 2,06 %, et non − 4 %.
  const annees = menerLeFonds(0.01, hausses(2026, -0.04, -0.01, 0.03));
  const { part, paye, contenu } = annees.get(2027);
  proche(paye, 0.02 / 0.99, "ce qu'il paie");
  proche(part * (1 / 0.96 - 1), paye, "en part de l'écart");
  proche(contenu, 0.0, "vide");
  // L'année d'après, la règle recule encore : il n'a plus que ce qu'il reçoit.
  proche(annees.get(2028).paye, 0.01 / 0.99, "2028");
  proche(annees.get(2028).contenu, 0.0, "2028, vide");
  // Puis elle monte : la baisse est acquise, et le fonds se reconstitue.
  assert.equal(annees.get(2029).paye, 0.0);
  proche(annees.get(2029).contenu, 0.01, "2029");
});

test("la plus forte baisse d'une année qu'il comble en entier", () => {
  // Quatre contributions, 4 % d'une année de pensions, et 1 % de plus l'année de
  // la baisse. Une baisse de x lui coûte x, et réduit d'autant ce qu'il a : il
  // tient tant que x ≤ 0,04 × (1 − x) + 0,01, soit 0,05/1,04 = 4,81 %.
  const limite = 0.05 / 1.04;
  proche(baisseCouverte(0.01, 0.04), limite, "quatre contributions");
  const pile = menerLeFonds(0.01, hausses(2026, 0.0, 0.0, 0.0, -limite)).get(2030);
  proche(pile.part, 1.0, "comblée en entier");
  proche(pile.contenu, 0.0, "et il est vide");
  assert.ok(menerLeFonds(0.01, hausses(2026, 0.0, 0.0, 0.0, -limite - 0.001)).get(2030).part < 0.99);
});

test("sur les hypothèses du site, la masse salariale ne recule jamais après 2026 : la règle seule sert les pensions", () => {
  for (const depuis of [2015, 2026, 2031]) {
    for (let annee = depuis; annee <= 2075; annee += 1) {
      assert.equal(servie.coefficientSoutenu(depuis, annee), servie.coefficient(depuis, annee),
        `${depuis} → ${annee}`);
    }
  }
});

test("la seule baisse depuis 1946, en 2020, aurait été comblée par une réforme ouverte cinq ans plus tôt", () => {
  const sous = (bascule) => servieDe(
    new Simulateur(paquet, { ...PARAMETRES_DEFAUT, annee_bascule: bascule }));
  const { macro, indexation } = simulateur;
  const baisse = indexation.taux(2020).taux;
  assert.ok(baisse < -0.03 && baisse > -0.05, `2020 : ${baisse}`);
  // En euros courants, d'une pension prise en 2016 : ce qu'elle vaut d'une année à l'autre.
  const hausse = (servies, annee) => servies.coefficientSoutenu(2016, annee)
    / servies.coefficientSoutenu(2016, annee - 1) * macro.coefficientPrix(annee - 1, annee) - 1;
  const cinqAns = sous(2015);
  proche(1 + hausse(cinqAns, 2020), 1.0, "2020, tenue");
  proche(1 + hausse(cinqAns, 2021), (1 + baisse) * (1 + indexation.taux(2021).taux), "2021, la règle");
  // Ouverte en 2019, le fonds n'a qu'un an de contributions : la pension baisse, de moitié.
  const unAn = sous(2019);
  const lue = hausse(unAn, 2020);
  proche(lue, (1 + baisse) * (1 + 0.02 / 0.99) - 1, "2020, à demi");
  assert.ok(lue < 0 && lue > baisse);
  // Prise après la baisse, la pension suit la règle : elle n'a rien perdu.
  proche(unAn.coefficientSoutenu(2020, 2021), unAn.coefficient(2020, 2021), "prise en 2020");
});

test("chaque caisse n'y verse qu'une fois entrée au compte", () => {
  const sert = (regime, annee, entiere = false) => servie.pensionEnCours(
    seule(regime), 1000, 600, annee, { entiere, fonds: 0.01 });
  // Au régime général, dès la bascule : 920 € en 2026, dont 9,20 € au fonds.
  proche(sert("regime_general", 2026), 910.8, "2026");
  proche(sert("regime_general", 2030), 0.99 * servie.pensionEnCours(
    seule("regime_general"), 1000, 600, 2030), "2030");
  // L'Agirc-Arrco, à son entrée, en 2030.
  assert.equal(sert("agirc_arrco", 2029), 1000);
  proche(sert("agirc_arrco", 2030), 0.99 * 920, "Agirc-Arrco 2030");
  // Restée à part, jamais.
  assert.equal(sert("ircantec", 2060), 600);
  // La cible, baisse faite : l'Agirc-Arrco y est entrée, l'Ircantec non.
  proche(sert("agirc_arrco", 2026, true), 594, "cible");
  assert.equal(sert("ircantec", 2026, true), 600);
});

const salarie = (naissance, depart, niveau = 1.0) => simulateur.simuler(simulateur.carriereSimple({
  sexe: "H", annee_naissance: naissance, affiliation: "salarie_prive_non_cadre",
  age_debut: 20, age_liquidation: depart, niveau_salaire: niveau,
}));

test("une pension prise après la bascule verse 1 % dès le premier jour, et les autres systèmes n'en savent rien", () => {
  const futur = salarie(1964, 65);
  const proposition = futur.notionnel_liberal;
  const duCompte = proposition.capital_notionnel / proposition.conversion.diviseur;
  proche(proposition.contribution_fonds, 0.01 * duCompte, "la contribution");
  proche(proposition.garantie_vieillesse.pension_contributive, 0.99 * duCompte, "la pension");
  proche(proposition.pension_annuelle, 0.99 * duCompte, "ce que l'assuré touche");
  proche(proposition.pension_totale,
    0.99 * duCompte + proposition.rente_capitalisation_obligatoire, "avec la rente, intacte");
  for (const cle of ["notionnel_retroactif", "notionnel_prospectif",
    "notionnel_retroactif_employeur", "notionnel_prospectif_employeur"]) {
    assert.equal(futur[cle].contribution_fonds, 0.0, cle);
  }
  // Chaque année servie est ce que le fonds en laisse.
  const { niveaux } = fluxDesSystemes(simulateur, futur).notionnel_liberal;
  proche(niveaux.get(2029), proposition.pension_totale, "2029");
});

test("la garantie regarde la pension que le fonds laisse : son plancher reste entier", () => {
  // Une carrière de cinq ans au quart du salaire moyen : une pension sous la
  // moitié du plancher, que la garantie retire en entier.
  const petite = simulateur.simuler(simulateur.carriereSimple({
    sexe: "H", annee_naissance: 1964, affiliation: "salarie_prive_non_cadre",
    age_debut: 60, age_liquidation: 65, niveau_salaire: 0.25,
  })).notionnel_liberal;
  const { garantie_vieillesse: garantie } = petite;
  assert.ok(petite.contribution_fonds > 0 && garantie.servie_a_la_liquidation);
  assert.ok(garantie.ressources < 0.5 * garantie.plancher_annuel);
  proche(petite.pension_totale, garantie.plancher_annuel, "1 050 € par mois");
});

test("d'un retraité d'avant la bascule, le fonds retient 1 % de ce que la proposition lui sert, et rien avant elle", () => {
  const retraite = salarie(1950, 60);
  assert.equal(retraite.notionnel_liberal.contribution_fonds, 0.0, "parti en 2010, sans fonds");
  // Sa cible, la baisse faite partout : 99 % de ce que le compte lui aurait servi.
  const { aujourd_hui: aujourdhui } = retraite;
  let nominal = 1.0;
  for (let annee = 2011; annee <= 2026; annee += 1) {
    nominal *= 1.0 + simulateur.indexation.taux(annee).taux;
  }
  const compte = retraite.notionnel_liberal.garantie_vieillesse.pension_contributive * nominal;
  proche(aujourdhui.notionnels.notionnel_liberal - aujourdhui.garantie_vieillesse, 0.99 * compte,
    "la cible");
  proche(aujourdhui.contribution_fonds, 0.01 * compte, "ce que le fonds en retient");
  // En 2025, la pension du droit ; en 2034, la dernière caisse a fait sa baisse.
  const flux = fluxDesSystemes(simulateur, retraite);
  const proposition = flux.notionnel_liberal.niveaux;
  assert.equal(proposition.get(2025), flux.actuel.niveaux.get(2025));
  let mene = 0.99 * compte;
  for (let annee = 2027; annee <= 2034; annee += 1) {
    mene *= 1.0 + simulateur.indexation.taux(annee).taux;
  }
  // La part de l'Agirc-Arrco a gardé les prix jusqu'en 2030 : 2034 est un peu sous la cible menée.
  const lu = proposition.get(2034) / mene;
  assert.ok(lu > 0.985 && lu <= 1.0, `2034 : ${lu}`);
});
