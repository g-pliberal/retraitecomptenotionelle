/**
 * L'âge de l'agent des industries électriques et gazières selon ses services. Ses « services
 * effectifs actifs, insalubres et militaires » abaissent d'un an à cinq ans l'âge des services
 * sédentaires (annexe 3 du statut national, articles 16, I, et 45, V ; fiche
 * `age_ouverture_ieg_actifs`). De cette ANTICIPATION, zéro sans elle, suivent la durée
 * d'assurance requise (articles 9 et 45, I à I ter ; `duree_requise_ieg`), l'âge où la décote
 * s'annule (articles 10, I, et 45, II ; `age_reference_decote_ieg`) et, avant 2008, l'âge où il
 * est mis d'office à la retraite (`limite_age_ieg`). Ses enfants l'abaissent aussi, ou l'en
 * dispensent (articles 16, I, 3° à 5°, et 45, VI et VII ; `depart_anticipe_parents_ieg`).
 */

import { DateMois, MOIS_PAR_AN, enMois, premierMoisDepuis } from "../calendrier.js";
import { moisDeLaDuree } from "../carriere.js";
import { SERVICES_CLASSES_DES_IEG, moisDe } from "../chronologie.js";
import { SANS_DATE_D_EFFET, dateDEffet } from "./commun.js";
import * as coordonner from "./coordonner.js";
import { CHOMAGE, incapaciteReconnue } from "./invalidite.js";

const REGIME = "ieg";
const [ACTIFS, INSALUBRES] = SERVICES_CLASSES_DES_IEG;
const SERVICE_NATIONAL = "service_militaire";
const CONGE_PARENTAL = "education_enfant";
const INVALIDITE = "invalidite";
export const FICHE_DE_L_AGE = "age_ouverture_ieg_actifs";
export const FICHE_DES_PARENTS = "depart_anticipe_parents_ieg";
export const FICHE_DE_LA_DUREE = "duree_requise_ieg";
export const FICHE_DE_LA_DECOTE = "age_reference_decote_ieg";
export const FICHE_DES_EXEMPTIONS = "exemptions_de_decote_ieg";

/** Les rédactions d'une fiche, de la plus ancienne à la plus récente. */
const versionsDe = (moteur, fiche) => moteur.fichesDatees.fiches()[fiche].versions;

/**
 * Les rédactions de l'ouverture du droit, de la plus ancienne à la plus récente, coupées où change
 * l'âge des services (`ages`) ou celui des parents (`parents`) : la première a pour `debut` "".
 */
function redactions(moteur) {
  const fiches = [FICHE_DE_L_AGE, FICHE_DES_PARENTS].map((fiche) => versionsDe(moteur, fiche));
  const debutDe = ({ bornes }) => bornes["liquidation.date_effet"][0] ?? "";
  const debuts = [...new Set(fiches.flat().map(debutDe))].sort();
  return debuts.map((debut) => {
    const [ages, parents] = fiches.map(
      (versions) => versions.filter((version) => debutDe(version) <= debut).at(-1).parametres);
    return { debut, ages, parents };
  });
}

/** Le premier mois où cette rédaction s'applique, son rang ; aucun à la première. */
const entreeEnVigueur = ({ debut }) => (debut === "" ? -Infinity : premierMoisDepuis(debut).rang);

/** Les paramètres d'une fiche au mois où le droit s'ouvre. */
function reglesAuDroit(moteur, fiche, { annee, mois }) {
  const jour = `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`;
  return moteur.fichesDatees.versionAuxDates(fiche, { ouverture_du_droit: jour }).parametres;
}

const parMois = (a, b) => a.annee - b.annee || a.debut - b.debut;

/**
 * Le rang du mois où s'achèvent ces tranches, celles qui commencent avant `rang`, et lui au plus. Un
 * congé ou un chômage (`motif`) n'y prolonge que ce qu'il suit d'un an au plus.
 */
function finAvant(rang, tranches) {
  let fin = -Infinity;
  for (const { annee, debut, mois, motif } of [...tranches].sort(parMois)) {
    const { rang: du } = new DateMois(annee, debut);
    if (mois > 0 && du < rang && (!motif || du <= fin + MOIS_PAR_AN)) {
      fin = Math.max(fin, Math.min(rang, du + mois));
    }
  }
  return fin;
}

