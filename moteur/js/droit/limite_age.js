/**
 * La limite d'âge des agents publics, et ses exceptions (action 151, étapes 3
 * et 4).
 *
 * Le fonctionnaire est radié des cadres à la limite d'âge de son emploi,
 * reculée de droit pour ses enfants, prolongée — présumée demandée et accordée
 * autant que le départ saisi le demande — pour carrière incomplète, pour
 * l'actif jusqu'à la limite des sédentaires, et pour le sédentaire jusqu'à
 * soixante-dix ans ; depuis le 14 juin 2023, pas au-delà de soixante-dix ans.
 * Le militaire prend la limite la plus haute de sa catégorie. Sa pension part
 * de la radiation, et ce qui suit n'est plus du service. L'agent contractuel,
 * l'ouvrier de l'État, l'agent de la SNCF et de la RATP, et, depuis l'étape 6,
 * l'agent des industries électriques et gazières, le personnel de l'Opéra
 * national de Paris et l'agent de la SEITA, et, depuis l'étape 8, l'agent
 * titulaire de la Banque de France, dont la prorogation pour enfants est celle
 * de son statut et ne se cumule pas avec la prolongation pour carrière
 * incomplète, ont chacun leur fiche, dont chaque version nomme les exceptions
 * qui jouent pour eux ; la limite basse de l'ouvrier tient à ses années de
 * travaux insalubres, et non à son dernier emploi (`classeEtLimite`). Depuis
 * l'étape 9, une version peut prêter à l'agent la classe que le modèle lui
 * présume et ne s'atteindre qu'avec des années de services : l'admission
 * d'office de l'agent des IEG avant 2008 (décret n° 54-50). Depuis l'étape 10,
 * le mineur a la sienne, l'âge d'ouverture de sa pension (décret n° 54-51), et
 * reste dans l'intérêt du service, sans borne, présumé maintenu jusqu'au départ
 * saisi ; et les exceptions se lisent au jour où l'agent atteint sa limite, le
 * premier de la version qui la crée quand il l'avait déjà passée.
 *
 * Jumeau de `src/retraite_notionnelle/droit/limite_age.py`, qui le suit et
 * dit le droit (note de décision 0005).
 */

import { DateMois } from "../calendrier.js";
import { finDeLaTranche, ligneArretee, moisDeLaDuree } from "../carriere.js";
import { PENSION_MILITAIRE, statutDeclare } from "../pension-militaire.js";
import { applicable } from "../versions.js";
import { moisRevolusAu, periodeDeLiquidation } from "./commun.js";
import { servicesActifsRequis } from "./compter.js";
import { droitAPension, rangerLeServiceNational, statutsRoutesVers } from "./coordonner.js";
import { moisDesServicesClasses } from "./ieg.js";
import * as ouvrirLeDroit from "./ouvrir.js";

export const FICHE_DE_LA_LIMITE = "limite_age_fonction_publique";
export const FICHE_DES_MILITAIRES = "limite_age_militaires";
export const FICHE_DES_ENFANTS = "recul_limite_age_enfants";
export const FICHE_DE_LA_CARRIERE_INCOMPLETE = "prolongation_activite_carriere_incomplete";
export const FICHE_DE_L_ACTIF = "prolongation_activite_categorie_active";
export const FICHE_DU_MAINTIEN = "maintien_en_fonctions_jusqu_a_70_ans";
export const FICHE_DU_PLAFOND = "plafond_limite_age_fonction_publique";
export const FICHE_DES_CONTRACTUELS = "limite_age_contractuels";
export const FICHE_DES_OUVRIERS = "limite_age_ouvriers_etat";
export const FICHE_SNCF_RATP = "limite_age_sncf_ratp";
export const FICHE_IEG = "limite_age_ieg";
export const FICHE_OPERA = "limite_age_opera";
export const FICHE_SEITA = "limite_age_seita";
export const FICHE_BANQUE_DE_FRANCE = "limite_age_banque_de_france";
export const FICHE_MINES = "limite_age_mines";
export const FICHE_CHEMINS_FER_SECONDAIRES = "limite_age_chemins_fer_secondaires";
/** Les fiches que le module lit, et que le paquet du site porte (`FichesDatees`). */
export const FICHES = Object.freeze([FICHE_DE_LA_LIMITE, FICHE_DES_MILITAIRES, FICHE_DES_ENFANTS,
  FICHE_DE_LA_CARRIERE_INCOMPLETE, FICHE_DE_L_ACTIF, FICHE_DU_MAINTIEN,
  FICHE_DU_PLAFOND, FICHE_DES_CONTRACTUELS, FICHE_DES_OUVRIERS,
  FICHE_SNCF_RATP, FICHE_IEG, FICHE_OPERA, FICHE_SEITA,
  FICHE_BANQUE_DE_FRANCE, FICHE_MINES, FICHE_CHEMINS_FER_SECONDAIRES]);
/** Les fiches du code des pensions, fonctionnaires et militaires. */
export const FICHES_DU_CODE_DES_PENSIONS = new Set([FICHE_DE_LA_LIMITE, FICHE_DES_MILITAIRES]);
/** Celles des agents publics, dont les services se succèdent sous une même pension (L. 5). */
const FICHES_DES_AGENTS_PUBLICS = new Set([...FICHES_DU_CODE_DES_PENSIONS, FICHE_DES_OUVRIERS]);
/** Les emplois dont le dernier dit la limite : ceux des agents publics, puis ceux de chaque fiche. */
const groupeDe = (nom) => (FICHES_DES_AGENTS_PUBLICS.has(nom) ? FICHE_DE_LA_LIMITE : nom);

/** Les régimes du code des pensions, dont l'agent est radié des cadres. */
export const REGIMES_RADIES = new Set(["fonction_publique_etat", "cnracl", "pensions_civiles_1853"]);

export const SEDENTAIRE = "sedentaire";
export const ACTIVE = "active";
/** L'ingénieur du contrôle de la navigation aérienne (L. 556-10 CGFP). */
export const ICNA = "icna";
export const NON_OFFICIER = "non_officier";
export const OFFICIER = "officier";
/** Les corps super-actifs qui ont leur propre limite : la police et la surveillance pénitentiaire. */
const CLASSES_DES_CORPS = Object.freeze({
  policier: "police", fonctionnaire_etat_super_actif: "surveillance_penitentiaire",
});
/** Les statuts d'agent contractuel de droit public (L. 556-11 CGFP). */
export const STATUTS_CONTRACTUELS = new Set(["contractuel_public", "contractuel_public_non_cadre"]);
/** Les régimes dont l'emploi a sa propre limite d'âge, et la fiche qui la porte. */
export const FICHE_DU_REGIME = Object.freeze({
  fspoeie: FICHE_DES_OUVRIERS, sncf: FICHE_SNCF_RATP, ratp: FICHE_SNCF_RATP,
  ieg: FICHE_IEG, opera_de_paris: FICHE_OPERA, seita: FICHE_SEITA,
  banque_de_france: FICHE_BANQUE_DE_FRANCE, mines: FICHE_MINES,
  chemins_fer_secondaires: FICHE_CHEMINS_FER_SECONDAIRES,
});
/** Le régime dont la durée d'assurance décide la prolongation du contractuel. */
export const REGIME_DU_CONTRACTUEL = "regime_general";

