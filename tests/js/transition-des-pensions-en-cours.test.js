/**
 * La transition de la proposition du parti (le scénario 6), et d'elle seule :
 * ce que chaque caisse encaisse et sert avant d'entrer au compte, et après.
 *
 * Les valeurs attendues sont posées à la main depuis les décisions du
 * propriétaire (`proposition/docs/feuille_de_route_programme.md`), jamais lues au moteur :
 *
 * - 154 : « on ferme les régimes quand ils n'ont plus d'argent » ; « C'est
 *   uniquement la retraite de base qui baisse en 5 ans » ; « on passe au fur et
 *   à mesure tout le monde dans ce système ». Une caisse qui a des réserves
 *   garde ses cotisations, ses pensions et ses règles jusqu'à les épuiser ;
 * - 155 : l'Agirc-Arrco perd sa TVA en 2026, et entre en 2030 ; les avocats
 *   entrent en 2042, l'Ircantec en 2055, les indépendants, les libéraux et les
 *   navigants après 2070 (projection des réserves, relue par
 *   `tests/test_integration_complementaires.py`) ;
 * - 40 : à l'entrée de sa caisse, on verse 18 % en tout ;
 * - 87 et 109 : « Un cinquième en 2026, la baisse entière en 2030 ». De 1 000 €
 *   à 600 €, l'écart de 400 € se parcourt par 80 € : 920, 840, 760, 680, 600 ;
 * - 113 : « La règle joue dans les deux sens » : de 500 € à 1 000 €, 600 € la
 *   première année ;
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
  cheminDeLaProposition, faireVivre, RevalorisationServie,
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
  sur, sur.parametres.annee_debut_repartition, 2095);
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

/** Ce que la proposition sert en `annee` d'une pension prise en `depart`, dont
 *  chaque caisse sert `droit` et que le compte aurait servie `compte`. */
const sert = (caisses, depart, annee, sur = servie) => (
  sur.parLaProposition(caisses, depart, annee).pension);
const seule = (caisse, droit = 1000, compte = 600) => [{ caisse, droit, compte }];

// -- quand chaque caisse entre -------------------------------------------------

test("la retraite de base entre au compte en 2026, chaque caisse à réserves l'année où elle n'en a plus", () => {
  const { transition } = simulateur;
  for (const regime of ["regime_general", "msa_salaries", "cnavpl", "cnbf", "cavimac",
    "fonction_publique_etat", "cnracl", "marins", "msa_non_salaries", "msa_rco"]) {
    assert.equal(transition.entreeDe(regime), 2026, regime);
    assert.equal(transition.caisseDe(regime), null, regime);
  }
  for (const regime of ["agirc_arrco", "agirc", "arrco", "arrco_cultes", "carcom"]) {
    assert.equal(transition.entreeDe(regime), 2030, regime);
  }
  // Les caisses fondues dans une autre suivent son sort.
  assert.equal(transition.caisseDe("arrco"), "agirc_arrco");
  assert.equal(transition.caisseDe("igrante"), "ircantec");
  assert.equal(transition.entreeDe("cnbf_complementaire"), 2042);
  assert.equal(transition.entreeDe("ircantec"), 2055);
  for (const regime of ["rci", "rco_artisans", "cipav_complementaire", "carmf_complementaire",
    "crpnpac", "banque_de_france"]) {
    assert.equal(transition.entreeDe(regime), null, regime);
  }
});

test("une bascule plus tardive que l'entrée d'une caisse la fait entrer à la bascule", () => {
  const { transition } = new Simulateur(paquet, { ...SANS_FONDS, annee_bascule: 2035 });
  assert.equal(transition.entreeDe("agirc_arrco"), 2035);
  assert.equal(transition.entreeDe("ircantec"), 2055);
  assert.equal(transition.entreeDe("rci"), null);
});

// -- ce que la proposition sert ------------------------------------------------