/** Les services de l'agent aux autres régimes. */
const servicesAilleurs = (carriere, duRegime) => carriere
  .tranchesDeService((statut, annee) => !duRegime(statut, annee))
  .map((tranche) => carriere.auxTrimestresDuReleve(tranche));

/**
 * Le régime sert-il l'invalidité qui dure ce mois-là ? Quand elle a commencé, l'agent y était, congés
 * et chômage indemnisé compris, ou l'avait quitté depuis un an sans prendre d'autre emploi (circulaire
 * de la CNIEG n° 2024/05, § 1), la pension partant du mois suivant (article 33).
 */
function sertLInvalidite(carriere, services, duRegime, mois) {
  const enInvalidite = (annee) => carriere.lignesDe(annee)
    .some((ligne) => ligne.type_periode === INVALIDITE);
  let debut = mois;
  while (enInvalidite(debut.annee - 1)) {
    debut = new DateMois(debut.annee - 1, 1);
  }
  const chomage = carriere.lignes.filter((ligne) => ligne.reputes_cotises_nature === CHOMAGE
    && duRegime(ligne.affiliation, ligne.annee)).flatMap((ligne) => carriere
    .tranchesDeLaLigne(ligne).map((tranche) => ({ ...tranche, motif: CHOMAGE })));
  const fin = finAvant(
    debut.rang, [...services.filter(({ motif }) => motif !== INVALIDITE), ...chomage]);
  return fin >= debut.rang - MOIS_PAR_AN
    && fin >= finAvant(debut.rang, servicesAilleurs(carriere, duRegime));
}

/** Ces services, où ceux qui suivent le début de cette pension d'invalidité en deviennent. */
function apresLaMiseEnInvalidite(services, pension) {
  return services.flatMap((tranche) => {
    const { annee, debut, mois } = tranche;
    const avant = Math.min(mois, Math.max(0, pension.rang - new DateMois(annee, debut).rang));
    return [
      { ...tranche, mois: avant },
      { ...tranche, debut: debut + avant, mois: mois - avant, motif: INVALIDITE },
    ].filter((part) => part.mois > 0);
  });
}

/**
 * L'emploi de l'agent, ses congés et son invalidité, tranche par tranche, dans l'ordre des mois, avec
 * l'année de service national que `prendLeService(ligne)` retient. Un congé se place après les mois
 * travaillés de son année. Et `duRegime(statut, annee)`, si ce statut est alors au régime.
 */
function emploiEtConges(moteur, carriere, prendLeService) {
  const { services: emplois, regimesDuStatut } = coordonner.servicesDeLaPension(
    moteur, REGIME, carriere);
  const duRegime = (statut, annee) => regimesDuStatut(statut, annee).includes(REGIME);
  const travailles = emplois.map((tranche) => carriere.auxTrimestresDuReleve(tranche));
  const auRegime = ({ affiliation, annee }) => duRegime(affiliation, annee);
  const enPoste = coordonner.anneesEnPoste(carriere, travailles, auRegime);
  const conges = coordonner.periodesSansEmploi(carriere, travailles, (ligne) => enPoste.has(ligne)
    || (ligne.type_periode === INVALIDITE && auRegime(ligne))
    || (ligne.type_periode === SERVICE_NATIONAL && prendLeService(ligne)));
  return {
    duRegime,
    services: [...travailles, ...conges.filter(({ mois }) => mois > 0)].sort(parMois),
  };
}

/**
 * Le régime sert-il cette année d'invalidité ? L'agent « continuera à être considéré comme en service
 * pour l'obtention des prestations pension d'ancienneté » (annexe 3 de 1946, article 4, § 2).
 */
export function invaliditeServie(moteur, carriere) {
  const { services, duRegime } = emploiEtConges(moteur, carriere, () => false);
  return ({ annee, type_periode: motif }) => motif === INVALIDITE
    && sertLInvalidite(carriere, services, duRegime, new DateMois(annee, 1));
}

/**
 * Les `services` de la « durée minimale de services » : l'emploi, à temps partiel comme à temps plein,
 * les congés et l'invalidité que le régime sert, le congé parental dans sa limite par enfant, le
 * service national que le régime compte (articles 1er à 4 et 16, I ; circulaire de la CNIEG n°
 * 2025/02). `invalide`, le mois où commence la pension d'invalidité que le régime sert à l'agent
 * (article 31), `null` sans elle. Et ses services `ailleurs`.
 */