export const RECUL_ENFANTS = "recul_enfants_a_charge";
export const RECUL_PARENT_DE_TROIS = "recul_parent_de_trois_enfants";
export const CARRIERE_INCOMPLETE = "prolongation_carriere_incomplete";
export const PROLONGATION_ACTIVE = "prolongation_categorie_active";
export const MAINTIEN = "maintien_jusqu_a_70_ans";
export const MAINTIEN_DANS_L_INTERET_DU_SERVICE = "maintien_dans_l_interet_du_service";

/** Les exceptions que nomme le paramètre `exceptions` d'une version. */
export const ENFANTS = "enfants";
export const INCOMPLETE = "carriere_incomplete";
export const ACTIF_JUSQU_AUX_SEDENTAIRES = "prolongation_active";
export const JUSQU_A_70_ANS = "maintien";
export const PLAFOND = "plafond";
const TOUTES = new Set([ENFANTS, INCOMPLETE, ACTIF_JUSQU_AUX_SEDENTAIRES, JUSQU_A_70_ANS, PLAFOND]);
/** Le maintien sans borne du mineur (décret n° 54-51, article 3). */
export const INTERET_DU_SERVICE = "interet_du_service";

const MOIS_PAR_AN = 12;
const deux = (n) => String(n).padStart(2, "0");
const militaire = (classe) => classe === NON_OFFICIER || classe === OFFICIER;

function fiche(moteur, nom) {
  return moteur.fichesDatees.fiches()[nom] ?? null;
}

function versionAu(moteur, nom, jour) {
  const lue = fiche(moteur, nom);
  return lue === null ? null : applicable(lue, { age_atteint: jour });
}

const mois = (age) => Math.round(age * MOIS_PAR_AN);

/** Le jour (AAAA-MM-JJ) où l'assuré atteint cet âge, en mois. */
function jourDe(carriere, enMois) {
  const anniversaire = carriere.dateNaissance.plusMois(enMois);
  return `${String(anniversaire.annee).padStart(4, "0")}-${deux(anniversaire.mois)}-`
    + deux(Math.min(carriere.jourDeNaissance, 28));
}

/**
 * La fiche de la limite d'âge d'un statut cette année, et sa classe d'emploi ;
 * `null` pour un statut sans limite d'âge au modèle. Voir `emploi_de` du
 * Python.
 */
export function emploiDe(moteur, statut, annee, entree = null) {
  const affiliation = statutDeclare(statut);
  const categorie = moteur.affiliations.pensionMilitaire(affiliation);
  if (categorie !== null) {
    return [FICHE_DES_MILITAIRES, categorie];
  }
  if (STATUTS_CONTRACTUELS.has(affiliation)) {
    return [FICHE_DES_CONTRACTUELS, SEDENTAIRE];
  }
  const regimes = moteur.affiliations.regimes(affiliation, annee, entree);
  const active = moteur.affiliations.categorieActive(affiliation);
  const propre = [...regimes].sort().find((code) => code in FICHE_DU_REGIME);
  if (propre !== undefined) {
    return [FICHE_DU_REGIME[propre], moteur.affiliations.emploi(affiliation)
      ?? (active ? ACTIVE : SEDENTAIRE)];
  }
  if (!regimes.some((code) => REGIMES_RADIES.has(code))) {
    return null;
  }
  if (affiliation in CLASSES_DES_CORPS) {
    return [FICHE_DE_LA_LIMITE, CLASSES_DES_CORPS[affiliation]];
  }
  if (active === ICNA) {
    return [FICHE_DE_LA_LIMITE, ICNA];
  }
  return [FICHE_DE_LA_LIMITE, active ? ACTIVE : SEDENTAIRE];
}

/**
 * La classe d'emploi d'un statut, qui choisit sa limite ; `null` pour un
 * statut sans limite d'âge au modèle.
 */
export function classeDe(moteur, affiliation, annee, entree = null) {
  const emploi = emploiDe(moteur, affiliation, annee, entree);
  return emploi === null ? null : emploi[1];
}

/** L'emploi d'une ligne de la carrière, à sa date d'entrée dans le statut. */
function emploiDeLaLigne(moteur, carriere, ligne) {
  return emploiDe(moteur, ligne.affiliation, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee));
}

/** Les régimes d'une ligne de la carrière, à sa date d'entrée dans le statut. */
function regimesDeLaLigne(moteur, carriere, ligne) {
  return moteur.affiliations.regimes(ligne.affiliation, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee));
}

/** Les exceptions que la fiche de la limite ouvre ce jour-là. */
function exceptions(moteur, nom, jour) {
  if (nom === FICHE_DE_LA_LIMITE) {
    return TOUTES;
  }
  const version = versionAu(moteur, nom, jour);
  if (version === null) {
    return new Set();
  }
  const nommees = version.parametres.exceptions;
  return nommees === undefined || nommees === null ? TOUTES : new Set(nommees);
}

/** Les fiches dont la radiation arrête les services : l'armée n'arrête que les siens. */
function memesEmplois(nom) {
  return nom === FICHE_DE_LA_LIMITE ? FICHES_DU_CODE_DES_PENSIONS : new Set([nom]);
}

/**
 * L'âge, en mois, que la colonne de son emploi écrit pour la naissance de
 * l'agent, quand la version en porte une (`colonnes`) : le personnel de
 * direction de la Banque de France, du quatrième au septième degré (statut du
 * personnel, article 241) ; `null` sans colonne pour cet emploi.
 */
function ageDeSaColonne(carriere, parametres) {
  const colonne = (parametres.colonnes ?? {})[carriere.emploiDeLaBanque];
  if (colonne === undefined) {
    return null;
  }
  const naissance = jourDe(carriere, 0);
  let lu = null;
  for (const ligne of colonne) {
    if (naissance >= ligne.depuis) {
      lu = mois(ligne.age);
    }
  }
  return lu;
}

