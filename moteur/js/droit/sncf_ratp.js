/**
 * L'ouverture du droit à la SNCF et à la RATP : l'âge de l'emploi que dit le statut, conduite des trains,
 * tableau B ou tableau A, à qui en a les années de services, ou conduit à cet âge ou depuis ; l'âge
 * « dans tous les autres cas », que la RATP abaisse au prorata des années faites aux deux tableaux ;
 * l'année qu'elle retire par enfant ; les parents dispensés de condition d'âge. Et ce qui s'y lit, la
 * durée requise et l'âge de référence de la décote (décrets n° 2008-639 et n° 2008-637). Et les années que
 * les deux règlements ajoutent aux services de ces emplois (`anneesBonifiees`).
 */

import { DateMois, MOIS_PAR_AN, enMois, premierMoisDepuis } from "../calendrier.js";
import { SANS_DATE_D_EFFET, dateDEffet } from "./commun.js";
import * as coordonner from "./coordonner.js";
import {
  ENFANT_INVALIDE, INVALIDITE, SERVICE_NATIONAL, dansLes, droitA, droitsSansAge, emploiEtConges,
  enfantsRetenus, finAvant, lePlusTot, ligneA, parMois, premiereOuverture, presumeAvoirInterrompu,
  rangDeLaDuree, reglesAuDroit, relevementDeLaDuree, servicesAilleurs,
} from "./regimes_speciaux.js";

export const FICHE_DES_AGES = "age_ouverture_sncf_ratp";
export const FICHES_DES_PARENTS = {
  sncf: "depart_anticipe_parents_sncf", ratp: "depart_anticipe_parents_ratp",
};
export const FICHE_DE_LA_DUREE = "duree_requise_sncf_ratp";

/** Les absences que la SNCF retire de sa bonification quand elles durent. */
const MALADIES = new Set(["maladie", "accident_travail"]);

/**
 * L'emploi où se font ces services, que dit leur statut, congés de maladie, de maternité et d'accident
 * compris ; `null` au sédentaire et à ce qui n'est d'aucun emploi, le congé parental et le service national.
 */
const emploiDesServices = (moteur, { statut, motif }) => (
  !motif || coordonner.CONGES_EN_ACTIVITE.has(motif) ? moteur.affiliations.emploi(statut) : null);

/** Les années de congé parental que le règlement compte à l'agent, selon la naissance de chaque enfant. */
function anneesDeConge(moteur, regime, carriere) {
  const { conge_parental: regles } = moteur.fichesDatees.version(
    FICHES_DES_PARENTS[regime], dateDEffet(carriere) ?? SANS_DATE_D_EFFET).parametres;
  return carriere.naissancesDesEnfants.reduce((total, [, jour]) => total
    + (jour < regles.nes_avant ? regles.annees_avant : regles.annees), 0);
}

/**
 * Les services de l'agent, les `siens`, avec le congé parental que le règlement lui compte (SNCF,
 * article 7, I et V ; RATP, article 19, I, 1° et 6°) ; ceux de chaque emploi, que dit son statut, congés
 * de maladie, de maternité et d'accident compris ; à part, son `serviceNational`, qui ne compte à la
 * SNCF qu'aux quinze ans du parent et aux années de son minimum de pension (`anneesValables`). Lui et le
 * congé parental ne sont d'aucun emploi (`null`), comme les services que la RATP dit « sédentaires », où
 * elle les range (article 19, II). Le classement des emplois retiré, comme le fait le coût des avantages
 * (`avantages.NEUTRALISATIONS`), tous le sont.
 */
