import { DateMois, MOIS_PAR_AN, premierMoisDepuis } from "./calendrier.js";
import { anneesRevolues } from "./chronologie.js";
import { PENSION_MILITAIRE, estAPart } from "./pension-militaire.js";
import { Fiabilite, fiabiliteDepuisTexte } from "./serie.js";
import { applicable } from "./versions.js";
import {
  enVigueurAuJour, premierJanvier, tranchesDeLAnnee,
} from "./axes.js";

/**
 * Durée d'assurance requise pour le taux plein, PAR GÉNÉRATION.
 *
 * Depuis la loi du 22 juillet 1993, l'exigence est indexée sur l'année de
 * NAISSANCE et non sur l'année de liquidation : deux assurés qui liquident le
 * même jour n'ont pas la même durée requise s'ils ne sont pas de la même
 * génération.
 */
export class TableParGeneration {
  constructor(table) {
    this._table = table ?? {};
    this._generations = Object.keys(this._table).map(Number).sort((a, b) => a - b);
  }

  /**
   * Lecture en escalier : la valeur d'une génération non renseignée est celle
   * de la dernière renseignée avant elle, et la dernière du fichier vaut pour
   * toutes les suivantes. En deçà de la première, `null` : le paramètre ne
   * dépendait pas encore de la génération.
   *
   * @returns {[number, number] | null} valeur et fiabilité.
   */
  valeur(generation) {
    if (this._generations.length === 0 || generation < this._generations[0]) {
      return null;
    }
    let applicable = this._generations[0];
    for (const candidate of this._generations) {
      if (candidate > generation) {
        break;
      }
      applicable = candidate;
    }
    return this._table[String(applicable)];
  }
}

/**
 * Les nés de 1953 à 1955 partis avant le décret de leur génération : la durée
 * de la génération 1952 pour une demande d'avant 2011, que le modèle, sans
 * date de demande, lit jusqu'à une pension prenant effet au 1er juin 2011
 * (circulaire Cnav 2011/25) ; 165 aux nés en 1955 jusqu'au décret n° 2011-916,
 * en vigueur le 3 août 2011. [première génération, génération suivante, dernière
 * date d'effet, trimestres], lus dans l'ordre. C'est une pratique de la caisse,
 * non le texte, que la version `loi_de_2003` de la fiche ne porte pas : elle
 * reste ici, au cliquet des constantes datées, jusqu'à ce que le contrat des
 * fiches sache dire une version restreinte aux régimes alignés (note de
 * décision 0009, étape 3).
 */
export const DUREES_AVANT_LE_DECRET = [
  [1953, 1956, [2011, 6], 164],
  [1955, 1956, [2011, 8], 165],
];

/**
 * Durée requise propre à un régime spécial, par génération.
 *
 * La SNCF, la RATP et les IEG écrivent chacune leur table dans leur texte, et la
 * suspension de 2026, qui a abaissé la table commune, ne les a pas touchées. La
 * table de la SNCF porte en plus ce que le II de l'article 35 du décret
 * n° 2008-639 retranche à la durée requise pour compter la décote par la durée.
 * Et la table de 2014 des IEG se lit, pour qui réunit les conditions avant
 * soixante ans, à la génération qui atteint cet âge ce mois-là (annexe 3,
 * article 9-1, de 2017 à 2024 : `age_de_lecture`).
 */
export class DureesRequisesRegimes {
  constructor(paquet) {
    this._tables = Object.fromEntries(
      Object.entries(paquet.durees_requises_regimes ?? {})
        .map(([table, {
          depuis, age_de_lecture: ageDeLecture, age_minimum: ageMinimum,
          ouverture_avant: ouvertureAvant, lignes,
        }]) => [
          table, {
            depuis, ageDeLecture: ageDeLecture ?? null,
            ageMinimum: ageMinimum ?? null,
            ouvertureAvant: ouvertureAvant ?? Infinity,
            lignes: new TableParGeneration(lignes),
          },
        ]),
    );
  }

  /**
   * Une table ne répond qu'à qui réunit les conditions à compter de sa date
   * d'effet (`ouverture`, rang du mois), avant l'âge qu'elle porte
   * (`ouverture_avant` : SNCF, article 12-1 ; RATP, article 23-1), et, si elle a
   * un âge minimum, qu'à qui liquide à cet âge ou après — portage de
   * `DureesRequisesRegimes`. À qui part avant son droit, `ouverture` est le mois
   * de son départ, et `reunies` celui où il aurait réuni les conditions.
   * @returns {[number, number, number] | null} trimestres, retranchés pour la décote, fiabilité.
   */
  ligne(table, generation, ouverture, ageLiquidation = null, reunies = ouverture) {
    const lue = this._tables[table];
    if (lue === undefined || ouverture < lue.depuis) {
      return null;
    }
    if (lue.ageMinimum !== null
        && (ageLiquidation === null || ageLiquidation === undefined
            || ageLiquidation < lue.ageMinimum)) {
      return null;
    }
    const enAnnees = ({ annee, mois }) => annee + (mois - 1) / 12;
    if (enAnnees(DateMois.depuisRang(reunies)) - generation >= lue.ouvertureAvant - 1e-3) {
      return null;
    }
    const atteinte = enAnnees(DateMois.depuisRang(ouverture));
    const lueA = lue.ageDeLecture === null ? generation
      : Math.min(generation, Math.round((atteinte - lue.ageDeLecture) * 1000) / 1000);
    // Une ligne sans trimestres arrête la table : la table commune reprend.
    const valeur = lue.lignes.valeur(lueA);
    return valeur === null || valeur === undefined || valeur[0] === null
      ? null : valeur;
  }
}

/**
 * Durée requise lue au MOIS où l'assuré réunit les conditions : le calendrier
 * de la réforme de 2008 des régimes spéciaux, 150 puis 151 à 166 trimestres —
 * portage de `CalendriersDureeRequise`.
 */
export class CalendriersDureeRequise {
  constructor(paquet) {
    this._table = paquet.calendriers_duree_requise ?? {};
  }

  /** @returns {[number, number] | null} trimestres et fiabilité. */
  trimestres(calendrier, ouverture) {
    let retenue = null;
    for (const [depuis, trimestres, fiabilite] of this._table[calendrier] ?? []) {
      if (depuis > ouverture) {
        break;
      }
      retenue = [trimestres, fiabilite];
    }
    return retenue;
  }
}

/**
 * Durée de services requise dans la fonction publique, 2004-2008.
 *
 * Le II de l'article 66 de la loi du 21 août 2003 fait monter le nombre de
 * trimestres du pourcentage maximum de 150 à 160, deux par an, selon l'ANNÉE
 * OÙ LE DROIT S'OUVRE. La table ne répond que pour les années qu'elle porte :
 * avant, la fiche porte 150 ; après, la durée du régime général vaut.
 */
export class DureesRequisesFonctionPublique {
  constructor(paquet) {
    this._table = paquet.durees_requises_fonction_publique ?? {};
  }

  /** @returns {[number, number] | null} trimestres et fiabilité. */
  trimestres(anneeOuverture) {
    return this._table[String(anneeOuverture)] ?? null;
  }

  /** Le droit s'est-il ouvert avant la première année de la table ? */
  avantLaTable(anneeOuverture) {
    const annees = Object.keys(this._table).map(Number);
    return annees.length > 0 && anneeOuverture < Math.min(...annees);
  }
}

/**
 * Durée requise d'un fonctionnaire dont le droit s'ouvre AVANT SOIXANTE ANS.
 *
 * Ce n'est pas celle de sa génération mais celle « exigée des fonctionnaires
 * atteignant [soixante ans] l'année à compter de laquelle la liquidation peut
 * intervenir » (article 5, VI, de la loi du 21 août 2003, puis L. 13, III, du
 * code des pensions). Deux règles : ``l13_iii``, par année d'ouverture ;
 * ``xxiv_c``, les militaires qui peuvent liquider à compter du 1er septembre
 * 2023. Les clés du paquet sont des rangs de mois (``DateMois.rang``).
 */
export class DureesRequisesAvantSoixanteAns {
  constructor(paquet) {
    this._table = paquet.durees_requises_avant_soixante_ans ?? {};
    this._rangs = {};
    for (const [regle, valeurs] of Object.entries(this._table)) {
      this._rangs[regle] = Object.keys(valeurs).map(Number).sort((a, b) => a - b);
    }
  }

  _marche(regle, rang) {
    const rangs = this._rangs[regle];
    if (rangs === undefined || rangs.length === 0 || rang < rangs[0]) {
      return null;
    }
    let retenu = rangs[0];
    for (const candidat of rangs) {
      if (candidat > rang) {
        break;
      }
      retenu = candidat;
    }
    return this._table[regle][String(retenu)];
  }

  /** Règle de L. 13, III : la génération qui a soixante ans cette année. */
  parAnnee(anneeOuverture) {
    return this._marche("l13_iii", anneeOuverture * 12);
  }

  /** Règle du XXIV, C, 2° : null avant le 1er septembre 2023. */
  depuis2023(ouverture) {
    return this._marche("xxiv_c", ouverture.rang);
  }
}

/**
 * Durée d'assurance MAXIMALE prise en compte par la proratisation.
 *
 * Ce n'est pas la durée requise pour le taux plein, et le moteur les
 * confondait. La loi du 22 juillet 1993 a fait monter la première de 150 à
 * 160 trimestres pour les générations 1934 à 1943, et n'a touché à la seconde
 * que pour les générations 1944 à 1948 (article R. 351-6). Un assuré né en
 * 1945 ayant validé 156 trimestres se voit opposer 160 trimestres pour le taux
 * — il est décoté — mais 154 pour la proratisation : son coefficient vaut 1.
 *
 * La lecture s'ARRÊTE à la dernière génération du fichier, au lieu de prolonger
 * sa dernière valeur : à compter de 1949 la durée de proratisation rejoint la
 * durée requise, et prolonger 160 trimestres à des générations qui en doivent
 * 172 rendrait l'erreur dans l'autre sens.
 */
export class DureesProratisation extends TableParGeneration {
  constructor(paquet) {
    super(paquet.durees_proratisation);
  }

  /** @returns {[number, number] | null} trimestres et fiabilité. */
  trimestres(generation) {
    if (this._generations.length === 0
        || generation > this._generations[this._generations.length - 1]) {
      return null;
    }
    return this.valeur(generation);
  }
}

/** La fiche de l'âge légal, et la date qui choisit sa version. */
/**
 * Les classements de l'emploi : la catégorie active ; la super-active de la
 * police et de la surveillance pénitentiaire ; l'égoutier, qui en a l'âge minoré à
 * sa propre durée ; l'ingénieur du contrôle de la navigation aérienne, qui l'a à la
 * durée de la première (loi n° 89-1007, article 4) ; la catégorie B des chemins de
 * fer secondaires.
 */
export const CLASSEMENTS_ACTIFS = Object.freeze(["active", "super_active", "egoutier", "icna",
  "chemins_fer_secondaires_actif"]);

export const FICHE_DE_L_AGE_LEGAL = "age_legal_par_generation";
const DATE_D_EFFET = "liquidation.date_effet";

/** Le premier jour d'un mois, AAAA-MM-01. */
function premierJour(date) {
  return `${String(date.annee).padStart(4, "0")}-${String(date.mois).padStart(2, "0")}-01`;
}

/**
 * Le premier 1er du mois où une personne de cette génération, ses âges comptés
 * du mois `origine`, a l'âge que lui oppose la version de ce jour-là, parmi des
 * fenêtres `{debut, fin, ages}` où les versions ne changent pas ; `null` quand
 * aucune ne le lui donne. La recherche ne s'arrête qu'aux bornes des fenêtres.
 *
 * @returns {{date: DateMois, age: [number, number], version: string} | null}
 */
function premierAtteint(fenetres, generation, origine) {
  for (const { debut, fin, ages } of fenetres) {
    const lu = ages.age(generation);
    if (lu === null) {
      continue;
    }
    const atteint = origine.plusMois(Math.round(lu[0] * MOIS_PAR_AN));
    const date = debut === null || premierJour(atteint) >= debut
      ? atteint : premierMoisDepuis(debut);
    if (fin === null || premierJour(date) < fin) {
      return { date, age: lu, version: ages.version };
    }
  }
  return null;
}

/** Le mois d'où se comptent les âges d'une génération, sans jour de naissance :
 * celui qui suit sa naissance, comme pour qui n'est pas né un 1er. */
function origineDeLaGeneration(generation) {
  const annee = Math.floor(generation);
  return new DateMois(annee, 1).plusMois(Math.round((generation - annee) * MOIS_PAR_AN) + 1);
}

/**
 * L'âge qu'une version de la fiche de l'âge légal donne à une génération, et
 * sa fiabilité : la ligne de sa table, la valeur qu'elle écrit pour tous, ou
 * ce que son texte laisse à sa rédaction antérieure, pour les naissances que
 * le renvoi nomme (« il est celui applicable en application du présent article
 * dans sa rédaction antérieure », L. 161-17-2, loi n° 2025-1403). `null` quand
 * la version ne dit rien de cette génération. Un renvoi sans cible, ou qui
 * boucle, arrête le calcul et nomme ses versions : la fabrique l'a déjà
 * refusé (`noyau/renvois.py`), ceci n'est que la ceinture. `nom` est le
 * paramètre que la version écrit pour toute génération que sa table ne nomme
 * pas : `age` pour l'âge légal, `trimestres` pour la durée requise (le I de
 * R. 351-45, « quelle que soit la date de naissance », que le II déroge).
 */
function ageDansLaVersion(fiche, version, generation, vues = [], nom = "age") {
  const ici = `${fiche.id}.${version.id}`;
  const renvoi = version.redaction_anterieure ?? null;
  if (renvoi !== null) {
    const [debut, fin] = renvoi.generations ?? [null, null];
    if ((debut === null || generation >= debut) && (fin === null || generation < fin)) {
      if (vues.includes(version.id)) {
        throw new Error(`${[...vues, version.id].map((id) => `${fiche.id}.${id}`).join(", ")} : `
          + "les rédactions antérieures bouclent");
      }
      const anterieure = fiche.versions.find((v) => v.id === renvoi.version);
      if (anterieure === undefined) {
        throw new Error(`${ici} : renvoie à sa rédaction antérieure « ${renvoi.version} », `
          + `que la fiche ${fiche.id} ne porte pas`);
      }
      return ageDansLaVersion(fiche, anterieure, generation, [...vues, version.id], nom);
    }
  }
  for (const [debut, fin, age, fiabilite] of version.table ?? []) {
    if (generation >= debut && (fin === null || generation < fin)) {
      return [age, fiabilite];
    }
  }
  const age = version.parametres[nom];
  return age === null || age === undefined ? null : [age, version.fiabilite];
}

/**
 * L'âge légal sous une version de sa fiche : celui que le texte de cette
 * version oppose à chaque génération. `lus` garde ce qu'on y a lu, génération
 * par génération : la recherche du premier départ y voit si l'âge qu'elle
 * éprouve dépend de la version (`droit/departs.js`).
 */
export class AgesOuvertureDUneVersion {
  constructor(fiche, version) {
    this._fiche = fiche;
    this.version = version.id;
    this._version = version;
    this.lus = new Map();
  }

  /** @returns {[number, number] | null} âge et fiabilité. */
  age(generation) {
    const lu = ageDansLaVersion(this._fiche, this._version, generation);
    this.lus.set(generation, lu);
    return lu;
  }

  valeur(generation) {
    return this.age(generation);
  }
}

/**
 * Âge légal d'ouverture des droits (L. 161-17-2), lu dans les versions de sa
 * fiche, `age_legal_par_generation`, que le paquet porte (`fiches_datees`,
 * note de décision 0009) : la date d'effet de la pension choisit la version,
 * la génération sa ligne ({@link aLEffet}).
 *
 * L'âge légal d'une PERSONNE, sans pension datée, est celui de la version sous
 * laquelle son droit s'ouvre ({@link age}) : le moteur cherche la première
 * date dont la version l'ouvre ({@link premierDepart}), et ne déduit plus
 * cette date d'un âge par génération. Les lois de 2010, 2011, 2023 et 2025
 * n'ont relevé que l'âge de générations qui ne pouvaient pas encore partir :
 * la recherche rend l'âge de la table fusionnée que la fabrique tire des
 * mêmes versions (`age_ouverture_requis.csv`, `tests/js/age-legal.test.js`).
 */
export class AgesOuverture {
  constructor(paquet, fiches = null) {
    this._fiches = fiches ?? new FichesDatees(paquet);
    this._ages = new Map();
  }

  /** La fiche préparée ; sans elle, le calcul s'arrête. */
  _fiche() {
    const fiche = this._fiches.fiches()[FICHE_DE_L_AGE_LEGAL] ?? null;
    if (fiche === null) {
      throw new Error(`${FICHE_DE_L_AGE_LEGAL} : la fiche manque au paquet (fiches_datees)`);
    }
    return fiche;
  }

  /**
   * L'âge légal que le droit oppose à une pension prenant effet à `dateEffet`
   * (AAAA-MM-JJ) : celui de la version qui vaut ce jour-là. Sans version à
   * cette date, le calcul s'arrête.
   */
  aLEffet(dateEffet) {
    const fiche = this._fiche();
    const version = this._fiches.versionAuxDates(
      FICHE_DE_L_AGE_LEGAL, { [DATE_D_EFFET]: dateEffet });
    if (version === null) {
      throw new Error(`${FICHE_DE_L_AGE_LEGAL} : aucune version pour une pension prenant `
        + `effet le ${dateEffet}`);
    }
    return new AgesOuvertureDUneVersion(fiche, version);
  }

  /**
   * Les versions dans l'ordre de leurs dates d'effet : pour chacune, sa
   * première date (AAAA-MM-JJ, `null` sans borne), le jour où elle cesse
   * (`null` pour celle en vigueur), et l'âge légal sous elle.
   *
   * @returns {{debut: string|null, fin: string|null, ages: AgesOuvertureDUneVersion}[]}
   */
  fenetres() {
    const fiche = this._fiche();
    return fiche.versions
      .map((version) => {
        const [debut, fin] = version.bornes[DATE_D_EFFET] ?? [null, null];
        return { debut, fin, ages: new AgesOuvertureDUneVersion(fiche, version) };
      })
      .sort((a, b) => (a.debut ?? "").localeCompare(b.debut ?? ""));
  }

  /**
   * Le premier départ que l'âge légal ouvre à une personne de cette
   * génération, dont les âges se comptent du mois `origine`
   * (`origineDesAges`) : le premier 1er du mois où elle a l'âge que la version
   * de ce jour-là lui oppose. La recherche ne s'arrête qu'aux dates où la
   * version change ; l'essai de chaque premier du mois lui sert de témoin
   * (`tests/js/age-legal.test.js`). `null` quand aucune date n'ouvre le droit.
   *
   * @returns {{date: DateMois, age: [number, number], version: string} | null}
   */
  premierDepart(generation, origine) {
    return premierAtteint(this.fenetres(), generation, origine);
  }

  /**
   * L'âge légal de la personne de cette génération : celui de la version sous
   * laquelle son droit s'ouvre ({@link premierDepart}), et sa fiabilité.
   * `origine` est le mois d'où ses âges se comptent ; sans lui, celui qui suit
   * sa naissance, comme pour qui n'est pas né un 1er. `null` quand aucune
   * version ne lui ouvre le droit.
   *
   * @returns {[number, number] | null} âge et fiabilité.
   */
  age(generation, origine = null) {
    const depuis = origine ?? origineDeLaGeneration(generation);
    const cle = `${generation}|${depuis.rang}`;
    if (!this._ages.has(cle)) {
      this._ages.set(cle, this.premierDepart(generation, depuis)?.age ?? null);
    }
    return this._ages.get(cle);
  }

  valeur(generation) {
    return this.age(generation);
  }
}

/** La fiche de la durée requise pour le taux plein (L. 161-17-3, R. 351-27). */
export const FICHE_DE_LA_DUREE_REQUISE = "duree_requise_par_generation";
/** La première génération des tables de la durée requise : la règle générale. */
const PREMIERE_GENERATION_DES_DUREES = 1900;

/**
 * La durée requise sous une version de sa fiche : la ligne de sa table pour la
 * génération, ce qu'elle laisse à sa rédaction antérieure, ou la valeur qu'elle
 * écrit pour toute génération (`trimestres`). `version` est `null` quand
 * aucune ne vaut : la durée ne dit rien.
 */
export class DureesRequisesDUneVersion {
  constructor(fiche, version) {
    this._fiche = fiche;
    this._version = version;
    this.version = version === null ? null : version.id;
  }

  /**
   * Trimestres et fiabilité. La table s'ouvre en 1900, la règle générale : les
   * textes ne connaissent pas de borne basse (« 150 trimestres pour l'assuré né
   * avant le 1er janvier 1934 », R. 351-45, II ; « nés avant le 1er janvier
   * 1949 », R. 351-27 de 2009), et le né avant 1900 se lit comme celui de 1900.
   * @returns {[number, number] | null}
   */
  trimestres(generation) {
    return this._version === null ? null
      : ageDansLaVersion(this._fiche, this._version,
        Math.max(generation, PREMIERE_GENERATION_DES_DUREES), [], "trimestres");
  }

  valeur(generation) {
    return this.trimestres(generation);
  }
}

/**
 * Durée d'assurance requise pour le taux plein, lue dans les versions de sa
 * fiche, `duree_requise_par_generation`, que le paquet porte (`fiches_datees`,
 * note de décision 0009, étape 3) : la date d'effet de la pension choisit la
 * version ({@link aLEffet}), la génération sa ligne. Sans date d'effet, la
 * dernière version, celle du droit en vigueur ({@link trimestres}) : la table
 * par génération que la fabrique en tire (`duree_assurance_requise.csv`). Sous
 * un droit contrefactuel, la fiche est celle que sa pile de couches a résolue
 * (`fiches`).
 */
export class DureesRequises {
  constructor(paquet, fiches = null) {
    this._fiches = fiches ?? new FichesDatees(paquet);
  }

  /** La fiche préparée ; sans elle, le calcul s'arrête. */
  _fiche() {
    const fiche = this._fiches.fiches()[FICHE_DE_LA_DUREE_REQUISE] ?? null;
    if (fiche === null) {
      throw new Error(`${FICHE_DE_LA_DUREE_REQUISE} : la fiche manque au paquet `
        + "(fiches_datees)");
    }
    return fiche;
  }

  /**
   * La durée que le droit oppose à une pension prenant effet à `dateEffet`
   * (AAAA-MM-JJ) : celle de la version qui vaut ce jour-là ; `null`, la
   * dernière.
   */
  aLEffet(dateEffet) {
    const fiche = this._fiche();
    const version = dateEffet === null
      ? fiche.versions.find((v) => (v.bornes[DATE_D_EFFET] ?? [null, null])[1] === null) ?? null
      : this._fiches.versionAuxDates(FICHE_DE_LA_DUREE_REQUISE, { [DATE_D_EFFET]: dateEffet });
    return new DureesRequisesDUneVersion(fiche, version);
  }

  /**
   * La durée d'une pension prenant effet à `dateEffet` : celle de la version
   * qui vaut ce jour-là ; si elle ne dit rien de la génération (la loi de 2003
   * pour les nés après 1957, que ses décrets n'avaient pas encore atteints),
   * celle de la première version suivante qui la dit (L. 161-17-3 de 2014).
   * Sans date d'effet, la dernière version.
   * @returns {[number, number] | null}
   */
  deLaPension(dateEffet, generation) {
    const lue = this.aLEffet(dateEffet).trimestres(generation);
    if (lue !== null || dateEffet === null) {
      return lue;
    }
    const fiche = this._fiche();
    const suivantes = fiche.versions
      .filter((v) => (v.bornes[DATE_D_EFFET] ?? [null])[0] !== null
        && v.bornes[DATE_D_EFFET][0] > dateEffet)
      .sort((a, b) => (a.bornes[DATE_D_EFFET][0] < b.bornes[DATE_D_EFFET][0] ? -1 : 1));
    for (const version of suivantes) {
      const dite = new DureesRequisesDUneVersion(fiche, version).trimestres(generation);
      if (dite !== null) {
        return dite;
      }
    }
    return null;
  }

  /** La durée sous la version qui porte cet identifiant, ou `null`. */
  deLaVersion(identifiant) {
    const fiche = this._fiche();
    return new DureesRequisesDUneVersion(
      fiche, fiche.versions.find((v) => v.id === identifiant) ?? null);
  }

  /** @returns {[number, number] | null} la durée du droit en vigueur. */
  trimestres(generation) {
    return this.aLEffet(null).trimestres(generation);
  }

  valeur(generation) {
    return this.trimestres(generation);
  }
}

/**
 * Âge d'où la SNCF et la RATP comptent la surcote, par génération : l'âge
 * légal décalé de cinq générations, soixante-quatre ans à compter de 1970.
 */
export class AgesSurcoteRegimesSpeciaux extends TableParGeneration {
  constructor(paquet) {
    super(paquet.ages_surcote_regimes_speciaux);
  }

  /** @returns {[number, number] | null} âge et fiabilité. */
  age(generation) {
    return this.valeur(generation);
  }
}

/**
 * Âge d'où un régime spécial compte la surcote, par table et par génération,
 * quand son décret écrit le sien : celui de l'Opéra, soixante ans relevés de
 * quatre mois par génération jusqu'à soixante-deux ans (décret n° 68-382,
 * article 14, III, et article 52, I, 3°, et III). La fiche nomme sa table
 * (`age_surcote_table`). Voir le chargeur Python.
 */
export class AgesSurcoteRegimes {
  constructor(paquet) {
    this._tables = new Map(
      Object.entries(paquet.ages_surcote_regimes ?? {})
        .map(([table, lignes]) => [table, new TableParGeneration(lignes)]),
    );
  }

  /** @returns {[number, number] | null} âge et fiabilité ; `null` hors table. */
  age(table, generation) {
    const lue = this._tables.get(table);
    return lue ? lue.valeur(generation) : null;
  }
}

/** La fiche de l'âge du taux plein (L. 351-8, 1°). */
export const FICHE_DE_L_AGE_DU_TAUX_PLEIN = "age_annulation_decote";

/**
 * La valeur qu'un renvoi daté lit (contrat C.2, objet `renvoi`) : dans la
 * version de la fiche nommée qui vaut à la date du renvoi, `dateEffet`, un de
 * ses paramètres, ou l'âge que sa table donne à la génération ; puis ce que
 * l'opération ajoute, en mois. `ici` nomme la version qui lit. Un renvoi sans
 * cible arrête le calcul et nomme les deux fiches : la fabrique l'a déjà
 * refusé (`noyau/renvois.py`, `droits_contrefactuels.controler_les_renvois`),
 * ceci n'est que la ceinture.
 *
 * @returns {[number, number] | null} valeur et fiabilité.
 */
