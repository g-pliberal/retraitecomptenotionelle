/**
 * L'échéancier (docs/architecture.md, § 7.4).
 *
 * Il parcourt les
 * ÉVÉNEMENTS dans l'ordre des dates, et ceux d'une même date dans l'ordre de
 * leur rang. Aux événements qui ouvrent, révisent ou transforment un droit, il
 * appelle `liquider` : le vocabulaire dit, pour chaque sorte, si elle
 * l'appelle, et avec quel motif et quelle nature — la liste
 * `sortes_d_evenement`, que le paquet porte. Puis, après les liquidations du
 * jour, et à l'échéance qu'on lui demande, il applique les deux étapes qui ne
 * liquident rien : « faire vivre » (`faireVivre`, dans `revalorisation.js`)
 * et « foyer et net » (`droit/foyer.js`).
 *
 * Tout ce qu'il calcule s'inscrit au JOURNAL (`journal.js`), qui est l'état.
 * Une composante revalorisée remplace, dans sa lignée, celle que la
 * liquidation avait écrite. Aujourd'hui, le départ, tiré de la carrière — un
 * par date quand les régimes ne liquident pas tous ensemble
 * (`droit/departs.js`) —, et, quand la chronologie les dit, le décès de
 * l'assuré et la réversion qu'il ouvre à son conjoint (`droit/reversion.js`),
 * ou, sans décès déclaré, une réversion d'essai, hors du journal ; l'échéance
 * est l'année courante : voir le Python.
 *
 * Chaque événement suit le contrat C.7 (`data/reference/contrats/evenement.yaml`).
 */

import { DateMois } from "./calendrier.js";
import * as chrono from "./chronologie.js";
import { formatFixe } from "./format.js";
import { Fiabilite } from "./serie.js";
import {
  MAJORATION_ENFANTS, abattementsDesPoints, dateDEffet, majorationDuConjoint, partsAvantPlafond,
  partsDeLaMajoration, partsSansAnticipation,
} from "./droit/commun.js";
import * as leCumul from "./droit/cumul.js";
import * as lesDeparts from "./droit/departs.js";
import { foyerEtNet } from "./droit/foyer.js";
import { ageDeLAspa } from "./droit/invalidite.js";
import * as limiteAge from "./droit/limite_age.js";
import * as liquidation from "./droit/liquidation.js";
import * as minimumIeg from "./droit/minimum_ieg.js";
import * as lesProgressives from "./droit/progressive.js";
import {
  MINIMA_REVERSES, dateDesReglesDeLaPensionEue, moisSuivant, reversion,
} from "./droit/reversion.js";
import * as salaireMinimalIeg from "./droit/salaire_minimal_ieg.js";
import * as laSeconde from "./droit/seconde.js";
import { Entree, Journal } from "./journal.js";
import {
  aujourdHui, coefficientServi, faireVivre, foyerALEcheance, majorationsForfaitaires,
} from "./revalorisation.js";
import {
  etatDuDepart, progressiveServie, resultatActuel, resultatDesDeparts,
} from "./scenario-actuel.js";
import * as lesTemporaires from "./droit/temporaire.js";

/** La version du contrat C.7 que `Evenement.donnees` suit. */
export const SCHEMA_VERSION = 1;

/** Un événement (contrat C.7). */
export class Evenement {
  /**
   * `date` : sa date (AAAA-MM-JJ) ; `personnes` : les personnes concernées ;
   * `vise` : ce qu'il vise, un régime, une liquidation, une allocation ;
   * `origine` : `acte`, `simule`, `observe`, `induit` ou `publication` ;
   * `rang` : l'ordre dans la journée.
   */
  constructor({ id, date, personnes, vise, sorte = "depart", origine = "acte",
    condition = null, rang = 0 }) {
    this.id = id;
    this.date = date;
    this.personnes = [...personnes];
    this.vise = vise;
    this.sorte = sorte;
    this.origine = origine;
    this.condition = condition;
    this.rang = rang;
    Object.freeze(this);
  }

  /** L'événement, tel que le contrat C.7 le décrit. */
  donnees() {
    const donnee = {
      schema_version: SCHEMA_VERSION, id: this.id, date: this.date, sorte: this.sorte,
      personnes: [...this.personnes], vise: this.vise, origine: this.origine,
      rang: this.rang,
    };
    if (this.condition !== null) {
      donnee.condition = this.condition;
    }
    return donnee;
  }
}

/**
 * Le départ que la carrière déclare, à sa date d'effet : un acte de la
 * personne, ou le choix du pilote quand la chronologie le dit simulé.
 */
export function departDe(carriere) {
  const date = dateDEffet(carriere);
  if (date === null) {
    return null;
  }
  const fait = carriere.chronologie
    ? chrono.depart(carriere.chronologie, carriere.personne) : null;
  const origine = fait !== null && fait.origine === "simule" ? "simule" : "acte";
  return new Evenement({
    id: `depart_${carriere.personne}`, date, personnes: [carriere.personne],
    vise: { regimes: "tous" }, origine,
  });
}

/** L'échéancier du droit réel, pour une personne. */
/**
 * Les majorations forfaitaires de 1972 à 1982 que les pensions du défunt,
 * prises le jour `depart` ou à leur propre date d'effet, reçoivent après
 * l'année `annee` des montants de la réversion, régime par régime. Voir
 * `_majorations_apres` du Python.
 */
function majorationsApres(moteur, pensions, depart, annee) {
  const fin = `${String(annee).padStart(4, "0")}-12-31`;
  const apres = {};
  for (const pension of pensions) {
    const plusTard = majorationsForfaitaires(moteur, pension, pension.date_effet ?? depart)
      .filter(([jour]) => jour > fin);
    if (plusTard.length > 0) {
      apres[pension.regime] = plusTard;
    }
  }
  return apres;
}

/**
 * Régime par régime, `[la part de la majoration sous son plafond, la même avant lui]` : la
 * réversion prend la sienne sur la seconde, et la borne à la première.
 */
function avecSonPlafond(sousLui, avantLui) {
  return Object.fromEntries(Object.entries(sousLui)
    .map(([regime, part]) => [regime, [part, avantLui[regime]]]));
}

