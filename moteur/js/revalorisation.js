/**
 * La pension d'aujourd'hui : ce que devient une pension une fois liquidée.
 *
 * En deux phrases : le moteur calcule une pension au jour de la liquidation, et
 * un retraité touche ce qu'elle est devenue depuis, date d'effet après date
 * d'effet ; la page lui montrait la première, ramenée en euros d'aujourd'hui
 * par les prix, comme si elle les avait suivis. Chaque régime est revalorisé
 * ici selon son texte — la valeur du point pour les régimes en points, les
 * coefficients de l'article L. 161-23-1 pour le régime général et les régimes
 * alignés, la péréquation puis les décrets puis L. 161-23-1 pour la fonction
 * publique —, et les cinq systèmes notionnels selon la règle que la page Coût
 * leur prête, `RevalorisationServie`, déplacée ici depuis `cout.js`.
 *
 * Les dates sont des chaînes ISO « AAAA-MM-JJ » : leur ordre alphabétique est
 * l'ordre du calendrier, et c'est tout ce que le module leur demande.
 */

import { premierJanvier } from "./axes.js";
import { REGIME_DE_MAYOTTE } from "./macro.js";
import { DateMois } from "./calendrier.js";
import { RevalorisationStock, SituationFoyer } from "./config.js";
import {
  FICHE_DE_LA_MAJORATION_PROPORTIONNELLE, RCO, complementDifferentiel,
  majorationRetraiteProportionnelle, pensionMajoree,
} from "./droit/completer.js";
import {
  MAJORATION_ENFANTS, dateDEffet, derniereAnnee, majorationDuConjoint, minorationServie,
  minoreSesPensions, partsCommencees, partsDeLaMajoration, partsDesEnfantsDuDepart, partsReunies,
  passageDeMinoration, pointLocal,
} from "./droit/commun.js";
import * as liquider from "./droit/liquider.js";
import { pensionsALEcretement, pensionsEtrangeresServies } from "./droit/etranger.js";
import { conditionDeResidence, foyerEtNet } from "./droit/foyer.js";
import { ageDeLAspa } from "./droit/invalidite.js";
import * as limiteAge from "./droit/limite_age.js";
import { minimumRevise } from "./droit/minimum.js";
import * as minimumIeg from "./droit/minimum_ieg.js";
import * as salaireMinimalIeg from "./droit/salaire_minimal_ieg.js";
import { aideDuTerritoire, complementGarantie, territoireSansGarantie } from "./garantie.js";
import { PENSION_MILITAIRE } from "./pension-militaire.js";
import { Fiabilite, fiabiliteDepuisTexte, nomFiabilite } from "./serie.js";

/** Fin de la péréquation des pensions civiles et militaires. */
export const FIN_PEREQUATION = "2004-01-01";

/** Début de l'article L. 161-23-1 pour la fonction publique et les régimes spéciaux. */
export const DEBUT_REGLE_GENERALE_PUBLIC = "2009-01-01";

/** Le dernier mois dont la péréquation sert le point d'indice. */
const FIN_DU_POINT = moisDuJour(FIN_PEREQUATION).plusMois(-1);

/** Le mois dont le montant total choisit la tranche de 2020. */
export const MOIS_DES_TRANCHES = "2019-12-31";

/** Âge de l'ASPA et de la garantie vieillesse. */
export const MINIMUM_VIEILLESSE_AGE = 65;

export const REGLE_POINT = "point";
export const REGLE_GENERALE = "regime_general";
export const REGLE_FONCTION_PUBLIQUE = "fonction_publique";
export const REGLE_REGIME_SPECIAL = "regime_special";
export const REGLE_POINT_CALEDONIEN = "point_caledonien";
export const REGLE_PAR_DEFAUT = "par_defaut";

/** La caisse des chemins de fer secondaires, qui revalorise ses pensions par ses arrêtés. */
export const REGIME_CHEMINS_FER_SECONDAIRES = "chemins_fer_secondaires";
export const FICHE_REVALORISATION_CHEMINS_FER_SECONDAIRES =
  "revalorisation_chemins_fer_secondaires";

/**
 * Les régimes que L. 16 du code des pensions revalorise, directement ou par renvoi : le statut du
 * personnel de la caisse des mines lui applique ce code (titre II, article 40).
 */
export const REGIMES_FONCTION_PUBLIQUE = new Set([
  "fonction_publique_etat", PENSION_MILITAIRE, "pensions_civiles_1853", "cnracl", "fspoeie",
  "canssm_personnel",
]);

export const REGIMES_REGLE_GENERALE = new Set([
  "regime_general", "avts", "assurances_sociales", "msa_salaries",
  "msa_non_salaries", "rsi", "cancava", "organic", "cssm_mayotte",
  // La rente garantie de l'ancienne CCI de Roubaix est une pension du
  // régime général (décret n° 98-183, art. 5 ; circulaire Cnav n° 34/98, § 325).
  "cci_roubaix",
  // Celle de la Compagnie générale des eaux aussi (décret n° 91-408, art. 10).
  // Leur forfait, servi, suit `FORFAITS_REVALORISES_COMME_LES_PENSIONS`
  // (`PensionServie.coefficient`), avant la règle des régimes spéciaux.
  "compagnie_generale_eaux",
]);

/** Une date ISO, à partir de ses trois nombres. */
export function dateIso(annee, mois, jour) {
  return `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-`
    + String(jour).padStart(2, "0");
}

const plusGrande = (a, b) => (a > b ? a : b);
const plusPetite = (a, b) => (a < b ? a : b);

function ligneDuPaquet([dateEffet, coefficient, superieurA, auPlus, fiabilite]) {
  return {
    date_effet: dateEffet,
    coefficient,
    superieur_a: superieurA,
    au_plus: auPlus,
    fiabilite,
    par_tranche: superieurA !== null || auPlus !== null,
  };
}

function couvre(ligne, mensuel) {
  return (ligne.superieur_a === null || mensuel > ligne.superieur_a)
    && (ligne.au_plus === null || mensuel <= ligne.au_plus);
}

function trier(lignes) {
  return lignes.map(ligneDuPaquet).sort((a, b) => {
    if (a.date_effet !== b.date_effet) return a.date_effet < b.date_effet ? -1 : 1;
    return (a.superieur_a ?? 0) - (b.superieur_a ?? 0);
  });
}

/** Le coefficient cumulé d'une suite de revalorisations, et sa fiabilité. */
export function produit(revalorisations) {
  let coefficient = 1.0;
  let fiabilite = Fiabilite.CERTIFIEE;
  for (const revalorisation of revalorisations) {
    coefficient *= revalorisation.coefficient;
    fiabilite = Math.min(fiabilite, revalorisation.fiabilite);
  }
  return [coefficient, fiabilite];
}

/** Les coefficients qui ont revalorisé les pensions servies, date par date. */
export class RevalorisationsPensions {
  constructor(paquet, macro = null) {
    const contenu = paquet.revalorisation_pensions ?? {};
    this.generales = trier(contenu.generales ?? []);
    this.fonction_publique = trier(contenu.fonction_publique ?? []);
    this.macro = macro;
    this._projetees = [];
  }

  /**
   * Les revalorisations générales parues et, après la dernière, celles que les
   * prix projetés donnent jusqu'à l'année de `jusqua` : chaque 1er janvier, les
   * prix de l'année écoulée (L. 161-25), comme `valeurDuPoint` projette un
   * point. Sans macroéconomie, les seules parues.
   */
  generalesJusqua(jusqua) {
    const annee = Number(jusqua.slice(0, 4));
    const derniere = this.generales.length > 0
      ? Number(this.generales.at(-1).date_effet.slice(0, 4)) : annee;
    if (this.macro === null || annee <= derniere) {
      return this.generales;
    }
    for (let a = derniere + this._projetees.length + 1; a <= annee; a += 1) {
      this._projetees.push(ligneDuPaquet(
        [dateIso(a, 1, 1), this.macro.coefficientPrix(a - 2, a - 1), null, null,
          Fiabilite.MOYENNE]));
    }
    return [...this.generales, ...this._projetees];
  }

  /**
   * Celles qu'a reçues une pension prenant effet à `depuis`, jusqu'à `jusqua`
   * inclus. Voir `retenues` dans `revalorisation.py`.
   */
  static retenues(lignes, depuis, jusqua, inclureDepuis, mensuel2019) {
    const choisies = [];
    for (const ligne of lignes) {
      const effet = ligne.date_effet;
      if (effet > jusqua || effet < depuis || (effet === depuis && !inclureDepuis)) {
        continue;
      }
      if (ligne.par_tranche) {
        if (mensuel2019 === null || mensuel2019 === undefined) {
          throw new Error(
            `la revalorisation du ${effet} dépend du montant total de la retraite `
            + "du mois précédent, qui n'a pas été donné",
          );
        }
        if (!couvre(ligne, mensuel2019)) continue;
      }
      choisies.push(ligne);
    }
    return choisies;
  }

  /** Le coefficient de l'article L. 161-23-1 entre deux dates. */
  generale(depuis, jusqua, inclureDepuis, mensuel2019) {
    return produit(RevalorisationsPensions.retenues(
      this.generalesJusqua(jusqua), depuis, jusqua, inclureDepuis, mensuel2019,
    ));
  }
}

/**
 * Ce qui porte le traitement d'une année, touché au point moyen de ses `mois` premiers mois,
 * jusqu'à la pension qu'il liquide ; `null` avant 1960, où commence la série du point.
 *
 * La pension se calcule sur « le traitement ou la solde soumis à retenue afférents à l'indice
 * […] détenus […] au moment de la cessation des services » (L. 15 du code des pensions,
 * article 17 du décret n° 2003-1306, article 14 du décret n° 2004-1056) : au point du dernier
 * jour, celui du mois d'avant la `radiation`. La PENSION DIFFÉRÉE revalorise ce traitement comme
 * les pensions civiles de la radiation au `paiement`, celui-ci compris et celle-là non ; en
 * 2020, du coefficient de L. 161-25 (L. 25, article 26 du décret n° 2003-1306, article 22 du
 * décret n° 2004-1056).
 *
 * Avant 2004, la `perequation` fait suivre le point à toute pension civile : celui du jour du
 * paiement, celui de décembre 2003 pour une pension payée depuis.
 */
export function coefficientDuDernierTraitement({ minimumGaranti, revalorisationsPensions },
  annee, mois, radiation, paiement, perequation = true) {
  const dernierJour = radiation.plusMois(-1);
  let auPoint = dernierJour;
  if (perequation && paiement.rang <= FIN_DU_POINT.rang) {
    auPoint = paiement;
  } else if (perequation && dernierJour.rang < FIN_DU_POINT.rang) {
    auPoint = FIN_DU_POINT;
  }
  const touche = minimumGaranti.pointMoyen(annee, mois);
  const point = minimumGaranti.pointDuMois(auPoint.annee, auPoint.mois);
  if (touche === null || point === null) {
    return null;
  }
  const [depuis, jusqua] = [radiation, paiement].map((jour) => dateIso(jour.annee, jour.mois, 1));
  const [decrets] = produit(RevalorisationsPensions.retenues(
    revalorisationsPensions.fonction_publique, plusGrande(depuis, FIN_PEREQUATION),
    plusPetite(jusqua, DEBUT_REGLE_GENERALE_PUBLIC), depuis < FIN_PEREQUATION, null,
  ));
  const [generale] = revalorisationsPensions.generale(
    plusGrande(depuis, DEBUT_REGLE_GENERALE_PUBLIC), jusqua,
    depuis < DEBUT_REGLE_GENERALE_PUBLIC, 0.0,
  );
  return point[0] / touche * decrets * generale;
}

/**
 * La dernière année dont la valeur de service d'un point est publiée, au bout
 * de la chaîne de ses fusions ; `null` sans série. Le coût la demande au pont
 * (`revalorisation.derniere_valeur_publiee`, note de décision 0008).
 */
export function derniereValeurPubliee(actuel, code) {
  let courant = code;
  for (let garde = 0; garde < actuel.catalogue.taille + 1; garde += 1) {
    const derniere = actuel.valeursPoint.derniereAnneeServie(courant);
    if (derniere === null) return null;
    const successeur = actuel.catalogue.contient(courant)
      ? actuel.catalogue.obtenir(courant).integre_dans
      : null;
    const reprise = successeur ? actuel.conversionsPoints.fusion(courant, successeur) : null;
    if (reprise === null) return derniere;
    courant = successeur;
  }
  return null;
}

/**
 * La fiche des régimes spéciaux qu'un arrêté à eux a revalorisés au 1er avril
 * 2009 (industries électriques et gazières, SNCF, RATP, Opéra de Paris,
 * Comédie-Française).
 */
export const FICHE_REVALORISATION_REGIMES_SPECIAUX = "revalorisation_regimes_speciaux";

/**
 * Les coefficients que la fiche écrit pour le seul régime `regime`, par date
 * d'effet : « 1,004 » et non 1,01 au 1er avril 2009 (arrêté du 30 avril 2009).
 */
export function coefficientsPropres(moteur, regime) {
  const fiche = moteur.fichesDatees.fiches()[FICHE_REVALORISATION_REGIMES_SPECIAUX];
  return new Map((fiche?.versions ?? [])
    .filter(({ parametres }) => (parametres.regimes ?? []).includes(regime))
    .flatMap(({ parametres }) => Object.entries(parametres.coefficients)));
}

/**
 * Le coefficient des pensions du régime `regime` entre deux dates, et sa
 * fiabilité : la série générale (`RevalorisationsPensions.generale`), où ceux
 * que la fiche écrit pour ce régime remplacent ceux du même jour.
 */
export function generaleDuRegime(moteur, regime, depuis, jusqua, inclureDepuis, mensuel2019) {
  const series = moteur.revalorisationsPensions;
  const propres = coefficientsPropres(moteur, regime);
  return produit(RevalorisationsPensions.retenues(
    series.generalesJusqua(jusqua), depuis, jusqua, inclureDepuis, mensuel2019,
  ).map((ligne) => (propres.has(ligne.date_effet)
    ? { coefficient: Number(propres.get(ligne.date_effet)), fiabilite: Fiabilite.HAUTE }
    : ligne)));
}

/** La règle de chaque régime, appliquée d'une date à une autre. */
/**
 * La fiche des majorations forfaitaires de 1972 à 1982 des pensions prises
 * avant 1975. Voir le Python.
 */
export const FICHE_DES_MAJORATIONS_FORFAITAIRES = "majorations_forfaitaires_1972_1982";

/**
 * Les majorations forfaitaires que reçoit, après sa date d'effet `depart`
 * (AAAA-MM-JJ), la pension `pension` prise avant 1975 : `[jour, taux]`, dans
 * l'ordre. Voir `majorations_forfaitaires` du Python.
 */
export function majorationsForfaitaires(moteur, pension, depart) {
  return majorationsDeLaPension(moteur, pension, depart)
    .map((majoration) => [String(majoration.date), Number(majoration.taux)]);
}

/**
 * Les majorations de la version qui valent pour `pension`, telles que la fiche
 * les écrit. Voir `_majorations_de_la_pension` du Python.
 */
function majorationsDeLaPension(moteur, pension, depart) {
  const regle = moteur.fichesDatees.regle(FICHE_DES_MAJORATIONS_FORFAITAIRES, depart);
  if (!regle) {
    return [];
  }
  return (regle.majorations ?? [])
    .filter((majoration) => majoration.regimes.includes(pension.regime)
      && String(majoration.date) > depart
      && (pension.sur_la_duree_maximum || !majoration.duree_maximum));
}

/**
 * Ce que les majorations forfaitaires de 1972 à 1982 venues jusqu'à `jusqua`
 * (AAAA-MM-JJ) ne donnent pas à la pension `pension` portée à un plancher, aux
 * euros de sa date d'effet `depart` : la part de son montant que le
 * coefficient, qui les porte sur toute la pension, ne mène pas. La pension
 * servie est la plus haute de la pension d'avant les planchers, majorée, et de
 * chaque plancher, des seules majorations que sa version lui donne. Voir
 * `plancher_non_majore` du Python.
 */
