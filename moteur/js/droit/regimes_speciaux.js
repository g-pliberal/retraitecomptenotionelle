/**
 * Ce que partagent les régimes spéciaux qui ouvrent le droit à des services et à des enfants, les
 * IEG (`ieg.js`), la SNCF et la RATP (`sncf_ratp.js`) : les services de l'agent datés au mois, le mois
 * où une durée est faite, les enfants que le règlement retient à la mère, le premier droit ouvert par
 * une rédaction en vigueur, et le droit dont se lisent la durée requise et la décote de qui part
 * « sans condition d'âge ». Chaque régime y apporte ses fiches et ses droits « à un âge ». Et la
 * dispense de décote de l'agent invalide ou handicapé, à l'Opéra et à la Comédie-Française.
 *
 * L'`agent` : sa `carriere` ; ses `services`, ceux de son emploi ; les `siens`, tous ceux que le
 * régime lui compte ; à part, son `serviceNational`, si une rédaction le compte aux parents ; ses
 * services `ailleurs` ; `deSesEnfants(nombre)`, les années que tant d'enfants ajoutent à ses services ;
 * et `aInterrompu`, s'il a interrompu son activité pour chacun, ce que le calcul présume de la mère et
 * d'elle seule (`presumeAvoirInterrompu`).
 */

import { DateMois, MOIS_PAR_AN, premierMoisDepuis, enMois } from "../calendrier.js";
import { moisDeLaDuree } from "../carriere.js";
import { moisDe } from "../chronologie.js";
import { SANS_DATE_D_EFFET, dateDEffet } from "./commun.js";
import * as coordonner from "./coordonner.js";
import { incapaciteReconnue } from "./invalidite.js";

export const CONGE_PARENTAL = "education_enfant";
export const INVALIDITE = "invalidite";
export const SERVICE_NATIONAL = "service_militaire";
/** Le motif du droit « sans condition d'âge » du parent d'un enfant invalide à 80 %. */
export const ENFANT_INVALIDE = "enfant_invalide";
/** Ce qui dispense de la décote, avec l'invalidité (`dispenseDeDecote`). */
export const HANDICAP = "handicap";
export const FICHE_DES_DISPENSES = "exemptions_de_decote_regimes_speciaux";

/** Le parent présumé avoir interrompu son activité pour chaque enfant : la mère. */
export const presumeAvoirInterrompu = ({ sexe }) => sexe === "F";

/** Les rédactions d'une fiche, de la plus ancienne à la plus récente. */
export const versionsDe = (moteur, fiche) => moteur.fichesDatees.fiches()[fiche].versions;

/**
 * Les rédactions de l'ouverture du droit, de la plus ancienne à la plus récente, coupées où change
 * l'une de ces deux fiches, celle de l'âge des services (`ages`) ou celle des parents (`parents`) : la
 * première a pour `debut` "".
 */
export function redactions(moteur, { ages, parents }) {
  const fiches = [ages, parents].map((fiche) => versionsDe(moteur, fiche));
  const debutDe = ({ bornes }) => bornes["liquidation.date_effet"][0] ?? "";
  const debuts = [...new Set(fiches.flat().map(debutDe))].sort();
  return debuts.map((debut) => {
    const [deLAge, desParents] = fiches.map(
      (versions) => versions.filter((version) => debutDe(version) <= debut).at(-1).parametres);
    return { debut, ages: deLAge, parents: desParents };
  });
}

/** Le premier mois où cette rédaction s'applique, son rang ; aucun à la première. */
export const entreeEnVigueur = ({ debut }) => (
  debut === "" ? -Infinity : premierMoisDepuis(debut).rang);

/** Les paramètres d'une fiche au mois où le droit s'ouvre. */
export function reglesAuDroit(moteur, fiche, { annee, mois }) {
  const jour = `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`;
  return moteur.fichesDatees.versionAuxDates(fiche, { ouverture_du_droit: jour }).parametres;
}

export const parMois = (a, b) => a.annee - b.annee || a.debut - b.debut;

/**
 * Le rang du mois où s'achèvent ces tranches, celles qui commencent avant `rang`, et lui au plus. Un
 * congé ou un chômage (`motif`) n'y prolonge que ce qu'il suit d'un an au plus.
 */