function ageDeLaVersion(carriere, parametres, classe) {
  const deSaColonne = ageDeSaColonne(carriere, parametres);
  if (deSaColonne !== null) {
    return deSaColonne;
  }
  const limites = parametres.limites ?? {};
  if (classe in limites) {
    return mois(limites[classe]);
  }
  const avant = parametres.limites_avant ?? {};
  if (!(classe in avant)) {
    return null;
  }
  const ancienne = mois(avant[classe]);
  const repere = jourDe(carriere, ancienne - mois(parametres.ecart_de_reference ?? 0));
  let plus = 0;
  for (const marche of parametres.marche ?? []) {
    if (repere >= marche.depuis) {
      plus = marche.mois;
    }
  }
  return ancienne + plus;
}

/**
 * La limite d'âge, en années, que le tableau d'une fiche écrit pour cet
 * assuré et cette classe d'emploi, dans la version en vigueur ce jour
 * (AAAA-MM-JJ), sans recul ni prolongation ; `null` sans version ou sans
 * limite. La décote de la Banque de France s'en retranche ses trimestres
 * (`liquider.decoteBanqueDeFrance`).
 */
export function limiteDuTableau(moteur, carriere, nom, classe, jour) {
  const version = versionAu(moteur, nom, jour);
  if (version === null) {
    return null;
  }
  const enMois = ageDeLaVersion(carriere, version.parametres, classe);
  return enMois === null ? null : enMois / MOIS_PAR_AN;
}

function morceaux(carriere, version, classe) {
  const [debut, fin] = version.bornes.age_atteint ?? [null, null];
  const parametres = version.parametres;
  const liste = [[debut, fin, ageDeLaVersion(carriere, parametres, classe)]];
  for (const palier of parametres.paliers ?? []) {
    if (!(classe in palier)) {
      continue;
    }
    const precedent = liste.pop();
    liste.push([precedent[0], palier.depuis, precedent[2]]);
    liste.push([palier.depuis, fin, mois(palier[classe])]);
  }
  return liste.filter(([, , m]) => m !== null);
}

/**
 * La limite, en mois, d'une version qui demande des années de services dans
 * l'emploi (`services_requis`), dont des services actifs (`services_actifs_requis`)
 * ou insalubres (`services_insalubres_requis`), celle du décret n° 54-50, le service
 * national que le régime prend compris. Voir `_au_terme_des_services` du Python.
 */
function auTermeDesServices(moteur, carriere, nom, enMois, parametres) {
  const statuts = new Set();
  for (const ligne of carriere.lignes) {
    const emploi = emploiDeLaLigne(moteur, carriere, ligne);
    if (emploi !== null && emploi[0] === nom) {
      statuts.add(ligne.affiliation);
    }
  }
  const plafond = mois(parametres.a_defaut_des_services);
  const rangee = rangerLeServiceNational(moteur, carriere);
  const reunis = [
    rangee.dateDeService(statuts, parametres.services_requis),
    moisDesServicesClasses(moteur, rangee, {
      services_classes: parametres.services_actifs_requis,
      services_insalubres: parametres.services_insalubres_requis,
    }),
  ];
  if (reunis.includes(null)) {
    return plafond;
  }
  const dernier = DateMois.depuisRang(Math.max(...reunis.map(({ rang }) => rang)));
  return Math.min(Math.max(enMois, mois(carriere.ageAu(dernier.plusMois(1)))), plafond);
}

/**
 * L'âge, en mois, où l'ouvrier de l'État a ses années de travaux insalubres, `null` sans
 * elles. Leur nombre est celui de l'année où il en a quinze (décret n° 2004-1057,
 * article 3-1), dans les lignes `classement` de `duree_services_actifs.csv`.
 */
function ageDesTravauxInsalubres(moteur, carriere, classement) {
  const insalubres = statutsRoutesVers(moteur, ["fspoeie"],
    Object.keys(moteur.affiliations.classementsActifs));
  const reunis = carriere.dateDeService(insalubres, servicesActifsRequis(moteur, carriere,
    classement, insalubres, moteur.dureesServicesActifs.dureeDeBase(classement)));
  return reunis === null ? null : mois(carriere.ageAu(reunis.plusMois(1)));
}

/**
 * La classe de l'agent sous les décrets de 1954, la veille de leur limite la plus basse : l'emploi dont
 * il a tant d'années (`annees_de_l_emploi`), même s'il l'a quitté, la SNCF admettant à soixante ans les
 * agents « dont l'âge d'ouverture du droit à pension d'ancienneté est fixé à cinquante ans » (décret
 * n° 54-24, article 3) ; sinon celui qu'il tient ce jour-là, la RATP y admettant ceux « qui occupent un
 * emploi classé » au tableau B (décret n° 54-23, article 3) ; sinon son dernier, `classe`.
 */
function classeAuJourDeLaLimite(moteur, carriere, nom, parametres, classe) {
  const { annees_de_l_emploi: annees, limites } = parametres;
  const veille = carriere.dateDeLAge(Math.min(...Object.values(limites))).rang - 1;
  const siennes = carriere.tranchesDeService(() => true).flatMap((tranche) => {
    const emploi = emploiDeLaLigne(
      moteur, carriere, { affiliation: tranche.statut, annee: tranche.annee });
    const { rang } = new DateMois(tranche.annee, tranche.debut);
    return emploi?.[0] === nom && rang <= veille ? [{ ...tranche, rang, emploi: emploi[1] }] : [];
  });
  const acquis = Object.keys(annees).find((emploi) => (moisDeLaDuree(
    siennes.filter((tranche) => tranche.emploi === emploi), annees[emploi])?.rang ?? Infinity)
      <= veille);
  return acquis ?? siennes.find(({ rang, mois: duree }) => veille < rang + duree)?.emploi ?? classe;
}

/**
 * La limite d'âge de cette classe, en mois, la version qui la donne, et le jour
 * où l'agent l'atteint, son anniversaire ou le premier jour de la version qui
 * la crée ; une version peut prêter à l'agent la classe que le modèle lui
 * présume (`classe_presumee`), lire son emploi au jour de la limite
 * (`classeAuJourDeLaLimite`), et ne s'atteindre qu'avec des années de services.
 * `null` à qui n'a jamais celles de la classe active (`services_insalubres`).
 */
function limiteDe(moteur, carriere, nom, classe) {
  const lue = fiche(moteur, nom);
  if (lue === null) {
    return null;
  }
  const debutDe = (v) => (v.bornes.age_atteint ?? [null])[0] ?? "";
  const ordre = [...lue.versions].sort((a, b) => {
    const [x, y] = [debutDe(a), debutDe(b)];
    return x < y ? -1 : x > y ? 1 : 0;
  });
  for (const version of ordre) {
    const parametres = version.parametres;
    const reunis = classe === ACTIVE && parametres.services_insalubres !== undefined
      ? ageDesTravauxInsalubres(moteur, carriere, parametres.services_insalubres) : 0;
    if (reunis === null) {
      continue;
    }
    const sienne = parametres.annees_de_l_emploi
      ? classeAuJourDeLaLimite(moteur, carriere, nom, parametres, classe)
      : parametres.classe_presumee ?? classe;
    for (let [debut, fin, m] of morceaux(carriere, version, sienne)) {
      m = Math.max(m, reunis);
      if (parametres.services_requis !== undefined) {
        m = auTermeDesServices(moteur, carriere, nom, m, parametres);
      }
      let jour = jourDe(carriere, m);
      if (debut !== null && jour < debut) {
        jour = debut;
      }
      if (fin === null || jour < fin) {
        return [Math.max(m, moisRevolusAu(carriere, jour)), version.id, jour];
      }
    }
  }
  return null;
}