test("au régime général, l'écart se parcourt par cinquièmes, et la masse salariale mène le tout", () => {
  const attendus = { 2026: 920, 2027: 840, 2028: 760, 2029: 680, 2030: 600, 2031: 600, 2050: 600 };
  for (const [annee, niveau] of Object.entries(attendus)) {
    proche(sert(seule("regime_general"), 2010, Number(annee)), niveau * indice(2026, Number(annee)),
      annee);
  }
  // La cible, ce qui est servi une fois la transition finie : 600 € dès 2026.
  for (const annee of [2026, 2028, 2050]) {
    proche(servie.parLaProposition(seule("regime_general"), 2010, annee, { entiere: true }).pension,
      600 * indice(2026, annee), `cible ${annee}`);
  }
});

test("une pension que le compte relève monte par cinquièmes", () => {
  assert.equal(sert(seule("regime_general", 500, 1000), 2010, 2026), 600);
  proche(sert(seule("regime_general", 500, 1000), 2010, 2030), 1000 * indice(2026, 2030), "2030");
});

test("l'Agirc-Arrco garde ses pensions et sa valeur de service jusqu'en 2030, puis baisse par cinquièmes", () => {
  const cor = servieDe(sousLeCor);
  // Le salaire moyen moins 1,16 point : 1,29 %, contre 1,75 % de prix.
  const service = (1.0129 / 1.0175);
  const du = (annee, part) => (1 - part) * 1000 * service ** 4 * indice(2030, annee, sousLeCor)
    + part * 600 * indice(2026, annee, sousLeCor);
  const attendus = {
    2026: 1000, 2027: 1000 * service, 2029: 1000 * service ** 3,
    2030: du(2030, 0.2), 2031: du(2031, 0.4), 2034: du(2034, 1), 2050: du(2050, 1),
  };
  for (const [annee, attendu] of Object.entries(attendus)) {
    // Les caisses fondues dans l'Agirc-Arrco, et celles qui servent son point, suivent son sort.
    for (const regime of ["agirc_arrco", "arrco", "agirc"]) {
      proche(sert(seule(regime), 2010, Number(annee), cor), attendu, `${regime} ${annee}`, 1e-6);
    }
  }
  // Sans les conventions du COR, sa règle est celle des prix.
  assert.equal(sert(seule("agirc_arrco"), 2010, 2029), 1000);
  assert.equal(sert(seule("arrco_cultes"), 2010, 2029), 1000);
});

test("une caisse qui garde ses réserves sert ses pensions à ses règles, sans baisse", () => {
  for (const regime of ["ircantec", "igrante", "rci", "rco_artisans", "cipav_complementaire",
    "carmf_complementaire", "crpnpac", "banque_de_france"]) {
    for (const annee of [2026, 2030, 2054]) {
      assert.equal(sert(seule(regime), 2010, annee), 1000, `${regime} ${annee}`);
    }
  }
  // Celles qui n'entrent jamais : pour toujours, et c'est aussi la cible.
  assert.equal(sert(seule("rci"), 2010, 2095), 1000);
  assert.equal(servie.parLaProposition(seule("rci"), 2010, 2026, { entiere: true }).pension, 1000);
  // L'Ircantec entre en 2055 : un cinquième cette année-là, le compte en 2059.
  proche(sert(seule("ircantec"), 2010, 2055), 0.8 * 1000 + 0.2 * 600 * indice(2026, 2055), "2055");
  proche(sert(seule("ircantec"), 2010, 2059), 600 * indice(2026, 2059), "2059");
  // Les avocats, en 2042 et en 2046.
  assert.equal(sert(seule("cnbf_complementaire"), 2010, 2041), 1000);
  proche(sert(seule("cnbf_complementaire"), 2010, 2042),
    0.8 * 1000 + 0.2 * 600 * indice(2026, 2042), "avocats 2042");
  proche(sert(seule("cnbf_complementaire"), 2010, 2046), 600 * indice(2026, 2046), "avocats 2046");
});

