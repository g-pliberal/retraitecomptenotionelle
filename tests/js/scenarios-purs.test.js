/**
 * Les scénarios purs, 2 à 5, sont le compte notionnel et rien d'autre : aucune
 * règle de la proposition du parti (le scénario 6) n'y entre, et ce qui n'a pas
 * été cotisé n'y ouvre rien.
 *
 * Aucune valeur attendue ne vient du moteur :
 *
 * - LE CONTRAT DU DIVISEUR. La pension est le capital divisé par l'espérance de
 *   vie : cette égalité n'est juste que si la pension servie suit, chaque
 *   année, l'indice du compte (COR, septième rapport, 27 janvier 2010, annexe 8
 *   et note 167). La pension d'un scénario rétroactif, divisée par cet indice,
 *   est donc la même toute la retraite, la bascule comprise : le compte y a
 *   toujours existé, et aucune pension n'y a été liquidée sous un autre droit ;
 * - « Aucune cotisation, donc aucun droit dans un système notionnel pur » : la
 *   fiche du statut `sans_activite` (`affiliations.yaml`) ;
 * - LES TAUX de la CNRACL : une retenue de 11,10 % du traitement, et une
 *   contribution de l'employeur de 34,65 % en 2025, relevée de trois points
 *   par an jusqu'en 2028 (décret n° 2025-86 du 30 janvier 2025). Un régime
 *   unique après 2026 est une mesure de la proposition, à 18 % ;
 * - LES CONTRIBUTIONS D'ÉQUILIBRE de l'Agirc-Arrco, prélevées sans ouvrir de
 *   points (accord du 17 novembre 2017, articles 37 et 38) : la CEG, 2,15 % du
 *   salaire sous le plafond (0,86 au salarié, 1,29 à l'employeur) et 2,70 %
 *   au-dessus (1,08 et 1,62) ; la CET, 0,35 % (0,14 et 0,21) du salaire entier
 *   de qui passe le plafond, 47 100 € en 2025. Avant elles, l'AGFF : 2 % sous
 *   le plafond (0,80 et 1,20) ;
 * - LE DIVISEUR est le même pour toute une génération : c'est ce que font la
 *   Suède et l'Italie. Les années qu'il compte à soixante-quatre ans — 23,43,
 *   24,91 et 27,03 pour qui est né en 1960, 1975 et 2000 — sont refaites hors du
 *   moteur, sur les seuls quotients de mortalité de l'INSEE, les deux sexes
 *   réunis (note 199). Le donner selon le niveau de vie est une règle de la
 *   proposition, qui ne vaut que pour elle ;
 * - soixante-quatre ans, l'âge légal du droit en vigueur pour les assurés nés à
 *   compter de 1969 (L. 161-17-2 du code de la sécurité sociale), et
 *   soixante-cinq, celui de la proposition, qui ne vaut que pour elle ;
 * - LES DROITS ACQUIS des scénarios 3 et 5 suivent ce que le README en dit :
 *   figés « au contributif seul », car « ce qui n'a pas été cotisé n'existe
 *   pas » — ni maladie, ni service national, ni AVPF, ni chômage, sauf les
 *   points que l'Unédic paie — ; « qui a liquidé avant la bascule garde sa
 *   pension telle quelle », et une pension prise en 2026 relève de la réforme,
 *   comme dans la proposition ;
 * - LES ASSURANCES SOCIALES DE 1941 À 1944. « Les retraites et pensions de
 *   vieillesse des assurances sociales sont constituées sous le régime de la
 *   répartition », au 1er janvier 1941 (loi du 14 mars 1941, article 9, JO de
 *   l'État français du 15 mars 1941, page 1167). « Le montant de la double
 *   cotisation », « 8 p. 100 du salaire annuel de base, est divisé en deux
 *   parts égales », « l'une à la couverture du risque vieillesse » (loi du
 *   5 avril 1928, article 2, paragraphe 3, dans sa rédaction du 30 avril 1930) :
 *   quatre pour cent, deux pour l'assuré, deux pour l'employeur ;
 * - cent soixante-neuf trimestres, la durée requise de l'assuré né de septembre
 *   à décembre 1961, cent soixante-huit celle de qui est né plus tôt dans
 *   l'année (L. 161-17-3 du même code) ; cent soixante-dix « pour les assurés
 *   nés entre le 1er janvier 1963 et le 31 mars 1965 », cent soixante et onze
 *   « entre le 1er avril 1965 et le 31 décembre 1965 », cent soixante-douze « à
 *   partir du 1er janvier 1966 », pour les pensions prenant effet à compter du
 *   1er septembre 2026 (loi n° 2025-1403 du 30 décembre 2025, article 105).
 *
 *     node --test tests/js/scenarios-purs.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { niveauxNotionnels } from "../../moteur/js/cycle-de-vie.js";
import { appels } from "../../moteur/js/droit/liquidation.js";
import { RevalorisationServie } from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8"));

const RETROACTIFS = ["notionnel_retroactif", "notionnel_retroactif_employeur"];
const PROSPECTIFS = ["notionnel_prospectif", "notionnel_prospectif_employeur"];
const PROPOSITION = "notionnel_liberal";
const BASCULE = PARAMETRES_DEFAUT.annee_bascule;

const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });

/** Comme `pytest.approx` : 10⁻⁹ relatif, un dix-millième d'euro absolu. */
const proche = (lu, attendu, message) => assert.ok(
  Math.abs(lu - attendu) <= Math.max(1e-4, 1e-9 * Math.abs(attendu)),
  `${message} : ${lu} au lieu de ${attendu}`);

