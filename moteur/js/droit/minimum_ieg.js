/**
 * Le minimum de pension des industries électriques et gazières (annexe 3 au statut national, article
 * 19, II ; fiche `minimum_pension_ieg`) : 800, 900 ou 1 000 euros par mois au 1er juillet 2008 pour
 * quinze, trente ou trente-cinq ans de services, revalorisés comme les pensions du régime.
 *
 * Il se paie « sous réserve que les ressources des bénéficiaires, appréciées sur l'année civile
 * précédente, non compris [ce minimum], ne dépassent pas » un plafond, et se revoit donc chaque année.
 * L'étape « compléter » le sert à la date d'effet (`porter`), et les plafonds qui comptent toutes les
 * pensions les comptent « portées le cas échéant au minimum de pension » (L. 173-2) ; chaque
 * échéance le revoit (`revision`) ; la réversion a le sien (`reversion.js`), et ne se calcule jamais
 * sur la pension que ce minimum a portée.
 */

import { DateMois, MOIS_PAR_AN } from "../calendrier.js";
import { formatFixe } from "../format.js";
import { dateIso, generaleDuRegime, menerAuMois } from "../revalorisation.js";
import { fiabiliteDepuisTexte } from "../serie.js";
import { majorationDuRegime } from "./commun.js";
import { pensionsEtrangeresServies } from "./etranger.js";
import { conjointAuFoyer } from "./foyer.js";
import { servicesDeLAgent } from "./ieg.js";
import { rangDeLaDuree } from "./regimes_speciaux.js";

export const REGIME = "ieg";
export const FICHE_DU_MINIMUM_IEG = "minimum_pension_ieg";

/** Les paramètres de la version qui vaut pour une pension versée le jour `jour` (AAAA-MM-JJ). */
export const regleDuMinimum = (moteur, jour) => (
  moteur.fichesDatees.versionAuxDates(FICHE_DU_MINIMUM_IEG, { "pension.echeance": jour })?.parametres
    ?? { existe: false });

/**
 * Les jours (AAAA-MM-JJ) où chaque rédaction qui sert le minimum entre en vigueur, le premier étant celui où
 * une pension en cours le reçoit ; aucun sans sa fiche.
 */
export const debutsDuMinimum = (moteur) => (
  moteur.fichesDatees.fiches()[FICHE_DU_MINIMUM_IEG]?.versions ?? [])
  .filter(({ parametres }) => parametres.existe).map(({ bornes }) => bornes["pension.echeance"][0]);

/** La plus longue des durées de services que le minimum demande et que l'agent a faite ; 0 sans aucune. */
export function anneesDuMinimum(moteur, carriere) {
  const services = servicesDeLAgent(moteur, carriere);
  // Les durées sont celles du texte en vigueur : elles n'ont pas changé depuis 2008.
  const { montants_mensuels: montants = [] } = regleDuMinimum(moteur, "9999-12-31");
  return Math.max(0, ...montants.map(([annees]) => annees)
    .filter((annees) => rangDeLaDuree(services, annees) !== Infinity));
}

/** Le minimum ANNUEL en vigueur le jour `jour` pour ces années de services ; 0 sans lui. */
export function minimumAnnuel(moteur, annees, jour) {
  const regle = regleDuMinimum(moteur, jour);
  const [, montant] = (regle.montants_mensuels ?? []).findLast(([duree]) => duree <= annees)
    ?? [0, 0];
  // « A compter du 1er janvier 2009 » (article 20) ; en 2020, la tranche la plus basse, que la caisse a
  // servie aux trois montants.
  return !montant ? 0 : montant * MOIS_PAR_AN
    * generaleDuRegime(moteur, REGIME, regle.revalorises_depuis, jour, true, 0)[0];
}

