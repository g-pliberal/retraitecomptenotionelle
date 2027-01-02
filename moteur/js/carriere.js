/**
 * Description d'une carrière individuelle.
 *
 * Deux niveaux d'entrée :
 * une ligne par année, telle qu'on la lit sur un relevé de carrière
 * ({@link Carriere.depuisReleve} — le chemin le plus exact, le seul qui ne
 * suppose ni profil ni progression), ou la suite des métiers exercés — statut,
 * âge de début et niveau de rémunération pour chacun. Une carrière d'un seul
 * métier en est le cas particulier.
 *
 * La carrière est la vue d'une chronologie (`chronologie.js`) : le relevé et
 * le parcours déclarent des faits datés, les présomptions complètent ce
 * qu'ils ne disent pas, et {@link Carriere.depuisChronologie} en tire les
 * années que le moteur d'aujourd'hui liquide.
 */

import * as chrono from "./chronologie.js";
import { affilierALAge, preparer } from "./droit/preparer.js";
import { AgesAnnulationDecote, FichesDatees } from "./regimes.js";
import { ANNEE_AVPF_DES_HOMMES, DEPARTEMENTS_D_OUTRE_MER } from "./macro.js";
import {
  MOIS_PAR_AN,
  DateMois,
  enMois,
  fractionAnnee,
  moisDeSuite,
  moisTravailles,
  origineDesAges,
  trimestresCivils,
} from "./calendrier.js";

/**
 * La valeur de `cle` dans une table, ou `undefined` : ses seules clés propres,
 * jamais celles que tout objet hérite de son prototype (`constructor`,
 * `toString`), que `table[cle]` et `cle in table` trouveraient. C'est le
 * `dict.get` du Python (action 161, étape 6).
 */
function propre(table, cle) {
  return table != null && Object.hasOwn(table, cle) ? table[cle] : undefined;
}

/**
 * Les interruptions qui supposent le contrat de travail ROMPU : le chômage et
 * la préretraite ; les autres le suspendent. Voir le Python
 * (`INTERRUPTIONS_DE_RUPTURE`).
 */
export const INTERRUPTIONS_DE_RUPTURE = new Set([
  "chomage_indemnise", "chomage_solidarite", "chomage_non_indemnise", "preretraite_fne",
]);

/**
 * Les statuts de CONJOINT COLLABORATEUR d'un artisan ou d'un commerçant, dont
 * le revenu de la ligne est l'assiette choisie (`assietteDuConjointCollaborateur`).
 */
export const CONJOINTS_COLLABORATEURS = new Set([
  "conjoint_collaborateur_artisan",
  "conjoint_collaborateur_commercant",
]);
/**
 * Le statut de l'ASSURANCE VOLONTAIRE VIEILLESSE du salarié expatrié (L. 742-1,
 * 3e alinéa, 1° ; R. 742-30) : une ligne au régime général seul, dont le revenu
 * est le salaire forfaitaire de sa catégorie, que l'assuré est « censé avoir
 * perçu » et que la caisse porte au compte (R. 742-8 ; exposé « Assurance
 * volontaire » de la Cnav). Ce n'est pas un revenu d'activité : la ligne est
 * cotisée, mais rien ne s'en nette ni ne s'en impose (`remuneree`).
 */
export const ASSURANCE_VOLONTAIRE = "assure_volontaire_expatrie";

/**
 * Le barème de l'assurance volontaire, que le paquet porte au statut
 * (`affiliations.yaml`) : la part du plafond annuel de chaque catégorie
 * (R. 742-4 ; arrêté du 9 décembre 1968 ; exposé « Assurance volontaire » de
 * la Cnav), et l'âge où finit la 4e, celle des moins de vingt-deux ans.
 */
export function baremeDeLAssuranceVolontaire(paquet) {
  return paquet.affiliations[ASSURANCE_VOLONTAIRE].assurance_volontaire;
}

/**
 * Le premier mois où l'assuré né en `naissance` sort de la 4e catégorie :
 * celui qui suit le trimestre civil de son anniversaire (exposé « Assurance
 * volontaire » de la Cnav : la classification « est valable jusqu'à la fin du
 * trimestre civil qui comprend le 22e anniversaire »).
 */
export function finDeLaQuatriemeCategorie(naissance, bareme) {
  const anniversaire = naissance.plusMois(bareme.age_de_la_4e_categorie * MOIS_PAR_AN);
  return new DateMois(anniversaire.annee,
    Math.floor((anniversaire.mois - 1) / 3) * 3 + 1).plusMois(3);
}

/**
 * Le salaire forfaitaire que l'assurance volontaire porte au compte de
 * l'année `annee`, pour la période [ouverture, cloture) en `categorie` : le
 * plafond de l'année, pour chaque mois couvert, à la part de sa catégorie, la
 * 4e jusqu'au trimestre des vingt-deux ans pour une période ouverte depuis
 * 1969 (l'arrêté du 9 décembre 1968 vise l'âge « à la date de la demande », à
 * compter de 1969 ; avant, aucune règle d'âge : fiche
 * `assurance_volontaire_categories`), le salaire de chaque
 * trimestre arrondi à l'euro depuis 2014, comme le barème de la Cnav. La
 * période se compte en trimestres civils entiers, que la chronologie a déjà
 * arrondis.
 */
export function forfaitDeLAssuranceVolontaire(macro, categorie, annee, ouverture, cloture,
  naissance) {
  const bareme = baremeDeLAssuranceVolontaire(macro.paquet);
  const parts = bareme.parts_du_plafond;
  const plafond = macro.plafond_securite_sociale.valeur(annee);
  const trimestriel = annee >= bareme.arrondi_trimestriel_a_l_euro_depuis
    ? (part) => Math.round(plafond * part / 4) : (part) => plafond * part / 4;
  if (ouverture.annee < bareme.age_de_la_4e_categorie_depuis) {
    return trimestriel(parts[categorie]) * moisTravailles(annee, ouverture, cloture) / 3;
  }
  const bascule = finDeLaQuatriemeCategorie(naissance, bareme);
  const jeune = moisTravailles(annee, ouverture,
    bascule.rang < cloture.rang ? bascule : cloture);
  const adulte = moisTravailles(annee,
    bascule.rang > ouverture.rang ? bascule : ouverture, cloture);
  return (trimestriel(parts[4]) * jeune + trimestriel(parts[categorie]) * adulte) / 3;
}

/** L'affiliation obligatoire du 1er juillet 2007 (loi n° 2005-882, art. 15, XIV). */
export const CONJOINT_COLLABORATEUR_OBLIGATOIRE = 2007;
/** « Un revenu forfaitaire égal au tiers du plafond » (D. 633-19-2, 1°). */
export const CONJOINT_COLLABORATEUR_FORFAIT = 1.0 / 3.0;

/**
 * L'assiette d'une année d'emploi du conjoint collaborateur : le revenu de la
 * ligne, qui est l'assiette qu'il a choisie, ou, sans revenu et depuis 2007,
 * le forfait du tiers du plafond que la caisse applique à défaut de choix
 * (R. 662-1), proratisé sur les mois de la ligne. Voir carriere.py.
 */
export function assietteDuConjointCollaborateur(macro, affiliation, annee, revenu, part) {
  if (!CONJOINTS_COLLABORATEURS.has(affiliation) || revenu > 0
      || annee < CONJOINT_COLLABORATEUR_OBLIGATOIRE) {
    return revenu;
  }
  return CONJOINT_COLLABORATEUR_FORFAIT
    * macro.plafond_securite_sociale.valeur(annee) * part;
}

/**
 * Les statuts de non-salarié agricole, et la qualité que chacun donne quand
 * il est l'activité principale de l'année (`Carriere.qualiteAgricole`).
 */
export const AFFILIATIONS_AGRICOLES = Object.freeze({
  exploitant_agricole: "chef",
  collaborateur_agricole: "collaborateur",
});

/**
 * Les premières cotisations des non-salariés agricoles que fixe, lue, la
 * situation au 1er janvier de l'année : celles de 1985 (décret n° 84-936,
 * article 2). Voir le Python.
 */
export const COTISATIONS_AU_1ER_JANVIER_DEPUIS = 1985;

/**
 * Les premières cotisations que le décès du chef d'exploitation calcule au
 * prorata de l'année écoulée : celles de 2009 (L. 731-10-1 du code rural, en
 * vigueur depuis le 19 décembre 2008). Voir le Python.
 */
export const COTISATIONS_AU_PRORATA_DU_DECES_DEPUIS = 2009;

/** Une année de carrière. */
export class AnneeCarriere {
  constructor({
    annee,
    //: Revenu d'activité brut, EN EUROS COURANTS DE CETTE ANNÉE-LÀ.
    revenu,
    affiliation,
    type_periode = "emploi",
    quotite = 1.0,
    //: Trimestres validés au sens du système ACTUEL.
    trimestres_valides = 4,
    //: Salaire d'avant l'interruption, sur lequel les complémentaires
    //: attribuent des points pendant une période indemnisée.
    revenu_reference = 0.0,
    //: Familles qui attribuent ces points : ce que le scénario 1 sert.
    familles_cotisantes = [],
    //: Celles d'entre elles qui ENCAISSENT de vraies cotisations, versées par
    //: un tiers — l'Unédic pendant un chômage indemnisé. C'est ce que le
    //: compte notionnel porte ; les points gratuits de la maladie n'y entrent
    //: pas. Voir carriere.py.
    familles_financees = [],
    //: Des cotisations retraite ont-elles réellement été versées ? C'est le
    //: seul critère qui compte pour les comptes notionnels.
    cotisations_versees = true,
    //: Part de primes dans le revenu (fonction publique) : assiette du RAFP.
    part_primes = 0.0,
    //: Salaire forfaitaire porté au compte du régime de base au titre de
    //: l'assurance vieillesse des parents au foyer. Ce n'est pas un revenu
    //: d'activité — l'année n'est pas cotisée par l'assuré — mais la CNAF
    //: cotise pour lui sur cette assiette, et le salaire entre dans le salaire
    //: annuel moyen. Une période assimilée, elle, n'y entre jamais.
    revenu_avpf = 0.0,
    //: Part de l'année civile réellement couverte par la carrière. Vaut un
    //: partout, sauf aux deux bords : l'année d'entrée dans la vie active et
    //: celle de la liquidation sont incomplètes, et ``revenu`` ne porte alors
    //: que ce qui a été perçu pendant ces mois-là.
    fraction_annee = 1.0,
    //: Cette année entre-t-elle dans les SERVICES d'un régime de la fonction
    //: publique ? Ce régime-là ne proratise pas sur la durée d'assurance mais
    //: sur les services et bonifications (L. 13 du code des pensions), et
    //: l'article L. 9 écarte le temps passé dans une position statutaire sans
    //: services effectifs, hors la liste qu'il énumère. Une année d'emploi en
    //: est toujours ; une année de chômage n'en est jamais.
    services_fonction_publique = true,
    //: Limite, en trimestres PAR ENFANT, des services que cette année ouvre.
    //: Zéro quand il n'y en a pas — le décompte se fait sur toute la carrière,
    //: et c'est le scénario qui tient le budget.
    services_plafond_trimestres_par_enfant = 0,
    //: Nature de cette année au sens de l'article D. 351-1-2, qui la RÉPUTE
    //: COTISÉE pour la carrière longue sous la limite que sa rédaction à la
    //: date d'effet fixe (`CarriereLongue`). Vide : jamais réputée cotisée.
    reputes_cotises_nature = "",
    //: ASSIETTE MINIMALE du régime de base d'un indépendant (D. 633-2,
    //: D. 642-4), en euros de l'année ; nulle pour tout autre statut.
    assiette_minimale_base = 0.0,
    //: Le motif qui DISPENSE la ligne de l'assiette minimale, quand le texte
    //: l'en dispense cette année-là (L. 613-11, D. 642-4) ; vide sinon. Voir
    //: carriere.py.
    dispense_assiette_minimale = "",
    //: Le barème de la Lodeom de l'employeur d'outre-mer, que la fiche de paie
    //: met à la place de la réduction générale (L. 752-3-2) ; vide sinon, et
    //: sur une année non cotisée. Il ne change aucun droit. Voir carriere.py.
    lodeom = "",
    //: Le DÉPARTEMENT D'OUTRE-MER où l'assuré a travaillé dans l'année, qui
    //: donne à ses trimestres leur seuil (R. 753-21, R. 351-9) ; vide en
    //: métropole, et sur une année non cotisée. Voir carriere.py.
    outre_mer = "",
    //: Salaire porté au compte du régime général quand l'année est RÉTABLIE :
    //: celle d'un fonctionnaire parti sans droit à pension (L. 65 du code des
    //: pensions) — le dernier traitement soumis à retenue, sur la fraction de
    //: l'année (D. 173-16). Zéro ailleurs : seul le scénario 1 le renseigne,
    //: sur sa propre copie de la carrière. Voir carriere.py.
    revenu_retabli = 0.0,
    //: LA COORDINATION D'UN RÉGIME SPÉCIAL qui ne pensionne pas son agent, faute de durée :
    //: le statut sous lequel l'année va au régime général, vide quand elle reste à son
    //: régime ou suit le rétablissement de la fonction publique ; et le régime spécial qui
    //: doit la part de pension de l'année (code de la sécurité sociale, D. 173-3), vide quand
    //: le régime général la porte seul. Seul le scénario 1 les renseigne, sur sa propre copie
    //: de la carrière (`coordonner.retablir`).
    retabli_sous = "",
    coordonne_par = "",
    //: Les jours de services que le RELEVÉ porte pour l'année : ses
    //: trimestres, fractions comprises, à quatre-vingt-dix jours le trimestre
    //: (R. 26). ``null`` hors d'un relevé qui les déclare : les mois de la
    //: ligne font alors ses jours (`joursDeLaLigne`). Voir carriere.py.
    jours_de_services = null,
    //: L'activité du MICRO-ENTREPRENEUR dont la ligne lit le revenu abattu ;
    //: vide hors du micro-social. Ses trimestres se valident sur le revenu
    //: que sa cotisation achète, ce revenu cotisé est celui de son revenu
    //: annuel moyen (`revenuCotise`), et l'assiette minimale ne le touche pas.
    //: Voir carriere.py.
    micro = "",
    //: La ligne d'un CONJOINT COLLABORATEUR cotise-t-elle sur le forfait du
    //: tiers du plafond, faute d'assiette saisie (D. 633-19-2, 1°) ? Sa
    //: complémentaire n'est assise sur l'avant-dernière année qu'à l'option,
    //: une fraction du revenu du chef (D. 635-10-2). Voir carriere.py.
    forfait_conjoint = false,
    //: La ligne d'une activité que l'assuré déclare CUMULÉE à l'activité
    //: principale de l'année (`Metier.cumul`), que bâtit `lignesDuParcours` ;
    //: faux pour l'activité principale, et sur un relevé, qui ne le dit pas.
    //: Voir carriere.py.
    cumulee = false,
    //: L'ACTIVITÉ ACCESSOIRE DE L'AGENT D'UN RÉGIME SPÉCIAL, de 1951 à 2014 :
    //: elle n'ouvre aucun droit au régime général (D. 171-4, rédaction du
    //: 21 décembre 1985). Seul le scénario 1 la marque, sur sa propre copie de
    //: la carrière (`coordonner.retablir`). Voir carriere.py.
    accessoire_d_un_regime_special = false,
    //: LES MOIS DE LA LIGNE l'année où un métier succède à un autre sous un autre
    //: statut — elle en a une par statut (`lignesDuParcours`) —, et celle où une
    //: limite d'âge arrête les services (`limite_age.radier`) : `[statut, premier
    //: mois, nombre de mois]`, dans l'ordre ; vide ailleurs.
    mois_des_statuts = [],
    //: SES TRIMESTRES SONT CEUX DE SES MOIS, l'année où un métier succède à un autre : ils se
    //: comptent alors sur ses mois et ceux de l'autre ensemble (`Carriere.trimestresParAnnee`).
    trimestres_au_mois = false,
    //: L'ANNÉE MAINTENUE À SON RÉGIME FERMÉ : la liquidation fictive qui chiffre
    //: les droits acquis au régime avant sa fin la garde à lui, au lieu de la
    //: rétablir au droit commun (`liquidation.prestationDuRegimeFerme`). Seul le
    //: scénario 1 la marque, sur sa propre copie de la carrière.
    au_regime_ferme = false,
    //: LE STATUT SOUS LEQUEL UNE PENSION COMPTE CETTE ANNÉE DE SERVICE NATIONAL, quand
    //: ce n'est pas celui que la saisie lui donne ; vide ailleurs. Seul le scénario 1
    //: le renseigne, sur sa propre copie (`coordonner.rangerLeServiceNational`).
    service_compte_sous = "",
    //: Cette année sans travail est-elle une année de services du statut qui la compte
    //: (`tranchesDeService`) : le service national de l'engagé ou d'un régime spécial dont
    //: le règlement l'y met, les périodes assimilées du mineur ? Renseigné de même.
    service_au_regime = false,
    //: LE RÉGIME QUI VALIDE CETTE ANNÉE DE CHÔMAGE, quand celui de son statut n'en valide
    //: aucune : le régime général, où l'agent public a cotisé avant ou se trouve rétabli ;
    //: vide ailleurs. Renseigné de même (`coordonner.rangerLeChomage`).
    validee_par = "",
    //: LES TRIMESTRES QUE LE RÉGIME DES DÉBITS DE TABAC AJOUTE, pour une pension d'avant
    //: 2018, à ceux que le commerce valide : cotisés, ils comptent dans toute durée qui
    //: réunit les régimes (`Carriere.trimestresParAnnee`), jamais dans celle d'un autre.
    //: Renseigné de même (`coordonner.ajouterLesDebitsDeTabac`).
    trimestres_du_tabac = 0,
  }) {
    Object.assign(this, {
      annee, revenu, affiliation, type_periode, quotite,
      trimestres_valides, cotisations_versees, part_primes,
      revenu_reference, familles_cotisantes, familles_financees, revenu_avpf,
      fraction_annee,
      services_fonction_publique, services_plafond_trimestres_par_enfant,
      reputes_cotises_nature,
      assiette_minimale_base, dispense_assiette_minimale, lodeom, outre_mer,
      revenu_retabli, retabli_sous, coordonne_par, jours_de_services, micro, forfait_conjoint,
      cumulee, accessoire_d_un_regime_special, mois_des_statuts, trimestres_au_mois,
      au_regime_ferme,
      service_compte_sous, service_au_regime, validee_par, trimestres_du_tabac,
    });
  }

  // L'année de l'artisan ou du commerçant au revenu nul cotise sur
  // l'assiette minimale (D. 633-2) : elle est cotisée.
  get cotise() {
    return this.cotisations_versees && (this.revenu > 0 || this.assiette_minimale_base > 0);
  }

  /**
   * La ligne porte-t-elle un REVENU D'ACTIVITÉ, que la paie nette et que
   * l'impôt saisit ? Toute ligne cotisée, sauf celle de l'assurance volontaire,
   * dont le salaire forfaitaire ne se perçoit pas (`ASSURANCE_VOLONTAIRE`).
   */
  get remuneree() {
    return this.cotise && this.affiliation !== ASSURANCE_VOLONTAIRE;
  }

  /** La part de l'année que ses services couvrent, celle des jours d'un relevé qui les dit. */
  get partDeServices() {
    return this.jours_de_services === null ? this.fraction_annee
      : Math.min(this.fraction_annee, this.jours_de_services / 360);
  }

  /**
   * Revenu ramené à l'année pleine — le traitement EN VIGUEUR, celui que
   * liquident les régimes servant sur les six derniers mois de service.
   */
  get revenuAnnualise() {
    return this.fraction_annee <= 0 ? 0.0 : this.revenu / this.fraction_annee;
  }
}

/** La durée, en années, que font ces tranches de service (`Carriere.tranchesDeService`). */
export function dureeServie(tranches) {
  return tranches.reduce((total, { mois }) => total + mois / MOIS_PAR_AN, 0);
}

/** Le mois qui suit cette tranche de service. */
export const finDeLaTranche = ({ annee, debut, mois }) => (
  new DateMois(annee, debut).plusMois(mois));

/** Ces tranches de service, groupées par suites que rien n'interrompt, dans l'ordre. */
export function suitesDeService(tranches) {
  const suites = [];
  let fin = null;
  for (const tranche of tranches) {
    if (new DateMois(tranche.annee, tranche.debut).rang !== fin) {
      suites.push([]);
    }
    suites.at(-1).push(tranche);
    fin = finDeLaTranche(tranche).rang;
  }
  return suites;
}

/** Le mois où ces tranches de service font tant d'années, `null` si elles n'y arrivent pas. */
export function moisDeLaDuree(tranches, annees) {
  if (annees <= 0) {
    return null;
  }
  let manque = Math.max(1, enMois(annees));
  for (const { annee, debut, mois } of tranches) {
    if (mois >= manque) {
      return new DateMois(annee, debut).plusMois(manque - 1);
    }
    manque -= mois;
  }
  return null;
}

/**
 * Les mois de chaque statut d'une année où un métier succède à un autre sous un autre
 * statut, `[[statut, debut, mois], …]`, que ses lignes se partagent (`mois_des_statuts`) ;
 * vide quand un seul statut l'occupe. `metiers` : le statut, le mois d'ouverture et les mois
 * travaillés cette année-là de chaque métier principal, dans l'ordre.
 */
export function moisDesStatutsDeLAnnee(annee, metiers) {
  const occupes = metiers.filter(({ mois }) => mois > 0)
    .map(({ statut, ouverture, mois }) => [
      statut, ouverture.annee === annee ? ouverture.mois : 1, mois]);
  return new Set(occupes.map(([statut]) => statut)).size > 1 ? occupes : [];
}

/**
 * La part de l'année que ces lignes couvrent ensemble : des métiers qui s'y succèdent, la somme ;
 * d'activités menées de front, la plus longue. `part` lit celle d'une ligne.
 */
export function partCouverte(lignes, part = (ligne) => ligne.fraction_annee) {
  let successifs = 0.0;
  let deFront = 0.0;
  for (const ligne of lignes) {
    if (ligne.mois_des_statuts.length > 0) {
      successifs += part(ligne);
    } else {
      deFront = Math.max(deFront, part(ligne));
    }
  }
  return Math.max(successifs, deFront);
}

/** Ces lignes d'une même année, sans les métiers qu'un autre y a remplacés. */
export function enFinDAnnee(lignes) {
  const debut = (ligne) => ligne.mois_des_statuts.at(-1)[1];
  const dernier = lignes.filter((ligne) => ligne.mois_des_statuts.length > 0)
    .reduce((a, b) => (a === null || debut(b) > debut(a) ? b : a), null);
  return lignes.filter((ligne) => ligne === dernier || ligne.mois_des_statuts.length === 0);
}

/**
 * Ces lignes, celles d'une même année et d'un même statut réunies en une : deux métiers qui
 * s'y succédaient sous deux statuts, et que l'on tient pour le même emploi. Au mois, le second
 * achève le trimestre que le premier a entamé (`trimestresAcheves`).
 */
