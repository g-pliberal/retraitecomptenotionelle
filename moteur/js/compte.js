/**
 * Compte notionnel : accumulation des cotisations et liquidation.
 *
 * Le compte notionnel
 * est un compte virtuel : on y inscrit chaque année les cotisations retraite
 * réellement versées, on le revalorise au taux d'indexation retenu, et on
 * divise le solde final par un coefficient de conversion actuariel. Aucun
 * capital n'est placé — le système reste intégralement en répartition.
 *
 * Trois principes tiennent tout le reste : seules les cotisations comptent ;
 * l'année du versement fixe la valeur du droit ; l'âge de liquidation fixe le
 * partage.
 */

import { MOIS_PAR_AN } from "./calendrier.js";
import { ContributionEtat, SourceCotisations, PartCotisation } from "./config.js";
import {
  chomageComplementaires, dispenseLesComplementaires, forfaitMicro, salaireMoyenAnnuel,
} from "./carriere.js";
import {
  ClassesCotisation, ContributionsEmployeurPubliques, PartRetraiteSeuleEtat,
  CotisationsDesCultes, FichesDatees, ForfaitsVerses, SalairesForfaitaires, TauxVerses, ValeursPoint,
} from "./regimes.js";
import { CotisationsDeTiers, REGIME_DU_TAUX } from "./cotisations-de-tiers.js";
import { Fiabilite } from "./serie.js";
import { REGIME_DE_MAYOTTE } from "./macro.js";
import { primesSoumises } from "./primes.js";
import {
  assietteDeLExercice, assietteDuCollaborateur, bornesDesPoints, dispenseDeDebut, exerciceDAppel, forfaitDeLExercice, exemptionPasseLAge, moisDObligation, partAffiliee, partDeLaCotisationAnnuelle, partDuPlafond, sousLeSeuilDAffiliation, partDeLExercice, secondePartDeRco,
} from "./droit/acquerir.js";
import {
  REGIMES_DES_NAVIGANTS, regleDesAnneesSansVol, salaireDesMois, versementsSansVol,
} from "./droit/navigants.js";

/** Le seul régime dont la contribution employeur est un taux d'équilibre. */
const REGIME_ETAT = "fonction_publique_etat";

/**
 * L'assurance vieillesse individuelle des non-salariés agricoles, comprise dans
 * le taux de leur régime, mais due sur un minimum plus haut que le reste : la
 * ligne de la table des taux versés qui donne son taux et ce minimum.
 */
const AVI_AGRICOLE = { regime: "msa_non_salaries", serie: "msa_non_salaries/avi" };

/**
 * Taux total et taux salarié effectifs d'un revenu annuel sous un barème du
 * régime unique (`bareme_regime_unique`, action 161) : le revenu se découpe en
 * tranches, chacune prélevée à son taux, jusqu'à la borne haute de la dernière
 * qu'il atteint ; les bornes sont en plafonds annuels de la Sécurité sociale.
 * Voir le Python.
 *
 * @returns {[number, number]}
 */
export function tauxDuBareme(bareme, revenu, passAnnuel) {
  if (revenu <= 0.0) {
    return [0.0, 0.0];
  }
  let total = 0.0;
  let salarie = 0.0;
  let basse = 0.0;
  for (const [haute, taux, tauxSalarie] of bareme) {
    const plafond = haute === null ? revenu : Math.min(revenu, haute * passAnnuel);
    const tranche = Math.max(0.0, plafond - basse);
    total += tranche * taux;
    salarie += tranche * tauxSalarie;
    basse = plafond;
    if (haute !== null && revenu <= haute * passAnnuel) {
      break;
    }
  }
  return [total / revenu, salarie / revenu];
}

/**
 * Un barème du régime unique bien formé, ou l'arrêt : une suite de tranches
 * `[haute, taux, tauxSalarie]`, aux bornes croissantes, en plafonds, seule la
 * dernière pouvant n'en avoir pas (`null`), l'assuré n'y payant jamais plus que
 * le taux de sa tranche. Un barème mal formé est une faute de programme, qui
 * doit remonter au lieu de se perdre dans un taux.
 */
function verifierBareme(bareme) {
  const faute = (motif) => new RangeError(
    `bareme_regime_unique mal formé, ${motif} : ${JSON.stringify(bareme)}`);
  const nombre = (valeur) => typeof valeur === "number" && Number.isFinite(valeur);
  if (!Array.isArray(bareme) || bareme.length === 0) {
    throw faute("sans tranche");
  }
  let basse = 0.0;
  bareme.forEach((tranche, rang) => {
    if (!Array.isArray(tranche) || tranche.length !== 3) {
      throw faute("une tranche porte sa borne et deux taux");
    }
    const [haute, taux, tauxSalarie] = tranche;
    if (!nombre(taux) || !nombre(tauxSalarie) || tauxSalarie < 0.0 || tauxSalarie > taux) {
      throw faute("l'assuré paie de zéro au taux de sa tranche");
    }
    if (haute === null) {
      if (rang !== bareme.length - 1) {
        throw faute("seule la dernière tranche est sans plafond");
      }
      return;
    }
    if (!nombre(haute) || haute <= basse) {
      throw faute("les bornes croissent");
    }
    basse = haute;
  });
}

/** Construit un compte notionnel à partir d'une carrière. */
export class ConstructeurCompte {
  constructor(macro, catalogue, affiliations, indexation, parametres, transition = null) {
    this.macro = macro;
    this.catalogue = catalogue;
    this.affiliations = affiliations;
    this.indexation = indexation;
    this.parametres = parametres;
    // Celle de la proposition (`transition.js`), qui fait attendre le taux
    // unique à une caisse tant qu'elle a des réserves ; sans elle, tous l'ont
    // dès la bascule.
    this.transition = transition;
    this._tauxPivot = new Map();
    this.contributionsPubliques = new ContributionsEmployeurPubliques(macro.paquet);
    // Ce que chaque régime a prélevé, au jour de chaque changement de taux.
    this.tauxVerses = new TauxVerses(macro.paquet);
    // Et les sommes fixes que les professions libérales ont versées.
    this.forfaitsVerses = new ForfaitsVerses(macro.paquet);
    // Et ce qu'un tiers a cotisé pour qui ne travaillait pas.
    this.tiers = new CotisationsDeTiers(macro, affiliations);
    this.classes = new ClassesCotisation(macro.paquet);
    this.grilles = new SalairesForfaitaires(macro.paquet);
    this.cotisationsCultes = new CotisationsDesCultes(macro.paquet);
    // Les fiches dont le compte lit la version de l'année : la seconde part
    // de la cotisation de RCO du chef d'exploitation agricole.
    this.fichesDatees = new FichesDatees(macro.paquet);
    // Les primes que la loi assujettit à la retenue pour pension, et les
    // retenues et contributions supplémentaires de leur statut.
    this.primes = primesSoumises(macro.paquet);
    // Le prix d'achat du point, que la garantie minimale de points de l'Agirc
    // demande.
    this.valeursPoint = new ValeursPoint(macro.paquet);
    this._statutsMilitaires = null;
    this._partsRetraiteSeule = null;
    // Le barème du régime unique est facultatif ; mal formé, il arrête le
    // simulateur.
    if ((parametres.bareme_regime_unique ?? null) !== null) {
      verifierBareme(parametres.bareme_regime_unique);
    }
  }

  // -- taux ------------------------------------------------------------------

  /** Les statuts dont l'État paie la pension au titre des militaires. */
  get statutsMilitaires() {
    if (this._statutsMilitaires === null) {
      this._statutsMilitaires = new Set(
        Object.keys(this.affiliations.categoriesMilitaires));
    }
    return this._statutsMilitaires;
  }

  /**
   * Part du taux de l'État que la Cour rattache à la retraite de l'agent, et
   * l'année qu'elle a mesurée.
   *
   * Le taux « retraite seule » de la population de l'agent, rapporté à ce que
   * valait cette année-là la série dont le taux vient : 44,1 / 78,28 pour un
   * civil, 51,2 / 126,07 pour un militaire sur son propre taux, et 51,2 /
   * 78,28 pour un militaire d'avant 2006, qui reçoit le taux implicite de tout
   * l'État. Voir le Python.
   *
   * @returns {{civil: number, militaire: number, militaireSurTauxCivil: number,
   *   annee: number}}
   */
  get partsRetraiteSeule() {
    if (this._partsRetraiteSeule === null) {
      const table = new PartRetraiteSeuleEtat(this.macro.paquet);
      const civil = this.contributionsPubliques.taux(REGIME_ETAT, table.annee)[0];
      const militaire = this.contributionsPubliques.taux(
        REGIME_ETAT, table.annee, true)[0];
      this._partsRetraiteSeule = {
        civil: table.taux("civils") / civil,
        militaire: table.taux("militaires") / militaire,
        militaireSurTauxCivil: table.taux("militaires") / civil,
        annee: table.annee,
      };
    }
    return this._partsRetraiteSeule;
  }