function situationDeLAgent(moteur, carriere) {
  const { services, duRegime } = emploiEtConges(moteur, carriere, (ligne) => (
    coordonner.pensionDuServiceNational(moteur, carriere, ligne)?.code === REGIME));
  const sert = (mois) => sertLInvalidite(carriere, services, duRegime, mois);
  const invalide = carriere.pensionDInvalidite?.debut ?? null;
  const siens = services.filter(({ annee, motif }) => (
    motif !== INVALIDITE || sert(new DateMois(annee, 1))));
  const ailleurs = servicesAilleurs(carriere, duRegime);
  return invalide === null || !sert(invalide) ? { services: siens, invalide: null, ailleurs }
    : { services: apresLaMiseEnInvalidite(siens, invalide), invalide, ailleurs };
}

/**
 * Les premières années d'emploi de ces services, congés de maladie, de maternité et d'accident
 * compris, et l'invalidité quand elles vont jusqu'au dernier emploi, à moins d'un an près, car
 * elles se disent souvent rondes : l'agent y garde « le bénéfice du classement […] de l'emploi
 * qu'il occupait » (article 37).
 */
function premieresAnnees(services, annees) {
  let reste = enMois(annees);
  let emploiHorsCompte = 0;
  const retenues = [];
  for (const tranche of services) {
    if (tranche.motif === INVALIDITE) {
      retenues.push(...(annees > 0 && emploiHorsCompte < MOIS_PAR_AN ? [tranche] : []));
    } else if (!tranche.motif || coordonner.CONGES_EN_ACTIVITE.has(tranche.motif)) {
      const mois = Math.min(tranche.mois, reste);
      reste -= mois;
      emploiHorsCompte += tranche.motif ? 0 : tranche.mois - mois;
      retenues.push({ ...tranche, mois });
    }
  }
  return retenues;
}

/**
 * Parmi ces services, les `insalubres`, et tous les `classes`, actifs et insalubres. Les années
 * que l'agent déclare à un classement, ou que la fiche lui présume, sont prises pour les premières
 * de son emploi, les insalubres d'abord.
 */
function servicesClasses(carriere, services, { services_classes_presumes: presumes }) {
  const insalubres = carriere.anneesAuTitre(INSALUBRES) ?? 0;
  const actifs = carriere.anneesAuTitre(ACTIFS) ?? Math.max(0, presumes - insalubres);
  return {
    insalubres: premieresAnnees(services, insalubres),
    classes: premieresAnnees(services, insalubres + actifs),
  };
}

/** La ligne de cette table qui vaut à ce rang, année ou génération ; sans elle, `avant`. */
function ligneA(table, rang, avant) {
  const debut = Object.keys(table).map(Number).filter((d) => d <= rang).sort((a, b) => a - b).at(-1);
  return debut === undefined ? avant : table[debut];
}

/** Le rang du mois où ces services font tant d'`annees` ; l'infini s'ils n'y arrivent pas. */
const rangDeLaDuree = (services, annees) => moisDeLaDuree(services, annees)?.rang ?? Infinity;

/**
 * Le rang du mois où est faite la durée `base`, « relevée » des mois que la table donne à l'année où
 * elle l'est (article 45, V, 4° à 9°) : celui où `faites(annees)` met tant d'années.
 */
function rangDeLaDureeRelevee(base, relevement, faites) {
  const rang = faites(base);
  const mois = rang === Infinity ? 0 : ligneA(relevement, DateMois.depuisRang(rang).annee, 0);
  return mois > 0 ? faites(base + mois / MOIS_PAR_AN) : rang;
}

/**
 * Le rang du premier mois où ces services classés font les années que la condition demande, relevées
 * de même, ou les insalubres les leurs ; l'infini si ni les uns ni les autres n'y arrivent.
 */
const rangDuClassement = ({ insalubres, classes }, condition, relevement) => Math.min(
  rangDeLaDureeRelevee(condition.services_classes, relevement,
    (annees) => rangDeLaDuree(classes, annees)),
  condition.services_insalubres
    ? rangDeLaDuree(insalubres, condition.services_insalubres) : Infinity);