export class Echeancier {
  constructor(simulateur) {
    this.simulateur = simulateur;
    this.moteur = simulateur.scenarioActuel;
    this.journal = new Journal();
    // Ce que chaque sorte d'événement appelle : `liquider`, avec quel motif
    // et quelle nature.
    this.sortes = this.moteur.macro.paquet.sortes_d_evenement;
    // Le scénario 1 à la date d'effet du départ : la liquidation, puis
    // l'ASPA de ce jour-là.
    this.auDepart = null;
    // Le scénario 1 à l'échéance : ce que le droit sert l'année courante.
    this.aujourdhui = null;
    // La réversion que le décès de l'assuré ouvre à son conjoint, quand la
    // chronologie les dit.
    this.reversion = null;
    // La durée d'assurance de l'assuré dans chaque régime, enfants compris,
    // telle que ses départs l'ont comptée : le minimum de la réversion du
    // régime général la proratise (D. 353-1).
    this.dureesAuDepart = {};
    // La retraite progressive que la carrière demande, sa liquidation
    // provisoire, et, ouverte, le plancher que les départs gardent.
    this.progressive = null;
    this.provisoire = null;
    this.plancher = null;
    // Les composantes servies par la retraite progressive, que celles de la
    // pension complète remplacent dans leur lignée.
    this.progressives = new Map();
  }

  /**
   * Les événements de `carriere`, dans l'ordre, puis, s'il y en a une,
   * l'échéance `echeance` (une année), à laquelle les pensions liquidées sont
   * menées. Les services qui passent la limite d'âge s'arrêtent à la radiation
   * (`droit/limite_age.js`).
   */
  parcourir(carriereDonnee, echeance = null) {
    const carriere = limiteAge.radier(this.moteur, carriereDonnee);
    this._progresser(carriere);
    const [departs, demandes] = lesDeparts.departsEtDemandes(this.moteur, carriere);
    if (departs.length > 1 || (departs.length === 1 && !departs[0].unique)) {
      this._partir(carriere, departs);
    } else {
      let evenements = [departDe(carriere)].filter((e) => e !== null);
      if (this.plancher !== null) {
        evenements = evenements.map((e) => new Evenement({
          id: e.id, date: e.date, personnes: e.personnes, vise: e.vise,
          sorte: "pension_definitive", origine: e.origine, condition: e.condition,
          rang: e.rang,
        }));
      }
      evenements.sort((a, b) => (a.date < b.date ? -1 : a.date > b.date ? 1 : a.rang - b.rang));
      for (const evenement of evenements) {
        this._traiter(evenement, carriere);
      }
    }
    if (this.auDepart !== null && this.progressive !== null) {
      this.auDepart.retraite_progressive = progressiveServie(this.moteur, this.progressive,
        this.provisoire, carriere.dateLiquidation);
    }
    if (this.auDepart !== null && demandes.length > 0) {
      this.auDepart.demandes = demandes;
    }
    if (this.auDepart !== null && carriere.conjoint !== null) {
      if (carriere.deces !== null) {
        this._reverser(carriere);
      } else {
        this._reverserALEssai(carriere);
      }
    }
    if (echeance !== null && this.auDepart !== null) {
      this._echeance(carriere, echeance);
    }
    if (this.auDepart !== null && carriere.emploiRetraite !== null) {
      this._cumuler(carriere);
      this._constituer(carriere);
      this._liquiderLesRegimesNouveaux(carriere);
    }
    return this.journal;
  }

  /**
   * Les pensions des régimes que l'activité après le départ ouvre, et qui n'en
   * servaient pas (`droit/seconde.js`) : chacune un départ induit, à sa date,
   * inscrit comme les autres.
   */
  _liquiderLesRegimesNouveaux(carriere) {
    const droits = this.auDepart.droits_apres_depart;
    const contexte = new liquidation.Contexte(this.moteur);
    const liquidations = laSeconde.liquiderLesRegimesNouveaux(this.moteur, carriere,
      this.auDepart, droits, this.auDepart.cumul, contexte, this.journal);
    const pensions = [];
    for (const [date, liquidee] of liquidations) {
      const quand = leCumul.jour(date);
      const evenement = new Evenement({
        id: `depart_${carriere.personne}_${quand}_regimes_nouveaux`, date: quand,
        personnes: [carriere.personne],
        vise: { regimes: liquidee.regimes.map((p) => p.regime) }, origine: "induit",
      });
      this._inscrire(evenement, evenement.id, "evenement", evenement, quand);
      this._inscrire(evenement, `liquidation_${evenement.id}`, "liquidation", liquidee, quand);
      this._composantes(evenement, liquidee,
        new Set(this.auDepart.pensions_par_regime.map((p) => p.regime)));
      for (const p of liquidee.regimes) {
        if (p.montant > 0) {
          pensions.push(new laSeconde.PensionDeRegimeNouveau(p.regime, date, p.montant,
            p.detail, p.capital ?? null));
        }
      }
    }
    if (pensions.length > 0) droits.regimes_nouveaux = pensions;
  }

  /**
   * Les droits de l'activité exercée après le départ (`droit/seconde.js`) :
   * éteints, ou constitués en une nouvelle pension, inscrite à sa date d'effet
   * dans une lignée à elle.
   */
  _constituer(carriere) {
    const droits = laSeconde.droits(this.moteur, carriere, this.auDepart, this.auDepart.cumul);
    this.auDepart.droits_apres_depart = droits;
    const pensions = droits.pensions.filter((p) => p.montant > 0);
    if (pensions.length === 0) return;
    const date = leCumul.jour(pensions[0].date_effet);
    const evenement = new Evenement({
      id: `seconde_pension_${carriere.personne}`, date, personnes: [carriere.personne],
      vise: { regimes: pensions.map((p) => p.regime) }, sorte: "seconde_pension",
    });
    this._inscrire(evenement, evenement.id, "evenement", evenement, date);
    for (const pension of pensions) {
      const ident = `seconde_${pension.regime}`;
      const detail = pension.revenu_annuel_moyen > 0
        ? `nouvelle pension, ${pension.trimestres} trimestres sur un revenu annuel moyen `
          + `de ${formatFixe(pension.revenu_annuel_moyen, 2, true)} €`
        : pension.points === 0
          ? `nouvelle pension, ${pension.trimestres} trimestres sur `
            + `${formatFixe(pension.salaire_mensuel, 2, true)} € par mois`
          : `seconde retraite complémentaire, ${formatFixe(pension.points, 2, true)} points`;
      this._inscrire(evenement, ident, "composante", {
        id: ident, beneficiaire: carriere.personne, regime: pension.regime,
        montant: { annuel: pension.montant, monnaie: "EUR" }, debut: date, detail,
      }, date);
    }
  }