export function valeurDuRenvoi(fiches, ici, renvoi, dateEffet, generation) {
  const lue = fiches.fiches()[renvoi.fiche] ?? null;
  if (lue === null) {
    throw new Error(`${ici} : renvoie à « ${renvoi.fiche} », que le paquet ne porte pas `
      + "(fiches_datees)");
  }
  const version = fiches.versionAuxDates(renvoi.fiche, { [renvoi.date]: dateEffet });
  if (version === null) {
    throw new Error(`${ici} : aucune version de ${renvoi.fiche} pour une pension prenant `
      + `effet le ${dateEffet}`);
  }
  let lu;
  const parametre = version.parametres[renvoi.valeur];
  if (parametre !== undefined && parametre !== null) {
    lu = [parametre, version.fiabilite ?? Fiabilite.HAUTE];
  } else if (renvoi.valeur === "age") {
    lu = ageDansLaVersion(lue, version, generation);
  } else {
    throw new Error(`${ici} : lit « ${renvoi.valeur} », que ${renvoi.fiche}.${version.id} `
      + "ne porte pas");
  }
  return lu === null ? null : [(Math.round(lu[0] * MOIS_PAR_AN) + renvoi.mois) / MOIS_PAR_AN, lu[1]];
}

/**
 * L'âge du taux plein sous une version de sa fiche, pour une pension prenant
 * effet à une date : sa valeur, ou celle que son renvoi lit dans la version de
 * l'âge légal à la même date. `version` est `null` quand aucune ne vaut.
 */
export class AgesTauxPleinDUneVersion {
  constructor(fiches, fiche, version, dateEffet) {
    this._fiches = fiches;
    this._fiche = fiche;
    this._version = version;
    this._dateEffet = dateEffet;
    this.version = version === null ? null : version.id;
  }

  /**
   * La version porte-t-elle une règle commune ? Non avant le 1er avril 1983 :
   * chaque régime y a son droit.
   */
  regleCommune() {
    return this._version !== null && !(Object.hasOwn(this._version.parametres, "age")
      && this._version.parametres.age === null);
  }

  /** @returns {[number, number] | null} âge et fiabilité. */
  age(generation) {
    const version = this._version;
    if (version === null) {
      return null;
    }
    const ici = `${this._fiche.id}.${version.id}`;
    if (Object.hasOwn(version.parametres, "age")) {
      // Sans règle commune (avant 1983), la version ne dit rien : `null`.
      const age = version.parametres.age;
      return age === null ? null : [age, version.fiabilite];
    }
    const renvois = version.renvois ?? [];
    if (renvois.length !== 1) {
      throw new Error(`${ici} : ni âge ni renvoi unique`);
    }
    const lu = valeurDuRenvoi(this._fiches, ici, renvois[0], this._dateEffet, generation);
    return lu === null ? null : [lu[0], Math.min(lu[1], version.fiabilite)];
  }

  valeur(generation) {
    return this.age(generation);
  }
}

/**
 * L'âge du taux plein (L. 351-8, 1°), où la décote s'annule, lu dans les
 * versions de sa fiche, `age_annulation_decote`, que le paquet porte
 * (`fiches_datees`, note de décision 0009, étape 3) : la date d'effet de la
 * pension choisit la version ({@link aLEffet}). Les deux dernières renvoient à
 * l'âge légal, lu dans SA version à la même date : « l'âge prévu à l'article
 * L. 161-17-2 augmenté de cinq années », puis « l'âge prévu au premier alinéa
 * de l'article L. 161-17-2 augmenté de trois années », soixante-quatre ans pour
 * tout assuré. Sous un droit contrefactuel, les deux fiches sont celles que sa
 * pile de couches a résolues (`fiches`).
 *
 * L'âge du taux plein d'une PERSONNE, sans pension datée, est celui de la
 * version sous laquelle elle l'atteint ({@link age}), comme son âge légal
 * (`AgesOuverture.age`) : il donne la table par génération que la fabrique
 * tire des mêmes versions (`age_annulation_decote.csv`).
 */
export class AgesAnnulationDecote {
  constructor(paquet, fiches = null) {
    this._fiches = fiches ?? new FichesDatees(paquet);
    this._ages = new Map();
  }

  /** La fiche préparée ; sans elle, le calcul s'arrête. */
  _fiche() {
    const fiche = this._fiches.fiches()[FICHE_DE_L_AGE_DU_TAUX_PLEIN] ?? null;
    if (fiche === null) {
      throw new Error(`${FICHE_DE_L_AGE_DU_TAUX_PLEIN} : la fiche manque au paquet `
        + "(fiches_datees)");
    }
    return fiche;
  }

  /**
   * L'âge du taux plein que le droit oppose à une pension prenant effet à
   * `dateEffet` (AAAA-MM-JJ). Avant la première version, le 1er avril 1983,
   * il ne dit rien (`age` rend `null`) : le régime garde sa valeur.
   */
  aLEffet(dateEffet) {
    const fiche = this._fiche();
    const version = this._fiches.versionAuxDates(
      FICHE_DE_L_AGE_DU_TAUX_PLEIN, { [DATE_D_EFFET]: dateEffet });
    return new AgesTauxPleinDUneVersion(this._fiches, fiche, version, dateEffet);
  }

  /**
   * Les fenêtres où ni la version de l'âge du taux plein ni celle de l'âge
   * légal qu'elle lit ne changent, dans l'ordre : la première date de chacune
   * (AAAA-MM-JJ), le jour où elle cesse (`null` pour la dernière), et l'âge
   * sous elle.
   */
  fenetres() {
    const fiches = this._fiches.fiches();
    const bornes = new Set();
    for (const nom of [FICHE_DE_L_AGE_DU_TAUX_PLEIN, FICHE_DE_L_AGE_LEGAL]) {
      for (const version of fiches[nom]?.versions ?? []) {
        for (const borne of version.bornes[DATE_D_EFFET] ?? []) {
          if (borne !== null) {
            bornes.add(borne);
          }
        }
      }
    }
    const dates = [...bornes].sort();
    return dates.map((debut, i) => ({
      debut, fin: dates[i + 1] ?? null, ages: this.aLEffet(debut),
    }));
  }

  /**
   * L'âge du taux plein de la personne de cette génération : celui de la
   * version sous laquelle elle l'atteint, ses âges comptés du mois `origine`
   * (sans lui, celui qui suit sa naissance), et sa fiabilité. `null` quand
   * aucune version ne le lui donne.
   *
   * @returns {[number, number] | null} âge et fiabilité.
   */
  age(generation, origine = null) {
    const depuis = origine ?? origineDeLaGeneration(generation);
    const cle = `${generation}|${depuis.rang}`;
    if (!this._ages.has(cle)) {
      this._ages.set(cle, premierAtteint(this.fenetres(), generation, depuis)?.age ?? null);
    }
    return this._ages.get(cle);
  }

  valeur(generation) {
    return this.age(generation);
  }
}

/**
 * Âges PROPRES à un régime, par génération : ouverture et taux plein.
 *
 * Le règlement d'une section libérale écrit souvent ses âges génération par
 * génération, et ce ne sont pas ceux du régime général : celui de la CAVOM
 * ouvre la complémentaire à soixante ans aux nés avant 1956. La fiche nomme
 * sa table (`age_table`) ; la lecture est en escalier. Voir le modèle Python.
 */
export class AgesRegimes {
  constructor(paquet) {
    this._tables = new Map(
      Object.entries(paquet.ages_regimes ?? {})
        .map(([table, lignes]) => [table, new TableParGeneration(lignes)]),
    );
  }

  /**
   * @returns {[number, number, number] | null} âge d'ouverture, âge du taux
   *   plein, fiabilité ; `null` hors table.
   */
  ages(table, generation) {
    const lue = this._tables.get(table);
    const ligne = lue ? lue.valeur(generation) : null;
    return ligne ? ligne.slice(0, 3) : null;
  }

  /**
   * Coefficient de minoration par trimestre que la table écrit pour cette
   * génération — la CARCDSF de 2011 à 2023 —, et sa fiabilité ; `null` si
   * la ligne n'en porte pas, et la fiche garde alors le sien.
   *
   * @returns {[number, number] | null}
   */
  decote(table, generation) {
    const lue = this._tables.get(table);
    const ligne = lue ? lue.valeur(generation) : null;
    if (!ligne || ligne[3] === null || ligne[3] === undefined) {
      return null;
    }
    return [ligne[3], ligne[2]];
  }

  /**
   * Âge au-delà duquel la majoration ne court plus, que la table écrit pour
   * cette génération — la CAVP, selon la génération —, ou `null`.
   */
  ageSurcoteMaximum(table, generation) {
    const lue = this._tables.get(table);
    const ligne = lue ? lue.valeur(generation) : null;
    return ligne && ligne[4] !== null && ligne[4] !== undefined ? ligne[4] : null;
  }
}

/**
 * Âges de la catégorie active et de la super-active, par génération.
 *
 * Le drapeau `categorie_active` existait dans la configuration sans qu'aucun
 * statut le porte : le policier et l'aide-soignant étaient calculés comme des
 * sédentaires, et l'âge du sédentaire leur était opposé. Cette table porte les
 * quatre paramètres que le classement déplace — l'âge d'ouverture (l'âge
 * anticipé ou minoré de L. 24, I, 1°), l'âge d'annulation de la décote (la
 * limite d'âge du grade, puis l'article L. 14 bis), la durée de services
 * classés exigée, et la durée de services et bonifications REQUISE, que le
 * XXIV, B de l'article 10 de la loi du 14 avril 2023 fixe par dérogation à
 * L. 13 — pour les deux classements, lus en escalier sur la génération.
 */
export class AgesCategorieActive {
  constructor(paquet) {
    this._table = paquet.categorie_active ?? {};
    this._generations = {};
    for (const [classement, valeurs] of Object.entries(this._table)) {
      this._generations[classement] = Object.keys(valeurs).map(Number)
        .sort((a, b) => a - b);
    }
  }

  /**
   * @returns {{classement: string, ageOuverture: number, ageAnnulation: number,
   *            servicesRequis: number, fiabilite: number,
   *            dureeRequise: number|null, acquise: DateMois|null} | null}
   */
  derogation(classement, generation) {
    const generations = this._generations[classement];
    if (generations === undefined || generations.length === 0
        || generation < generations[0]) {
      return null;
    }
    let applicable = generations[0];
    for (const candidate of generations) {
      if (candidate > generation) {
        break;
      }
      applicable = candidate;
    }
    const ligne = this._table[classement][String(applicable)];
    return {
      classement,
      ageOuverture: ligne[0],
      ageAnnulation: ligne[1],
      servicesRequis: ligne[2],
      fiabilite: ligne[3],
      // Durée de services et bonifications propre au classement, « par
      // dérogation à l'article L. 13 ». Nulle avant les marches de 2023
      // (septembre 1966, septembre 1971) : la durée est alors celle de
      // l'année d'ouverture du droit (DureesRequisesAvantSoixanteAns).
      dureeRequise: ligne[4] ?? null,
      // Le mois où sont faits les services, que la carrière dit (`ageDuClassement`, ouvrir.js).
      acquise: null,
    };
  }
}

/**
 * Durée de services qui ouvre la pension militaire, PAR ANNÉE D'ATTEINTE.
 *
 * La pension militaire ne s'ouvre pas à un âge mais à une durée : dix-sept ans
 * de services effectifs pour un non-officier, vingt-sept pour un officier
 * (L. 24, II), quinze et vingt-cinq avant la loi du 9 novembre 2010. La clé
 * n'est pas la génération : l'article 4 du décret n° 2011-2103 indexe le
 * relèvement sur l'année où l'ancienne durée est atteinte.
 */
export class DureesServicesMilitaires {
  constructor(paquet, cle = "durees_services_militaires") {
    this._table = paquet[cle] ?? {};
    this._annees = {};
    for (const [categorie, valeurs] of Object.entries(this._table)) {
      this._annees[categorie] = Object.keys(valeurs).map(Number).sort((a, b) => a - b);
    }
  }

  /** Durée d'avant la loi de 2010 — quinze ans, ou vingt-cinq. */
  dureeDeBase(categorie) {
    const annees = this._annees[categorie];
    if (annees === undefined || annees.length === 0) {
      return null;
    }
    return this._table[categorie][String(annees[0])][0];
  }

  /** @returns {[number, number] | null} années requises et fiabilité. */
  anneesRequises(categorie, anneeAtteinte) {
    const annees = this._annees[categorie];
    if (annees === undefined || annees.length === 0) {
      return null;
    }
    let applicable = annees[0];
    for (const candidate of annees) {
      if (candidate > anneeAtteinte) {
        break;
      }
      applicable = candidate;
    }
    return this._table[categorie][String(applicable)];
  }
}

/**
 * Durée de services classés qui ouvre l'âge anticipé ou minoré, par année
 * d'atteinte : quinze ans de services actifs, vingt-cinq de super-actifs avant
 * la loi du 9 novembre 2010, dix-sept et vingt-sept depuis 2015. L'article 6
 * du décret n° 2011-2103 indexe le relèvement, comme l'article 4 celui des
 * militaires, sur l'année où l'ancienne durée est atteinte ; la clé est le
 * classement.
 */
export class DureesServicesActifs extends DureesServicesMilitaires {
  constructor(paquet) {
    super(paquet, "durees_services_actifs");
  }
}

/**
 * Âge auquel la pension militaire différée entre en jouissance.
 *
 * Les 2° à 4° de l'article L. 25 servent une pension au militaire qui part
 * avant la durée d'ouverture, à condition qu'il ait quinze ans de services,
 * mais à « l'âge défini à l'article L. 161-17-2 […] abaissé de dix années ».
 */
export class AgesJouissanceMilitaire extends TableParGeneration {
  constructor(paquet) {
    super(paquet.ages_jouissance_militaire);
  }

  /** @returns {[number, number] | null} âge et fiabilité. */
  age(generation) {
    return this.valeur(generation);
  }
}

/** Coefficient de minoration du taux plein par trimestre manquant. */
export class CoefficientsMinoration extends TableParGeneration {
  constructor(paquet) {
    super(paquet.coefficients_minoration);
  }

  /** @returns {[number, number] | null} coefficient et fiabilité. */
  coefficient(generation) {
    return this.valeur(generation);
  }
}

/** Nombre d'années retenues au salaire annuel moyen, par génération. */
export class AnneesSalaireReference extends TableParGeneration {
  constructor(paquet) {
    super(paquet.annees_salaire_reference);
  }

  /** @returns {[number, number] | null} nombre d'années et fiabilité. */
  annees(generation) {
    return this.valeur(generation);
  }
}

/**
 * Nombre d'années retenues au revenu annuel moyen des artisans et des
 * commerçants, par génération (R. 634-1-1). Voir le Python.
 */
export class AnneesRevenuAnnuelMoyenIndependants extends TableParGeneration {
  constructor(paquet) {
    super(paquet.annees_revenu_annuel_moyen_independants);
  }

  /** @returns {[number, number] | null} nombre d'années et fiabilité. */
  annees(generation) {
    return this.valeur(generation);
  }
}

/**
 * Les fiches dont le moteur lit, à la date d'effet d'une pension, les paramètres
 * de la version qui vaut : le salaire annuel moyen du régime général, le revenu
 * annuel moyen des artisans et des commerçants, et les bonifications des emplois
 * classés. Voir `FichesDatees` du Python.
 */
export class FichesDatees {
  constructor(paquet) {
    this._fiches = paquet.fiches_datees ?? {};
    this._droits = paquet.droits_contrefactuels ?? {};
  }

  /** Les fiches préparées, telles que le paquet les porte. */
  fiches() {
    return this._fiches;
  }

  /**
   * Les mêmes fiches, celles-ci retirées : la contrefactuelle qui mesure ce
   * qu'elles servent. Voir `FichesDatees.sans` du Python.
   */
  sans(...noms) {
    const copie = Object.create(FichesDatees.prototype);
    copie._fiches = Object.fromEntries(Object.entries(this._fiches)
      .filter(([nom]) => !noms.includes(nom)));
    copie._droits = this._droits;
    return copie;
  }

  /**
   * Les mêmes fiches sous un droit contrefactuel : celles que sa pile de
   * couches change, telles que la fabrique les a résolues
   * (`droits_contrefactuels` du paquet, `donnees/droits_contrefactuels.py`),
   * à la place de celles du droit en vigueur. Chaque couche y garde, dans la
   * fiche que la réforme écartée a réécrite, la version d'avant. Un droit que
   * le paquet ne porte pas arrête le calcul.
   */
  sousLeDroit(droit) {
    const resolu = this._droits[droit] ?? null;
    if (resolu === null) {
      throw new Error(`${droit} : le paquet ne porte pas ce droit contrefactuel `
        + "(droits_contrefactuels)");
    }
    const copie = Object.create(FichesDatees.prototype);
    copie._fiches = { ...this._fiches, ...resolu.fiches };
    copie._droits = this._droits;
    return copie;
  }

  /**
   * Les paramètres de la version de `nom` qui vaut pour une pension prenant
   * effet à `dateEffet` (AAAA-MM-JJ) ; `null` sans fiche ou sans version.
   */
  regle(nom, dateEffet) {
    const version = this.version(nom, dateEffet);
    return version === null ? null : { ...version.parametres };
  }

  /**
   * La version de `nom` qui vaut pour une pension prenant effet à `dateEffet`
   * (AAAA-MM-JJ), telle que le paquet la porte — son identifiant, son texte,
   * ses paramètres ; `null` sans fiche ou sans version à cette date.
   */
  version(nom, dateEffet) {
    const fiche = this._fiches[nom] ?? null;
    if (fiche === null) {
      return null;
    }
    return applicable(fiche, { "liquidation.date_effet": dateEffet });
  }

  /**
   * La version de `nom` qui vaut à ces dates (AAAA-MM-JJ), parmi lesquelles la
   * fiche ne lit que celles qu'elle déclare ; `null` sans fiche ou sans
   * version. Voir `version_aux_dates` du Python.
   */
  versionAuxDates(nom, dates) {
    const fiche = this._fiches[nom] ?? null;
    if (fiche === null) {
      return null;
    }
    return applicable(fiche, Object.fromEntries(Object.entries(dates)
      .filter(([cle]) => fiche.dates_qui_decident.includes(cle))));
  }
}

/**
 * La règle du minimum contributif quand la fiche manque : celle du droit en
 * vigueur (version `avpf_et_ava_2023` de la fiche `minimum_contributif`).
 */
export const REGLE_DU_MINIMUM_EN_VIGUEUR = Object.freeze({
  existe: true,
  majoration: "periodes_cotisees",
  seuil_trimestres_cotises: 120,
  plafond_avpf: 24,
  ecretement: true,
  cumul_des_minima: false,
  duree_tous_regimes: true,
});

/**
 * Minimum contributif, minimum majoré et plafond d'écrêtement, et la règle que
 * leur applique la date d'effet de la pension.
 *
 * Trois grandeurs : le minimum auquel est portée la pension de base, le minimum
 * MAJORÉ au titre des périodes cotisées, créé en 2004, et le plafond de
 * l'article L. 173-2, depuis 2012, au-delà duquel le complément est rogné.
 *
 * Des MONTANTS DATÉS, et non des ancres : chaque date de revalorisation depuis
 * le 1er avril 1983, les ancres du code certifiées et entre elles ce que la Cnav
 * a servi. Le modèle lit le montant en vigueur le premier jour du mois de la
 * date d'effet ; au-delà du dernier publié, il le revalorise sur le SMIC. La
 * RÈGLE est celle de la fiche `minimum_contributif`, dont il lit la version.
 * Voir `MinimumContributif` du Python.
 */
export class MinimumContributif {
  constructor(paquet, macro) {
    this.macro = macro;
    const minimum = paquet.minimum_contributif ?? {};
    this._table = minimum.montants ?? {};
    this._fiche = minimum.fiche ?? null;
  }

  /** La fiche préparée, telle que le paquet la porte. */
  fiche() {
    return this._fiche;
  }

  /**
   * Les paramètres de la version qui vaut pour une pension prenant effet à
   * `dateEffet` (AAAA-MM-JJ).
   */
  regle(dateEffet) {
    if (this._fiche === null) {
      return { ...REGLE_DU_MINIMUM_EN_VIGUEUR };
    }
    const version = applicable(this._fiche, { "liquidation.date_effet": dateEffet });
    return { ...(version === null ? REGLE_DU_MINIMUM_EN_VIGUEUR : version.parametres) };
  }

  /**
   * Le montant en vigueur le premier jour de ce mois, null avant le premier :
   * un montant connu, ou, au-delà du dernier, ce dernier revalorisé sur le
   * SMIC de chaque année traversée.
   *
   * @returns {[number, number]|null} valeur, et fiabilité.
   */
  _enVigueur(mesure, annee, mois, surLesPrix = false) {
    const datees = this._table[mesure] ?? [];
    if (datees.length === 0) {
      return null;
    }
    const jour = `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`;
    let rang = 0;
    while (rang < datees.length && datees[rang][0] <= jour) {
      rang += 1;
    }
    if (rang === 0) {
      return null;
    }
    let [, valeur, fiabilite] = datees[rang - 1];
    const derniere = Number(datees[datees.length - 1][0].slice(0, 4));
    if (rang === datees.length && annee > derniere) {
      valeur *= surLesPrix ? this.macro.coefficientPrix(derniere, annee)
        : this.macro.coefficientSmic(derniere, annee);
    }
    return [valeur, fiabilite];
  }

  /**
   * Le montant de `mesure` en vigueur le premier jour du mois, revalorisé sur
   * le SMIC au-delà du dernier connu : `[valeur, fiabilité]`, ou null avant le
   * premier. Le minimum de Mayotte le lit (`minimumDeMayotte`).
   */
  montant(mesure, annee, mois = 1) {
    return this._enVigueur(mesure, annee, mois);
  }

  /**
   * L'allocation aux vieux travailleurs salariés en vigueur le premier jour du
   * mois, en euros par an, revalorisée sur les prix au-delà du dernier montant ;
   * `null` avant 1945. Voir `avts` du Python.
   *
   * @returns {[number, number] | null} valeur, et fiabilité.
   */
  avts(annee, mois = 1) {
    return this._enVigueur("pension_minimum", annee, mois, true);
  }

  /**
   * La pension minimum d'avant le 1er avril 1983 en vigueur le premier jour du
   * mois, en euros par an : le montant de l'AVTS ; zéro avant 1945. Voir
   * `pension_minimum` du Python.
   *
   * @returns {[number, number]} valeur, et fiabilité.
   */
  pensionMinimum(annee, mois = 1) {
    return this._enVigueur("pension_minimum", annee, mois) ?? [0.0, Fiabilite.CERTIFIEE];
  }

  /**
   * Montant de base, montant majoré et plafond d'écrêtement en vigueur le
   * premier jour du mois, en euros par an : tout à zéro avant le 1er avril
   * 1983 ; le majoré égal au minimum avant 2004 ; le plafond nul avant 2012.
   *
   * @returns {[number, number, number, number]} base, majoré, plafond, fiabilité.
   */
  valeurs(annee, mois = 1) {
    if (Object.keys(this._table).length === 0) {
      return [0.0, 0.0, 0.0, Fiabilite.ESTIMEE];
    }
    const base = this._enVigueur("montant_base", annee, mois);
    if (base === null) {
      return [0.0, 0.0, 0.0, Fiabilite.CERTIFIEE];
    }
    const majore = this._enVigueur("montant_majore", annee, mois) ?? base;
    const plafond = this._enVigueur("plafond_ecretement", annee, mois);
    const fiabilite = Math.min(base[1], majore[1], ...(plafond === null ? [] : [plafond[1]]));
    return [base[0], majore[0], plafond === null ? 0.0 : plafond[0], fiabilite];
  }
}

/** La règle de la pension majorée de référence quand sa fiche manque. */
export const SANS_PENSION_MAJOREE = Object.freeze({
  existe: false, duree_minimale: null, montant: null, montant_reduit: null,
  seuil_chef: null, plafond: null, majorations_de_duree: false,
});

/**
 * Les mesures que leur texte revalorise comme les pensions de base : la PMR et
 * le plafond des pensions prises avant septembre 2023 (D. 732-111, D. 732-113,
 * I) ; au-delà du dernier barème, sur les prix, comme elles.
 */
export const PMR_SUR_LES_PRIX = new Set(["pmr_chef", "pmr_conjoint", "plafond"]);

/**
 * La pension majorée de référence des non-salariés agricoles (PMR), le plafond
 * de son écrêtement, et la règle que leur applique la date d'effet : des
 * montants datés, une série par mesure (`pmr_chef`, `pmr_conjoint`,
 * `pmr_depuis_septembre_2023`, les plafonds), et la fiche
 * `pension_majoree_reference`, dont le moteur lit la version. Voir
 * `PensionMajoreeReference` du Python.
 */
export class PensionMajoreeReference {
  constructor(paquet, macro) {
    this.macro = macro;
    const pmr = paquet.pension_majoree_reference ?? {};
    this._table = pmr.montants ?? {};
    this._fiche = pmr.fiche ?? null;
  }

  /** La fiche préparée, telle que le paquet la porte. */
  fiche() {
    return this._fiche;
  }

  /** Les paramètres de la version qui vaut à `dateEffet` (AAAA-MM-JJ). */
  regle(dateEffet) {
    if (this._fiche === null) {
      return { ...SANS_PENSION_MAJOREE };
    }
    const version = applicable(this._fiche, { "liquidation.date_effet": dateEffet });
    return { ...(version === null ? SANS_PENSION_MAJOREE : version.parametres) };
  }

  /**
   * Le montant de la mesure en vigueur le premier jour du mois, en euros par
   * an ; null pour une mesure inconnue. Un mois qui précède la série lit son
   * premier montant ; au-delà du dernier, ce dernier revalorisé sur les prix
   * pour une mesure qui suit les pensions de base (`PMR_SUR_LES_PRIX`), sur le
   * SMIC pour les autres.
   *
   * @returns {[number, number]|null} valeur, et fiabilité.
   */
  montant(mesure, annee, mois = 1) {
    const datees = this._table[mesure] ?? [];
    if (datees.length === 0) {
      return null;
    }
    const jour = `${String(annee).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`;
    let rang = 0;
    while (rang < datees.length && datees[rang][0] <= jour) {
      rang += 1;
    }
    rang = Math.max(1, rang);
    let [, valeur, fiabilite] = datees[rang - 1];
    const derniere = Number(datees[datees.length - 1][0].slice(0, 4));
    if (rang === datees.length && annee > derniere) {
      valeur *= PMR_SUR_LES_PRIX.has(mesure)
        ? this.macro.coefficientPrix(derniere, annee)
        : this.macro.coefficientSmic(derniere, annee);
      fiabilite = Math.min(fiabilite, Fiabilite.ESTIMEE);
    }
    return [valeur, fiabilite];
  }
}

