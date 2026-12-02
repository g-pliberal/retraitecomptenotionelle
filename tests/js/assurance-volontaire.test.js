/**
 * L'assurance volontaire vieillesse des salariés expatriés (L. 742-1, 3e
 * alinéa, 1° ; R. 742-4 à R. 742-8, R. 742-30, R. 742-34) : la saisie la dit
 * sur une période passée hors de France, avec sa catégorie, et le régime
 * général la porte au compte comme une période d'assurance obligatoire
 * (action 177, étape 10).
 *
 * Les valeurs attendues viennent de la caisse, non du moteur : le barème
 * « Assurance volontaire - Montants des cotisations par trimestre » de la
 * base de législation de la Cnav (circulaires 2014/24 à 2026/23) donne le
 * salaire forfaitaire de chaque classe, par trimestre — 100 %, 75 %, 50 % et
 * 25 % du quart du plafond annuel —, et l'exposé « Assurance volontaire » dit
 * que « l'assuré qui cotise à l'assurance volontaire au titre de l'assurance
 * vieillesse est censé avoir perçu les salaires correspondant à ses
 * cotisations », reportés au relevé, et que « les trimestres d'assurance se
 * décomptent comme les périodes d'assurance obligatoire » (R. 742-8,
 * R. 351-9). La 4e catégorie, celle des moins de vingt-deux ans, vaut
 * « jusqu'à la fin du trimestre civil qui comprend le 22e anniversaire ».
 *
 *     node --test tests/js/assurance-volontaire.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { ASSURANCE_VOLONTAIRE } from "../../moteur/js/carriere.js";
import { Contexte } from "../../moteur/js/contexte.js";
import { revenusDActivite } from "../../moteur/js/cycle-de-vie.js";
import { ErreurSaisie, Saisie } from "../../moteur/js/saisie.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const paquet = JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8"));
const contexte = new Contexte(paquet);

const saisie = (requete) => {
  const lue = Saisie.depuisRequete(requete, false, paquet.presomptions);
  lue.verifier();
  return lue;
};
const carriere = (requete) => contexte.carriere(saisie(requete));
const volontaires = (requete) => carriere(requete).lignes
  .filter((ligne) => ligne.affiliation === ASSURANCE_VOLONTAIRE);

/**
 * Née le 15 mars 1962, salariée du privé depuis 1984, partie hors de tout
 * accord de 2015 à 2024, assurée volontaire en 3e catégorie, rentrée en
 * janvier 2025, à la retraite le 1er avril 2027.
 */
const EXPATRIEE = {
  naissance: "1962-03-15", liquidation: "2027-04-01", debut: "1984-01-01",
  statut: "salarie_prive_non_cadre", salaire: "1",
  etranger1_pays: "autre", etranger1_debut: "2015-01-01", etranger1_fin: "2025-01-01",
};
const VOLONTAIRE = { ...EXPATRIEE, etranger1_avv: "3" };

// -- le salaire porté au compte et les trimestres ------------------------------

test("chaque année d'assurance volontaire porte au compte le salaire forfaitaire de sa catégorie", () => {
  const lignes = volontaires(VOLONTAIRE);
  assert.deepEqual(lignes.map((ligne) => ligne.annee),
    [2015, 2016, 2017, 2018, 2019, 2020, 2021, 2022, 2023, 2024]);
  // 3e classe, par trimestre : 4 755 € en 2015, 4 827 € en 2016, 5 796 € en
  // 2024 (barème de la Cnav, circulaires 2015/12, 2016/12 et 2024/17).
  const parAnnee = new Map(lignes.map((ligne) => [ligne.annee, ligne]));
  assert.equal(parAnnee.get(2015).revenu, 4 * 4755);
  assert.equal(parAnnee.get(2016).revenu, 4 * 4827);
  assert.equal(parAnnee.get(2024).revenu, 4 * 5796);
  for (const ligne of lignes) {
    assert.equal(ligne.trimestres_valides, 4, `${ligne.annee}`);
    assert.equal(ligne.type_periode, "emploi");
    assert.ok(ligne.cotise, `${ligne.annee} : cotisée par l'assurée`);
  }
});

test("sans assurance volontaire, les années hors de France ne valident rien", () => {
  assert.deepEqual(volontaires(EXPATRIEE), []);
  const annees = carriere(EXPATRIEE).lignes.filter((l) => l.annee >= 2015 && l.annee <= 2024);
  assert.ok(annees.every((ligne) => ligne.trimestres_valides === 0));
});

