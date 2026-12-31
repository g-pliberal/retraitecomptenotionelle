/**
 * L'invalidité et l'inaptitude (docs/architecture.md, § 11) : ce que les
 * étapes du droit lisent des fiches du domaine, que `Invalidites` prépare.
 *
 * L'assuré reconnu inapte au travail — et l'ex-invalide, dont la
 * pension de vieillesse est celle « allouée en cas d'inaptitude au travail »
 * (L. 341-15) — a le taux plein quelle que soit sa durée, dans les régimes de
 * la fiche `inaptitude_au_travail`, à l'âge que la version dit. La pension
 * d'invalidité prend fin à cet âge, et la pension de vieillesse la remplace
 * d'office au premier jour du mois qui suit (fiche
 * `pension_d_invalidite_substituee`) ; l'invalide qui travaille la garde
 * jusqu'à sa demande, au plus tard à l'âge du taux plein automatique, le
 * demandeur d'emploi indemnisé six mois de plus. L'assuré qui a cotisé en
 * situation de handicap la durée de la fiche `retraite_anticipee_handicap`, ou
 * de celle des régimes spéciaux, part dès cinquante-cinq ans, au taux plein, sa
 * pension majorée ; le fonctionnaire handicapé n'a pas de coefficient de
 * minoration. Voir le Python.
 */

import { premierJanvier } from "../axes.js";
import { DateMois, enMois, premierMoisDepuis } from "../calendrier.js";
import { finDeLaTranche } from "../carriere.js";
import { formatFixe } from "../format.js";
import { MinimumGaranti } from "../regimes.js";
import { Fiabilite } from "../serie.js";
import {
  ageDuTauxPleinDeLAssure, ageLegalDeLAssure, dateDEffet, ligneCotisee,
} from "./commun.js";
import {
  REGIMES_ALIGNES, dernierEmploiPublic, droitAPension, luraApplicable, mortEnService, regimesRoutes,
} from "./coordonner.js";
import * as liquider from "./liquider.js";

/** L'âge d'une version qui le lit à la génération : celui de L. 161-17-2. */
export const AGE_LEGAL_PAR_GENERATION = "age_legal_par_generation";

/**
 * L'âge de l'allocation de solidarité aux personnes âgées de droit commun :
 * celui de `MinimumVieillesse.AGE_OUVERTURE`, recopié pour que ce module
 * n'importe pas les tables du scénario 1.
 */
export const AGE_DE_L_ASPA = 65.0;

/** Le régime dont l'Agirc-Arrco et l'Ircantec suivent le taux plein. */
export const REGIME_DES_SALARIES = "regime_general";

/** Ce que devient la pension d'invalidité de qui travaille à l'âge. */
export const MAINTIEN_JUSQU_A_LA_DEMANDE = "maintien_jusqu_a_la_demande";
export const OPPOSITION = "opposition";

/** Pourquoi la substitution ne se fait pas à l'âge. */
export const ACTIVITE = "activite";
export const CHOMAGE = "chomage";

/** Un âge qu'une version écrit : un nombre, ou l'âge légal de l'assuré. */
export function ageDeLaFiche(moteur, carriere, valeur) {
  if (valeur === AGE_LEGAL_PAR_GENERATION) {
    const lu = ageLegalDeLAssure(moteur, carriere);
    return lu !== null ? lu[0] : 60.0;
  }
  return Number(valeur);
}

/**
 * L'assuré est-il inapte au sens de L. 351-8, 2° ? Reconnu inapte, ex-invalide,
 * ou, quand la `version` de la fiche `inaptitude_au_travail` le dit, dont
 * l'incapacité permanente atteint son taux à la date d'effet. Voir
 * `reconnu_inapte` du Python.
 */
export function reconnuInapte(carriere, version = null) {
  return carriere.inaptitude || carriere.pensionDInvalidite !== null
    || incapaciteReconnue(carriere, version, "incapacite_permanente");
}

/**
 * L'incapacité permanente que la carrière déclare atteint-elle le taux que
 * `version` exige sous `cle`, et la date d'effet la trouve-t-elle reconnue ?
 * Voir `incapacite_reconnue` du Python.
 */
export function incapaciteReconnue(carriere, version, cle) {
  const incapacite = carriere.incapacitePermanente;
  if (version === null || version === undefined || incapacite === null
      || carriere.age_liquidation === null || carriere.age_liquidation === undefined) {
    return false;
  }
  const exige = version.parametres[cle];
  return exige !== undefined && exige !== null && incapacite.taux >= Number(exige)
    && incapacite.debut.rang <= carriere.dateLiquidation.rang;
}

