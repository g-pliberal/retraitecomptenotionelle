/**
 * Ce que la caisse des navigants compte des années sans vol (fiche
 * `crpn_annees_sans_vol`), servi par le moteur comme le texte l'écrit.
 *
 * Depuis 2012, la pension ne compte que les « annuités validées à titre
 * onéreux » (code des transports, R. 6527-43), et le salaire moyen divise « la
 * somme des salaires indexés par le nombre d'annuités validées à titre
 * onéreux » (R. 6527-36) ; l'ouverture du droit et la décote lisent, elles,
 * « les services valables » (R. 6527-21 et R. 6527-22), où le congé de
 * maternité et le service militaire de qui a vingt ans de services entrent
 * sans cotisation (R. 6527-28, 6° et 11°). « La validation gratuite de périodes
 * n'a, en revanche, aucune incidence sur le montant de vos droits à pension »
 * (notice de la caisse, janvier 2026).
 *
 * Le chômage que l'Unédic indemnise compte « sur la base d'un salaire
 * recomposé, qui est calculé […] en divisant le montant des cotisations versées
 * par cet organisme par le taux des cotisations » de la caisse (R. 6527-30,
 * 7°), depuis le 1er janvier 1997 (notice). L'Unédic cotise sur « 60 % du
 * salaire journalier de référence, limité à 4 fois le plafond », aux taux de
 * l'Arrco jusqu'à un plafond et de l'Agirc au-delà, appel compris, sans
 * dépasser celui de la caisse (conventions du 24 mai 2006, du 4 décembre 2009
 * et du 14 octobre 2022, articles 3 et 4).
 *
 * L'employeur maintient au malade « son salaire mensuel garanti pendant le mois
 * au cours duquel est survenue l'incapacité et pendant les trois mois
 * suivants », puis « la moitié de ce salaire pendant les trois mois suivant »
 * (L. 6526-1), et six mois et six mois à l'accidenté (L. 6526-2) ; ces mois
 * comptent sur le salaire versé (R. 6527-29, 1°). Au-delà, depuis 2012, ceux
 * que la prévoyance obligatoire indemnise (R. 6527-29, 2°).
 *
 * Chaque attendu est posé à la main sur ces textes, les plafonds annuels de la
 * sécurité sociale et les taux publiés. Le navigant naît en janvier 1972, vole
 * depuis janvier 1998 et part en janvier 2027, à cinquante-cinq ans : trente
 * annuités font le taux plein, 5 % de moins par annuité manquante (R. 6527-22).
 * Ce que l'année porte au salaire moyen se lit sur une carrière plus courte,
 * depuis janvier 2003 : passé vingt-cinq annuités, les moins bonnes n'y comptent
 * qu'en partie (`crpn-vingt-cinq-meilleures.test.js`).
 *
 *     node --test tests/js/crpn-annees-sans-vol.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere, salaireMoyenAnnuel } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT, PartCotisation } from "../../moteur/js/config.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const macro = new DonneesMacro(paquet);
const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });
const moteur = simulateur.scenarioActuel;
const NAVIGANT = "personnel_navigant";

const rang = ([annee, mois]) => annee * 12 + mois - 1;

/**
 * Le navigant de ces tests : `sans`, le motif de ses années sans vol, `{2005: "maternite"}` ;
 * `emplois`, son statut et le mois où il commence, quand il en a d'autres.
 */
function carriere({
  ne = [1972, 1], emplois = [[NAVIGANT, [1998, 1]]], depart = [2027, 1], sans = {},
  niveau = 2.0, enfants = 0,
} = {}) {
  const age = (date) => (rang(date) - rang(ne)) / 12;
  return Carriere.depuisParcours({
    annee_naissance: ne[0], mois_naissance: ne[1], jour_naissance: 1, sexe: "F",
    metiers: emplois.map(([affiliation, debut]) => (
      { affiliation, age_debut: age(debut), niveau_salaire: niveau })),
    age_liquidation: age(depart), macro, nombre_enfants: enfants,
    interruptions: new Map(Object.entries(sans).map(([annee, motif]) => [Number(annee), motif])),
  });
}

