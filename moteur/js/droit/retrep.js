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
 * Ce que ce module ne lit pas encore : l'échelle des instituteurs et ses âges
 * de cinquante-cinq ans, les dispenses d'âge, la majoration de D. 351-1-4,
 * la réversion de 1981 à 2006, la durée limitée aux seuls services quand la
 * carrière en compte d'autres, et les lettres ministérielles qui neutralisent
 * la pension du régime général servie ensuite.
 */

import { periodeDeLiquidation, ageLegalDeLAssure, dateDEffet } from "./commun.js";
import * as liquidation from "./liquidation.js";
import * as liquider from "./liquider.js";
import * as ouvrir from "./ouvrir.js";

/** La fiche du régime. */
export const FICHE_DU_RETREP = "retrep_avantages_temporaires";

/** Le statut du maître, dont les services ouvrent l'avantage. */
export const STATUT_DU_MAITRE = "maitre_enseignement_prive";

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
    const naissance = `${String(carriere.annee_naissance).padStart(4, "0")}-`
      + `${String(carriere.mois_naissance ?? 1).padStart(2, "0")}-01`;
    let age = null;
    for (const ligne of parametres.age_ouverture_par_naissance) {
      if (ligne.nes_depuis === null || String(ligne.nes_depuis) <= naissance) {
        age = Number(ligne.ans) + Number(ligne.mois) / 12;
      }
    }
    return age;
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
    && ligne.affiliation === STATUT_DU_MAITRE);
}

/** Ce que l'avantage ouvert est : ses dates, sa minoration, sa proratisation. */
export class Avantage {
  constructor({ version: id, debut, fin, ageFin, minoration, proratisation }) {
    this.version = id;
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
 * L'âge où l'avantage cesse : le premier où la décote du régime général
 * serait la plus proche de la minoration, la plus faible à égalité ; sans
 * minoration, celui du taux plein.
 */
function ageDeLaFin(moteur, carriere, trimestres, requis, minoration) {
  const periode = periodeDeLiquidation(moteur.catalogue.obtenir(REGIME_GENERAL),
    carriere.dateLiquidation);
  const [coefficient, ageAnnulation] = liquider.decoteOpposable(
    moteur, periode, carriere, carriere.anneeLiquidation);
  const debut = carriere.age_liquidation;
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
  const ageDesServices = carriere.ageDeService([STATUT_DU_MAITRE],
    Number(parametres.services_requis_ans));
  if (ageDesServices === null || ageDesServices > carriere.age_liquidation + EPSILON) {
    return null;
  }
  // Le maître doit être sous contrat ou agréé quand il demande l'avantage
  // (R. 914-120) : sa dernière activité est celle de maître.
  if (!sousContratAuDepart(carriere)) {
    return null;
  }
  const ouverture = ageDOuverture(moteur, carriere, parametres);
  if (ouverture === null || carriere.age_liquidation + EPSILON < ouverture) {
    return null;
  }
  // La durée tous régimes du départ, et celle que le régime général demande
  // à la génération : ce qui date la fin, sans liquider.
  const trimestres = carriere.trimestresActuels;
  const periodeGenerale = periodeDeLiquidation(moteur.catalogue.obtenir(REGIME_GENERAL),
    carriere.dateLiquidation);
  const [requis] = ouvrir.dureeRequise(moteur, periodeGenerale, carriere);
  const minoration = parametres.minoration === "enseignant_titulaire_du_public"
    ? minorationDuPublic(moteur, carriere, trimestres) : 0.0;
  const ageFin = ageDeLaFin(moteur, carriere, trimestres, requis, minoration);
  const fin = carriere.dateDeLAge(ageFin);
  if (fin.rang <= carriere.dateLiquidation.rang) {
    return null;
  }
  return new Avantage({
    version: lue.id, debut: carriere.dateLiquidation, fin, ageFin, minoration,
    proratisation: parametres.trimestres_de_proratisation ?? null,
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