  /**
   * L'activité exercée après le départ (`droit/cumul.js`) : ce que chaque
   * pension en garde, mois par mois, que le résultat du départ porte. Une
   * pension réduite, suspendue ou non due s'inscrit pour les mois où elle
   * l'est, dans sa lignée : voir le Python.
   */
  _cumuler(carriere) {
    const pensionsDe = (annee) => {
      const vivante = faireVivre(this.simulateur, carriere, this.auDepart, annee);
      const pensions = {};
      for (const regime of vivante.regimes) pensions[regime.regime] = regime.aujourd_hui;
      return [pensions, vivante.majoration_servie, vivante.mensuel_decembre_2019];
    };
    const cumul = leCumul.cumuler(this.moteur, carriere, this.auDepart, pensionsDe,
      this.simulateur.parametres.annee_courante);
    this.auDepart.cumul = cumul;
    const emploi = carriere.emploiRetraite;
    const debut = new Evenement({
      id: `emploi_retraite_${carriere.personne}`, date: leCumul.jour(cumul.debut),
      personnes: [carriere.personne],
      vise: { periode: "emploi_retraite", affiliation: emploi.affiliation,
        employeur: emploi.employeur },
      sorte: "debut_de_periode",
    });
    this._inscrire(debut, debut.id, "evenement", debut, debut.date);
    for (const tranche of cumul.tranches) {
      const depuis = leCumul.jour(tranche.debut);
      const jusqua = leCumul.jour(tranche.fin);
      for (const pension of tranche.par_regime) {
        if (pension.reduction <= 0) continue;
        const ident = `cumul_${pension.regime}_${depuis}`;
        this.journal.inscrire(new Entree({
          id: ident, evenement: debut.id, inscriteLe: debut.date, debut: depuis, fin: jusqua,
          sorte: "composante",
          contenu: {
            id: ident, regime: pension.regime,
            montant: { annuel: (pension.montant - pension.reduction) * 12.0, monnaie: "EUR" },
            debut: depuis, fin: jusqua,
            detail: `cumul emploi-retraite, ${pension.statut} (${pension.regle}) : `
              + `${formatFixe(pension.reduction, 2, true)} € par mois non servis`,
          },
          remplace: `pension_${pension.regime}`,
        }));
      }
    }
    const fin = new Evenement({
      id: `fin_emploi_retraite_${carriere.personne}`, date: leCumul.jour(cumul.fin),
      personnes: [carriere.personne], vise: { periode: "emploi_retraite" },
      sorte: "fin_de_periode",
    });
    this._inscrire(fin, fin.id, "evenement", fin, fin.date);
  }

  /**
   * Le décès de l'assuré, puis la réversion qu'il ouvre à son conjoint, dans
   * les régimes de sa liquidation (§ 7.3) : sa pension y est menée jusqu'à
   * l'année du décès — l'année courante pour un décès à venir, où s'arrêtent
   * les revalorisations publiées ; jamais avant le départ, dont les montants
   * sont les euros. Mort avant son départ, l'assuré n'a pas de pension : la
   * réversion lit celle qu'il « eût obtenue » à son décès
   * (`_pensionsEuesAuDeces`).
   */
  _reverser(carriere) {
    const deces = new Evenement({
      id: `deces_${carriere.personne}`, date: carriere.deces,
      personnes: [carriere.personne], vise: {}, sorte: "deces",
    });
    this._inscrire(deces, deces.id, "evenement", deces, deces.date);
    const avantLeDepart = carriere.deces < dateDEffet(carriere);
    let annee;
    let pensions;
    let enCapital;
    let majorations;
    let minima;
    let maxima;
    let durees;
    let apres;
    let sansAnticipation;
    if (avantLeDepart) {
      [annee, pensions, enCapital, majorations, minima, maxima, durees, apres,
        sansAnticipation] = this._pensionsEuesAuDeces(carriere, deces);
    } else {
      [annee, pensions, enCapital, majorations, minima, maxima, apres, sansAnticipation] = (
        this._pensionsAuDeces(carriere, carriere.deces));
      durees = this.dureesAuDepart;
    }
    // Mort avant son départ, le défunt n'a pas d'abattement : `au_deces`.
    this.reversion = reversion(this.moteur, pensions, carriere, annee, null, enCapital,
      majorations, durees, minima, maxima, avantLeDepart, apres, sansAnticipation,
      avantLeDepart ? null : this._pensionsDuDepart(),
      avantLeDepart ? null : abattementsDesPoints(this.auDepart.pensions_par_regime));
    const survivant = carriere.conjoint.personne;
    const evenement = new Evenement({
      id: `reversion_${survivant}`, date: moisSuivant(carriere.deces),
      personnes: [survivant], vise: { regimes: "du défunt" }, sorte: "reversion",
    });
    this._inscrire(evenement, evenement.id, "evenement", evenement, evenement.date);
    this._inscrire(evenement, `liquidation_${evenement.id}`, "reversion", this.reversion,
      evenement.date);
  }

