/**
 * Ce que les étapes du droit partagent avec la liquidation : la dernière
 * année d'un régime, la période qui liquide une pension à sa date d'effet,
 * la date d'effet d'une demande, ce qu'est une année
 * cotisée, les parts de la majoration pour enfants à une date, et de qui
 * est l'âge légal qu'une règle lit : l'assuré, ou le conjoint survivant.
 */

import { DateMois, MOIS_PAR_AN, origineDesAges } from "../calendrier.js";
import { Fiabilite } from "../serie.js";

/**
 * Les complémentaires que leurs statuts font demander à leur âge, sans la
 * base : elles forment une unité à elles. La CRPNPAC, ses deux tranches,
 * « dès lors qu'il réunit [...] 1° Avoir atteint l'âge de cinquante ans »
 * (R. 426-11 du code de l'aviation civile). La CAVOM, la CARPIMKO et la
 * CPRN, chacune à l'âge de ses statuts, avant la base ou après. La CARCOM,
 * celle des ouvriers mineurs, à soixante ans quand la pension des mines part
 * à cinquante ou cinquante-cinq (décision A du 29 novembre 2026 : accord du
 * 17 novembre 2017, article 85, 1 ; reprise de 1971). L'Ircantec n'en est pas : elle suit la base,
 * mais la devance quand celle-ci n'ouvre pas encore
 * (`ouvrir.ageAuPlusTotSansLaBase`, `departs.departsEtDemandes`).
 */
export const SANS_LEUR_BASE = new Set(["carpv_complementaire", "cavec_complementaire",
  "cavom_complementaire", "carpimko_complementaire", "cprn_complementaire", "cprn_section_b",
  "cprn_colmar_metz", "crpnpac", "crpnpac_tranche_2", "carcom"]);

/** La fiche des coefficients d'anticipation de l'Ircantec (article 16). */
export const FICHE_DES_COEFFICIENTS_IRCANTEC = "coefficient_anticipation_ircantec";

/** La fiche dont les versions disent ce qui exonère des coefficients
 * d'anticipation de l'Agirc et de l'Arrco, et l'anticipation sans la base. */
export const FICHE_DES_COEFFICIENTS_AGIRC_ARRCO = "coefficients_anticipation_agirc_arrco";

/**
 * La majoration de l'Agirc-Arrco pour enfants nés ou élevés : ses versions disent quels
 * enfants compte chaque point (`enfantsDesPoints`, à l'acquisition) et sur quels droits
 * elle se calcule (`regimesSansAnticipation`, une fois les pensions servies).
 */
export const FICHE_DES_ENFANTS_NES_OU_ELEVES = "majoration_enfants_agirc_arrco";

/** Le régime de chaque pension d'avant 1973 des artisans et des commerçants. */
export const DROITS_D_AVANT_1973 = new Map([
  ["cancava", "cancava_avant_1973"], ["organic", "organic_avant_1973"]]);

/**
 * Dernière année pour laquelle le régime a des paramètres : celle où finit sa
 * dernière ligne de cotisation, 2100 au plus.
 */
export function derniereAnnee(regime) {
  if (regime.cotisation.length === 0) {
    return 2100;
  }
  const annees = regime.cotisation.map((ligne) => (ligne.au === null ? 9999 : ligne.au));
  return Math.min(Math.max(...annees), 2100);
}

/**
 * Les paramètres de `regime` qui liquident une pension prenant effet le 1er
 * du mois `date` : la ligne de liquidation en vigueur ce jour-là, au jour
 * quand un texte coupe l'année (`Regime.aLaDate`) ; après la dernière année du
 * régime, celle qui l'est au dernier mois de cette année. `null` quand aucune
 * ne la couvre.
 */
export function periodeDeLiquidation(regime, date) {
  return regime.aLaDate(jourDeLiquidation(regime, date));
}

/** Le premier jour du mois `date`, AAAA-MM-01. */
export function premierJour(date) {
  return `${String(date.annee).padStart(4, "0")}-${String(date.mois).padStart(2, "0")}-01`;
}

/**
 * Le mois où le régime sert une pension que le modèle présume au 1er du mois
 * `date` : ce mois, ou le premier du trimestre civil qui commence ce jour-là
 * ou après, quand la période qui la liquide la reporte « au premier jour du
 * trimestre civil qui suit » la demande (`effet_au_trimestre_civil`, [début,
 * fin) des dates présumées). Le premier du mois présumé suit déjà le mois de
 * la demande. C'est à ce mois que se lit la règle qui ouvre le droit : la
 * pension que l'avocat demande en octobre 2003 commence en 2004, sous la loi
 * de 2003. Voir `_au_trimestre_civil` dans le Python.
 */
