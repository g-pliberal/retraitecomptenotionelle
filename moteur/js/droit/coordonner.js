/**
 * Coordonner les affiliations (docs/architecture.md, § 7.2).
 *
 * Le rétablissement de l'agent parti de la fonction publique sans
 * droit à pension (`retablir`), le routage de chaque ligne vers les régimes
 * qui la reçoivent (`regimesDe`), et les groupes de régimes que le droit fait
 * liquider ensemble (`groupesDeSuccession`), que le relevé écrit une fois les
 * droits acquis. Ce que l'étape écrit, `Coordination`, suit son schéma,
 * `data/reference/etapes/coordonner_les_affiliations.yaml`.
 */

import { premierDuMois, premierJanvier } from "../axes.js";
import { DateMois, MOIS_PAR_AN, trimestresCivils } from "../calendrier.js";
import {
  AnneeCarriere, INTERRUPTIONS_DE_RUPTURE, dureeServie, finDeLaLigne, finDeLaTranche,
} from "../carriere.js";
import { moisDe } from "../chronologie.js";
import { PENSION_MILITAIRE, estAPart, statutAPart } from "../pension-militaire.js";
import { nomFiabilite, Fiabilite } from "../serie.js";
import {
  SANS_DATE_D_EFFET, dateDEffet, derniereAnnee, periodeDeLiquidation, plafonneeAvantUnAge,
} from "./commun.js";
import { coordonnerLesPeriodes, donneesDeLaPeriode } from "./etranger.js";
import * as compter from "./compter.js";
import * as ieg from "./ieg.js";
import * as ouvrir from "./ouvrir.js";

/**
 * La version du schéma de l'étape : la deuxième dit ce que la coordination fait
 * des périodes passées hors de France, la troisième où vont les années d'un régime
 * spécial qui ne pensionne pas son agent, et qui en doit la pension.
 */
export const SCHEMA_VERSION = 3;

/** Les trois régimes que L. 5 et L. 11 du code des pensions interpénètrent. */
const REGIMES_INTERPENETRES = Object.freeze(["fonction_publique_etat", "cnracl", "fspoeie"]);

/**
 * Les régimes que L. 13 du code des pensions et le XXIV visent : l'État, par
 * renvoi la CNRACL et le FSPOEIE, et la pension militaire que l'État sert à part
 * (`avecLaPensionMilitaireAPart`).
 */
export const REGIMES_CODE_DES_PENSIONS = new Set([...REGIMES_INTERPENETRES, PENSION_MILITAIRE]);

/**
 * Les régimes dont le statut renvoie, pour la pension, à ce même code : celui du personnel
 * de la caisse des mines (titre II, article 40). Ils n'en sont pas interpénétrés.
 */
export const REGIMES_RENVOYANT_AU_CODE = new Set(["canssm_personnel"]);

/**
 * Les trois régimes que la liquidation unique des régimes alignés réunit — le
 * régime général, les salariés agricoles et la sécurité sociale des
 * indépendants sous ses trois noms. Les exploitants agricoles n'en sont pas :
 * la LURA ne vise que les SALARIÉS agricoles.
 */
export const REGIMES_ALIGNES = new Set([
  "regime_general", "msa_salaries", "cancava", "organic", "rsi",
]);
/** La clé sous laquelle ils se réunissent : ce n'est pas un régime. */
export const REGIMES_ALIGNES_TETE = "regimes_alignes";
/**
 * Le régime des personnes non salariées des professions agricoles, que
 * R. 173-3-2 range avec les régimes alignés pour partager les vingt-cinq années
 * du revenu moyen, depuis 2026.
 */
export const REGIME_DES_NON_SALARIES_AGRICOLES = "msa_non_salaries";
/**
 * Depuis les pensions prenant effet au 1er janvier 2004, le nombre d'années du
 * salaire annuel moyen se partage entre les régimes alignés que la liquidation
 * unique ne réunit pas (R. 173-4-3 ; circulaire Cnav n° 2004/29). Rang du
 * mois, comme `LURA_DATE_EFFET`.
 */
export const REPARTITION_ENTRE_REGIMES_ALIGNES_DEPUIS = 2004 * 12 + 0;
/** Les artisans et les commerçants n'y comptent que leurs années depuis 1973. */
export const REGIMES_DES_ARTISANS_ET_COMMERCANTS = new Set(["cancava", "organic"]);
export const ALIGNEMENT_DES_ARTISANS_ET_COMMERCANTS = 1973;
/**
 * LES TROIS RÉGIMES DU CODE DES PENSIONS SONT INTERPÉNÉTRÉS : chacun compte et
 * liquide les services des deux autres (L. 5 et L. 11 du code des pensions,
 * articles 8 et 13 du décret n° 2003-1306, articles 4 et 10 du décret
 * n° 2004-1056), et le régime de la dernière affiliation sert une PENSION
 * UNIQUE. La clé sous laquelle ils se réunissent. Voir le Python.
 */
export const REGIMES_INTERPENETRES_TETE = "regimes_interpenetres";

/**
 * LE RÉTABLISSEMENT : l'agent qui part sans droit à pension est « rétabli [...]
 * dans la situation qu'il aurait eue s'il avait été affilié au régime général
 * [...] et à l'Ircantec » (L. 65 du code des pensions). Les régimes que
 * D. 173-15 du code de la sécurité sociale y soumet et que le catalogue porte.
 * Voir `retablir` dans le Python.
 */
export const REGIMES_RETABLIS = new Set([
  "fonction_publique_etat", PENSION_MILITAIRE, "pensions_civiles_1853", "cnracl", "fspoeie",
  "seita",
]);
/**
 * LA COORDINATION DES AUTRES RÉGIMES SPÉCIAUX : l'agent parti de la SNCF, de la RATP, des
 * IEG ou de la CANSSM sans la durée qui ouvre une pension a droit « aux avantages dont [il
 * aurait] bénéficié sous le régime général de sécurité sociale si ce régime [lui] avait été
 * applicable » (code de la sécurité sociale, D. 173-2) ; son régime en paie la part de ses
 * années (D. 173-3), et une complémentaire aux règles du privé ou des contractuels du public.
 * Les IEG le rétablissent, comme la fonction publique, depuis juillet 2008. La version de la
 * date d'effet dit pour chaque régime sous quel statut ses années vont au régime général
 * (`sous`), à leur propre salaire (`de_chaque_annee`, D. 173-2) ou au `dernier` (D. 173-16),
 * et quel salaire annuel moyen liquide la part du régime spécial (`salaire_moyen`,
 * `liquider.pensionDeCoordination`).
 */
export const FICHE_DE_LA_COORDINATION = "coordination_des_regimes_speciaux";

/**
 * LE CHÔMAGE D'APRÈS UN RÉGIME QUI N'EN VALIDE PAS, celui des agents publics : le régime général
 * le compte à qui en a relevé avant (lettre Cnav du 8 janvier 1991 ; circulaire n° 2017-1,
 * fiche 3.2). La version de la date d'effet nomme ces régimes (`sans_chomage`), ceux où
 * cotiser donne la qualité d'assuré, chacun avec le régime qui valide alors l'année
 * (`qualite_d_assure`), et ceux où elle se perd (`qualite_perdue`).
 */
export const FICHE_DU_CHOMAGE = "chomage_apres_un_regime_special";

/** Ce que la coordination des régimes spéciaux prévoit à la date d'effet de cette pension. */
export function coordinationDesRegimesSpeciaux(moteur, carriere) {
  return moteur.fichesDatees.regle(FICHE_DE_LA_COORDINATION,
    dateDEffet(carriere) ?? SANS_DATE_D_EFFET) ?? { salaire_moyen: null, regimes: {} };
}

/**
 * LES RÉGIMES FERMÉS AU DROIT COMMUN : à une pension qui prend effet depuis le
 * 1er janvier de l'année où le régime s'éteint (`extinction`, dans son fichier),
 * les années du régime sont rétablies, chacune à son salaire, au régime
 * général et aux complémentaires du statut qu'il nomme. Le régime spécial
 * du personnel de la CCI de Paris : « Il est mis fin à ce régime spécial » au
 * 1er janvier 2006 (loi n° 2005-882, art. 70, I), l'affilié non pensionné est
 * rétabli au régime général depuis le 1er juillet 1930 (décret n° 2006-1748,
 * art. 4), et ses droits sont pris « le cas échéant, par les régimes de
 * retraite complémentaire » (art. 70, IV) : supposés reconstitués à l'Arrco du
 * non-cadre. Fiche `cci_paris_transfert_2006`.
 */
export const REGIMES_FERMES_AU_DROIT_COMMUN = new Map([
  ["cci_paris", "salarie_prive_non_cadre"],
]);
/** Le régime est-il de ceux que le droit commun a repris, pour une pension de cette année ? */
export function fermeAuDroitCommun(moteur, code, annee) {
  const extinction = REGIMES_FERMES_AU_DROIT_COMMUN.has(code)
    ? moteur.catalogue.obtenir(code).extinction : null;
  return extinction !== null && annee >= extinction;
}
/** Le régime est-il de ceux que le droit commun a repris, à la date de cette pension ? */
export function reprisAuDroitCommun(moteur, code, carriere) {
  return fermeAuDroitCommun(moteur, code, carriere.anneeLiquidation);
}
/**
 * Pour qui a quitté son régime après le 28 janvier 1950 (décret n° 50-133) ;
 * l'agent parti plus tôt garde la pension au prorata que le modèle sert.
 */
export const RETABLISSEMENT_DEPUIS = "1950-01-29";
/**
 * Où vont les années rétablies : là où le contractuel du public est routé, et
 * avant 1945, aux assurances sociales du salarié.
 */
export const STATUTS_DU_RETABLISSEMENT = ["contractuel_public", "salarie_prive_non_cadre"];
/**
 * Les congés que L. 9 excepte pour « les fonctionnaires en activité » : des années
 * soumises au régime, que le rétablissement reporte avec celles d'emploi (D. 173-16).
 */
export const CONGES_EN_ACTIVITE = new Set(["maladie", "maternite", "accident_travail"]);
/** Le motif d'une année sous les drapeaux, dans la saisie. */
const SERVICE_NATIONAL = "service_militaire";
/** Les régimes spéciaux dont le règlement prend le service national, et leurs conditions. */
const FICHE_DU_SERVICE_NATIONAL = "service_national_regimes_speciaux";
/**
 * L'ACTIVITÉ ACCESSOIRE DE L'AGENT D'UN RÉGIME SPÉCIAL : les régimes dont
 * R. 711-1 nomme la branche (rédaction du 17 mai 1991, LEGIARTI000006752040) —
 * 1° l'État, pour ses fonctionnaires, ses magistrats et ses ouvriers, et
 * l'Imprimerie nationale ; 2° et 3° les collectivités et leurs établissements ;
 * 4° les marins ; 5° les mines ; 6° la SNCF ; 7° les chemins de fer secondaires ;
 * 8° les IEG ; 9° la Banque de France ; 10° l'Opéra et la Comédie-Française.
 * Leur agent qui exerce en plus une activité relevant du régime général n'y
 * cotise pas, « n'[a] droit qu'aux prestations prévues par le régime auquel
 * [il est] affilié[] au titre de [son] activité principale » (D. 171-2 et
 * D. 171-4, rédactions du 21 décembre 1985 au 18 juillet 2015). De 1951 à
 * 1985, les branches sont celles de l'article 61 du décret n° 46-1378
 * (LEGIARTI000006761348), le militaire compris (`militaireDeLaDispense`). Voir
 * `REGIMES_DES_ORGANISATIONS_SPECIALES` dans le Python.
 */