  /**
   * Taux total salarié + employeur du statut pivot privé, cette année-là, au
   * taux qu'on lui compte (`Affiliations.tranches`).
   * Sert de référence aux régimes dont la fiche ne stocke que la retenue de
   * l'agent. On somme les régimes dont l'assiette commence au premier euro,
   * pour ne pas compter deux fois les tranches hautes.
   */
  tauxPivotPrive(annee) {
    if (this._tauxPivot.has(annee)) {
      return this._tauxPivot.get(annee);
    }
    let total = 0.0;
    for (const code of this.affiliations.regimes(
      this.parametres.statut_pivot_cotisations, annee,
    )) {
      if (!this.catalogue.contient(code)) {
        continue;
      }
      const regime = this.catalogue.obtenir(code);
      if (regime.provisionne(annee)) {
        continue;
      }
      for (const periode of this.affiliations.tranches(
        regime, annee, this.parametres.statut_pivot_cotisations)) {
        const [borneBasse] = periode.bornesAssietteEnPass();
        if (borneBasse > 0) {
          continue;
        }
        total += (this.tauxVerses.de(code, annee)?.total ?? periode.taux_cotisation_retraite)
          + this.tauxVerses.surLaTotalite(code, periode, annee)[0];
      }
    }
    this._tauxPivot.set(annee, total);
    return total;
  }

  /**
   * L'assiette que la garantie minimale de points fait cotiser, et sa
   * fiabilité ; null si la période n'en a pas. La cotisation est le forfait
   * que la caisse publiait chaque année — 872,52 € pour 2018, soit 72,71 € par
   * mois —, proratisé sur la présence et la quotité, celle du temps partiel ou
   * la part du plafond que laissent d'autres employeurs ; ramenée au taux de la
   * tranche B, elle est l'assiette qui la prélève. Voir compte.py.
   * @returns {[number, number]|null}
   */
  _assietteGarantie(code, periode, annee, part, quotite) {
    if (periode.taux_cotisation_retraite <= 0) {
      return null;
    }
    const garantie = this.valeursPoint.garantie(
      periode.points_de || code, periode, annee, part, quotite);
    if (garantie === null) {
      return null;
    }
    const [cotisation, fiabilite] = garantie;
    return [cotisation / periode.taux_cotisation_retraite, fiabilite];
  }

  /**
   * Montant du palier où tombe ce revenu, `null` hors de cette forme.
   *
   * La grille est celle du millésime publié ; pour les autres exercices elle
   * est ramenée par le RAPPORT DES PLAFONDS, bornes et montants ensemble —
   * n'indexer que les montants ferait glisser tout le monde d'une classe à
   * chaque revalorisation. Le plafond et non les prix, parce que la grille est
   * écrite en plafonds : rapportées à celui de 2022, les sept bornes de la
   * Cipav valent 0,65, 1,2, 1,4, 1,6, 2, 2,5 et 3 plafonds.
   * @returns {[number, number]|null} montant et fiabilité.
   */
  _cotisationParClasses(code, periode, revenu, annee, carriere, affiliation) {
    if (!periode.cotisation_par_classes) {
      return null;
    }
    const millesime = this.classes.anneeGrille(code, annee);
    if (millesime === null) {
      return null;
    }
    const reference = this.macro.plafond_securite_sociale.valeur(millesime);
    if (reference <= 0) {
      return null;
    }
    // Le revenu de l'année que le texte désigne, et la classe du début
    // d'activité : `ClassesCotisation.revenuRetenu`.
    const [revenuClasse, rang] = this.classes.revenuRetenu(
      code, annee, revenu, carriere, affiliation);
    const parClasse = this.classes.cotisation(
      code, annee, revenuClasse,
      this.macro.plafond_securite_sociale.valeur(annee) / reference, rang,
    );
    // Les 115 % du notaire assermenté depuis 2014 : `ClassesCotisation.majoration`.
    return parClasse === null ? null : [
      parClasse[0] * this.classes.majoration(code, annee, carriere, affiliation),
      parClasse[1],
    ];
  }

  /**
   * Ce que l'assurance vieillesse individuelle d'un non-salarié agricole ajoute
   * à `assiette`, celle du reste de sa cotisation : son taux, sur ce qui manque
   * à cette assiette pour atteindre son minimum à elle, 800 SMIC horaires.
   */
  _aviAgricole(code, annee, assiette, part) {
    const avi = code === AVI_AGRICOLE.regime
      ? this.tauxVerses.de(AVI_AGRICOLE.serie, annee) : null;
    return avi === null || avi.assure === null ? 0.0 : avi.assure
      * Math.max(0.0, avi.assietteSmic * this._smicHoraire(annee) * part - assiette);
  }

  /**
   * Le salaire minimum horaire au 1er janvier. Les années où sa série ne
   * commence pas encore, celui que donne le SMIG de l'année, pour cinquante-deux
   * semaines de quarante heures.
   */
  _smicHoraire(annee) {
    const { smic_horaire: horaire } = this.macro;
    return annee < horaire.premiereAnnee
      ? this.macro.smicAnnuel(annee) / (52 * 40) : horaire.valeur(annee);
  }

  /**
   * Taux à porter au compte, sa part employeur, d'où elle vient et ce qu'elle
   * vaut : ceux que la table des taux versés donne à l'année, ceux de la fiche
   * où elle se tait.
   *
   * @returns {[number, number, string, number]} taux, part employeur, origine,
   *   fiabilité.
   */
  tauxEffectif(regime, periode, annee, sansEmployeur = false,
    partSalarialeSeule = false, militaire = false, affiliation = null) {
    const part = this.parametres.part_cotisation;
    const taux = periode.taux_cotisation_retraite;
    const lus = this.tauxVerses.de(regime, annee, affiliation);
    const fiabilite = lus === null ? Fiabilite.CERTIFIEE : lus.fiabilite;
    const total = lus === null ? null : lus.total;

    if (sansEmployeur) {
      // Un non-salarié paie tout : la répartition de la fiche est celle d'un
      // salarié du même régime, elle ne le concerne pas. Au régime général,
      // il paie aussi son barème à lui (D. 633-3).
      return [total ?? periode.tauxDuCotisant(true)[0], 0.0, "", fiabilite];
    }

    const retenue = lus?.assure ?? periode.tauxCotisationSalarie;
    if (partSalarialeSeule) {
      // Un auteur paie la part du salarié, et personne l'autre : le compte
      // porte cette part sous TOUTES les conventions, parce qu'elle est tout
      // ce qui a été versé.
      return [retenue, 0.0, "", fiabilite];
    }

    if (part === PartCotisation.SALARIALE) {
      return [retenue, 0.0, "", fiabilite];
    }

    if (periode.perimetre_taux !== "agent_seul") {
      // Le privé : la fiche porte le total, et sa part salariale dit combien
      // l'employeur y met.
      return total === null
        ? [taux, taux - periode.tauxCotisationSalarie, "", fiabilite]
        : [total, lus.employeur, "", fiabilite];
    }

    if (part === PartCotisation.TOTALE) {
      // La contribution de l'employeur que la table donne au jour près, ou
      // qu'aucune série n'a : l'armateur, l'étude de notaire.
      if (lus !== null && lus.employeur !== null) {
        return [retenue + lus.employeur, lus.employeur, "appelee", fiabilite];
      }
      // Pour un militaire de l'État, le taux propre aux militaires.
      const contribution = this.contributionsPubliques.taux(regime, annee, militaire);
      if (contribution !== null) {
        if (regime === REGIME_ETAT
            && this.parametres.contribution_etat === ContributionEtat.RETRAITE_SEULE) {
          // Ce que l'État a versé paie aussi ce qui n'est pas la retraite de
          // l'agent : n'en porter que la part que la Cour lui rattache.
          // Mesurée pour une année, supposée ailleurs, et prise sur la série
          // dont le taux vient.
          const parts = this.partsRetraiteSeule;
          let proportion = parts.civil;
          if (militaire) {
            proportion = contribution[3] ? parts.militaire : parts.militaireSurTauxCivil;
          }
          const employeur = contribution[0] * proportion;
          return [retenue + employeur, employeur, "retraite_seule",
            Math.min(fiabilite, contribution[2], annee === parts.annee
              ? Fiabilite.HAUTE : Fiabilite.ESTIMEE)];
        }
        return [retenue + contribution[0], contribution[0], contribution[1],
          Math.min(fiabilite, contribution[2])];
      }
      // Aucune série : on retombe sur l'effort total d'un salarié du privé de
      // la même année, et l'écart avec la retenue est une ESTIMATION de la part
      // employeur, pas une somme retrouvée.
      const pivot = this.tauxPivotPrive(annee);
      if (pivot <= retenue) {
        return [retenue, 0.0, "repli", Fiabilite.ESTIMEE];
      }
      return [pivot, pivot - retenue, "repli", Fiabilite.ESTIMEE];
    }

    // TOTALE_ALIGNEE : l'ancienne convention, conservée comme contrefactuel.
    const pivot = this.tauxPivotPrive(annee);
    if (pivot > 0) {
      return [pivot, 0.0, "", Fiabilite.CERTIFIEE];
    }
    return [taux, 0.0, "", Fiabilite.CERTIFIEE];
  }

