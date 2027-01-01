/**
 * Compter les durées (docs/architecture.md, § 7.2).
 *
 * Les trimestres de chaque compte — l'assurance, périodes
 * assimilées comprises ; les services, qui proratisent la pension de la
 * fonction publique ; la durée cotisée —, régime par régime et année par
 * année, et les trimestres des enfants, dans le régime que la priorité entre
 * régimes désigne (R. 173-15) : `majorationPourEnfants`. Et les trimestres
 * des périodes assimilées que la chronologie porte : `trimestresAssimiles`.
 * Et les services du
 * code des pensions au jour, que le décompte final arrondit une seule fois
 * (R. 26) : `joursDeLaLigne`, `arrondirLesServices`. Ce que l'étape écrit,
 * `Durees`, suit son schéma, `data/reference/etapes/compter_les_durees.yaml`.
 */

import {
  DateMois, MOIS_PAR_AN, moisDeSuite, premierMoisDepuis, trimestresCivils,
} from "../calendrier.js";
import { moisDesStatutsJusqua, trimestresAcheves } from "../carriere.js";
import * as chrono from "../chronologie.js";
import {
  PENSION_MILITAIRE, avecLesStatutsAPart, estAPart, reglePourLaPensionMilitaire,
} from "../pension-militaire.js";
import { fiabiliteDepuisTexte, nomFiabilite, Fiabilite } from "../serie.js";
import {
  SANS_DATE_D_EFFET, ageLegalDeLAssure, dateDEffet, ligneCotisee, periodeDeLiquidation,
  premierJour,
} from "./commun.js";
import * as coordonner from "./coordonner.js";
import { compterLesPeriodes, familleDesRegimes } from "./etranger.js";
import * as limiteAge from "./limite_age.js";
import { REGIMES_DES_NAVIGANTS, anneesSansVol } from "./navigants.js";
import { dureeRequise } from "./ouvrir.js";
import { anneesBonifiees } from "./sncf_ratp.js";

/**
 * La version du schéma de l'étape : la deuxième compte les trimestres des
 * enfants enfant par enfant, chacun dans son régime ; la troisième, les
 * trimestres que les périodes hors de France apportent ; la quatrième, ceux
 * que les emplois classés ajoutent ; la cinquième, les services du code des
 * pensions au jour ; la sixième, ceux des périodes assimilées.
 */
export const SCHEMA_VERSION = 6;

/**
 * La fiche du décompte des services du code des pensions, lue à la date
 * d'effet (`decompteDesServices`). Voir `FICHE_DU_DECOMPTE` du Python.
 */
export const FICHE_DU_DECOMPTE = "decompte_des_services_fonction_publique";

/**
 * La fiche du décompte des services des régimes spéciaux réformés en 2007 et
 * 2008, lue à la date d'effet : leurs services s'additionnent et ne
 * s'arrondissent qu'au décompte final, comme ceux du code des pensions.
 */
export const FICHE_DU_DECOMPTE_SPECIAL = "decompte_des_services_regimes_speciaux";

/** Le mois des pensions, en jours : l'année de trois cent soixante jours. */
export const JOURS_PAR_MOIS = 30;
export const JOURS_PAR_TRIMESTRE = 90;
export const JOURS_PAR_AN = 360;

/** La tolérance des jours, qu'un produit par une quotité laisse flottants. */
const EPSILON_JOURS = 1e-6;

/** Les trois comptes, dans l'ordre où l'étape les écrit. */
export const COMPTES = ["assurance", "services", "cotises"];

/**
 * Le seul dispositif pour enfants qu'un régime EN POINTS puisse porter : une
 * majoration de durée d'assurance ne touche que la durée, qu'il oppose aussi ;
 * une bonification entre aux services, qu'il n'a pas.
 */
const MAJORATION_DE_DUREE = "mda";
/**
 * Les majorations de DURÉE d'assurance, qui se rangent avec celle du régime
 * général et derrière elle (R. 173-15), et non parmi les bonifications des
 * régimes spéciaux : celle du régime général et celle de Mayotte (ordonnance
 * n° 2002-411, article 9 ; décret n° 87-175, article 5, avant elle).
 */
const MAJORATIONS_DE_DUREE = new Set([MAJORATION_DE_DUREE, "enfants_mayotte"]);

/** Le régime à qui R. 173-15 donne la priorité parmi les régimes alignés. */
const REGIME_GENERAL = "regime_general";

/**
 * Les conditions qu'une version de la bonification ou de la majoration de la
 * fonction publique pose à l'enfant (`contenu.parametres.condition` de la fiche
 * `enfants_fonction_publique`). Voir `CONDITIONS` du Python.
 */
export const CONDITIONS = Object.freeze([
  "tout_enfant", "ne_en_service", "ne_avant_radiation", "accouchement_apres_recrutement",
]);

/**
 * La fiche de la bonification du cinquième des militaires (L. 12, i), que
 * l'inventaire des avantages mesure à part. Voir `FICHE_DES_MILITAIRES` du Python.
 */
export const FICHE_DES_MILITAIRES = "bonification_cinquieme_militaires";

/**
 * La fiche du sixième que l'électricien et le gazier reçoivent de leur service
 * national, que l'inventaire des avantages mesure avec ce service.
 */
export const FICHE_DU_SERVICE_NATIONAL = "bonification_service_national_ieg";

/**
 * La fiche du sixième et du tiers que l'électricien et le gazier reçoivent de
 * leurs services actifs et insalubres, que l'inventaire mesure à part.
 */
export const FICHE_DES_SERVICES_DES_IEG = "bonification_services_classes_ieg";

/**
 * Les fiches des bonifications de services de la SNCF, celle des conducteurs, et de la RATP, celle du
 * tableau B et des ateliers, que l'inventaire mesure ensemble.
 */
export const FICHE_DE_LA_CONDUITE = "bonification_conduite_sncf";
const FICHE_DES_EMPLOIS_DE_LA_RATP = "bonification_emplois_actifs_ratp";
export const FICHES_DE_LA_SNCF_ET_DE_LA_RATP = Object.freeze(
  [FICHE_DE_LA_CONDUITE, FICHE_DES_EMPLOIS_DE_LA_RATP]);

/**
 * Les fiches des bonifications et des majorations que l'emploi CLASSÉ, le
 * service militaire ou le service national ouvre dans le régime qui le
 * pensionne, lues par `FichesDatees` à la date d'effet, dans l'ordre du cumul que
 * les versions de septembre 2023 bornent : celle des militaires d'abord, acquise
 * la première, et la seule qui porte la pension au-delà du maximum. Voir
 * `FICHES_DES_EMPLOIS` du Python.
 */
export const FICHES_DES_EMPLOIS = Object.freeze([
  FICHE_DES_MILITAIRES, "bonification_cinquieme_police_penitentiaire",
  "bonification_cinquieme_surveillance_penitentiaire",
  "bonification_cinquieme_icna", "bonification_cinquieme_sapeurs_pompiers",
  "majoration_duree_hospitaliers_actifs", FICHE_DU_SERVICE_NATIONAL,
  FICHE_DES_SERVICES_DES_IEG, ...FICHES_DE_LA_SNCF_ET_DE_LA_RATP,
]);

/**
 * Ce qu'une version de ces fiches accorde : une `bonification`, aux services
 * liquidés et à la durée tous régimes, ou une `majoration`, à la seule durée que
 * le régime oppose à sa décote. Voir `NATURES_DES_EMPLOIS` du Python.
 */
export const NATURES_DES_EMPLOIS = Object.freeze(["bonification", "majoration"]);

/**
 * Les conditions qu'une version de ces fiches pose à la carrière, lues sur la
 * table des emplois classés de la génération : la durée de l'âge minoré dans les
 * statuts de la fiche (ou la radiation pour invalidité), les conditions de la
 * catégorie active réunies à la radiation dans l'un de ces statuts, la seule
 * durée de services actifs, ou les années dans l'emploi et dans la fonction
 * publique civile, l'âge anticipé atteint (ou la radiation pour invalidité
 * imputable au service), ou les seules années dans l'emploi, ou le seul
 * recrutement, avant une date si la version en écrit une. Une version
 * `en_fonction` veut de plus que l'agent soit encore dans l'emploi à sa radiation
 * des cadres, et y ait alors l'âge que la condition demande. Voir
 * `CONDITIONS_DES_EMPLOIS` du Python.
 */
export const CONDITIONS_DES_EMPLOIS = Object.freeze([
  "duree_de_l_age_minore", "categorie_active_en_fonction", "duree_de_la_categorie_active",
  "durees_et_age_de_l_emploi", "duree_dans_l_emploi", "date_de_recrutement",
]);

/** La limite d'âge qui dispense de la durée de services (`limite_d_age`). */
export const LIMITES_D_AGE_DES_EMPLOIS = Object.freeze(["de_l_emploi", "de_tout_emploi"]);

/**
 * L'âge au-delà duquel une version supprime la bonification, quand elle ne
 * l'écrit pas en années : l'âge légal de la génération. Voir `AGE_LEGAL` du Python.
 */
export const AGE_LEGAL = "age_legal";

/** La tolérance des années de service. Voir `EPSILON_ANNEES` du Python. */
const EPSILON_ANNEES = 1e-9;

/**
 * La fiche de l'apprentissage, que l'emploi porte en attribut, et celle de
 * chaque motif de période assimilée : le sixième domaine (action 130). Voir
 * `FICHES_DES_ASSIMILEES` du Python.
 */
export const FICHE_DE_L_APPRENTISSAGE = "apprentissage";
export const FICHES_DES_ASSIMILEES = Object.freeze({
  stage_de_formation_professionnelle: "stages_formation_professionnelle",
  stage_d_insertion: "stages_formation_professionnelle",
  sportif_de_haut_niveau: "sportifs_haut_niveau",
  conge_supplementaire_de_naissance: "conge_supplementaire_naissance",
});
/** Comment une version compte ses trimestres. */
export const DECOMPTES_DES_ASSIMILEES = Object.freeze([
  "duree_du_contrat", "jours_dans_l_annee", "periodes_continues"]);
/** Les jours des mois incomplets qui font un mois de contrat (D. 373-3, 2°). */
export const JOURS_PAR_MOIS_DE_CONTRAT = 30;

/**
 * Ce qu'une période assimilée apporte dans une année, au régime qui la valide :
 * des trimestres d'assurance, non cotisés et sans services. Voir
 * `TrimestresAssimiles` du Python.
 */
export class TrimestresAssimiles {
  constructor({ motif, regime, annee, fiche, version, texte, trimestres, fiabilite }) {
    this.motif = motif;
    this.regime = regime;
    this.annee = annee;
    this.fiche = fiche;
    this.version = version;
    this.texte = texte;
    this.trimestres = trimestres;
    this.fiabilite = fiabilite;
  }
}

/**
 * Ce que l'emploi classé ajoute dans le régime qui le pensionne : des services
 * liquidés, sous le pourcentage maximum sauf `auDelaDuMaximum` ; de la durée
 * tous régimes, que la surcote ne lit plus, au régime et à la date que porte la
 * fiche `surcote_sans_bonifications` ; une majoration de la seule durée
 * que ce régime oppose à sa décote. En trimestres entiers, sauf la bonification
 * que son règlement n'arrondit qu'au décompte final. `auMinimumGaranti` dit celle
 * que le texte du minimum garanti nomme. Voir `TrimestresEmploi` du Python.
 */
export class TrimestresEmploi {
  constructor({ regime, fiche, version, texte, services, duree, majoration,
    auDelaDuMaximum, auMinimumGaranti, fiabilite }) {
    this.regime = regime;
    this.fiche = fiche;
    this.version = version;
    this.texte = texte;
    this.services = services;
    this.duree = duree;
    this.majoration = majoration;
    this.auDelaDuMaximum = auDelaDuMaximum;
    this.auMinimumGaranti = auMinimumGaranti;
    this.fiabilite = fiabilite;
  }
}

/** Cette durée en trimestres entiers, un demi-trimestre et plus comptant pour un. */
const enTrimestres = (duree) => Math.trunc(duree + 0.5);

/**
 * Ce que les fractions de trimestre des emplois classés changent à la durée
 * d'assurance que ce décompte tient au jour ; rien sans lui.
 */
function fractionsDesEmplois(emplois, decompte) {
  if (decompte === null || !decompte.parametres.duree_au_jour) {
    return 0.0;
  }
  return emplois.filter((e) => decompte.parametres.regimes.includes(e.regime))
    .reduce((somme, e) => somme + e.duree - enTrimestres(e.duree), 0.0);
}

/**
 * Les trimestres dus au titre des enfants, enfant par enfant : chacun a son
 * régime, que la priorité entre régimes désigne pour lui. Voir
 * `MajorationEnfants` du Python.
 */
export class MajorationEnfants {
  constructor(enfants) {
    /** Les enfants qui ouvrent un droit, dans l'ordre de leurs filiations. */
    this.enfants = enfants;
  }

  /** Trimestres accordés au total, tous enfants confondus. */
  get trimestres() {
    return this.enfants.reduce((somme, enfant) => somme + enfant.trimestres, 0);
  }

  /** Ceux d'entre eux qui entrent aux services, tous enfants confondus. */
  get services() {
    return this.enfants.reduce((somme, enfant) => somme + enfant.services, 0);
  }

  /** La fiabilité la plus basse des enfants. */
  get fiabilite() {
    return Math.min(...this.enfants.map((enfant) => enfant.fiabilite));
  }

  /**
   * Les trimestres et les services que porte chaque régime, `[trimestres,
   * services]`, dans l'ordre de son premier enfant.
   */
  parRegime() {
    const sommes = new Map();
    for (const enfant of this.enfants) {
      const [trimestres, services] = sommes.get(enfant.regime) ?? [0, 0];
      sommes.set(enfant.regime, [trimestres + enfant.trimestres, services + enfant.services]);
    }
    return sommes;
  }

  /** Les régimes qui portent des trimestres d'enfants. */
  get regimes() {
    return [...this.parRegime().keys()];
  }

  /** Les dispositifs qui les accordent, dans l'ordre des enfants. */
  get dispositifs() {
    return [...new Set(this.enfants.map((enfant) => enfant.dispositif))];
  }
}

/** Les trois comptes des services au jour (`Durees.jours`), vides. */
const comptesDeJoursVides = () => (
  { assurance: new Map(), constitution: new Map(), services: new Map() });

/**
 * Ce que l'étape écrit. Son schéma :
 * `data/reference/etapes/compter_les_durees.yaml`. Deux activités d'une même
 * année s'additionnent dans `parAnnee` ; le plafond de l'année, ses
 * trimestres civils, s'applique quand on les lit (`cumulPlafonne`).
 */
