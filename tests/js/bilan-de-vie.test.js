/**
 * Le bilan d'une vie : ce qu'une carrière laisse de salaires nets et de
 * retraite nette, et ce qu'elle cotise (`BilanDeVie`, `moteur/js/cycle-de-vie.js`),
 * puis le même parcours rejoué d'une génération à l'autre
 * (`Contexte.bilanDeVieGenerations`, `moteur/js/contexte.js`).
 *
 * Ces essais tiennent les définitions, sur des sommes posées à la main et sur
 * ce que la saisie dit. Les montants, eux, se confrontent ailleurs : ses
 * cotisations et sa durée de retraite au COR, son salaire net à la loi, dans
 * `tests/test_cycle_de_vie_references.py` ; ici, le bilan d'une carrière entière
 * rend les indicateurs que ce module confronte déjà à TRAJECTOiRE, au COR et à
 * l'OCDE.
 *
 *     node --test tests/js/bilan-de-vie.test.js
 */

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { salaireMoyenAnnuel } from "../../moteur/js/carriere.js";
import { PARAMETRES_DEFAUT } from "../../moteur/js/config.js";
import { Contexte } from "../../moteur/js/contexte.js";
import {
  GENERATIONS_BILAN_DE_VIE, bilanDeVie, conventionNette, fluxDesSystemes, indicateurs,
} from "../../moteur/js/cycle-de-vie.js";
import { Saisie } from "../../moteur/js/saisie.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const contexte = new Contexte(
  JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8")));
const simulateur = contexte.simulateur();

function proche(obtenu, attendu, tolerance, message = "") {
  assert.ok(typeof obtenu === "number" && Math.abs(obtenu - attendu) <= tolerance,
    `${message} : ${obtenu} n'est pas ${attendu} ± ${tolerance}`);
}

/** La carrière au salaire moyen qu'une page simule, née et partie le 1er janvier. */
const AU_SALAIRE_MOYEN = {
  naissance: "1982-01-01", sexe: "H", statut: "salarie_prive_non_cadre",
  debut: "22", liquidation: "64", unite_revenu: "moyen", salaire: "1.0",
};

const saisieDe = (champs = {}) => Saisie.depuisRequete(
  { ...AU_SALAIRE_MOYEN, ...champs }, false, contexte.paquet.presomptions);

const bilanDe = (saisie) => {
  const comparaison = contexte.simuler(saisie);
  return bilanDeVie(contexte.simulateur(comparaison.parametres), comparaison);
};

// -- un bilan ------------------------------------------------------------------

/**
 * Une pension de 1 000 € par mois en euros de 2026, que les prix seuls
 * revalorisent : en euros constants, le bilan en garde 1 000 € par mois,
 * moins ce que les prélèvements retiennent, autant d'années que dure la
 * retraite. Au niveau de vie de 2026, elle pèse moins, d'autant que les
 * salaires montent plus vite que les prix.
 */
test("une pension que les prix revalorisent garde sa valeur en euros constants", () => {
  const comparaison = contexte.simuler(saisieDe());
  const { actuel } = fluxDesSystemes(simulateur, comparaison, { nets: true });
  const { macro } = simulateur;
  const annees = [...actuel.niveaux.keys()];
  const flux = actuel.remplace({
    niveaux: new Map(annees.map((annee) => [annee, 12_000 * macro.coefficientPrix(2026, annee)])),
  });
  const bilan = bilanDeVie(simulateur, comparaison, "actuel", { actuel: flux });
  const parMois = bilan.retraite_nette_constante / (12 * bilan.duree_retraite);
  // La CSG, la CRDS et la CASA, 9,1 %, et 1 % sur la complémentaire.
  assert.ok(parMois > 1_000 * (1 - 0.101) && parMois < 1_000 * (1 - 0.091), `${parMois}`);
  const euros = bilan.enEurosNiveauDeVie(macro, 2026);
  assert.ok(euros.retraite_nette < bilan.retraite_nette_constante);
  assert.equal(euros.retraite_nette_constante, bilan.retraite_nette_constante);
});

