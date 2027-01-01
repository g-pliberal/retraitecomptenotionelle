/**
 * Scénarios 2 à 6 — les comptes notionnels.
 *
 * **Scénario 2, rétroactif.** Le compte est ouvert à l'entrée dans la vie
 * active, ou à l'année d'origine de la répartition si la carrière a commencé
 * avant. Toute la carrière est recalculée sur les seules cotisations versées.
 * Un départ à 55 ans dans un régime spécial en 1985 est traité comme ce qu'il
 * est : douze années de cotisations en moins et douze années de rente en plus.
 *
 * **Scénario 3, prospectif.** Les droits acquis jusqu'à la bascule sont figés
 * selon les règles actuelles, convertis en capital notionnel d'ouverture, puis
 * le compte fonctionne en notionnel au-delà. C'est la variante qui respecte les
 * droits acquis — celle qu'une réforme réelle retiendrait. La conversion inverse
 * la formule de liquidation : K_ouverture = P_acquise × G(a_c, B). Une pension
 * qu'un départ d'avant la bascule a ouverte — celle du militaire devenu
 * salarié — n'est plus un droit à convertir : elle reste servie telle quelle.
 *
 * Le choix de l'âge a_c est le seul endroit du modèle où le passage aux comptes
 * notionnels peut, à lui seul, retirer quelque chose à des droits déjà ouverts.
 * Voir ``AgeConversionDroitsAcquis``.
 *
 * **Scénario 6, la proposition libérale.** Le scénario 4 jusqu'à la bascule,
 * puis un taux unique de 18 % — c'est le constructeur qui le porte — dès que
 * la caisse complémentaire de l'assuré n'a plus de réserves, sa pension de cette
 * caisse passant alors au compte (`transition.js`) ; puis une garantie
 * vieillesse par-dessus : différentielle, individualisée, financée par l'impôt,
 * ouverte à 65 ans comme l'ASPA qu'elle remplace. Elle est gardée à part dans
 * ``garantie_vieillesse``, étape par étape.
 */

import { DateMois } from "./calendrier.js";
import { AnneeCarriere, Carriere } from "./carriere.js";
import {
  AgeConversionDroitsAcquis, SituationFoyer, StockAgeLegal, TableConversion,
} from "./config.js";
import {
  SANS_DATE_D_EFFET, dateDEffet, minorationServie, partsDeLaMajoration, passageDeMinoration,
} from "./droit/commun.js";
import { departs } from "./droit/departs.js";
import { pensionsEtrangeresServies } from "./droit/etranger.js";
import { conditionDeResidence } from "./droit/foyer.js";
import { regleDesAnneesSansVol, versementsSansVol } from "./droit/navigants.js";
import { ageOuvertureDroit } from "./droit/ouvrir.js";
import { aideDuTerritoire, complementGarantie, territoireSansGarantie } from "./garantie.js";
import { MinimumVieillesse } from "./regimes.js";

/**
 * L'âge d'avant lequel aucun trimestre cotisé ne majore une pension : la surcote
 * court de l'âge légal, soixante ans avant la réforme de 2010, davantage depuis.
 * Aucun montant n'en dépend : il épargne en deçà une seconde liquidation, qui
 * ne trouverait rien de plus.
 */
const AGE_DES_SURCOTES = 60;

/** Ce que la bascule trouve de chaque carrière, par moteur du scénario 1 (`_aLaBascule`). */
const A_LA_BASCULE = new WeakMap();

/** Produit les deux variantes de comptes notionnels. */
export class ScenarioNotionnel {
  constructor(constructeur, convertisseur, ageReference, scenarioActuel, parametres,
              capitalisation = null, transition = null) {
    this.constructeur = constructeur;
    this.convertisseur = convertisseur;
    this.ageReference = ageReference;
    this.scenarioActuel = scenarioActuel;
    this.parametres = parametres;
    // Le pilier capitalisé n'est construit que pour la proposition : les autres
    // scénarios ne le reçoivent pas, et ne peuvent donc pas le servir par
    // inadvertance.
    this.capitalisation = capitalisation;
    // La transition des caisses, de même (`transition.js`).
    this.transition = transition;
    // La règle du stock est facultative ; un nom que le moteur ne connaît pas
    // est une faute de programme, qui doit remonter.
    const regle = parametres.stock_age_legal ?? null;
    if (regle !== null && !Object.values(StockAgeLegal).includes(regle)) {
      throw new RangeError(`stock_age_legal inconnu : '${regle}' ; le moteur connaît `
        + Object.values(StockAgeLegal).join(", "));
    }
  }

  _sexe(carriere) {
    if (this.parametres.table_conversion === TableConversion.UNISEXE) {
      return null;
    }
    return carriere.sexe;
  }

  /**
   * L'âge légal que lit la règle du stock (`stock_age_legal`) : celui que le
   * droit de l'assuré lui ouvrait, sous `TOUT_DROIT` — régime spécial et
   * carrière longue compris (`ageOuvertureDroit`) ; sinon celui de sa
   * génération, dans le droit que le scénario 1 applique. `null` quand le droit
   * n'en dit rien.
   */
  _ageLegal(carriere, regle) {
    if (regle === StockAgeLegal.TOUT_DROIT) {
      return ageOuvertureDroit(this.scenarioActuel, carriere);
    }
    // L'âge légal de l'assuré, lu à sa seule année de naissance.
    const valeur = this.scenarioActuel.agesOuverture.age(carriere.annee_naissance);
    return valeur === null ? null : valeur[0];
  }

