/**
 * La caisse des navigants de l'aviation civile : ce qu'elle compte de leurs années sans vol, et
 * sur quel salaire (fiche `crpn_annees_sans_vol`, lue à la date d'effet) ; et le salaire moyen de
 * sa pension, ses vingt-cinq meilleures annuités et ses deux tranches (fiche
 * `crpn_pension_des_navigants`).
 *
 * La caisse sépare deux durées. Les « services valables pour la retraite » (R. 426-13 du code
 * de l'aviation civile, puis R. 6527-28 du code des transports) ouvrent le droit et font la
 * décote : le congé de maternité y entre sans cotisation, le service militaire aussi, à qui a
 * vingt ans de services. Les « annuités validées à titre onéreux », cotisées ou rachetées,
 * font le montant et le salaire moyen (R. 6527-36 et R. 6527-43), le service militaire n'y
 * ajoutant qu'au-delà de vingt-cinq (R. 6527-39). Des années sans vol, n'y entrent que celles
 * qu'un tiers cotise : les mois de maladie que paient l'employeur puis la prévoyance, et le
 * chômage pour lequel l'Unédic verse à la caisse, chacun sur le salaire que ce versement
 * représente. Aucun rachat n'est présumé.
 */

import { MOIS_PAR_AN } from "../calendrier.js";
import { chomageComplementaires, dureeServie, salaireMoyenAnnuel } from "../carriere.js";
import { SANS_DATE_D_EFFET, aLAnneeDEffet, dateDEffet } from "./commun.js";
import * as coordonner from "./coordonner.js";

export const FICHE_DES_ANNEES_SANS_VOL = "crpn_annees_sans_vol";
export const FICHE_DE_LA_PENSION_DES_NAVIGANTS = "crpn_pension_des_navigants";

/** Les régimes de la caisse : ses deux tranches de salaire. */
export const REGIMES_DES_NAVIGANTS = Object.freeze(["crpnpac", "crpnpac_tranche_2"]);

/** Les régimes dont l'Unédic applique les taux à la caisse des navigants (conventions, art. 4). */
const COMPLEMENTAIRES_DU_PRIVE = ["arrco", "agirc", "agirc_arrco"];

const CHOMAGE_INDEMNISE = "chomage_indemnise";
const SERVICE_MILITAIRE = "service_militaire";

const STATUTS = new WeakMap();

/** Les statuts que la caisse affilie, lus une fois par jeu d'affiliations. */
export function statutsDesNavigants(moteur) {
  let statuts = STATUTS.get(moteur.affiliations);
  if (statuts === undefined) {
    statuts = new Set(coordonner.statutsRoutesVers(moteur, REGIMES_DES_NAVIGANTS));
    STATUTS.set(moteur.affiliations, statuts);
  }
  return statuts;
}

/** Les paramètres de la version de cette date d'effet ; sans date, ceux de la dernière. */
export const regleDesAnneesSansVol = (moteur, effet = null) => (
  moteur.fichesDatees.regle(FICHE_DES_ANNEES_SANS_VOL, effet ?? SANS_DATE_D_EFFET));

/** La caisse, née en 1952, affilie-t-elle l'assuré au titre de cette ligne ? */
const estAffilie = (moteur, ligne) => statutsDesNavigants(moteur).has(ligne.affiliation)
  && ligne.annee >= moteur.catalogue.obtenir(REGIMES_DES_NAVIGANTS[0]).creation;

const tauxDeLaCaisse = (moteur, annee) => (
  moteur.catalogue.obtenir(REGIMES_DES_NAVIGANTS[0]).deLAnnee(annee)[0].taux_cotisation_retraite);

/** La dernière année de vol de l'assuré, à cette ligne ou avant elle ; `null` s'il n'a pas volé. */
const dernierVol = (moteur, carriere, ligne) => carriere.lignes.filter((autre) => (
  autre.cotise && autre.annee <= ligne.annee && estAffilie(moteur, autre))).at(-1) ?? null;

/**
 * Ce que tant de mois de cette année sans vol auraient valu au salaire d'avant : celui de la
 * saisie, ou, d'un relevé qui ne le dit pas, celui du dernier vol, porté à l'année sans vol
 * comme le salaire moyen.
 */