/** L'indice du compte de `depuis` à `jusqua`, année par année : le produit des
 *  taux que le compte reçoit, sans passer par la règle des pensions servies. */
function indiceDuCompte(depuis, jusqua, sur = simulateur) {
  let indice = 1.0;
  for (let annee = depuis + 1; annee <= jusqua; annee += 1) {
    indice *= 1.0 + sur.indexation.taux(annee).taux;
  }
  return indice;
}

/** Les niveaux annuels de la pension d'un scénario, jusqu'en `derniere`. */
function niveaux(comparaison, scenario, derniere, sur = simulateur) {
  const servie = new RevalorisationServie(
    sur, sur.parametres.annee_debut_repartition, derniere);
  return niveauxNotionnels(sur, comparaison, scenario, servie, new Map(), derniere);
}

// Né en 1950, parti à soixante ans en 2010 : seize ans avant la bascule.
const retraite = simulateur.simuler(simulateur.carriereSimple({
  sexe: "H", annee_naissance: 1950, affiliation: "salarie_prive_non_cadre",
  age_debut: 20, age_liquidation: 60, niveau_salaire: 1.0,
}));

test("dans un scénario rétroactif pur, la pension servie suit l'indice du compte toute la retraite", () => {
  for (const scenario of RETROACTIFS) {
    const servis = niveaux(retraite, scenario, 2050);
    const depart = retraite[scenario].pension_annuelle;
    for (const annee of [2010, 2025, BASCULE, BASCULE + 1, 2035, 2050]) {
      proche(servis.get(annee), depart * indiceDuCompte(2010, annee), `${scenario} ${annee}`);
    }
  }
});

test("ce qu'un scénario rétroactif pur sert vaut le capital, au taux du compte et sur la vie du diviseur", () => {
  // L'espérance de vie du diviseur, année pleine par année pleine puis la
  // fraction : autant d'années de pension, chacune ramenée au départ par
  // l'indice du compte, rendent le capital.
  for (const scenario of RETROACTIFS) {
    const { capital_notionnel: capital, conversion } = retraite[scenario];
    const servis = niveaux(retraite, scenario, 2010 + Math.ceil(conversion.diviseur));
    let rendu = 0.0;
    for (let rang = 0; rang < conversion.diviseur; rang += 1) {
      const part = Math.min(1.0, conversion.diviseur - rang);
      rendu += part * servis.get(2010 + rang) / indiceDuCompte(2010, 2010 + rang);
    }
    proche(rendu, capital, scenario);
  }
});

test("la pension d'aujourd'hui d'un scénario rétroactif pur suit la même règle, passé la bascule", () => {
  const demain = new Simulateur(paquet, { ...PARAMETRES_DEFAUT, annee_courante: 2040 });
  const comparaison = demain.simuler(demain.carriereSimple({
    sexe: "H", annee_naissance: 1950, affiliation: "salarie_prive_non_cadre",
    age_debut: 20, age_liquidation: 60, niveau_salaire: 1.0,
  }));
  for (const scenario of RETROACTIFS) {
    proche(comparaison.aujourd_hui.notionnels[scenario],
      comparaison[scenario].pension_annuelle * indiceDuCompte(2010, 2040, demain), scenario);
  }
});

