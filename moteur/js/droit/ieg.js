/**
 * L'âge de l'agent des industries électriques et gazières selon ses services. Ses « services
 * effectifs actifs, insalubres et militaires » abaissent d'un an à cinq ans l'âge des services
 * sédentaires (annexe 3 du statut national, articles 16, I, et 45, V ; fiche
 * `age_ouverture_ieg_actifs`). De cette ANTICIPATION, zéro sans elle, suivent la durée
 * d'assurance requise (articles 9 et 45, I à I ter ; `duree_requise_ieg`), l'âge où la décote
 * s'annule (articles 10, I, et 45, II ; `age_reference_decote_ieg`) et, avant 2008, l'âge où il
 * est mis d'office à la retraite (`limite_age_ieg`).
 */

import { DateMois, MOIS_PAR_AN, enMois, premierMoisDepuis } from "../calendrier.js";
import { moisDeLaDuree } from "../carriere.js";
import { SERVICES_CLASSES_DES_IEG } from "../chronologie.js";
import { SANS_DATE_D_EFFET, dateDEffet } from "./commun.js";
import * as coordonner from "./coordonner.js";
import { CHOMAGE, incapaciteReconnue } from "./invalidite.js";

const REGIME = "ieg";
const [ACTIFS, INSALUBRES] = SERVICES_CLASSES_DES_IEG;
const SERVICE_NATIONAL = "service_militaire";
const CONGE_PARENTAL = "education_enfant";
const INVALIDITE = "invalidite";
export const FICHE_DE_L_AGE = "age_ouverture_ieg_actifs";
export const FICHE_DE_LA_DUREE = "duree_requise_ieg";
export const FICHE_DE_LA_DECOTE = "age_reference_decote_ieg";
export const FICHE_DES_EXEMPTIONS = "exemptions_de_decote_ieg";

/** Les rédactions de l'âge, de la plus ancienne à la plus récente. */
const versionsDeLAge = (moteur) => moteur.fichesDatees.fiches()[FICHE_DE_L_AGE].versions;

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
  const ailleurs = carriere.tranchesDeService((statut, annee) => !duRegime(statut, annee))
    .map((tranche) => carriere.auxTrimestresDuReleve(tranche));
  return fin >= debut.rang - MOIS_PAR_AN && fin >= finAvant(debut.rang, ailleurs);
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
 * 2025/02). Et `invalide`, le mois où commence la pension d'invalidité que le régime sert à l'agent
 * (article 31), `null` sans elle.
 */