test("chaque caisse mène sa pension à ce que ses propres cotisations achètent au compte", () => {
  const deux = [{ caisse: "regime_general", droit: 700, compte: 500 },
    { caisse: "agirc_arrco", droit: 300, compte: 100 }];
  // En 2026, un cinquième de l'écart du régime général, 40 €, et rien à l'Agirc-Arrco.
  proche(sert(deux, 2010, 2026), 960, "2026");
  // En 2030, le régime général a fini, l'Agirc-Arrco fait son premier cinquième.
  proche(sert(deux, 2010, 2030), 500 * indice(2026, 2030)
    + 0.8 * 300 + 0.2 * 100 * indice(2026, 2030), "2030");
  proche(sert(deux, 2010, 2034), 600 * indice(2026, 2034), "2034");
});

test("qui part après la bascule a sa base du compte, et sa complémentaire de la caisse tant qu'elle tient", () => {
  const deux = [{ caisse: "regime_general", droit: 700, compte: 500 },
    { caisse: "agirc_arrco", droit: 300, compte: 100 }];
  // Parti en 2028 : 500 € du compte, 300 € de l'Agirc-Arrco, jusqu'en 2030.
  assert.equal(sert(deux, 2028, 2028), 800);
  proche(sert(deux, 2028, 2029), 500 * indice(2028, 2029) + 300, "2029");
  proche(sert(deux, 2028, 2030), 500 * indice(2028, 2030)
    + 0.8 * 300 + 0.2 * 100 * indice(2028, 2030), "2030");
  proche(sert(deux, 2028, 2034), 600 * indice(2028, 2034), "2034");
  // Parti l'année où elle entre, ou après : tout vient du compte dès le premier jour.
  assert.equal(sert(deux, 2030, 2030), 600);
  assert.equal(sert(deux, 2040, 2040), 600);
  // Un indépendant garde sa complémentaire.
  assert.equal(sert([{ caisse: "regime_general", droit: 700, compte: 500 },
    { caisse: "rci", droit: 300, compte: 100 }], 2040, 2040), 800);
});

test("la transition d'une pension finit la cinquième année de la dernière caisse à entrer", () => {
  const fin = (depart, ...caisses) => simulateur.transition.finPour(caisses, depart);
  assert.equal(fin(2010, "regime_general"), 2030);
  assert.equal(fin(2010, "regime_general", "agirc_arrco"), 2034);
  assert.equal(fin(2010, "regime_general", "ircantec"), 2059);
  // Une caisse qui n'entre jamais ne la prolonge pas : sa pension ne bouge pas.
  assert.equal(fin(2010, "regime_general", "rci"), 2030);
  // La Banque de France sert la sienne tout entière, et n'entre pas : rien à parcourir.
  assert.equal(fin(2010, "banque_de_france"), 2026);
  assert.equal(fin(2010), 2030, "une pension dont aucun régime n'est connu");
  // Qui part après l'entrée de sa caisse n'en a pas.
  assert.equal(fin(2028, "regime_general", "agirc_arrco"), 2034);
  assert.equal(fin(2030, "regime_general", "agirc_arrco"), 2030);
  assert.equal(fin(2045, "regime_general", "rci"), 2045);
});

// -- ce que le compte reçoit ---------------------------------------------------

const simple = (affiliation, options = {}) => simulateur.simuler(simulateur.carriereSimple({
  sexe: "H", annee_naissance: 1975, affiliation, age_debut: 22, age_liquidation: 65,
  niveau_salaire: 1.0, ...options,
}));
const cotise = (comparaison, annee) => comparaison.notionnel_liberal.compte.cotisations
  .find((c) => c.annee === annee);
/** Le plafond de la Sécurité sociale de `annee`. */
const plafond = (annee) => simulateur.macro.plafond_securite_sociale.valeur(annee);

