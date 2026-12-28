/**
 * Le moteur JavaScript contre ses cas-témoins.
 *
 * Le JavaScript de ``moteur/js/`` fait foi depuis le 31 octobre 2026 (note de
 * décision 0005) : une règle s'y écrit d'abord, contre ses sources, et son
 * jumeau Python la suit tant qu'il en a un. Les témoins de simulations, que
 * ``scripts/construire_temoins.py`` fait calculer au portage, figent ce qu'il
 * calcule, et le moteur Python doit les refaire (``tests/test_pont.py``) : ce
 * fichier vérifie que le JavaScript qui fait tourner le site en retrouve les
 * chiffres — et le HTML —, au bit près. Toute divergence, sur n'importe quelle
 * valeur de l'un des cas, fait échouer le test.
 *
 *     node --test tests/js/*.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

import { Saisie } from "../../moteur/js/saisie.js";
import { Contexte } from "../../moteur/js/contexte.js";
import { rendre } from "../../moteur/js/pages.js";
import { Affiliations, Reversions } from "../../moteur/js/regimes.js";
import {
  complementMinimum, majorationOuverte, plancherDuRegime, selonLaRegle,
} from "../../moteur/js/droit/completer.js";
import { appels } from "../../moteur/js/droit/liquidation.js";
import {
  abattreAuDelaDuPlafond, moyenneSelonLaRegle, plafondDuSalaireDeReference, salaireDeReference,
} from "../../moteur/js/droit/liquider.js";
import * as ouvrir from "../../moteur/js/droit/ouvrir.js";
import * as limiteAge from "../../moteur/js/droit/limite_age.js";
import * as leCumul from "../../moteur/js/droit/cumul.js";
import { DateMois } from "../../moteur/js/calendrier.js";
import { dateDEffet } from "../../moteur/js/droit/commun.js";
import { acquerir } from "../../moteur/js/droit/acquerir.js";
import { compter } from "../../moteur/js/droit/compter.js";
import { coordonner } from "../../moteur/js/droit/coordonner.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { MinimumVieillesse } from "../../moteur/js/regimes.js";
import {
  avantLAspa, COUPLE, DEUX_ALLOCATAIRES, PERSONNE_SEULE,
} from "../../moteur/js/droit/foyer.js";
import {
  AnneeCarriere, Carriere, limiterChomageNonIndemnise, salaireMoyenAnnuel,
} from "../../moteur/js/carriere.js";
import { ABATTEMENTS_MICRO } from "../../moteur/js/saisie.js";
import * as gabarit from "../../moteur/js/gabarit.js";
import { formatFixe } from "../../moteur/js/format.js";
import { Fiabilite, SerieAnnuelle } from "../../moteur/js/serie.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { DonneesMortalite } from "../../moteur/js/mortalite.js";
import { reversion } from "../../moteur/js/droit/reversion.js";
import { fait as faitDeLaChronologie } from "../../moteur/js/chronologie.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");

const lire = (chemin) => JSON.parse(readFileSync(join(RACINE, chemin), "utf8"));

const paquet = lire("moteur/donnees.json");
const temoinsSimulations = lire("tests/temoins/simulations.json");

/**
 * Au bit près, sur la plateforme où GitHub fabrique les témoins. Le portage
 * les calcule lui-même (`pont.simulations`, action 161, étape 6), et ses
 * exponentielles comme la libm de Linux (`moteur/js/libm.js`) : un écart d'un
 * seul ulp dit que le moteur a changé sans que ses témoins soient refaits
 * (`python scripts/construire_temoins.py`). Que le moteur Python, qui le suit
 * (note de décision 0005), les refasse au bit près, `tests/test_pont.py` le
 * vérifie.
 * Ailleurs, la tolérance d'avant reste, 1e-9, six ordres de grandeur au-dessus
 * de ce que déplace une autre libm (`_fichier_a_jour`, `tests/test_web.py`).
 */
const AU_BIT_PRES = process.platform === "linux" && process.arch === "x64";
const TOLERANCE = AU_BIT_PRES ? 0 : 1e-9;

function comparer(obtenu, attendu, chemin, ecarts) {
  if (attendu === null) {
    // Le témoin écrit ``null`` là où le moteur rend NaN — écart non défini.
    if (!(obtenu === null || Number.isNaN(obtenu))) {
      ecarts.push(`${chemin} : attendu null, obtenu ${obtenu}`);
    }
    return;
  }
  if (typeof attendu === "number") {
    if (typeof obtenu !== "number") {
      ecarts.push(`${chemin} : attendu un nombre, obtenu ${typeof obtenu}`);
      return;
    }
    const ecart = Math.abs(obtenu - attendu);
    const relatif = attendu === 0 ? ecart : ecart / Math.abs(attendu);
    // Écrit à l'envers pour qu'un NaN, que toute comparaison dit faux, ne
    // passe pas pour un nombre retrouvé.
    if (!(relatif <= TOLERANCE)) {
      ecarts.push(`${chemin} : témoin=${attendu} js=${obtenu} (écart ${relatif.toExponential(2)})`);
    }
    return;
  }
  if (Array.isArray(attendu)) {
    if (!Array.isArray(obtenu) || obtenu.length !== attendu.length) {
      ecarts.push(`${chemin} : tableau de ${attendu.length} attendu, obtenu ${
        Array.isArray(obtenu) ? obtenu.length : typeof obtenu}`);
      return;
    }
    attendu.forEach((valeur, i) => comparer(obtenu[i], valeur, `${chemin}[${i}]`, ecarts));
    return;
  }
  if (attendu !== null && typeof attendu === "object") {
    const clesAttendues = Object.keys(attendu).sort();
    const clesObtenues = Object.keys(obtenu ?? {}).sort();
    assert.deepEqual(clesObtenues, clesAttendues, `clés différentes en ${chemin}`);
    for (const cle of clesAttendues) {
      comparer(obtenu[cle], attendu[cle], `${chemin}.${cle}`, ecarts);
    }
    return;
  }
  if (obtenu !== attendu) {
    ecarts.push(`${chemin} : témoin=${JSON.stringify(attendu)} js=${JSON.stringify(obtenu)}`);
  }
}

test("les simulations retrouvent les chiffres de leurs témoins", () => {
  const contexte = new Contexte(paquet);
  const ecarts = [];
  let cas = 0;
  for (const [nom, temoin] of Object.entries(temoinsSimulations)) {
    const saisie = Saisie.depuisRequete(temoin.requete, false, paquet.presomptions);
    const avant = appels();
    const obtenu = contexte.simuler(saisie).dictionnaire();
    // Le témoin déclare ses appels de `liquider`, liquidations d'essai
    // comprises (docs/architecture.md, § 7.8) : le portage fait les mêmes.
    if (appels() - avant !== temoin.appels_liquider) {
      ecarts.push(`${nom} : ${appels() - avant} appels de liquider, `
        + `le témoin en déclare ${temoin.appels_liquider}`);
    }
    comparer(obtenu, temoin.resultat, nom, ecarts);
    cas += 1;
  }
  assert.ok(cas > 50, `${cas} cas seulement : les témoins sont-ils à jour ?`);
  assert.deepEqual(ecarts, [], `${ecarts.length} écart(s) sur ${cas} cas`);
});

test("une faute de programme n'est pas présentée comme une faute de saisie", () => {
  // Le portage attrapait toute exception et affichait « Saisie refusée » : un
  // bug du moteur JavaScript accusait donc le lecteur. Ce test l'a vérifié
  // après coup sur un vrai bug — « serie.valeurs is not iterable » s'affichait
  // ainsi. Une saisie réellement invalide doit toujours donner sa phrase ; une
  // faute de programme doit remonter jusqu'à la page, qui dit « Le calcul a
  // échoué » sans mettre la faute sur personne.
  const contexte = new Contexte(paquet);
  const [, refus] = rendre(contexte, "/simuler", { liquidation: "12" });
  assert.match(refus, /Saisie refusée/, "une saisie invalide garde sa phrase");

  const prototype = Object.getPrototypeOf(contexte);
  const vrai = prototype.simuler;
  prototype.simuler = () => { throw new TypeError("bug interne simulé"); };
  try {
    assert.throws(
      () => rendre(contexte, "/simuler", { naissance: "1975", liquidation: "64" }),
      TypeError,
      "une faute de programme doit remonter, non être déguisée en refus",
    );
  } finally {
    prototype.simuler = vrai;
  }
});

// Les pages ne se rejouent pas toutes ici : leurs témoins sont rendus par ce
// même portage, sur ce même paquet (`scripts/construire_temoins.py`), et
// `test_les_temoins_du_portage_sont_a_jour` les rend de nouveau et les compare,
// titre et corps. Les rejouer ici refaisait cette comparaison, vingt secondes
// de plus (feuille de route, action 135, 10 octobre 2026).

test("un paquet d'avant les écarts médians ne fait pas tomber l'accueil", () => {
  // Un bilan écrit avant les écarts médians : l'accueil se tait sur le chiffre.
  // Le site lit son paquet en `force-cache` : un lecteur revenu après le
  // 23 septembre 2026 peut recevoir le nouveau code et l'ancien paquet, dont le
  // bilan ne porte pas les écarts médians. L'accueil ne doit pas en tomber ; il
  // retrouve la réponse d'avant, sans chiffre, et le tableau sa ligne d'avant.
  // Le Python l'exigeait aussi de son rendu, jusqu'à la phase 8 qui l'a retiré.
  const bilan = { ...paquet.bilan_equilibre };
  delete bilan.ecarts_medians;
  const [, corps] = rendre(new Contexte({ ...paquet, bilan_equilibre: bilan }), "/", {});
  const texte = corps.replace(/[ \n]+/g, " ");
  assert.ok(texte.includes("<strong>Le plus souvent, elle sera plus basse que ce "
    + "que le système actuel promet.</strong> Votre retraite vaudra"));
  assert.ok(!texte.includes("baisse médiane"));
  assert.ok(!texte.includes("Votre retraite</th>"));
  assert.ok(texte.includes("c'est une avance, reprise sur la succession. Pour votre cas"));
});

test("Pourquoi changer et Partager lisent le bilan figé, sans rien calculer", () => {
  // Elles ne prennent aucun réglage, et refaisaient le coût entier — cinq
  // secondes chez le lecteur — pour en lire quelques chiffres, plus trois
  // carrières d'exemple. Le paquet les porte depuis le 7 octobre 2026 : qu'une
  // de ces pages se remette à calculer, et ce test le dit.
  const contexte = new Contexte(paquet);
  contexte.cout = () => { throw new Error("la page a recalculé le coût agrégé"); };
  contexte.simuler = () => { throw new Error("la page a simulé une carrière"); };
  for (const chemin of ["/risque", "/partager"]) {
    assert.doesNotThrow(() => rendre(contexte, chemin, {}), chemin);
  }
});

test("Carrières types lit la grille figée, sans rien calculer", () => {
  // Elle simulait les quatre-vingt-onze cases de sa grille chez le lecteur —
  // cinq secondes —, et cherchait l'âge de départ de chacune. Le paquet les
  // porte depuis le 11 octobre 2026 (`agregats`) : la page ne doit plus même
  // construire un simulateur.
  const contexte = new Contexte(paquet);
  contexte.simulateur = () => { throw new Error("la page a construit un simulateur"); };
  contexte.cout = () => { throw new Error("la page a recalculé le coût agrégé"); };
  contexte.simuler = () => { throw new Error("la page a simulé une carrière"); };
  assert.doesNotThrow(() => rendre(contexte, "/cas-types", {}));
});

test("Coût et Droits non cotisés lisent leurs agrégats figés, sans rien simuler", () => {
  // Elles calculaient le coût agrégé et celui des avantages chez le lecteur —
  // huit et trois secondes —, et Droits non cotisés simulait quatre carrières
  // pour dire ce que le classement ajoute. Le paquet les porte depuis le
  // 11 octobre 2026, et le portage du coût est parti. Le simulateur, elles le
  // lisent encore pour des données : le catalogue des régimes, les effectifs,
  // la mortalité de la garantie.
  const contexte = new Contexte(paquet);
  contexte.simulateur().simuler = () => { throw new Error("la page a simulé une carrière"); };
  contexte.simuler = () => { throw new Error("la page a simulé une carrière"); };
  for (const chemin of ["/avantages", "/cout"]) {
    assert.doesNotThrow(() => rendre(contexte, chemin, {}), chemin);
  }
});

/**
 * La liquidation unique des régimes alignés, portée dans le moteur du site.
 *
 * Les témoins figés ne la couvrent pas : ils balaient un statut à la fois, et
 * la Lura ne se voit que sur un polypensionné. Le tirage au hasard de
 * `test_le_portage_javascript_concorde…` ne la couvre pas davantage, pour la
 * même raison. Sans cet essai, le portage pourrait couper en deux une carrière
 * que le Python liquide d'un coup, et rien ne le dirait.
 */
test("les régimes alignés se liquident ensemble depuis juillet 2017", () => {
  const contexte = new Contexte(paquet);
  const simulateur = contexte.simulateur();
  const base = (naissance, moisNaissance, age) => {
    const carriere = simulateur.carriereParcours({
      annee_naissance: naissance,
      mois_naissance: moisNaissance,
      sexe: "H",
      age_liquidation: age,
      metiers: [
        { affiliation: "salarie_prive_non_cadre", age_debut: 22, niveau_salaire: 1 },
        { affiliation: "salarie_agricole", age_debut: 42, niveau_salaire: 1 },
      ],
    });
    return simulateur.scenarioActuel.calculer(carriere).pensions_par_regime
      .filter((p) => p.type_calcul !== "points" && p.montant > 0);
  };

  // Né en 1960, parti à 64 ans : une seule retraite de base, celle de la
  // caisse qui a le dossier, sur la carrière entière.
  const unique = base(1960, 1, 64);
  assert.equal(unique.length, 1);
  assert.match(unique[0].detail, /2 caisses liquidées ensemble/);
  assert.match(unique[0].detail, /167\/167/);

  // Né en 1950 : la loi ne le vise pas. Et la borne du 1er juillet 2017 est
  // opposée au mois près, comme en Python.
  assert.equal(base(1950, 1, 62).length, 2);
  assert.equal(base(1955, 1, 62).length, 2);
  assert.equal(base(1955, 9, 62).length, 1);
});

/**
 * Les âges des marins, portés dans le moteur du site : ancienneté à cinquante
 * ans pour vingt-cinq ans de services (R. 2), proportionnelle à cinquante-cinq,
 * spéciale à soixante sans autre pension (R. 5) ou avec l'autre pension de
 * base, levée du plafond de vingt-cinq annuités à cinquante-deux ans et demi
 * (R. 13 b), bonification dès deux enfants (R. 14). Aucun témoin figé ne tient
 * le polypensionné : cet essai le fait.
 */
/**
 * La pension militaire s'ouvre le mois qui suit ses services, comme en Python
 * (`test_la_pension_militaire_s_ouvre_le_mois_qui_suit_ses_services`,
 * `tests/test_simulateur.py`) : né le 1er janvier 1972 et engagé à dix-huit
 * ans, un sous-officier réunit ses quinze ans à la fin de décembre 2004, et sa
 * pension est due au 1er janvier 2005 (L. 24, II, 2° ; L. 90, I), à 33 ans.
 */
