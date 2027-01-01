/**
 * La proposition se branche sur le calcul et s'en débranche : il ne la connaît
 * pas par son nom (action 200, étape 1).
 *
 * La règle est du propriétaire, le 31 décembre 2026 : « j'aimerais que tout ce
 * qui est théorique puisse être repris par tout le monde sans forcément être
 * attaché à un parti », et les scénarios, « il ne faut jamais les mélanger ».
 * Aucune valeur n'est donc attendue d'ici : ce que le moteur rend d'une carrière
 * sans la proposition est ce qu'il en rend avec elle, ce qui est à elle ôté, au
 * bit près. Les carrières sont celles des témoins, la première de chaque famille
 * et un statut sur cinquante : chaque champ de la saisie y est rempli.
 *
 *     node --test tests/js/proposition-branchee.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { Contexte, Montants } from "../../moteur/js/contexte.js";
import { fluxDesSystemes } from "../../moteur/js/cycle-de-vie.js";
import { EDITIONS, paquetDeLEdition } from "../../moteur/js/edition.js";
import { Saisie } from "../../moteur/js/saisie.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const lire = (chemin) => JSON.parse(readFileSync(join(RACINE, chemin), "utf8"));
const paquet = lire("moteur/donnees.json");

const DU_PARTI = "notionnel_liberal";
const D_UN_TIERS = "proposition_d_un_tiers";

/** Le paquet sans la proposition, tel que l'édition neutre du site le calcule :
 *  ni son univers, ni le sort qu'elle fait à chaque caisse. */
const sansElle = () => paquetDeLEdition(paquet, EDITIONS.neutre);

/** Le paquet où la même proposition porte un autre nom. */
const renommee = () => ({
  ...paquet,
  univers: paquet.univers.map((u) => (u.id === DU_PARTI ? { ...u, id: D_UN_TIERS } : u)),
});

const carrieres = (() => {
  const familles = new Map();
  for (const [nom, { requete }] of Object.entries(lire("tests/temoins/simulations.json"))) {
    const famille = nom.split("_")[0];
    if (!familles.has(famille)) familles.set(famille, []);
    familles.get(famille).push([nom, Saisie.depuisRequete(requete, false, paquet.presomptions)]);
  }
  return [...familles.values()].flatMap((cas) => cas.filter((_, rang) => rang % 50 === 0));
})();

const avec = new Contexte(paquet, PARAMETRES_DEFAUT);
const completes = carrieres.map(([nom, saisie]) => [nom, saisie, avec.simuler(saisie)]);

/** Ce que la sortie dit de la proposition, ôté ; ce qui reste est à tous. */
function sortieSansElle({ liquidation_liberal: _sonDepart, aujourd_hui: servie, ...sortie }) {
  const { [DU_PARTI]: _sonResultat, ...scenarios } = sortie.scenarios;
  if (servie === null) return { ...sortie, scenarios, aujourd_hui: null };
  const { [DU_PARTI]: _saPension, ...notionnels } = servie.notionnels;
  const { [DU_PARTI]: _sonIndice, ...coefficients } = servie.coefficients_notionnels;
  const { annee, actuel } = servie;
  return { ...sortie, scenarios,
    aujourd_hui: { annee, actuel, notionnels, coefficients_notionnels: coefficients } };
}

test("l'édition neutre ôte du paquet la proposition, et rien d'autre ; celle du parti, rien", () => {
  const reste = sansElle();
  assert.ok(paquet.univers.some(({ id }) => id === DU_PARTI));
  assert.deepEqual(Object.keys(paquet).filter((cle) => !(cle in reste)),
    ["transition_des_pensions_en_cours"]);
  assert.deepEqual(reste.univers, paquet.univers.filter(({ id }) => id !== DU_PARTI));
  assert.equal(paquetDeLEdition(paquet, EDITIONS.parti), paquet);
});

test("sans la proposition, le moteur rend les mêmes scénarios 1 à 5, et rien d'elle", () => {
  const sans = new Contexte(sansElle(), PARAMETRES_DEFAUT);
  let servies = 0;
  let reportees = 0;
  for (const [nom, saisie, complete] of completes) {
    const attendue = sortieSansElle(complete.dictionnaire());
    assert.deepEqual(sans.simuler(saisie).dictionnaire(), attendue, nom);
    if (attendue.aujourd_hui !== null) servies += 1;
    if (complete.departReporte) reportees += 1;
  }
  // Les deux endroits où la proposition touche la carrière des autres : une
  // pension déjà servie, et un départ qu'elle reporte à son âge légal.
  assert.ok(servies >= 10 && reportees >= 10, `${servies} servies, ${reportees} reportées`);
});

