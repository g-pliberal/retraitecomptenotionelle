/**
 * Simulateur : assemble les données, le moteur et les six scénarios.
 *
 * C'est le point d'entrée
 * unique : une instance charge les données une fois et simule ensuite autant de
 * carrières que voulu.
 */

import { Carriere, enFinDAnnee, salaireMoyenAnnuel } from "./carriere.js";
import { ContributionEtat, PARAMETRES_DEFAUT, PartCotisation } from "./config.js";
import { ConstructeurCompte } from "./compte.js";
import { Convertisseur } from "./conversion.js";
import { AgeReference } from "./age-reference.js";
import { DonneesMacro } from "./macro.js";
import { DonneesMortalite } from "./mortalite.js";
import { Indexation } from "./indexation.js";
import { Echeancier } from "./echeancier.js";
import { indemnisationBornee } from "./droit/ouvrir.js";
import { ScenarioActuel } from "./scenario-actuel.js";
import { ScenarioNotionnel } from "./scenario-notionnel.js";
import { Affiliations, CatalogueRegimes } from "./regimes.js";
import { ConstructeurCapitalisation } from "./capitalisation.js";
import { CourbeTauxSansRisque } from "./taux.js";
import { DistributionPensions } from "./distribution.js";
import { PatrimoineMenages } from "./patrimoine.js";
import { VieEnCouple } from "./vie-en-couple.js";
import { EffectifsCotisants, EffectifsRetraites } from "./effectifs.js";
import { fusionner } from "./fusion.js";
import { avecLaPensionMilitaire } from "./pension-militaire.js";
import * as lesTemporaires from "./droit/temporaire.js";
import { BaremePrelevements, remunerationDeLaCarriere } from "./remuneration.js";
import {
  RevalorisationServie, RevalorisationsPensions, minorationsServies, pensionAujourdhui,
} from "./revalorisation.js";
import {
  DonneeInsuffisante, Fiabilite, fiabiliteDepuisTexte, nomFiabilite,
} from "./serie.js";
import { Transition } from "./transition.js";

/** Ce qu'une proposition ajoute au compte, et qu'aucun scénario pur ne porte
 *  (`noyau/calcul_notionnel.py`). */
const AJOUTS = Object.freeze(["garantie", "capitalisation", "age_legal", "transition", "fonds"]);

/**
 * La clé de la proposition que le paquet branche à côté des scénarios purs,
 * `null` s'il n'en porte pas. Le calcul la reconnaît à ce qu'elle ajoute au
 * compte, jamais à son nom : chacun peut brancher la sienne, ou s'en passer
 * (action 200). Il n'en tient qu'une, parce qu'une comparaison n'a qu'une place
 * pour un départ reporté, une garantie servie et une fiche de paie proposée.
 */
function propositionBranchee(calculs) {
  const cles = Object.keys(calculs).filter((cle) => AJOUTS.some((ajout) => calculs[cle][ajout]));
  if (cles.length > 1) {
    throw new Error(`univers ${cles.join(", ")} : le moteur ne branche qu'une seule proposition`);
  }
  return cles[0] ?? null;
}

/**
 * Les scénarios notionnels que le paquet porte, dans l'ordre où ils
 * s'affichent, avec le numéro et le titre sous lesquels le tableau, la page et
 * l'API les citent : chacun est un univers (docs/architecture.md, § 4.8), une
 * pile de couches posée sur le droit réel.
 *
 * Deux paires, puis un sixième : 2 et 3 ne portent au compte que la part
 * SALARIALE de la cotisation, 4 et 5 y ajoutent la couche de la part
 * PATRONALE. À l'intérieur de chaque paire, l'un est rétroactif et l'autre
 * prospectif, par la transition de la bascule. Le 4 se lit contre le 2, le 5
 * contre le 3, et l'écart mesure exactement ce que l'employeur verse. Le 6 se
 * lit contre le 4 : même compte rétroactif, cotisation entière aux taux réels
 * jusqu'à la bascule, puis un taux unique de 18 % pour tous à compter d'elle,
 * et une garantie vieillesse individualisée, financée par l'impôt, par-dessus.
 */
export function scenariosNotionnels(paquet) {
  return paquet.univers.filter((u) => u.calcul !== null).map((u) => [u.id, u.numero, u.nom]);
}

/**
 * Ce que le site fait d'un univers : le calcul que la fabrication en a tiré, car
 * le site ne résout pas les couches (docs/architecture.md, § 13.5). Un paramètre
 * qui se lit dans un autre — le taux unique, dans `taux_cotisation_liberal` —
 * se lit sous les réglages du site. Voir `noyau/calcul_notionnel.py`.
 */
export function calculNotionnel(calcul, parametres) {
  const modifications = {};
  for (const [nom, valeur] of Object.entries(calcul.modifications)) {
    modifications[nom] = valeur !== null && typeof valeur === "object"
      ? parametres[valeur.parametre] : valeur;
  }
  return { ...calcul, modifications, neutralisations: new Set(calcul.neutralisations) };
}

/** Les paramètres que les couches changent, en clé : deux univers qui changent
 *  les mêmes partagent le même compte. */
function cleDesModifications(modifications) {
  return JSON.stringify(Object.entries(modifications)
    .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0)));
}

