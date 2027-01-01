/**
 * Le minimum vieillesse des collectivités d'outre-mer que l'allocation de solidarité aux
 * personnes âgées n'atteint pas, ou qui la servent à d'autres montants.
 *
 * « Toute personne justifiant d'une résidence stable et régulière sur le territoire
 * métropolitain ou dans une collectivité mentionnée à l'article L. 751-1 » (L. 815-1) : ni la
 * Nouvelle-Calédonie, ni la Polynésie française, ni Wallis-et-Futuna, ni Mayotte avant 2028.
 * Chacune a la sienne (fiches `complement_retraite_de_solidarite_nouvelle_caledonie`,
 * `allocation_complementaire_de_retraite_polynesie`,
 * `allocation_speciale_personnes_agees_mayotte`), Wallis-et-Futuna aussi, que rien ne calcule
 * ici, faute du texte qui en fixe le montant ; Saint-Pierre-et-Miquelon sert celle de la
 * métropole à ses montants (fiche `aspa_saint_pierre_et_miquelon`). L'étape « foyer et net » les
 * demande à la date où elle lit les ressources. Avant 2007, la CAFAT portait la pension
 * elle-même à un minimum, que la liquidation demande (fiche `cafat_minimum_de_pension`).
 */

import { DateMois, MOIS_PAR_AN } from "../calendrier.js";
import { formatFixe } from "../format.js";
import { Fiabilite, fiabiliteDepuisTexte } from "../serie.js";
import { dateDEffet } from "./commun.js";
import { regimesDuStatutRoute } from "./coordonner.js";
import { avantLAspa, COUPLE, DEUX_ALLOCATAIRES, PERSONNE_SEULE } from "./foyer.js";
import { reconnuInapte } from "./invalidite.js";
import { anneesDeCafat, anticipationDeLaFiche, ligneDatee } from "./ouvrir.js";

/** Mille francs CFP font 8,38 euros : un franc par mois, en euros par an. */
const PAR_AN = 12 * 0.00838;
const enFrancs = (francs) => formatFixe(francs, Number.isInteger(francs) ? 0 : 2, true);

const CAFAT = "cafat_nouvelle_caledonie";
/** Les étages dont la pension est une « retraite de base ». */
const DE_BASE = new Set(["base", "integre"]);
const FICHE_DE_LA_CAFAT = "cafat_pension_de_base";

/** Ce que déclare qui réside en métropole ou dans un département d'outre-mer après son départ. */
export const METROPOLE = "metropole";

/**
 * Les collectivités, sous leur code de pays (ISO 3166), leurs régimes, et la fiche de leur
 * minimum. `servir` rend `{montant, plafond, fiabilite, detail}`, en euros par an.
 */
export const COLLECTIVITES = Object.freeze({
  NC: {
    nom: "Nouvelle-Calédonie", lieu: "en Nouvelle-Calédonie",
    regimes: [CAFAT, "fonctionnaires_pacifique"],
    fiche: "complement_retraite_de_solidarite_nouvelle_caledonie",
    libelle: "Complément de retraite de solidarité (CRS)", servir: complementDeSolidarite,
  },
  PF: {
    nom: "Polynésie française", lieu: "en Polynésie française",
    regimes: ["cps_polynesie", "cps_polynesie_tranche_b"],
    fiche: "allocation_complementaire_de_retraite_polynesie",
    libelle: "Allocation complémentaire de retraite (Polynésie française)",
    servir: revenuMinimumDePolynesie,
  },
  WF: {
    nom: "Wallis-et-Futuna", lieu: "à Wallis-et-Futuna", regimes: ["wallis_et_futuna"],
    fiche: null, libelle: "", servir: null,
  },
  YT: {
    nom: "Mayotte", lieu: "à Mayotte", regimes: ["cssm_mayotte"],
    fiche: "allocation_speciale_personnes_agees_mayotte",
    libelle: "Allocation spéciale pour les personnes âgées (Mayotte)", servir: selonLeBareme,
  },
  PM: {
    nom: "Saint-Pierre-et-Miquelon", lieu: "à Saint-Pierre-et-Miquelon",
    regimes: ["cps_saint_pierre_et_miquelon"], fiche: "aspa_saint_pierre_et_miquelon",
    libelle: "Minimum vieillesse (ASPA de Saint-Pierre-et-Miquelon)", servir: selonLeBareme,
  },
});