test("le salarié du privé cotise 25,83 % sous le plafond et 24,10 % au-dessus jusqu'en 2029, 18 % ensuite", () => {
  // Le régime général : 15,45 % plafonnés et 2,51 % sur tout ; l'Agirc-Arrco : 7,87 %
  // sous le plafond, 21,59 % au-dessus, sans la CEG ni la CET, que l'État ne rend plus.
  const cadre = simple("salarie_prive_cadre", { niveau_salaire: 3.0 });
  for (const annee of [2026, 2028, 2029]) {
    const { cotisation, revenu } = cotise(cadre, annee);
    assert.ok(revenu > 2 * plafond(annee) && revenu < 8 * plafond(annee), `${annee} : ${revenu}`);
    proche(cotisation, 0.2583 * plafond(annee) + 0.2410 * (revenu - plafond(annee)), annee, 1e-6);
  }
  for (const annee of [2030, 2039]) {
    const { cotisation, revenu } = cotise(cadre, annee);
    proche(cotisation, 0.18 * revenu, annee);
  }
  const non = cotise(simple("salarie_prive_non_cadre", { niveau_salaire: 0.8 }), 2029);
  assert.ok(non.revenu < plafond(2029));
  proche(non.cotisation, 0.2583 * non.revenu, "non-cadre 2029", 1e-6);
});

test("l'agent de l'État cotise 18 % dès 2026, le contractuel en 2055, l'indépendant et le navigant jamais", () => {
  const unique = (comparaison, annee) => cotise(comparaison, annee).regimes
    .includes("regime_unifie");
  const agent = simple("fonctionnaire_etat");
  proche(cotise(agent, 2026).cotisation, 0.18 * cotise(agent, 2026).revenu, "agent 2026");
  // Né en 1995, il travaille encore en 2055.
  const contractuel = simple("contractuel_public", { annee_naissance: 1995 });
  assert.equal(unique(contractuel, 2054), false);
  assert.ok(unique(contractuel, 2055));
  proche(cotise(contractuel, 2055).cotisation, 0.18 * cotise(contractuel, 2055).revenu, "2055");
  const avocat = simple("avocat", { annee_naissance: 1990 });
  assert.equal(unique(avocat, 2041), false);
  assert.ok(unique(avocat, 2042));
  for (const statut of ["artisan", "profession_liberale", "personnel_navigant"]) {
    const comparaison = simple(statut);
    for (const annee of [2026, 2030, 2039]) {
      assert.equal(unique(comparaison, annee), false, `${statut} ${annee}`);
    }
  }
});

test("c'est la caisse de l'assuré qui décide, et non celle des recrutés d'aujourd'hui", () => {
  const premiere = (statut, options) => simple(statut, options).notionnel_liberal.compte.cotisations
    .find((c) => c.regimes.includes("regime_unifie"))?.annee ?? null;
  // Entré en 1997, il garde le régime de l'entreprise, qui vit de l'argent de l'État.
  for (const statut of ["agent_sncf", "agent_ieg", "agent_ratp", "clerc_de_notaire"]) {
    assert.equal(premiere(statut), 2026, statut);
    // Recruté en 2024, il est au régime général et à l'Agirc-Arrco.
    assert.equal(premiere(statut, { annee_naissance: 2002 }), 2030, `${statut} recruté en 2024`);
  }
  // La Banque de France sert ses pensions sur ses réserves : ses anciens n'entrent pas.
  assert.equal(premiere("agent_banque_de_france"), null);
  assert.equal(premiere("agent_banque_de_france", { annee_naissance: 2002 }), 2030);
});

