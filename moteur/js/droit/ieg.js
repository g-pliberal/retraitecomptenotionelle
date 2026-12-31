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
import { SERVICES_CLASSES_DES_IEG, moisDe } from "../chronologie.js";
import { SANS_DATE_D_EFFET, dateDEffet } from "./commun.js";
import * as coordonner from "./coordonner.js";
import { CHOMAGE, incapaciteReconnue } from "./invalidite.js";
import {
  ENFANT_INVALIDE, INVALIDITE, SERVICE_NATIONAL, droitA, droitsSansAge, emploiEtConges, enfantsRetenus,
  entreeEnVigueur, etaitAuRegime, joursDesNaissances, lePlusTot, ligneA, parMois, premiereOuverture,
  presumeAvoirInterrompu,
  rangAvecSesEnfants, rangDeLaDuree, rangDeLaDureeRelevee, redactions, reglesAuDroit, servicesAilleurs,
  versionsDe,
} from "./regimes_speciaux.js";

const REGIME = "ieg";
const [ACTIFS, INSALUBRES] = SERVICES_CLASSES_DES_IEG;
export const FICHE_DE_L_AGE = "age_ouverture_ieg_actifs";
export const FICHE_DES_PARENTS = "depart_anticipe_parents_ieg";
export const FICHE_DE_LA_DUREE = "duree_requise_ieg";
export const FICHE_DE_LA_DECOTE = "age_reference_decote_ieg";
export const FICHE_DES_EXEMPTIONS = "exemptions_de_decote_ieg";
const FICHES = { ages: FICHE_DE_L_AGE, parents: FICHE_DES_PARENTS };

/**
 * Le régime sert-il l'invalidité qui dure ce mois-là ? Quand elle a commencé, l'agent y était, congés
 * et chômage indemnisé compris, ou l'avait quitté depuis un an sans prendre d'autre emploi (circulaire
 * de la CNIEG n° 2024/05, § 1), la pension partant du mois suivant (article 33).
 */