/** Les six résultats, côte à côte, pour une même carrière. */
export class Comparaison {
  constructor({
    carriere, actuel, notionnels, scenarios,
    regimeFusionne, parametres, coefficientEurosConstants = 1.0,
    dernierRevenuAnnualise = 0.0, remuneration = null, niveauInverse = null,
    aujourdhui = null, coefficientEurosAujourdhui = 1.0,
    carriereLiberal = null, coefficientEurosConstantsLiberal = null,
    dernierRevenuAnnualiseLiberal = null, proposition = null,
  }) {
    this.carriere = carriere;
    this.actuel = actuel;
    //: Les scénarios notionnels, `[clé, numéro, titre]`, dans l'ordre où ils
    //: s'affichent : voir `scenariosNotionnels`. Le résultat de chacun est
    //: sous sa clé.
    this.scenarios = scenarios;
    for (const [cle] of scenarios) {
      this[cle] = notionnels[cle];
    }
    //: Celui qui est une proposition, `null` sans elle : `propositionBranchee`.
    this._proposition = proposition;
    this.regime_fusionne = regimeFusionne;
    this.parametres = parametres;
    //: Coefficient de passage des euros de l'année de liquidation aux euros
    //: constants de ``parametres.annee_euros_constants``.
    this.coefficient_euros_constants = coefficientEurosConstants;
    //: Dernier revenu d'activité, annualisé ET ramené à l'année de
    //: liquidation. Dénominateur du taux de remplacement. Calculé par le
    //: simulateur, qui seul dispose des séries.
    this.dernier_revenu_annualise = dernierRevenuAnnualise;
    //: Ce qu'un actif touche entre la bascule et son départ, sous le droit en
    //: vigueur et, s'il y en a une, sous la proposition. `null` pour qui a déjà
    //: liquidé — il ne cotise plus — et pour tout statut dont `remuneration.js`
    //: ne sait pas écrire la fiche de paie.
    this.remuneration = remuneration;
    //: Renseigné quand la carrière n'a pas été saisie mais DÉDUITE d'une
    //: pension : ce que l'inversion a trouvé, et ce qu'elle a dû écarter. Voir
    //: `niveauPourPension`. `null` partout ailleurs, c'est-à-dire chaque fois
    //: que le revenu est celui qu'on a donné.
    this.niveau_inverse = niveauInverse;
    //: Pour qui a DÉJÀ liquidé — avant l'année courante —, ce que les six
    //: systèmes lui servent aujourd'hui, en euros courants de l'année courante.
    //: `null` pour qui part cette année ou plus tard. Voir `revalorisation.js`.
    this.aujourd_hui = aujourdhui;
    //: Passage des euros de l'année courante aux euros constants de
    //: `parametres.annee_euros_constants`.
    this.coefficient_euros_aujourd_hui = coefficientEurosAujourdhui;
    //: La carrière sur laquelle la PROPOSITION est calculée, quand son âge
    //: légal de 65 ans reporte le départ : la même, poursuivie jusqu'à cet âge
    //: (voir `Simulateur.carriereProposition`). `null` quand le départ n'est
    //: pas reporté.
    this.carriere_liberal = carriereLiberal;
    //: Les deux grandeurs qui dépendent de la DATE du départ, prises à celle
    //: du scénario 6 quand elle est reportée.
    this.coefficient_euros_constants_liberal = coefficientEurosConstantsLiberal;
    this.dernier_revenu_annualise_liberal = dernierRevenuAnnualiseLiberal;
    //: Le journal de l'échéancier du scénario 1 (docs/architecture.md, § 7.4) :
    //: le départ, sa liquidation et ses composantes, l'ASPA du jour et, pour
    //: qui a déjà liquidé, ce que l'échéance en a fait. Il n'entre dans aucune
    //: sortie.
    this.journal = null;
    //: La réversion que le décès déclaré de l'assuré ouvre à son conjoint,
    //: sous le droit en vigueur (docs/architecture.md, § 7.3) : `null` sans
    //: décès ni conjoint déclarés.
    this.reversion = null;
  }

  /** L'âge légal de la proposition reporte-t-il le départ du scénario 6 ? */
  get departReporte() {
    return this.carriere_liberal !== null;
  }

  _reporte(scenario) {
    return scenario === this._proposition && this.departReporte;
  }

  /** La carrière sur laquelle ce scénario est calculé. */
  carriereDe(scenario) {
    return this._reporte(scenario) ? this.carriere_liberal : this.carriere;
  }

  /**
   * Le passage aux euros constants des montants de ce scénario. Chaque montant
   * est en euros courants de SON année de liquidation, et le scénario 6
   * reporté liquide plus tard que les autres.
   */
  coefficientDe(scenario = null) {
    return this._reporte(scenario)
      ? this.coefficient_euros_constants_liberal
      : this.coefficient_euros_constants;
  }

  /**
   * Pension rapportée au dernier revenu d'activité, à la date du départ DU
   * SCÉNARIO : le scénario 6 reporté se rapporte au dernier revenu de la
   * carrière prolongée.
   */
  _taux(pension, scenario = null) {
    const revenu = this._reporte(scenario)
      ? this.dernier_revenu_annualise_liberal
      : this.dernier_revenu_annualise;
    if (pension <= 0 || revenu <= 0) return 0.0;
    return pension / revenu;
  }

  /** Un montant de `scenario` en euros constants — l'étalon si omis. */
  enEurosConstants(montant, scenario = null) {
    return montant * this.coefficientDe(scenario);
  }

  /** Un montant d'aujourd'hui, dans les euros constants de la page. */
  aujourdhuiEnEurosConstants(montant) {
    return montant * this.coefficient_euros_aujourd_hui;
  }

  /**
   * Fiabilité de l'étalon et des deux scénarios de référence. Les scénarios 4
   * à 6 en sont exclus à dessein : ils reposent sur une série employeur qui
   * n'existe pas pour tous les régimes ni sur toutes les années, et les laisser
   * qualifier l'ensemble ferait retomber toute simulation publique à
   * « estimée » alors que les trois premiers ne se sont pas dégradés. La sortie
   * JSON donne celle de chaque scénario, une à une.
   */
  get fiabilite() {
    return Math.min(
      this.actuel.fiabilite,
      this.notionnel_retroactif.fiabilite,
      this.notionnel_prospectif.fiabilite,
    );
  }

  /** Agent, employeur, total — la décomposition du scénario 4. */
  get contributionEmployeur() {
    const compte = this.notionnel_retroactif_employeur.compte;
    const total = compte.cotisations_versees;
    const employeur = compte.cotisations_employeur;
    const annees = compte.annees_part_employeur;
    return {
      total,
      employeur,
      agent: total - employeur,
      part: total ? employeur / total : 0.0,
      annees_par_origine: annees,
      a_un_employeur: employeur > 0,
      concerne_un_regime_public: Object.keys(annees).length > 0,
      annees_trouvees: Object.entries(annees)
        .filter(([origine]) => origine !== "repli")
        .reduce((somme, [, nombre]) => somme + nombre, 0),
      annees_repli: annees.repli ?? 0,
    };
  }

  /**
   * Écart relatif d'un scénario notionnel au système actuel. En euros
   * constants quand le scénario liquide à une autre date que l'étalon.
   */
  variation(scenario) {
    return this._ecart(this[scenario].pension_annuelle, scenario);
  }

  _ecart(montant, scenario) {
    const reference = this.actuel.pension_annuelle;
    if (reference <= 0) {
      return NaN;
    }
    if (!this._reporte(scenario)) {
      return montant / reference - 1.0;
    }
    return this.enEurosConstants(montant, scenario)
      / this.enEurosConstants(reference) - 1.0;
  }

  get tauxRemplacementActuel() {
    return this._taux(this.actuel.pension_annuelle);
  }

  get tauxRemplacementRetroactif() {
    return this._taux(this.notionnel_retroactif.pension_annuelle);
  }

  /** Taux de remplacement de n'importe lequel des scénarios notionnels. */
  tauxRemplacement(scenario) {
    return this._taux(this[scenario].pension_annuelle, scenario);
  }

  // -- avec le pilier capitalisé ---------------------------------------------
  //
  // Ces quatre méthodes ne servent qu'à la PROPOSITION : elle seule porte un
  // pilier capitalisé, et pour tous les autres scénarios elles rendent, au
  // centime près, les valeurs d'au-dessus. Les séparer n'est pas une précaution
  // de style : une pension de répartition et une rente issue d'un capital ne se
  // revalorisent pas de la même façon, ne se transmettent pas de la même façon,
  // et ne sont pas exposées aux mêmes risques.

