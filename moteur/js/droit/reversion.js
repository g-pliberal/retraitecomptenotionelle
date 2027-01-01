/**
 * La réversion : la pension du survivant, dans les régimes du défunt
 * (docs/architecture.md, § 7.3).
 *
 * « La réversion n'est pas une étape. C'est `liquider` pour le
 * survivant, de motif « réversion », dans les régimes du défunt. » Elle lit la
 * liquidation du défunt — son départ, mené jusqu'à son décès par « faire
 * vivre » — et applique à chaque régime la version de sa fiche que les dates
 * choisissent : le régime général et les régimes alignés (`reversion`), la
 * fonction publique et la CNRACL (`reversion_fonction_publique`), la CRPCEN
 * (`reversion_crpcen`), les IEG (`reversion_ieg`), la SNCF
 * (`reversion_sncf`), l'Agirc-Arrco
 * (`reversion_agirc_arrco`), le RAFP (`reversion_rafp`),
 * l'Ircantec (`reversion_ircantec`), la complémentaire des indépendants
 * (`reversion_rci`) et celle des commerçants d'avant 2013
 * (`reversion_nrco`). Les autres régimes n'ont pas encore de fiche : leur ligne
 * le dit, sans montant. Le régime général et les régimes alignés : le taux de
 * la pension sans le minimum contributif qui la relevait (L. 351-10), avec ce
 * que le maximum des pensions en avait retiré, porté au minimum de D. 353-1,
 * réduit du dépassement du plafond — d'une personne seule, ou du ménage du
 * survivant qui vit en couple, ses revenus d'activité abattus à cinquante-cinq
 * ans —, ramené au maximum de la réversion, la
 * surcote en sus, réduit avant juillet 2004 par la limite de cumul avec les
 * retraites du survivant (D. 355-1), révisé depuis sous le plafond le mois qui
 * suit chaque changement que la chronologie date, jusqu'à sa dernière révision
 * (R. 353-1-1), majoré de 10 % pour trois enfants
 * (R. 353-2), de la majoration forfaitaire pour enfant à charge (L. 353-5),
 * puis de 11,1 % sous le plafond de L. 353-6. Ce qui n'est pas encore porté, et les
 * montants — ceux de l'année du décès —, sont dits dans l'en-tête du Python.
 * Sans décès déclaré,
 * l'échéancier liquide une réversion d'essai pour un décès supposé juste après
 * le départ (présomption `deces_apres_le_depart`). Mort avant son départ,
 * l'assuré laisse la réversion de la pension qu'il « eût obtenue » à son décès,
 * sans décote (R. 353-6), que l'échéancier liquide. Chaque régime la partage
 * avec les précédents conjoints que sa fiche admet, au prorata des mariages en
 * mois (`partDuSurvivant`), et l'éteint au mois qui suit l'union nouvelle du
 * survivant quand sa fiche le dit (`jusquAuRemariage`).
 */

import { DateMois, MOIS_PAR_AN } from "../calendrier.js";
import { dernierMoisDe } from "../carriere.js";
import * as chrono from "../chronologie.js";
import { generaleDuRegime } from "../revalorisation.js";
import { Fiabilite, fiabiliteDepuisTexte, nomFiabilite } from "../serie.js";
import {
  REGIMES_ALIGNES, REGIMES_ALIGNES_TETE, luraApplicable, mortEnService, regimesDe,
  teteDeSuccession,
} from "./coordonner.js";
import {
  REVERSIONS_DES_INDEPENDANTS, ageLegalDuConjointSurvivant, periodeDeLiquidation,
} from "./commun.js";
import {
  anneesDExercice, maximumDesPensions, valeurDuPoint, valeurPointFiche,
} from "./liquider.js";
import { departs } from "./departs.js";
import { situationDeLAgent } from "./ieg.js";
import * as minimumIeg from "./minimum_ieg.js";

/** La version du schéma que `Reversion.donnees` suit. */
export const SCHEMA_VERSION = 1;

/** Ce que dit une ligne dont le montant est nul, ou qui n'est pas servie en entier. */
export const MOTIFS = Object.freeze({
  servie: "servie",
  minimum: "portée au minimum de la réversion (D. 353-1 ; décret n° 2008-639, article 18 ; "
    + "annexe 3 au statut national des IEG, article 19, II)",
  maximum: "ramenée au maximum de la réversion, son taux du maximum des pensions",
  ecretee: "réduite à due concurrence du plafond de ressources",
  ressources: "ressources au-dessus du plafond",
  cumul: "réduite par la limite de cumul avec ses retraites personnelles (D. 355-1)",
  mariage: "condition d'antériorité ou de durée du mariage non remplie",
  remariage: "perdue par l'union qu'il a formée avant sa date d'effet",
  non_portee: "la réversion de ce régime n'est pas encore portée",
  veuve_seule: "le texte ne la donne qu'à la veuve",
  capital: "versée en capital, dix annuités en une fois ; comptée ici en rente",
  minoree: "servie avant l'âge du taux plein, au taux de l'âge du survivant",
});

/**
 * Les fiches dont les réversions se chiffrent après les autres, parce que celles
 * des autres régimes de base comptent à leurs ressources : le régime général et
 * les régimes alignés, puis la complémentaire des indépendants.
 */
export const APRES_LES_BASES = Object.freeze(["reversion", "reversion_cnavpl",
  ...REVERSIONS_DES_INDEPENDANTS]);

/**
 * Les fiches que la réversion du régime général sert : la sienne et celle de la
 * base des libéraux, qui y renvoie depuis 2004 (L. 643-7).
 */
export const SUR_LE_REGIME_GENERAL = Object.freeze(["reversion", "reversion_cnavpl"]);

/** La fiche `fiche` est-elle servie comme celle du régime général ? */
export function surLeRegimeGeneral(fiche) {
  return fiche !== null && fiche !== undefined && SUR_LE_REGIME_GENERAL.includes(fiche.id);
}

/**
 * Les fiches qui servent la moitié de la pension sans âge ni ressources, sous la
 * condition de mariage de L. 39 : voir le Python.
 */
export const MOITIE_SOUS_CONDITION_DE_MARIAGE = Object.freeze([
  "reversion_fonction_publique", "reversion_crpcen", "reversion_fspoeie",
]);

/**
 * Les fiches des régimes de base autres que le régime général et les régimes
 * alignés, dont les réversions servies divisent les retraites du survivant et
 * la limite forfaitaire du cumul d'avant juillet 2004 : voir le Python.
 */
export const AUTRES_BASES = Object.freeze([...MOITIE_SOUS_CONDITION_DE_MARIAGE,
  "reversion_ieg", "reversion_sncf"]);

/**
 * Les fiches qui reversent la moitié de la majoration pour enfants du défunt
 * avec la moitié de sa pension, les IEG et la SNCF : voir le Python.
 */
export const MOITIE_MAJORATION_COMPRISE = Object.freeze(["reversion_ieg", "reversion_sncf"]);

/**
 * Les lignes de la cascade dont `reversion` lit la part dans chaque pension
 * (`minima`) : le minimum contributif, sans lequel le régime général reverse la
 * pension, et le minimum de pension de la SNCF, dont la pension relevée se
 * reverse au minimum de l'article 18.
 */
export const MINIMA_REVERSES = Object.freeze(["minimum_contributif", "minimum_pension_sncf"]);

/** La fiche de la majoration forfaitaire pour enfant à charge (L. 353-5). */
export const MAJORATION_FORFAITAIRE = "majoration_forfaitaire_reversion";

/**
 * Les régimes dont les durées d'assurance du défunt s'additionnent pour
 * proratiser le minimum de la réversion du régime général depuis le 1er juillet
 * 2004, chacun sous sa tête de succession (`groupesDuMinimum`) : voir le Python.
 */
export const REGIMES_DU_MINIMUM = Object.freeze([
  "regime_general", "msa_salaries", "msa_non_salaries", "organic", "cancava", "rsi",
  "cnavpl", "cavimac",
]);

/** La majoration de L. 353-6 ne prend pas effet avant cette date. */
export const DEBUT_DE_LA_MAJORATION = "2010-01-01";

/** Les relectures que `reversion` fait au plus de ce que les réversions des IEG et du régime général se lisent. */
const PASSES = 8;

/** La réversion d'un régime du défunt. */
export class ReversionRegime {
  /**
   * `base` : la pension du défunt dans ce régime, à l'année des montants ;
   * `date_effet` : le premier jour du mois qui suit le décès, ou qui suit
   * l'âge requis.
   */
  constructor({ regime, base, montant, motif, fiche = null, version = null, texte = null,
    taux = 0.0, date_effet = null, fiabilite = Fiabilite.ESTIMEE, majoration = 0.0,
    minimum = 0.0, prestation_complementaire = 0.0, majoration_trois_enfants = 0.0,
    majoration_petites_retraites = 0.0,
    majoration_petites_retraites_effet = null, minimum_contributif = 0.0,
    ecretement_du_maximum = 0.0, maximum = 0.0, plafond = 0.0,
    ressources_retenues = 0.0, plafond_du_menage = false, periode_de_reference = 0,
    ressources_examinees_au = null, moments_examines = [],
    part = 1.0, fin = null, gel = null, gel_leve = null,
    limite_cumul = 0.0,
    majoration_forfaitaire_enfants = 0.0, majoration_forfaitaire_enfants_etapes = [],
    majorations_forfaitaires = [], cumul_effet = null, reduction_du_cumul = 0.0,
    revision_effet = null, reduction_de_la_revision = 0.0, revisions = [],
    ressources_des_revisions = [], releves_du_salaire_minimal = [],
    derniere_revision = null, orphelins = [], abattement_repris = 0.0,
    regles_de_l_arrco = false }) {
    this.regime = regime;
    this.base = base;
    this.montant = montant;
    this.motif = motif;
    this.fiche = fiche;
    this.version = version;
    this.texte = texte;
    this.taux = taux;
    this.date_effet = date_effet;
    this.fiabilite = fiabilite;
    // La part du montant qui reverse la majoration pour enfants du défunt, à
    // côté de `taux` × `base` : voir `partReversible`.
    this.majoration = majoration;
    // Le minimum de D. 353-1, soixantièmes et prorata faits, ou de l'article 18
    // du décret n° 2008-639 à la SNCF, de l'article 19, II, de l'annexe 3 au
    // statut national aux IEG, sa part faite ; 0 sans lui.
    this.minimum = minimum;
    // Les 4 % de la pension du défunt que les IEG ajoutent sous condition de
    // ressources (même annexe, article 23), compris dans le montant.
    this.prestation_complementaire = prestation_complementaire;
    // La majoration de 10 % du survivant de trois enfants, comprise dans le montant.
    this.majoration_trois_enfants = majoration_trois_enfants;
    // La majoration de 11,1 % (L. 353-6) et le jour où elle commence :
    // comprise dans le montant quand elle commence à la date d'effet, à part sinon.
    this.majoration_petites_retraites = majoration_petites_retraites;
    this.majoration_petites_retraites_effet = majoration_petites_retraites_effet;
    // La part de `base` que le minimum contributif y ajoute (L. 351-10) : la
    // réversion du régime général et des régimes alignés se calcule sans elle.
    this.minimum_contributif = minimum_contributif;
    // Ce que le maximum des pensions avait retiré de `base`, que la réversion du
    // régime général reprend, et le maximum de cette réversion ; 0 sans lui.
    this.ecretement_du_maximum = ecretement_du_maximum;
    this.maximum = maximum;
    // Le plafond de ressources auquel la réversion se mesure, d'une personne
    // seule ou du ménage, et les ressources qu'il retient à côté d'elle ; 0
    // sans plafond.
    this.plafond = plafond;
    this.ressources_retenues = ressources_retenues;
    // Ce plafond est-il celui du ménage : le survivant vit en couple au jour
    // qu'il mesure, et les ressources de son nouveau conjoint s'ajoutent aux
    // siennes ; non quand l'union se forme après ce jour, ni avant juillet 2004.
    this.plafond_du_menage = plafond_du_menage;
    // Les mois de la période de référence de ces ressources, à la date d'effet
    // (R. 353-1) : trois, douze quand celles des trois mois excèdent le quart du
    // plafond ; 0 quand la version les compare sur l'année.
    this.periode_de_reference = periode_de_reference;
    // Le moment que précèdent ces mois : la date d'effet (`date_d_effet`),
    // depuis juillet 2004 ; avant, la demande (`demande`), puis le décès
    // (`deces`) quand la condition n'est pas remplie à la demande — le dernier
    // examiné quand elle ne l'est à aucun. null sans plafond.
    this.ressources_examinees_au = ressources_examinees_au;
    // Les moments dont la version a examiné les ressources, dans l'ordre,
    // jusqu'à celui-là : aucun de ceux qui le précèdent ne remplissait la
    // condition — avant juillet 2004, la demande refusée, quand les ressources
    // retenues sont celles du décès. Vide quand le moment est null.
    this.moments_examines = Object.freeze([...moments_examines]);
    // La part du survivant, partagée avec les précédents conjoints au prorata
    // des mariages (L. 353-3) : 1 sans eux.
    this.part = part;
    // Le jour où l'union nouvelle du survivant éteint la réversion, quand elle
    // suit la date d'effet ; null sinon.
    this.fin = fin;
    // Le jour d'où l'union nouvelle du survivant fige la réversion, payée
    // « sans augmentation de taux », et celui où il en recouvre l'intégralité,
    // null quand l'union dure : voir `gelAuRemariage`. null sans gel.
    this.gel = gel;
    this.gel_leve = gel_leve;
    // La limite de cumul de la réversion d'avant juillet 2004 avec les
    // retraites du survivant (D. 355-1) ; 0 sans elle.
    this.limite_cumul = limite_cumul;
    // La majoration forfaitaire pour enfant à charge (L. 353-5), comprise dans
    // le montant, et ce qu'elle devient depuis chaque jour où le nombre des
    // enfants à charge change, `[jour, montant]`, la dernière étape nulle.
    this.majoration_forfaitaire_enfants = majoration_forfaitaire_enfants;
    this.majoration_forfaitaire_enfants_etapes = Object.freeze(
      [...majoration_forfaitaire_enfants_etapes]);
    // Les majorations forfaitaires qui relèvent la réversion après sa date
    // d'effet, chacune `[jour, montant]`, hors du montant.
    this.majorations_forfaitaires = Object.freeze([...majorations_forfaitaires]);
    // Le jour où la retraite personnelle du survivant, qui suit la date
    // d'effet, revoit la réversion d'avant juillet 2004 par la limite de cumul
    // de ce jour, et ce qu'elle en retire alors, hors du montant ; null et 0
    // sans elle.
    this.cumul_effet = cumul_effet;
    this.reduction_du_cumul = reduction_du_cumul;
    // Le jour de la dernière révision de la réversion sous le plafond de
    // ressources (R. 353-1-1) — le recalcul aux règles de 2004 qu'ouvre la
    // retraite du survivant quand elle les précède, la révision qui suit sa
    // retraite, le ménage qu'il forme ou ses cinquante-cinq ans sinon —, et ce
    // qu'elle en retire alors, négatif quand elle y ajoute, hors du montant ;
    // null et 0 sans révision. `revisions` les dit toutes, `[jour, ce qu'elle
    // retire]`, dans l'ordre. À l'Agirc d'avant 2019, celle qui rend le taux
    // plein à la réversion minorée. Puis le jour d'où elle n'est plus
    // révisable : voir le Python.
    this.revision_effet = revision_effet;
    this.reduction_de_la_revision = reduction_de_la_revision;
    this.revisions = Object.freeze([...revisions]);
    // Les ressources que chaque révision retient à côté de la réversion, par
    // an, `[jour, ressources]` dans l'ordre de `revisions` : voir le Python.
    this.ressources_des_revisions = Object.freeze([...ressources_des_revisions]);
    // Celles de ces révisions qui portent la réversion des IEG à leur salaire
    // minimal du jour (annexe 3 au statut national, article 19, I) : leurs jours.
    this.releves_du_salaire_minimal = Object.freeze([...releves_du_salaire_minimal]);
    this.derniere_revision = derniere_revision;
    // Ce que les orphelins du défunt reçoivent ensemble, par an, hors du
    // montant du survivant, depuis chaque jour où il change, `[jour, montant]`,
    // la dernière étape nulle : aux chemins de fer secondaires seuls.
    this.orphelins = Object.freeze([...orphelins]);
    // Ce que l'abattement des complémentaires des indépendants, ou le coefficient
    // d'anticipation de l'Agirc-Arrco, avait retiré de `base`, et que leur
    // réversion reprend ; 0 sans lui.
    this.abattement_repris = abattement_repris;
    // La réversion de l'Agirc que l'Arrco règle, celle d'un assuré mort en
    // activité avant 2019 et liquidée depuis décembre 2023 (`ouvertureAgircArrco`).
    this.regles_de_l_arrco = regles_de_l_arrco;
    Object.freeze(this);
  }

  /** Une copie, ces champs changés. */
  avec(changes) {
    return new ReversionRegime({ ...this, ...changes });
  }

  donnees() {
    return {
      regime: this.regime, base: this.base, taux: this.taux, montant: this.montant,
      motif: this.motif, date_effet: this.date_effet, fiche: this.fiche,
      version: this.version, texte: this.texte, fiabilite: nomFiabilite(this.fiabilite),
      majoration: this.majoration, minimum: this.minimum,
      ...(this.prestation_complementaire > 0
        ? { prestation_complementaire: this.prestation_complementaire } : {}),
      majoration_trois_enfants: this.majoration_trois_enfants,
      majoration_petites_retraites: this.majoration_petites_retraites,
      majoration_petites_retraites_effet: this.majoration_petites_retraites_effet,
      minimum_contributif: this.minimum_contributif,
      ecretement_du_maximum: this.ecretement_du_maximum,
      maximum: this.maximum, plafond: this.plafond,
      ressources_retenues: this.ressources_retenues,
      plafond_du_menage: this.plafond_du_menage,
      periode_de_reference: this.periode_de_reference,
      ressources_examinees_au: this.ressources_examinees_au,
      moments_examines: [...this.moments_examines], part: this.part, fin: this.fin,
      gel: this.gel, gel_leve: this.gel_leve,
      limite_cumul: this.limite_cumul,
      majoration_forfaitaire_enfants: this.majoration_forfaitaire_enfants,
      majoration_forfaitaire_enfants_etapes: this.majoration_forfaitaire_enfants_etapes.map(
        ([date, montant]) => ({ date, montant })),
      majorations_forfaitaires: this.majorations_forfaitaires.map(
        ([date, montant]) => ({ date, montant })),
      cumul_effet: this.cumul_effet,
      reduction_du_cumul: this.reduction_du_cumul,
      revision_effet: this.revision_effet,
      reduction_de_la_revision: this.reduction_de_la_revision,
      revisions: this.revisions.map(([date, reduction]) => ({
        date, reduction, ressources: new Map(this.ressources_des_revisions).get(date) ?? null,
      })),
      ...(this.releves_du_salaire_minimal.length > 0
        ? { releves_du_salaire_minimal: [...this.releves_du_salaire_minimal] } : {}),
      derniere_revision: this.derniere_revision,
      // Les orphelins ne s'écrivent que servis : voir le Python.
      ...(this.orphelins.length > 0
        ? { orphelins: this.orphelins.map(([date, montant]) => ({ date, montant })) } : {}),
      ...(this.abattement_repris > 0 ? { abattement_repris: this.abattement_repris } : {}),
      ...(this.regles_de_l_arrco ? { regles_de_l_arrco: true } : {}),
    };
  }
}

/**
 * Ce que le coefficient de la pension du défunt retirait de `base`, et que la
 * réversion reprend (`sans_abattement`) : sa minoration, « pas minorée par le
 * coefficient » de l'anticipation ; et, pour qui a pris cette pension-là depuis
 * `majoration_minimale_depuis`, ce qui manque à sa majoration pour atteindre
 * `majoration_minimale_du_defunt`, à laquelle « ce coefficient est porté » (CARMF).
 * `abattement` dit ce coefficient et la date d'effet, `null` si la pension est
 * partie avec la première, au jour `depart` ; il manque au défunt mort avant tout
 * départ. La pension que son `deces` devance n'a pas de majoration à relever ;
 * supposé (`null`), il suit le départ, et les trouve toutes prises. À l'Agirc-Arrco,
 * la réversion, au `taux` servi, ne dépasse pas pour autant la pension du défunt
 * (`au_plus_la_pension_du_defunt`) : elle n'en reprend que ce qu'il faut pour l'égaler.
 */
function repriseDuCoefficient(parametres, depart, deces, base, abattement = null,
  taux = Number(parametres.taux)) {
  if (abattement === null || !parametres.sans_abattement) return 0.0;
  const effet = abattement.effet ?? depart;
  const depuis = parametres.majoration_minimale_depuis ?? null;
  const prise = deces === null || effet <= deces;
  const plancher = depuis !== null && effet >= String(depuis) && prise
    ? 1.0 + Number(parametres.majoration_minimale_du_defunt) : 1.0;
  if (abattement.coefficient >= plancher) return 0.0;
  const repris = base * plancher / abattement.coefficient - base;
  return parametres.au_plus_la_pension_du_defunt
    ? Math.min(repris, base / taux - base) : repris;
}