  /**
   * Sans décès déclaré, la réversion d'un décès supposé juste après le départ,
   * ou au 1er janvier de l'année courante pour qui est déjà parti (présomption
   * `deces_apres_le_depart`) : ce que le conjoint recevrait. Elle ne
   * s'inscrit pas au journal, qui ne tient que ce qui arrive.
   */
  _reverserALEssai(carriere) {
    const liquidation = carriere.dateLiquidation;
    const depart = `${String(liquidation.annee).padStart(4, "0")}-`
      + `${String(liquidation.mois).padStart(2, "0")}-01`;
    const courante = `${String(this.simulateur.parametres.annee_courante).padStart(4, "0")}-01-01`;
    const deces = depart > courante ? depart : courante;
    const [annee, pensions, enCapital, majorations, minima, maxima, apres, sansAnticipation] = (
      this._pensionsAuDeces(carriere, deces));
    this.reversion = reversion(this.moteur, pensions, carriere, annee, deces, enCapital,
      majorations, this.dureesAuDepart, minima, maxima, false, apres, sansAnticipation,
      this._pensionsDuDepart(), abattementsDesPoints(this.auDepart.pensions_par_regime));
  }

  /** La pension de chaque régime au départ, en euros de sa date d'effet. */
  _pensionsDuDepart() {
    return Object.fromEntries(this.auDepart.pensions_par_regime
      .map((p) => [p.regime, p.montant]));
  }

  /**
   * Les pensions que l'assuré mort avant son départ « eût obtenues » à son
   * décès, et ce que `_pensionsAuDeces` en dit pour une pension servie, plus
   * les durées qui proratisent le minimum : une liquidation fictive, sur la
   * carrière arrêtée au premier jour du trimestre civil du décès, sans décote
   * ni coefficient d'anticipation (`Carriere.arreteeAuDeces`), inscrite au
   * journal sous le décès, sans composantes. Voir le Python.
   */
  _pensionsEuesAuDeces(carriere, deces) {
    const annee = Number(carriere.deces.slice(0, 4));
    const mois = Number(carriere.deces.slice(5, 7));
    const debut = new DateMois(annee, 3 * Math.floor((mois - 1) / 3) + 1);
    const auDeces = `${String(annee).padStart(4, "0")}-${String(debut.mois).padStart(2, "0")}-01`;
    const liquiderAu = (dateEffet, id, arretee) => {
      const demande = new liquidation.Demande({
        personne: carriere.personne, dateEffet, evenement: "deces",
        dateEvenement: carriere.deces, motif: "reversion", nature: "fictive",
      });
      const resultat = liquidation.liquider(
        demande, new liquidation.Etat(arretee, this.journal),
        new liquidation.Contexte(this.moteur));
      this._inscrire(deces, id, "liquidation", resultat, deces.date);
      return resultat;
    };
    const eues = this._lirePensionsEues(liquiderAu(auDeces, `liquidation_${deces.id}`,
      carriere.arreteeAuDeces(debut)),
      auDeces, annee, 1.0, Fiabilite.CERTIFIEE, carriere.deces);
    /** Prend d'`autres`, une lecture des mêmes pensions, ce qu'elle dit des régimes `retenus`. */
    const reprendre = (autres, retenus) => {
      const lues = new Map(autres.pensions.map((pension) => [pension[0], pension]));
      eues.pensions = eues.pensions.map((pension) => (retenus(pension[0])
        && lues.has(pension[0]) ? lues.get(pension[0]) : pension));
      for (const cle of ["majorations", "minima", "maxima", "durees", "apres",
        "sansAnticipation"]) {
        for (const regime of Object.keys(eues[cle])) {
          if (retenus(regime)) delete eues[cle][regime];
        }
        for (const [regime, valeur] of Object.entries(autres[cle])) {
          if (retenus(regime)) eues[cle][regime] = valeur;
        }
      }
    };
    // Du 1er janvier 1974 au 30 juin 2004, la pension principale du régime
    // général se prend aux règles de la date d'effet de la réversion, et non du
    // décès, sur la même carrière, au même taux de l'inaptitude (décret
    // n° 45-0179, article 81 b ; R. 353-3) : liquidée à cette date, elle est
    // ramenée aux montants du décès par la revalorisation des pensions qui les
    // sépare. Voir le Python.
    const regles = dateDesReglesDeLaPensionEue(this.moteur, carriere);
    if (regles !== null && regles > auDeces) {
      const [coefficient, fiabilite] = this.moteur.revalorisationsPensions.generale(
        auDeces, regles, false, null);
      const aLEffet = this._lirePensionsEues(
        liquiderAu(regles, `liquidation_regles_${deces.id}`,
          carriere.arreteeAuDeces(debut, new DateMois(Number(regles.slice(0, 4)),
            Number(regles.slice(5, 7))))),
        regles, annee, coefficient, fiabilite, carriere.deces);
      const table = this.moteur.reversions;
      reprendre(aLEffet, (regime) => table.ficheDuRegime(regime)?.id === "reversion");
    }
    const obtenues = this._pensionsObtenuesAvantLeDeces(carriere);
    if (obtenues !== null) reprendre(obtenues, (regime) => obtenues.regimes.has(regime));
    return [annee, eues.pensions, obtenues?.enCapital ?? new Set(), eues.majorations,
      eues.minima, eues.maxima, eues.durees, eues.apres, eues.sansAnticipation];
  }

  /**
   * Les pensions que l'assuré mort avant son départ touchait déjà, telles que la réversion les
   * lit : la militaire de qui a pris un autre emploi, celle demandée plus tôt. Il les a
   * « obtenue[s] » (L. 38 du code des pensions) dès lors qu'elles se sont ouvertes au plus tard
   * le mois de sa mort : elles sont celles d'un départ ce mois-là, menées à son année. `null`
   * s'il n'en touchait aucune.
   */
  _pensionsObtenuesAvantLeDeces(carriere) {
    const mois = new DateMois(Number(carriere.deces.slice(0, 4)),
      Number(carriere.deces.slice(5, 7)));
    const regimes = new Set(lesDeparts.departs(this.moteur, carriere)
      .filter((d) => !d.unique && d.date.rang <= mois.rang).flatMap((d) => [...d.regimes]));
    if (regimes.size === 0) return null;
    const partie = carriere.liquideeAu(mois);
    const departs = lesDeparts.departs(this.moteur, partie);
    const echeancier = new Echeancier(this.simulateur);
    if (departs.length === 1 && departs[0].unique) {
      echeancier._traiter(departDe(partie), partie);
    } else {
      echeancier._partir(partie, departs);
    }
    const [, pensions, capitaux, majorations, minima, maxima, apres, sansAnticipation] = (
      echeancier._pensionsAuDeces(partie, carriere.deces));
    return { regimes, pensions, majorations, minima, maxima, apres, sansAnticipation,
      enCapital: new Set([...capitaux].filter((regime) => regimes.has(regime))),
      durees: echeancier.dureesAuDepart };
  }