export const REGIMES_DES_ORGANISATIONS_SPECIALES = new Set([
  "fonction_publique_etat", "fspoeie", "imprimerie_nationale", "cnracl", "marins",
  "mines", "sncf", "chemins_fer_secondaires", "ieg", "banque_de_france",
  "opera_de_paris", "comedie_francaise",
]);
/**
 * Les années entières de la dispense : du 1er octobre 1950 (décret n° 50-1080
 * du 17 août 1950, articles 3 et 8, JO du 2 septembre 1950, p. 9496 ; repris
 * par le décret n° 80-475, puis D. 171-4) aux rémunérations versées avant le
 * 19 juillet 2015 (décret n° 2015-877, circulaire Cnav 2016/15). Les deux
 * années coupées gardent leur droit : 1950, dont neuf mois précèdent le
 * décret, et 2015 (correction n° 12 des Journaux officiels).
 */
export const ACCESSOIRE_SANS_DROIT_DEPUIS = 1951;
export const ACCESSOIRE_SANS_DROIT_JUSQU = 2014;
/**
 * La fiche dont la version de l'année dit si le MILITAIRE est de la dispense
 * (`parametres.militaire`) : l'article 61 du décret n° 46-1378, que le décret
 * de 1950 vise, nomme au 1° l'État « pour [son] personnel relevant de la loi
 * du 14 avril 1924 », celle des pensions civiles et militaires, jusqu'au 20
 * décembre 1985 ; R. 711-1, qui le remplace le 21 décembre 1985, ne nomme
 * plus le militaire. 1985 se compte entière.
 */
export const FICHE_DE_L_ACTIVITE_ACCESSOIRE = "un_statut_par_annee";

/** Si le militaire est, l'année `annee`, de la dispense de l'activité accessoire. */
export function militaireDeLaDispense(moteur, annee) {
  const version = moteur.fichesDatees.versionAuxDates(FICHE_DE_L_ACTIVITE_ACCESSOIRE,
    { "revenu.annee": premierJanvier(annee) });
  return version !== null && version.parametres?.militaire === true;
}
/** Assurés nés à compter de 1953 (article 51 de la LFSS pour 2016). */
export const LURA_PREMIERE_GENERATION = 1953;
/** Pensions prenant effet au 1er juillet 2017 (décret n° 2017-737, art. 4). */
export const LURA_DATE_EFFET = 2017 * 12 + 6;
/** Dernière année à compter dans les services, null si sans objet. */
export function borneCarriere(carriere) {
  return carriere.age_liquidation === null || carriere.age_liquidation === undefined
    ? null
    : carriere.anneeLiquidation;
}


/**
 * `calculer(moteur, carriere)`, fait une fois par carrière, qui ne change plus, et refait sous un
 * autre moteur : la recherche d'un âge de départ redemande dix fois le même. Ce qui en revient est
 * partagé, et personne ne le modifie.
 */
function uneFoisParCarriere(calculer) {
  const faits = new WeakMap();
  return (moteur, carriere) => {
    let fait = faits.get(carriere);
    if (fait?.moteur !== moteur) {
      fait = { moteur, rendu: calculer(moteur, carriere) };
      faits.set(carriere, fait);
    }
    return fait.rendu;
  };
}

/**
 * Les régimes que ces statuts atteignent, une année au moins.
 *
 * C'est la seconde garde du droit dérogatoire, et elle n'est pas de confort.
 * Plusieurs régimes SPÉCIAUX servent eux aussi une catégorie active — leur
 * fiche le déclare, et c'est exact : la SNCF a ses agents de conduite. Mais
 * la catégorie active de la fonction publique n'a rien à y voir : sans cette
 * garde, un assuré ayant fait vingt ans d'emploi classé après une carrière à
 * la SNCF aurait vu son régime SNCF liquidé à l'âge de la fonction publique.
 */
export function regimesRoutes(moteur, statuts) {
  const codes = new Set();
  for (const statut of statuts) {
    regimesDuStatutRoute(moteur, statut).forEach((code) => codes.add(code));
  }
  return codes;
}

const ROUTES_PAR_AFFILIATIONS = new WeakMap();

/** Ceux d'un seul statut, lus une fois : partagés, personne ne les modifie. */
export function regimesDuStatutRoute({ affiliations }, statut) {
  if (!ROUTES_PAR_AFFILIATIONS.has(affiliations)) {
    ROUTES_PAR_AFFILIATIONS.set(affiliations, new Map());
  }
  const lus = ROUTES_PAR_AFFILIATIONS.get(affiliations);
  if (!lus.has(statut)) {
    lus.set(statut, new Set(affiliations.periodes(statut).flatMap(({ regimes }) => regimes ?? [])));
  }
  return lus.get(statut);
}

/** Les statuts qui atteignent l'un de ces régimes (`regimesRoutes`), parmi `statuts`. */
export function statutsRoutesVers(moteur, regimes, statuts = moteur.affiliations.codesDuDroit) {
  return statuts.filter((statut) => {
    const routes = regimesDuStatutRoute(moteur, statut);
    return regimes.some((code) => routes.has(code));
  });
}

/** Ce statut relève-t-il de l'État, ou des pensions civiles d'avant 1948 ? */
function estDeLEtat(moteur, statut) {
  const routes = regimesDuStatutRoute(moteur, statut);
  return routes.has("fonction_publique_etat") || routes.has("pensions_civiles_1853");
}

/** Relève-t-il de l'État, de la CNRACL ou du fonds des ouvriers de l'État ? */
function estPublic(moteur, statut) {
  const routes = regimesDuStatutRoute(moteur, statut);
  return estDeLEtat(moteur, statut) || REGIMES_INTERPENETRES.some((code) => routes.has(code));
}

/**
 * Les régimes du code des pensions que cette carrière réunit en une pension
 * unique : les trois, sauf l'État quand l'assuré n'y a pas servi, ou n'a servi
 * que sous l'uniforme. La pension militaire que l'armée doit à qui prend ensuite
 * un emploi public n'en est pas (`avecLaPensionMilitaireAPart`).
 *
 * @returns {Set<string>}
 */
export function regimesInterpenetres(moteur, carriere) {
  return new Set(interpenetresDe(moteur, carriere));
}

const interpenetresDe = uneFoisParCarriere((moteur, carriere) => {
  const militaires = moteur.affiliations.categoriesMilitaires;
  const publics = carriere.tranchesDeService((statut) => estPublic(moteur, statut))
    .filter(({ motif }) => !motif);
  const regimes = new Set(REGIMES_INTERPENETRES);
  if (publics.every(({ statut }) => Object.hasOwn(militaires, statut))
      || !publics.some(({ statut }) => estDeLEtat(moteur, statut))) {
    regimes.delete("fonction_publique_etat");
  }
  return regimes;
});

/**
 * LA PENSION MILITAIRE SERVIE À PART. Le militaire que l'armée pensionne et qui prend un emploi
 * public civil garde sa pension, et en acquiert une autre « au titre de [son] nouvel emploi »
 * (L. 77 du code des pensions). La première réunit ses services jusqu'à sa sortie de l'armée,
 * ceux qu'il a faits au civil avant elle compris (L. 5, L. 11) ; la seconde, ceux d'après.
 *
 * La carrière, les années de la première sous leurs statuts à part (`pension-militaire.js`).
 * Telle quelle sans emploi public civil depuis l'armée ; telle quelle aussi quand l'armée ne
 * pensionne pas, ou pas avant l'âge légal (L. 25, 5°) : les services militaires entrent alors
 * dans la pension du dernier emploi (L. 11, 2°).
 */
export function avecLaPensionMilitaireAPart(moteur, carriere) {
  const pension = pensionDuMilitaireDevenuCivil(moteur, carriere);
  return pension?.avantLAgeLegal ? pension.aPart : carriere;
}

/**
 * La pension que l'armée doit au militaire qu'un emploi public civil suit : la carrière, ses
 * années sous leurs statuts à part (`aPart`), et si elle s'ouvre avant l'âge légal
 * (`avantLAgeLegal`). `null` quand l'armée ne pensionne pas, ou qu'aucun tel emploi ne suit.
 */
export function pensionDuMilitaireDevenuCivil(moteur, carriere) {
  const militaires = moteur.affiliations.categoriesMilitaires;
  const militaire = (statut) => Object.hasOwn(militaires, statut);
  const sortie = carriere.finDeService(militaire);
  if (sortie === null || carriere.lignes.some(({ affiliation }) => estAPart(affiliation))) {
    return null;
  }
  const civil = (statut) => !militaire(statut) && estPublic(moteur, statut);
  if (!(carriere.finDeService(civil)?.rang > sortie.rang)) {
    return null;
  }
  const ranger = (statut) => (estAPart(statut) ? statut : statutAPart(statut));
  const entrees = Object.entries(carriere.dates_entree)
    .filter(([statut]) => militaire(statut) || civil(statut))
    .map(([statut, entree]) => [ranger(statut), entree]);
  const aPart = carriere.avecLignes(carriere.lignes.map((ligne) => (
    militaire(ligne.affiliation) || (civil(ligne.affiliation) && finDeLaLigne(ligne) < sortie.rang)
      ? new AnneeCarriere({
        ...ligne, affiliation: ranger(ligne.affiliation),
        mois_des_statuts: ligne.mois_des_statuts.map(([statut, ...mois]) => [
          ranger(statut), ...mois]),
      }) : ligne)), { ...carriere.dates_entree, ...Object.fromEntries(entrees) });
  const aLaSortie = rangerLeServiceNational(moteur, aPart.liquideeAu(sortie));
  const periode = periodeDeLiquidation(moteur.catalogue.obtenir(PENSION_MILITAIRE), sortie);
  return periode !== null
    && droitAPension(moteur, PENSION_MILITAIRE, aLaSortie, aLaSortie.anneeLiquidation)?.pension
    ? { aPart, avantLAgeLegal: ouvrir.droitMilitaire(moteur, periode, aLaSortie) !== null } : null;
}

/** `(statut, annee)`, les régimes d'une tranche de cette carrière, chacun lu une fois. */
const regimesDesTranches = uneFoisParCarriere(({ affiliations }, carriere) => {
  const parStatut = new Map();
  return (statut, annee) => {
    if (!parStatut.has(statut)) {
      parStatut.set(statut, new Map());
    }
    const parAnnee = parStatut.get(statut);
    if (!parAnnee.has(annee)) {
      parAnnee.set(annee, affiliations.regimes(statut, annee,
        affiliations.dateEntree(carriere, statut, annee)));
    }
    return parAnnee.get(annee);
  };
});

/** Le régime dont ces services sont : les pensions civiles d'avant 1948 sont celles de l'État. */
const regimeDesServices = (code) => (
  code === "pensions_civiles_1853" ? "fonction_publique_etat" : code);

/**
 * Les services que la pension de ce régime réunit — ceux des trois régimes
 * interpénétrés ensemble —, tranche par tranche (`Carriere.tranchesDeService`),
 * et ce qu'en lit sa règle : les `regimes` qui les ont reçus ; la `cle` de la
 * règle, le régime que l'agent quitte, ou `militaires` à qui finit sous l'uniforme
 * et à la pension de la seule armée ; `regimesDuStatut(statut, annee)`, ceux d'une tranche.
 */