export function auTrimestreCivil(moteur, code, date) {
  const periode = moteur.catalogue.contient(code)
    ? periodeDeLiquidation(moteur.catalogue.obtenir(code), date)
    : null;
  const plage = periode === null ? null : (periode.effet_au_trimestre_civil ?? null);
  if (plage === null) {
    return date;
  }
  const jour = premierJour(date);
  if (jour < plage[0] || (plage[1] !== null && jour >= plage[1])) {
    return date;
  }
  return date.plusMois((3 - ((date.mois - 1) % 3)) % 3);
}

/**
 * Ce régime porte-t-il à ses comptes, pour une pension prise à cette date, le salaire que la CNAF
 * cotise pour le parent au foyer (L. 381-1) ?
 */
export function porteLesParentsAuFoyer(moteur, code, date) {
  return moteur.catalogue.contient(code) && Boolean(
    periodeDeLiquidation(moteur.catalogue.obtenir(code), date)
      ?.avantages_non_contributifs.includes("avpf"));
}

/**
 * Ces trimestres, sous le plafond que la période oppose à la pension liquidée avant un âge.
 * L'article R. 13 du code des pensions de retraite des marins : « le maximum des annuités
 * liquidables dans les pensions d'ancienneté dont la liquidation est demandée avant
 * cinquante-cinq ans est fixé à vingt-cinq annuités », levé « au profit d'un marin âgé
 * d'au moins cinquante-deux ans et demi, réunissant trente-sept annuités et demie de
 * services » (même alinéa, b).
 */
export function plafonneeAvantUnAge(periode, age, trimestres) {
  const maximum = periode.duree_maximum_avant_age_trimestres ?? null;
  if (maximum === null || (periode.duree_maximum_avant_age ?? null) === null
      || age >= periode.duree_maximum_avant_age) {
    return trimestres;
  }
  const levee = periode.duree_maximum_levee_age != null
    && periode.duree_maximum_levee_trimestres != null
    && age >= periode.duree_maximum_levee_age
    && trimestres >= periode.duree_maximum_levee_trimestres;
  return levee ? trimestres : Math.min(trimestres, maximum);
}

/**
 * La valeur qu'une table `[[première année, année de fin exclue, valeur], ...]` donne à cette
 * année d'effet ; `null` sans table, ou hors de ses lignes.
 */
export function aLAnneeDEffet(lignes, annee) {
  const ligne = (lignes ?? []).find(([debut, fin]) => debut <= annee && annee < fin);
  return ligne === undefined ? null : Number(ligne[2]);
}

/**
 * Le jour (AAAA-MM-JJ) dont `regime` lit les paramètres d'une pension prenant
 * effet le 1er du mois `date` : ce jour-là, et après la dernière année du
 * régime, le 1er décembre de cette année.
 */
export function jourDeLiquidation(regime, date) {
  const derniere = derniereAnnee(regime);
  const [annee, mois] = date.annee > derniere ? [derniere, 12] : [date.annee, date.mois];
  return `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`;
}

/**
 * L'âge légal de L'ASSURÉ (L. 161-17-2), et sa fiabilité : celui de la version
 * de la fiche `age_legal_par_generation` sous laquelle son droit s'ouvre, ses
 * âges comptés de son jour de naissance (`AgesOuverture.age`). C'est l'âge de
 * la personne, quelle que soit la date d'effet de la pension qu'on calcule ;
 * l'âge qu'une version oppose à une pension d'une date donnée se lit par
 * `moteur.agesOuverture.aLEffet`. `null` quand aucune version ne le dit.
 *
 * @returns {[number, number] | null} âge et fiabilité.
 */
export function ageLegalDeLAssure(moteur, carriere) {
  return moteur.agesOuverture.age(carriere.generation, carriere.origineDesAges ?? null);
}

/**
 * L'âge légal du CONJOINT SURVIVANT, né ce jour-là (AAAA-MM-JJ), et sa
 * fiabilité : le sien, celui de la version sous laquelle son propre droit
 * s'ouvre, et non celui de l'assuré décédé ni celui de la date d'effet de la
 * réversion. `null` quand aucune version ne le dit.
 *
 * @returns {[number, number] | null} âge et fiabilité.
 */
