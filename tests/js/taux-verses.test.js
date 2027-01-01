/**
 * Le compte notionnel porte ce qui a été VERSÉ : les taux que chaque régime a
 * appelés, au jour de leurs changements (`legislation/taux_verses.csv`, action
 * 182), et non le taux du 1er janvier, ni l'effort d'un autre régime.
 *
 * Chaque valeur attendue est posée à la main sur les textes :
 *
 * - 1991 : un mois à l'ancien taux, onze au nouveau. Le salarié, 7,60 puis
 *   6,55 %, et son employeur 1,60 % de plus sur tout le salaire (décret
 *   n° 91-91) ; le fonctionnaire, 8,90 puis 7,85 % (loi n° 91-73, article 25) ;
 *   le marin, 11,90 puis 10,85 %, l'armateur 17,70 puis 19,30 % (décret
 *   n° 91-301) ;
 * - la contribution des employeurs à la CNRACL : 18 % le premier semestre de
 *   1980, 6 % le second (tableau des taux de la caisse) ;
 * - l'étude de notaire en 1990 : 21,45 % vieillesse et maladie ensemble (décret
 *   n° 85-1093), moins 12,60 % de maladie (D. 242-3) ;
 * - l'exploitant minier doit 1,60 % sur tout le salaire, en plus de 7,75 % sous
 *   le plafond (décret n° 46-2769, article 90) ;
 * - la CAFAT prélève à partir du 1er septembre 1961 (délibération n° 300), et
 *   passe de 5,75 à 8,50 % le 1er juillet 1983 (n° 570) ;
 * - la Polynésie, 5,25 % puis 6 % au 1er avril 1988 (arrêté n° 271 CM) ;
 * - le chef d'exploitation de 1996 : 3,20 + 8,445 + 2,53 % sous le plafond, 1,29 +
 *   0,25 % sur tout le revenu (décret n° 96-679) ; l'assurance vieillesse
 *   individuelle, 3,20 %, sur 800 SMIC au moins, le reste sur 400 (décret
 *   n° 94-690, article 14) ;
 * - le collaborateur agricole de 2022, au barème que la MSA publie : 3,32 % de
 *   8 456 €, 280,74 €, et 11,55 % de 4 228 €, 488,33 €.
 *
 *     node --test tests/js/taux-verses.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { Simulateur } from "../../moteur/js/simulateur.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur", "donnees.json"), "utf8"));
// Les taux seuls : la remise de 42 F par mois, de 1991 à 1995, a son propre test
// (`remise-forfaitaire.test.js`).
const simulateur = new Simulateur({ ...paquet, remise_forfaitaire: {} },
  { ...PARAMETRES_DEFAUT });

const ASSURE = "notionnel_retroactif";
const TOTAL = "notionnel_retroactif_employeur";

const proche = (lu, attendu, message, ecart = 2e-6) => assert.ok(
  Math.abs(lu - attendu) <= ecart * Math.max(1, Math.abs(attendu)),
  `${message} : ${lu} au lieu de ${attendu}`);

const carriere = (affiliation, ne, niveau = 0.6) => simulateur.carriereSimple({
  sexe: "H", annee_naissance: ne, affiliation, age_debut: 20, age_liquidation: 60,
  niveau_salaire: niveau });

/** L'année du compte d'une carrière sous un scénario. */
const lAnnee = (comparaison, scenario, annee) => comparaison[scenario].compte.cotisations
  .find((ligne) => ligne.annee === annee);

/** Ce que le régime a prélevé cette année-là, en pour cent du revenu. */
const taux = (ligne, code) => 100 * new Map(ligne.par_regime).get(code) / ligne.revenu;

test("une année coupée par un texte porte chaque taux pour ses mois", () => {
  for (const [affiliation, code, ne, annee, assure, employeur] of [
    ["salarie_prive_non_cadre", "regime_general", 1950, 1991,
      (7.60 + 11 * 6.55) / 12, 8.20 + 1.60 * 11 / 12],
    ["salarie_prive_non_cadre", "regime_general", 1950, 1992, 6.55, 8.20 + 1.60],
    ["fonctionnaire_territorial_hospitalier", "cnracl", 1950, 1980, 6.0, 12.0],
    ["clerc_de_notaire", "crpcen", 1950, 1990, 10.90, 21.45 - 12.60],
    // L'exploitant, et jusqu'au 31 décembre 1992 les 22 % des salaires de l'État.
    ["mineur", "mines", 1950, 1985, 7.0, 7.75 + 22],
    ["mineur", "mines", 1950, 1992, 7.85, 7.75 + 22 + 1.60],
    ["mineur", "mines", 1950, 1993, 7.85, 7.75 + 1.60],
    ["salarie_nouvelle_caledonie", "cafat_nouvelle_caledonie", 1940, 1961,
      1.67 / 3, 3.33 / 3],
    ["salarie_nouvelle_caledonie", "cafat_nouvelle_caledonie", 1940, 1983,
      (1.92 + 2.33) / 2, (3.83 + 6.17) / 2],
    ["salarie_polynesie", "cps_polynesie", 1950, 1988,
      (3 * 1.75 + 9 * 2.0) / 12, (3 * 3.5 + 9 * 4.0) / 12],
    ["artisan", "cancava", 1950, 1986, (7 * 13.9 + 5 * 14.6) / 12, 0],
  ]) {
    const comparaison = simulateur.simuler(carriere(affiliation, ne));
    const [retenue, total] = [ASSURE, TOTAL].map(
      (scenario) => taux(lAnnee(comparaison, scenario, annee), code));
    proche(retenue, assure, `${affiliation} ${annee}, l'assuré`);
    proche(total, assure + employeur, `${affiliation} ${annee}, avec l'employeur`);
  }
});