  /**
   * Ce que la réversion lit d'une liquidation fictive datée `dateEffet` : ses
   * pensions, sans la majoration pour conjoint à charge, la part de sa
   * majoration pour enfants, de son minimum et de son maximum dans chacune,
   * ses durées, les majorations forfaitaires venues après jusqu'à l'année des
   * montants, sa majoration sans coefficient d'anticipation ; les montants
   * divisés par `coefficient`, et relevés comme leur pension l'est à la réversion
   * du mort le jour `deces`. Voir `_lire_pensions_eues` du Python.
   */
  _lirePensionsEues(resultat, dateEffet, annee, coefficient, fiabilite, deces) {
    const { releves, suites } = this._auSalaireMinimal(resultat.regimes, deces, deces);
    const lu = (regime, montant) => montant * (releves.get(regime) ?? 1.0) / coefficient;
    const pensions = resultat.regimes.map((p) => [p.regime,
      lu(p.regime, p.montant - majorationDuConjoint(p.conjoint, dateEffet)
        - (p.majoration_des_conjoints ?? 0.0)),
      Math.min(p.fiabilite, fiabilite), suites.get(p.regime)]);
    const parts = (entrees) => {
      const cumul = new Map();
      for (const [regime, part] of entrees) {
        cumul.set(regime, (cumul.get(regime) ?? 0.0) + lu(regime, part));
      }
      return Object.fromEntries([...cumul].filter(([, part]) => part));
    };
    const maxima = {};
    for (const p of resultat.regimes) {
      const ecretement = p.ecretement_du_maximum ?? 0.0;
      const surcote = p.surcote ?? 0.0;
      const coefficientDuMaximum = p.coefficient_du_maximum ?? 1.0;
      if (ecretement || surcote || coefficientDuMaximum !== 1.0) {
        maxima[p.regime] = [lu(p.regime, ecretement), lu(p.regime, surcote),
          coefficientDuMaximum];
      }
    }
    return {
      pensions,
      majorations: parts(partsDeLaMajoration(resultat.avantages, null, false)),
      minima: parts(resultat.avantages
        .filter((avantage) => MINIMA_REVERSES.includes(avantage.code))
        .flatMap((avantage) => avantage.par_regime ?? [])),
      maxima,
      durees: Object.fromEntries(resultat.releve.durees.trimestresParRegime),
      apres: majorationsApres(this.moteur, resultat.regimes, dateEffet, annee),
      sansAnticipation: avecSonPlafond(parts(partsSansAnticipation(resultat.avantages)),
        parts(partsAvantPlafond(resultat.avantages))),
    };
  }

  /**
   * Ce que le salaire minimal des industries électriques et gazières fait de ces pensions, lues au
   * jour `lueLe`, à la réversion du mort le jour `deces` : `releves`, ce par quoi elle multiplie
   * chacune à son effet — elle l'a depuis 2017 même quand l'agent n'y avait pas droit —, et
   * `suites`, ce qu'en fait ensuite chaque relèvement. Un et rien, partout ailleurs.
   */
  _auSalaireMinimal(pensions, deces, lueLe) {
    const effet = moisSuivant(deces);
    return {
      releves: new Map(pensions.map((p) => [p.regime,
        salaireMinimalIeg.aLaReversion(this.moteur, p, effet)
          * salaireMinimalIeg.depuis(p, lueLe, effet)])),
      suites: new Map(pensions.map((p) => [p.regime, salaireMinimalIeg.apres(p, effet)])),
    };
  }