/**
 * Cent euros de 2026 cotisés chacune des quarante-deux années font 4 200 € en
 * euros constants, et chaque euro cotisé y rend la retraite, en euros constants
 * elle aussi, divisée par 4 200. Au niveau de vie, le même euro rend moins : les
 * salaires montent plus vite que les prix de la cotisation à la pension.
 */
test("un euro cotisé rend davantage en euros constants qu'au niveau de vie", () => {
  const comparaison = contexte.simuler(saisieDe());
  const { actuel } = fluxDesSystemes(simulateur, comparaison, { nets: true });
  const { macro } = simulateur;
  const annees = Array.from({ length: 42 }, (_, rang) => 2004 + rang);
  const flux = actuel.remplace({
    cotisations: new Map(annees.map((annee) => [annee, 100 * macro.coefficientPrix(2026, annee)])),
  });
  const bilan = bilanDeVie(simulateur, comparaison, "actuel", { actuel: flux });
  proche(bilan.cotisations_retraite_constantes, 4_200, 1e-6, "cotisations");
  proche(bilan.taux_recuperation_constant, bilan.retraite_nette_constante / 4_200, 1e-9, "rendu");
  assert.ok(bilan.taux_recuperation < bilan.taux_recuperation_constant);
  const euros = bilan.enEurosNiveauDeVie(macro, 2026);
  assert.equal(euros.cotisations_retraite_constantes, bilan.cotisations_retraite_constantes);
});

/**
 * Le bilan d'une carrière entière et ses indicateurs de cycle de vie, sous la
 * même convention nette, sont les mêmes sommes : le taux de récupération rend
 * ses cotisations, le taux d'annuité ses salaires nets. Les indicateurs sont
 * confrontés à TRAJECTOiRE, au COR et à l'OCDE.
 */
test("le bilan d'une carrière rend les indicateurs de son cycle de vie", () => {
  for (const [statut, naissance, debut, liquidation] of [
    ["salarie_prive_non_cadre", "1982-01-01", "22", "64"],
    ["salarie_prive_cadre", "1955-06-01", "24", "66"],
    ["fonctionnaire_etat", "1975-03-01", "25", "65"],
    ["artisan", "1970-09-01", "25", "67"],
  ]) {
    const comparaison = contexte.simuler(saisieDe({ statut, naissance, debut, liquidation }));
    const flux = fluxDesSystemes(simulateur, comparaison, { nets: true }).actuel;
    const lus = indicateurs(flux, simulateur, conventionNette(simulateur, comparaison));
    const bilan = bilanDeVie(simulateur, comparaison);
    proche(bilan.duree_retraite, lus.duree_retraite, 1e-9, `${statut}, durée de retraite`);
    proche(bilan.taux_recuperation, lus.taux_recuperation, 1e-9, `${statut}, récupération`);
    proche(bilan.retraite_nette / bilan.salaires_nets, lus.taux_annuite, 1e-9,
      `${statut}, annuité`);
    proche(bilan.retraite_nette / bilan.cotisations_retraite, lus.taux_recuperation, 1e-9,
      `${statut}, cotisations`);
  }
});

/**
 * De 22 ans au 1er janvier 2004 à 64 ans au 1er janvier 2046 : quarante-deux
 * ans, et non les quarante-trois années civiles qu'une année entamée ferait
 * compter. L'année sans emploi n'est pas une année travaillée.
 */
test("les années travaillées se comptent au mois, sans les périodes sans emploi", () => {
  const entiere = bilanDe(saisieDe());
  proche(entiere.annees_travaillees, 42, 1e-9, "carrière continue");
  proche(entiere.gain_par_annee_travaillee, entiere.total_vie_net / 42, 1e-9, "par an");
  const partieEnJuillet = bilanDe(saisieDe({ liquidation: "64.5" }));
  proche(partieEnJuillet.annees_travaillees, 42.5, 1e-9, "départ en juillet");
  const interrompue = bilanDe(saisieDe({
    metier2_debut: "30", metier2_statut: "chomage_non_indemnise",
    metier3_debut: "36", metier3_statut: "salarie_prive_non_cadre", metier3_salaire: "1.0",
  }));
  proche(interrompue.annees_travaillees, 36, 1e-9, "six ans sans emploi");
});