test("avant le trimestre de ses vingt-deux ans, l'assuré cotise en 4e catégorie", () => {
  // Né le 10 mai 1991 : vingt-deux ans au 2e trimestre 2013. En 2013, deux
  // trimestres de 4e classe (2 314,50 €) puis deux de 1re (9 258 €) ; en
  // 2014, quatre de 1re (9 387 €) : circulaires 2014/24 et 2015/12.
  const lignes = volontaires({
    naissance: "1991-05-10", liquidation: "2056-06-01", debut: "2009-09-01",
    statut: "salarie_prive_non_cadre", salaire: "1",
    etranger1_pays: "autre", etranger1_debut: "2012-01-01", etranger1_fin: "2016-01-01",
    etranger1_avv: "1",
  });
  const parAnnee = new Map(lignes.map((ligne) => [ligne.annee, ligne.revenu]));
  assert.equal(parAnnee.get(2013), 2 * 2314.5 + 2 * 9258);
  assert.equal(parAnnee.get(2014), 4 * 9387);
  // 2012, toute en 4e catégorie : le quart du quart du plafond, 36 372 €.
  assert.equal(parAnnee.get(2012), 36372 / 4);
});

test("seuls comptent les trimestres civils que la période couvre en entier", () => {
  // De février à octobre 2015 : les 2e et 3e trimestres, 2 × 4 755 €, que
  // R. 351-9 compte à 150 heures de SMIC à 9,61 €, soit 1 441,50 € le
  // trimestre — quatre trimestres, comme pour tout salaire de l'année.
  const lignes = volontaires({ ...EXPATRIEE, etranger1_debut: "2015-02-01",
    etranger1_fin: "2015-11-01", etranger1_avv: "3" });
  assert.equal(lignes.length, 1);
  assert.equal(lignes[0].revenu, 2 * 4755);
  assert.equal(lignes[0].fraction_annee, 0.5);
  assert.equal(lignes[0].trimestres_valides, 4);
});

// -- les versions du barème : avant 1969, et l'arrondi de la Cnav ---------------
//
// Fiche `assurance_volontaire_categories`. Jusqu'au 31 décembre 1968, quatre
// classes, la 1re la plus basse (le quart du plafond), sans règle d'âge
// (circulaire 1 SS du 2 janvier 1963 ; barème de la Cnav : 900, 1 800, 2 700
// et 3 600 F par trimestre en 1968, plafond de 14 400 F) ; l'arrêté du
// 9 décembre 1968 renverse l'ordre et range les moins de vingt-deux ans dans
// la 4e. La saisie dit la catégorie dans l'ordre d'aujourd'hui, par sa part
// du plafond : la « 1re classe » d'avant 1969 se déclare en 4e.

const FRANC = 6.55957;
// Le plafond du paquet est en euros arrondis (2 086 € pour 13 680 F en 1967) :
// le forfait se compare au franc près de l'euro.
const auFrancPres = (euros, francs) => Math.abs(euros - francs / FRANC) < 0.8;
const AVANT_1969 = {
  naissance: "1946-02-10", liquidation: "2011-04-01", debut: "1964-01-01",
  statut: "salarie_prive_non_cadre", salaire: "1",
  etranger1_pays: "autre", etranger1_debut: "1967-01-01", etranger1_fin: "1969-01-01",
};

test("avant 1969, aucune règle d'âge : à vingt et un ans, la classe des trois quarts", () => {
  // 1967 : 13 680 F de plafond (tableau de l'arrêté du 11 décembre 1970), les
  // trois quarts, 10 260 F, et non le quart des moins de vingt-deux ans.
  const lignes = volontaires({ ...AVANT_1969, etranger1_avv: "2" });
  const parAnnee = new Map(lignes.map((ligne) => [ligne.annee, ligne.revenu]));
  assert.ok(auFrancPres(parAnnee.get(1967), 10260), `${parAnnee.get(1967)}`);
  // 1968 : 4 × 2 700 F, la 3e classe d'alors (barème de la Cnav).
  assert.ok(auFrancPres(parAnnee.get(1968), 4 * 2700), `${parAnnee.get(1968)}`);
});

test("la plus basse classe d'avant 1969, le quart du plafond, se déclare en 4e", () => {
  // 1968, « 1re classe » : 4 × 900 F = 3 600 F, soit 548,82 €.
  const lignes = volontaires({ ...AVANT_1969, etranger1_avv: "4" });
  const parAnnee = new Map(lignes.map((ligne) => [ligne.annee, ligne.revenu]));
  assert.ok(auFrancPres(parAnnee.get(1968), 3600), `${parAnnee.get(1968)}`);
});