  /**
   * Les pensions du défunt menées à l'année du décès — l'année courante pour
   * un décès à venir, jamais avant le départ ; celle d'un fonctionnaire, au jour
   * de sa mort (`faireVivre`) —, cette année, les régimes qui
   * lui ont versé leur droit en capital avant son décès, sa majoration pour
   * enfants, régime par régime, menée comme la pension qui la porte, et de même
   * la part de chaque pension que le minimum contributif y ajoute ; enfin,
   * régime par régime, ce que le maximum des pensions en a retiré et ce que la
   * surcote y ajoute, menés de même, et le coefficient qui multiplie son
   * maximum.
   */
  _pensionsAuDeces(carriere, deces) {
    const annee = Math.max(carriere.anneeLiquidation, Math.min(
      Number(deces.slice(0, 4)), this.simulateur.parametres.annee_courante));
    const vivante = faireVivre(this.simulateur, carriere, this.auDepart, annee, { deces });
    const { releves, suites } = this._auSalaireMinimal(
      this.auDepart.pensions_par_regime, deces, `${annee}-12-31`);
    const menee = (r) => coefficientServi(r) * releves.get(r.regime);
    // Ni la majoration du commerçant dont le conjoint a l'âge, menée comme la
    // pension qui la porte (fiche organic_conjoints_prestations), ni le minimum
    // des industries électriques et gazières : la réversion a le sien.
    const horsReversion = new Map(this.auDepart.pensions_par_regime
      .map((p) => [p.regime, (p.majoration_des_conjoints ?? 0.0)
        + (p.minimum_ieg ?? 0.0) * minimumIeg.surLeDepart(p)]));
    const servies = vivante.regimes.map(
      // La réversion lit la pension sans la majoration pour conjoint à charge,
      // celle que la liquidation à nouveau sert depuis son jour — à
      // Mayotte, la pension principale de 2003 (décret n° 2003-589,
      // article 17), non celle de 1987 —, et la bonification des navigants au
      // plafond de l'échéance.
      (r) => [r.regime, (r.conjoint_au_depart
        ? (r.au_depart - r.conjoint_au_depart) * menee(r)
        : r.au_depart * menee(r)) + (r.a_nouveau ?? 0.0) + (r.bonification ?? 0.0)
        - (horsReversion.get(r.regime) ?? 0.0) * menee(r),
      r.fiabilite, suites.get(r.regime)]);
    // Une pension qu'un régime ne sert pas encore au décès est celle que le
    // défunt « eût obtenue » : la réversion la lit, au montant du départ
    // déclaré (`droit/departs.js`). Celle qu'il sert déjà, quand elle a été
    // versée en une fois, est soldée : le RAFP ne la reverse pas.
    const vues = new Set(servies.map(([regime]) => regime));
    const enCapital = new Set(this.auDepart.pensions_par_regime
      .filter((p) => p.capital !== undefined && p.capital !== null && vues.has(p.regime))
      .map((p) => p.regime));
    // La majoration pour enfants est hors des pensions de régime, le minimum
    // contributif dedans : la part de l'une et de l'autre dans chaque régime
    // (`par_regime`), en euros du départ, suit le rapport de la pension servie
    // à celle du départ — celle des enfants à charge n'en est pas : elle ne se
    // reverse pas.
    const auDepart = new Map(this.auDepart.pensions_par_regime.map((p) => [p.regime, p.montant]));
    const mener = (parts) => {
      const resultat = {};
      for (const r of vivante.regimes) {
        if (parts.get(r.regime) && auDepart.get(r.regime)) {
          resultat[r.regime] = parts.get(r.regime) * r.au_depart * menee(r)
            / auDepart.get(r.regime);
        }
      }
      for (const p of this.auDepart.pensions_par_regime) {
        if (!vues.has(p.regime) && parts.get(p.regime)) {
          resultat[p.regime] = parts.get(p.regime) * releves.get(p.regime);
        }
      }
      return resultat;
    };
    const menerLesParts = (entrees) => {
      const parts = new Map();
      for (const [regime, part] of entrees) {
        parts.set(regime, (parts.get(regime) ?? 0.0) + part);
      }
      return mener(parts);
    };
    const menees = (code) => menerLesParts(code === MAJORATION_ENFANTS
      ? partsDeLaMajoration(this.auDepart.avantages_appliques, null, false)
      : this.auDepart.avantages_appliques.filter((avantage) => avantage.code === code)
        .flatMap((avantage) => avantage.par_regime ?? []));
    // Ce que le maximum des pensions a retiré de chacune, et ce que la surcote
    // y ajoute, aux euros du départ, sont menés comme elle ; le coefficient de
    // l'ajournement, qui multiplie son maximum, reste le sien.
    const departs = this.auDepart.pensions_par_regime;
    const ecretements = mener(new Map(departs.map(
      (p) => [p.regime, p.ecretement_du_maximum ?? 0.0])));
    const surcotes = mener(new Map(departs.map((p) => [p.regime, p.surcote ?? 0.0])));
    const maxima = {};
    for (const p of departs) {
      const coefficient = p.coefficient_du_maximum ?? 1.0;
      if (p.regime in ecretements || p.regime in surcotes || coefficient !== 1.0) {
        maxima[p.regime] = [ecretements[p.regime] ?? 0.0, surcotes[p.regime] ?? 0.0,
          coefficient];
      }
    }
    // La part que chaque minimum reversé ajoute à la pension, menée de même.
    const minima = Object.assign({}, ...MINIMA_REVERSES.map((code) => menees(code)));
    // La majoration pour enfants sans le coefficient d'anticipation du défunt,
    // que la réversion reprend quand sa version le dit, menée de même.
    const sansAnticipation = avecSonPlafond(
      menerLesParts(partsSansAnticipation(this.auDepart.avantages_appliques)),
      menerLesParts(partsAvantPlafond(this.auDepart.avantages_appliques)));
    return [annee, [...servies, ...this.auDepart.pensions_par_regime
      .filter((p) => !vues.has(p.regime))
      .map((p) => [p.regime, (p.montant - (p.minimum_ieg ?? 0.0)) * releves.get(p.regime),
        p.fiabilite, suites.get(p.regime)])], enCapital,
    menees(MAJORATION_ENFANTS), minima, maxima,
    majorationsApres(this.moteur, departs, `${String(carriere.dateLiquidation.annee)
      .padStart(4, "0")}-${String(carriere.dateLiquidation.mois).padStart(2, "0")}-01`, annee),
    sansAnticipation];
  }

  /**
   * La retraite progressive que la carrière demande : examinée, et, ouverte,
   * liquidée à titre provisoire et inscrite, chaque composante pour la
   * fraction qu'elle sert (`droit/progressive.js`).
   */
  _progresser(carriere) {
    let progressive = lesProgressives.examiner(this.moteur, carriere);
    this.progressive = progressive;
    if (progressive === null || !progressive.ouverte) {
      return;
    }
    const contexte = new liquidation.Contexte(this.moteur);
    const provisoire = lesProgressives.liquider(this.moteur, carriere, contexte, progressive,
      this.journal);
    progressive = lesProgressives.avecLaDuree(progressive, provisoire);
    this.progressive = progressive;
    this.provisoire = provisoire;
    if (!progressive.ouverte) {
      return;
    }
    this.plancher = [progressive, provisoire];
    const evenement = new Evenement({
      id: `retraite_progressive_${carriere.personne}`, date: progressive.dateEffet,
      personnes: [carriere.personne], vise: { regimes: [...progressive.regimes].sort() },
      sorte: "retraite_progressive",
    });
    this._inscrire(evenement, evenement.id, "evenement", evenement, evenement.date);
    this._inscrire(evenement, `liquidation_${evenement.id}`, "liquidation", provisoire,
      evenement.date);
    const pourcent = formatFixe(progressive.fraction * 100, 0);
    for (const composante of provisoire.composantes()) {
      const entiere = composante.montant.annuel;
      const servie = {
        ...composante,
        id: `progressive_${composante.id}`,
        montant: { annuel: entiere * progressive.fraction, monnaie: "EUR" },
        detail: `${composante.detail} ; retraite progressive : ${pourcent} % de `
          + `${formatFixe(entiere, 2, true)} €`,
      };
      this._inscrire(evenement, servie.id, "composante", servie, evenement.date);
      const cle = composante.id.startsWith("majoration_enfants")
        ? "majoration_enfants" : composante.id;
      this.progressives.set(cle, servie.id);
    }
  }