  /** Ce que le pilier capitalisé sert, en plus de la répartition. */
  renteCapitalisee(scenario) {
    return this[scenario].rente_capitalisation_obligatoire;
  }

  /** La part de cette rente qui vient des cinq points volontaires. */
  renteCapitaliseeVolontaire(scenario) {
    return this[scenario].rente_capitalisation_volontaire;
  }

  /** Répartition et capitalisation réunies. */
  pensionTotale(scenario) {
    return this[scenario].pension_totale;
  }

  /** Écart au système actuel, pilier capitalisé compris. */
  variationTotale(scenario) {
    return this._ecart(this.pensionTotale(scenario), scenario);
  }

  tauxRemplacementTotal(scenario) {
    return this._taux(this.pensionTotale(scenario), scenario);
  }

  /** Forme sérialisable, pour un export ou une comparaison. */
  dictionnaire() {
    const carriere = this.carriere;
    const proposition = this._proposition;
    const ecart = this.notionnel_retroactif.ecart_age;
    const conversion = this.notionnel_retroactif.conversion;
    return {
      assure: {
        identifiant: carriere.identifiant,
        annee_naissance: carriere.annee_naissance,
        mois_naissance: carriere.mois_naissance,
        sexe: carriere.sexe,
        age_liquidation: carriere.age_liquidation,
        annee_liquidation: carriere.anneeLiquidation,
        mois_liquidation: carriere.moisLiquidation,
        annees_cotisees: carriere.anneesCotisees.length,
        trimestres_actuels: carriere.trimestresActuels,
        affiliations: carriere.affiliationsUtilisees(),
      },
      age_reference: {
        age: ecart.age_reference,
        ecart_annees: ecart.ecart,
        anticipe: ecart.anticipe,
      },
      conversion: {
        diviseur: conversion.diviseur,
        esperance_residuelle: conversion.esperance_residuelle,
        table: conversion.table,
      },
      scenarios: {
        actuel: {
          pension_annuelle: this.actuel.pension_annuelle,
          pension_annuelle_euros_constants: this.enEurosConstants(
            this.actuel.pension_annuelle,
          ),
          pension_mensuelle: this.actuel.pension_mensuelle,
          taux_remplacement: this.tauxRemplacementActuel,
          par_regime: this.actuel.pensions_par_regime.map((p) => ({
            regime: p.regime, montant: p.montant, detail: p.detail,
            // La date d'une pension n'est dite que quand les régimes
            // liquident à des dates différentes.
            ...(p.date_effet != null
              ? { date_effet: p.date_effet, montant_a_l_effet: p.montant_a_l_effet } : {}),
          })),
          ...((this.actuel.departs ?? []).length > 0
            ? { departs: this.actuel.departs.map((d) => d.donnees()) } : {}),
          ...((this.actuel.demandes ?? []).length > 0
            ? { demandes: this.actuel.demandes.map((d) => d.donnees()) } : {}),
          ...(this.actuel.retraite_progressive
            ? { retraite_progressive: this.actuel.retraite_progressive.donnees() } : {}),
          ...(this.actuel.cumul ? { cumul: this.actuel.cumul.donnees() } : {}),
          ...(this.actuel.droits_apres_depart
            ? { droits_apres_depart: this.actuel.droits_apres_depart.donnees() } : {}),
          // Les prestations temporaires, hors de la pension annuelle, dites
          // seulement quand il y en a (`droit/temporaire.js`).
          ...((this.actuel.prestations_temporaires ?? []).length > 0
            ? { prestations_temporaires: this.actuel.prestations_temporaires
              .map(lesTemporaires.donnees) } : {}),
          minimum_applique: this.actuel.minimum_applique,
          liquidation_ouverte: this.actuel.liquidation_ouverte,
          motif_ouverture: this.actuel.motif_ouverture,
          age_ouverture_opposable: this.actuel.age_ouverture_opposable,
          total_contributif: this.actuel.total_contributif,
          pension_hors_repartition: this.actuel.pension_hors_repartition,
          avantages_appliques: this.actuel.avantages_appliques.map((a) => ({
            code: a.code, libelle: a.libelle, montant: a.montant, detail: a.detail,
          })),
        },
        ...Object.fromEntries(this.scenarios.map(([cle]) => [
          cle,
          resumeNotionnel(
            this[cle], this.tauxRemplacement(cle), this.variation(cle),
            this.coefficientDe(cle),
          ),
        ])),
      },
      // Le départ de la proposition, qui n'est celui des autres que tant que
      // son âge légal ne le reporte pas.
      ...(proposition === null ? {} : {
        liquidation_liberal: {
          reportee: this.departReporte,
          age_legal: this.parametres.age_legal_liberal,
          age_liquidation: this.carriereDe(proposition).age_liquidation,
          annee_liquidation: this.carriereDe(proposition).anneeLiquidation,
          mois_liquidation: this.carriereDe(proposition).moisLiquidation,
          coefficient_euros_constants: this.coefficientDe(proposition),
        },
      }),
      contribution_employeur: {
        total: this.contributionEmployeur.total,
        employeur: this.contributionEmployeur.employeur,
        agent: this.contributionEmployeur.agent,
        part: this.contributionEmployeur.part,
        annees_par_origine: Object.fromEntries(
          Object.entries(this.contributionEmployeur.annees_par_origine).sort(
            (a, b) => (a[0] < b[0] ? -1 : 1),
          ),
        ),
      },
      unite: {
        euros_constants_de: this.parametres.annee_euros_constants,
        coefficient: this.coefficient_euros_constants,
        scenario_projection: this.parametres.scenario_projection,
        trajectoire_emploi: this.parametres.trajectoire_emploi,
        hypothese_esperance_vie: this.parametres.hypothese_esperance_vie,
      },
      regime_fusionne: {
        annee_bascule: this.regime_fusionne.annee_bascule,
        age_ouverture: this.regime_fusionne.age_ouverture,
        age_taux_plein: this.regime_fusionne.age_taux_plein,
        duree_requise_trimestres: this.regime_fusionne.duree_requise_trimestres,
        taux_cotisation: this.regime_fusionne.taux_cotisation_retraite,
        regimes_fusionnes: [...this.regime_fusionne.regimes_fusionnes],
        origines: { ...this.regime_fusionne.origines },
      },
      aujourd_hui: resumeAujourdhui(this.aujourd_hui),
      // La réversion n'a de clé que déclarée : les sorties d'avant ne
      // changent pas.
      ...(this.reversion !== null ? { reversion: this.reversion.donnees() } : {}),
      fiabilite: nomFiabilite(this.fiabilite),
    };
  }
}

