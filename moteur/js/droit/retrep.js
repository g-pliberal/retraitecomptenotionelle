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
 * Le maître payé sur l'échelle des instituteurs titulaires
 * (`maitre_enseignement_prive_instituteur`) part plus tôt quand il y a servi
 * la durée voulue : à cinquante-cinq ans de 1982 à juin 2011 (décret
 * n° 80-7, article 2) ; aux âges et durées du décret n° 2011-1316 jusqu'au
 * 6 septembre 2012 ; depuis, à l'âge anticipé et aux durées de la catégorie
 * active des fonctionnaires (R. 914-123, 1°). Sa minoration est alors celle
 * de l'instituteur titulaire du public, dont l'emploi est de catégorie active.
 *
 * Les conditions d'âge ne sont pas opposables, depuis le 1er septembre 1982
 * (décret n° 80-7, article 2, troisième alinéa, que le décret n° 81-234
 * ajoute), au maître en incapacité permanente, qui n'a pas non plus de durée
 * de services à justifier (article 1er, troisième alinéa), à la mère de trois
 * enfants et à la femme dont le conjoint est infirme ; depuis le 29 juillet
 * 2006, au maître en incapacité permanente, de même, et à qui remplit
 * les conditions des 3° et 4° du I de L. 24 du code des pensions et de R. 37
 * (R. 914-121, 2°, et R. 914-123). Le parent de trois enfants en est lu dans
 * la fiche du fonctionnaire (`ouvrir.departParentTroisEnfants`), sur
 * l'enseignant public que serait le maître, dont il tient aussi la
 * minoration de l'année des conditions ; la mère d'un enfant de plus d'un an
 * invalide à 80 % de même (article 2, troisième alinéa, puis L. 24, I, 3°).
 *
 * L'avantage cesse au taux plein du régime général « à quelque titre que ce
 * soit » (circulaire Cnav 36/87), celui de l'inapte et de l'ex-invalide
 * compris (L. 351-8, 2°) ; de 1981 au 28 juillet 2006, l'avantage de base se
 * sert sous déduction de la pension d'invalidité du régime général (décret
 * n° 80-7, article 5, dernier alinéa). Le maître handicapé qui a l'âge abaissé
 * de L. 24, I, 5° (R. 914-123) a, au même âge, le taux plein du départ
 * anticipé des assurés handicapés : aucun avantage ne s'ouvre. Depuis les
 * faits générateurs du 1er septembre 2005, l'avantage du maître dont le
 * contrat est résilié pour invalidité compte « par anticipation les
 * trimestres à échoir » jusqu'au taux plein (décret n° 78-252, article 4-3,
 * puis R. 914-135) : ceux de sa durée au régime général. Son avantage vaut au
 * moins la moitié de son traitement dès 60 % d'invalidité, et jamais plus que
 * ce traitement (article 4-4, puis R. 914-136). Celui dont l'invalidité est
 * imputable au service a une rente viagère d'invalidité, servie pendant
 * l'avantage, qui ne porte pas le total au-delà du traitement (article 4-1,
 * puis R. 914-133 et R. 914-134 ; `prestationDeLaRente`). Le maître invalide
 * qui a besoin d'une tierce personne a une majoration spéciale, servie pendant
 * l'avantage hors de ce plafond (article 4-4, puis R. 914-136 ;
 * `prestationDeLaMajoration`). Depuis le 29 juillet 2006, l'avantage
 * complémentaire compte les majorations pour enfants des complémentaires
 * (décret n° 2006-933, article 5, c), puis R. 914-124, c)), celles des
 * enfants nés ou élevés, et celle de l'enfant à charge, servie jusqu'à la
 * date où il cesse de l'être (`etapesDeLaCharge`). Celle de 10 % du régime général
 * (L. 351-12 depuis 1985) entre dans la base, depuis 1980 : les « règles suivies par le
 * régime général » la comprennent, le « toutefois » ne borne que la durée
 * (lecture déclarée, lot du 4 décembre, Q75 ; `majorationDuRegimeGeneral`).
 * Servi, l'avantage est revalorisé comme les pensions qu'il remplace, chacune
 * selon son régime (lecture déclarée, Q76 ; `revaloriser`). Le maître dont
 * le contrat est résilié pour invalidité depuis le 1er septembre 2005 est
 * présumé inapte pour la pension du régime général qui prend effet après la
 * lettre ministérielle du 29 avril 2013 (circulaire Cnav n° 2025-9, point
 * 3.2 ; lecture déclarée, Q23 ; `invalidite.inaptePresume`) : son avantage
 * cesse à l'âge de l'inapte, et ses trimestres à échoir, comptés au jour où
 * il se liquide, s'arrêtent à cet âge quand ce jour suit la lettre.
 *
 * L'avantage ne compte que les services de maître et les années sans service que
 * la version leur assimile, au régime général comme aux complémentaires
 * (`auTitreDesServices`, `periodes_comptees`) : le service national depuis 1981, hors
 * celui que compte une pension de l'État jusqu'en 2006 (décret n° 80-7, article 4,
 * 3°) ; la maladie, la maternité et l'accident du travail ; de 1981 à 2006, ceux-ci et
 * l'invalidité entre deux périodes de services seulement (article 5, 4°). Les congés
 * où le maître reste en activité comptent dans les quinze ans exigés depuis 2006, et
 * dans l'ancienneté du régime additionnel (`servicesDuMaitre`). La minoration et la fin, qui lisent la durée
 * tous régimes, comptent toute la carrière.
 *
 * Ce que ce module ne lit pas encore : dans l'avantage de 1980 à 2006,
 * l'enseignement public que ne pensionne pas l'État (décret n° 80-7, article 4, 2°)
 * et l'activité professionnelle qui a ouvert le contrat (article 5, 2°) ; les
 * services d'instituteur titulaire du public et ceux du premier degré hors échelle
 * qui complètent les quinze ans jusqu'en 2006 ; la limite d'âge minorée de
 * R. 914-128, la condition des six mois sur l'indice du traitement de l'invalide, sa
 * rente viagère et sa majoration pour tierce personne au-delà de l'avantage, celles
 * du maître qui n'en a pas (R. 914-133, R. 914-134 et R. 914-136), les trimestres à
 * échoir dans les complémentaires, la majoration de D. 351-1-4, la réversion de 1981
 * à 2006, les lettres ministérielles qui neutralisent la pension du régime général
 * servie ensuite ; du régime additionnel, la pension de qui avait l'ancienneté sans
 * être encore maître au 1er septembre 2005, la réversion (R. 914-142) et, dans les
 * pensions dont il est une fraction, la complémentaire de l'indépendant et la
 * majoration de dix pour cent pour trois enfants, sauf dans l'avantage temporaire.
 */

import {
  periodeDeLiquidation, ageLegalDeLAssure, dateDEffet, partsDeLaMajoration,
  MAJORATION_ENFANTS,
} from "./commun.js";
import { AnneeCarriere } from "../carriere.js";
import { DateMois, premierMoisDepuis } from "../calendrier.js";
import * as liquidation from "./liquidation.js";
import { construire } from "./releve.js";
import * as compter from "./compter.js";
import * as coordonner from "./coordonner.js";
import * as liquider from "./liquider.js";
import * as ouvrir from "./ouvrir.js";
import * as invalidite from "./invalidite.js";
import { cotisationsDeLAgent } from "./anciennete.js";
import { primesSoumises } from "../primes.js";
import { menerAuMois } from "../revalorisation.js";

/** La fiche du régime. */
export const FICHE_DU_RETREP = "retrep_avantages_temporaires";

/** Le statut du maître, dont les services ouvrent l'avantage. */
export const STATUT_DU_MAITRE = "maitre_enseignement_prive";

/** Le maître payé sur l'échelle indiciaire des instituteurs titulaires. */
export const STATUT_DE_L_INSTITUTEUR = "maitre_enseignement_prive_instituteur";

/** Les statuts dont les services ouvrent l'avantage. */
export const STATUTS_DU_MAITRE = Object.freeze([STATUT_DU_MAITRE, STATUT_DE_L_INSTITUTEUR]);

/**
 * L'emploi de l'instituteur titulaire du public, de catégorie active : son
 * âge et ses durées depuis 2012 (R. 914-123, 1°), sa minoration (R. 914-125).
 */
const CLASSEMENT_DE_L_INSTITUTEUR = "active";
const INSTITUTEUR_DU_PUBLIC = "fonctionnaire_etat_actif";

/** L'enseignant titulaire du public des autres maîtres, sédentaire. */
const ENSEIGNANT_DU_PUBLIC = "fonctionnaire_etat";

/** Le code de la prestation temporaire que le résultat porte. */
export const CODE_DE_L_AVANTAGE = "retrep_avantage_temporaire";