  /**
   * L'âge auquel le compte rétroactif prend son diviseur : celui du départ.
   * Sous `stock_age_legal` `DROIT_COMMUN` ou `TOUT_DROIT`, l'âge légal de la
   * proposition (`age_legal_liberal`), dont cette règle est la parade, pour une
   * pension liquidée avant la bascule, à l'âge légal ou après mais avant lui :
   * le stock à l'âge légal, que `proposition/scripts/stock_age_legal.py` chiffre
   * (action 161). Qui est parti avant l'âge légal garde son diviseur ;
   * après la bascule, la règle est connue avant le choix, et le diviseur de
   * l'âge effectif reste la règle. Voir le Python.
   */
  _ageDuDiviseur(carriere) {
    const age = carriere.age_liquidation || 0.0;
    const regle = this.parametres.stock_age_legal ?? null;
    if (regle !== StockAgeLegal.DROIT_COMMUN && regle !== StockAgeLegal.TOUT_DROIT) {
      return age;
    }
    const reference = this.parametres.age_legal_liberal;
    if (carriere.anneeLiquidation >= this.parametres.annee_bascule || age >= reference) {
      return age;
    }
    const legal = this._ageLegal(carriere, regle);
    return legal === null || age < legal ? age : reference;
  }

  // -- scénarios 2, 4 et 5 ---------------------------------------------------

  /**
   * Comptes notionnels appliqués depuis l'origine de la répartition.
   *
   * Les scénarios 4 et 5 empruntent ce même chemin : ce qui les distingue du
   * scénario 2 tient entièrement à ce qui alimente le compte, donc aux
   * paramètres du constructeur. Seul le libellé change ici.
   */
  retroactif(carriere, regimeFusionne = null,
             libelle = "Comptes notionnels rétroactifs") {
    const anneeLiquidation = carriere.anneeLiquidation;
    const ageLiquidation = carriere.age_liquidation || 0.0;

    const compte = this.constructeur.construire(
      carriere, anneeLiquidation, carriere.premiereAnnee, regimeFusionne,
    );
    const [conversion] = this.convertisseur.resoudre(
      compte.capital, this._ageDuDiviseur(carriere), anneeLiquidation, this._sexe(carriere),
      carriere.moisLiquidation, carriere,
    );

    return resultat({
      pension_annuelle: compte.capital / conversion.diviseur,
      capital_notionnel: compte.capital,
      capital_droits_acquis: 0.0,
      compte,
      conversion,
      ecart_age: this.ageReference.ecart(ageLiquidation, anneeLiquidation),
      capital_capitalisation: compte.capital_hors_repartition,
      fiabilite: Math.min(compte.fiabilite, conversion.fiabilite),
      libelle,
    });
  }

  // -- scénario 6 ------------------------------------------------------------

  /**
   * Le scénario 4 jusqu'à la bascule, 18 % ensuite, puis la garantie.
   *
   * Le compte est celui de `retroactif` : ce qui l'alimente — les taux réels
   * jusqu'à la bascule, 18 % à compter d'elle, ou de l'entrée de sa caisse —
   * tient au constructeur. Ce que cette méthode ajoute est ce que chaque caisse
   * en garde (`parCaisse`), puis le pilier et la garantie
   * (`avecLePilierEtLaGarantie`). `actuel` est le scénario 1 de cette carrière,
   * quand l'appelant l'a déjà.
   */
  liberal(carriere, regimeFusionne = null,
          libelle = "Comptes notionnels rétroactifs, taux unique et garantie vieillesse",
          fonds = 0.0, actuel = null) {
    const compte = this.retroactif(carriere, regimeFusionne, libelle);
    return this.avecLePilierEtLaGarantie(
      carriere, this.transition === null ? compte : this.parCaisse(carriere, compte, actuel),
      fonds);
  }