test("depuis 1969, les moins de vingt-deux ans restent en 4e catégorie", () => {
  // Né le 10 février 1948 : vingt-deux ans au 1er trimestre 1970. En 1969,
  // 4 × 1 020 F (barème de la Cnav, plafond de 16 320 F), quelle que soit la
  // catégorie déclarée.
  const lignes = volontaires({ ...AVANT_1969, naissance: "1948-02-10",
    debut: "1966-01-01", liquidation: "2013-04-01",
    etranger1_debut: "1969-01-01", etranger1_fin: "1970-01-01", etranger1_avv: "1" });
  assert.ok(auFrancPres(lignes[0].revenu, 4 * 1020), `${lignes[0].revenu}`);
});

test("une période ouverte avant 1969 garde l'ordre d'avant : la règle d'âge vise la demande", () => {
  // L'arrêté du 9 décembre 1968 range en 4e « les requérants qui, à la date
  // de la demande, sont âgés de moins de vingt-deux ans », à compter du
  // 1er janvier 1969 : né le 10 février 1948, assuré depuis janvier 1968 en
  // 1re catégorie, il cotise au plafond en 1969, 4 × 4 080 F.
  const lignes = volontaires({ ...AVANT_1969, naissance: "1948-02-10",
    debut: "1966-01-01", liquidation: "2013-04-01",
    etranger1_debut: "1968-01-01", etranger1_fin: "1970-01-01", etranger1_avv: "1" });
  const en1969 = lignes.find((ligne) => ligne.annee === 1969);
  assert.ok(auFrancPres(en1969.revenu, 4 * 4080), `${en1969.revenu}`);
});

test("de 1969 à 2020, la 4e ne se déclare qu'avant vingt-deux ans", () => {
  // Note (1) de l'annexe de l'arrêté du 11 décembre 1970 : « Seuls peuvent
  // être rangés dans la 4° catégorie les requérants qui […] sont âgés de moins
  // de vingt-deux ans » ; les apprentis en mobilité n'y entrent que le
  // 27 décembre 2020.
  assert.throws(() => carriere({ ...EXPATRIEE, etranger1_debut: "2015-01-01",
    etranger1_fin: "2016-01-01", etranger1_avv: "4" }),
  (erreur) => erreur instanceof ErreurSaisie && /quatrième|4e/.test(erreur.message)
    && /vingt-deux ans/.test(erreur.message) && /2021/.test(erreur.message));
});

test("depuis 2021, la 4e se déclare à tout âge : l'apprenti en mobilité", () => {
  // Arrêté du 27 août 2020 : l'apprenti parti dans l'Union cotise en 4e,
  // quel que soit son âge ; 2024, 2 898 € par trimestre (circulaire 2024/17).
  const lignes = volontaires({ ...EXPATRIEE, etranger1_debut: "2024-01-01",
    etranger1_fin: "2025-01-01", etranger1_avv: "4" });
  assert.equal(lignes[0].revenu, 4 * 2898);
});

test("depuis 2014, la Cnav arrondit le salaire trimestriel à l'euro", () => {
  // 2015, 2e catégorie : 7 133 € pour 7 132,50 € (barème, circulaire 2015/12) ;
  // 2026, 3e : 6 008 € pour 6 007,50 € (circulaire 2026/23).
  const en2015 = volontaires({ ...EXPATRIEE, etranger1_debut: "2015-01-01",
    etranger1_fin: "2016-01-01", etranger1_avv: "2" });
  assert.equal(en2015[0].revenu, 4 * 7133);
  const en2026 = volontaires({ ...EXPATRIEE, liquidation: "2027-04-01",
    etranger1_debut: "2025-01-01", etranger1_fin: "2027-01-01", etranger1_avv: "3" });
  assert.equal(en2026.find((ligne) => ligne.annee === 2026).revenu, 4 * 6008);
});

// -- ce que les régimes en font ---------------------------------------------------

const pensions = (requete) => Object.fromEntries(contexte.simuler(saisie(requete))
  .actuel.pensions_par_regime.map((pension) => [pension.regime, pension.montant]));