/** Le code de la rente viagère d'invalidité, servie pendant l'avantage. */
export const CODE_DE_LA_RENTE = "retrep_rente_d_invalidite";

/** Le code de la majoration pour tierce personne, servie pendant l'avantage. */
export const CODE_DE_LA_MAJORATION = "retrep_majoration_tierce_personne";

/**
 * Les régimes dont l'avantage reprend la liquidation : le régime général et
 * les complémentaires du maître, l'Ircantec pour qui est recruté depuis le 1er
 * janvier 2017 (L. 921-2-1 du code de la sécurité sociale) ; le régime
 * additionnel, servi à ses conditions, n'en est pas.
 */
export const REGIMES_DE_L_AVANTAGE = new Set([
  "regime_general", "arrco", "arrco_tranche_2", "agirc", "agirc_arrco", "unirs", "ircantec",
]);

/** Cette année est-elle celle d'un maître ? */
const duMaitre = (ligne) => STATUTS_DU_MAITRE.includes(ligne.affiliation);

/** Les années sans service que la version compte avec les services (`periodes_comptees`). */
function periodesComptees(moteur, carriere, comment) {
  const comptees = version(moteur, carriere)?.parametres?.periodes_comptees ?? {};
  return new Set(comptees[comment] ?? []);
}

/**
 * L'État compte-t-il cette année dans une pension à laquelle l'assuré a droit ? Le
 * fonctionnaire passé d'une collectivité à l'État, ou l'inverse, a une seule pension pour
 * tous ses services, du régime qu'il quitte (`coordonner.servicesDeLaPension`).
 */
function pensionneeParLEtat(moteur, carriere, { affiliation, annee }) {
  const { regimes, cle, regimesDuStatut } = coordonner.servicesDeLaPension(
    moteur, FONCTION_PUBLIQUE, carriere);
  return [FONCTION_PUBLIQUE, "militaires"].includes(cle)
    && regimesDuStatut(affiliation, annee).some((code) => regimes.has(code))
    && coordonner.droitAPension(moteur, FONCTION_PUBLIQUE, carriere,
      carriere.anneeLiquidation)?.pension === true;
}

/**
 * La carrière que l'avantage liquide : ses services de maître et les années sans
 * service que la version compte avec eux (`periodes_comptees`). Il ne prend « en
 * considération que la durée d'assurance » au régime général et les droits « auprès
 * de la ou des institutions de retraite complémentaire au titre » de ces services
 * (R. 914-124 et R. 914-122 ; L. 914-1-1 ; avant le 29 juillet 2006, décret
 * n° 80-7, articles 4, 5 et 8), avec les majorations pour enfants, que la carrière
 * porte. `toujours` : depuis 2006, le service national et les congés où le maître
 * reste en activité ; `hors_pension_de_l_etat` : avant, le service national que ne
 * pensionne pas l'État (article 4, 3°) ; `entre_deux_services` : les périodes de
 * l'article 5, 4°, « sous réserve qu'elles soient comprises entre des périodes de
 * services ». Le chômage, l'éducation d'un enfant n'en sont jamais. Les salaires d'un
 * autre métier n'entrent pas dans le salaire annuel moyen : l'avantage se calcule « à
 * partir des années correspondant à la carrière d'enseignant » (circulaire Cnav
 * n° 2025-9, point 1.1 ; lecture déclarée, `a_relire` de la fiche).
 */
function auTitreDesServices(moteur, carriere) {
  const toujours = periodesComptees(moteur, carriere, "toujours");
  const horsPension = periodesComptees(moteur, carriere, "hors_pension_de_l_etat");
  const entre = periodesComptees(moteur, carriere, "entre_deux_services");
  const services = carriere.lignes
    .filter((ligne) => duMaitre(ligne) && ligne.type_periode === "emploi")
    .map((ligne) => ligne.annee);
  const [premiere, derniere] = [Math.min(...services), Math.max(...services)];
  const siennes = carriere.lignes.filter((ligne) => {
    if (ligne.type_periode === "service_militaire") {
      return toujours.has("service_militaire") || (horsPension.has("service_militaire")
        && !pensionneeParLEtat(moteur, carriere, ligne));
    }
    return duMaitre(ligne) && (ligne.type_periode === "emploi"
      || toujours.has(ligne.type_periode)
      || (entre.has(ligne.type_periode) && ligne.annee > premiere && ligne.annee < derniere));
  });
  return siennes.length === carriere.lignes.length ? carriere : carriere.avecLignes(siennes);
}

/**
 * Les congés où le maître reste en activité, dans les conditions du titulaire du public
 * (L. 914-1), dont il a l'assurance maladie depuis le 1er septembre 2005 (L. 712-10-1 du
 * code de la sécurité sociale).
 */
const CONGES_EN_ACTIVITE = Object.freeze(["maladie", "maternite", "accident_travail"]);

/**
 * La carrière où se comptent « les services accomplis au titre des fonctions de
 * maîtres » (R. 914-122, 1°, et R. 914-138) : l'année de l'un de ces `conges` y est une
 * année de services, dont seule la durée se lit. Le service national reste à part :
 * l'avantage le compte, l'ancienneté du régime additionnel non.
 */
function servicesDuMaitre(carriere, conges = CONGES_EN_ACTIVITE) {
  const enConge = (ligne) => duMaitre(ligne) && conges.includes(ligne.type_periode);
  return !carriere.lignes.some(enConge) ? carriere
    : carriere.avecLignes(carriere.lignes.map((ligne) => (enConge(ligne)
      ? new AnneeCarriere({
        ...ligne, type_periode: "emploi", cotisations_versees: true, revenu: 1.0,
      }) : ligne)));
}

/**
 * La même, dans les durées que l'avantage exige : les congés en sont depuis le décret
 * n° 2006-933 (`toujours`) ; celui de 1980 tient les périodes de maladie à part des
 * services, et n'ajoute depuis 1981 celles qu'ils encadrent qu'à la durée liquidée
 * (article 5, 4° ; `auTitreDesServices`).
 */
function servicesDeLAvantage(moteur, carriere) {
  const toujours = periodesComptees(moteur, carriere, "toujours");
  return servicesDuMaitre(carriere, CONGES_EN_ACTIVITE.filter((conge) => toujours.has(conge)));
}

/** Le régime additionnel des maîtres, qui peut partir avec l'avantage. */
export const REGIME_ADDITIONNEL = "enseignants_prive_additionnel";

/**
 * L'ancienneté que le régime additionnel demande à ce maître, en années : les
 * quinze ans de la loi n° 2005-5 (article 3, II), relevés à dix-sept depuis le
 * 1er juillet 2011 par les paliers d'un emploi de fonctionnaire, selon l'année
 * où les quinze ans sont atteints (loi n° 2010-1330, article 38, XI et XIX ;
 * décret n° 2011-2103, article 6 ; `anciennete_relevee_comme` de la version).
 */
function ancienneteDeLAdditionnel(moteur, carriere, regle) {
  const annees = Number(regle.anciennete_ans);
  return regle.anciennete_relevee_comme === undefined ? annees
    : compter.servicesActifsRequis(moteur, servicesDuMaitre(carriere),
      regle.anciennete_relevee_comme, [...STATUTS_DU_MAITRE], annees);
}

/** Le maître a-t-il, à son départ, l'ancienneté du régime additionnel ? */
function ancienneteAcquise(moteur, carriere, regle) {
  const age = servicesDuMaitre(carriere).ageDeService([...STATUTS_DU_MAITRE],
    ancienneteDeLAdditionnel(moteur, carriere, regle));
  return age !== null && age <= carriere.age_liquidation + EPSILON;
}

/**
 * La pension additionnelle du maître parti sans avantage temporaire n'est-elle
 * servie qu'à l'âge légal ? Celle de qui a l'ancienneté, « à la condition : 1° Qu'ils
 * aient atteint l'âge prévu à l'article 3 de la loi n° 2005-5 […] et aient été
 * admis à la retraite » (R. 914-138) : celui que le régime général sert plus tôt,
 * la carrière longue ou le handicap, l'attend. Le capital de qui ne l'a pas vient
 * avec la pension du régime général (R. 914-139).
 */
export function additionnelALAgeLegal(moteur, carriere) {
  const regle = version(moteur, carriere)?.parametres?.regime_additionnel;
  return regle !== undefined && dateDEffet(carriere) >= String(regle.depuis)
    && ancienneteAcquise(moteur, carriere, regle);
}

/**
 * La date où part le régime additionnel du maître qui a l'avantage : celle de
 * l'avantage. Sa liquidation « prend effet à la date à laquelle il est admis
 * au bénéfice […] 3° Ou d'un avantage temporaire de retraite servi par
 * l'Etat », et « ne peut être liquidée qu'une seule fois » (décret
 * n° 2005-1233, article 6, puis R. 914-139), au maître qui n'en touchait
 * aucun au 31 août 2005 et qui justifie de l'ancienneté de la loi n° 2005-5,
 * article 3 (R. 914-138, 2°) : le paramètre `regime_additionnel` de la
 * version. null sinon : le capital de qui ne la justifie pas vient avec la
 * pension du régime général.
 */