test("la fiche de paie garde les cotisations d'aujourd'hui, sans la CEG ni la CET, jusqu'à l'entrée de la caisse", () => {
  const { remuneration } = simple("salarie_prive_non_cadre", { niveau_salaire: 0.6 });
  const parts = (fiche) => [fiche.retraiteSalarie / fiche.brut, fiche.retraiteEmployeur / fiche.brut];
  const lire = (annee) => remuneration.annees.find((a) => a.annee === annee);
  for (const annee of [2026, 2029]) {
    const { proposition, droitEnVigueur, epargneAVotreNom, epargneVolontaire } = lire(annee);
    // Le salarié : 6,90 % et 0,40 % au régime général, 3,15 % à l'Agirc-Arrco ;
    // l'employeur : 8,55 %, 2,11 % et 4,72 %. Ensemble, 25,83 %.
    proche(parts(proposition)[0], 0.1045, `salarié ${annee}`);
    proche(parts(proposition)[1], 0.1538, `employeur ${annee}`);
    // La CEG et la CET : 0,86 % et 1,29 % sous le plafond.
    proche(parts(droitEnVigueur)[0], 0.1045 + 0.0086, `aujourd'hui ${annee}`);
    // À coût du travail inchangé, au dix-millième près où la réduction générale s'arrondit.
    proche(proposition.coutDuTravail, droitEnVigueur.coutDuTravail, `coût ${annee}`, 1e-4);
    assert.ok(proposition.net > droitEnVigueur.net, String(annee));
    assert.equal(epargneAVotreNom, 0);
    assert.equal(epargneVolontaire, 0);
  }
  const { proposition, epargneAVotreNom, epargneVolontaire } = lire(2030);
  proche(parts(proposition)[0], 0.0633, "salarié 2030");
  proche(parts(proposition)[1], 0.1667, "employeur 2030");
  proche(epargneAVotreNom, 0.05 * proposition.brut, "les 5 % de 2030");
  proche(epargneVolontaire, 0.05 * proposition.brut, "les points rendus de 2030");
});

test("la fiche que le site affiche est celle de la réforme finie, sur le salaire d'aujourd'hui", () => {
  const retenue = ({ proposition }) => proposition.retraiteSalarie / proposition.brut;
  const prive = simple("salarie_prive_non_cadre", { niveau_salaire: 0.8 }).remuneration;
  assert.equal(prive.reference.annee, 2026);
  proche(retenue(prive.reference), 0.0633, "le privé, la cible");
  assert.equal(prive.entree, 2030);
  assert.equal(prive.premiere.annee, 2026);
  proche(retenue(prive.premiere), 0.1045, "le privé, en 2026");
  // Les deux fiches partent du même salaire.
  assert.equal(prive.reference.droitEnVigueur.net, prive.premiere.droitEnVigueur.net);
  // Au compte dès 2026 : la fiche de l'année est la cible.
  const agent = simple("fonctionnaire_etat").remuneration;
  assert.equal(agent.entree, 2026);
  assert.equal(agent.reference, agent.premiere);
  // Parti avant l'entrée de sa caisse, ou d'une caisse qui n'entre pas : la cible
  // n'est pas pour lui, et le site affiche ce qu'il paie.
  const parti = simple("salarie_prive_non_cadre",
    { annee_naissance: 1964, age_liquidation: 64, niveau_salaire: 0.8 }).remuneration;
  assert.equal(parti.entree, null);
  proche(retenue(parti.reference), 0.1045, "parti en 2028");
  const artisan = simple("artisan").remuneration;
  assert.equal(artisan.entree, null);
  proche(artisan.reference.proposition.retraiteSalarie,
    artisan.reference.droitEnVigueur.retraiteSalarie, "l'artisan");
});

test("les autres systèmes gardent chaque caisse et ses taux : la transition n'est qu'à la proposition", () => {
  const { notionnel_retroactif: deux, notionnel_retroactif_employeur: quatre } = simple(
    "salarie_prive_non_cadre");
  for (const { compte } of [deux, quatre]) {
    for (const annee of [2026, 2029, 2030, 2039]) {
      const { regimes } = compte.cotisations.find((c) => c.annee === annee);
      assert.deepEqual(regimes, ["regime_general", "agirc_arrco"], String(annee));
    }
  }
});

test("les 5 % capitalisés commencent avec les 18 %, à l'entrée de la caisse", () => {
  const premier = (comparaison) => comparaison.notionnel_liberal.capitalisation.annees
    .find((a) => a.versement_brut > 0)?.annee ?? null;
  assert.equal(premier(simple("fonctionnaire_etat")), 2026);
  assert.equal(premier(simple("salarie_prive_non_cadre")), 2030);
  const artisan = simple("artisan").notionnel_liberal;
  assert.equal(artisan.capitalisation.actif, false);
  assert.equal(artisan.rente_capitalisation_obligatoire, 0.0);
});