/**
 * L'assuré est-il pensionné comme invalide par ce régime à la veille de sa retraite ? L'emploi
 * que l'invalidité interrompt, le premier de ses affiliations, y menait, et l'assuré n'a pas
 * travaillé depuis : la pension « est supprimé[e] ou suspendu[e] en cas de reprise d'une
 * activité professionnelle » (code de la sécurité sociale, R. 723-55, puis R. 723-56 et
 * R. 653-22, pour l'avocat). La ligne de l'année où elle commence couvre l'année entière :
 * elle ne dit cette reprise que si elle mène au départ. `professions`, les seules
 * affiliations dont la reprise l'arrête : « toute profession de santé », pour le médecin
 * (règlement du régime invalidité-décès de la CARMF, article 2) ; `null`, toutes.
 */
export function invalideDuRegime(moteur, regime, carriere, professions = null) {
  const pension = carriere.pensionDInvalidite;
  const travaille = (ligne) => (professions === null || professions.includes(ligne.affiliation))
    && ligneCotisee(moteur, carriere, ligne)
    && carriere.tranchesDeLaLigne(ligne).map(finDeLaTranche).some((fin) => (
      ligne.annee > pension.debut.annee
      || (fin.rang > pension.debut.rang && fin.rang >= carriere.dateLiquidation.rang)));
  return pension !== null
    && regimesRoutes(moteur, pension.affiliations.slice(0, 1)).has(regime)
    && !carriere.lignes.some(travaille);
}

/**
 * L'âge auquel ce régime ouvre le droit à l'inapte, au taux plein, pour une
 * pension qui prend effet à la date de liquidation de `carriere` ; `null`
 * quand l'assuré n'est pas inapte, que le régime n'applique pas la fiche ou
 * que la carrière n'a pas de départ.
 */
export function ageDInaptitude(moteur, regime, carriere) {
  if (!moteur.invalidites.regimes("inaptitude").has(regime)) {
    return null;
  }
  const date = dateDEffet(carriere);
  const version = date === null ? null : moteur.invalidites.version("inaptitude", date);
  if (version === null) {
    return null;
  }
  // Le régime que `inapte_declare_seul_depuis` nomme ne sert que l'inapte
  // reconnu, et depuis sa date : la CNAVPL, « Reconnus inaptes au travail dans
  // les conditions prévues à l'article L. 643-5 » (L. 643-4, 2°, a), depuis le
  // 1er janvier 2004 ; ni l'ex-invalide ni l'incapacité permanente, que
  // L. 643-4 ne nomme pas. L'avocat est dispensé de réduction par son
  // « incapacité physique d'exercer [sa] profession » (L. 723-10-2, 2°) :
  // l'invalide de sa caisse l'a (`invalide_du_regime_inapte`).
  const depuis = (version.parametres.inapte_declare_seul_depuis ?? {})[regime];
  if (depuis !== undefined) {
    const invalide = (version.parametres.invalide_du_regime_inapte ?? []).includes(regime)
      && invalideDuRegime(moteur, regime, carriere);
    if (date < String(depuis) || !(carriere.inaptitude || invalide)) {
      return null;
    }
  } else if (!reconnuInapte(carriere, version)) {
    return ageDuPresume(moteur, carriere, version, regime, date);
  }
  return ageDeLaFiche(moteur, carriere, version.parametres.age);
}

/**
 * Le maître de l'enseignement privé dont le contrat est résilié pour
 * invalidité est-il présumé inapte par ce régime, pour une pension qui prend
 * effet le jour `date` (AAAA-MM-JJ) ? « Lorsqu'un assuré est titulaire d'un
 * avantage temporaire versé pour cause d'invalidité, il y a lieu de
 * considérer les conditions d'inaptitude remplies de plein droit sans nouvel
 * examen médical » (lettre ministérielle du 29 avril 2013 ; circulaire Cnav
 * n° 2025-9, point 3.2). Lecture déclarée (lot du 4 décembre, Q23) : la
 * pension qui prend effet après la lettre (`inapte_presume.depuis`), du maître
 * radié depuis les faits générateurs de l'avantage pour invalidité,
 * le 1er septembre 2005 (R. 914-133 ; `radie_depuis`).
 */
export function inaptePresume(carriere, version, regime, date) {
  const presomption = (version?.parametres?.inapte_presume ?? {})[regime];
  const radiation = carriere.radiationPourInvalidite;
  if (presomption === undefined || date === null || date < String(presomption.depuis)
      || radiation === null || radiation === undefined) {
    return false;
  }
  const statuts = new Set(presomption.statuts);
  const radiee = `${String(radiation.date.annee).padStart(4, "0")}-`
    + `${String(radiation.date.mois).padStart(2, "0")}-01`;
  // L'emploi que la radiation clôt, le premier de ses affiliations, est celui
  // du maître : le maître devenu fonctionnaire n'est pas présumé.
  return radiee >= String(presomption.radie_depuis)
    && statuts.has(radiation.affiliations[0]);
}

/**
 * L'âge où ce régime sert le taux plein à l'inapte présumé (`inaptePresume`),
 * ou null : celui de la fiche, au plus tôt au premier mois de la présomption,
 * quand l'âge légal est passé avant la lettre.
 */