export class Durees {
  constructor({ carriere, parAnnee, horsAnnee, enfants, trimestres, trimestresParRegime,
    bonificationsParRegime, etranger = null, emplois = [], decompte = null,
    jours = comptesDeJoursVides(), ecartAuJour = 0.0,
    assimilees = [], plafondsAssimilees = new Map(), coordonnes = null, decompteSpecial = null,
    joursSpecial = comptesDeJoursVides(),
    ecartAuJourSpecial = 0.0, ajoutes = new Map() }) {
    this.carriere = carriere;
    /** Par compte, par régime et par année, les trimestres crédités. */
    this.parAnnee = parAnnee;
    /** Ce qui ne tient à aucune année — les trimestres des enfants. */
    this.horsAnnee = horsAnnee;
    /** Les trimestres dus au titre des enfants, et le régime qui les porte. */
    this.enfants = enfants;
    /**
     * La durée d'assurance tous régimes, enfants et bonifications des emplois
     * classés compris.
     */
    this.trimestres = trimestres;
    /** La durée d'assurance de chaque régime, plafonnée année par année. */
    this.trimestresParRegime = trimestresParRegime;
    /** Les BONIFICATIONS, à part des services (`taux_maximum_bonifie`). */
    this.bonificationsParRegime = bonificationsParRegime;
    /**
     * Les trimestres que les périodes hors de France apportent, par famille de
     * régimes : hors de `trimestres` et de la durée de chaque régime ;
     * `pourLeTaux` les y ajoute.
     */
    this.etranger = etranger;
    /**
     * Ce que les emplois classés ajoutent, régime par régime : leur durée est
     * dans `trimestres` ; leurs services et leurs majorations, la liquidation
     * du régime qui les sert les y lit.
     */
    this.emplois = emplois;
    /**
     * La version de la fiche du décompte qui vaut à la date d'effet — son
     * identifiant et ses paramètres —, `null` quand elle ne compte pas au jour.
     */
    this.decompte = decompte;
    /**
     * Les services du code des pensions AU JOUR, par compte, par régime et par
     * année : `assurance` ; `constitution`, ceux qui ouvrent le droit, où le temps
     * partiel est entier (L. 5) et le congé pris pour un enfant borné (L. 9) ;
     * `services`, ceux que la pension rémunère (L. 11).
     */
    this.jours = jours;
    /**
     * Ce que les fractions de trimestre de ces services changent à
     * `trimestres`, quand la durée de leur décote se compte au jour.
     */
    this.ecartAuJour = ecartAuJour;
    /**
     * Le décompte des régimes spéciaux (`FICHE_DU_DECOMPTE_SPECIAL`), leurs
     * jours, et l'écart que leurs fractions font à `trimestres` : les mêmes
     * cases que celles du code des pensions, pour d'autres régimes.
     */
    this.decompteSpecial = decompteSpecial;
    this.joursSpecial = joursSpecial;
    this.ecartAuJourSpecial = ecartAuJourSpecial;
    /**
     * Les trimestres des périodes assimilées, période par période et année par
     * année, avant le plafond de l'année : ils sont dans `parAnnee`, au compte
     * `assurance` seul.
     */
    this.assimilees = assimilees;
    /**
     * Ce qu'elles ajoutent à la durée tous régimes de chaque année, sous son
     * plafond : ces trimestres ne tiennent à aucune ligne de la carrière, mais
     * la surcote les lit à leur année.
     */
    this.ajoutes = ajoutes;
    /**
     * Le plafond des années où une période assimilée compte : leurs trimestres
     * civils jusqu'à la date d'effet, même quand la carrière n'en couvre
     * qu'une partie.
     */
    this.plafondsAssimilees = plafondsAssimilees;
    /**
     * Ceux de `parAnnee` qu'un régime spécial doit au titre de la coordination
     * (`coordonne_par`) : par compte, par régime spécial et par année.
     */
    this.coordonnes = coordonnes ?? { assurance: new Map(), cotises: new Map() };
  }

  /**
   * Les trimestres que chaque régime spécial doit, au titre de la coordination, à la pension
   * de ces régimes, dont le régime général : ceux qu'ils comptent pour lui, dans la place que
   * les leurs laissent chaque année — la pension du régime général « sur la base des seules
   * périodes d'assurance valables au regard dudit régime » (R. 173-4) ne la perd jamais.
   */
  trimestresCoordonnes(table, membres) {
    const parRegime = new Map();
    if (!membres.includes("regime_general")) {
      return parRegime;
    }
    const places = new Map();
    for (const regime of [...this.coordonnes[table].keys()].sort()) {
      for (const [annee, trimestres] of this.coordonnes[table].get(regime)) {
        if (!places.has(annee)) {
          const tous = membres.reduce((somme, membre) => somme
            + (this.parAnnee[table].get(membre)?.get(annee) ?? 0), 0);
          const siens = [...this.coordonnes[table].values()].reduce(
            (somme, autres) => somme + (autres.get(annee) ?? 0), 0);
          // Une année que ces régimes ne comptent pas, comme celle d'avant 1945 sans les
          // assurances sociales, n'y prend rien.
          places.set(annee, tous === 0 ? 0
            : Math.max(0, this.plafond(table, annee, membres) - (tous - siens)));
        }
        const retenus = Math.min(trimestres, places.get(annee));
        places.set(annee, places.get(annee) - retenus);
        parRegime.set(regime, (parRegime.get(regime) ?? 0) + retenus);
      }
    }
    return parRegime;
  }

  /**
   * Le décompte au jour dont relèvent ces régimes, à la date d'effet — celui
   * du code des pensions ou celui des régimes spéciaux —, `null` sans décompte.
   */
  decompteDe(membres) {
    for (const decompte of [this.decompte, this.decompteSpecial]) {
      if (decompte !== null && membres.some((m) => decompte.parametres.regimes.includes(m))) {
        return decompte;
      }
    }
    return null;
  }

  /**
   * Ce que ce décompte règle : sa version, et ce qu'un de ces régimes y garde en propre
   * (`par_regime`), comme le semestre des deux théâtres pendant que la Banque de France
   * compte déjà au trimestre.
   */
  parametresDuDecompte(membres) {
    const { parametres } = this.decompteDe(membres) ?? this.decompte;
    return Object.assign({}, parametres, ...membres.map((m) => parametres.par_regime?.[m]));
  }

  /** Les jours de services du décompte dont relèvent ces régimes. */
  joursDe(membres) {
    return this.decompteDe(membres) === this.decompteSpecial && this.decompteSpecial !== null
      ? this.joursSpecial : this.jours;
  }

  /** L'écart que les fractions du décompte de ces régimes font à `trimestres`. */
  ecartAuJourDe(membres) {
    const decompte = this.decompteDe(membres);
    if (decompte === null) {
      return 0.0;
    }
    return decompte === this.decompteSpecial ? this.ecartAuJourSpecial : this.ecartAuJour;
  }

  /**
   * La durée d'assurance tous régimes que le relevé annonce, en trimestres
   * entiers : celle des années civiles, corrigée de ce que les décomptes au
   * jour du code des pensions et des régimes spéciaux y ajoutent ou en
   * retirent (`ecartAuJour`, `ecartAuJourSpecial`), sa fraction de
   * trimestre négligée : le texte compte cette durée au jour (L. 14, I ;
   * SNCF, décret n° 2008-639, article 13, III), que le Service des retraites
   * de l'État dit « calculée en trimestres et jours sans règle d'arrondi »
   * (page « La durée d'assurance ») ; l'annonce n'en dit que les trimestres
   * entiers.
   * Un fonctionnaire ou un agent entré en mars et parti en décembre n'y perd
   * plus la fraction de ses deux années entamées.
   */
  get trimestresAnnonces() {
    let ecart = 0.0;
    if (this.decompte !== null && this.decompte.parametres.duree_au_jour) {
      ecart += this.ecartAuJour;
    }
    if (this.decompteSpecial !== null && this.decompteSpecial.parametres.duree_au_jour) {
      ecart += this.ecartAuJourSpecial;
    }
    return Math.floor(this.trimestres + ecart + 1e-9);
  }

  /** Ces régimes comptent-ils leurs services au jour, à la date d'effet ? */
  auJour(membres) {
    return this.decompteDe(membres) !== null;
  }

  /**
   * La décote de ces régimes lit-elle une durée d'assurance au jour, sans
   * arrondi (L. 14, I ; Conseil d'État, 2 février 2010, n° 311495) ?
   */
  dureeAuJour(membres) {
    return this.auJour(membres) && Boolean(this.decompteDe(membres).parametres.duree_au_jour);
  }

  /**
   * Les jours de services de ces régimes, sommés année par année, trois cent
   * soixante au plus par année ; ou, au compte `constitution`, ceux que lisent les
   * durées qui ouvrent un droit, où le temps partiel est entier. `part` dit ce
   * qu'il en retient de chaque année, tout sans elle.
   */
  joursDeServices(membres, compte = "services", part = null) {
    const sommes = new Map();
    for (const membre of membres) {
      for (const [annee, jours] of this.joursDe(membres)[compte].get(membre) ?? []) {
        sommes.set(annee, (sommes.get(annee) ?? 0.0) + jours);
      }
    }
    let total = 0;
    for (const [annee, jours] of sommes) {
      total += Math.min(JOURS_PAR_AN, jours) * (part?.(annee) ?? 1);
    }
    return total;
  }

  /** Les services effectifs de ces régimes, en trimestres, arrondis. */
  servicesEffectifs(membres) {
    return arrondirLesServices(this.joursDeServices(membres),
      this.parametresDuDecompte(membres));
  }

  /**
   * Le décompte final des trimestres liquidables : les services au jour,
   * arrondis, et les bonifications qui ne tiennent à aucune année.
   */
  servicesLiquidables(membres) {
    let bonifications = 0;
    for (const membre of membres) {
      bonifications += this.horsAnnee.services.get(membre) ?? 0;
    }
    return this.servicesEffectifs(membres) + bonifications;
  }

  /**
   * Les trimestres que les emplois classés ajoutent aux services liquidés de
   * ces régimes, sous le pourcentage maximum. Le décompte final arrondit les uns
   * et les autres ensemble, au trimestre ou au semestre, avec la fraction de
   * trimestre que leur règlement garde jusque-là.
   */
  servicesDesEmplois(membres) {
    const trimestres = this.emplois.filter((e) => membres.includes(e.regime))
      .reduce((somme, e) => somme + e.services, 0);
    if (trimestres === 0 || !this.auJour(membres)) {
      return trimestres;
    }
    return arrondirLesServices(
      this.joursDeServices(membres) + trimestres * JOURS_PAR_TRIMESTRE,
      this.parametresDuDecompte(membres)) - this.servicesEffectifs(membres);
  }

  /**
   * Les trimestres que les emplois classés ajoutent à la seule durée que ces
   * régimes opposent à leur décote (L. 14, I).
   */
  majorationsDesEmplois(membres) {
    return this.emplois.filter((e) => membres.includes(e.regime))
      .reduce((somme, e) => somme + e.majoration, 0);
  }

  /**
   * Ce que la durée d'assurance de ces régimes, `trimestres` et leur écart au
   * jour, doit aux emplois classés : la surcote ne le lit pas, aux régimes et
   * aux dates que porte sa fiche (`bonificationsHorsSurcote`, `liquider.js`).
   */
  dureeHorsSurcote(membres) {
    return this.emplois.reduce((somme, e) => somme + enTrimestres(e.duree), 0)
      + (this.decompteDe(membres) === this.decompteSpecial
        ? fractionsDesEmplois(this.emplois, this.decompteSpecial) : 0.0);
  }

  /**
   * Ceux de leurs trimestres de services qui portent le pourcentage au-delà du
   * maximum, comme les bonifications de L. 12.
   */
  bonificationsDesEmplois(membres) {
    return this.emplois.filter((e) => membres.includes(e.regime) && e.auDelaDuMaximum)
      .reduce((somme, e) => somme + e.services, 0);
  }

  /**
   * Les bonifications que le minimum garanti de ces régimes peut ajouter aux
   * services effectifs : celles des enfants, et celles des emplois que son texte
   * nomme. L. 17 du code des pensions ne renvoyait qu'à L. 12, où le cinquième des
   * policiers n'est pas.
   */
  bonificationsDuMinimum(membres) {
    const enfants = membres.reduce(
      (somme, membre) => somme + (this.horsAnnee.services.get(membre) ?? 0), 0);
    return this.emplois.filter((e) => membres.includes(e.regime) && e.auMinimumGaranti)
      .reduce((somme, e) => somme + e.services, enfants);
  }

  /**
   * La durée d'assurance tous régimes que le taux d'un régime de cette famille
   * lit : celle de la carrière, enfants compris, et les trimestres étrangers que
   * la famille retient — sans ceux qu'un accord compare, pour la pension
   * nationale. Voir `pour_le_taux` du Python.
   */
  pourLeTaux(famille, nationale = false) {
    if (this.etranger === null || famille === null) {
      return this.trimestres;
    }
    return this.trimestres + this.etranger.trimestres(famille, nationale);
  }

  /**
   * Les trimestres étrangers que retient la famille des régimes de la
   * carrière : ceux que le résultat ajoute à sa durée tous régimes.
   */
  get trimestresEtrangers() {
    return this.etranger === null ? 0 : this.etranger.trimestres(this.etranger.famille);
  }

  /**
   * Les trimestres qu'un compte retient au plus d'une année : ceux de
   * l'activité qui en couvre le plus, quatre pour l'année pleine d'une période
   * assimilée (R. 351-12), et, l'année de la date d'effet, ceux qui précèdent
   * le trimestre civil de l'effet, même sans ligne de carrière (R. 351-1 ;
   * circulaire Cnav n° 2004/29, point 2121). Celui des `membres` : l'année où
   * l'exploitant agricole cesse, quatre, sauf pour les régimes alignés
   * (`plafondDeLAnnee`) ; pour la caisse qui compte des jours, tous ses mois.
   * Voir `Durees.plafond` du Python.
   */
  plafond(table, annee, membres = []) {
    if (comptentLesJours(membres)) {
      return this.carriere.moisCouverts(annee) / 3;
    }
    let plafond = this.carriere.plafondTrimestres(annee);
    if (table === "assurance") {
      plafond = Math.max(plafond, this.plafondsAssimilees.get(annee) ?? 0);
    }
    return Math.min(plafond, plafondDeLAnnee(this.carriere, annee, membres));
  }

  /**
   * Les trimestres d'un compte, pour un régime ou un groupe de régimes
   * liquidés ensemble : sommés ANNÉE PAR ANNÉE, sans dépasser le plafond de
   * chaque année (`plafond`), plus ce qui ne tient à aucune. `annees` ne garde
   * que les années qu'il accepte, et rien de ce qui ne tient à aucune.
   */
  cumulPlafonne(table, membres, annees = null) {
    const sommes = new Map();
    let total = 0;
    for (const membre of membres) {
      for (const [annee, trimestres] of this.parAnnee[table].get(membre) ?? []) {
        if (annees === null || annees(annee)) {
          sommes.set(annee, (sommes.get(annee) ?? 0) + trimestres);
        }
      }
      if (annees === null) {
        total += this.horsAnnee[table].get(membre) ?? 0;
      }
    }
    for (const [annee, somme] of sommes) {
      total += Math.min(somme, this.plafond(table, annee, membres));
    }
    return comptentLesJours(membres) ? Math.round(total * 3) / 3 : total;
  }