/** Le plafond ANNUEL des ressources que `regle` dit pour un versement de l'année `annee`, seul ou en couple. */
export function plafondDesRessources(moteur, regle, annee, enCouple) {
  const smic = regle.plafond_au_smic === "juillet_des_ressources"
    ? moteur.macro.smicHoraireAu1erJuillet(annee - 1) : moteur.macro.smic_horaire.valeur(annee);
  return regle.plafond_smic_heures * smic * (enCouple ? regle.plafond_du_couple : 1);
}

/** Le revenu d'activité de l'année civile `annee`, avant comme après le départ. */
const revenusDActivite = (carriere, annee) => [
  ...carriere.lignes.filter((ligne) => ligne.remuneree), ...(carriere.lignes_apres_depart ?? []),
].reduce((somme, ligne) => somme + (ligne.annee === annee ? ligne.revenu : 0.0), 0.0);

/**
 * Ce que cette pension valait à sa date d'effet sur ce qu'elle vaut au départ déclaré, le minimum que l'une
 * et l'autre servent à part : ses revalorisations d'entre les deux.
 */
export function surLeDepart(pension) {
  const auDepart = pension.montant - (pension.minimum_ieg ?? 0.0);
  return pension.date_effet && auDepart
    ? (pension.montant_a_l_effet - (pension.minimum_a_l_effet ?? 0.0)) / auDepart : 1.0;
}

/**
 * Le montant que ses coefficients mènent depuis la date d'effet d'une pension datée : celui de cette
 * date, où le minimum du départ déclaré prend la place de celui qu'elle servait.
 */
export const depuisSonEffet = (pension) => (pension.minimum_ieg || pension.minimum_a_l_effet
  ? pension.montant * surLeDepart(pension) : pension.montant_a_l_effet);

/**
 * Des pensions que l'assuré reçoit, comme ce module les lit : `{ pensions, avantages, depart }`, les
 * pensions d'un départ, leurs avantages, et la date d'effet (`DateMois`) de celles qui ne disent pas la
 * leur. Un résultat du scénario les réunit toutes ; la liquidation d'un départ ne porte que les siennes.
 */
export const desLiquidations = (liquidations) => liquidations.map(({ regimes, avantages, carriere }) => ({
  pensions: regimes, avantages, depart: carriere.dateLiquidation }));

/**
 * Celles d'une retraite progressive (`[demande, pension provisoire]`, ou `null`) : la `fraction` servie des
 * pensions provisoires, jusqu'à `fin`, le départ déclaré, qui arrête l'activité (L. 161-22-1-8).
 */
export const deLaProgressive = (progressive, fin) => (progressive === null ? []
  : desLiquidations([progressive[1]]).map((recue) => ({
    ...recue, fraction: progressive[0].fraction, fin })));

/** Celles d'un résultat du scénario, retraite progressive comprise. */
export const duResultat = (carriere, { pensions_par_regime: pensions, avantages_appliques: avantages,
  retraite_progressive: progressive }) => [
  { pensions, avantages, depart: carriere.dateLiquidation }, ...(progressive?.recues() ?? [])];

/** La date d'effet de cette pension, `depart` quand elle ne dit pas la sienne. */
const effetDe = (pension, depart) => (pension.date_effet ? new DateMois(
  Number(pension.date_effet.slice(0, 4)), Number(pension.date_effet.slice(5, 7))) : depart);

/**
 * Ce que cette pension et sa majoration pour enfants valent par an au premier jour du mois `quand`, le
 * minimum à part ; zéro avant sa date d'effet.
 */
function valeurAu(moteur, pension, { avantages, depart }, quand) {
  const debut = effetDe(pension, depart);
  if (debut.rang > quand.rang) {
    return 0.0;
  }
  const montant = (pension.montant - (pension.minimum_ieg ?? 0.0)
    + majorationDuRegime(avantages, pension.regime)) * surLeDepart(pension);
  return menerAuMois(moteur, [{ ...pension, montant }], debut, quand)[0];
}