export function plancherNonMajore(moteur, pension, depart, jusqua) {
  const planchers = pension.planchers ?? [];
  if (planchers.length === 0) {
    return 0.0;
  }
  const venues = majorationsDeLaPension(moteur, pension, depart)
    .filter((majoration) => String(majoration.date) <= jusqua);
  if (venues.length === 0) {
    return 0.0;
  }
  // Les majorations que ce plancher n'a pas, que le coefficient porte.
  const manquantes = (nature) => {
    let facteur = 1.0;
    for (const majoration of venues) {
      if (!(majoration.planchers ?? []).includes(nature)) {
        facteur *= 1 + Number(majoration.taux);
      }
    }
    return facteur;
  };
  const base = pension.avant_les_planchers ?? 0.0;
  const servie = Math.max(base, ...planchers.map(([, niveau]) => niveau));
  const majoree = Math.max(base,
    ...planchers.map(([nature, niveau]) => niveau / manquantes(nature)));
  return servie - majoree;
}

/**
 * Ce que le maximum du jour de la dernière majoration forfaitaire de 1972 à
 * 1982 venue jusqu'à `jusqua` change à la pension `pension` de date d'effet
 * `depart`, aux euros de ce jour-là : ajouté à `menee`, ce que le coefficient
 * mène, il lui rend `ecretement`, ce que le maximum de sa liquidation en avait
 * retiré, sous le sien ; négatif, il retire ce que le sien ne laisse pas. Le
 * jour de chaque majoration, la pension servie est la plus basse de la pension
 * entière, majorée, et du maximum de ce jour. Voir `maximum_du_jour` du Python.
 */
export function maximumDuJour(servie, pension, anneeLiquidation, depart, menee, ecretement,
  jusqua) {
  const moteur = servie.actuel;
  const venues = majorationsDeLaPension(moteur, pension, depart)
    .map((majoration) => String(majoration.date))
    .filter((jour) => jour <= jusqua);
  if (venues.length === 0) {
    return 0.0;
  }
  const jour = venues.reduce((dernier, quand) => (quand > dernier ? quand : dernier));
  const maximum = liquider.maximumDesPensions(moteur, pension.regime, jour,
    Number(jour.slice(0, 4)));
  if (maximum === null) {
    return 0.0;
  }
  const coefficient = servie.coefficient(pension, anneeLiquidation, depart, jour, null)[0];
  return Math.min(menee + ecretement,
    maximum[0] * (pension.coefficient_du_maximum ?? 1.0) / coefficient) - menee;
}

export class PensionServie {
  constructor(simulateur) {
    this.actuel = simulateur.scenarioActuel;
    this.catalogue = simulateur.catalogue;
    this.revalorisations = simulateur.revalorisations;
  }

  /**
   * La même règle, tirée du moteur du scénario 1 seul : ce qu'une liquidation
   * lit quand elle doit voir une pension déjà servie.
   */
  static duMoteur(moteur) {
    return new PensionServie({
      scenarioActuel: moteur, catalogue: moteur.catalogue,
      revalorisations: moteur.revalorisationsPensions,
    });
  }

  /**
   * Coefficient nominal d'une pension de régime, de `depart` à `jusqua` : sa revalorisation,
   * et ce que change le taux que sa caisse en retient (`minorations`).
   */
  coefficient(pension, anneeLiquidation, depart, jusqua, mensuel2019) {
    const [coefficient, regle, fiabilite] = this.revalorisation(
      pension, anneeLiquidation, depart, jusqua, mensuel2019);
    return [coefficient * passageDeMinoration(...this.minorations(pension, depart, jusqua)),
      regle, fiabilite];
  }

  /**
   * Les parts que la caisse retient de la pension (`minorationServie`), au `depart` et à
   * l'échéance `jusqua` ; jamais à une échéance d'avant sa date d'effet.
   */
  minorations(pension, depart, jusqua) {
    const effet = pension.date_effet ?? depart;
    return [depart, jusqua].map((echeance) => minorationServie(
      this.actuel, pension, plusGrande(echeance, effet), effet));
  }

  /** La seule revalorisation d'une pension de régime, de `depart` à `jusqua`. */
  revalorisation(pension, anneeLiquidation, depart, jusqua, mensuel2019) {
    const code = pension.regime;
    const regime = this.catalogue.obtenir(code);
    if (pension.points_de_la_grille) {
      // LA GRILLE DE L'EXERCICE (ASV, L. 645-5) : la pension servie vaut ses
      // points à la valeur de chaque exercice, que la date de liquidation
      // choisit, et non sa valeur de départ revalorisée (`valeurDeLExercice`).
      // La classe de la pension est celle de sa date d'effet, non celle du
      // jour d'où le coefficient part (`seconde.js` mène une pension datée
      // depuis le départ déclaré). La valeur est celle d'une fiche, à la
      // fiabilité que la liquidation lui donne.
      const fiche = liquider.ficheDeLaGrille(regime);
      const liquidee = pension.date_effet ?? depart;
      const [points, parAnnee] = pension.points_de_la_grille;
      const auDepart = fiche === null ? null : liquider.valeurDeLExercice(
        this.actuel, regime, fiche, depart, liquidee, points, parAnnee);
      const aLEcheance = fiche === null ? null : liquider.valeurDeLExercice(
        this.actuel, regime, fiche, jusqua, liquidee, points, parAnnee);
      if (auDepart !== null && auDepart > 0 && aLEcheance !== null) {
        return [aLEcheance / auDepart, REGLE_POINT, Fiabilite.MOYENNE];
      }
    }
    if (pension.type_calcul === "points" || pension.type_calcul === "mixte") {
      const periode = regime.aLaDate(
        premierJanvier(Math.min(anneeLiquidation, derniereAnnee(regime))));
      const bareme = (periode !== null ? periode.points_de : null) || code;
      // La pension servie vaut ses points à la valeur du jour, à la date d'effet
      // comme à l'échéance : la valeur publiée ou, après le dernier barème, celle
      // que `valeurDuPoint` projette, la même que pour une pension liquidée alors.
      const auDepart = liquider.valeurDuPoint(this.actuel, bareme, depart);
      const aLEcheance = liquider.valeurDuPoint(this.actuel, bareme, jusqua);
      if (auDepart !== null && auDepart[0] > 0 && aLEcheance !== null) {
        const [echelle, fiabiliteEchelle] = this.actuel.conversionsPoints.echelle(
          bareme, anneeLiquidation, Number(jusqua.slice(0, 4)));
        return [echelle * aLEcheance[0] / auDepart[0], REGLE_POINT,
          Math.min(auDepart[1], aLEcheance[1], fiabiliteEchelle)];
      }
    }
    if (REGIMES_FONCTION_PUBLIQUE.has(code)) {
      return this._fonctionPublique(depart, jusqua, mensuel2019);
    }
    const conversion = liquider.PENSIONS_CONVERTIES_EN_RENTE.has(code)
      ? dateIso(regime.aLaDate(premierJanvier(anneeLiquidation)).pension_forfaitaire_annee, 1, 1)
      : null;
    if (conversion !== null && depart < conversion) {
      return this._convertieEnRente(anneeLiquidation, conversion, jusqua, mensuel2019);
    }
    if (liquider.FORFAITS_REVALORISES_COMME_LES_PENSIONS.has(code)) {
      // Le forfait est déjà porté jusqu'au mois d'effet compris
      // (`forfaitALaLiquidation`) : servi, il suit les coefficients des
      // pensions du régime général d'après sa date d'effet (circulaires Cnav
      // n° 83/91, § 125, et n° 34/98, § 325).
      const [coefficient, fiabilite] = this.revalorisations.generale(
        depart, jusqua, false, mensuel2019,
      );
      return [coefficient, REGLE_GENERALE, fiabilite];
    }
    const propre = code === REGIME_CHEMINS_FER_SECONDAIRES
      ? this._cheminsDeFerSecondaires(depart, jusqua, mensuel2019)
      : null;
    if (propre !== null) {
      return propre;
    }
    // LE POINT D'INDICE CALÉDONIEN, que suivent les pensions de sa caisse comme les traitements.
    const [auDepart, aLEcheance] = [depart, jusqua]
      .map((jour) => pointLocal(this.actuel, code, jour));
    if (auDepart !== null) {
      return [aLEcheance[0] / auDepart[0], REGLE_POINT_CALEDONIEN,
        Math.min(auDepart[1], aLEcheance[1])];
    }
    // Ce que le montant du départ contient déjà ne s'y ajoute plus : la hausse du jour même est
    // dans les salaires que ce jour a revalorisés (`departDesRevalorisations`).
    const [depuis, compris] = liquider.departDesRevalorisations(
      this.actuel, pension, moisDuJour(depart));
    if (regime.famille === "special") {
      const [coefficient, fiabiliteSerie] = generaleDuRegime(
        this.actuel, code, depuis, jusqua, compris, mensuel2019,
      );
      const fiabilite = depart < DEBUT_REGLE_GENERALE_PUBLIC ? Fiabilite.ESTIMEE : fiabiliteSerie;
      return [coefficient * salaireMinimalIeg.depuis(pension, depart, jusqua), REGLE_REGIME_SPECIAL,
        fiabilite];
    }
    const [generale, fiabilite] = code === REGIME_DE_MAYOTTE
      ? this._mayotte(depuis, jusqua, mensuel2019)
      : this.revalorisations.generale(depuis, jusqua, compris, mensuel2019);
    // Les majorations forfaitaires de 1972 à 1982 venues jusqu'à l'échéance.
    let coefficient = generale;
    for (const [jour, taux] of majorationsForfaitaires(this.actuel, pension, depart)) {
      if (jour <= jusqua) {
        coefficient *= 1 + taux;
      }
    }
    if (REGIMES_REGLE_GENERALE.has(code)) {
      return [coefficient, REGLE_GENERALE, fiabilite];
    }
    return [coefficient, REGLE_PAR_DEFAUT, Math.min(fiabilite, Fiabilite.MOYENNE)];
  }

  /**
   * La pension d'un régime spécial liquidée avant son transfert, convertie en
   * rente du régime général au jour du transfert (`PENSIONS_CONVERTIES_EN_RENTE`,
   * `liquider.js`). [HYPOTHÈSE] Jusque-là, elle suit les prix, comme la
   * pension supposée égale à la rente ramenée par les prix à sa date d'effet
   * (`forfaitALaLiquidation`), à l'année près : au transfert, elle vaut la rente.
   * Ensuite, les coefficients des pensions du régime général « parus
   * postérieurement » au transfert (circulaire Cnav n° 83/91, § 125).
   */
  _convertieEnRente(anneeLiquidation, conversion, jusqua, mensuel2019) {
    const anneeConversion = Number(conversion.slice(0, 4));
    const anneeFin = Number(jusqua.slice(0, 4));
    if (jusqua < conversion) {
      return [this.actuel.macro.coefficientPrix(anneeLiquidation, anneeFin),
        REGLE_REGIME_SPECIAL, Fiabilite.ESTIMEE];
    }
    const prix = this.actuel.macro.coefficientPrix(anneeLiquidation, anneeConversion);
    const [suite, fiabilite] = this.revalorisations.generale(
      conversion, jusqua, false, mensuel2019);
    return [prix * suite, REGLE_GENERALE, Math.min(fiabilite, Fiabilite.ESTIMEE)];
  }

  /**
   * Le régime des salariés de Mayotte : de 2004 à 2012, les arrêtés de
   * l'article 13 de l'ordonnance n° 2002-411 (« les pensions de vieillesse
   * liquidées avec entrée en jouissance antérieure au [1er avril 2012] sont
   * revalorisées à cette date d'un coefficient égal à [1,021] ») au lieu des
   * revalorisations du régime général de ces dates : chacun pour une pension
   * prenant effet avant sa date, son entrée en jouissance la recevant déjà
   * dans ses salaires (`coefficientRevalorisationDeMayotte`). Avant et après,
   * le régime général (article 13 récrit le 19 décembre 2012 : L. 161-23-1).
   */
  _mayotte(depuis, jusqua, mensuel2019) {
    const arretes = (this.actuel.macro?._revalorisationDeMayotte ?? [])
      .map(([annee, mois, valeur]) => [dateIso(annee, mois, 1), valeur]);
    if (arretes.length === 0) {
      return this.revalorisations.generale(depuis, jusqua, false, mensuel2019);
    }
    const premiere = arretes[0][0];
    const derniere = arretes[arretes.length - 1][0];
    const horsArretes = this.revalorisations.generalesJusqua(jusqua)
      .filter((ligne) => ligne.date_effet < premiere || ligne.date_effet > derniere);
    let [coefficient, fiabilite] = produit(RevalorisationsPensions.retenues(
      horsArretes, depuis, jusqua, false, mensuel2019,
    ));
    for (const [date, valeur] of arretes) {
      if (date > depuis && date <= jusqua) {
        coefficient *= valeur;
        // Lus au Journal officiel : « haute » (`mayotte_revalorisation.csv`).
        fiabilite = Math.min(fiabilite, Fiabilite.HAUTE);
      }
    }
    return [coefficient, fiabilite];
  }

  /**
   * La caisse des chemins de fer secondaires, par les versions de la fiche
   * revalorisation_chemins_fer_secondaires : depuis la nouvelle liquidation du
   * 1er janvier 1954, les coefficients des arrêtés de révision — « les pensions
   * liquidées avec entrée en jouissance antérieure au 1er janvier » de l'année
   * sont multipliées par celui de l'année, deux fractions par an depuis 1984 —,
   * la date d'effet exclue, et aucun en 1954 ni en 1955 ; depuis la reprise par
   * la Cnav (version ouverte, sans coefficient : 1er octobre 1992, L. 715-1), la
   * série du régime général, date d'effet exclue comme au régime général. Avant 1954, la série du régime général, au lieu
   * des indemnités de cherté de vie et de la nouvelle liquidation, qui ne
   * s'écrivent pas en coefficient. `null` sans la fiche.
   */
  _cheminsDeFerSecondaires(depart, jusqua, mensuel2019) {
    const fiche = this.actuel.fichesDatees.fiches()[FICHE_REVALORISATION_CHEMINS_FER_SECONDAIRES];
    const versions = fiche?.versions ?? [];
    const debut = (version) => version.bornes["pension.echeance"][0];
    const nouvelleLiquidation = versions.find((v) => v.parametres.nouvelle_liquidation);
    const cnav = versions.find((v) => v.bornes["pension.echeance"][1] === null
      && v.parametres.coefficients === undefined);
    if (!nouvelleLiquidation || !cnav) {
      return null;
    }
    const propreDepuis = debut(nouvelleLiquidation);
    const propreJusqua = debut(cnav);
    const generales = RevalorisationsPensions.retenues(
      this.revalorisations.generalesJusqua(jusqua), depart, jusqua, true, mensuel2019,
    ).filter((ligne) => ligne.date_effet < propreDepuis
      // Reprise par la Cnav « dans les mêmes conditions » que le régime
      // général : la revalorisation du jour d'effet n'est pas servie.
      || (ligne.date_effet >= propreJusqua && ligne.date_effet > depart));
    let [coefficient, fiabilite] = produit(generales);
    fiabilite = Math.min(fiabilite, Fiabilite.HAUTE);
    for (const version of versions) {
      for (const [jour, valeur] of Object.entries(version.parametres.coefficients ?? {})) {
        if (jour > depart && jour <= jusqua && jour >= propreDepuis && jour < propreJusqua) {
          coefficient *= valeur;
          fiabilite = Math.min(fiabilite, Fiabilite.HAUTE);
        }
      }
    }
    if (depart < propreDepuis) {
      fiabilite = Fiabilite.ESTIMEE;
    }
    return [coefficient, REGLE_REGIME_SPECIAL, fiabilite];
  }