export function ageDuPresume(moteur, carriere, version, regime, date) {
  if (!inaptePresume(carriere, version, regime, date)) {
    return null;
  }
  const premier = premierMoisDepuis(String(version.parametres.inapte_presume[regime].depuis));
  return Math.max(ageDeLaFiche(moteur, carriere, version.parametres.age),
    carriere.ageAu(premier));
}

/** Le taux plein que ce régime sert à l'inapte, quelle que soit sa durée. */
export function tauxPleinDeLInapte(moteur, regime, carriere, ageLiquidation) {
  const age = ageDInaptitude(moteur, regime, carriere);
  return age !== null && ageLiquidation + 1e-9 >= age;
}

/**
 * L'âge où l'allocation de solidarité aux personnes âgées s'ouvre à cet
 * assuré : soixante-cinq ans, abaissé pour l'inapte et l'ex-invalide à l'âge
 * de la version (R. 815-1 ; paramètre `age_aspa` de la fiche
 * `inaptitude_au_travail`, à la date de liquidation). Voir `age_de_l_aspa`
 * du Python.
 */
export function ageDeLAspa(moteur, carriere) {
  const date = dateDEffet(carriere);
  const version = date === null ? null : moteur.invalidites.version("inaptitude", date);
  if (!reconnuInapte(carriere, version)) {
    return AGE_DE_L_ASPA;
  }
  const valeur = version === null ? undefined : version.parametres.age_aspa;
  if (valeur === undefined || valeur === null) {
    return AGE_DE_L_ASPA;
  }
  return Math.min(AGE_DE_L_ASPA, ageDeLaFiche(moteur, carriere, valeur));
}

/**
 * La radiation des cadres pour invalidité qui liquide la pension de ce régime :
 * celle de la carrière, quand le régime est l'un des trois du code des
 * pensions que la fiche `retraite_pour_invalidite_fonction_publique` nomme ;
 * `null` sinon.
 */
export function radiationDuRegime(moteur, regime, carriere) {
  const radiation = carriere.radiationPourInvalidite;
  if (radiation === null || !moteur.invalidites.regimes("fonction_publique").has(regime)) {
    return null;
  }
  return radiation;
}

/**
 * La version de la fiche `retraite_pour_invalidite_fonction_publique` qui
 * s'applique à la pension de ce régime liquidée à la date de `carriere`, quand
 * elle l'est pour invalidité ; `null` sinon.
 */
export function retraitePourInvalidite(moteur, regime, carriere) {
  if (radiationDuRegime(moteur, regime, carriere) === null) {
    return null;
  }
  const date = dateDEffet(carriere);
  return date === null ? null : moteur.invalidites.version("fonction_publique", date);
}

/** L'indice majoré qui borne la part du traitement que la rente compte entière. */
export const INDICE_DE_LA_RENTE = 681;

/**
 * La rente viagère d'invalidité de L. 28 : le taux d'invalidité du traitement jusqu'au
 * seuil, du tiers de ce qui le dépasse, et de rien au-delà du plafond.
 */
export function renteViagereDInvalidite(traitement, taux, seuil, plafond) {
  const compte = Math.min(traitement, seuil)
    + Math.max(0.0, Math.min(traitement, plafond) - seuil) / 3.0;
  return taux * compte;
}

/**
 * La pension du fonctionnaire radié pour invalidité, rente comprise, et ce que
 * le détail en dit : `[montant, detail]`. Voir `pension_du_fonctionnaire_invalide`
 * du Python.
 */
export function pensionDuFonctionnaireInvalide(moteur, carriere, version, pension, traitement,
  annee) {
  const parametres = version.parametres;
  const radiation = carriere.radiationPourInvalidite;
  const taux = (radiation.taux ?? 0.0) / 100.0;
  const details = [];
  let servie = pension;
  const plancher = Number(parametres.plancher_part_du_traitement ?? 0.0) * traitement;
  if (taux + 1e-9 >= Number(parametres.plancher_taux_invalidite ?? 1.0) && servie < plancher) {
    servie = plancher;
    details.push(`portée à ${formatFixe(plancher, 2, true)} €, la moitié du traitement (L. 30)`);
  }
  let rente = 0.0;
  if (radiation.imputable && taux > 0) {
    const valeur = moteur.minimumGaranti.valeurDUnIndice(INDICE_DE_LA_RENTE, annee,
      carriere.moisLiquidation);
    const seuil = valeur !== null ? valeur[0] : traitement;
    // Rien ne compte au-delà de « dix fois ce traitement brut », celui de l'indice 100, dont le
    // seuil est le triple, avant 2004 (LEGIARTI000006362743) ; de « dix fois ce montant brut »,
    // le seuil même, depuis (LEGIARTI000006362745).
    const unite = annee < MinimumGaranti.ANNEE_GEL ? seuil / 3.0 : seuil;
    rente = renteViagereDInvalidite(traitement, taux, seuil, 10.0 * unite);
  }
  const total = servie + rente;
  if (parametres.plafond_total && traitement > 0 && total > traitement) {
    const reduction = traitement / total;
    servie *= reduction;
    rente *= reduction;
    details.push("réduite au traitement (L. 30 ter)");
  }
  if (rente > 0) {
    details.push(`rente viagère d'invalidité de ${formatFixe(rente, 2, true)} € à `
      + `${formatTaux(radiation.taux)} % (L. 28)`);
  }
  return [servie + rente, details.join(" ; ")];
}