/**
 * Ce que l'assuré reçoit par an, ce mois-là, des pensions `recues` : chacune depuis sa date d'effet, et la
 * fraction d'une pension provisoire jusqu'à sa fin, ou à la pension complète que son régime sert avant.
 */
function pensionsAu(moteur, recues, quand) {
  const completes = new Set(recues.filter(({ fraction }) => fraction === undefined)
    .flatMap(({ pensions, depart }) => pensions.filter((p) => effetDe(p, depart).rang <= quand.rang)
      .map(({ regime }) => regime)));
  let total = 0.0;
  for (const depart of recues) {
    const provisoire = depart.fraction !== undefined;
    for (const pension of provisoire && depart.fin.rang <= quand.rang ? [] : depart.pensions) {
      if (!provisoire || !completes.has(pension.regime)) {
        total += (depart.fraction ?? 1.0) * valeurAu(moteur, pension, depart, quand);
      }
    }
  }
  return total;
}

/**
 * Les ressources de l'année civile `annee` que le plafond compte, minimum non compris : les revenus
 * d'activité, les pensions `recues` mois par mois, et les ressources que le conjoint déclare. Voir les
 * approximations de la fiche.
 */
function ressources(moteur, carriere, recues, annee, conjoint) {
  let pensions = 0.0;
  for (let mois = 1; mois <= MOIS_PAR_AN; mois += 1) {
    const quand = new DateMois(annee, mois);
    pensions += pensionsEtrangeresServies(moteur.macro, carriere, quand)
      + pensionsAu(moteur, recues, quand);
  }
  return revenusDActivite(carriere, annee) + pensions / MOIS_PAR_AN
    + Number(conjoint?.ressources ?? 0.0);
}

/**
 * Ce qui manque par an, le jour `jour`, à `servie` — la pension de la branche et sa majoration pour
 * enfants — pour atteindre le minimum de `annees` de services ; 0 quand rien ne manque, ou quand les
 * ressources de l'année d'avant passent le plafond.
 */
function complement(moteur, carriere, recues, annees, jour, servie) {
  const manque = minimumAnnuel(moteur, annees, jour) - servie;
  if (manque <= 0) {
    return 0.0;
  }
  const conjoint = conjointAuFoyer(carriere, jour);
  const annee = Number(jour.slice(0, 4));
  return ressources(moteur, carriere, recues, annee - 1, conjoint)
    <= plafondDesRessources(moteur, regleDuMinimum(moteur, jour), annee, conjoint !== null)
    ? manque : 0.0;
}

/**
 * `pension`, celle de la branche, portée au minimum le jour `jour`, et l'avantage qui le dit, `null` quand
 * rien ne l'y porte ; `nue`, la même sans lui ; `recues`, les pensions que l'assuré recevait déjà. Le
 * minimum entre dans son montant, et à part dans `minimum_ieg`, que la réversion et l'échéance en retirent ;
 * `annees_du_minimum` garde ses années de services pour les échéances.
 */
function porterAu(moteur, carriere, pension, avantages, recues, jour) {
  const annees = pension.annees_du_minimum ?? anneesDuMinimum(moteur, carriere);
  const nue = annees ? { ...pension, annees_du_minimum: annees } : pension;
  const manque = !annees ? 0.0 : complement(moteur, carriere, recues, annees, jour,
    pension.montant + majorationDuRegime(avantages, REGIME));
  if (manque <= 0) {
    return { pension: nue, nue, avantage: null };
  }
  return {
    nue,
    pension: {
      ...nue, montant: pension.montant + manque, minimum_ieg: manque,
      // La pension portée au minimum ne garde plus rien de sa surcote.
      hors_ecretement: 0.0,
      detail: `${pension.detail} = ${formatFixe(pension.montant, 2, true)} €, porté au minimum de `
        + `pension par + ${formatFixe(manque, 2, true)} €`,
      fiabilite: Math.min(pension.fiabilite,
        fiabiliteDepuisTexte(regleDuMinimum(moteur, jour).fiabilite)),
    },
    avantage: {
      code: "minimum_pension_ieg",
      libelle: "Minimum de pension des industries électriques et gazières",
      montant: manque, par_regime: [[REGIME, manque]],
      detail: `${annees} ans de services au moins, ressources de l'année précédente sous le plafond`,
    },
  };
}