/** La règle du complément différentiel de la RCO quand sa fiche manque. */
export const SANS_COMPLEMENT_DIFFERENTIEL = Object.freeze({
  existe: false, pourcentage: null, formule: null, condition: null, seuil_chef: null,
  plafond_tous_regimes: false, pmr_au_mois: null, majorations_de_duree: false,
});

/**
 * Le complément différentiel de points de la RCO agricole (L. 732-63) : le
 * SMIC net agricole horaire de chaque 1er janvier, et la règle que la date
 * d'effet lui applique (fiche `complement_differentiel_rco`). Voir
 * `ComplementDifferentielRco` du Python.
 */
export class ComplementDifferentielRco {
  constructor(paquet, macro) {
    this.macro = macro;
    const complement = paquet.complement_differentiel_rco ?? {};
    this._smic = new Map((complement.smic_net ?? []).map(([annee, valeur, fiabilite]) => [
      annee, [valeur, fiabilite]]));
    this._fiche = complement.fiche ?? null;
  }

  /** La fiche préparée, telle que le paquet la porte. */
  fiche() {
    return this._fiche;
  }

  /** Les paramètres de la version qui vaut à `dateEffet` (AAAA-MM-JJ). */
  regle(dateEffet) {
    if (this._fiche === null) {
      return { ...SANS_COMPLEMENT_DIFFERENTIEL };
    }
    const version = applicable(this._fiche, { "liquidation.date_effet": dateEffet });
    return { ...(version === null ? SANS_COMPLEMENT_DIFFERENTIEL : version.parametres) };
  }

  /**
   * Le SMIC net agricole horaire du 1er janvier de l'année ; null avant la
   * première ; au-delà de la dernière, celle-ci revalorisée sur le SMIC brut.
   *
   * @returns {[number, number]|null} valeur, et fiabilité.
   */
  smicNet(annee) {
    if (this._smic.size === 0) {
      return null;
    }
    const annees = [...this._smic.keys()];
    const premiere = Math.min(...annees);
    if (annee < premiere) {
      return null;
    }
    if (this._smic.has(annee)) {
      return this._smic.get(annee);
    }
    const derniere = Math.max(...annees);
    const [valeur, fiabilite] = this._smic.get(derniere);
    return [valeur * this.macro.coefficientSmic(derniere, annee),
      Math.min(fiabilite, Fiabilite.ESTIMEE)];
  }
}

/**
 * Décote de la fonction publique — article L. 14 du code des pensions.
 *
 * Deux paramètres, lus à l'ANNÉE DE LIQUIDATION parce que la montée en charge
 * voulue par la loi du 21 août 2003 est calendaire et non générationnelle : le
 * coefficient de minoration par trimestre, d'un huitième de point par an de
 * 0,125 % en 2006 à 1,25 % en 2015, et le nombre de trimestres retranchés à la
 * LIMITE D'ÂGE pour obtenir l'âge d'annulation, de seize en 2006 à zéro en
 * 2020. Rien avant 2006 : la décote n'existait pas dans la fonction publique.
 * Les deux se lisent à l'année où le droit s'ouvre, non à celle du départ :
 * c'est `anneeOuvertureDesDroits` (`droit/ouvrir.js`) qui la fournit.
 */
export class DecoteFonctionPublique {
  /** @param {object} paquet @param {string} cle table du paquet à lire. */
  constructor(paquet, cle = "decote_fonction_publique") {
    this._table = paquet[cle] ?? {};
    this._annees = Object.keys(this._table).map(Number).sort((a, b) => a - b);
  }

  /** @returns {[number, number, number]|null} trimestres, coefficient, fiabilité. */
  parametres(annee) {
    if (this._annees.length === 0 || annee < this._annees[0]) {
      return null;
    }
    let applicable = this._annees[0];
    for (const candidate of this._annees) {
      if (candidate > annee) {
        break;
      }
      applicable = candidate;
    }
    return this._table[String(applicable)];
  }
}

/**
 * Décote des régimes spéciaux — réforme de 2008, montée en charge.
 *
 * LES RÉGIMES SPÉCIAUX N'ONT PAS DÉCOTÉ DE 1,25 % DÈS 2009. La réforme de 2008
 * leur donne la décote de la fonction publique AVEC QUATRE ANS DE RETARD :
 * rien avant le 1er juillet 2010, puis un dixième du taux plein, un dixième de
 * plus chaque 1er juillet jusqu'à 1,25 % en 2019. Opposer 1,25 % à un cheminot
 * parti en 2011, c'est décoter dix fois trop — et, la décote étant plafonnée à
 * vingt trimestres, lui retirer 25 % de sa pension au lieu de 2,5 %.
 *
 * L'âge d'annulation suit le même retard : l'âge de référence du régime —
 * l'âge d'ouverture du droit majoré de cinq ans, non la limite d'âge du grade
 * — diminué de seize trimestres en 2010, de rien à partir de 2024.
 */
export class DecoteRegimesSpeciaux extends DecoteFonctionPublique {
  constructor(paquet) {
    super(paquet, "decote_regimes_speciaux");
  }
}

/**
 * Minimum garanti de la fonction publique — article L. 17 du code des pensions.
 *
 * Ce n'est pas un plancher proratisé mais un BARÈME EN ESCALIER sur la durée de
 * services, rapporté à un traitement de référence gelé : celui de l'indice
 * majoré 227 au 1er janvier 2004, revalorisé depuis comme les pensions civiles
 * (L. 16). Quinze ans de services en ouvrent 57,5 %, trente ans 95 %, quarante
 * ans la totalité.
 */
export class MinimumGaranti {
  constructor(paquet, macro, revalorisations = null) {
    this.macro = macro;
    // Les revalorisations des pensions civiles : les décrets jusqu'en 2008,
    // l'article L. 161-23-1 ensuite. Voir `MinimumGaranti` du Python.
    this._revalorisations = revalorisations === null ? [] : [
      ...revalorisations.fonction_publique.filter((r) => r.date_effet < "2009-01-01"),
      ...revalorisations.generales.filter((r) => r.date_effet >= "2009-01-01"),
    ];
    const contenu = paquet.minimum_garanti ?? {};
    this._bareme = contenu.bareme ?? {};
    this._point = contenu.point_indice ?? {};
    this._montants = contenu.montants ?? {};
    this._anneesBareme = Object.keys(this._bareme).map(Number).sort((a, b) => a - b);
    this._anneesMontants = Object.keys(this._montants).map(Number).sort((a, b) => a - b);
    // L'indice majoré dont le traitement est celui de l'indice 100 (article 7
    // du décret n° 85-1148), par date d'effet : [année, mois, jour, indice,
    // fiabilité], dans l'ordre ; le premier alinéa, puis le second, par
    // dérogation pour le minimum garanti, jusqu'en 2003.
    this._indice100 = contenu.indice_100 ?? [];
    this._indice100DuMinimum = contenu.indice_100_du_minimum ?? [];
    // Le point à chaque relèvement, depuis 1960 : [année, mois, jour, euros par an, plus
    // haut indice qu'il paie ou null, fiabilité].
    this._pointReleves = contenu.point_releves ?? [];
  }

  /**
   * L'indice majoré et la fiabilité d'une série de l'article 7 le premier jour
   * de `mois`, ou `null` avant sa première date.
   */
  static _indiceAuPremier(serie, annee, mois) {
    let applicable = null;
    for (const [debutAnnee, debutMois, debutJour, indice, fiabilite] of serie) {
      if (debutAnnee < annee || (debutAnnee === annee
          && (debutMois < mois || (debutMois === mois && debutJour <= 1)))) {
        applicable = [indice, fiabilite];
      }
    }
    return applicable;
  }

  /**
   * Le traitement brut annuel de l'indice 100 de la fonction publique au
   * premier jour de `mois` : celui de l'indice majoré que l'article 7 du décret
   * n° 85-1148 lui fait correspondre ce jour-là, au point de l'année (au
   * 1er janvier ; le dernier connu au-delà de la série), et sa fiabilité.
   * `null` avant la rédaction d'origine de l'article, le 5 novembre 1985, ou
   * sans point. Voir le Python.
   */
  traitementDeLIndice100(annee, mois) {
    const applicable = MinimumGaranti._indiceAuPremier(this._indice100, annee, mois);
    const point = this._pointIndice(annee);
    if (applicable === null || point === null) {
      return null;
    }
    return [applicable[0] * point[0], Math.min(applicable[1], point[1])];
  }

  /** Barème en vigueur l'année de liquidation, ou ``null`` avant 1976. */
  bareme(anneeLiquidation) {
    if (this._anneesBareme.length === 0 || anneeLiquidation < this._anneesBareme[0]) {
      return null;
    }
    let applicable = this._anneesBareme[0];
    for (const candidate of this._anneesBareme) {
      if (candidate > anneeLiquidation) {
        break;
      }
      applicable = candidate;
    }
    return this._bareme[String(applicable)];
  }

  /**
   * Les trimestres de bonification que le barème d'une année compte au plus en
   * sus des services effectifs ; `null`, tous, avant 2004. La loi n° 2003-775
   * (article 66, V) les borne à cinq ans en 2004, puis quatre, trois, deux et un
   * en 2008.
   */
  bonifications(anneeLiquidation) {
    const bareme = this.bareme(anneeLiquidation);
    return bareme === null || bareme === undefined ? 0 : bareme[6];
  }

  _pointIndice(annee) {
    const annees = Object.keys(this._point).map(Number).filter((a) => a <= annee);
    if (annees.length === 0) {
      return null;
    }
    return this._point[String(Math.max(...annees))];
  }

  /**
   * Le traitement annuel d'un point pour cet indice majoré au premier jour de `mois`, et sa
   * fiabilité, ou `null` avant 1960. En 1994, l'article 3 du décret n° 85-1148 en fixe un
   * plus haut jusqu'à l'indice majoré 275.
   */
  _pointAuPremier(annee, mois, indice) {
    const ouvert = ([a, m, j, , maximum]) => (a < annee || (a === annee
      && (m < mois || (m === mois && j <= 1)))) && (maximum === null || indice <= maximum);
    const applicable = this._pointReleves.findLast(ouvert);
    return applicable === undefined ? null : [applicable[3], applicable[5]];
  }

  /**
   * Le point au premier jour de `mois`, en 1994 celui des indices au-dessus de 275, et sa
   * fiabilité ; `null` avant 1960, où commence la série.
   */
  pointDuMois(annee, mois) {
    return this._pointAuPremier(annee, mois, Infinity);
  }

  /**
   * Le point auquel le traitement des `nombre` premiers mois de l'année a été touché, en
   * moyenne ; `null` avant 1960. Celui d'une année sans hausse est le sien, au bit près.
   */
  pointMoyen(annee, nombre = MOIS_PAR_AN) {
    const enJanvier = this.pointDuMois(annee, 1);
    if (enJanvier === null) {
      return null;
    }
    let hausses = 0.0;
    for (let mois = 2; mois <= nombre; mois += 1) {
      hausses += this.pointDuMois(annee, mois)[0] - enJanvier[0];
    }
    return enJanvier[0] + hausses / nombre;
  }

  /** L'année où commence la série du point. */
  get premiereAnneeDuPoint() {
    return Math.min(...Object.keys(this._point).map(Number));
  }

  /**
   * Ce que devient un traitement indiciaire du 1er janvier d'une année à celui d'une autre :
   * un fonctionnaire garde son indice, son traitement suit le point. `null` quand la série ne
   * couvre pas les deux années. Le traitement qu'une pension liquide se lit, lui, au jour
   * (`coefficientDuDernierTraitement` de `revalorisation.js`).
   */
  ratioPointIndice(depart, arrivee) {
    const de = this._pointIndice(depart);
    const a = this._pointIndice(arrivee);
    if (de === null || a === null || !(de[0] > 0)) {
      return null;
    }
    return a[0] / de[0];
  }

  /**
   * Montant plein du minimum garanti, quarante ans de services, pour une
   * pension prenant effet au premier jour de `mois`.
   *
   * Depuis 2004, la valeur de l'indice majoré 227 au 1er janvier 2004,
   * revalorisée comme les pensions civiles jusqu'à la date d'effet, depuis le
   * montant publié le plus récent ; au-delà de la dernière revalorisation
   * connue, sur les prix. Avant 2004, le gel n'existe pas et c'est le
   * traitement de l'indice 100, celui de l'indice majoré que le second alinéa
   * de l'article 7 du décret n° 85-1148 donne à ce jour, au point de ce jour.
   * Voir `reference` du Python.
   */
  reference(anneeLiquidation, mois = 1) {
    const bareme = this.bareme(anneeLiquidation);
    if (bareme === null || bareme === undefined) {
      return null;
    }
    const indice = bareme[0];
    const fiabiliteBareme = bareme[5];

    if (anneeLiquidation <= MinimumGaranti.ANNEE_GEL
        && this._montants[String(anneeLiquidation)] === undefined) {
      const applicable = anneeLiquidation < MinimumGaranti.ANNEE_GEL
        ? MinimumGaranti._indiceAuPremier(this._indice100DuMinimum, anneeLiquidation, mois)
        : [indice, fiabiliteBareme];
      let point = null;
      if (applicable !== null) {
        point = anneeLiquidation < MinimumGaranti.ANNEE_GEL
          ? this._pointAuPremier(anneeLiquidation, mois, applicable[0])
          : this._pointIndice(anneeLiquidation);
      }
      if (point === null) {
        return null;
      }
      return [applicable[0] * point[0], Math.min(fiabiliteBareme, applicable[1], point[1])];
    }

    if (this._anneesMontants.length === 0) {
      return null;
    }
    const anterieures = this._anneesMontants.filter((a) => a <= anneeLiquidation);
    const ancre = anterieures.length
      ? anterieures[anterieures.length - 1]
      : this._anneesMontants[0];
    let [valeur, fiabilite] = this._montants[String(ancre)];
    const [coefficient, fiabiliteChaine] = this.revalorisation(
      `${String(ancre).padStart(4, "0")}-01-01`,
      `${String(anneeLiquidation).padStart(4, "0")}-${String(mois).padStart(2, "0")}-01`);
    valeur *= coefficient;
    const derniere = this._revalorisations.length
      ? Number(this._revalorisations[this._revalorisations.length - 1].date_effet.slice(0, 4))
      : ancre;
    if (anneeLiquidation > Math.max(derniere, ancre)) {
      valeur *= this.macro.coefficientPrix(Math.max(derniere, ancre), anneeLiquidation);
    }
    return [valeur * indice / MinimumGaranti.INDICE_REFERENCE,
      Math.min(fiabiliteBareme, fiabilite, fiabiliteChaine)];
  }

  /**
   * Le coefficient des revalorisations des pensions civiles qui tombent après
   * `depuis` et au plus tard à `jusqua` (dates ISO), et sa fiabilité ; en
   * 2020, la tranche du coefficient de l'article L. 161-25, 1 %. Voir
   * `revalorisation` du Python.
   */
  revalorisation(depuis, jusqua) {
    let coefficient = 1.0;
    let fiabilite = Fiabilite.CERTIFIEE;
    for (const ligne of this._revalorisations) {
      if (ligne.date_effet > jusqua || ligne.date_effet <= depuis) {
        continue;
      }
      if (ligne.par_tranche && !((ligne.superieur_a === null || 0.0 > ligne.superieur_a)
          && (ligne.au_plus === null || 0.0 <= ligne.au_plus))) {
        continue;
      }
      coefficient *= ligne.coefficient;
      fiabilite = Math.min(fiabilite, ligne.fiabilite);
    }
    return [coefficient, fiabilite];
  }

  /**
   * Ce que vaut un indice majoré au premier jour de `mois`, revalorisé comme la
   * référence du minimum garanti depuis le 1er janvier 2004 : la rente viagère
   * d'invalidité lit l'indice 681 (L. 28). Avant, elle lisait « le triple du
   * traitement brut afférent à l'indice 100 » : la même part, trois fois, de la
   * référence d'alors. Voir `valeur_d_un_indice` du Python.
   */
  valeurDUnIndice(indice, annee, mois = 1) {
    const reference = this.reference(annee, mois);
    const bareme = this.bareme(annee);
    if (reference === null || reference === undefined || bareme === null
        || bareme === undefined) {
      return null;
    }
    const entier = annee < MinimumGaranti.ANNEE_GEL ? MinimumGaranti.INDICE_REFERENCE
      : bareme[0];
    return [reference[0] * indice / entier, reference[1]];
  }

  /**
   * La part du montant plein que valent des années entières de services, quinze
   * au moins : le tableau de la loi, la totalité à quarante ans et, à quinze,
   * jamais moins que le plancher publié, en part de l'indice 227.
   */
  _part(anneeDuBareme, annees) {
    const [indice, part, pointsBas, pointsHaut, seuil, , , plancher] = this.bareme(anneeDuBareme);
    const duree = annees * 4;
    if (duree >= MinimumGaranti.SEUIL_HAUT) {
      return 1.0;
    }
    if (duree === MinimumGaranti.SEUIL_BAS && plancher !== null) {
      return Math.max(part, plancher * MinimumGaranti.INDICE_REFERENCE / indice);
    }
    return part + (Math.min(duree, seuil) - MinimumGaranti.SEUIL_BAS) * pointsBas
      + Math.max(0, duree - seuil) * pointsHaut;
  }

  /**
   * Plancher opposable pour une durée de services donnée.
   *
   * Le montant se pose aux années entières, et les trimestres entre deux suivent
   * la ligne droite : c'est ainsi que le Bulletin officiel du service des
   * pensions le publie, trimestre par trimestre, de 2006 à 2012.
   *
   * Sous quinze ans, deux règles : le c de L. 17 — un quinzième de 57,5 % par
   * année — ne vaut plus, depuis la loi du 9 novembre 2010, que pour
   * l'invalidité ; le d rapporte le montant plein, par année de services, à la
   * durée qui ouvre le pourcentage maximum. `dureeMaximum` est ce dénominateur ;
   * `null` garde le c. `anneeDuBareme` est celle dont les parts valent, quand le
   * règlement du régime garde celles d'une autre année que la pension ; la
   * référence reste celle de la date d'effet.
   */
  montant(anneeLiquidation, trimestresServices, dureeMaximum = null, mois = 1,
    anneeDuBareme = anneeLiquidation) {
    const bareme = this.bareme(anneeDuBareme);
    const reference = this.reference(anneeLiquidation, mois);
    if (bareme === null || bareme === undefined || reference === null) {
      return null;
    }
    const duree = Math.max(0, Math.min(trimestresServices, MinimumGaranti.SEUIL_HAUT));
    if (duree <= 0) {
      return null;
    }
    let taux;
    if (duree < MinimumGaranti.SEUIL_BAS && dureeMaximum) {
      taux = duree / dureeMaximum;
    } else if (duree < MinimumGaranti.SEUIL_BAS) {
      taux = this._part(anneeDuBareme, 15) * duree / MinimumGaranti.SEUIL_BAS;
    } else {
      const annees = Math.floor(duree / 4);
      const entieres = this._part(anneeDuBareme, annees);
      taux = entieres
        + (this._part(anneeDuBareme, annees + 1) - entieres) * (duree / 4 - annees);
    }
    return [reference[0] * taux, reference[1]];
  }

  /**
   * Le minimum garanti d'une pension de tant d'`annuites` : le montant de L. 17 pour
   * cette durée, réduit à proportion des trimestres liquidables qui y manquent, « 4 %
   * par année manquante » pour vingt-cinq (RATP, décret n° 2008-637, article 27, 1°).
   */
  montantDAnnuites(annuites, trimestresLiquidables, annee, mois, anneeDuBareme) {
    const plein = 4 * annuites;
    const entier = this.montant(annee, plein, null, mois, anneeDuBareme);
    return entier === null ? null
      : [entier[0] * Math.min(trimestresLiquidables / plein, 1), entier[1]];
  }
}

/** Quinze ans de services, en trimestres : première marche du barème. */
MinimumGaranti.SEUIL_BAS = 60;
/** Quarante ans : au-delà, la référence est servie en entier. */
MinimumGaranti.SEUIL_HAUT = 160;
/** Année à partir de laquelle la référence est gelée, puis revalorisée comme les pensions. */
MinimumGaranti.ANNEE_GEL = 2004;
/** Indice majoré auquel se rapportent les montants transcrits. */
MinimumGaranti.INDICE_REFERENCE = 227;

/**
 * Valeur du trimestre et coefficient de majoration, par date d'effet.
 *
 * Portage de `BaremesTrimestre` : la pension minière est la durée de services,
 * majorée du coefficient de l'article 131-1 du décret n° 46-2769, multipliée
 * par la valeur du trimestre de la date d'effet (article 131). Les deux
 * grandeurs sont lues au mois de la liquidation ; au-delà de la dernière
 * ligne, la valeur suit les prix de l'année écoulée, le coefficient le
 * quotient du salaire moyen de l'année écoulée sur ses prix, jamais moins que
 * un.
 */
export class BaremesTrimestre {
  constructor(paquet, macro) {
    this.macro = macro;
    this._tables = new Map();
    for (const [nom, lignes] of Object.entries(paquet.baremes_trimestre ?? {})) {
      this._tables.set(nom, lignes
        .map(([annee, mois, valeur, coefficient, fiabilite]) => (
          [new DateMois(annee, mois).rang, valeur, coefficient, fiabilite]))
        .sort((a, b) => a[0] - b[0]));
    }
  }

  /**
   * `[valeur du trimestre, coefficient, fiabilité]` en vigueur à la date, ou
   * `null` avant la première ligne — la fiche reprend alors.
   */
  valeurs(nom, date) {
    const table = this._tables.get(nom);
    if (!table || table.length === 0 || date.rang < table[0][0]) {
      return null;
    }
    let retenue = table[0];
    for (const ligne of table) {
      if (ligne[0] > date.rang) {
        break;
      }
      retenue = ligne;
    }
    const [rang, valeurLue, coefficientLu, fiabilite] = retenue;
    if (retenue !== table[table.length - 1]) {
      return [valeurLue, coefficientLu, fiabilite];
    }
    const derniere = DateMois.depuisRang(rang).annee;
    if (date.annee <= derniere) {
      return [valeurLue, coefficientLu, fiabilite];
    }
    const valeur = valeurLue * this.macro.coefficientPrix(derniere - 1, date.annee - 1);
    let coefficient = coefficientLu;
    for (let annee = derniere + 1; annee <= date.annee; annee += 1) {
      coefficient *= Math.max(
        1.0,
        (1.0 + this.macro.salaire_moyen.valeur(annee - 1))
          / (1.0 + this.macro.inflation.valeur(annee - 1)),
      );
    }
    return [valeur, coefficient, Fiabilite.ESTIMEE];
  }
}

/**
 * Minimum vieillesse — allocation de solidarité aux personnes âgées (ASPA).
 *
 * Allocation DIFFÉRENTIELLE qui porte les ressources au montant du barème.
 * Ce n'est pas une pension : condition d'âge, de ressources du foyer et de
 * demande, et récupérable sur les successions.
 */
export class MinimumVieillesse {
  constructor(paquet, macro) {
    this.macro = macro;
    this._table = paquet.minimum_vieillesse ?? {};
    this._annees = Object.keys(this._table).map(Number).sort((a, b) => a - b);
    // Le barème d'un couple d'allocataires, qui est aussi le plafond de
    // ressources de tout couple : le foyer qui déclare un conjoint, et l'accueil.
    this._tableCouple = paquet.minimum_vieillesse_couple ?? {};
    // Jusqu'en 2006, le minimum vieillesse à deux étages, une ligne par année
    // depuis la loi du 14 mars 1941 (action 138, étape 6).
    this._deuxEtages = paquet.minimum_vieillesse_avant_2007 ?? {};
  }

  /**
   * Le minimum vieillesse à deux étages de l'année, s'il a cours : de 1941 à
   * 2006 ; `null` avant la loi du 14 mars 1941, et depuis l'ASPA. Voir
   * `deux_etages` du Python.
   */
  deuxEtages(annee) {
    if (annee > MinimumVieillesse.DERNIERE_ANNEE_A_DEUX_ETAGES) {
      return null;
    }
    const ligne = this._deuxEtages[String(annee)];
    if (ligne === undefined) {
      return null;
    }
    const [avts, supplementaire, supplementaireMenage, plafond, plafondCouple, fiabilite] = ligne;
    return { avts, supplementaire: supplementaire ?? 0.0, supplementaireMenage,
      plafond, plafondCouple, fiabilite };
  }

  _enVigueur(table, annee) {
    const annees = Object.keys(table).map(Number).sort((a, b) => a - b);
    if (annees.length === 0) {
      return null;
    }
    if (table[String(annee)] !== undefined) {
      return table[String(annee)];
    }
    const anterieures = annees.filter((a) => a < annee);
    const ancre = anterieures.length
      ? anterieures[anterieures.length - 1]
      : annees[0];
    const [valeur, fiabilite] = table[String(ancre)];
    return [valeur * this.macro.coefficientPrix(ancre, annee), fiabilite];
  }

  /** Montant maximal d'une personne seule, l'année demandée. */
  plafond(annee) {
    return this._enVigueur(this._table, annee);
  }

  /** Montant maximal d'un couple d'allocataires, et plafond de tout couple, l'année demandée. */
  plafondCouple(annee) {
    return this._enVigueur(this._tableCouple, annee);
  }
}

/** Âge d'ouverture de droit commun de l'ASPA. */
MinimumVieillesse.AGE_OUVERTURE = 65;
/**
 * L'ASPA remplace l'AVTS et l'allocation supplémentaire le 13 janvier 2007 :
 * jusqu'en 2006, le minimum tient en deux étages.
 */
MinimumVieillesse.DERNIERE_ANNEE_A_DEUX_ETAGES = 2006;

/**
 * Le maximum de la pension du régime des cultes, le mois demandé : la fraction
 * de pension des périodes d'avant 1998 le proratise. Les arrêtés le fixent de
 * 1979 à 1997, pour l'année ; depuis, il suit à leur date les revalorisations
 * des pensions du régime général, jusqu'à l'ancre que publie la caisse, puis
 * les prix. Voir `MaximumDesCultes` dans donnees/tables_du_droit.py.
 */
export class MaximumDesCultes {
  constructor(paquet, macro, revalorisations) {
    this.macro = macro;
    this.revalorisations = revalorisations;
    this._table = paquet.cultes_maximum_pension ?? {};
    this._annees = Object.keys(this._table).map(Number).sort((a, b) => a - b);
  }

  /**
   * Le montant annuel en vigueur au 1er du mois, et sa fiabilité, ou `null`
   * avant la création du régime.
   */
  valeur(annee, mois = 1) {
    if (this._table[String(annee)] !== undefined) {
      return this._table[String(annee)];
    }
    const anterieures = this._annees.filter((a) => a < annee);
    if (anterieures.length === 0) {
      return null;
    }
    const ancre = anterieures[anterieures.length - 1];
    const [valeur, fiabilite] = this._table[String(ancre)];
    if (ancre <= MaximumDesCultes.DERNIER_ARRETE) {
      const [coefficient, fiabiliteRevalorisations] = this.revalorisations.generale(
        `${ancre}-01-01`, `${annee}-${String(mois).padStart(2, "0")}-01`, false, valeur / 12);
      return [valeur * coefficient, Math.min(fiabilite, fiabiliteRevalorisations)];
    }
    return [valeur * this.macro.coefficientPrix(ancre, annee), fiabilite];
  }
}

