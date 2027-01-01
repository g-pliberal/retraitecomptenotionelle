/**
 * Les points de la CAFAT, la caisse des salariés de Nouvelle-Calédonie : chaque
 * cotisation les achète au prix de son année, et la caisse les sert à la valeur
 * qu'elle fixe chaque 1er avril, aux pensions déjà prises comme aux nouvelles.
 *
 * Loi du pays n° 2001-016, Lp. 100-12 : « Le nombre de points de retraite porté
 * chaque année au compte de l'assuré est obtenu en divisant le montant de la
 * cotisation de l'année afférente […] par le montant de la valeur de référence
 * fixé pour l'année par le conseil d'administration » ; « Toute augmentation du
 * taux de la cotisation engendre une augmentation proportionnelle de la valeur de
 * référence ». Lp. 100-13 : la pension est « le produit du nombre total de points
 * acquis […] par la valeur du point », qui « en aucun cas […] ne peut diminuer ».
 *
 * Les valeurs attendues, en francs CFP (mille font 8,38 euros), se lisent :
 *
 * - aux fiches des paramètres de la CAFAT, de janvier 2017 à juillet 2026 : la
 *   valeur du point, la valeur de référence, et ce que touchent chaque mois 1 995
 *   points, le premier « minimum mensuel des pensions » ;
 * - à la chambre territoriale des comptes, « CAFAT, exercices 2020 et suivants »,
 *   2022 : les deux valeurs de 2015 à 2021, en moyenne de l'année (annexe 7), et
 *   « de 2008 à 2016, la valeur du point a été revalorisée de 2,5 % par an en
 *   moyenne […] pour s'établir à 237,96 F CFP » (p. 62) ;
 * - au CLEISS : 232,88 F au deuxième trimestre 2014 ;
 * - au conseil économique et social : 31 590 F par mois pour 1 995 points en
 *   septembre 2006 (avis n° 09/2006) ; un rendement, valeur du point sur valeur de
 *   référence, de 12,45 % en 2001, 10,98 % en 2007 et 10,35 % en 2008, celui-ci prévu
 *   (avis n° 12/2008, p. 4), au taux de cotisation d'alors, 13 % de janvier 1999 à mars
 *   2009 (délibérations n° 264/CP du 17 mars 1998 et n° 458, article 30) ;
 * - à la délibération n° 300 du 17 juin 1961 (articles 3 et 8) : 4 % de cotisation,
 *   un point par salaire de référence, servi 0,375 salaire de référence ; celui-ci, le SMIG
 *   horaire, vaut 48 F de 1958 à 1960 (arrêté n° 61/472 du 20 novembre 1961) et 70 F, aux
 *   prix de mars 1969, en novembre 1969 (arrêté n° 69-488 du 6 novembre 1969) ;
 * - à la délibération n° 111 du 24 juillet 1985, qui donne en points le minimum que la
 *   n° 270 du 3 décembre 1970 donnait en francs de mars 1969 : pour 10 à 14 années de
 *   salariat, 2 394 points par an au lieu de 6 000 F par mois ; dès 40 années, 4 788 points
 *   au lieu de 12 000 F.
 *
 *     node --test tests/js/points-cafat.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { DateMois } from "../../moteur/js/calendrier.js";
import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { faireVivre, menerAuMois } from "../../moteur/js/revalorisation.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const simulateur = new Simulateur(paquet, { ...PARAMETRES_DEFAUT });
const moteur = simulateur.scenarioActuel;

const CAFAT = "cafat_nouvelle_caledonie";
const FRANC_CFP = 0.00838;

/** La valeur du point que le conseil d'administration fixe au 1er avril. */
const AU_1ER_AVRIL = { 2016: 238.26, 2017: 239.62, 2018: 242.62, 2019: 244.46, 2020: 244.46,
  2021: 245.44, 2022: 247.43, 2023: 256.09, 2024: 256.09, 2025: 256.09, 2026: 256.09 };

