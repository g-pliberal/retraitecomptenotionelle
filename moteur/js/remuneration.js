/**
 * La fiche de paie : coût du travail, revenu brut, revenu net.
 *
 * Portage de ``src/retraite_notionnelle/remuneration.py``, dont il reproduit
 * les conventions au centime — les témoins de `tests/temoins/` le vérifient.
 * Le docstring du module Python porte le raisonnement complet ; ce qui suit
 * n'en garde que ce qu'il faut pour lire le code.
 *
 *     coût du travail = brut + cotisations patronales − réduction générale
 *     revenu net      = brut − cotisations salariales − CSG − CRDS
 *
 * CINQ CHOSES À SAVOIR AVANT DE MODIFIER QUOI QUE CE SOIT ICI.
 *
 * 1. **L'incidence est intégrale quand l'employeur est connu.** Le coût du
 *    travail est tenu fixe, et le brut est celui qui l'épuise sous les
 *    nouveaux taux : ce que l'employeur ne verse plus en cotisations, il le
 *    verse en salaire. Quand il n'y a pas d'employeur, c'est l'ASSIETTE qui
 *    est tenue fixe, et seule la part de l'assuré bouge. Et quand ce que verse
 *    l'employeur est un taux d'ÉQUILIBRE — l'employeur public —, c'est le
 *    PARTAGE : la moitié de ce qu'il cesse de verser remonte dans le
 *    traitement, l'autre moitié paie la dette de pensions qu'il finançait.
 *    Sauf ce que son taux payait de départs anticipés, que la proposition
 *    supprime : l'État le garde en entier, et seul le reste se partage
 *    (`departsAnticipes`, décision du 24 septembre 2026).
 * 2. **Le partage salarial/patronal du taux unique n'est pas neutre**, bien
 *    qu'on l'attende. La CSG est assise sur le BRUT, que le partage déplace ;
 *    et la réduction générale n'efface que des cotisations patronales. Le
 *    programme a tranché le 20 septembre 2026 : la part patronale garde les
 *    16,67 points qu'elle vaut aujourd'hui, et la part salariale tombe de
 *    11,31 à 6,33 sur les 23 prélevés.
 * 3. **La réduction générale est recalculée**, pas figée. Son coefficient
 *    maximal est la somme des taux de son périmètre ; un scénario qui baisse la
 *    cotisation retraite patronale la baisse aussi. Au SMIC, où elle efface
 *    tout, baisser cette cotisation ne rend donc rien.
 * 4. **Quatre profils, et le découpage n'est pas celui des familles de
 *    statut** : c'est celui de ce que l'on sait de l'employeur. `salarie_prive`,
 *    `salarie_ircantec`, `agent_seul` — la fiche du régime ne porte que la
 *    retenue de l'agent, parce que ce que verse son employeur est un taux
 *    d'ÉQUILIBRE et non un prix du travail — et `independant`, qui n'a pas
 *    d'employeur du tout. Voir `profilDeLaFiche`.
 * 5. **La proposition rend des points de CSG d'activité**, et `restitution.js`
 *    les calcule : c'est la moitié des impôts affectés qu'elle n'encaisse plus,
 *    une fois la taxe sur les salaires et le forfait social supprimés. Le bloc
 *    de la proposition les porte et la ligne « CSG et CRDS » les retranche.
 */

import { tauxCapitalisationVolontaireApplique } from "./config.js";
import {
  ContributionsEmployeurPubliques, ForfaitsVerses, PartRetraiteSeuleEtat, TauxVerses, classesCotisation,
} from "./regimes.js";
import { primesSoumises } from "./primes.js";
import { indemniteCsg } from "./indemnite_csg.js";
import { salaireMoyenAnnuel } from "./carriere.js";
import { pointsCsgRendus } from "./restitution.js";
import { Fiabilite } from "./serie.js";
import { REGIME_DE_MAYOTTE } from "./macro.js";
import { FAMILLE_PAR_DEFAUT, familleDeLaFiche } from "./prelevements-historiques.js";
import { pow } from "./libm.js";
import { forfaitDeLExercice, partAffiliee, partObligatoire } from "./droit/acquerir.js";

/** Heures d'un temps plein sur une année : 35 heures sur 52 semaines. */
export const HEURES_ANNUELLES_TEMPS_PLEIN = 1820.0;

/**
 * Familles de statuts dont ce module sait écrire la fiche de paie.
 *
 * Restent dehors `agricole` — la MSA a ses propres taux hors retraite —,
 * `outre_mer`, dont chaque collectivité a sa caisse, `elus`, dont l'indemnité
 * de fonction n'est pas un salaire, et `hors_emploi`, qui ne cotise pas.
 */
export const FAMILLES_COUVERTES = Object.freeze([
  "prive", "public", "special", "independant",
]);

/**
 * Ce que le modèle tient FIXE quand il compare deux systèmes.
 *
 * `PARTAGEE` est la décision du 20 septembre 2026 : la MOITIÉ de ce que
 * l'employeur ne verse plus remonte dans l'assiette, l'autre moitié paie la
 * dette qu'il finançait. L'incidence intégrale prêterait au fonctionnaire les
 * soixante-dix points que l'État cesse de verser, comme s'ils avaient été son
 * salaire différé ; or ils payaient les pensions d'aujourd'hui. L'assiette
 * fixe ne lui en rendrait aucun, comme si le taux d'équilibre n'avait rien
 * coûté ; or c'est de l'argent public que la proposition libère.
 */
export const Incidence = Object.freeze({
  COUT_DU_TRAVAIL: "cout_du_travail",
  ASSIETTE: "assiette",
  PARTAGEE: "partagee",
});

/**
 * Somme des taux appliqués segment par segment à une assiette.
 *
 * Les segments peuvent se RECOUVRIR, et c'est voulu : la cotisation vieillesse
 * déplafonnée porte sur la totalité du salaire par-dessus la plafonnée.
 */
function montant(segments, assiette, plafondAnnuel) {
  let total = 0;
  for (const segment of segments) {
    if (segment.taux === 0) {
      continue;
    }
    // L'assiette du segment, quand elle n'est pas le revenu : les commissions
    // de l'agent général, les produits de l'office du notaire. Les bornes
    // portent sur elle, comme au compte.
    const sienne = assiette * (segment.facteur ?? 1);
    // Une borne que le régime fixe en euros — le plafond propre du RCI de 2013
    // à 2024, les tranches de la CNBF et de la CARPIMKO — prime sur celle en
    // plafonds.
    const bas = segment.basEuros ?? segment.bas * plafondAnnuel;
    let haut;
    if (segment.hautEuros !== null && segment.hautEuros !== undefined) {
      haut = Math.min(sienne, segment.hautEuros);
    } else {
      haut = segment.haut === null
        ? sienne
        : Math.min(sienne, segment.haut * plafondAnnuel);
    }
    if (haut > bas) {
      total += (haut - bas) * segment.taux;
    }
  }
  return total;
}

/**
 * Le montant de la classe où tombe le revenu, celui de la dernière au-delà de
 * toutes ; zéro sans barème. Une classe : `{ revenuMaximum, montant }`, le
 * revenu de la fiche jusqu'où elle vaut (`null` pour la dernière).
 */
function montantDeLaClasse(classes, revenu) {
  for (const classe of classes) {
    if (classe.revenuMaximum === null || revenu <= classe.revenuMaximum) {
      return classe.montant;
    }
  }
  return classes.length ? classes[classes.length - 1].montant : 0;
}

/**
 * Un taux qui dépend du NIVEAU de l'assiette, et porte sur sa totalité.
 *
 * C'est la forme qu'a prise la loi pour les indépendants, et elle n'est pas
 * celle d'un barème par tranches : « le taux de base […] fait l'objet d'une
 * réduction lorsque le montant annuel de leur assiette de cotisations est
 * inférieur à trois fois la valeur annuelle du plafond » (D. 621-2). Le taux
 * réduit s'applique alors à TOUT le revenu ; entre deux paliers il est
 * interpolé linéairement, et au-delà de `jusqu_en_plafonds` ce sont les
 * tranches du poste qui reprennent la main.
 */
function tauxProgressif(bareme, assietteEnPlafonds) {
  const paliers = bareme.paliers;
  if (!paliers.length) {
    return 0;
  }
  if (assietteEnPlafonds <= paliers[0].en_plafonds) {
    return paliers[0].taux;
  }
  let precedent = paliers[0];
  for (const palier of paliers.slice(1)) {
    if (assietteEnPlafonds <= palier.en_plafonds) {
      const largeur = palier.en_plafonds - precedent.en_plafonds;
      if (largeur <= 0) {
        return palier.taux;
      }
      const part = (assietteEnPlafonds - precedent.en_plafonds) / largeur;
      return precedent.taux + part * (palier.taux - precedent.taux);
    }
    precedent = palier;
  }
  return precedent.taux;
}

/** Ce que l'assuré supporte au titre d'un poste, barème progressif compris. */
function montantSalarie(poste, assiette, plafondAnnuel) {
  const bareme = poste.progressif;
  if (bareme && assiette < bareme.jusqu_en_plafonds * plafondAnnuel) {
    return tauxProgressif(bareme, assiette / plafondAnnuel) * assiette;
  }
  return montant(poste.salarie, assiette, plafondAnnuel);
}

/**
 * Un forfait en part du plafond annuel : la complémentaire santé (L. 911-7).
 * Rien sur un revenu nul, qui n'est pas un emploi. Jumeau de `_forfait`.
 */
function forfait(part, brut, plafondAnnuel) {
  if (!part || brut <= 0) return 0;
  return part * plafondAnnuel;
}

/**
 * Le dix-millième le plus proche de `valeur`, comme le décret arrondit le
 * coefficient (D. 241-7, I) et comme `round(valeur, 4)` du Python. Jamais
 * `Math.round(valeur * 1e4) / 1e4` : la multiplication arrondit déjà, et une
 * valeur juste sous la moitié d'un dix-millième y montait. `toFixed` arrondit
 * la valeur exacte du nombre ; une moitié exacte n'existe pas en binaire.
 */
export function arrondiAuDixMillieme(valeur) {
  return Number(valeur.toFixed(4));
}

/** La réduction générale dégressive unique, et de quoi la recalculer. */
export class ReductionGenerale {
  constructor(fiche) {
    Object.assign(this, fiche);
  }

  /** Points de cotisation retraite patronale compris dans le coefficient. */
  get tauxRetraiteInclus() {
    return this.composantes_retraite.reduce(
      (total, code) => total + this.composantes[code], 0,
    );
  }

  /**
   * Le coefficient maximal quand la retraite patronale change de taux.
   *
   * « La valeur maximale du coefficient est fixée par décret, dans la limite
   * de la somme des taux des cotisations et contributions incluses dans le
   * périmètre de la réduction » (L. 241-13, III) : on retire la retraite
   * d'aujourd'hui, on ajoute celle du scénario.
   */
  coefficientMaximalAvec(tauxRetraiteEmployeur) {
    return Math.max(
      this.taux_minimum,
      this.coefficient_maximal - this.tauxRetraiteInclus + tauxRetraiteEmployeur,
    );
  }

  coefficient(brut, smicAnnuel, tauxRetraiteEmployeur) {
    if (brut <= 0 || smicAnnuel <= 0) {
      return 0;
    }
    if (brut >= this.plafond_en_smic * smicAnnuel) {
      return 0;
    }
    const maximal = this.coefficientMaximalAvec(tauxRetraiteEmployeur);
    const delta = maximal - this.taux_minimum;
    const rapport = Math.max(
      0, 0.5 * ((this.plafond_en_smic * smicAnnuel) / brut - 1),
    );
    const arrondi = arrondiAuDixMillieme(delta * pow(rapport, this.puissance));
    return Math.min(maximal, this.taux_minimum + arrondi);
  }
}

/**
 * Un des trois barèmes de la Lodeom (L. 752-3-2, III ; D. 752-7, II), ses
 * seuils en SMIC annuels : totale sous `seuil_total`, au niveau de ce seuil
 * jusqu'à `palier_jusqu_en_smic` quand il y en a un, dégressive ensuite,
 * éteinte à `seuil_de_sortie`. Voir remuneration.py.
 */
export class BaremeLodeom {
  constructor(fiche) {
    Object.assign(this, { palier_jusqu_en_smic: null, ...fiche });
  }