/**
 * Le mois où l'agent a les services classés que demande sa mise en inactivité d'office, avant 2007 :
 * des services « civils » (circulaire PERS 70 du 21 mai 1952), l'année d'appel à part.
 */
export function moisDesServicesClasses(moteur, carriere, condition) {
  const [{ parametres }] = versionsDe(moteur, FICHE_DE_L_AGE);
  const { services } = situationDeLAgent(moteur, carriere);
  const rang = rangDuClassement(servicesClasses(carriere, services, parametres), condition, {});
  return rang === Infinity ? null : DateMois.depuisRang(rang);
}

/** Le plus précoce de ces droits, celui de la plus forte anticipation à égalité. */
const lePlusTot = (droits) => droits.reduce((retenu, droit) => {
  const ecart = enMois(droit.age) - enMois(retenu.age);
  return ecart < 0 || (ecart === 0 && droit.anticipation > retenu.anticipation) ? droit : retenu;
});

/**
 * Le droit qui s'ouvre à cet `age`, ou au mois, de rang `servis`, qui achève les autres conditions :
 * l'`age` au premier du mois suivant, et le `mois` où tout est réuni.
 */
const droitA = (carriere, age, servis, reste) => ({
  ...reste,
  age: Math.max(age, carriere.ageAu(DateMois.depuisRang(servis + 1))),
  mois: DateMois.depuisRang(Math.max(carriere.moisDeLAnniversaire(age).rang, servis)),
});

/** Ce mois est-il dans l'une de ces tranches ? */
const dansLes = (tranches, { rang }) => tranches.some(({ annee, debut, mois }) => {
  const du = new DateMois(annee, debut).rang;
  return du <= rang && rang < du + mois;
});

/**
 * Le mois où la mère a interrompu son activité, pour l'enfant né ce `jour`, le temps que la rédaction
 * demande, « de date à date », au plus tôt depuis la semaine qu'elle nomme avant la naissance (article
 * 13, I ; circulaire de la CNIEG n° 2024/08, § 2 et 6) ; celui de la naissance si elle ne demande rien.
 * Commencée un premier du mois, l'interruption s'achève avec un mois ; sinon, dans celui d'après, à son
 * dernier jour au plus tard, en février.
 */
function moisDeLInterruption(jour, interruption) {
  if (interruption === undefined) {
    return moisDe(jour);
  }
  const [annee, mois, quantieme] = jour.split("-").map(Number);
  const debut = new Date(Date.UTC(
    annee, mois - 1, quantieme - 7 * interruption.semaines_avant_la_naissance));
  return moisDe(debut.toISOString()).plusMois(
    interruption.mois - (debut.getUTCDate() === 1 ? 1 : 0));
}

/**
 * Les naissances que les départs des parents retiennent, « avant la cessation d'activité » dans les
 * industries électriques et gazières ; quand l'interruption doit être celle « des services effectués »
 * au régime (`au_regime`), hors celles où la mère travaillait ailleurs (article 13, II et III).
 */
function naissancesRetenues({ interruption }, { carriere, siens, ailleurs }) {
  const fin = finAvant(Infinity, siens);
  return (jour) => {
    const ne = moisDe(jour);
    return ne.rang < fin && (!interruption?.au_regime || dansLes(siens, ne) || !dansLes(ailleurs, ne));
  };
}

/**
 * Les années que ses enfants, `nombre` d'entre eux, ajoutent aux services de la mère dans la durée qui
 * ouvre sa pension : « l'agent mère de famille bénéficie des bonifications de service » (article 3, § 2,
 * de 1946), tant par enfant selon leur nombre. La caisse n'en compte plus à la pension qui prend effet
 * depuis juillet 2008 (Madame X, circulaire n° 2024/15, § 7).
 */
function anneesDesEnfants(moteur, carriere, nombre) {
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const { parents } = redactions(moteur).filter(({ debut }) => debut <= effet).at(-1);
  return carriere.sexe !== "F" ? 0 : nombre * ligneA(parents.annees_par_enfant ?? {}, nombre, 0);
}

/**
 * Les mêmes, des enfants nés avant le mois de rang `fin`.
 */
export const anneesDesEnfantsNesAvant = (moteur, carriere, fin) => anneesDesEnfants(moteur, carriere,
  carriere.naissancesDesEnfants.filter(([, jour]) => moisDe(jour).rang < fin).length);