/** Le classement des agents du service actif des chemins de fer secondaires. */
const CLASSEMENT_CHEMINS_FER_SECONDAIRES = "chemins_fer_secondaires_actif";
/**
 * La classe de l'agent des chemins de fer secondaires : le décret n° 54-25
 * (article 3) admet d'office à soixante ans l'agent « dont l'âge d'ouverture
 * du droit à pension d'ancienneté est fixé à cinquante-cinq ans », celui qui a
 * quinze ans de catégorie B (loi du 22 juillet 1922, article 12, 1°), quel que
 * soit son dernier emploi ; les autres à soixante-cinq ans. Les années
 * (`annees_actives`) se comptent au jour de la limite du service actif.
 */
function classeDesCheminsDeFerSecondaires(moteur, carriere) {
  const classements = moteur.affiliations.classementsActifs;
  const actifs = new Set(Object.keys(classements)
    .filter((code) => classements[code] === CLASSEMENT_CHEMINS_FER_SECONDAIRES));
  const lue = fiche(moteur, FICHE_CHEMINS_FER_SECONDAIRES);
  const version = (lue?.versions ?? []).find((v) => v.parametres.annees_actives !== undefined);
  if (version === undefined) {
    return SEDENTAIRE;
  }
  const { annees_actives: annees, limites } = version.parametres;
  const reunis = carriere.dateDeService(actifs, annees);
  const limite = carriere.dateDeLAge(limites[ACTIVE]);
  return reunis !== null && reunis.rang <= limite.rang ? ACTIVE : SEDENTAIRE;
}

/**
 * La classe de l'agent et sa limite (`limiteDe`). Celle de l'ouvrier de l'État tient à ses
 * années, et non à son dernier emploi : la plus basse va au « personnel ayant effectivement
 * accompli dix-sept ans de services dans des emplois comportant des risques particuliers
 * d'insalubrité » (décret n° 2004-1057, article 1er), le jour où il les achève s'il a
 * alors passé cet âge, et l'autre à qui ne les a pas avant elle.
 */
function classeEtLimite(moteur, carriere, [nom, classeDuStatut]) {
  const de = (classe) => [classe, limiteDe(moteur, carriere, nom, classe)];
  if (nom === FICHE_DES_OUVRIERS) {
    const [autres, insalubre] = [de(SEDENTAIRE), de(ACTIVE)];
    return insalubre[1] !== null && insalubre[1][0] < autres[1][0] ? insalubre : autres;
  }
  return de(nom === FICHE_CHEMINS_FER_SECONDAIRES
    ? classeDesCheminsDeFerSecondaires(moteur, carriere) : classeDuStatut);
}

/**
 * La limite d'âge, en années, de l'emploi de cette ligne de la carrière, ou
 * `null` pour un statut sans limite d'âge au modèle : ce que le cumul d'une
 * pension militaire oppose (`droit/cumul.js`). Voir `limite_de_la_ligne` du
 * Python.
 */
export function limiteDeLaLigne(moteur, carriere, ligne) {
  const emploi = emploiDeLaLigne(moteur, carriere, ligne);
  if (emploi === null) {
    return null;
  }
  const [, lue] = classeEtLimite(moteur, carriere, emploi);
  return lue === null ? null : lue[0] / MOIS_PAR_AN;
}

/**
 * La même, à la fin de l'année de cette ligne, pour qui a quitté l'emploi sans l'atteindre : celle
 * « qui [lui] était applicable dans [son] ancien emploi » (L. 86 du code des pensions de 1970).
 */
export function limiteDeLAnnee(moteur, carriere, ligne) {
  const emploi = emploiDeLaLigne(moteur, carriere, ligne);
  if (emploi === null) {
    return null;
  }
  const [classe] = classeEtLimite(moteur, carriere, emploi);
  const jour = `${ligne.annee}-12-31`;
  const lue = fiche(moteur, emploi[0]).versions
    .flatMap((version) => morceaux(carriere, version, classe))
    .find(([debut, fin]) => (debut === null || debut <= jour) && (fin === null || jour < fin));
  return lue === undefined ? null : lue[2] / MOIS_PAR_AN;
}

function enfantsACharge(carriere, jour, ageACharge) {
  const seuil = `${String(Number(jour.slice(0, 4)) - Math.trunc(ageACharge)).padStart(4, "0")}`
    + jour.slice(4);
  return carriere.naissancesDesEnfants
    .filter(([, naissance]) => seuil < naissance && naissance <= jour).length;
}

function recul(nom, ficheDuRecul, version, depuis, jusquA, presumee) {
  return Object.freeze({ nom, fiche: ficheDuRecul, version, depuis, jusqu_a: jusquA, presumee });
}

/**
 * La prorogation pour enfants qu'un statut écrit lui-même (paramètre `enfants`
 * de la version de la limite), celle de la Banque de France. Voir
 * `_prorogation_du_statut` du Python.
 */
function prorogationDuStatut(carriere, limite, nom, version, p, jour) {
  const aCharge = enfantsACharge(carriere, jour, p.age_a_charge);
  const annees = Math.trunc(Math.max(p.age_a_charge, p.eleves_jusqu_a));
  const seuil = `${String(Number(jour.slice(0, 4)) - annees).padStart(4, "0")}${jour.slice(4)}`;
  const eleves = carriere.naissancesDesEnfants.filter(([, naissance]) => naissance <= seuil).length;
  const ans = Math.max(0, ...p.prorogations
    .filter((q) => aCharge >= q.a_charge && eleves >= (q.eleves ?? 0)).map((q) => q.ans));
  const valeur = mois(Math.min(ans, p.au_plus));
  if (valeur <= 0) {
    return null;
  }
  return recul(RECUL_ENFANTS, nom, version.id, limite / MOIS_PAR_AN,
    (limite + valeur) / MOIS_PAR_AN, false);
}