/** Ce que la liquidation d'une réversion écrit : régime par régime. */
export class Reversion {
  constructor({ personne, defunt, deces, annee, ressources, ressources_presumees, regimes,
    deces_suppose = false, avant_le_depart = false }) {
    this.personne = personne;
    this.defunt = defunt;
    this.deces = deces;
    // Le décès est-il supposé (présomption `deces_apres_le_depart`) ?
    this.deces_suppose = deces_suppose;
    // Le défunt est-il mort avant son départ ? La réversion porte alors sur la
    // pension qu'il « eût obtenue » à son décès (R. 353-6).
    this.avant_le_depart = avant_le_depart;
    this.annee = annee;
    this.ressources = ressources;
    this.ressources_presumees = ressources_presumees;
    this.regimes = Object.freeze([...regimes]);
    Object.freeze(this);
  }

  get total() {
    let total = 0;
    for (const r of this.regimes) {
      total += r.montant;
    }
    return total;
  }

  donnees() {
    return {
      schema_version: SCHEMA_VERSION, personne: this.personne, defunt: this.defunt,
      deces: this.deces, deces_suppose: this.deces_suppose,
      avant_le_depart: this.avant_le_depart, annee: this.annee,
      ressources: this.ressources,
      ressources_presumees: this.ressources_presumees, total: this.total,
      regimes: this.regimes.map((r) => r.donnees()),
    };
  }
}

/** Le premier jour du mois qui suit `jour` (AAAA-MM-JJ). */
export function moisSuivant(jour) {
  let annee = Number(jour.slice(0, 4));
  let mois = Number(jour.slice(5, 7));
  if (mois === 12) {
    annee += 1;
    mois = 1;
  } else {
    mois += 1;
  }
  return `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`;
}

/**
 * Le premier jour du mois qui suit celui où `age` est atteint (R. 353-7) : un
 * anniversaire le 1er du mois ouvre le mois suivant, comme les autres.
 */
/**
 * La durée d'un mariage, en mois : « déterminée de date à date et arrondie au
 * nombre de mois inférieur » (R. 353-4).
 */
export function moisDeMariage(debut, fin) {
  let mois = (Number(fin.slice(0, 4)) - Number(debut.slice(0, 4))) * 12
    + Number(fin.slice(5, 7)) - Number(debut.slice(5, 7));
  if (Number(fin.slice(8, 10)) < Number(debut.slice(8, 10))) {
    mois -= 1;
  }
  return Math.max(0, mois);
}

/**
 * La part du conjoint survivant dans la réversion d'un régime : la durée de son
 * mariage, jusqu'au décès, rapportée à celle de tous les mariages dont les
 * conjoints y ont droit — les précédents que `admis` retient. Quand la version
 * le dit (`partage: parts_egales`), une part égale à chacun, quelle que soit la
 * durée des mariages : aux ouvriers de l'État avant 1979, « la pension est
 * divisée en parts égales entre la veuve et la femme divorcée » (décret
 * n° 65-836, article 19, II, de 1965). Quand la version le dit
 * (`part_minimale_du_survivant`), le prorata ne lui laisse pas moins : la
 * veuve du fonctionnaire garde au moins la moitié depuis la loi de décembre
 * 1966 qui récrit L. 45.
 */
function partDuSurvivant(carriere, conjoint, deces, admis, partage, minimum = null) {
  let autres = 0;
  let admises = 0;
  for (const ex of carriere.exConjoints) {
    if (admis(ex)) {
      autres += moisDeMariage(ex.mariage, ex.divorce);
      admises += 1;
    }
  }
  if (partage === "parts_egales") {
    return 1.0 / (1 + admises);
  }
  if (!autres) {
    return 1.0;
  }
  const propre = moisDeMariage(conjoint.mariage, deces);
  const part = propre / (propre + autres);
  return minimum === null || minimum === undefined ? part : Math.max(part, Number(minimum));
}

/** Le précédent conjoint s'est-il remarié avant le décès de l'assuré ? */
function remarieAvant(ex, deces) {
  return ex.remariage !== null && ex.remariage !== undefined && ex.remariage <= deces;
}

/**
 * Les précédents conjoints qui partagent la réversion du régime général : tous
 * depuis juillet 2004 ; avant, les seuls non remariés dont le mariage a duré
 * deux ans, sauf enfant. Voir `_admis_au_regime_general` du Python.
 */
function admisAuRegimeGeneral(parametres, deces, enfants) {
  if (parametres.ex_conjoints === "tous") {
    return () => true;
  }
  const annees = parametres.mariage_minimum_annees;
  return (ex) => !remarieAvant(ex, deces)
    && (!annees || enfants > 0 || chrono.anneesRevolues(ex.mariage, ex.divorce) >= annees);
}

/**
 * Les précédents conjoints qui partagent la réversion d'un autre régime, selon
 * ce que la version dit (`ex_conjoints`) : aucun, ceux qui ne se sont pas
 * remariés avant le décès, ou tous. Quand elle le dit, seuls ceux dont le
 * divorce a été prononcé à leur profit (`ex_conjoints_a_leur_profit`) — la
 * saisie muette le présume —, et seuls les divorces prononcés depuis une date
 * (`ex_conjoints_divorces_depuis`) : la femme divorcée du fonctionnaire avant
 * 1980 (loi du 14 avril 1924, article 26 ; loi n° 48-1450, article 35 ; code
 * de 1964, L. 44) et de l'ouvrier de l'État avant 1979 (décret n° 65-836,
 * article 19). Voir `_admis_ailleurs` du Python.
 */
function admisAilleurs(parametres, deces) {
  const regle = parametres.ex_conjoints ?? "aucun";
  const aLeurProfit = parametres.ex_conjoints_a_leur_profit === true;
  const depuis = parametres.ex_conjoints_divorces_depuis ?? null;
  const ouvert = (ex) => (!aLeurProfit || ex.aSonProfit !== false)
    && (depuis === null || ex.divorce >= depuis);
  if (regle === "tous") {
    return ouvert;
  }
  if (regle === "non_remaries") {
    return (ex) => ouvert(ex) && !remarieAvant(ex, deces);
  }
  return () => false;
}

/**
 * La réversion entière au conjoint survivant, malgré les précédents conjoints,
 * quand la version le dit (`entiere_au_conjoint`) : à l'Agirc-Arrco, le
 * conjoint marié avant le 13 janvier 1998, quand le mariage précédent du
 * défunt a été dissous avant le 1er juillet 1980. Voir `_entiere_au_conjoint`
 * du Python.
 */
function entiereAuConjoint(parametres, carriere, conjoint) {
  const regle = parametres.entiere_au_conjoint;
  if (!regle || carriere.exConjoints.length === 0
      || conjoint.mariage === null || conjoint.mariage === undefined) {
    return false;
  }
  const dernierDivorce = carriere.exConjoints.reduce(
    (dernier, ex) => (ex.divorce > dernier ? ex.divorce : dernier), "");
  return conjoint.mariage < regle.marie_avant
    && dernierDivorce < regle.precedent_dissous_avant;
}

/**
 * Le jour où l'union nouvelle du survivant éteint la réversion d'un régime qui
 * la retire à cette forme d'union : le premier jour du mois qui suit l'union ;
 * `null` sinon. Voir `_fin_au_remariage` du Python.
 */
function finAuRemariage(parametres, conjoint) {
  if (conjoint.nouvelle_union === null || conjoint.nouvelle_union === undefined
      || conjoint.nouvelle_union_depuis === null || conjoint.nouvelle_union_depuis === undefined
      || !(parametres.perte_au_remariage ?? []).includes(conjoint.nouvelle_union)) {
    return null;
  }
  return moisSuivant(conjoint.nouvelle_union_depuis);
}

/** Un jour, ou un mois `AAAA-MM` pris à son premier jour. */
function auJour(date) {
  return date.length === 7 ? `${date}-01` : date;
}

/**
 * La ligne figée par l'union nouvelle du survivant, quand la version la dit
 * payée « sans augmentation de taux » (`gel_au_remariage`, loi n° 48-1450,
 * article 32, X) : `gel`, le jour de cette union, ou la date d'effet qu'elle
 * précède ; `gel_leve`, le jour où le survivant en recouvre l'intégralité, la
 * fin de l'union, mais pas avant `gel_leve_au_plus_tot` (loi n° 64-1339,
 * article 10), null quand l'union dure.
 */
function gelAuRemariage(ligne, parametres, conjoint) {
  const union = conjoint.nouvelle_union ?? null;
  const depuis = conjoint.nouvelle_union_depuis ?? null;
  if (union === null || depuis === null || ligne.date_effet === null || ligne.montant <= 0
      || !(parametres.gel_au_remariage ?? []).includes(union)) {
    return ligne;
  }
  const jour = auJour(String(depuis));
  const gel = jour > ligne.date_effet ? jour : ligne.date_effet;
  const finUnion = conjoint.nouvelle_union_fin ?? null;
  let leve = finUnion === null ? null : auJour(String(finUnion));
  const auPlusTot = parametres.gel_leve_au_plus_tot ?? null;
  if (leve !== null && auPlusTot !== null && leve < String(auPlusTot)) {
    leve = String(auPlusTot);
  }
  if (leve !== null && leve <= ligne.date_effet) {
    // Le gel levé avant la date d'effet ne fige rien.
    return ligne;
  }
  return ligne.avec({ gel, gel_leve: leve });
}

/**
 * La ligne, arrêtée par l'union nouvelle du survivant : sans montant quand
 * l'union précède sa date d'effet, jusqu'à elle sinon ; ou figée par elle,
 * quand la version le dit (`gelAuRemariage`).
 */
function jusquAuRemariage(ligne, parametres, conjoint) {
  const fin = finAuRemariage(parametres, conjoint);
  if (fin === null || ligne.date_effet === null || ligne.montant <= 0) {
    return gelAuRemariage(ligne, parametres, conjoint);
  }
  if (fin <= ligne.date_effet) {
    return ligne.avec({ montant: 0.0, motif: "remariage", majoration: 0.0 });
  }
  return ligne.avec({ fin });
}

/**
 * La ligne sans montant quand le survivant vit, au décès, dans une union que la
 * version dit sans jouissance : voir `_sans_jouissance_au_deces` du Python.
 */
function sansJouissanceAuDeces(ligne, parametres, conjoint, deces) {
  const depuis = conjoint.nouvelle_union_depuis ?? null;
  if (ligne.montant > 0
      && (parametres.sans_jouissance_au_deces ?? []).includes(conjoint.nouvelle_union)
      && depuis !== null && depuis <= deces) {
    return ligne.avec({ montant: 0.0, motif: "remariage", majoration: 0.0 });
  }
  return ligne;
}

function apresLAge(naissance, age) {
  return moisSuivant(chrono.plusAns(naissance, Math.trunc(age)));
}

/** La date d'effet, reportée s'il le faut au mois qui suit l'âge requis. */
function aLAge(naissance, dateEffet, age) {
  if (age === null || age === undefined) {
    return dateEffet;
  }
  const apres = apresLAge(naissance, age);
  return apres > dateEffet ? apres : dateEffet;
}

/** Les régimes que l'Agirc réglait avant 2019 ; les autres de la fiche suivaient l'Arrco. */
export const deLAgirc = (regime) => regime.startsWith("agirc") && regime !== "agirc_arrco";

/**
 * L'âge requis à l'Agirc-Arrco : celui de l'accord de 2017, ou, pour un décès
 * d'avant 2019, celui de l'Agirc ou de l'Arrco, et du veuf ou de la veuve
 * quand la version les distingue.
 */
function ageAgircArrco(parametres, regime, sexe) {
  if (parametres.age_minimum !== null && parametres.age_minimum !== undefined) {
    return Number(parametres.age_minimum);
  }
  const propre = parametres[deLAgirc(regime) ? "age_minimum_agirc" : "age_minimum_arrco"];
  if (propre !== null && propre !== undefined) {
    return Number(propre);
  }
  return Number(parametres[sexe === "H" ? "age_minimum_veuf" : "age_minimum_veuve"]);
}

/**
 * Quand la réversion de l'Agirc-Arrco s'ouvre, à quel taux et par les règles de quel régime :
 * `effetA` rend sa date d'effet à un âge requis. L'Agirc d'un décès de mars 1994 à 2018 la sert
 * dès `age_minimum_minore` : au taux plein si le survivant a, ce jour-là, celle du régime de base
 * (`admission`, le premier jour où il la reçoit depuis, `null` sans elle) ; sinon au taux de son
 * âge entier (`taux_minores`), « d'application définitive » sauf s'il l'obtient ensuite, qui lui
 * rend le taux plein (`pleinDepuis`) (convention du 14 mars 1947, annexe I, article 12 ; guide
 * réglementaire de mars 2016, VIII.4.4). Celle de l'assuré mort `actif`, liquidée depuis
 * `regles_de_l_arrco_aux_actifs_depuis`, suit les règles de l'Arrco, et ne part pas avant ce
 * jour-là quand elles l'ouvraient plus tôt (avenant n° 19 du 14 décembre 2023).
 */
function ouvertureAgircArrco(parametres, regime, conjoint, actif, admission, effetA) {
  const plein = Number(parametres.taux);
  const auTauxPlein = effetA(ageAgircArrco(parametres, regime, conjoint.sexe));
  if (!deLAgirc(regime)) {
    return { regles: regime, dateEffet: auTauxPlein, taux: plein, pleinDepuis: null };
  }
  const dateEffet = parametres.age_minimum_minore
    ? effetA(Number(parametres.age_minimum_minore)) : auTauxPlein;
  const depuis = parametres.regles_de_l_arrco_aux_actifs_depuis ?? null;
  if (actif && depuis !== null && dateEffet >= depuis) {
    const parLArrco = effetA(ageAgircArrco(parametres, "arrco", conjoint.sexe));
    return { regles: "arrco", dateEffet: parLArrco > depuis ? parLArrco : depuis, taux: plein,
      pleinDepuis: null };
  }
  const minore = dateEffet < auTauxPlein && (admission === null || admission > dateEffet)
    ? parametres.taux_minores[chrono.anneesRevolues(conjoint.naissance, dateEffet)] ?? null
    : null;
  return { regles: regime, dateEffet, taux: minore === null ? plein : Number(minore),
    pleinDepuis: minore === null ? null : admission };
}

/**
 * Le premier jour, à compter de `depuis`, où le survivant reçoit la réversion d'un des régimes de
 * base de ces `fiches`, qu'une révision de ses ressources lui ouvre ou lui rend ; `null` sans elle.
 */
function premierJourServi(lignes, fiches, depuis) {
  return lignes.filter((ligne) => fiches.includes(ligne.fiche))
    .flatMap((ligne) => [depuis, ligne.date_effet, ...ligne.revisions.map(([jour]) => jour)]
      .filter((jour) => jour !== null && jour >= depuis && ligneAu(ligne, jour) > 0))
    .sort()[0] ?? null;
}

/**
 * Ce que la réversion garde de la majoration pour enfants du défunt : la part que la version
 * dit (`majoration_reversible`) ; pour un décès d'avant 2019, « au `taux` de la réversion » à
 * l'Agirc — celui du `coefficient` du défunt s'il est plus bas, sa réversion ne dépassant pas
 * sa retraite —, et à l'Arrco en entier si elle prend effet depuis
 * `majoration_reversible_arrco_depuis` (guide réglementaire Agirc-Arrco de mars 2016, titre X).
 */
function partReversible(parametres, regles, dateEffet, coefficient, taux) {
  if (deLAgirc(regles) && parametres.majoration_agirc_au_taux_de_la_reversion) {
    return Math.min(taux, coefficient);
  }
  const depuis = parametres.majoration_reversible_arrco_depuis ?? null;
  if (depuis !== null) {
    return dateEffet >= String(depuis) ? Number(parametres.majoration_reversible_arrco) : 0.0;
  }
  return Number(parametres.majoration_reversible ?? 0.0);
}

/**
 * La condition de durée du mariage du régime général d'avant juillet 2004 :
 * `annees` de mariage au décès, sauf enfant issu du mariage — que le modèle
 * tient pour tout enfant déclaré.
 */
function mariageDure(conjoint, deces, enfants, annees, enfantsLevent = true) {
  return !annees || (enfantsLevent && enfants > 0)
    || chrono.anneesRevolues(conjoint.mariage, deces) >= annees;
}

/**
 * La condition de mariage du régime général d'avant juillet 1974, pour les
 * versions qui disent jusqu'à quelle date l'ordonnance de 1945 la tient
 * (`jusqu`). L'ordonnance n° 45-2454, article 76 : le mariage « contracté avant
 * que celui-ci ait atteint l'âge de soixante ans » — ou avant l'ordonnance
 * (`ordonnance1945`) — et,
 * si l'assuré a demandé sa liquidation avant soixante-cinq ans, « duré au moins
 * deux ans avant l'attribution de la pension ». Le décret n° 71-280, depuis le
 * 1er mai 1971 : le mariage « contracté deux ans au moins avant l'entrée en
 * jouissance de la pension » de l'assuré, « ou qu'il ait duré au moins quatre
 * ans à la date du décès » ; la circulaire Cnav n° 23/71 garde au décès
 * d'avant le 1er mai 1971 l'ancienne règle, si elle lui est plus favorable.
 */
function mariageDAvant1974(carriere, conjoint, deces, depart, dateEffet, jusqu,
  ordonnance1945) {
  const mariage = conjoint.mariage;
  const naissance = `${String(carriere.annee_naissance).padStart(4, "0")}-`
    + `${String(carriere.mois_naissance ?? 1).padStart(2, "0")}-`
    + `${String(carriere.jour_naissance ?? 1).padStart(2, "0")}`;
  const ordonnance = (mariage < ordonnance1945
      || chrono.anneesRevolues(naissance, mariage) < 60)
    && (chrono.anneesRevolues(naissance, depart) >= 65
      || chrono.anneesRevolues(mariage, depart) >= 2);
  if (dateEffet < jusqu) {
    return ordonnance;
  }
  return chrono.anneesRevolues(mariage, depart) >= 2
    || chrono.anneesRevolues(mariage, deces) >= 4
    || (deces < jusqu && ordonnance);
}

/**
 * La condition de L. 39 : un enfant issu du mariage, quatre ans de mariage,
 * ou deux ans de services entre le mariage et la cessation d'activité — lue
 * au départ, que le modèle tient pour la cessation. Rend la date où la
 * réversion entre en jouissance, ou null si le mariage ne suffit pas. Avant le
 * code de 1964 (loi n° 48-1450, articles 32, III, et 36, I), l'enfant ne lève
 * la condition que d'un mariage antérieur à la cessation
 * (`enfant_si_mariage_avant_cessation`) ; à défaut, trois ans de mariage au
 * décès avec un enfant (`mariage_avec_enfant_annees`), ou six ans sans, la
 * jouissance différée alors aux cinquante-cinq ans de la veuve
 * (`age_si_seule_la_duree_du_mariage`).
 */
function effetDuMariage(parametres, conjoint, deces, depart, enfants, lendemain) {
  const annees = (fin) => chrono.anneesRevolues(conjoint.mariage, fin);
  if (enfants > 0 && (!parametres.enfant_si_mariage_avant_cessation
      || conjoint.mariage < depart)) {
    return lendemain;
  }
  if (annees(depart) >= parametres.mariage_services_minimum_annees) {
    return lendemain;
  }
  const avecEnfant = parametres.mariage_avec_enfant_annees ?? null;
  if (enfants > 0 && avecEnfant !== null && annees(deces) >= avecEnfant) {
    return lendemain;
  }
  const duree = parametres.mariage_minimum_annees ?? null;
  if (duree !== null && annees(deces) >= duree) {
    return aLAge(conjoint.naissance, lendemain,
      parametres.age_si_seule_la_duree_du_mariage ?? null);
  }
  return null;
}

/**
 * Le mariage précède-t-il « l'événement qui a amené la mise à la retraite ou la mort » de
 * l'agent radié des cadres pour invalidité, ou mort en service ? Il n'en faut pas plus (L. 39,
 * b, `mariage_avant_l_evenement`). Cet événement est ici la radiation, ou la mort.
 */
function marieAvantLEvenement(moteur, regime, carriere, { mariage }, avantLeDepart) {
  const radiation = carriere.radiationPourInvalidite;
  return (radiation !== null && chrono.moisDe(mariage).rang < radiation.date.rang)
    || (avantLeDepart && mortEnService(moteur, regime, carriere.auMoisDuDeces));
}

/**
 * La réversion des ministres des cultes d'Alsace-Moselle (fiche
 * `cultes_alsace_moselle_reversion`) : la loi locale du 15 novembre 1909 sur
 * les cultes (article 11) ne donne de pension qu'aux veuves, celle des veuves
 * de fonctionnaires d'Alsace-Lorraine, la moitié de la pension du mari depuis
 * le décret du 1er juillet 1930, sans âge ni ressources. La veuve d'un mariage
 * contracté à la retraite n'a rien (loi sur les veuves et orphelins, article
 * 2), sauf un enfant du mariage ou quatre années de mariage (L. 39, dernier
 * alinéa, que le décret n° 66-807 applique) ; le remariage ou le concubinage
 * l'éteint (L. 46). Le modèle tient tout enfant déclaré pour issu du mariage.
 */
function reversionDesCultes(parametres, conjoint, deces, depart, enfants, regime, base, part,
  fiche, version, lendemain, fiabilite, ligne) {
  const taux = Number(parametres.taux);
  if (parametres.beneficiaire === "veuve" && conjoint.sexe !== "F") {
    return ligne(regime, base, 0.0, "veuve_seule", fiche, version, taux, lendemain, fiabilite);
  }
  const servie = conjoint.mariage < depart || enfants > 0
    || chrono.anneesRevolues(conjoint.mariage, deces) >= parametres.mariage_minimum_annees;
  return jusquAuRemariage(ligne(regime, base, servie ? taux * base * part : 0.0,
    servie ? "servie" : "mariage", fiche, version, taux, lendemain, fiabilite)
    .avec({ part }), parametres, conjoint);
}