// -- la pension d'une carrière -------------------------------------------------

/** Ce que les cotisations de `regimes` achètent au compte, l'année du départ. */
function duCompte({ compte, conversion }, garde) {
  return Object.entries(compte.capital_par_regime).filter(([code]) => garde(code))
    .reduce((somme, [, capital]) => somme + capital, 0.0) / conversion.diviseur;
}
const estAgircArrco = (code) => ["agirc", "arrco", "agirc_arrco"].includes(code);
/** Ce que les régimes `garde` servent au départ sous le droit, majoration pour enfants comprise. */
function duDroit({ actuel }, garde) {
  let total = 0.0;
  for (const p of actuel.pensions_par_regime) if (garde(p.regime)) total += p.montant;
  for (const a of actuel.avantages_appliques) {
    if (a.code !== "majoration_enfants") continue;
    for (const [code, part] of a.par_regime ?? []) if (garde(code)) total += part;
  }
  return total;
}

test("parti en 2029, le salarié du privé garde sa complémentaire jusqu'en 2030, puis va au compte en cinq ans", () => {
  const parti = simple("salarie_prive_non_cadre", { annee_naissance: 1964, nombre_enfants: 3 });
  const proposition = parti.notionnel_liberal;
  assert.equal(parti.carriereDe("notionnel_liberal").anneeLiquidation, 2029);
  const base = duCompte(proposition, (code) => !estAgircArrco(code));
  const complementaire = duCompte(proposition, estAgircArrco);
  const caisse = duDroit(parti, estAgircArrco);
  assert.ok(caisse > 1.2 * complementaire && complementaire > 0, `${caisse} / ${complementaire}`);
  // La majoration de 10 % pour trois enfants est à la caisse, pas au compte.
  assert.ok(duDroit(parti, estAgircArrco) > 1.05 * parti.actuel.pensions_par_regime
    .filter((p) => estAgircArrco(p.regime)).reduce((somme, p) => somme + p.montant, 0.0));

  const { niveaux } = fluxDesSystemes(simulateur, parti).notionnel_liberal;
  const attendu = (annee) => {
    const part = annee < 2030 ? 0 : Math.min(1, (annee - 2029) / 5);
    return simulateur.macro.coefficientPrix(2029, annee) * (
      base * indice(2029, annee) + (1 - part) * caisse * indice(Math.min(annee, 2030), annee)
      + part * complementaire * indice(2029, annee));
  };
  assert.equal(proposition.rente_capitalisation_obligatoire, 0.0, "elle n'a jamais versé les 5 %");
  for (const annee of [2029, 2030, 2032, 2034, 2050]) {
    proche(niveaux.get(annee), attendu(annee), String(annee));
  }
  // La pension affichée est la cible : ce que le compte sert de toute la carrière.
  proche(proposition.pension_annuelle, base + complementaire, "la cible");
  proche(proposition.capital_notionnel, proposition.compte.capital, "tout son capital y entre");
});

test("parti en 2031, il a tout du compte, dès le premier jour", () => {
  const parti = simple("salarie_prive_non_cadre", { annee_naissance: 1966 });
  const proposition = parti.notionnel_liberal;
  proche(proposition.pension_annuelle, duCompte(proposition, () => true), "au départ");
  const { niveaux } = fluxDesSystemes(simulateur, parti).notionnel_liberal;
  proche(niveaux.get(2031), proposition.pension_totale, "2031");
  proche(niveaux.get(2045) - proposition.rente_capitalisation_obligatoire,
    proposition.pension_annuelle * indice(2031, 2045)
    * simulateur.macro.coefficientPrix(2031, 2045), "2045");
});