  /**
   * L'exonération de ce salaire, avant que le périmètre ne la borne ;
   * `maximal` est T. Le coefficient de la partie dégressive s'arrondit à
   * quatre décimales sans dépasser T.
   */
  montant(brut, smicAnnuel, maximal) {
    if (brut <= 0 || smicAnnuel <= 0 || brut >= this.seuil_de_sortie * smicAnnuel) {
      return 0;
    }
    if (brut <= this.seuil_total * smicAnnuel) {
      return maximal * brut;
    }
    let debut = this.seuil_total;
    if (this.palier_jusqu_en_smic !== null) {
      if (brut < this.palier_jusqu_en_smic * smicAnnuel) {
        return maximal * this.seuil_total * smicAnnuel;
      }
      debut = this.palier_jusqu_en_smic;
    }
    const coefficient = arrondiAuDixMillieme(
      this.seuil_total * maximal / (this.seuil_de_sortie - debut)
      * ((this.seuil_de_sortie * smicAnnuel) / brut - 1),
    );
    return Math.min(maximal, coefficient) * brut;
  }
}

/**
 * L'exonération qui remplace la réduction générale en Guadeloupe, en Guyane,
 * en Martinique et à La Réunion, et de quoi la recalculer. Voir
 * remuneration.py.
 */
export class Lodeom {
  constructor(fiche) {
    Object.assign(this, fiche);
    this.baremes = Object.fromEntries(Object.entries(fiche.baremes)
      .map(([code, bareme]) => [code, new BaremeLodeom(bareme)]));
  }

  /** Points de cotisation retraite patronale compris dans T. */
  get tauxRetraiteInclus() {
    return this.composantes_retraite.reduce(
      (total, code) => total + this.composantes[code], 0,
    );
  }

  /**
   * T quand la retraite patronale change de taux : la loi le borne à la somme
   * des taux du périmètre, comme celui de la réduction générale.
   */
  coefficientMaximalAvec(tauxRetraiteEmployeur) {
    return Math.max(
      0, this.coefficient_maximal - this.tauxRetraiteInclus + tauxRetraiteEmployeur,
    );
  }

  /** Le taux réduit de ce poste à ce salaire, ou `null`. */
  tauxReduit(poste, brut) {
    const reduit = this.taux_reduits.find((r) => r.poste === poste);
    if (reduit === undefined) {
      return null;
    }
    const seuil = reduit.jusqu_en_smic_de_reference * this.smic_horaire_de_reference
      * HEURES_ANNUELLES_TEMPS_PLEIN;
    return brut <= seuil ? reduit.taux : null;
  }
}

/**
 * Tout ce que le droit prélève sur un revenu, hors retraite acquisitive, pour
 * une situation d'employeur donnée.
 *
 * `reduction_generale` est `null` quand l'employeur n'y a pas droit — ou qu'il
 * n'y en a pas.
 */
export class ProfilRemuneration {
  constructor(fiche) {
    this.code = fiche.code;
    this.libelle = fiche.libelle;
    this.libelle_assiette = fiche.libelle_assiette;
    this.libelle_net = fiche.libelle_net;
    this.cout_du_travail = fiche.cout_du_travail;
    this.incidence = fiche.incidence;
    this.annee = fiche.annee;
    this.fiabilite = fiche.fiabilite;
    this.csg_deductible = fiche.csg_deductible;
    this.csg_imposable = fiche.csg_imposable;
    this.crds = fiche.crds;
    this.abattement_frais = fiche.abattement_frais;
    this.postes = fiche.postes;
    this.reduction_generale = fiche.reduction_generale
      ? new ReductionGenerale(fiche.reduction_generale) : null;
    // L'abattement de l'assiette sociale de l'indépendant depuis 2025
    // (L. 136-3, III ; D. 136-5), `null` pour les autres profils.
    this.assiette_abattue = fiche.assiette_abattue ?? null;
    // La Lodeom que l'employeur d'outre-mer peut recevoir à la place de la
    // réduction générale ; `null` quand le profil n'en a pas.
    this.lodeom = fiche.lodeom ? new Lodeom(fiche.lodeom) : null;
  }

  get csg() {
    return this.csg_deductible + this.csg_imposable;
  }

  /**
   * L'assiette sociale que donne un revenu brut : abattu de 26 % depuis 2025
   * pour un indépendant, l'abattement borné entre 1,76 % et 130 % du plafond,
   * jamais négative ; lui-même sinon. La fiche reçoit l'assiette.
   */
  assietteAbattue(revenuBrut, plafondAnnuel, annee) {
    const regle = this.assiette_abattue;
    if (regle === null || annee < regle.depuis) {
      return revenuBrut;
    }
    const abattement = Math.min(
      Math.max(regle.taux * revenuBrut, regle.plancher_en_plafonds * plafondAnnuel),
      regle.plafond_en_plafonds * plafondAnnuel);
    return Math.max(0.0, revenuBrut - abattement);
  }

  /**
   * Le revenu brut d'où vient une assiette : la réciproque. Une assiette nulle,
   * que tout revenu sous le plancher donne, rend le plancher lui-même.
   */
  revenuAvantAbattement(assiette, plafondAnnuel, annee) {
    const regle = this.assiette_abattue;
    if (regle === null || annee < regle.depuis) {
      return assiette;
    }
    const plancher = regle.plancher_en_plafonds * plafondAnnuel;
    const plafond = regle.plafond_en_plafonds * plafondAnnuel;
    const rapport = 1.0 / regle.taux - 1.0;
    if (assiette <= plancher * rapport) {
      return assiette + plancher;
    }
    if (assiette >= plafond * rapport) {
      return assiette + plafond;
    }
    return assiette / (1.0 - regle.taux);
  }

  /**
   * Ce poste est-il dû à ce revenu, pour cet assuré ? `annee`, celle de la
   * fiche, que `depuis` et `jusqu_en` bornent : la complémentaire santé, depuis
   * 2016 ; l'indemnité journalière des libéraux, à un taux jusqu'en 2026, à un
   * autre depuis 2027.
   */
  static du(poste, brut, plafondAnnuel, cadre, famille = null, annee = null) {
    if (poste.depuis !== null && poste.depuis !== undefined && annee !== null
        && annee < poste.depuis) {
      return false;
    }
    if (poste.jusqu_en !== null && poste.jusqu_en !== undefined && annee !== null
        && annee > poste.jusqu_en) {
      return false;
    }
    // Un poste qui n'est pas celui de tous les indépendants — l'indemnité
    // journalière — ne vaut que pour ses familles, celle que leurs régimes ne
    // rangent ailleurs à défaut.
    if (poste.familles && !poste.familles.includes(famille ?? FAMILLE_PAR_DEFAUT)) {
      return false;
    }
    if (poste.cadres_seulement && !cadre) {
      return false;
    }
    if (poste.due_au_dela_de_un_plafond && brut <= plafondAnnuel) {
      return false;
    }
    return true;
  }
}

/**
 * Le bloc retraite manque-t-il des régimes qui rendent ce poste dû
 * (`due_avec`) ? La CEG et la CET, contributions de l'Agirc-Arrco, que ne doit
 * pas qui a une autre complémentaire, ou aucune.
 */
function ecarteParLeBloc(poste, bloc) {
  const regimes = poste.due_avec;
  return Boolean(regimes?.length)
    && !bloc.composantes.some((composante) => regimes.includes(composante.code));
}

/**
 * Ce qu'on paie une fois retraité — et non plus en travaillant.
 *
 * Une pension n'est pas un salaire : aucune cotisation sociale, puisqu'on
 * n'acquiert plus de droits ; aucun abattement pour frais professionnels ; et
 * un taux de CSG propre. Le taux est celui de la TRANCHE du foyer (`tranche`) :
 * son revenu fiscal de référence, que la saisie dit ou que le simulateur
 * présume de ses pensions (fiche `csg_des_pensions_selon_le_revenu`), et ses
 * parts. `tauxTotal`, `net` et `brut` gardent le taux plein, la borne haute
 * que la page Coût prête à la masse des pensions.
 */
export class PrelevementsPension {
  constructor(fiche) {
    this.csg_taux_plein = fiche.csg_taux_plein;
    this.crds = fiche.crds;
    this.casa = fiche.casa;
    // Les points de CSG que L. 131-8, 3° e reverse à la branche vieillesse :
    // 2,94 des 8,30 prélevés sur une pension. Ne touche à aucune pension
    // nette — celle-ci ne dépend pas de qui encaisse — mais au COMPTE, où
    // cette part de la recette est prélevée sur la dépense.
    this.csg_affectee_vieillesse = fiche.csg_affectee_vieillesse ?? 0;
    this.bareme_csg = fiche.bareme_csg;
    // La cotisation d'assurance maladie des pensions complémentaires de
    // salariés (L. 131-2, 1° ; D. 242-8) : 1 %, sur ce que servent les
    // régimes de `regimes_maladie`, majoration pour enfants exclue. Voir
    // `PrelevementsPension` dans `remuneration.py`.
    const maladie = fiche.maladie_complementaire ?? {};
    this.maladie_complementaire = maladie.taux ?? 0;
    this.regimes_maladie = new Set(maladie.regimes ?? []);
    // L'abattement de 10 % des pensions (CGI, art. 158, 5 a).
    const abattement = fiche.abattement_pensions ?? {};
    this.abattement_taux = abattement.taux ?? 0;
    this.abattement_minimum = abattement.minimum_par_pensionne ?? 0;
    this.abattement_maximum = abattement.maximum_par_foyer ?? 0;
    // Les non-résidents (L. 131-9 ; D. 242-8). Voir `PrelevementsPension` dans
    // `remuneration.py`.
    const nonResidents = fiche.non_residents ?? {};
    this.non_residents_regime_general = nonResidents.regime_general ?? 0;
    this.non_residents_complementaires = nonResidents.complementaires ?? 0;
    this.regimes_generaux = new Set(nonResidents.regimes_generaux ?? []);
    this.non_residents_duree_minimale = nonResidents.duree_minimale_trimestres ?? 0;
    // La cotisation maladie des pensions de la SNCF et des mines, qui suit la
    // tranche de CSG comme celle des complémentaires (R. 711-15). Voir
    // `MaladieRegimeSpecial` dans `remuneration.py`.
    this.regimes_speciaux = (fiche.maladie_regimes_speciaux ?? []).map((special) => ({
      serie: special.serie,
      taux: special.taux,
      plafond_annuel: special.plafond_annuel ?? null,
      annee: special.annee,
      regimes: new Set(special.regimes ?? []),
      taux_non_resident: special.taux_non_resident ?? 0,
      taux_non_resident_au_dela: special.taux_non_resident_au_dela ?? 0,
    }));
  }

  /**
   * Ce qu'une cotisation de `regimes_speciaux` prélève sur `montant`, pension
   * annuelle de ses régimes en euros de son année ; le plafond d'une réversion
   * est de moitié ; au `nonResident`, ses taux de L. 131-9. Voir
   * `MaladieRegimeSpecial.cotisation` en Python.
   */
  static cotisationSpeciale(special, montant, reversion = false, nonResident = false) {
    const taux = nonResident ? special.taux_non_resident : special.taux;
    if (special.plafond_annuel === null) return taux * montant;
    const plafond = reversion ? special.plafond_annuel / 2 : special.plafond_annuel;
    const auDela = nonResident ? special.taux_non_resident_au_dela : 0;
    return taux * Math.min(montant, plafond) + auDela * Math.max(montant - plafond, 0);
  }

  /**
   * La cotisation maladie de la SNCF et des mines, en euros, sur `montants`
   * (une `Map` du régime à sa pension annuelle), au taux plein, ou aux taux
   * du `nonResident`. Voir `maladie_des_regimes_speciaux` dans
   * `remuneration.py`.
   */
  maladieDesRegimesSpeciaux(montants, reversion = false, nonResident = false) {
    let total = 0;
    for (const special of this.regimes_speciaux) {
      let montant = 0;
      for (const regime of [...special.regimes].sort()) montant += montants.get(regime) ?? 0;
      total += PrelevementsPension.cotisationSpeciale(special, montant, reversion, nonResident);
    }
    return total;
  }

  /**
   * Le seuil qui borne `tranche` pour un foyer de `parts` parts : celui de la
   * première part, majoré pour chaque demi-part de plus, et d'une
   * demi-majoration pour un quart de part (jumeau de `seuil` en Python).
   */
  seuil(tranche, parts) {
    if (tranche.revenu_fiscal_maximum === null || tranche.revenu_fiscal_maximum === undefined) {
      return null;
    }
    const demiParts = 2 * (parts - 1);
    return tranche.revenu_fiscal_maximum + (tranche.majoration_demi_part ?? 0) * demiParts;
  }

  /** La tranche de L. 136-8 où tombe un revenu fiscal de référence. */
  tranche(revenuFiscal, parts) {
    for (const tranche of this.bareme_csg) {
      const seuil = this.seuil(tranche, parts);
      if (seuil === null || revenuFiscal < seuil
          || (tranche.maximum_inclus && revenuFiscal === seuil)) {
        return tranche;
      }
    }
    return this.bareme_csg[this.bareme_csg.length - 1];
  }