// -- d'une génération à l'autre ------------------------------------------------

/** Les débuts de la saisie dans chaque génération repère, en mois. */
const debutsDe = (champs = {}) => GENERATIONS_BILAN_DE_VIE.map((generation) => Math.round(
  12 * contexte.debutDansLaGeneration(saisieDe(champs), generation)));
const enMois = (...ages) => ages.map(([ans, mois = 0]) => 12 * ans + mois);

/**
 * L'âge moyen de la première année de quatre trimestres, que la DREES publie pour
 * une génération sur deux (« Les retraités et les retraites », édition 2026,
 * fiche 12, graphique 1). Hommes : 22,3 ans pour la génération 1982 ; 19,6 pour
 * 1942, la plus ancienne ; 19,1 et 18,9 pour 1946 et 1950 ; 19,3 et 19,5 pour
 * 1954 et 1956 ; 20,3 et 20,9 pour 1964 et 1966 ; 22,1 et 22,2 pour 1974 et
 * 1976 ; 22,7 pour 1990, la dernière. Femmes : 22,6 pour 1982, puis 19,7 ; 19,3
 * et 19,3 ; 19,8 et 19,9 ; 21,3 et 21,8 ; 22,9 et 23,0 ; 22,7. Qui est né en
 * 1982 et commence à 22 ans devance la moyenne de trois dixièmes d'année, et la
 * devance d'autant dans chaque génération.
 */
test("chaque génération commence à l'âge de son époque", () => {
  assert.deepEqual(debutsDe(), enMois(
    [19, 4], [19, 4], [19, 4], [18, 8], [19, 1], [20, 4], [21, 10], [22, 5], [22, 5]));
  assert.deepEqual(debutsDe({ sexe: "F" }), enMois(
    [19, 1], [19, 1], [19, 1], [18, 8], [19, 3], [20, 11], [22, 4], [22, 1], [22, 1]));
  // Un médecin installé à 28 ans reste un débutant tardif de chaque génération.
  assert.deepEqual(debutsDe({ statut: "medecin_liberal", debut: "28" }),
    debutsDe().map((mois) => mois + 12 * 6));
  // Dans la sienne, le lecteur commence à l'âge qu'il a dit.
  assert.equal(contexte.debutDansLaGeneration(saisieDe({ debut: "19.5" }), 1982), 19.5);
});

/**
 * L'école est obligatoire jusqu'à treize ans (loi du 28 mars 1882, art. 4), jusqu'à
 * quatorze pour qui ne les a pas le 13 août 1936 (loi du 9 août 1936), et jusqu'à
 * seize pour qui a six ans à partir du 1er janvier 1959 (ordonnance n° 59-45 du
 * 6 janvier 1959, art. 1er), donc né depuis 1953. Qui a commencé plus tôt que
 * cela, en apprentissage, garde son âge. À l'autre bout, la saisie n'accepte pas
 * de début après quarante ans.
 */
test("aucune génération ne commence avant la fin de l'école, ni après quarante ans", () => {
  assert.deepEqual(debutsDe({ debut: "16" }), enMois(
    [13, 4], [14], [14], [14], [16], [16], [16], [16, 5], [16, 5]));
  assert.deepEqual(debutsDe({ debut: "15" }), enMois(
    [13], [14], [14], [14], [15], [15], [15], [15, 5], [15, 5]));
  const ne = (champs) => saisieDe({ naissance: "1950-01-01", ...champs });
  assert.equal(contexte.debutDansLaGeneration(ne({ debut: "38" }), 2005), 40);
  assert.equal(contexte.debutDansLaGeneration(ne({ debut: "30" }), 2005), 33 + 10 / 12);
});