  /**
   * La péréquation d'un mois (`DateMois`) à un autre : la pension suit le traitement de
   * l'indice, du point qu'elle a déjà à celui de l'échéance, et, avant 1960, où commence la
   * série du point, le salaire moyen, comme le dernier traitement.
   */
  _perequation(depart, fin) {
    const { minimumGaranti, macro } = this.actuel;
    const premiere = minimumGaranti.premiereAnneeDuPoint;
    const salaires = macro.coefficientRevalorisationSalaires(depart.annee,
      Math.min(Math.max(depart.annee, premiere), fin.annee));
    if (fin.annee < premiere) {
      return salaires;
    }
    const auDepart = depart.annee < premiere ? new DateMois(premiere, 1) : depart;
    const [avant, apres] = [auDepart, fin].map(
      ({ annee, mois }) => minimumGaranti.pointDuMois(annee, mois)[0]);
    return salaires * apres / avant;
  }

  _fonctionPublique(depart, jusqua, mensuel2019) {
    let coefficient = 1.0;
    let fiabilite = Fiabilite.CERTIFIEE;
    if (depart < FIN_PEREQUATION) {
      const echeance = moisDuJour(jusqua);
      coefficient *= this._perequation(moisDuJour(depart),
        echeance.rang > FIN_DU_POINT.rang ? FIN_DU_POINT : echeance);
      fiabilite = Fiabilite.MOYENNE;
    }
    const [decrets, fiabiliteDecrets] = produit(RevalorisationsPensions.retenues(
      this.revalorisations.fonction_publique, plusGrande(depart, FIN_PEREQUATION),
      plusPetite(jusqua, DEBUT_REGLE_GENERALE_PUBLIC), true, null,
    ));
    const [generale, fiabiliteGenerale] = this.revalorisations.generale(
      plusGrande(depart, DEBUT_REGLE_GENERALE_PUBLIC), jusqua, true, mensuel2019,
    );
    return [coefficient * decrets * generale, REGLE_FONCTION_PUBLIQUE,
      Math.min(fiabilite, fiabiliteDecrets, fiabiliteGenerale)];
  }
}

/**
 * Ce que valent, au premier jour du mois `jusqua`, des pensions liquidées au
 * premier jour du mois `depart` (deux `DateMois`) : chacune menée par la règle
 * de son régime. C'est ce qu'un départ suivant voit servi (`droit/departs.js`) :
 * le minimum contributif s'écrête sur les pensions du mois de sa date d'effet
 * (R. 173-7). Voir `mener_au_mois` dans le Python.
 */
export function menerAuMois(moteur, pensions, depart, jusqua) {
  const servie = PensionServie.duMoteur(moteur);
  const debut = dateIso(depart.annee, depart.mois, 1);
  const fin = dateIso(jusqua.annee, jusqua.mois, 1);
  if (fin <= debut) {
    return pensions.map((pension) => pension.montant);
  }
  let mensuel2019 = null;
  if (debut <= "2020-01-01" && "2020-01-01" <= fin) {
    let somme = 0;
    for (const p of pensions) {
      if (debut <= MOIS_DES_TRANCHES) {
        const jusqu2019 = servie.coefficient(p, depart.annee, debut, MOIS_DES_TRANCHES, null)[0];
        somme += p.montant * jusqu2019 + liquideeANouveauALEcheance(
          servie, p, depart.annee, debut, p.montant, jusqu2019, MOIS_DES_TRANCHES, null)
          + bonificationAuPlafondALEcheance(moteur, servie, p, depart.annee, debut, jusqu2019,
            MOIS_DES_TRANCHES, null);
      }
    }
    mensuel2019 = somme / 12.0;
  }
  // La liquidation à nouveau (`liquideeANouveauALEcheance`) et la bonification
  // des navigants au plafond du jour (`bonificationAuPlafondALEcheance`)
  // s'ajoutent.
  return pensions.map((p) => {
    const coefficient = servie.coefficient(p, depart.annee, debut, fin, mensuel2019)[0];
    return p.montant * coefficient + liquideeANouveauALEcheance(
      servie, p, depart.annee, debut, p.montant, coefficient, fin, mensuel2019)
      + bonificationAuPlafondALEcheance(moteur, servie, p, depart.annee, debut, coefficient,
        fin, mensuel2019);
  });
}

/**
 * Ce qui mène la pension d'un régime servi de son départ à l'échéance : sa revalorisation,
 * et le passage du taux que sa caisse en retenait à celui qu'elle en retient. Voir
 * `RegimeServi.coefficient_servi` du Python.
 */
export function coefficientServi(r) {
  return r.coefficient * passageDeMinoration(r.minoration_au_depart ?? 0.0, r.minoration ?? 0.0);
}

/** Les parts que la caisse retient de la pension servie `r`, quand elle en retient une. */
export function minorationsServies(r) {
  return r.minoration_au_depart || r.minoration
    ? { minoration_au_depart: r.minoration_au_depart, minoration: r.minoration } : {};
}

/**
 * Ce qu'une pension de régime sert à l'échéance : son montant du départ mené
 * par son coefficient, et ce que les révisions y retirent ou y ajoutent. Voir
 * `RegimeServi.aujourd_hui` du Python.
 */
export function servieALEcheance(r) {
  return (r.au_depart - (r.conjoint_au_depart ?? 0.0)) * coefficientServi(r) - (r.revision ?? 0.0)
    - (r.plancher_non_majore ?? 0.0) + (r.maximum_du_jour ?? 0.0)
    + (r.majoration ?? 0.0) + (r.relevement ?? 0.0) + (r.plans ?? 0.0) + (r.pmr ?? 0.0)
    + (r.a_nouveau ?? 0.0) + (r.bonification ?? 0.0) + (r.conjoint ?? 0.0);
}

/**
 * Ce que la liquidation à nouveau d'une pension ajoute à l'échéance `fin`, en
 * euros de l'échéance : le montant de son jour, mené de ce jour à `fin` par le
 * coefficient de la pension, moins la pension servie menée de même, quand il
 * la passe ce jour-là ; rien avant ce jour, ni pour une pension qui prend
 * effet ce jour-là ou après. Le montant de ce jour est en euros de son année,
 * les salaires revalorisés jusqu'à elle : la revalorisation de ce jour ne s'y
 * ajoute pas.
 */
export function liquideeANouveauALEcheance(servie, pension, anneeLiquidation, debut, montant,
  coefficient, fin, mensuel2019) {
  if (pension.paliers && pension.paliers.length > 0) {
    return paliersALEcheance(pension.paliers, debut, montant, coefficient, fin);
  }
  if (!pension.liquidee_a_nouveau) {
    return 0.0;
  }
  const [le, nouveau] = pension.liquidee_a_nouveau;
  if (debut >= le || le > fin || montant <= 0) {
    return 0.0;
  }
  const [auJour] = servie.coefficient(pension, anneeLiquidation, debut, le, mensuel2019);
  const servieCeJour = montant * auJour;
  if (nouveau <= servieCeJour) {
    return 0.0;
  }
  return (nouveau - servieCeJour) * coefficient / auJour;
}

/**
 * Ce que le plafond « en vigueur » change à la bonification pour enfants d'une
 * pension des navigants liquidée de 2005 au 31 octobre 2023, à l'échéance
 * `fin`, en euros de l'échéance (R. 426-16-1 du code de l'aviation civile,
 * rédactions de 2005 à 2018 ; `liquider.bonifierPourEnfants`) : la
 * bonification servie est la part `part` du plafond annuel de l'année de
 * l'échéance, au lieu de celle du départ menée par le coefficient de la
 * pension. Depuis `depuis`, le 1er novembre 2023, R. 6527-45 du code des
 * transports la fixe au plafond de la date d'effet : celle qui était servie
 * la veille suit ensuite la revalorisation de la pension. Rien pour une
 * autre pension.
 */
export function bonificationAuPlafondALEcheance(moteur, servie, pension, anneeLiquidation,
  debut, coefficient, fin, mensuel2019) {
  if (!pension.bonification_au_plafond) {
    return 0.0;
  }
  const [part, depuis] = pension.bonification_au_plafond;
  const plafond = moteur.macro.plafond_securite_sociale;
  const auDepart = part * plafond.valeur(anneeLiquidation);
  if (fin < depuis) {
    return part * plafond.valeur(Number(fin.slice(0, 4))) - auDepart * coefficient;
  }
  const derniere = Number(depuis.slice(0, 4)) - (depuis.slice(5) === "01-01" ? 1 : 0);
  const [aLaVeille] = servie.coefficient(pension, anneeLiquidation, debut,
    precedent(depuis), mensuel2019);
  return (part * plafond.valeur(derniere) / aLaVeille - auDepart) * coefficient;
}

/** Le mois (DateMois) du jour `jour` (AAAA-MM-JJ). */
function moisDuJour(jour) {
  return new DateMois(Number(jour.slice(0, 4)), Number(jour.slice(5, 7)));
}

/** Le jour qui précède `jour` (AAAA-MM-JJ). */
function precedent(jour) {
  const date = new Date(`${jour}T00:00:00Z`);
  date.setUTCDate(date.getUTCDate() - 1);
  return date.toISOString().slice(0, 10);
}

/**
 * Ce que les paliers d'une pension ajoutent à l'échéance `fin` : le montant du
 * dernier palier atteint, aux euros de la date d'effet, moins la pension servie
 * au départ, quand il la passe — celle qu'un minimum a déjà relevée n'y gagne
 * que ce qui le passe —, mené par le coefficient de la pension. L'accroissement
 * du code de 1964 accordé par quarts (loi n° 64-1339, articles 4 et 5 ;
 * `liquider.liquidationParQuarts`).
 */
function paliersALEcheance(paliers, debut, montant, coefficient, fin) {
  let atteint = null;
  for (const [jour, aLEffet] of paliers) {
    if (jour > debut && jour <= fin) {
      atteint = aLEffet;
    }
  }
  return atteint === null ? 0.0 : Math.max(0.0, atteint - montant) * coefficient;
}

/** Le système 1 aujourd'hui : ce que le droit sert, régime par régime. */
export class ActuelAujourdhui {
  constructor(champs) {
    Object.assign(this, champs);
  }

  get pension_annuelle() {
    let total = 0;
    for (const r of this.regimes) {
      if (!r.hors_repartition) total += r.aujourd_hui;
    }
    return total + this.majoration_servie + this.minimum_vieillesse;
  }

  /** La majoration pour enfants d'aujourd'hui, celle des enfants venus depuis comprise. */
  get majoration_servie() {
    return this.majoration_enfants * this.coefficient_majoration
      + (this.majoration_commencee ?? 0.0);
  }

  get pension_hors_repartition() {
    let total = 0;
    for (const r of this.regimes) {
      if (r.hors_repartition) total += r.aujourd_hui;
    }
    return total;
  }
}

/**
 * Ce que l'étape « faire vivre » écrit : les pensions du système 1 menées à
 * une échéance, dont l'année donne les euros de tous les montants. Son schéma :
 * `data/reference/etapes/faire_vivre.yaml`.
 */
export class Revalorisee {
  constructor(champs) {
    Object.assign(this, champs);
  }

  /**
   * La majoration pour enfants servie à l'échéance : celle du départ, menée par son
   * coefficient, et celle des enfants qui ont eu depuis l'âge de compter.
   */
  get majoration_servie() {
    return this.majoration_enfants * this.coefficient_majoration
      + (this.majoration_commencee ?? 0.0);
  }

  /** Ce que chaque régime de répartition sert à l'échéance, sa part de la
   *  majoration pour enfants comprise : des couples de son code et de son montant. */
  get parRegime() {
    const isoles = new Set(this.regimes.filter((r) => r.hors_repartition).map((r) => r.regime));
    return partsReunies([...this.regimes.map((r) => [r.regime, r.aujourd_hui]),
      ...this.majorations_par_regime]).filter(([code]) => !isoles.has(code));
  }

  /** La revalorisation, telle que le schéma de l'étape la décrit. */
  donnees() {
    return {
      schema_version: 1,
      personne: this.personne,
      date: dateIso(this.annee, 12, 31),
      regimes: this.regimes.map((r) => ({
        regime: r.regime, coefficient: r.coefficient,
        ...minorationsServies(r),
        regle: r.regle,
        fiabilite: nomFiabilite(r.fiabilite), revision: r.revision ?? 0.0,
        majoration_exceptionnelle: r.majoration ?? 0.0,
        relevement_des_exploitants: r.relevement ?? 0.0,
        ...(r.plancher_non_majore ? { plancher_non_majore: r.plancher_non_majore } : {}),
        ...(r.maximum_du_jour ? { maximum_du_jour: r.maximum_du_jour } : {}),
        ...((r.conjoint || r.conjoint_au_depart)
          ? { majoration_conjoint_a_charge: r.conjoint } : {}),
        ...(r.plans ? { plans_de_revalorisation: r.plans } : {}),
        ...(r.pmr ? { pension_majoree_de_2009: r.pmr } : {}),
        ...(r.a_nouveau ? { liquidee_a_nouveau: r.a_nouveau } : {}),
        ...(r.bonification ? { bonification_au_plafond: r.bonification } : {}),
      })),
      majoration: this.coefficient_majoration,
      ...(this.majoration_commencee
        ? { majoration_commencee: this.majoration_commencee } : {}),
      mensuel_decembre_2019: this.mensuel_decembre_2019,
      fiabilite: nomFiabilite(this.fiabilite),
    };
  }
}

/**
 * La pension `montant`, de date d'effet `debut`, menée à `quand` par son
 * coefficient, sa majoration pour conjoint à charge à part : celle de `quand`,
 * nominale, au lieu de celle du départ menée. Voir `avec_le_conjoint` du Python.
 */
export function avecLeConjoint(pension, debut, montant, coefficient, quand) {
  if (!pension.conjoint || pension.conjoint.length === 0) {
    return montant * coefficient;
  }
  const auDepart = majorationDuConjoint(pension.conjoint, debut);
  return (montant - auDepart) * coefficient + majorationDuConjoint(pension.conjoint, quand);
}

/**
 * L'étape « faire vivre » (docs/architecture.md, § 7.4) : les pensions du
 * système 1 menées jusqu'en `annee` — l'année courante par défaut. Rien n'est
 * recalculé de la carrière : seuls les montants de chaque régime sont
 * revalorisés, selon la règle de leur texte. Une revalorisation ne relance
 * jamais la liquidation. Quand les régimes liquident à des dates différentes
 * (`droit/departs.js`), chaque pension part de SA date d'effet et de son
 * montant à cette date ; celle qui n'est pas encore servie à l'échéance n'y
 * est pas. L'année d'un départ à venir se lit au départ, ou, `enDecembre`, à sa fin.
 * Pour la réversion d'un mort le jour `deces`, la pension d'un fonctionnaire s'arrête à ce jour.
 */