export function servicesDeLaPension(moteur, code, carriere,
  interpenetres = interpenetresDe(moteur, carriere)) {
  const regime = regimeDesServices(code);
  let regimes;
  let cle;
  if (interpenetres.has(regime)) {
    regimes = new Set(interpenetres);
    cle = regime;
  } else if (regime === "fonction_publique_etat" || regime === PENSION_MILITAIRE) {
    regimes = new Set([regime]);
    cle = "militaires";
  } else {
    regimes = new Set([regime]);
    cle = regime;
  }
  if (regimes.has("fonction_publique_etat")) {
    regimes.add("pensions_civiles_1853");
  }
  const regimesDuStatut = regimesDesTranches(moteur, carriere);
  const services = carriere.tranchesDeService(
    (statut, annee) => regimesDuStatut(statut, annee).some((c) => regimes.has(c)),
    borneCarriere(carriere));
  const dernier = services.at(-1);
  if (Object.hasOwn(moteur.affiliations.categoriesMilitaires, dernier?.statut)) {
    cle = "militaires";
  } else if (cle !== "militaires" && dernier !== undefined) {
    // Les régimes interpénétrés comptent leurs années ensemble, mais la durée
    // exigée est celle du régime que l'agent quitte : chacun la remet aux siens
    // (loi n° 64-1339, art. 6 ; décret n° 65-773, art. 71 ; décret n° 65-836, art. 36).
    cle = regimesDuStatut(dernier.statut, dernier.annee).map(regimeDesServices)
      .find((c) => regimes.has(c)) ?? cle;
  }
  return { regimes, cle, services, regimesDuStatut };
}

/**
 * Les services sans emploi qui comptent dans la durée ouvrant la pension, en années. Au code
 * des pensions, ceux de L. 5 et L. 9 (`services_fonction_publique`) : les congés du
 * fonctionnaire en activité, le congé parental dans sa limite par enfant, et le service
 * national, qu'il ait été déjà en fonctions ou non (L. 5, 2°), jusqu'à sa dernière année de
 * services. L'invalidité n'est pas dans la liste de L. 9 : elle ouvre le droit par
 * elle-même (L. 4, 2°). Dans un régime spécial, les congés de l'agent en fonctions (`enPoste`) :
 * sa durée est celle « de l'affiliation » (SNCF, décret n° 2008-639, article 7), « entre la date
 * d'admission et le dernier jour » (RATP, décret n° 2008-637, article 14) ; et, aux IEG,
 * l'invalidité que le régime sert (`ieg.invaliditeServie`). Une année n'en fait jamais plus
 * d'une, l'emploi compris.
 */
function servicesSansEmploi(moteur, carriere, { regimes, cle, services, duRegime, enPoste }) {
  if (services.length === 0) {
    return 0.0;
  }
  const duCode = [...regimes].some((code) => REGIMES_CODE_DES_PENSIONS.has(code));
  const invalidite = cle === "ieg" ? ieg.invaliditeServie(moteur, carriere) : () => false;
  return periodesSansEmploi(carriere, services, duCode
    ? (ligne) => ligne.type_periode !== "invalidite"
      && ((ligne.type_periode === SERVICE_NATIONAL && ligne.annee <= services.at(-1).annee)
        || duRegime(ligne))
    : (ligne) => (enPoste.has(ligne) && CONGES_EN_ACTIVITE.has(ligne.type_periode))
      || (duRegime(ligne) && invalidite(ligne)))
    .reduce((total, { part }) => total + part, 0.0);
}

/**
 * Les années sans travail où l'agent garde son poste : ses congés, son service national, son
 * invalidité, quand ils touchent son emploi ou l'une de ces années. Parti, puis malade ou invalide
 * sans avoir repris d'emploi, la saisie le laisse à son dernier statut, non le régime.
 */
export function anneesEnPoste(carriere, services, duRegime) {
  const servies = new Set(services.map(({ annee }) => annee));
  const lignes = carriere.lignes.filter((ligne) => !ligne.cotise
    && ligne.services_fonction_publique && duRegime(ligne)).sort((a, b) => a.annee - b.annee);
  const enPoste = new Set();
  for (const [sens, suite] of [[-1, lignes], [1, [...lignes].reverse()]]) {
    for (const ligne of suite) {
      if (servies.has(ligne.annee) || servies.has(ligne.annee + sens)) {
        servies.add(ligne.annee);
        enPoste.add(ligne);
      }
    }
  }
  return enPoste;
}

/**
 * Jusqu'à quand élever un enfant garde le fonctionnaire dans les cadres : la version de l'année dit
 * combien d'années chaque enfant peut l'éloigner de l'emploi (`annees_par_enfant`).
 */
const FICHE_DE_LA_DISPONIBILITE = "disponibilite_pour_elever_un_enfant";

/**
 * Le fonctionnaire est-il dans les cadres cette année sans travail ? `duRegime(ligne)` dit celles
 * de son statut. Élever un enfant l'y garde en congé parental puis en disponibilité, tant d'années par
 * enfant ; non réintégré ensuite, il est radié. L'invalide, son régime l'a radié avant (L. 4, 2° ;
 * `radiationPourInvalidite`).
 */
function dansLesCadres(moteur, carriere, duRegime) {
  const elever = carriere.lignes
    .filter((ligne) => ligne.services_plafond_trimestres_par_enfant > 0 && duRegime(ligne));
  const trop = new Set(elever.filter(({ annee }, rang) => rang >= carriere.nombre_enfants
    * moteur.fichesDatees.versionAuxDates(FICHE_DE_LA_DISPONIBILITE,
      { "periode.debut": premierJanvier(annee) }).parametres.annees_par_enfant));
  return (ligne) => duRegime(ligne) && ligne.type_periode !== "invalidite" && !trop.has(ligne);
}

/**
 * Les périodes sans emploi que `compte(ligne)` range parmi ces services : leur `annee`, la
 * `part` que l'emploi et elles-mêmes lui laissent, leur `motif`, leur `statut`, et leur `debut` et leurs
 * `mois`, placés après ceux que l'année travaille. Le congé parental s'arrête à sa limite par enfant, ou aux
 * `anneesDeConge` que le règlement de l'agent lui compte, sauf `entier`, quand `compte` l'a déjà borné.
 */
export function periodesSansEmploi(carriere, services, compte,
  { entier = false, anneesDeConge = null } = {}) {
  const borne = borneCarriere(carriere);
  const parAnnee = new Map();
  const fins = new Map();
  for (const { annee, debut, mois } of services) {
    parAnnee.set(annee, (parAnnee.get(annee) ?? 0.0) + mois / MOIS_PAR_AN);
    fins.set(annee, Math.max(fins.get(annee) ?? 1, debut + mois));
  }
  const budget = new Map();
  const comptees = [];
  for (const ligne of carriere.lignes) {
    const { annee } = ligne;
    if (ligne.cotise || !ligne.services_fonction_publique || (borne !== null && annee > borne)
        || !compte(ligne)) {
      continue;
    }
    const deja = parAnnee.get(annee) ?? 0.0;
    let part = Math.min(ligne.partDeServices, Math.max(0.0, 1.0 - deja));
    const plafond = entier ? 0 : ligne.services_plafond_trimestres_par_enfant;
    if (plafond > 0) {
      const restant = budget.get(plafond)
        ?? anneesDeConge ?? plafond * carriere.nombre_enfants / 4;
      part = Math.min(part, restant);
      budget.set(plafond, restant - part);
    }
    parAnnee.set(annee, deja + part);
    const debut = fins.get(annee) ?? 1;
    const mois = Math.min(Math.round(part * MOIS_PAR_AN), MOIS_PAR_AN + 1 - debut);
    fins.set(annee, debut + mois);
    comptees.push({
      annee, part, motif: ligne.type_periode, statut: ligne.affiliation, debut, mois });
  }
  return comptees;
}

/**
 * L'invalidité a-t-elle frappé l'agent de ces `services` à son dernier emploi, parmi ces années
 * `enPoste` ? La SNCF et la RATP le mettent en réforme. Les mois que la saisie, par années, laisse à
 * celle du `depart` ne sont pas une reprise.
 */
export function misEnReforme(services, enPoste, depart) {
  const invalide = [...enPoste].filter(({ type_periode: motif }) => motif === "invalidite")
    .map(({ annee }) => annee);
  return invalide.length > 0 && !services.some(({ annee }) => (
    annee > Math.max(...invalide) && annee < depart.annee));
}

/**
 * Les services que la pension militaire servie à part rémunère (`avecLaPensionMilitaireAPart`) :
 * la pension civile que ces `regimes` doivent ensuite ne les liquide pas (L. 11, 1°), mais ils
 * comptent dans la constitution de son droit (L. 5).
 */
function servicesDeLaPensionMilitaire(carriere, regimes) {
  return REGIMES_INTERPENETRES.some((code) => regimes.has(code))
    ? carriere.tranchesDeService(estAPart, borneCarriere(carriere)).filter(({ motif }) => !motif)
    : [];
}

/**
 * Ce régime peut-il pensionner cet agent ? `null` s'il n'y a pas servi. La
 * durée exigée se compte sur les années que le régime a effectivement
 * reçues — celles des trois régimes interpénétrés ensemble, avec les services
 * d'une pension militaire (`servicesDeLaPensionMilitaire`) —, et se lit à la
 * radiation, sauf aux IEG, où elle se lit aussi à la date d'effet de la
 * pension ; une carrière d'État seulement militaire se lit à la règle des
 * militaires (L. 6), et à son premier engagement : les deux ans de R. 4-1
 * ne valent que pour le militaire engagé depuis le 1er janvier 2014
 * (article 42, II, de la loi n° 2014-40). Voir `droit_a_pension` dans le
 * Python.
 */
export function droitAPension(moteur, code, carriere, anneeLiquidation, interpenetres = undefined) {
  const droit = droitALaRadiation(moteur, code, carriere, anneeLiquidation, interpenetres);
  if (droit === null || droit.pension || droit.cle !== "militaires" || !droit.regimes.has("cnracl")) {
    return droit;
  }
  // Fini sous l'uniforme sans la durée du militaire, il garde la pension que sa radiation
  // d'avant lui a ouverte, et non sa mort : seul ce dernier emploi est rétabli (L. 65,
  // dernier alinéa).
  const armee = new Set(armeeDepuisLeCivil(moteur, carriere, droit.regimes));
  const civil = droitALaRadiation(moteur, code,
    carriere.avecLignes(carriere.lignes.filter((ligne) => !armee.has(ligne))),
    anneeLiquidation, droit.regimes, false);
  return civil?.pension ? civil : droit;
}

/**
 * Le dernier emploi public que la pension de ce régime compte : son `statut`, et le mois où
 * l'agent est radié des cadres, au bout des congés qui le finissent, au plus tard à son départ,
 * ou au bout du mois de sa mort. `null` à qui n'y a pas servi.
 */
export function dernierEmploiPublic(moteur, code, carriere) {
  if (carriere.age_liquidation === null || carriere.age_liquidation === undefined) {
    const dernier = servicesDeLaPension(moteur, code, carriere).services.at(-1);
    return dernier === undefined ? null
      : { statut: dernier.statut, radiation: finDeLaTranche(dernier) };
  }
  const lue = mortEnService(moteur, code, carriere) ? carriere.auMoisDuDeces : carriere;
  const droit = droitAPension(moteur, code, lue, lue.anneeLiquidation);
  return droit === null ? null
    : { statut: droit.services.at(-1).statut, radiation: moisDe(droit.radiation) };
}

