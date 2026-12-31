/**
 * Le salaire minimal des pensions des industries électriques et gazières (annexe 3 au statut national,
 * article 19, I et IV ; fiche `assiette_minimale_ieg`) : la pension se calcule sur un salaire au moins égal
 * à celui d'un coefficient du statut, à l'ancienneté de l'agent, 268,3 jusqu'en 2007 et 271,5 depuis 2016.
 *
 * L'étape « liquider » le mesure (`mesurer`), l'étape « compléter » y porte la pension (`relever`) : la
 * cascade des avantages non contributifs sait ainsi ce qu'il ajoute. La pension en cours suit chaque
 * relèvement du coefficient, comme une revalorisation (`depuis`) ; la réversion l'a depuis 2017 même quand
 * l'agent n'y avait pas droit (`aLaReversion`).
 */

import { DateMois } from "../calendrier.js";
import { anneeDe, moisDe } from "../chronologie.js";
import { formatFixe, formatG } from "../format.js";
import { dateIso, generaleDuRegime, menerAuMois } from "../revalorisation.js";
import { fiabiliteDepuisTexte } from "../serie.js";
import { SANS_DATE_D_EFFET, dateDEffet } from "./commun.js";
import * as coordonner from "./coordonner.js";
import * as ieg from "./ieg.js";
import { INVALIDITE, rangDeLaDuree } from "./regimes_speciaux.js";

export const FICHE_DU_SALAIRE_MINIMAL = "assiette_minimale_ieg";
const REGIME = "ieg";

/** De ces lignes `[depuis, valeur]`, la dernière qui vaut le jour `jour` ; `undefined` avant la première. */
const auJour = (lignes, jour) => lignes.findLast(([depuis]) => depuis === null || depuis <= jour);

/**
 * L'ancienneté de l'agent : le coefficient de l'échelon qu'il tient à la fin de ses `services`, au mois de rang
 * `fin`, « depuis six mois au moins » (article 18), sauf l'invalide et l'agent mort en service.
 */
function ancienneteDe(regle, services, fin, detention) {
  const { annee } = DateMois.depuisRang(fin);
  const { de, a, echelons: derniers } = regle.echelons_de_2008;
  const echelons = annee < de ? regle.echelons : [...regle.echelons,
    ...derniers.map(([annees, coefficient]) => [annees + Math.max(0, a - annee), coefficient])];
  return echelons.findLast(([annees]) => annees === 0
    || rangDeLaDuree(services, annees) <= fin - detention)[1];
}

/**
 * Quand la pension « n'est pas concomitante à la cessation définitive de l'activité », le salaire de l'agent est
 * revalorisé de l'une à l'autre comme les pensions (articles 18 et 20), dès le `lendemain`, un rang de mois, de
 * ses services. La hausse du jour du départ n'y est pas : la pension servie la prend elle-même
 * (`departDesRevalorisations`), sauf au décès, d'où la réversion la lit.
 */
function revalorisation(moteur, carriere, lendemain) {
  const [du, au] = [DateMois.depuisRang(lendemain),
    carriere.dateLiquidation.plusMois(carriere.au_deces ? 0 : -1)];
  return generaleDuRegime(moteur, REGIME, dateIso(du.annee, du.mois, 1), dateIso(au.annee, au.mois, 1),
    true, 0)[0];
}

/** L'agent a-t-il droit au salaire minimal pour sa propre pension ? `assurance`, `requis`, … : voir `mesurer`. */
function yADroit(moteur, periode, carriere, regle, { services, invalide },
  { assurance, requis, age, ageSansDecote, sansDecote }) {
  if (invalide !== null) {
    return true;
  }
  const auxServices = rangDeLaDuree(services, regle.annees_de_services) !== Infinity;
  if (!regle.taux_plein) {
    return auxServices;
  }
  return sansDecote || carriere.au_deces || assurance >= requis - 1e-9
    || (ageSansDecote !== null && age + 1e-9 >= ageSansDecote)
    || ieg.parentDUnEnfantInvalide(moteur, periode, carriere)
    || (auxServices && ieg.avaitSonAge(moteur, periode, carriere, regle.droit_ancien));
}

/**
 * La carrière dont se lit la pension : celle de l'agent mort avant son départ s'arrête à ses mois entiers
 * d'avant son décès, et sa pension est celle qu'il « aurait » eue ce jour-là (article 22).
 */
function jusquAuDeces(carriere) {
  if (!carriere.au_deces) {
    return carriere;
  }
  const mois = moisDe(carriere.deces);
  return carriere.arreteeAuDeces(mois, mois);
}

/**
 * Ce que le salaire minimal fait de la pension liquidée sur ce `salaire`, celui de l'agent ; `null` quand il ne
 * la change pas. `rapport`, ce par quoi il la multiplie à sa date d'effet ; `releves`, ce que chaque relèvement
 * de son coefficient en fait ensuite ; `reversion`, à la place des deux quand l'agent n'y a pas droit, ce par
 * quoi il multiplie la pension que sa réversion lit : `[[jour, rapport], …]`, en multiples de la pension de la
 * date d'effet.
 *
 * `lu` : la durée d'`assurance` de l'agent, celle que le taux plein demande (`requis`), son `age`, celui qui
 * annule sa décote (`ageSansDecote`, ou `null`), et si le calcul ignore la décote (`sansDecote`).
 */