/** Les statuts des agents des chemins de fer secondaires, sédentaire et actif. */
const STATUTS_DE_1922 = Object.freeze([
  "agent_chemins_fer_secondaires", "agent_chemins_fer_secondaires_actif",
]);

/**
 * La réversion des chemins de fer secondaires (fiche
 * `reversion_chemins_fer_secondaires`, loi du 22 juillet 1922, article 18) :
 * la moitié de la pension à la veuve, le veuf n'étant nommé nulle part. Le
 * mariage doit précéder de `mariage_services_minimum_annees` la cessation des
 * fonctions (le dernier jour de service au réseau, ou le décès qui le
 * précède : `cessationDe1922`), sauf enfant né avant elle ; depuis le décret n° 60-142, à défaut, un enfant né au décès et trois
 * ans de mariage avant lui, ou six ans de mariage au décès si l'agent pouvait
 * obtenir une pension d'ancienneté, servie alors aux cinquante-cinq ans de la
 * veuve. L'ancienneté se lit, comme la majoration pour enfants
 * (`majorationDe1922`), aux seules années de service, stage ôté, sans l'âge.
 * Depuis le 1er mars 1970, la majoration pour enfants de l'agent parti après
 * le 30 septembre 1968 suit la réversion pour moitié (décret n° 70-126,
 * article 1er, I, e, et II, article 11). Le modèle tient tout enfant déclaré
 * pour issu du mariage, et élevé par la veuve.
 */
function reversionDe1922(parametres, carriere, conjoint, deces, lendemain, regime,
  base, part, majorations, fiche, version, fiabilite, ligne) {
  const taux = Number(parametres.taux);
  if (parametres.beneficiaire === "veuve" && conjoint.sexe !== "F") {
    return ligne(regime, base, 0.0, "veuve_seule", fiche, version, taux, lendemain, fiabilite);
  }
  const cessation = cessationDe1922(carriere, deces);
  const naissances = carriere.naissancesDesEnfants.map(([, naissance]) => naissance);
  const annees = (fin) => chrono.anneesRevolues(conjoint.mariage, fin);
  let dateEffet = null;
  if (naissances.some((naissance) => naissance <= cessation)
      || annees(cessation) >= parametres.mariage_services_minimum_annees) {
    dateEffet = lendemain;
  } else if (parametres.mariage_avant_le_deces_avec_enfant_annees
      && naissances.some((naissance) => naissance <= deces)
      && annees(deces) >= parametres.mariage_avant_le_deces_avec_enfant_annees) {
    dateEffet = lendemain;
  } else if (parametres.mariage_minimum_annees
      && annees(deces) >= parametres.mariage_minimum_annees
      && ancienneteDe1922(parametres, carriere, cessation)) {
    dateEffet = aLAge(conjoint.naissance, lendemain,
      parametres.age_minimum_si_seule_la_duree_du_mariage);
  }
  const orphelins = orphelinsDe1922(parametres, carriere, deces, lendemain, base,
    dateEffet !== null);
  if (dateEffet === null) {
    return ligne(regime, base, 0.0, "mariage", fiche, version, taux, lendemain, fiabilite)
      .avec({ part, orphelins });
  }
  const majoree = parametres.majoration_reversible
    && cessation >= parametres.majoration_reversible_cessation_depuis
    && dateEffet >= parametres.majoration_reversible_effet_depuis;
  const majoration = majoree
    ? Number(parametres.majoration_reversible) * ((majorations ?? {})[regime] ?? 0.0) * part
    : 0.0;
  return ligne(regime, base, taux * base * part + majoration, "servie", fiche, version, taux,
    dateEffet, fiabilite, majoration).avec({ part, orphelins });
}

/**
 * Ce que les orphelins de l'agent reçoivent ensemble, par an, depuis chaque
 * jour où il change, `[jour, montant]`, la dernière étape nulle (article 18,
 * paramètres `orphelins` de la version) : les enfants nés au décès, jusqu'à
 * l'âge `jusqu_a`. Avec une veuve habile, `taux_chacun` de la pension à
 * chacun, la veuve et eux ne recevant pas plus que la pension ; sans elle,
 * `taux_sans_veuve` à eux tous, et `taux_chacun` à partir du deuxième, sous
 * la pension (ordonnance du 2 décembre 1944, article 10 ; avant 1943, la
 * demi-pension, sans les 10 %). La majoration pour enfants n'y entre pas.
 */
function orphelinsDe1922(parametres, carriere, deces, lendemain, base, veuveHabile) {
  const regle = parametres.orphelins;
  if (!regle) {
    return [];
  }
  const fins = carriere.naissancesDesEnfants
    .filter(([, naissance]) => naissance <= deces)
    .map(([, naissance]) => chrono.plusAns(naissance, Number(regle.jusqu_a)))
    .filter((fin) => fin > lendemain)
    .sort();
  const chacun = Number(regle.taux_chacun ?? 0);
  const montant = (nombre) => {
    if (nombre === 0) {
      return 0.0;
    }
    const taux = veuveHabile
      ? Math.min(chacun * nombre, 1 - Number(parametres.taux))
      : Math.min(Number(regle.taux_sans_veuve) + chacun * (nombre - 1), 1);
    // Le taux en pour cent entiers : 3 × 0,1 ne vaut pas 0,3 en flottants.
    return base * (Math.round(taux * 1e9) / 1e9);
  };
  if (montant(fins.length) === 0) {
    // Sans orphelin en âge, ou sans rien pour eux à côté de la veuve (avant 1943).
    return [];
  }
  const etapes = [[lendemain, montant(fins.length)]];
  fins.forEach((fin, rang) => {
    const suivant = montant(fins.length - rang - 1);
    if (etapes[etapes.length - 1][0] === fin) {
      etapes[etapes.length - 1] = [fin, suivant];
    } else if (etapes[etapes.length - 1][1] !== suivant) {
      etapes.push([fin, suivant]);
    }
  });
  return etapes;
}

/**
 * Le dernier jour de service de l'agent au réseau (AAAA-MM-JJ), lu comme le
 * fait `pensionDe1922` : la veille du départ quand sa dernière année dans les
 * statuts du régime est celle du départ, sinon la fin de cette année, ou du
 * dernier mois qu'elle compte ; le jour du décès, s'il vient avant. Sans
 * année dans ces statuts, la veille du départ.
 */
function cessationDe1922(carriere, deces) {
  let derniere = null;
  for (const ligne of carriere.lignes) {
    if (ligne.cotise && STATUTS_DE_1922.includes(ligne.affiliation)
        && ligne.annee <= carriere.anneeLiquidation
        && (ligne.annee !== derniere?.annee || ligne.mois_des_statuts.length > 0)) {
      derniere = ligne;
    }
  }
  const declare = carriere.dateLiquidation;
  const mois = derniere === null ? 0 : Math.max(1, dernierMoisDe(derniere));
  const fin = derniere === null || derniere.annee >= declare.annee
    ? new Date(Date.UTC(declare.annee, declare.mois - 1, 0)).toISOString().slice(0, 10)
    : new Date(Date.UTC(derniere.annee, mois, 0)).toISOString().slice(0, 10);
  return deces < fin ? deces : fin;
}

/**
 * L'agent pouvait-il obtenir une pension d'ancienneté à sa cessation ? Ses
 * années de service dans les statuts du régime, stage ôté, atteignent celles
 * de la catégorie A, ou celles de la catégorie B après les années de service
 * actif qui l'y rangent.
 */
function ancienneteDe1922(parametres, carriere, cessation) {
  const services = parametres.services_d_anciennete_annees;
  const borne = Number(cessation.slice(0, 4));
  const annees = carriere.dureeDeService(STATUTS_DE_1922, borne) - 1;
  const actives = carriere.dureeDeService([STATUTS_DE_1922[1]], borne);
  return annees + 1e-9 >= Number(services.categorie_a)
    || (actives + 1e-9 >= Number(parametres.services_actifs_categorie_b_annees)
      && annees + 1e-9 >= Number(services.categorie_b));
}

/**
 * La réversion de la caisse des membres du CESE (règlement de la caisse,
 * articles 11, 12, 15, 18 et 19) : la moitié de la pension hors majoration (`base`
 * ne la porte pas), au mois qui suit les cinquante-cinq ans du survivant, sous
 * la condition de mariage d'un an avant la liquidation ou de quatre ans au
 * décès ; majorée de 10 % pour trois enfants ; bornée, pour les droits ouverts
 * depuis le 16 novembre 2015, au demi-SMIC mensuel brut, majoration comprise.
 * La version se lit à la date d'effet, qui dit l'ouverture du droit. Le membre
 * mort en exercice (article 12), que le modèle reconnaît à sa cotisation au
 * CESE l'année de son décès survenu avant son départ, n'est pas servi : le
 * plancher de cinq années que le texte lui donne est ambigu.
 */
function reversionDuCese(moteur, table, fiche, carriere, conjoint, regime, base, part, deces,
  lendemain, depart, enfants, annee, avantLeDepart, fiabilite, ligne) {
  const anneeDuDeces = Number(deces.slice(0, 4));
  if (avantLeDepart
      && dernieresAffiliations(moteur, carriere, anneeDuDeces).get(regime) === anneeDuDeces) {
    return new ReversionRegime({ regime, base, montant: 0.0, motif: "non_portee" });
  }
  const auDeces = table.version(fiche, lendemain, deces);
  const dateEffet = aLAge(conjoint.naissance, lendemain,
    Number(auDeces.parametres.age_minimum));
  const version = table.version(fiche, dateEffet, deces);
  const parametres = version.parametres;
  const taux = Number(parametres.taux);
  // L'année de mariage avant la liquidation ne vaut que pour l'ancien membre
  // qui a liquidé sa pension ; « à défaut », les quatre ans au décès.
  const liquidee = depart < deces;
  const servie = enfants > 0
    || chrono.anneesRevolues(conjoint.mariage, deces) >= parametres.mariage_minimum_annees
    || (liquidee && chrono.anneesRevolues(conjoint.mariage, depart)
      >= parametres.mariage_services_minimum_annees);
  if (!servie) {
    return ligne(regime, base, 0.0, "mariage", fiche, version, taux, dateEffet, fiabilite)
      .avec({ part });
  }
  const entiere = taux * base;
  let majoration = enfants >= 3 ? Number(parametres.majoration_enfants_taux) * entiere : 0.0;
  let montant = entiere + majoration;
  let motif = "servie";
  const heures = parametres.plafond_smic_heures;
  if (heures !== null && heures !== undefined) {
    const plafond = Number(heures) * moteur.macro.smic_horaire.valeur(annee);
    if (montant > plafond) {
      majoration = Math.max(0.0, plafond - entiere);
      montant = plafond;
      motif = "maximum";
    }
  }
  return ligne(regime, base, montant * part, motif, fiche, version, taux, dateEffet,
    fiabilite, majoration * part).avec({ part });
}

/**
 * La réversion du régime spécial du personnel de la CCI de Paris (règlement de
 * 1997, titre A, article 8 ; titre B, article 4) : au conjoint marié depuis cinq
 * ans au décès, 50 % de la pension demandée dès cinquante ans, 55 % à
 * cinquante-cinq ans, au plus tôt (au mois qui suit le décès ou les cinquante
 * ans) ; le taux majoré de 1 % par enfant de moins de dix-huit ans à la date
 * d'effet, 5 % au plus ; la majoration pour enfants de la pension reversée au
 * même taux, les enfants tenus pour élevés par le survivant ; arrêtée à l'union
 * nouvelle. Depuis 2006, la ligne sert le tout, régime général et chambre.
 */
function reversionDeLaCciParis(parametres, carriere, conjoint, regime, base, part, deces,
  lendemain, majorations, fiche, version, fiabilite, ligne) {
  const dateEffet = aLAge(conjoint.naissance, lendemain, Number(parametres.age_minimum));
  const majore = chrono.anneesRevolues(conjoint.naissance, dateEffet)
    >= Number(parametres.age_du_taux_majore);
  const aCharge = enfantsDeMoinsDe(carriere, dateEffet,
    Math.trunc(Number(parametres.enfants_a_charge_moins_de_ans)));
  const taux = Number(majore ? parametres.taux_majore : parametres.taux)
    + Math.min(Number(parametres.majoration_maximale),
      aCharge * Number(parametres.majoration_par_enfant_a_charge));
  if (!mariageDure(conjoint, deces, 0, Number(parametres.mariage_minimum_annees))) {
    return ligne(regime, base, 0.0, "mariage", fiche, version, taux, dateEffet, fiabilite)
      .avec({ part });
  }
  const majoration = taux * ((majorations ?? {})[regime] ?? 0.0) * part;
  return jusquAuRemariage(ligne(regime, base, taux * base * part + majoration, "servie",
    fiche, version, taux, dateEffet, fiabilite, majoration).avec({ part }),
  parametres, conjoint);
}

/**
 * Le premier jour du trimestre civil qui suit celui du jour `jour`.
 */
function trimestreSuivant(jour) {
  const annee = Number(jour.slice(0, 4));
  const trimestre = Math.floor((Number(jour.slice(5, 7)) - 1) / 3);
  return trimestre === 3 ? `${annee + 1}-01-01`
    : `${annee}-${String(3 * trimestre + 4).padStart(2, "0")}-01`;
}

/**
 * La réversion des gérants de débits de tabac depuis 2006 (fiche
 * `ravgdt_reversion` ; arrêté du 13 novembre 1963, articles 20 et 24,
 * rédactions du 21 décembre 2005 et du 10 septembre 2018) : « la moitié du
 * nombre de " points tabac " à retenir pour déterminer, conformément aux
 * articles 11, 14 et 16 ci-dessus, l'allocation acquise par le gérant
 * décédé » — quinzièmes, minimum de 400 points et réduction définitive de
 * l'article 11 compris (lecture retenue) ; rien après le capital du gérant
 * (`rien_apres_un_capital`, lecture retenue) ; au
 * survivant marié depuis deux ans au décès, sauf enfant du mariage, à
 * soixante ans, au premier jour du trimestre civil qui suit la demande, faite
 * dès que les conditions sont remplies ; de 2006 à 2018, la demande du
 * conjoint d'un allocataire rétroagit au décès. Plus de quinze ans de
 * gestion : une rente, sur 200 points au moins ; de sept à quinze ans, une
 * rente à 150 points de base, un capital en deçà ; sous sept ans, un capital,
 * que le texte ne chiffre plus : dix annuités de la base (lecture choisie),
 * que la ligne compte en rente. Les points de la base, qui ne décident que
 * des seuils, sont son montant sur la valeur de service de l'année des
 * montants. Les versions d'avant 2006 ne sont pas portées.
 */
function reversionTabac(moteur, table, fiche, carriere, conjoint, regime, base, part, deces,
  lendemain, enfants, annee, avantLeDepart, pensionsAuDepart, fiabilite, ligne) {
  const version = table.version(fiche, lendemain, deces);
  const parametres = version.parametres;
  if (parametres.minimum_de_points_plus_de_quinze_ans === undefined) {
    return new ReversionRegime({ regime, base, montant: 0.0, motif: "non_portee" });
  }
  const taux = Number(parametres.part_des_points_du_conjoint);
  const soixante = chrono.plusAns(conjoint.naissance,
    Math.trunc(Number(parametres.age_du_conjoint)));
  const remplies = soixante > deces ? soixante : deces;
  const dateEffet = parametres.retroactivite_au_deces && !avantLeDepart && remplies === deces
    ? lendemain : trimestreSuivant(remplies);
  if (!mariageDure(conjoint, deces, enfants, Number(parametres.duree_du_mariage_annees))) {
    return ligne(regime, base, 0.0, "mariage", fiche, version, taux, dateEffet, fiabilite)
      .avec({ part });
  }
  // La valeur de service à un mois : la série du régime, sinon le bloc
  // `servi` de son fichier, comme la liquidation la lit.
  const serviceAu = (quand) => valeurDuPoint(moteur, regime, quand)?.[0]
    ?? valeurPointFiche(moteur, periodeDeLiquidation(moteur.catalogue.obtenir(regime), quand),
      quand.annee);
  const anneeDuDeces = Number(deces.slice(0, 4));
  const trimestreDuDeces = new DateMois(anneeDuDeces,
    3 * Math.floor((Number(deces.slice(5, 7)) - 1) / 3) + 1);
  // Les points que retient l'allocation : la pension du départ, réduction
  // définitive de l'article 11 comprise (lecture retenue, lot du 4 décembre,
  // Q95), sur la valeur de service de sa date d'effet ; mort avant son départ,
  // celle qu'il eût obtenue au premier jour du trimestre de son décès, sur la
  // carrière arrêtée.
  const auDepart = avantLeDepart ? base : ((pensionsAuDepart ?? {})[regime] ?? base);
  const serviceAuDepart = serviceAu(avantLeDepart ? trimestreDuDeces : carriere.dateLiquidation);
  // Servie à la valeur de service du décès, ou de la fin de l'année des
  // montants quand il est plus tardif.
  const service = serviceAu(annee === anneeDuDeces
    ? { annee, mois: Number(deces.slice(5, 7)) } : { annee, mois: 12 });
  let montant = taux * base;
  let motif = "servie";
  let fiabiliteLigne = fiabilite;
  if (serviceAuDepart > 0 && service > 0) {
    const points = taux * auDepart / serviceAuDepart;
    const exerces = avantLeDepart ? carriere.arreteeAuDeces(trimestreDuDeces) : carriere;
    const annees = Math.max(1, Math.floor(anneesDExercice(moteur, exerces, regime) + 1e-9));
    const minimum = Number(parametres.minimum_de_points_plus_de_quinze_ans);
    montant = (annees > 15 ? Math.max(points, minimum) : points) * service;
    if (annees <= 15 && (annees < Number(parametres.duree_du_capital_annees)
        || points < Number(parametres.seuil_de_la_rente_de_sept_a_quinze_ans_points))) {
      motif = "capital";
    }
  } else {
    // Sans valeur de service, ni les points ni les seuils : la moitié de la
    // pension, estimée.
    fiabiliteLigne = Math.min(fiabilite, Fiabilite.ESTIMEE);
  }
  return jusquAuRemariage(ligne(regime, base, montant * part, motif, fiche, version, taux,
    dateEffet, fiabiliteLigne).avec({ part }), parametres, conjoint);
}

/**
 * La condition de l'article 24 de l'annexe 3 au statut national des IEG : voir
 * `_mariage_ieg` du Python.
 */
function mariageIeg(parametres, conjoint, deces, depart, enfants) {
  const minimum = parametres.mariage_minimum_annees ?? null;
  if (minimum === null || enfants > 0 || conjoint.mariage <= depart) {
    return true;
  }
  return chrono.anneesRevolues(conjoint.mariage, deces) >= minimum;
}

/**
 * La condition de l'article 19, I, du décret n° 2008-639 : voir `_mariage_sncf`
 * du Python.
 */
function mariageSncf(parametres, conjoint, deces, depart, naissances) {
  if (naissances.some((naissance) => naissance < depart)) {
    return true;
  }
  if (chrono.anneesRevolues(conjoint.mariage, depart)
      >= parametres.mariage_cessation_minimum_annees) {
    return true;
  }
  const minimum = naissances.length > 0 ? parametres.mariage_minimum_annees_avec_enfant
    : parametres.mariage_minimum_annees;
  return chrono.anneesRevolues(conjoint.mariage, deces) >= minimum;
}

/**
 * L'âge requis à l'Ircantec : celui du conjoint depuis 2004 ; avant, celui de
 * la veuve ou du veuf. Le veuf d'avant 1976, que l'arrêté ne servait pas,
 * attend l'âge de la veuve : une approximation que la fiche déclare.
 */
function ageIrcantec(parametres, sexe) {
  if (parametres.age_minimum !== null && parametres.age_minimum !== undefined) {
    return Number(parametres.age_minimum);
  }
  const veuf = parametres.age_minimum_veuf;
  if (sexe === "H" && veuf !== null && veuf !== undefined) {
    return Number(veuf);
  }
  return Number(parametres.age_minimum_veuve);
}

/**
 * La condition de l'article 20 de l'arrêté du 30 décembre 1970 : quatre ans de
 * mariage au décès, ou un mariage contracté deux ans au moins avant les
 * cinquante-cinq ans de l'agent né le jour `naissance`, ou avant la cessation
 * de ses fonctions — que le modèle tient pour son départ ; depuis 1994, aucune
 * durée quand un enfant est issu du mariage, que le modèle tient pour tout
 * enfant déclaré.
 */
function mariageIrcantec(parametres, conjoint, naissance, deces, depart, enfants) {
  if (parametres.mariage_leve_par_enfant && enfants > 0) {
    return true;
  }
  const avant = parametres.mariage_avant_annees;
  const limite = chrono.plusAns(naissance, Math.trunc(Number(parametres.mariage_avant_age)));
  return chrono.anneesRevolues(conjoint.mariage, deces) >= parametres.mariage_minimum_annees
    || chrono.anneesRevolues(conjoint.mariage, limite) >= avant
    || chrono.anneesRevolues(conjoint.mariage, depart) >= avant;
}