export function ageLegalDuConjointSurvivant(moteur, naissance) {
  const annee = Number(naissance.slice(0, 4));
  const mois = Number(naissance.slice(5, 7));
  const generation = Math.round((annee + (mois - 1) / MOIS_PAR_AN) * 1000) / 1000;
  return moteur.agesOuverture.age(
    generation, origineDesAges(new DateMois(annee, mois), Number(naissance.slice(8, 10))));
}

/**
 * L'âge du taux plein (L. 351-8, 1°) de L'ASSURÉ, et sa fiabilité : celui de la
 * version de la fiche `age_annulation_decote` sous laquelle il l'atteint, ses
 * âges comptés de son jour de naissance (`AgesAnnulationDecote.age`). C'est
 * l'âge de la personne : il date ce qui se passe quand elle l'atteint — la
 * retraite qui suit l'invalidité, le terme de l'activité après la pension.
 * `null` quand aucune version ne le dit.
 *
 * @returns {[number, number] | null} âge et fiabilité.
 */
export function ageDuTauxPleinDeLAssure(moteur, carriere) {
  return moteur.agesAnnulationDecote.age(carriere.generation, carriere.origineDesAges ?? null);
}

/**
 * L'âge du taux plein que le droit oppose à la PENSION de cette carrière. Sa
 * date d'effet choisit la version de la fiche (`AgesAnnulationDecote.aLEffet`) :
 * avant le 1er avril 1983, il n'y a pas de règle commune, et `null` laisse au
 * régime la valeur de sa période. Depuis, c'est l'âge de l'assuré, celui de la
 * version sous laquelle il l'atteint ({@link ageDuTauxPleinDeLAssure}) : pour
 * toute pension dont la décote en dépend, c'est celui de la version à la date
 * d'effet. Les deux ne divergent que pour l'assuré né avant 1955 dont la
 * pension prend effet après le 1er septembre 2023, à 68 ans passés : il garde
 * l'âge qu'il a atteint, que les statuts de 2017 de la CARCDSF écrivent aussi
 * génération par génération, quand la rédaction de 2023 dirait 67 ans (question
 * au propriétaire, note de l'étape 3 du 21 novembre 2026).
 *
 * @returns {[number, number] | null} âge et fiabilité.
 */
export function ageDuTauxPleinDeLaPension(moteur, carriere) {
  const date = dateDEffet(carriere);
  if (date !== null && !moteur.agesAnnulationDecote.aLEffet(date).regleCommune()) {
    return null;
  }
  return ageDuTauxPleinDeLAssure(moteur, carriere);
}

/**
 * La date d'effet d'une demande (AAAA-MM-JJ) : le premier jour du mois de la
 * liquidation, ou `null` pour une carrière sans départ.
 */
export function dateDEffet(carriere) {
  if (carriere.age_liquidation === null || carriere.age_liquidation === undefined) {
    return null;
  }
  const date = carriere.dateLiquidation;
  return `${String(date.annee).padStart(4, "0")}-${String(date.mois).padStart(2, "0")}-01`;
}

/** La date d'effet à laquelle se lit la fiche d'une carrière sans départ. */
export const SANS_DATE_D_EFFET = "9999-12-01";

/**
 * Les caisses qui retiennent un pourcentage de toutes leurs pensions servies, et la fiche
 * de son taux : en Nouvelle-Calédonie, « les pensionnés relevant du présent régime
 * supportent sur le montant de leur pension [...] une minoration dont le taux est fixé par
 * voie de délibération » (code des pensions de retraite des fonctionnaires de
 * Nouvelle-Calédonie, Lp. 232-5).
 */
const FICHES_DE_LA_MINORATION_SERVIE = Object.freeze({
  fonctionnaires_pacifique: "clr_nouvelle_caledonie_minoration_des_pensions",
});

/** La caisse de ce régime retient-elle une minoration sur ses pensions servies ? */
export function minoreSesPensions(regime) {
  return regime in FICHES_DE_LA_MINORATION_SERVIE;
}

/**
 * La part, de 0 à 1, que la caisse retient à l'échéance `echeance` de cette pension prenant
 * effet à `effet` (deux dates AAAA-MM-JJ) : le taux suit l'échéance, et la date d'effet ne
 * décide que pour les pensions d'avant la première délibération. Jamais de quoi la porter
 * sous le minimum de la caisse (Lp. 232-6), que `minoration_au_plus` retient, quand il lui
 * a été comparé. Zéro pour les autres régimes.
 */