  /** La CSG de la tranche, et la CRDS et la CASA qu'elle prélève. */
  tauxDeLaTranche(tranche) {
    return tranche.taux + (tranche.crds ? this.crds : 0) + (tranche.casa ? this.casa : 0);
  }

  /** La cotisation maladie des complémentaires, si la tranche la prélève. */
  maladieDeLaTranche(tranche) {
    return tranche.maladie ? this.maladie_complementaire : 0;
  }

  /**
   * Le revenu fiscal d'un foyer qui n'a que des pensions, une par pensionné.
   * Voir `revenu_fiscal_presume` dans `remuneration.py`.
   */
  revenuFiscalPresume(pensions) {
    let total = 0;
    let abattement = 0;
    for (const pension of pensions) {
      if (pension <= 0) continue;
      total += pension;
      abattement += Math.min(pension, Math.max(this.abattement_taux * pension,
        this.abattement_minimum));
    }
    return total - Math.min(abattement, this.abattement_maximum);
  }

  /**
   * Ce qui sépare une pension de BASE de sa nette : 9,1 %. Une complémentaire
   * paie en plus `maladie_complementaire`.
   */
  get tauxTotal() {
    return this.csg_taux_plein + this.crds + this.casa;
  }

  net(brut) {
    return brut * (1 - this.tauxTotal);
  }

  /** L'inverse, pour la saisie : quelle pension brute laisse ce net. */
  brut(net) {
    const reste = 1 - this.tauxTotal;
    return reste > 0 ? net / reste : net;
  }
}

/**
 * Ce que la cotisation maladie frappe dans la pension du scénario 1, et cette
 * pension, dans les mêmes euros : `actuel` est le résultat du départ,
 * `aujourdhui`, pour qui est déjà parti, le système 1 de l'année courante, dont
 * les montants remplacent ceux du départ. La majoration pour enfants, que le
 * moteur compte à part, reste hors de l'assiette (L. 131-2, 1°). Voir
 * `assiette_maladie` dans `remuneration.py`.
 */
export function assietteMaladie(regimes, actuel, aujourdhui = null) {
  let assiette = 0;
  if (aujourdhui !== null && aujourdhui !== undefined) {
    for (const r of aujourdhui.regimes) {
      if (regimes.has(r.regime)) assiette += r.aujourd_hui;
    }
    return [assiette, aujourdhui.pension_annuelle];
  }
  for (const p of actuel.pensions_par_regime) {
    if (regimes.has(p.regime)) assiette += p.montant;
  }
  return [assiette, actuel.pension_annuelle];
}

/** Les quatre profils, tels que le paquet de données les porte, et les pensions. */
export class BaremePrelevements {
  /**
   * `mutuelleMensuelle` : la part salariale de sa complémentaire santé que le
   * lecteur dit, en euros par mois de l'année de `plafondAnnuel` ; elle
   * remplace le forfait du poste que la saisie règle, des deux côtés —
   * l'employeur en finance au moins la moitié (L. 911-7, III), et le modèle
   * la moitié —, et suit le plafond comme lui. `null` : le forfait.
   */
  constructor(paquet, mutuelleMensuelle = null, plafondAnnuel = null) {
    this.annee = paquet.annee;
    this.fiabilite = paquet.fiabilite;
    const part = mutuelleMensuelle !== null && plafondAnnuel > 0
      ? mutuelleMensuelle * 12 / plafondAnnuel : null;
    const regle = (fiche) => (part === null ? fiche : {
      ...fiche,
      postes: fiche.postes.map((poste) => (poste.reglable_par_la_saisie
        ? { ...poste, forfait_salarie: part, forfait_employeur: part } : poste)),
    });
    this.profils = new Map(
      Object.entries(paquet.profils).map(
        ([code, fiche]) => [code, new ProfilRemuneration(regle(fiche))],
      ),
    );
    this.pensions = new PrelevementsPension(paquet.pensions);
  }

  profil(code) {
    return this.profils.get(code);
  }
}

/**
 * Un étage du financement de la retraite, avec ses deux barèmes.
 *
 * `dansLaReductionGenerale` est vrai de la vieillesse de base et de la
 * complémentaire légalement obligatoire, que le I de l'article L. 241-13 nomme
 * l'une et l'autre ; faux du pilier capitalisé de la proposition, qui n'est ni
 * l'une ni l'autre.
 */
export class ComposanteRetraite {
  constructor({
    code, libelle, salarie, employeur, dansLaReductionGenerale = true,
    horsRepartition = false, forfaitSalarie = 0, forfaitEmployeur = 0, classes = [],
    partSalarialeDesClasses = 1,
  }) {
    this.code = code;
    this.libelle = libelle;
    this.salarie = salarie;
    this.employeur = employeur;
    this.dansLaReductionGenerale = dansLaReductionGenerale;
    // Un régime provisionné, la RAFP : hors du compte notionnel, mais prélevé
    // sur la fiche, et que la proposition garde.
    this.horsRepartition = horsRepartition;
    // Ce que l'étage appelle en MONTANT, hors de tout taux, en euros de
    // l'année : son forfait, part de l'assuré et part de l'employeur ; et,
    // quand il range l'assuré dans une classe selon son revenu, les montants
    // de ses classes, dont `partSalarialeDesClasses` revient à l'assuré.
    this.forfaitSalarie = forfaitSalarie;
    this.forfaitEmployeur = forfaitEmployeur;
    this.classes = classes;
    this.partSalarialeDesClasses = partSalarialeDesClasses;
  }

  /** Ce que l'assuré verse à cet étage : ses taux, son forfait, sa classe. */
  salarial(brut, plafond) {
    return montant(this.salarie, brut, plafond) + this.forfaitSalarie
      + montantDeLaClasse(this.classes, brut) * this.partSalarialeDesClasses;
  }

  /** Ce que l'employeur verse à cet étage. */
  patronal(brut, plafond) {
    return montant(this.employeur, brut, plafond) + this.forfaitEmployeur
      + montantDeLaClasse(this.classes, brut) * (1 - this.partSalarialeDesClasses);
  }

  /** Taux patronal sur la première tranche — celui qu'un décret additionne. */
  tauxEmployeurPremiereTranche() {
    return this.employeur
      .filter((s) => s.bas < 1)
      .reduce((total, s) => total + s.taux, 0);
  }
}

/** Ce qu'un système prélève pour la retraite, étage par étage. */
export class BlocRetraite {
  constructor({
    libelle, composantes, remplaceLesContributionsDEquilibre = false,
    csgRendue = 0, partRendueAuxSalaires = 0, contributionEquilibreActuelle = 0,
    departsAnticipes = 0, partTraitement = 1,
  }) {
    this.libelle = libelle;
    this.composantes = composantes;
    this.remplaceLesContributionsDEquilibre = remplaceLesContributionsDEquilibre;
    // Points de CSG d'activité que le système RETIRE de la fiche, en fraction
    // du brut abattu. C'est la moitié des impôts affectés que la proposition
    // rend aux salaires, une fois la taxe sur les salaires et le forfait
    // social supprimés : voir `restitution.js`.
    this.csgRendue = csgRendue;
    // Ne servent qu'à `Incidence.PARTAGEE` : la part de la contribution
    // d'équilibre d'un employeur public qui remonte dans le traitement, le
    // taux d'équilibre qu'il verse aujourd'hui, et ce que ce taux paie de
    // départs anticipés — qu'il GARDE en entier, seul le reste se partageant.
    this.partRendueAuxSalaires = partRendueAuxSalaires;
    this.contributionEquilibreActuelle = contributionEquilibreActuelle;
    this.departsAnticipes = departsAnticipes;
    // La part du brut de la fiche qui est le traitement, l'assiette de la
    // retenue et du taux d'équilibre : sans les primes ni l'indemnité
    // compensatrice de la CSG.
    this.partTraitement = partTraitement;
  }

  /**
   * Points de retraite patronale que le coefficient maximal doit compter : les
   * étages de ce bloc qui sont dans le périmètre, plus les contributions
   * d'équilibre du barème quand le système les conserve.
   */
  tauxEmployeurDansLaReduction(profil) {
    let total = this.composantes
      .filter((c) => c.dansLaReductionGenerale)
      .reduce((somme, c) => somme + c.tauxEmployeurPremiereTranche(), 0);
    if (!this.remplaceLesContributionsDEquilibre) {
      for (const poste of profil.postes) {
        if (poste.retraite && poste.dans_la_reduction_generale
            && !ecarteParLeBloc(poste, this)) {
          total += poste.employeur
            .filter((s) => s.bas < 1)
            .reduce((somme, s) => somme + s.taux, 0);
        }
      }
    }
    return total;
  }
}

/** Une année de rémunération, décomposée. Montants ANNUELS, euros courants. */
export class FicheDePaie {
  constructor(fiche) {
    Object.assign(this, fiche);
  }

  get cotisationsSalariales() {
    return this.brut - this.net;
  }

  get retraiteSalarie() {
    return this.lignes.filter((l) => l.retraite)
      .reduce((total, l) => total + l.salarie, 0);
  }

  get retraiteEmployeur() {
    return this.lignes.filter((l) => l.retraite)
      .reduce((total, l) => total + l.employeur, 0);
  }

  /**
   * Ce qui est prélevé pour la retraite, les deux parts réunies, NET de la
   * réduction générale : au voisinage du SMIC, l'employeur ne verse pas ce que
   * le barème affiche.
   */
  get retraiteTotale() {
    const impute = this.reductionGenerale * this.partRetraiteDansLaReduction;
    return Math.max(0, this.retraiteSalarie + this.retraiteEmployeur - impute);
  }

  /** Ce que le salarié touche, rapporté à ce que son emploi coûte. */
  get partQuiArrive() {
    return this.coutDuTravail ? this.net / this.coutDuTravail : 0;
  }
}

/**
 * Construit une fiche de paie sous un bloc retraite donné, pour un profil.
 *
 * `lodeom`, le barème de la Lodeom de l'employeur, met cette exonération à la
 * place de la réduction générale et rend à la maladie et à la famille leurs
 * taux réduits. Un profil qui n'en a pas l'ignore ; un barème que le profil ne
 * connaît pas est refusé.
 */
export class ConstructeurFiche {
  /**
   * `famille`, celle d'un indépendant (`familleDuStatut`), choisit les postes
   * qui ne sont pas ceux de tous : l'indemnité journalière de l'artisan et du
   * commerçant, celle du libéral, aucune pour l'avocat.
   */
  constructor(profil, lodeom = "", famille = null) {
    this.profil = profil;
    this.famille = famille;
    this.baremeLodeom = null;
    if (lodeom && profil.lodeom !== null) {
      if (!(lodeom in profil.lodeom.baremes)) {
        throw new Error(`barème Lodeom inconnu : ${lodeom} ; connus : `
          + Object.keys(profil.lodeom.baremes).join(", "));
      }
      this.baremeLodeom = profil.lodeom.baremes[lodeom];
    }
  }

  /** La part patronale d'un poste, à son taux réduit sous la Lodeom. */
  _employeur(poste, brut, plafond) {
    if (this.baremeLodeom !== null) {
      const taux = this.profil.lodeom.tauxReduit(poste.code, brut);
      if (taux !== null) {
        return brut * taux;
      }
    }
    return montant(poste.employeur, brut, plafond)
      + forfait(poste.forfait_employeur, brut, plafond);
  }

  /**
   * Le coefficient maximal de l'allègement de l'employeur — T sous la Lodeom,
   * celui de la réduction générale sinon —, `null` sans allègement.
   */
  _maximal(tauxRetraite) {
    if (this.baremeLodeom !== null) {
      return this.profil.lodeom.coefficientMaximalAvec(tauxRetraite);
    }
    if (this.profil.reduction_generale !== null) {
      return this.profil.reduction_generale.coefficientMaximalAvec(tauxRetraite);
    }
    return null;
  }