/** La mort prend-elle l'agent dans un emploi public de ce régime, ou en congé de cet emploi ? */
export function mortEnService(moteur, code, carriere) {
  if (!carriere.au_deces) {
    return false;
  }
  const lue = carriere.auMoisDuDeces;
  const reunis = servicesDeLaPension(moteur, code, lue);
  return reunis.services.length > 0
    && derniereRadiation(moteur, lue, lue.anneeLiquidation, reunis).enFonctions;
}

/** Les années servies sous l'uniforme depuis le dernier emploi civil de ces `regimes`. */
function armeeDepuisLeCivil(moteur, carriere, regimes) {
  const militaires = moteur.affiliations.categoriesMilitaires;
  const civils = statutsRoutesVers(moteur, [...regimes])
    .filter((statut) => !Object.hasOwn(militaires, statut));
  const fin = carriere.finDeService((statut) => civils.includes(statut));
  return fin === null ? [] : carriere.lignes.filter((ligne) => (
    Object.hasOwn(militaires, ligne.affiliation) && finDeLaLigne(ligne) >= fin.rang));
}

/**
 * Quand l'agent de ces services (`servicesDeLaPension`) est radié des cadres, au plus tard au
 * `depart` : la `radiation`, et s'il est jusque-là `enFonctions` ; les années sans travail où il
 * garde son poste (`enPoste`) ; `duRegime(ligne)`, celles de ces régimes, et s'ils sont `special`.
 */
function derniereRadiation(moteur, carriere, anneeLiquidation,
  { regimes, cle, services, regimesDuStatut }) {
  const depart = new DateMois(anneeLiquidation,
    carriere.age_liquidation !== null && carriere.age_liquidation !== undefined
      ? carriere.dateLiquidation.mois : 1);
  const duRegime = (ligne) => regimesDuStatut(ligne.affiliation, ligne.annee)
    .some((c) => regimes.has(c));
  const special = regimes.has(cle) && !REGIMES_CODE_DES_PENSIONS.has(cle);
  // L'agent en congé reste en fonctions, et le fonctionnaire dans les cadres : la radiation est
  // au bout du congé qui les finit (code général de la fonction publique, L. 550-1).
  const enPoste = anneesEnPoste(carriere, services,
    special ? duRegime : dansLesCadres(moteur, carriere, duRegime));
  const fin = [services.at(-1),
    ...periodesSansEmploi(carriere, services, (l) => enPoste.has(l), { entier: !special })]
    .filter(({ mois }) => mois > 0).map(finDeLaTranche)
    .reduce((a, b) => (b.rang > a.rang ? b : a));
  const enFonctions = fin.rang >= depart.rang;
  return { depart, duRegime, special, enPoste, enFonctions,
    radiation: enFonctions ? depart : fin };
}

/**
 * Le droit à pension de `droitAPension`, à la dernière radiation des cadres, ou, `enService`, à
 * la mort de l'agent.
 */
function droitALaRadiation(moteur, code, carriere, anneeLiquidation, interpenetres,
  enService = mortEnService(moteur, code, carriere)) {
  const reunis = servicesDeLaPension(moteur, code, carriere, interpenetres);
  const { regimes, cle, services, regimesDuStatut } = reunis;
  const borne = borneCarriere(carriere);
  const parAnnee = new Map();
  for (const ligne of carriere.lignes) {
    if (!ligne.cotise || (borne !== null && ligne.annee > borne)
        || !regimesDuStatut(ligne.affiliation, ligne.annee).some((c) => regimes.has(c))) {
      continue;
    }
    const retenue = parAnnee.get(ligne.annee);
    if (retenue === undefined || ligne.mois_des_statuts.length > 0
        || ligne.fraction_annee > retenue.fraction_annee) {
      parAnnee.set(ligne.annee, ligne);
    }
  }
  if (parAnnee.size === 0 || services.length === 0) {
    return null;
  }
  const lignes = [...parAnnee.keys()].sort((a, b) => a - b).map((a) => parAnnee.get(a));
  const { depart, duRegime, special, enPoste, enFonctions, radiation } = derniereRadiation(
    moteur, carriere, anneeLiquidation, reunis);
  const engagement = services.find(({ statut, motif }) => (
    !motif && Object.hasOwn(moteur.affiliations.categoriesMilitaires, statut)));
  const lueLe = cle === "militaires" && engagement !== undefined
    ? new DateMois(engagement.annee, engagement.debut) : radiation;
  // L'âge à la radiation, et le service à une date dans le régime qu'il quitte, pour la
  // pension sans durée de qui atteint soixante ans en fonctions (à l'État, loi n° 48-1450,
  // art. 6, III, 3°, et loi n° 64-1339, art. 6 ; à la CNRACL, décrets n° 49-1416, art. 8,
  // et n° 65-773, art. 71 ; au FSPOEIE, décret n° 65-836, art. 36) ; la date d'effet,
  // pour celle des IEG. L'agent radié le jour même où le nouveau texte prend effet y était
  // encore en fonctions.
  const agent = {
    effet: premierDuMois(depart),
    age: (radiation.rang - carriere.dateNaissance.rang) / MOIS_PAR_AN,
    servaitLe: (date) => radiation.rang === moisDe(date).rang
      || services.some(({ statut, annee, debut, mois }) => {
        const servis = moisDe(date).rang - new DateMois(annee, debut).rang;
        return servis >= 0 && servis < mois && regimesDuStatut(statut, annee)
          .some((c) => regimeDesServices(c) === cle);
      }),
  };
  const regle = moteur.servicesOuvrantPension.annees(cle, premierDuMois(lueLe), enFonctions,
    agent);
  let [exigees, fiabilite] = regle ?? [0, Fiabilite.ESTIMEE];
  const invalide = carriere.radiationPourInvalidite !== null
    && (cle !== "militaires" || regimes.has("cnracl"));
  if ((invalide || enService)
      && [...regimes].some((code) => moteur.invalidites.regimes("fonction_publique").has(code))) {
    // Le droit est acquis « sans condition de durée de services aux fonctionnaires radiés des
    // cadres pour invalidité » (L. 4, 2°), et au conjoint de qui meurt en service (L. 39, b),
    // sous l'uniforme aussi (L. 47 et L. 49 ; loi n° 48-1450, article 39, II).
    exigees = 0.0;
  }
  if (coordinationDesRegimesSpeciaux(moteur, carriere).regimes[cle]?.reforme
      && misEnReforme(services, enPoste, depart)) {
    // « Quelle que soit la durée de services accomplis par l'agent au moment de la cessation des
    // fonctions » (SNCF, décret n° 2008-639, article 2 ; RATP, décret n° 2008-637, article 13).
    exigees = 0.0;
  }
  if (cle === "ieg") {
    exigees = Math.max(0, exigees - ieg.anneesDesEnfantsNesAvant(moteur, carriere, radiation.rang));
  }
  // Dans un régime spécial, l'année d'un relevé compte pour ses trimestres, et celle du service
  // national que le règlement met parmi les services n'ouvre le droit que s'il le dit.
  let duDroit = services;
  if (special) {
    const ouvre = ouvreLeDroit(reglementDuService(moteur, cle, carriere),
      premierDuMois(radiation));
    duDroit = services.filter(({ motif }) => ouvre || motif !== SERVICE_NATIONAL)
      .map((tranche) => carriere.auxTrimestresDuReleve(tranche));
  }
  const servies = dureeServie(duDroit)
    + servicesSansEmploi(moteur, carriere, { regimes, cle, services: duDroit, duRegime, enPoste })
    + dureeServie(servicesDeLaPensionMilitaire(carriere, regimes));
  return {
    regimes,
    cle,
    services,
    regimesDuStatut,
    cleRegimes: [...regimes].sort().join(","),
    lignes,
    servies,
    exigees,
    fiabilite,
    radiation: premierDuMois(radiation),
    pension: servies + 1e-9 >= exigees,
    // Les règles des enfants les opposent à l'année près (`bonificationOuverte`).
    recrutement: lignes[0].annee,
    derniere: lignes[lignes.length - 1].annee,
  };
}

/** Ce régime est-il un régime spécial de base ? Le chemin de l'année de service national. */
function estSpecial(moteur, code) {
  const regime = moteur.catalogue.contient(code) ? moteur.catalogue.obtenir(code) : null;
  return regime !== null && regime.famille === "special"
    && ["base", "integre"].includes(regime.etage);
}

/**
 * Ce que le règlement de ce régime spécial dit du service national à la date d'effet de sa
 * pension (fiche `service_national_regimes_speciaux`), `null` quand il ne le prend pas : ce
 * qu'il demande à qui n'y était pas affilié (`reglementAdmetLeService`) ; si l'année ouvre le
 * droit (`ouvre_le_droit`), ou n'est qu'un service valable pour la retraite
 * (`service_valable`) ; s'il la prend avant la fonction publique qui le suit
 * (`premier_d_apres`).
 */
function reglementDuService(moteur, code, carriere) {
  return moteur.fichesDatees.version(FICHE_DU_SERVICE_NATIONAL,
    dateDEffet(carriere) ?? SANS_DATE_D_EFFET)?.parametres.regimes[code] ?? null;
}

/**
 * L'année entre-t-elle dans la durée qui ouvre la pension de l'agent parti à cette date ? À
 * l'Opéra, seulement dans les quinze ans d'avant le 1er juillet 2008 (`radie_avant`).
 */
function ouvreLeDroit(reglement, radiation) {
  return Boolean(reglement?.ouvre_le_droit)
    && (reglement.radie_avant === undefined || radiation < reglement.radie_avant);
}

/** Une année de service national que rien n'a encore rangée. */
function serviceARanger(ligne) {
  return ligne.type_periode === SERVICE_NATIONAL && !ligne.service_compte_sous;
}

/** L'année de service national, comptée sous ce statut, et parmi ses services si `service`. */
function sousLeStatut(ligne, statut, service) {
  return new AnneeCarriere({ ...ligne, service_compte_sous: statut, service_au_regime: service });
}

/**
 * Le droit à pension dans un régime spécial, les années de service national comptées dans
 * sa durée quand son règlement le dit : elle « s'ajoutera à ces derniers pour
 * l'établissement du droit aux prestations » (IEG, annexe 3, article 1er, paragraphe 3).
 * `null` sans service, et dans le régime que le droit commun a repris.
 */
function droitAvecLeService(moteur, code, carriere) {
  if (reprisAuDroitCommun(moteur, code, carriere)) {
    return null;
  }
  const droit = droitAPension(moteur, code, carriere, carriere.anneeLiquidation);
  if (droit === null || droit.pension
      || !ouvreLeDroit(reglementDuService(moteur, code, carriere), droit.radiation)) {
    return droit;
  }
  const { statut, annee } = droit.services.at(-1);
  const avec = carriere.avecLignes(carriere.lignes.map((ligne) => (
    serviceARanger(ligne) && ligne.annee <= annee
      && droit.regimesDuStatut(statut, ligne.annee).includes(code)
      ? sousLeStatut(ligne, statut, true) : ligne)));
  const { pension } = droitAPension(moteur, code, avec, carriere.anneeLiquidation);
  return { ...droit, pension };
}

/**
 * Le règlement prend-il l'année ? Toujours, de l'assuré affilié à la veille de l'appel, ou,
 * s'il ne demande qu'une affiliation préalable (`affiliation_prealable`), un jour avant ; de
 * tout autre, à ses conditions : des années de travail (`travail_annees`), ou dans la
 * profession, congés compris (`profession_annees`), des trimestres validés par le régime
 * (`trimestres_valides`), et que l'assuré y soit entré par sa première activité d'après
 * (`premiere_activite`). Le métier se lit au mois où l'année finit, ou commence.
 */