export function salaireDesMois(moteur, carriere, ligne, mois) {
  if (ligne.revenu_reference > 0) {
    return ligne.revenu_reference * mois / (ligne.fraction_annee * MOIS_PAR_AN);
  }
  const vol = dernierVol(moteur, carriere, ligne);
  const [alors, depuis] = [vol, ligne].map(({ annee }) => salaireMoyenAnnuel(moteur.macro, annee));
  return vol.revenu * mois / (vol.fraction_annee * MOIS_PAR_AN) * depuis / alors;
}

/**
 * Ce que l'Unédic verse à la caisse pour les mois de cette ligne de chômage : sur 60 % du
 * salaire de référence, borné à quatre plafonds, les taux appelés de l'Arrco jusqu'à un
 * plafond et de l'Agirc au-delà, dans la limite de celui de la caisse.
 */
export function cotisationsDeLUnedic(moteur, carriere, ligne, mois) {
  const chomage = chomageComplementaires(moteur.macro.paquet);
  const plafond = moteur.macro.plafond_securite_sociale.valeur(ligne.annee) * mois / MOIS_PAR_AN;
  const salaire = Math.min(salaireDesMois(moteur, carriere, ligne, mois),
    chomage.plafondSalaireReference * plafond);
  const limite = tauxDeLaCaisse(moteur, ligne.annee);
  let cotisation = 0.0;
  for (const code of COMPLEMENTAIRES_DU_PRIVE) {
    for (const periode of moteur.catalogue.obtenir(code).deLAnnee(ligne.annee)) {
      const [basse, haute] = periode.bornesAssietteEnEuros(plafond, ligne.annee);
      cotisation += Math.max(0.0, Math.min(salaire, haute ?? Infinity) - basse)
        * Math.min(periode.taux_cotisation_retraite, limite);
    }
  }
  return chomage.assurancePartCotisation * cotisation;
}

/** Les mois d'incapacité des années d'avant, de suite et au même motif. */
function moisDIncapaciteDAvant(carriere, ligne) {
  let mois = 0;
  for (let annee = ligne.annee - 1; ; annee -= 1) {
    const avant = carriere.lignesDe(annee).find((autre) => (
      autre.type_periode === ligne.type_periode && autre.affiliation === ligne.affiliation));
    if (avant === undefined) {
      return mois;
    }
    mois += carriere.moisRetenus(avant);
  }
}

/** Les mois de cette année sans vol, si l'assuré avait déjà un contrat de navigant. */
const moisSansVol = (moteur, carriere, ligne) => (
  ligne.cotise || !estAffilie(moteur, ligne) || dernierVol(moteur, carriere, ligne) === null
    ? 0 : carriere.moisRetenus(ligne));

/**
 * Les mois de cette année sans vol qu'un tiers cotise à la caisse, le `salaire` qu'ils portent,
 * et, du chômage, ce que l'Unédic verse (`cotisation`) ; `null` quand personne ne cotise : ni
 * l'Unédic, ni un employeur, avant le premier contrat de navigant. `regle` : la version de la
 * date d'effet, ou la dernière, pour ce qui a été versé.
 */
export function versementsSansVol(moteur, carriere, ligne, regle) {
  const mois = moisSansVol(moteur, carriere, ligne);
  if (mois <= 0) {
    return null;
  }
  if (ligne.type_periode === CHOMAGE_INDEMNISE) {
    if (!(ligne.annee >= regle.chomage_indemnise_depuis)) {
      return null;
    }
    const cotisation = cotisationsDeLUnedic(moteur, carriere, ligne, mois);
    return { mois, salaire: cotisation / tauxDeLaCaisse(moteur, ligne.annee), cotisation };
  }
  const entier = regle.mois_de_salaire_entier[ligne.type_periode];
  if (entier === undefined) {
    return null;
  }
  const avant = moisDIncapaciteDAvant(carriere, ligne);
  const jusquAu = (rang) => Math.max(0, Math.min(avant + mois, rang) - avant);
  const entiers = jusquAu(entier);
  const demis = jusquAu(entier + regle.mois_de_demi_salaire[ligne.type_periode]) - entiers;
  const deLaPrevoyance = ligne.annee >= (regle.prevoyance_depuis ?? Infinity)
    ? mois - entiers - demis : 0;
  const payes = entiers + demis + deLaPrevoyance;
  return payes <= 0 ? null : {
    mois: payes,
    salaire: salaireDesMois(moteur, carriere, ligne,
      entiers + demis / 2 + deLaPrevoyance * (regle.prevoyance_part_du_salaire ?? 0)),
  };
}