export function reunies(lignes) {
  const parEmploi = new Map();
  const mois = (ligne) => Math.round(ligne.fraction_annee * MOIS_PAR_AN);
  for (const ligne of lignes) {
    const cle = `${ligne.annee}:${ligne.affiliation}`;
    const autre = parEmploi.get(cle);
    parEmploi.set(cle, autre === undefined ? ligne : new AnneeCarriere({
      ...autre, revenu: autre.revenu + ligne.revenu,
      fraction_annee: autre.fraction_annee + ligne.fraction_annee,
      trimestres_valides: Math.min(4, autre.trimestres_valides + ligne.trimestres_valides
        + (ligne.trimestres_au_mois ? trimestresAcheves([mois(autre), mois(ligne)]) : 0)),
      mois_des_statuts: [...autre.mois_des_statuts, ...ligne.mois_des_statuts]
        .sort(([, a], [, b]) => a - b),
    }));
  }
  return [...parEmploi.values()];
}

/** Combien de ses mois (`mois_des_statuts`) la ligne garde jusqu'au mois `dernier` compris. */
const moisJusqua = (ligne, dernier) => moisDesStatutsJusqua(ligne, dernier)
  .reduce((somme, [, , mois]) => somme + mois, 0);

/**
 * La part de la ligne d'avant le mois `mois` de son année, quand un métier y succède à un
 * autre : ses mois y sont placés ; `null` à la ligne que rien ne place.
 */
export function partAvantLeMois(ligne, mois) {
  return ligne.mois_des_statuts.length === 0 ? null
    : moisJusqua(ligne, mois - 1) / moisJusqua(ligne, MOIS_PAR_AN);
}

/** Le dernier mois de son année que la ligne atteint, arrêtée au mois `dernier`. */
export function dernierMoisDe(ligne, dernier = MOIS_PAR_AN) {
  if (ligne.mois_des_statuts.length === 0) {
    return Math.min(dernier, Math.round(ligne.fraction_annee * MOIS_PAR_AN));
  }
  const [, debut, mois] = moisDesStatutsJusqua(ligne, dernier).at(-1) ?? [null, 1, 0];
  return debut + mois - 1;
}

/** Le rang (`DateMois.rang`) du dernier mois de la ligne ; décembre à celle que rien ne place. */
export const finDeLaLigne = (ligne) => new DateMois(ligne.annee,
  ligne.mois_des_statuts.length > 0 ? dernierMoisDe(ligne) : MOIS_PAR_AN).rang;

/**
 * La ligne d'un métier pris ou quitté dans l'année, au régime général : l'année du départ en
 * compte les trimestres civils écoulés depuis janvier, qu'elle n'a pas tous travaillés (R. 351-1).
 */
const valideAuRevenuDeLAnnee = (ligne) => ligne.mois_des_statuts.length > 0
  && !ligne.trimestres_au_mois;

/** Les mois de chaque statut (`mois_des_statuts`), arrêtés au mois `dernier` compris. */
export function moisDesStatutsJusqua(ligne, dernier) {
  return ligne.mois_des_statuts
    .map(([statut, debut, mois]) => [statut, debut, Math.min(mois, dernier - debut + 1)])
    .filter(([, , mois]) => mois > 0);
}

/**
 * Une année de carrière, une fois connus son revenu et sa nature.
 *
 * Les deux constructeurs de {@link Carriere} y passent : celui qui déduit le
 * revenu d'un profil ({@link Carriere.depuisParcours}) et celui qui le lit sur
 * un relevé ({@link Carriere.depuisReleve}). Ce que le droit fait d'une période
 * non cotisée — combien de trimestres elle assimile, si elle ouvre des points
 * complémentaires, si la CNAF cotise l'AVPF — ne s'écrit donc qu'une fois.
 *
 * `trimestresDeclares` est le seul point où les deux chemins se séparent : un
 * relevé dit combien de trimestres l'année a validés, et ce chiffre-là fait
 * foi ; une carrière paramétrique les déduit du montant cotisé.
 */
/**
 * Ce que les régimes complémentaires font d'une année de chômage indemnisé
 * (`legislation/chomage_complementaires.yaml`) : le scénario 1 en tire les
 * points, le compte notionnel ce qui a été versé. Jumeau de
 * `ChomageComplementaires` (`donnees/chargement.py`).
 */
export class ChomageComplementaires {
  constructor(paquet) {
    const brut = paquet.chomage_complementaires ?? {};
    this.motifs = brut.motifs ?? {};
    this.plafondSalaireReference = brut.plafond_salaire_reference ?? null;
    this.validationDepuis = brut.validation_depuis ?? {};
    this.validationDepuisAffiliations = brut.validation_depuis_affiliations ?? {};
    this.sansValidation = new Set(brut.sans_validation ?? []);
    this.dureeMinimaleJusqu = brut.duree_minimale_jusqu ?? 0;
    this.dureeMinimaleJours = brut.duree_minimale_jours ?? 0;
    this.fnePlafondSalaireReference = brut.fne_plafond_salaire_reference ?? null;
    this.fnePlafondDepuis = brut.fne_plafond_depuis ?? 0;
    this.finIndemnisationDureeDepuis = brut.fin_indemnisation_duree_depuis ?? null;
    this.solidariteDepuis = brut.solidarite_depuis ?? 0;
    this.solidariteVersement = brut.solidarite_versement ?? 0.0;
    this.solidariteTaux = brut.solidarite_taux ?? {};
    this.assurancePartCotisation = brut.assurance_part_cotisation ?? 1.0;
    this.assuranceParticipationReversee = brut.assurance_participation_reversee ?? 0.0;
    this.participation = brut.participation ?? [];
  }

  /** « assurance », « solidarite », « fne », ou `null` ; la solidarité
   * d'avant 1984 est de l'assurance, et l'allocation du FNE dont la
   * convention (`debut`) est d'avant : voir chargement.py. */
  nature(motif, annee, debut = null) {
    const nature = propre(this.motifs, motif) ?? null;
    const date = nature === "fne" && debut !== null ? debut : annee;
    if ((nature === "solidarite" || nature === "fne") && date < this.solidariteDepuis) {
      return "assurance";
    }
    return nature;
  }

  /** L'année qui tient lieu de date à une année de solidarité ou de
   * préretraite : `"année|motif"` → année, celle de la convention (premier
   * millésime de la préretraite) ou de la rupture (premier millésime du
   * chômage qui précède sans emploi). Voir chargement.py. */
  debuts(lignes) {
    const motifs = new Map();
    const emploi = new Set();
    for (const ligne of lignes) {
      if (!motifs.has(ligne.annee)) motifs.set(ligne.annee, new Set());
      motifs.get(ligne.annee).add(ligne.type_periode);
      if (ligne.cotise) emploi.add(ligne.annee);
    }
    const chomage = new Set(["chomage_non_indemnise"]);
    for (const [motif, nature] of Object.entries(this.motifs)) {
      if (nature === "assurance" || nature === "solidarite") chomage.add(motif);
    }
    const resultat = new Map();
    for (const [annee, presents] of motifs) {
      for (const motif of presents) {
        const nature = propre(this.motifs, motif) ?? null;
        let debut = annee;
        if (nature === "fne") {
          while (motifs.get(debut - 1)?.has(motif)) debut -= 1;
        } else if (nature === "solidarite") {
          while (!emploi.has(debut)
              && [...(motifs.get(debut - 1) ?? [])].some((m) => chomage.has(m))) {
            debut -= 1;
          }
        } else {
          continue;
        }
        resultat.set(`${annee}|${motif}`, debut);
      }
    }
    return resultat;
  }

  /** Part de l'année que le régime valide au titre du chômage, et
   * l'affiliation avec lui ; rien pour une affiliation dont un autre régime
   * que l'assurance chômage indemnise le chômage. */
  partValidee(code, annee, affiliation = null) {
    if (affiliation !== null && this.sansValidation.has(affiliation)) return 0.0;
    let part = 1.0;
    for (const depuis of [propre(this.validationDepuis, code),
      affiliation === null ? undefined : propre(this.validationDepuisAffiliations, affiliation)]) {
      if (depuis === undefined) continue;
      const [debut, mois] = depuis;
      if (annee < debut) return 0.0;
      if (annee === debut) part = Math.min(part, (13 - mois) / 12);
    }
    return part;
  }

  /** Trente jours au moins jusqu'en 1973, sans condition ensuite, pour une
   * période qui dure `fraction` de l'année ; un mois en vaut 365/12. */
  assezLong(annee, fraction) {
    return annee > this.dureeMinimaleJusqu || fraction * 365 >= this.dureeMinimaleJours;
  }

  /** Deux plafonds pour l'allocation du FNE d'une convention de 1998 ou
   * d'après (`debut`), `null` sinon. */
  plafondPreretraite(debut) {
    if (this.fnePlafondSalaireReference === null || debut === null
        || debut < this.fnePlafondDepuis) {
      return null;
    }
    return this.fnePlafondSalaireReference;
  }

  /** Taux de la solidarité au régime : celui des points (`points`), ou celui
   * que l'État finance ; `null` si le régime la traite comme l'assurance. Les
   * 4 % de l'Arrco suivent la date de la rupture ou de la convention
   * (`rupture`). Voir chargement.py. */
  tauxSolidarite(code, annee, points, rupture = null) {
    if (annee < this.solidariteDepuis) return null;
    const regle = propre(this.solidariteTaux, code);
    if (regle === undefined) return null;
    const [taux, depuis] = regle;
    const date = rupture === null ? annee : rupture;
    return points && date < depuis ? null : taux;
  }

  /** Participation de l'allocataire, moyenne des mois de l'année, ou le taux
   * de l'année entière. */
  tauxParticipation(annee) {
    const tauxDesMois = [];
    for (let mois = 1; mois <= 12; mois++) {
      let taux = 0.0;
      for (const [depuis, debut, valeur] of this.participation) {
        if (depuis < annee || (depuis === annee && debut <= mois)) taux = valeur;
      }
      tauxDesMois.push(taux);
    }
    if (tauxDesMois.every((taux) => taux === tauxDesMois[0])) return tauxDesMois[0];
    let total = 0;
    for (const taux of tauxDesMois) total += taux;
    return total / 12;
  }
}

/**
 * Le salaire sur lequel les complémentaires attribuent les points d'une
 * période indemnisée : celui d'avant l'interruption, borné pour le chômage à
 * quatre plafonds, comme le salaire journalier de référence ; les deux
 * plafonds de l'allocation spéciale du FNE se lisent à l'acquisition. Jumeau de
 * `_revenu_reference` (`carriere.py`).
 */
function revenuReference(annee, revenu, typePeriode, ouvreComplementaires, macro, part) {
  if (!ouvreComplementaires) return 0.0;
  const chomage = chomageComplementaires(macro.paquet);
  if (chomage.nature(typePeriode, annee) === null
      || chomage.plafondSalaireReference === null) {
    return revenu;
  }
  return Math.min(revenu, chomage.plafondSalaireReference
    * macro.plafond_securite_sociale.valeur(annee) * part);
}

const CHOMAGE_PAR_PAQUET = new WeakMap();

/** Les règles du chômage du paquet, construites une fois par paquet. */
export function chomageComplementaires(paquet) {
  let regles = CHOMAGE_PAR_PAQUET.get(paquet);
  if (regles === undefined) {
    regles = new ChomageComplementaires(paquet);
    CHOMAGE_PAR_PAQUET.set(paquet, regles);
  }
  return regles;
}

/**
 * La règle d'assiette minimale que ce statut subit cette année-là, lue dans
 * `legislation/assiette_minimale_independants.csv`, ou `null` : la première de
 * la table, celle du régime de base ; avec `codes`, la première qui nomme l'un
 * de ces régimes — celle de la complémentaire des artisans et des commerçants,
 * jusqu'en 2015, vient après celle de la base.
 */
export function assietteMinimale(paquet, statut, annee, codes = null) {
  for (const regle of paquet.assiette_minimale_independants ?? []) {
    const [statuts, regimes, debut, fin] = regle;
    if (statuts.includes(statut) && debut <= annee && (fin === null || annee <= fin)
        && (codes === null || codes.some((c) => regimes.includes(c)))) {
      return regle;
    }
  }
  return null;
}

/**
 * L'indépendant d'outre-mer est-il exonéré de toute cotisation cette année-là ?
 * Oui quand son revenu, nul ou positif, ne dépasse pas le montant que
 * `legislation/exoneration_independants_outre_mer.csv` fixe pour son statut
 * (L. 756-3, L. 756-5, D. 756-7) ; de 1973 à 1975, sans montant, tout revenu
 * nul ou positif : le versement des cotisations n'y est que facultatif (décret
 * n° 75-1098, article 11), et le modèle ne le compte pas. Portage de
 * `exoneration_outre_mer` et de `ExonerationOutreMer.exonere`.
 */
export function exonereOutreMer(paquet, statut, annee, revenu) {
  for (const [statuts, debut, fin, euros] of paquet.exoneration_independants_outre_mer ?? []) {
    if (statuts.includes(statut) && debut <= annee && (fin === null || annee <= fin)) {
      return revenu >= 0 && (euros === null || revenu <= euros);
    }
  }
  return false;
}

/**
 * La part dont le revenu de l'indépendant d'outre-mer qui n'est pas exonéré
 * est abattu cette année-là, dans la cotisation et les droits de son régime de
 * base : la moitié en 1976 et 1977, 33,33 % en 1978 et 1979, 15 % en 1980 et
 * 1981 (décret n° 75-1098, articles 1er, 3 et 10) ; zéro ailleurs. Avec
 * `code`, zéro pour un régime que la table ne nomme pas : la complémentaire
 * reste assise sur le revenu déclaré (décret n° 78-351, article 3, I). Sans
 * `code`, la part qui abat ses trimestres. Voir
 * `legislation/exoneration_independants_outre_mer.csv`.
 */
export function abattementOutreMer(paquet, statut, annee, code = null) {
  for (const [statuts, debut, fin, taux, regimes] of paquet.abattement_independants_outre_mer ?? []) {
    if (statuts.includes(statut) && debut <= annee && (fin === null || annee <= fin)) {
      return code === null || regimes.includes(code) ? taux : 0.0;
    }
  }
  return 0.0;
}

/**
 * Le motif de dispense de l'assiette minimale que la ligne retient : `motif`
 * si le texte en dispense ce statut cette année-là
 * (`legislation/dispenses_assiette_minimale.yaml`), vide sinon ; un motif
 * inconnu est refusé. Portage de `dispense_assiette_minimale`.
 */
export function dispenseAssietteMinimale(paquet, motif, statut, annee) {
  if (!motif) {
    return "";
  }
  const regle = propre(paquet.dispenses_assiette_minimale, motif);
  if (regle === undefined) {
    throw new Error(`dispense de l'assiette minimale inconnue : ${JSON.stringify(motif)}`);
  }
  const [statuts, debut, fin] = regle;
  return statuts.includes(statut) && debut <= annee && (fin === null || annee <= fin)
    ? motif : "";
}

/**
 * Le motif retenu écarte-t-il aussi l'assiette minimale des complémentaires
 * des libéraux (L. 644-1, L. 644-2) ? Portage de `dispense_les_complementaires`.
 */
export function dispenseLesComplementaires(paquet, motif) {
  if (!motif) {
    return false;
  }
  const regle = propre(paquet.dispenses_assiette_minimale, motif);
  return regle !== undefined && regle[3] === true;
}

/**
 * Le montant de cette règle pour une année couverte à `part` : en euros quand
 * le texte le fixe ainsi (4 758 € en 2022, décret n° 2022-1438), sinon en
 * heures du Smic ou en part du plafond. Portage de `AssietteMinimale.montant`.
 */
export function montantAssietteMinimale(regle, pass, smicHoraire, part) {
  const [, , , , heuresSmic, partPass, proratise, joursMinimum, euros = null] = regle;
  if (part * 365 + 1e-6 < joursMinimum) {
    return 0.0;
  }
  const montant = euros !== null ? euros
    : heuresSmic !== null ? heuresSmic * smicHoraire : (partPass ?? 0.0) * pass;
  return proratise ? montant * part : montant;
}

/**
 * Article R. 351-12, 4° : avant 1980, le b valide le « chômage involontaire
 * constaté », un trimestre par cinquante jours, sans autre limite que les
 * quatre trimestres de l'année ; depuis, le d le borne ; la limite de la première période est
 * choisie par l'année de la PÉRIODE (décret n° 2011-934, article 2), et celle de la période qui
 * suit un chômage indemnisé, par l'âge et les cotisations à la fin de l'indemnisation. La fiche
 * `chomage_non_indemnise` cite le texte et la circulaire.
 */
const CHOMAGE_NON_INDEMNISE_PREMIERE = {
  valideDepuis: 1980, trimestres: 6, trimestresAvant: 4, periodesDepuis: 2011,
};
const CHOMAGE_NON_INDEMNISE_APRES_INDEMNISATION = {
  trimestres: 4, trimestresSenior: 20, ageSenior: 55, cotisesSenior: 80,
};

/**
 * Ce qui ouvre la limite de la fin de droits : « l'un des revenus de remplacement ou […] l'une des
 * allocations susmentionnés » (R. 351-12, 4°, c et d), la préretraite du FNE comprise.
 */
const INDEMNISATIONS_DU_CHOMAGE = new Set([
  "chomage_indemnise", "chomage_solidarite", "preretraite_fne"]);

/** Les trimestres de cinquante jours que l'année compte avant ce mois (DateMois), quatre au plus. */
const trimestresDAvant = (mois, annee) => Math.min(4, Math.floor(
  Math.max(0, mois.rang - new DateMois(annee, 1).rang) * (365 / MOIS_PAR_AN) / 50));

/**
 * Les activités cumulées, de leur ouverture à leur clôture : les morceaux que la chronologie coupe
 * au 1er janvier, quand une dispense ou un département change, y sont recollés ; le mandat d'un élu
 * n'est pas une activité professionnelle.
 */
function activitesCumulees(cumuls, paquet) {
  const activites = [];
  for (const { metier: { affiliation }, ouverture, cloture } of cumuls) {
    const coupee = activites.find((activite) => activite.affiliation === affiliation
      && activite.cloture.rang === ouverture.rang);
    if (coupee !== undefined) {
      coupee.cloture = cloture;
    } else if (propre(paquet.affiliations, affiliation)?.famille !== "elus") {
      activites.push({ affiliation, ouverture, cloture });
    }
  }
  return activites;
}

/**
 * Les trimestres que le chômage non indemnisé valide VRAIMENT : avant 1980,
 * l'année telle quelle (le b) ; depuis, une série qui suit un chômage
 * indemnisé en prend quatre, vingt pour le senior ; une autre, ce qui reste de
 * l'enveloppe de la première période (quatre trimestres pour une année d'avant
 * 2011, six depuis), que la caisse n'ouvre plus à qui a déjà validé la suite
 * d'une indemnisation ; rien depuis l'âge du taux plein (`ageDuTauxPlein`, le mois où
 * l'assuré l'atteint), ni, dans une fin de droits, depuis celui où il reprend une activité : la
 * première des activités cumulées (`activites`) ouvertes depuis l'année de son dernier emploi qui
 * court encore à la fin de l'indemnisation, ou s'ouvre ensuite. Les années dont un relevé porte
 * les trimestres (`declarees`) sont laissées telles quelles, et comptent dans la même limite.
 */
export function limiterChomageNonIndemnise(lignes, anneeNaissance,
  { declarees = new Set(), activites = [], ageDuTauxPlein = () => null } = {}) {
  const ordre = lignes.map((_, i) => i)
    .filter((i) => lignes[i].type_periode === "chomage_non_indemnise")
    .sort((a, b) => lignes[a].annee - lignes[b].annee);
  if (ordre.length === 0) {
    return lignes;
  }
  const premiere = CHOMAGE_NON_INDEMNISE_PREMIERE;
  const suite = CHOMAGE_NON_INDEMNISE_APRES_INDEMNISATION;
  const annees = (filtre) => new Set(lignes.filter(filtre).map((ligne) => ligne.annee));
  const indemnisees = annees((ligne) => INDEMNISATIONS_DU_CHOMAGE.has(ligne.type_periode));
  const travaillees = annees((ligne) => ligne.cotisations_versees);
  const cotisesAu = (fin) => [...travaillees].filter((annee) => annee <= fin)
    .reduce((somme, annee) => somme + Math.min(4, lignes
      .filter((ligne) => ligne.annee === annee && ligne.cotisations_versees)
      .reduce((total, ligne) => total + ligne.trimestres_valides, 0)), 0);
  const repriseApres = (fin) => {
    const emploi = Math.max(...[...travaillees].filter((annee) => annee <= fin));
    return activites.filter(({ ouverture, cloture }) => ouverture.annee > emploi
      && cloture.rang > new DateMois(fin + 1, 1).rang)
      .map(({ ouverture }) => ouverture).sort((a, b) => a.rang - b.rang)[0] ?? null;
  };
  const limiteDAge = ageDuTauxPlein();
  const resultat = lignes.slice();
  let precedente = null;
  let prisPremiere = 0;
  let resteSerie = 0;
  let suitIndemnise = false;
  let suiteValidee = false;
  let reprise = null;
  for (const indice of ordre) {
    const ligne = lignes[indice];
    const { annee } = ligne;
    if (precedente !== annee - 1 || travaillees.has(annee)) {
      const fin = indemnisees.has(annee) ? annee : annee - 1;
      suitIndemnise = indemnisees.has(fin) && (fin === annee || !travaillees.has(annee));
      resteSerie = fin - anneeNaissance >= suite.ageSenior && cotisesAu(fin) >= suite.cotisesSenior
        ? suite.trimestresSenior : suite.trimestres;
      reprise = suitIndemnise ? repriseApres(fin) : null;
    }
    precedente = annee;
    // Le b : « chômage involontaire constaté » d'avant 1980, un trimestre par cinquante jours,
    // quatre par an, hors des limites du d.
    if (annee < premiere.valideDepuis) {
      continue;
    }
    const reste = suitIndemnise ? resteSerie : suiteValidee ? 0 : Math.max(0, (
      annee >= premiere.periodesDepuis ? premiere.trimestres : premiere.trimestresAvant)
      - prisPremiere);
    const accordes = declarees.has(annee) ? ligne.trimestres_valides
      : Math.min(ligne.trimestres_valides, reste,
        ...[limiteDAge, reprise].filter((mois) => mois !== null)
          .map((mois) => trimestresDAvant(mois, annee)));
    if (suitIndemnise) {
      resteSerie = Math.max(0, resteSerie - accordes);
      suiteValidee ||= accordes > 0;
    } else {
      prisPremiere += accordes;
    }
    if (accordes !== ligne.trimestres_valides) {
      resultat[indice] = new AnneeCarriere({ ...ligne, trimestres_valides: accordes });
    }
  }
  return resultat;
}

/**
 * Le revenu cotisé d'un micro-entrepreneur, qui valide ses trimestres et que
 * son régime de base porte au compte (`assietteDeReference`,
 * droit/liquider.js) : le chiffre d'affaires fois le taux global, la part de
 * base, sur le taux de base, et non le revenu abattu (circulaire Cnav
 * n° 2024-23). Le paquet porte, par activité et par année, le rapport de l'un
 * à l'autre ; avant la première année lue, le revenu abattu. De 2009 à 2015,
 * la compensation de l'État y fixe un plancher et un seuil
 * (`validantCompense`). En 2015, aux ventes et aux services, et de 2017 à
 * 2019, les seuils publiés valident à sa
 * place (`trimestresAuxSeuilsMicro`). Voir `revenu_cotise` (carriere.py).
 */
export function revenuCotise(macro, revenu, micro, annee, part = 1.0) {
  const parAnnee = propre(macro.paquet.validation_micro, micro);
  let validant = revenu;
  if (parAnnee !== undefined) {
    const annees = Object.keys(parAnnee).map(Number);
    if (annee >= Math.min(...annees)) {
      validant = revenu * parAnnee[String(Math.min(annee, Math.max(...annees)))];
    }
  }
  return validantCompense(macro.paquet.compensation_micro, micro, annee, revenu,
    validant, macro.smic_horaire.valeur(annee), part);
}