  _lignes(bloc, brut, plafond, cadre, annee = null) {
    const lignes = bloc.composantes.map((composante) => ({
      code: composante.code,
      libelle: composante.libelle,
      retraite: true,
      salarie: composante.salarial(brut, plafond),
      employeur: composante.patronal(brut, plafond),
    }));
    // La part patronale de la complémentaire santé et de la prévoyance, que
    // l'assiette de la CSG et de la CRDS prend sans abattement (L. 136-1-1).
    let patronale = 0;
    for (const poste of this.profil.postes) {
      if (poste.retraite && bloc.remplaceLesContributionsDEquilibre) {
        continue;
      }
      if (ecarteParLeBloc(poste, bloc)) {
        continue;
      }
      if (!ProfilRemuneration.du(poste, brut, plafond, cadre, this.famille, annee)) {
        continue;
      }
      const employeur = this._employeur(poste, brut, plafond);
      lignes.push({
        code: poste.code,
        libelle: poste.libelle,
        retraite: poste.retraite,
        salarie: montantSalarie(poste, brut, plafond)
          + forfait(poste.forfait_salarie, brut, plafond),
        employeur,
      });
      if (poste.dans_l_assiette_csg) patronale += employeur;
    }
    // Le taux ne peut pas devenir négatif : un système qui rendrait plus que
    // la CSG ne prélève rien, il ne verse pas. Le libellé dit que la ligne a
    // bougé, et la page dit de combien.
    const plein = this.profil.csg + this.profil.crds;
    const taux = Math.max(0, plein - bloc.csgRendue);
    if (taux > 0) {
      const abattement = montant(this.profil.abattement_frais, brut, plafond);
      lignes.push({
        code: "csg_crds",
        libelle: bloc.csgRendue > 0 ? "CSG et CRDS allégées" : "CSG et CRDS",
        retraite: false,
        salarie: (brut - abattement + patronale) * taux, employeur: 0,
      });
    }
    return lignes;
  }

  /** Cotisations patronales que la réduction générale peut effacer. */
  _perimetreReduction(bloc, brut, plafond, cadre) {
    let total = bloc.composantes
      .filter((c) => c.dansLaReductionGenerale)
      .reduce((somme, c) => somme + c.patronal(brut, plafond), 0);
    for (const poste of this.profil.postes) {
      if (!poste.dans_la_reduction_generale) {
        continue;
      }
      if (poste.retraite && bloc.remplaceLesContributionsDEquilibre) {
        continue;
      }
      if (ecarteParLeBloc(poste, bloc)) {
        continue;
      }
      if (!ProfilRemuneration.du(poste, brut, plafond, cadre, this.famille)) {
        continue;
      }
      total += poste.taux_dans_la_reduction !== null
        && poste.taux_dans_la_reduction !== undefined
        ? brut * poste.taux_dans_la_reduction
        : this._employeur(poste, brut, plafond);
    }
    return total;
  }

  _reduction(bloc, brut, plafond, smicAnnuel, cadre) {
    const tauxRetraite = bloc.tauxEmployeurDansLaReduction(this.profil);
    let montantReduit;
    if (this.baremeLodeom !== null) {
      // Elle REMPLACE la réduction générale, même au-delà du seuil où elle
      // s'éteint : les deux ne se cumulent pas (L. 752-3-2, VI), et le
      // simulateur de l'Urssaf écarte l'une dès que l'autre s'applique.
      montantReduit = this.baremeLodeom.montant(
        brut, smicAnnuel, this._maximal(tauxRetraite),
      );
    } else if (this.profil.reduction_generale !== null) {
      montantReduit = this.profil.reduction_generale.coefficient(
        brut, smicAnnuel, tauxRetraite,
      ) * brut;
    } else {
      return 0;
    }
    if (montantReduit <= 0) {
      return 0;
    }
    // Une réduction ne peut pas excéder ce qui est dû.
    return Math.min(
      montantReduit,
      this._perimetreReduction(bloc, brut, plafond, cadre),
    );
  }

  fiche(annee, brut, plafondAnnuel, smicAnnuel, bloc, cadre = false) {
    const lignes = this._lignes(bloc, brut, plafondAnnuel, cadre, annee);
    const reduction = this._reduction(bloc, brut, plafondAnnuel, smicAnnuel, cadre);
    const salariales = lignes.reduce((total, l) => total + l.salarie, 0);
    const patronales = lignes.reduce((total, l) => total + l.employeur, 0);
    let partRetraite = 0;
    const tauxRetraite = bloc.tauxEmployeurDansLaReduction(this.profil);
    const maximal = this._maximal(tauxRetraite);
    if (maximal !== null) {
      partRetraite = maximal > 0 ? Math.min(1, tauxRetraite / maximal) : 0;
    }
    return new FicheDePaie({
      annee,
      coutDuTravail: brut + patronales - reduction,
      brut,
      net: brut - salariales,
      lignes,
      reductionGenerale: reduction,
      fiabilite: this.profil.fiabilite,
      partRetraiteDansLaReduction: partRetraite,
      lodeom: this.baremeLodeom !== null ? this.baremeLodeom.code : "",
    });
  }

  /**
   * Le salaire brut qui épuise un coût du travail donné — l'incidence
   * intégrale. Le coût croît strictement avec le brut, si bien qu'une
   * dichotomie converge sans hypothèse supplémentaire.
   */
  brutACoutDonne(cout, plafondAnnuel, smicAnnuel, bloc, cadre = false, annee = null) {
    if (cout <= 0) {
      return 0;
    }
    let bas = 0;
    let haut = cout;
    for (let pas = 0; pas < 80; pas += 1) {
      const milieu = (bas + haut) / 2;
      const fiche = this.fiche(annee, milieu, plafondAnnuel, smicAnnuel, bloc, cadre);
      if (fiche.coutDuTravail < cout) {
        bas = milieu;
      } else {
        haut = milieu;
      }
    }
    return (bas + haut) / 2;
  }

  /**
   * Le revenu brut dont il reste `net` une fois tout retiré — l'inverse de la
   * fiche de paie, et il sert à la SAISIE : le lecteur qui connaît son net le
   * tape tel quel, et le modèle, qui ne raisonne qu'en brut, remonte jusqu'à
   * lui. Le net croît strictement avec le brut, donc une dichotomie suffit ;
   * la borne haute part de trois fois le net, aucun profil ne prélevant deux
   * tiers d'un revenu.
   */
  brutANetDonne(net, plafondAnnuel, smicAnnuel, bloc, cadre = false, annee = null) {
    if (net <= 0) {
      return 0;
    }
    let bas = net;
    let haut = net * 3;
    // La borne haute double tant qu'elle n'y suffit pas : un forfait prend
    // plus des deux tiers d'un petit revenu, 1 988 € à la CNBF en 2026. Une
    // classe fait reculer le net d'un saut à son seuil, où la dichotomie
    // s'arrête alors.
    for (let pas = 0; pas < 60; pas += 1) {
      if (this.fiche(annee, haut, plafondAnnuel, smicAnnuel, bloc, cadre).net >= net) {
        break;
      }
      bas = haut;
      haut *= 2;
    }
    for (let pas = 0; pas < 80; pas += 1) {
      const milieu = (bas + haut) / 2;
      const fiche = this.fiche(annee, milieu, plafondAnnuel, smicAnnuel, bloc, cadre);
      if (fiche.net < net) {
        bas = milieu;
      } else {
        haut = milieu;
      }
    }
    return (bas + haut) / 2;
  }

  /**
   * Le brut quand la MOITIÉ de ce que l'employeur libère lui revient.
   *
   * C'est `Incidence.PARTAGEE`, et elle n'existe que pour un employeur public
   * dont la contribution est un taux d'ÉQUILIBRE : 82,28 % du traitement pour
   * l'État en 2026. Cette contribution n'est pas sur la fiche de paie, et
   * c'est `contributionEquilibreActuelle` qui la porte.
   *
   *     dépense actuelle = traitement × (1 + taux d'équilibre)
   *     libéré           = cette dépense, moins ce que la proposition
   *                        prélèverait sur le même traitement
   *     gardé            = ce que le taux d'équilibre paie de départs
   *                        anticipés, que la proposition supprime
   *     dépense retenue  = dépense actuelle − gardé
   *                        − (1 − part rendue) × (libéré − gardé)
   *
   * et le traitement est celui qui épuise la dépense retenue sous les nouveaux
   * taux. Le taux d'équilibre et les départs anticipés sont des parts du
   * TRAITEMENT, l'assiette de la retenue : `partTraitement` en retire les
   * primes et l'indemnité compensatrice de la CSG, que la fiche porte. Sans
   * taux d'équilibre connu on retombe sur l'assiette fixe : un régime dont la
   * série employeur ne couvre pas l'année ne libère rien qu'on sache chiffrer,
   * et lui appliquer la formule ferait BAISSER le traitement.
   */
  brutPartage(actuelle, plafondAnnuel, smicAnnuel, bloc, cadre = false) {
    if (bloc.contributionEquilibreActuelle <= 0) {
      return actuelle.brut;
    }
    const traitement = actuelle.brut * bloc.partTraitement;
    const equilibre = traitement * bloc.contributionEquilibreActuelle;
    const depenseActuelle = actuelle.coutDuTravail + equilibre;
    const aTraitementInchange = this.fiche(
      actuelle.annee, actuelle.brut, plafondAnnuel, smicAnnuel, bloc, cadre,
    ).coutDuTravail;
    const libere = Math.max(0, depenseActuelle - aTraitementInchange);
    const garde = Math.min(libere, traitement * bloc.departsAnticipes);
    const retenue = depenseActuelle - garde
      - (1 - bloc.partRendueAuxSalaires) * (libere - garde);
    return this.brutACoutDonne(retenue, plafondAnnuel, smicAnnuel, bloc, cadre,
      actuelle.annee);
  }

  /**
   * Le brut à retenir sous le nouveau système, selon l'incidence du profil :
   * le coût du travail tenu fixe quand l'employeur est connu, l'assiette tenue
   * fixe quand il n'y en a pas, le partage quand ce qu'il verse est un taux
   * d'équilibre. Trois lignes, mais c'est là que se joue la décision du module.
   */
  brutSousLaProposition(actuelle, plafondAnnuel, smicAnnuel, bloc, cadre = false) {
    if (this.profil.incidence === Incidence.PARTAGEE) {
      return this.brutPartage(actuelle, plafondAnnuel, smicAnnuel, bloc, cadre);
    }
    if (this.profil.incidence === Incidence.ASSIETTE) {
      return actuelle.brut;
    }
    return this.brutACoutDonne(
      actuelle.coutDuTravail, plafondAnnuel, smicAnnuel, bloc, cadre, actuelle.annee,
    );
  }
}

// -- les blocs retraite des scénarios ---------------------------------------

/**
 * Ce que le droit en vigueur prélève pour la retraite, régime par régime.
 *
 * Construit depuis les FICHES DE RÉGIME : la fiche de paie prélève exactement
 * ce que le compte notionnel encaisse. Vaut pour les systèmes 1, 2 et 3, qui ne
 * changent pas ce qui est prélevé — seulement ce qui est porté au compte.
 */