/** Un régime spécial, ou la fonction publique, compte-t-il cette année de service militaire ? */
function comptePourUnRegimeSpecial(moteur, carriere, ligne) {
  return coordonner.regimesDe(moteur, ligne, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee))
    .some((code) => moteur.catalogue.contient(code)
      && ["special", "fonction_publique"].includes(moteur.catalogue.obtenir(code).famille)
      && ["base", "integre"].includes(moteur.catalogue.obtenir(code).etage));
}

/** Les années de vol de la carrière. */
const vols = (moteur, carriere) => carriere.tranchesDeService(
  (statut) => statutsDesNavigants(moteur).has(statut), coordonner.borneCarriere(carriere));

/** Les années de service militaire que nul régime spécial ne compte dans sa pension. */
const serviceMilitaire = (moteur, carriere) => carriere.lignes.filter((ligne) => (
  ligne.type_periode === SERVICE_MILITAIRE && carriere.moisRetenus(ligne) > 0
  && !comptePourUnRegimeSpecial(moteur, carriere, ligne)));

/**
 * Les mois de services civils : de vol, et d'incapacité payée (`incapacites`, des couples
 * `[année, mois]`). Avant ce jour, « AAAA-MM-JJ », si l'appelant en donne un.
 */
function moisDeServicesCivils(moteur, carriere, incapacites, avant = null) {
  const [annee, mois] = avant === null ? [Infinity, 1] : avant.split("-").map(Number);
  return [...vols(moteur, carriere), ...incapacites.map(([an, siens]) => (
    { annee: an, debut: 1, mois: siens }))].reduce((total, tranche) => total + Math.max(0,
    Math.min(tranche.mois, (annee - tranche.annee) * MOIS_PAR_AN + mois - tranche.debut)), 0);
}

/**
 * Ce que la caisse compte des années sans vol : pour chaque ligne qu'elle compte, ses mois
 * `valables`, à l'ouverture du droit et à la décote ; ses mois `liquides`, au montant de la
 * pension ; ses mois `onereux` et le `salaire` qu'ils portent à la moyenne, en euros de
 * l'année. Les seuls mois liquidés sans l'être à titre onéreux sont ceux du service militaire,
 * de 1984 à 1995.
 */
export function anneesSansVol(moteur, carriere) {
  const comptees = new Map();
  if (!carriere.lignes.some((ligne) => ligne.cotise && estAffilie(moteur, ligne))) {
    return comptees;
  }
  const regle = regleDesAnneesSansVol(moteur, dateDEffet(carriere));
  const incapacites = [];
  for (const ligne of carriere.lignes) {
    const verse = versementsSansVol(moteur, carriere, ligne, regle);
    if (verse !== null) {
      const { mois, salaire } = verse;
      comptees.set(ligne, { valables: mois, liquides: mois, onereux: mois, salaire });
      if (ligne.type_periode !== CHOMAGE_INDEMNISE) {
        incapacites.push([ligne.annee, mois]);
      }
    } else if ((regle.periodes_gratuites ?? []).includes(ligne.type_periode)) {
      const mois = moisSansVol(moteur, carriere, ligne);
      if (mois > 0) {
        comptees.set(ligne, { valables: mois, liquides: 0, onereux: 0, salaire: 0.0 });
      }
    }
  }
  const demandees = regle.service_militaire_annees_de_services ?? Infinity;
  if (moisDeServicesCivils(moteur, carriere, incapacites) + 1e-6 >= demandees * MOIS_PAR_AN) {
    for (const ligne of serviceMilitaire(moteur, carriere)) {
      const mois = carriere.moisRetenus(ligne);
      comptees.set(ligne, { valables: mois,
        liquides: regle.service_militaire_au_montant ? mois : 0, onereux: 0, salaire: 0.0 });
    }
  }
  return comptees;
}

/**
 * Les services valables de la carrière, tranche par tranche et dans l'ordre, comme
 * `Carriere.tranchesDeService` : les vols et les années sans vol que la caisse compte. Le
 * service militaire n'en est, sous `armee`, que pour les annuités : les services qu'il demande
 * à l'affilié ne le comprennent pas.
 */