/**
 * Le revenu qui valide, une fois la compensation de l'État appliquée
 * (L. 133-6-8-2, D. 131-6-4) : rien sous le seuil, en heures de SMIC, et au
 * moins le plancher, sur une année civile entière seulement. Un revenu pile
 * sur le seuil est compensé. Voir `validant_compense` (chargement.py).
 */
function validantCompense(compensation, micro, annee, revenu, validant, smicHoraire,
  part = 1.0) {
  if (!compensation || !compensation.activites.includes(micro)) {
    return validant;
  }
  const seuil = compensation.seuil[String(annee)];
  if (seuil !== undefined && revenu / (seuil * smicHoraire) + 1e-9 < 1.0) {
    return 0.0;
  }
  const plancher = compensation.plancher[String(annee)];
  if (plancher !== undefined && part + 1e-9 >= 1.0) {
    return Math.max(validant, plancher * smicHoraire);
  }
  return validant;
}

/**
 * Les trimestres que le revenu abattu d'un micro-entrepreneur valide aux
 * seuils que la caisse publie de 2017 à 2019 : le forfait va d'abord à la
 * CSG, à la CRDS et à la maladie (L. 613-9, D. 133-4), et aucune clef ne les
 * fait ; en 2015 aussi, aux ventes et aux services, où le forfait valide
 * seul le premier sous la compensation (circulaire RSI n° 2016/010) ; `null`
 * les années qui n'en ont pas. Un revenu pile sur un seuil le valide. Voir
 * `trimestres_aux_seuils_micro` (chargement.py).
 */
export function trimestresAuxSeuilsMicro(seuilsMicro, micro, annee, revenu) {
  const seuils = propre(propre(seuilsMicro, micro), String(annee));
  if (seuils === undefined) {
    return null;
  }
  return seuils.filter((seuil) => revenu / seuil + 1e-9 >= 1.0).length;
}

/**
 * Le forfait de retraite que verse un micro-entrepreneur, cette année-là :
 * les deux régimes qui en reçoivent la part de base et la part
 * complémentaire (D. 613-6), et leurs taux sur le revenu abattu ; `null`
 * avant la première année lue, où le compte porte le barème ; au-delà de la
 * dernière, la dernière. Voir `forfait_micro` (chargement.py).
 */
export function forfaitMicro(macro, micro, annee) {
  const entree = propre(macro.paquet.cotisation_micro, micro);
  if (entree === undefined) {
    return null;
  }
  const annees = Object.keys(entree.taux).map(Number);
  if (annee < Math.min(...annees)) {
    return null;
  }
  return [entree.regimes, entree.taux[String(Math.min(annee, Math.max(...annees)))]];
}

/**
 * La fiche des régimes de base où le REVENU de l'année, et lui seul, dit ses
 * trimestres : « autant de trimestres que le salaire annuel [...] représente
 * de fois » son seuil, « avec un maximum de quatre trimestres par année
 * civile », sans regarder les mois d'activité (R. 351-9 ; R. 742-21 du code
 * rural ; D. 634-1 ; D. 643-3). Sa version de l'année de la ligne en nomme
 * les régimes ; ailleurs, les mois de l'année bornent ses trimestres civils.
 */
export const FICHE_DES_TRIMESTRES_AU_REVENU = "trimestres_au_revenu";

const fichesParPaquet = new WeakMap();

/** Les fiches datées de ce paquet, préparées une fois. */
function fichesDuPaquet(paquet) {
  if (!fichesParPaquet.has(paquet)) {
    fichesParPaquet.set(paquet, new FichesDatees(paquet));
  }
  return fichesParPaquet.get(paquet);
}

/**
 * Les trimestres qu'une année d'emploi sous `affiliation` peut valider, qui
 * a travaillé `mois` mois de l'année et part en `depart` : quatre, au régime
 * général et dans ceux qui le suivent (`FICHE_DES_TRIMESTRES_AU_REVENU`), et, l'année du
 * départ, les trimestres civils écoulés avant la date d'effet (R. 351-1 : les
 * cotisations « arrêtées au dernier jour du trimestre civil précédant » la
 * date d'effet) ; les trimestres civils de ses mois ailleurs.
 */
export function plafondDeLAnneeDEmploi(paquet, affiliation, annee, mois, depart) {
  if (!valideAuSalaire(paquet, affiliation, annee)) {
    return trimestresCivils(mois);
  }
  return annee < depart.annee ? 4 : trimestresCivils(depart.mois - 1);
}

const valideAuSalaire = (paquet, affiliation, annee) =>
  regimeAuRevenu(paquet, affiliation, annee) !== null;

/** Le régime où ce statut valide au revenu cette année-là (`FICHE_DES_TRIMESTRES_AU_REVENU`), ou null. */
function regimeAuRevenu(paquet, affiliation, annee) {
  const profil = propre(paquet.affiliations ?? {}, affiliation);
  const periodes = (profil?.periodes ?? []).filter(
    (p) => p.debut <= annee && (p.fin === null || p.fin === undefined || annee <= p.fin));
  // Un statut dont le régime de l'année dépend de l'entrée (la Banque de
  // France, la RATP, les IEG en 2023) garde ses mois s'il en est un qui ne
  // valide pas au salaire.
  const version = fichesDuPaquet(paquet).versionAuxDates(
    FICHE_DES_TRIMESTRES_AU_REVENU, { "revenu.annee": `${annee}-01-01` });
  if (version === null) {
    throw new Error(`${FICHE_DES_TRIMESTRES_AU_REVENU} : la fiche manque au paquet `
      + `(fiches_datees), ou n'a pas de version pour ${annee}`);
  }
  const auRevenu = new Set(version.parametres.regimes);
  const lus = periodes.map((p) => (p.regimes ?? []).find((r) => auRevenu.has(r)) ?? null);
  return lus.length > 0 && !lus.includes(null) ? lus[0] : null;
}

/**
 * Le revenu de cette ligne qui valide ses trimestres : ce que le micro-entrepreneur cotise, ce
 * que l'abattement d'outre-mer laisse à l'indépendant, au moins son assiette minimale.
 */
function revenuValidant(macro, {
  annee, affiliation, revenu, micro, outre_mer: outreMer, fraction_annee: part,
  assiette_minimale_base: minimale,
}) {
  const cotise = micro ? revenuCotise(macro, revenu, micro, annee, part)
    : revenu * (1 - (outreMer ? abattementOutreMer(macro.paquet, affiliation, annee) : 0.0));
  return Math.max(cotise, minimale);
}

/** Les trimestres que vaut la somme des revenus de ces lignes d'une année au même régime. */
function trimestresAuRevenu(macro, lignes) {
  const { annee, affiliation, outre_mer: outreMer } = lignes.at(-1);
  const somme = (lire) => lignes.reduce((total, ligne) => total + lire(ligne), 0.0);
  return macro.trimestresValides(somme((ligne) => revenuValidant(macro, ligne)), annee, outreMer,
    Math.min(1.0, somme((ligne) => ligne.fraction_annee)),
    macro.statutsAssuresSociaux.has(affiliation), macro.statutsDeMayotte.has(affiliation));
}

/**
 * La ligne d'un emploi qui s'arrête dans l'année, réduite aux mois qu'il y a servis
 * (`moisDesStatuts`) : ce qu'ils portent de son revenu, et les trimestres que valent ces mois, ou
 * ce revenu là où c'est lui qui les donne : ses mois se placent alors, pour qu'il les donne aussi
 * l'année du départ (`valideAuRevenuDeLAnnee`), sauf à l'activité menée de front, qui ne succède à
 * aucune autre.
 */
export function ligneArretee(macro, ligne, moisDesStatuts) {
  const mois = moisDesStatuts.reduce((somme, [, , nombre]) => somme + nombre, 0);
  const auSalaire = valideAuSalaire(macro.paquet, ligne.affiliation, ligne.annee);
  const placee = ligne.mois_des_statuts.length > 0 || (auSalaire && !ligne.cumulee);
  const arretee = ligneReduite(ligne, mois, placee ? moisDesStatuts : [], trimestresCivils(mois));
  return !auSalaire ? arretee
    : new AnneeCarriere({
      ...arretee,
      trimestres_valides: Math.min(ligne.trimestres_valides, trimestresAuRevenu(macro, [arretee])),
    });
}

/** La ligne réduite à `mois` de ses mois, à leur part de son revenu et à `trimestres` au plus. */
function ligneReduite(ligne, mois, moisDesStatuts, trimestres) {
  const part = mois / Math.round(ligne.fraction_annee * MOIS_PAR_AN);
  return new AnneeCarriere({
    ...ligne, fraction_annee: mois / MOIS_PAR_AN, revenu: ligne.revenu * part,
    mois_des_statuts: moisDesStatuts,
    revenu_reference: ligne.revenu_reference * part,
    revenu_avpf: ligne.revenu_avpf * part, revenu_retabli: ligne.revenu_retabli * part,
    trimestres_valides: Math.min(ligne.trimestres_valides, trimestres),
  });
}

/**
 * LE SALAIRE D'UNE ANNÉE est celui de tous ses emplois au même régime, qu'ils s'y suivent ou s'y
 * doublent : « autant de trimestres que le salaire annuel [...] représente de fois » le seuil
 * (R. 351-9 ; D. 634-1 pour le revenu de l'artisan et du commerçant). Ceux que leur somme vaut
 * de plus que chacun vont au dernier.
 */
function auRevenuDeLAnnee(lignes, macro, fin) {
  const ensemble = new Map();
  lignes.forEach((ligne, rang) => {
    const code = ligne.cotisations_versees && !ligne.micro
      ? regimeAuRevenu(macro.paquet, ligne.affiliation, ligne.annee) : null;
    if (code !== null) {
      const { sans_employeur: aSonCompte } = macro.paquet.affiliations[ligne.affiliation];
      const cle = `${ligne.annee}:${code}:${aSonCompte}`;
      ensemble.set(cle, [...(ensemble.get(cle) ?? []), rang]);
    }
  });
  const completes = [...lignes];
  for (const rangs of ensemble.values()) {
    const siennes = rangs.map((rang) => lignes[rang]);
    const { annee, affiliation } = siennes.at(-1);
    const manque = siennes.length < 2 ? 0 : Math.min(
      plafondDeLAnneeDEmploi(macro.paquet, affiliation, annee, MOIS_PAR_AN, fin),
      trimestresAuRevenu(macro, siennes),
    ) - siennes.reduce((total, ligne) => total + ligne.trimestres_valides, 0);
    if (manque > 0) {
      const derniere = siennes.at(-1);
      completes[rangs.at(-1)] = new AnneeCarriere({
        ...derniere, trimestres_valides: derniere.trimestres_valides + manque,
      });
    }
  }
  return completes;
}

/**
 * L'année où le statut n'est affilié à AUCUN RÉGIME DE BASE : sa période le
 * dit (`sans_regime_de_base: true`), ou son seuil retire, au revenu de
 * l'année, tous les régimes de base qu'elle nomme. L'élu local que
 * l'Ircantec seule couvre, qu'aucun régime ne couvre avant 1973, ou dont
 * l'indemnité ne dépasse pas la moitié du plafond depuis 2013 (L. 382-31,
 * D. 382-34) : la durée d'assurance ne se compte que « tant dans le régime
 * général que dans un ou plusieurs autres régimes obligatoires » (L. 351-1),
 * et la complémentaire n'en valide aucun trimestre. Fiche
 * `elus_locaux_affiliation`.
 */
const etagesParPaquet = new WeakMap();

export function sansRegimeDeBase(paquet, affiliation, annee, revenu = null, plafond = null) {
  const profil = propre(paquet.affiliations ?? {}, affiliation);
  const periode = (profil?.periodes ?? []).find(
    (p) => p.debut <= annee && (p.fin === null || p.fin === undefined || annee <= p.fin));
  if (periode === undefined) {
    return false;
  }
  if (periode.sans_regime_de_base === true) {
    return true;
  }
  const seuils = periode.seuil_pass ?? null;
  if (seuils === null || revenu === null || plafond === null) {
    return false;
  }
  if (!etagesParPaquet.has(paquet)) {
    etagesParPaquet.set(paquet, new Map((paquet.regimes ?? []).map((r) => [r.code, r.etage])));
  }
  const etages = etagesParPaquet.get(paquet);
  return !(periode.regimes ?? []).some(
    (code) => etages.get(code) !== "complementaire"
      && (!(code in seuils) || revenu > Number(seuils[code]) * plafond));
}

function ligneAnnuelle({
  annee,
  revenu,
  affiliation,
  type_periode: typePeriode,
  macro,
  part,
  part_primes: partPrimes,
  trimestresMaximum,
  trimestresDeclares = null,
  quotite = 1.0,
  micro = "",
  maladieHorsRsi = false,
  dispense = "",
  lodeom = "",
  outreMer = "",
  cumulee = false,
  moisDesStatuts = [],
  sexe = "",
}) {
  if (outreMer && !Object.hasOwn(DEPARTEMENTS_D_OUTRE_MER, outreMer)) {
    throw new Error(`département d'outre-mer inconnu : ${outreMer} — `
      + Object.keys(DEPARTEMENTS_D_OUTRE_MER).join(", "));
  }
  const cotise = typePeriode === "emploi";
  const motifs = macro.paquet.periodes_non_travaillees ?? {};
  const saisi = revenu;
  if (cotise) {
    revenu = assietteDuConjointCollaborateur(macro, affiliation, annee, revenu, part);
  }
  // Le conjoint sans assiette saisie cotise au forfait, qui remplace le revenu.
  const forfaitConjoint = cotise && revenu !== saisi;
  const regle = cotise ? null
    : (propre(motifs, typePeriode) ?? propre(motifs, "sans_activite") ?? null);
  const ouvreComplementaires = regle !== null && regle[1] === true;
  // Ces points sont-ils PAYÉS ? Par l'Unédic pour le chômage ; la maladie les
  // reçoit sans contrepartie de cotisations.
  const complementairesVersees = ouvreComplementaires && regle[7] === true;
  // L'AVPF du père ne court que depuis le 1er janvier 1985 (`ANNEE_AVPF_DES_HOMMES`).
  const ouvreAvpf = regle !== null && regle[3] === true
    && !(sexe === "H" && annee < ANNEE_AVPF_DES_HOMMES);
  // Services et durée d'assurance ne sont pas la même case : la première
  // proratise la pension de la fonction publique, la seconde celle du régime
  // général. Une année de chômage indemnisé en valide quatre trimestres à la
  // CNAV et aucun service à l'État.
  const ouvreServices = cotise || regle === null || regle[4] === true;
  const plafondServices = (cotise || regle === null) ? 0 : regle[5];
  // La carrière longue compte la durée COTISÉE, que D. 351-1-2 complète d'une
  // liste fermée de périodes qu'il répute telles, chacune sous sa limite.
  const natureReputes = (cotise || regle === null) ? "" : regle[6];
  // L'ASSIETTE MINIMALE DES INDÉPENDANTS : un artisan qui déclare 3 000 €
  // cotise en 2026 sur 450 SMIC horaires et valide trois trimestres au lieu
  // d'un. Le revenu de la ligne reste celui qu'il a déclaré. À Mayotte, le
  // Smic de Mayotte (décret n° 2011-2085, article 4-2).
  // L'année cotisée au revenu nul la subit aussi, là où le texte ne l'en
  // excepte pas : l'artisan qui déclare 0 € en 2010 cotise sur 200 heures du
  // Smic, 1 772 € (D. 633-2 ; colonne `revenu_nul`) ; sauf sur le relevé qui
  // ne lui porte aucun trimestre : la caisse dit qu'elle n'a rien cotisé.
  let minimale = 0.0;
  if (cotise && !micro) {
    const regleMinimale = assietteMinimale(macro.paquet, affiliation, annee);
    if (regleMinimale !== null && (revenu > 0
        || (regleMinimale[9] === true && trimestresDeclares !== 0))) {
      minimale = montantAssietteMinimale(regleMinimale,
        macro.plafond_securite_sociale.valeur(annee),
        macro.smicHoraireDe(annee, macro.statutsDeMayotte.has(affiliation)), part);
    }
  }
  // LES DISPENSES (L. 613-11, D. 642-4) : l'artisan au RSA qui déclare
  // 3 000 € en 2026 cotise sur 3 000 €, et ne valide qu'un trimestre.
  const dispenseRetenue = cotise && dispense
    ? dispenseAssietteMinimale(macro.paquet, dispense, affiliation, annee) : "";
  if (dispenseRetenue) {
    minimale = 0.0;
  }
  // L'EXONÉRATION DES INDÉPENDANTS D'OUTRE-MER (L. 756-3, L. 756-5, D. 756-7) :
  // l'artisan de La Réunion qui déclare 300 € en 2010 ne verse aucune
  // cotisation, pas même sur l'assiette minimale, et l'année ne lui ouvre aucun
  // droit ; de 1973 à 1975, quel que soit son revenu (décret n° 75-1098,
  // article 11). Voir le Python.
  const exoneree = Boolean(cotise && outreMer && !micro
    && exonereOutreMer(macro.paquet, affiliation, annee, revenu));
  if (exoneree) {
    minimale = 0.0;
  }
  // Une fraction ne se déclare que des services de la fonction publique et du
  // personnel de la caisse des mines, au jour (`jours_de_services`) ; la durée en trimestres
  // entiers que les autres régimes lisent l'arrondit au mois et demi.
  // Les seuils que la caisse publie, en 2015 et de 2017 à 2019, valident à
  // la place du revenu cotisé (`trimestresAuxSeuilsMicro`) ; en 2014 et en
  // 2015, ceux de qui ne relève pas de la maladie du RSI, s'il le dit.
  const horsRsi = maladieHorsRsi && trimestresDeclares === null && cotise && micro
    ? trimestresAuxSeuilsMicro(macro.paquet.seuils_micro_hors_maladie_rsi, micro, annee,
      revenu) : null;
  const publies = horsRsi !== null ? horsRsi : trimestresDeclares === null && cotise && micro
    ? trimestresAuxSeuilsMicro(macro.paquet.seuils_micro, micro, annee, revenu) : null;
  // L'année exonérée n'en valide aucun, même quand son revenu passe le seuil
  // d'un trimestre : 2 500 F en 1976, quand deux cents heures du SMIC de la
  // Martinique en valaient moins.
  const sansBase = cotise && sansRegimeDeBase(macro.paquet, affiliation, annee, revenu,
    macro.plafond_securite_sociale.valeur(annee));
  // L'ABATTEMENT DES INDÉPENDANTS D'OUTRE-MER (décret n° 75-1098, articles 3 et
  // 10) : le commerçant de la Martinique qui déclare 40 000 F en 1977 cotise au
  // régime de base sur 20 000 F, qui valident ses trimestres (`revenuValidant`) et que
  // liquide ce régime (`assietteDeReference`) ; la ligne garde le revenu déclaré, sur
  // lequel cotise la complémentaire.
  const trimestres = trimestresDeclares === null
    ? (publies !== null ? publies : exoneree || sansBase ? 0 : cotise ? macro.trimestresValides(
      revenuValidant(macro, {
        annee, affiliation, revenu, micro, outre_mer: outreMer, fraction_annee: part,
        assiette_minimale_base: minimale,
      }), annee, outreMer, part, macro.statutsAssuresSociaux.has(affiliation),
      macro.statutsDeMayotte.has(affiliation))
      : (regle !== null ? regle[0] : 4))
    : Math.floor(trimestresDeclares + 0.5);
  return new AnneeCarriere({
    annee,
    revenu: cotise ? revenu : 0.0,
    affiliation,
    type_periode: typePeriode,
    // Un trimestre s'acquiert par un montant cotisé — 150 fois le SMIC horaire
    // depuis 2014, 200 avant. Les périodes assimilées en valident quatre sans
    // condition de montant : c'est tout leur objet.
    // Le montant commande le nombre de trimestres, au plus quatre (R. 351-9) ;
    // l'année du départ, les trimestres civils écoulés avant la date d'effet
    // (R. 351-1) ; hors des régimes au revenu, ceux des mois de l'année
    // (`plafondDeLAnneeDEmploi`).
    trimestres_valides: Math.min(trimestresMaximum, trimestres),
    assiette_minimale_base: minimale,
    dispense_assiette_minimale: dispenseRetenue,
    // Le barème de la Lodeom de l'employeur, que seule la fiche de paie lit.
    lodeom: cotise ? lodeom : "",
    // Le département d'outre-mer, qui a donné son seuil aux trimestres.
    outre_mer: cotise ? outreMer : "",
    micro,
    forfait_conjoint: forfaitConjoint,
    // Pendant une période indemnisée, les régimes complémentaires attribuent
    // des points sur le salaire d'avant. L'Unédic les paie pour le chômage ;
    // l'Agirc-Arrco les donne pour la maladie, sans contrepartie.
    revenu_reference: revenuReference(annee, revenu, typePeriode, ouvreComplementaires,
      macro, part),
    familles_cotisantes: ouvreComplementaires ? ["complementaire_prive"] : [],
    familles_financees: complementairesVersees ? ["complementaire_prive"] : [],
    cotisations_versees: cotise && !exoneree,
    fraction_annee: part,
    part_primes: partPrimes,
    quotite: cotise ? quotite : 1.0,
    // Assurance vieillesse des parents au foyer : la CNAF cotise au régime
    // général sur une assiette forfaitaire de 169 heures par mois du SMIC du
    // 1er juillet de l'année précédente (R. 381-3), que la Cnav publie date par
    // date depuis juillet 1972. Voir le Python.
    revenu_avpf: (!cotise && ouvreAvpf)
      ? macro.revenuAvpf(annee) * part
      : 0.0,
    services_fonction_publique: ouvreServices,
    services_plafond_trimestres_par_enfant: plafondServices,
    reputes_cotises_nature: natureReputes,
    jours_de_services: trimestresDeclares === null
      ? null : Math.floor(trimestresDeclares * 90 + 0.5),
    cumulee,
    mois_des_statuts: moisDesStatuts,
    trimestres_au_mois: cotise && moisDesStatuts.length > 0
      && !valideAuSalaire(macro.paquet, affiliation, annee) && trimestres >= trimestresMaximum,
  });
}

/**
 * Les trimestres civils que ces durées, en mois, n'achèvent qu'ensemble : un pour quatre mois
 * et huit, qui en font quatre, trois à part.
 */
export function trimestresAcheves(mois) {
  const somme = (nombres) => nombres.reduce((total, nombre) => total + nombre, 0);
  return trimestresCivils(somme(mois)) - somme(mois.map(trimestresCivils));
}

/**
 * L'année d'entrée dans ce statut, ou dans ces statuts pris ensemble, parmi ces lignes — d'une
 * carrière, ou d'un relevé saisi —, null s'il n'y figure pas : sa première année d'emploi. Les
 * textes datent l'entrée du recrutement ou de l'installation, qu'une ligne ne
 * dit que par une année d'emploi : une année d'interruption sous le statut,
 * non travaillée, ne l'ouvre pas. Un statut qu'aucune année d'emploi ne porte
 * se date de sa première ligne. Voir le Python (`Carriere._entrees`).
 */