  /**
   * Un employeur verse-t-il quelque chose pour cet assuré, cette année-là ?
   *
   * Non pour un artisan, un commerçant, un libéral, un exploitant agricole :
   * ils cotisent seuls. Oui pour un salarié, dont la fiche porte une part
   * salariale inférieure à un, et pour un agent public, dont la fiche s'arrête
   * à sa retenue.
   */
  aUnEmployeur(ligne, annee) {
    if (this.affiliations.sansEmployeur(ligne.affiliation)) {
      return false;
    }
    for (const code of this.affiliations.regimes(ligne.affiliation, annee)) {
      if (!this.catalogue.contient(code)) {
        continue;
      }
      const regime = this.catalogue.obtenir(code);
      if (regime.provisionne(annee)) {
        continue;
      }
      for (const periode of regime.deLAnnee(annee)) {
        if (periode.perimetre_taux === "agent_seul") {
          return true;
        }
        if (periode.part_salariale < 1.0) {
          return true;
        }
      }
    }
    return false;
  }

  /**
   * Taux du régime unique, après la bascule — et ce que l'employeur y met.
   *
   * Il n'y a plus, après la bascule, ni fonction publique ni régimes spéciaux :
   * un seul régime, au taux du statut pivot privé, dont il hérite la
   * répartition salarié/employeur. Une exception : un assuré qui n'avait pas
   * d'employeur n'en gagne pas un en changeant de régime. Sous le barème d'une
   * étude (`bareme_regime_unique`, action 161), les deux taux sont ceux de ses
   * tranches, sur le revenu de l'année ramené à douze mois (`tauxDuBareme`),
   * `annuel`.
   *
   * @returns {[number, number, string, number]} taux, part employeur, origine,
   *   fiabilité.
   */
  tauxUnifie(ligne, annee, regimeFusionne,
    annuel = ligne.revenu / Math.max(ligne.fraction_annee, 1e-9)) {
    // Un taux d'acquisition commun s'applique ici qu'il ait couvert toute la
    // carrière (TAUX_UNIFORME) ou qu'il ne commence qu'à la bascule
    // (TAUX_HISTORIQUES_PUIS_UNIFORME, le scénario 6).
    if (this.parametres.source_cotisations !== SourceCotisations.TAUX_HISTORIQUES) {
      return [this.parametres.taux_cotisation_uniforme, 0.0, "", Fiabilite.CERTIFIEE];
    }
    const bareme = this.parametres.bareme_regime_unique ?? null;
    let [unifie, salarie] = bareme === null
      ? [regimeFusionne.taux_cotisation_retraite, regimeFusionne.taux_cotisation_salarie]
      : tauxDuBareme(bareme, annuel, this.macro.plafond_securite_sociale.valeur(annee));
    if (!this.aUnEmployeur(ligne, annee)) {
      salarie = unifie;
    }

    if (this.parametres.part_cotisation === PartCotisation.SALARIALE
        || this.affiliations.partSalarialeSeule(ligne.affiliation)) {
      // Même exception, dans l'autre sens : un auteur qui ne payait que la
      // part du salarié n'en gagne pas un employeur non plus.
      return [salarie, 0.0, "", Fiabilite.CERTIFIEE];
    }
    return [unifie, unifie - salarie, "", Fiabilite.CERTIFIEE];
  }

  // -- assiette --------------------------------------------------------------

  /** Part du revenu comprise entre deux bornes exprimées en plafonds. */
  /**
   * Part du revenu comprise entre deux bornes, exprimées EN EUROS.
   *
   * Le plafond global du modèle, lui, reste en plafonds de la Sécurité sociale :
   * c'est un paramètre de simulation, pas une règle de régime.
   */
  _assiette(revenu, annee, plancher, plafondPeriode, fraction = 1.0) {
    // ``fraction`` proratise le plafond sur les mois réellement travaillés :
    // l'article R. 242-2 le calcule par mois, et une demi-année de travail
    // n'ouvre qu'un demi-plafond.
    const pass = this.macro.plafond_securite_sociale.valeur(annee) * fraction;
    const plafondGlobal = this.parametres.plafond_assiette_en_pass;
    let plafond;
    if (plafondPeriode === null) {
      plafond = plafondGlobal === null ? revenu : plafondGlobal * pass;
    } else {
      plafond = plafondPeriode;
      if (plafondGlobal !== null) {
        plafond = Math.min(plafond, plafondGlobal * pass);
      }
    }
    return Math.max(0.0, Math.min(revenu, plafond) - plancher);
  }

  /**
   * Bornes d'assiette d'une période, ramenées aux mois travaillés.
   *
   * Les deux formes s'y plient : celles exprimées en plafonds de la Sécurité
   * sociale, et celles que la fiche fixe en euros — les unes comme les autres
   * sont des bornes ANNUELLES, et une année incomplète ne les atteint qu'à
   * proportion.
   *
   * `mahorais` : le plafond est celui de la caisse de Mayotte, et non celui
   * de la Sécurité sociale. L'indépendant de Mayotte cotise « dans la limite
   * du plafond prévu au deuxième alinéa du I de l'article 28-1 » de
   * l'ordonnance n° 96-1122 (article 28-2, depuis 2012 ; décret n° 2011-2085,
   * article 4-2, depuis 2019), le plafond « créé à Mayotte » (action 177) ;
   * le salarié aussi, sous le plafond de l'article 19, II, de l'ordonnance
   * n° 2002-411 (décret n° 2003-589, article 21), puis du même article 28-2.
   */
  _bornesProratisees(periode, annee, fraction, mahorais = false) {
    const [basse, haute] = periode.bornesAssietteEnEuros(
      this.macro.plafondDeCotisations(annee, mahorais), annee,
    );
    if (fraction >= 1.0) {
      return [basse, haute];
    }
    return [basse * fraction, haute === null ? null : haute * fraction];
  }

  /**
   * Réunion d'intervalles d'assiette, sans recouvrement.
   *
   * Un taux d'acquisition commun s'applique une fois à la rémunération, et non
   * une fois par régime : les régimes qui découpent la même tranche doivent se
   * réunir, pas s'ajouter. ``null`` en borne haute vaut « sans plafond de
   * régime » — le plafond global du modèle s'applique ensuite.
   */
  static fusionner(bornes) {
    const ordonnees = [...bornes].sort((a, b) => (
      a[0] - b[0]
      || (a[1] === null ? 1 : 0) - (b[1] === null ? 1 : 0)
      || (a[1] ?? 0) - (b[1] ?? 0)
    ));
    const fusionnees = [];
    for (const [basse, haute] of ordonnees) {
      if (fusionnees.length === 0) {
        fusionnees.push([basse, haute]);
        continue;
      }
      const [precedenteBasse, precedenteHaute] = fusionnees[fusionnees.length - 1];
      if (precedenteHaute !== null && basse > precedenteHaute) {
        fusionnees.push([basse, haute]);
      } else if (precedenteHaute === null || haute === null) {
        fusionnees[fusionnees.length - 1] = [precedenteBasse, null];
      } else {
        fusionnees[fusionnees.length - 1] = [
          precedenteBasse, Math.max(precedenteHaute, haute),
        ];
      }
    }
    return fusionnees;
  }

  /**
   * La part de la rémunération qu'un GROUPE d'assiettes découpe, pour le seul
   * taux uniforme. Le plafond des primes du RAFP n'y a pas cours : c'est une
   * règle du RAFP, et un taux unique porte sur toute la rémunération. Le
   * groupe des primes ne s'y forme que si `isoler_capitalisation` vaut faux ;
   * sinon le RAFP garde son taux, son plafond et son compartiment.
   */
  _baseSelonAssiette(assiette, baseLigne, partPrimes) {
    if (assiette === "primes_uniquement") {
      return baseLigne * partPrimes;
    }
    if (assiette === "hors_primes") {
      return baseLigne * (1.0 - partPrimes);
    }
    return baseLigne;
  }

  // -- cotisation d'une année ------------------------------------------------