  /** Les durées, telles que leur schéma les décrit. */
  donnees() {
    const comptes = [];
    for (const compte of COMPTES) {
      for (const [regime, annees] of this.parAnnee[compte]) {
        for (const [annee, trimestres] of annees) {
          comptes.push({ compte, regime, annee, trimestres });
        }
      }
    }
    const enfants = this.enfants;
    return {
      schema_version: SCHEMA_VERSION,
      personne: this.carriere.personne,
      comptes,
      enfants: enfants === null ? null : {
        trimestres: enfants.trimestres,
        services: enfants.services,
        fiabilite: nomFiabilite(enfants.fiabilite),
        par_enfant: enfants.enfants.map((e) => ({
          enfant: e.enfant, naissance: e.naissance, regime: e.regime,
          dispositif: e.dispositif, fiche: e.fiche, version: e.version,
          trimestres: e.trimestres, services: e.services,
          fiabilite: nomFiabilite(e.fiabilite),
        })),
      },
      trimestres: this.trimestres,
      etranger: this.etranger === null ? null : this.etranger.donnees(),
      emplois: this.emplois.map((e) => ({
        regime: e.regime, fiche: e.fiche, version: e.version,
        services: e.services, duree: e.duree, majoration: e.majoration,
        au_dela_du_maximum: e.auDelaDuMaximum,
        fiabilite: nomFiabilite(e.fiabilite),
      })),
      au_jour: this.decompte === null ? null : {
        version: this.decompte.id,
        jours: ["assurance", "services"].flatMap((compte) => [...this.jours[compte]]
          .flatMap(([regime, annees]) => [...annees]
            .map(([annee, jours]) => ({ compte, regime, annee, jours })))),
        ecart: this.ecartAuJour,
      },
      assimilees: this.assimilees.map((a) => ({
        motif: a.motif, regime: a.regime, annee: a.annee, fiche: a.fiche,
        version: a.version, trimestres: a.trimestres, fiabilite: nomFiabilite(a.fiabilite),
      })),
    };
  }
}

/**
 * Deux métiers du même régime qui se succèdent dans l'année et valident au mois y font ensemble
 * leurs trimestres civils : le second achève celui que le premier a entamé. Rend la fonction qui le
 * compte à ce régime (`code`), pour chaque ligne de la carrière prise à son tour.
 */
export function trimestresQueLaLigneAcheve(carriere) {
  const moisComptes = new Map();
  return (ligne, code) => {
    if (!ligne.trimestres_au_mois) {
      return 0;
    }
    const cle = `${code} ${ligne.annee}`;
    const deja = moisComptes.get(cle) ?? 0;
    const mois = carriere.moisRetenus(ligne);
    moisComptes.set(cle, deja + mois);
    return trimestresAcheves([deja, mois]);
  };
}

/**
 * La caisse des navigants, dont les services sont « exprimés en jours, dans la limite de 360 jours
 * pour une année complète » (code des transports, R. 6527-28), quand le régime général, dont ils
 * relèvent aussi, valide les trimestres de l'année sur leur salaire.
 */
const comptentLesJours = (membres) => membres
  .some((membre) => REGIMES_DES_NAVIGANTS.includes(membre));

/**
 * L'étape : les trimestres de chaque compte, puis ceux des enfants.
 * `avantagesNonContributifs` à faux retire ces derniers. Voir `compter` dans
 * le Python.
 */
export function compter(moteur, coordination, avantagesNonContributifs = true) {
  const carriere = coordination.carriere;
  const anneeLiquidation = carriere.anneeLiquidation;
  let trimestres = carriere.trimestresActuels;
  // Ce qui reste du budget de services que L. 9 ouvre dans une limite — trois
  // ans par enfant pour le congé parental. Il se tient sur toute la carrière,
  // et non année par année.
  const budgetServicesPlafonnes = new Map();
  // Les trois comptes, ANNÉE PAR ANNÉE. Deux activités cumulées peuvent
  // verser au même régime, ou à deux régimes liquidés ensemble : leurs
  // trimestres s'y additionnent sans dépasser les trimestres civils de
  // l'année. Une année d'une seule activité n'est pas touchée.
  const parAnnee = { assurance: new Map(), services: new Map(), cotises: new Map() };
  // Ce qui ne tient à aucune année — la majoration pour enfants — et
  // s'ajoute donc hors plafond annuel.
  const horsAnnee = { assurance: new Map(), services: new Map(), cotises: new Map() };
  // Ceux des années qu'un régime spécial doit au titre de la coordination.
  const coordonnes = { assurance: new Map(), cotises: new Map() };
  const crediterTrimestres = (table, code, annee, nombre, comptes = parAnnee) => {
    if (!comptes[table].has(code)) {
      comptes[table].set(code, new Map());
    }
    const annees = comptes[table].get(code);
    annees.set(annee, (annees.get(annee) ?? 0) + nombre);
  };
  const acheverLesTrimestres = trimestresQueLaLigneAcheve(carriere);
  // LES SERVICES DU CODE DES PENSIONS AU JOUR, à côté des trimestres : le
  // décompte final les arrondit une seule fois (R. 26), et la durée que la
  // décote lit ne les arrondit pas (L. 14, I). Voir `compter` du Python.
  // Les jours se comptent dans toute la famille de la fonction publique : les
  // trois régimes liquident aussi les services de ceux qu'ils réunissent. Et dans
  // les autres régimes de la version : le personnel de la caisse des mines, dont le
  // statut renvoie au code.
  const decompte = decompteDesServices(moteur, carriere, anneeLiquidation);
  const jours = comptesDeJoursVides();
  const budgetJours = new Map();
  const joursParAnnee = new Map();
  const autresParAnnee = new Map();
  const crediterJours = (compte, code, annee, nombre, table = jours) => {
    if (!table[compte].has(code)) {
      table[compte].set(code, new Map());
    }
    const annees = table[compte].get(code);
    annees.set(annee, (annees.get(annee) ?? 0.0) + nombre);
  };
  // LES SERVICES DES RÉGIMES SPÉCIAUX RÉFORMÉS EN 2007 ET 2008 AU JOUR, eux
  // aussi : « Dans le décompte final des trimestres liquidables, la fraction
  // de trimestre égale ou supérieure à quarante-cinq jours est comptée pour
  // un trimestre » (SNCF, décret n° 2008-639, article 12 ; les autres
  // règlements de même) ; et ceux des deux théâtres au semestre avant leur
  // réforme. Fiche decompte_des_services_regimes_speciaux.
  const decompteSpecial = decompteDesServices(moteur, carriere, anneeLiquidation,
    FICHE_DU_DECOMPTE_SPECIAL);
  const joursSpecial = comptesDeJoursVides();
  const joursParAnneeSpecial = new Map();
  const autresParAnneeSpecial = new Map();
  carriere.lignes.forEach((ligne, i) => {
    const retenusLigne = carriere.trimestresRetenus(ligne);
    // Au jour, les mois d'un métier qui succède à un autre comptent aussi pour leur fraction.
    const ailleurs = ligne.trimestres_au_mois
      ? Math.max(retenusLigne, carriere.moisRetenus(ligne) / 3)
      : retenusLigne > 0 ? retenusLigne + ligne.trimestres_du_tabac : 0;
    const comptesAuJour = decompte === null ? [] : coordination.regimes[i]
      .filter((code) => decompte.parametres.regimes.includes(code)
        || (moteur.catalogue.contient(code)
          && moteur.catalogue.obtenir(code).famille === "fonction_publique"));
    // « La durée de service à prendre en compte […] est la durée de
    // l'affiliation » (SNCF, article 7, I) : l'année sans activité, qui ne
    // valide aucun trimestre, n'en est pas. Le chômage et les congés, qui en
    // valident, y entrent encore (`docs/limites/ecarts-au-droit-positif.md`,
    // « Ce qui compte en services dans les régimes spéciaux »).
    const sansActivite = ligne.type_periode === "sans_activite" && retenusLigne <= 0;
    const comptesSpeciaux = decompteSpecial === null || sansActivite ? []
      : coordination.regimes[i]
        .filter((code) => decompteSpecial.parametres.regimes.includes(code));
    if (comptesSpeciaux.length > 0) {
      const dureeJours = joursDeLaLigne(carriere, ligne);
      if (dureeJours > 0) {
        // Le temps partiel compte en entier à la durée d'assurance, et pour sa
        // quotité aux services liquidés là où le règlement le dit
        // (`services_a_quotite`), l'agent présumé n'avoir pas surcotisé.
        const aQuotite = decompteSpecial.parametres.services_a_quotite ?? [];
        for (const code of comptesSpeciaux) {
          crediterJours("assurance", code, ligne.annee, dureeJours, joursSpecial);
          crediterJours("constitution", code, ligne.annee, dureeJours, joursSpecial);
          crediterJours("services", code, ligne.annee,
            aQuotite.includes(code) && ligne.quotite < 1.0 ? dureeJours * ligne.quotite
              : dureeJours, joursSpecial);
        }
        joursParAnneeSpecial.set(ligne.annee,
          (joursParAnneeSpecial.get(ligne.annee) ?? 0.0) + dureeJours);
      }
    } else if (ailleurs > 0) {
      autresParAnneeSpecial.set(ligne.annee,
        (autresParAnneeSpecial.get(ligne.annee) ?? 0) + ailleurs);
    }
    if (comptesAuJour.length > 0 && ligne.services_fonction_publique) {
      // Une ligne de services se compte au jour même quand elle ne valide
      // aucun trimestre entier : deux mois d'entrée en novembre.
      const dureeJours = joursDeLaLigne(carriere, ligne);
      if (dureeJours > 0) {
        let servicesJours = ligne.quotite >= 1.0 ? dureeJours : dureeJours * ligne.quotite;
        let constitutionJours = dureeJours;
        const plafondEnfants = ligne.services_plafond_trimestres_par_enfant;
        if (plafondEnfants) {
          const restant = budgetJours.get(plafondEnfants)
            ?? plafondEnfants * carriere.nombre_enfants * JOURS_PAR_TRIMESTRE;
          servicesJours = Math.min(servicesJours, restant);
          constitutionJours = servicesJours;
          budgetJours.set(plafondEnfants, restant - servicesJours);
        }
        for (const code of comptesAuJour) {
          crediterJours("assurance", code, ligne.annee, dureeJours);
          if (servicesJours > 0) {
            crediterJours("constitution", code, ligne.annee, constitutionJours);
            crediterJours("services", code, ligne.annee, servicesJours);
          }
        }
        joursParAnnee.set(ligne.annee, (joursParAnnee.get(ligne.annee) ?? 0.0) + dureeJours);
      }
    } else if (ailleurs > 0) {
      autresParAnnee.set(ligne.annee, (autresParAnnee.get(ligne.annee) ?? 0) + ailleurs);
    }
    if (retenusLigne <= 0 && !ligne.trimestres_au_mois
        && !(ligne.cotise && comptentLesJours(coordination.regimes[i]))) {
      return;
    }
    let servicesLigne = ligne.services_fonction_publique
      ? servicesATempsPartiel(retenusLigne, ligne.quotite) : 0;
    const plafond = ligne.services_plafond_trimestres_par_enfant;
    if (servicesLigne > 0 && plafond > 0) {
      const restant = budgetServicesPlafonnes.get(plafond)
        ?? plafond * carriere.nombre_enfants;
      servicesLigne = Math.min(servicesLigne, restant);
      budgetServicesPlafonnes.set(plafond, restant - servicesLigne);
    }
    // Une année que tous ses régimes valident sans cotisation — l'activité
    // cultuelle d'avant 1979 — entre dans la durée, pas parmi les trimestres
    // cotisés (`ligneCotisee`).
    const cotisee = ligneCotisee(moteur, carriere, ligne);
    if (ligne.coordonne_par) {
      const siens = retenusLigne
        + acheverLesTrimestres(ligne, `coordination ${ligne.coordonne_par}`);
      for (const compte of siens <= 0 ? [] : cotisee ? ["assurance", "cotises"] : ["assurance"]) {
        crediterTrimestres(compte, ligne.coordonne_par, ligne.annee, siens, coordonnes);
      }
    }
    for (const code of coordination.regimes[i]) {
      if (!moteur.catalogue.contient(code)) {
        continue;
      }
      const acheves = acheverLesTrimestres(ligne, code);
      // De ses années sans vol, la caisse des navigants tient un compte à elle, plus bas.
      const retenus = !comptentLesJours([code]) ? retenusLigne + acheves
        : ligne.cotise ? carriere.moisRetenus(ligne) / 3 : 0;
      if (retenus <= 0) {
        continue;
      }
      crediterTrimestres("assurance", code, ligne.annee, retenus);
      const services = acheves > 0 && ligne.services_fonction_publique
        ? servicesATempsPartiel(retenus, ligne.quotite) : servicesLigne;
      if (services > 0) {
        crediterTrimestres("services", code, ligne.annee, services);
      }
      if (cotisee) {
        crediterTrimestres("cotises", code, ligne.annee, retenus);
      }
    }
  });
  // Les années sans vol : à la durée d'assurance de la caisse des navigants, tous leurs mois
  // valables ; à ses trimestres cotisés, qui font le montant, ceux qu'elle liquide.
  for (const [{ annee }, { valables, liquides }] of anneesSansVol(moteur, carriere)) {
    for (const code of REGIMES_DES_NAVIGANTS) {
      crediterTrimestres("assurance", code, annee, valables / 3);
      crediterTrimestres("cotises", code, annee, liquides / 3);
    }
  }
  const ecartAuJour = ecartDesAnneesAuJour(carriere, decompte, joursParAnnee, autresParAnnee);
  let ecartAuJourSpecial = ecartDesAnneesAuJour(
    carriere, decompteSpecial, joursParAnneeSpecial, autresParAnneeSpecial);
  // Les périodes assimilées : à l'assurance de leur régime, année par année,
  // et à la durée tous régimes, dans les trimestres civils que leur année
  // laisse libres.
  const assimilees = avantagesNonContributifs
    ? trimestresAssimiles(moteur, carriere, parAnnee.assurance) : [];
  const plafondsAssimilees = new Map();
  const ajoutes = new Map();
  const ajouter = (annee, nombre) => {
    trimestres += nombre;
    ajoutes.set(annee, (ajoutes.get(annee) ?? 0) + nombre);
  };
  if (assimilees.length > 0) {
    const parAnneeAssimilees = new Map();
    for (const assimilee of assimilees) {
      crediterTrimestres("assurance", assimilee.regime, assimilee.annee, assimilee.trimestres);
      parAnneeAssimilees.set(assimilee.annee,
        (parAnneeAssimilees.get(assimilee.annee) ?? 0) + assimilee.trimestres);
    }
    for (const annee of [...parAnneeAssimilees.keys()].sort((a, b) => a - b)) {
      const plafond = plafondDeLAnnee(carriere, annee);
      plafondsAssimilees.set(annee, plafond);
      const deja = carriere.trimestresParAnnee(carriere.lignesDe(annee)).get(annee) ?? 0;
      ajouter(annee, Math.max(0, Math.min(parAnneeAssimilees.get(annee), plafond - deja)));
    }
  }
  const provisoire = new Durees({
    carriere, parAnnee, horsAnnee, enfants: null, trimestres,
    trimestresParRegime: new Map(), bonificationsParRegime: new Map(), plafondsAssimilees,
  });
  // Durée d'assurance validée dans chaque régime, PÉRIODES ASSIMILÉES
  // COMPRISES : le coefficient de proratisation porte sur la durée
  // d'assurance, pas sur les seules années cotisées.
  const trimestresParRegime = new Map();
  for (const code of parAnnee.assurance.keys()) {
    trimestresParRegime.set(code, provisoire.cumulPlafonne("assurance", [code]));
  }
  // Les trimestres accordés au titre des enfants ne flottent pas au-dessus
  // des régimes : le droit les attribue DANS un régime, et ils comptent donc
  // aussi dans sa proratisation. Pour chaque enfant, UN SEUL régime les
  // accorde, celui que désigne R. 173-15 : voir `majorationPourEnfants`.
  const majorationEnfants = avantagesNonContributifs
    ? majorationPourEnfants(moteur, carriere, trimestresParRegime, anneeLiquidation)
    : null;
  const bonificationsParRegime = new Map();
  if (majorationEnfants !== null) {
    // LA DURÉE ET LES SERVICES NE SONT PAS LA MÊME CASE, et la majoration se
    // range dans les deux : tout ce qui est accordé joue sur la durée
    // d'assurance, tous régimes et dans le régime ; la seule part `services`
    // entre aux services, qui proratisent la pension de la fonction publique.
    trimestres += majorationEnfants.trimestres;
    for (const [regime, [accordes, services]] of majorationEnfants.parRegime()) {
      bonificationsParRegime.set(regime, services);
      trimestresParRegime.set(regime, trimestresParRegime.get(regime) + accordes);
      horsAnnee.assurance.set(regime, accordes);
      horsAnnee.services.set(regime, services);
    }
  }
  // Les périodes hors de France comptent pour le taux, chacune au titre que la
  // coordination lui a donné, sans dépasser quatre trimestres par année avec
  // ceux de la carrière et ceux qui s'y ajoutent : jamais dans la durée d'un
  // régime.
  const etranger = coordination.etranger.length > 0
    ? compterLesPeriodes(carriere, coordination.etranger, carriere.trimestresActuels,
      familleDesRegimes(moteur, parAnnee.assurance.keys()), ajoutes)
    : null;
  // Ce que les emplois classés ajoutent : leur bonification à la durée tous
  // régimes, comme les services et bonifications admissibles en liquidation
  // (L. 14, I), hors de toute année ; le reste, la liquidation du régime qui
  // les sert l'y lit.
  const emplois = avantagesNonContributifs
    ? trimestresDesEmplois(moteur, carriere, anneeLiquidation)
    : [];
  trimestres += emplois.reduce((somme, emploi) => somme + enTrimestres(emploi.duree), 0);
  ecartAuJourSpecial += fractionsDesEmplois(emplois, decompteSpecial);
  // Les trimestres que Mayotte attribue pour 1987 à 2002 viennent en dernier :
  // ils ne portent pas la durée au-delà de celle du taux plein.
  const mahorais = avantagesNonContributifs
    ? trimestresDeMayotteDAvant2003(moteur, carriere, assimilees, trimestres) : [];
  for (const { regime, annee, trimestres: nombre } of mahorais) {
    crediterTrimestres("assurance", regime, annee, nombre);
    plafondsAssimilees.set(annee, 4);
    trimestresParRegime.set(regime, trimestresParRegime.get(regime) + nombre);
    ajouter(annee, nombre);
  }
  return new Durees({
    carriere, parAnnee, horsAnnee, enfants: majorationEnfants, trimestres,
    trimestresParRegime, bonificationsParRegime, etranger, emplois,
    decompte, jours: decompte !== null ? jours : comptesDeJoursVides(),
    ecartAuJour, assimilees: [...assimilees, ...mahorais], plafondsAssimilees, coordonnes,
    decompteSpecial,
    joursSpecial: decompteSpecial !== null ? joursSpecial
      : comptesDeJoursVides(),
    ecartAuJourSpecial, ajoutes,
  });
}