export function anneeDEntree(lignes, ...affiliations) {
  let premiere = null;
  let emploi = null;
  for (const ligne of lignes) {
    if (!affiliations.includes(ligne.affiliation)) continue;
    if (premiere === null || ligne.annee < premiere) premiere = ligne.annee;
    if ((ligne.type_periode ?? "emploi") === "emploi"
      && (emploi === null || ligne.annee < emploi)) {
      emploi = ligne.annee;
    }
  }
  return emploi ?? premiere;
}

/**
 * Les retours à ces statuts, pris ensemble, parmi ces lignes — d'une carrière,
 * ou de la saisie qui la bâtira —, dans l'ordre : chaque emploi qui y suit un
 * autre après un mois au moins sans emploi sous eux, `{reprise, depart,
 * suspendu}` — son premier mois, le dernier mois de l'emploi d'avant, et s'ils
 * ne sont séparés que d'années entières dont chacune porte une interruption de
 * l'un d'eux qui le suspend. Une année d'emploi court de janvier à décembre,
 * sauf celle où un métier succède à un autre, où chaque statut a ses mois
 * (`mois_des_statuts`). Un seul statut, d'ordinaire ; deux quand on passe de l'un
 * à l'autre sans rompre son contrat (`Affiliations.statutsDuContrat`).
 */
export function retoursAuStatut(lignes, affiliations) {
  const emplois = [];
  const suspendues = new Set();
  for (const ligne of lignes) {
    const nature = ligne.type_periode ?? "emploi";
    if (nature !== "emploi") {
      if (affiliations.includes(ligne.affiliation) && !INTERRUPTIONS_DE_RUPTURE.has(nature)) {
        suspendues.add(ligne.annee);
      }
      continue;
    }
    const tranches = ligne.mois_des_statuts?.length > 0
      ? ligne.mois_des_statuts : [[ligne.affiliation, 1, MOIS_PAR_AN]];
    for (const [statut, debut, mois] of tranches) {
      if (affiliations.includes(statut)) {
        const premier = new DateMois(ligne.annee, debut);
        emplois.push([premier, premier.plusMois(mois - 1)]);
      }
    }
  }
  emplois.sort(([a], [b]) => a.rang - b.rang);
  const retours = [];
  let depart = null;
  for (const [reprise, dernier] of emplois) {
    if (depart !== null && reprise.rang > depart.rang + 1) {
      let suspendu = depart.mois === MOIS_PAR_AN && reprise.mois === 1;
      for (let annee = depart.annee + 1; annee < reprise.annee; annee += 1) {
        if (!suspendues.has(annee)) suspendu = false;
      }
      retours.push({ reprise, depart, suspendu });
    }
    if (depart === null || dernier.rang > depart.rang) depart = dernier;
  }
  return retours;
}

const TRANCHES_PAR_CARRIERE = new WeakMap();
const RETOURS_PAR_CARRIERE = new WeakMap();

/**
 * Carrière complète d'un assuré.
 *
 * **Une ligne par année ET PAR ACTIVITÉ.** Une année ne porte d'ordinaire
 * qu'une ligne ; celle où l'assuré a exercé deux activités, à la fois ou l'une
 * après l'autre (`mois_des_statuts`), en porte une par statut, et deux lignes de
 * la même année ne partagent jamais leur statut. L'activité PRINCIPALE — celle
 * du parcours qui occupe le plus de mois, ou la première du relevé — est celle
 * que {@link ligne} rend. Ce que le droit compte TOUS RÉGIMES ne dépasse jamais
 * quatre trimestres par année civile : {@link trimestresCumules}.
 * Portage de `carriere.py`, qui porte les sources.
 */
export class Carriere {
  constructor({
    annee_naissance,
    sexe,
    lignes = [],
    //: Mois de naissance, 1 à 12. Le droit coupe deux générations en cours
    //: d'année — au 1er juillet 1951 et au 1er septembre 1961 — et l'âge à la
    //: liquidation ne se lit qu'à partir de lui.
    mois_naissance = 1,
    //: Âge de liquidation effectif (réel pour un retraité, souhaité sinon).
    age_liquidation = null,
    //: Jour de naissance déclaré, 1 à 31 ; nul quand la saisie ne le dit pas,
    //: et la chronologie le présume (`jour_de_naissance`). Il décide du mois
    //: d'où les âges se comptent, jamais de la génération. Voir `carriere.py`.
    jour_naissance = null,
    //: Sans effet notionnel : utilisé par le seul scénario « système actuel ».
    nombre_enfants = 0,
    //: Les naissances déclarées des premiers enfants, dans l'ordre : celles
    //: des autres sont présumées. Voir `carriere.py`.
    naissances_enfants = [],
    identifiant = "assuré",
    dates_entree = {},
    //: La chronologie dont la carrière est la vue, complétée par les
    //: présomptions. Une carrière construite ligne à ligne en reçoit une,
    //: tirée de ses champs ; une copie de travail garde celle dont elle vient.
    //: Le paquet ne passant pas par ici, une carrière construite ligne à ligne
    //: AVEC des enfants reçoit sa chronologie complétée : le moteur n'en
    //: construit aucune, seul un test pourrait le faire.
    chronologie = null,
    personne = chrono.ASSURE,
    //: Les années de l'activité exercée APRÈS le départ, le cumul
    //: emploi-retraite : hors des lignes, que le départ arrête. Voir
    //: `carriere.py`.
    lignes_apres_depart = [],
    //: La carrière arrêtée au décès, pour la pension que la personne « eût
    //: obtenue » : sans décote ni coefficient d'anticipation (R. 353-6 ;
    //: L. 14, I, du code des pensions). Voir `carriere.py`.
    au_deces = false,
    //: Le mois où chaque régime liquide sa pension (code -> `DateMois`), quand ils n'ont pas
    //: tous le même (`departs.liquiderLesDeparts`) : la pension que l'un a servie avant garde
    //: les règles de sa date, et ce qu'elle a compté entre à la durée des suivantes.
    dates_des_pensions = new Map(),
    //: Ce que `arreteeAuDeces` a arrêté : la carrière `entiere`, et le mois de l'`arret`.
    interruption = null,
    //: Le jour d'effet dont la durée requise se lit, « AAAA-MM-JJ », quand ce n'est pas celui de la
    //: liquidation : celui de la pension à venir, dans la liquidation fictive des droits acquis
    //: (`ScenarioNotionnel.carriereFigee`).
    effet_de_la_duree = null,
  }) {
    if (sexe !== "H" && sexe !== "F") {
      throw new Error(`sexe attendu 'H' ou 'F', reçu ${sexe}`);
    }
    if (!(mois_naissance >= 1 && mois_naissance <= 12)) {
      throw new Error(
        `mois de naissance attendu entre 1 et 12, reçu ${mois_naissance}`,
      );
    }
    if (jour_naissance !== null && !(jour_naissance >= 1 && jour_naissance <= 31)) {
      throw new Error(
        `jour de naissance attendu entre 1 et 31, reçu ${jour_naissance}`,
      );
    }
    this.mois_naissance = mois_naissance;
    this.jour_naissance = jour_naissance;
    this.annee_naissance = annee_naissance;
    this.sexe = sexe;
    this.lignes = [...lignes].sort((a, b) => a.annee - b.annee);
    this.age_liquidation = age_liquidation;
    this.nombre_enfants = nombre_enfants;
    this.naissances_enfants = [...naissances_enfants];
    this.identifiant = identifiant;
    // Mois d'entrée dans chaque statut, tel que le parcours le date : les lignes ne
    // disent que l'année, et la RATP ferme son régime aux recrutés depuis septembre
    // 2023. C'est la date qui décide de la clause du grand-père, pas la première ligne.
    this.dates_entree = dates_entree;
    // Tri STABLE : l'activité principale, donnée la première, reste en tête.
    this._parAnnee = new Map();
    const vues = new Set();
    for (const ligne of this.lignes) {
      const cle = `${ligne.annee}:${ligne.affiliation}`;
      if (vues.has(cle)) {
        throw new Error(
          `${identifiant} : deux lignes de ${ligne.annee} sous le même statut `
          + `'${ligne.affiliation}' — deux emplois du même statut font une `
          + "seule ligne, dont le revenu est la somme",
        );
      }
      vues.add(cle);
      if (!this._parAnnee.has(ligne.annee)) {
        this._parAnnee.set(ligne.annee, []);
      }
      this._parAnnee.get(ligne.annee).push(ligne);
    }
    // Des métiers qui s'y succèdent, celui qui occupe le plus de mois, le premier à égalité.
    const occupee = (ligne) => (ligne.cumulee ? 0.0 : ligne.fraction_annee);
    for (const siennes of this._parAnnee.values()) {
      if (siennes.some((ligne) => ligne.mois_des_statuts.length > 0)) {
        siennes.sort((a, b) => occupee(b) - occupee(a));
      }
    }
    this._plafonds = null;
    this._statutsAu1erJanvier = undefined;
    this.chronologie = chronologie ?? preparer(chrono.duResume(
      annee_naissance, sexe, mois_naissance, age_liquidation, nombre_enfants,
      naissances_enfants, jour_naissance));
    this.personne = personne;
    this.lignes_apres_depart = [...lignes_apres_depart];
    this.au_deces = au_deces;
    this._datesDesPensions = dates_des_pensions;
    this._interruption = interruption;
    this._auMoisDuDeces = undefined;
    this._effetDeLaDuree = effet_de_la_duree;
    this._naissancesDesEnfants = undefined;
    this._enfantInvalide = undefined;
    this._origineDesAges = undefined;
    this._conjoint = undefined;
    this._exConjoints = undefined;
    this._demandesDePension = undefined;
    this._pensionDInvalidite = undefined;
    this._radiationPourInvalidite = undefined;
    this._incapacitePermanente = undefined;
    this._periodesALEtranger = undefined;
    this._pensionsEtrangeres = undefined;
    this._reversionAgricole = undefined;
    this._anneesDeclarees = undefined;
  }

  // -- dates -----------------------------------------------------------------

  get premiereAnnee() {
    return Math.min(...this.lignes.map((ligne) => ligne.annee));
  }

  get derniereAnnee() {
    return Math.max(...this.lignes.map((ligne) => ligne.annee));
  }

  /** Le mois de naissance, tel que l'état civil le porte. */
  get dateNaissance() {
    return new DateMois(this.annee_naissance, this.mois_naissance);
  }

  /**
   * Les années dont un relevé de carrière porte les trimestres : ce que la
   * caisse a validé fait foi. Voir `carriere.py`.
   */
  get anneesDeclarees() {
    if (this._anneesDeclarees === undefined) {
      this._anneesDeclarees = new Set(this.chronologie
        ? chrono.periodes(this.chronologie, this.personne)
          .filter((periode) => (periode.attributs.trimestres ?? null) !== null)
          .map((periode) => chrono.anneeDe(periode.debut))
        : []);
    }
    return this._anneesDeclarees;
  }

  /**
   * Le jour de naissance que la chronologie porte : déclaré, ou posé par la
   * présomption `jour_de_naissance`.
   */
  get jourDeNaissance() {
    return chrono.jourDe(chrono.naissance(this.chronologie, this.personne).debut);
  }

  /**
   * Le mois d'où les âges se comptent. TROIS LECTURES DE LA NAISSANCE : la
   * génération se lit au vrai mois ({@link generation}) ; l'anniversaire tombe
   * dans le mois de naissance ({@link moisDeLAnniversaire}) — une coupure au
   * premier d'un mois, un début d'activité ; l'âge révolu se compte d'ici —
   * une date d'effet, un décompte de trimestres après un âge, l'âge à une
   * date. Voir `carriere.py`.
   */
  get origineDesAges() {
    if (this._origineDesAges === undefined) {
      this._origineDesAges = origineDesAges(this.dateNaissance, this.jourDeNaissance);
    }
    return this._origineDesAges;
  }

  /**
   * Le premier mois au premier jour duquel l'assuré a cet âge : la date
   * d'effet au plus tôt d'une pension ouverte à cet âge.
   */
  dateDeLAge(age) {
    return this.origineDesAges.plusMois(enMois(age));
  }

  /**
   * Le mois où tombe l'anniversaire de cet âge : celui qui se compare à une
   * coupure tombant un premier du mois, qui donne l'année où l'âge est atteint,
   * et où tombe un début d'activité dit par un âge.
   */
  moisDeLAnniversaire(age) {
    return this.dateNaissance.plusMois(enMois(age));
  }

  /** L'âge, en mois révolus, au premier jour de ce mois. */
  ageAu(date) {
    return (date.rang - this.origineDesAges.rang) / MOIS_PAR_AN;
  }

  /**
   * Le décès de la personne (AAAA-MM-JJ), s'il est dit : il ouvre la
   * réversion de son conjoint.
   */
  get deces() {
    const fait = chrono.deces(this.chronologie, this.personne);
    return fait === null ? null : fait.debut;
  }

  /**
   * Les pensions dont la personne dit la date de demande : une `Map` du code du
   * régime au mois où elle la demande. La présomption `depart_de_chaque_regime`
   * date les autres, et une demande ne fait que retarder la pension
   * (`droit/departs.js`). Voir `demandes_de_pension` du Python.
   */
  get demandesDePension() {
    if (this._demandesDePension === undefined) {
      this._demandesDePension = new Map(!this.chronologie ? []
        : chrono.demandesDePension(this.chronologie, this.personne)
          .map((fait) => [fait.attributs.regime, chrono.moisDe(fait.debut)]));
    }
    return this._demandesDePension;
  }

  /**
   * La pension d'invalidité de la Sécurité sociale que la personne touche, quand
   * l'âge légal la trouve invalide : `{debut, presomption, affiliations,
   * categorie}`, le mois où elle a commencé, la présomption qui la pose, les
   * affiliations de son année puis de l'année d'avant, et sa catégorie quand
   * elle se déclare (L. 341-4), `null` sinon. Déclarée, ou présumée depuis le
   * début de l'invalidité par laquelle sa carrière finit (présomption
   * `pension_d_invalidite_de_la_periode`) ; `null` sinon. Voir
   * `pension_d_invalidite` du Python.
   */
  get pensionDInvalidite() {
    if (this._pensionDInvalidite === undefined) {
      const fait = this.chronologie
        ? chrono.decisionMedicale(this.chronologie, this.personne, "pension_d_invalidite")
        : null;
      if (fait !== null) {
        const debut = chrono.moisDe(fait.debut);
        this._pensionDInvalidite = Object.freeze({
          debut, presomption: null, affiliations: this._affiliationsAutour(debut),
          categorie: fait.attributs.categorie ?? null });
      } else {
        const annees = this._lignesPrincipalesFinales("invalidite").map((l) => l.annee);
        const debut = annees.length === 0 ? null : new DateMois(Math.min(...annees), 1);
        this._pensionDInvalidite = debut === null ? null : Object.freeze({
          debut,
          presomption: "pension_d_invalidite_de_la_periode",
          // La période porte l'emploi qu'elle interrompt : le statut de son premier mois.
          affiliations: this._affiliationsAutour(debut.plusMois(1)),
          categorie: null,
        });
      }
    }
    return this._pensionDInvalidite;
  }

  /**
   * Les affiliations de l'année de ce mois et de l'année d'avant, sans doublon, de l'emploi tenu
   * le plus tard avant ce mois au plus ancien : une décision qui prend effet un 1er du mois clôt
   * celui de la veille. Deux emplois tenus jusque-là vont dans l'ordre des lignes.
   */
  _affiliationsAutour(date) {
    const tenuJusquAu = (ligne) => Math.max(0, ...this.tranchesDeLaLigne(ligne)
      .filter(({ annee, debut }) => new DateMois(annee, debut).rang < date.rang)
      .map((tranche) => Math.min(date.rang, finDeLaTranche(tranche).rang)));
    const lignes = [date.annee, date.annee - 1].flatMap((annee) => this.lignesDe(annee))
      .sort((a, b) => tenuJusquAu(b) - tenuJusquAu(a));
    return Object.freeze([...new Set(lignes.map((ligne) => ligne.affiliation))]);
  }

  /**
   * Les dernières lignes principales de la carrière, une par année, tant
   * qu'elles sont de cette nature : vide si la dernière n'en est pas.
   */
  _lignesPrincipalesFinales(typePeriode) {
    const finales = [];
    for (const annee of [...this._parAnnee.keys()].sort((a, b) => b - a)) {
      const principale = this._parAnnee.get(annee)[0];
      if (principale.type_periode !== typePeriode) {
        break;
      }
      finales.push(principale);
    }
    return finales.reverse();
  }

  /**
   * L'inaptitude au travail que la personne déclare, reconnue à la demande de
   * sa pension ou présumée par la loi. Voir `inaptitude` du Python.
   */
  get inaptitude() {
    return Boolean(this.chronologie) && chrono.decisionMedicale(
      this.chronologie, this.personne, "inaptitude") !== null;
  }

  /**
   * La carte de déporté ou interné que la personne déclare. Voir
   * `Carriere.deporte_ou_interne` du Python.
   */
  get deporteOuInterne() {
    return Boolean(this.chronologie) && chrono.titre(
      this.chronologie, this.personne, "deporte_ou_interne") !== null;
  }

  /**
   * Les mois de captivité et de services militaires en temps de guerre que la
   * personne déclare, zéro sans eux. Voir `Carriere.mois_de_guerre` du Python.
   */
  get moisDeGuerre() {
    const fait = this.chronologie
      ? chrono.titre(this.chronologie, this.personne, "ancien_combattant_ou_prisonnier")
      : null;
    return fait === null ? 0 : Math.trunc(fait.attributs.mois);
  }

  /**
   * Le travail manuel des quinze années d'avant le départ, `ouvrier` ou
   * `penible`, que la personne déclare ; `null` sans lui. Voir
   * `Carriere.travail_manuel` du Python.
   */
  get travailManuel() {
    const fait = this.chronologie
      ? chrono.exposition(this.chronologie, this.personne, "travail_manuel")
      : null;
    return fait === null ? null : fait.attributs.nature;
  }

  /**
   * L'emploi que l'agent titulaire de la Banque de France déclare : `active`,
   * l'une des catégories qui ouvrent le droit cinq ans plus tôt (règlement
   * annexé au décret n° 2007-262, article 26, a) ; `null` sans déclaration.
   */
  get emploiDeLaBanque() {
    const fait = this.chronologie
      ? chrono.titre(this.chronologie, this.personne, "emploi_de_la_banque_de_france")
      : null;
    return fait === null ? null : fait.attributs.categorie;
  }

  /**
   * Les années que l'agent des industries électriques et gazières déclare à ce
   * titre de `SERVICES_CLASSES_DES_IEG`, ses services actifs ou insalubres, en
   * équivalent à cent pour cent et sans son service national ; zéro s'il n'en a
   * pas, `null` sans déclaration.
   */
  anneesAuTitre(titre) {
    const fait = this.chronologie
      ? chrono.titre(this.chronologie, this.personne, titre) : null;
    return fait === null ? null : fait.attributs.annees;
  }

  /** La personne déclare-t-elle un titre au taux plein de L. 351-8 ? */
  get titresAuTauxPlein() {
    return this.deporteOuInterne || this.moisDeGuerre > 0 || this.travailManuel !== null;
  }

  /**
   * La radiation des cadres pour invalidité que la personne déclare : `{date,
   * affiliations, imputable, taux}` — son mois, les affiliations de son année
   * puis de l'année d'avant, dont l'emploi qu'elle clôt, son imputabilité au
   * service, le taux d'invalidité en pour cent ; `null` sinon. Voir
   * `radiation_pour_invalidite` du Python.
   */
  get radiationPourInvalidite() {
    if (this._radiationPourInvalidite === undefined) {
      const fait = this.chronologie
        ? chrono.radiationPourInvalidite(this.chronologie, this.personne) : null;
      if (fait === null) {
        this._radiationPourInvalidite = null;
      } else {
        const date = chrono.moisDe(fait.debut);
        this._radiationPourInvalidite = Object.freeze({
          date,
          affiliations: this._affiliationsAutour(date),
          imputable: Boolean(fait.attributs.imputable),
          taux: fait.attributs.taux ?? null,
          tiercePersonne: Boolean(fait.attributs.tierce_personne),
        });
      }
    }
    return this._radiationPourInvalidite;
  }

  /**
   * L'incapacité permanente que la personne déclare : `{debut, taux}`, le mois
   * depuis lequel elle atteint son taux et ce taux ; `null` sans elle. Voir
   * `incapacite_permanente` du Python.
   */
  get incapacitePermanente() {
    if (this._incapacitePermanente === undefined) {
      const fait = this.chronologie
        ? chrono.decisionMedicale(this.chronologie, this.personne, "incapacite_permanente")
        : null;
      this._incapacitePermanente = fait === null ? null : Object.freeze({
        debut: chrono.moisDe(fait.debut),
        taux: Math.trunc(Number(fait.attributs.taux ?? 0)),
      });
    }
    return this._incapacitePermanente;
  }

  /**
   * Les périodes que la personne a passées hors de France, dans l'ordre où elle
   * les déclare : `{pays, debut, fin, activite}`, leur État, leurs deux mois en
   * `DateMois`, la fin exclue, leur activité. Les années de la carrière qu'elles
   * occupent y sont des années sans activité. Voir `periodes_a_l_etranger` du
   * Python.
   */
  get periodesALEtranger() {
    if (this._periodesALEtranger === undefined) {
      this._periodesALEtranger = Object.freeze(!this.chronologie ? []
        : chrono.periodesALEtranger(this.chronologie, this.personne).map(
          (fait) => Object.freeze({
            pays: fait.territoire, debut: chrono.moisDe(fait.debut),
            fin: chrono.moisDe(fait.fin), activite: fait.attributs.activite })));
    }
    return this._periodesALEtranger;
  }

  /**
   * Les pensions que des régimes étrangers servent à la personne, dans l'ordre
   * où elle les déclare : `{pays, debut, mensuel}`, leur État, leur mois en
   * `DateMois`, leur montant mensuel en euros de ce mois. Voir
   * `pensions_etrangeres` du Python.
   */
  get pensionsEtrangeres() {
    if (this._pensionsEtrangeres === undefined) {
      this._pensionsEtrangeres = Object.freeze(!this.chronologie ? []
        : chrono.pensionsEtrangeres(this.chronologie, this.personne).map(
          (fait) => Object.freeze({
            pays: fait.territoire, debut: chrono.moisDe(fait.debut),
            mensuel: fait.montant.mensuel })));
    }
    return this._pensionsEtrangeres;
  }

  /**
   * La réversion que le régime des non-salariés agricoles sert à la personne,
   * si elle la déclare : `{debut, mensuel}`, son mois en `DateMois` et son
   * montant mensuel en euros de ce mois ; `null` sinon (présomption
   * `pas_de_reversion_agricole`). Voir `reversion_agricole` du Python.
   */
  get reversionAgricole() {
    if (this._reversionAgricole === undefined) {
      const fait = this.chronologie
        ? chrono.reversionAgricole(this.chronologie, this.personne) : null;
      this._reversionAgricole = fait === null ? null : Object.freeze({
        debut: chrono.moisDe(fait.debut), mensuel: fait.montant.mensuel });
    }
    return this._reversionAgricole;
  }

  /**
   * L'État où la personne réside après son départ, quand elle le déclare hors
   * de France ; `null` sinon. Voir `residence` du Python.
   */
  get residence() {
    const fait = this.chronologie ? chrono.residence(this.chronologie, this.personne) : null;
    return fait === null ? null : fait.territoire ?? null;
  }