  /**
   * La pension de `resultat_`, caisse par caisse, sous la transition de la
   * proposition : ce que les cotisations faites à chacune achètent au compte
   * (`compte`), et ce qu'elle-même sert au départ sous ses règles (`droit`,
   * majoration pour enfants comprise), l'un et l'autre par an, en euros du
   * départ. La première, `null`, est la retraite de base et tout ce que la
   * bascule absorbe. `droit` reste à zéro quand aucune caisse n'a plus rien à
   * servir (`_gardeUneCaisse`).
   *
   * LA PENSION RENDUE EST LA CIBLE, ce que l'assuré touche une fois sa
   * transition finie : le compte de chaque caisse qui doit y entrer, et ce que
   * sert elle-même celle qui n'y entre pas, dont le compte ne reçoit rien. Le
   * chemin qui y mène, année par année, est à
   * `RevalorisationServie.parLaProposition`. Le diviseur est celui du niveau de
   * vie que toutes ses cotisations supposent.
   */
  parCaisse(carriere, resultat_, actuel = null) {
    const { transition } = this;
    const { compte, conversion } = resultat_;
    const caisses = new Map([[null, { caisse: null, droit: 0.0, compte: 0.0 }]]);
    const celle = (code) => {
      const caisse = transition.caisseDe(code);
      if (!caisses.has(caisse)) caisses.set(caisse, { caisse, droit: 0.0, compte: 0.0 });
      return caisses.get(caisse);
    };
    let horsDuCompte = 0.0;
    for (const [code, capital] of Object.entries(compte.capital_par_regime)) {
      celle(code).compte += capital / conversion.diviseur;
      if (transition.entreeDe(code) === null) horsDuCompte += capital;
    }
    if (actuel !== null || this._gardeUneCaisse(carriere)
        || territoireSansGarantie(this.scenarioActuel, carriere) !== null) {
      for (const [regime, montant] of this.droitsParRegime(carriere, actuel)) {
        celle(regime).droit += montant;
      }
    }
    resultat_.caisses = [...caisses.values()].map((celleCi) => (
      { ...celleCi, entree: transition.entreeDe(celleCi.caisse) }));
    resultat_.pension_des_caisses = resultat_.caisses
      .reduce((somme, { entree, droit }) => (entree === null ? somme + droit : somme), 0.0);
    resultat_.capital_notionnel = compte.capital - horsDuCompte;
    resultat_.pension_annuelle = resultat_.capital_notionnel / conversion.diviseur
      + resultat_.pension_des_caisses;
    return resultat_;
  }

  /** Ce que chaque régime de répartition sert lui-même au départ de cette
   *  carrière, sous ses règles, sa part de la majoration pour enfants comprise :
   *  des couples de son code et d'un montant annuel. */
  droitsParRegime(carriere, actuel = null) {
    const { pensions_par_regime, avantages_appliques } = actuel
      ?? this.scenarioActuel.calculer(carriere);
    return [...pensions_par_regime.map(({ regime, montant }) => [regime, montant]),
      ...partsDeLaMajoration(avantages_appliques)].filter(([regime]) => !this._isole(regime));
  }

  /**
   * Une caisse de cette carrière a-t-elle à servir une pension sous la
   * proposition : parce qu'elle n'entre jamais au compte, ou parce qu'elle n'y
   * est pas encore le jour d'un départ que la proposition régit ? Ce que les
   * autres servaient avant la bascule se lit ce jour-là
   * (`caissesDeLaProposition`, `revalorisation.js`), et non au départ.
   */
  _gardeUneCaisse(carriere) {
    const { affiliations } = this.constructeur;
    const { transition } = this;
    const depart = carriere.anneeLiquidation;
    const vus = new Set();
    return carriere.lignes.some(({ affiliation, annee }) => affiliations
      .regimes(affiliation, annee, affiliations.dateEntree(carriere, affiliation, annee))
      .some((code) => {
        if (vus.has(code)) return false;
        vus.add(code);
        const entree = transition.entreeDe(code);
        return entree === null || (depart >= transition.bascule && depart < entree);
      }));
  }

  /**
   * Le pilier capitalisé, puis la garantie vieillesse, sur un compte déjà
   * calculé : rétroactif au scénario 6 (`liberal`), ouvert à la bascule dans
   * la proposition prospective, dont la garantie vaut aussi pour la pension
   * liquidée avant elle (`proposition/scripts/proposition_prospective.py`, action 161).
   * La garantie est différentielle, individualisée, servie en dernier, et
   * gardée à part pour que l'on sache ce qui vient de l'impôt. Voir le Python.
   *
   * `fonds` est ce que le fonds des mauvaises années retient de la pension du
   * compte (fiche `fonds_des_mauvaises_annees`), avant la garantie : elle
   * complète ce que l'assuré touche, et son plancher reste entier. Une caisse
   * restée à part n'y verse rien.
   */
  avecLePilierEtLaGarantie(carriere, resultat_, fonds = 0.0) {
    // Le pilier capitalisé D'ABORD : la garantie regarde toutes les
    // ressources de retraite, les 18 % de répartition ET les dix points
    // capitalisés, volontaires compris — une allocation différentielle compte
    // les ressources et non leur origine.
    resultat_.capitalisation = this._pilierCapitalise(carriere, resultat_);
    resultat_.rente_capitalisation_obligatoire = resultat_.capitalisation === null
      ? 0.0 : resultat_.capitalisation.rente_annuelle;
    resultat_.rente_capitalisation_volontaire = resultat_.capitalisation === null
      ? 0.0 : resultat_.capitalisation.rente_volontaire;
    resultat_.contribution_fonds = (resultat_.pension_annuelle
      - resultat_.pension_des_caisses) * fonds;
    resultat_.pension_annuelle -= resultat_.contribution_fonds;
    const garantie = this._garantieVieillesse(
      carriere, resultat_.pension_annuelle,
      resultat_.rente_capitalisation_obligatoire,
      resultat_.caisses?.map(({ caisse, entree, droit, compte }) => ({
        caisse, montant: entree === null ? droit : compte * (1.0 - fonds), au_depart: droit })),
    );
    // Avant 65 ans, on ne touche pas le minimum vieillesse : le complément est
    // calculé, mais il n'entre dans la pension affichée que s'il est dû dès le
    // départ. `annee_ouverture` dit à partir de quand il l'est.
    if (garantie.servie_a_la_liquidation) {
      resultat_.pension_annuelle += garantie.complement;
    }
    resultat_.pension_mensuelle = resultat_.pension_annuelle / 12.0;
    resultat_.garantie_vieillesse = garantie;
    resultat_.pension_totale = resultat_.pension_annuelle
      + resultat_.rente_capitalisation_obligatoire;
    resultat_.pension_totale_mensuelle = resultat_.pension_totale / 12.0;
    return resultat_;
  }