/** La pension d'aujourd'hui, pour la sortie JSON — `null` avant le départ. */
function resumeAujourdhui(aujourdhui) {
  if (aujourdhui === null) return null;
  const actuel = aujourdhui.actuel;
  return {
    annee: aujourdhui.annee,
    actuel: {
      pension_annuelle: actuel.pension_annuelle,
      pension_hors_repartition: actuel.pension_hors_repartition,
      par_regime: actuel.regimes.map((r) => ({
        regime: r.regime,
        au_depart: r.au_depart,
        coefficient: r.coefficient,
        ...minorationsServies(r),
        aujourd_hui: r.aujourd_hui,
        majoration_exceptionnelle: r.majoration ?? 0.0,
        relevement_des_exploitants: r.relevement ?? 0.0,
        regle: r.regle,
        fiabilite: nomFiabilite(r.fiabilite),
      })),
      majoration_enfants: actuel.majoration_enfants,
      coefficient_majoration: actuel.coefficient_majoration,
      ...(actuel.majoration_commencee
        ? { majoration_commencee: actuel.majoration_commencee } : {}),
      minimum_vieillesse: actuel.minimum_vieillesse,
      mensuel_decembre_2019: actuel.mensuel_decembre_2019,
      fiabilite: nomFiabilite(actuel.fiabilite),
    },
    notionnels: { ...aujourdhui.notionnels },
    coefficients_notionnels: { ...aujourdhui.coefficients_notionnels },
    ...(aujourdhui.garantie_vieillesse === undefined ? {} : {
      garantie_vieillesse: aujourdhui.garantie_vieillesse,
      rente_capitalisee: aujourdhui.rente_capitalisee,
      rente_capitalisee_volontaire: aujourdhui.rente_capitalisee_volontaire,
      ...(aujourdhui.contribution_fonds > 0.0
        ? { contribution_fonds: aujourdhui.contribution_fonds } : {}),
      garantie_ouverte: aujourdhui.garantie_ouverte,
      plancher_garantie: aujourdhui.plancher_garantie,
      ressources_garantie: aujourdhui.ressources_garantie,
    }),
  };
}

function resumeNotionnel(resultat, tauxRemplacementScenario, variation, coefficient = 1.0) {
  return {
    pension_annuelle: resultat.pension_annuelle,
    pension_annuelle_euros_constants: resultat.pension_annuelle * coefficient,
    pension_mensuelle: resultat.pension_mensuelle,
    taux_remplacement: tauxRemplacementScenario,
    variation_vs_actuel: variation,
    capital_notionnel: resultat.capital_notionnel,
    capital_droits_acquis: resultat.capital_droits_acquis,
    // Comme la réversion, elle n'a de clé que servie : voir comparaison.py.
    ...(resultat.pension_deja_servie > 0
      ? { pension_deja_servie: resultat.pension_deja_servie } : {}),
    droits_acquis: resultat.droits_acquis === null ? null : {
      pension_figee: resultat.droits_acquis.pension_figee,
      age_conversion: resultat.droits_acquis.age_conversion,
      diviseur: resultat.droits_acquis.diviseur,
      capital_a_la_bascule: resultat.droits_acquis.capital_a_la_bascule,
      coefficient_revalorisation: resultat.droits_acquis.coefficient_revalorisation,
      capital: resultat.droits_acquis.capital,
    },
    cotisations_versees: resultat.compte.cotisations_versees,
    rendement_cumule: resultat.compte.rendement_cumule,
    cotisations_employeur: resultat.compte.cotisations_employeur,
    annees_part_employeur: Object.fromEntries(
      Object.entries(resultat.compte.annees_part_employeur).sort(
        (a, b) => (a[0] < b[0] ? -1 : 1),
      ),
    ),
    // Le capital du COMPTE par origine des cotisations : voir simulateur.py.
    capital_par_regime: Object.fromEntries(
      Object.entries(resultat.compte.capital_par_regime).sort(
        (a, b) => (a[0] < b[0] ? -1 : 1),
      ),
    ),
    rente_capitalisation: resultat.rente_capitalisation_annuelle,
    capitalisation: resultat.capitalisation === undefined
      || resultat.capitalisation === null ? null : {
        annee_ouverture: resultat.capitalisation.annee_ouverture,
        taux_cotisation: resultat.capitalisation.taux_cotisation,
        annees_cotisees: resultat.capitalisation.annees_cotisees,
        versements: resultat.capitalisation.versements,
        interets: resultat.capitalisation.interets,
        frais_preleves: resultat.capitalisation.frais_preleves,
        cout_des_frais: resultat.capitalisation.cout_des_frais,
        capital: resultat.capitalisation.capital,
        capital_hors_frais: resultat.capitalisation.capital_hors_frais,
        diviseur: resultat.capitalisation.conversion.diviseur,
        frais_arrerages: resultat.capitalisation.frais_arrerages,
        frais_encours_rente: resultat.capitalisation.frais_encours_rente,
        facteur_encours_rente: resultat.capitalisation.facteur_encours_rente,
        rente_annuelle: resultat.capitalisation.rente_annuelle,
        rente_mensuelle: resultat.capitalisation.rente_mensuelle,
        taux_cotisation_volontaire:
          resultat.capitalisation.taux_cotisation_volontaire,
        rente_volontaire: resultat.capitalisation.rente_volontaire,
        capital_volontaire: resultat.capitalisation.capital_volontaire,
        taux_rendement_annuel: resultat.capitalisation.taux_rendement_annuel,
        rendement_cumule: resultat.capitalisation.rendement_cumule,
        probabilite_deces_avant_liquidation:
          resultat.capitalisation.probabilite_deces_avant_liquidation,
        esperance_capital_transmis:
          resultat.capitalisation.esperance_capital_transmis,
        fiabilite: nomFiabilite(resultat.capitalisation.fiabilite),
      },
    rente_capitalisation_obligatoire: resultat.rente_capitalisation_obligatoire,
    rente_capitalisation_volontaire: resultat.rente_capitalisation_volontaire,
    ...(resultat.contribution_fonds > 0.0
      ? { contribution_fonds: resultat.contribution_fonds } : {}),
    pension_totale: resultat.pension_totale,
    pension_totale_euros_constants: resultat.pension_totale * coefficient,
    pension_totale_mensuelle: resultat.pension_totale_mensuelle,
    garantie_vieillesse: resultat.garantie_vieillesse === null ? null : {
      situation: resultat.garantie_vieillesse.situation,
      age_atteint: resultat.garantie_vieillesse.age_atteint,
      annee_ouverture: resultat.garantie_vieillesse.annee_ouverture,
      coefficient_prix: resultat.garantie_vieillesse.coefficient_prix,
      base_annuelle: resultat.garantie_vieillesse.base_annuelle,
      isolement_annuel: resultat.garantie_vieillesse.isolement_annuel,
      plancher_annuel: resultat.garantie_vieillesse.plancher_annuel,
      pension_contributive: resultat.garantie_vieillesse.pension_contributive,
      rente_capitalisee: resultat.garantie_vieillesse.rente_capitalisee,
      ressources: resultat.garantie_vieillesse.ressources,
      complement: resultat.garantie_vieillesse.complement,
      differee: resultat.garantie_vieillesse.differee,
    },
    fiabilite: nomFiabilite(resultat.fiabilite),
  };
}