export function faireVivre(simulateur, carriere, resultat, annee = null,
  { enDecembre = false, deces = null } = {}) {
  const parametres = simulateur.parametres;
  const an = annee === null ? parametres.annee_courante : annee;
  const servie = new PensionServie(simulateur);
  const liquidation = carriere.anneeLiquidation;
  const depart = dateIso(liquidation, carriere.dateLiquidation.mois, 1);
  const isoler = parametres.isoler_capitalisation;
  // Chaque pension, son année de liquidation, sa date d'effet et son montant
  // à cette date : ceux du départ, sauf pour une pension datée.
  const datee = (p) => (p.date_effet == null
    ? [p, liquidation, depart, p.montant]
    : [p, Number(p.date_effet.slice(0, 4)), p.date_effet, minimumIeg.depuisSonEffet(p)]);
  const toutes = resultat.pensions_par_regime.map(datee);
  const finDAnnee = dateIso(an, 12, 31);
  const aVenir = new Set(toutes
    .filter(([p, , debut]) => p.date_effet != null && debut > finDAnnee)
    .map(([p]) => p.regime));
  const datees = toutes.filter(([p]) => !aVenir.has(p.regime));
  // L'année d'un départ à venir se lit le jour où la dernière de ces pensions
  // prend effet, et non au 31 décembre : ce que la réversion et le cumul en
  // tirent est la pension du départ, avant le relèvement d'un 1er novembre.
  const fin = an === liquidation && an > parametres.annee_courante && !enDecembre
    ? datees.reduce((dernier, [, , debut]) => (debut > dernier ? debut : dernier), depart)
    : finDAnnee;
  // La réversion lit « la pension obtenue par le fonctionnaire […] au jour de son décès » (L. 38 du
  // code des pensions) ; celle des autres régimes, à la fin de l'année du décès (leurs fiches).
  const echeanceDe = (p, debut) => (deces !== null && REGIMES_FONCTION_PUBLIQUE.has(p.regime)
    ? plusGrande(debut, plusPetite(deces, fin)) : fin);
  const pensions = datees.map(([p]) => p);
  // Ce qui ramène le montant d'une pension datée, en euros du départ, à son
  // montant à sa date d'effet : la part de la majoration qu'elle porte se
  // ramène de même.
  const aLEffet = new Map(resultat.pensions_par_regime.map((p) => [p.regime,
    minimumIeg.surLeDepart(p)]));
  const horsRepartition = (p) => isoler
    && Boolean(simulateur.catalogue.obtenir(p.regime).hors_repartition);
  let majoration = 0;
  for (const a of resultat.avantages_appliques) {
    if (a.code === MAJORATION_ENFANTS) {
      majoration += a.montant;
    }
  }
  // La part de chaque régime dans la majoration pour enfants, plafond compris.
  const partsMajoration = partsDeLaMajoration(resultat.avantages_appliques);

  // Des parts du départ, menées chacune par le coefficient du régime qui la porte.
  const mener = (parts, coefficients) => {
    const parRegime = new Map();
    pensions.forEach((p, rang) => { parRegime.set(p.regime, coefficients[rang]); });
    for (const code of aVenir) parRegime.set(code, 0.0);
    return parts.map(([code, part]) => [code, part * (aLEffet.get(code) ?? 1.0)
      * (parRegime.has(code) ? parRegime.get(code) : 1.0)]);
  };

  const coefficientMoyen = (coefficients) => {
    let masse = 0;
    let pondere = 0;
    pensions.forEach((p, rang) => {
      if (horsRepartition(p)) return;
      masse += p.montant;
    });
    if (masse <= 0) return 1.0;
    pensions.forEach((p, rang) => {
      if (horsRepartition(p)) return;
      pondere += p.montant * coefficients[rang];
    });
    return pondere / masse;
  };

  // Chaque part suit le régime qui la porte ; sans parts, la moyenne. Celle des
  // enfants qui ne sont plus à charge à `quand` est retirée.
  const coefficientDeLaMajoration = (coefficients, quand) => {
    let masse = 0;
    for (const [, part] of partsMajoration) masse += part;
    if (masse <= 0) return coefficientMoyen(coefficients);
    let pondere = 0;
    for (const [, part] of mener(
      partsDesEnfantsDuDepart(resultat.avantages_appliques, quand), coefficients)) {
      pondere += part;
    }
    return pondere / masse;
  };

  // Celle des enfants qui ont eu depuis le départ l'âge que leur régime demande, à
  // `quand` : la date d'effet ne la servait pas.
  const commencee = (coefficients, quand) => mener(
    partsCommencees(resultat.avantages_appliques, quand), coefficients)
    .reduce((somme, [, part]) => somme + part, 0.0);

  // Les deux, régime par régime ; sans parts, à proportion de ce que chacun sert.
  const majorationsParRegime = (coefficients, quand) => {
    const masse = partsMajoration.reduce((somme, [, part]) => somme + part, 0.0);
    const enRepartition = (p) => (horsRepartition(p) ? 0.0 : p.montant);
    const portees = masse > 0
      ? mener(partsDesEnfantsDuDepart(resultat.avantages_appliques, quand), coefficients)
      : pensions.map((p, rang) => [p.regime, enRepartition(p) * coefficients[rang]]);
    const entiere = masse > 0
      ? masse : pensions.reduce((somme, p) => somme + enRepartition(p), 0.0);
    return [
      ...(entiere > 0 ? portees : []).map(([code, part]) => [code, part * majoration / entiere]),
      ...mener(partsCommencees(resultat.avantages_appliques, quand), coefficients)];
  };

  // Ce que le plancher de la pension n'a pas des majorations forfaitaires
  // venues à `quand`, et ce que le maximum du jour de la dernière y change, en
  // euros de ce jour, et le coefficient de la pension servie, que la majoration
  // pour enfants suit. Voir `au_plancher` du Python.
  const auPlancher = (pension, a, debut, montant, coefficient, quand) => {
    const nonMajore = plancherNonMajore(servie.actuel, pension, debut, quand);
    const sansConjoint = montant - majorationDuConjoint(pension.conjoint, debut);
    const auMaximum = maximumDuJour(servie, pension, a, debut, sansConjoint - nonMajore,
      (pension.ecretement_du_maximum ?? 0.0) * aLEffet.get(pension.regime), quand);
    if (!nonMajore && !auMaximum) {
      return [0.0, 0.0, coefficient];
    }
    return [nonMajore * coefficient, auMaximum * coefficient,
      coefficient * (1.0 - (nonMajore - auMaximum) / sansConjoint)];
  };

  // Ce que le minimum de pension des industries électriques et gazières, revu chaque
  // année, retire ou ajoute un jour à cette pension menée jusque-là ; rien aux autres. Ses
  // ressources sont celles de la carrière liquidée : la limite d'âge en a radié l'agent.
  const liquidee = pensions.some((p) => p.annees_du_minimum)
    ? limiteAge.radier(simulateur.scenarioActuel, carriere) : carriere;
  const minimumDesIeg = (menee, jour) => minimumIeg.revision(simulateur.scenarioActuel,
    liquidee, minimumIeg.duResultat(liquidee, resultat), menee, jour);

  // Une pension qui prend effet en janvier 2020 n'était pas servie en
  // décembre : le montant du mois précédent était nul.
  let mensuel2019 = null;
  const premier = datees.reduce((plusTot, [, , debut]) => (debut < plusTot ? debut : plusTot),
    datees.length > 0 ? datees[0][2] : depart);
  if (premier <= "2020-01-01" && "2020-01-01" <= fin) {
    const jusqu2019 = datees.map(([p, a, debut]) => (debut <= MOIS_DES_TRANCHES
      ? servie.coefficient(p, a, debut, MOIS_DES_TRANCHES, null)[0]
      : 0.0));
    const planchers2019 = datees.map(([p, a, debut, montant], rang) => auPlancher(
      p, a, debut, montant, jusqu2019[rang], MOIS_DES_TRANCHES));
    let somme = 0;
    datees.forEach(([p, a, debut, montant], rang) => {
      somme += avecLeConjoint(p, debut, montant, jusqu2019[rang], MOIS_DES_TRANCHES)
        - planchers2019[rang][0] + planchers2019[rang][1]
        + (debut <= MOIS_DES_TRANCHES ? liquideeANouveauALEcheance(servie, p, a, debut, montant,
          jusqu2019[rang], MOIS_DES_TRANCHES, null)
          + bonificationAuPlafondALEcheance(simulateur, servie, p, a, debut, jusqu2019[rang],
            MOIS_DES_TRANCHES, null)
          - minimumDesIeg({ regime: p.regime, coefficient: jusqu2019[rang],
            aujourd_hui: montant * jusqu2019[rang] }, MOIS_DES_TRANCHES) : 0.0);
    });
    const servis2019 = planchers2019.map(([, , servi]) => servi);
    mensuel2019 = (somme + (majoration * coefficientDeLaMajoration(servis2019, MOIS_DES_TRANCHES)
      + commencee(servis2019, MOIS_DES_TRANCHES))) / 12.0;
  }

  const regimes = [];
  // Le coefficient de chaque pension servie, que la majoration pour enfants suit.
  const coefficients = [];
  let fiabilite = Fiabilite.CERTIFIEE;
  for (const [pension, a, debut, montant] of datees) {
    const echeance = echeanceDe(pension, debut);
    const [mene, regle, fiabiliteRegime] = servie.revalorisation(
      pension, a, debut, echeance, mensuel2019,
    );
    // Le jour de son effet, la pension est celle du départ : la revalorisation
    // d'un 1er janvier ne s'y ajoute pas encore, comme pour `menerAuMois`.
    const revalorisee = debut === fin ? 1.0 : mene;
    // Le taux que la caisse retient de ses pensions se dit à part ; la pension suit les deux.
    const [minorationAuDepart, minoration] = servie.minorations(pension, debut, echeance);
    const coefficient = revalorisee * passageDeMinoration(minorationAuDepart, minoration);
    const [nonMajore, auMaximum, servi] = auPlancher(pension, a, debut, montant, coefficient,
      echeance);
    coefficients.push(servi);
    fiabilite = Math.min(fiabilite, fiabiliteRegime);
    // La majoration pour conjoint à charge : sa part du départ, que le
    // coefficient ne mène pas, et celle de l'échéance, nominale.
    const conjointAuDepart = majorationDuConjoint(pension.conjoint, debut);
    const conjoint = majorationDuConjoint(pension.conjoint, echeance);
    const regime = {
      regime: pension.regime,
      au_depart: montant,
      coefficient: revalorisee,
      minoration_au_depart: minorationAuDepart,
      minoration,
      regle,
      fiabilite: fiabiliteRegime,
      hors_repartition: horsRepartition(pension),
      aujourd_hui: avecLeConjoint(pension, debut, montant, coefficient, echeance),
      revision: 0.0,
      plancher_non_majore: nonMajore,
      maximum_du_jour: auMaximum,
      majoration: 0.0,
      relevement: 0.0,
      plans: 0.0,
      pmr: 0.0,
      a_nouveau: 0.0,
      bonification: 0.0,
      conjoint_au_depart: conjointAuDepart,
      conjoint,
    };
    // LA LIQUIDATION À NOUVEAU (`liquider.liquideeANouveau`) : servie depuis
    // son jour si elle passe la pension servie ce jour-là, revalorisée comme
    // elle ensuite.
    regime.a_nouveau = liquideeANouveauALEcheance(servie, pension, a, debut, montant,
      coefficient, echeance, mensuel2019);
    regime.bonification = bonificationAuPlafondALEcheance(simulateur, servie, pension, a,
      debut, coefficient, echeance, mensuel2019);
    if (nonMajore || auMaximum || regime.a_nouveau || regime.bonification) {
      regime.aujourd_hui = servieALEcheance(regime);
    }
    regimes.push(regime);
  }
  const coefficientMajoration = coefficientDeLaMajoration(coefficients, fin);
  const majorationCommencee = commencee(coefficients, fin);
  // Ce que la pension des industries électriques et gazières a gagné depuis son effet, hors
  // revalorisations : les relèvements de son salaire minimal, puis son minimum, revu chaque année.
  let gagne = datees.reduce((somme, [pension, , debut], rang) => somme + regimes[rang].aujourd_hui
    * (1 - 1 / salaireMinimalIeg.depuis(pension, debut, fin)), 0.0);
  for (const regime of regimes) {
    const perdue = minimumDesIeg(regime, fin);
    if (perdue !== 0.0) {
      regime.revision = perdue;
      regime.aujourd_hui = servieALEcheance(regime);
      gagne -= perdue;
    }
  }
  reviserLeMinimum(simulateur.scenarioActuel, carriere, resultat, regimes, an,
    majorationCommencee + gagne);
  const majorations = majorerLesPetitesPensions(simulateur.scenarioActuel, resultat,
    datees, regimes, servie, aLEffet, mensuel2019, fin, minimumDesIeg);
  const relevement = releverLesExploitants(simulateur.scenarioActuel, carriere, resultat,
    datees, regimes, servie, aLEffet, mensuel2019, fin, minimumDesIeg);
  const enfants = majoration * coefficientMajoration + majorationCommencee;
  const complement = complementALEcheance(simulateur.scenarioActuel, carriere, resultat, datees,
    servie, mensuel2019, fin, relevement);
  const exploitant = reviserLesExploitants(simulateur.scenarioActuel, resultat, datees,
    regimes, servie, mensuel2019, fin, enfants,
    complement === null ? 0.0 : complement.points * complement.valeur);
  const enCapital = pensions.filter((p) => (p.capital ?? null) !== null).map((p) => p.regime);
  const enfantsEnCapital = mener(partsDeLaMajoration(resultat.avantages_appliques, fin)
    .filter(([code]) => enCapital.includes(code)), coefficients)
    .reduce((somme, [, part]) => somme + part, 0.0);
  reviserLeComplement(simulateur.scenarioActuel, carriere, resultat, datees,
    regimes.filter((r) => !enCapital.includes(r.regime)), servie, fin,
    enfants - enfantsEnCapital, complement);

  return new Revalorisee({
    personne: carriere.personne,
    annee: an,
    regimes,
    majoration_enfants: majoration,
    coefficient_majoration: coefficientMajoration,
    ...(majorationCommencee !== 0.0 ? { majoration_commencee: majorationCommencee } : {}),
    majorations_par_regime: majorationsParRegime(coefficients, fin),
    mensuel_decembre_2019: mensuel2019,
    fiabilite,
    majorations,
    relevement,
    exploitant,
  });
}

/**
 * Ce qu'ajoute à la pension servie une année, en euros de cette année, le passage du taux que
 * la caisse en retient à la fin de `depuis` — ou, sans elle, au départ — à celui de cette
 * année-là (`minorationServie`) : une pension menée par les prix seuls garde celui de son
 * ancre, quand la délibération a déjà fixé les suivants. Zéro pour les autres régimes.
 */
export function effetDesMinorations(simulateur, carriere, resultat, depuis = null) {
  const minorees = resultat.pensions_par_regime.filter((p) => minoreSesPensions(p.regime));
  if (minorees.length === 0) {
    return () => 0.0;
  }
  const courante = simulateur.parametres.annee_courante;
  const depart = dateDEffet(carriere);
  const servie = new PensionServie(simulateur);
  const reste = (pension, annee) => 1.0 - servie.minorations(
    pension, depart, annee === null ? depart : dateIso(annee, 12, 31))[1];
  // Chaque pension sans la minoration : celle du départ, ou, servie, celle de l'année
  // qui l'ancre.
  const ancre = Math.max(carriere.anneeLiquidation, Math.min(depuis ?? courante, courante));
  const vivantes = depuis === null ? [] : faireVivre(simulateur, carriere, resultat, ancre).regimes;
  const entieres = minorees.map((pension) => {
    const vivante = vivantes.find((r) => r.regime === pension.regime);
    return vivante === undefined
      ? [pension, depuis === null ? pension.montant / reste(pension, null) : 0.0]
      : [pension, vivante.aujourd_hui / (1.0 - vivante.minoration)];
  });
  return (annee) => entieres.reduce((somme, [pension, entiere]) => somme
    + entiere * (reste(pension, annee) - reste(pension, depuis)), 0.0)
    * simulateur.macro.coefficientPrix(ancre, annee);
}

/**
 * Ce que le minimum contributif perd, et la majoration pour enfants qu'il porte avec
 * lui, quand les pensions que son écrêtement compte ont gagné `nouvelles` depuis lui
 * (R. 173-8, `minimumRevise`) : elles s'ajoutent à celles qui laissaient au minimum sa
 * place sous le plafond, menée comme lui ; ce qu'elles en passent retire au minimum, jamais plus que lui, chaque
 * régime à proportion du sien. `coefficients`, d'un régime à ce qui mène sa pension ;
 * les nouvelles et les retraits sont aux euros où ils la mènent.
 */