/** Le recul de droit pour enfants, au jour `jour` où la limite est atteinte. */
function reculsPourEnfants(moteur, carriere, limite, classe, nomDeLaLimite, jour) {
  if (militaire(classe)) {
    return null;
  }
  const propre = FICHES_DU_CODE_DES_PENSIONS.has(nomDeLaLimite)
    ? null : versionAu(moteur, nomDeLaLimite, jour);
  if (propre !== null && propre.parametres.enfants) {
    return prorogationDuStatut(carriere, limite, nomDeLaLimite, propre, propre.parametres.enfants,
      jour);
  }
  const version = versionAu(moteur, FICHE_DES_ENFANTS, jour);
  if (version === null || Object.keys(version.parametres).length === 0) {
    return null;
  }
  const p = version.parametres;
  const groupe = classe === SEDENTAIRE ? SEDENTAIRE : ACTIVE;
  const plafonne = (valeur, plafonds) => {
    const plafond = (plafonds ?? {})[groupe];
    return plafond === undefined || plafond === null
      ? valeur : Math.min(valeur, Math.max(0, mois(plafond) - limite));
  };
  const aCharge = enfantsACharge(carriere, jour, p.age_a_charge);
  const parEnfant = plafonne(mois(Math.min(aCharge, p.enfants_au_plus) * p.par_enfant),
    p.plafond_par_enfant);
  const cinquante = jourDe(carriere, mois(p.age_du_parent));
  const nes = carriere.naissancesDesEnfants.filter(([, naissance]) => naissance <= cinquante).length;
  const parent = nes >= p.enfants_du_parent
    ? plafonne(mois(p.parent_de_trois), p.plafond_du_parent) : 0;
  const [valeur, nom] = parent > parEnfant
    ? [parent, RECUL_PARENT_DE_TROIS] : [parEnfant, RECUL_ENFANTS];
  if (valeur <= 0) {
    return null;
  }
  return recul(nom, FICHE_DES_ENFANTS, version.id, limite / MOIS_PAR_AN,
    (limite + valeur) / MOIS_PAR_AN, false);
}

function prolongationCarriereIncomplete(moteur, carriere, depuis, affiliations, regime, nom, jour) {
  // Lue au jour `jour` où l'agent atteint l'âge `depuis`. La version de la
  // limite qui porte `incomplete_au_dela_de`, celle des industries électriques
  // et gazières, borne la prolongation à la durée du taux maximum moins ce
  // nombre de trimestres.
  const propre = FICHES_DU_CODE_DES_PENSIONS.has(nom) ? null : versionAu(moteur, nom, jour);
  const auDelaDe = propre?.parametres?.incomplete_au_dela_de ?? null;
  let fiche = nom;
  let version = propre;
  if (auDelaDe === null) {
    fiche = FICHE_DE_LA_CARRIERE_INCOMPLETE;
    version = versionAu(moteur, FICHE_DE_LA_CARRIERE_INCOMPLETE, jour);
    if (version === null || !version.parametres.trimestres_au_plus) {
      return null;
    }
  }
  if (regime === null || !moteur.catalogue.contient(regime)) {
    return null;
  }
  const date = carriere.dateDeLAge(depuis / MOIS_PAR_AN);
  const periode = periodeDeLiquidation(moteur.catalogue.obtenir(regime), date);
  if (periode === null || periode === undefined) {
    return null;
  }
  const requis = ouvrirLeDroit.dureeRequise(moteur, periode, carriere.liquideeAu(date))[0];
  const services = carriere.dureeDeServiceAvant(affiliations, date);
  const manque = Math.ceil((requis / 4 - services) * MOIS_PAR_AN - 1e-9);
  const auPlus = auDelaDe !== null ? requis - auDelaDe : version.parametres.trimestres_au_plus;
  const prolongation = Math.min(manque, auPlus * 3);
  if (prolongation <= 0) {
    return null;
  }
  return recul(CARRIERE_INCOMPLETE, fiche, version.id,
    depuis / MOIS_PAR_AN, (depuis + prolongation) / MOIS_PAR_AN, true);
}

/**
 * La prolongation de l'actif ou le maintien du sédentaire, lus au jour `jour`.
 * Une version qui porte `prolongation` (le décret n° 48-1907, article 2) ajoute
 * ce nombre d'années à la limite reculée, sans passer `age_maximal`, aux seuls
 * `regimes` qu'elle nomme, hors des classes `sauf`, quand la limite de l'emploi
 * (`limite`, en mois) est inférieure à `limite_inferieure_a`.
 */
function jusquALaLimite(moteur, carriere, depuis, classe, nomDeLaLimite, jour, limite, regime) {
  let version;
  let cible = null;
  let nom;
  let ficheDuRecul;
  if (classe === SEDENTAIRE) {
    version = versionAu(moteur, FICHE_DU_MAINTIEN, jour);
    const age = version === null ? null : (version.parametres.jusqu_a ?? null);
    cible = age === null ? null : mois(age);
    [nom, ficheDuRecul] = [MAINTIEN, FICHE_DU_MAINTIEN];
  } else {
    version = versionAu(moteur, FICHE_DE_L_ACTIF, jour);
    const p = version === null ? {} : version.parametres;
    if (p.prolongation !== undefined && p.prolongation !== null) {
      if (!(p.regimes ?? []).includes(regime) || (p.sauf ?? []).includes(classe)
          || limite >= mois(p.limite_inferieure_a)) {
        return null;
      }
      cible = Math.min(depuis + mois(p.prolongation), mois(p.age_maximal));
    } else if (p.jusqu_a !== SEDENTAIRE) {
      return null;
    } else {
      const lue = limiteDe(moteur, carriere, nomDeLaLimite, SEDENTAIRE);
      cible = lue === null ? null : lue[0];
    }
    [nom, ficheDuRecul] = [PROLONGATION_ACTIVE, FICHE_DE_L_ACTIF];
  }
  if (cible === null || cible <= depuis) {
    return null;
  }
  return recul(nom, ficheDuRecul, version.id, depuis / MOIS_PAR_AN, cible / MOIS_PAR_AN, true);
}

/**
 * Les groupes d'emplois à limite d'âge de la carrière (`groupeDe`), dans l'ordre
 * où finissent leurs services ; aucun d'une carrière sans départ. L'armée fait
 * un groupe à part quand un emploi civil la suit : elle radie d'abord le sien.
 */
function groupesALimite(moteur, carriere) {
  const fins = new Map();
  const finDe = (groupe, fin) => fins.set(groupe, Math.max(fins.get(groupe) ?? 0, fin));
  if (carriere.age_liquidation === null || carriere.age_liquidation === undefined) {
    return [];
  }
  for (const ligne of carriere.lignes) {
    if (!ligne.cotise || ligne.annee > carriere.anneeLiquidation) {
      continue;
    }
    for (const tranche of carriere.tranchesDeLaLigne(ligne)) {
      const emploi = emploiDeLaLigne(moteur, carriere,
        { affiliation: tranche.statut, annee: tranche.annee });
      if (emploi !== null) {
        finDe(groupeDe(emploi[0]), finDeLaTranche(tranche).rang);
        if (emploi[0] === FICHE_DES_MILITAIRES) {
          finDe(FICHE_DES_MILITAIRES, finDeLaTranche(tranche).rang);
        }
      }
    }
  }
  if (fins.get(FICHE_DES_MILITAIRES) === fins.get(FICHE_DE_LA_LIMITE)) {
    fins.delete(FICHE_DES_MILITAIRES);
  }
  return [...fins.keys()].sort((a, b) => fins.get(a) - fins.get(b));
}