function reglementAdmetLeService(carriere, { regimes, services, regimesDuStatut }, annee,
  conditions) {
  const duRegime = (ligne) => regimesDuStatut(ligne.affiliation, ligne.annee)
    .some((code) => regimes.has(code));
  // `rang` : le premier métier de l'année, 0, ou le dernier, -1, quand ils se succèdent.
  const emploiDuRegime = (cetteAnnee, rang) => {
    const emplois = carriere.lignes.filter((l) => l.annee === cetteAnnee && l.cotise);
    const auBord = emplois.filter((l) => l.mois_des_statuts.length > 0)
      .sort((a, b) => a.mois_des_statuts[0][1] - b.mois_des_statuts[0][1]).at(rang);
    return emplois.some((l) => (l === auBord || l.mois_des_statuts.length === 0) && duRegime(l));
  };
  const enConge = (ligne) => CONGES_EN_ACTIVITE.has(ligne.type_periode) && duRegime(ligne);
  let veille = annee - 1;
  while (carriere.lignes.some((l) => l.annee === veille && l.type_periode === SERVICE_NATIONAL)) {
    veille -= 1;
  }
  if (conditions.affiliation_prealable ? services[0].annee < annee
    : carriere.lignes.some((l) => l.annee === veille && enConge(l))
      || emploiDuRegime(veille, -1)) {
    return true;
  }
  const travail = dureeServie(services.filter(({ motif }) => !motif));
  const conges = carriere.lignes.filter(enConge)
    .reduce((somme, ligne) => somme + ligne.partDeServices, 0);
  const valides = 4 * dureeServie(services.filter(({ motif }) => motif !== SERVICE_NATIONAL));
  if (travail + 1e-9 < (conditions.travail_annees ?? 0)
      || travail + conges + 1e-9 < (conditions.profession_annees ?? 0)
      || valides + 1e-9 < (conditions.trimestres_valides ?? 0)) {
    return false;
  }
  if (!conditions.premiere_activite) {
    return true;
  }
  const suivantes = carriere.lignes.filter((l) => l.cotise && l.annee > annee);
  return emploiDuRegime(Math.min(...suivantes.map((l) => l.annee)), 0);
}

/** Le mois où commencent ces services, en rang. */
const moisDeDebut = ({ annee, debut }) => new DateMois(annee, debut).rang;

/**
 * La pension du régime spécial qui compte une année de service national : le premier
 * d'après le service (IEG, annexe 3, article 3), parmi ceux dont le règlement la prend à
 * la date d'effet de sa pension. `null` sans régime.
 */
function pensionSpecialeDuServiceNational(moteur, carriere, annee, aSaDate) {
  const statuts = new Set(carriere.lignes.filter((l) => l.cotise).map((l) => l.affiliation));
  let retenue = null;
  for (const code of [...regimesRoutes(moteur, statuts)].sort()) {
    const vue = aSaDate(code, carriere);
    const conditions = reglementDuService(moteur, code, vue);
    const droit = conditions === null ? null : droitAvecLeService(moteur, code, vue);
    const suivante = droit?.pension ? droit.services.find((s) => s.annee >= annee
      && s.motif !== SERVICE_NATIONAL) : undefined;
    if (suivante !== undefined && (retenue === null || moisDeDebut(suivante) < retenue.depuis)
        && reglementAdmetLeService(vue, droit, annee, conditions)) {
      retenue = { code, droit, statut: suivante.statut, depuis: moisDeDebut(suivante) };
    }
  }
  return retenue;
}

/**
 * LA PENSION QUI COMPTE UNE ANNÉE DE SERVICE NATIONAL : d'abord celles du code des
 * pensions, de la CNRACL et des ouvriers de l'État (L. 5, 2° et L. 11 ; décrets
 * n° 2003-1306, articles 8 et 13, et n° 2004-1056, article 4) : « en cas d'affiliation
 * ultérieure à un régime spécial, dès lors qu'une pension peut être liquidée au titre
 * dudit régime, c'est à ce dernier qu'il incombe » de la compter, avant tout autre
 * (lettre ministérielle du 3 mai 2002) — sauf le fonds des ouvriers de l'État, que la
 * lettre ne met pas devant un autre régime spécial, et sauf devant les IEG, dont le
 * règlement la donne au premier d'après, la fonction publique comprise
 * (`premier_d_apres`) : de ceux-là et des autres, celui où l'assuré servait déjà, hors les
 * IEG, puis le premier d'après (`pensionSpecialeDuServiceNational`).
 * L'agent appelé en fonctions garde l'année à sa pension ; de deux autres, la militaire et
 * la collectivité, celle des premiers services qui suivent. Un régime qui ne le pensionnera
 * pas ne la retient pas. `aSaDate(code, carriere)` rend la carrière vue au départ de ce
 * régime, quand ils sont plusieurs. Fiche `services_et_duree_fonction_publique`.
 *
 * @returns {{code: string, droit: object, statut: string}|null} le régime, son droit, et le
 * statut des services qui la reprennent
 */
export function pensionDuServiceNational(moteur, carriere, { annee, affiliation },
  aSaDate = (code, vue) => vue) {
  const siens = moteur.affiliations.regimes(affiliation, annee,
    moteur.affiliations.dateEntree(carriere, affiliation, annee));
  const auPremierDApres = (code) => Boolean(
    reglementDuService(moteur, code, aSaDate(code, carriere))?.premier_d_apres);
  const propre = siens.filter((code) => estSpecial(moteur, code))
    .map((code) => ({
      code, droit: droitAvecLeService(moteur, code, aSaDate(code, carriere)), statut: affiliation,
    })).find(({ droit }) => droit?.pension) ?? null;
  const gardee = propre !== null && !auPremierDApres(propre.code) ? propre : null;
  let retenue = null;
  for (const code of [...REGIMES_CODE_DES_PENSIONS].sort()) {
    const vue = aSaDate(code, carriere);
    const droit = droitAPension(moteur, code, vue, vue.anneeLiquidation);
    if (droit?.pension && siens.some((sien) => droit.regimes.has(sien))) {
      return { code, droit, statut: affiliation };
    }
    if (droit?.cle === "fspoeie" && gardee !== null) {
      continue;
    }
    const suivante = droit?.pension ? droit.services.find((s) => s.annee >= annee) : undefined;
    if (suivante !== undefined && (retenue === null || moisDeDebut(suivante) < retenue.depuis)) {
      retenue = { code, droit, statut: suivante.statut, depuis: moisDeDebut(suivante) };
    }
  }
  const speciale = gardee
    ?? pensionSpecialeDuServiceNational(moteur, carriere, annee, aSaDate) ?? propre;
  if (speciale === null || retenue === null) {
    return speciale ?? retenue;
  }
  return (retenue.droit.cle === "fspoeie" || auPremierDApres(speciale.code))
    && speciale.depuis < retenue.depuis ? speciale : retenue;
}

/**
 * Cette pension est-elle la même sans les années de service national, `aPrendre`, qu'elle
 * n'a pas encore ? Elles « n'[ont] pas d'incidence sur le montant », et leur premier régime
 * les garde (Cnav, lettre du 16 mars 2004 ; circulaire 2017-1, fiche 3.16). Ses services et
 * ses bonifications se comptent comme la liquidation les compte, sous le pourcentage
 * maximum et celui que les bonifications seules atteignent (L. 12 et L. 13), et sous le
 * plafond d'avant un âge ; aux mines, au trimestre, sous le leur. Au code de 1948, dont les
 * services se réduisent, la question ne se pose pas : l'année compte.
 */
function memePensionSansLeService(moteur, carriere, { regimes, services, regimesDuStatut },
  aPrendre) {
  const coordination = routerLesLignes(moteur, retablirRangee(moteur, carriere));
  const durees = compter.compter(moteur, coordination);
  const membres = [...durees.trimestresParRegime.keys()].filter((code) => regimes.has(code));
  if (durees.decompteDe(membres)?.parametres.services_reduits) {
    return false;
  }
  const { statut, annee } = services.at(-1);
  const regime = moteur.catalogue.obtenir(
    regimesDuStatut(statut, annee).find((code) => regimes.has(code)));
  const periode = periodeDeLiquidation(regime, carriere.dateLiquidation);
  if (periode === null) {
    return false;
  }
  if (periode.type_calcul !== "annuites") {
    const siennes = compter.lignesDesMines(moteur, coordination);
    const servis = (lignes) => compter.trimestresSousLeMaximum(periode, carriere, lignes).retenus;
    return servis([...siennes, ...aPrendre]) <= servis(siennes) + 1e-9;
  }
  const requise = ouvrir.dureeRequise(moteur, periode, carriere)[0];
  const bonifications = periode.taux_maximum_bonifie && periode.taux_plein
    ? membres.reduce((somme, m) => somme + (durees.bonificationsParRegime.get(m) ?? 0), 0)
      + durees.bonificationsDesEmplois(membres) : 0;
  const maximum = bonifications > 0
    ? Math.min(requise + bonifications, requise * periode.taux_maximum_bonifie / periode.taux_plein)
    : requise;
  const liquidables = (durees.auJour(membres) ? durees.servicesLiquidables(membres)
    : durees.cumulPlafonne("services", membres)) + durees.servicesDesEmplois(membres);
  const servis = (trimestres) => plafonneeAvantUnAge(
    periode, carriere.age_liquidation, Math.min(trimestres, maximum));
  const enPlus = aPrendre.reduce((somme, ligne) => somme + carriere.trimestresRetenus(ligne), 0);
  return servis(liquidables + enPlus) <= servis(liquidables) + 1e-9;
}

/**
 * Les années de l'agent que `code` ne pensionne pas vont-elles au régime général ? Par la
 * coordination de son régime, quand la fiche en porte une (`coordonne`), ou par le
 * rétablissement de la fonction publique.
 */
function vaAuRegimeGeneral(code, droit, coordonne) {
  return !droit.pension && (coordonne !== null
    || (REGIMES_RETABLIS.has(code) && droit.radiation >= RETABLISSEMENT_DEPUIS));
}

/**
 * La coordination de l'agent parti ce jour-là : la complémentaire où les IEG le rétablissent
 * dépend de son départ (décret n° 2018-214, articles 2 et 3).
 */
function auDepart(coordonne, radiation) {
  const change = coordonne?.au_depart_depuis;
  return change !== undefined && radiation >= change.date
    ? { ...coordonne, sous: change.sous } : coordonne;
}

/**
 * Le statut sous lequel se compte l'année de service national qu'aucune pension ne prend,
 * quand le régime où la saisie l'a mise ne pensionnera pas l'assuré : celui où le
 * rétablissement, la coordination ou le droit commun portent ses autres années. Sous un
 * statut public ou spécial qu'il n'a jamais exercé, l'appelé n'est rétabli de rien : le
 * premier régime d'après son service la compte, ou celui qui en reprend les années. `null`
 * quand elle reste où elle est.
 */