test("la retenue du fonctionnaire de 1991 est de 7,9375 %", () => {
  const ligne = lAnnee(simulateur.simuler(carriere("fonctionnaire_etat", 1950)), ASSURE, 1991);
  proche(taux(ligne, "fonction_publique_etat"), 7.9375, "1991");
});

test("l'armateur verse son propre taux, sur le salaire forfaitaire, et non celui du privé", () => {
  const comparaison = simulateur.simuler(carriere("marin", 1950));
  const [marin, total] = [ASSURE, TOTAL].map((scenario) => {
    const ligne = lAnnee(comparaison, scenario, 1991);
    return 100 * ligne.cotisation / ligne.assiette_retenue;
  });
  proche(marin, (11.90 + 11 * 10.85) / 12, "le marin");
  proche(total - marin, (17.70 + 11 * 19.30) / 12, "l'armateur");
  const ligne = lAnnee(comparaison, TOTAL, 1991);
  proche(ligne.part_employeur / ligne.assiette_retenue, 0.01 * (17.70 + 11 * 19.30) / 12,
    "la part de l'employeur");
  assert.equal(ligne.origine_part_employeur, "appelee");
});

test("au-dessus du plafond, l'exploitant minier ne doit que ses 1,60 %", () => {
  const ligne = lAnnee(simulateur.simuler(carriere("mineur", 1950, 2.5)), TOTAL, 1993);
  const plafond = simulateur.macro.plafond_securite_sociale.valeur(1993);
  assert.ok(ligne.revenu > plafond);
  proche(new Map(ligne.par_regime).get("mines"), 0.1560 * plafond + 0.0160 * ligne.revenu, "1993");
});

test("avant le premier prélèvement de la CAFAT, l'année ne porte rien", () => {
  const comparaison = simulateur.simuler(carriere("salarie_nouvelle_caledonie", 1940));
  assert.ok(lAnnee(comparaison, TOTAL, 1960).nulle);
});

test("le chef d'exploitation paie ses trois cotisations, chacune sur son assiette", () => {
  const smic = simulateur.macro.smic_horaire.valeur(1996);
  const aise = lAnnee(simulateur.simuler(carriere("exploitant_agricole", 1950)), ASSURE, 1996);
  assert.ok(aise.revenu > 800 * smic);
  proche(aise.cotisation, (0.0320 + 0.08445 + 0.0253 + 0.0129 + 0.0025) * aise.revenu, "1996");
  const modeste = lAnnee(
    simulateur.simuler(carriere("exploitant_agricole", 1950, 0.05)), ASSURE, 1996);
  assert.ok(modeste.revenu < 400 * smic);
  proche(modeste.cotisation,
    0.0320 * 800 * smic + (0.08445 + 0.0253 + 0.0129 + 0.0025) * 400 * smic, "au minimum");
});

test("le collaborateur agricole paie sur ses deux forfaits, et avant 1994 sur un seul", () => {
  const comparaison = simulateur.simuler(carriere("collaborateur_agricole", 1970));
  const code = "msa_non_salaries";
  const verse = (annee) => new Map(lAnnee(comparaison, ASSURE, annee).par_regime).get(code);
  const { smic_horaire: smic } = simulateur.macro;
  proche(verse(2022), 0.0332 * 8456 + 0.1155 * 4228, "2022", 1e-6);
  proche(verse(2001), 0.0320 * 800 * smic.valeur(2001)
    + (0.0844 + 0.0253) * 400 * smic.valeur(2001), "2001");
  proche(verse(1993), 0.0306 * 800 * smic.valeur(1993), "1993");
});

test("le système actuel ne lit pas ces taux", () => {
  const sans = new Simulateur({ ...paquet, taux_verses: {} }, { ...PARAMETRES_DEFAUT });
  for (const affiliation of ["salarie_prive_cadre", "fonctionnaire_etat", "marin", "mineur",
    "clerc_de_notaire", "collaborateur_agricole", "exploitant_agricole",
    "salarie_nouvelle_caledonie", "salarie_polynesie"]) {
    const vie = carriere(affiliation, 1955);
    assert.equal(sans.simuler(vie).actuel.pension_annuelle,
      simulateur.simuler(vie).actuel.pension_annuelle, affiliation);
  }
});