  /**
   * Le pilier capitalisé, bâti sur les assiettes du compte notionnel.
   *
   * Il n'en construit pas d'autre : la cotisation capitalisée est prélevée sur
   * la MÊME assiette, la même année, que la cotisation au taux unique. Les deux
   * ne peuvent donc pas diverger — ni sur le plafonnement, ni sur les années
   * d'interruption, ni sur l'année du départ, qui n'est pleine pour personne —,
   * et tant que la caisse de l'assuré reste à part, il ne verse ni l'une ni
   * l'autre.
   *
   * La garantie vieillesse REGARDE cette rente : le plancher se compare à
   * l'ensemble de la pension obligatoire, répartition et capitalisation. Une
   * allocation différentielle compte les ressources, non leur origine.
   */
  _pilierCapitalise(carriere, resultat_) {
    if (this.capitalisation === null) return null;
    // Le pilier ne prélève que sur ce que l'assuré GAGNE : une année de
    // chômage n'y verse rien, personne ne payant ses dix points.
    const assiettes = new Map(
      resultat_.compte.cotisations
        .filter((c) => c.assiette_unique > 0.0)
        .map((c) => [c.annee, c.assiette_unique]),
    );
    return this.capitalisation.construire({
      assiettes,
      anneeNaissance: carriere.annee_naissance,
      ageLiquidation: carriere.age_liquidation || 0.0,
      anneeLiquidation: carriere.anneeLiquidation,
      moisLiquidation: carriere.moisLiquidation,
      sexe: carriere.sexe,
      population: this.convertisseur.populationPourPension(
        resultat_.pension_annuelle, carriere.anneeLiquidation, carriere,
      ),
    });
  }

  /**
   * Ce qui manque à la pension OBLIGATOIRE pour atteindre le plancher.
   *
   * Le plancher d'une personne seule est la garantie de base plus l'allocation
   * d'isolement ; celui d'une personne en couple est la garantie de base seule,
   * et la pension du conjoint ne compte pas — c'est l'individualisation. Les
   * ressources regardées sont les deux étages obligatoires réunis, 18 % de
   * répartition et 5 % capitalisés.
   *
   * L'ÂGE est celui de l'ASPA, 65 ans, et il ne fait plus disparaître le
   * complément : il en retarde le service. Le montant vaut à compter de
   * `annee_ouverture`, et il est calculé POUR cette année-là. Les deux ne
   * coïncident pas, contrairement à ce que ce texte affirmait : le plancher
   * suit les prix comme l'ASPA (article L. 816-2), la pension notionnelle suit
   * la masse salariale, et entre 62 et 65 ans la seconde gagne deux points sur
   * le premier. `revalorisation_differee` porte cet écart.
   *
   * OÙ ELLE NE SE SERT PAS (`territoireSansGarantie`), le complément est l'aide que
   * le `territoire` sert à sa place, à ses âges et sur ce que chaque caisse de
   * `caisses` verse : la même qu'au système 1 (`aideDuTerritoire`).
   */
  _garantieVieillesse(carriere, pensionContributive, renteCapitalisee = 0.0,
    caisses = [{ caisse: null, montant: pensionContributive }]) {
    const parametres = this.parametres;
    const annee = carriere.anneeLiquidation;
    const coefficient = this.constructeur.macro.coefficientPrix(
      parametres.annee_euros_garantie_vieillesse, annee,
    );
    const base = parametres.garantie_vieillesse_mensuelle * 12.0 * coefficient;
    const isolement = parametres.situation_foyer === SituationFoyer.SEUL
      ? parametres.allocation_isolement_mensuelle * 12.0 * coefficient
      : 0.0;
    const plancher = base + isolement;
    const ageAtteint = (carriere.age_liquidation || 0.0) >= MinimumVieillesse.AGE_OUVERTURE;
    // Le mois où la garantie s'ouvre — au départ, ou aux 65 ans —, ses
    // pensions étrangères, leur valeur réelle constante, et sa condition de
    // résidence.
    const moisOuverture = ageAtteint ? carriere.dateLiquidation
      : carriere.dateDeLAge(MinimumVieillesse.AGE_OUVERTURE);
    const etrangeres = pensionsEtrangeresServies(
      this.constructeur.macro, carriere, moisOuverture, annee);
    const territoire = territoireSansGarantie(this.scenarioActuel, carriere);
    const resident = territoire === null && conditionDeResidence(
      this.scenarioActuel, carriere.residence,
      `${String(moisOuverture.annee).padStart(4, "0")}-`
        + `${String(moisOuverture.mois).padStart(2, "0")}-01`,
      carriere.moisEnFrance);
    const ressources = pensionContributive + renteCapitalisee + etrangeres;
    const ouverture = ageAtteint
      ? annee
      : carriere.annee_naissance + MinimumVieillesse.AGE_OUVERTURE;
    // Ce que la pension gagne en termes réels d'ici l'ouverture : la
    // revalorisation nominale de la règle d'indexation, ramenée aux euros de la
    // liquidation, qui sont ceux du plancher. Vaut un si la règle suit les prix.
    const erosion = ouverture > annee
      ? this.constructeur.macro.coefficientPrix(ouverture, annee)
      : 1.0;
    const revalorisation = ouverture > annee
      ? this.constructeur.indexation.coefficient(annee, ouverture) * erosion
      : 1.0;
    // La rente du pilier, nominale et constante, ne gagne rien : les prix
    // seuls la déprécient d'ici l'ouverture.
    const aLOuverture = pensionContributive * revalorisation
      + renteCapitalisee * erosion + etrangeres;
    // Comme l'ASPA qu'elle remplace, elle ne se sert qu'à qui réside en France.
    // Son barème est dégressif : la pension est retirée en entier jusqu'au
    // pivot, d'une fraction au-delà (`complementGarantie`).
    let complement = 0.0;
    if (territoire !== null) {
      complement = aideDuTerritoire(this.scenarioActuel, carriere, {
        territoire, annee, jour: dateDEffet(carriere),
        pension: pensionContributive, rente: renteCapitalisee, caisses,
      });
    } else if (resident) {
      complement = complementGarantie(plancher, aLOuverture,
        parametres.part_retrait_entier_garantie, parametres.taux_retrait_garantie);
    }
    return {
      situation: parametres.situation_foyer,
      age_atteint: ageAtteint,
      annee_ouverture: ouverture,
      coefficient_prix: coefficient,
      base_annuelle: base,
      isolement_annuel: isolement,
      plancher_annuel: plancher,
      pension_contributive: pensionContributive,
      rente_capitalisee: renteCapitalisee,
      ressources,
      revalorisation_differee: revalorisation,
      ressources_a_l_ouverture: aLOuverture,
      erosion_rente: erosion,
      complement,
      residence: carriere.residence,
      pensions_etrangeres: etrangeres,
      condition_de_residence: resident,
      territoire,
      servie: complement > 0,
      servie_a_la_liquidation: (ageAtteint || territoire !== null) && complement > 0,
      differee: complement > 0 && !ageAtteint && territoire === null,
    };
  }