test("l'artisan a sa base du compte et sa complémentaire de sa caisse, pour toujours", () => {
  const artisan = simple("artisan");
  const proposition = artisan.notionnel_liberal;
  const estSaCaisse = (code) => simulateur.transition.caisseDe(code) === "rci";
  const base = duCompte(proposition, (code) => !estSaCaisse(code));
  const caisse = duDroit(artisan, estSaCaisse);
  assert.ok(base > 0 && caisse > 0);
  proche(proposition.pension_annuelle, base + caisse, "au départ");
  proche(proposition.capital_notionnel, base * proposition.conversion.diviseur,
    "le compte n'a que sa base");
  const { niveaux } = fluxDesSystemes(simulateur, artisan).notionnel_liberal;
  proche(niveaux.get(2060), simulateur.macro.coefficientPrix(2040, 2060)
    * (base * indice(2040, 2060) + caisse), "2060");
});

test("reporté à 65 ans, il a la complémentaire que sa caisse servirait à cet âge", () => {
  const tot = simple("artisan", { age_liquidation: 63 });
  const tard = simple("artisan", { age_liquidation: 65 });
  assert.equal(tot.carriereDe("notionnel_liberal").age_liquidation, 65);
  const caisse = ({ notionnel_liberal: { caisses } }) => caisses
    .find((c) => c.caisse === "rci").droit;
  proche(caisse(tot), caisse(tard), "à 65 ans", 1e-3);
  assert.ok(caisse(tot) > duDroit(tot, (code) => simulateur.transition.caisseDe(code) === "rci"));
});

// -- qui est déjà parti --------------------------------------------------------

// Né en 1950, parti à soixante ans en 2010 : seize ans avant la bascule.
const retraite = simulateur.simuler(simulateur.carriereSimple({
  sexe: "H", annee_naissance: 1950, affiliation: "salarie_prive_non_cadre",
  age_debut: 20, age_liquidation: 60, niveau_salaire: 1.0, nombre_enfants: 3,
}));
/** Le compte de 2010 mené à 2026, en euros courants. */
const jusqu2026 = (depuis) => indice(depuis, 2026) * simulateur.macro.coefficientPrix(depuis, 2026);

test("la pension d'un retraité reste celle du droit jusqu'à la bascule, puis chaque caisse va à son compte", () => {
  const flux = fluxDesSystemes(simulateur, retraite);
  const proposition = flux.notionnel_liberal.niveaux;
  const actuel = flux.actuel.niveaux;
  for (const annee of [2010, 2015, 2025]) {
    assert.equal(proposition.get(annee), actuel.get(annee), String(annee));
  }
  // Ce que chaque caisse lui sert en 2026, sa part de la majoration pour enfants comprise :
  // un dixième de chaque pension, que chacune revalorise comme la sienne.
  const { regimes, majoration_servie: majoration } = faireVivre(
    simulateur, retraite.carriere, retraite.actuel, 2026);
  const sienne = (garde) => regimes.filter((r) => garde(r.regime))
    .reduce((somme, r) => somme + r.aujourd_hui, 0.0);
  assert.ok(majoration > 0.05 * sienne(() => true));
  const general = sienne((code) => !estAgircArrco(code));
  const caisse = sienne(estAgircArrco);
  const aLaBascule = actuel.get(2026);
  const base = duCompte(retraite.notionnel_liberal, (code) => !estAgircArrco(code))
    * jusqu2026(2010);
  const complementaire = duCompte(retraite.notionnel_liberal, estAgircArrco) * jusqu2026(2010);
  assert.ok(base + complementaire < aLaBascule, "le compte lui sert moins");
  // En 2030, la base est au compte ; en 2034, tout.
  const { macro } = simulateur;
  proche(proposition.get(2034), macro.coefficientPrix(2026, 2034) * (base + complementaire)
    * indice(2026, 2034), "2034");
  // En 2026, seule la base a bougé, d'un cinquième. Sans la majoration, elle aurait perdu
  // un cinquième de `general − base` ; avec elle, sa part en plus.
  const perdu = aLaBascule - proposition.get(2026);
  assert.ok(perdu > (general - base) / 5 && perdu < (general + majoration - base) / 5,
    `${perdu}`);
  // De 2026 à 2029, le reste de sa base, puis l'Agirc-Arrco seule.
  assert.ok(caisse > 0);
  const reste = (annee) => proposition.get(annee) / macro.coefficientPrix(2026, annee);
  proche((reste(2026) - reste(2027)) > 0 ? 1 : 0, 1, "elle baisse d'abord");
});

