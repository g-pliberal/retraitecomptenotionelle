/**
 * LA CONDITION D'ANCIENNETÉ DE SERVICES d'un régime en points, et le
 * remboursement des cotisations de qui ne la remplit pas.
 *
 * L'IGRANTE : « Ils doivent, en outre, lors de la liquidation de leurs droits
 * et, au plus tard, à soixante-cinq ans, justifier de dix années de services
 * accomplis en qualité d'agent non titulaire » (arrêté du 17 février 1960,
 * article 9) ; « sont le cas échéant retenues les périodes prises en compte par
 * une ou plusieurs autres institutions de retraite visées à l'article L. 4 du
 * code de la sécurité sociale » (arrêté du 7 janvier 1963, en vigueur le 15
 * janvier 1963) ; sans elles, « le remboursement de l'ensemble des cotisations
 * qu'ils ont versées à leur compte » (article 23). Les champs de la période :
 * `services_minimum_annees`, `services_des_autres_regimes` ; l'arrêté du 12
 * janvier 1967 y ajoute les régimes spéciaux (articles 61 et 65 du décret
 * n° 46-1378), dès le 22 janvier 1967.
 */
import * as coordonner from "./coordonner.js";

/** Le jour ISO de la date d'effet, premier du mois. */
function jourDEffet(carriere) {
  const date = carriere.dateLiquidation;
  return `${String(date.annee).padStart(4, "0")}-${String(date.mois).padStart(2, "0")}-01`;
}

/** La ligne cotise-t-elle, cette année-là, au régime `code` ? */
function cotiseAu(moteur, carriere, ligne, code) {
  return ligne.cotise && coordonner.regimesDe(
    moteur, ligne, ligne.annee,
    moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
    ligne.revenu, moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
  ).includes(code);
}

/**
 * Les années de services que compte la condition, jusqu'à soixante-cinq ans :
 * celles où le statut de la ligne cotise au régime, ou y cotiserait s'il
 * existait — les services « accomplis », sans date, ceux d'avant la création
 * du régime compris —, et celles que comptent les autres régimes de
 * `autres` ([{depuis, familles}]) pour la pension qui prend effet depuis
 * `depuis` : une ligne y cotise à un régime de ces familles, ou la carrière y
 * acquiert des points, services passés compris. Une année compte au plus une
 * fois.
 */
export function anneesDeServices(moteur, carriere, droits, membres, autres = []) {
  const regime = moteur.catalogue.obtenir(membres[0]);
  const statuts = new Set();
  const derniere = regime.fermeture ?? carriere.dateLiquidation.annee;
  for (const ligne of carriere.lignes) {
    for (let annee = regime.creation; annee <= derniere; annee += 1) {
      if (membres.some((code) => moteur.affiliations.regimes(ligne.affiliation, annee)
        .includes(code))) {
        statuts.add(ligne.affiliation);
        break;
      }
    }
  }
  const effet = jourDEffet(carriere);
  const familles = new Set();
  for (const autre of autres ?? []) {
    if (effet >= String(autre.depuis)) {
      for (const famille of autre.familles) familles.add(famille);
    }
  }
  const compte = (code) => !membres.includes(code)
    && familles.has(moteur.catalogue.obtenir(code).famille);
  const ailleurs = new Set();
  if (familles.size > 0) {
    for (const [code, annee, points] of droits.points) {
      if (points > 0.0 && compte(code)) {
        ailleurs.add(annee);
      }
    }
  }
  const dansUnAutre = (ligne) => familles.size > 0 && ligne.cotise
    && coordonner.regimesDe(
      moteur, ligne, ligne.annee,
      moteur.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee),
      ligne.revenu, moteur.macro.plafond_securite_sociale.valeur(ligne.annee),
    ).some(compte);
  const soixanteCinq = carriere.annee_naissance + 65;
  // La part de l'année des soixante-cinq ans qui les précède, au jour près.
  const partAvant65 = ((carriere.mois_naissance ?? 1) - 1
    + ((carriere.jour_naissance ?? 1) - 1) / 31) / 12;
  const parAnnee = new Map();
  for (const ligne of carriere.lignes) {
    if (ligne.annee > soixanteCinq) {
      continue;
    }
    const servie = (ligne.cotise && statuts.has(ligne.affiliation))
      || ailleurs.has(ligne.annee) || dansUnAutre(ligne);
    if (!servie) {
      continue;
    }
    // « Lors de la liquidation » : l'année du départ jusqu'à la date d'effet
    // (`partRetenueLigne`) ; « au plus tard à soixante-cinq ans » : celle de
    // l'anniversaire jusqu'à lui.
    const retenue = carriere.partRetenueLigne(ligne);
    const part = ligne.annee === soixanteCinq ? Math.min(retenue, partAvant65) : retenue;
    parAnnee.set(ligne.annee, Math.min(1.0, (parAnnee.get(ligne.annee) ?? 0.0) + part));
  }
  let total = 0.0;
  for (const part of parAnnee.values()) total += part;
  return total;
}