test("sans la proposition, la fiche de paie s'arrête au droit en vigueur, qui ne bouge pas", () => {
  const sans = new Contexte(sansElle(), PARAMETRES_DEFAUT);
  const duDroit = ({ annees }) => annees.map(
    ({ annee, droitEnVigueur, indemniteCsg, coefficientEurosConstants, smic }) => (
      { annee, droitEnVigueur, indemniteCsg, coefficientEurosConstants, smic }));
  const netDuSalaire = (contexte, saisie, comparaison) => Montants.depuis(
    saisie, contexte.simulateur(saisie.parametres(contexte.base)), comparaison);
  let fiches = 0;
  for (const [nom, saisie, complete] of completes) {
    const seule = sans.simuler(saisie);
    const { remuneration } = seule;
    assert.equal(remuneration === null, complete.remuneration === null, nom);
    const montants = netDuSalaire(sans, saisie, seule);
    assert.equal(montants.rapportNetBrutProposition, 0, nom);
    assert.equal(montants.rapportNetBrutSalaire,
      netDuSalaire(avec, saisie, complete).rapportNetBrutSalaire, nom);
    if (remuneration === null) continue;
    assert.deepEqual(duDroit(remuneration), duDroit(complete.remuneration), nom);
    assert.ok(remuneration.annees.every(({ proposition }) => proposition === null), nom);
    // Ni la fiche de la réforme finie, ni l'année où l'assuré y entre.
    assert.equal(remuneration.cible, null, nom);
    assert.equal(remuneration.entree, null, nom);
    fiches += 1;
  }
  assert.ok(fiches >= 10, `${fiches} fiches de paie`);
});

/** Deux carrières, l'une partie en 2010, l'autre que la proposition reporte. */
const SUIVIES = [[1950, 60], [1985, 62]];

const suivre = (donnees, [naissance, depart]) => {
  const simulateur = new Simulateur(donnees, { ...PARAMETRES_DEFAUT });
  return fluxDesSystemes(simulateur, simulateur.simuler(simulateur.carriereSimple({
    sexe: "H", annee_naissance: naissance, affiliation: "salarie_prive_non_cadre",
    age_debut: 22, age_liquidation: depart, niveau_salaire: 1.0,
  })), { impot: "prix" });
};

test("sans la proposition, ce que chaque système verse et sert toute une vie ne bouge pas", () => {
  for (const cas of SUIVIES) {
    const { [DU_PARTI]: _sesFlux, ...attendus } = suivre(paquet, cas);
    const lus = suivre(sansElle(), cas);
    // Les flux s'arrêtent à la dernière année qu'un système peut servir : la
    // même, que la proposition reporte un départ ou non.
    assert.deepEqual(lus, attendus, `né en ${cas[0]}`);
  }
});

test("une proposition se branche sous le nom qu'on lui donne, et rend les mêmes montants", () => {
  const autre = new Contexte(renommee(), PARAMETRES_DEFAUT);
  const nommer = (objet) => Object.fromEntries(Object.entries(objet)
    .map(([cle, valeur]) => [cle === DU_PARTI ? D_UN_TIERS : cle, valeur]));
  for (const [nom, saisie, complete] of completes.filter((_, rang) => rang % 3 === 0)) {
    const attendue = complete.dictionnaire();
    attendue.scenarios = nommer(attendue.scenarios);
    if (attendue.aujourd_hui !== null) {
      for (const champ of ["notionnels", "coefficients_notionnels"]) {
        attendue.aujourd_hui[champ] = nommer(attendue.aujourd_hui[champ]);
      }
    }
    assert.deepEqual(autre.simuler(saisie).dictionnaire(), attendue, nom);
  }
  for (const cas of SUIVIES) {
    const attendus = nommer(suivre(paquet, cas));
    attendus[D_UN_TIERS].scenario = D_UN_TIERS;
    assert.deepEqual(suivre(renommee(), cas), attendus, `né en ${cas[0]}`);
  }
});

test("le moteur n'en branche qu'une, reconnue à chaque pièce que la fabrique ajoute au compte", () => {
  const univers = (id) => paquet.univers.find((u) => u.id === id);
  // Ni la bascule ni le régime unique n'en font une : l'étude des barèmes
  // (`proposition/scripts/solde_fusion.py`) pose les deux sur les scénarios théoriques.
  const pieces = Object.entries(univers(DU_PARTI).calcul)
    .filter(([nom, valeur]) => typeof valeur === "boolean" && !["prospectif", "fusion"].includes(nom));
  assert.ok(pieces.length >= 5);
  for (const [piece] of pieces) {
    const pur = univers("notionnel_retroactif_employeur");
    const seconde = { ...pur, id: D_UN_TIERS, calcul: { ...pur.calcul, [piece]: true } };
    assert.throws(
      () => new Simulateur({ ...paquet, univers: [...paquet.univers, seconde] }, PARAMETRES_DEFAUT),
      /notionnel_liberal, proposition_d_un_tiers : .*une seule proposition/, piece);
  }
});
