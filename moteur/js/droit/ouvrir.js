/**
 * Ouvrir le droit (docs/architecture.md, § 7.3).
 *
 * À quel âge le droit ouvre-t-il la liquidation demandée, et à
 * quelle durée la sert-il au taux plein ? L'âge qu'un régime spécial a en
 * propre, celui que la catégorie active ou la jouissance militaire ouvrent,
 * l'âge légal de la génération (`ageOuverture`) ; la durée requise
 * (`dureeRequise`) ; le départ anticipé des assurés handicapés quand l'âge
 * demandé précède l'âge légal, la carrière longue quand il précède tous les
 * autres. `ouvrir` écrit ce que l'étape dit d'une demande — son schéma est
 * `data/reference/etapes/ouvrir_le_droit.yaml` ; `ageOuvertureDroit`,
 * `ageTauxPleinDroit` et `ageAnnulationDroit` sont ce que le pilote en lit,
 * sans rien liquider.
 */

import { premierJanvier } from "../axes.js";
import {
  DateMois, MOIS_PAR_AN, enMois, premierMoisDepuis, trimestresCivils,
} from "../calendrier.js";
import {
  AnneeCarriere, chomageComplementaires, dureeServie, finDeLaTranche, moisDeLaDuree,
  suitesDeService,
} from "../carriere.js";
import { PENSION_MILITAIRE } from "../pension-militaire.js";
import { DUREES_AVANT_LE_DECRET } from "../regimes.js";
import { Fiabilite, fiabiliteDepuisTexte, nomFiabilite } from "../serie.js";
import * as categories from "./categories.js";
import {
  DROITS_D_AVANT_1973, FICHE_DES_COEFFICIENTS_AGIRC_ARRCO, FICHE_DES_COEFFICIENTS_IRCANTEC,
  SANS_DATE_D_EFFET, SANS_LEUR_BASE, ageDuTauxPleinDeLaPension, ageLegalDeLAssure,
  auTrimestreCivil, dateDEffet, jourDeLiquidation, ligneCotisee, periodeDeLiquidation,
} from "./commun.js";
import * as compter from "./compter.js";
import * as coordonner from "./coordonner.js";
import { borneCarriere, REGIMES_CODE_DES_PENSIONS } from "./coordonner.js";
import { OUTRE_MER } from "./cumul.js";
import * as etranger from "./etranger.js";
import * as ieg from "./ieg.js";
import * as invalidite from "./invalidite.js";
import * as limiteAge from "./limite_age.js";
import { REGIMES_DES_NAVIGANTS, chomeurAuDepart, servicesValables } from "./navigants.js";
import * as sncfRatp from "./sncf_ratp.js";

export { SANS_DATE_D_EFFET };

/** La version du schéma de l'étape. */
export const SCHEMA_VERSION = 1;

/**
 * L'âge avant lequel un droit ouvert fait lire la durée à l'année d'ouverture
 * plutôt qu'à la génération : « avant l'âge de soixante ans » (L. 13, III).
 */
const AGE_DUREE_A_L_OUVERTURE = 60.0;

/**
 * Le XXIV, C, de la loi du 14 avril 2023 ne vise que ceux qui peuvent liquider depuis ce mois ; la
 * durée « applicable avant » elle, celle du B, se lit la veille.
 */
const DUREE_XXIV_C_DEPUIS = new DateMois(2023, 9);

/**
 * Durée minimale de services qui ouvre une pension militaire, même différée :
 * « lorsqu'ils ont accompli […] moins de quinze ans de services effectifs »,
 * dit le 5° de l'article L. 25, la pension n'est due qu'à l'âge légal.
 */
const SERVICES_MINIMAUX_MILITAIRES = 15.0;

/**
 * Trimestres de services que le II de l'article L. 14 ajoute à la durée
 * d'ouverture pour borner la décote militaire, et plafond de celle-ci.
 */
export const TRIMESTRES_DECOTE_MILITAIRE = 10;

/**
 * Surcote de l'emploi classé de la fonction publique (loi n° 2023-270, article
 * 10, XXIV, D) : première génération des marches de 2023, et années ajoutées à
 * l'âge anticipé ou minoré.
 */
const SURCOTE_EMPLOIS_CLASSES = {
  active: [1966 + 8 / 12, 5.0],
  super_active: [1971 + 8 / 12, 10.0],
  egoutier: [1971 + 8 / 12, 10.0],
  icna: [1971 + 8 / 12, 10.0],
};

/** Âge de la surcote d'avant la réforme de 2023, laissé aux classés plus âgés. */
const AGE_SURCOTE_AVANT_2023 = 62.0;

/** La fiche du départ anticipé des parents de trois enfants. Voir le Python. */
export const FICHE_PARENTS_DE_TROIS_ENFANTS = "depart_anticipe_parents_trois_enfants";

/** Les bénéficiaires qu'une version de cette fiche peut nommer : la mère seule. */
const BENEFICIAIRES_DES_PARENTS = ["mere"];

/**
 * Les calculs qu'elle peut nommer : la durée et la décote de l'année des
 * conditions réunies, ou celles de l'année des soixante ans, ou de l'âge de la
 * catégorie active (loi n° 2010-1330, article 44, IV).
 */
const CALCULS_DES_PARENTS = ["annee_des_conditions", "loi_du_9_novembre_2010"];

/** Les deux motifs du départ : les trois enfants, l'enfant invalide à 80 %. */
export const MOTIF_TROIS_ENFANTS = "trois_enfants";
export const MOTIF_ENFANT_INVALIDE = "enfant_invalide";

/**
 * Les régimes dont les années comptent aux quinze ans de services du parent :
 * les trois du code des pensions, et les pensions civiles d'avant 1948.
 */
const regimesDesServicesDesParents = () => [...REGIMES_CODE_DES_PENSIONS, "pensions_civiles_1853"];

/** Ce que l'étape « ouvrir le droit » dit d'une demande. */
export class Ouverture {
  constructor({ carriere, requis, age, motif, trimestresCotises, fiabilite,
    sansLaBase = new Set(), parLArticle84 = new Set(), sansLaTable = new Set(),
    sansLaDuree = new Set(), motifsDesRegimes = new Map() }) {
    this.carriere = carriere;
    // Ce qui ouvre les régimes que le plus précoce de la demande devance
    // (`motifsDesRegimesDevances`) ; `motif` ouvre les autres.
    this.motifsDesRegimes = motifsDesRegimes;
    // Les complémentaires que la demande liquide avant leur base, que leur
    // texte n'ouvre alors qu'au coefficient de l'âge (`ageAuPlusTotSansLaBase`).
    this.sansLaBase = sansLaBase;
    // Celles qu'un régime de base de l'article 84, 3 sert au taux plein avant
    // l'âge légal : sans coefficient. Celles du mineur sans pension de ces
    // régimes depuis juillet 2011 : sans la table des trimestres manquants.
    this.parLArticle84 = parLArticle84;
    this.sansLaTable = sansLaTable;
    // Depuis 2019, la durée du taux plein ne l'exonère plus (article 84, 3).
    this.sansLaDuree = sansLaDuree;
    this.requis = requis;
    this.age = age;
    this.motif = motif;
    this.trimestresCotises = trimestresCotises;
    this.fiabilite = fiabilite;
  }

  /** Le droit ouvre-t-il la liquidation à cet âge ? */
  get ouverte() {
    return this.motif !== "non_ouverte";
  }

  /** Ce qui ouvre la pension du régime `code`. */
  motifDe(code) {
    return this.motifsDesRegimes.get(code) ?? this.motif;
  }

  /** L'ouverture, telle que le schéma de l'étape la décrit. */
  donnees() {
    return {
      schema_version: SCHEMA_VERSION,
      personne: this.carriere.personne,
      date_effet: dateDEffet(this.carriere),
      requis: this.requis,
      age: this.age,
      motif: this.motif,
      ...(this.motifsDesRegimes.size === 0 ? {} : {
        motifs_des_regimes: [...this.motifsDesRegimes].map(([regime, motif]) => ({ regime, motif })),
      }),
      trimestres_cotises: this.trimestresCotises,
      fiabilite: nomFiabilite(this.fiabilite),
    };
  }
}

/**
 * Ce que les régimes `codes` opposent ensemble à une demande : la durée
 * requise de référence, la plus longue des leurs ; les régimes qui l'opposent ;
 * l'âge d'ouverture le plus précoce, et le même sans l'invalidité ni
 * l'inaptitude — `null` quand aucun n'oppose d'âge ; `propres`, ce dernier
 * régime par régime.
 *
 * DEUX PASSES, ET LA SECONDE NE SERT QU'À QUI N'A PAS D'ANNUITÉS. Les régimes
 * en annuités commandent ; mais une carrière entière en points n'en a aucun,
 * et l'âge de référence restait nul — aucun âge ne lui était opposé, et un
 * chef d'exploitation pouvait liquider à cinquante ans sans que rien ne le
 * refuse. La durée de référence retombait de son côté sur 160, une durée que
 * plus aucune génération ne doit, et c'est elle que l'abattement du régime en
 * points opposait. Le régime FORFAITAIRE y est avec les points : la CNBF, dont
 * l'avocat seul partait à soixante ans avant 2004, quand son régime n'ouvrait
 * qu'à soixante-cinq (R. 723-30 du code de la sécurité sociale), la chambre de
 * commerce de Roubaix et la Compagnie générale des eaux, à soixante ans.
 */
function references(moteur, releve, codes) {
  const carriere = releve.carriere;
  // Un régime et celui qui lui succède liquident ensemble, sous les règles
  // de la caisse qui aurait le dossier : les autres membres du groupe sont
  // sautés partout où un régime liquide. À FAUX, chaque nom de caisse est
  // liquidé sur ses seules années — variante qui ne sert qu'à mesurer.
  const groupes = releve.groupes;
  let requis = 0;
  const opposants = [];
  let age = null;
  let sansInvalidite = null;
  const propres = new Map();
  for (const calculs of [["annuites"], ["points", "mixte", "forfaitaire"]]) {
    const candidates = [];
    for (const code of codes) {
      if ((groupes.get(code) ?? [code])[0] !== code) {
        continue;
      }
      const regime = moteur.catalogue.obtenir(code);
      const periode = periodeDeLiquidation(regime,
        auTrimestreCivil(moteur, code, carriere.dateLiquidation));
      if (periode === null || !calculs.includes(periode.type_calcul)) {
        continue;
      }
      if (periode.abattement_points === "agirc_arrco"
        || periode.abattement_points === "ircantec") {
        continue;
      }
      // Une complémentaire qui a SES âges ne dit pas quand le droit s'ouvre :
      // c'est le régime de base qu'elle accompagne qui le dit. Un régime de
      // base en annuités qui a les siens — SNCF, RATP, IEG — le dit, lui.
      if (periode.age_table && periode.type_calcul !== "annuites") {
        continue;
      }
      candidates.push([code, periode]);
    }
    // Ni une complémentaire en points sans table d'âges : la CARPV et la CAVEC
    // se demandent à soixante ans, la base des libéraux à l'âge de
    // L. 161-17-2 (L. 643-3, I). Voir le Python.
    const retenues = calculs.includes("points") ? basesDAbord(moteur, candidates) : candidates;
    for (const [code, periode] of retenues) {
      // Les quarante ans de l'avocat d'avant 2004 font sa pension entière, non
      // un taux plein : le forfait sans décote n'oppose sa durée à personne.
      if (periode.type_calcul !== "forfaitaire" || periode.decote_par_trimestre !== null) {
        requis = Math.max(requis, dureeRequise(moteur, periode, carriere)[0]);
        opposants.push(code);
      }
      const ageRegime = ageOuverture(moteur, periode, carriere);
      age = age === null ? ageRegime : Math.min(age, ageRegime);
      const sans = ageOuverture(moteur, periode, carriere, false);
      propres.set(code, sans);
      sansInvalidite = sansInvalidite === null ? sans : Math.min(sansInvalidite, sans);
    }
    if (age !== null) {
      break;
    }
  }
  return { requis, opposants, age, sansInvalidite, propres };
}

/**
 * Ce qui ouvre, un par un, les régimes que la demande sert avant leur âge
 * propre, celui que `reference` a lu, parce qu'un autre s'y ouvre déjà : le
 * régime général, à cinquante-cinq ans, de l'ancien cheminot handicapé, que la
 * SNCF sert depuis ses cinquante-quatre ans (L. 351-1-3). La demande ne dit
 * que le motif du plus précoce ; ceux-là s'interrogent à part, et leurs
 * complémentaires suivent leur réponse, celle qui part sans eux comprise : la
 * CAVP, servie au trimestre civil qui suit la CNAVPL. `examines`, les régimes
 * qui datent la demande de `codes`. Vide quand tous s'ouvrent au même titre.
 */
function motifsDesRegimesDevances(moteur, releve, codes, examines, reference) {
  const { carriere } = releve;
  // Les bases en points, que les régimes en annuités taisent.
  const propres = new Map([...reference.propres, ...references(moteur, releve,
    examines.filter((code) => !reference.propres.has(code))).propres]);
  const devances = new Set([...propres].filter(([code, age]) => (
    enMois(carriere.age_liquidation || 0.0) < enMois(age)
      && invalidite.radiationDuRegime(moteur, code, carriere) === null)).map(([code]) => code));
  if (devances.size === 0) {
    return new Map();
  }
  const { motif } = ouvrir(moteur, releve, devances);
  return new Map(codes.filter((code) => devances.has(code) || !propres.has(code))
    .map((code) => [code, motif]));
}

/**
 * Ce que le droit ouvre à la demande dont `releve` est le relevé. `regimes`
 * sont ceux que la demande vise quand ils ne liquident pas tous au même départ
 * (`departs.js`) : chacun s'ouvre à SON âge ; `null` : tous. Voir le Python.
 */
export function ouvrir(moteur, releve, regimes = null) {
  const carriere = releve.carriere;
  const { durees, droits } = releve;
  const anneeLiquidation = carriere.anneeLiquidation;
  const ageLiquidation = carriere.age_liquidation || 0.0;
  const majorationEnfants = durees.enfants;
  const codes = droits.codes.filter((code) => regimes === null || regimes.has(code));
  let fiabilite = Fiabilite.CERTIFIEE;

  // Durée requise de référence : celle du régime de base. C'est elle qui
  // commande le taux plein, donc aussi l'abattement des complémentaires —
  // un assuré au taux plein liquide sa complémentaire sans abattement, quel
  // que soit son âge. Les régimes qui l'opposent : ceux des fonctionnaires
  // ont leurs portes de la carrière longue. Âge d'ouverture des droits : le
  // plus précoce parmi les régimes de base que la demande liquide. Un
  // polypensionné liquide chaque pension à l'âge de son régime
  // (`departs.js`) ; quand tous liquident au même départ, c'est l'âge du
  // plus précoce qui ouvre ce départ. Le même, sans l'invalidité ni
  // l'inaptitude : l'âge qu'elles devancent.
  let reference = references(moteur, releve, codes);
  // Les régimes dont l'ouverture s'examine : ceux de la demande, ou, pour la
  // complémentaire qui suit sa base sans elle, ceux de la carrière.
  let examines = codes;
  let sansLaBase = new Set();
  if (regimes !== null && reference.age === null) {
    // UNE COMPLÉMENTAIRE LIQUIDÉE SANS SA BASE, à sa date (`departs.js`) : la
    // demande ne tient aucun régime qui oppose une durée ou un âge. Celle qui
    // suit sa base — la CAVP, la CARMF, servies au trimestre civil qui suit —
    // s'ouvre aux conditions des régimes de base de la carrière, carrière
    // longue comprise ; celle qui se demande à son âge, sans la base
    // (`SANS_LEUR_BASE`), ne leur doit que leur durée requise, comme
    // l'Ircantec qui devance une base qui n'ouvre pas encore, dès son âge
    // (`ageAuPlusTotSansLaBase`). Voir le Python.
    const bases = references(moteur, releve, droits.codes);
    const devance = (code) => {
      const periode = periodeDeLiquidation(moteur.catalogue.obtenir(code),
        carriere.dateLiquidation);
      const auPlusTot = periode === null ? null
        : ageAuPlusTotSansLaBase(moteur, periode, carriere);
      return auPlusTot !== null && bases.age !== null
        && enMois(ageLiquidation) >= enMois(auPlusTot)
        && enMois(ageLiquidation) < enMois(bases.age);
    };
    sansLaBase = new Set(codes.filter(devance));
    const suitSaBase = codes.some((code) => !SANS_LEUR_BASE.has(code)
      && !ETAGES_DE_BASE.has(moteur.catalogue.obtenir(code).etage) && !devance(code));
    // La CARCOM, complémentaire en points de l'Arrco qui se demande à son
    // âge, oppose la durée du taux plein que sa ligne lit, celle du régime
    // général (accord du 23 décembre 1996, article 2 ; accord du 13 novembre
    // 2003) : non celle du régime des mines, cent vingt trimestres, qu'est
    // sa base ; la tranche 2 qui part avec elle, de même.
    const siennes = codes.filter((code) => SANS_LEUR_BASE.has(code))
      .map((code) => periodeDeLiquidation(moteur.catalogue.obtenir(code),
        carriere.dateLiquidation))
      .filter((periode) => periode !== null && periode.abattement_points === "agirc_arrco");
    const requis = siennes.length === 0 ? bases.requis
      : Math.max(...siennes.map((periode) => dureeRequise(moteur, periode, carriere)[0]));
    reference = suitSaBase ? { ...bases, requis } : { ...reference, requis };
    examines = suitSaBase ? droits.codes : codes;
  }
  // UNE COMPLÉMENTAIRE QUI DEVANCE LE RÉGIME GÉNÉRAL, partie seule ou avec une
  // autre base — la pension de la CNRACL d'une infirmière de catégorie
  // active : l'Agirc-Arrco n'est servie sans abattement qu'« à l'âge auquel
  // il a obtenu la pension d'assurance vieillesse du régime général ou du
  // régime des assurances sociales agricoles à taux plein » (accord du
  // 17 novembre 2017, article 84, 3), et la table des trimestres manquants
  // est « subordonnée à la liquidation de la pension d'assurance vieillesse
  // par les régimes de base visés au paragraphe 3 de l'article 84 »
  // (article 85, 3) : tant que ces régimes ne s'ouvrent pas, l'âge seul.
  // Ouverts avant l'âge légal par la carrière longue ou le handicap, ils
  // servent le taux plein, et la complémentaire avec eux, sans coefficient
  // (article 84, 3 ; annexe E de 2011, article 2 bis) : la CARCOM du mineur
  // devenu salarié (`departs.js`).
  const parLArticle84 = new Set();
  const sansLaTable = new Set();
  if (regimes !== null) {
    const attendent = droits.codes.filter(
      (code) => REGIMES_DE_L_ARTICLE_84.has(code) && !regimes.has(code));
    const salaries = attendent.length > 0 ? references(moteur, releve, attendent) : null;
    if (salaries !== null && salaries.age !== null
        && enMois(ageLiquidation) < enMois(salaries.age)) {
      // Une seule fois : la demande qui tient l'un de ces régimes n'interroge
      // pas l'autre (le salarié agricole devenu salarié du régime général).
      const effetDuDepart = dateDEffet(carriere);
      const motifs = effetDuDepart === null || codes.some((code) => REGIMES_DE_L_ARTICLE_84.has(code))
        ? new Set() : tauxPleinAnticipeDuRegimeGeneral(moteur, effetDuDepart);
      const anticipee = motifs.size > 0
        && motifs.has(ouvrir(moteur, releve, new Set(attendent)).motif);
      for (const code of codes) {
        const periode = periodeDeLiquidation(moteur.catalogue.obtenir(code),
          carriere.dateLiquidation);
        if (periode === null) {
          continue;
        }
        if (anticipee && periode.abattement_points === "agirc_arrco") {
          parLArticle84.add(code);
        } else if (ageAuPlusTotSansLaBase(moteur, periode, carriere) !== null) {
          sansLaBase.add(code);
        }
      }
    }
  }
  // LE MINEUR SANS PENSION DU RÉGIME GÉNÉRAL NI DU RÉGIME AGRICOLE, et comme lui
  // le salarié de Nouvelle-Calédonie ou de Saint-Pierre-et-Miquelon : la table
  // des trimestres manquants lui reste fermée, « subordonnée à la liquidation
  // de la pension d'assurance vieillesse par les régimes de base visés »
  // (annexe E de 2011, article 4, pour toute liquidation prenant effet à
  // compter du 1er juillet 2011 ; accord du 17 novembre 2017, article 85, 3) ;
  // la durée du taux plein l'exonère encore, ses services miniers compris
  // (annexe E, article 5), jusqu'en 2018. L'accord du 17 novembre 2017 n'a
  // plus cet article : sa lettre ne sert sans coefficient, avant l'âge du 1°
  // de L. 351-8, qu'« à l'âge auquel il a obtenu la pension d'assurance
  // vieillesse du régime général ou du régime des assurances sociales
  // agricoles à taux plein » (article 84, 3 ; `duree_subordonnee_a_la_pension`,
  // lot du 4 décembre 2026, Q55). Les autres régimes spéciaux ne sont pas lus.
  const sansLaDuree = new Set();
  const effet = dateDEffet(carriere);
  const regleDesCoefficients = effet === null ? null
    : moteur.fichesDatees.regle(FICHE_DES_COEFFICIENTS_AGIRC_ARRCO, effet);
  if (regleDesCoefficients?.table_subordonnee_a_la_pension === true
      && droits.codes.some((code) => BASES_HORS_DE_L_ARTICLE_84.has(code))
      && !droits.codes.some((code) => REGIMES_DE_L_ARTICLE_84.has(code))) {
    for (const code of codes) {
      const periode = periodeDeLiquidation(moteur.catalogue.obtenir(code),
        carriere.dateLiquidation);
      // Les seuls régimes de l'accord (`regimes_anticipes`) et la CARCOM, qui
      // en sert les points : le RCI, qui emprunte leur barème, suit son
      // règlement (fiche `abattement_rci`).
      const delAccord = code === "carcom"
        || (regleDesCoefficients.regimes_anticipes ?? []).includes(code);
      if (periode !== null && periode.abattement_points === "agirc_arrco" && delAccord) {
        sansLaTable.add(code);
        if (regleDesCoefficients.duree_subordonnee_a_la_pension === true) {
          sansLaDuree.add(code);
        }
      }
    }
  }
  const requisReference = reference.requis || 160;
  const opposants = reference.opposants;
  let ageOuvertureReference = reference.age;
  const ageSansInvalidite = reference.sansInvalidite;

  // Trimestres réellement COTISÉS, tous régimes : ils commandent la carrière
  // longue et la majoration du minimum contributif. Ceux qu'un accord fait
  // compter hors de France le sont aussi.
  let trimestresCotises = carriere.trimestresCumules(carriere.lignes.filter(
    (ligne) => ligneCotisee(moteur, carriere, ligne) && ligne.annee <= anneeLiquidation,
  ));
  let etrangers = null;
  // Les trimestres hors de France cotisés, puis validés, que le départ des
  // assurés handicapés compte avec les autres.
  let etrangersDuHandicap = null;
  let famille = null;
  if (durees.etranger !== null) {
    famille = etranger.familleDesRegimes(moteur, codes);
    etrangers = durees.etranger.cotises[famille];
    etrangersDuHandicap = [etrangers, durees.etranger.pourLeTaux[famille]];
    trimestresCotises += durees.etranger.trimestresCotises(famille);
  }

  // Le droit ouvre-t-il cette liquidation à cet âge ? La question n'était pas
  // posée : le modèle servait une pension décotée à qui ne pouvait pas encore
  // liquider, ce qui n'est ni le droit ni un contrefactuel utile.
  let motifOuverture = "age_legal";
  if (ageSansInvalidite !== null && ageOuvertureReference !== null
      && ageOuvertureReference <= ageLiquidation && ageLiquidation < ageSansInvalidite) {
    // Le fonctionnaire radié pour invalidité liquide à sa radiation
    // (L. 24, I, 2°) ; l'inapte part avant l'âge légal de sa génération
    // (L. 351-1-5).
    motifOuverture = codes.some((code) => invalidite.radiationDuRegime(moteur, code, carriere)
      !== null) ? "invalidite" : "inaptitude";
  }
  // Le départ anticipé des assurés handicapés, avant l'âge légal de droit
  // commun : il passe avant l'inaptitude et la carrière longue. Voir le Python.
  const handicap = (ageSansInvalidite !== null && ageLiquidation < ageSansInvalidite
    && motifOuverture !== "invalidite")
    ? invalidite.ageDuHandicap(moteur, carriere, requisReference, codes, etrangersDuHandicap)
    : null;
  if (handicap !== null) {
    motifOuverture = "handicap";
    ageOuvertureReference = ageOuvertureReference === null ? handicap
      : Math.min(ageOuvertureReference, handicap);
  } else if (ageOuvertureReference !== null && ageLiquidation < ageOuvertureReference) {
    let anticipe = moteur.carriereLongue.ageDeDepart(
      carriere, anneeLiquidation,
      moteur.carriereLongue.cotisesReputes(
        carriere, trimestresCotises,
        majorationEnfants !== null ? majorationEnfants.trimestres : 0,
      ),
      requisReference, etrangers,
      moteur.carriereLongue.deLaFonctionPublique(opposants),
      // La durée d'assurance que le taux lit, tous régimes : celle que les
      // rédactions d'avant novembre 2012 opposent aussi.
      durees.pourLeTaux(famille),
      trimestresAgricoles(moteur, carriere),
    );
    // La clause de sauvegarde de 2023 : l'âge de la rédaction d'avant, à qui
    // en avait la durée avant le 1er septembre 2023 (`sauvegardeDe2023`).
    if (anticipe === null || enMois(ageLiquidation) < enMois(anticipe[0])) {
      const garde = sauvegardeDe2023(moteur, carriere, opposants.map((code) => [code, null]));
      if (garde !== null && (anticipe === null || garde[0] < anticipe[0])) {
        anticipe = garde;
      }
    }
    // Au mois près : la table écrit soixante ans et huit mois 60,67, que
    // l'âge exact, 60,666…, n'atteindrait jamais.
    if (anticipe !== null && enMois(ageLiquidation) >= enMois(anticipe[0])) {
      motifOuverture = "carriere_longue";
      ageOuvertureReference = anticipe[0];
      fiabilite = Math.min(fiabilite, anticipe[1]);
    } else {
      motifOuverture = "non_ouverte";
    }
  }

  return new Ouverture({
    carriere,
    requis: requisReference,
    age: ageOuvertureReference,
    motif: motifOuverture,
    motifsDesRegimes: motifOuverture === "age_legal" || motifOuverture === "invalidite"
      ? motifsDesRegimesDevances(moteur, releve, codes, examines, reference) : undefined,
    trimestresCotises,
    fiabilite,
    sansLaBase,
    parLArticle84,
    sansLaTable,
    sansLaDuree,
  });
}