  // -- scénario 3 ------------------------------------------------------------

  /**
   * Droits figés à la bascule, comptes notionnels au-delà.
   *
   * Pour un assuré dont la retraite est liquidée AVANT la bascule, ce scénario
   * ne peut rien changer : ses droits sont intégralement acquis. On renvoie
   * alors sa pension actuelle, de sorte que le tableau comparatif reste lisible.
   * Une pension prise l'année de la bascule relève de la réforme, comme dans la
   * proposition ; et celle qu'un régime sert déjà quand un autre se liquide
   * après s'ajoute, inchangée, à celle du compte (`_dejaServie`).
   *
   * `neutralisations` est ce que la couche d'un seul calcul de l'univers retire
   * à la liquidation fictive des droits acquis
   * (`data/reference/couches/contributif_seul.yaml`) : un ensemble de noms de
   * la liste `neutralisations`, que l'univers donne. Voir le Python.
   */
  prospectif(carriere, regimeFusionne,
             libelle = "Comptes notionnels à compter de la bascule", neutralisations) {
    if (!(neutralisations instanceof Set)) {
      throw new Error("prospectif : l'univers dit ce que sa liquidation fictive neutralise");
    }
    const anneeLiquidation = carriere.anneeLiquidation;
    const ageLiquidation = carriere.age_liquidation || 0.0;
    const bascule = this.parametres.annee_bascule;

    if (anneeLiquidation < bascule) {
      return this._dejaLiquide(carriere);
    }

    const { servie, figee, pension } = this._aLaBascule(carriere, bascule, neutralisations);
    const droitsAcquis = this._droitsAcquis(carriere, bascule, figee, pension);
    const capitalAcquis = droitsAcquis === null ? 0.0 : droitsAcquis.capital;

    const compte = this.constructeur.construire(
      carriere, anneeLiquidation, bascule, regimeFusionne,
    );
    const capitalTotal = compte.capital + capitalAcquis;
    const [conversion] = this.convertisseur.resoudre(
      capitalTotal, ageLiquidation, anneeLiquidation, this._sexe(carriere),
      carriere.moisLiquidation, carriere,
    );

    return resultat({
      pension_annuelle: capitalTotal / conversion.diviseur + servie.montant,
      pension_deja_servie: servie.montant,
      capital_notionnel: capitalTotal,
      capital_droits_acquis: capitalAcquis,
      compte,
      conversion,
      ecart_age: this.ageReference.ecart(ageLiquidation, anneeLiquidation),
      capital_capitalisation: compte.capital_hors_repartition,
      fiabilite: Math.min(compte.fiabilite, conversion.fiabilite),
      libelle,
      droits_acquis: droitsAcquis,
    });
  }

  /** Ce régime est-il du compartiment de capitalisation, que les totaux ne comptent pas ? */
  _isole(code) {
    return this.parametres.isoler_capitalisation
      && this.scenarioActuel.catalogue.obtenir(code).hors_repartition;
  }