  /**
   * Les mois que la personne passe en France chaque année après son départ,
   * quand elle les dit ; `null` sinon : toute l'année, pour qui y réside. Voir
   * `mois_en_france` du Python.
   */
  get moisEnFrance() {
    const fait = this.chronologie ? chrono.residence(this.chronologie, this.personne) : null;
    return fait === null ? null : fait.attributs.mois_en_france ?? null;
  }

  /**
   * Où la personne réside en France après son départ, quand elle le dit : la
   * métropole, ou le code d'une collectivité (`RESIDENCES_EN_FRANCE`) ; `null`
   * sinon. Voir `residence` du Python.
   */
  get collectivite() {
    const fait = this.chronologie ? chrono.residence(this.chronologie, this.personne) : null;
    return fait === null ? null : fait.attributs.collectivite ?? null;
  }

  /**
   * L'activité que la personne exerce après son départ, si elle la dit :
   * `{debut, fin, affiliation, employeur}`, les deux mois en `DateMois`, la fin
   * exclue ; `null` sinon.
   */
  get emploiRetraite() {
    if (!this.chronologie) {
      return null;
    }
    const fait = chrono.emploiRetraite(this.chronologie, this.personne);
    return fait === null ? null : {
      debut: chrono.moisDe(fait.debut), fin: chrono.moisDe(fait.fin),
      affiliation: fait.attributs.affiliation, employeur: fait.attributs.employeur,
    };
  }

  /**
   * La retraite progressive que la personne demande, si elle la dit : `[mois,
   * quotité]`, le mois où elle prend effet et la quotité du temps partiel
   * gardé jusqu'au départ (`droit/progressive.js`) ; `null` sinon.
   */
  get retraiteProgressive() {
    if (!this.chronologie) {
      return null;
    }
    const fait = chrono.retraiteProgressive(this.chronologie, this.personne);
    return fait === null ? null : [chrono.moisDe(fait.debut), fait.attributs.quotite];
  }

  /**
   * Le conjoint de la personne, que son mariage lui relie : `{personne,
   * naissance, sexe, mariage, mariage_presume, ressources, invalidite,
   * revenus_d_activite, fin_d_activite, variations_d_activite, nouvelle_union,
   * ressources_du_nouveau_conjoint, nouvelle_union_depuis, nouvelle_union_fin,
   * variations_du_nouveau_conjoint, retraite}`, tel que la chronologie le
   * porte ; `null` sans conjoint déclaré. Voir `Conjoint` du Python.
   */
  get conjoint() {
    if (this._conjoint === undefined) {
      const autre = chrono.conjoint(this.chronologie, this.personne);
      if (autre === null) {
        this._conjoint = null;
      } else {
        const naissance = chrono.naissance(this.chronologie, autre);
        const union = chrono.union(this.chronologie, this.personne);
        const [nouvelleUnion, apport] = chrono.menage(this.chronologie, autre)
          ?? [null, null];
        this._conjoint = Object.freeze({
          personne: autre,
          naissance: naissance.debut,
          sexe: naissance.attributs.sexe,
          mariage: union.debut,
          mariage_presume: union.origine === "presume",
          ressources: chrono.ressources(this.chronologie, autre),
          invalidite: chrono.decisionMedicale(this.chronologie, autre, "invalidite")?.debut
            ?? null,
          revenus_d_activite: chrono.revenusDActivite(this.chronologie, autre),
          fin_d_activite: chrono.finDActivite(this.chronologie, autre),
          variations_d_activite: chrono.variationsDActivite(this.chronologie, autre),
          nouvelle_union: nouvelleUnion,
          ressources_du_nouveau_conjoint: apport,
          nouvelle_union_depuis: chrono.debutDuMenage(this.chronologie, autre),
          nouvelle_union_fin: chrono.finDuMenage(this.chronologie, autre),
          variations_du_nouveau_conjoint: chrono.variationsDuMenage(this.chronologie, autre),
          retraite: chrono.depart(this.chronologie, autre)?.debut ?? null,
        });
      }
    }
    return this._conjoint;
  }

  /**
   * Les précédents conjoints de la personne, divorcés : `[{personne, mariage,
   * divorce, remariage}, …]`, dans l'ordre de leurs mariages ; vide sans eux.
   * Voir `ex_conjoints` du Python.
   */
  get exConjoints() {
    if (this._exConjoints === undefined) {
      this._exConjoints = this.chronologie
        ? Object.freeze(chrono.exConjoints(this.chronologie, this.personne).map(
          ([autre, union]) => Object.freeze({
            personne: autre, mariage: union.debut, divorce: union.fin.date,
            remariage: chrono.debutDuMenage(this.chronologie, autre),
            aSonProfit: Array.isArray(union.fin.au_profit_exclusif_de)
              ? union.fin.au_profit_exclusif_de.includes(autre) : null,
          })))
        : Object.freeze([]);
    }
    return this._exConjoints;
  }

  /**
   * Chaque enfant et sa naissance (AAAA-MM-JJ), `[enfant, naissance]`, dans
   * l'ordre de leurs filiations, telles que la chronologie les porte :
   * déclarées, ou présumées aux trente ans de l'assuré tant que rien n'est
   * déclaré (présomption `naissance_des_enfants`). Vide sans enfant. Chaque
   * enfant compte à sa date. Voir `carriere.py`.
   */
  get naissancesDesEnfants() {
    if (this._naissancesDesEnfants === undefined) {
      const naissances = [];
      for (const enfant of chrono.enfants(this.chronologie, this.personne)) {
        const naissance = chrono.naissance(this.chronologie, enfant);
        if (naissance === null) {
          throw new Error(`${this.identifiant} : la naissance de ${enfant} n'est `
            + "ni déclarée ni présumée");
        }
        naissances.push([enfant, naissance.debut]);
      }
      this._naissancesDesEnfants = naissances;
    }
    return this._naissancesDesEnfants;
  }

  /**
   * Le premier mois où l'un des enfants que `compte(naissance)` retient est « âgé
   * de plus d'un an et atteint d'une invalidité égale ou supérieure à 80 % » (L. 24,
   * I, 3°, du code des pensions) au premier jour : le mois qui suit son premier
   * anniversaire, ou celui où son invalidité court dès le premier ; null sans
   * enfant invalide.
   */
  enfantInvalideParmi(compte) {
    let premier = null;
    for (const [enfant, naissance] of this.naissancesDesEnfants) {
      const depuis = compte(naissance)
        ? chrono.invaliditeDeLEnfant(this.chronologie, enfant) : null;
      if (depuis === null) {
        continue;
      }
      const unAn = new DateMois(Number(naissance.slice(0, 4)) + 1,
        Number(naissance.slice(5, 7))).plusMois(1);
      let invalide = new DateMois(Number(depuis.slice(0, 4)), Number(depuis.slice(5, 7)));
      if (Number(depuis.slice(8, 10)) > 1) {
        invalide = invalide.plusMois(1);
      }
      const mois = invalide.rang > unAn.rang ? invalide : unAn;
      if (premier === null || mois.rang < premier.rang) {
        premier = mois;
      }
    }
    return premier;
  }

  /** Le premier mois où l'un de tous les enfants l'est (`enfantInvalideParmi`). */
  get enfantInvalide() {
    if (this._enfantInvalide === undefined) {
      this._enfantInvalide = this.enfantInvalideParmi(() => true);
    }
    return this._enfantInvalide;
  }

  /**
   * Le jour depuis lequel chacun de ses enfants est invalide à 80 %, reconnu tel avant
   * son anniversaire de tant d'`ans` ; null s'il ne l'est pas. Dans l'ordre de
   * `naissancesDesEnfants`.
   */
  invaliditesDesEnfantsAvant(ans) {
    return this.naissancesDesEnfants.map(([enfant, naissance]) => {
      const depuis = chrono.invaliditeDeLEnfant(this.chronologie, enfant);
      return depuis !== null && depuis < chrono.plusAns(naissance, ans) ? depuis : null;
    });
  }

  /** Combien de ses enfants le sont à ce `jour`. */
  enfantsInvalidesAvant(ans, jour) {
    return this.invaliditesDesEnfantsAvant(ans)
      .filter((depuis) => depuis !== null && depuis <= jour).length;
  }

  /**
   * Génération, mois compris — la clé des tables par génération. Deux textes
   * ne coupent pas au 1er janvier : la loi du 9 novembre 2010 vise les assurés
   * nés à compter du 1er juillet 1951, celle du 14 avril 2023 ceux nés à
   * compter du 1er septembre 1961.
   *
   * L'ARRONDI À TROIS DÉCIMALES N'EST PAS COSMÉTIQUE : les tables écrivent le
   * 1er septembre `1961.667`, quand huit douzièmes valent 1961,666 666… Sans
   * lui, la lecture en escalier rendait à l'assuré né en septembre 1961 la
   * marche d'août — 168 trimestres au lieu de 169, et 62 ans au lieu de 62 ans
   * et trois mois, pour le mois-même que la loi du 14 avril 2023 désigne.
   */
  get generation() {
    return Math.round(
      (this.annee_naissance + (this.mois_naissance - 1) / 12) * 1000) / 1000;
  }

  /**
   * Mois où la pension prend effet.
   *
   * L'âge de liquidation est compté en mois depuis le mois d'où les âges se
   * comptent : né en mars 1962, parti à soixante-quatre ans et six mois,
   * l'assuré liquide en septembre 2026. Le modèle arrondissait auparavant à l'année la plus
   * proche, et l'arrondi au pair déplaçait la liquidation selon la parité du
   * millésime.
   */
  get dateLiquidation() {
    if (this.age_liquidation === null) {
      throw new Error(`${this.identifiant} : âge de liquidation non renseigné`);
    }
    return this.dateDeLAge(this.age_liquidation);
  }

  get anneeLiquidation() {
    return this.dateLiquidation.annee;
  }

  get moisLiquidation() {
    return this.dateLiquidation.mois;
  }

  /** Part de l'année de liquidation qui précède le point de départ. */
  get fractionAnneeLiquidation() {
    return (this.moisLiquidation - 1) / 12;
  }

  // -- prolongation ----------------------------------------------------------

  /**
   * La même carrière, poursuivie jusqu'à un départ à `ageLiquidation`.
   *
   * C'est ce que fait l'âge légal de la proposition à qui serait parti plus
   * tôt sous le droit en vigueur : il travaille jusqu'à l'âge légal. Rien de
   * ce qui précède ne bouge. LA CONVENTION, ET IL N'Y EN A QU'UNE : la
   * dernière année se prolonge — même statut, même nature de période, même
   * salaire RELATIF, avancé chaque année au rythme du salaire moyen —, TOUTE
   * la dernière année : l'activité principale et chaque activité cumulée qui
   * court encore au départ, à son propre revenu. Une activité cumulée qui
   * s'arrête dans la dernière année, avant le départ, ne se prolonge pas. Une
   * carrière qui s'arrêtait avant son départ finissait sans activité, et le
   * report n'ajoute alors aucune ligne. Rend la carrière elle-même quand le
   * départ demandé ne tombe pas après le sien. `attenteTravaillee = false`
   * fait l'autre hypothèse : l'attente se passe sans activité, aucune ligne
   * ne s'ajoute. Voir `carriere.py`.
   */
  /**
   * La même carrière, portant d'autres lignes : une carrière ne se modifie pas
   * après son constructeur, qui veut en changer les lignes en construit une
   * autre.
   */
  avecLignes(lignes, dates_entree = this.dates_entree) {
    return new Carriere({
      annee_naissance: this.annee_naissance,
      sexe: this.sexe,
      lignes: [...lignes],
      mois_naissance: this.mois_naissance,
      age_liquidation: this.age_liquidation,
      jour_naissance: this.jour_naissance,
      nombre_enfants: this.nombre_enfants,
      naissances_enfants: this.naissances_enfants,
      identifiant: this.identifiant,
      dates_entree: { ...dates_entree },
      chronologie: this.chronologie,
      personne: this.personne,
      lignes_apres_depart: this.lignes_apres_depart,
      au_deces: this.au_deces,
      dates_des_pensions: this._datesDesPensions,
      interruption: this._interruption,
      effet_de_la_duree: this._effetDeLaDuree,
    });
  }

  /** Le jour d'effet dont la durée requise se lit, ou `null` : celui de la liquidation. */
  get effetDeLaDuree() {
    return this._effetDeLaDuree;
  }

  /** Le mois où chaque régime liquide, quand ils n'ont pas tous le même (`dates_des_pensions`). */
  get datesDesPensions() {
    return this._datesDesPensions;
  }

  /** La même carrière, qui le sait. */
  avecLesDatesDesPensions(dates) {
    const carriere = this.avecLignes(this.lignes);
    carriere._datesDesPensions = dates;
    return carriere;
  }

  /**
   * La même carrière, liquidée au premier jour de `date` : la vue qu'une
   * liquidation lit quand un régime ne liquide pas au départ déclaré
   * (`droit/departs.js`). Rendue telle quelle quand la date est déjà celle de
   * la liquidation. Voir `carriere.py`.
   */
  liquideeAu(date) {
    if (this.age_liquidation !== null && this.dateLiquidation.rang === date.rang) {
      return this;
    }
    return new Carriere({
      annee_naissance: this.annee_naissance,
      sexe: this.sexe,
      lignes: [...this.lignes],
      mois_naissance: this.mois_naissance,
      age_liquidation: this.ageAu(date),
      jour_naissance: this.jour_naissance,
      nombre_enfants: this.nombre_enfants,
      naissances_enfants: this.naissances_enfants,
      identifiant: this.identifiant,
      dates_entree: { ...this.dates_entree },
      chronologie: this.chronologie,
      personne: this.personne,
      lignes_apres_depart: this.lignes_apres_depart,
      au_deces: this.au_deces,
      dates_des_pensions: this._datesDesPensions,
      interruption: this._interruption,
      effet_de_la_duree: this._effetDeLaDuree,
    });
  }

  /**
   * La même carrière, arrêtée au premier jour de `date` — celui du trimestre
   * civil du décès —, pour la pension que la personne « eût obtenue » à son
   * décès (`au_deces`) : la vue que lit la réversion d'un assuré mort avant son
   * départ. Liquidée à une date plus tardive, `liquideeLe`, celle de la
   * réversion qui en prend les règles, elle perd ses lignes d'après `date`, et
   * celle de l'année de `date` ses mois d'après : la durée reste celle du décès.
   * Voir `carriere.py`.
   */
  arreteeAuDeces(date, liquideeLe = null) {
    let lignes = [...this.lignes];
    if (liquideeLe !== null) {
      const mois = date.mois - 1;
      lignes = lignes
        .filter((ligne) => ligne.annee < date.annee || (ligne.annee === date.annee && mois > 0
          && (ligne.mois_des_statuts.length === 0 || moisJusqua(ligne, mois) > 0)))
        .map((ligne) => {
          const avant = Math.round(ligne.fraction_annee * MOIS_PAR_AN);
          const gardes = ligne.mois_des_statuts.length > 0 ? moisJusqua(ligne, mois) : mois;
          if (ligne.annee < date.annee
              || (avant <= gardes && !valideAuRevenuDeLAnnee(ligne))) {
            return ligne;
          }
          return ligneReduite(ligne, gardes, moisDesStatutsJusqua(ligne, mois),
            trimestresCivils(valideAuRevenuDeLAnnee(ligne) ? mois : gardes));
        });
    }
    return new Carriere({
      annee_naissance: this.annee_naissance,
      sexe: this.sexe,
      lignes,
      mois_naissance: this.mois_naissance,
      age_liquidation: this.ageAu(liquideeLe ?? date),
      jour_naissance: this.jour_naissance,
      nombre_enfants: this.nombre_enfants,
      naissances_enfants: this.naissances_enfants,
      identifiant: this.identifiant,
      dates_entree: { ...this.dates_entree },
      chronologie: this.chronologie,
      personne: this.personne,
      lignes_apres_depart: [],
      au_deces: true,
      interruption: { entiere: this._interruption?.entiere ?? this, arret: date },
    });
  }

  /**
   * À qui est mort avant son départ, le mois de sa mort (`null` aux autres) : la pension qu'il
   * laisse est celle « qu'il aurait pu obtenir au jour de son décès » (L. 38 du code des pensions),
   * non au premier jour du trimestre civil, où `arreteeAuDeces` arrête sa carrière. `null` aussi
   * à celle que la réversion du régime général liquide plus tard, aux règles de ce jour-là.
   */
  get moisDuDeces() {
    const mois = this.au_deces && this.deces !== null ? chrono.moisDe(this.deces) : null;
    return mois !== null && this.dateLiquidation.rang <= mois.rang ? mois : null;
  }

  /**
   * De la carrière que lit la réversion, arrêtée au trimestre civil du décès, celle qui s'arrête
   * au bout de son mois : elle seule dit dans quel emploi la personne est morte. C'est la
   * carrière d'avant l'arrêt, sans ce que les règles ont pu changer depuis à ces lignes-ci
   * (`avecLignes`) : elle ne dit rien d'autre.
   */
  get auMoisDuDeces() {
    if (this.deces === null) {
      return this;
    }
    const entiere = this._interruption?.entiere ?? this;
    entiere._auMoisDuDeces ??= entiere.arreteeAuDeces(chrono.moisDe(this.deces).plusMois(1));
    return entiere._auMoisDuDeces;
  }

  /**
   * Les activités de cette année, celle du départ ou la précédente, qui courent encore à sa fin :
   * sans le métier qu'un autre y a remplacé, ni l'activité cumulée, déjà là l'année d'avant, qui
   * s'arrête avant la principale.
   */
  activitesEnFinDe(annee) {
    const finales = enFinDAnnee(this.lignesDe(annee));
    const veille = new Set(this.lignesDe(annee - 1).map((l) => l.affiliation));
    return finales.filter((ligne) => ligne === finales[0]
      || dernierMoisDe(ligne) >= dernierMoisDe(finales[0]) || !veille.has(ligne.affiliation));
  }

  prolongee(ageLiquidation, macro, attenteTravaillee = true) {
    if (this.age_liquidation === null
        || enMois(ageLiquidation) <= enMois(this.age_liquidation)) {
      return this;
    }
    if (!attenteTravaillee) {
      return new Carriere({
        annee_naissance: this.annee_naissance,
        sexe: this.sexe,
        lignes: [...this.lignes],
        mois_naissance: this.mois_naissance,
        age_liquidation: ageLiquidation,
        jour_naissance: this.jour_naissance,
        nombre_enfants: this.nombre_enfants,
        naissances_enfants: this.naissances_enfants,
        identifiant: this.identifiant,
        dates_entree: { ...this.dates_entree },
        chronologie: this.chronologie,
        personne: this.personne,
        lignes_apres_depart: this.lignes_apres_depart,
      });
    }
    const initiale = this.dateLiquidation;
    const fin = this.dateDeLAge(ageLiquidation);
    const derniereAnnee = this.lignes[this.lignes.length - 1].annee;
    const reference = salaireMoyenAnnuel(macro, derniereAnnee);

    // `source` poursuivie `mois` mois de `annee`.
    const ligne = (source, annee, mois) => {
      // Le revenu annualisé de la ligne : ce qui a été perçu pour une année
      // d'emploi, le salaire de référence pour une interruption.
      const percu = source.type_periode === "emploi"
        ? source.revenu : source.revenu_reference;
      const base = source.fraction_annee > 0 ? percu / source.fraction_annee : 0.0;
      const facteur = reference > 0
        ? salaireMoyenAnnuel(macro, annee) / reference : 1.0;
      // Les mois ajoutés à l'année du départ initial vont à son dernier métier.
      const ajoutes = mois - Math.round(source.fraction_annee * MOIS_PAR_AN);
      const moisDesStatuts = annee > source.annee ? [] : source.mois_des_statuts.map(
        ([statut, debut, siens], i, tous) => [statut, debut,
          siens + (i === tous.length - 1 ? ajoutes : 0)]);
      return ligneAnnuelle({
        annee,
        revenu: base * facteur * mois / MOIS_PAR_AN,
        affiliation: source.affiliation,
        type_periode: source.type_periode,
        macro,
        part: mois / MOIS_PAR_AN,
        part_primes: source.part_primes,
        trimestresMaximum: source.type_periode === "emploi"
          ? plafondDeLAnneeDEmploi(macro.paquet, source.affiliation, annee, mois, fin)
          : trimestresCivils(mois),
        micro: source.micro,
        lodeom: source.lodeom,
        outreMer: source.outre_mer,
        moisDesStatuts,
        sexe: this.sexe,
      });
    };
    // Le mois de liquidation n'est pas travaillé.
    const finTravaillee = (annee, depart) => {
      if (annee < depart.annee) return MOIS_PAR_AN;
      if (annee === depart.annee) return depart.mois - 1;
      return 0;
    };

    const contigue = derniereAnnee === initiale.annee
      || (derniereAnnee === initiale.annee - 1 && initiale.mois === 1);
    const lignes = [...this.lignes];
    if (contigue) {
      const sources = this.activitesEnFinDe(derniereAnnee);
      const ajoutes = finTravaillee(derniereAnnee, fin)
        - finTravaillee(derniereAnnee, initiale);
      if (ajoutes > 0) {
        for (const source of sources) {
          const mois = Math.round(source.fraction_annee * MOIS_PAR_AN) + ajoutes;
          lignes[lignes.indexOf(source)] = ligne(
            source, derniereAnnee, Math.min(mois, MOIS_PAR_AN));
        }
      }
      // L'activité principale en tête de chaque année, les cumulées ensuite.
      for (let annee = derniereAnnee + 1; annee <= fin.annee; annee += 1) {
        const mois = finTravaillee(annee, fin);
        if (mois > 0) {
          for (const source of sources) lignes.push(ligne(source, annee, mois));
        }
      }
    }
    return new Carriere({
      annee_naissance: this.annee_naissance,
      sexe: this.sexe,
      lignes,
      mois_naissance: this.mois_naissance,
      age_liquidation: ageLiquidation,
      jour_naissance: this.jour_naissance,
      nombre_enfants: this.nombre_enfants,
      naissances_enfants: this.naissances_enfants,
      identifiant: this.identifiant,
      dates_entree: { ...this.dates_entree },
      chronologie: this.chronologie,
      personne: this.personne,
      lignes_apres_depart: this.lignes_apres_depart,
    });
  }

  // -- agrégats --------------------------------------------------------------

  /** Année d'entrée dans ce statut, sa première année d'emploi
   * (`anneeDEntree`), ou null s'il ne figure pas dans la carrière.
   *
   * C'est elle qui décide de la CLAUSE DU GRAND-PÈRE : un régime fermé aux
   * nouveaux entrants reste celui de qui était déjà là.
   */
  entree(affiliation) {
    return anneeDEntree(this.lignes, affiliation);
  }

  /**
   * Mois d'entrée dans ce statut, ou null s'il n'y figure pas : celui que le
   * parcours a daté quand il en vient, ou que l'assuré a dit de son relevé ;
   * sinon janvier de la première année d'emploi.
   */
  dateEntree(affiliation) {
    if (Object.prototype.hasOwnProperty.call(this.dates_entree, affiliation)) {
      return this.dates_entree[affiliation];
    }
    const annee = this.entree(affiliation);
    return annee === null ? null : new DateMois(annee, 1);
  }

  /**
   * Les retours à ce statut, ou à ces statuts pris ensemble, dans l'ordre (`retoursAuStatut`), lus une
   * fois : la date d'entrée de chaque tranche de services les redemande.
   */
  retours(...affiliations) {
    const lus = RETOURS_PAR_CARRIERE.get(this) ?? new Map();
    RETOURS_PAR_CARRIERE.set(this, lus);
    const cle = affiliations.join();
    if (!lus.has(cle)) {
      lus.set(cle, retoursAuStatut(this.lignes, affiliations));
    }
    return lus.get(cle);
  }