/**
 * La pension garantie au militaire mort en activité, dont ses ayants cause ont au moins la moitié
 * (L. 48 et L. 35 du code des pensions) : `plancher_part_du_traitement` de sa solde. Zéro à qui
 * L. 6 ne vise pas (`garantie_du_militaire_mort`), ni par ses années de services, ni, sans elles,
 * par son statut.
 */
export function pensionGarantieDuMilitaireMort(moteur, regime, carriere, solde) {
  if (!moteur.invalidites.regimes("fonction_publique").has(regime)
      || !mortEnService(moteur, regime, carriere)) {
    return 0.0;
  }
  const date = dateDEffet(carriere);
  const { garantie_du_militaire_mort: vises, plancher_part_du_traitement: part } = moteur
    .invalidites.version("fonction_publique", date).parametres;
  const depuis = vises?.statuts_sans_duree[
    dernierEmploiPublic(moteur, regime, carriere).statut];
  if (depuis === undefined) {
    return 0.0;
  }
  const lue = carriere.auMoisDuDeces;
  const servies = () => droitAPension(moteur, regime, lue, lue.anneeLiquidation).servies;
  return date >= depuis || servies() + 1e-9 >= vises.annees ? Number(part) * solde : 0.0;
}

/** Un taux d'invalidité comme Python l'écrit avec `:g` : 70, 62.5. */
function formatTaux(taux) {
  return String(Number(taux));
}

/**
 * La pension de vieillesse qui remplace la pension d'invalidité : `{date,
 * version, maintien}`, le mois où elle commence, la version qui la date, et
 * pourquoi ce n'est pas à l'âge (`activite`, `chomage`), `null` sinon.
 */
export class Substitution {
  constructor(date, version, maintien = null) {
    this.date = date;
    this.version = version;
    this.maintien = maintien;
    Object.freeze(this);
  }
}

/**
 * Le mois où la pension de vieillesse de l'ex-invalide commence, pour la
 * carrière et son départ déclaré ; `null` sans pension d'invalidité, ou quand
 * l'invalidité est née après l'âge de la substitution. Voir `substitution`
 * du Python.
 */
export function substitution(moteur, carriere) {
  const pension = carriere.pensionDInvalidite;
  if (pension === null || carriere.age_liquidation === null
      || carriere.age_liquidation === undefined) {
    return null;
  }
  const preparee = moteur.invalidites.fiches()[moteur.invalidites.constructor.FICHES.substitution];
  if (preparee === undefined) {
    return null;
  }
  let retenue = null;
  let age = null;
  let date = null;
  for (const version of preparee.versions) {
    age = ageDeLaFiche(moteur, carriere, version.parametres.age);
    date = carriere.dateDeLAge(age);
    const [debut, fin] = version.bornes["liquidation.date_effet"];
    const jour = `${String(date.annee).padStart(4, "0")}-${String(date.mois).padStart(2, "0")}-01`;
    if ((debut === null || debut <= jour) && (fin === null || jour < fin)) {
      retenue = version;
      break;
    }
  }
  if (retenue === null || pension.debut.rang >= date.rang) {
    return null;
  }
  const parametres = retenue.parametres;
  const declare = carriere.dateLiquidation;
  const annee = carriere.moisDeLAnniversaire(age).annee;
  const lignes = carriere.lignesDe(annee);
  const principale = lignes.length > 0 ? lignes[0] : null;
  const nature = principale !== null ? principale.type_periode : null;
  const plusTardif = (a, b) => (a.rang >= b.rang ? a : b);
  const plusPrecoce = (a, b) => (a.rang <= b.rang ? a : b);
  if (nature === "emploi" && principale.revenu > 0
      && [MAINTIEN_JUSQU_A_LA_DEMANDE, OPPOSITION].includes(parametres.invalide_qui_travaille)) {
    let plusTard = declare;
    if (parametres.invalide_qui_travaille === MAINTIEN_JUSQU_A_LA_DEMANDE) {
      const automatique = ageDuTauxPleinDeLAssure(moteur, carriere);
      plusTard = plusPrecoce(declare, carriere.dateDeLAge(
        automatique !== null ? automatique[0] : 65.0));
    }
    return new Substitution(plusTardif(date, plusTard), retenue.id, ACTIVITE);
  }
  const mois = parametres.maintien_du_demandeur_d_emploi_mois;
  if (nature === "chomage_indemnise" && mois) {
    return new Substitution(
      plusTardif(date, plusPrecoce(declare, date.plusMois(Number(mois)))), retenue.id, CHOMAGE);
  }
  return new Substitution(date, retenue.id);
}