export function blocDroitEnVigueur(catalogue, affiliations, statut, annee,
  partPrimes = 0, macro = null, anneeEntree = null, partAffiliee = null) {
  // Un non-salarié paie tout : la fiche d'un régime partagé avec des salariés
  // — un artisan relève du régime général — porte la répartition 45/55 d'un
  // salarié, et elle ne le concerne pas. `moteur/compte.js` en tire déjà la
  // même conséquence pour le compte notionnel.
  // Les primes d'un fonctionnaire : un régime dont l'assiette est le seul
  // traitement (`hors_primes`) n'en prélève que la part hors primes, comme
  // `partDuRevenu` le fait pour le compte. La RAFP, assise sur les primes dans
  // la limite de 20 % du traitement seul, est un étage à part
  // (`etageHorsRepartition`), prélevé sur la fiche depuis le 10 octobre 2026.
  // Ce que la caisse fixe hors des taux et des plafonds, comme le compte le
  // reçoit : les tranches qu'elle fixe en euros, l'assiette qui n'est pas le
  // revenu, le forfait ramené par les prix, la classe où tombe le revenu, dans
  // la grille de son millésime ramenée par le rapport des plafonds ; les deux
  // derniers exigent `macro` (`bloc_droit_en_vigueur`).
  // Les régimes de la date d'entrée dans le statut, `anneeEntree`, comme le
  // compte les lit : l'agent de la SNCF recruté avant 2020 paie le sien après
  // la fermeture. Sans elle, ceux d'un nouvel entrant de l'année.
  // La ligne d'une carrière, quand la fiche en vient (`partAffiliee`, la part
  // de l'année que chaque période du régime fait cotiser, `partDuSalarie`) :
  // l'UNIRS et l'Arrco n'affilient qu'à 21 ans, l'Arrco que jusqu'à 65, et
  // ne prélèvent rien hors de là ; les services passés, rien ; l'ASV des
  // médecins, un semestre en 1972 (`partObligatoire`, que la fiche sans
  // carrière lit aussi). Elle proratise les taux et les forfaits, non les
  // classes, les taux supplémentaires hors primes ni l'étage hors
  // répartition, qu'aucune borne d'âge ne touche.
  // Elle porte aussi le forfait de la ligne (`partAffiliee.forfait`,
  // `partDuSalarie`) : gradué selon l'ancienneté et remis l'année d'un
  // accouchement (la CNBF, L. 652-7 et L. 652-8), comme le compte le lit ;
  // sans elle, le forfait de croisière.
  const sansEmployeur = affiliations.sansEmployeur(statut);
  // Le médecin de secteur 2 paie seul, depuis 1980, ses prestations
  // complémentaires de vieillesse, dont l'assurance maladie paie les deux
  // tiers en secteur 1.
  const paieSeul = affiliations.sansPriseEnCharge(statut, annee);
  const verses = new TauxVerses(catalogue.paquet);
  const forfaitsVerses = new ForfaitsVerses(catalogue.paquet);
  const composantes = [];
  // L'année d'entrée dans le statut, qui tient lieu de premier serment à la
  // classe d'office et aux 115 % du notaire ; sans elle, l'année même.
  const premiere = anneeEntree === null || anneeEntree === undefined ? annee
    : typeof anneeEntree === "object" ? anneeEntree.annee : Number(anneeEntree);
  for (const code of affiliations.regimes(statut, annee, anneeEntree)) {
    if (!catalogue.contient(code)) {
      continue;
    }
    const regime = catalogue.obtenir(code);
    if (regime.provisionne(annee)) {
      const etage = etageHorsRepartition(catalogue, regime, statut, annee,
        partPrimes, sansEmployeur);
      if (etage !== null) {
        composantes.push(etage);
      }
      continue;
    }
    const salarie = [];
    const employeur = [];
    let forfaitSalarie = 0;
    let forfaitEmployeur = 0;
    let classes = [];
    let partDesClasses = 1;
    const periodes = affiliations.tranches(regime, annee, statut);
    for (const periode of periodes) {
      const affiliee = partAffiliee === null ? partObligatoire(periode, annee)
        : partAffiliee(code, periode);
      if (affiliee === 0) {
        continue;
      }
      const [basse, haute] = periode.bornesAssietteEnPass();
      // Les bornes en euros, qui priment : le plafond propre du RCI de
      // l'année, les tranches que la CNBF et la CARPIMKO fixent en euros.
      let [basEuros, hautEuros] = periode.bornesEnEuros(annee);
      // Le salarié et l'indépendant de Mayotte cotisent sous le plafond de leur
      // caisse, et non sous celui de la Sécurité sociale (décret n° 2003-589,
      // art. 21 ; ordonnance n° 96-1122, art. 28-2 ; décret n° 2011-2085,
      // art. 4-2), comme le compte le leur porte.
      if (code === REGIME_DE_MAYOTTE) {
        const plafond = exigeLaMacro(macro, code, annee).plafondDeCotisations(annee, true);
        basEuros ??= basse * plafond;
        hautEuros ??= haute === null ? null : haute * plafond;
      }
      // L'assiette qui n'est pas le revenu, que le facteur reconstitue avant
      // les bornes, comme au compte.
      const facteur = periode.assiette_facteur_revenu ?? 1;
      const part = sansEmployeur ? 1 : periode.part_salariale;
      // LA CLASSE, quand la période en appelle une : ni le taux ni le forfait
      // n'y ont alors de rôle, c'est la grille qui décide.
      if (periode.cotisation_par_classes) {
        const grille = classesDeLAnnee(catalogue, code, annee,
          exigeLaMacro(macro, code, annee), facteur, premiere);
        if (grille.length) {
          if (classes.length) {
            throw new Error(`${code} ${annee} : deux grilles de classes la même année, `
              + "quand la fiche n'en appelle qu'une");
          }
          classes = grille;
          partDesClasses = part;
          continue;
        }
      }
      // LE FORFAIT, dû quel que soit le revenu : la cotisation de la CNBF,
      // graduée sur la ligne d'une carrière, celles de la CARMF, de la CAVP,
      // de la CARCDSF, de la CARPIMKO et des PCV, ramenées par les prix ; ou la
      // somme que la profession a versée cette année-là, comme au compte.
      const verse = periode === periodes[0] ? forfaitsVerses.de(code, annee, statut) : null;
      if (verse !== null || periode.cotisation_forfaitaire_euros) {
        const prix = exigeLaMacro(macro, code, annee);
        let forfait = verse?.[0] ?? partAffiliee?.forfait?.(prix, periode)
          ?? forfaitDeLExercice(prix, periode, annee);
        if (paieSeul) {
          forfait += periode.priseEnCharge(forfait, 0);
        }
        forfaitSalarie += forfait * part * affiliee;
        forfaitEmployeur += forfait * (1 - part) * affiliee;
      }
      // La remise forfaitaire de 1991 à 1995, ôtée de la cotisation de l'assuré.
      if (periode === periodes[0]) {
        forfaitSalarie -= forfaitsVerses.remise(code, annee, statut) * affiliee;
      }
      const traitement = periode.assiette === "hors_primes" ? 1 - partPrimes : 1;
      // L'artisan et le commerçant, au régime général depuis 2018, paient leur
      // barème propre (D. 633-3), comme le compte le leur porte.
      const duCotisant = periode.tauxDuCotisant(sansEmployeur)[0] || 0;
      // LES TAUX VERSÉS cette année-là, chaque changement à son jour, comme le
      // compte les reçoit (`tauxEffectif`) ; ceux de la fiche où la table se
      // tait. Ce que verse l'employeur d'un régime dont la fiche n'a que la
      // retenue de l'agent reste hors de la fiche de paie (`brutPartage`).
      const lus = verses.de(code, annee, statut);
      const agentSeul = periode.perimetre_taux === "agent_seul";
      let duSalarie = (sansEmployeur ? lus?.total ?? duCotisant
        : lus?.assure ?? duCotisant * part) * traitement * affiliee;
      const deLEmployeur = (sansEmployeur ? 0
        : (agentSeul ? null : lus?.employeur) ?? duCotisant * (1 - part))
        * traitement * affiliee;
      if (paieSeul) {
        duSalarie += periode.priseEnCharge(0, duSalarie);
      }
      if (duSalarie || deLEmployeur) {
        salarie.push({
          bas: basse, haut: haute, taux: duSalarie, basEuros, hautEuros, facteur,
        });
        employeur.push({
          bas: basse, haut: haute, taux: deLEmployeur, basEuros, hautEuros, facteur,
        });
      }
      // Les retenues et contributions supplémentaires du policier, de
      // l'aide-soignant et du sapeur-pompier professionnel, chacune sur son
      // assiette, en taux de la rémunération entière, comme le compte les
      // porte (`primes.js`).
      if (periode.assiette === "hors_primes") {
        let [supSalarie, supEmployeur] = primesSoumises(catalogue.paquet)
          .tauxSupplementaires(statut, code, annee, partPrimes);
        if (sansEmployeur) {
          [supSalarie, supEmployeur] = [supSalarie + supEmployeur, 0.0];
        }
        if (supSalarie) salarie.push({ bas: 0.0, haut: null, taux: supSalarie });
        if (supEmployeur) employeur.push({ bas: 0.0, haut: null, taux: supEmployeur });
      }
      // La part déplafonnée porte sur la totalité du salaire, PAR-DESSUS la
      // précédente : c'est un segment de plus, non une tranche.
      const [surToutLeSalaire, partDeLAssure] = verses.surLaTotalite(
        code, periode, annee, sansEmployeur, statut);
      const partDeplafonnee = sansEmployeur || agentSeul ? 1 : partDeLAssure;
      const deplafonne = (surToutLeSalaire || 0) * (agentSeul ? partDeLAssure : 1)
        * traitement * affiliee;
      if (deplafonne) {
        salarie.push({ bas: 0, haut: null, taux: deplafonne * partDeplafonnee, facteur });
        employeur.push({
          bas: 0, haut: null, taux: deplafonne * (1 - partDeplafonnee), facteur,
        });
      }
    }
    if (!salarie.length && !employeur.length && !forfaitSalarie && !forfaitEmployeur
        && !classes.length) {
      continue;
    }
    composantes.push(new ComposanteRetraite({
      code, libelle: regime.nom, salarie, employeur,
      dansLaReductionGenerale: true, forfaitSalarie, forfaitEmployeur, classes,
      partSalarialeDesClasses: partDesClasses,
    }));
  }
  return new BlocRetraite({
    libelle: "Retraite (droit en vigueur)",
    composantes,
    remplaceLesContributionsDEquilibre: false,
  });
}

/**
 * La macro, qu'un forfait exige pour ses prix et une classe pour ses plafonds :
 * sans elle, la fiche ne les tairait pas, elle refuse.
 */
function exigeLaMacro(macro, code, annee) {
  if (macro === null || macro === undefined) {
    throw new Error(`${code} ${annee} : un forfait se ramène par les prix et `
      + "une classe par le plafond ; la fiche de ce régime exige la macro");
  }
  return macro;
}

/**
 * Les classes du régime l'année `annee`, en euros de l'année et en revenu de
 * la fiche : la grille de son millésime, bornes et montants ramenés ensemble
 * par le rapport des plafonds, comme au compte (`_cotisationParClasses`), ses
 * bornes divisées par le facteur de l'assiette. Vide sans grille. Pour l'assuré
 * entré l'année `premiere`, la seule classe d'office du notaire et les 115 % de
 * l'assermenté depuis 2014, comme au compte. La fiche ne connaît pas l'âge : la
 * CARPV d'avant 1997 y est au tarif plein, celui de trente-cinq à soixante-cinq
 * ans, et ses jeunes affiliés de 1997 à 2005 y cotisent dès leur premier trimestre.
 * Jumeau de `_classes_de_l_annee`.
 */
function classesDeLAnnee(catalogue, code, annee, macro, facteur, premiere = annee) {
  const table = classesCotisation(catalogue.paquet);
  const millesime = table.anneeGrille(code, annee);
  const grille = table.grille(code, annee);
  if (millesime === null || !grille || !grille.length) {
    return [];
  }
  const reference = macro.plafond_securite_sociale.valeur(millesime);
  if (reference <= 0) {
    return [];
  }
  const coefficient = macro.plafond_securite_sociale.valeur(annee) / reference;
  const rang = table.classeDOffice(code, annee, premiere);
  const retenues = rang === null ? grille : [grille[Math.min(rang, grille.length - 1)]];
  const majoration = table.majorationDesEntres(code, annee, premiere);
  return retenues.map(([borne, cotisation]) => ({
    revenuMaximum: rang !== null || borne === null || borne === undefined
      ? null : borne * coefficient / facteur,
    montant: cotisation * coefficient * majoration,
  }));
}

/**
 * L'étage d'un régime provisionné : la RAFP, sur les primes dans la limite de
 * 20 % du traitement seul, la prime soumise à retenue n'y entrant pas, en taux
 * de la rémunération entière — l'assiette même du compte (`partDuRevenu`).
 * Hors du périmètre de la réduction générale. `null` quand rien n'est prélevé.
 */
function etageHorsRepartition(catalogue, regime, statut, annee, partPrimes,
  sansEmployeur) {
  const salarie = [];
  const employeur = [];
  for (const periode of regime.deLAnnee(annee)) {
    const soumise = periode.assiette === "primes_uniquement"
      ? primesSoumises(catalogue.paquet).parts(statut, annee, partPrimes).soumise
      : 0.0;
    const taux = (periode.taux_cotisation_retraite || 0)
      * periode.partDuRevenu(1.0, partPrimes, soumise);
    if (!taux) {
      continue;
    }
    const [basse, haute] = periode.bornesAssietteEnPass();
    const part = sansEmployeur ? 1 : periode.part_salariale;
    salarie.push({ bas: basse, haut: haute, taux: taux * part });
    employeur.push({ bas: basse, haut: haute, taux: taux * (1 - part) });
  }
  if (!salarie.length) {
    return null;
  }
  return new ComposanteRetraite({
    code: regime.code, libelle: regime.nom, salarie, employeur,
    dansLaReductionGenerale: false, horsRepartition: true,
  });
}

/**
 * La part de primes du brut de la fiche, `revenu + indemnite` : l'indemnité
 * compensatrice de la CSG compte avec les primes, hors de la retenue et dans
 * la RAFP, si bien que le traitement garde ses euros.
 */
export function partPrimesDeLaFiche(revenu, partPrimes, indemnite) {
  const brut = revenu + indemnite;
  if (indemnite <= 0 || brut <= 0) {
    return partPrimes;
  }
  return (partPrimes * revenu + indemnite) / brut;
}