/** Aucun minimum : l'âge, la résidence, les ressources ou l'absence de texte. */
const AUCUN = Object.freeze({
  montant: 0.0, plafond: null, fiabilite: Fiabilite.CERTIFIEE, detail: "" });

/** Le parcours de chaque carrière d'une collectivité à l'autre, lu une fois. */
const PARCOURS = new WeakMap();

const moisDe = (jour) => new DateMois(Number(jour.slice(0, 4)), Number(jour.slice(5, 7)));

/**
 * Où s'exerce ce statut : le code de sa collectivité, `METROPOLE`, ou `null` quand il
 * n'affilie à aucun régime (l'inactivité), qui ne dit pas où l'on vit.
 */
function lieuDuStatut(moteur, statut) {
  const regimes = regimesDuStatutRoute(moteur, statut);
  if (regimes.size === 0) {
    return null;
  }
  const code = Object.keys(COLLECTIVITES).find(
    (cle) => COLLECTIVITES[cle].regimes.some((regime) => regimes.has(regime)));
  return code ?? METROPOLE;
}

/**
 * Où la carrière finit, et depuis quand elle s'y tient : `{lieu, depuis}`, `depuis` nul pour
 * qui n'a jamais travaillé ailleurs.
 */
function finDuParcours(moteur, carriere) {
  if (!PARCOURS.has(carriere)) {
    let lu = { lieu: null, depuis: null };
    for (const ligne of carriere.lignes.filter(({ cumulee }) => !cumulee)) {
      for (const { statut, annee, debut } of carriere.tranchesDeLaLigne(ligne)) {
        const lieu = lieuDuStatut(moteur, statut);
        if (lieu !== null && lieu !== lu.lieu) {
          lu = { lieu, depuis: lu.lieu === null ? null : new DateMois(annee, debut) };
        }
      }
    }
    PARCOURS.set(carriere, lu);
  }
  return PARCOURS.get(carriere);
}

/**
 * La collectivité où la personne réside après son départ, sous son code ; `null` en métropole,
 * dans un département d'outre-mer ou à l'étranger. Celle que la saisie déclare ; sinon, là où
 * sa carrière finit (présomption `residence_en_france`).
 */
export function collectiviteDeResidence(moteur, carriere) {
  if (carriere === null || carriere.residence !== null) {
    return null;
  }
  const lieu = carriere.collectivite ?? finDuParcours(moteur, carriere).lieu;
  return lieu === METROPOLE ? null : lieu;
}

/** Déclare-t-elle résider où sa carrière ne finit pas, ce qui ne fait courir la durée qu'au départ ? */
export const installeeAuDepart = (moteur, carriere) => carriere.collectivite !== null
  && carriere.collectivite !== finDuParcours(moteur, carriere).lieu;

/** Y réside-t-elle ce jour-là depuis la durée que le texte demande, départ compris ? */
function resideDepuisAssez(moteur, code, regle, { carriere, jour }) {
  const exigees = ligneDatee(regle.annees_de_residence, jour)?.annees ?? 0;
  const { lieu, depuis } = finDuParcours(moteur, carriere);
  const arrivee = lieu === code ? depuis : carriere.dateLiquidation;
  return arrivee === null || moisDe(jour).rang - arrivee.rang >= exigees * MOIS_PAR_AN;
}

/**
 * L'âge a-t-il été atteint un jour où le texte d'alors ouvrait l'allocation à cet âge, depuis le
 * `depart` ? Qui l'a reçue à soixante ans la garde quand l'âge passe à soixante-deux. `ageAu` rend
 * l'âge au premier jour d'un mois ; `cle`, la colonne de la table ; `depart`, nul pour un conjoint.
 */
function aEuLAge(ages, jour, ageAu, cle = "age", depart = null) {
  return ages.some((ligne, rang) => {
    const suivante = ages[rang + 1]?.depuis ?? null;
    const dernier = suivante !== null && suivante <= jour
      ? moisDe(suivante).plusMois(-1) : moisDe(jour);
    return ligne.depuis <= jour && dernier.rang >= (depart?.rang ?? 0)
      && ageAu(dernier) + 1e-9 >= ligne[cle];
  });
}

/** Le montant du palier que ces années atteignent, `undefined` avant le premier. */
const duPalier = (paliers, annees) => paliers[Math.max(
  ...Object.keys(paliers).map(Number).filter((duree) => duree <= annees))];