// LE PLANCHER DE LA PENSION SUBSTITUÉE (fiche `pension_d_invalidite_substituee`)

/** La présomption qui donne sa catégorie à la pension d'invalidité non dite. */
export const PRESOMPTION_DE_CATEGORIE = "categorie_de_la_pension_d_invalidite";

/** Les catégories qu'elle donne, à qui travaille à l'âge et à l'autre (L. 341-4). */
export const CATEGORIE_DE_QUI_TRAVAILLE = 1;
export const CATEGORIE_DE_QUI_NE_TRAVAILLE_PAS = 2;

/** Le plancher d'avant juin 1983 : la pension d'invalidité elle-même. */
export const PLANCHER_PENSION_D_INVALIDITE = "pension_d_invalidite";

/** Les régimes dont la pension d'invalidité se substitue sous ce plancher. */
export const REGIMES_DU_PLANCHER = Object.freeze(["msa_salaries", "regime_general"]);

/**
 * Depuis le 30 décembre 1972, le salaire annuel moyen de la pension
 * d'invalidité ne compte que les années d'après 1947 (décret n° 45-0179,
 * article 59, 3). Voir `SALAIRE_MOYEN_DEPUIS` du Python.
 */
export const SALAIRE_MOYEN_DEPUIS = Object.freeze([new DateMois(1972, 12), 1948]);

/**
 * La catégorie de la pension d'invalidité, et la présomption qui la pose quand
 * l'assuré ne la dit pas : la première quand il travaille à l'âge de la
 * substitution, la deuxième sinon. Voir `categorie_de_la_pension` du Python.
 *
 * @returns {[number, string | null]}
 */
export function categorieDeLaPension(moteur, carriere) {
  const declaree = carriere.pensionDInvalidite.categorie;
  if (declaree !== null) {
    return [declaree, null];
  }
  const faite = substitution(moteur, carriere);
  const travaille = faite !== null && faite.maintien === ACTIVITE;
  return [travaille ? CATEGORIE_DE_QUI_TRAVAILLE : CATEGORIE_DE_QUI_NE_TRAVAILLE_PAS,
    PRESOMPTION_DE_CATEGORIE];
}

/**
 * Le régime qui sert la pension d'invalidité : celui des affiliations de
 * l'année où elle commence puis de l'année d'avant, parmi
 * `REGIMES_DU_PLANCHER` ; `null` sinon. Voir le Python.
 */
export function regimeDeLaPensionDInvalidite(moteur, carriere) {
  const pension = carriere.pensionDInvalidite;
  for (const affiliation of pension.affiliations) {
    const regimes = moteur.affiliations.regimes(affiliation, pension.debut.annee);
    for (const code of REGIMES_DU_PLANCHER) {
      if (regimes.includes(code)) {
        return code;
      }
    }
  }
  return null;
}

/**
 * La pension d'invalidité que ce régime servait au mois `effet`, celui de la
 * liquidation, en euros par an, et la fiabilité de sa revalorisation : `taux`
 * du salaire annuel moyen de ses `annees` années d'avant celle où elle
 * commence, formé par la règle de la pension de vieillesse, puis revalorisé
 * comme les pensions. Voir `pension_d_invalidite_servie` du Python.
 *
 * @returns {[number, number]}
 */
export function pensionDInvaliditeServie(moteur, carriere, regime, taux, annees, effet) {
  const debut = carriere.pensionDInvalidite.debut;
  const periode = moteur.catalogue.obtenir(regime).aLaDate(premierJanvier(debut.annee));
  if (periode === null) {
    return [0.0, Fiabilite.CERTIFIEE];
  }
  const [depuisLe, premiere] = SALAIRE_MOYEN_DEPUIS;
  const salaire = liquider.salaireDeReference(moteur, regime, carriere, periode, debut.annee,
    true, carriere.annee_naissance, false, null, 0,
    debut.rang >= depuisLe.rang ? premiere : null, annees);
  const premier = (annee, mois) => `${String(annee).padStart(4, "0")}-`
    + `${String(mois).padStart(2, "0")}-01`;
  // Le salaire moyen a ses coefficients du 1er janvier, ou du mois de la
  // liquidation quand la pension commence la même année (`salaireDeReference`) :
  // les revalorisations servies sont celles d'après.
  const moisDuSalaire = debut.annee === effet.annee ? effet.mois : 1;
  const [coefficient, fiabilite] = moteur.revalorisationsPensions.generale(
    premier(debut.annee, moisDuSalaire), premier(effet.annee, effet.mois), false, Infinity);
  return [taux * salaire * coefficient, fiabilite];
}