function retraitsDuMinimum(ecrete, coefficients, nouvelles) {
  const parts = (ecrete?.par_regime ?? []).filter(([code]) => coefficients.has(code))
    .map(([code, part]) => [code, part, coefficients.get(code)]);
  let servi = 0;
  let somme = 0;
  for (const [, part, coefficient] of parts) {
    servi += part * coefficient;
    somme += part;
  }
  if (nouvelles <= 0 || servi <= 0) {
    return new Map();
  }
  // Le coefficient du minimum, celui de ses régimes à proportion de leur part :
  // le plafond et ce qu'il en reste le suivent.
  const mene = servi / somme;
  const poids = ecrete.poids ?? 1.0;
  const revise = minimumRevise({ complement: ecrete.avant_ecretement * mene,
    tauxEnfants: poids - 1.0, nouvelles, libre: ecrete.marge, coefficient: mene });
  const baisse = Math.max(0.0, servi - revise);
  return new Map(baisse <= 0 ? [] : parts.map(([code, part, coefficient]) => [
    code, part * coefficient / servi * baisse * poids]));
}

/** Les pensions étrangères commencées après le départ, au plus tard en décembre de `annee`. */
function etrangeresDepuisLeDepart(moteur, carriere, annee) {
  return pensionsALEcretement(moteur, carriere, carriere.dateLiquidation,
    new DateMois(annee, 12), annee);
}

/**
 * La révision du minimum contributif quand les autres pensions de l'assuré varient
 * après le départ (R. 173-8) : une pension étrangère commence au plus tard en décembre
 * de `annee`, ou la majoration pour enfants, ou le minimum de pension des industries
 * électriques et gazières, de `commencees`. Modifie `regimes` en place.
 * Voir `reviser_le_minimum` du Python.
 */
export function reviserLeMinimum(moteur, carriere, resultat, regimes, annee, commencees = 0.0) {
  const retraits = retraitsDuMinimum(resultat.minimum_ecrete,
    new Map(regimes.map((r) => [r.regime, r.coefficient])),
    etrangeresDepuisLeDepart(moteur, carriere, annee) + commencees);
  for (const r of regimes) {
    if (retraits.has(r.regime)) {
      r.revision = retraits.get(r.regime);
      r.aujourd_hui = servieALEcheance(r);
    }
  }
}

/**
 * La fiche de la majoration exceptionnelle des petites pensions, que
 * `FichesDatees` lit à la date d'effet de chaque pension.
 */
export const FICHE_DE_LA_MAJORATION = "majoration_exceptionnelle_2023";

/** Au centime inférieur, « sans arrondi » (circulaire Cnav n° 2023-21). */
export function tronquer(montant) {
  return Math.floor(montant * 100.0 + 1e-6) / 100.0;
}

/**
 * Au centime le plus proche, le demi-centime au-dessus : le montant mensuel
 * d'une pension, tel que la caisse le sert.
 */
export function auCentime(montant) {
  return Math.floor(montant * 100.0 + 0.5) / 100.0;
}

/**
 * La majoration exceptionnelle des petites pensions (loi n° 2023-270,
 * article 18, V ; décret n° 2023-754, article 3 ; circulaire Cnav n° 2023-21),
 * menée jusqu'à l'échéance `fin` : théorique, au prorata de la durée cotisée
 * dans le régime ; retenue sous le plafond du régime, au prorata de sa durée
 * validée ; servie sous le plafond tous régimes de L. 173-2 ; révisée quand une
 * pension française, ou la majoration pour enfants, commence après ; revalorisée
 * ensuite par L. 161-23-1.
 * Le versement forfaitaire unique n'en a pas (circulaire).
 * Modifie `regimes` en place, la majoration de chacun en euros de l'échéance,
 * et rend le calcul de la caisse, régime par régime. `minimumDesIeg` : ce que la
 * révision du minimum des industries électriques et gazières retire un jour à une
 * pension. Voir `majorer_les_petites_pensions` du Python.
 */
export function majorerLesPetitesPensions(moteur, resultat, datees, regimes, servie,
  aLEffet, mensuel2019, fin, minimumDesIeg = () => 0.0) {
  const petites = new Map((resultat.petites_pensions ?? []).map((p) => [p.regime, p]));
  const ouvertes = [];
  for (const [pension, , debut] of datees) {
    const petite = petites.get(pension.regime);
    if (petite === undefined || !petite.taux_plein || petite.maximum <= 0
        || (pension.capital !== null && pension.capital !== undefined)) continue;
    const regle = moteur.fichesDatees.regle(FICHE_DE_LA_MAJORATION, debut);
    if (regle === null || !regle.existe) continue;
    const due = String(regle.due_le);
    if (debut < due && due <= fin
        && petite.cotises_tous_regimes >= regle.trimestres_cotises) {
      ouvertes.push([pension.regime, petite, regle, due]);
    }
  }
  if (ouvertes.length === 0) return [];
  const due = ouvertes[0][3];

  // Chaque pension servie le mois `quand`, en euros par mois, au centime, sans
  // sa surcote, majoration pour enfants comprise, et sans ce que le minimum
  // contributif cède à celle qui a commencé depuis lui ; et ce qui l'y a menée.
  // Une prestation versée en capital n'est pas servie.
  const mensuellesAu = (quand) => {
    const duMois = `${quand.slice(0, 7)}-31`;
    const enfants = new Map(partsReunies(
      partsDeLaMajoration(resultat.avantages_appliques, duMois)));
    const coefficients = new Map(datees
      .filter(([pension, , debut]) => debut <= quand
        && (pension.capital === null || pension.capital === undefined))
      .map(([pension, a, debut]) => [pension.regime,
        servie.coefficient(pension, a, debut, quand, mensuel2019)[0]]));
    const revisions = new Map(datees.filter(([pension]) => coefficients.has(pension.regime))
      .map(([{ regime }, , , montant]) => [regime, minimumDesIeg({ regime,
        coefficient: coefficients.get(regime), aujourd_hui: montant * coefficients.get(regime) },
      quand)]));
    const gagne = [...revisions.values()].reduce((somme, perdue) => somme - perdue, 0.0);
    const retraits = retraitsDuMinimum(resultat.minimum_ecrete, coefficients,
      partsCommencees(resultat.avantages_appliques, duMois).reduce((somme, [code, part]) => somme
        + part * (aLEffet.get(code) ?? 1.0) * (coefficients.get(code) ?? 0.0), gagne));
    const servies = new Map();
    for (const [pension, a, debut, montant] of datees) {
      if (!coefficients.has(pension.regime)) {
        continue;
      }
      const coefficient = coefficients.get(pension.regime);
      const surcote = pension.montant > 0
        ? montant * (pension.hors_ecretement ?? 0.0) / pension.montant : 0.0;
      const enfant = (enfants.get(pension.regime) ?? 0.0) * (aLEffet.get(pension.regime) ?? 1.0);
      const mensuelle = !pension.conjoint || pension.conjoint.length === 0
        ? (montant - surcote + enfant) * coefficient / 12.0
        : (avecLeConjoint(pension, debut, montant, coefficient, quand)
          + (enfant - surcote) * coefficient) / 12.0;
      // La liquidation à nouveau (`liquideeANouveauALEcheance`) et la
      // bonification des navigants au plafond du jour s'y ajoutent.
      const aNouveau = (liquideeANouveauALEcheance(servie, pension, a, debut, montant,
        coefficient, quand, mensuel2019) + bonificationAuPlafondALEcheance(moteur, servie,
        pension, a, debut, coefficient, quand, mensuel2019)
        - (retraits.get(pension.regime) ?? 0.0) - revisions.get(pension.regime)) / 12.0;
      servies.set(pension.regime, [auCentime(mensuelle + aNouveau), coefficient]);
    }
    return servies;
  };

  const auMois = mensuellesAu(due);
  const calculs = new Map();
  for (const [code, petite, regle] of ouvertes) {
    const maximum = petite.maximum;
    const theorique = tronquer(regle.montant / 12.0
      * Math.min(petite.cotisee, maximum) / maximum);
    const plafond = tronquer(tronquer(regle.plafond / 12.0)
      * Math.min(petite.validee, maximum) / maximum);
    const pension = auMois.get(code)[0];
    const depassement = Math.max(0.0, pension + theorique - plafond);
    calculs.set(code, [theorique, plafond, pension,
      Math.max(0.0, tronquer(theorique - depassement))]);
  }
  let total = 0.0;
  for (const [, calcul] of calculs) total += calcul[3];

  // Les majorations retenues, menées par `mene`, sous le plafond tous régimes
  // du mois où elles sont dues, mené de même, comparé le mois `quand` à toutes
  // les pensions : le dépassement s'impute à chaque régime au prorata de sa
  // majoration.
  const serviesSousLePlafond = (quand, mene) => {
    const servies = new Map();
    if (total <= 0) {
      for (const [code, calcul] of calculs) servies.set(code, calcul[3]);
      return servies;
    }
    let pensions = 0.0;
    for (const [mensuelle] of mensuellesAu(quand).values()) pensions += mensuelle;
    const [annee, mois] = due.split("-").map(Number);
    const plafond = tronquer(moteur.minimumContributif.valeurs(annee, mois)[2] / 12.0) * mene;
    const depassement = Math.max(0.0, pensions + total * mene - plafond);
    for (const [code, calcul] of calculs) {
      const retenue = calcul[3];
      servies.set(code, Math.max(0.0, tronquer(retenue * mene - depassement * retenue / total)));
    }
    return servies;
  };

  // Une pension française qui commence après le mois où la majoration est due
  // la révise, à sa date, et la majoration pour enfants, « au premier jour du
  // mois » où elle commence (R. 173-8) : la dernière vaut.
  const nouvelles = [...datees
    .filter(([pension]) => pension.capital === null || pension.capital === undefined)
    .map(([, , debut]) => debut),
  ...resultat.avantages_appliques.flatMap((avantage) => (avantage.a_venir ?? []).slice(1)
    .map(([jour]) => `${jour.slice(0, 7)}-01`))]
    .filter((jour) => due < jour && jour <= fin).sort();
  const quand = nouvelles.length > 0 ? nouvelles[nouvelles.length - 1] : due;
  const mene = servie.revalorisations.generale(due, quand, false, null)[0];
  const servies = serviesSousLePlafond(quand, mene);
  const jusquALEcheance = servie.revalorisations.generale(quand, fin, false, null)[0];
  const majorations = [...calculs].map(([code, [theorique, plafond, pension, retenue]]) => ({
    regime: code, date: quand, theorique, plafond, pension, retenue,
    servie: servies.get(code), coefficient: jusquALEcheance,
    a_l_echeance: servies.get(code) * 12.0 * jusquALEcheance,
  }));
  const parRegime = new Map(majorations.map((m) => [m.regime, m.a_l_echeance]));
  for (const r of regimes) {
    const majoration = parRegime.get(r.regime) ?? 0.0;
    if (majoration > 0) {
      r.majoration = majoration;
      r.aujourd_hui = servieALEcheance(r);
    }
  }
  return majorations;
}

/**
 * La fiche du relèvement des exploitants de septembre 2023, que `FichesDatees`
 * lit à la date d'effet de leur pension de base.
 */
export const FICHE_DU_RELEVEMENT = "relevement_des_exploitants_2023";

/**
 * Le complément différentiel que ce relèvement ouvre le jour où il est dû, au SMIC et à la
 * pension majorée de ce jour-là, sur la pension de base, la RCO sans lui et le total des
 * pensions personnelles ; `debut` est la date d'effet de la pension de base.
 */
function complementDuRelevement(moteur, carriere, chef, regle, debut, valeurPoint) {
  const due = String(regle.due_le);
  const smic = [regle.smic_net_horaire, fiabiliteDepuisTexte(regle.fiabilite)];
  const pmr = moteur.pensionMajoreeReference.montant(
    moteur.pensionMajoreeReference.regle(debut).montant || "pmr_chef",
    ...due.split("-").slice(0, 2).map(Number));
  return (base, rco, personnelles) => complementDifferentiel(moteur, carriere, chef.eligible,
    base, rco, chef.points + chef.gratuits, valeurPoint, personnelles, due, smic, pmr);
}

/**
 * Le relèvement des pensions des exploitants prises avant le 1er septembre 2023
 * (loi n° 2023-270, article 18, VI), mené jusqu'à l'échéance `fin` : le taux
 * plein ouvre depuis ce jour les points gratuits de la RCO et son complément
 * différentiel à qui ne les avait pas faute de la durée requise, le complément
 * au SMIC et aux éléments de ce jour-là ; ils suivent ensuite la valeur du
 * point. Modifie la RCO de `regimes` en place et rend le calcul, ou `null`.
 * `minimumDesIeg` : voir `majorerLesPetitesPensions`. Voir
 * `relever_les_exploitants` du Python.
 */
export function releverLesExploitants(moteur, carriere, resultat, datees, regimes, servie,
  aLEffet, mensuel2019, fin, minimumDesIeg = () => 0.0) {
  const chef = resultat.chef_d_exploitation ?? null;
  if (chef === null || !chef.eligible.tauxPlein || chef.eligible.dureeRequiseAtteinte) {
    return null;
  }
  const serviesAuDepart = new Map(datees.map((datee) => [datee[0].regime, datee]));
  if (!serviesAuDepart.has(chef.regime) || !serviesAuDepart.has(RCO)) return null;
  const debut = serviesAuDepart.get(chef.regime)[2];
  const regle = moteur.fichesDatees.regle(FICHE_DU_RELEVEMENT, debut);
  if (regle === null || !regle.existe) return null;
  const due = String(regle.due_le);
  const valeur = liquider.valeurDuPoint(moteur, RCO, due);
  if (!(debut < due && due <= fin) || serviesAuDepart.get(RCO)[2] > due
      || valeur === null || valeur[0] <= 0) {
    return null;
  }
  let points = 0;
  if (!chef.complement && moteur.complementDifferentielRco.regle(debut).existe) {
    // Les pensions servies ce jour-là, majorations pour enfants comprises, les
    // points gratuits du même jour et les pensions étrangères aussi.
    const enfants = new Map();
    for (const [code, part] of partsDeLaMajoration(resultat.avantages_appliques, due)) {
      enfants.set(code, (enfants.get(code) ?? 0.0) + part);
    }
    const servies = new Map();
    for (const [pension, a, depuis, montant] of datees) {
      if (depuis > due || (pension.capital !== null && pension.capital !== undefined)) continue;
      const coefficient = servie.coefficient(pension, a, depuis, due, mensuel2019)[0];
      servies.set(pension.regime, [avecLeConjoint(pension, depuis, montant, coefficient, due)
        - minimumDesIeg({ regime: pension.regime, coefficient,
          aujourd_hui: montant * coefficient }, due),
        (enfants.get(pension.regime) ?? 0.0) * (aLEffet.get(pension.regime) ?? 1.0)
          * coefficient]);
    }
    const gratuits = chef.gratuits * valeur[0];
    const [annee, mois] = due.split("-").map(Number);
    let personnelles = 0.0;
    for (const [montant, majoration] of servies.values()) personnelles += montant + majoration;
    personnelles += gratuits
      + pensionsEtrangeresServies(moteur.macro, carriere, new DateMois(annee, mois));
    const differentiel = complementDuRelevement(moteur, carriere, chef, regle, debut, valeur[0])(
      servies.get(chef.regime)[0], servies.get(RCO)[0] + gratuits, personnelles);
    points = differentiel === null ? 0 : differentiel.points;
  }
  if (chef.gratuits <= 0 && points <= 0) return null;
  const [pension, a, depuis] = serviesAuDepart.get(RCO);
  const coefficient = servie.coefficient(pension, a, depuis, fin, mensuel2019)[0]
    / servie.coefficient(pension, a, depuis, due, mensuel2019)[0];
  const relevement = {
    date: due, points_gratuits: chef.gratuits, points_complement: points,
    valeur_point: valeur[0], smic_net: regle.smic_net_horaire, coefficient,
    a_l_echeance: (chef.gratuits + points) * valeur[0] * coefficient,
  };
  for (const r of regimes) {
    if (r.regime === RCO) {
      r.relevement = relevement.a_l_echeance;
      r.aujourd_hui = servieALEcheance(r);
    }
  }
  return relevement;
}