function sertLInvalidite(carriere, services, duRegime, mois) {
  const chomage = carriere.lignes.filter((ligne) => ligne.reputes_cotises_nature === CHOMAGE
    && duRegime(ligne.affiliation, ligne.annee)).flatMap((ligne) => carriere
    .tranchesDeLaLigne(ligne).map((tranche) => ({ ...tranche, motif: CHOMAGE })));
  return etaitAuRegime(carriere, [...services, ...chomage], duRegime, mois, MOIS_PAR_AN);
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
 * Le régime sert-il cette année d'invalidité ? L'agent « continuera à être considéré comme en service
 * pour l'obtention des prestations pension d'ancienneté » (annexe 3 de 1946, article 4, § 2).
 */
export function invaliditeServie(moteur, carriere) {
  const { services, duRegime } = emploiEtConges(moteur, REGIME, carriere, () => false);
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
export function situationDeLAgent(moteur, carriere) {
  const { services, duRegime } = emploiEtConges(moteur, REGIME, carriere, (ligne) => (
    coordonner.pensionDuServiceNational(moteur, carriere, ligne)?.code === REGIME));
  const sert = (mois) => sertLInvalidite(carriere, services, duRegime, mois);
  const invalide = carriere.pensionDInvalidite?.debut ?? null;
  const siens = services.filter(({ annee, motif }) => (
    motif !== INVALIDITE || sert(new DateMois(annee, 1))));
  const ailleurs = servicesAilleurs(carriere, duRegime);
  return invalide === null || !sert(invalide) ? { services: siens, invalide: null, ailleurs }
    : { services: apresLaMiseEnInvalidite(siens, invalide), invalide, ailleurs };
}

/** Les services de la « durée minimale de services » de l'agent, qui ouvrent aussi son minimum de pension. */
export const servicesDeLAgent = (moteur, carriere) => situationDeLAgent(moteur, carriere).services;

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

/**
 * Les années que ses enfants, `nombre` d'entre eux, ajoutent aux services de la mère dans la durée qui
 * ouvre sa pension : « l'agent mère de famille bénéficie des bonifications de service » (article 3, § 2,
 * de 1946), tant par enfant selon leur nombre. La caisse n'en compte plus à la pension qui prend effet
 * depuis juillet 2008 (Madame X, circulaire n° 2024/15, § 7).
 */
function anneesDesEnfants(moteur, carriere, nombre) {
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const { parents } = redactions(moteur, FICHES).filter(({ debut }) => debut <= effet).at(-1);
  return carriere.sexe !== "F" ? 0 : nombre * ligneA(parents.annees_par_enfant ?? {}, nombre, 0);
}

/**
 * Les mêmes, des enfants nés avant le mois de rang `fin`.
 */
export const anneesDesEnfantsNesAvant = (moteur, carriere, fin) => anneesDesEnfants(moteur, carriere,
  carriere.naissancesDesEnfants.filter(([, jour]) => moisDe(jour).rang < fin).length);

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
 * L'agent, tel que ses droits le lisent. Le classement de l'emploi retiré, comme le fait le coût des
 * avantages (`avantages.NEUTRALISATIONS`), ses `services` n'abaissent aucun âge.
 */
function agentDe(moteur, periode, carriere, aInterrompu) {
  const { services: siens, invalide, ailleurs } = situationDeLAgent(moteur, carriere);
  const services = periode.avantages_non_contributifs.includes("categorie_active") ? siens : [];
  return { carriere, services, siens, invalide, ailleurs, aInterrompu,
    deSesEnfants: (nombre) => anneesDesEnfants(moteur, carriere, nombre) };
}

/**
 * L'ouverture du droit de l'agent, `null` à un autre régime : son `age`, son `mois`, l'âge des
 * `sedentaires`, d'où court sa surcote, et la `lecture`, le droit dont se lisent la durée requise et
 * la décote, le même sauf « sans condition d'âge » (`lectureSansAge`), dans les règles de ce mois
 * (`regles`).
 */
export function ouvertureDuDroit(moteur, periode, carriere,
  aInterrompu = presumeAvoirInterrompu(carriere)) {
  if (periode.regime !== REGIME) {
    return null;
  }
  const agent = agentDe(moteur, periode, carriere, aInterrompu);
  const { redactions: regles, ...ouverture } = premiereOuverture(moteur, FICHES, agent, droitAUnAge);
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const { ages_des_sedentaires: ages } = regles.filter((redaction) => redaction.debut <= effet
    || entreeEnVigueur(redaction) <= ouverture.mois.rang).at(-1).ages;
  return {
    ...ouverture,
    sedentaires: enMois(ligneA(ages, carriere.generation, Object.values(ages)[0])) / MOIS_PAR_AN,
  };
}

/**
 * L'agent avait-il, `avant` cette date, l'âge que demandait à ses services la rédaction de ce jour, `ages_du` ?
 * C'est celui des « 1° et 2° du I de l'article 16 » : ses enfants n'y changent rien.
 */
export function avaitSonAge(moteur, periode, carriere, { ages_du: jour, avant }) {
  const [ages, parents] = [FICHE_DE_L_AGE, FICHE_DES_PARENTS].map(
    (fiche) => moteur.fichesDatees.regle(fiche, jour));
  const agent = agentDe(moteur, periode, carriere, presumeAvoirInterrompu(carriere));
  return droitAUnAge({ ages, parents }, agent, null).mois.rang < premierMoisDepuis(avant).rang;
}

/** Un enfant invalide à 80 % dispense-t-il l'agente, à son départ, de toute condition d'âge ? */
export function parentDUnEnfantInvalide(moteur, periode, carriere) {
  const agent = agentDe(moteur, periode, carriere, presumeAvoirInterrompu(carriere));
  const parents = moteur.fichesDatees.regle(
    FICHE_DES_PARENTS, dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  return droitsSansAge(parents, enfantsRetenus(parents, agent), carriere).some(
    ({ sansAge, mois }) => sansAge === ENFANT_INVALIDE && mois.rang < carriere.dateLiquidation.rang);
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