/** La dernière année qu'un arrêté fixe. */
MaximumDesCultes.DERNIER_ARRETE = 1997;

/**
 * Trimestres accordés au titre des enfants, enfant par enfant, lus dans les
 * versions des fiches qui les portent (docs/architecture.md, § 4.1).
 *
 * Le module en servait huit par enfant, à tout assuré, à toute date et dans
 * tout régime. Le droit n'en a jamais servi autant : la majoration de durée
 * d'assurance n'existe pas avant 1972, elle vaut un an par enfant jusqu'en
 * 1974, elle est attribuée à la mère, et la fonction publique ne l'applique
 * pas — elle a sa propre bonification, qui vaut un an par enfant né avant 2004
 * et deux trimestres pour les enfants nés depuis.
 *
 * Chaque dispositif a sa fiche, que le paquet porte préparée
 * (`versions_des_fiches`) : ses versions forment un partage de la date d'effet
 * de la pension et de la naissance de l'enfant. Voir `actuel.py`.
 */
export class MajorationsPourEnfants {
  constructor(paquet) {
    const fiches = paquet.versions_des_fiches ?? {};
    this._fiches = new Map();
    for (const [dispositif, nom] of Object.entries(MajorationsPourEnfants.FICHES)) {
      if (nom in fiches) {
        this._fiches.set(dispositif, fiches[nom]);
      }
    }
  }

  /**
   * Ce que le dispositif accorde pour un enfant né ce jour (AAAA-MM-JJ), à une
   * pension qui prend effet à `dateEffet` : `{fiche, version, texte,
   * trimestres, services, condition, fiabilite}`, ou `null` quand le droit ne
   * donne rien — dispositif pas encore né ou jamais né dans ce régime, assuré
   * qui n'en est pas le bénéficiaire, enfant qui n'a pas l'âge que la version
   * exige, nombre d'enfants qu'elle exige non atteint, enfant au-delà du
   * nombre qu'elle retient au plus. `naissances` sont
   * celles de tous les enfants nés avant la date d'effet. L'âge des enfants
   * se lit au jour `ageAu`, la date d'effet sauf pour la pension liquidée à
   * nouveau, dont la version est celle du jour de la liquidation à nouveau et
   * l'éducation celle de la date d'effet. Voir `par_enfant` du Python.
   */
  parEnfant(dispositif, sexe, naissance, dateEffet, naissances, ageAu = null) {
    ageAu ??= dateEffet;
    const fiche = this._fiches.get(dispositif);
    if (fiche === undefined) {
      return null;
    }
    const situation = { "enfant.naissance": naissance, "liquidation.date_effet": dateEffet };
    const dates = {};
    for (const nom of fiche.dates_qui_decident) {
      dates[nom] = situation[nom];
    }
    const version = applicable(fiche, dates);
    if (version === null) {
      return null;
    }
    const parametres = version.parametres;
    const ageMinimum = parametres.age_minimum ?? null;
    const eleve = (jour) => ageMinimum === null
      || anneesRevolues(jour, ageAu) >= Number(ageMinimum);
    let trimestres = Number(parametres.trimestres_par_enfant);
    let services = Number(parametres.services_par_enfant);
    if ((parametres.trimestres_premier_enfant ?? null) !== null
        && naissances.every((jour) => naissance <= jour)) {
      // Le premier enfant de la fratrie a sa part : voir `par_enfant` du
      // Python.
      trimestres = Number(parametres.trimestres_premier_enfant);
      services = Math.min(services, trimestres);
    }
    if ((parametres.trimestres_second_de_deux ?? null) !== null
        && naissances.length === 2
        && naissances.every((jour) => naissance >= jour)
        && naissances.some((jour) => jour < naissance)) {
      // Le second d'une fratrie de deux : voir `par_enfant` du Python.
      trimestres = Number(parametres.trimestres_second_de_deux);
      services = Number(parametres.services_second_de_deux);
    }
    const neufAns = parametres.eleve_neuf_ans ?? null;
    if (neufAns !== null && anneesRevolues(naissance, ageAu) >= Number(neufAns.age)) {
      // L'ENFANT ÉLEVÉ NEUF ANS avant seize ans a sa bonification doublée à la
      // CCI de Paris (règlement de 1997, titre A, article 6) : celui qui a neuf
      // ans à la date d'effet. Voir `par_enfant` du Python.
      trimestres = Number(neufAns.trimestres);
      services = Number(neufAns.services);
    }
    // D. 351-1-7 : un trimestre à la naissance, puis un au terme de chaque
    // année d'éducation, dans la limite de la version ; à Mayotte, de 2003 à
    // 2011, un par période de deux ans (décret n° 2003-589, article 4).
    const pas = Number(parametres.annees_par_trimestre_d_education ?? 1);
    const education = (jour) => Math.min(Number(parametres.trimestres_par_enfant),
      1 + Math.floor(anneesRevolues(jour, ageAu) / pas)) - 1;
    if (parametres.par_annee_d_education) {
      trimestres = Math.min(trimestres, 1 + education(naissance));
      services = Math.min(services, trimestres);
    }
    if (trimestres <= 0 || !eleve(naissance)) {
      return null;
    }
    // TROIS ENFANTS AU PLUS à Mayotte : les aînés de ceux que la version
    // retient. Des jumeaux au rang de la limite l'ont tous deux.
    const aines = naissances.filter((jour) => jour < naissance && eleve(jour));
    const maximum = parametres.enfants_maximum ?? null;
    if (maximum !== null && aines.length >= Number(maximum)) {
      return null;
    }
    const plafond = parametres.trimestres_d_education_par_beneficiaire ?? null;
    if (plafond !== null && parametres.par_annee_d_education) {
      // Une limite des trimestres d'éducation pour tous les enfants de la
      // mère, que les aînés épuisent les premiers : l'autre lecture de
      // l'article 4 du décret n° 2003-589, que la fiche peut choisir.
      const deja = aines.reduce((somme, jour) => somme + education(jour), 0);
      trimestres = 1 + Math.min(trimestres - 1, Math.max(0, Number(plafond) - deja));
      services = Math.min(services, trimestres);
    }
    const beneficiaire = parametres.beneficiaire;
    if (!MajorationsPourEnfants.BENEFICIAIRES.includes(beneficiaire)) {
      throw new Error(`${fiche.id}.${version.id} : bénéficiaire inconnu, '${beneficiaire}'`);
    }
    if (beneficiaire === "mere" && sexe !== "F") {
      return null;
    }
    if (naissances.filter(eleve).length < Number(parametres.enfants_minimum ?? 1)) {
      return null;
    }
    return {
      fiche: fiche.id,
      version: version.id,
      texte: version.texte,
      trimestres,
      services,
      condition: parametres.condition ?? "tout_enfant",
      fiabilite: fiabiliteDepuisTexte(parametres.fiabilite),
    };
  }
}

/** La fiche de chaque dispositif, dans `data/reference/regles/`. */
MajorationsPourEnfants.FICHES = Object.freeze({
  mda: "majoration_duree_assurance_enfants",
  bonifications: "enfants_fonction_publique",
  enfants_sncf: "enfants_sncf",
  enfants_ratp: "enfants_ratp",
  enfants_ieg: "enfants_ieg",
  enfants_crpcen: "enfants_crpcen",
  enfants_comedie_francaise: "enfants_comedie_francaise",
  enfants_banque_de_france: "enfants_banque_de_france",
  enfants_cci_paris: "cci_paris_enfants",
  enfants_mayotte: "enfants_mayotte",
});
/** Les bénéficiaires qu'une version peut désigner. */
MajorationsPourEnfants.BENEFICIAIRES = Object.freeze(["mere"]);

/**
 * Les fiches de la réversion (domaine « reversion »), dont le moteur lit les
 * versions : celle du régime général et des régimes alignés, celle de la
 * fonction publique, celles de l'Agirc-Arrco, du RAFP, de l'Ircantec et de la
 * complémentaire des indépendants (docs/architecture.md, § 4.1).
 * Chaque fiche, que le paquet porte préparée (`versions_des_fiches`), dit ses
 * régimes ; les autres n'en ont pas encore, et la réversion le dit. Voir
 * `Reversions` du Python.
 */
export class Reversions {
  constructor(paquet, revalorisations) {
    this.revalorisations = revalorisations;
    const fiches = paquet.versions_des_fiches ?? {};
    this._fiches = new Map();
    this._parRegime = new Map();
    for (const nom of Reversions.FICHES) {
      if (!(nom in fiches)) {
        continue;
      }
      this._fiches.set(nom, fiches[nom]);
      for (const regime of fiches[nom].regimes ?? []) {
        if (!this._parRegime.has(regime)) {
          this._parRegime.set(regime, nom);
        }
      }
    }
    // Le minimum annuel de la réversion du régime général (D. 353-1) et le
    // plafond trimestriel de sa majoration de 11,1 % (D. 353-4) : une ancre
    // par année, le montant en vigueur à son 31 décembre.
    this._minimum = paquet.minimum_reversion ?? {};
    this._plafondMajoration = paquet.plafond_majoration_reversion ?? {};
    // La limite forfaitaire annuelle de cumul des réversions d'avant juillet
    // 2004 (D. 355-1) et la majoration forfaitaire annuelle par enfant à
    // charge (L. 353-5, R. 353-11).
    this._limiteCumul = paquet.limite_cumul_reversion ?? {};
    this._majorationEnfant = paquet.majoration_forfaitaire_enfant_reversion ?? {};
    // Le minimum de pension annuel de la SNCF (décret n° 2008-639, article 15,
    // IV), dont la réversion garde une part (article 18) : les ancres que le
    // texte écrit, que l'article 30 revalorise entre elles.
    this._minimumPensionSncf = paquet.minimum_pension_sncf ?? {};
  }

  /**
   * Le montant en vigueur au 31 décembre de l'année ; `null` avant le premier.
   * Après le dernier paru, il suit les pensions, comme leurs textes le veulent
   * (L. 161-23-1) : la réversion d'un départ à venir se compte aux euros de ce
   * départ.
   */
  _enVigueur(table, annee) {
    const anterieures = Object.keys(table).map(Number).filter((a) => a <= annee);
    if (anterieures.length === 0) {
      return null;
    }
    const ancre = Math.max(...anterieures);
    const [montant, fiabilite] = table[String(ancre)];
    const [coefficient, fiabiliteDuCoefficient] = this.revalorisations.generale(
      `${ancre}-12-31`, `${annee}-12-31`, false, null);
    return [montant * coefficient, Math.min(fiabilite, fiabiliteDuCoefficient)];
  }

  /** Le minimum annuel de la réversion du régime général, en euros de `annee`. */
  minimum(annee) {
    return this._enVigueur(this._minimum, annee);
  }

  /** Le plafond TRIMESTRIEL de la majoration de 11,1 %, en euros de `annee`. */
  plafondMajoration(annee) {
    return this._enVigueur(this._plafondMajoration, annee);
  }

  /**
   * La limite forfaitaire ANNUELLE de cumul de D. 355-1, en euros de `annee`.
   * Après la dernière parue, elle ne suit pas les pensions : 73 % de leur
   * maximum, la moitié du plafond de la sécurité sociale, elle suit celui-ci.
   */
  limiteCumul(annee) {
    const derniere = Math.max(...Object.keys(this._limiteCumul).map(Number));
    const macro = this.revalorisations.macro;
    if (macro === null || !Number.isFinite(derniere) || annee <= derniere) {
      return this._enVigueur(this._limiteCumul, annee);
    }
    const [montant, fiabilite] = this._limiteCumul[String(derniere)];
    const plafond = macro.plafond_securite_sociale;
    return [montant * plafond.valeur(annee) / plafond.valeur(derniere),
      Math.min(fiabilite, plafond.fiabilite(annee))];
  }

  /** La majoration forfaitaire ANNUELLE par enfant à charge, en euros de `annee`. */
  majorationEnfant(annee) {
    return this._enVigueur(this._majorationEnfant, annee);
  }

  /**
   * L'ancre du minimum de pension ANNUEL de la SNCF en vigueur l'année
   * `annee`, `[son année, montant, fiabilité]`, que l'article 30 revalorise
   * jusqu'à `annee` ; `null` avant le 1er juillet 2008.
   */
  minimumPensionSncf(annee) {
    const anterieures = Object.keys(this._minimumPensionSncf).map(Number)
      .filter((a) => a <= annee);
    if (anterieures.length === 0) {
      return null;
    }
    const ancre = Math.max(...anterieures);
    return [ancre, ...this._minimumPensionSncf[String(ancre)]];
  }

  /**
   * La fiche préparée `nom`, ou `null` : celle de la majoration forfaitaire
   * pour enfant à charge, qui ne sert pas seule.
   */
  fiche(nom) {
    return this._fiches.get(nom) ?? null;
  }

  /** La fiche préparée de la réversion d'un régime, ou `null`. */
  ficheDuRegime(regime) {
    const nom = this._parRegime.get(regime);
    return nom === undefined ? null : this._fiches.get(nom);
  }

  /**
   * La version de `fiche` pour une réversion qui prend effet à `dateEffet`,
   * ouverte par un décès du jour `deces` (AAAA-MM-JJ).
   */
  version(fiche, dateEffet, deces) {
    const situation = { "liquidation.date_effet": dateEffet, "conjoint.deces": deces };
    const dates = {};
    for (const nom of fiche.dates_qui_decident) {
      dates[nom] = situation[nom];
    }
    const choisie = applicable(fiche, dates);
    // Une version qui renvoie à une autre fiche (L. 643-7, au régime général)
    // est celle de cette fiche aux mêmes dates.
    const renvoi = choisie?.parametres?.renvoi ?? null;
    if (renvoi === null) {
      return choisie;
    }
    if (!this._fiches.has(renvoi)) {
      throw new Error(`${fiche.id} : renvoi à la fiche ${renvoi}, que le paquet ne porte pas`);
    }
    return this.version(this._fiches.get(renvoi), dateEffet, deces);
  }
}

/** Les fiches de la réversion que le moteur lit, dans cet ordre. */
Reversions.FICHES = Object.freeze([
  "reversion", "reversion_fonction_publique", "reversion_agirc_arrco",
  "reversion_rafp", "reversion_ircantec", "reversion_rci", "reversion_nrco", "reversion_crpcen",
  "reversion_ieg", "reversion_sncf", "reversion_carcdsf", "reversion_cavamac",
  "reversion_fspoeie", "reversion_cnavpl", "reversion_carmf", "reversion_asv_medecins",
  "reversion_cese", "reversion_cci_paris", "ravgdt_reversion",
  "cultes_alsace_moselle_reversion",
  "reversion_chemins_fer_secondaires", "majoration_forfaitaire_reversion",
]);

/**
 * Les fiches de l'invalidité et de l'inaptitude (docs/architecture.md, § 11),
 * dont le moteur lit les versions : la substitution de la pension
 * d'invalidité (`substitution`), l'inaptitude au travail (`inaptitude`), la
 * retraite pour invalidité des fonctionnaires (`fonction_publique`), le départ
 * anticipé des assurés handicapés (`handicap`) et celui des agents des régimes
 * spéciaux (`handicap_special`). Le paquet les porte préparées
 * (`versions_des_fiches`), avec leurs régimes. Voir `Invalidites` du Python.
 */
export class Invalidites {
  constructor(paquet) {
    const fiches = paquet.versions_des_fiches ?? {};
    this._fiches = {};
    for (const nom of Object.values(Invalidites.FICHES)) {
      if (nom in fiches) {
        this._fiches[nom] = fiches[nom];
      }
    }
    this._regimes = new Map();
  }

  /** Les fiches préparées, sous leur nom. */
  fiches() {
    return this._fiches;
  }

  /** Les régimes qui appliquent les règles de cette fiche. */
  regimes(fiche) {
    if (!this._regimes.has(fiche)) {
      const preparee = this._fiches[Invalidites.FICHES[fiche]];
      this._regimes.set(fiche, new Set(preparee === undefined ? [] : preparee.regimes ?? []));
    }
    return this._regimes.get(fiche);
  }

  /**
   * La version de cette fiche pour une pension qui prend effet à `dateEffet`
   * (AAAA-MM-JJ), ou `null`.
   */
  version(fiche, dateEffet) {
    const preparee = this._fiches[Invalidites.FICHES[fiche]];
    if (preparee === undefined) {
      return null;
    }
    return applicable(preparee, { "liquidation.date_effet": dateEffet });
  }

  /**
   * Les mêmes fiches, celle-ci retirée : ses régimes n'appliquent plus rien de
   * ses règles. Voir `Invalidites.sans` du Python.
   */
  sans(fiche) {
    const copie = Object.create(Invalidites.prototype);
    copie._fiches = Object.fromEntries(Object.entries(this._fiches)
      .filter(([nom]) => nom !== Invalidites.FICHES[fiche]));
    copie._regimes = new Map();
    return copie;
  }
}

/** Les fiches, sous le nom que le moteur leur donne. */
Invalidites.FICHES = Object.freeze({
  substitution: "pension_d_invalidite_substituee",
  inaptitude: "inaptitude_au_travail",
  fonction_publique: "retraite_pour_invalidite_fonction_publique",
  handicap: "retraite_anticipee_handicap",
  handicap_special: "retraite_anticipee_handicap_regimes_speciaux",
});

/**
 * Les fiches des carrières hors de France (docs/architecture.md, § 11), dont le
 * moteur lit les versions — la totalisation des périodes étrangères
 * (`totalisation`), la pension proratisée (`proratisation`), le minimum
 * contributif d'une pension proratisée (`minimum`), la résidence de
 * l'allocation de solidarité aux personnes âgées (`residence`) —, et le tableau
 * des accords, qui dit l'accord en vigueur avec chaque État. Le paquet les
 * porte (`versions_des_fiches`, `accords_internationaux`). Voir
 * `CarrieresHorsDeFrance` du Python.
 */
export class CarrieresHorsDeFrance {
  constructor(paquet) {
    const fiches = paquet.versions_des_fiches ?? {};
    this._fiches = {};
    for (const nom of Object.values(CarrieresHorsDeFrance.FICHES)) {
      if (nom in fiches) {
        this._fiches[nom] = fiches[nom];
      }
    }
    this._regimes = new Map();
    this.accords = paquet.accords_internationaux ?? {};
  }

  /** Les fiches préparées, sous leur nom. */
  fiches() {
    return this._fiches;
  }

  /** Les régimes qui appliquent les règles de cette fiche. */
  regimes(fiche) {
    if (!this._regimes.has(fiche)) {
      const preparee = this._fiches[CarrieresHorsDeFrance.FICHES[fiche]];
      this._regimes.set(fiche, new Set(preparee === undefined ? [] : preparee.regimes ?? []));
    }
    return this._regimes.get(fiche);
  }

  /** La version de cette fiche à ces dates qui décident (AAAA-MM-JJ), ou `null`. */
  version(fiche, dates) {
    const preparee = this._fiches[CarrieresHorsDeFrance.FICHES[fiche]];
    return preparee === undefined ? null : applicable(preparee, dates);
  }

  /**
   * L'accord que le tableau donne à cet État pour une pension qui prend effet à
   * `dateEffet` (AAAA-MM-JJ) : celui qui est alors en vigueur, et qui prend en
   * compte les périodes accomplies avant lui. `null` quand aucun ne l'est, ou
   * que l'État n'est pas au tableau.
   */
  accord(pays, dateEffet) {
    const etat = Object.hasOwn(this.accords, pays) ? this.accords[pays] : null;
    for (const accord of etat?.accords ?? []) {
      if (accord.de <= dateEffet && (accord.a === undefined || accord.a === null
          || dateEffet < accord.a)) {
        return accord;
      }
    }
    return null;
  }
}

/** Les fiches, sous le nom que le moteur leur donne. */
CarrieresHorsDeFrance.FICHES = Object.freeze({
  totalisation: "totalisation_des_periodes_etrangeres",
  proratisation: "pension_proratisee",
  minimum: "minimum_contributif_international",
  residence: "residence_et_minimum_vieillesse",
});

/**
 * La durée de services qui ouvre une pension dans chaque régime spécial.
 *
 * C'est la condition dont l'article R. 173-15 du code de la sécurité sociale
 * fait dépendre la priorité du régime spécial pour les trimestres des enfants :
 * il les accorde « si celui-ci est susceptible d'accorder en vertu de ses
 * propres règles une pension à l'intéressé ». Les textes, régime par régime,
 * sont dans l'en-tête de `legislation/services_ouvrant_pension.csv`.
 */
export class ServicesOuvrantPension {
  constructor(paquet) {
    this._table = paquet.services_ouvrant_pension ?? {};
  }

  /**
   * Années de services exigées de l'agent radié à cette date (ISO), et la
   * fiabilité de la ligne ; null pour un régime que la table ne porte pas. La
   * clé des militaires se lit, elle, à la date du premier engagement.
   * `enFonctions` dit que l'agent part en fonctions, sa radiation ne précédant
   * pas son départ : la SEITA n'exige alors plus rien (article 110 du décret
   * n° 62-766).
   *
   * Une ligne peut dire autrement qui est « en fonctions » : l'agent qui a
   * atteint en fonctions un âge (`age_en_fonctions`), qu'il liquide alors ou
   * plus tard, et qui servait déjà à une date (`en_service_au`). `agent` le
   * dit : `{ age (à la radiation), servaitLe(date ISO) }` ; sans lui, ces
   * conditions ne sont pas remplies.
   * C'est la fonction publique : la pension sans durée de services de qui atteint
   * soixante ans en fonctions (loi n° 48-1450, art. 6, III, 3° ; décret n° 49-1416,
   * art. 8, 2°), gardée aux agents en fonctions le 1er décembre 1964 (loi
   * n° 64-1339, art. 6 ; décrets n° 65-773, art. 71, et n° 65-836, art. 36).
   *
   * Une ligne peut aussi valoir pour l'agent radié avant sa date, si sa pension
   * prend effet depuis celle qu'elle donne (`pension_depuis`) : `agent.effet`,
   * date ISO. Ce sont les IEG, à qui l'année d'affiliation de 2008 suffit
   * quelle que soit la cessation (statut national, annexe 3, article 1er).
   *
   * @returns {[number, number]|null} années exigées, fiabilité.
   */
  annees(regime, radiation, enFonctions, agent = null) {
    let retenue = null;
    for (const [depuis, annees, anneesEnFonctions, fiabilite, age = null, enServiceAu = null,
      pensionDepuis = null] of this._table[regime] ?? []) {
      if (depuis > radiation && !(pensionDepuis !== null && agent?.effet >= pensionDepuis)) {
        break;
      }
      const enFonctionsALAge = age === null
        ? enFonctions : agent !== null && agent.age + 1e-9 >= age;
      const servait = enServiceAu === null
        || (agent !== null && agent.servaitLe(enServiceAu));
      const exigees = enFonctionsALAge && servait && anneesEnFonctions !== null
        ? anneesEnFonctions : annees;
      retenue = [exigees, fiabilite];
    }
    return retenue;
  }
}

/**
 * Surcote parentale — article L. 351-1-2-1 du code de la sécurité sociale.
 *
 * Contrepartie du recul de l'âge légal : un assuré qui avait sa durée requise un
 * an avant l'âge légal s'est vu imposer par la loi du 14 avril 2023 une année de
 * travail de plus qui ne lui rapportait rien, la surcote ordinaire ne comptant
 * qu'au-delà de l'âge légal. La loi comble ce trou pour les parents : 1,25 % par
 * trimestre cotisé dans l'année qui précède l'âge légal, quatre au plus, dès
 * que cet âge atteint 63 ans.
 */
export class SurcoteParentale {
  constructor(paquet) {
    this._table = paquet.surcote_parentale ?? [];
  }

  /**
   * @returns {[number, number, number, number]|null} âge légal minimal, taux par
   * trimestre, plafond de trimestres, fiabilité.
   */
  parametres(anneeLiquidation) {
    for (const [debut, fin, age, taux, maximum, fiabilite] of this._table) {
      if (anneeLiquidation >= debut && anneeLiquidation <= fin) {
        return [age, taux, maximum, fiabilite];
      }
    }
    return null;
  }
}

/**
 * Majoration pour enfants de l'Agirc-Arrco, par période d'ACQUISITION des
 * points — portage de `MajorationsEnfantsPoints` : 10 à 30 % pour l'Arrco
 * d'avant 1999, 5 % de 1999 à 2011, 8 à 24 % pour l'Agirc d'avant 2012, 10 %
 * depuis (accord du 17 novembre 2017, article 94) ; aux points de l'Agirc
 * d'avant 2012, le pourcentage de service de l'année où la majoration est
 * SERVIE (accord du 9 février 1994, article 2) : 10 à 30 % jusqu'en 1994, 96 %
 * de ce barème en 1995, 85 % en 1996, 80 % depuis 1997.
 */
export class MajorationsEnfantsPoints {
  /** L'année de service que le barème sert à qui ne la dit pas : la dernière. */
  static SERVI_DEPUIS_TOUJOURS = 2100;

  constructor(paquet) {
    // { régime : [[début, fin, barème, fiabilité, servi début, servi fin], …] }
    this._table = paquet.majoration_enfants_points ?? {};
  }

  /**
   * Taux des points que `regime` a inscrits en `annee`, servis en
   * `anneeService` (la dernière année de la table sans elle), ou `null`.
   */
  taux(regime, annee, nombreEnfants, anneeService = null) {
    const service = anneeService ?? MajorationsEnfantsPoints.SERVI_DEPUIS_TOUJOURS;
    for (const [debut, fin, bareme, , serviDebut, serviFin] of this._table[regime] ?? []) {
      if (annee >= debut && annee <= fin && service >= serviDebut && service <= serviFin) {
        return bareme[Math.min(nombreEnfants, bareme.length - 1)];
      }
    }
    return null;
  }

  /**
   * Les années de service, après `anneeService`, où le taux des points que
   * `regime` a inscrits en `annee` change, et le taux de chacune, dans
   * l'ordre : le pourcentage de service de l'Agirc, de 1995 à 1997.
   */
  etapes(regime, annee, nombreEnfants, anneeService) {
    return (this._table[regime] ?? [])
      .filter(([debut, fin, , , serviDebut]) => annee >= debut && annee <= fin
        && serviDebut > anneeService)
      .map(([, , bareme, , serviDebut]) => [
        serviDebut, bareme[Math.min(nombreEnfants, bareme.length - 1)]])
      .sort((a, b) => a[0] - b[0]);
  }
}

/**
 * Départ anticipé pour carrière longue — article L. 351-1-1.
 *
 * La principale porte d'entrée avant l'âge légal, et la seule qui se déduise de
 * la carrière elle-même : la pénibilité, l'invalidité et l'inaptitude demandent
 * des informations que le modèle n'a pas.
 */