/**
 * Le plancher de la pension de vieillesse de l'ex-invalide, pour la pension
 * qui prend effet à la date de liquidation : `{regime, montant, avts,
 * pension_d_invalidite, categorie, presomption, version, fiabilite}`, le
 * montant entier de l'AVTS ou la pension d'invalidité liquidée avant le 31 mai
 * 1983 quand elle est plus haute (L. 341-15) ; `null` sans substitution, ou
 * quand aucun des `REGIMES_DU_PLANCHER` ne sert la pension d'invalidité.
 * `regimes` dit les régimes dont la liquidation sert une pension. Voir
 * `plancher_de_la_substitution` du Python.
 */
export function plancherDeLaSubstitution(moteur, carriere, regimes) {
  if (substitution(moteur, carriere) === null) {
    return null;
  }
  const serviePar = regimeDeLaPensionDInvalidite(moteur, carriere);
  if (serviePar === null) {
    return null;
  }
  let regime = regimes.includes(serviePar) ? serviePar : null;
  if (regime === null && luraApplicable(carriere)) {
    regime = regimes.find((code) => REGIMES_ALIGNES.has(code)) ?? null;
  }
  if (regime === null) {
    return null;
  }
  const jour = dateDEffet(carriere);
  const version = jour === null ? null : moteur.invalidites.version("substitution", jour);
  if (version === null) {
    return null;
  }
  const parametres = version.parametres;
  const effet = carriere.dateLiquidation;
  const lue = moteur.minimumContributif.avts(effet.annee, effet.mois);
  const [avts, fiabilite] = lue !== null ? lue : [0.0, Fiabilite.CERTIFIEE];
  const debut = carriere.pensionDInvalidite.debut;
  const avant = parametres.plancher_invalidite_avant ?? null;
  const jourDuDebut = `${String(debut.annee).padStart(4, "0")}-`
    + `${String(debut.mois).padStart(2, "0")}-01`;
  if (parametres.plancher !== PLANCHER_PENSION_D_INVALIDITE
      && (avant === null || jourDuDebut >= String(avant))) {
    return Object.freeze({
      regime, montant: avts, avts, pension_d_invalidite: null, categorie: null,
      presomption: null, version: version.id, fiabilite });
  }
  const [categorie, presomption] = categorieDeLaPension(moteur, carriere);
  const [pension, fiabiliteDeLaPension] = pensionDInvaliditeServie(
    moteur, carriere, serviePar, Number(parametres.taux_des_categories[categorie - 1]),
    Number(parametres.annees_du_salaire_moyen), effet);
  return Object.freeze({
    regime, montant: Math.max(avts, pension), avts, pension_d_invalidite: pension, categorie,
    presomption, version: version.id, fiabilite: Math.min(fiabilite, fiabiliteDeLaPension) });
}

// LE DÉPART ANTICIPÉ DES ASSURÉS HANDICAPÉS (fiches `retraite_anticipee_handicap`
// et `retraite_anticipee_handicap_regimes_speciaux`)

/** La famille des régimes du code des pensions. */
const FONCTION_PUBLIQUE = "fonction_publique";

/** Les fiches de ce départ, chacune pour ses régimes. */
const FICHES_DU_HANDICAP = ["handicap", "handicap_special"];

/** Les régimes que leurs fiches ouvrent aux assurés handicapés avant l'âge des autres. */
export const regimesDuHandicap = (moteur) => new Set(
  FICHES_DU_HANDICAP.flatMap((fiche) => [...moteur.invalidites.regimes(fiche)]));

/**
 * La version que la fiche de ce régime oppose à une pension qui prend effet à la date de
 * liquidation de `carriere`, ou `null`.
 */
export function versionDuHandicap(moteur, regime, carriere) {
  const date = dateDEffet(carriere);
  const fiche = FICHES_DU_HANDICAP.find((nom) => moteur.invalidites.regimes(nom).has(regime));
  return date === null || fiche === undefined ? null : moteur.invalidites.version(fiche, date);
}

/** Les versions que ces régimes opposent, chacune une fois. */
const versionsDuHandicap = (moteur, regimes, carriere) => [...new Set([...regimes]
  .map((regime) => versionDuHandicap(moteur, regime, carriere)))].filter((lue) => lue !== null);

/**
 * L'année civile compte-t-elle en situation de handicap ? Toute l'année de la
 * reconnaissance et les suivantes ; celle du départ, si l'incapacité précède
 * l'arrêt du compte. Voir `annee_en_situation_de_handicap` du Python.
 */
export function anneeEnSituationDeHandicap(carriere, annee) {
  const incapacite = carriere.incapacitePermanente;
  if (incapacite === null || carriere.age_liquidation === null
      || carriere.age_liquidation === undefined) {
    return false;
  }
  const depart = carriere.dateLiquidation;
  if (annee < incapacite.debut.annee || annee > depart.annee) {
    return false;
  }
  if (annee < depart.annee) {
    return true;
  }
  const arret = new DateMois(depart.annee, 3 * Math.floor((depart.mois - 1) / 3) + 1);
  return incapacite.debut.rang < arret.rang;
}