// -- les périodes assimilées (action 130, sixième domaine) ---------------------

/** Un jour, compté depuis le 1er janvier 1970. */
const JOUR_MS = 86400000;
const versJour = (annee, mois, quantieme) => Date.UTC(annee, mois - 1, quantieme) / JOUR_MS;
const jourDe = (texte) => versJour(Number(texte.slice(0, 4)), Number(texte.slice(5, 7)),
  Number(texte.slice(8, 10)));
const anneeDuJour = (jour) => new Date(jour * JOUR_MS).getUTCFullYear();
const moisDuJour = (jour) => new Date(jour * JOUR_MS).getUTCMonth() + 1;
const quantiemeDuJour = (jour) => new Date(jour * JOUR_MS).getUTCDate();
const premierJanvier = (annee) => versJour(annee, 1, 1);
const moisSuivant = (jour) => versJour(anneeDuJour(jour), moisDuJour(jour) + 1, 1);
const trimestreSuivant = (jour) => versJour(anneeDuJour(jour),
  3 * Math.floor((moisDuJour(jour) - 1) / 3) + 4, 1);
const isoDuJour = (jour) => {
  const date = new Date(jour * JOUR_MS);
  return `${String(date.getUTCFullYear()).padStart(4, "0")}-`
    + `${String(date.getUTCMonth() + 1).padStart(2, "0")}-`
    + `${String(date.getUTCDate()).padStart(2, "0")}`;
};

/**
 * La valeur d'une table par génération ou par année que la fiche écrit en clés
 * `avant_AAAA`, `AAAA` et `depuis_AAAA` ; `null` si aucune clé ne vaut.
 */
export function valeurParAnnee(table, annee) {
  for (const [cle, valeur] of Object.entries(table ?? {})) {
    const [, borne, an] = /^(?:(avant|depuis)_)?(\d{4})$/.exec(cle) ?? [];
    if (an === undefined) {
      continue;
    }
    const n = Number(an);
    if ((borne === "avant" && annee < n) || (borne === "depuis" && annee >= n)
        || (borne === undefined && annee === n)) {
      return Number(valeur);
    }
  }
  return null;
}

/** La bonification des enfants de la CCI de Paris (fiche `cci_paris_enfants`). */
export const BONIFICATION_CCI_PARIS = "enfants_cci_paris";
const FICHE_DES_ENFANTS_CCI_PARIS = "cci_paris_enfants";
const FICHE_DU_TITRE_CCI_PARIS = "cci_paris_droit_a_pension";

/**
 * Le titre de l'agent de la CCI de Paris pour une pension qui prend effet à
 * `effet` (AAAA-MM-JJ) : `{titreA, duree, servies, bonification,
 * bonificationDAge}`, `null` hors
 * d'une période qui porte la bonification de la chambre.
 *
 * Le titre A demande la durée de service de la génération (règlement de 1997,
 * article 1er A ; quinze ans avant 1998), que les bonifications d'âge et de
 * service de la mère réduisent d'un cinquième au plus (titre A, article 6) ;
 * la mère de trois enfants l'a aussi par la durée de son année d'effet ; les
 * autres agents relèvent du titre B, qui n'a « ni bonification ni
 * majoration » (titre B, article 3). La bonification d'âge, entière, avance
 * les soixante ans du titre A (lecture retenue, déclarée), sauf à la mère de
 * trois enfants sans la durée des mères en service effectif (« Toutefois »).
 * Durées en années.
 */
/**
 * La mère d'un enfant handicapé de la CCI de Paris, à qui la modification du
 * 21 juin 1999 étend « les dispositions spécifiques aux mères de trois
 * enfants » (titre A, article 3 ; `meres_d_un_enfant_handicape` de la fiche
 * `cci_paris_departs_anticipes`) : un enfant invalide à 80 % que la saisie
 * déclare, reconnu au plus tard à la date d'effet — dès sa naissance,
 * l'allocation d'éducation spéciale n'attendant pas le premier anniversaire.
 */
export function mereDUnEnfantHandicapeCciParis(moteur, carriere, effet) {
  if (carriere.sexe !== "F") {
    return false;
  }
  const departs = moteur.fichesDatees.versionAuxDates(
    "cci_paris_departs_anticipes", { "liquidation.date_effet": effet })?.parametres ?? {};
  if ((departs.meres_d_un_enfant_handicape ?? null) === null) {
    return false;
  }
  return carriere.naissancesDesEnfants.some(([enfant]) => {
    const depuis = chrono.invaliditeDeLEnfant(carriere.chronologie, enfant);
    return depuis !== null && depuis <= effet;
  });
}

export function titreDeLaCciParis(moteur, periode, carriere, effet) {
  if (!(periode.avantages_non_contributifs ?? []).includes(BONIFICATION_CCI_PARIS)) {
    return null;
  }
  const dates = { "liquidation.date_effet": effet, "enfant.naissance": effet };
  const droit = moteur.fichesDatees.versionAuxDates(FICHE_DU_TITRE_CCI_PARIS, dates)
    ?.parametres ?? {};
  const duree = valeurParAnnee(droit.duree_titre_a_par_generation, carriere.annee_naissance)
    ?? periode.services_ouverture_annees ?? null;
  if (duree === null) {
    return null;
  }
  const statuts = moteur.affiliations.codes
    .filter((code) => coordonner.regimesRoutes(moteur, [code]).has(periode.regime));
  const servies = carriere.dureeDeService(statuts, coordonner.borneCarriere(carriere));
  const nes = carriere.naissancesDesEnfants.map(([, jour]) => jour).filter((jour) => jour < effet);
  let trimestres = 0;
  for (const naissance of nes) {
    trimestres += moteur.majorationsEnfants.parEnfant(
      BONIFICATION_CCI_PARIS, carriere.sexe, naissance, effet, nes)?.services ?? 0;
  }
  const reduction = Number(moteur.fichesDatees.versionAuxDates(
    FICHE_DES_ENFANTS_CCI_PARIS, dates)?.parametres?.reduction_maximale_de_la_duree ?? 0);
  const bonification = Math.min(trimestres / 4, reduction * duree);
  // La mère de trois enfants a la durée du titre A de son année d'effet, en
  // service effectif (article 1er A ; article 6, « Toutefois »).
  const meres = valeurParAnnee(droit.duree_titre_a_meres_par_annee, Number(effet.slice(0, 4)));
  const mere = meres !== null && carriere.sexe === "F"
    && (nes.length >= 3 || mereDUnEnfantHandicapeCciParis(moteur, carriere, effet))
    && servies + 1e-9 >= meres;
  return {
    titreA: mere || servies + bonification + 1e-9 >= duree, duree, servies, bonification,
    // La bonification d'âge, entière, le cinquième ne bornant que la durée ;
    // aucune à la mère de trois enfants (ou d'un enfant handicapé) sans la
    // durée des mères en service effectif (article 6, « Toutefois »).
    bonificationDAge: (nes.length >= 3
      || mereDUnEnfantHandicapeCciParis(moteur, carriere, effet)) && !mere ? 0 : trimestres / 4,
  };
}

/**
 * Les trimestres civils d'une année que la durée d'assurance peut compter ;
 * l'année où l'exploitant agricole cesse, quatre, sauf dans les régimes
 * alignés que `membres` nomme (R. 173-3-2, II). Voir `plafond_de_l_annee` du
 * Python.
 */
export function plafondDeLAnnee(carriere, annee, membres = []) {
  if (annee < carriere.anneeLiquidation || (annee === carriere.anneeDeCessationAgricole
      && !membres.some((membre) => coordonner.REGIMES_ALIGNES.has(membre)))) {
    return 4;
  }
  const mois = carriere.age_liquidation !== null ? carriere.dateLiquidation.mois : 1;
  return trimestresCivils(mois - 1);
}

/**
 * Les trimestres des périodes assimilées de la carrière, année par année,
 * avant le plafond de l'année ; aucun dans une année dont un relevé déposé
 * porte les trimestres. Voir `trimestres_assimiles` du Python.
 */
export function trimestresAssimiles(moteur, carriere, assurance) {
  if (!carriere.chronologie) {
    return [];
  }
  const effet = dateDEffet(carriere);
  return [...trimestresDeLApprentissage(moteur, carriere, assurance, effet),
    ...trimestresDesPeriodes(moteur, carriere, effet)]
    .filter((a) => a.trimestres > 0 && !carriere.anneesDeclarees.has(a.annee));
}

/**
 * Les trimestres d'AVPF et d'AVA de la carrière, chaque année dans la place que laissent
 * les trimestres cotisés de `cotises(annee)` : ceux de tous les régimes au seuil de la
 * majoration, ceux du seul régime général à son calcul (`avpfDuRegime`, `liquider.js`).
 */
export function trimestresAvpf(carriere, cotises) {
  const anneeLiquidation = carriere.anneeLiquidation;
  const avpf = carriere.trimestresParAnnee(carriere.lignes.filter(
    (ligne) => ligne.revenu_avpf > 0 && ligne.annee <= anneeLiquidation));
  return [...avpf].reduce((somme, [annee, trimestres]) => somme + Math.min(trimestres,
    Math.max(0, carriere.plafondTrimestres(annee) - cotises(annee))), 0);
}

/** La fiche des trimestres que Mayotte attribue pour 1987 à 2002. */
export const FICHE_DES_TRIMESTRES_DE_MAYOTTE = "mayotte_trimestres_1987_2002";

/**
 * LES TRIMESTRES SUPPLÉMENTAIRES DE MAYOTTE (ordonnance n° 2002-411, article
 * 7-1 ; décret n° 2003-589, article 8-1) : l'incendie de 1993 a détruit les
 * archives de la caisse, et les pensions prenant effet depuis 2022 reçoivent,
 * pour 1987 à 2002, une part des trimestres que l'âge de l'assuré permettait et
 * que rien ne valide — ni emploi, ni période de `assimilees` —, d'autant plus
 * forte que sa durée de salariat depuis 2003 est complète. Ils ne portent pas la
 * durée totale, `duree`, au-delà de celle du taux plein. Rendus année par année,
 * de la plus récente à la plus ancienne, dans les trimestres libres.
 */
export function trimestresDeMayotteDAvant2003(moteur, carriere, assimilees, duree) {
  const effet = dateDEffet(carriere);
  const version = effet === null ? null
    : moteur.fichesDatees.version(FICHE_DES_TRIMESTRES_DE_MAYOTTE, effet);
  if (version === null || !version.parametres.existe) {
    return [];
  }
  const regle = version.parametres;
  const [debut, fin] = regle.periode;
  const depart = carriere.anneeLiquidation;
  const duSalarie = carriere.lignes.filter(
    ({ affiliation, annee }) => regle.statuts.includes(affiliation) && annee <= depart);
  // Avant 2003, l'« exercice d'une activité salariée » : ni la maladie, ni le
  // chômage. Depuis, une « durée d'assurance », qui les compte.
  const travailles = carriere.trimestresCumules(duSalarie.filter(
    ({ annee, type_periode: nature }) => annee >= debut && annee <= fin
      && (nature ?? "emploi") === "emploi"));
  if (carriere.annee_naissance >= regle.nes_avant
      || travailles < regle.trimestres_de_salariat) {
    return [];
  }
  const maximum = 4 * (depart - fin - 1) + plafondDeLAnnee(carriere, depart);
  const valides = carriere.trimestresCumules(duSalarie.filter(({ annee }) => annee > fin));
  const part = regle.parts.find(({ des }) => 100 * valides >= des * maximum)?.part ?? 0;
  const libres = [];
  for (let annee = fin; annee >= debut; annee -= 1) {
    const occupes = assimilees.filter((a) => a.annee === annee).reduce(
      (somme, a) => somme + a.trimestres,
      carriere.trimestresParAnnee(carriere.lignesDe(annee)).get(annee) ?? 0);
    libres.push([annee, Math.max(0, 4 - occupes)]);
  }
  const manquants = valeurParAnnee(regle.trimestres_retenus, carriere.annee_naissance)
    - libres.reduce((somme, [, libre]) => somme + 4 - libre, 0);
  const periode = periodeDeLiquidation(
    moteur.catalogue.obtenir(regle.regime), carriere.dateLiquidation);
  let reste = Math.min(Math.floor((part * manquants) / 100),
    dureeRequise(moteur, periode, carriere)[0] - duree);
  const resultat = [];
  for (const [annee, libre] of libres) {
    const trimestres = Math.min(libre, reste);
    if (trimestres > 0) {
      resultat.push(new TrimestresAssimiles({
        motif: FICHE_DES_TRIMESTRES_DE_MAYOTTE, regime: regle.regime, annee,
        fiche: FICHE_DES_TRIMESTRES_DE_MAYOTTE, version: version.id, texte: version.texte,
        trimestres, fiabilite: fiabiliteDepuisTexte(regle.fiabilite),
      }));
      reste -= trimestres;
    }
  }
  return resultat;
}