export function minorationServie(moteur, pension, echeance, effet) {
  const { regime, minoration_au_plus: auPlus = null } = pension;
  if (!minoreSesPensions(regime)) {
    return 0.0;
  }
  const version = moteur.fichesDatees.versionAuxDates(FICHES_DE_LA_MINORATION_SERVIE[regime], {
    "pension.echeance": echeance, "liquidation.date_effet": effet,
  });
  const ligne = (version?.parametres.par_echeance ?? []).find(([du, au]) =>
    (du === null || du <= echeance) && (au === null || echeance < au));
  const taux = ligne === undefined ? 0.0 : ligne[2] / 100.0;
  return auPlus === null ? taux : Math.min(taux, auPlus);
}

/**
 * Le premier changement déjà fixé, après l'échéance `echeance`, de ce que la caisse retient
 * de cette pension prenant effet à `effet` : son jour, et la part qu'elle retiendra. `null`
 * sans changement.
 */
export function minorationSuivante(moteur, pension, echeance, effet) {
  const fiche = moteur.fichesDatees.fiches()[FICHES_DE_LA_MINORATION_SERVIE[pension.regime]];
  const taux = (jour) => minorationServie(moteur, pension, jour, effet);
  const jour = (fiche?.versions ?? []).flatMap(({ parametres }) => parametres.par_echeance)
    .flatMap(([du, au]) => [du, au]).filter((borne) => borne !== null && borne > echeance).sort()
    .find((borne) => taux(borne) !== taux(echeance));
  return jour === undefined ? null : [jour, taux(jour)];
}

/**
 * Ce qui mène une pension minorée au taux `avant` à la même minorée au taux `apres` : un,
 * exactement, quand le taux n'a pas changé.
 */
export function passageDeMinoration(avant, apres) {
  return avant === apres ? 1.0 : (1.0 - apres) / (1.0 - avant);
}

/**
 * Les régimes dont le point d'indice n'est pas celui de l'État, et la fiche de ses valeurs : en
 * Nouvelle-Calédonie, « toutes les revalorisations appliquées à ce point d'indice concernent
 * aussi bien le traitement des actifs que les pensions servies par la caisse locale de
 * retraites » (clr.nc).
 */
const FICHES_DU_POINT_LOCAL = Object.freeze({
  fonctionnaires_pacifique: "clr_nouvelle_caledonie_revalorisation_des_pensions",
});

/**
 * La valeur du point d'indice propre à ce régime le jour `jour` (AAAA-MM-JJ), en euros par an,
 * et sa fiabilité ; `null` pour les régimes qui n'en ont pas. Avant la première valeur que la
 * fiche relève, le point de l'État ce jour-là, et, avant 1960, où commence sa série, le salaire
 * moyen ; après la dernière année relevée, les prix de l'année écoulée, chaque 1er janvier,
 * comme les autres pensions.
 */
export function pointLocal(moteur, regime, jour) {
  const releve = moteur.fichesDatees.fiches()[FICHES_DU_POINT_LOCAL[regime]]?.versions
    .find(({ parametres }) => parametres.valeurs_du_point)?.parametres;
  if (releve === undefined) {
    return null;
  }
  const { valeurs_du_point: valeurs, relevees_jusqu_en: derniere } = releve;
  const jours = Object.keys(valeurs).sort();
  const { macro, minimumGaranti } = moteur;
  const [annee, mois] = jour.split("-").map(Number);
  if (jour < jours[0]) {
    const lue = Math.max(annee, minimumGaranti.premiereAnneeDuPoint);
    const [valeur] = minimumGaranti.pointDuMois(lue, mois);
    return [valeur / macro.coefficientRevalorisationSalaires(annee, lue), Fiabilite.MOYENNE];
  }
  const valeur = valeurs[jours.findLast((du) => du <= jour)];
  return annee <= derniere ? [valeur, Fiabilite.HAUTE]
    : [valeur * macro.coefficientPrix(derniere - 1, annee - 1), Fiabilite.MOYENNE];
}

/**
 * Le point propre à ce régime en moyenne sur une année, mois par mois : celui auquel l'agent a
 * touché son traitement de l'année.
 */
export function pointLocalMoyen(moteur, regime, annee) {
  const premiers = Array.from({ length: MOIS_PAR_AN },
    (_, rang) => `${annee}-${String(rang + 1).padStart(2, "0")}-01`);
  return premiers.reduce((somme, jour) => somme + pointLocal(moteur, regime, jour)[0], 0.0)
    / MOIS_PAR_AN;
}