  get anneesCotisees() {
    // Une année de deux activités reste UNE année cotisée.
    return [...new Set(
      this.lignes.filter((ligne) => ligne.cotise).map((ligne) => ligne.annee),
    )];
  }

  /**
   * Les années effectivement servies dans l'un de ces statuts.
   *
   * « Services effectifs » au sens du code des pensions : les années
   * travaillées, non les années validées. Une interruption ne sert pas, et
   * `cotise` la range déjà du bon côté.
   */
  _lignesDeService(affiliations, jusquA = null) {
    const codes = new Set(affiliations);
    // Une année ne sert qu'une fois, quand deux statuts de la liste s'y
    // cumulent : on garde celui qui en couvre le plus.
    const parAnnee = new Map();
    for (const ligne of this.lignes) {
      if (codes.has(ligne.affiliation) && ligne.cotise
          && (jusquA === null || ligne.annee <= jusquA)) {
        const retenue = parAnnee.get(ligne.annee);
        if (retenue === undefined || ligne.fraction_annee > retenue.fraction_annee) {
          parAnnee.set(ligne.annee, ligne);
        }
      }
    }
    return [...parAnnee.keys()].sort((a, b) => a - b).map((a) => parAnnee.get(a));
  }

  /**
   * Années de service accomplies dans ces statuts, bornes comprises.
   *
   * C'est la grandeur que le code des pensions oppose deux fois : dix-sept ans
   * de services ACTIFS pour ouvrir l'âge anticipé de la catégorie active
   * (L. 24, I, 1°), dix-sept ou vingt-sept ans de services EFFECTIFS pour
   * ouvrir la pension militaire (L. 24, II).
   *
   * `motif` ne garde que les périodes de ce motif parmi ces services : le
   * service national que le règlement y range.
   */
  dureeDeService(affiliations, jusquA = null, motif = null) {
    const tranches = this._tranchesDe(affiliations, jusquA);
    return dureeServie(motif === null ? tranches
      : tranches.filter((tranche) => tranche.motif === motif));
  }

  _tranchesDe(affiliations, jusquA = null) {
    const codes = new Set(affiliations);
    return this.tranchesDeService((statut) => codes.has(statut), jusquA);
  }

  /**
   * Les services dans les statuts que `sert(statut, annee)` accepte, tranche
   * par tranche, dans l'ordre : le `statut`, l'`annee`, le premier de ses mois,
   * `debut`, leur nombre, `mois`, et la `quotite` de travail. Une année ne sert
   * qu'une fois, quand deux activités s'y cumulent : on garde celle qui en
   * couvre le plus.
   */
  tranchesDeService(sert, jusquA = null) {
    const parAnnee = new Map();
    for (const tranches of this._tranchesServies()) {
      const siennes = tranches.filter(({ statut, annee }) => (jusquA === null || annee <= jusquA)
        && sert(statut, annee));
      if (siennes.length === 0) {
        continue;
      }
      const [{ annee }] = siennes;
      if (dureeServie(siennes) > dureeServie(parAnnee.get(annee) ?? [])) {
        parAnnee.set(annee, siennes);
      }
    }
    return [...parAnnee.keys()].sort((a, b) => a - b).flatMap((annee) => parAnnee.get(annee));
  }

  /**
   * Les tranches de chaque ligne qui sert (`tranchesDeLaLigne`), lues une fois :
   * une carrière ne change plus, et chaque règle de durée les redemande.
   */
  _tranchesServies() {
    let lues = TRANCHES_PAR_CARRIERE.get(this);
    if (lues === undefined) {
      lues = [];
      const successives = new Map();
      for (const ligne of this.lignes) {
        if (!ligne.cotise && !ligne.service_au_regime) {
          continue;
        }
        const tranches = this._avantLeDeces(this.tranchesDeLaLigne(ligne));
        if (ligne.mois_des_statuts.length === 0) {
          lues.push(tranches);
        } else if (successives.has(ligne.annee)) {
          // Des métiers qui se succèdent dans l'année ne font qu'une activité.
          successives.get(ligne.annee).push(...tranches);
          successives.get(ligne.annee).sort((a, b) => a.debut - b.debut);
        } else {
          successives.set(ligne.annee, tranches);
          lues.push(tranches);
        }
      }
      TRANCHES_PAR_CARRIERE.set(this, lues);
    }
    return lues;
  }

  /** Ces tranches, sans les mois d'après l'arrêt : `arreteeAuDeces` garde l'année entière. */
  _avantLeDeces(tranches) {
    if (!this.au_deces) {
      return tranches;
    }
    const { rang } = this._interruption?.arret ?? this.dateLiquidation;
    return tranches.map((tranche) => ({ ...tranche, mois: Math.min(tranche.mois,
      rang - new DateMois(tranche.annee, tranche.debut).rang) })).filter(({ mois }) => mois > 0);
  }

  /**
   * Les tranches d'une ligne : ses mois, quand un métier y succède à un autre
   * (`mois_des_statuts`) ; sinon une seule. CONVENTION DE PLACEMENT : elle part du mois
   * d'entrée dans le statut, l'année de cette entrée, et de janvier les autres
   * — l'année de liquidation étant tronquée par la fin.
   */
  tranchesDeLaLigne(ligne) {
    const { annee, affiliation, quotite } = ligne;
    if (ligne.service_au_regime) {
      const mois = Math.round(ligne.partDeServices * MOIS_PAR_AN);
      return mois > 0 ? [{
        statut: ligne.service_compte_sous || affiliation, annee, debut: 1, mois,
        motif: ligne.type_periode,
      }] : [];
    }
    if (ligne.mois_des_statuts.length > 0) {
      return ligne.mois_des_statuts.map(
        ([statut, debut, mois]) => ({ statut, annee, debut, mois, quotite }));
    }
    const entree = this.dateEntree(affiliation);
    const debut = entree !== null && entree.annee === annee ? entree.mois : 1;
    const mois = Math.min(Math.round(ligne.fraction_annee * MOIS_PAR_AN), MOIS_PAR_AN - debut + 1);
    return mois > 0 ? [{ statut: affiliation, annee, debut, mois, quotite }] : [];
  }

  /** Cette tranche d'emploi, réduite aux trimestres de son année quand un relevé les dit. */
  auxTrimestresDuReleve(tranche) {
    const dits = this.lignesDe(tranche.annee).filter((ligne) => ligne.cotise
      && ligne.affiliation === tranche.statut && ligne.jours_de_services !== null);
    return dits.length === 0 ? tranche : {
      ...tranche, mois: Math.min(tranche.mois, Math.round(
        dits.reduce((total, ligne) => total + ligne.partDeServices, 0) * MOIS_PAR_AN)),
    };
  }

  /**
   * Le mois où cessent les services dans les statuts que `sert(statut, annee)`
   * accepte, celui qui suit le dernier mois servi ; `null` sans aucun service.
   */
  finDeService(sert, jusquA = null) {
    const derniere = this.tranchesDeService(sert, jusquA).at(-1);
    return derniere === undefined ? null : finDeLaTranche(derniere);
  }

  /** Cette carrière est-elle lue d'un relevé, qui ne dit que des années ? */
  get auReleve() {
    return chrono.periodes(this.chronologie, this.personne)
      .some(({ attributs }) => "revenu" in attributs);
  }

  /**
   * Première et dernière années servies dans ces statuts, null sans aucune.
   *
   * Le recrutement et la radiation, à l'année près : ce sont eux que les règles
   * des enfants opposent — une majoration « aux femmes ayant accouché
   * postérieurement à leur recrutement », une bonification pour les enfants nés
   * avant la radiation.
   *
   * @returns {[number, number]|null}
   */
  bornesDeService(affiliations, jusquA = null) {
    const lignes = this._lignesDeService(affiliations, jusquA);
    if (lignes.length === 0) {
      return null;
    }
    return [lignes[0].annee, lignes[lignes.length - 1].annee];
  }

  /** Mois où la durée de service demandée est atteinte, null sinon. */
  dateDeService(affiliations, annees, jusquA = null) {
    return moisDeLaDuree(this._tranchesDe(affiliations, jusquA), annees);
  }

  /**
   * Années de service accomplies dans ces statuts avant ce mois, au mois près,
   * bornes comprises. Voir `duree_de_service_avant` du Python.
   */
  dureeDeServiceAvant(affiliations, date, jusquA = null) {
    return dureeServie(this._tranchesDe(affiliations, jusquA).map((tranche) => ({
      mois: Math.max(0, Math.min(tranche.mois,
        date.rang - new DateMois(tranche.annee, tranche.debut).rang)),
    })));
  }

  /**
   * Âge du premier départ qui a la durée de service demandée : celui du mois
   * qui suit le mois que `dateDeService` date, la pension étant due le premier
   * jour du mois suivant la cessation de l'activité (L. 90 du code des
   * pensions). Voir `age_de_service` (carriere.py).
   */
  ageDeService(affiliations, annees) {
    const date = this.dateDeService(affiliations, annees);
    return date === null
      ? null
      : this.ageAu(date.plusMois(1));
  }

  /**
   * Trimestres validés au sens du droit en vigueur, tous régimes.
   *
   * Bornés à l'année de liquidation : une ligne postérieure décrit une activité
   * exercée APRÈS le départ, et le droit ne la fait pas entrer dans la durée
   * d'assurance qui commande la décote.
   */
  get trimestresActuels() {
    return this.trimestresCumules(this.lignes);
  }

  /**
   * Ceux de {@link trimestresActuels} que le régime des débits de tabac ajoute, chaque
   * année, dans la place que les autres laissent (`trimestres_du_tabac`).
   */
  get trimestresDuTabac() {
    let total = 0;
    for (const [annee, trimestres] of this.trimestresParAnnee(this.lignes)) {
      total += Math.max(0, trimestres - this.lignesDe(annee).reduce(
        (somme, ligne) => somme + this.trimestresRetenus(ligne), 0));
    }
    return total;
  }

  /**
   * Trimestres que ces lignes font entrer dans une durée, année par année :
   * quatre au plus par année civile, quel que soit le nombre d'activités
   * (R. 351-5, et le 2° de R. 173-4-4-1 pour les régimes alignés). Une année
   * d'une seule ligne n'est pas touchée. Ceux du régime des débits de tabac y
   * sont (`trimestres_du_tabac`). Deux métiers qui s'y succèdent et valident au mois y font
   * ensemble leurs trimestres civils : quatre mois et huit, quatre trimestres.
   */
  trimestresParAnnee(lignes, ecoules = false) {
    const sommes = new Map();
    const auMois = new Map();
    for (const ligne of lignes) {
      if (ligne.trimestres_au_mois) {
        auMois.set(ligne.annee, [...(auMois.get(ligne.annee) ?? []), this.moisRetenus(ligne)]);
      }
      const retenus = ligne.trimestres_du_tabac
        + (ecoules ? this.trimestresEcoules(ligne) : this.trimestresRetenus(ligne));
      if (retenus > 0) {
        sommes.set(ligne.annee, (sommes.get(ligne.annee) ?? 0) + retenus);
      }
    }
    for (const [annee, mois] of auMois) {
      const acheves = trimestresAcheves(mois);
      if (acheves > 0) {
        sommes.set(annee, (sommes.get(annee) ?? 0) + acheves);
      }
    }
    const resultat = new Map();
    for (const [annee, trimestres] of sommes) {
      resultat.set(annee, Math.min(trimestres, this.plafondTrimestres(annee)));
    }
    return resultat;
  }

  /** Somme de {@link trimestresParAnnee} : une durée, tous régimes. */
  trimestresCumules(lignes, ecoules = false) {
    let total = 0;
    for (const trimestres of this.trimestresParAnnee(lignes, ecoules).values()) {
      total += trimestres;
    }
    return total;
  }

  /**
   * Trimestres que cette année peut valider, toutes activités confondues :
   * quatre avant l'année du départ, chaque ligne portant déjà sa borne
   * (`plafondDeLAnneeDEmploi`) ; l'année du départ, les trimestres civils de
   * l'activité qui en couvre le plus.
   */
  plafondTrimestres(annee) {
    if (this._plafonds === null) {
      this._plafonds = new Map();
      for (const ligne of this.lignes) {
        const part = this.partRetenueLigne(ligne);
        this._plafonds.set(ligne.annee, Math.max(
          this._plafonds.get(ligne.annee) ?? 0,
          this.anneeEntiereAgricole(ligne) || (part > 0 && this.avantLeDepart(ligne)) ? 4
            : trimestresCivils(this.moisCouverts(ligne.annee)),
        ));
      }
    }
    return this._plafonds.get(annee) ?? 4;
  }

  /**
   * Les années du non-salarié agricole que fixe sa situation au 1er janvier,
   * et les statuts agricoles qui les cotisent tout entières ; une année absente
   * garde les mois de ses lignes. L'année où il cesse, dans le statut du
   * 1er janvier, sauf à prendre un autre métier (R. 731-83) ; rien pour le
   * statut pris en cours d'année ; un ensemble vide l'année où il s'installe ;
   * les statuts de l'année, à se partager, avant 1985 ou quand celui du
   * 1er janvier ne se lit pas (L. 731-10-1 du code rural, R. 731-57). Les
   * métiers qui s'y succèdent disent le leur par leurs mois (`mois_des_statuts`) ;
   * à une année d'un seul statut, il se lit aux années voisines. Sauf
   * l'année du décès du chef d'exploitation, dans la carrière arrêtée au
   * décès (`au_deces`), cotisée au prorata depuis 2009 (L. 731-10-1), qui
   * garde ses mois. Voir le Python.
   */
  get statutsAu1erJanvier() {
    if (this._statutsAu1erJanvier === undefined) {
      const agricoles = new Map();
      const autres = new Set();
      const places = new Map();
      for (const ligne of this.lignes) {
        if (!ligne.cotise || this.partRetenueLigne(ligne) <= 0) {
          continue;
        }
        if (ligne.mois_des_statuts.length > 0) {
          places.set(ligne.annee, [...(places.get(ligne.annee) ?? []), ligne]);
        }
        if (Object.hasOwn(AFFILIATIONS_AGRICOLES, ligne.affiliation)) {
          agricoles.set(ligne.annee, [...(agricoles.get(ligne.annee) ?? []), ligne]);
        } else {
          autres.add(ligne.annee);
        }
      }
      const statuts = new Map();
      for (const annee of [...agricoles.keys()].sort((a, b) => a - b)) {
        const lignes = agricoles.get(annee);
        const deLAnnee = new Set(lignes.map((ligne) => ligne.affiliation));
        const couverture = lignes.reduce(
          (somme, ligne) => somme + this.partRetenueLigne(ligne), 0.0);
        const incomplete = couverture < 1.0 - 1e-9;
        if (annee >= COTISATIONS_AU_1ER_JANVIER_DEPUIS
            && lignes.some((ligne) => ligne.mois_des_statuts.length > 0)) {
          const successives = places.get(annee);
          const au1er = successives.find((ligne) => ligne.mois_des_statuts[0][1] === 1);
          if (!lignes.includes(au1er)) {
            statuts.set(annee, new Set());
          } else if (successives.every((ligne) => lignes.includes(ligne))) {
            statuts.set(annee, new Set([au1er.affiliation]));
          }
          continue;
        }
        if (!agricoles.has(annee - 1)) {
          if (annee >= COTISATIONS_AU_1ER_JANVIER_DEPUIS && incomplete
              && agricoles.has(annee + 1)) {
            statuts.set(annee, new Set());
          }
          continue;
        }
        if (autres.has(annee) || couverture > 1.0 + 1e-9) {
          continue;
        }
        if (deLAnnee.size === 1) {
          if (incomplete) {
            statuts.set(annee, deLAnnee);
          }
          continue;
        }
        // Deux statuts : celui que l'année d'avant a fini, le sien ou celui
        // qu'il y a pris.
        const avant = new Set(agricoles.get(annee - 1).map((ligne) => ligne.affiliation));
        const pris = statuts.get(annee - 1) ?? avant;
        const fin = avant.size === 1 ? avant
          : new Set([...avant].filter((statut) => !pris.has(statut)));
        if (annee >= COTISATIONS_AU_1ER_JANVIER_DEPUIS && fin.size === 1
            && [...fin].every((statut) => deLAnnee.has(statut))) {
          statuts.set(annee, fin);
        } else if (incomplete) {
          statuts.set(annee, deLAnnee);
        }
      }
      if (this.au_deces && this.age_liquidation !== null
          && this.age_liquidation !== undefined) {
        const annee = this.anneeLiquidation;
        const statut = statuts.get(annee);
        if (annee >= COTISATIONS_AU_PRORATA_DU_DECES_DEPUIS && statut?.size === 1
            && statut.has("exploitant_agricole")) {
          statuts.delete(annee);
        }
      }
      this._statutsAu1erJanvier = statuts;
    }
    return this._statutsAu1erJanvier;
  }

  /**
   * L'année de la date d'effet quand le non-salarié agricole y cesse son
   * activité, null sinon : ses cotisations y sont dues « au titre de l'année
   * civile entière » (L. 731-10-1 du code rural), et ses quatre trimestres
   * comptent « même s'il s'agit de l'année d'arrêt du compte » (circulaire
   * Cnav n° 2004/8, point 3232). Une année de cessation parmi d'autres
   * ({@link statutsAu1erJanvier}). Voir le Python.
   */
  get anneeDeCessationAgricole() {
    if (this.age_liquidation === null || this.age_liquidation === undefined) {
      return null;
    }
    const annee = this.anneeLiquidation;
    return (this.statutsAu1erJanvier.get(annee)?.size ?? 0) > 0 ? annee : null;
  }

  /**
   * La ligne agricole d'une année où l'exploitant cesse, dans le statut du
   * 1er janvier, qui compte pour l'année civile entière : ses quatre
   * trimestres, ses cotisations, et les points ou le revenu qu'elles portent
   * au compte. Voir le Python.
   */
  anneeEntiereAgricole(ligne) {
    return ligne.cotise
      && (this.statutsAu1erJanvier.get(ligne.annee)?.has(ligne.affiliation) ?? false);
  }

  /**
   * La ligne agricole d'un statut pris après le 1er janvier — l'année où
   * l'assuré s'installe, ou celle où il passe d'un statut agricole à l'autre —,
   * qui ne doit rien pour l'année (L. 731-10-1 du code rural, R. 731-57) : ni
   * points, ni revenu, ni trimestres. Voir le Python.
   */
  statutPrisApresLe1erJanvier(ligne) {
    if (!ligne.cotise || !Object.hasOwn(AFFILIATIONS_AGRICOLES, ligne.affiliation)) {
      return false;
    }
    const statuts = this.statutsAu1erJanvier.get(ligne.annee);
    return statuts !== undefined ? !statuts.has(ligne.affiliation)
      : ligne.annee >= COTISATIONS_AU_1ER_JANVIER_DEPUIS && ligne.mois_des_statuts.length > 0
        && ligne.mois_des_statuts[0][1] > 1;
  }

  /**
   * Les mois que l'exploitant qui prend un autre métier dans l'année cotise dans son statut du
   * 1er janvier : ceux d'avant « la date de cessation de l'activité agricole non salariée »
   * (R. 731-83 du code rural). Le statut agricole qu'il prend entre-temps n'y met pas fin, un
   * retour à la terre n'y ajoute rien. `null` à toute ligne qui cotise ses propres mois.
   */
  moisAvantLaCessationAgricole(ligne) {
    const siens = Math.round(this.partRetenueLigne(ligne) * MOIS_PAR_AN);
    if (siens <= 0 || !ligne.cotise || ligne.annee < COTISATIONS_AU_1ER_JANVIER_DEPUIS
        || !Object.hasOwn(AFFILIATIONS_AGRICOLES, ligne.affiliation)
        || ligne.mois_des_statuts[0]?.[1] !== 1 || this.statutsAu1erJanvier.has(ligne.annee)) {
      return null;
    }
    const tenus = new Set(this.lignesDe(ligne.annee)
      .filter(({ cotise, affiliation }) => cotise
        && Object.hasOwn(AFFILIATIONS_AGRICOLES, affiliation))
      .flatMap((autre) => moisDesStatutsJusqua(autre, this.dernierMoisRetenu(ligne.annee)))
      .flatMap(([, debut, mois]) => moisDeSuite(debut, mois)));
    let cotises = 0;
    while (tenus.has(cotises + 1)) {
      cotises += 1;
    }
    return cotises === siens ? null : cotises;
  }

  /**
   * La part de l'année que cotise une ligne : `partRetenueLigne`, sauf l'année
   * où l'exploitant agricole cesse, cotisée entière dans le statut du
   * 1er janvier — ses statuts s'en partagent les douze mois au prorata des
   * leurs quand celui-ci ne se lit pas —, ou jusqu'à ce qu'il prenne un autre
   * métier (`moisAvantLaCessationAgricole`), et sauf le statut pris après le
   * 1er janvier, qui ne cotise rien. Voir le Python.
   */
  partCotiseeLigne(ligne) {
    if (this.statutPrisApresLe1erJanvier(ligne)) {
      return 0.0;
    }
    const avantLaCessation = this.moisAvantLaCessationAgricole(ligne);
    if (avantLaCessation !== null) {
      return avantLaCessation / MOIS_PAR_AN;
    }
    const part = this.partRetenueLigne(ligne);
    if (!this.anneeEntiereAgricole(ligne)) {
      return part;
    }
    const total = this.lignesDe(ligne.annee)
      .filter((autre) => this.anneeEntiereAgricole(autre))
      .reduce((somme, autre) => somme + this.partRetenueLigne(autre), 0.0);
    return total > 0.0 && total <= 1.0 ? part / total : part;
  }

  /** Toutes les lignes d'une année, l'activité principale en tête. */
  lignesDe(annee) {
    return this._parAnnee.get(annee) ?? [];
  }

  /**
   * Le département d'outre-mer où l'assuré a travaillé dans l'année, s'il y a
   * travaillé : une seule de ses activités suffit (R. 351-9). Voir carriere.py.
   */
  outreMer(annee) {
    return this.lignesDe(annee).find((ligne) => ligne.outre_mer)?.outre_mer ?? "";
  }

  /**
   * La qualité de non-salarié agricole de l'année : "chef" quand la ligne du
   * chef d'exploitation est l'activité principale, "chef_secondaire" quand
   * une autre activité la précède, "collaborateur" pour le conjoint
   * collaborateur ou l'aide familial, null hors du régime (D. 732-110,
   * D. 732-154, D. 732-166-1). L'année que cotise tout entière le statut du
   * 1er janvier est la sienne, quelle que soit sa ligne en tête ; le statut
   * pris après n'en fait aucune (`statutPrisApresLe1erJanvier`).
   */
  qualiteAgricole(annee) {
    const statuts = this.statutsAu1erJanvier.get(annee);
    if (statuts !== undefined && statuts.size === 1) {
      return AFFILIATIONS_AGRICOLES[[...statuts][0]];
    }
    const lignes = this.lignesDe(annee)
      .filter((ligne) => !this.statutPrisApresLe1erJanvier(ligne));
    // Un métier qui succède à un autre ne se mène pas avec lui (L. 732-28).
    const exclusive = lignes.find((ligne, rang) => (rang === 0 || ligne.mois_des_statuts.length > 0)
      && Object.hasOwn(AFFILIATIONS_AGRICOLES, ligne.affiliation));
    if (exclusive !== undefined) {
      return AFFILIATIONS_AGRICOLES[exclusive.affiliation];
    }
    if (lignes.slice(1).some((ligne) => ligne.affiliation === "exploitant_agricole")) {
      return "chef_secondaire";
    }
    return null;
  }