/**
 * Depuis juillet 1930, les assurances sociales prélèvent 8 % du salaire, moitié sur
 * l'assuré, moitié sur l'employeur, et en affectent la moitié « à la couverture du
 * risque vieillesse » (loi du 5 avril 1928, art. 2, § 3, rédaction du 30 avril 1930) ;
 * 7 % en 1936 (décret-loi du 28 octobre 1935, art. 40). Placées jusqu'à la fin de
 * 1940, ces cotisations n'entrent dans aucun compte notionnel. La paie les a
 * supportées pourtant, et leurs trimestres sont dans la pension (CSS, R. 351-9) :
 * chaque système les verse, comme le reste de la carrière.
 */
test("les cotisations d'avant 1941 sont versées, quoiqu'aucun compte ne les porte", () => {
  const comparaison = contexte.simuler(saisieDe({
    naissance: "1915-01-01", debut: "19", liquidation: "65", salaire: "0.5" }));
  const aSesRegles = contexte.simulateur(comparaison.parametres);
  const systemes = Object.entries(fluxDesSystemes(aSesRegles, comparaison));
  assert.ok(systemes.length > 1);
  for (const [scenario, { cotisations, revenus }] of systemes) {
    assert.equal(Math.min(...cotisations.keys()), 1934, scenario);
    for (let annee = 1934; annee <= 1941; annee += 1) {
      proche(cotisations.get(annee) / revenus.get(annee), annee === 1936 ? 0.035 : 0.04, 1e-9,
        `${scenario}, ${annee}`);
    }
  }
});

/**
 * Hors des assurances sociales, les années d'avant 1941 se comptent comme les
 * suivantes : les chemins de fer prélèvent « une part ouvrière de 5 % » jusqu'en 1946
 * (Institut d'histoire sociale des cheminots, cahier n° 42, 2011, p. 7) ; aucun texte
 * lu ne change en 1941 la retenue du fonctionnaire.
 */
test("la retenue des régimes spéciaux est la même en 1940 et en 1941", () => {
  const tauxDe = (statut) => {
    const comparaison = contexte.simuler(saisieDe({
      naissance: "1915-01-01", debut: "19", liquidation: "60", statut }));
    const { cotisations, revenus } = fluxDesSystemes(
      contexte.simulateur(comparaison.parametres), comparaison).actuel;
    return [1934, 1940, 1941].map((annee) => cotisations.get(annee) / revenus.get(annee));
  };
  for (const taux of tauxDe("agent_sncf")) proche(taux, 0.05, 1e-9, "SNCF");
  const [debut, avant, apres] = tauxDe("fonctionnaire_etat");
  proche(debut, apres, 1e-9, "fonctionnaire, 1934");
  proche(avant, apres, 1e-9, "fonctionnaire, 1940");
});

/**
 * Avant le 1er avril 1983, le taux de la pension du régime général croît avec
 * l'âge seul : 25 % à soixante ans, cinq points de plus par an, 50 % à
 * soixante-cinq (décret n° 45-0179 du 29 décembre 1945, art. 70). L'homme né le
 * 1er janvier 1915 n'a donc le taux plein qu'en 1980 ; la femme de trente-sept ans
 * et demi d'assurance l'a dès soixante-trois ans en 1978 (loi n° 77-774 du 12 juillet
 * 1977 ; art. 70-2, c). L'ordonnance n° 82-270 le donne à soixante ans à la
 * génération 1930. Un maximum n'est pas un taux plein : au salaire moyen, la
 * pension de 1978 atteint la moitié du plafond dès 43,75 %, et l'âge ne dépend pas
 * du salaire.
 */
test("avant 1983, une pension ramenée au maximum n'est pas au taux plein", () => {
  const departs = (champs) => contexte.bilanDeVieGenerations(saisieDe(champs))
    .slice(0, 2).map((bilan) => [bilan.generation, bilan.age_depart]);
  for (const salaire of ["0.5", "1.0", "2.0"]) {
    assert.deepEqual(departs({ salaire }), [[1915, 65], [1930, 60]], salaire);
    assert.deepEqual(departs({ salaire, sexe: "F" }), [[1915, 63], [1930, 60]], salaire);
  }
});