test("le régime général seul sert l'assurance volontaire : l'Agirc-Arrco n'en sait rien", () => {
  // À 67 ans, le taux plein est acquis avec ou sans l'assurance volontaire :
  // avant, ses trimestres effaceraient aussi la minoration de l'Agirc-Arrco,
  // qui suit celle du régime général, sans rien changer à ses points.
  const aSoixanteSeptAns = { liquidation: "2029-04-01" };
  const avec = pensions({ ...VOLONTAIRE, ...aSoixanteSeptAns });
  const sans = pensions({ ...EXPATRIEE, ...aSoixanteSeptAns });
  assert.ok(avec.regime_general > sans.regime_general,
    `${avec.regime_general} ≤ ${sans.regime_general}`);
  for (const regime of ["agirc_arrco", "arrco", "arrco_tranche_2"]) {
    assert.equal(avec[regime], sans[regime], regime);
  }
});

test("le salaire forfaitaire n'est pas un revenu d'activité : il ne se nette ni ne s'impose", () => {
  const avec = revenusDActivite(carriere(VOLONTAIRE));
  const sans = revenusDActivite(carriere(EXPATRIEE));
  assert.deepEqual([...avec.entries()], [...sans.entries()]);
});

// -- la saisie --------------------------------------------------------------------

test("l'adresse garde la catégorie de l'assurance volontaire", () => {
  const relue = saisie(VOLONTAIRE);
  assert.equal(relue.etranger[0].avv, "3");
  assert.equal(new URLSearchParams(relue.requete()).get("etranger1_avv"), "3");
  assert.equal(new URLSearchParams(saisie(EXPATRIEE).requete()).get("etranger1_avv"), null);
});

const REFUS = [
  [{ etranger1_avv: "5" }, "Période à l'étranger n° 1 : « 5 » n'est pas une catégorie "
    + "d'assurance volontaire — 1, 2, 3 ou 4 ; la 4e, celle des moins de vingt-deux ans, "
    + "s'applique d'elle-même depuis 1969."],
  [{ etranger1_avv: "2", etranger1_activite: "non_salariee" }, "Période à l'étranger "
    + "n° 1 : l'assurance volontaire que ce champ décrit est celle des salariés "
    + "(L. 742-1) ; celle des non-salariés (L. 742-6) n'est pas modélisée."],
  [{ etranger1_avv: "2", etranger1_debut: "2015-02-01", etranger1_fin: "2015-05-01" },
    "Période à l'étranger n° 1 : l'assurance volontaire se paie par trimestre civil "
    + "entier, et la période n'en couvre aucun."],
  [{ etranger1_avv: "2", debut: "1960-01-01", naissance: "1942-03-15",
    liquidation: "2004-04-01", etranger1_debut: "1965-01-01", etranger1_fin: "1970-01-01" },
  "Période à l'étranger n° 1 : l'assurance volontaire des salariés expatriés ne court "
    + "qu'à partir de juillet 1966 (loi n° 65-555 du 10 juillet 1965, décret "
    + "n° 66-303 du 13 mai 1966)."],
  [{ etranger1_avv: "2", releve: "2014:salarie_prive_non_cadre:30000" },
    "Période à l'étranger n° 1 : un relevé porte déjà les salaires de l'assurance "
    + "volontaire ; écrivez-les à ses années, sous le statut "
    + "« assure_volontaire_expatrie »."],
];

for (const [champs, message] of REFUS) {
  test(`refusé : ${message.slice(0, 70)}…`, () => {
    assert.throws(() => carriere({ ...EXPATRIEE, ...champs }),
      (erreur) => erreur instanceof ErreurSaisie && erreur.message === message);
  });
}

test("le statut de l'assurance volontaire ne se choisit pas pour un métier", () => {
  assert.throws(() => carriere({ ...EXPATRIEE, statut: ASSURANCE_VOLONTAIRE }),
    (erreur) => erreur instanceof ErreurSaisie
      && erreur.message.includes("se déclare sur une période à l'étranger"));
});

test("un relevé dit l'assurance volontaire par son statut, au régime général seul", () => {
  const lignes = carriere({
    naissance: "1962-03-15", liquidation: "2027-04-01",
    releve: "2014:salarie_prive_non_cadre:30000\n2015:assure_volontaire_expatrie:19020",
  }).lignes.filter((ligne) => ligne.annee === 2015);
  assert.equal(lignes.length, 1);
  assert.equal(lignes[0].affiliation, ASSURANCE_VOLONTAIRE);
  assert.equal(lignes[0].revenu, 19020);
  assert.equal(lignes[0].trimestres_valides, 4);
});