/** Ses pensions, par régime ; vide quand le départ lui est refusé. */
function pensions(options) {
  const resultat = moteur.calculer(
    options instanceof Carriere ? options : carriere(options));
  return new Map((resultat.liquidation_ouverte ? resultat.pensions_par_regime : [])
    .map((pension) => [pension.regime, pension]));
}

/**
 * Ce que la caisse lui liquide : ses `annuites`, la `somme` des salaires qu'elles portent, aux
 * euros du départ, ses deux tranches réunies, et la part que la décote laisse à sa pension,
 * `taux`.
 */
function laCaisse(options) {
  const servies = pensions(options);
  const pension = servies.get("crpnpac");
  if (pension === undefined || !pension.navigants) {
    return null;
  }
  const [trimestres, taux] = pension.navigants;
  const moyen = [pension, servies.get("crpnpac_tranche_2")].reduce((total, { detail }) => (
    total + Number(detail.match(/SR ([\d,.]+) €/)[1].replaceAll(",", ""))), 0);
  return { annuites: trimestres / 4, somme: moyen * trimestres / 4, taux, montant: pension.montant };
}

/** Ce qu'un euro de cette année vaut au départ de 2027, à l'indice du modèle. */
const indice = (annee) => macro.coefficientRevalorisationPorteeAuCompte(annee, 2027, 1);

/** Le salaire que l'année sans vol aurait valu. */
const salaireDe = (annee, options = {}) => (
  carriere(options).lignes.find((ligne) => ligne.annee === annee).revenu);

const proche = (valeur, attendu, message, ecart = 0.001) => assert.ok(
  Math.abs(valeur - attendu) <= ecart, `${message} : ${valeur} au lieu de ${attendu}`);

/** Une carrière de vingt-quatre ans, dont chaque annuité compte en entier. */
const COURTE = { emplois: [[NAVIGANT, [2003, 1]]] };

/** Les annuités et le salaire que cette année porte à la moyenne, aux euros de l'année. */
function porteALaMoyenne(annee, motif, options = {}) {
  const sans = laCaisse({ ...COURTE, ...options, sans: { [annee]: "sans_activite" } });
  const avec = laCaisse({ ...COURTE, ...options, sans: { [annee]: motif } });
  return {
    annuites: avec.annuites - sans.annuites,
    salaire: (avec.somme - sans.somme) / indice(annee),
  };
}

test("le congé de maternité allonge la durée sans augmenter la pension", () => {
  // Vingt-neuf annuités valables et vingt-huit cotisées : la pension de vingt-huit, 5 % de décote.
  const mere = laCaisse({ sans: { 2005: "maternite" } });
  const sans = laCaisse({ sans: { 2005: "sans_activite" } });
  assert.equal(mere.annuites, 28);
  assert.equal(sans.annuites, 28);
  proche(mere.somme, sans.somme, "la somme des salaires");
  proche(mere.taux, 0.95, "vingt-neuf annuités pour trente");
  proche(sans.taux, 0.90, "vingt-huit annuités pour trente");
  proche(mere.montant, 0.0185 * mere.somme * 0.95, "1,85 % par annuité", 0.02);
});

// [année, plafond annuel, taux appelés par l'Arrco et l'Agirc (l'Agirc-Arrco depuis 2019), taux de
// la caisse] ; l'Agirc appelle 20 % en 2005, plus que les 18 % de la caisse.
for (const [annee, plafond, bas, haut, caisse] of [
  [2005, 30_192, 0.075, 0.18, 0.18],
  [2015, 38_040, 0.0775, 0.2055, 0.2215],
  [2024, 46_368, 0.0787, 0.2159, 0.2364],
]) {
  for (const niveau of [1.2, 2.0, 7.0]) {
    test(`${annee}, salaire ${niveau} : le chômage indemnisé compte à son salaire recomposé`, () => {
      const salaire = salaireDe(annee, { niveau });
      const reference = Math.min(salaire, 4 * plafond);
      const recompose = 0.6 * (Math.min(reference, plafond) * bas
        + Math.max(0, reference - plafond) * haut) / caisse;
      const porte = porteALaMoyenne(annee, "chomage_indemnise", { niveau });
      proche(porte.annuites, 1, "une annuité entière", 1e-9);
      proche(porte.salaire, recompose, "le salaire recomposé", 0.5);
      assert.ok(porte.salaire < 0.55 * salaire, "une petite part du salaire d'avant");
    });
  }
}