export class CarriereLongue {
  /**
   * Les portes se lisent dans les versions de la fiche `carriere_longue`, que
   * le paquet porte (`fiches_datees`, note de décision 0009, étape 3) : la
   * date d'effet de la pension choisit la version, la génération ses portes.
   * Sous un droit contrefactuel, la fiche est celle que sa pile de couches a
   * résolue (`fiches`) : la couche garde la version d'avant la réforme qu'elle
   * écarte.
   */
  constructor(paquet, fiches = null) {
    this._fiches = fiches ?? new FichesDatees(paquet);
    // Les rédactions de D. 351-1-2, que le paquet porte parmi les versions
    // des fiches : ses natures réputées cotisées et leurs limites.
    this._reputes = (paquet.versions_des_fiches ?? {})[CarriereLongue.FICHE_DES_REPUTES]
      ?? null;
  }

  /**
   * La version de la fiche qui vaut pour une pension prenant effet à
   * `dateEffet` (AAAA-MM-JJ), telle que le paquet la porte ; `null` sans
   * fiche ou sans version.
   */
  version(dateEffet) {
    return this._fiches.versionAuxDates(CarriereLongue.FICHE, { [DATE_D_EFFET]: dateEffet });
  }

  /**
   * Les portes qu'une version ouvre à une génération, pour une pension
   * prenant effet à `dateEffet` : ses lignes, et celles que ses renvois
   * écrivent. Un renvoi (« l'âge prévu à l'article L. 161-17-2 minoré de deux
   * ans et six mois », D. 351-1-1, II, depuis 2023) ne vaut que pour les
   * générations que le texte lui nomme ; il prend la porte de la règle
   * générale qu'il adapte (`ligne`), à l'âge qu'il lit dans la version de
   * l'âge légal de la même date, pour la génération de l'assuré.
   */
  _lignes(version, dateEffet, generation) {
    const lignes = [...(version.portes ?? [])];
    for (const renvoi of version.renvois ?? []) {
      const [debut, fin] = renvoi.generations ?? [null, null];
      if ((debut !== null && generation < debut - 1e-9)
          || (fin !== null && generation > fin - 1e-9)) {
        continue;
      }
      const modele = lignes.find((porte) => porte[0] === CarriereLongue.GENERATION_GENERALE
        && Object.entries(renvoi.ligne ?? {}).every(([colonne, valeur]) =>
          porte[CarriereLongue.COLONNES.indexOf(colonne)] === valeur));
      const ici = `${CarriereLongue.FICHE}.${version.id}`;
      if (modele === undefined) {
        throw new Error(`${ici} : le renvoi adapte une porte que la version n'écrit pas`);
      }
      const lu = valeurDuRenvoi(this._fiches, ici, renvoi, dateEffet, generation);
      if (lu === null) {
        continue;
      }
      const porte = [...modele];
      porte[0] = debut ?? CarriereLongue.GENERATION_GENERALE;
      porte[1] = fin;
      porte[4] = lu[0];
      porte[7] = Math.min(modele[7], lu[1]);
      lignes.push(porte);
    }
    return lignes;
  }

  /**
   * Les portes opposables à cette carrière : celles de la version en vigueur
   * à sa date d'effet, et pour chaque porte — borne d'entrée ET supplément de
   * trimestres —, parmi les lignes qui couvrent sa génération, celle de la
   * plus haute génération (D. 351-1-1, II). Une ligne ne couvre que les
   * générations que le texte lui nomme, jusqu'à sa fin exclue : la porte des
   * débuts avant dix-sept ans du décret du 2 juillet 2012 ne s'ouvre qu'aux
   * nés de 1952 et de 1953. Une borne d'entrée peut ouvrir deux portes :
   * avant 2023, débuter avant seize ans ouvrait cinquante-six ans avec huit
   * trimestres de plus, ou cinquante-huit avec quatre. `null` quand la version
   * n'en porte aucune, avant 2004.
   */
  portes(carriere, fonctionPublique = false) {
    const date = carriere.dateLiquidation;
    const dateEffet = `${String(date.annee).padStart(4, "0")}-`
      + `${String(date.mois).padStart(2, "0")}-01`;
    const version = this.version(dateEffet);
    if (version === null || !version.portes) {
      return null;
    }
    const generation = carriere.generation;
    const retenues = new Map();
    for (const [gen, fin, ageMax, trimestresDebut, ageDepart, supplement, assurance, fiabilite]
      of this._lignes(version, dateEffet, generation)) {
      if (gen > generation + 1e-9 || (fin !== null && generation > fin - 1e-9)) {
        continue;
      }
      const clePorte = `${ageMax}|${supplement}`;
      const actuelle = retenues.get(clePorte);
      if (actuelle === undefined || gen > actuelle[0]) {
        retenues.set(clePorte,
          [gen, [ageMax, trimestresDebut, ageDepart, supplement, fiabilite, assurance]]);
      }
    }
    const portes = [...retenues.values()].sort((a, b) => a[1][0] - b[1][0])
      .map(([, porte]) => porte);
    if (!fonctionPublique) {
      return portes;
    }
    // Les fonctionnaires n'ont chaque porte qu'à sa date : voir le Python.
    const liquidation = carriere.dateLiquidation.rang;
    return portes.filter(([, , ageDepart]) => {
      const depuis = CarriereLongue.PORTES_FONCTION_PUBLIQUE_DEPUIS.get(ageDepart);
      return depuis === undefined || liquidation >= depuis;
    });
  }

  /**
   * Le rang du mois depuis lequel les fonctionnaires ont les `portes` que cette carrière
   * trouve à son départ : le premier de leur version, ou celui de la dernière ouverte.
   */
  portesDepuis(carriere) {
    const date = carriere.dateLiquidation;
    const [debut] = this.version(`${String(date.annee).padStart(4, "0")}-`
      + `${String(date.mois).padStart(2, "0")}-01`).bornes[DATE_D_EFFET];
    return Math.max(debut === null ? -Infinity : premierMoisDepuis(debut).rang,
      ...[...CarriereLongue.PORTES_FONCTION_PUBLIQUE_DEPUIS.values()]
        .filter((rang) => rang <= date.rang));
  }

  /** Les régimes qui opposent la durée sont-ils tous ceux des fonctionnaires ? */
  deLaFonctionPublique(codes) {
    const liste = [...codes];
    return liste.length > 0
      && liste.every((code) => CarriereLongue.REGIMES_FONCTION_PUBLIQUE.has(code));
  }

  /** La durée que la porte majore : la durée fixe des fonctionnaires avant 2009. */
  requisDe(carriere, requis, fonctionPublique) {
    return fonctionPublique
      && carriere.dateLiquidation.rang < CarriereLongue.DUREE_FIXE_FONCTION_PUBLIQUE_AVANT
      ? CarriereLongue.DUREE_FIXE_FONCTION_PUBLIQUE : requis;
  }

  /**
   * La durée cotisée que le dispositif oppose, périodes réputées comprises.
   *
   * Deux listes fermées s'ajoutent aux trimestres réellement cotisés :
   * l'article D. 351-1-2 — service national, incapacité temporaire, chômage
   * indemnisé, maternité, invalidité, AVPF —, chacune sous sa propre limite et
   * selon sa rédaction à la date d'effet, que
   * {@link CarriereLongue#reputesAssimiles} tient ; et l'article
   * D. 351-1-2-1, qui répute cotisés jusqu'à deux trimestres de la majoration
   * pour enfants pour les pensions prenant effet au 1er septembre 2026 (LFSS
   * 2026 article 104 ; décret n° 2026-700 ; circulaire Cnav 2026-29, point
   * 1.2.3.8).
   */
  cotisesReputes(carriere, trimestresCotises, trimestresEnfants) {
    const cotises = trimestresCotises + this.reputesAssimiles(carriere);
    if (trimestresEnfants <= 0 || carriere.age_liquidation === null) {
      return cotises;
    }
    if (carriere.dateLiquidation.rang < CarriereLongue.ENFANTS_REPUTES_COTISES_DEPUIS) {
      return cotises;
    }
    return cotises
      + Math.min(CarriereLongue.ENFANTS_REPUTES_COTISES_MAXIMUM, trimestresEnfants);
  }

  /**
   * Ce que les périodes assimilées ajoutent à la durée cotisée.
   *
   * La rédaction de D. 351-1-2 en vigueur à la date d'effet dit quelles
   * natures il répute cotisées, et sous quelles limites, chacune sur toute la
   * carrière : rien avant 2004, le chômage depuis novembre 2012, l'invalidité
   * depuis avril 2014, l'AVPF depuis septembre 2023. Une période dont la
   * nature est dans plusieurs limites les consomme toutes ; une limite sans
   * plafond — la maternité depuis avril 2014 — n'en consomme aucun. Voir le
   * Python.
   */
  reputesAssimiles(carriere) {
    const anneeLiquidation = carriere.anneeLiquidation;
    const date = carriere.dateLiquidation;
    const version = this._reputes === null ? null : applicable(this._reputes, {
      "liquidation.date_effet":
        `${String(date.annee).padStart(4, "0")}-${String(date.mois).padStart(2, "0")}-01`,
    });
    if (version === null) {
      return 0;
    }
    const limites = version.parametres.limites;
    const restants = limites.map((limite) => limite.trimestres);
    let reputes = 0;
    for (const ligne of carriere.lignes) {
      if (ligne.cotise || !ligne.reputes_cotises_nature
          || ligne.annee > anneeLiquidation) {
        continue;
      }
      const siennes = [];
      limites.forEach((limite, rang) => {
        if (limite.natures.includes(ligne.reputes_cotises_nature)) {
          siennes.push(rang);
        }
      });
      if (siennes.length === 0) {
        continue;
      }
      let pris = carriere.trimestresRetenus(ligne);
      for (const rang of siennes) {
        if (restants[rang] !== null) {
          pris = Math.min(pris, restants[rang]);
        }
      }
      if (pris <= 0) {
        continue;
      }
      for (const rang of siennes) {
        if (restants[rang] !== null) {
          restants[rang] -= pris;
        }
      }
      reputes += pris;
    }
    return reputes;
  }

  /**
   * Âge le plus précoce ouvert par le dispositif, ou ``null``.
   *
   * Jusqu'en octobre 2012, la porte exige aussi une durée d'assurance, tous
   * régimes, de huit trimestres au-delà de la durée requise (chapeau de
   * D. 351-1-1, rédactions de 2003 et de 2010) : `trimestresAssurance` est
   * celle que le taux lit ; sans elle, la condition n'est pas lue. `agricoles`
   * sont les trimestres validés au régime des non-salariés agricoles, année
   * par année (`entreePrecoce`). Voir le Python.
   *
   * @returns {[number, number]|null} âge de départ et fiabilité.
   */
  ageDeDepart(carriere, anneeLiquidation, trimestresCotises, requis, etrangers = null,
    fonctionPublique = false, trimestresAssurance = null, agricoles = null) {
    const portes = this.portes(carriere, fonctionPublique);
    if (portes === null) {
      return null;
    }
    requis = this.requisDe(carriere, requis, fonctionPublique);

    let meilleur = null;
    for (const [ageMax, trimestresDebut, ageDepart, supplement, fiabilite, assurance]
      of portes) {
      if (!this.entreePrecoce(carriere, anneeLiquidation, ageMax, trimestresDebut, etrangers,
        agricoles) || trimestresCotises < requis + supplement) {
        continue;
      }
      if (assurance !== null && trimestresAssurance !== null
          && trimestresAssurance < requis + assurance) {
        continue;
      }
      // Départage identique à celui de Python, qui compare des couples
      // (âge, fiabilité) : à âge égal, la fiabilité la plus basse l'emporte.
      if (meilleur === null || ageDepart < meilleur[0]
          || (ageDepart === meilleur[0] && fiabilite < meilleur[1])) {
        meilleur = [ageDepart, fiabilite];
      }
    }
    return meilleur;
  }

  /**
   * Âge le plus précoce que le dispositif ouvrirait à qui continue de cotiser
   * jusqu'à son départ, ou `null`.
   *
   * `ageDeDepart` répond à une liquidation DATÉE ; ici la question est celle
   * qui date un cas type. La condition d'entrée précoce se lit telle quelle ;
   * la condition de durée se projette : il manque `requis + supplément −
   * cotisés` trimestres, et une année de cotisation en rend quatre, la
   * soustraction étant signée ; la durée d'assurance d'avant novembre 2012 se
   * projette de même. Chaque porte ouvre au plus tardif de son âge et des âges
   * où ses durées sont réunies, et la plus précoce l'emporte.
   */
  agePropose(carriere, anneeLiquidation, trimestresCotises, requis, ageLiquidation,
    etrangers = null, fonctionPublique = false, trimestresAssurance = null, agricoles = null) {
    const portes = this.portes(carriere, fonctionPublique);
    if (portes === null) {
      return null;
    }
    requis = this.requisDe(carriere, requis, fonctionPublique);
    let meilleur = null;
    for (const [ageMax, trimestresDebut, ageDepart, supplement, , assurance] of portes) {
      if (!this.entreePrecoce(carriere, anneeLiquidation, ageMax, trimestresDebut, etrangers,
        agricoles)) {
        continue;
      }
      let atteint = ageLiquidation + (requis + supplement - trimestresCotises) / 4.0;
      if (assurance !== null && trimestresAssurance !== null) {
        atteint = Math.max(atteint,
          ageLiquidation + (requis + assurance - trimestresAssurance) / 4.0);
      }
      const candidat = Math.max(ageDepart, atteint);
      if (meilleur === null || candidat < meilleur) {
        meilleur = candidat;
      }
    }
    return meilleur;
  }

  /**
   * La condition d'entrée précoce est-elle remplie pour cette porte ?
   *
   * Cinq trimestres de DURÉE D'ASSURANCE avant la fin de l'année civile des
   * `ageMax` ans (D. 351-1-3), cotisés ou assimilés : la Cnav y compte les
   * périodes de cotisations et les périodes assimilées (circulaires
   * n° 2003-46, point 113, et n° 2026-29, point 1.1.4). Quatre à qui est né
   * au cours du dernier trimestre de l'année civile (D. 351-1-3, 2°) : le modèle
   * lit le mois de naissance. `etrangers`, une `Map` de l'année aux trimestres
   * qu'un accord fait compter hors de France, comptent ici comme en France.
   *
   * Le non-salarié agricole l'est aussi avec QUATRE trimestres validés à son
   * régime à la fin de la même année, quel que soit son mois de naissance :
   * « soit » les conditions de D. 351-1-3, « soit » ceux-là (III de l'article
   * 28 ter du décret n° 55-753 dès 2004, puis D. 732-40 du code rural), « par
   * dérogation à l'article D. 351-1-3 » dans la rédaction de 2026. `agricoles`
   * est la `Map` de l'année à ces trimestres ; sans elle, la voie n'est pas lue.
   */
  entreePrecoce(carriere, anneeLiquidation, ageMax, trimestresDebut, etrangers = null,
    agricoles = null) {
    // Quatre trimestres au plus par année civile, activités cumulées comprises.
    // Cotisée ou assimilée, toute ligne qui valide des trimestres compte.
    const parAnnee = carriere.trimestresParAnnee(carriere.lignes.filter((ligne) => (
      ligne.annee <= carriere.annee_naissance + ageMax && ligne.annee < anneeLiquidation)));
    for (const [annee, trimestres] of etrangers ?? []) {
      if (annee <= carriere.annee_naissance + ageMax && annee < anneeLiquidation) {
        parAnnee.set(annee, (parAnnee.get(annee) ?? 0) + trimestres);
      }
    }
    let acquis = 0;
    for (const trimestres of parAnnee.values()) {
      acquis += Math.min(4, trimestres);
    }
    if (acquis >= trimestresDebut) return true;
    let auRegimeAgricole = 0;
    for (const [annee, trimestres] of agricoles ?? []) {
      if (annee <= carriere.annee_naissance + ageMax && annee < anneeLiquidation) {
        auRegimeAgricole += Math.min(4, trimestres);
      }
    }
    if (auRegimeAgricole >= CarriereLongue.TRIMESTRES_DE_DEBUT_AGRICOLES) return true;
    if (carriere.mois_naissance < CarriereLongue.MOIS_DERNIER_TRIMESTRE) return false;
    if (carriere.dateLiquidation.rang < CarriereLongue.QUATRE_TRIMESTRES_A_LA_FIN_DE_L_ANNEE_DEPUIS) {
      // Avant novembre 2012, dans l'année de l'anniversaire seule.
      acquis = Math.min(4, parAnnee.get(carriere.annee_naissance + ageMax) ?? 0);
    }
    return acquis >= trimestresDebut - 1;
  }
}

/** Premier mois du dernier trimestre civil : un trimestre de moins est dû. */
CarriereLongue.MOIS_DERNIER_TRIMESTRE = 10;
/**
 * Rang de novembre 2012 : dès les pensions de ce mois, ces quatre trimestres se
 * comptent à la fin de l'année de l'anniversaire ; avant, dans cette année
 * seule (D. 351-1-3, 2° ; décret n° 2012-847, article 14).
 */
CarriereLongue.QUATRE_TRIMESTRES_A_LA_FIN_DE_L_ANNEE_DEPUIS = new DateMois(2012, 11).rang;
/**
 * Les trimestres validés à son régime qui tiennent le non-salarié agricole
 * pour entré avant la borne (D. 732-40 du code rural, toutes ses rédactions).
 */
CarriereLongue.TRIMESTRES_DE_DEBUT_AGRICOLES = 4;
/** Rang du mois de septembre 2026 : premières pensions où les enfants comptent. */
CarriereLongue.ENFANTS_REPUTES_COTISES_DEPUIS = 2026 * 12 + 8;
CarriereLongue.ENFANTS_REPUTES_COTISES_MAXIMUM = 2;
/**
 * Les fonctionnaires n'ont la carrière longue que depuis 2005, chaque porte à
 * sa date (L. 25 bis du code des pensions ; loi n° 2004-1370, article 57) :
 * rang du premier mois de chacune, par âge de départ. Les ouvriers de l'État
 * aussi : L. 25 bis leur est « applicable » (loi n° 2004-1484, article 119, II).
 */
CarriereLongue.REGIMES_FONCTION_PUBLIQUE = new Set(
  ["fonction_publique_etat", PENSION_MILITAIRE, "cnracl", "fspoeie"]);
CarriereLongue.PORTES_FONCTION_PUBLIQUE_DEPUIS = new Map([
  [59, new DateMois(2005, 1).rang], [58, new DateMois(2006, 7).rang],
  [56, new DateMois(2008, 1).rang]]);
/** Et la durée y était fixe jusqu'à la rédaction du 19 décembre 2008. */
CarriereLongue.DUREE_FIXE_FONCTION_PUBLIQUE = 160;
CarriereLongue.DUREE_FIXE_FONCTION_PUBLIQUE_AVANT = new DateMois(2009, 1).rang;
/** Les rédactions de D. 351-1-2, une version par rédaction qui change ce qu'il répute cotisé. */
CarriereLongue.FICHE_DES_REPUTES = "carriere_longue_reputes_cotises_autres";
/** La fiche des portes (D. 351-1-1), que le paquet porte dans `fiches_datees`. */
CarriereLongue.FICHE = "carriere_longue";
/** La génération de la règle générale, celle que les adaptations du II précisent. */
CarriereLongue.GENERATION_GENERALE = 1900;
/**
 * Les colonnes d'une porte du paquet, dans l'ordre (`COLONNES_DES_PORTES` de
 * `donnees/tables_de_version.py`) : un renvoi nomme la porte qu'il adapte par
 * l'une d'elles.
 */
CarriereLongue.COLONNES = ["generation", "generation_fin", "age_debut_maximum",
  "trimestres_debut", "age_depart", "trimestres_supplementaires",
  "trimestres_assurance_supplementaires", "fiabilite"];

/** La fiche de la surcote du régime général (D. 351-1-4) et le barème qu'elle porte. */
export const FICHE_DE_LA_SURCOTE = "surcote_regime_general";
export const BAREME_DE_LA_FICHE_DE_LA_SURCOTE = "regime_general";

/** Le rang du premier mois d'un jour AAAA-MM-JJ. */
function rangDuJour(jour) {
  return new DateMois(Number(jour.slice(0, 4)), Number(jour.slice(5, 7))).rang;
}

/**
 * Barème DATÉ de la surcote. Chaque trimestre de surcote garde le taux en
 * vigueur à la date où il a été accompli. Le régime général et les régimes
 * alignés le lisent dans les versions de la fiche `surcote_regime_general`
 * (note de décision 0009, étape 3) : la date d'effet de la pension choisit la
 * rédaction de D. 351-1-4, la date du trimestre sa ligne. La fonction publique
 * (L. 14 III du code des pensions) et la CNBF (R. 653-3) gardent leurs lignes
 * de `legislation/surcote_baremes.csv`.
 */
export class SurcoteBaremes {
  constructor(paquet, fiches = null) {
    // [barème, début, fin, rang minimum, après 65 ans, taux, plafond, fiabilité,
    //  date d'effet depuis laquelle la ligne vaut]
    this._lignes = paquet.surcote_baremes ?? [];
    this._fiches = fiches ?? new FichesDatees(paquet);
  }

  connait(bareme) {
    if (bareme === BAREME_DE_LA_FICHE_DE_LA_SURCOTE) {
      return Boolean(this._fiches.fiches()[FICHE_DE_LA_SURCOTE]);
    }
    return this._lignes.some((ligne) => ligne[0] === bareme);
  }

  /** La version de la fiche qui vaut pour une pension prenant effet à `effet`. */
  _version(effet) {
    if (effet === null || effet === undefined) {
      throw new Error(`${FICHE_DE_LA_SURCOTE} : sans date d'effet, aucune version ne se choisit`);
    }
    const jour = `${String(effet.annee).padStart(4, "0")}-${String(effet.mois).padStart(2, "0")}-01`;
    const version = this._fiches.versionAuxDates(
      FICHE_DE_LA_SURCOTE, { "liquidation.date_effet": jour });
    if (version === null) {
      throw new Error(`${FICHE_DE_LA_SURCOTE} : aucune version pour une pension prenant effet le ${jour}`);
    }
    return version;
  }

  /**
   * L'âge après lequel un trimestre prend le taux majoré, pour une pension
   * prenant effet à `effet` : le soixante-cinquième anniversaire depuis le
   * décret n° 2006-1611 ; `null` quand le barème n'en a pas.
   */
  ageMajore(bareme, effet) {
    if (bareme !== BAREME_DE_LA_FICHE_DE_LA_SURCOTE) {
      return null;
    }
    return this._version(effet).parametres.age_majore ?? null;
  }

  /**
   * Les lignes que le barème oppose à une pension prenant effet à `effet` :
   * pour chacune, [premier rang de mois, dernier rang exclu ou null, rang
   * minimum, après l'âge majoré, taux, plafond, fiabilité, numéro].
   */
  _lignesDe(bareme, effet) {
    if (bareme === BAREME_DE_LA_FICHE_DE_LA_SURCOTE) {
      const version = this._version(effet);
      return (version.parametres.lignes ?? []).map((ligne, numero) => [
        rangDuJour(ligne.depuis), ligne.avant ? rangDuJour(ligne.avant) : null,
        ligne.rang_minimum, Boolean(ligne.apres_l_age_majore), ligne.taux, null,
        version.fiabilite ?? null, numero]);
    }
    const au = effet === null || effet === undefined ? null : effet.annee + (effet.mois - 1) / 12.0;
    const lignes = [];
    this._lignes.forEach((ligne, numero) => {
      const [code, debut, fin, rangMinimum, condition65, taux, maximum, fiab, depuis] = ligne;
      if (code !== bareme) {
        return;
      }
      if (depuis !== null && depuis !== undefined && (au === null || au < depuis - 1e-9)) {
        return;
      }
      // Les bornes du fichier sont des années décimales du premier mois du
      // trimestre, la fin comprise.
      const premier = Math.round(debut * 12 - 1e-6);
      const dernier = Math.round(fin * 12 - 1e-6) + 1;
      lignes.push([premier, dernier, rangMinimum, Boolean(condition65), taux, maximum, fiab, numero]);
    });
    return lignes;
  }

  /**
   * Coefficient de majoration pour ces trimestres de surcote, datés.
   *
   * @param {Array<[DateMois, boolean, number?]>} trimestres premier mois de
   *   chaque trimestre civil de surcote, dans l'ordre, s'il suit l'âge majoré,
   *   et la durée totale d'assurance à son terme.
   * @param {DateMois|null} effet date d'effet de la pension, qui choisit la
   *   version de la fiche (décret n° 2006-1611, article 3).
   * @param {number|null} seuil durée totale au-delà de laquelle s'ouvre une
   *   ligne qui exige un rang de trimestre de surcote, à la place de ce rang :
   *   la MSA des non-salariés, « au-delà de cent soixante-quatre trimestres »
   *   (D. 732-42, décret n° 2006-1611). `null` : le rang.
   * @returns {[number, number|null]} coefficient et fiabilité.
   */
  coefficient(bareme, trimestres, effet = null, seuil = null) {
    const lignes = this._lignesDe(bareme, effet);
    const servis = new Map();
    let total = 0.0;
    let fiabilite = null;
    trimestres.forEach(([date, apres65, duree], indice) => {
      const rang = indice + 1;
      // Le rang du mois, de l'année et du mois : la façade passe des dates
      // qui n'en ont que les champs.
      const mois = date.annee * MOIS_PAR_AN + date.mois - 1;
      let meilleure = null;
      for (const [premier, dernier, rangMinimum, condition65, taux, maximum, fiab, numero] of lignes) {
        if (mois < premier || (dernier !== null && mois >= dernier)) {
          continue;
        }
        const ouverte = seuil !== null && rangMinimum > 1 ? duree > seuil : rang >= rangMinimum;
        if (!ouverte || (condition65 && !apres65)) {
          continue;
        }
        if (maximum !== null && maximum !== undefined && (servis.get(numero) ?? 0) >= maximum) {
          continue;
        }
        if (meilleure === null || taux > meilleure[1]) {
          meilleure = [numero, taux, fiab];
        }
      }
      if (meilleure === null) {
        return;
      }
      servis.set(meilleure[0], (servis.get(meilleure[0]) ?? 0) + 1);
      total += meilleure[1];
      if (meilleure[2] !== null && meilleure[2] !== undefined) {
        fiabilite = fiabilite === null ? meilleure[2] : Math.min(fiabilite, meilleure[2]);
      }
    });
    return [1.0 + total, fiabilite];
  }
}

/**
 * Catalogue des régimes, profils d'affiliation et barèmes du point.
 *
 * Portage de ``src/retraite_notionnelle/donnees/regimes.py``, de la classe
 * ``Affiliations`` de ``carriere.py`` et des deux lecteurs de barèmes de
 * ``scenarios/actuel.py``. Les fiches arrivent déjà normalisées par
 * ``scripts/construire_donnees.py`` : la validation des champs et des familles
 * reste du côté Python, où elle est testée, et n'est pas dupliquée ici.
 */