/**
 * Le bloc de la proposition : un taux unique, au premier euro, sans plafond.
 *
 * Le pilier capitalisé est un étage à part, et hors du périmètre de la
 * réduction générale : il n'est ni une assurance sociale, ni un régime
 * complémentaire légalement obligatoire au sens de l'article L. 921-4.
 *
 * LES CINQ POINTS VOLONTAIRES N'Y SONT PAS. Le bloc ne porte que ce que la
 * proposition impose : une épargne que l'assuré décide seul n'est pas une
 * retenue sur salaire, et la mettre ici ferait baisser un net que la
 * proposition ne baisse pas. Elle est chiffrée à part, sur le net, par
 * `AnneeComparee.epargneVolontaire`.
 *
 * `partSalariale` partage chaque taux entre l'assuré et son employeur. Le
 * programme laisse à l'employeur les 16,67 points qu'il verse aujourd'hui et
 * ramène l'assuré de 11,31 à 6,33, d'où le défaut `0.0633 / 0.23`.
 */
export function blocTauxUnique(tauxRepartition, tauxCapitalisation = 0,
  partSalariale = 0.0633 / 0.23, csgRendue = 0, partRendueAuxSalaires = 0,
  contributionEquilibreActuelle = 0, departsAnticipes = 0, conservees = [],
  partTraitement = 1) {
  const composantes = [new ComposanteRetraite({
    code: "regime_unifie",
    libelle: "Retraite, compte notionnel",
    salarie: [{ bas: 0, haut: null, taux: tauxRepartition * partSalariale }],
    employeur: [{ bas: 0, haut: null, taux: tauxRepartition * (1 - partSalariale) }],
    dansLaReductionGenerale: true,
  })];
  if (tauxCapitalisation) {
    composantes.push(new ComposanteRetraite({
      code: "capitalisation",
      libelle: "Retraite, part capitalisée",
      salarie: [{ bas: 0, haut: null, taux: tauxCapitalisation * partSalariale }],
      employeur: [{
        bas: 0, haut: null, taux: tauxCapitalisation * (1 - partSalariale),
      }],
      dansLaReductionGenerale: false,
    }));
  }
  // Ce qu'elle garde : les étages provisionnés du droit en vigueur, la RAFP,
  // qu'une réforme de la répartition n'atteint pas.
  composantes.push(...conservees);
  return new BlocRetraite({
    libelle: "Retraite (proposition)",
    composantes,
    remplaceLesContributionsDEquilibre: true,
    csgRendue,
    partRendueAuxSalaires,
    contributionEquilibreActuelle,
    departsAnticipes,
    partTraitement,
  });
}

/**
 * Le bloc de la proposition tant qu'une caisse de l'assuré n'est pas entrée au
 * compte (`transition.js`) : ses cotisations d'aujourd'hui (`actuel`), que la
 * bascule laisse en place (décisions 40 et 154), sans les contributions
 * d'équilibre, la CEG et la CET, que la proposition supprime dès 2026
 * (décision 36), sans pilier capitalisé, et la CSG déjà allégée. L'employeur
 * public ne libère rien : il verse ce qu'il versait.
 */
export function blocAvantLEntree(actuel, csgRendue = 0) {
  return new BlocRetraite({
    libelle: "Retraite (proposition)",
    composantes: actuel.composantes,
    remplaceLesContributionsDEquilibre: true,
    csgRendue,
  });
}

/**
 * Le bloc de la proposition pour qui n'a pas d'employeur : il porte les 18 %
 * en entier. La proposition additionne « salariale et patronale » ; un
 * indépendant est les deux à la fois, et lui prêter un employeur pour la
 * moitié de la charge fabriquerait un gain qui n'existe pas.
 */
export function blocTauxUniqueSansEmployeur(tauxRepartition, tauxCapitalisation = 0,
  csgRendue = 0, conservees = []) {
  return blocTauxUnique(tauxRepartition, tauxCapitalisation, 1, csgRendue, 0, 0, 0,
    conservees);
}

/**
 * Ce que l'employeur public verse aujourd'hui, en fraction du traitement.
 *
 * Zéro quand aucune série ne couvre le régime cette année-là : la fiche
 * retombe alors sur l'assiette fixe, et `brutPartage` dit pourquoi c'est la
 * seule issue prudente. Les régimes d'un statut sont additionnés parce qu'ils
 * le sont déjà ailleurs : un agent peut relever d'un régime de base et d'un
 * régime additionnel.
 */
export function contributionEquilibre(paquet, affiliations, statut, annee,
  anneeEntree = null) {
  let table = MEMOIRE_CONTRIBUTIONS.get(paquet);
  if (!table) {
    table = new ContributionsEmployeurPubliques(paquet);
    MEMOIRE_CONTRIBUTIONS.set(paquet, table);
  }
  // Pour un militaire, l'État verse son taux propre, et c'est celui-là qu'il
  // cesserait de verser.
  const militaire = statut in affiliations.categoriesMilitaires;
  let total = 0;
  for (const code of affiliations.regimes(statut, annee, anneeEntree)) {
    const contribution = table.taux(code, annee, militaire);
    if (contribution !== null && contribution !== undefined) {
      total += contribution[0];
    }
  }
  return total;
}

/**
 * Ce que ce taux paie de départs anticipés, en fraction du traitement : l'État
 * le garde en entier quand la proposition supprime ces départs.
 *
 * Le poste « avantages professionnels » du tableau de la Cour, rapporté au
 * taux versé l'année qu'elle mesure sur la série dont le taux de l'agent
 * vient : la convention du compte pour la part « retraite seule ». Soit
 * 1,5 / 78,28 pour un civil, et 33,8 / 126,07 pour un militaire sur son propre
 * taux, donc 33,8 points chaque année depuis 2013. Zéro pour tout autre
 * employeur : seul l'État a sa décomposition.
 */
export function departsAnticipes(paquet, affiliations, statut, annee,
  anneeEntree = null) {
  let cour = MEMOIRE_COUR.get(paquet);
  if (!cour) {
    cour = new PartRetraiteSeuleEtat(paquet);
    MEMOIRE_COUR.set(paquet, cour);
  }
  if (cour.annee === null) {
    return 0;
  }
  let table = MEMOIRE_CONTRIBUTIONS.get(paquet);
  if (!table) {
    table = new ContributionsEmployeurPubliques(paquet);
    MEMOIRE_CONTRIBUTIONS.set(paquet, table);
  }
  const militaire = statut in affiliations.categoriesMilitaires;
  const population = militaire ? "militaires" : "civils";
  let total = 0;
  for (const code of affiliations.regimes(statut, annee, anneeEntree)) {
    if (code !== REGIME_ETAT) {
      continue;
    }
    const contribution = table.taux(code, annee, militaire);
    if (contribution === null || contribution === undefined) {
      continue;
    }
    const verse = table.taux(code, cour.annee, contribution[3] === true)[0];
    total += contribution[0]
      * -cour.taux(population, "avantages_professionnels") / verse;
  }
  return total;
}

const REGIME_ETAT = "fonction_publique_etat";
const MEMOIRE_CONTRIBUTIONS = new Map();
const MEMOIRE_COUR = new Map();

/**
 * La famille de la fiche de `statut` l'année `annee` : celle d'un indépendant,
 * que ses régimes de base de l'année disent — l'artisan, le commerçant, le
 * libéral, l'avocat, dont les postes diffèrent —, ou celle de son profil.
 * Jumeau de `famille_du_statut`.
 */
export function familleDuStatut(affiliations, codeProfil, statut, annee,
  anneeEntree = null) {
  return familleDeLaFiche(codeProfil, affiliations.regimes(statut, annee, anneeEntree));
}

/**
 * Le profil de fiche de paie d'un statut, ou `null` si aucun ne convient.
 *
 * Le découpage est celui de ce que l'on SAIT de l'employeur, et non celui des
 * familles de statut — parce que c'est cela qui décide si une ligne « coût du
 * travail » veut dire quelque chose :
 *
 * 1. pas d'employeur du tout → `independant` ;
 * 2. au moins un régime dont la fiche ne porte que la retenue de l'agent
 *    (`perimetre_taux === "agent_seul"`) → `agent_seul` : la part employeur
 *    existe, mais c'est un taux d'équilibre ;
 * 3. la famille `public` sans régime à retenue, c'est l'agent non titulaire
 *    → `salarie_ircantec`, qui ne doit ni CEG, ni CET, ni APEC ;
 * 4. le reste → `salarie_prive`, où tombent les statuts de la famille
 *    `special` que la fermeture des régimes spéciaux a versés au régime
 *    général et à l'Agirc-Arrco, pour qui y entre depuis.
 *
 * Aux régimes de la date d'entrée, `anneeEntree`, comme `blocDroitEnVigueur`.
 */
export function profilDeLaFiche(affiliations, catalogue, statut, annee, anneeEntree = null) {
  let famille;
  try {
    famille = affiliations.famille(statut);
  } catch {
    return null;
  }
  if (!FAMILLES_COUVERTES.includes(famille)) {
    return null;
  }
  if (affiliations.partSalarialeSeule(statut)) {
    // Un auteur n'a pas de fiche de paie : son précompte n'en est pas une,
    // et celle du salarié lui prêterait chômage, complémentaire et employeur.
    return null;
  }
  if (famille === "independant" || affiliations.sansEmployeur(statut)) {
    return "independant";
  }
  for (const code of affiliations.regimes(statut, annee, anneeEntree)) {
    if (!catalogue.contient(code)) {
      continue;
    }
    const regime = catalogue.obtenir(code);
    if (regime.provisionne(annee)) {
      continue;
    }
    for (const periode of regime.deLAnnee(annee)) {
      if (periode.perimetre_taux === "agent_seul") {
        return "agent_seul";
      }
    }
  }
  return famille === "public" ? "salarie_ircantec" : "salarie_prive";
}

/** SMIC annuel d'un temps plein, en euros courants de l'année. */
// -- l'indemnité compensatrice de la hausse de la CSG ------------------------
//
// Depuis le 1er janvier 2018, l'agent public touche, en plus de son traitement
// et de ses primes, une indemnité qui compense la hausse de 1,7 point de la CSG
// (décret n° 2017-1889). La ligne de carrière ne la porte pas : la fiche de
// paie l'y ajoute. Voir le Python.

/**
 * Le statut ouvre-t-il l'indemnité, cette année-là ? Un agent public que la
 * fiche décrit au profil `agent_seul` : fonctionnaire, militaire, ouvrier de
 * l'État. Ni le contractuel, ni les statuts spéciaux.
 */
export function beneficiaireIndemniteCsg(affiliations, catalogue, statut, annee) {
  const table = indemniteCsg(catalogue.paquet);
  let famille;
  try {
    famille = affiliations.famille(statut);
  } catch {
    return false;
  }
  return table.familles.has(famille)
    && table.profils.has(profilDeLaFiche(affiliations, catalogue, statut, annee));
}

/**
 * Ce que le I de l'article 2 déduit de la rémunération de 2017 : la CES
 * qu'elle payait, sur sa rémunération nette de la retenue et de la RAFP.
 */
function deduitsDeReference(catalogue, affiliations, macro, statut, remuneration,
  partPrimes, blocDeReference = null) {
  const table = indemniteCsg(catalogue.paquet);
  const annee = table.anneeDeReference;
  const plafond = macro.plafond_securite_sociale.valeur(annee);
  const bloc = blocDeReference
    ?? blocDroitEnVigueur(catalogue, affiliations, statut, annee, partPrimes, macro);
  let retenue = 0;
  let rafp = 0;
  for (const c of bloc.composantes) {
    if (c.horsRepartition) {
      rafp += c.salarial(remuneration, plafond);
    } else {
      retenue += c.salarial(remuneration, plafond);
    }
  }
  return table.contributionDeSolidarite(
    remuneration, retenue + rafp, (1 - partPrimes) * remuneration - retenue, plafond,
  );
}

/**
 * Les lignes d'agent public bénéficiaire depuis 2017, et la rémunération
 * annualisée de chacune de leurs années.
 */
function remunerationsDAgentPublic(carriere, catalogue, affiliations) {
  const table = indemniteCsg(catalogue.paquet);
  const lignes = [];
  const remunerations = new Map();
  const parts = new Map();
  for (const ligne of carriere.lignes) {
    if (ligne.annee < table.anneeDeReference || !ligne.cotise) {
      continue;
    }
    if (!beneficiaireIndemniteCsg(affiliations, catalogue, ligne.affiliation,
      ligne.annee)) {
      continue;
    }
    const part = carriere.partRetenueLigne(ligne);
    if (part <= 0) {
      continue;
    }
    lignes.push(ligne);
    remunerations.set(ligne.annee, (remunerations.get(ligne.annee) ?? 0) + ligne.revenu);
    parts.set(ligne.annee, (parts.get(ligne.annee) ?? 0) + part);
  }
  const annualisees = new Map();
  for (const [annee, revenu] of remunerations) {
    annualisees.set(annee, revenu / Math.min(1, parts.get(annee)));
  }
  return [lignes, annualisees];
}