/**
 * Dénominateur du taux de remplacement, à la DATE du départ.
 *
 * Deux corrections y sont faites, chacune pour une raison distincte.
 *
 * L'année du départ est incomplète — six mois de salaire pour qui liquide au
 * 1er juillet —, et la rapporter telle quelle doublait le taux. Le revenu est
 * donc ramené à l'année pleine.
 *
 * Il est ensuite ramené à l'ANNÉE DE LIQUIDATION. Qui part le 1er janvier n'a
 * travaillé aucun mois de cette année-là : sa dernière année cotisée est la
 * précédente, et le taux rapportait alors une pension en euros de l'année du
 * départ à un salaire en euros de l'année d'avant. Deux millésimes pour un seul
 * rapport, et un décrochement de 1,84 point entre un départ en janvier et un
 * départ en février — la marche la plus grosse de toute l'année, alors qu'un
 * mois seulement les sépare. Le salaire est donc avancé jusqu'à l'année du
 * départ par l'indice du salaire moyen, celui-là même dont la carrière est
 * tirée. Il reste une marche de 0,58 point, du même ordre que celles des
 * frontières de trimestre : celle-là mesure un mois de cotisation en moins, et
 * non un changement d'unité.
 */
function dernierRevenuAnnualise(carriere, macro) {
  const derniers = carriere.lignes.filter((ligne) => ligne.remuneree);
  if (derniers.length === 0) return 0.0;
  // Toutes les activités de la dernière année cotisée : c'est le revenu
  // d'activité que la pension remplace, et non celui d'une seule d'entre elles.
  const annee = derniers[derniers.length - 1].annee;
  const revenu = enFinDAnnee(derniers.filter((ligne) => ligne.annee === annee))
    .reduce((total, ligne) => total + ligne.revenuAnnualise, 0);
  const reference = salaireMoyenAnnuel(macro, annee);
  if (reference <= 0) return revenu;
  const facteur = salaireMoyenAnnuel(macro, carriere.anneeLiquidation) / reference;
  return revenu * facteur;
}

/** Façade : charge les données une fois, simule autant de carrières que voulu. */
export class Simulateur {
  constructor(donnees, parametres = PARAMETRES_DEFAUT) {
    const paquet = avecLaPensionMilitaire(donnees);
    this.paquet = paquet;
    this.parametres = parametres;

    this.macro = new DonneesMacro(
      paquet, parametres.scenario_projection, parametres.trajectoire_emploi);
    this.mortalite = new DonneesMortalite(
      paquet, undefined, parametres.hypothese_esperance_vie);
    // Sous les conventions du COR, l'Agirc-Arrco cotise et acquiert ses
    // points au taux moyen des entreprises, comme ses cas types.
    this.catalogue = new CatalogueRegimes(
      paquet, { tauxMoyens: Boolean(parametres.conventions_cor) });
    this.affiliations = new Affiliations(
      paquet, { tauxDesEntreprises: !parametres.conventions_cor });
    // Aucune pension n'en dépend : les effectifs de retraités par caisse ne
    // servent qu'aux AGRÉGATS, où ils disent ce que chaque cas type pèse.
    this.effectifs = new EffectifsRetraites(paquet);
    // Et les cotisants, pour la pondération côté RECETTE.
    this.cotisants = new EffectifsCotisants(paquet);
    // La distribution des pensions : elle seule chiffre un plancher, et ne
    // sert qu'à la garantie vieillesse de la page Coût.
    this.distribution = new DistributionPensions(paquet);
    // Le patrimoine des ménages retraités : ce qu'une succession couvre de
    // l'avance de la garantie, page Coût seulement.
    this.patrimoine = new PatrimoineMenages(paquet);
    // Qui vit en couple après 65 ans : deux avances sur une succession.
    this.vieEnCouple = new VieEnCouple(paquet);
    // Les prélèvements hors retraite : ils n'entrent dans AUCUNE pension. Ils
    // ne servent qu'à la fiche de paie, qui dit ce qu'un actif touche pendant
    // qu'il cotise.
    // La complémentaire santé que la saisie dit, au plafond de l'année courante.
    this.baremePrelevements = new BaremePrelevements(paquet.prelevements_remuneration,
      parametres.mutuelle_mensuelle ?? null,
      this.macro.plafond_securite_sociale.valeur(parametres.annee_courante));

    this.indexation = new Indexation(this.macro, parametres);
    // Ce que le droit a servi aux pensions liquidées, date d'effet par date
    // d'effet : la pension d'aujourd'hui d'un retraité en dépend.
    this.revalorisations = new RevalorisationsPensions(paquet, this.macro);
    this._revalorisationServie = null;
    this.convertisseur = new Convertisseur(
      this.mortalite, parametres, this.macro, this.distribution,
    );
    this.ageReference = new AgeReference(paquet, parametres, this.mortalite);
    this.constructeur = new ConstructeurCompte(
      this.macro, this.catalogue, this.affiliations, this.indexation, parametres,
    );
    this.scenarioActuel = new ScenarioActuel(
      paquet, this.macro, this.catalogue, this.affiliations, parametres,
    );
    // Le pilier de capitalisation obligatoire, et la courbe sans risque qui
    // l'alimente : ils n'entrent que dans la proposition. Son convertisseur est
    // celui du TAUX TECHNIQUE de la rente — nul par défaut, donc le même
    // diviseur que la pension notionnelle, ce qui rend les deux comparables.
    // DEUX courbes, et la séparation est volontaire. `courbeTaux` est celle que
    // la BCE publie, sans retouche : c'est elle que lit le taux d'emprunt de la
    // dette du chiffrage. `courbeTauxPilier` porte le réglage des taux futurs
    // du pilier, et lui seul. Les confondre faisait déplacer par ce réglage le
    // stock de dette de TOUS les systèmes — jusqu'à dix points de PIB sur le
    // système actuel, qui n'a pas de pilier capitalisé. À zéro, le réglage
    // publié, les deux courbes rendent le même taux.
    this.courbeTaux = new CourbeTauxSansRisque(paquet);
    this.courbeTauxPilier = new CourbeTauxSansRisque(
      paquet, parametres.prime_terme_trente_ans,
    );
    this.constructeurCapitalisation = new ConstructeurCapitalisation(
      this.courbeTauxPilier, this.mortalite,
      new Convertisseur(this.mortalite, {
        ...parametres,
        taux_anticipe_conversion: parametres.taux_technique_rente_capitalisation,
      }, this.macro, this.distribution),
      parametres,
    );

    // Les scénarios notionnels, chacun un univers de droit, tels que la
    // fabrication les a résolus (docs/architecture.md, § 4.8 et 13.5).
    // Ils ne diffèrent que par ce qui alimente le compte : mêmes données, même
    // indexation, même liquidation. Chacun se construit donc en dérivant les
    // paramètres, ce qui garantit qu'aucune autre différence ne peut s'y
    // glisser à l'insu du lecteur ; deux univers qui changent les mêmes
    // paramètres partagent le même compte, comme 2 et 3, ou 4 et 5.
    this.scenarios = scenariosNotionnels(paquet);
    this.calculs = Object.fromEntries(paquet.univers.filter((u) => u.calcul !== null)
      .map((u) => [u.id, calculNotionnel(u.calcul, parametres)]));
    this.cleProposition = propositionBranchee(this.calculs);
    // Le sort de chaque caisse sous la proposition, que le paquet ne dit que
    // pour elle : celle qui l'ajoute sans l'y trouver s'arrête ici.
    const sort = paquet.transition_des_pensions_en_cours;
    this.transition = sort || this.calculs[this.cleProposition]?.transition
      ? new Transition(sort, this.catalogue, parametres.annee_bascule) : null;
    this._constructeurs = new Map();
    this._scenarios = new Map();
    this.scenarioNotionnel = this.scenarioDe(this.calculs.notionnel_retroactif);
    // Scénarios 4 et 5 : un seul compte pour les deux, que la couche
    // `part_patronale` dérive. Il est nommé parce qu'il sert deux fois : aux
    // scénarios 4 et 5, et à la page « Coût », qui lui demande ce que le DROIT
    // EN VIGUEUR prélève sur une carrière — le même compte, sans régime
    // fusionné. C'est le dénominateur du rapport de recettes.
    this.constructeurEmployeur = this.constructeurDe(
      this.calculs.notionnel_retroactif_employeur);
    // Sauf sous `retraite_seule`, le défaut : le compte d'un agent de l'État
    // n'y reçoit que la part de son taux que la Cour des comptes rattache à sa
    // retraite, quand l'État verse le taux entier. Le réglage change ce qui est
    // PORTÉ AU COMPTE, non ce qui est PRÉLEVÉ, et le dénominateur du rapport de
    // recettes se calcule sur le taux entier. Voir le Python.
    this.constructeurPrelevement =
      parametres.contribution_etat === ContributionEtat.ENTIERE
        ? this.constructeurEmployeur
        : new ConstructeurCompte(
          this.macro, this.catalogue, this.affiliations, this.indexation,
          {
            ...parametres,
            part_cotisation: PartCotisation.TOTALE,
            contribution_etat: ContributionEtat.ENTIERE,
          },
        );
    this.scenarioEmployeur = this.scenarioDe(this.calculs.notionnel_retroactif_employeur);
    // Scénario 6 : le compte du scénario 4 jusqu'à la bascule — taux réels,
    // salariale et patronale confondues —, puis le taux unique de la
    // proposition dès que la caisse de l'assuré y entre, et le pilier
    // capitalisé par-dessus.
    this.scenarioLiberal = this.cleProposition === null
      ? null : this.scenarioDe(this.calculs[this.cleProposition]);
    this._regimeFusionne = null;
  }