/**
 * Le complément différentiel de la RCO à l'échéance `fin` (L. 732-63) : le jour `depuis` où
 * il a commencé — le départ, ou le relèvement de septembre 2023 —, ses `points`, ce que le
 * point sert à l'échéance, et `refait`, qui le recalcule aux euros de ce jour sur la pension
 * de base, la RCO sans lui et le total des pensions personnelles ; sans `refait` avant
 * novembre 2021, où ce total ne le plafonnait pas. `null` sans RCO servie par points.
 */
function complementALEcheance(moteur, carriere, resultat, datees, servie, mensuel2019, fin,
  relevement) {
  const chef = resultat.chef_d_exploitation ?? null;
  const base = datees.find(([p]) => p.regime === chef?.regime);
  const rco = datees.find(([p]) => p.regime === RCO);
  if (base === undefined || rco === undefined
      || (rco[0].capital !== null && rco[0].capital !== undefined)) {
    return null;
  }
  const [pension, a, debut] = rco;
  if (relevement !== null && relevement.points_complement > 0) {
    return {
      base: chef.regime, depuis: relevement.date, points: relevement.points_complement,
      valeur: relevement.valeur_point * relevement.coefficient,
      refait: complementDuRelevement(moteur, carriere, chef,
        moteur.fichesDatees.regle(FICHE_DU_RELEVEMENT, base[2]), base[2], relevement.valeur_point),
    };
  }
  const valeur = liquider.valeurDuPoint(moteur, RCO, debut);
  if (valeur === null || valeur[0] <= 0) return null;
  let montant = 0.0;
  for (const avantage of resultat.avantages_appliques) {
    if (avantage.code === "complement_differentiel_rco") montant += avantage.montant;
  }
  montant *= pension.date_effet != null && pension.montant
    ? pension.montant_a_l_effet / pension.montant : 1.0;
  const regle = moteur.complementDifferentielRco.regle(debut);
  return {
    base: chef.regime, depuis: debut, points: montant / valeur[0],
    valeur: valeur[0] * servie.coefficient(pension, a, debut, fin, mensuel2019)[0],
    refait: !regle.existe || !regle.plafond_tous_regimes ? null
      : (deBase, complementaire, personnelles) => complementDifferentiel(moteur,
        resultat.exploitant_agricole.carriere, chef.eligible, deBase, complementaire,
        chef.points, valeur[0], personnelles),
  };
}

/**
 * La révision du complément différentiel de la RCO, « lorsque le montant des pensions de
 * retraite de droit propre a varié », à compter du mois qui suit (D. 732-166-5-2) : refait en
 * entier sur les pensions `regimes` servies à l'échéance `fin`, donc sans celles qu'un
 * versement unique a remplacées, et leurs majorations pour enfants `enfants`, ramenées aux
 * euros de son premier jour par ce qui revalorise son plafond, L. 161-23-1.
 * Modifie la RCO de `regimes` en place, après la pension majorée de référence.
 */
export function reviserLeComplement(moteur, carriere, resultat, datees, regimes, servie, fin,
  enfants, complement) {
  if ((complement?.refait ?? null) === null || !(minimumDesIegRevise(regimes)
      || modificationConstatee(carriere, datees, resultat.avantages_appliques, complement.depuis,
        fin))) {
    return;
  }
  const [annee, mois] = fin.split("-").map(Number);
  const servi = complement.points * complement.valeur;
  const montants = new Map(regimes.map((r) => [r.regime,
    servieALEcheance(r) - (r.regime === RCO ? servi : 0.0)]));
  let personnelles = enfants
    + pensionsEtrangeresServies(moteur.macro, carriere, new DateMois(annee, mois));
  for (const montant of montants.values()) personnelles += montant;
  const plafond = servie.revalorisations.generale(complement.depuis, fin, false, null)[0];
  const refait = complement.refait((montants.get(complement.base) ?? 0.0) / plafond,
    montants.get(RCO) / plafond, personnelles / plafond);
  const rco = regimes.find((r) => r.regime === RCO);
  rco.revision = (complement.points - (refait === null ? 0 : refait.points)) * complement.valeur;
  rco.aujourd_hui = servieALEcheance(rco);
}

/**
 * L'étape « foyer et net » à l'échéance de `vivante` : l'ASPA d'aujourd'hui,
 * comme à la liquidation, différentielle, sur TOUTES les pensions — le RAFP
 * compris —, et à 65 ans révolus dans l'année, à l'âge de l'inapte pour lui
 * (`ageDeLAspa`). Qui est parti à 62 ans l'a peut-être gagnée depuis.
 * `resultat`, le départ, donne la date d'effet des pensions prises à une autre
 * date que lui.
 */
export function foyerALEcheance(simulateur, carriere, vivante, resultat = null) {
  const auDepart = new Map((resultat?.pensions_par_regime ?? []).map(
    ({ regime, date_effet, montant }) => [regime, { date_effet, au_depart: montant }]));
  let ressources = 0;
  for (const r of vivante.regimes) ressources += r.aujourd_hui;
  ressources += vivante.majoration_servie;
  return foyerEtNet(
    simulateur.scenarioActuel, carriere.personne, dateIso(vivante.annee, 12, 31),
    vivante.annee, ressources,
    vivante.annee >= carriere.annee_naissance + ageDeLAspa(simulateur.scenarioActuel, carriere),
    null, carriere,
    vivante.regimes.map(({ regime, aujourd_hui: montant }) => (
      { regime, montant, ...auDepart.get(regime) })),
  );
}

/**
 * Le système 1 à l'échéance : les pensions que « faire vivre » a menées
 * jusque-là, et l'ASPA que « foyer et net » y ajoute.
 */
export function aujourdHui(vivante, foyer, resultat) {
  let aspaAuDepart = 0;
  for (const a of resultat.avantages_appliques) {
    if (a.code === "minimum_vieillesse") aspaAuDepart += a.montant;
  }
  return new ActuelAujourdhui({
    annee: vivante.annee,
    regimes: vivante.regimes,
    majoration_enfants: vivante.majoration_enfants,
    coefficient_majoration: vivante.coefficient_majoration,
    ...(vivante.majoration_commencee
      ? { majoration_commencee: vivante.majoration_commencee } : {}),
    minimum_vieillesse_au_depart: aspaAuDepart,
    minimum_vieillesse: foyer.minimumVieillesse,
    mensuel_decembre_2019: vivante.mensuel_decembre_2019,
    fiabilite: Math.min(vivante.fiabilite, foyer.fiabilite),
  });
}

/**
 * Le système 1 servi en `annee` — l'année courante par défaut : faire vivre,
 * puis foyer et net, comme l'échéancier les applique.
 */
export function actuelAujourdhui(simulateur, carriere, resultat, annee = null) {
  const vivante = faireVivre(simulateur, carriere, resultat, annee);
  return aujourdHui(vivante, foyerALEcheance(simulateur, carriere, vivante, resultat), resultat);
}

/** Ce qu'un retraité touche aujourd'hui, dans chacun des systèmes. */
export class PensionAujourdhui {
  constructor(champs) {
    Object.assign(this, champs);
  }

  pension(scenario) {
    return scenario === "actuel" ? this.actuel.pension_annuelle : this.notionnels[scenario];
  }

  pensionTotale(scenario) {
    if (scenario === this._proposition) {
      return this.notionnels[scenario] + this.rente_capitalisee;
    }
    return this.pension(scenario);
  }
}

/**
 * Les systèmes servis l'année courante, pour qui a déjà liquidé.
 * `actuelServi` est le système 1 à l'échéance, quand l'échéancier l'a déjà mené
 * jusque-là : il n'est pas refait. La garantie vieillesse, la rente du pilier et
 * le fonds des mauvaises années n'y sont que si une proposition les ajoute.
 */
export function pensionAujourdhui(simulateur, comparaison, actuelServi = null) {
  const parametres = simulateur.parametres;
  const carriere = comparaison.carriere;
  const annee = parametres.annee_courante;
  const liquidation = carriere.anneeLiquidation;
  const bascule = parametres.annee_bascule;
  const macro = simulateur.macro;
  const revalorisation = simulateur.revalorisationServie;
  const versAujourdhui = macro.coefficientPrix(liquidation, annee);

  const actuel = actuelServi !== null
    ? actuelServi : actuelAujourdhui(simulateur, carriere, comparaison.actuel, annee);
  const coefficientActuel = comparaison.actuel.pension_annuelle > 0
    ? actuel.pension_annuelle / comparaison.actuel.pension_annuelle
    : 1.0;

  const notionnels = {};
  const coefficients = {};
  for (const [cle, calcul] of Object.entries(simulateur.calculs)) {
    if (calcul.garantie) {
      continue; // la garantie se calcule aujourd'hui : plus bas
    }
    const pension = comparaison[cle].pension_annuelle;
    // Un univers qui porte une transition ne change rien avant elle.
    const prospectif = calcul.prospectif;
    if (prospectif && liquidation < bascule) {
      if (annee <= bascule) {
        notionnels[cle] = actuel.pension_annuelle;
        coefficients[cle] = coefficientActuel / versAujourdhui;
        continue;
      }
      const jusquBascule = actuelAujourdhui(
        simulateur, carriere, comparaison.actuel, bascule,
      ).pension_annuelle;
      const reel = parametres.revalorisation_stock === RevalorisationStock.REINDEXE
        ? revalorisation.coefficient(bascule, annee)
        : 1.0;
      notionnels[cle] = (jusquBascule * macro.coefficientPrix(bascule, annee)
        + effetDesMinorations(simulateur, carriere, comparaison.actuel, bascule)(annee)) * reel;
      coefficients[cle] = pension > 0 ? notionnels[cle] / pension / versAujourdhui : 1.0;
      continue;
    }
    const reel = revalorisation.coefficientSous(calcul, liquidation, annee,
      partDejaServie(comparaison[cle]));
    notionnels[cle] = pension * versAujourdhui * reel;
    coefficients[cle] = reel;
  }

  const scenarios = { annee, actuel, notionnels, coefficients_notionnels: coefficients };
  const cle = simulateur.cleProposition;
  const calcul = simulateur.calculs[cle];
  if (!calcul?.garantie) return new PensionAujourdhui(scenarios);
  const liberal = comparaison[cle];
  // La CIBLE de la transition, ce que le retraité touche une fois toutes ses
  // caisses entrées au compte, moins ce que le fonds des mauvaises années en
  // retient. Le chemin qui y mène, par cinquièmes, est dans `niveauxNotionnels`
  // (`cycle-de-vie.js`). Avant la bascule, ni l'un ni l'autre n'a commencé.
  const { depuis, caisses } = caissesDeLaProposition(
    simulateur, comparaison, revalorisation, Math.min(annee, bascule));
  const cible = revalorisation.parLaProposition(caisses, liquidation, annee, {
    fonds: annee >= bascule ? simulateur.tauxDuFonds(calcul) : 0.0, entiere: true });
  const jusquAujourdhui = macro.coefficientPrix(depuis, annee);
  const contributiveAujourdhui = cible.pension * jusquAujourdhui;
  const auDepart = liberal.pension_annuelle - (liberal.garantie_vieillesse?.servie_a_la_liquidation
    ? liberal.garantie_vieillesse.complement : 0.0);
  // La rente du pilier est nominale et constante : elle vaut aujourd'hui, en
  // euros d'aujourd'hui, ce qu'elle valait à la liquidation. Voir le Python.
  const rente = liberal.rente_capitalisation_obligatoire;
  const volontaire = liberal.rente_capitalisation_volontaire;
  const garantie = garantieALEcheance(simulateur, carriere, annee, cible, jusquAujourdhui, rente);
  notionnels[cle] = contributiveAujourdhui + garantie.complement;
  coefficients[cle] = auDepart > 0.0
    ? contributiveAujourdhui / auDepart / versAujourdhui : 1.0;

  return new PensionAujourdhui({
    ...scenarios,
    _proposition: cle,
    garantie_vieillesse: garantie.complement,
    rente_capitalisee: rente,
    rente_capitalisee_volontaire: volontaire,
    contribution_fonds: cible.contribution * jusquAujourdhui,
    garantie_ouverte: garantie.ouverte,
    plancher_garantie: garantie.plancher,
    ressources_garantie: garantie.ressources,
    garantie_residence: garantie.resident,
  });
}

/**
 * La garantie vieillesse que la proposition sert en `annee` à qui touche déjà
 * `servie` de ses caisses (`RevalorisationServie.parLaProposition`), que `prix`
 * mène aux euros de cette année-là, et la `rente` de son pilier, par an : le
 * plancher de sa situation de foyer, son âge, et ce qui lui manque. Comme
 * l'ASPA qu'elle remplace, elle ne se sert qu'à qui réside en France, et compte
 * ce qu'un autre État sert ; là où elle ne se sert pas, le complément est l'aide
 * du territoire (`territoireSansGarantie`).
 */
function garantieALEcheance(simulateur, carriere, annee, servie, prix, rente) {
  const { macro, parametres, scenarioActuel } = simulateur;
  const jour = dateIso(annee, 12, 31);
  const pension = servie.pension * prix;
  const mensuel = parametres.garantie_vieillesse_mensuelle
    + (parametres.situation_foyer === SituationFoyer.SEUL
      ? parametres.allocation_isolement_mensuelle : 0.0);
  const plancher = mensuel
    * (12.0 * macro.coefficientPrix(parametres.annee_euros_garantie_vieillesse, annee));
  const ouverte = annee >= carriere.annee_naissance + MINIMUM_VIEILLESSE_AGE;
  const territoire = territoireSansGarantie(scenarioActuel, carriere);
  const resident = territoire === null && conditionDeResidence(
    scenarioActuel, carriere.residence, jour, carriere.moisEnFrance);
  const ressources = pension + rente
    + pensionsEtrangeresServies(macro, carriere, new DateMois(annee, 12));
  let complement = 0.0;
  if (territoire !== null) {
    complement = aideDuTerritoire(scenarioActuel, carriere, {
      territoire, annee, jour, pension, rente,
      caisses: servie.parCaisse.map((c) => ({ ...c, montant: c.montant * prix })) });
  } else if (ouverte && resident) {
    complement = complementGarantie(plancher, ressources,
      parametres.part_retrait_entier_garantie, parametres.taux_retrait_garantie);
  }
  return { plancher, ouverte, resident, ressources, complement };
}

/**
 * Ce que la proposition verse à cette carrière, une année après l'autre, de celle
 * où elle commence à la régir, son départ ou la bascule, à `derniere` : la
 * `pension` de ses caisses (`RevalorisationServie.parLaProposition`), moins la
 * `contribution` que le fonds des mauvaises années en retient ; la `garantie`
 * vieillesse, l'année où elle lui est due ; et la `rente` de son pilier, nominale et
 * constante, dont la part `volontaire`. Par an, en euros de l'année. Le montant
 * que la page affiche est celui du compte, au niveau du départ ou de la bascule :
 * ce chemin y mène par étapes, en suivant l'indice du compte.
 */