  /**
   * Part de l'année civile qui compte, une fois le départ pris en compte.
   *
   * Une ligne de carrière dit ce qui a été perçu dans l'année ; la date de
   * liquidation dit jusqu'où l'année compte. Les deux se rencontrent l'année
   * du départ, et c'est la plus courte qui l'emporte.
   */
  partRetenue(annee) {
    const ligne = this.ligne(annee);
    if (ligne === null) {
      return 0.0;
    }
    return this.partRetenueLigne(ligne);
  }

  /**
   * {@link partRetenue} d'une ligne précise : deux activités de la même année
   * n'en couvrent pas forcément les mêmes mois.
   */
  partRetenueLigne(ligne) {
    const annee = ligne.annee;
    if (this.age_liquidation === null || this.age_liquidation === undefined) {
      return ligne.fraction_annee;
    }
    const liquidation = this.anneeLiquidation;
    if (annee > liquidation) {
      return 0.0;
    }
    if (annee < liquidation) {
      return ligne.fraction_annee;
    }
    return Math.min(ligne.fraction_annee, ligne.mois_des_statuts.length > 0
      ? moisJusqua(ligne, this.dernierMoisRetenu(annee)) / MOIS_PAR_AN
      : this.fractionAnneeLiquidation);
  }

  /** Le dernier mois de l'année que la carrière retient : celui d'avant le départ, ou décembre. */
  dernierMoisRetenu(annee) {
    return this.age_liquidation !== null && this.age_liquidation !== undefined
      && annee === this.anneeLiquidation ? this.dateLiquidation.mois - 1 : MOIS_PAR_AN;
  }

  /**
   * Les mois de l'année que la ligne couvre avant le départ ; aucun du statut agricole pris
   * après le 1er janvier, qui n'en valide pas ; à celui du 1er janvier, ceux qu'il cotise
   * (`moisAvantLaCessationAgricole`).
   */
  moisRetenus(ligne) {
    return this.statutPrisApresLe1erJanvier(ligne) ? 0 : this.moisAvantLaCessationAgricole(ligne)
      ?? Math.round(this.partRetenueLigne(ligne) * MOIS_PAR_AN);
  }

  /** Les mois de l'année que ses activités couvrent avant le départ (`partCouverte`). */
  moisCouverts(annee) {
    return Math.round(MOIS_PAR_AN
      * partCouverte(this.lignesDe(annee), (ligne) => this.partRetenueLigne(ligne)));
  }

  /**
   * Trimestres qu'une ligne fait entrer dans la durée d'assurance, plafonnés
   * par les trimestres CIVILS écoulés avant le point de départ, sauf
   * l'exploitant agricole, qui compte les quatre de l'année où il cesse
   * ({@link anneeEntiereAgricole}).
   */
  trimestresRetenus(ligne) {
    if (this.anneeEntiereAgricole(ligne)) {
      return 4;
    }
    return this.trimestresEcoules(ligne);
  }

  /**
   * {@link trimestresRetenus} sans l'année de cessation de l'exploitant : ceux
   * des mois couverts avant le point de départ, que lit ce qui se compte
   * entre deux dates, la surcote d'abord (circulaire Cnav n° 2004/37,
   * point 131). Aucun pour le statut agricole pris après le 1er janvier.
   */
  trimestresEcoules(ligne) {
    const part = this.partRetenueLigne(ligne);
    if (part <= 0 || this.statutPrisApresLe1erJanvier(ligne)) {
      return 0;
    }
    const avantLaCessation = this.moisAvantLaCessationAgricole(ligne);
    if (avantLaCessation !== null) {
      return trimestresCivils(avantLaCessation);
    }
    // Avant l'année du départ, la ligne porte déjà sa borne : quatre au
    // régime général, que son revenu remplit (R. 351-9), les trimestres
    // civils de ses mois ailleurs (`plafondDeLAnneeDEmploi`).
    if (this.avantLeDepart(ligne)) {
      return ligne.trimestres_valides;
    }
    return Math.min(ligne.trimestres_valides, trimestresCivils(
      valideAuRevenuDeLAnnee(ligne) ? this.dateLiquidation.mois - 1 : this.moisRetenus(ligne)));
  }

  /** La ligne est-elle d'une année antérieure à celle du départ ? */
  avantLeDepart(ligne) {
    return this.age_liquidation !== null && this.age_liquidation !== undefined
      && ligne.annee < this.anneeLiquidation;
  }

  /**
   * La ligne de l'activité PRINCIPALE de l'année, null s'il n'y en a pas. Les
   * activités cumulées se lisent par {@link lignesDe}.
   */
  ligne(annee) {
    const lignes = this._parAnnee.get(annee);
    return lignes ? lignes[0] : null;
  }

  affiliationsUtilisees() {
    return [...new Set(this.lignes.map((ligne) => ligne.affiliation))];
  }

  // -- constructeurs ---------------------------------------------------------

  /**
   * Construit une carrière à partir d'un relevé, ligne par ligne.
   *
   * C'est le chemin le plus exact, et le seul qui ne suppose rien : les deux
   * autres reconstituent un revenu à partir d'un niveau relatif et d'un profil
   * de progression, celui-ci le lit. Une ligne — `{ annee, affiliation,
   * revenu, trimestres, type_periode }` — par année civile, l'unité à laquelle
   * les régimes liquident.
   *
   * **Ce qui est lu, et ce qui ne l'est pas.** Le relevé donne l'année ; il ne
   * donne pas le mois, que `entrees` dit au besoin pour l'entrée dans un statut
   * (« AAAA-MM », par affiliation). Chaque ligne vaut donc une année civile PLEINE, sauf
   * celle de la liquidation, dont la pension coupe le millésime à une date que
   * le modèle, lui, connaît. L'année d'entrée dans la vie active reste comptée
   * pour une année entière alors qu'elle est presque toujours tronquée : le
   * relevé n'en porte que ce qui a été gagné, et le modèle ne peut pas
   * l'annualiser sans savoir en quel mois elle a commencé.
   *
   * **Les années non cotisées** se déclarent par `type_periode`, ligne par
   * ligne, et non par les plages d'une carrière paramétrique : le relevé porte
   * des années, pas des intervalles. Le revenu d'une telle ligne n'est plus un
   * revenu perçu mais le salaire de référence d'avant l'interruption, celui sur
   * lequel les régimes complémentaires continuent d'acquérir des points.
   */
  static depuisReleve({
    annee_naissance,
    sexe,
    releve,
    age_liquidation,
    macro,
    mois_naissance = 1,
    nombre_enfants = 0,
    part_primes = 0.0,
    identifiant = "assuré",
    naissances_enfants = [],
    jour_naissance = null,
    conjoint = null,
    deces = null,
    retraite_progressive = null,
    emploi_retraite = null,
    demandes_de_pension = null,
    invalidite = null,
    etranger = null,
    periodes_assimilees = [],
    reversion_agricole = null,
    prolongations_de_la_charge = [],
    enfants_invalides = [],
    entrees = null,
  }) {
    const chronologie = preparer(chrono.avecEnfantsInvalides(chrono.avecProlongationsDeLaCharge(
      chrono.avecPeriodesAssimilees(chrono.avecMoisDEntree(chrono.duReleve({
        annee_naissance, sexe, releve, age_liquidation, mois_naissance,
        nombre_enfants, part_primes, naissances_enfants, jour_naissance,
        presomptions: macro.paquet.presomptions, conjoint, deces, retraite_progressive,
        emploi_retraite, demandes_de_pension, invalidite, etranger, reversion_agricole,
      }), entrees ?? {}), periodes_assimilees), prolongations_de_la_charge), enfants_invalides),
    macro.paquet.presomptions);
    return Carriere.depuisChronologie(chronologie, macro, chrono.ASSURE, identifiant);
  }

  /**
   * Carrière d'un seul métier, exercé du premier au dernier jour. C'est le cas
   * particulier de {@link depuisParcours} à un métier, et il se construit par
   * elle : les deux chemins ne peuvent donc pas diverger.
   */
  static depuisProfil({
    affiliation,
    age_debut,
    niveau_salaire = 1.0,
    ...reste
  }) {
    return Carriere.depuisParcours({
      ...reste,
      metiers: [{ affiliation, age_debut, niveau_salaire }],
    });
  }

  /**
   * Construit une carrière à partir de la suite des métiers exercés.
   *
   * Chaque métier — `{ affiliation, age_debut, niveau_salaire }` — court
   * jusqu'au début du suivant ; le dernier jusqu'à la liquidation. On faisait
   * autrefois le même métier toute sa vie, c'est devenu l'exception.
   *
   * ``niveau_salaire`` s'exprime en multiples du salaire moyen par tête de
   * l'année considérée : 1,0 = salaire moyen, 0,6 ≈ niveau du SMIC. Ce choix
   * d'unité évite d'avoir à convertir des francs de 1975 en euros.
   *
   * ``profilCarriere`` décrit la déformation du salaire relatif au cours de la
   * vie active, et il vaut pour la carrière ENTIÈRE, changements de métier
   * compris : le niveau propre à chaque métier s'y superpose, il ne remet pas
   * la progression à zéro. ``interruptions`` associe une année à une période
   * non cotisée ; ``temps_partiel`` (une `Map`), à la quotité de l'activité
   * principale, qui réduit son revenu et les services de la fonction publique ;
   * ``dispenses`` (une `Map`), au motif qui dispense l'indépendant de
   * l'assiette minimale, que portent toutes ses activités de l'année ;
   * ``outre_mer`` (une `Map`), au département d'outre-mer où l'assuré a
   * travaillé, que portent de même toutes ses activités de l'année ;
   * ``prolongations_de_la_charge``, les études, l'apprentissage et l'infirmité
   * des enfants, que `avecProlongationsDeLaCharge` reçoit ;
   * ``enfants_invalides``, l'invalidité à 80 % des enfants, que
   * `avecEnfantsInvalides` reçoit.
   *
   * **Une activité CUMULÉE ne remplace pas, elle s'ajoute** : un métier qui
   * porte `cumul: true` court de `age_debut` à `age_fin` (ou jusqu'à la
   * liquidation) à côté de l'activité principale, sous son propre statut. Rien
   * n'est supposé : un métier qui ne le déclare pas succède au précédent.
   */
  static depuisParcours({
    annee_naissance,
    sexe,
    metiers,
    age_liquidation,
    macro,
    mois_naissance = 1,
    profil_carriere = PROFIL_AUTOMATIQUE,
    interruptions = null,
    temps_partiel = null,
    nombre_enfants = 0,
    part_primes = 0.0,
    identifiant = "assuré",
    naissances_enfants = [],
    jour_naissance = null,
    conjoint = null,
    deces = null,
    retraite_progressive = null,
    emploi_retraite = null,
    demandes_de_pension = null,
    invalidite = null,
    etranger = null,
    periodes_assimilees = [],
    dispenses = null,
    reversion_agricole = null,
    prolongations_de_la_charge = [],
    outre_mer = null,
    assurance_volontaire = [],
    enfants_invalides = [],
  }) {
    const chronologie = preparer(chrono.avecEnfantsInvalides(chrono.avecProlongationsDeLaCharge(
      chrono.avecPeriodesAssimilees(chrono.avecAssuranceVolontaire(chrono.duParcours({
        annee_naissance, sexe, metiers, age_liquidation, mois_naissance,
        profil_carriere, interruptions, temps_partiel, nombre_enfants, part_primes,
        naissances_enfants,
        jour_naissance, presomptions: macro.paquet.presomptions, conjoint, deces,
        retraite_progressive, emploi_retraite, demandes_de_pension, invalidite, etranger,
        dispenses, reversion_agricole, outre_mer,
      }), assurance_volontaire.map((periode) => ({
        ...periode, affiliation: ASSURANCE_VOLONTAIRE }))), periodes_assimilees),
      prolongations_de_la_charge), enfants_invalides), macro.paquet.presomptions);
    return Carriere.depuisChronologie(chronologie, macro, chrono.ASSURE, identifiant);
  }

  /**
   * La carrière qu'une chronologie complétée décrit : ses années, telles que
   * le moteur d'aujourd'hui les liquide. La naissance donne l'année, le mois, le
   * jour s'il est déclaré et le sexe ; le départ, l'âge déclaré ; les filiations, le nombre des enfants ;
   * les périodes, les années — d'un relevé ligne à ligne, d'un parcours métier
   * par métier, l'emploi que son régime n'affilie qu'à un âge coupé à cet âge
   * (`affilierALAge`). Voir `carriere.py`.
   */
  static depuisChronologie(declaree, macro, personne = chrono.ASSURE,
    identifiant = "assuré") {
    const naissance = chrono.naissance(declaree, personne);
    if (naissance === null) {
      throw new Error(`${identifiant} : la chronologie ne date pas la naissance `
        + `de ${personne}`);
    }
    const chronologie = affilierALAge(declaree, personne, macro.paquet,
      fichesDuPaquet(macro.paquet));
    const dateNaissance = chrono.moisDe(naissance.debut);
    const acte = chrono.depart(chronologie, personne);
    const ageLiquidation = acte === null ? null : acte.attributs.age;
    const demande = chrono.retraiteProgressive(chronologie, personne);
    const progressive = demande === null ? null
      : [chrono.moisDe(demande.debut), demande.attributs.quotite];
    const periodes = chrono.periodes(chronologie, personne);
    const apres = chrono.emploiRetraite(chronologie, personne);
    const lignesApres = apres === null ? [] : lignesApresDepart(dateNaissance, apres, macro);
    const relevees = periodes.filter((p) => "revenu" in p.attributs);
    let datesEntree = {};
    let lignes = [];
    if (periodes.length > 0 && acte === null) {
      throw new Error(`${identifiant} : des périodes sans départ — la carrière `
        + "s'arrête au départ, qui la date");
    }
    if (relevees.length > 0 && relevees.length !== periodes.length) {
      throw new Error(`${identifiant} : la chronologie mêle un relevé et un `
        + "parcours, que rien ne sait joindre");
    }
    if (relevees.length > 0) {
      lignes = lignesDuReleve(dateNaissance, relevees, chrono.moisDe(acte.debut),
        macro, identifiant, progressive, naissance.attributs.sexe);
      for (const { debut, attributs } of relevees) {
        if (attributs.mois_entree !== undefined) {
          datesEntree[attributs.affiliation] = new DateMois(chrono.moisDe(debut).annee,
            attributs.mois_entree);
        }
      }
    } else if (periodes.length > 0) {
      [lignes, datesEntree] = lignesDuParcours(dateNaissance, periodes,
        chrono.moisDe(acte.debut), macro, progressive, naissance.attributs.sexe);
    }
    return new Carriere({
      annee_naissance: dateNaissance.annee,
      sexe: naissance.attributs.sexe,
      lignes,
      mois_naissance: dateNaissance.mois,
      age_liquidation: ageLiquidation,
      jour_naissance: naissance.origine === "declare"
        && naissance.attributs.precision === "jour" ? chrono.jourDe(naissance.debut) : null,
      nombre_enfants: chrono.enfants(chronologie, personne).length,
      naissances_enfants: naissancesDeclarees(chronologie, personne),
      identifiant,
      dates_entree: datesEntree,
      chronologie,
      personne,
      lignes_apres_depart: lignesApres,
    });
  }
}

/**
 * Les années de l'activité exercée après le départ, chacune sur ses mois,
 * comme une activité cumulée : le niveau déclaré au salaire moyen de chaque
 * année, sans profil, les trimestres que ses mois valident au plus. Voir
 * `_lignes_apres_depart` du Python.
 */
/**
 * R. 351-9 : depuis 1972, l'assuré qui a exercé son activité dans un
 * département d'outre-mer « au cours de tout ou partie d'une année » y prend
 * le SMIC de ce département.
 */
export const ANNEE_DU_SMIC_DU_DEPARTEMENT = 1972;

/**
 * Le département d'outre-mer de l'année d'un parcours : celui du métier qui en
 * occupe le plus de mois, comme son statut ; depuis 1972, celui de tout métier
 * de l'année. Voir `_departement_de_l_annee` du Python.
 */
function departementDeLAnnee(annee, dominant, metiers) {
  if (dominant.outre_mer || annee < ANNEE_DU_SMIC_DU_DEPARTEMENT) {
    return dominant.outre_mer ?? "";
  }
  return metiers.find((metier) => metier.outre_mer)?.outre_mer ?? "";
}

/**
 * Ce qu'une année ENTIÈRE de ce métier rapporte, en euros de l'année : son
 * niveau fois le SMIC annuel sous `PROFIL_SMIC`, fois le salaire moyen déformé
 * par le profil sinon. Voir `revenu_annuel` du Python.
 */
export function revenuAnnuel(macro, metier, age, annee, salaireMoyen) {
  if (metier.profil === PROFIL_SMIC) {
    return metier.niveau_salaire * macro.smicAnnuel(annee);
  }
  return metier.niveau_salaire
    * profilSalaire(macro.paquet, metier.profil, age, annee,
      metier.statut_de_l_emploi ?? metier.affiliation)
    * salaireMoyen.get(annee);
}

function lignesApresDepart(dateNaissance, periode, macro) {
  const attributs = periode.attributs;
  const ouverture = chrono.moisDe(periode.debut);
  const cloture = chrono.moisDe(periode.fin);
  const salaireMoyen = indiceSalaireMoyen(macro, ouverture.annee, cloture.annee);
  const lignes = [];
  for (let annee = ouverture.annee; annee <= cloture.annee; annee += 1) {
    const mois = moisTravailles(annee, ouverture, cloture);
    if (mois <= 0) {
      continue;
    }
    const revenu = revenuAnnuel(macro, attributs, annee - dateNaissance.annee, annee,
      salaireMoyen)
      * (mois / MOIS_PAR_AN);
    lignes.push(ligneAnnuelle({
      annee,
      revenu,
      affiliation: attributs.affiliation,
      type_periode: "emploi",
      macro,
      part: fractionAnnee(annee, ouverture, cloture),
      part_primes: attributs.part_primes ?? 0.0,
      trimestresMaximum: trimestresCivils(mois),
      micro: attributs.micro ?? "",
    }));
  }
  return lignes;
}

/**
 * Les naissances déclarées des premiers enfants d'une personne, dans l'ordre de
 * leurs filiations : la chronologie présume les suivantes.
 */
function naissancesDeclarees(chronologie, personne) {
  const declarees = [];
  for (const enfant of chrono.enfants(chronologie, personne)) {
    const naissance = chrono.naissance(chronologie, enfant);
    if (naissance === null || naissance.origine !== "declare") {
      break;
    }
    declarees.push(naissance.debut);
  }
  return declarees;
}

/**
 * Les années d'un relevé, une par ligne : le revenu et les trimestres qu'il
 * porte, sous le statut qu'il dit. Chaque ligne vaut une année civile PLEINE,
 * sauf celle de la liquidation, que le mois du départ (`fin`, qui n'est plus
 * travaillé) coupe. Voir `carriere.py`.
 */
function lignesDuReleve(dateNaissance, periodes, fin, macro, identifiant,
  progressive = null, sexe = "") {
  const lues = periodes.map((periode) => {
    const { attributs } = periode;
    const annee = chrono.anneeDe(periode.debut);
    const mois = annee < fin.annee ? MOIS_PAR_AN : fin.mois - 1;
    if (annee > fin.annee || mois <= 0) {
      throw new Error(
        `${identifiant} : l'année ${annee} du relevé est postérieure `
        + `au départ à la retraite (${fin})`,
      );
    }
    return ligneAnnuelle({
      annee,
      revenu: attributs.revenu,
      affiliation: attributs.affiliation,
      type_periode: periode.sorte === chrono.EMPLOI ? "emploi" : attributs.motif,
      macro,
      part: mois / MOIS_PAR_AN,
      part_primes: attributs.part_primes,
      trimestresMaximum: trimestresCivils(mois),
      trimestresDeclares: attributs.trimestres,
      quotite: periode.sorte === chrono.EMPLOI
        ? quotiteDeLAnnee(annee, new DateMois(annee, 1), fin, progressive,
          attributs.quotite ?? 1.0)
        : 1.0,
      dispense: attributs.dispense_assiette_minimale ?? "",
      lodeom: attributs.lodeom ?? "",
      outreMer: attributs.outre_mer ?? "",
      sexe,
    });
  });
  return limiterChomageNonIndemnise(lues, dateNaissance.annee, {
    declarees: new Set(periodes.filter((p) => p.attributs.trimestres !== null)
      .map((p) => chrono.anneeDe(p.debut))),
    ageDuTauxPlein: () => moisDuTauxPlein(dateNaissance, macro),
  });
}

/** Le mois où cette personne atteint l'âge du taux plein (L. 351-8, 1°). */
function moisDuTauxPlein(dateNaissance, macro) {
  const atteint = new AgesAnnulationDecote(macro.paquet, fichesDuPaquet(macro.paquet)).age(
    Math.round((dateNaissance.annee + (dateNaissance.mois - 1) / MOIS_PAR_AN) * 1000) / 1000);
  return atteint === null ? null : dateNaissance.plusMois(enMois(atteint[0]));
}

/**
 * La quotité moyenne des mois travaillés d'une année : celle du temps partiel
 * que l'année déclare (`tempsPartiel`), un sans lui, sauf pour les mois de
 * retraite progressive, travaillés à leur quotité. Voir `carriere.py`.
 */
function quotiteDeLAnnee(annee, debut, fin, progressive, tempsPartiel = 1.0) {
  if (progressive === null) {
    return tempsPartiel;
  }
  const [depuis, quotite] = progressive;
  const travailles = moisTravailles(annee, debut, fin);
  if (travailles <= 0) {
    return tempsPartiel;
  }
  const partiels = moisTravailles(annee, depuis.rang > debut.rang ? depuis : debut, fin);
  if (partiels <= 0) {
    return tempsPartiel;
  }
  return ((travailles - partiels) * tempsPartiel + partiels * quotite) / travailles;
}

/**
 * Le relevé, poursuivi jusqu'à `fin` — le mois du départ, qui n'est plus
 * travaillé : les années qui l'en séparent s'ajoutent après lui, à la
 * convention de `Carriere.prolongee` — la dernière année se prolonge, chacune
 * de ses lignes sous son statut, avec la nature de sa période et son revenu
 * avancé au rythme du salaire moyen, l'année de `fin` au prorata de ses mois,
 * les trimestres déduits du revenu. `interruptions` (une `Map` année → motif)
 * donne à une année ajoutée son motif ; `progressive` met à temps partiel les
 * mois qu'elle touche, et `tempsPartiel` (une `Map` année → quotité) les
 * années qu'il nomme, dont la ligne ajoutée porte la quotité ; `dispenses`
 * (une `Map` année → motif) donne le sien à la ligne d'emploi ajoutée. Voir
 * `prolonger_releve` du Python.
 */
