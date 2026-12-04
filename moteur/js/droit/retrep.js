/**
 * Le régime temporaire de retraite des maîtres de l'enseignement privé sous
 * contrat (RETREP), fiche `retrep_avantages_temporaires`.
 *
 * Le maître qui cesse son activité avec quinze années de services, à l'âge
 * que la version de la fiche dit, et qui n'a pas le taux plein du régime
 * général, touche de l'État un avantage temporaire de retraite « liquidé selon
 * les règles suivies par le régime général pour les assurés âgés de
 * soixante-cinq ans », et un avantage complémentaire de même (décret
 * n° 80-7, articles 5 et 8 ; R. 914-124 du code de l'éducation), « aussi
 * longtemps » qu'il n'a pas ce taux plein. Depuis le 29 juillet 2006, il est
 * minoré comme la pension d'un enseignant titulaire du public né la même
 * année (R. 914-125), et cesse à l'âge où la décote du régime général « serait
 * la plus proche » de sa minoration, la plus faible en cas d'égalité
 * (R. 914-127). La pension du régime général et de sa complémentaire ne part
 * qu'à cette fin (`departs.js`).
 *
 * Le maître payé sur l'échelle des instituteurs titulaires
 * (`maitre_enseignement_prive_instituteur`) part plus tôt quand il y a servi
 * la durée voulue : à cinquante-cinq ans de 1982 à juin 2011 (décret
 * n° 80-7, article 2) ; aux âges et durées du décret n° 2011-1316 jusqu'au
 * 6 septembre 2012 ; depuis, à l'âge anticipé et aux durées de la catégorie
 * active des fonctionnaires (R. 914-123, 1°). Sa minoration est alors celle
 * de l'instituteur titulaire du public, dont l'emploi est de catégorie active.
 *
 * Ce que ce module ne lit pas encore : les services d'instituteur titulaire du
 * public et ceux du premier degré hors échelle qui complètent les quinze ans
 * jusqu'en 2006, la limite d'âge minorée de R. 914-128, les dispenses d'âge,
 * la majoration de D. 351-1-4,
 * la réversion de 1981 à 2006, la durée limitée aux seuls services quand la
 * carrière en compte d'autres, et les lettres ministérielles qui neutralisent
 * la pension du régime général servie ensuite.
 */

import { periodeDeLiquidation, ageLegalDeLAssure, dateDEffet } from "./commun.js";
import { AnneeCarriere } from "../carriere.js";
import * as liquidation from "./liquidation.js";
import * as compter from "./compter.js";
import * as liquider from "./liquider.js";
import * as ouvrir from "./ouvrir.js";

/** La fiche du régime. */
export const FICHE_DU_RETREP = "retrep_avantages_temporaires";

/** Le statut du maître, dont les services ouvrent l'avantage. */
export const STATUT_DU_MAITRE = "maitre_enseignement_prive";

/** Le maître payé sur l'échelle indiciaire des instituteurs titulaires. */
export const STATUT_DE_L_INSTITUTEUR = "maitre_enseignement_prive_instituteur";

/** Les statuts dont les services ouvrent l'avantage. */
export const STATUTS_DU_MAITRE = Object.freeze([STATUT_DU_MAITRE, STATUT_DE_L_INSTITUTEUR]);

/**
 * L'emploi de l'instituteur titulaire du public, de catégorie active : son
 * âge et ses durées depuis 2012 (R. 914-123, 1°), sa minoration (R. 914-125).
 */
const CLASSEMENT_DE_L_INSTITUTEUR = "active";
const INSTITUTEUR_DU_PUBLIC = "fonctionnaire_etat_actif";

/** Le code de la prestation temporaire que le résultat porte. */
export const CODE_DE_L_AVANTAGE = "retrep_avantage_temporaire";

/**
 * Les régimes dont l'avantage reprend la liquidation : le régime général et
 * les complémentaires du salarié ; le régime additionnel, servi à ses
 * conditions, n'en est pas.
 */
export const REGIMES_DE_L_AVANTAGE = new Set([
  "regime_general", "arrco", "arrco_tranche_2", "agirc", "agirc_arrco", "unirs",
]);