/**
 * L'indemnité de chaque année d'agent public bénéficiaire, en euros de
 * l'année, pour une année pleine, tirée de la carrière elle-même.
 */
export function indemnitesDeLaCarriere(carriere, macro, catalogue, affiliations) {
  const table = indemniteCsg(catalogue.paquet);
  const [lignes, annualisees] = remunerationsDAgentPublic(carriere, catalogue, affiliations);
  const reference = lignes.find((l) => l.annee === table.anneeDeReference) ?? null;
  let deduits = 0;
  if (reference !== null) {
    deduits = deduitsDeReference(catalogue, affiliations, macro, reference.affiliation,
      annualisees.get(table.anneeDeReference), reference.part_primes);
  }
  return table.montants(annualisees, deduits);
}

/**
 * L'indemnité de chaque ligne de la carrière, dans leur ordre, pour une année
 * pleine : celle de son année, au prorata de son revenu annualisé dans la
 * rémunération annualisée de l'année. Nulle hors des lignes d'agent public
 * bénéficiaire. Jumeau de `indemnites_des_lignes`.
 */
export function indemnitesDesLignes(carriere, macro, catalogue, affiliations) {
  const montants = indemnitesDeLaCarriere(carriere, macro, catalogue, affiliations);
  if (!montants || montants.size === 0) return carriere.lignes.map(() => 0);
  const [eligibles, annualisees] = remunerationsDAgentPublic(carriere, catalogue, affiliations);
  const retenues = new Set(eligibles);
  return carriere.lignes.map((ligne) => {
    const montant = montants.get(ligne.annee) ?? 0;
    const annee = annualisees.get(ligne.annee) ?? 0;
    if (!retenues.has(ligne) || montant <= 0 || annee <= 0) return 0;
    return montant * ligne.revenuAnnualise / annee;
  });
}

/**
 * Ce que la saisie, qui ne connaît qu'un montant, prête d'indemnité : un agent
 * du même statut, payé fin 2017, dont la rémunération a suivi le salaire
 * moyen. Une fonction du revenu, ou `null` quand le statut n'y a pas droit.
 */
export function indemniteStylisee(macro, catalogue, affiliations, statut, annee,
  partPrimes) {
  const table = indemniteCsg(catalogue.paquet);
  if (annee < table.debut
    || !beneficiaireIndemniteCsg(affiliations, catalogue, statut, annee)) {
    return null;
  }
  const reference = table.anneeDeReference;
  const courant = salaireMoyenAnnuel(macro, annee);
  const poids = new Map();
  for (let a = reference; a <= annee; a += 1) {
    poids.set(a, salaireMoyenAnnuel(macro, a) / courant);
  }
  const bloc = blocDroitEnVigueur(catalogue, affiliations, statut, reference, partPrimes,
    macro);
  return (revenu) => {
    if (revenu <= 0) {
      return 0;
    }
    const remunerations = new Map();
    for (const [a, p] of poids) {
      remunerations.set(a, revenu * p);
    }
    const deduits = deduitsDeReference(catalogue, affiliations, macro, statut,
      remunerations.get(reference), partPrimes, bloc);
    return table.montants(remunerations, deduits).get(annee) ?? 0;
  };
}

/** La fiche du droit en vigueur de `revenu`, l'indemnité ajoutée au brut. */
function ficheAvecIndemnite(constructeur, catalogue, affiliations, statut, annee,
  revenu, partPrimes, indemnite, plafond, smic, cadre, macro, anneeEntree = null,
  partAffiliee = null) {
  const primes = partPrimesDeLaFiche(revenu, partPrimes, indemnite);
  return constructeur.fiche(annee, revenu + indemnite, plafond, smic,
    blocDroitEnVigueur(catalogue, affiliations, statut, annee, primes, macro, anneeEntree,
      partAffiliee),
    cadre);
}

/**
 * La fiche de paie du droit en vigueur d'un revenu brut annuel de `statut`,
 * l'année `annee`, dont `partPrimes` sont des primes ; `null` pour un statut
 * sans fiche de paie. `indemnite` : l'indemnité compensatrice de la CSG que la
 * carrière donne (`indemnitesDesLignes`) ; à défaut, celle que la saisie prête.
 * `anneeEntree` : l'entrée dans le statut, dont la fiche lit les régimes ; sans
 * elle, ceux d'un nouvel entrant. `partAffiliee` : la part de l'année que
 * chaque période d'un régime fait cotiser à la ligne d'une carrière
 * (`partDuSalarie`) ;
 * sans elle, l'année entière, comme le fait le jumeau, `fiche_depuis_brut`.
 */
export function ficheDepuisBrut(bareme, macro, catalogue, affiliations, statut, annee,
  brutAnnuel, partPrimes = 0, indemnite = null, anneeEntree = null, partAffiliee = null) {
  const codeProfil = profilDeLaFiche(affiliations, catalogue, statut, annee, anneeEntree);
  if (codeProfil === null) return null;
  const cadre = statut.includes("cadre") && !statut.includes("non_cadre");
  let montant = indemnite;
  if (montant === null) {
    const stylisee = indemniteStylisee(macro, catalogue, affiliations, statut, annee,
      partPrimes);
    montant = stylisee === null ? 0 : stylisee(brutAnnuel);
  }
  return ficheAvecIndemnite(new ConstructeurFiche(bareme.profil(codeProfil), "",
    familleDuStatut(affiliations, codeProfil, statut, annee, anneeEntree)), catalogue,
    affiliations, statut, annee, brutAnnuel, partPrimes, montant,
    macro.plafond_securite_sociale.valeur(annee), smicAnnuel(macro, annee), cadre, macro,
    anneeEntree, partAffiliee);
}

/**
 * La part de l'année que chaque période d'un régime fait cotiser au salarié
 * de la ligne `ligne` de `carriere`, entré dans son statut à `entree` : rien
 * pour un régime dont l'année n'est que services passés, validés sans
 * cotisation (`Affiliations.servicesPasses`, comme le compte), sinon la part
 * affiliée à son âge (`partAffiliee`, `droit/acquerir.js`) et, l'année où le
 * régime devient obligatoire, ses mois depuis ce jour (`partObligatoire`). Ce que
 * `blocDroitEnVigueur` attend. Elle porte, en `forfait`, le forfait de
 * l'année que la ligne doit à une période : `forfaitDeLExercice`, que le compte
 * et les droits lisent, gradué selon l'ancienneté et remis l'année d'un accouchement.
 */
export function partDuSalarie(affiliations, carriere, ligne, entree) {
  const [services] = affiliations.servicesPasses(ligne.affiliation, ligne.annee, entree);
  const part = (code, periode) => (
    services.has(code) ? 0 : partAffiliee(periode, carriere, ligne)
      * partObligatoire(periode, ligne.annee, carriere, ligne));
  part.forfait = (macro, periode) => forfaitDeLExercice(
    macro, periode, ligne.annee, carriere, ligne);
  return part;
}

export function smicAnnuel(macro, annee) {
  return macro.smic_horaire.valeur(annee) * HEURES_ANNUELLES_TEMPS_PLEIN;
}

// -- ce qu'un actif touche, système par système ------------------------------

//: Code de la ligne capitalisée de la fiche : celle que la proposition impose.
//: La volontaire n'a pas de ligne, elle n'est pas prélevée.
const CODE_CAPITALISATION = "capitalisation";

/**
 * Une année d'activité, sous le droit en vigueur et sous la proposition — nulle
 * quand le moteur n'en a pas : ce qui la compare au droit ne se lit alors pas.
 * `tauxEpargneVolontaire` est le taux des cinq points rendus que le site
 * suppose placés : il n'est PAS dans `proposition`, la fiche s'arrête à ce que
 * la proposition impose, et ce placement se chiffre à côté, pris sur le net.
 */
export class AnneeComparee {
  constructor(fiche) {
    Object.assign(this, fiche);
  }

  get gainNet() {
    return this.proposition.net - this.droitEnVigueur.net;
  }

  get gainNetConstant() {
    return this.gainNet * this.coefficientEurosConstants;
  }

  /**
   * Le pilier capitalisé imposé : prélevé sur le net, mais acquis à l'assuré.
   * Compté à part du gain, parce que le confondre avec lui serait compter deux
   * fois, et le taire serait compter une fois de trop. Seule la cotisation
   * obligatoire y est : c'est la seule que la fiche prélève.
   */
  get epargneAVotreNom() {
    return this.proposition.lignes
      .filter((l) => l.code === CODE_CAPITALISATION)
      .reduce((total, l) => total + l.salarie + l.employeur, 0);
  }

  /**
   * Les cinq points rendus, si l'assuré les place : pris sur le net. Ce n'est
   * pas une ligne de la fiche, c'est un virement que l'assuré décide, chiffré
   * sur l'assiette de la proposition — la même que le pilier — et entièrement
   * à sa charge. Il ne touche ni au coût du travail, ni au brut, ni à la CSG.
   */
  get epargneVolontaire() {
    return this.proposition.brut * (this.tauxEpargneVolontaire ?? 0);
  }

  /** Ce qui reste du net PLEIN une fois les cinq points rendus placés. */
  get netApresVolontaire() {
    return this.proposition.net - this.epargneVolontaire;
  }

  /** Ce que la proposition ajoute au net de qui place les points rendus. */
  get gainNetApresVolontaire() {
    return this.netApresVolontaire - this.droitEnVigueur.net;
  }

  /**
   * L'incidence intégrale ferait-elle passer le brut sous le SMIC ? Le cas est
   * impossible en droit : le salaire minimum est un plancher.
   */
  get brutSousLeSmic() {
    return this.proposition.brut < this.droitEnVigueur.brut
      && this.proposition.brut < this.smic;
  }
}

/** Ce qu'un actif touche entre la bascule et son départ, dans les deux systèmes. */
export class RemunerationActif {
  constructor(fiche) {
    Object.assign(this, fiche);
  }

  /** La première année d'activité, telle que la proposition la fait. */
  get premiere() {
    return this.annees[0];
  }

  /**
   * LA FICHE QUE LE SITE AFFICHE : la première année d'activité, sous la réforme
   * finie (`cible`). C'est la convention de la pension, dont il affiche aussi ce
   * qu'elle vaut une fois la transition faite ; ce que l'assuré touche d'ici là
   * est à `premiere`. La même que `premiere` pour qui y est dès cette année-là,
   * ou n'y sera pas avant son départ.
   */
  get reference() {
    return this.cible ?? this.premiere;
  }

  /** Les points de CSG d'activité rendus l'année de référence. */
  get csgRendue() {
    return this.reference.csgRendue;
  }

  /** Ce que l'employeur public verse aujourd'hui, l'année de référence. */
  get contributionEquilibre() {
    return this.reference.contributionEquilibre;
  }

  /** Ce qu'il en garde en entier, l'année de référence : les départs anticipés. */
  get departsAnticipes() {
    return this.reference.departsAnticipes ?? 0;
  }

  /** L'indemnité compensatrice de la CSG de l'année de référence, par mois. */
  get indemniteCsgMensuelle() {
    return (this.reference.indemniteCsg ?? 0) / 12;
  }

  get gainNetMensuel() {
    return this.reference.gainNet / 12;
  }

  get gainNetCumule() {
    return this.annees.reduce((total, a) => total + a.gainNetConstant, 0);
  }

  get epargneCumulee() {
    return this.annees.reduce(
      (total, a) => total + a.epargneAVotreNom * a.coefficientEurosConstants, 0,
    );
  }

  /** Les cinq points rendus de l'année de référence, par mois, s'ils sont placés. */
  get epargneVolontaireMensuelle() {
    return this.reference.epargneVolontaire / 12.0;
  }

  /** Ce que les seuls points rendus auront placé, en euros constants. */
  get epargneVolontaireCumulee() {
    return this.annees.reduce(
      (total, a) => total + a.epargneVolontaire * a.coefficientEurosConstants, 0,
    );
  }

  /** Le gain de net de qui place les points rendus, par mois. */
  get gainNetMensuelApresVolontaire() {
    return this.reference.gainNetApresVolontaire / 12.0;
  }

  /** Y a-t-il seulement des points rendus à montrer ? */
  get verseLeVolontaire() {
    return this.annees.some((a) => a.epargneVolontaire > 0);
  }

  get buteSurLeSmic() {
    return this.annees.some((a) => a.brutSousLeSmic);
  }
}