test("la transition des pensions en cours est la règle de la proposition, et la sienne seulement", () => {
  // Ce qu'elle fait est dans `transition-des-pensions-en-cours.test.js`.
  assert.deepEqual(Object.values(simulateur.calculs).filter((c) => c.transition)
    .map((c) => c.univers), [PROPOSITION]);
});

test("le statut « sans activité » ne cotise pas, avant la bascule comme après", () => {
  // Né en 1990 : vingt ans avant la bascule… et trente-huit après.
  const inactif = simulateur.simuler(simulateur.carriereSimple({
    sexe: "H", annee_naissance: 1990, affiliation: "sans_activite",
    age_debut: 20, age_liquidation: 64, niveau_salaire: 1.0,
  }));
  for (const scenario of [...RETROACTIFS, ...PROSPECTIFS]) {
    assert.equal(inactif[scenario].capital_notionnel, 0, scenario);
    assert.equal(inactif[scenario].pension_annuelle, 0, scenario);
  }
  const proposition = inactif[PROPOSITION];
  assert.equal(proposition.garantie_vieillesse.pension_contributive, 0);
  assert.equal(proposition.rente_capitalisation_obligatoire, 0);
});

// Née en 1915, salariée du privé de seize à soixante-cinq ans.
const ancienne = simulateur.carriereSimple({
  sexe: "F", annee_naissance: 1915, affiliation: "salarie_prive_non_cadre",
  age_debut: 16, age_liquidation: 65, niveau_salaire: 1.0,
});

test("de 1941 à 1944, la part vieillesse des assurances sociales entre au compte : elles sont en répartition", () => {
  const comparaison = simulateur.simuler(ancienne);
  for (const [scenario, taux] of [["notionnel_retroactif", 0.02],
    ["notionnel_retroactif_employeur", 0.04], [PROPOSITION, 0.04]]) {
    const lignes = comparaison[scenario].compte.cotisations;
    assert.equal(lignes[0].annee, 1941, scenario);
    for (const ligne of lignes.slice(0, 4)) {
      const plafond = simulateur.macro.plafond_securite_sociale.valeur(ligne.annee);
      assert.ok(ligne.revenu > 0, `${scenario}, ${ligne.annee}`);
      proche(ligne.cotisation, taux * Math.min(ligne.revenu, plafond), `${scenario}, ${ligne.annee}`);
      assert.equal(ligne.hors_repartition, 0.0, `${scenario}, ${ligne.annee}`);
    }
  }
});

test("jusqu'en 1940, les assurances sociales capitalisent : le compte les tient à part", () => {
  for (const [annee, taux] of [[1935, 0.04], [1936, 0.035], [1940, 0.04]]) {
    const ligne = simulateur.constructeurEmployeur.cotisationAnnuelle(ancienne, annee);
    const plafond = simulateur.macro.plafond_securite_sociale.valeur(annee);
    assert.equal(ligne.cotisation, 0.0, `${annee}`);
    proche(ligne.hors_repartition, taux * Math.min(ligne.revenu, plafond), `${annee}`);
  }
});

test("cesser toute activité après la bascule vaut la même pension, dite par le statut ou par une interruption", () => {
  // Salarié à vingt-deux ans, en 1997 ; plus rien de cinquante-huit ans au
  // départ, de 2033 à 2039.
  const communes = { sexe: "H", annee_naissance: 1975, age_liquidation: 64 };
  const parLeStatut = simulateur.simuler(simulateur.carriereParcours({
    ...communes,
    metiers: [
      { affiliation: "salarie_prive_non_cadre", age_debut: 22, niveau_salaire: 1.0 },
      { affiliation: "sans_activite", age_debut: 58, niveau_salaire: 1.0 },
    ],
  }));
  const interruptions = new Map();
  for (let annee = 2033; annee <= 2039; annee += 1) interruptions.set(annee, "sans_activite");
  const parLInterruption = simulateur.simuler(simulateur.carriereSimple({
    ...communes, affiliation: "salarie_prive_non_cadre", age_debut: 22, niveau_salaire: 1.0,
    interruptions,
  }));
  for (const scenario of [...RETROACTIFS, ...PROSPECTIFS, PROPOSITION]) {
    const { compte } = parLeStatut[scenario];
    for (const { annee, cotisation } of compte.cotisations) {
      if (annee >= 2033) assert.equal(cotisation, 0, `${scenario} ${annee}`);
    }
    proche(parLeStatut[scenario].compte.capital, parLInterruption[scenario].compte.capital, scenario);
  }
});