/**
 * Le jour où la majoration de L. 353-6 peut commencer : le premier jour du mois
 * qui suit l'âge du taux plein, ou l'anniversaire même du survivant né le
 * premier jour d'un mois. L'âge se compte en mois. Voir le Python.
 */
function auTauxPlein(naissance, age) {
  const atteint = atteintA(naissance, age);
  return naissance.slice(8, 10) === "01" ? atteint : moisSuivant(atteint);
}

/** Le jour où le survivant né le jour `naissance` atteint `age`, compté en mois. */
function atteintA(naissance, age) {
  const mois = Math.round(age * 12);
  const depuis = Number(naissance.slice(5, 7)) - 1 + mois;
  const annee = Number(naissance.slice(0, 4)) + Math.floor(depuis / 12);
  const numero = (depuis % 12) + 1;
  return `${String(annee).padStart(4, "0")}-${String(numero).padStart(2, "0")}-`
    + naissance.slice(8, 10);
}

/**
 * La date d'effet que l'âge de la version reporte : l'âge requis, ou, avant
 * 1973, soixante ans pour le survivant inapte, que le modèle tient pour celui
 * qui déclare son invalidité, au plus tôt le mois qui la suit. Voir le Python.
 */
function dateDEffetDuRegimeGeneral(parametres, conjoint, lendemain) {
  let dateEffet = aLAge(conjoint.naissance, lendemain, Number(parametres.age_minimum));
  const inaptitude = parametres.age_inaptitude ?? null;
  if (inaptitude !== null && conjoint.invalidite !== null
      && conjoint.invalidite !== undefined) {
    const inapte = aLAge(conjoint.naissance, lendemain, Number(inaptitude));
    const apres = moisSuivant(conjoint.invalidite);
    const possible = inapte > apres ? inapte : apres;
    dateEffet = possible < dateEffet ? possible : dateEffet;
  }
  return dateEffet;
}

/**
 * Les versions de `fiche`, celles d'une version qui renvoie à une autre fiche
 * remplacées par les versions de cette fiche, bornées à ses dates d'effet
 * (L. 643-7, qui renvoie au régime général depuis 2004).
 */
function versionsSuivies(table, fiche) {
  const suivies = [];
  for (const version of fiche.versions) {
    const renvoi = version.parametres?.renvoi ?? null;
    if (renvoi === null) {
      suivies.push(version);
      continue;
    }
    const [debut, fin] = version.bornes["liquidation.date_effet"] ?? [null, null];
    const cible = table.fiche(renvoi);
    if (cible === null) {
      throw new Error(`${fiche.id} : renvoi à la fiche ${renvoi}, que le paquet ne porte pas`);
    }
    for (const autre of versionsSuivies(table, cible)) {
      const [debutAutre, finAutre] = autre.bornes["liquidation.date_effet"] ?? [null, null];
      const de = debut === null ? debutAutre
        : debutAutre === null || debutAutre < debut ? debut : debutAutre;
      const a = fin === null ? finAutre : finAutre === null || finAutre > fin ? fin : finAutre;
      if (de !== null && a !== null && de >= a) {
        continue;
      }
      suivies.push({ ...autre,
        bornes: { ...autre.bornes, "liquidation.date_effet": [de, a] } });
    }
  }
  return suivies;
}

/**
 * La première date d'effet de la réversion du régime général : la plus proche
 * des dates que chaque version permet, au plus tôt à son début et à l'âge
 * qu'elle requiert, avant sa fin. Voir le Python.
 */
function premiereDateDEffet(table, fiche, conjoint, lendemain, deces) {
  let premiere = null;
  for (const version of versionsSuivies(table, fiche)) {
    const [debut, fin] = version.bornes["liquidation.date_effet"] ?? [null, null];
    let jour = debut !== null && debut > lendemain ? debut : lendemain;
    jour = dateDEffetDuRegimeGeneral(version.parametres, conjoint, jour);
    if (fin !== null && jour >= fin) {
      continue;
    }
    const retenue = table.version(fiche, jour, deces);
    if (retenue !== null && retenue.id === version.id && (premiere === null || jour < premiere)) {
      premiere = jour;
    }
  }
  return premiere ?? lendemain;
}

/**
 * La date d'effet de la réversion du régime général d'un assuré mort avant son
 * départ, quand sa version y prend la pension que le défunt « eût obtenue »
 * aux règles de cette date, non de son décès
 * (`pension_eue_aux_regles_de_la_date_d_effet`, décret n° 45-0179, article
 * 81 b, puis R. 353-3, du 1er janvier 1974 au 30 juin 2004) ; `null` sinon.
 * Voir `date_des_regles_de_la_pension_eue` du Python.
 */
export function dateDesReglesDeLaPensionEue(moteur, carriere) {
  const conjoint = carriere.conjoint;
  const deces = carriere.deces;
  const table = moteur.reversions;
  const fiche = table.fiche("reversion");
  if (conjoint === null || deces === null || fiche === null || fiche === undefined) {
    return null;
  }
  const dateEffet = premiereDateDEffet(table, fiche, conjoint, moisSuivant(deces), deces);
  const version = table.version(fiche, dateEffet, deces);
  const depuis = version?.parametres.pension_eue_aux_regles_de_la_date_d_effet ?? null;
  return depuis !== null && depuis <= dateEffet ? dateEffet : null;
}

/**
 * La réversion d'avant juillet 2004 qu'il reste quand le survivant a ses
 * propres retraites, et la limite de cumul : `[montant, limite]` (D. 355-1).
 * Voir `_cumuler` du Python, que la façade des tests demande ici.
 */
export function cumuler(parametres, montant, retraites, principale, forfaitaire, reversions) {
  const regle = parametres.cumul ?? null;
  if (regle === null || montant <= 0 || retraites <= 0) {
    return [montant, 0.0];
  }
  const retenues = retraites / Math.max(1, reversions);
  if (regle === "aucun") {
    return [Math.max(0.0, montant - retenues), 0.0];
  }
  const limite = Math.max(montant, Number(parametres.cumul_taux) * (retenues + principale),
    (forfaitaire ?? 0.0) / Math.max(1, reversions));
  return [Math.max(0.0, montant - Math.max(0.0, montant + retenues - limite)), limite];
}

/**
 * Les retraites personnelles du survivant servies le jour `jour` : toutes, sauf
 * quand sa propre retraite, qu'il date, ne prend effet qu'après. Voir
 * `_retraites_au` du Python.
 */
function retraitesAu(conjoint, retraites, jour) {
  return conjoint.retraite !== null && conjoint.retraite !== undefined && conjoint.retraite > jour
    ? 0.0 : retraites;
}

/**
 * Avant cette date, la limite revue à l'attribution des droits personnels du
 * survivant tenait la pension du défunt pour la réversion servie rapportée au
 * taux de la limite ; depuis, pour celle qui a servi de base à la réversion
 * (circulaire Cnav n° 105/90, § 12 et 13). Voir le Python.
 */
export const PRINCIPALE_REVALORISEE_DEPUIS = "1990-11-15";

/**
 * La réversion d'avant juillet 2004 revue à l'attribution de la retraite
 * personnelle du survivant, quand elle suit sa date d'effet : `[jour, servie,
 * ce qu'il en reste, limite, fiabilité]`, ou `null` sans elle. Voir
 * `_cumul_a_la_retraite` du Python.
 */
function cumulALaRetraite(moteur, fiche, conjoint, deces, annee, dateEffet, servie,
  ulterieures, retraites, principale, reversions, personnelles = []) {
  const jour = conjoint.retraite ?? null;
  if (jour === null || jour <= dateEffet || servie <= 0 || retraites <= 0) {
    return null;
  }
  const alors = moteur.reversions.version(fiche, jour, deces);
  const parametres = alors === null ? {} : alors.parametres;
  if ((parametres.cumul ?? null) === null) {
    return null;
  }
  let enPaiement = servie;
  for (const [quand, montant] of ulterieures) {
    if (quand <= jour) {
      enPaiement += montant;
    }
  }
  let pensionDuDefunt = principale;
  for (const [quand, taux] of personnelles) {
    if (dateEffet < quand && quand <= jour) {
      pensionDuDefunt *= 1 + taux;
    }
  }
  if (jour < PRINCIPALE_REVALORISEE_DEPUIS && parametres.cumul_taux) {
    pensionDuDefunt = enPaiement / Number(parametres.cumul_taux);
  }
  let fiabilite = fiabiliteDepuisTexte(parametres.fiabilite);
  const anneeDuJour = Number(jour.slice(0, 4));
  const forfaitaire = moteur.reversions.limiteCumul(anneeDuJour);
  let enEuros = null;
  if (forfaitaire !== null) {
    const [coefficient, fiabiliteCoefficient] = moteur.revalorisationsPensions.generale(
      `${String(annee).padStart(4, "0")}-12-31`,
      `${String(anneeDuJour).padStart(4, "0")}-12-31`, false, null);
    enEuros = forfaitaire[0] / coefficient;
    fiabilite = Math.min(fiabilite, forfaitaire[1], fiabiliteCoefficient);
  }
  const [reste, limite] = cumuler(parametres, enPaiement, retraites, pensionDuDefunt, enEuros,
    reversions);
  return [jour, enPaiement, reste, limite, fiabilite];
}

/**
 * L'année dont le SMIC fait le plafond d'une révision du jour `jour` : la
 * sienne, ou, quand le barème ne la publie pas encore, la dernière qu'il
 * publie, jamais avant l'année des montants. Une réversion à venir,
 * aux montants de l'année courante, garde celle-ci : elle prend effet sous ce
 * plafond-là, et le barème de janvier, publié dès décembre, ferait passer pour
 * une révision le relèvement du SMIC.
 */
function anneeDuPlafond(moteur, annee, dateEffet, jour) {
  if (annee === moteur.parametres.annee_courante && Number(dateEffet.slice(0, 4)) > annee) {
    return annee;
  }
  let alors = Number(jour.slice(0, 4));
  while (alors > annee && moteur.macro.smic_horaire.fiabilite(alors) <= Fiabilite.ESTIMEE) {
    alors -= 1;
  }
  return alors;
}

/**
 * Ce qu'une réversion sert le jour `jour` : `montant`, ou ce qu'en a fait la
 * dernière de ses `etapes`, `[jour, montant]`, venue ce jour-là. Voir
 * `_servie_au` du Python.
 */
function servieAu(montant, etapes, jour) {
  let servie = montant;
  for (const [quand, revue] of etapes) {
    if (quand <= jour) {
      servie = revue;
    }
  }
  return servie;
}

/**
 * Les révisions de la réversion du régime `regime` sous le plafond de
 * ressources, dans l'ordre de leurs jours : `[jour, servie, revue, fiabilité,
 * ressources]` chacune. Attribuée avant juillet 2004, seule une retraite prise
 * depuis la recalcule aux règles de ressources, à sa date d'effet ; attribuée
 * depuis, ou ainsi recalculée, elle se révise le mois qui suit sa retraite, le
 * ménage qu'il forme ou qui se défait, la fin de son activité, ses revenus ou
 * ceux de son nouveau conjoint qui varient, et ses cinquante-cinq ans quand ils
 * abattent les revenus d'une activité qu'il n'a pas cessée, sur les ressources
 * des trois mois qui précèdent ; puis le premier mois dont les trois mois ne
 * portent plus que ce qui suit chaque changement compté tel que perçu, quand
 * il y change quelque chose ; jusqu'à `derniere` (R. 353-1-1). La date
 * d'effet, qui retient les mois qui la précèdent, en est une : un changement
 * de ce jour-là la révise le mois qui suit, et celui que ses mois comptent tel
 * que perçu, quand les trois mois ne portent plus que ce qui le suit.
 * `bases(jour)` : les réversions des autres régimes de base ce jour-là. Voir
 * `_revisions` du Python.
 */
function revisionsDeLaReversion(moteur, fiche, parametres, conjoint, deces, annee, dateEffet,
  servie, entiere, ulterieures, ressources, retraites, bases, derniere, regime) {
  const retraite = conjoint.retraite ?? null;
  // Chaque jour de révision, et s'il est celui du recalcul aux règles de 2004.
  const jours = new Map();
  // Le jour d'où partent les révisions, et si ce qu'il retient compte ce qui
  // change ce jour-là : le recalcul aux règles de 2004, ses ressources de ce
  // jour ; la date d'effet, les mois qui la précèdent, quand la version les dit.
  let depuis;
  let duJour;
  if ((parametres.cumul ?? null) !== null) {
    if (retraite === null || retraite <= dateEffet || retraites <= 0 || servie <= 0) {
      return [];
    }
    depuis = retraite;
    duJour = true;
    jours.set(retraite, true);
  } else if (parametres.ressources === "ecretement") {
    depuis = dateEffet;
    duJour = !((parametres.periodes_de_reference ?? []).length > 0);
  } else {
    return [];
  }
  const apresLui = (change) => change !== null
    && (change > depuis || (change === depuis && !duJour));
  if (apresLui(retraite) && retraites > 0) {
    jours.set(moisSuivant(retraite), false);
  }
  // Les changements de ses ressources, comptés tels que perçus : la fin de son
  // activité, ses revenus qui varient, ce qu'apporte son nouveau conjoint, qui
  // varie ; et le ménage qu'il forme ou qui se défait, dont les ressources se
  // transposent.
  const percus = conjoint.revenus_d_activite ? [conjoint.fin_d_activite ?? null] : [];
  percus.push(...(conjoint.variations_d_activite ?? []).map(([quand]) => quand));
  let familiaux = [];
  if ((conjoint.nouvelle_union ?? null) !== null) {
    familiaux = [conjoint.nouvelle_union_depuis ?? null, conjoint.nouvelle_union_fin ?? null];
    percus.push(...(conjoint.variations_du_nouveau_conjoint ?? []).map(([quand]) => quand));
  }
  for (const change of [...percus, ...familiaux]) {
    if (apresLui(change) && !jours.has(moisSuivant(change))) {
      jours.set(moisSuivant(change), false);
    }
  }
  const aDepuis = moteur.reversions.version(fiche, depuis, deces);
  const reglesDepuis = aDepuis === null ? {} : aDepuis.parametres;
  if (reglesDepuis.abattement_activite) {
    const abattement = chrono.plusAns(conjoint.naissance,
      Math.trunc(Number(reglesDepuis.abattement_activite_age)));
    if (abattement > depuis && activiteAu(conjoint, abattement, true)
        && !jours.has(moisSuivant(abattement))) {
      jours.set(moisSuivant(abattement), false);
    }
  }
  // Le premier mois dont les trois mois ne portent plus que ce qui suit chaque
  // changement compté tel que perçu — à une révision, ou dans les mois de la
  // date d'effet —, sa retraite comprise quand ce qui la compte le premier ne
  // la compte que pour ce qu'elle sert.
  if ((parametres.cumul ?? null) === null && retraite !== null && retraites > 0) {
    let percue;
    if (apresLui(retraite)) {
      const premiere = moteur.reversions.version(fiche, moisSuivant(retraite), deces);
      percue = !retraitesEntieres(premiere === null ? {} : premiere.parametres, regime,
        moisSuivant(retraite));
    } else {
      percue = !duJour && !retraitesEntieres(parametres, regime, depuis);
    }
    if (percue) {
      percus.push(retraite);
    }
  }
  const apres = new Set();
  for (const change of percus) {
    if (change === null) {
      continue;
    }
    const jour = apresLesTroisMois(change);
    if ((duJour ? apresLui(change) : jour > depuis) && !jours.has(jour)) {
      jours.set(jour, false);
      apres.add(jour);
    }
  }
  const revisions = [];
  for (const jour of [...jours.keys()].sort()) {
    if (derniere !== null && jour > derniere) {
      break;
    }
    const alors = moteur.reversions.version(fiche, jour, deces);
    const regles = alors === null ? {} : alors.parametres;
    if (regles.ressources !== "ecretement") {
      continue;
    }
    const recalcul = jours.get(jour);
    let venues = 0;
    for (const [quand, montant] of ulterieures) {
      if (quand <= jour) {
        venues += montant;
      }
    }
    let retenues;
    let facteur;
    if (recalcul) {
      const commencees = retraite === null || retraite <= jour;
      [retenues, facteur] = ressourcesDuPlafond(regles, conjoint,
        ressources - (commencees ? 0.0 : retraites), jour);
    } else {
      [retenues, facteur] = ressourcesDeLaPeriode(regles, conjoint, retraites, jour,
        retraitesEntieres(regles, regime, jour), deces);
    }
    const an = anneeDuPlafond(moteur, annee, dateEffet, jour);
    const [coefficient, fiabiliteCoefficient] = moteur.revalorisationsPensions.generale(
      `${String(annee).padStart(4, "0")}-12-31`, `${String(an).padStart(4, "0")}-12-31`,
      false, 0.0);
    const plafond = facteur * Number(regles.plafond_smic_heures)
      * moteur.macro.smic_horaire.valeur(an) / coefficient;
    const autres = bases(jour);
    const revue = Math.max(0.0, Math.min(entiere + venues, plafond - retenues - autres));
    if (apres.has(jour)
        && revue === (revisions.length > 0 ? revisions[revisions.length - 1][2]
          : servie + venues)) {
      // Les trois mois d'après le changement n'y changent rien.
      continue;
    }
    const fiabilite = Math.min(fiabiliteDepuisTexte(regles.fiabilite), fiabiliteCoefficient);
    revisions.push([jour, servie + venues, revue, fiabilite, retenues + autres]);
  }
  return revisions;
}

/**
 * La révision du jour `jour` compte-t-elle les retraites du survivant
 * entières, dès qu'elles ont commencé ? Au régime général avant le 30 juin
 * 2010, que la version dit (`retraites_entieres_a_la_revision`). Voir
 * `_retraites_entieres` du Python.
 */
function retraitesEntieres(parametres, regime, jour) {
  const jusquAu = (parametres.retraites_entieres_a_la_revision ?? {})[regime] ?? null;
  return jusquAu !== null && jour < String(jusquAu);
}

/**
 * Le jour `jour` compté en mois, chaque mois de trente jours, le 31 valant le
 * 30. Voir `_en_mois` du Python.
 */
function enMois(jour) {
  const quantieme = Math.min(Number(jour.slice(8, 10)), 30);
  return 12 * Number(jour.slice(0, 4)) + Number(jour.slice(5, 7)) - 1 + (quantieme - 1) / 30;
}

/**
 * Ce qu'une ressource de `montant` par an rapporte par an, en moyenne de
 * `debut` à `fin` (en mois), chacun de ses `changements`, `[jour, montant]`,
 * la portant à son montant à partir de son jour : ce montant même quand aucun
 * ne tombe dans la période. Voir `_percu` du Python.
 */
function percu(montant, changements, debut, fin) {
  let total = 0.0;
  let depuis = debut;
  let courant = montant;
  const tries = [...changements].sort((a, b) => (a[0] < b[0] ? -1 : 1));
  for (const [jour, nouveau] of tries) {
    const quand = enMois(jour);
    if (quand >= fin) {
      break;
    }
    if (quand > depuis) {
      total += courant * (quand - depuis);
      depuis = quand;
    }
    courant = Number(nouveau);
  }
  if (depuis === debut) {
    return courant;
  }
  return (total + courant * (fin - depuis)) / (fin - debut);
}

/** Ce que son activité rapporte par an au survivant, en moyenne de `debut` à `fin` (en mois). */
function activitePercue(conjoint, debut, fin) {
  const changements = [...(conjoint.variations_d_activite ?? [])];
  if ((conjoint.fin_d_activite ?? null) !== null) {
    changements.push([conjoint.fin_d_activite, 0.0]);
  }
  return percu(Number(conjoint.revenus_d_activite ?? 0.0), changements, debut, fin);
}

/** Ce que son nouveau conjoint apporte par an au survivant, de même. */
const apportPercu = (conjoint, debut, fin) => percu(
  Number(conjoint.ressources_du_nouveau_conjoint ?? 0.0),
  conjoint.variations_du_nouveau_conjoint ?? [], debut, fin);

/** Le survivant forme-t-il un ménage à la veille du jour `jour` ? */
const enMenage = (conjoint, jour) => (conjoint.nouvelle_union ?? null) !== null
  && ((conjoint.nouvelle_union_depuis ?? null) === null || conjoint.nouvelle_union_depuis < jour)
  && !venu(conjoint.nouvelle_union_fin, jour, false);

/**
 * Les ressources du survivant que retiennent sous le plafond de la version les
 * `mois` mois civils qui précèdent le jour `jour` — une révision, ou la date
 * d'effet —, par an, le facteur qui multiplie ce plafond, et s'il est celui du
 * ménage : `[ressources, facteur, menage]`. Ses revenus d'activité et ceux de
 * son nouveau conjoint tels que perçus, ses `retraites` pour ce qu'elles
 * servent depuis le jour où elles prennent effet, ou `entieres` dès qu'elles
 * ont commencé ; transposées sur la période depuis le dernier changement de sa
 * situation familiale qu'elle porte — le décès de l'assuré, `deces`, le ménage
 * formé ou défait ; ses revenus d'activité abattus quand il a l'âge de
 * l'abattement ce jour-là. Voir `_ressources_de_la_periode` du Python.
 */