  /**
   * Les cotisations de l'année, TOUTES ACTIVITÉS RÉUNIES. Deux activités
   * cumulées cotisent chacune à son régime, sur son revenu et sous ses propres
   * bornes, et le compte porte ce qui a été versé : la somme des deux. Une
   * année d'une seule activité est cette activité.
   */
  cotisationAnnuelle(carriere, annee, regimeFusionne = null) {
    const lignes = carriere.lignesDe(annee);
    if (lignes.length <= 1) {
      return this._ligneEtSonTiers(
        carriere, lignes.length ? lignes[0] : null, annee, regimeFusionne,
      );
    }
    const details = lignes.map(
      (ligne) => this._ligneEtSonTiers(carriere, ligne, annee, regimeFusionne),
    );
    const somme = (cle) => details.reduce((total, d) => total + d[cle], 0);
    const revenu = somme("revenu");
    const cotisation = somme("cotisation");
    const origines = details.map((d) => d.origine_part_employeur).filter(Boolean);
    const parRegime = new Map();
    for (const d of details) {
      for (const [code, montant] of d.par_regime) {
        parRegime.set(code, (parRegime.get(code) ?? 0.0) + montant);
      }
    }
    return {
      annee,
      revenu,
      assiette_retenue: somme("assiette_retenue"),
      cotisation,
      regimes: [...new Set(details.flatMap((d) => d.regimes))],
      taux_effectif: revenu ? cotisation / revenu : 0.0,
      hors_repartition: somme("hors_repartition"),
      fiabilite: Math.min(...details.map((d) => d.fiabilite)),
      nulle: cotisation <= 0,
      origine_part_employeur: origines.includes("repli")
        ? "repli" : (origines[0] ?? ""),
      part_employeur: somme("part_employeur"),
      par_regime: [...parRegime],
      assiette_unique: somme("assiette_unique"),
      verse_par_un_tiers: somme("verse_par_un_tiers"),
    };
  }

  /** Les cotisations d'une ligne de l'année, et ce qu'un tiers a versé à la retraite de
   *  base pour elle (`verse_par_un_tiers`, compris dans la cotisation). */
  _ligneEtSonTiers(carriere, ligne, annee, regimeFusionne) {
    const detail = this._cotisationLigne(carriere, ligne, annee, regimeFusionne);
    const tiers = this._versementDeTiers(carriere, ligne, annee, regimeFusionne);
    if (tiers === null) return { ...detail, verse_par_un_tiers: 0.0 };
    const cotisation = detail.cotisation + tiers.cotisation;
    const parRegime = new Map(detail.par_regime);
    parRegime.set(tiers.regime, (parRegime.get(tiers.regime) ?? 0.0) + tiers.cotisation);
    return {
      ...detail,
      assiette_retenue: detail.assiette_retenue + tiers.assiette,
      cotisation,
      regimes: [...new Set([...detail.regimes, tiers.regime])],
      taux_effectif: detail.revenu ? cotisation / detail.revenu : 0.0,
      fiabilite: Math.min(detail.fiabilite, tiers.fiabilite),
      nulle: cotisation <= 0,
      part_employeur: detail.part_employeur + tiers.partEmployeur,
      par_regime: [...parRegime],
      verse_par_un_tiers: tiers.cotisation,
    };
  }

  /**
   * Ce qu'un tiers a cotisé à la retraite de base pour une année sans travail
   * (`CotisationsDeTiers`), au taux du régime général, l'assuré et l'employeur réunis ; la
   * part de l'assuré dans ce taux sous `salariale`, le taux unique une fois le régime qui
   * reçoit la cotisation fondu dans le régime unique. `null` où personne n'a cotisé.
   */
  _versementDeTiers(carriere, ligne, annee, regimeFusionne) {
    const lue = this.tiers.assiette(carriere, ligne);
    if (lue === null) return null;
    const { montant: assiette, regime } = lue;
    let cotisation = 0.0;
    let partEmployeur = 0.0;
    let fiabilite = lue.fiabilite ?? Fiabilite.CERTIFIEE;
    if (regimeFusionne !== null && annee >= regimeFusionne.annee_bascule
        && (this.transition?.tousEntres([regime], annee) ?? true)) {
      const [taux, tauxEmployeur] = this.tauxUnifie(ligne, annee, regimeFusionne, assiette);
      return { assiette, regime: "regime_unifie", cotisation: assiette * taux,
        partEmployeur: assiette * tauxEmployeur,
        fiabilite: Math.min(fiabilite, regimeFusionne.fiabilite) };
    }
    const salariale = this.parametres.part_cotisation === PartCotisation.SALARIALE;
    for (const periode of this.catalogue.obtenir(REGIME_DU_TAUX).deLAnnee(annee)) {
      const [taux, tauxEmployeur, , fiable] = this.tauxEffectif(REGIME_DU_TAUX, periode, annee);
      const [totalite, part] = this.tauxVerses.surLaTotalite(REGIME_DU_TAUX, periode, annee);
      cotisation += assiette * (taux + (salariale ? totalite * part : totalite));
      partEmployeur += assiette * (tauxEmployeur + (salariale ? 0.0 : totalite * (1.0 - part)));
      fiabilite = Math.min(fiabilite, fiable);
    }
    return { assiette, regime, cotisation, partEmployeur, fiabilite };
  }

  /**
   * Cette activité est-elle au régime unique cette année-là ? Le régime
   * fusionné réunit ceux qui cotisent : un statut qu'aucun régime n'affilie,
   * « sans activité », n'y est pas. Sous la transition de la proposition, il
   * faut en plus que tous les régimes de l'année, ceux de sa date d'entrée dans
   * le statut, soient entrés au compte : jusque-là, chacun garde sa cotisation
   * (décisions 40 et 154).
   */
  _auRegimeUnique(carriere, ligne, annee) {
    const { affiliations, transition } = this;
    if (affiliations.regimes(ligne.affiliation, annee).length === 0) return false;
    return transition === null || transition.tousEntres(affiliations.regimes(ligne.affiliation,
      annee, affiliations.dateEntree(carriere, ligne.affiliation, annee)), annee);
  }