/**
 * L'âge moyen de départ de chaque génération, tous métiers et toutes carrières,
 * que publie le COR (rapport annuel de juin 2026, figure 4.5), de 1906 à 2000, une
 * sur deux ou sur trois avant 1942 : il ne dit rien de celles de 1917 ni de 2005, et
 * la page n'en déduit rien. Le tableau suit une carrière sans interruption,
 * partie dès le taux plein. De 1930 à 1975, elle devance la moyenne d'un an et demi
 * au plus : celle-ci compte les carrières incomplètes, qui attendent. En 1915, elle
 * la suit de deux ans : la moyenne compte les fonctionnaires, les régimes spéciaux
 * et les départs à pension réduite. En 1990, les deux se tiennent à six mois près.
 */
test("les départs du tableau suivent l'âge moyen de chaque génération", () => {
  const serie = contexte.bilanDeVieGenerations(saisieDe());
  const publies = serie.map(({ generation }) => contexte.ageMoyenDeDepart(generation));
  assert.deepEqual(publies.map((age) => (age === null ? null : Number(age.toFixed(1)))),
    [62.8, 61.0, 60.9, 60.4, 61.9, 63.5, 64.5, 64.6, null]);
  assert.deepEqual(
    [1905, 1906, 1915, 1917, 1918, 2000, 2001].map((g) => contexte.ageMoyenDeDepart(g) === null),
    [true, false, false, true, false, false, true]);
  const ecarts = serie.slice(0, -1).map(({ age_depart }, rang) => age_depart - publies[rang]);
  proche(ecarts[0], 2.2, 0.05, "1915");
  for (const ecart of ecarts.slice(1)) assert.ok(ecart > -1.5 && ecart < 0.45, `${ecarts}`);
});

/**
 * Chaque génération de la série est celle qu'on obtient en saisissant sa
 * naissance, son début et son départ : mêmes réglages, même métier, même revenu.
 * C'est ce qui la rend comparable à la carrière saisie, que la page met en regard.
 */
test("chaque génération est celle que la page chiffrerait si on la saisissait", () => {
  const serie = contexte.bilanDeVieGenerations(saisieDe());
  assert.deepEqual(serie.map((bilan) => bilan.generation), [...GENERATIONS_BILAN_DE_VIE]);
  for (const bilan of serie) {
    const seule = bilanDe(saisieDe({
      naissance: `${bilan.generation}-01-01`, liquidation: String(bilan.age_depart),
      debut: String(contexte.debutDansLaGeneration(saisieDe(), bilan.generation)),
    }));
    for (const grandeur of ["salaires_nets", "retraite_nette", "cotisations_retraite",
      "annees_travaillees", "duree_retraite"]) {
      proche(bilan[grandeur], seule[grandeur], 1e-9, `${bilan.generation}, ${grandeur}`);
    }
  }
});

/**
 * Une période sans emploi, que le formulaire range parmi les métiers, suit le
 * parcours dans chaque génération : elle y dure autant, et y vient aussi
 * longtemps après le début.
 */
test("une période sans emploi suit le parcours d'une génération à l'autre", () => {
  const saisie = saisieDe({
    metier2_debut: "30", metier2_statut: "chomage_non_indemnise",
    metier3_debut: "36", metier3_statut: "salarie_prive_non_cadre", metier3_salaire: "1.0",
  });
  const serie = contexte.bilanDeVieGenerations(saisie);
  assert.equal(serie.length, GENERATIONS_BILAN_DE_VIE.length);
  for (const { generation, age_depart, annees_travaillees } of serie) {
    const debut = contexte.debutDansLaGeneration(saisie, generation);
    proche(annees_travaillees, age_depart - debut - 6, 1e-9, `${generation}`);
  }
  const ne = saisie.neEn(1955, 19.5);
  assert.deepEqual([ne.debut, ...ne.metiers.map((metier) => metier.debut)], [19.5, 27.5, 33.5]);
});