  /**
   * Le compte d'un univers : celui du simulateur, sous les paramètres que ses
   * couches changent.
   */
  constructeurDe(calcul) {
    if (Object.keys(calcul.modifications).length === 0 && !calcul.transition) {
      return this.constructeur;
    }
    const cle = JSON.stringify([cleDesModifications(calcul.modifications),
      Boolean(calcul.transition)]);
    if (!this._constructeurs.has(cle)) {
      this._constructeurs.set(cle, new ConstructeurCompte(
        this.macro, this.catalogue, this.affiliations, this.indexation,
        { ...this.parametres, ...calcul.modifications },
        calcul.transition ? this.transition : null,
      ));
    }
    return this._constructeurs.get(cle);
  }

  /**
   * Le scénario notionnel d'un univers. Le pilier capitalisé n'est construit
   * que pour l'univers qui l'ajoute, et la transition des caisses de même : les
   * autres ne les reçoivent pas, et ne peuvent donc pas les servir par
   * inadvertance.
   */
  scenarioDe(calcul) {
    const cle = JSON.stringify([cleDesModifications(calcul.modifications),
      calcul.capitalisation, Boolean(calcul.transition)]);
    if (!this._scenarios.has(cle)) {
      this._scenarios.set(cle, new ScenarioNotionnel(
        this.constructeurDe(calcul), this.convertisseur, this.ageReference,
        this.scenarioActuel, this.parametres,
        calcul.capitalisation ? this.constructeurCapitalisation : null,
        calcul.transition ? this.transition : null,
      ));
    }
    return this._scenarios.get(cle);
  }

  /**
   * Un univers notionnel sur cette carrière, telle quelle : l'âge légal
   * que l'univers ajoute, c'est à `carriereProposition` de l'appliquer. Le
   * régime unique ne remplace les autres que dans l'univers qui l'ajoute :
   * ailleurs, chaque régime prélève après la bascule ce qu'il prélève. Une
   * transition ouvre le compte à la bascule, sur les droits acquis que sa
   * liquidation fictive valorise ; la garantie vieillesse se sert après le
   * compte et son pilier, qu'il soit rétroactif ou ouvert à la bascule (la
   * proposition prospective, action 161) ; sinon, le compte rétroactif. Voir
   * `simulateur.py`. `actuel` est le scénario 1 de cette même carrière, quand
   * l'appelant l'a déjà : la proposition y lit ce que sert une caisse restée à
   * part.
   */
  calculerUnivers(cle, carriere, actuel = null) {
    const calcul = this.calculs[cle];
    const scenario = this.scenarioDe(calcul);
    const fusionne = calcul.fusion && this.parametres.fusion_au_plus_defavorable
      ? this.regimeFusionne : null;
    // Avant la bascule, le fonds des mauvaises années n'existe pas : une
    // pension prise plus tôt n'y verse qu'à compter d'elle (`pensionAujourdhui`).
    const fonds = carriere.anneeLiquidation >= this.parametres.annee_bascule
      ? this.tauxDuFonds(calcul) : 0.0;
    if (calcul.prospectif) {
      const compte = scenario.prospectif(carriere, fusionne, calcul.libelle,
        calcul.neutralisations);
      return calcul.garantie
        ? scenario.avecLePilierEtLaGarantie(carriere, compte, fonds) : compte;
    }
    if (calcul.garantie) {
      return scenario.liberal(carriere, fusionne, calcul.libelle, fonds, actuel);
    }
    return scenario.retroactif(carriere, fusionne, calcul.libelle);
  }

  /** Ce que le fonds des mauvaises années retient de chaque pension d'un
   *  univers, s'il l'ajoute (fiche `fonds_des_mauvaises_annees`). */
  tauxDuFonds(calcul) {
    return calcul.fonds ? this.parametres.taux_fonds_mauvaises_annees : 0.0;
  }