  /**
   * Ce qu'un départ d'avant la bascule sert déjà quand le dernier vient après
   * elle : les régimes que ce départ a liquidés, et leur pension telle que le
   * scénario 1 la sert au dernier départ, majoration pour enfants comprise,
   * hors du compartiment de capitalisation. La couche posée sur la transition
   * ne vaut que pour ce qui prend effet à compter d'elle : cette pension-là est
   * du droit réel, elle ne se fige ni ne se convertit.
   */
  _dejaServie(carriere, bascule) {
    const ouverture = new DateMois(bascule, 1);
    const regimes = new Set();
    if (!departs(this.scenarioActuel, carriere).some(({ date }) => date.rang < ouverture.rang)) {
      return { regimes, montant: 0.0 };
    }
    const actuel = this.scenarioActuel.calculer(carriere);
    let montant = 0.0;
    for (const pension of actuel.pensions_par_regime) {
      if (pension.date_effet !== undefined && pension.date_effet < `${bascule}-01-01`
          && !this._isole(pension.regime)) {
        regimes.add(pension.regime);
        montant += pension.montant;
      }
    }
    for (const avantage of actuel.avantages_appliques) {
      if (avantage.code !== "majoration_enfants") continue;
      for (const [code, part] of avantage.par_regime ?? []) {
        if (regimes.has(code)) montant += part;
      }
    }
    return { regimes, montant };
  }

  /** Cas d'un assuré déjà retraité à la bascule : rien ne change. */
  _dejaLiquide(carriere) {
    const anneeLiquidation = carriere.anneeLiquidation;
    const ageLiquidation = carriere.age_liquidation || 0.0;
    const actuel = this.scenarioActuel.calculer(carriere);
    const conversion = this.convertisseur.coefficient(
      ageLiquidation, anneeLiquidation, this._sexe(carriere),
      carriere.moisLiquidation,
      this.convertisseur.populationPourPension(
        actuel.pension_annuelle, anneeLiquidation, carriere,
      ),
    );
    const compte = this.constructeur.construire(
      carriere, anneeLiquidation, anneeLiquidation, // aucune cotisation postérieure
    );
    return resultat({
      pension_annuelle: actuel.pension_annuelle,
      capital_notionnel: actuel.pension_annuelle * conversion.diviseur,
      capital_droits_acquis: actuel.pension_annuelle * conversion.diviseur,
      compte,
      conversion,
      ecart_age: this.ageReference.ecart(ageLiquidation, anneeLiquidation),
      capital_capitalisation: 0.0,
      fiabilite: actuel.fiabilite,
      libelle: "Retraite déjà liquidée à la bascule — droits inchangés",
    });
  }