/**
 * Le rang du mois où ces `services` font tant d'`annees`, avec celles des enfants déjà nés, ceux de ces
 * `naissances` ; l'infini s'ils n'y arrivent pas.
 */
const rangAvecSesEnfants = (services, annees, naissances, { deSesEnfants }) => Math.min(
  ...[null, ...naissances].map((jour, nombre) => Math.max(
    rangDeLaDuree(services, annees - deSesEnfants(nombre)), jour === null ? 0 : moisDe(jour).rang)));

/** Les jours où sont nés les enfants que cette rédaction retient à l'agente, dans l'ordre. */
const joursDesNaissances = (parents, agent) => agent.carriere.naissancesDesEnfants
  .map(([, jour]) => jour).filter(naissancesRetenues(parents, agent)).sort();

/**
 * Les enfants que cette rédaction retient à l'agente : leurs `naissances`, le jour de chacune et le
 * rang du mois où l'interruption d'activité en est `acquise`, le mois où l'un d'eux est `invalide`, et
 * le rang du mois où elle a les quinze ans de services qu'ils demandent (`servis`) ; `null` sans ces
 * services, ou à qui n'est pas présumé avoir interrompu son activité pour chaque enfant.
 */
function enfantsRetenus(parents, agent) {
  const { carriere, siens } = agent;
  if (parents.beneficiaire === "mere" && carriere.sexe !== "F") {
    return null;
  }
  const jours = joursDesNaissances(parents, agent);
  const servis = rangAvecSesEnfants(siens, parents.duree_minimale_de_services, jours, agent);
  return servis === Infinity ? null : {
    servis,
    naissances: jours.map((jour) => ({
      jour, acquise: moisDeLInterruption(jour, parents.interruption).rang })),
    invalide: carriere.enfantInvalideParmi(naissancesRetenues(parents, agent)),
  };
}

/**
 * L'âge d'ouverture que ses enfants donnent à l'agente, `annees` d'abaissement comprises (article 16,
 * I, 3°, puis 45, VI ; circulaire de la CNIEG n° 2024/11, § 3) : celui d'avant 2011, si toutes les
 * conditions sont réunies avant la date que la rédaction donne ; sinon, l'âge que ses services
 * abaissent, moins ce que gagne sur celui des `sedentaires` l'âge du calendrier, lu à l'année où elle
 * a l'âge d'avant et ses quinze ans. `null` sans enfant qui compte, ou quand il ne gagne plus rien.
 */
function droitDuParent(parents, enfants, carriere, abaissement, horsCalendrier) {
  const { sedentaires, abaisse, annees, servis } = abaissement;
  const { nes_avant: avant, acquis_avant: limite } = parents;
  const retenus = enfants.naissances.filter(({ jour }) => !avant || jour < avant).length;
  const nombre = Math.min(retenus, Math.max(0, ...Object.keys(parents.ages).map(Number)));
  if (nombre === 0) {
    return null;
  }
  const reunis = Math.max(servis, enfants.servis);
  const droit = { anticipation: annees, parent: true };
  const dAvant = droitA(carriere, parents.ages[nombre] - annees, reunis, droit);
  if (!limite || horsCalendrier || dAvant.mois.rang < premierMoisDepuis(limite).rang) {
    return dAvant;
  }
  const { annee } = droitA(carriere, parents.ages[nombre], enfants.servis).mois;
  const gain = enMois(sedentaires) - enMois(parents.ages_par_annee[nombre][annee] ?? sedentaires);
  return gain <= 0 ? null
    : droitA(carriere, (enMois(abaisse) - gain) / MOIS_PAR_AN, reunis, droit);
}

/**
 * Le droit que cette rédaction ouvre « au plus tôt » à un âge (circulaire de la CNIEG n° 2024/15, §
 * 1) : l'`age`, le `mois` où ses conditions sont réunies, les années d'`anticipation` des services
 * classés, et s'il tient aussi aux enfants (`parent`). Chaque anticipation veut l'âge que les
 * sédentaires nés autant d'années plus tôt ont eu, moins ces années, ses services classés et la durée
 * minimale de services. L'`invalide` du régime, depuis ce mois-là, a aussi son âge (article 16, I, 7°
 * bis). Sans `enfants`, celui des seuls services ; `horsCalendrier`, l'âge que les parents avaient
 * avant que la réforme de 2011 l'éteigne.
 */