test("ce que l'Unédic n'a pas cotisé ne compte qu'à qui le rachète", () => {
  // R. 6527-30 : l'allocation de solidarité, la préretraite du Fonds national de l'emploi, le
  // congé parental pris en entier ; le chômage sans allocation et l'invalidité n'y sont pas.
  const sans = laCaisse({ sans: { 2005: "sans_activite" } });
  for (const motif of ["chomage_non_indemnise", "chomage_solidarite", "preretraite_fne",
    "education_enfant", "invalidite"]) {
    const avec = laCaisse({ sans: { 2005: motif } });
    assert.equal(avec.annuites, 28, motif);
    proche(avec.somme, sans.somme, motif);
    proche(avec.taux, 0.90, motif);
  }
});

test("rien ne compte avant le premier contrat de navigant", () => {
  // « Si ces périodes de chômage sont indemnisées au titre de la rupture d'un contrat de travail
  // de navigant ayant fait l'objet de cotisations à la caisse » ; la grossesse, « dans le cadre de
  // la suspension d'un contrat de travail de navigant » (R. 6527-28, 11° et 15°) ; et c'est
  // l'employeur d'un navigant qui paie le malade (L. 6526-1). Vols depuis 2004.
  const sans = laCaisse({ ...COURTE, sans: { 2003: "sans_activite" } });
  assert.equal(sans.annuites, 23);
  for (const motif of ["chomage_indemnise", "maladie", "accident_travail", "maternite"]) {
    const avec = laCaisse({ ...COURTE, sans: { 2003: motif } });
    assert.equal(avec.annuites, 23, motif);
    proche(avec.taux, sans.taux, motif);
  }
});

test("un relevé tait le salaire du chômeur : celui du dernier vol, porté comme le salaire moyen", () => {
  // Navigant depuis 2003 à 60 000 €, au chômage indemnisé en 2015, dont le relevé ne porte aucun
  // salaire : le salaire de référence est celui de 2014, plafond de 38 040 € et taux de 2015.
  const releve = (motif) => laCaisse(Carriere.depuisReleve({ annee_naissance: 1972, sexe: "F",
    age_liquidation: 55, macro, releve: Array.from({ length: 24 }, (_, rang) => 2003 + rang)
      .map((annee) => (annee === 2015
        ? { annee, affiliation: NAVIGANT, revenu: 0, trimestres: 4, type_periode: motif }
        : { annee, affiliation: NAVIGANT, revenu: 60_000, trimestres: 4 })) }));
  const [sans, avec] = [releve("sans_activite"), releve("chomage_indemnise")];
  assert.deepEqual([sans.annuites, avec.annuites], [23, 24]);
  const reference = 60_000 * salaireMoyenAnnuel(macro, 2015) / salaireMoyenAnnuel(macro, 2014);
  proche((avec.somme - sans.somme) / indice(2015),
    0.6 * (38_040 * 0.0775 + (reference - 38_040) * 0.2055) / 0.2215, "le salaire recomposé", 0.5);
  // Le malade de la même année : huit mois de salaire sur douze.
  proche((releve("maladie").somme - sans.somme) / indice(2015), 8 / 12 * reference, "le malade", 0.5);
});

test("l'Unédic ne cotise à la caisse que depuis 1997", () => {
  const options = { ne: [1967, 1], emplois: [[NAVIGANT, [1993, 1]]], depart: [2022, 1] };
  const annuites = (annee) => laCaisse({ ...options, sans: { [annee]: "chomage_indemnise" } }).annuites;
  assert.equal(annuites(1996), 28);
  assert.equal(annuites(1997), 29);
});