test("les droits acquis d'un scénario prospectif se convertissent à l'âge légal du droit, non à celui de la proposition", () => {
  assert.equal(PARAMETRES_DEFAUT.age_reference_fixe, 64);
  assert.equal(PARAMETRES_DEFAUT.age_legal_liberal, 65);
  // Né en 1975, il part à soixante-cinq ans : un an après l'âge légal.
  const carriere = simulateur.carriereSimple({
    sexe: "H", annee_naissance: 1975, affiliation: "salarie_prive_non_cadre",
    age_debut: 22, age_liquidation: 65, niveau_salaire: 1.0,
  });
  const comparaison = simulateur.simuler(carriere);
  for (const scenario of PROSPECTIFS) {
    const acquis = comparaison[scenario].droits_acquis;
    assert.equal(acquis.age_conversion, 64, scenario);
    const { diviseur } = simulateur.convertisseur.coefficient(64, BASCULE, null, 1,
      simulateur.convertisseur.populationPourPension(acquis.pension_figee, BASCULE, carriere));
    proche(acquis.capital_a_la_bascule, acquis.pension_figee * diviseur, scenario);
  }
});

test("après la bascule, le compte d'un scénario pur reçoit ce que le régime prélève, non le taux d'un régime unique", () => {
  const comparaison = simulateur.simuler(simulateur.carriereSimple({
    sexe: "F", annee_naissance: 1975, affiliation: "fonctionnaire_territorial_hospitalier",
    age_debut: 21, age_liquidation: 64, niveau_salaire: 0.8, part_primes: 0.0,
  }));
  /** Ce qu'une année verse au compte, rapporté au traitement. */
  const taux = (scenario, annee) => {
    const { cotisation } = comparaison[scenario].compte.cotisations
      .find((ligne) => ligne.annee === annee);
    return cotisation / comparaison.carriere.lignes.find((ligne) => ligne.annee === annee).revenu;
  };
  for (const [annee, employeur] of [[2027, 0.4065], [2030, 0.4365]]) {
    for (const [rang, scenarios] of [RETROACTIFS, PROSPECTIFS].entries()) {
      const [salarial, entier] = scenarios;
      proche(taux(salarial, annee), 0.1110, `part salariale, ${annee}, ${rang}`);
      proche(taux(entier, annee), 0.1110 + employeur, `les deux parts, ${annee}, ${rang}`);
    }
    proche(taux(PROPOSITION, annee), 0.18, `la proposition, ${annee}`);
  }
});

test("le compte d'un scénario pur porte aussi ce que l'Agirc-Arrco prélève sans points ; la proposition, non", () => {
  const PLAFOND_2025 = 47100;
  const comparer = (affiliation, niveau) => simulateur.simuler(simulateur.carriereSimple({
    sexe: "H", annee_naissance: 1975, affiliation, age_debut: 21, age_liquidation: 64,
    niveau_salaire: niveau,
  }));
  const verse = (comparaison, scenario, annee) => comparaison[scenario].compte.cotisations
    .find((ligne) => ligne.annee === annee).cotisation;
  const revenu = (comparaison, annee) => comparaison.carriere.lignes
    .find((ligne) => ligne.annee === annee).revenu;
  const [salarial, entier] = RETROACTIFS;

  // Jusqu'à la bascule, la proposition porte les taux réels du scénario 4, sans elles.
  const modeste = comparer("salarie_prive_non_cadre", 0.8);
  assert.ok(revenu(modeste, 2025) < PLAFOND_2025);
  for (const [annee, taux] of [[2025, 0.0215], [2005, 0.0200]]) {
    proche(verse(modeste, entier, annee) - verse(modeste, PROPOSITION, annee),
      taux * revenu(modeste, annee), `sous le plafond, ${annee}`);
  }
  // 6,90 % et 0,40 % au régime général, 3,15 % à l'Agirc-Arrco, 0,86 % de CEG ;
  // la part du salarié à l'Agirc-Arrco est au fichier un quotient arrondi.
  const salariale = verse(modeste, salarial, 2025) / revenu(modeste, 2025);
  assert.ok(Math.abs(salariale - 0.1131) < 1e-7, `la part du salarié : ${salariale}`);
  // Et chacun paie la sienne : à l'employeur, 8,55 % et 2,02 % au régime
  // général, 4,72 % à l'Agirc-Arrco, 1,29 % de CEG. Le détail du compte de qui
  // verse quoi le dit comme la paie.
  const detail = modeste[entier].compte.cotisations.find((ligne) => ligne.annee === 2025);
  const patronale = detail.part_employeur / revenu(modeste, 2025);
  assert.ok(Math.abs(patronale - 0.1658) < 1e-7, `la part de l'employeur : ${patronale}`);
  for (const ligne of modeste[entier].compte.cotisations) {
    proche(ligne.cotisation - ligne.part_employeur, verse(modeste, salarial, ligne.annee),
      `la part du salarié au détail des deux parts, ${ligne.annee}`);
  }

  const cadre = comparer("salarie_prive_cadre", 2.0);
  const paie = revenu(cadre, 2025);
  assert.ok(paie > PLAFOND_2025);
  proche(verse(cadre, entier, 2025) - verse(cadre, PROPOSITION, 2025),
    0.0215 * PLAFOND_2025 + 0.0270 * (paie - PLAFOND_2025) + 0.0035 * paie, "au-dessus");

  // Un agent public n'en paie pas, et la proposition garde 18 % après la bascule.
  const agent = comparer("fonctionnaire_territorial_hospitalier", 1.0);
  proche(verse(agent, entier, 2025), verse(agent, PROPOSITION, 2025), "l'agent territorial");
  proche(verse(modeste, PROPOSITION, 2030), 0.18 * revenu(modeste, 2030), "la proposition, 2030");
});