const REGIME_GENERAL = "regime_general";
const FONCTION_PUBLIQUE = "fonction_publique_etat";
const EPSILON = 1e-9;

/** La version de la fiche à la date d'effet du départ ; null sans elle. */
export function version(moteur, carriere) {
  const date = dateDEffet(carriere);
  if (date === null) {
    return null;
  }
  return moteur.fichesDatees.versionAuxDates(FICHE_DU_RETREP,
    { "liquidation.date_effet": date });
}

/** L'âge lu dans une table par date de naissance (`nes_depuis`, `ans`, `mois`). */
function ageParNaissance(carriere, table) {
  const naissance = `${String(carriere.annee_naissance).padStart(4, "0")}-`
    + `${String(carriere.mois_naissance ?? 1).padStart(2, "0")}-01`;
  let age = null;
  for (const ligne of table) {
    if (ligne.nes_depuis === null || String(ligne.nes_depuis) <= naissance) {
      age = Number(ligne.ans) + Number(ligne.mois) / 12;
    }
  }
  return age;
}

/**
 * L'âge d'ouverture du maître de l'échelle des instituteurs, ou null quand il
 * n'y a pas servi la durée voulue au départ : quinze ans et l'âge de la
 * colonne `echelle_des_instituteurs` jusqu'en juin 2011 (article 2 du décret
 * n° 80-7) ; l'âge par génération et la durée par date de liquidation du
 * décret n° 2011-1316 (articles 8 et 9) ; depuis, l'âge et la durée de la
 * catégorie active, selon la génération et l'année où la durée est atteinte
 * (R. 914-123, 1° ; loi n° 2010-1330, articles 22 et 35).
 */
export function ageDeLInstituteur(moteur, carriere, parametres) {
  const statuts = [STATUT_DE_L_INSTITUTEUR];
  const date = dateDEffet(carriere);
  let age = null;
  let annees = Number(parametres.services_requis_ans);
  if (parametres.age_ouverture !== undefined) {
    for (const ligne of parametres.age_ouverture) {
      if (String(ligne.depuis) <= date) {
        age = Number(ligne.echelle_des_instituteurs);
      }
    }
  } else if (parametres.age_ouverture_instituteurs_par_naissance !== undefined) {
    age = ageParNaissance(carriere, parametres.age_ouverture_instituteurs_par_naissance);
    for (const ligne of parametres.services_instituteurs_par_liquidation ?? []) {
      if (String(ligne.liquidations_depuis) <= date) {
        annees = Number(ligne.ans) + Number(ligne.mois) / 12;
      }
    }
  } else {
    const derogation = moteur.agesCategorieActive.derogation(
      CLASSEMENT_DE_L_INSTITUTEUR, carriere.generation);
    if (derogation === null) {
      return null;
    }
    age = derogation.ageOuverture;
    annees = compter.servicesActifsRequis(moteur, carriere, CLASSEMENT_DE_L_INSTITUTEUR,
      statuts, derogation.servicesRequis);
  }
  if (age === null || !(annees > 0)) {
    return null;
  }
  if (anneesSurLEchelle(carriere, parametres) + EPSILON < annees) {
    return null;
  }
  return age;
}

/**
 * Les années servies sur l'échelle jusqu'au départ : « à temps complet »
 * avant le décret n° 85-586 (article 2 du décret n° 80-7), puis le temps
 * partiel « au prorata du temps effectivement travaillé », comme depuis le
 * temps incomplet (R. 914-123) ; la version le dit
 * (`services_echelle_a_temps_complet`).
 */
function anneesSurLEchelle(carriere, parametres) {
  const complet = parametres.services_echelle_a_temps_complet === true;
  let total = 0.0;
  for (const ligne of carriere.lignes) {
    if (ligne.annee > carriere.anneeLiquidation || ligne.affiliation !== STATUT_DE_L_INSTITUTEUR) {
      continue;
    }
    const quotite = Number(ligne.quotite ?? 1.0);
    if (complet && quotite < 1.0 - EPSILON) {
      continue;
    }
    total += (ligne.fraction_annee ?? 1.0) * (complet ? 1.0 : Math.min(1.0, quotite));
  }
  return total;
}