test("avant 2012, le malade compte les sept mois que son employeur paie", () => {
  // Quatre mois de salaire et trois de demi-salaire (L. 424-1 du code de l'aviation civile, puis
  // L. 6526-1) : sept mois, et cinq mois et demi de salaire. Il manque dix-sept mois à trente ans.
  const salaire = salaireDe(2005);
  const porte = porteALaMoyenne(2005, "maladie");
  proche(porte.annuites, 7 / 12, "sept mois", 1e-9);
  proche(porte.salaire, 5.5 / 12 * salaire, "cinq mois et demi de salaire", 0.5);
  proche(laCaisse({ sans: { 2005: "maladie" } }).taux, 1 - 0.05 * 17 / 12, "dix-sept mois");
  // Encore malade l'année d'après : plus rien, sans rachat.
  assert.equal(laCaisse({ sans: { 2005: "maladie", 2006: "maladie" } }).annuites, 27 + 7 / 12);
});

test("depuis 2012, la prévoyance obligatoire prend la suite", () => {
  // Les cinq mois suivants comptent en entier (R. 6527-28, 4°), sur la moitié du salaire, présumée.
  const salaire = salaireDe(2015);
  const porte = porteALaMoyenne(2015, "maladie");
  proche(porte.annuites, 1, "douze mois", 1e-9);
  proche(porte.salaire, 8 / 12 * salaire, "huit mois de salaire", 0.5);
  assert.equal(laCaisse({ sans: { 2015: "maladie", 2016: "maladie" } }).annuites, 29);
});

test("l'accidenté du travail garde six mois de salaire, et six de demi-salaire", () => {
  const salaire = salaireDe(2005);
  const porte = porteALaMoyenne(2005, "accident_travail");
  proche(porte.annuites, 1, "douze mois", 1e-9);
  proche(porte.salaire, 9 / 12 * salaire, "neuf mois de salaire", 0.5);
});

test("le service militaire compte à la décote, avec vingt ans de services", () => {
  // Appelé en 1993, salarié avant et navigant depuis 1998 : trente annuités valables, vingt-neuf
  // cotisées, pas de décote (R. 6527-28, 6°).
  const emplois = [["salarie_prive_non_cadre", [1991, 1]], [NAVIGANT, [1998, 1]]];
  const appele = laCaisse({ emplois, sans: { 1993: "service_militaire" } });
  assert.equal(appele.annuites, 29);
  proche(appele.taux, 1, "trente annuités");
  proche(laCaisse({ emplois }).taux, 0.95, "vingt-neuf annuités");
  // Dix-huit ans de services au 1er janvier 2016, qui ouvrent la pension cette année-là
  // (décret n° 2011-1500, article 26, I) : le service n'y ajoute rien.
  const court = { ne: [1960, 1], depart: [2016, 1],
    emplois: [["salarie_prive_non_cadre", [1979, 1]], [NAVIGANT, [1998, 1]]] };
  assert.equal(laCaisse({ ...court, sans: { 1981: "service_militaire" } }).taux,
    laCaisse(court).taux);
});

test("le service militaire que compte un régime spécial ne compte pas à la caisse", () => {
  // « Si ces services militaires n'ont pas été validés dans un autre régime de retraite »
  // (R. 6527-28, 6°). Né en 1968, à qui vingt-sept annuités font le taux plein (décret
  // n° 2011-1500, article 26, III), appelé en 1988, navigant depuis 2001 et parti à
  // cinquante-neuf ans avec vingt-six annuités cotisées : il en a vingt-sept valables s'il était
  // salarié, vingt-six s'il a été fonctionnaire quinze ans, dont l'État pensionne le service.
  const taux = (statut) => laCaisse({ ne: [1968, 1],
    emplois: [[statut, [1986, 1]], [NAVIGANT, [2001, 1]]],
    sans: { 1988: "service_militaire" } }).taux;
  proche(taux("salarie_prive_non_cadre"), 1, "vingt-sept annuités valables");
  proche(taux("fonctionnaire_etat"), 0.95, "vingt-six annuités");
});