export function departDeLAdditionnel(moteur, carriere, avantage) {
  const regle = avantage === null ? undefined
    : version(moteur, carriere)?.parametres?.regime_additionnel;
  if (regle === undefined || premierJour(avantage.debut) < String(regle.depuis)) {
    return null;
  }
  return ancienneteAcquise(moteur, carriere, regle) ? avantage.debut : null;
}

/**
 * Les pensions dont le maître parti sans avantage reçoit la fraction : celles
 * « du régime général de la sécurité sociale, du régime des assurances
 * sociales agricoles ainsi que des régimes de retraite complémentaire
 * obligatoires » (R. 914-140), de ses services de maître ou d'un autre métier :
 * entières, elles sont « proratisées à raison des périodes de services ».
 */
const REGIMES_DE_LA_FRACTION = new Set([...REGIMES_DE_L_AVANTAGE, "msa_salaries"]);

/**
 * La durée d'assurance des pensions de base de la fraction, au régime général et aux
 * assurances sociales agricoles, et aux régimes que l'une d'elles liquide avec eux
 * (`releve.groupes`).
 */
function dureeDesPensions(releve) {
  const membres = [REGIME_GENERAL, "msa_salaries"]
    .flatMap((code) => releve.groupes.get(code) ?? [code]);
  return releve.durees.cumulPlafonne("assurance", [...new Set(membres)]);
}

/** Vrai pendant le chiffrage de l'additionnel : ses liquidations d'essai le
 * calculent par ses points, sans boucler. */
let enCalculDeLAdditionnel = false;

/**
 * Ce que reçoit, sans pension additionnelle, qui n'a pas l'ancienneté `requise`
 * de R. 914-138 : « un capital égal au montant des cotisations salariales qu'ils
 * ont acquittées […], revalorisées conformément à l'évolution de l'indice INSEE
 * des prix à la consommation hors tabac » (décret n° 2005-1233, article 6, puis
 * R. 914-139, dernier alinéa), que l'indice des prix du modèle, tabac compris,
 * approche.
 */
function capitalDesCotisations(moteur, carriere, requise) {
  const effet = carriere.anneeLiquidation;
  const capital = cotisationsDeLAgent(moteur, carriere, REGIME_ADDITIONNEL,
    (annee) => moteur.macro.coefficientPrix(annee, effet));
  const services = servicesDuMaitre(carriere).dureeDeService([...STATUTS_DU_MAITRE], effet);
  return {
    montant: 0.0,
    capital,
    detail: `pension non attribuée : ${services.toFixed(2)} ans de services de maître, `
      + `il en faut ${requise.toFixed(2)} ; cotisations du maître rendues en un capital, `
      + `revalorisées sur les prix, ${capital.toFixed(2)} € (R. 914-138 et R. 914-139)`,
  };
}

/**
 * La pension du régime additionnel, en euros par an à sa date d'effet : « une
 * fraction des sommes perçues au titre des pensions de vieillesse […] ou des
 * avantages temporaires de retraite servis par l'Etat » (décret
 * n° 2005-1233, article 7, puis R. 914-140). Au maître admis à l'avantage,
 * la fraction « du montant des avantages temporaires de retraite servis par
 * l'Etat » ; à celui qui part directement au régime général, celle de ses
 * pensions « proratisées à raison des périodes de services qui auraient été
 * retenues » pour l'avantage (arrêté du 28 juillet 2006, article 2 ;
 * `auTitreDesServices`), sur leur durée d'assurance. Les pensions qu'un départ
 * précédent sert déjà, menées à cette date (`servies`, `departs.js`), sont ces
 * « sommes perçues ». La fraction suit la date d'admission (`fraction` de
 * `regime_additionnel`). Sans l'ancienneté de R. 914-138, aucune pension, et le
 * capital des cotisations (`capitalDesCotisations`). null quand la version ne dit
 * pas la fraction, avant le 1er septembre 2005, ou dans la liquidation qui chiffre
 * l'avantage lui-même.
 */
export function pensionAdditionnelle(moteur, carriere, servies = []) {
  if (enCalculDeLAdditionnel || carriere.age_liquidation === null
      || carriere.age_liquidation === undefined) {
    return null;
  }
  const regle = version(moteur, carriere)?.parametres?.regime_additionnel;
  const jour = dateDEffet(carriere);
  if (regle?.fraction === undefined || jour === null || jour < String(regle.depuis)) {
    return null;
  }
  if (!ancienneteAcquise(moteur, carriere, regle)) {
    return capitalDesCotisations(moteur, carriere,
      ancienneteDeLAdditionnel(moteur, carriere, regle));
  }
  enCalculDeLAdditionnel = true;
  try {
    const [taux, libelle] = fractionDeLAdditionnel(moteur, carriere, regle, jour);
    const percues = servies.filter(({ regime }) => REGIMES_DE_LA_FRACTION.has(regime));
    const avantage = percues.length > 0 ? null : examiner(moteur, carriere);
    if (avantage !== null) {
      const { montant } = chiffrer(moteur, carriere, avantage);
      return {
        montant: taux * montant,
        detail: `${libelle} de l'avantage temporaire servi ${montant.toFixed(2)} € `
          + "(R. 914-140 ; arrêté du 28 juillet 2006, article 2)",
      };
    }
    const contexte = new liquidation.Contexte(moteur, []);
    const liquidee = liquidation.liquider(liquidation.demandeDeDepart(carriere),
      new liquidation.Etat(carriere), contexte);
    const dejaPercus = new Set(percues.map(({ regime }) => regime));
    const pensions = [...percues, ...liquidee.regimes.filter(({ regime }) => (
      REGIMES_DE_LA_FRACTION.has(regime) && !dejaPercus.has(regime)))]
      .reduce((somme, { montant }) => somme + montant, 0.0);
    const trimestres = dureeDesPensions(liquidee.releve);
    const siennes = auTitreDesServices(moteur, carriere);
    const services = siennes === carriere ? trimestres
      : Math.min(trimestres, dureeDesPensions(construire(moteur, siennes)));
    const prorata = trimestres > 0 ? services / trimestres : 0.0;
    return {
      montant: taux * pensions * prorata,
      detail: `${libelle} des pensions ${pensions.toFixed(2)} €`
        + (services < trimestres
          ? ` × ${services} trimestres de services sur ${trimestres}` : "")
        + " (R. 914-140 ; arrêté du 28 juillet 2006, article 2)",
    };
  } finally {
    enCalculDeLAdditionnel = false;
  }
}

/**
 * La fraction de l'admission et son libellé : la dernière ligne de `fraction`
 * dont la date `admis_depuis` est passée ; pondérée, depuis le décret
 * n° 2013-145, par la part des services effectués depuis le 1er septembre
 * 2005 et celle d'avant, « déterminées dans les mêmes conditions que
 * l'ancienneté », sauf pour qui remplissait avant cette date les conditions
 * d'ouverture des droits de la loi n° 2005-5, article 3, II : l'ancienneté et
 * l'âge de l'article L. 161-17-2, lus sans l'admission, que la dérogation
 * suppose encore à venir.
 */
function fractionDeLAdditionnel(moteur, carriere, regle, jour) {
  let ligne = null;
  for (const candidate of regle.fraction) {
    if (String(candidate.admis_depuis) <= jour) {
      ligne = candidate;
    }
  }
  if (ligne.taux !== undefined) {
    return [Number(ligne.taux), `${(100 * Number(ligne.taux)).toFixed(0)} %`];
  }
  const statuts = [...STATUTS_DU_MAITRE];
  const bascule = String(ligne.admis_depuis);
  const legal = ageLegalDeLAssure(moteur, carriere);
  const services = servicesDuMaitre(carriere);
  const desServices = services.dateDeService(statuts,
    ancienneteDeLAdditionnel(moteur, carriere, regle));
  if (legal !== null && desServices !== null) {
    const ouverture = carriere.dateDeLAge(legal[0]);
    const remplies = desServices.plusMois(1).rang > ouverture.rang
      ? desServices.plusMois(1) : ouverture;
    if (premierJour(remplies) < bascule) {
      const taux = Number(ligne.ouverts_avant);
      return [taux, `${(100 * taux).toFixed(0)} % (conditions remplies avant le ${bascule})`];
    }
  }
  const total = services.dureeDeService(statuts, carriere.anneeLiquidation);
  const [an, mois] = String(ligne.services_depuis).split("-").map(Number);
  const avant = services.dureeDeServiceAvant(statuts, new DateMois(an, mois),
    carriere.anneeLiquidation);
  const apres = Math.max(0.0, total - avant);
  const taux = total > 0
    ? (Number(ligne.services_recents) * apres
      + Number(ligne.services_d_avant) * avant) / total
    : 0.0;
  return [taux, `${(100 * taux).toFixed(3)} % (${apres.toFixed(2)} ans de services depuis le `
    + `${ligne.services_depuis}, ${avant.toFixed(2)} avant)`];
}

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