/**
 * L'âge de l'assuré, en mois révolus, à ce jour (AAAA-MM-JJ) : le mois de
 * l'anniversaire compte dès son quantième, le vingt-huit au plus tard.
 */
export function moisRevolusAu(carriere, jour) {
  const [annee, leMois, quantieme] = jour.split("-").map(Number);
  const naissance = carriere.dateNaissance;
  const ecart = (annee - naissance.annee) * MOIS_PAR_AN + leMois - naissance.mois;
  return ecart - (quantieme < Math.min(carriere.jourDeNaissance, 28) ? 1 : 0);
}

/**
 * La ligne compte-t-elle parmi les trimestres COTISÉS ? Une année d'emploi,
 * sauf celle que tous ses régimes valident sans cotisation : l'activité
 * cultuelle d'avant 1979, que la CAVIMAC valide gratuitement. La carrière
 * longue et le minimum contributif majoré lisent ce compte. Voir commun.py.
 */
export function ligneCotisee(moteur, carriere, ligne) {
  return ligne.cotise && !moteur.affiliations.valideeSansCotisation(
    ligne.affiliation, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee));
}

/**
 * Le code de la majoration pour enfants, que la revalorisation mène à chaque
 * échéance.
 */
export const MAJORATION_ENFANTS = "majoration_enfants";

/**
 * Les parts de la dernière étape commencée à `quand` (AAAA-MM-JJ), celles de
 * la première avant elle, ou sans `quand`.
 */
export function etapeAu(etapes, quand) {
  let retenues = etapes[0][1];
  for (const [depuis, parts] of etapes) {
    if (depuis <= quand) {
      retenues = parts;
    }
  }
  return retenues;
}

/** Ce que des étapes changent de `depuis` à `quand` : une part perdue y est négative. */
function ecartDesEtapes(etapes, depuis, quand) {
  const [avant, apres] = [etapeAu(etapes, depuis), etapeAu(etapes, quand)];
  return avant === apres ? [] : [...avant.map(([code, part]) => [code, -part]), ...apres];
}

/**
 * Ce que la majoration pour enfants sert de plus, à `quand` (AAAA-MM-JJ), des enfants qui
 * n'avaient pas au départ l'âge que leur régime demande (`a_venir` de l'avantage),
 * régime par régime ; tous, sans `quand`. Le départ est celui où ses parts se lisent
 * (`lue_au`), qui suit la date d'effet d'une pension prise avant les autres.
 */
export function partsCommencees(avantages, quand = null) {
  return avantages.filter((avantage) => avantage.code === MAJORATION_ENFANTS
      && (avantage.a_venir ?? []).length > 0)
    .flatMap(({ a_venir: etapes, lue_au: lueAu }) => ecartDesEtapes(etapes, lueAu,
      quand ?? etapes[etapes.length - 1][0]));
}

/**
 * Les parts de la majoration pour enfants, régime par régime : celles de la
 * date d'effet, ou, à `quand` (AAAA-MM-JJ), celles qu'elle sert alors, les
 * enfants à charge qui ne le sont plus retirés (`a_charge` de l'avantage), ceux
 * qui ont eu depuis l'âge de leur régime ajoutés (`partsCommencees`) ;
 * sans `avecACharge`, celles des seuls enfants nés ou élevés, que la réversion
 * lit. Un régime peut y revenir : la part qu'elle perd s'y écrit en négatif.
 * Voir `parts_de_la_majoration` du Python.
 */
export function partsDeLaMajoration(avantages, quand = null, avecACharge = true) {
  return [...partsDesEnfantsDuDepart(avantages, quand, avecACharge),
    ...(quand === null && avecACharge ? [] : partsCommencees(avantages, quand))];
}

/** Les mêmes, des seuls enfants qui comptent au départ. */
export function partsDesEnfantsDuDepart(avantages, quand = null, avecACharge = true) {
  const parts = [];
  for (const avantage of avantages) {
    if (avantage.code !== MAJORATION_ENFANTS) {
      continue;
    }
    parts.push(...(avantage.par_regime ?? []));
    const aCharge = avantage.a_charge ?? [];
    if (aCharge.length === 0) {
      continue;
    }
    if (!avecACharge) {
      parts.push(...etapeAu(aCharge, avantage.lue_au).map(([code, part]) => [code, -part]));
    } else if (quand !== null) {
      parts.push(...ecartDesEtapes(aCharge, avantage.lue_au, quand));
    }
  }
  return parts;
}