/**
 * Un autre métier prend-il la suite de l'emploi à sa limite d'âge, `fin` étant
 * le mois où ses services cessent ? Commencé le mois où elle tombe, il laisse
 * l'agent radié par elle. Un relevé ne dit pas le mois du changement : l'agent
 * qui y change de métier l'année de sa limite en est présumé radié.
 */
export function suiviALaLimite(carriere, fin, limite) {
  if (fin.rang >= carriere.dateLiquidation.rang) {
    return false;
  }
  const atteinte = carriere.moisDeLAnniversaire(limite);
  return fin.rang === atteinte.rang
    || (carriere.auReleve && fin.mois === 1 && fin.annee === atteinte.annee
      && carriere.lignes.some((ligne) => ligne.cotise && ligne.annee === fin.annee));
}

/**
 * Le dernier emploi de ce groupe (`groupesALimite`), les services du groupe, tranche par
 * tranche, sa limite d'âge, et le mois où l'agent l'atteint ; `null` sans emploi ou
 * sans limite. `fin` est le mois où ses services s'arrêtent : le départ déclaré, le
 * début du métier suivant, ou sa radiation à la limite (`suiviALaLimite`).
 */
function dernierEmploi(moteur, carriere, groupe) {
  if (carriere.age_liquidation === null || carriere.age_liquidation === undefined) {
    return null;
  }
  const services = carriere.tranchesDeService((affiliation, annee) => {
    const emploi = emploiDeLaLigne(moteur, carriere, { affiliation, annee });
    return emploi !== null && (emploi[0] === groupe || groupeDe(emploi[0]) === groupe);
  }, carriere.anneeLiquidation).map((tranche) => ({ ...tranche, affiliation: tranche.statut }));
  const derniere = services.at(-1);
  if (derniere === undefined) {
    return null;
  }
  const emploi = emploiDeLaLigne(moteur, carriere, derniere);
  const [nom] = emploi;
  const [classe, lue] = classeEtLimite(moteur, carriere, emploi);
  if (lue === null) {
    return null;
  }
  const [limite, version, jourLimite] = lue;
  const atteinte = carriere.dateDeLAge(limite / MOIS_PAR_AN);
  const cessation = finDeLaTranche(derniere);
  return {
    services,
    derniere,
    nom,
    classe,
    fin: suiviALaLimite(carriere, cessation, limite / MOIS_PAR_AN) ? atteinte : cessation,
    limite,
    version,
    jourLimite,
    atteinte,
  };
}

/**
 * Les services d'un emploi (`dernierEmploi`) : ceux du code des pensions
 * ensemble, ceux de la même fiche pour les autres.
 */
function servicesDeLEmploi(moteur, carriere, { services, nom }) {
  const memes = memesEmplois(nom);
  return services.filter((tranche) => memes.has(emploiDeLaLigne(moteur, carriere, tranche)[0]));
}

/**
 * Les régimes dont la limite d'âge de cet emploi ouvre la pension. La pension
 * militaire et la pension civile sont deux pensions (L. 77 du code des
 * pensions) : la limite d'âge de l'une n'ouvre pas l'autre. La `cle` du droit
 * (`droitAPension`) dit laquelle est celle de l'État ; celle que l'armée sert à
 * part, sous son code, est toujours militaire.
 */
function regimesDeLEmploi(moteur, carriere, emploi) {
  const codeDesPensions = FICHES_DU_CODE_DES_PENSIONS.has(emploi.nom);
  const regimes = new Set();
  for (const tranche of servicesDeLEmploi(moteur, carriere, emploi)) {
    if (militaire(emploi.classe) !== militaire(emploiDeLaLigne(moteur, carriere, tranche)[1])) {
      continue;
    }
    for (const code of regimesDeLaLigne(moteur, carriere, tranche)) {
      if (code === PENSION_MILITAIRE ? militaire(emploi.classe)
        : REGIMES_RADIES.has(code) || !codeDesPensions) {
        regimes.add(code);
      }
    }
  }
  const pension = droitAPension(
    moteur, "fonction_publique_etat", carriere, carriere.anneeLiquidation);
  if (militaire(emploi.classe) !== (pension?.cle === "militaires")) {
    regimes.delete("fonction_publique_etat");
  }
  return regimes;
}

/**
 * Le dernier emploi public du fonctionnaire civil ou de l'ouvrier de l'État,
 * quand il en atteint la limite d'âge ; `null` à qui cesse ses services avant
 * elle et au militaire (`ouvrir.droitMilitaire`).
 */
export function emploiALaLimite(moteur, carriere) {
  const emploi = dernierEmploi(moteur, carriere, FICHE_DE_LA_LIMITE);
  return emploi !== null && !militaire(emploi.classe)
    && emploi.atteinte.rang <= emploi.fin.rang ? emploi : null;
}

/**
 * L'âge où la limite d'âge de son dernier emploi public ouvre à l'agent sa
 * pension de ce régime (`emploiALaLimite`) ; `null` sinon.
 *
 * La pension se liquide « Par atteinte de la limite d'âge » (L. 24, I, 6° du
 * code des pensions, au 1° avant le 1er septembre 2023 ; décret n° 2003-1306,
 * article 25, I, 5° ; décret n° 2004-1056, article 21, I, 5°), quels que soient
 * les services actifs ; l'agent prolongé qui part ensuite est encore admis à la
 * retraite « par limite d'âge » (décret n° 2009-1744, article 6).
 */
export function ouvertureALaLimite(moteur, carriere, regime) {
  const emploi = emploiALaLimite(moteur, carriere);
  return emploi !== null && regimesDeLEmploi(moteur, carriere, emploi).has(regime)
    ? emploi.limite / MOIS_PAR_AN : null;
}

/**
 * Le grade que l'agent détient en quittant ce régime : sa limite d'âge en années,
 * qu'il l'atteigne en service ou non, et `corps` : « classe » quand l'emploi est de
 * la catégorie active, « quitte » quand un emploi sédentaire a suivi l'emploi classé
 * d'un autre corps, « garde » quand rien ne dit qu'il en ait changé. Le même corps se
 * présume dans la même caisse, l'État ou la CNRACL, hors la police, la surveillance
 * pénitentiaire et le contrôle aérien, qui n'ont pas d'emploi sédentaire. `null` au
 * militaire et à qui n'a pas servi dans ce régime.
 */