/**
 * Les trimestres que la carrière a accomplis en situation de handicap, tous
 * régimes : les seuls cotisés, ou tous ; `etrangers`, ceux des périodes hors
 * de France, année par année. Voir `trimestres_en_situation_de_handicap` du
 * Python.
 */
export function trimestresEnSituationDeHandicap(moteur, carriere, cotises = true,
  etrangers = null) {
  if (carriere.incapacitePermanente === null || carriere.age_liquidation === null
      || carriere.age_liquidation === undefined) {
    return 0;
  }
  const lignes = carriere.lignes.filter((ligne) => anneeEnSituationDeHandicap(carriere, ligne.annee)
    && (!cotises || ligneCotisee(moteur, carriere, ligne)));
  let total = carriere.trimestresCumules(lignes);
  if (etrangers) {
    const entrees = etrangers instanceof Map ? [...etrangers.entries()]
      : Object.entries(etrangers);
    for (const [annee, nombre] of entrees) {
      if (anneeEnSituationDeHandicap(carriere, Number(annee))) {
        total += nombre;
      }
    }
  }
  return total;
}

/**
 * La durée dont la version retranche les trimestres : la durée requise, ou
 * celle d'avant la loi du 14 avril 2023 pour les générations que la version
 * dit, moins ce qu'elle retranche en plus. « L. 161-17-3 dans sa rédaction
 * antérieure à la loi n° 2023-270 » est une version de la fiche de la durée
 * requise, que la version nomme (`duree_d_avant_2023_version`).
 */
function dureeLimite(moteur, carriere, parametres, requis) {
  let limite = requis;
  const jusquA = parametres.duree_d_avant_2023_jusqu_a;
  if (jusquA !== undefined && jusquA !== null && carriere.generation < Number(jusquA)) {
    const avant = moteur.dureesRequises.deLaVersion(
      parametres.duree_d_avant_2023_version).trimestres(carriere.generation);
    if (avant !== null && avant !== undefined) {
      limite = avant[0];
    }
  }
  for (const [debut, fin, plus] of parametres.retranches_en_plus ?? []) {
    if ((debut === null || carriere.generation >= Number(debut))
        && (fin === null || carriere.generation < Number(fin))) {
      limite -= Math.trunc(Number(plus));
    }
  }
  return limite;
}

/**
 * Ce que le régime général exige pour partir à `age` au titre du handicap : `[âge
 * abaissé, durée cotisée, durée validée ou null]`, ou `null`. Voir
 * `exigences_du_handicap` du Python.
 */
export function exigencesDuHandicap(moteur, carriere, requis, age = null) {
  const version = versionDuHandicap(moteur, REGIME_DES_SALARIES, carriere);
  if (version === null || !version.parametres.ages || version.parametres.ages.length === 0) {
    return null;
  }
  const parametres = version.parametres;
  const depart = age === null ? carriere.age_liquidation : age;
  const ages = parametres.ages.map(Number);
  let rang = null;
  ages.forEach((seuil, i) => {
    if (enMois(depart) >= enMois(seuil)) {
      rang = i;
    }
  });
  if (rang === null) {
    return null;
  }
  const limite = dureeLimite(moteur, carriere, parametres, requis);
  const validees = parametres.validees_retranchees ?? null;
  return [ages[rang], limite - Math.trunc(Number(parametres.cotisees_retranchees[rang])),
    validees === null ? null : limite - Math.trunc(Number(validees[rang]))];
}

/** Le plus précoce de ces âges, ou `null` sans aucun. */
function lePlusPrecoce(ages) {
  const lus = ages.filter((age) => age !== null);
  return lus.length === 0 ? null : Math.min(...lus);
}

/**
 * L'âge le plus précoce auquel le départ anticipé des assurés handicapés
 * ouvre CETTE liquidation, ou `null`. `etrangers` : `[cotisés, validés]` hors
 * de France, année par année. `auPlus` : l'âge du départ ; l'infini, pour
 * celui que ses durées ouvriront à qui l'attend. Voir `age_du_handicap` du
 * Python.
 */
export const ageDuHandicap = (moteur, carriere, requis, regimes, etrangers = null,
  auPlus = carriere.age_liquidation) => lePlusPrecoce(
  versionsDuHandicap(moteur, regimes, carriere)
    .map((version) => ageSelon(version, moteur, carriere, requis, etrangers, auPlus)));