test("la pension d'aujourd'hui, sous la proposition, est la cible : ce qu'il touche la transition finie", () => {
  const { aujourd_hui: aujourdhui } = retraite;
  const compte = duCompte(retraite.notionnel_liberal, () => true) * jusqu2026(2010);
  proche(aujourdhui.notionnels.notionnel_liberal - aujourdhui.garantie_vieillesse, compte, "2026");
});

test("l'artisan retraité garde la complémentaire que sa caisse lui sert", () => {
  const artisan = simulateur.simuler(simulateur.carriereSimple({
    sexe: "H", annee_naissance: 1950, affiliation: "artisan",
    age_debut: 20, age_liquidation: 62, niveau_salaire: 1.0,
  }));
  const estSaCaisse = (code) => simulateur.transition.caisseDe(code) === "rci";
  const { regimes } = faireVivre(simulateur, artisan.carriere, artisan.actuel, 2026);
  const caisse = regimes.filter((r) => estSaCaisse(r.regime))
    .reduce((somme, r) => somme + r.aujourd_hui, 0.0);
  assert.ok(caisse > 0);
  const base = duCompte(artisan.notionnel_liberal, (code) => !estSaCaisse(code)) * jusqu2026(2012);
  const { aujourd_hui: aujourdhui } = artisan;
  proche(aujourdhui.notionnels.notionnel_liberal - aujourdhui.garantie_vieillesse, base + caisse,
    "la cible");
  const { niveaux } = fluxDesSystemes(simulateur, artisan).notionnel_liberal;
  proche(niveaux.get(2030), simulateur.macro.coefficientPrix(2026, 2030)
    * (base * indice(2026, 2030) + caisse), "2030");
});

// -- le chemin, année après année ------------------------------------------------

test("le chemin dit, année après année, ce que les caisses servent, du départ ou de la bascule", () => {
  const enRoute = simple("salarie_prive_non_cadre", { annee_naissance: 1964 });
  for (const [carriere, premiere] of [[enRoute, 2029], [retraite, 2026]]) {
    const { niveaux } = fluxDesSystemes(simulateur, carriere).notionnel_liberal;
    const chemin = cheminDeLaProposition(simulateur, carriere, 2040);
    assert.deepEqual(chemin.map(({ annee }) => annee),
      Array.from({ length: 2041 - premiere }, (_, rang) => premiere + rang));
    for (const { annee, pension, rente } of chemin) {
      proche(pension + rente, niveaux.get(annee), String(annee));
    }
  }
});

test("une petite pension est portée au plancher chaque année, dès 65 ans", () => {
  // Née en 1962, partie à soixante-trois ans en 2025, après dix ans à la moitié du
  // salaire moyen. La garantie d'une personne seule est de 800 € et 250 €
  // d'isolement par mois, en euros de 2026, et suit les prix ; une petite
  // pension en est retirée en entier (`garantie.js`) : les deux font le plancher.
  const { macro, parametres } = simulateur;
  assert.equal(parametres.situation_foyer, "seul");
  const petite = simulateur.simuler(simulateur.carriereSimple({
    sexe: "F", annee_naissance: 1962, affiliation: "salarie_prive_non_cadre",
    age_debut: 53, age_liquidation: 63, niveau_salaire: 0.5,
  }));
  assert.equal(petite.carriere.anneeLiquidation, 2025);
  const chemin = new Map(cheminDeLaProposition(simulateur, petite, 2040)
    .map((ligne) => [ligne.annee, ligne]));
  assert.equal(chemin.get(2026).garantie, 0.0, "64 ans");
  assert.ok(chemin.get(2026).pension > 0);
  for (const annee of [2027, 2030, 2034, 2040]) {
    const { pension, garantie } = chemin.get(annee);
    proche(pension + garantie, 12 * 1050 * macro.coefficientPrix(2026, annee), String(annee));
  }
});