  /** Les cotisations d'UNE activité de l'année. */
  _cotisationLigne(carriere, ligne, annee, regimeFusionne) {
    // Une année non travaillée ne porte au compte que ce qu'un tiers a VERSÉ
    // pour elle : les cotisations que l'Unédic paie pendant un chômage
    // indemnisé, et, à la caisse des navigants, celles de l'employeur du malade.
    // Les points gratuits de la maladie n'y entrent pas.
    const sansVol = ligne === null || ligne.cotise ? null
      : versementsSansVol(this, carriere, ligne, regleDesAnneesSansVol(this));
    if (sansVol !== null) {
      return this._cotisationSansVol(carriere, ligne, annee, sansVol,
        regimeFusionne !== null && annee >= regimeFusionne.annee_bascule
          && (this.transition?.tousEntres(REGIMES_DES_NAVIGANTS, annee) ?? true)
          ? regimeFusionne : null);
    }
    if (ligne === null
        || (!ligne.cotise && ligne.familles_financees.length === 0)) {
      return {
        annee, revenu: 0.0, assiette_retenue: 0.0, cotisation: 0.0,
        regimes: [], taux_effectif: 0.0, hors_repartition: 0.0,
        fiabilite: Fiabilite.CERTIFIEE, nulle: true, origine_part_employeur: "",
        part_employeur: 0.0, par_regime: [], assiette_unique: 0.0,
      };
    }

    // Après la bascule, un seul régime : le régime fusionné, pour ce que
    // l'assuré et son employeur versent. Une année indemnisée passe par la
    // branche des régimes, où l'Unédic verse ce qu'elle versait avant la
    // bascule : voir compte.py. Y passent aussi le statut sans régime, qui n'y
    // verse rien, et celui dont une caisse reste à part (`_auRegimeUnique`).
    const unifie = regimeFusionne !== null && annee >= regimeFusionne.annee_bascule
      && ligne.cotise && this._auRegimeUnique(carriere, ligne, annee);

    // Aux deux bords de la carrière, l'année n'est pas pleine : le revenu ne
    // porte que les mois travaillés, et les plafonds se proratisent sur les
    // mêmes mois. L'année du départ est en outre tronquée au point de départ,
    // y compris quand la ligne, elle, déclare douze mois. Sauf ce que
    // l'exploitant agricole verse aux régimes, pour l'année civile, dans sa
    // situation du 1er janvier (L. 731-10-1 du code rural) : voir compte.py.
    const partDeLaLigne = unifie ? carriere.partRetenueLigne(ligne) : carriere.partCotiseeLigne(ligne);
    if (partDeLaLigne <= 0) {
      return {
        annee, revenu: 0.0, assiette_retenue: 0.0, cotisation: 0.0,
        regimes: [], taux_effectif: 0.0, hors_repartition: 0.0,
        fiabilite: Fiabilite.CERTIFIEE, nulle: true, origine_part_employeur: "",
        part_employeur: 0.0, par_regime: [], assiette_unique: 0.0,
      };
    }

    // Pendant une période indemnisée, l'assiette est le salaire d'AVANT
    // l'interruption : c'est sur lui que l'Unédic verse ses cotisations.
    let baseLigne = ligne.cotise ? ligne.revenu : ligne.revenu_reference;
    if (partDeLaLigne !== ligne.fraction_annee && ligne.fraction_annee > 0) {
      // La ligne déclare plus de mois que le départ n'en laisse : on ne porte
      // au compte que ceux qui l'ont précédé. L'année entière de l'exploitant
      // porte le revenu de ses mois à douze.
      baseLigne *= partDeLaLigne / ligne.fraction_annee;
    }

    if (unifie) {
      const assiette = this._assiette(baseLigne, annee, 0.0, null, partDeLaLigne);
      const [taux, tauxEmployeur, origine, fiabiliteTaux] = this.tauxUnifie(
        ligne, annee, regimeFusionne,
      );
      const cotisation = assiette * taux;
      return {
        annee, revenu: baseLigne, assiette_retenue: assiette, cotisation,
        regimes: ["regime_unifie"], taux_effectif: taux, hors_repartition: 0.0,
        fiabilite: origine
          ? Math.min(regimeFusionne.fiabilite, fiabiliteTaux)
          : regimeFusionne.fiabilite,
        nulle: cotisation <= 0,
        origine_part_employeur: origine,
        part_employeur: assiette * tauxEmployeur,
        par_regime: cotisation > 0 ? [["regime_unifie", cotisation]] : [],
        // Ce que le taux unique a prélevé, et que les 5 % capitalisés
        // prélèvent avec lui (`ScenarioNotionnel._pilierCapitalise`).
        assiette_unique: assiette,
      };
    }

    // Pendant une période indemnisée, seuls les régimes complémentaires que
    // quelqu'un paie encaissent, et sur le salaire d'avant l'interruption.
    const famillesAdmises = ligne.cotise ? null : new Set(ligne.familles_financees);

    // Les services passés ne portent rien au compte : l'Arrco les valide sans
    // cotisation. Voir compte.py.
    // L'entrée qui décide du régime de l'année : celle du retour qu'aucun
    // maintien ne couvre, sous un régime fermé (`Affiliations.dateEntree`).
    const entree = this.affiliations.dateEntree(carriere, ligne.affiliation, annee);
    const [services] = this.affiliations.servicesPasses(ligne.affiliation, annee, entree);
    const codes = this.affiliations.regimes(
      ligne.affiliation, annee, entree,
      ligne.cotise ? ligne.revenu : ligne.revenu_reference,
      this.macro.plafond_securite_sociale.valeur(annee),
    ).filter((code) => !services.has(code));
    const sansEmployeur = this.affiliations.sansEmployeur(ligne.affiliation);
    const partSalarialeSeule = this.affiliations.partSalarialeSeule(ligne.affiliation);
    const militaire = this.statutsMilitaires.has(ligne.affiliation);
    let cotisation = 0.0;
    let assietteTotale = 0.0;
    let horsRepartition = 0.0;
    let fiabilite = Fiabilite.CERTIFIEE;
    const retenus = [];
    const origines = [];
    let partEmployeur = 0.0;
    const parRegime = new Map();

    // Taux d'acquisition commun (``source_cotisations = taux_uniforme``) : un
    // seul taux, prélevé une fois sur la rémunération. Les régimes en
    // répartition n'y servent plus qu'à délimiter l'assiette, qu'on réunit
    // avant de prélever. Le compartiment de capitalisation garde ses taux
    // propres.
    // Une année de chômage n'est portée que pour les mois que chaque régime
    // valide, et porte ce qu'un tiers a versé aux régimes réels, non le taux
    // commun : voir compte.py.
    const chomage = chomageComplementaires(this.macro.paquet);
    // La préretraite du FNE se lit à la date de sa convention : voir compte.py.
    const debut = !ligne.cotise && chomage.motifs[ligne.type_periode] === "fne"
      ? (chomage.debuts(carriere.lignes).get(`${annee}|${ligne.type_periode}`) ?? null)
      : null;
    const nature = ligne.cotise ? null : chomage.nature(ligne.type_periode, annee, debut);
    const plafondFne = nature === "fne" ? chomage.plafondPreretraite(debut) : null;
    if (plafondFne !== null) {
      baseLigne = Math.min(baseLigne, plafondFne * partDeLaLigne
        * this.macro.plafond_securite_sociale.valeur(annee));
    }
    const acquisitionCommune = this.parametres.source_cotisations
      === SourceCotisations.TAUX_UNIFORME && nature === null;
    const intervalles = new Map();
    // Pour une année de chômage, régime par régime : la cotisation d'une année
    // travaillée, garantie comprise, son assiette sans elle, le taux d'appel,
    // l'assiette avec elle.
    const travaillee = new Map();

    for (const code of codes) {
      if (!this.catalogue.contient(code)) {
        continue;
      }
      const regime = this.catalogue.obtenir(code);
      if (famillesAdmises !== null && !famillesAdmises.has(regime.famille)) {
        continue;
      }
      let validee = 1.0;
      if (nature !== null) {
        validee = chomage.assezLong(annee, partDeLaLigne)
          ? chomage.partValidee(code, annee, ligne.affiliation) : 0.0;
        if (validee <= 0) {
          continue;
        }
      }
      fiabilite = Math.min(fiabilite, regime.fiabilite);
      const enRepartition = !(
        regime.provisionne(annee) && this.parametres.isoler_capitalisation
      );
      // Le chômage, aux taux obligatoires, quel que soit celui de l'entreprise :
      // l'Unédic cotise « sur la base du taux [...] des opérations obligatoires ».
      const tranches = nature === null
        ? this.affiliations.tranches(regime, annee, ligne.affiliation)
        : regime.deLAnnee(annee);
      // Un seul plafond pour les employeurs du même mois, comme au scénario 1 :
      // voir `partDuPlafond`.
      const partage = partDuPlafond(this, carriere, code, ligne);
      for (const periode of tranches) {
        // L'ANNÉE DE CESSATION DUE ENTIÈRE, celle où le régime devient
        // obligatoire : voir `partDeLExercice`. Sous le taux commun, ce régime
        // délimite l'assiette de l'année entière.
        const part = acquisitionCommune && (moisDObligation(periode, annee) !== null
            || periode.premiers_trimestres_dispenses)
          ? partDeLaLigne
          : partDeLExercice(periode, carriere, ligne, partDeLaLigne, this, code);
        // LE REVENU APPELÉ L'ANNÉE SUIVANTE : le compte porte la cotisation à
        // l'année du revenu, au plafond, à la classe et au prix du point de
        // l'exercice, et rien de l'année du départ, que la caisse n'appelle
        // pas. Sous le taux commun, le régime ne fait que délimiter l'assiette,
        // et reste. Voir `exerciceDAppel`.
        const appel = acquisitionCommune ? annee : exerciceDAppel(periode, carriere, ligne);
        if (part <= 0 || appel === null) {
          continue;
        }
        // LA DISPENSE DE DÉBUT D'EXERCICE : le compte porte ce qui a été
        // versé, et la cotisation dispensée ne l'est pas. Sous le taux
        // commun, le régime ne fait que délimiter l'assiette, et reste.
        // Voir `dispenseDeDebut`.
        const dispensee = acquisitionCommune ? null
          : dispenseDeDebut(this, periode, carriere, code, ligne);
        // L'EXEMPTION PASSÉ UN ÂGE, de même. Voir `exemptionPasseLAge`.
        if (dispensee === "entiere" || (!acquisitionCommune
            && exemptionPasseLAge(periode, carriere, ligne))) {
          continue;
        }
        // LE SEUIL D'AFFILIATION, de même. Voir `sousLeSeuilDAffiliation`.
        if (!acquisitionCommune && sousLeSeuilDAffiliation(this.macro, this.catalogue,
          this.affiliations, carriere, code, periode, ligne)) {
          continue;
        }
        // L'AFFILIATION À PARTIR D'UN ÂGE : le compte ne porte que les mois
        // cotisés. Sous le taux commun, le régime ne fait que délimiter
        // l'assiette, et reste. Voir `partAffiliee`.
        const affiliee = acquisitionCommune ? 1.0 : partAffiliee(periode, carriere, ligne);
        if (affiliee <= 0) {
          continue;
        }
        // La cotisation annuelle ne suit pas les mois : voir
        // `partDeLaCotisationAnnuelle`.
        const annuelle = acquisitionCommune ? null : partDeLaCotisationAnnuelle(
          this.catalogue, this.affiliations, carriere, code, periode, ligne);
        const [borneBasse, borneHaute] = this._bornesProratisees(
          periode, appel, annuelle ?? part * partage, code === REGIME_DE_MAYOTTE,
        );
        // LES BORNES EN POINTS, comme au scénario 1 : `bornesDesPoints`.
        const [minimum, maximum] = bornesDesPoints(
          this.valeursPoint, this.macro, code, periode, appel);

        // Traitement seul ou primes seules, celles du RAFP dans la limite de
        // 20 % du traitement, sans la prime soumise à retenue :
        // `PeriodeRegime.partDuRevenu`, le découpage même du scénario 1.
        let base = periode.partDuRevenu(
          baseLigne, ligne.part_primes,
          periode.assiette === "primes_uniquement"
            ? this.primes.parts(ligne.affiliation, annee, ligne.part_primes).soumise
            : 0.0);
        // L'ASSIETTE N'EST PAS TOUJOURS LE REVENU : commissions versées par
        // les compagnies pour la CAVAMAC, produits de l'office pour la CPRN.
        // Le facteur les reconstitue AVANT les bornes.
        if (periode.assiette_facteur_revenu !== null
            && periode.assiette_facteur_revenu !== undefined) {
          base *= periode.assiette_facteur_revenu;
        }
        // L'ASSIETTE PAR GRILLE : le marin cotise sur le salaire forfaitaire
        // de sa catégorie, non sur sa rémunération — la catégorie dont le
        // forfait approche le plus le revenu annualisé, proratisé sur les
        // mois retenus comme l'était le revenu.
        if (periode.assiette_grille) {
          const forfaitGrille = this.grilles.forfait(
            periode.assiette_grille, annee, ligne.revenuAnnualise,
            (a) => salaireMoyenAnnuel(this.macro, a),
          );
          if (forfaitGrille !== null) {
            base = forfaitGrille[0] * part;
            fiabilite = Math.min(fiabilite, forfaitGrille[2]);
          }
        }

        if (acquisitionCommune && enRepartition) {
          // Regroupées par ASSIETTE DE DÉPART, et non par régime : c'est la
          // même rémunération qu'on découpe. Les planchers d'assiette propres à
          // un régime ne survivent pas non plus : un taux unique porte sur la
          // rémunération réelle.
          if (this._assiette(base, annee, borneBasse, borneHaute, part) > 0) {
            const groupe = (periode.assiette === "primes_uniquement"
              || periode.assiette === "hors_primes") ? periode.assiette : "total";
            if (!intervalles.has(groupe)) {
              intervalles.set(groupe, []);
            }
            intervalles.get(groupe).push([borneBasse,
              maximum < (borneHaute ?? Infinity) ? maximum : borneHaute]);
            retenus.push(code);
          }
          continue;
        }

        // L'AVANT-DERNIÈRE ANNÉE et LE DÉBUT D'EXERCICE : le compte porte ce
        // qui a été versé, sur l'assiette même que le régime prélève (voir
        // `assietteDeLExercice`) ; sous le taux uniforme, plus haut, le régime
        // ne fait que délimiter l'assiette, comme pour la dispense de début.
        if (ligne.cotise) {
          base = assietteDeLExercice(this.macro, periode, carriere, ligne, base, part,
            this.macro.plafond_securite_sociale.valeur(annee)).base;
        }
        let assiette = this._assiette(base, annee, borneBasse, borneHaute, part);
        // L'assiette d'avant tout minimum, que lit la seconde part de la RCO.
        const assietteSansMinimum = assiette;
        const repere = periode.repereAssiette(
          this.macro.plafond_securite_sociale.valeur(annee),
          this.macro.smicHoraireDuForfait(annee, periode.smic_du_mois),
        ) * part;
        if (periode.assiette_forfaitaire) {
          // Assiette FORFAITAIRE : le régime des cultes cotise sur un
          // forfait égal au SMIC mensuel, quel que soit le revenu —
          // inconditionnel, là où assiette_plancher ne relève que les
          // assiettes trop basses.
          assiette = repere;
        } else if (periode.assiette_plancher && assiette < repere) {
          // Assiette minimale : la complémentaire agricole prélève sur
          // 1 820 SMIC même quand le revenu est en dessous. Ce qui a été
          // prélevé ouvre des droits, ici comme dans le scénario 1.
          assiette = repere;
        }
        if (!periode.assiette_forfaitaire && !dispenseLesComplementaires(
          this.macro.paquet, ligne.dispense_assiette_minimale)) {
          // Assiette minimale en plafonds : celle de la CARPIMKO depuis 2026,
          // comme dans le scénario 1, dont le RSA dispense (L. 613-11).
          assiette = Math.max(assiette, periode.assietteMinimale(
            this.macro.plafond_securite_sociale.valeur(annee)) * part);
        }
        // Le collaborateur et l'aide familial agricoles cotisent sur un
        // forfait, quel que soit leur revenu, et non au plancher du chef
        // (D. 731-123 ; D. 732-155, II) : au régime de base, celui de la table des
        // taux versés, depuis 1952 ; ailleurs, celui du scénario 1.
        const forfaitCollaborateur = this.tauxVerses.de(code, annee, ligne.affiliation)
          ?.assietteSmic ?? assietteDuCollaborateur(code, ligne);
        if (forfaitCollaborateur !== null) {
          assiette = forfaitCollaborateur * this._smicHoraire(annee) * part;
        }
        // LA PART PROPORTIONNELLE DISPENSÉE au début de l'exercice : seul le
        // forfait est versé. Voir `dispenseDeDebut`.
        if (dispensee === "proportionnelle") {
          assiette = 0.0;
        }
        if (assiette < minimum) {
          continue;
        }
        assiette = Math.min(assiette, maximum);
        // LA GARANTIE MINIMALE DE POINTS DE L'AGIRC. De 1989 à 2018, le cadre
        // dont la tranche B n'achetait pas 120 points par an payait une
        // cotisation forfaitaire qui les achetait : 72,71 € par mois en 2018,
        // partagés comme la tranche B. Le compte, qui porte ce qui a été
        // versé, la reçoit par l'assiette qui la prélève ; une année de
        // chômage indemnisé aussi, l'Unédic versant des contributions « au
        // titre de la garantie minimale de points » (protocole du 2 janvier
        // 2004). Voir compte.py.
        let assietteSalaire = assiette;
        const garantie = this._assietteGarantie(
          code, periode, annee, part, Math.min(ligne.quotite, partage));
        if (garantie !== null && garantie[0] > assiette) {
          assiette = garantie[0];
          fiabilite = Math.min(fiabilite, garantie[1]);
        }
        // LA COTISATION FORFAITAIRE. Certains complémentaires libéraux ne
        // sont ni proportionnels ni forfaitaires mais LES DEUX : le régime des
        // chirurgiens-dentistes appelle 3 210,60 € en 2026, qui ouvrent six
        // points, PLUS 11,35 % du revenu. Le forfait est dû quel que soit le
        // revenu et ne s'annule donc pas avec l'assiette.
        // Là où la table des sommes versées dit celle de la profession, c'est elle
        // qui compte : la base des libéraux jusqu'en 2003, l'ASV du médecin.
        let forfait = 0.0;
        const verse = periode === tranches[0]
          ? this.forfaitsVerses.de(code, annee, ligne.affiliation) : null;
        if (verse !== null) {
          fiabilite = Math.min(fiabilite, verse[1]);
        }
        const forfaitDeLAnnee = forfaitDeLExercice(
          this.macro, periode, annee, carriere, ligne, verse?.[0]);
        if (forfaitDeLAnnee !== null) {
          // L'année partielle : le forfait au prorata des mois, sauf là où le
          // régime le veut entier (`forfait_entier_l_annee_partielle` : la
          // CNBF avant 2023, R. 652-19).
          forfait = forfaitDeLAnnee
            * (periode.forfait_entier_l_annee_partielle ? 1.0 : part);
        }
        // L'ASSURANCE VIEILLESSE INDIVIDUELLE des non-salariés agricoles, pour ce
        // que son minimum a de plus que l'assiette du reste : `_aviAgricole`.
        forfait += this._aviAgricole(code, annee, assiette, part);
        // LA COTISATION PAR CLASSES. La Cipav, avant 2023, ne prélevait ni un
        // taux ni un forfait : elle rangeait l'assuré dans un des huit paliers
        // de son barème et appelait le montant du palier. Ni l'assiette ni le
        // taux n'ont alors de rôle — c'est la grille qui décide, sur le revenu
        // ENTIER de l'année, et le montant est proratisé comme un forfait pour
        // une année incomplète.
        const classe = this._cotisationParClasses(
          code, periode, base / partDeLaLigne, appel, carriere, ligne.affiliation);
        if (classe !== null) {
          fiabilite = Math.min(fiabilite, classe[1]);
        } else if (assiette <= 0 && forfait <= 0) {
          continue;
        }

        const [taux, tauxEmployeur, origine, fiabiliteTaux] = this.tauxEffectif(
          code, periode, annee, sansEmployeur, partSalarialeSeule, militaire, ligne.affiliation,
        );
        fiabilite = Math.min(fiabilite, fiabiliteTaux);
        if (origine) {
          origines.push(origine);
        }
        let montant = classe !== null
          ? classe[0] * (annuelle ?? part)
          : assiette * taux + forfait;
        let patronale = assiette * tauxEmployeur;

        // LA SECONDE PART DE LA RCO du chef d'exploitation agricole, depuis
        // 2026 (D. 732-165, I, 2°) : une part sur l'assiette non relevée, au
        // taux qui croît avec elle, que le compte reçoit avec la première.
        // Voir `secondePartDeRco` et compte.py.
        if (classe === null) {
          montant += secondePartDeRco(this.fichesDatees, code, ligne, assietteSansMinimum,
            this.macro.plafond_securite_sociale.valeur(annee) * part);
        }

        // LES COTISATIONS DES CULTES DE 1979 À 1997 : deux montants par
        // assuré, fixés chaque année par arrêté, et non le SMIC aux taux du
        // régime général. Voir compte.py.
        const cultes = periode.assiette_forfaitaire && classe === null
          ? this.cotisationsCultes.montants(annee) : null;
        if (cultes !== null) {
          const [assure, solidarite, fiabiliteCultes] = cultes;
          patronale = tauxEmployeur > 0.0 ? solidarite * part : 0.0;
          montant = assure * part + patronale + forfait;
          fiabilite = Math.min(fiabilite, fiabiliteCultes);
        }

        // LA PART DE L'ASSURANCE MALADIE des prestations complémentaires de
        // vieillesse des professionnels de santé conventionnés : voir
        // compte.py.
        // Le médecin de secteur 2 la paie seul, depuis 1980.
        let priseEnCharge = 0.0;
        if (classe === null
            && this.affiliations.sansPriseEnCharge(ligne.affiliation, annee)) {
          montant += periode.priseEnCharge(forfait, assiette * taux);
        } else if (classe === null && !partSalarialeSeule
            && this.parametres.part_cotisation !== PartCotisation.SALARIALE) {
          priseEnCharge = periode.priseEnCharge(forfait, assiette * taux);
          montant += priseEnCharge;
          patronale += priseEnCharge;
        }

        // LA REMISE FORFAITAIRE que l'assuré déduisait de sa cotisation de
        // février 1991 à août 1995, au prorata de son temps de travail, et sans
        // passer ce qu'il verse.
        if (ligne.cotise && periode === tranches[0]) {
          montant -= Math.min(Math.max(montant - patronale, 0.0),
            this.forfaitsVerses.remise(code, annee, ligne.affiliation)
              * part * Math.min(ligne.quotite, partage));
        }

        // LA COTISATION DÉPLAFONNÉE. Au-dessus du plafond, le régime général
        // prélève encore sur la TOTALITÉ du salaire — 2,42 % en 2025 — et
        // cette part n'ouvre aucun droit : elle finance la solidarité. Le
        // scénario 1 a donc raison de l'ignorer.
        //
        // Un compte notionnel, lui, porte au compte ce qui a été VERSÉ. Chaque
        // euro cotisé doit s'y retrouver, faute de quoi les hauts salaires
        // paraissent perdre plus qu'ils ne perdent.
        // L'artisan et le commerçant, au régime général depuis 2018, versent
        // leur taux propre sur la totalité : 0,60 %, puis 0,72 % depuis 2025.
        // L'exploitant agricole, sur tout son revenu, relevé au même minimum
        // que le reste (D. 731-120, 2°). Le régime des cultes la prélève sur
        // son forfait, et non sur le revenu de l'assuré ; de 1979 à 1997, les
        // arrêtés la comprennent.
        const baseDeplafonnee = periode.assiette_forfaitaire
          ? (cultes !== null ? 0.0 : repere)
          : (periode.assiette_plancher ? Math.max(base, repere) : base);
        const [tauxTotalite, partTotalite] = this.tauxVerses.surLaTotalite(
          code, periode, annee, sansEmployeur, ligne.affiliation);
        const deplafonnee = baseDeplafonnee * tauxTotalite;
        if (deplafonnee > 0) {
          const partAgent = sansEmployeur ? 1.0 : partTotalite;
          montant += this.parametres.part_cotisation === PartCotisation.SALARIALE
            || partSalarialeSeule
            ? deplafonnee * partAgent : deplafonnee;
        }

        // LES RETENUES ET CONTRIBUTIONS SUPPLÉMENTAIRES du policier, de
        // l'aide-soignant et du sapeur-pompier professionnel : voir compte.py.
        let supplementEmployeur = 0.0;
        if (ligne.cotise && classe === null && periode.assiette === "hors_primes") {
          let [supSalarie, supEmployeur] = this.primes.tauxSupplementaires(
            ligne.affiliation, code, annee, ligne.part_primes);
          if (sansEmployeur || partSalarialeSeule
              || this.parametres.part_cotisation !== PartCotisation.TOTALE) {
            supEmployeur = 0.0;
          }
          supplementEmployeur = baseLigne * supEmployeur;
          montant += baseLigne * supSalarie + supplementEmployeur;
        }

        if (validee < 1.0) {
          montant *= validee;
          patronale *= validee;
          assiette *= validee;
          assietteSalaire *= validee;
        }
        if (affiliee < 1.0) {
          montant *= affiliee;
          patronale *= affiliee;
          assiette *= affiliee;
          assietteSalaire *= affiliee;
        }
        if (nature !== null) {
          const achat = this.valeursPoint.achat(periode.points_de || code, annee);
          if (!travaillee.has(code)) {
            travaillee.set(code, [0.0, 0.0, 1.0, 0.0]);
          }
          const cumul = travaillee.get(code);
          cumul[0] += montant;
          cumul[1] += assietteSalaire;
          cumul[3] += assiette;
          if (achat !== null) {
            cumul[2] = achat[1];
          }
        }
        if (!enRepartition) {
          // RAFP, assurances sociales d'avant 1941 : ces droits sont
          // provisionnés, ils ne rejoignent pas le compte notionnel.
          horsRepartition += montant;
        } else {
          cotisation += montant;
          parRegime.set(code, (parRegime.get(code) ?? 0.0) + montant);
          assietteTotale += assiette;
          partEmployeur += patronale + supplementEmployeur;
          if (deplafonnee > 0 && !sansEmployeur && !partSalarialeSeule
              && this.parametres.part_cotisation !== PartCotisation.SALARIALE) {
            // Même règle que pour `tauxEmployeur` ci-dessus : sous
            // `salariale`, le compte ne porte que la part de l'assuré, et la
            // mesure de l'effort patronal est nulle.
            partEmployeur += deplafonnee * (1.0 - partTotalite);
          }
        }
        retenus.push(code);
      }
    }

    // LE FORFAIT DU MICRO-ENTREPRENEUR : le compte porte la part de base et la
    // part complémentaire de son taux global (D. 613-4, D. 613-6), et non le
    // barème sur son revenu abattu. Voir compte.py.
    if (ligne.micro && ligne.cotise && !acquisitionCommune) {
      const forfait = forfaitMicro(this.macro, ligne.micro, annee);
      if (forfait !== null) {
        const [regimes, taux] = forfait;
        regimes.forEach((code, i) => {
          if (parRegime.has(code)) {
            cotisation -= parRegime.get(code);
            parRegime.set(code, baseLigne * taux[i]);
            cotisation += parRegime.get(code);
          }
        });
      }
    }

    if (acquisitionCommune) {
      const tauxCommun = this.parametres.taux_cotisation_uniforme;
      for (const [groupe, bornes] of intervalles) {
        const base = this._baseSelonAssiette(groupe, baseLigne, ligne.part_primes);
        for (const [borneBasse, borneHaute] of ConstructeurCompte.fusionner(bornes)) {
          const assiette = this._assiette(base, annee, borneBasse, borneHaute, partDeLaLigne);
          if (assiette <= 0) {
            continue;
          }
          assietteTotale += assiette;
          cotisation += assiette * tauxCommun;
          parRegime.set("taux_commun",
            (parRegime.get("taux_commun") ?? 0.0) + assiette * tauxCommun);
        }
      }
    }

    if (nature !== null) {
      const versement = this._versementChomage(
        chomage, nature, annee, baseLigne, travaillee, partSalarialeSeule);
      cotisation = versement[0];
      parRegime.clear();
      for (const [code, montant] of versement[1]) {
        parRegime.set(code, montant);
      }
      partEmployeur = versement[2];
    }

    return {
      annee,
      revenu: baseLigne,
      assiette_retenue: assietteTotale,
      cotisation,
      regimes: [...new Set(retenus)],
      taux_effectif: baseLigne ? cotisation / baseLigne : 0.0,
      hors_repartition: horsRepartition,
      fiabilite,
      nulle: cotisation <= 0,
      // Un même agent ne relève que d'un régime en répartition à la fois ; si
      // deux périodes se recouvraient, le repli l'emporte.
      origine_part_employeur: origines.includes("repli")
        ? "repli" : (origines[0] ?? ""),
      part_employeur: partEmployeur,
      // ``cotisation``, régime par régime, dans l'ordre où l'année les
      // rencontre ; ``regime_unifie`` et ``taux_commun`` ne sont pas des
      // régimes : voir compte.py.
      par_regime: [...parRegime].filter(([, montant]) => montant > 0),
      assiette_unique: 0.0,
    };
  }