export function cheminDeLaProposition(simulateur, comparaison, derniere) {
  const { macro, cleProposition } = simulateur;
  const carriere = comparaison.carriereDe(cleProposition);
  const {
    rente_capitalisation_obligatoire: rente = 0.0, rente_capitalisation_volontaire: volontaire = 0.0,
  } = comparaison[cleProposition];
  const revalorisation = new RevalorisationServie(
    simulateur, simulateur.parametres.annee_debut_repartition, derniere);
  const { depuis, caisses } = caissesDeLaProposition(simulateur, comparaison, revalorisation);
  const fonds = simulateur.tauxDuFonds(simulateur.calculs[cleProposition]);
  return Array.from({ length: Math.max(0, derniere - depuis + 1) }, (_, rang) => {
    const annee = depuis + rang;
    const prix = macro.coefficientPrix(depuis, annee);
    const servie = revalorisation.parLaProposition(
      caisses, carriere.anneeLiquidation, annee, { fonds });
    const pension = servie.pension * prix;
    return {
      annee,
      pension,
      contribution: servie.contribution * prix,
      garantie: garantieALEcheance(simulateur, carriere, annee, servie, prix, rente).complement,
      rente,
      volontaire,
    };
  });
}

/**
 * La pension que la proposition sert à cette carrière, caisse par caisse, l'année
 * `depuis` où elle commence à le faire : le départ, ou `quand`, la bascule, pour
 * qui est parti avant elle. De chaque caisse, `droit`, ce qu'elle en sert cette
 * année-là sous ses règles — c'est de là que la baisse se compte (décision 129)
 * —, et `compte`, ce que ses cotisations y vaudraient au compte ; par an, en
 * euros de `depuis`. `RevalorisationServie.parLaProposition` les mène ensuite.
 */
export function caissesDeLaProposition(simulateur, comparaison, revalorisation,
  quand = simulateur.transition.bascule) {
  const { macro, transition, parametres, cleProposition } = simulateur;
  const { caisses } = comparaison[cleProposition];
  const depart = comparaison.carriereDe(cleProposition).anneeLiquidation;
  if (depart >= quand) return { depuis: depart, caisses };
  const vers = macro.coefficientPrix(depart, quand) * revalorisation.coefficient(depart, quand);
  const menees = new Map(caisses.map((c) => (
    [c.caisse, { ...c, compte: c.compte * vers, au_depart: c.droit }])));
  // Ce que le droit a servi se sait jusqu'à l'année courante ; au-delà, la
  // convention de projection de chaque caisse.
  let connue = depart;
  if (depart <= parametres.annee_courante) {
    connue = Math.min(quand, parametres.annee_courante);
    for (const c of menees.values()) c.droit = 0.0;
    for (const [code, montant] of faireVivre(simulateur, comparaison.carriere,
      comparaison.actuel, connue).parRegime) {
      const caisse = transition.caisseDe(code);
      if (!menees.has(caisse)) {
        menees.set(caisse, { caisse, droit: 0.0, compte: 0.0, entree: transition.entreeDe(caisse) });
      }
      menees.get(caisse).droit += montant;
    }
  }
  for (const c of menees.values()) {
    c.droit *= macro.coefficientPrix(connue, quand)
      * revalorisation.coefficientDeLaCaisse(c.caisse, connue, quand);
  }
  return { depuis: quand, caisses: [...menees.values()] };
}

/** La part d'une pension notionnelle qu'un départ d'avant la bascule servait déjà. */
export function partDejaServie({ pension_annuelle: pension, pension_deja_servie: servie }) {
  return servie > 0.0 ? servie / pension : 0.0;
}

/**
 * LE FONDS DES MAUVAISES ANNÉES, la règle de la proposition et d'elle seule
 * (fiche `fonds_des_mauvaises_annees`, décisions 73, 107, 138 et 147 du
 * programme). Chaque pension que l'indice du compte revalorise y verse `taux`
 * d'elle-même, dès l'année de la bascule. Il est placé comme la masse
 * salariale. L'année où l'indice ferait baisser les pensions en euros, il paie
 * ce qui manque pour les tenir, tant qu'il lui reste de quoi ; au-delà, elles
 * baissent, et c'est de là qu'il les tient ensuite.
 *
 * `hausses` dit de combien l'indice change chaque année après la bascule, en
 * euros courants ; `placement`, ce que le fonds gagne de plus que l'indice,
 * quand le diviseur a servi d'avance un rendement. De chaque année :
 * `contenu`, ce qui reste au fonds ; `paye`, ce qu'il verse, l'un et l'autre
 * en part des pensions que la règle sert cette année-là ; et `part`, celle de
 * l'écart qu'il comble, un quand il le comble en entier. Toutes les pensions y
 * sont prises avant la baisse : le cas où il paie le plus.
 */
export function menerLeFonds(taux, hausses, placement = 1.0) {
  const annees = new Map();
  let contenu = taux;
  // Ce qu'une pension servie depuis la bascule vaut, pour un euro de la règle.
  let servie = 1.0;
  for (const [annee, hausse] of hausses) {
    const manque = Math.max(0.0, servie / (1.0 + hausse) - 1.0);
    contenu *= placement;
    const paye = Math.min(manque, (contenu + taux) / (1.0 - taux));
    servie = 1.0 + paye;
    contenu += taux * servie - paye;
    annees.set(annee, { contenu, paye, part: manque > 0.0 ? paye / manque : 1.0 });
  }
  return annees;
}

/** La plus forte baisse d'une année que le fonds comble en entier, quand il
 *  contient `contenu` années de pensions et en reçoit encore `taux`. */
export function baisseCouverte(taux, contenu) {
  return (contenu + taux) / (1.0 + contenu);
}

/**
 * Ce que devient une pension DÉJÀ LIQUIDÉE dans un système notionnel, année
 * après année.
 *
 * UN SEUL EXEMPLAIRE (note de décision 0007, action 161). Cette règle ne
 * s'écrit qu'ici : le coût du modèle en demande les séries au pont, une fois
 * par jeu de paramètres (`pont.series_servies`), et `RevalorisationServie` de
 * ``src/retraite_notionnelle/revalorisation_servie.py`` ne fait plus que les
 * lire — `coefficient`, `coefficient_stock`, `coefficient_points`,
 * `regime_convenu`, que ``tests/test_pont.py`` confronte à celles d'ici, au
 * bit. Ce que le coût seul lit n'est pas porté : ce que le droit a servi
 * jusqu'au dernier barème, la rente nominale du pilier.
 *
 * UN SYSTÈME NOTIONNEL A DEUX RÈGLES D'INDEXATION, ET NON UNE. La première
 * fait grossir le compte pendant la carrière ; la seconde revalorise la
 * pension une fois qu'elle est servie. Les pays qui ont fait ce système les
 * règlent séparément : la Suède revalorise le compte sur l'indice des
 * salaires et la pension liquidée sur ce même indice diminué de 1,6 point ;
 * l'Italie revalorise le compte sur le PIB et la pension liquidée sur les
 * prix.
 *
 * Le dépôt n'en portait qu'une. Les masses de la page « Coût » figeaient la
 * pension en euros constants pour toute la retraite, ce qui est une
 * indexation sur les PRIX qui ne disait pas son nom — correcte pour le
 * scénario 1, où c'est la loi, fausse pour les cinq autres. Car la seconde
 * règle est déjà écrite ailleurs dans le modèle, et depuis toujours : le
 * diviseur de conversion vaut l'espérance de vie résiduelle parce que
 * `taux_anticipe_conversion` est nul, et il ne la vaut QUE si la rente est
 * ensuite revalorisée au taux auquel le compte l'a été. Le modèle promettait
 * donc une rente indexée sur la masse salariale et en servait une indexée sur
 * les prix ; il payait moins que son propre contrat.
 *
 * CE QUE REND CETTE CLASSE est le coefficient qui corrige l'écart, en euros
 * CONSTANTS puisque c'est l'unité des masses : le produit des taux
 * d'indexation depuis la liquidation, déflaté des prix de la même période. Il
 * vaut 1 l'année de la liquidation, et jusqu'à ×3 pour les vingt années qui
 * suivent une liquidation de 1960, où la masse salariale progressait de cinq
 * points par an au-dessus des prix.
 *
 * CE QU'ELLE N'EST PAS. Elle ne choisit pas la règle : elle applique celle
 * que `mode_indexation` porte déjà, quelle qu'elle soit. Sous le triple lock
 * inversé, qui passe sous les prix la plupart des années, son coefficient
 * descend en dessous de 1 et la correction joue à la baisse. C'est la
 * conséquence logique de la règle, et non un défaut.
 *
 * LE PRÉFINANCEMENT SE REND CHAQUE ANNÉE. Un diviseur actualisé à ν > 0
 * (`taux_anticipe_conversion`) sert d'avance un rendement de ν par an : la
 * pension servie se revalorise alors au taux du compte DIVISÉ par 1 + ν, sans
 * quoi elle dépasserait ce que le compte a financé. C'est la règle suédoise —
 * « l'indice de revenu nouveau sur l'ancien, divisé par 1,016 », le même
 * nombre que dans le diviseur (Pensionssystemets årsredovisning 2025, note 6 ;
 * socialförsäkringsbalken, 62 kap.) —, et celle de la Grèce ; elle vaut pour
 * tout ce que cette classe revalorise, le stock que `reindexe` reprend
 * compris, comme la Suède l'a donnée à ses anciennes pensions. Le dépôt ne
 * l'appliquait pas jusqu'au 1er octobre 2026 : au défaut, ν = 0, le diviseur
 * est l'espérance de vie et rien ne change.
 *
 * LE SCÉNARIO 1 N'EST PAS TOUT ENTIER SUR LES PRIX (`coefficientPoints`). Sa
 * pension de base l'est (L. 161-23-1) ; sa complémentaire suit la valeur de
 * service de l'Agirc-Arrco, que le COR projette au salaire moyen moins 1,16
 * point de 2027 à 2037, moins 0,86 ensuite (`conventions_points`) : un peu
 * sous les prix jusqu'en 2037, un peu au-dessus après. Pour chaque régime que
 * la convention couvre, la valeur de service en euros constants, 1 jusqu'à
 * son dernier barème publié.
 */
export class RevalorisationServie {
  constructor(simulateur, premiereAnnee, derniereAnnee) {
    const macro = simulateur.macro;
    const indexation = simulateur.indexation;
    // L'année à partir de laquelle une réforme PROSPECTIVE revalorise ce
    // qu'elle sert : voir CLES_PROSPECTIVES dans `cout.py`.
    this.anneeBascule = simulateur.parametres.annee_bascule;
    // Le stock à la bascule garde-t-il les prix ? Voir `coefficientStock`.
    this.stockSurLesPrix = simulateur.parametres.revalorisation_stock === "prix";
    this.premiereAnnee = premiereAnnee;
    this.derniereAnnee = Math.max(derniereAnnee, premiereAnnee);
    // Le rendement que le diviseur a servi d'avance : la pension servie se
    // revalorise au taux du compte divisé par 1 + ν, comme en Suède ; au
    // défaut, ν = 0, rien ne change.
    const prefinancement = 1 + simulateur.parametres.taux_anticipe_conversion;
    let index = 1;
    this._index = new Map([[this.premiereAnnee, index]]);
    for (let annee = this.premiereAnnee + 1; annee <= this.derniereAnnee; annee += 1) {
      // Le taux d'indexation est NOMINAL, les masses sont en euros constants :
      // on le déflate année par année, et non en bloc. Un produit de taux
      // nominaux divisé par une inflation cumulée serait la même chose ici,
      // mais cesserait de l'être dès qu'un plancher ou un lissage
      // s'appliquerait à l'un des deux — et il y en a un.
      index *= (1 + indexation.taux(annee).taux) / prefinancement
        * macro.coefficientPrix(annee, annee - 1);
      this._index.set(annee, index);
    }
    // La valeur de service convenue de chaque régime en points
    // (`coefficientPoints`), que les indicateurs de cycle de vie lisent
    // (`cycle-de-vie.js`) : bâtie à la première demande, les autres lecteurs
    // n'en ayant pas besoin. La rente nominale du pilier (`coefficient_nominal`)
    // n'est pas portée : le coût agrégé seul la lisait.
    this._simulateur = simulateur;
    this._points = null;
    // Le sort de chaque caisse sous la proposition (`transition.js`) : voir
    // `parLaProposition`.
    this.transition = simulateur.transition;
    // Le fonds des mauvaises années, à la première demande : voir `fonds`.
    this._fonds = null;
  }

  /** Les séries de la valeur de service convenue, en euros constants. */
  _series() {
    if (this._points !== null) return this._points;
    const macro = this._simulateur.macro;
    const valeurs = this._simulateur.scenarioActuel.valeursPoint;
    this._points = new Map();
    for (const regime of valeurs.regimesConvenus("valeur_service")) {
      const derniere = valeurs.derniereAnneeServie(regime);
      let reelle = 1;
      const serie = new Map([[this.premiereAnnee, reelle]]);
      for (let annee = this.premiereAnnee + 1; annee <= this.derniereAnnee; annee += 1) {
        if (derniere !== null && derniere !== undefined && annee > derniere) {
          reelle *= valeurs.indiceConvenu(regime, "valeur_service", annee - 1, annee, macro,
            ["prix", 1]) * macro.coefficientPrix(annee, annee - 1);
        }
        serie.set(annee, reelle);
      }
      this._points.set(regime, serie);
    }
    return this._points;
  }

  /**
   * Le régime qui sert, au bout de ses fusions, les points de `regime`, s'il a
   * une valeur de service convenue ; `null` sinon.
   */
  regimeConvenu(regime) {
    const points = this._series();
    const catalogue = this._simulateur.scenarioActuel.catalogue;
    let courant = regime;
    for (let i = 0; i <= catalogue.taille; i += 1) {
      if (points.has(courant)) return courant;
      const fiche = catalogue.contient(courant) ? catalogue.obtenir(courant) : null;
      if (fiche === null || !fiche.integre_dans) return null;
      courant = fiche.integre_dans;
    }
    return null;
  }

  /**
   * Ce que vaut en `annee`, en euros constants, un euro de pension servie en
   * points de `regime` (au bout de ses fusions) liquidé en `anneeLiquidation` :
   * le rapport de la valeur de service convenue à celle de la liquidation,
   * déflaté des prix. 1 pour un régime sans convention, et jusqu'au dernier
   * barème publié, que la projection lit en euros constants comme le reste du
   * scénario 1.
   */
  coefficientPoints(regime, anneeLiquidation, annee) {
    const serie = this._series().get(regime);
    if (serie === undefined || annee <= anneeLiquidation) return 1;
    const valeur = (millesime) => serie.get(
      Math.min(Math.max(millesime, this.premiereAnnee), this.derniereAnnee));
    return valeur(annee) / valeur(anneeLiquidation);
  }

  /**
   * Ce que vaut en `annee`, en euros constants, un euro que `caisse` servait en
   * `depuis`, tant qu'elle le sert elle-même : sa valeur de service si le COR en
   * projette une, les prix sinon.
   */
  coefficientDeLaCaisse(caisse, depuis, annee) {
    const convenu = caisse === null ? null : this.regimeConvenu(caisse);
    return convenu === null ? 1.0 : this.coefficientPoints(convenu, depuis, annee);
  }

  /**
   * Ce que la proposition sert en `annee` d'une pension prise en `depart`, de ce
   * que doit `caisse` (`null` : la retraite de base) : `[garde, prise]`, ce qu'il
   * reste d'un euro que la caisse servait elle-même, et ce qui est servi d'un
   * euro que ses cotisations valaient au compte, comptés l'un et l'autre au
   * départ, ou à la bascule pour qui est parti avant elle, en euros constants.
   * La règle est dans `Transition` (`transition.js`) : la caisse sert sa pension
   * à ses règles jusqu'à son entrée au compte, qui la mène ensuite par parts
   * égales à celle du compte, l'une et l'autre sur la masse salariale.
   *
   * `fonds` est le taux que le fonds des mauvaises années retient de ce que le
   * compte sert : les deux premiers sont ce qu'il en laisse, et deux autres
   * suivent, ce qu'il a retenu de chacun. `entiere`, la cible : la transition
   * finie, chaque caisse qui doit entrer au compte entrée.
   */
  coefficientsDeLaProposition(caisse, depart, annee, { fonds = 0.0, entiere = false } = {}) {
    const entree = this.transition.entreeDe(caisse);
    const depuis = Math.max(depart, this.anneeBascule);
    let part = this.transition.partDuCompte(caisse, depart, annee);
    if (entiere) part = entree === null ? 0.0 : 1.0;
    const jusqua = entree === null ? annee : Math.min(annee, Math.max(entree, depuis));
    const indice = fonds > 0.0
      ? this.coefficientSoutenu(jusqua, annee) : this.coefficient(jusqua, annee);
    const garde = (1.0 - part) * this.coefficientDeLaCaisse(caisse, depuis, jusqua) * indice;
    const prise = part * this.coefficient(depuis, jusqua) * indice;
    const taux = entree !== null && (entiere || annee >= entree) ? fonds : 0.0;
    return [garde * (1.0 - taux), prise * (1.0 - taux), garde * taux, prise * taux];
  }