function ressourcesDeLaPeriode(parametres, conjoint, retraites, jour, entieres, deces,
  mois = 3) {
  const fin = enMois(jour);
  let debut = fin - mois;
  const familiaux = [deces ?? null];
  if ((conjoint.nouvelle_union ?? null) !== null) {
    familiaux.push(conjoint.nouvelle_union_depuis ?? null, conjoint.nouvelle_union_fin ?? null);
  }
  for (const change of familiaux) {
    if (change !== null && change < jour) {
      debut = Math.max(debut, enMois(change));
    }
  }
  let activite = activitePercue(conjoint, debut, fin);
  const taux = parametres.abattement_activite;
  if (taux && activite
      && chrono.anneesRevolues(conjoint.naissance, jour)
        >= Math.trunc(Number(parametres.abattement_activite_age))) {
    activite -= Number(taux) * activite;
  }
  const retraite = conjoint.retraite ?? null;
  let servies;
  if (retraite === null) {
    servies = retraites;
  } else if (entieres) {
    servies = retraite < jour ? retraites : 0.0;
  } else {
    servies = percu(0.0, [[retraite, retraites]], debut, fin);
  }
  const retenues = activite + servies;
  const facteur = parametres.facteur_menage;
  return facteur === null || facteur === undefined || !enMenage(conjoint, jour)
    ? [retenues, 1.0, false]
    : [retenues + apportPercu(conjoint, debut, fin), Number(facteur), true];
}

/**
 * Le premier jour du mois où le survivant est présumé demander sa réversion :
 * celui qui précède sa date d'effet `dateEffet`, le mois du décès ou celui où
 * il atteint l'âge requis (présomption
 * `reversion_demandee_le_mois_avant_sa_date_d_effet`). Voir
 * `_mois_de_la_demande` du Python.
 */
function moisDeLaDemande(dateEffet) {
  let annee = Number(dateEffet.slice(0, 4));
  let mois = Number(dateEffet.slice(5, 7));
  if (mois === 1) {
    annee -= 1;
    mois = 12;
  } else {
    mois -= 1;
  }
  return `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`;
}

/**
 * Les ressources du survivant que la date d'effet `dateEffet` retient sous le
 * plafond de la version, par an, le facteur qui multiplie ce plafond, s'il est
 * celui du ménage, les mois de leur période de référence et les moments
 * examinés jusqu'à celui qu'ils précèdent : `[ressources, facteur, menage,
 * mois, moments]`. Celles des trois mois civils qui la précèdent, celles des
 * douze quand, avec les `reversions` des autres régimes de base, elles
 * excèdent le quart du plafond de `smic` horaire (R. 353-1) : les mois que la
 * version dit (`periodes_de_reference`), comptés comme à une révision. Avant
 * juillet 2004, ces mois précèdent les moments que la version dit, l'un après
 * l'autre (`ressources_examinees`) : la demande, le mois qui précède la date
 * d'effet, puis le décès, sous les paramètres `auDeces` de la version du
 * décès ; quand aucun ne remplit la condition, ceux du dernier. Le décès
 * d'avant la date `ressources_a_la_demande_pour_les_deces_avant`, quand la
 * réversion part depuis, ne retient que la demande (décret n° 71-123,
 * article 5 : avant le 1er mars 1971). La version qui
 * ne dit pas de mois compare sur l'année ses `ressources` de ce jour : 0 mois.
 * Voir `_ressources_a_la_date_d_effet` du Python.
 */
function ressourcesALaDateDEffet(parametres, conjoint, ressources, retraites, dateEffet, deces,
  regime, smic, reversions, auDeces = null, smicAu = null) {
  const periodes = parametres.periodes_de_reference ?? [];
  if (periodes.length === 0) {
    const [retenues, facteur, menage] = ressourcesDuPlafond(parametres, conjoint, ressources,
      dateEffet);
    return [retenues, facteur, menage, 0, ["date_d_effet"], smic];
  }
  let examinees = null;
  const examines = [];
  const avant = parametres.ressources_a_la_demande_pour_les_deces_avant ?? null;
  const moments = avant !== null && deces < avant && dateEffet >= avant ? ["demande"]
    : (parametres.ressources_examinees ?? []).length > 0
      ? parametres.ressources_examinees : ["date_d_effet"];
  for (const moment of moments) {
    examines.push(String(moment));
    const regles = moment === "deces" ? (auDeces ?? parametres) : parametres;
    const jour = { date_d_effet: dateEffet, demande: moisDeLaDemande(dateEffet),
      deces: `${deces.slice(0, 8)}01` }[moment];
    const entieres = retraitesEntieres(regles, regime, jour);
    const smicDuMoment = smicAu === null ? smic : smicAu(jour, regles);
    const propres = regles.periodes_de_reference ?? [];
    for (const periode of propres.length > 0 ? propres : periodes) {
      const mois = Math.trunc(Number(periode));
      const [retenues, facteur, menage] = ressourcesDeLaPeriode(regles, conjoint, retraites,
        jour, entieres, deces, mois);
      examinees = [retenues, facteur, menage, mois, [...examines], smicDuMoment];
      if (retenues + reversions
          <= facteur * Number(regles.plafond_smic_heures) * smicDuMoment) {
        return examinees;
      }
    }
  }
  return examinees;
}

/** Le premier jour du troisième mois qui suit celui de `jour`. */
function troisMoisApres(jour) {
  return moisSuivant(moisSuivant(moisSuivant(jour)));
}

/**
 * Le premier jour du premier mois dont les trois mois qui précèdent suivent
 * tous le jour `jour`. Voir `_apres_les_trois_mois` du Python.
 */
function apresLesTroisMois(jour) {
  const trois = troisMoisApres(jour);
  return jour.slice(8, 10) === "01" ? trois : moisSuivant(trois);
}

/**
 * La génération de qui est né le jour `naissance`, comme les tables par
 * génération la lisent. Voir `_generation` du Python.
 */
function generationDe(naissance) {
  return Math.round((Number(naissance.slice(0, 4))
    + (Number(naissance.slice(5, 7)) - 1) / 12) * 1000) / 1000;
}

/**
 * Le jour d'où la réversion soumise aux règles de ressources n'est plus
 * révisable (R. 353-1-1) : trois mois après la retraite que le survivant date,
 * ou sa date d'effet quand il en jouit depuis plus longtemps ; sa date d'effet
 * quand il a, sans la dater, des `retraites` ; `null` quand il travaille sans
 * les avoir liquidées, ou qu'il a commencé une activité avant ; sinon, le
 * premier jour du mois qui suit l'âge légal de sa génération. Voir
 * `_derniere_revision` du Python.
 */
function derniereRevision(moteur, conjoint, dateEffet, retraites) {
  const retraite = conjoint.retraite ?? null;
  if (retraite !== null) {
    const trois = troisMoisApres(retraite);
    return trois > dateEffet ? trois : dateEffet;
  }
  if (retraites > 0) {
    return dateEffet;
  }
  if (conjoint.revenus_d_activite) {
    return null;
  }
  // L'âge légal du conjoint survivant, le sien, et non celui de l'assuré.
  const age = ageLegalDuConjointSurvivant(moteur, conjoint.naissance);
  if (age === null) {
    return null;
  }
  const legal = moisSuivant(atteintA(conjoint.naissance, age[0]));
  const fige = legal > dateEffet ? legal : dateEffet;
  if ((conjoint.variations_d_activite ?? []).some(
    ([quand, montant]) => montant > 0 && quand < fige)) {
    // Une activité commencée avant : voir le Python.
    return null;
  }
  return fige;
}

/**
 * Les versions de la majoration forfaitaire pour enfant, dans l'ordre de leurs
 * dates : `[début, fin, paramètres]`, la fin exclue. Voir
 * `_versions_de_la_charge` du Python.
 */
function versionsDeLaCharge(fiche) {
  const bornees = fiche.versions.map((version) => [
    ...(version.bornes["liquidation.date_effet"] ?? [null, null]), version.parametres]);
  bornees.sort(([a], [b]) => ((a ?? "") < (b ?? "") ? -1 : ((a ?? "") > (b ?? "") ? 1 : 0)));
  return bornees;
}

/**
 * Des périodes `[début, fin)`, réunies quand elles se chevauchent ou se
 * touchent, dans l'ordre. Voir `_reunir` du Python.
 */
function reunir(periodes) {
  const triees = [...periodes].sort(([a, b], [c, d]) => (a < c ? -1 : a > c ? 1
    : b < d ? -1 : b > d ? 1 : 0));
  const reunies = [];
  for (const [debut, fin] of triees) {
    const derniere = reunies[reunies.length - 1];
    if (derniere !== undefined && debut <= derniere[1]) {
      derniere[1] = derniere[1] > fin ? derniere[1] : fin;
    } else {
      reunies.push([debut, fin]);
    }
  }
  return reunies;
}

/**
 * Les jours, depuis `depuis`, où l'enfant né le `naissance` est à la charge du
 * survivant, en périodes `[début, fin)` : sous l'âge de la version en vigueur
 * chaque jour (R. 353-9, R. 313-12, R. 161-4), et pendant ses `prolongations`
 * sous vingt ans. Voir `_jours_a_charge` du Python.
 */
function joursACharge(fiche, naissance, depuis, prolongations) {
  const periodes = [];
  for (const [debut, fin, parametres] of versionsDeLaCharge(fiche)) {
    const ans = parametres.enfant_moins_de_ans ?? null;
    if (ans === null) {
      continue;
    }
    const de = [debut ?? depuis, depuis, naissance].reduce((a, b) => (a > b ? a : b));
    if (fin !== null && de >= fin) {
      continue;
    }
    const limites = [[de, chrono.plusAns(naissance, Math.trunc(Number(ans)))]];
    const prolonge = parametres.enfant_prolonge_moins_de_ans ?? null;
    if (prolonge !== null) {
      const vingtAns = chrono.plusAns(naissance, Math.trunc(Number(prolonge)));
      for (const [depuisLe, jusquAu] of prolongations) {
        limites.push([de > depuisLe ? de : depuisLe,
          jusquAu === null || vingtAns < jusquAu ? vingtAns : jusquAu]);
      }
    }
    for (const [de_, limite] of limites) {
      const jusquA = fin !== null && fin < limite ? fin : limite;
      if (de_ < jusquA) {
        periodes.push([de_, jusquA]);
      }
    }
  }
  return reunir(periodes);
}

/**
 * Les périodes `[début, fin)` où la part d'un enfant est servie : dès la date
 * d'effet, dès le 1er janvier 1988 quand la majoration naît après elle, sinon
 * le premier jour du mois qui suit (R. 353-10) ; jusqu'au premier jour du mois
 * qui suit la fin de la charge. Voir `_parts_de_l_enfant` du Python.
 */
function partsDeLEnfant(jours, dateEffet, creation) {
  const parts = [];
  for (const [de, jusquA] of jours) {
    const debut = de === dateEffet || de === creation ? de : moisSuivant(de);
    const fin = moisSuivant(jusquA);
    if (debut < fin) {
      parts.push([debut, fin]);
    }
  }
  return parts;
}

/**
 * La majoration forfaitaire ENTIÈRE pour enfant à charge (L. 353-5) : `[montant
 * annuel par enfant aux euros de annee, fiabilité, les périodes [début, fin) où
 * la part de chaque enfant est servie, dans l'ordre]` ; `null` quand elle n'est
 * jamais due. Elle s'attribue le jour où la première part commence ; toute
 * entière, elle cesse le mois qui suit la retraite du survivant, ou, avant
 * juillet 2004, l'union où il entre. Voir `_majoration_forfaitaire_enfants` du
 * Python.
 */
function majorationForfaitaireEnfants(moteur, carriere, conjoint, retraitesPersonnelles,
  dateEffet, annee) {
  const table = moteur.reversions;
  const fiche = table.fiche(MAJORATION_FORFAITAIRE);
  if (fiche === null) {
    return null;
  }
  const deces = carriere.deces ?? dateEffet;
  const debuts = versionsDeLaCharge(fiche)
    .filter(([debut, , parametres]) => parametres.servie && debut !== null)
    .map(([debut]) => debut);
  const creation = debuts.length === 0 ? null
    : debuts.reduce((a, b) => (a < b ? a : b));
  const parts = carriere.naissancesDesEnfants.flatMap(([enfant, naissance]) => partsDeLEnfant(
    joursACharge(fiche, naissance, dateEffet,
      chrono.prolongationsDeLaCharge(carriere.chronologie, enfant)), dateEffet, creation));
  if (parts.length === 0) {
    return null;
  }
  const attribution = parts.map(([debut]) => debut).reduce((a, b) => (a < b ? a : b));
  if (retraitesAu(conjoint, retraitesPersonnelles, attribution) > 0) {
    return null;
  }
  const version = table.version(fiche, attribution, deces);
  const parametres = version === null ? {} : version.parametres;
  if (!parametres.servie) {
    return null;
  }
  if (parametres.age_maximum !== null && parametres.age_maximum !== undefined
      && chrono.anneesRevolues(conjoint.naissance, attribution)
        >= Number(parametres.age_maximum)) {
    return null;
  }
  if (parametres.age_du_taux_plein) {
    const age = moteur.agesAnnulationDecote.age(generationDe(conjoint.naissance));
    if (age === null || atteintA(conjoint.naissance, age[0]) <= attribution) {
      return null;
    }
  }
  if (parametres.refusee_en_couple && conjoint.nouvelle_union !== null
      && conjoint.nouvelle_union !== undefined
      && (conjoint.nouvelle_union_depuis ?? dateEffet) <= attribution
      && !venu(conjoint.nouvelle_union_fin, attribution, true)) {
    return null;
  }
  let parEnfant = table.majorationEnfant(annee);
  if (parEnfant === null) {
    const anneeDeLAttribution = Number(attribution.slice(0, 4));
    const premiere = table.majorationEnfant(anneeDeLAttribution);
    if (premiere === null) {
      return null;
    }
    const [coefficient, fiabiliteCoefficient] = moteur.revalorisationsPensions.generale(
      `${String(annee).padStart(4, "0")}-12-31`,
      `${String(anneeDeLAttribution).padStart(4, "0")}-12-31`, false, null);
    parEnfant = [premiere[0] / coefficient, Math.min(premiere[1], fiabiliteCoefficient)];
  }
  // Ce qui l'arrête toute entière : sa propre retraite, puis, avant juillet
  // 2004, l'union où il entre après l'attribution.
  const arrets = [];
  if (conjoint.retraite !== null && conjoint.retraite !== undefined
      && conjoint.retraite > attribution) {
    arrets.push(moisSuivant(conjoint.retraite));
  }
  const union = conjoint.nouvelle_union_depuis ?? null;
  if (conjoint.nouvelle_union !== null && conjoint.nouvelle_union !== undefined
      && union !== null && union > attribution) {
    const alors = table.version(fiche, union, deces);
    if (alors !== null && alors.parametres.refusee_en_couple) {
      arrets.push(moisSuivant(union));
    }
  }
  const arret = arrets.length === 0 ? null : arrets.reduce((a, b) => (a < b ? a : b));
  const servies = parts.filter(([debut]) => arret === null || debut < arret)
    .map(([debut, fin]) => [debut, arret === null || fin < arret ? fin : arret]);
  servies.sort(([a, b], [c, d]) => (a < c ? -1 : a > c ? 1 : b < d ? -1 : b > d ? 1 : 0));
  return [parEnfant[0], Math.min(parEnfant[1], fiabiliteDepuisTexte(parametres.fiabilite)),
    servies];
}

/**
 * La dernière année cotisée de l'assuré dans chaque régime, jusqu'à l'année
 * `jusquA` : celle de sa dernière affiliation. Voir `_dernieres_affiliations`
 * du Python.
 */
function dernieresAffiliations(moteur, carriere, jusquA) {
  const dernieres = new Map();
  for (const ligne of carriere.lignes) {
    if (!ligne.cotise || ligne.annee > jusquA) {
      continue;
    }
    for (const code of regimesDe(moteur, ligne, ligne.annee,
      moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee), ligne.revenu,
      moteur.macro.plafond_securite_sociale.valeur(ligne.annee))) {
      dernieres.set(code, Math.max(dernieres.get(code) ?? 0, ligne.annee));
    }
  }
  return dernieres;
}

/**
 * Le régime qui sert la majoration pour enfant, parmi les `candidats` : celui
 * de la dernière affiliation, puis la plus longue durée d'assurance, puis la
 * réversion la plus élevée, le régime général enfin (D. 173-21-1, D. 173-21-7,
 * R. 173-17-3 ; circulaire Cnav n° 76/88, fiche n° 7). Voir
 * `_regime_de_la_majoration` du Python.
 */
function regimeDeLaMajoration(moteur, carriere, candidats, jusquA, durees, reduites) {
  if (candidats.length < 2) {
    return candidats[0] ?? null;
  }
  const dernieres = dernieresAffiliations(moteur, carriere, jusquA);
  const cle = (regime) => [dernieres.get(regime) ?? 0, (durees ?? {})[regime] ?? 0,
    reduites.get(regime)[0], regime === "regime_general" ? 1 : 0];
  let choisi = candidats[0];
  for (const regime of candidats.slice(1)) {
    const [a, b] = [cle(regime), cle(choisi)];
    const premier = a.findIndex((valeur, i) => valeur !== b[i]);
    if (premier >= 0 && a[premier] > b[premier]) {
      choisi = regime;
    }
  }
  return choisi;
}

/**
 * Les majorations forfaitaires qui relèvent la réversion attribuée avant leur
 * date — 4 % au 1er décembre 1982, 3,846 % au 1er janvier 1995 —, chacune ce
 * qu'elle ajoute à la réversion portée au minimum et ramenée au maximum,
 * `[jour, montant]`. Voir `_majorations_ulterieures` du Python.
 */
function majorationsUlterieures(parametres, dateEffet, calcule, minimum, maximum,
  personnelles = [], autres = 0.0) {
  // `autres` : les réversions que le minimum compte avec elle (D. 634-14), que
  // les majorations de la réversion relèvent aussi ; le maximum suit les
  // siennes, de 50 à 52 puis 54 % du maximum des pensions : voir le Python.
  const servie = (facteur, propre) => {
    const montant = Math.max(minimum - autres * propre, calcule * facteur);
    return maximum > 0 ? Math.min(montant, maximum * propre) : montant;
  };
  // Celles de la pension du défunt passent, le même jour, avant celle de la
  // réversion : voir le Python.
  const datees = [
    ...personnelles.filter(([jour]) => jour > dateEffet).map(([jour, taux]) => [jour, 0, taux]),
    ...(parametres.majorations_forfaitaires ?? [])
      .filter((majoration) => String(majoration.date) > dateEffet)
      .map((majoration) => [String(majoration.date), 1, Number(majoration.taux)]),
  ];
  datees.sort((a, b) => (a[0] < b[0] ? -1 : a[0] > b[0] ? 1
    : a[1] !== b[1] ? a[1] - b[1] : a[2] - b[2]));
  const ecrites = [];
  let facteur = 1.0;
  let propre = 1.0;
  for (const jour of [...new Set(datees.map(([quand]) => quand))]) {
    let nouveau = facteur;
    let nouveauPropre = propre;
    for (const [, sorte, taux] of datees.filter(([quand]) => quand === jour)) {
      nouveau *= 1 + taux;
      if (sorte === 1) {
        nouveauPropre *= 1 + taux;
      }
    }
    ecrites.push([jour, servie(nouveau, nouveauPropre) - servie(facteur, propre)]);
    facteur = nouveau;
    propre = nouveauPropre;
  }
  return ecrites;
}

/**
 * Le régime de chacun des régimes du minimum pour la liquidation de l'année
 * `annee` : sa tête de succession, ou celle des régimes alignés sous la
 * liquidation unique ; les droits d'avant 1973 de chaque caisse avec le régime
 * qui leur succède, quand la version compte leur réversion avec la sienne pour
 * le minimum (D. 634-14). Une `Map`, dans l'ordre de `REGIMES_DU_MINIMUM` :
 * voir le Python.
 */
function groupesDuMinimum(moteur, parametres, lura, annee) {
  const groupes = new Map();
  for (const code of REGIMES_DU_MINIMUM) {
    if (lura && REGIMES_ALIGNES.has(code)) {
      groupes.set(code, REGIMES_ALIGNES_TETE);
    } else {
      groupes.set(code, moteur.catalogue.contient(code)
        ? teteDeSuccession(moteur, code, annee) : code);
    }
  }
  if (parametres.minimum_avec_les_droits_d_avant_1973) {
    for (const [code, successeur] of Object.entries(parametres.droits_d_avant_1973 ?? {})) {
      groupes.set(code, groupes.get(successeur) ?? successeur);
    }
  }
  return groupes;
}

/**
 * La part du minimum de D. 353-1 que sert la réversion de `regime` : entière
 * avant le 1er décembre 1982 ; ensuite, autant de soixantièmes que le défunt a
 * de trimestres dans le régime, soixante au plus ; depuis le 1er juillet 2004,
 * sa durée dans le régime rapportée à celle de tous les régimes alignés quand
 * elles dépassent ensemble soixante trimestres dans plusieurs. Le régime est
 * celui de `groupes` (`groupesDuMinimum`). Sans durées dites, la part entière.
 * Voir le Python.
 */
function partDuMinimum(parametres, regime, durees, groupes) {
  if (!parametres.minimum_proratise || durees === null) {
    return 1.0;
  }
  const seuil = Number(parametres.minimum_trimestres);
  const dureesDesGroupes = new Map();
  for (const [code, groupe] of groupes) {
    dureesDesGroupes.set(groupe, (dureesDesGroupes.get(groupe) ?? 0) + (durees[code] ?? 0));
  }
  const propre = Number(groupes.has(regime) ? dureesDesGroupes.get(groupes.get(regime))
    : (durees[regime] ?? 0));
  const alignes = [...dureesDesGroupes.values()].filter((d) => d > 0);
  let total = 0;
  for (const duree of alignes) {
    total += duree;
  }
  if (parametres.minimum_tous_regimes && alignes.length > 1 && total > seuil) {
    return propre / total;
  }
  return Math.min(1.0, propre / seuil);
}

