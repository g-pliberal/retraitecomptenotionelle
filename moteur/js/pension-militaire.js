/**
 * La pension militaire de qui prend ensuite un emploi public civil.
 *
 * Il a deux pensions du code des pensions (L. 77) : celle que l'armée lui doit à la sortie, et
 * celle de son nouvel emploi. Le calcul range tout ce qu'un régime doit sous son code, et l'État
 * peut devoir les deux : la première prend donc un code À PART, tiré de celui de l'État. Le
 * paquet du site ne le porte pas, puisqu'aucune règle ne lui est propre ; `avecLaPensionMilitaire`
 * l'y ajoute, au chargement :
 *
 * - le régime `pension_militaire`, aux lignes de celui de l'État et, avant 1948, à celles des
 *   pensions civiles et militaires de 1853 ;
 * - un statut à part, tiré de chaque statut public, que ce seul régime reçoit ;
 * - ce régime dans chaque liste de régimes d'une règle datée qui nomme l'État, hors celles de
 *   l'emploi civil seul (`REGLES_DU_CIVIL`).
 *
 * `coordonner.avecLaPensionMilitaireAPart` dit à quelles années ils servent.
 */

/** Le code de la pension militaire, quand un emploi public civil la suit. */
export const PENSION_MILITAIRE = "pension_militaire";

const ETAT = "fonction_publique_etat";
/** Les pensions de l'État d'avant 1948, qu'il a reprises. */
const ETAT_AVANT_1948 = "pensions_civiles_1853";
/** Les régimes dont l'armée pensionne les services (L. 11, 2° du code des pensions). */
const REGIMES_PUBLICS = new Set([ETAT, ETAT_AVANT_1948, "cnracl", "fspoeie"]);
/** Les blocs du paquet dont les listes disent à quels régimes une règle s'applique. */
const BLOCS_DES_REGLES = [
  "fiches_datees", "versions_des_fiches", "droits_contrefactuels", "prelevements_historiques"];

/**
 * Les règles que l'emploi civil a seul : la radiation pour invalidité est la sienne, et ne refait
 * pas la pension que l'armée sert déjà (L. 28 et L. 30, le « fonctionnaire civil » ; L. 77).
 */
const REGLES_DU_CIVIL = new Set(["retraite_pour_invalidite_fonction_publique"]);

const PREFIXE = `${PENSION_MILITAIRE}:`;

/** Le statut sous lequel la pension militaire compte les services de celui-ci. */
export const statutAPart = (statut) => `${PREFIXE}${statut}`;

/** Les services de ce statut vont-ils à la pension militaire servie à part ? */
export const estAPart = (statut) => statut.startsWith(PREFIXE);

/** Le statut que la carrière déclare, celui dont ce statut est tiré s'il est à part. */
export const statutDeclare = (statut) => (estAPart(statut) ? statut.slice(PREFIXE.length) : statut);

/** Ces statuts, et à part : les services d'une condition que toute la carrière remplit (L. 5). */
export const avecLesStatutsAPart = (statuts) => [...statuts, ...statuts.map(statutAPart)];

/** Le régime à part, tiré de celui de l'État, que précèdent les lignes des pensions d'avant 1948. */
function regimeAPart(regimes) {
  const etat = regimes.find(({ code }) => code === ETAT);
  const avant = regimes.find(({ code }) => code === ETAT_AVANT_1948);
  // Une cotisation court d'une année à l'autre, comprises ; les autres lignes, d'un jour à l'autre.
  const bloc = (nom) => {
    const [{ du }] = etat[nom];
    const fin = typeof du === "number" ? du - 1 : du;
    return [...avant[nom].map((ligne) => ({
      ...ligne, au: ligne.au === null || ligne.au > fin ? fin : ligne.au })), ...etat[nom]];
  };
  return {
    ...etat,
    code: PENSION_MILITAIRE,
    tire_de: ETAT,
    nom: "Pension militaire de retraite (Service des retraites de l'État)",
    population: "Anciens militaires qui ont pris ensuite un emploi public civil.",
    creation: avant.creation,
    succede_a: [],
    cotisation: bloc("cotisation"),
    liquidation: bloc("liquidation"),
    structure: bloc("structure"),
    servi: bloc("servi"),
  };
}

/** Les statuts à part, par code, chacun tiré d'un statut public. */
function statutsAPart(affiliations) {
  const publics = Object.entries(affiliations).filter(([, { periodes = [] }]) => (
    periodes.some(({ regimes = [] }) => regimes.some((code) => REGIMES_PUBLICS.has(code)))));
  const aLArmee = (regimes) => [...new Set(regimes.map((code) => (
    REGIMES_PUBLICS.has(code) ? PENSION_MILITAIRE : code)))];
  return Object.fromEntries(publics.map(([statut, profil]) => [statutAPart(statut), {
    ...profil,
    tire_de: statut,
    menu: false,
    periodes: profil.periodes.map((periode) => ({
      ...periode, regimes: aLArmee(periode.regimes ?? []) })),
  }]));
}

/** Ces règles, le code à part nommé après celui de l'État dans chaque liste, à la même valeur. */
function auxDeuxCodes(regles) {
  if (Array.isArray(regles)) {
    const lues = regles.map(auxDeuxCodes);
    return regles.includes(ETAT) ? [...lues, PENSION_MILITAIRE] : lues;
  }
  if (regles === null || typeof regles !== "object") {
    return regles;
  }
  const lues = Object.fromEntries(
    Object.entries(regles).map(([cle, valeur]) => [cle, auxDeuxCodes(valeur)]));
  return ETAT in lues ? { ...lues, [PENSION_MILITAIRE]: lues[ETAT] } : lues;
}

const derives = new WeakMap();

/**
 * Le paquet du site, la pension militaire servie à part ajoutée ; une fois par paquet. Ce qu'elle
 * ne change pas reste au paquet, d'où le moteur le lit quand il lui sert : le copier ici le ferait
 * passer pour lu (`sousLeReleve`, `pont.mjs`).
 */
export function avecLaPensionMilitaire(paquet) {
  if (Object.hasOwn(paquet.affiliations, statutAPart("militaire"))) {
    return paquet;
  }
  if (!derives.has(paquet)) {
    derives.set(paquet, Object.assign(Object.create(paquet), {
      regimes: [...paquet.regimes, regimeAPart(paquet.regimes)],
      affiliations: { ...paquet.affiliations, ...statutsAPart(paquet.affiliations) },
      ...Object.fromEntries(BLOCS_DES_REGLES.filter((bloc) => bloc in paquet)
        .map((bloc) => [bloc, Object.fromEntries(Object.entries(paquet[bloc])
          .map(([nom, regle]) => [nom, REGLES_DU_CIVIL.has(nom) ? regle : auxDeuxCodes(regle)]))])),
    }));
  }
  return derives.get(paquet);
}

const regles = new WeakMap();

/**
 * Les paramètres d'une règle d'emploi (`compter.trimestresDUnEmploi`), écrite pour un régime public
 * et ses statuts, lus pour la pension militaire : ce régime et ces statuts y sont ceux à part.
 * `null` à la règle d'un autre régime.
 */
export function reglePourLaPensionMilitaire(parametres) {
  if (!REGIMES_PUBLICS.has(parametres.regime)) {
    return null;
  }
  if (!regles.has(parametres)) {
    const { statuts, services_comptes: comptes } = parametres;
    regles.set(parametres, {
      ...parametres, regime: PENSION_MILITAIRE, statuts: statuts.map(statutAPart),
      ...(comptes ? { services_comptes: comptes.map(statutAPart) } : {}),
    });
  }
  return regles.get(parametres);
}