/**
 * Les barèmes de décote dont la période lit sa durée requise comme la
 * fonction publique : la Banque de France a sa décote à elle depuis le
 * 19 novembre 2026 (fiche `decote_banque_de_france`), et garde ici les
 * lectures de la durée qu'elle avait, que cette étape n'a pas relues.
 */
const DUREE_DE_LA_FONCTION_PUBLIQUE = new Set(["fonction_publique", "banque_de_france"]);

/** @returns {[number, number|null]} durée requise opposable, et fiabilité. */
export function dureeRequise(moteur, periode, carriere) {
  // UN RÉGIME SPÉCIAL QUI ÉCRIT SES TABLES PASSE AVANT LA TABLE COMMUNE : la
  // SNCF, la RATP et les IEG — tables par génération à compter de leur date
  // d'effet, puis calendrier de 2008 lu au mois où les conditions sont réunies.
  const propre = dureePropre(moteur, periode, carriere);
  if (propre !== null) {
    return [propre[0], propre[2]];
  }
  // La fonction publique a sa propre montée en charge, 2004-2008, lue à
  // l'année d'ouverture du droit ; elle passe avant la table par génération.
  if (DUREE_DE_LA_FONCTION_PUBLIQUE.has(periode.bareme_decote)) {
    const ouverture = anneeOuvertureDesDroits(
      moteur, periode, carriere,
      (carriere.age_liquidation !== null && carriere.age_liquidation !== undefined)
        ? carriere.anneeLiquidation : 9999,
    );
    const transitoire = moteur.dureesRequisesFonctionPublique.trimestres(ouverture);
    if (transitoire !== null) {
      return transitoire;
    }
    // « Jusqu'en 2003 ; 150 » (loi du 21 août 2003, article 66, II) : le droit
    // ouvert avant la table garde la durée de la période où il s'est ouvert.
    if (moteur.dureesRequisesFonctionPublique.avantLaTable(ouverture)) {
      const ouverte = moteur.catalogue.obtenir(periode.regime)
        .aLaDate(premierJanvier(ouverture));
      if (ouverte !== null && ouverte.duree_requise_trimestres) {
        return [ouverte.duree_requise_trimestres, null];
      }
    }
  }
  // ET UN EMPLOI CLASSÉ N'A PAS LA DURÉE DE SA GÉNÉRATION : le XXIV, B de
  // l'article 10 de la loi du 14 avril 2023 pour l'État, et le II, B de
  // l'article 13 du décret n° 2023-435 pour la CNRACL et le FSPOEIE, lui en
  // fixent une propre « par dérogation à l'article L. 13 ».
  const derogation = derogationActive(moteur, periode, carriere);
  if (derogation !== null && derogation.dureeRequise !== null) {
    return [derogation.dureeRequise, derogation.fiabilite];
  }
  // LE PARENT DE TROIS ENFANTS a la durée de l'année que son départ anticipé
  // retient : celle des conditions réunies, ou celle des fonctionnaires qui ont
  // soixante ans l'année de ses soixante ans, d'avant la loi du 14 avril 2023.
  const parent = departParentTroisEnfants(moteur, periode, carriere);
  if (parent !== null) {
    const lue = parent.motif === MOTIF_ENFANT_INVALIDE
      ? dureeDuParentDUnEnfantInvalide(moteur, periode, carriere, parent)
      : dureeDeLAnnee(moteur, periode, anneeOuvertureDesDroits(
        moteur, periode, carriere,
        (carriere.age_liquidation !== null && carriere.age_liquidation !== undefined)
          ? carriere.anneeLiquidation : 9999,
      ));
    if (lue !== null) {
      return [lue[0], lue[1] === null || lue[1] === undefined
        ? parent.fiabilite : Math.min(lue[1], parent.fiabilite)];
    }
  }
  // Et ceux que ces marches ne visent pas — l'emploi classé né avant elles,
  // le militaire — n'ont pas davantage la durée de leur génération.
  const avantSoixanteAns = dureeRequiseAvantSoixanteAns(moteur, periode, carriere, derogation);
  if (avantSoixanteAns !== null) {
    return avantSoixanteAns;
  }
  if (periode.duree_requise_par_generation) {
    // LA DURÉE DU TEXTE EN VIGUEUR À LA DATE D'EFFET DE LA PENSION (fiche
    // `duree_requise_par_generation`, note de décision 0009, étape 3) : 150
    // trimestres jusqu'en 1993, l'escalier de R. 351-45, II, jusqu'en 2002,
    // 160 jusqu'en 2008, sauf au né en décembre 1942 parti le 1er janvier 2003
    // (III), puis la table de la loi de 2003, de 2014, de 2023 et de la
    // suspension. Sans date d'effet, ou quand la version ne dit rien de la
    // génération, la dernière version. La liquidation fictive des droits acquis
    // lit celle de la pension à venir.
    const dateEffet = carriere.effetDeLaDuree ?? dateDEffet(carriere);
    const lue = moteur.dureesRequises.deLaPension(dateEffet, carriere.generation);
    if (lue !== null) {
      // Les nés de 1953 à 1955 gardent jusqu'au décret de leur génération la
      // durée que la caisse leur opposait (circulaire Cnav 2011/25) : une
      // pratique de la caisse, que la fonction publique ne suit pas (OpenFisca
      // de même, test de l'oracle).
      if (dateEffet !== null && !DUREE_DE_LA_FONCTION_PUBLIQUE.has(periode.bareme_decote)) {
        const effet = carriere.anneeLiquidation * 12 + carriere.moisLiquidation;
        for (const [premiere, suivante, [annee, mois], trimestres] of DUREES_AVANT_LE_DECRET) {
          if (carriere.generation >= premiere && carriere.generation < suivante
              && effet <= annee * 12 + mois && trimestres < lue[0]) {
            // La date de la demande, que le modèle n'a pas, décide en 2011.
            const fiabilite = carriere.anneeLiquidation >= 2011
              ? Math.min(lue[1] ?? Fiabilite.MOYENNE, Fiabilite.MOYENNE)
              : lue[1];
            return [trimestres, fiabilite];
          }
        }
      }
      return lue;
    }
  }
  return [periode.duree_requise_trimestres || 160, null];
}

/**
 * La durée d'un droit qui s'ouvre avant soixante ans, ou null.
 *
 * Le militaire qui réunit ses services, l'emploi classé qui atteint son âge
 * anticipé ou minoré ne se voient pas opposer la durée de leur génération,
 * mais « celle exigée des fonctionnaires atteignant [soixante ans] l'année à
 * compter de laquelle la liquidation peut intervenir » — article 5, VI, de
 * la loi du 21 août 2003, puis L. 13, III, du code des pensions, que le XXIV
 * de la loi du 14 avril 2023 garde en vigueur par renvoi. Le militaire qui
 * peut liquider à compter du 1er septembre 2023 relève du C, 2°, du même
 * XXIV. Avant 2004, c'est la durée que la fiche portait l'année d'ouverture.
 * ``derogation`` est celle que dureeRequise vient de lire.
 *
 * @returns {[number, number|null] | null}
 */
export function dureeRequiseAvantSoixanteAns(moteur, periode, carriere, derogation) {
  if (!DUREE_DE_LA_FONCTION_PUBLIQUE.has(periode.bareme_decote)) {
    return null;
  }
  const militaire = droitMilitaire(moteur, periode, carriere);
  let age;
  let duC = false;
  if (militaire !== null) {
    age = militaire.ageOuverture;
  } else if (derogation !== null) {
    return dureeDeLEmploiClasse(moteur, periode, carriere);
  } else if (REGIMES_CODE_DES_PENSIONS.has(periode.regime)) {
    // Le fonctionnaire dont la carrière longue ou la limite d'âge ouvre le
    // droit avant soixante ans, sans l'âge anticipé ni minoré de la catégorie
    // active, relève du même C du XXIV : « autres que ceux mentionnés aux A
    // et B ».
    age = Math.min(ouvertureCarriereLongue(moteur, periode, carriere) ?? Infinity,
      ageDeLaLimite(moteur, periode, carriere) ?? Infinity);
    duC = true;
  } else {
    return null;
  }
  if (age >= AGE_DUREE_A_L_OUVERTURE) {
    return null;
  }
  // Le mois où l'âge est atteint, que la loi compare à ses dates (voir
  // `ouvrir.py`).
  const ouverture = DateMois.depuisRang(Math.min(
    carriere.moisDeLAnniversaire(age).rang, rangDuDepart(carriere)));
  if ((militaire !== null || duC) && ouverture.rang >= DUREE_XXIV_C_DEPUIS.rang) {
    return moteur.dureesRequisesAvantSoixanteAns.depuis2023(ouverture);
  }
  return dureeDeLAnnee(moteur, periode, ouverture.annee);
}

/** Le rang du mois du départ, infini pour une carrière sans départ. */
function rangDuDepart(carriere) {
  return carriere.age_liquidation === null || carriere.age_liquidation === undefined
    ? Infinity : carriere.dateLiquidation.rang;
}

/**
 * La durée de l'emploi classé né avant les marches de 2023, « celle applicable avant »
 * elles (loi n° 2023-270, article 10, XXIV, B) : la durée de « l'année à compter de
 * laquelle la liquidation peut intervenir » (L. 13, III), au titre de cet emploi
 * (`moisDeLaDerogation`) ou de la carrière longue, ou, à soixante ans ou plus, celle de
 * sa génération.
 *
 * @returns {[number, number|null] | null}
 */
function dureeDeLEmploiClasse(moteur, periode, carriere) {
  const ouverture = DateMois.depuisRang(Math.min(
    moisDeLaDerogation(moteur, periode, carriere, 1).rang,
    rangDeLaCarriereLongue(moteur, periode, carriere)));
  if (ouverture.rang < carriere.moisDeLAnniversaire(AGE_DUREE_A_L_OUVERTURE).rang) {
    return dureeDeLAnnee(moteur, periode, ouverture.annee);
  }
  const avant = DUREE_XXIV_C_DEPUIS.plusMois(-1);
  return moteur.dureesRequises.deLaPension(dateDEffet(
    rangDuDepart(carriere) > avant.rang ? carriere.liquideeAu(avant) : carriere),
  carriere.generation);
}

/**
 * La durée du parent d'un enfant invalide qui réunit ses conditions avant
 * soixante ans : celle « exigée des fonctionnaires atteignant l'âge mentionné
 * au même troisième alinéa [soixante ans] l'année à compter de laquelle la
 * liquidation peut intervenir » (loi n° 2003-775, article 5, VI, deuxième
 * alinéa, que l'article 17 de la loi n° 2010-1330 ajoute ; L. 13, III, du code
 * des pensions de 2014 à 2023) ; à compter du 1er septembre 2023, celle du C,
 * 2°, du XXIV de l'article 10 de la loi n° 2023-270, au mois des conditions.
 * Null à soixante ans ou plus : la durée de sa génération.
 *
 * @returns {[number, number|null] | null}
 */
function dureeDuParentDUnEnfantInvalide(moteur, periode, carriere, parent) {
  if (parent.ageOuverture >= AGE_DUREE_A_L_OUVERTURE) {
    return null;
  }
  let ouverture = carriere.moisDeLAnniversaire(parent.ageOuverture);
  if (carriere.age_liquidation !== null && carriere.age_liquidation !== undefined) {
    ouverture = DateMois.depuisRang(Math.min(
      ouverture.rang, carriere.dateLiquidation.rang));
  }
  return dureeAvantSoixanteAns(moteur, periode, ouverture);
}

/**
 * La durée d'une pension civile dont le droit s'ouvre ce mois-là, avant soixante ans et
 * hors de la catégorie active : celle de qui les atteint cette année-là, et à compter du
 * 1er septembre 2023 celle du C, 2°, du XXIV de l'article 10 de la loi n° 2023-270.
 *
 * @returns {[number, number|null] | null}
 */
function dureeAvantSoixanteAns(moteur, periode, ouverture) {
  return ouverture.rang >= DUREE_XXIV_C_DEPUIS.rang
    ? moteur.dureesRequisesAvantSoixanteAns.depuis2023(ouverture)
    : dureeDeLAnnee(moteur, periode, ouverture.annee);
}

/**
 * La durée « nécessaire pour obtenir le pourcentage maximum d'une pension civile et
 * militaire de retraite » (code des pensions, L. 17, d) à qui ouvre son droit à cet âge :
 * celle de sa génération, ou avant soixante ans celle de l'année où il l'ouvre.
 *
 * @returns {number}
 */
export function dureeDUnePensionCivile(moteur, periode, carriere, ageOuverture) {
  return (ageOuverture < AGE_DUREE_A_L_OUVERTURE
    ? dureeAvantSoixanteAns(moteur, periode, carriere.moisDeLAnniversaire(ageOuverture))
    : moteur.dureesRequises.deLaPension(dateDEffet(carriere), carriere.generation))[0];
}

/**
 * La durée « exigée des fonctionnaires atteignant [soixante ans] » cette
 * année-là : la montée en charge de 2004 à 2008, la table de L. 13, III, à
 * compter de 2009 — sa dernière ligne au-delà —, et avant 2004 celle que la
 * fiche du régime portait cette année-là ; null sans aucune. Voir le Python.
 *
 * @returns {[number, number|null] | null}
 */
export function dureeDeLAnnee(moteur, periode, annee) {
  const transitoire = moteur.dureesRequisesFonctionPublique.trimestres(annee);
  if (transitoire !== null) {
    return transitoire;
  }
  const parAnnee = moteur.dureesRequisesAvantSoixanteAns.parAnnee(annee);
  if (parAnnee !== null) {
    return parAnnee;
  }
  const enVigueur = moteur.catalogue.obtenir(periode.regime).aLaDate(premierJanvier(annee));
  if (enVigueur === null
      || enVigueur.duree_requise_trimestres === null
      || enVigueur.duree_requise_trimestres === undefined) {
    return null;
  }
  return [enVigueur.duree_requise_trimestres, null];
}

/**
 * L'âge où la carrière longue ouvre le droit de ce fonctionnaire, s'il l'ouvre
 * au plus tard à la liquidation ; `null` sinon.
 */
export function ouvertureCarriereLongue(moteur, periode, carriere) {
  if (carriere.age_liquidation === null || carriere.age_liquidation === undefined) {
    return null;
  }
  const age = ageCarriereLongue(moteur, carriere, [[periode.regime, periode]]);
  return age === null || age > carriere.age_liquidation + 1e-9 ? null : age;
}

/**
 * La durée que la carrière longue demande dans ces régimes, la plus longue : au
 * fonctionnaire, celle de sa génération, « applicable l'année où l'assuré atteint l'âge de
 * soixante ans » (D. 16-1 du code des pensions, puis L. 161-17-3 du code de la sécurité
 * sociale), quand même son emploi classé ou ses enfants lui en font opposer une autre.
 */
function dureeDeLaCarriereLongue(moteur, carriere, periodes) {
  return Math.max(...periodes.map(([, periode]) => (
    REGIMES_CODE_DES_PENSIONS.has(periode.regime)
      ? moteur.dureesRequises.deLaPension(dateDEffet(carriere), carriere.generation)
      : dureeRequise(moteur, periode, carriere))[0])) || 160;
}

/**
 * Le rang du mois où la carrière longue a ouvert le droit de ce fonctionnaire, infini si elle
 * ne l'ouvre pas à son départ. Les portes qui valent alors n'ont rien ouvert avant leur
 * premier mois ; celles d'avant l'ont pu, lues à sa veille.
 */
function rangDeLaCarriereLongue(moteur, periode, carriere) {
  const age = ouvertureCarriereLongue(moteur, periode, carriere);
  if (age === null) {
    return Infinity;
  }
  const lu = carriere.moisDeLAnniversaire(age).rang;
  const depuis = moteur.carriereLongue.portesDepuis(carriere);
  return lu >= depuis ? lu : Math.min(depuis, rangDeLaCarriereLongue(
    moteur, periode, carriere.liquideeAu(DateMois.depuisRang(depuis - 1))));
}

/**
 * L'âge que les emplois classés ouvrent à la pension de ce régime, et ce que leur
 * classement déplace avec lui ; null sans la durée de services qu'il demande.
 */
export function derogationActive(moteur, periode, carriere) {
  return derogationDuJour(moteur, periode, carriere, dateDEffet(carriere));
}

/** La même, la fiche `services_des_emplois_classes` lue à ce jour. */
function derogationDuJour(moteur, periode, carriere, effet) {
  const [derogation = null] = derogations(moteur, periode, carriere, effet);
  return derogation;
}

/**
 * Les âges que ces emplois ouvrent, chacun avec le mois où en sont faits les services,
 * `acquise` : l'âge minoré d'abord (`agesMinores`), puis l'âge anticipé, à dix-sept ans de
 * services « accomplis indifféremment » dans tout emploi que la pension compte pour
 * actif, les super-actifs compris (L. 24, I, 1° du code des pensions) : le policier parti
 * après vingt-deux ans l'a.
 *
 * Le régime doit servir la catégorie active — l'avoir dans ses
 * `avantages_non_contributifs` —, et la carrière tenir des emplois qu'il classe
 * (`compter.statutsActifs`) : la SNCF a ses agents de conduite, à qui la catégorie
 * active de la fonction publique ne dit rien.
 *
 * `durees` : l'année dont valent les durées de services, au plus tard, et non celle où l'agent
 * les atteint ; `ages` : l'âge jusqu'où rester dans son corps, par classement, quand ce n'est
 * pas l'âge minoré de sa génération.
 */
function* derogations(moteur, periode, carriere, effet, { durees = Infinity, ages = {} } = {}) {
  const classements = moteur.affiliations.classementsActifs;
  if (!periode.avantages_non_contributifs.includes("categorie_active")
      || !carriere.lignes.some((ligne) => ligne.affiliation in classements)) {
    return;
  }
  const regles = { ...compter.reglesDesServicesClasses(moteur, effet), durees, ages };
  // La règle est celle de la pension unique, que sert le régime quitté.
  const pension = coordonner.servicesDeLaPension(moteur, periode.regime, carriere);
  const actifs = compter.statutsActifs(moteur, regles, pension.cle);
  yield* agesMinores(moteur, carriere, actifs, pension, regles);
  const anticipe = ageDuClassement(moteur, carriere, actifs.map((statut) => classements[statut])
    .find((classement) => !(classement in regles.age_minore)), actifs, regles);
  if (anticipe !== null) {
    yield anticipe;
  }
}

/**
 * Le mois où le droit de l'emploi classé s'est ouvert, l'âge atteint et les services faits
 * pour l'un des âges qu'il lui ouvre, ou, s'ils viennent d'abord, l'âge légal, la limite
 * d'âge et le départ. `apres` compte les mois qui suivent le dernier mois de services : 0,
 * ses conditions sont réunies ; 1, il peut être radié des cadres, et sa pension liquidée.
 * La version en vigueur de la fiche des services classés n'ouvre aucun droit avant son
 * premier mois ; celle d'avant a pu en ouvrir un, l'âge anticipé de l'ancien policier.
 */
function moisDeLaDerogation(moteur, periode, carriere, apres = 0) {
  const ouvertures = (liquidee) => [
    ...derogations(moteur, periode, liquidee, dateDEffet(liquidee)),
  ].map(({ ageOuverture: age, acquise }) => Math.max(
    carriere.moisDeLAnniversaire(age).rang, acquise.rang + apres));
  const commun = carriere.moisDeLAnniversaire(Math.min(
    ageOuvertureCommun(moteur, periode, carriere),
    ageDeLaLimite(moteur, periode, carriere) ?? Infinity)).rang;
  const depart = rangDuDepart(carriere);
  const reforme = compter.debutDesServicesClasses(moteur, dateDEffet(carriere))?.rang ?? -Infinity;
  const lue = Math.min(...ouvertures(carriere));
  return DateMois.depuisRang(lue >= reforme ? Math.min(lue, commun, depart)
    : Math.min(reforme, commun, depart, ...ouvertures(
      carriere.liquideeAu(DateMois.depuisRang(reforme - 1)))));
}