export function mesurer(moteur, periode, liquidee, salaire, lu) {
  const carriere = jusquAuDeces(liquidee);
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const regle = moteur.fichesDatees.regle(FICHE_DU_SALAIRE_MINIMAL, effet);
  const agent = ieg.situationDeLAgent(moteur, carriere);
  const services = agent.services.filter(({ motif }) => motif !== INVALIDITE);
  if (regle === null || salaire <= 0 || services.length === 0) {
    return null;
  }
  const depart = carriere.dateLiquidation;
  const lendemain = Math.max(...services.map(
    ({ annee, debut, mois }) => new DateMois(annee, debut).rang + mois));
  const attendue = lendemain < depart.rang
    || (carriere.au_deces && !coordonner.mortEnService(moteur, REGIME, liquidee));
  const differee = attendue && agent.invalide === null;
  // Le dernier mois payé, celui du décès pour l'agent mort en service.
  const fin = carriere.au_deces && !attendue ? depart.rang : lendemain - 1;
  const { annee, mois } = DateMois.depuisRang(fin);
  const anciennete = ancienneteDe(regle, services, fin,
    agent.invalide !== null || carriere.au_deces ? 0 : regle.detention_en_mois);
  // Le salaire de base du dernier mois ; hors de la série, sa valeur la plus proche, menée par les prix.
  const bases = regle.salaires_de_base;
  const [premiere] = bases;
  const lue = auJour(bases, dateIso(annee, mois, 1)) ?? premiere;
  const base = lue[1] * moteur.macro.coefficientRevalorisationSalaires(
    Math.max(anneeDe(premiere[0]), Math.min(annee, anneeDe(bases.at(-1)[0]))), annee)
    * (attendue ? revalorisation(moteur, carriere, lendemain) : 1);
  const coefficientAu = (jour) => auJour(regle.coefficients,
    differee ? dateIso(annee, mois, 1) : jour)[1];
  const salaireDe = (coefficient, deBase) => regle.mois_de_salaire * deBase * coefficient / 100
    * anciennete * (1 + regle.majoration_residentielle);
  // Les pensions en cours quand le texte de 2008 les vise suivaient jusque-là le salaire de base : leur salaire
  // minimal est celui de ce jour-là, que le salaire de l'agent rejoint par leurs revalorisations.
  const enCours = regle.pensions_en_cours_le;
  const rapportAu = (jour) => {
    if (effet >= enCours || jour < enCours) {
      return salaireDe(coefficientAu(jour), base) / salaire;
    }
    const [mene] = menerAuMois(moteur, [{ regime: REGIME, type_calcul: "annuites", montant: salaire }],
      depart, moisDe(enCours));
    return salaireDe(coefficientAu(jour), auJour(bases, enCours)[1]) / mene;
  };
  const jours = [...(effet < enCours ? [enCours] : []), ...(differee ? [] : regle.coefficients
    .map(([jour]) => jour).filter((jour) => jour !== null && jour > effet && jour > enCours))];
  const suite = jours.map((jour) => [jour, Math.max(1, rapportAu(jour))]);
  if (!yADroit(moteur, periode, carriere, regle, agent, lu)) {
    const reversion = [[effet, Math.max(1, rapportAu(effet))], ...suite];
    return reversion.every(([, rapport]) => rapport === 1) ? null : { rapport: 1, releves: [], reversion };
  }
  // Avant la première valeur connue du salaire de base, le minimum du jour du départ n'est pas connu non plus.
  const rapport = effet < premiere[0] ? 1 : Math.max(1, rapportAu(effet));
  const releves = suite.map(([jour, leSien]) => [jour, leSien / rapport])
    .filter(([, releve]) => releve > 1 + 1e-9);
  return rapport === 1 && releves.length === 0 ? null : {
    rapport, releves, reversion: [], fiabilite: fiabiliteDepuisTexte(regle.fiabilite),
    detail: `sur un salaire de ${formatFixe(salaire * rapport, 2, true)} € par an au lieu de `
      + `${formatFixe(salaire, 2, true)} € : coefficient ${formatG(coefficientAu(effet))}, ancienneté de `
      + `${formatG((anciennete - 1) * 100, 3)}%, majoration résidentielle de `
      + `${formatG(regle.majoration_residentielle * 100, 3)}%`,
  };
}

/** Ce que le salaire minimal ajoute à la pension de la branche, que la cascade dit à part. */
const avantageDe = (montant, detail) => ({
  code: "assiette_minimale_ieg",
  libelle: "Salaire minimal des industries électriques et gazières",
  montant, par_regime: [[REGIME, montant]], detail,
});