/**
 * Le minimum de la pension prise à la CAFAT avant 2007, selon les années de salariat, en euros
 * par an : `{montant, fiabilite, detail}`, ou `null`.
 */
export function minimumDePensionCafat(moteur, carriere) {
  const effet = dateDEffet(carriere);
  const regle = effet === null ? null : moteur.fichesDatees.regle(
    "cafat_minimum_de_pension", effet);
  if (!regle?.par_duree) {
    return null;
  }
  // Jusqu'en mai 1985, les années d'après 60 ans ne comptent que pour atteindre l'un des deux
  // premiers paliers (délibération n° 362 du 9 décembre 1971).
  const toutes = anneesDeCafat(moteur, carriere);
  const annees = Math.min(toutes, Math.max(regle.apres_60_ans_jusqu_a ?? toutes,
    anneesDeCafat(moteur, carriere, carriere.dateDeLAge(60))));
  const servis = Math.max(regle.plancher ?? 0, (duPalier(regle.par_duree, annees) ?? 0)
    * moteur.macro.coefficientPrix(regle.aux_prix_de, carriere.anneeLiquidation));
  return servis === 0 ? null : {
    montant: servis * PAR_AN, fiabilite: fiabiliteDepuisTexte(regle.fiabilite),
    detail: `${enFrancs(Math.round(servis))} F CFP par mois pour ${annees} années de salariat`,
  };
}

/** L'âge du conjoint, en années révolues, au premier jour de ce mois. */
const ageDuConjoint = ({ naissance }) => (date) => Math.floor(
  (date.rang - moisDe(naissance).rang - (naissance.endsWith("-01") ? 0 : 1)) / MOIS_PAR_AN);

/**
 * Le minimum que la collectivité `code` sert à la personne le jour `demande.jour`, à la place de
 * l'allocation de la métropole : `{montant, plafond, fiabilite, detail, libelle}`. La demande
 * porte la `carriere`, l'`annee`, le `total` de ses pensions, `parRegime`, la liste
 * `{regime, montant, date_effet, au_depart}` de celles que des régimes français servent, son
 * `conjoint`, les ressources de celui-ci, `duConjoint` ; `ageAtteint`, l'âge de l'allocation de
 * métropole, pour la fiche qui n'en écrit pas ; et `sejour`, si les mois passés en France
 * suffisent à celle-ci, pour la fiche qui les compte.
 */
export function minimumDeLaCollectivite(moteur, code, demande) {
  const { fiche, libelle, servir } = COLLECTIVITES[code];
  const { carriere, jour, ageAtteint, sejour } = demande;
  const regle = fiche === null ? {} : moteur.fichesDatees.versionAuxDates(
    fiche, { "pension.echeance": jour })?.parametres ?? {};
  const age = regle.ages === undefined ? ageAtteint : aEuLAge(regle.ages, jour,
    (date) => carriere.ageAu(date), reconnuInapte(carriere) ? "inapte" : "age",
    carriere.dateLiquidation);
  const table = regle.minimum_par_mois ?? regle.bareme_par_an;
  const ouvert = table !== undefined && resideDepuisAssez(moteur, code, regle, demande)
    && (sejour || !regle.sejour_de_la_metropole) && (age || servir === complementDeSolidarite);
  return { libelle, ...(ouvert ? servir(moteur, regle, demande) : AUCUN) };
}

/**
 * Ce que les montants d'une ligne datée valent cette année, et leur fiabilité : ceux du texte
 * jusqu'à la dernière année relevée, puis les prix ; d'une ligne qui porte `aux_prix_de`, le
 * montant de cette année-là ramené par eux.
 */
function auxPrix(moteur, regle, ligne, annee) {
  const lue = regle.fiabilite === undefined
    ? Fiabilite.HAUTE : fiabiliteDepuisTexte(regle.fiabilite);
  const derniere = regle.relevees_jusqu_en;
  if (ligne.aux_prix_de !== undefined) {
    return [moteur.macro.coefficientPrix(ligne.aux_prix_de, annee), Fiabilite.MOYENNE];
  }
  return annee <= derniere ? [1.0, lue]
    : [moteur.macro.coefficientPrix(derniere - 1, annee - 1), Fiabilite.MOYENNE];
}

/**
 * La pension de la CAFAT a-t-elle été prise à l'âge légal d'alors, ou avant lui sans abattement,
 * et cet âge est-il atteint ce jour ? L'abattement n'écarte le complément qu'aux admissions que
 * la règle vise. Jusqu'en 2011, elle devait l'avoir été à soixante ans (`prise_des`).
 */