/** La pension que l'étape « compléter » porte au minimum, à sa date d'effet : voir `porterAu`. */
export const porter = (moteur, carriere, pension, avantages, recues) => porterAu(moteur, carriere,
  pension, avantages, recues, dateIso(carriere.dateLiquidation.annee, carriere.dateLiquidation.mois, 1));

/**
 * Les pensions et les avantages d'un départ que le départ déclaré suit, sans le minimum que la branche y
 * servait : celui du départ déclaré le remplace (`auDepartDeclare`), et `minimum_a_l_effet` le garde.
 */
export const sansLui = ({ regimes, avantages, complements: { pensionIegNue: nue } }) => ({
  regimes: regimes.map((p) => (nue && p.regime === REGIME
    ? { ...nue, detail: p.detail, minimum_a_l_effet: p.minimum_ieg ?? 0.0 } : p)),
  avantages: avantages.filter(({ code }) => code !== "minimum_pension_ieg"),
});

/**
 * Les `pensions` de plusieurs départs, ramenées au départ déclaré, celle que la branche servait déjà portée
 * au minimum de ce jour-là ; et l'avantage qui le dit, ou `null`. `progressive` : voir `deLaProgressive`.
 */
export function auDepartDeclare(moteur, carriere, pensions, avantages, progressive) {
  const { annee, mois } = carriere.dateLiquidation;
  const jour = dateIso(annee, mois, 1);
  const servie = pensions.find((p) => p.annees_du_minimum && p.date_effet < jour);
  if (servie === undefined) {
    return { pensions, avantage: null };
  }
  const { pension, avantage } = porterAu(moteur, carriere, servie, avantages,
    [{ pensions, avantages, depart: carriere.dateLiquidation },
      ...deLaProgressive(progressive, carriere.dateLiquidation)], jour);
  return { pensions: pensions.map((p) => (p === servie ? pension : p)), avantage };
}

/** Le minimum par an que la pension de la branche reçoit à l'échéance que `faireVivre` a menée. */
export function servi(resultat, { regimes }) {
  const pension = resultat.pensions_par_regime.find((p) => p.annees_du_minimum);
  const regime = pension && regimes.find((r) => r.regime === REGIME);
  return !regime ? 0.0
    : (pension.minimum_ieg ?? 0.0) * surLeDepart(pension) * regime.coefficient - regime.revision;
}

/**
 * Ce que perd ou, négatif, gagne à l'échéance `fin` (AAAA-MM-JJ) la pension de la branche, que son
 * coefficient a menée à `aujourd_hui` : le minimum de ce jour, sur les ressources de l'année d'avant, y
 * prend la place de celui de sa date d'effet. Zéro pour un autre régime, et au centime près : le minimum
 * que la pension suit depuis cette date ne se révise pas. `recues`, les pensions que l'assuré reçoit.
 */
export function revision(moteur, carriere, recues, { regime, coefficient, aujourd_hui: menee }, fin) {
  const depart = regime !== REGIME ? undefined
    : recues.find(({ pensions }) => pensions.some((p) => p.annees_du_minimum));
  if (depart === undefined) {
    return 0.0;
  }
  const pension = depart.pensions.find((p) => p.annees_du_minimum);
  const mener = surLeDepart(pension) * coefficient;
  const mene = (pension.minimum_ieg ?? 0.0) * mener;
  const perdue = mene - complement(moteur, carriere, recues, pension.annees_du_minimum, fin,
    menee - mene + majorationDuRegime(depart.avantages, REGIME, fin) * mener);
  return Math.abs(perdue) < 0.01 ? 0.0 : perdue;
}