test("un scénario pur divise par la table de tous ; la proposition, par celle du niveau de vie", () => {
  for (const [naissance, annees] of [[1960, 23.43], [1975, 24.91], [2000, 27.03]]) {
    const [smic, moyen, cadre] = [["salarie_prive_non_cadre", 0.5], ["salarie_prive_non_cadre", 1.0],
      ["salarie_prive_cadre", 2.0]].map(([affiliation, niveau_salaire]) => simulateur.simuler(
      simulateur.carriereSimple({
        sexe: "H", annee_naissance: naissance, affiliation, niveau_salaire,
        age_debut: 21, age_liquidation: 64,
      })));
    const retroactifs = naissance + 64 < BASCULE ? RETROACTIFS : [...RETROACTIFS, ...PROSPECTIFS];
    for (const scenario of retroactifs) {
      for (const comparaison of [smic, moyen, cadre]) {
        const { diviseur } = comparaison[scenario].conversion;
        assert.ok(Math.abs(diviseur - annees) < 0.01, `${naissance} ${scenario} : ${diviseur}`);
      }
    }
    // Le cadre vit plus longtemps que le salarié au Smic : la proposition en tient compte.
    const [modeste, median, aise] = [smic, moyen, cadre].map(
      (comparaison) => comparaison[PROPOSITION].conversion.diviseur);
    assert.ok(modeste < median && median < aise, `${naissance} : ${modeste}, ${median}, ${aise}`);
  }
});

test("l'âge légal de la proposition ne déplace aucun scénario pur", () => {
  const autre = new Simulateur(paquet, { ...PARAMETRES_DEFAUT, age_legal_liberal: 67 });
  const options = {
    sexe: "F", annee_naissance: 1980, affiliation: "salarie_prive_non_cadre",
    age_debut: 22, age_liquidation: 64, niveau_salaire: 0.8,
  };
  const un = simulateur.simuler(simulateur.carriereSimple(options));
  const deux = autre.simuler(autre.carriereSimple(options));
  for (const scenario of ["actuel", ...RETROACTIFS, ...PROSPECTIFS]) {
    assert.equal(deux[scenario].pension_annuelle, un[scenario].pension_annuelle, scenario);
  }
  assert.notEqual(deux[PROPOSITION].pension_annuelle, un[PROPOSITION].pension_annuelle);
});

// -- les droits acquis des scénarios 3 et 5 --------------------------------------

/** Née en 1975, salariée au salaire moyen de vingt-deux à soixante-quatre ans,
 *  avec `motif` de 2005 à 2008 ; sans interruption si `motif` est nul. */