/**
 * L'âge d'ouverture du maître « à soixante ans » : celui de la version, à la
 * date d'effet ou selon la génération ; l'âge légal depuis 2012, que la
 * fiche lit par renvoi.
 */
export function ageDOuverture(moteur, carriere, parametres) {
  const date = dateDEffet(carriere);
  if (parametres.age_ouverture !== undefined) {
    let age = null;
    for (const ligne of parametres.age_ouverture) {
      if (String(ligne.depuis) <= date) {
        age = Number(ligne.autres);
      }
    }
    return age;
  }
  if (parametres.age_ouverture_par_naissance !== undefined) {
    return ageParNaissance(carriere, parametres.age_ouverture_par_naissance);
  }
  const legal = ageLegalDeLAssure(moteur, carriere);
  return legal !== null ? legal[0] : 60.0;
}

/** La dernière année d'activité avant le départ est-elle celle d'un maître ? */
function sousContratAuDepart(carriere) {
  const lignes = carriere.lignes.filter((ligne) => ligne.annee <= carriere.anneeLiquidation
    && (ligne.fraction_annee ?? 1) > 0);
  if (lignes.length === 0) {
    return false;
  }
  const derniere = Math.max(...lignes.map((ligne) => ligne.annee));
  return lignes.some((ligne) => ligne.annee === derniere
    && STATUTS_DU_MAITRE.includes(ligne.affiliation));
}

/** Ce que l'avantage ouvert est : ses dates, sa minoration, sa proratisation. */
export class Avantage {
  constructor({ version: id, debut, fin, ageFin, minoration, proratisation, echelle = false }) {
    this.version = id;
    this.echelle = echelle;
    this.debut = debut;
    this.fin = fin;
    this.ageFin = ageFin;
    this.minoration = minoration;
    this.proratisation = proratisation;
  }
}

/**
 * La minoration de l'enseignant titulaire du public né la même année
 * (R. 914-125) : le coefficient du I de L. 14 et du III de l'article 66 de
 * la loi n° 2003-775, par trimestre manquant, sur la durée tous régimes.
 */
function minorationDuPublic(moteur, carriere, trimestres) {
  const regime = moteur.catalogue.contient(FONCTION_PUBLIQUE)
    ? moteur.catalogue.obtenir(FONCTION_PUBLIQUE) : null;
  const periode = regime === null ? null : periodeDeLiquidation(regime, carriere.dateLiquidation);
  if (periode === null || periode === undefined) {
    return 0.0;
  }
  const [coefficient, ageAnnulation] = liquider.decoteOpposable(
    moteur, periode, carriere, carriere.anneeLiquidation);
  if (!coefficient) {
    return 0.0;
  }
  // La durée de l'enseignant titulaire du public : celle du code des
  // pensions, lue à l'année d'ouverture du droit (loi n° 2003-775,
  // article 66, II), et non celle du régime général.
  const [requis] = ouvrir.dureeRequise(moteur, periode, carriere);
  const manquants = liquider.trimestresDeDecote(moteur, periode, carriere, trimestres, requis,
    carriere.age_liquidation, ageAnnulation);
  return Math.min(1.0, coefficient * manquants);
}

/**
 * La carrière de l'instituteur titulaire du public que serait le maître de
 * l'échelle : ses services sur l'échelle, servis dans l'emploi de catégorie
 * active ; ce que la minoration du public lit (R. 914-125).
 */
function instituteurDuPublic(carriere) {
  return carriere.avecLignes(carriere.lignes.map((ligne) => (
    ligne.affiliation === STATUT_DE_L_INSTITUTEUR
      ? new AnneeCarriere({ ...ligne, affiliation: INSTITUTEUR_DU_PUBLIC }) : ligne)));
}

/**
 * L'âge où l'avantage cesse : le premier où la décote du régime général
 * serait la plus proche de la minoration, la plus faible à égalité ; sans
 * minoration, celui du taux plein.
 */