/**
 * Assiettes reconnues et leur borne exprimée en plafonds de la Sécurité
 * sociale. ``null`` signifie « pas de borne supérieure ».
 */
export const BORNES_ASSIETTE = Object.freeze({
  plafonnee: [0.0, 1.0],
  deplafonnee: [0.0, null],
  tranche_1: [0.0, 1.0],
  tranche_a: [0.0, 1.0],
  tranche_2: [1.0, 8.0],
  // Tranche 2 de l'Arrco d'AVANT la fusion : elle s'arrêtait à trois plafonds,
  // là où celle de l'Agirc-Arrco va jusqu'à huit.
  tranche_2_arrco: [1.0, 3.0],
  // Tranche B de l'Ircantec, et de l'IPACTE avant elle : l'article 7 du décret
  // n° 70-1277 limite l'assiette à 4,75 plafonds, et le décret n° 91-1375 du
  // 30 décembre 1991 la porte à huit « à compter du 1er janvier 1992 ».
  tranche_2_ircantec: [1.0, 4.75],
  tranche_b: [1.0, 4.0],
  tranche_c: [4.0, 8.0],
  // Tranches propres au régime de base des professions libérales : la première
  // s'arrêtait à 0,85 plafond avant 2015, la seconde part de zéro depuis — les
  // deux se recouvrent donc, et c'est bien la règle du régime.
  plafonnee_085_pass: [0.0, 0.85],
  tranche_085_5_pass: [0.85, 5.0],
  plafonnee_5_pass: [0.0, 5.0],
  // Complémentaires des indépendants : le revenu y est plafonné à trois
  // plafonds, à quatre pour les artisans depuis 1997 (D. 635-4, rédaction du
  // 26 février 1997, puis D. 635-7), et la réforme de 2008 y découpe deux
  // tranches — l'article fixe la borne de la première à 33 276 € pour 2008,
  // qui est le plafond de cette année-là.
  plafonnee_3_pass: [0.0, 3.0],
  plafonnee_4_pass: [0.0, 4.0],
  tranche_1_4_pass: [1.0, 4.0],
  // Cipav depuis 2023 : 9 % jusqu'au plafond, 22 % du plafond au triple.
  tranche_1_3_pass: [1.0, 3.0],
  // Cipav en 2024 : la seconde tranche va jusqu'à trois plafonds et demi,
  // puis jusqu'à quatre depuis 2025 (article 2 du décret n° 79-262).
  tranche_1_3_5_pass: [1.0, 3.5],
  // CARPIMKO depuis 2026 : 8,70 % entre un demi et trois plafonds.
  tranche_05_3_pass: [0.5, 3.0],
  // CAVOM depuis 2016 : 12,5 % du revenu, jusqu'à huit plafonds. C'est la
  // borne la plus haute du catalogue libéral, et le décret la fixe en
  // plafonds — 384 480 € en 2026.
  // CAVOM de 2016 à 2019 : quatre plafonds, puis cinq, six et sept
  // (décret n° 2015-1875), huit depuis 2020.
  plafonnee_6_pass: [0.0, 6.0],
  plafonnee_7_pass: [0.0, 7.0],
  plafonnee_8_pass: [0.0, 8.0],
  tranche_1_2_pass: [1.0, 2.0],
  plafonnee_033_pass: [0.0, 0.3333333333333333],
  tranche_033_1_pass: [0.3333333333333333, 1.0],
  // CAVAMAC : le plafond des commissions, que la caisse indexe sur la
  // commission MOYENNE et non sur celui de la Sécurité sociale — 625 777 €
  // en 2026, quand treize plafonds en valent 624 780.
  plafonnee_13_pass: [0.0, 13.0],
  // Complémentaires des sections libérales : la CARMF prélève jusqu'à
  // trois plafonds et demi, le RAAP des artistes-auteurs jusqu'à trois.
  plafonnee_3_5_pass: [0.0, 3.5],
  // Complémentaire des chirurgiens-dentistes : tranche partant d'un plafond
  // de 1997 à 2011, de 0,85 plafond jusqu'en 2025, de 0,65 depuis 2026.
  tranche_1_5_pass: [1.0, 5.0],
  tranche_065_5_pass: [0.65, 5.0],
  hors_primes: [0.0, null],
  primes_uniquement: [0.0, null],
  forfaitaire: [0.0, null],
  sans_objet: [0.0, null],
});


/** Ce qu'un tiers verse pour un euro de l'assuré, quand il paie `part` du
 * total : 2 pour deux tiers, 1,5 pour 60 %. */
function complement(part) {
  return part ? part / (1.0 - part) : 0.0;
}

/**
 * Les paramètres d'un régime qu'une lecture assemble de ses lignes
 * (`Regime.aLaDate`, `Regime.deLAnnee`) : une ligne de liquidation, la
 * structure, une ligne servie et une ligne de cotisation.
 */
export class PeriodeRegime {
  constructor(fiche) {
    Object.assign(this, fiche);
  }

  /** Part du taux que l'assuré supporte lui-même. */
  get tauxCotisationSalarie() {
    return this.taux_cotisation_retraite * this.part_salariale;
  }

  /**
   * Cette tranche au taux `contractuel`, appelé à `appel` : la cotisation et
   * les points changent ensemble, le reste demeure.
   */
  auTaux(contractuel, appel, partSalariale) {
    const propre = new PeriodeRegime({
      ...this,
      taux_cotisation_retraite: contractuel * appel,
      part_salariale: partSalariale,
      ...(this.taux_calcul_points ? { taux_calcul_points: contractuel } : {}),
    });
    Object.defineProperty(propre, "lignes", { value: this.lignes });
    return propre;
  }

  /**
   * Les taux plafonné et déplafonné que verse le cotisant : les taux propres
   * d'un non-salarié quand la période en porte — l'artisan et le commerçant
   * au régime général depuis 2018, D. 633-3 —, ceux de la période sinon.
   */
  tauxDuCotisant(sansEmployeur) {
    let plafonne = this.taux_cotisation_retraite;
    let deplafonne = this.taux_cotisation_deplafonnee;
    if (sansEmployeur) {
      plafonne = this.taux_cotisation_non_salarie ?? plafonne;
      deplafonne = this.taux_cotisation_deplafonnee_non_salarie ?? deplafonne;
    }
    return [plafonne, deplafonne];
  }

  /**
   * Ce que l'assurance maladie verse en plus de ce que paie le professionnel
   * de santé conventionné, son forfait et sa cotisation proportionnelle
   * donnés : voir `PeriodeRegime.prise_en_charge` (regimes.py). Le paquet ne
   * porte ses deux fractions que là où elles servent.
   */
  priseEnCharge(forfait, proportionnelle) {
    return forfait * complement(this.part_assurance_maladie_forfait ?? 0)
      + proportionnelle * complement(this.part_assurance_maladie_taux ?? 0);
  }

  /**
   * Le rapport de la cotisation d'ajustement TOTALE au forfait total, qui
   * fait les points d'ajustement : voir regimes.py.
   */
  ajustementTotal(forfait, proportionnelle) {
    if (forfait <= 0) {
      return 0.0;
    }
    return (proportionnelle / (1.0 - (this.part_assurance_maladie_taux ?? 0)))
      / (forfait / (1.0 - (this.part_assurance_maladie_forfait ?? 0)));
  }

  bornesAssietteEnPass() {
    return this.bornes_en_plafonds || BORNES_ASSIETTE[this.assiette] || [0.0, null];
  }

  /**
   * Bornes de l'assiette EN EUROS de l'année, quelle que soit leur forme.
   *
   * Les bornes en euros priment quand la fiche en porte : un régime qui fixe
   * ses tranches en euros et ne les indexe pas — la complémentaire des avocats,
   * 42 507 € de 2023 à 2026 quand le plafond passait de 43 992 à 48 060 € — ne
   * peut pas être décrit en multiples d'un plafond qui, lui, suit les salaires.
   * Une borne fixée ANNÉE PAR ANNÉE — le plafond propre du RCI de 2013 à 2024 —
   * remplace, l'année qu'elle nomme, celle de l'assiette : la période qui en
   * porte exige donc `annee`.
   */
  bornesAssietteEnEuros(pass, annee = null) {
    const basse = this.borne_basse_euros;
    const haute = this.borne_haute_euros;
    if ((basse !== null && basse !== undefined)
        || (haute !== null && haute !== undefined)) {
      return [basse ?? 0.0, haute ?? null];
    }
    const [borneBasse, borneHaute] = this.bornesAssietteEnPass();
    let enEurosBasse = borneBasse * pass;
    let enEurosHaute = borneHaute === null ? null : borneHaute * pass;
    if (this.borne_basse_par_annee || this.borne_haute_par_annee) {
      if (annee === null || annee === undefined) {
        throw new Error(`${this.regime} : les bornes de l'assiette `
          + "se fixent année par année, et l'année n'est pas donnée");
      }
      const [basseDeLAnnee, hauteDeLAnnee] = this.bornesDeLAnnee(annee);
      if (basseDeLAnnee !== null) enEurosBasse = basseDeLAnnee;
      if (hauteDeLAnnee !== null) enEurosHaute = hauteDeLAnnee;
    }
    return [enEurosBasse, enEurosHaute];
  }

  /**
   * Les bornes en euros que la fiche fixe pour `annee` seule, ou `null` :
   * celles de `borne_basse_par_annee` et `borne_haute_par_annee`, que la fiche
   * de paie lit aussi.
   */
  bornesDeLAnnee(annee) {
    return [this.borne_basse_par_annee?.[annee] ?? null,
      this.borne_haute_par_annee?.[annee] ?? null];
  }

  /**
   * Les bornes en euros qui priment, l'année `annee`, sur celles en plafonds,
   * `null` pour une borne qui reste en plafonds : les tranches que la caisse
   * fixe en euros et n'indexe pas (la CNBF, la CARPIMKO), sinon celles de
   * l'année seule (le plafond propre du RCI). Une tranche fixée en euros sans
   * borne haute est sans limite. Jumeau de `PeriodeRegime.bornes_en_euros`.
   */
  bornesEnEuros(annee) {
    const basse = this.borne_basse_euros;
    const haute = this.borne_haute_euros;
    if ((basse !== null && basse !== undefined)
        || (haute !== null && haute !== undefined)) {
      return [basse ?? 0.0, haute ?? Infinity];
    }
    return this.bornesDeLAnnee(annee);
  }

  /** Assiette qui ouvre droit à ``points_maximum`` points. */
  repereAssiette(pass, smicHoraire) {
    if (this.assiette_repere_smic !== null && this.assiette_repere_smic !== undefined) {
      return this.assiette_repere_smic * smicHoraire;
    }
    const [borneBasse, borneHaute] = this.bornesAssietteEnPass();
    return borneHaute === null ? 0.0 : (borneHaute - borneBasse) * pass;
  }

  /** Assiette en deçà de laquelle la cotisation n'est pas appelée. */
  assietteMinimale(pass) {
    if (this.assiette_minimale_pass === null || this.assiette_minimale_pass === undefined) {
      return 0.0;
    }
    return this.assiette_minimale_pass * pass;
  }

  /**
   * Les points que la garantie minimale assure à une ligne de l'année, ou
   * null si le régime n'en donne pas : l'objectif de la fiche pour une année
   * entière à temps plein au taux de 16 %, proratisé comme la cotisation
   * forfaitaire qui les achète, sur la durée de présence et sur la quotité du
   * temps partiel. Le forfait publié, quand il existe, l'emporte, ramené au
   * taux de la période (`ValeursPoint.garantie`). Voir regimes.py.
   */
  pointsGarantis(part, quotite) {
    if (this.points_minimum_annuels === null || this.points_minimum_annuels === undefined) {
      return null;
    }
    return this.points_minimum_annuels * part * quotite;
  }

  /**
   * Part de la rémunération que ce régime prend en compte : le traitement
   * seul pour la pension civile, les primes seules pour le RAFP — et
   * celles-ci dans la limite de `plafond_primes_traitement` du traitement,
   * 20 % (décret n° 2004-569, art. 2) —, la rémunération entière ailleurs.
   * Le scénario 1 et le compte notionnel découpent tous deux par ici.
   * `partSoumise` : la part de la rémunération qu'est la prime soumise à
   * retenue du statut (`primes.js`), hors des primes du RAFP et du
   * traitement qui les plafonne.
   */
  partDuRevenu(revenu, partPrimes, partSoumise = 0.0) {
    if (this.assiette === "primes_uniquement") {
      const primes = revenu * partPrimes;
      const plafond = this.plafond_primes_traitement;
      if (plafond === null || plafond === undefined) {
        return primes;
      }
      return Math.min(primes, plafond * revenu * (1.0 - partPrimes - partSoumise));
    }
    if (this.assiette === "hors_primes") {
      return revenu * (1.0 - partPrimes);
    }
    return revenu;
  }
}

export class Regime {
  /** Le régime d'une fiche du paquet, qui porte ses quatre blocs (`axes.js`). */
  constructor(fiche) {
    const { structure, liquidation, cotisation, servi, ...reste } = fiche;
    Object.assign(this, reste);
    this._poserLesAxes({ structure, liquidation, cotisation, servi });
  }

  /**
   * Si ce que le régime prélève cette année-là est placé, et non versé aux
   * pensions de l'année : le compte notionnel ne le reçoit pas. La RAFP,
   * toujours ; les assurances sociales de 1930, jusqu'à la fin de 1940.
   */
  provisionne(annee) {
    return this.hors_repartition
      && ((this.repartition_depuis ?? null) === null || annee < this.repartition_depuis);
  }

  /**
   * Les quatre blocs du régime, lignes gelées, et la mémoire des paramètres
   * qu'on en assemble.
   */
  _poserLesAxes(blocs) {
    for (const [bloc, lignes] of Object.entries(blocs)) {
      this[bloc] = lignes.map((l) => (Object.isFrozen(l) ? l : Object.freeze(l)));
    }
    this._assembles = new Map();
  }

  /**
   * Les paramètres assemblés d'une ligne de liquidation, de la structure,
   * d'une ligne servie et d'une ligne de cotisation : une même combinaison
   * rend le même objet.
   */
  _assembler(liquidation, structure, servi, cotisation) {
    const cle = [liquidation, structure, servi, cotisation];
    const rangs = [this.liquidation.indexOf(liquidation), this.structure.indexOf(structure),
      this.servi.indexOf(servi), this.cotisation.indexOf(cotisation)].join("|");
    let assemble = this._assembles.get(rangs);
    if (assemble === undefined) {
      const champs = { regime: this.code };
      for (const ligne of cle) {
        if (ligne === null) continue;
        for (const [champ, valeur] of Object.entries(ligne)) {
          if (champ !== "du" && champ !== "au") champs[champ] = valeur;
        }
      }
      assemble = new PeriodeRegime(champs);
      Object.defineProperty(assemble, "lignes", { value: Object.freeze(cle) });
      this._assembles.set(rangs, assemble);
    }
    return assemble;
  }

  /**
   * Les paramètres qui liquident une pension prenant effet ce jour
   * (AAAA-MM-JJ) : la ligne de liquidation, la structure et la ligne servie en
   * vigueur ce jour-là, et la première tranche de la cotisation de son année,
   * que la liquidation lit pour le salaire de référence. `null` quand aucune
   * ligne de liquidation ne le couvre.
   */
  aLaDate(jour) {
    const liquidation = enVigueurAuJour(this.liquidation, jour);
    if (liquidation === null) {
      return null;
    }
    const annee = Number(jour.slice(0, 4));
    return this._assembler(liquidation, enVigueurAuJour(this.structure, jour),
      enVigueurAuJour(this.servi, jour), tranchesDeLAnnee(this.cotisation, annee)[0] ?? null);
  }

  /**
   * Les paramètres d'une année d'acquisition, un par tranche, dans l'ordre :
   * chaque ligne de cotisation qui couvre l'année, avec la liquidation, la
   * structure et la ligne servie en vigueur au jour `jour` de l'année
   * (AAAA-MM-JJ, son 1er janvier par défaut).
   */
  deLAnnee(annee, jour = premierJanvier(annee)) {
    const liquidation = enVigueurAuJour(this.liquidation, jour);
    const structure = enVigueurAuJour(this.structure, jour);
    const servi = enVigueurAuJour(this.servi, jour);
    return tranchesDeLAnnee(this.cotisation, annee)
      .map((cotisation) => this._assembler(liquidation, structure, servi, cotisation));
  }

  /** Le régime accepte-t-il de nouveaux affiliés cette année-là ? */
  ouvert(annee) {
    if (annee < this.creation) {
      return false;
    }
    return !(this.fermeture !== null && annee >= this.fermeture);
  }

  /** Le régime sert-il encore des droits cette année-là ? */
  vivant(annee) {
    if (annee < this.creation) {
      return false;
    }
    return this.extinction === null || annee < this.extinction;
  }
}

/** La dernière valeur d'une table du paquet `{année: [valeur, fiabilité]}` écrite à
 * `annee` ou avant. */
function enVigueurAnnuelle(table, annee) {
  return enVigueur(Object.fromEntries(
    Object.entries(table).map(([cle, [valeur]]) => [cle, valeur])), annee);
}

/** La dernière valeur d'un barème `{année: valeur}` écrite à `annee` ou avant. */
function enVigueur(bareme, annee) {
  let retenue = null;
  let valeur = null;
  for (const [cle, v] of Object.entries(bareme)) {
    const millesime = Number(cle);
    if (millesime <= annee && (retenue === null || millesime > retenue)) {
      retenue = millesime;
      valeur = v;
    }
  }
  return valeur;
}

function memesChamps(a, b) {
  const cles = Object.keys(a);
  return cles.length === Object.keys(b).length && cles.every((cle) => a[cle] === b[cle]);
}

/**
 * Les lignes de cotisation de l'Agirc-Arrco au taux MOYEN des entreprises, et
 * non au taux minimal de leur fiche : la convention de la page Coût, sous
 * `conventions_cor`. Le taux de cotisation devient le taux moyen multiplié par
 * le taux d'appel de l'année ; depuis 2019, le taux de calcul des points
 * devient le taux moyen. Une ligne se coupe aux années où ces taux changent.
 * Voir donnees/regimes.py, dater_les_taux_moyens.
 */
export function daterLesTauxMoyens(code, fiche, moyens, appels) {
  const resultat = [];
  for (const ligne of fiche.cotisation) {
    const serie = moyens[`${code}|${ligne.assiette}`];
    if (!serie) {
      resultat.push(ligne);
      continue;
    }
    const structure = enVigueurAuJour(fiche.structure, premierJanvier(ligne.du));
    const appelDuBareme = appels.get(structure?.points_de || code) ?? {};
    const derniere = Math.max(...Object.keys(serie).map(Number));
    const fin = ligne.au === null ? Math.max(ligne.du, derniere) : ligne.au;
    const tranches = [];
    for (let annee = ligne.du; annee <= fin; annee += 1) {
      const moyen = enVigueur(serie, annee);
      let champs = {};
      if (moyen !== null && ligne.taux_calcul_points) {
        champs = {
          taux_calcul_points: moyen,
          taux_cotisation_retraite: moyen * ligne.taux_cotisation_retraite
            / ligne.taux_calcul_points,
        };
      } else if (moyen !== null) {
        const appel = enVigueur(appelDuBareme, annee);
        champs = { taux_cotisation_retraite: moyen * (appel === null ? 1.0 : appel) };
      }
      const precedente = tranches.at(-1);
      if (precedente && memesChamps(precedente[2], champs)) {
        precedente[1] = annee;
      } else {
        tranches.push([annee, annee, champs]);
      }
    }
    tranches.forEach(([du, au, champs], rang) => {
      resultat.push({ ...ligne, du, au: rang === tranches.length - 1 ? ligne.au : au, ...champs });
    });
  }
  return resultat;
}

/**
 * Les lignes au jour, deux lignes contiguës aux mêmes champs fondues en une :
 * ce que deviennent les lignes de liquidation quand une déclaration en part.
 */
function fondreLesLignes(lignes) {
  const fondues = [];
  for (const ligne of lignes) {
    const precedente = fondues.at(-1);
    if (precedente !== undefined && precedente.au === ligne.du
      && memesLignes(precedente, ligne)) {
      fondues[fondues.length - 1] = { ...precedente, au: ligne.au };
    } else {
      fondues.push(ligne);
    }
  }
  return fondues;
}

function memesLignes(a, b) {
  const cles = Object.keys(a).filter((c) => c !== "du" && c !== "au");
  return cles.length === Object.keys(b).filter((c) => c !== "du" && c !== "au").length
    && cles.every((c) => Object.hasOwn(b, c)
      && JSON.stringify(a[c]) === JSON.stringify(b[c]));
}

export class CatalogueRegimes {
  /**
   * `tauxMoyens` redate les périodes de l'Agirc-Arrco au taux moyen des
   * entreprises (`daterLesTauxMoyens`) : la convention de la page Coût, que
   * le simulateur allume sous `conventions_cor`.
   */
  constructor(paquet, { tauxMoyens = false } = {}) {
    this.tauxMoyens = tauxMoyens;
    // Le paquet, comme le catalogue Python garde sa racine : la fiche de
    // paie y lit les primes soumises à retenue.
    this.paquet = paquet;
    const moyens = tauxMoyens ? (paquet.taux_moyens ?? {}) : {};
    const appels = new Map();
    for (const [cle, valeurs] of Object.entries(tauxMoyens ? paquet.valeurs_point : {})) {
      const [regime, mesure] = cle.split("|");
      if (mesure === "taux_appel") {
        appels.set(regime, Object.fromEntries(
          Object.entries(valeurs).map(([annee, [valeur]]) => [annee, valeur])));
      }
    }
    const redates = new Set(Object.keys(moyens).map((cle) => cle.split("|")[0]));
    this._regimes = new Map();
    for (const fiche of paquet.regimes) {
      this._regimes.set(fiche.code, new Regime(redates.has(fiche.code)
        ? { ...fiche, cotisation: daterLesTauxMoyens(fiche.code, fiche, moyens, appels) }
        : fiche));
    }
    if (this._regimes.size === 0) {
      throw new Error("aucun régime chargé");
    }
    this.codes = [...this].map(({ code }) => code).sort();
  }

  obtenir(code) {
    const regime = this._regimes.get(code);
    if (regime === undefined) {
      throw new Error(
        `régime inconnu : ${code}. Régimes disponibles : ${this.codes.join(", ")}`,
      );
    }
    return regime;
  }

  contient(code) {
    return this._regimes.has(code);
  }

  /**
   * Le même catalogue, aucune ligne de liquidation ne déclarant plus `code`
   * parmi ses avantages non contributifs : le moteur les lit à la date
   * d'effet, et le régime cesse de servir l'avantage sans qu'aucun code
   * change ; deux lignes contiguës devenues égales se fondent. Voir
   * `_catalogue_sans` d'`avantages.py`.
   */
  sansDeclaration(code) {
    const copie = Object.assign(Object.create(CatalogueRegimes.prototype), this);
    copie._regimes = new Map([...this._regimes].map(([nom, regime]) => {
      const sans = Object.assign(Object.create(Regime.prototype), regime);
      sans._poserLesAxes({
        structure: regime.structure,
        liquidation: fondreLesLignes(regime.liquidation.map((ligne) => (
          (ligne.avantages_non_contributifs ?? []).includes(code)
            ? { ...ligne, avantages_non_contributifs: ligne.avantages_non_contributifs
              .filter((declare) => declare !== code) }
            : ligne))),
        servi: regime.servi,
        cotisation: regime.cotisation,
      });
      return [nom, sans];
    }));
    return copie;
  }

  get taille() {
    return this._regimes.size;
  }

  /** Les régimes des fiches, sans la pension militaire servie à part (`pension-militaire.js`). */
  * [Symbol.iterator]() {
    for (const regime of this._regimes.values()) {
      if (regime.tire_de === undefined) {
        yield regime;
      }
    }
  }

}

/**
 * Une borne d'entrée du routage, en rang de mois : `2020` se lit janvier 2020,
 * `"2023-09"` septembre 2023. Le YAML garde les deux écritures parce que la
 * loi ferme un régime « aux agents recrutés à compter du 1er septembre 2023 »,
 * et non à compter d'une année.
 */
export function rangBorne(borne) {
  if (typeof borne === "number") {
    return new DateMois(borne, 1).rang;
  }
  const [annee, mois] = String(borne).split("-");
  return new DateMois(Number(annee), Number(mois)).rang;
}

/** « 2020 » pour un 1er janvier, « septembre 2023 » sinon. */
export function formaterBorne(borne) {
  return borne.mois === 1 ? String(borne.annee) : String(borne);
}

/**
 * Les familles de statuts, dans l'ordre où le menu du simulateur les range.
 * Copie de `FAMILLES_STATUT` dans `carriere.py`.
 */
export const FAMILLES_STATUT = Object.freeze({
  prive: "Salariés du privé",
  public: "Fonction publique et militaires",
  independant: "Indépendants et professions libérales",
  agricole: "Agriculture",
  special: "Régimes spéciaux",
  outre_mer: "Outre-mer",
  elus: "Élus et assemblées",
  hors_emploi: "Hors emploi",
});

/** Correspondance statut -> régimes, année par année. */
export class Affiliations {
  /**
   * `tauxDesEntreprises` prête au salarié du privé le taux moyen des
   * entreprises à l'Arrco et à l'Agirc (`tranches`). La page Coût l'éteint :
   * son catalogue porte déjà, pour tous les statuts, les taux moyens des cas
   * types du COR (`CatalogueRegimes`, `tauxMoyens`).
   */
  constructor(paquet, { tauxDesEntreprises = true } = {}) {
    this._tauxDesEntreprises = tauxDesEntreprises;
    this._tauxMoyens = paquet.taux_moyens ?? {};
    this._profils = paquet.affiliations;
    if (!this._profils || Object.keys(this._profils).length === 0) {
      throw new Error("aucun profil d'affiliation chargé");
    }
    // `codes`, les statuts qui se déclarent ; `codesDuDroit`, ceux de la pension militaire
    // servie à part compris (`pension-militaire.js`).
    this.codesDuDroit = Object.keys(this._profils).sort();
    this.codes = this.codesDuDroit.filter((code) => !estAPart(code));
    // `maintien`, statut par statut : chaque routage le demande.
    this._maintiens = new Map();
    this._classementsActifs = null;
    this._categoriesMilitaires = null;
    // Les taux propres d'un statut, `tranches` : la fiche, et les taux d'appel.
    this._fiches = new FichesDatees(paquet);
    this._valeursPoint = paquet.valeurs_point ?? {};
    this._parametresPropres = new Map();
    this._tranchesPropres = new Map();
  }

  contient(code) {
    return Object.prototype.hasOwnProperty.call(this._profils, code);
  }