  /** La pension elle-même, et ce que le fonds en a retenu, de ce que chaque
   *  caisse sert et de ce que le compte en servirait (`caissesDeLaProposition`),
   *  sous les réglages de `coefficientsDeLaProposition` ; `parCaisse`, ce que
   *  chacune en porte, et ce que le droit en servait au départ. */
  parLaProposition(caisses, depart, annee, reglages = {}) {
    let pension = 0.0;
    let contribution = 0.0;
    const parCaisse = [];
    for (const { caisse, droit, compte, au_depart = droit } of caisses) {
      const [garde, prise, retenueDeLaGarde, retenueDeLaPrise] = this
        .coefficientsDeLaProposition(caisse, depart, annee, reglages);
      const montant = garde * droit + prise * compte;
      parCaisse.push({ caisse, montant, au_depart });
      pension += montant;
      contribution += retenueDeLaGarde * droit + retenueDeLaPrise * compte;
    }
    return { pension, contribution, parCaisse };
  }

  /** Le fonds des mauvaises années, d'année en année après la bascule, et la
   *  hausse de l'indice qui l'a mené (`menerLeFonds`). */
  get fonds() {
    if (this._fonds === null) {
      const { parametres, indexation } = this._simulateur;
      const prefinancement = 1.0 + parametres.taux_anticipe_conversion;
      const hausses = new Map();
      for (let annee = this.anneeBascule + 1; annee <= this.derniereAnnee; annee += 1) {
        hausses.set(annee, (1.0 + indexation.taux(annee).taux) / prefinancement - 1.0);
      }
      this._fonds = {
        hausses,
        annees: menerLeFonds(parametres.taux_fonds_mauvaises_annees, hausses, prefinancement),
      };
    }
    return this._fonds;
  }

  /**
   * Le coefficient du compte (`coefficient`), une fois le fonds des mauvaises
   * années passé : le même tant que l'indice monte en euros ; tenu, l'année où
   * il baisse, de la part que le fonds comble.
   */
  coefficientSoutenu(depuis, annee) {
    const { hausses, annees } = this.fonds;
    let servie = 1.0;
    for (let un = Math.max(depuis, this.anneeBascule) + 1;
      un <= Math.min(annee, this.derniereAnnee); un += 1) {
      const manque = Math.max(0.0, servie / (1.0 + hausses.get(un)) - 1.0);
      servie = 1.0 + annees.get(un).part * manque;
    }
    return this.coefficient(depuis, annee) * servie;
  }

  _valeur(annee) {
    const borne = Math.min(Math.max(annee, this.premiereAnnee), this.derniereAnnee);
    return this._index.get(borne);
  }

  /**
   * Ce que vaut en `annee`, en euros constants, un euro de pension liquidé en
   * `anneeLiquidation`. Vaut exactement 1 l'année de la liquidation et avant
   * elle : une pension qui n'est pas encore servie ne se revalorise pas.
   */
  coefficient(anneeLiquidation, annee) {
    if (annee <= anneeLiquidation) return 1;
    const depart = this._valeur(anneeLiquidation);
    return depart ? this._valeur(annee) / depart : 1;
  }

  /**
   * La règle d'une pension servie sous `calcul`, ce que les couches d'un
   * univers notionnel demandent au moteur (`simulateur.calculs`).
   *
   * UN SCÉNARIO RÉTROACTIF PUR (2, 4) N'A PAS DE STOCK : le compte y a toujours
   * existé, aucune pension n'y a été liquidée sous un autre droit. Elle suit
   * donc l'indice du compte toute la retraite, la bascule comprise — c'est la
   * condition sous laquelle le capital se divise par l'espérance de vie (COR,
   * septième rapport, 2010, annexe 8) : lui garder les prix après la bascule
   * lui rendait moins que son capital. La règle du stock (`coefficientStock`)
   * est celle d'une réforme qui commence à la bascule (3 et 5). La proposition
   * (6) a la sienne, caisse par caisse (`parLaProposition`).
   *
   * `dejaServie` est la part de cette pension qu'un départ d'avant la bascule
   * servait déjà (`pension_deja_servie`, scénarios 3 et 5) : elle a la règle du
   * stock, le reste celle du compte.
   */
  coefficientSous(calcul, anneeLiquidation, annee, dejaServie = 0.0) {
    if (!calcul.prospectif) return this.coefficient(anneeLiquidation, annee);
    const sien = this.coefficientStock(anneeLiquidation, annee);
    if (dejaServie <= 0.0) return sien;
    const veille = this.anneeBascule - 1;
    const stock = this.coefficientStock(veille, annee)
      / this.coefficientStock(veille, anneeLiquidation);
    return (1.0 - dejaServie) * sien + dejaServie * stock;
  }

  /**
   * Le même coefficient, avec la règle du STOCK à la bascule : celle des
   * scénarios 3 et 5, qui commencent à elle (`coefficientSous`). Une pension
   * liquidée à compter de la bascule suit la règle du compte depuis sa
   * liquidation. Liquidée avant, elle garde les prix que le droit lui a promis,
   * soit un, sous `prix` ; sous `reindexe`, la réforme la prend à sa règle le
   * jour de la bascule.
   */
  coefficientStock(anneeLiquidation, annee) {
    const bascule = this.anneeBascule;
    if (anneeLiquidation >= bascule) return this.coefficient(anneeLiquidation, annee);
    return this.stockSurLesPrix ? 1 : this.coefficient(bascule, annee);
  }
}

/**
 * La dernière année des plans de revalorisation : la pension majorée de
 * référence les remplace pour les pensions dues depuis 2009, et compte leurs
 * points de 2008 (D. 732-112). Voir `DERNIERE_ANNEE_DES_PLANS` du Python.
 */
export const DERNIERE_ANNEE_DES_PLANS = 2008;
/**
 * La pension majorée de référence s'ouvre aux pensions prises avant elle le
 * 1er janvier 2009, à la règle des pensions dues jusqu'à celle de 2022 ; le
 * taux plein n'est exigé que des pensions prises depuis 2002 (D. 732-109).
 */
export const PMR_DES_PENSIONS_PRISES_AVANT = "2009-01-01";
export const DERNIERE_REGLE_DES_PENSIONS_PRISES_AVANT = "2023-08-31";
export const TAUX_PLEIN_DE_LA_PMR_DEPUIS = "2002-01-01";
/**
 * La pension majorée de référence unique, applicable aux pensions dues depuis
 * le 1er janvier 2022, « y compris aux pensions de retraite ayant pris effet
 * avant » (loi n° 2021-1679) : celle d'une pension prise de 2009 à 2021 se
 * refait chaque année depuis. Voir `PMR_UNIQUE` du Python.
 */
export const PMR_UNIQUE = "2022-01-01";

/** Si le minimum de pension des industries électriques et gazières a changé depuis la date d'effet. */
const minimumDesIegRevise = (regimes) => regimes.some(({ regime, revision }) => (
  regime === minimumIeg.REGIME && revision !== 0.0));

/**
 * Si la situation familiale ou les ressources de l'assuré ont changé depuis la
 * date d'effet `debut` de sa pension des non-salariés agricoles, autrement que
 * par les revalorisations, à temps pour réviser sa majoration à l'échéance
 * `fin` (D. 732-114, la révision prenant effet le mois qui suit) : la
 * réversion du régime ouverte depuis, au plus tard le mois de l'échéance ;
 * une pension étrangère, une autre pension de `datees` ou une étape de la
 * majoration pour enfants d'`avantages`, qui peut tomber dans le mois du départ,
 * commencée depuis, au plus tard le mois qui précède.
 */
export function modificationConstatee(carriere, datees, avantages, debut, fin) {
  const rang = (jour) => {
    const [annee, mois] = jour.split("-").map(Number);
    return new DateMois(annee, mois).rang;
  };
  const depart = rang(debut);
  const echeance = rang(fin);
  const reversion = carriere.reversionAgricole;
  if (reversion !== null && depart < reversion.debut.rang && reversion.debut.rang <= echeance) {
    return true;
  }
  if (carriere.pensionsEtrangeres.some((p) => depart < p.debut.rang && p.debut.rang < echeance)) {
    return true;
  }
  const jours = [...datees.map(([, , jour]) => jour),
    ...avantages.flatMap((avantage) => [avantage.a_venir, avantage.a_charge]
      .flatMap((etapes) => (etapes ?? []).slice(1).map(([jour]) => jour)))];
  return jours.some((jour) => debut < jour && rang(jour) < echeance);
}

/**
 * La révision d'une pension des non-salariés agricoles déjà liquidée, menée
 * jusqu'à l'échéance `fin` : les plans de revalorisation, à la règle des
 * pensions dues l'année de l'échéance, 2008 au plus, puis la pension majorée
 * de référence ouverte en 2009 aux pensions prises avant, écrêtée sur toutes
 * les pensions et les majorations pour enfants `enfants` ; depuis 2022, la PMR
 * unique, refaite à la règle des pensions dues, à la place de celle d'une
 * pension prise de 2009 à 2021 ; la révision, quand la situation familiale ou
 * les ressources ont changé depuis le départ (D. 732-114,
 * `modificationConstatee`), qui refait à l'échéance la majoration d'une
 * pension prise depuis 2009 à la règle de sa date d'effet, sans y compter le
 * complément différentiel `complement`, qui se calcule après elle, comme à la
 * liquidation. Modifie la base de `regimes` en place et rend le calcul, ou
 * `null`. Voir `reviser_les_exploitants` du Python.
 */
export function reviserLesExploitants(moteur, resultat, datees, regimes, servie, mensuel2019,
  fin, enfants, complement) {
  const exploitant = resultat.exploitant_agricole ?? null;
  if (exploitant === null) return null;
  const datee = datees.find(([p]) => p.regime === exploitant.regime);
  if (datee === undefined) return null;
  const [pension, a, debut] = datee;
  const carriere = exploitant.carriere;
  const auDepart = exploitant.plans !== null ? exploitant.plans.points : 0.0;
  const coefficient = servie.coefficient(pension, a, debut, fin, mensuel2019)[0];

  // Les plans, à la règle de l'année de l'échéance, 2008 au plus : celle des
  // pensions prises avant 1997 les révise depuis 1997.
  let anneeDesPlans = null;
  let servis = auDepart;
  let plans = 0.0;
  const annee = Math.min(Number(fin.slice(0, 4)), DERNIERE_ANNEE_DES_PLANS);
  const quand = dateIso(annee, 1, 1);
  const regle = moteur.fichesDatees.regle(FICHE_DE_LA_MAJORATION_PROPORTIONNELLE, quand);
  if (annee > Number(debut.slice(0, 4)) && regle && regle.existe) {
    const revisee = majorationRetraiteProportionnelle(moteur, carriere, exploitant.eligible,
      exploitant.pension, exploitant.trimestres, quand);
    servis = revisee !== null ? revisee.points : 0.0;
    const menee = coefficient / servie.coefficient(pension, a, debut, quand, mensuel2019)[0];
    const aLEcheance = revisee === null ? 0.0 : revisee.complement * menee;
    const deja = exploitant.plans === null ? 0.0 : exploitant.plans.complement * coefficient;
    anneeDesPlans = annee;
    plans = aLEcheance - deja;
  }

  // La pension majorée de référence de 2009, aux pensions prises avant.
  let entiere = null;
  let pmr = 0.0;
  if (debut < PMR_DES_PENSIONS_PRISES_AVANT && PMR_DES_PENSIONS_PRISES_AVANT <= fin) {
    let base = 0.0;
    let ressources = enfants;
    for (const r of regimes) {
      const montant = servieALEcheance(r.regime === exploitant.regime ? { ...r, plans } : r);
      if (r.regime === exploitant.regime) base = montant;
      ressources += montant;
    }
    const [anneeFin, moisFin] = fin.split("-").map(Number);
    ressources += pensionsEtrangeresServies(moteur.macro, carriere,
      new DateMois(anneeFin, moisFin));
    const reglePmr = moteur.pensionMajoreeReference.regle(
      fin < DERNIERE_REGLE_DES_PENSIONS_PRISES_AVANT
        ? fin : DERNIERE_REGLE_DES_PENSIONS_PRISES_AVANT);
    // La durée de chef d'une pension prise avant 1997, celle que ses points
    // au compte reconstituent (D. 732-110, III).
    const eligible = (exploitant.chefReconstitue ?? null) === null ? exploitant.eligible
      : { ...exploitant.eligible, chef: exploitant.chefReconstitue };
    const majoree = pensionMajoree(moteur, carriere, eligible,
      { ...exploitant.pension, montant: base }, ressources, {
        quand: new DateMois(anneeFin, moisFin), regle: reglePmr,
        tauxPleinRequis: debut >= TAUX_PLEIN_DE_LA_PMR_DEPUIS, surcoteComprise: true,
      });
    if (majoree !== null) {
      entiere = majoree.entiere;
      pmr = majoree.complement;
    }
  } else if (PMR_DES_PENSIONS_PRISES_AVANT <= debut && (
    (debut < PMR_UNIQUE && PMR_UNIQUE <= fin) || minimumDesIegRevise(regimes)
    || modificationConstatee(carriere, datees, resultat.avantages_appliques, debut, fin))) {
    const unique = debut < PMR_UNIQUE && PMR_UNIQUE <= fin;
    const servieAuDepart = (exploitant.pmr ?? 0.0) * coefficient;
    let base = 0.0;
    let ressources = enfants - servieAuDepart - (unique ? 0.0 : complement);
    for (const r of regimes) {
      const montant = servieALEcheance(r);
      if (r.regime === exploitant.regime) base = montant - servieAuDepart;
      ressources += montant;
    }
    const [anneeFin, moisFin] = fin.split("-").map(Number);
    ressources += pensionsEtrangeresServies(moteur.macro, carriere,
      new DateMois(anneeFin, moisFin));
    // La PMR unique, à la règle des pensions dues ; la révision, à celle de
    // la date d'effet, que la liquidation a servie.
    const reglePmr = !unique ? null : {
      ...moteur.pensionMajoreeReference.regle(
        fin < DERNIERE_REGLE_DES_PENSIONS_PRISES_AVANT
          ? fin : DERNIERE_REGLE_DES_PENSIONS_PRISES_AVANT),
      duree_minimale: moteur.pensionMajoreeReference.regle(debut).duree_minimale,
    };
    const majoree = pensionMajoree(moteur, carriere, exploitant.eligible,
      { ...exploitant.pension, montant: base }, ressources, {
        quand: new DateMois(anneeFin, moisFin), regle: reglePmr,
      });
    if (majoree !== null) entiere = majoree.entiere;
    pmr = (majoree === null ? 0.0 : majoree.complement) - servieAuDepart;
  }
  if (plans === 0.0 && pmr === 0.0) return null;
  for (const r of regimes) {
    if (r.regime === exploitant.regime) {
      r.plans = plans;
      r.pmr = pmr;
      r.aujourd_hui = servieALEcheance(r);
    }
  }
  return {
    annee_des_plans: anneeDesPlans, points_a_la_liquidation: auDepart, points_servis: servis,
    plans, pmr_entiere: entiere, pmr,
  };
}