/**
 * Le premier jour d'une période où la fiche ouvre un droit, et la version qui
 * l'ouvre ; `null` quand rien ne l'ouvre avant `fin`. Voir `version_ouverte`
 * du Python.
 */
export function versionOuverte(moteur, fiche, motif, debut, fin, effet) {
  let jour = debut;
  while (jour < fin) {
    const version = moteur.fichesDatees.versionAuxDates(fiche,
      { "periode.debut": isoDuJour(jour), "liquidation.date_effet": effet });
    if (version !== null && version.parametres.existe) {
      const parametres = version.parametres;
      if (!DECOMPTES_DES_ASSIMILEES.includes(parametres.decompte)) {
        throw new Error(`${fiche}.${version.id} : décompte inconnu, `
          + `'${parametres.decompte}'`);
      }
      if (motif === null || (parametres.motifs ?? []).includes(motif)) {
        return [jour, version];
      }
    }
    jour = premierJanvier(anneeDuJour(jour) + 1);
  }
  return null;
}

/** Le régime qui valide une période assimilée. Voir `_regime_de` du Python. */
function regimeDe(moteur, parametres, annee, assurance) {
  const connus = (parametres.regimes ?? []).filter((code) => moteur.catalogue.contient(code));
  return connus.find((code) => (assurance.get(code)?.get(annee) ?? 0) > 0)
    ?? (connus.length > 0 ? connus[0] : null);
}

/**
 * Les trimestres d'un contrat d'apprentissage, année par année (D. 373-3), en
 * jours depuis 1970, `fin` exclue. Voir `trimestres_du_contrat` du Python.
 */
export function trimestresDuContrat(debut, fin) {
  let moisEntiers = 0;
  let jours = 0;
  let jour = debut;
  while (jour < fin) {
    const suivant = moisSuivant(jour);
    if (quantiemeDuJour(jour) === 1 && suivant <= fin) {
      moisEntiers += 1;
    } else {
      jours += Math.min(suivant, fin) - jour;
    }
    jour = suivant;
  }
  const total = Math.floor((moisEntiers + Math.floor(jours / JOURS_PAR_MOIS_DE_CONTRAT)) / 3);
  const parAnnee = new Map();
  let trimestre = quantiemeDuJour(debut) === 1 && moisDuJour(debut) % 3 === 1
    ? debut : trimestreSuivant(debut);
  let entiers = 0;
  while (trimestreSuivant(trimestre) <= fin) {
    const annee = anneeDuJour(trimestre);
    parAnnee.set(annee, (parAnnee.get(annee) ?? 0) + 1);
    entiers += 1;
    trimestre = trimestreSuivant(trimestre);
  }
  const reste = total - entiers;
  if (reste > 0) {
    const derniere = anneeDuJour(fin - 1);
    parAnnee.set(derniere, (parAnnee.get(derniere) ?? 0) + reste);
  }
  return parAnnee;
}

/** Les contrats d'apprentissage de la carrière. Voir `_contrats` du Python. */
export function contrats(carriere) {
  const liste = [];
  for (const periode of chrono.periodes(carriere.chronologie, carriere.personne)) {
    if (periode.sorte !== chrono.EMPLOI || !periode.attributs.apprentissage) {
      continue;
    }
    const debut = jourDe(periode.debut);
    const fin = jourDe(periode.fin);
    if (liste.length > 0 && liste[liste.length - 1][1] === debut) {
      liste[liste.length - 1][1] = fin;
    } else {
      liste.push([debut, fin]);
    }
  }
  return liste.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
}

/**
 * Le complément de l'apprentissage, année par année : les trimestres du contrat
 * moins ceux que l'année a déjà validés dans son régime (D. 373-4). Voir
 * `trimestres_de_l_apprentissage` du Python.
 */
export function trimestresDeLApprentissage(moteur, carriere, assurance, effet) {
  const resultat = [];
  const finDeCarriere = jourDe(effet);
  for (const [debut, finDuContrat] of contrats(carriere)) {
    const fin = Math.min(finDuContrat, finDeCarriere);
    const ouverte = versionOuverte(moteur, FICHE_DE_L_APPRENTISSAGE, null, debut, fin, effet);
    if (ouverte === null) {
      continue;
    }
    const [ouverture, version] = ouverte;
    const parametres = version.parametres;
    const parAnnee = [...trimestresDuContrat(ouverture, fin)].sort((a, b) => a[0] - b[0]);
    for (const [annee, duContrat] of parAnnee) {
      const regime = regimeDe(moteur, parametres, annee, assurance);
      if (regime === null) {
        continue;
      }
      const valides = assurance.get(regime)?.get(annee) ?? 0;
      resultat.push(new TrimestresAssimiles({
        motif: FICHE_DE_L_APPRENTISSAGE, regime, annee, fiche: FICHE_DE_L_APPRENTISSAGE,
        version: version.id, texte: version.texte, trimestres: Math.max(0, duContrat - valides),
        fiabilite: fiabiliteDepuisTexte(parametres.fiabilite),
      }));
    }
  }
  return resultat;
}

/**
 * Les jours d'une période, année civile par année civile, `fin` exclue ; ou
 * `jours`, répartis au prorata, sans fraction. Voir `jours_par_annee` du
 * Python.
 */
export function joursParAnnee(debut, fin, jours = null) {
  const calendrier = new Map();
  let jour = debut;
  while (jour < fin) {
    const suivant = Math.min(premierJanvier(anneeDuJour(jour) + 1), fin);
    calendrier.set(anneeDuJour(jour), suivant - jour);
    jour = suivant;
  }
  if (jours === null || jours === undefined) {
    return calendrier;
  }
  const total = [...calendrier.values()].reduce((somme, n) => somme + n, 0);
  const reparti = new Map();
  let cumul = 0;
  let donnes = 0;
  for (const [annee, nombre] of calendrier) {
    cumul += nombre;
    const part = Math.floor((jours * cumul) / total) - donnes;
    reparti.set(annee, part);
    donnes += part;
  }
  return reparti;
}

/** Le jour anniversaire de cet âge. Voir `_anniversaire` du Python. */
function anniversaire(carriere, age) {
  const texte = chrono.naissance(carriere.chronologie, carriere.personne).debut;
  const annee = Number(texte.slice(0, 4)) + age;
  const mois = Number(texte.slice(5, 7));
  const quantieme = Number(texte.slice(8, 10));
  if (mois === 2 && quantieme === 29 && !(annee % 4 === 0 && (annee % 100 !== 0
    || annee % 400 === 0))) {
    return versJour(annee, 3, 1);
  }
  return versJour(annee, mois, quantieme);
}

/**
 * Les trimestres des périodes assimilées que la personne déclare : les jours
 * dans l'année, par fiche et par année ; les périodes continues des sportifs,
 * tranche par tranche. Voir `trimestres_des_periodes` du Python.
 */
export function trimestresDesPeriodes(moteur, carriere, effet) {
  const finDeCarriere = jourDe(effet);
  const joursCumules = new Map();
  const continues = new Map();
  const sportifs = new Map();
  const cumuler = (table, fiche, annee, motif, version, nombre) => {
    const cle = `${fiche}|${annee}`;
    if (!table.has(cle)) {
      table.set(cle, [fiche, annee, motif, version, 0]);
    }
    table.get(cle)[4] += nombre;
  };
  for (const periode of chrono.periodesAssimilees(carriere.chronologie, carriere.personne)) {
    const attributs = periode.attributs;
    const motif = attributs.motif;
    const fiche = FICHES_DES_ASSIMILEES[motif];
    const debut = jourDe(periode.debut);
    const finDeclaree = jourDe(periode.fin);
    const fin = Math.min(finDeclaree, finDeCarriere);
    const ouverte = versionOuverte(moteur, fiche, motif, debut, fin, effet);
    if (ouverte === null) {
      continue;
    }
    let [ouverture, version] = ouverte;
    const parametres = version.parametres;
    const parTranche = Math.trunc(parametres.jours_par_trimestre);
    if (parametres.decompte === "jours_dans_l_annee") {
      let jours = attributs.jours ?? null;
      if (jours !== null) {
        jours = Math.floor((jours * (fin - ouverture)) / (finDeclaree - debut));
      }
      for (const [annee, nombre] of joursParAnnee(ouverture, fin, jours)) {
        cumuler(joursCumules, fiche, annee, motif, version, nombre);
      }
      continue;
    }
    if (parametres.decompte === "periodes_continues") {
      ouverture = Math.max(ouverture, anniversaire(carriere, Math.trunc(parametres.age_minimum)));
      const plafond = Math.trunc(parametres.plafond_trimestres);
      let tranche = ouverture;
      while (tranche + parTranche <= fin && (sportifs.get(fiche) ?? 0) < plafond) {
        const finTranche = tranche + parTranche;
        let annee = null;
        for (const [candidate, nombre] of joursParAnnee(tranche, finTranche)) {
          if (annee === null || nombre > annee[1]) {
            annee = [candidate, nombre];
          }
        }
        tranche = finTranche;
        const revenus = carriere.lignesDe(annee[0])
          .reduce((somme, ligne) => somme + ligne.revenu, 0);
        if (revenus > parametres.ressources_maximum_en_plafonds
          * moteur.macro.plafond_securite_sociale.valeur(annee[0])) {
          continue;
        }
        sportifs.set(fiche, (sportifs.get(fiche) ?? 0) + 1);
        cumuler(continues, fiche, annee[0], motif, version, 1);
      }
      continue;
    }
    throw new Error(`${fiche}.${version.id} : la fiche d'une période assimilée `
      + "ne compte pas la durée d'un contrat");
  }
  const resultat = [];
  for (const [table, enJours] of [[joursCumules, true], [continues, false]]) {
    for (const [fiche, annee, motif, version, nombre] of table.values()) {
      const parametres = version.parametres;
      const regime = regimeDe(moteur, parametres, annee, new Map());
      if (regime === null) {
        continue;
      }
      resultat.push(new TrimestresAssimiles({
        motif, regime, annee, fiche, version: version.id, texte: version.texte,
        trimestres: enJours ? Math.floor(nombre / Math.trunc(parametres.jours_par_trimestre))
          : nombre,
        fiabilite: fiabiliteDepuisTexte(parametres.fiabilite),
      }));
    }
  }
  return resultat;
}

/**
 * La version de la fiche du décompte qui vaut à la date d'effet — son
 * identifiant et ses paramètres —, `null` quand elle ne compte pas au jour.
 * Un paramètre que le moteur ne connaît pas l'arrête. Voir
 * `decompte_des_services` du Python.
 */
export function decompteDesServices(moteur, carriere, anneeLiquidation,
  fiche = FICHE_DU_DECOMPTE) {
  const mois = carriere.age_liquidation !== null ? carriere.dateLiquidation.mois : 1;
  const version = moteur.fichesDatees.version(fiche,
    `${String(anneeLiquidation).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`);
  if (version === null || !version.parametres.existe) {
    return null;
  }
  const parametres = version.parametres;
  for (const propres of [{}, ...Object.values(parametres.par_regime ?? {})]) {
    const { unite_jours: unite, seuil_jours: seuil } = { ...parametres, ...propres };
    if (!(Number.isInteger(unite) && unite > 0 && seuil > 0 && seuil <= unite)) {
      throw new Error(`${fiche}.${version.id} : unité ${unite}, seuil ${seuil}`);
    }
  }
  const reduits = parametres.services_reduits;
  if (reduits !== undefined && reduits !== null && !(
    Array.isArray(reduits.part) && reduits.part.length === 2
    && Array.isArray(reduits.reduction_par_les_bonifications)
    && reduits.reduction_par_les_bonifications.length === 2
    && reduits.anciennete_active_annees > 0 && reduits.anciennete_sedentaire_annees > 0
    && parametres.pension_proportionnelle?.maximum_trimestres > 0)) {
    throw new Error(`${fiche}.${version.id} : services réduits illisibles, `
      + `${JSON.stringify(reduits)}`);
  }
  return { id: version.id, parametres };
}

/**
 * Ce que la durée au jour change à la durée tous régimes, année par année ;
 * rien si ce décompte ne tient pas la durée au jour. Une année en vaut quatre
 * trimestres au plus, et celle du départ les mois, au jour eux aussi, de
 * l'activité qui en couvre le plus : la règle des trimestres entiers
 * (`Carriere.plafondTrimestres`), que deux métiers à la fois n'allongent pas.
 */
function ecartDesAnneesAuJour(carriere, decompte, jours, autres) {
  if (decompte === null || !decompte.parametres.duree_au_jour) {
    return 0.0;
  }
  let ecart = 0.0;
  for (const annee of [...jours.keys()].sort((a, b) => a - b)) {
    const lignes = carriere.lignesDe(annee);
    const plafond = Math.max(carriere.plafondTrimestres(annee), carriere.moisCouverts(annee) / 3.0);
    const entiers = carriere.trimestresParAnnee(lignes).get(annee) ?? 0;
    ecart += Math.min(plafond,
      (autres.get(annee) ?? 0) + jours.get(annee) / JOURS_PAR_TRIMESTRE) - entiers;
  }
  return ecart;
}

/**
 * Les jours de services qu'une ligne compte, l'année de trois cent soixante
 * jours : ses mois, coupés au départ, de trente jours chacun ; sur un relevé,
 * les trimestres qu'il porte, à quatre-vingt-dix jours, sans dépasser ces mois.
 * Voir `jours_de_la_ligne` du Python.
 */
export function joursDeLaLigne(carriere, ligne) {
  const part = carriere.partRetenueLigne(ligne);
  if (part <= 0) {
    return 0;
  }
  let jours = Math.round(part * 12) * JOURS_PAR_MOIS;
  if (ligne.jours_de_services !== null && ligne.jours_de_services !== undefined) {
    jours = Math.min(jours, ligne.jours_de_services);
  }
  return jours;
}

/**
 * Le décompte final des trimestres liquidables, en trimestres : les jours de
 * services par unités entières, la fraction d'au moins `seuil_jours` comptée
 * pour une unité, la fraction plus courte négligée (R. 26). Voir
 * `arrondir_les_services` du Python.
 */
export function arrondirLesServices(jours, parametres) {
  const unite = parametres.unite_jours;
  const seuil = parametres.seuil_jours;
  let entieres = Math.floor((jours + EPSILON_JOURS) / unite);
  if (jours - entieres * unite + EPSILON_JOURS >= seuil) {
    entieres += 1;
  }
  return Math.floor(entieres * unite / JOURS_PAR_TRIMESTRE);
}

