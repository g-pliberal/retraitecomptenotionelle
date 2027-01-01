/**
 * Le dernier salaire des régimes spéciaux, le jour où la pension commence (fiche
 * `dernier_salaire_regimes_speciaux`).
 *
 * La pension qui suit les services se calcule sur ce que l'agent touchait, sans rien y ajouter. Celle qui attend se
 * calcule sur un salaire que les hausses des pensions ont mené jusqu'à elle ; à l'Opéra et à la Comédie-Française,
 * chacun des six derniers l'est toujours ; celle du marin, sur le salaire forfaitaire de sa catégorie, à la grille en
 * vigueur ce jour-là. La pension servie, elle, ne prend la hausse du jour où elle commence qu'avant 2009 et le
 * 1er juillet 2022.
 */

import { DateMois } from "../calendrier.js";
import { finDeLaLigne, finDeLaTranche, salaireMoyenAnnuel } from "../carriere.js";
import { moisDe } from "../chronologie.js";
import { dateIso, generaleDuRegime } from "../revalorisation.js";
import * as coordonner from "./coordonner.js";
import { INVALIDITE, emploiEtConges } from "./regimes_speciaux.js";

export const FICHE_DU_DERNIER_SALAIRE = "dernier_salaire_regimes_speciaux";

const premierDe = ({ annee, mois }) => dateIso(annee, mois, 1);

/** Les paramètres de la version qui vaut pour une pension commencée le mois `effet` (`DateMois`). */
const regleDe = (moteur, effet) => (
  moteur.fichesDatees.regle(FICHE_DU_DERNIER_SALAIRE, premierDe(effet)));

/** La pension servie prend-elle la hausse du jour où elle commence ? */
export const prendLaHausseDuJour = (moteur, effet) => regleDe(moteur, effet).hausse_du_jour;

/** L'année de la grille des marins qui sert à une pension commencée le mois `effet`. */
const anneeDeLaGrille = (moteur, effet) => (
  effet.mois >= regleDe(moteur, effet).grille_des_marins.des_le_mois ? effet.annee : effet.annee - 1);

/**
 * Le jour après lequel les hausses des pensions s'ajoutent à celle qui commence le mois `effet`, et si celle de ce
 * jour s'y ajoute aussi : `[jour, compris]`. La grille des marins contient déjà les hausses venues jusqu'à son jour.
 */
export function departDeLaPension(moteur, periode, effet) {
  const [jour, compris] = [premierDe(effet), prendLaHausseDuJour(moteur, effet)];
  if (!periode.assiette_grille) {
    return [jour, compris];
  }
  const grille = `${anneeDeLaGrille(moteur, effet)}-${regleDe(moteur, effet).grille_des_marins.hausses_jusqu_au}`;
  return grille >= jour ? [grille, false] : [jour, compris];
}

/**
 * La pension de `carriere`, qui commence le mois `effet`, attend-elle ? L'agent a quitté ses services, dont voici le
 * `lendemain`, avant elle, ou avant de mourir ; mort en service, il n'attendait rien.
 */
export const attend = (moteur, code, carriere, lendemain, effet) => lendemain.rang < effet.rang
  || (carriere.au_deces && !coordonner.mortEnService(moteur, code, carriere));

/**
 * Ce que les pensions du régime `code` ont gagné du `lendemain` des services au mois `effet` : la hausse de ce jour
 * comprise, sauf quand la pension servie la prend elle-même. Celle du mort avant sa pension ne l'est jamais.
 */
export function pendantLAttente(moteur, code, carriere, lendemain, effet) {
  const au = carriere.au_deces || !prendLaHausseDuJour(moteur, effet) ? effet : effet.plusMois(-1);
  return generaleDuRegime(moteur, code, premierDe(lendemain), premierDe(au), true, 0)[0];
}

/**
 * Ce par quoi se multiplie le salaire forfaitaire du marin, celui de sa dernière année, pour être celui de sa
 * catégorie le mois `effet`. La dernière grille publiée suit ensuite les pensions (code des transports, L. 5553-5),
 * quand le salaire d'une année à venir la prolonge par les salaires.
 */