function salarieeAvec(motif, autres = {}) {
  const interruptions = new Map();
  if (motif !== null) {
    for (let annee = 2005; annee <= 2008; annee += 1) interruptions.set(annee, motif);
  }
  return simulateur.simuler(simulateur.carriereSimple({
    sexe: "F", annee_naissance: 1975, affiliation: "salarie_prive_non_cadre",
    age_debut: 22, age_liquidation: 64, niveau_salaire: 1.0, interruptions, ...autres,
  }));
}

test("les droits acquis sont figés au contributif seul : une période que personne n'a cotisée n'y ajoute rien", () => {
  const rien = salarieeAvec("sans_activite");
  for (const motif of ["maladie", "service_militaire", "education_enfant", "chomage_non_indemnise"]) {
    const lue = salarieeAvec(motif, motif === "education_enfant" ? { nombre_enfants: 1 } : {});
    for (const scenario of PROSPECTIFS) {
      proche(lue[scenario].droits_acquis.pension_figee, rien[scenario].droits_acquis.pension_figee,
        `${scenario} ${motif}`);
    }
  }
});

test("du chômage indemnisé, les droits acquis gardent les points que l'Unédic a payés, et eux seuls", () => {
  const rien = salarieeAvec("sans_activite");
  const chomage = salarieeAvec("chomage_indemnise");
  // Posé à la main : 6 % de son salaire d'avant, le taux de la tranche 1 à
  // l'Arrco, au prix d'achat du point de chaque année ; puis la valeur du point
  // Agirc-Arrco au 1er janvier 2026 (Agirc-Arrco, paramètres du régime).
  const prixDAchat = { 2005: 12.66, 2006: 13.0271, 2007: 13.5091, 2008: 13.9684 };
  const points = Object.entries(prixDAchat).reduce((total, [annee, prix]) => total
    + chomage.carriere.lignes.find((ligne) => ligne.annee === Number(annee)).revenu_reference
      * 0.06 / prix, 0.0);
  for (const scenario of PROSPECTIFS) {
    const figee = (comparaison) => comparaison[scenario].droits_acquis.pension_figee;
    proche(figee(chomage) - figee(rien), points * 1.4386, scenario);
    assert.ok(figee(chomage) < figee(salarieeAvec(null)), scenario);
  }
});

test("une pension servie avant la bascule la traverse telle quelle, et n'entre pas dans les droits figés", () => {
  // Militaire de vingt à quarante ans, pensionné depuis 2015, puis salarié du
  // privé jusqu'à soixante-quatre ans ; et le même salarié, sans l'armée.
  const communes = { sexe: "H", annee_naissance: 1975, age_liquidation: 64 };
  const prive = { affiliation: "salarie_prive_non_cadre", age_debut: 40, niveau_salaire: 1.0 };
  const militaire = simulateur.simuler(simulateur.carriereParcours({
    ...communes, metiers: [{ affiliation: "militaire", age_debut: 20, niveau_salaire: 1.0 }, prive],
  }));
  const seul = simulateur.simuler(simulateur.carriereParcours({ ...communes, metiers: [prive] }));
  const servie = militaire.actuel.pensions_par_regime.find(
    ({ regime }) => regime === "fonction_publique_etat");
  assert.equal(servie.date_effet, "2015-01-01");
  for (const scenario of PROSPECTIFS) {
    const lu = militaire[scenario];
    proche(lu.droits_acquis.pension_figee, seul[scenario].droits_acquis.pension_figee, scenario);
    proche(lu.pension_deja_servie, servie.montant, scenario);
    proche(lu.pension_annuelle, lu.capital_notionnel / lu.conversion.diviseur + servie.montant,
      scenario);
    assert.equal(seul[scenario].pension_deja_servie, 0, scenario);
  }
});

test("cette pension-là garde les prix après le dernier départ, le compte sert le reste à son indice", () => {
  const militaire = simulateur.simuler(simulateur.carriereParcours({
    sexe: "H", annee_naissance: 1975, age_liquidation: 64,
    metiers: [{ affiliation: "militaire", age_debut: 20, niveau_salaire: 1.0 },
      { affiliation: "salarie_prive_non_cadre", age_debut: 40, niveau_salaire: 1.0 }],
  }));
  const depart = militaire.carriere.anneeLiquidation;
  for (const scenario of PROSPECTIFS) {
    const { pension_annuelle: pension, pension_deja_servie: servie } = militaire[scenario];
    const annee = depart + 12;
    proche(niveaux(militaire, scenario, annee).get(annee),
      (pension - servie) * indiceDuCompte(depart, annee)
        + servie * simulateur.macro.coefficientPrix(depart, annee), scenario);
  }
});