function situationDeLAgent(moteur, carriere) {
  const { services, duRegime } = emploiEtConges(moteur, carriere, (ligne) => (
    coordonner.pensionDuServiceNational(moteur, carriere, ligne)?.code === REGIME));
  const sert = (mois) => sertLInvalidite(carriere, services, duRegime, mois);
  const invalide = carriere.pensionDInvalidite?.debut ?? null;
  const siens = services.filter(({ annee, motif }) => (
    motif !== INVALIDITE || sert(new DateMois(annee, 1))));
  return invalide === null || !sert(invalide) ? { services: siens, invalide: null }
    : { services: apresLaMiseEnInvalidite(siens, invalide), invalide };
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

/**
 * Le mois où ces services font la durée `base`, « relevée » des mois que la table donne à l'année
 * où ils l'atteignent (article 45, V, 4° à 9°) ; `null` s'ils n'y arrivent pas.
 */
function moisDeLaDureeRelevee(services, base, relevement) {
  const atteinte = moisDeLaDuree(services, base);
  const mois = atteinte === null ? 0 : ligneA(relevement, atteinte.annee, 0);
  return mois > 0 ? moisDeLaDuree(services, base + mois / MOIS_PAR_AN) : atteinte;
}

/**
 * Le premier mois où ces services classés font les années que la condition demande, relevées de même,
 * ou les insalubres les leurs ; `null` si ni les uns ni les autres n'y arrivent.
 */
function moisDuClassement({ insalubres, classes }, condition, relevement) {
  const reunis = [
    moisDeLaDureeRelevee(classes, condition.services_classes, relevement),
    condition.services_insalubres ? moisDeLaDuree(insalubres, condition.services_insalubres) : null,
  ].filter((mois) => mois !== null).map(({ rang }) => rang);
  return reunis.length === 0 ? null : DateMois.depuisRang(Math.min(...reunis));
}

/**
 * Le mois où l'agent a les services classés que demande sa mise en inactivité d'office, avant 2007 :
 * des services « civils » (circulaire PERS 70 du 21 mai 1952), l'année d'appel à part.
 */
export function moisDesServicesClasses(moteur, carriere, condition) {
  const [{ parametres }] = versionsDeLAge(moteur);
  const { services } = situationDeLAgent(moteur, carriere);
  return moisDuClassement(servicesClasses(carriere, services, parametres), condition, {});
}

/**
 * L'ouverture du droit selon une rédaction de l'annexe : l'`age`, le `mois` où ses conditions sont
 * réunies et les années d'`anticipation` de celle qui l'ouvre « au plus tôt », la plus forte à
 * égalité (circulaire de la CNIEG n° 2024/15, § 1) ; et l'âge des `sedentaires`. Chacune veut l'âge
 * que les sédentaires nés autant d'années plus tôt ont eu, moins ces années, ses services classés
 * et la durée minimale de services. L'`invalide` du régime, depuis ce mois-là, a aussi son âge
 * (article 16, I, 7° bis).
 */
function ouvertureSelon(regles, carriere, services, invalide) {
  const ages = regles.ages_des_sedentaires;
  // La fiche écrit soixante ans et quatre mois 60,33.
  const ageAbaisse = (annees) => enMois(ligneA(
    ages, carriere.generation - annees, Object.values(ages)[0])) / MOIS_PAR_AN - annees;
  const sedentaires = ageAbaisse(0);
  let retenue = {
    sedentaires, age: sedentaires, mois: carriere.moisDeLAnniversaire(sedentaires), anticipation: 0,
  };
  if (invalide !== null && regles.age_de_l_invalide) {
    const age = Math.max(regles.age_de_l_invalide, carriere.ageAu(invalide));
    if (age < sedentaires) {
      retenue = { ...retenue, age, mois: carriere.moisDeLAnniversaire(age) };
    }
  }
  const minimum = moisDeLaDureeRelevee(
    services, regles.duree_minimale_de_services, regles.relevement_en_mois);
  if (minimum === null) {
    return retenue;
  }
  const { insalubres, classes } = servicesClasses(carriere, services, regles);
  if (regles.service_national_classe) {
    classes.push(...services.filter(({ motif }) => motif === SERVICE_NATIONAL));
    classes.sort(parMois);
  }
  for (const condition of regles.anticipations) {
    const classement = moisDuClassement(
      { insalubres, classes }, condition, regles.relevement_en_mois);
    if (classement === null) {
      continue;
    }
    const servis = Math.max(minimum.rang, classement.rang);
    const abaisse = ageAbaisse(condition.annees);
    const age = Math.max(abaisse, carriere.ageAu(DateMois.depuisRang(servis + 1)));
    const ecart = enMois(age) - enMois(retenue.age);
    if (ecart < 0 || (ecart === 0 && condition.annees > retenue.anticipation)) {
      retenue = {
        sedentaires, age, anticipation: condition.annees,
        mois: DateMois.depuisRang(Math.max(carriere.moisDeLAnniversaire(abaisse).rang, servis)),
      };
    }
  }
  return retenue;
}

/**
 * Cette ouverture, retardée au mois où l'agent a les services sans lesquels la rédaction ne lui ouvre
 * aucun droit, quinze ans avant juillet 2008, hors congé parental ; `null` s'il ne les a jamais.
 */
function auxServicesDuDroit(ouverture, { services_du_droit: annees }, carriere, services) {
  const servis = annees === undefined ? ouverture.mois
    : moisDeLaDuree(services.filter(({ motif }) => motif !== CONGE_PARENTAL), annees);
  return servis === null || servis.rang <= ouverture.mois.rang ? servis && ouverture : {
    ...ouverture, mois: servis,
    age: Math.max(ouverture.age, carriere.ageAu(servis.plusMois(1))),
  };
}

/**
 * L'ouverture du droit de l'agent, `null` à un autre régime : la première qu'une rédaction lui donne
 * pendant qu'elle est en vigueur (`ouvertureSelon`), à quelque date qu'il demande sa pension ; le
 * droit que seule une réforme ouvre ne la précède pas. Le classement de l'emploi retiré, comme le
 * fait le coût des avantages (`avantages.NEUTRALISATIONS`), l'agent n'a que l'âge des sédentaires.
 */
export function ouvertureDuDroit(moteur, periode, carriere) {
  if (periode.regime !== REGIME) {
    return null;
  }
  const { services: siens, invalide } = situationDeLAgent(moteur, carriere);
  const services = periode.avantages_non_contributifs.includes("categorie_active") ? siens : [];
  for (const { bornes, parametres } of versionsDeLAge(moteur)) {
    const [debut, fin] = bornes["liquidation.date_effet"];
    const ouverture = auxServicesDuDroit(
      ouvertureSelon(parametres, carriere, services, invalide), parametres, carriere, siens);
    if (ouverture !== null
        && (fin === null || ouverture.mois.rang < premierMoisDepuis(fin).rang)) {
      const vigueur = debut === null ? ouverture.mois : premierMoisDepuis(debut);
      return ouverture.mois.rang >= vigueur.rang ? ouverture : {
        ...ouverture, mois: vigueur, age: Math.max(ouverture.age, carriere.ageAu(vigueur)),
      };
    }
  }
  throw new Error(`${FICHE_DE_L_AGE} : aucune rédaction n'ouvre le droit de l'agent`);
}

/**
 * L'âge d'où court la surcote de l'agent, celui des services sédentaires dans la rédaction sous
 * laquelle son droit s'ouvre (article 10, II ; circulaire de la CNIEG n° 2024-04, § 2) ; `null` à
 * un autre régime.
 */
export function ageDeLaSurcote(moteur, periode, carriere) {
  return ouvertureDuDroit(moteur, periode, carriere)?.sedentaires ?? null;
}

/** Les tables de durée requise propres à son anticipation, au mois où son droit s'ouvre. */
export function tablesDeLaDuree(moteur, periode, carriere) {
  const ouverture = ouvertureDuDroit(moteur, periode, carriere);
  const tables = ouverture === null ? undefined
    : reglesAuDroit(moteur, FICHE_DE_LA_DUREE, ouverture.mois).table_par_anticipation;
  return tables === undefined ? [] : [tables[ouverture.anticipation]];
}

/**
 * L'âge de référence de la décote, avant les trimestres que l'année en retranche
 * (`decote_regimes_speciaux`), `null` à un autre régime : celui que la fiche fixe à
 * l'anticipation des générations qu'elle nomme, ou l'âge d'ouverture majoré.
 */
export function ageDAnnulationDeLaDecote(moteur, periode, carriere) {
  const ouverture = ouvertureDuDroit(moteur, periode, carriere);
  if (ouverture === null) {
    return null;
  }
  const regles = reglesAuDroit(moteur, FICHE_DE_LA_DECOTE, ouverture.mois);
  const fixe = regles.ages_transitoires?.[ouverture.anticipation];
  return fixe !== undefined && carriere.generation < fixe.nes_avant
    ? fixe.age : ouverture.age + (regles.majoration_de_l_age_minimum ?? 0);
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