function droitAUnAge({ ages: regles, parents }, agent, enfants, horsCalendrier) {
  const { carriere, services, invalide } = agent;
  const ages = regles.ages_des_sedentaires;
  // La fiche écrit soixante ans et quatre mois 60,33.
  const ageAbaisse = (annees) => enMois(ligneA(
    ages, carriere.generation - annees, Object.values(ages)[0])) / MOIS_PAR_AN - annees;
  const sedentaires = ageAbaisse(0);
  const droits = [];
  if (invalide !== null && regles.age_de_l_invalide) {
    const age = Math.max(regles.age_de_l_invalide, carriere.ageAu(invalide));
    droits.push({ age, mois: carriere.moisDeLAnniversaire(age), anticipation: 0 });
  }
  const anticipations = [{ annees: 0, servis: 0 }];
  const { relevement_en_mois: relevement } = regles;
  const jours = joursDesNaissances(parents, agent);
  const minimum = rangDeLaDureeRelevee(regles.duree_minimale_de_services, relevement,
    (annees) => rangAvecSesEnfants(services, annees, jours, agent));
  const { insalubres, classes } = servicesClasses(carriere, services, regles);
  if (regles.service_national_classe) {
    classes.push(...services.filter(({ motif }) => motif === SERVICE_NATIONAL));
    classes.sort(parMois);
  }
  for (const condition of regles.anticipations) {
    const servis = Math.max(
      minimum, rangDuClassement({ insalubres, classes }, condition, relevement));
    if (servis !== Infinity) {
      anticipations.push({ annees: condition.annees, servis });
    }
  }
  for (const { annees, servis } of anticipations) {
    const abaisse = ageAbaisse(annees);
    droits.push(droitA(carriere, abaisse, servis, { anticipation: annees }));
    const parent = enfants === null ? null : droitDuParent(
      parents, enfants, carriere, { sedentaires, abaisse, annees, servis }, horsCalendrier);
    if (parent !== null) {
      droits.push(parent);
    }
  }
  return lePlusTot(droits);
}

/**
 * Les droits « sans condition d'âge » que cette rédaction ouvre à l'agente : trois enfants, s'ils sont
 * là, avec ses quinze ans de services, avant la date qu'elle donne (articles 16, I, 4°, et 45, VII) ;
 * un enfant de plus d'un an invalide à 80 % (16, I, 5°).
 */
function droitsSansAge(parents, enfants, carriere) {
  if (enfants === null) {
    return [];
  }
  const aToutAge = (rang, sansAge) => ({
    sansAge, anticipation: 0, mois: DateMois.depuisRang(rang),
    age: carriere.ageAu(DateMois.depuisRang(rang + 1)),
  });
  const droits = [];
  const dernier = enfants.naissances[parents.enfants_sans_age - 1];
  const limite = parents.acquis_avant ? premierMoisDepuis(parents.acquis_avant).rang : Infinity;
  if (dernier !== undefined) {
    const reunis = Math.max(dernier.acquise, enfants.servis);
    droits.push(...(reunis < limite ? [aToutAge(reunis, "trois_enfants")] : []));
  }
  if (parents.enfant_invalide_sans_age && enfants.invalide !== null) {
    droits.push(aToutAge(Math.max(enfants.invalide.rang - 1, enfants.servis), "enfant_invalide"));
  }
  return droits;
}

/**
 * Cette ouverture, retardée au mois où l'agent a les services sans lesquels la rédaction ne lui ouvre
 * aucun droit, quinze ans avant juillet 2008, hors congé parental ; `null` s'il ne les a jamais.
 */
function auxServicesDuDroit(ouverture, { ages, parents }, agent) {
  const { carriere, siens } = agent;
  if (ages.services_du_droit === undefined) {
    return ouverture;
  }
  const servis = rangAvecSesEnfants(siens.filter(({ motif }) => motif !== CONGE_PARENTAL),
    ages.services_du_droit, joursDesNaissances(parents, agent), agent);
  if (servis === Infinity || servis <= ouverture.mois.rang) {
    return servis === Infinity ? null : ouverture;
  }
  return {
    ...ouverture, mois: DateMois.depuisRang(servis),
    age: Math.max(ouverture.age, carriere.ageAu(DateMois.depuisRang(servis + 1))),
  };
}

