/**
 * La revalorisation des pensions de la caisse locale de retraites de
 * Nouvelle-Calédonie (CLR) : elles suivent le point d'indice de la
 * Nouvelle-Calédonie. « Toutes les revalorisations appliquées à ce point
 * d'indice concernent aussi bien le traitement des actifs que les pensions
 * servies par la caisse locale de retraites » (clr.nc, « Les retraites versées
 * aux fonctionnaires retraités » ; fiche
 * `clr_nouvelle_caledonie_revalorisation_des_pensions`).
 *
 * Les valeurs attendues sont celles du simulateur de salaire de la direction
 * des ressources humaines de la fonction publique de Nouvelle-Calédonie, en
 * euros par point et par an, mois après mois : 55,2871 en janvier 2010, 55,5635
 * dès juillet 2010, 55,8969 dès juillet 2016, 56,2323 dès février 2017, 56,7946
 * dès juillet 2023 (arrêté n° 2023-1725/GNC du 12 juillet 2023, « 1 % à compter
 * du 1er juillet 2023 »), encore en décembre 2026. Jusqu'en juin 2022, ce sont
 * celles du point de l'État ; la Nouvelle-Calédonie n'a pas suivi ses 3,5 % de
 * juillet 2022 ni ses 1,5 % de juillet 2023.
 *
 *     node --test tests/js/revalorisation-clr.test.js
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
const FICHE = "clr_nouvelle_caledonie_revalorisation_des_pensions";
const REGIME = "fonctionnaires_pacifique";
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
// Le minimum de la caisse se compte au point de cette fiche : il part avec elle.
const { [FICHE]: _, clr_nouvelle_caledonie_minimum_de_pension: __, ...autresFiches
} = paquet.fiches_datees;

/** Le moteur, puis le même sans la fiche : le point de l'État, puis le régime général. */
const [simulateur, sansLaFiche] = [paquet, { ...paquet, fiches_datees: autresFiches }]
  .map((donnees) => new Simulateur(donnees, { ...PARAMETRES_DEFAUT }));

/** Un fonctionnaire calédonien, né le 1er d'un mois, qui peut quitter le service avant l'âge. */
function fonctionnaire({ ne, mois = 1, depart, quitte = null, niveau = 1.0 }) {
  return Carriere.depuisParcours({
    annee_naissance: ne, mois_naissance: mois, jour_naissance: 1, sexe: "H",
    metiers: [{ affiliation: "fonctionnaire_pacifique", age_debut: 22, niveau_salaire: niveau },
      ...(quitte === null ? []
        : [{ affiliation: "sans_activite", age_debut: quitte, niveau_salaire: 0.0 }])],
    age_liquidation: depart, macro: simulateur.macro,
  });
}

const proche = (valeur, attendu, message, rel = 1e-12) => assert.ok(
  Math.abs(valeur - attendu) <= rel * Math.abs(attendu),
  `${message} : ${valeur} au lieu de ${attendu}`);

const pensionDe = (resultat) => resultat.pensions_par_regime.find((p) => p.regime === REGIME);

/** La pension servie à la fin de l'année. */
function servie(carriere, annee) {
  const resultat = simulateur.scenarioActuel.calculer(carriere);
  return faireVivre(simulateur, carriere, resultat, annee).regimes
    .find((r) => r.regime === REGIME);
}

test("la pension servie suit le point calédonien, hausse après hausse", () => {
  for (const [parcours, annees] of [
    // Partie en janvier 2018 : rien jusqu'au 1 % de juillet 2023.
    [{ ne: 1958, depart: 60 }, { 2018: 1, 2020: 1, 2022: 1, 2023: 56.7946 / 56.2323,
      2026: 56.7946 / 56.2323 }],
    // Partie en juillet 2010, le jour d'une hausse, que son traitement a déjà.
    [{ ne: 1950, mois: 7, depart: 60 }, { 2010: 1, 2015: 1, 2016: 55.8969 / 55.5635,
      2017: 56.2323 / 55.5635, 2026: 56.7946 / 55.5635 }],
    // Avant 2010, le point de l'État, hausse après hausse (décret n° 85-1148, article 3) : 52,7558
    // en janvier 2005, puis trois hausses dans l'année, 53,0196, 53,2847 et 53,7110.
    [{ ne: 1945, depart: 60 }, { 2005: 53.7110 / 52.7558, 2010: 55.5635 / 52.7558,
      2026: 56.7946 / 52.7558 }],
    [{ ne: 1945, mois: 7, depart: 60 }, { 2005: 53.7110 / 53.2847, 2006: 53.9795 / 53.2847,
      2026: 56.7946 / 53.2847 }],
    // En mai 1982, à 208,83 F le point ; 217,03 F en novembre et 219,045 F en décembre.
    [{ ne: 1922, mois: 5, depart: 60 }, { 1982: 219.045 / 208.83,
      2026: 56.7946 * 6.55957 / 208.83 }],
  ]) {
    const carriere = fonctionnaire(parcours);
    for (const [annee, attendu] of Object.entries(annees)) {
      const regime = servie(carriere, Number(annee));
      const cle = `parti en ${carriere.anneeLiquidation}, servi en ${annee}`;
      proche(regime.coefficient, attendu, cle);
      assert.equal(regime.regle, "point_caledonien", cle);
    }
  }
});