  /**
   * Ce qu'un tiers a versé à la caisse des navigants pour une année sans vol
   * (`versementsSansVol`) : l'Unédic, à la première tranche — ou, sous
   * `salariale`, la participation de l'allocataire —, l'employeur du malade, aux
   * taux de chaque tranche sur le salaire qu'il maintient. Ce salaire cotise, après
   * la bascule, au régime unique (`unique`) ; l'Unédic verse ce qu'elle versait avant.
   */
  _cotisationSansVol(carriere, ligne, annee, { mois, salaire, cotisation: versee }, unique) {
    const parRegime = new Map();
    const part = mois / MOIS_PAR_AN;
    let revenu = salaire;
    let partEmployeur = 0.0;
    let { fiabilite } = this.catalogue.obtenir(REGIMES_DES_NAVIGANTS[0]);
    if (versee !== undefined) {
      revenu = salaireDesMois(this, carriere, ligne, mois);
      const participation = revenu
        * chomageComplementaires(this.macro.paquet).tauxParticipation(annee);
      const salariale = this.parametres.part_cotisation === PartCotisation.SALARIALE;
      parRegime.set(REGIMES_DES_NAVIGANTS[0], salariale ? participation : versee);
      partEmployeur = salariale ? 0.0 : Math.max(0.0, versee - participation);
    } else if (unique !== null) {
      const [taux, tauxEmployeur] = this.tauxUnifie(ligne, annee, unique, salaire / part);
      const assiette = this._assiette(salaire, annee, 0.0, null, part);
      parRegime.set("regime_unifie", assiette * taux);
      partEmployeur = assiette * tauxEmployeur;
      fiabilite = unique.fiabilite;
    } else {
      for (const code of REGIMES_DES_NAVIGANTS) {
        for (const periode of this.catalogue.obtenir(code).deLAnnee(annee)) {
          const assiette = this._assiette(salaire, annee,
            ...this._bornesProratisees(periode, annee, part), part);
          const [taux, tauxEmployeur] = this.tauxEffectif(code, periode, annee);
          parRegime.set(code, assiette * taux);
          partEmployeur += assiette * tauxEmployeur;
        }
      }
    }
    const cotisation = [...parRegime.values()].reduce((total, montant) => total + montant, 0.0);
    return {
      annee,
      revenu,
      assiette_retenue: salaire,
      cotisation,
      regimes: [...parRegime.keys()],
      taux_effectif: revenu ? cotisation / revenu : 0.0,
      hors_repartition: 0.0,
      fiabilite,
      nulle: cotisation <= 0,
      origine_part_employeur: "",
      part_employeur: partEmployeur,
      par_regime: [...parRegime].filter(([, montant]) => montant > 0),
      assiette_unique: 0.0,
    };
  }