/**
 * Les annuités du code de 1948, en trimestres : la pension d'ancienneté ou
 * proportionnelle (loi n° 48-1450, art. 6, I et III), et ses services
 * liquidables, les uns comptés entiers, les autres aux cinq sixièmes, puis
 * arrondis au semestre (art. 16, I et II) ; null quand la version du décompte
 * ne réduit aucun service (`services_reduits`).
 *
 * L'agent de la catégorie B — `categorieB()`, que la carrière ouvre par la
 * dérogation de l'âge, n'est demandé qu'ici — a droit à pension d'ancienneté
 * après vingt-cinq ans : ses services actifs comptent entiers, et ses services
 * sédentaires aussi quand ils « complètent les vingt-cinq premières années »,
 * les autres aux cinq sixièmes. L'autre a droit après trente ans : ses services
 * sédentaires comptent aux cinq sixièmes, et ses services actifs aussi quand ils
 * « constituent ou complètent les trente premières années », les autres
 * entiers. « Compléter » se lit en durée, non dans l'ordre des années : les
 * services de l'autre sorte d'abord, puis ceux-ci jusqu'au seuil. Les
 * bonifications suivent la catégorie de l'agent : entières en B, aux cinq
 * sixièmes sinon ; elles entrent à la durée de la pension d'ancienneté sans la
 * réduire de plus d'un cinquième (art. 8, III). Le droit se mesure aux
 * services de `servicesDuDroit`, collectivités comprises, quand ils passent ceux
 * que la pension liquide. `decompte`, la version du décompte qui compte : celle
 * de la date d'effet par défaut, celle du code de 1948 pour la pension que
 * l'article 5 de la loi n° 64-1339 liquide d'abord à ce code.
 */
export function servicesDuCodeDe1948(moteur, durees, membres, categorieB,
  servicesDuDroit = () => 0.0, decompte = durees.decompteDe(membres)) {
  const reduits = decompte === null ? null : (decompte.parametres.services_reduits ?? null);
  if (reduits === null) {
    return null;
  }
  const b = categorieB();
  const [numerateur, denominateur] = reduits.part;
  const part = numerateur / denominateur;
  const requises = (b ? reduits.anciennete_active_annees
    : reduits.anciennete_sedentaire_annees) * JOURS_PAR_AN;
  const [reductionN, reductionD] = reduits.reduction_par_les_bonifications;
  const classements = moteur.affiliations.classementsActifs;
  const totaux = new Map();
  for (const membre of membres) {
    for (const [annee, jours] of durees.joursDe(membres).services.get(membre) ?? []) {
      totaux.set(annee, (totaux.get(annee) ?? 0.0) + jours);
    }
  }
  const actifsParAnnee = new Map();
  for (const ligne of durees.carriere.lignes) {
    if (ligne.services_fonction_publique && classements[ligne.affiliation] !== undefined
        && totaux.has(ligne.annee)
        && membres.some((m) => coordonner.regimesRoutes(moteur, [ligne.affiliation]).has(m))) {
      const jours = joursDeLaLigne(durees.carriere, ligne);
      actifsParAnnee.set(ligne.annee, (actifsParAnnee.get(ligne.annee) ?? 0.0)
        + (ligne.quotite >= 1.0 ? jours : jours * ligne.quotite));
    }
  }
  let effectifs = 0.0;
  let actifs = 0.0;
  for (const [annee, jours] of totaux) {
    const total = Math.min(JOURS_PAR_AN, jours);
    effectifs += total;
    actifs += Math.min(total, actifsParAnnee.get(annee) ?? 0.0);
  }
  const sedentaires = effectifs - actifs;
  let liquidables;
  if (b) {
    const entiers = Math.min(sedentaires, Math.max(0.0, requises - actifs));
    liquidables = actifs + entiers + (sedentaires - entiers) * part;
  } else {
    const reduitsActifs = Math.min(actifs, Math.max(0.0, requises - sedentaires));
    liquidables = (sedentaires + reduitsActifs) * part + (actifs - reduitsActifs);
  }
  let bonifications = 0;
  for (const membre of membres) {
    bonifications += durees.horsAnnee.services.get(membre) ?? 0;
  }
  const joursBonifies = bonifications * JOURS_PAR_TRIMESTRE;
  // Le droit compte aussi les services que la pension ne liquide pas (art. 8,
  // I, 5°, et 11, I) : `servicesDuDroit`, en années.
  const duDroit = Math.max(effectifs, servicesDuDroit() * JOURS_PAR_AN);
  const anciennete = duDroit + Math.min(joursBonifies, requises * reductionN / reductionD)
    + EPSILON_JOURS >= requises;
  const trimestres = arrondirLesServices(
    liquidables + joursBonifies * (b ? 1.0 : part), decompte.parametres);
  const maximum = decompte.parametres.pension_proportionnelle.maximum_trimestres;
  return {
    trimestres: anciennete ? trimestres : Math.min(trimestres, maximum),
    proportionnelle: !anciennete,
  };
}

/**
 * La version de cette fiche à la date d'effet, `[[fiche, version]]`, et la même, écrite pour la
 * pension militaire que l'État sert à part, à qui en a une (`avecLaPensionMilitaireAPart`) : son
 * cinquième du temps de service n'est pas celui de l'emploi civil. Vide quand rien n'existe.
 */
function regleDesEmplois(moteur, carriere, fiche, dateEffet) {
  const version = moteur.fichesDatees.version(fiche, dateEffet);
  if (version === null || !version.parametres.existe) {
    return [];
  }
  const aPart = carriere.lignes.some(({ affiliation }) => estAPart(affiliation))
    ? reglePourLaPensionMilitaire(version.parametres) : null;
  return [[fiche, version],
    ...(aPart === null ? [] : [[fiche, { ...version, parametres: aPart }]])];
}

/** Le mois où ce régime liquide : celui de la carrière, ou le sien quand il a liquidé avant. */
function dateDuRegime(carriere, regime, date) {
  const servie = carriere.datesDesPensions.get(regime);
  return servie !== undefined && servie.rang < date.rang ? servie : date;
}

/**
 * Ce que les emplois classés de la carrière ajoutent, chacun lu au mois où son régime liquide
 * (`dateDuRegime`) : la pension servie avant celle que l'on calcule ne se refait pas sous les
 * règles du jour, et la suivante compte la bonification que celle-là compte.
 */
export function trimestresDesEmplois(moteur, carriere, anneeLiquidation) {
  const date = new DateMois(anneeLiquidation,
    carriere.age_liquidation !== null ? carriere.dateLiquidation.mois : 1);
  const mois = new Map([...carriere.datesDesPensions.keys()]
    .map((regime) => dateDuRegime(carriere, regime, date)).map((quand) => [quand.rang, quand]));
  return [...mois.set(date.rang, date).values()].flatMap((quand) => trimestresDesEmploisDuMois(
    moteur, quand === date ? carriere : carriere.liquideeAu(quand), quand)
    .filter(({ regime }) => dateDuRegime(carriere, regime, date).rang === quand.rang));
}

/**
 * Les mêmes pour les régimes qui liquident ce mois-ci, une fiche après l'autre
 * (`FICHES_DES_EMPLOIS`), chacune lue à la date d'effet de la pension ; une
 * version qui borne le cumul ne garde de son effet en durée que ce que les fiches
 * qui la précèdent lui laissent. Voir `trimestres_des_emplois` du Python.
 */
function trimestresDesEmploisDuMois(moteur, carriere, date) {
  // La limite du cumul est celle d'une pension (décret n° 2003-1306, article 15, IV).
  const reunis = coordonner.regimesInterpenetres(moteur, carriere);
  const emplois = [];
  for (const [nom, version] of FICHES_DES_EMPLOIS.flatMap(
    (fiche) => regleDesEmplois(moteur, carriere, fiche, premierJour(date)))) {
    let emploi = trimestresDUnEmploi(moteur, carriere, nom, version);
    if (emploi === null) {
      continue;
    }
    const cumul = version.parametres.cumul_maximum_trimestres;
    if (cumul !== null && cumul !== undefined) {
      // Une bonification y porte ses services et sa durée, une majoration sa
      // seule majoration : l'un ou l'autre se borne.
      const { regime } = emploi;
      const reste = Math.max(0, Math.trunc(cumul) - emplois
        .filter((e) => e.regime === regime || (reunis.has(e.regime) && reunis.has(regime)))
        .reduce((somme, e) => somme + e.duree + e.majoration, 0));
      emploi = new TrimestresEmploi({
        ...emploi,
        services: Math.min(emploi.services, reste),
        duree: Math.min(emploi.duree, reste),
        majoration: Math.min(emploi.majoration, reste),
      });
      if (!(emploi.services || emploi.majoration)) {
        continue;
      }
    }
    emplois.push(emploi);
  }
  return emplois;
}

/**
 * La pension de cet agent de la RATP tient-elle à ce que le calcul le suppose aux ateliers, seconde
 * partie du tableau A, dont lui seul sait s'il est (présomption `atelier_du_tableau_a`) ?
 */
export function supposeAuxAteliers(moteur, carriere) {
  const version = moteur.fichesDatees.version(FICHE_DES_EMPLOIS_DE_LA_RATP, dateDEffet(carriere));
  if (!version?.parametres.existe) {
    return false;
  }
  const { emplois_bonifies: { tableau_a: _ateliers, ...autres } } = version.parametres;
  const bonifies = (emplois) => trimestresDUnEmploi(moteur, carriere, FICHE_DES_EMPLOIS_DE_LA_RATP, {
    ...version, parametres: { ...version.parametres, emplois_bonifies: emplois } })?.services ?? 0;
  return bonifies(version.parametres.emplois_bonifies) > bonifies(autres);
}

/**
 * Ce qu'un emploi classé ouvre, ou null s'il n'ouvre rien : une BONIFICATION,
 * fraction du temps servi dans les statuts qui l'ouvrent, jusqu'à leur limite d'âge si la
 * version le dit (`avant_la_limite_d_age`), sous son plafond,
 * diminuée des services accomplis au-delà de l'âge qui la réduit, comptés au
 * mois — d'une annuité par année entière pour le militaire —, nulle au-delà de
 * l'âge qui la supprime, aux services et à la durée ; ou une MAJORATION,
 * fraction des services effectifs de la fonction publique civile, à la seule
 * durée de la décote. `motif` ne retient, des services, que les périodes de ce
 * motif : le service national ; `services_classes`, que ceux que leur classement
 * bonifie (`bonificationDesServicesClasses`) ; `emplois_bonifies`, que ceux de ces
 * emplois de la SNCF et de la RATP, faits avant le mois de rang `avant`
 * (`anneesBonifiees`). En trimestres, un demi-trimestre
 * et plus comptant pour un, sauf `au_decompte_final`, qui garde la fraction :
 * l'arrondi du règlement la joint aux services (`servicesDesEmplois`). Voir
 * `trimestres_d_un_emploi` du Python.
 */
export function trimestresDUnEmploi(moteur, carriere, fiche, version, avant = Infinity) {
  const parametres = version.parametres;
  const nature = parametres.nature;
  if (!NATURES_DES_EMPLOIS.includes(nature)) {
    throw new Error(`${fiche}.${version.id} : nature inconnue, ${JSON.stringify(nature)}`);
  }
  const condition = parametres.condition;
  if (!CONDITIONS_DES_EMPLOIS.includes(condition)) {
    throw new Error(`${fiche}.${version.id} : condition inconnue, ${JSON.stringify(condition)}`);
  }
  const regime = parametres.regime;
  const { statuts } = parametres;
  if (!moteur.catalogue.contient(regime)
      || !coordonner.regimesRoutes(moteur, statuts).has(regime)) {
    return null;
  }
  const borne = coordonner.borneCarriere(carriere);
  const servies = carriere.dureeDeService(statuts, borne);
  // Sans droit à pension, rien à bonifier : l'agent est rétabli au régime général.
  if (servies <= 0 || coordonner.droitAPension(moteur, regime, carriere,
    carriere.anneeLiquidation)?.pension === false) {
    return null;
  }
  const ouverte = conditionDUnEmploi(moteur, carriere, condition, parametres, servies);
  if (ouverte === null) {
    return null;
  }
  const fiabilite = Math.min(fiabiliteDepuisTexte(parametres.fiabilite), ouverte);
  const bonification = nature === "bonification";
  let annees;
  if (parametres.services_classes) {
    annees = bonificationDesServicesClasses(carriere, statuts, borne, parametres.services_classes);
  } else if (parametres.emplois_bonifies) {
    annees = anneesBonifiees(moteur, regime, carriere, parametres.emplois_bonifies, avant);
  } else {
    const base = parametres.avant_la_limite_d_age
      ? servicesAvantLaLimite(moteur, carriere, statuts, borne)
      : carriere.dureeDeService(
        bonification ? statuts : [...parametres.services_comptes], borne, parametres.motif ?? null);
    const [numerateur, denominateur = 1] = [parametres.fraction].flat();
    annees = base * numerateur / denominateur;
  }
  if (parametres.plafond_trimestres !== null && parametres.plafond_trimestres !== undefined) {
    annees = Math.min(annees, Math.trunc(parametres.plafond_trimestres) / 4);
  }
  let fiabiliteLue = fiabilite;
  if (parametres.age_de_suppression !== null && parametres.age_de_suppression !== undefined) {
    const [age, lue] = ageDeSuppression(moteur, carriere, fiche, version);
    if (servicesAuDela(carriere, statuts, age, borne, servies) > EPSILON_ANNEES) {
      return null;
    }
    fiabiliteLue = Math.min(fiabiliteLue, lue);
  }
  if (parametres.age_de_reduction !== null && parametres.age_de_reduction !== undefined) {
    const auDela = servicesAuDela(carriere, statuts, Number(parametres.age_de_reduction),
      borne, servies);
    annees -= parametres.reduction_par_annee_entiere
      ? Math.floor(auDela + EPSILON_ANNEES) : auDela;
  }
  const exacts = Math.max(0, annees * 4);
  const trimestres = parametres.au_decompte_final ? exacts : enTrimestres(exacts);
  if (trimestres <= 0) {
    return null;
  }
  return new TrimestresEmploi({
    regime, fiche, version: version.id, texte: version.texte,
    services: bonification ? trimestres : 0,
    duree: bonification ? trimestres : 0,
    majoration: bonification ? 0 : trimestres,
    auDelaDuMaximum: Boolean(parametres.au_dela_du_maximum),
    auMinimumGaranti: Boolean(parametres.au_minimum_garanti), fiabilite: fiabiliteLue,
  });
}

/**
 * Les années que des services CLASSÉS ajoutent aux services civils, classement
 * après classement, chacun pour sa `fraction` : celles que l'agent déclare au
 * `titre` du classement, ou, s'il n'en dit rien, celles que la fiche lui
 * présume, `presumees`, moins celles déjà comptées. Un service n'a qu'un
 * classement : l'agent n'en a jamais plus de classés que de travaillés, à leur
 * quotité, ses congés de maladie, de maternité et d'accident compris, non le
 * congé parental, sans « services effectifs » (annexe 3, article 5, I). Son
 * service national a sa propre fiche.
 */