test("la pension militaire s'ouvre le mois qui suit ses services", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const scenario = simulateur.scenarioActuel;
  const proche = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} ≠ ${b}`);
  const carriere = (age) => simulateur.carriereSimple({
    annee_naissance: 1972, sexe: "H", affiliation: "militaire", age_debut: 18,
    age_liquidation: age, niveau_salaire: 1.1, part_primes: 0.22, jour_naissance: 1,
  });
  const ouverture = (age) => ouvrir.ageOuvertureDroit(scenario, carriere(age));
  proche(ouverture(33), 33);
  proche(ouverture(45), 33);
  assert.ok(ouverture(33 - 1 / 12) > 33);
  // La durée, elle, est celle de 2004, l'année où ses services s'achèvent
  // (loi n° 2003-775, article 66, II), comme en Python.
  assert.equal(scenario.calculer(carriere(45)).trimestres_requis, 152);
});

test("les âges et la bonification des marins sont ceux du Python", () => {
  const contexte = new Contexte(paquet);
  const simulateur = contexte.simulateur();
  const scenario = simulateur.scenarioActuel;
  const parcours = (metiers, age, naissance = 1966, enfants = 0) =>
    simulateur.carriereParcours({
      annee_naissance: naissance, sexe: "H", age_liquidation: age,
      nombre_enfants: enfants, profil_carriere: "plat", metiers,
    });
  const marin = (debut, age, naissance = 1966, enfants = 0) => parcours(
    [{ affiliation: "marin", age_debut: debut, niveau_salaire: 1 }], age, naissance, enfants);

  assert.equal(scenario.calculer(marin(25, 50)).liquidation_ouverte, true);
  assert.equal(scenario.calculer(marin(25.25, 50)).liquidation_ouverte, false);
  assert.equal(ouvrir.ageOuvertureDroit(scenario, marin(30, 50)), 55);
  assert.equal(scenario.calculer(marin(49.75, 59.75)).liquidation_ouverte, false);
  assert.equal(scenario.calculer(marin(50, 60)).liquidation_ouverte, true);

  const poly = parcours([
    { affiliation: "marin", age_debut: 20, niveau_salaire: 1 },
    { affiliation: "salarie_prive_non_cadre", age_debut: 30, niveau_salaire: 1 },
  ], 55);
  assert.ok(ouvrir.ageOuvertureDroit(scenario, poly) > 60);
  assert.equal(scenario.calculer(poly).liquidation_ouverte, false);

  assert.match(scenario.calculer(marin(15.25, 52.5, 1970)).pensions_par_regime[0].detail, /100\/150/);
  assert.match(scenario.calculer(marin(15, 52.5, 1970)).pensions_par_regime[0].detail, /150\/150/);

  const taux = (enfants) => {
    const r = scenario.calculer(marin(25, 60, 1966, enfants));
    const majoration = r.avantages_appliques
      .filter((a) => a.code === "majoration_enfants")
      .reduce((somme, a) => somme + a.montant, 0);
    return majoration / r.pensions_par_regime.reduce((somme, p) => somme + p.montant, 0);
  };
  assert.equal(taux(1), 0);
  assert.ok(Math.abs(taux(2) - 0.05) < 1e-9);
  assert.ok(Math.abs(taux(5) - 0.15) < 1e-9);
});

/**
 * L'abattement des marins (R. 11, 3° ; L. 5552-19 du code des transports) :
 * au-delà de huit fois le traitement de l'indice 100 — celui de l'indice
 * majoré que l'article 7 du décret n° 85-1148 lui fait correspondre à la date
 * d'effet, au point de l'année —, la portion du salaire ne compte que pour
 * moitié. Les valeurs sont celles de `tests/test_marins.py`, posées à la main :
 * 8 × 208 × 59,0734 = 98 298,1376 € en 2026 ; 8 × 156 × 43,0973 en 1990 ;
 * rien avant le 5 novembre 1985, que la série ne lit pas.
 */
test("le salaire des marins ne compte que pour moitié au-delà du plafond de R. 11", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const scenario = simulateur.scenarioActuel;
  const proche = (a, b) => assert.ok(Math.abs(a - b) < 1e-6, `${a} ≠ ${b}`);
  const plafond = (annee, mois, code = "marins") => plafondDuSalaireDeReference(
    scenario, scenario.catalogue.obtenir(code)
      .aLaDate(`${annee}-${String(mois).padStart(2, "0")}-01`), annee, mois);
  proche(plafond(2026, 1), 98298.1376);
  proche(plafond(1990, 1), 53785.4304);
  proche(plafond(2008, 6), 86622.7896);
  proche(plafond(2008, 7), 87493.3704);
  proche(plafond(1985, 12), 46265.28);
  assert.equal(plafond(1985, 10), null);
  assert.equal(plafond(2026, 1, "regime_general"), null);
  proche(abattreAuDelaDuPlafond(100000, 98298.1376, 0.5), 99149.0688);
  assert.equal(abattreAuDelaDuPlafond(76867.05, 98298.1376, 0.5), 76867.05);

  // Le marin de vingtième catégorie parti le 1er juillet 2045 : son forfait
  // passe le plafond, que le point sans décret au-delà de 2027 garde à
  // 98 298,1376 €. Il liquide 98 298,1376 + (121 749,59 − 98 298,1376) / 2.
  const carriere = simulateur.carriereSimple({
    annee_naissance: 1990, sexe: "H", affiliation: "marin", age_debut: 20,
    age_liquidation: 55.5, niveau_salaire: 4.0, profil_carriere: "plat", jour_naissance: 1,
  });
  const forfait = scenario.grilles.forfait(
    "marins", 2045, carriere.ligne(2045).revenuAnnualise,
    (a) => salaireMoyenAnnuel(scenario.macro, a));
  assert.equal(forfait[1], 20);
  const attendu = 98298.1376 + (forfait[0] - 98298.1376) / 2;
  const pension = scenario.calculer(carriere).pensions_par_regime
    .find((p) => p.regime === "marins");
  assert.ok(pension.detail.startsWith(`SR ${formatFixe(attendu, 2, true)} €`), pension.detail);
  assert.ok(pension.detail.includes("compté pour moitié au-delà de 98,298.14 €"), pension.detail);
});

/**
 * La limite d'âge du mineur (action 151, étape 10) : cinquante-cinq ans depuis
 * le décret n° 54-51, et le maintien dans l'intérêt du service, sans borne,
 * présumé jusqu'au départ saisi, qui ne radie jamais ; et les exceptions lues
 * au jour où une version crée la limite, comme pour l'agent de la Banque de
 * France en juillet 2012. Une radiation qui ne force rien ne paraît dans aucun
 * témoin : cet essai rejoue ce que `tests/test_limite_age.py` tient côté
 * Python.
 */
test("la limite d'âge du mineur et le jour où elle naît sont ceux du Python", () => {
  const contexte = new Contexte(paquet);
  const simulateur = contexte.simulateur();
  const scenario = simulateur.scenarioActuel;
  const parcours = (affiliation, naissance, age, enfants = []) => simulateur.carriereParcours({
    annee_naissance: naissance, sexe: "H", age_liquidation: age, jour_naissance: 15,
    nombre_enfants: enfants.length, naissances_enfants: enfants,
    metiers: [{ affiliation, age_debut: 22, niveau_salaire: 1 }],
  });
  const reculs = (radiee) => radiee.reculs.map((recul) => [
    recul.nom, recul.depuis, Math.round(recul.jusqu_a * 1e4) / 1e4, recul.presumee]);

  for (const [naissance, version] of [[1930, "decret_de_1954"], [1950, "article_125_de_1993"]]) {
    const carriere = parcours("mineur", naissance, 60);
    const radiee = limiteAge.radiation(scenario, carriere);
    assert.deepEqual(
      [radiee.fiche, radiee.version, radiee.limite, radiee.age, [...radiee.regimes].sort(),
        radiee.forcee, radiee.date.rang],
      [limiteAge.FICHE_MINES, version, 55, 60, ["arrco_tranche_2", "carcom", "mines"], false,
        carriere.dateLiquidation.rang]);
    assert.deepEqual(reculs(radiee), [[limiteAge.MAINTIEN_DANS_L_INTERET_DU_SERVICE, 55, 60, true]]);
    assert.equal(limiteAge.radier(scenario, carriere), carriere);
  }
  assert.equal(limiteAge.radiation(scenario, parcours("mineur", 1898, 55.5)), null);
  const ancien = limiteAge.radiation(scenario, parcours("mineur", 1898, 58));
  assert.deepEqual([ancien.version, ancien.limite, ancien.forcee, reculs(ancien)],
    ["decret_de_1954", 56, false, [[limiteAge.MAINTIEN_DANS_L_INTERET_DU_SERVICE, 56, 58, true]]]);

  const banque = limiteAge.radiation(scenario, parcours("agent_banque_de_france", 1950, 68,
    ["2000-01-01", "2002-01-01"]));
  assert.deepEqual(
    [banque.version, banque.limite, banque.age, banque.date.annee, banque.date.mois, reculs(banque)],
    ["statut_de_2012", 62.5, 63.5, 2013, 8, [[limiteAge.RECUL_ENFANTS, 62.5, 63.5, false]]]);
});

/**
 * Les sections de santé (action 89, 23 septembre 2026) : minoration par l'âge
 * seul, à deux pentes à la CAVP, par génération à la CARCDSF de 2011 à 2023,
 * taux plein anticipé des mères, majoration pour trois enfants. Les témoins
 * figés n'ont ni mère ni enfant : cet essai rejoue ce que
 * `tests/test_sections_sante.py` tient côté Python.
 */
test("les sections de santé minorent comme leurs règlements", () => {
  const contexte = new Contexte(paquet);
  const simulateur = contexte.simulateur();
  const scenario = simulateur.scenarioActuel;
  const calculer = (affiliation, naissance, age, sexe = "H", enfants = 0, debut = 21) =>
    scenario.calculer(simulateur.carriereParcours({
      annee_naissance: naissance, sexe, age_liquidation: age,
      nombre_enfants: enfants, profil_carriere: "ascendant",
      metiers: [{ affiliation, age_debut: debut, niveau_salaire: 1 }],
    }));
  const coefficient = (resultat, regime) => {
    const detail = resultat.pensions_par_regime.find((p) => p.regime === regime).detail;
    const lu = /coefficient (?:d'anticipation|de majoration) ([0-9.]+)/.exec(detail);
    return lu ? Number(lu[1]) : 1;
  };
  const proche = (a, b) => assert.ok(Math.abs(a - b) < 1e-9, `${a} ≠ ${b}`);

  const dentiste = "chirurgien_dentiste_ou_sage_femme";
  proche(coefficient(calculer(dentiste, 1945, 63.25), "carcdsf_complementaire"), 0.90);
  proche(coefficient(calculer(dentiste, 1955, 64), "carcdsf_complementaire"), 0.82);
  // Le tableau de l'arrêté du 9 juillet 2012 : né en 1953, treize trimestres
  // avant 66 ans et 2 mois, 18,20 %.
  proche(coefficient(calculer(dentiste, 1953, 63), "carcdsf_complementaire"), 0.818);
  proche(coefficient(calculer(dentiste, 1965, 63), "carcdsf_complementaire"), 0.85);
  proche(coefficient(calculer(dentiste, 1960, 65, "F", 2), "carcdsf_complementaire"), 1);
  proche(coefficient(calculer(dentiste, 1960, 64.75, "F", 2), "carcdsf_complementaire"), 0.8875);
  proche(coefficient(calculer(dentiste, 1960, 65, "H", 2), "carcdsf_complementaire"), 0.90);
  // Sept trimestres civils entiers après celui des 67 ans, d'avril 2024 à
  // décembre 2025, 1,25 % chacun : le trimestre « incluant l'âge » ne compte pas.
  proche(coefficient(calculer(dentiste, 1957, 69), "carcdsf_complementaire"), 1.0875);

  proche(coefficient(calculer("pharmacien", 1975, 64), "cavp_complementaire"), 0.91);
  proche(coefficient(calculer("pharmacien", 1954, 64), "cavp_complementaire"), 0.93);
  proche(coefficient(calculer("pharmacien", 1960, 62), "cavp_complementaire"), 0.81);
  proche(coefficient(calculer("veterinaire", 1945, 64), "carpv_complementaire"), 0.95);
  proche(coefficient(calculer("medecin_liberal", 1950, 62.5), "carmf_complementaire"), 0.85);
  proche(coefficient(calculer("auxiliaire_medical", 1958, 62, "H", 0, 30),
    "carpimko_complementaire"), 0.80);

  for (const statut of ["medecin_liberal", dentiste, "pharmacien", "auxiliaire_medical",
    "veterinaire"]) {
    const r = calculer(statut, 1960, 67, "F", 3);
    const majoration = r.avantages_appliques
      .filter((a) => a.code === "majoration_enfants")
      .reduce((somme, a) => somme + a.montant, 0);
    // Les prestations complémentaires de vieillesse des auxiliaires médicaux
    // n'ont aucune majoration (guide de la CNAVPL, 2025, p. 95-96), comme
    // dans `tests/test_sections_sante.py`.
    const pensions = r.pensions_par_regime
      .filter((p) => p.regime !== "asv_auxiliaires_medicaux")
      .reduce((somme, p) => somme + p.montant, 0);
    proche(majoration / pensions, 0.10);
  }

  const officier = simulateur.carriereParcours({
    annee_naissance: 1955, sexe: "H", age_liquidation: 64, nombre_enfants: 0,
    profil_carriere: "ascendant",
    metiers: [{ affiliation: "officier_ministeriel", age_debut: 22, niveau_salaire: 1 }],
  });
  assert.equal(ouvrir.ageOuvertureDroit(scenario, officier), 62);
});

test("le seuil d'affiliation de l'élu local est lu comme en Python", () => {
  // L. 382-31 : le régime général n'est dû qu'au-dessus de la moitié du
  // plafond ; en deçà, l'élu n'a que l'Ircantec. Sans revenu, la liste des
  // régimes possibles est rendue telle quelle.
  const affiliations = new Affiliations(paquet);
  assert.deepEqual(affiliations.regimes("elu_local", 2020), ["regime_general", "ircantec"]);
  assert.deepEqual(affiliations.regimes("elu_local", 2020, null, 16000, 41136), ["ircantec"]);
  assert.deepEqual(
    affiliations.regimes("elu_local", 2020, null, 24000, 41136),
    ["regime_general", "ircantec"],
  );
  assert.deepEqual(affiliations.regimes("elu_local", 2010, null, 100000, 34620), ["ircantec"]);
  assert.deepEqual(
    affiliations.regimes("salarie_prive_non_cadre", 2020, null, 1, 41136),
    ["regime_general", "agirc_arrco"],
  );
});

/**
 * Une année non mesurée ne se dit pas certifiée.
 *
 * Le paquet porte l'interpolation de chaque série, et le navigateur
 * l'applique. Les témoins de pages ne peuvent pas couvrir ce chemin : le site
 * n'affiche aucune des années absentes en question. Un portage qui lirait une
 * série d'enquête en escalier rendrait la même VALEUR — donc le même HTML —
 * sous un niveau de fiabilité que le producteur n'a jamais accordé.
 */
test("une année non mesurée ne se dit pas certifiée", () => {
  const serie = paquet.depenses.droits_derives;
  assert.equal(serie.interpolation, "ponctuelle");

  // Un barème garde son niveau entre deux changements : c'est la loi qui le
  // dit, pas une interpolation.
  const barème = new SerieAnnuelle([2000, 2004], [1.0, 2.0], [3, 3], "barème");
  assert.equal(barème.brut(2002).fiabilite, 3);
  assert.equal(barème.brut(2002).valeur, 1.0);

  // Une enquête, non : la valeur reconduite est la même, le niveau tombe.
  const enquête = new SerieAnnuelle([2000, 2004], [1.0, 2.0], [3, 3], "enquête",
    "ponctuelle");
  assert.equal(enquête.brut(2002).valeur, 1.0);
  assert.equal(enquête.brut(2002).fiabilite, Fiabilite.ESTIMEE);
  // Les années publiées gardent le leur.
  assert.equal(enquête.brut(2000).fiabilite, 3);
  assert.equal(enquête.brut(2004).fiabilite, 3);
});

/**
 * Le ruban d'écart sur un trou de série.
 *
 * Les témoins de pages couvrent déjà tout ce que le ruban fait quand les deux
 * séries sont pleines — la page Coût en trace deux, dont les courbes se
 * croisent quatre fois, et le HTML est comparé caractère par caractère. Le
 * chemin qu'ils n'atteignent pas est celui d'une année manquante : là, le
 * ruban ne doit RIEN peindre, un écart interpolé par-dessus un trou affirmant
 * quelque chose que personne n'a mesuré.
 */
test("le ruban d'écart se tait sur une année manquante", () => {
  const pleine = new gabarit.Serie("A", [12.0, 11.0, 10.0], "var(--serie-5)");
  const trouee = new gabarit.Serie("B", [10.0, null, 12.0], "var(--serie-2)");
  const avec = gabarit.graphique("Essai", [2000, 2001, 2002], [pleine, trouee],
    "", false, 0, true, null, "", [], "Année", [0, 1]);
  assert.equal(avec.includes('class="ecart'), false);

  // Et, série pleine, il peint bien des deux côtés du croisement.
  const seconde = new gabarit.Serie("B", [10.0, 11.0, 12.0], "var(--serie-2)");
  const peint = gabarit.graphique("Essai", [2000, 2001, 2002], [pleine, seconde],
    "", false, 0, true, null, "", [], "Année", [0, 1]);
  assert.equal((peint.match(/class="ecart plus"/g) || []).length, 1);
  assert.equal((peint.match(/class="ecart moins"/g) || []).length, 1);
});

/**
 * La surcote et le minimum contributif, sur les exemples de la circulaire
 * Cnav 2018-04 (point 3.4) : le même calcul que le Python, chiffre pour
 * chiffre, y compris la règle d'avant avril 2009 qu'aucun témoin n'atteint.
 */
test("la surcote s'ajoute au minimum comme la circulaire le calcule", () => {
  const apres2009 = 621 * 1.025 + complementMinimum(621, 645.07, 1.025, [2009, 10]);
  assert.ok(Math.abs(apres2009 - 660.59) < 0.01, `${apres2009}`);
  const avant2009 = 621 * 1.015 + complementMinimum(621, 633.61, 1.015, [2008, 1]);
  assert.ok(Math.abs(avant2009 - 633.61) < 0.01, `${avant2009}`);
  assert.equal(complementMinimum(700, 645.07, 1.025, [2009, 10]), 0);
  assert.equal(complementMinimum(630, 633.61, 1.015, [2008, 1]), 0);
  assert.equal(complementMinimum(621, 645.07, 1.025, [2009, 3]),
    Math.max(0, 645.07 - 621 * 1.025));
});

/**
 * Les huit exemples chiffrés des circulaires Cnav 2005/30 et 2009/17, et la
 * majoration sans distinction de 2004 : le même calcul que le Python
 * (`test_les_exemples_des_circulaires_de_2005_et_2009_sont_rejoues`), dont les
 * témoins n'atteignent ni les polypensionnés ni 2004.
 */
test("le minimum se calcule comme les circulaires de 2005 et 2009", () => {
  const eligible = (regime, cotisee, proratisation, requis, autres = 0, cotiseeAutres = 0) => ({
    indice: 0, prorataAssurance: regime / proratisation,
    prorataCotise: Math.min(cotisee, proratisation) / proratisation, tauxPlein: true,
    dureeRegime: regime, cotiseeRegime: cotisee, proratisation, requis,
    dureeTousRegimes: regime + autres, cotiseeTousRegimes: cotisee + cotiseeAutres,
  });
  const cas2005 = [
    [[162, 156, 0, 0], 6840.51], [[140, 140, 0, 0], 6218.63], [[140, 40, 0, 0], 6089.26],
    [[100, 90, 56, 54], 4428.94], [[60, 50, 140, 130], 2052.14], [[142, 110, 30, 30], 5632.43],
  ];
  for (const [[regime, cotisee, autres, cotiseeAutres], attendu] of cas2005) {
    const plancher = plancherDuRegime(eligible(regime, cotisee, 154, 160, autres, cotiseeAutres),
      6641.28, 6840.51, true, true);
    assert.ok(Math.abs(plancher - attendu) < 0.03, `${regime}/${cotisee} : ${plancher}`);
  }
  const regle = { majoration: "periodes_cotisees", seuil_trimestres_cotises: 120 };
  assert.ok(majorationOuverte(regle, 144));
  assert.ok(!majorationOuverte(regle, 118));
  assert.ok(Math.abs(plancherDuRegime(eligible(100, 90, 161, 161, 56, 54), 584.48, 638.68,
    true, true) - 393.32) < 0.01);
  assert.ok(Math.abs(plancherDuRegime(eligible(150, 118, 152, 160), 584.48, 638.68,
    false, true) - 576.78) < 0.01);
  // De janvier 2004 à juin 2005 : le majoré, au prorata de la durée d'assurance.
  const transitoire = { majoration: "sans_distinction" };
  const mono = selonLaRegle(eligible(140, 40, 152, 160), transitoire);
  assert.ok(Math.abs(plancherDuRegime(mono, 6511.06, 6706.39, true, true)
    - 6706.39 * 140 / 152) < 1e-9);
  const poly = selonLaRegle(eligible(60, 10, 152, 160, 140, 130), transitoire);
  assert.ok(Math.abs(plancherDuRegime(poly, 6511.06, 6706.39, true, true)
    - 6706.39 * 60 / 200) < 1e-9);
});

/**
 * Les limites de R. 351-12 au chômage non indemnisé, sur les cas du test
 * Python `test_le_chomage_non_indemnise_ne_valide_que_dans_les_limites_de_r_351_12` :
 * avant 1980, quatre trimestres par an (le b : chômage involontaire
 * constaté), puis la première période à quatre trimestres avant 2011 et six
 * depuis, celle qui suit un chômage indemnisé à un an, cinq pour le senior
 * jusqu'à ce qu'il retravaille. Le témoin `fin_activite_chomage_non_indemnise`
 * n'atteint que la première période.
 */
test("le chômage non indemnisé ne valide que dans les limites de R. 351-12", () => {
  const carriere = (anneeNaissance, debut, fin, motifs) => {
    const lignes = [];
    for (let annee = debut; annee <= fin; annee += 1) {
      const motif = motifs[annee] ?? "emploi";
      lignes.push(new AnneeCarriere({
        annee, revenu: motif === "emploi" ? 30000 : 0,
        affiliation: "salarie_prive_non_cadre", type_periode: motif,
        trimestres_valides: 4, cotisations_versees: motif === "emploi",
      }));
    }
    const limitees = limiterChomageNonIndemnise(lignes, anneeNaissance);
    return Object.fromEntries(limitees.filter((l) => motifs[l.annee])
      .map((l) => [l.annee, l.trimestres_valides]));
  };
  const nonIndemnise = (debut, fin) => Object.fromEntries(
    Array.from({ length: fin - debut + 1 }, (_, i) => [debut + i, "chomage_non_indemnise"]));
  const somme = (valides) => Object.values(valides).reduce((a, b) => a + b, 0);

  assert.deepEqual(carriere(1955, 1975, 2018, nonIndemnise(1977, 1981)),
    { 1977: 4, 1978: 4, 1979: 4, 1980: 4, 1981: 0 });
  assert.equal(somme(carriere(1975, 1995, 2039, nonIndemnise(2012, 2015))), 6);
  assert.equal(somme(carriere(1975, 1995, 2039, nonIndemnise(2003, 2005))), 4);
  assert.deepEqual(carriere(1975, 1995, 2039, nonIndemnise(2009, 2012)),
    { 2009: 4, 2010: 0, 2011: 2, 2012: 0 });
  assert.deepEqual(carriere(1975, 1995, 2039,
    { 2003: "chomage_non_indemnise", ...nonIndemnise(2015, 2016) }),
  { 2003: 4, 2015: 2, 2016: 0 });
  assert.deepEqual(carriere(1975, 1995, 2039, {
    2003: "chomage_non_indemnise", 2008: "chomage_indemnise", ...nonIndemnise(2009, 2011),
  }), { 2003: 4, 2008: 4, 2009: 4, 2010: 0, 2011: 0 });
  assert.deepEqual(carriere(1975, 1995, 2039, {
    2012: "chomage_indemnise", ...nonIndemnise(2013, 2015), 2018: "chomage_non_indemnise",
  }), { 2012: 4, 2013: 4, 2014: 0, 2015: 0, 2018: 0 });
  const senior = { 2012: "chomage_indemnise", ...nonIndemnise(2013, 2017) };
  const suivantes = (valides) => [2013, 2014, 2015, 2016, 2017]
    .reduce((total, annee) => total + valides[annee], 0);
  for (const avant of [{}, { 1990: "chomage_non_indemnise" }]) {
    assert.equal(suivantes(carriere(1957, 1977, 2017, { ...avant, ...senior })), 20);
    assert.equal(suivantes(carriere(1958, 1978, 2017, { ...avant, ...senior })), 4);
  }
  assert.deepEqual(carriere(1955, 1975, 2018,
    { 2012: "chomage_indemnise", ...nonIndemnise(2013, 2014) }),
  { 2012: 4, 2013: 4, 2014: 4 });
});

/**
 * La compensation de l'État à l'auto-entrepreneur, de 2009 à 2015
 * (L. 133-6-8-2, D. 131-6-4) : un trimestre au moins en 2009, rien sous
 * 200 heures de SMIC en 2014 ; en 2015, deux d'un coup à 300 heures, et en
 * deçà le premier aux seuils de la grille de la caisse, sauf aux recettes
 * libérales (circulaire RSI n° 2016/010, point 1). Sous les bornes de la
 * saisie, que seul le profil de carrière fait franchir (témoin
 * `micro_entrepreneur_hors_maladie_rsi`) : rejoue
 * `test_la_compensation_de_l_etat_de_2009_a_2015` (test_micro_social.py).
 */
test("la compensation de l'État compte les trimestres de l'auto-entrepreneur", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const trimestres = (activite, annee, chiffreDAffaires, ageDebut = 20) => {
    const niveau = chiffreDAffaires * (1 - ABATTEMENTS_MICRO[activite])
      / salaireMoyenAnnuel(simulateur.macro, annee);
    const carriere = simulateur.carriereParcours({
      annee_naissance: 1975, sexe: "H", age_liquidation: 64, profil_carriere: "plat",
      metiers: [{
        affiliation: "micro_entrepreneur", age_debut: ageDebut, niveau_salaire: niveau,
        micro: activite,
      }],
    });
    return carriere.lignes.find((ligne) => ligne.annee === annee).trimestres_valides;
  };
  assert.equal(trimestres("vente", 2009, 3000), 1);
  // Le trimestre de 2009 demande l'année civile entière.
  assert.equal(trimestres("vente", 2009, 3000, 34.5), 0);
  assert.equal(trimestres("vente", 2010, 6000), 0);
  assert.equal(trimestres("vente", 2014, 6500), 0);
  assert.equal(trimestres("vente", 2014, 6573), 1);
  assert.equal(trimestres("services", 2014, 3700), 0);
  assert.equal(trimestres("liberal", 2014, 2800), 0);
  assert.equal(trimestres("vente", 2015, 7000), 0);
  assert.equal(trimestres("vente", 2015, 9620), 0);
  assert.equal(trimestres("vente", 2015, 9621), 1);
  assert.equal(trimestres("services", 2015, 5591), 0);
  assert.equal(trimestres("services", 2015, 5592), 1);
  assert.equal(trimestres("liberal", 2015, 4368), 0);
  assert.equal(trimestres("liberal", 2015, 4369), 2);
  assert.equal(trimestres("vente", 2015, 9942), 2);
});

/**
 * L'auto-entrepreneur qui ne relève pas de la maladie du RSI, ou en relève
 * mais touche le RSA socle (`maladie_hors_rsi`), valide son premier
 * trimestre plus tôt en 2014 et en 2015 (circulaire RSI n° 2016/010,
 * point 1) : aux seuils de la grille de la caisse, le « Cas général » de 2014
 * et « si non prestataires santé » en 2015 ; aux recettes libérales de 2015,
 * la compensation seule. Rejoue
 * `test_hors_de_la_maladie_du_rsi_le_premier_trimestre_est_servi`
 * (test_micro_social.py).
 */
test("hors de la maladie du RSI, le premier trimestre de 2014 et de 2015", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const trimestres = (activite, annee, chiffreDAffaires, horsRsi = true) => {
    const niveau = chiffreDAffaires * (1 - ABATTEMENTS_MICRO[activite])
      / salaireMoyenAnnuel(simulateur.macro, annee);
    const carriere = simulateur.carriereParcours({
      annee_naissance: 1975, sexe: "H", age_liquidation: 64, profil_carriere: "plat",
      metiers: [{
        affiliation: "micro_entrepreneur", age_debut: 20, niveau_salaire: niveau,
        micro: activite, ...(horsRsi ? { maladie_hors_rsi: true } : {}),
      }],
    });
    return carriere.lignes.find((ligne) => ligne.annee === annee).trimestres_valides;
  };
  const grille = {
    2014: { vente: 4930, services: 2859, liberal: 2166 },
    2015: { vente: 6636, services: 3854 },
  };
  for (const [annee, parActivite] of Object.entries(grille)) {
    for (const [activite, seuil] of Object.entries(parActivite)) {
      const cas = `${activite} ${annee}`;
      assert.equal(trimestres(activite, Number(annee), seuil), 1, cas);
      assert.equal(trimestres(activite, Number(annee), seuil - 1), 0, cas);
      assert.equal(trimestres(activite, Number(annee), seuil, false), 0, cas);
    }
  }
  assert.equal(trimestres("liberal", 2015, 4368), 0);
  assert.equal(trimestres("liberal", 2015, 4369), 2);
  assert.equal(trimestres("vente", 2014, 9859), 2);
  assert.equal(trimestres("vente", 2015, 9942), 2);
});

/**
 * Les seuils de 2017 à 2019 que la caisse publie (barème de la Cnav « Chiffre
 * d'affaire des micro-entrepreneurs validant un trimestre », source Urssaf) :
 * le forfait va d'abord à la CSG, à la CRDS et à la maladie (D. 133-4), et
 * aucune clef ne les fait. Au seuil, ses trimestres ; un euro en deçà, un de
 * moins. Rejoue `test_les_seuils_de_2017_a_2019` (test_micro_social.py).
 */
test("les seuils de 2017 à 2019 comptent les trimestres du micro-entrepreneur", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const trimestres = (activite, annee, chiffreDAffaires) => {
    const niveau = chiffreDAffaires * (1 - ABATTEMENTS_MICRO[activite])
      / salaireMoyenAnnuel(simulateur.macro, annee);
    const carriere = simulateur.carriereParcours({
      annee_naissance: 1975, sexe: "H", age_liquidation: 64, profil_carriere: "plat",
      metiers: [{
        affiliation: "micro_entrepreneur", age_debut: 20, niveau_salaire: niveau,
        micro: activite,
      }],
    });
    return carriere.lignes.find((ligne) => ligne.annee === annee).trimestres_valides;
  };
  const publies = {
    2017: { vente: [3510, 6305, 9120, 20195], services: [2020, 3635, 5245, 11715],
      liberal: [2320, 4190, 6090, 8875] },
    2018: { vente: [4085, 7185, 10250, 20430], services: [2375, 4185, 5975, 11850],
      liberal: [2835, 4990, 7150, 9550] },
    2019: { vente: [4137, 7286, 10426, 20740], services: [2412, 4239, 6071, 12030],
      liberal: [2880, 5062, 7266, 9675] },
  };
  for (const [annee, parActivite] of Object.entries(publies)) {
    for (const [activite, seuils] of Object.entries(parActivite)) {
      seuils.forEach((seuil, rang) => {
        assert.equal(trimestres(activite, Number(annee), seuil), rang + 1,
          `${activite} ${annee} ${seuil}`);
        assert.equal(trimestres(activite, Number(annee), seuil - 1), rang,
          `${activite} ${annee} ${seuil - 1}`);
      });
    }
  }
});

/**
 * Le revenu annuel moyen du micro-entrepreneur porte son revenu cotisé, et non
 * son revenu abattu (R. 351-29, I, B ; circulaire Cnav n° 2024-23) ; en 2009,
 * le plancher de la compensation (circulaire RSI n° 2009/024). Rejoue
 * `test_le_revenu_annuel_moyen_porte_le_revenu_cotise` et
 * `test_le_plancher_de_2009_entre_au_revenu_annuel_moyen` (test_micro_social.py).
 */
test("le revenu annuel moyen du micro-entrepreneur porte son revenu cotisé", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const revenuAnnuelMoyen = (code, anneeNaissance, ageLiquidation, lignes) => {
    // Le jour de naissance dit : la présomption est dans le paquet, que le
    // constructeur ne lit pas.
    const carriere = new Carriere({
      annee_naissance: anneeNaissance, sexe: "H", age_liquidation: ageLiquidation,
      jour_naissance: 1,
      lignes: lignes.map(([annee, activite, abattu, trimestres]) => new AnneeCarriere({
        annee, revenu: abattu, affiliation: "micro_entrepreneur", micro: activite,
        trimestres_valides: trimestres,
      })),
    });
    const annee = carriere.anneeLiquidation;
    const periode = simulateur.catalogue.obtenir(code).aLaDate(dateDEffet(carriere));
    const revalorise = (perception) => simulateur.macro
      .coefficientRevalorisationPorteeAuCompte(perception, annee, carriere.moisLiquidation);
    return [revalorise, salaireDeReference(simulateur.scenarioActuel, code, carriere,
      periode, annee, true, anneeNaissance)];
  };
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu / attendu - 1) < 1e-12,
    `${obtenu} contre ${attendu}`);
  const [revalorise, moyen] = revenuAnnuelMoyen("regime_general", 1962, 65,
    [2023, 2026].map((annee) => [annee, "vente", 40000 * 0.29, 4]));
  proche(moyen, (40000 * 0.123 * 0.418 / 0.1775 * revalorise(2023)
    + 40000 * 0.123 * 0.4345 / 0.1787 * revalorise(2026)) / 2);
  // L'exemple de la circulaire, « 1 802,82 € » en 2023, aux arrondis près.
  const [revaloriseExemple, moyenExemple] = revenuAnnuelMoyen("regime_general", 1962, 65,
    [[2023, "vente", 6220 * 0.29, 1]]);
  assert.ok(Math.abs(moyenExemple / (1802.82 * revaloriseExemple(2023)) - 1) < 1e-3,
    `${moyenExemple}`);
  const [revalorise2009, moyen2009] = revenuAnnuelMoyen("rsi", 1950, 60.5,
    [[2009, "vente", 3000 * 0.29, 1]]);
  proche(moyen2009, 200 * 8.71 * revalorise2009(2009));
});

/**
 * Les points du micro-entrepreneur s'achètent avec son forfait, et non au
 * barème sur son revenu abattu : au RCI, sa part complémentaire (règlement du
 * RCI, articles 3 et 47) ; à la CNAVPL, ses deux parts de base, au prorata de
 * chaque tranche (D. 643-1). Rejoue
 * `test_les_points_du_rci_sont_ceux_que_le_forfait_achete` et
 * `test_les_points_de_la_cnavpl_sont_au_prorata_des_parts_du_forfait`
 * (test_micro_social.py).
 */
test("les points du micro-entrepreneur s'achètent avec son forfait", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const actuel = simulateur.scenarioActuel;
  const acquis = (affiliation, activite, chiffreDAffaires, annee) => {
    const carriere = new Carriere({
      annee_naissance: 1962, sexe: "H", age_liquidation: 65, jour_naissance: 1,
      lignes: [new AnneeCarriere({
        annee, affiliation, micro: activite, trimestres_valides: 4,
        revenu: chiffreDAffaires * (1 - ABATTEMENTS_MICRO[activite]),
      })],
    });
    const coordination = coordonner(actuel, carriere);
    const droits = acquerir(actuel, coordination, compter(actuel, coordination));
    const points = {};
    for (const [code, anneeDuCredit, nombre] of droits.points) {
      if (anneeDuCredit === annee) {
        (points[code] ??= []).push(nombre);
      }
    }
    const prix = simulateur.macro.coefficientPrix(annee, carriere.anneeLiquidation);
    const cotisations = {};
    for (const [code, anneeDuCredit, montant] of droits.cotisations) {
      if (anneeDuCredit === annee) {
        cotisations[code] = (cotisations[code] ?? 0) + montant / prix;
      }
    }
    return [points, cotisations];
  };
  const proche = (obtenu, attendu, tolerance) => assert.ok(
    Math.abs(obtenu - attendu) <= tolerance * Math.abs(attendu) + 1e-9,
    `${obtenu} contre ${attendu}`);
  const rci = (activite, chiffreDAffaires, annee) => (
    acquis("micro_entrepreneur", activite, chiffreDAffaires, annee)[0].rci ?? [])
    .reduce((total, points) => total + points, 0);
  proche(rci("vente", 12100, 2026), 294.06 / 21.726, 1e-3);
  proche(rci("services", 12100, 2026), 506.62 / 21.726, 1e-3);
  proche(rci("services", 6032, 2020), 211.12 / 17.691, 1e-3);
  proche(rci("liberal", 40000, 2023), 0, 0);
  proche(rci("liberal", 40000, 2024), 40000 * 0.231 * 0.0785 / 2 / 20.734, 1e-3);
  const [points2026, cotisations2026] = acquis("profession_liberale", "cipav", 48000, 2026);
  assert.equal(points2026.cnavpl.length, 2);
  proche(points2026.cnavpl[0], 2706.05 / 7.53, 1e-3);
  proche(points2026.cnavpl[1], 579.07 / 179.76, 1e-3);
  // La complémentaire de la CIPAV compte en points (décret n° 79-262,
  // art. 2 et 5-2) : la cotisation divisée par le coût d'acquisition.
  const somme = (liste) => (liste ?? []).reduce((total, points) => total + points, 0);
  assert.equal(cotisations2026.cipav_complementaire, undefined);
  proche(somme(points2026.cipav_complementaire), 3418.75 / 47.40, 1e-6);
  const [points2020, cotisations2020] = acquis("profession_liberale", "cipav", 40000, 2020);
  assert.equal(points2020.cnavpl.length, 2);
  proche(points2020.cnavpl[0], 525 * 2200 / (41136 * 0.0823), 1e-9);
  proche(points2020.cnavpl[1], 25 * 440 / (5 * 41136 * 0.0187), 1e-9);
  proche(somme(points2020.cipav_complementaire), 1760 / (1392 / 36), 1e-6);
});

/**
 * La nouvelle pension de l'indépendant en cumul intégral se calcule sur son
 * revenu annuel moyen, l'année de l'effet comprise, et non sur le salaire
 * mensuel moyen du salarié (R. 634-1, puis D. 634-3, qui écarte le III de
 * R. 351-29) : trente mois sur trois années civiles font dix fois le salaire
 * mensuel moyen, et non douze. Rejoue
 * `test_la_nouvelle_pension_de_l_independant_porte_son_revenu_annuel_moyen`
 * (test_emploi_retraite.py).
 */
test("la nouvelle pension de l'indépendant porte son revenu annuel moyen", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const enCumul = (affiliation) => {
    const carriere = simulateur.carriereParcours({
      annee_naissance: 1960, sexe: "F", jour_naissance: 15, age_liquidation: 62.25,
      metiers: [{ affiliation: "salarie_prive_non_cadre", age_debut: 20, niveau_salaire: 1 }],
      emploi_retraite: {
        age: 63, fin: 65.5, affiliation, niveau_salaire: 0.5, employeur: "autre",
      },
    });
    const echeancier = simulateur.echeancier(carriere);
    const base = echeancier.auDepart.droits_apres_depart.pensions
      .find((pension) => pension.regime === "regime_general");
    return { carriere, echeancier, base };
  };
  const { carriere, echeancier, base } = enCumul("commercant");
  const salariee = enCumul("salarie_prive_non_cadre").base;
  assert.deepEqual([base.date_effet.annee, base.date_effet.mois], [2025, 8]);
  assert.equal(base.trimestres, 12);
  assert.equal(salariee.trimestres, 12);
  const macro = simulateur.macro;
  const lignes = new Map(carriere.lignes_apres_depart.map((ligne) => [ligne.annee,
    ligne.revenu]));
  assert.deepEqual([...lignes.keys()].sort((a, b) => a - b), [2023, 2024, 2025]);
  const revalorises = [2023, 2024, 2025].map((annee) => lignes.get(annee)
    * macro.coefficientRevalorisationPorteeAuCompte(annee, 2025, 8));
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu / attendu - 1) < 1e-12,
    `${obtenu} contre ${attendu}`);
  proche(base.revenu_annuel_moyen, (revalorises[0] + revalorises[1] + revalorises[2]) / 3);
  proche(base.revenu_annuel_moyen, salariee.salaire_mensuel * 10);
  assert.equal(base.salaire_mensuel, 0);
  proche(base.brute, base.revenu_annuel_moyen * 0.5
    * Math.min(1, 12 / echeancier.auDepart.trimestres_requis));
  const entree = echeancier.journal.servi("2025-08-01", null, "composante")
    .find((e) => e.id === "seconde_regime_general");
  assert.ok(entree.contenu.detail.includes("revenu annuel moyen"), entree.contenu.detail);
});

/**
 * La nouvelle pension du micro-entrepreneur en cumul intégral porte le revenu
 * que son forfait cotise, et non son revenu abattu. Rejoue
 * `test_la_nouvelle_pension_du_micro_entrepreneur_porte_son_revenu_cotise`
 * (test_emploi_retraite.py).
 */
test("la nouvelle pension du micro-entrepreneur porte son revenu cotisé", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const base = (micro) => {
    const carriere = simulateur.carriereParcours({
      annee_naissance: 1960, sexe: "F", jour_naissance: 15, age_liquidation: 62.25,
      metiers: [{ affiliation: "salarie_prive_non_cadre", age_debut: 20, niveau_salaire: 1 }],
      emploi_retraite: {
        age: 63, fin: 64.5, affiliation: "micro_entrepreneur", niveau_salaire: 0.5,
        employeur: "autre", ...(micro ? { micro } : {}),
      },
    });
    const droits = simulateur.echeancier(carriere).auDepart.droits_apres_depart;
    return droits.pensions.find((pension) => pension.regime === "regime_general");
  };
  const abattue = base("");
  const cotisee = base("vente");
  assert.ok(abattue.trimestres > 0);
  assert.equal(cotisee.trimestres, abattue.trimestres);
  assert.ok(abattue.revenu_annuel_moyen > 0);
  const attendu = abattue.revenu_annuel_moyen * 0.123 * 0.418 / 0.1775 / 0.29;
  assert.ok(Math.abs(cotisee.revenu_annuel_moyen / attendu - 1) < 1e-9,
    `${cotisee.revenu_annuel_moyen} contre ${attendu}`);
});

/**
 * L'indépendant en cumul intégral : sa nouvelle pension porte l'assiette
 * minimale sur laquelle il a cotisé (D. 633-2 ; R. 634-1, R. 351-29, I, B) ;
 * le RCI lui ouvre une seconde retraite sur ses seules périodes de 2025 et
 * après (règlement du RCI, articles 4 et 27), achetée par son revenu déclaré
 * ou, micro-entrepreneur, par la part complémentaire de son forfait. Rejoue
 * `test_la_cotisation_minimale_porte_la_nouvelle_pension_de_l_artisane`,
 * `test_le_rci_ouvre_une_seconde_retraite_sur_les_periodes_de_2025`,
 * `test_avant_2025_le_rci_n_ouvre_rien_au_retraite` et
 * `test_le_micro_entrepreneur_achete_ses_points_de_rci_avec_son_forfait`
 * (test_emploi_retraite.py).
 */
test("l'indépendant en cumul : l'assiette minimale, et la seconde retraite du RCI", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const macro = simulateur.macro;
  const enCumul = (emploi) => {
    const carriere = simulateur.carriereParcours({
      annee_naissance: 1960, sexe: "F", jour_naissance: 15, age_liquidation: 62.25,
      metiers: [{ affiliation: "salarie_prive_non_cadre", age_debut: 20, niveau_salaire: 1 }],
      emploi_retraite: { employeur: "autre", ...emploi },
    });
    const droits = simulateur.echeancier(carriere).auDepart.droits_apres_depart;
    const pensions = new Map(droits.pensions.map((pension) => [pension.regime, pension]));
    const revenus = new Map(carriere.lignes_apres_depart.map((ligne) => [ligne.annee,
      ligne.revenu]));
    return { pensions, revenus };
  };
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu / attendu - 1) < 1e-12,
    `${obtenu} contre ${attendu}`);
  // L'artisane au minimum : six trimestres, sur les deux assiettes minimales.
  const artisane = enCumul({ age: 63 + 11 / 12, fin: 65 + 11 / 12, affiliation: "artisan",
    niveau_salaire: 0.05 });
  const minimales = new Map([[2024, 450 * 11.65], [2025, 450 * 11.88]]);
  assert.deepEqual([...artisane.revenus.keys()].sort((a, b) => a - b), [2024, 2025]);
  for (const [annee, revenu] of artisane.revenus) assert.ok(revenu < minimales.get(annee) / 2);
  const base = artisane.pensions.get("regime_general");
  assert.deepEqual([base.date_effet.annee, base.date_effet.mois], [2026, 1]);
  assert.equal(base.trimestres, 6);
  proche(base.revenu_annuel_moyen, [2024, 2025].reduce((total, annee) => total
    + minimales.get(annee) * macro.coefficientRevalorisationPorteeAuCompte(annee, 2026, 1),
  0) / 2);
  // Le commerçant, de février 2023 à juillet 2025 : les sept mois de 2025.
  const commercant = enCumul({ age: 63, fin: 65.5, affiliation: "commercant",
    niveau_salaire: 0.5 });
  assert.deepEqual([...commercant.pensions.keys()].sort(), ["rci", "regime_general"]);
  const rci = commercant.pensions.get("rci");
  assert.deepEqual([rci.date_effet.annee, rci.date_effet.mois], [2025, 8]);
  assert.ok(commercant.revenus.get(2025) < macro.plafond_securite_sociale.valeur(2025) * 7 / 12);
  proche(rci.points, commercant.revenus.get(2025) * 0.081 / 21.532);
  proche(rci.montant, rci.points * 1.335);
  assert.deepEqual([rci.trimestres, rci.plafond, rci.revenu_annuel_moyen], [0, null, 0]);
  // Jusqu'en juillet 2024 : rien au RCI.
  const avant = enCumul({ age: 63, fin: 64.5, affiliation: "commercant", niveau_salaire: 0.5 });
  assert.deepEqual([...avant.pensions.keys()], ["regime_general"]);
  // Le micro-entrepreneur vendeur : la part complémentaire de son forfait.
  const micro = enCumul({ age: 63, fin: 65.5, affiliation: "micro_entrepreneur",
    niveau_salaire: 0.5, micro: "vente" });
  const sienne = micro.pensions.get("rci");
  proche(sienne.points, micro.revenus.get(2025) / 0.29 * 0.123 * 0.165 / 21.532);
  proche(sienne.montant, sienne.points * 1.335);
});

/**
 * Le versement forfaitaire unique du RCI (règlement, articles 39 et 40) : la
 * pension de moins de quarante points, ses points par le revenu de référence
 * de la date d'effet ; la seconde pension du cumul intégral de même (article
 * 27). Rejoue `test_le_rci_de_moins_de_quarante_points_est_verse_en_une_fois`,
 * `test_le_rci_de_quarante_points_et_plus_est_servi` (test_versements_uniques.py)
 * et `test_la_seconde_retraite_du_rci_de_moins_de_quarante_points_est_versee_en_une_fois`
 * (test_emploi_retraite.py).
 */
test("le RCI de moins de quarante points est versé en une fois", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu / attendu - 1) < 1e-12,
    `${obtenu} contre ${attendu}`);
  const rci = (revenu) => simulateur.scenarioActuel.calculer(simulateur.carriereReleve({
    annee_naissance: 1955, sexe: "F", jour_naissance: 15, age_liquidation: 67,
    releve: [{ annee: 2020, affiliation: "artisan", revenu }],
  })).pensions_par_regime.find((p) => p.regime === "rci");
  const petite = rci(4000);
  const points = 4000 * 0.07 / 17.691;
  proche(petite.montant, points * 1.221);
  proche(petite.capital, points * 17.956);
  assert.match(petite.detail, /revenu de référence de 2022/);
  const grande = rci(12000);
  proche(grande.montant, 12000 * 0.07 / 17.691 * 1.221);
  assert.ok(grande.capital === null || grande.capital === undefined);
  // La seconde pension de l'artisane qui déclare 5 % du salaire moyen.
  const carriere = simulateur.carriereParcours({
    annee_naissance: 1960, sexe: "F", jour_naissance: 15, age_liquidation: 62.25,
    metiers: [{ affiliation: "salarie_prive_non_cadre", age_debut: 20, niveau_salaire: 1 }],
    emploi_retraite: { employeur: "autre", age: 63 + 11 / 12, fin: 65 + 11 / 12,
      affiliation: "artisan", niveau_salaire: 0.05 },
  });
  const seconde = simulateur.echeancier(carriere).auDepart.droits_apres_depart.pensions
    .find((p) => p.regime === "rci");
  const revenu = carriere.lignes_apres_depart.find((ligne) => ligne.annee === 2025).revenu;
  proche(seconde.points, revenu * 0.081 / 21.532);
  assert.ok(seconde.points < 40);
  proche(seconde.capital, seconde.points * 21.726);
  assert.equal(seconde.donnees().capital, seconde.capital);
});

/**
 * La complémentaire de l'artisan et du commerçant en cumul plafonné : le RCI,
 * et les points du RCO et du NRCO qu'il sert, suspendus avec la base depuis
 * 2009 (règlements de 2009 ; du RCI, article 27), réduits du dépassement entier
 * comme elle depuis juillet 2024 (la section 3 du code), et, pour la première
 * pension de 2027, de ce que la base n'absorbe pas (L. 161-22). Rejoue les
 * tests de la complémentaire de l'indépendant (test_emploi_retraite.py).
 */
test("la complémentaire de l'indépendant suit le cumul de sa base", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const macro = simulateur.macro;
  const COMPLEMENTAIRES = new Set(["rci", "rco_artisans", "nric"]);
  const enCumul = (naissance, depart, metier, emploi) => simulateur.echeancier(
    simulateur.carriereParcours({
      annee_naissance: naissance, sexe: "F", jour_naissance: 15, age_liquidation: depart,
      metiers: [{ affiliation: metier, age_debut: emploi.debutDeCarriere ?? 26,
        niveau_salaire: 1 }],
      emploi_retraite: { employeur: "autre", affiliation: metier, niveau_salaire: 1,
        ...emploi.activite },
    })).auDepart.cumul;
  const complementaires = (tranche) => tranche.par_regime.filter(
    (p) => COMPLEMENTAIRES.has(p.regime));
  const base = (tranche, regime) => tranche.par_regime.find((p) => p.regime === regime);
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu - attendu) < 1e-9,
    `${obtenu} contre ${attendu}`);
  const juillet2024 = new DateMois(2024, 7).rang;
  // Avant 2009 : servie entière, la règle n'étant pas lue.
  for (const tranche of enCumul(1942, 60.5, "artisan", { activite: { age: 61, fin: 62.5 } })
    .tranches) {
    assert.deepEqual(complementaires(tranche).map((p) => [p.regime, p.statut, p.regle, p.motif]),
      [["rco_artisans", leCumul.LIBRE, leCumul.RCI_AVANT_2009, "non_lue"]]);
  }
  // La première pension de 2013 : suspendue avec la base, RCI et NRCO.
  for (const tranche of enCumul(1952, 61, "commercant",
    { activite: { age: 61.5, fin: 63 } }).tranches) {
    assert.equal(base(tranche, "rsi").statut, leCumul.SUSPENDUE);
    const servies = complementaires(tranche);
    assert.deepEqual(servies.map((p) => p.regime).sort(), ["nric", "rci"]);
    for (const pension of servies) {
      assert.deepEqual([pension.statut, pension.regle], [leCumul.SUSPENDUE, leCumul.RCI_2009]);
      proche(pension.reduction, pension.montant);
    }
  }
  // La première pension de 2022, à 60 % du salaire moyen : servie entière
  // jusqu'en juin 2024, puis réduite du dépassement entier.
  const plafonne = enCumul(1960, 62.25, "artisan",
    { activite: { age: 62.5, fin: 65, niveau_salaire: 0.6 } });
  assert.ok(plafonne.tranches.some((t) => t.debut.rang === juillet2024));
  for (const tranche of plafonne.tranches) {
    const servies = complementaires(tranche);
    const total = servies.reduce((somme, p) => somme + p.montant, 0.0);
    const depassement = tranche.revenu
      - macro.plafond_securite_sociale.valeur(tranche.debut.annee) / 2 / 12;
    assert.ok(depassement > 0 && depassement < total);
    for (const pension of servies) {
      if (tranche.debut.rang < juillet2024) {
        assert.deepEqual([pension.statut, pension.regle, pension.motif, pension.reduction],
          [leCumul.PLAFONNEE, leCumul.RCI_2009, "base_reduite", 0.0]);
      } else {
        assert.deepEqual([pension.statut, pension.regle], [leCumul.REDUITE, leCumul.RCI_2024]);
        proche(pension.reduction, depassement * pension.montant / total);
      }
    }
  }
  // La carrière longue de 2028 : ce que la base n'absorbe pas.
  const longue = enCumul(1968, 60, "artisan",
    { debutDeCarriere: 17, activite: { age: 61, fin: 64, niveau_salaire: 0.6 } });
  const reduites = longue.tranches.filter(
    (t) => base(t, "regime_general").statut === leCumul.REDUITE);
  assert.ok(reduites.length > 0);
  for (const tranche of reduites) {
    const servies = complementaires(tranche);
    const total = servies.reduce((somme, p) => somme + p.montant, 0.0);
    const reste = tranche.revenu * leCumul.assietteCsg(tranche.debut.annee)
      - base(tranche, "regime_general").montant;
    assert.ok(reste > 0 && reste < total);
    for (const pension of servies) {
      assert.deepEqual([pension.statut, pension.regle], [leCumul.REDUITE, leCumul.RCI_2027]);
      proche(pension.reduction, reste * pension.montant / total);
    }
  }
});

/**
 * Les autres complémentaires en cumul : l'Ircantec, qui suit L. 161-22 pour
 * l'activité qui y cotise, sans la réduction depuis 2021 (arrêté du 30 décembre
 * 1970, article 14) ; la RCO agricole, qui suit la base de l'exploitant
 * (D. 732-157) ; les sections libérales, selon leurs statuts ; pour la première
 * pension de 2027, toutes après les bases (L. 161-22, III, A). Rejoue les tests
 * des autres complémentaires (test_emploi_retraite.py).
 */
test("les autres complémentaires suivent leurs règles en cumul", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const macro = simulateur.macro;
  const enCumul = (naissance, depart, metiers, activite) => simulateur.echeancier(
    simulateur.carriereParcours({
      annee_naissance: naissance, sexe: "F", jour_naissance: 15, age_liquidation: depart,
      metiers: metiers.map(([affiliation, age]) => ({ affiliation, age_debut: age,
        niveau_salaire: 1 })),
      emploi_retraite: { employeur: "autre", niveau_salaire: 1, ...activite },
    })).auDepart.cumul;
  const liberale = (metier) => [["salarie_prive_non_cadre", 26], [metier, 30]];
  const pension = (tranche, regime) => tranche.par_regime.find((p) => p.regime === regime);
  const servies = (cumul, regime) => cumul.tranches.filter((t) => pension(t, regime))
    .map((t) => [t, pension(t, regime)]);
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu - attendu) < 1e-9,
    `${obtenu} contre ${attendu}`);
  const seuil = (tranche) => macro.plafond_securite_sociale.valeur(tranche.debut.annee) / 12;
  // L'Ircantec : réduite du dépassement jusqu'en 2020, entière depuis 2021.
  const janvier2021 = new DateMois(2021, 1).rang;
  const contractuelle = servies(enCumul(1958, 62.25, [["contractuel_public", 26]],
    { age: 62.5, fin: 64, affiliation: "contractuel_public" }), "ircantec");
  assert.ok(contractuelle.some(([t]) => t.debut.rang < janvier2021));
  assert.ok(contractuelle.some(([t]) => t.debut.rang >= janvier2021));
  for (const [tranche, ircantec] of contractuelle) {
    const base = pension(tranche, "regime_general");
    const depassement = tranche.pensions
      + tranche.revenu * leCumul.assietteCsg(tranche.debut.annee) - base.plafond;
    if (tranche.debut.rang < janvier2021) {
      assert.deepEqual([ircantec.statut, ircantec.regle, ircantec.motif],
        [leCumul.REDUITE, leCumul.IRCANTEC_2004, "depassement"]);
      proche(ircantec.reduction, Math.min(ircantec.montant, depassement));
    } else {
      assert.deepEqual([ircantec.statut, ircantec.regle, ircantec.motif, ircantec.reduction],
        [leCumul.PLAFONNEE, leCumul.IRCANTEC_2020, "sans_le_troisieme_alinea", 0.0]);
    }
  }
  // La RCO agricole : la règle de la base, non lue.
  for (const [, rco] of servies(enCumul(1955, 62, [["exploitant_agricole", 20]],
    { age: 62.5, fin: 64, affiliation: "exploitant_agricole" }), "msa_rco")) {
    assert.deepEqual([rco.statut, rco.regle, rco.motif],
      [leCumul.NON_CALCULE, leCumul.RCO_AGRICOLE_2003, "regle_non_lue"]);
  }
  // La dentiste partie en 2012 : suspendue avec sa base.
  const dentiste = servies(enCumul(1951, 61.5, liberale("chirurgien_dentiste_ou_sage_femme"),
    { age: 62, fin: 63.5, affiliation: "chirurgien_dentiste_ou_sage_femme", niveau_salaire: 2 }),
  "carcdsf_complementaire");
  assert.ok(dentiste.length > 0);
  for (const [tranche, complementaire] of dentiste) {
    assert.equal(pension(tranche, "cnavpl").statut, leCumul.SUSPENDUE);
    assert.deepEqual([complementaire.statut, complementaire.regle, complementaire.motif],
      [leCumul.SUSPENDUE, leCumul.SECTIONS_STATUTS, "depassement"]);
    proche(complementaire.reduction, complementaire.montant);
  }
  // Le médecin parti en 2016 : ce que la base n'absorbe pas.
  const medecin = servies(enCumul(1954, 62, liberale("medecin_liberal"),
    { age: 63, fin: 64.5, affiliation: "medecin_liberal", niveau_salaire: 3 }),
  "carmf_complementaire");
  assert.ok(medecin.length > 0);
  for (const [tranche, complementaire] of medecin) {
    const reste = tranche.revenu - seuil(tranche) - pension(tranche, "cnavpl").montant;
    assert.ok(reste > 0);
    assert.deepEqual([complementaire.statut, complementaire.motif],
      [leCumul.REDUITE, "depassement"]);
    proche(complementaire.reduction, Math.min(complementaire.montant, reste));
  }
  // Le notaire libéral : pas de complémentaire, même sous le seuil.
  for (const [, complementaire] of servies(enCumul(1960, 62.25, liberale("notaire"),
    { age: 62.5, fin: 64, affiliation: "notaire", niveau_salaire: 0.3 }), "cprn_complementaire")) {
    assert.deepEqual([complementaire.statut, complementaire.motif],
      [leCumul.NON_DUE, "notaire_liberal"]);
    proche(complementaire.reduction, complementaire.montant);
  }
  // La première pension de 2028 : les complémentaires se partagent ce qui reste.
  const longue = enCumul(1968, 60, [["contractuel_public", 17], ["medecin_liberal", 35]],
    { age: 61, fin: 64, affiliation: "salarie_prive_non_cadre", niveau_salaire: 0.45 });
  const reduites = longue.tranches.filter(
    (t) => pension(t, "regime_general").statut === leCumul.REDUITE);
  assert.ok(reduites.length > 0);
  for (const tranche of reduites) {
    const complementaires = ["ircantec", "carmf_complementaire"].map((r) => pension(tranche, r));
    const total = complementaires.reduce((somme, p) => somme + p.montant, 0.0);
    const reste = tranche.revenu * leCumul.assietteCsg(tranche.debut.annee)
      - pension(tranche, "regime_general").montant - pension(tranche, "cnavpl").montant;
    assert.ok(reste > 0 && reste < total);
    for (const complementaire of complementaires) {
      assert.deepEqual([complementaire.statut, complementaire.regle],
        [leCumul.REDUITE, leCumul.RCI_2027]);
      proche(complementaire.reduction, reste * complementaire.montant / total);
    }
  }
});

/**
 * La base de l'artisan, du commerçant et du libéral que le dépassement
 * suspend ne l'est que les mois qu'il épuise (D. 634-11-5, D. 643-10-2) : le
 * rapport du dépassement de l'année à la pension nette, arrondi à l'entier
 * inférieur, borné aux mois de l'activité, au moins un pour l'artisan, placé
 * à la fin de l'année ; la complémentaire « pour la même durée » la suit,
 * celle de la CARMF perd ce que ces mois n'absorbent pas ; le libéral d'avant
 * 2011 a le plafond de l'année pour seuil ; le libéral tout en points ne
 * cumule entièrement qu'avec la durée de L. 351-1. Rejoue les tests de la
 * suspension (test_emploi_retraite.py), la pension prêtée comme l'exemple de
 * la caisse la pose.
 */
test("la base des non-salariés n'est suspendue que les mois que le dépassement épuise", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const moteur = simulateur.scenarioActuel;
  const plafond = (annee) => simulateur.macro.plafond_securite_sociale.valeur(annee);
  const parcours = (naissance, depart, metiers, activite) => simulateur.carriereParcours({
    annee_naissance: naissance, sexe: "F", jour_naissance: 15, age_liquidation: depart,
    metiers: metiers.map(([affiliation, age]) => ({ affiliation, age_debut: age,
      niveau_salaire: 1 })),
    emploi_retraite: { employeur: "autre", niveau_salaire: 1, ...activite },
  });
  const pretee = (naissance, depart, metiers, activite, pensions, revenus) => {
    const carriere = parcours(naissance, depart, metiers, activite);
    const copie = Object.assign(Object.create(Object.getPrototypeOf(carriere)), carriere, {
      lignes_apres_depart: carriere.lignes_apres_depart.map((ligne) => Object.assign(
        Object.create(Object.getPrototypeOf(ligne)), ligne,
        { revenu: revenus[ligne.annee] ?? ligne.revenu })),
    });
    return leCumul.cumuler(moteur, copie, moteur.calculer(copie), () => [{ ...pensions }, 0.0],
      simulateur.parametres.annee_courante);
  };
  const parMois = (cumul, regime) => {
    const sorts = new Map();
    for (const tranche of cumul.tranches) {
      const pension = tranche.par_regime.find((p) => p.regime === regime);
      if (pension === undefined) continue;
      for (let k = 0; k < tranche.mois; k += 1) {
        sorts.set(tranche.debut.rang + k, [pension.statut, pension.motif, pension.reduction]);
      }
    }
    return sorts;
  };
  const suspendus = (sorts) => [...sorts].filter(([, sort]) => sort[0] === leCumul.SUSPENDUE)
    .map(([rangDuMois]) => DateMois.depuisRang(rangDuMois).mois);
  const derniers = (nombre) => Array.from({ length: nombre }, (_, k) => 13 - nombre + k);
  const hors = [leCumul.PLAFONNEE, leCumul.HORS_DES_MOIS_SUSPENDUS, 0.0];
  // L'artisane partie en 2008, toute l'année 2010 : cinq mois, un, douze.
  for (const [revenu, nombre] of [[22010, 5], [17610, 1], [40000, 12]]) {
    const cumul = pretee(1948, 60 + 4 / 12, [["artisan", 30]],
      { age: 61 + 11 / 12, fin: 62 + 11 / 12, affiliation: "artisan" },
      { rsi: 12000, rco_artisans: 3000 }, { 2010: revenu });
    const base = parMois(cumul, "rsi");
    const complementaire = parMois(cumul, "rco_artisans");
    assert.equal(base.size, 12);
    assert.deepEqual(suspendus(base), derniers(nombre));
    assert.deepEqual(suspendus(complementaire), derniers(nombre));
    for (const [rangDuMois, sort] of base) {
      if (sort[0] === leCumul.SUSPENDUE) continue;
      assert.deepEqual(sort, hors);
      assert.deepEqual(complementaire.get(rangDuMois), hors);
    }
  }
  const liberale = (metier) => [["salarie_prive_non_cadre", 26], [metier, 30]];
  // La dentiste partie en 2012, toute l'année 2013 : trois mois, aucun.
  for (const [depassement, nombre] of [[1400, 3], [400, 0]]) {
    const cumul = pretee(1951, 61.5, liberale("chirurgien_dentiste_ou_sage_femme"),
      { age: 61 + 11 / 12, fin: 62 + 11 / 12, affiliation: "chirurgien_dentiste_ou_sage_femme" },
      { cnavpl: 6000, carcdsf_complementaire: 12000 }, { 2013: plafond(2013) + depassement });
    assert.deepEqual(suspendus(parMois(cumul, "cnavpl")), derniers(nombre));
    assert.deepEqual(suspendus(parMois(cumul, "carcdsf_complementaire")), derniers(nombre));
  }
  // Le médecin parti en 2012 : quatre mois de base, 270 € de complémentaire.
  const medecin = pretee(1951, 61.5, liberale("medecin_liberal"),
    { age: 61 + 11 / 12, fin: 62 + 11 / 12, affiliation: "medecin_liberal" },
    { cnavpl: 6000, carmf_complementaire: 12000 }, { 2013: plafond(2013) + 2270 });
  assert.deepEqual(suspendus(parMois(medecin, "cnavpl")), derniers(4));
  const carmf = [...parMois(medecin, "carmf_complementaire").values()];
  assert.ok(carmf.every(([statut, motif]) => statut === leCumul.REDUITE && motif === "depassement"));
  assert.ok(Math.abs(carmf.reduce((somme, sort) => somme + sort[2], 0.0) - 270) < 1e-9);
  // Le médecin parti en 2008, de juillet à décembre 2009 : le plafond de l'année.
  for (const [part, statut] of [[0.7, leCumul.PLAFONNEE], [1.2, leCumul.SUSPENDUE]]) {
    const sorts = [...parMois(pretee(1946, 62, liberale("medecin_liberal"),
      { age: 63 + 5 / 12, fin: 63 + 11 / 12, affiliation: "medecin_liberal" },
      { cnavpl: 6000 }, { 2009: part * plafond(2009) }), "cnavpl").values()];
    assert.equal(sorts.length, 6);
    assert.ok(sorts.every((sort) => sort[0] === statut));
  }
  // Le médecin seulement libéral : la durée de L. 351-1, à 144 trimestres, puis à 168.
  for (const [debut, depart, integral] of [[26, 62, false], [21, 63, true]]) {
    const cumul = simulateur.echeancier(parcours(1954, depart, [["medecin_liberal", debut]],
      { age: depart + 1, fin: depart + 2.5, affiliation: "medecin_liberal", niveau_salaire: 3 }))
      .auDepart.cumul;
    const statuts = new Set(cumul.tranches.map(
      (t) => t.par_regime.find((p) => p.regime === "cnavpl").statut));
    assert.deepEqual([...statuts], [integral ? leCumul.INTEGRAL : leCumul.REDUITE]);
    assert.equal(cumul.integral_depuis?.rang ?? null, integral ? cumul.debut.rang : null);
  }
});

/**
 * La pension militaire et la pension d'invalidité de la première pension de
 * 2027 : le C du III de L. 161-22 les laisse se cumuler entièrement
 * (L. 161-22-1-2, 4° et 5°), et L. 86 du code des pensions, rédaction du 31
 * décembre 2025, ne plafonne la pension militaire — au tiers de son montant et
 * à la moitié du minimum garanti — que devant un employeur public, sauf le
 * non-officier de moins de vingt-cinq ans de services et la limite d'âge du
 * grade atteinte. Rejoue les tests de la pension militaire de 2027
 * (test_emploi_retraite.py).
 */
test("la pension militaire de 2027 se cumule entièrement, plafonnée devant l'employeur public", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const moteur = simulateur.scenarioActuel;
  const parcours = (naissance, depart, metiers, activite, plus = {}) => simulateur.carriereParcours({
    annee_naissance: naissance, sexe: "F", jour_naissance: 15, age_liquidation: depart,
    metiers: metiers.map(([affiliation, age]) => ({ affiliation, age_debut: age,
      niveau_salaire: 1 })),
    emploi_retraite: { employeur: "autre", niveau_salaire: 1, ...activite }, ...plus,
  });
  const pretee = (naissance, depart, metiers, activite, pensions, revenus) => {
    const carriere = parcours(naissance, depart, metiers, activite);
    const copie = Object.assign(Object.create(Object.getPrototypeOf(carriere)), carriere, {
      lignes_apres_depart: carriere.lignes_apres_depart.map((ligne) => Object.assign(
        Object.create(Object.getPrototypeOf(ligne)), ligne,
        { revenu: revenus[ligne.annee] ?? ligne.revenu })),
    });
    return leCumul.cumuler(moteur, copie, moteur.calculer(copie), () => [{ ...pensions }, 0.0],
      simulateur.parametres.annee_courante);
  };
  const militaire = (activite, revenus, naissance = 1982, depart = 45) => pretee(naissance,
    depart, [["militaire", 20]], activite, { fonction_publique_etat: 24000 }, revenus);
  const pension = (tranche, regime) => tranche.par_regime.find((p) => p.regime === regime);
  const sorts = (cumul, regime = "fonction_publique_etat") => [...new Set(cumul.tranches.map(
    (t) => [pension(t, regime).statut, pension(t, regime).regle, pension(t, regime).motif,
      pension(t, regime).reduction].join("/")))];
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu - attendu) < 1e-9,
    `${obtenu} contre ${attendu}`);
  const prive = { age: 46, fin: 48, affiliation: "salarie_prive_non_cadre" };
  const publique = { age: 46, fin: 48, affiliation: "contractuel_public" };
  // Salariée du privé : la pension entière, avant l'âge légal.
  assert.deepEqual(sorts(militaire(prive, { 2029: 36000 })),
    [`${leCumul.LIBRE}/${leCumul.FP_2027}/employeur_prive/0`]);
  // Payée par un employeur public, toute l'année 2029 : le tiers de la pension
  // et la moitié du minimum garanti, l'excédent déduit.
  const minimum = moteur.minimumGaranti.reference(2029)[0];
  for (const [revenu, statut, motif] of [[36000, leCumul.REDUITE, "depassement"],
    [12000, leCumul.PLAFONNEE, "sous_le_plafond"]]) {
    const tranches = militaire(publique, { 2029: revenu }).tranches
      .filter((t) => t.debut.annee === 2029);
    assert.equal(tranches.length, 1);
    assert.equal(tranches[0].mois, 12);
    const servie = pension(tranches[0], "fonction_publique_etat");
    const plafond = servie.montant * 12 / 3 + minimum / 2;
    assert.deepEqual([servie.statut, servie.regle, servie.motif],
      [statut, leCumul.FP_2027, motif]);
    proche(servie.reduction, Math.max(0, revenu - plafond) / 12);
    proche(servie.plafond, plafond / 12);
  }
  // Vingt-quatre ans de services : le non-officier cumule entièrement.
  assert.deepEqual(sorts(militaire({ ...publique, age: 45, fin: 47 }, { 2029: 36000 }, 1983, 44)),
    [`${leCumul.LIBRE}/${leCumul.FP_2027}/moins_de_vingt_cinq_ans_de_services/0`]);
  // Passé cinquante-huit ans, la limite du sous-officier de gendarmerie, que le
  // modèle prête au non-officier (fiche limite_age_militaires).
  const fevrier2040 = new DateMois(2040, 2).rang;
  const agee = militaire({ ...publique, age: 57.5, fin: 59 }, { 2039: 15000, 2040: 36000 });
  for (const tranche of agee.tranches) {
    const servie = pension(tranche, "fonction_publique_etat");
    if (tranche.debut.rang >= fevrier2040) {
      assert.deepEqual([servie.statut, servie.motif, servie.reduction],
        [leCumul.LIBRE, "limite_d_age", 0]);
    } else {
      assert.ok(tranche.fin.rang <= fevrier2040);
      assert.ok([leCumul.REDUITE, leCumul.PLAFONNEE].includes(servie.statut), servie.statut);
    }
  }
  // Partie en février 2026 : la règle de 2015, que rien ne déplace.
  assert.deepEqual(sorts(militaire(prive, { 2028: 36000 }, 1981))
    .map((sort) => sort.split("/").slice(0, 3).join("/")),
  [`${leCumul.LIBRE}/${leCumul.FP_2015}/employeur_prive`]);
  // L'ancienne militaire en carrière longue : la réduction d'avant l'âge légal
  // va toute à la pension du régime général, 5 000 € par an dont la CSG retient
  // 98,25 %.
  const mixte = pretee(1968, 62, [["militaire", 18], ["salarie_prive_non_cadre", 43]],
    { age: 62.25, fin: 64, affiliation: "salarie_prive_non_cadre" },
    { fonction_publique_etat: 24000, regime_general: 12000 }, { 2031: 5000 });
  const reduites = mixte.tranches.filter((t) => t.debut.annee === 2031
    && pension(t, "regime_general").statut === leCumul.REDUITE);
  assert.ok(reduites.length > 0);
  for (const tranche of reduites) {
    proche(pension(tranche, "regime_general").reduction, 5000 / 12 * 0.9825);
    const servie = pension(tranche, "fonction_publique_etat");
    assert.deepEqual([servie.statut, servie.motif, servie.reduction],
      [leCumul.LIBRE, "employeur_prive", 0]);
  }
  // La fonctionnaire radiée pour invalidité en 2030, qui retravaille après 2044.
  const invalide = simulateur.echeancier(parcours(1980, 64.5,
    [["fonctionnaire_etat", 22], ["salarie_prive_non_cadre", 50]],
    { age: 65, fin: 66, affiliation: "salarie_prive_non_cadre" },
    { invalidite: { radiation: { age: 50, imputable: false, taux: 70 } } })).auDepart.cumul;
  assert.deepEqual(sorts(invalide),
    [`${leCumul.LIBRE}/${leCumul.FP_2027}/pension_d_invalidite/0`]);
  assert.deepEqual([...new Set(invalide.tranches.map(
    (t) => pension(t, "regime_general").regle))], [leCumul.AGES_2027]);
});

/**
 * Le plafond des primes du RAFP : « dans la limite de 20 % du traitement
 * indiciaire brut total » (décret n° 2004-569, art. 2). Deux agentes au même
 * traitement, primes au plafond pour l'une, au-delà pour l'autre : même
 * retraite additionnelle, même compartiment de capitalisation. Rejoue
 * `test_les_primes_au_dela_du_plafond_ne_cotisent_pas_au_rafp`.
 */
test("les primes cotisent au RAFP dans la limite de 20 % du traitement", () => {
  const contexte = new Contexte(paquet);
  const simulateur = contexte.simulateur();
  const periode = simulateur.catalogue.obtenir("rafp").deLAnnee(2026)[0];
  assert.ok(Math.abs(periode.plafond_primes_traitement - 0.20) < 1e-12);
  assert.ok(Math.abs(periode.partDuRevenu(40000, 0.10) - 4000) < 1e-6);
  assert.ok(Math.abs(periode.partDuRevenu(40000, 0.25) - 6000) < 1e-6);

  const profil = {
    annee_naissance: 1975, sexe: "F", affiliation: "fonctionnaire_etat",
    age_debut: 23, age_liquidation: 64,
  };
  const retraiteAdditionnelle = (niveau, primes) => {
    const resultat = simulateur.simuler(simulateur.carriereSimple({
      ...profil, niveau_salaire: niveau, part_primes: primes,
    }));
    const pension = resultat.actuel.pensions_par_regime.find((p) => p.regime === "rafp");
    return [pension.montant, resultat.notionnel_retroactif.capital_capitalisation];
  };
  const [pension, capital] = retraiteAdditionnelle(0.9, 1 / 6);
  const [pensionAuDela, capitalAuDela] = retraiteAdditionnelle(1.0, 0.25);
  assert.ok(pension > 0 && capital > 0);
  assert.ok(Math.abs(pensionAuDela / pension - 1) < 1e-9, `${pensionAuDela} ≠ ${pension}`);
  assert.ok(Math.abs(capitalAuDela / capital - 1) < 1e-9, `${capitalAuDela} ≠ ${capital}`);
});

test("les adresses des pages parties rendent celles qui les ont remplacées", () => {
  // « Cumul versé » et « Sources » ne sont plus des pages (23 septembre
  // 2026) ; leurs adresses, que le site parent et des partages portent,
  // rendent les résultats du simulateur et la page Méthode et sources. Le
  // modèle Python le tient de son côté ; ici, le portage fait de même.
  const contexte = new Contexte(paquet);
  const carriere = { naissance: "1975-01-01", debut: "1996-01-01",
    liquidation: "2039-01-01", statut: "salarie_prive_non_cadre" };
  assert.deepEqual(rendre(contexte, "/donnees", {}), rendre(contexte, "/methode", {}));
  const cumul = rendre(contexte, "/trajectoire", carriere);
  assert.deepEqual(cumul, rendre(contexte, "/simuler", carriere));
  assert.match(cumul[1], /<details class="section" id="cumul">/);
});

/**
 * Les points gratuits de la RCO agricole : cent par année de chef d'avant
 * 2003, dans la limite de 37,5 ans moins les années de RCO (D. 732-154), au
 * taux plein — par la durée avant septembre 2023, par la durée ou l'âge depuis.
 * Même arithmétique que `test_le_chef_d_exploitation_recoit_ses_points_gratuits_de_rco`.
 */
test("le chef d'exploitation reçoit ses points gratuits de RCO", () => {
  const contexte = new Contexte(paquet);
  const simulateur = contexte.simulateur();
  const scenario = simulateur.scenarioActuel;
  // Des chefs nés le 1er janvier, qui partent au 1er janvier de l'année dite.
  const chef = (naissance, debut, depart) => simulateur.carriereSimple({
    annee_naissance: naissance, sexe: "H", affiliation: "exploitant_agricole",
    age_debut: debut, age_liquidation: depart, niveau_salaire: 0.5,
    jour_naissance: 1,
  });
  const rco = (resultat) => [
    resultat.pensions_par_regime.find((p) => p.regime === "msa_rco") ?? null,
    resultat.avantages_appliques.find((a) => a.code === "points_gratuits_rco") ?? null,
  ];

  const carriere = chef(1955, 20, 64);
  const resultat = scenario.calculer(carriere);
  const [pension, ligne] = rco(resultat);
  assert.ok(pension.detail.includes("(dont 2,150.00 points gratuits)"), pension.detail);
  const sansPoints = scenario.calculer(carriere, false, true, true, true, false);
  const [sans] = rco(sansPoints);
  assert.ok(!sans.detail.includes("gratuits"));
  // Le complément différentiel de la RCO s'ajoute aux points, et comble ce que
  // les points gratuits ne donnent plus : il se retire des deux côtés.
  const pointsSeuls = (calcul, pensionRco) => pensionRco.montant
    - calcul.avantages_appliques.filter((a) => a.code === "complement_differentiel_rco")
      .reduce((s, a) => s + a.montant, 0);
  assert.ok(Math.abs(ligne.montant
    - (pointsSeuls(resultat, pension) - pointsSeuls(sansPoints, sans))) < 1e-6);
  const somme = resultat.avantages_appliques.reduce((s, a) => s + a.montant, 0);
  assert.ok(Math.abs(resultat.pension_annuelle - resultat.total_contributif - somme) < 1e-6);
  const [contributif] = rco(scenario.calculer(carriere, false, false));
  assert.ok(Math.abs(contributif.montant - pointsSeuls(sansPoints, sans)) < 1e-9);

  const [depart2003] = rco(scenario.calculer(chef(1939, 20, 64)));
  assert.ok(depart2003.detail.startsWith("3,750.00 points"), depart2003.detail);
  const [parAge] = rco(scenario.calculer(chef(1958, 30, 67)));
  assert.ok(parAge.detail.includes("(dont 1,500.00 points gratuits)"), parAge.detail);
  const [avant2023, ligneAvant2023] = rco(scenario.calculer(chef(1955, 40, 64)));
  assert.ok(!avant2023.detail.includes("gratuits") && ligneAvant2023 === null);
});

/**
 * L'Arrco des cultes : depuis 2006, pour qui perçoit une rémunération
 * individuelle (L. 921-1), sur le forfait du SMIC que la CAVIMAC applique à
 * toutes ses cotisations. Même arithmétique que
 * `test_le_ministre_du_culte_remunere_cotise_a_l_arrco_sur_le_forfait`.
 */
test("le ministre du culte rémunéré cotise à l'Arrco sur le forfait", () => {
  const contexte = new Contexte(paquet);
  const simulateur = contexte.simulateur();
  assert.deepEqual(simulateur.affiliations.regimes("ministre_du_culte", 2005), ["cavimac"]);
  assert.deepEqual(simulateur.affiliations.regimes("ministre_du_culte", 2006),
    ["cavimac", "arrco_cultes"]);
  assert.deepEqual(simulateur.affiliations.regimes("membre_congregation", 2026), ["cavimac"]);
  // Né le 1er janvier 1961, il part le 1er janvier 2026.
  const rco = (statut, niveau) => simulateur.scenarioActuel.calculer(simulateur.carriereSimple({
    annee_naissance: 1961, sexe: "H", affiliation: statut, age_debut: 25,
    age_liquidation: 65, niveau_salaire: niveau, jour_naissance: 1,
  })).pensions_par_regime.find((p) => p.regime === "arrco_cultes") ?? null;
  assert.equal(rco("membre_congregation", 1.0), null);
  const pension = rco("ministre_du_culte", 0.5);
  assert.ok(pension.montant > 0);
  assert.ok(Math.abs(rco("ministre_du_culte", 2.0).montant - pension.montant) < 1e-9);
  // Vingt ans de 1 820 heures au SMIC de chaque mois, au taux de la tranche 1
  // sur le taux d'appel et le salaire de référence de l'année : 1 355,82
  // points, posés à la main (note `130/2026-11-03-base-des-cultes-au-smic-du-mois.md`) ;
  // 1 348,24 au SMIC de janvier.
  assert.ok(pension.detail.startsWith("1,355.82 points"), pension.detail);
});

/**
 * Le salaire annuel moyen de la CAVIMAC est fait du forfait du SMIC, « une base
 * SMIC pour tous les assurés cultuels » : le revenu déclaré n'y entre pas. Même
 * arithmétique que `test_le_salaire_de_reference_des_cultes_est_fait_du_forfait`.
 */
test("le salaire de référence des cultes est fait du forfait", () => {
  const contexte = new Contexte(paquet);
  const simulateur = contexte.simulateur();
  const cavimac = (statut, niveau) => simulateur.scenarioActuel.calculer(
    simulateur.carriereSimple({
      annee_naissance: 1965, sexe: "H", affiliation: statut, age_debut: 25,
      age_liquidation: 65, niveau_salaire: niveau,
    }),
  ).pensions_par_regime.find((p) => p.regime === "cavimac");
  const reference = cavimac("ministre_du_culte", 1.0);
  for (const [statut, niveau] of [["ministre_du_culte", 0.3], ["ministre_du_culte", 1.5],
    ["membre_congregation", 2.0]]) {
    assert.ok(Math.abs(cavimac(statut, niveau).montant - reference.montant) < 1e-9);
  }
});

/**
 * Le portage de `test_les_quotients_projetes_remplacent_la_loi_aux_annees_projetees`
 * (tests/test_donnees.py) : de 2026 à 2125, la table de l'INSEE, âge par âge ;
 * au-delà, celle de 2125 ; en 2025, la loi.
 */
test("les quotients projetés de l'INSEE remplacent la loi aux années projetées", () => {
  const mortalite = new DonneesMortalite(paquet);
  const projetes = paquet.quotients_projetes;
  assert.deepEqual(mortalite.anneesProjetees, [2026, 2125]);
  for (const [annee, sexe, age] of [[2026, "F", 64], [2050, "H", 70], [2125, "F", 95]]) {
    assert.equal(mortalite.survieAnnuelle(age, annee, sexe),
      1 - projetes[`${annee}|${sexe}`][String(age)], `${annee} ${sexe} ${age}`);
  }
  assert.equal(mortalite.survieAnnuelle(90, 2140, "H"), 1 - projetes["2125|H"]["90"]);
  assert.equal(mortalite.survieAnnuelle(70, 2025, "H"), mortalite.loi(2025, "H").survie(70, 1));
});

/**
 * Le portage de `test_les_variantes_ne_changent_que_les_annees_projetees`
 * (tests/test_donnees.py) : les quotients des hypothèses d'espérance de vie
 * basse et haute, refaits des écarts que le paquet porte, sont ceux des
 * fichiers de données au bit près ; l'observé et 2025 restent ceux de la
 * centrale ; une hypothèse inconnue est refusée.
 */
test("les variantes d'espérance de vie se refont au bit près", () => {
  const centrale = new DonneesMortalite(paquet);
  for (const hypothese of ["basse", "haute"]) {
    const variante = new DonneesMortalite(paquet, undefined, hypothese);
    assert.deepEqual(variante.anneesProjetees, [2026, 2125]);
    const lignes = readFileSync(
      join(RACINE, "data", "reference", "mortalite", `quotients_projetes_${hypothese}.csv`), "utf8")
      .split("\n").filter((ligne) => ligne && !ligne.startsWith("#")).slice(1);
    assert.equal(lignes.length, 24200);
    for (const ligne of lignes) {
      const [annee, sexe, age, qx] = ligne.split(",");
      assert.equal(variante.survieAnnuelle(Number(age), Number(annee), sexe), 1 - Number(qx), ligne);
    }
    for (const [age, annee, sexe] of [[70, 1990, "H"], [64, 2024, "F"], [70, 2025, "H"]]) {
      assert.equal(variante.survieAnnuelle(age, annee, sexe), centrale.survieAnnuelle(age, annee, sexe));
    }
  }
  assert.throws(() => new DonneesMortalite(paquet, undefined, "moyenne"), /inconnue/);
});

test("le préfinancement du diviseur se rend sur la pension servie", () => {
  // Le portage de `test_le_prefinancement_du_diviseur_se_rend_sur_la_pension_servie`
  // (tests/test_moteur.py) : sous ν, la pension servie se revalorise au taux du
  // compte divisé par 1 + ν, comme la pension suédoise à 1,6 %.
  const contexte = new Contexte(paquet);
  const sans = contexte.simulateur({ ...PARAMETRES_DEFAUT }).revalorisationServie;
  const avec = contexte.simulateur(
    { ...PARAMETRES_DEFAUT, taux_anticipe_conversion: 0.016 }).revalorisationServie;
  for (const [liquidation, annee] of [[2000, 2001], [2010, 2025], [1990, 2026]]) {
    const attendu = sans.coefficient(liquidation, annee) / 1.016 ** (annee - liquidation);
    assert.ok(Math.abs(avec.coefficient(liquidation, annee) / attendu - 1) < 1e-12,
      `${liquidation} → ${annee} : ${avec.coefficient(liquidation, annee)} contre ${attendu}`);
  }
  assert.equal(avec.coefficient(2010, 2010), 1);
});

/**
 * Le portage de `test_la_moyenne_suit_la_version_de_la_date_d_effet`
 * (tests/test_salaire_annuel_moyen.py) : chaque version de la fiche
 * `salaire_annuel_moyen`, sur les mêmes quatre années.
 */
test("le salaire annuel moyen suit la version de sa date d'effet", () => {
  const valeurs = [[1960, 1000.0], [1961, 4000.0], [1962, 3000.0], [1963, 500.0]];
  const trimestres = new Map([[1960, [4, 0]], [1961, [2, 2]], [1962, [4, 0]], [1963, [0, 0]]]);
  const validantes = new Set([1960, 1961, 1962]);
  const regle = (parametres = {}) => ({
    selection: "meilleures", avant_la_liquidation: false, calcul: "annuel",
    trimestres_comptes: "cotises_et_assimiles", annees_assimilees_exclues: false,
    annees_sans_trimestre: "retenues", ...parametres,
  });
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu - attendu) < 1e-9,
    `${obtenu} contre ${attendu}`);
  proche(moyenneSelonLaRegle(regle({ annees_sans_trimestre: "exclues" }), valeurs,
    trimestres, validantes, 10, 9999), 8000 / 3);
  proche(moyenneSelonLaRegle(regle(), valeurs, trimestres, validantes, 10, 9999), 8500 / 4);
  assert.equal(moyenneSelonLaRegle(regle(), valeurs, trimestres, validantes, 2, 9999), 3500);
  proche(moyenneSelonLaRegle(regle({ calcul: "trimestriel" }), valeurs, trimestres,
    validantes, 10, 9999), 8500 * 4 / 12);
  const sansLesAssimilees = regle({
    selection: "dernieres", calcul: "trimestriel", trimestres_comptes: "cotises",
    annees_assimilees_exclues: true,
  });
  proche(moyenneSelonLaRegle(sansLesAssimilees, valeurs, trimestres, validantes, 2, 1963),
    2000);
  proche(moyenneSelonLaRegle({ ...sansLesAssimilees, avant_la_liquidation: true }, valeurs,
    trimestres, validantes, 2, 1963), 3500);
});

/**
 * Le portage de `test_avant_juillet_1948_les_trimestres_d_apres_soixante_ans_completent_les_dix_annees`
 * et de `test_avant_juillet_1948_les_annees_de_periodes_assimilees_entrent_en_compte`
 * (tests/test_salaire_annuel_moyen.py) : le décret n° 45-0179, article 74,
 * §§ 3 et 4, rédaction d'origine.
 */
test("avant juillet 1948, les années d'après soixante ans complètent la moyenne", () => {
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu - attendu) < 1e-9,
    `${obtenu} contre ${attendu}`);
  const regle = {
    selection: "dernieres", avant_la_liquidation: false, calcul: "trimestriel",
    trimestres_comptes: "cotises", annees_assimilees_exclues: false,
    annees_sans_trimestre: "retenues", apres_soixante_ans_a_defaut: true,
  };
  const valeurs = [[1937, 2000.0], [1938, 3000.0], [1940, 1000.0], [1941, 4000.0],
    [1942, 5000.0], [1943, 9000.0]];
  const pleines = new Map(valeurs.map(([annee]) => [annee, [4, 0]]));
  const toutes = new Set(valeurs.map(([annee]) => annee));
  proche(moyenneSelonLaRegle(regle, valeurs, pleines, toutes, 5, 1940), 15000 * 4 / 20);
  proche(moyenneSelonLaRegle(regle, valeurs, pleines, toutes, 2, 1940), 5000 * 4 / 8);
  const quatre = [[1960, 1000.0], [1961, 4000.0], [1962, 3000.0], [1963, 500.0]];
  const trimestres = new Map([[1960, [4, 0]], [1961, [2, 2]], [1962, [4, 0]], [1963, [0, 0]]]);
  const validantes = new Set([1960, 1961, 1962]);
  proche(moyenneSelonLaRegle(regle, quatre, trimestres, validantes, 2, 1963), 7000 * 4 / 6);
  proche(moyenneSelonLaRegle({ ...regle, annees_assimilees_exclues: true }, quatre,
    trimestres, validantes, 2, 1963), 4000 * 4 / 8);
  // Le portage de `test_avant_juillet_1948_le_complement_se_mesure_aux_trimestres_d_avant_soixante_ans`.
  const cinq = [[1938, 3000.0], [1940, 500.0], [1941, 4000.0], [1942, 5000.0], [1943, 9000.0]];
  const parAnnee = new Map([[1938, [4, 0]], [1940, [0, 0]], [1941, [4, 0]], [1942, [4, 0]],
    [1943, [4, 0]]]);
  const valides = new Set([1938, 1941, 1942, 1943]);
  proche(moyenneSelonLaRegle(regle, cinq, parAnnee, valides, 10, 1940, 40), 3000);
  proche(moyenneSelonLaRegle(regle, cinq, parAnnee, valides, 10, 1940, 32), 12000 * 4 / 12);
  const moities = Array.from({ length: 10 }, (_, rang) => [1930 + rang, 1000.0]);
  const deux = new Map([...moities.map(([annee]) => [annee, [2, 0]]),
    [1941, [4, 0]], [1942, [4, 0]], [1943, [4, 0]]]);
  proche(moyenneSelonLaRegle(regle, [...moities, ...cinq.slice(2)], deux,
    new Set(deux.keys()), 10, 1940), 28000 * 4 / 32);
});

/**
 * Le portage de `test_depuis_juillet_1948_les_trimestres_d_apres_soixante_ans_completent_ceux_d_avant`,
 * de `test_depuis_juillet_1948_le_complement_n_est_pas_un_choix`, de
 * `test_depuis_juillet_1948_le_complement_se_prend_par_annees_civiles` et de
 * `test_le_complement_d_apres_soixante_ans_vaut_pour_les_pensions_de_juillet_1948_a_1972`
 * (tests/test_salaire_annuel_moyen.py) : le décret n° 49-328 du 7 mars 1949,
 * article 74, § 6 (Journal officiel du 12 mars 1949, p. 2558), par la version
 * de la fiche que le moteur lit à la date d'effet. Né le 1er janvier 1887,
 * pension au 1er janvier 1955, en francs revalorisés.
 */
test("depuis juillet 1948, les trimestres d'après soixante ans complètent ceux d'avant", () => {
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu - attendu) < 1e-6,
    `${obtenu} contre ${attendu}`);
  const fiches = new Contexte(paquet).simulateur().scenarioActuel.fichesDatees;
  const regle = (jour) => fiches.regle("salaire_annuel_moyen", jour);
  const annees = (debut, fin, salaire) => Array.from({ length: fin - debut + 1 },
    (_, rang) => [debut + rang, salaire]);
  const moyenne = (valeurs, moities = []) => moyenneSelonLaRegle(regle("1955-01-01"), valeurs,
    new Map(valeurs.map(([annee]) => [annee, [moities.includes(annee) ? 2 : 4, 0]])),
    new Set(valeurs.map(([annee]) => annee)), 10, 1947);
  // Vingt-quatre trimestres avant soixante ans, complétés par les seize
  // premiers d'après : (6 × 100 000 + 4 × 225 000) / 10, et non les 128 000 F
  // des quarante d'avant l'entrée en jouissance.
  const exemple = [...annees(1941, 1946, 100000.0), ...annees(1947, 1950, 225000.0),
    ...annees(1951, 1954, 45000.0)];
  proche(moyenne(exemple), 150000);
  // Quarante trimestres avant soixante ans : rien ne se complète.
  proche(moyenne([...annees(1937, 1940, 100000.0), ...exemple]), 128000);
  // Le complément n'est pas un choix : (6 × 100 000 + 4 × 40 000) / 10, et
  // non les 100 000 F des vingt-quatre trimestres seuls.
  proche(moyenne([...annees(1941, 1946, 100000.0), ...annees(1947, 1954, 40000.0)]), 76000);
  // Par années civiles entières : 1949 entre pour ses quatre trimestres, où
  // le texte n'en prend que deux (150 000 F).
  proche(moyenne([[1939, 50000.0], ...annees(1940, 1946, 100000.0), [1947, 300000.0],
    [1948, 300000.0], [1949, 180000.0], ...annees(1950, 1954, 60000.0)], [1939]),
  1530000 * 4 / 42);
  // La veille, le jour même, la dernière pension de 1972, la première de 1973.
  assert.equal(regle("1948-06-30").apres_soixante_ans_a_defaut, true);
  assert.equal(regle("1948-06-30").avant_la_liquidation, false);
  for (const jour of ["1948-07-01", "1955-01-01", "1972-12-31"]) {
    assert.equal(regle(jour).apres_soixante_ans_a_defaut, true, jour);
    assert.equal(regle(jour).avant_la_liquidation, true, jour);
    assert.equal(regle(jour).annees_assimilees_exclues, true, jour);
  }
  assert.equal(regle("1973-01-01").selection, "meilleures");
  assert.ok(!regle("1973-01-01").apres_soixante_ans_a_defaut);
});

/**
 * Le portage de `test_une_pension_de_1960_complete_ses_douze_trimestres_d_avant_soixante_ans`
 * et de `test_le_salarie_agricole_de_1960_ne_complete_pas_ses_trimestres_d_avant_soixante_ans`
 * (tests/test_salaire_annuel_moyen.py) : né en 1890, parti à soixante-dix
 * ans, douze trimestres avant soixante ans. Le régime général les complète
 * (article 74, § 6) : 298 525 F ; le salarié agricole choisit, sans
 * complément, entre 200 416,67 F et 269 750 F (décret du 30 octobre 1935,
 * article 8, § 1er, rédaction du décret n° 51-727 du 6 juin 1951).
 */
test("en 1960, le salarié agricole ne complète pas ses trimestres d'avant soixante ans", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const francs = (montant) => montant / 655.957;
  const lignes = [[1947, 1949, 50000], [1950, 1956, 200000], [1957, 1959, 100000]]
    .flatMap(([debut, fin, salaire]) => Array.from({ length: fin - debut + 1 },
      (_, rang) => [debut + rang, francs(salaire)]));
  const sam = (code, affiliation) => {
    const carriere = new Carriere({
      annee_naissance: 1890, sexe: "H", age_liquidation: 70, jour_naissance: 1,
      lignes: lignes.map(([annee, revenu]) => new AnneeCarriere({
        annee, revenu, affiliation, trimestres_valides: 4 })),
    });
    assert.equal(carriere.anneeLiquidation, 1960);
    const periode = simulateur.catalogue.obtenir(code).aLaDate(dateDEffet(carriere));
    return salaireDeReference(simulateur.scenarioActuel, code, carriere, periode, 1960, true,
      1890);
  };
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu / attendu - 1) < 1e-6,
    `${obtenu} contre ${attendu}`);
  proche(sam("regime_general", "salarie_prive_non_cadre"), francs(298525));
  proche(sam("msa_salaries", "salarie_agricole"), francs(269750));
});

/**
 * Le portage de `test_l_assiette_de_l_avpf_est_celle_de_la_cnav` et de
 * `test_la_colonne_de_revalorisation_est_celle_de_la_date_d_effet`
 * (tests/test_salaire_annuel_moyen.py).
 */
test("l'assiette de l'AVPF et la colonne de revalorisation sont celles de la Cnav", () => {
  const macro = new DonneesMacro(paquet);
  // Relatif : l'assiette s'écrit à six décimales dans le fichier de la Cnav.
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu / attendu - 1) < 1e-8,
    `${obtenu} contre ${attendu}`);
  assert.equal(macro.revenuAvpf(1971), 0);
  proche(macro.revenuAvpf(1972), 6 * 667.32 / 6.55957);
  proche(macro.revenuAvpf(2021), 12 * 1715.35);
  proche(macro.revenuAvpf(2026), 12 * 2031.38);
  proche(macro.revenuAvpf(2027), 12 * 2080.39);
  proche(macro.revenuAvpf(2028), 2028 * 12.51);
  // 2026 a trois SMIC : 12,02 € en janvier, 12,31 € en juin, 12,51 € en décembre.
  proche(macro.smicAnnuel(2026), 1820 * (5 * 12.02 + 6 * 12.31 + 12.51) / 12);
  proche(macro.smicAnnuel(2027), 1820 * 12.51);
  assert.equal(macro.smicHoraireAu1erJuillet(2026), 12.31);
  assert.equal(macro.smicHoraireAu1erJuillet(2022), 10.85);
  const lu = (depart, arrivee, mois) => macro.coefficientRevalorisationPorteeAuCompte(
    depart, arrivee, mois);
  proche(lu(1970, 1990, 1), 5.629);
  proche(lu(1947, 1949, 6), 1.6);
  proche(lu(1990, 2013, 5), 1.431);
  assert.equal(lu(1954, 1955, 2), 1);
});

/**
 * Le portage des coefficients de `test_apres_1948_les_cotisations_d_avant_1945_suivent_la_colonne_de_la_cnav`
 * et de `test_les_salaires_des_assurances_sociales_entrent_au_salaire_annuel_moyen`
 * (tests/test_salaire_annuel_moyen.py) : la circulaire n° 151 du 5 août 1946
 * et les colonnes de la Cnav sur les cotisations, recopiées à la main.
 */
test("les salaires des assurances sociales suivent les coefficients de leurs cotisations", () => {
  const macro = new DonneesMacro(paquet);
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu / attendu - 1) < 1e-6,
    `${obtenu} contre ${attendu}`);
  const lu = (depart, arrivee, circulaire) => macro.coefficientDesAssurancesSociales(
    depart, arrivee, 1, circulaire);
  proche(lu(1935, 1948, 3), 3);
  proche(lu(1942, 1948, 2), 2);
  proche(lu(1944, 1948, 1), 1);
  proche(lu(1938, 1950, 3), 263.75 * 3 / 37.5);
  proche(lu(1944, 1950, 1), 83.75 / 18.75);
  proche(lu(1930, 2026, 3), 64805.725 * 3 / 75);
  // La colonne en vigueur au mois de l'effet : l'arrêté du 18 avril 1957
  // jusqu'en mars 1958, celui du 14 avril 1958 dès avril.
  proche(macro.coefficientDesAssurancesSociales(1938, 1958, 3, 3), 533.125 * 3 / 37.5);
  proche(macro.coefficientDesAssurancesSociales(1938, 1958, 4, 3), 573.125 * 3 / 37.5);
  assert.equal(lu(1945, 1950, 1), null);
  assert.equal(lu(1929, 1950, 3), null);
  // La version de la fiche porte les coefficients de la circulaire n° 151.
  const simulateur = new Contexte(paquet).simulateur();
  assert.deepEqual(simulateur.scenarioActuel.fichesDatees.regle("sam_annees_d_avant_1947",
    "1948-01-01").coefficients_des_cotisations, [[1930, 1941, 3], [1942, 1943, 2],
    [1944, 1944, 1]]);
});

/**
 * Le portage de `test_l_avpf_compte_avant_avril_1983` (tests/test_salaire_annuel_moyen.py) :
 * l'AVPF de 1972 à 1977 dans une pension de janvier 1983.
 */
test("l'AVPF compte avant avril 1983", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const interruptions = new Map();
  for (let annee = 1972; annee < 1978; annee += 1) interruptions.set(annee, "education_enfant");
  const resultat = simulateur.scenarioActuel.calculer(simulateur.carriereSimple({
    annee_naissance: 1918, sexe: "F", affiliation: "salarie_prive_non_cadre",
    age_debut: 50, age_liquidation: 65, niveau_salaire: 0.4, profil_carriere: "plat",
    nombre_enfants: 2, jour_naissance: 1, interruptions,
  }));
  const avpf = resultat.avantages_appliques.find((a) => a.code === "avpf");
  assert.ok(avpf && Math.abs(avpf.montant - 7.0812) < 1e-3, `${avpf?.montant}`);
});

/**
 * Le portage de `test_l_avpf_du_pere_ne_court_que_depuis_1985`
 * (tests/test_salaire_annuel_moyen.py) : le père n'a l'AVPF de droit commun que
 * depuis le 1er janvier 1985 (exposé « Parent au foyer - AVPF » de la Cnav) ; la
 * mère, depuis juillet 1972. Douze fois l'assiette mensuelle de la Cnav.
 */
test("l'AVPF du père ne court que depuis 1985", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const annees = [1978, 1979, 1984, 1985, 1990];
  const avpf = (sexe) => {
    const interruptions = new Map(annees.map((annee) => [annee, "education_enfant"]));
    const carriere = simulateur.carriereSimple({
      annee_naissance: 1950, sexe, affiliation: "salarie_prive_non_cadre", age_debut: 20,
      age_liquidation: 65, niveau_salaire: 1.0, profil_carriere: "plat", nombre_enfants: 2,
      jour_naissance: 1, interruptions,
    });
    return annees.map((annee) => carriere.lignes.find((l) => l.annee === annee).revenu_avpf);
  };
  const proches = (obtenus, attendus) => obtenus.forEach((obtenu, rang) => assert.ok(
    Math.abs(obtenu - attendus[rang]) < 1e-6, `${annees[rang]} : ${obtenu} contre ${attendus[rang]}`));
  proches(avpf("F"), [3037.699116, 3440.40234, 6767.657028, 7370.531904, 9247.173216]);
  proches(avpf("H"), [0, 0, 0, 7370.531904, 9247.173216]);
});

/**
 * Le portage des montants de `test_avant_2007_le_minimum_vieillesse_tient_en_deux_etages`
 * (tests/test_liquidation.py) : les deux étages d'avant l'ASPA, sur la table du paquet.
 */
test("avant 2007, le minimum vieillesse tient en deux étages", () => {
  const macro = new DonneesMacro(paquet);
  const minimum = new MinimumVieillesse(paquet, macro);
  const francs = (montant) => montant / 6.55957;
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu - attendu) < 1e-6,
    `${obtenu} contre ${attendu}`);
  const en1970 = minimum.deuxEtages(1970);
  for (const [pension, attendu] of [[0, 3000], [2000, 1250], [3500, 1000], [4500, 0]]) {
    const [montant, plafond] = avantLAspa(en1970, PERSONNE_SEULE, francs(pension), 0);
    proche(montant, francs(attendu));
    proche(plafond, francs(4500));
  }
  const [premier, sansPlafond] = avantLAspa(minimum.deuxEtages(1950), PERSONNE_SEULE,
    francs(100), 0);
  proche(premier, francs(350));
  assert.equal(sansPlafond, null);
  const en1990 = minimum.deuxEtages(1990);
  proche(avantLAspa(en1990, DEUX_ALLOCATAIRES, 0, 0)[0],
    francs(14990 + (63110 - 29980) / 2));
  proche(avantLAspa(en1990, COUPLE, 0, francs(30000))[0], francs(14990 + 63110 - 44990));
  assert.equal(avantLAspa(en1990, COUPLE, 0, francs(70000))[0], 0);
  assert.equal(minimum.deuxEtages(2007), null);
});

/**
 * Le portage de `test_l_aspa_d_une_personne_seule_suit_le_bareme_de_la_cnav_les_annees_que_la_table_taisait`
 * (tests/test_liquidation.py) : 2008, 2013 et 2015 au barème de la Cnav, au
 * 31 décembre, et non le montant de l'année d'avant ramené sur les prix.
 */
test("l'ASPA d'une personne seule suit le barème de la Cnav les années que la table taisait", () => {
  const minimum = new MinimumVieillesse(paquet, new DonneesMacro(paquet));
  for (const [annee, attendu] of [[2008, 7597.59], [2013, 9447.21], [2015, 9600.0]]) {
    const [montant] = minimum.plafond(annee);
    assert.ok(Math.abs(montant - attendu) < 1e-6, `${annee} : ${montant} contre ${attendu}`);
  }
});

/**
 * Le portage de `test_avant_1972_le_trimestre_se_valide_au_trimestre_de_l_avts`
 * (tests/test_salaire_annuel_moyen.py) : R. 351-9, 18 F de 1946 à 1948, puis le
 * trimestre de l'allocation aux vieux travailleurs salariés au 1er janvier.
 */
test("avant 1972, le trimestre se valide au trimestre de l'AVTS", () => {
  const macro = new DonneesMacro(paquet);
  const valides = (francs, annee) => macro.trimestresValides(francs / 6.55957, annee);
  assert.deepEqual([17.99, 18, 71.99, 72].map((f) => valides(f, 1946)), [0, 1, 3, 4]);
  assert.deepEqual([84.99, 85, 170].map((f) => valides(f, 1949)), [0, 1, 2]);
  assert.deepEqual([180.95, 723.79, 723.8].map((f) => valides(f, 1962)), [1, 3, 4]);
  assert.deepEqual([199.99, 200].map((f) => valides(f, 1963)), [0, 1]);
  assert.deepEqual([437.49, 437.5, 1749, 1750].map((f) => valides(f, 1971)), [0, 1, 3, 4]);
  assert.deepEqual([787, 788].map((f) => valides(f, 1972)), [0, 1]);
});

/**
 * Le portage de `test_avant_1946_le_trimestre_se_lit_sur_la_retenue`
 * (tests/test_salaire_annuel_moyen.py) : R. 351-9, rien avant le 1er juillet
 * 1930, 15 anciens francs de retenue par trimestre de 1936 à 1945, à 4 % puis
 * 5,5 % en 1945, et rien au-delà du plafond d'assujettissement.
 */
test("avant 1946, le trimestre se lit sur la retenue", () => {
  const macro = new DonneesMacro(paquet);
  const valides = (francs, annee, fraction = 1, assureSocial = true) =>
    macro.trimestresValides(francs / 6.55957, annee, "", fraction, assureSocial);
  assert.equal(valides(100, 1929), 0);
  assert.equal(valides(100, 1930), 2);
  assert.equal(valides(25, 1930, 0.25), 1);
  assert.deepEqual([1, 150, 150.01].map((f) => valides(f, 1933)), [4, 4, 0]);
  assert.deepEqual([3.74, 3.75, 14.99, 15].map((f) => valides(f, 1937)), [0, 1, 3, 4]);
  assert.deepEqual([210, 210.01].map((f) => valides(f, 1937)), [4, 0]);
  assert.deepEqual([255, 255.01].map((f) => valides(f, 1938)), [4, 0]);
  assert.deepEqual([127.5, 127.51].map((f) => valides(f, 1938, 0.5)), [4, 0]);
  assert.deepEqual([7.49, 7.5, 420, 420.01].map((f) => valides(f, 1943)), [1, 2, 4, 0]);
  assert.deepEqual([520, 520.01].map((f) => valides(f, 1944)), [4, 0]);
  assert.deepEqual([2.72, 2.73, 10.9, 10.91].map((f) => valides(f, 1945)), [0, 1, 3, 4]);
  assert.deepEqual([1050, 1050.01].map((f) => valides(f, 1945)), [4, 0]);
  assert.deepEqual([18, 1200, 1200.01].map((f) => valides(f, 1946)), [1, 4, 0]);
  assert.equal(valides(1000, 1940, 1, false), 4);
  assert.equal(valides(1, 1925, 1, false), 4);
});

/**
 * Le portage de
 * `test_le_salaire_d_un_non_assujetti_n_entre_pas_au_salaire_annuel_moyen`
 * (tests/test_salaire_annuel_moyen.py) : le cadre payé au-delà du plafond
 * d'assujettissement en 1945 et 1946 ne cotisait pas, et son salaire n'entre
 * pas dans le salaire annuel moyen d'une pension de 1980.
 */
test("le salaire d'un non-assujetti n'entre pas au salaire annuel moyen", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const macro = simulateur.macro;
  const ligne = (annee, revenu, affiliation, trimestres) => new AnneeCarriere({
    annee, revenu, affiliation, trimestres_valides: trimestres });
  const lignes = [];
  for (let annee = 1950; annee < 1976; annee += 1) {
    lignes.push(ligne(annee, macro.plafond_securite_sociale.valeur(annee) / 2,
      "salarie_prive_non_cadre", 4));
  }
  const anciennes = [ligne(1945, 1500 / 6.55957, "salarie_prive_cadre", 0),
    ligne(1946, 2000 / 6.55957, "salarie_prive_cadre", 0)];
  const periode = simulateur.catalogue.obtenir("regime_general").aLaDate("1980-01-01");
  const sam = (lignesDeLaCarriere) => salaireDeReference(simulateur.scenarioActuel,
    "regime_general", new Carriere({ annee_naissance: 1915, sexe: "H", age_liquidation: 65,
      jour_naissance: 1, lignes: lignesDeLaCarriere }), periode, 1980, true, 1915);
  const attendu = sam(lignes);
  assert.ok(Math.abs(sam([...anciennes, ...lignes]) / attendu - 1) < 1e-12);
});

/**
 * Le portage de `test_outre_mer_le_trimestre_se_valide_au_seuil_du_departement`
 * (tests/test_salaire_annuel_moyen.py) : R. 753-21 et R. 351-9, rien avant 1948,
 * l'AVTS des départements d'outre-mer de 1949 à 1951, leur SMIC de 1972 à 1995.
 */
test("outre-mer, le trimestre se valide au seuil du département", () => {
  const macro = new DonneesMacro(paquet);
  const valides = (francs, annee, departement) =>
    macro.trimestresValides(francs / 6.55957, annee, departement);
  assert.equal(valides(1000, 1947, "martinique"), 0);
  assert.equal(valides(1000, 1940, "reunion"), 0);
  assert.deepEqual([17.99, 18].map((f) => valides(f, 1948, "guadeloupe")), [0, 1]);
  assert.deepEqual([17.99, 18, 72].map((f) => valides(f, 1948, "reunion")), [0, 1, 4]);
  assert.deepEqual([37.49, 37.5, 150].map((f) => valides(f, 1949, "guyane")), [0, 1, 4]);
  assert.equal(valides(37.5, 1949), 0);
  assert.deepEqual([56.24, 56.25].map((f) => valides(f, 1950, "martinique")), [0, 1]);
  assert.deepEqual([79.99, 80].map((f) => valides(f, 1951, "reunion")), [0, 1]);
  assert.deepEqual([149.49, 149.5].map((f) => valides(f, 1952, "martinique")), [0, 1]);
  assert.deepEqual([1103.69, 1103.7].map((f) => valides(f, 1975, "guadeloupe")), [0, 1]);
  assert.deepEqual([2966.79, 2966.8].map((f) => valides(f, 1982, "martinique")), [0, 1]);
  assert.deepEqual([2768.19, 2768.2].map((f) => valides(f, 1982, "reunion")), [0, 1]);
  assert.equal(valides(2966.8, 1982), 0);
  assert.deepEqual([5379.06, 5379.08].map((f) => valides(f, 1991, "guyane")), [0, 1]);
  assert.deepEqual([5190.09, 5190.11].map((f) => valides(f, 1991, "reunion")), [0, 1]);
  assert.deepEqual([5612.14, 5612.16].map((f) => valides(f, 1992, "reunion")), [0, 1]);
  assert.deepEqual([6484, 7396.01].map((f) => valides(f, 1996, "reunion")), [0, 1]);
});

/**
 * Le portage de `test_le_seuil_d_un_trimestre_est_celui_qu_un_releve_se_lit_contre`
 * (tests/test_salaire_annuel_moyen.py) : R. 351-9, le revenu qui valide un
 * trimestre, que le contrôle d'un relevé montre en regard de chaque année.
 */
test("le seuil d'un trimestre est celui qu'un relevé se lit contre", () => {
  const macro = new DonneesMacro(paquet);
  const seuil = (annee, departement = "") => macro.seuilDUnTrimestre(annee, departement);
  const proche = (obtenu, attendu) => assert.ok(Math.abs(obtenu - attendu) < 1e-9,
    `${obtenu} ≠ ${attendu}`);
  proche(seuil(2009), 1742);
  proche(seuil(2013), 1886);
  proche(seuil(2014), 1429.5);
  proche(seuil(2015), 1441.5);
  proche(seuil(1946), 18 / 6.55957);
  proche(seuil(1971), 437.5 / 6.55957);
  assert.equal(seuil(1945), null);
  assert.equal(seuil(1947, "martinique"), Infinity);
  proche(seuil(1949, "guyane"), 37.5 / 6.55957);
  proche(seuil(1949), 85 / 6.55957);
  assert.equal(seuil(1996, "reunion"), seuil(1996));
  for (const [annee, departement] of [[1950, ""], [1975, "guadeloupe"], [2009, ""], [2026, ""]]) {
    const montant = seuil(annee, departement);
    assert.equal(macro.trimestresValides(montant, annee, departement), 1);
    assert.equal(macro.trimestresValides(montant - 0.01, annee, departement), 0);
  }
});

/**
 * L'étudiant, l'apprenti et l'enfant infirme restent à charge jusqu'à vingt ans
 * (R. 313-12, R. 161-4), quand la chronologie dit leurs études, leur contrat
 * d'apprentissage ou leur infirmité : la part de la majoration forfaitaire pour
 * enfant cesse avec la condition. Rejoue
 * `test_l_etudiant_l_apprenti_et_l_enfant_infirme_restent_a_charge_jusqu_a_vingt_ans`
 * (test_reversion.py) ; la même condition, déclarée comme la saisie la déclare
 * — le motif, et jusqu'à quand —, que le constructeur de la carrière reçoit
 * (`prolongations_de_la_charge`), rend les mêmes étapes.
 */
test("l'étudiant, l'apprenti et l'enfant infirme restent à charge jusqu'à vingt ans", () => {
  const simulateur = new Contexte(paquet).simulateur();
  const cas = [
    ["2003-03-10", "1945-01-10", "1990-03-15",
      [["periode_d_etudes", "2005-09-01", "2009-07-01", {}]], [["2009-08-01", 0]],
      { motif: "etudes", fin: "2009-07" }],
    ["2015-03-10", "1960-01-10", "2004-05-20",
      [["periode_d_etudes", "2020-09-01", null, {}]], [["2024-06-01", 0]],
      { motif: "etudes" }],
    ["2015-03-10", "1960-01-10", "2004-05-20",
      [["periode_d_activite", "2021-09-01", "2023-09-01",
        { affiliation: "salarie_prive_non_cadre", apprentissage: true }]], [["2023-10-01", 0]],
      { motif: "apprentissage", fin: "2023-09" }],
    ["2003-03-10", "1945-01-10", "1990-03-15",
      [["decision_medicale", "1998-01-01", null, { decision: "infirmite" }]],
      [["2010-04-01", 0]], { motif: "infirmite" }],
  ];
  for (const [deces, conjoint, naissance, faits, etapes, declaration] of cas) {
    const options = {
      annee_naissance: deces < "2010" ? 1940 : 1955, sexe: "H", age_liquidation: 60,
      metiers: [{ affiliation: "salarie_prive_non_cadre", age_debut: 21, niveau_salaire: 1 }],
      nombre_enfants: 1, naissances_enfants: [naissance],
      conjoint: { naissance: conjoint, sexe: "F", ressources: 0 }, deces,
    };
    const carriere = simulateur.carriereParcours(options);
    const ligne = (laCarriere) => reversion(simulateur.scenarioActuel,
      [["regime_general", 6000, Fiabilite.HAUTE]], laCarriere, Number(deces.slice(0, 4)))
      .regimes.find((r) => r.regime === "regime_general");
    const sans = ligne(carriere);
    const prolongee = ligne(Carriere.depuisChronologie({
      ...carriere.chronologie,
      faits: [...carriere.chronologie.faits, ...faits.map(([sorte, debut, fin, attributs], rang) =>
        faitDeLaChronologie(`prolongation_${rang + 1}`, "enfant_1", sorte, debut, fin, attributs))],
    }, simulateur.macro));
    assert.ok(sans.majoration_forfaitaire_enfants > 0);
    assert.equal(prolongee.majoration_forfaitaire_enfants, sans.majoration_forfaitaire_enfants);
    assert.notDeepEqual(prolongee.majoration_forfaitaire_enfants_etapes,
      sans.majoration_forfaitaire_enfants_etapes);
    assert.deepEqual(prolongee.majoration_forfaitaire_enfants_etapes.map(([jour, montant]) => [
      jour, Math.round(montant / prolongee.majoration_forfaitaire_enfants)]), etapes);
    const declaree = ligne(simulateur.carriereParcours({
      ...options, prolongations_de_la_charge: [{ enfant: 1, ...declaration }] }));
    assert.deepEqual(declaree.majoration_forfaitaire_enfants_etapes,
      prolongee.majoration_forfaitaire_enfants_etapes);
  }
});

test("la limite d'âge de l'ICNA quitté avant 2004 est de cinquante-sept ans", () => {
  // Loi n° 89-1007, article 3, rédaction du 5 février 1995 : « cinquante-sept
  // ans, sans possibilité de report » ; le cumul d'avant 2004 la lit sur
  // l'emploi quitté (fiche cumul_emploi_retraite_fonction_publique).
  assert.equal(leCumul.LIMITES_D_AGE_1970.icna, 57.0);
});

test("sans table publiée, la limite de cumul des réversions est nulle", () => {
  const limite = Reversions.prototype.limiteCumul.call({
    _limiteCumul: {}, _enVigueur: () => null, revalorisations: { macro: {} },
  }, 2027);
  assert.equal(limite, null);
});