  /**
   * Ce qu'un tiers a versé pour une année de chômage, régime par régime : 60 %
   * de la cotisation d'une année travaillée et 0,8 % de l'assiette pour
   * l'assurance (la participation de l'allocataire aux scénarios 2 et 3),
   * 70 % de la cotisation au taux de la solidarité pour l'État, garantie
   * minimale comprise pour la préretraite du FNE. Voir
   * `_versement_chomage` (compte.py). Rend `[cotisation, parRegime,
   * partEmployeur]`.
   */
  _versementChomage(chomage, nature, annee, baseLigne, travaillee, partSalarialeSeule) {
    const salariale = this.parametres.part_cotisation === PartCotisation.SALARIALE
      || partSalarialeSeule;
    const participation = nature === "assurance"
      ? chomage.tauxParticipation(annee) * baseLigne : 0.0;
    if (salariale) {
      let poids = 0;
      for (const cumul of travaillee.values()) {
        poids += cumul[0];
      }
      if (participation <= 0 || poids <= 0) {
        return [0.0, new Map(), 0.0];
      }
      const parRegime = new Map();
      let total = 0;
      for (const [code, cumul] of travaillee) {
        const part = participation * cumul[0] / poids;
        parRegime.set(code, part);
        total += part;
      }
      return [total, parRegime, 0.0];
    }
    const parRegime = new Map();
    let cotisation = 0;
    for (const [code, [montant, assiette, appel, garantie]] of travaillee) {
      let verse;
      if (nature === "assurance") {
        verse = chomage.assurancePartCotisation * montant
          + chomage.assuranceParticipationReversee * assiette;
      } else {
        const taux = chomage.tauxSolidarite(code, annee, false);
        const base = nature === "fne" ? garantie : assiette;
        verse = chomage.solidariteVersement
          * (taux === null ? montant : base * taux * appel);
      }
      parRegime.set(code, verse);
      cotisation += verse;
    }
    return [cotisation, parRegime, Math.max(0.0, cotisation - participation)];
  }