function ageDeLaFin(moteur, carriere, trimestres, requis, minoration) {
  const periode = periodeDeLiquidation(moteur.catalogue.obtenir(REGIME_GENERAL),
    carriere.dateLiquidation);
  const [coefficient, ageAnnulation] = liquider.decoteOpposable(
    moteur, periode, carriere, carriere.anneeLiquidation);
  // La décote « applicable à leur pension de vieillesse du régime général »
  // (R. 914-127) ne se lit qu'à l'âge où ce régime liquide : le maître de
  // l'échelle qui part avant ne cesse pas d'être servi plus tôt.
  const debut = Math.max(carriere.age_liquidation, ouvrir.ageOuverture(moteur, periode, carriere));
  if (!coefficient || ageAnnulation === null || ageAnnulation === undefined) {
    return debut;
  }
  let retenu = debut;
  let ecart = Infinity;
  let decoteRetenue = Infinity;
  for (let mois = 0; debut + mois / 12 <= ageAnnulation + EPSILON; mois += 1) {
    const age = debut + mois / 12;
    const decote = coefficient * liquider.trimestresDeDecote(
      moteur, periode, carriere, trimestres, requis, age, ageAnnulation);
    const distance = Math.abs(decote - minoration);
    // À égalité, « le taux de minoration immédiatement inférieur »
    // (R. 914-127) : la décote la plus faible, atteinte plus tard.
    if (distance < ecart - EPSILON
        || (Math.abs(distance - ecart) <= EPSILON && decote < decoteRetenue - EPSILON)) {
      ecart = distance;
      retenu = age;
      decoteRetenue = decote;
    }
    if (decote <= EPSILON) {
      break;
    }
  }
  return retenu;
}

/**
 * L'avantage temporaire que la carrière ouvre à son départ déclaré ; null
 * quand elle n'en ouvre pas, ou qu'il cesserait le jour où il s'ouvre.
 */
export function examiner(moteur, carriere) {
  if (carriere.age_liquidation === null || carriere.age_liquidation === undefined) {
    return null;
  }
  // Les départs et la prestation l'examinent chacun : une liquidation
  // d'essai par carrière et par moteur, non par lecture.
  let parMoteur = EXAMENS.get(carriere);
  if (parMoteur === undefined) {
    parMoteur = new WeakMap();
    EXAMENS.set(carriere, parMoteur);
  }
  if (!parMoteur.has(moteur)) {
    parMoteur.set(moteur, examinerSansMemoire(moteur, carriere));
  }
  return parMoteur.get(moteur);
}

/** L'examen de la carrière, par carrière et par moteur. */
const EXAMENS = new WeakMap();

function examinerSansMemoire(moteur, carriere) {
  const lue = version(moteur, carriere);
  const parametres = lue?.parametres ?? {};
  if (parametres.services_requis_ans === undefined) {
    return null;
  }
  const ageDesServices = carriere.ageDeService([...STATUTS_DU_MAITRE],
    Number(parametres.services_requis_ans));
  if (ageDesServices === null || ageDesServices > carriere.age_liquidation + EPSILON) {
    return null;
  }
  // Le maître doit être sous contrat ou agréé quand il demande l'avantage
  // (R. 914-120) : sa dernière activité est celle de maître.
  if (!sousContratAuDepart(carriere)) {
    return null;
  }
  // L'échelle des instituteurs ouvre plus tôt ; le maître qui en remplit
  // la condition part au plus tôt des deux âges.
  const commun = ageDOuverture(moteur, carriere, parametres);
  const instituteur = ageDeLInstituteur(moteur, carriere, parametres);
  const ouvert = (age) => age !== null && carriere.age_liquidation + EPSILON >= age;
  if (!ouvert(commun) && !ouvert(instituteur)) {
    return null;
  }
  const echelle = instituteur !== null;
  // La durée tous régimes du départ, et celle que le régime général demande
  // à la génération : ce qui date la fin, sans liquider.
  const trimestres = carriere.trimestresActuels;
  const periodeGenerale = periodeDeLiquidation(moteur.catalogue.obtenir(REGIME_GENERAL),
    carriere.dateLiquidation);
  const [requis] = ouvrir.dureeRequise(moteur, periodeGenerale, carriere);
  // L'enseignant titulaire du public né la même année : l'instituteur, de
  // catégorie active, pour le maître de l'échelle ; ses services y sont
  // lus comme ceux de cet emploi.
  const jumeau = echelle ? instituteurDuPublic(carriere) : carriere;
  const minoration = parametres.minoration === "enseignant_titulaire_du_public"
    ? minorationDuPublic(moteur, jumeau, trimestres) : 0.0;
  const ageFin = ageDeLaFin(moteur, carriere, trimestres, requis, minoration);
  const fin = carriere.dateDeLAge(ageFin);
  if (fin.rang <= carriere.dateLiquidation.rang) {
    return null;
  }
  return new Avantage({
    version: lue.id, debut: carriere.dateLiquidation, fin, ageFin, minoration,
    proratisation: parametres.trimestres_de_proratisation ?? null, echelle,
  });
}