/**
 * Les pensions `liquidees`, celle de la branche calculée sur le salaire minimal, comme ce qui se lit du sien —
 * les plafonds de sa majoration pour enfants et de sa surcote —, et l'avantage qui le dit, ou `null`.
 */
export function relever(liquidees) {
  const { salaireMinimal } = liquidees;
  if (salaireMinimal === null) {
    return { liquidees, avantage: null };
  }
  const { indice, rapport, releves, reversion, fiabilite, detail } = salaireMinimal;
  const pension = liquidees.regimes[indice];
  const gain = pension.montant * (rapport - 1);
  const relevee = {
    ...pension,
    ...(releves.length > 0 ? { releves_du_salaire_minimal: releves } : {}),
    ...(reversion.length > 0 ? { salaire_minimal_de_la_reversion: reversion } : {}),
    ...(gain > 0 ? {
      montant: pension.montant + gain,
      surcote: (pension.surcote ?? 0.0) * rapport,
      hors_ecretement: (pension.hors_ecretement ?? 0.0) * rapport,
      detail: `${pension.detail} = ${formatFixe(pension.montant, 2, true)} €, relevée au salaire minimal de `
        + `la branche par + ${formatFixe(gain, 2, true)} €`,
      fiabilite: Math.min(pension.fiabilite, fiabilite),
    } : {}),
  };
  const auSalaire = (entrees, ...champs) => entrees.map((entree) => (entree.indice !== indice ? entree
    : { ...entree, ...Object.fromEntries(champs.map((champ) => [champ, entree[champ] * rapport])) }));
  return {
    liquidees: {
      ...liquidees,
      regimes: liquidees.regimes.map((p, rang) => (rang === indice ? relevee : p)),
      plafonds: auSalaire(liquidees.plafonds, "traitement", "surcote"),
      surcotes: auSalaire(liquidees.surcotes, "maximum"),
    },
    avantage: gain <= 0 ? null : avantageDe(gain, detail),
  };
}

/** Le dernier de ces rapports `[[jour, rapport], …]` au jour `jour` ; 1 avant le premier. */
const rapportDu = (rapports, jour) => auJour(rapports ?? [], jour)?.[1] ?? 1.0;

/** Ce que les relèvements du salaire minimal ajoutent à cette pension entre `depuis` et `jusqua` : un facteur. */
export const depuis = (pension, depuisLe, jusqua) => rapportDu(pension.releves_du_salaire_minimal, jusqua)
  / rapportDu(pension.releves_du_salaire_minimal, depuisLe);

/** Le même facteur, depuis ce `jour`, à chacun des relèvements qui le suivent : `[[quand, facteur], …]`. */
export const apres = (pension, jour) => (pension.releves_du_salaire_minimal ?? [])
  .filter(([quand]) => quand > jour).map(([quand]) => [quand, depuis(pension, jour, quand)]);

/**
 * Un départ que le départ déclaré suit : ce que les relèvements du salaire minimal ont fait de sa pension entre
 * son `effet` et le `jour` déclaré y est un avantage, et non ce que les cotisations ont payé, ni les trimestres
 * pour enfants, que la cascade compte dans la pension sans dire leur régime. Aux euros de son effet, comme
 * tout ce départ.
 */
export function jusquAuDepartDeclare(servi, effet, jour) {
  const pension = servi.regimes.find((p) => p.releves_du_salaire_minimal);
  const releve = pension === undefined ? 1.0 : depuis(pension, effet, jour);
  if (releve === 1.0) {
    return servi;
  }
  const deja = servi.avantages.find(({ code }) => code === FICHE_DU_SALAIRE_MINIMAL);
  const gain = deja?.montant ?? 0.0;
  const ajoute = (pension.montant - gain) * (1 - 1 / releve);
  const [[premier]] = pension.releves_du_salaire_minimal;
  const sansRegime = ({ par_regime: parts }) => !(parts?.length > 0);
  const reste = 1 - ajoute / servi.avantages.filter(sansRegime)
    .reduce((somme, { montant }) => somme + montant, servi.totalContributif);
  return {
    ...servi, totalContributif: servi.totalContributif * reste,
    avantages: [avantageDe(gain + ajoute, [...(deja ? [deja.detail] : []),
      `relevé, pour la pension déjà servie, depuis le 1er ${moisDe(premier)}`].join(" ; ")),
    ...servi.avantages.filter((avantage) => avantage !== deja).map((avantage) => (
      sansRegime(avantage) ? { ...avantage, montant: avantage.montant * reste } : avantage))],
  };
}

/**
 * Ce par quoi la réversion qui prend `effet` ce jour-là multiplie cette pension, quand l'agent n'avait pas droit
 * au salaire minimal : le IV de l'article 19 ne pose ses conditions qu'aux « pensions de vieillesse de droit
 * direct », depuis 2017.
 */
export const aLaReversion = (moteur, pension, effet) => (
  moteur.fichesDatees.regle(FICHE_DU_SALAIRE_MINIMAL, effet)?.taux_plein
    ? rapportDu(pension.salaire_minimal_de_la_reversion, effet) : 1.0);