export function servicesValables(moteur, carriere, { armee = false } = {}) {
  const sansVol = [...anneesSansVol(moteur, carriere)]
    .filter(([ligne]) => armee || ligne.type_periode !== SERVICE_MILITAIRE)
    .map(([{ affiliation, annee, type_periode: motif }, { valables }]) => (
      { statut: affiliation, annee, debut: 1, mois: valables, motif }));
  return [...vols(moteur, carriere), ...sansVol]
    .sort((a, b) => a.annee - b.annee || a.debut - b.debut);
}

/** Le navigant part-il d'un chômage que l'Unédic indemnise après un contrat de navigant ? */
export function chomeurAuDepart(moteur, carriere) {
  const derniere = carriere.lignes.filter((ligne) => carriere.moisRetenus(ligne) > 0).at(-1);
  return derniere !== undefined && derniere.type_periode === CHOMAGE_INDEMNISE
    && statutsDesNavigants(moteur).has(derniere.affiliation);
}

/** Les paramètres de la pension, dans la version de sa date d'effet. */
const regleDeLaPension = (moteur, carriere) => moteur.fichesDatees.regle(
  FICHE_DE_LA_PENSION_DES_NAVIGANTS, dateDEffet(carriere));

/**
 * Les annuités que la pension retient au plus. Avant 2012, « dans la limite de vingt-cinq »
 * (R. 426-16-1, rédaction de 1984 : `annuites_maximum`). Depuis 2012, « dans la limite d'une
 * durée [...] égale à la valeur "a" [...] divisée par 360 » (R. 426-16-1, rédaction du décret
 * n° 2011-1500, puis R. 6527-43), « a » bornée à 9 360 jours pour les pensions prenant effet en
 * 2012, 360 de plus chaque année, 14 400 en 2026 (R. 426-5, d ; `plafond_a_jours`), puis à tous
 * les jours cotisés depuis 2027 (R. 6527-40) : aucune limite.
 */
export function limiteDesAnnuites(moteur, carriere) {
  const regle = regleDeLaPension(moteur, carriere);
  if (regle.annuites_maximum != null) {
    return Number(regle.annuites_maximum);
  }
  const jours = aLAnneeDEffet(regle.par_annee_d_effet.plafond_a_jours,
    carriere.dateLiquidation.annee);
  return jours === null ? Infinity : jours / Number(regle.jours_par_annuite);
}

/** Les bornes, en plafonds de la sécurité sociale, de la tranche de salaire de ce régime. */
const bornesDeLaTranche = (moteur, code, annee) => (
  moteur.catalogue.obtenir(code).deLAnnee(annee)[0].bornesAssietteEnPass());

/** Le salaire d'une année, « plafonné à la limite supérieure de la deuxième tranche ». */
export function salairePlafonne(moteur, annee, salaire, fraction) {
  const [, limite] = bornesDeLaTranche(moteur, REGIMES_DES_NAVIGANTS[1], annee);
  return Math.min(salaire,
    limite * moteur.macro.plafond_securite_sociale.valeur(annee) * fraction);
}

/**
 * La part TV à laquelle comptent les annuités au-delà des vingt-cinq meilleures (R. 426-5, d,
 * puis R. 6527-41) : 0,4 jusqu'en juin 1995 ; depuis, elle croît avec les annuités et avec l'âge à
 * la date d'effet au-delà de cinquante ans, et, depuis 2012, plus vite passé cinquante-cinq ans et
 * trente annuités.
 */
function partDesAutresAnnuites(regle, carriere, annuites) {
  const { annee } = carriere.dateLiquidation;
  const age = carriere.age_liquidation;
  const supplement = aLAnneeDEffet(regle.par_annee_d_effet.coefficient_b, annee) ?? 0;
  const parAnneeDAge = (regle.tv_par_annee_d_age ?? 0)
    * (aLAnneeDEffet(regle.tv_b_de_1995, annee) ?? 1);
  return Math.min(regle.tv_maximum ?? Infinity, regle.tv_de_base
    + parAnneeDAge * (age - (regle.tv_age_de_base ?? age))
    + (regle.tv_par_annuite ?? 0) * (annuites - regle.meilleures_annuites)
    + supplement * (Math.max(0, age - (regle.tv_age_du_supplement ?? Infinity))
      + Math.max(0, annuites - (regle.tv_annuites_du_supplement ?? Infinity))));
}