/**
 * Les cotisations que l'agent a versées au régime `code` : sa part du taux
 * versé, sur l'assiette de la tranche, en monnaie de chaque année, sans
 * intérêt ni revalorisation (article 23), sauf quand `revalorisation` dit le
 * coefficient des cotisations d'une année (le régime additionnel des maîtres
 * du privé, `retrep.js`) ; celles de son employeur avec les siennes quand
 * `entieres` (la CPS de Polynésie, `refusDeLaCps`).
 */
export function cotisationsDeLAgent(moteur, carriere, code, revalorisation = () => 1.0,
  entieres = false) {
  const regime = moteur.catalogue.obtenir(code);
  let total = 0.0;
  for (const ligne of carriere.lignes) {
    if (!cotiseAu(moteur, carriere, ligne, code)) {
      continue;
    }
    const periode = regime.deLAnnee(ligne.annee)[0];
    if (periode === undefined || !periode.taux_cotisation_retraite) {
      continue;
    }
    const part = carriere.partRetenueLigne(ligne);
    if (part <= 0.0) {
      continue;
    }
    const pass = moteur.macro.plafond_securite_sociale.valeur(ligne.annee);
    let [basse, haute] = periode.bornesAssietteEnEuros(pass, ligne.annee);
    basse *= part;
    haute = haute === null ? null : haute * part;
    // Le revenu de la ligne, au prorata de sa part retenue avant le départ.
    const base = periode.partDuRevenu(ligne.revenu, ligne.part_primes)
      * (ligne.fraction_annee > 0.0 ? part / ligne.fraction_annee : 0.0);
    const assiette = Math.max(0.0, Math.min(base, haute ?? base) - basse);
    total += revalorisation(ligne.annee) * assiette * periode.taux_cotisation_retraite
      * (entieres ? 1.0 : periode.part_salariale);
  }
  return total;
}

/**
 * LES CINQ ANNÉES PLEINES de la CPS de Polynésie, sans lesquelles une tranche ne sert aucune
 * pension à l'âge légal, mais « un remboursement des seules cotisations personnelles » à qui
 * réunit moins de trois années d'activité, « un versement égal aux cotisations patronales et
 * salariales » à qui en réunit de trois à cinq (délibérations n° 87-11 AT et n° 95-180 AT,
 * articles 14 ; arrêté n° 993 CM, articles 14 et 29). `durees` : celles qu'elle oppose
 * (`ouvrir.dureesDeLaCps`). `null` quand la condition est remplie, à qui n'a aucune durée, et
 * aux autres régimes.
 */
export function refusDeLaCps(moteur, carriere, periode, code, durees, regime) {
  if (durees === null || durees.propres <= 0.0
      || durees.minimale + 1e-9 >= 4 * durees.regle.duree_minimale_annees) {
    return null;
  }
  const entieres = durees.propres + 1e-9 >= 4 * durees.regle.remboursement_entier_des_annees;
  const capital = cotisationsDeLAgent(moteur, carriere, code, undefined, entieres);
  return {
    regime: code,
    montant: 0.0,
    type_calcul: periode.type_calcul,
    detail: `pension non attribuée : ${Math.round(3 * durees.minimale)} mois d'assurance, moins `
      + `de ${durees.regle.duree_minimale_annees} années pleines ; remboursement des cotisations `
      + `du salarié${entieres ? " et de l'employeur" : ""}, ${capital.toFixed(2)} €`,
    fiabilite: regime.fiabilite,
    capital,
  };
}

/**
 * La pension refusée faute des années de services de la période, avec le
 * remboursement qui la remplace ; `null` quand la condition est remplie ou
 * que la période n'en pose pas.
 */
export function refusFauteDeServices(moteur, carriere, droits, periode, code, membres, regime) {
  const minimum = periode.services_minimum_annees;
  if (minimum === null || minimum === undefined
      || (droits.pointsAcquis.get(code) ?? 0.0) <= 0.0) {
    return null;
  }
  // UNE FICHE FERMÉE se liquide encore sous sa dernière période : la
  // condition ne vaut que pour la pension qui prend effet avant sa fin —
  // l'IGRANTE avant 1971, que l'Ircantec sert ensuite sans elle.
  const fin = regime.fermeture === null || regime.fermeture === undefined ? null
    : `${regime.fermeture + 1}-01-01`;
  if (fin !== null && jourDEffet(carriere) >= fin) {
    return null;
  }
  const services = anneesDeServices(moteur, carriere, droits, membres,
    periode.services_des_autres_regimes);
  if (services >= minimum - 1e-9) {
    return null;
  }
  const remboursement = cotisationsDeLAgent(moteur, carriere, code);
  const dixAnnees = minimum === 10 ? "dix années" : `${minimum} années`;
  return {
    regime: code,
    montant: 0.0,
    type_calcul: periode.type_calcul,
    detail: `allocation non attribuée : moins de ${dixAnnees} de services `
      + `(${services.toFixed(2)} ans, arrêté du 17 février 1960, article 9) ; `
      + `remboursement des cotisations de l'agent, ${remboursement.toFixed(2)} €, `
      + "au plus tôt à soixante-cinq ans (article 23)",
    fiabilite: regime.fiabilite,
    capital: remboursement,
  };
}