export function prolongerReleve(releve, fin, macro, interruptions = new Map(),
  progressive = null, tempsPartiel = new Map(), dispenses = new Map()) {
  const lignes = [...releve];
  if (lignes.length === 0) {
    return lignes;
  }
  const derniere = Math.max(...lignes.map((ligne) => ligne.annee));
  const sources = lignes.filter((ligne) => ligne.annee === derniere);
  // Le revenu de chaque ligne de la dernière année, ramené au temps plein.
  const bases = sources.map((source) => (source.type_periode === "emploi"
    ? source.revenu / quotiteDeLAnnee(derniere, new DateMois(derniere, 1), fin, progressive,
      source.quotite ?? 1.0)
    : source.revenu));
  const reference = salaireMoyenAnnuel(macro, derniere);
  for (let annee = derniere + 1; annee <= fin.annee; annee += 1) {
    const mois = annee < fin.annee ? MOIS_PAR_AN : fin.mois - 1;
    if (mois <= 0) {
      continue;
    }
    const facteur = reference > 0 ? salaireMoyenAnnuel(macro, annee) / reference : 1.0;
    sources.forEach((source, rang) => {
      const typePeriode = interruptions.get(annee) ?? source.type_periode;
      let revenu = bases[rang] * facteur * mois / MOIS_PAR_AN;
      const quotite = typePeriode === "emploi" ? tempsPartiel.get(annee) ?? 1.0 : 1.0;
      if (typePeriode === "emploi") {
        revenu *= quotiteDeLAnnee(annee, new DateMois(annee, 1), fin, progressive, quotite);
      }
      // L'emploi prolongé est celui de la dernière année, chez le même
      // employeur : sa Lodeom le suit, et son département.
      lignes.push({
        annee,
        affiliation: source.affiliation,
        revenu,
        trimestres: null,
        type_periode: typePeriode,
        quotite,
        dispense_assiette_minimale: typePeriode === "emploi" ? dispenses.get(annee) ?? "" : "",
        lodeom: typePeriode === "emploi" ? source.lodeom ?? "" : "",
        outre_mer: typePeriode === "emploi" ? source.outre_mer ?? "" : "",
      });
    });
  }
  return lignes;
}

/**
 * Les années d'un parcours, et le mois d'entrée dans chaque statut. Les
 * métiers principaux couvrent la carrière bout à bout ; les activités
 * cumulées s'y ajoutent, chacune sur ses mois ; une année d'interruption
 * déclarée arrête l'activité principale, pas les cumulées. Une retraite
 * progressive fait travailler l'activité principale à sa quotité, de son mois
 * au départ ; le temps partiel que la chronologie porte sur ses périodes
 * (`quotite`), les années qu'il touche. Voir `carriere.py`.
 */
function lignesDuParcours(dateNaissance, periodesDeclarees, fin, macro, progressive = null,
  sexe = "") {
  const anneeNaissance = dateNaissance.annee;
  const lire = (p) => ({
    metier: p.attributs,
    ouverture: chrono.moisDe(p.debut),
    cloture: chrono.moisDe(p.fin),
  });
  const periodes = periodesDeclarees
    .filter((p) => p.sorte === chrono.EMPLOI && !p.attributs.cumul).map(lire);
  const cumuls = periodesDeclarees
    .filter((p) => p.sorte === chrono.EMPLOI && p.attributs.cumul).map(lire);
  const plages = new Map(periodesDeclarees
    .filter((p) => p.sorte === chrono.INTERRUPTION)
    .map((p) => [chrono.anneeDe(p.debut), p.attributs.motif]));
  const debut = periodes[0].ouverture;

  const anneeDebut = debut.annee;
  const annees = [];
  for (let annee = debut.annee; annee <= fin.annee; annee += 1) {
    if (moisTravailles(annee, debut, fin) > 0) {
      annees.push(annee);
    }
  }
  const anneeFin = annees[annees.length - 1];

  // LE PROFIL SE LIT À UN ÂGE ET À UNE ANNÉE, et c'est tout ce dont il
  // dépend : le passé ne peut donc plus changer parce qu'on décide de
  // travailler plus longtemps, et la pente est celle que l'INSEE observe
  // pour la génération. Voir `carriere.py`, qui porte la mesure et le motif.
  const salaireMoyen = indiceSalaireMoyen(macro, anneeDebut, anneeFin);

  const lignes = [];
  for (const annee of annees) {
    // Le profil se lit MÉTIER PAR MÉTIER : l'affiliation peut changer en
    // cours de carrière, et c'est elle qui le choisit.
    const ageAnnee = annee - anneeNaissance;
    // Ce que chaque métier a occupé de l'année. La somme vaut les mois
    // travaillés de l'année : les périodes la découpent sans reste.
    const occupes = periodes.map(({ metier, ouverture, cloture }) => ({
      metier, ouverture, statut: metier.affiliation,
      mois: moisTravailles(annee, ouverture, cloture),
    })).filter(({ mois }) => mois > 0);
    // UNE LIGNE PAR STATUT l'année où un métier succède à un autre sous un autre
    // statut : chacune ses mois, son salaire et son régime (`mois_des_statuts`).
    // L'année d'interruption n'en a qu'une, au métier qui en occupe le plus.
    const successifs = plages.has(annee) ? [] : moisDesStatutsDeLAnnee(annee, occupes);
    const parStatut = successifs.length === 0 ? [occupes]
      : [...new Set(successifs.map(([statut]) => statut))].map(
        (statut) => occupes.filter((occupe) => occupe.statut === statut));
    for (const siens of parStatut) {
      const principal = siens.reduce((a, b) => (b.mois > a.mois ? b : a)).metier;
      const mois = siens.reduce((somme, sien) => somme + sien.mois, 0);
      // Le temps partiel se déclare par années entières, et la chronologie coupe
      // les périodes au 1er janvier : toutes celles qui touchent l'année portent
      // sa quotité, que la dominante dit donc pour elles.
      const quotite = quotiteDeLAnnee(annee, debut, fin, progressive, principal.quotite ?? 1.0);
      const revenu = quotite * siens.reduce((somme, sien) => somme
        + revenuAnnuel(macro, sien.metier, ageAnnee, annee, salaireMoyen)
          * (sien.mois / MOIS_PAR_AN), 0);
      lignes.push(ligneAnnuelle({
        annee,
        revenu,
        affiliation: principal.affiliation,
        type_periode: plages.get(annee) ?? "emploi",
        macro,
        part: mois / MOIS_PAR_AN,
        part_primes: principal.part_primes,
        // Une année d'emploi vaut ce que son salaire vaut, au plus quatre
        // trimestres (R. 351-9) ; une interruption, ses trimestres civils.
        trimestresMaximum: plages.has(annee) ? trimestresCivils(mois)
          : plafondDeLAnneeDEmploi(macro.paquet, principal.affiliation, annee, mois, fin),
        quotite,
        micro: principal.micro ?? "",
        maladieHorsRsi: principal.maladie_hors_rsi ?? false,
        // Coupée au 1er janvier comme la quotité, la dominante la dit.
        dispense: principal.dispense_assiette_minimale ?? "",
        lodeom: principal.lodeom ?? "",
        outreMer: departementDeLAnnee(annee, principal, siens.map(({ metier }) => metier)),
        moisDesStatuts: successifs.filter(([statut]) => statut === principal.affiliation),
        sexe,
      }));
    }
  }

  const limitees = limiterChomageNonIndemnise(lignes, anneeNaissance, {
    activites: activitesCumulees(cumuls, macro.paquet),
    ageDuTauxPlein: () => moisDuTauxPlein(dateNaissance, macro),
  });

  // LES ACTIVITÉS CUMULÉES, chacune sur ses propres mois. Elles ne
  // déplacent rien de l'activité principale : une ligne de plus par année
  // touchée, sous leur statut. Une interruption déclarée arrête l'activité
  // principale, pas celle-ci.
  for (const { metier, ouverture, cloture } of cumuls) {
    for (let annee = ouverture.annee; annee <= cloture.annee; annee += 1) {
      const mois = moisTravailles(annee, ouverture, cloture);
      if (mois <= 0) {
        continue;
      }
      // L'assurance volontaire cotise sur le forfait de sa catégorie, une
      // part du plafond de l'année (R. 742-4), et non sur un salaire.
      const revenu = metier.assurance_volontaire
        ? forfaitDeLAssuranceVolontaire(macro, metier.assurance_volontaire, annee,
          ouverture, cloture, dateNaissance)
        : revenuAnnuel(macro, metier, annee - anneeNaissance, annee, salaireMoyen)
          * (mois / MOIS_PAR_AN);
      // Du statut que l'activité principale prend ou quitte dans l'année, elle ne fait
      // qu'une ligne avec elle, dont le revenu est la somme.
      const meme = limitees.findIndex((ligne) => ligne.annee === annee
        && ligne.affiliation === metier.affiliation && ligne.mois_des_statuts.length > 0);
      const principale = meme < 0 ? null : limitees.splice(meme, 1)[0];
      const occupes = new Set([
        ["", ouverture.annee === annee ? ouverture.mois : 1, mois],
        ...(principale?.mois_des_statuts ?? []),
      ].flatMap(([, premier, nombre]) => moisDeSuite(premier, nombre)));
      // Après la limite du chômage non indemnisé, qui ne regarde de ces
      // activités que leur ouverture et leur clôture.
      limitees.push(ligneAnnuelle({
        annee,
        revenu: revenu + (principale?.revenu ?? 0.0),
        affiliation: metier.affiliation,
        type_periode: "emploi",
        macro,
        part: occupes.size / MOIS_PAR_AN,
        part_primes: metier.part_primes,
        trimestresMaximum: plafondDeLAnneeDEmploi(macro.paquet, metier.affiliation, annee,
          occupes.size, fin),
        quotite: principale?.quotite ?? 1.0,
        micro: metier.micro ?? "",
        maladieHorsRsi: metier.maladie_hors_rsi ?? false,
        dispense: metier.dispense_assiette_minimale ?? "",
        lodeom: metier.lodeom ?? "",
        outreMer: metier.outre_mer ?? "",
        cumulee: principale === null,
      }));
    }
  }

  const datesEntree = {};
  const toutes = [...periodes, ...cumuls]
    .sort((a, b) => a.ouverture.rang - b.ouverture.rang);
  for (const { metier, ouverture } of toutes) {
    // L'admission de l'agent affilié plus tard est celle de son emploi.
    for (const statut of [metier.affiliation, metier.statut_de_l_emploi ?? metier.affiliation]) {
      if (!Object.prototype.hasOwnProperty.call(datesEntree, statut)) {
        datesEntree[statut] = ouverture;
      }
    }
  }
  return [auRevenuDeLAnnee(limitees, macro, fin), datesEntree];
}

/**
 * La catégorie socioprofessionnelle dont chaque profil emprunte sa FORME.
 * Portage de `PROFILS_CATEGORIE` de `carriere.py`, qui porte le motif.
 */
export const PROFILS_CATEGORIE = {
  plat: null,
  ascendant: "employe",
  fortement_ascendant: "cadre",
  ouvrier: "ouvrier",
  employe: "employe",
  profession_intermediaire: "profession_intermediaire",
  cadre: "cadre",
  public_etat: "public_etat",
  public_territoriale: "public_territoriale",
  public_hospitaliere: "public_hospitaliere",
  public_categorie_a: "public_categorie_a",
  public_categorie_b: "public_categorie_b",
  public_categorie_c: "public_categorie_c",
  public_non_titulaire: "public_non_titulaire",
};

/** Les groupes lus dans le fichier du public plutôt que dans celui du privé. */
const GROUPES_PUBLIC = new Set(
  Object.keys(PROFILS_CATEGORIE).filter((cle) => cle.startsWith("public_")),
);

/**
 * Le profil se choisit sur l'AFFILIATION. Portage de
 * `PROFIL_PAR_AFFILIATION` de `carriere.py`, qui porte le motif.
 */
export const PROFIL_PAR_AFFILIATION = {
  salarie_prive_cadre: "cadre",
  salarie_prive_cadre_entreprise_recente: "cadre",
  fonctionnaire_etat: "public_etat",
  fonctionnaire_etat_actif: "public_etat",
  fonctionnaire_etat_super_actif: "public_etat",
  policier: "public_etat",
  icna: "public_etat",
  fonctionnaire_pacifique: "public_etat",
  // Les traitements de l'État, administrations centrales (statut de la CANSSM, article 34).
  agent_statutaire_canssm: "public_etat",
  ouvrier_etat: "public_etat",
  ouvrier_etat_actif: "public_etat",
  militaire: "public_etat",
  militaire_officier: "public_etat",
  fonctionnaire_territorial_hospitalier: "public_territoriale",
  fonctionnaire_territorial_hospitalier_actif: "public_territoriale",
  fonctionnaire_hospitalier_actif: "public_hospitaliere",
  aide_soignant: "public_hospitaliere",
  fonctionnaire_territorial_hospitalier_super_actif: "public_territoriale",
  sapeur_pompier_professionnel: "public_territoriale",
  contractuel_public: "public_non_titulaire",
  contractuel_public_non_cadre: "public_non_titulaire",
  maitre_enseignement_prive: "public_non_titulaire",
  maitre_enseignement_prive_instituteur: "public_non_titulaire",
  profession_liberale: "cadre",
  liberal_non_reglemente: "cadre",
  avocat: "cadre",
  notaire: "cadre",
  notaire_alsace_moselle: "cadre",
  medecin_liberal: "cadre",
  chirurgien_dentiste_ou_sage_femme: "cadre",
  pharmacien: "cadre",
  medecin_liberal_secteur_2: "cadre",
  sage_femme: "profession_intermediaire",
  biologiste_liberal: "cadre",
  veterinaire: "cadre",
  expert_comptable: "cadre",
  auxiliaire_medical: "profession_intermediaire",
  officier_ministeriel: "cadre",
};

export const PROFIL_PAR_DEFAUT = "employe";
export const PROFIL_AUTOMATIQUE = "auto";

/**
 * Le profil du salarié payé au SMIC : son revenu est le salaire minimum de
 * chaque année à temps complet (`DonneesMacro.smicAnnuel`), et son niveau en
 * est un multiple. Voir le Python.
 */
export const PROFIL_SMIC = "smic";

/**
 * La section d'activité dont chaque affiliation emprunte son facteur de pente.
 * Portage de `PROFIL_SECTEUR_PAR_AFFILIATION` de `carriere.py`, qui porte le
 * motif et l'hypothèse que ce facteur suppose.
 */
export const PROFIL_SECTEUR_PAR_AFFILIATION = {
  agent_ieg: "D",
  agent_sncf: "H",
  agent_sncf_conduite: "H",
  agent_ratp: "H",
  agent_ratp_tableau_a: "H",
  agent_ratp_sedentaire: "H",
  agent_chemins_fer_secondaires: "H",
  agent_port_strasbourg: "H",
  marin: "H",
  personnel_navigant: "H",
  agent_banque_de_france: "K",
};

const SECTION_ENSEMBLE = "B-S";
const TRANCHE_SECTEUR_JEUNE = "Y_LT30";
const TRANCHE_SECTEUR_AGEE = "Y_GE50";

/** De combien la pente d'un secteur s'écarte de celle de l'économie. */
export function facteurSecteur(paquet, affiliation) {
  const section = propre(PROFIL_SECTEUR_PAR_AFFILIATION, affiliation);
  if (section === undefined) {
    return 1.0;
  }
  const table = paquet.profil_salaire_secteur ?? {};
  const pente = (nom, vague) => {
    const profil = (table[nom] ?? {})[vague] ?? {};
    const jeune = profil[TRANCHE_SECTEUR_JEUNE];
    const agee = profil[TRANCHE_SECTEUR_AGEE];
    return jeune && agee ? agee / jeune : null;
  };
  const facteurs = [];
  for (const vague of Object.keys(table[section] ?? {}).sort()) {
    const secteur = pente(section, vague);
    const ensemble = pente(SECTION_ENSEMBLE, vague);
    if (secteur && ensemble) {
      facteurs.push(secteur / ensemble);
    }
  }
  return facteurs.length
    ? facteurs.reduce((a, b) => a + b, 0) / facteurs.length
    : 1.0;
}

/** Le groupe salarial que le modèle prête à une affiliation. */
export function profilDeLAffiliation(affiliation) {
  return propre(PROFIL_PAR_AFFILIATION, affiliation) ?? PROFIL_PAR_DEFAUT;
}

/** Milieu prêté à chaque tranche du fichier par catégorie. */
export const TRANCHES_CATEGORIE = {
  Y_LT30: 26.0, Y30T39: 34.5, Y40T49: 44.5, Y50T59: 54.5, Y_GE60: 62.0,
};

/** Année de référence de la forme : la modulation y vaut un. */
export const ANNEE_FORME_CATEGORIE = 2024;

const TRANCHE_JEUNE = "Y26T30";
const TRANCHE_AGEE = "Y51T60";

/** Valeur d'un profil à un âge, interpolée entre les milieux de tranche. */
function interpoleTranches(profil, milieux, age) {
  const points = Object.entries(profil ?? {})
    .filter(([tranche]) => tranche in milieux)
    .map(([tranche, valeur]) => [milieux[tranche], valeur])
    .sort((a, b) => a[0] - b[0]);
  if (points.length === 0) {
    return 1.0;
  }
  if (age <= points[0][0]) {
    return points[0][1];
  }
  if (age >= points[points.length - 1][0]) {
    return points[points.length - 1][1];
  }
  for (let i = 0; i + 1 < points.length; i += 1) {
    const [ageBas, bas] = points[i];
    const [ageHaut, haut] = points[i + 1];
    if (ageBas <= age && age <= ageHaut) {
      return bas + (haut - bas) * ((age - ageBas) / (ageHaut - ageBas));
    }
  }
  return points[points.length - 1][1];
}

const MODULATIONS_PAR_PAQUET = new WeakMap();

/** Pente de carrière de l'année, rapportée à celle de l'année de référence, lue une fois. */
function modulationAnnee(paquet, annee) {
  if (!MODULATIONS_PAR_PAQUET.has(paquet)) {
    MODULATIONS_PAR_PAQUET.set(paquet, new Map());
  }
  const lues = MODULATIONS_PAR_PAQUET.get(paquet);
  if (!lues.has(annee)) {
    lues.set(annee, lireLaModulation(paquet, annee));
  }
  return lues.get(annee);
}

function lireLaModulation(paquet, annee) {
  const table = paquet.profil_salaire_age ?? {};
  const annees = Object.keys(table).map(Number).sort((a, b) => a - b);
  if (annees.length === 0) {
    return 1.0;
  }
  const ecart = (millesime) => {
    const profil = table[String(millesime)] ?? {};
    const jeune = profil[TRANCHE_JEUNE];
    const agee = profil[TRANCHE_AGEE];
    return jeune === undefined || agee === undefined ? 0.0 : agee - jeune;
  };
  const reference = ecart(ANNEE_FORME_CATEGORIE);
  const borne = Math.min(Math.max(annee, annees[0]), annees[annees.length - 1]);
  return reference ? ecart(borne) / reference : 1.0;
}

/**
 * Ce que le profil fait du niveau saisi, à cet âge et cette année-là.
 * Portage de `profil_salaire` de `carriere.py`, qui porte le motif.
 */
export function profilSalaire(paquet, profil, age, annee, affiliation = null) {
  let categorie;
  if (profil === PROFIL_AUTOMATIQUE) {
    categorie = profilDeLAffiliation(affiliation ?? "");
  } else if (Object.hasOwn(PROFILS_CATEGORIE, profil)) {
    categorie = PROFILS_CATEGORIE[profil];
  } else {
    throw new Error(`profil de carrière inconnu : ${profil}`);
  }
  if (categorie === null) {
    return 1.0;
  }
  const table = GROUPES_PUBLIC.has(categorie)
    ? (paquet.profil_salaire_statut_public ?? {})
    : (paquet.profil_salaire_categorie ?? {});
  const forme = interpoleTranches(table[categorie], TRANCHES_CATEGORIE, age);
  const facteur = facteurSecteur(paquet, affiliation ?? "");
  return 1.0 + (forme - 1.0) * modulationAnnee(paquet, annee) * facteur;
}

/** Ce que le profil fait du niveau saisi, en début et en fin de carrière. */
export function bornesDeformation(paquet, profil, affiliation = null) {
  if (profil !== PROFIL_AUTOMATIQUE && !propre(PROFILS_CATEGORIE, profil)) {
    return [1.0, 1.0];
  }
  return [
    profilSalaire(paquet, profil, 25.0, ANNEE_FORME_CATEGORIE, affiliation),
    profilSalaire(paquet, profil, 60.0, ANNEE_FORME_CATEGORIE, affiliation),
  ];
}

/**
 * L'année dont le NIVEAU du salaire moyen par tête ancre tous les autres. Le
 * niveau, lui, n'est pas écrit ici : voir `ancrageSalaireMoyen`.
 */
export const ANNEE_ANCRAGE_SALAIRE_MOYEN = 2024;

/**
 * Le point d'où se cumulent les croissances du salaire moyen, `[année,
 * niveau]` en euros bruts annuels courants. Le niveau est LU dans la série
 * certifiée de l'INSEE (`macro/salaire_moyen_niveau.csv`), le rapport même dont
 * `macro/salaire_moyen.csv` garde les croissances ; il était écrit à la main,
 * 40 000 € en 2024, un arrondi de 2,2 % (action 147, étapes 15 et 16). Voir le
 * Python.
 */
export function ancrageSalaireMoyen(macro) {
  const annee = ANNEE_ANCRAGE_SALAIRE_MOYEN;
  return [annee, macro.salaire_moyen_niveau.valeur(annee)];
}

/** Salaire moyen par tête d'une année, en euros BRUTS courants de cette année. */
export function salaireMoyenAnnuel(macro, annee) {
  return indiceSalaireMoyen(macro, annee, annee).get(annee);
}

/**
 * Salaire moyen par tête reconstitué en euros courants de chaque année.
 *
 * Le montant est un salaire BRUT : la série de comptes nationaux dont il dérive
 * est celle des salaires et traitements bruts (D11) rapportés à l'emploi
 * salarié, c'est-à-dire avant cotisations salariales, avant CSG et avant impôt
 * sur le revenu, cotisations patronales exclues. C'est la même assiette que
 * celle sur laquelle les régimes appellent leurs cotisations.
 *
 * Les CROISSANCES de la série se cumulent à partir du niveau d'une année, lu
 * dans la même source (`ancrageSalaireMoyen`) : les niveaux qu'elle publie, le
 * cumul les refait à moins d'un dix-millième près. Ce niveau déplace
 * proportionnellement tous les revenus reconstitués en multiples du salaire
 * moyen, mais presque pas les RAPPORTS entre scénarios, qui sont l'objet du
 * modèle : seuls le plafond de la Sécurité sociale et les minima, qui ne le
 * suivent pas, en tirent de petits écarts.
 *
 * Ce n'est pas le « SMPT » des cas types du COR, que lit TRAJECTOiRE : un
 * revenu moyen par tête, revenu mixte des non-salariés compris, rapporté à
 * l'emploi total, qui croît moins vite depuis 2000. L'écart des deux
 * croissances tient à ce concept, non à la série (action 147, étape 12).
 */
export function indiceSalaireMoyen(macro, debut, fin) {
  const [ancrageAnnee, ancrageValeur] = ancrageSalaireMoyen(macro);
  const valeurs = new Map([[ancrageAnnee, ancrageValeur]]);

  const borneHaute = Math.max(fin, ancrageAnnee);
  for (let annee = ancrageAnnee + 1; annee <= borneHaute; annee += 1) {
    valeurs.set(annee, valeurs.get(annee - 1) * (1 + macro.salaire_moyen.valeur(annee)));
  }

  const borneBasse = Math.min(debut, ancrageAnnee);
  for (let annee = ancrageAnnee - 1; annee >= borneBasse; annee -= 1) {
    valeurs.set(annee, valeurs.get(annee + 1) / (1 + macro.salaire_moyen.valeur(annee + 1)));
  }

  return valeurs;
}