/** L'âge lu dans une table par date de naissance (`nes_depuis`, `ans`, `mois`). */
function ageParNaissance(carriere, table) {
  const naissance = `${String(carriere.annee_naissance).padStart(4, "0")}-`
    + `${String(carriere.mois_naissance ?? 1).padStart(2, "0")}-01`;
  let age = null;
  for (const ligne of table) {
    if (ligne.nes_depuis === null || String(ligne.nes_depuis) <= naissance) {
      age = Number(ligne.ans) + Number(ligne.mois) / 12;
    }
  }
  return age;
}

/**
 * L'âge d'ouverture du maître de l'échelle des instituteurs, ou null quand il
 * n'y a pas servi la durée voulue au départ : quinze ans et l'âge de la
 * colonne `echelle_des_instituteurs` jusqu'en juin 2011 (article 2 du décret
 * n° 80-7) ; l'âge par génération et la durée par date de liquidation du
 * décret n° 2011-1316 (articles 8 et 9) ; depuis, l'âge et la durée de la
 * catégorie active, selon la génération et l'année où la durée est atteinte
 * (R. 914-123, 1° ; loi n° 2010-1330, articles 22 et 35).
 */
export function ageDeLInstituteur(moteur, carriere, parametres) {
  const statuts = [STATUT_DE_L_INSTITUTEUR];
  const services = servicesDeLAvantage(moteur, carriere);
  const date = dateDEffet(carriere);
  let age = null;
  let annees = Number(parametres.services_requis_ans);
  if (parametres.age_ouverture !== undefined) {
    for (const ligne of parametres.age_ouverture) {
      if (String(ligne.depuis) <= date) {
        age = Number(ligne.echelle_des_instituteurs);
      }
    }
  } else if (parametres.age_ouverture_instituteurs_par_naissance !== undefined) {
    age = ageParNaissance(carriere, parametres.age_ouverture_instituteurs_par_naissance);
    for (const ligne of parametres.services_instituteurs_par_liquidation ?? []) {
      if (String(ligne.liquidations_depuis) <= date) {
        annees = Number(ligne.ans) + Number(ligne.mois) / 12;
      }
    }
  } else {
    const derogation = moteur.agesCategorieActive.derogation(
      CLASSEMENT_DE_L_INSTITUTEUR, carriere.generation);
    if (derogation === null) {
      return null;
    }
    age = derogation.ageOuverture;
    annees = compter.servicesActifsRequis(moteur, services, CLASSEMENT_DE_L_INSTITUTEUR,
      statuts, derogation.servicesRequis);
  }
  if (age === null || !(annees > 0)) {
    return null;
  }
  if (anneesSurLEchelle(services, parametres) + EPSILON < annees) {
    return null;
  }
  return age;
}

/**
 * Les années servies sur l'échelle jusqu'au départ : « à temps complet »
 * avant le décret n° 85-586 (article 2 du décret n° 80-7), puis le temps
 * partiel « au prorata du temps effectivement travaillé », comme depuis le
 * temps incomplet (R. 914-123) ; la version le dit
 * (`services_echelle_a_temps_complet`).
 */
function anneesSurLEchelle(carriere, parametres) {
  const complet = parametres.services_echelle_a_temps_complet === true;
  let total = 0.0;
  for (const ligne of carriere.lignes) {
    if (ligne.annee > carriere.anneeLiquidation || ligne.affiliation !== STATUT_DE_L_INSTITUTEUR
        || ligne.type_periode !== "emploi") {
      continue;
    }
    const quotite = Number(ligne.quotite ?? 1.0);
    if (complet && quotite < 1.0 - EPSILON) {
      continue;
    }
    total += (ligne.fraction_annee ?? 1.0) * (complet ? 1.0 : Math.min(1.0, quotite));
  }
  return total;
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
    return ageParNaissance(carriere, parametres.age_ouverture_par_naissance);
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
  return lignes.some((ligne) => ligne.annee === derniere && duMaitre(ligne));
}

/**
 * Ce que l'avantage ouvert est : ses dates, sa minoration, sa proratisation,
 * et les trimestres à échoir que l'invalide compte par anticipation.
 */
