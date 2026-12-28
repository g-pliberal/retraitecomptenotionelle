/**
 * L'indice majoré du minimum garanti avant 2004 : vingt-cinq ans de services donnent au
 * moins le « traitement brut afférent à l'indice 100 prévu par l'article 1er du décret
 * n° 48-1108 du 10 juillet 1948 » (L. 17, LEGIARTI000006362711). Le second alinéa de
 * l'article 7 du décret n° 85-1148 dit lequel, pour L. 17 et pour L. 28 : le traitement
 * de l'indice majoré 194, qu'il relève neuf fois jusqu'à 216 ; l'article 3 dit ce que cent
 * points d'indice majoré valent à chaque date.
 *
 *     node --test tests/js/indice-100-du-minimum-garanti.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Carriere } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { pensionDuFonctionnaireInvalide } from "../../moteur/js/droit/invalidite.js";
import { DonneesMacro } from "../../moteur/js/macro.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
const macro = new DonneesMacro(paquet);
const moteur = new Simulateur(paquet, PARAMETRES_DEFAUT).scenarioActuel;
const { minimumGaranti } = moteur;

const FRANC = 6.55957;

const proche = (obtenu, attendu, quoi) => assert.ok(Math.abs(obtenu - attendu) < 0.02,
  `${quoi} : ${obtenu} au lieu de ${attendu}`);

// Année et mois de la pension, l'indice majoré que l'article 7 donne pour L. 17, et la
// « valeur annuelle du traitement […] afférents à l'indice 100 majoré » que l'article 3 fixe
// à cette date, en francs, en euros depuis 2002 : LEGIARTI000006454537 à LEGIARTI000006454550,
// LEGIARTI000006454423 à LEGIARTI000006454454. Avant novembre 1985, la valeur est celle
// qu'OpenFisca transcrit des décrets, et l'indice 196 vaut « à compter du 1er janvier 1985 »
// (décret n° 86-166). En 1994, l'article 3 en écrit une plus haute « pour les agents dont
// l'indice majoré est inférieur ou égal à 275 ».
for (const [annee, mois, indice, centPoints] of [
  [1984, 7, 194, 24799], [1984, 12, 194, 25290], [1985, 1, 196, 25290], [1985, 7, 196, 26049],
  [1985, 12, 196, 26428], [1986, 3, 196, 26428], [1988, 9, 196, 27523], [1988, 10, 198, 27523],
  [1989, 2, 199, 27523], [1990, 1, 200, 28270], [1991, 7, 200, 28973], [1991, 8, 202, 29118],
  [1991, 11, 202, 29408], [1994, 1, 202, 31018], [1994, 8, 202, 31173], [1994, 12, 202, 31422],
  [1995, 2, 202, 31422], [1995, 3, 202, 31799], [1998, 7, 202, 32828], [1999, 3, 202, 32990],
  [1999, 4, 203, 33155], [1999, 12, 204, 33419], [2001, 4, 204, 33586], [2001, 5, 213, 33754],
  [2001, 7, 216, 33754], [2001, 12, 216, 33990], [2002, 1, 216, 5181.75 * FRANC],
  [2002, 7, 216, 5212.84 * FRANC], [2003, 12, 216, 5249.33 * FRANC],
]) {
  test(`${mois}/${annee} : l'indice majoré ${indice}, au point du jour`, () => {
    proche(minimumGaranti.reference(annee, mois)[0], indice * centPoints / 100 / FRANC,
      "vingt-cinq ans");
  });
}

test("au 1er juillet 1984, le montant que la circulaire n° 84/22 publie", () => {
  // « 4 009,16 F » par mois pour vingt-cinq ans de services (§ 212).
  proche(minimumGaranti.reference(1984, 7)[0] * FRANC / 12, 4009.16, "vingt-cinq ans");
});

test("la rente d'invalidité compte jusqu'au triple du même traitement (L. 28)", () => {
  // « Si le montant de ces émoluments de base dépasse le triple du traitement brut afférent
  // à l'indice 100 […], la fraction dépassant cette limite n'est comptée que pour le tiers »
  // (LEGIARTI000006362743) : l'indice majoré 606 en 1995. Depuis 2004, L. 28 nomme le 681,
  // trois fois le 227, dont le montant publié est 11 975,57 € par an.
  proche(minimumGaranti.valeurDUnIndice(681, 1995, 1)[0], 606 * 314.22 / FRANC, "janvier 1995");
  proche(minimumGaranti.valeurDUnIndice(681, 1995, 12)[0], 606 * 322.44 / FRANC,
    "décembre 1995");
  proche(minimumGaranti.valeurDUnIndice(681, 2004, 1)[0], 3 * 11975.57, "2004");
});

/** La rente d'une invalidité imputable de 50 %, sous une pension nulle pour ne lire qu'elle. */
function rente(annee, mois, traitement) {
  const invalide = { radiationPourInvalidite: { taux: 50, imputable: true },
    anneeLiquidation: annee, moisLiquidation: mois };
  return pensionDuFonctionnaireInvalide(moteur, invalide, { parametres: {} }, 0, traitement,
    annee)[0];
}

test("le seuil de la rente se lit au jour de la pension, comme le minimum garanti", () => {
  // 40 000 € de traitement en décembre 1995 : 606 points à 322,44 F, le tiers de ce qui les
  // dépasse, et la moitié du tout.
  const seuil = 606 * 322.44 / FRANC;
  proche(rente(1995, 12, 40000), 0.5 * (seuil + (40000 - seuil) / 3), "la rente viagère");
});

test("rien ne compte au-delà de dix fois l'indice 100, puis de dix fois l'indice 681", () => {
  // « Toutefois, il n'est pas tenu compte de la fraction excédant dix fois ce traitement
  // brut » (L. 28, LEGIARTI000006362743 ; décret n° 65-773, article 31, à la CNRACL) : dix
  // fois l'indice 100, et non dix fois son triple. En décembre 1995, 2 020 points à 322,44 F.
  const point = 322.44 / FRANC;
  proche(rente(1995, 12, 120000), 0.5 * (606 + (2020 - 606) / 3) * point, "décembre 1995");
  // Depuis 2004, « dix fois ce montant brut » (LEGIARTI000006362745) : celui de l'indice 681.
  const seuil = 3 * 11975.57;
  proche(rente(2004, 1, 400000), 0.5 * (seuil + 9 * seuil / 3), "janvier 2004");
});

test("trente ans d'État à petit traitement, soixante ans en juillet 1995", () => {
  // Vingt-cinq ans et plus : le traitement entier de l'indice majoré 202, « 31 799 F à compter
  // du 1er mars 1995 » pour cent points, soit 9 792,41 € par an ; le moteur servait celui de
  // l'indice 216 au point de janvier, 10 346,94 €.
  const resultat = moteur.calculer(Carriere.depuisParcours({
    annee_naissance: 1935, mois_naissance: 6, jour_naissance: 15, sexe: "H",
    age_liquidation: 60, macro,
    metiers: [{ affiliation: "fonctionnaire_etat", age_debut: 30, niveau_salaire: 0.45 }],
  }));
  const [pension] = resultat.pensions_par_regime.filter(({ montant }) => montant > 0);
  assert.match(pension.detail, /porté au minimum garanti/);
  proche(pension.montant, 202 * 317.99 / FRANC, "l'État");
});