function admisAuComplement(moteur, regle, carriere, effet, jour) {
  const admise = carriere.liquideeAu(moisDe(effet));
  if (regle.prise_des !== undefined) {
    return admise.age_liquidation + 1e-9 >= regle.prise_des;
  }
  const anticipation = anticipationDeLaFiche(
    moteur, { regles_de_l_anticipation: FICHE_DE_LA_CAFAT }, admise);
  if (anticipation === null
      || carriere.ageAu(moisDe(jour)) + 1e-9 < anticipation.ageDeLiquidation) {
    return false;
  }
  const age = admise.age_liquidation;
  const trimestres = admise.trimestresCumules(admise.lignes.filter(
    ({ annee }) => annee <= admise.anneeLiquidation));
  return effet < regle.abattement_exclu_depuis || age + 1e-9 >= anticipation.ageDeLiquidation
    || anticipation.sansAbattement(trimestres, age);
}

/** La pension est-elle assez petite, au jour où elle est prise, pour être payée en une fois ? */
const payeeEnUneFois = (regle, { montant, au_depart }, effet) => (au_depart ?? montant) + 1e-9
  < PAR_AN * (ligneDatee(regle.payee_en_une_fois_sous, effet)?.par_mois ?? 0);

/**
 * Le complément de retraite de solidarité de la Nouvelle-Calédonie : un minimum par mois selon
 * les années d'activité, moins les pensions de base, arrondi à la dizaine de francs, sans porter
 * les ressources de la personne au-delà d'un plafond mensuel ; rien au-dessus d'un plafond annuel
 * de ressources du ménage.
 */
function complementDeSolidarite(moteur, regle, demande) {
  const { carriere, jour, annee, total, parRegime, conjoint, duConjoint } = demande;
  const pension = parRegime.find(({ regime, montant }) => regime === CAFAT && montant > 0);
  const effet = pension?.date_effet ?? dateDEffet(carriere);
  const annees = anneesDeCafat(moteur, carriere);
  if (pension === undefined || effet < regle.pension_prise_depuis
      || annees < regle.annees_d_activite || payeeEnUneFois(regle, pension, effet)
      || !admisAuComplement(moteur, regle, carriere, effet, jour)) {
    return AUCUN;
  }
  const ligne = ligneDatee(regle.minimum_par_mois, jour);
  const [prix, fiabilite] = auxPrix(moteur, regle, ligne, annee);
  const ressources = ligneDatee(regle.ressources_par_an, jour);
  const plafond = prix * (PAR_AN / MOIS_PAR_AN)
    * (conjoint === null ? ressources.seule : ressources.menage);
  if (total + duConjoint > plafond) {
    return AUCUN;
  }
  const seule = regle.deduit === "pension_de_la_caisse";
  const complementaires = parRegime.filter(
    ({ regime }) => !DE_BASE.has(moteur.catalogue.obtenir(regime).etage))
    .reduce((somme, { montant }) => somme + montant, 0.0);
  const deduites = seule ? pension.montant : total - complementaires;
  const minimum = ligne.par_duree !== undefined ? duPalier(ligne.par_duree, annees)
    : ligne.base + (annees - regle.annees_d_activite) * ligne.par_annee;
  const francs = Math.min(
    regle.arrondi * Math.floor((prix * minimum - deduites / PAR_AN) / regle.arrondi + 0.5),
    ligne.plafond === undefined ? Infinity : prix * ligne.plafond - total / PAR_AN);
  return {
    montant: Math.max(0.0, francs) * PAR_AN, plafond, fiabilite,
    detail: `${enFrancs(prix * minimum)} F CFP par mois pour ${annees} années d'activité, moins `
      + (seule ? "la pension de la CAFAT" : "les pensions de base"),
  };
}

/**
 * Le revenu minimum que la Polynésie française garantit aux retraités de sa caisse : ce qui manque
 * aux ressources du ménage ; une part en sus pour le conjoint à charge, une retenue sur chacune des
 * deux allocations de deux allocataires.
 */