/**
 * Le changement du jour `jour` — le ménage formé ou défait, l'activité cessée,
 * des ressources qui varient — compte-t-il le jour `date` ? Venu avant, oui ;
 * ce jour même, seulement quand `leJourMeme`. Voir `_venu` du Python.
 */
function venu(jour, date, leJourMeme) {
  return jour !== null && jour !== undefined && (jour < date || (leJourMeme && jour === date));
}

/**
 * Ce que son activité rapporte par an au survivant le jour `date` : les revenus
 * qu'il déclare au décès, rien une fois qu'elle a cessé, ou ceux de la dernière
 * de ses variations venue. Voir `_activite_au` du Python.
 */
function activiteAu(conjoint, date, leJourMeme) {
  let activite = Number(conjoint.revenus_d_activite ?? 0.0);
  const changements = [...(conjoint.variations_d_activite ?? [])];
  if ((conjoint.fin_d_activite ?? null) !== null) {
    changements.push([conjoint.fin_d_activite, 0.0]);
  }
  changements.sort((a, b) => (a[0] < b[0] ? -1 : 1));
  for (const [quand, montant] of changements) {
    if (venu(quand, date, leJourMeme)) {
      activite = Number(montant);
    }
  }
  return activite;
}

/**
 * Ce que son nouveau conjoint apporte par an au ménage du survivant le jour
 * `date` : ce qu'il déclare à leur union, ou la dernière de ses variations
 * venue. Voir `_apport_au` du Python.
 */
function apportAu(conjoint, date, leJourMeme) {
  let apport = Number(conjoint.ressources_du_nouveau_conjoint ?? 0.0);
  for (const [quand, montant] of conjoint.variations_du_nouveau_conjoint ?? []) {
    if (venu(quand, date, leJourMeme)) {
      apport = Number(montant);
    }
  }
  return apport;
}

/**
 * Les ressources du survivant que retient le plafond de la version, le facteur
 * qui multiplie ce plafond, et s'il est celui du ménage : `[ressources,
 * facteur, menage]`. Ses revenus d'activité de ce jour — ceux qu'il déclare au
 * décès, rien une fois son activité cessée, ceux qu'une variation leur
 * substitue —, abattus de 30 % quand il a cinquante-cinq ans à la date
 * d'effet ; celles de son nouveau conjoint en plus, de ce jour, sous le
 * plafond du ménage, quand il vit en couple et que la version dit ce facteur,
 * le ménage formé et pas encore défait. Chaque changement compte venu avant la
 * date d'effet, ou ce jour même quand `leJourMeme`. Voir
 * `_ressources_du_plafond` du Python.
 */
function ressourcesDuPlafond(parametres, conjoint, ressources, dateEffet, leJourMeme = true) {
  let retenues = ressources;
  const declares = Number(conjoint.revenus_d_activite ?? 0.0);
  const activite = activiteAu(conjoint, dateEffet, leJourMeme);
  if (activite !== declares) {
    // Ses revenus d'activité de ce jour remplacent, dans ses ressources, ceux
    // qu'il déclare au décès.
    retenues = retenues - Math.min(retenues, declares) + activite;
  }
  const taux = parametres.abattement_activite;
  if (taux && activite
      && chrono.anneesRevolues(conjoint.naissance, dateEffet)
        >= Math.trunc(Number(parametres.abattement_activite_age))) {
    retenues -= Number(taux) * Math.min(retenues, activite);
  }
  const facteur = parametres.facteur_menage;
  const union = conjoint.nouvelle_union_depuis ?? null;
  const formee = union === null || venu(union, dateEffet, leJourMeme);
  if (facteur === null || facteur === undefined
      || conjoint.nouvelle_union === null || conjoint.nouvelle_union === undefined || !formee
      || venu(conjoint.nouvelle_union_fin, dateEffet, leJourMeme)) {
    return [retenues, 1.0, false];
  }
  return [retenues + apportAu(conjoint, dateEffet, leJourMeme), Number(facteur), true];
}

/**
 * La majoration de 11,1 % des réversions des régimes alignés (L. 353-6),
 * écrite dans `lignes`, une fois toutes les réversions chiffrées :
 * `retraitesPersonnelles`, les ressources du survivant hors de ses revenus
 * d'activité. Voir `_majorer_les_petites_retraites` du Python.
 */
function majorerLesPetitesRetraites(moteur, lignes, reduites, conjoint, retraitesPersonnelles,
  annee) {
  const eligibles = [...reduites].filter(([, [montant, parametres]]) => montant > 0
    && parametres.majoration_taux !== null && parametres.majoration_taux !== undefined);
  const plafond = moteur.reversions.plafondMajoration(annee);
  const age = moteur.agesAnnulationDecote.age(generationDe(conjoint.naissance));
  if (eligibles.length === 0 || plafond === null || age === null) {
    return;
  }
  const debut = auTauxPlein(conjoint.naissance, age[0]);
  // Ses réversions, revues par la limite de cumul ou sous le plafond de
  // ressources quand sa retraite les suit.
  let servies = 0;
  for (const ligne of lignes.values()) {
    servies += ligne.montant - ligne.reduction_du_cumul - ligne.reduction_de_la_revision;
  }
  const retraites = retraitesPersonnelles + servies;
  const theoriques = new Map(eligibles.map(([regime, [montant, parametres]]) => [
    regime, Number(parametres.majoration_taux) * montant]));
  const marge = 4 * plafond[0] - retraites;
  let total = 0;
  for (const majoration of theoriques.values()) {
    total += majoration;
  }
  if (marge <= 0 || total <= 0) {
    return;
  }
  const servie = Math.min(total, marge);
  let reversions = 0;
  for (const [, [montant]] of eligibles) {
    reversions += montant;
  }
  for (const [regime, [montant]] of eligibles) {
    const majoration = servie === total ? theoriques.get(regime) : servie * montant / reversions;
    const ligne = lignes.get(regime);
    const effet = [debut, DEBUT_DE_LA_MAJORATION, ligne.date_effet].reduce(
      (a, b) => (a > b ? a : b));
    const comprise = effet <= ligne.date_effet;
    lignes.set(regime, ligne.avec({
      montant: ligne.montant + (comprise ? majoration : 0.0),
      majoration_petites_retraites: majoration,
      majoration_petites_retraites_effet: effet,
      fiabilite: Math.min(ligne.fiabilite, plafond[1], age[1]),
    }));
  }
}

/**
 * Ce que garde au moins la réversion entière de la SNCF, aux euros de
 * `annee`, et sa fiabilité, `[montant, fiabilité]` : la part
 * `part_du_minimum_de_pension` du minimum de pension de l'article 15, IV,
 * quand la pension de l'agent, `base`, a été portée au minimum à sa
 * liquidation — `portee` —, ou lui est supérieure ; `null` sans lui. Voir
 * `_minimum_de_pension` du Python.
 */
function minimumDePension(moteur, parametres, base, annee, portee = false) {
  const part = parametres.part_du_minimum_de_pension;
  const ancre = moteur.reversions.minimumPensionSncf(annee);
  if (part === null || part === undefined || ancre === null) {
    return null;
  }
  const [depuis, montant, fiabilite] = ancre;
  const [coefficient, fiabiliteDuCoefficient] = moteur.revalorisationsPensions.generale(
    `${String(depuis).padStart(4, "0")}-12-31`, `${String(annee).padStart(4, "0")}-12-31`,
    false, montant / 12);
  if (!portee && base < montant * coefficient) {
    return null;
  }
  return [Number(part) * montant * coefficient, Math.min(fiabilite, fiabiliteDuCoefficient)];
}

/** Ce que la ligne `ligne` sert par an au survivant le jour `jour`, ce qui l'a changée depuis compris. */
function ligneAu(ligne, jour) {
  if (ligne.date_effet === null || jour < ligne.date_effet
      || (ligne.fin !== null && jour >= ligne.fin)) {
    return 0.0;
  }
  const venu = (quand, montant) => (quand !== null && quand > ligne.date_effet && quand <= jour
    ? montant : 0.0);
  return ligne.montant - servieAu(0.0, ligne.revisions, jour)
    - venu(ligne.cumul_effet, ligne.reduction_du_cumul)
    + venu(ligne.majoration_petites_retraites_effet, ligne.majoration_petites_retraites)
    + ligne.majorations_forfaitaires.reduce((s, [quand, montant]) => s + venu(quand, montant), 0.0)
    + servieAu(ligne.majoration_forfaitaire_enfants, ligne.majoration_forfaitaire_enfants_etapes, jour)
    - ligne.majoration_forfaitaire_enfants;
}

/** La moyenne sur l'année civile `annee` de ce que `servie` dit de chaque premier du mois. */
function surLAnnee(annee, servie) {
  let total = 0.0;
  for (let mois = 1; mois <= MOIS_PAR_AN; mois += 1) {
    total += servie(`${annee}-${String(mois).padStart(2, "0")}-01`);
  }
  return total / MOIS_PAR_AN;
}

/**
 * Les revenus par an du survivant sur l'année civile `annee`, ses réversions à part : son activité, ses
 * `retraites` depuis leur jour, et, dans un `menage`, ceux de son nouveau conjoint. L'année entière, que le
 * ménage s'y soit formé ou non : le décès et l'union n'y ouvrent pas de période, comme au régime général.
 */
function revenusDeLAnnee(conjoint, retraites, annee, menage) {
  const [debut, fin] = [enMois(`${annee}-01-01`), enMois(`${annee + 1}-01-01`)];
  return activitePercue(conjoint, debut, fin)
    + percu(0.0, [[conjoint.retraite ?? `${annee}-01-01`, retraites]], debut, fin)
    + (menage ? apportPercu(conjoint, debut, fin) : 0.0);
}

/** La dernière année où quelque chose change dans les revenus du survivant ou dans ses `lignes`. */
function dernierChangement(conjoint, lignes) {
  const jours = (etapes) => (etapes ?? []).map(([jour]) => jour);
  return Math.max(...[
    conjoint.retraite, conjoint.fin_d_activite, conjoint.nouvelle_union_depuis,
    conjoint.nouvelle_union_fin, ...jours(conjoint.variations_d_activite),
    ...jours(conjoint.variations_du_nouveau_conjoint),
    ...lignes.flatMap((ligne) => [ligne.date_effet, ligne.fin, ligne.cumul_effet,
      ligne.majoration_petites_retraites_effet, ...jours(ligne.revisions),
      ...jours(ligne.majorations_forfaitaires),
      ...jours(ligne.majoration_forfaitaire_enfants_etapes)]),
  ].map((jour) => Number(jour?.slice(0, 4) ?? 0)));
}

/** La carrière de l'agent mort avant son départ, arrêtée à son décès : ses mois entiers d'avant. */
function avantSonDeces(carriere, deces) {
  const mois = chrono.moisDe(deces);
  return carriere.arreteeAuDeces(mois, mois);
}

/**
 * Le régime servait-il déjà une pension au défunt, le jour de sa mort ? La sienne, ouverte à son départ, avant
 * lui ou après, selon ce qu'il en a demandé ; aux industries électriques et gazières, celle d'invalidité aussi.
 */
const pensionnePar = (moteur, carriere, regime, deces) => departs(moteur, carriere)
  .some((depart) => depart.dateEffet <= deces && (depart.unique || depart.regimes.has(regime)))
  || (regime === minimumIeg.REGIME
    && situationDeLAgent(moteur, avantSonDeces(carriere, deces)).invalide !== null);

/**
 * Le jour où s'ouvre la réversion d'un régime, et la version de sa fiche ce jour-là : le mois qui suit le décès ;
 * le trimestre qui le suit, quand le pensionné était payé au trimestre, d'avance, et garde celui où il meurt
 * (`effet_au_trimestre_suivant`) ; `veuf_depuis`, pour le veuf que la version du décès ne servait pas.
 */
function ouvertureEtVersion(moteur, fiche, carriere, regime, deces) {
  const lendemain = moisSuivant(deces);
  const version = moteur.reversions.version(fiche, lendemain, deces);
  const { effet_au_trimestre_suivant: parTrimestre, veuf_depuis: veufDepuis } = version.parametres;
  if (veufDepuis && carriere.conjoint.sexe !== "F") {
    return [String(veufDepuis), moteur.reversions.version(fiche, veufDepuis, veufDepuis)];
  }
  if (!parTrimestre || !pensionnePar(moteur, carriere, regime, deces)) {
    return [lendemain, version];
  }
  const ouverture = trimestreSuivant(deces);
  return [ouverture, moteur.reversions.version(fiche, ouverture, deces)];
}

/**
 * Ce que la branche des industries électriques et gazières sert au survivant, à la date d'effet de sa
 * réversion, puis chaque année où cela change : elle y ajoute 4 % de la pension de l'agent (annexe 3 au
 * statut national, article 23), et la porte au minimum de ses années de services (article 19, II), l'un
 * et l'autre depuis le 1er juillet 2008, sous un plafond de ressources « appréciées sur l'année civile
 * précédente » : les revenus du survivant, ceux de son nouveau conjoint, et les réversions que `rendue`
 * lui sert, celle de la branche comprise. Les 4 % comptent dans celles du minimum, non dans les leurs.
 * Chacun des `releves` de son salaire minimal, `[[jour, facteur], …]`, relève la pension que tout cela lit
 * (article 19, I ; `salaire_minimal_ieg.js`). Chaque échéance : `{ jour, montant, complement, garanti,
 * porte, ressources, plafond, menage, releve }`, en euros de l'année des montants, et sa `fiabilite` ;
 * `null` sans réversion de la branche.
 */
function echeancesDesIeg(moteur, rendue, carriere, releves) {
  const ligne = rendue.regimes.find(({ fiche, montant }) => fiche === "reversion_ieg" && montant > 0);
  const [depuis, ...redactions] = minimumIeg.debutsDuMinimum(moteur);
  if (ligne === undefined || depuis === undefined) {
    return null;
  }
  const { conjoint } = carriere;
  const { annee, deces } = rendue;
  const { date_effet: effet, fin } = ligne;
  const annees = minimumIeg.anneesDuMinimum(moteur,
    rendue.avant_le_depart ? avantSonDeces(carriere, deces) : carriere);
  const autres = rendue.regimes.filter((autre) => autre !== ligne);
  const retraites = rendue.ressources
    - Math.min(rendue.ressources, Number(conjoint.revenus_d_activite ?? 0.0));
  const pension = ligne.base * ligne.part;
  const releveAu = (jour) => servieAu(1.0, releves, jour);
  const propreAu = (jour) => (ligne.taux * pension + ligne.majoration) * releveAu(jour);
  // La date d'effet, le 1er juillet 2008 quand elle le précède, la première mensualité de chaque
  // nouvelle rédaction, et chaque 1er janvier : jusqu'au dernier SMIC paru, celui de l'année qui
  // vient au plus, et trois ans après le dernier changement, que comptent l'année même, la suivante
  // et, par les 4 %, celle d'après.
  const ouvert = effet > depuis ? effet : depuis;
  const jours = [effet, ouvert, ...redactions
    .map((jour) => (jour.endsWith("-01") ? jour : moisSuivant(jour))).filter((jour) => jour > ouvert)];
  const derniere = Math.max(moteur.parametres.annee_courante + 1,
    dernierChangement(conjoint, rendue.regimes) + 3);
  for (let an = Number(ouvert.slice(0, 4)) + 1; an <= derniere; an += 1) {
    jours.push(`${an}-01-01`);
  }
  const enCours = (jour) => jour >= effet && (fin === null || jour < fin);
  const echeances = [];
  for (const jour of [...new Set(jours)].filter(enCours).sort()) {
    const regle = minimumIeg.regleDuMinimum(moteur, jour);
    if (!regle.existe) {
      echeances.push({ jour, montant: propreAu(jour), complement: 0.0, garanti: 0.0, porte: 0.0,
        ressources: 0.0, plafond: 0.0, menage: false, releve: false, fiabilite: Fiabilite.CERTIFIEE });
      continue;
    }
    const precedente = Number(jour.slice(0, 4)) - 1;
    const menage = enMenage(conjoint, jour);
    const ressources = revenusDeLAnnee(conjoint, retraites, precedente, menage)
      + surLAnnee(precedente, (quand) => (enCours(quand) ? propreAu(quand) : 0.0)
        + autres.reduce((somme, autre) => somme + ligneAu(autre, quand), 0.0));
    const complements = echeances.map((echeance) => [echeance.jour, echeance.complement]);
    const avecLesQuatre = ressources + surLAnnee(precedente, (quand) => (
      enCours(quand) ? servieAu(0.0, complements, quand) : 0.0));
    // Les barèmes de cette échéance, en euros de l'année des montants.
    const an = anneeDuPlafond(moteur, annee, effet, jour);
    const [coefficient] = generaleDuRegime(moteur, ligne.regime, `${annee}-12-31`, `${an}-12-31`,
      false, 0.0);
    const plafond = (condition) => minimumIeg.plafondDesRessources(moteur, condition, an, menage)
      / coefficient;
    const garanti = minimumIeg.minimumAnnuel(moteur, annees, `${an}-12-31`) / coefficient * ligne.part;
    const { complement_de_reversion: quatre } = regle;
    const propre = propreAu(jour);
    const complement = ressources <= plafond(quatre) ? quatre.taux * pension * releveAu(jour) : 0.0;
    const manque = Math.max(0.0, garanti - propre - complement);
    const porte = avecLesQuatre <= plafond(regle) ? manque : 0.0;
    // Ce que la ligne montre : la condition du minimum quand il est en jeu et que les 4 % sont acquis,
    // la leur sinon.
    const duMinimum = complement > 0 && manque > 0;
    echeances.push({ jour, montant: propre + complement + porte, complement, garanti, porte,
      ressources: duMinimum ? avecLesQuatre : ressources, plafond: plafond(duMinimum ? regle : quatre),
      menage, releve: releves.some(([quand]) => quand === jour),
      fiabilite: fiabiliteDepuisTexte(regle.fiabilite) });
  }
  // Au centime près : l'année qui sert ce que servait la précédente ne révise rien.
  return echeances.filter(({ montant }, rang) => (
    rang === 0 || Math.abs(montant - echeances[rang - 1].montant) > 0.01));
}

/** La réversion de la branche des industries électriques et gazières, servie à ces `echeances`. */
function reversionRevue(ligne, echeances) {
  if (echeances === null || ligne.montant <= 0) {
    return ligne;
  }
  const [premiere, ...suivantes] = echeances;
  const revisions = suivantes.map(({ jour, montant }) => [jour, premiere.montant - montant]);
  const [effet, reduction] = revisions.at(-1) ?? [null, 0.0];
  return ligne.avec({
    montant: premiere.montant, prestation_complementaire: premiere.complement,
    minimum: premiere.garanti, motif: premiere.porte > 0 ? "minimum" : ligne.motif,
    plafond: premiere.plafond, ressources_retenues: premiere.ressources,
    plafond_du_menage: premiere.menage, revisions, revision_effet: effet,
    reduction_de_la_revision: reduction,
    ressources_des_revisions: suivantes.map(({ jour, ressources }) => [jour, ressources]),
    releves_du_salaire_minimal: suivantes.filter(({ releve }) => releve).map(({ jour }) => jour),
    fiabilite: Math.min(ligne.fiabilite, ...echeances.map(({ fiabilite }) => fiabilite)),
  });
}

/**
 * Les enfants nés au décès qui n'ont pas encore `ans` ans : ceux que la
 * chronologie porte, déclarés ou présumés, et que le modèle tient pour à la
 * charge du survivant.
 */
function enfantsDeMoinsDe(carriere, deces, ans) {
  return carriere.naissancesDesEnfants.filter(
    ([, naissance]) => naissance <= deces && deces < chrono.plusAns(naissance, ans)).length;
}

/**
 * L'allocation du défunt que les régimes de la fiche `fiche` lui servent
 * ensemble, par an, majoration pour enfants comprise : depuis 2019, les
 * droits de l'Arrco et de l'Agirc en font une (accord du 17 novembre 2017).
 * Ceux qu'il a reçus en capital n'en sont pas.
 */
function allocationDuDefunt(table, fiche, servies, enCapital, majorations) {
  let montant = 0.0;
  for (const [regime, base] of servies) {
    if (table.ficheDuRegime(regime)?.id === fiche.id && !enCapital.has(regime)) {
      montant += base + ((majorations ?? {})[regime] ?? 0.0);
    }
  }
  return montant;
}

/**
 * Le premier jour de la période qui suit celle du décès `deces`, selon que
 * l'allocation `montant` du défunt, en euros de l'année `annee`, lui était
 * versée au mois, au trimestre ou à l'année (accord du 17 novembre 2017,
 * articles 106, 107 et 116) : à l'année, plus de 100 et moins de 200 points
 * au point de l'année ; au trimestre, hors de France et des États que
 * `mensuelle_dans` nomme à la date du décès, la banque du défunt présumée
 * dans l'État où il réside (présomption `paye_dans_l_etat_de_residence`) ;
 * au mois, sinon.
 */