/**
 * NJV : les années de service militaire que le salaire moyen majoré compte sans versement,
 * « précédées et suivies de services civils », à qui en a le nombre d'années que la version
 * demande, avant le jour qu'elle écrit.
 */
function anneesMilitairesMajorees(moteur, carriere, regle, sansVol) {
  const incapacites = [...sansVol].filter(([ligne, { onereux }]) => (
    onereux > 0 && ligne.type_periode !== CHOMAGE_INDEMNISE))
    .map(([ligne, { onereux }]) => [ligne.annee, onereux]);
  const demandees = regle.service_militaire_majore_annees ?? Infinity;
  if (moisDeServicesCivils(moteur, carriere, incapacites,
    regle.service_militaire_majore_avant ?? null) + 1e-6 < demandees * MOIS_PAR_AN) {
    return 0;
  }
  const annees = vols(moteur, carriere).map(({ annee }) => annee);
  return serviceMilitaire(moteur, carriere)
    .filter(({ annee }) => annees[0] < annee && annee < annees.at(-1))
    .reduce((mois, ligne) => mois + carriere.moisRetenus(ligne), 0) / MOIS_PAR_AN;
}

/**
 * Le salaire moyen que la pension multiplie par ses annuités. Jusqu'à vingt-cinq, la moyenne des
 * salaires de toutes (R. 426-5, c, puis R. 6527-36). Au-delà, le « salaire moyen indexé majoré »
 * (R. 426-5, d, puis R. 6527-39 et R. 6527-40) : les vingt-cinq meilleures en entier, les autres
 * et le service militaire à la part TV, divisées par les annuités que la pension retient.
 * `annees` : de chaque année, le salaire aux euros de la date d'effet, et la part qu'elle dure.
 */
function salaireMoyenIndexe(moteur, carriere, annees, sansVol) {
  const regle = regleDeLaPension(moteur, carriere);
  const annuites = annees.reduce((total, [, part]) => total + part, 0.0);
  const somme = annees.reduce((total, [salaire]) => total + salaire, 0.0);
  if (annuites <= regle.meilleures_annuites + 1e-6) {
    return somme / annuites;
  }
  let reste = regle.meilleures_annuites;
  let meilleures = 0.0;
  for (const [salaire, part] of [...annees].sort((a, b) => b[0] / b[1] - a[0] / a[1])) {
    const retenue = Math.min(part, reste);
    meilleures += salaire * retenue / part;
    reste -= retenue;
  }
  const militaires = anneesMilitairesMajorees(moteur, carriere, regle, sansVol);
  const autres = somme - meilleures + militaires * meilleures / regle.meilleures_annuites;
  const part = partDesAutresAnnuites(regle, carriere,
    annuites + (regle.tv_compte_le_service_militaire ? militaires : 0));
  return (meilleures + part * autres) / Math.min(annuites, limiteDesAnnuites(moteur, carriere));
}

/**
 * La part du salaire moyen que liquide ce régime : « le salaire moyen indexé de carrière […] est
 * divisé en deux tranches » (R. 6527-43 du code des transports), la première jusqu'à quatre fois
 * le plafond annuel de l'année d'effet (R. 6527-44), moins de 2005 à 2020 (fiche
 * `crpn_pension_des_navigants`). C'est la moyenne qui se coupe, non le salaire de chaque année.
 * La valeur d'une seule année d'effet (décret n° 2011-1500, article 26, IV) prime sur celle que
 * le code écrit ; sans valeur, la borne du régime.
 */
export function salaireMoyenDeLaTranche(moteur, code, carriere, annees, sansVol) {
  const moyen = salaireMoyenIndexe(moteur, carriere, annees, sansVol);
  const { annee } = carriere.dateLiquidation;
  const [limite = null] = (regleDeLaPension(moteur, carriere)
    .par_annee_d_effet.coefficient_premiere_tranche ?? [])
    .filter(([debut, fin]) => debut <= annee && annee < fin)
    .sort((a, b) => (a[1] - a[0]) - (b[1] - b[0]));
  const premiere = (limite === null
    ? bornesDeLaTranche(moteur, REGIMES_DES_NAVIGANTS[0], annee)[1] : Number(limite[2]))
    * moteur.macro.plafond_securite_sociale.valeur(annee);
  return code === REGIMES_DES_NAVIGANTS[0] ? Math.min(moyen, premiere)
    : Math.max(0.0, moyen - premiere);
}