/**
 * Le montant annuel de l'avantage : la liquidation « pour les assurés âgés
 * de soixante-cinq ans », celle du départ sans décote ni coefficient
 * d'anticipation, du régime général et des complémentaires, minorée. De 2005
 * à juillet 2006, la base se proratise « sur la base de 160 trimestres »
 * (instruction du ministère), au lieu de la durée de la génération.
 */
export function chiffrer(moteur, carriere, avantage) {
  const contexte = new liquidation.Contexte(moteur, ["decote_surcote"]);
  const pleine = liquidation.liquider(liquidation.demandeDeDepart(carriere),
    new liquidation.Etat(carriere), contexte);
  const trimestres = pleine.releve.durees.trimestresAnnonces;
  const requis = pleine.pensions.requis;
  const proratisation = avantage.proratisation;
  let brut = 0.0;
  const termes = [];
  for (const pension of pleine.regimes) {
    if (!REGIMES_DE_L_AVANTAGE.has(pension.regime)) {
      continue;
    }
    let montant = pension.montant;
    if (pension.regime === REGIME_GENERAL && proratisation !== null && requis > 0) {
      const propre = Math.min(trimestres, requis) / requis;
      const instruite = Math.min(trimestres, proratisation) / proratisation;
      montant *= propre > 0 ? instruite / propre : 0.0;
    }
    brut += montant;
    termes.push(`${pension.regime} ${montant.toFixed(2)} €`);
  }
  const minoration = avantage.minoration;
  const detail = `avantage temporaire (${avantage.version}) : ${termes.join(" + ")}`
    + (minoration > 0 ? ` × (1 − ${(100 * minoration).toFixed(3)} %)` : "")
    + `, du ${avantage.debut} au ${avantage.fin}`;
  return { brut, montant: brut * (1.0 - minoration), detail };
}

/**
 * L'avantage, en prestation temporaire du résultat (`temporaire.js`) : servi
 * du premier mois de l'avantage au mois qui précède sa fin, à la mensualité
 * de son départ, en euros de ce départ ; null sans avantage.
 */
export function prestation(moteur, carriere, _sortie = null) {
  const avantage = examiner(moteur, carriere);
  if (avantage === null) {
    return null;
  }
  const { brut, montant, detail } = chiffrer(moteur, carriere, avantage);
  const mois = avantage.fin.rang - avantage.debut.rang;
  const mensualite = montant / 12;
  const parAnnee = new Map();
  for (let k = 0; k < mois; k += 1) {
    const annee = avantage.debut.plusMois(k).annee;
    parAnnee.set(annee, (parAnnee.get(annee) ?? 0.0) + mensualite);
  }
  const annuites = [...parAnnee.entries()].sort((a, b) => a[0] - b[0]);
  return {
    code: CODE_DE_L_AVANTAGE, regime: "retrep", version: avantage.version,
    debut: avantage.debut, fin: avantage.fin, mois,
    paliers: [{
      du: avantage.debut, au: avantage.fin.plusMois(-1), taux: 1.0 - avantage.minoration,
      base: brut, mensualite,
    }],
    annuites, total: mensualite * mois, detail,
  };
}
