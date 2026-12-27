/**
 * L'ouverture du droit à la SNCF et à la RATP : l'âge de l'emploi, conduite des trains ou tableau B, à
 * qui en a les années de services, ou conduit à cet âge ou depuis ; l'âge « dans tous les autres cas » ;
 * l'année que la RATP retire par enfant ; les parents dispensés de condition d'âge. Et ce qui s'y lit, la
 * durée requise et l'âge de référence de la décote (décrets n° 2008-639 et n° 2008-637).
 */

import { DateMois, MOIS_PAR_AN, enMois, premierMoisDepuis } from "../calendrier.js";
import { SANS_DATE_D_EFFET, dateDEffet } from "./commun.js";
import * as coordonner from "./coordonner.js";
import {
  ENFANT_INVALIDE, INVALIDITE, SERVICE_NATIONAL, droitA, droitsSansAge, emploiEtConges,
  enfantsRetenus, lePlusTot, ligneA, premiereOuverture, presumeAvoirInterrompu, rangDeLaDuree,
  rangDeLaDureeRelevee, reglesAuDroit, relevementDeLaDuree, servicesAilleurs,
} from "./regimes_speciaux.js";

export const FICHE_DES_AGES = "age_ouverture_sncf_ratp";
export const FICHES_DES_PARENTS = {
  sncf: "depart_anticipe_parents_sncf", ratp: "depart_anticipe_parents_ratp",
};
export const FICHE_DE_LA_DUREE = "duree_requise_sncf_ratp";

/** Les années de congé parental que le règlement compte à l'agent, selon la naissance de chaque enfant. */
function anneesDeConge(moteur, regime, carriere) {
  const { conge_parental: regles } = moteur.fichesDatees.version(
    FICHES_DES_PARENTS[regime], dateDEffet(carriere) ?? SANS_DATE_D_EFFET).parametres;
  return carriere.naissancesDesEnfants.reduce((total, [, jour]) => total
    + (jour < regles.nes_avant ? regles.annees_avant : regles.annees), 0);
}

/**
 * Les `services` de l'agent à son emploi, congés de maladie, de maternité et d'accident compris, et les
 * `siens`, avec le congé parental que le règlement lui compte (SNCF, article 7, I et V ; RATP, article
 * 19, I, 1° et 6°, que son II range parmi les services sédentaires) ; à part, son `serviceNational`, qui
 * ne compte qu'aux quinze ans du parent, à la SNCF. Le classement de l'emploi retiré, comme le fait le
 * coût des avantages (`avantages.NEUTRALISATIONS`), l'agent n'a que l'âge des autres.
 */