function statutSansPension(moteur, saisie, ligne, regimesDuStatut, aSaDate) {
  const vue = (code) => aSaDate(code, saisie);
  const droitDe = (code) => droitAPension(moteur, code, vue(code), vue(code).anneeLiquidation);
  const speciaux = (statut) => regimesDuStatut(statut)
    .filter((code) => REGIMES_RETABLIS.has(code) || estSpecial(moteur, code));
  const ailleurs = STATUTS_DU_RETABLISSEMENT.find((s) => regimesDuStatut(s).length > 0) ?? null;
  for (const code of regimesDuStatut(ligne.affiliation)) {
    if (reprisAuDroitCommun(moteur, code, vue(code))) {
      return REGIMES_FERMES_AU_DROIT_COMMUN.get(code);
    }
    const coordonne = coordinationDesRegimesSpeciaux(moteur, vue(code)).regimes[code] ?? null;
    if (coordonne === null && !REGIMES_RETABLIS.has(code) && !estSpecial(moteur, code)) {
      continue;
    }
    const droit = droitDe(code);
    if (droit === null) {
      const suivants = saisie.lignes.filter((l) => l.cotise && l.annee >= ligne.annee)
        .sort((a, b) => a.annee - b.annee).map((l) => l.affiliation)
        .filter((s) => regimesDuStatut(s).length > 0);
      const suivant = suivants.find((s) => !speciaux(s).some((c) => droitDe(c)?.pension));
      return suivant === undefined || speciaux(suivant).length > 0 ? ailleurs : suivant;
    }
    if (vaAuRegimeGeneral(code, droit, coordonne)) {
      const sous = auDepart(coordonne, droit.radiation)?.sous;
      return sous !== undefined && regimesDuStatut(sous).length > 0 ? sous : ailleurs;
    }
  }
  return null;
}

/**
 * Les années sans travail que la pension des mines compte (`compter.compteAuxMines`), mises
 * parmi les services du mineur : elles y entrent « tant pour l'ouverture du droit que pour le
 * calcul de la pension » (décret n° 46-2769, article 132, et 166 avant 1993), au trimestre,
 * sans la borne que le régime général met au chômage non indemnisé.
 */
function auxServicesDesMines(moteur, carriere) {
  const dateEffet = dateDEffet(carriere) ?? SANS_DATE_D_EFFET;
  const assimilee = (ligne) => ligne.type_periode !== SERVICE_NATIONAL
    && !ligne.service_au_regime && compter.compteAuxMines(moteur, ligne, dateEffet)
    && moteur.affiliations.regimes(ligne.affiliation, ligne.annee,
      moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee)).includes("mines");
  return !carriere.lignes.some(assimilee) ? carriere
    : carriere.avecLignes(carriere.lignes.map((ligne) => (assimilee(ligne)
      ? new AnneeCarriere({ ...ligne, service_au_regime: true, trimestres_valides: Math.max(
        ligne.trimestres_valides, trimestresCivils(Math.round(ligne.partDeServices * MOIS_PAR_AN))),
      }) : ligne)));
}

/**
 * La carrière, chaque année de service national rangée au régime qui la compte
 * (`service_compte_sous`) : sous le statut des services dont la pension la reprend
 * (`pensionDuServiceNational`), à moins qu'elle n'y change rien
 * (`memePensionSansLeService`) ; sinon où la saisie l'a mise, ou, si ce régime ne pensionne
 * pas l'assuré, où vont ses autres années (`statutSansPension`). Celle que compte une
 * pension au titre de l'armée s'ajoute aux « services militaires effectifs » de l'engagé
 * (L. 12, i ; L. 24, II), et celle que le règlement d'un régime spécial met parmi ses
 * services, à ceux-ci (`service_au_regime`). Les années se rangent l'une après l'autre :
 * celle qui suit le maximum reste à son régime.
 *
 * `effets`, la date de départ de chaque régime, quand ils sont plusieurs
 * (`departs.liquiderLesDeparts`) : la pension d'un régime se lit à la sienne, et l'année se
 * range une fois pour toutes.
 */
export function rangerLeServiceNational(moteur, declaree, effets = new Map()) {
  if (declaree.age_liquidation === null || declaree.age_liquidation === undefined) {
    return declaree;
  }
  const militaires = moteur.affiliations.categoriesMilitaires;
  const aSaDate = (code, vue) => (effets.has(code) ? vue.liquideeAu(effets.get(code)) : vue);
  const saisie = auxServicesDesMines(moteur, avecLaPensionMilitaireAPart(moteur, declaree));
  let carriere = saisie;
  saisie.lignes.forEach((ligne, rang) => {
    if (!serviceARanger(ligne) || ligne.annee > saisie.anneeLiquidation) {
      return;
    }
    const regimesDuStatut = (statut) => moteur.affiliations.regimes(statut, ligne.annee,
      moteur.affiliations.dateEntree(saisie, statut, ligne.annee));
    const ranger = (statut, service = false) => {
      carriere = carriere.avecLignes(carriere.lignes.map((autre, i) => (
        i === rang ? sousLeStatut(autre, statut, service) : autre)));
    };
    const pension = pensionDuServiceNational(moteur, saisie, ligne, aSaDate);
    if (pension !== null) {
      const { code, droit } = pension;
      // L'engagé compte son appel parmi ses services militaires, quand bien même un
      // emploi civil l'en sépare.
      const uniforme = droit.services.find((s) => Object.hasOwn(militaires, s.statut));
      const reglement = reglementDuService(moteur, code, aSaDate(code, saisie));
      const service = uniforme !== undefined || ouvreLeDroit(reglement, droit.radiation)
        || Boolean(reglement?.service_valable);
      const statut = uniforme?.statut ?? pension.statut;
      if (regimesDuStatut(ligne.affiliation).some((c) => droit.regimes.has(c))) {
        if (service || effets.size > 0) {
          ranger(statut, service);
        }
        return;
      }
      const pleine = saisie.lignes.filter((autre) => autre.cotise && autre.annee === ligne.annee
        && regimesDuStatut(autre.affiliation).some((c) => droit.regimes.has(c)))
        .reduce((part, autre) => part + autre.partDeServices, 0.0) >= 1.0 - 1e-9;
      const aPrendre = carriere.lignes.filter((autre) => serviceARanger(autre)
        && autre.annee <= droit.services.at(-1).annee);
      if (!pleine && regimesDuStatut(statut).some((c) => droit.regimes.has(c))
          && !memePensionSansLeService(moteur, aSaDate(code, carriere), droit, aPrendre)) {
        ranger(statut, service);
        return;
      }
    }
    const statut = statutSansPension(moteur, saisie, ligne, regimesDuStatut, aSaDate);
    if (statut !== null || effets.size > 0) {
      ranger(statut ?? ligne.affiliation);
    }
  });
  return carriere;
}

/**
 * La carrière que le scénario 1 liquide, RÉTABLISSEMENT fait : les années
 * d'un fonctionnaire parti sans droit à pension passent au régime général et
 * à l'Ircantec. Le régime général y porte le dernier traitement, dans la
 * limite du plafond de chaque année (D. 173-16) ; l'Ircantec le traitement de
 * chaque année ; les primes restent au RAFP. Puis l'activité accessoire de
 * l'agent d'un régime spécial, de 1951 à 2014, quitte le régime général
 * (`ecarterLesAccessoires`). Voir `retablir` dans le Python.
 */
export function retablir(moteur, carriere) {
  return retablirEnDetail(moteur, carriere).carriere;
}

/**
 * `retablir`, et les rétablissements faits : pour chacun, le droit que
 * l'agent n'a pas, et le dernier traitement que le régime général porte au
 * compte de ses années. Voir `_retablir` dans le Python.
 */
const retablirEnDetail = uneFoisParCarriere((moteur, carriere) => retablirRangee(
  moteur, rangerLeServiceNational(moteur, carriere)));

/** Les mêmes, sur la carrière dont le service national est où il doit être. */
function retablirRangee(moteur, carriere) {
  const { carriere: retablie, retablissements } = retablirSeul(moteur, carriere);
  return {
    carriere: ajouterLesDebitsDeTabac(moteur, rangerLesParentsAuFoyer(moteur,
      rangerLeChomage(moteur, ecarterLesAccessoires(moteur, retablie)))),
    retablissements,
  };
}

/** La fiche de la durée d'assurance des gérants de débits de tabac. */
export const FICHE_DES_DEBITS_DE_TABAC = "ravgdt_duree_d_assurance";

/**
 * La carrière, chaque année de gérance d'un débit de tabac avec les trimestres que valide son
 * régime d'allocations viagères, ceux de ses mois (`trimestres_du_tabac`). C'était un régime
 * de base, dont la durée entre dans celle que lit le taux des autres (Cour de cassation,
 * 2e civ., 17 janvier 2007, n° 05-13.395), jusqu'aux pensions prenant effet en 2018 (loi
 * n° 2017-1836, article 42) : une carrière déjà comptée les perd, relue depuis. L'année qu'un
 * relevé déclare garde les trimestres qu'il porte.
 */
function ajouterLesDebitsDeTabac(moteur, carriere) {
  const regle = moteur.fichesDatees.regle(FICHE_DES_DEBITS_DE_TABAC,
    dateDEffet(carriere) ?? SANS_DATE_D_EFFET);
  const deTabac = (ligne) => regle?.existe && ligne.cotise
    && !carriere.anneesDeclarees.has(ligne.annee)
    && regimesDe(moteur, ligne, ligne.annee, moteur.affiliations.dateEntree(
      carriere, ligne.affiliation, ligne.annee)).includes(regle.regime);
  const lignes = carriere.lignes.map((ligne) => {
    const trimestres = deTabac(ligne) ? Math.min(regle.trimestres_par_an,
      trimestresCivils(Math.round(carriere.partRetenueLigne(ligne) * MOIS_PAR_AN))) : 0;
    return trimestres === ligne.trimestres_du_tabac ? ligne
      : new AnneeCarriere({ ...ligne, trimestres_du_tabac: trimestres });
  });
  return lignes.every((ligne, i) => ligne === carriere.lignes[i]) ? carriere
    : carriere.avecLignes(lignes);
}

/** Les familles de régimes, et le régime des cultes, qui ne comptent pas l'année du parent au foyer. */
const SANS_PARENTS_AU_FOYER = new Set(["non_salarie", "liberal", "agricole", "cavimac"]);

/**
 * La carrière, chaque année que la CNAF cotise pour un parent au foyer rangée au régime général
 * (`validee_par`), dont il relève quel que soit son métier (L. 381-1) : artisan, avocat,
 * exploitant, salarié agricole ou ministre du culte. L'agent public et celui d'un régime spécial
 * gardent la leur : la loi écarte l'affiliation quand leur régime compte la période.
 */
function rangerLesParentsAuFoyer(moteur, carriere) {
  const { affiliations, catalogue } = moteur;
  const auRegimeGeneral = (ligne) => ligne.revenu_avpf > 0
    && regimesDe(moteur, ligne, ligne.annee,
      affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee))
      .some((code) => SANS_PARENTS_AU_FOYER.has(code) || (catalogue.contient(code)
        && SANS_PARENTS_AU_FOYER.has(catalogue.obtenir(code).famille)));
  return !carriere.lignes.some(auRegimeGeneral) ? carriere
    : carriere.avecLignes(carriere.lignes.map((ligne) => (auRegimeGeneral(ligne)
      ? new AnneeCarriere({ ...ligne, validee_par: "regime_general" }) : ligne)));
}

/**
 * La carrière, chaque année de chômage que le régime de l'agent ne valide pas rangée à celui
 * qui la valide (`validee_par`) : le régime général, si l'assuré en avait « la qualité […]
 * antérieurement à la période », pour y avoir cotisé, si peu que ce soit, ou y être rétabli, et
 * ne l'avait pas perdue. Sinon elle ne vaut rien nulle part. Fiche
 * `chomage_apres_un_regime_special`.
 */