/** L'âge de ce classement, si `statuts` font la durée de services qu'il exige ; sinon null. */
function ageDuClassement(moteur, carriere, classement, statuts, { durees }) {
  const derogation = moteur.agesCategorieActive.derogation(classement, carriere.generation);
  const acquise = derogation === null ? null : carriere.dateDeService(statuts,
    compter.servicesActifsRequis(moteur, carriere, classement, statuts,
      derogation.servicesRequis, durees), borneCarriere(carriere));
  return acquise === null ? null : { ...derogation, acquise };
}

/**
 * L'âge minoré du policier, du surveillant pénitentiaire, de l'égoutier et de l'ingénieur
 * du contrôle aérien, pour chacun de leurs emplois qui y a droit (`compter.ageMinore`).
 *
 * Jusqu'en août 2023, c'est l'âge d'un corps (`en_fonction`) : il ne va qu'à
 * l'agent dont ce corps est le dernier service public, sur les services qu'il y a
 * faits. Depuis, il va aussi à « l'ancien fonctionnaire », sur les années d'un seul
 * de ses emplois ou, « cumulées », sur celles de tous, la durée étant alors « celle
 * associée à l'emploi que le fonctionnaire a occupé le plus longtemps ».
 * L'ingénieur du contrôle aérien y compte tous ses services actifs.
 */
function* agesMinores(moteur, carriere, actifs, pension, regles) {
  const classements = moteur.affiliations.classementsActifs;
  const { en_fonction: enFonction, age_minore: minores } = regles;
  const exerces = new Set(carriere.affiliationsUtilisees());
  const durees = new Map(actifs
    .filter((statut) => exerces.has(statut) && classements[statut] in minores)
    .map((statut) => [statut, carriere.dureeDeService([statut], borneCarriere(carriere))]));
  const servis = [...durees.keys()].filter((statut) => durees.get(statut) > 0);
  const cumules = servis.filter(
    (statut) => minores[classements[statut]].services === "super_actifs");
  const laPlusLongue = Math.max(...cumules.map((statut) => durees.get(statut)));
  // Les services sur lesquels se juge la durée de chaque emploi.
  const comptes = (statut) => ({
    du_corps: [statut],
    super_actifs: durees.get(statut) === laPlusLongue ? cumules : [statut],
    actifs,
  })[minores[classements[statut]].services];
  // Le contrôleur aérien en dernier : sa décote s'annule deux ans plus tard (L. 14 bis, 6°).
  const emplois = enFonction
    ? servis.filter((statut) => statut === pension.services.at(-1)?.statut)
    : [...cumules, ...servis.filter((statut) => !cumules.includes(statut))];
  for (const emploi of emplois) {
    const lue = ageDuClassement(moteur, carriere, classements[emploi], comptes(emploi), regles);
    if (lue === null) {
      continue;
    }
    const radiation = enFonction
      ? coordonner.dernierEmploiPublic(moteur, pension.cle, carriere).radiation : null;
    const derogation = { ...lue, ageOuverture: compter.ageMinore(regles, lue, emploi, radiation) };
    const acquise = derogation.ageOuverture === Infinity ? null : acquisitionDeLAgeMinore(
      moteur, carriere, derogation, comptes(emploi), pension, { ...regles, radiation });
    if (acquise !== null) {
      yield { ...derogation, acquise };
    }
  }
}

/**
 * Le mois où l'âge minoré a tous ses services, ou null, de ce qu'il demande de plus que sa
 * durée : tant qu'il est celui d'un corps, de l'avoir en le quittant, ou d'y servir jusqu'à
 * son départ ; et, de l'égoutier, une part de sa durée faite de suite, la dernière alors, et
 * une durée de tous ses services publics (`part_de_suite` et `services_effectifs`).
 */
function acquisitionDeLAgeMinore(moteur, carriere, derogation, comptes, pension, regles) {
  const { en_fonction: enFonction, age_minore: minores, durees, ages, radiation } = regles;
  const { services, regimes } = pension;
  const { classement, servicesRequis, acquise } = derogation;
  if (enFonction && radiation.rang < Math.min(rangDuDepart(carriere), carriere.moisDeLAnniversaire(
    ages[classement] ?? derogation.ageOuverture).rang)) {
    return null;
  }
  const { part_de_suite: part, services_effectifs: enTout } = minores[classement];
  if (part === undefined) {
    return acquise;
  }
  const suites = suitesDeService(services.filter(({ statut }) => comptes.includes(statut)));
  const requis = compter.servicesActifsRequis(
    moteur, carriere, classement, comptes, servicesRequis, durees);
  const deSuite = (enFonction ? suites.slice(-1) : suites)
    .map((suite) => moisDeLaDuree(suite, part * requis)).find((mois) => mois !== null);
  // Le service national se déduit de la durée requise : il n'y entre pas une seconde fois.
  const deTous = moisDeLaDuree(services.filter(({ motif }) => !motif), compter.servicesActifsRequis(
    moteur, carriere, enTout, coordonner.statutsRoutesVers(moteur, [...regimes]),
    moteur.dureesServicesActifs.dureeDeBase(enTout), durees));
  return deSuite === undefined || deTous === null ? null
    : DateMois.depuisRang(Math.max(acquise.rang, deSuite.rang, deTous.rang));
}

/**
 * L'âge du premier départ que l'assuré peut prendre sous l'uniforme une fois ses services dans
 * ces `statuts` portés à tant d'`annees` (`Carriere.ageDeService`) ; `null` s'ils ne le sont pas.
 */
function ageSousLUniforme(moteur, carriere, statuts, annees) {
  const atteinte = carriere.dateDeService(statuts, annees);
  const sousLUniforme = atteinte === null ? undefined : carriere.tranchesDeService((statut) => (
    Object.hasOwn(moteur.affiliations.categoriesMilitaires, statut)))
    .find((tranche) => finDeLaTranche(tranche).rang > atteinte.rang);
  if (sousLUniforme === undefined) {
    return null;
  }
  const debut = new DateMois(sousLUniforme.annee, sousLUniforme.debut);
  return carriere.ageAu((debut.rang > atteinte.rang ? debut : atteinte).plusMois(1));
}

/**
 * Ce que la pension militaire oppose à cet assuré, ou null.
 *
 * Elle ne s'ouvre pas à un âge mais à une DURÉE — dix-sept ans de services
 * effectifs pour un non-officier, vingt-sept pour un officier (L. 24, II).
 * Qui la réunit liquide aussitôt, comme qui est radié par la limite d'âge de
 * son grade (`radieParLimiteDAge`) ; qui ne la réunit pas mais a quinze ans
 * de services attend l'âge de jouissance différée de l'article L. 25 ; qui a
 * moins de quinze ans et n'est pas radié à sa limite n'a pas de pension
 * militaire.
 *
 * Rien non plus à la pension d'un emploi civil, qui s'ouvre, se décote et se surcote comme celle
 * de tout civil, même quand elle compte des services militaires que l'armée ne pensionne pas
 * (L. 11, 2°). Celle de qui finit sous l'uniforme est militaire, et réunit ses « services
 * effectifs », civils et militaires (`coordonner.droitAPension`, dont la `cle` dit laquelle c'est) ;
 * l'emploi public civil qui la suit n'y change rien (`coordonner.avecLaPensionMilitaireAPart`).
 */
export function droitMilitaire(moteur, periode, carriere) {
  if (!periode.avantages_non_contributifs.includes("categorie_active")) {
    return null;
  }
  const categories = moteur.affiliations.categoriesMilitaires;
  const statuts = Object.keys(categories);
  const derniere = carriere.tranchesDeService(
    (statut) => Object.hasOwn(categories, statut), borneCarriere(carriere)).at(-1);
  if (derniere === undefined) {
    return null;
  }
  const droit = coordonner.droitAPension(
    moteur, periode.regime, carriere, carriere.anneeLiquidation);
  if (droit?.cle !== "militaires") {
    return null;
  }
  // L'officier ou le non-officier qu'il est « à la date de [son] admission à la retraite », et
  // tous ses services : l'officier sorti du rang garde ceux de sous-officier (L. 24, II).
  const categorie = categories[derniere.statut];
  const base = moteur.dureesServicesMilitaires.dureeDeBase(categorie);
  if (base === null) {
    return null;
  }
  const comptes = coordonner.statutsRoutesVers(moteur, [...droit.regimes]);
  const dateBase = carriere.dateDeService(comptes, base);
  const anneeBase = dateBase === null
    ? 9999.0
    : dateBase.annee + (dateBase.mois - 1) / 12;
  const requises = moteur.dureesServicesMilitaires.anneesRequises(categorie, anneeBase);
  if (requises === null || requises === undefined) {
    return null;
  }
  const [anneesRequises] = requises;
  let fiabilite = requises[1];
  const servies = carriere.dureeDeService(comptes, borneCarriere(carriere));
  const ageRequis = ageSousLUniforme(moteur, carriere, comptes, anneesRequises);
  let ageOuverture;
  let differee;
  // La radiation des cadres, le mois qui suit le dernier mois servi : la
  // décote se choisit à l'âge où le militaire est « mis à la retraite » (L. 14,
  // II), non à celui où sa pension différée entre en jouissance.
  const dernier = carriere.dateDeService(comptes, servies);
  const radiation = dernier === null ? null : dernier.plusMois(1);
  const parLimite = servies + 1e-9 >= anneesRequises && ageRequis !== null
    ? null : radieParLimiteDAge(moteur, carriere);
  if (servies + 1e-9 >= anneesRequises && ageRequis !== null) {
    ageOuverture = ageRequis;
    differee = false;
  } else if (servies + 1e-9 >= SERVICES_MINIMAUX_MILITAIRES) {
    const parGeneration = moteur.agesJouissanceMilitaire.age(carriere.generation);
    if (parGeneration === null) {
      return null;
    }
    ageOuverture = officierRadieAvant1967(moteur, carriere, categorie, comptes, servies)
      ?? parGeneration[0];
    differee = true;
    fiabilite = Math.min(fiabilite, parGeneration[1]);
  } else if (parLimite === null) {
    return null;
  }
  // Radié par limite d'âge, le militaire relève de L. 24, II, et non de L. 25,
  // qui ne vise que les militaires « autres que ceux mentionnés à l'article
  // L. 24 » : sa pension s'ouvre à la radiation, et sa durée requise se lit à
  // l'« année au cours de laquelle sont réunies les conditions mentionnées au
  // I et au II de l'article L. 24 » (loi n° 2003-775, article 66, II ; XXIV,
  // C, de la loi n° 2023-270 : « pouvant liquider leur pension »).
  if (parLimite !== null) {
    ageOuverture = parLimite;
    differee = false;
  }
  return {
    categorie,
    radiation,
    ageOuverture,
    // « La durée de services militaires effectifs » (L. 14, II).
    trimestresServis: carriere.dureeDeService(statuts, borneCarriere(carriere)) * 4,
    trimestresCible: Math.round(anneesRequises * 4) + TRIMESTRES_DECOTE_MILITAIRE,
    jouissanceDifferee: differee,
    fiabilite,
  };
}

/**
 * L'âge où le militaire est radié des cadres par la limite d'âge de son grade,
 * ou null : sa pension se liquide dès cette radiation, sans la durée de
 * services (L. 24, II, 1° et 2°, et, avant 1982, la « jouissance immédiate »
 * de l'officier radié par limite d'âge). La limite est celle de la fiche
 * `limite_age_militaires` au dernier emploi militaire, officier ou non, au
 * grade présumé quand la saisie ne le porte pas. Trois cas : la radiation que
 * `limite_age.radiationDuMilitaire` impose, quand le départ déclaré la dépasse ; les
 * services militaires qui s'achèvent à la limite ou après (la radiation, le
 * mois qui suit le dernier mois servi) ; ceux qu'un autre métier suit à la
 * limite (`limite_age.suiviALaLimite`). Le droit à pension (L. 6) reste à
 * part : sans lui, la carrière n'est pas routée à l'État
 * (`coordonner.droitAPension`).
 */
function radieParLimiteDAge(moteur, carriere) {
  const militaires = new Set(Object.keys(moteur.affiliations.categoriesMilitaires));
  const imposee = limiteAge.radiationDuMilitaire(moteur, carriere);
  if (imposee !== null && militaires.has(imposee.affiliation)) {
    return imposee.age;
  }
  const statuts = [...militaires];
  const servies = carriere.dureeDeService(statuts, borneCarriere(carriere));
  const dernier = carriere.dateDeService(statuts, servies);
  const lignes = carriere.lignes.filter((ligne) => militaires.has(ligne.affiliation));
  if (dernier === null || lignes.length === 0) {
    return null;
  }
  const limite = limiteAge.limiteDeLaLigne(moteur, carriere, lignes[lignes.length - 1]);
  if (limite === null) {
    return null;
  }
  const radiation = dernier.plusMois(1);
  const age = carriere.ageAu(radiation);
  if (Math.round(age * 12) >= Math.round(limite * 12)) {
    return age;
  }
  return limiteAge.suiviALaLimite(carriere, radiation, limite) ? limite : null;
}

/** La fiche de l'ouverture de la pension militaire, lue à la date d'effet. */
export const FICHE_DE_L_OUVERTURE_MILITAIRE = "ouverture_pension_militaire";

/**
 * L'âge où entre en jouissance l'officier radié avant le 1er janvier 1967 sans
 * ses vingt-cinq ans de services, ou null hors de ce cas : « au jour où ils
 * auraient atteint vingt-cinq ans de services ou la limite d'âge en vigueur à
 * la date de leur radiation des cadres » (loi n° 64-1339, art. 9), et non à
 * cinquante ans (L. 25, 2°). La version de la fiche à la date d'effet le dit
 * (`officiers_radies_avant_1967`), radiation comprise entre la date d'effet
 * du code et le 1er janvier 1967 (art. 2 : les droits ouverts depuis) ; la
 * radiation est le mois qui suit le dernier mois servi, la limite d'âge celle
 * du dernier emploi d'officier.
 */