/** Le prix du point de l'année, ou « valeur de référence », au taux de 14 %. */
const VALEUR_DE_REFERENCE = { 2015: 2280.42, 2016: 2321.93, 2017: 2358.00, 2018: 2407.10,
  2019: 2452.37, 2020: 2481.52, 2021: 2517.31, 2022: 2564.04, 2023: 2681.57, 2024: 2709.95,
  2025: 2738.93, 2026: 2845.44 };

const proche = (valeur, attendu, message, rel = 1e-6) => assert.ok(
  Math.abs(valeur - attendu) <= rel * Math.abs(attendu),
  `${message} : ${valeur} au lieu de ${attendu}`);

/** Un salarié calédonien né en janvier, sauf `mois`, à la CAFAT de l'âge `de` à l'âge `a`. */
function salarie({ ne, mois = 1, de = 22, a = null, depart, niveau = 0.4 }) {
  const metiers = [{ affiliation: "salarie_nouvelle_caledonie", age_debut: de,
    niveau_salaire: niveau }];
  if (a !== null) {
    metiers.push({ affiliation: "sans_activite", age_debut: a, niveau_salaire: 0.0 });
  }
  return Carriere.depuisParcours({ annee_naissance: ne, mois_naissance: mois, jour_naissance: 1,
    sexe: "F", metiers, age_liquidation: depart, macro: simulateur.macro });
}

const pensionDe = (carriere) => moteur.calculer(carriere).pensions_par_regime
  .find((pension) => pension.regime === CAFAT);

/** Ce que la pension de la CAFAT est devenue le 1er du mois, rapportée au départ. */
function hausse(carriere, annee, mois) {
  const pension = pensionDe(carriere);
  return menerAuMois(moteur, [pension], carriere.dateLiquidation,
    new DateMois(annee, mois))[0] / pension.montant;
}

test("la pension servie suit le point, que la caisse fixe chaque 1er avril", () => {
  const partieEn2018 = salarie({ ne: 1958, depart: 60 });
  for (const [annee, mois, point] of [
    [2018, 3, AU_1ER_AVRIL[2017]], [2018, 4, AU_1ER_AVRIL[2018]], [2019, 4, AU_1ER_AVRIL[2019]],
    [2021, 3, AU_1ER_AVRIL[2020]], [2021, 4, AU_1ER_AVRIL[2021]], [2022, 12, AU_1ER_AVRIL[2022]],
    [2023, 3, AU_1ER_AVRIL[2022]], [2023, 4, AU_1ER_AVRIL[2023]], [2024, 12, AU_1ER_AVRIL[2024]],
    [2026, 12, AU_1ER_AVRIL[2026]],
  ]) {
    proche(hausse(partieEn2018, annee, mois), point / AU_1ER_AVRIL[2017], `en ${mois}/${annee}`);
  }
  // Partie le jour d'une hausse, elle l'a déjà : le point est gelé depuis.
  const partieEnAvril2023 = salarie({ ne: 1961, mois: 4, depart: 62 });
  proche(hausse(partieEnAvril2023, 2026, 12), 1, "partie en avril 2023");
});

test("1 995 points rapportent ce que les fiches de la caisse impriment, année après année", () => {
  // Le « minimum mensuel des pensions » de cinq à neuf années de salariat, arrondi à dix francs.
  // Les fiches de 2019 et 2020 écrivent 40 460 F, deux chiffres intervertis : 244,46 F le point
  // en font 40 640.
  const pension = salarie({ ne: 1957, depart: 60 });
  for (const [annee, mois, francs] of [
    [2017, 7, 39840], [2018, 7, 40340], [2021, 7, 40800], [2022, 7, 41140], [2024, 1, 42570],
    [2026, 7, 42570],
  ]) {
    proche(hausse(pension, annee, mois), francs / 39610, `en ${mois}/${annee}`, 3e-4);
  }
});

