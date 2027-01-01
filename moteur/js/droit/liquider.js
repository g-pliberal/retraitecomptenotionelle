/**
 * Liquider chaque régime (docs/architecture.md, § 7.3).
 *
 * Chaque régime liquide sa pension sous ses propres règles, sur ce
 * que le relevé lui a acquis. En annuités, un salaire de référence
 * (`salaireDeReference`) ou un forfait, un taux — décote et surcote faites
 * (`decoteOpposable`, `trimestresDeDecote`, `coefficientSurcoteDatee`) — et
 * une durée proratisée (`dureeProratisation`) ; en points, les points à la
 * valeur de service (`valeurDuPoint`), l'abattement et la majoration
 * (`abattementPoints`, `surcotePoints`), le capital du RAFP sous son seuil.
 * Ce que l'étape écrit, `Pensions`, suit son schéma,
 * `data/reference/etapes/liquider_chaque_regime.yaml`.
 */

import { premierDuMois } from "../axes.js";
import { DateMois, MOIS_PAR_AN, NOMS_DE_MOIS, moisTravailles } from "../calendrier.js";
import {
  abattementOutreMer, dernierMoisDe, dureeServie, enFinDAnnee, finDeLaLigne, partCouverte,
  revenuCotise, salaireMoyenAnnuel,
} from "../carriere.js";
import * as chrono from "../chronologie.js";
import { arrondi, formatFixe, formatPourcentage } from "../format.js";
import { REGIME_DE_MAYOTTE, REGIME_DE_POLYNESIE } from "../macro.js";
import { MinimumGaranti } from "../regimes.js";
import { coefficientDuDernierTraitement, dateIso } from "../revalorisation.js";
import { Fiabilite, fiabiliteDepuisTexte, nomFiabilite } from "../serie.js";
import * as acquerir from "./acquerir.js";
import * as categories from "./categories.js";
import {
  FICHE_DES_COEFFICIENTS_AGIRC_ARRCO, FICHE_DES_COEFFICIENTS_IRCANTEC, REVERSIONS_DES_MEDECINS,
  REVERSIONS_SANS_MINORATION,
  aLAnneeDEffet, ageLegalDeLAssure, dateDEffet, derniereAnnee, minorationServie, moisRevolusAu,
  periodeDeLiquidation, plafonneeAvantUnAge, pointLocal, pointLocalMoyen, porteLesParentsAuFoyer,
} from "./commun.js";
import {
  FICHE_DE_LA_CONDUITE, FICHE_DU_DECOMPTE, JOURS_PAR_TRIMESTRE, arrondirLesServices, joursDeLaLigne,
  moisDeLAnnee, moisDeLAnneeEntre, servicesDuCodeDe1948, trimestresAvpf, trimestresDUnEmploi,
  trimestresDesLignesEntre,
} from "./compter.js";
import * as coordonner from "./coordonner.js";
import { REGIMES_CODE_DES_PENSIONS, REGIMES_RENVOYANT_AU_CODE } from "./coordonner.js";
import * as cultes from "./cultes.js";
import * as dernierSalaire from "./dernier_salaire.js";
import { refusDeLaCps, refusFauteDeServices } from "./anciennete.js";
import { familleDuRegime } from "./etranger.js";
import * as ieg from "./ieg.js";
import * as invalidite from "./invalidite.js";
import * as limiteAge from "./limite_age.js";
import { dureesDesParts } from "./minimum.js";
import {
  REGIMES_DES_NAVIGANTS, anneesSansVol, limiteDesAnnuites, salaireMoyenDeLaTranche,
  salairePlafonne,
} from "./navigants.js";
import { minimumDePensionCafat } from "./outre_mer.js";
import * as primes from "./primes.js";
import * as regimesSpeciaux from "./regimes_speciaux.js";
import * as retrep from "./retrep.js";
import * as salaireMinimalIeg from "./salaire_minimal_ieg.js";
import * as sncfRatp from "./sncf_ratp.js";
import { primesSoumises } from "../primes.js";
import * as ouvrir from "./ouvrir.js";
import { TRIMESTRES_DECOTE_MILITAIRE } from "./ouvrir.js";

/** La version du schéma de l'étape. */
export const SCHEMA_VERSION = 1;

/** Les familles de régimes dont la majoration du handicap compte les services, et non la durée cotisée. */
const FAMILLES_DES_SERVICES = new Set(["fonction_publique", "special"]);

/**
 * Les forfaits revalorisés « par les coefficients applicables aux pensions du
 * régime général parus postérieurement » à leur millésime, et non par les
 * prix : la rente garantie de l'ancienne CCI de Roubaix (circulaire Cnav
 * n° 34/98, § 325), dont le millésime, 1998, est celui du bloc `servi` ; la
 * rente de la Compagnie générale des eaux, de 1991 (décret n° 91-408, art. 10,
 * huitième alinéa ; circulaire Cnav n° 83/91, § 125).
 */
export const FORFAITS_REVALORISES_COMME_LES_PENSIONS = new Set([
  "cci_roubaix", "compagnie_generale_eaux",
]);

/**
 * Les régimes spéciaux dont la pension, liquidée avant leur transfert, devient
 * au 1er janvier du millésime de leur forfait (`pension_forfaitaire_annee`)
 * la rente du régime général : « les agents de la CGE, titulaires au
 * 31 décembre 1990 d'une pension de retraite servie par le régime spécial
 * [...] ont droit à une rente garantie », point de départ « 1er janvier 1991 »
 * (circulaire Cnav n° 83/91, § 111 ; décret n° 91-408, art. 10 et 14) ; à la
 * CCI de Roubaix, les titulaires au 31 décembre 1997 d'une pension « ont droit,
 * au 1er janvier 1998, à une rente à jouissance immédiate » (décret n° 98-183,
 * art. 5 ; circulaire Cnav n° 34/98, § 325).
 */
export const PENSIONS_CONVERTIES_EN_RENTE = new Set([
  "cci_roubaix", "compagnie_generale_eaux",
]);

/**
 * Le forfait d'un régime forfaitaire à l'année de liquidation : par les prix,
 * ou du montant lu au suivant (`pension_forfaitaire_rejoint`), sauf
 * `FORFAITS_REVALORISES_COMME_LES_PENSIONS`, que les coefficients de
 * L. 161-23-1 portent de leur millésime au mois de la date d'effet, celui-ci
 * compris, et les prix au-delà de la dernière revalorisation parue
 * (`commeLesPensions`) ; avant leur millésime, par les prix encore. La
 * revalorisation de 2020 par tranche lit la rente seule : le complément de l'Arrco et de l'Agirc n'est pas modélisé.
 */
/**
 * Le taux de la pension des ministres des cultes d'Alsace-Moselle : loi
 * locale du 15 novembre 1909, article 10, qui renvoie à l'article 41 de la loi
 * du 31 mars 1873 (fiche `cultes_alsace_moselle_pension`). « Après dix années
 * de services », 20/60 du traitement, « 1/60 » de plus par « année accomplie »
 * jusqu'à trente, « 1/120 » au-delà, « 45/60 » au plus ; rien avant dix.
 */
export function tauxDuBaremeDe1873(annees) {
  if (annees < 10) {
    return 0.0;
  }
  const soixantiemes = 20 + (Math.min(annees, 30) - 10) + Math.max(annees - 30, 0) / 2;
  return Math.min(soixantiemes, 45) / 60;
}

export function forfaitALaLiquidation(moteur, code, periode, carriere, anneeLiquidation,
  noterFiabilite) {
  const millesime = periode.pension_forfaitaire_annee ?? anneeLiquidation;
  const effet = carriere.dateLiquidation;
  if (FORFAITS_REVALORISES_COMME_LES_PENSIONS.has(code) && effet.annee >= millesime
      && effet.annee === anneeLiquidation) {
    const [coefficient, fiabilite] = commeLesPensions(moteur, millesime, effet.annee,
      effet.mois, periode.pension_forfaitaire_annuelle / MOIS_PAR_AN);
    noterFiabilite(fiabilite);
    return periode.pension_forfaitaire_annuelle * coefficient;
  }
  return moteur.macro.montantEntreDeuxLus(periode.pension_forfaitaire_annuelle, millesime,
    periode.pension_forfaitaire_rejoint ?? null, anneeLiquidation);
}

/**
 * Le coefficient de L. 161-23-1, au taux général, d'un montant fixé au
 * 1er janvier de `millesime`, jusqu'au mois `mois` de `annee`, et sa
 * fiabilité ; après la dernière revalorisation parue, les prix projetés.
 * `mensuel2019`, la pension mensuelle que lit la revalorisation de 2020 par
 * tranche ; infinie par défaut, la tranche haute.
 */
export function commeLesPensions(moteur, millesime, annee, mois = 1, mensuel2019 = Infinity) {
  return moteur.revalorisationsPensions.generale(
    dateIso(millesime, 1, 1), dateIso(annee, mois, 1), false, mensuel2019);
}

/**
 * La retraite forfaitaire agricole entière d'une pension qui prend effet au
 * mois `mois` de `annee`, et sa fiabilité (`null` : celle du millésime). Elle
 * suit ce que la ligne servie dit (`pension_forfaitaire_suit`) :
 * - `avts`, l'allocation aux vieux travailleurs salariés en vigueur à la date
 *   d'effet : « égal à celui que fixe l'article 1116 [...] pour l'allocation
 *   de vieillesse » (ancien code rural, art. 1121, de 1980 à 2000 ; l'article
 *   1116, « égal à celui de l'allocation aux vieux travailleurs salariés »,
 *   n'est à l'index que dans sa version datée du 22 juin 2000), « égal à
 *   celui de l'allocation aux vieux travailleurs salariés » (L. 732-24, du
 *   22 juin 2000 au 9 août 2014) ;
 * - `pensions`, son montant de `pension_forfaitaire_annee` revalorisé par les
 *   coefficients de L. 161-23-1, au taux général : « égal à celui de
 *   l'allocation aux vieux travailleurs salariés au 1er janvier 2014 et est
 *   revalorisé dans les conditions prévues à l'article L. 161-23-1 »
 *   (L. 732-24 depuis le 10 août 2014). En 2020, la caisse l'a porté de
 *   0,3 %, non de 1 % : 3 359,80 € de 2014 en font 3 629,01 € au 1er janvier
 *   2023, qu'elle publie à 3 628,98 €. D'où le montant infini passé à la
 *   tranche de 2020 ;
 * - sinon, les prix depuis son millésime, comme `avts` hors de la série.
 */
export function forfaitAgricoleEntier(moteur, periode, annee, mois = 1) {
  if (periode.pension_forfaitaire_suit === "avts") {
    const lue = moteur.minimumContributif.avts(annee, mois);
    if (lue !== null) return [lue[0], lue[1]];
  }
  const millesime = periode.pension_forfaitaire_annee ?? annee;
  if (periode.pension_forfaitaire_suit === "pensions" && annee >= millesime) {
    const [coefficient, fiabilite] = commeLesPensions(moteur, millesime, annee, mois);
    // Le montant du millésime a la fiabilité de l'AVTS qu'il reprend ; celui
    // de 2025, écrit par D. 732-62, celle de l'AVTS de son année aussi.
    const base = moteur.minimumContributif.avts(millesime, 1);
    return [(periode.pension_forfaitaire_annuelle ?? 0.0) * coefficient,
      base === null ? fiabilite : Math.min(fiabilite, base[1])];
  }
  return [(periode.pension_forfaitaire_annuelle ?? 0.0)
    * moteur.macro.coefficientPrix(millesime, annee), null];
}

/** Premier trimestre que la surcote puisse compter (loi du 21 août 2003). */
const SURCOTE_DEPUIS = new DateMois(2004, 1);

/**
 * Barèmes de décote lus dans une table, et non dans la fiche du régime : le
 * coefficient et l'âge d'annulation y montent en charge avec la date où le droit
 * s'ouvre. `regimes_speciaux_age_fixe` prend le coefficient de la table des
 * régimes spéciaux, et l'âge d'annulation propre au ballet de l'Opéra, que borne
 * celui écrit dans la fiche.
 */
const BAREMES_DECOTE_EN_TABLE = new Set([
  "fonction_publique", "regimes_speciaux", "regimes_speciaux_age_fixe",
]);

/** Ceux des régimes spéciaux réformés en 2008 : marches au 1er juillet, borne de la durée. */
const BAREMES_REGIMES_SPECIAUX = new Set(["regimes_speciaux", "regimes_speciaux_age_fixe"]);

/**
 * Trimestres dont l'âge d'annulation de la décote est minoré pour ouvrir le
 * minimum garanti sans la durée, selon l'année où l'âge d'ouverture est
 * atteint : article 3 du décret n° 2010-1744 du 30 décembre 2010. Aucun à
 * partir de 2016.
 */
export const MINORATION_AGE_MINIMUM_GARANTI = { 2011: 9, 2012: 7, 2013: 5, 2014: 3, 2015: 1 };

/**
 * Les régimes dont le règlement écrit le minimum garanti, et la fiche qui le
 * porte : la Banque de France (article 34), la Comédie-Française (décret
 * n° 68-960, article 14), l'Opéra (décret n° 68-382, article 16) et la RATP
 * (décret n° 2008-637, article 27). Les autres qui le déclarent suivent L. 17 du
 * code des pensions : la fonction publique, et le personnel de la caisse des
 * mines, que son statut y renvoie (article 40).
 */
export const FICHES_DU_MINIMUM_GARANTI = Object.freeze({
  banque_de_france: "minimum_garanti_banque_de_france",
  comedie_francaise: "minimum_garanti_comedie_francaise",
  opera_de_paris: "minimum_garanti_opera_de_paris",
  ratp: "minimum_garanti_ratp",
});

/** `bonifications` d'une fiche du minimum garanti : toutes, sans limite. */
const TOUTES_LES_BONIFICATIONS = "toutes";

/** `duree_du_d` d'une fiche du minimum garanti : non celle du régime, celle de l'État. */
const DUREE_D_UNE_PENSION_CIVILE = "pension_civile";

/** `services_minimaux.temps_partiel` : il compte pour toute sa durée. */
const TEMPS_PARTIEL_ENTIER = "entier";

/**
 * Ce que son texte dit du minimum garanti de cet assuré dans ce régime :
 * `ancienDroit`, le minimum sans condition et le c sous quinze ans ; sinon
 * `minoration`, les trimestres ôtés à l'âge d'annulation de la décote selon
 * l'année où l'âge d'ouverture est atteint ; `bonifications`, les trimestres
 * qu'il compte au plus en sus des services effectifs, `null` toutes ;
 * `servicesMinimaux`, ceux sans lesquels il n'est pas servi, et si le temps
 * partiel y compte entier, `null` sans minimum ; `anneeDuBareme`, celle dont les
 * parts valent ; `dureeDuD`, celle à laquelle le d rapporte le montant plein,
 * `null` celle du régime ; `annuites`, celles dont la pension a le montant, réduit
 * à proportion en dessous (RATP), `null` sous le barème de L. 17.
 *
 * Sous L. 17, l'ancien droit reste à qui atteignait l'âge d'ouverture avant 2011,
 * et au parent de trois enfants qui garde l'ancien calcul (loi n° 2010-1330,
 * article 45) ; les bonifications se lisent au barème de l'année. Ailleurs, à la
 * fiche du régime (`FICHES_DU_MINIMUM_GARANTI`), dans la version de la date
 * d'effet : `sans_condition`, ou la `sauvegarde` de qui avait son âge avant sa
 * date (Banque de France, décret n° 2012-701, article 41, IV ; Comédie-Française,
 * article 51, IV ; Opéra, article 52, IV ; RATP, décret n° 2011-292, article 13, III).
 */
export function regleDuMinimumGaranti(moteur, periode, carriere, ageOuverture, parent = null) {
  const code = periode.regime;
  const effet = dateDEffet(carriere);
  const annee = Number(effet.slice(0, 4));
  const anneeOuverture = carriere.moisDeLAnniversaire(ageOuverture).annee;
  const fiche = FICHES_DU_MINIMUM_GARANTI[code];
  if (fiche === undefined) {
    return {
      ancienDroit: carriere.annee_naissance + ageOuverture < 2011
        || (parent !== null && parent.ancienCalcul),
      minoration: MINORATION_AGE_MINIMUM_GARANTI[anneeOuverture] ?? 0,
      bonifications: moteur.minimumGaranti.bonifications(annee),
      servicesMinimaux: null, anneeDuBareme: annee, dureeDuD: null, annuites: null,
    };
  }
  const version = moteur.fichesDatees.versionAuxDates(fiche, { "liquidation.date_effet": effet });
  if (version === null) {
    throw new Error(`${fiche} : aucune version au ${effet}`);
  }
  const parametres = version.parametres;
  const deLAnnee = (lignes, cherchee) => (
    lignes.find((ligne) => ligne.annee === cherchee)?.trimestres ?? 0);
  const { sans_condition: sansCondition, sauvegarde } = parametres;
  let ancienDroit = sansCondition;
  if (!sansCondition && sauvegarde?.ages_du) {
    ancienDroit = sncfRatp.avaitSonAge(moteur, periode, carriere, sauvegarde);
  } else if (!sansCondition && sauvegarde !== null) {
    const classe = code === "banque_de_france" && carriere.emploiDeLaBanque === "active";
    const atteint = carriere.moisDeLAnniversaire(sauvegarde.age[classe ? "active" : "sedentaire"]);
    const [avant, mois] = sauvegarde.avant.split("-").map(Number);
    ancienDroit = atteint.annee * 12 + atteint.mois < avant * 12 + mois;
  }
  return {
    ancienDroit,
    minoration: ancienDroit ? 0 : deLAnnee(parametres.minoration, anneeOuverture),
    bonifications: parametres.bonifications === TOUTES_LES_BONIFICATIONS ? null
      : deLAnnee(parametres.bonifications ?? [], annee),
    servicesMinimaux: parametres.services_minimaux ?? null,
    anneeDuBareme: parametres.bareme ?? annee,
    dureeDuD: parametres.duree_du_d === DUREE_D_UNE_PENSION_CIVILE
      ? ouvrir.dureeDUnePensionCivile(moteur, periode, carriere, ageOuverture) : null,
    annuites: parametres.annuites ?? null,
  };
}

/**
 * Les trimestres que compte ce minimum garanti : les services effectifs, et les
 * bonifications que sa règle y ajoute. Bornées, elles n'entrent qu'au « décompte des
 * années de services mentionné au b » (loi n° 2003-775, article 66, V ; règlement de
 * la Banque de France, article 71, II), que quinze ans de services effectifs ouvrent
 * seuls (Conseil d'État, 28 février 2007, n° 288769) : le c n'en compte aucune.
 */
function trimestresDuMinimumGaranti(durees, membres, { bonifications, servicesMinimaux }) {
  const effectifs = durees.auJour(membres) ? durees.servicesEffectifs(membres)
    : durees.cumulPlafonne("services", membres, () => true);
  if (servicesMinimaux !== null) {
    // La durée qui ouvre se lit au jour, sans l'arrondi, qui n'est que du décompte final.
    const ouvrants = servicesMinimaux.temps_partiel === TEMPS_PARTIEL_ENTIER
      ? durees.joursDeServices(membres, "constitution") / JOURS_PAR_TRIMESTRE : effectifs;
    if (ouvrants < servicesMinimaux.trimestres - 1e-9) {
      return 0;
    }
  }
  const ouvertes = durees.bonificationsDuMinimum(membres);
  if (bonifications === null) {
    return effectifs + ouvertes;
  }
  return effectifs < MinimumGaranti.SEUIL_BAS ? effectifs
    : effectifs + Math.min(ouvertes, bonifications);
}

/**
 * La fiche du maximum des pensions du régime général, que `FichesDatees` lit
 * à la date d'effet (`pensionMaximale`).
 */
export const FICHE_DE_LA_PENSION_MAXIMALE = "pension_maximale_regime_general";

/**
 * Les fiches du plafond de la pension majorée pour enfants hors du code des
 * pensions : les régimes qu'elles nomment ont leur pension comparée à son
 * salaire, comme celle de L. 18 (`completer.plafondsDeLaMajoration`).
 */
export const FICHES_DU_PLAFOND_DES_REGIMES_SPECIAUX = [
  "majoration_enfants_plafond_regimes_speciaux", "majoration_enfants_plafond_crpcen"];

/**
 * LA RÉFORME AGRICOLE DE 2026 COUPE LA CARRIÈRE AU 1ER JANVIER 2016 : les
 * années d'avant comptent par leurs points, celles d'après par leur revenu
 * (L. 732-24, I).
 */
export const ANNEE_DES_REVENUS_AGRICOLES = 2016;

/**
 * LES COTISATIONS D'ASSURANCE VIEILLESSE DE BASE DU CHEF D'EXPLOITATION de
 * 2016 à 2025 (L. 731-42, 1° à 3°, rédaction antérieure à la loi
 * n° 2025-199) : [assiette minimale en SMIC horaires du 1er janvier
 * (D. 731-120), taux de 2016, taux de 2017 à 2025], l'AVI (D. 731-121), l'AVA
 * plafonnée (D. 731-122) et l'AVA déplafonnée (D. 731-124). L'AVI, la
 * première, n'est due que du chef à titre exclusif ou principal. Voir le
 * Python.
 */
export const COTISATIONS_DE_BASE_DU_CHEF = [[800, 0.0332, 0.0332], [600, 0.1155, 0.1155],
  [600, 0.0214, 0.0224]];

/** Ce que l'étape « liquider chaque régime » écrit. */
export class Pensions {
  constructor({ personne, regimes, minimum, garanti, requis, taux, fiabilite,
    agricole = null, plafonds = [], allocationsViageres = [], anticipations = [], surcotesDesPoints = [],
    surcotes = [], supplements = [], minimaDePension = [], minimaDesCaisses = [], salaireMinimal = null,
    pensionsDe1922 = [],
    majorationsDuHandicap = [] }) {
    this.personne = personne;
    this.regimes = regimes;
    this.minimum = minimum;
    this.garanti = garanti;
    this.requis = requis;
    this.taux = taux;
    this.fiabilite = fiabilite;
    /**
     * La pension des non-salariés agricoles, quand elle porte la pension
     * majorée de référence (`eligibleAgricole`) ; null sinon.
     */
    this.agricole = agricole;
    /**
     * Les pensions du code des pensions, que le plafond de L. 18 borne, et celles
     * des régimes spéciaux qui l'écrivent : le traitement ou le salaire qui les a
     * liquidées, et ce que la surcote leur ajoute.
     */
    this.plafonds = plafonds;
    /**
     * Les indices des pensions qui sont l'allocation viagère du CESE, que son
     * règlement ne majore pas pour enfants (article 18).
     */
    this.allocationsViageres = allocationsViageres;
    /**
     * Les pensions des chemins de fer secondaires, et ce que leur majoration
     * pour enfants lit de chacune (`pensionDe1922`) : `[indice, lu]`.
     */
    this.pensionsDe1922 = pensionsDe1922;
    /**
     * Le coefficient d'anticipation de chaque régime en points qu'il réduit,
     * `[régime, coefficient]` : la majoration de l'Agirc-Arrco pour enfants à
     * charge se calcule sans lui (fiche `majoration_enfants_a_charge_agirc_arrco`).
     */
    this.anticipations = anticipations;
    /**
     * Le coefficient de surcote de chaque régime en points qu'il majore,
     * `[régime, coefficient]` : la surcote parentale des libéraux entre dans
     * le même (L. 643-3, I ; R. 643-8), sur la pension d'avant lui.
     */
    this.surcotesDesPoints = surcotesDesPoints;
    /**
     * Ce que la majoration des assurés handicapés ajoute à chaque pension qui la
     * porte, `[indice, montant]` : la surcote parentale se calcule sans elle.
     */
    this.majorationsDuHandicap = majorationsDuHandicap;
    /**
     * La durée d'assurance que la surcote de chaque pension oppose, et le seuil
     * au-delà duquel elle se compte : `{indice, duree, seuil}`. La surcote
     * parentale se compte sur elles (`trimestresDeSurcoteParentale`), avec la
     * fraction de trimestre des régimes de `surcoteParmiLesDerniers`.
     */
    this.surcotes = surcotes;
    /**
     * Les suppléments de pension des primes soumises à retenue, que l'étape
     * qui complète ajoute : `{indice, montant, detail, fiche}`.
     */
    this.supplements = supplements;
    /**
     * Les pensions de la SNCF que le minimum de pension peut relever :
     * `{indice, ouvert}` (`minimumDePensionOuvert`).
     */
    this.minimaDePension = minimaDePension;
    /**
     * Les pensions que leur caisse porte à un minimum à elle : `{indice, code, minimum}`,
     * `code` l'avantage qu'il est — celui de Mayotte (`minimumDeMayotte`), ceux des caisses de
     * Nouvelle-Calédonie (`minimumDePensionClr`, `minimumDePensionCafat`).
     */
    this.minimaDesCaisses = minimaDesCaisses;
    /**
     * Ce que le salaire minimal des industries électriques et gazières fait de leur
     * pension, `{indice, rapport, …}` (`salaireMinimalIeg.mesurer`) ; `null` : rien.
     */
    this.salaireMinimal = salaireMinimal;
  }

  /** Les pensions, telles que le schéma de l'étape les décrit. */
  donnees() {
    const regimes = this.regimes.map((p) => ({
      regime: p.regime, montant: p.montant, calcul: p.type_calcul, detail: p.detail,
      fiabilite: nomFiabilite(p.fiabilite),
    }));
    for (const eligible of this.minimum) {
      regimes[eligible.indice].minimum = {
        prorata_assurance: eligible.prorataAssurance,
        prorata_cotise: eligible.prorataCotise,
        taux_plein: eligible.tauxPlein,
        surcote: eligible.surcote,
      };
      if (eligible.horsMinimum) {
        regimes[eligible.indice].minimum.hors_minimum = eligible.horsMinimum;
      }
    }
    for (const eligible of this.garanti) {
      regimes[eligible.indice].garanti = {
        trimestres_services: eligible.trimestresServices,
        ouvert: eligible.ouvert,
        duree_maximum: eligible.dureeMaximum,
      };
    }
    if (this.agricole !== null) {
      regimes[this.agricole.indice].agricole = {
        taux_plein: this.agricole.tauxPlein,
        duree_requise_atteinte: this.agricole.dureeRequiseAtteinte,
        surcote: this.agricole.surcote,
        duree: this.agricole.duree,
        chef: this.agricole.chef,
        enfants: this.agricole.enfants,
        reference: this.agricole.reference,
        collaborateur_regularise: this.agricole.collaborateurRegularise,
        conjoint_avant_1999: this.agricole.conjointAvant1999,
      };
    }
    for (const eligible of this.plafonds) {
      regimes[eligible.indice].plafond_enfants = {
        traitement: eligible.traitement,
        surcote: eligible.surcote,
        ...(eligible.proportionnelle ? { proportionnelle: true } : {}),
      };
    }
    for (const indice of this.allocationsViageres) {
      regimes[indice].allocation_viagere = true;
    }
    for (const eligible of this.supplements) {
      regimes[eligible.indice].supplement = {
        montant: eligible.montant, detail: eligible.detail, fiche: eligible.fiche,
      };
    }
    for (const eligible of this.minimaDePension) {
      regimes[eligible.indice].minimum_de_pension = { ouvert: eligible.ouvert };
    }
    for (const eligible of this.minimaDesCaisses) {
      regimes[eligible.indice][eligible.code] = {
        montant: eligible.minimum.montant, detail: eligible.minimum.detail,
      };
    }
    return {
      schema_version: SCHEMA_VERSION, personne: this.personne, regimes,
      requis: this.requis, taux: this.taux, fiabilite: nomFiabilite(this.fiabilite),
    };
  }
}

/**
 * La pension de chaque régime où le relevé porte un droit. Le contexte dit ce
 * que le calcul neutralise : la décote et la surcote pour valoriser des droits
 * acquis, l'AVPF pour en mesurer l'apport. `regimes` sont ceux que la demande
 * vise, quand ils ne liquident pas tous au même départ (`departs.js`) ;
 * `null` : tous. `provisoire` : la liquidation provisoire de la retraite
 * progressive (`progressive.liquider`), dont l'Agirc-Arrco a sa règle
 * (`abattementPoints`). `servies` : les pensions des départs précédents, menées à
 * celui-ci (`Etat.servies`), dont la retraite additionnelle des maîtres du privé est
 * une fraction. Voir le Python.
 */
export function liquiderChaqueRegime(moteur, releve, ouverture, contexte = null,
  regimes = null, nationale = false, provisoire = false, servies = []) {
  const carriere = releve.carriere;
  const { durees, droits } = releve;
  const anneeLiquidation = carriere.anneeLiquidation;
  const ageLiquidation = carriere.age_liquidation || 0.0;
  const requisReference = ouverture.requis;
  const ignorerPenaliteAge = contexte !== null && contexte.neutralise("decote_surcote");
  const avpf = contexte === null || !contexte.neutralise("avpf");
  // Les majorations de la fraction d'avant 1998 des cultes, que la cascade des
  // avantages non contributifs mesure avec le minimum contributif.
  const majorationsDesCultes = contexte === null
    || !contexte.neutralise("avantages_non_contributifs");
  // Le départ anticipé des assurés handicapés ouvre-t-il ce régime ? Les siens
  // servent alors leur pension au taux plein, majorée, et les complémentaires
  // qui les suivent sans coefficient.
  const parLeHandicap = (code) => ouverture.motifDe(code) === "handicap";
  const regimesDuHandicap = new Set(
    [...invalidite.regimesDuHandicap(moteur)].filter(parLeHandicap));
  // La liquidation anticipée pour carrière longue (II de L. 643-3), que la
  // CAVP minore à part depuis le 10 janvier 2024.
  const parLaCarriereLongue = (code) => ouverture.motifDe(code) === "carriere_longue";
  // La catégorie de L. 351-8 qui donne au salarié le taux plein du régime
  // général, que ses complémentaires suivent ; `null` sans elle.
  const parCategorie = categories.tauxPleinParCategorie(
    moteur, invalidite.REGIME_DES_SALARIES, carriere, durees, ageLiquidation, ouverture);
  const codes = droits.codes.filter((code) => regimes === null || regimes.has(code));
  const groupes = releve.groupes;
  // L'Agirc et l'Arrco que le taux plein de la Nouvelle-Calédonie ou de
  // Saint-Pierre-et-Miquelon sert sans coefficient.
  const auTauxPleinDOutreMer = complementairesAuTauxPleinDOutreMer(
    moteur, releve, ouverture, regimes, nationale, servies);

  const pensions = [];
  let fiabiliteGlobale = Fiabilite.CERTIFIEE;
  let trimestresRequis = 0;
  // La durée que les régimes de base en points opposent (CNAVPL, MSA).
  let requisDesPoints = 0;
  let tauxRetenu = 0.0;
  // Régimes de base qui portent le minimum contributif : indice dans
  // `pensions`, prorata de durée d'assurance, prorata de durée COTISÉE,
  // condition de taux plein, et coefficient de surcote déjà incorporé.
  const eligiblesMinimum = [];
  // Régimes de la fonction publique qui portent le minimum garanti.
  const eligiblesGaranti = [];
  // Les pensions de la SNCF que le minimum de pension peut relever.
  const eligiblesMinimumDePension = [];
  // Les pensions que leur caisse porte à un minimum à elle : `{indice, code, minimum}`.
  const eligiblesMinimumDesCaisses = [];
  // Ce que le salaire minimal des industries électriques et gazières fait de la leur.
  let salaireMinimal = null;
  // Les pensions du code des pensions, que le plafond de L. 18 borne, et celles des
  // régimes spéciaux que leurs fiches nomment.
  const eligiblesPlafond = [];
  const auPlafond = FICHES_DU_PLAFOND_DES_REGIMES_SPECIAUX.flatMap((fiche) => (
    moteur.fichesDatees.regle(
      fiche, dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET)?.regimes ?? []));
  // Les pensions proportionnelles du code de 1948, que l'article 18, V, ne
  // majore pas pour enfants.
  const proportionnelles = [];
  // Les pensions qui sont l'allocation viagère du CESE (`enAllocationViagere`),
  // que la majoration pour enfants de l'article 18 de son règlement ne vise pas.
  const allocationsViageres = [];
  // Les pensions des chemins de fer secondaires, que l'article 12, 4°, de la
  // loi du 22 juillet 1922 majore pour enfants à ses conditions.
  const pensionsDe1922 = [];
  // Les suppléments de pension des primes soumises à retenue.
  const eligiblesSupplement = [];
  // Le coefficient d'anticipation des régimes en points qu'il réduit.
  const anticipations = [];
  // Le coefficient de surcote des régimes en points qu'il majore.
  const surcotesDesPoints = [];
  const majorationsDuHandicap = [];
  // La surcote des parents de la dernière pension en points liquidée, que
  // `completer.js` sert (`trimestresDeSurcoteParentale`).
  const ouvrirLaSurcoteDesParents = (periode, code, requis, trimestres) => {
    if (periode.avantages_non_contributifs.includes("surcote_parentale")) {
      surcotes.push({
        indice: pensions.length - 1,
        duree: trimestres - bonificationsHorsSurcote(
          moteur, periode, code, carriere, durees, [code], trimestres, requis,
          ouvrir.ageOuvertureCommun(moteur, periode, carriere)),
        seuil: requis,
      });
    }
  };
  // La durée et le seuil que la surcote de chaque pension oppose.
  const surcotes = [];
  // La pension des non-salariés agricoles, que la pension majorée de
  // référence relève.
  let agricole = null;
  // Les pensions de la caisse des navigants, ses deux tranches, que le talon
  // relève ensemble (`releverAuTalon`).
  const navigants = [];

  // Ce que les étapes de l'acquisition ont écrit, sous les noms que la
  // liquidation lit.
  const cumulCotisations = droits.cumulCotisations;
  const pointsAcquis = droits.pointsAcquis;
  const fiabilitePoints = droits.fiabilitePoints;
  const gratuitsAttribues = droits.gratuits;
  const trimestresParRegime = durees.trimestresParRegime;
  const bonificationsParRegime = durees.bonificationsParRegime;
  const cumulPlafonne = (table, membres) => durees.cumulPlafonne(table, membres);
  const majorationEnfants = durees.enfants;
  // Les trimestres de conjoint que le forfait agricole ne compte pas, lus une
  // fois : les autres régimes se liquident à part pour savoir s'ils servent
  // une pension (`trimestresDuConjointSansForfait`).
  let conjointSansForfait = null;
  const conjointHorsForfait = (code) => {
    if (conjointSansForfait === null) {
      conjointSansForfait = trimestresDuConjointSansForfait(moteur, carriere, durees, code,
        droits.codes, (autres) => liquiderChaqueRegime(moteur, releve, ouverture, contexte,
          autres, nationale, provisoire, servies).regimes);
    }
    return conjointSansForfait;
  };

  for (const code of codes) {
    // La durée tous régimes que le taux de ce régime lit : les périodes hors
    // de France y entrent, celles que sa famille retient (`etranger.js`) ;
    // jamais dans sa durée, qui proratise.
    const famille = familleDuRegime(moteur, code);
    const trimestres = durees.pourLeTaux(famille, nationale);
    const cumul = cumulCotisations.get(code) ?? 0.0;
    const regime = moteur.catalogue.obtenir(code);
    const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
    if (periode === null) {
      continue;
    }
    fiabiliteGlobale = Math.min(fiabiliteGlobale, regime.fiabilite);
    const membres = groupes.get(code) ?? [code];
    if (membres[0] !== code) {
      // Liquidé par le régime qui lui a succédé.
      continue;
    }

    if (periode.type_calcul === "points" || periode.type_calcul === "mixte") {
      const requisDuRegime = dureeDuRegimeEnPoints(
        moteur, periode, carriere, requisReference,
        droits.codes.some((base) => ouvrir.BASES_HORS_DE_L_ARTICLE_84.has(base)));
      if (periode.duree_requise_par_generation && regime.etage === "base") {
        requisDesPoints = Math.max(requisDesPoints, requisDuRegime);
      }
      if (periode.meilleures_annees_non_salaries) {
        // LA PENSION AGRICOLE DEPUIS 2026 n'est plus une somme de points :
        // voir `pensionDesNonSalariesAgricoles`.
        const pension = pensionDesNonSalariesAgricoles(
          moteur, periode, carriere, releve, code, trimestres,
          ageLiquidation, anneeLiquidation, ignorerPenaliteAge,
        );
        fiabiliteGlobale = Math.min(fiabiliteGlobale, pension.fiabilite);
        const coefficient = ignorerPenaliteAge ? 1.0 : abattementPoints(
          moteur, periode, carriere, trimestres, requisDuRegime, ageLiquidation,
          anneeLiquidation, durees.trimestresParRegime.get(code) ?? 0, false, null,
          durees, false, code);
        if (periode.avantages_non_contributifs.includes("pension_majoree_reference")) {
          agricole = eligibleAgricole(
            moteur, periode, carriere, releve, membres, trimestres, ageLiquidation,
            pensions.length, coefficient,
            regimesDuHandicap.has(code) || categories.tauxPleinDeLaCarriereLongue(
              moteur, code, carriere, parLaCarriereLongue(code)), conjointHorsForfait(code));
        }
        if (coefficient > 1.0) {
          surcotesDesPoints.push([code, coefficient]);
          pension.hors_ecretement = pension.montant * (1.0 - 1.0 / coefficient);
        }
        pensions.push(pension);
        ouvrirLaSurcoteDesParents(periode, code, requisDuRegime, trimestres);
        continue;
      }
      const fraction = code === retrep.REGIME_ADDITIONNEL
        ? retrep.pensionAdditionnelle(moteur, carriere, servies) : null;
      if (fraction !== null) {
        // LE RÉGIME ADDITIONNEL DES MAÎTRES n'est pas une somme de points :
        // une fraction de l'avantage temporaire ou des pensions, ou le capital
        // des cotisations sans l'ancienneté (R. 914-140 et R. 914-139,
        // `retrep.pensionAdditionnelle`).
        pensions.push({
          regime: code, montant: fraction.montant, type_calcul: periode.type_calcul,
          detail: fraction.detail, fiabilite: regime.fiabilite,
          ...(fraction.capital === undefined ? {} : { capital: fraction.capital }),
        });
        continue;
      }
      const minimumDExercice = periode.exercice_minimum_annees;
      if (minimumDExercice !== null && minimumDExercice !== undefined
          && anneesDExercice(moteur, carriere, code, periode.exercice_compte_depuis)
            < minimumDExercice - 1e-9) {
        // LA PRESTATION N'EST PAS ATTRIBUÉE à qui a exercé moins longtemps :
        // l'ASV, « aux médecins ayant exercé, pendant au moins un an, leur
        // activité professionnelle non-salariée dans le cadre des
        // conventions » (décret n° 72-968, article 7). Voir le Python.
        pensions.push({
          regime: code,
          montant: 0.0,
          type_calcul: periode.type_calcul,
          detail: "prestation non attribuée : moins "
            + (minimumDExercice === 1 ? "d'un an" : `de ${minimumDExercice} ans`)
            + " d'exercice sous convention (L. 645-1 ; "
            + (minimumDExercice === 1 ? "article R. 645-1 ; médecins : décret n° 72-968, article 7"
              : "décret n° 71-542, article 7") + ")",
          fiabilite: regime.fiabilite,
        });
        continue;
      }
      // LES DIX ANNÉES DE SERVICES de l'IGRANTE, les cinq de la tranche B de
      // Polynésie, sans lesquelles l'assuré n'a que le remboursement de ses
      // cotisations : `anciennete.js`.
      const refus = refusFauteDeServices(moteur, carriere, droits, periode, code, membres,
        regime) ?? refusDeLaCps(moteur, carriere, periode, code,
        ouvrir.dureesDeLaCps(moteur, periode, carriere), regime);
      if (refus !== null) {
        pensions.push(refus);
        continue;
      }
      let montant = 0.0;
      let fiabiliteRegime = regime.fiabilite;
      const details = [];

      let points = pointsAcquis.get(code) ?? 0.0;
      // L'ALLOCATION DES LIBÉRAUX D'AVANT 2004 n'est pas la somme de leurs
      // points : `allocationDesLiberaux`.
      const allocation = code === REGIME_DES_LIBERAUX
        ? allocationDesLiberaux(moteur, carriere, points) : null;
      if (allocation !== null) {
        points = allocation.points;
        fiabiliteRegime = Math.min(fiabiliteRegime, allocation.fiabilite);
        details.push(allocation.detail);
      }
      // Ce que vaut un point dans le montant, quand il a une valeur de
      // service : la part des points abattus s'y mesure.
      let serviceDesPoints = null;
      // Le rendement des cotisations revalorisées, quand il y en a : la part
      // des premières années que le report majore s'y mesure.
      let rendementDesCotisations = null;
      // BARÈME DU TRIMESTRE : la pension minière est la durée, majorée du
      // coefficient de l'article 131-1, multipliée par la valeur du trimestre
      // de la date d'effet. Voir le Python.
      const trimestre = (points && periode.bareme_trimestre)
        ? moteur.baremesTrimestre.valeurs(periode.bareme_trimestre, carriere.dateLiquidation)
        : null;
      if (trimestre !== null) {
        const [valeurTrimestre, coefficientDuree, fiabiliteTrimestre] = trimestre;
        montant += points * coefficientDuree * valeurTrimestre;
        fiabiliteRegime = Math.min(
          fiabiliteRegime, fiabiliteTrimestre, fiabilitePoints.get(code),
        );
        details.push(
          `${formatFixe(points, 2, true)} trimestres × coefficient de majoration de `
          + `la durée ${formatFixe(coefficientDuree, 3)} × valeur du trimestre `
          + `${sansZerosInutiles(valeurTrimestre, 2)} €`,
        );
      } else if (points) {
        let valeur = valeurDuPoint(moteur, periode.points_de ?? code, carriere.dateLiquidation);
        if (valeur === null && periode.valeur_point_euros !== null
            && periode.valeur_point_euros !== undefined) {
          // Valeur de service écrite dans la fiche, faute d'une série
          // certifiable dans `valeurs_point.csv`.
          valeur = [
            valeurPointFiche(moteur, periode, anneeLiquidation), Fiabilite.MOYENNE,
          ];
        }
        if (valeur !== null) {
          // LA VALEUR SELON LA GÉNÉRATION : la série est celle de la génération
          // de référence, que la fiche de la période multiplie pour les autres.
          const generation = coefficientDeGeneration(moteur, periode, carriere);
          // LA VALEUR PAR TRANCHE D'ACQUISITION (L. 645-5) : la formule
          // affiche la moyenne des valeurs, et le détail des tranches.
          const parTranche = serviceParTranche(moteur, periode, carriere, droits.points, code,
            valeur[0] * generation, anneeLiquidation, points);
          const service = parTranche === null ? valeur[0] * generation : parTranche.moyenne;
          const fiabiliteService = valeur[1];
          // COEFFICIENT DE DURÉE de la proportionnelle agricole : la pension
          // vaut « points × valeur du point × 37,5 / durée requise ».
          let coefficientDuree = 1.0;
          if (periode.bareme_points === "msa_proportionnelle") {
            const [requisMsa, fiabiliteDureeMsa] = ouvrir.dureeRequise(moteur, periode, carriere);
            if (fiabiliteDureeMsa !== null) {
              fiabiliteRegime = Math.min(fiabiliteRegime, fiabiliteDureeMsa);
            }
            if (requisMsa > 0) {
              coefficientDuree = 37.5 / (requisMsa / 4.0);
            }
          }
          montant += points * service * coefficientDuree;
          serviceDesPoints = service * coefficientDuree;
          fiabiliteRegime = Math.min(
            fiabiliteRegime, fiabiliteService, fiabilitePoints.get(code) ?? fiabiliteService,
          );
          const gratuits = (gratuitsAttribues.get(code) ?? [0.0, 0])[0];
          if (allocation === null) {
            // Un point qui vaut des dizaines d'euros (la CARMF, 77,14 €) s'écrit
            // à quatre décimales : à deux, la formule refaite s'écarterait de
            // quarante centimes de la ligne.
            details.push(
              `${formatFixe(points, service >= 50 ? 4 : 2, true)} points × valeur de service `
              + `${sansZerosInutiles(service, 6)} €`
              + (generation === 1.0 ? "" : ` (${sansZerosInutiles(valeur[0], 6)} € × `
                + `${sansZerosInutiles(generation, 6)} pour la génération)`)
              + (coefficientDuree === 1.0 ? "" : ` × ${formatFixe(coefficientDuree, 4)}`)
              + (parTranche === null ? "" : ` (moyenne : ${parTranche.texte})`)
              // Les points gratuits sont DANS le compte : la formule se refait
              // sur le total, et le lecteur voit ce qu'il n'a pas cotisé.
              + (!gratuits ? "" : ` (dont ${formatFixe(gratuits, 2, true)} points gratuits)`),
            );
          }
        }
      }

      // RÉGIME MIXTE : une part forfaitaire s'ajoute aux points — la retraite
      // forfaitaire agricole, qui vaut l'AVTS pour une carrière complète et
      // se proratise sur la durée (L. 732-24).
      if (periode.type_calcul === "mixte"
          && periode.pension_forfaitaire_annuelle !== null
          && periode.pension_forfaitaire_annuelle !== undefined) {
        const requisForfait = ouvrir.dureeRequise(moteur, periode, carriere)[0];
        const [proratisationForfait, fiabiliteProrataForfait] = dureeProratisation(
          moteur, periode, carriere, requisForfait);
        if (fiabiliteProrataForfait !== null) {
          fiabiliteRegime = Math.min(fiabiliteRegime, fiabiliteProrataForfait);
        }
        const conjoint = conjointHorsForfait(code);
        // Au prorata du « nombre d'années de cette activité » (R. 732-61 avant
        // 2026), que R. 732-63 énumère : les trimestres des enfants n'en sont pas.
        const acquis = Math.min(
          Math.max(0, (trimestresParRegime.get(code) ?? 0)
            - trimestresHorsForfait(carriere, durees, code, anneeLiquidation) - conjoint
            - (durees.horsAnnee.assurance.get(code) ?? 0)),
          proratisationForfait,
        );
        if (proratisationForfait > 0 && acquis > 0) {
          const effet = carriere.dateLiquidation;
          const [entier, fiabiliteForfait] = forfaitAgricoleEntier(
            moteur, periode, anneeLiquidation,
            effet.annee === anneeLiquidation ? effet.mois : 1);
          if (fiabiliteForfait !== null) {
            fiabiliteRegime = Math.min(fiabiliteRegime, fiabiliteForfait);
          }
          const forfait = entier * acquis / proratisationForfait;
          montant += forfait;
          details.push(
            `forfait ${formatFixe(forfait, 2, true)} € `
            + `(${acquis}/${proratisationForfait})`
            + (conjoint > 0 ? `, hors ${conjoint} trimestres de conjoint, pensionné `
              + "d'un autre régime (code rural, art. 1122)" : ""),
          );
        } else if (conjoint > 0) {
          details.push(`aucun forfait pour ${conjoint} trimestres de conjoint, `
            + "pensionné d'un autre régime (code rural, art. 1122)");
        }
      }

      // La pension que les cotisations de chaque année valent au régime des
      // exploitants, que les trimestres de leurs enfants lisent.
      const pensionsAgricoles = new Map();
      // Années sans prix d'achat connu : le rendement instantané prend le
      // relais, régime par régime et année par année. Une fiche qui emprunte
      // le barème du point d'un autre régime (`points_de`) en emprunte aussi
      // le rendement.
      if (cumul) {
        const [rendement, fiabiliteRendement] = moteur.rendements.rendement(
          periode.points_de ?? code, Math.min(anneeLiquidation, derniereAnnee(regime)),
        );
        montant += cumul * rendement;
        rendementDesCotisations = rendement;
        fiabiliteRegime = Math.min(fiabiliteRegime, fiabiliteRendement);
        details.push(
          `cotisations revalorisées ${formatFixe(cumul, 0, true)} € `
          + `× rendement ${formatPourcentage(rendement, 2)}`,
        );
        // LES ANNUITÉS DU CHEF D'AVANT 1981 : quinze points au moins, et une
        // de plus en 1968, 1969 et 1970 (`annuitesDuChefDAvant1981`).
        let cotisationsAgricoles = null;
        let valeurAgricole = null;
        let annuitesAgricoles = new Map();
        if (code === coordonner.REGIME_DES_NON_SALARIES_AGRICOLES) {
          valeurAgricole = valeurDuPoint(moteur, periode.points_de ?? code,
            carriere.dateLiquidation);
          if (valeurAgricole === null) {
            valeurAgricole = [valeurPointFiche(moteur, periode, anneeLiquidation),
              Fiabilite.MOYENNE];
          }
          let coefficientDuree = 1.0;
          if (periode.bareme_points === "msa_proportionnelle") {
            const requisMsa = ouvrir.dureeRequise(moteur, periode, carriere)[0];
            if (requisMsa > 0) {
              coefficientDuree = 37.5 / (requisMsa / 4.0);
            }
          }
          valeurAgricole = [valeurAgricole[0] * coefficientDuree, valeurAgricole[1]];
          cotisationsAgricoles = droits.cotisations
            .filter(([regimeDuCredit]) => regimeDuCredit === code)
            .map(([, annee, cotisation]) => [annee, cotisation]);
          annuitesAgricoles = acquerir.annuitesDuChefDAvant1981(moteur, carriere);
          if (annuitesAgricoles.size > 0 && valeurAgricole[0] > 0) {
            const pensions = pensionsDesAnneesAgricoles(
              cotisationsAgricoles, annuitesAgricoles, rendement, valeurAgricole[0]);
            let deChef = 0.0;
            let auRendement = 0.0;
            for (const [annee, cotisation] of cotisationsAgricoles) {
              if (annuitesAgricoles.has(annee)) {
                auRendement += cotisation * rendement;
              }
            }
            for (const [annee, pension] of pensions) {
              if (annuitesAgricoles.has(annee)) {
                deChef += pension;
              }
            }
            if (deChef > auRendement) {
              montant += deChef - auRendement;
              fiabiliteRegime = Math.min(fiabiliteRegime, valeurAgricole[1]);
              details.push(
                `annuités de chef d'avant 1981 : ${formatFixe(deChef / valeurAgricole[0], 2)} `
                + "points, quinze au moins par annuité, et une de plus en 1968, 1969 et "
                + `1970 (R. 732-69 ; décret n° 68-571), ${formatFixe(deChef - auRendement, 2, true)} `
                + "€ de plus que leur rendement",
              );
            }
            // La majoration lit la pension de chaque année, plancher compris.
            cotisationsAgricoles = [...pensions].map(([annee, pension]) =>
              [annee, rendement > 0 ? pension / rendement : 0.0]);
          }
          for (const [annee, cotisation] of cotisationsAgricoles) {
            pensionsAgricoles.set(annee,
              (pensionsAgricoles.get(annee) ?? 0.0) + cotisation * rendement);
          }
        }
        // LES POINTS DE CHEF DE 1952 À 1972 SE MAJORENT, pour les pensions
        // prises du 1er juillet 1986 au 31 décembre 2025 : voir le Python.
        if (code === coordonner.REGIME_DES_NON_SALARIES_AGRICOLES
            && carriere.dateLiquidation.rang >= MAJORATION_DE_1952_A_1972_DEPUIS.rang
            && carriere.dateLiquidation.rang < MAJORATION_DE_1952_A_1972_JUSQU_A.rang) {
          const valeur = valeurAgricole;
          const cotisations = cotisationsAgricoles;
          const chef = anneesDeLaMajorationDe1952A1972(
            [...new Set(cotisations.map(([annee]) => annee))].filter(
              (annee) => ["chef", "chef_secondaire"].includes(carriere.qualiteAgricole(annee))),
            annuitesAgricoles, carriere.dateLiquidation);
          const [majoration, taux, moyenne] = majorationDesPointsDe1952A1972DAvant2026(
            cotisations, chef, rendement, valeur[0]);
          if (majoration > 0) {
            montant += majoration;
            fiabiliteRegime = Math.min(fiabiliteRegime, valeur[1]);
            details.push(
              `majoration des points de chef de 1952 à 1972 ${formatFixe(majoration, 2, true)} € `
              + `(${formatPourcentage(taux, 2)} pour une moyenne de ${formatFixe(moyenne, 2)} `
              + "points par an, "
              + (carriere.dateLiquidation.rang >= MAJORATION_DE_1952_A_1972_CODIFIEE_DEPUIS.rang
                ? "D. 732-77" : "décret n° 86-1084, article 2")
              + ")",
            );
          }
        }
      }

      // LES TRIMESTRES D'ENFANTS DE L'EXPLOITANTE lui donnent aussi des points
      // (`pointsDesEnfantsAgricoles`), à la valeur que leur dernière année a.
      const enfantsAgricoles = pointsDesEnfantsAgricoles(durees, code, (annee) =>
        droits.points.reduce((somme, [regimeDuPoint, an, credites]) =>
          somme + (regimeDuPoint === code && an === annee ? credites : 0.0), 0.0));
      let pensionDesEnfants = 0.0;
      if (enfantsAgricoles !== null) {
        const parPoint = serviceDesPoints ?? 0.0;
        const auRendement = (pensionsAgricoles.get(enfantsAgricoles.annee) ?? 0.0)
          * enfantsAgricoles.trimestres / 4.0;
        const supplement = enfantsAgricoles.points * parPoint + auRendement;
        if (supplement > 0) {
          montant += supplement;
          pensionDesEnfants = supplement;
          details.push((auRendement > 0
            ? `${formatFixe(supplement, 2, true)} €`
            : `${formatFixe(enfantsAgricoles.points, 2, true)} points`)
            + ` pour ${enfantsAgricoles.trimestres} trimestres d'enfants, le quart de l'année `
            + `${enfantsAgricoles.annee} chacun (D. 732-74)`);
        }
      }

      fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabiliteRegime);
      const montantBrut = montant;
      let abattement = 1.0;
      // Les points qui gardent le coefficient pour âge, et ce coefficient,
      // quand il est plus sévère que celui des autres.
      let abattusALAge = null;
      // Les cotisations que le report majore, quand il n'en majore qu'une
      // part, et les années qui les portent.
      let majorees = null;
      if (!ignorerPenaliteAge) {
        abattement = abattementPoints(
          moteur, periode, carriere, trimestres, requisDuRegime, ageLiquidation,
          anneeLiquidation, trimestresParRegime.get(code) ?? 0,
          parLeHandicap(code) || (ouverture.parLArticle84?.has(code) ?? false)
            || auTauxPleinDOutreMer.has(code),
          parCategorie, durees, parLaCarriereLongue(code), code, provisoire,
          ouverture.sansLaBase?.has(code) ?? false,
          ouverture.sansLaTable?.has(code) ?? false,
          ouverture.sansLaDuree?.has(code) ?? false,
        );
        // LA TRANCHE C D'AVANT 2016 GARDE LE COEFFICIENT POUR ÂGE, même au
        // taux plein : voir le Python. Le coefficient affiché est celui de la
        // pension entière, moyenne des deux pondérée par leurs montants.
        const abattus = droits.pointsAbattus.get(code) ?? 0.0;
        if (abattus > 0 && serviceDesPoints !== null && montant > 0) {
          const pourAge = coefficientPourAge(moteur, periode, carriere, ageLiquidation);
          if (pourAge < abattement) {
            const part = Math.min(1.0, (abattus * serviceDesPoints) / montant);
            abattement = abattement * (1.0 - part) + pourAge * part;
            abattusALAge = [abattus, pourAge];
          }
        }
        // LE REPORT NE MAJORE QUE LES PREMIÈRES ANNÉES de cotisation à la
        // Cipav, que LE COMPTE ARRÊTÉ à 65 ans à la CAVEC : voir
        // `premieresAnneesMajorees` et `compteArreteMajore`. Le coefficient
        // affiché est celui de la pension entière.
        if (abattement > 1.0 && montant > 0
            && (rendementDesCotisations !== null || serviceDesPoints !== null)) {
          majorees = compteArreteMajore(
            moteur, periode, carriere, droits.cotisations, code, droits.points)
            ?? premieresAnneesMajorees(
              moteur, periode, carriere, droits.cotisations, code, droits.points);
          if (majorees !== null) {
            const part = Math.min(1.0, (majorees.cotisations * (rendementDesCotisations ?? 0.0)
              + majorees.points * (serviceDesPoints ?? 0.0)) / montant);
            abattement = 1.0 + (abattement - 1.0) * part;
          }
        }
        montant *= abattement;
      }
      let detail = formulePoints(details, abattement);
      const report = majorationDuReport(
        moteur, periode, carriere, droits, code, rendementDesCotisations, serviceDesPoints);
      if (report !== null) {
        // La majoration REMPLACE les points d'après l'âge : la pension est
        // celle des points acquis à l'âge, majorée (`majorationDuReport`) ;
        // sans la majoration quand le contexte neutralise décote et surcote.
        if (ignorerPenaliteAge) {
          report.montant = 0.0;
          report.plafonnee = false;
        }
        montant = report.pensionALAge + report.montant;
        const termes = [];
        if (rendementDesCotisations !== null) {
          termes.push(`cotisations revalorisées ${formatFixe(report.cotisationsALAge, 0, true)} € `
            + `× rendement ${formatPourcentage(rendementDesCotisations, 2)} (acquises à 60 ans)`);
        }
        if (serviceDesPoints !== null && report.pointsALAge > 0) {
          termes.push(`${formatFixe(report.pointsALAge, 2, true)} points × valeur de service `
            + `${sansZerosInutiles(serviceDesPoints, 6)} € (acquis à 60 ans)`);
        }
        detail = termes.join(" + ")
          + `, majoration du report de ${report.trimestres} `
          + `trimestre${report.trimestres > 1 ? "s" : ""}`
          + (report.plafonnee
            ? `, plafonnée à 20 % de la pension à 60 ans ${formatFixe(report.pensionALAge, 2, true)} €`
            : ` × ${formatPourcentage(report.parTrimestre, 0)} du salaire de la dernière année `
              + `${formatFixe(report.salaire, 2, true)} €`)
          + ` : ${formatFixe(report.montant, 2, true)} €`;
      }
      if (majorees !== null) {
        detail += ", la majoration portant sur "
          + (majorees.points > 0 ? "les seuls points " : "les seules cotisations ")
          + majorees.lesquels;
      }
      if (abattusALAge !== null) {
        detail += `, dont ${formatFixe(abattusALAge[0], 2, true)} points de la tranche C `
          + `d'avant 2016 au coefficient pour âge ${formatFixe(abattusALAge[1], 4)}`;
      }
      // Les années qu'aucun prix d'achat ne couvre encore passent par le
      // rendement : le seuil se compare aux points que vaut TOUT le montant.
      let pointsTotaux = points;
      let capital = null;
      const seuilCapital = periode.capital_seuil_points;
      if (seuilCapital !== null && seuilCapital !== undefined) {
        const valeurSeuil = valeurDuPoint(moteur, periode.points_de ?? code, carriere.dateLiquidation);
        if (valeurSeuil !== null && valeurSeuil[0] > 0) {
          pointsTotaux = montantBrut / valeurSeuil[0];
        }
      }
      if (seuilCapital !== null && seuilCapital !== undefined
          && pointsTotaux > 0 && pointsTotaux < seuilCapital) {
        // SOUS LE SEUIL, UN CAPITAL (décret n° 2004-569, art. 9), en une
        // fois, ou en deux près du seuil depuis mai 2019. Le montant annuel
        // reste celui de la rente dont le capital est l'équivalent actuariel.
        const versee = prestationRafp(
          montant, pointsTotaux, seuilCapital, ageLiquidation,
          carriere.dateDeLAge(ageLiquidation), moisApresLeDepart(carriere, ageLiquidation));
        capital = versee.capital;
        if (versee.forme === "capital") {
          detail += ` ; versé en capital, ${formatFixe(capital, 0, true)} € en une fois `
            + `(moins de ${formatFixe(seuilCapital, 0, true)} points)`;
        } else {
          detail += ` ; versé en capital, ${formatFixe(capital, 0, true)} € en deux fois, `
            + `${formatFixe(versee.premiere_fraction, 0, true)} € à la liquidation et le `
            + `solde le ${ORDINAUX[versee.mois_du_solde]} mois qui la suit `
            + `(de ${formatFixe(versee.seuil_du_fractionnement, 0, true)} à `
            + `${formatFixe(seuilCapital - 1, 0, true)} points)`;
        }
      }
      if (periode.type_calcul === "mixte"
          && periode.avantages_non_contributifs.includes("pension_majoree_reference")) {
        agricole = eligibleAgricole(
          moteur, periode, carriere, releve, membres, trimestres, ageLiquidation,
          pensions.length, abattement,
          regimesDuHandicap.has(code) || categories.tauxPleinDeLaCarriereLongue(
            moteur, code, carriere, parLaCarriereLongue(code)), conjointHorsForfait(code),
          pensionDesEnfants);
      }
      if (periode.rente_ou_capital === "ravgdt" && montantBrut > 0) {
        // LA RENTE OU LE CAPITAL DU GÉRANT DE DÉBIT DE TABAC : les points que
        // vaut tout le montant, ceux d'avant 2005 au rendement compris.
        // Sans point compté depuis 2005, la valeur de service de la fiche.
        const service = serviceDesPoints
          ?? valeurDuPoint(moteur, periode.points_de ?? code, carriere.dateLiquidation)?.[0]
          ?? valeurPointFiche(moteur, periode, anneeLiquidation);
        const servie = service > 0
          ? renteOuCapitalTabac(moteur, carriere, code, montantBrut / service) : null;
        if (servie !== null) {
          montant *= servie.facteur;
          detail += servie.texte;
          if (servie.annuites !== null) {
            capital = servie.annuites * montant;
            detail += `, ${formatFixe(capital, 2, true)} €`;
          }
        }
      }
      // LA GRILLE DE L'EXERCICE : les points de la pension, et ceux de chaque
      // année d'acquisition, que la pension servie suit (`valeurDeLExercice`).
      const ficheGrille = ficheDeLaGrille(regime);
      let pointsDeLaGrille = null;
      if (ficheGrille !== null && points > 0) {
        const parAnnee = new Map();
        for (const [regimeDuPoint, annee, credites] of droits.points) {
          if (regimeDuPoint === code) {
            parAnnee.set(annee, (parAnnee.get(annee) ?? 0.0) + credites);
          }
        }
        pointsDeLaGrille = [points, [...parAnnee.entries()].sort((a, b) => a[0] - b[0])];
      }
      const reversionDuRegime = moteur.reversions.ficheDuRegime(code)?.id;
      pensions.push({
        regime: code,
        montant,
        type_calcul: periode.type_calcul,
        detail,
        fiabilite: fiabiliteRegime,
        ...(pointsDeLaGrille === null ? {} : { points_de_la_grille: pointsDeLaGrille }),
        // Des majorations d'un départ retardé, R. 173-7 n'écarte du plafond du
        // minimum contributif que celles qui paient une durée d'assurance.
        hors_ecretement: montantBrut * (periode.surcote_points === "ircantec"
          ? majorationsIrcantec(
            moteur, periode, carriere, trimestres, requisDuRegime, ageLiquidation)[1]
          : periode.surcote_points === "regime_general" ? Math.max(0.0, abattement - 1.0) : 0.0),
        // Le capital versé en une fois, que la réversion lit : il n'y en a
        // pas après lui (fiche `reversion_rafp`). Absent pour une rente.
        ...(capital === null ? {} : { capital }),
        // Le coefficient que la réversion du régime reprend : l'abattement des
        // complémentaires des indépendants (règlement du RCI, article 20), le
        // coefficient d'anticipation de l'Agirc-Arrco, la minoration ou la
        // majoration du médecin (CARMF et ASV).
        ...(abattement > 0.0 && (REVERSIONS_DES_MEDECINS.includes(reversionDuRegime)
          || (abattement < 1.0 && REVERSIONS_SANS_MINORATION.includes(reversionDuRegime)))
          ? { abattement_des_points: abattement } : {}),
      });
      if (periode.avantages_non_contributifs.includes("minimum_de_pension_cafat")) {
        const minimum = minimumDePensionCafat(moteur, carriere);
        if (minimum !== null) {
          eligiblesMinimumDesCaisses.push({
            indice: pensions.length - 1, code: "minimum_de_pension_cafat", minimum });
        }
      }
      if (abattement > 0.0 && abattement < 1.0) {
        anticipations.push([code, abattement]);
      } else if (abattement > 1.0) {
        surcotesDesPoints.push([code, abattement]);
      }
      ouvrirLaSurcoteDesParents(periode, code, requisDuRegime, trimestres);
      continue;
    }

    // Les durées que la CPS de Polynésie compte au mois, et oppose chacune à sa condition.
    const cps = ouvrir.dureesDeLaCps(moteur, periode, carriere);
    const sousCinqAnnees = refusDeLaCps(moteur, carriere, periode, code, cps, regime);
    if (sousCinqAnnees !== null) {
      pensions.push(sousCinqAnnees);
      continue;
    }

    const assuranceMinimum = periode.assurance_minimum_trimestres;
    if (assuranceMinimum !== null && assuranceMinimum !== undefined
        && cumulPlafonne("assurance", membres) < assuranceMinimum - 1e-9) {
      // AUCUNE PENSION SOUS LA DURÉE MINIMALE : à Mayotte, de 1992 à 2002,
      // la pension proportionnelle veut 20 trimestres, sous lesquels
      // l'assuré « sera remboursé de la part salariale des cotisations
      // versées » (décret n° 87-175, articles 2 et 27), que le modèle ne
      // porte pas.
      pensions.push({
        regime: code,
        montant: 0.0,
        type_calcul: periode.type_calcul,
        detail: `pension non attribuée : moins de ${assuranceMinimum} trimestres `
          + "d'assurance (décret n° 87-175, articles 2 et 27) ; le remboursement "
          + "de la part salariale des cotisations n'est pas porté",
        fiabilite: regime.fiabilite,
      });
      continue;
    }

    // Régimes en annuités.
    // Régimes en annuités — et régimes FORFAITAIRES, dont la pension ne dépend
    // pas du revenu mais de la seule durée. Le second cas se traite comme le
    // premier en remplaçant le salaire de référence par le montant
    // forfaitaire. Faute de ce montant, la fiche retombait sur la moyenne des
    // revenus, c'est-à-dire sur un taux de remplacement de 100 %.
    const plafonner = ["plafonnee", "tranche_1", "tranche_a"].includes(periode.assiette);
    const indicePension = pensions.length;
    // LA PENSION DES CULTES EN DEUX FRACTIONS (`cultes.js`) : ce qui suit ne
    // calcule que celle des périodes d'après 1997, sur leur salaire annuel
    // moyen et leur durée ; l'autre s'y ajoute plus bas.
    const dureesCultes = periode.fractions_des_cultes
      ? cultes.durees(durees, membres, anneeLiquidation >= cultes.ALIGNEMENT)
      : null;
    const forfaitaire = periode.pension_forfaitaire_annuelle !== null
      && periode.pension_forfaitaire_annuelle !== undefined;
    const enfantsMajores = majorationEnfants !== null ? carriere.nombre_enfants : 0;
    // LES ANNÉES D'UN ANCIEN EXPLOITANT : depuis 2026, la part des vingt-cinq
    // que R. 173-3-2 laisse aux régimes alignés. Celles d'un travailleur
    // migrant : la pension proratisée les réduit aussi au prorata des périodes
    // étrangères équivalentes.
    const anneesAlignees = !forfaitaire && (periode.salaire_reference === "25_meilleures_annees"
      || periode.salaire_reference === "10_meilleures_annees")
      ? anneesDesRegimesAlignes(moteur, carriere, releve, membres, nombreDAnneesRetenues(
        moteur, periode, carriere, carriere.annee_naissance, enfantsMajores),
      nationale ? 0 : trimestresEtrangersAuSalaireMoyen(moteur, carriere, durees, famille))
      : null;
    // Les régimes éteints dont ce régime compte les trimestres à sa durée :
    // les assurances sociales de 1930 à 1944 (`regimesRepris`).
    const repris = regimesRepris(moteur, membres, droits.codes, durees);
    const membresDeLaDuree = [...membres, ...repris];
    const salaireDesLignes = (vue) => salaireDeReference(
      moteur, code, vue, periode, anneeLiquidation, plafonner,
      carriere.annee_naissance, avpf, membres, enfantsMajores,
      dureesCultes === null ? null : cultes.ALIGNEMENT,
      anneesAlignees === null ? null : anneesAlignees[0],
      false, false, null, repris,
    );
    let salaireReference = forfaitaire
      ? forfaitALaLiquidation(moteur, code, periode, carriere, anneeLiquidation,
        (fiabilite) => { fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabilite); })
      : salaireDesLignes(carriere);
    // L'ABATTEMENT DES MARINS (R. 11, 3°) : au-delà de huit fois le traitement
    // de l'indice 100 à la date d'effet, la portion du salaire « n'est comptée
    // que pour moitié ». Voir `plafondDuSalaireDeReference`.
    const salaireAvantAbattement = salaireReference;
    const plafondDuSalaire = plafondDuSalaireDeReference(
      moteur, periode, anneeLiquidation,
      (carriere.age_liquidation !== null && carriere.age_liquidation !== undefined
        && anneeLiquidation === carriere.anneeLiquidation) ? carriere.moisLiquidation : 1);
    if (plafondDuSalaire !== null) {
      salaireReference = abattreAuDelaDuPlafond(
        salaireReference, plafondDuSalaire, periode.part_au_dela_du_plafond);
    }
    const [requis, fiabiliteDuree] = ouvrir.dureeRequise(moteur, periode, carriere);
    if (fiabiliteDuree !== null) {
      fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabiliteDuree);
    }
    trimestresRequis = Math.max(trimestresRequis, requis);
    // Le dénominateur de la PRORATISATION n'est pas la durée requise :
    // l'article R. 351-6 en fixe une autre, plus courte pour les générations
    // d'avant 1949. Confondre les deux retirait à un assuré né en 1945 avec
    // 156 trimestres les 2,5 % que 156/160 lui coûte, là où 156/154 lui donne
    // le coefficient plein.
    const [proratisation, fiabiliteProratisation] = dureeProratisation(
      moteur, periode, carriere, requis,
    );
    if (fiabiliteProratisation !== null) {
      fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabiliteProratisation);
    }
    // LA PENSION DE COORDINATION de l'agent qu'un régime spécial n'a pas pensionné, liquidée
    // avec celle du régime général : voir `pensionDeCoordination`.
    const coordination = pensionDeCoordination(moteur, carriere, durees, membresDeLaDuree,
      proratisation, (lignes) => salaireDesLignes(carriere.avecLignes(lignes)));
    if (coordination !== null) {
      salaireReference = coordination.salaire;
    }
    // LA PRIME SOUMISE À RETENUE du policier, de l'aide-soignant, du
    // sapeur-pompier professionnel (`primes.js`) : le traitement majoré, ou
    // un supplément que l'étape qui complète ajoute. Voir le Python.
    const primeDeLaPension = REGIMES_CODE_DES_PENSIONS.has(code) && !forfaitaire
      ? primes.primeDeLaPension(moteur, code, carriere, anneeLiquidation, durees,
        proratisation)
      : null;
    const traitementLiquide = salaireReference;
    if (primeDeLaPension !== null) {
      fiabiliteGlobale = Math.min(fiabiliteGlobale, primeDeLaPension.fiabilite);
      if (primeDeLaPension.nature === "traitement") {
        salaireReference *= 1.0 + primeDeLaPension.part;
      }
    }
    // Le numérateur n'est pas le même selon le régime : services et
    // bonifications dans la fonction publique (L. 13), durée d'assurance
    // partout ailleurs (R. 351-1). Les membres d'un groupe liquidé ensemble
    // se somment ANNÉE PAR ANNÉE : deux activités cumulées dans deux régimes
    // alignés ne valident pas huit trimestres la même année. La caisse des
    // navigants liquide ses annuités « validées à titre onéreux », et oppose à la
    // décote ses « services valables » (R. 6527-43 et R. 6527-22 du code des
    // transports).
    const desNavigants = REGIMES_DES_NAVIGANTS.includes(code);
    const acquisParRegime = desNavigants ? "cotises"
      : moteur.catalogue.obtenir(code).famille === "fonction_publique"
        ? "services" : "assurance";
    // Le plafond est la durée requise, que les BONIFICATIONS seules peuvent
    // dépasser, dans la limite d'un taux : « Le pourcentage maximum fixé à
    // l'article L 13 peut-être augmenté de cinq points du chef des
    // bonifications » (L. 12 CPCMR).
    const bonifications = (periode.taux_maximum_bonifie && periode.taux_plein)
      ? membres.reduce((somme, m) => somme + (bonificationsParRegime.get(m) ?? 0), 0)
        + durees.bonificationsDesEmplois(membres)
      : 0;
    // Le code des pensions compte ses services au jour, et ne les arrondit
    // qu'au décompte final (R. 26 ; fiche decompte_des_services_fonction_publique).
    const auJour = dureesCultes === null && durees.auJour(membres);
    // LE CODE DE 1948 : la pension d'ancienneté ou proportionnelle, et ses
    // services aux cinq sixièmes (loi n° 48-1450, art. 6 et 16 ;
    // `servicesDuCodeDe1948`).
    const code1948 = auJour && dureesCultes === null
      ? servicesDuCodeDe1948(moteur, durees, membres,
        () => ouvrir.derogationActive(moteur, periode, carriere) !== null,
        () => ouvrir.servicesDuDroitDe1948(moteur, carriere))
      : null;
    if (code1948 !== null && code1948.proportionnelle) {
      proportionnelles.push(indicePension);
    }
    let numerateur = dureesCultes !== null
      ? dureesCultes.depuis1998
      : (code1948 !== null ? code1948.trimestres
        : (auJour ? durees.servicesLiquidables(membres)
          : cumulPlafonne(acquisParRegime, membresDeLaDuree)));
    // LES ANNÉES DE STAGE ne comptent pas : l'agent des chemins de fer
    // secondaires n'est affilié qu'après un an de service (loi du 22 juillet
    // 1922, article 3 ; `annees_de_stage` du fichier du régime).
    if (periode.annees_de_stage) {
      numerateur = Math.max(0, numerateur - 4 * periode.annees_de_stage);
    }
    if (cps !== null) {
      numerateur = cps.propres;
    }
    // LES ANNÉES D'EXERCICE de l'avocat, jusqu'en 2003, et non ses trimestres.
    if (periode.exercice_a_l_annee) {
      numerateur = ouvrir.trimestresDesAnneesDExercice(moteur, periode, carriere);
    }
    // La durée d'assurance que sa décote lit, au jour, sans arrondi (L. 14, I).
    const ecartAuJour = auJour && durees.dureeAuJour(membres)
      ? durees.ecartAuJourDe(membres) : 0.0;
    // Le régime spécial compté au jour liquide déjà ses seuls services et
    // bonifications (`servicesLiquidables`) : rien à retirer.
    if (dureesCultes === null && majorationEnfants !== null && !auJour
        && moteur.catalogue.obtenir(code).famille === "special") {
      // La majoration de durée n'entre pas aux services d'un régime spécial,
      // qui liquide ses services et ses bonifications : voir liquider.py.
      const portes = majorationEnfants.parRegime();
      for (const m of membres) {
        if (portes.has(m)) {
          const [accordes, services] = portes.get(m);
          numerateur -= accordes - services;
        }
      }
    }
    // Ce que l'emploi classé ajoute à la seule durée que ce régime oppose à sa
    // décote ; et sa bonification, aux services, sous le pourcentage maximum.
    const majorationsEmplois = durees.majorationsDesEmplois(membres);
    if (dureesCultes === null) {
      numerateur += durees.servicesDesEmplois(membres);
    }
    let allocationViagere = false;
    if (periode.annuites_au_taux_de_leur_annee && dureesCultes === null && !auJour) {
      // L'ANNUITÉ AU TAUX DE SON MANDAT, à la caisse du CESE (article 17 de
      // son règlement) : voir liquider.py.
      numerateur = annuitesAuTauxDeLeurAnnee(
        moteur, code, carriere, durees, membres, proratisation, numerateur,
        periode.allocation_viagere ?? null);
      allocationViagere = enAllocationViagere(moteur, code, durees, membres,
        periode.allocation_viagere ?? null);
    }
    // LES NAVIGANTS ont leur limite d'annuités, qui n'est pas la durée du taux
    // plein depuis 2012 : voir `limiteDesAnnuites`.
    const limiteNavigants = desNavigants ? 4 * limiteDesAnnuites(moteur, carriere) : null;
    let trimestresRegime = limiteNavigants !== null
      ? Math.min(numerateur, limiteNavigants)
      : Math.min(pourMoitieAuDela(numerateur, periode.trimestres_pour_moitie_au_dela),
        proratisation + bonifications);
    // Rapport des trimestres liquidables à la durée requise, borné au taux
    // maximum — 80/75 avec des bonifications, un sans elles.
    const rapportMaximum = limiteNavigants !== null
      ? Math.max(1.0, limiteNavigants / proratisation)
      : (bonifications ? periode.taux_maximum_bonifie / periode.taux_plein : 1.0);
    if (!ignorerPenaliteAge) {
      // DURÉE LIQUIDABLE PLAFONNÉE PAR L'ÂGE, celle des marins : une pénalité d'âge,
      // comme la décote, que des droits acquis ignorent.
      trimestresRegime = plafonneeAvantUnAge(periode, ageLiquidation, trimestresRegime);
    }
    if (periode.trimestres_retenus_maximum != null) {
      // LA DURÉE RETENUE MONTE PLUS LENTEMENT QUE LE DÉNOMINATEUR. De 1972 à
      // 1974, « la pension est égale à autant de cent cinquantièmes de la
      // pension calculée selon les taux prévus […] que l'assuré justifie de
      // trimestres d'assurance, dans la limite de 128 » en 1972, de 136 en
      // 1973, de 144 en 1974 (décret n° 45-0179, article 72-1 ; décret
      // n° 50-1225, article 59-1, aux salariés agricoles).
      trimestresRegime = Math.min(trimestresRegime, periode.trimestres_retenus_maximum);
    }
    // Le maximum des pensions du régime au taux plein, et sa fiabilité :
    // l'ajournement, le taux acquis ou la surcote le multiplient.
    const maximum = pensionMaximale(moteur, code, carriere);

    let taux = periode.taux_plein || 0.5;
    // La version de la retraite pour invalidité, quand ce régime du code des
    // pensions liquide à la radiation des cadres pour invalidité.
    const pourInvalidite = invalidite.retraitePourInvalidite(moteur, code, carriere);
    // Part du taux qui vient de la surcote : le minimum contributif se
    // compare à la pension AVANT surcote, il faut donc pouvoir la retirer.
    let coefficientSurcote = 1.0;
    // La part de ce coefficient qui multiplie aussi le maximum des pensions
    // « opposable à l'assuré » : celle de l'ajournement d'avant 1983 ou du taux
    // acquis au 31 mars 1983, non celle de la surcote.
    let coefficientDuMaximum = 1.0;
    // Ce que la surcote que R. 173-7 écarte du plafond du minimum contributif ajoute
    // à la pension d'avant elle : ses trimestres cotisés après l'âge légal et au-delà
    // de la durée du régime général.
    let surcoteEcartee = 0.0;
    // La pension de ce régime porte-t-elle la majoration des assurés handicapés ?
    // Celle qu'ils prennent par anticipation, et celle du fonctionnaire et de
    // l'agent des deux théâtres qui en a les durées et part à l'âge des autres.
    const majoreDuHandicap = regimesDuHandicap.has(code)
      || (invalidite.majoreSansAnticipation(moteur, code, carriere, requis,
        durees.etranger === null ? null
          : [durees.etranger.cotises[famille], durees.etranger.pourLeTaux[famille]])
        && ouvrir.droitMilitaire(moteur, periode, carriere) === null);
    // L'agent invalide ou handicapé de l'Opéra et de la Comédie-Française, que
    // sa décote n'atteint pas (décrets n° 68-382, article 14, II, et n° 68-960,
    // article 12, II).
    const dispense = regimesSpeciaux.dispenseDeDecote(moteur, code, carriere);
    // Trimestres de décote effectivement retenus : la condition d'ouverture
    // du minimum garanti en dépend, sauf quand ce handicap seul les écarte,
    // sans les durées du départ anticipé.
    let trimestresDecote = 0.0;
    let dispenseDuHandicap = false;
    // Âge d'annulation de la décote, que l'ouverture transitoire du minimum
    // garanti minore.
    let ageAnnulation = null;
    // Le facteur dont la décote réduit le taux : la fraction d'avant 1998 des
    // cultes subit la même (décret n° 2006-1325, art. 2, II).
    let facteurDecote = 1.0;
    // La durée du régime avant sa majoration après l'âge du taux plein, quand
    // elle a été majorée : le détail la dit.
    let dureeNonMajoree = null;
    // La bonification des années au-delà de la durée, à la CPS de Polynésie.
    let bonification = 0.0;
    if (!ignorerPenaliteAge) {
      const [decote, ageAnnulationPeriode, fiabiliteDecote] = decoteOpposable(
        moteur, periode, carriere, anneeLiquidation,
      );
      ageAnnulation = ageAnnulationPeriode;
      trimestresDecote = trimestresDeDecote(
        moteur, periode, carriere, trimestres + majorationsEmplois + ecartAuJour, requis,
        ageLiquidation, ageAnnulation,
        desNavigants ? cumulPlafonne("assurance", membresDeLaDuree)
          : cps === null ? numerateur : Math.floor(cps.suffisante + 1e-9),
      );
      if (auJour && durees.dureeAuJour(membres) && trimestresRegime >= proratisation
          && durees.decompteDe(membres).parametres.decote_ecartee_au_maximum !== false) {
        // La pension que l'arrondi du décompte final porte au pourcentage
        // maximum ne subit pas de décote (Conseil d'État, 2 février 2010,
        // n° 311495). Voir liquider.py.
        trimestresDecote = 0.0;
      }
      if (tauxPleinDesFemmes(periode, carriere, cumulPlafonne, ageLiquidation)
          || invalidite.tauxPleinDeLInapte(moteur, code, carriere, ageLiquidation)
          || categories.tauxPleinParCategorie(
            moteur, code, carriere, durees, ageLiquidation, ouverture) !== null
          || pourInvalidite !== null
          || regimesDuHandicap.has(code)
          || (carriere.au_deces && !ouvrir.abattueAuDeces(moteur, periode, carriere))
          || (invalidite.sansDecoteDuFonctionnaire(moteur, code, carriere)
            && ouvrir.droitMilitaire(moteur, periode, carriere) === null)
          || ieg.sansDecote(moteur, code, carriere)
          || dispense === regimesSpeciaux.INVALIDITE) {
        // Le taux de soixante-cinq ans des femmes d'avant 1983 ; le taux plein
        // de l'inapte, quelle que soit sa durée (L. 351-8, 2°), et celui des
        // catégories des 3° à 5° (`categories.js`) ; la pension du
        // fonctionnaire mis à la retraite pour invalidité, sans décote (L. 14, I) ;
        // le départ anticipé des assurés handicapés, au taux plein ; le
        // fonctionnaire handicapé, sans coefficient de minoration (L. 14, I) ;
        // l'agent des IEG, invalide ou handicapé (annexe 3, article 10, I) ;
        // l'agent invalide de l'Opéra ou de la Comédie-Française ;
        // la pension que l'assuré eût obtenue à son décès, au taux de
        // l'inaptitude (R. 353-6) et sans coefficient de minoration (L. 14, I).
        trimestresDecote = 0.0;
      } else if (trimestresDecote > 0 && dispense === regimesSpeciaux.HANDICAP) {
        trimestresDecote = 0.0;
        dispenseDuHandicap = !majoreDuHandicap;
      }
      const partDeLAge = cps === null ? 0.0 : abattementDeLAgeDeLaCps(
        moteur, periode, carriere, cps.suffisante, requis, ageLiquidation);
      if (decote && (trimestresDecote > 0 || partDeLAge > 0)) {
        // Les régimes sans décote (fonction publique avant 2004, régimes
        // spéciaux avant 2008) ne subissent que la proratisation.
        if (fiabiliteDecote !== null) {
          fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabiliteDecote);
        }
        facteurDecote = Math.max(0.0, 1.0 - decote * trimestresDecote - partDeLAge);
        taux *= facteurDecote;
      }
      // L'abattement d'un départ de la CCI de Paris avant l'âge de son titre
      // (`ouvrir.departsDuReglementCciParis`).
      const abattementCci = ouvrir.departsDuReglementCciParis(moteur, periode, carriere)
        ?.abattement(ageLiquidation) ?? 0.0;
      if (abattementCci > 0) {
        facteurDecote *= 1.0 - abattementCci;
        taux *= 1.0 - abattementCci;
      }
      // La pension des navigants prise entre quarante-cinq et cinquante ans
      // (`minorationDesNavigants`).
      // L'inapte entre en jouissance sans coefficient (R. 426-15-1, 1984).
      const minorationNavigants = pourInvalidite !== null || carriere.au_deces ? 1.0
        : minorationDesNavigants(moteur, periode, carriere, ageLiquidation);
      if (minorationNavigants < 1.0) {
        facteurDecote *= minorationNavigants;
        taux *= minorationNavigants;
      }
      if (periode.majoration_d_ajournement && decote) {
        // Avant le 1er avril 1983, le taux croît avec l'âge seul, au-delà de
        // soixante-cinq ans comme en deçà.
        const ajournement = ecartAuTauxPlein(
          moteur, periode, carriere, ageLiquidation, ageAnnulation,
        );
        if (ajournement > 0) {
          coefficientSurcote = 1.0 + decote * ajournement;
          coefficientDuMaximum = coefficientSurcote;
          taux *= coefficientSurcote;
        }
      }
      // La durée majorée après l'âge du taux plein, puis la garantie du taux
      // acquis au 31 mars 1983 : la Cnav compare la pension à 50 % sur la
      // durée corrigée et celle du taux acquis sur la durée non corrigée
      // (circulaire n° 8/89, point 21), et sert la plus forte, chacune ramenée
      // à son maximum (circulaire n° 22/83, point 313).
      const majores = dureeMajoreeApresTauxPlein(
        moteur, periode, carriere, durees, membres, trimestresRegime,
        proratisation, ageAnnulation,
      );
      const acquis = tauxAcquisAu31Mars1983(moteur, periode, carriere);
      if (acquis !== null && tauxAcquisLEmporte(
        acquis, trimestresRegime, taux, majores,
        maximum === null || salaireReference <= 0 ? null
          : maximum[0] * proratisation / salaireReference,
        periode.taux_plein || 0.5, coefficientSurcote)) {
        coefficientSurcote = acquis / (periode.taux_plein || 0.5);
        coefficientDuMaximum = coefficientSurcote;
        taux = acquis;
      } else if (majores > trimestresRegime) {
        dureeNonMajoree = trimestresRegime;
        trimestresRegime = majores;
      }
      // La surcote ne récompense que les trimestres COTISÉS APRÈS l'âge
      // légal ET au-delà de la durée requise.
      // Elle se compte depuis l'âge légal de droit commun — pour l'emploi
      // classé, depuis l'âge anticipé ou minoré majoré de cinq ou dix ans
      // (XXIV, D, de la loi du 14 avril 2023) —, et le militaire n'en a
      // aucune : le III de l'article L. 14 ne la donne qu'au « fonctionnaire
      // civil ». Les bonifications des emplois classés n'y comptent pas, au
      // régime que nomme leur fiche (`bonificationsHorsSurcote`).
      // Le régime spécial et le code des pensions comptés au jour lisent leurs
      // « trimestres entiers » d'une durée d'assurance comptée au jour (L. 14,
      // I et III ; SNCF, décret n° 2008-639, article 13, II et III). Les régimes
      // spéciaux réformés en 2008 et la Banque de France l'arrondissent une fois
      // leurs trimestres comptés (`trimestresDeSurcoteRegimesSpeciaux`,
      // `coefficientSurcoteBanqueDeFrance`).
      const ageOuverture = ouvrir.ageSurcote(moteur, periode, carriere);
      // Le seuil au-delà duquel elle se compte : la durée requise, et cent
      // soixante trimestres au moins aux régimes spéciaux réformés en 2008.
      const seuil = Math.max(requis, periode.surcote_seuil_minimal ?? 0);
      const horsSurcote = bonificationsHorsSurcote(moteur, periode, code, carriere, durees,
        membres, trimestres, seuil, ageOuverture);
      let dureeDeLaSurcote = trimestres - horsSurcote;
      if (auJour && ["special", "fonction_publique"].includes(
        moteur.catalogue.obtenir(code).famille)) {
        dureeDeLaSurcote += ecartAuJour;
        if (!surcoteParmiLesDerniers(periode)) {
          dureeDeLaSurcote = Math.floor(dureeDeLaSurcote + 1e-9);
        }
      }
      surcotes.push({
        indice: indicePension,
        duree: surcoteParmiLesDerniers(periode) ? dureeDeLaSurcote : trimestres - horsSurcote,
        seuil,
        maximum: periode.pension_surcotee_maximum == null ? Infinity
          : periode.pension_surcotee_maximum * salaireReference,
      });
      const surcoteDe = (age, auDela) => coefficientDeSurcote(moteur, periode, carriere, {
        duree: dureeDeLaSurcote, trimestres: trimestres - horsSurcote,
        sansCotisation: lignesSansCotisationAuJour(releve), ajoutes: durees.ajoutes,
      }, auDela, age, ageLiquidation, anneeLiquidation);
      if (periode.surcote_par_trimestre && dureeDeLaSurcote > seuil
          && ageLiquidation >= ageOuverture
          && ouvrir.droitMilitaire(moteur, periode, carriere) === null) {
        // Le maximum garde le coefficient du taux acquis au 31 mars 1983 :
        // « compte tenu des coefficients de majoration acquis à cette
        // dernière date » (arrêté du 9 octobre 1986, article 2, en vigueur
        // depuis), et la surcote s'applique à la pension ramenée à ce maximum.
        coefficientDuMaximum = coefficientSurcote;
        const [coefficient, fiabiliteSurcote] = surcoteDe(ageOuverture, seuil);
        coefficientSurcote = coefficient;
        if (fiabiliteSurcote !== null) {
          fiabiliteGlobale = Math.min(fiabiliteGlobale, fiabiliteSurcote);
        }
        // Un régime spécial la donne plus tôt que le régime général.
        surcoteEcartee = surcoteDe(
          Math.max(ageOuverture, ageLegalDeLAssure(moteur, carriere)?.[0] ?? 0.0),
          Math.max(seuil, dureeDuRegimeGeneral(moteur, carriere)))[0] - 1.0;
        taux *= coefficientSurcote;
        coefficientSurcote *= coefficientDuMaximum;
      }
      bonification = bonificationDeLaCps(
        moteur, periode, carriere, cps?.ouverture ?? 0, requis, ageLiquidation);
      taux += bonification;
      if (periode.majoration_apres_age) {
        // LA MAJORATION APRÈS SOIXANTE-CINQ, PUIS SOIXANTE-SEPT ANS, de qui
        // « a atteint le pourcentage maximum » (CRPCEN, décret n° 90-1215,
        // article 85) : elle majore la pension que la surcote de l'article
        // 85-1 multiplie, et s'écrit donc au taux.
        taux *= coefficientMajorationApresAge(
          moteur, periode.majoration_apres_age, carriere, code, trimestresRegime, proratisation);
      }
    }

    // L'ACCROISSEMENT DU CODE DE 1964 ACCORDÉ PAR QUARTS (loi n° 64-1339,
    // articles 4 et 5) : le pourcentage du code de 1948, plus la part du jour
    // de ce que le code de 1964 y ajoute ; voir `liquidationParQuarts`.
    const parQuarts = code1948 === null && auJour && dureesCultes === null
      ? liquidationParQuarts(moteur, carriere, durees, membres,
        () => ouvrir.derogationActive(moteur, periode, carriere) !== null,
        () => ouvrir.servicesDuDroitDe1948(moteur, carriere))
      : null;
    let trimestresParQuarts = null;
    if (parQuarts !== null) {
      const nouveau = trimestresRegime;
      const ancien = Math.min(parQuarts.ancien, nouveau);
      const aLaPart = (part) => ancien + part * (nouveau - ancien);
      trimestresRegime = aLaPart(parQuarts.part);
      trimestresParQuarts = parQuarts.suivants.map(([jour, part]) => [jour, aLaPart(part)]);
    }
    // LA PENSION D'AVANT LE CODE DE 1964, liquidée à nouveau à L. 13 dès le
    // 1er décembre 1964 quand son titulaire y a intérêt, par quarts (loi
    // n° 64-1339, article 4, I) : voir `nouvelleLiquidationParQuarts`.
    const aNouveau1964 = code1948 !== null && dureesCultes === null
      ? nouvelleLiquidationParQuarts(moteur, durees, membres) : null;
    if (aNouveau1964 !== null) {
      const ancien = trimestresRegime;
      // L. 14 n'est pas rendu applicable : la pension proportionnelle garde
      // ses vingt-cinq annuités au plus (loi n° 48-1450, art. 16, IV).
      const nouveau = Math.min(aNouveau1964.trimestres + durees.servicesDesEmplois(membres),
        proratisation + bonifications,
        code1948.proportionnelle ? aNouveau1964.maximumProportionnelle : Infinity);
      if (nouveau > ancien) {
        trimestresParQuarts = aNouveau1964.paliers.map(
          ([jour, part]) => [jour, ancien + part * (nouveau - ancien)]);
      }
    }
    // LE BARÈME DE 1873 des ministres des cultes d'Alsace-Moselle : le taux
    // tient aux années entières de services, et la durée ne proratise pas.
    const anneesDe1873 = periode.bareme_de_1873 ? Math.floor(trimestresRegime / 4) : null;
    if (anneesDe1873 !== null) {
      taux = tauxDuBaremeDe1873(anneesDe1873);
    }
    const prorata = anneesDe1873 !== null
      ? 1.0 : Math.min(trimestresRegime / proratisation, rapportMaximum);
    // LA SURCOTE S'ARRÊTE AU SALAIRE aux IEG : elle « ne peut pas avoir pour
    // effet de porter le coefficient total de la pension au-delà de 100 % du
    // salaire de l'agent » (circulaire de la CNIEG n° 2024/04, § 4). Ses derniers
    // trimestres cèdent les premiers.
    const maximumSurcote = periode.pension_surcotee_maximum ?? Infinity;
    const surcoteArretee = coefficientSurcote > 1.0 && taux * prorata > maximumSurcote;
    if (surcoteArretee) {
      const arrete = Math.max(1.0, coefficientSurcote * maximumSurcote / (taux * prorata));
      surcoteEcartee = Math.max(0.0, surcoteEcartee - (coefficientSurcote - arrete));
      taux *= arrete / coefficientSurcote;
      coefficientSurcote = arrete;
    }
    tauxRetenu = Math.max(tauxRetenu, taux);
    let montant = salaireReference * taux * prorata;
    // L'ÉCRÊTEMENT ET LE MINIMUM DES CHEMINS DE FER SECONDAIRES (loi du
    // 22 juillet 1922, articles 13 et 17 bis). Voir `ecreteeEtRelevee`.
    const auTexteDe1922 = code === "chemins_fer_secondaires" && anneesDe1873 === null
      ? ecreteeEtRelevee(moteur, periode, carriere, montant, salaireReference,
        trimestresRegime, contexte === null || !contexte.neutralise("avantages_non_contributifs"))
      : null;
    if (auTexteDe1922 !== null) {
      montant = auTexteDe1922.montant;
    }
    if (code === "chemins_fer_secondaires") {
      pensionsDe1922.push([indicePension,
        pensionDe1922(moteur, periode, carriere, membres, trimestresRegime)]);
    }
    // Les paliers des articles 4 et 5 : ce que chaque 1er décembre ajoute au
    // pourcentage, aux euros de la date d'effet ; la pension de ce jour est la
    // pension liquidée plus ce que cet accroissement lui ajoute, plancher, rente
    // et plafond d'invalidité rejoués (`rejouerLInvalidite`).
    const accroissements = trimestresParQuarts === null ? null
      : trimestresParQuarts.map(([jour, t]) => [
        jour, salaireReference * taux * (Math.min(t / proratisation, rapportMaximum) - prorata)]);
    // LE SEUIL DU FORFAIT : sous lui, rien, ou une fraction de l'AVTS. Voir
    // `sousLeSeuilDuForfait`.
    const sousLeSeuil = forfaitaire
      ? sousLeSeuilDuForfait(moteur, periode, carriere, trimestresRegime) : null;
    if (sousLeSeuil !== null) {
      montant = sousLeSeuil[0];
      fiabiliteGlobale = Math.min(fiabiliteGlobale, sousLeSeuil[1]);
    }
    // LE MAXIMUM DES PENSIONS : la pension calculée ne passe pas la part du
    // plafond de l'année que la date d'effet fixe, multipliée par ce que le taux
    // gagne au-delà du taux plein ; la surcote s'applique à la pension ramenée
    // au maximum, et la passe (fiche `pension_maximale_regime_general`).
    const plafondMaximum = maximum === null ? null : maximum[0] * coefficientSurcote;
    const rameneeAuMaximum = plafondMaximum !== null && montant > plafondMaximum;
    // La part du coefficient qui vient de la surcote, et ce que la réversion du
    // régime général lit de ce maximum : ce qu'il retire de la pension
    // calculée, que la surcote ne majore pas, et ce que la surcote ajoute à la
    // pension ramenée.
    const coefficientDeLaSurcote = coefficientSurcote / coefficientDuMaximum;
    let ecretementDuMaximum = 0.0;
    if (rameneeAuMaximum) {
      ecretementDuMaximum = (montant - plafondMaximum) / coefficientDeLaSurcote;
      montant = plafondMaximum;
      fiabiliteGlobale = Math.min(fiabiliteGlobale, maximum[1]);
    }
    const surcoteDeLaPension = montant * (1.0 - 1.0 / coefficientDeLaSurcote);
    const avantLaSurcote = montant - surcoteDeLaPension;
    // Le taux plein, que le minimum contributif et les majorations de la
    // fraction d'avant 1998 des cultes demandent : lu pour eux seuls. Avant le
    // 1er avril 1983, où le taux croît avec l'âge seul, la pension minimum de
    // L. 345 ne relève que la pension au taux de soixante-cinq ans : celle
    // qu'aucun abattement ne réduit, quelle que soit la durée ; aux artisans
    // et aux commerçants aussi (décret n° 73-937, article 7).
    const tauxPleinDuRegime = (periode.majoration_d_ajournement
      || dateDEffet(carriere) < "1983-04-01") && dureesCultes === null
      ? periode.avantages_non_contributifs.includes("minimum_contributif")
        && facteurDecote >= 1.0
      : (dureesCultes !== null
        || periode.avantages_non_contributifs.includes("minimum_contributif"))
        && (trimestres >= requis
          || ageLiquidation >= ouvrir.ageTauxPlein(moteur, periode, carriere)
          || invalidite.tauxPleinDeLInapte(moteur, code, carriere, ageLiquidation)
          || categories.tauxPleinParCategorie(
            moteur, code, carriere, durees, ageLiquidation, ouverture) !== null
          || regimesDuHandicap.has(code));
    const fractionCultes = dureesCultes !== null
      ? cultes.fractionDAvant1998(
        moteur, carriere, dureesCultes, proratisation, tauxPleinDuRegime,
        facteurDecote, coefficientSurcote, ouverture.trimestresCotises,
        majorationsDesCultes)
      : null;
    // La fraction d'après 1997 seule, que le détail dit avant l'autre.
    const montantApres1997 = montant;
    // Ce que la surcote ajoute à la pension, en euros : le plafond de L. 18 la
    // laisse hors de la pension qu'il compare au traitement.
    const surcoteDuMontant = Math.max(0.0, montant * (1.0 - 1.0 / coefficientSurcote));
    if (fractionCultes !== null) {
      montant += fractionCultes.montant;
      fiabiliteGlobale = Math.min(fiabiliteGlobale, fractionCultes.fiabilite);
    }
    // LA MAJORATION DES ASSURÉS HANDICAPÉS (D. 351-1-5, II ; R. 33 bis ; articles
    // 6 bis des deux théâtres), hors de ce que le minimum contributif relève, et
    // avant ce que la retraite pour invalidité ajoute : voir le Python.
    let majorationHandicap = 0.0;
    let detailHandicap = "";
    if (majoreDuHandicap) {
      // Au numérateur, les services qui ouvrent le droit, où le temps partiel est entier
      // (L. 5) ; au dénominateur, ceux que la pension rémunère, où il compte pour sa fraction
      // (L. 11). Les uns et les autres négligent la même fraction de trimestre (R. 26).
      const accomplis = FAMILLES_DES_SERVICES.has(moteur.catalogue.obtenir(code).famille)
        ? arrondirLesServices(durees.joursDeServices(membres, "constitution",
          (annee) => partEnSituationDeHandicap(releve, membres, annee)),
          durees.parametresDuDecompte(membres))
        : durees.cumulPlafonne("cotises", membres,
          (annee) => invalidite.anneeEnSituationDeHandicap(carriere, annee));
      const coefficient = invalidite.coefficientDeMajoration(
        invalidite.versionDuHandicap(moteur, code, carriere), accomplis, trimestresRegime);
      // La surcote ne majore que la pension de L. 13 (L. 14, III), et la majoration ne se
      // plafonne qu'à elle (R. 33 bis, II) : l'une et l'autre s'ajoutent.
      const horsSurcote = montant - surcoteDuMontant;
      // La pension d'une durée entière, que le maximum borne aussi, et que des
      // bonifications portent à 80 % du traitement (L. 12, dernier alinéa).
      let entiere = salaireReference * (periode.taux_plein || 0.5) * rapportMaximum;
      if (maximum !== null) {
        entiere = Math.min(entiere, maximum[0]);
      }
      const brute = horsSurcote * coefficient;
      majorationHandicap = Math.max(0.0, Math.min(brute, entiere - horsSurcote));
      montant += majorationHandicap;
      // Une pension déjà entière n'en reçoit rien : le détail n'en dit rien.
      if (majorationHandicap > 0) {
        majorationsDuHandicap.push([indicePension, majorationHandicap]);
        detailHandicap = `, majoration des assurés handicapés ${formatFixe(coefficient, 2)}`
          + (brute > majorationHandicap + 1e-9 ? " écrêtée à la pension entière" : "")
          + (surcoteDuMontant > 0 ? ", hors surcote" : "");
      }
    }
    // Ce que la retraite pour invalidité ajoute à la pension : le plancher de
    // L. 30, la rente viagère de L. 28, le plafond de L. 30 ter.
    let detailInvalidite = "";
    // Le plancher, la rente et le plafond rejoués sur une pension : ce que les
    // paliers des articles 4 et 5 ajoutent ne passe que ce plancher.
    const avantInvalidite = montant;
    const rejouerLInvalidite = (pension) => (pourInvalidite === null ? pension
      : invalidite.pensionDuFonctionnaireInvalide(
        moteur, carriere, pourInvalidite, pension, salaireReference, anneeLiquidation)[0]);
    if (pourInvalidite !== null) {
      [montant, detailInvalidite] = invalidite.pensionDuFonctionnaireInvalide(
        moteur, carriere, pourInvalidite, montant, salaireReference, anneeLiquidation);
    }
    const garantie = invalidite.pensionGarantieDuMilitaireMort(
      moteur, code, carriere, salaireReference);
    const detailGarantie = montant >= garantie ? ""
      : `, portée à ${formatFixe(garantie, 2, true)} €, la moitié de la solde (L. 48)`;
    montant = Math.max(montant, garantie);
    if (periode.avantages_non_contributifs.includes("minimum_contributif")) {
      // Le minimum ne relève que les régimes de base qui le portent, au
      // prorata de la durée acquise DANS CE régime — durée d'assurance pour
      // le montant de base, durée COTISÉE pour la majoration —, et seulement
      // si la pension est liquidée AU TAUX PLEIN (L. 351-10).
      // Le minimum se proratise « dans les mêmes conditions que la pension » :
      // c'est donc la durée de proratisation qui fait office ici aussi.
      // Des cultes, seule la fraction d'après 1997 : ses durées, et la
      // fraction d'avant 1998 hors de ce que le minimum relève.
      const cotiseeRegime = dureesCultes === null
        ? cumulPlafonne("cotises", membresDeLaDuree) : dureesCultes.cotisesDepuis1998;
      const cotisesRegime = Math.min(cotiseeRegime, proratisation);
      const dureeRegime = dureesCultes === null
        ? cumulPlafonne("assurance", membresDeLaDuree) : dureesCultes.depuis1998;
      // Les autres régimes de base, que le minimum d'un polypensionné compte
      // depuis 2004, chacun pour sa durée, sans limite de quatre par an.
      const autresDeBase = [...durees.trimestresParRegime]
        .filter(([autre, nombre]) => !membresDeLaDuree.includes(autre) && nombre > 0
          && moteur.catalogue.contient(autre)
          && ["base", "integre"].includes(moteur.catalogue.obtenir(autre).etage))
        .map(([autre]) => autre);
      const [borneeAvec, borneeAuMinimumEntier] = regimesQuiBornentLeMinimum(
        moteur, carriere, membres);
      const eligible = {
        indice: indicePension,
        prorataAssurance: prorata,
        prorataCotise: cotisesRegime / proratisation,
        tauxPlein: tauxPleinDuRegime,
        surcote: coefficientSurcote,
        // Ce que le minimum d'une pension proratisée lit en plus : voir
        // `EligibleMinimum` du Python.
        dureeRegime,
        cotiseeRegime,
        proratisation,
        requis,
        // La fraction d'avant 1998 des cultes, que la surcote des parents majore
        // aussi (décret n° 2006-1325, article 2, IV).
        avantSurcoteHorsMinimum: fractionCultes?.avantSurcote ?? 0.0,
        horsMinimum: (fractionCultes === null ? 0.0 : fractionCultes.montant)
          + majorationHandicap,
        // La majoration du handicap, que le minimum absorbe avant le 1er avril 2009.
        handicap: majorationHandicap,
        // Ce que le minimum d'un polypensionné lit depuis 2004, et l'AVPF que
        // le régime général valide, dans la place que ses propres cotisés laissent.
        dureeTousRegimes: dureeRegime + autresDeBase.reduce(
          (somme, autre) => somme + durees.trimestresParRegime.get(autre), 0)
          + carriere.trimestresDuTabac,
        cotiseeTousRegimes: cotiseeRegime + autresDeBase.reduce(
          (somme, autre) => somme + cumulPlafonne("cotises", [autre]), 0)
          + carriere.trimestresDuTabac,
        avpfDuRegime: !membres.includes("regime_general") ? 0
          : trimestresAvpf(carriere, (annee) => durees.cumulPlafonne(
            "cotises", membresDeLaDuree, (autre) => autre === annee)),
        // Les droits d'avant 1973 des artisans et des commerçants, qui bornent
        // leur minimum (D. 634-6) : voir `complementAvecAvant1973`.
        borneeAvec,
        borneeAuMinimumEntier,
      };
      eligiblesMinimum.push(coordination === null ? eligible
        : { ...eligible, parts: partsDuMinimum(coordination.parts, eligible) });
    }
    if (periode.avantages_non_contributifs.includes("minimum_garanti")) {
      // Depuis la loi du 9 novembre 2010, le minimum garanti n'est dû qu'au
      // taux plein. Les assurés qui atteignaient l'âge d'ouverture de leurs
      // droits avant 2011 gardent le droit inconditionnel, et le c de L. 17
      // sous quinze ans ; les autres ont le d. Le parent de trois enfants qui
      // garde l'ancien calcul garde aussi l'ancien L. 17 ; l'âge qui compte
      // pour les autres est celui d'avant son départ anticipé. La Banque de
      // France et les deux théâtres ont leur règle et leurs dates
      // (`regleDuMinimumGaranti`).
      const ageOuverturePeriode = ouvrir.ageOuverture(moteur, periode, carriere, true, false);
      const parent = ouvrir.departParentTroisEnfants(moteur, periode, carriere);
      const regle = regleDuMinimumGaranti(
        moteur, periode, carriere, ageOuverturePeriode, parent);
      eligiblesGaranti.push({
        indice: indicePension,
        // À la RATP, les « annuités liquidables » de la pension, à la place du barème.
        annuites: regle.annuites,
        trimestresServices: regle.annuites === null
          ? trimestresDuMinimumGaranti(durees, membres, regle) : trimestresRegime,
        // La pension liquidée pour invalidité a le minimum garanti sans
        // condition de taux plein, et le c de L. 17 sous quinze ans, aux deux
        // théâtres aussi ; celle du parent d'un enfant invalide, « pour les
        // motifs prévus aux 2° à 5° du I de l'article L. 24 », aussi (L. 17,
        // depuis 2011).
        ouvert: pourInvalidite !== null
          || regle.ancienDroit
          || (parent !== null && parent.motif === ouvrir.MOTIF_ENFANT_INVALIDE
            && ageLiquidation < ageOuverturePeriode - 1e-9)
          || (code === "ratp"
            && sncfRatp.parentDUnEnfantInvalide(moteur, periode, carriere))
          || (trimestresDecote <= 0 && !dispenseDuHandicap)
          || trimestres + majorationsEmplois + ecartAuJour >= requis - 1e-9
          || (regle.minoration > 0 && ageAnnulation !== null
            && ageLiquidation + 1e-9 >= ageAnnulation - regle.minoration / 4),
        dureeMaximum: regle.ancienDroit || pourInvalidite !== null
          || dispense === regimesSpeciaux.INVALIDITE ? null : regle.dureeDuD ?? proratisation,
        anneeDuBareme: regle.anneeDuBareme,
      });
    }
    if (periode.avantages_non_contributifs.includes("minimum_pension_sncf")) {
      // LE MINIMUM DE PENSION DE LA SNCF (décret n° 2008-639, article 15) :
      // l'étape qui complète porte à son montant la pension d'ancienneté
      // qu'il relève, quand la version de la date d'effet en sert un.
      const ouvert = minimumDePensionOuvert(
        moteur, periode, carriere, trimestres + majorationsEmplois + ecartAuJour,
        requis, ageLiquidation, ageAnnulation, ignorerPenaliteAge);
      if (ouvert !== null) {
        eligiblesMinimumDePension.push({ indice: indicePension, ouvert });
      }
    }
    if (periode.avantages_non_contributifs.includes(salaireMinimalIeg.FICHE_DU_SALAIRE_MINIMAL)
        && coordination === null) {
      // LE SALAIRE MINIMAL DES INDUSTRIES ÉLECTRIQUES ET GAZIÈRES (annexe 3 au statut, article 19, I
      // et IV) : l'étape qui complète y porte la pension.
      const mesure = salaireMinimalIeg.mesurer(moteur, periode, carriere, salaireReference, {
        assurance: trimestres + majorationsEmplois + ecartAuJour, requis, age: ageLiquidation,
        ageSansDecote: ageAnnulation, sansDecote: ignorerPenaliteAge });
      salaireMinimal = mesure === null ? null : { indice: indicePension, ...mesure };
    }
    const regleDeMayotte = regleDuMinimumDeMayotte(periode);
    if (regleDeMayotte !== null && (trimestres >= requis
        || ageLiquidation >= ouvrir.ageTauxPlein(moteur, periode, carriere)
        || invalidite.tauxPleinDeLInapte(moteur, code, carriere, ageLiquidation)
        || regimesDuHandicap.has(code))) {
      // LE MINIMUM DE MAYOTTE, aux conditions du taux plein (décret
      // n° 2003-589, article 15, I) : l'étape qui complète y porte la pension.
      const minimum = minimumDeMayotte(moteur, regleDeMayotte, anneeLiquidation,
        carriere.moisLiquidation, trimestresRegime, proratisation);
      if (minimum !== null) {
        eligiblesMinimumDesCaisses.push({
          indice: indicePension, code: "minimum_de_mayotte", minimum });
      }
    }
    if (periode.avantages_non_contributifs.includes("minimum_de_pension_clr")) {
      // LE MINIMUM DE LA CAISSE CALÉDONIENNE : l'étape qui complète y porte la pension.
      const minimum = minimumDePensionClr(
        moteur, code, carriere, trimestresRegime, proratisation);
      if (minimum !== null) {
        eligiblesMinimumDesCaisses.push({
          indice: indicePension, code: "minimum_de_pension_clr", minimum });
      }
    }
    if ((REGIMES_CODE_DES_PENSIONS.has(code) || auPlafond.includes(code)) && !forfaitaire) {
      // LE PLAFOND DE L. 18, et celui des régimes spéciaux qui l'écrivent : la
      // pension majorée pour enfants ne peut excéder le traitement, la solde ou
      // le salaire qui l'a liquidée. Voir le Python.
      eligiblesPlafond.push({
        indice: indicePension, traitement: salaireReference,
        surcote: Math.min(surcoteDuMontant, montant),
        proportionnelle: proportionnelles.includes(indicePension),
      });
    }
    if (primeDeLaPension !== null && primeDeLaPension.nature === "supplement") {
      const supplement = salaireReference * primeDeLaPension.part;
      eligiblesSupplement.push({
        indice: indicePension, montant: supplement,
        detail: primeDeLaPension.detail(supplement), fiche: primeDeLaPension.fiche,
      });
    }
    // Salaire de référence au centime et taux au millième : à l'euro et au
    // centième, refaire « SR × taux × durée » ratait le montant de 1,20 € sur
    // un régime spécial, le taux arrondi pesant à lui seul 0,89 €.
    let detail = `${forfaitaire ? "forfait" : "SR"} `
        + `${formatFixe(salaireReference, 2, true)} € `
        + (primeDeLaPension !== null && primeDeLaPension.nature === "traitement"
          ? `(${formatFixe(traitementLiquide, 2, true)} € ${primeDeLaPension.detail()}) `
          : "")
        + (plafondDuSalaire !== null && salaireAvantAbattement > plafondDuSalaire
          ? `(forfait ${formatFixe(salaireAvantAbattement, 2, true)} € compté pour moitié `
            + `au-delà de ${formatFixe(plafondDuSalaire, 2, true)} €, R. 11, 3°) `
          : "")
        + `× taux ${formatPourcentage(taux, 3)}`
        + (anneesDe1873 !== null
          ? ` (barème de 1873, ${anneesDe1873} années entières de services)`
          : ` × ${cps !== null && !Number.isInteger(trimestresRegime)
            ? `${Math.round(3 * trimestresRegime)}/${3 * proratisation} mois`
            : Number.isInteger(proratisation)
            ? `${sansZerosInutiles(trimestresRegime, 4)}/${proratisation}`
            : `${sansZerosInutiles(trimestresRegime, 2)}/${formatFixe(proratisation, 2)}`}`)
        + (anneesDe1873 === null && trimestresRegime / proratisation > rapportMaximum
          ? `, taux maximum ${formatPourcentage(periode.taux_maximum_bonifie, 0)} atteint`
          : "")
        + (bonification > 0
          ? `, dont ${formatPourcentage(bonification, 2)} de bonification au-delà de la durée` : "")
        + (surcoteArretee ? ", la surcote s'arrête au salaire" : "")
        + (rameneeAuMaximum
          ? `, ramenée au maximum des pensions, ${formatFixe(plafondMaximum, 2, true)} €`
          : "")
        + (dureeNonMajoree === null ? ""
          : `, ${dureeNonMajoree} trimestres majorés après l'âge du taux plein`)
        + (code1948 !== null && code1948.proportionnelle
          ? ", pension proportionnelle (loi du 20 septembre 1948, art. 6, III, et 16, IV)" : "")
        + detailHandicap
        + (coordination === null ? ""
          : detailDeLaCoordination(moteur, carriere, coordination.parts))
        + (anneesAlignees === null ? ""
          : `, ${anneesAlignees[0]} années au plus au salaire annuel moyen (${anneesAlignees[1]})`)
        // La succession est DITE : sans elle, le lecteur cherche la ligne
        // de la CANCAVA et ne la trouve pas.
        + (membres.length === 1 ? "" : `, ${membres.length} caisses liquidées ensemble `
          + `(${membres.slice(1).join(", ")} puis ${membres[0]})`)
        + (pourInvalidite === null ? ""
          : ", retraite pour invalidité"
            + (detailInvalidite ? ` : ${detailInvalidite}` : ""))
        + detailGarantie
        + (sousLeSeuil === null ? "" : `, ${sousLeSeuil[2]}`)
        + (auTexteDe1922 === null ? "" : auTexteDe1922.detail);
    if (fractionCultes !== null) {
      // Les deux fractions des cultes, chacune avec son montant ; avant 1998,
      // la seule qui existe.
      detail = anneeLiquidation < cultes.ALIGNEMENT
        ? `${fractionCultes.detail} = ${formatFixe(fractionCultes.montant, 2, true)} €`
        : `${detail} = ${formatFixe(montantApres1997, 2, true)} € ; `
          + `${fractionCultes.detail} = ${formatFixe(fractionCultes.montant, 2, true)} €`;
    }
    if (allocationViagere) {
      allocationsViageres.push(indicePension);
    }
    // LA LIQUIDATION À NOUVEAU d'une pension servie au jour que la période
    // nomme : voir `liquideeANouveau`.
    const aNouveau = periode.liquidee_a_nouveau_le
      ? liquideeANouveau(moteur, code, carriere, periode.liquidee_a_nouveau_le,
        trimestres, trimestresRegime, ageLiquidation, avpf, membres,
        contexte === null || !contexte.neutralise("avantages_non_contributifs"),
        durees.enfants)
      : null;
    pensions.push({
      regime: code,
      montant,
      type_calcul: "annuites",
      detail,
      ...(aNouveau === null ? {} : { liquidee_a_nouveau: aNouveau }),
      ...(accroissements === null ? {}
        : { paliers: accroissements.map(([jour, de]) => [jour, montant
          + rejouerLInvalidite(avantInvalidite + de) - rejouerLInvalidite(avantInvalidite)]) }),
      fiabilite: Math.min(...membres.map((m) => moteur.catalogue.obtenir(m).fiabilite)),
      // Ce que la réversion du régime général lit du maximum des pensions, aux
      // euros de `montant`. Voir `PensionRegime` du Python.
      ecretement_du_maximum: ecretementDuMaximum,
      surcote: surcoteDeLaPension,
      hors_ecretement: (avantLaSurcote + (fractionCultes?.avantSurcote ?? 0.0)) * surcoteEcartee,
      coefficient_du_maximum: coefficientDuMaximum,
      // La durée maximum que sa date prenait en compte : voir le Python.
      sur_la_duree_maximum: trimestresRegime >= (periode.trimestres_retenus_maximum != null
        ? periode.trimestres_retenus_maximum : proratisation),
    });
    if (desNavigants) {
      // Les annuités cotisées ou rachetées, avant la limite de la pension
      // (R. 426-16-1) : le talon n'en écrit aucune.
      navigants.push({ indice: pensions.length - 1, facteurDecote, trimestres: numerateur });
      if (code === REGIMES_DES_NAVIGANTS[0]) {
        // Ce que la majoration temporaire lit (`temporaire.js`), les gratuites comprises.
        pensions[pensions.length - 1].navigants = [numerateur, facteurDecote,
          cumulPlafonne("assurance", membresDeLaDuree)];
      }
    }
  }

  // Le talon est un avantage non contributif : la cascade qui les mesure le
  // retire avec eux.
  const avecLeTalon = contexte === null || !contexte.neutralise("avantages_non_contributifs");
  if (avecLeTalon && navigants.length) {
    fiabiliteGlobale = Math.min(fiabiliteGlobale, releverAuTalon(
      moteur, carriere, anneeLiquidation, pensions, navigants) ?? fiabiliteGlobale);
  }
  // La bonification pour enfants, un avantage non contributif aussi, majore la
  // pension, relevée au talon le cas échéant (« la pension est majorée »).
  if (avecLeTalon && navigants.length) {
    bonifierPourEnfants(moteur, carriere, anneeLiquidation, pensions, navigants);
  }
  retenirLaMinorationServie(moteur, carriere, pensions);

  return new Pensions({
    personne: carriere.personne,
    regimes: pensions,
    minimum: eligiblesMinimum,
    garanti: eligiblesGaranti,
    // Zéro quand aucun régime en annuités ne liquide : `cumul.js` et les
    // autres lecteurs prennent alors la durée de L. 351-1.
    requis: trimestresRequis > 0 ? Math.max(trimestresRequis, requisDesPoints) : 0,
    taux: tauxRetenu,
    fiabilite: fiabiliteGlobale,
    agricole,
    plafonds: eligiblesPlafond,
    allocationsViageres,
    anticipations,
    surcotesDesPoints,
    majorationsDuHandicap,
    surcotes,
    supplements: eligiblesSupplement,
    minimaDePension: eligiblesMinimumDePension,
    minimaDesCaisses: eligiblesMinimumDesCaisses,
    salaireMinimal,
    pensionsDe1922,
  });
}

/**
 * Le talon des navigants (fiche `crpn_talon`), que `FichesDatees` lit à la
 * date d'effet : il relève la pension de la caisse, ses deux tranches réunies.
 */
const FICHE_DU_TALON = "crpn_talon";

/**
 * Le talon annuel d'une pension des navigants prenant effet en `annee`, pour
 * `trimestres` cotisés ou rachetés à la caisse ; `null` quand la version n'en
 * sert aucun ou que les annuités n'atteignent pas son minimum. De 2012 à 2018,
 * une part du plafond annuel `plafondAnnuel` par annuité (R. 426-16-3) ;
 * depuis 2019, 795 € par annuité, revalorisés depuis 2020, que la caisse
 * publie par mois et par jour cotisé : une annuité vaut 360 jours, l'année
 * douze mois (R. 6527-47). Sans borne d'annuités : le texte n'en écrit pas.
 */
export function talonDesNavigants(regle, annee, trimestres, plafondAnnuel) {
  if (regle === null || regle.annuites_minimum === undefined
      || regle.annuites_minimum === null) {
    return null;
  }
  const annuites = trimestres / 4;
  if (annuites + 1e-9 < Number(regle.annuites_minimum)) {
    return null;
  }
  if (regle.taux_du_plafond_annuel_par_annuite != null) {
    return annuites * Number(regle.taux_du_plafond_annuel_par_annuite) * plafondAnnuel;
  }
  let parAnnuite = Number(regle.montant_annuel_par_annuite);
  for (const [depuis, valeur] of regle.valeur_mensuelle_par_jour_cotise ?? []) {
    if (Number(depuis) <= annee && Number(depuis) > Number(regle.annee_du_montant)) {
      parAnnuite = Number(valeur) * MOIS_PAR_AN * 360;
    }
  }
  return annuites * parAnnuite;
}

/**
 * Relève au talon la pension de la caisse des navigants : la somme de ses
 * tranches, avant décote (« la pension résultant de la liquidation de la
 * totalité des droits calculée à la date d'effet du droit et avant
 * application d'une décote », R. 6527-47), ne peut être inférieure au talon ;
 * ce qui manque s'ajoute à la première tranche, et la décote s'applique à la
 * pension ainsi relevée, que le texte prend « avant application d'une décote ». Rend la fiabilité de la fiche quand le
 * talon relève la pension, `null` sinon.
 */
function releverAuTalon(moteur, carriere, anneeLiquidation, pensions, navigants) {
  const version = moteur.fichesDatees.version(FICHE_DU_TALON, dateDEffet(carriere));
  if (version === null) {
    return null;
  }
  const premiere = navigants.find((n) => pensions[n.indice].regime === REGIMES_DES_NAVIGANTS[0]);
  if (premiere === undefined || premiere.facteurDecote <= 0) {
    return null;
  }
  const talon = talonDesNavigants({ ...version.parametres }, anneeLiquidation,
    premiere.trimestres, moteur.macro.plafond_securite_sociale.valeur(anneeLiquidation));
  const avantDecote = navigants.reduce(
    (somme, n) => somme + (n.facteurDecote > 0 ? pensions[n.indice].montant / n.facteurDecote : 0),
    0.0);
  if (talon === null || avantDecote >= talon) {
    return null;
  }
  const pension = pensions[premiere.indice];
  const complement = (talon - avantDecote) * premiere.facteurDecote;
  pension.montant += complement;
  pension.detail += `, relevée au talon de ${formatFixe(talon, 2, true)} € avant décote `
    + `(${sansZerosInutiles(premiere.trimestres / 4, 2)} annuités, R. 6527-47) : `
    + `+ ${formatFixe(complement, 2, true)} €`;
  // Une valeur de l'année estimée, faute de source, ou une année au-delà de
  // la dernière publiée, qui en garde la valeur (`approximations` de la
  // fiche) : la pension relevée l'est aussi.
  const publiees = (version.parametres.valeur_mensuelle_par_jour_cotise ?? [])
    .map(([annee]) => Number(annee));
  const estimee = (version.parametres.annees_estimees ?? []).map(Number).includes(anneeLiquidation)
    || (publiees.length > 0 && anneeLiquidation > Math.max(...publiees));
  return estimee ? Fiabilite.ESTIMEE : null;
}

/**
 * La bonification pour enfants des navigants (fiche
 * `crpn_bonification_enfants`), que `FichesDatees` lit à la date d'effet.
 */
const FICHE_DE_LA_BONIFICATION = "crpn_bonification_enfants";

/**
 * La bonification annuelle, avant décote, d'une pension des navigants :
 * `null` sans version, ou sous `enfants_minimum` enfants. De 1984 à 2004,
 * une part de `premiereTranche`, la pension de la première tranche
 * (R. 426-16-1, rédaction de 1984) ; depuis 2005, une part du plafond
 * mensuel par annuité, `annuites_maximum` au plus, douze mois par an, soit la
 * même part du plafond annuel `plafondAnnuel` (R. 426-16-1, rédaction de
 * 2005, puis R. 6527-45).
 */
export function bonificationDesNavigants(regle, trimestres, enfants, plafondAnnuel,
  premiereTranche) {
  if (regle === null || regle.enfants_minimum == null
      || !(enfants >= Number(regle.enfants_minimum))) {
    return null;
  }
  if (regle.majoration_de_la_premiere_tranche != null) {
    return Number(regle.majoration_de_la_premiere_tranche) * premiereTranche;
  }
  if (regle.annuites_maximum == null || regle.taux_du_plafond_mensuel_par_annuite == null) {
    return null;
  }
  const annuites = Math.min(trimestres / 4, Number(regle.annuites_maximum));
  return Number(regle.taux_du_plafond_mensuel_par_annuite) * annuites * plafondAnnuel;
}

/**
 * Majore de la bonification pour enfants la pension de la première tranche
 * de la caisse des navigants. Depuis 2005, la caisse retranche la décote de
 * la bonification (notice 3125 : « - décote éventuelle ») ; de 1984 à 2004,
 * la majoration porte sur la part de la première tranche telle qu'elle est
 * servie. Les enfants sont ceux de la carrière, eus, adoptés ou élevés.
 */
function bonifierPourEnfants(moteur, carriere, anneeLiquidation, pensions, navigants) {
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_BONIFICATION, dateDEffet(carriere));
  const premiere = navigants.find((n) => pensions[n.indice].regime === REGIMES_DES_NAVIGANTS[0]);
  if (regle === null || premiere === undefined || premiere.facteurDecote <= 0) {
    return;
  }
  const pension = pensions[premiere.indice];
  const parTranche = regle.majoration_de_la_premiere_tranche != null;
  const avantDecote = bonificationDesNavigants(regle, premiere.trimestres,
    carriere.nombre_enfants, moteur.macro.plafond_securite_sociale.valeur(anneeLiquidation),
    pension.montant);
  if (avantDecote === null || avantDecote <= 0) {
    return;
  }
  const bonification = parTranche ? avantDecote : avantDecote * premiere.facteurDecote;
  // R. 426-16-1, puis R. 6527-45 du code des transports, depuis le jour que la
  // version dit (`code_des_transports_depuis`).
  const depuis = regle.code_des_transports_depuis ?? null;
  const article = depuis !== null && dateDEffet(carriere) >= String(depuis)
    ? "R. 6527-45" : "R. 426-16-1";
  pension.montant += bonification;
  // De 2005 au 31 octobre 2023, « le plafond [...] en vigueur » : la
  // bonification servie suit le plafond de chaque année, jusqu'à ce que
  // R. 6527-45 la fixe au plafond de la date d'effet (`revalorisation.js`,
  // `bonificationAuPlafondALEcheance`).
  if (!parTranche && depuis !== null && dateDEffet(carriere) < String(depuis)) {
    pension.bonification_au_plafond = [bonification
      / moteur.macro.plafond_securite_sociale.valeur(anneeLiquidation), String(depuis)];
  }
  pension.detail += `, bonifiée pour ${carriere.nombre_enfants} enfants`
    + (parTranche ? " (2,5 % de la première tranche, R. 426-16-1)"
      : ` (0,12 % du plafond mensuel par annuité, ${sansZerosInutiles(Math.min(
        premiere.trimestres / 4, Number(regle.annuites_maximum)), 2)} annuités, ${article})`)
    + ` : + ${formatFixe(bonification, 2, true)} €`;
}

/**
 * Retient de chaque pension la minoration que sa caisse fait supporter à toutes celles
 * qu'elle sert (`minorationServie`) : au départ, au taux de la première échéance ; « faire
 * vivre » mène ensuite la pension au taux de chacune. Le taux de liquidation n'en change
 * pas : la caisse calcule la pension, puis la minore.
 */
function retenirLaMinorationServie(moteur, carriere, pensions) {
  const effet = dateDEffet(carriere);
  for (const pension of pensions) {
    const taux = effet === null ? 0.0 : minorationServie(moteur, pension, effet, effet);
    if (taux > 0) {
      pension.montant *= 1.0 - taux;
      pension.detail += `, moins ${sansZerosInutiles(taux * 100, 1)}% que la caisse retient `
        + "de toutes ses pensions";
    }
  }
}

/** La fiche du minimum de pension de la caisse calédonienne. */
const FICHE_DU_MINIMUM_CLR = "clr_nouvelle_caledonie_minimum_de_pension";

/**
 * Le minimum de pension de la caisse locale de retraites de Nouvelle-Calédonie, pour
 * `trimestres` liquidés de la pension que cette carrière y prend, en euros par an :
 * `{montant, fiabilite, detail}`, ou null quand la fiche n'en sert aucun à cette date ou à
 * cette durée. Le minimum vital, « 80 p. 100 du traitement brut afférent à l'indice minimum
 * dans l'échelle locale des traitements » (décret n° 54-48 du 4 janvier 1954, article 43),
 * depuis les annuités que la version demande ; en deçà, sa part par annuité (article 13, II ;
 * Lp. 232-3). Avec l'indemnité de résidence, comme la pension, liquidée sur le traitement
 * majoré. Les annuités sont celles que la liquidation paie, quatre trimestres chacune.
 */
export function minimumDePensionClr(moteur, code, carriere, trimestres, proratisation) {
  const effet = dateDEffet(carriere);
  const regle = effet === null ? null : moteur.fichesDatees.regle(FICHE_DU_MINIMUM_CLR, effet);
  if (!regle?.indice_minimum) {
    return null;
  }
  if (trimestres < regle.trimestres_minimum) {
    // Sous quinze ans de services, la caisse rembourse les retenues, sauf à qui a servi, ses
    // congés compris, jusqu'au mois de l'âge qui l'en dispense.
    const age = regle.age_sans_condition_de_duree;
    const statuts = coordonner.statutsRoutesVers(moteur, [code]);
    const fin = carriere.lignes.filter((ligne) => statuts.includes(ligne.affiliation)
      && (ligne.cotise || coordonner.CONGES_EN_ACTIVITE.has(ligne.type_periode)))
      .reduce((dernier, ligne) => Math.max(dernier, finDeLaLigne(ligne)), 0);
    if (carriere.age_liquidation < age || fin + 1 < carriere.moisDeLAnniversaire(age).rang) {
      return null;
    }
  }
  const point = pointLocal(moteur, code, effet);
  const entier = regle.part_du_traitement * regle.indice_minimum * point[0]
    * (1.0 + regle.indemnite_de_residence);
  const annuites = Math.min(trimestres, proratisation) / 4;
  const fiabilite = Math.min(point[1], fiabiliteDepuisTexte(regle.fiabilite));
  const vital = `${sansZerosInutiles(regle.part_du_traitement * 100, 1)} % de l'indice `
    + `${regle.indice_minimum}, indemnité de résidence comprise`;
  if (annuites >= regle.annuites_du_minimum_entier) {
    return { montant: entier, fiabilite, detail: vital };
  }
  return {
    montant: entier * regle.part_par_annuite * annuites, fiabilite,
    detail: `${vital}, ${formatFixe(entier, 2, true)} € × `
      + `${sansZerosInutiles(regle.part_par_annuite * 100, 1)} % × `
      + `${sansZerosInutiles(annuites, 2)} annuités`,
  };
}

/**
 * La règle du minimum de Mayotte que la période sert, ou null : « prorata »,
 * le minimum de 2003 à 2018 au prorata de la durée, « paliers », celui de
 * l'article 15, III, depuis 2019.
 */
export function regleDuMinimumDeMayotte(periode) {
  const avantages = periode.avantages_non_contributifs ?? [];
  if (avantages.includes("minimum_de_mayotte_par_paliers")) {
    return "paliers";
  }
  return avantages.includes("minimum_de_mayotte") ? "prorata" : null;
}

/**
 * Le minimum de Mayotte d'une pension prenant effet le premier jour de ce
 * mois, en euros par an : `{montant, fiabilite, detail}`, ou null avant le
 * premier montant connu. La durée est celle du régime, rapportée à la durée
 * requise (article 9), bornée à un.
 *
 * De 2003 à 2018, « 50 % du salaire minimum garanti mensuel en vigueur à
 * Mayotte » (décret n° 2003-589, article 15, rédaction de 2003), au prorata
 * de la durée, comme la Cnav le calcule (exemple « Minimum contributif avant
 * le 01/01/2019 - Mayotte »). Depuis 2019, le montant minimal, réduit au
 * prorata sous le tiers de la durée (ordonnance n° 2002-411, article 14),
 * puis 60 % du montant plus 20 % du montant proratisé du tiers à la moitié,
 * 40 % de la moitié à 70 %, et du montant MAJORÉ à 70 % et au-delà (article
 * 15, III, 1° à 3°). Les montants : `legislation/mayotte_minimum.csv`.
 */
export function minimumDeMayotte(moteur, regle, annee, mois, trimestresRegime, proratisation) {
  const lu = moteur.minimumDeMayotte.montant("minimum", annee, mois);
  if (lu === null || !(proratisation > 0)) {
    return null;
  }
  const [base, fiabilite] = lu;
  const duree = Math.min(trimestresRegime / proratisation, 1.0);
  const fraction = `${trimestresRegime}/${proratisation}`;
  if (regle === "prorata" || duree < 1 / 3) {
    return {
      montant: base * duree, fiabilite,
      detail: `minimum de Mayotte ${formatFixe(base, 2, true)} € × ${fraction}`,
    };
  }
  let montant = base;
  let nom = "minimum de Mayotte";
  let fiabiliteLue = fiabilite;
  if (duree >= 0.7) {
    const majore = moteur.minimumDeMayotte.montant("minimum_majore", annee, mois);
    if (majore !== null) {
      [montant, fiabiliteLue] = [majore[0], Math.min(fiabilite, majore[1])];
      nom = "minimum majoré de Mayotte";
    }
  }
  const part = duree < 0.5 ? 0.2 : 0.4;
  return {
    montant: 0.6 * montant + part * montant * duree,
    fiabilite: fiabiliteLue,
    detail: `${nom} ${formatFixe(montant, 2, true)} € × (60 % + `
      + `${part < 0.3 ? 20 : 40} % × ${fraction})`,
  };
}

/**
 * La fiche du minimum de pension de la SNCF, que `FichesDatees` lit à la date
 * d'effet.
 */
const FICHE_DU_MINIMUM_DE_PENSION = "minimum_pension_sncf";

/**
 * Les années que la conduite ajoute aux « services valables pour la retraite » de l'agent de la SNCF,
 * faite avant le mois de rang `avant` : sa bonification « s'ajoute aux services définis à l'article 7 »
 * (décret n° 2008-639, article 9), ceux « pour la détermination du droit ».
 */
function anneesDeTraction(moteur, carriere, avant) {
  const version = moteur.fichesDatees.version(FICHE_DE_LA_CONDUITE, dateDEffet(carriere));
  return version?.parametres.existe
    ? (trimestresDUnEmploi(moteur, carriere, FICHE_DE_LA_CONDUITE, version, avant)?.services ?? 0) / 4 : 0;
}

/**
 * Le minimum de pension de la SNCF relève-t-il cette pension ? `null` quand la
 * version de la date d'effet n'en sert aucun. La pension d'ancienneté seule —
 * l'âge de l'article 1er, et vingt-cinq ou vingt-sept ans de services, bonification
 * de traction comprise, abaissés pour qui a atteint vingt-cinq ans de 2017 à 2021 ;
 * depuis 2017, au taux plein, sauf chez l'agent qui avait avant cette date l'âge que
 * 2008 donnait à son emploi. Le parent d'un enfant invalide l'a alors à tout âge et
 * sans taux plein, avec les mêmes services.
 */
export function minimumDePensionOuvert(moteur, periode, carriere, assurance, requis,
  ageLiquidation, ageAnnulation, sansDecote) {
  const regle = moteur.fichesDatees.regle(FICHE_DU_MINIMUM_DE_PENSION, dateDEffet(carriere));
  if (regle === null || !regle.existe) {
    return null;
  }
  const moisValables = (avant) => MOIS_PAR_AN * (anneesDeTraction(moteur, carriere, avant.rang)
    + sncfRatp.anneesValables(moteur, periode, carriere, avant.rang)) + 1e-6;
  const abaisse = (regle.services_abaisses_mois ?? []).find(([annee]) => moisValables(
    new DateMois(Number(annee) + 1, 1)) >= Number(regle.seuil_des_services_abaisses_mois));
  if (moisValables(carriere.dateLiquidation) < Number(abaisse?.[1] ?? regle.services_requis_mois)) {
    return false;
  }
  if (regle.enfant_invalide_a_tout_age
      && sncfRatp.parentDUnEnfantInvalide(moteur, periode, carriere)) {
    return true;
  }
  if (ageLiquidation + 1e-9 < ouvrir.ageMinimum(moteur, periode, carriere)) {
    return false;
  }
  if (!regle.taux_plein) {
    return true;
  }
  if (sncfRatp.avaitSonAge(moteur, periode, carriere, regle.droit_ancien)) {
    return true;
  }
  return sansDecote || assurance >= requis - 1e-9
    || (ageAnnulation !== null && ageLiquidation + 1e-9 >= ageAnnulation);
}

/**
 * Les périodes de chef à titre secondaire comptent, dans les deux minima des
 * exploitants, à compter du 1er janvier de cette année (D. 732-110 et
 * D. 732-166-1, rédaction du décret n° 2025-1410).
 */
export const ANNEE_DU_TITRE_SECONDAIRE = 2026;

/**
 * Les années où les périodes de collaborateur régularisées comptent avec
 * celles du chef dans la PMR de 2009 à 2021 (D. 732-110, II, 3°).
 */
export const COLLABORATEUR_REGULARISE = [1999, 2008];
/** La première année du statut de conjoint collaborateur. Voir le Python. */
export const ANNEE_DU_CONJOINT_COLLABORATEUR = COLLABORATEUR_REGULARISE[0];

/** L'année depuis laquelle le chef à titre accessoire n'a plus droit qu'à la
 * retraite proportionnelle (L. 732-28 ; R. 732-65). */
export const ANNEE_DU_TITRE_ACCESSOIRE = 1981;

/**
 * Les années du régime des non-salariés agricoles que la retraite forfaitaire
 * ne compte pas, et leurs trimestres (une `Map`) : celles de chef à titre
 * secondaire, pour les pensions d'avant 2026, sauf à qui l'était déjà avant
 * 1981. Voir `annees_hors_forfait` dans le Python.
 */
export function anneesHorsForfait(carriere, durees, code, anneeLiquidation) {
  const hors = new Map();
  if (code !== coordonner.REGIME_DES_NON_SALARIES_AGRICOLES
      || anneeLiquidation >= ANNEE_DU_TITRE_SECONDAIRE) {
    return hors;
  }
  const parAnnee = durees.parAnnee.assurance.get(code) ?? new Map();
  for (const [annee, nombre] of parAnnee) {
    if (annee < ANNEE_DU_TITRE_ACCESSOIRE && nombre > 0) {
      return new Map();
    }
    if (nombre > 0 && carriere.qualiteAgricole(annee) === "chef_secondaire") {
      hors.set(annee, Math.min(nombre, carriere.plafondTrimestres(annee)));
    }
  }
  return hors;
}

/** La fiche de la condition de non-cumul du conjoint agricole. */
export const FICHE_DU_FORFAIT_DU_CONJOINT = "retraite_forfaitaire_du_conjoint_agricole";

/**
 * Les trimestres de CONJOINT que la retraite forfaitaire des non-salariés
 * agricoles ne compte pas : pour une pension prise avant le 8 janvier 1986,
 * le conjoint du chef ne « perçoit la retraite de base [...] s'il n'est pas
 * lui-même bénéficiaire d'un avantage au titre d'un régime de sécurité
 * sociale » (code rural ancien, art. 1122, rédaction du 5 juillet 1980) ; la
 * loi n° 86-19 lève la condition. L'avantage est une pension servie par un
 * autre régime de base ou intégré, que `pensionsDe` liquide (un `Set` de codes,
 * leurs pensions) ; les statuts sont ceux de la version de la fiche
 * `retraite_forfaitaire_du_conjoint_agricole` à la date d'effet.
 */
export function trimestresDuConjointSansForfait(moteur, carriere, durees, code, codes,
  pensionsDe) {
  const date = dateDEffet(carriere);
  if (code !== coordonner.REGIME_DES_NON_SALARIES_AGRICOLES || date === null) {
    return 0;
  }
  const version = moteur.fichesDatees.versionAuxDates(FICHE_DU_FORFAIT_DU_CONJOINT,
    { "liquidation.date_effet": date });
  const statuts = version === null ? [] : (version.parametres.affiliations_sans_cumul ?? []);
  if (statuts.length === 0) {
    return 0;
  }
  let hors = 0;
  const parAnnee = durees.parAnnee.assurance.get(code) ?? new Map();
  for (const [annee, nombre] of parAnnee) {
    if (nombre > 0
        && carriere.lignesDe(annee).some((ligne) => statuts.includes(ligne.affiliation))
        && carriere.qualiteAgricole(annee) === "collaborateur") {
      hors += Math.min(nombre, carriere.plafondTrimestres(annee));
    }
  }
  if (hors === 0) {
    return 0;
  }
  const autres = new Set(codes.filter((autre) => autre !== code
    && ETAGES_DE_SECURITE_SOCIALE.has(moteur.catalogue.obtenir(autre).etage)
    && (durees.trimestresParRegime.get(autre) ?? 0) > 0));
  if (autres.size === 0) {
    return 0;
  }
  return pensionsDe(autres).some((pension) => pension.montant > 0) ? hors : 0;
}

/** Les étages d'un régime de sécurité sociale : la base et les régimes intégrés. */
const ETAGES_DE_SECURITE_SOCIALE = new Set(["base", "integre"]);

/**
 * Les trimestres du régime des non-salariés agricoles que la retraite
 * forfaitaire ne compte pas (`anneesHorsForfait`). Voir
 * `trimestres_hors_forfait` dans le Python.
 */
export function trimestresHorsForfait(carriere, durees, code, anneeLiquidation) {
  let hors = 0;
  for (const nombre of anneesHorsForfait(carriere, durees, code, anneeLiquidation).values()) {
    hors += nombre;
  }
  return hors;
}

/**
 * Ce que la pension majorée de référence et le complément différentiel de la
 * RCO lisent de la pension de base des non-salariés agricoles : le taux plein
 * (durée requise tous régimes, âge du taux plein, inaptitude ou handicap), la
 * durée des années et les trimestres pour enfants à part, la durée de
 * référence DR de la retraite forfaitaire, 150 trimestres au moins, et la
 * surcote, que la PMR retire avant de comparer. La durée ne compte les années
 * de chef à titre secondaire que depuis 2026 ; `chef` ne garde que les années
 * de chef ; `horsForfait` et `anneesHorsForfait`, les trimestres et les années
 * de chef à titre secondaire que le forfait ne compte pas. `coefficient` est
 * celui de la décote ou de la surcote du régime. Voir `eligible_agricole` du
 * Python.
 */
/**
 * Les trimestres du régime, quand chaque annuité se liquide au taux de l'année
 * qui l'a acquise (`annuites_au_taux_de_leur_annee`) : ceux de chaque ligne de
 * cotisation pèsent la durée de la liquidation sur la durée requise de leurs
 * annuités (`duree_requise_des_annuites`, un paramètre de cotisation : note de
 * décision 0009, amendement du 22 novembre 2026). Arrondis au centième.
 *
 * L'ALLOCATION VIAGÈRE (`allocation`, le paramètre `allocation_viagere` de la
 * période) : l'ancien membre du CESE qui n'a pas « un minimum de cinq années
 * de mandat » reçoit, au lieu de la pension normale, une allocation
 * « proportionnelle au nombre d'annuités », dont le montant, « pour les
 * mandats effectués à partir du 16 novembre 2015 et pour les droits acquis à
 * compter de cette date », est « égal à la moitié » (règlement de sa caisse,
 * articles 7, 8 et 20) : en deçà de `en_deca_de_trimestres` trimestres au
 * régime, ceux des années depuis `reduite_des_l_annee` pèsent `coefficient`.
 */
export function annuitesAuTauxDeLeurAnnee(moteur, code, carriere, durees, membres,
  proratisation, numerateur, allocation = null) {
  const parLigne = cumulsParLigne(moteur, code, durees, membres);
  const tous = () => true;
  const reduite = enAllocationViagere(moteur, code, durees, membres, allocation);
  let ajout = 0.0;
  for (const [ligne, cumul] of parLigne) {
    const acquis = cumul(tous);
    if (acquis) {
      const requis = ligne.duree_requise_des_annuites;
      if (!requis) {
        throw new Error(`${code} : la cotisation de ${ligne.du} ne dit pas `
          + "la durée requise de ses annuités (duree_requise_des_annuites)");
      }
      let poids = acquis;
      if (reduite) {
        const depuis = cumul((annee) => annee >= allocation.reduite_des_l_annee);
        poids -= depuis * (1.0 - allocation.coefficient);
      }
      ajout += poids * proratisation / requis - acquis;
    }
  }
  return arrondi((numerateur + ajout) * 100) / 100;
}

/**
 * Les lignes de cotisation du régime, chacune avec le cumul de ses trimestres
 * sous un filtre des années.
 */
function cumulsParLigne(moteur, code, durees, membres) {
  const regime = moteur.catalogue.obtenir(code);
  const table = regime.famille === "fonction_publique" ? "services" : "assurance";
  return regime.cotisation.map((ligne) => [ligne, (filtre) => durees.cumulPlafonne(
    table, membres,
    (annee) => ligne.du <= annee && (ligne.au === null || annee <= ligne.au) && filtre(annee))]);
}

/**
 * La pension est-elle l'allocation viagère (`allocation`, le paramètre
 * `allocation_viagere` de la période) : moins de `en_deca_de_trimestres`
 * trimestres au régime (règlement de la caisse du CESE, articles 7, c, et 8).
 */
export function enAllocationViagere(moteur, code, durees, membres, allocation) {
  if (allocation === null) {
    return false;
  }
  return cumulsParLigne(moteur, code, durees, membres).reduce(
    (somme, [, acquis]) => somme + acquis(() => true), 0.0) < allocation.en_deca_de_trimestres;
}

export function eligibleAgricole(moteur, periode, carriere, releve, membres, trimestres,
  ageLiquidation, indice, coefficient, parLeHandicap, conjoint = 0,
  pensionDesEnfants = 0.0) {
  const durees = releve.durees;
  const code = membres[0];
  const requis = ouvrir.dureeRequise(moteur, periode, carriere)[0];
  const proratisation = dureeProratisation(moteur, periode, carriere, requis)[0];
  const qualite = (annee) => carriere.qualiteAgricole(annee);
  const principales = durees.cumulPlafonne("assurance", membres,
    (annee) => annee >= ANNEE_DU_TITRE_SECONDAIRE || qualite(annee) !== "chef_secondaire");
  const chef = durees.cumulPlafonne("assurance", membres,
    (annee) => qualite(annee) === "chef"
      || (annee >= ANNEE_DU_TITRE_SECONDAIRE && qualite(annee) === "chef_secondaire"));
  const regularise = durees.cumulPlafonne("assurance", membres,
    (annee) => annee >= COLLABORATEUR_REGULARISE[0] && annee <= COLLABORATEUR_REGULARISE[1]
      && qualite(annee) === "collaborateur");
  const avant1999 = durees.cumulPlafonne("assurance", membres,
    (annee) => annee < ANNEE_DU_CONJOINT_COLLABORATEUR && qualite(annee) === "collaborateur");
  const annees = durees.cumulPlafonne("assurance", membres, () => true);
  const toutes = durees.cumulPlafonne("assurance", membres);
  const horsForfait = anneesHorsForfait(carriere, durees, code, carriere.anneeLiquidation);
  let trimestresSansForfait = conjoint;
  for (const nombre of horsForfait.values()) {
    trimestresSansForfait += nombre;
  }
  const enfants = Math.max(0, toutes - annees);
  // Les années au foyer, que le régime général compte (L. 381-1), à quatre trimestres par an au
  // plus avec ceux du régime ; et ceux des enfants, qu'il porte alors et que ce plafond excepte.
  const foyer = new Set(carriere.lignes.filter((ligne) => ligne.revenu_avpf > 0)
    .map((ligne) => ligne.annee));
  const auFoyer = foyer.size === 0 ? 0
    : durees.cumulPlafonne("assurance", [...membres, "regime_general"], (annee) => foyer.has(annee))
      - durees.cumulPlafonne("assurance", membres, (annee) => foyer.has(annee))
      + (durees.horsAnnee.assurance.get("regime_general") ?? 0);
  return {
    indice,
    tauxPlein: trimestres >= requis
      || ageLiquidation >= ouvrir.ageTauxPlein(moteur, periode, carriere)
      || invalidite.tauxPleinDeLInapte(moteur, code, carriere, ageLiquidation)
      || parLeHandicap,
    dureeRequiseAtteinte: trimestres >= requis,
    surcote: Math.max(1.0, coefficient),
    duree: principales,
    chef,
    enfants,
    reference: Math.max(150, proratisation),
    collaborateurRegularise: regularise,
    conjointAvant1999: avant1999,
    auFoyer,
    pensionDesEnfants,
    horsForfait: trimestresSansForfait + enfants,
    anneesHorsForfait: horsForfait.size,
  };
}

/**
 * `nombre` années réparties au prorata des `durees` (R. 173-3-2, II) :
 * arrondies à l'entier non nul le plus proche, 0,5 compté pour un ; les
 * années surnuméraires retranchées à la durée la plus longue, et, à égalité,
 * dans l'ordre de `priorite`. Voir le Python.
 *
 * @param {Map<string, number>} durees trimestres, dans l'ordre des clés.
 * @returns {Map<string, number>}
 */
export function repartirLesAnnees(nombre, durees, minimums = new Map(), priorite = []) {
  const presentes = new Map([...durees].filter(([, duree]) => duree > 0));
  let total = 0;
  for (const duree of presentes.values()) {
    total += duree;
  }
  const parts = new Map();
  if (total <= 0 || nombre <= 0) {
    return parts;
  }
  const minimum = (cle) => Math.max(1, minimums.get(cle) ?? 1);
  for (const [cle, duree] of presentes) {
    parts.set(cle, Math.max(minimum(cle),
      Math.floor((2 * nombre * duree + total) / (2 * total))));
  }
  const rang = (cle) => {
    const indice = priorite.indexOf(cle);
    return indice < 0 ? priorite.length : indice;
  };
  let excedent = [...parts.values()].reduce((somme, n) => somme + n, 0) - nombre;
  const ordre = [...presentes.keys()].sort(
    (a, b) => (presentes.get(b) - presentes.get(a)) || (rang(a) - rang(b)));
  for (const cle of ordre) {
    if (excedent <= 0) {
      break;
    }
    const retire = Math.min(excedent, parts.get(cle) - minimum(cle));
    if (retire > 0) {
      parts.set(cle, parts.get(cle) - retire);
      excedent -= retire;
    }
  }
  return parts;
}

/**
 * Les durées des trois parts de L. 732-24 : celle du 1°, depuis 2016, celle
 * du a et celle du b, d'avant 2016 (R. 732-61 ; R. 732-66, III). Voir le
 * Python.
 */
export function dureesDesNonSalaries(carriere, durees, code) {
  const parAnnee = durees.parAnnee.assurance.get(code) ?? new Map();
  let avant = 0;
  let apres = 0;
  for (const [annee, nombre] of parAnnee) {
    const retenus = Math.min(nombre, carriere.plafondTrimestres(annee));
    if (annee < ANNEE_DES_REVENUS_AGRICOLES) {
      avant += retenus;
    } else {
      apres += retenus;
    }
  }
  const enfants = durees.horsAnnee.assurance.get(code) ?? 0;
  // Les trimestres des enfants vont au 1° (R. 732-61, premier alinéa) ; au a et
  // au b (second alinéa, « Toutefois ») de qui n'a de période qu'avant 2016.
  const dAvant = avant + (apres === 0 ? enfants : 0);
  return [apres > 0 ? apres + enfants : 0, dAvant, dAvant];
}

/**
 * Les points des trimestres d'enfants d'une exploitante agricole : « chaque
 * trimestre supplémentaire accordé en vertu de l'article D. 732-48 ouvre droit
 * à un nombre de points correspondant au quart de celui de la dernière année
 * d'assurance » (D. 732-74 ; décret n° 55-753, article 38, avant 2005).
 * `pointsDe` rend les points d'une année. `{trimestres, annee, points}`, ou
 * `null` hors de ce régime ou sans trimestre d'enfant.
 */
export function pointsDesEnfantsAgricoles(durees, code, pointsDe) {
  if (code !== coordonner.REGIME_DES_NON_SALARIES_AGRICOLES) {
    return null;
  }
  const trimestres = durees.horsAnnee.assurance.get(code) ?? 0;
  const annees = [...durees.parAnnee.assurance.get(code) ?? []]
    .filter(([, nombre]) => nombre > 0).map(([annee]) => annee);
  if (trimestres <= 0 || annees.length === 0) {
    return null;
  }
  const annee = Math.max(...annees);
  return { trimestres, annee, points: pointsDe(annee) * trimestres / 4.0 };
}

/**
 * Les trimestres que des régimes spéciaux doivent, au titre de la coordination, dans la durée de
 * ces régimes : « le total des durées d'assurance accomplies dans les régimes » alignés, que les
 * répartitions comparent (R. 173-3-2, R. 173-4-3), ne les compte pas.
 */
const dusParDesRegimesSpeciaux = (durees, membres) => [
  ...durees.trimestresCoordonnes("assurance", membres).values()].reduce((a, b) => a + b, 0);

/**
 * La première répartition de R. 173-3-2 : `total` années entre les régimes
 * alignés, ensemble (clé `alignes`), et celui des non-salariés agricoles (clé
 * `code`), au prorata de leurs durées. Voir le Python.
 */
export function premiereRepartition(moteur, carriere, releve, code, total, dureeB, duree1) {
  const durees = releve.durees;
  const alignes = [...durees.trimestresParRegime.keys()].filter(
    (autre) => coordonner.REGIMES_ALIGNES.has(autre));
  const groupesAlignes = new Set(alignes.map(
    (autre) => coordonner.teteDeSuccession(moteur, autre, carriere.anneeLiquidation)));
  return repartirLesAnnees(
    total,
    new Map([
      ["alignes", alignes.length > 0 ? durees.cumulPlafonne("assurance", alignes)
        - dusParDesRegimesSpeciaux(durees, alignes) : 0],
      [code, durees.trimestresParRegime.get(code) ?? 0],
    ]),
    new Map([
      ["alignes", carriere.generation >= coordonner.LURA_PREMIERE_GENERATION
        ? 1 : groupesAlignes.size],
      [code, (dureeB > 0 ? 1 : 0) + (duree1 > 0 ? 1 : 0)],
    ]),
    [code, "alignes"],
  );
}

/**
 * La durée d'un régime aligné que les répartitions comparent : ses trimestres
 * année par année, sous le plafond de l'année qui borne aussi la durée qui
 * proratise (`Durees.plafond`), plus ceux des enfants ; pour les artisans et
 * commerçants, les seules années depuis 1973. Voir le Python.
 */
export function dureeDuRegimeAligne(carriere, durees, membres) {
  const sommes = new Map();
  for (const membre of membres) {
    for (const [annee, nombre] of durees.parAnnee.assurance.get(membre) ?? []) {
      if (coordonner.REGIMES_DES_ARTISANS_ET_COMMERCANTS.has(membre)
          && annee < coordonner.ALIGNEMENT_DES_ARTISANS_ET_COMMERCANTS) {
        continue;
      }
      sommes.set(annee, (sommes.get(annee) ?? 0) + nombre);
    }
  }
  let total = 0;
  for (const [annee, somme] of sommes) {
    // Arrêtée au dernier jour du trimestre civil qui précède la date d'effet
    // (circulaire Cnav n° 2004/29, points 2121 et 2122), même l'année où
    // l'exploitant agricole cesse (R. 173-3-2, II).
    total += Math.min(somme, durees.plafond("assurance", annee, membres));
  }
  for (const membre of membres) {
    total += durees.horsAnnee.assurance.get(membre) ?? 0;
  }
  return total - dusParDesRegimesSpeciaux(durees, membres);
}

/**
 * R. 173-4-3 : `total` années au prorata de `duree` sur `somme`, arrondi au
 * plus proche, 0,5 compté pour un, sans descendre sous un ni dépasser `total`.
 */
export function anneesAuProrata(total, duree, somme) {
  if (somme <= 0) {
    return total;
  }
  return Math.min(total, Math.max(1, Math.floor((2 * total * duree + somme) / (2 * somme))));
}

/**
 * Le nombre d'années que retient le salaire annuel moyen d'un régime aligné
 * quand d'autres régimes les partagent, et l'article qui le dit, ou `null` :
 * entre régimes alignés hors liquidation unique depuis 2004 (R. 173-4-3), avec
 * les exploitants agricoles depuis 2026 (R. 173-3-2). Voir le Python.
 */
/**
 * Les trimestres des régimes étrangers « équivalant au régime général » qui
 * réduisent, avec la durée des régimes alignés, les années du salaire annuel
 * moyen de la pension proratisée : de 2004 à juin 2022, « réduites au
 * prorata » ; depuis, hors de la liquidation unique seulement. Voir
 * `trimestres_etrangers_au_salaire_moyen` du Python.
 */
export function trimestresEtrangersAuSalaireMoyen(moteur, carriere, durees, famille) {
  const etranger = durees.etranger ?? null;
  const effet = dateDEffet(carriere);
  if (etranger === null || effet === null || famille === null) {
    return 0;
  }
  const version = moteur.carrieresHorsDeFrance.version("proratisation", {
    "liquidation.date_effet": effet,
    "assure.generation": `${String(carriere.annee_naissance).padStart(4, "0")}-01-01`,
  });
  const regle = version === null ? null : version.parametres.annees_du_salaire_annuel_moyen;
  if (regle === "reduites_au_prorata" || (regle === "entieres_sous_la_liquidation_unique"
      && !coordonner.luraApplicable(carriere))) {
    return etranger.trimestresAuSalaireMoyen(famille);
  }
  return 0;
}

export function anneesDesRegimesAlignes(moteur, carriere, releve, membres, total, etrangers = 0) {
  if (!membres.some((membre) => coordonner.REGIMES_ALIGNES.has(membre))) {
    return null;
  }
  const durees = releve.durees;
  const exploitants = coordonner.REGIME_DES_NON_SALARIES_AGRICOLES;
  const periode = moteur.catalogue.contient(exploitants)
    ? periodeDeLiquidation(moteur.catalogue.obtenir(exploitants), carriere.dateLiquidation)
    : null;
  const reforme = periode !== null && Boolean(periode.meilleures_annees_non_salaries);
  let part = total;
  let article = null;
  if (reforme && (durees.trimestresParRegime.get(exploitants) ?? 0) > 0) {
    const [duree1, , dureeB] = dureesDesNonSalaries(carriere, durees, exploitants);
    const lue = premiereRepartition(moteur, carriere, releve, exploitants, total, dureeB, duree1)
      .get("alignes");
    if (lue === undefined) {
      return null;
    }
    part = lue;
    article = "R. 173-3-2";
  }
  // Chaque régime aligné sa part, hors de la liquidation unique ; et face aux
  // régimes étrangers équivalents.
  const lura = coordonner.luraApplicable(carriere);
  if (etrangers || (!lura
      && carriere.dateLiquidation.rang >= coordonner.REPARTITION_ENTRE_REGIMES_ALIGNES_DEPUIS)) {
    const payeur = (code) => coordonner.teteDeSuccession(moteur, code, carriere.anneeLiquidation)
      + coordonner.pensionAnterieure(carriere, code);
    const propre = payeur(membres[0]);
    const dureesDesGroupes = new Map();
    if (lura) {
      dureesDesGroupes.set(propre, dureeDuRegimeAligne(carriere, durees, membres));
    } else {
      // Un régime, et non un nom de caisse : par leur tête de succession, et par la pension que
      // l'un d'eux sert déjà.
      const groupes = new Map();
      for (const autre of durees.trimestresParRegime.keys()) {
        if (coordonner.REGIMES_ALIGNES.has(autre)) {
          const tete = payeur(autre);
          if (!groupes.has(tete)) {
            groupes.set(tete, []);
          }
          groupes.get(tete).push(autre);
        }
      }
      for (const [tete, groupe] of groupes) {
        const duree = dureeDuRegimeAligne(carriere, durees, groupe);
        if (duree > 0) {
          dureesDesGroupes.set(tete, duree);
        }
      }
    }
    if (dureesDesGroupes.has(propre) && (dureesDesGroupes.size >= 2 || etrangers)) {
      if (reforme && !etrangers) {
        return [repartirLesAnnees(part, dureesDesGroupes, new Map(),
          ["regime_general", "msa_salaries"].map(payeur)).get(propre), "R. 173-3-2"];
      }
      let somme = etrangers;
      for (const duree of dureesDesGroupes.values()) {
        somme += duree;
      }
      return [anneesAuProrata(part, dureesDesGroupes.get(propre), somme),
        etrangers ? "R. 173-4-3, périodes étrangères comprises" : "R. 173-4-3"];
    }
  }
  return article === null ? null : [part, article];
}

/**
 * La moyenne des `annees` meilleures valeurs, toutes s'il y en a moins,
 * arrondie à l'entier le plus proche, 0,5 compté pour un (R. 732-66, II).
 */
export function moyenneDesMeilleuresAnnees(valeurs, annees) {
  const meilleures = [...valeurs].sort((a, b) => b - a).slice(0, Math.max(0, annees));
  if (meilleures.length === 0) {
    return 0;
  }
  const somme = meilleures.reduce((total, valeur) => total + valeur, 0);
  return Math.floor(somme / meilleures.length + 0.5 + 1e-9);
}

/**
 * Les points de chef de 1952 à 1972 se majorent (R. 732-67) : ceux des
 * années civiles de la période. Voir le Python.
 */
export const PERIODE_DES_POINTS_MAJORES = [1952, 1972];

/**
 * Le taux dont se majorent les points de chef de 1952 à 1972, selon leur
 * nombre annuel moyen P : 5 % de 15 à 19,51 points, 3,19 P - 57,23 % jusqu'à
 * 27,34, 1,93 P - 22,74 % au-delà, dans la limite de 45 %, rien sous quinze
 * (décret n° 86-1084, article 2 ; R. 732-67). Voir le Python.
 */
export function tauxDeMajorationDe1952A1972(moyenne) {
  if (moyenne < 15.0) {
    return 0.0;
  }
  if (moyenne <= 19.51) {
    return 0.05;
  }
  if (moyenne <= 27.34) {
    return (3.19 * moyenne - 57.23) / 100.0;
  }
  return Math.min(0.45, (1.93 * moyenne - 22.74) / 100.0);
}

/**
 * Les points annuels `points` (une Map), ceux des années de `chef` de 1952 à
 * 1972 majorés chacun du taux que fixe leur moyenne et arrondis à l'entier
 * supérieur, avec ce taux et cette moyenne (R. 732-67). Voir le Python.
 */
export function majorerLesPointsDe1952A1972(points, chef) {
  const [debut, fin] = PERIODE_DES_POINTS_MAJORES;
  const annees = [...new Set(chef)]
    .filter((annee) => debut <= annee && annee <= fin && (points.get(annee) ?? 0.0) > 0)
    .sort((a, b) => a - b);
  if (annees.length === 0) {
    return [new Map(points), 0.0, 0.0];
  }
  const moyenne = annees.reduce((somme, annee) => somme + points.get(annee), 0)
    / annees.length;
  const taux = tauxDeMajorationDe1952A1972(moyenne);
  const majores = new Map(points);
  if (taux > 0) {
    for (const annee of annees) {
      majores.set(annee, Math.ceil(points.get(annee) * (1.0 + taux) - 1e-9));
    }
  }
  return [majores, taux, moyenne];
}

/**
 * Les pensions prises du 1er juillet 1986 (décret n° 86-1084, articles 1er
 * et 2) au 31 décembre 2025 (D. 732-77, clos le 1er janvier 2026) majorent
 * les points de chef de 1952 à 1972 ; D. 732-77 les majore depuis le
 * 22 avril 2005, soit pour une pension prise depuis le 1er mai. Voir le Python.
 */
export const MAJORATION_DE_1952_A_1972_DEPUIS = new DateMois(1986, 7);
export const MAJORATION_DE_1952_A_1972_JUSQU_A = new DateMois(2026, 1);
export const MAJORATION_DE_1952_A_1972_CODIFIEE_DEPUIS = new DateMois(2005, 5);

/**
 * La pension de chaque année au régime des non-salariés agricoles, des
 * cotisations restées au rendement : `cotisations`, des [année, cotisation
 * revalorisée] ; `annuites`, ce qu'`acquerir.annuitesDuChefDAvant1981` rend
 * des années de chef d'avant 1981. L'année de chef vaut au moins son plancher
 * en points à la valeur `service`, puis le plancher de R. 732-73 ; l'annuité
 * supplémentaire de 1968 à 1970 lui ajoute celle du barème, avant ce
 * dernier plancher. Rend une Map année -> pension.
 */
export function pensionsDesAnneesAgricoles(cotisations, annuites, rendement, service) {
  const parAnnee = new Map();
  for (const [annee, cotisation] of cotisations) {
    parAnnee.set(annee, (parAnnee.get(annee) ?? 0.0) + cotisation);
  }
  const pensions = new Map();
  for (const [annee, cotisation] of parAnnee) {
    const auRendement = cotisation * rendement;
    const annuite = annuites.get(annee);
    if (annuite === undefined || service <= 0) {
      pensions.set(annee, auRendement);
      continue;
    }
    const [bareme, retenu, supplementaire] = annuite;
    const deLAnnee = Math.max(auRendement, bareme * service);
    pensions.set(annee, Math.max(deLAnnee, retenu * service)
      + (supplementaire ? deLAnnee : 0.0));
  }
  return pensions;
}

/**
 * Les pensions prises du 1er juillet 1986 au 21 avril 2005 écartent de la
 * majoration des points de 1952 à 1972 « les années pour lesquelles des
 * points supplémentaires ont été accordés en application du décret susvisé
 * du 26 juin 1968 ainsi que les points afférents auxdites années » (décret
 * n° 86-1084, article 2, LEGIARTI000006769405) ; D. 732-77, qui lui succède,
 * ne les écarte plus.
 */
export function anneesDeLaMajorationDe1952A1972(chef, annuites, dateLiquidation) {
  if (dateLiquidation.rang >= MAJORATION_DE_1952_A_1972_CODIFIEE_DEPUIS.rang) {
    return chef;
  }
  return chef.filter((annee) => !(annuites.get(annee)?.[2] ?? false));
}

/**
 * La majoration des points de chef de 1952 à 1972 des pensions prises du
 * 1er juillet 1986 au 31 décembre 2025 : un seul taux, celui que fixe leur
 * nombre annuel moyen, sur la pension que valent ces années, sans arrondi
 * par année (décret n° 86-1084, article 2, puis D. 732-77). `cotisations` :
 * des [année, cotisation revalorisée] ; `chef` : les années de chef. Rend
 * [majoration en euros, taux, moyenne]. Voir le Python.
 */
export function majorationDesPointsDe1952A1972DAvant2026(cotisations, chef, rendement,
  service) {
  const [debut, fin] = PERIODE_DES_POINTS_MAJORES;
  const deChef = new Set(chef);
  const parAnnee = new Map();
  for (const [annee, cotisation] of cotisations) {
    if (debut <= annee && annee <= fin && deChef.has(annee)) {
      parAnnee.set(annee, (parAnnee.get(annee) ?? 0.0) + cotisation);
    }
  }
  const annees = [...parAnnee.keys()].filter((annee) => parAnnee.get(annee) > 0)
    .sort((a, b) => a - b);
  if (annees.length === 0 || service <= 0) {
    return [0.0, 0.0, 0.0];
  }
  const pensions = annees.map((annee) => parAnnee.get(annee) * rendement);
  const moyenne = pensions.reduce((somme, pension) => somme + pension / service, 0)
    / annees.length;
  const taux = tauxDeMajorationDe1952A1972(moyenne);
  return [taux * pensions.reduce((somme, pension) => somme + pension, 0), taux, moyenne];
}

/**
 * La pension des non-salariés agricoles depuis le 1er janvier 2026 :
 * L. 732-24 dans sa rédaction de 2026 — le revenu annuel moyen des
 * meilleures années depuis 2016 (1°), la retraite forfaitaire sur la durée
 * d'avant 2016 (2°, a), la moyenne des points des meilleures années d'avant
 * 2016 (2°, b) —, et, en 2026 et 2027, la plus forte de ce calcul et du
 * calcul provisoire. Voir le Python.
 */
export function pensionDesNonSalariesAgricoles(moteur, periode, carriere, releve, code,
  trimestres, ageLiquidation, anneeLiquidation, ignorerPenaliteAge) {
  const { durees, droits } = releve;
  const regime = moteur.catalogue.obtenir(code);
  let fiabilite = regime.fiabilite;
  const [requis, fiabiliteDuree] = ouvrir.dureeRequise(moteur, periode, carriere);
  const [proratisation, fiabiliteProrata] = dureeProratisation(
    moteur, periode, carriere, requis);
  for (const lue of [fiabiliteDuree, fiabiliteProrata, droits.fiabilitePoints.get(code)]) {
    if (lue !== null && lue !== undefined) {
      fiabilite = Math.min(fiabilite, lue);
    }
  }
  const coupure = ANNEE_DES_REVENUS_AGRICOLES;
  const [duree1, dureeA, dureeB] = dureesDesNonSalaries(carriere, durees, code);

  // LE NOMBRE D'ANNÉES DE CHAQUE MOYENNE (R. 173-3-2).
  const enfantsMajores = durees.enfants !== null ? carriere.nombre_enfants : 0;
  const total = nombreDAnneesRetenues(
    moteur, periode, carriere, carriere.annee_naissance, enfantsMajores);
  const premiere = premiereRepartition(moteur, carriere, releve, code, total, dureeB, duree1);
  const seconde = repartirLesAnnees(
    premiere.get(code) ?? 0, new Map([["avant", dureeB], ["apres", duree1]]),
    new Map(), ["avant", "apres"],
  );
  const anneesAvant = seconde.get("avant") ?? 0;
  const anneesApres = seconde.get("apres") ?? 0;

  // 2° b) LES POINTS D'AVANT 2016, par la moyenne de leurs meilleures années.
  const valeur = valeurPointFiche(moteur, periode, anneeLiquidation);
  const coefficientDuree = requis > 0 ? 150.0 / requis : 1.0;
  const service = valeur * coefficientDuree;
  const pointsParAnnee = new Map();
  for (const [regimeDuCredit, annee, points] of droits.points) {
    if (regimeDuCredit === code) {
      pointsParAnnee.set(annee, (pointsParAnnee.get(annee) ?? 0.0) + points);
    }
  }
  // Les cotisations restées au rendement, comptées en points ; les années de
  // chef d'avant 1981 au plancher de leur barème (`pensionsDesAnneesAgricoles`).
  const auRendement = droits.cotisations.filter(([regimeDuCredit, annee]) =>
    regimeDuCredit === code && annee < coupure && service > 0)
    .map(([, annee, cotisation]) => [annee, cotisation]);
  if (auRendement.length > 0) {
    const [rendement, fiabiliteRendement] = moteur.rendements.rendement(
      periode.points_de ?? code, Math.min(anneeLiquidation, derniereAnnee(regime)));
    fiabilite = Math.min(fiabilite, fiabiliteRendement);
    const pensions = pensionsDesAnneesAgricoles(auRendement,
      acquerir.annuitesDuChefDAvant1981(moteur, carriere), rendement, service);
    for (const [annee, pension] of pensions) {
      pointsParAnnee.set(annee, (pointsParAnnee.get(annee) ?? 0.0) + pension / service);
    }
  }
  // Les points de chef de 1952 à 1972, majorés année par année (R. 732-67).
  const [pointsMajores, taux1952, moyenne1952] = majorerLesPointsDe1952A1972(
    pointsParAnnee, [...pointsParAnnee.keys()].filter(
      (annee) => ["chef", "chef_secondaire"].includes(carriere.qualiteAgricole(annee))));
  const majoration1952 = taux1952 > 0
    ? `points de chef de 1952 à 1972 majorés de ${formatPourcentage(taux1952, 2)}, `
      + `pour une moyenne de ${formatFixe(moyenne1952, 2)} points par an (R. 732-67)`
    : null;
  const pointsAvant = [...pointsMajores].filter(([annee]) => annee < coupure)
    .map(([, points]) => points);
  const retenues = Math.min(anneesAvant, pointsAvant.length);
  const moyenne = dureeB > 0 ? moyenneDesMeilleuresAnnees(pointsAvant, anneesAvant) : 0;
  const pointsB = moyenne * dureeB / 4.0;
  const partB = pointsB * service;

  // 2° a) LA RETRAITE FORFAITAIRE, au prorata de la durée d'avant 2016 :
  // 3 905,37 € au 1er janvier 2025, « revalorisé dans les conditions prévues
  // à l'article L. 161-23-1 » (D. 732-62 depuis 2026), par la ligne servie.
  const effet = carriere.dateLiquidation;
  const [forfait, fiabiliteForfait] = forfaitAgricoleEntier(
    moteur, periode, anneeLiquidation, effet.annee === anneeLiquidation ? effet.mois : 1);
  if (fiabiliteForfait !== null) {
    fiabilite = Math.min(fiabilite, fiabiliteForfait);
  }
  const retenueA = Math.min(dureeA, proratisation);
  const partA = proratisation > 0 ? forfait * retenueA / proratisation : 0.0;

  // 1° LE REVENU ANNUEL MOYEN DEPUIS 2016, au taux plein du régime général.
  const taux = periodeDeLiquidation(moteur.catalogue.obtenir("regime_general"),
    carriere.dateLiquidation).taux_plein || 0.5;
  const retenue1 = Math.min(duree1, proratisation);
  const revenuMoyen = retenue1 > 0 && anneesApres > 0
    ? salaireDeReference(
      moteur, code, carriere, periode, anneeLiquidation, true,
      carriere.annee_naissance, false, [code], 0, coupure, anneesApres, true, dureeB > 0)
    : 0.0;
  const part1 = proratisation > 0 ? revenuMoyen * taux * retenue1 / proratisation : 0.0;

  let coefficient = 1.0;
  if (!ignorerPenaliteAge) {
    coefficient = abattementPoints(
      moteur, periode, carriere, trimestres,
      dureeDuRegimeEnPoints(moteur, periode, carriere, requis), ageLiquidation,
      anneeLiquidation, durees.trimestresParRegime.get(code) ?? 0, false, null, durees,
      false, code,
    );
  }
  const minoration = Math.min(coefficient, 1.0);
  const majoration = Math.max(coefficient, 1.0);

  const termes = [];
  if (part1 > 0) {
    termes.push(`revenu annuel moyen ${formatFixe(revenuMoyen, 2, true)} € × taux `
      + `${formatPourcentage(taux, 3)} × ${retenue1}/${proratisation}`);
  }
  if (partA > 0) {
    termes.push(`forfait ${formatFixe(partA, 2, true)} € (${retenueA}/${proratisation})`);
  }
  if (partB > 0) {
    // Le rapport de cent cinquante à la durée, à six décimales comme la
    // valeur du point : voir le Python.
    termes.push(`${formatFixe(pointsB, 2, true)} points × valeur de service `
      + `${sansZerosInutiles(valeur, 6)} € × ${sansZerosInutiles(coefficientDuree, 6)}`);
  }
  const brut = (part1 + partA + partB) * minoration;
  const plafond = 0.5 * moteur.macro.plafond_securite_sociale.valeur(anneeLiquidation);
  let montant;
  let detail;
  if (brut > plafond) {
    montant = plafond * majoration;
    detail = `moitié du plafond ${formatFixe(plafond, 2, true)} €`
      + (majoration === 1.0 ? "" : ` × coefficient de majoration ${formatFixe(majoration, 4)}`)
      + ` (L. 732-24, III), au lieu de ${formulePoints(termes, minoration)}`;
  } else {
    montant = brut * majoration;
    detail = formulePoints(termes, coefficient);
  }
  let explications = [];
  if (partB > 0) {
    explications.push(`${moyenne} points par an, moyenne arrondie des ${retenues} `
      + `meilleures années d'avant 2016, sur ${dureeB} trimestres`);
    if (majoration1952 !== null) {
      explications.push(majoration1952);
    }
  }
  if (part1 > 0) {
    explications.push(`revenu des ${anneesApres} meilleures années depuis 2016`);
  }

  if (periode.calcul_provisoire_non_salaries) {
    // LE CALCUL PROVISOIRE de 2026 et 2027 : le forfait sur toute la durée
    // d'activité, et les points d'après 2016 un à un, avec ceux des enfants
    // (D. 732-74, que l'article 6 du décret n° 2025-1409 maintient). Sans
    // période depuis 2016, les points d'avant comptent déjà les enfants.
    const enfants = duree1 > 0
      ? pointsDesEnfantsAgricoles(durees, code, (annee) => pointsMajores.get(annee) ?? 0.0)
      : null;
    const retenue = Math.min((durees.trimestresParRegime.get(code) ?? 0)
      - (durees.horsAnnee.assurance.get(code) ?? 0), proratisation);
    const forfaitTotal = proratisation > 0 ? forfait * retenue / proratisation : 0.0;
    const pointsApres = [...pointsMajores].filter(([annee]) => annee >= coupure)
      .reduce((somme, [, points]) => somme + points, 0);
    const pointsProvisoires = pointsB + pointsApres + (enfants?.points ?? 0.0);
    const termesProvisoires = [];
    if (pointsProvisoires > 0) {
      termesProvisoires.push(`${formatFixe(pointsProvisoires, 2, true)} points × valeur `
        + `de service ${sansZerosInutiles(valeur, 6)} € × `
        + `${sansZerosInutiles(coefficientDuree, 6)}`);
    }
    if (forfaitTotal > 0) {
      termesProvisoires.push(
        `forfait ${formatFixe(forfaitTotal, 2, true)} € (${retenue}/${proratisation})`);
    }
    const provisoire = (pointsProvisoires * service + forfaitTotal) * coefficient;
    if (provisoire > montant) {
      explications = partB > 0
        ? [`dont ${formatFixe(pointsB, 2, true)} points d'avant 2016, ${moyenne} par an, `
          + `moyenne arrondie des ${retenues} meilleures années`,
        ...(majoration1952 !== null ? [majoration1952] : [])]
        : [];
      if (enfants !== null && enfants.points > 0) {
        explications.push(`dont ${formatFixe(enfants.points, 2, true)} points pour `
          + `${enfants.trimestres} trimestres d'enfants, le quart de l'année `
          + `${enfants.annee} chacun (D. 732-74)`);
      }
      explications.push(`calcul provisoire de 2026 et 2027, que le recalcul de 2028 `
        + `ne dépasse pas (${formatFixe(montant, 2, true)} €)`);
      montant = provisoire;
      detail = formulePoints(termesProvisoires, coefficient);
    } else {
      explications.push(`recalcul de 2028, plus fort que le calcul provisoire de 2026 `
        + `et 2027 (${formatFixe(provisoire, 2, true)} €)`);
    }
  }
  if (explications.length > 0) {
    detail += ` ; ${explications.join(" ; ")}`;
  }
  return {
    regime: code,
    montant,
    type_calcul: periode.type_calcul,
    detail,
    fiabilite,
  };
}

/** Une année se lit au 31 décembre ; une date (DateMois ou « AAAA-MM-JJ »), au 1er de son mois. */
function anneeEtMois(quand) {
  if (typeof quand === "number") {
    return [quand, 12];
  }
  if (typeof quand === "string") {
    return [Number(quand.slice(0, 4)), Number(quand.slice(5, 7))];
  }
  return [quand.annee, quand.mois];
}

/**
 * Le multiplicateur de la valeur du point pour la génération de l'assuré,
 * quand la période renvoie à une fiche qui le donne (`valeur_par_generation`) :
 * la version en vigueur à la date d'effet dit le multiplicateur de chaque
 * tranche de générations, rapporté à la série de `valeurs_point.csv`. La complémentaire de la CAVP seule : statuts
 * du 23 juin 2011, article 12 ; règlement du 10 juillet 2026, article 8.
 */
export function coefficientDeGeneration(moteur, periode, carriere) {
  if (!periode.valeur_par_generation) {
    return 1.0;
  }
  const regle = moteur.fichesDatees.regle(
    periode.valeur_par_generation, dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET);
  if (regle === null) {
    throw new Error(`${periode.valeur_par_generation} : aucune version à la date d'effet`);
  }
  // Les tranches de générations, dans l'ordre : la première qui contient
  // l'année de naissance, la dernière (`nes_jusqu_en: null`) pour les autres.
  const tranche = regle.multiplicateur_par_generation.find(
    (t) => t.nes_jusqu_en === null || carriere.annee_naissance <= t.nes_jusqu_en);
  return tranche.multiplicateur;
}

/**
 * La valeur de service par tranche d'années d'acquisition, quand la période
 * renvoie à une fiche qui la donne (`valeur_par_tranche`) : « Les points non
 * liquidés et acquis antérieurement au 1er janvier 2006 ouvrent droit à un
 * montant annuel de pension égal à la somme des produits du nombre de points
 * acquis chaque année par une valeur de service du point. Cette valeur […]
 * peut varier selon l'année durant laquelle les points ont été acquis et selon
 * l'année de liquidation de la pension » (L. 645-5, deuxième alinéa).
 *
 * La version en vigueur à la date d'effet donne ses `tranches` — les années
 * `acquis_de` à `acquis_jusqu_en`, bornes comprises, `null` pour ouvertes, et
 * leur `valeur_euros`, en euros courants de cette version — ; les points
 * acquis hors de toute tranche gardent `service`, la valeur du régime. Quand
 * `revalorisation_des_tranches` vaut `comme_le_point`, les valeurs suivent
 * celle du régime depuis l'année `revalorisees_depuis` (les directeurs de
 * laboratoire, depuis 2011 : décret n° 2007-597, art. 3).
 *
 * Rend null sans tranche ; sinon la valeur moyenne d'un point, que la formule
 * affiche, et le détail des tranches.
 */
export function serviceParTranche(moteur, periode, carriere, credits, code, service,
  anneeLiquidation, points) {
  if (!periode.valeur_par_tranche || !(points > 0)) {
    return null;
  }
  const jour = dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET;
  const regle = moteur.fichesDatees.regle(periode.valeur_par_tranche, jour);
  if (regle === null) {
    throw new Error(`${periode.valeur_par_tranche} : aucune version à la date d'effet`);
  }
  const tranches = regle.tranches ?? [];
  if (tranches.length === 0) {
    return null;
  }
  const facteur = facteurDeLaGrille(moteur, periode, periode.valeur_par_tranche, regle, jour);
  const acquis = tranches.map(() => 0.0);
  for (const [regime, annee, credites] of credits) {
    if (regime !== code) {
      continue;
    }
    const rang = tranches.findIndex((t) => (t.acquis_de ?? -Infinity) <= annee
      && annee <= (t.acquis_jusqu_en ?? Infinity));
    if (rang >= 0) {
      acquis[rang] += credites;
    }
  }
  const hors = points - acquis.reduce((somme, p) => somme + p, 0.0);
  let montant = hors * service;
  const morceaux = [];
  tranches.forEach((t, rang) => {
    if (acquis[rang] <= 0) {
      return;
    }
    const valeur = t.valeur_euros * facteur;
    montant += acquis[rang] * valeur;
    const annees = t.acquis_de === null && t.acquis_jusqu_en === null ? ""
      : t.acquis_de === null ? ` acquis jusqu'en ${t.acquis_jusqu_en}`
        : t.acquis_jusqu_en === null ? ` acquis depuis ${t.acquis_de}`
          : ` acquis de ${t.acquis_de} à ${t.acquis_jusqu_en}`;
    morceaux.push(`${formatFixe(acquis[rang], 2, true)} points${annees} × `
      + `${sansZerosInutiles(valeur, 6)} €`);
  });
  if (hors > 1e-9) {
    morceaux.push(`${formatFixe(hors, 2, true)} points × ${sansZerosInutiles(service, 6)} €`);
  }
  return { moyenne: montant / points, texte: morceaux.join(", ") };
}

/**
 * Ce que les valeurs d'une grille ont pris au jour `jour` (AAAA-MM-JJ) depuis
 * l'année `revalorisees_depuis` qui les a fixées : rien (`aucune`) ; la hausse
 * du point du régime (`comme_le_point`) ; ou, chaque `revalorisees_chaque`
 * (mois et jour), les prix de l'année écoulée (`prix_de_l_annee_ecoulee`).
 */
function facteurDeLaGrille(moteur, periode, fiche, regle, jour) {
  const annee = Number(jour.slice(0, 4));
  switch (regle.revalorisation_des_tranches) {
    case "aucune":
      return 1.0;
    case "comme_le_point":
      return valeurPointFiche(moteur, periode, annee)
        / valeurPointFiche(moteur, periode, regle.revalorisees_depuis);
    case "prix_de_l_annee_ecoulee": {
      const derniere = jour.slice(5) < regle.revalorisees_chaque ? annee - 1 : annee;
      return moteur.macro.coefficientPrix(regle.revalorisees_depuis - 1, derniere - 1);
    }
    default:
      throw new Error(`${fiche} : revalorisation des tranches `
        + `${regle.revalorisation_des_tranches} inconnue`);
  }
}

/**
 * La fiche de la valeur de service par tranche du régime (`valeur_par_tranche`
 * de sa dernière période qui en nomme une), que la pension servie suit à
 * chaque exercice ; `null` sans grille.
 */
export function ficheDeLaGrille(regime) {
  for (let rang = regime.liquidation.length - 1; rang >= 0; rang -= 1) {
    const fiche = regime.liquidation[rang].valeur_par_tranche;
    if (fiche) {
      return fiche;
    }
  }
  return null;
}

/**
 * La valeur moyenne d'un point de la pension servie au jour `jour`
 * (AAAA-MM-JJ), liquidée le jour `liquidee` : celle de l'EXERCICE, non celle
 * du départ revalorisée. L. 645-5 : la valeur des points d'avant 2006 « peut
 * varier selon l'année durant laquelle les points ont été acquis et selon
 * l'année de liquidation de la pension », et chaque décret la fixe « pour
 * l'exercice » (n° 2008-1044, art. 5 ; n° 2007-458, art. 3 ; n° 2007-597,
 * art. 3).
 *
 * La version de la fiche en vigueur au jour donne la grille de l'exercice :
 * `selon_la_liquidation`, de la plus ancienne classe à la plus récente, les
 * `tranches` des pensions liquidées avant `liquidees_avant` ; `tranches`,
 * celles des autres. Les points hors des tranches ont la valeur de service du
 * régime au jour (`servi`). `points` : tous les
 * points de la pension ; `parAnnee` : `[année, points]` acquis chaque année.
 * Rend null quand le régime n'a pas de période au jour.
 */
export function valeurDeLExercice(moteur, regime, fiche, jour, liquidee, points, parAnnee) {
  const periode = regime.aLaDate(jour);
  if (periode === null || !(points > 0)) {
    return null;
  }
  const annee = Number(jour.slice(0, 4));
  const service = valeurPointFiche(moteur, periode, annee);
  const regle = moteur.fichesDatees.regle(fiche, jour);
  if (regle === null) {
    throw new Error(`${fiche} : aucune version au ${jour}`);
  }
  const classe = (regle.selon_la_liquidation ?? []).find((c) => liquidee < c.liquidees_avant);
  const tranches = (classe ?? regle).tranches ?? [];
  const facteur = facteurDeLaGrille(moteur, periode, fiche, regle, jour);
  let montant = 0.0;
  let rangees = 0.0;
  for (const [acquis, credites] of parAnnee) {
    const tranche = tranches.find((t) => (t.acquis_de ?? -Infinity) <= acquis
      && acquis <= (t.acquis_jusqu_en ?? Infinity));
    if (tranche !== undefined) {
      montant += credites * tranche.valeur_euros * facteur;
      rangees += credites;
    }
  }
  montant += (points - rangees) * service;
  return montant / points;
}

/** Le régime de base des libéraux, et la fiche de son allocation d'avant 2004. */
const REGIME_DES_LIBERAUX = "cnavpl";
export const FICHE_DE_L_ALLOCATION_DES_LIBERAUX = "cnavpl_montant_allocation";

/**
 * Les bases des autres non-salariés, dont les années s'ajoutent à celles du
 * libéral qui n'a pas la durée d'exercice ; deux régimes qui se succèdent dans
 * un même métier n'en font qu'un.
 */
const AUTRES_NON_SALARIES = [
  ["cancava_avant_1973", "cancava"], ["organic_avant_1973", "organic"], ["msa_non_salaries"],
];

/** Le montant en francs en vigueur au jour `jour`, en euros ; `null` avant le premier. */
function enEurosAuJour(montants, jour) {
  const lignes = (montants ?? []).filter((ligne) => ligne.depuis <= jour);
  return lignes.length === 0 ? null : lignes[lignes.length - 1].francs / FRANCS_PAR_EURO;
}

/**
 * L'allocation de vieillesse entière des libéraux au mois `mois` de `annee`, en
 * euros par an, avec les paramètres de la version qui la fixe ; `null` depuis
 * 2004, où la pension est en points. Les montants propres aux non-salariés
 * jusqu'en octobre 1964, l'allocation aux vieux travailleurs salariés ensuite.
 */
function montantDeLAllocation(moteur, annee, mois) {
  const jour = dateIso(annee, mois, 1);
  const parametres = moteur.fichesDatees.version(
    FICHE_DE_L_ALLOCATION_DES_LIBERAUX, jour)?.parametres;
  if (!parametres?.points_de_l_allocation) {
    return null;
  }
  const propre = parametres.avts_depuis !== undefined && jour >= parametres.avts_depuis
    ? null : enEurosAuJour(parametres.montants_francs, jour);
  if (propre !== null) {
    return { montant: propre, parametres, fiabilite: Fiabilite.HAUTE, jour };
  }
  const avts = moteur.minimumContributif.avts(annee, mois);
  return avts === null ? null : {
    montant: avts[0] * parametres.part_de_l_avts,
    parametres,
    fiabilite: parametres.part_de_l_avts === 1 ? avts[1] : Fiabilite.MOYENNE,
    jour,
  };
}

/**
 * L'ALLOCATION DES LIBÉRAUX à une pension d'avant 2004 : ses points, un
 * soixantième en valant cent (loi n° 2003-775, article 96, II), leur
 * fiabilité et la formule ; `null` depuis 2004. `points` sont ceux des
 * trimestres cotisés depuis 1949.
 *
 * - Jusqu'en juin 1978, un montant, le même pour tous, à qui a la durée
 *   d'exercice, dix puis quinze années ; rien en deçà (décret n° 49-456,
 *   article 7).
 * - De juillet 1978 à 1982, ce montant, majoré d'un soixantième du taux de la
 *   caisse par trimestre cotisé au-delà du soixantième (décret n° 78-446).
 * - Depuis 1983, autant de soixantièmes que de trimestres, cent cinquante au
 *   plus, et soixante à qui a quinze années d'assurance et d'exercice (décret
 *   n° 83-677 ; R. 643-10 et R. 643-11).
 */
function allocationDesLiberaux(moteur, carriere, points) {
  const effet = carriere.dateLiquidation;
  const entiere = montantDeLAllocation(moteur, effet.annee, effet.mois);
  if (entiere === null) {
    return null;
  }
  const { parametres, fiabilite } = entiere;
  // Tout l'exercice compte, celui d'avant 1949 compris (décret n° 49-456, article 6 quater).
  const depuis = dateIso(carriere.annee_naissance, 1, 1);
  const exercice = (code) => anneesDExercice(moteur, carriere, code, depuis);
  const euros = `${formatFixe(entiere.montant, 2, true)} €`;
  const parSoixantieme = parametres.points_de_l_allocation / 60;
  const trimestres = points / parSoixantieme;
  if (parametres.soixantiemes) {
    const annees = parametres.exercice_de_l_allocation_entiere_annees;
    if (trimestres < parametres.trimestres_de_l_allocation
        && exercice(REGIME_DES_LIBERAUX) >= annees - 1e-9) {
      return { points: parametres.points_de_l_allocation, fiabilite,
        detail: `allocation entière ${euros}, pour ${annees} ans d'assurance et d'exercice` };
    }
    const retenus = Math.min(trimestres, parametres.trimestres_maximum);
    return { points: retenus * parSoixantieme, fiabilite,
      detail: `${sansZerosInutiles(retenus, 2)}/60 de l'allocation aux vieux travailleurs `
        + `salariés ${euros}`
        + (retenus < trimestres ? ` (${sansZerosInutiles(trimestres, 2)} trimestres, `
          + `${parametres.trimestres_maximum} au plus)` : "") };
  }
  const minimum = parametres.exercice_minimum_annees;
  const annees = exercice(REGIME_DES_LIBERAUX);
  if (annees < minimum - 1e-9) {
    const autres = AUTRES_NON_SALARIES.reduce((total, codes) =>
      total + Math.max(...codes.map((code) => exercice(code))), 0.0);
    if (entiere.jour < parametres.coordination_depuis || annees + autres < minimum - 1e-9) {
      return { points: 0.0, fiabilite,
        detail: `allocation non attribuée : moins de ${minimum} ans d'exercice `
          + "(décret n° 49-456, article 7)" };
    }
    // La coordination des non-salariés (décret n° 55-1187), dont seule la
    // notice est lue : la part de ses années de libéral.
    return { points: parametres.points_de_l_allocation * annees / minimum,
      fiabilite: Math.min(fiabilite, Fiabilite.ESTIMEE),
      detail: `${sansZerosInutiles(annees, 2)}/${minimum} de l'allocation ${euros}, le reste `
        + "de la durée venant des autres régimes de non-salariés" };
  }
  const taux = enEurosAuJour(parametres.taux_de_la_majoration_francs, entiere.jour);
  const auDela = taux === null ? 0.0
    : Math.max(0.0, trimestres - parametres.trimestres_de_l_allocation);
  if (auDela === 0) {
    return { points: parametres.points_de_l_allocation, fiabilite,
      detail: `allocation ${euros}, la même pour tous` };
  }
  return {
    points: parametres.points_de_l_allocation * (1 + auDela / 60 * taux / entiere.montant),
    fiabilite,
    detail: `allocation ${euros} + ${sansZerosInutiles(auDela, 2)} trimestres au-delà de `
      + `${parametres.trimestres_de_l_allocation} × 1/60 de ${formatFixe(taux, 2, true)} €`,
  };
}

/**
 * Ce que vaut, au jour `quand`, un point acquis dans ``code``.
 *
 * `quand` est la date d'effet d'une pension — un DateMois, ou une date
 * « AAAA-MM-JJ » lue au 1er de son mois — ou une année, lue au 31 décembre.
 * La liquidation sert la valeur du jour, « la valeur de service du point de
 * retraite du régime à cette même date » (circulaire Agirc-Arrco 2020-02-DRJ),
 * que `ValeursPoint.serviceAu` lit. Voir le Python.
 *
 * Un régime fermé ne sert plus ses points : ils ont été convertis dans son
 * successeur, au coefficient que l'accord de fusion a fixé. La méthode remonte
 * la chaîne des successions en cumulant ces coefficients, qui sont LUS dans
 * ``regimes/conversions_points.csv`` et non plus déduits d'un rapport de
 * valeurs de service.
 *
 * Les déduire coûtait cher : la valeur du successeur était lue à sa PREMIÈRE
 * année publiée, or les séries `arrco` et `ircantec` sont rétro-remplies bien
 * avant leur fusion. Le point UNIRS ressortait quinze fois trop cher pour
 * toute liquidation postérieure à 1998, le point IPACTE cinquante fois trop
 * cher au-delà de 2022. Et là où les bornes tombaient juste, la valeur était
 * celle du 31 décembre quand la conversion s'opère au 1er janvier.
 *
 * Quand la chaîne s'arrête — plus de successeur, ou aucun coefficient déclaré
 * — la dernière valeur publiée est ramenée en euros de la liquidation par
 * l'indice des prix, approximation signalée par la fiabilité.
 */
export function valeurDuPoint(moteur, code, quand) {
  const [anneeLiquidation, mois] = anneeEtMois(quand);
  if (code === REGIME_DES_LIBERAUX) {
    const allocation = montantDeLAllocation(moteur, anneeLiquidation, mois);
    if (allocation !== null) {
      return [allocation.montant / allocation.parametres.points_de_l_allocation,
        allocation.fiabilite];
    }
  }
  let conversion = 1.0;
  let courant = code;
  let fiabilite = Fiabilite.CERTIFIEE;
  for (let garde = 0; garde < moteur.catalogue.taille + 1; garde += 1) {
    const derniere = moteur.valeursPoint.derniereAnneeServie(courant);
    if (derniere === null) {
      return null;
    }
    if (anneeLiquidation <= derniere) {
      const valeur = moteur.valeursPoint.serviceAu(courant, anneeLiquidation, mois);
      if (valeur === null) {
        // Liquidation antérieure au premier barème publié. Symétrique du cas
        // ci-dessous : la première valeur connue est ramenée en euros de la
        // liquidation par l'indice des prix, et la fiabilité tombe pour le dire.
        const premiereConnue = moteur.valeursPoint.premiereAnneeServie(courant);
        const ancienne = moteur.valeursPoint.service(courant, premiereConnue);
        return [
          conversion * ancienne[0]
            * moteur.macro.coefficientPrix(premiereConnue, anneeLiquidation),
          Math.min(fiabilite, ancienne[1], Fiabilite.MOYENNE),
        ];
      }
      return [conversion * valeur[0], Math.min(fiabilite, valeur[1])];
    }

    const successeur = moteur.catalogue.contient(courant)
      ? moteur.catalogue.obtenir(courant).integre_dans
      : null;
    const reprise = successeur
      ? moteur.conversionsPoints.fusion(courant, successeur)
      : null;
    if (reprise === null) {
      // AVEC UN AN DE RETARD : la revalorisation du 1er janvier suit les prix
      // de l'année écoulée (L. 161-25). Voir le Python.
      const millesime = moteur.valeursPoint.millesime(courant, anneeLiquidation, mois);
      if (millesime <= derniere) {
        // Avant le relèvement de l'année, la dernière valeur publiée reste celle du jour.
        const valeur = moteur.valeursPoint.service(courant, millesime);
        return [conversion * valeur[0], Math.min(fiabilite, valeur[1])];
      }
      // La convention du COR l'emporte sur les prix pour l'Agirc-Arrco
      // (`conventions_points`, ValeursPoint.indiceConvenu).
      const ancienne = moteur.valeursPoint.service(courant, derniere);
      return [
        conversion * ancienne[0]
          * moteur.valeursPoint.indiceConvenu(courant, "valeur_service", derniere,
            millesime, moteur.macro, ["prix", 1]),
        Math.min(fiabilite, ancienne[1], Fiabilite.MOYENNE),
      ];
    }

    conversion *= reprise.coefficient;
    fiabilite = Math.min(fiabilite, reprise.fiabilite);
    courant = successeur;
  }
  return null;
}

/**
 * La rémunération que ce régime liquide : `assietteDeReference`, et, pour un
 * régime à grille, le salaire forfaitaire de la catégorie — le marin liquide
 * « sur le salaire forfaitaire de la catégorie dans laquelle il a été
 * classé » (R. 11), non sur sa paie. Proratisé sur les mois de l'année.
 */
export function assietteDeReference(moteur, periode, ligne) {
  // Une année RÉTABLIE porte au compte le dernier traitement : voir `retablir` (`droit/coordonner.js`).
  if (ligne.revenu_retabli > 0 && periode.assiette !== "primes_uniquement") {
    return ligne.revenu_retabli;
  }
  if (periode.assiette_grille) {
    const forfaitGrille = moteur.grilles.forfait(
      periode.assiette_grille, ligne.annee, ligne.revenuAnnualise,
      (a) => salaireMoyenAnnuel(moteur.macro, a),
    );
    if (forfaitGrille !== null) {
      return forfaitGrille[0] * ligne.fraction_annee;
    }
  }
  if (periode.assiette_forfaitaire) {
    // L'ASSIETTE FORFAITAIRE EST AUSSI LE SALAIRE PORTÉ AU COMPTE : le
    // salaire annuel moyen du régime des cultes est fait du forfait de
    // l'année, « une base SMIC pour tous les assurés cultuels » (CAVIMAC).
    // Voir `_assiette_de_reference` dans le Python.
    const annuelle = moteur.catalogue.obtenir(periode.regime).deLAnnee(ligne.annee)[0] ?? periode;
    if (annuelle.assiette_repere_smic !== null && annuelle.assiette_repere_smic !== undefined) {
      // Au SMIC de chaque mois (`smic_du_mois`) : la base « est égale, par
      // mois, à la valeur horaire du salaire minimum de croissance en
      // vigueur » (R. 382-89, R. 382-90). Une année incomplète en prend la
      // moyenne des douze mois, au prorata : la ligne ne dit pas ses mois.
      return annuelle.assiette_repere_smic
        * moteur.macro.smicHoraireDuForfait(ligne.annee, annuelle.smic_du_mois)
        * ligne.fraction_annee;
    }
  }
  if (ligne.micro) {
    // LE REVENU COTISÉ DU MICRO-ENTREPRENEUR : « celui correspondant […] aux
    // cotisations versées » (R. 351-29, I, B ; D. 634-3, R. 634-1), celui qui
    // valide ses trimestres, et non le revenu abattu. Voir le Python.
    return revenuCotise(moteur.macro, ligne.revenu, ligne.micro, ligne.annee,
      ligne.fraction_annee);
  }
  // L'INDÉPENDANT D'OUTRE-MER, de 1976 à 1981 : son régime de base liquide le
  // revenu abattu de sa cotisation (décret n° 75-1098, articles 3 et 10), sa
  // complémentaire le revenu déclaré. Voir `abattementOutreMer`.
  const assiette = _assietteDeReference(moteur, periode, ligne);
  return ligne.outre_mer && ligne.cotise
    ? assiette * (1 - abattementOutreMer(
      moteur.macro.paquet, ligne.affiliation, ligne.annee, periode.regime))
    : assiette;
}

/**
 * Le revenu qu'une année de 2016 à 2025 du chef d'exploitation porte au revenu
 * annuel moyen du 1° de L. 732-24 : le sien, sauf quand son AVI a été portée à
 * sa valeur minimale, sous 800 SMIC ; il est alors le rapport de ses
 * cotisations de base aux taux de l'année (L. 732-24, I, 1°, second alinéa).
 * Voir le Python.
 */
export function revenuDesCotisationsMinimales(annee, revenu, smic, fraction = 1.0) {
  if (annee < ANNEE_DES_REVENUS_AGRICOLES || annee > 2025) {
    return revenu;
  }
  if (revenu >= COTISATIONS_DE_BASE_DU_CHEF[0][0] * smic * fraction) {
    return revenu;
  }
  let cotisations = 0;
  let taux = 0;
  for (const cotisation of COTISATIONS_DE_BASE_DU_CHEF) {
    const t = cotisation[annee === ANNEE_DES_REVENUS_AGRICOLES ? 1 : 2];
    cotisations += t * Math.max(revenu, cotisation[0] * smic * fraction);
    taux += t;
  }
  return cotisations / taux;
}

/**
 * Le plafond au-delà duquel le salaire de référence ne compte qu'en partie,
 * pour une pension qui prend effet au premier jour de `mois` ; `null` pour un
 * régime qui n'en a pas, ou quand le traitement de l'indice 100 n'est pas lu à
 * cette date.
 *
 * C'est le régime des marins : « Lorsque le salaire ainsi défini excède huit
 * fois le montant du traitement brut correspondant à l'indice 100 dans la
 * fonction publique, la portion dépassant cette limite n'est comptée que pour
 * moitié » (R. 11, 3° de leur code, depuis 1968 ; L. 5552-19 du code des
 * transports depuis 2010). Le traitement de l'indice 100 est celui de l'indice
 * majoré que l'article 7 du décret n° 85-1148 lui fait correspondre — 208
 * depuis le 1er janvier 2024 —, et non celui de l'indice majoré 100. Avant le
 * 5 novembre 1985, que la série ne lit pas, rien n'est abattu. Voir le Python.
 */
export function plafondDuSalaireDeReference(moteur, periode, annee, mois) {
  const traitements = periode.plafond_en_traitements_de_l_indice_100 ?? null;
  if (traitements === null) {
    return null;
  }
  const traitement = moteur.minimumGaranti.traitementDeLIndice100(annee, mois);
  return traitement === null ? null : traitements * traitement[0];
}

/** Le salaire, entier jusqu'au plafond, et pour `part` au-delà. */
export function abattreAuDelaDuPlafond(salaire, plafond, part) {
  return salaire <= plafond ? salaire : plafond + part * (salaire - plafond);
}

/**
 * Salaire de référence, en euros de l'année de liquidation. Il porte sur les
 * seules années passées dans ce régime — ou dans l'un des `membres` de sa
 * chaîne de succession, quand `code` liquide pour un régime qu'il a
 * absorbé : les années CANCAVA d'un artisan sont des années du RSI, puis du
 * régime général, et n'entrent qu'une fois dans un seul salaire annuel
 * moyen. Voir `groupesDeSuccession`.
 */
/**
 * Le coefficient de la revalorisation exceptionnelle des salaires de Mayotte
 * (loi n° 2023-270, article 19, III ; décret n° 2023-966, article 2, III :
 * 10 %) : 1,1 pour une année d'avant 2023, 1 + 0,1 × 8/12 pour 2023, dont le
 * modèle n'a que le salaire de l'année entière, et 1 ensuite ou pour une
 * pension prenant effet avant le 1er septembre 2023. Voir le Python.
 */
export function revalorisationExceptionnelleDeMayotte(mahorais, annee, anneeEffet, moisEffet) {
  if (!mahorais || anneeEffet * 12 + moisEffet < 2023 * 12 + 9 || annee > 2023) {
    return 1.0;
  }
  return annee < 2023 ? 1.1 : 1 + 0.1 * 8 / 12;
}

/**
 * Le coefficient du salaire d'une année des assurances sociales au salaire
 * annuel moyen d'une pension prenant effet au premier jour de ce mois : celui
 * que la version de `sam_annees_d_avant_1947` donne à son année (circulaire
 * n° 151 du 5 août 1946), porté par les colonnes de la Cnav
 * (`coefficientDesAssurancesSociales`) ; `null` sans lui.
 */
function coefficientDesCotisations(moteur, annee, anneeEffet, moisEffet) {
  const regle = moteur.fichesDatees.regle("sam_annees_d_avant_1947",
    `${String(anneeEffet).padStart(4, "0")}-${String(moisEffet).padStart(2, "0")}-01`);
  const tranche = (regle?.coefficients_des_cotisations ?? [])
    .find(([premiere, derniere]) => premiere <= annee && annee <= derniere);
  return tranche === undefined ? null
    : moteur.macro.coefficientDesAssurancesSociales(annee, anneeEffet, moisEffet, tranche[2]);
}

/** Les régimes éteints dont un autre reprend la durée, et leurs repreneurs. */
const _eteintsAReprendre = new WeakMap();
function eteintsAReprendre(catalogue) {
  if (!_eteintsAReprendre.has(catalogue)) {
    _eteintsAReprendre.set(catalogue, [...catalogue]
      .filter((regime) => (regime.duree_reprise_par ?? []).length > 0)
      .map((regime) => [regime.code, regime.duree_reprise_par]));
  }
  return _eteintsAReprendre.get(catalogue);
}

/**
 * LA PENSION DE COORDINATION, liquidée avec celle du régime général : la part que paie chaque
 * régime spécial qui n'a pas pensionné son agent (code de la sécurité sociale, D. 173-1 à
 * D. 173-3 ; circulaire Cnav n° 2007/3), au taux du régime général.
 *
 * Sa durée, ce sont les trimestres du régime spécial, réduits pour que le total ne passe pas la
 * durée maximum, `maximum` : ceux du régime général d'abord, dont la pension ne perd rien
 * (R. 173-4), et ce qui reste partagé entre les régimes spéciaux au prorata des leurs. Son salaire
 * annuel moyen est celui que le régime général retient pour sa propre pension, ou celui des années
 * du régime spécial quand l'assuré y gagne (lettre ministérielle du 16 juin 1987) ou qu'il n'a pas
 * d'autre salaire ; avant le 1er juillet 1974, celui de tous ses salaires (`salaire_moyen`).
 *
 * Rend les `parts` — `regime`, `null` à celle du régime général, `trimestres`, `bruts` avant la
 * réduction, `cotises`, `salaire` — et le `salaire` qui, sur leur durée, rend leur somme ; `null`
 * sans année coordonnée. `salaireDe(lignes)` : le salaire annuel moyen de ces lignes.
 */
export function pensionDeCoordination(moteur, carriere, durees, membres, maximum, salaireDe) {
  if (!membres.includes("regime_general")
      || !carriere.lignes.some((ligne) => ligne.coordonne_par)) {
    return null;
  }
  const mode = coordonner.coordinationDesRegimesSpeciaux(moteur, carriere).salaire_moyen;
  const total = (nombres) => [...nombres].reduce((somme, nombre) => somme + nombre, 0);
  const lignesDe = (code) => carriere.lignes.filter((ligne) => ligne.coordonne_par === code);
  const coordonnes = durees.trimestresCoordonnes("assurance", membres);
  const cotises = durees.trimestresCoordonnes("cotises", membres);
  const siens = durees.cumulPlafonne("assurance", membres) - total(coordonnes.values());
  const sien = salaireDe(mode === "commun" ? carriere.lignes : lignesDe(""));
  const retenues = dureesDesParts(siens, maximum, [...coordonnes].map(
    ([regime, bruts]) => [bruts, cotises.get(regime) ?? 0]));
  const speciales = [...coordonnes].map(([regime, bruts], rang) => ({
    regime, trimestres: retenues[rang][0], bruts, cotises: retenues[rang][1],
    cotisesBruts: cotises.get(regime) ?? 0,
    salaire: mode === "le_plus_avantageux" || sien <= 0
      ? Math.max(sien, salaireDe(lignesDe(regime))) : sien,
  }));
  // Sans salaire au régime général, les trimestres de ses enfants vont à la part du régime
  // spécial (point 32 de la circulaire) : au même salaire.
  const moyen = (parts) => total(parts.map((part) => part.trimestres * part.salaire))
    / Math.max(1, total(parts.map((part) => part.trimestres)));
  const parts = [{
    regime: null, trimestres: Math.min(siens, maximum), bruts: siens,
    cotises: durees.cumulPlafonne("cotises", membres) - total(cotises.values()),
    salaire: sien > 0 ? sien : moyen(speciales),
  }, ...speciales];
  return { parts, salaire: moyen(parts) };
}

/**
 * Les parts d'une pension que le minimum contributif relève chacune au sien (circulaire Cnav
 * n° 2007/3, point 4) : celle du régime général, sur sa durée et celle de tous les régimes, et
 * celle de chaque régime spécial, sur ses trimestres réduits et le total qu'ils font. `part` : ce
 * que chacune fait de la pension.
 */
function partsDuMinimum(parts, eligible) {
  const total = (champ) => parts.reduce((somme, part) => somme + champ(part), 0);
  const pension = total((part) => part.trimestres * part.salaire);
  const speciales = parts.filter((part) => part.regime !== null);
  const perdus = (retenu, brut) => speciales.reduce(
    (somme, part) => somme + part[brut] - part[retenu], 0);
  return pension <= 0 ? undefined : parts.map((part) => ({
    part: part.trimestres * part.salaire / pension,
    prorataAssurance: eligible.prorataAssurance * part.trimestres
      / total(({ trimestres }) => trimestres),
    prorataCotise: Math.min(part.cotises, eligible.proratisation) / eligible.proratisation,
    dureeRegime: part.regime === null ? part.bruts : part.trimestres,
    cotiseeRegime: part.cotises,
    ...(part.regime === null ? {} : {
      dureeTousRegimes: eligible.dureeTousRegimes - perdus("trimestres", "bruts"),
      cotiseeTousRegimes: eligible.cotiseeTousRegimes - perdus("cotises", "cotisesBruts"),
      avpfDuRegime: 0,
    }),
  }));
}

/** Ce que le détail de la pension dit des parts que des régimes spéciaux paient. */
function detailDeLaCoordination(moteur, carriere, [siens, ...speciales]) {
  const { regimes, texte } = coordonner.coordinationDesRegimesSpeciaux(moteur, carriere);
  const payees = speciales.filter((part) => part.trimestres > 0);
  if (payees.length === 0) {
    return "";
  }
  const meilleure = payees.some((part) => part.salaire > siens.salaire + 0.005);
  return `, dont ${payees.map(({ regime, trimestres, salaire }, rang) => (
    `${trimestres} ${rang === 0 ? "trimestres en pension de coordination payée " : ""}`
      + `par ${regimes[regime].payeur}`
      + (meilleure ? ` au salaire annuel moyen de ${formatFixe(salaire, 2, true)} €` : "")
  )).join(", ")}${meilleure && siens.trimestres > 0
    ? `, le reste à celui du régime général, ${formatFixe(siens.salaire, 2, true)} €` : ""}`
    + ` (${texte})`;
}

/**
 * Les salaires que la période liquide sont-ils PORTÉS AU COMPTE, et revalorisés par les
 * coefficients des arrêtés jusqu'au mois de la date d'effet ? Un régime qui liquide sur le
 * dernier traitement ne porte rien à un compte : lui appliquer ceux du régime général serait
 * une erreur de catégorie.
 */
function salairesPortesAuCompte(periode) {
  return periode.salaire_reference !== "derniers_6_mois"
    && periode.salaire_reference !== "dernier_salaire";
}

/**
 * Le jour après lequel les revalorisations s'ajoutent au montant de cette pension, qui commence
 * le mois `effet` (DateMois), et si celle de ce jour s'y ajoute aussi : `[jour, compris]`. Le
 * même coefficient porte les pensions « liquidées avec entrée en jouissance antérieure » et les
 * salaires de celles qui commencent (loi n° 2008-1330, article 6) : ce que le montant du départ
 * contient déjà ne s'y ajoute plus.
 *
 * - Des salaires portés au compte s'arrêtent à la colonne que la caisse leur oppose : une hausse
 *   que les colonnes publiées n'ont pas, comme celle d'avril 1958, s'ajoute donc ensuite.
 * - Des salaires que le modèle ne revalorise pas jusqu'au départ reçoivent la hausse du jour
 *   même : ceux des clercs partis avant février 1977 (décret n° 51-721, article 22 : « le salaire
 *   annuel moyen réellement perçu »), et ceux de la chambre de commerce de Paris, laissés aux
 *   euros de 2005 depuis 2006 (`cci_paris_transfert_2006`).
 * - Une valeur que la caisse date du mois contient celle du jour : le trimestre des mines, et la
 *   fraction d'autres pensions du régime additionnel des maîtres (R. 914-140 du code de
 *   l'éducation). Lue à l'année, elle vaut au 1er janvier.
 * - Un dernier traitement ne reçoit rien d'avant le départ ; au régime spécial, sa fiche dit si la hausse du jour
 *   même s'y ajoute (`dernier_salaire.js`).
 */
export function departDesRevalorisations(moteur, pension, effet) {
  const code = pension.regime;
  const jour = dateIso(effet.annee, effet.mois, 1);
  if (code === retrep.REGIME_ADDITIONNEL || code === REGIME_DE_MAYOTTE) {
    return [jour, false];
  }
  const regime = moteur.catalogue.obtenir(code);
  const special = regime.famille === "special";
  const periode = periodeDeLiquidation(regime, effet);
  if (periode?.bareme_trimestre
      && moteur.baremesTrimestre.valeurs(periode.bareme_trimestre, effet) !== null) {
    return [jour, false];
  }
  if (periode === null || pension.type_calcul !== "annuites"
      || periode.salaire_reference === "sans_objet") {
    return special ? [jour, true] : [dateIso(effet.annee, 1, 1), false];
  }
  if (!salairesPortesAuCompte(periode)) {
    return special ? dernierSalaire.departDeLaPension(moteur, periode, effet) : [jour, false];
  }
  if (periode.salaires_reellement_percus
      || coordonner.fermeAuDroitCommun(moteur, code, effet.annee)) {
    return [jour, true];
  }
  const colonne = moteur.macro.colonneDeRevalorisationEnVigueur(effet.annee, effet.mois);
  return [colonne === null ? jour : dateIso(colonne.annee, colonne.mois, 1), false];
}

export function salaireDeReference(moteur, code, carriere, periode, anneeLiquidation, plafonner,
  generation = null, avpf = true, membres = null, enfantsMajores = 0,
  depuis = null, anneesRetenues = null, plancher = false, affilieAvant2016 = false,
  auCompteDeLaMaternite = null, eteintsRepris = null, anneeDesLignes = null) {
  // Les lignes s'arrêtent à l'année de la liquidation, ou à celle que l'appel
  // nomme : la liquidation à nouveau de 2003 revalorise jusqu'en 2003 les
  // salaires de la liquidation d'avant (`liquideeANouveau`).
  const borneDesLignes = anneeDesLignes ?? anneeLiquidation;
  const codesAdmis = new Set(membres && membres.length > 0 ? membres : [code]);
  const sansVol = REGIMES_DES_NAVIGANTS.includes(code) ? anneesSansVol(moteur, carriere) : null;
  // Les mois de l'année du départ comptent-ils, au prorata de leur salaire ?
  const meilleursMois = meilleursMoisDesDerniers(periode.salaire_reference);
  const auMois = sansVol !== null || meilleursMois !== null;
  // LES ANNÉES DES ASSURANCES SOCIALES, de 1930 à 1944 : leur salaire entre
  // au salaire annuel moyen du régime qui reprend leur durée (`regimesRepris`),
  // revalorisé par les coefficients de la caisse sur leurs cotisations
  // (`coefficientDesAssurancesSociales`). La liquidation dit quels régimes
  // éteints ce régime reprend ; un autre appel, ceux que leur fiche lui donne.
  const repris = eteintsRepris ?? eteintsAReprendre(moteur.catalogue)
    .filter(([eteint, repreneurs]) => !codesAdmis.has(eteint)
      && repreneurs.some((repreneur) => codesAdmis.has(repreneur)))
    .map(([eteint]) => eteint);
  for (const eteint of repris) {
    codesAdmis.add(eteint);
  }
  const anneesDesAssurancesSociales = new Set();
  // Ce que la CNAF verse au régime général pour le parent au foyer (L. 381-1) entre à la moyenne
  // de toute caisse qui liquide avec lui, celle des indépendants comprise (L. 173-1-2, I, 3°).
  const avpfOuvert = avpf && (periode.avantages_non_contributifs.includes("avpf")
    || (membres ?? []).some((membre) => porteLesParentsAuFoyer(
      moteur, membre, carriere.dateLiquidation)));
  // Les coefficients des arrêtés ne valent que pour un salaire PORTÉ AU
  // COMPTE (`salairesPortesAuCompte`). Le traitement d'un FONCTIONNAIRE suit
  // le point d'indice (`auDernierPoint`) — l'agent garde son indice — ; celui d'un
  // régime spécial, les pensions (`dernier_salaire.js`) ; les banques restent sur les prix.
  const porteAuCompte = salairesPortesAuCompte(periode);
  const suitLePoint = !porteAuCompte
    && moteur.catalogue.contient(code)
    && (moteur.catalogue.obtenir(code).famille === "fonction_publique"
      || REGIMES_RENVOYANT_AU_CODE.has(code));
  // Le MOIS de la liquidation désigne la circulaire applicable : les arrêtés
  // ne prennent pas tous effet au 1er janvier, et deux d'entre eux portent
  // l'année 2022. Le mois ne vaut que si l'année passée est bien celle de la
  // liquidation — certains appels la bornent à la fiche du régime.
  const moisLiquidation = (carriere.age_liquidation !== null
    && carriere.age_liquidation !== undefined
    && anneeLiquidation === carriere.anneeLiquidation)
    ? carriere.moisLiquidation
    : 1;
  // Le régime des salariés de Mayotte a ses propres arrêtés de 2004 à 2012
  // (ordonnance n° 2002-411, article 13).
  const auCompte = code === REGIME_DE_MAYOTTE
    ? (depart, arrivee) => moteur.macro.coefficientRevalorisationDeMayotte(
      depart, arrivee, moisLiquidation)
    : (depart, arrivee) => moteur.macro.coefficientRevalorisationPorteeAuCompte(
      depart, arrivee, moisLiquidation);
  // LE POINT QUE LE RÉGIME A EN PROPRE se lit au jour de la pension, d'où il la mène ensuite : le
  // traitement d'une année, touché au point moyen de ses mois, porte déjà une part de ses
  // hausses. `null` aux autres régimes.
  const auPointLocal = (annee) => {
    const local = pointLocal(moteur, code, dateIso(anneeLiquidation, moisLiquidation, 1));
    return local === null ? null : local[0] / pointLocalMoyen(moteur, code, annee);
  };
  // CELUI DE L'ÉTAT se lit au dernier jour de service : ce qui porte le traitement de l'année
  // `annee`, celui des emplois `lignes`, à la pension qu'il liquide
  // (`coefficientDuDernierTraitement`). Un parcours paie l'année au salaire moyen de ses douze
  // mois, un relevé dit ce que l'agent a touché les mois qu'il y a travaillés. La ligne que rien
  // ne place dans son année court jusqu'au départ, ou au mois de la mort (`moisDuDeces`). `null`
  // aux régimes qui ne suivent pas ce point, et avant 1960.
  const auDernierPoint = (annee, lignes) => {
    if (!suitLePoint) {
      return null;
    }
    const local = auPointLocal(annee);
    if (local !== null) {
      return local;
    }
    const mois = carriere.auReleve ? Math.round(partCouverte(lignes) * MOIS_PAR_AN) : MOIS_PAR_AN;
    const mort = carriere.moisDuDeces;
    const paiement = mort ?? new DateMois(anneeLiquidation, moisLiquidation);
    const depart = mort?.plusMois(1) ?? paiement;
    const fin = DateMois.depuisRang(Math.max(...lignes.map(finDeLaLigne)) + 1);
    const auCode = REGIMES_CODE_DES_PENSIONS.has(code) || REGIMES_RENVOYANT_AU_CODE.has(code);
    return coefficientDuDernierTraitement(moteur, annee, mois,
      auCode && fin.rang < depart.rang ? fin : depart, paiement, auCode);
  };
  const revaloriser = porteAuCompte
    ? (depart, arrivee) => (anneesDesAssurancesSociales.has(depart)
      ? coefficientDesCotisations(moteur, depart, arrivee, moisLiquidation)
      : null) ?? auCompte(depart, arrivee)
    : (depart, arrivee) => moteur.macro.coefficientRevalorisationSalaires(depart, arrivee);
  // LA RÈGLE DE LA DATE D'EFFET : les dix dernières années jusqu'en 1972, la
  // moyenne par trimestre jusqu'en juin 1995, les années sans trimestre
  // écartées depuis 2004. Voir le Python.
  const lue = periode.regles_du_salaire_annuel_moyen
    ? moteur.fichesDatees.regle(
      periode.regles_du_salaire_annuel_moyen,
      `${String(anneeLiquidation).padStart(4, "0")}-${String(moisLiquidation).padStart(2, "0")}-01`)
    : null;
  // Le complément d'après soixante ans d'un régime que la version met à part
  // (`apres_soixante_ans_a_defaut_par_regime`) : les salariés agricoles, que
  // leur texte laisse choisir entre les deux périodes sans rien compléter.
  const aPart = (lue?.apres_soixante_ans_a_defaut_par_regime ?? {})[code];
  const regle = aPart === undefined ? lue : { ...lue, apres_soixante_ans_a_defaut: aPart };
  // LE REVENU D'UNE ANNÉE, TOUTES ACTIVITÉS DU RÉGIME RÉUNIES : deux
  // activités qui versent au même régime, ou à deux régimes alignés que la
  // liquidation unique réunit, forment un seul revenu annuel, écrêté UNE fois
  // au plafond (R. 173-4-4-1, 1°). Une année d'une seule activité n'a qu'un
  // terme, et rien ne bouge. Chaque année porte aussi son revenu À TEMPS
  // PLEIN, chaque ligne rendue à sa quotité : ce que liquide, plus bas, le
  // régime à dernier traitement dont l'année du départ n'a pas de ligne.
  const parAnnee = new Map();
  // Les trimestres de chaque année au régime, cotisés (AVPF comprise) puis
  // assimilés : le dénominateur d'avant juillet 1995. Voir le Python.
  const trimestres = new Map();
  // LES INDEMNITÉS JOURNALIÈRES DE MATERNITÉ : le forfait que la version de
  // la date d'effet porte à l'année de chaque naissance d'un congé d'avant
  // 2012 (fiche `sam_indemnites_de_maternite`), et les années où la mère a
  // cotisé comme salariée, que sa condition d'affiliation lit.
  const maternite = regleDeLaMaternite(moteur, code, carriere, anneeLiquidation,
    moisLiquidation);
  const anneesCotisees = new Set();
  for (const ligne of carriere.lignes) {
    if (maternite !== null && ligne.cotise && ligne.annee < borneDesLignes
        && coordonner.regimesDe(moteur, ligne, ligne.annee,
          moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
          ligne.revenu, moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
        ).some((c) => maternite.regimes.includes(c))) {
      anneesCotisees.add(ligne.annee);
    }
  }
  for (const ligne of carriere.lignes) {
    // L'année de la liquidation n'entre pas dans la moyenne, sauf celle où
    // l'exploitant agricole cesse : il y cotise pour l'année entière
    // (L. 731-10-1 du code rural), et ses droits sont arrêtés au dernier jour
    // de l'année civile de l'entrée en jouissance (R. 732-60, 1°). Elle y
    // entre, comme toute année où il cesse, pour douze mois, dans le statut du
    // 1er janvier (`partCotiseeLigne`) : son revenu, son plancher, son plafond.
    // Celle des navigants y entre aussi : leur moyenne compte « chacune des
    // annuités ou fractions d'annuités validées à titre onéreux » (R. 6527-36 du
    // code des transports), les mois du départ comme ceux de l'embauche, et ceux
    // des années sans vol qu'un tiers cotise (`anneesSansVol`).
    // Et celle des meilleurs mois d'une fenêtre : « les derniers mois d'activité »
    // de Polynésie finissent au départ.
    const entiere = carriere.anneeEntiereAgricole(ligne);
    if (ligne.annee >= borneDesLignes && !entiere && !auMois) {
      continue;
    }
    // Le statut qu'il prend après le 1er janvier ne cotise rien de l'année
    // (`statutPrisApresLe1erJanvier`) : son revenu n'y entre pas.
    if (carriere.statutPrisApresLe1erJanvier(ligne)) {
      continue;
    }
    // L'exploitant qui prend un autre métier cotise de même, dans son statut du 1er janvier,
    // jusqu'à ce qu'il quitte la terre (`moisAvantLaCessationAgricole`).
    const autresMois = entiere || carriere.moisAvantLaCessationAgricole(ligne) !== null;
    const cotisee = ligne.cotise || sansVol === null ? null : sansVol.get(ligne) ?? null;
    const fractionLigne = autresMois ? carriere.partCotiseeLigne(ligne)
      : cotisee !== null ? cotisee.onereux / MOIS_PAR_AN
        : auMois ? carriere.partRetenueLigne(ligne) : ligne.fraction_annee;
    if (fractionLigne <= 0 && auMois) {
      continue;
    }
    if (depuis !== null && ligne.annee < depuis) {
      continue;
    }
    const regimesDeLaLigne = coordonner.regimesDe(moteur,
      ligne, ligne.annee, moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
      ligne.cotise ? ligne.revenu : ligne.revenu_reference,
      moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
    );
    if (!regimesDeLaLigne.some((c) => codesAdmis.has(c))) {
      continue;
    }
    if (regimesDeLaLigne.some((c) => repris.includes(c))) {
      anneesDesAssurancesSociales.add(ligne.annee);
    }
    const avpfDeLaLigne = !ligne.cotise && avpfOuvert && ligne.revenu_avpf > 0;
    if (regle !== null) {
      const compte = trimestres.get(ligne.annee) ?? [0, 0];
      compte[ligne.cotise || avpfDeLaLigne ? 0 : 1] += ligne.trimestres_valides;
      trimestres.set(ligne.annee, compte);
    }
    let revenu;
    if (!ligne.cotise) {
      // Assurance vieillesse des parents au foyer : la CNAF cotise sur une
      // assiette forfaitaire, et ce salaire est PORTÉ AU COMPTE. C'est ce qui
      // la distingue d'une période assimilée, laquelle valide des trimestres
      // sans jamais ajouter de salaire.
      if (cotisee !== null) {
        revenu = cotisee.salaire;
      } else if (avpfDeLaLigne) {
        revenu = ligne.revenu_avpf;
      } else {
        continue;
      }
    } else {
      revenu = Math.max(assietteDeReference(moteur, periode, ligne),
        acquerir.assietteMinimale(moteur, [...codesAdmis], ligne));
      if ((autresMois || auMois) && ligne.fraction_annee > 0) {
        // Le revenu de ses mois, porté à la part qu'elle cotise, comme à `acquerir`.
        revenu *= fractionLigne / ligne.fraction_annee;
      }
      if (affilieAvant2016 && ligne.affiliation === "exploitant_agricole"
          && carriere.qualiteAgricole(ligne.annee) === "chef") {
        // L'AVI au minimum, de 2016 à 2025 : le revenu de ses cotisations
        // (L. 732-24, I, 1°, second alinéa).
        revenu = revenuDesCotisationsMinimales(ligne.annee, revenu,
          moteur.macro.smic_horaire.valeur(ligne.annee), fractionLigne);
      }
      if (plancher && periode.assiette_repere_smic !== null
          && periode.assiette_repere_smic !== undefined) {
        revenu = Math.max(revenu, periode.assiette_repere_smic
          * moteur.macro.smic_horaire.valeur(ligne.annee) * fractionLigne);
      }
      // Le collaborateur et l'aide familial n'ont pour revenu que l'assiette
      // forfaitaire de leurs cotisations (`acquerir.assietteDuCollaborateur`).
      const forfait = codesAdmis.has(coordonner.REGIME_DES_NON_SALARIES_AGRICOLES)
        ? acquerir.assietteDuCollaborateur(
          coordonner.REGIME_DES_NON_SALARIES_AGRICOLES, ligne)
        : null;
      if (forfait !== null) {
        revenu = forfait * moteur.macro.smic_horaire.valeur(ligne.annee) * fractionLigne;
      }
    }
    if (sansVol !== null) {
      revenu = salairePlafonne(moteur, ligne.annee, revenu, fractionLigne);
    }
    const [somme, , parts] = parAnnee.get(ligne.annee) ?? [0.0, 0.0, new Map()];
    parts.set(ligne, [entiere ? 1.0 : fractionLigne, revenu / ligne.quotite]);
    parAnnee.set(ligne.annee, [somme + revenu,
      Math.min(1.0, partCouverte([...parts.keys()], (sienne) => parts.get(sienne)[0])), parts]);
  }

  // Le plafond de Mayotte : celui de sa caisse (décret n° 2003-589, art. 7).
  // Voir le Python.
  const mahorais = code === REGIME_DE_MAYOTTE;
  // Le plafond de la tranche A de Polynésie : celui du territoire, au-dessus
  // duquel le salaire relève de la tranche B (fiche
  // cps_polynesie_pension_des_salaries).
  const polynesien = code === REGIME_DE_POLYNESIE;
  const borner = (revenuBrut, annee, fraction) => {
    let revenu = revenuBrut;
    if (plafonner) {
      // Le plafond se proratise sur les mois travaillés : l'année d'entrée
      // dans la vie active n'est pas pleine.
      revenu = Math.min(
        revenu, moteur.macro.plafondDeCotisations(annee, mahorais, polynesien) * fraction,
      );
    }
    const ecretement = periode.ecretement_salaire_reference ?? null;
    if (ecretement !== null) {
      // L'écrêtement de la CRPCEN (décret n° 90-1215, article 89) : voir
      // liquider.py.
      // Sans borne haute (`null`) de 1954 à 1970 (décret n° 54-1140).
      const [seuil, part, haut] = ecretement;
      const plafond = moteur.macro.plafond_securite_sociale.valeur(annee) * fraction;
      const borne = haut === null ? Infinity : haut * plafond;
      revenu = Math.min(revenu, seuil * plafond)
        + part * Math.max(0.0, Math.min(revenu, borne) - seuil * plafond);
    }
    return revenu;
  };

  // LA REVALORISATION EXCEPTIONNELLE DE MAYOTTE : 10 % sur les salaires
  // portés au compte avant le 1er septembre 2023, pour une pension prenant
  // effet depuis, avant l'écrêtement au plafond de la caisse. Voir le Python.
  const exceptionnelle = (annee) => revalorisationExceptionnelleDeMayotte(
    mahorais, annee, anneeLiquidation, moisLiquidation);
  // Le forfait de chaque année, pour la mère qui a cotisé cette année-là ou
  // la précédente (R. 351-29, IV). Il ne valide aucun trimestre : une année
  // sans salaire au compte ne le reçoit pas.
  const indemnites = new Map();
  if (maternite !== null) {
    for (const [annee, montant] of forfaitsDeMaternite(maternite.forfait,
      carriere.naissancesDesEnfants.map(([, naissance]) => naissance).sort())) {
      if (parAnnee.has(annee) && (anneesCotisees.has(annee) || anneesCotisees.has(annee - 1))) {
        indemnites.set(annee, (indemnites.get(annee) ?? 0) + montant);
      }
    }
  }
  const revenus = [];
  const anneesDesRevenus = [];
  const nominaux = [];
  for (const annee of [...parAnnee.keys()].sort((a, b) => a - b)) {
    const [revenu, fraction] = parAnnee.get(annee);
    let retenu = borner(revenu * exceptionnelle(annee), annee, fraction);
    if (indemnites.has(annee)) {
      const salaire = retenu;
      retenu = retenirAvecLesIndemnites(maternite.forfait, annee, salaire,
        indemnites.get(annee), plafonner
          ? moteur.macro.plafondDeCotisations(annee, mahorais, polynesien) : Infinity);
      if (auCompteDeLaMaternite !== null) {
        auCompteDeLaMaternite.push([annee, indemnites.get(annee), retenu]);
      }
    }
    revenus.push(retenu * revaloriser(annee, anneeLiquidation));
    anneesDesRevenus.push(annee);
    nominaux.push(retenu);
  }

  const reference = periode.salaire_reference;
  const auDernierTraitement = reference === "derniers_6_mois" || reference === "dernier_salaire";
  if (revenus.length === 0 && !auDernierTraitement) {
    return 0.0;
  }

  if (regle !== null
      && (reference === "25_meilleures_annees" || reference === "10_meilleures_annees")) {
    // Une année « valide » si son salaire, toutes activités du régime
    // réunies, atteint le seuil d'un trimestre — celui de son département
    // d'outre-mer, s'il y a lieu — ou si le relevé lui en reconnaît un. Voir
    // le Python.
    const validantes = new Set();
    for (const [annee, [somme, fraction]] of parAnnee) {
      if (trimestres.get(annee)[0] >= 1
          || moteur.macro.trimestresValides(somme, annee, carriere.outreMer(annee),
            fraction) >= 1) {
        validantes.add(annee);
      }
    }
    // Le salaire d'une année non assujettie aux assurances sociales n'est pas
    // au compte : il n'entre pas dans la moyenne. Voir le Python.
    const auCompte = anneesDesRevenus.map((annee, rang) => [annee, revenus[rang]])
      .filter(([annee]) => {
        const [somme, fraction] = parAnnee.get(annee);
        return moteur.macro.salaireAuCompte(somme, annee, fraction);
      });
    return moyenneSelonLaRegle(
      regle, auCompte,
      trimestres, validantes,
      anneesRetenues !== null ? anneesRetenues : nombreDAnneesRetenues(
        moteur, periode, carriere, generation, enfantsMajores),
      carriere.annee_naissance + AGE_DES_DIX_DERNIERES_ANNEES,
      regle.apres_soixante_ans_a_defaut
        ? trimestresAvantSoixanteAns(moteur, carriere, codesAdmis) : null,
    );
  }
  // LES SALAIRES RÉELLEMENT PERÇUS des clercs de notaires de 1939 à 1977
  // (décret n° 51-721, article 22, § 4) : sans revalorisation.
  const retenusAuCompte = periode.salaires_reellement_percus ? nominaux : revenus;
  if (reference === SALAIRE_DES_MEILLEURES_CONSECUTIVES && anneesRetenues === null) {
    return moyenneDesMeilleuresConsecutives(retenusAuCompte,
      anneesDesRevenus.map((annee) => parAnnee.get(annee)[1]), 10);
  }
  if (reference === "carriere_entiere" && anneesRetenues === null) {
    // « La somme des salaires indexés » se divise « par le nombre d'annuités validées » (navigants,
    // code des transports, R. 6527-36) : une année y pèse les mois qu'elle a cotisés.
    const parts = anneesDesRevenus.map((an) => parAnnee.get(an)[1]);
    if (sansVol !== null) {
      return salaireMoyenDeLaTranche(moteur, code, carriere,
        retenusAuCompte.map((salaire, rang) => [salaire, parts[rang]]), sansVol);
    }
    const annuites = parts.reduce((total, part) => total + part, 0.0);
    return retenusAuCompte.reduce((total, valeur) => total + valeur, 0.0)
      / (annuites > 0 ? annuites : retenusAuCompte.length);
  }
  if (meilleursMois !== null && anneesRetenues === null) {
    const fractions = anneesDesRevenus.map((annee) => parAnnee.get(annee)[1]);
    return Math.min(moyenneDesMeilleursMois(meilleursMois, nominaux, fractions),
      plafondDUneCarriereCourte(moteur, periode, carriere, fractions));
  }
  const dernieres = dernieresAnnees(reference);
  if (dernieres !== null && anneesRetenues === null) {
    return moyenneDesDernieresAnnees(moteur, code, dernieres, anneesDesRevenus, nominaux,
      revenus, anneesDesRevenus.map((annee) => parAnnee.get(annee)[1]),
      anneeLiquidation, moisLiquidation);
  }
  let retenus;
  if (anneesRetenues !== null) {
    retenus = [...revenus].sort((a, b) => b - a).slice(0, anneesRetenues);
  } else if (reference === "25_meilleures_annees" || reference === "10_meilleures_annees") {
    retenus = [...revenus].sort((a, b) => b - a).slice(0, nombreDAnneesRetenues(
      moteur, periode, carriere, generation, enfantsMajores));
  } else if (meilleuresAnneesDuReglement(reference) !== null) {
    // L'INDICE DES 1,5 À 5 MEILLEURES ANNÉES du personnel de la CCI de Paris
    // (règlement de 1997, titre A, art. 5, A) : la fraction d'année pèse la
    // meilleure des années qui suivent.
    const nombre = meilleuresAnneesDuReglement(reference);
    const tries = [...revenus].sort((a, b) => b - a);
    const entieres = Math.min(Math.floor(nombre), tries.length);
    let somme = tries.slice(0, entieres).reduce((total, valeur) => total + valeur, 0.0);
    let poids = entieres;
    if (nombre > Math.floor(nombre) && tries.length > entieres) {
      somme += (nombre - Math.floor(nombre)) * tries[entieres];
      poids += nombre - Math.floor(nombre);
    }
    return somme / poids;
  } else if (auDernierTraitement) {
    // À temps plein, le traitement d'une année d'avant celle du départ ; `undefined` sans ligne de ce régime.
    const aTempsPlein = (annee) => {
      const parts = parAnnee.get(annee)?.[2];
      if (parts === undefined) {
        return undefined;
      }
      const lignes = enFinDAnnee([...parts.keys()]);
      const fraction = partCouverte(lignes, (ligne) => parts.get(ligne)[0]);
      const plein = lignes.reduce((total, ligne) => total + parts.get(ligne)[1], 0.0);
      return borner(fraction > 0 ? plein / fraction : plein, annee, 1.0);
    };
    // LE DERNIER SALAIRE D'UN RÉGIME SPÉCIAL, celui de ces `lignes`, mené jusqu'à la pension quand elle attend
    // (`dernier_salaire.js`) ; `null` au fonctionnaire, dont le traitement suit le point d'indice.
    const pourLaPension = (lignes, salaireDe) => (suitLePoint ? null : dernierSalaire.pourLaPension(
      moteur, code, carriere, periode, lignes, salaireDe, new DateMois(anneeLiquidation, moisLiquidation)));
    // Le traitement des six derniers mois est celui EN VIGUEUR au départ.
    // L'année de la liquidation est incomplète — l'assuré n'y a travaillé que
    // quelques mois —, mais c'est bien son traitement que liquide le régime :
    // on l'annualise plutôt que de reculer d'un an.
    // La ligne du régime, et non l'activité principale : un fonctionnaire
    // qui cumule une activité libérale liquide son traitement.
    const [derniere = null] = enFinDAnnee(carriere.lignesDe(anneeLiquidation).filter(
      (ligne) => coordonner.regimesDe(moteur,
        ligne, anneeLiquidation,
        moteur.affiliations.dateEntree(carriere, ligne.affiliation, anneeLiquidation),
        ligne.revenu, moteur.macro.plafond_securite_sociale.valeur(anneeLiquidation))
        .some((c) => codesAdmis.has(c)),
    ));
    if (derniere !== null && derniere.cotise && derniere.fraction_annee > 0) {
      // À temps plein : le traitement indiciaire du grade, que le temps
      // partiel d'une retraite progressive réduit sans le changer.
      let traitement = assietteDeReference(moteur, periode, derniere)
        / (derniere.fraction_annee * derniere.quotite);
      if (plafonner) {
        traitement = Math.min(
          traitement,
          moteur.macro.plafond_securite_sociale.valeur(anneeLiquidation),
        );
      }
      return pourLaPension([derniere], (annee) => (annee === anneeLiquidation ? traitement : aTempsPlein(annee)))
        ?? traitement * (auDernierPoint(anneeLiquidation, [derniere]) ?? 1.0);
    }
    // SANS LIGNE L'ANNÉE DU DÉPART, LE TRAITEMENT RESTE À TEMPS PLEIN : celui
    // de la dernière année, rendu à sa quotité et à l'année pleine — le
    // départ d'un 1er janvier, la pension différée (L. 15, I du code des
    // pensions). Voir le Python.
    if (revenus.length === 0) {
      return 0.0;
    }
    const derniereAnnee = anneesDesRevenus[anneesDesRevenus.length - 1];
    const enDernier = enFinDAnnee([...parAnnee.get(derniereAnnee)[2].keys()]);
    return pourLaPension(enDernier, aTempsPlein) ?? aTempsPlein(derniereAnnee)
      * (auDernierPoint(derniereAnnee, enDernier) ?? revaloriser(derniereAnnee, anneeLiquidation));
  } else {
    retenus = revenus;
  }
  return retenus.reduce((total, valeur) => total + valeur, 0.0) / retenus.length;
}

/** La fiche de la majoration pour enfants de l'article 12, 4°, de la loi du 22 juillet 1922. */
export const FICHE_ENFANTS_CHEMINS_FER_SECONDAIRES = "enfants_chemins_fer_secondaires";

/**
 * CE QUE LA MAJORATION POUR ENFANTS DES CHEMINS DE FER SECONDAIRES LIT DE LA
 * PENSION (loi du 22 juillet 1922, article 12, 4°) : si c'est une pension
 * d'ancienneté — les années que la pension liquide (stage ôté) atteignent la
 * durée de la version, trente ans, ou vingt-cinq en catégorie B
 * (`ouvrir.derogationActive`), comme le minimum de l'article 17 bis —, le
 * dernier jour de service au régime, qui sépare la règle de 1943 de celle du
 * décret n° 70-126 (« agents qui quittent le service après le 30 septembre
 * 1968 »), et le dernier salaire d'activité soumis à retenue, l'année
 * rendue entière, que la pension majorée ne passe pas.
 */
export function pensionDe1922(moteur, periode, carriere, membres, trimestresRegime) {
  const admis = new Set(membres && membres.length > 0 ? membres : ["chemins_fer_secondaires"]);
  let derniere = null;
  for (const ligne of carriere.lignes) {
    if (!ligne.cotise || ligne.annee > carriere.anneeLiquidation
        || (ligne.annee === derniere?.annee && ligne.mois_des_statuts.length === 0)) {
      continue;
    }
    const routes = coordonner.regimesDe(moteur, ligne, ligne.annee,
      moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
      ligne.revenu, moteur.macro.plafond_securite_sociale.valeur(ligne.annee));
    if (routes.some((c) => admis.has(c))) {
      derniere = ligne;
    }
  }
  let cessation = null;
  let dernierSalaire = null;
  if (derniere !== null) {
    const declare = carriere.dateLiquidation;
    // Le dernier jour de service : la veille de la date d'effet quand la
    // dernière année est celle du départ ; sinon la fin de la dernière année,
    // ou du dernier mois qu'elle compte si elle est incomplète.
    const mois = Math.max(1, dernierMoisDe(derniere));
    cessation = derniere.annee >= declare.annee
      ? new Date(Date.UTC(declare.annee, declare.mois - 1, 0)).toISOString().slice(0, 10)
      : new Date(Date.UTC(derniere.annee, mois, 0)).toISOString().slice(0, 10);
    if (derniere.fraction_annee > 0) {
      // Le dernier salaire, porté comme ceux du salaire moyen
      // (`moyenneDesDernieresAnnees`) aux euros de l'entrée en jouissance.
      dernierSalaire = derniere.revenu / derniere.fraction_annee
        * coefficientDuSalaireDe1922(moteur, carriere, derniere.annee);
    }
  }
  // Les années de service dans les statuts du régime, stage ôté : celles
  // d'avant 1930, que le routage ne porte pas au régime, comptent aussi.
  const servies = carriere.dureeDeService(
    ["agent_chemins_fer_secondaires", "agent_chemins_fer_secondaires_actif"],
    carriere.anneeLiquidation);
  return {
    annees: Math.max(trimestresRegime / 4, servies - 1),
    categorieB: ouvrir.derogationActive(moteur, periode, carriere) !== null,
    cessation,
    dernierSalaire,
  };
}

/**
 * Le coefficient dont la version de `pension_chemins_fer_secondaires` à la
 * date d'effet affecte le salaire d'`annee` (1 sans coefficient), ou, depuis
 * octobre 1992, celui du régime général : ce que `moyenneDesDernieresAnnees` lit.
 */
function coefficientDuSalaireDe1922(moteur, carriere, annee) {
  const date = dateDEffet(carriere);
  const regle = date === null ? null
    : moteur.fichesDatees.regle(FICHE_PENSION_CHEMINS_FER_SECONDAIRES, date);
  if (regle?.coefficients_des_salaires) {
    return regle.coefficients_des_salaires[String(annee)] ?? 1.0;
  }
  if (regle?.salaires_comme_le_regime_general) {
    return moteur.macro.coefficientRevalorisationPorteeAuCompte(
      annee, carriere.anneeLiquidation, carriere.moisLiquidation);
  }
  return 1.0;
}

/**
 * LA MAJORATION POUR ENFANTS DES CHEMINS DE FER SECONDAIRES que la version de
 * la fiche, lue à la date d'effet et au dernier jour de service, laisse
 * servir : rien à la pension qui n'est pas d'ancienneté quand la version ne
 * majore qu'elle (`pensions` : de 1943 à 1970, pour l'agent parti avant le
 * 1er octobre 1968) ; sinon `part`, bornée pour que la pension majorée ne
 * passe pas le dernier salaire d'activité (`plafond`). `part` telle quelle
 * sans fiche ni version.
 */
export function majorationDe1922(moteur, carriere, montant, part, lu) {
  const date = dateDEffet(carriere);
  const version = date === null || lu.cessation === null ? null
    : moteur.fichesDatees.versionAuxDates(FICHE_ENFANTS_CHEMINS_FER_SECONDAIRES,
      { "liquidation.date_effet": date, cessation_d_activite: lu.cessation });
  if (version === null) {
    return part;
  }
  const parametres = version.parametres;
  const services = parametres.services_d_anciennete_annees;
  if (parametres.pensions !== "toutes" && services) {
    const anciennete = lu.annees + 1e-9 >= Number(services.categorie_a)
      || (lu.categorieB && lu.annees + 1e-9 >= Number(services.categorie_b));
    if (!anciennete) {
      return 0.0;
    }
  }
  if (parametres.plafond === "dernier_salaire_d_activite" && lu.dernierSalaire !== null) {
    return Math.min(part, Math.max(0.0, lu.dernierSalaire - montant));
  }
  return part;
}

/** La fiche du minimum de l'article 17 bis de la loi du 22 juillet 1922. */
export const FICHE_MINIMUM_CHEMINS_FER_SECONDAIRES = "minimum_pension_chemins_fer_secondaires";

/** L'avantage du minimum de l'article 17 bis, que la période du régime nomme. */
const MINIMUM_CHEMINS_FER_SECONDAIRES = "minimum_pension_chemins_fer_secondaires";

/** Francs pour un euro, et anciens francs pour un nouveau franc avant 1960. */
const FRANCS_PAR_EURO = 6.55957;
const ANCIENS_FRANCS = 100;
const NOUVEAU_FRANC = "1960-01-01";

/**
 * LA PENSION DES CHEMINS DE FER SECONDAIRES ÉCRÊTÉE, PUIS RELEVÉE AU MINIMUM.
 *
 * L'écrêtement (loi du 22 juillet 1922, article 13, 4° en 1943, 5° depuis) :
 * la part de la pension calculée entre le premier et le deuxième seuil est
 * réduite de moitié, entre le deuxième et le troisième des deux tiers, entre
 * le troisième et le quatrième des trois quarts, et la part au-delà du
 * quatrième ne compte pas ; seuils et parts dans la version de la fiche
 * `pension_chemins_fer_secondaires` à la date d'effet (`ecretement`), en
 * anciens francs avant 1960.
 *
 * Le minimum (article 17 bis, décret n° 70-126, depuis le 1er mars 1970) : la
 * pension qui rémunère trente années de services, ou vingt-cinq dont quinze
 * en catégorie B, ne peut être inférieure à la somme de l'arrêté de révision,
 * « sous réserve de l'application des dispositions de l'article 13-4° » : les
 * trois quarts du salaire moyen la bornent. Les années que la pension
 * rémunère sont celles qu'elle liquide, l'année de stage ôtée ; les quinze
 * ans de catégorie B, ceux que la catégorie active du régime demande
 * (`ouvrir.derogationActive`). Majorations pour enfants non comprises : le
 * minimum relève la pension avant elles.
 *
 * @returns {{montant: number, detail: string}|null} null quand ni l'un ni
 *   l'autre ne s'applique.
 */
export function ecreteeEtRelevee(moteur, periode, carriere, montant, salaireReference,
  trimestresRegime, avecMinimum) {
  const date = dateDEffet(carriere);
  if (date === null) {
    return null;
  }
  const parFranc = FRANCS_PAR_EURO * (date < NOUVEAU_FRANC ? ANCIENS_FRANCS : 1);
  let resultat = montant;
  let detail = "";
  const regle = moteur.fichesDatees.regle(FICHE_PENSION_CHEMINS_FER_SECONDAIRES, date);
  const ecretement = regle?.ecretement;
  if (ecretement && typeof ecretement === "object" && ecretement.seuils_francs) {
    const seuils = ecretement.seuils_francs.map(Number);
    const parts = ecretement.parts.map(fraction);
    const francs = montant * parFranc;
    if (francs > seuils[0]) {
      let ecretee = seuils[0];
      for (let rang = 0; rang < seuils.length; rang += 1) {
        const haut = rang + 1 < seuils.length ? seuils[rang + 1] : Infinity;
        ecretee += Math.max(0.0, Math.min(francs, haut) - seuils[rang]) * parts[rang];
      }
      resultat = ecretee / parFranc;
      detail += `, écrêtée au-delà de ${formatFixe(seuils[0], 0, true)} F `
        + `(article 13), ${formatFixe(resultat, 2, true)} €`;
    }
  }
  const minimum = avecMinimum
    && periode.avantages_non_contributifs.includes(MINIMUM_CHEMINS_FER_SECONDAIRES)
    ? moteur.fichesDatees.regle(FICHE_MINIMUM_CHEMINS_FER_SECONDAIRES, date) : null;
  if (minimum && minimum.montant_francs !== undefined && minimum.services_requis_annees) {
    const annees = trimestresRegime / 4;
    const requises = minimum.services_requis_annees;
    const ouvert = annees + 1e-9 >= Number(requises.categorie_a)
      || (annees + 1e-9 >= Number(requises.categorie_b)
        && ouvrir.derogationActive(moteur, periode, carriere) !== null);
    if (ouvert) {
      const somme = sommeALaDate(minimum.montant_francs, date);
      let plancher = somme / parFranc;
      if (minimum.borne === "trois_quarts_du_salaire_moyen") {
        plancher = Math.min(plancher, 0.75 * salaireReference);
      }
      if (plancher > resultat) {
        resultat = plancher;
        detail += `, portée au minimum de l'article 17 bis, `
          + `${formatFixe(somme, Number.isInteger(somme) ? 0 : 2, true)} F dans la limite `
          + `des trois quarts du salaire moyen, ${formatFixe(resultat, 2, true)} €`;
      }
    }
  }
  return detail === "" ? null : { montant: resultat, detail };
}

/**
 * La somme du minimum : un nombre, ou, quand la fiche la présume par périodes
 * (second semestre 1986), la table `{AAAA-MM-JJ: somme}` lue à la date d'effet.
 */
function sommeALaDate(somme, date) {
  if (somme === null || typeof somme !== "object") {
    return Number(somme);
  }
  const depuis = Object.keys(somme).filter((jour) => jour <= date).sort();
  return Number(somme[depuis.length ? depuis[depuis.length - 1] : Object.keys(somme).sort()[0]]);
}

/** Une part écrite « 1/2 », ou un nombre. */
function fraction(valeur) {
  const lu = /^(\d+)\/(\d+)$/.exec(String(valeur));
  return lu === null ? Number(valeur) : Number(lu[1]) / Number(lu[2]);
}

/**
 * Le nombre des dernières années d'un salaire de référence, lu dans son nom
 * (`3_dernieres_annees`, `6_dernieres_annees`), ou null.
 */
export function dernieresAnnees(reference) {
  const lu = /^(\d+)_dernieres_annees$/.exec(reference ?? "");
  return lu === null ? null : Number(lu[1]);
}

/** La fiche du montant des chemins de fer secondaires, qui porte les coefficients. */
export const FICHE_PENSION_CHEMINS_FER_SECONDAIRES = "pension_chemins_fer_secondaires";

/**
 * LE SALAIRE MOYEN DES DERNIÈRES ANNÉES de la loi du 22 juillet 1922 (article
 * 13) : la moyenne des `nombre` dernières années de service au régime, lues
 * comme les douze fois `nombre` mois qui précèdent la cessation. Une année
 * incomplète n'y compte que pour ses mois, la plus ancienne retenue pour ceux
 * qui manquent, au prorata de son salaire. Depuis 1954, chaque salaire est
 * affecté du coefficient de majoration que l'arrêté de l'année d'entrée en
 * jouissance fixe pour son année (arrêté du 11 avril 1957, article 3, et
 * suivants), que la version de la fiche porte (`coefficients_des_salaires`) ;
 * l'année qui précède l'entrée en jouissance, que les tableaux de 1969 à 1971
 * ne nomment pas, garde son salaire. Avant 1954, aucun coefficient : les
 * salaires nominaux. De 1984 au 1er juillet 1992, les tableaux semestriels
 * que les arrêtés font naître du précédent. Depuis le 1er octobre 1992, la
 * version le dit (`salaires_comme_le_regime_general`) : la CNAV reprend la
 * caisse (L. 715-1), et les salaires suivent les coefficients du régime
 * général.
 */
function moyenneDesDernieresAnnees(moteur, code, nombre, annees, nominaux, revalorises,
  fractions, anneeLiquidation, moisLiquidation) {
  const date = `${String(anneeLiquidation).padStart(4, "0")}-${String(moisLiquidation).padStart(2, "0")}-01`;
  const regle = code === "chemins_fer_secondaires"
    ? moteur.fichesDatees.regle(FICHE_PENSION_CHEMINS_FER_SECONDAIRES, date) : null;
  const coefficients = regle?.coefficients_des_salaires ?? null;
  const salaire = (rang) => {
    if (coefficients !== null) {
      return nominaux[rang] * (coefficients[String(annees[rang])] ?? 1.0);
    }
    return regle?.salaires_comme_le_regime_general ? revalorises[rang] : nominaux[rang];
  };
  let reste = nombre;
  let somme = 0.0;
  for (let rang = annees.length - 1; rang >= 0 && reste > 1e-9; rang -= 1) {
    const fraction = fractions[rang] > 0 ? fractions[rang] : 1.0;
    const pris = Math.min(fraction, reste);
    somme += salaire(rang) * pris / fraction;
    reste -= pris;
  }
  return somme / (nombre - reste);
}

/**
 * Le nombre des meilleures années d'un salaire de référence qu'un règlement
 * pose en deçà de dix, lu dans son nom, ou null : l'indice moyen « des 1,5
 * meilleures années » de la CCI de Paris en 1998, puis des 2, 3, 4 et 5
 * (règlement de 1997, titre A, art. 5, A), `1_5_meilleures_annees` à
 * `5_meilleures_annees`.
 */
export function meilleuresAnneesDuReglement(reference) {
  const lu = /^(\d)(?:_(\d))?_meilleures_annees$/.exec(reference ?? "");
  return lu === null ? null : Number(lu[1]) + (lu[2] === undefined ? 0 : Number(lu[2]) / 10);
}

/**
 * Les mois d'un salaire de référence des meilleurs mois d'une fenêtre qui finit au
 * départ, lus dans son nom (`120_meilleurs_mois_des_180_derniers`) : `[retenus,
 * fenêtre]`, ou null. La tranche A de Polynésie (fiche
 * `cps_polynesie_pension_des_salaries`).
 */
export function meilleursMoisDesDerniers(reference) {
  const lu = /^(\d+)_meilleurs_mois_des_(\d+)_derniers$/.exec(reference ?? "");
  return lu === null ? null : [Number(lu[1]), Number(lu[2])];
}

/**
 * LE SALAIRE ANNUEL DES MEILLEURS MOIS d'une fenêtre : les `fenetre` derniers
 * mois d'activité, l'année du départ comprise, chaque mois au salaire mensuel de
 * son année, puis douze fois la moyenne des `retenus` meilleurs — de tous, s'il y
 * en a moins. Le texte n'y revalorise rien : des francs de leur année.
 */
export function moyenneDesMeilleursMois([retenus, fenetre], salaires, fractions) {
  const mois = [];
  let reste = fenetre;
  for (let rang = salaires.length - 1; rang >= 0 && reste > 1e-9; rang -= 1) {
    const travailles = fractions[rang] * MOIS_PAR_AN;
    const pris = Math.min(travailles, reste);
    mois.push([salaires[rang] / travailles, pris]);
    reste -= pris;
  }
  let somme = 0.0;
  let poids = 0.0;
  for (const [salaire, nombre] of mois.sort((a, b) => b[0] - a[0])) {
    const pris = Math.min(nombre, retenus - poids);
    somme += salaire * pris;
    poids += pris;
  }
  return MOIS_PAR_AN * somme / poids;
}

/**
 * Ce que le salaire de référence de la tranche A de Polynésie ne dépasse pas, à une
 * carrière plus courte que les mois qu'il retient : « la moyenne des cent vingt derniers
 * plafonds […] précédant l'entrée en jouissance de la pension », cent quatre-vingts depuis
 * 2020 (arrêté n° 993 CM du 20 juin 2019, articles 1er et 36). `Infinity` sinon.
 */
function plafondDUneCarriereCourte(moteur, periode, carriere, fractions) {
  const derniers = ouvrir.reglesDeLaCps(moteur, periode, carriere)
    ?.moyenne_des_derniers_plafonds_mois ?? 0;
  if (fractions.reduce((total, part) => total + part, 0.0) * MOIS_PAR_AN + 1e-9 >= derniers) {
    return Infinity;
  }
  const [annee, mois] = dateDEffet(carriere).split("-").map(Number);
  let somme = 0.0;
  for (let rang = 1; rang <= derniers; rang += 1) {
    somme += moteur.macro.plafondDeCotisations(
      Math.floor((annee * MOIS_PAR_AN + mois - 1 - rang) / MOIS_PAR_AN), false, true);
  }
  return somme / derniers;
}

/** Le salaire de référence des dix meilleures années consécutives. */
export const SALAIRE_DES_MEILLEURES_CONSECUTIVES = "10_meilleures_annees_consecutives";

/**
 * LE SALAIRE ANNUEL MOYEN DES MEILLEURES ANNÉES CONSÉCUTIVES d'assurance, celui
 * des clercs de notaires de 1954 à 1977 (décret n° 54-1140, au § 4 de l'article
 * 22 du décret n° 51-721) : la meilleure moyenne de `nombre` années d'assurance
 * qui se suivent, chacune rendue à l'année pleine par sa fraction ; toutes, s'il
 * y en a moins.
 */
export function moyenneDesMeilleuresConsecutives(salaires, fractions, nombre) {
  const largeur = Math.min(nombre, salaires.length);
  let meilleure = -Infinity;
  for (let debut = 0; debut + largeur <= salaires.length; debut += 1) {
    let somme = 0.0;
    let poids = 0.0;
    for (let rang = debut; rang < debut + largeur; rang += 1) {
      somme += salaires[rang];
      poids += fractions[rang] > 0 ? fractions[rang] : 1.0;
    }
    meilleure = Math.max(meilleure, somme / poids);
  }
  return meilleure;
}

/**
 * Les trimestres d'une pension dont chacun, au-delà de `seuil`, ne compte que
 * pour moitié : les clercs de notaires avant le 1er août 1970, un
 * soixante-cinquième puis un cent trentième par année (décret du 30 juin 1939,
 * article 24), un soixantième puis un cent vingtième (décret n° 51-721,
 * article 22, §§ 2 et 3), au-delà de trente années. `seuil` nul : tous.
 */
export function pourMoitieAuDela(trimestres, seuil) {
  if (seuil === null || seuil === undefined || trimestres <= seuil) {
    return trimestres;
  }
  return seuil + (trimestres - seuil) / 2;
}

/** La fiche des indemnités journalières de maternité au salaire annuel moyen. */
export const FICHE_DES_INDEMNITES_DE_MATERNITE = "sam_indemnites_de_maternite";

/**
 * Ce que la version de la date d'effet dit des indemnités journalières de
 * maternité, pour la mère que ce régime liquide : ses régimes et son forfait ;
 * `null` pour un homme, un régime que la fiche ne nomme pas — les
 * indépendants, D. 634-1 —, ou une pension d'avant le 1er septembre 2023.
 */
function regleDeLaMaternite(moteur, code, carriere, anneeLiquidation, moisLiquidation) {
  if (carriere.sexe !== "F") {
    return null;
  }
  const regle = moteur.fichesDatees.regle(FICHE_DES_INDEMNITES_DE_MATERNITE,
    `${String(anneeLiquidation).padStart(4, "0")}-${String(moisLiquidation).padStart(2, "0")}-01`);
  if (regle === null || !regle.forfait || !(regle.regimes ?? []).includes(code)) {
    return null;
  }
  return regle;
}

const JOUR = 86_400_000;

/**
 * Les montants forfaitaires des congés de maternité débutés avant 2012,
 * `[année de la naissance, montant]`, pour ces naissances (AAAA-MM-JJ, dans
 * l'ordre) : le salaire médian de l'année précédente (arrêté du 29 avril
 * 2024), multiplié par la fraction de R. 351-29, V — les deux premières
 * naissances, les suivantes, des jumeaux, plus de deux enfants — et arrondi à
 * l'euro, la moitié vers le haut (L. 133-10 ; circulaire Cnav 2025/11,
 * § 2.4.1.2). Des enfants nés le même jour font une naissance multiple. Le
 * congé est tenu pour débuté à la date que la loi lui donne avant
 * l'accouchement (L. 331-3 et L. 331-4) ; la mère qui a déjà mis au monde
 * deux enfants a le congé d'une naissance au-delà de la deuxième. Une année
 * dont l'arrêté ne fixe pas le salaire médian ne porte rien.
 */
export function forfaitsDeMaternite(forfait, naissances) {
  const montants = [];
  const limite = Date.parse(`${forfait.conges_debutant_avant}T00:00:00Z`);
  for (let rang = 0; rang < naissances.length;) {
    const jour = naissances[rang];
    let enfants = 1;
    while (naissances[rang + enfants] === jour) {
      enfants += 1;
    }
    let sorte = rang >= 2 ? "au_dela_de_la_deuxieme" : "deux_premieres";
    if (enfants > 1) {
      sorte = enfants === 2 ? "jumeaux" : "plus_de_deux_enfants";
    }
    rang += enfants;
    const debut = Date.parse(`${jour}T00:00:00Z`)
      - forfait.semaines_avant_la_naissance[sorte] * 7 * JOUR;
    const annee = Number(jour.slice(0, 4));
    const median = forfait.salaire_median[String(annee - 1)] ?? null;
    if (debut < limite && median !== null) {
      montants.push([annee, Math.floor(median * forfait.jours_sur_365[sorte] / 365 + 0.5)]);
    }
  }
  return montants;
}

/**
 * Le salaire d'une année retenu avec ses indemnités de maternité : leur somme,
 * que le plafond de l'année borne depuis 2005, les indemnités écrêtées les
 * premières ; avant, le total peut le passer (circulaire Cnav 2025/11,
 * § 2.4.1.4).
 */
export function retenirAvecLesIndemnites(forfait, annee, salaire, indemnites, plafond) {
  if (annee < forfait.ecrete_au_plafond_depuis) {
    return salaire + indemnites;
  }
  return salaire + Math.max(0, Math.min(indemnites, plafond - salaire));
}

/**
 * Ce que la maternité porte au compte de chaque année, pour les exemples de
 * la caisse : `[année, montant forfaitaire reporté, salaire retenu avec lui]`.
 */
export function materniteAuCompte(moteur, code, carriere, periode, anneeLiquidation,
  plafonner = true) {
  const auCompte = [];
  salaireDeReference(moteur, code, carriere, periode, anneeLiquidation, plafonner,
    carriere.annee_naissance, true, null, 0, null, null, false, false, auCompte);
  return auCompte;
}

/**
 * Les trimestres que le salarié justifie avant l'année de ses soixante ans,
 * au régime et dans ceux dont il reprend la durée — les assurances sociales
 * de 1930 à 1944 — : ce qui décide le complément d'après soixante ans
 * (`moyenneSelonLaRegle`).
 */
export function trimestresAvantSoixanteAns(moteur, carriere, codesAdmis) {
  const soixante = carriere.annee_naissance + AGE_DES_DIX_DERNIERES_ANNEES;
  const compte = (c) => codesAdmis.has(c) || (moteur.catalogue.contient(c)
    && (moteur.catalogue.obtenir(c).duree_reprise_par ?? []).some((r) => codesAdmis.has(r)));
  let total = 0;
  for (const ligne of carriere.lignes) {
    if (ligne.annee < soixante && coordonner.regimesDe(moteur,
      ligne, ligne.annee, moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
      ligne.cotise ? ligne.revenu : ligne.revenu_reference,
      moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
    ).some(compte)) {
      total += ligne.trimestres_valides;
    }
  }
  return total;
}

/** Les dix dernières années d'avant 1973 se comptent avant soixante ans. */
export const AGE_DES_DIX_DERNIERES_ANNEES = 60;

/**
 * Le salaire annuel moyen que la version de la date d'effet forme : les années
 * sans trimestre écartées depuis 2004, celles de deux trimestres assimilés de
 * juillet 1948 à 1972 ; les dix dernières avant 1973, complétées à défaut
 * par celles d'après soixante ans, les meilleures ensuite ; la somme
 * rapportée aux trimestres jusqu'en juin 1995, au nombre d'années ensuite.
 * Les sommes se font dans l'ordre de l'ancien jumeau Python.
 */
export function moyenneSelonLaRegle(regle, valeurs, trimestres, validantes, nombre,
  anneeSoixanteAns, trimestresAvantSoixanteAns = null) {
  let candidates = valeurs;
  if (regle.annees_sans_trimestre === "exclues") {
    candidates = candidates.filter(([annee]) => validantes.has(annee));
  }
  if (regle.annees_assimilees_exclues) {
    candidates = candidates.filter(([annee]) => trimestres.get(annee)[1] < 2);
  }
  const avecAssimiles = regle.trimestres_comptes === "cotises_et_assimiles";
  const moyenne = (retenues) => {
    if (retenues.length === 0) {
      return 0.0;
    }
    const somme = retenues.reduce((total, [, valeur]) => total + valeur, 0);
    if (regle.calcul === "trimestriel") {
      const denominateur = retenues.reduce((total, [annee]) => {
        const [cotises, assimiles] = trimestres.get(annee);
        return total + Math.min(4, cotises + (avecAssimiles ? assimiles : 0));
      }, 0);
      if (denominateur > 0) {
        return somme * 4.0 / denominateur;
      }
    }
    return somme / retenues.length;
  };
  if (regle.selection === "dernieres") {
    const avantSoixante = candidates.filter(([annee]) => annee < anneeSoixanteAns);
    let retenues = avantSoixante.slice(Math.max(0, avantSoixante.length - nombre));
    // « A DÉFAUT DE JUSTIFICATION DE QUARANTE TRIMESTRES D'ASSURANCE AVANT
    // L'ÂGE DE SOIXANTE ANS », les trimestres d'après les complètent
    // « jusqu'à concurrence de ce nombre et dans leur ordre chronologique »
    // (décret n° 45-0179, article 74, § 4 d'origine, § 6 depuis 1949) : les
    // premières années, non les meilleures, l'année des soixante ans d'abord,
    // le modèle comptant en années civiles ; une année sans trimestre
    // n'apporte rien. Le défaut se mesure aux trimestres d'avant soixante ans
    // que le salarié justifie, ceux des assurances sociales compris, que
    // l'appelant compte ; à défaut, à ceux des années candidates.
    if (regle.apres_soixante_ans_a_defaut) {
      const dans = (annee) => trimestres.get(annee).reduce((total, n) => total + n, 0);
      let manquants = 4 * nombre - (trimestresAvantSoixanteAns
        ?? avantSoixante.reduce((total, [annee]) => total + dans(annee), 0));
      for (const candidate of candidates) {
        if (manquants <= 0) {
          break;
        }
        if (candidate[0] >= anneeSoixanteAns && dans(candidate[0]) > 0) {
          retenues = [...retenues, candidate];
          manquants -= dans(candidate[0]);
        }
      }
    }
    const choix = [retenues];
    if (regle.avant_la_liquidation) {
      choix.push(candidates.slice(Math.max(0, candidates.length - nombre)));
    }
    return Math.max(...choix.map(moyenne));
  }
  // LES ANNÉES D'AVANT 1948 NE SONT PRISES QU'À DÉFAUT : les meilleures se
  // choisissent parmi les années « accomplies postérieurement au 31 décembre
  // 1947 » ; s'il y en a moins que le nombre retenu, « les années antérieures
  // sont prises en considération en remontant à partir de cette date jusqu'à
  // concurrence » de ce nombre (R. 351-29, de 1985 à 2025) — les plus
  // récentes, non les meilleures. La rédaction de 2026 n'a plus cette phrase,
  // que R. 351-39 garde à qui a des périodes de plus de soixante ans au
  // 1er janvier 2026 : toute année d'avant 1948 en est une.
  // La version de la fiche dit la dernière de ces années (`derniere_annee_a_defaut`).
  const derniere = regle.derniere_annee_a_defaut ?? -Infinity;
  const apres = candidates.filter(([annee]) => annee > derniere);
  const manquantes = Math.max(0, nombre - apres.length);
  const avant = manquantes === 0 ? [] : candidates
    .filter(([annee]) => annee <= derniere)
    .sort((a, b) => a[0] - b[0]).slice(-manquantes);
  return moyenne([...avant, ...[...apres].sort((a, b) => b[1] - a[1]).slice(0, nombre)]);
}

/**
 * L'article 5 de la loi n° 64-1339 : pour les droits ouverts du 1er décembre
 * 1964 au 30 novembre 1967, le titre III du livre Ier du code de 1964, la
 * liquidation, ne s'applique qu'« aux dates et dans les conditions » de
 * l'article 4, I, deuxième alinéa : « L'accroissement du pourcentage des
 * émoluments de base qui résultera de cette nouvelle liquidation sera accordé
 * aux intéressés à concurrence : D'un quart à compter du 1er décembre 1964 ;
 * De la moitié à compter du 1er décembre 1965 ; Des trois quarts à compter du
 * 1er décembre 1966 ; De la totalité à compter du 1er décembre 1967 ».
 *
 * Rend, quand la version du décompte de la date d'effet le dit
 * (`liquidation_par_quarts`) : `ancien`, les trimestres de la pension au code
 * de 1948 (`servicesDuCodeDe1948`, sous la version de `ancien_code_au`) ;
 * `part`, celle du palier de la date d'effet ; `suivants`, les paliers
 * d'après, `[jour, part]`. `null` sinon. Le jour où les droits s'ouvrent, la
 * radiation des cadres, est lu à la date d'effet de la pension.
 */
export function liquidationParQuarts(moteur, carriere, durees, membres, categorieB,
  servicesDuDroit) {
  const decompte = durees.decompteDe(membres);
  const regle = decompte === null ? null : (decompte.parametres.liquidation_par_quarts ?? null);
  if (regle === null || !membres.some((m) => regle.regimes.includes(m))) {
    return null;
  }
  const effet = dateDEffet(carriere);
  const paliers = regle.paliers.map(([jour, [n, d]]) => [jour, n / d]);
  if (effet >= regle.droits_ouverts_avant || effet < paliers[0][0]) {
    return null;
  }
  const ancienCode = moteur.fichesDatees.version(FICHE_DU_DECOMPTE, regle.ancien_code_au);
  const ancien = ancienCode === null ? null : servicesDuCodeDe1948(
    moteur, durees, membres, categorieB, servicesDuDroit, ancienCode);
  if (ancien === null) {
    throw new Error(`${FICHE_DU_DECOMPTE} : le code de ${regle.ancien_code_au} `
      + "ne réduit aucun service (liquidation_par_quarts)");
  }
  const atteints = paliers.filter(([jour]) => jour <= effet);
  return {
    ancien: ancien.trimestres,
    part: atteints[atteints.length - 1][1],
    suivants: paliers.filter(([jour]) => jour > effet),
  };
}

/**
 * L'article 4, I, de la loi n° 64-1339 : « les pensions concédées aux
 * fonctionnaires et militaires et à leurs ayants cause dont les droits [...]
 * se sont ouverts avant la date d'effet de la présente loi feront l'objet,
 * dans la mesure où leurs titulaires y ont intérêt, avec effet du 1er décembre
 * 1964, d'une nouvelle liquidation qui appliquera aux années de services et
 * bonifications rémunérées par lesdites pensions l'article L. 13 du code
 * annexé », l'accroissement du pourcentage accordé par quarts, du 1er décembre
 * 1964 au 1er décembre 1967.
 *
 * Rend, quand la version du décompte de la date d'effet le dit
 * (`nouvelle_liquidation_par_quarts`) : `trimestres`, les services et
 * bonifications de la pension comptés entiers et arrondis au décompte final
 * de la version de `nouveau_code_au` ; `paliers`, `[jour, part]` ;
 * `maximumProportionnelle`, la borne de la pension proportionnelle de la
 * version de la date d'effet, que L. 13 seul ne lève pas. `null` sinon.
 */
export function nouvelleLiquidationParQuarts(moteur, durees, membres) {
  const decompte = durees.decompteDe(membres);
  const regle = decompte === null ? null
    : (decompte.parametres.nouvelle_liquidation_par_quarts ?? null);
  if (regle === null || !membres.some((m) => regle.regimes.includes(m))) {
    return null;
  }
  const nouveauCode = moteur.fichesDatees.version(FICHE_DU_DECOMPTE, regle.nouveau_code_au);
  if (nouveauCode === null || !nouveauCode.parametres.existe) {
    throw new Error(`${FICHE_DU_DECOMPTE} : aucun décompte au ${regle.nouveau_code_au} `
      + "(nouvelle_liquidation_par_quarts)");
  }
  let bonifications = 0;
  for (const membre of membres) {
    bonifications += durees.horsAnnee.services.get(membre) ?? 0;
  }
  return {
    trimestres: arrondirLesServices(durees.joursDeServices(membres), nouveauCode.parametres)
      + bonifications,
    paliers: regle.paliers.map(([jour, [n, d]]) => [jour, n / d]),
    maximumProportionnelle: decompte.parametres.pension_proportionnelle.maximum_trimestres,
  };
}

/**
 * La pension que la version de liquidation du jour `le` sert sur la même
 * carrière, en euros de ce jour, ou null : `[le, montant]`. « Les pensions
 * servies à la date d'entrée en vigueur de la présente ordonnance [...] sont
 * liquidées à nouveau en application des règles établies par le présent
 * titre, dans le cas où ce calcul est plus favorable à l'assuré » (ordonnance
 * n° 2002-411, article 21, I), « en appliquant les règles [...] prévues pour
 * les pensions prenant effet en 2003 » (décret n° 2003-589, article 16) : le
 * salaire annuel moyen de cette version, ses salaires revalorisés jusqu'à son
 * année, au taux plein sur sa durée de proratisation. La revalorisation
 * (`faireVivre`) compare ce montant à la pension servie ce jour-là, et sert
 * le plus fort.
 *
 * Les trimestres des enfants sont ceux de 2003, l'article 4 du décret étant de
 * sa section 2 : voir `enfantsLiquidesANouveau`.
 *
 * Le taux plein seul : la pension d'avant 2003 s'ouvrait à cinquante-cinq ans
 * avec 120 trimestres, à soixante sinon (décret n° 87-175, articles 2 et 27),
 * ce qui la met au taux plein de 2003, soixante ans ou 64 trimestres. Le
 * départ demandé avant soixante ans, que les périodes d'avant 2003 n'ouvrent
 * pas (`liquidation_ouverte`), sauf à l'inapte, à cinquante-cinq ans de 1987 à
 * 2002 (articles 6 et 27), n'est pas liquidé à nouveau : l'âge de l'inapte en
 * 2003 (décret n° 2003-589, article 5) attend la date que lit ce recalcul.
 */
export function liquideeANouveau(moteur, code, carriere, le, trimestres, trimestresRegime,
  ageLiquidation, avpf, membres, avantagesNonContributifs = true, enfants = null) {
  const nouvelle = moteur.catalogue.obtenir(code).aLaDate(le);
  if (nouvelle === null) {
    return null;
  }
  if (avantagesNonContributifs) {
    // Ajouté à une durée déjà bornée à la date d'effet : sans effet, la
    // proratisation de 2003 (64) étant sous la borne de 1987 (120), et
    // l'écart jamais négatif dans la lecture par enfant.
    const ecart = enfantsLiquidesANouveau(moteur, code, carriere, nouvelle, le, enfants);
    trimestres += ecart;
    trimestresRegime += ecart;
  }
  const [requis] = ouvrir.dureeRequise(moteur, nouvelle, carriere);
  if (trimestres < requis && ageLiquidation < ouvrir.ageTauxPlein(moteur, nouvelle, carriere)) {
    return null;
  }
  const [proratisation] = dureeProratisation(moteur, nouvelle, carriere, requis);
  const annee = Number(le.slice(0, 4));
  // Les salaires de la liquidation d'avant, non ceux de son année ni d'après,
  // revalorisés jusqu'à l'année du jour.
  const salaire = salaireDeReference(moteur, code, carriere, nouvelle, annee,
    ["plafonnee", "tranche_1", "tranche_a"].includes(nouvelle.assiette),
    carriere.annee_naissance, avpf, membres, 0, null, null, false, false, null, null,
    carriere.anneeLiquidation);
  let montant = salaire * (nouvelle.taux_plein || 0.5)
    * Math.min(trimestresRegime / proratisation, 1.0);
  // Le minimum de Mayotte compte parmi « les règles établies par le présent
  // titre » (article 14) : la pension liquidée à nouveau y est portée.
  const regle = regleDuMinimumDeMayotte(nouvelle);
  if (avantagesNonContributifs && regle !== null) {
    const minimum = minimumDeMayotte(moteur, regle, annee, Number(le.slice(5, 7)),
      trimestresRegime, proratisation);
    if (minimum !== null) {
      montant = Math.max(montant, minimum.montant);
    }
  }
  return [le, montant];
}

/**
 * Ce que les règles du jour `le` changent aux trimestres des enfants que le
 * régime `code` accordait à sa date d'effet : la pension de Mayotte de 1987 à
 * 2002, liquidée à nouveau au 1er janvier 2003 « en appliquant les règles des
 * sections 2, 3 et 4 du présent décret prévues pour les pensions prenant
 * effet en 2003 » (décret n° 2003-589, article 16), prend ceux de l'article 4,
 * de sa section 2 : un trimestre à la naissance, un par deux ans d'éducation,
 * sans condition de neuf ans. L'éducation est celle qui est accomplie à la
 * date d'effet, comme la carrière que la liquidation à nouveau relit (lecture
 * retenue de la fiche `enfants_mayotte`). Chaque enfant né avant la date
 * d'effet compte, hors ceux qu'un autre régime portait ; `enfants` est la
 * majoration de la date d'effet (`majorationPourEnfants`).
 */
function enfantsLiquidesANouveau(moteur, code, carriere, nouvelle, le, enfants) {
  const dispositif = "enfants_mayotte";
  if (!(nouvelle.avantages_non_contributifs ?? []).includes(dispositif)) {
    return 0;
  }
  const effet = dateDEffet(carriere);
  const nes = carriere.naissancesDesEnfants.filter(([, naissance]) => naissance < effet);
  const ouverts = enfants === null ? [] : enfants.enfants;
  const ailleurs = new Set(ouverts.filter((o) => o.regime !== code).map((o) => o.enfant));
  const avant = ouverts.filter((o) => o.regime === code)
    .reduce((somme, o) => somme + o.trimestres, 0);
  const jours = nes.map(([, naissance]) => naissance);
  const apres = nes.filter(([enfant]) => !ailleurs.has(enfant))
    .reduce((somme, [, naissance]) => somme + (moteur.majorationsEnfants.parEnfant(
      dispositif, carriere.sexe, naissance, le, jours, effet)?.trimestres ?? 0), 0);
  return apres - avant;
}

/**
 * Le nombre des meilleures années que retient le salaire annuel moyen :
 * vingt-cinq, ou dix, selon la période, lu à la génération quand la période
 * le dit — dans la table des artisans et des commerçants tant que la version
 * de la date d'effet le dit. Voir le Python.
 */
export function nombreDAnneesRetenues(moteur, periode, carriere, generation,
  enfantsMajores = 0) {
  // LES MEILLEURES ANNÉES DE MAYOTTE, de 1987 à 2017, cinq jusqu'en 2005
  // (décret n° 87-175, article 9 ; décret n° 2003-589, article 7, II) : le
  // nombre que la période
  // écrit prime celui de `salaire_reference`.
  if (periode.nombre_de_meilleures_annees != null) {
    return periode.nombre_de_meilleures_annees;
  }
  // DE 2018 À 2027, À LA GÉNÉRATION (décret n° 2003-589, article 7, II,
  // rédaction du 1er janvier 2018) : « 16 années pour l'assuré né avant
  // 1957 », une de plus par génération, vingt-cinq dès 1965.
  const table = periode.nombre_de_meilleures_annees_par_generation;
  if (table && table.length > 0 && generation !== null) {
    let annees = table[0][1];
    for (const [depuis, nombre] of table) {
      if (Math.floor(generation) >= depuis) {
        annees = nombre;
      }
    }
    return annees;
  }
  let annees = periode.salaire_reference === "10_meilleures_annees" ? 10 : 25;
  if (periode.salaire_reference_par_generation && generation !== null) {
    let table = moteur.anneesSalaireReference;
    if (periode.salaire_reference_par_generation === "independants") {
      const date = dateDEffet(carriere);
      const regle = date === null ? null : moteur.fichesDatees.regle(
        periode.regles_du_salaire_annuel_moyen || "revenu_annuel_moyen_independants", date);
      if (regle === null || regle.table === "independants") {
        table = moteur.anneesRevenuIndependants;
      }
    }
    const parGeneration = table.annees(generation);
    if (parGeneration !== null) {
      annees = parGeneration[0];
    }
    // LES PARENTS : vingt-quatre années pour qui bénéficie d'une majoration
    // ou d'une bonification au titre d'un enfant, vingt-trois pour deux
    // enfants et plus, pensions prenant effet à compter du 1er septembre 2026
    // (R. 173-3-2, décret n° 2026-699). Les assurés nés avant 1948 gardent le
    // nombre de leur génération (III : « Par dérogation au I ») : ce sont
    // ceux à qui la table du régime général (R. 351-29-1) ne donne pas encore
    // le nombre de droit commun.
    const general = moteur.anneesSalaireReference.annees(generation);
    const droitCommun = periode.salaire_reference === "10_meilleures_annees" ? 10 : 25;
    if (enfantsMajores > 0 && carriere.age_liquidation !== null
        && (general === null || general[0] >= droitCommun)
        && carriere.dateLiquidation.rang >= moteur.parentsMeilleuresAnneesDepuis) {
      annees = Math.max(1, annees - (enfantsMajores === 1 ? 1 : 2));
    }
  }
  return annees;
}

/**
 * La pension d'un régime forfaitaire sous son seuil de durée
 * (`seuil_du_forfait`), pour une pension qui prend effet avant le jour qu'il
 * dit : rien (`aucune`), ou l'allocation aux vieux travailleurs salariés de la
 * date d'effet au prorata des trimestres sur le seuil (`avts`) — la CNBF,
 * « La fraction de l'allocation aux vieux travailleurs salariés est calculée
 * proportionnellement au nombre de trimestres validés » (R. 723-37, 3°),
 * « L'AVTS pour 60 trimestres » (barème 2016). L'allocation n'est ni minorée
 * ni majorée : la décote et la surcote sont celles de la pension (R. 723-38,
 * R. 723-39). L'inapte a le sien quand le texte lui en donne un
 * (`trimestres_de_l_inapte`) : vingt ans d'exercice quand les autres en
 * doivent trente (décret n° 55-413, article 30). L'exercice que la pension
 * compte en années (`exercice_a_l_annee`) atteint le seuil au mois près :
 * l'arrondi est celui de la liquidation. `null` au-dessus du seuil, ou sans
 * seuil.
 *
 * @returns {[number, number, string] | null} montant, fiabilité, détail.
 */
export function sousLeSeuilDuForfait(moteur, periode, carriere, trimestresRegime) {
  const seuil = periode.seuil_du_forfait;
  if (!seuil) {
    return null;
  }
  const requis = ouvrir.trimestresDuForfait(seuil, carriere);
  const trimestres = periode.exercice_a_l_annee
    ? Math.floor(ouvrir.moisDExercice(moteur, periode, carriere) / 3) : trimestresRegime;
  if (trimestres >= requis) {
    return null;
  }
  const effet = dateDEffet(carriere);
  if (effet !== null && seuil.pensions_jusqu_au && effet >= seuil.pensions_jusqu_au) {
    return null;
  }
  if (seuil.sous_le_seuil === "aucune" || trimestres <= 0) {
    return [0.0, Fiabilite.CERTIFIEE,
      `sous le seuil de ${requis} trimestres : aucune pension`];
  }
  const date = carriere.dateLiquidation;
  const lue = moteur.minimumContributif.avts(date.annee, date.mois);
  if (lue === null) {
    return [0.0, Fiabilite.ESTIMEE, "AVTS inconnue à la date d'effet"];
  }
  const montant = lue[0] * trimestres / requis;
  return [montant, lue[1],
    `fraction de l'AVTS ${formatFixe(montant, 2, true)} € `
    + `(${trimestres}/${requis})`];
}

/**
 * Dénominateur du coefficient de proratisation, dans ce régime.
 *
 * Il vaut la durée requise partout, sauf pour les générations 1944 à 1948 et
 * celles qui les précèdent, auxquelles l'article R. 351-6 oppose une durée
 * maximale plus courte — 150 trimestres avant 1944, puis 152, 154, 156, 158
 * et 160. La table ne répond que là ; ailleurs c'est la durée requise qui
 * fait office, comme le droit le veut depuis 1949.
 *
 * @returns {[number, number|null]} durée de proratisation, et fiabilité.
 */
export function dureeProratisation(moteur, periode, carriere, requis) {
  // La durée que la période écrit : la retraite forfaitaire des exploitants
  // agricoles de 1981 à 1989 (vingt-cinq ans, puis la transition de 1986).
  // Écrite au-delà de la durée requise, elle la passe : la SEITA paie des
  // annuités jusqu'aux trois quarts du traitement, quarante et une et deux tiers.
  const ecrite = periode.duree_proratisation_trimestres ?? null;
  if (ecrite !== null) {
    const auDela = ecrite > (periode.duree_requise_trimestres ?? ecrite);
    return [auDela ? ecrite : Math.min(ecrite, requis), null];
  }
  // La table est celle du CODE DE LA SÉCURITÉ SOCIALE, et la fiche dit qui la
  // suit : le régime général et les régimes alignés. La fonction publique et
  // les régimes spéciaux ont la leur, calendaire (article L. 13 du code des
  // pensions) ; elle n'est pas modélisée, et leur durée requise y fait office.
  if (!periode.duree_proratisation_par_generation) {
    return [requis, null];
  }
  const parGeneration = moteur.dureesProratisation.trimestres(carriere.generation);
  if (parGeneration === null) {
    return [requis, null];
  }
  // Elle ne dépasse jamais la durée requise : les périodes anciennes, dont la
  // durée maximale est plus courte que 150 trimestres, gardent la leur.
  return [Math.min(parGeneration[0], requis), parGeneration[1]];
}

/**
 * Décote opposable : coefficient, âge d'annulation, fiabilité.
 *
 * La FONCTION PUBLIQUE n'a pas la décote du régime général. L'article L. 14
 * du code des pensions lui donne la sienne, montée en charge de 2006 à 2020,
 * et surtout un âge d'annulation qui n'est pas un âge en propre : c'est la
 * LIMITE D'ÂGE du grade, diminuée d'un nombre de trimestres décroissant. Un
 * sédentaire dont le droit s'ouvre en 2012 voit sa décote s'annuler à
 * 63 ans, pas à 67 — et chaque trimestre manquant lui coûte 0,875 %, pas
 * 1,25 %.
 *
 * Les barèmes en table se lisent à l'ANNÉE D'OUVERTURE DU DROIT, pas à
 * celle de la liquidation : « Année au cours de laquelle sont réunies les
 * conditions mentionnées au I et au II de l'article L. 24 », titre le III
 * de l'article 66 de la loi du 21 août 2003, et les décrets de 2008 des
 * régimes spéciaux visent de même « les personnes remplissant les
 * conditions ». Voir `anneeOuvertureDesDroits`.
 *
 * @returns {[number|null, number, number|null]} coefficient, âge, fiabilité.
 */
/**
 * La ligne du barème de décote en table qui vaut pour cet assuré — portage de
 * `millesime_du_bareme`. La fonction publique la lit à l'année civile où les
 * conditions sont réunies ; les régimes spéciaux, dont les marches tombent au
 * 1er juillet, au mois : un droit ouvert de juillet à décembre lit la ligne de
 * l'année qui suit.
 */
export function millesimeDuBareme(moteur, periode, carriere, anneeLiquidation) {
  if (!BAREMES_REGIMES_SPECIAUX.has(periode.bareme_decote)) {
    return ouvrir.anneeOuvertureDesDroits(moteur, periode, carriere, anneeLiquidation);
  }
  const ouverture = DateMois.depuisRang(ouvrir.moisOuvertureDesDroits(moteur, periode, carriere));
  return ouverture.annee + (ouverture.mois >= 7 ? 1 : 0);
}

/** La surcote des régimes spéciaux ne compte que les trimestres d'après le 1er juillet 2008. */
const SURCOTE_REGIMES_SPECIAUX_DEPUIS = new DateMois(2008, 7);

/** La fiche des régimes dont la surcote ne lit pas les bonifications de services. */
export const FICHE_SURCOTE_SANS_BONIFICATIONS = "surcote_sans_bonifications";

/**
 * Les trimestres de bonifications de services que la surcote de ce régime écarte de
 * la durée d'assurance, « quel que soit le régime de retraite de base au titre duquel
 * elles ont été acquises », à la date d'effet de la pension. Aucun pour qui avait, ces
 * bonifications comprises, l'âge et la durée de la surcote au jour que la fiche donne
 * au régime : la règle d'avant lui reste (loi n° 2011-1906, article 86, V).
 */
function bonificationsHorsSurcote(moteur, periode, code, carriere, durees, membres, trimestres,
  requis, ageSurcote) {
  const regle = moteur.fichesDatees.version(FICHE_SURCOTE_SANS_BONIFICATIONS,
    dateDEffet(carriere) ?? ouvrir.SANS_DATE_D_EFFET).parametres.regimes[code];
  const bonifications = regle === undefined ? 0 : durees.dureeHorsSurcote(membres);
  const limite = regle?.conditions_reunies_au_plus_tard;
  if (bonifications > 0 && limite !== undefined) {
    // L'âge vient au jour de l'anniversaire, la durée au dernier jour de son dernier mois.
    const jours = (mois, jour) => mois.rang * 31 + jour;
    const dernier = jours(chrono.moisDe(limite), Number(limite.slice(8)));
    const duree = moisDeLaDureeRequise(periode, carriere, trimestres, requis, durees.ajoutes);
    if (jours(carriere.moisDeLAnniversaire(ageSurcote), carriere.jour_naissance ?? 1) <= dernier
        && duree !== null && jours(duree.plusMois(-1), 31) <= dernier) {
      return 0;
    }
  }
  return bonifications;
}

/**
 * Les trimestres de surcote des régimes spéciaux réformés en 2008 — portage de
 * `trimestres_de_surcote_regimes_speciaux` : rien sous cent soixante
 * trimestres, et seuls ceux « cotisés et effectués après le 1er juillet
 * 2008, au-delà de l'âge » et en sus de la durée requise. Les services se
 * comptent « pour leur durée » (le III de chaque article), au mois, et seuls
 * les « trimestres entiers » du total comptent (`trimestresCotisesAuMois`) :
 * l'année du départ n'est pas réduite à ses trimestres civils entiers.
 * `trimestres` est la durée d'assurance, sa fraction de trimestre comprise ;
 * `auJour`, les lignes non cotisées qu'elle compte au jour
 * (`lignesSansCotisationAuJour`).
 */
export function trimestresDeSurcoteRegimesSpeciaux(carriere, trimestres, requis, ageSurcote,
  auJour = null) {
  if (trimestres + 1e-9 < 160) {
    return 0;
  }
  let debut = carriere.dateDeLAge(ageSurcote);
  if (debut.rang < SURCOTE_REGIMES_SPECIAUX_DEPUIS.rang) {
    debut = SURCOTE_REGIMES_SPECIAUX_DEPUIS;
  }
  const fin = carriere.dateLiquidation;
  const enSus = Math.max(0, trimestres - requis);
  const cotises = cotisesParmiLesDerniers(enSus, debut, fin, dureeAuMois(carriere, auJour));
  // Dans les rédactions de 2008, « Le nombre de trimestres correspondant est
  // arrondi à l'entier supérieur » ; dans celles de 2009, « les trimestres
  // entiers cotisés », mais des seuls trimestres « cotisés et effectués à
  // compter du 1er janvier 2009 » (SNCF, décret n° 2008-639, article 13, II,
  // LEGIARTI000019108313 puis LEGIARTI000020085562, et décret n° 2008-1514,
  // article 2, II, 2°, LEGIARTI000020076280 ; les autres règlements de même) :
  // la pension du 1er janvier 2009, dont le dernier mois de services est
  // décembre 2008, arrondit encore, comme au code des pensions
  // (`coefficientSurcoteDatee`).
  const arrondir = fin.rang - 1 < SURCOTE_AU_TAUX_DE_2009_DEPUIS.rang
    ? (nombre) => Math.ceil(nombre - 1e-9) : (nombre) => Math.floor(nombre + 1e-9);
  return Math.max(0, Math.min(arrondir(enSus), arrondir(cotises)));
}

/**
 * Les trimestres cotisés parmi les `enSus` derniers de la durée d'assurance
 * avant `fin`, depuis `debut` au plus tôt. Un trimestre est en sus de la durée
 * requise s'il est fait « postérieurement au jour où l'intéressé a totalisé »
 * cette durée (SNCF, réponse à la question écrite n° 05594, Journal officiel
 * du Sénat du 4 février 2010) : les années se remontent depuis `fin`, et les
 * mois que la carrière valide sans cotiser — le chômage, par exemple —
 * tiennent leur place dans la durée sans donner de surcote. Un mois qui porte
 * un métier cotisé et une période sans cotisation est cotisé. L'année où la
 * durée requise est atteinte donne ses trimestres au prorata : la carrière ne
 * dit pas lesquels de ses mois sont cotisés. `dureeEntre` rend, d'une part
 * d'année, les trimestres cotisés et les trimestres validés (`dureeAuMois`).
 */
function cotisesParmiLesDerniers(enSus, debut, fin, dureeEntre) {
  let reste = enSus;
  let cotises = 0.0;
  for (let haut = fin; haut.rang > debut.rang && reste > 1e-9;) {
    const { annee } = haut.plusMois(-1);
    const janvier = new DateMois(annee, 1);
    const bas = janvier.rang > debut.rang ? janvier : debut;
    const [siens, valides] = dureeEntre(annee, bas, haut);
    if (valides > 0) {
      const part = Math.min(1.0, reste / valides);
      cotises += part * siens;
      reste -= part * valides;
    }
    haut = bas;
  }
  return cotises;
}

/**
 * Les régimes dont la surcote compte ses trimestres parmi les derniers, ceux
 * qui dépassent la durée requise (`cotisesParmiLesDerniers`) : les régimes
 * spéciaux réformés en 2008 et la Banque de France.
 */
export function surcoteParmiLesDerniers(periode) {
  return BAREMES_REGIMES_SPECIAUX.has(periode.bareme_decote)
    || periode.surcote_bareme === "banque_de_france";
}

/**
 * La durée d'assurance « comptée pour sa durée », trois mois au trimestre, des
 * régimes spéciaux, du code des pensions et de l'Ircantec (« un trimestre
 * équivaut à une période de 90 jours ») : les mois cotisés
 * (`trimestresCotisesAuMois`), et ceux des lignes sans cotisation, au jour pour
 * celles de `auJour`, aux trimestres validés pour les autres.
 */
function dureeAuMois(carriere, auJour = null) {
  return (annee, bas, haut) => {
    const siens = trimestresCotisesAuMois(carriere, bas, haut);
    const [mois, couverts] = moisDeLAnneeEntre(carriere, annee, bas, haut);
    let sansCotiser = 0.0;
    for (const ligne of carriere.lignesDe(annee)) {
      if (auJour?.has(ligne) && couverts > 0) {
        sansCotiser += joursDeLaLigne(carriere, ligne) / JOURS_PAR_TRIMESTRE * couverts / mois;
      } else if (!ligne.cotise) {
        sansCotiser += trimestresDesLignesEntre(carriere, [ligne], bas, haut);
      }
    }
    return [siens, Math.min((haut.rang - bas.rang) / 3.0, siens + sansCotiser)];
  };
}

/**
 * La part des services de l'année, à ces régimes, « durant laquelle l'intéressé était atteint »
 * de son incapacité (R. 33 bis) : l'année de la reconnaissance, ceux de ce mois et d'après.
 */
function partEnSituationDeHandicap({ carriere, coordination }, membres, annee) {
  if (!invalidite.anneeEnSituationDeHandicap(carriere, annee)) {
    return 0;
  }
  const lignes = carriere.lignes.filter((ligne, i) => ligne.annee === annee
    && coordination.regimes[i].some((code) => membres.includes(code)));
  const [mois, atteint] = moisDeLAnneeEntre(carriere, annee,
    carriere.incapacitePermanente.debut, new DateMois(annee + 1, 1), lignes);
  return mois > 0 ? atteint / mois : 0;
}

/**
 * Les lignes sans cotisation que la durée d'assurance des régimes spéciaux
 * compte au jour, comme `compter` : le chômage et les congés de leurs agents,
 * même au-delà des trimestres qu'ils valident ; pas l'année sans activité.
 */
export function lignesSansCotisationAuJour({ carriere, coordination, durees }) {
  const codes = durees.decompteSpecial === null ? [] : durees.decompteSpecial.parametres.regimes;
  return new Set(carriere.lignes.filter((ligne, i) => !ligne.cotise
    && !(ligne.type_periode === "sans_activite" && carriere.trimestresRetenus(ligne) <= 0)
    && coordination.regimes[i].some((code) => codes.includes(code))));
}

/** Le premier mois des trimestres que la surcote des fonctionnaires majore de 1,25 %. */
const SURCOTE_AU_TAUX_DE_2009_DEPUIS = new DateMois(2009, 1);

/**
 * Le coefficient de majoration des régimes spéciaux réformés en 2008 —
 * portage de `coefficient_surcote_regimes_speciaux` : les trimestres de
 * `trimestresDeSurcoteRegimesSpeciaux`, ceux de 2009 et après au taux de la
 * période, ceux de 2008 au taux que le barème de la fonction publique donne à
 * leur date, dans la limite de trimestres que la période porte, ceux de 2009
 * d'abord.
 */
export function coefficientSurcoteRegimesSpeciaux(moteur, periode, carriere, trimestres, requis,
  ageSurcote, auJour = null) {
  const comptes = trimestresDeSurcoteRegimesSpeciaux(carriere, trimestres, requis, ageSurcote,
    auJour);
  if (comptes <= 0) {
    return 1.0;
  }
  let debut = carriere.dateDeLAge(ageSurcote);
  if (debut.rang < SURCOTE_AU_TAUX_DE_2009_DEPUIS.rang) {
    debut = SURCOTE_AU_TAUX_DE_2009_DEPUIS;
  }
  const apres = cotisesParmiLesDerniers(Math.max(0, trimestres - requis), debut,
    carriere.dateLiquidation, dureeAuMois(carriere, auJour));
  const maximum = periode.surcote_trimestres_maximum ?? null;
  const depuis2009 = Math.min(comptes, Math.floor(apres + 1e-9));
  const auTauxDe2009 = maximum === null ? depuis2009 : Math.min(depuis2009, maximum);
  let de2008 = comptes - depuis2009;
  if (maximum !== null) {
    de2008 = Math.min(de2008, maximum - auTauxDe2009);
  }
  let coefficient = 1.0 + periode.surcote_par_trimestre * auTauxDe2009;
  if (de2008 > 0) {
    // Les derniers trimestres de 2008, dans l'ordre : octobre, et juillet avant lui.
    const dates = [];
    for (let rang = de2008 - 1; rang >= 0; rang -= 1) {
      dates.push([SURCOTE_AU_TAUX_DE_2009_DEPUIS.plusMois(-3 * (rang + 1)), false]);
    }
    coefficient += moteur.surcoteBaremes.coefficient("fonction_publique", dates)[0] - 1.0;
  }
  return coefficient;
}

/**
 * Le plus grand décompte de la décote par la durée, aux régimes spéciaux —
 * portage de `borne_de_la_duree` : la durée que le 2° oppose moins 150, moins
 * les trimestres cotisés depuis l'ouverture du droit, au mois près.
 */
export function borneDeLaDuree(moteur, periode, carriere, cible) {
  const ouverture = carriere.dateDeLAge(ouvrir.ageMinimum(moteur, periode, carriere));
  const fin = carriere.dateLiquidation;
  // Les trimestres « cotisés et effectués au-delà de l'âge auquel le droit à
  // pension est ouvert », au mois, comme la durée d'assurance qui « totalise
  // la durée des services » (SNCF, décret n° 2008-639, article 13, I et III),
  // et non au prorata des trimestres civils de chaque année.
  const apres = ouverture.rang < fin.rang ? trimestresCotisesAuMois(carriere, ouverture, fin) : 0.0;
  return Math.max(0, cible - 150 - Math.floor(apres + 1e-9));
}

/**
 * La décote que le règlement de la Banque de France oppose à cet agent : le
 * taux de l'article 70 (`ouvrir.minorationBanqueDeFrance`), et l'âge où il
 * s'annule, qui est l'âge du taux plein du régime (`ouvrir.ageTauxPlein`).
 * Sans ligne — « Sans objet » —, aucune décote.
 *
 * @returns {[number|null, number, number|null]} coefficient, âge, fiabilité.
 */
export function decoteBanqueDeFrance(moteur, periode, carriere, anneeLiquidation) {
  const [coefficient] = ouvrir.minorationBanqueDeFrance(
    moteur, periode, carriere, anneeLiquidation);
  return [coefficient, ouvrir.ageTauxPlein(moteur, periode, carriere), null];
}

/**
 * Les trimestres cotisés entre deux dates, `fin` exclue, comptés en mois : une
 * année qui valide tous les trimestres de ses mois en donne un par trois
 * mois, reliquat compris — le mois isolé d'une dernière année, qui ne valide
 * rien à lui seul, achève le trimestre commencé l'année d'avant ; une année
 * qui en valide moins les répartit sur ses mois (`trimestresDesLignesEntre`).
 * Deux activités de la même année ne comptent pas deux fois les mêmes mois :
 * « Une année civile ne peut compter pour plus de quatre trimestres » (RATP,
 * décret n° 2008-637, article 24, III, 2° ; les autres règlements de même),
 * et une part de l'année, pour plus de trimestres qu'elle n'a de mois.
 */
function trimestresCotisesAuMois(carriere, debut, fin, retenue = null) {
  const parAnnee = new Map();
  for (const ligne of carriere.lignes) {
    if (!ligne.cotise || (retenue !== null && !retenue(ligne))) {
      continue;
    }
    const [mois, couverts] = moisDeLAnneeEntre(carriere, ligne.annee, debut, fin, [ligne]);
    if (couverts <= 0) {
      continue;
    }
    const retenus = carriere.trimestresEcoules(ligne);
    const siens = retenus < Math.floor(mois / 3)
      ? trimestresDesLignesEntre(carriere, [ligne], debut, fin) : couverts / 3.0;
    const [, tous] = moisDeLAnneeEntre(carriere, ligne.annee, debut, fin);
    parAnnee.set(ligne.annee, Math.min(tous / 3.0, (parAnnee.get(ligne.annee) ?? 0.0) + siens));
  }
  let total = 0.0;
  for (const trimestres of parAnnee.values()) {
    total += trimestres;
  }
  return total;
}

/**
 * Le coefficient de la majoration après un âge (fiche datée que nomme la
 * période, `majoration_apres_age_crpcen`) : la version de la date d'effet
 * donne l'âge — par génération quand elle en porte —, le taux par année et
 * son maximum, et la durée qui donne le pourcentage maximum quand ce n'est
 * pas celle de la proratisation ; les trimestres cotisés à la caisse depuis le
 * mois où l'âge est révolu jusqu'à la date d'effet, au mois près, comptent en
 * années entières, ou, au prorata, en trimestres révolus.
 */
export function coefficientMajorationApresAge(moteur, fiche, carriere, code, trimestresRegime,
  proratisation) {
  const effet = dateDEffet(carriere);
  const version = moteur.fichesDatees.versionAuxDates(fiche, { "liquidation.date_effet": effet });
  if (version === null) {
    throw new Error(`${fiche} : aucune version au ${effet}`);
  }
  const parametres = version.parametres;
  // « les assurés qui ont atteint ce maximum » : 70 % en soixantièmes de
  // 1970 à 1977, la durée de proratisation ensuite.
  const duMaximum = parametres.duree_du_maximum_trimestres ?? proratisation;
  if (!(parametres.par_annee > 0) || trimestresRegime + 1e-9 < duMaximum) {
    return 1.0;
  }
  let age = parametres.age;
  for (const generation of parametres.age_par_generation ?? []) {
    if (carriere.annee_naissance >= generation.depuis) {
      age = generation.age;
    }
  }
  const debut = carriere.dateDeLAge(age);
  const fin = carriere.dateLiquidation;
  // Les seules années « de cotisation » à la caisse : qui a quitté le
  // notariat avant l'âge n'en a aucune.
  const aLaCaisse = (ligne) => moteur.affiliations.regimes(ligne.affiliation, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee)).includes(code);
  const trimestres = debut.rang < fin.rang
    ? Math.floor(trimestresCotisesAuMois(carriere, debut, fin, aLaCaisse) + 1e-9) : 0;
  const annees = parametres.annees_entieres ? Math.floor(trimestres / 4) : trimestres / 4;
  return 1.0 + Math.min(parametres.maximum, parametres.par_annee * annees);
}

/** La fiche de la surcote propre à la Banque de France (article 33 de son règlement). */
export const FICHE_SURCOTE_BANQUE_DE_FRANCE = "surcote_banque_de_france";

/**
 * Le coefficient de majoration que le règlement de la Banque de France donne
 * à cet agent (fiche `surcote_banque_de_france`) : la date d'effet choisit la
 * version, qui porte un taux par date de trimestre et, tant que le texte
 * l'écrit, une limite de trimestres. Comptent les « trimestres entiers
 * cotisés » depuis le mois où l'âge est révolu, au plus tôt la première date de
 * la table, parmi les `enSus` derniers, ceux qui dépassent la durée requise
 * (`cotisesParmiLesDerniers`) ; les plus récents sont servis d'abord, chacun
 * au taux de sa date. Pour les services d'avant `trimestres_entiers_depuis`, la
 * durée qui les donne « est arrondi[e] à l'entier supérieur » (article 15).
 */
export function coefficientSurcoteBanqueDeFrance(moteur, carriere, enSus, ageSurcote,
  anneeLiquidation, auJour = null) {
  const effet = dateDEffet(carriere) ?? `${String(anneeLiquidation).padStart(4, "0")}-01-01`;
  const version = moteur.fichesDatees.versionAuxDates(
    FICHE_SURCOTE_BANQUE_DE_FRANCE, { "liquidation.date_effet": effet });
  if (version === null) {
    throw new Error(`${FICHE_SURCOTE_BANQUE_DE_FRANCE} : aucune version au ${effet}`);
  }
  const parametres = version.parametres;
  const maximum = parametres.trimestres_maximum ?? Infinity;
  const duree = dureeAuMois(carriere, auJour);
  const age = carriere.dateDeLAge(ageSurcote);
  const fin = carriere.dateLiquidation;
  const moisDe = (jour) => new DateMois(Number(jour.slice(0, 4)), Number(jour.slice(5, 7)));
  const entiersDepuis = parametres.trimestres_entiers_depuis ?? null;
  const derniers = entiersDepuis !== null && fin.rang <= moisDe(entiersDepuis).rang
    ? auTrimestreSuperieur(enSus) : enSus;
  let coefficient = 1.0;
  let servis = 0;
  for (const ligne of [...(parametres.taux ?? [])].reverse()) {
    const depuis = moisDe(ligne.depuis);
    const debut = age.rang < depuis.rang ? depuis : age;
    const cumul = Math.min(
      maximum, Math.floor(cotisesParmiLesDerniers(derniers, debut, fin, duree) + 1e-9));
    if (cumul > servis) {
      coefficient += (cumul - servis) * ligne.taux;
      servis = cumul;
    }
  }
  return coefficient;
}

export function decoteOpposable(moteur, periode, carriere, anneeLiquidation) {
  if (periode.bareme_decote === "banque_de_france") {
    return decoteBanqueDeFrance(moteur, periode, carriere, anneeLiquidation);
  }
  const ageAnnulation = ouvrir.ageTauxPlein(moteur, periode, carriere);
  if (BAREMES_DECOTE_EN_TABLE.has(periode.bareme_decote)) {
    const table = periode.bareme_decote !== "fonction_publique"
      ? moteur.decoteRegimesSpeciaux
      : periode.regime === "fspoeie"
        ? moteur.decoteOuvriersEtat
        : moteur.decoteFonctionPublique;
    const parametres = table.parametres(
      millesimeDuBareme(moteur, periode, carriere, anneeLiquidation),
    );
    if (parametres === null || parametres === undefined) {
      return [null, ageAnnulation, null];
    }
    const [trimestresAvant, coefficient, fiabilite] = parametres;
    if (periode.bareme_decote === "regimes_speciaux_age_fixe") {
      // Les catégories d'âge atypique — artistes du ballet, musiciens de
      // l'orchestre — n'ont pas l'âge de référence de droit commun : le V de
      // l'article 14 leur donne leur âge d'ouverture majoré de quatre
      // trimestres de juillet 2010 à juin 2011, six l'année suivante, huit
      // ensuite — les vingt trimestres de la réforme moins la diminution de la
      // table, bornés à l'âge que la fiche porte.
      const ouverture = ouvrir.ageOuverture(moteur, periode, carriere);
      return [
        coefficient,
        Math.min(ageAnnulation, ouverture + (20 - trimestresAvant) / 4.0),
        fiabilite,
      ];
    }
    const age = ageAnnulation - trimestresAvant / 4.0;
    const parent = periode.bareme_decote === "fonction_publique"
      ? ageDuParentSedentaire(moteur, periode, carriere)
      : null;
    return [coefficient, parent === null ? age : Math.min(age, parent), fiabilite];
  }
  if (periode.decote_par_trimestre === null) {
    return [null, ageAnnulation, null];
  }
  if (periode.age_table) {
    // Le taux que le règlement de la section écrit pour la génération,
    // quand il en écrit un : la CARCDSF de 2011 à 2023.
    const propre = moteur.agesRegimes.decote(periode.age_table, carriere.generation);
    if (propre !== null) {
      return [propre[0], ageAnnulation, propre[1]];
    }
  }
  if (periode.decote_par_generation) {
    const parGeneration = moteur.coefficientsMinoration.coefficient(
      carriere.annee_naissance,
    );
    if (parGeneration !== null) {
      return [parGeneration[0], ageAnnulation, parGeneration[1]];
    }
  }
  return [periode.decote_par_trimestre, ageAnnulation, null];
}

/**
 * La borne de l'âge d'annulation de la décote du fonctionnaire parent de trois
 * enfants (loi n° 2010-1330, article 28, III : « dont la limite d'âge était
 * fixée à soixante-cinq ans », l'âge « ne peut être supérieur à soixante-cinq
 * ans ») : le sédentaire seul — ni l'emploi classé en catégorie active dont il
 * a les services, ni le militaire —, quand il en remplit les conditions
 * (`categories.ageDuFonctionnaireParentDeTroisEnfants`) ; `null` sinon. Voir
 * `_age_du_parent_sedentaire` du Python.
 */
function ageDuParentSedentaire(moteur, periode, carriere) {
  const age = categories.ageDuFonctionnaireParentDeTroisEnfants(moteur, periode.regime, carriere);
  if (age === null || ouvrir.derogationActive(moteur, periode, carriere) !== null
      || ouvrir.droitMilitaire(moteur, periode, carriere) !== null) {
    return null;
  }
  return age;
}

/** Trimestres retranchés à la durée requise pour compter la décote. */
/** L'ordonnance n° 82-270 du 26 mars 1982 entre en vigueur le 1er avril 1983
 * (article 9) : jusqu'au 31 mars, le taux dépend de l'âge seul. */
const ORDONNANCE_DU_26_MARS_1982 = new DateMois(1983, 4);

/**
 * Avant le 1er avril 1983, les trimestres qui séparent la liquidation du taux
 * plein : négatifs en deçà, la décote ; positifs au-delà, la majoration
 * d'ajournement, que le moteur arrêtait au taux plein. « Le taux de 50 %
 * augmente, sans limitation, de 2,5 % par trimestre d'âge après 65 ans »
 * (circulaire Cnav n° 22/83). Avant 1951, des années d'assurance accomplies
 * après l'âge d'ouverture, et non d'âge (ordonnance du 19 octobre 1945,
 * article 63).
 */
export function ecartAuTauxPlein(moteur, periode, carriere, ageLiquidation, ageAnnulation) {
  if (periode.ajournement_par_annee_d_assurance) {
    const ageOuverture = ouvrir.ageOuverture(moteur, periode, carriere);
    const annees = Math.floor(
      trimestresCotisesApres(carriere, ageOuverture, carriere.anneeLiquidation) / 4,
    );
    return 4 * annees - Math.round((ageAnnulation - ageOuverture) * 4);
  }
  if (ageLiquidation >= ageAnnulation) {
    return Math.floor((ageLiquidation - ageAnnulation + 1e-9) * 4);
  }
  return -auTrimestreSuperieur((ageAnnulation - ageLiquidation) * 4);
}

/**
 * Les régimes éteints dont les trimestres comptent à la durée du régime qui
 * liquide, celle qui proratise sa pension : la fiche du régime éteint nomme
 * ceux qui les reprennent (`duree_reprise_par`). Les assurances sociales de
 * 1930 à 1944 le sont par le régime général (R. 351-9 CSS, « du 1er juillet
 * 1930 » ; avant 1985, article 71 du décret n° 45-0179) et par celui des
 * salariés agricoles (décret n° 50-1225, article 58). Quand la carrière
 * liquide plusieurs de ces régimes, un seul les reprend, celui où l'assuré
 * est entré le premier : les mêmes trimestres ne proratisent pas deux
 * pensions.
 */
export function regimesRepris(moteur, membres, codes, durees) {
  const assurance = durees.parAnnee.assurance;
  const entree = (code) => Math.min(...(assurance.get(code) ?? new Map()).keys());
  const repris = [];
  for (const eteint of assurance.keys()) {
    const repreneurs = (moteur.catalogue.obtenir(eteint).duree_reprise_par ?? [])
      .filter((code) => codes.includes(code));
    if (repreneurs.length === 0 || membres.includes(eteint)) {
      continue;
    }
    const premier = repreneurs.reduce(
      (retenu, code) => (entree(code) < entree(retenu) ? code : retenu));
    if (membres.includes(premier)) {
      repris.push(eteint);
    }
  }
  return repris;
}

/**
 * Le taux de soixante-cinq ans, avant 1983, aux femmes de trente-sept ans et
 * demi d'assurance « dans le régime général ou dans ce régime et celui des
 * salariés agricoles » : dès soixante-trois ans en 1978, dès soixante ans
 * ensuite (décret n° 45-0179, article 70-2 ; décret n° 51-727, article 1er
 * bis). La durée est celle des régimes que la période nomme.
 */
export function tauxPleinDesFemmes(periode, carriere, cumulPlafonne, ageLiquidation) {
  if (periode.age_taux_plein_femmes == null || carriere.sexe !== "F"
      || ageLiquidation < periode.age_taux_plein_femmes - 1e-9) {
    return false;
  }
  return cumulPlafonne("assurance", periode.duree_taux_plein_femmes_regimes ?? [])
    >= (periode.duree_taux_plein_femmes_trimestres ?? 0);
}

/**
 * Le taux que garde qui avait passé soixante-cinq ans au 1er avril 1983 : la
 * pension ne peut être inférieure à « celle qu'elle aurait atteint si la
 * liquidation en était intervenue avant le 1er avril 1983, compte tenu de
 * l'âge atteint à cette date » (ordonnance n° 82-270, article 11). Le taux et
 * le coefficient de la période de 1982, quand elle croissait avec l'âge, et
 * les trimestres que l'âge a accomplis le 31 mars 1983 ; né en mars 1917,
 * « Coefficient acquis au 31-3-83 : 55 % » (circulaire Cnav n° 22/83).
 */
export function tauxAcquisAu31Mars1983(moteur, periode, carriere) {
  // L'âge en mois révolus au 31 mars 1983, dernier jour d'un mois : les mois
  // écoulés depuis le mois de naissance, moins un, quel que soit le jour.
  const mois = ORDONNANCE_DU_26_MARS_1982.rang - carriere.dateNaissance.rang - 1;
  if (carriere.dateLiquidation.rang < ORDONNANCE_DU_26_MARS_1982.rang || mois < 12 * 60) {
    return null;
  }
  // La règle en vigueur au dernier mois d'avant l'ordonnance, celui de mars 1983.
  const annee = ORDONNANCE_DU_26_MARS_1982.annee - 1;
  const ancienne = moteur.catalogue.obtenir(periode.regime)
    .aLaDate(premierDuMois(ORDONNANCE_DU_26_MARS_1982.plusMois(-1)));
  if (!ancienne || !ancienne.majoration_d_ajournement) {
    return null;
  }
  const [coefficient, ageAnnulation] = decoteOpposable(moteur, ancienne, carriere, annee);
  if (!coefficient) {
    return null;
  }
  const ecoules = Math.floor((mois / 12.0 - ageAnnulation + 1e-9) * 4);
  if (ecoules <= 0) {
    return null;
  }
  return (ancienne.taux_plein || 0.5) * (1.0 + coefficient * ecoules);
}

/**
 * Le maximum que la pension de `code` ne peut passer avant ce que le taux gagne
 * au-delà du taux plein, et la fiabilité de sa version ; `null` sans maximum :
 * la part du plafond de l'année de la date d'effet que la fiche
 * `pension_maximale_regime_general` fixe. Voir `liquider.pension_maximale`.
 */
export function pensionMaximale(moteur, code, carriere) {
  const dateEffet = dateDEffet(carriere);
  return dateEffet === null ? null
    : maximumDesPensions(moteur, code, dateEffet, carriere.anneeLiquidation);
}

/**
 * Le maximum des pensions de `code` que la version de `dateEffet` fixe, au
 * plafond de la Sécurité sociale de `annee`, et la fiabilité de sa version ;
 * `null` sans maximum. La réversion du régime général le lit à sa date
 * d'effet, aux euros de l'année de ses montants. Voir
 * `liquider.maximum_des_pensions`.
 */
export function maximumDesPensions(moteur, code, dateEffet, annee) {
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_PENSION_MAXIMALE, dateEffet);
  if (!regle || !regle.existe || !regle.regimes.includes(code)) {
    return null;
  }
  let pourcentage = null;
  for (const [debut, valeur] of regle.pourcentages) {
    if (String(debut) <= dateEffet) {
      pourcentage = Number(valeur);
    }
  }
  if (pourcentage === null) {
    return null;
  }
  const plafond = moteur.macro.plafond_securite_sociale.valeur(annee);
  // Un régime borné sur la foi d'un autre texte que le sien a sa fiabilité.
  const fiabilite = (regle.fiabilite_par_regime || {})[code] ?? regle.fiabilite;
  return [pourcentage * plafond, fiabiliteDepuisTexte(fiabilite)];
}

/**
 * La pension au taux acquis au 31 mars 1983 passe-t-elle celle de la règle
 * nouvelle ? Les deux en « taux × trimestres », chacune ramenée à son maximum
 * (circulaire n° 22/83, point 313). Voir `liquider.taux_acquis_l_emporte`.
 */
export function tauxAcquisLEmporte(acquis, trimestres, taux, majores,
                                   maximumEnTrimestres, tauxPlein, coefficient) {
  let ancienne = acquis * trimestres;
  let nouvelle = taux * majores;
  if (maximumEnTrimestres !== null) {
    ancienne = Math.min(ancienne, maximumEnTrimestres * acquis / tauxPlein);
    nouvelle = Math.min(nouvelle, maximumEnTrimestres * coefficient);
  }
  return ancienne > nouvelle;
}

/**
 * Les trimestres entiers écoulés entre l'âge du taux plein et la date d'effet :
 * du premier mois où l'âge est révolu — celui qui suit l'anniversaire, ou
 * celui-ci pour qui est né un 1er (circulaires Cnav n° 8/89 et n° 2004/20,
 * point 12). Voir `liquider.trimestres_d_ajournement`.
 */
export function trimestresDAjournement(carriere, ageTauxPlein) {
  const debut = carriere.dateDeLAge(ageTauxPlein);
  return Math.max(0, Math.floor((carriere.dateLiquidation.rang - debut.rang) / 3));
}

/**
 * La durée du régime, majorée de 2,5 % par trimestre d'ajournement au-delà de
 * l'âge du taux plein, pour qui n'a pas la durée (décret n° 45-0179, article
 * 70-6, puis R. 351-7 ; décret n° 50-1225, article 55-6) ; depuis 2004, la
 * durée de tous les régimes de base ouvre et borne la majoration, et un régime
 * aligné liquidé à part ne reçoit que sa part (L. 351-6, R. 173-4-2) ; les
 * années d'avant 1973 des artisans et commerçants comptent sous la limite sans
 * être majorées (D. 634-5). Voir `liquider.duree_majoree_apres_taux_plein`.
 */
export function dureeMajoreeApresTauxPlein(moteur, periode, carriere, durees, membres,
                                           trimestresRegime, proratisation, ageAnnulation) {
  if (!periode.duree_majoree_apres_taux_plein || ageAnnulation === null
      || ageAnnulation === undefined) {
    return trimestresRegime;
  }
  const ajournement = trimestresDAjournement(carriere, ageAnnulation);
  const limite = proratisation;
  if (ajournement <= 0 || trimestresRegime >= limite) {
    return trimestresRegime;
  }
  const dureesDeBase = new Map();
  for (const [code, nombre] of durees.trimestresParRegime) {
    if (moteur.catalogue.contient(code) && nombre > 0
        && ["base", "integre"].includes(moteur.catalogue.obtenir(code).etage)) {
      dureesDeBase.set(code, nombre);
    }
  }
  let horsRegime = carriere.trimestresDuTabac;
  for (const [code, nombre] of dureesDeBase) {
    if (!membres.includes(code)) {
      horsRegime += nombre;
    }
  }
  if (periode.duree_majoree_tous_regimes && trimestresRegime + horsRegime >= limite) {
    return trimestresRegime;
  }
  // 2,5 %, c'est un quarantième : le calcul en entiers évite que 140 × 1,05
  // ne s'arrondisse à 148.
  let majores = Math.min(Math.ceil((trimestresRegime * (40 + ajournement)) / 40), limite);
  let anterieures = 0;
  for (const code of regimesQuiBornentLaDureeMajoree(moteur, carriere, membres)) {
    anterieures += durees.trimestresParRegime.get(code) ?? 0;
  }
  majores = Math.min(majores, Math.max(trimestresRegime, limite - anterieures));
  if (periode.duree_majoree_tous_regimes) {
    const alignes = [...dureesDeBase].filter(([code]) => coordonner.REGIMES_ALIGNES.has(code));
    if (alignes.some(([code]) => !membres.includes(code)) && majores + horsRegime > limite) {
      let totalAlignes = trimestresRegime;
      for (const [code, nombre] of alignes) {
        if (!membres.includes(code)) {
          totalAlignes += nombre;
        }
      }
      const numerateur = (limite - totalAlignes) * trimestresRegime;
      const part = Math.floor((2 * numerateur + totalAlignes) / (2 * totalAlignes));
      majores = Math.min(majores, trimestresRegime + Math.max(0, part));
    }
  }
  return majores;
}

/**
 * Les régimes que nomme `duree_majoree_bornee_avec` dans la période de
 * liquidation de chacun des membres. Voir
 * `liquider.regimes_qui_bornent_la_duree_majoree`.
 */
export function regimesQuiBornentLaDureeMajoree(moteur, carriere, membres) {
  const codes = new Set();
  for (const membre of membres) {
    const periode = periodeDeLiquidation(moteur.catalogue.obtenir(membre),
      carriere.dateLiquidation);
    for (const code of periode?.duree_majoree_bornee_avec ?? []) {
      codes.add(code);
    }
  }
  return [...codes].sort();
}

/**
 * Les régimes que nomment `pension_bornee_au_minimum_avec` et
 * `pension_bornee_au_minimum_entier_avec` dans la période de liquidation de
 * chacun des membres, et si la borne est le minimum entier :
 * `[codes, entier]`. Voir `liquider.regimes_qui_bornent_le_minimum`.
 */
export function regimesQuiBornentLeMinimum(moteur, carriere, membres) {
  const codes = new Set();
  let entier = false;
  for (const membre of membres) {
    const periode = periodeDeLiquidation(moteur.catalogue.obtenir(membre),
      carriere.dateLiquidation);
    for (const code of periode?.pension_bornee_au_minimum_avec ?? []) {
      codes.add(code);
    }
    for (const code of periode?.pension_bornee_au_minimum_entier_avec ?? []) {
      codes.add(code);
      entier = true;
    }
  }
  return [[...codes].sort(), entier];
}

export function retrancheDecote(moteur, periode, carriere) {
  const propre = ouvrir.dureePropre(moteur, periode, carriere);
  return propre === null ? 0 : propre[1];
}

/**
 * La décote des navigants de 2012 à 2021 (fiche `decote_crpn`, version
 * `decote_age_et_duree`) : R. 426-11, II, A du code de l'aviation civile,
 * rédaction du 1er janvier 2012, sous l'article 26, II du décret n° 2011-1500.
 * La pension est à taux plein si l'affilié a l'âge OU les annuités du 1°, ET
 * si la somme de son âge et de ses annuités atteint celle du 2° ; sinon, 5 %
 * « par année manquante » : avant cinquante-cinq ans, le plus grand des deux
 * écarts au 1° ; à cinquante-cinq ans ou plus, l'écart à la somme, « arrondie
 * à la seconde décimale inférieure ». L'âge, les annuités et la somme sont
 * ceux de l'année d'effet de 2012 à 2020, ceux de R. 426-11 en 2021. Les
 * annuités sont celles de la caisse (R. 426-13), l'âge et les écarts comptés
 * en années. Rend les années manquantes, `null` hors de cette version.
 */
const FICHE_DE_LA_DECOTE_DES_NAVIGANTS = "decote_crpn";

export function anneesManquantesDesNavigants(regle, annee, age, annuites) {
  if (regle === null || regle.somme_taux_plein == null) {
    return null;
  }
  const tables = regle.par_annee_d_effet ?? {};
  const ageDuTauxPlein = aLAnneeDEffet(tables.age_taux_plein, annee)
    ?? Number(regle.age_taux_plein);
  const annuitesDuTauxPlein = aLAnneeDEffet(tables.annuites_taux_plein, annee)
    ?? Number(regle.annuites_taux_plein);
  const somme = aLAnneeDEffet(tables.somme_taux_plein, annee) ?? Number(regle.somme_taux_plein);
  const premier = age + 1e-9 >= ageDuTauxPlein || annuites + 1e-9 >= annuitesDuTauxPlein;
  if (premier && age + annuites + 1e-9 >= somme) {
    return 0.0;
  }
  const ecart = age + 1e-9 < Number(regle.age_du_decompte_par_la_somme)
    ? Math.max(ageDuTauxPlein - age, annuitesDuTauxPlein - annuites)
    : somme - age - annuites;
  return Math.max(0.0, Math.floor(ecart * 100 + 1e-6) / 100);
}

function decoteDesNavigants(moteur, periode, carriere, ageLiquidation, annuitesPropres) {
  if (annuitesPropres === null || !REGIMES_DES_NAVIGANTS.includes(periode.regime)) {
    return null;
  }
  const effet = carriere.dateLiquidation;
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_DECOTE_DES_NAVIGANTS, dateDEffet(carriere));
  return anneesManquantesDesNavigants(regle, effet.annee, ageLiquidation, annuitesPropres / 4);
}

/**
 * Le coefficient de minoration de la pension des navigants prise avant
 * cinquante ans (fiche `decote_crpn`, version `minoration_de_1984`) :
 * R. 426-18, rédaction du 1er juillet 1984, « Dans le cas de jouissance
 * anticipée de la pension [...], la pension annuelle [...] est affectée des
 * coefficients de minoration suivants », selon l'« âge atteint par
 * l'intéressé à la date d'entrée en jouissance » : 0,65 à quarante-cinq ans,
 * 0,95 à quarante-neuf. 1 hors de la version, ou à cinquante ans et au-delà.
 */
export function minorationDesNavigants(moteur, periode, carriere, ageLiquidation) {
  if (!REGIMES_DES_NAVIGANTS.includes(periode.regime)) {
    return 1.0;
  }
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_DECOTE_DES_NAVIGANTS, dateDEffet(carriere));
  // La seule version de 1984 porte `annuites_pour_l_anticipation` : celle de
  // 1995, dont l'ouverture n'est pas lue, ne minore rien.
  const lignes = regle?.annuites_pour_l_anticipation == null ? undefined
    : regle.par_annee_d_effet?.coefficient_minoration;
  if (lignes === undefined || lignes.length === 0
      || ageLiquidation + 1e-9 >= Number(regle.age_sans_minoration)) {
    return 1.0;
  }
  const coefficient = aLAnneeDEffet(lignes, Math.floor(ageLiquidation + 1e-9));
  return coefficient ?? 1.0;
}

/** La fiche des deux décotes du militaire (L. 14, II). */
export const FICHE_DE_LA_DECOTE_DES_MILITAIRES = "decote_des_militaires";

/** La valeur d'une table `[[generation, generation_fin exclue, valeur], ...]`. */
function aLaGeneration(lignes, generation) {
  const ligne = (lignes ?? []).find(([debut, fin]) =>
    generation + 1e-9 >= debut && generation + 1e-9 < fin);
  return ligne === undefined ? null : ligne[2];
}

/**
 * La décote des civils (le I de L. 14) quand le II la donne au militaire, ou
 * `null` quand il a celle des militaires : « Les dispositions du I sont
 * applicables aux militaires dont la limite d'âge est supérieure ou égale à
 * cinquante-sept ans lorsqu'ils sont mis à la retraite à compter de l'âge de
 * cinquante-deux ans » (cinquante-cinq et cinquante de 2004 à juin 2011, puis
 * la montée par génération des décrets n° 2011-754 et n° 2011-2103 : fiche
 * `decote_des_militaires`, `par_generation`), l'âge lu à la radiation des
 * cadres, non à l'entrée en jouissance d'une pension différée. La limite est
 * celle du grade détenu à la radiation (fiche `limite_age_militaires`, au grade présumé
 * quand la saisie ne le porte pas) ; l'âge d'annulation, cette limite (L. 14,
 * I, 1°, puis L. 14 bis, 4°), diminuée jusqu'en 2019 des trimestres de la loi
 * n° 2003-775, article 66, III, à l'année où sont réunies les conditions de
 * L. 24 (`millesimeDuBareme`).
 */
export function decoteDesCivilsDuMilitaire(moteur, periode, carriere, militaire, ageLiquidation) {
  const effet = dateDEffet(carriere);
  if (effet === null) {
    return null;
  }
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_DECOTE_DES_MILITAIRES, effet);
  if (regle === null || !regle.existe || regle.par_generation == null) {
    return null;
  }
  const generation = carriere.generation;
  const seuil = aLaGeneration(regle.par_generation.seuil_de_limite_d_age, generation);
  const ageDeMise = aLaGeneration(regle.par_generation.age_de_mise_a_la_retraite, generation);
  // La radiation, quand les services la datent ; la liquidation sinon.
  const radiation = militaire.radiation;
  const jour = radiation === null ? effet
    : `${String(radiation.annee).padStart(4, "0")}-${String(radiation.mois).padStart(2, "0")}-01`;
  const ageDeRadiation = radiation === null ? ageLiquidation : carriere.ageAu(radiation);
  const limite = limiteAge.limiteDuTableau(moteur, carriere, limiteAge.FICHE_DES_MILITAIRES,
    militaire.categorie, jour);
  // Les âges des tables s'écrivent en années à deux décimales (« 51 ans et
  // 2 mois », 51,17) : la comparaison se fait au mois.
  const enMois = (age) => Math.round(age * 12);
  if (seuil === null || ageDeMise === null || limite === null
      || enMois(limite) < enMois(seuil) || enMois(ageDeRadiation) < enMois(ageDeMise)) {
    return null;
  }
  const parametres = moteur.decoteFonctionPublique.parametres(
    millesimeDuBareme(moteur, periode, carriere, carriere.anneeLiquidation));
  const trimestresAvant = parametres == null ? 0 : parametres[0];
  return {
    ageAnnulation: limite - trimestresAvant / 4.0,
    plafond: Number(regle.plafond_du_i),
  };
}

export function trimestresDeDecote(moteur, periode, carriere, trimestres, requis, ageLiquidation,
  ageAnnulation, trimestresPropres = null) {
  // LE MILITAIRE A LA SIENNE, et elle ne compte pas des âges. Le II de
  // l'article L. 14 lui oppose « le nombre de trimestres manquants […] pour
  // atteindre […] la durée de services militaires effectifs nécessaire pour
  // pouvoir bénéficier d'une liquidation de la pension […] augmentée d'une
  // durée de services effectifs de dix trimestres », dans la limite de dix
  // trimestres et non de vingt.
  const militaire = ouvrir.droitMilitaire(moteur, periode, carriere);
  if (militaire !== null) {
    // Arrondi à l'entier supérieur (L. 14, I et II) : la durée d'assurance, au
    // jour, en garde les fractions.
    const manquantsDuree = auTrimestreSuperieur(requis - trimestres);
    const desCivils = decoteDesCivilsDuMilitaire(moteur, periode, carriere, militaire,
      ageLiquidation);
    if (desCivils !== null) {
      const manquantsAge = auTrimestreSuperieur(
        (desCivils.ageAnnulation - ageLiquidation) * 4);
      return Math.max(0, Math.min(manquantsAge, manquantsDuree, desCivils.plafond));
    }
    const manquantsServices = auTrimestreSuperieur(
      militaire.trimestresCible - militaire.trimestresServis);
    return Math.min(manquantsServices, manquantsDuree, TRIMESTRES_DECOTE_MILITAIRE);
  }
  // Arrondi à l'entier supérieur, comme le veut l'article R. 351-27 : les
  // âges d'annulation des générations 1951 à 1954 ne tombent pas sur un
  // trimestre entier, et l'on opposait 13,32 trimestres là où le droit en
  // oppose 14.
  const manquantsAge = auTrimestreSuperieur((ageAnnulation - ageLiquidation) * 4);
  // La SNCF compte la décote par la durée sur une cible abaissée de deux à
  // dix trimestres selon la génération (décret n° 2008-639, article 35, II).
  const cible = requis - retrancheDecote(moteur, periode, carriere);
  // La CRPN depuis 2022 compte la durée seule, l'âge d'annulation ne faisant
  // qu'effacer la décote (R. 6527-22 et R. 6527-23 du code des transports),
  // sur une cible abaissée pour le navigant né avant 1971 qui part à
  // cinquante-cinq ans ou plus (décret n° 2011-1500, article 26, III).
  let trimestresDecote;
  // La CRPN de 2012 à 2021 (`decoteDesNavigants`) : les années manquantes.
  const navigants = decoteDesNavigants(moteur, periode, carriere, ageLiquidation,
    trimestresPropres);
  // La CAFAT depuis 2009 : « le nombre de trimestres séparant l'âge de
  // l'assuré à la date d'entrée en jouissance de la pension et l'âge »
  // de liquidation (délibération n° 458, article 2), l'âge seul, et rien
  // quand la durée « suffisante d'assurance » est réunie (Lp. 100-3) — jamais
  // le plus petit d'un compte par l'âge et d'un compte par la durée.
  const anticipation = ouvrir.anticipationDeLaFiche(moteur, periode, carriere);
  if (anticipation !== null) {
    // Au-delà de la limite de l'article 4, la pension ne s'ouvre pas : le
    // départ refusé n'affiche que l'abattement de la limite.
    trimestresDecote = anticipation.sansAbattement(trimestres, ageLiquidation) ? 0
      : Math.min(
        auTrimestreSuperieur((anticipation.ageDeLiquidation - ageLiquidation) * 4),
        Math.round((anticipation.ageDeLiquidation - anticipation.ageOuverture) * 4),
      );
  } else if (ouvrir.reglesDeLaCps(moteur, periode, carriere)?.abattement_sur_l_age_seul) {
    // La CPS de Polynésie jusqu'en juin 2019 : les trimestres manquant pour
    // soixante ans, que trente-cinq années au régime annulent — jamais le plus
    // petit d'un compte par l'âge et d'un compte par la durée.
    trimestresDecote = (trimestresPropres ?? trimestres) + 1e-9 >= cible ? 0 : manquantsAge;
  } else if (periode.decote_par_la_duree_seule) {
    // Sur les seules annuités de la caisse, « les services valables pour la
    // retraite tels qu'ils sont définis » à R. 426-13, puis R. 6527-28 : les
    // trimestres d'un autre régime n'y entrent pas.
    const duree = trimestresPropres ?? trimestres;
    trimestresDecote = manquantsAge <= 0 ? 0 : Math.max(0, cible - duree);
  } else if (navigants !== null) {
    // Aucune décote à l'âge de R. 426-12, soixante ans (`age_taux_plein`).
    trimestresDecote = manquantsAge <= 0 ? 0 : 4 * navigants;
  } else if (periode.decote_annulee_par_la_duree) {
    // Et les régimes spéciaux bornent ce décompte (`borneDeLaDuree`). Arrondi
    // à l'entier supérieur (L. 14, I) : la durée d'assurance du code des
    // pensions se compte au jour. Celle de la Banque de France s'arrondissait
    // elle-même jusqu'au 8 mai 2012 (article 15 de son règlement).
    const arrondie = periode.bareme_decote === ouvrir.BAREME_BANQUE_DE_FRANCE
      && ouvrir.decoteDeLaBanque(moteur, carriere).duree_a_l_entier_superieur === true;
    let parDuree = auTrimestreSuperieur(
      cible - (arrondie ? auTrimestreSuperieur(trimestres) : trimestres));
    if (BAREMES_REGIMES_SPECIAUX.has(periode.bareme_decote)) {
      parDuree = Math.min(parDuree, borneDeLaDuree(moteur, periode, carriere, cible));
    }
    trimestresDecote = Math.min(parDuree, manquantsAge);
  } else {
    trimestresDecote = manquantsAge;
    if (periode.ajournement_par_annee_d_assurance) {
      // Avant 1951, les années d'assurance accomplies après soixante ans, et
      // non l'âge (`ecartAuTauxPlein`).
      trimestresDecote = Math.max(0, -ecartAuTauxPlein(
        moteur, periode, carriere, ageLiquidation, ageAnnulation,
      ));
    }
  }
  if (trimestresDecote <= 0) {
    return 0.0;
  }
  if (periode.decote_trimestres_maximum !== null) {
    trimestresDecote = Math.min(trimestresDecote, periode.decote_trimestres_maximum);
  }
  return trimestresDecote;
}

/**
 * LA PART DE L'ÂGE dans l'abattement de la CPS de Polynésie depuis juillet 2019,
 * zéro partout ailleurs : elle s'ajoute à celle de la durée. 1 % par trimestre
 * manquant pour l'âge légal, 1,5 % depuis 2020, les fractions comptées entières. À la
 * tranche A, depuis 2020, elle « ne peut excéder 10 %, dans la mesure où la durée
 * d'assurance suffisante est atteinte. Ce plafond est réduit de 0,25 point par
 * trimestre supplémentaire acquis par rapport à l'âge d'ouverture des droits »,
 * cinquante-sept ans (arrêté n° 993 CM du 20 juin 2019, articles 5, 20 et 36).
 */
export function abattementDeLAgeDeLaCps(moteur, periode, carriere, trimestres, requis,
  ageLiquidation) {
  const regle = ouvrir.reglesDeLaCps(moteur, periode, carriere);
  const parTrimestre = regle?.abattement_age_par_trimestre ?? null;
  if (parTrimestre === null) {
    return 0.0;
  }
  const part = parTrimestre * Math.max(
    0, auTrimestreSuperieur((periode.age_ouverture - ageLiquidation) * 4));
  const plafond = regle.abattement_age_plafond_avec_la_duree ?? null;
  if (plafond === null || trimestres + 1e-9 < requis) {
    return part;
  }
  const acquis = Math.max(0, Math.floor((ageLiquidation - regle.age_anticipe) * 4 + 1e-9));
  return Math.min(part, plafond - regle.abattement_age_plafond_reduit_par_trimestre * acquis);
}

/**
 * LA BONIFICATION de la CPS de Polynésie, tranche A, en part du salaire de
 * référence, zéro partout ailleurs : pour chaque trimestre entier d'assurance
 * au-delà de la durée, le quart de la bonification annuelle — 2 %, puis de 1,96 à
 * 1,84 % de 2020 à 2023 —, cinq années au plus (délibération n° 87-11 AT,
 * article 5, puis LP 7 ; arrêté n° 993 CM, article 6). Depuis juillet 2019, à qui
 * liquide à l'âge légal ou après ; avant, à tout âge. `trimestres` : les siens, et
 * depuis 1995 ceux de métropole, comme si elles « avaient été accomplies
 * exclusivement sur son propre territoire », le prorata des siens réduisant ensuite
 * le tout (décret n° 94-1146, article 7).
 */
export function bonificationDeLaCps(moteur, periode, carriere, trimestres, requis,
  ageLiquidation) {
  const regle = ouvrir.reglesDeLaCps(moteur, periode, carriere);
  if (regle === null || !regle.bonification_annuelle
      || (!regle.a_tout_age_avec_la_duree && ageLiquidation + 1e-9 < periode.age_ouverture)) {
    return 0.0;
  }
  return regle.bonification_annuelle / 4 * Math.min(4 * regle.bonification_annees_maximum,
    Math.max(0, Math.floor(trimestres - requis + 1e-9)));
}

/** Valeur de service du point écrite dans la fiche, à l'année demandée.
 *
 * La MSA est seule à publier celle de sa retraite proportionnelle. Une ancre
 * datée suffit : par les prix, ou, sous `valeur_point_suit: pensions`, par
 * les coefficients de L. 161-23-1 depuis son millésime (R. 732-66 depuis
 * 2026, « 4,589 euros au 1er janvier 2025 »).
 */
export function valeurPointFiche(moteur, periode, annee) {
  if (periode.valeur_point_euros === null || periode.valeur_point_euros === undefined) {
    return 0.0;
  }
  const millesime = periode.valeur_point_annee ?? annee;
  if (periode.valeur_point_suit === "pensions" && annee >= millesime) {
    return periode.valeur_point_euros * commeLesPensions(moteur, millesime, annee)[0];
  }
  return periode.valeur_point_euros * moteur.macro.coefficientPrix(
    periode.valeur_point_annee ?? annee, annee,
  );
}

/**
 * Coefficient qui reprend la décote du régime de base — à deux pentes quand
 * la fiche en écrit deux : la CAVP minore de 1,25 % par trimestre jusqu'à
 * 65 ans et de 0,5 % de 65 ans à l'âge du taux plein. Les trimestres d'avant
 * le palier se comptent au premier taux. La carrière longue, quand la période
 * l'écrit (`carriere_longue_minoree_jusqu_au_palier`), ne reçoit que la
 * première pente, comptée de son âge au palier ; celle de la CAVAMAC, un
 * coefficient fixe (`carriere_longue_minoree_de`). Voir le modèle Python.
 */
export function abattementRegimeDeBase(moteur, periode, carriere, trimestres, requis, ageLiquidation,
  anneeLiquidation, handicap = false, carriereLongue = false) {
  // Le régime en points que la fiche `inaptitude_au_travail` nomme sert
  // l'inapte sans abattement.
  if (invalidite.tauxPleinDeLInapte(moteur, periode.regime, carriere, ageLiquidation)) {
    return 1.0;
  }
  // De même l'ancien déporté et l'ancien combattant, dans le régime en points
  // que leur fiche nomme : le coefficient de minoration des exploitants « n'est
  // pas applicable » à la retraite « liquidée en application de l'article
  // 1120-2 » (ancien code rural, article 1121, du 8 janvier 1986), puis de
  // L. 732-23 (L. 732-25), qui nomment les 3° et 5° de L. 351-8.
  if (categories.tauxPleinParCategorie(moteur, periode.regime, carriere, null,
    ageLiquidation) !== null) {
    return 1.0;
  }
  // La complémentaire des indépendants que la fiche `retraite_anticipee_handicap`
  // nomme, sans abattement au départ anticipé des assurés handicapés.
  if (handicap && moteur.invalidites.regimes("handicap").has(periode.regime)) {
    return 1.0;
  }
  // Le coefficient de minoration « n'est pas applicable aux assurés dont l'âge
  // […] est abaissé dans les conditions prévues à l'article L. 732-18-1 »
  // (L. 732-25 du code rural, depuis le 1er septembre 2023) : le régime en
  // points que la fiche `taux_plein_carriere_longue` nomme.
  if (categories.tauxPleinDeLaCarriereLongue(moteur, periode.regime, carriere, carriereLongue)) {
    return 1.0;
  }
  const [decote, ageAnnulation] = decoteOpposable(moteur, periode, carriere, anneeLiquidation);
  if (decote === null) {
    return 1.0;
  }
  // « Avec, dans les deux cas, l'application d'un coefficient de minoration de
  // 15 % » : la longue carrière de la CAVAMAC, depuis l'âge où ses statuts
  // l'ouvrent.
  const forfait = periode.carriere_longue_minoree_de ?? null;
  if (carriereLongue && forfait !== null
      && ageLiquidation >= (periode.carriere_longue_minoree_depuis_l_age ?? 0) - 1e-9) {
    return 1.0 - forfait;
  }
  const palier = periode.decote_palier_age ?? null;
  if (carriereLongue && palier !== null && periode.carriere_longue_minoree_jusqu_au_palier) {
    // « un coefficient de minoration égal à - 1,25 % par trimestre manquant
    // jusqu'à l'âge de 65 ans » : ni la seconde pente, ni la limite de vingt
    // trimestres.
    return Math.max(0.0, 1.0 - decote * Math.max(
      0, auTrimestreSuperieur((palier - ageLiquidation) * 4),
    ));
  }
  // La tranche B de Polynésie compte sa propre durée, non celle de la base.
  const cps = ouvrir.dureesDeLaCps(moteur, periode, carriere);
  const propres = cps === null ? null : Math.floor(cps.suffisante + 1e-9);
  const trimestresDecote = trimestresDeDecote(
    moteur, periode, carriere, trimestres, requis, ageLiquidation, ageAnnulation, propres,
  );
  const tableau = tableauDeMinoration(moteur, periode, carriere);
  if (tableau !== null) {
    return trimestresDecote <= 0
      ? 1.0
      : 1.0 - tableau[Math.min(trimestresDecote, tableau.length - 1)];
  }
  const tauxApres = periode.decote_par_trimestre_apres_palier ?? null;
  if (palier !== null && tauxApres !== null && trimestresDecote > 0) {
    const avant = Math.min(
      trimestresDecote, auTrimestreSuperieur((palier - ageLiquidation) * 4),
    );
    const apres = trimestresDecote - avant;
    return Math.max(0.0, 1.0 - decote * avant - tauxApres * apres);
  }
  return Math.max(0.0, 1.0 - decote * trimestresDecote - (propres === null ? 0.0
    : abattementDeLAgeDeLaCps(moteur, periode, carriere, propres, requis, ageLiquidation)));
}

/** La fiche dont les versions portent le tableau de minoration de la CARCDSF. */
export const FICHE_DU_TABLEAU_CARCDSF = "carcdsf_minoration_age_seul";

/**
 * LE TABLEAU DE MINORATION DE LA CARCDSF, du 1er juillet 2011 au 9 janvier
 * 2024 : « le coefficient de minoration est fonction de la génération à
 * laquelle appartient l'assuré et du nombre de trimestres qui sépare la date
 * d'effet de la liquidation pour un départ à l'âge du taux plein, de la date
 * de prise d'effet de la pension » (statuts de 2011, article 19, I, b), au
 * tableau annexé, que l'arrêté du 9 juillet 2012 remplace. La version de la
 * fiche à la date d'effet donne le tableau, la génération sa colonne : le
 * pourcentage de chaque nombre de trimestres d'anticipation, de 0 à 20.
 * `null` pour un autre régime ou une autre date.
 */
function tableauDeMinoration(moteur, periode, carriere) {
  if (periode.regime !== "carcdsf_complementaire") {
    return null;
  }
  const date = dateDEffet(carriere);
  const colonnes = date === null ? null
    : moteur.fichesDatees.regle(FICHE_DU_TABLEAU_CARCDSF, date)
      ?.minoration_par_trimestres_d_anticipation ?? null;
  if (colonnes === null) {
    return null;
  }
  let taux = null;
  for (const colonne of colonnes) {
    if (carriere.generation + 1e-9 >= colonne.nes_depuis) {
      taux = colonne.taux;
    }
  }
  return taux;
}

/**
 * Le taux plein qu'une section ouvre aux mères avant son âge : une année
 * par enfant à la CARCDSF, cinq au plus. Les dispositions générales et
 * particulières « sont exclusives les unes des autres » : l'anticipation
 * ouvre le taux plein à un âge, elle n'abaisse pas l'âge dont se compte la
 * minoration. Voir le modèle Python.
 */
export function tauxPleinAnticipe(moteur, periode, carriere, ageLiquidation) {
  const parEnfant = periode.taux_plein_anticipe_par_enfant_annees ?? null;
  if (parEnfant === null || carriere.sexe !== "F" || carriere.nombre_enfants <= 0) {
    return false;
  }
  let anticipation = carriere.nombre_enfants * parEnfant;
  const maximum = periode.taux_plein_anticipe_maximum_annees ?? null;
  if (maximum !== null) {
    anticipation = Math.min(anticipation, maximum);
  }
  return ageLiquidation >= ouvrir.ageTauxPlein(moteur, periode, carriere) - anticipation - 1e-9;
}

/**
 * L'inapte que la section sert sans coefficient depuis l'âge que la période
 * écrit (`age_sans_coefficient_de_l_inapte`) : « À partir de 62 ans » « En
 * cas d'inaptitude au travail », à la CAVOM du 1er janvier 2016 au
 * 31 décembre 2024 ; et l'invalide de la caisse, quand elle l'admet de même à
 * la retraite (CARMF, article 31), tant qu'il n'a repris aucune des professions
 * qu'écrit `invalide_sans_coefficient`.
 */
export function inapteSansCoefficient(moteur, periode, carriere, ageLiquidation) {
  const ecrit = periode.age_sans_coefficient_de_l_inapte ?? null;
  const professions = periode.invalide_sans_coefficient ?? null;
  const dispense = carriere.inaptitude || (professions !== null
    && invalidite.invalideDuRegime(moteur, periode.regime, carriere, professions));
  if (ecrit === null || !dispense) {
    return false;
  }
  // « à partir de l'âge prévu à l'article L. 161-17-2 » (CARCDSF, statuts de
  // 2011, article 19, I, a) : l'âge légal de la génération.
  const age = ecrit === categories.AGE_LEGAL ? categories.ageLegal(moteur, carriere) : ecrit;
  return ageLiquidation >= age - 1e-9;
}

/**
 * L'affilié d'une catégorie que la section sert sans coefficient, aux
 * conditions de la fiche de cette catégorie (`categories_sans_coefficient`) :
 * l'ancien déporté ou interné, l'ancien combattant ou prisonnier de guerre, à
 * la CARCDSF ; le parent de trois enfants au taux plein de sa base dès
 * soixante-cinq ans, au RCI et aux points du RCO des artisans et du NRIC qu'il
 * liquide. Voir `liquider.categorie_sans_coefficient`.
 */
export function categorieSansCoefficient(moteur, periode, carriere, durees, ageLiquidation) {
  const noms = periode.categories_sans_coefficient ?? null;
  if (noms === null) {
    return false;
  }
  // Le parent de trois enfants au taux plein de sa base dès soixante-cinq ans
  // (fiche `taux_plein_a_soixante_cinq_ans`, dont chaque version nomme
  // ensemble le régime général et les régimes alignés) : le RCI le sert « sans
  // aucun abattement » (règlement, article 12, a, de 2013).
  const parent = categories.FICHE_DES_SOIXANTE_CINQ_ANS;
  if (noms.includes(parent) && parentAuTauxPleinDuRegimeGeneral(moteur, carriere, ageLiquidation)) {
    return true;
  }
  return categories.remplitLUneDe(
    moteur, noms.filter((nom) => nom !== parent), carriere, durees, ageLiquidation);
}

/**
 * Minoration des trois régimes de l'IRCEC : 2,5 % pour chacune des deux
 * premières années manquantes jusqu'à l'âge du taux plein, 5 % au-delà, une
 * année entamée comptant entière ; ou la décote du régime de base si elle
 * est plus favorable. `ircec_age_seul` est le RACL de 2014 à 2024 : 5 % par
 * année, sans autre voie que l'âge. Voir le docstring du modèle Python.
 */
/** RACL, de 2014 à mai 2024 : l'annexe de l'arrêté du 21 novembre 2013 pour
 * les générations d'avant 1955 — âge normal de liquidation, coefficient par
 * bloc de un à quatre trimestres d'anticipation. Voir le modèle Python. */
const MINORATION_RACL_2014 = new Map([
  [1952, [65.0, [0.06, 0.12, 0.18, 0.24, 0.30]]],
  [1953, [65 + 8 / 12, [0.05, 0.10, 0.15, 0.21, 0.27]]],
  [1954, [66 + 4 / 12, [0.04, 0.08, 0.13, 0.18, 0.24]]],
]);

export function abattementIrcec(moteur, periode, carriere, trimestres, requis, ageLiquidation,
  anneeLiquidation) {
  if (periode.abattement_points === "ircec_avant_2014") {
    // Avant 2014, le « COEFFICIENT ACTUEL » des annexes de l'arrêté du
    // 21 novembre 2013 : par bloc de un à quatre trimestres d'anticipation
    // avant l'âge du taux plein de la période (soixante-cinq ans), le taux
    // annuel du régime — `decote_par_trimestre` × 4, 5 % au RAAP, 6 % au
    // RACD et au RACL —, cinq blocs au plus, sans que la durée y change rien.
    // Au-delà de vingt trimestres, sous l'âge minimum de liquidation de
    // l'annexe (soixante ans), aucun texte lu : la décote du régime de base,
    // comme avant.
    const ageNormal = ouvrir.ageTauxPlein(moteur, periode, carriere);
    if (ageLiquidation >= ageNormal - 1e-9) {
      return 1.0;
    }
    const anticipation = auTrimestreSuperieur((ageNormal - ageLiquidation) * 4);
    if (anticipation > 20) {
      return abattementRegimeDeBase(
        moteur, periode, carriere, trimestres, requis, ageLiquidation, anneeLiquidation,
      );
    }
    const blocs = Math.ceil(anticipation / 4);
    return Math.max(0.0, 1.0 - 4 * periode.decote_par_trimestre * blocs);
  }
  if (periode.abattement_points === "ircec_age_seul" && carriere.annee_naissance < 1955) {
    // Les générations d'avant 1955 ont leur annexe (arrêté du 21 novembre 2013).
    const [ageNormal, bareme] = MINORATION_RACL_2014.get(
      Math.max(carriere.annee_naissance, 1952),
    );
    if (ageLiquidation >= ageNormal - 1e-9) {
      return 1.0;
    }
    const anticipation = auTrimestreSuperieur((ageNormal - ageLiquidation) * 4);
    return Math.max(0.0, 1.0 - bareme[Math.min(bareme.length, Math.ceil(anticipation / 4)) - 1]);
  }
  const ageTauxPlein = ouvrir.ageTauxPlein(moteur, periode, carriere);
  // `cavom` est la même règle que `ircec_age_seul`, sous un autre
  // règlement : 5 % par année manquante, et seul l'âge ouvre le taux plein.
  const ageSeul = periode.abattement_points === "ircec_age_seul"
    || periode.abattement_points === "cavom";
  if (ageLiquidation >= ageTauxPlein - 1e-9) {
    return 1.0;
  }
  if (!ageSeul && trimestres >= requis) {
    return 1.0;
  }
  const annees = Math.ceil(
    auTrimestreSuperieur((ageTauxPlein - ageLiquidation) * 4) / 4,
  );
  const propre = Math.max(0.0, ageSeul
    ? 1.0 - 0.05 * annees
    : 1.0 - 0.025 * Math.min(annees, 2) - 0.05 * Math.max(0, annees - 2));
  if (ageSeul) {
    return propre;
  }
  return Math.max(propre, abattementRegimeDeBase(
    moteur, periode, carriere, trimestres, requis, ageLiquidation, anneeLiquidation,
  ));
}

/** La fiche dont les versions disent ce qui exonère des coefficients
 * d'anticipation de l'Agirc et de l'Arrco (`commun.js`). */
export { FICHE_DES_COEFFICIENTS_AGIRC_ARRCO };

/**
 * Ce qui exonère des coefficients d'anticipation de l'Agirc et de l'Arrco une
 * pension qui prend effet à la date de la carrière : les paramètres de la
 * version de la fiche qui vaut à cette date, `null` pour un autre barème ou
 * sans date d'effet. Voir `liquider.exonerations_agirc_arrco`.
 */
export function exonerationsAgircArrco(moteur, periode, carriere) {
  const date = dateDEffet(carriere);
  if (periode.abattement_points !== "agirc_arrco" || date === null) {
    return null;
  }
  return moteur.fichesDatees.regle(FICHE_DES_COEFFICIENTS_AGIRC_ARRCO, date);
}

/** La fiche dont les versions disent le barème de l'article 16 de l'arrêté du
 * 30 décembre 1970, que l'Ircantec applique aussi aux points de l'IPACTE et de
 * l'IGRANTE. */
export { FICHE_DES_COEFFICIENTS_IRCANTEC };

/**
 * Le barème de l'Ircantec d'une pension qui prend effet à la date de la
 * carrière : les paramètres de la version de la fiche qui vaut à cette date,
 * `null` pour un autre barème ou sans date d'effet. Voir
 * `liquider.bareme_ircantec`.
 */
export function baremeIrcantec(moteur, periode, carriere) {
  const date = dateDEffet(carriere);
  if (periode.abattement_points !== "ircantec" || date === null) {
    return null;
  }
  return moteur.fichesDatees.regle(FICHE_DES_COEFFICIENTS_IRCANTEC, date);
}

/**
 * Le coefficient de la table par année d'âge du barème `bareme`, à `age` : la
 * ligne de l'âge révolu, la première avant elle, un dès l'âge normal (article
 * 16 de l'arrêté du 30 décembre 1970, jusqu'au 31 août 1983). Voir
 * `liquider.coefficient_par_annee_d_age`.
 */
export function coefficientParAnneeDAge(bareme, age) {
  const table = bareme.coefficients_par_annee_d_age;
  const rang = Math.floor(age + 1e-9) - (bareme.age_taux_plein - table.length);
  if (rang >= table.length) {
    return 1.0;
  }
  return table[Math.max(0, rang)];
}

/** La fiche dont la version d'avant le 1er juillet 2011 porte les coefficients
 * de la CAVAMAC par année d'âge. */
export const FICHE_DES_COEFFICIENTS_CAVAMAC = "cavamac_minoration_age_seul";

/**
 * LES COEFFICIENTS DE LA CAVAMAC avant ses statuts de 2011 : « 60 ans avec
 * coefficient de minoration, de 0,72 à 60 ans à 0,93 à 64 ans » (CNAVPL,
 * 30 mars 2009, annexe 4), celui de l'âge révolu, et non cinq points par année
 * qui manque. La table s'arrête à soixante ans : la pension que la base ouvre
 * plus tôt prend le premier. `null` pour un autre régime ou une autre date.
 */
function baremeCavamac(moteur, periode, carriere) {
  const date = dateDEffet(carriere);
  if (periode.regime !== "cavamac_complementaire" || date === null) {
    return null;
  }
  const regle = moteur.fichesDatees.regle(FICHE_DES_COEFFICIENTS_CAVAMAC, date);
  return regle?.coefficients_par_annee_d_age ? regle : null;
}

/**
 * La version `bareme` de l'article 16 exonère-t-elle l'assuré par l'âge et la
 * durée qu'elle nomme ? L'agent non titulaire, encore agent à la liquidation
 * (`agentALaLiquidation`), d'au moins l'âge et la durée d'assurance tous
 * régimes de `exoneration_des_agents_de_soixante_trois_ans` (6° a) ; la femme
 * de l'âge que `exoneration_des_femmes_de_1977` exige l'année d'effet de sa
 * pension, qui a la durée dans les régimes qu'elle nomme (5°). Voir
 * `liquider.exonere_par_l_age_et_la_duree`.
 */
export function exonereParLAgeEtLaDuree(moteur, bareme, carriere, trimestres, ageLiquidation,
  anneeLiquidation, durees) {
  const agents = bareme.exoneration_des_agents_de_soixante_trois_ans ?? null;
  if (agents !== null && ageLiquidation + 1e-9 >= Number(agents.age)
      && trimestres >= Math.trunc(Number(agents.trimestres))
      && agentALaLiquidation(moteur, carriere, anneeLiquidation)) {
    return true;
  }
  const femmes = bareme.exoneration_des_femmes_de_1977 ?? null;
  if (femmes === null || carriere.sexe !== "F" || durees === null) {
    return false;
  }
  const annee = Number(dateDEffet(carriere).slice(0, 4));
  let age = null;
  for (const [desLAnnee, exige] of femmes.ages) {
    if (annee >= Number(desLAnnee)) {
      age = Number(exige);
    }
  }
  return age !== null && ageLiquidation + 1e-9 >= age
    && durees.cumulPlafonne("assurance", femmes.regimes_de_la_duree)
      >= Math.trunc(Number(femmes.trimestres));
}

/**
 * L'assuré est-il encore agent de l'Ircantec à la liquidation : la dernière
 * ligne de sa carrière, jusqu'à l'année de la liquidation, est-elle un emploi
 * affilié à l'Ircantec ? Voir `liquider.agent_a_la_liquidation`.
 */
export function agentALaLiquidation(moteur, carriere, anneeLiquidation) {
  let derniere = null;
  for (const ligne of carriere.lignes) {
    if (ligne.annee <= anneeLiquidation && (derniere === null || ligne.annee > derniere.annee)) {
      derniere = ligne;
    }
  }
  return derniere !== null && derniere.type_periode === "emploi"
    && [...moteur.affiliations.regimes(
      derniere.affiliation, derniere.annee,
      moteur.affiliations.dateEntree(carriere, derniere.affiliation, derniere.annee),
    )].includes("ircantec");
}

/**
 * Les taux pleins par catégorie que le RCO des artisans sert sans abattement,
 * avec l'inapte et l'ancien invalide : « anciens déportés ou internés de la
 * résistance, [...] anciens prisonniers de guerre et anciens combattants »
 * (circulaire Cancava n° 1691 du 22 janvier 1979, I, 1°). Le RCO emprunte sa
 * table à l'Agirc-Arrco, non ses exonérations : la mère de famille ouvrière
 * n'y est pas (fiche `abattement_rci`).
 */
const EXEMPTES_DU_RCO = new Set([
  "taux_plein_anciens_deportes_internes", "taux_plein_anciens_combattants_prisonniers"]);

/**
 * La version `regle` exonère-t-elle la pension de ce régime pour l'un de ses
 * motifs — la catégorie de L. 351-8 au taux plein du régime général, ou
 * l'inaptitude ? Dans les seuls régimes que l'exonération nomme, dans tous
 * quand elle n'en nomme aucun. Voir `liquider.exonere_par_motif`.
 */
export function exonereParMotif(moteur, regle, periode, carriere, ageLiquidation, categorie) {
  // Depuis son extinction, le règlement du RCI sert ses points.
  if (periode.regime === "rco_artisans" && Number(dateDEffet(carriere).slice(0, 4))
      < moteur.catalogue.obtenir(periode.regime).extinction) {
    return EXEMPTES_DU_RCO.has(categorie) || invalidite.tauxPleinDeLInapte(
      moteur, invalidite.REGIME_DES_SALARIES, carriere, ageLiquidation);
  }
  for (const exoneration of regle.exonerations) {
    const regimes = exoneration.regimes;
    if (regimes !== null && !regimes.includes(periode.regime)) {
      continue;
    }
    const motifs = exoneration.motifs;
    if (categorie !== null && motifs.includes(categorie)) {
      return true;
    }
    if (motifs.includes("inaptitude") && invalidite.tauxPleinDeLInapte(
      moteur, invalidite.REGIME_DES_SALARIES, carriere, ageLiquidation)) {
      return true;
    }
    if (motifs.includes(categories.FICHE_DES_SOIXANTE_CINQ_ANS)
        && parentAuTauxPleinDuRegimeGeneral(moteur, carriere, ageLiquidation)) {
      return true;
    }
    if (motifs.includes("mineur_de_fond")
        && mineurDeFond(moteur, regle.mineurs_de_fond, carriere, ageLiquidation)) {
      return true;
    }
  }
  return false;
}

/**
 * Le mineur de fond : « 30 ans de services miniers validés par la CANSSM,
 * dont 15 ans au fond », sans coefficient « à partir de 60 ans » (accord du
 * 8 décembre 1961, annexe A, article 19, 4, du 1er juillet 2011 ; accord du
 * 17 novembre 2017, article 85, 1). Les services sont les années des statuts
 * que le régime des services route ; le modèle ne sait pas qui a travaillé au
 * fond, et tient les quinze ans pour acquis de qui a les trente. Seules
 * comptent les années que le régime des mines route À LA DATE D'ENTRÉE : le
 * recruté d'après le 1er septembre 2010 relève du régime général (décret
 * n° 2010-975), et ses années au statut ne sont pas validées par la CANSSM.
 */
export function mineurDeFond(moteur, regle, carriere, ageLiquidation) {
  if (regle == null || ageLiquidation + 1e-9 < regle.age) {
    return false;
  }
  const regime = regle.regime_des_services;
  const statuts = new Set(ouvrir.servicesDansLeRegime(moteur, { regime }, carriere).statuts);
  const servies = dureeServie(carriere.tranchesDeService((statut, annee) => statuts.has(statut)
    && moteur.affiliations.regimes(statut, annee,
      moteur.affiliations.dateEntree(carriere, statut, annee)).includes(regime),
  coordonner.borneCarriere(carriere)));
  return servies + 1e-9 >= regle.services_annees;
}

/** La fiche des bases d'outre-mer dont le taux plein vaut à l'Agirc-Arrco. */
export const FICHE_DU_TAUX_PLEIN_D_OUTRE_MER = "agirc_arrco_taux_plein_outre_mer";

/**
 * L'AGIRC ET L'ARRCO SUIVENT LE TAUX PLEIN DE LA NOUVELLE-CALÉDONIE ET DE
 * SAINT-PIERRE-ET-MIQUELON : elles servent sans coefficient « les participants
 * qui liquident la retraite Agirc-Arrco au même âge que celui retenu par le
 * régime de base [...] si la durée d'activité salariée Agirc ou Arrco ou
 * Agirc-Arrco dans ces territoires est supérieure ou égale à 50% de l'activité
 * salariée totale validée par ces régimes » (circulaire Agirc-Arrco
 * 2020-02-DRJ, fiche 3, I.1.3.4) ; à qui est « titulaire d'une pension de base
 * à taux plein » (guide réglementaire de 2016, VIII.2.3.4.4 et VIII.2.3.4.5),
 * et selon les dates que la fiche `agirc_arrco_taux_plein_outre_mer` porte.
 * Rend les complémentaires ainsi servies, aucune sans cela.
 *
 * La base se juge au jour où sa pension part, sur la durée et l'âge d'alors :
 * ce jour, ou celui d'un départ précédent (`servies`) ; tant qu'elle n'est pas
 * demandée, elle ne sert rien. L'activité se compte en années d'emploi, comme
 * les services du mineur de fond.
 */
export function complementairesAuTauxPleinDOutreMer(moteur, releve, ouverture, regimes,
  nationale, servies) {
  const { carriere, durees, droits } = releve;
  const jour = dateDEffet(carriere);
  const regle = jour === null ? null
    : moteur.fichesDatees.regle(FICHE_DU_TAUX_PLEIN_D_OUTRE_MER, jour);
  const bases = (regle?.bases ?? []).filter((base) => droits.codes.includes(base));
  if (bases.length === 0) {
    return new Set();
  }
  // Les années que l'Agirc et l'Arrco valident, et leur régime de base ; les
  // services passés de l'archipel d'avant 1987, que rien ne route, en sont.
  const annees = (sert) => dureeServie(carriere.tranchesDeService((statut, annee) => {
    const regimesDeLAnnee = moteur.affiliations.regimes(statut, annee,
      moteur.affiliations.dateEntree(carriere, statut, annee));
    if (regimesDeLAnnee.length === 0) {
      return statut in regle.services_passes && sert([regle.services_passes[statut]]);
    }
    return regle.complementaires.some((code) => regimesDeLAnnee.includes(code))
      && sert(regimesDeLAnnee);
  }, coordonner.borneCarriere(carriere)));
  const auTauxPlein = (base) => {
    let vue = carriere;
    let trimestres = durees.pourLeTaux(familleDuRegime(moteur, base), nationale);
    if (regimes === null || regimes.has(base)) {
      if (ouverture.motifDe(base) === "non_ouverte") {
        return false;
      }
    } else {
      const servie = servies.find(({ regime }) => regime === base);
      if (servie === undefined) {
        return false;
      }
      const effet = servie.date_effet;
      vue = carriere.liquideeAu(
        new DateMois(Number(effet.slice(0, 4)), Number(effet.slice(5, 7))));
      trimestres = ouvrir.trimestresDuTauxPlein(moteur, vue, [base]);
    }
    const periode = periodeDeLiquidation(moteur.catalogue.obtenir(base), vue.dateLiquidation);
    return periode !== null && abattementRegimeDeBase(moteur, periode, vue, trimestres,
      ouvrir.dureeRequise(moteur, periode, vue)[0], vue.age_liquidation,
      vue.anneeLiquidation) >= 1.0;
  };
  const activite = annees(() => true);
  return new Set(bases.some((base) => auTauxPlein(base)
    && annees((codes) => codes.includes(base)) + 1e-9
      >= regle.part_minimale_de_l_activite * activite)
    ? regle.complementaires : []);
}

/**
 * Le parent de trois enfants a-t-il, à cet âge, le taux plein du régime
 * général que lui donne le IV de l'article 20 de la loi n° 2010-1330 à
 * soixante-cinq ans (`categories.ageDuParentDeTroisEnfants`) ? Voir
 * `liquider.parent_au_taux_plein_du_regime_general`.
 */
export function parentAuTauxPleinDuRegimeGeneral(moteur, carriere, ageLiquidation) {
  const age = categories.ageDuParentDeTroisEnfants(
    moteur, invalidite.REGIME_DES_SALARIES, carriere);
  return age !== null && ageLiquidation >= age - 1e-9;
}

/**
 * Le coefficient d'anticipation de la table des âges : les trimestres qui
 * séparent la liquidation de l'âge du taux plein, arrondis au supérieur, et
 * le plancher au-delà de dix ans. Voir `liquider.coefficient_pour_age`.
 * Jusqu'au 30 juin 1955, l'Agirc en lisait une autre, par année d'âge
 * (`bareme_anticipation`, `coefficientConvention1947`).
 */
export function coefficientPourAge(moteur, periode, carriere, ageLiquidation) {
  if (periode.bareme_anticipation === "convention_1947") {
    return coefficientConvention1947(ageLiquidation);
  }
  const ecartAge = Math.max(
    0.0, (ouvrir.ageTauxPlein(moteur, periode, carriere) - ageLiquidation) * 4,
  );
  const parAge = coefficientAnticipation(ecartAge, 40);
  return parAge === null ? COEFFICIENT_ANTICIPATION_PLANCHER : parAge;
}

/**
 * Le coefficient d'anticipation de l'Agirc d'avant le 1er juillet 1955 : la
 * ligne de l'âge révolu, de 0,40 à cinquante-cinq ans à 0,93 à
 * soixante-quatre, 1 dès soixante-cinq, la première ligne avant cinquante-cinq
 * ans (convention du 14 mars 1947, annexe I, article 6). Voir
 * `liquider.coefficient_convention_1947`.
 */
export function coefficientConvention1947(ageLiquidation) {
  const age = Math.floor(ageLiquidation + 1e-9);
  if (age >= 65) {
    return 1.0;
  }
  return COEFFICIENTS_CONVENTION_1947.get(Math.max(55, age));
}

/** La fiche dont les versions portent la table de décote du NRCO. */
export const FICHE_DU_NRCO = "abattement_nrco";

/**
 * LA DÉCOTE DU NRCO DES COMMERÇANTS jusqu'à la fusion du 1er janvier 2013 :
 * l'annexe I de son règlement (arrêté du 2 avril 2009, JORFARTI000020676114),
 * un coefficient par trimestre manquant, au plus petit des deux décomptes,
 * durée (`manquants`, `null` si elle ne compte pas) et âge ; vingt est la
 * dernière ligne. `null` pour un autre régime, ou depuis la fusion, dont la
 * table est celle du RCI.
 */
export function coefficientDuNrco(moteur, periode, carriere, manquants, ageLiquidation) {
  const date = periode.regime === "nric" ? dateDEffet(carriere) : null;
  const table = date === null ? null
    : moteur.fichesDatees.regle(FICHE_DU_NRCO, date)
      ?.coefficient_par_trimestres_manquants ?? null;
  if (table === null) {
    return null;
  }
  const parAge = (ouvrir.ageTauxPlein(moteur, periode, carriere) - ageLiquidation) * 4;
  const retenus = auTrimestreSuperieur(Math.min(parAge, manquants ?? Infinity));
  return table[Math.max(0, Math.min(retenus, table.length - 1))];
}

export const FICHE_DE_LA_REDUCTION_TABAC = "ravgdt_age_et_reduction";

/**
 * LA RÉDUCTION DE L'ALLOCATION DES GÉRANTS DE DÉBITS DE TABAC prise avant
 * soixante-cinq ans : « une réduction sur l'allocation viagère de : 23 % »
 * entre soixante et soixante et un ans, puis 19, 15, 11 et 6 % (arrêté du
 * 13 novembre 1963, article 11, depuis 1987), selon l'année d'âge où le
 * service prend effet. La version de la fiche à la date d'effet donne la
 * table ; le coefficient est 1 au-delà de sa dernière ligne.
 */
export function reductionTabac(moteur, carriere, ageLiquidation) {
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_REDUCTION_TABAC,
    dateDEffet(carriere));
  const table = regle?.reduction_par_age_a_la_date_d_effet?.table ?? [];
  let reduction = 0.0;
  for (const ligne of table) {
    if (ageLiquidation + 1e-9 >= ligne.age && ageLiquidation < ligne.age + 1 - 1e-9) {
      reduction = ligne.reduction;
    }
  }
  return 1.0 - reduction;
}

export const FICHE_DE_LA_RENTE_TABAC = "ravgdt_rente_ou_capital";

/**
 * LA RENTE OU LE CAPITAL DU GÉRANT DE DÉBIT DE TABAC depuis 2006 (arrêté du 13
 * novembre 1963, article 16, rédaction de l'arrêté du 21 décembre 2005) : avec
 * quinze ans de services au moins, une rente de tous les points, « sur la base
 * d'un minimum de 400 points » ; de sept à quinze ans et plus de 300 points, une
 * rente des points « multiplié[s] par autant de quinzièmes d'années de service
 * accomplies » ; sous sept ans, ou de sept à quinze ans sous 300 points, « une
 * allocation en capital à versement unique », dix fois les points proratisés. Les
 * années de services sont les années complètes d'exercice, moins d'un an comptant
 * pour un an. Rend le facteur qui passe des points acquis à ceux que la rente
 * sert, si l'allocation se verse en capital et pour combien d'annuités, et ce
 * que la formule en dit ; `null` quand la version de la date d'effet n'a pas ces
 * paramètres (avant 2006, hors du moteur).
 */
export function renteOuCapitalTabac(moteur, carriere, code, points) {
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_RENTE_TABAC, dateDEffet(carriere));
  // Les versions d'avant 2006 ont aussi un minimum de points, sans la durée de la
  // rente entière : le moteur ne les lit pas encore.
  if (regle === null || regle.duree_de_la_rente_entiere_annees === undefined
      || regle.minimum_de_points_avec_quinze_ans === undefined || !(points > 0)) {
    return null;
  }
  const entiere = regle.duree_de_la_rente_entiere_annees;
  const minimum = regle.minimum_de_points_avec_quinze_ans;
  const annees = Math.max(1, Math.floor(anneesDExercice(moteur, carriere, code) + 1e-9));
  if (annees >= entiere) {
    if (points >= minimum) {
      return { facteur: 1.0, annuites: null, texte: "" };
    }
    return { facteur: minimum / points, annuites: null,
      texte: ` ; ${annees} ans de services et moins de ${minimum} points : servie sur `
        + `${minimum} points (arrêté du 13 novembre 1963, article 16)` };
  }
  const prorata = annees / entiere;
  const quinziemes = `${annees}/${entiere} pour ${annees} an${annees > 1 ? "s" : ""} de services`;
  if (annees >= regle.duree_minimale_de_la_rente_annees && points > regle.seuil_de_la_rente_points) {
    return { facteur: prorata, annuites: null,
      texte: ` ; × ${quinziemes} (arrêté du 13 novembre 1963, article 16)` };
  }
  return { facteur: prorata, annuites: regle.annuites_du_capital,
    texte: ` ; × ${quinziemes}, `
      + (annees < regle.duree_minimale_de_la_rente_annees
        ? `moins de ${regle.duree_minimale_de_la_rente_annees} ans`
        : `${formatFixe(points, 2, true)} points, ${regle.seuil_de_la_rente_points} au plus`)
      + ` : versée en capital, ${regle.annuites_du_capital} annuités en une fois `
      + "(arrêté du 13 novembre 1963, article 16)" };
}

/**
 * La durée d'assurance que le coefficient d'un régime en points oppose : CELLE
 * QUE SON TEXTE NOMME, et non la plus longue des régimes en annuités de la
 * carrière. La CNAVPL lit « la durée d'assurance fixée en application du
 * deuxième alinéa de l'article L. 351-1 » (L. 643-3, I), l'exploitant agricole
 * la même (L. 732-25 du code rural, puis L. 732-24, II) : celle de la
 * génération, qu'une carrière commencée à la SNCF, à la RATP ou dans la marine
 * n'abrège ni n'allonge. `reference`, celle du départ, reste à :
 *
 * - la période qui ne renvoie pas à la durée de la génération ;
 * - la famille libérale avant 2004 : L. 643-3 n'oppose la durée que depuis le
 *   1er janvier 2004, où la période de la CNAVPL commence à la lire, et aucun texte lu ne dit
 *   ce que les complémentaires, la CNBF et l'IRCEC opposaient avant ;
 * - l'Agirc-Arrco et l'Ircantec, qui suivent le taux plein de la base ; sauf
 *   l'Agirc-Arrco de qui a une base que l'article 84, 3, ne nomme pas
 *   (`horsDeLArticle84`, `ouvrir.BASES_HORS_DE_L_ARTICLE_84`) : elle oppose au
 *   mineur la durée du régime général, non les cent vingt trimestres des mines,
 *   et au salarié de Nouvelle-Calédonie ou de Saint-Pierre-et-Miquelon « la
 *   durée requise en Métropole » (guide réglementaire Agirc-Arrco de 2016,
 *   VIII.2.3.4.4, 2), non celle de sa caisse, que
 *   `complementairesAuTauxPleinDOutreMer` lit à part.
 */
export function dureeDuRegimeEnPoints(moteur, periode, carriere, reference,
  horsDeLArticle84 = false) {
  const suitSaBase = periode.abattement_points === "ircantec"
    || (periode.abattement_points === "agirc_arrco" && !horsDeLArticle84);
  const liberalDAvant2004 = moteur.catalogue.obtenir(periode.regime).famille === "liberal"
    && !periodeDeLiquidation(moteur.catalogue.obtenir("cnavpl"), carriere.dateLiquidation)
      ?.duree_requise_par_generation;
  if (!periode.duree_requise_par_generation || suitSaBase || liberalDAvant2004) {
    return reference;
  }
  // La table de R. 732-39 du code rural, cent cinquante à cent soixante
  // trimestres, ne vaut pour la minoration que « pour les pensions prenant
  // effet avant le 1er janvier 2009 » ; après, « la limite mentionnée au
  // deuxième alinéa de l'article L. 351-1 », celle du taux plein. Le forfait
  // et la valeur du point, eux, la gardent (R. 732-61).
  const duTauxPlein = periode.minoration_a_la_duree_du_taux_plein
    ? Object.create(periode, { duree_requise_table: { value: [] } }) : periode;
  return ouvrir.dureeRequise(moteur, duTauxPlein, carriere)[0];
}

export function abattementPoints(moteur, periode, carriere, trimestres, requis, ageLiquidation,
  anneeLiquidation, trimestresRegime = 0, handicap = false, categorie = null, durees = null,
  carriereLongue = false, code = null, provisoire = false, sansLaBase = false,
  sansLaTable = false, sansLaDuree = false) {
  // L'Ircantec a le même barème que l'Agirc-Arrco, et son texte l'écrit :
  // article 16 de l'arrêté du 30 décembre 1970, mêmes marches et mêmes deux
  // lectures. Voir le docstring du modèle Python. `trimestresRegime` est la
  // durée d'affiliation à CE régime, que la CIPAV oppose à sa surcote.
  // `handicap` : la liquidation ouverte par le départ anticipé des assurés
  // handicapés, que ces complémentaires servent sans coefficient.
  // `categorie` : la fiche du taux plein par catégorie de L. 351-8 que
  // l'assuré a au régime général, `null` sans elle. `durees` : les durées de
  // l'assuré, dont l'Ircantec lit celle du régime général (5° de 1978).
  // `carriereLongue` : la liquidation ouverte par la carrière longue, que la
  // CAVP minore de sa première pente seule (`abattementRegimeDeBase`).
  // `code` : le régime liquidé, dont la CARCDSF ne majore que les trimestres
  // civils d'exercice (`trimestresCivilsDExercice`). `provisoire` : la
  // pension provisoire de la retraite progressive (`liquiderChaqueRegime`).
  // `sansLaBase` : la pension liquidée avant celle du régime de base, qu'elle
  // devance (`ouvrir.ageAuPlusTotSansLaBase`) : l'Agirc-Arrco ne la sert sans
  // abattement qu'à l'âge du 1° de L. 351-8 ou à celui où l'assuré « a obtenu
  // la pension d'assurance vieillesse du régime général [...] à taux plein »
  // (accord du 17 novembre 2017, article 84, 1 et 3), et la table des
  // trimestres manquants suit une pension de base liquidée (article 85 ;
  // avenant n° 15) : avant, l'âge seul (article 84, 2).
  if (carriere.au_deces && !ouvrir.abattueAuDeces(moteur, periode, carriere)) {
    // La pension que l'assuré eût obtenue à son décès : la réversion d'une
    // complémentaire porte sur les points acquis, sans coefficient. Voir
    // liquider.py.
    return 1.0;
  }
  let abattement;
  if (periode.abattement_points === "agirc_arrco"
    || periode.abattement_points === "ircantec") {
    // Avant l'ASF du 1er avril 1983, l'âge seul : une période sans durée
    // requise — ni en dur, ni lue à la génération — abat toute anticipation
    // avant l'âge du taux plein, et la table par durée ne s'y consulte pas ;
    // une pension de l'Agirc ou de l'Arrco qui prend effet avant cette date
    // aussi, quelle que soit sa période (`exonerationsAgircArrco`), et une
    // pension de l'Ircantec, de l'IPACTE ou de l'IGRANTE, dont la version de
    // la date d'effet ne lit pas la durée (`baremeIrcantec`, article 16, 6° c)
    // et II, « à compter du 1er avril 1983 »).
    let parAgeSeul = (periode.duree_requise_trimestres === null
      || periode.duree_requise_trimestres === undefined)
      && !periode.duree_requise_par_generation;
    const regle = exonerationsAgircArrco(moteur, periode, carriere);
    if (regle !== null && (!regle.exoneration_au_taux_plein || sansLaBase)) {
      parAgeSeul = true;
    }
    const bareme = baremeIrcantec(moteur, periode, carriere);
    if (bareme !== null && !bareme.duree_requise_par_generation) {
      parAgeSeul = true;
    }
    // Avant l'âge légal, l'Ircantec ne lit que l'âge : la seconde table ne vaut
    // que pour les agents « âgés de soixante à soixante-cinq ans » (1983), puis
    // d'un âge « compris entre l'âge prévu à l'article L. 161-17-2 [...] et
    // l'âge prévu au 1° de l'article L. 351-8 » (article 16, II), et le taux
    // plein n'exonère que « dès lors qu'elles ont atteint l'âge légal » (I, 2°).
    // L'Agirc-Arrco de même, quand la version de la date d'effet n'ouvre sa
    // table des trimestres manquants, et l'exonération par la durée, qu'à
    // l'âge légal (`trimestres_manquants_des_l_age_legal`) : aux participants
    // « âgés de 60 à 65 ans » du 1er avril 1983 au 30 juin 2011 (accord du
    // 23 décembre 1996, article 2 ; accord du 13 novembre 2003, article 1er) ;
    // puis d'un âge « compris entre celui fixé par l'article L. 161-17-2
    // [...] et celui visé au 1° de l'article L. 351-8 » (annexes E et V de
    // 2011, articles 2 et 4 ; accord du 17 novembre 2017, article 85, 3,
    // jusqu'à l'avenant n° 15 du 16 mars 2023), l'exonération suivant alors la
    // pension du régime général « obtenue » au taux plein (article 84, 3), que
    // la durée ne donne pas avant l'âge légal. La carrière longue les exonère
    // avant (I, 1°, a ; article 84, 3), que la liquidation lit. La pension
    // provisoire de la retraite progressive a sa règle, un « coefficient
    // d'anticipation spécifique temporaire, tenant compte de la durée
    // d'assurance » (articles 85, 2, et 88 ; annexes E et V de 2011, article
    // 3) : elle garde la table des trimestres, qui en tient lieu (fiche
    // retraite_progressive). Celle de l'Ircantec n'est qu'une « liquidation
    // provisoire » (article 16, III), sous le I et le II.
    const ageSeulAvantLAgeLegal = bareme !== null
      || (regle !== null && regle.trimestres_manquants_des_l_age_legal === true && !provisoire);
    if (ageSeulAvantLAgeLegal && !carriereLongue) {
      const legal = ageLegalDeLAssure(moteur, carriere);
      if (legal !== null && ageLiquidation + 1e-9 < legal[0]) {
        parAgeSeul = true;
      }
    }
    // L'inapte a le taux plein au régime général, et la complémentaire le
    // suit : l'Agirc-Arrco depuis l'ASF (article 84, 3, de l'accord de 2017),
    // l'Ircantec dès 1971 (article 16 de l'arrêté du 30 décembre 1970).
    // L'ancien déporté, la mère de famille ouvrière, l'ancien combattant ou
    // prisonnier, au taux plein du régime général (`categorie`), de même :
    // l'Ircantec les nomme aux 2° à 4° du même article 16. Avant l'ASF,
    // l'Arrco servait déjà sans coefficient le travailleur manuel et la mère
    // de famille ouvrière (protocole du 14 juin 1976) : la version de la
    // fiche dit qui le régime exonère, et pour quel motif.
    const inapte = regle !== null
      ? exonereParMotif(moteur, regle, periode, carriere, ageLiquidation, categorie)
      : (!parAgeSeul || periode.abattement_points === "ircantec")
        && (invalidite.tauxPleinDeLInapte(
          moteur, invalidite.REGIME_DES_SALARIES, carriere, ageLiquidation)
          || categorie !== null);
    // Le départ anticipé des assurés handicapés, au taux plein du régime
    // général : l'Agirc-Arrco le suit (article 84, 3), l'Ircantec l'exempte
    // (article 16, 1°, b).
    // L'âge et la durée : l'agent de soixante-trois ans et de cent cinquante
    // trimestres du 1er juillet 1982 au 31 décembre 2003 (6° a, sans terme
    // jusqu'à la rédaction de 2004), la femme de la loi du 12 juillet 1977 du
    // 30 septembre 1978 au 31 mars 1983 (5°), que la version de la date d'effet
    // nomme (`exonereParLAgeEtLaDuree`).
    const exonere = bareme !== null && exonereParLAgeEtLaDuree(
      moteur, bareme, carriere, trimestres, ageLiquidation, anneeLiquidation, durees);
    // `sansLaDuree` : le mineur sans pension du régime général ni agricole,
    // depuis 2019, que la durée n'exonère plus (`ouvrir`, article 84, 3).
    if (inapte || handicap || exonere
        || (!parAgeSeul && !sansLaDuree && trimestres >= requis)) {
      abattement = 1.0;
    } else {
      // Jusqu'au 31 août 1983, l'Ircantec n'a qu'un coefficient par année
      // d'âge, que la seconde table lit aussi, à l'âge assimilé à soixante-cinq
      // ans : celui de l'agent, moins les trimestres qui lui manquent.
      const table = bareme !== null && bareme.coefficients_par_annee_d_age;
      const manquants = requis - trimestres;
      // `sansLaTable` : le mineur sans pension du régime général ni agricole,
      // depuis juillet 2011 (`ouvrir`, annexe E, article 4 ; article 85, 3).
      const parDuree = parAgeSeul || sansLaTable ? null
        : table ? (manquants > 20 ? null
          : coefficientParAnneeDAge(bareme, bareme.age_taux_plein - manquants / 4))
          : coefficientAnticipation(manquants, 20);
      const parAge = table ? coefficientParAnneeDAge(bareme, ageLiquidation)
        : coefficientPourAge(moteur, periode, carriere, ageLiquidation);
      const candidats = [parDuree, parAge].filter((c) => c !== null);
      abattement = coefficientDuNrco(moteur, periode, carriere,
        parAgeSeul || sansLaTable ? null : manquants, ageLiquidation)
        ?? (candidats.length ? Math.max(...candidats) : 1.0);
    }
  } else if (periode.abattement_points === "ravgdt") {
    abattement = reductionTabac(moteur, carriere, ageLiquidation);
  } else if (periode.abattement_points === "ircec"
    || periode.abattement_points === "ircec_avant_2014"
    || periode.abattement_points === "ircec_age_seul"
    || periode.abattement_points === "cavom") {
    const bareme = baremeCavamac(moteur, periode, carriere);
    abattement = bareme !== null ? coefficientParAnneeDAge(bareme, ageLiquidation)
      : abattementIrcec(
        moteur, periode, carriere, trimestres, requis, ageLiquidation, anneeLiquidation,
      );
  } else {
    abattement = abattementRegimeDeBase(
      moteur, periode, carriere, trimestres, requis, ageLiquidation, anneeLiquidation, handicap,
      carriereLongue,
    );
  }
  if (abattement < 1.0 && tauxPleinAnticipe(moteur, periode, carriere, ageLiquidation)) {
    abattement = 1.0;
  }
  if (abattement < 1.0 && inapteSansCoefficient(moteur, periode, carriere, ageLiquidation)) {
    abattement = 1.0;
  }
  // L'assuré handicapé parti au titre de L. 351-1-3, que la période sert sans
  // coefficient (`sans_coefficient_du_handicape`) : l'IRCEC depuis l'arrêté du
  // 17 avril 2024, « dès lors que la pension du régime de base des
  // travailleurs salariés est liquidée ».
  if (abattement < 1.0 && handicap && periode.sans_coefficient_du_handicape === true) {
    abattement = 1.0;
  }
  if (abattement < 1.0 && categorieSansCoefficient(
    moteur, periode, carriere, durees, ageLiquidation)) {
    abattement = 1.0;
  }

  // Abattu et majoré ne se rencontrent pas : les deux majorations de
  // l'arrêté supposent l'âge du taux plein ou la durée requise dépassés,
  // c'est-à-dire un coefficient d'anticipation déjà revenu à 1.
  if (abattement < 1.0) {
    return abattement;
  }
  const majore = surcotePoints(
    moteur, periode, carriere, trimestres, requis, ageLiquidation, anneeLiquidation,
    trimestresRegime, code, durees,
  );
  // « Il est fait application d'un coefficient de majoration de 13 % » au
  // médecin inapte, ancien déporté ou ancien combattant (CARMF, article 15 de
  // la complémentaire et 12 de l'ASV, depuis 2017), sans dire ce que devient
  // celle de l'âge, qui la passe à soixante-cinq ans : la plus forte des deux.
  const desDispenses = periode.majoration_des_dispenses ?? null;
  return desDispenses !== null && 1.0 + desDispenses > majore
    && (inapteSansCoefficient(moteur, periode, carriere, ageLiquidation)
      || categorieSansCoefficient(moteur, periode, carriere, durees, ageLiquidation))
    ? 1.0 + desDispenses : majore;
}

/**
 * L'âge, l'âge légal de droit commun au moins, où la durée d'assurance atteint
 * la durée requise (`moisDeLaDureeRequise`) ; `null` si elle ne l'atteint pas
 * avant la liquidation. La CARPIMKO majore la pension
 * « lorsque la liquidation de la retraite est ajournée au-delà de l'âge auquel
 * elle aurait pu être liquidée sans abattement » (règlement de 2026, article
 * 5).
 */
export function ageDeLaDureeAtteinte(moteur, periode, carriere, trimestres, requis,
  ageLiquidation, ajoutes = new Map()) {
  const atteinte = moisDeLaDureeRequise(periode, carriere, trimestres, requis, ajoutes);
  if (atteinte === null) {
    return null;
  }
  const age = Math.max(ouvrir.ageOuvertureCommun(moteur, periode, carriere),
    carriere.ageAu(atteinte));
  return carriere.dateDeLAge(age).rang < carriere.dateDeLAge(ageLiquidation).rang ? age : null;
}

/**
 * La durée d'assurance atteinte à une date : celle de la liquidation, à la
 * date `fin`, moins ce que la carrière a validé entre les deux, au mois près,
 * et moins les trimestres que l'exploitant agricole valide sans les avoir
 * faits, l'année où il cesse (`Carriere.trimestresEcoules`).
 */
function dureeAtteinteAu(carriere, trimestres, date, fin) {
  const { lignes } = carriere;
  const aVenir = carriere.trimestresCumules(lignes) - carriere.trimestresCumules(lignes, true);
  return trimestres - aVenir - trimestresDesLignesEntre(carriere, lignes, date, fin);
}

/**
 * La surcote du code des pensions, et celle des régimes spéciaux réformés en 2008,
 * se comptent en durée, depuis le mois où l'âge est révolu, et non en trimestres
 * civils (L. 14, III ; SNCF, décret n° 2008-639, article 13, II et III).
 */
function surcoteEnDuree(periode) {
  return periode.surcote_bareme === "fonction_publique"
    || BAREMES_REGIMES_SPECIAUX.has(periode.bareme_decote);
}

/**
 * Les trimestres de chaque année de la carrière, avec ceux que d'autres périodes
 * y ajoutent (`Durees.ajoutes`), et ceux qui ne tiennent à aucune année.
 */
function dureeParAnnee(carriere, trimestres, ajoutes) {
  const parAnnee = new Map(carriere.trimestresParAnnee(carriere.lignes.filter(
    (ligne) => ligne.annee <= carriere.anneeLiquidation,
  )));
  for (const [annee, nombre] of ajoutes) {
    parAnnee.set(annee, (parAnnee.get(annee) ?? 0) + nombre);
  }
  let horsAnnees = trimestres;
  for (const valides of parAnnee.values()) {
    horsAnnees -= valides;
  }
  return [parAnnee, horsAnnees];
}

/**
 * Le premier mois qui suit l'acquisition de la durée que la surcote requiert,
 * les trimestres d'une année pris depuis janvier ; `null` si la carrière ne
 * l'atteint pas. Les trimestres qui ne tiennent à aucune année (majoration pour
 * enfants, bonifications) sont réputés acquis d'emblée.
 */
function moisDeLaDureeRequise(periode, carriere, trimestres, requis, ajoutes) {
  const [parAnnee, horsAnnees] = dureeParAnnee(carriere, trimestres, ajoutes);
  let acquis = horsAnnees;
  if (acquis >= requis) {
    return SURCOTE_DEPUIS;
  }
  const enDuree = surcoteEnDuree(periode);
  // L'année d'emploi de moins de trois mois ne valide aucun trimestre, mais ses
  // mois comptent dans une durée.
  const annees = new Set(parAnnee.keys());
  for (const ligne of enDuree ? carriere.lignes : []) {
    if (ligne.cotise && ligne.annee <= carriere.anneeLiquidation
        && carriere.partRetenue(ligne.annee) < 0.25) {
      annees.add(ligne.annee);
    }
  }
  for (const annee of [...annees].sort((a, b) => a - b)) {
    const valides = parAnnee.get(annee) ?? 0;
    // Le code des pensions compte sa durée au jour (L. 14, I) : l'année y
    // apporte ses mois, trois par trimestre, depuis son premier mois, et la
    // durée requise est atteinte au mois où ils la complètent, non au
    // trimestre civil (L. 14, III).
    const mois = enDuree ? moisDeLAnnee(carriere, annee) : null;
    const apport = mois === null ? valides : Math.min(4, Math.max(valides, mois[1] / 3));
    if (acquis + apport >= requis - 1e-9) {
      const manquants = requis - acquis;
      return mois === null
        ? new DateMois(annee, 1).plusMois(3 * manquants)
        : mois[0].plusMois(Math.ceil(3 * manquants - 1e-9));
    }
    acquis += apport;
  }
  return null;
}

/**
 * Les trimestres cotisés entre deux dates, `fin` exclue, depuis le mois qui
 * suit l'acquisition de la durée que la surcote requiert : au mois où elle se
 * compte en durée (`surcoteEnDuree`), aux trimestres validés ailleurs.
 */
export function trimestresCotisesAuDelaDeLaDuree(periode, carriere, trimestres, requis, debut,
  fin, ajoutes = new Map()) {
  const atteinte = moisDeLaDureeRequise(periode, carriere, trimestres, requis, ajoutes);
  if (atteinte === null) {
    return 0.0;
  }
  const depuis = atteinte.rang > debut.rang ? atteinte : debut;
  return surcoteEnDuree(periode) ? trimestresCotisesAuMois(carriere, depuis, fin)
    : trimestresDesLignesEntre(
      carriere, carriere.lignes.filter((ligne) => ligne.cotise), depuis, fin);
}

/**
 * Les trimestres que la surcote datée compte, trimestre civil par trimestre
 * civil : `[date, après l'âge du taux majoré, durée totale à son terme]`.
 *
 * Règle de la circulaire Cnav 2018-04 (point 2) : la PÉRIODE DE RÉFÉRENCE
 * commence au plus tard des trois — premier jour du trimestre civil qui
 * suit l'âge légal, premier jour du mois qui suit l'acquisition de la durée
 * requise, 1er janvier 2004 — et s'achève au dernier jour du trimestre
 * civil qui précède la date d'effet. Chaque trimestre civil compte dans la
 * limite des trimestres cotisés de l'année, et au plus `supplementaires` en
 * tout ; chacun prend le taux du barème à sa date. Les trimestres qui ne
 * tiennent à aucune année (majoration pour enfants) sont réputés acquis
 * d'emblée.
 */
export function trimestresDeSurcoteDatee(moteur, periode, carriere, trimestres, requis,
  supplementaires, ageOuverture, ajoutes = new Map()) {
  const anneeLiquidation = carriere.anneeLiquidation;
  const dateLegal = carriere.moisDeLAnniversaire(ageOuverture);
  const enDuree = surcoteEnDuree(periode);
  const trimestreLegal = Math.floor((dateLegal.mois - 1) / 3);
  const debutAge = enDuree
    ? carriere.dateDeLAge(ageOuverture)
    : new DateMois(dateLegal.annee, 1).plusMois(3 * (trimestreLegal + 1));

  const [parAnnee, horsAnnees] = dureeParAnnee(carriere, trimestres, ajoutes);
  const cotisesParAnnee = carriere.trimestresParAnnee(carriere.lignes.filter(
    (ligne) => ligne.cotise && ligne.annee <= anneeLiquidation,
  ));
  // La durée totale au terme de chaque trimestre civil, les trimestres d'une
  // année pris depuis janvier, comme pour la durée requise
  // (`moisDeLaDureeRequise`) : la MSA des non-salariés y lit son seuil de cent
  // soixante-quatre trimestres (`surcote_seuil_de_duree`, D. 732-42, décret
  // n° 2006-1611).
  const dureeAuTrimestre = (date) => {
    let duree = horsAnnees;
    for (const [annee, valides] of parAnnee) {
      if (annee < date.annee) {
        duree += valides;
      } else if (annee === date.annee) {
        duree += Math.min(valides, Math.floor((date.mois - 1) / 3) + 1);
      }
    }
    return duree;
  };
  const debutDuree = moisDeLaDureeRequise(periode, carriere, trimestres, requis, ajoutes);
  if (debutDuree === null) {
    return [];
  }
  let debut = DateMois.depuisRang(Math.max(debutAge.rang, debutDuree.rang, SURCOTE_DEPUIS.rang));
  if ((debut.mois - 1) % 3 && !enDuree) {
    debut = new DateMois(debut.annee, 1).plusMois(3 * (Math.floor((debut.mois - 1) / 3) + 1));
  }
  const fin = carriere.dateLiquidation;
  // L'âge après lequel un trimestre prend le taux majoré est un paramètre de
  // la version que la date d'effet choisit : soixante-cinq ans depuis le
  // décret n° 2006-1611, aucun avant (fiche `surcote_regime_general`).
  const ageMajore = moteur.surcoteBaremes.connait(periode.surcote_bareme ?? "")
    ? moteur.surcoteBaremes.ageMajore(periode.surcote_bareme, fin) : null;
  const date65 = ageMajore === null ? null : carriere.moisDeLAnniversaire(ageMajore);
  const trimestre65 = date65 === null ? Infinity
    : date65.annee * 4 + Math.floor((date65.mois - 1) / 3);

  const dates = [];
  const restants = new Map(cotisesParAnnee);
  let courant = debut;
  while (courant.rang + 2 < fin.rang && dates.length < supplementaires) {
    if ((restants.get(courant.annee) ?? 0) > 0) {
      restants.set(courant.annee, restants.get(courant.annee) - 1);
      const apres65 = courant.annee * 4 + Math.floor((courant.mois - 1) / 3) > trimestre65;
      // Un trimestre de durée prend le taux de son dernier mois : voir le Python.
      dates.push([enDuree ? courant.plusMois(2) : courant, apres65, dureeAuTrimestre(courant)]);
    }
    courant = courant.plusMois(3);
  }
  // Le code des pensions, pour des services achevés avant 2009 : « Le
  // nombre de trimestres correspondant est arrondi à l'entier supérieur »
  // (L. 14, III, rédaction de la loi n° 2003-775, LEGIARTI000006362704 ;
  // décret n° 2003-1306, article 20, II ; décret n° 2004-1056, article 16) :
  // le trimestre entamé de services avant la date d'effet compte, même quand
  // la durée d'assurance, arrondie au trimestre, n'en laisse pas la place :
  // elle n'est que la condition (« supérieure au nombre de trimestres
  // nécessaires »). Depuis la loi n° 2008-1330, seuls les « trimestres
  // entiers cotisés », mais pour les seuls « trimestres d'assurance cotisés et
  // effectués à compter du 1er janvier 2009 » (article 89, III,
  // JORFARTI000019943457) : une pension du 1er janvier 2009, dont le dernier
  // mois de services est décembre 2008, arrondit encore. Le trimestre entamé
  // à cheval sur 2008 et 2009 (décembre et janvier, pension du 1er février
  // 2009), que le texte ne range pas, reste aux trimestres entiers.
  if (enDuree && fin.rang - 1 < SURCOTE_AU_TAUX_DE_2009_DEPUIS.rang && supplementaires > 0
      && courant.rang < fin.rang && courant.rang + 2 >= fin.rang
      && trimestresCotisesAuMois(carriere, courant, fin) > 1e-9) {
    const dernier = DateMois.depuisRang(fin.rang - 1);
    dates.push([dernier, dernier.annee * 4 + Math.floor((dernier.mois - 1) / 3) > trimestre65]);
  }
  return dates;
}

/**
 * La durée d'assurance que le deuxième alinéa de L. 351-1 demande à l'assuré, celle du
 * régime général.
 */
function dureeDuRegimeGeneral(moteur, carriere) {
  return ouvrir.dureeRequise(moteur, periodeDeLiquidation(
    moteur.catalogue.obtenir("regime_general"), carriere.dateLiquidation), carriere)[0];
}

/**
 * Le coefficient de surcote d'une pension en annuités, au barème de sa période : celui des
 * trimestres cotisés après `age` et au-delà de `requis`. `duree` est la durée d'assurance que
 * la surcote lit, `trimestres` la même en trimestres civils, `sansCotisation` les lignes sans
 * cotisation que les régimes spéciaux y comptent au jour, `ajoutes` ce que des périodes sans
 * ligne y ajoutent chaque année (`Durees.ajoutes`).
 *
 * @returns {[number, number|null]} coefficient et fiabilité.
 */
function coefficientDeSurcote(moteur, periode, carriere,
  { duree, trimestres, sansCotisation, ajoutes }, requis, age, ageLiquidation, anneeLiquidation) {
  const enSus = duree - requis;
  if (enSus <= 0 || ageLiquidation < age) {
    return [1.0, null];
  }
  if (periode.surcote_bareme === "banque_de_france") {
    return [coefficientSurcoteBanqueDeFrance(
      moteur, carriere, enSus, age, anneeLiquidation, sansCotisation), null];
  }
  if (periode.surcote_bareme) {
    // Barème DATÉ : chaque trimestre civil de surcote au taux en vigueur quand il a été
    // accompli, depuis le trimestre qui suit l'âge légal (D. 351-1-4).
    return coefficientSurcoteDatee(moteur, periode, carriere, trimestres, requis, enSus, age,
      ajoutes);
  }
  if (BAREMES_REGIMES_SPECIAUX.has(periode.bareme_decote)) {
    // « les trimestres entiers » d'une durée qui « totalise la durée des services » (SNCF,
    // décret n° 2008-639, article 13, II et III).
    return [coefficientSurcoteRegimesSpeciaux(
      moteur, periode, carriere, duree, requis, age, sansCotisation), null];
  }
  return [1.0 + periode.surcote_par_trimestre * Math.min(
    enSus, trimestresCotisesApres(carriere, age, anneeLiquidation)), null];
}

/**
 * Coefficient de surcote des trimestres de `trimestresDeSurcoteDatee`.
 *
 * @returns {[number, number|null]} coefficient et fiabilité.
 */
export function coefficientSurcoteDatee(moteur, periode, carriere, trimestres, requis, supplementaires,
  ageOuverture, ajoutes = new Map()) {
  const dates = trimestresDeSurcoteDatee(
    moteur, periode, carriere, trimestres, requis, supplementaires, ageOuverture, ajoutes);
  if (dates.length === 0) {
    return [1.0, null];
  }
  if (!moteur.surcoteBaremes.connait(periode.surcote_bareme ?? "")) {
    return [1.0 + (periode.surcote_par_trimestre ?? 0.0) * dates.length, null];
  }
  return moteur.surcoteBaremes.coefficient(periode.surcote_bareme, dates, carriere.dateLiquidation,
    periode.surcote_seuil_de_duree ?? null);
}

export function surcotePoints(moteur, periode, carriere, trimestres, requis, ageLiquidation,
  anneeLiquidation, trimestresRegime = 0, code = null, durees = null) {
  const mode = periode.surcote_points;
  if (mode === "aucune") {
    return 1.0;
  }
  if (mode === "rafp") {
    // Le RAFP module sa valeur de service par un barème d'âge, sans taux
    // par trimestre, au mois près : 1,08 à 64 ans, 1,10 à 64 ans et 6 mois,
    // 1,22 à 67, 1,40 à 70 — 1,18 à 64 ans avant mars 2015.
    return majorationRafp(ageLiquidation, carriere.dateDeLAge(ageLiquidation));
  }
  if (mode === "ircantec") {
    const [parLAge, parLaDuree] = majorationsIrcantec(
      moteur, periode, carriere, trimestres, requis, ageLiquidation);
    return 1.0 + parLAge + parLaDuree;
  }
  const taux = periode.surcote_par_trimestre;
  if (!taux) {
    return 1.0;
  }
  if (mode === "regime_general") {
    const ageOuverture = ouvrir.ageOuvertureCommun(moteur, periode, carriere);
    const comptes = durees === null ? trimestres : trimestres - bonificationsHorsSurcote(
      moteur, periode, code, carriere, durees, [code], trimestres, requis, ageOuverture);
    let supplementaires = Math.max(0, comptes - requis);
    if (supplementaires <= 0 || ageLiquidation < ageOuverture
        || ouvrir.droitMilitaire(moteur, periode, carriere) !== null) {
      return 1.0;
    }
    if (periode.surcote_bareme) {
      // Barème DATÉ : chaque trimestre civil de surcote au taux de sa date,
      // depuis le trimestre qui suit l'âge légal, comme la branche en
      // annuités (la CNAVPL, R. 643-8 : 0,75 % avant le 1er septembre 2023,
      // 1,25 % ensuite).
      return coefficientSurcoteDatee(
        moteur, periode, carriere, comptes, requis, supplementaires, ageOuverture,
        durees?.ajoutes,
      )[0];
    }
    supplementaires = Math.min(
      supplementaires,
      trimestresCotisesApres(carriere, ageOuverture, anneeLiquidation),
    );
    return 1.0 + taux * supplementaires;
  }
  if (mode !== "par_age_seul") {
    throw new Error(`surcote_points inconnu : ${mode}`);
  }

  const minimum = periode.surcote_affiliation_minimale_trimestres;
  if (minimum !== null && minimum !== undefined && trimestresRegime < minimum) {
    return 1.0;
  }
  let debut = periode.surcote_age_debut;
  if (periode.surcote_depuis_l_age_legal) {
    // « Après cet âge », celui du premier alinéa de L. 351-1 : l'âge légal
    // de la génération (CARMF et ASV, du 1er janvier au 29 mars 2017).
    debut = ouvrir.ageOuvertureCommun(moteur, periode, carriere);
  } else if (debut === null || debut === undefined) {
    debut = ouvrir.ageTauxPlein(moteur, periode, carriere);
  }
  if (periode.surcote_depuis_la_duree) {
    let parLaDuree = ageDeLaDureeAtteinte(
      moteur, periode, carriere, trimestres, requis, ageLiquidation, durees?.ajoutes,
    );
    const derniere = periode.surcote_age_legal_de_la_base_jusqu_a_la_generation;
    if (parLaDuree !== null && derniere !== null && derniere !== undefined
        && carriere.annee_naissance <= derniere) {
      // « Liquidant leur pension du régime de base sans abattement » (CARPIMKO,
      // statuts de 2015, articles 11, 2°, a, et 12 quater, 1°) : pas avant
      // l'âge légal de la base, celui du premier alinéa de L. 351-1, pour
      // l'assuré.
      const legal = ageLegalDeLAssure(moteur, carriere);
      if (legal !== null) {
        parLaDuree = Math.max(parLaDuree, legal[0]);
      }
    }
    if (parLaDuree !== null) {
      debut = Math.min(debut, parLaDuree);
    }
  }
  let fin = ageLiquidation;
  if (periode.surcote_age_maximum !== null && periode.surcote_age_maximum !== undefined) {
    fin = Math.min(fin, periode.surcote_age_maximum);
  }
  if (periode.surcote_a_l_age_atteint_le) {
    // « Des coefficients correspondant à l'âge atteint par eux au 30 juin
    // 1956 » (Agirc, avenant du 14 juin 1955, article 1er) : qui liquide
    // après ce jour garde la majoration de l'âge qu'il avait alors.
    fin = Math.min(
      fin, moisRevolusAu(carriere, periode.surcote_a_l_age_atteint_le) / MOIS_PAR_AN,
    );
  }
  if (periode.age_table) {
    // La borne que le règlement écrit par génération (la CAVP).
    const borne = moteur.agesRegimes.ageSurcoteMaximum(periode.age_table, carriere.generation);
    if (borne !== null) {
      fin = Math.min(fin, borne);
    }
  }
  // Des trimestres civils ENTIERS : deux mois de plus ne valent rien.
  let ecoules = Math.floor((Math.max(0.0, fin - debut) + 1e-9) * 4);
  if (periode.surcote_trimestres_civils_d_exercice) {
    // « Par trimestre civil entier d'exercice libéral suivant le dernier jour
    // du trimestre civil incluant l'âge » (CARCDSF, statuts de 2011, article
    // 19, I, c) : ni le trimestre de l'âge, ni un trimestre sans exercice.
    const atteint = carriere.moisDeLAnniversaire(debut);
    const suivant = new DateMois(atteint.annee, 1)
      .plusMois(3 * (Math.floor((atteint.mois - 1) / 3) + 1));
    const effet = carriere.dateDeLAge(fin);
    const depuis = periode.surcote_par_trimestre_depuis;
    if (depuis !== null && depuis !== undefined) {
      // « 1 % par trimestre […] accompli avant le 1er janvier 2024, dans la
      // limite de 20 % », « 1,25 % par trimestre […] accompli à compter du
      // 1er janvier 2024, dans la limite de 25 % » (CARCDSF, statuts de 2024,
      // article 35, I, c) : deux taux selon la date du trimestre, chacun sous
      // sa limite.
      const bascule = new DateMois(depuis, 1);
      const maximum = periode.surcote_trimestres_maximum ?? null;
      let avant = trimestresCivilsDExercice(
        moteur, carriere, code, suivant, effet.rang < bascule.rang ? effet : bascule,
      );
      let apres = trimestresCivilsDExercice(
        moteur, carriere, code, suivant.rang > bascule.rang ? suivant : bascule, effet,
      );
      if (maximum !== null) {
        avant = Math.min(avant, maximum);
        apres = Math.min(apres, maximum);
      }
      return 1.0 + periode.surcote_par_trimestre_d_avant * avant + taux * apres;
    }
    ecoules = trimestresCivilsDExercice(moteur, carriere, code, suivant, effet);
  }
  // « Par trimestre séparant le premier jour du trimestre civil suivant celui
  // où le médecin atteint cet âge de la date d'effet », rien « au-delà du
  // premier jour du trimestre civil suivant le soixante-dixième
  // anniversaire » (CARMF, article 15 ; ASV, article 12) : ni le trimestre
  // civil où tombe l'âge, ni les mois d'un trimestre entamé.
  const civil = Boolean(periode.surcote_du_trimestre_civil_suivant);
  const depart = civil ? trimestreCivilSuivant(carriere, debut) : null;
  if (civil) {
    let terme = carriere.dateDeLAge(ageLiquidation);
    if (periode.surcote_age_maximum !== null && periode.surcote_age_maximum !== undefined) {
      const limite = trimestreCivilSuivant(carriere, periode.surcote_age_maximum);
      if (limite.rang < terme.rang) {
        terme = limite;
      }
    }
    ecoules = Math.max(0, Math.floor((terme.rang - depart.rang) / 3));
  }
  if (periode.surcote_trimestres_cotises) {
    // « Pour chaque année pleine COTISÉE dans le présent régime » (CAVAMAC
    // depuis 2024) : le temps écoulé sans cotiser ne compte plus.
    ecoules = Math.min(ecoules, trimestresCotisesApres(carriere, debut, anneeLiquidation));
  }
  if (periode.surcote_trimestres_maximum !== null
      && periode.surcote_trimestres_maximum !== undefined) {
    ecoules = Math.min(ecoules, periode.surcote_trimestres_maximum);
  }
  const pas = Math.max(1, periode.surcote_pas_trimestres ?? 1);
  ecoules -= ecoules % pas;
  if (ecoules <= 0) {
    return 1.0;
  }
  const palier = periode.surcote_palier_age;
  const tauxApres = periode.surcote_par_trimestre_apres_palier;
  if (palier === null || palier === undefined
      || tauxApres === null || tauxApres === undefined) {
    return 1.0 + taux * ecoules;
  }
  // Le second taux vaut « à partir du premier jour du trimestre civil
  // suivant celui où » l'âge du palier est atteint : le trimestre entamé
  // avant lui reste au premier taux.
  const avantPalier = Math.min(
    ecoules,
    Math.max(0, civil
      ? (trimestreCivilSuivant(carriere, palier).rang - depart.rang) / 3
      : Math.ceil((palier - debut - 1e-9) * 4)),
  );
  return 1.0 + taux * avantPalier + tauxApres * (ecoules - avantPalier);
}

/** Le premier jour du trimestre civil qui suit celui où l'âge est atteint. */
function trimestreCivilSuivant(carriere, age) {
  const atteint = carriere.moisDeLAnniversaire(age);
  return new DateMois(atteint.annee, 1).plusMois(3 * (Math.floor((atteint.mois - 1) / 3) + 1));
}

/**
 * Les trimestres civils ENTIERS d'exercice au régime `code`, du premier jour
 * de trimestre civil `debut` à la date `fin`, exclue : ceux dont une ligne
 * cotisée au régime couvre les trois mois. Les mois d'une ligne sont les
 * premiers de l'année, sauf l'année d'entrée (`moisDeLAnnee`), et les siens quand
 * un métier y succède à un autre (`mois_des_statuts`).
 * `code` nul : toute ligne cotisée.
 */
export function trimestresCivilsDExercice(moteur, carriere, code, debut, fin) {
  const auRegime = (ligne) => code === null || coordonner.regimesDe(
    moteur, ligne, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
    ligne.revenu, moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
  ).includes(code);
  let nombre = 0;
  for (let courant = debut; courant.rang + 3 <= fin.rang; courant = courant.plusMois(3)) {
    const lignes = carriere.lignesDe(courant.annee).filter((ligne) => ligne.cotise);
    const successives = lignes.filter((ligne) => ligne.mois_des_statuts.length > 0
      && auRegime(ligne));
    const couvre = (ligne) => {
      const mois = Math.round(carriere.partRetenueLigne(ligne) * 12);
      const premier = (mois === 12 || ligne.annee === carriere.anneeLiquidation)
        ? new DateMois(ligne.annee, 1)
        : new DateMois(ligne.annee, 13 - mois);
      return ligne.mois_des_statuts.length === 0 && mois > 0
        && premier.rang <= courant.rang && courant.rang + 3 <= premier.rang + mois;
    };
    if ((successives.length > 0 && moisDeLAnneeEntre(carriere, courant.annee, courant,
      courant.plusMois(3), successives)[1] === 3)
        || lignes.some((ligne) => couvre(ligne) && auRegime(ligne))) {
      nombre += 1;
    }
  }
  return nombre;
}

/**
 * Les années d'exercice dans le régime `code`, de date à date : les mois des
 * périodes d'activité déclarées dont le statut y cotise, jusqu'à la date
 * d'effet. C'est ce que lit la durée minimale de l'ASV
 * (`exercice_minimum_annees`). Les lignes ne le disent pas toutes : l'année où
 * une période sans emploi commence ou finit n'en a qu'une. Une carrière posée
 * ligne à ligne, sans période déclarée, n'a qu'elles : la somme de leurs
 * fractions d'année.
 *
 * Avec `depuis` (`exercice_compte_depuis`), une année d'avant la première où
 * le métier cotise au régime compte aussi, depuis ce jour : l'ASV, dont les
 * dispositions transitoires (décret n° 71-544, articles 6 et 7 ; n° 75-891,
 * article 9 ; n° 84-254, article 7…) comptent au délai l'exercice sous
 * convention depuis le 1er juillet 1946, sous des conditions d'âge et de
 * cotisation que le modèle ne sait pas : il compte tout, le plus que ces
 * textes puissent compter, et ne refuse donc qu'à bon droit. Sans `depuis`,
 * les seules années où le métier cotise au régime.
 */
export function anneesDExercice(moteur, carriere, code, depuis = null) {
  const debut = depuis ? chrono.moisDe(depuis) : null;
  const premieres = new Map();
  const finDuDecompte = carriere.dateLiquidation.annee;
  const rattachee = (affiliation, annee) => {
    if (moteur.affiliations.regimes(affiliation, annee).includes(code)) {
      return true;
    }
    if (debut === null || annee < debut.annee) {
      return false;
    }
    if (!premieres.has(affiliation)) {
      let premiere = null;
      for (let suivante = annee + 1; suivante <= finDuDecompte; suivante += 1) {
        if (moteur.affiliations.regimes(affiliation, suivante).includes(code)) {
          premiere = suivante;
          break;
        }
      }
      premieres.set(affiliation, premiere);
    }
    const premiere = premieres.get(affiliation);
    return premiere !== null && annee < premiere;
  };
  const emplois = carriere.chronologie
    ? chrono.periodes(carriere.chronologie, carriere.personne)
      .filter((periode) => periode.sorte === chrono.EMPLOI)
    : [];
  if (emplois.length === 0) {
    let annees = 0.0;
    for (const ligne of carriere.lignes) {
      if (ligne.cotise && coordonner.regimesDe(
        moteur, ligne, ligne.annee,
        moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
        ligne.revenu, moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
      ).includes(code)) {
        annees += ligne.fraction_annee;
      } else if (ligne.cotise
          && !moteur.affiliations.regimes(ligne.affiliation, ligne.annee).includes(code)
          && rattachee(ligne.affiliation, ligne.annee)) {
        annees += ligne.annee === debut.annee
          ? Math.min(ligne.fraction_annee, (MOIS_PAR_AN + 1 - debut.mois) / MOIS_PAR_AN)
          : ligne.fraction_annee;
      }
    }
    return annees;
  }
  const effet = carriere.dateLiquidation;
  let mois = 0;
  for (const periode of emplois) {
    let ouverture = chrono.moisDe(periode.debut);
    if (debut !== null && ouverture.rang < debut.rang) {
      ouverture = debut;
    }
    let cloture = periode.fin ? chrono.moisDe(periode.fin) : effet;
    if (cloture.rang > effet.rang) {
      cloture = effet;
    }
    if (cloture.rang < ouverture.rang) {
      continue;
    }
    for (let annee = ouverture.annee; annee <= cloture.annee; annee += 1) {
      if (rattachee(periode.attributs.affiliation, annee)) {
        mois += moisTravailles(annee, ouverture, cloture);
      }
    }
  }
  return mois / MOIS_PAR_AN;
}

/**
 * La majoration du report de la CAFAT, d'avril 1963 à mai 1985 : « Lorsque
 * l'assuré demande son admission à pension après l'âge de soixante […] la
 * pension est majorée de 4 % du salaire moyen utile par année postérieure à
 * ces âges. En aucun cas cette majoration ne pourra dépasser vingt pour cent
 * de la pension liquidée sur la base des points acquis à l'âge de 60 ans […]
 * Le taux de 4 % par an est décomposé en 4 taux trimestriels de 1 % » ; le
 * salaire moyen utile est, « après 1963, celui de la dernière année de
 * salariat » (délibération n° 51 du 20 février 1963, article 5 nouveau),
 * jusqu'à la délibération n° 74 du 22 mai 1985, qui n'ajoute plus que les
 * points ; la majoration remplace donc les points d'après 60 ans, que le
 * texte de 1985 n'aurait pas eu à ajouter s'ils comptaient (lot du
 * 4 décembre, question 26), et la pension est celle des points acquis à
 * l'âge, majorée. De septembre 1961 à mars 1963, la règle de 1963 (question
 * 27). Lectures du dépôt : le trimestre est révolu après l'âge de la
 * version ; la dernière année, les douze derniers mois de salaire au régime,
 * sous le plafond ; la pension à 60 ans, celle des cotisations et des points
 * des années d'avant, celle de l'anniversaire au prorata de ses mois, au
 * rendement et à la valeur de la liquidation. Rend `null` sans report.
 */
export function majorationDuReport(moteur, periode, carriere, droits, code,
  rendement, service) {
  const nom = periode.regles_de_l_anticipation ?? null;
  const jour = nom === null ? null : dateDEffet(carriere);
  const regle = jour === null ? null : moteur.fichesDatees.regle(nom, jour);
  const parametres = regle?.majoration_du_report ?? null;
  if (parametres === null || !regle.age_de_liquidation) {
    return null;
  }
  const age = regle.age_de_liquidation.filter((ligne) => ligne.depuis <= jour)
    .at(-1)?.age ?? null;
  const ageLiquidation = carriere.age_liquidation || 0.0;
  if (age === null) {
    return null;
  }
  if (ageLiquidation <= age + 1e-9) {
    return null;
  }
  const trimestres = Math.floor((ageLiquidation - age) * 4 + 1e-9);
  const lignesDuRegime = (annee) => lignesAuRegime(moteur, carriere, code, carriere.lignesDe(annee));
  // Les douze derniers mois de salaire au régime, chacun sous le plafond.
  const annees = [...new Set([...droits.cotisations, ...droits.points ?? []]
    .filter(([regime]) => regime === code).map(([, annee]) => annee))].sort((a, b) => b - a);
  let reste = 1.0;
  let salaire = 0.0;
  for (const annee of annees) {
    for (const ligne of lignesDuRegime(annee)) {
      if (reste <= 1e-9 || ligne.fraction_annee <= 0) {
        continue;
      }
      const part = Math.min(reste, ligne.fraction_annee);
      const plafond = periode.assiette === "plafonnee"
        ? moteur.macro.plafond_securite_sociale.valeur(annee) * ligne.fraction_annee
        : ligne.revenu;
      salaire += Math.min(ligne.revenu, plafond) * part / ligne.fraction_annee;
      reste -= part;
    }
  }
  // La pension des points acquis à l'âge : l'année de l'anniversaire au
  // prorata des mois qui le précèdent ; le mois de l'anniversaire compte « autant de
  // 30e […] que de jours entre le 1er de ce mois et la date anniversaire ».
  const anniversaire = carriere.moisDeLAnniversaire(age);
  const [cotisationsALAge, pointsALAge] = acquisJusque(
    droits.cotisations, droits.points ?? [], code, anniversaire.annee,
    partDesPremiersMois(carriere, lignesDuRegime(anniversaire.annee), anniversaire.annee,
      anniversaire.mois - 1 + ((carriere.jourDeNaissance ?? 1) - 1) / 30));
  const pensionALAge = cotisationsALAge * (rendement ?? 0.0) + pointsALAge * (service ?? 0.0);
  const parTaux = parametres.par_trimestre * trimestres * salaire;
  const plafond = parametres.plafond_de_la_pension_a_l_age * pensionALAge;
  return {
    trimestres, salaire, cotisationsALAge, pointsALAge, pensionALAge,
    parTrimestre: parametres.par_trimestre,
    montant: Math.min(parTaux, plafond), plafonnee: plafond < parTaux,
  };
}

/**
 * Ce qu'un régime a inscrit jusqu'à une année, dont on ne prend que cette part.
 * @returns {[number, number]} cotisations, points.
 */
function acquisJusque(cotisations, points, code, annee, part) {
  return [cotisations, points].map((droits) => droits
    .filter(([regime, de]) => regime === code && de <= annee)
    .reduce((somme, [, de, inscrit]) => somme + inscrit * (de < annee ? 1.0 : part), 0.0));
}

/**
 * La part des droits d'une année que portent les mois travaillés de ses `premiers` mois. Les
 * mois de ces lignes sont les derniers de l'année d'entrée et les premiers des autres, sauf ceux
 * d'un métier qui en suit ou en précède un autre, placés ; l'année du départ n'en retient que
 * ceux d'avant.
 */
function partDesPremiersMois(carriere, lignes, annee, premiers) {
  const mois = (part) => MOIS_PAR_AN * Math.min(1.0, lignes.reduce(
    (somme, ligne) => somme + part(ligne), 0.0));
  const travailles = mois((ligne) => ligne.fraction_annee);
  const retenus = mois((ligne) => carriere.partRetenueLigne(ligne));
  const places = lignes.flatMap((ligne) => ligne.mois_des_statuts);
  const debutant = annee === carriere.premiereAnnee ? MOIS_PAR_AN - travailles : 0.0;
  const avant = (places.length > 0
    ? places.map(([, debut, duree]) => [debut - 1, duree]) : [[debutant, travailles]])
    .reduce((somme, [debut, duree]) => somme
      + Math.max(0.0, Math.min(duree, premiers - debut)), 0.0);
  return retenus > 0 ? Math.min(1.0, avant / retenus) : 0.0;
}

/** Celles de ces lignes qui cotisent à ce régime. */
function lignesAuRegime(moteur, carriere, code, lignes) {
  return lignes.filter((ligne) => ligne.cotise && coordonner.regimesDe(
    moteur, ligne, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
    ligne.revenu, moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
  ).includes(code));
}

/**
 * Les cotisations que le report majore quand la période ne majore que les
 * points des premières années de cotisation au régime
 * (`surcote_premieres_annees`) : à la Cipav, « uniquement aux points acquis
 * au titre des trente premières années de cotisation » (statuts, article
 * 3.15 ; décret n° 79-262, article 5-2, II). Le texte ne dit pas comment
 * compter une première année incomplète : le décompte est le plus favorable
 * à l'affilié, trente ans de date à date depuis la première cotisation,
 * l'année où ils s'achèvent prise en entier — une année de plus quand la
 * première est partielle. Les années se comptent sur les cotisations et sur
 * les points que le régime a inscrits, selon que l'année a un prix du point
 * ou non, et sur celles que la caisse a dispensées : « les années au titre
 * desquelles l'adhérent a obtenu une exonération ou une réduction de cotisation
 * sont prises en compte » (statuts, article 3.6). Rend `null` quand toutes les
 * années en sont, sinon les `cotisations` et les `points` majorés, et `lesquels`.
 */
export function premieresAnneesMajorees(moteur, periode, carriere, cotisations, code,
  points = []) {
  if (!periode.surcote_premieres_annees) {
    return null;
  }
  const siennes = lignesAuRegime(moteur, carriere, code, carriere.lignes)
    .filter((ligne) => carriere.partRetenueLigne(ligne) > 0.0);
  const annees = [...new Set([
    ...[...cotisations, ...points].filter(([regime]) => regime === code).map(([, annee]) => annee),
    ...siennes.map((ligne) => ligne.annee),
  ])].sort((a, b) => a - b);
  if (annees.length === 0) {
    return null;
  }
  const part = siennes.filter((ligne) => ligne.annee === annees[0])
    .reduce((somme, ligne) => somme + ligne.fraction_annee, 0.0);
  const nombre = periode.surcote_premieres_annees + (part < 1.0 - 1e-9 ? 1 : 0);
  if (annees.length <= nombre) {
    return null;
  }
  const derniere = annees[nombre - 1];
  const [majorees, pointsMajores] = acquisJusque(cotisations, points, code, derniere, 1.0);
  return {
    cotisations: majorees,
    points: pointsMajores,
    lesquels: `des ${periode.surcote_premieres_annees} premières années, de ${annees[0]} à ${derniere}`,
  };
}

/**
 * Les points que le report majore quand la période ne majore que le compte arrêté à l'âge
 * (`surcote_compte_arrete`) : à la CAVEC, « au compte de points arrêté au 31 décembre de
 * l'année du 65e anniversaire » (statuts de 2008, article 3.14), puis « à la fin du
 * trimestre » (arrêté du 9 février 2012), « les points provenant des cotisations versées »
 * ensuite ne bénéficiant pas « de cette majoration ». Même retour que
 * `premieresAnneesMajorees`, `null` quand le compte n'a rien reçu ensuite.
 */
export function compteArreteMajore(moteur, periode, carriere, cotisations, code, points = []) {
  if (!periode.surcote_compte_arrete) {
    return null;
  }
  const { annee, mois } = carriere.moisDeLAnniversaire(periode.surcote_age_debut);
  const dernier = periode.surcote_compte_arrete === "annee" ? 12 : Math.ceil(mois / 3) * 3;
  const part = partDesPremiersMois(carriere,
    lignesAuRegime(moteur, carriere, code, carriere.lignesDe(annee)), annee, dernier);
  if (![...cotisations, ...points].some(([regime, de]) => regime === code
      && (de > annee || (de === annee && part < 1.0 - 1e-9)))) {
    return null;
  }
  const [majorees, pointsMajores] = acquisJusque(cotisations, points, code, annee, part);
  return {
    cotisations: majorees,
    points: pointsMajores,
    lesquels: `acquis au ${dernier === 6 || dernier === 9 ? 30 : 31} `
      + `${NOMS_DE_MOIS[dernier - 1]} ${annee}`,
  };
}

/** Les deux majorations du IV de l'article 16, le 1° puis le 2° — voir `surcotePoints`. */
export function majorationsIrcantec(moteur, periode, carriere, trimestres, requis, ageLiquidation) {
  const ageTauxPlein = ouvrir.ageTauxPlein(moteur, periode, carriere);
  // 1° — le temps écoulé, en trimestres ENTIERS.
  const ecoules = Math.floor(
    (Math.max(0.0, ageLiquidation - ageTauxPlein) + 1e-9) * 4,
  );
  // 2° — la durée cotisée en deçà.
  const ageOuverture = ouvrir.ageOuvertureCommun(moteur, periode, carriere);
  const supplementaires = ageLiquidation < ageOuverture ? 0 : trimestresDeLaFenetreIrcantec(
    carriere, trimestres, requis, ageOuverture, ageTauxPlein, ageLiquidation);
  return [SURCOTE_IRCANTEC_AGE * ecoules, SURCOTE_IRCANTEC_DUREE * supplementaires];
}

/**
 * Coefficients d'anticipation de l'Agirc-Arrco, sous leur forme de barème :
 * un point de pourcentage par trimestre jusqu'à douze, un point et quart
 * jusqu'à vingt, un point trois quarts au-delà — ce dernier palier n'existant
 * que dans la table des âges, qui descend jusqu'à 0,43 pour dix ans.
 */
const PALIERS_ANTICIPATION = [[12, 0.01], [20, 0.0125], [40, 0.0175]];

/** Dernière ligne de la table des âges : dix ans d'anticipation. */
export const COEFFICIENT_ANTICIPATION_PLANCHER = 0.43;

/**
 * La table d'anticipation de l'article 6 de l'annexe I de la convention du
 * 14 mars 1947, une ligne par année d'âge, que l'Agirc a servie jusqu'au
 * 30 juin 1955. Son ajournement est la majoration par âge seul de la période,
 * que l'avenant du 14 juin 1955 garde jusqu'au 30 juin 1956. Voir
 * `liquider._COEFFICIENTS_CONVENTION_1947`.
 */
export const COEFFICIENTS_CONVENTION_1947 = new Map([
  [55, 0.40], [56, 0.47], [57, 0.54], [58, 0.61], [59, 0.66],
  [60, 0.72], [61, 0.76], [62, 0.81], [63, 0.87], [64, 0.93],
]);

/**
 * Majoration par trimestre ENTIER écoulé entre l'âge du taux plein et la
 * liquidation — le 1° du IV de l'article 16 de l'arrêté du 30 décembre 1970.
 * Aucune condition de durée : c'est le temps qui compte.
 */
export const SURCOTE_IRCANTEC_AGE = 0.0075;

/**
 * Majoration par trimestre COTISÉ au-delà de la durée requise, entre l'âge
 * légal et l'âge du taux plein — le 2° du même IV. « En aucun cas une même
 * période ne peut donner lieu à la fois » aux deux.
 */
export const SURCOTE_IRCANTEC_DUREE = 0.00625;

/**
 * Coefficient d'anticipation pour un nombre de trimestres manquants.
 *
 * ``maximum`` est la dernière ligne du barème : vingt trimestres pour la table
 * des trimestres manquants, quarante pour celle des âges. Au-delà, la table ne
 * dit rien et ``null`` est renvoyé. Les trimestres sont comptés en entiers
 * ARRONDIS AU SUPÉRIEUR : le barème est un escalier.
 */
/**
 * Nombre de trimestres arrondi à l'entier supérieur, jamais négatif.
 *
 * Règle de l'article R. 351-27 pour la décote, et celle que la caisse illustre
 * dans son exemple pour les coefficients d'anticipation. La tolérance de 10⁻³
 * évite qu'un flottant tout juste au-dessus d'un entier n'en fasse compter un
 * de plus.
 */
/**
 * Un nombre à `decimales` chiffres au plus, sans les zéros de fin.
 *
 * Certaines valeurs de service sont des barèmes PUBLIÉS à quatre décimales —
 * 1,8026 € à l'Agirc-Arrco —, d'autres sont CALCULÉES et en portent bien
 * davantage. Les tronquer toutes à quatre inventait un écart de vingt-huit
 * centimes entre la formule affichée et le montant de la ligne ; les afficher
 * toutes à six aurait inventé, à l'inverse, une précision que le barème n'a pas.
 * Chacune est donc écrite à la précision qu'elle porte.
 */
function sansZerosInutiles(valeur, decimales) {
  const texte = formatFixe(valeur, decimales);
  return texte.includes(".") ? texte.replace(/\.?0+$/, "") : texte;
}

/**
 * La formule d'un régime en points, telle qu'on doit pouvoir la refaire.
 *
 * Le coefficient multiplie la SOMME des termes, il ne s'y ajoute pas : il
 * vient donc après, et la somme prend ses parenthèses dès qu'elle en compte
 * plusieurs. Sans lui, la formule affichée ne retrouvait pas le montant de la
 * ligne — à dix ans d'anticipation elle en donnait 2,3 fois trop, sans que
 * rien à l'écran ne dise pourquoi.
 *
 * Il se nomme par ce qu'il fait : « coefficient d'anticipation » quand il
 * retire, « coefficient de majoration » quand il ajoute. Un seul régime
 * ajoute — l'Ircantec, dont le IV de l'article 16 de l'arrêté du 30 décembre
 * 1970 majore les points d'une liquidation tardive.
 */
function formulePoints(termes, coefficient) {
  const formule = termes.join(" + ") || "aucun droit";
  if (coefficient === 1.0 || termes.length === 0) {
    return formule;
  }
  const somme = termes.length > 1 ? `(${formule})` : formule;
  const nom = coefficient > 1.0 ? "de majoration" : "d'anticipation";
  return `${somme} × coefficient ${nom} ${formatFixe(coefficient, 4)}`;
}

export function auTrimestreSuperieur(trimestres) {
  return Math.max(0, Math.ceil(Math.round(trimestres * 1000) / 1000));
}

// RAFP — les barèmes actuariels qui modulent la valeur de service selon l'âge
// à la date d'effet, que le conseil d'administration établit (décret
// n° 2004-569, art. 8), chacun avec le premier mois d'effet qu'il régit :
// la délibération du 10 novembre 2005, âge pivot à 60 ans (rapport annuel
// 2012 de l'ERAFP), puis celle du 5 février 2015, au 1er mars 2015, « ≥ 75
// 1,81 » (fiche `rafp_majoration_capital`).
const MAJORATION_RAFP = [
  [new DateMois(2005, 1), {
    60: 1.00, 61: 1.04, 62: 1.08, 63: 1.13, 64: 1.18, 65: 1.23, 66: 1.29,
    67: 1.35, 68: 1.42, 69: 1.49, 70: 1.57, 71: 1.65, 72: 1.74, 73: 1.84,
    74: 1.96, 75: 2.08,
  }],
  [new DateMois(2015, 3), {
    62: 1.00, 63: 1.04, 64: 1.08, 65: 1.12, 66: 1.17, 67: 1.22, 68: 1.28,
    69: 1.33, 70: 1.40, 71: 1.47, 72: 1.54, 73: 1.62, 74: 1.71, 75: 1.81,
  }],
];

// RAFP — les barèmes de conversion de la rente en capital : celui de la
// délibération du 10 novembre 2005, puis celui de la délibération n° 2 du
// 16 décembre 2021, « au 1er janvier 2022 ».
const CONVERSION_CAPITAL_RAFP = [
  [new DateMois(2005, 1), {
    60: 25.98, 61: 25.30, 62: 24.62, 63: 23.92, 64: 23.22, 65: 22.51,
    66: 21.80, 67: 21.08, 68: 20.36, 69: 19.63, 70: 18.90, 71: 18.16,
    72: 17.43, 73: 16.70, 74: 15.97, 75: 15.24,
  }],
  [new DateMois(2022, 1), {
    62: 27.11, 63: 26.34, 64: 25.57, 65: 24.79, 66: 24.02, 67: 23.25,
    68: 22.47, 69: 21.70, 70: 20.92, 71: 20.15, 72: 19.37, 73: 18.61,
    74: 17.84, 75: 17.07,
  }],
];

// Le capital du RAFP versé en deux fois (décret n° 2004-569, art. 9) :
// délibérations n° 3 du 28 mars 2019, n° 5 du 30 avril 2020 et n° 7 du
// 8 février 2024. Le premier mois d'effet, le seuil en points, la première
// fraction en mois de rente, le mois du solde, l'écart maximal à la retraite
// de base (null : aucun).
const FRACTIONNEMENT_RAFP = [
  { debut: new DateMois(2019, 5), seuil: 4600, mois_de_rente: 15, mois_du_solde: 16,
    ecart_maximal: null },
  { debut: new DateMois(2020, 6), seuil: 4600, mois_de_rente: 15, mois_du_solde: 16,
    ecart_maximal: 15 },
  { debut: new DateMois(2024, 4), seuil: 4900, mois_de_rente: 4, mois_du_solde: 5,
    ecart_maximal: 4 },
];

const ORDINAUX = { 5: "cinquième", 16: "seizième" };

function baremeRafp(baremes, dateEffet) {
  let retenu = baremes[0][1];
  for (const [debut, bareme] of baremes) {
    if (debut.rang <= dateEffet.rang) {
      retenu = bareme;
    }
  }
  return retenu;
}

// Entre deux âges entiers, au prorata des mois révolus, sans arrondi ; en
// deçà du premier âge, sa valeur ; au-delà du dernier, la sienne.
function auMois(bareme, ageLiquidation) {
  const ages = Object.keys(bareme).map(Number);
  const premier = Math.min(...ages);
  const dernier = Math.max(...ages);
  const age = Math.min(dernier, Math.max(premier, ageLiquidation));
  const ans = Math.trunc(age + 1e-9);
  if (ans >= dernier) {
    return bareme[dernier];
  }
  const mois = Math.trunc((age - ans) * 12 + 1e-6);
  const bas = bareme[ans];
  return bas + (bareme[ans + 1] - bas) * mois / 12;
}

export function majorationRafp(ageLiquidation, dateEffet) {
  return auMois(baremeRafp(MAJORATION_RAFP, dateEffet), ageLiquidation);
}

export function conversionCapitalRafp(ageLiquidation, dateEffet) {
  return auMois(baremeRafp(CONVERSION_CAPITAL_RAFP, dateEffet), ageLiquidation);
}

export function fractionnementRafp(points, dateEffet, moisApresLaBase) {
  let retenu = null;
  for (const regle of FRACTIONNEMENT_RAFP) {
    if (regle.debut.rang <= dateEffet.rang) {
      retenu = regle;
    }
  }
  if (retenu === null || points < retenu.seuil) {
    return null;
  }
  if (retenu.ecart_maximal !== null && moisApresLaBase > retenu.ecart_maximal) {
    return null;
  }
  return retenu;
}

/**
 * La forme de la prestation du RAFP et ses montants : rente à partir du
 * seuil, capital en deçà, en une fois ou en deux (voir le jumeau Python).
 */
export function prestationRafp(rente, points, seuil, age, dateEffet, moisApresLaBase) {
  if (!(points > 0 && points < seuil)) {
    return { forme: "rente", capital: null, conversion: null, premiere_fraction: null,
      mois_du_solde: null, seuil_du_fractionnement: null };
  }
  const conversion = conversionCapitalRafp(age, dateEffet);
  const capital = rente * conversion;
  const fraction = fractionnementRafp(points, dateEffet, moisApresLaBase);
  if (fraction === null) {
    return { forme: "capital", capital, conversion, premiere_fraction: null,
      mois_du_solde: null, seuil_du_fractionnement: null };
  }
  return { forme: "capital_fractionne", capital, conversion,
    premiere_fraction: rente * fraction.mois_de_rente / 12,
    mois_du_solde: fraction.mois_du_solde, seuil_du_fractionnement: fraction.seuil };
}

// Les mois entre un départ à cet âge et le départ que la personne déclare,
// celui de sa pension de base ; zéro sans départ déclaré.
export function moisApresLeDepart(carriere, age) {
  const acte = carriere.chronologie ? chrono.depart(carriere.chronologie, carriere.personne)
    : null;
  if (acte === null || acte.attributs.age === null || acte.attributs.age === undefined) {
    return 0;
  }
  return Math.max(0, Math.floor((age - Number(acte.attributs.age)) * 12 + 0.5));
}

// Exportée pour la façade des tests seule (`_coefficient_anticipation`).
export function coefficientAnticipation(trimestresManquants, maximum) {
  const manquants = auTrimestreSuperieur(trimestresManquants);
  if (manquants <= 0) {
    return 1.0;
  }
  if (manquants > maximum) {
    return null;
  }
  let coefficient = 1.0;
  let precedent = 0;
  for (const [borne, pas] of PALIERS_ANTICIPATION) {
    const tranche = Math.min(manquants, borne) - precedent;
    if (tranche > 0) {
      coefficient -= tranche * pas;
    }
    precedent = borne;
    if (manquants <= borne) {
      break;
    }
  }
  return Math.max(0.0, coefficient);
}

/** Part de la rémunération que ce régime prend en compte. */
function _assietteDeReference(moteur, periode, ligne) {
  // La prime soumise à retenue n'y est pas : le régime liquide le traitement,
  // et la fiche de la prime dit ce que la pension en fait. Voir le Python.
  if (periode.assiette === "hors_primes") {
    return ligne.revenu * primesSoumises(moteur.macro.paquet).parts(
      ligne.affiliation, ligne.annee, ligne.part_primes).traitement;
  }
  return periode.partDuRevenu(ligne.revenu, ligne.part_primes);
}

/**
 * Les trimestres du 2° de la surcote de l'Ircantec : ceux que l'assuré a
 * cotisés après l'âge d'ouverture et la durée requise, et avant l'âge du taux
 * plein, d'anniversaire à anniversaire, au mois près
 * (`cotisesParmiLesDerniers`). La durée compte les trimestres des enfants
 * (L. 351-1, L. 351-4). La fenêtre que l'âge du taux plein ferme compte son
 * trimestre entamé (article 16, IV, rédaction du 14 septembre 2023).
 */
function trimestresDeLaFenetreIrcantec(carriere, trimestres, requis, ageBas, ageHaut,
  ageLiquidation) {
  const fin = carriere.dateDeLAge(ageLiquidation);
  // L'âge du taux plein ferme la fenêtre quand son anniversaire précède la
  // date d'effet, même si celle-ci tombe au premier mois qui le suit.
  const fermee = carriere.moisDeLAnniversaire(ageHaut).rang < fin.rang;
  const haut = fermee ? carriere.dateDeLAge(ageHaut) : fin;
  const cotises = cotisesParmiLesDerniers(dureeAtteinteAu(carriere, trimestres, haut, fin) - requis,
    carriere.dateDeLAge(ageBas), haut, dureeAuMois(carriere));
  return fermee ? Math.ceil(cotises - 1e-9) : Math.floor(cotises + 1e-9);
}

/**
 * Trimestres cotisés à partir de l'année où l'assuré atteint ``age``. Seuls
 * ceux-là ouvrent droit à la surcote : c'est une récompense du travail
 * prolongé, pas de l'entrée précoce dans la vie active.
 */
function trimestresCotisesApres(carriere, age, anneeLiquidation) {
  return carriere.trimestresCumules(carriere.lignes.filter(
    (ligne) => ligne.cotise && ligne.annee <= anneeLiquidation
      && ligne.annee - carriere.annee_naissance >= age,
  ), true);
}