/**
 * Le premier de ces droits, `selon(redaction)`, qu'une rédaction donne à l'agent pendant qu'elle est
 * en vigueur, la dernière sans fin, à quelque date qu'il demande sa pension ; le droit que seule une
 * réforme ouvre naît le jour de cette réforme, et sa pension part le premier du mois.
 */
function premierDroit(regles, agent, selon) {
  for (const [rang, redaction] of regles.entries()) {
    const ouverture = auxServicesDuDroit(selon(redaction), redaction, agent);
    if (ouverture !== null && (rang === regles.length - 1
        || ouverture.mois.rang < entreeEnVigueur(regles[rang + 1]))) {
      const vigueur = entreeEnVigueur(redaction);
      return ouverture.mois.rang >= vigueur ? ouverture : {
        ...ouverture, mois: moisDe(redaction.debut),
        age: Math.max(ouverture.age, agent.carriere.ageAu(DateMois.depuisRang(vigueur))),
      };
    }
  }
  throw new Error(`${FICHE_DE_L_AGE} : aucune rédaction n'ouvre le droit de l'agent`);
}

/**
 * Le droit dont se lisent la durée requise et la décote de l'agente que cette `ouverture` dispense de
 * condition d'âge, dans ces rédactions : son `mois` est celui où s'ouvre le premier de ses droits, et
 * son `age` celui qu'elle aurait sans cette dispense, d'où se comptent l'âge de référence et les
 * trimestres qui bornent la décote (article 10, I) ; ouvert avant 2017, il ignore le calendrier des
 * parents. À la mère de trois enfants qui part depuis, ce sont ses soixante ans, ou l'âge de ses seuls
 * services, même après son départ, sauf si un autre droit, ouvert ce jour-là, se lit plus tôt (article
 * 45, VII, 2° ; circulaires de la CNIEG n° 2024/10, § 3, et 2024/15, § 4 et 7).
 */
function lectureSansAge(regles, agent, ouverture) {
  const { carriere } = agent;
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const { parents } = regles.at(-1);
  const { pensions_depuis: depuis = SANS_DATE_D_EFFET, age: retenu } = parents.annee_retenue ?? {};
  const aUnAge = (parent, horsCalendrier) => premierDroit(regles, agent, (redaction) => droitAUnAge(
    redaction, agent, parent ? enfantsRetenus(redaction.parents, agent) : null, horsCalendrier));
  const auDepart = carriere.ageAu(premierMoisDepuis(effet)) + 1e-9;
  const limite = parents.acquis_avant ? premierMoisDepuis(parents.acquis_avant).rang : -Infinity;
  const avecSesEnfants = aUnAge(true, false);
  const lus = auDepart >= avecSesEnfants.age ? [{ mois: avecSesEnfants.mois }] : [];
  for (const { sansAge, age, mois } of droitsSansAge(
    parents, enfantsRetenus(parents, agent), carriere)) {
    if (sansAge === "trois_enfants" && effet >= depuis) {
      lus.push({ mois: carriere.moisDeLAnniversaire(retenu) }, { mois: aUnAge(false, false).mois });
    } else if (auDepart >= age) {
      const ouvert = Math.max(mois.rang, ouverture.mois.rang);
      lus.push({ mois: DateMois.depuisRang(ouvert), horsCalendrier: ouvert < limite });
    }
  }
  const { mois, horsCalendrier = false } = lus.reduce(
    (tot, lu) => (lu.mois.rang < tot.mois.rang ? lu : tot), lus[0] ?? { mois: ouverture.mois });
  return { ...(horsCalendrier ? aUnAge(true, true) : avecSesEnfants), mois };
}

/**
 * L'ouverture du droit de l'agent, `null` à un autre régime : son `age`, son `mois`, l'âge des
 * `sedentaires`, d'où court sa surcote, et la `lecture`, le droit dont se lisent la durée requise et
 * la décote, le même sauf « sans condition d'âge » (`lectureSansAge`), dans les règles de ce mois
 * (`regles`). Le classement de l'emploi retiré, comme le fait le coût des avantages
 * (`avantages.NEUTRALISATIONS`), l'agent n'a que l'âge des sédentaires.
 */