test("de 2006 à 2016, elle passe par les valeurs que les rapports laissent", () => {
  const pension = salarie({ ne: 1945, mois: 4, depart: 61 });
  assert.equal(pension.dateLiquidation.annee, 2006);
  const en2006 = 31590 * 12 / 1995;
  // La moyenne de 2015 pèse d'un quart le point du CLEISS, de trois quarts celui d'avril 2015.
  const en2015 = (236.02 - 232.88 / 4) * 4 / 3;
  for (const [annee, point] of [[2008, 237.96 / 1.025 ** 8], [2014, 232.88], [2015, en2015],
    [2016, 238.26]]) {
    proche(hausse(pension, annee, 12), point / en2006, `en ${annee}`, 1e-4);
  }
  // Entre deux valeurs lues, la même hausse chaque année.
  const [avant, apres] = [hausse(pension, 2010, 12), hausse(pension, 2011, 12)];
  proche(apres / avant, (232.88 / (237.96 / 1.025 ** 8)) ** (1 / 6), "de 2010 à 2011", 1e-4);
});

test("de 1985 à 2006, et après 2027, où aucune valeur n'est lue, elle suit les prix", () => {
  const { macro } = simulateur;
  proche(hausse(salarie({ ne: 1935, depart: 60 }), 2005, 12), macro.coefficientPrix(1995, 2005),
    "de 1995 à 2005", 1e-5);
  // Le point est fixé jusqu'au 31 mars 2027 ; ensuite les prix de l'année écoulée.
  const partieEn2024 = salarie({ ne: 1962, mois: 4, depart: 62 });
  proche(hausse(partieEn2024, 2027, 3), 1, "en mars 2027");
  proche(hausse(partieEn2024, 2027, 4), macro.coefficientPrix(2025, 2026), "en avril 2027");
  proche(hausse(partieEn2024, 2030, 12), macro.coefficientPrix(2025, 2029), "en 2030");
});

test("avant 1985, le point vaut 0,375 fois le SMIG horaire, que les textes lui donnent", () => {
  const { valeursPoint } = moteur;
  const { macro } = simulateur;
  const point = (annee) => valeursPoint.service(CAFAT, annee)[0] / FRANC_CFP;
  proche(point(1958), 0.375 * 48, "en 1958", 1e-4);
  proche(point(1960), 0.375 * 48, "en 1960", 1e-4);
  proche(point(1969), 0.375 * 70, "en 1969", 1e-4);
  proche(hausse(salarie({ ne: 1900, de: 58, depart: 60 }), 1969, 12), 70 / 48,
    "la pension servie, de 1960 à 1969", 1e-4);
  // Les deux tables du minimum s'accordent en 1985, aux prix de la métropole.
  for (const [points, francsPar1969] of [[2394, 6000], [4788, 12000]]) {
    proche(point(1985) * points / 12, francsPar1969 * macro.coefficientPrix(1969, 1985),
      `${points} points en 1985`, 0.03);
  }
  // Depuis 1975, le salaire de référence suit les prix et le point le SMIG. Le rendement de 1985
  // n'est pas lu : il est celui de 2001, que ce que le point gagne sur les prix de 1969 à 1985
  // permet, selon qu'il le gagne avant ou après 1974.
  const rendement = (annee) => point(annee) * FRANC_CFP / valeursPoint.achat(CAFAT, annee)[0];
  proche(rendement(1974), 0.375 * 0.04 / 0.14, "le rendement de 1974", 1e-5);
  const gain = point(1985) / point(1969) / macro.coefficientPrix(1969, 1985);
  assert.ok(rendement(1985) > rendement(1974) && rendement(1985) < rendement(1974) * gain,
    `le rendement de 1985 : ${rendement(1985)}, le gain du point : ${gain}`);
});

test("la page nomme la valeur du point, et non la règle du régime général", () => {
  const carriere = salarie({ ne: 1958, depart: 60 });
  const suivie = faireVivre(simulateur, carriere, moteur.calculer(carriere), 2026).regimes
    .find((regime) => regime.regime === CAFAT);
  assert.equal(suivie.regle, "point");
  proche(suivie.coefficient, 256.09 / 239.62, "le coefficient de la page");
});

test("depuis 2015, chaque cotisation achète ses points au prix de son année", () => {
  // Salariée de 2015 à 2025, de 51 à 62 ans : 14 % du salaire, divisés par la valeur de
  // référence de l'année, servis 256,09 F le point le 1er janvier 2026.
  const carriere = salarie({ ne: 1964, de: 51, depart: 62 });
  const attendu = carriere.lignes
    .filter(({ annee }) => annee >= 2015 && annee <= 2025)
    .reduce((somme, { annee, revenu }) => somme
      + 0.14 * revenu / VALEUR_DE_REFERENCE[annee] * AU_1ER_AVRIL[2025], 0);
  proche(pensionDe(carriere).montant, attendu, "la pension du départ");
});