  /**
   * Les composantes d'une liquidation définitive, inscrites : celles qu'une
   * retraite progressive servait déjà sont remplacées dans leur lignée.
   * `servis` : les régimes du départ, quand celles-ci s'ouvrent après lui. L'État qui
   * paie déjà la pension militaire peut devoir ensuite la civile, sous le même code :
   * elle porte sa date ; et leur majoration pour enfants, qu'un régime du départ peut
   * servir le même mois, dit qu'elle est la leur.
   */
  _composantes(evenement, resultat, servis = new Set()) {
    for (const composante of resultat.composantes()) {
      const cle = composante.id.startsWith("majoration_enfants")
        ? "majoration_enfants" : composante.id;
      const remplace = this.progressives.get(cle) ?? null;
      this.progressives.delete(cle);
      let { id } = composante;
      if (servis.has(composante.regime)) id = `${id}_${evenement.date}`;
      else if (servis.size > 0 && cle === "majoration_enfants") id = `${id}_regimes_nouveaux`;
      this._inscrire(evenement, id, "composante", { ...composante, id }, evenement.date,
        remplace);
    }
  }

  _traiter(evenement, carriere) {
    const sorte = this.sortes[evenement.sorte];
    this._inscrire(evenement, evenement.id, "evenement", evenement, evenement.date);
    if (!sorte.liquider) {
      return;
    }
    const demande = new liquidation.Demande({
      personne: evenement.personnes[0], dateEffet: evenement.date,
      evenement: evenement.sorte, dateEvenement: evenement.date,
      motif: sorte.motif ?? "vieillesse", nature: sorte.nature ?? "definitive",
    });
    const contexte = new liquidation.Contexte(this.moteur);
    const resultat = liquidation.liquider(
      demande, etatDuDepart(this.moteur, carriere, this.plancher, this.journal), contexte);
    const liquidee = resultat.carriere;
    const foyer = foyerEtNet(
      this.moteur, liquidee.personne, evenement.date, liquidee.anneeLiquidation,
      resultat.total, (liquidee.age_liquidation || 0.0) >= ageDeLAspa(this.moteur, liquidee),
      contexte, liquidee, resultat.regimes);
    this.auDepart = resultatActuel(resultat, foyer);
    // Les prestations temporaires, à côté de la pension (`droit/temporaire.js`).
    this.auDepart.prestations_temporaires = lesTemporaires.servir(
      this.moteur, carriere, this.auDepart);
    this.dureesAuDepart = Object.fromEntries(resultat.releve.durees.trimestresParRegime);
    this._inscrire(evenement, `liquidation_${evenement.id}`, "liquidation", resultat,
      evenement.date);
    this._composantes(evenement, resultat);
    this._inscrire(evenement, `foyer_${evenement.id}`, "foyer", foyer, evenement.date);
  }

  /**
   * Un départ par date, quand les régimes ne liquident pas tous ensemble :
   * chacun liquide ses régimes, en voyant servies les pensions des précédents,
   * et s'inscrit au journal ; le scénario 1 du départ déclaré les réunit
   * (`resultatDesDeparts`), l'ASPA de ce jour-là comprise.
   */
  _partir(carriere, departs) {
    const declare = departDe(carriere);
    const contexte = new liquidation.Contexte(this.moteur);
    const liquidations = lesDeparts.liquiderLesDeparts(
      this.moteur, carriere, contexte, "definitive", departs, this.journal, this.plancher);
    departs.forEach((depart, rang) => {
      const resultat = liquidations[rang];
      const evenement = new Evenement({
        id: `depart_${carriere.personne}_${depart.dateEffet}`, date: depart.dateEffet,
        personnes: [carriere.personne], vise: { regimes: [...depart.regimes].sort() },
        // Le départ déclaré est un acte, comme la date qu'une personne
        // demande ; les autres dates, la présomption depart_de_chaque_regime
        // les induit.
        origine: depart.dateEffet === declare.date ? declare.origine
          : depart.motif === lesDeparts.MOTIF_DEMANDE ? "acte" : "induit",
      });
      this._inscrire(evenement, evenement.id, "evenement", evenement, evenement.date);
      this._inscrire(evenement, `liquidation_${evenement.id}`, "liquidation", resultat,
        evenement.date);
      this._composantes(evenement, resultat);
    });
    this.auDepart = resultatDesDeparts(this.moteur, carriere, departs, liquidations, contexte,
      this.plancher);
    this.auDepart.prestations_temporaires = lesTemporaires.servir(
      this.moteur, carriere, this.auDepart);
    // Chaque départ compte les durées de ses régimes : la plus longue que l'un
    // d'eux a comptée dans un régime est la sienne.
    this.dureesAuDepart = {};
    for (const resultat of liquidations) {
      for (const [code, trimestres] of resultat.releve.durees.trimestresParRegime) {
        this.dureesAuDepart[code] = Math.max(this.dureesAuDepart[code] ?? 0, trimestres);
      }
    }
    const pensions = this.auDepart.pensions_par_regime
      .reduce((somme, p) => somme + p.montant, 0.0);
    const majoration = this.auDepart.avantages_appliques
      .filter((a) => a.code === "majoration_enfants")
      .reduce((somme, a) => somme + a.montant, 0.0);
    const foyer = foyerEtNet(
      this.moteur, carriere.personne, declare.date, carriere.anneeLiquidation,
      pensions + majoration,
      (carriere.age_liquidation || 0.0) >= ageDeLAspa(this.moteur, carriere), contexte,
      carriere, this.auDepart.pensions_par_regime);
    this._inscrire(declare, `foyer_${declare.id}`, "foyer", foyer, declare.date);
  }