/** L'âge que cette version ouvre à la liquidation, ou `null`. */
function ageSelon(version, moteur, carriere, requis, etrangers, auPlus) {
  if (!incapaciteReconnue(carriere, version, "taux_incapacite")) {
    return null;
  }
  const parametres = version.parametres;
  const limite = dureeLimite(moteur, carriere, parametres, requis);
  const cotises = trimestresEnSituationDeHandicap(
    moteur, carriere, true, etrangers === null ? null : etrangers[0]);
  const validees = parametres.validees_retranchees ?? null;
  const valides = validees === null ? null : trimestresEnSituationDeHandicap(
    moteur, carriere, false, etrangers === null ? null : etrangers[1]);
  const ages = parametres.ages.map(Number);
  for (let i = 0; i < ages.length; i += 1) {
    if (enMois(ages[i]) > enMois(auPlus)) {
      break;
    }
    if (cotises < limite - Math.trunc(Number(parametres.cotisees_retranchees[i]))) {
      continue;
    }
    if (validees !== null && valides < limite - Math.trunc(Number(validees[i]))) {
      continue;
    }
    return ages[i];
  }
  return null;
}

/**
 * L'âge le plus précoce que le départ anticipé des assurés handicapés
 * ouvrirait à qui continue de cotiser, ou `null`. Voir
 * `age_propose_du_handicap` du Python.
 */
export const ageProposeDuHandicap = (moteur, carriere, requis, regimes, etrangers = null) => (
  lePlusPrecoce(versionsDuHandicap(moteur, regimes, carriere)
    .map((version) => ageProposeSelon(version, moteur, carriere, requis, etrangers))));

/**
 * L'assuré qui a les durées de ce départ et prend sa pension à l'âge des autres, ou après, l'a-t-il
 * majorée ? Oui dans les familles de régimes que la fiche nomme : la majoration y va « aux
 * fonctionnaires handicapés visés à l'alinéa précédent » (L. 24, I, 5°, du code des pensions), « aux
 * assurés handicapés mentionnés au I » (articles 6 bis des deux théâtres), que leurs durées désignent.
 */
export function majoreSansAnticipation(moteur, regime, carriere, requis, etrangers = null) {
  if (carriere.incapacitePermanente === null) {
    return false;
  }
  const majoration = versionDuHandicap(moteur, regime, carriere)?.parametres.majoration ?? null;
  return (majoration?.sans_anticipation ?? []).includes(moteur.catalogue.obtenir(regime).famille)
    && ageDuHandicap(moteur, carriere, requis, [regime], etrangers) !== null;
}

/** L'âge que cette version proposerait, ou `null`. */
function ageProposeSelon(version, moteur, carriere, requis, etrangers) {
  const incapacite = carriere.incapacitePermanente;
  const exige = version.parametres.taux_incapacite ?? null;
  if (exige === null || incapacite === null || carriere.age_liquidation === null
      || carriere.age_liquidation === undefined || incapacite.taux < Number(exige)) {
    return null;
  }
  const parametres = version.parametres;
  const age = carriere.age_liquidation;
  const depuis = Math.max(age, carriere.ageAu(incapacite.debut));
  const limite = dureeLimite(moteur, carriere, parametres, requis);
  const cotises = trimestresEnSituationDeHandicap(
    moteur, carriere, true, etrangers === null ? null : etrangers[0]);
  const validees = parametres.validees_retranchees ?? null;
  const valides = validees === null ? 0 : trimestresEnSituationDeHandicap(
    moteur, carriere, false, etrangers === null ? null : etrangers[1]);
  const candidats = [];
  parametres.ages.map(Number).forEach((seuil, i) => {
    let atteint = depuis
      + (limite - Math.trunc(Number(parametres.cotisees_retranchees[i])) - cotises) / 4.0;
    if (validees !== null) {
      atteint = Math.max(atteint,
        depuis + (limite - Math.trunc(Number(validees[i])) - valides) / 4.0);
    }
    candidats.push(Math.max(seuil, atteint));
  });
  return candidats.length > 0 ? Math.min(...candidats) : null;
}

/**
 * Le fonctionnaire handicapé, que le coefficient de minoration n'atteint pas
 * (L. 14, I, du code des pensions). Voir `sans_decote_du_fonctionnaire` du
 * Python.
 */
export function sansDecoteDuFonctionnaire(moteur, regime, carriere) {
  if (!moteur.invalidites.regimes("handicap").has(regime)
      || !moteur.catalogue.contient(regime)
      || moteur.catalogue.obtenir(regime).famille !== FONCTION_PUBLIQUE) {
    return false;
  }
  const version = versionDuHandicap(moteur, regime, carriere);
  return version !== null && Boolean(version.parametres.fonctionnaire_sans_decote)
    && incapaciteReconnue(carriere, version, "taux_incapacite");
}

/**
 * Le coefficient de la majoration de pension, arrondi au centième le plus
 * proche. Voir `coefficient_de_majoration` du Python.
 */
export function coefficientDeMajoration(version, enSituation, duree) {
  const majoration = version.parametres.majoration ?? null;
  if (!majoration || duree <= 0 || enSituation <= 0) {
    return 0.0;
  }
  const brut = Number(majoration.fraction) * enSituation / duree;
  const pas = Math.round(1.0 / Number(majoration.arrondi));
  return Math.floor(brut * pas + 0.5 + 1e-9) / pas;
}