test("avant 2015, le prix est celui que donne le rendement publié, porté au taux de 14 %", () => {
  // Le modèle projette 14 % de cotisation sur toute la carrière ; les rendements du conseil sont
  // mesurés à 13 %, et la valeur de référence monte comme le taux.
  const { valeursPoint } = moteur;
  const rendement = (annee) => valeursPoint.service(CAFAT, annee)[0]
    / valeursPoint.achat(CAFAT, annee)[0];
  for (const [annee, publie] of [[2001, 0.1245], [2007, 0.1098], [2008, 0.1035]]) {
    proche(rendement(annee), publie * 13 / 14, `en ${annee}`, 1e-5);
  }
  // 0,375 salaire de référence par point, que 4 % d'un salaire achètent : 1,5 % par année.
  proche(rendement(1965), 0.375 * 0.04 / 0.14, "en 1965", 1e-5);
  // De 2008 à 2015, une ligne droite, qui finit au point d'avril 2015 et non à la moyenne de
  // l'année, puisque les pensions se servent à celui d'avril.
  const en2015 = (236.02 - 232.88 / 4) * 4 / 3 / VALEUR_DE_REFERENCE[2015];
  proche(rendement(2014), rendement(2008) + (en2015 - rendement(2008)) * 6 / 7, "en 2014", 1e-4);
  // Une année de 2007 garde son prix d'achat, quel que soit le jour du départ : le rendement de
  // 2026, 9 %, ne s'applique qu'aux points de 2026.
  const carriere = salarie({ ne: 1964, de: 43, a: 48, depart: 62 });
  const attendu = carriere.lignes
    .filter(({ annee }) => annee >= 2007 && annee <= 2011)
    .reduce((somme, { annee, revenu }) => somme
      + 0.14 * revenu / valeursPoint.achat(CAFAT, annee)[0] * 256.09 * FRANC_CFP, 0);
  proche(pensionDe(carriere).montant, attendu, "la pension de cinq années");
  const [prixDe2007] = valeursPoint.achat(CAFAT, 2007);
  assert.ok(prixDe2007 > 1800 * FRANC_CFP && prixDe2007 < 1950 * FRANC_CFP, String(prixDe2007));
});

test("qui part en 2030 garde ses points d'avant 2027, et y ajoute ses cotisations d'après", () => {
  const carriere = salarie({ ne: 1968, de: 47, depart: 62 });
  assert.equal(carriere.anneeLiquidation, 2030);
  const { macro } = simulateur;
  // En janvier 2030, le point est celui d'avril 2029 : gelé jusqu'en mars 2027, il suit les prix.
  const point = 256.09 * macro.coefficientPrix(2025, 2028);
  const attendu = carriere.lignes
    .filter(({ annee }) => annee >= 2015 && annee <= 2029)
    .reduce((somme, { annee, revenu }) => somme + 0.14 * revenu * (annee <= 2026
      ? point / VALEUR_DE_REFERENCE[annee]
      : macro.coefficientPrix(annee, 2030) * 256.09 / 2845.44), 0);
  proche(pensionDe(carriere).montant, attendu, "la pension de 2030", 1e-3);
});

test("une année d'après le dernier prix lu cotise au rendement de 2026", () => {
  const carriere = salarie({ ne: 1970, de: 57, depart: 62 });
  assert.equal(carriere.anneeLiquidation, 2032);
  const { macro } = simulateur;
  const attendu = carriere.lignes
    .filter(({ annee }) => annee >= 2027 && annee <= 2031)
    .reduce((somme, { annee, revenu }) => somme
      + 0.14 * revenu * macro.coefficientPrix(annee, 2032) * 256.09 / 2845.44, 0);
  proche(pensionDe(carriere).montant, attendu, "la pension de 2032", 1e-3);
});