function rangerLeChomage(moteur, carriere) {
  const { sans_chomage: muets, qualite_d_assure: qualite, qualite_perdue: perdue } = (
    moteur.fichesDatees.regle(FICHE_DU_CHOMAGE, dateDEffet(carriere) ?? SANS_DATE_D_EFFET));
  const { affiliations } = moteur;
  const entree = (statut, annee) => affiliations.dateEntree(carriere, statut, annee);
  // Avant la création de son régime, le statut suit la règle de sa première année.
  const sansChomage = (ligne) => {
    const annee = Math.max(ligne.annee, affiliations.ouverture(ligne.affiliation));
    return !ligne.cotise && INTERRUPTIONS_DE_RUPTURE.has(ligne.type_periode)
      && regimesDe(moteur, ligne, annee, entree(ligne.affiliation, annee))
        .some((code) => muets.includes(code));
  };
  const chomees = new Set(carriere.lignes.filter(sansChomage).map(({ annee }) => annee));
  if (chomees.size === 0) {
    return carriere;
  }
  // Ce que l'assuré a cotisé, de la fin au début, chaque métier au mois où il y commence.
  const cotisees = carriere.lignes.filter(({ cotise }) => cotise).flatMap((ligne) => {
    const codes = regimesDe(moteur, ligne, ligne.annee, entree(ligne.affiliation, ligne.annee));
    const debuts = ligne.mois_des_statuts.map(([, debut]) => debut);
    return (debuts.length > 0 ? debuts : [1])
      .map((debut) => ({ rang: new DateMois(ligne.annee, debut).rang, codes }));
  }).sort((a, b) => b.rang - a.rang);
  const donneLaQualite = (code) => Object.hasOwn(qualite, code);
  const validePar = (annee) => {
    // La qualité s'apprécie avant la période : l'emploi qui suit son début ne la donne pas.
    let debut = annee;
    while (chomees.has(debut - 1)) {
      debut -= 1;
    }
    const avant = cotisees.filter(({ rang }) => rang < new DateMois(debut, 1).rang);
    const acquise = avant.find(({ codes }) => codes.some(donneLaQualite));
    const quittee = avant.find(({ codes }) => codes.some((code) => perdue.includes(code)));
    return acquise === undefined || quittee?.rang > acquise.rang
      ? "" : qualite[acquise.codes.find(donneLaQualite)];
  };
  return carriere.avecLignes(carriere.lignes.map((ligne) => {
    if (!sansChomage(ligne)) {
      return ligne;
    }
    const validee_par = validePar(ligne.annee);
    return new AnneeCarriere({
      ...ligne, validee_par,
      ...(validee_par ? {} : { trimestres_valides: 0, reputes_cotises_nature: "" }),
    });
  }));
}

/**
 * L'activité ACCESSOIRE de l'agent d'un régime spécial, dans la carrière que le
 * scénario 1 liquide : chaque ligne qu'il déclare cumulée (`cumulee`), une
 * année de 1951 à 2014, routée au régime général, quand l'activité principale
 * de l'année, exercée, l'est à un régime de R. 711-1
 * (`REGIMES_DES_ORGANISATIONS_SPECIALES`) — hors du militaire après 1985, que
 * R. 711-1 ne nomme pas, quand l'article 61 de 1946 le visait, et de l'agent
 * rétabli, qui l'est au régime général. Elle ne
 * valide aucun trimestre et quitte le régime général (`regimesDe`) ; ses autres
 * régimes la gardent. La carrière est rendue telle quelle quand il n'y en a
 * pas. Voir `ecarter_les_accessoires` dans le Python.
 */
export function ecarterLesAccessoires(moteur, carriere) {
  const militaires = moteur.affiliations.categoriesMilitaires;
  const regimesDeLaLigne = (ligne) => regimesDe(
    moteur, ligne, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
  );
  const accessoires = new Set();
  for (const ligne of carriere.lignes) {
    if (!ligne.cumulee || !ligne.cotise || ligne.annee < ACCESSOIRE_SANS_DROIT_DEPUIS
        || ligne.annee > ACCESSOIRE_SANS_DROIT_JUSQU
        || !regimesDeLaLigne(ligne).includes("regime_general")) {
      continue;
    }
    const principale = carriere.ligne(ligne.annee);
    if (principale === null || principale.cumulee || !principale.cotise
        || (Object.prototype.hasOwnProperty.call(militaires, principale.affiliation)
          && !militaireDeLaDispense(moteur, ligne.annee))
        || !regimesDeLaLigne(principale)
          .some((code) => REGIMES_DES_ORGANISATIONS_SPECIALES.has(code))) {
      continue;
    }
    accessoires.add(ligne);
  }
  if (accessoires.size === 0) {
    return carriere;
  }
  return carriere.avecLignes(carriere.lignes.map((ligne) => (
    accessoires.has(ligne)
      ? new AnneeCarriere({
        ...ligne, trimestres_valides: 0, accessoire_d_un_regime_special: true,
      })
      : ligne
  )));
}

/**
 * Ce que devient au régime général une année de l'agent que son régime ne pensionne pas :
 * son salaire porté au compte, le statut sous lequel elle y va, et qui en doit la pension ;
 * `null` quand elle n'y va pas. La fonction publique ne rétablit que les années soumises à
 * retenue, au dernier traitement ; un régime spécial, toutes les siennes, le régime général
 * comptant à sa façon celles d'un chômage ou d'un congé. L'année de service national est
 * déjà rangée (`rangerLeServiceNational`) ; celle que la branche famille cotise (AVPF) est au
 * seul régime général.
 */
function anneeRetablie(ligne, code, traitement, coordonne) {
  const auDernier = coordonne === null || coordonne.salaire === "dernier";
  const soumise = ligne.cotise || (auDernier && CONGES_EN_ACTIVITE.has(ligne.type_periode));
  const salaire = (auDernier ? traitement : ligne.revenuAnnualise * (1.0 - ligne.part_primes))
    * ligne.fraction_annee;
  if (coordonne === null) {
    return soumise ? { revenu_retabli: salaire } : null;
  }
  if (ligne.service_compte_sous && ligne.service_compte_sous !== coordonne.sous) {
    return null;
  }
  return {
    revenu_retabli: soumise ? salaire : 0.0,
    retabli_sous: coordonne.sous,
    coordonne_par: auDernier || ligne.revenu_avpf > 0 ? "" : code,
  };
}

/** Les années que le fonctionnaire a servies à l'armée, et que sa pension civile ne compte pas. */
function armeeSansPension(moteur, carriere) {
  const droit = droitAPension(moteur, "fonction_publique_etat", carriere, carriere.anneeLiquidation);
  return droit === null || droit.cle === "militaires" || !droit.pension ? []
    : armeeDepuisLeCivil(moteur, carriere, droit.regimes);
}

/** Le rétablissement seul, et la coordination. Voir `_retablir` dans le Python. */
function retablirSeul(moteur, carriere) {
  if (carriere.age_liquidation === null || carriere.age_liquidation === undefined) {
    return { carriere, retablissements: [] };
  }
  const anneeLiquidation = carriere.anneeLiquidation;
  const vus = new Set();
  const retablies = new Map();
  const faits = [];
  const speciaux = coordinationDesRegimesSpeciaux(moteur, carriere).regimes;
  for (const code of [...REGIMES_RETABLIS, ...Object.keys(speciaux)].sort()) {
    const droit = droitAPension(moteur, code, carriere, anneeLiquidation);
    if (droit === null || vus.has(droit.cleRegimes)) {
      continue;
    }
    vus.add(droit.cleRegimes);
    const coordonne = auDepart(speciaux[code] ?? null, droit.radiation);
    if (!vaAuRegimeGeneral(code, droit, coordonne)) {
      continue;
    }
    const derniere = droit.lignes[droit.lignes.length - 1];
    const traitement = derniere.revenuAnnualise * (1.0 - derniere.part_primes);
    faits.push([{ ...droit, coordonne }, traitement]);
    for (const ligne of carriere.lignes) {
      if (ligne.annee <= anneeLiquidation && moteur.affiliations.regimes(
        ligne.affiliation, ligne.annee,
        moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
      ).some((c) => droit.regimes.has(c))) {
        const retablie = anneeRetablie(ligne, code, traitement, coordonne);
        if (retablie !== null) {
          retablies.set(ligne, retablie);
        }
      }
    }
  }
  // Trop court pour une pension « au titre dudit emploi », celui que le fonctionnaire prend sous
  // l'uniforme va au régime général de même (L. 65 du code des pensions, dernier alinéa).
  const sousLUniforme = armeeSansPension(moteur, carriere)
    .filter((ligne) => ligne.annee <= anneeLiquidation && !retablies.has(ligne));
  const derniere = sousLUniforme.findLast(({ cotise }) => cotise);
  if (derniere !== undefined
      && premierDuMois(DateMois.depuisRang(finDeLaLigne(derniere) + 1)) >= RETABLISSEMENT_DEPUIS) {
    const traitement = derniere.revenuAnnualise * (1.0 - derniere.part_primes);
    faits.push([{
      regimes: new Set(["fonction_publique_etat"]), coordonne: null,
      radiation: premierDuMois(DateMois.depuisRang(finDeLaLigne(derniere) + 1)),
    }, traitement]);
    for (const ligne of sousLUniforme) {
      const retablie = anneeRetablie(ligne, "fonction_publique_etat", traitement, null);
      if (retablie !== null) {
        retablies.set(ligne, retablie);
      }
    }
  }
  for (const code of REGIMES_FERMES_AU_DROIT_COMMUN.keys()) {
    if (!reprisAuDroitCommun(moteur, code, carriere)) {
      continue;
    }
    for (const ligne of carriere.lignes) {
      if (ligne.cotise && ligne.annee <= anneeLiquidation && !retablies.has(ligne)
        && !ligne.au_regime_ferme && moteur.affiliations.regimes(
          ligne.affiliation, ligne.annee,
          moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
        ).includes(code)) {
        retablies.set(ligne, { revenu_retabli: ligne.revenu });
      }
    }
  }
  if (retablies.size === 0) {
    return { carriere, retablissements: [] };
  }
  return {
    carriere: carriere.avecLignes(carriere.lignes.map((ligne) => (
      retablies.has(ligne)
        ? new AnneeCarriere({ ...ligne, ...retablies.get(ligne) })
        : ligne
    ))),
    retablissements: faits,
  };
}

/**
 * Les régimes auxquels cette ligne cotise cette année-là : ceux de son
 * statut, sauf pour une année RÉTABLIE, qui quitte son régime spécial pour le
 * régime général et l'Ircantec — ou ceux du statut que la coordination nomme
 * (`retabli_sous`) — et garde le RAFP, et pour l'activité accessoire
 * de l'agent d'un régime spécial, qui quitte le régime général
 * (`ecarterLesAccessoires`). Voir `regimes_de` dans le Python.
 */