  /**
   * La règle que les systèmes notionnels prêtent aux pensions servies — celle
   * de la page Coût —, de la première année de la répartition à l'année
   * courante.
   */
  get revalorisationServie() {
    if (this._revalorisationServie === null) {
      this._revalorisationServie = new RevalorisationServie(
        this, this.parametres.annee_debut_repartition, this.parametres.annee_courante,
      );
    }
    return this._revalorisationServie;
  }

  /**
   * L'échéancier du scénario 1 parcouru pour `carriere` : son départ, puis,
   * pour qui a liquidé avant l'année courante, l'échéance de cette année-là.
   */
  echeancier(carriere) {
    const echeancier = new Echeancier(this);
    echeancier.parcourir(carriere,
      carriere.anneeLiquidation < this.parametres.annee_courante
        ? this.parametres.annee_courante : null);
    return echeancier;
  }

  get regimeFusionne() {
    if (this._regimeFusionne === null) {
      this._regimeFusionne = fusionner(this.catalogue, this.parametres.annee_bascule);
    }
    return this._regimeFusionne;
  }

  /**
   * Construit une carrière d'un seul métier, à partir de cinq informations.
   * C'est le chemin le plus court pour qu'un assuré se simule sans rien
   * connaître de la mécanique des régimes ; pour une carrière qui en compte
   * plusieurs, voir {@link carriereParcours}.
   */

  carriereSimple(options) {
    this._verifierAffiliation(options.affiliation);
    return Carriere.depuisProfil({ ...options, macro: this.macro });
  }

  /**
   * Construit une carrière à partir de la suite des métiers exercés — un
   * métier après l'autre, chacun avec son statut et son niveau de revenu.
   * C'est la forme générale, dont {@link carriereSimple} est le cas à un métier.
   */
  carriereParcours(options) {
    for (const metier of options.metiers) {
      this._verifierAffiliation(metier.affiliation);
    }
    return Carriere.depuisParcours({ ...options, macro: this.macro });
  }

  /**
   * Construit une carrière lue sur un relevé, année par année. La forme la plus
   * exacte : rien n'y est reconstitué, ni le revenu de chaque année ni les
   * trimestres qu'elle a validés — l'assuré les recopie de son relevé.
   */
  carriereReleve(options) {
    for (const ligne of options.releve) {
      this._verifierAffiliation(ligne.affiliation);
    }
    return Carriere.depuisReleve({ ...options, macro: this.macro });
  }

  _verifierAffiliation(affiliation) {
    if (!this.affiliations.contient(affiliation)) {
      throw new Error(
        `affiliation inconnue : ${affiliation}. Disponibles : `
        + this.affiliations.codes.join(", "),
      );
    }
  }

  /**
   * La carrière que la proposition fait liquider : la même, sauf l'âge. Son
   * âge légal ne s'applique qu'aux départs qu'elle régit, ceux qui prennent
   * effet à compter du 1er janvier de la bascule ; un départ plus précoce est
   * reporté à l'âge légal, et la carrière poursuivie jusque-là
   * (`Carriere.prolongee`). Rend la carrière elle-même dans tous les autres
   * cas, et sans proposition qui ajoute un âge légal. Voir `simulateur.py`.
   */
  carriereProposition(carriere) {
    const ageLegal = this.parametres.age_legal_liberal;
    if (!this.calculs[this.cleProposition]?.age_legal
        || ageLegal === null || ageLegal === undefined
        || carriere.age_liquidation === null) {
      return carriere;
    }
    if (carriere.dateLiquidation.annee < this.parametres.annee_bascule) {
      return carriere;
    }
    return carriere.prolongee(ageLegal, this.macro);
  }

  /**
   * Le scénario 6 sur cette carrière-là, telle quelle — sans âge légal : c'est
   * à `carriereProposition` de dire à quel âge la proposition fait partir. La
   * page Coût s'en sert pour les cohortes que la bascule sépare de leur
   * génération de la grille.
   */
  proposition(carriere) {
    return this.calculerUnivers(this.cleProposition, carriere);
  }

  /**
   * Calcule le droit en vigueur et chaque scénario du paquet pour une carrière ;
   * avec `actuelSeul`, le droit en vigueur sans eux, pour qui ne compare pas les
   * systèmes : la comparaison n'a alors ni scénario, ni pension d'aujourd'hui.
   */
  simuler(carriere, { actuelSeul = false } = {}) {
    this._verifierFiabilite(carriere);
    // Le chômage cesse d'être indemnisé au taux plein (L. 5421-4 du code du
    // travail) : les comptes notionnels et la proposition partent de la
    // carrière ainsi bornée, le scénario 1 borne la sienne à son relevé. Voir
    // simulateur.py.
    const bornee = indemnisationBornee(this.scenarioActuel, carriere);
    const proposition = actuelSeul ? bornee : this.carriereProposition(bornee);
    const reporte = proposition !== bornee;
    if (reporte) {
      // Les années que le report fait travailler entrent dans le calcul :
      // elles ont à tenir la même exigence que les autres.
      this._verifierFiabilite(proposition);
    }

    // LE SCÉNARIO 1 PASSE PAR L'ÉCHÉANCIER (docs/architecture.md, § 7.4) : le
    // départ appelle la liquidation, puis l'ASPA du jour ; l'échéance, pour qui
    // a liquidé avant l'année courante, fait vivre les pensions jusque-là. Tout
    // s'inscrit à son journal.
    const echeancier = this.echeancier(carriere);
    // Les autres sont les univers du paquet, dans l'ordre de leurs numéros ;
    // celui qui ajoute l'âge légal part à cet âge.
    const notionnels = {};
    for (const [cle, calcul] of actuelSeul ? [] : Object.entries(this.calculs)) {
      const sienne = calcul.age_legal ? proposition : bornee;
      notionnels[cle] = this.calculerUnivers(cle, sienne,
        sienne === bornee ? echeancier.auDepart : null);
    }
    const comparaison = new Comparaison({
      carriere,
      actuel: echeancier.auDepart,
      notionnels,
      scenarios: actuelSeul ? [] : this.scenarios,
      regimeFusionne: this.regimeFusionne,
      parametres: this.parametres,
      coefficientEurosConstants: this.macro.coefficientPrix(
        carriere.anneeLiquidation, this.parametres.annee_euros_constants,
      ),
      dernierRevenuAnnualise: dernierRevenuAnnualise(carriere, this.macro),
      remuneration: remunerationDeLaCarriere(
        carriere, this.macro, this.catalogue, this.affiliations,
        this.parametres, this.baremePrelevements, this.paquet, this.transition,
        this.cleProposition !== null,
      ),
      carriereLiberal: reporte ? proposition : null,
      coefficientEurosConstantsLiberal: reporte
        ? this.macro.coefficientPrix(
          proposition.anneeLiquidation, this.parametres.annee_euros_constants,
        )
        : null,
      dernierRevenuAnnualiseLiberal: reporte
        ? dernierRevenuAnnualise(proposition, this.macro)
        : null,
      proposition: actuelSeul ? null : this.cleProposition,
    });
    comparaison.journal = echeancier.journal;
    comparaison.reversion = echeancier.reversion;
    if (!actuelSeul && carriere.anneeLiquidation < this.parametres.annee_courante) {
      comparaison.aujourd_hui = pensionAujourdhui(this, comparaison, echeancier.aujourdhui);
      comparaison.coefficient_euros_aujourd_hui = this.macro.coefficientPrix(
        this.parametres.annee_courante, this.parametres.annee_euros_constants,
      );
    }
    return comparaison;
  }