function situationDeLAgent(moteur, periode, carriere, aInterrompu) {
  const { regime } = periode;
  const { services, emplois, enPoste, duRegime } = emploiEtConges(moteur, regime, carriere,
    (ligne) => coordonner.pensionDuServiceNational(moteur, carriere, ligne)?.code === regime,
    { anneesDeConge: anneesDeConge(moteur, regime, carriere) });
  const depart = premierMoisDepuis(dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  const siens = services.filter(({ motif }) => motif !== INVALIDITE && motif !== SERVICE_NATIONAL);
  const serviceNational = services.filter(({ motif }) => motif === SERVICE_NATIONAL);
  const classe = periode.avantages_non_contributifs.includes("categorie_active");
  const emploiDe = (tranche) => (classe ? emploiDesServices(moteur, tranche) : null);
  const deLEmploi = (tranches) => (emploi) => tranches.filter(
    (tranche) => emploiDe(tranche) === emploi);
  const tenus = emplois.filter(({ motif }) => !motif);
  return {
    carriere,
    regime,
    depart,
    siens,
    serviceNational,
    tous: [...serviceNational, ...siens].sort(parMois),
    services: deLEmploi([...serviceNational, ...siens].sort(parMois)),
    // Un relevé dit les trimestres d'une année, non ses mois : l'agent est à son poste tout l'an.
    enFonctions: deLEmploi([...tenus, ...siens]),
    emploisTenus: new Set(tenus.map(emploiDe)),
    agesDu: (jour) => moteur.fichesDatees.regle(FICHE_DES_AGES, jour),
    ailleurs: servicesAilleurs(carriere, duRegime),
    aInterrompu,
    deSesEnfants: () => 0,
    reforme: coordonner.misEnReforme(emplois, enPoste, depart)
      ? { emploi: emploiDe(tenus.at(-1)) } : null,
    // Les âges de la fiche, ou ceux de sa génération dans la table, qui écrit cinquante ans et huit mois 50,67.
    agesDe: ({ ages: table, ...reste }) => {
      if (table === undefined) {
        return reste;
      }
      const [age, reference] = moteur.agesRegimes.ages(table, carriere.generation)
        .map((lu) => enMois(lu) / MOIS_PAR_AN);
      return { ...reste, age, reference };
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

/** Le rang du mois où l'agent a tant d'`annees` dans cet emploi, comptées comme la fiche le dit. */
const rangDansLEmploi = (agent, emploi, { a_quotite: aQuotite }, annees) => (
  aQuotite ? rangDeLaDureeAQuotite : rangDeLaDuree)(agent.services(emploi), annees);

/**
 * Le rang du premier mois, depuis celui de rang `rang`, où l'agent est à l'un de ces postes, ou vient de
 * le quitter ; l'infini s'il n'y revient pas.
 */
const rangAuPoste = (postes, rang) => Math.min(...postes.map(({ annee, debut, mois }) => {
  const { rang: du } = new DateMois(annee, debut);
  return rang - 1 < du + mois ? Math.max(rang, du) : Infinity;
}));

/**
 * Ce que cette rédaction demande à l'agent, selon l'emploi et « dans tous les autres cas » : l'`age` et
 * celui de `reference` de la décote ; les années de `services`, relevées selon celle où il en a la durée
 * d'avant 2011 (SNCF, article 37-1, I, 4° ; RATP, article 51-1, IV) ; et ce que la RATP retire
 * `auProrata` (article 8), hors de l'année dont la mère de trois enfants prend la durée requise : le
 * règlement n'y nomme que l'âge d'un emploi, le `duSeulEmploi` (article 51-1, I, 2°).
 */
function conditionsDe({ relevement_en_mois: relevement, regimes }, agent) {
  const { emplois, autres, au_prorata: auProrata } = regimes[agent.regime];
  const relevees = (services, faites) => (
    services + relevementDeLaDuree(services, relevement, faites) / MOIS_PAR_AN);
  return {
    emplois: Object.fromEntries(Object.entries(emplois).map(([emploi, siennes]) => [
      emploi, { ...agent.agesDe(siennes), services: relevees(
        siennes.services, (annees) => rangDansLEmploi(agent, emploi, siennes, annees)) }])),
    autres: agent.agesDe(autres),
    auProrata: auProrata && !agent.duSeulEmploi ? { ...auProrata, services: relevees(
      auProrata.services, (annees) => rangSIlEtaitReste(agent, annees)) } : undefined,
  };
}

/** Les années faites dans ces tranches avant le premier jour du mois de ce rang. */
const anneesAvant = (tranches, rang) => tranches.reduce((total, { annee, debut, mois }) => total
  + Math.min(mois, Math.max(0, rang - new DateMois(annee, debut).rang)), 0) / MOIS_PAR_AN;

/** Le rang du mois où l'agent a tant d'`annees` de services, ou les aurait s'il n'avait pas quitté la RATP. */
function rangSIlEtaitReste({ tous }, annees) {
  const faites = rangDeLaDuree(tous, annees);
  const fin = finAvant(Infinity, tous);
  return faites < Infinity || tous.length === 0 ? faites
    : fin + Math.ceil((annees - anneesAvant(tous, fin)) * MOIS_PAR_AN - 1e-9) - 1;
}

/**
 * Le droit de l'agent de la RATP qui a tenu plusieurs emplois, ou un seul si la rédaction le dit (article
 * 8), une liste vide sans lui : l'âge « de tous les autres cas », moins la part des `annees` de chaque
 * tableau qu'y font ses services, jamais sous l'âge du plus favorable des tableaux où il a servi, après
 * des services réduits de même. À qui a quitté l'entreprise, la caisse compte ces services comme s'il y
 * était resté, et n'arrête que ses années aux tableaux. `enfants`, les années qu'ils retirent.
 */
function droitAuProrata({ emplois, autres, auProrata }, agent, enfants) {
  const { carriere, tous } = agent;
  const { annees, services, services_au_plus: auPlus, un_seul_emploi: unSeul } = auProrata;
  const tableaux = Object.keys(annees).filter((emploi) => agent.services(emploi).length > 0);
  if (tableaux.length === 0 || (agent.emploisTenus.size < 2 && !unSeul)) {
    return [];
  }
  const fin = finAvant(Infinity, tous);
  const requis = (rang) => {
    const parts = tableaux.map((emploi) => [annees[emploi],
      Math.min(1, anneesAvant(agent.services(emploi), rang) / emplois[emploi].services)]);
    const enMoins = parts.reduce((total, [duTableau, part]) => total + duTableau * part, 0);
    const deServices = auPlus * Math.min(1, parts.reduce((total, [, part]) => total + part, 0));
    const abaisse = (cle) => Math.max(autres[cle] - enMoins,
      Math.min(...tableaux.map((emploi) => emplois[emploi][cle]))) - enfants.annees;
    return { age: abaisse("age"), reference: abaisse("reference"),
      services: services - deServices - enfants.services };
  };
  // L'âge se compte ici au jour près : le prorata l'arrête rarement au mois.
  const ageAuPremier = (rang) => (rang - carriere.dateNaissance.rang
    - (carriere.jourDeNaissance - 1) / 30) / MOIS_PAR_AN;
  const enAvance = (rang) => ageAuPremier(rang) - requis(rang).age;
  const ouvert = (rang) => rang > enfants.acquis && enAvance(rang) > -1e-9
    && anneesAvant(tous, rang) + Math.max(0, rang - fin) / MOIS_PAR_AN
      > requis(rang).services - 1e-9;
  let ferme = carriere.moisDeLAnniversaire(requis(Infinity).age).rang - 1;
  let rang = carriere.dateDeLAge(autres.age).rang;
  if (!ouvert(rang)) {
    return [];
  }
  while (rang - ferme > 1) {
    const milieu = Math.floor((ferme + rang) / 2);
    [ferme, rang] = ouvert(milieu) ? [ferme, milieu] : [milieu, rang];
  }
  return [{
    emploi: tableaux[0],
    age: carriere.ageAu(DateMois.depuisRang(rang)),
    mois: DateMois.depuisRang(enAvance(rang) < 1e-9 ? rang : rang - 1),
    reference: requis(rang).reference,
  }];
}

/** Sans enfant : aucune année en moins, et aucune condition acquise avec l'un d'eux. */
const SANS_ENFANT = { annees: 0, services: 0, acquis: -Infinity };

/** L'agent tient-il le même emploi, sans l'avoir quitté un mois, du rang `du` jusqu'au premier jour de `au` ? */
const gardeSonEmploi = (agent, du, au) => [...agent.emploisTenus].some((emploi) => {
  const tranches = agent.enFonctions(emploi);
  return Array.from({ length: Math.max(1, au - du) }, (_, n) => ({ rang: au - 1 - n }))
    .every((mois) => dansLes(tranches, mois));
});

/**
 * Le droit de l'agent de la RATP qui a tenu plusieurs emplois, par la `derogation` que les ministères ont
 * accordée à la caisse, une liste vide sans elle : l'âge que lui donnaient les règles du jour qu'elle
 * nomme, d'avant la réforme de 2023, retardé de tant de mois selon l'année où il ouvrait son droit. Elle
 * va à qui garde son emploi de la date qu'elle dit jusqu'à ce jour, ou jusqu'à son départ.
 */
function droitParDerogation({ regimes }, agent) {
  const { derogation } = regimes[agent.regime];
  const avant = derogation && conditionsDe(agent.agesDu(derogation.regles_du), agent);
  if (!avant?.auProrata) {
    return [];
  }
  const debut = premierMoisDepuis(derogation.emploi_garde_depuis).rang;
  return droitAuProrata(avant, agent, SANS_ENFANT).flatMap(({ age, mois, ...reste }) => {
    const retard = derogation.report_en_mois[mois.annee];
    const retarde = retard === undefined ? null : age + retard / MOIS_PAR_AN;
    return retarde !== null && gardeSonEmploi(agent, debut,
      Math.min(agent.depart.rang, agent.carriere.dateDeLAge(retarde).rang))
      ? [{ ...reste, age: retarde, mois: mois.plusMois(retard) }] : [];
  });
}

/**
 * Les droits que ces conditions ouvrent à l'agent à un âge, chacun avec son `emploi`, `null` dans les
 * autres cas, moins ce qu'en retirent ses `enfants` : tant d'`annees` à l'âge, tant de `services`, depuis
 * le mois, de rang `acquis`, où il a interrompu son activité pour eux. « Dans tous les autres cas », ils
 * ne retirent rien qu'à qui a ses `services` dans un emploi sédentaire (RATP, article 9 de 2008). À
 * l'agent mis en réforme, que le modèle ne pensionne pas à sa réforme, son emploi n'en demande aucun.
 */
function droitsDe(conditions, agent, enfants = SANS_ENFANT) {
  const { emplois, autres, auProrata } = conditions;
  const seul = enfants.annees === 0;
  const ouvert = (emploi, { age, reference }, servis) => (servis === Infinity ? [] : [
    droitA(agent.carriere, age - enfants.annees, Math.max(servis, enfants.acquis), {
      emploi, reference: reference - enfants.annees })]);
  return [
    ...Object.entries(emplois).flatMap(([emploi, siennes]) => ouvert(emploi, siennes,
      seul && agent.reforme?.emploi === emploi ? 0
        : rangDansLEmploi(agent, emploi, siennes, siennes.services - enfants.services))),
    ...ouvert(null, autres, seul ? 0
      : rangDeLaDuree(agent.services(null), autres.services - enfants.services)),
    ...(auProrata ? droitAuProrata(conditions, agent, enfants) : []),
  ];
}

/**
 * Le droit de l'agent qui conduit un train à l'âge des agents de conduite, le prend ensuite, ou part
 * avant en conduisant, quelles que soient ses années (SNCF, article 1er, I, 1°).
 */
function droitsEnFonctions({ emplois }, minimum, agent) {
  const { carriere, depart, siens } = agent;
  return Object.entries(emplois).filter(([, regles]) => regles.en_fonctions).flatMap(
    ([emploi, { age, reference }]) => {
      const requis = Math.max(
        carriere.moisDeLAnniversaire(age).rang, rangDeLaDuree(siens, minimum));
      const auPoste = rangAuPoste(agent.enFonctions(emploi), Math.min(depart.rang, requis));
      return auPoste > depart.rang ? [] : [
        droitA(carriere, age, auPoste > requis ? auPoste : 0, { emploi, reference })];
    });
}

/**
 * Les droits que la RATP ouvre à l'agente par ses enfants : un an de moins pour chacun, sur l'âge et sur
 * les services, ceux-ci dans la limite de la fiche (article 9 de 2008) ; si les conditions ne sont
 * réunies que depuis 2017, tant de mois pour chacun selon l'année où elles le sont, sur l'âge de sa
 * génération et sa durée relevée (article 51-1, V). `horsCalendrier` ignore cette extinction.
 */
function droitsParEnfant({ abaissement, acquis_avant: limite }, enfants, conditions, agent,
  horsCalendrier) {
  const { nes_avant: avant, services_au_plus: auPlus, avant_2011: anciennes } = abaissement;
  const { services } = anciennes.autres;
  const selon = (siennes, annees, acquis) => droitsDe(
    siennes, agent, { annees, services: Math.min(annees, auPlus), acquis });
  return enfants.naissances.filter(({ jour }) => !avant || jour < avant).flatMap(
    ({ acquise }, rang) => {
      const droits = selon({ ...anciennes, auProrata: {
        ...conditions.auProrata, services, un_seul_emploi: false } }, rang + 1, acquise);
      if (droits.length === 0 || !limite || horsCalendrier) {
        return droits;
      }
      const { mois } = lePlusTot(droits);
      if (mois.rang < premierMoisDepuis(limite).rang) {
        return droits;
      }
      const retires = ligneA(abaissement.mois_par_annee, mois.annee, 0);
      return retires === 0 ? [] : selon({
        ...conditions, autres: { ...conditions.autres, services },
      }, (rang + 1) * retires / MOIS_PAR_AN, acquise);
    });
}

/**
 * Le premier droit que cette rédaction ouvre à un âge, avec l'âge de `reference` de sa décote, le plus
 * bas de ceux des droits ouverts au jour de la pension, et l'`emploi` auquel il tient. À la RATP, l'âge
 * de `reference` est celui que les règles d'avant la réforme de 2023 donnaient à l'agent, quand son droit
 * s'ouvre, ou sa pension si elle vient avant, entre les dates `reference_d_avant` (article 51-1, VII, 2°).
 */
function droitAUnAge({ ages, parents }, agent, enfants, horsCalendrier) {
  const { carriere, depart } = agent;
  const conditions = conditionsDe(ages, agent);
  const droits = [
    ...droitsDe(conditions, agent),
    ...droitsEnFonctions(conditions, ages.services_du_droit, agent),
    ...droitParDerogation(ages, agent),
    ...(enfants !== null && parents.abaissement
      ? droitsParEnfant(parents, enfants, conditions, agent, horsCalendrier) : []),
  ];
  const premier = lePlusTot(droits);
  const { reference_d_avant: avant } = ages.regimes[agent.regime];
  const lu = Math.min(premier.mois.rang, depart.rang);
  if (avant && lu >= premierMoisDepuis(avant.depuis).rang && lu < premierMoisDepuis(avant.avant).rang) {
    return { ...premier, reference: droitAUnAge(
      { ages: agent.agesDu(avant.regles_du), parents }, agent, enfants, horsCalendrier).reference };
  }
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
 * L'agent avait-il, `avant` cette date, l'âge que demandait à son emploi la rédaction de ce jour, `ages_du`,
 * abaissé pour les enfants de l'agente comme elle le disait (RATP, article 9) ?
 */
export function avaitSonAge(moteur, periode, carriere, { ages_du: jour, avant }) {
  const ages = moteur.fichesDatees.regle(FICHE_DES_AGES, jour);
  const parents = moteur.fichesDatees.regle(FICHES_DES_PARENTS[periode.regime], jour);
  const agent = situationDeLAgent(moteur, periode, carriere, presumeAvoirInterrompu(carriere));
  return droitAUnAge({ ages, parents }, agent, enfantsRetenus(parents, agent)).mois.rang
    < premierMoisDepuis(avant).rang;
}

/**
 * Les années de l'agent de la SNCF « valables pour la retraite » avant le mois de rang `avant` : celles de
 * son affiliation, congés de maladie, de maternité et d'accident compris, le temps partiel entier, son
 * service national et le congé parental que le règlement lui compte (article 7, I, II, IV et V).
 */
export function anneesValables(moteur, periode, carriere, avant) {
  return anneesAvant(situationDeLAgent(moteur, periode, carriere, false).tous, avant);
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
    table, carriere.generation, ouverture, carriere.age_liquidation, droit.mois.rang))
    .find((lue) => lue !== null) ?? null;
  const deSonAge = ligne(droit.lecture.emploi ? tables.emploi : tables.autres);
  const sansAge = droit.sansAge && tables.sans_age ? ligne(tables.sans_age) : null;
  if (sansAge === null || deSonAge === null) {
    return sansAge ?? deSonAge;
  }
  const [trimestres, , fiabilite] = sansAge;
  return [trimestres, trimestres - (deSonAge[0] - deSonAge[1]), Math.min(fiabilite, deSonAge[2])];
}

/**
 * Les années que le règlement ajoute aux services faits avant le mois de rang `avant` dans chacun de ces
 * `emplois` (SNCF, article 9, 1° ; RATP, article 20, 1° et 2°) : une `fraction` de leur durée, à la quotité
 * de travail. La SNCF n'en bonifie ni les premières années (`au_dela_d_annees`), ni la maladie ou l'accident
 * de plus de tant de mois (`absences_au_plus_mois`), lus année par année ; aux ateliers, la RATP n'en bonifie
 * que ce qui suit un âge (`apres_l_age`), en années ou celui de la génération dans la table des âges.
 */
export function anneesBonifiees(moteur, regime, carriere, emplois, avant = Infinity) {
  const { services } = emploiEtConges(moteur, regime, carriere, () => false);
  return Object.entries(emplois).reduce((total, [emploi, regles]) => {
    const { fraction: [numerateur, denominateur], au_dela_d_annees: premieres = 0,
      absences_au_plus_mois: absence = Infinity, apres_l_age: borne } = regles;
    const depuis = borne === undefined ? -Infinity : carriere.dateDeLAge(
      borne.age ?? moteur.agesRegimes.ages(borne.ages, carriere.generation)[0]).rang;
    const servis = services.filter((tranche) => emploiDesServices(moteur, tranche) === emploi
      && !(MALADIES.has(tranche.motif) && tranche.mois > absence))
      .reduce((somme, { annee, debut, mois, quotite = 1 }) => {
        const { rang } = new DateMois(annee, debut);
        return somme + quotite * Math.max(0, Math.min(rang + mois, avant) - Math.max(rang, depuis));
      }, 0);
    return total + Math.max(0, servis / MOIS_PAR_AN - premieres) * numerateur / denominateur;
  }, 0);
}