export function gradeDetenu(moteur, carriere, regime) {
  const emploi = dernierEmploi(moteur, carriere, FICHE_DE_LA_LIMITE);
  if (emploi === null || militaire(emploi.classe)
      || !regimesDeLEmploi(moteur, carriere, emploi).has(regime)) {
    return null;
  }
  const limite = emploi.limite / MOIS_PAR_AN;
  if (emploi.classe !== SEDENTAIRE) {
    return { limite, corps: "classe" };
  }
  const classe = emploi.services.findLast((tranche) => {
    const [, sienne] = emploiDeLaLigne(moteur, carriere, tranche);
    return sienne !== SEDENTAIRE && !militaire(sienne);
  });
  const caisse = (ligne) => regimesDeLaLigne(moteur, carriere, ligne)
    .find((code) => REGIMES_RADIES.has(code));
  const quitte = classe !== undefined
    && (emploiDeLaLigne(moteur, carriere, classe)[1] !== ACTIVE
      || caisse(classe) !== caisse(emploi.derniere));
  return { limite, corps: quitte ? "quitte" : "garde" };
}

/**
 * La radiation du militaire par la limite d'âge de son dernier grade ; `null`
 * de qui n'a pas servi. Elle ne lit aucune durée d'assurance :
 * `ouvrir.dureeRequise` peut la demander, là où celle du fonctionnaire, que
 * prolonge sa carrière incomplète, la redemanderait sans fin.
 */
export function radiationDuMilitaire(moteur, carriere) {
  return radiationDuGroupe(moteur, carriere, FICHE_DES_MILITAIRES);
}

/** La radiation du dernier emploi de ce groupe ; `null` quand il finit avant sa limite. */
function radiationDuGroupe(moteur, carriere, groupe) {
  const emploi = dernierEmploi(moteur, carriere, groupe);
  return emploi === null ? null : radiationDe(moteur, carriere, emploi);
}

/**
 * La carrière dont chaque emploi s'arrête à sa radiation, et ces radiations, une
 * au plus par groupe (`groupeDe`), dans l'ordre où finissent leurs services : un
 * contrat pris après la radiation du fonctionnaire a la sienne. Chacune se lit sur
 * la carrière que les précédentes ont arrêtée, dont la durée peut prolonger
 * l'emploi, et se relit tant qu'elle retire des services : l'emploi pris après sa
 * propre limite s'efface, et celui d'avant s'arrête à la sienne.
 */
function radierEnChaine(moteur, carriere) {
  let arretee = carriere;
  const lues = [];
  for (const groupe of groupesALimite(moteur, carriere)) {
    let radiee = radiationDuGroupe(moteur, arretee, groupe);
    while (radiee !== null && radiee.forcee) {
      const coupee = arreter(moteur, arretee, radiee);
      if (coupee === arretee) {
        break;
      }
      arretee = coupee;
      radiee = radiationDuGroupe(moteur, arretee, groupe);
    }
    if (radiee !== null) {
      lues.push(radiee);
    }
  }
  // « Chaque assuré indique la date à compter de laquelle il désire entrer en
  // jouissance de sa pension » (R. 351-37 du code de la sécurité sociale) : la fin
  // du contrat la dit pour qui s'arrête là, le départ déclaré pour qui garde ou
  // prend un autre métier, sur la carrière que chaque radiation a arrêtée.
  const datees = lues.map((radiee) => (radiee.fiche === FICHE_DES_CONTRACTUELS
    && travailleEncore(moteur, arretee, radiee) ? { ...radiee, regimes: new Set() } : radiee));
  return { carriere: arretee, radiations: datees };
}

/** Les radiations par limite d'âge de `carriere` (`radierEnChaine`). */
export function radiations(moteur, carriere) {
  return radierEnChaine(moteur, carriere).radiations;
}

/**
 * La radiation des cadres par limite d'âge de `carriere` : la première qui
 * précède le départ déclaré, ou celle du dernier emploi qui atteint sa limite ;
 * `null` quand aucun ne l'atteint. Voir `radiation` du Python.
 */
export function radiation(moteur, carriere) {
  const lues = radiations(moteur, carriere);
  return lues.find(({ forcee }) => forcee) ?? lues.at(-1) ?? null;
}

/** L'assuré exerce-t-il encore après `date` un autre emploi que celui de cette fiche ? */
function travailleEncore(moteur, carriere, { fiche: nom, date }) {
  const memes = memesEmplois(nom);
  const fin = carriere.finDeService((affiliation, annee) => {
    const autre = emploiDeLaLigne(moteur, carriere, { affiliation, annee });
    return autre === null || !memes.has(autre[0]);
  }, carriere.anneeLiquidation);
  return fin !== null && fin.rang > date.rang;
}