  /**
   * La même ligne de carrière, sans ce que personne n'a cotisé : « ce que
   * personne n'a cotisé n'existe pas ». Une interruption ne valide plus de
   * trimestre et ne compte plus dans les services. Restent ce qu'un tiers a
   * VERSÉ, et que le compte des scénarios 2 et 4 porte aussi : l'année sans vol
   * que l'employeur d'un navigant cotise, les points que l'Unédic ou l'État paie
   * à la complémentaire d'un chômeur, et, à la retraite de base, les trimestres
   * et le salaire de l'année qu'un tiers a cotisée (`CotisationsDeTiers`).
   */
  _auSeulCotise(carriere, ligne) {
    if (ligne.cotise || ligne.type_periode === "emploi") return ligne;
    const { constructeur } = this;
    if (versementsSansVol(constructeur, carriere, ligne,
      regleDesAnneesSansVol(constructeur)) !== null) {
      return ligne;
    }
    const { affiliations, catalogue } = constructeur;
    const financees = new Set(ligne.familles_financees);
    const payee = affiliations.regimes(ligne.affiliation, ligne.annee,
      affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee))
      .some((code) => catalogue.contient(code) && financees.has(catalogue.obtenir(code).famille));
    const cotisee = constructeur.tiers.assiette(carriere, ligne) !== null;
    return new AnneeCarriere({
      ...ligne,
      type_periode: payee || cotisee ? ligne.type_periode : "sans_activite",
      trimestres_valides: cotisee ? ligne.trimestres_valides : 0,
      revenu_avpf: cotisee ? ligne.revenu_avpf : 0.0,
      reputes_cotises_nature: "",
      services_fonction_publique: false,
      services_plafond_trimestres_par_enfant: 0,
      familles_cotisantes: payee ? ligne.familles_financees : [],
      familles_financees: payee ? ligne.familles_financees : [],
      revenu_reference: payee ? ligne.revenu_reference : 0.0,
    });
  }

  /**
   * La carrière que la liquidation fictive valorise : celle de l'assuré, arrêtée
   * à la veille de la bascule et liquidée ce 1er janvier — c'est en euros de
   * cette année-là que les droits se valorisent. Elle garde sa naissance, au
   * mois, dont la durée requise dépend, et ses dates d'entrée, dont dépend le
   * régime d'un recruté d'après sa fermeture. `null` si rien n'a été acquis avant.
   */
  carriereFigee(carriere, bascule, neutralisations) {
    const avant = carriere.lignes.filter((ligne) => ligne.annee < bascule);
    if (avant.length === 0) {
      return null;
    }
    return new Carriere({
      annee_naissance: carriere.annee_naissance,
      mois_naissance: carriere.mois_naissance,
      jour_naissance: carriere.jourDeNaissance,
      sexe: carriere.sexe,
      lignes: neutralisations.has("periodes_assimilees")
        ? avant.map((ligne) => this._auSeulCotise(carriere, ligne)) : avant,
      age_liquidation: carriere.ageAu(new DateMois(bascule, 1)),
      dates_entree: { ...carriere.dates_entree },
      nombre_enfants: 0, // avantages familiaux neutralisés
      identifiant: `${carriere.identifiant} (droits figés ${bascule})`,
      effet_de_la_duree: dateDEffet(carriere),
    });
  }

  /**
   * La pension que `carriere` a acquise à la bascule, lue sur `carriereTronquee`
   * (`carriereFigee`) et sans les régimes déjà servis. Une liquidation FICTIVE
   * (docs/architecture.md, § 7.3) : calculée sans être servie, avec ce que la
   * couche d'un seul calcul neutralise.
   *
   * Sans la décote, mais avec la surcote : « la durée d'assurance ayant donné
   * lieu à cotisations à la charge de l'assuré » après l'âge légal est payée,
   * et acquise (L. 351-1-2 du code de la sécurité sociale). Chaque régime garde
   * donc la plus élevée des deux pensions, celle que le droit lui servirait ce
   * jour-là et celle du taux plein.
   *
   * Ce qu'une caisse retient de ses pensions suit leur échéance, et le capital
   * vaut toutes celles à venir : il porte le dernier taux déjà fixé, non celui,
   * provisoire, de la bascule ou de l'année du départ.
   */
  _pensionFigee(carriere, carriereTronquee, neutralisations, dejaServis) {
    const moteur = this.scenarioActuel;
    const liquider = (sansPenalite) => moteur.calculer(
      carriereTronquee,
      sansPenalite,
      !neutralisations.has("avantages_non_contributifs"),
      !neutralisations.has("avpf"),
      !neutralisations.has("successions"),
      !neutralisations.has("points_gratuits"),
      "fictive");
    const sansPenalite = neutralisations.has("decote_surcote");
    const droits = liquider(sansPenalite);
    const duDroit = sansPenalite && carriereTronquee.age_liquidation >= AGE_DES_SURCOTES
      ? new Map(liquider(false).pensions_par_regime.map((sienne) => [sienne.regime, sienne]))
      : new Map();
    const fictif = dateDEffet(carriereTronquee);
    const effet = dateDEffet(carriere);
    let pension = droits.pension_annuelle;
    for (const auTauxPlein of droits.pensions_par_regime) {
      const { regime, montant } = auTauxPlein;
      if (dejaServis.has(regime)) {
        pension -= montant;
      } else if (!this._isole(regime)) {
        const sienne = duDroit.get(regime);
        const retenue = sienne?.montant > montant ? sienne : auTauxPlein;
        pension += retenue.montant * passageDeMinoration(
          minorationServie(moteur, retenue, fictif, fictif),
          minorationServie(moteur, retenue, SANS_DATE_D_EFFET, effet)) - montant;
      }
    }
    return pension;
  }

  /**
   * Ce que la bascule trouve d'une carrière : ce qu'un départ d'avant elle sert
   * déjà (`_dejaServie`), la carrière arrêtée ce jour-là (`carriereFigee`) et la
   * pension qu'elle a acquise (`_pensionFigee`).
   *
   * Un seul calcul par carrière : les scénarios 3 et 5 ne diffèrent que par ce
   * qui alimente le compte ENSUITE, et chaque liquidation d'essai compte au
   * budget (docs/architecture.md, § 7.8).
   */
  _aLaBascule(carriere, bascule, neutralisations) {
    if (!A_LA_BASCULE.has(this.scenarioActuel)) {
      A_LA_BASCULE.set(this.scenarioActuel, new WeakMap());
    }
    const connues = A_LA_BASCULE.get(this.scenarioActuel);
    const cle = [bascule, ...[...neutralisations].sort()].join();
    if (connues.get(carriere)?.cle !== cle) {
      const servie = this._dejaServie(carriere, bascule);
      const figee = this.carriereFigee(carriere, bascule, neutralisations);
      const pension = figee === null ? 0.0
        : this._pensionFigee(carriere, figee, neutralisations, servie.regimes);
      connues.set(carriere, { cle, servie, figee, pension });
    }
    return connues.get(carriere);
  }

  /**
   * Convertit les droits figés à la bascule en capital notionnel.
   *
   * Les droits sont ceux qu'aurait produits la carrière si elle s'était
   * arrêtée à la bascule (`carriereFigee`), calculés selon les règles actuelles
   * mais DÉBARRASSÉS de ce que `neutralisations` retire — les avantages non
   * contributifs, l'AVPF, les périodes assimilées, les points gratuits, la
   * décote, que la couche « au contributif seul » neutralise —, et de ce que
   * les régimes liquidés avant la bascule servent déjà (`_aLaBascule`). La
   * valorisation se fait à l'année de bascule : on mesure des droits déjà
   * ouverts, pas une liquidation anticipée. La surcote, elle, est un droit déjà
   * ouvert, qu'ont payé les trimestres cotisés après l'âge légal : elle reste
   * (`_pensionFigee`).
   *
   * Reste l'âge auquel prendre le diviseur, et c'est le paramètre
   * ``age_conversion_droits_acquis`` qui tranche : l'âge de référence fait
   * payer l'anticipation une seconde fois, sur des droits pourtant déjà
   * ouverts ; l'âge effectif de liquidation rend la conversion neutre. Dans les
   * deux cas, l'écart de longévité entre la bascule et la liquidation subsiste.
   * Qui a passé l'âge de référence à la bascule convertit à l'âge qu'il a ce
   * jour-là : personne ne lui a servi les années d'avant.
   *
   * Renvoie les étapes de la cascade, ou ``null`` si rien n'a été acquis.
   */
  _droitsAcquis(carriere, bascule, carriereTronquee, pensionFigee) {
    if (carriereTronquee === null) {
      return null;
    }

    let ageConversion = this.parametres.age_conversion_droits_acquis
        === AgeConversionDroitsAcquis.REFERENCE
      ? this.ageReference.age(bascule)
      : (carriere.age_liquidation || this.ageReference.age(bascule));
    // Le stock à l'âge légal, sous `ACQUIS` : les droits acquis se convertissent
    // à l'âge légal de la génération quand il est plus bas.
    if ((this.parametres.stock_age_legal ?? null) === StockAgeLegal.ACQUIS) {
      const legal = this._ageLegal(carriere, StockAgeLegal.ACQUIS);
      if (legal !== null && legal < ageConversion) {
        ageConversion = legal;
      }
    }
    ageConversion = Math.max(ageConversion, carriereTronquee.age_liquidation);
    const conversion = this.convertisseur.coefficient(
      ageConversion, bascule, this._sexe(carriere), 1,
      this.convertisseur.populationPourPension(pensionFigee, bascule, carriere),
    );
    const capitalALaBascule = pensionFigee * conversion.diviseur;

    // Le capital d'ouverture se revalorise ensuite comme tout compte notionnel.
    const coefficient = this.constructeur.indexation.coefficient(
      bascule, carriere.anneeLiquidation,
    );
    return {
      pension_figee: pensionFigee,
      age_conversion: ageConversion,
      diviseur: conversion.diviseur,
      capital_a_la_bascule: capitalALaBascule,
      coefficient_revalorisation: coefficient,
      capital: capitalALaBascule * coefficient,
    };
  }
}