test("qui liquide avant la bascule garde sa pension ; qui liquide en 2026 relève de la réforme", () => {
  const parti = (age_liquidation) => simulateur.simuler(simulateur.carriereSimple({
    sexe: "H", annee_naissance: 1963, affiliation: "salarie_prive_non_cadre",
    age_debut: 20, age_liquidation, niveau_salaire: 1.0,
  }));
  // Né en janvier 1963 : soixante-deux ans et neuf mois en octobre 2025,
  // soixante-trois et demi en juillet 2026.
  const avant = parti(62.75);
  const apres = parti(63.5);
  assert.equal(avant.carriere.anneeLiquidation, BASCULE - 1);
  assert.equal(apres.carriere.anneeLiquidation, BASCULE);
  for (const scenario of PROSPECTIFS) {
    assert.equal(avant[scenario].pension_annuelle, avant.actuel.pension_annuelle, scenario);
    assert.equal(avant[scenario].droits_acquis, null, scenario);
    const lu = apres[scenario];
    assert.notEqual(lu.droits_acquis, null, scenario);
    proche(lu.pension_annuelle, lu.capital_notionnel / lu.conversion.diviseur, scenario);
    proche(lu.capital_notionnel, lu.compte.capital + lu.droits_acquis.capital, scenario);
  }
});

test("qui a passé l'âge de référence à la bascule convertit ses droits à son âge, non plus tôt", () => {
  // Né en janvier 1955, il a soixante-dix ans et onze mois révolus au 1er
  // janvier 2026 et part à soixante-treize ans : ses droits n'ont pas pu être
  // servis plus tôt.
  const comparaison = simulateur.simuler(simulateur.carriereSimple({
    sexe: "H", annee_naissance: 1955, affiliation: "salarie_prive_non_cadre",
    age_debut: 22, age_liquidation: 73, niveau_salaire: 1.0,
  }));
  for (const scenario of PROSPECTIFS) {
    proche(comparaison[scenario].droits_acquis.age_conversion, 70 + 11 / 12, scenario);
  }
});

test("le jour de la bascule, qui a passé l'âge de référence y reçoit la pension que le droit lui servait, surcote comprise", () => {
  // Rien n'a encore été cotisé sous la réforme, et l'assuré n'anticipe plus
  // rien : ses droits acquis sont sa pension du 1er janvier 2026. La surcote en
  // est, « la durée d'assurance ayant donné lieu à cotisations à la charge de
  // l'assuré » après l'âge légal (L. 351-1-2 du code de la sécurité sociale ;
  // L. 14, III, du code des pensions). Sans enfant, ni interruption, ni minimum.
  for (const [affiliation, annee_naissance] of [["salarie_prive_non_cadre", 1955],
    ["fonctionnaire_etat", 1960], ["medecin_liberal", 1957], ["artisan", 1959]]) {
    const comparaison = simulateur.simuler(simulateur.carriereSimple({
      sexe: "H", annee_naissance, affiliation, niveau_salaire: 1.0, age_debut: 22,
      age_liquidation: BASCULE - annee_naissance - 1 / 12,
    }));
    assert.equal(comparaison.carriere.anneeLiquidation, BASCULE);
    assert.equal(comparaison.carriere.moisLiquidation, 1);
    for (const scenario of PROSPECTIFS) {
      proche(comparaison[scenario].pension_annuelle, comparaison.actuel.pension_annuelle,
        `${affiliation} ${scenario}`);
    }
  }
});

test("les scénarios 3 et 5 figent les mêmes droits, d'un seul calcul", () => {
  // Ils ne diffèrent que par ce qui alimente le compte APRÈS la bascule. Le
  // départ fait une liquidation ; les droits figés une seconde, ou deux de plus
  // à qui a passé soixante ans, dont la surcote peut relever la pension.
  for (const [naissance, attendus] of [[1975, 2], [1963, 3]]) {
    const carriere = simulateur.carriereSimple({
      sexe: "H", annee_naissance: naissance, affiliation: "salarie_prive_non_cadre",
      age_debut: 21, age_liquidation: 65, niveau_salaire: 1.0,
    });
    const avant = appels();
    const comparaison = simulateur.simuler(carriere);
    assert.equal(appels() - avant, attendus, `né en ${naissance}`);
    const [salarial, entier] = PROSPECTIFS.map((cle) => comparaison[cle]);
    assert.deepEqual(entier.droits_acquis, salarial.droits_acquis);
    assert.ok(entier.compte.capital > salarial.compte.capital);
  }
});