test("de 1984 à 1995, il comptait aussi au montant, avec quinze ans de services", () => {
  // R. 426-13, d, et R. 426-16-1 de 1984 : « pour toute annuité validée définie à l'article
  // R. 426-13, dans la limite de vingt-cinq ». Appelé en 1965, navigant de 1970 à 1990 : vingt
  // et une annuités, au salaire moyen des vingt années cotisées.
  const options = { ne: [1940, 1], depart: [1990, 1],
    emplois: [["salarie_prive_non_cadre", [1960, 1]], [NAVIGANT, [1970, 1]]] };
  const appele = pensions({ ...options, sans: { 1965: "service_militaire" } }).get("crpnpac");
  const sans = pensions(options).get("crpnpac");
  assert.equal(appele.navigants[0] / 4, 21);
  proche(appele.montant / sans.montant, 21 / 20, "une annuité de plus au même salaire", 1e-6);
  // De 1995 à 2011, il faut le racheter (R. 426-14) : appelé en 1966, navigant de 1977 à 1996,
  // parti en janvier 1997, il garde ses vingt annuités.
  const tard = { ...options, ne: [1946, 1], depart: [1997, 1],
    emplois: [["salarie_prive_non_cadre", [1964, 1]], [NAVIGANT, [1977, 1]]] };
  assert.equal(laCaisse({ ...tard, sans: { 1966: "service_militaire" } }).annuites, 20);
});

test("vingt annuités valables ouvrent la pension à cinquante ans", () => {
  // Navigante de 2002 à la fin de 2021, une année sans vol : dix-neuf annuités de vol, et la
  // vingtième de son congé de maternité ou de son chômage indemnisé (R. 6527-21).
  const options = { emplois: [[NAVIGANT, [2002, 1]]], depart: [2022, 1] };
  assert.equal(laCaisse({ ...options, sans: { 2010: "sans_activite" } }), null);
  assert.equal(laCaisse({ ...options, sans: { 2010: "chomage_solidarite" } }), null);
  assert.equal(laCaisse({ ...options, sans: { 2010: "maternite" } }).annuites, 19);
  assert.equal(laCaisse({ ...options, sans: { 2010: "chomage_indemnise" } }).annuites, 20);
});

test("de 1984 à 1995, l'accident payé et le service militaire avancent l'ouverture", () => {
  // R. 426-15-1 et R. 426-15-2 de 1984. Quinze ans de services ouvrent la pension à cinquante
  // ans : quatorze ans de vol et les douze mois que l'employeur paie à l'accidenté, non les sept
  // du malade. Vingt-cinq annuités l'ouvrent dès quarante-cinq ans : vingt-quatre de vol et
  // celle du service militaire, à quarante-six ans, au coefficient de 0,73 (R. 426-18).
  const parti = { ne: [1938, 1], depart: [1988, 1],
    emplois: [[NAVIGANT, [1960, 1]], ["salarie_prive_non_cadre", [1975, 1]]] };
  assert.equal(laCaisse({ ...parti, sans: { 1970: "accident_travail" } }).annuites, 15);
  assert.equal(laCaisse({ ...parti, sans: { 1970: "maladie" } }), null);
  const appele = { ne: [1944, 1], depart: [1990, 1],
    emplois: [["salarie_prive_non_cadre", [1962, 1]], [NAVIGANT, [1966, 1]]] };
  proche(laCaisse({ ...appele, sans: { 1964: "service_militaire" } }).taux, 0.73, "à 46 ans");
  assert.equal(laCaisse(appele), null);
});

test("de 1984 à 1995, le chômeur indemnisé part à cinquante ans comme le navigant en activité", () => {
  // R. 426-15-2 de 1984 : sans quinze ans de services, à cinquante ans, « les affiliés en
  // activité de navigant ou chômeurs indemnisés au titre de la rupture d'un contrat de travail de
  // navigant » affiliés quinze ans plus tôt. Treize ans de vol, puis deux sans emploi.
  const licencie = (motif) => laCaisse({ ne: [1938, 1], depart: [1988, 1],
    emplois: [[NAVIGANT, [1973, 1]]], sans: { 1986: motif, 1987: motif } });
  assert.equal(licencie("chomage_indemnise").annuites, 13);
  assert.equal(licencie("chomage_non_indemnise"), null);
});