/** Pension issue d'un compte notionnel, et tout ce qui l'explique. */
function resultat(champs) {
  return {
    // Le détail de la conversion des droits figés n'existe qu'en prospectif ;
    // ailleurs il vaut null, comme du côté Python. La garantie vieillesse et le
    // pilier capitalisé, de même, n'existent que dans le scénario 6.
    droits_acquis: null,
    //: Ce qu'un départ d'avant la bascule sert déjà dans un scénario
    //: prospectif, compris dans `pension_annuelle` : elle s'ajoute au compte.
    pension_deja_servie: 0.0,
    garantie_vieillesse: null,
    //: `pension_annuelle` ne comprend PAS la rente du pilier capitalisé : elle
    //: n'est pas une pension de répartition, elle ne se revalorise pas comme
    //: elle, et elle se transmet là où l'autre ne se transmet pas. Le total est
    //: à `pension_totale`, toujours affiché comme une somme de deux lignes.
    capitalisation: null,
    rente_capitalisation_obligatoire: 0.0,
    //: La part de cette rente qui vient des cinq points VOLONTAIRES, ceux que
    //: la proposition rend et que le modèle suppose remis au compte.
    rente_capitalisation_volontaire: 0.0,
    //: Ce que le fonds des mauvaises années a retenu de la pension, que
    //: `pension_annuelle` ne compte plus : la proposition seule en a un.
    contribution_fonds: 0.0,
    //: La pension de la proposition, caisse par caisse, et ce qu'en servent
    //: celles qui n'entrent pas au compte (`parCaisse`) : rien ailleurs.
    caisses: [],
    pension_des_caisses: 0.0,
    ...champs,
    pension_mensuelle: champs.pension_annuelle / 12.0,
    pension_totale: champs.pension_annuelle,
    pension_totale_mensuelle: champs.pension_annuelle / 12.0,
    /**
     * Ce que vaudrait le compartiment de capitalisation, POUR MÉMOIRE. Le RAFP
     * et les droits des anciennes assurances sociales ne sont pas convertis en
     * capital notionnel : ils restent dans un compartiment distinct, et cette
     * valeur dit ce qu'il donnerait s'il l'était.
     *
     * Ce n'est PAS ce qui est servi. Un régime provisionné n'est pas atteint
     * par une réforme de la répartition : les six scénarios servent sa rente à
     * son propre barème, celui du scénario 1 (`pension_hors_repartition`), et
     * c'est cette valeur-là qui est affichée.
     */
    rente_capitalisation_annuelle: champs.conversion.diviseur <= 0
      ? 0.0
      : champs.capital_capitalisation / champs.conversion.diviseur,
  };
}