/** Une activité ajoutée commence et finit, elle aussi, aussi longtemps après le début. */
test("une activité ajoutée suit le parcours d'une génération à l'autre", () => {
  const saisie = saisieDe({
    metier2_debut: "30", metier2_statut: "artisan", metier2_salaire: "0.5",
    metier2_cumul: "oui", metier2_fin: "40",
  });
  const [ajoutee] = saisie.neEn(1955, 20).metiers;
  assert.deepEqual([ajoutee.cumul, ajoutee.debut, ajoutee.fin], [true, 28, 38]);
});

/**
 * Ce qu'une saisie date, ou que la personne a seule vécu, ne se transpose pas
 * à une autre génération : rien ne se compare alors, plutôt qu'un parcours
 * dont ces faits auraient disparu sans le dire.
 */
test("un parcours qui tient à sa génération ne se rejoue pas", () => {
  const cas = {
    "une naissance d'enfant": { enfants: "1", naissances: "2012" },
    "des années à temps partiel": { temps_partiel: "2010:2014:80" },
    "des années sans emploi désignées": { interruptions: "2010:2012:maladie" },
    "des années outre-mer": { outre_mer: "2010:2014:reunion" },
    "une retraite progressive": { progressive: "62", quotite: "60" },
    "un emploi après le départ": { emploi_retraite: "65", emploi_retraite_fin: "67" },
    "un relevé de carrière": {
      releve: "2004:salarie_prive_non_cadre:24000:4, 2005:salarie_prive_non_cadre:25000:4",
    },
  };
  for (const [nom, champs] of Object.entries(cas)) {
    assert.deepEqual(contexte.bilanDeVieGenerations(saisieDe(champs)), [], nom);
  }
  // Le conjoint, dont les dates sont les siennes, ne suit pas le parcours : il
  // ne l'empêche pas.
  const avecConjoint = contexte.bilanDeVieGenerations(saisieDe({
    conjoint: "1984", mariage: "2010",
  }));
  const seul = contexte.bilanDeVieGenerations(saisieDe());
  assert.deepEqual(avecConjoint.map((bilan) => bilan.total_vie_net),
    seul.map((bilan) => bilan.total_vie_net));
});

/**
 * La série ne lit que le droit en vigueur : le simulateur ne calcule alors que
 * lui (`actuelSeul`), et le chiffre comme au milieu des autres systèmes, avant
 * comme après l'année courante.
 */
test("le droit en vigueur seul est celui de la comparaison entière", () => {
  for (const champs of [{}, { naissance: "1950-03-15", liquidation: "62" },
    { statut: "fonctionnaire_etat", liquidation: "62" }]) {
    const carriere = contexte.carriere(saisieDe(champs));
    const entiere = simulateur.simuler(carriere);
    const seul = simulateur.simuler(carriere, { actuelSeul: true });
    assert.ok(entiere.scenarios.length > 0);
    assert.deepEqual(seul.scenarios, []);
    assert.equal(seul.actuel.pension_annuelle, entiere.actuel.pension_annuelle);
    assert.deepEqual(bilanDeVie(simulateur, seul), bilanDeVie(simulateur, entiere));
  }
});

const generationsDe = (statut) => contexte.bilanDeVieGenerations(saisieDe({ statut }))
  .map((bilan) => bilan.generation);

/**
 * Le corps des ingénieurs du contrôle de la navigation aérienne naît de la loi
 * n° 89-1007 du 31 décembre 1989 : entré en 1959, en 1966, en 1974 ou en 1985, on y
 * aurait travaillé des années sans cotiser ni acquérir de droits. De même du
 * non-salarié entré en 1934 : ses régimes naissent en 1949 (loi n° 48-101 du
 * 17 janvier 1948).
 */
test("une génération entrée avant la naissance du statut n'a pas de ligne", () => {
  assert.deepEqual(generationsDe("icna"), [1975, 1990, 2005]);
  for (const statut of ["medecin_liberal", "artisan", "notaire", "auxiliaire_medical"]) {
    assert.deepEqual(generationsDe(statut), GENERATIONS_BILAN_DE_VIE.slice(1), statut);
  }
});