export function ouvertureDuDroit(moteur, periode, carriere) {
  if (periode.regime !== REGIME) {
    return null;
  }
  const { services: siens, invalide, ailleurs } = situationDeLAgent(moteur, carriere);
  const services = periode.avantages_non_contributifs.includes("categorie_active") ? siens : [];
  const agent = { carriere, services, siens, invalide, ailleurs,
    deSesEnfants: (nombre) => anneesDesEnfants(moteur, carriere, nombre) };
  const toutes = redactions(moteur);
  const ouverture = premierDroit(toutes, agent, (redaction) => {
    const enfants = enfantsRetenus(redaction.parents, agent);
    return lePlusTot([droitAUnAge(redaction, agent, enfants, false),
      ...droitsSansAge(redaction.parents, enfants, carriere)]);
  });
  // Qui réunit les conditions avant une réforme qui le dit garde les règles d'avant (45, I ter).
  const reforme = toutes.findIndex((redaction) => redaction.ages.garde_les_droits_ouverts
    && ouverture.mois.rang < entreeEnVigueur(redaction));
  const regles = reforme < 0 ? toutes : toutes.slice(0, reforme);
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const { ages_des_sedentaires: ages } = regles.filter((redaction) => redaction.debut <= effet
    || entreeEnVigueur(redaction) <= ouverture.mois.rang).at(-1).ages;
  const lecture = ouverture.sansAge ? lectureSansAge(regles, agent, ouverture) : ouverture;
  return {
    ...ouverture,
    sedentaires: enMois(ligneA(ages, carriere.generation, Object.values(ages)[0])) / MOIS_PAR_AN,
    lecture: {
      ...lecture,
      regles: reforme < 0 ? lecture.mois : DateMois.depuisRang(
        Math.min(lecture.mois.rang, entreeEnVigueur(toutes[reforme]) - 1)),
    },
  };
}

/**
 * L'âge d'où court la surcote de l'agent, celui des services sédentaires (article 10, II), dans la
 * rédaction sous laquelle il part, ou dans celle d'avant 2025 si son droit était ouvert (circulaire
 * de la CNIEG n° 2024-04, § 2) ; `null` à un autre régime.
 */
export function ageDeLaSurcote(moteur, periode, carriere) {
  return ouvertureDuDroit(moteur, periode, carriere)?.sedentaires ?? null;
}

/** Les tables de durée requise propres à son anticipation, au mois dont elle se lit. */
export function tablesDeLaDuree(moteur, periode, carriere) {
  const ouverture = ouvertureDuDroit(moteur, periode, carriere);
  const tables = ouverture === null ? undefined
    : reglesAuDroit(moteur, FICHE_DE_LA_DUREE, ouverture.lecture.regles).table_par_anticipation;
  return tables === undefined ? [] : [tables[ouverture.lecture.anticipation]];
}

/**
 * L'âge de référence de la décote, avant les trimestres que l'année en retranche
 * (`decote_regimes_speciaux`), `null` à un autre régime : celui que la fiche fixe à
 * l'anticipation des générations qu'elle nomme, hors du parent dont les seuls enfants avancent
 * l'âge, ou l'âge d'ouverture majoré.
 */
export function ageDAnnulationDeLaDecote(moteur, periode, carriere) {
  const ouverture = ouvertureDuDroit(moteur, periode, carriere);
  if (ouverture === null) {
    return null;
  }
  const { age, anticipation, parent, regles: mois } = ouverture.lecture;
  const regles = reglesAuDroit(moteur, FICHE_DE_LA_DECOTE, mois);
  const fixe = parent && anticipation === 0 ? undefined : regles.ages_transitoires?.[anticipation];
  return fixe !== undefined && carriere.generation < fixe.nes_avant
    ? fixe.age : age + (regles.majoration_de_l_age_minimum ?? 0);
}

/**
 * L'agent que la décote n'atteint pas : l'invalide du régime, « mis en inactivité suite à une
 * invalidité », et celui dont l'incapacité permanente fait le taux de la fiche à la date d'effet
 * (article 10, I, a).
 */
export function sansDecote(moteur, regime, carriere) {
  return regime === REGIME && (situationDeLAgent(moteur, carriere).invalide !== null
    || incapaciteReconnue(carriere, moteur.fichesDatees.version(
      FICHE_DES_EXEMPTIONS, dateDEffet(carriere) ?? SANS_DATE_D_EFFET), "taux_incapacite"));
}