function situationDeLAgent(moteur, periode, carriere, aInterrompu) {
  const { regime } = periode;
  const { services, emplois, enPoste, duRegime } = emploiEtConges(moteur, regime, carriere,
    (ligne) => coordonner.pensionDuServiceNational(moteur, carriere, ligne)?.code === regime,
    { anneesDeConge: anneesDeConge(moteur, regime, carriere) });
  const depart = premierMoisDepuis(dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  const siens = services.filter(({ motif }) => motif !== INVALIDITE && motif !== SERVICE_NATIONAL);
  const classe = periode.avantages_non_contributifs.includes("categorie_active");
  const deLEmploi = classe ? siens.filter(({ motif }) => (
    !motif || coordonner.CONGES_EN_ACTIVITE.has(motif))) : [];
  return {
    carriere,
    regime,
    depart,
    services: deLEmploi,
    // Un relevé dit les trimestres d'une année, non ses mois : l'agent est à son poste tout l'an.
    enFonctions: classe ? [...emplois.filter(({ motif }) => !motif), ...deLEmploi] : [],
    siens,
    serviceNational: services.filter(({ motif }) => motif === SERVICE_NATIONAL),
    ailleurs: servicesAilleurs(carriere, duRegime),
    aInterrompu,
    deSesEnfants: () => 0,
    reforme: classe && coordonner.misEnReforme(emplois, enPoste, depart),
    // La table écrit cinquante ans et huit mois 50,67.
    agesDe: (table) => {
      const [age, reference] = moteur.agesRegimes.ages(table, carriere.generation)
        .map((lu) => enMois(lu) / MOIS_PAR_AN);
      return { age, reference };
    },
  };
}

/**
 * Le rang du mois où ces services font tant d'`annees`, le temps partiel compté « à raison de la
 * fraction de leur durée » (SNCF, article 7, IV, 2°) et non comme un temps plein (RATP, article 19, I,
 * 1°) ; l'infini s'ils n'y arrivent pas.
 */
function rangDeLaDureeAQuotite(services, annees) {
  let manque = Math.max(1, enMois(annees));
  for (const { annee, debut, mois, quotite = 1 } of services) {
    if (mois * quotite >= manque - 1e-9) {
      return new DateMois(annee, debut).rang + Math.ceil(manque / quotite - 1e-9) - 1;
    }
    manque -= mois * quotite;
  }
  return Infinity;
}

/**
 * Le rang du premier mois, depuis celui de rang `rang`, où l'agent est à l'un de ces postes, ou vient de
 * le quitter ; l'infini s'il n'y revient pas.
 */
const rangAuPoste = (postes, rang) => Math.min(...postes.map(({ annee, debut, mois }) => {
  const { rang: du } = new DateMois(annee, debut);
  return rang - 1 < du + mois ? Math.max(rang, du) : Infinity;
}));

/**
 * Les droits que la RATP ouvre à l'agente par ses enfants : un an de moins pour chacun, sur l'âge et sur
 * les services, ceux-ci dans la limite de la fiche (article 9 de 2008) ; si les conditions ne sont
 * réunies que depuis 2017, tant de mois pour chacun selon l'année où elles le sont, sur l'âge de sa
 * génération et sa durée relevée (article 51-1, V). `horsCalendrier` ignore cette extinction.
 */
function droitsParEnfant({ abaissement, acquis_avant: limite }, enfants, carriere, emploi,
  horsCalendrier) {
  const { nes_avant: avant, services_au_plus: auPlus } = abaissement;
  const droits = [];
  enfants.naissances.filter(({ jour }) => !avant || jour < avant).forEach(({ acquise }, rang) => {
    const moins = (retires, { age, reference, services }) => {
      const servis = Math.max(acquise, emploi.faits(services - Math.min(retires, auPlus)));
      return servis === Infinity ? null : {
        ...droitA(carriere, age - retires, servis, { emploi: true }), reference: reference - retires };
    };
    let droit = moins(rang + 1, abaissement.avant_2011);
    if (droit !== null && limite && !horsCalendrier
        && droit.mois.rang >= premierMoisDepuis(limite).rang) {
      const mois = ligneA(abaissement.mois_par_annee, droit.mois.annee, 0);
      droit = mois === 0 ? null : moins((rang + 1) * mois / MOIS_PAR_AN, emploi);
    }
    droits.push(...(droit === null ? [] : [droit]));
  });
  return droits;
}

/**
 * Le premier droit que cette rédaction ouvre à un âge, avec l'âge de `reference` de sa décote, le plus
 * bas de ceux des droits ouverts au jour de la pension, et s'il tient à son `emploi`. L'emploi veut
 * ses années de services, relevées selon celle où l'agent atteint la durée d'avant 2011 (SNCF, article
 * 37-1, I, 4° ; RATP, article 51-1, IV, 2°) ; à la SNCF, il suffit de conduire à cet âge ou depuis, ou
 * au jour de la pension s'il vient avant. À l'agent mis en réforme, que le modèle ne pensionne pas à sa
 * réforme, il ne demande rien.
 */
function droitAUnAge({ ages, parents }, agent, enfants, horsCalendrier) {
  const { carriere, depart, services, enFonctions, reforme, agesDe } = agent;
  const { relevement_en_mois: relevement, services_du_droit: minimum } = ages;
  const { emploi, autres } = ages.regimes[agent.regime];
  const deLEmploi = agesDe(emploi.ages);
  const faits = (annees) => (
    emploi.a_quotite ? rangDeLaDureeAQuotite : rangDeLaDuree)(services, annees);
  const droits = [];
  const servis = reforme ? 0 : rangDeLaDureeRelevee(emploi.services, relevement, faits);
  if (servis !== Infinity) {
    droits.push(droitA(carriere, deLEmploi.age, servis, {
      emploi: true, reference: deLEmploi.reference }));
  }
  if (emploi.en_fonctions) {
    const requis = Math.max(
      carriere.moisDeLAnniversaire(deLEmploi.age).rang, rangDeLaDuree(services, minimum));
    const auPoste = rangAuPoste(enFonctions, Math.min(depart.rang, requis));
    if (auPoste <= depart.rang) {
      droits.push(droitA(carriere, deLEmploi.age, auPoste > requis ? auPoste : 0, {
        emploi: true, reference: deLEmploi.reference }));
    }
  }
  if (enfants !== null && parents.abaissement) {
    const releves = relevementDeLaDuree(emploi.services, relevement, faits) / MOIS_PAR_AN;
    droits.push(...droitsParEnfant(parents, enfants, carriere,
      { ...deLEmploi, faits, services: emploi.services + releves }, horsCalendrier));
  }
  const desAutres = agesDe(autres.ages);
  droits.push(droitA(carriere, desAutres.age, 0, {
    emploi: false, reference: desAutres.reference }));
  const premier = lePlusTot(droits);
  const auDepart = droits.filter(({ age }) => enMois(age) <= enMois(carriere.ageAu(depart)));
  return { ...premier, reference: Math.min(
    ...(auDepart.length > 0 ? auDepart : [premier]).map(({ reference }) => reference)) };
}

/**
 * L'ouverture du droit de l'agent, `null` à un autre régime : son `age`, son `mois`, et la `lecture`,
 * le droit dont se lisent la durée requise et la décote (`regimes_speciaux.premiereOuverture`).
 */
export function ouvertureDuDroit(moteur, periode, carriere,
  aInterrompu = presumeAvoirInterrompu(carriere)) {
  const parents = FICHES_DES_PARENTS[periode.regime];
  return parents === undefined ? null : premiereOuverture(moteur, { ages: FICHE_DES_AGES, parents },
    situationDeLAgent(moteur, periode, carriere, aInterrompu), droitAUnAge);
}

/**
 * Ce que change l'emploi que le modèle suppose à l'agent, conduite des trains ou tableau B : l'`age` où
 * son droit s'ouvre, et celui où il s'ouvrirait « dans tous les autres cas », `autre`, le même à qui n'a
 * pas de condition d'âge. `null` quand il ne change rien : à qui n'en a pas les années de services, à
 * l'agent mis en réforme, à un autre régime.
 */
export function effetDeLEmploiSuppose(moteur, periode, carriere) {
  const droit = ouvertureDuDroit(moteur, periode, carriere);
  if (!droit?.lecture.emploi
      || situationDeLAgent(moteur, periode, carriere, false).reforme) {
    return null;
  }
  const autre = { regime: periode.regime, avantages_non_contributifs: [] };
  return { age: droit.age, autre: ouvertureDuDroit(moteur, autre, carriere).age };
}

/** Un enfant invalide à 80 % dispense-t-il l'agent, à son départ, de toute condition d'âge ? */
export function parentDUnEnfantInvalide(moteur, periode, carriere) {
  const agent = situationDeLAgent(moteur, periode, carriere, presumeAvoirInterrompu(carriere));
  const { parametres: parents } = moteur.fichesDatees.version(
    FICHES_DES_PARENTS[periode.regime], dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  return droitsSansAge(parents, enfantsRetenus(parents, agent), carriere).some(
    ({ sansAge, mois }) => sansAge === ENFANT_INVALIDE && mois.rang < agent.depart.rang);
}

/**
 * L'âge de référence de la décote, avant les trimestres que l'année en retranche
 * (`decote_regimes_speciaux`), `null` à un autre régime ou à une pension qui n'en a pas.
 */
export function ageDAnnulationDeLaDecote(moteur, periode, carriere) {
  return periode.decote_par_trimestre
    ? ouvertureDuDroit(moteur, periode, carriere)?.lecture.reference ?? null : null;
}

/**
 * La durée requise que la rédaction du mois où le droit se lit, de rang `ouverture`, écrit pour ce
 * droit : [trimestres, retranchés pour la décote, fiabilité] ; `null` à un autre régime, ou quand elle
 * n'en écrit aucune qui lui soit propre. À qui n'a pas de condition d'âge, la SNCF demande la durée de
 * l'année où son droit s'ouvre, mais compte la décote sur celle de sa génération (article 35, II).
 */
export function dureePropre(moteur, periode, carriere, ouverture) {
  const droit = ouvertureDuDroit(moteur, periode, carriere);
  const tables = droit === null ? undefined
    : reglesAuDroit(moteur, FICHE_DE_LA_DUREE, droit.lecture.regles).tables?.[periode.regime];
  if (tables === undefined) {
    return null;
  }
  const ligne = (noms) => noms.map((table) => moteur.dureesRequisesRegimes.ligne(
    table, carriere.generation, ouverture, carriere.age_liquidation))
    .find((lue) => lue !== null) ?? null;
  const deSonAge = ligne(droit.lecture.emploi ? tables.emploi : tables.autres);
  const sansAge = droit.sansAge && tables.sans_age ? ligne(tables.sans_age) : null;
  if (sansAge === null || deSonAge === null) {
    return sansAge ?? deSonAge;
  }
  const [trimestres, , fiabilite] = sansAge;
  return [trimestres, trimestres - (deSonAge[0] - deSonAge[1]), Math.min(fiabilite, deSonAge[2])];
}