export class Avantage {
  constructor({ version: id, debut, fin, ageFin, minoration, proratisation, echelle = false,
    aEchoir = 0, invalide = false }) {
    this.aEchoir = aEchoir;
    this.invalide = invalide;
    this.version = id;
    this.echelle = echelle;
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
  const periode = periodeDuPublic(moteur, carriere);
  // L'enseignant public radié pour invalidité n'a pas de décote (L. 14, I).
  if (periode === null
      || invalidite.retraitePourInvalidite(moteur, FONCTION_PUBLIQUE, carriere) !== null) {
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
 * La carrière de l'enseignant titulaire du public que serait le maître : ses
 * services de maître servis dans un emploi sédentaire de l'État, et, quand
 * il remplit la condition de l'échelle (`echelle`), ceux sur l'échelle dans
 * l'emploi d'instituteur, de catégorie active ; ce que la minoration du
 * public lit (R. 914-125), et le départ du parent de trois enfants.
 */
function enseignantDuPublic(carriere, echelle) {
  const emplois = {
    [STATUT_DU_MAITRE]: ENSEIGNANT_DU_PUBLIC,
    [STATUT_DE_L_INSTITUTEUR]: echelle ? INSTITUTEUR_DU_PUBLIC : ENSEIGNANT_DU_PUBLIC,
  };
  const emploi = (statut) => emplois[statut] ?? statut;
  return carriere.avecLignes(carriere.lignes.map((ligne) => (
    ligne.affiliation in emplois || ligne.mois_des_statuts.length > 0
      ? new AnneeCarriere({
        ...ligne, affiliation: emploi(ligne.affiliation),
        mois_des_statuts: ligne.mois_des_statuts
          .map(([statut, ...mois]) => [emploi(statut), ...mois]),
      }) : ligne)));
}

/** La période du régime des fonctionnaires de l'État au départ ; null sans elle. */
function periodeDuPublic(moteur, carriere) {
  if (!moteur.catalogue.contient(FONCTION_PUBLIQUE)) {
    return null;
  }
  return periodeDeLiquidation(moteur.catalogue.obtenir(FONCTION_PUBLIQUE),
    carriere.dateLiquidation) ?? null;
}

/** L'incapacité permanente d'exercer, que la commission de réforme constate. */
function incapable(carriere, parametres) {
  return (parametres.dispenses_d_age?.cas ?? []).includes("incapacite_permanente")
    && carriere.radiationPourInvalidite !== null
    && carriere.radiationPourInvalidite !== undefined;
}

/**
 * Le cas qui rend l'âge inopposable au départ, ou null (`dispenses_d_age` de
 * la version) : l'incapacité permanente ; le parent de trois enfants, dont
 * la fiche du fonctionnaire dit les conditions (L. 24, I, 3°, et R. 37 ; III
 * de l'article 44 de la loi n° 2010-1330), ou d'un enfant invalide à 80 % ;
 * le conjoint infirme au départ,
 * de la femme seule jusqu'en 2006 (« aux femmes et aux mères de famille »),
 * de tout maître depuis (L. 24, I, 4°).
 */
export function dispense(moteur, carriere, parametres, jumeau) {
  const dispenses = parametres.dispenses_d_age;
  const date = dateDEffet(carriere);
  if (dispenses === undefined || dispenses === null || date === null
      || (dispenses.depuis !== undefined && String(dispenses.depuis) > date)) {
    return null;
  }
  const cas = new Set(dispenses.cas);
  if (incapable(carriere, parametres)) {
    return "incapacite_permanente";
  }
  if (cas.has("trois_enfants")) {
    const periode = periodeDuPublic(moteur, jumeau);
    const parent = periode === null ? null
      : ouvrir.departParentTroisEnfants(moteur, periode, jumeau);
    // Les conditions réunies au départ : le troisième enfant né après, ou
    // l'invalidité reconnue après, ne dispense de rien. La mère d'un enfant
    // invalide à 80 % l'est au même 3° (`enfant_invalide`).
    if (parent !== null && parent.ageOuverture <= carriere.age_liquidation + EPSILON) {
      return parent.motif;
    }
  }
  // Le conjoint, marié au départ, infirme depuis.
  const conjoint = carriere.conjoint;
  const infirmite = conjoint?.invalidite ?? null;
  if (infirmite !== null && String(infirmite) <= date
      && (conjoint.mariage === null || conjoint.mariage === undefined
        || String(conjoint.mariage) <= date)
      && (cas.has("conjoint_infirme")
        || (cas.has("conjoint_infirme_de_la_femme") && carriere.sexe === "F"))) {
    return "conjoint_infirme";
  }
  return null;
}

/** Le premier jour du mois `date`, AAAA-MM-01. */
function premierJour(date) {
  return `${String(date.annee).padStart(4, "0")}-${String(date.mois).padStart(2, "0")}-01`;
}

/**
 * L'âge où le régime général sert le taux plein à l'inapte et à l'ex-invalide
 * (L. 351-8, 2° ; fiche `inaptitude_au_travail`), lu dans la version de la
 * date où il le servirait ; null quand le maître n'est ni l'un ni l'autre.
 * Le maître dont le contrat est résilié pour invalidité est présumé inapte
 * pour les pensions qui prennent effet après la lettre du 29 avril 2013
 * (`invalidite.inaptePresume`, lot du 4 décembre, Q23) ; `juge`, quand il est
 * dit, est le jour où la présomption s'apprécie, sinon celui de la pension.
 */
function ageDeLInapte(moteur, carriere, juge = null) {
  if (!moteur.invalidites.regimes("inaptitude").has(REGIME_GENERAL)) {
    return null;
  }
  let jour = dateDEffet(carriere);
  let age = null;
  // L'âge de la version du départ date une liquidation, dont la version
  // peut en dire un autre : l'âge légal de 2011 pour un départ de 2008.
  // L'inaptitude se lit dans la version où l'âge se fixe : celle de 2015
  // reconnaît l'incapacité de 50 % d'un maître parti avant.
  let lue = null;
  for (let tour = 0; tour < 4 && jour !== null; tour += 1) {
    lue = moteur.invalidites.version("inaptitude", jour);
    if (lue === null) {
      return null;
    }
    let suivant = Math.max(carriere.age_liquidation,
      invalidite.ageDeLaFiche(moteur, carriere, lue.parametres.age));
    // Présumé, au plus tôt au premier mois qui suit la lettre ; le test
    // final tranche, dans la version où l'âge se fixe.
    const depuis = lue.parametres.inapte_presume?.[REGIME_GENERAL]?.depuis;
    if (!invalidite.reconnuInapte(carriere, lue) && depuis !== undefined
        && carriere.radiationPourInvalidite !== null
        && carriere.radiationPourInvalidite !== undefined) {
      suivant = Math.max(suivant, carriere.ageAu(premierMoisDepuis(String(depuis))));
    }
    if (age !== null && Math.abs(suivant - age) <= EPSILON) {
      break;
    }
    age = suivant;
    jour = premierJour(carriere.dateDeLAge(age));
  }
  if (lue === null) {
    return null;
  }
  return invalidite.reconnuInapte(carriere, lue)
    || invalidite.inaptePresume(carriere, lue, REGIME_GENERAL, juge ?? jour) ? age : null;
}

/**
 * L'âge où l'avantage cesse : le premier où la décote du régime général
 * serait la plus proche de la minoration, la plus faible à égalité ; sans
 * minoration, celui du taux plein. Le taux plein de l'inapte et de
 * l'ex-invalide en est un, « à quelque titre que ce soit » (circulaire Cnav
 * 36/87) : la décote y est nulle.
 */
function ageDeLaFin(moteur, carriere, trimestres, requis, minoration, juge = null) {
  const periode = periodeDeLiquidation(moteur.catalogue.obtenir(REGIME_GENERAL),
    carriere.dateLiquidation);
  const [coefficient, ageAnnulation] = liquider.decoteOpposable(
    moteur, periode, carriere, carriere.anneeLiquidation);
  const inapte = ageDeLInapte(moteur, carriere, juge);
  // La décote « applicable à leur pension de vieillesse du régime général »
  // (R. 914-127) ne se lit qu'à l'âge où ce régime liquide : le maître de
  // l'échelle qui part avant ne cesse pas d'être servi plus tôt.
  let debut = Math.max(carriere.age_liquidation, ouvrir.ageOuverture(moteur, periode, carriere));
  // L'inapte part à son âge, que l'âge d'ouverture lu au départ ne dit pas :
  // soixante-deux ans depuis le 1er septembre 2023 (L. 351-1-5).
  if (inapte !== null) {
    debut = Math.min(debut, Math.max(carriere.age_liquidation, inapte));
  }
  if (!coefficient || ageAnnulation === null || ageAnnulation === undefined) {
    return debut;
  }
  let retenu = debut;
  let ecart = Infinity;
  let decoteRetenue = Infinity;
  for (let mois = 0; debut + mois / 12 <= ageAnnulation + EPSILON; mois += 1) {
    const age = debut + mois / 12;
    const decote = inapte !== null && age + EPSILON >= inapte ? 0.0
      : coefficient * liquider.trimestresDeDecote(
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
  // Qui n'a pas enseigné une année n'a ni salaire ni droit que l'avantage liquide.
  if (parametres.services_requis_ans === undefined
      || carriere.dureeDeService([...STATUTS_DU_MAITRE], carriere.anneeLiquidation) === 0) {
    return null;
  }
  // Le maître en incapacité permanente n'a pas de durée à justifier (décret
  // n° 80-7, article 1er, troisième alinéa ; R. 914-121, 2°).
  const sansDuree = incapable(carriere, parametres)
    && parametres.dispenses_d_age.incapacite_sans_duree_de_services === true;
  // Le service national y compte depuis 1981 (décret n° 80-7, article 4, 3° ;
  // R. 914-122, 2°).
  const appel = compter.anneesDeServiceMilitaire(auTitreDesServices(moteur, carriere));
  const ageDesServices = servicesDeLAvantage(moteur, carriere).ageDeService(
    [...STATUTS_DU_MAITRE], Number(parametres.services_requis_ans) - appel);
  if (!sansDuree
      && (ageDesServices === null || ageDesServices > carriere.age_liquidation + EPSILON)) {
    return null;
  }
  // Le maître doit être sous contrat ou agréé quand il demande l'avantage
  // (R. 914-120) : sa dernière activité est celle de maître.
  if (!sousContratAuDepart(carriere)) {
    return null;
  }
  // L'échelle des instituteurs ouvre plus tôt ; le maître qui en remplit
  // la condition part au plus tôt des deux âges.
  const commun = ageDOuverture(moteur, carriere, parametres);
  const instituteur = ageDeLInstituteur(moteur, carriere, parametres);
  const ouvert = (age) => age !== null && carriere.age_liquidation + EPSILON >= age;
  const echelle = instituteur !== null;
  // L'enseignant titulaire du public né la même année : l'instituteur, de
  // catégorie active, pour le maître de l'échelle ; ses services y sont
  // lus comme ceux de cet emploi, où ses congés en sont.
  const jumeau = enseignantDuPublic(servicesDuMaitre(carriere), echelle);
  if (!ouvert(commun) && !ouvert(instituteur)
      && dispense(moteur, carriere, parametres, jumeau) === null) {
    return null;
  }
  // La durée tous régimes du départ, et celle que le régime général demande
  // à la génération : ce qui date la fin, sans liquider.
  const trimestres = carriere.trimestresActuels;
  const periodeGenerale = periodeDeLiquidation(moteur.catalogue.obtenir(REGIME_GENERAL),
    carriere.dateLiquidation);
  const [requis] = ouvrir.dureeRequise(moteur, periodeGenerale, carriere);
  const minoration = parametres.minoration === "enseignant_titulaire_du_public"
    ? minorationDuPublic(moteur, jumeau, trimestres) : 0.0;
  const ageFin = ageDeLaFin(moteur, carriere, trimestres, requis, minoration);
  const fin = carriere.dateDeLAge(ageFin);
  if (fin.rang <= carriere.dateLiquidation.rang) {
    return null;
  }
  // Les trimestres à échoir se comptent au jour où l'avantage se liquide :
  // avant la lettre du 29 avril 2013, sans la présomption d'inaptitude, que
  // la fin, appréciée au jour de la pension du régime général, lit.
  const echeance = anticipe(carriere, parametres)
    ? carriere.dateDeLAge(ageDeLaFin(moteur, carriere, trimestres, requis, minoration,
      premierJour(carriere.dateLiquidation)))
    : null;
  return new Avantage({
    version: lue.id, debut: carriere.dateLiquidation, fin, ageFin, minoration,
    proratisation: parametres.trimestres_de_proratisation ?? null, echelle,
    aEchoir: echeance !== null
      ? Math.floor((echeance.rang - carriere.dateLiquidation.rang) / 3) : 0,
    invalide: bornePourLInvalide(carriere, parametres),
  });
}

/**
 * Le maître dont le contrat est résilié pour invalidité, imputable au service
 * ou non, depuis la date de `trimestres_a_echoir_de_l_invalide` (faits
 * générateurs du 1er septembre 2005, décret n° 2005-1404, article 5) : son
 * avantage se calcule « en prenant en compte par anticipation les trimestres
 * à échoir jusqu'à l'âge » du taux plein (décret n° 78-252, article 4-3, puis
 * R. 914-135).
 */
function anticipe(carriere, parametres) {
  const depuis = parametres.trimestres_a_echoir_de_l_invalide?.depuis;
  const radiation = carriere.radiationPourInvalidite;
  return depuis !== undefined && radiation !== null && radiation !== undefined
    && premierJour(radiation.date) >= String(depuis);
}

/**
 * Le montant annuel de l'avantage : la liquidation « pour les assurés âgés
 * de soixante-cinq ans », celle du départ sans décote ni coefficient
 * d'anticipation, du régime général et des complémentaires, au titre des seuls
 * services de maître (`auTitreDesServices`), minorée. De 2005
 * à juillet 2006, la base se proratise « sur la base de 160 trimestres »
 * (instruction du ministère), lue comme un plafond de la durée de la
 * génération (lot du 4 décembre, Q96).
 */
export function chiffrer(moteur, carriere, avantage, quand = null) {
  const contexte = new liquidation.Contexte(moteur, ["decote_surcote"]);
  const services = auTitreDesServices(moteur, carriere);
  const pleine = liquidation.liquider(liquidation.demandeDeDepart(services),
    new liquidation.Etat(services), contexte);
  const requis = pleine.pensions.requis;
  const proratisation = avantage.proratisation;
  const parametres = version(moteur, carriere)?.parametres;
  const deduite = parametres?.pension_d_invalidite_deduite === true
    ? pensionDInvaliditeAuDepart(moteur, carriere) : null;
  const enfants = parametres?.majorations_pour_enfants_des_complementaires === true
    ? majorationsDesComplementaires(pleine, quand) : new Map();
  const etapes = parametres?.majorations_pour_enfants_des_complementaires === true
    ? etapesDeLaCharge(pleine) : [];
  const generale = majorationDuRegimeGeneral(pleine);
  let brut = 0.0;
  const termes = [];
  // Ce que chaque régime apporte au brut, et sa pension : la revalorisation
  // de l'avantage servi les suit (`revaloriser`).
  const parts = [];
  for (const pension of pleine.regimes) {
    if (!REGIMES_DE_L_AVANTAGE.has(pension.regime)) {
      continue;
    }
    const brutAvant = brut;
    const noter = () => {
      if (brut !== brutAvant) {
        parts.push({ pension, part: brut - brutAvant });
      }
    };
    let montant = pension.montant;
    // La majoration de 10 % du parent de trois enfants (L. 351-12) suit la
    // base du régime général, quelle que soit sa durée.
    const taux = pension.regime === REGIME_GENERAL && montant > 0 ? generale / montant : 0.0;
    const majorer = (base) => base * (1.0 + taux);
    const dont = (base) => (taux > 0 ? ` (dont ${(base * taux).toFixed(2)} € de majoration `
      + "de 10 % pour trois enfants)" : "");
    const majoration = enfants.get(pension.regime) ?? 0.0;
    if (majoration !== 0.0) {
      // R. 914-124, c) : les droits complémentaires comptent « les
      // majorations pour enfants » de l'institution.
      montant += majoration;
      brut += montant;
      termes.push(`${pension.regime} ${montant.toFixed(2)} € (dont `
        + `${majoration.toFixed(2)} € de majoration pour enfants`
        + `${etapes.length > 0 ? ", enfants à charge compris" : ""})`);
      noter();
      continue;
    }
    const aEchoir = avantage.aEchoir;
    if (pension.regime === REGIME_GENERAL && aEchoir > 0) {
      // Les trimestres à échoir de l'invalide s'ajoutent à sa durée au
      // régime général, celle qui proratise sa base, sur le dénominateur de
      // la proratisation ou les 160 trimestres de l'instruction de 2005.
      const general = pleine.releve.durees.trimestresParRegime.get(REGIME_GENERAL) ?? 0;
      const periode = periodeDeLiquidation(moteur.catalogue.obtenir(REGIME_GENERAL),
        carriere.dateLiquidation);
      const [prorata] = liquider.dureeProratisation(moteur, periode, carriere, requis);
      const sur = proratisation ?? prorata;
      const propre = Math.min(general, prorata) / prorata;
      const acquis = montant;
      montant *= propre > 0 ? (Math.min(general + aEchoir, sur) / sur) / propre : 0.0;
      const avant = montant;
      montant = majorer(montant);
      const servi = deduite !== null ? Math.max(0.0, montant - deduite) : montant;
      termes.push(`${pension.regime} ${acquis.toFixed(2)} € (${general} trimestres et `
        + `${aEchoir} à échoir, sur ${sur} : ${avant.toFixed(2)} €)${dont(avant)}`
        + (deduite !== null ? ` sous déduction de la pension d'invalidité `
          + `${deduite.toFixed(2)} €` : ""));
      brut += servi;
      noter();
      continue;
    }
    if (pension.regime === REGIME_GENERAL && proratisation !== null && requis > 0) {
      // L'instruction de 2005, lue comme un plafond (lot du 4 décembre, Q96) :
      // la durée de proratisation de la génération (R. 351-6), 160 au plus ;
      // le numérateur reste la durée au seul régime général. Sans effet tant
      // qu'aucune génération liquidée de 2005 à juillet 2006 ne passe 160.
      const general = pleine.releve.durees.trimestresParRegime.get(REGIME_GENERAL) ?? 0;
      const periode = periodeDeLiquidation(moteur.catalogue.obtenir(REGIME_GENERAL),
        carriere.dateLiquidation);
      const [prorata] = liquider.dureeProratisation(moteur, periode, carriere, requis);
      if (prorata > proratisation) {
        const propre = Math.min(general, prorata) / prorata;
        const instruite = Math.min(general, proratisation) / proratisation;
        const acquis = montant;
        montant *= propre > 0 ? instruite / propre : 0.0;
        const avant = montant;
        montant = majorer(montant);
        termes.push(`${pension.regime} ${acquis.toFixed(2)} € (${general} trimestres sur `
          + `${proratisation} au lieu de ${prorata} : ${avant.toFixed(2)} €)${dont(avant)}`
          + (deduite !== null ? ` sous déduction de la pension d'invalidité `
            + `${deduite.toFixed(2)} €` : ""));
        brut += deduite !== null ? Math.max(0.0, montant - deduite) : montant;
        noter();
        continue;
      }
    }
    if (pension.regime === REGIME_GENERAL && deduite !== null) {
      // « sous déduction du montant de cette pension » : l'avantage de base
      // seul (article 5), jamais au-dessous de zéro.
      const avant = montant;
      montant = majorer(montant);
      const servi = Math.max(0.0, montant - deduite);
      termes.push(`${pension.regime} ${montant.toFixed(2)} €${dont(avant)} sous déduction de `
        + `la pension d'invalidité ${deduite.toFixed(2)} €`);
      brut += servi;
      noter();
      continue;
    }
    const avant = montant;
    montant = majorer(montant);
    brut += montant;
    termes.push(`${pension.regime} ${montant.toFixed(2)} €${dont(avant)}`);
    noter();
  }
  const minoration = avantage.minoration;
  let montant = brut * (1.0 - minoration);
  let borne = "";
  const traitement = avantage.invalide ? traitementDeLInvalide(moteur, carriere) : null;
  if (traitement !== null) {
    // R. 914-136 : au moins la moitié du traitement dès 60 % d'invalidité,
    // jamais plus que le traitement.
    const minimum = version(moteur, carriere).parametres.minimum_de_l_invalide;
    const taux = carriere.radiationPourInvalidite.taux;
    const plancher = Number(minimum.part_du_traitement) * traitement;
    if (taux !== null && Number(taux) + 1e-9 >= Number(minimum.taux_d_invalidite)
        && montant < plancher) {
      montant = plancher;
      borne = `, porté à ${(100 * Number(minimum.part_du_traitement)).toFixed(0)} % du `
        + `traitement de ${traitement.toFixed(2)} € (invalidité de ${Number(taux)} %)`;
    }
    if (montant > traitement) {
      montant = traitement;
      borne = `, ramené au traitement de ${traitement.toFixed(2)} €`;
    }
  }
  const detail = `avantage temporaire (${avantage.version}) : ${termes.join(" + ")}`
    + (minoration > 0 ? ` × (1 − ${(100 * minoration).toFixed(3)} %)` : "")
    + borne
    + `, du ${avantage.debut} au ${avantage.fin}`;
  return { brut, montant, borne: borne !== "", detail, parts, etapes };
}

/**
 * Les dates où la majoration pour enfants à charge des complémentaires change
 * (`a_charge` des majorations pour enfants de la liquidation), la première,
 * celle de la date d'effet, ôtée : celles où l'enfant cesse d'être à charge.
 */
function etapesDeLaCharge(pleine) {
  const dates = new Set();
  for (const avantage of pleine.avantages) {
    if (avantage.code === MAJORATION_ENFANTS) {
      for (const [depuis] of (avantage.a_charge ?? []).slice(1)) {
        dates.add(String(depuis));
      }
    }
  }
  return [...dates].sort();
}

/**
 * La date de fin de charge (`etapesDeLaCharge`) dont l'étape sert le mois
 * `mois`, undefined avant la première : la majoration « est supprimée à
 * compter du 1er jour du mois [...] qui suit le 18ème anniversaire »
 * (circulaire Agirc-Arrco 2020-02-DRJ, I.2.2), servie donc le mois de
 * l'anniversaire, celui né un 1er compris.
 */
function etapeDuMois(etapes, mois) {
  const jour = premierJour(mois);
  return etapes.filter((date) => (date.length === 7 ? `${date}-01` : date) < jour).at(-1);
}

/**
 * Chaque étape de l'avantage après le départ, chiffrée une fois : son montant
 * en euros du départ, et sa revalorisation (`revaloriser`), par date de fin
 * de charge.
 */
function etapesChiffrees(moteur, carriere, avantage) {
  const chiffrees = new Map();
  return (quand) => {
    if (!chiffrees.has(quand)) {
      const suivant = chiffrer(moteur, carriere, avantage, quand);
      chiffrees.set(quand, { montant: suivant.montant,
        revalorise: revaloriser(moteur, avantage, suivant.parts) });
    }
    return chiffrees.get(quand);
  };
}

/**
 * Les majorations pour enfants que les complémentaires de l'avantage servent
 * à la date d'effet, ou à `quand` (AAAA-MM-JJ), régime par régime
 * (`partsDeLaMajoration`), celle des enfants à charge comprise, qui cesse
 * quand l'enfant ne l'est plus (`etapesDeLaCharge`, un palier de plus) :
 * depuis le 29 juillet 2006, l'avantage complémentaire les compte (décret
 * n° 2006-933, article 5, c), puis R. 914-124, c) ;
 * `majorations_pour_enfants_des_complementaires`). Celle du régime général
 * entre dans l'avantage de base (`majorationDuRegimeGeneral`).
 */
function majorationsDesComplementaires(pleine, quand = null) {
  const parts = new Map();
  for (const [code, part] of partsDeLaMajoration(pleine.avantages, quand)) {
    if (REGIMES_DE_L_AVANTAGE.has(code) && code !== REGIME_GENERAL) {
      parts.set(code, (parts.get(code) ?? 0.0) + part);
    }
  }
  return parts;
}

/**
 * La majoration de 10 % du parent de trois enfants que le régime général
 * sert à la date d'effet de la liquidation « pour les assurés âgés de
 * soixante-cinq ans » (L. 351-12 depuis 1985, l'ancien code avant), sans
 * celle des enfants à charge ; elle suit dans les 7 % du régime additionnel,
 * assis sur l'avantage, et le plancher de l'invalide peut l'absorber : depuis
 * 1980, l'avantage de base est « liquidé selon les règles suivies par le
 * régime général » (décret n° 80-7, article 5, puis R. 914-124) ; il remplace
 * jusqu'au taux plein la pension du régime général, qui la comprend. Lecture
 * retenue et déclarée (lot du 4 décembre, Q75) : le « toutefois » ne borne
 * que la durée ; la question va à la Caisse des dépôts.
 */
function majorationDuRegimeGeneral(pleine) {
  let part = 0.0;
  for (const [code, montant] of partsDeLaMajoration(pleine.avantages, null, false)) {
    if (code === REGIME_GENERAL) {
      part += montant;
    }
  }
  return part;
}

/**
 * Le maître dont le contrat est résilié pour invalidité depuis la date de
 * `minimum_de_l_invalide` (faits générateurs du 1er septembre 2005) : son
 * avantage « ne peut être inférieur à 50 % du traitement » dès 60 %
 * d'invalidité, et « en aucun cas » les prestations du maître invalide ne
 * passent ce traitement (décret n° 78-252, article 4-4, puis R. 914-136).
 */
function bornePourLInvalide(carriere, parametres) {
  const depuis = parametres.minimum_de_l_invalide?.depuis;
  const radiation = carriere.radiationPourInvalidite;
  return depuis !== undefined && radiation !== null && radiation !== undefined
    && premierJour(radiation.date) >= String(depuis);
}

/**
 * Le traitement « afférent à l'indice détenu dans l'échelle de rémunération »
 * (R. 914-136), en euros par an : celui de la dernière année de service du
 * maître des dix ans qui précèdent le départ, le congé compris, ramené à
 * l'année pleine et au temps complet, primes ôtées (`parts`
 * de `primes.js`) ; null sans elle. Le modèle ne suit pas les indices : la
 * condition des six mois sur l'indice n'est pas lue.
 */
function traitementDeLInvalide(moteur, carriere) {
  const statuts = new Set(STATUTS_DU_MAITRE);
  const table = primesSoumises(moteur.macro.paquet);
  for (let annee = carriere.anneeLiquidation; annee >= carriere.anneeLiquidation - 10;
    annee -= 1) {
    const ligne = carriere.lignesDe(annee).filter((l) => statuts.has(l.affiliation)
      && l.cotise && l.fraction_annee > 0 && l.revenu > 0).at(-1);
    if (ligne !== undefined) {
      const part = table.parts(ligne.affiliation, annee, ligne.part_primes ?? 0.0).traitement;
      return ligne.revenu * part / (ligne.fraction_annee * (ligne.quotite || 1.0));
    }
  }
  return null;
}

/**
 * La pension d'invalidité que le régime général sert au maître le mois où
 * l'avantage part, en euros par an (L. 310, puis L. 341-4 : la part du salaire
 * annuel moyen de sa catégorie, dite ou présumée) ; null sans elle.
 */
function pensionDInvaliditeAuDepart(moteur, carriere) {
  const pension = carriere.pensionDInvalidite;
  const jour = dateDEffet(carriere);
  if (pension === null || jour === null || pension.debut.rang > carriere.dateLiquidation.rang) {
    return null;
  }
  const regime = invalidite.regimeDeLaPensionDInvalidite(moteur, carriere);
  const lue = moteur.invalidites.version("substitution", jour);
  if (regime === null || lue === null) {
    return null;
  }
  // Sous contrat au départ (R. 914-120), le maître exerçait avec sa pension
  // une activité rémunérée : la première catégorie (L. 310, 1° ; L. 341-4),
  // quand la saisie n'en dit pas d'autre.
  const categorie = carriere.pensionDInvalidite.categorie
    ?? invalidite.CATEGORIE_DE_QUI_TRAVAILLE;
  const [montant] = invalidite.pensionDInvaliditeServie(moteur, carriere, regime,
    Number(lue.parametres.taux_des_categories[categorie - 1]),
    Number(lue.parametres.annees_du_salaire_moyen), carriere.dateLiquidation);
  return montant;
}

/**
 * L'avantage, en prestation temporaire du résultat (`temporaire.js`) : servi
 * du premier mois de l'avantage au mois qui précède sa fin, en euros de
 * chaque mois servi : la mensualité de son départ, revalorisée comme les
 * pensions qu'il remplace (`revaloriser`) ; null sans avantage.
 */
export function prestation(moteur, carriere, _sortie = null) {
  const avantage = examiner(moteur, carriere);
  if (avantage === null) {
    return null;
  }
  const { brut, montant, borne, detail, parts, etapes } = chiffrer(moteur, carriere, avantage);
  const revalorise = revaloriser(moteur, avantage, parts);
  // La majoration de l'enfant à charge cesse à la date où il ne l'est plus :
  // de là, l'avantage chiffré sans elle, mené de même (R. 914-124, c)).
  const suivante = etapesChiffrees(moteur, carriere, avantage);
  const coefficient = etapes.length === 0 || !(montant > 0) ? revalorise : (mois) => {
    const quand = etapeDuMois(etapes, mois);
    if (quand === undefined) {
      return revalorise(mois);
    }
    const suivant = suivante(quand);
    return suivant.montant * suivant.revalorise(mois) / montant;
  };
  const servies = etapes.filter((date) => etapeDuMois([date], avantage.fin) !== undefined);
  const cesse = servies.length > 0 ? `, la majoration pour enfants à charge servie `
    + `jusqu'au mois de la fin de charge, le ${servies.join(", le ")}` : "";
  return pendantLAvantage(CODE_DE_L_AVANTAGE, avantage, montant,
    borne ? 1.0 : 1.0 - avantage.minoration, borne ? montant : brut,
    `${detail}${cesse}, revalorisé comme les pensions du régime général et des `
      + "complémentaires qu'il remplace (lecture déclarée, lot du 4 décembre, Q76)",
    coefficient);
}

/**
 * Le coefficient qui mène l'avantage de son premier mois au mois `mois` : la
 * moyenne de ceux des pensions qu'il remplace, chacune menée par la règle de
 * son régime (`menerAuMois`), pondérée par ce qu'elle apporte à l'avantage
 * (`parts` de `chiffrer`) ; la base « liquidée selon les règles suivies par le
 * régime général » comme sa pension, l'avantage complémentaire comme les
 * points de l'institution. Aucun texte lu ne dit comment l'État revalorise
 * l'avantage servi : il le revalorise comme les pensions qu'il remplace
 * jusqu'au taux plein, lecture retenue et déclarée (lot du 4 décembre, Q76) ;
 * la question va à la Caisse des dépôts. La minoration, la déduction de la
 * pension d'invalidité et les bornes du traitement de l'invalide, fixées au
 * départ, suivent le même coefficient.
 */
function revaloriser(moteur, avantage, parts) {
  const pensions = parts.filter((p) => p.part > 0 && p.pension.montant > 0);
  const poids = pensions.reduce((somme, p) => somme + p.part, 0.0);
  const coefficients = new Map();
  return (mois) => {
    if (pensions.length === 0 || !(poids > 0) || mois.rang <= avantage.debut.rang) {
      return 1.0;
    }
    if (!coefficients.has(mois.rang)) {
      const menees = menerAuMois(moteur, pensions.map((p) => p.pension), avantage.debut, mois);
      let somme = 0.0;
      pensions.forEach((p, i) => {
        somme += p.part * menees[i] / p.pension.montant;
      });
      coefficients.set(mois.rang, somme / poids);
    }
    return coefficients.get(mois.rang);
  };
}

/**
 * Une prestation servie chaque mois de l'avantage, à la mensualité de
 * `montant` par an au départ, menée à chaque mois par `coefficient` (en euros
 * du mois servi), ou fixe sans lui ; un palier par mensualité.
 */
function pendantLAvantage(code, avantage, montant, taux, base, detail, coefficient = null) {
  const mois = avantage.fin.rang - avantage.debut.rang;
  const parAnnee = new Map();
  const paliers = [];
  let total = 0.0;
  for (let k = 0; k < mois; k += 1) {
    const courant = avantage.debut.plusMois(k);
    const facteur = coefficient === null ? 1.0 : coefficient(courant);
    const mensualite = montant / 12 * facteur;
    total += mensualite;
    parAnnee.set(courant.annee, (parAnnee.get(courant.annee) ?? 0.0) + mensualite);
    const dernier = paliers.at(-1);
    if (dernier && Math.abs(dernier.mensualite - mensualite) <= EPSILON) {
      dernier.au = courant;
    } else {
      paliers.push({ du: courant, au: courant, taux, base: base * facteur, mensualite });
    }
  }
  const annuites = [...parAnnee.entries()].sort((a, b) => a[0] - b[0]);
  return {
    code, regime: "retrep", version: avantage.version,
    debut: avantage.debut, fin: avantage.fin, mois,
    paliers, annuites, total, detail,
  };
}

/**
 * La rente viagère d'invalidité du maître dont le contrat est résilié pour une
 * invalidité imputable au service (décret n° 78-252, articles 4 et 4-1, puis
 * R. 914-114, R. 914-133 et R. 914-134), depuis les faits générateurs du
 * 1er septembre 2005 (`rente_viagere_d_invalidite`) : le taux d'invalidité, à
 * tout taux, du traitement de l'invalide (les 60 % « rémunérables » du texte
 * ne visent que le relèvement de l'attentat, comme dans L. 28 du code des
 * pensions qu'il recopie), la part au-delà de l'indice majoré
 * 681 revalorisé comptant pour le tiers et rien au-delà de dix fois cet
 * indice (`invalidite.renteViagereDInvalidite`). « Ajoutée aux avantages
 * temporaires de retraite », elle ne porte pas le revenu au-delà du
 * traitement. Servie ici pendant l'avantage, en prestation temporaire ; la
 * rente servie à vie après lui n'est pas encore comptée. null sans elle.
 */
export function prestationDeLaRente(moteur, carriere, _sortie = null) {
  const avantage = examiner(moteur, carriere);
  if (avantage === null) {
    return null;
  }
  const regle = version(moteur, carriere)?.parametres?.rente_viagere_d_invalidite;
  const radiation = carriere.radiationPourInvalidite;
  if (regle === undefined || radiation === null || radiation === undefined
      || !radiation.imputable || radiation.taux === null
      || premierJour(radiation.date) < String(regle.depuis)) {
    return null;
  }
  const traitement = traitementDeLInvalide(moteur, carriere);
  if (traitement === null) {
    return null;
  }
  const valeur = moteur.minimumGaranti.valeurDUnIndice(Number(regle.indice_du_seuil),
    carriere.anneeLiquidation);
  const seuil = valeur !== null ? valeur[0] : traitement;
  const taux = Number(radiation.taux) / 100;
  const rente = invalidite.renteViagereDInvalidite(traitement, taux, seuil);
  const { montant: servi, etapes } = chiffrer(moteur, carriere, avantage);
  const montant = Math.min(rente, Math.max(0.0, traitement - servi));
  // L'avantage qui perd la majoration de l'enfant à charge laisse plus de
  // place sous le traitement : la rente le comble, à chaque étape.
  const suivante = etapesChiffrees(moteur, carriere, avantage);
  const parEtape = (mois) => {
    const quand = etapeDuMois(etapes, mois);
    return quand === undefined ? montant
      : Math.min(rente, Math.max(0.0, traitement - suivante(quand).montant));
  };
  const plus = etapes.length === 0 ? montant
    : Math.max(montant, ...etapes.map((date) => Math.min(rente,
      Math.max(0.0, traitement - suivante(date).montant))));
  if (plus <= 0) {
    return null;
  }
  const detail = `rente viagère d'invalidité (${avantage.version}) : ${Number(radiation.taux)} % `
    + `du traitement de ${traitement.toFixed(2)} € (seuil de l'indice `
    + `${Number(regle.indice_du_seuil)} : ${seuil.toFixed(2)} €), ${rente.toFixed(2)} €`
    + (montant < rente ? `, ramenée à ${montant.toFixed(2)} €, ce que l'avantage de `
      + `${servi.toFixed(2)} € laisse sous le traitement` : "")
    + `, servie avec l'avantage du ${avantage.debut} au ${avantage.fin}`;
  return pendantLAvantage(CODE_DE_LA_RENTE, avantage, plus, 1.0, plus, detail,
    etapes.length === 0 ? null : (mois) => parEtape(mois) / plus);
}

/**
 * La majoration spéciale du maître invalide « dans l'obligation d'avoir
 * recours d'une manière constante à l'assistance d'une tierce personne pour
 * accomplir les actes ordinaires de la vie » (décret n° 78-252, article 4-4,
 * puis R. 914-136), depuis les faits générateurs du 1er septembre 2005
 * (`majoration_pour_tierce_personne`) : invalidité imputable au service ou
 * non, à tout taux (Conseil d'État, 6 décembre 2006, n° 258659, sur L. 30).
 * Son montant, celui de L. 30 puis L. 30 bis du code des pensions : la valeur
 * de l'indice majoré 227 au 1er janvier 2004, revalorisée comme les pensions,
 * à l'année du départ. Elle est « perçue en toutes circonstances
 * indépendamment » du plafond du traitement. Servie ici pendant l'avantage,
 * en prestation temporaire ; au-delà, pas encore. null sans elle.
 */
export function prestationDeLaMajoration(moteur, carriere, _sortie = null) {
  const avantage = examiner(moteur, carriere);
  if (avantage === null) {
    return null;
  }
  const regle = version(moteur, carriere)?.parametres?.majoration_pour_tierce_personne;
  const radiation = carriere.radiationPourInvalidite;
  if (regle === undefined || radiation === null || radiation === undefined
      || !radiation.tiercePersonne || premierJour(radiation.date) < String(regle.depuis)) {
    return null;
  }
  const valeur = moteur.minimumGaranti.valeurDUnIndice(Number(regle.indice),
    carriere.anneeLiquidation);
  if (valeur === null || !(valeur[0] > 0)) {
    return null;
  }
  const montant = valeur[0];
  const detail = `majoration pour tierce personne (${avantage.version}) : l'indice majoré `
    + `${Number(regle.indice)} de 2004 revalorisé, ${montant.toFixed(2)} € par an, hors du `
    + `plafond du traitement, servie avec l'avantage du ${avantage.debut} au ${avantage.fin}`;
  return pendantLAvantage(CODE_DE_LA_MAJORATION, avantage, montant, 1.0, montant, detail);
}