test("menée d'un mois à l'autre, elle reçoit la hausse de juillet 2023 en juillet", () => {
  const carriere = fonctionnaire({ ne: 1963, depart: 60 });
  const { pensions_par_regime: pensions } = simulateur.scenarioActuel.calculer(carriere);
  for (const [mois, attendu] of [[6, 1], [7, 56.7946 / 56.2323], [12, 56.7946 / 56.2323]]) {
    // La minoration de 5 % n'a pas encore bougé en juillet ; elle passe à 6 % en octobre.
    const retenue = mois === 12 ? 94 / 95 : 1;
    proche(menerAuMois(simulateur.scenarioActuel, pensions, carriere.dateLiquidation,
      new DateMois(2023, mois))[0], pensions[0].montant * attendu * retenue, `en ${mois}/2023`);
  }
});

test("après la dernière valeur lue, elle suit les prix, comme les autres pensions projetées", () => {
  const carriere = fonctionnaire({ ne: 1958, depart: 60 });
  for (const annee of [2027, 2030, 2045]) {
    proche(servie(carriere, annee).coefficient,
      56.7946 / 56.2323 * simulateur.macro.coefficientPrix(2025, annee - 1), `en ${annee}`);
  }
});

test("le traitement d'un départ de janvier 2023 n'a pas les 3,5 % de l'État", () => {
  // La dernière année entière est 2022, que la caisse liquide au point du départ : 56,2323
  // en Nouvelle-Calédonie en 2022 comme en janvier 2023, 58,2004 pour l'État.
  const carriere = fonctionnaire({ ne: 1963, depart: 60 });
  const [avec, sans] = [simulateur, sansLaFiche]
    .map((s) => pensionDe(s.scenarioActuel.calculer(carriere)).montant);
  proche(avec, sans * 56.2323 / 58.2004, "parti le 1er janvier 2023");
});

test("le traitement de l'année porte déjà ses hausses, au prorata de leurs mois", () => {
  // Parti en janvier, il liquide son dernier traitement au point du départ ; ce qu'il a touché
  // l'année d'avant l'a été au point moyen de cette année-là, six mois à 56,2323 puis six à
  // 56,7946 en 2023, un mois à 55,8969 puis onze à 56,2323 en 2017. L'État compte la hausse
  // entière, du 1er janvier au 1er janvier.
  for (const [ne, point, moyen, deLEtat] of [
    [1964, 56.7946, (6 * 56.2323 + 6 * 56.7946) / 12, 59.0734 / 58.2004],
    [1958, 56.2323, (55.8969 + 11 * 56.2323) / 12, 56.2323 / 55.8969],
  ]) {
    const carriere = fonctionnaire({ ne, depart: 60 });
    const [avec, sans] = [simulateur, sansLaFiche]
      .map((s) => pensionDe(s.scenarioActuel.calculer(carriere)).montant);
    proche(avec, sans / deLEtat * point / moyen, `parti en janvier ${ne + 60}`);
  }
});

test("parti en cours d'année, il liquide au point du jour, non au point moyen de l'année", () => {
  // Le traitement de 2023, six mois à 56,2323 et six à 56,7946, se liquide à 56,2323 en juin et
  // à 56,7946 en juillet ; celui de 2005, un mois à 52,7558, cinq à 53,0196, quatre à 53,2847 et
  // deux à 53,7110, à ce dernier point en décembre.
  const en2023 = (6 * 56.2323 + 6 * 56.7946) / 12;
  const en2005 = (52.7558 + 5 * 53.0196 + 4 * 53.2847 + 2 * 53.7110) / 12;
  for (const [ne, mois, point, moyen] of [
    [1963, 6, 56.2323, en2023], [1963, 7, 56.7946, en2023], [1945, 12, 53.7110, en2005],
  ]) {
    const carriere = fonctionnaire({ ne, mois, depart: 60 });
    const [avec, sans] = [simulateur, sansLaFiche]
      .map((s) => pensionDe(s.scenarioActuel.calculer(carriere)).montant);
    proche(avec, sans * point / moyen, `parti en ${mois}/${ne + 60}`);
  }
});

test("la pension différée se liquide au point calédonien du départ", () => {
  // Il quitte le service à 48 ans et ne prend sa pension qu'à 59 : son traitement de la
  // dernière année, au point de 55,5635, se liquide au point du jour où elle commence, hausse
  // de juillet 2023 comprise dès ce mois ; celui de l'État, au 1er janvier. Au double du
  // salaire moyen, sa pension reste au-dessus du minimum de la caisse.
  for (const [ne, mois, point, deLEtat] of [[1967, 1, 56.7946, 59.0734],
    [1964, 6, 56.2323, 58.2004], [1964, 7, 56.7946, 58.2004], [1964, 12, 56.7946, 58.2004]]) {
    const carriere = fonctionnaire({ ne, mois, quitte: 48, depart: 59, niveau: 2.0 });
    const [avec, sans] = [simulateur, sansLaFiche]
      .map((s) => pensionDe(s.scenarioActuel.calculer(carriere)).montant);
    proche(avec, sans * point / deLEtat, `parti en ${mois}/${ne + 59}`);
  }
});