export function finAvant(rang, tranches) {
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
export const servicesAilleurs = (carriere, duRegime) => carriere
  .tranchesDeService((statut, annee) => !duRegime(statut, annee))
  .map((tranche) => carriere.auxTrimestresDuReleve(tranche));

/**
 * L'emploi de l'agent à ce `regime`, ses congés et son invalidité, tranche par tranche, dans l'ordre
 * des mois, avec l'année de service national que `prendLeService(ligne)` retient. Un congé se place
 * après les mois travaillés de son année ; `options`, celles de `coordonner.periodesSansEmploi`.
 * Avec eux, les `emplois` seuls, que le relevé n'a pas réduits, les années `enPoste`, et
 * `duRegime(statut, annee)`, si ce statut est alors au régime.
 */
export function emploiEtConges(moteur, regime, carriere, prendLeService, options = {}) {
  const { services: emplois, regimesDuStatut } = coordonner.servicesDeLaPension(
    moteur, regime, carriere);
  const duRegime = (statut, annee) => regimesDuStatut(statut, annee).includes(regime);
  const travailles = emplois.map((tranche) => carriere.auxTrimestresDuReleve(tranche));
  const auRegime = ({ affiliation, annee }) => duRegime(affiliation, annee);
  const enPoste = coordonner.anneesEnPoste(carriere, travailles, auRegime);
  const conges = coordonner.periodesSansEmploi(carriere, travailles, (ligne) => enPoste.has(ligne)
    || (ligne.type_periode === INVALIDITE && auRegime(ligne))
    || (ligne.type_periode === SERVICE_NATIONAL && prendLeService(ligne)), options);
  return {
    duRegime,
    emplois,
    enPoste,
    services: [...travailles, ...conges.filter(({ mois }) => mois > 0)].sort(parMois),
  };
}

/**
 * Quand a commencé l'invalidité qui dure ce `mois`, l'agent était-il au régime dont voici ses
 * `services`, congés compris, ou l'avait-il quitté depuis `delai` mois au plus sans prendre d'autre
 * emploi ?
 */
export function etaitAuRegime(carriere, services, duRegime, mois, delai = 0) {
  const enInvalidite = (annee) => carriere.lignesDe(annee)
    .some((ligne) => ligne.type_periode === INVALIDITE);
  let debut = mois;
  while (enInvalidite(debut.annee - 1)) {
    debut = new DateMois(debut.annee - 1, 1);
  }
  const fin = finAvant(debut.rang, services.filter(({ motif }) => motif !== INVALIDITE));
  return fin >= debut.rang - delai
    && fin >= finAvant(debut.rang, servicesAilleurs(carriere, duRegime));
}

/**
 * Ce qui dispense l'agent de la décote de ce régime, à l'Opéra et à la Comédie-Française : `INVALIDITE`,
 * s'il y a été « mis en inactivité suite à une invalidité » ; `HANDICAP`, si son incapacité permanente
 * fait le taux de la fiche à la date d'effet ; `null`, rien.
 */
export function dispenseDeDecote(moteur, regime, carriere) {
  const version = moteur.fichesDatees.version(
    FICHE_DES_DISPENSES, dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  if (!version.parametres.regimes.includes(regime)) {
    return null;
  }
  const invalide = carriere.pensionDInvalidite?.debut ?? null;
  if (invalide !== null) {
    const { services, duRegime } = emploiEtConges(moteur, regime, carriere, () => false);
    if (etaitAuRegime(carriere, services, duRegime, invalide)) {
      return INVALIDITE;
    }
  }
  return incapaciteReconnue(carriere, version, "taux_incapacite") ? HANDICAP : null;
}

/** La ligne de cette table qui vaut à ce rang, année ou génération ; sans elle, `avant`. */
export function ligneA(table, rang, avant) {
  const debut = Object.keys(table).map(Number).filter((d) => d <= rang).sort((a, b) => a - b).at(-1);
  return debut === undefined ? avant : table[debut];
}

/** Le rang du mois où ces services font tant d'`annees` ; l'infini s'ils n'y arrivent pas. */
export const rangDeLaDuree = (services, annees) => (
  moisDeLaDuree(services, annees)?.rang ?? Infinity);

/**
 * Les mois dont la durée `base` est « relevée », selon l'année où l'agent la fait, `faites(annees)`
 * donnant le rang du mois où il a tant d'années (IEG, annexe 3, article 45, V, 4° à 9° ; SNCF,
 * article 37-1, I ; RATP, article 51-1, IV) : la hausse entière à qui ne la fait jamais.
 */
export function relevementDeLaDuree(base, relevement, faites) {
  const rang = faites(base);
  return rang === Infinity ? Math.max(0, ...Object.values(relevement))
    : ligneA(relevement, DateMois.depuisRang(rang).annee, 0);
}

/** Le rang du mois où cette durée, ainsi relevée, est faite. */
export const rangDeLaDureeRelevee = (base, relevement, faites) => (
  faites(base + relevementDeLaDuree(base, relevement, faites) / MOIS_PAR_AN));

/** Le plus précoce de ces droits ; au même âge, celui de la plus forte anticipation, puis du mois. */
export const lePlusTot = (droits) => droits.reduce((retenu, droit) => {
  const ecart = enMois(droit.age) - enMois(retenu.age)
    || (retenu.anticipation ?? 0) - (droit.anticipation ?? 0)
    || droit.mois.rang - retenu.mois.rang;
  return ecart < 0 ? droit : retenu;
});

/**
 * Le droit qui s'ouvre à cet `age`, ou au mois, de rang `servis`, qui achève les autres conditions :
 * l'`age` au premier du mois suivant, et le `mois` où tout est réuni.
 */
export const droitA = (carriere, age, servis, reste) => ({
  ...reste,
  age: Math.max(age, carriere.ageAu(DateMois.depuisRang(servis + 1))),
  mois: DateMois.depuisRang(Math.max(carriere.moisDeLAnniversaire(age).rang, servis)),
});

/** Ce mois est-il dans l'une de ces tranches ? */
export const dansLes = (tranches, { rang }) => tranches.some(({ annee, debut, mois }) => {
  const du = new DateMois(annee, debut).rang;
  return du <= rang && rang < du + mois;
});

/**
 * Le mois où la mère a interrompu son activité, pour l'enfant né ce `jour`, le temps que la rédaction
 * demande, « de date à date », au plus tôt depuis la semaine qu'elle nomme avant la naissance (IEG,
 * annexe 3, article 13, I, et circulaire de la CNIEG n° 2024/08, § 2 et 6 ; SNCF, article 3, II ; RATP,
 * article 6) ; celui de la naissance si elle ne demande rien. Commencée un premier du mois,
 * l'interruption s'achève avec un mois ; sinon, dans celui d'après, à son dernier jour au plus tard, en
 * février.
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
 * Les naissances que les départs des parents retiennent, avant la fin des services au régime — la
 * « cessation d'activité » aux IEG, celle des « fonctions » à la SNCF —, sauf si la rédaction prend
 * aussi celles d'après (`nes_apres_les_services`) ; quand l'interruption doit être celle « des services
 * effectués » au régime (`au_regime`), hors celles où la mère travaillait ailleurs (IEG, article 13).
 */
function naissancesRetenues(parents, { siens, ailleurs }) {
  const fin = parents.nes_apres_les_services ? Infinity : finAvant(Infinity, siens);
  return (jour) => {
    const ne = moisDe(jour);
    return ne.rang < fin && (!parents.interruption?.au_regime || dansLes(siens, ne)
      || !dansLes(ailleurs, ne));
  };
}

/** Les jours où sont nés les enfants que cette rédaction retient à l'agente, dans l'ordre. */
export const joursDesNaissances = (parents, agent) => agent.carriere.naissancesDesEnfants
  .map(([, jour]) => jour).filter(naissancesRetenues(parents, agent)).sort();

/**
 * Le rang du mois où ces `services` font tant d'`annees`, avec celles des enfants déjà nés, ceux de ces
 * `naissances` ; l'infini s'ils n'y arrivent pas.
 */
export const rangAvecSesEnfants = (services, annees, naissances, { deSesEnfants }) => Math.min(
  ...[null, ...naissances].map((jour, nombre) => Math.max(
    rangDeLaDuree(services, annees - deSesEnfants(nombre)), jour === null ? 0 : moisDe(jour).rang)));

/**
 * Les enfants que cette rédaction retient à l'agente : leurs `naissances`, le jour de chacune et le
 * rang du mois où l'interruption d'activité en est `acquise`, le mois où l'un d'eux est `invalide`, et
 * le rang du mois où elle a les quinze ans de services qu'ils demandent (`servis`), avec son service
 * national si la rédaction le compte ; `null` sans ces services, ou à qui n'a pas interrompu son
 * activité pour chaque enfant ; aux règlements qui ne le demandent pas, d'avant 2008, c'est un droit des
 * femmes.
 */
export function enfantsRetenus(parents, agent) {
  const { carriere, siens, serviceNational, aInterrompu } = agent;
  const beneficie = parents.interruption ? aInterrompu : carriere.sexe === "F";
  if (parents.beneficiaire === "mere" && !beneficie) {
    return null;
  }
  const jours = joursDesNaissances(parents, agent);
  const services = parents.service_national ? [...serviceNational, ...siens].sort(parMois) : siens;
  const servis = rangAvecSesEnfants(services, parents.duree_minimale_de_services, jours, agent);
  return servis === Infinity ? null : {
    servis,
    naissances: jours.map((jour) => ({
      jour, acquise: moisDeLInterruption(jour, parents.interruption).rang })),
    invalide: carriere.enfantInvalideParmi(naissancesRetenues(parents, agent)),
  };
}

/** La date avant laquelle doivent être réunies les conditions que la réforme de 2011 éteint. */
const limiteDesParents = ({ acquis_avant: limite }, sansElle) => (
  limite ? premierMoisDepuis(limite).rang : sansElle);

/**
 * Les droits « sans condition d'âge » que cette rédaction ouvre à l'agente : trois enfants, s'ils sont
 * là, avec ses quinze ans de services, avant la date qu'elle donne (IEG, articles 16, I, 4°, et 45, VII ;
 * SNCF, articles 3, II, et 37-1, III ; RATP, articles 6 et 51-1, I) ; un enfant de plus d'un an invalide
 * à 80 %, sans date.
 */
export function droitsSansAge(parents, enfants, carriere) {
  if (enfants === null) {
    return [];
  }
  const aToutAge = (rang, sansAge) => ({
    sansAge, anticipation: 0, mois: DateMois.depuisRang(rang),
    age: carriere.ageAu(DateMois.depuisRang(rang + 1)),
  });
  const droits = [];
  const dernier = enfants.naissances[parents.enfants_sans_age - 1];
  if (dernier !== undefined) {
    const reunis = Math.max(dernier.acquise, enfants.servis);
    droits.push(...(reunis < limiteDesParents(parents, Infinity)
      ? [aToutAge(reunis, "trois_enfants")] : []));
  }
  if (parents.enfant_invalide_sans_age && enfants.invalide !== null) {
    droits.push(aToutAge(Math.max(enfants.invalide.rang - 1, enfants.servis), ENFANT_INVALIDE));
  }
  return droits;
}

/**
 * Cette ouverture, retardée au mois où l'agent a les services sans lesquels la rédaction ne lui ouvre
 * aucun droit, hors congé parental ; `null` s'il ne les a jamais. L'agent mis en `reforme` n'en doit pas.
 */
function auxServicesDuDroit(ouverture, { ages, parents }, agent) {
  const { carriere, siens, reforme = false } = agent;
  if (ages.services_du_droit === undefined || reforme) {
    return ouverture;
  }
  const servis = rangAvecSesEnfants(siens.filter(({ motif }) => motif !== CONGE_PARENTAL),
    ages.services_du_droit, joursDesNaissances(parents, agent), agent);
  if (servis === Infinity || servis < ouverture.mois.rang) {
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
 * réforme ouvre naît le jour de cette réforme, et sa pension part le premier du mois. À qui n'a pas
 * les services qu'un droit demande, ce que la dernière rédaction lui ouvrirait avec eux.
 */
function premierDroit(regles, agent, selon) {
  for (const [rang, redaction] of regles.entries()) {
    const derniere = rang === regles.length - 1;
    const droit = selon(redaction);
    const ouverture = auxServicesDuDroit(droit, redaction, agent) ?? (derniere ? droit : null);
    if (ouverture !== null && (derniere
        || ouverture.mois.rang < entreeEnVigueur(regles[rang + 1]))) {
      const vigueur = entreeEnVigueur(redaction);
      return ouverture.mois.rang >= vigueur ? ouverture : {
        ...ouverture, mois: moisDe(redaction.debut),
        age: Math.max(ouverture.age, agent.carriere.ageAu(DateMois.depuisRang(vigueur))),
      };
    }
  }
  throw new Error("aucune rédaction de l'ouverture du droit");
}

/**
 * Le droit dont se lisent la durée requise et la décote de l'agente que cette `ouverture` dispense de
 * condition d'âge, dans ces rédactions : son `mois` est celui où s'ouvre le premier de ses droits, et
 * son `age` celui qu'elle aurait sans cette dispense, d'où se comptent l'âge de référence et les
 * trimestres qui bornent la décote (IEG, article 10, I ; SNCF, article 13, I ; RATP, article 24, I) ;
 * ouvert avant 2017, il ignore le calendrier des parents. À la mère de trois enfants qui part depuis,
 * c'est l'âge que la rédaction nomme, soixante ans ou cinquante-cinq, ou celui de son emploi, `duSeulEmploi`,
 * même après son départ, sauf si un autre droit, ouvert ce jour-là, se lit plus tôt (IEG, article 45,
 * VII, 2°, et circulaires de la CNIEG n° 2024/10, § 3, et 2024/15, § 4 et 7 ; SNCF, article 37-1, III,
 * 2° ; RATP, article 51-1, I, 2°). Une rédaction postérieure à sa pension n'y change rien, et l'agente
 * garde le droit qu'une plus ancienne lui a ouvert et que celle du jour ne lui donne plus.
 */
function lectureSansAge(toutes, agent, ouverture, droitAUnAge) {
  const { carriere } = agent;
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const servie = Math.max(premierMoisDepuis(effet).rang, ouverture.mois.rang + 1);
  const regles = toutes.filter((redaction) => entreeEnVigueur(redaction) <= servie);
  const { parents } = regles.at(-1);
  const { pensions_depuis: depuis = SANS_DATE_D_EFFET, age: retenu } = parents.annee_retenue ?? {};
  const aUnAge = (horsCalendrier) => premierDroit(regles, agent, (redaction) => droitAUnAge(
    redaction, agent, enfantsRetenus(redaction.parents, agent), horsCalendrier));
  const deSonEmploi = () => premierDroit(regles, agent, (redaction) => droitAUnAge(
    redaction, { ...agent, duSeulEmploi: true }, null, false));
  const auDepart = carriere.ageAu(premierMoisDepuis(effet)) + 1e-9;
  const limite = limiteDesParents(parents, -Infinity);
  const avecSesEnfants = aUnAge(false);
  const lus = auDepart >= avecSesEnfants.age ? [{ mois: avecSesEnfants.mois }] : [];
  for (const { sansAge, age, mois } of [
    ...droitsSansAge(parents, enfantsRetenus(parents, agent), carriere), ouverture]) {
    if (sansAge === "trois_enfants" && effet >= depuis) {
      lus.push({ mois: carriere.moisDeLAnniversaire(retenu) }, { mois: deSonEmploi().mois });
    } else if (auDepart >= age) {
      const ouvert = Math.max(mois.rang, ouverture.mois.rang);
      lus.push({ mois: DateMois.depuisRang(ouvert), horsCalendrier: ouvert < limite });
    }
  }
  const { mois, horsCalendrier = false } = lus.reduce(
    (tot, lu) => (lu.mois.rang < tot.mois.rang ? lu : tot), lus[0] ?? { mois: ouverture.mois });
  return { ...(horsCalendrier ? aUnAge(true) : avecSesEnfants), mois };
}

/**
 * L'ouverture du droit de l'agent, dans les rédactions de ces `fiches` : son `age`, son `mois`, et la
 * `lecture`, le droit dont se lisent la durée requise et la décote, le même sauf « sans condition
 * d'âge » (`lectureSansAge`), dans les règles de ce mois (`regles`) ; et les `redactions` qui valent
 * pour lui, qui réunit les conditions avant une réforme qui le dit (`garde_les_droits_ouverts`) gardant
 * les règles d'avant. `droitAUnAge(redaction, agent, enfants, horsCalendrier)` est le premier droit que
 * la rédaction ouvre à un âge : sans `enfants`, celui des seuls services ; `horsCalendrier`, l'âge que
 * les parents avaient avant que la réforme de 2011 l'éteigne.
 */
export function premiereOuverture(moteur, fiches, agent, droitAUnAge) {
  const toutes = redactions(moteur, fiches);
  const ouverture = premierDroit(toutes, agent, (redaction) => {
    const enfants = enfantsRetenus(redaction.parents, agent);
    return lePlusTot([droitAUnAge(redaction, agent, enfants, false),
      ...droitsSansAge(redaction.parents, enfants, agent.carriere)]);
  });
  const reforme = toutes.findIndex((redaction) => redaction.ages.garde_les_droits_ouverts
    && ouverture.mois.rang < entreeEnVigueur(redaction));
  const regles = reforme < 0 ? toutes : toutes.slice(0, reforme);
  const lecture = ouverture.sansAge
    ? lectureSansAge(regles, agent, ouverture, droitAUnAge) : ouverture;
  return {
    ...ouverture,
    redactions: regles,
    lecture: {
      ...lecture,
      regles: reforme < 0 ? lecture.mois : DateMois.depuisRang(
        Math.min(lecture.mois.rang, entreeEnVigueur(toutes[reforme]) - 1)),
    },
  };
}