test("la liquidation fictive garde le mois de naissance : la durée requise est celle de l'assuré", () => {
  const requis = (mois_naissance) => {
    const carriere = simulateur.carriereSimple({
      sexe: "H", annee_naissance: 1961, mois_naissance, affiliation: "salarie_prive_non_cadre",
      age_debut: 22, age_liquidation: 67, niveau_salaire: 1.0,
    });
    const figee = simulateur.scenarioNotionnel.carriereFigee(carriere, BASCULE, new Set());
    assert.equal(figee.anneeLiquidation, BASCULE);
    assert.equal(figee.moisLiquidation, 1);
    assert.equal(figee.mois_naissance, mois_naissance);
    return simulateur.scenarioActuel.calculer(figee, true, false, false, false, false, "fictive")
      .trimestres_requis;
  };
  assert.equal(requis(1), 168);
  assert.equal(requis(11), 169);
});

test("les droits acquis se divisent par la durée que la loi oppose à la pension à venir, non au jour fictif", () => {
  // La loi du 30 décembre 2025, en vigueur à la bascule, a déjà fixé la durée
  // des pensions prenant effet à compter du 1er septembre 2026 ; seul le jour
  // fictif, le 1er janvier, renvoie à la table de 2023.
  const lue = (annee_naissance, mois_naissance, age_liquidation) => {
    const carriere = simulateur.carriereSimple({
      sexe: "H", annee_naissance, mois_naissance, affiliation: "salarie_prive_non_cadre",
      age_debut: 18, age_liquidation, niveau_salaire: 1.0,
    });
    const figee = simulateur.scenarioNotionnel.carriereFigee(carriere, BASCULE, new Set());
    return simulateur.scenarioActuel.calculer(figee, true, false, false, false, false, "fictive")
      .trimestres_requis;
  };
  assert.equal(lue(1964, 1, 64), 170);
  assert.equal(lue(1965, 3, 64), 170);
  assert.equal(lue(1965, 4, 64), 171);
  assert.equal(lue(1966, 1, 64), 172);
  // Parti en juillet 2026, avant elle : 171 trimestres, la table de 2023.
  assert.equal(lue(1964, 1, 62.5), 171);

  // Et la pension la porte : à l'État, les trois quarts du traitement, au prorata
  // de la durée des services sur elle (L. 13 du code des pensions). Recruté le
  // 1er janvier 1990, l'assuré a trente-six ans de services à la bascule.
  for (const [annee_naissance, mois_naissance, duree] of [[1965, 3, 170], [1965, 4, 171], [1966, 1, 172]]) {
    const carriere = simulateur.carriereSimple({
      sexe: "H", annee_naissance, mois_naissance, affiliation: "fonctionnaire_etat",
      age_debut: 1990 - annee_naissance - (mois_naissance - 1) / 12, age_liquidation: 65,
      niveau_salaire: 1.0,
    });
    const traitement = carriere.lignes.find(({ annee }) => annee === BASCULE - 1).revenu;
    const comparaison = simulateur.simuler(carriere);
    for (const scenario of PROSPECTIFS) {
      proche(comparaison[scenario].droits_acquis.pension_figee,
        traitement * 0.75 * (36 * 4) / duree, `${scenario} ${annee_naissance}-${mois_naissance}`);
    }
  }
});

test("la liquidation fictive garde la date d'entrée : le régime est celui de l'assuré", () => {
  // Recruté à la RATP en octobre 2023, après la fermeture de son régime
  // spécial (loi n° 2023-270, article 1er) : il est au régime général.
  const carriere = simulateur.carriereParcours({
    sexe: "H", annee_naissance: 2000, age_liquidation: 64,
    metiers: [{ affiliation: "agent_ratp", age_debut: 23.75, niveau_salaire: 1.0 }],
  });
  const figee = simulateur.scenarioNotionnel.carriereFigee(carriere, BASCULE, new Set());
  const { pensions_par_regime: pensions } = simulateur.scenarioActuel.calculer(
    figee, true, false, false, false, false, "fictive");
  assert.deepEqual(pensions.filter(({ montant }) => montant > 0).map(({ regime }) => regime).sort(),
    ["agirc_arrco", "regime_general"]);
});