  /**
   * Le profil de ce statut. Une affiliation que le fichier ne nomme pas est
   * refusée, et aussi un nom que tout objet hérite de son prototype
   * (`constructor`, `toString`), que le Python ne connaît pas davantage.
   */
  _profil(code) {
    if (!this.contient(code)) {
      throw new Error(
        `affiliation inconnue : ${code}. Disponibles : ${this.codes.join(", ")}`,
      );
    }
    return this._profils[code];
  }

  libelle(code) {
    return this._profil(code).libelle ?? code;
  }

  /** Le groupe du menu où ce statut se range — une clé de FAMILLES_STATUT. */
  famille(code) {
    return this._profil(code).famille;
  }

  /**
   * Le statut se choisit-il pour un métier ? Non quand le paquet porte
   * `menu: false` : l'assurance volontaire du salarié expatrié, que la saisie
   * dit sur une période passée hors de France. Voir `au_menu` du Python.
   */
  auMenu(code) {
    return this._profil(code).menu !== false;
  }

  /** Les tranches temporelles déclarées par ce statut, telles qu'écrites. */
  periodes(affiliation) {
    return this._profil(affiliation).periodes || [];
  }

  /** Première année que le statut route — l'année où son régime naît. */
  ouverture(affiliation) {
    return Math.min(...this.periodes(affiliation).map((periode) => periode.debut));
  }

  /**
   * Mois depuis lequel le statut est fermé aux nouveaux entrants : la plus
   * ancienne borne `entres_avant` de ses périodes, null pour un statut ouvert.
   * Un jeune d'aujourd'hui ne peut pas se déclarer mineur : le régime des
   * mines est fermé aux recrutés depuis septembre 2010, et c'est cette date
   * que le formulaire lui oppose.
   */
  fermetureEntrants(affiliation) {
    // Seul un statut qui déclare `releve_par` est fermé : celui dont le nom
    // cesse de convenir après la date. Un statut dont les régimes changent
    // pour les nouveaux entrants sans qu'il cesse d'exister — le libéral non
    // réglementé, à la Cipav avant 2019, au régime général et au RCI depuis —
    // reste ouvert.
    if (this.relevePar(affiliation) === null) {
      return null;
    }
    const bornes = this.periodes(affiliation)
      .filter((periode) => periode.entres_avant !== undefined && periode.entres_avant !== null)
      .map((periode) => rangBorne(periode.entres_avant));
    if (bornes.length === 0) {
      return null;
    }
    return DateMois.depuisRang(Math.min(...bornes));
  }

  /**
   * La fermeture de ce statut aux nouveaux entrants, quand elle tombe EN COURS
   * de cette année ; null sinon. C'est l'année où une entrée dite sans son mois
   * ne tranche pas entre l'ancien régime et le droit commun : fermé un
   * 1er janvier, le statut se juge à l'année seule.
   */
  fermetureEnCoursDAnnee(affiliation, annee) {
    if (!this.contient(affiliation)) return null;
    const fermeture = this.fermetureEntrants(affiliation);
    return fermeture !== null && fermeture.annee === annee && fermeture.mois > 1
      ? fermeture : null;
  }

  /** Le statut de droit commun dont relève qui entre après la fermeture. */
  relevePar(affiliation) {
    return this._profil(affiliation).releve_par ?? null;
  }

  /**
   * La borne du grand-père que la loi ne tient qu'à une affiliation continue,
   * et les années que s'y maintient une affiliation suspendue ou rompue avant
   * elle, zéro quand seule une suspension la maintient, `[borne, annees]` ;
   * null pour un statut qui garde ses anciens sans condition. Voir le Python
   * (`Affiliations.maintien`).
   */
  maintien(affiliation) {
    if (!this._maintiens.has(affiliation)) {
      const periode = this.periodes(affiliation).find(
        (p) => p.maintien != null && p.entres_avant != null);
      this._maintiens.set(affiliation, periode === undefined ? null
        : [DateMois.depuisRang(rangBorne(periode.entres_avant)), Number(periode.maintien)]);
    }
    return this._maintiens.get(affiliation);
  }

  /**
   * Les statuts d'un même contrat de travail : celui-ci, et ceux où l'assuré
   * passe sans le rompre (`meme_contrat_que`), le maître du privé qui change
   * d'échelle de rémunération, l'agent de la SNCF ou de la RATP qui y change
   * d'emploi. Voir le Python (`Affiliations.statuts_du_contrat`).
   */
  statutsDuContrat(affiliation) {
    return [affiliation, ...this._profil(affiliation).meme_contrat_que ?? []];
  }

  /**
   * Les tranches que ce statut cotise à `regime` cette année-là : celles de la
   * fiche du régime (`Regime.deLAnnee`), au taux CONTRACTUEL du statut quand sa
   * fiche, `taux_propres`, en donne un. Ce taux achète les points, et le taux
   * d'appel de l'année s'y ajoute, réparti comme lui.
   *
   * Le maître du privé sous contrat a le sien (décret n° 80-6) ; son chômage se
   * valide aux taux obligatoires. Le salarié du privé a celui de son entreprise,
   * que l'accord laissait libre au-dessus d'un minimum jusqu'en 2018 et que la
   * saisie ne dit pas : le taux moyen des entreprises, que son chômage
   * (`chomage`) suit aussi, dans la limite de l'accord (`_tauxDeLEntreprise`).
   */
  tranches(regime, annee, affiliation, chomage = false) {
    const tranches = regime.deLAnnee(annee);
    const parametres = this._tauxDuStatut(affiliation, annee);
    if (parametres === null) return tranches;
    const duStatut = chomage ? null : parametres.taux?.[affiliation]?.[regime.code] ?? null;
    const entreprise = this._tauxDesEntreprises
      ? parametres.taux_moyens?.[regime.code] ?? null : null;
    if (duStatut === null && entreprise === null) return tranches;
    const cle = `${affiliation}|${annee}|${chomage}`;
    if (!this._tranchesPropres.has(cle)) this._tranchesPropres.set(cle, new WeakMap());
    const gardees = this._tranchesPropres.get(cle);
    return tranches.map((tranche) => {
      if (!gardees.has(tranche)) {
        const appels = this._valeursPoint[`${tranche.points_de ?? regime.code}|taux_appel`];
        const appel = enVigueurAnnuelle(appels ?? {}, annee) ?? 1.0;
        const [contractuel, partSalariale] = duStatut !== null
          ? [duStatut[tranche.assiette] ?? null, duStatut.part_salariale]
          : this._tauxDeLEntreprise(entreprise, regime.code, tranche, annee, appel, chomage);
        gardees.set(tranche, contractuel === null ? tranche
          : tranche.auTaux(contractuel, appel, partSalariale));
      }
      return gardees.get(tranche);
    });
  }

  /**
   * Ce que la fiche des taux propres du statut dit de l'année ; `null` sans fiche,
   * ou passé `taux_propres_jusqu_en` : l'entreprise récente naît avec le taux de
   * l'accord, et qui y travaille était avant dans une autre.
   */
  _tauxDuStatut(affiliation, annee) {
    const profil = this.contient(affiliation) ? this._profils[affiliation] : {};
    const fiche = profil.taux_propres ?? null;
    if (fiche === null || annee > (profil.taux_propres_jusqu_en ?? Infinity)) return null;
    const millesime = `${affiliation}|${annee}`;
    if (!this._parametresPropres.has(millesime)) {
      this._parametresPropres.set(millesime, this._fiches.versionAuxDates(
        fiche, { "revenu.annee": `${annee}-01-01` })?.parametres ?? {});
    }
    return this._parametresPropres.get(millesime);
  }

  /**
   * L'entreprise de ce statut choisissait-elle, cette année-là, son taux à
   * l'Arrco ou à l'Agirc ? Le modèle le prend alors à la moyenne (`tranches`), et
   * la page le dit.
   */
  auTauxDesEntreprises(affiliation, annee) {
    const moyens = this._tauxDuStatut(affiliation, annee)?.taux_moyens ?? null;
    return moyens !== null
      && this.regimes(affiliation, annee).some((code) => code in moyens);
  }

  /**
   * Le taux contractuel moyen des entreprises sur cette tranche, et la part que
   * le salarié en paie (fiche `taux_des_entreprises_agirc_arrco`) ; `[null, null]`
   * quand il est le taux obligatoire, celui de la fiche du régime, ou qu'aucune
   * moyenne n'est lue. Une année de chômage ne dépasse pas `limite_du_chomage`,
   * ni le taux obligatoire quand il est au-dessus. À l'Agirc, le salarié paie un
   * quart des huit premiers points et la moitié du reste (`partage`) ; à
   * l'Arrco, la part de la fiche du régime.
   */
  _tauxDeLEntreprise(regle, code, tranche, annee, appel, chomage) {
    const moyen = enVigueur(this._tauxMoyens[`${code}|${tranche.assiette}`] ?? {}, annee);
    if (moyen === null) return [null, null];
    const obligatoire = tranche.taux_cotisation_retraite / appel;
    const limite = chomage ? regle.limite_du_chomage ?? null : null;
    const contractuel = limite === null ? moyen
      : Math.min(moyen, Math.max(limite, obligatoire));
    if (Math.abs(contractuel - obligatoire) < 1e-9) return [null, null];
    const partage = regle.partage ?? null;
    if (partage === null) return [contractuel, tranche.part_salariale];
    const premiers = Math.min(contractuel, partage.des_premiers);
    return [contractuel, (premiers * partage.part_salariale
      + (contractuel - premiers) * partage.part_salariale_au_dela) / contractuel];
  }

  /** Le mois où la carrière entre dans ce contrat de travail (`statutsDuContrat`), ou `null`. */
  entreeAuContrat(carriere, affiliation) {
    return this.statutsDuContrat(affiliation).map((statut) => carriere.dateEntree(statut))
      .reduce((premiere, entree) => (premiere === null || entree?.rang < premiere.rang
        ? entree : premiere), null);
  }

  /**
   * La date d'entrée qui décide des régimes de ce statut cette année-là : celle
   * de la carrière, la première des statuts du même contrat, sauf sous un
   * régime qui ne garde que ses anciens restés affiliés — la CRPCEN et les IEG
   * depuis le 1er septembre 2023, l'Agirc-Arrco des maîtres du privé depuis
   * 2017 —, où le retour que rien ne maintient la date (`Carriere.retours`).
   * Voir le Python (`Affiliations.date_entree`), qui porte les sources.
   */
  dateEntree(carriere, affiliation, annee) {
    let entree = this.entreeAuContrat(carriere, affiliation);
    const regle = this.maintien(affiliation);
    if (entree === null || regle === null) return entree;
    const [borne, annees] = regle;
    for (const { reprise, depart, suspendu } of carriere.retours(
      ...this.statutsDuContrat(affiliation))) {
      if (reprise.annee > annee) break;
      if (reprise.rang < borne.rang) continue;
      const horsStatut = reprise.rang - depart.rang - 1;
      const maintenu = annees > 0 && depart.rang < borne.rang
        ? horsStatut <= annees * MOIS_PAR_AN : suspendu;
      if (!maintenu) entree = reprise;
    }
    return entree;
  }

  /**
   * Ce statut cotise-t-il sans employeur ?
   *
   * Vrai pour les non-salariés. Le drapeau est porté par le STATUT et non par
   * le régime : un artisan cotise au régime général, dont la fiche porte la
   * répartition d'un salarié. Le taux y est le bon ; la répartition, non.
   */
  sansEmployeur(affiliation) {
    return Boolean((this._profils[affiliation] ?? {}).sans_employeur);
  }

  /**
   * Ce statut ne paie-t-il que la part salariale, sans part patronale ?
   *
   * Vrai pour les quatre statuts d'auteur : l'auteur paie la cotisation du
   * salarié, à son taux, et personne ne paie celle de l'employeur. C'est
   * l'inverse de `sansEmployeur`, où l'assuré paie les deux ; dans les deux
   * cas, le compte ne porte aucune part patronale.
   */
  partSalarialeSeule(affiliation) {
    return Boolean((this._profils[affiliation] ?? {}).part_salariale_seule);
  }

  /**
   * Ce statut paie-t-il seul, cette année, les prestations complémentaires de
   * vieillesse que les caisses financent pour les autres ? Le médecin de
   * secteur 2, depuis 1980 : voir `Affiliations.sans_prise_en_charge`
   * (carriere.py).
   */
  sansPriseEnCharge(affiliation, annee) {
    const depuis = (this._profils[affiliation] ?? {}).sans_prise_en_charge_depuis;
    return depuis !== undefined && depuis !== null && annee >= depuis;
  }

  /**
   * Classement de l'emploi, l'un des `CLASSEMENTS_ACTIFS`, ou null.
   *
   * Le classement tient à l'EMPLOI, pas à la personne ni au régime : un
   * aide-soignant et un rédacteur territorial cotisent à la même CNRACL, et
   * l'un liquide cinq ans avant l'autre. Aucune donnée de carrière ne permet de
   * le deviner ; c'est donc le statut déclaré qui le porte.
   */
  categorieActive(affiliation) {
    const classement = (this._profils[affiliation] ?? {}).categorie_active ?? null;
    if (classement === null) {
      return null;
    }
    if (!CLASSEMENTS_ACTIFS.includes(classement)) {
      throw new Error(
        `${affiliation} : classement inconnu ${classement} `
        + `(attendu ${CLASSEMENTS_ACTIFS.join(", ")})`,
      );
    }
    return classement;
  }

  /**
   * L'emploi dont le règlement du régime fait dépendre l'âge du départ : `conduite` à la SNCF,
   * `tableau_b` ou `tableau_a` à la RATP ; `null` pour les autres agents, et partout ailleurs.
   */
  emploi(affiliation) {
    return (this._profils[affiliation] ?? {}).emploi ?? null;
  }

  /**
   * Catégorie militaire : "non_officier", "officier" ou null. Les militaires
   * relèvent du même régime que les fonctionnaires civils de l'État, mais leur
   * pension ne s'ouvre pas à un âge : elle s'ouvre à une durée de services.
   */
  pensionMilitaire(affiliation) {
    const categorie = (this._profils[affiliation] ?? {}).pension_militaire ?? null;
    if (categorie === null) {
      return null;
    }
    if (categorie !== "non_officier" && categorie !== "officier") {
      throw new Error(
        `${affiliation} : catégorie militaire inconnue ${categorie} `
        + "(attendu 'non_officier' ou 'officier')",
      );
    }
    return categorie;
  }

  /** Statuts classés en catégorie active, et leur classement. */
  get classementsActifs() {
    this._classementsActifs ??= this._tableDes((code) => this.categorieActive(code));
    return this._classementsActifs;
  }

  /** Statuts militaires, et leur catégorie. */
  get categoriesMilitaires() {
    this._categoriesMilitaires ??= this._tableDes((code) => this.pensionMilitaire(code));
    return this._categoriesMilitaires;
  }

  /** Les statuts où `lue` rend quelque chose, et ce qu'elle y rend : lus une fois. */
  _tableDes(lue) {
    return Object.freeze(Object.fromEntries(
      this.codesDuDroit.map((code) => [code, lue(code)]).filter(([, valeur]) => valeur !== null)));
  }

  /** Régimes applicables à ce statut cette année-là.
   *
   * LA FERMETURE D'UN RÉGIME NE VAUT QUE POUR LES NOUVEAUX ENTRANTS. Le régime
   * de la SNCF est fermé aux agents recrutés depuis le 1er janvier 2020, celui
   * de la RATP et celui des IEG depuis le 1er septembre 2023 : un agent
   * recruté avant garde le sien jusqu'à sa retraite. `anneeEntree` — l'entrée
   * dans le statut, une année ou un mois (DateMois) — décide ; les bornes
   * s'écrivent au mois quand la loi le fait, et une année vaut son 1er
   * janvier. Sans entrée, on suppose une entrée en janvier de l'année
   * demandée.
   *
   * UN RÉGIME PEUT N'ÊTRE DÛ QU'AU-DELÀ D'UN SEUIL DE REVENU : l'élu local
   * n'est assujetti au régime général qu'au-dessus de la moitié du plafond
   * (L. 382-31). Une période porte alors `seuil_pass: {regime: fraction}` ;
   * avec `revenu` et `plafond`, les régimes sous le seuil sont retirés ;
   * sans eux, la liste des régimes possibles est rendue telle quelle.
   */
  regimes(affiliation, annee, anneeEntree = null, revenu = null, plafond = null) {
    const periode = this._periode(affiliation, annee, anneeEntree);
    if (periode === null) {
      return [];
    }
    let regimes = periode.regimes || [];
    const seuils = periode.seuil_pass || null;
    if (seuils && revenu !== null && revenu !== undefined
        && plafond !== null && plafond !== undefined) {
      regimes = regimes.filter(
        // « dépasse la moitié du plafond » (D. 382-34) : au sens strict.
        (code) => !(code in seuils) || revenu > Number(seuils[code]) * plafond,
      );
    }
    return regimes;
  }

  /**
   * Ceux des régimes de l'année qui la VALIDENT SANS COTISATION — les
   * services passés, d'avant la généralisation de l'Arrco au statut —, et
   * l'année à compter de laquelle une pension les sert, et si l'âge
   * d'affiliation du régime (`age_du_regime`) borne ceux d'une année où il
   * existait : `[Set, année, booléen]`, un ensemble vide, zéro et faux sans
   * services passés. Voir carriere.py.
   */
  servicesPasses(affiliation, annee, anneeEntree = null) {
    const regle = this._periode(affiliation, annee, anneeEntree)?.services_passes ?? null;
    if (!regle) {
      return [new Set(), 0, false];
    }
    return [new Set(regle.regimes ?? []), Number(regle.pension_depuis),
      Boolean(regle.age_du_regime)];
  }

  /**
   * L'année est-elle validée SANS AUCUNE COTISATION, par tous ses régimes ?
   * L'activité cultuelle d'avant 1979, que la CAVIMAC valide gratuitement :
   * dans la durée du régime, jamais parmi les trimestres cotisés. Voir
   * carriere.py.
   */
  valideeSansCotisation(affiliation, annee, anneeEntree = null) {
    const periode = this._periode(affiliation, annee, anneeEntree);
    const regle = periode?.services_passes ?? null;
    if (!regle) {
      return false;
    }
    const regimes = periode.regimes ?? [];
    const gratuits = new Set(regle.regimes ?? []);
    return regimes.length > 0 && regimes.every((code) => gratuits.has(code));
  }

  /** La période du statut qui couvre cette année, pour cette entrée. */
  _periode(affiliation, annee, anneeEntree = null) {
    const profil = this._profil(affiliation);
    let entree;
    if (anneeEntree === null || anneeEntree === undefined) {
      entree = new DateMois(annee, 1).rang;
    } else if (anneeEntree instanceof DateMois) {
      entree = anneeEntree.rang;
    } else {
      entree = new DateMois(Number(anneeEntree), 1).rang;
    }
    for (const periode of profil.periodes || []) {
      const fin = periode.fin ?? null;
      if (!(periode.debut <= annee && (fin === null || annee <= fin))) {
        continue;
      }
      const avant = periode.entres_avant ?? null;
      const depuis = periode.entres_depuis ?? null;
      if (avant !== null && entree >= rangBorne(avant)) {
        continue;
      }
      if (depuis !== null && entree < rangBorne(depuis)) {
        continue;
      }
      return periode;
    }
    return null;
  }
}

/**
 * Cotisations PAR CLASSES, pour les régimes qui prélèvent un montant.
 *
 * La Cipav, avant 2023, ne prélevait ni un taux ni un forfait : elle rangeait
 * l'assuré dans un des huit paliers de son barème selon son revenu, et
 * appelait le montant du palier. La classe est SUBIE, pas choisie — la fiche
 * pratique 2022 écrit du complémentaire que « son montant est DÉTERMINÉ selon
 * ce tableau », et de l'invalidité-décès, juste à côté, que l'assuré « a la
 * possibilité de CHOISIR sa classe ».
 *
 * Un seul millésime est publié : pour les autres exercices, c'est la grille la
 * plus récente qui précède, bornes ET montants ramenés par le rapport des
 * plafonds. Le plafond et non les prix, parce que la grille est écrite en
 * plafonds — voir `ClassesCotisation` côté Python.
 */
/**
 * Grilles de salaires forfaitaires par catégorie, régime par régime — voir
 * `SalairesForfaitaires` côté Python. Le régime des marins cotise et liquide
 * sur un forfait par catégorie de fonction à bord, publié chaque année par
 * arrêté ; le moteur range l'assuré dans la catégorie dont le montant est le
 * plus proche de son revenu annualisé. Hors des années publiées, la grille la
 * plus proche est ramenée par le salaire moyen, et le résultat le dit.
 */
/**
 * Les cotisations vieillesse forfaitaires du régime des cultes, 1979-1997 :
 * celle de l'assuré et celle de sa collectivité, par année. Voir
 * `donnees/regimes.py`, `CotisationsDesCultes`.
 */
export class CotisationsDesCultes {
  constructor(paquet) {
    this._table = paquet.cultes_cotisations_forfaitaires ?? {};
  }

  /** @returns {[number, number, number]|null} assuré, solidarité, fiabilité. */
  montants(annee) {
    return this._table[String(annee)] ?? null;
  }
}

export class SalairesForfaitaires {
  constructor(paquet) {
    this._table = new Map();
    for (const [cle, grille] of Object.entries(paquet.salaires_forfaitaires ?? {})) {
      const [regime, annee] = cle.split("|");
      if (!this._table.has(regime)) {
        this._table.set(regime, new Map());
      }
      this._table.get(regime).set(
        Number(annee), [...grille].sort((a, b) => a[1] - b[1]),
      );
    }
  }

  /**
   * La grille de l'année, et ce par quoi la multiplier : 1, ou le rapport des salaires moyens quand c'est la plus
   * proche, faute d'une grille de cette année-là. `null` sans aucune grille.
   */
  _grille(regime, annee, indiceSalaire) {
    const grilles = this._table.get(regime);
    if (!grilles || grilles.size === 0) {
      return null;
    }
    if (grilles.has(annee)) {
      return { grille: grilles.get(annee), coefficient: 1.0, horsGrille: false };
    }
    let proche = null;
    for (const a of grilles.keys()) {
      if (proche === null || Math.abs(a - annee) < Math.abs(proche - annee)
          || (Math.abs(a - annee) === Math.abs(proche - annee) && a < proche)) {
        proche = a;
      }
    }
    return { grille: grilles.get(proche),
      coefficient: indiceSalaire(annee) / indiceSalaire(proche), horsGrille: true };
  }

  /** @returns {[number, number, number]|null} forfait, catégorie, fiabilité. */
  forfait(regime, annee, revenuAnnuel, indiceSalaire) {
    const lue = this._grille(regime, annee, indiceSalaire);
    if (lue === null) {
      return null;
    }
    const { grille, coefficient, horsGrille } = lue;
    let meilleur = null;
    for (const [categorie, montant, fiabilite] of grille) {
      const ecart = Math.abs(montant * coefficient - revenuAnnuel);
      if (meilleur === null || ecart < meilleur[0]
          || (ecart === meilleur[0] && categorie < meilleur[1])) {
        meilleur = [ecart, categorie, montant, fiabilite];
      }
    }
    return [
      meilleur[2] * coefficient, meilleur[1],
      horsGrille ? Fiabilite.ESTIMEE : meilleur[3],
    ];
  }

  /** Le forfait de cette catégorie dans la grille de l'année, ou la plus proche, comme `forfait` la lit. */
  deLaCategorie(regime, annee, categorie, indiceSalaire) {
    const { grille, coefficient } = this._grille(regime, annee, indiceSalaire);
    return grille.find(([code]) => code === categorie)[1] * coefficient;
  }

  /** L'année de la dernière grille publiée. */
  derniereAnnee(regime) {
    return Math.max(...this._table.get(regime).keys());
  }
}

export class ClassesCotisation {
  constructor(paquet) {
    this._table = new Map();
    for (const [cle, grille] of Object.entries(paquet.classes_cotisation ?? {})) {
      const [regime, annee] = cle.split('|');
      if (!this._table.has(regime)) {
        this._table.set(regime, new Map());
      }
      this._table.get(regime).set(Number(annee), grille);
    }
    this._regles = paquet.classes_cotisation_regles ?? {};
  }

  static _regle(regles, annee) {
    for (const regle of regles ?? []) {
      if (regle.debut <= annee && (regle.fin === null || annee <= regle.fin)) {
        return regle;
      }
    }
    return null;
  }

  /**
   * Le revenu sur lequel l'exercice range l'assuré, et la classe que le début
   * d'activité impose. `revenu`, celui de l'année même, est rapporté à l'année entière, et
   * seule la cotisation suit les mois ; celui d'une année passée est ce qui s'y est gagné,
   * l'eût-on exercée en partie : les statuts disent « son revenu professionnel de
   * l'avant-dernière année » (Cipav et CAVEC, article 3.4), et l'année entière n'est écrite
   * que pour les cotisations provisionnelles du régime de base, depuis 2012 (D. 131-2, puis
   * R. 131-3-1). La CARPV d'avant 1997 range par l'âge, sans égard au
   * revenu : le plein tarif de `de` à `a` ans compris (rang 0), le tarif réduit avant
   * et après (rang 1).
   * @returns {[number, number|null]}
   */
  revenuRetenu(regime, annee, revenu, carriere, affiliation) {
    const regles = this._regles[regime];
    if (!regles) {
      return [revenu, null];
    }
    const ages = ClassesCotisation._regle(regles.classe_selon_l_age, annee);
    if (ages !== null) {
      const age = annee - carriere.annee_naissance - (ages.au_1er_janvier ? 1 : 0);
      return [revenu, age < ages.de || age > ages.a ? 1 : 0];
    }
    const premiere = ClassesCotisation._premiere(carriere, affiliation, annee);
    const debut = ClassesCotisation._regle(
      ClassesCotisation._selonLeDebut(regles.classe_de_debut, premiere), annee);
    if (debut !== null) {
      // `annees` nul : la classe vaut toute l'époque, la classe d'office du
      // notaire qui n'opte pas.
      if (debut.annees === null || debut.annees === undefined
          || annee < premiere + debut.annees) {
        return [revenu, debut.rang];
      }
    }
    const decalage = ClassesCotisation._regle(regles.annee_de_revenu, annee);
    if (decalage === null) {
      return [revenu, null];
    }
    let total = 0;
    for (const l of carriere.lignesDe(annee - decalage.decalage)) {
      if (l.affiliation === affiliation && l.cotise) {
        total += l.revenu;
      }
    }
    return [total, null];
  }

  /** L'année de la première ligne cotisée de l'affiliation, ou `annee`. */
  static _premiere(carriere, affiliation, annee) {
    let premiere = null;
    for (const l of carriere.lignes) {
      if (l.affiliation === affiliation && l.cotise
          && (premiere === null || l.annee < premiere)) {
        premiere = l.annee;
      }
    }
    return premiere ?? annee;
  }