function revenuMinimumDePolynesie(moteur, regle, demande) {
  const { jour, annee, total, parRegime, conjoint, duConjoint } = demande;
  if (!parRegime.some(({ regime, montant }) => montant > 0
      && COLLECTIVITES.PF.regimes.includes(regime))) {
    return AUCUN;
  }
  const ligne = ligneDatee(regle.minimum_par_mois, jour);
  const [prix, fiabilite] = auxPrix(moteur, regle, ligne, annee);
  const seul = prix * ligne.montant;
  const { age, part } = regle.conjoint_a_charge;
  const deux = conjoint !== null && aEuLAge(regle.ages, jour, ageDuConjoint(conjoint));
  const aCharge = !deux && conjoint !== null && duConjoint <= 0
    && ageDuConjoint(conjoint)(moisDe(jour)) >= age;
  const garanti = deux ? 2 * seul * (1 - regle.retenue_de_deux_allocataires)
    : seul * (aCharge ? 1 + part : 1);
  const manque = Math.max(0.0, garanti * PAR_AN - total - duConjoint);
  return {
    montant: deux ? manque / 2 : manque, plafond: garanti * PAR_AN, fiabilite,
    detail: `allocation différentielle jusqu'à ${enFrancs(garanti)} F CFP par mois`
      + (deux ? ", pour deux allocataires, servie par moitié" : "")
      + (aCharge ? ", conjoint à charge compris" : ""),
  };
}

/**
 * L'allocation de la métropole à d'autres montants, ceux de Mayotte et de
 * Saint-Pierre-et-Miquelon : entre deux textes, ils la suivent ; quand la règle la rejoint à une
 * date, leur part de ses montants y va en ligne droite. Quand elle a deux étages, le premier porte
 * la pension à son montant, le second la somme au plafond.
 */
function selonLeBareme(moteur, regle, demande) {
  const { jour, annee, total, conjoint, duConjoint } = demande;
  const ligne = ligneDatee(regle.bareme_par_an, jour);
  const [seuleAlors, menageAlors] = enMetropole(moteur, Number(ligne.depuis.slice(0, 4)));
  const [seule, menage, deLaMetropole] = enMetropole(moteur, annee);
  const { de, en } = regle.rejoint_la_metropole ?? { de: annee, en: annee + 1 };
  const chemin = Math.min(1.0, Math.max(0.0, (annee - de) / (en - de)));
  const local = (montant, alors, aujourdhui) => (
    montant / alors + (1 - montant / alors) * chemin) * aujourdhui;
  const plafonds = {
    plafond: local(ligne.seule, seuleAlors, seule),
    plafondCouple: local(ligne.menage, menageAlors, menage),
  };
  const deux = conjoint !== null && aEuLAge(regle.ages ?? [{ depuis: "", age: 65 }], jour,
    ageDuConjoint(conjoint));
  const fiabilite = Math.min(deLaMetropole, regle.fiabilite === undefined
    ? Fiabilite.HAUTE : fiabiliteDepuisTexte(regle.fiabilite));
  if (regle.premier_etage !== undefined) {
    const { montant: alors, plafond_du_menage: surMenage } = regle.premier_etage;
    const avts = (alors / surMenage) * plafonds.plafondCouple;
    const [montant, plafond] = avantLAspa({
      avts, supplementaire: plafonds.plafond - avts,
      supplementaireMenage: plafonds.plafondCouple - 2 * avts, ...plafonds,
    }, conjoint === null ? PERSONNE_SEULE : deux ? DEUX_ALLOCATAIRES : COUPLE, total, duConjoint);
    return { montant, plafond, fiabilite, detail: regle.premier_etage.detail };
  }
  const plafond = conjoint === null ? plafonds.plafond : plafonds.plafondCouple;
  const maximum = deux ? local(ligne.maximum_menage ?? ligne.menage, menageAlors, menage)
    : local(ligne.maximum ?? ligne.seule, seuleAlors, seule);
  const manque = Math.max(0.0, Math.min(maximum, plafond - total - duConjoint));
  return { montant: deux ? manque / 2 : manque, plafond, fiabilite, detail: null };
}

/**
 * Les montants de la métropole une année, `[seule, ménage, fiabilité]` : l'allocation de
 * solidarité aux personnes âgées, et jusqu'en 2006 le plafond du minimum à deux étages.
 */
function enMetropole(moteur, annee) {
  const etages = moteur.minimumVieillesse.deuxEtages(annee);
  if (etages !== null) {
    return [etages.plafond, etages.plafondCouple, etages.fiabilite];
  }
  const [seule, fiabilite] = moteur.minimumVieillesse.plafond(annee);
  return [seule, moteur.minimumVieillesse.plafondCouple(annee)[0], fiabilite];
}