function periodeSuivante(moteur, periodicite, carriere, deces, annee, montant) {
  const anneeDuDeces = Number(deces.slice(0, 4));
  const valeur = valeurDuPoint(moteur, periodicite.point, annee);
  const points = valeur === null ? null : montant / valeur[0];
  if (points !== null && points > Number(periodicite.annuelle_au_dela_de_points)
      && points < Number(periodicite.annuelle_sous_points)) {
    return `${anneeDuDeces + 1}-01-01`;
  }
  const residence = carriere.residence;
  if (residence !== null) {
    const listes = periodicite.mensuelle_dans.filter((liste) => liste.depuis <= deces);
    const mensuels = listes.length > 0 ? listes[listes.length - 1].etats : [];
    if (!mensuels.includes(residence)) {
      const trimestre = Math.floor((Number(deces.slice(5, 7)) - 1) / 3);
      return trimestre === 3 ? `${anneeDuDeces + 1}-01-01`
        : `${anneeDuDeces}-${String(3 * trimestre + 4).padStart(2, "0")}-01`;
    }
  }
  return moisSuivant(deces);
}

/**
 * La réversion que le décès de la personne de `carriere` ouvre à son
 * conjoint, régime par régime ; `null` sans décès ou sans conjoint.
 * `pensions` sont les pensions du défunt à l'année `annee`, où les montants se
 * chiffrent : `[régime, montant, fiabilité]`, dans l'ordre de sa liquidation, puis
 * ce que les relèvements du salaire minimal des IEG font de la leur ensuite.
 * Un régime qui ne lui sert rien n'a rien à reverser, ni celui qui lui a versé
 * son droit en capital, quand la fiche le dit : `enCapital` nomme ces régimes.
 * `decesSuppose` date le décès que la présomption `deces_apres_le_depart`
 * suppose, quand la chronologie n'en dit pas. `durees` donne la durée
 * d'assurance du défunt dans chaque régime, que le minimum du régime général
 * proratise ; sans elle, il est servi entier. `minima` donne, régime par
 * régime, la part de la pension que le minimum contributif y ajoute : le
 * régime général et les régimes alignés reversent la pension sans elle.
 * `maxima` donne, régime par régime, `[ce que le maximum des pensions a retiré
 * de la pension, ce que la surcote y ajoute, le coefficient qui multiplie son
 * maximum]` : le régime général reverse la pension d'avant son maximum, sous
 * le maximum de la réversion. `avantLeDepart` dit que le défunt est mort avant
 * son départ, et que `pensions` sont celles qu'il eût obtenues à son décès.
 * `majorationsSansAnticipation` donne, régime par régime, sa majoration pour
 * enfants sans le coefficient d'anticipation de sa pension, `[sous le même
 * plafond, avant lui]` : la version qui le dit (`majoration_sans_anticipation`)
 * la reverse au lieu de `majorations`, et compare au plafond ce qu'elle en
 * reverse. `pensionsAuDepart` donne, régime par régime, la
 * pension du défunt à son départ, en euros de sa date d'effet : la réversion
 * des gérants de débits de tabac en relit les points. `abattements` donne,
 * régime par régime, le coefficient de sa pension et sa date d'effet, que la
 * réversion des complémentaires des indépendants, celle de l'Agirc-Arrco et
 * celle des médecins reprennent (`repriseDuCoefficient`). Voir `reversion` du
 * Python.
 */
export function reversion(moteur, pensions, carriere, annee, ...suite) {
  // La branche des industries électriques et gazières revoit chaque année ce qu'elle ajoute à sa
  // réversion, sur les ressources de l'année d'avant, où comptent celles des autres régimes ; et le
  // régime général réduit la sienne des autres, aux jours où il la révise. Chacune lit donc l'autre
  // dans la passe d'avant, jusqu'à ce que rien ne change.
  let echeances = null;
  const [, , , releves = []] = pensions.find(([regime]) => regime === minimumIeg.REGIME) ?? [];
  for (let passe = 0; ; passe += 1) {
    const rendue = reversionDesRegimes(echeances, moteur, pensions, carriere, annee, ...suite);
    const suivantes = rendue === null ? null : echeancesDesIeg(moteur, rendue, carriere, releves);
    if (passe === PASSES || JSON.stringify(suivantes) === JSON.stringify(echeances)) {
      return rendue;
    }
    echeances = suivantes;
  }
}