  _verifierFiabilite(carriere) {
    const exigee = fiabiliteDepuisTexte(this.parametres.fiabilite_minimale);
    if (exigee === Fiabilite.ESTIMEE) {
      return;
    }
    const disponible = this.macro.fiabiliteSur(
      carriere.premiereAnnee, carriere.anneeLiquidation,
    );
    if (disponible < exigee) {
      throw new DonneeInsuffisante(
        "les séries macroéconomiques couvrant "
        + `${carriere.premiereAnnee}-${carriere.anneeLiquidation} sont de fiabilité `
        + `« ${nomFiabilite(disponible)} », inférieure au minimum exigé `
        + `« ${nomFiabilite(exigee)} ». Certifier les données ou abaisser `
        + "Parametres.fiabilite_minimale.",
      );
    }
  }
}


// -- l'inversion : de la pension au revenu -----------------------------------
//
// Le simulateur va du revenu à la pension. Un retraité, lui, connaît sa pension
// au centime et ne se souvient pas de ce qu'il gagnait il y a trente ans : ce
// qui suit fait le chemin inverse, en cherchant le niveau de revenu dont le
// SCÉNARIO 1 — le droit en vigueur, le seul qui ait un sens à inverser — tire
// la pension saisie.

/**
 * Nombre de coupes de la dichotomie. Fixe, et non un arrêt sur un écart : les
 * deux moteurs doivent rendre le MÊME niveau au bit près, et une boucle qui
 * s'arrête sur une condition de convergence n'offre pas cette garantie aussi
 * simplement qu'un compte de tours. Dix-huit coupes sur [0,1 ; 10] laissent
 * 3,8 · 10⁻⁵ de niveau, soit treize centimes de revenu mensuel : bien en deçà
 * de l'euro que la page affiche.
 */
export const COUPES_INVERSION = 18;

/**
 * Ce qui sépare une pension atteinte d'une pension manquée : un euro par mois,
 * la maille de ce que la page écrit. La dichotomie, elle, resserre à moins d'un
 * euro par AN dans la partie continue de la courbe — cet écart ne se franchit
 * donc que sur un saut de la fonction, jamais par défaut de convergence.
 */
export const TOLERANCE_INVERSION = 12.0;

/**
 * Le niveau de revenu qu'une pension suppose, et ce qu'il ne dit pas.
 *
 * La pension n'est pas une fonction bijective du revenu, et les trois cas où
 * elle ne l'est pas sont le droit et non un défaut de calcul. ELLE PLAFONNE :
 * au-delà du plafond de la tranche la plus haute du statut, cotiser davantage
 * n'acquiert plus rien. ELLE SAUTE : une année ne valide quatre trimestres
 * qu'à partir de 150 heures de SMIC, et la pension bondit dès le seuil franchi,
 * si bien qu'il existe des pensions que NULLE carrière de cette forme ne sert.
 * ELLE A UN PLANCHER : le minimum contributif et l'ASPA servent un montant
 * qu'aucun revenu ne fait descendre.
 */
export class NiveauInverse {
  constructor({ niveau, pension, cible, pensionDessous, plancher, plafond,
    evaluations }) {
    this.niveau = niveau;
    //: Ce que le niveau trouvé sert RÉELLEMENT, en euros de l'année de
    //: liquidation. C'est elle, et non la cible, qui dit la vérité.
    this.pension = pension;
    this.cible = cible;
    //: Ce que sert le plus grand niveau dont la pension reste EN DESSOUS de la
    //: cible. Avec `pension`, il borne le saut.
    this.pension_dessous = pensionDessous;
    this.plancher = plancher;
    this.plafond = plafond;
    this.evaluations = evaluations;
  }

  /** La pension demandée est-elle servie par le niveau trouvé ? */
  get atteinte() {
    return Math.abs(this.pension - this.cible) <= TOLERANCE_INVERSION;
  }

  /** La pension demandée est plus petite que ce que le droit garantit. */
  get sousLePlancher() {
    return this.cible < this.plancher - TOLERANCE_INVERSION;
  }

  /** La pension demandée dépasse ce que ce statut peut acquérir. */
  get auDessusDuPlafond() {
    return this.cible > this.plafond + TOLERANCE_INVERSION;
  }
}

/**
 * Le plus petit niveau de revenu dont le scénario 1 tire `cible`.
 *
 * LA DICHOTOMIE CHERCHE UNE BORNE, PAS UNE RACINE. Elle resserre l'encadrement
 * du plus petit niveau dont la pension ATTEINT la cible, ce qui reste défini
 * quand la fonction saute : sur un saut, elle converge vers le bord du saut, et
 * la pension rendue est celle d'après — plus grande que la cible, et c'est
 * ainsi qu'on sait que la cible n'est servie par personne. Chercher une racine
 * aurait rendu, dans ce cas, un niveau dont la pension n'est pas celle qu'on
 * demandait, sans que rien ne le signale.
 */
export function niveauPourPension(pensionDeNiveau, cible, mini, maxi) {
  const plancher = pensionDeNiveau(mini);
  const plafond = pensionDeNiveau(maxi);
  let evaluations = 2;
  if (cible <= plancher) {
    return new NiveauInverse({
      niveau: mini, pension: plancher, cible, pensionDessous: plancher,
      plancher, plafond, evaluations,
    });
  }
  if (cible > plafond) {
    return new NiveauInverse({
      niveau: maxi, pension: plafond, cible, pensionDessous: plafond,
      plancher, plafond, evaluations,
    });
  }
  let bas = mini;
  let haut = maxi;
  let pensionBas = plancher;
  let pensionHaut = plafond;
  for (let coupe = 0; coupe < COUPES_INVERSION; coupe += 1) {
    const milieu = (bas + haut) / 2.0;
    const servie = pensionDeNiveau(milieu);
    evaluations += 1;
    if (servie >= cible) {
      haut = milieu;
      pensionHaut = servie;
    } else {
      bas = milieu;
      pensionBas = servie;
    }
  }
  return new NiveauInverse({
    niveau: haut, pension: pensionHaut, cible, pensionDessous: pensionBas,
    plancher, plafond, evaluations,
  });
}