function bonificationDesServicesClasses(carriere, statuts, borne, classements) {
  const travailles = carriere.tranchesDeService((statut) => statuts.includes(statut), borne)
    .filter(({ motif }) => !motif)
    .reduce((somme, { mois, quotite }) => somme + mois * quotite / MOIS_PAR_AN, 0);
  const enConge = carriere.lignes.filter((ligne) => !ligne.cotise
    && coordonner.CONGES_EN_ACTIVITE.has(ligne.type_periode)
    && statuts.includes(ligne.affiliation) && (borne === null || ligne.annee <= borne))
    .reduce((somme, { partDeServices }) => somme + partDeServices, 0);
  const servis = travailles + enConge;
  let comptes = 0;
  let annees = 0;
  for (const { titre, fraction: [numerateur, denominateur], presumees } of classements) {
    const siens = carriere.anneesAuTitre(titre) ?? Math.max(0, presumees - comptes);
    const retenus = Math.min(siens, servis - comptes);
    comptes += retenus;
    annees += retenus * numerateur / denominateur;
  }
  return annees;
}

/**
 * Les années servies dans ces statuts au-delà de cet âge, `servies` étant celles
 * de toute la carrière : depuis le premier mois vécu entier à cet âge, au mois
 * près. Voir `services_au_dela` du Python.
 */
export function servicesAuDela(carriere, statuts, age, borne, servies) {
  const avant = carriere.dureeDeServiceAvant(statuts, carriere.dateDeLAge(age), borne);
  return Math.max(0, servies - avant);
}

/**
 * Les années servies dans ces statuts avant leur limite d'âge, que ses reculs n'étendent pas :
 * « les services accomplis au-delà de la limite d'âge ne sont pas pris en compte pour le calcul de
 * la bonification » (loi n° 96-452, article 24, II).
 */
function servicesAvantLaLimite(moteur, carriere, statuts, borne) {
  const derniere = carriere.lignes.findLast(({ affiliation, annee }) =>
    statuts.includes(affiliation) && (borne === null || annee <= borne));
  const limite = limiteAge.limiteDeLaLigne(moteur, carriere, derniere);
  return carriere.dureeDeServiceAvant(statuts, carriere.dateDeLAge(limite), borne);
}

/**
 * L'âge au-delà duquel la version supprime la bonification, et la fiabilité de
 * sa lecture : écrit en années, ou l'âge légal de l'assuré (`AGE_LEGAL`).
 * Voir `age_de_suppression` du Python.
 */
export function ageDeSuppression(moteur, carriere, fiche, version) {
  const parametres = version.parametres;
  const age = parametres.age_de_suppression;
  if (age === AGE_LEGAL) {
    const legal = ageLegalDeLAssure(moteur, carriere);
    if (legal === null) {
      throw new Error(`${fiche}.${version.id} : pas d'âge légal pour la génération `
        + `${carriere.generation}`);
    }
    return legal;
  }
  if (typeof age !== "number") {
    throw new Error(`${fiche}.${version.id} : âge de suppression inconnu, ${JSON.stringify(age)}`);
  }
  return [age, fiabiliteDepuisTexte(parametres.fiabilite)];
}

/** La fiche des services que l'âge anticipé et l'âge minoré demandent, et de qui. */
export const FICHE_DES_SERVICES_CLASSES = "services_des_emplois_classes";

/** Ses paramètres, pour une pension prenant effet à cette date. */
export function reglesDesServicesClasses(moteur, effet) {
  return versionDesServicesClasses(moteur, effet).parametres;
}

/** Le premier mois de la version qui vaut à cette date ; null sans borne. */
export function debutDesServicesClasses(moteur, effet) {
  const [debut] = versionDesServicesClasses(moteur, effet).bornes["liquidation.date_effet"];
  return debut === null ? null : premierMoisDepuis(debut);
}

/**
 * L'âge minoré de la génération, ou celui que ces règles opposent à ce statut par `paliers`, au
 * mois de sa radiation des cadres : au surveillant de prison, cinq ans avant sa limite d'âge de
 * l'année, de 1996 à 1999 (loi n° 96-452, article 24, II et III). Radié avant le premier, il n'en a
 * pas : `Infinity`.
 */
export function ageMinore({ age_minore: minores }, { classement, ageOuverture }, statut, radiation) {
  const paliers = minores[classement]?.paliers?.[statut];
  return paliers === undefined ? ageOuverture : Math.max(ageOuverture,
    paliers.findLast(({ depuis }) => depuis <= premierJour(radiation))?.age ?? Infinity);
}

function versionDesServicesClasses(moteur, effet) {
  return moteur.fichesDatees.version(FICHE_DES_SERVICES_CLASSES, effet ?? SANS_DATE_D_EFFET);
}

/**
 * Les emplois dont la pension de ce régime compte les services pour actifs, sous ces
 * règles de la fiche, super-actifs compris : les classés des régimes qu'elle lui nomme,
 * et ses seuls siens au régime qu'elle ne nomme pas, celui des chemins de fer secondaires.
 */
export function statutsActifs(moteur, { services_actifs: actifs }, regime) {
  return coordonner.statutsRoutesVers(moteur, actifs[regime] ?? [regime],
    Object.keys(moteur.affiliations.classementsActifs));
}

/**
 * Les années de services classés qu'exige l'âge anticipé ou minoré : `base`,
 * la durée d'avant la loi du 9 novembre 2010, relevée selon l'année où
 * `statuts` l'ont atteinte (décret n° 2011-2103, article 6), ou au plus tard
 * l'année `au`, « déduction faite […] de la durée des services militaires
 * obligatoires » là où la fiche le dit.
 */
export function servicesActifsRequis(moteur, carriere, classement, statuts, base, au = Infinity) {
  const { services_militaires_obligatoires: avecLAppel } = reglesDesServicesClasses(
    moteur, dateDEffet(carriere));
  const appel = avecLAppel.includes(classement) ? anneesDeServiceMilitaire(carriere) : 0;
  const atteinte = carriere.dateDeService(statuts, base - appel);
  const annee = atteinte === null ? 9999.0 : atteinte.annee + (atteinte.mois - 1) / 12;
  return (moteur.dureesServicesActifs.anneesRequises(classement, Math.min(annee, au))?.[0]
    ?? base) - appel;
}

/** Les années de service militaire obligatoire que la carrière déclare. */
export function anneesDeServiceMilitaire(carriere) {
  const borne = coordonner.borneCarriere(carriere);
  return carriere.lignes
    .filter((ligne) => ligne.type_periode === "service_militaire"
      && (borne === null || ligne.annee <= borne))
    .reduce((annees, ligne) => annees + ligne.fraction_annee, 0);
}

/**
 * L'agent est-il radié des cadres par une limite d'âge que la version dispense
 * de la durée de services (`limite_d_age`) : celle de l'emploi de la fiche, ou
 * celle de tout emploi public civil, dont la pension reprend ces services ?
 */
function dispenseALaLimiteDAge(moteur, carriere, parametres) {
  const dispense = parametres.limite_d_age;
  if (!LIMITES_D_AGE_DES_EMPLOIS.includes(dispense)) {
    throw new Error(`limite d'âge inconnue, ${JSON.stringify(dispense)}`);
  }
  const emploi = limiteAge.emploiALaLimite(moteur, carriere);
  return emploi !== null
    && (dispense === "de_tout_emploi" || parametres.statuts.includes(emploi.derniere.affiliation));
}

/**
 * L'emploi de la fiche que l'agent tient encore à sa radiation des cadres
 * (`coordonner.dernierEmploiPublic`) ; null à l'« ancien agent ».
 */
function emploiALaRadiation(moteur, carriere, { regime, statuts }) {
  const dernier = coordonner.dernierEmploiPublic(moteur, regime, carriere);
  return statuts.includes(dernier?.statut) ? dernier : null;
}

/**
 * L'agent radié des cadres pour invalidité, ou mort dans un emploi public : la pension qu'il
 * « aurait pu obtenir au jour de son décès » (L. 38 du code des pensions) est celle de
 * l'invalide (L. 39, b, et L. 4, 2°).
 */
function invalideOuMortEnService(moteur, carriere, { regime }) {
  return carriere.radiationPourInvalidite !== null
    || coordonner.mortEnService(moteur, regime, carriere);
}

/**
 * La condition remplie, et la fiabilité de ce qu'elle a lu ; null sinon. Les
 * services actifs sont ceux que le régime compte (`statutsActifs`).
 */
export function conditionDUnEmploi(moteur, carriere, condition, parametres, servies) {
  const enFonction = parametres.en_fonction || condition === "categorie_active_en_fonction";
  const tenu = enFonction ? emploiALaRadiation(moteur, carriere, parametres) : null;
  if (enFonction && tenu === null) {
    return null;
  }
  // L'âge que l'emploi ouvre, atteint à la date d'effet et, `en_fonction`, en le quittant.
  const aLAge = (age) => (carriere.age_liquidation ?? 0) + EPSILON_ANNEES >= age
    && (tenu === null || tenu.radiation.rang >= carriere.moisDeLAnniversaire(age).rang);
  if (condition === "duree_dans_l_emploi") {
    // La durée dans l'emploi du militaire ne lit aucun classement. Elle n'est pas demandée à qui
    // est rayé des cadres pour invalidité (L. 12, i), ni donc à qui meurt sous l'uniforme.
    const dispense = coordonner.mortEnService(moteur, parametres.regime, carriere)
      && (tenu ?? emploiALaRadiation(moteur, carriere, parametres)) !== null;
    return !dispense && servies + EPSILON_ANNEES < Number(parametres.annees_dans_l_emploi)
      ? null : fiabiliteDepuisTexte(parametres.fiabilite);
  }
  if (condition === "date_de_recrutement") {
    const { recrute_avant: avant, statuts } = parametres;
    return avant === null || statuts.some((statut) => {
      const entree = carriere.dateEntree(statut);
      return entree !== null && entree.rang < premierMoisDepuis(avant).rang;
    }) ? fiabiliteDepuisTexte(parametres.fiabilite) : null;
  }
  const derogation = moteur.agesCategorieActive.derogation(
    parametres.classement, carriere.generation);
  if (condition === "durees_et_age_de_l_emploi") {
    // L'invalidité, ou la mort, en dispense qui les subit dans cet emploi, non l'ancien.
    if ((parametres.invalidite_imputable ? carriere.radiationPourInvalidite?.imputable
      : invalideOuMortEnService(moteur, carriere, parametres))
        && (tenu ?? emploiALaRadiation(moteur, carriere, parametres)) !== null) {
      return fiabiliteDepuisTexte(parametres.fiabilite);
    }
    const borne = coordonner.borneCarriere(carriere);
    const publiques = carriere.dureeDeService(avecLesStatutsAPart(parametres.services_comptes), borne);
    if (servies + 1e-9 < Number(parametres.annees_dans_l_emploi)
        || publiques + 1e-9 < Number(parametres.annees_de_services)) {
      return null;
    }
    if (!parametres.age_anticipe) {
      return fiabiliteDepuisTexte(parametres.fiabilite);
    }
    return derogation === null || !aLAge(derogation.ageOuverture) ? null : derogation.fiabilite;
  }
  if (condition === "duree_de_l_age_minore") {
    if (invalideOuMortEnService(moteur, carriere, parametres)
        || dispenseALaLimiteDAge(moteur, carriere, parametres)) {
      return fiabiliteDepuisTexte(parametres.fiabilite);
    }
    // Depuis septembre 2023, tous les services super-actifs font la durée.
    const comptes = avecLesStatutsAPart(parametres.services_comptes ?? parametres.statuts);
    const superActives = carriere.dureeDeService(comptes, coordonner.borneCarriere(carriere));
    if (derogation === null || superActives + 1e-9 < servicesActifsRequis(
      moteur, carriere, parametres.classement, comptes, derogation.servicesRequis)) {
      return null;
    }
    // Avant, il fallait être admis à la retraite : l'âge minoré, et non la seule durée.
    return enFonction && !aLAge(ageMinore(reglesDesServicesClasses(moteur, dateDEffet(carriere)),
      derogation, tenu.statut, tenu.radiation)) ? null : derogation.fiabilite;
  }
  const borne = coordonner.borneCarriere(carriere);
  const classes = statutsActifs(
    moteur, reglesDesServicesClasses(moteur, dateDEffet(carriere)), parametres.regime);
  const actifs = carriere.dureeDeService(classes, borne);
  if (derogation === null || actifs + 1e-9 < servicesActifsRequis(
    moteur, carriere, parametres.classement, classes, derogation.servicesRequis)) {
    return null;
  }
  if (condition === "duree_de_la_categorie_active") {
    return derogation.fiabilite;
  }
  return aLAge(derogation.ageOuverture) ? derogation.fiabilite : null;
}

/**
 * Les trimestres de services d'une année travaillée à `quotite` : sa durée
 * réelle, arrondie au trimestre, un demi-trimestre et plus comptant pour un
 * (L. 13), année par année. Voir `services_a_temps_partiel` du Python.
 */
export function servicesATempsPartiel(trimestres, quotite) {
  if (quotite >= 1.0) {
    return trimestres;
  }
  return Math.floor(trimestres * quotite + 0.5);
}

/**
 * Trimestres dus au titre des enfants, enfant par enfant, et régime qui porte
 * ceux de chacun. Voir `majoration_pour_enfants` du Python.
 *
 * Chaque enfant compte à sa date : la version de la fiche se lit sur sa
 * naissance et sur la date d'effet de la pension, celle du régime quand il a
 * liquidé avant (`dateDuRegime`), et la condition qu'elle lui pose sur sa
 * naissance ; la période qui fige la règle au jour d'un transfert
 * (`majoration_de_duree_lue_au`) lit la version de ce jour. Un enfant né à la
 * date d'effet ou après n'ouvre rien. Pour chaque enfant, un seul régime les
 * accorde, et R. 173-15 dit lequel :
 *
 * 1. un RÉGIME SPÉCIAL, qui déclare `bonifications`, passe le premier s'il
 *    peut servir une pension à l'assurée — la durée de services qu'il exige,
 *    `ServicesOuvrantPension` — et si l'enfant y ouvre le droit
 *    (`bonificationOuverte`), même quand il accorde moins (TA Amiens, 2 juin
 *    2017). Entre deux régimes spéciaux, le dernier servi, sauf à l'enfant né sous
 *    l'uniforme, qui est à la pension militaire que l'État sert à part ;
 * 2. sinon la rente de la retraitée d'avant un transfert
 *    (`majoration_de_duree_avant_le_regime_general`), puis le RÉGIME
 *    GÉNÉRAL, prioritaire parmi les régimes alignés, et
 *    compétent pour l'enfant qui n'ouvre pas droit dans le régime spécial
 *    (circulaire Cnav 2017-01, fiches n° 6.2a et 6.2b) ;
 * 3. sans lui, le régime de la dernière affiliation, puis celui qui compte le
 *    plus de trimestres.
 *
 * @returns {MajorationEnfants|null}
 */