/**
 * Le régime des cultes, créé par la loi n° 78-4 du 2 janvier 1978, ne cotise que
 * depuis le 1er janvier 1979, et valide sans rien demander les années d'avant : au
 * ministre né en 1915, une seule année de cotisations pour toute une carrière, un
 * euro en aurait rendu quarante. La première génération qui n'a travaillé qu'après
 * est celle de 1965.
 */
test("une génération validée sans cotiser n'a pas de ligne", () => {
  for (const statut of ["ministre_du_culte", "membre_congregation"]) {
    assert.deepEqual(generationsDe(statut), [1965, 1975, 1990, 2005], statut);
  }
});

/**
 * Le forfait du pharmacien n'est lu qu'à partir de 2008 (4 600 €), celui du
 * chirurgien-dentiste qu'à partir de 1980, celui de l'avocat qu'à partir de
 * 1978. Ramenés par les prix seuls, quand les salaires montaient bien plus vite,
 * ils prendraient 61 % d'un salaire moyen de 1952 au premier. La génération dont
 * plus d'un dixième des cotisations en viendrait n'a pas de ligne.
 */
test("un vieux forfait qu'on ne connaît pas n'invente pas de bilan", () => {
  assert.deepEqual(generationsDe("pharmacien"), [1955, 1965, 1975, 1990, 2005]);
  assert.deepEqual(generationsDe("avocat"), [1948, 1955, 1965, 1975, 1990, 2005]);
  assert.deepEqual(generationsDe("chirurgien_dentiste_ou_sage_femme"),
    [1940, 1948, 1955, 1965, 1975, 1990, 2005]);
  assert.deepEqual(generationsDe("salarie_prive_non_cadre"), [...GENERATIONS_BILAN_DE_VIE]);
});

/** Qui est né un 29 février se rejoue aussi dans une année qui n'en a pas. */
test("un 29 février se rejoue dans toutes les générations", () => {
  const serie = contexte.bilanDeVieGenerations(saisieDe({ naissance: "1984-02-29" }));
  assert.equal(serie.length, GENERATIONS_BILAN_DE_VIE.length);
});

/**
 * Le simulateur ne suit pas les conventions de projection du COR (décision du
 * propriétaire du 5 octobre 2026, `Parametres.conventions_cor`) : la série non
 * plus, qui suit les réglages du lecteur.
 */
test("la série suit les réglages du site, et non les conventions du COR", () => {
  assert.equal(PARAMETRES_DEFAUT.conventions_cor, false);
  const saisie = saisieDe();
  const jeune = contexte.bilanDeVieGenerations(saisie).at(-1);
  assert.equal(jeune.generation, 2005);
  const sousLeCor = contexte.simulateur({
    ...saisie.parametres(contexte.base), conventions_cor: true });
  const comparaison = sousLeCor.simuler(contexte.carriere(saisieDe({
    naissance: "2005-01-01", liquidation: String(jeune.age_depart),
    debut: String(contexte.debutDansLaGeneration(saisie, 2005)) })));
  const duCor = bilanDeVie(sousLeCor, comparaison);
  assert.ok(Math.abs(jeune.retraite_nette / duCor.retraite_nette - 1) > 1e-3);
});

/** Au niveau de vie d'une année, l'unité est le salaire moyen de cette année-là. */
test("le niveau de vie d'une année est son salaire moyen", () => {
  const bilan = bilanDe(saisieDe());
  const euros = bilan.enEurosNiveauDeVie(simulateur.macro, 2026);
  const unite = salaireMoyenAnnuel(simulateur.macro, 2026);
  proche(euros.total_vie_net, bilan.total_vie_net * unite, 1e-6, "total");
  proche(euros.total_vie_net, euros.salaires_nets + euros.retraite_nette, 1e-6, "somme");
  proche(euros.total_vie_apres_impot,
    euros.salaires_apres_impot + euros.retraite_apres_impot, 1e-6, "après impôt");
});