function duForfait(moteur, code, grille, ligne, effet) {
  const salaires = (annee) => salaireMoyenAnnuel(moteur.macro, annee);
  const [, categorie] = moteur.grilles.forfait(grille, ligne.annee, ligne.revenuAnnualise, salaires);
  const forfait = (annee) => moteur.grilles.deLaCategorie(grille, annee, categorie, salaires);
  const [annee, derniere] = [anneeDeLaGrille(moteur, effet), moteur.grilles.derniereAnnee(grille)];
  return forfait(Math.min(annee, derniere)) / forfait(ligne.annee)
    * generaleDuRegime(moteur, code, dateIso(derniere, 4, 1), dateIso(annee, 4, 1), false, 0)[0];
}

/**
 * Le lendemain des services de l'agent, payés par ces `lignes`, au bout du congé qui les finit : malade ou en congé
 * parental, il garde son poste. L'invalidité, elle, met fin à son activité.
 */
function lendemainDesServices(moteur, code, carriere, lignes) {
  const conges = emploiEtConges(moteur, code, carriere, () => false).services
    .filter(({ motif }) => motif && motif !== INVALIDITE);
  return DateMois.depuisRang(Math.max(...lignes.map((ligne) => finDeLaLigne(ligne) + 1),
    ...conges.map((conge) => finDeLaTranche(conge).rang)));
}

/**
 * La moyenne des six derniers mois avant la `sortie` de l'agent, chacun au salaire de son année (`salaireDe`,
 * `undefined` à celles que l'agent n'a pas faites) et mené de son échéance, au bout du mois, à la pension qui commence
 * le mois `effet`. `null` quand il n'en a fait aucun.
 */
function desSixDerniersMois(moteur, code, carriere, salaireDe, sortie, effet) {
  const payes = [1, 2, 3, 4, 5, 6].map((recul) => sortie.plusMois(-recul))
    .filter(({ annee }) => salaireDe(annee) !== undefined);
  const menes = payes.map((mois) => salaireDe(mois.annee)
    * pendantLAttente(moteur, code, carriere, mois.plusMois(1), effet));
  return menes.length === 0 ? null : menes.reduce((somme, salaire) => somme + salaire) / menes.length;
}

/**
 * Le dernier salaire de l'agent, celui de ces `lignes` d'une même année, pour la pension de `carriere` qui commence
 * le mois `effet` ; `null` quand elle attend dans un régime dont la fiche ne dit rien. `salaireDe` dit le salaire à
 * temps plein de chaque année. En congé, l'agent a celui de son poste, qui suit les autres.
 */
export function pourLaPension(moteur, code, carriere, periode, lignes, salaireDe, effet) {
  const quand = carriere.au_deces ? moisDe(carriere.deces) : effet;
  const payee = lignes[0].annee;
  if (periode.assiette_grille) {
    return salaireDe(payee) * duForfait(moteur, code, periode.assiette_grille, lignes[0], quand);
  }
  const lendemain = lendemainDesServices(moteur, code, carriere, lignes);
  const sortie = lendemain.rang < quand.rang ? lendemain : quand;
  const duPoste = (annee) => (annee <= payee ? salaireDe(annee) : salaireDe(payee)
    * salaireMoyenAnnuel(moteur.macro, annee) / salaireMoyenAnnuel(moteur.macro, payee));
  const attendue = attend(moteur, code, carriere, lendemain, quand);
  // Mort en service, il a le salaire du jour de sa mort ; sinon, celui de son dernier mois.
  const derniere = carriere.au_deces && !attendue ? quand : sortie.plusMois(-1);
  const salaire = duPoste(Math.max(payee, derniere.annee));
  if (regleDe(moteur, quand).chaque_salaire.includes(code)) {
    return desSixDerniersMois(moteur, code, carriere, duPoste, sortie, quand) ?? salaire;
  }
  if (!attendue) {
    return salaire;
  }
  return moteur.catalogue.obtenir(code).famille === "special"
    ? salaire * pendantLAttente(moteur, code, carriere, lendemain, quand) : null;
}