export function regimesDe(moteur, ligne, annee, anneeEntree = null, revenu = null, plafond = null) {
  if (ligne.validee_par) {
    return [ligne.validee_par];
  }
  const regimes = moteur.affiliations.regimes(
    ligne.service_compte_sous || ligne.affiliation, annee, anneeEntree, revenu, plafond,
  );
  if (ligne.accessoire_d_un_regime_special) {
    return regimes.filter((code) => code !== "regime_general");
  }
  if (!(ligne.revenu_retabli > 0) && !ligne.retabli_sous) {
    return regimes;
  }
  const ferme = regimes.find((code) => REGIMES_FERMES_AU_DROIT_COMMUN.has(code));
  if (ferme !== undefined) {
    return [
      ...moteur.affiliations.regimes(REGIMES_FERMES_AU_DROIT_COMMUN.get(ferme), annee),
      ...regimes.filter((code) => code !== ferme),
    ];
  }
  const cibles = [...(ligne.retabli_sous ? [ligne.retabli_sous] : []),
    ...STATUTS_DU_RETABLISSEMENT].map((statut) => moteur.affiliations.regimes(statut, annee))
    .find((codes) => codes.length > 0) ?? [];
  return [...cibles, ...regimes.filter((code) => !cibles.includes(code)
    && !REGIMES_RETABLIS.has(code) && !(ligne.retabli_sous && estSpecial(moteur, code)))];
}

/**
 * Ce que l'étape écrit : la carrière, rétablissement fait, et les régimes qui
 * reçoivent chacune de ses lignes. Son schéma :
 * `data/reference/etapes/coordonner_les_affiliations.yaml`.
 */
export class Coordination {
  constructor(carriere, regimes, retablissements = [], etranger = []) {
    /** La vue de la chronologie que les étapes suivantes lisent. */
    this.carriere = carriere;
    /** Pour chaque ligne de `carriere`, dans son ordre, ses régimes. */
    this.regimes = regimes;
    /** Les rétablissements faits : [droit, traitement]. */
    this.retablissements = retablissements;
    /**
     * Les périodes passées hors de France, et le titre auquel chacune compte
     * (`coordonnerLesPeriodes`).
     */
    this.etranger = etranger;
  }

  /** La coordination, telle que son schéma la décrit. */
  donnees() {
    return {
      schema_version: SCHEMA_VERSION,
      personne: this.carriere.personne,
      retablissements: this.retablissements.map(([droit, traitement]) => ({
        regimes: [...droit.regimes].sort(), radiation: droit.radiation, traitement,
      })),
      lignes: this.carriere.lignes.map((ligne, i) => ({
        annee: ligne.annee, affiliation: ligne.affiliation,
        regimes: [...this.regimes[i]], revenu_retabli: ligne.revenu_retabli,
        coordonne_par: ligne.coordonne_par || null,
      })),
      etranger: this.etranger.map(donneesDeLaPeriode),
    };
  }
}

/**
 * L'étape : rétablir, router chaque ligne vers ses régimes, pour le revenu de
 * l'année — le salaire de référence d'une année indemnisée —, et dire à quel
 * titre chaque période passée hors de France compte. Voir `coordonner` dans le
 * Python.
 */
export function coordonner(moteur, carriereSaisie) {
  return routerLesLignes(moteur, retablirEnDetail(moteur, carriereSaisie));
}

/** Chaque ligne à ses régimes, le rétablissement fait. */
function routerLesLignes(moteur, { carriere, retablissements }) {
  const regimes = carriere.lignes.map((ligne) => regimesDe(
    moteur, ligne, ligne.annee,
    moteur.affiliations.dateEntree(
      carriere, ligne.service_compte_sous || ligne.affiliation, ligne.annee),
    ligne.cotise ? ligne.revenu : ligne.revenu_reference,
    moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
  ));
  return new Coordination(carriere, regimes, retablissements,
    coordonnerLesPeriodes(moteur, carriere));
}

/**
 * La liquidation unique vaut-elle pour cette carrière ? La génération, la date d'effet au mois
 * près, et ni retraite progressive ni retraite d'un régime aligné obtenue avant juillet 2017
 * (circulaire Cnav 2017/27, 1.3). Depuis, qui demande l'une est « réputé » les demander toutes
 * (L. 173-1-2) : le régime aligné abordé après une pension servie n'est pas de ce lot non plus.
 */
export function luraApplicable(carriere) {
  const { dateLiquidation, retraiteProgressive } = carriere;
  return carriere.generation >= LURA_PREMIERE_GENERATION
    && dateLiquidation.rang >= LURA_DATE_EFFET
    && (retraiteProgressive === null || retraiteProgressive[0].rang >= LURA_DATE_EFFET)
    && ![...carriere.datesDesPensions].some(([code, date]) => REGIMES_ALIGNES.has(code)
      && date.rang < dateLiquidation.rang);
}

/**
 * Ce qui distingue de sa tête de succession le régime dont `carriere` a pris la pension avant
 * celle qu'elle demande : sa date. Cette pension a payé ses années, qui n'entrent pas dans l'autre.
 */
export function pensionAnterieure(carriere, code) {
  const servie = carriere?.datesDesPensions.get(code);
  return servie !== undefined && servie.rang < carriere.dateLiquidation.rang ? `, ${servie}` : "";
}

/**
 * Le régime au bout de la chaîne d'absorption de `code`, tant que la chaîne
 * reste en annuités : `cancava` et `rsi` rendent `regime_general`,
 * `pensions_civiles_1853` rend `fonction_publique_etat`. Un régime en points
 * au bout de la chaîne l'arrête, et un régime en points n'y entre jamais :
 * ses points se convertissent et s'additionnent déjà (voir `valeurDuPoint`).
 *
 * L'absorption ne se suit qu'à partir de l'année où le régime FERME à ses
 * affiliés — celle où l'absorbant commence à recevoir leurs années. Avant,
 * ce sont deux régimes distincts, et un polypensionné en a deux.
 */
export function teteDeSuccession(moteur, code, anneeLiquidation) {
  const vu = new Set([code]);
  let courant = code;
  for (;;) {
    const regime = moteur.catalogue.obtenir(courant);
    const suivant = regime.integre_dans;
    const borne = regime.fermeture !== null && regime.fermeture !== undefined
      ? regime.fermeture
      : regime.extinction;
    if (suivant === null || suivant === undefined
        || borne === null || borne === undefined || anneeLiquidation < borne
        || !moteur.catalogue.contient(suivant) || vu.has(suivant)) {
      return courant;
    }
    const absorbant = moteur.catalogue.obtenir(suivant);
    const periode = absorbant.aLaDate(
      premierJanvier(Math.min(anneeLiquidation, derniereAnnee(absorbant))),
    );
    if (periode === null || periode.type_calcul !== "annuites") {
      return courant;
    }
    vu.add(suivant);
    courant = suivant;
  }
}

/** Les membres dans l'ordre de la chaîne, du plus ancien à l'absorbant. */
export function chaineDepuis(moteur, membres) {
  const restants = new Set(membres);
  let ordre = [];
  for (const depart of [...membres].sort()) {
    let courant = depart;
    const chaine = [];
    while (restants.has(courant) && !ordre.includes(courant)) {
      chaine.push(courant);
      courant = moteur.catalogue.obtenir(courant).integre_dans;
    }
    if (chaine.length > ordre.length) {
      ordre = chaine;
    }
  }
  return [...ordre, ...[...restants].filter((c) => !ordre.includes(c)).sort()];
}

/**
 * Les régimes d'annuités que la carrière a traversés, groupés par chaîne de
 * succession : pour chaque code d'un groupe d'au moins deux, les membres du
 * groupe, LE PREMIER ÉTANT CELUI QUI LIQUIDE.
 *
 * Un régime et celui qui lui succède ne sont pas deux régimes. La CANCAVA,
 * le RSI et le régime général sont trois NOMS du même droit pour un
 * artisan : sa caisse calcule un seul salaire annuel moyen sur toute la
 * carrière et un seul coefficient de proratisation. Liquider chaque nom sur
 * ses seules années calculait deux salaires de référence là où la caisse
 * n'en calcule qu'un : « 30 077 € × 120/165 » plus « 36 778 € × 40/165 » au
 * lieu de « 34 152 € × 160/165 », de −7,2 % à +0,3 % contre l'oracle du
 * régime général.
 *
 * Le groupe est liquidé par le membre de la DERNIÈRE période active de la
 * carrière — à égalité, par l'absorbant —, dont la fiche donne les règles,
 * et c'est aussi ce que la LURA prescrit.
 *
 * ET LES RÉGIMES ALIGNÉS DISTINCTS SE RÉUNISSENT AUSSI, DEPUIS 2017. La
 * liquidation unique des régimes alignés (L. 173-1-2 CSS) donne une seule
 * retraite à qui a cotisé à deux des trois régimes alignés : un revenu
 * annuel moyen formé de la somme des salaires et revenus d'une même année,
 * sur les vingt-cinq meilleures, et une proratisation qui tient compte de
 * tous leurs trimestres (R. 173-4-4-1, 1° et 4°). Le modèle y arrivait pour
 * le couple régime général / indépendants par la chaîne d'absorption, qui
 * ne ferme le RSI qu'en 2018, et pas du tout pour les salariés agricoles.
 *
 * ET LES TROIS RÉGIMES DU CODE DES PENSIONS SONT INTERPÉNÉTRÉS : l'État, la
 * CNRACL et le FSPOEIE liquident chacun les services des deux autres, et le
 * régime de la dernière affiliation sert une pension unique, sur le
 * traitement des six derniers mois de la carrière publique entière. Voir
 * `regimesInterpenetres`.
 *
 * `validants` : les régimes où des trimestres sont validés, qu'on y ait cotisé
 * ou non. Un régime aligné qui n'a validé que du chômage apporte ses trimestres
 * à la retraite unique (L. 173-1-2, I, 2°), sans la liquider.
 *
 * @returns {Map<string, string[]>}
 */
export function groupesDeSuccession(moteur, codes, anneeLiquidation, finParRegime,
  carriere = null, validants = []) {
  const parTete = new Map();
  const lura = carriere !== null && luraApplicable(carriere);
  const interpenetres = carriere !== null ? regimesInterpenetres(moteur, carriere) : new Set();
  const apports = lura
    ? validants.filter((code) => REGIMES_ALIGNES.has(code) && !codes.includes(code)) : [];
  for (const code of [...codes, ...apports]) {
    const regime = moteur.catalogue.obtenir(code);
    const periode = regime.aLaDate(
      premierJanvier(Math.min(anneeLiquidation, derniereAnnee(regime))));
    if (periode === null || periode.type_calcul !== "annuites") {
      continue;
    }
    let tete = lura && REGIMES_ALIGNES.has(code)
      ? REGIMES_ALIGNES_TETE
      : teteDeSuccession(moteur, code, anneeLiquidation);
    if (interpenetres.has(tete)) {
      tete = REGIMES_INTERPENETRES_TETE;
    }
    tete += pensionAnterieure(carriere, code);
    if (!parTete.has(tete)) {
      parTete.set(tete, []);
    }
    parTete.get(tete).push(code);
  }
  const groupes = new Map();
  for (const membres of parTete.values()) {
    if (membres.length < 2) {
      continue;
    }
    const rang = new Map(chaineDepuis(moteur, membres).map((code, i) => [code, i]));
    let liquidateur = membres[0];
    for (const code of membres) {
      const derniere = finParRegime.get(code) ?? 0;
      const reference = finParRegime.get(liquidateur) ?? 0;
      if (derniere > reference
          || (derniere === reference && rang.get(code) > rang.get(liquidateur))) {
        liquidateur = code;
      }
    }
    const ordonnes = [
      liquidateur,
      ...[...membres].sort((a, b) => rang.get(a) - rang.get(b))
        .filter((code) => code !== liquidateur),
    ];
    for (const code of membres) {
      groupes.set(code, ordonnes);
    }
  }
  return groupes;
}