export function majorationPourEnfants(moteur, carriere, trimestresParRegime, anneeLiquidation) {
  // La date d'effet de la pension, au mois de la liquidation : l'année est
  // celle que l'appelant demande, comme pour le droit à pension.
  const date = new DateMois(anneeLiquidation,
    carriere.age_liquidation !== null ? carriere.dateLiquidation.mois : 1);
  const nesAvant = (jour) => carriere.naissancesDesEnfants.filter(([, naissance]) => (
    naissance < jour));
  const nes = nesAvant(premierJour(date));
  if (nes.length === 0) {
    return null;
  }
  // Les régimes qui peuvent porter les trimestres, et le dispositif de
  // chacun, lus une fois pour tous les enfants.
  const candidats = [];
  for (const [code, valides] of trimestresParRegime) {
    if (!moteur.catalogue.contient(code)) {
      continue;
    }
    const regime = moteur.catalogue.obtenir(code);
    const quand = dateDuRegime(carriere, code, date);
    const dateEffet = premierJour(quand);
    const periode = periodeDeLiquidation(regime, quand);
    if (periode === null) {
      continue;
    }
    for (const dispositif of periode.avantages_non_contributifs) {
      if (!(dispositif in moteur.majorationsEnfants.constructor.FICHES)) {
        continue;
      }
      // Un régime EN POINTS ne porte que la majoration de DURÉE, qui ne joue
      // que sur la durée d'assurance : la CNAVPL depuis 2010 (L. 643-1-1).
      // Une bonification entre aux services, qu'il n'a pas.
      if (periode.type_calcul !== "annuites" && !MAJORATIONS_DE_DUREE.has(dispositif)) {
        continue;
      }
      // Le titre B de la CCI de Paris n'a « ni bonification ni majoration »
      // (titre B, article 3) : l'enfant revient au régime suivant.
      if (dispositif === BONIFICATION_CCI_PARIS
          && titreDeLaCciParis(moteur, periode, carriere, dateEffet)?.titreA === false) {
        continue;
      }
      candidats.push([code, valides, dispositif, periode, dateEffet]);
    }
  }
  // Le droit à pension de chaque régime spécial, et la dernière année de
  // chaque régime : lus une fois, et seulement s'il le faut.
  const droits = new Map();
  let dernieres = null;
  const droitDe = (periode) => {
    if (!droits.has(periode.regime)) {
      droits.set(periode.regime,
        coordonner.droitAPension(moteur, periode.regime, carriere, anneeLiquidation));
    }
    return droits.get(periode.regime);
  };
  const retenir = (parmi) => {
    if (parmi.size > 1 && dernieres === null) {
      dernieres = dernieresAnnees(moteur, carriere, anneeLiquidation);
    }
    return choisir(parmi, dernieres ?? new Map());
  };

  const enfants = [];
  for (const [enfant, naissance] of nes) {
    // Les régimes spéciaux qui peuvent pensionner, ceux qui ne le peuvent pas,
    // et les régimes alignés : code -> [trimestres validés, ce que l'enfant y
    // ouvre].
    const speciaux = new Map();
    const sansPension = new Map();
    const alignes = new Map();
    // Ce qu'a coûté d'écarter un régime spécial : la fiabilité de la règle qui
    // l'a écarté, que la majoration servie ailleurs hérite.
    let fiabiliteEcartes = Fiabilite.CERTIFIEE;
    // Les régimes qui prennent la majoration de durée avant le régime général.
    const avantLeRegimeGeneral = new Set();
    for (const [code, valides, dispositif, periode, dateEffet] of candidats) {
      if (naissance >= dateEffet) {
        continue;
      }
      // LA RÈGLE DES ENFANTS FIGÉE AU TRANSFERT : la rente de la Compagnie
      // générale des eaux compte la majoration « selon la réglementation en
      // vigueur au 1er janvier 1991 » (circulaire Cnav n° 49/91, § 21), celle
      // de la CCI de Roubaix selon celle du 1er janvier 1998 (n° 34/98,
      // § 212) : la version de ce jour, l'âge des enfants à la date d'effet.
      const lueAu = periode.majoration_de_duree_lue_au ?? null;
      const accorde = moteur.majorationsEnfants.parEnfant(dispositif, carriere.sexe, naissance,
        lueAu ?? dateEffet, nesAvant(dateEffet).map(([, jour]) => jour), dateEffet);
      if (accorde === null) {
        continue;
      }
      let ouvre = {
        enfant, naissance, regime: code, dispositif,
        fiche: accorde.fiche, version: accorde.version, texte: accorde.texte,
        trimestres: accorde.trimestres, services: accorde.services,
        fiabilite: accorde.fiabilite,
      };
      if (MAJORATIONS_DE_DUREE.has(dispositif)) {
        alignes.set(code, [valides, ouvre]);
        if (periode.majoration_de_duree_avant_le_regime_general) {
          avantLeRegimeGeneral.add(code);
        }
        continue;
      }
      const droit = droitDe(periode);
      if (droit === null) {
        continue;
      }
      if (!bonificationOuverte(accorde.condition, chrono.anneeDe(naissance),
        droit.recrutement, droit.derniere)) {
        // Le droit fermé se lit sur la date de naissance de l'enfant, présumée
        // ou déclarée : la version le dit déjà.
        fiabiliteEcartes = Math.min(fiabiliteEcartes, accorde.fiabilite);
        continue;
      }
      ouvre = { ...ouvre, fiabilite: Math.min(accorde.fiabilite, droit.fiabilite) };
      if (droit.pension) {
        speciaux.set(code, [valides, ouvre]);
      } else {
        fiabiliteEcartes = Math.min(fiabiliteEcartes, droit.fiabilite);
        sansPension.set(code, [valides, ouvre]);
      }
    }
    if (speciaux.size > 0) {
      // L'enfant né sous l'uniforme reste à la pension militaire servie à part.
      const [, militaire] = speciaux.get(PENSION_MILITAIRE) ?? [];
      enfants.push(militaire && naissance < droits.get(PENSION_MILITAIRE).radiation
        ? militaire : retenir(speciaux));
      continue;
    }
    let retenue;
    const transferes = new Map([...alignes].filter(([code]) => avantLeRegimeGeneral.has(code)));
    if (transferes.size > 0) {
      // LA RETRAITÉE D'AVANT LE TRANSFERT, déjà pensionnée du régime général :
      // sa majoration « avait été laissée à la charge de l'ex-régime spécial
      // en application de l'art. R. 173-15 », et la Cnav l'impute sur la
      // rente (49/91, § 21, 1 ; 34/98, § 2121).
      retenue = retenir(transferes);
    } else if (alignes.has(REGIME_GENERAL)) {
      retenue = alignes.get(REGIME_GENERAL)[1];
    } else if (alignes.size > 0) {
      // LE RÉGIME SPÉCIAL QUI COMPTE LA MAJORATION DE DURÉE ne la porte qu'à
      // défaut d'un autre : la rente de la Compagnie générale des eaux, « sous
      // réserve de ne pouvoir être prises en compte au titre [...] d'un autre
      // régime » (décret n° 91-408, art. 10).
      const premiers = new Map([...alignes].filter(
        ([code]) => moteur.catalogue.obtenir(code).famille !== "special"));
      retenue = retenir(premiers.size > 0 ? premiers : alignes);
    } else if (sansPension.size > 0) {
      enfants.push(retenir(sansPension));
      continue;
    } else {
      continue;
    }
    if (fiabiliteEcartes < retenue.fiabilite) {
      retenue = { ...retenue, fiabilite: fiabiliteEcartes };
    }
    enfants.push(retenue);
  }
  return enfants.length > 0 ? new MajorationEnfants(enfants) : null;
}

/**
 * Ce que ce régime spécial peut pour un enfant de cette assurée, né cette
 * année-là, sous la condition que la version de la fiche lui pose :
 * `[pension, ouvert, fiabilite]`, null si elle n'y a jamais servi. Voir
 * `droit_regime_special` du Python.
 */
export function droitRegimeSpecial(moteur, periode, carriere, anneeLiquidation, condition,
  naissance) {
  // Les trois régimes interpénétrés se lisent ensemble : voir `droitAPension`.
  const droit = coordonner.droitAPension(moteur, periode.regime, carriere, anneeLiquidation);
  if (droit === null) {
    return null;
  }
  return [
    droit.pension,
    bonificationOuverte(condition, naissance, droit.recrutement, droit.derniere),
    droit.fiabilite,
  ];
}

/**
 * L'enfant né cette année-là ouvre-t-il le droit dans le régime spécial ? La
 * condition est celle que la version de la fiche lui pose (`CONDITIONS`), et la
 * naissance se compare, à l'année près, au recrutement et à la dernière année
 * de services. Une condition inconnue arrête le calcul. Voir
 * `bonification_ouverte` du Python.
 */
export function bonificationOuverte(condition, naissance, recrutement, derniere) {
  if (condition === "tout_enfant") {
    return true;
  }
  if (condition === "ne_en_service") {
    return recrutement <= naissance && naissance <= derniere;
  }
  if (condition === "ne_avant_radiation") {
    return naissance <= derniere;
  }
  if (condition === "accouchement_apres_recrutement") {
    return naissance >= recrutement;
  }
  throw new Error(`condition inconnue pour les trimestres d'un enfant : '${condition}'`);
}

/**
 * La dernière année où chaque régime reçoit une ligne de la carrière, jusqu'à
 * la liquidation : l'affiliation « en dernier lieu » de R. 173-15.
 */
export function dernieresAnnees(moteur, carriere, anneeLiquidation) {
  const dernieres = new Map();
  for (const ligne of carriere.lignes) {
    if (ligne.annee > anneeLiquidation || carriere.trimestresRetenus(ligne) <= 0) {
      continue;
    }
    for (const code of coordonner.regimesDe(moteur,
      ligne, ligne.annee, moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
      ligne.cotise ? ligne.revenu : ligne.revenu_reference,
      moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
    )) {
      dernieres.set(code, Math.max(dernieres.get(code) ?? 0, ligne.annee));
    }
  }
  return dernieres;
}

/**
 * Le candidat du régime où l'assurée a été affiliée en dernier lieu ; à
 * égalité, celui qui compte le plus de trimestres, puis le dernier code par
 * ordre alphabétique.
 */
export function choisir(candidats, dernieres) {
  if (candidats.size === 1) {
    return [...candidats.values()][0][1];
  }
  let retenu = null;
  for (const [code, [valides]] of candidats) {
    const cle = [dernieres.get(code) ?? 0, valides, code];
    if (retenu === null || cle[0] > retenu[0]
        || (cle[0] === retenu[0] && (cle[1] > retenu[1]
          || (cle[1] === retenu[1] && cle[2] > retenu[2])))) {
      retenu = cle;
    }
  }
  return candidats.get(retenu[2])[1];
}

/**
 * LES PÉRIODES SANS TRAVAIL que la pension des mines compte, un trimestre pour un
 * trimestre : la maladie, la maternité, l'accident du travail, l'invalidité, le service
 * national et le chômage (décret n° 46-2769, articles 166 puis 132). Les motifs sont à la
 * fiche, à la date d'effet.
 */
const FICHE_DES_PERIODES_DES_MINES = "periodes_assimilees_mines";

export function compteAuxMines(moteur, ligne, dateEffet) {
  return !ligne.cotise && (moteur.fichesDatees.version(FICHE_DES_PERIODES_DES_MINES, dateEffet)
    ?.parametres.motifs.includes(ligne.type_periode) ?? false);
}

/** Les lignes que la pension des mines compte : le travail, et ces périodes. */
export function lignesDesMines(moteur, { carriere, regimes }) {
  const dateEffet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  return carriere.lignes.filter((ligne, i) => regimes[i].includes("mines")
    && (ligne.cotise || compteAuxMines(moteur, ligne, dateEffet)));
}

/**
 * Les trimestres de ces lignes à une pension au trimestre : le `total`, ceux d'avant l'âge
 * qui lève le maximum, `avantAge`, et les `retenus`. Aux mines, cent vingt au plus, « pour
 * les affiliés qui ont réalisé cette durée avant l'âge de cinquante-cinq ans, les trimestres
 * accomplis postérieurement sont pris en compte jusqu'à ce que cet âge soit atteint »
 * (décret n° 46-2769, article 136) : jusqu'au mois de l'anniversaire, celui où un métier
 * commence à l'âge dit ; entré à la mine à dix-huit ans, on y a cent quarante-huit
 * trimestres à cinquante-cinq.
 */
export function trimestresSousLeMaximum(periode, carriere, lignes) {
  const age = periode.trimestres_maximum_leve_avant_age ?? null;
  const total = carriere.trimestresCumules(lignes);
  const avantAge = age === null ? 0.0 : trimestresDesLignesEntre(carriere, lignes,
    new DateMois(carriere.annee_naissance, 1), carriere.moisDeLAnniversaire(age));
  const maximum = periode.trimestres_maximum ?? null;
  return {
    total, avantAge,
    retenus: maximum === null ? total : Math.min(total, Math.max(maximum, avantAge)),
  };
}

/**
 * Le premier mois de l'année que la carrière couvre, et le nombre de ses
 * mois (`Carriere.moisCouverts`) : un second métier continue quand
 * l'indemnisation du chômage s'arrête (`indemnisationBornee`). Depuis janvier,
 * sauf l'année d'entrée, qui finit en décembre ; `null` quand elle n'en couvre
 * aucun.
 */
export function moisDeLAnnee(carriere, annee) {
  const nombre = carriere.moisCouverts(annee);
  if (nombre <= 0) {
    return null;
  }
  const entree = annee === carriere.lignes[0].annee && annee !== carriere.anneeLiquidation;
  return [new DateMois(annee, entree ? 13 - nombre : 1), nombre];
}

/**
 * Les rangs des mois que ces lignes d'une même année couvrent : les leurs, à qui y succède
 * à un autre métier (`mois_des_statuts`) ; sinon ceux de l'année (`moisDeLAnnee`).
 */
function moisDesLignes(carriere, annee, lignes) {
  if (lignes.length === 0 || lignes.some((ligne) => ligne.mois_des_statuts.length === 0)) {
    const [premier, nombre] = moisDeLAnnee(carriere, annee) ?? [null, 0];
    return nombre === 0 ? [] : moisDeSuite(premier.rang, nombre);
  }
  const dernier = carriere.dernierMoisRetenu(annee);
  return lignes.flatMap((ligne) => moisDesStatutsJusqua(ligne, dernier))
    .flatMap(([, debut, mois]) => moisDeSuite(new DateMois(annee, debut).rang, mois));
}

/**
 * Le nombre de mois de l'année que ces lignes couvrent (`moisDesLignes`), toute la carrière
 * sans elles, et de ceux d'entre eux qui tombent entre deux dates, `fin` exclue.
 */
export function moisDeLAnneeEntre(carriere, annee, debut, fin, lignes = []) {
  const rangs = moisDesLignes(carriere, annee, lignes);
  return [rangs.length, rangs.filter((rang) => debut.rang <= rang && rang < fin.rang).length];
}

/**
 * Trimestres que ces lignes valident entre deux dates, `fin` exclue : ceux de
 * chaque année civile, quatre au plus quel que soit le nombre d'activités
 * (R. 351-5, `Carriere.trimestresParAnnee`), répartis sur les mois qu'elles
 * en couvrent. L'année du départ ne valide que des trimestres civils
 * entiers (`trimestresCivils`) : les mois d'après le dernier n'en portent pas,
 * à moins qu'elles n'en couvrent pas d'autres.
 */
export function trimestresDesLignesEntre(carriere, lignes, debut, fin) {
  let total = 0.0;
  for (const [annee, valides] of carriere.trimestresParAnnee(lignes, true)) {
    const rangs = moisDesLignes(carriere, annee, lignes.filter((ligne) => ligne.annee === annee));
    const janvier = new DateMois(annee, 1).rang;
    const borne = janvier + 3 * trimestresCivils(Math.max(...rangs) - janvier + 1);
    const entiers = rangs.filter((rang) => rang < borne);
    const mois = entiers.length > 0 ? entiers : rangs;
    total += valides * mois.filter((rang) => debut.rang <= rang && rang < fin.rang).length
      / mois.length;
  }
  return total;
}