  /**
   * Les règles qui valent pour l'assuré entré cette année-là : jumeau de
   * `ClassesCotisation._selon_le_debut`.
   */
  static _selonLeDebut(regles, premiere) {
    return (regles ?? []).filter((r) =>
      (r.entres_depuis === null || r.entres_depuis === undefined
        || premiere >= r.entres_depuis)
      && (r.entres_avant === null || r.entres_avant === undefined
        || premiere < r.entres_avant));
  }

  /**
   * Le coefficient qui majore la cotisation de la classe, 1 sans règle :
   * jumeau de `ClassesCotisation.majoration`.
   */
  majoration(regime, annee, carriere, affiliation) {
    if (!(this._regles[regime]?.majoration ?? []).length) {
      return 1.0;
    }
    return this.majorationDesEntres(
      regime, annee, ClassesCotisation._premiere(carriere, affiliation, annee));
  }

  /**
   * `majoration` de l'assuré entré l'année `premiere`, que la fiche de paie lit
   * sur l'entrée dans le statut : jumeau de `ClassesCotisation.majoration_des_entres`.
   */
  majorationDesEntres(regime, annee, premiere) {
    const regle = ClassesCotisation._regle(ClassesCotisation._selonLeDebut(
      this._regles[regime]?.majoration ?? [], premiere), annee);
    return regle === null ? 1.0 : regle.coefficient;
  }

  /**
   * Le rang de la classe que la règle impose pour toute l'époque à l'assuré
   * entré l'année `premiere`, la classe d'office du notaire, `null` sinon :
   * jumeau de `ClassesCotisation.classe_d_office`.
   */
  classeDOffice(regime, annee, premiere) {
    const debut = ClassesCotisation._regle(ClassesCotisation._selonLeDebut(
      this._regles[regime]?.classe_de_debut ?? [], premiere), annee);
    if (debut === null || (debut.annees !== null && debut.annees !== undefined)) {
      return null;
    }
    return debut.rang;
  }

  /**
   * Les points que la classe de `cotisation` ouvre, `null` si la grille n'en
   * écrit pas : jumeau de `ClassesCotisation.points`.
   */
  points(regime, annee, revenu, coefficient = 1.0, rang = null) {
    const grille = this.grille(regime, annee);
    if (!grille || !grille.length) {
      return null;
    }
    let classe = grille[grille.length - 1];
    if (rang !== null) {
      classe = grille[Math.min(rang, grille.length - 1)];
    } else {
      for (const ligne of grille) {
        const borne = ligne[0];
        if (borne === null || borne === undefined || revenu <= borne * coefficient) {
          classe = ligne;
          break;
        }
      }
    }
    return classe[3] ?? null;
  }

  /** @returns {number|null} millésime de la grille applicable à cet exercice. */
  anneeGrille(regime, annee) {
    const grilles = this._table.get(regime);
    if (!grilles) {
      return null;
    }
    const anterieures = [...grilles.keys()].filter((a) => a <= annee);
    return anterieures.length
      ? Math.max(...anterieures)
      : Math.min(...grilles.keys());
  }

  /**
   * La grille qui s'applique à cet exercice, celle de son millésime, ou
   * `null` : ses classes `[revenu maximum, montant, fiabilité]`. Jumeau de
   * `ClassesCotisation.grille`.
   */
  grille(regime, annee) {
    const millesime = this.anneeGrille(regime, annee);
    return millesime === null ? null : this._table.get(regime).get(millesime) ?? null;
  }

  /** @returns {[number, number]|null} montant dû et fiabilité. */
  cotisation(regime, annee, revenu, coefficient = 1.0, rang = null) {
    const millesime = this.anneeGrille(regime, annee);
    if (millesime === null) {
      return null;
    }
    const grille = this._table.get(regime).get(millesime);
    if (!grille || !grille.length) {
      return null;
    }
    if (rang !== null) {
      const [, montant, fiabilite] = grille[Math.min(rang, grille.length - 1)];
      return [montant * coefficient, fiabilite];
    }
    for (const [borne, montant, fiabilite] of grille) {
      if (borne === null || borne === undefined || revenu <= borne * coefficient) {
        return [montant * coefficient, fiabilite];
      }
    }
    const [, montant, fiabilite] = grille[grille.length - 1];
    return [montant * coefficient, fiabilite];
  }
}


const CLASSES_PAR_PAQUET = new WeakMap();

/**
 * Les grilles de classes du paquet, construites une fois par paquet : celles
 * que la fiche de paie appelle, comme le compte. Jumeau de
 * `charger_classes_cotisation`.
 */
export function classesCotisation(paquet) {
  let table = CLASSES_PAR_PAQUET.get(paquet);
  if (table === undefined) {
    table = new ClassesCotisation(paquet);
    CLASSES_PAR_PAQUET.set(paquet, table);
  }
  return table;
}


/** Rendements instantanés des régimes en points. */
export class Rendements {
  constructor(paquet) {
    this._table = paquet.rendements_points;
  }

  /** @returns {[number, number]} rendement et fiabilité. */
  rendement(regime, annee) {
    for (const [code, debut, fin, valeur, fiabilite] of this._table) {
      if (code === regime && debut <= annee && annee <= fin) {
        return [valeur, fiabilite];
      }
    }
    return [0.0, 0];
  }
}

/**
 * Prix d'achat et valeur de service du point, régime par régime et année.
 *
 * Trois grandeurs suffisent à reconstituer exactement une pension en points :
 * le salaire de référence (prix d'achat du point l'année de la cotisation), le
 * taux d'appel (quelle part de la cotisation ouvre des droits) et la valeur de
 * service (conversion des points en rente à la liquidation).
 */
/**
 * Coefficients de conversion des points, lus et non devinés.
 *
 * Portage de ``ConversionsPoints`` de ``scenarios/actuel.py``. Deux sortes de
 * lignes : celles qui portent un `successeur` décrivent la reprise des points à
 * une fusion ; celles qui n'en portent pas décrivent un changement d'UNITÉ
 * interne au régime — l'unification de l'Arrco au 1er janvier 1999, dont les
 * valeurs d'avant sont celles de l'UNIRS.
 */
//: Niveau de fiabilité maximal, tel que le paquet le code. Ce module n'importe
//: rien : toutes ses valeurs viennent du paquet de données, où les fiabilités
//: sont déjà des entiers.
const FIABILITE_CERTIFIEE = 3;


export class ConversionsPoints {
  constructor(paquet) {
    this._fusions = new Map();
    this._echelles = new Map();
    for (const ligne of paquet.conversions_points ?? []) {
      const [regime, anneeEffet, successeur, coefficient, fiabilite] = ligne;
      const conversion = { anneeEffet, successeur, coefficient, fiabilite };
      if (successeur) {
        this._fusions.set(`${regime}|${successeur}`, conversion);
      } else {
        if (!this._echelles.has(regime)) {
          this._echelles.set(regime, []);
        }
        this._echelles.get(regime).push(conversion);
      }
    }
    for (const conversions of this._echelles.values()) {
      conversions.sort((a, b) => a.anneeEffet - b.anneeEffet);
    }
  }

  /** Coefficient de reprise des points de ``regime`` par ``successeur``. */
  fusion(regime, successeur) {
    return this._fusions.get(`${regime}|${successeur}`) ?? null;
  }

  /** Facteur d'unité entre l'année d'acquisition et celle de liquidation. */
  echelle(regime, anneeAcquisition, anneeLiquidation) {
    let facteur = 1.0;
    let fiabilite = FIABILITE_CERTIFIEE;
    for (const conversion of this._echelles.get(regime) ?? []) {
      if (anneeAcquisition < conversion.anneeEffet
          && conversion.anneeEffet <= anneeLiquidation) {
        facteur *= conversion.coefficient;
        fiabilite = Math.min(fiabilite, conversion.fiabilite);
      }
    }
    return [facteur, fiabilite];
  }
}


//: Taux contractuel de tranche B auquel la garantie minimale de points est
//: écrite : 144 points pour 16 % (accord du 8 décembre 1988), 120 points pour
//: 16 % (accord du 25 avril 1996, art. 7). Voir scenarios/actuel.py.
export const TAUX_DE_LA_GARANTIE = 0.16;


export class ValeursPoint {
  constructor(paquet, conventions = false) {
    this._table = new Map();
    for (const [cle, valeurs] of Object.entries(paquet.valeurs_point)) {
      const annees = Object.keys(valeurs).map(Number).sort((a, b) => a - b);
      this._table.set(cle, {
        annees,
        valeurs: annees.map((a) => valeurs[String(a)]),
      });
    }
    // Ce que suit le prix d'achat au-delà du dernier barème publié : régime ->
    // [indice, décalage en années, fiabilité du prix prolongé].
    this._prolongements = new Map(Object.entries(paquet.prolongement_points ?? {}));
    // La valeur de service au jour où elle prend effet : régime -> lignes
    // [année, mois, valeur, fiabilité], dans l'ordre des dates
    // (`regimes/valeurs_service_datees.csv`).
    this._datees = new Map(Object.entries(paquet.valeurs_service_datees ?? {}));
    // Ce que le COR suppose d'une valeur du point au-delà du dernier barème :
    // « régime|mesure » -> lignes [depuis, indice, écart, décalage], dans
    // l'ordre (`conventions_points` de `macro/hypotheses_projection.yaml`).
    // Vide sans `conventions` : ce que lit le simulateur individuel
    // (`conventions_cor`).
    this._conventions = new Map(
      conventions ? Object.entries(paquet.conventions_points ?? {}) : []);
  }

  /**
   * Ce dont une valeur du point (`valeur_service` ou `valeur_achat`) croît de
   * `depuis` à `jusqua`, au-delà du dernier barème publié : chaque année prend
   * la ligne de convention en vigueur, ou, avant la première, l'indice
   * `defaut` [indice, décalage], sans écart. Voir scenarios/actuel.py,
   * ValeursPoint.indice_convenu.
   */
  indiceConvenu(regime, mesure, depuis, jusqua, macro, defaut) {
    const lignes = this._conventions.get(`${regime}|${mesure}`) ?? [];
    let coefficient = 1.0;
    for (let annee = depuis + 1; annee <= jusqua; annee += 1) {
      let [suit, decalage] = defaut;
      let ecart = 0.0;
      for (const [debut, indice, retranche, retard] of lignes) {
        if (debut <= annee) {
          suit = indice;
          ecart = retranche;
          decalage = retard;
        }
      }
      const croissance = suit === "prix"
        ? macro.coefficientPrix(annee - decalage - 1, annee - decalage)
        : macro.coefficientSalaireMoyen(annee - decalage - 1, annee - decalage);
      coefficient *= croissance + ecart;
    }
    return coefficient;
  }

  /** Les régimes dont le COR suppose la trajectoire de cette valeur. */
  regimesConvenus(mesure) {
    return [...this._conventions.keys()]
      .map((cle) => cle.split("|"))
      .filter(([, m]) => m === mesure)
      .map(([regime]) => regime)
      .sort();
  }

  /**
   * Dernière valeur publiée à l'année demandée, ou avant elle (`_en_vigueur`
   * du Python, que la façade des tests sert sous ce nom). Une valeur reste
   * en vigueur jusqu'à sa modification : c'est la règle de lecture d'un barème.
   * Rien n'est renvoyé pour les années antérieures à la première publication.
   */
  enVigueur(regime, mesure, annee) {
    const table = this._table.get(`${regime}|${mesure}`);
    if (table === undefined) {
      return null;
    }
    let retenu = null;
    for (let i = 0; i < table.annees.length; i += 1) {
      if (table.annees[i] <= annee) {
        retenu = table.valeurs[i];
      } else {
        break;
      }
    }
    return retenu;
  }

  /**
   * Prix d'achat effectif d'un point : [salaire de référence, taux d'appel,
   * fiabilité]. Rien n'est renvoyé au-delà de la dernière année publiée :
   * prolonger le dernier prix connu reviendrait à supposer un barème gelé, les
   * points seraient achetés trop bon marché et la pension surestimée.
   */
  achat(regime, annee) {
    const table = this._table.get(`${regime}|salaire_reference`);
    if (table === undefined || annee > table.annees[table.annees.length - 1]) {
      return null;
    }
    const reference = this.enVigueur(regime, "salaire_reference", annee);
    if (reference === null || reference[0] <= 0) {
      return null;
    }
    const appel = this.enVigueur(regime, "taux_appel", annee);
    const [taux, fiabiliteAppel] = appel !== null ? appel : [1.0, 1];
    return [reference[0], taux, Math.min(reference[1], fiabiliteAppel)];
  }

  /**
   * Prix d'achat d'un point, publié ou, au-delà du dernier barème, prolongé
   * comme `regimes/prolongement_points.csv` le dit du régime : le dernier
   * salaire de référence publié suit l'indice que son texte nomme, au dernier
   * taux d'appel. La valeur d'achat de l'Agirc-Arrco suit le salaire moyen,
   * avec un an de retard (fiche `agirc_arrco_valeur_achat`). Sans prolongement,
   * rien au-delà du dernier barème. Voir scenarios/actuel.py.
   */
  achatProlonge(regime, annee, macro) {
    const achat = this.achat(regime, annee);
    if (achat !== null) {
      return achat;
    }
    const regle = this._prolongements.get(regime);
    const publiees = this._table.get(`${regime}|salaire_reference`);
    if (regle === undefined || publiees === undefined
        || annee <= publiees.annees[publiees.annees.length - 1]) {
      return null;
    }
    const derniere = publiees.annees[publiees.annees.length - 1];
    const dernier = this.achat(regime, derniere);
    if (dernier === null) {
      return null;
    }
    const [suit, decalage, fiabilite] = regle;
    const [reference, tauxAppel, fiabiliteAchat] = dernier;
    return [
      reference * this.indiceConvenu(regime, "valeur_achat", derniere, annee, macro,
        [suit, decalage]),
      tauxAppel, Math.min(fiabiliteAchat, fiabilite),
    ];
  }

  /**
   * Cotisation de la garantie minimale de points d'une ligne de l'année, taux
   * d'appel compris, et sa fiabilité : [cotisation, fiabilité], ou null si la
   * période n'a pas de garantie ou si le point n'a pas de prix cette année-là.
   * C'est le forfait publié (`cotisation_garantie`) — 2 843 F en 1989,
   * 872,52 € en 2018 —, celui du taux de 16 % : la garantie est une assiette
   * minimale de tranche B que le taux de l'entreprise fait cotiser, et le
   * forfait en vaut la part au taux de la période, jusqu'à ce que le taux
   * minimal atteigne 16 %, en 1999. Proratisé comme les points qu'il achète au
   * prix de l'année ; sans forfait publié, les points de la fiche à ce prix.
   * `tauxContractuel` remplace le taux de la période : celui de l'allocation
   * spéciale du FNE. Voir scenarios/actuel.py.
   */
  garantie(regime, periode, annee, part, quotite, tauxContractuel = null) {
    const points = periode.pointsGarantis(part, quotite);
    if (points === null) {
      return null;
    }
    const achat = this.achat(regime, annee);
    if (achat === null) {
      return null;
    }
    const [reference, tauxAppel, fiabilite] = achat;
    const taux = tauxContractuel ?? periode.taux_cotisation_retraite / tauxAppel;
    const proportion = Math.min(1.0, taux / TAUX_DE_LA_GARANTIE);
    const forfaits = this._table.get(`${regime}|cotisation_garantie`);
    if (forfaits !== undefined && forfaits.annees[0] <= annee
        && annee <= forfaits.annees[forfaits.annees.length - 1]) {
      const [forfait, fiabiliteForfait] = this.enVigueur(
        regime, "cotisation_garantie", annee);
      return [forfait * proportion * part * quotite, fiabiliteForfait];
    }
    return [points * proportion * reference * tauxAppel, fiabilite];
  }

  derniereAnneeServie(regime) {
    const table = this._table.get(`${regime}|valeur_service`);
    return table === undefined ? null : table.annees[table.annees.length - 1];
  }

  /** La dernière année dont le salaire de référence est publié. */
  derniereAnneeAchetee(regime) {
    const table = this._table.get(`${regime}|salaire_reference`);
    return table === undefined ? null : table.annees[table.annees.length - 1];
  }

  premiereAnneeServie(regime) {
    const table = this._table.get(`${regime}|valeur_service`);
    return table === undefined ? null : table.annees[0];
  }

  service(regime, annee) {
    return this.enVigueur(regime, "valeur_service", annee);
  }

  /**
   * La valeur de service en vigueur le 1er du mois `mois` de `annee` : une
   * pension se liquide « par la valeur de service du point de retraite du
   * régime à cette même date » (circulaire Agirc-Arrco 2020-02-DRJ). La
   * dernière valeur datée qui a pris effet, jusqu'à la dernière décision
   * publiée ; au-delà, celle du 31 décembre du millésime (`millesime`). Un
   * régime sans ligne datée, ou une date antérieure à la première, garde la
   * valeur du 31 décembre de l'année. Voir scenarios/actuel.py.
   */
  serviceAu(regime, annee, mois) {
    const datees = this._datees.get(regime);
    const rang = annee * 12 + mois;
    if (datees === undefined || rang < datees[0][0] * 12 + datees[0][1]) {
      return this.service(regime, annee);
    }
    const [derniere, releve] = datees[datees.length - 1];
    if (rang < (derniere + 1) * 12 + releve) {
      let retenue = datees[0];
      for (const ligne of datees) {
        if (ligne[0] * 12 + ligne[1] > rang) {
          break;
        }
        retenue = ligne;
      }
      return [retenue[2], retenue[3]];
    }
    return this.service(regime, this.millesime(regime, annee, mois));
  }

  /**
   * L'année dont la valeur du 31 décembre est en vigueur le 1er du mois
   * `mois` de `annee` : elle-même dès le relèvement de l'année, la précédente
   * avant lui. Le relèvement tombe au mois de la dernière décision datée — le
   * 1er novembre à l'Agirc-Arrco ; un régime sans ligne datée, au 1er janvier.
   */
  millesime(regime, annee, mois) {
    const datees = this._datees.get(regime);
    if (datees === undefined) {
      return annee;
    }
    return mois >= datees[datees.length - 1][1] ? annee : annee - 1;
  }
}

/**
 * Contribution employeur des régimes publics, année par année.
 *
 * Portage de ``ContributionsEmployeurPubliques`` du module Python. Les fiches
 * de régime ne portent, pour la fonction publique et les régimes spéciaux, que
 * la retenue de l'agent ; cette table porte l'autre moitié, pour les trois
 * régimes dont elle est publiée — l'État (reconstituée de 1995 à 2005, appelée
 * depuis 2006), la CNRACL (appelée depuis 1948) et la SNCF (2007-2018).
 *
 * Avant la première année d'un régime, la table ne rend rien : il n'y a rien à
 * extrapoler, et l'appelant estime alors la part patronale. Après la
 * dernière, le dernier taux est prolongé, avec la fiabilité d'une projection.
 *
 * L'État a deux taux, un pour ses civils et un pour ses militaires : le second
 * est servi à part, à partir de sa première année, et sa ligne porte un
 * quatrième élément, ``true``. Voir le Python.
 */
export class ContributionsEmployeurPubliques {
  constructor(paquet) {
    this._table = new Map();
    for (const [cle, valeur] of Object.entries(
      paquet.contribution_employeur_public ?? {},
    )) {
      const [regime, annee] = cle.split("|");
      if (!this._table.has(regime)) {
        this._table.set(regime, new Map());
      }
      this._table.get(regime).set(Number(annee), valeur);
    }
    this._bornes = new Map();
    for (const [regime, annees] of this._table) {
      this._bornes.set(regime, ContributionsEmployeurPubliques._bornesDe(annees));
    }
    this._militaires = new Map();
    for (const [annee, [taux, nature, fiabilite]] of Object.entries(
      paquet.contribution_employeur_militaires ?? {},
    )) {
      this._militaires.set(Number(annee), [taux, nature, fiabilite, true]);
    }
    this._bornesMilitaires = this._militaires.size
      ? ContributionsEmployeurPubliques._bornesDe(this._militaires) : null;
  }

  static _bornesDe(annees) {
    const liste = [...annees.keys()].sort((a, b) => a - b);
    return [liste[0], liste[liste.length - 1], liste];
  }

  /** Première et dernière année publiées, ou ``null`` si le régime est absent. */
  couverture(regime) {
    const bornes = this._bornes.get(regime);
    return bornes === undefined ? null : [bornes[0], bornes[1]];
  }

  /**
   * Contribution employeur du régime cette année-là. ``militaire`` : pour
   * l'État, et à partir de sa première année, le taux propre aux militaires.
   *
   * @returns {Array|null} taux, nature, fiabilité — et ``true`` en quatrième
   *   position pour une ligne du taux militaire.
   */
  taux(regime, annee, militaire = false) {
    if (militaire && regime === REGIME_DES_MILITAIRES
        && this._bornesMilitaires !== null && annee >= this._bornesMilitaires[0]) {
      return ContributionsEmployeurPubliques._enVigueur(
        this._militaires, this._bornesMilitaires, annee);
    }
    const annees = this._table.get(regime);
    if (annees === undefined) {
      return null;
    }
    return ContributionsEmployeurPubliques._enVigueur(
      annees, this._bornes.get(regime), annee);
  }

  static _enVigueur(annees, [premiere, derniere, liste], annee) {
    if (annees.has(annee)) {
      return annees.get(annee);
    }
    if (annee < premiere) {
      return null;
    }
    if (annee > derniere) {
      const [taux, nature, , militaire] = annees.get(derniere);
      return militaire ? [taux, nature, 0, true] : [taux, nature, 0];
    }
    let applicable = premiere;
    for (const candidate of liste) {
      if (candidate > annee) {
        break;
      }
      applicable = candidate;
    }
    return annees.get(applicable);
  }
}

/** Le régime dont les militaires ont leur propre taux. */
const REGIME_DES_MILITAIRES = "fonction_publique_etat";

/**
 * Ce que chaque régime a prélevé, l'année que coupe un texte comprise, pour le
 * compte seul (`legislation/taux_verses.csv`, action 182) : les taux que la
 * fiche ne dit pas, ou dit au 1er janvier. `null` : la fiche parle.
 */
export class TauxVerses {
  constructor(paquet) {
    this._lignes = paquet.taux_verses ?? {};
  }

  /**
   * Les taux de l'année, moyenne de ses douze mois, ceux de l'`affiliation` où
   * elle a les siens : l'assuré et l'employeur sur l'assiette de la fiche, et
   * leur `total` où la table a les deux, puis les mêmes sur tout le salaire,
   * leur fiabilité, et l'assiette en SMIC horaires de qui cotise sur un
   * forfait. Chaque ligne vaut jusqu'à la suivante, la dernière pour toutes les
   * années qui viennent.
   */
  de(regime, annee, affiliation = null) {
    const lignes = this._lignes[`${regime}/${affiliation}`] ?? this._lignes[regime] ?? [];
    const ligne = lignes.findLast(([debut]) => debut <= annee);
    if (ligne === undefined) {
      return null;
    }
    const [, assure, employeur, assureTotalite, employeurTotalite, fiabilite,
      assietteSmic = null] = ligne;
    return { assure, employeur, assureTotalite, employeurTotalite, fiabilite, assietteSmic,
      total: assure === null || employeur === null ? null : assure + employeur };
  }

  /**
   * Le taux prélevé sur tout le salaire, au-dessus du plafond compris, et la
   * part qu'en paie l'assuré : ceux de la table où elle parle, de la fiche
   * ailleurs.
   * @returns {[number, number]}
   */
  surLaTotalite(regime, periode, annee, sansEmployeur = false, affiliation = null) {
    const taux = periode.tauxDuCotisant(sansEmployeur)[1];
    const part = periode.part_salariale_deplafonnee;
    const lus = this.de(regime, annee, affiliation);
    if (lus === null || (lus.assureTotalite === null && lus.employeurTotalite === null)) {
      return [taux, part];
    }
    const assure = lus.assureTotalite ?? taux * part;
    const total = assure + (lus.employeurTotalite ?? taux * (1.0 - part));
    return [total, total > 0 ? assure / total : 0.0];
  }
}

/**
 * Les cotisations fixes que chaque profession a versées, en somme par an
 * (`legislation/forfaits_verses.csv`, action 199) : la retraite de base des
 * professions libérales jusqu'en 2003, l'ASV du médecin jusqu'en 2011 ; et ce qu'on
 * a remis à chaque assuré de 1991 à 1995 (`legislation/remise_forfaitaire.csv`).
 */
export class ForfaitsVerses {
  constructor(paquet) {
    this._table = paquet.forfaits_verses ?? {};
    this._remises = paquet.remise_forfaitaire ?? {};
  }

  /**
   * La somme due pour une année pleine, en euros, et sa fiabilité ; `null` où
   * la fiche du régime parle.
   * @returns {[number, number]|null}
   */
  de(regime, annee, affiliation) {
    const table = this._table[regime];
    const serie = table?.montants[table.professions[affiliation]] ?? [];
    const lu = serie.find(([a]) => a === annee);
    return lu === undefined ? null : [lu[1], lu[2]];
  }

  /** Ce que l'assuré à temps plein déduisait de sa cotisation cette année-là, en euros. */
  remise(regime, annee, affiliation) {
    const lue = this._remises[regime];
    return lue === undefined || lue.sauf.includes(affiliation) ? 0.0
      : lue.montants.find(([a]) => a === annee)?.[1] ?? 0.0;
  }
}

/**
 * Ce que paie la contribution de l'État employeur, poste par poste.
 *
 * Portage de ``PartRetraiteSeuleEtat``. La Cour des comptes a décomposé le
 * taux que l'État verse au compte d'affectation spéciale « Pensions » pour
 * 2025, et n'en rattache à la retraite de l'agent lui-même que 44,1 % du
 * traitement pour un civil et 51,2 % pour un militaire. Une seule année est
 * mesurée : ``annee``. Deux postes servent : ``retraite_stricto_sensu``, ce
 * que le compte reçoit, et ``avantages_professionnels``, les départs
 * anticipés, que l'État garde en entier sur la fiche de paie de la
 * proposition (``remuneration.js``).
 */
export class PartRetraiteSeuleEtat {
  constructor(paquet) {
    const table = paquet.contribution_etat_retraite_seule ?? null;
    this.annee = table === null ? null : table.annee;
    this.postes = table === null ? [] : table.postes.map(
      ([population, poste, montant, taux]) => ({ population, poste, montant, taux }),
    );
  }

  /**
   * Taux d'un poste l'année mesurée : ``civils`` ou ``militaires``. Le taux
   * « retraite seule » par défaut ; un poste que la Cour RETIRE est négatif,
   * comme elle l'imprime.
   */
  taux(population, poste = "retraite_stricto_sensu") {
    for (const ligne of this.postes) {
      if (ligne.population === population && ligne.poste === poste) {
        return ligne.taux;
      }
    }
    throw new Error(`poste inconnu : ${population}, ${poste}`);
  }
}