  // -- accumulation ----------------------------------------------------------

  /**
   * Accumule les cotisations de ``anneeDebut`` à la liquidation.
   *
   * ``anneeDebut`` permet de n'ouvrir le compte qu'à partir d'une date — c'est
   * ce qui distingue le scénario notionnel prospectif (compte ouvert à l'année
   * de bascule) du scénario rétroactif (compte ouvert à l'entrée dans la vie
   * active).
   */
  construire(carriere, anneeLiquidation, anneeDebut = null, regimeFusionne = null) {
    const debut = Math.max(
      anneeDebut !== null ? anneeDebut : carriere.premiereAnnee,
      this.parametres.annee_debut_repartition,
    );
    // L'année de la liquidation est INCLUSE : les mois cotisés avant le point
    // de départ n'allaient nulle part, et partir en décembre revenait à
    // travailler onze mois pour rien. La ligne de cette année-là ne porte que
    // ces mois-là, et la revalorisation de l'année lui est acquise puisque le
    // compte est crédité au 1er janvier.
    const fin = Math.min(anneeLiquidation, carriere.derniereAnnee);

    let capital = 0.0;
    let capitalHors = 0.0;
    const capitalParRegime = new Map();
    const cotisations = [];
    let fiabilite = Fiabilite.CERTIFIEE;

    for (let annee = debut; annee <= fin; annee += 1) {
      const detail = this.cotisationAnnuelle(carriere, annee, regimeFusionne);
      cotisations.push(detail);
      if (detail.nulle && detail.hors_repartition === 0) {
        continue;
      }
      fiabilite = Math.min(fiabilite, detail.fiabilite);
      const coefficient = this.indexation.coefficient(annee, anneeLiquidation);
      capital += detail.cotisation * coefficient;
      capitalHors += detail.hors_repartition * coefficient;
      for (const [code, montant] of detail.par_regime) {
        capitalParRegime.set(code, (capitalParRegime.get(code) ?? 0.0) + montant * coefficient);
      }
    }

    if (cotisations.length > 0) {
      fiabilite = Math.min(fiabilite, this.indexation.fiabiliteSur(debut, anneeLiquidation));
    }

    const cotisationsVersees = cotisations.reduce((total, c) => total + c.cotisation, 0.0);
    // Ce que le scénario 4 doit dire de lui-même : sur combien d'années la
    // contribution employeur réelle a été trouvée, et sur combien il a fallu
    // l'estimer, faute de série.
    const anneesPartEmployeur = {};
    for (const detail of cotisations) {
      if (detail.origine_part_employeur && !detail.nulle) {
        const origine = detail.origine_part_employeur;
        anneesPartEmployeur[origine] = (anneesPartEmployeur[origine] ?? 0) + 1;
      }
    }
    return {
      capital,
      capital_hors_repartition: capitalHors,
      annee_liquidation: anneeLiquidation,
      cotisations,
      fiabilite,
      /** Somme des cotisations en euros courants, sans revalorisation. */
      cotisations_versees: cotisationsVersees,
      /** Ce qu'un tiers en a payé, pour des années sans travail. */
      verse_par_un_tiers: cotisations.reduce(
        (total, c) => total + (c.verse_par_un_tiers ?? 0.0), 0.0,
      ),
      annees_cotisees: cotisations.filter((c) => !c.nulle).length,
      /** Rapport entre capital revalorisé et cotisations versées. */
      rendement_cumule: cotisationsVersees ? capital / cotisationsVersees : 0.0,
      /** Part des cotisations versée par l'employeur public, euros courants. */
      cotisations_employeur: cotisations.reduce(
        (total, c) => total + (c.part_employeur ?? 0.0), 0.0,
      ),
      annees_part_employeur: anneesPartEmployeur,
      /**
       * ``capital`` par origine des cotisations, chaque versement revalorisé
       * comme dans ``capital`` : la pension qu'une origine achète est sa part
       * du capital, divisée par le même coefficient de conversion.
       */
      capital_par_regime: Object.fromEntries(capitalParRegime),
    };
  }
}