/**
 * Les fiches de paie d'une carrière, de la bascule au départ.
 *
 * `null` quand il n'y a rien à montrer : aucune année d'activité après la
 * bascule — la personne a déjà liquidé —, ou un statut que ce module ne sait
 * pas décrire.
 *
 * Sous `transition` (`transition.js`), chaque année prélève ce qu'elle doit : les
 * cotisations d'aujourd'hui tant qu'une caisse de l'assuré reste à part
 * (`blocAvantLEntree`), le taux unique et le pilier ensuite. `entree` est la
 * première année où il les verse, `null` s'il part avant.
 *
 * `proposee` : le moteur a-t-il une proposition (`simulateur.cleProposition`) ?
 * Sans elle, la fiche de chaque année s'arrête au droit en vigueur.
 */
export function remunerationDeLaCarriere(carriere, macro, catalogue, affiliations,
  parametres, bareme, paquet, transition = null, proposee = true) {
  const debut = Math.max(parametres.annee_bascule, carriere.premiereAnnee);
  const anneesActives = [];
  for (let annee = debut; annee <= carriere.anneeLiquidation; annee += 1) {
    const ligne = carriere.ligne(annee);
    if (ligne && ligne.cotise && ligne.revenu > 0) {
      anneesActives.push(annee);
    }
  }
  if (!anneesActives.length) {
    return null;
  }
  const statut = carriere.ligne(anneesActives[0]).affiliation;
  // Chaque fiche lit les régimes de la date d'entrée dans le statut.
  const entree = affiliations.dateEntree(carriere, statut, anneesActives[0]);
  const codeProfil = profilDeLaFiche(
    affiliations, catalogue, statut, anneesActives[0], entree,
  );
  if (codeProfil === null) {
    return null;
  }
  const profil = bareme.profil(codeProfil);

  // La fiche d'une année est celle de son employeur : un constructeur par
  // barème de la Lodeom que les lignes déclarent, la réduction générale sinon,
  // et par famille d'indépendant, que les régimes de l'année disent.
  const constructeurs = new Map();
  const constructeurDe = (lodeom, famille) => {
    const cle = `${lodeom}|${famille}`;
    if (!constructeurs.has(cle)) {
      constructeurs.set(cle, new ConstructeurFiche(profil, lodeom, famille));
    }
    return constructeurs.get(cle);
  };
  // « Cadre » n'est pas une famille d'affiliation : c'est la seule chose qui
  // sépare deux statuts du privé pour la cotisation APEC, qui vaut 0,024 %.
  const cadre = statut.includes("cadre") && !statut.includes("non_cadre");
  const capitalisation = parametres.capitalisation_obligatoire
    ? parametres.taux_capitalisation_obligatoire : 0;
  // Les cinq points rendus ne sont pas dans le bloc : la fiche s'arrête à ce
  // que la proposition impose, et leur placement se chiffre sur chaque année,
  // pris sur le net.
  const volontaire = tauxCapitalisationVolontaireApplique(parametres);
  const sansEmployeur = affiliations.sansEmployeur(statut);
  const rendue = parametres.part_rendue_aux_salaires;
  // La contribution d'équilibre ne concerne que le profil dont l'employeur en
  // verse une : la chercher pour un salarié du privé la trouverait nulle, et
  // coûterait un chargement de série par carrière.
  const partage = profil.incidence === Incidence.PARTAGEE;
  // L'indemnité compensatrice de la CSG d'un agent public, tirée de toute la
  // carrière : celle de 2017, ou de l'entrée, et ses réévaluations.
  const indemnites = beneficiaireIndemniteCsg(affiliations, catalogue, statut,
    anneesActives[0])
    ? indemnitesDeLaCarriere(carriere, macro, catalogue, affiliations)
    : new Map();

  /**
   * Le bloc de la proposition l'année `annee`.
   *
   * Reconstruit à chaque année parce que deux de ses trois nouveautés en
   * dépendent : les points de CSG rendus suivent le poste abandonné, que le
   * COR projette année par année, et le taux d'équilibre de l'employeur public
   * suit sa propre série. Le coût est nul — le bloc est trois segments. Il
   * garde les étages provisionnés du droit en vigueur de l'année, la RAFP,
   * sauf quand le compte les convertit (`isoler_capitalisation` à faux).
   * `unique` : le taux unique a-t-il remplacé les cotisations d'aujourd'hui ?
   */
  const blocPropose = (annee, actuel, partTraitement, unique) => {
    const csg = paquet
      ? pointsCsgRendus(paquet, annee, rendue, parametres.annee_bascule,
                        parametres.tva_des_retraites_gardee)
      : 0;
    if (!unique) return blocAvantLEntree(actuel, csg);
    const conservees = parametres.isoler_capitalisation
      ? actuel.composantes.filter((c) => c.horsRepartition) : [];
    if (sansEmployeur) {
      return blocTauxUniqueSansEmployeur(
        parametres.taux_cotisation_liberal, capitalisation, csg, conservees,
      );
    }
    return blocTauxUnique(
      parametres.taux_cotisation_liberal, capitalisation,
      parametres.part_salariale_taux_unique, csg, rendue,
      partage && paquet
        ? contributionEquilibre(paquet, affiliations, statut, annee, entree) : 0,
      partage && paquet
        ? departsAnticipes(paquet, affiliations, statut, annee, entree) : 0,
      conservees, partTraitement,
    );
  };

  const auTauxUnique = (annee) => proposee && (transition === null
    || transition.tousEntres(affiliations.regimes(statut, annee, entree), annee));

  const comparer = (annee, part, unique) => {
    const ligne = carriere.ligne(annee);
    // Une année incomplète ne se compare pas à une année pleine : on annualise
    // le revenu, le plafond et le SMIC restant annuels.
    const revenu = part < 1 ? ligne.revenu / part : ligne.revenu;
    // L'indemnité compensatrice s'ajoute au traitement et aux primes, et
    // compte avec les primes : hors de la retenue, dans la RAFP.
    const indemnite = indemnites.get(annee) ?? 0;
    const brut = revenu + indemnite;
    const primes = partPrimesDeLaFiche(revenu, ligne.part_primes, indemnite);
    const plafond = macro.plafond_securite_sociale.valeur(annee);
    const smic = smicAnnuel(macro, annee);
    const blocActuel = blocDroitEnVigueur(
      catalogue, affiliations, statut, annee, primes, macro, entree,
      partDuSalarie(affiliations, carriere, ligne, entree),
    );
    const constructeur = constructeurDe(
      ligne.lodeom ?? "", familleDuStatut(affiliations, codeProfil, statut, annee, entree));
    const ficheActuelle = constructeur.fiche(
      annee, brut, plafond, smic, blocActuel, cadre,
    );
    const duDroit = {
      annee,
      // L'indemnité compensatrice de la CSG, déjà dans le brut du droit en
      // vigueur ; la proposition la garde.
      indemniteCsg: indemnite,
      droitEnVigueur: ficheActuelle,
      coefficientEurosConstants: macro.coefficientPrix(
        annee, parametres.annee_euros_constants,
      ),
      smic,
    };
    if (!proposee) return new AnneeComparee({ ...duDroit, proposition: null });
    const propose = blocPropose(annee, blocActuel, 1 - primes, unique);
    const brutPropose = constructeur.brutSousLaProposition(
      ficheActuelle, plafond, smic, propose, cadre,
    );
    return new AnneeComparee({
      ...duDroit,
      // Déjà retranchés de la fiche proposée ; gardés pour que la page puisse
      // dire de combien la ligne de CSG a bougé, et d'où vient le traitement
      // supplémentaire d'un agent public.
      csgRendue: propose.csgRendue,
      contributionEquilibre: propose.contributionEquilibreActuelle,
      departsAnticipes: propose.departsAnticipes,
      proposition: constructeur.fiche(
        annee, brutPropose, plafond, smic, propose, cadre,
      ),
      // Les points rendus sont ceux que le taux unique libère : rien avant lui.
      tauxEpargneVolontaire: unique ? volontaire : 0,
    });
  };

  const parts = new Map(anneesActives.map((annee) => [annee, carriere.partRetenue(annee)])
    .filter(([, part]) => part > 0));
  const comparees = [...parts].map(
    ([annee, part]) => comparer(annee, part, auTauxUnique(annee)));
  if (!comparees.length) {
    return null;
  }
  const premiere = comparees[0].annee;
  const arrivee = [...parts.keys()].find(auTauxUnique) ?? null;
  return new RemunerationActif({
    entree: arrivee,
    cible: arrivee === null || arrivee === premiere
      ? null : comparer(premiere, parts.get(premiere), true),
    statut,
    libelleStatut: affiliations.libelle(statut),
    cadre,
    annees: comparees,
    millesimeBareme: profil.annee,
    fiabilite: profil.fiabilite,
    profil: profil.code,
    libelleProfil: profil.libelle,
    libelleAssiette: profil.libelle_assiette,
    libelleNet: profil.libelle_net,
    afficheCoutDuTravail: profil.cout_du_travail,
    incidence: profil.incidence,
    // Part de ce que l'employeur libère qui remonte dans l'assiette, sous
    // `Incidence.PARTAGEE` : la page en a besoin pour écrire « la moitié ».
    partRendueAuxSalaires: rendue,
  });
}

export { Fiabilite };


/**
 * Le revenu brut annuel dont il reste `netAnnuel` — ou lui-même.
 *
 * C'est l'entrée du mode « net » de la saisie. Rend le net INCHANGÉ quand le
 * statut n'a pas de fiche de paie — l'exploitant agricole, l'élu, l'outre-mer :
 * mieux vaut un brut approché par un net qu'un refus de calculer, et le site
 * dit alors qu'il n'a pas su convertir. Le net d'un agent public comprend son
 * indemnité compensatrice de la CSG, que le brut rendu ne porte pas, et que la
 * saisie lui prête stylisée (`indemniteStylisee`).
 */
export function salaireBrutDepuisNet(bareme, macro, catalogue, affiliations,
  statut, annee, netAnnuel, partPrimes = 0, anneeEntree = null) {
  if (netAnnuel <= 0) {
    return netAnnuel;
  }
  const codeProfil = profilDeLaFiche(affiliations, catalogue, statut, annee, anneeEntree);
  if (codeProfil === null) {
    return netAnnuel;
  }
  const cadre = statut.includes("cadre") && !statut.includes("non_cadre");
  const plafond = macro.plafond_securite_sociale.valeur(annee);
  const smic = smicAnnuel(macro, annee);
  const constructeur = new ConstructeurFiche(bareme.profil(codeProfil), "",
    familleDuStatut(affiliations, codeProfil, statut, annee, anneeEntree));
  const indemnite = indemniteStylisee(macro, catalogue, affiliations, statut, annee,
    partPrimes);
  if (indemnite === null) {
    return constructeur.brutANetDonne(
      netAnnuel, plafond, smic,
      blocDroitEnVigueur(catalogue, affiliations, statut, annee, partPrimes, macro,
        anneeEntree),
      cadre, annee,
    );
  }
  // La même dichotomie que `brutANetDonne`, sur le traitement et les primes.
  let bas = 0;
  let haut = netAnnuel * 3;
  for (let pas = 0; pas < 80; pas += 1) {
    const milieu = (bas + haut) / 2;
    const fiche = ficheAvecIndemnite(constructeur, catalogue, affiliations, statut,
      annee, milieu, partPrimes, indemnite(milieu), plafond, smic, cadre, macro,
      anneeEntree);
    if (fiche.net < netAnnuel) {
      bas = milieu;
    } else {
      haut = milieu;
    }
  }
  return (bas + haut) / 2;
}

/**
 * Le sens direct : le revenu net annuel que laisse `brutAnnuel`, ou lui-même.
 * Sert à la BASCULE, qui doit traduire le nombre saisi et non le relire.
 */
export function salaireNetDepuisBrut(bareme, macro, catalogue, affiliations,
  statut, annee, brutAnnuel, partPrimes = 0, anneeEntree = null) {
  if (brutAnnuel <= 0) {
    return brutAnnuel;
  }
  const codeProfil = profilDeLaFiche(affiliations, catalogue, statut, annee, anneeEntree);
  if (codeProfil === null) {
    return brutAnnuel;
  }
  const cadre = statut.includes("cadre") && !statut.includes("non_cadre");
  const stylisee = indemniteStylisee(macro, catalogue, affiliations, statut, annee,
    partPrimes);
  return ficheAvecIndemnite(
    new ConstructeurFiche(bareme.profil(codeProfil), "",
      familleDuStatut(affiliations, codeProfil, statut, annee, anneeEntree)),
    catalogue, affiliations, statut,
    annee, brutAnnuel, partPrimes, stylisee === null ? 0 : stylisee(brutAnnuel),
    macro.plafond_securite_sociale.valeur(annee), smicAnnuel(macro, annee), cadre, macro,
    anneeEntree,
  ).net;
}