/** La radiation d'un emploi par sa limite d'âge ; `null` quand il finit avant elle. */
function radiationDe(moteur, carriere, emploi) {
  const { derniere, nom, classe, fin, limite, version, jourLimite, atteinte } = emploi;
  const declare = carriere.dateLiquidation;
  // Des services qui s'arrêtent au 31 décembre de l'année où l'agent atteint
  // sa limite finissent par elle : la radiation du 1er janvier reste, comme
  // dans la carrière que `radier` arrête à ce jour (balayage, action 194).
  const declaree = derniere.annee >= declare.annee && fin.rang >= declare.rang;
  if (declaree ? atteinte.rang >= fin.rang : atteinte.rang > fin.rang) {
    return null;
  }
  // Le jour où l'agent atteint cet âge, jamais avant celui où il atteint sa
  // limite, qu'une version a pu créer après son anniversaire.
  const au = (enMois) => {
    const jour = jourDe(carriere, enMois);
    return jour > jourLimite ? jour : jourLimite;
  };
  const codeDesPensions = FICHES_DU_CODE_DES_PENSIONS.has(nom);
  const services = servicesDeLEmploi(moteur, carriere, emploi);
  let candidats = [];
  // Une limite « sans possibilité de report » (L. 556-10 CGFP, l'ingénieur du
  // contrôle de la navigation aérienne) : ni recul ni prolongation.
  const deSaLimite = fiche(moteur, nom).versions.find((v) => v.id === version);
  const sansReport = (deSaLimite?.parametres.sans_report ?? []).includes(classe);
  if (!militaire(classe) && !sansReport) {
    let civiles;
    let regime;
    if (nom === FICHE_DES_CONTRACTUELS) {
      civiles = new Set(carriere.lignes.filter((ligne) => ligne.cotise)
        .map((ligne) => ligne.affiliation));
      regime = REGIME_DU_CONTRACTUEL;
    } else {
      civiles = new Set(services
        .filter((tranche) => !militaire(emploiDeLaLigne(moteur, carriere, tranche)[1]))
        .map((tranche) => tranche.affiliation));
      const propre = (code) => (codeDesPensions ? REGIMES_RADIES.has(code) : code in FICHE_DU_REGIME);
      regime = [...regimesDeLaLigne(moteur, carriere, derniere)].sort().find(propre) ?? null;
    }
    let atteint = limite;
    const enfants = exceptions(moteur, nom, au(atteint)).has(ENFANTS)
      ? reculsPourEnfants(moteur, carriere, atteint, classe, nom, au(atteint)) : null;
    if (enfants !== null) {
      candidats.push(enfants);
      atteint = mois(enfants.jusqu_a);
    }
    // Sans cumul (Banque de France, article 242-1), la prolongation part de
    // la limite, et seule la plus longue des deux exceptions reste.
    const deLaLimite = codeDesPensions ? null : versionAu(moteur, nom, jourLimite);
    const sansCumul = Boolean(deLaLimite && deLaLimite.parametres.sans_cumul);
    const depuis = sansCumul ? limite : atteint;
    let incomplete = exceptions(moteur, nom, au(depuis)).has(INCOMPLETE)
      ? prolongationCarriereIncomplete(moteur, carriere, depuis, civiles, regime, nom, au(depuis))
      : null;
    if (incomplete !== null && sansCumul && enfants !== null) {
      if (incomplete.jusqu_a > enfants.jusqu_a) {
        candidats = candidats.filter((r) => r !== enfants);
      } else {
        incomplete = null;
      }
    }
    if (incomplete !== null) {
      candidats.push(incomplete);
      atteint = mois(incomplete.jusqu_a);
    }
    const ouvertes = exceptions(moteur, nom, au(atteint));
    const prolongee = ouvertes.has(classe === SEDENTAIRE ? JUSQU_A_70_ANS : ACTIF_JUSQU_AUX_SEDENTAIRES)
      ? jusquALaLimite(moteur, carriere, atteint, classe, nom, au(atteint), limite, regime) : null;
    if (prolongee !== null) {
      candidats.push(prolongee);
      atteint = mois(prolongee.jusqu_a);
    }
    // Le maintien dans l'intérêt du service du mineur (décret n° 54-51,
    // article 3), sans borne : présumé accordé jusqu'au départ saisi, il ne
    // laisse jamais la limite radier.
    if (exceptions(moteur, nom, au(atteint)).has(INTERET_DU_SERVICE)) {
      const jusquAuDepart = mois(carriere.ageAu(declare));
      if (jusquAuDepart > atteint) {
        candidats.push(recul(MAINTIEN_DANS_L_INTERET_DU_SERVICE, nom,
          versionAu(moteur, nom, au(atteint)).id, atteint / MOIS_PAR_AN,
          jusquAuDepart / MOIS_PAR_AN, true));
        atteint = jusquAuDepart;
      }
    }
    const plafond = exceptions(moteur, nom, au(atteint)).has(PLAFOND)
      ? versionAu(moteur, FICHE_DU_PLAFOND, au(atteint)) : null;
    const maximum = plafond === null ? null : (plafond.parametres.age_maximal ?? null);
    if (maximum !== null) {
      const plafonne = Math.max(mois(maximum), limite);
      candidats = candidats
        .filter((r) => mois(r.depuis) < plafonne)
        .map((r) => recul(r.nom, r.fiche, r.version, r.depuis,
          Math.min(r.jusqu_a, plafonne / MOIS_PAR_AN), r.presumee));
    }
  }
  const ouverte = Math.max(limite, ...candidats.map((r) => mois(r.jusqu_a)));
  const auPlusTard = carriere.dateDeLAge(ouverte / MOIS_PAR_AN);
  const date = fin.rang < auPlusTard.rang ? fin : auPlusTard;
  const age = carriere.ageAu(date);
  const reculs = candidats
    .filter((r) => carriere.dateDeLAge(r.depuis).rang < date.rang)
    .map((r) => recul(r.nom, r.fiche, r.version, r.depuis, Math.min(r.jusqu_a, age), r.presumee));
  return Object.freeze({
    date,
    age,
    limite: limite / MOIS_PAR_AN,
    classe,
    affiliation: derniere.affiliation,
    version,
    regimes: regimesDeLEmploi(moteur, carriere, emploi),
    reculs,
    presumees: reculs.filter((r) => r.presumee),
    forcee: auPlusTard.rang <= fin.rang && auPlusTard.rang < declare.rang,
    fiche: nom,
  });
}

/**
 * La carrière dont les services de chaque emploi radié s'arrêtent à sa
 * radiation par limite d'âge, quand elle précède leur fin déclarée ; rendue
 * telle quelle sinon.
 */
export function radier(moteur, carriere) {
  return radierEnChaine(moteur, carriere).carriere;
}

/**
 * La carrière sans les services d'un emploi après sa radiation. Les années
 * d'après n'ont plus de ligne de cet emploi ; celle de la radiation n'en garde
 * que les mois servis, leur traitement et leurs trimestres (`ligneArretee`).
 */
function arreter(moteur, carriere, radiee) {
  const derniere = radiee.date.annee - (radiee.date.mois === 1 ? 1 : 0);
  const memes = memesEmplois(radiee.fiche);
  const deLEmploi = (affiliation, annee) => {
    const emploi = emploiDeLaLigne(moteur, carriere, { affiliation, annee });
    return emploi !== null && memes.has(emploi[0]);
  };
  const arretee = (ligne) => {
    if (!ligne.cotise || !deLEmploi(ligne.affiliation, ligne.annee)) {
      return [ligne];
    }
    const tranches = carriere.tranchesDeLaLigne(ligne);
    const servies = tranches.map((tranche) => ({ ...tranche, mois: Math.min(tranche.mois,
      radiee.date.rang - new DateMois(tranche.annee, tranche.debut).rang) }))
      .filter(({ mois }) => mois > 0);
    const mois = (suite) => suite.reduce((somme, tranche) => somme + tranche.mois, 0);
    if (mois(servies) === mois(tranches)) {
      return [ligne];
    }
    return servies.length === 0 ? [] : [ligneArretee(moteur.macro, ligne,
      servies.map(({ statut, debut, mois: nombre }) => [statut, debut, nombre]))];
  };
  const lignes = carriere.lignes.filter((ligne) => ligne.annee <= derniere
    || !deLEmploi(ligne.affiliation, ligne.annee)).flatMap(arretee);
  return lignes.length === carriere.lignes.length
    && lignes.every((ligne, rang) => ligne === carriere.lignes[rang])
    ? carriere : carriere.avecLignes(lignes);
}