  /**
   * Faire vivre, puis foyer et net, à l'échéance : les composantes
   * revalorisées remplacent celles du départ, dans leur lignée.
   */
  _echeance(carriere, annee) {
    const date = `${String(annee).padStart(4, "0")}-12-31`;
    const ident = `echeance_${annee}`;
    const vivante = faireVivre(this.simulateur, carriere, this.auDepart, annee);
    const foyer = foyerALEcheance(this.simulateur, carriere, vivante, this.auDepart);
    this.aujourdhui = aujourdHui(vivante, foyer, this.auDepart);
    this._majorer(carriere, vivante);
    this._relever(carriere, vivante);
    this.journal.inscrire(new Entree({
      id: `revalorisation_${annee}`, evenement: ident, inscriteLe: date, debut: date,
      sorte: "revalorisation", contenu: vivante,
    }));
    for (const regime of vivante.regimes) {
      const origine = `pension_${regime.regime}`;
      let detail = `× ${regime.coefficient.toFixed(6)}, règle ${regime.regle}`;
      if (regime.minoration > 0) {
        const pourCent = (taux) => `${Number((taux * 100).toFixed(1))}%`;
        detail += `, minoration de ${pourCent(regime.minoration_au_depart)} au départ et de `
          + `${pourCent(regime.minoration)} à l'échéance`;
      }
      if ((regime.plancher_non_majore ?? 0.0) > 0) {
        detail += ", plancher sans les majorations forfaitaires de 1972 à 1982 "
          + `(− ${formatFixe(regime.plancher_non_majore, 2, true)} €)`;
      }
      if (regime.maximum_du_jour) {
        detail += ", pension entière majorée, sous le maximum du jour de sa "
          + "dernière majoration forfaitaire "
          + `(${regime.maximum_du_jour > 0 ? "+" : "−"} `
          + `${formatFixe(Math.abs(regime.maximum_du_jour), 2, true)} €)`;
      }
      if ((regime.majoration ?? 0.0) > 0) {
        detail += ", majoration exceptionnelle de 2023 comprise "
          + `(${formatFixe(regime.majoration, 2, true)} €)`;
      }
      if ((regime.relevement ?? 0.0) > 0) {
        detail += ", relèvement de septembre 2023 compris "
          + `(${formatFixe(regime.relevement, 2, true)} €)`;
      }
      if (regime.plans) {
        detail += ", plans de revalorisation révisés compris "
          + `(${formatFixe(regime.plans, 2, true)} €)`;
      }
      if ((regime.pmr ?? 0.0) > 0) {
        detail += ", pension majorée de référence de 2009 comprise "
          + `(${formatFixe(regime.pmr, 2, true)} €)`;
      }
      this.journal.inscrire(new Entree({
        id: `${origine}_${annee}`, evenement: ident, inscriteLe: date, debut: date,
        sorte: "composante",
        contenu: {
          id: `${origine}_${annee}`, regime: regime.regime,
          montant: { annuel: regime.aujourd_hui, monnaie: "EUR" }, debut: date,
          detail,
        },
        remplace: origine,
      }));
    }
    const depart = [...this.journal].find((e) => e.sorte === "foyer");
    this.journal.inscrire(new Entree({
      id: `foyer_${annee}`, evenement: ident, inscriteLe: date, debut: date,
      sorte: "foyer", contenu: foyer, remplace: depart.id,
    }));
  }

  /**
   * La majoration exceptionnelle des petites pensions, que « faire vivre » a
   * calculée : un début de composante, que la loi induit, au mois où elle est
   * due — ou à celui de sa révision —, chaque majoration servie inscrite à son
   * montant de ce mois-là. Voir `_majorer` du Python.
   */
  _majorer(carriere, vivante) {
    const servies = (vivante.majorations ?? []).filter((m) => m.servie > 0);
    if (servies.length === 0) return;
    const quand = servies[0].date;
    const evenement = new Evenement({
      id: `majoration_exceptionnelle_${carriere.personne}`, date: quand,
      personnes: [carriere.personne], vise: { regimes: servies.map((m) => m.regime) },
      sorte: "debut_de_composante", origine: "induit",
    });
    this._inscrire(evenement, evenement.id, "evenement", evenement, quand);
    for (const majoration of servies) {
      const ident = `majoration_exceptionnelle_${majoration.regime}`;
      this._inscrire(evenement, ident, "composante", {
        id: ident, beneficiaire: carriere.personne, regime: majoration.regime,
        montant: { annuel: majoration.servie * 12.0, monnaie: "EUR" }, debut: quand,
        detail: "majoration exceptionnelle des petites pensions (loi n° 2023-270, "
          + `article 18, V) : ${formatFixe(majoration.theorique, 2, true)} € par mois `
          + "au prorata de la durée cotisée, "
          + `${formatFixe(majoration.servie, 2, true)} € sous les plafonds`,
      }, quand);
    }
  }

  /**
   * Le relèvement des exploitants de septembre 2023, que « faire vivre » a
   * calculé : un début de composante, que la loi induit, ce jour-là, les points
   * gratuits et ceux du complément à leur valeur de ce jour. Voir `_relever` du
   * Python.
   */
  _relever(carriere, vivante) {
    const relevement = vivante.relevement ?? null;
    if (relevement === null) return;
    const evenement = new Evenement({
      id: `relevement_des_exploitants_${carriere.personne}`, date: relevement.date,
      personnes: [carriere.personne], vise: { regimes: ["msa_rco"] },
      sorte: "debut_de_composante", origine: "induit",
    });
    this._inscrire(evenement, evenement.id, "evenement", evenement, relevement.date);
    const points = relevement.points_gratuits + relevement.points_complement;
    this._inscrire(evenement, "relevement_msa_rco", "composante", {
      id: "relevement_msa_rco", beneficiaire: carriere.personne, regime: "msa_rco",
      montant: { annuel: points * relevement.valeur_point, monnaie: "EUR" },
      debut: relevement.date,
      detail: "relèvement des pensions prises avant le 1er septembre 2023 (loi "
        + `n° 2023-270, article 18, VI) : ${formatFixe(relevement.points_gratuits, 2, true)} `
        + `points gratuits et ${formatFixe(relevement.points_complement, 0, true)} points de `
        + "complément différentiel, au SMIC net agricole de "
        + `${formatFixe(relevement.smic_net, 4)} €`,
    }, relevement.date);
  }

  _inscrire(evenement, ident, sorte, contenu, debut, remplace = null) {
    this.journal.inscrire(new Entree({
      id: ident, evenement: evenement.id, inscriteLe: evenement.date, debut, sorte,
      contenu, remplace,
    }));
  }
}