function officierRadieAvant1967(moteur, carriere, categorie, statuts, servies) {
  if (categorie !== "officier") {
    return null;
  }
  const version = moteur.fichesDatees.version(
    FICHE_DE_L_OUVERTURE_MILITAIRE, dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  const regle = version === null ? null : (version.parametres.officiers_radies_avant_1967 ?? null);
  if (regle === null || servies + 1e-9 >= regle.services_annees) {
    return null;
  }
  const dernier = carriere.dateDeService(statuts, servies);
  if (dernier === null) {
    return null;
  }
  const radiation = dernier.plusMois(1);
  const rang = (jour) => {
    const [annee, mois] = jour.split("-").map(Number);
    return annee * 12 + mois;
  };
  const radiee = radiation.annee * 12 + radiation.mois;
  if (radiee < rang(regle.radiation_depuis) || radiee >= rang(regle.radiation_avant)) {
    return null;
  }
  const vingtCinqAns = carriere.ageAu(radiation) + regle.services_annees - servies;
  const statutsSet = new Set(statuts);
  const lignes = carriere.lignes.filter((ligne) => statutsSet.has(ligne.affiliation));
  const limite = lignes.length === 0 ? null
    : limiteAge.limiteDeLaLigne(moteur, carriere, lignes[lignes.length - 1]);
  return limite === null ? vingtCinqAns : Math.min(vingtCinqAns, limite);
}

/**
 * Le départ anticipé que ce régime ouvre au parent de trois enfants, ou null
 * (fiche `depart_anticipe_parents_trois_enfants`) : l'âge où il réunit quinze
 * ans de services et son troisième enfant, d'où la pension s'ouvre à tout âge
 * (L. 24, I, 3°) ; l'année à laquelle se lisent la durée et la décote, celle
 * des conditions réunies (loi n° 2003-775, article 66, II et III), ou, hors de
 * l'ancien calcul que garde la loi du 9 novembre 2010, celle des soixante ans,
 * ou de l'âge de la catégorie active (article 44, IV). L'interruption
 * d'activité pour chaque enfant est présumée de la mère seule ; le militaire
 * en est écarté. Le parent d'un enfant de plus d'un an invalide à 80 % a le
 * même départ (même 3°), sans la limite de 2012, à l'année de ses conditions
 * (`motif` : `enfant_invalide`) ; à la première des deux qui s'ouvre.
 *
 * @returns {{ageOuverture: number, anneeDesParametres: number,
 *   ancienCalcul: boolean, motif: string, version: string, fiabilite: number} | null}
 */
export function departParentTroisEnfants(moteur, periode, carriere) {
  if (!REGIMES_CODE_DES_PENSIONS.has(periode.regime)) {
    return null;
  }
  const dateEffet = dateDEffet(carriere);
  const version = moteur.fichesDatees.version(
    FICHE_PARENTS_DE_TROIS_ENFANTS, dateEffet ?? SANS_DATE_D_EFFET);
  if (version === null) {
    return null;
  }
  const parametres = version.parametres;
  if (!parametres.existe || !parametres.regimes.includes(periode.regime)) {
    return null;
  }
  const { beneficiaire, calcul } = parametres;
  if (!BENEFICIAIRES_DES_PARENTS.includes(beneficiaire)) {
    throw new Error(`${FICHE_PARENTS_DE_TROIS_ENFANTS}.${version.id} : `
      + `bénéficiaire inconnu, ${JSON.stringify(beneficiaire)}`);
  }
  if (!CALCULS_DES_PARENTS.includes(calcul)) {
    throw new Error(`${FICHE_PARENTS_DE_TROIS_ENFANTS}.${version.id} : `
      + `calcul inconnu, ${JSON.stringify(calcul)}`);
  }
  // L'interruption d'activité pour chaque enfant, présumée de la mère seule.
  if (carriere.sexe !== "F") {
    return null;
  }
  if (carriere.naissancesDesEnfants.length < Number(parametres.enfants)
      && ((parametres.enfant_invalide_depuis ?? null) === null
        || carriere.enfantInvalide === null)) {
    return null;
  }
  if (droitMilitaire(moteur, periode, carriere) !== null) {
    return null;
  }
  const statuts = coordonner.statutsRoutesVers(moteur, regimesDesServicesDesParents());
  const services = carriere.dateDeService(statuts, Number(parametres.services_requis_annees));
  if (services === null) {
    return null;
  }
  const fiabilite = fiabiliteDepuisTexte(parametres.fiabilite);
  const trois = troisEnfantsReunis(carriere, parametres, services);
  const invalide = enfantInvalideReuni(carriere, parametres, services, dateEffet);
  // Le premier des deux qui réunit les conditions ; à égalité, les trois
  // enfants. Mais hors de l'ancien calcul, l'enfant invalide d'abord : la mère
  // remplit le 3° permanent, quand le III de l'article 44 n'est qu'une
  // possibilité conservée « par dérogation », et son IV, l'année des soixante
  // ans, ne vise que les fonctionnaires « mentionnés au III ».
  if (invalide !== null && (trois === null || invalide.rang < trois.rang
      || (calcul === "loi_du_9_novembre_2010"
        && !ancienCalculDesParents(moteur, periode, carriere, parametres, dateEffet)))) {
    // L'année des conditions, pour la durée (loi n° 2003-775, article 5, VI,
    // deuxième alinéa, depuis la loi du 9 novembre 2010) et la décote
    // (article 66, II et III) ; l'ancien minimum garanti avant 2011.
    return {
      ageOuverture: carriere.ageAu(invalide), anneeDesParametres: invalide.annee,
      ancienCalcul: parametres.calcul === "annee_des_conditions",
      motif: MOTIF_ENFANT_INVALIDE, version: version.id, fiabilite,
    };
  }
  if (trois === null) {
    return null;
  }
  const age = carriere.ageAu(trois);
  if (calcul === "annee_des_conditions"
      || ancienCalculDesParents(moteur, periode, carriere, parametres, dateEffet)) {
    return {
      ageOuverture: age, anneeDesParametres: trois.annee, ancienCalcul: true,
      motif: MOTIF_TROIS_ENFANTS, version: version.id, fiabilite,
    };
  }
  return {
    ageOuverture: age,
    anneeDesParametres: carriere.annee_naissance + ageDesParents(
      parametres.ages_de_l_annee_retenue,
      derogationDuJour(moteur, periode, carriere, String(parametres.ancien_calcul_au))),
    ancienCalcul: false,
    motif: MOTIF_TROIS_ENFANTS,
    version: version.id,
    fiabilite,
  };
}

/**
 * Le mois où le parent de trois enfants réunit ses conditions — le dernier
 * des trois enfants et des quinze ans de services —, s'il les réunit avant
 * `conditions_reunies_avant` ; null sinon.
 */
function troisEnfantsReunis(carriere, parametres, services) {
  const enfants = Number(parametres.enfants);
  const naissances = carriere.naissancesDesEnfants.map(([, naissance]) => naissance).sort();
  if (naissances.length < enfants) {
    return null;
  }
  const naissance = naissances[enfants - 1];
  const enfant = new DateMois(Number(naissance.slice(0, 4)), Number(naissance.slice(5, 7)));
  const reunies = enfant.rang > services.rang ? enfant : services;
  const avant = parametres.conditions_reunies_avant ?? null;
  if (avant !== null && reunies.rang >= new DateMois(
    Number(avant.slice(0, 4)), Number(avant.slice(5, 7))).rang) {
    return null;
  }
  return reunies;
}

/**
 * Le mois où le parent d'un enfant invalide réunit ses conditions — l'enfant
 * de plus d'un an invalide à 80 % (`Carriere.enfantInvalide`) et les quinze
 * ans de services —, quand la version de la date d'effet ouvre ce départ
 * (`enfant_invalide_depuis`) et qu'elles le sont au plus tard au départ : « Les
 * conditions d'ouverture du droit liées à l'enfant doivent être remplies à la
 * date de la demande de pension » (L. 24, I, 3°, depuis 2011). Null sinon.
 */
function enfantInvalideReuni(carriere, parametres, services, dateEffet) {
  const depuis = parametres.enfant_invalide_depuis ?? null;
  const enfant = carriere.enfantInvalide;
  if (depuis === null || enfant === null
      || (dateEffet !== null && String(depuis) > dateEffet)) {
    return null;
  }
  const reunies = enfant.rang > services.rang ? enfant : services;
  if (dateEffet !== null && reunies.rang > new DateMois(
    Number(dateEffet.slice(0, 4)), Number(dateEffet.slice(5, 7))).rang) {
    return null;
  }
  return reunies;
}

/**
 * L'ancien calcul que le IV de l'article 44 de la loi du 9 novembre 2010 garde :
 * à la pension qui prend effet au plus tard à `ancien_calcul_jusqu_a`, demandée
 * avant 2011 par présomption (1°) ; à qui était, à `ancien_calcul_au`, à moins de
 * `ancien_calcul_a_moins_de` années de son âge d'ouverture d'avant la loi (2°) : celui
 * que lui ouvraient ses services faits ce jour-là, ou celui que l'emploi classé qu'il tenait
 * lui ouvre à sa liquidation, la règle des services classés, leurs durées et leurs âges
 * restant ceux de ce jour, et l'âge minoré à qui tient l'emploi.
 */
function ancienCalculDesParents(moteur, periode, carriere, parametres, dateEffet) {
  const jusquA = parametres.ancien_calcul_jusqu_a ?? null;
  if (jusquA !== null && dateEffet !== null && dateEffet <= jusquA) {
    return true;
  }
  const jour = String(parametres.ancien_calcul_au);
  const annee = Number(jour.slice(0, 4));
  const mois = premierMoisDepuis(jour);
  const veille = mois.plusMois(-1);
  const { services } = coordonner.servicesDeLaPension(moteur, periode.regime, carriere);
  const { age_minore: minores } = compter.reglesDesServicesClasses(moteur, jour);
  const emploiTenu = ({ rang }) => moteur.affiliations.classementsActifs[services.find(
    (tranche) => new DateMois(tranche.annee, tranche.debut).rang <= rang
      && finDeLaTranche(tranche).rang > rang)?.statut];
  const alors = { durees: annee, ages: parametres.ages_avant_la_loi };
  const ouverts = (vue, tenu) => [...derogations(moteur, periode, vue, jour, alors)]
    .filter(({ classement }) => classement === tenu || !(classement in minores));
  const tenu = emploiTenu(mois);
  const avantLaLoi = Math.min(...[
    null,
    ...ouverts(carriere.liquideeAu(veille), emploiTenu(veille)),
    ...(tenu === undefined ? [] : ouverts(carriere, tenu)),
  ].map((derogation) => ageDesParents(parametres.ages_avant_la_loi, derogation)));
  return carriere.annee_naissance + avantLaLoi - Number(parametres.ancien_calcul_a_moins_de)
    < annee;
}

/** L'âge que la fiche des parents donne au classement de cet emploi, `sedentaire` sans lui. */
function ageDesParents(ages, derogation) {
  const classement = derogation?.classement ?? "sedentaire";
  if (!(classement in ages)) {
    throw new Error(`${FICHE_PARENTS_DE_TROIS_ENFANTS} : `
      + `aucun âge pour le classement ${JSON.stringify(classement)}`);
  }
  return Number(ages[classement]);
}

/**
 * Âge légal opposable à cet assuré dans ce régime.
 *
 * Trois droits se superposent, du plus particulier au plus général : la
 * pension militaire, qui s'ouvre à une durée de services ; la catégorie
 * active, qui avance l'âge de cinq ou de dix années ; le droit commun. Le
 * départ anticipé du parent de trois enfants l'avance à la date où il en réunit
 * les conditions ; `parentsCompris` faux le laisse de côté, pour le minimum
 * garanti.
 */
export function ageOuverture(moteur, periode, carriere, invaliditeComprise = true,
  parentsCompris = true) {
  let age = ageOuvertureDeDroitCommun(moteur, periode, carriere);
  if (parentsCompris) {
    const parent = departParentTroisEnfants(moteur, periode, carriere);
    if (parent !== null) {
      age = Math.min(age, parent.ageOuverture);
    }
  }
  if (!invaliditeComprise) {
    return age;
  }
  // L'invalidité l'abaisse, dans les régimes qui la connaissent : le
  // fonctionnaire radié pour invalidité liquide à sa radiation (L. 24, I, 2°) ;
  // l'inapte part à soixante-deux ans depuis 2023 (L. 351-1-5).
  const radiation = invalidite.radiationDuRegime(moteur, periode.regime, carriere);
  if (radiation !== null) {
    age = Math.min(age, carriere.ageAu(radiation.date));
  }
  const inapte = invalidite.ageDInaptitude(moteur, periode.regime, carriere);
  if (inapte !== null) {
    age = Math.min(age, inapte);
  }
  // La section qui écrit l'âge de son inapte (`age_ouverture_de_l_inapte`) :
  // « a) 62 ans pour les affiliés relevant du a du 2° de l'article L. 643-4 »,
  // à la CAVOM depuis le 1er janvier 2025 ; cinquante-cinq ans à Mayotte de
  // 1987 à 2002 (décret n° 87-175, articles 6, 27 et 28). Le régime qui arrête à un âge
  // la pension de ses invalides leur ouvre alors la retraite (`age_ouverture_de_l_invalide`) :
  // l'avocat, à soixante ans (R. 723-55). Voir le Python.
  const invalide = invalidite.invalideDuRegime(moteur, periode.regime, carriere);
  const ageDeLInapte = (carriere.inaptitude ? periode.age_ouverture_de_l_inapte : null)
    ?? (invalide ? periode.age_ouverture_de_l_invalide : null) ?? null;
  const prisonnier = ageDeLAncienCombattant(moteur, periode, carriere);
  const moisDeGuerre = moisDeGuerreAjoutes(periode, carriere);
  if (ageDeLInapte === null && prisonnier === null && moisDeGuerre === 0) {
    return age;
  }
  // Sous le seuil de son forfait, rien ne s'ouvre avant l'âge, ou l'allocation seule, que
  // l'ancien combattant attend : « soixante-cinq ans ou [...] soixante ans s'ils sont atteints
  // d'une incapacité physique d'exercer la profession » (R. 723-56, 1°).
  const pension = exerceAssezPourLeForfait(moteur, periode, carriere);
  if (!pension && periode.seuil_du_forfait.sous_le_seuil === "aucune") {
    return age;
  }
  age = Math.min(age, ageDeLInapte ?? Infinity) - moisDeGuerre / MOIS_PAR_AN;
  return Math.max(0, pension ? Math.min(age, prisonnier ?? Infinity) : age);
}

/**
 * L'âge où la section ouvre ses droits à l'ancien prisonnier ou combattant
 * (`age_ouverture_des_anciens_combattants`), ou `null` : celui du premier mois
 * où il a l'âge du palier de ses mois de guerre et celui que la table donne à
 * l'année de ce mois, l'année d'« entrée en jouissance » (décret n° 74-434,
 * article 2). L'artisan né en mars 1915, trente mois de captivité, reçoit ses
 * droits d'avant 1973 à soixante-deux ans en 1977 ; né en mars 1912, avec
 * cinquante-quatre mois, il lui faut soixante-trois ans en 1974, soixante
 * dès 1975 (décret n° 74-1197) : le 1er janvier 1975.
 */
export function ageDeLAncienCombattant(moteur, periode, carriere) {
  const table = periode.age_ouverture_des_anciens_combattants ?? null;
  const date = dateDEffet(carriere);
  if (table === null || date === null || !(carriere.moisDeGuerre > 0)) {
    return null;
  }
  const regle = moteur.fichesDatees.regle(categories.FICHE_DES_ANCIENS_COMBATTANTS, date);
  if (!regle || !regle.existe) {
    return null;
  }
  // Les paliers seuls : le plancher de l'année est celui de la table, non
  // celui que la version de 1974 écrit pour le régime général.
  const palier = categories.ageDesAnciensCombattants(moteur,
    { ...regle, age_minimum: undefined }, carriere, carriere.moisDeGuerre, periode.regime);
  if (palier === null) {
    return null;
  }
  const annees = Object.keys(table).map(Number).sort((x, y) => x - y);
  const origine = carriere.origineDesAges.rang;
  for (const [k, debut] of annees.entries()) {
    const fin = k + 1 < annees.length ? annees[k + 1] : null;
    const age = Math.max(palier, Number(table[debut]));
    // Le premier mois de l'année où cet âge est atteint, s'il tombe avant
    // l'année suivante de la table.
    const rang = Math.max(new DateMois(debut, 1).rang, origine + Math.ceil(age * MOIS_PAR_AN - 1e-9));
    if (fin === null || rang < new DateMois(fin, 1).rang) {
      return (rang - origine) / MOIS_PAR_AN;
    }
  }
  return null;
}

/** La fiche de l'âge des emplois classés de la Banque de France (articles 26 et 72). */
export const FICHE_AGE_BANQUE_DE_FRANCE_ACTIFS = "age_ouverture_banque_de_france_actifs";

/**
 * L'âge auquel l'agent de la Banque de France ouvre son droit quand il déclare
 * un emploi des catégories que le conseil général nomme (fiche
 * `age_ouverture_banque_de_france_actifs`), ou `null` : la date d'effet choisit
 * la rédaction — la dernière, sans départ daté —, et la date de naissance la
 * ligne. Sans ligne, l'âge du régime.
 */
export function ageDesEmploisClassesDeLaBanque(moteur, periode, carriere) {
  if (periode.regime !== "banque_de_france" || carriere.emploiDeLaBanque !== "active") {
    return null;
  }
  const version = moteur.fichesDatees.versionAuxDates(FICHE_AGE_BANQUE_DE_FRANCE_ACTIFS,
    { "liquidation.date_effet": dateDEffet(carriere) ?? "9999-12-31" });
  if (version === null) {
    return null;
  }
  const deux = (n) => String(n).padStart(2, "0");
  const naissance = carriere.dateNaissance;
  const jour = `${String(naissance.annee).padStart(4, "0")}-${deux(naissance.mois)}-`
    + deux(carriere.jourDeNaissance);
  let age = null;
  for (const ligne of version.parametres.table ?? []) {
    if (jour >= ligne.depuis) {
      age = ligne.age;
    }
  }
  return age;
}

/** La dernière ligne d'une table datée (`depuis`, AAAA-MM-JJ) qui vaut au jour dit. */
export function ligneDatee(table, jour) {
  let retenue = null;
  for (const ligne of table ?? []) {
    if (jour >= ligne.depuis) {
      retenue = ligne;
    }
  }
  return retenue;
}

/** Les années pleines d'activité à la CAFAT, avant ce mois ou jusqu'au départ. */
export const anneesDeCafat = (moteur, carriere, avant = carriere.dateLiquidation) => Math.floor(
  1e-9 + carriere.dureeDeServiceAvant(coordonner.statutsRoutesVers(moteur, ["cafat_nouvelle_caledonie"]),
    avant, carriere.anneeLiquidation));

/**
 * L'âge de liquidation que la CAFAT ouvre à l'inapte au travail : cinquante ans
 * (délibérations n° 74 du 22 mai 1985, article 3, et n° 458 du 8 janvier 2009,
 * article 5) ; avant juin 1985, l'âge « diminué d'un an par tranche de deux années
 * d'activité sans pouvoir descendre au-dessous de 50 ans » (n° 300, article 4).
 */
function ageDeLInapte(moteur, carriere, { age, annees_d_activite_par_an }, ageDuTexte) {
  return annees_d_activite_par_an === undefined ? age : Math.max(
    age, ageDuTexte - Math.floor(anneesDeCafat(moteur, carriere) / annees_d_activite_par_an));
}

/**
 * L'anticipation que la fiche datée de la période porte
 * (`regles_de_l_anticipation`), à la date d'effet de la pension ; `null` sans
 * elle. La CAFAT avant 2009 : 60 ans, dès 55 ans avec un abattement par
 * trimestre, sans lui avec 25 ans (1976), puis 30 ans (1985) d'activité
 * donnant lieu à points (délibération n° 300 du 17 juin 1961, article 3,
 * et ses rédactions). Depuis 2009 (délibération n° 458, articles 1er à 4) : l'âge
 * de liquidation de la date d'effet (`ageDeLiquidation`) ; la pension s'ouvre
 * plus tôt du nombre maximum de trimestres d'anticipation (`ageOuverture`) —
 * vingt pour qui avait 35 ans au 1er janvier 2009, jusqu'au 30 juin 2013, de
 * douze à dix-huit avec 39 ans depuis 2023 ; et `sansAbattement(trimestres,
 * age)`, vrai quand la durée d'assurance l'annule — la durée de la fiche, celle
 * de la table transitoire selon la durée à une date, celle que la table de
 * 2023 exige à un âge, ou le droit gardé de qui avait une durée et un âge au
 * 1er janvier 2023 (article 3, 3°), qui ouvre aussi la pension dès cette
 * date (lecture du dépôt : l'article 3, 3°, ne parle que de l'abattement). La
 * durée se lit en mois, trois par trimestre de la carrière, toute la
 * carrière : la délibération compte celle du régime (articles 7 et 8). Le
 * taux par trimestre est `decote_par_trimestre` de la période, que la fiche
 * répète (`abattement_par_trimestre`). L'âge de liquidation de l'inapte au
 * travail est abaissé, « sans qu'aucun abattement ne soit opéré sur la
 * pension » (`ageDeLInapte`).
 */
export function anticipationDeLaFiche(moteur, periode, carriere) {
  const nom = periode.regles_de_l_anticipation ?? null;
  const jour = nom === null ? null : dateDEffet(carriere);
  const regle = jour === null ? null : moteur.fichesDatees.regle(nom, jour);
  if (regle === null || !regle.age_de_liquidation) {
    return null;
  }
  const ageDuTexte = ligneDatee(regle.age_de_liquidation, jour).age;
  const moisAvant = (date) => 3 * carriere.trimestresCumules(carriere.lignes.filter(
    (ligne) => ligne.annee < Number(date.slice(0, 4))));
  const moisAuDepart = 3 * carriere.trimestresCumules(carriere.lignes.filter(
    (ligne) => ligne.annee <= carriere.anneeLiquidation));
  const ageDeLiquidation = regle.inapte !== undefined && invalidite.reconnuInapte(carriere)
    ? ageDeLInapte(moteur, carriere, regle.inapte, ageDuTexte) : ageDuTexte;
  let trimestres = ligneDatee(regle.trimestres_d_anticipation, jour)?.trimestres ?? 0;
  const avecLaDuree = regle.trimestres_d_anticipation_avec_la_duree ?? null;
  if (avecLaDuree !== null && moisAuDepart + 1e-9 >= avecLaDuree.des_mois) {
    trimestres = Math.max(trimestres, ligneDatee(avecLaDuree.table, jour)?.trimestres ?? 0);
  }
  const derogatoire = regle.anticipation_derogatoire ?? null;
  if (derogatoire !== null && jour < derogatoire.avant
      && moisAvant(derogatoire.duree_au) + 1e-9 >= derogatoire.des_mois) {
    trimestres = Math.max(trimestres, derogatoire.trimestres);
  }
  let ageOuverture = Math.min(ageDeLiquidation, ageDuTexte - trimestres / 4.0);
  const garde = regle.droit_garde ?? null;
  const ageAuGarde = garde === null ? null
    : carriere.ageAu(new DateMois(Number(garde.au.slice(0, 4)), Number(garde.au.slice(5, 7))));
  const droitGarde = garde !== null && ageAuGarde + 1e-9 >= garde.age
    && moisAvant(garde.au) + 1e-9 >= garde.des_mois;
  if (droitGarde) {
    ageOuverture = Math.min(ageOuverture, ageAuGarde);
  }
  const transitoire = regle.duree_sans_abattement_selon_la_duree_au ?? null;
  // Une durée datée dans la version, ou une seule : la délibération n° 264/CP
  // du 17 mars 1998 porte les 30 ans à 31 le 1er juillet 1998.
  const duree = regle.duree_sans_abattement_mois ?? null;
  let requisMois = Array.isArray(duree) ? ligneDatee(duree, jour)?.mois ?? null : duree;
  if (transitoire !== null) {
    const auJour = moisAvant(transitoire.date);
    for (const ligne of transitoire.table) {
      if (auJour + 1e-9 >= ligne.des_mois) {
        requisMois = requisMois === null ? ligne.mois : Math.min(requisMois, ligne.mois);
      }
    }
  }
  const parAge = ligneDatee(regle.sans_abattement_transitoire, jour);
  const sansAbattement = (trimestresAssurance, age) => droitGarde
    || (requisMois !== null && 3 * trimestresAssurance + 1e-9 >= requisMois)
    || (parAge !== null && age + 1e-9 >= parAge.age
      && 3 * trimestresAssurance + 1e-9 >= parAge.mois);
  return { ageDeLiquidation, ageOuverture, sansAbattement };
}

/** Les fiches des deux tranches de la CPS de Polynésie, que `regles_de_l_anticipation` nomme. */
const FICHES_DE_LA_CPS = new Set([
  "cps_polynesie_pension_des_salaries", "cps_polynesie_pension_de_tranche_b"]);

/** La tranche A de Polynésie, dont l'ouverture commande celle de la tranche B. */
const TRANCHE_A_DE_POLYNESIE = "cps_polynesie";

/**
 * Ce que la fiche d'une tranche de la CPS de Polynésie dit de plus que l'âge, la
 * durée et le taux de son fichier de régime, dans la version de la date d'effet et à
 * la marche de son année ; null aux autres régimes.
 *
 * - `a_tout_age_avec_la_duree`, jusqu'en juin 2019 : « l'assuré peut décider de faire
 *   valoir ses droits à la retraite avant l'âge de 60 ans s'il a cotisé au présent
 *   régime pendant 35 années pleines » (délibération n° 87-11 AT, article 5 ;
 *   n° 95-180 AT, article 2) ; et `abattement_sur_l_age_seul` : sans elles, l'abattement
 *   compte les trimestres manquant pour soixante ans, jamais ceux de la durée.
 * - `abattement_age_par_trimestre`, depuis juillet 2019 : la part de l'âge s'ajoute à
 *   celle de la durée (`liquider.abattementDeLAgeDeLaCps`).
 * - `bonification_annuelle` : les années au-delà de la durée
 *   (`liquider.bonificationDeLaCps`).
 * - `avec_la_pension_de` : la tranche B n'entre pas en jouissance avant la pension de
 *   base (n° 95-180 AT, articles 2 et 8), et compte sa propre durée
 *   (`moisDeLaTrancheB`) ; `totalisation_depuis`, `duree_suffisante_tous_regimes_de_base` :
 *   celle de la tranche A (`moisDeLaTrancheA`).
 */
export function reglesDeLaCps(moteur, periode, carriere) {
  const nom = periode.regles_de_l_anticipation ?? null;
  const jour = FICHES_DE_LA_CPS.has(nom) ? dateDEffet(carriere) : null;
  const regle = jour === null ? null : moteur.fichesDatees.regle(nom, jour);
  if (regle === null) {
    return null;
  }
  const marches = regle.marches_par_annee_d_entree_en_jouissance ?? {};
  const atteinte = Object.keys(marches).filter((annee) => annee <= jour.slice(0, 4)).sort().pop();
  return { ...regle, ...(marches[atteinte] ?? {}) };
}

/** Les statuts que le régime des salariés de Polynésie assure. */
const statutsDeLaCps = (moteur) => coordonner.statutsRoutesVers(moteur, [TRANCHE_A_DE_POLYNESIE]);

/** Les statuts d'un régime de base, hors de ces `familles`. */
const statutsDeBase = (moteur, familles) => moteur.affiliations.codesDuDroit.filter(
  (statut) => [...coordonner.regimesDuStatutRoute(moteur, statut)].some((code) => {
    const regime = moteur.catalogue.contient(code) ? moteur.catalogue.obtenir(code) : null;
    return ETAGES_DE_BASE.has(regime?.etage) && !familles.includes(regime.famille);
  }));

/**
 * Les mois d'assurance de ces lignes, année par année : les « trente-cinq années pleines » de
 * la CPS sont 420 mois, où qu'ils commencent, et non 140 trimestres civils. Ceux des `autres`
 * lignes, d'un régime qui compte des trimestres, y entrent à trois mois chacun.
 */
function moisDAssurance(carriere, siennes, autres = []) {
  const parAnnee = new Map();
  const ajouter = (annee, mois) => parAnnee.set(annee,
    Math.min(carriere.dernierMoisRetenu(annee), (parAnnee.get(annee) ?? 0) + mois));
  for (const ligne of siennes) {
    const valides = carriere.trimestresRetenus(ligne);
    const mois = carriere.moisRetenus(ligne);
    if (ligne.cotise || valides > 0) {
      // Le relevé qui valide moins que les mois de sa ligne l'emporte.
      ajouter(ligne.annee, trimestresCivils(mois) > valides ? 3 * valides : mois);
    }
  }
  for (const [annee, trimestres] of carriere.trimestresParAnnee(autres)) {
    ajouter(annee, 3 * trimestres);
  }
  return parAnnee;
}

const total = (parAnnee) => [...parAnnee.values()].reduce((somme, mois) => somme + mois, 0);

/** L'âge du premier jour du mois qui suit ces `requis` mois d'assurance ; `null` sans eux. */
function ageApres(carriere, parAnnee, requis) {
  let reste = requis;
  for (const annee of [...parAnnee.keys()].sort((a, b) => a - b)) {
    const mois = parAnnee.get(annee);
    if (mois + 1e-9 >= reste) {
      return carriere.ageAu(new DateMois(annee, 1).plusMois(Math.ceil(reste - 1e-9)));
    }
    reste -= mois;
  }
  return null;
}

/**
 * Les mois que chaque condition de la tranche A compte, année par année : les siens
 * (`propres`), que la pension paie, depuis la création du régime, en 1968 ; `ouverture`, avec
 * les périodes des régimes de base que le décret n° 94-1146 coordonne avec elle depuis 1995 —
 * ceux des fonctionnaires n'en sont pas —, qui ouvrent le droit, les cinq années (`minimale`)
 * comme le départ anticipé, et portent la bonification ; et la durée `suffisante`, que lit le
 * taux : depuis juillet 2019, celle de tous les régimes de base (arrêté n° 993 CM, article 1er).
 */
function moisDeLaTrancheA(moteur, carriere, regle) {
  const deLaCps = statutsDeLaCps(moteur);
  const lignes = carriere.lignes.filter((ligne) => ligne.annee <= carriere.anneeLiquidation);
  const { creation } = moteur.catalogue.obtenir(TRANCHE_A_DE_POLYNESIE);
  const siennes = lignes.filter((ligne) => ligne.annee >= creation
    && deLaCps.includes(ligne.affiliation));
  const avec = (familles) => {
    const statuts = statutsDeBase(moteur, familles);
    return moisDAssurance(carriere, siennes, lignes.filter((ligne) => (
      !deLaCps.includes(ligne.affiliation) && statuts.includes(ligne.affiliation))));
  };
  const propres = moisDAssurance(carriere, siennes);
  const ouverture = dateDEffet(carriere) < regle.totalisation_depuis ? propres
    : avec(regle.totalisation_sans_les_familles);
  return { propres, ouverture, minimale: ouverture,
    suffisante: regle.duree_suffisante_tous_regimes_de_base ? avec([]) : ouverture };
}

/**
 * Ceux de la tranche B : les années dont le salaire passe le plafond de la tranche A, cotisées
 * depuis 1996, validées sans cotisation d'avril 1968 à 1995 (délibération n° 95-180 AT, articles 5
 * et 7), et elles seules — « les conditions du départ distinctement dans chacun des régimes » —,
 * sauf les cinq du droit, « d'activité salariée dans une ou plusieurs entreprises du territoire »
 * jusqu'en juin 2019 (article 2). La première année lit le plafond de la suivante, le même chaque
 * mois : le sien n'en compte que neuf.
 */
function moisDeLaTrancheB(moteur, carriere, regle) {
  const premiere = regle.annees_validees_depuis;
  const deLaCps = statutsDeLaCps(moteur);
  const lignes = carriere.lignes.filter((ligne) => ligne.annee <= carriere.anneeLiquidation
    && deLaCps.includes(ligne.affiliation));
  const propres = moisDAssurance(carriere, lignes.filter((ligne) => ligne.annee >= premiere
    && ligne.revenu > ligne.fraction_annee * moteur.macro.plafondDeCotisations(
      Math.max(ligne.annee, premiere + 1), false, true)));
  return { propres, ouverture: propres, suffisante: propres,
    minimale: regle.duree_minimale_en_activite_salariee ? moisDAssurance(carriere, lignes)
      : propres };
}

const moisDeLaCps = (moteur, carriere, regle) => (regle.avec_la_pension_de === undefined
  ? moisDeLaTrancheA : moisDeLaTrancheB)(moteur, carriere, regle);

/**
 * LES DURÉES qu'une tranche de la CPS de Polynésie oppose, en trimestres et leurs tiers : la
 * sienne, `propres`, celle de l'ouverture et de la bonification, `ouverture`, celle du droit à
 * pension, `minimale`, et celle du taux, `suffisante` (`moisDeLaTrancheA`, `moisDeLaTrancheB`),
 * sous sa `regle` ; `null` aux autres régimes, et avant 1987.
 */
export function dureesDeLaCps(moteur, periode, carriere) {
  const regle = reglesDeLaCps(moteur, periode, carriere);
  if (regle === null) {
    return null;
  }
  const mois = moisDeLaCps(moteur, carriere, regle);
  return { regle, ...Object.fromEntries(
    Object.entries(mois).map(([duree, parAnnee]) => [duree, total(parAnnee) / 3])) };
}

/**
 * La pension que l'assuré eût obtenue à son décès garde-t-elle son abattement ? À la CPS de
 * Polynésie depuis juillet 2019, avant l'âge légal : « En cas de décès de l'assuré après l'âge
 * « légal », la pension de réversion est liquidée sans abattement » (LP 10-1 des deux
 * délibérations). Partout ailleurs, non.
 */
export const abattueAuDeces = (moteur, periode, carriere) => carriere.au_deces
  && reglesDeLaCps(moteur, periode, carriere)?.abattement_au_deces_avant_l_age_legal === true
  && carriere.age_liquidation + 1e-9 < periode.age_ouverture;

/**
 * L'âge où une tranche de la CPS s'ouvre : l'âge légal, ou le premier de ceux que sa durée
 * avance. Jusqu'en juin 2019, à tout âge avec les trente-cinq années, dès cinquante ans, puis
 * davantage, avec quinze ou vingt (délibération n° 87-11 AT, article 5) ; depuis, dès
 * cinquante-sept ans avec la durée suffisante (LP 4-4) ou vingt-cinq à trente-trois années
 * (LP 4-5). La tranche B, jamais avant la pension de base : avec elle à qui a cotisé cinq ans
 * (n° 95-180 AT, article 2) ; depuis juillet 2019, avec la durée suffisante du régime de base
 * (LP 2-4) ou vingt-cinq à trente-trois années de tranche B (LP 2-5).
 */
function ouvertureDeLaCps(moteur, periode, carriere, regle) {
  const mois = moisDeLaCps(moteur, carriere, regle);
  const base = regle.avec_la_pension_de === undefined ? null
    : moteur.catalogue.obtenir(regle.avec_la_pension_de).aLaDate(dateDEffet(carriere));
  const suffisante = base === null || regle.a_tout_age_avec_la_duree ? mois.suffisante
    : moisDeLaCps(moteur, carriere, reglesDeLaCps(moteur, base, carriere)).suffisante;
  const services = ageApres(carriere, mois.ouverture, 12 * periode.services_ouverture_annees);
  const complete = ageApres(carriere, suffisante, 3 * periode.duree_requise_trimestres);
  const avance = Math.min(
    services === null ? Infinity
      : Math.max(base === null ? periode.age_ouverture_services : regle.age_anticipe ?? 0, services),
    complete === null ? Infinity : Math.max(regle.age_anticipe ?? 0, complete));
  return Math.max(base === null ? 0 : ageOuverture(moteur, base, carriere),
    Math.min(periode.age_ouverture, avance));
}

/** Les départs de la CCI de Paris avant l'âge du titre (articles 3 des titres A et 2 du titre B). */
export const FICHE_DES_DEPARTS_CCI_PARIS = "cci_paris_departs_anticipes";
/** Le droit à pension de la CCI de Paris : la durée du titre A, le titre B à soixante ans. */
export const FICHE_DU_DROIT_CCI_PARIS = "cci_paris_droit_a_pension";

/** Voir `compter.valeurParAnnee`. */
export const valeurParAnnee = compter.valeurParAnnee;

/**
 * Les voies que le règlement de la CCI de Paris ouvre avant l'âge de son titre,
 * à la date d'effet de la pension, et l'abattement de chacune ; `null` hors de
 * lui (`regles_de_l_anticipation` : `cci_paris_departs_anticipes`).
 *
 * Titre A, article 3 (fiche `cci_paris_departs_anticipes`) : depuis le
 * 1er juillet 1998, dès cinquante-sept ans, sans abattement avec l'ancienneté
 * de la génération à la chambre (trente à trente-trois ans), ou avec 150
 * trimestres tous régimes, dont vingt à vingt-cinq ans à la chambre, et
 * l'abattement de l'âge du départ (10 % à 57 ans, 6,5 % à 58, 3 % à 59) ; la
 * mère de trois enfants, quel que soit son âge, avec la durée du titre A de
 * l'année de son départ, sans abattement ; depuis la modification de 1999,
 * aux mêmes conditions, la mère d'un enfant handicapé (l'enfant invalide à
 * 80 % de la saisie, `compter.mereDUnEnfantHandicapeCciParis`) ; l'inapte qui
 * a la durée du titre A, à taux plein dès cinquante-cinq ans ; l'invalide de
 * deuxième ou troisième catégorie, aussitôt, sans durée minimale (article 4,
 * `invaliditeDeLaChambre`). Titre B, article 2 (fiche
 * `cci_paris_droit_a_pension`) : l'agent qui n'a pas la durée du titre A de sa
 * génération part à soixante ans, jusqu'au 31 décembre 2002, avec quinze ans
 * d'ancienneté et 150 trimestres tous régimes ; et, pour une pension prenant
 * effet depuis le 1er novembre 1999, sans la durée du taux plein du régime
 * général, avec l'abattement des années qui lui manquent pour le titre A
 * (2 % sous un an, 4, 6, 8,5, 11 % de quatre à moins de cinq ans, puis
 * 0,25 point par année entière de plus : 11,25 % de cinq à moins de six ans,
 * 12 % de huit à moins de neuf), jusqu'à soixante-cinq ans, les années
 * manquantes comptées avec les bonifications de la mère ; avec le taux plein,
 * à soixante ans sans abattement. Ces deux lectures, et la bonification d'âge
 * qui avance les soixante ans du titre A pour qui quitte la chambre à cet âge
 * ou après, sont retenues et déclarées, le texte se taisant. Le titre A s'y
 * juge à la durée de la génération (article 1er A). Les départs anticipés et
 * celui des mères ne s'ouvrent qu'à qui quitte la chambre en partant. Les trimestres tous régimes sont ceux de
 * la carrière jusqu'à l'année du départ ; l'ancienneté, les années de services
 * au régime (`servicesDansLeRegime`).
 *
 * @returns {{ageOuverture: number, abattement: function(number): number}|null}
 */
export function departsDuReglementCciParis(moteur, periode, carriere) {
  if ((periode.regles_de_l_anticipation ?? null) !== FICHE_DES_DEPARTS_CCI_PARIS) {
    return null;
  }
  const effet = dateDEffet(carriere);
  if (effet === null) {
    return null;
  }
  const dates = { "liquidation.date_effet": effet };
  const departs = moteur.fichesDatees.versionAuxDates(FICHE_DES_DEPARTS_CCI_PARIS, dates)
    ?.parametres ?? {};
  const droit = moteur.fichesDatees.versionAuxDates(FICHE_DU_DROIT_CCI_PARIS, dates)
    ?.parametres ?? {};
  const generation = carriere.annee_naissance;
  const anneeDEffet = Number(effet.slice(0, 4));
  const { statuts, servies } = servicesDansLeRegime(moteur, periode, carriere);
  const tousRegimes = carriere.trimestresActuels;
  const atteint = (annees) => (annees !== null && servies + 1e-9 >= annees
    ? carriere.ageDeService(statuts, annees) : null);
  const voies = [];
  // Le titre A de la génération (article 1er A), à soixante ans : la ligne du
  // régime ne porte que la durée de qui a soixante ans l'année de la ligne.
  const dureeTitreA = valeurParAnnee(droit.duree_titre_a_par_generation, generation);
  // Les bonifications de la mère réduisent la durée du titre A d'un cinquième
  // au plus (titre A, article 6 ; `compter.titreDeLaCciParis`).
  const titre = compter.titreDeLaCciParis(moteur, periode, carriere, effet);
  const bonification = titre?.bonification ?? 0.0;
  // Les départs anticipés et celui des mères supposent de quitter la chambre
  // pour partir : l'affilié parti avant n'a qu'une pension « différée jusqu'à
  // ce qu'[il] atteigne l'âge de soixante ans » (titre A, article 2). La
  // dernière année de la carrière, celle du départ ou la précédente, est donc
  // une année à la chambre.
  const jusquAuDepart = carriere.lignes.filter((ligne) => ligne.annee <= carriere.anneeLiquidation);
  const derniere = jusquAuDepart.length === 0 ? null
    : Math.max(...jusquAuDepart.map((ligne) => ligne.annee));
  const enActivite = derniere !== null && derniere >= anneeDEffet - 1
    && jusquAuDepart.some((ligne) => ligne.annee === derniere
      && statuts.includes(ligne.affiliation));
  const ageTitreA = atteint(dureeTitreA === null ? null : dureeTitreA - bonification);
  // La bonification d'âge de la mère (titre A, article 6) avance les soixante
  // ans du titre A, pour qui quitte la chambre à cet âge ou après en partant :
  // lecture retenue, déclarée. Partie plus tôt, sa pension est différée.
  const avancee = droit.age_titre_a == null ? null
    : droit.age_titre_a - (titre?.bonificationDAge ?? 0.0);
  const ageDuTitre = droit.age_titre_a == null ? null
    : enActivite && (carriere.age_liquidation ?? 0) + 1e-9 >= avancee
      ? avancee : droit.age_titre_a;
  if (ageTitreA !== null && ageDuTitre !== null) {
    voies.push({ age: Math.max(ageDuTitre, ageTitreA), abattement: () => 0.0 });
  }
  const meres = enActivite ? departs.meres_de_trois_enfants ?? null : null;
  // Depuis la modification de 1999, la mère d'un enfant handicapé « aux
  // conditions » des mères de trois enfants.
  const handicape = compter.mereDUnEnfantHandicapeCciParis(moteur, carriere, effet);
  if (meres !== null && carriere.sexe === "F"
      && (carriere.nombre_enfants >= meres.enfants || handicape)) {
    const age = atteint(valeurParAnnee(meres.duree_par_annee_de_depart, anneeDEffet));
    if (age !== null) {
      voies.push({ age, abattement: () => 0.0 });
    }
  }
  const anticipe = enActivite ? departs.depart_avant_soixante_ans ?? null : null;
  if (anticipe !== null) {
    const sans = atteint(valeurParAnnee(anticipe.sans_abattement_anciennete_par_generation,
      generation));
    if (sans !== null) {
      voies.push({ age: Math.max(anticipe.age_minimum, sans), abattement: () => 0.0 });
    }
    const avec = anticipe.avec_abattement;
    const ageAvec = tousRegimes + 1e-9 >= avec.trimestres_tous_regimes
      ? atteint(valeurParAnnee(avec.anciennete_par_generation, generation)) : null;
    if (ageAvec !== null) {
      voies.push({
        age: Math.max(anticipe.age_minimum, ageAvec),
        abattement: (age) => Number(avec.abattement_par_age[Math.floor(age + 1e-9)] ?? 0.0),
      });
    }
  }
  // L'agent « physiquement inapte à l'emploi qu'il occupe et qui satisfait aux
  // conditions du titre A » part « à taux plein » dès cinquante-cinq ans
  // (article 3) : l'inaptitude de la saisie tient lieu de la constatation du
  // médecin-chef.
  const inaptitude = enActivite ? departs.inaptitude ?? null : null;
  if (inaptitude !== null && carriere.inaptitude && ageTitreA !== null) {
    voies.push({ age: Math.max(inaptitude.age_minimum, ageTitreA), abattement: () => 0.0 });
  }
  // L'invalide de deuxième ou troisième catégorie a une pension « à jouissance
  // immédiate » sans « minimum d'années de service » (article 4) : celle de la
  // saisie, commencée à la chambre, tient lieu de celle du régime maladie de
  // la chambre.
  const invalide = invaliditeDeLaChambre(carriere, statuts,
    departs.invalidite_categories_2_et_3 ?? null);
  if (invalide !== null) {
    voies.push({ age: invalide, abattement: () => 0.0 });
  }
  if (dureeTitreA !== null && servies + bonification + 1e-9 < dureeTitreA) {
    const titreB = droit.titre_b_a_60_ans ?? null;
    if (titreB !== null && effet <= titreB.jusqu_au
        && servies + 1e-9 >= titreB.anciennete_minimale_annees
        && tousRegimes + 1e-9 >= titreB.trimestres_tous_regimes) {
      voies.push({ age: droit.age_titre_a, abattement: () => 0.0 });
    }
    const sansTauxPlein = droit.titre_b_a_60_ans_sans_taux_plein ?? null;
    const general = sansTauxPlein === null ? null
      : moteur.catalogue.obtenir("regime_general").aLaDate(effet);
    const tauxPlein = general !== null
      && tousRegimes + 1e-9 >= dureeRequise(moteur, general, carriere)[0];
    // Qui a le taux plein du régime général, le texte n'en dit rien : lecture
    // retenue, déclarée, à soixante ans sans abattement.
    if (tauxPlein && sansTauxPlein.avec_le_taux_plein_sans_abattement === true) {
      voies.push({ age: droit.age_titre_a, abattement: () => 0.0 });
    }
    if (general !== null && !tauxPlein) {
      // Les années qui manquent au titre A se comptent avec les bonifications
      // de la mère, bornées au cinquième : lecture retenue, déclarée.
      const manquantes = Math.floor(dureeTitreA - servies - bonification + 1e-9);
      const bareme = sansTauxPlein.abattement_par_annee_manquante;
      const taux = manquantes < bareme.length ? bareme[manquantes]
        : bareme[bareme.length - 1]
          + sansTauxPlein.au_dela_par_annee * (manquantes - bareme.length + 1);
      voies.push({
        age: droit.age_titre_a,
        abattement: (age) => (age + 1e-9 >= droit.age_titre_b ? 0.0 : taux),
      });
    }
  }
  if (voies.length === 0) {
    return null;
  }
  const titreA = dureeTitreA !== null && servies + bonification + 1e-9 >= dureeTitreA;
  return {
    ageOuverture: Math.min(...voies.map((voie) => voie.age)),
    // La voie la plus douce parmi celles que l'âge ouvre ; aucune au titre A
    // depuis soixante ans.
    abattement: (age) => {
      if (titreA && age + 1e-9 >= droit.age_titre_a) {
        return 0.0;
      }
      const ouvertes = voies.filter((voie) => voie.age <= age + 1e-9);
      return ouvertes.length === 0 ? 0.0
        : Math.min(...ouvertes.map((voie) => voie.abattement(age)));
    },
  };
}

/**
 * L'âge où commence la pension d'invalidité de deuxième ou troisième catégorie
 * que la saisie déclare, quand elle commence à la chambre (l'emploi tenu
 * alors, le premier de ses affiliations, est l'un des `statuts` du régime) et
 * que la version (`invalidite_categories_2_et_3`) ouvre la pension immédiate ;
 * `null` sinon.
 * La catégorie est celle que la saisie dit : la présomption
 * `categorie_de_la_pension_d_invalidite` juge le travail à l'âge de la
 * substitution, que la pension immédiate devance.
 */
function invaliditeDeLaChambre(carriere, statuts, parametres) {
  const pension = carriere.pensionDInvalidite;
  if (parametres === null || !parametres.pension_immediate || pension === null
      || !statuts.includes(pension.affiliations[0])) {
    return null;
  }
  return pension.categorie === 2 || pension.categorie === 3
    ? carriere.ageAu(pension.debut) : null;
}

/**
 * `ageOuverture`, sans l'invalidité ni l'inaptitude. L'agent public que sa
 * limite d'âge atteint avant l'âge de ses services l'ouvre à cette limite.
 */
function ageOuvertureDeDroitCommun(moteur, periode, carriere) {
  const militaire = droitMilitaire(moteur, periode, carriere);
  if (militaire !== null) {
    return militaire.ageOuverture;
  }
  return Math.min(ageOuvertureDesServices(moteur, periode, carriere),
    ageDeLaLimite(moteur, periode, carriere) ?? Infinity);
}

/** La fiche de la pension à la limite d'âge, lue à la date d'effet. */
export const FICHE_DE_LA_PENSION_A_LA_LIMITE = "pension_a_la_limite_d_age";

/**
 * L'âge où la limite d'âge de son emploi ouvre à l'agent public sa pension de
 * ce régime du code des pensions (`limite_age.ouvertureALaLimite`) ; null
 * ailleurs. Cette limite tient au classement de l'emploi : retiré des fiches,
 * comme le fait le coût des avantages (`avantages.NEUTRALISATIONS`), l'agent
 * n'a plus que l'âge légal.
 */
function ageDeLaLimite(moteur, periode, carriere) {
  return REGIMES_CODE_DES_PENSIONS.has(periode.regime)
    && periode.avantages_non_contributifs.includes("categorie_active")
    ? limiteAge.ouvertureALaLimite(moteur, carriere, periode.regime) : null;
}

/**
 * L'ouverture du droit que donnent ses services et ses enfants à l'agent des IEG, de la SNCF ou de la
 * RATP ; `null` ailleurs. `aInterrompu`, s'il a interrompu son activité pour chacun ; à défaut, ce que
 * le calcul en présume.
 */
const ouvertureDuRegimeSpecial = (moteur, periode, carriere, aInterrompu) => (
  ieg.ouvertureDuDroit(moteur, periode, carriere, aInterrompu)
    ?? sncfRatp.ouvertureDuDroit(moteur, periode, carriere, aInterrompu));

/**
 * Le père que ses enfants laisseraient partir plus tôt de ce régime s'il a « interrompu ou réduit » son
 * activité pour chacun, ce que le calcul ne présume que de la mère (fiches `depart_anticipe_parents_ieg`,
 * `depart_anticipe_parents_sncf` et `depart_anticipe_parents_ratp`).
 */
export function pereDUnRegimeSpecial(moteur, periode, carriere) {
  if (carriere.sexe === "F") {
    return false;
  }
  const sien = ouvertureDuRegimeSpecial(moteur, periode, carriere);
  return sien !== null
    && ouvertureDuRegimeSpecial(moteur, periode, carriere, true).age < sien.age - 1e-9;
}

/** L'âge d'ouverture que donnent la génération, la catégorie et les services. */
function ageOuvertureDesServices(moteur, periode, carriere) {
  const derogation = derogationActive(moteur, periode, carriere);
  const code1948 = ageDuCodeDe1948(moteur, periode, carriere, derogation);
  if (code1948 !== null) {
    return code1948;
  }
  const meres1964 = ageDesMeresDe1964(moteur, periode, carriere, derogation);
  if (meres1964 !== null) {
    return meres1964;
  }
  if (derogation !== null) {
    return derogation.ageOuverture;
  }
  const banque = ageDesEmploisClassesDeLaBanque(moteur, periode, carriere);
  if (banque !== null) {
    return banque;
  }
  const special = ouvertureDuRegimeSpecial(moteur, periode, carriere);
  if (special !== null) {
    return special.age;
  }
  const anticipation = anticipationDeLaFiche(moteur, periode, carriere);
  if (anticipation !== null) {
    return anticipation.ageOuverture;
  }
  const commun = ageOuvertureCommun(moteur, periode, carriere);
  const speciale = ouverturePensionSpeciale(moteur, periode, carriere);
  if (speciale !== null) {
    return speciale;
  }
  const navigants = ouvertureDesNavigants(moteur, periode, carriere);
  if (navigants !== null) {
    return navigants;
  }
  const parServices = ouvertureParServices(moteur, periode, carriere);
  const age = parServices !== null && parServices < commun ? parServices : commun;
  const cps = reglesDeLaCps(moteur, periode, carriere);
  if (cps !== null) {
    return ouvertureDeLaCps(moteur, periode, carriere, cps);
  }
  // La CCI de Paris, avant l'âge de son titre.
  const reglement = departsDuReglementCciParis(moteur, periode, carriere);
  return reglement !== null && reglement.ageOuverture < age ? reglement.ageOuverture : age;
}

/**
 * L'âge du code de 1948 (loi n° 48-1450), ou null quand la version du décompte
 * à la date d'effet ne réduit aucun service (`services_reduits`) : la pension
 * d'ancienneté demande trente ans de services, vingt-cinq à l'agent de la
 * catégorie B, que la dérogation de l'âge nomme, à soixante ans, cinquante-cinq
 * en B (art. 6, I) ; la femme fonctionnaire y compte une année par enfant, que
 * les bonifications ne portent pas au-delà d'un cinquième de la durée (art. 8,
 * III), et son âge en est réduit d'autant (art. 7, 3°). Sans la durée, la
 * pension proportionnelle, à l'âge du régime (art. 6, III, 3°). Les services
 * sont ceux de tout régime des pensions civiles, collectivités comprises
 * (art. 8, I, 5°) : `servicesDuDroitDe1948`.
 */
function ageDuCodeDe1948(moteur, periode, carriere, derogation) {
  const version = moteur.fichesDatees.version(
    compter.FICHE_DU_DECOMPTE, dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  const parametres = version === null ? null : version.parametres;
  const reduits = parametres === null || !parametres.existe
    || !(parametres.regimes ?? []).includes(periode.regime)
    ? null : (parametres.services_reduits ?? null);
  if (reduits === null) {
    return null;
  }
  const requises = derogation !== null
    ? reduits.anciennete_active_annees : reduits.anciennete_sedentaire_annees;
  const parEnfant = carriere.sexe === "F"
    ? carriere.naissancesDesEnfants.length * reduits.par_enfant_des_femmes_annees : 0;
  const [reductionN, reductionD] = reduits.reduction_par_les_bonifications;
  const servies = servicesDuDroitDe1948(moteur, carriere);
  if (servies + Math.min(parEnfant, requises * reductionN / reductionD) + 1e-9 < requises) {
    return periode.age_ouverture;
  }
  return (derogation !== null ? derogation.ageOuverture : periode.age_ouverture) - parEnfant;
}

/**
 * L'âge du régime transitoire du code de 1964, ou null hors de lui : « jusqu'à
 * la date d'expiration de la troisième année à compter de la date de la
 * promulgation », l'âge de l'entrée en jouissance d'une pension civile « est
 * réduit pour les femmes fonctionnaires d'un an pour chacun des enfants
 * qu'elles ont eus » (loi n° 64-1339, art. 7) ; la version du décompte à la
 * date d'effet le dit (`age_reduit_des_meres`).
 */
function ageDesMeresDe1964(moteur, periode, carriere, derogation) {
  if (carriere.sexe !== "F" || carriere.naissancesDesEnfants.length === 0) {
    return null;
  }
  const version = moteur.fichesDatees.version(
    compter.FICHE_DU_DECOMPTE, dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  const reduit = version === null ? null : (version.parametres.age_reduit_des_meres ?? null);
  if (reduit === null || !reduit.regimes.includes(periode.regime)) {
    return null;
  }
  const age = derogation !== null ? derogation.ageOuverture : periode.age_ouverture;
  const reduitA = age - carriere.naissancesDesEnfants.length * reduit.par_enfant_annees;
  // La réduction ne vaut que jusqu'à l'expiration de la troisième année :
  // l'âge réduit doit être atteint avant.
  const [annee, mois] = reduit.atteint_avant.split("-").map(Number);
  const atteint = carriere.dateNaissance.plusMois(Math.round(reduitA * 12));
  return atteint.annee * 12 + atteint.mois < annee * 12 + mois ? reduitA : null;
}

/**
 * Les années de services qui ouvrent le droit au code de 1948 : celles de
 * l'État, armée comprise, et des collectivités, même celles que la pension de l'État
 * ne liquide pas (loi n° 48-1450, art. 8, I, 1° et 5°, et 11, I) ; l'article 8 ne nomme
 * pas les ouvriers de l'État.
 */
const REGIMES_DES_SERVICES_DE_1948 = [
  "fonction_publique_etat", PENSION_MILITAIRE, "cnracl", "pensions_civiles_1853"];

/** Les années de services de {@link REGIMES_DES_SERVICES_DE_1948}. */
export function servicesDuDroitDe1948(moteur, carriere) {
  const statuts = coordonner.statutsRoutesVers(moteur, REGIMES_DES_SERVICES_DE_1948);
  return carriere.dureeDeService(statuts, borneCarriere(carriere));
}

/** Les statuts que le régime route, et les années servies dans ceux-ci. */
export function servicesDansLeRegime(moteur, periode, carriere) {
  const statuts = coordonner.statutsRoutesVers(moteur, [periode.regime]);
  return { statuts, servies: carriere.dureeDeService(statuts, borneCarriere(carriere)) };
}

/**
 * L'âge de la pension SPÉCIALE des marins, ou null si l'assuré a les quinze
 * ans de services qui ouvrent une autre pension. Elle entre en jouissance
 * avec la pension de base d'un autre régime, jamais avant cinquante-cinq ans,
 * et à défaut à soixante ans (L. 5552-12 du code des transports, R. 5 du code
 * des pensions de retraite des marins). Le modèle liquidant tout à la même
 * date, elle suit le plus précoce des AUTRES régimes de base traversés.
 */
export function ouverturePensionSpeciale(moteur, periode, carriere) {
  const seuil = periode.pension_speciale_services_annees;
  const isole = periode.pension_speciale_age_sans_autre_pension;
  if (seuil == null || isole == null) {
    return null;
  }
  const { servies } = servicesDansLeRegime(moteur, periode, carriere);
  if (servies + 1e-9 >= seuil) {
    return null;
  }
  const { annuites, autres } = periodesParcourues(moteur, carriere);
  const bases = [...annuites, ...periodesOpposantUneDuree(autres)]
    .filter(([code]) => code !== periode.regime)
    .map(([, p]) => p);
  if (bases.length === 0) {
    return isole;
  }
  return Math.max(periode.age_ouverture,
    Math.min(...bases.map((p) => ageOuverture(moteur, p, carriere))));
}

/** L'ouverture du droit de la caisse des navigants, et ses deux tranches. */
export const FICHE_DE_L_OUVERTURE_DES_NAVIGANTS = "crpn_ouverture_du_droit";

/** L'âge où ces tranches de service font tant d'années. */
const ageALaDuree = (carriere, tranches, annees) => (
  carriere.ageAu(moisDeLaDuree(tranches, annees).plusMois(1)));

/**
 * L'âge où s'ouvre la pension des navigants depuis 2012 (fiche
 * `crpn_ouverture_du_droit`, version `vingt_annuites_de_2012`), ou null hors
 * d'elle. R. 426-11, I du code de l'aviation civile, puis R. 6527-21 du code
 * des transports : à la date d'effet, cinquante ans et vingt annuités de
 * services valables, celles de l'année d'effet de 2012 à 2019 (décret
 * n° 2011-1500, article 26, I : seize en 2012, dix-neuf et demie en 2019) ;
 * sans condition de durée à soixante ans (R. 426-12, puis R. 6527-23). Les
 * annuités sont celles de la carrière au départ demandé, le congé de maternité et
 * les mois sans vol qu'un tiers cotise compris (`servicesValables`) : qui les a s'ouvre
 * au plus tard de cinquante ans et de l'âge où il les atteint ; qui ne les a
 * pas, à soixante ans. Avant 2012, la fiche n'écrit pas d'annuités
 * d'ouverture : l'âge du régime.
 */
export function ouvertureDesNavigants(moteur, periode, carriere) {
  if (!REGIMES_DES_NAVIGANTS.includes(periode.regime)) {
    return null;
  }
  const effet = dateDEffet(carriere);
  const regle = effet === null ? null
    : moteur.fichesDatees.regle(FICHE_DE_L_OUVERTURE_DES_NAVIGANTS, effet);
  if (regle !== null && regle.annuites_anticipation != null
      && regle.annees_de_services != null) {
    return ouvertureDesNavigantsDe1984(moteur, periode, carriere, regle);
  }
  if (regle === null || regle.annuites_ouverture == null) {
    return null;
  }
  const annee = carriere.dateLiquidation.annee;
  const ligne = (regle.par_annee_d_effet?.annuites_ouverture ?? [])
    .find(([debut, fin]) => debut <= annee && annee < fin);
  const requises = Number(ligne === undefined ? regle.annuites_ouverture : ligne[2]);
  const services = servicesValables(moteur, carriere);
  const atteint = dureeServie(services) + 1e-9 >= requises
    ? ageALaDuree(carriere, services, requises) : null;
  return atteint === null ? Number(regle.age_sans_condition_de_duree)
    : Math.max(Number(regle.age_ouverture), atteint);
}

/**
 * L'âge où s'ouvre la pension des navigants de 1984 à 1995 (version
 * `cinquante_ans_de_1984`). R. 426-15-1, rédaction du 1er juillet 1984 :
 * cinquante ans, et « immédiatement lorsque la cessation d'activité est
 * postérieure à l'âge de quarante-cinq ans accomplis, pour l'affilié qui
 * compte vingt-cinq annuités », la pension étant alors minorée (R. 426-18 :
 * `minorationDesNavigants`). R. 426-15-2 : sans quinze ans de services,
 * soixante ans, sauf à l'affilié « en activité de navigant », ici celui dont
 * les services durent jusqu'au départ, et au chômeur indemnisé d'un contrat de
 * navigant, à cinquante ans s'il a été affilié pour la première fois quinze ans
 * au moins avant. La cessation est la fin des derniers services dans la caisse.
 * L'incapacité que l'employeur paie compte parmi les services, le service
 * militaire parmi les seules annuités (`servicesValables`).
 */
function ouvertureDesNavigantsDe1984(moteur, periode, carriere, regle) {
  const { statuts, servies } = servicesDansLeRegime(moteur, periode, carriere);
  const cinquante = Number(regle.age_ouverture);
  if (servies <= 0) {
    return Number(regle.age_sans_condition_de_services);
  }
  const cessation = carriere.ageDeService(statuts, servies);
  const enActivite = (cessation !== null
    && cessation + 1 / 12 + 1e-6 >= carriere.age_liquidation) || chomeurAuDepart(moteur, carriere);
  const services = servicesValables(moteur, carriere);
  const annuites = servicesValables(moteur, carriere, { armee: true });
  const premiere = carriere.dateDeService(statuts, 1 / 12);
  const affiliation = premiere === null ? null : carriere.ageAu(premiere);
  const quinze = Number(regle.annees_de_services);
  const soixante = Number(regle.age_sans_condition_de_services);
  let age = soixante;
  if (dureeServie(services) + 1e-9 >= quinze) {
    age = Math.max(cinquante, ageALaDuree(carriere, services, quinze));
  } else if (enActivite && affiliation !== null) {
    age = Math.max(cinquante, affiliation + quinze);
  }
  // Les exceptions avancent l'âge de soixante ans, sans jamais le reculer.
  age = Math.min(age, soixante);
  const anticipation = Number(regle.annuites_anticipation);
  const quaranteCinq = Number(regle.age_anticipation);
  if (dureeServie(annuites) + 1e-9 >= anticipation && cessation !== null
      && cessation + 1e-9 >= quaranteCinq) {
    age = Math.min(age, Math.max(quaranteCinq, ageALaDuree(carriere, annuites, anticipation)));
  }
  return age;
}

/**
 * L'âge que la durée de services dans le régime ouvre, ou null.
 *
 * Les marins acquièrent la pension d'ancienneté « lorsque se trouve remplie
 * la double condition de cinquante ans d'âge et de vingt-cinq années de
 * services » (R. 2 de leur code) ; les cinquante-cinq ans que le même article
 * fixe ensuite ne bornent que l'entrée en jouissance de celui qui continue à
 * naviguer (L. 5552-5 du code des transports). L'âge est le plus tardif de
 * l'âge écrit et de celui où la durée est atteinte.
 */
export function ouvertureParServices(moteur, periode, carriere) {
  if (periode.age_ouverture_services == null
      || periode.services_ouverture_annees == null) {
    return null;
  }
  const { statuts, servies } = servicesDansLeRegime(moteur, periode, carriere);
  const requis = periode.services_ouverture_annees;
  if (servies + 1e-9 < requis) {
    return null;
  }
  const atteint = carriere.ageDeService(statuts, requis);
  if (atteint === null) {
    return null;
  }
  return Math.max(periode.age_ouverture_services, atteint);
}

/**
 * Âge au-delà duquel les trimestres cotisés ouvrent la surcote : l'âge légal
 * de droit commun, sauf le régime dont le décret écrit sa table
 * (`age_surcote_table` : l'Opéra, de soixante à soixante-deux ans, et non
 * les quarante ans du ballet), la SNCF et la RATP, qui ont leur calendrier, les
 * IEG, qui gardent celui d'avant 2025 au droit déjà ouvert (`ieg.ageDeLaSurcote`), et
 * l'emploi classé de la fonction publique. Pour lui, le D du XXIV de
 * l'article 10 de la loi du 14 avril 2023 (et le II, D, de l'article 13 du
 * décret n° 2023-435) donne l'âge anticipé majoré de cinq années aux actifs
 * nés à compter du 1er septembre 1966, l'âge minoré majoré de dix aux
 * super-actifs nés à compter du 1er septembre 1971, et soixante-deux ans
 * avant — et non l'âge légal de leur génération.
 */
export function ageSurcote(moteur, periode, carriere) {
  return Math.min(ageSurcoteDeLaPeriode(moteur, periode, carriere),
    ageSurcoteDuDroitOuvertAvant(moteur, periode, carriere));
}

/**
 * L'âge de la surcote que son règlement garde à l'assuré « remplissant les conditions de
 * liquidation de la pension avant » un jour (RATP, décret n° 2008-637, article 51-1, IX ; Banque de
 * France, article 69, VI) ; `Infinity` aux autres. Les IEG ont leur propre lecture
 * (`ieg.ageDeLaSurcote`).
 */
function ageSurcoteDuDroitOuvertAvant(moteur, periode, carriere) {
  const garde = periode.age_surcote_droit_ouvert_avant ?? null;
  if (garde === null) {
    return Infinity;
  }
  const ouvert = sncfRatp.ouvertureDuDroit(moteur, periode, carriere)?.mois.rang
    ?? moisOuvertureDesDroits(moteur, periode, carriere);
  return ouvert < premierMoisDepuis(garde.jour).rang ? garde.age : Infinity;
}

function ageSurcoteDeLaPeriode(moteur, periode, carriere) {
  if (periode.age_surcote_table) {
    const propre = moteur.agesSurcoteRegimes.age(periode.age_surcote_table, carriere.generation);
    if (propre !== null) {
      return propre[0];
    }
  }
  if (periode.age_surcote_regimes_speciaux) {
    const propre = ieg.ageDeLaSurcote(moteur, periode, carriere)
      ?? moteur.agesSurcoteRegimesSpeciaux.age(carriere.generation)?.[0] ?? null;
    if (propre !== null) {
      return propre;
    }
  }
  const commun = periode.surcote_bareme === "regime_general"
    ? ageLegalALaDateDEffet(moteur, periode, carriere)
    : ageOuvertureCommun(moteur, periode, carriere);
  if (moteur.catalogue.obtenir(periode.regime).famille !== "fonction_publique") {
    return commun;
  }
  const derogation = derogationActive(moteur, periode, carriere);
  if (derogation === null) {
    return commun;
  }
  const marche = SURCOTE_EMPLOIS_CLASSES[derogation.classement];
  if (marche === undefined) {
    return commun;
  }
  const [premiereGeneration, majoration] = marche;
  if (carriere.generation + 1e-9 >= premiereGeneration) {
    return derogation.ageOuverture + majoration;
  }
  return Math.min(commun, AGE_SURCOTE_AVANT_2023);
}

/**
 * L'âge légal que la surcote du régime général lit : celui de la version de
 * `age_legal_par_generation` en vigueur à la date d'effet de la pension, la
 * génération y choisissant sa ligne — D. 351-1-4 renvoie à « l'âge prévu au
 * premier alinéa de l'article L. 351-1 » (note de décision 0009 : « Les
 * renvois de la surcote à l'âge légal et à la durée requise suivent la date
 * d'effet »). Sans date d'effet, ou quand la période ne lit pas l'âge par
 * génération, l'âge de la personne ({@link ageOuvertureCommun}).
 */
export function ageLegalALaDateDEffet(moteur, periode, carriere) {
  const effet = dateDEffet(carriere);
  if (effet === null || !periode.age_ouverture_par_generation || periode.age_table) {
    return ageOuvertureCommun(moteur, periode, carriere);
  }
  const lu = moteur.agesOuverture.aLEffet(effet).age(carriere.generation);
  return lu === null ? ageOuvertureCommun(moteur, periode, carriere) : lu[0];
}

export function ageOuvertureCommun(moteur, periode, carriere) {
  if (periode.age_table) {
    const propres = moteur.agesRegimes.ages(periode.age_table, carriere.generation);
    // Un âge vide renvoie au droit commun, que les tables communes portent.
    if (propres !== null && propres[0] !== null) {
      return propres[0];
    }
  }
  if (periode.age_ouverture_par_generation) {
    // L'âge légal de l'assuré, lu dans les versions de sa fiche.
    const parGeneration = ageLegalDeLAssure(moteur, carriere);
    if (parGeneration !== null) {
      return parGeneration[0];
    }
  }
  return periode.age_ouverture;
}

/**
 * Les régimes que cette carrière traverse, séparés en deux paquets.
 *
 * Le premier est celui des régimes en ANNUITÉS, qui commandent le taux plein
 * et l'ouverture du droit ; le second recueille les autres. C'est la même
 * énumération que celle de `calculer`, mais tirée de la seule carrière : elle
 * répond donc AVANT que la pension ne soit calculée, ce qu'il faut pour dater
 * un départ. `regimes`, un ensemble de codes, ne garde que les siens.
 *
 * @returns {{annuites: Array, autres: Array}}
 */
export function periodesParcourues(moteur, carriere, regimes = null) {
  const anneeLiquidation = carriere.anneeLiquidation;
  const codes = new Set();
  for (const ligne of carriere.lignes) {
    if (ligne.annee > anneeLiquidation) {
      continue;
    }
    for (const code of coordonner.regimesDe(moteur, 
      ligne, ligne.annee, moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
      ligne.cotise ? ligne.revenu : ligne.revenu_reference,
      moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
    )) {
      codes.add(code);
    }
  }
  const annuites = [];
  const autres = [];
  for (const code of [...codes].sort()) {
    if (!moteur.catalogue.contient(code) || (regimes !== null && !regimes.has(code))) {
      continue;
    }
    const regime = moteur.catalogue.obtenir(code);
    const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
    if (periode === null) {
      continue;
    }
    (periode.type_calcul === "annuites" ? annuites : autres).push([code, periode]);
  }
  return { annuites, autres };
}

/**
 * Les périodes qui commandent le départ de la carrière, ou celui des seuls
 * `regimes` : `retenues`, dont on lit les âges — les régimes en ANNUITÉS, ou,
 * quand il n'y en a aucun, les autres, moins les complémentaires qui ont leurs
 * âges (`sansAgesPropres`) —, et `opposent`, dont on lit la durée requise ;
 * `autres`, ceux qui ne sont pas en annuités.
 */
function periodesDuDepart(moteur, carriere, regimes = null) {
  const { annuites, autres } = periodesParcourues(moteur, carriere, regimes);
  if (annuites.length > 0) {
    return { retenues: annuites, opposent: annuites, autres };
  }
  const retenues = sansAgesPropres(moteur, autres);
  return { retenues, opposent: periodesOpposantUneDuree(retenues), autres };
}

/**
 * L'âge auquel le droit OUVRE la liquidation de cette carrière.
 *
 * C'est la même question que celle posée dans `calculer` — le plus précoce
 * des régimes de base parcourus, chacun lisant l'âge que sa génération lui
 * oppose —, mais posée AVANT la pension et sans la calculer. Elle a un usage
 * propre : dater le départ d'un cas type. Une grille qui fait partir toutes
 * les générations au même âge fait partir celle de 1940 à un âge que la loi
 * de 2023 lui opposera soixante ans plus tard.
 *
 * Ce sont les régimes en ANNUITÉS qui commandent. Quand la carrière n'en a
 * aucun — le libéral, dont le régime de base est en points —, les autres
 * répondent. `null` quand aucun régime connu n'est parcouru.
 *
 * Le plus précoce date ainsi toute la carrière d'un cas type. `regimes`,
 * l'ensemble des codes d'une unité (`departs.unitesDeLaCarriere`), demande
 * l'âge de ceux-là seuls, sur la durée de toute la carrière : chaque régime a
 * le sien, et l'estimation les donne « selon les régimes » (code de la
 * sécurité sociale, D. 161-2-1-7).
 */
export function ageOuvertureDroit(moteur, carriereSaisie, regimes = null) {
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const { retenues, opposent } = periodesDuDepart(moteur, carriere, regimes);
  if (retenues.length === 0) {
    return null;
  }
  let ouverture = Math.min(
    ...retenues.map(([, periode]) => ageOuverture(moteur, periode, carriere)),
  );
  // Les deux régimes de base en POINTS ouvrent la carrière longue :
  // L. 732-18-1 du code rural pour les non-salariés agricoles, le II de
  // L. 643-3 du code de la sécurité sociale pour les professions libérales,
  // par renvoi à L. 351-1-1. Les deux règles d'âge la lisent sur la même
  // liste, sans quoi elles se contrediraient. Le départ des assurés
  // handicapés devance aussi l'âge légal, quand il ouvre plus tôt.
  for (const anticipe of [ageCarriereLongue(moteur, carriere, opposent),
    ageHandicapPropose(moteur, carriere, opposent)]) {
    if (anticipe !== null && anticipe < ouverture) {
      ouverture = anticipe;
    }
  }
  return ouverture;
}

/**
 * L'âge que le départ anticipé pour carrière longue proposerait à cette
 * carrière, ou `null` s'il ne lui ouvre rien.
 *
 * `calculer` la connaissait déjà, mais comme une dérogation qu'on lui
 * demande à un âge donné, pas comme un âge qu'il propose : un salarié entré à
 * dix-huit ans et né en 1965 partait, en cas type, à l'âge légal quand le
 * droit lui ouvre soixante-deux ans au taux plein. La durée requise et les
 * trimestres cotisés sont ceux que `calculer` oppose au même départ.
 */
export function ageCarriereLongue(moteur, carriere, annuites) {
  if (annuites.length === 0) {
    return null;
  }
  const requis = dureeDeLaCarriereLongue(moteur, carriere, annuites);
  const anneeLiquidation = carriere.anneeLiquidation;
  let cotises = carriere.trimestresCumules(carriere.lignes.filter(
    (ligne) => ligneCotisee(moteur, carriere, ligne) && ligne.annee <= anneeLiquidation,
  ));
  const famille = etranger.familleDesRegimes(moteur, annuites.map(([code]) => code));
  const etrangers = etranger.trimestresEtrangers(moteur, carriere);
  const majoration = compter.majorationPourEnfants(moteur, 
    carriere, new Map(annuites.map(([code]) => [code, cotises])), anneeLiquidation,
  );
  cotises = moteur.carriereLongue.cotisesReputes(
    carriere, cotises + etrangers.trimestresCotises(famille),
    majoration !== null ? majoration.trimestres : 0,
  );
  return moteur.carriereLongue.agePropose(
    carriere, anneeLiquidation, cotises, requis, carriere.age_liquidation,
    etrangers.cotises[famille],
    moteur.carriereLongue.deLaFonctionPublique(annuites.map(([code]) => code)),
    dureeDAssurance(carriere, majoration, etrangers.trimestres(famille)),
    trimestresAgricoles(moteur, carriere),
  );
}

/**
 * L'âge que la carrière longue ouvre aux régimes de `periodes` sur la durée
 * cotisée à la date d'effet de la carrière, sous le texte de cette date, et sa
 * fiabilité ; `null` sans elle. Voir `_carriere_longue_acquise`.
 *
 * @returns {[number, number]|null}
 */
export function carriereLongueAcquise(moteur, carriere, periodes) {
  if (periodes.length === 0) {
    return null;
  }
  const requis = dureeDeLaCarriereLongue(moteur, carriere, periodes);
  const anneeLiquidation = carriere.anneeLiquidation;
  let cotises = carriere.trimestresCumules(carriere.lignes.filter(
    (ligne) => ligneCotisee(moteur, carriere, ligne) && ligne.annee <= anneeLiquidation));
  const famille = etranger.familleDesRegimes(moteur, periodes.map(([code]) => code));
  const etrangers = etranger.trimestresEtrangers(moteur, carriere);
  const majoration = compter.majorationPourEnfants(
    moteur, carriere, new Map(periodes.map(([code]) => [code, cotises])), anneeLiquidation);
  cotises = moteur.carriereLongue.cotisesReputes(
    carriere, cotises + etrangers.trimestresCotises(famille),
    majoration !== null ? majoration.trimestres : 0);
  return moteur.carriereLongue.ageDeDepart(
    carriere, anneeLiquidation, cotises, requis, etrangers.cotises[famille],
    moteur.carriereLongue.deLaFonctionPublique(periodes.map(([code]) => code)),
    dureeDAssurance(carriere, majoration, etrangers.trimestres(famille)),
    trimestresAgricoles(moteur, carriere));
}

/** La fiche de la clause de sauvegarde de la carrière longue de 2023. */
export const FICHE_DE_LA_SAUVEGARDE = "carriere_longue_sauvegarde_de_2023";

/**
 * L'âge que la clause de sauvegarde de 2023 garde à l'assuré dans les régimes
 * de `periodes`, et sa fiabilité ; `null` quand elle ne lui garde rien.
 *
 * Décret n° 2023-436, article 8 : les assurés nés du 1er septembre 1961 au
 * 31 décembre 1963 qui justifient, avant le 1er septembre 2023, de la durée
 * que demandaient les rédactions d'avant « peuvent demander à bénéficier, pour
 * une pension prenant effet à compter du 1er septembre 2023 », de l'âge de ces
 * rédactions. La version de la fiche qui vaut à la date d'effet dit les
 * générations, les régimes et le jour avant lequel la durée s'acquiert : la
 * carrière se lit au dernier mois d'avant ce jour, où tout est de la rédaction
 * d'avant — les portes, la durée requise, les périodes réputées cotisées, sans
 * l'AVPF (circulaire Cnav 2023-14, point 9.2) —, et où l'année en cours ne
 * compte que ses trimestres civils écoulés.
 *
 * @returns {[number, number]|null}
 */
export function sauvegardeDe2023(moteur, carriere, periodes) {
  const date = dateDEffet(carriere);
  const regle = date === null ? null : moteur.fichesDatees.regle(FICHE_DE_LA_SAUVEGARDE, date);
  if (!regle || !regle.existe) {
    return null;
  }
  const rang = carriere.annee_naissance * 12 + carriere.mois_naissance;
  const [anneeDu, moisDu] = regle.nes_du;
  const [anneeAu, moisAu] = regle.nes_au;
  if (rang < anneeDu * 12 + moisDu || rang > anneeAu * 12 + moisAu) {
    return null;
  }
  const [annee, mois] = regle.duree_acquise_avant;
  const avant = new DateMois(annee, mois).plusMois(-1);
  const gardees = [];
  for (const [code] of periodes) {
    const periode = regle.regimes.includes(code)
      ? periodeDeLiquidation(moteur.catalogue.obtenir(code), avant) : null;
    if (periode !== null) {
      gardees.push([code, periode]);
    }
  }
  return carriereLongueAcquise(moteur, carriere.liquideeAu(avant), gardees);
}

/** Les lignes de la carrière que ce régime reçoit. */
function lignesDuRegime(moteur, carriere, regime) {
  return carriere.lignes.filter((ligne) => coordonner.regimesDe(moteur, ligne, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee)).includes(regime));
}

/**
 * Les trimestres que le régime des non-salariés agricoles valide, année par
 * année : ceux des lignes qu'il reçoit. Quatre d'entre eux à la fin de l'année
 * de la borne valent début d'activité (D. 732-40 du code rural,
 * `CarriereLongue.entreePrecoce`). Voir `trimestres_agricoles` du Python.
 */
export function trimestresAgricoles(moteur, carriere) {
  return carriere.trimestresParAnnee(
    lignesDuRegime(moteur, carriere, coordonner.REGIME_DES_NON_SALARIES_AGRICOLES));
}

/**
 * Les mois de guerre et de captivité que le régime ajoute à l'âge et au temps
 * d'exercice de l'assuré (`temps_de_guerre_ajoute`) : l'avocat, de 1955 à 2003
 * (décret n° 55-413, article 29 ; R. 723-32). Depuis novembre 1976, à celui dont
 * le barreau est la première activité, commencée après la guerre.
 */
function moisDeGuerreAjoutes(periode, carriere) {
  const regle = periode.temps_de_guerre_ajoute ?? null;
  if (regle === null || carriere.moisDeGuerre === 0) {
    return 0;
  }
  const premiere = carriere.lignes.find(({ type_periode: nature }) => nature === "emploi");
  return regle.premiere_activite === null || (premiere?.affiliation === regle.premiere_activite
    && premiere.annee >= regle.commencee_depuis) ? carriere.moisDeGuerre : 0;
}

/**
 * Les mois d'exercice de l'assuré dans ce régime : ceux de ses lignes, la maladie, la
 * maternité et l'accident du travail compris, que la saisie ne dit pas interrompre
 * l'inscription (R. 723-30) ; ceux des périodes assimilées (`exercice_assimile`), le
 * service national depuis le 26 décembre 2001 (L. 161-19) ; ceux d'un statut antérieurs
 * au jour que la période nomme (`exercice_valide_avant`),
 * l'année du jour exclue — l'avocat compte à la CNBF l'exercice d'avant la loi du
 * 12 janvier 1948, « stage compris » (R. 723-30, R. 723-36, R. 723-39) — et ceux de son
 * temps de guerre ({@link moisDeGuerreAjoutes}). L'invalidité définitive n'y entre que
 * « pour parfaire la durée minimale d'exercice » (`invalidite_parfait_l_exercice`,
 * R. 723-55) : quand elle la fait atteindre, et jusqu'à elle.
 */
export function moisDExercice(moteur, periode, carriere) {
  const avant = Object.entries(periode.exercice_valide_avant ?? {});
  const siennes = new Set(lignesDuRegime(moteur, carriere, periode.regime));
  const moisDes = (retenue) => carriere.lignes
    .filter((ligne) => retenue(ligne.type_periode) && (siennes.has(ligne)
      || avant.some(([statut, jour]) => (
        ligne.affiliation === statut && ligne.annee < Number(String(jour).slice(0, 4))))))
    .reduce((mois, ligne) => mois + carriere.moisRetenus(ligne), 0);
  const exercice = moisDeGuerreAjoutes(periode, carriere) + moisDes((nature) => (
    nature === "emploi" || coordonner.CONGES_EN_ACTIVITE.has(nature)
      || (periode.exercice_assimile ?? []).includes(nature)));
  if (!periode.invalidite_parfait_l_exercice) {
    return exercice;
  }
  const minimum = 3 * trimestresDuForfait(periode.seuil_du_forfait, carriere);
  return exercice < minimum && exercice + moisDes((nature) => nature === "invalidite") >= minimum
    ? minimum : exercice;
}

/**
 * Les trimestres de l'exercice que la pension liquide quand elle le compte en années
 * (`exercice_a_l_annee`) : la fraction de tant de mois et plus « compte pour un an », une
 * moindre pour rien (R. 723-38).
 */
export function trimestresDesAnneesDExercice(moteur, periode, carriere) {
  return 4 * Math.floor((moisDExercice(moteur, periode, carriere) + MOIS_PAR_AN
    - periode.exercice_a_l_annee) / MOIS_PAR_AN);
}

/**
 * Les trimestres d'exercice que le régime forfaitaire demande à cet assuré
 * (`seuil_du_forfait`) : l'inapte a les siens quand le texte lui en donne
 * (`trimestres_de_l_inapte`), vingt ans quand les autres en doivent trente
 * (décret n° 55-413, article 30).
 */
export function trimestresDuForfait(seuil, carriere) {
  return carriere.inaptitude
    ? seuil.trimestres_de_l_inapte ?? seuil.trimestres : seuil.trimestres;
}

/**
 * L'exercice atteint-il le seuil sous lequel le régime ne sert plus son forfait ?
 * L'avocat inapte part « à partir de soixante ans et après vingt ans d'exercice
 * professionnel » (R. 723-35, 1°). Oui, pour tout régime sans ce seuil.
 */
function exerceAssezPourLeForfait(moteur, periode, carriere) {
  const seuil = periode.seuil_du_forfait;
  return !seuil || moisDExercice(moteur, periode, carriere) >= 3 * trimestresDuForfait(seuil, carriere);
}

/**
 * La durée d'assurance tous régimes qu'un départ que l'on date lit, sans
 * relevé : les trimestres de la carrière jusqu'à l'année de la liquidation,
 * ceux des enfants et les `etrangers` que la famille retient. La carrière
 * longue l'oppose jusqu'en octobre 2012. Voir `duree_d_assurance` du Python.
 */
export function dureeDAssurance(carriere, majoration, etrangers) {
  const anneeLiquidation = carriere.anneeLiquidation;
  return carriere.trimestresCumules(carriere.lignes.filter(
    (ligne) => ligne.annee <= anneeLiquidation))
    + (majoration !== null ? majoration.trimestres : 0) + etrangers;
}

/**
 * L'âge que le départ anticipé des assurés handicapés proposerait à cette
 * carrière, à qui continue de cotiser, ou `null`. Voir
 * `age_handicap_propose` du Python.
 */
export function ageHandicapPropose(moteur, carriere, periodes) {
  if (periodes.length === 0 || carriere.incapacitePermanente === null) {
    return null;
  }
  const requis = Math.max(
    ...periodes.map(([, periode]) => dureeRequise(moteur, periode, carriere)[0]),
  ) || 160;
  const codes = periodes.map(([code]) => code);
  const famille = etranger.familleDesRegimes(moteur, codes);
  const etrangers = etranger.trimestresEtrangers(moteur, carriere);
  return invalidite.ageProposeDuHandicap(moteur, carriere, requis, codes,
    [etrangers.cotises[famille], etrangers.pourLeTaux[famille]]);
}

/**
 * Parmi des périodes NON annuitaires, celles qui opposent une durée.
 *
 * L'Agirc-Arrco et l'Ircantec sont écartées : elles ont leurs propres
 * coefficients d'anticipation, et ne sont jamais seules sur une carrière.
 */
export function periodesOpposantUneDuree(periodes) {
  return periodes.filter(([, periode]) =>
    periode.abattement_points !== "agirc_arrco"
    && periode.abattement_points !== "ircantec");
}

/**
 * L'âge dès lequel la période sert sa pension sans le régime de base, ou
 * `null` : l'Ircantec, et les points de l'IPACTE et de l'IGRANTE qu'elle
 * liquide, « normalement » à l'âge du taux plein, mais « au plus tôt dix ans
 * avant » (arrêté du 30 décembre 1970, article 16, I : cinquante-cinq ans
 * jusqu'au 30 juin 2011, l'âge du 1° de L. 351-8 diminué de dix ans depuis),
 * `anticipation_maximale_annees` de la version de la date d'effet ; l'Agirc et
 * l'Arrco, puis le régime unifié, de même depuis le 1er juillet 2011, « au
 * plus tôt, 10 ans avant » l'âge du 1° de L. 351-8 (accord du 18 mars 2011,
 * article 3 ; accord du 17 novembre 2017, article 84, 2), pour les seuls
 * régimes que la version nomme (`regimes_anticipes`) : le RCI, qui emprunte
 * leur barème, n'ouvre ses points qu'à l'âge légal.
 */
export function ageAuPlusTotSansLaBase(moteur, periode, carriere) {
  const date = dateDEffet(carriere);
  if (date === null) {
    return null;
  }
  let bareme = null;
  if (periode.abattement_points === "ircantec") {
    bareme = moteur.fichesDatees.regle(FICHE_DES_COEFFICIENTS_IRCANTEC, date);
  } else if (periode.abattement_points === "agirc_arrco") {
    bareme = moteur.fichesDatees.regle(FICHE_DES_COEFFICIENTS_AGIRC_ARRCO, date);
    if (!(bareme?.regimes_anticipes ?? []).includes(periode.regime)) {
      return null;
    }
  }
  const annees = bareme?.anticipation_maximale_annees ?? null;
  return annees === null ? null : ageTauxPlein(moteur, periode, carriere) - annees;
}

/**
 * Les périodes en points, moins les complémentaires qui ont leurs âges : une
 * complémentaire qui a SES âges ne dit pas quand le droit s'ouvre ni quand il
 * est entier, c'est le régime de base qu'elle accompagne qui le dit, et
 * `calculer` l'écarte déjà. Si rien d'autre ne reste, on la garde. Voir le
 * modèle Python.
 */
export function sansAgesPropres(moteur, periodes) {
  const retenues = basesDAbord(moteur, periodes);
  const communes = retenues.filter(([, periode]) => !periode.age_table);
  return communes.length > 0 ? communes : retenues;
}

/** Le régime général et celui des salariés agricoles, dont l'Agirc-Arrco
 * suit la pension (accord du 17 novembre 2017, article 84, 3). */
export const REGIMES_DE_L_ARTICLE_84 = new Set(["msa_salaries", "regime_general"]);

/**
 * Les régimes de base que l'article 84, 3, ne nomme pas, et dont la durée du taux plein
 * n'est pas celle du régime général : les mines, la Nouvelle-Calédonie,
 * Saint-Pierre-et-Miquelon. L'Agirc-Arrco oppose à leurs assurés la durée du deuxième
 * alinéa de L. 351-1 (`liquider.dureeDuRegimeEnPoints`), et ferme, à qui n'a de pension
 * ni du régime général ni du régime agricole, la table des trimestres manquants.
 */
export const BASES_HORS_DE_L_ARTICLE_84 = new Set([
  "cafat_nouvelle_caledonie", "cps_saint_pierre_et_miquelon", "mines"]);

/**
 * Les motifs qui, servant la pension du régime général ou agricole au taux
 * plein avant l'âge légal, y servent sans coefficient la complémentaire de
 * l'Agirc-Arrco qui se demande à son âge, à cette date d'effet : la carrière
 * longue depuis 2004 (accord du 13 novembre 2003, article 1er), le handicap
 * avec elle depuis le 1er juillet 2011 (annexe E de 2011, article 2 bis ;
 * accord du 17 novembre 2017, article 84, 3), que la fiche date.
 */
export function tauxPleinAnticipeDuRegimeGeneral(moteur, date) {
  return new Set(moteur.fichesDatees.regle(FICHE_DES_COEFFICIENTS_AGIRC_ARRCO, date)
    ?.taux_plein_anticipe_du_regime_general ?? []);
}

/** Les étages des régimes qui servent la pension de base. */
const ETAGES_DE_BASE = new Set(["base", "integre"]);

/**
 * Parmi des périodes en points, celles des régimes de base, s'il en reste :
 * une complémentaire ne dit pas quand le droit de la base s'ouvre, même sans
 * table d'âges. Voir `bases_d_abord` (ouvrir.py).
 */
export function basesDAbord(moteur, periodes) {
  const bases = periodes.filter(
    ([code]) => ETAGES_DE_BASE.has(moteur.catalogue.obtenir(code).etage));
  return bases.length > 0 ? bases : periodes;
}

/**
 * La durée que la carrière, ou ses seuls `regimes`, oppose au taux plein, en
 * trimestres : la plus longue des leurs ; zéro quand aucun n'en oppose.
 */
export function dureeOpposee(moteur, carriereSaisie, regimes = null) {
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  return plusLongueDuree(moteur, carriere,
    periodesDuDepart(moteur, carriere, regimes).opposent);
}

/** La plus longue des durées que ces périodes requièrent, zéro sans période. */
function plusLongueDuree(moteur, carriere, periodes) {
  return Math.max(0, ...periodes.map(
    ([, periode]) => dureeRequise(moteur, periode, carriere)[0]));
}

/**
 * Les trimestres que la décote de ces régimes lit à la date de la carrière,
 * tels que la liquidation les compte (`compter.js`, `decote` de
 * `liquider.js`) : tous régimes, avec ceux des enfants, les bonifications, les
 * périodes hors de France que leur famille retient, ce que leurs emplois
 * classés y ajoutent, et leurs services au jour, la fraction négligée : un
 * trimestre entamé manque encore (L. 14, I, du code des pensions). Les
 * trimestres bruts de la carrière, lus ici jusqu'au 24 décembre 2026,
 * dataient le taux plein du fonctionnaire un trimestre après lui, celui du
 * militaire devenu libéral jusqu'à trois ans et demi.
 */
export function trimestresDuTauxPlein(moteur, carriereSaisie, codes,
  durees = dureesDuDepart(moteur, carriereSaisie)) {
  return Math.floor(durees.pourLeTaux(etranger.familleDesRegimes(moteur, codes))
    + durees.majorationsDesEmplois(codes)
    + (durees.dureeAuJour(codes) ? durees.ecartAuJourDe(codes) : 0.0) + 1e-9);
}

/** Les durées de cette carrière à sa date, telles que l'étape « compter » les écrit. */
const dureesDuDepart = (moteur, carriereSaisie) => compter.compter(moteur,
  coordonner.coordonner(moteur, indemnisationBornee(moteur, carriereSaisie)));

/**
 * Le premier âge que des règles datées, `{du, au, regle}`, donnent à l'assuré,
 * `age(regle)` sous chacune : celle du jour de la carrière, puis les suivantes, qui ne
 * valent qu'à partir de leur premier jour. L'infini quand aucune n'en donne avant que
 * la suivante la remplace.
 */
function premierAge(carriere, jour, regles, age) {
  const ageLe = (date) => carriere.ageAu(premierMoisDepuis(date));
  return Math.min(...regles.filter(({ au }) => au === null || au > jour)
    .map(({ du, au, regle }) => {
      const donne = du === null || du <= jour ? age(regle) : Math.max(ageLe(du), age(regle));
      return au === null || donne < ageLe(au) - 1e-9 ? donne : Infinity;
    }));
}

/** Le premier âge que donnent les lignes de liquidation d'un régime (`premierAge`). */
function premierAgeDesRegles(moteur, code, carriere, age) {
  const regime = moteur.catalogue.obtenir(code);
  const jour = jourDeLiquidation(regime, carriere.dateLiquidation);
  return premierAge(carriere, jour, regime.liquidation.map(({ du, au }) => (
    { du, au, regle: regime.aLaDate(du > jour ? du : jour) })), age);
}

/**
 * L'âge depuis lequel la durée requise suffit à la pension entière de ce régime :
 * zéro, sauf sous les règles qui ne lisent que l'âge (`decote_annulee_par_la_duree`
 * faux), où il faut attendre celle qui lit la durée. Au régime général, chez les
 * salariés agricoles et les indépendants, le 1er avril 1983 (fiche
 * `decote_avant_1983`) ; chez les libéraux, le 1er janvier 2004 (fiche
 * `cnavpl_allocation_avant_2004`).
 *
 * Les droits d'avant 1973 de l'artisan et du commerçant s'ouvrent à leur date, et la
 * pension de ce régime n'est entière qu'avec eux : à soixante-cinq ans jusqu'au 30 juin
 * 1984, à soixante depuis (fiche `points_avant_1973_independants`).
 */
function ageOuLaDureeSuffit(moteur, carriere, [code, periode], autres) {
  const lue = periode.decote_annulee_par_la_duree ? 0.0
    : premierAgeDesRegles(moteur, code, carriere,
      (regle) => (regle.decote_annulee_par_la_duree ? 0.0 : Infinity));
  const avant = DROITS_D_AVANT_1973.get(code);
  return autres.some(([autre]) => autre === avant)
    ? Math.max(lue, premierAgeDesRegles(moteur, avant, carriere,
      (regle) => ageOuverture(moteur, regle, carriere)))
    : lue;
}

/**
 * L'âge où la durée d'assurance de la salariée lui donne, avant avril 1983, le taux de
 * soixante-cinq ans (`liquider.tauxPleinDesFemmes`) ; l'infini à tout autre.
 */
function ageDuTauxPleinDesFemmes(moteur, carriere, [code, periode], durees) {
  if (carriere.sexe !== "F" || periode.decote_annulee_par_la_duree) {
    return Infinity;
  }
  return premierAgeDesRegles(moteur, code, carriere, (regle) => (
    regle.age_taux_plein_femmes == null ? Infinity
      : Math.max(regle.age_taux_plein_femmes, carriere.age_liquidation
        + (regle.duree_taux_plein_femmes_trimestres
          - durees.cumulPlafonne("assurance", regle.duree_taux_plein_femmes_regimes)) / 4.0)));
}

/**
 * L'âge où l'agent non titulaire a le taux plein avant les autres salariés, entre juillet
 * 1982 et avril 1983 (fiche `taux_plein_agents_non_titulaires_de_1982`) ; l'infini à tout
 * autre.
 */
function ageDuTauxPleinDesAgents(moteur, carriere, opposent, durees) {
  if (!categories.agentALaLiquidation(carriere)) {
    return Infinity;
  }
  const versions = moteur.fichesDatees.fiches()[categories.FICHE_DES_AGENTS_DE_1982]?.versions ?? [];
  return premierAge(carriere, dateDEffet(carriere), versions.map(({ bornes, parametres }) => {
    const [du, au] = bornes["liquidation.date_effet"];
    return { du, au, regle: parametres };
  }), (regle) => (
    regle.existe && opposent.some(([code]) => regle.regimes.includes(code))
      ? Math.max(Number(regle.age),
        carriere.age_liquidation + (Number(regle.trimestres) - durees.trimestres) / 4.0)
      : Infinity));
}

/**
 * L'âge auquel la pension de cette carrière est ENTIÈRE, sans décote : la durée
 * requise atteinte, depuis qu'elle y suffit (`ageOuLaDureeSuffit`), ou l'âge où la
 * décote s'annule, au plus tôt à l'ouverture. De plusieurs régimes en annuités, le
 * premier entier commande (convention) : la pension des autres peut alors être encore
 * réduite. C'est l'âge des cas types ; celui de l'estimation se lit sur la pension même
 * (`agesDeLEstimation`, pilote.js).
 */
export function ageTauxPleinDroit(moteur, carriereSaisie) {
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const { retenues, opposent, autres } = periodesDuDepart(moteur, carriere);
  if (retenues.length === 0) {
    return null;
  }
  const ouverture = Math.min(
    ...retenues.map(([, periode]) => ageOuverture(moteur, periode, carriere)),
  );
  // Une carrière entière en points n'a aucune période en annuités, et la
  // règle rendait alors l'âge d'OUVERTURE — elle faisait donc liquider au
  // taux plein des carrières que `abattementPoints` servait minorées. Le
  // droit oppose bien la durée aux régimes en points : L. 643-3 du code de
  // la sécurité sociale pour les professions libérales, L. 732-24 II du code
  // rural pour les non-salariés agricoles. L'Agirc-Arrco et l'Ircantec sont
  // écartées : elles ont leurs propres coefficients d'anticipation, et ne
  // sont jamais seules sur une carrière.
  const annulation = Math.min(
    ...retenues.map(([, periode]) => ageTauxPlein(moteur, periode, carriere)),
  );
  const requis = plusLongueDuree(moteur, carriere, opposent);
  if (!requis) {
    return ouverture;
  }
  const durees = dureesDuDepart(moteur, carriereSaisie);
  const acquis = trimestresDuTauxPlein(moteur, carriereSaisie,
    opposent.map(([code]) => code), durees);
  const duree = Math.max(carriere.age_liquidation + (requis - acquis) / 4.0,
    Math.min(...opposent.map((oppose) => ageOuLaDureeSuffit(moteur, carriere, oppose, autres))));
  let tauxPlein = Math.min(annulation, Math.max(ouverture, duree),
    ...opposent.map((oppose) => ageDuTauxPleinDesFemmes(moteur, carriere, oppose, durees)),
    ageDuTauxPleinDesAgents(moteur, carriere, opposent, durees));
  // L'inapte a le taux plein dès son âge, quelle que soit sa durée
  // (L. 351-8, 2°).
  const inaptes = retenues
    .map(([code]) => invalidite.ageDInaptitude(moteur, code, carriere))
    .filter((age) => age !== null);
  if (inaptes.length > 0) {
    tauxPlein = Math.min(tauxPlein, Math.max(ouverture, Math.min(...inaptes)));
  }
  // Le départ anticipé pour carrière longue passe avant les trois termes :
  // il n'ouvre qu'à qui a sa durée COTISÉE, donc au taux plein ; celui des
  // assurés handicapés aussi (L. 351-8, 4° bis).
  for (const anticipe of [ageCarriereLongue(moteur, carriere, opposent),
    ageHandicapPropose(moteur, carriere, opposent)]) {
    if (anticipe !== null && anticipe < tauxPlein) {
      tauxPlein = anticipe;
    }
  }
  return tauxPlein;
}

/**
 * L'âge auquel cette carrière a le taux plein SANS CONDITION DE DURÉE : l'âge
 * d'annulation de la décote, le plus précoce des régimes retenus. Le troisième
 * terme de `ageTauxPleinDroit`, posé seul : l'âge du « taux plein
 * automatique », le dernier que « Mon estimation retraite » chiffre
 * (`agesDeLEstimation`, pilote.js). `regimes` : ceux-là seuls, comme
 * `ageOuvertureDroit`. Voir `age_annulation_droit` (ouvrir.py).
 */
export function ageAnnulationDroit(moteur, carriereSaisie, regimes = null) {
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const { retenues } = periodesDuDepart(moteur, carriere, regimes);
  if (retenues.length === 0) {
    return null;
  }
  return Math.min(...retenues.map(([, periode]) => ageTauxPlein(moteur, periode, carriere)));
}

/** Le chômage que l'Unédic ou l'État indemnise cette année-là. */
const indemnisee = (moteur) => (ligne) => !ligne.cotise
  && chomageComplementaires(moteur.macro.paquet).nature(ligne.type_periode, ligne.annee) !== null;

/**
 * Les périodes dont le revenu de remplacement lit les âges et la durée : celle du régime général,
 * que vise le code du travail (L. 161-17-2, L. 351-1 et L. 351-8 du code de la sécurité sociale),
 * pour qui a un autre régime aussi ; outre-mer, celles du régime du dernier emploi perdu, comme à
 * Mayotte (L. 5524-2). Avant 1945, le régime général n'en a pas : celles du départ.
 */
function periodesDeLIndemnisation(moteur, carriere, duDepart) {
  const perdu = carriere.lignes.filter(indemnisee(moteur)).at(-1);
  const siens = coordonner.regimesRoutes(moteur, perdu === undefined ? [] : [perdu.affiliation]);
  const outreMer = duDepart.retenues.filter(([code]) => OUTRE_MER.has(code) && siens.has(code));
  if (outreMer.length > 0) {
    return { retenues: outreMer, opposent: outreMer };
  }
  const periode = periodeDeLiquidation(
    moteur.catalogue.obtenir("regime_general"), carriere.dateLiquidation);
  const general = [["regime_general", periode]];
  return periode === null ? duDepart : { retenues: general, opposent: general };
}

/**
 * L'âge où le revenu de remplacement cesse sans condition de durée : au régime général, celui du 1°
 * de L. 351-8, « l'âge prévu à l'article L. 161-17-2 augmenté de cinq ans » de 2011 à 2023, sans les
 * soixante-cinq ans que des parents gardent pour leur pension (`ageTauxPlein`).
 */
function ageDuTauxPleinDuChomage(moteur, periode, carriere) {
  const commun = periode.regime === "regime_general"
    ? ageDuTauxPleinDeLaPension(moteur, carriere) : null;
  return commun === null ? ageTauxPlein(moteur, periode, carriere) : commun[0];
}

/**
 * Le premier mois sans revenu de remplacement du chômage : l'âge
 * d'annulation de la décote, de tout temps, ou, depuis le 1er avril 1983,
 * l'âge légal et la durée requise pour le taux plein (L. 5421-4 du code du
 * travail) ; `null` pour une carrière qu'aucun régime n'ouvre. La durée se lit
 * année par année, au trimestre civil qui la complète. Voir
 * `fin_indemnisation` (ouvrir.py).
 */
export function finIndemnisation(moteur, carriereSaisie) {
  const chomage = chomageComplementaires(moteur.macro.paquet);
  const carriere = coordonner.retablir(moteur, carriereSaisie);
  const duDepart = periodesDuDepart(moteur, carriere);
  if (duDepart.retenues.length === 0) {
    return null;
  }
  const { retenues, opposent } = periodesDeLIndemnisation(moteur, carriere, duDepart);
  const annulation = carriere.dateDeLAge(Math.min(
    ...retenues.map(([, periode]) => ageDuTauxPleinDuChomage(moteur, periode, carriere)),
  ));
  if (chomage.finIndemnisationDureeDepuis === null) {
    return annulation;
  }
  const depuis = new DateMois(...chomage.finIndemnisationDureeDepuis);
  const ouverture = carriere.dateDeLAge(Math.min(
    ...retenues.map(([, periode]) => ageOuvertureDeDroitCommun(moteur, periode, carriere)),
  ));
  const requis = plusLongueDuree(moteur, carriere, opposent);
  let atteinte = new DateMois(1, 1);
  if (requis) {
    const anneeLiquidation = carriere.anneeLiquidation;
    const parAnnee = carriere.trimestresParAnnee(
      carriere.lignes.filter((ligne) => ligne.annee <= anneeLiquidation),
    );
    let acquis = 0;
    for (const trimestres of parAnnee.values()) {
      acquis += trimestres;
    }
    const majoration = compter.majorationPourEnfants(moteur,
      carriere, new Map(duDepart.opposent.map(([code]) => [code, acquis])), anneeLiquidation,
    );
    const manque = requis - (majoration !== null ? majoration.trimestres : 0);
    atteinte = null;
    let cumul = 0;
    for (const annee of [...parAnnee.keys()].sort((a, b) => a - b)) {
      const trimestres = parAnnee.get(annee);
      if (cumul + trimestres >= manque) {
        atteinte = new DateMois(annee, 1).plusMois(3 * Math.max(0, manque - cumul));
        break;
      }
      cumul += trimestres;
    }
  }
  if (atteinte === null) {
    return annulation;
  }
  let duree = ouverture;
  for (const date of [atteinte, depuis]) {
    if (date.rang > duree.rang) duree = date;
  }
  return duree.rang < annulation.rang ? duree : annulation;
}

/**
 * La carrière dont le chômage cesse d'être indemnisé au taux plein : une
 * année de chômage qui commence après {@link finIndemnisation} devient une
 * année sans activité ; celle de la coupure s'arrête au mois qui la précède
 * quand elle couvre l'année entière, et reste entière sinon. Les années
 * qu'un relevé porte ne bougent pas. Rendue telle quelle quand aucune année
 * ne change. Voir `indemnisation_bornee` (ouvrir.py).
 */
export function indemnisationBornee(moteur, carriere) {
  const allouee = indemnisee(moteur);
  if (carriere.age_liquidation === null || !carriere.lignes.some(allouee)) {
    return carriere;
  }
  const coupure = finIndemnisation(moteur, carriere);
  if (coupure === null) {
    return carriere;
  }
  const declarees = carriere.anneesDeclarees;
  const bornee = (ligne) => allouee(ligne) && !declarees.has(ligne.annee)
    && new DateMois(ligne.annee, 1).rang >= coupure.rang;
  const coupee = (ligne) => allouee(ligne) && !declarees.has(ligne.annee)
    && ligne.annee === coupure.annee && coupure.mois > 1
    && Math.round(ligne.fraction_annee * MOIS_PAR_AN) === MOIS_PAR_AN;
  if (!carriere.lignes.some((ligne) => bornee(ligne) || coupee(ligne))) {
    return carriere;
  }
  const mois = coupure.mois - 1;
  return carriere.avecLignes(carriere.lignes.map((ligne) => {
    if (bornee(ligne)) {
      return new AnneeCarriere({
        ...ligne, type_periode: "sans_activite", trimestres_valides: 0,
        revenu_reference: 0.0, familles_cotisantes: [], familles_financees: [],
        reputes_cotises_nature: "",
      });
    }
    if (coupee(ligne)) {
      return new AnneeCarriere({
        ...ligne, fraction_annee: mois / MOIS_PAR_AN,
        revenu_reference: ligne.revenu_reference * mois / MOIS_PAR_AN,
        trimestres_valides: Math.min(ligne.trimestres_valides, trimestresCivils(mois)),
      });
    }
    return ligne;
  }));
}

/**
 * Âge d'annulation de la décote opposable à cet assuré.
 *
 * Pour un emploi classé, ce n'est pas soixante-sept ans mais la limite d'âge
 * du grade — soixante-deux ans en catégorie active, cinquante-sept en
 * super-active —, puis l'âge que l'article L. 14 bis attache au classement.
 *
 * Et qui a ouvert son droit avant une réforme peut garder l'âge d'avant, quand
 * la période le dit (`age_taux_plein_a_l_ouverture`) : l'âge se lit alors dans
 * la période en vigueur l'année où l'assuré réunit les conditions — aux IEG,
 * l'âge d'ouverture majoré de cinq ans, et non soixante-deux ans, à qui a
 * ouvert son droit avant le 1er janvier 2025, comme la CNIEG l'applique.
 *
 * Et le parent de trois enfants né du 1er juillet 1951 au 31 décembre 1955
 * qui en remplit les conditions a l'âge de soixante-cinq ans, là où vaut
 * L. 351-8 (`categories.ageDuParentDeTroisEnfants`).
 *
 * À la Banque de France, c'est l'âge du règlement, non celui de L. 351-8 :
 * « l'âge auquel s'annule le coefficient de minoration » (articles 32 et 70,
 * `ageAnnulationBanqueDeFrance`).
 *
 * L'agent public radié des cadres par limite d'âge a celui de cette limite,
 * même sans les services actifs qui abaissent l'autre, là où sa fiche le dit
 * (`titresDeLaDecote` ; L. 14 bis, 4°). Jusqu'en août 2023, et depuis pour les plus âgés,
 * c'est à la limite du grade détenu que la décote s'annule, atteinte ou non
 * (`limite_du_grade`).
 */
export function ageTauxPlein(moteur, periodeLiquidation, carriere) {
  return Math.min(...titresDeLaDecote(moteur, periodeLiquidation, carriere).map((titre) => {
    const annulation = ageAnnulationDeLaDecote(moteur, periodeLiquidation, carriere, titre);
    return titre.decote_annulee.includes(periodeLiquidation.regime)
      ? Math.min(annulation, ageDeLaLimite(moteur, periodeLiquidation, carriere) ?? Infinity)
      : annulation;
  }));
}

/**
 * Les titres auxquels la décote de cet agent se compte : la `derogation` de son emploi
 * classé, null à l'âge légal, et ce que la fiche de la pension à la limite d'âge en dit.
 * Qui a l'âge minoré a aussi l'âge anticipé, une fois atteint, ses services super-actifs
 * comptant comme services actifs. Né avant la génération que la fiche donne à cet âge
 * (`nes_avant`), l'agent garde la règle de la veille de la réforme de 2023.
 */
function titresDeLaDecote(moteur, periode, carriere) {
  const lire = (effet) => ({
    decote_annulee: [],
    ...moteur.fichesDatees.version(FICHE_DE_LA_PENSION_A_LA_LIMITE, effet)?.parametres,
  });
  const effet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const regles = lire(effet);
  if (regles.nes_avant === undefined) {
    return [{ ...regles, derogation: derogationActive(moteur, periode, carriere) }];
  }
  const { regle_du: veille, generations } = regles.nes_avant;
  const { age_minore: minores } = compter.reglesDesServicesClasses(moteur, effet);
  const [premiere = null, ...autres] = derogations(moteur, periode, carriere, effet);
  return [
    premiere, ...autres.filter(({ ageOuverture: age }) => age <= carriere.age_liquidation + 1e-9),
  ].map((derogation) => {
    const age = derogation === null ? "age_legal"
      : derogation.classement in minores ? "age_minore" : "age_anticipe";
    return carriere.generation < generations[age]
      ? { ...lire(veille), derogation: derogationDuJour(moteur, periode, carriere, veille) }
      : { ...regles, derogation };
  });
}

/** `ageTauxPlein`, sans la limite d'âge qui radie l'agent public avant lui. */
function ageAnnulationDeLaDecote(moteur, periodeLiquidation, carriere, titre) {
  let periode = periodeLiquidation;
  if (periode.age_taux_plein_a_l_ouverture) {
    const ouverture = DateMois.depuisRang(moisOuvertureDesDroits(moteur, periode, carriere));
    const enVigueur = moteur.catalogue.obtenir(periode.regime).aLaDate(premierJanvier(ouverture.annee));
    if (enVigueur !== null) {
      periode = enVigueur;
    }
  }
  const grade = titre.limite_du_grade && titre.decote_annulee.includes(periode.regime)
    && periode.avantages_non_contributifs.includes("categorie_active")
    ? limiteAge.gradeDetenu(moteur, carriere, periode.regime) : null;
  if (grade?.corps === "classe") {
    return grade.limite;
  }
  if (titre.derogation !== null && grade?.corps !== "quitte") {
    return titre.derogation.ageAnnulation;
  }
  if (periode.bareme_decote === BAREME_BANQUE_DE_FRANCE) {
    return ageAnnulationBanqueDeFrance(moteur, periode, carriere);
  }
  const special = ieg.ageDAnnulationDeLaDecote(moteur, periode, carriere)
    ?? sncfRatp.ageDAnnulationDeLaDecote(moteur, periode, carriere);
  if (special !== null) {
    return special;
  }
  if (periode.age_table) {
    const propres = moteur.agesRegimes.ages(periode.age_table, carriere.generation);
    if (propres !== null && propres[1] !== null) {
      return propres[1];
    }
  }
  if (periode.age_taux_plein_par_generation) {
    // Lu dans les versions de la fiche (note de décision 0009, étape 3) ; le
    // minimum avec le parent de trois enfants est une relation entre deux
    // fiches, que le contrat ne sait pas encore déclarer.
    const parGeneration = ageDuTauxPleinDeLaPension(moteur, carriere);
    if (parGeneration !== null) {
      const parent = categories.ageDuParentDeTroisEnfants(moteur, periode.regime, carriere);
      return parent === null ? parGeneration[0] : Math.min(parent, parGeneration[0]);
    }
  }
  return periode.age_taux_plein;
}

/** Le barème de la décote du règlement de la Banque de France. */
export const BAREME_BANQUE_DE_FRANCE = "banque_de_france";

/** La fiche de la décote propre à la Banque de France (article 70 de son règlement). */
export const FICHE_DECOTE_BANQUE_DE_FRANCE = "decote_banque_de_france";

/** La dernière ligne d'une table datée dont le `depuis` (AAAA-MM-JJ) ne dépasse pas ce jour. */
function ligneDepuis(table, jour) {
  let lue = null;
  for (const ligne of table ?? []) {
    if (jour >= ligne.depuis) {
      lue = ligne;
    }
  }
  return lue;
}

/** Les paramètres de `decote_banque_de_france` à la date d'effet de cette carrière. */
export function decoteDeLaBanque(moteur, carriere, anneeLiquidation = carriere.anneeLiquidation) {
  const effet = dateDEffet(carriere) ?? `${String(anneeLiquidation).padStart(4, "0")}-01-01`;
  const version = moteur.fichesDatees.versionAuxDates(
    FICHE_DECOTE_BANQUE_DE_FRANCE, { "liquidation.date_effet": effet });
  if (version === null) {
    throw new Error(`${FICHE_DECOTE_BANQUE_DE_FRANCE} : aucune version au ${effet}`);
  }
  return version.parametres;
}

/**
 * Le coefficient de minoration que le règlement de la Banque de France
 * oppose à cet agent, et l'âge où il s'annule (fiche
 * `decote_banque_de_france`) : la date d'effet choisit le tableau de
 * l'article 70. Celui de 2007 se lit à la période où l'agent « est
 * susceptible de liquider sa pension », et écrit l'âge en clair ; celui du
 * 9 mai 2012 se lit à la période de naissance, et retranche ses trimestres de
 * la limite d'âge du statut. L'agent dont l'emploi ouvre le droit cinq ans
 * plus tôt (`emploiDeLaBanque`) a la dernière colonne du premier, et vingt
 * trimestres de moins au second.
 *
 * @returns {[number|null, number|null]} coefficient et âge ; `[null, null]`
 *   quand le tableau écrit « Sans objet » : aucune minoration.
 */
export function minorationBanqueDeFrance(moteur, periode, carriere,
  anneeLiquidation = carriere.anneeLiquidation) {
  const effet = dateDEffet(carriere) ?? `${String(anneeLiquidation).padStart(4, "0")}-01-01`;
  const parametres = decoteDeLaBanque(moteur, carriere, anneeLiquidation);
  const deux = (n) => String(n).padStart(2, "0");
  const classe = carriere.emploiDeLaBanque === "active";
  if (parametres.lecture === "ouverture_du_droit") {
    const ouverture = DateMois.depuisRang(moisOuvertureDesDroits(moteur, periode, carriere));
    const ligne = ligneDepuis(parametres.table,
      `${String(ouverture.annee).padStart(4, "0")}-${deux(ouverture.mois)}-01`);
    if (ligne === null) {
      return [null, null];
    }
    // « Pour les agents dont les droits sont ouverts à l'âge de 55 ans », la
    // dernière colonne du tableau.
    return [ligne.coefficient, classe ? ligne.age_annulation_a_55_ans : ligne.age_annulation];
  }
  if (parametres.lecture === "naissance") {
    const naissance = carriere.dateNaissance;
    const ligne = ligneDepuis(parametres.table,
      `${String(naissance.annee).padStart(4, "0")}-${deux(naissance.mois)}-`
      + deux(carriere.jourDeNaissance));
    if (ligne === null) {
      return [null, null];
    }
    const renvoi = parametres.limite_d_age;
    const limite = limiteAge.limiteDuTableau(moteur, carriere, renvoi.fiche, renvoi.classe,
      effet < renvoi.lue_depuis ? renvoi.lue_depuis : effet);
    // « Pour les agents appartenant à une des catégories visées au quatrième
    // alinéa de l'article 26, l'âge visé au 2° est minoré de 20 trimestres »
    // (article 70), comme la limite d'âge de l'article 32.
    const deMoins = classe ? parametres.trimestres_de_moins_des_emplois_classes ?? 0 : 0;
    // « Pour les personnels de direction à partir du quatrième degré nés avant
    // le 1er janvier 1956 », le second tableau : leur limite, que
    // `limiteDuTableau` lit dans leur colonne, diminuée de leurs trimestres.
    const trimestres = (ligne.trimestres_avant_limite_de_la_direction ?? {})[
      carriere.emploiDeLaBanque] ?? ligne.trimestres_avant_limite;
    // Sans limite lue, celle que la période écrit (`age_taux_plein`), la
    // limite d'âge de droit commun du statut.
    return [ligne.coefficient,
      (limite ?? periode.age_taux_plein) - (trimestres + deMoins) / 4.0];
  }
  return [null, null];
}

/**
 * L'âge du taux plein de l'agent de la Banque de France : « l'âge auquel
 * s'annule le coefficient de minoration », la limite d'âge du grade
 * (article 32, 1°), que l'article 70 abaisse à titre transitoire
 * (`minorationBanqueDeFrance`). Aucune rédaction du règlement ne renvoie à
 * L. 351-8 du code de la sécurité sociale. Quand le tableau écrit « Sans
 * objet » — jusqu'au 31 décembre 2008, et aux agents nés jusqu'au second
 * semestre 1948 —, aucune minoration : la pension est entière dès l'âge
 * d'ouverture, comme aux régimes sans décote.
 */
export function ageAnnulationBanqueDeFrance(moteur, periode, carriere) {
  const [, age] = minorationBanqueDeFrance(moteur, periode, carriere);
  return age ?? ageOuverture(moteur, periode, carriere);
}

/**
 * Année où les conditions d'ouverture du droit sont réunies.
 *
 * C'est le millésime auquel se lisent les barèmes de décote en table. L'assuré
 * les réunit quand il atteint l'âge d'ouverture de son régime, au mois près ;
 * s'il liquide avant — carrière longue, catégorie active —, il les réunit au
 * plus tôt à la liquidation, et c'est cette année-là qui vaut. Le parent de
 * trois enfants les réunit l'année de ses conditions, quand elle précède son
 * âge d'ouverture ; hors de l'ancien calcul, c'est l'année de ses soixante ans,
 * ou de l'âge de sa catégorie active, même postérieure à sa liquidation. Le
 * parent d'un enfant invalide les réunit toujours l'année de ses conditions.
 */
export function anneeOuvertureDesDroits(moteur, periode, carriere, anneeLiquidation) {
  const parent = departParentTroisEnfants(moteur, periode, carriere);
  if (parent !== null) {
    if (!parent.ancienCalcul && parent.motif !== MOTIF_ENFANT_INVALIDE) {
      return parent.anneeDesParametres;
    }
    if (parent.ageOuverture < ageOuverture(moteur, periode, carriere, true, false)) {
      return Math.min(anneeLiquidation, parent.anneeDesParametres);
    }
  }
  // Le militaire les réunit le mois où ses services s'achèvent, celui qui
  // précède sa pension (`ageDeService`, carriere.js), à quelque jour qu'il soit
  // né : voir `annee_ouverture_des_droits` (ouvrir.py).
  const age = ageOuverture(moteur, periode, carriere);
  const militaire = droitMilitaire(moteur, periode, carriere);
  const reunies = militaire !== null && !militaire.jouissanceDifferee
    && Math.abs(age - militaire.ageOuverture) < 1e-9
    ? carriere.dateDeLAge(age).plusMois(-1)
    : moisDeLAge(moteur, periode, carriere, age);
  return Math.min(anneeLiquidation, reunies.annee);
}

/**
 * Le mois où cet âge d'ouverture a ouvert le droit (`moisDeLaDerogation`, pour l'emploi classé, et
 * `ouvertureDuRegimeSpecial`, dont les services peuvent s'achever après l'âge).
 */
function moisDeLAge(moteur, periode, carriere, age) {
  const derogation = derogationActive(moteur, periode, carriere);
  if (derogation !== null && Math.abs(age - derogation.ageOuverture) < 1e-9) {
    return moisDeLaDerogation(moteur, periode, carriere);
  }
  const special = ouvertureDuRegimeSpecial(moteur, periode, carriere);
  return special !== null && Math.abs(age - special.age) < 1e-9
    ? special.mois : carriere.moisDeLAnniversaire(age);
}

/**
 * Le droit que ses enfants ouvrent sans condition d'âge à l'agente des IEG, de la SNCF ou de la RATP,
 * si c'est lui qui ouvre sa pension ; `null` sinon.
 */
function agenteSansAge(moteur, periode, carriere) {
  const droit = ouvertureDuRegimeSpecial(moteur, periode, carriere);
  return droit !== null && droit.sansAge
    && Math.abs(ageOuverture(moteur, periode, carriere) - droit.age) < 1e-9 ? droit : null;
}

/**
 * Le mois où le droit s'ouvre, dont se lisent la durée requise et la décote, au plus tard celui du
 * départ ; à la mère de trois enfants, celui que son règlement retient, même après son départ.
 */
export function moisOuvertureDesDroits(moteur, periode, carriere) {
  const parent = agenteSansAge(moteur, periode, carriere);
  if (parent !== null) {
    return parent.lecture.mois.rang;
  }
  const age = ageOuverture(moteur, periode, carriere);
  return Math.min(moisDeLAge(moteur, periode, carriere, age).rang, rangDuDepart(carriere));
}

/**
 * L'âge d'où partent les trimestres qui bornent la décote par la durée : celui où le droit s'ouvre,
 * ou celui que l'agente aurait si ses enfants ne la dispensaient pas de toute condition d'âge.
 */
export function ageMinimum(moteur, periode, carriere) {
  return agenteSansAge(moteur, periode, carriere)?.lecture.age
    ?? ageOuverture(moteur, periode, carriere);
}

/** Durée requise propre au régime : [trimestres, retranchés, fiabilité] ou null. */
export function dureePropre(moteur, periode, carriere) {
  const tables = [...ieg.tablesDeLaDuree(moteur, periode, carriere),
    ...(periode.duree_requise_table ?? [])];
  if (tables.length === 0 && !periode.duree_requise_calendrier) {
    return null;
  }
  const ouverture = moisOuvertureDesDroits(moteur, periode, carriere);
  const desCheminots = sncfRatp.dureePropre(moteur, periode, carriere, ouverture);
  if (desCheminots !== null) {
    return desCheminots;
  }
  for (const table of tables) {
    const ligne = moteur.dureesRequisesRegimes.ligne(
      table, carriere.generation, ouverture, carriere.age_liquidation,
    );
    if (ligne !== null) {
      return ligne;
    }
  }
  if (periode.duree_requise_calendrier) {
    const lu = moteur.calendriersDureeRequise.trimestres(
      periode.duree_requise_calendrier, ouverture,
    );
    if (lu !== null) {
      return [lu[0], 0, lu[1]];
    }
  }
  return null;
}