/** Ces parts, celles d'un même régime réunies. */
export function partsReunies(parts) {
  const reunies = new Map();
  for (const [code, part] of parts) reunies.set(code, (reunies.get(code) ?? 0.0) + part);
  return [...reunies];
}

/** La majoration pour enfants que porte la pension de `regime`, à sa date d'effet ou à `quand`. */
export function majorationDuRegime(avantages, regime, quand = null) {
  return partsDeLaMajoration(avantages, quand).filter(([code]) => code === regime)
    .reduce((somme, [, part]) => somme + part, 0.0);
}

/**
 * Les fiches de la réversion des complémentaires des indépendants, chiffrées
 * ensemble : le régime complémentaire des indépendants, et celui des
 * commerçants d'avant la fusion de 2013.
 */
export const REVERSIONS_DES_INDEPENDANTS = Object.freeze(["reversion_rci", "reversion_nrco"]);

/** Les fiches de la réversion qui ne garde pas la minoration de la pension du défunt. */
export const REVERSIONS_SANS_MINORATION = Object.freeze([...REVERSIONS_DES_INDEPENDANTS,
  "reversion_agirc_arrco"]);

/**
 * Les fiches de la réversion des médecins, qui ne porte pas la minoration de la
 * pension du défunt et relève sa majoration (règlements de 2026, article 16 de
 * la complémentaire et 6 de l'ASV).
 */
export const REVERSIONS_DES_MEDECINS = Object.freeze(["reversion_carmf",
  "reversion_asv_medecins"]);

/**
 * Le coefficient de chaque pension que sa réversion reprend, régime par régime
 * (`abattement_des_points`) — l'abattement des complémentaires des indépendants
 * (règlement du RCI, article 20), le coefficient d'anticipation de l'Agirc-Arrco,
 * la minoration ou la majoration des médecins —, et la date d'effet de cette
 * pension, `null` si elle part avec la première.
 */
export function abattementsDesPoints(pensions) {
  return Object.fromEntries(pensions
    .filter((pension) => pension.abattement_des_points !== undefined)
    .map((pension) => [pension.regime,
      { coefficient: pension.abattement_des_points, effet: pension.date_effet ?? null }]));
}

/**
 * Les parts de la majoration pour enfants nés ou élevés, régime par régime,
 * sans le coefficient d'anticipation qui a pu réduire celle de la date
 * d'effet, sous le même plafond (`par_regime_sans_anticipation` de
 * l'avantage) : celle que la réversion de l'Agirc-Arrco reprend depuis 2019
 * (circulaire 2020-02-DRJ, fiche 6, I.1.2.2). Voir
 * `parts_sans_anticipation` du Python.
 */
export function partsSansAnticipation(avantages) {
  return avantages.filter((avantage) => avantage.code === MAJORATION_ENFANTS)
    .flatMap((avantage) => avantage.par_regime_sans_anticipation ?? []);
}

/** Les mêmes, avant ce plafond (`par_regime_avant_plafond`), que la réversion compare à lui. */
export function partsAvantPlafond(avantages) {
  return avantages.filter((avantage) => avantage.code === MAJORATION_ENFANTS)
    .flatMap((avantage) => avantage.par_regime_avant_plafond ?? []);
}

/**
 * Les étapes de deux majorations pour enfants réunies, enfants à charge ou à venir,
 * celles de deux départs que le scénario additionne : à chaque date de l'une ou de
 * l'autre, la somme de leurs parts. Voir `fusionner_les_charges` du Python.
 */
export function fusionnerLesCharges(une, autre) {
  if (une.length === 0) {
    return autre;
  }
  if (autre.length === 0) {
    return une;
  }
  const dates = [...new Set([...une.map(([depuis]) => depuis),
    ...autre.map(([depuis]) => depuis)])].sort();
  return dates.map((depuis) => [depuis, [...etapeAu(une, depuis), ...etapeAu(autre, depuis)]]);
}

/**
 * La majoration pour conjoint à charge que les étapes d'une pension servent à
 * `quand` (AAAA-MM-JJ) : celle de la dernière commencée, rien avant la
 * première (`conjoint` de la pension). Voir `majoration_du_conjoint` du Python.
 */
export function majorationDuConjoint(etapes, quand) {
  let servie = 0.0;
  for (const [depuis, montant] of etapes ?? []) {
    if (depuis <= quand) {
      servie = montant;
    }
  }
  return servie;
}