/** La réversion, régime par régime, celle des IEG servie à ses `echeances` (`null`, sa moitié seule). */
function reversionDesRegimes(echeancesIeg, moteur, pensions, carriere, annee, decesSuppose = null,
  enCapital = new Set(), majorations = null, durees = null, minima = null,
  maxima = null, avantLeDepart = false, majorationsDesPensions = null,
  majorationsSansAnticipation = null, pensionsAuDepart = null, abattements = null) {
  const conjoint = carriere.conjoint;
  const deces = decesSuppose === null ? carriere.deces : decesSuppose;
  if (deces === null || conjoint === null) {
    return null;
  }
  const lendemain = moisSuivant(deces);
  // La cessation d'activité que lisent les conditions de mariage : le départ,
  // ou le décès qui le précède.
  const liquidation = carriere.dateLiquidation;
  const declare = `${String(liquidation.annee).padStart(4, "0")}-`
    + `${String(liquidation.mois).padStart(2, "0")}-01`;
  const depart = deces < declare ? deces : declare;
  const enfants = carriere.nombre_enfants;
  const presumees = conjoint.ressources === null;
  const ressources = presumees ? 0.0 : Number(conjoint.ressources);
  // Ses retraites personnelles : ses ressources, moins ce que son activité lui
  // rapporte ; la limite de cumul d'avant 2004, la majoration pour enfant à
  // charge et celle de 11,1 % les lisent.
  const retraitesPersonnelles = ressources
    - Math.min(ressources, Number(conjoint.revenus_d_activite ?? 0.0));
  const table = moteur.reversions;
  const servies = pensions.filter(([, base]) => base > 0);

  const ligne = (regime, base, montant, motif, fiche, version, taux, dateEffet,
    fiabilite, majoration = 0.0) => new ReversionRegime({
    regime, base, montant, motif, fiche: fiche.id, version: version.id,
    texte: version.texte, taux, date_effet: dateEffet,
    fiabilite: Math.min(fiabilite, fiabiliteDepuisTexte(version.parametres.fiabilite)),
    majoration,
  });

  // Ce que la réversion des IEG sert le jour `jour` de plus qu'à sa date d'effet.
  const revueDesIeg = (jour) => servieAu(0.0, (echeancesIeg ?? []).map(
    (echeance) => [echeance.jour, echeance.montant - echeancesIeg[0].montant]), jour);
  const lignes = new Map();
  // Les réversions de l'Agirc que celle du régime de base porte au taux plein.
  const minorables = [];
  // La fonction publique, le RAFP, l'Ircantec et l'Agirc-Arrco d'abord : la
  // réversion d'un autre régime de base compte aux ressources du régime
  // général ; celle des complémentaires du régime général et des
  // indépendants, non (R. 353-1, 2°), et le RAFP, complémentaire de la
  // fonction publique, le dit dans sa fiche (`compte_aux_ressources`).
  let autresBases = 0.0;
  for (const [regime, base, fiabilite] of servies) {
    const fiche = table.ficheDuRegime(regime);
    if (fiche === null) {
      lignes.set(regime, new ReversionRegime({
        regime, base, montant: 0.0, motif: "non_portee",
      }));
      continue;
    }
    if (APRES_LES_BASES.includes(fiche.id)) {
      continue;
    }
    const [ouverture, version] = ouvertureEtVersion(moteur, fiche, carriere, regime, deces);
    const parametres = version.parametres;
    if (parametres.rien_apres_un_capital && enCapital.has(regime)) {
      // Un droit direct versé en capital ne laisse rien à reverser : la ligne
      // ne s'écrit pas, comme celle d'un régime qui ne sert rien.
      continue;
    }
    if ((parametres.portee ?? true) === false) {
      // Une version dont le texte n'est pas lu : la ligne le dit, sans montant.
      lignes.set(regime, new ReversionRegime({
        regime, base, montant: 0.0, motif: "non_portee",
      }));
      continue;
    }
    const taux = Number(parametres.taux);
    // La part du survivant, partagée avec les précédents conjoints au prorata
    // des mariages, et la ligne arrêtée par son union nouvelle.
    const part = entiereAuConjoint(parametres, carriere, conjoint) ? 1.0
      : partDuSurvivant(carriere, conjoint, deces, admisAilleurs(parametres, deces),
        parametres.partage, parametres.part_minimale_du_survivant);
    if (MOITIE_SOUS_CONDITION_DE_MARIAGE.includes(fiche.id)) {
      const effet = parametres.mariage_avant_l_evenement
        && marieAvantLEvenement(moteur, regime, carriere, conjoint, avantLeDepart) ? lendemain
        : effetDuMariage(parametres, conjoint, deces, depart, enfants, lendemain);
      const servie = effet !== null;
      const montant = servie ? taux * base * part : 0.0;
      lignes.set(regime, jusquAuRemariage(ligne(regime, base, montant,
        servie ? "servie" : "mariage", fiche, version, taux, effet ?? lendemain, fiabilite)
        .avec({ part }), parametres, conjoint));
      autresBases += lignes.get(regime).montant;
      continue;
    }
    if (fiche.id === "cultes_alsace_moselle_reversion") {
      lignes.set(regime, reversionDesCultes(parametres, conjoint, deces, depart, enfants,
        regime, base, part, fiche, version, lendemain, fiabilite, ligne));
      autresBases += lignes.get(regime).montant;
      continue;
    }
    if (fiche.id === "reversion_chemins_fer_secondaires") {
      lignes.set(regime, reversionDe1922(parametres, carriere, conjoint, deces, lendemain,
        regime, base, part, majorations, fiche, version, fiabilite, ligne));
      autresBases += lignes.get(regime).montant;
      continue;
    }
    if (fiche.id === "reversion_cese") {
      lignes.set(regime, reversionDuCese(moteur, table, fiche, carriere, conjoint, regime,
        base, part, deces, lendemain, depart, enfants, annee, avantLeDepart, fiabilite, ligne));
      autresBases += lignes.get(regime).montant;
      continue;
    }
    if (fiche.id === "ravgdt_reversion") {
      lignes.set(regime, reversionTabac(moteur, table, fiche, carriere, conjoint, regime, base,
        part, deces, lendemain, enfants, annee, avantLeDepart, pensionsAuDepart, fiabilite,
        ligne));
      continue;
    }
    if (fiche.id === "reversion_cci_paris") {
      lignes.set(regime, reversionDeLaCciParis(parametres, carriere, conjoint, regime, base,
        part, deces, lendemain, majorations, fiche, version, fiabilite, ligne));
      autresBases += lignes.get(regime).montant;
      continue;
    }
    if (MOITIE_MAJORATION_COMPRISE.includes(fiche.id)) {
      // La moitié de la pension, majoration pour enfants comprise aux IEG,
      // majorée comme la pension à la SNCF : voir le Python.
      const servie = fiche.id === "reversion_sncf"
        ? mariageSncf(parametres, conjoint, deces, depart,
          carriere.naissancesDesEnfants.map(([, naissance]) => naissance))
        : mariageIeg(parametres, conjoint, deces, depart, enfants);
      // La réversion entière, portée au minimum de la SNCF, que le survivant
      // partage comme elle ; sa majoration au même taux de son montant.
      let entiere = taux * base;
      let minimum = 0.0;
      let motif = "servie";
      let releve = 1.0;
      let fiabiliteLigne = fiabilite;
      const garanti = servie
        ? minimumDePension(moteur, parametres, base, annee, Boolean((minima ?? {})[regime]))
        : null;
      if (garanti !== null) {
        minimum = garanti[0];
        if (minimum > entiere) {
          releve = minimum / entiere;
          entiere = minimum;
          motif = "minimum";
          fiabiliteLigne = Math.min(fiabilite, garanti[1]);
        }
      }
      const majoration = servie
        ? Number(parametres.majoration_reversible ?? 0.0) * ((majorations ?? {})[regime] ?? 0.0)
          * part * releve
        : 0.0;
      const montant = servie ? entiere * part + majoration : 0.0;
      const reversee = sansJouissanceAuDeces(jusquAuRemariage(ligne(regime, base, montant,
        servie ? motif : "mariage", fiche, version, taux, ouverture, fiabiliteLigne, majoration)
        .avec({ part, minimum: minimum * part }), parametres, conjoint), parametres, conjoint,
      deces);
      lignes.set(regime, fiche.id === "reversion_ieg" ? reversionRevue(reversee, echeancesIeg)
        : reversee);
      autresBases += lignes.get(regime).montant;
      continue;
    }
    if (fiche.id === "reversion_rafp") {
      lignes.set(regime, jusquAuRemariage(ligne(regime, base, taux * base * part, "servie",
        fiche, version, taux, lendemain, fiabilite).avec({ part }), parametres, conjoint));
      if (parametres.compte_aux_ressources) {
        autresBases += lignes.get(regime).montant;
      }
      continue;
    }
    if (fiche.id === "reversion_ircantec") {
      const naissance = chrono.naissance(carriere.chronologie, carriere.personne).debut;
      const servie = mariageIrcantec(parametres, conjoint, naissance, deces, depart, enfants);
      let dateEffet = aLAge(conjoint.naissance, lendemain,
        ageIrcantec(parametres, conjoint.sexe));
      if ((parametres.deux_enfants_sans_age ?? []).includes(conjoint.sexe)
          && enfantsDeMoinsDe(carriere, deces,
            Math.trunc(Number(parametres.deux_enfants_moins_de_ans))) >= 2) {
        // Deux enfants de moins de vingt et un ans à sa charge au décès lèvent
        // l'âge (article 21) : la réversion part au mois qui suit le décès.
        dateEffet = lendemain;
      }
      lignes.set(regime, jusquAuRemariage(ligne(regime, base, servie ? taux * base * part : 0.0,
        servie ? "servie" : "mariage", fiche, version, taux, dateEffet, fiabilite)
        .avec({ part }), parametres, conjoint));
      continue;
    }
    // Le défunt payé au trimestre ou à l'année garde son allocation jusqu'au
    // terme de la période : la réversion part à la suivante (article 116).
    const debut = parametres.periodicite && !avantLeDepart
      ? periodeSuivante(moteur, parametres.periodicite, carriere, deces, annee,
        allocationDuDefunt(table, fiche, servies, enCapital, majorations))
      : lendemain;
    const effetA = (age) => {
      let dateEffet = aLAge(conjoint.naissance, debut, age);
      const releveDepuis = parametres.age_minimum_releve_depuis ?? null;
      if (releveDepuis !== null && dateEffet >= String(releveDepuis)) {
        // L'âge est celui du texte en vigueur quand la réversion prend effet :
        // relevé depuis le décès, il la reporte (`age_minimum_releve`).
        dateEffet = aLAge(conjoint.naissance, debut, Number(parametres.age_minimum_releve));
      }
      if (conjoint.invalidite !== null && conjoint.invalidite !== undefined
          && parametres.invalidite_sans_age) {
        // L'invalidité du survivant, au décès ou plus tard, lève l'âge : la
        // réversion part au premier jour du mois qui la suit.
        const levee = moisSuivant(conjoint.invalidite);
        const plusTot = levee > debut ? levee : debut;
        if (plusTot < dateEffet) {
          dateEffet = plusTot;
        }
      }
      const enfantsACharge = parametres.deux_enfants_a_charge_moins_de_ans;
      if (enfantsACharge !== null && enfantsACharge !== undefined
          && enfantsDeMoinsDe(carriere, deces, Math.trunc(Number(enfantsACharge))) >= 2) {
        // Deux enfants à charge du survivant au décès lèvent l'âge (article
        // 110), et la réversion reste servie quand ils cessent de l'être
        // (article 111) : elle part au mois qui suit le décès, ou au terme de
        // la période du défunt.
        dateEffet = debut;
      }
      return dateEffet;
    };
    // La durée du mariage au décès que la version demande, sauf enfant issu du
    // mariage (`mariage_minimum_annees` : la CARCDSF et la CAVAMAC, deux ans).
    const servie = mariageDure(conjoint, deces, enfants, parametres.mariage_minimum_annees);
    // Ce que la caisse sert depuis `dateEffet` à ce taux, par les règles de ce
    // régime : le montant, la majoration pour enfants qu'il comprend, et la reprise.
    const auTaux = (tauxServi, regles, dateEffet) => {
      // Ce que le coefficient de la pension du défunt en retirait, que la
      // réversion reprend, et sa majoration pour enfants avec elle.
      const repris = servie ? repriseDuCoefficient(parametres, depart, carriere.deces, base,
        abattements?.[regime], tauxServi) : 0.0;
      // La majoration pour enfants du défunt, en plus des 60 %, qui ne la comptent
      // pas ; à l'Agirc-Arrco, « sans tenir compte d'un éventuel coefficient
      // d'anticipation dont les droits directs ont pu être affectés » (circulaire
      // 2020-02-DRJ, fiche 6, I.1.2.2), et sous le plafond, qui « s'applique
      // distinctement pour les droits directs et les droits de réversion ».
      const reversible = servie ? partReversible(parametres, regles, dateEffet,
        abattements?.[regime]?.coefficient ?? 1.0, tauxServi) : 0.0;
      const sansAnticipation = parametres.majoration_sans_anticipation
        ? (majorationsSansAnticipation ?? {})[regime] ?? null : null;
      const majoration = sansAnticipation !== null
        ? Math.min(reversible * part * sansAnticipation[1], sansAnticipation[0])
        : reversible * ((majorations ?? {})[regime] ?? 0.0)
          * (repris > 0.0 ? 1.0 + repris / base : 1.0) * part;
      return [servie ? tauxServi * (base + repris) * part + majoration : 0.0, majoration, repris];
    };
    // La ligne, quand le survivant obtient la réversion du régime de base au
    // jour `admission` ; ce que le taux plein y ajoute ensuite s'y dit en révision.
    const ouverteAvec = (admission) => {
      const { regles, dateEffet, taux: tauxServi, pleinDepuis } = ouvertureAgircArrco(parametres,
        regime, conjoint, avantLeDepart, admission, effetA);
      const [montant, majoration, repris] = auTaux(tauxServi, regles, dateEffet);
      // Bornée à la pension du défunt, elle peut être la même au taux plein.
      const motif = montant < auTaux(taux, regles, dateEffet)[0] - 0.01 ? "minoree" : "servie";
      const ouverte = jusquAuRemariage(ligne(regime, base, montant, servie ? motif : "mariage",
        fiche, version, tauxServi, dateEffet, fiabilite, majoration)
        .avec({ part, abattement_repris: repris, regles_de_l_arrco: regles !== regime }),
      parametres, conjoint);
      if (pleinDepuis === null || (ouverte.fin !== null && ouverte.fin <= pleinDepuis)) {
        return ouverte;
      }
      const retire = montant - auTaux(taux, regles, pleinDepuis)[0];
      return ouverte.montant > 0 && retire < -0.01 ? ouverte.avec({ revision_effet: pleinDepuis,
        reduction_de_la_revision: retire, revisions: [[pleinDepuis, retire]] }) : ouverte;
    };
    lignes.set(regime, ouverteAvec(null));
    if (parametres.minoration_levee_par) {
      minorables.push([regime, parametres.minoration_levee_par, ouverteAvec]);
    }
  }

  // Le plafond de ressources est un : les réversions des régimes alignés se
  // l'imputent l'une après l'autre, dans l'ordre de la liquidation.
  const minimumDeLAnnee = table.minimum(annee);
  const lura = luraApplicable(carriere);
  // L'année de la liquidation dont viennent les pensions, qui dit quelle caisse
  // succède aux autres : celle du décès pour l'assuré mort avant son départ.
  const anneeDeLiquidation = avantLeDepart ? Number(deces.slice(0, 4))
    : carriere.anneeLiquidation;
  // Les droits d'avant 1973 que nomment les versions : leur réversion ne porte
  // pas les majorations pour enfants (décret n° 73-937, article 9).
  const dAvant1973 = new Set();
  // La « pension principale » (L. 353-1), que la caisse prend « avant
  // comparaison au minimum et au maximum » : sans la majoration qui la portait
  // au minimum contributif (L. 351-10), avec ce que le maximum des pensions en
  // avait retiré (exposé de la Cnav, « Retraite de l'assuré décédé » ;
  // circulaire n° 105/90, § 22) ; relevée par les majorations forfaitaires de
  // sa pension venues entre l'année des montants et la date d'effet.
  const principaleDe = (regime, base, dateEffet) => {
    let principale = base - Math.min(base, (minima ?? {})[regime] ?? 0.0)
      + ((maxima ?? {})[regime] ?? [0.0, 0.0, 1.0])[0];
    for (const [jour, tauxMajoration] of (majorationsDesPensions ?? {})[regime] ?? []) {
      if (jour <= dateEffet) {
        principale *= 1 + tauxMajoration;
      }
    }
    return principale;
  };
  // La réversion de chaque régime aligné, réduite, avant ses majorations : ce
  // que la majoration de 11,1 % multiplie.
  const reduites = new Map();
  // Leur réversion entière, portée au minimum et ramenée au maximum, avant les
  // ressources et le cumul : la majoration pour enfant se réduit dans la
  // proportion de la réduite à l'entière.
  const entieres = new Map();
  // Leur réversion réduite, revue par la limite de cumul quand la retraite du
  // survivant la suit : celle que la majoration de 11,1 % multiplie.
  const revues = new Map();
  // Les réversions de base du survivant, qui divisent ses retraites et la
  // limite forfaitaire du cumul d'avant 2004.
  // Une ligne non portée n'en est pas une : sa réversion n'est pas servie.
  const portee = (fiche) => {
    const version = table.version(fiche,
      premiereDateDEffet(table, fiche, conjoint, lendemain, deces), deces);
    return (version?.parametres?.portee ?? true) !== false;
  };
  let reversionsDeBase = servies.filter(([regime]) => {
    const fiche = table.ficheDuRegime(regime);
    return surLeRegimeGeneral(fiche) && portee(fiche);
  }).length;
  for (const ligneDejaFaite of lignes.values()) {
    if (ligneDejaFaite.montant > 0 && AUTRES_BASES.includes(ligneDejaFaite.fiche)) {
      reversionsDeBase += 1;
    }
  }
  // Les réversions des autres régimes de base que retient une révision, et
  // celles des régimes alignés déjà chiffrés, avec ce que leurs révisions en
  // font : ce qu'elles servent chaque jour (`servieAu`).
  const basesDesAutres = autresBases;
  const alignees = [];
  const basesAu = (jour) => {
    let total = basesDesAutres + revueDesIeg(jour);
    for (const [montantAligne, etapesAlignees] of alignees) {
      total += servieAu(montantAligne, etapesAlignees, jour);
    }
    return total;
  };
  for (const [regime, base, fiabiliteDuRegime] of servies) {
    const fiche = table.ficheDuRegime(regime);
    if (!surLeRegimeGeneral(fiche)) {
      continue;
    }
    const dateEffet = premiereDateDEffet(table, fiche, conjoint, lendemain, deces);
    const version = table.version(fiche, dateEffet, deces);
    const parametres = version.parametres;
    if ((parametres.portee ?? true) === false) {
      // Une version dont le texte n'est pas encore porté : la ligne le dit.
      lignes.set(regime, new ReversionRegime({
        regime, base, montant: 0.0, motif: "non_portee",
      }));
      continue;
    }
    const taux = Number(parametres.taux);
    // Ses retraites personnelles, servies dès la date d'effet, ou seulement
    // quand sa propre retraite, qu'il date après elle, commence.
    const retraites = retraitesAu(conjoint, retraitesPersonnelles, dateEffet);
    const contributif = Math.min(base, (minima ?? {})[regime] ?? 0.0);
    const [ecretement, surcote, coefficient] = (maxima ?? {})[regime] ?? [0.0, 0.0, 1.0];
    const duDefunt = (majorationsDesPensions ?? {})[regime] ?? [];
    const principale = principaleDe(regime, base, dateEffet);
    // Partagée avec les précédents conjoints au prorata des mariages, la
    // réversion l'est avec son minimum et son maximum (circulaire Cnav
    // n° 105/90, § 3).
    const part = partDuSurvivant(carriere, conjoint, deces,
      admisAuRegimeGeneral(parametres, deces, enfants));
    let montant = taux * principale * part;
    let motif = "servie";
    let fiabilite = fiabiliteDuRegime;
    // Le minimum de D. 353-1, avant les ressources : la caisse porte la
    // réversion au minimum, puis la réduit du dépassement du plafond. Les
    // réversions d'un même régime n'en ont qu'un, que la première de leurs
    // lignes qui n'est pas d'avant 1973 sert en complément des autres
    // (D. 634-14 ; décret n° 73-937, article 7-2) : voir le Python.
    const avant1973 = parametres.droits_d_avant_1973 ?? {};
    for (const code of Object.keys(avant1973)) {
      dAvant1973.add(code);
    }
    const groupes = groupesDuMinimum(moteur, parametres, lura, anneeDeLiquidation);
    const membres = servies.filter(([autre]) => groupes.has(regime)
      && groupes.get(autre) === groupes.get(regime)
      && surLeRegimeGeneral(table.ficheDuRegime(autre)));
    const tete = membres.find(([autre]) => !(autre in avant1973))?.[0]
      ?? (membres.length > 0 ? membres[0][0] : regime);
    let autres = 0.0;
    let minimum = 0.0;
    if (minimumDeLAnnee !== null && parametres.minimum_trimestres && tete === regime
        && (!(regime in avant1973) || groupes.has(regime))) {
      for (const [autre, baseAutre] of membres) {
        if (autre !== regime) {
          autres += taux * principaleDe(autre, baseAutre, dateEffet) * part;
        }
      }
      minimum = minimumDeLAnnee[0] * partDuMinimum(parametres, regime, durees, groupes) * part;
      if (minimum - autres > montant) {
        montant = minimum - autres;
        motif = "minimum";
        fiabilite = Math.min(fiabilite, minimumDeLAnnee[1]);
      }
    }
    // Le plafond, d'une personne seule ou du ménage, et ce qu'il retient à côté
    // de la réversion : les ressources du survivant, ou du ménage, des trois ou
    // des douze mois qui précèdent la date d'effet, et les réversions des autres
    // régimes de base — avant juillet 2004, ses ressources personnelles des mois
    // qui précèdent sa demande, ou son décès, « sans tenir compte des avantages
    // de réversion » (R. 353-1, rédactions de 1985 et de 1990), ni de ses
    // retraites personnelles, qui « n'étaient pas retenues dans les
    // ressources » : elles se cumulaient dans une limite.
    const ecretable = parametres.ressources === "ecretement";
    const sansSesRetraites = (parametres.cumul ?? null) !== null;
    const auDeces = table.version(fiche, deces, deces);
    // Avant juillet 2004, le SMIC en vigueur au moment examiné, s'il tombe dans
    // l'année des montants ; celui du 1er janvier sinon. Voir le Python.
    const smicAu = (jour, regles) => (
      (regles.ressources_examinees ?? []).includes("demande")
        && Number(jour.slice(0, 4)) === annee
        ? moteur.macro.smicHoraireEnVigueur(annee, Number(jour.slice(5, 7)))
        : moteur.macro.smic_horaire.valeur(annee));
    const [personnelles, facteur, menage, periode, examines, smic] = ressourcesALaDateDEffet(
      parametres, conjoint,
      sansSesRetraites ? ressources - retraitesPersonnelles
        : ressources - (retraitesPersonnelles - retraites),
      sansSesRetraites ? 0.0 : retraitesPersonnelles, dateEffet, deces, regime,
      moteur.macro.smic_horaire.valeur(annee),
      ecretable ? basesDesAutres + revueDesIeg(dateEffet) : 0.0,
      auDeces === null || auDeces === undefined ? null : auDeces.parametres, smicAu);
    const plafondAnnuel = facteur * Number(parametres.plafond_smic_heures) * smic;
    const reversions = ecretable ? autresBases + revueDesIeg(dateEffet) : 0.0;
    const disponible = plafondAnnuel - personnelles - reversions;
    const retenues = personnelles + reversions;
    // L'enfant issu du mariage ne lève la durée que pour les réversions qui
    // prennent effet depuis la date que la version dit (circulaire Cnav
    // n° 88/80 : « postérieurement au 18 juillet 1980 »).
    const depuis = parametres.enfant_leve_la_duree_du_mariage_depuis ?? null;
    const jusqu = parametres.mariage_de_l_ordonnance_de_1945_jusqu_au ?? null;
    if (jusqu !== null
      ? !mariageDAvant1974(carriere, conjoint, deces, depart, dateEffet, jusqu,
        parametres.mariage_d_avant_l_ordonnance_de_1945)
      : !mariageDure(conjoint, deces, enfants, parametres.mariage_minimum_annees,
        depuis === null || dateEffet >= depuis)) {
      montant = 0.0;
      motif = "mariage";
    } else if (parametres.ressources === "ecretement") {
      if (montant > disponible) {
        montant = Math.max(0.0, disponible);
        motif = "ecretee";
      }
    } else if (disponible < 0) {
      montant = 0.0;
      motif = "ressources";
    }
    // Le maximum, ensuite : la réversion réduite est comparée à son taux du
    // maximum des pensions « opposable à l'assuré décédé », celui de sa date
    // d'effet, au plafond de l'année des montants, l'ajournement d'avant 1983
    // le majorant, auquel s'ajoute son taux de la surcote (circulaires Cnav
    // n° 120/82, § 4, et n° 2018-4, § 5).
    let maximum = 0.0;
    const desPensions = maximumDesPensions(moteur, regime, dateEffet, annee);
    if (desPensions !== null) {
      maximum = taux * (desPensions[0] * coefficient + surcote) * part;
      if (montant > maximum) {
        montant = maximum;
        motif = "maximum";
        fiabilite = Math.min(fiabilite, desPensions[1]);
      }
    }
    const calcule = taux * principale * part;
    entieres.set(regime, maximum > 0 ? Math.min(Math.max(calcule, minimum - autres), maximum)
      : Math.max(calcule, minimum - autres));
    // Le cumul d'avant juillet 2004 avec ses retraites personnelles, après le
    // maximum (D. 355-1).
    const forfaitaire = table.limiteCumul(annee);
    const [cumulee, limiteALEffet] = cumuler(parametres, montant, retraites, principale,
      forfaitaire === null ? null : forfaitaire[0], reversionsDeBase);
    let limiteCumul = limiteALEffet;
    if (cumulee < montant) {
      montant = cumulee;
      motif = "cumul";
      if (forfaitaire !== null && parametres.cumul === "limite") {
        fiabilite = Math.min(fiabilite, forfaitaire[1]);
      }
    }
    autresBases += montant;
    // La majoration de 10 % du survivant de trois enfants, sur la réversion
    // réduite et hors du plafond, au moins le dixième du minimum (R. 353-2) ;
    // pas sur les points d'avant 1973 (décret n° 73-937, article 9).
    const desTroisEnfants = (reversion_) => (reversion_ <= 0 || enfants < 3
      || regime in avant1973 ? 0.0
      : Math.max(Number(parametres.majoration_enfants_taux) * reversion_,
        Number(parametres.majoration_enfants_minimum ?? 0.0) * minimum));
    const troisEnfants = desTroisEnfants(montant);
    const ulterieures = montant > 0
      ? majorationsUlterieures(parametres, dateEffet, calcule, minimum, maximum, duDefunt,
        autres)
      : [];
    // La limite revue quand sa propre retraite suit la date d'effet : ce
    // qu'elle retire alors, la majoration de 10 % suivant la réversion.
    let cumulEffet = null;
    let reductionDuCumul = 0.0;
    let revueA = montant;
    const etapes = [];
    const revue = cumulALaRetraite(moteur, fiche, conjoint, deces, annee, dateEffet, montant,
      ulterieures, retraitesPersonnelles, principale, reversionsDeBase, duDefunt);
    if (revue !== null) {
      let servieAlors;
      let fiabiliteRevue;
      [cumulEffet, servieAlors, revueA, limiteCumul, fiabiliteRevue] = revue;
      reductionDuCumul = servieAlors + desTroisEnfants(servieAlors)
        - revueA - desTroisEnfants(revueA);
      fiabilite = Math.min(fiabilite, fiabiliteRevue);
      etapes.push([cumulEffet, revueA]);
    }
    // Ou révisée sous le plafond de ressources, jusqu'à sa dernière révision :
    // de même, à chaque révision.
    const derniere = derniereRevision(moteur, conjoint, dateEffet, retraitesPersonnelles);
    const revisions = [];
    const ressourcesRevisees = [];
    for (const [jour, servieAlors, revueDuJour, fiabiliteRevisee, retenuesAlors]
      of revisionsDeLaReversion(moteur, fiche, parametres, conjoint, deces, annee, dateEffet,
        montant, entieres.get(regime), ulterieures, ressources, retraitesPersonnelles, basesAu,
        derniere, regime)) {
      revueA = revueDuJour;
      revisions.push([jour, servieAlors + desTroisEnfants(servieAlors)
        - revueA - desTroisEnfants(revueA)]);
      ressourcesRevisees.push([jour, retenuesAlors]);
      fiabilite = Math.min(fiabilite, fiabiliteRevisee);
      etapes.push([jour, revueA]);
    }
    const [revisionEffet, reductionDeLaRevision] = revisions.length > 0
      ? revisions[revisions.length - 1] : [null, 0.0];
    alignees.push([montant, etapes]);
    reduites.set(regime, [montant, parametres]);
    revues.set(regime, [revueA, parametres]);
    lignes.set(regime, ligne(regime, base, montant + troisEnfants, motif, fiche, version,
      taux, dateEffet, fiabilite).avec({
      minimum, majoration_trois_enfants: troisEnfants, minimum_contributif: contributif,
      ecretement_du_maximum: ecretement, maximum, plafond: plafondAnnuel,
      ressources_retenues: retenues, plafond_du_menage: menage, periode_de_reference: periode,
      ressources_examinees_au: examines[examines.length - 1], moments_examines: examines, part,
      limite_cumul: limiteCumul, majorations_forfaitaires: ulterieures, cumul_effet: cumulEffet,
      reduction_du_cumul: reductionDuCumul, revision_effet: revisionEffet,
      reduction_de_la_revision: reductionDeLaRevision, revisions,
      ressources_des_revisions: ressourcesRevisees,
      derniere_revision: parametres.ressources === "ecretement" || revisions.length > 0
        ? derniere : null,
    }));
  }

  // Le régime de base chiffré, l'Agirc sait si le survivant y a droit quand elle ouvre sa
  // réversion, ou depuis quand.
  for (const [regime, fiches, ouverteAvec] of minorables) {
    lignes.set(regime, ouverteAvec(premierJourServi([...lignes.values()], fiches,
      lignes.get(regime).date_effet)));
  }

  // La complémentaire des indépendants en dernier : ses ressources sont celles
  // de R. 353-1, « personnelles ou du ménage », que les réversions de tous les
  // régimes de base grossissent (articles 17 et 35 de son règlement). Un
  // dépassement de son plafond, le même pour un ménage, réduit ses réversions à
  // due concurrence, chacune au prorata de son montant. Le régime des
  // commerçants d'avant 2013 n'en oppose aucun.
  const independantes = [];
  for (const [regime, base, fiabilite] of servies) {
    const fiche = table.ficheDuRegime(regime);
    if (fiche === null || !REVERSIONS_DES_INDEPENDANTS.includes(fiche.id)) {
      continue;
    }
    let version = table.version(fiche, lendemain, deces);
    let depuis = lendemain;
    let fin = null;
    let admis = admisAilleurs(version.parametres, deces);
    // L'ancien régime des commerçants : qui n'en remplit pas les conditions
    // d'âge et de mariage avant le jour où le nouveau le reprend passe sous les
    // règles de celui-ci, ce jour au plus tôt (règlement du RCI, article 18).
    const reprise = version.parametres.reprise_le ?? null;
    if (reprise !== null) {
      const admisSansDuree = admis;
      admis = (ex) => admisSansDuree(ex) && (enfants > 0 || chrono.anneesRevolues(ex.mariage,
        ex.divorce) >= version.parametres.mariage_minimum_annees);
      const ouverte = effetDuMariage(version.parametres, conjoint, deces, depart, enfants,
        aLAge(conjoint.naissance, lendemain, Number(version.parametres.age_minimum)));
      const remariage = finAuRemariage(version.parametres, conjoint);
      const rejetee = ouverte === null || (remariage !== null && remariage <= ouverte);
      // La demande rejetée pour le mariage n'ouvre rien en 2013 quand un autre
      // conjoint avait ouvert son droit avant (même article).
      if (rejetee && carriere.exConjoints.some((ex) => admis(ex)
        && aLAge(chrono.naissance(carriere.chronologie, ex.personne).debut, lendemain,
          Number(version.parametres.age_minimum)) < reprise)) {
        lignes.set(regime, ligne(regime, base, 0.0, "mariage", fiche, version,
          Number(version.parametres.taux), lendemain, fiabilite));
        continue;
      }
      if (rejetee || ouverte >= reprise) {
        version = table.version(fiche, reprise, reprise);
        admis = admisAilleurs(version.parametres, deces);
        depuis = lendemain > reprise ? lendemain : reprise;
      } else if (remariage !== null && remariage < reprise) {
        fin = remariage;
      }
    }
    // Le versement forfaitaire unique de l'assuré « fait obstacle à
    // l'attribution d'une pension de réversion » (article 41, II).
    if (version.parametres.rien_apres_un_capital && enCapital.has(regime)) {
      continue;
    }
    if ((version.parametres.portee ?? true) === false) {
      lignes.set(regime, new ReversionRegime({
        regime, base, montant: 0.0, motif: "non_portee",
      }));
      continue;
    }
    const part = partDuSurvivant(carriere, conjoint, deces, admis);
    // « Sans qu'il soit tenu compte de l'abattement pratiqué sur la pension de
    // l'assuré » (règlement du RCI, article 20).
    const repris = repriseDuCoefficient(version.parametres, depart, carriere.deces, base,
      abattements?.[regime]);
    if ((version.parametres.ressources ?? null) === null) {
      const taux = Number(version.parametres.taux);
      lignes.set(regime, ligne(regime, base, taux * (base + repris) * part, "servie",
        fiche, version, taux,
        aLAge(conjoint.naissance, depuis, Number(version.parametres.age_minimum)), fiabilite)
        .avec({ part, fin, abattement_repris: repris }));
      continue;
    }
    independantes.push([regime, base, fiabilite, fiche, version, part, depuis, repris]);
  }
  if (independantes.length > 0) {
    const premiers = independantes[0][4].parametres;
    const effet = aLAge(conjoint.naissance, independantes[0][6], Number(premiers.age_minimum));
    const [personnelles, facteur, menage] = ressourcesDuPlafond(premiers, conjoint, ressources,
      effet);
    const plafondAnnuel = facteur * Number(premiers.plafond_pass)
      * moteur.macro.plafond_securite_sociale.valeur(annee);
    const retenues = personnelles + autresBases + revueDesIeg(effet);
    let brut = 0.0;
    for (const [, base, , , version, part, , repris] of independantes) {
      brut += Number(version.parametres.taux) * (base + repris) * part;
    }
    const depassement = Math.max(0.0, retenues + brut - plafondAnnuel);
    for (const [regime, base, fiabilite, fiche, version, part, depuis,
      repris] of independantes) {
      const parametres = version.parametres;
      const taux = Number(parametres.taux);
      let montant = taux * (base + repris) * part;
      let motif = "servie";
      if (depassement > 0 && brut > 0) {
        montant = Math.max(0.0, montant - depassement * montant / brut);
        motif = "ecretee";
      }
      const dateEffet = aLAge(conjoint.naissance, depuis, Number(parametres.age_minimum));
      lignes.set(regime, ligne(regime, base, montant, motif, fiche, version, taux,
        dateEffet, fiabilite).avec({ plafond: plafondAnnuel, ressources_retenues: retenues,
        plafond_du_menage: menage, part, abattement_repris: repris }));
    }
  }

  // La majoration forfaitaire pour enfant à charge, servie par un seul
  // régime, celui de la dernière affiliation parmi ceux qui servent une
  // réversion (`regimeDeLaMajoration`) ; réduite dans la proportion de la
  // réversion réduite à l'entière (D. 353-2). Jamais celle des points d'avant
  // 1973 (décret n° 73-937, article 9).
  const avecReversion = [...reduites]
    .filter(([regime, [montant]]) => montant > 0 && !dAvant1973.has(regime))
    .map(([regime]) => regime);
  const servant = regimeDeLaMajoration(moteur, carriere, avecReversion,
    Math.min(anneeDeLiquidation, Number(deces.slice(0, 4))), durees, reduites);
  if (servant !== null) {
    const ligneDuRegime = lignes.get(servant);
    const entiere = majorationForfaitaireEnfants(moteur, carriere, conjoint,
      retraitesPersonnelles, ligneDuRegime.date_effet, annee);
    if (entiere !== null) {
      const [parEnfant, fiabiliteEnfant, parts] = entiere;
      const reduite = reduites.get(servant)[0];
      const facteur = entieres.get(servant) > 0
        ? Math.min(1.0, reduite / entieres.get(servant)) : 0.0;
      // Chaque enfant compte pendant que sa part est servie.
      const servieAu = (jour) => parts.filter(([debut, fin]) => debut <= jour && jour < fin)
        .length * parEnfant * facteur;
      const majoration = servieAu(ligneDuRegime.date_effet);
      const jours = [...new Set(parts.flat())]
        .filter((jour) => jour > ligneDuRegime.date_effet).sort();
      const etapes = [];
      for (const jour of jours) {
        const montant = servieAu(jour);
        if (montant !== (etapes.length > 0 ? etapes[etapes.length - 1][1] : majoration)) {
          etapes.push([jour, montant]);
        }
      }
      lignes.set(servant, ligneDuRegime.avec({
        montant: ligneDuRegime.montant + majoration,
        majoration_forfaitaire_enfants: majoration,
        majoration_forfaitaire_enfants_etapes: etapes,
        fiabilite: Math.min(ligneDuRegime.fiabilite, fiabiliteEnfant),
      }));
    }
  }

  // Ses retraites personnelles, que la majoration de 11,1 % compte.
  majorerLesPetitesRetraites(moteur, lignes, revues, conjoint, retraitesPersonnelles,
    annee);

  return new Reversion({
    personne: conjoint.personne, defunt: carriere.personne, deces, annee,
    ressources, ressources_presumees: presumees,
    regimes: servies.filter(([regime]) => lignes.has(regime))
      .map(([regime]) => lignes.get(regime)),
    deces_suppose: decesSuppose !== null, avant_le_depart: avantLeDepart,
  });
}