test("la bonification des enfants ne compte pas l'annuité gratuite", () => {
  // « B = PSSannuel / 12 x 0,12 % x Min(9000,TT) / 360 », où « TT = temps total en jours validé à
  // titre onéreux » : la caisse l'écrit pour toute pension depuis 2012 (notice 3124), et le texte
  // depuis le 1er novembre 2023 (R. 6527-45). Vingt-quatre ans de vol et un congé de maternité ;
  // plafond mensuel de 2023, 3 666 €.
  const bonification = (depart, debut) => {
    const options = { ne: [1963, 1], depart, emplois: [[NAVIGANT, debut]],
      sans: { 2005: "maternite" } };
    return laCaisse({ ...options, enfants: 3 }).montant
      - pensions({ ...options, enfants: 0 }).get("crpnpac").montant;
  };
  proche(bonification([2023, 10], [1998, 10]), 0.0012 * 3_666 * 12 * 24, "octobre 2023", 0.05);
  proche(bonification([2023, 11], [1998, 11]), 0.0012 * 3_666 * 12 * 24, "novembre 2023", 0.05);
});

test("le salaire de l'année du départ entre à la moyenne", () => {
  // « Pour chacune des annuités ou fractions d'annuités validées à titre onéreux » (R. 6527-36) :
  // qui part en décembre 2026 y met ses onze mois de l'année.
  const janvier = laCaisse({ ...COURTE, depart: [2026, 1] });
  const decembre = laCaisse({ ...COURTE, depart: [2026, 12] });
  const ligne = carriere({ ...COURTE, depart: [2026, 12] }).lignes.find((l) => l.annee === 2026);
  proche(decembre.annuites, janvier.annuites + 11 / 12, "onze mois", 1e-9);
  proche(decembre.somme - janvier.somme, ligne.revenu, "le salaire de ces onze mois", 0.5);
});

test("le compte notionnel porte ce que l'Unédic et l'employeur versent à la caisse", () => {
  const constructeur = new Simulateur(paquet, {
    ...PARAMETRES_DEFAUT, part_cotisation: PartCotisation.TOTALE }).constructeur;
  const verse = (annee, motif) => new Map(constructeur.cotisationAnnuelle(
    carriere({ sans: { [annee]: motif } }), annee).par_regime).get("crpnpac") ?? 0;
  const salaire = salaireDe(2005);
  // 60 % du salaire de référence, à 7,5 % jusqu'au plafond de 30 192 € et 18 % au-delà.
  proche(verse(2005, "chomage_indemnise"),
    0.6 * (30_192 * 0.075 + (salaire - 30_192) * 0.18), "l'Unédic", 0.05);
  proche(verse(2005, "maladie"), 0.18 * 5.5 / 12 * salaire, "l'employeur du malade", 0.05);
  assert.equal(verse(2005, "maternite"), 0);
  assert.equal(verse(2005, "chomage_non_indemnise"), 0);
});

test("après la bascule, l'employeur du malade cotise au régime unique", () => {
  // Le salaire qu'il maintient y cotise comme celui d'un salarié : quatre mois entiers, trois à
  // demi, puis cinq à demi de la prévoyance, huit mois sur douze.
  // L'assurance maladie y ajoute sa part, sur 1 680 heures de SMIC (R. 135-16-3).
  const reforme = new Simulateur(paquet, {
    ...PARAMETRES_DEFAUT, part_cotisation: PartCotisation.TOTALE });
  const sienne = carriere({ emplois: [[NAVIGANT, [2010, 1]]], ne: [1985, 1], depart: [2045, 1],
    sans: { 2035: "maladie" } });
  const de2035 = (regime) => reforme.constructeur.cotisationAnnuelle(sienne, 2035, regime);
  const regime = reforme.regimeFusionne;
  const salaire = sienne.lignes.find((ligne) => ligne.annee === 2035).revenu_reference;
  assert.deepEqual(de2035(regime).regimes, ["regime_unifie"]);
  const { cotisation, verse_par_un_tiers: assuranceMaladie } = de2035(regime);
  proche(cotisation - assuranceMaladie, regime.taux_cotisation_retraite * 8 / 12 * salaire,
    "au taux du régime unique", 0.05);
  proche(assuranceMaladie,
    regime.taux_cotisation_retraite * 1680 * reforme.macro.smicHoraireDesMois(2035),
    "l'assurance maladie", 0.05);
  assert.deepEqual(de2035(null).regimes, ["crpnpac", "crpnpac_tranche_2", "regime_general"]);
});
