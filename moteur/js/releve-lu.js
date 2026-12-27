/**
 * Lire un relevé de carrière officiel, tel qu'une caisse l'imprime.
 *
 * Le simulateur accepte une carrière année par année — `année:régime:revenu`,
 * parfois `:trimestres` —, et il fallait la recopier à la main depuis son
 * relevé. Ce module fait le chemin inverse : il prend les LIGNES DE TEXTE d'un
 * relevé — celles que `lecture-pdf.js` tire du PDF déposé sur le site, ou celles
 * qu'on colle depuis l'écran de sa caisse — et en rend la saisie du formulaire.
 * Il ne va rien chercher, et ne peut pas : le répertoire de gestion des
 * carrières uniques n'est pas ouvert, et son accès passe par une
 * authentification personnelle (`docs/limites/5-hors-du-modele.md`). C'est
 * l'assuré qui télécharge son relevé, et la lecture se fait chez lui — le PDF
 * ne quitte jamais la page.
 *
 * **Ce que le relevé donne, et ce qu'il ne donne pas.** Il donne l'année, le
 * régime, le revenu porté au compte et les trimestres retenus. Il ne donne ni
 * la part de primes, ni le caractère cadre ou non cadre d'un emploi — c'est la
 * présence de points Agirc, avant leur fusion de 2019, qui le dit. Le mois,
 * seul le relevé tous régimes d'info-retraite le donne, qui date chacune de
 * ses périodes : la saisie n'en garde que l'année, et la lecture ne retient
 * que le mois d'entrée dans chaque statut (`entrees`), qui tranche l'année où
 * un régime ferme aux recrutés, et la date où finit la dernière, pour dire à l'assuré une dernière année
 * qui s'arrête avant décembre, que la simulation compterait pourtant entière
 * et dont elle prolongerait le revenu jusqu'au départ. Et le revenu du relevé
 * du régime général est PLAFONNÉ : la caisse ne reporte au compte que la part
 * du salaire brut qui tombe sous le plafond de la Sécurité sociale, si bien
 * qu'une rémunération plus élevée n'y figure pas en entier. C'est le relevé
 * qui est ainsi, pas la lecture ; `docs/limites/` le dit, et le site le répète
 * à qui dépose son relevé. Le relevé tous régimes qu'info-retraite délivre en
 * 2026, lui, porte le « revenu d'activité soumis à cotisations retraite »,
 * plafond franchi compris, et la lecture ne le dit pas plafonné.
 *
 * **Les francs.** Un relevé du régime général porte les revenus dans la
 * monnaie de leur année : en francs de 1960 à 2001, en anciens francs avant
 * 1960. Le guide « Mon relevé de carrière, comment le lire ? » de l'Assurance
 * retraite le dit de la table des revenus minimums qu'il publie en regard, et
 * ces deux colonnes se lisent l'une contre l'autre. La conversion se fait donc
 * ici, au taux légal — 6,55957 francs pour un euro, cent anciens francs pour
 * un franc —, et la lecture dit dans ses notes ce qu'elle a converti.
 *
 * **Les points.** Un régime qui compte en points — le régime de base des
 * libéraux depuis 2004, la retraite proportionnelle des exploitants agricoles
 * — n'écrit pas de revenu au relevé, et une complémentaire chiffre parfois
 * seule une année que la base ne chiffre pas. Ces points disent le revenu, au
 * barème de leur régime et de leur année : quand l'appelant passe
 * `revenuDesPoints` — celui du modèle, `droit/releve.js` —, une année sans
 * montant reçoit le revenu le plus bas qui les ouvre, et la lecture le dit.
 * Une année qui n'a ni montant ni points qui le disent reste à zéro, et la
 * lecture le dit aussi : ce qu'on lui porte au compte notionnel est un choix
 * du programme, qu'elle ne fait pas (action 138, étape 11).
 *
 * C'est le seul lecteur du relevé : le site le charge, et le Python le fait
 * tourner par node (`scripts/estimation_officielle.py`). Son jumeau Python,
 * dont il était le portage, est parti à l'action 161, étape 3, après une
 * relecture fonction par fonction et une confrontation sur des milliers de
 * relevés ; deux écarts y ont été corrigés ici. `tests/test_releve_lu.py` en
 * tient les règles, et la lecture figée des relevés d'essai
 * (`tests/temoins/releves_lus.json`), au caractère près.
 *
 * Ce module n'est chargé que lorsqu'un relevé est déposé sur le site : il ne
 * sert pas au calcul, et le faire partir avec le reste du moteur coûterait à
 * tous ce dont un seul se sert.
 */

/** Le taux légal de conversion, fixé le 31 décembre 1998 et jamais révisé. */
export const FRANCS_PAR_EURO = 6.55957;
/** Cent anciens francs valent un franc depuis le 1er janvier 1960. */
export const ANCIENS_FRANCS_PAR_FRANC = 100.0;
/** La première année en euros sur un relevé. */
export const PREMIERE_ANNEE_EN_EUROS = 2002;
/** La première année en nouveaux francs. */
export const PREMIERE_ANNEE_EN_NOUVEAUX_FRANCS = 1960;

/**
 * Les années qu'un relevé peut porter, pour ne pas lire comme une année de
 * carrière un nombre à quatre chiffres qui n'en est pas une. Elles reprenaient
 * les bornes de `saisie.js` ; la saisie va désormais jusqu'en 2139, mais un
 * relevé n'écrit que des années vécues, et élargir la fenêtre ne ferait que
 * prendre plus de nombres pour des millésimes.
 */
export const ANNEE_MINIMALE = 1914;
export const ANNEE_MAXIMALE = 2095;

/**
 * Au-delà, la ligne n'est pas un trimestre mais un montant : un relevé ne
 * valide jamais plus de quatre trimestres dans une année civile.
 */
export const TRIMESTRES_PAR_AN = 4;

/**
 * Au-delà, la ligne n'est pas une ligne de tableau. Une année de relevé porte
 * son millésime, un revenu, des trimestres, parfois des points : cinq nombres
 * au plus. Quarante nombres sur une ligne, c'est une couche de doublure où
 * toute une page a été collée bout à bout.
 */
export const NOMBRES_PAR_LIGNE = 6;

/**
 * Au-delà, la ligne n'est pas une ligne de tableau non plus : c'est une
 * PHRASE. « Pour valider un trimestre, il faut avoir perçu un certain revenu.
 * En 2026, il faut avoir perçu au moins 1 803,00 € pour valider 1 trimestre »
 * porte une année, un montant en euros et des trimestres, tous correctement
 * étiquetés : rien, dans les nombres, ne la distingue d'une ligne de carrière.
 * Ce qui l'en distingue, c'est qu'elle est écrite en français. Une cellule de
 * tableau ne l'est pas : le nom d'un employeur et celui d'une caisse tiennent
 * en quelques mots.
 */
export const MOTS_PAR_LIGNE = 12;

/**
 * Ce qui annonce la date du document. Un relevé ne rapporte jamais l'avenir :
 * les années postérieures à son édition sont des projections — « En partant au
 * 01/06/2060 … vous pourriez avoir droit à 2 764,30 € » — et non des carrières.
 */
export const EDITION = ["edite le", "editee le", "situation au", "releve au",
  "arrete au", "mis a jour le"];

/**
 * Ce par quoi un relevé dit porter le revenu ENTIER, et non sa part plafonnée :
 * le relevé tous régimes d'info-retraite (2026) renvoie sa colonne « Revenus* »
 * au « Revenu d'activité soumis à cotisations retraite », et des années y
 * dépassent le plafond de la Sécurité sociale.
 */
export const REVENU_ENTIER = ["revenu d activite soumis a cotisations retraite"];

/**
 * Ce qu'un régime complémentaire nommé avec le régime de base dit de l'emploi :
 * « L'Assurance retraite, Ircantec » est un emploi de contractuel de la
 * fonction publique, que le régime général et l'Ircantec couvrent ensemble, et
 * non un emploi du privé.
 */
export const PRECISIONS = new Map([["regime_general ircantec", "contractuel_public"]]);

/**
 * Les en-têtes de colonnes qui ouvrent un tableau du relevé d'info-retraite :
 * le régime nommé à la fin du tableau d'avant n'y vaut plus. Sous
 * « Employeur/activité Date début Date fin Revenus* Régime(s) », chaque bloc
 * nomme les siens, et l'Ircantec qui fermait le tableau des années n'en dit
 * rien.
 */
export const ENTETES = ["date debut date fin", "duree par regime"];

/** Ce qu'on lit devant une date pour savoir si elle est celle du document. */
const AVANT_LA_DATE = 24;


/**
 * Les régimes qu'un relevé nomme, et le statut du simulateur qui leur
 * correspond. `genre` vaut « base » pour un régime qui porte une carrière en
 * euros, « points » pour un régime de base qui compte en points — professions
 * libérales, exploitants agricoles —, dont on lit les années, les trimestres et
 * les points, mais jamais un revenu qu'il ne porte pas : c'est le barème du
 * régime qui l'en déduit, quand l'appelant le passe, et « indice » pour un régime
 * complémentaire, qui ne porte aucune carrière mais dit le statut : des points
 * Agirc dans une année disent que l'emploi était un emploi de cadre. Lu comme
 * une carrière, il ferait doublon avec la base et doublerait les trimestres.
 *
 * L'ordre ne compte pas : c'est l'alias le plus long qui gagne, sans quoi
 * « agirc » trancherait avant « agirc-arrco ».
 */
export const REGIMES = [
  ["regime_general", "base", "salarie_prive_non_cadre", [
    "regime general", "cnav", "carsat", "assurance retraite",
    "caisse nationale d assurance vieillesse", "cramif", "cgss",
    "securite sociale des independants", "ssi", "rsi", "organic", "cancava",
  ]],
  ["msa_salaries", "base", "salarie_agricole", [
    "msa salaries", "salaries agricoles", "mutualite sociale agricole salaries",
  ]],
  ["msa_exploitants", "points", "exploitant_agricole", [
    "msa non salaries", "non salaries agricoles", "exploitants agricoles",
    "amexa", "ava agricole",
  ]],
  ["pension_civile_etat", "base", "fonctionnaire_etat", [
    "service des retraites de l etat", "sre", "pensions civiles et militaires",
    "pension civile", "fonction publique d etat", "retraites de l etat",
  ]],
  ["cnracl", "base", "fonctionnaire_territorial_hospitalier", [
    "cnracl", "agents des collectivites locales",
  ]],
  ["fspoeie", "base", "ouvrier_etat", ["fspoeie", "ouvriers de l etat"]],
  ["cnieg", "base", "agent_ieg", ["cnieg", "industries electriques et gazieres"]],
  ["sncf", "base", "agent_sncf", ["cprp sncf", "cprpsncf", "sncf"]],
  ["ratp", "base", "agent_ratp", ["crp ratp", "crpratp", "ratp"]],
  ["enim", "base", "marin", ["enim", "marins", "gens de mer"]],
  ["crpcen", "base", "clerc_de_notaire", ["crpcen", "clercs et employes de notaires"]],
  ["cavimac", "base", "ministre_du_culte", ["cavimac", "cultes"]],
  ["mines", "base", "mineur", ["canssm", "regime des mines", "mines"]],
  ["banque_de_france", "base", "agent_banque_de_france", ["banque de france"]],
  ["crpnpac", "base", "personnel_navigant", [
    "crpnpac", "personnel navigant", "navigants de l aeronautique",
  ]],
  ["opera", "base", "personnel_opera", ["opera national de paris", "cropera"]],
  ["comedie_francaise", "base", "personnel_comedie_francaise", ["comedie francaise"]],
  ["cnbf", "points", "avocat", ["cnbf", "barreaux francais", "avocats"]],
  ["carmf", "points", "medecin_liberal", ["carmf", "medecins de france"]],
  ["carcdsf", "points", "chirurgien_dentiste_ou_sage_femme", [
    "carcdsf", "chirurgiens dentistes", "sages femmes",
  ]],
  ["carpimko", "points", "auxiliaire_medical", ["carpimko", "auxiliaires medicaux"]],
  ["cavp", "points", "pharmacien", ["cavp", "pharmaciens"]],
  ["cavec", "points", "expert_comptable", ["cavec", "experts comptables"]],
  ["cavamac", "points", "agent_general_assurance", [
    "cavamac", "agents generaux d assurances",
  ]],
  ["cprn", "points", "notaire", ["cprn", "crn", "notaires"]],
  ["cavom", "points", "officier_ministeriel", ["cavom", "officiers ministeriels"]],
  ["cnavpl", "points", "profession_liberale", ["cipav", "cnavpl", "professions liberales"]],
  ["ircantec", "indice", "contractuel_public", ["ircantec"]],
  ["agirc", "indice", "salarie_prive_cadre", ["agirc"]],
  ["arrco", "indice", "salarie_prive_non_cadre", [
    "agirc arrco", "arrco", "retraite complementaire",
  ]],
  ["rafp", "indice", "fonctionnaire_etat", [
    "rafp", "retraite additionnelle de la fonction publique",
  ]],
].map(([code, genre, statut, alias]) => ({ code, genre, statut, alias }));

/**
 * Les motifs d'une année sans revenu, tels que le relevé les nomme. Le premier
 * qui se trouve dans la ligne l'emporte, l'ordre va donc du plus précis au plus
 * général : « chomage non indemnise » avant « chomage ».
 */
export const MOTIFS = [
  ["chomage non indemnise", "chomage_non_indemnise"],
  ["non indemnise", "chomage_non_indemnise"],
  ["chomage", "chomage_indemnise"],
  ["pole emploi", "chomage_indemnise"],
  ["france travail", "chomage_indemnise"],
  ["accident du travail", "accident_travail"],
  ["accident de travail", "accident_travail"],
  ["maternite", "maternite"],
  ["adoption", "maternite"],
  ["invalidite", "invalidite"],
  ["maladie", "maladie"],
  ["service national", "service_militaire"],
  ["service militaire", "service_militaire"],
  ["avpf", "education_enfant"],
  ["parent au foyer", "education_enfant"],
  ["education enfant", "education_enfant"],
  ["congé parental", "education_enfant"],
  ["conge parental", "education_enfant"],
  ["sans activite", "sans_activite"],
  ["inactivite", "sans_activite"],
];

/** Ce que le relevé tait à la SNCF et à la RATP, où l'emploi décide de l'âge du départ. */
const EMPLOIS_A_DIRE = {
  sncf: "Le relevé ne dit pas votre emploi à la SNCF, qui décide de l'âge du départ : ces années "
    + "sont lues hors conduite des trains. Pour celles où vous conduisiez, écrivez "
    + "« agent_sncf_conduite » à la place de « agent_sncf ».",
  ratp: "Le relevé ne dit pas votre emploi à la RATP, qui décide de l'âge du départ : ces années "
    + "sont lues au tableau B, la conduite et les stations. Écrivez « agent_ratp_tableau_a » pour "
    + "les ateliers, l'entretien et les magasins, « agent_ratp_sedentaire » pour les bureaux.",
};

/** Les motifs d'une période où l'assuré n'est pas en emploi : elle n'ouvre aucun statut. */
const HORS_EMPLOI = new Set(["chomage_non_indemnise", "chomage_indemnise",
  "service_militaire", "education_enfant", "sans_activite"]);

/**
 * Ce à quoi se reconnaît un relevé, et sans quoi l'on ne lit rien.
 *
 * Un document quelconque porte des années et des nombres : le rapport de
 * l'OPEF sur les frais de l'épargne retraite, cent pages sans le moindre
 * relevé, y nommait au passage la Banque de France et rendait vingt-deux
 * « années de carrière » que personne n'avait vécues. Remplir un formulaire
 * avec cela serait pire que ne rien remplir — le lecteur corrigerait des
 * chiffres au lieu de comprendre qu'il s'est trompé de fichier.
 *
 * Ce qu'on cherche est donc le TITRE du document, ou l'en-tête de la colonne
 * qui compte les trimestres. Le mot « trimestre » seul ne suffit pas : ce même
 * rapport de l'OPEF écrit « trimestre par trimestre » au détour d'une phrase
 * sur le calcul d'une performance, et cela rouvrait la porte en entier.
 */
export const MARQUEURS = ["trimestres retenus", "trimestres cotises",
  "trimestres valides", "trimestres assimiles", "nombre de trimestres",
  "total des trimestres", "trimestres acquis", "releve de carriere",
  "releve de situation individuelle", "releve individuel de situation",
  "duree d assurance"];

/**
 * Ce qui désigne un emploi, et interdit donc de lire la ligne comme une
 * interruption même quand elle ne porte aucun revenu — une année d'emploi à
 * revenu inconnu reste une année d'emploi.
 */
export const EMPLOIS = ["salarie", "emploi", "activite", "apprentissage",
  "employeur", "travailleur", "stage", "titulaire", "services"];

/**
 * Ce qui dit qu'une ligne d'un régime qui compte en points chiffre sa
 * complémentaire, et non sa base : « 2018 Régime complémentaire 36 pts ».
 */
export const COMPLEMENTAIRES = ["complementaire", "rco"];

/**
 * L'euro le plus proche, la moitié vers le haut. Ni `Math.round`, qui arrondit
 * vers le haut aussi pour les négatifs, ni l'arrondi à l'entier PAIR — 2,5 y
 * fait 2 —, qui s'en sépare une fois sur deux cents sur des revenus convertis
 * de francs : la règle est écrite, et le Python la prend ici
 * (`scripts/estimation_officielle.py`).
 */
export function arrondi(montant) {
  return Math.floor(montant + 0.5);
}

/**
 * Le texte en minuscules, sans accent et sans ponctuation séparatrice. C'est
 * la forme sur laquelle les alias se cherchent : « Agirc-Arrco », « AGIRC
 * ARRCO » et « agirc/arrco » sont le même nom, et une caisse ne l'écrit pas
 * deux fois de la même façon d'un document à l'autre. Toute marque qui se
 * combine à sa lettre s'efface, et pas seulement les accents courants : une
 * marque plus rare restait, puis la ponctuation la changeait en espace, et le
 * nom d'un régime ou d'un motif se coupait en deux (action 161, étape 3).
 */
export function sansAccent(texte) {
  const plat = texte.toLowerCase().normalize("NFD").replace(/\p{Mn}/gu, "");
  return plat.replace(/[^a-z0-9]+/g, " ").replace(/\s+/g, " ").trim();
}

/**
 * Un montant : des chiffres, des groupes de milliers de TROIS chiffres
 * exactement — séparés par une espace ordinaire, une insécable ou une fine —,
 * puis des centimes derrière une virgule ou un point. La règle des trois
 * chiffres est ce qui sépare « 1998 14 200 4 » en une année, un montant et des
 * trimestres : « 14 200 » se recolle, « 4 » reste seul.
 */
const MONTANT = /(?<![\d,.])(\d{1,3}(?:[    ]\d{3})+|\d+)(?:[.,](\d{1,2}))?(?!\d)/g;

/**
 * Une date écrite en clair. Un relevé de fonction publique décrit ses services
 * par leurs bornes — « du 01/09/1996 au 31/08/2001 » — et ces jours et ces mois
 * sont des nombres qu'on lirait pour des trimestres : ils sont donc retirés de
 * la ligne avant tout comptage, et leur année retenue à part.
 */
const DATE = /(?<!\d)(\d{1,2})[/.-](\d{1,2})[/.-]((?:1[89]|20)\d{2})(?!\d)/g;

/**
 * Les mois, pour écrire une date comme une phrase l'écrit : « le 1er mars
 * 2019 », et non « le 01/03/2019 ».
 */
export const MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet",
  "août", "septembre", "octobre", "novembre", "décembre"];

/**
 * Ce qui annonce la date de naissance sur un relevé. Elle y figure en tête,
 * sous le nom de l'assuré : c'est la seule donnée du formulaire, hors la
 * carrière elle-même, que le document porte — et celle dont tout le reste
 * dépend, l'âge légal comme la durée requise.
 */
export const NAISSANCE = ["date de naissance", "ne le", "nee le", "ne e le"];

/**
 * Le numéro de sécurité sociale, tel que le relevé d'info-retraite (2026)
 * l'imprime en tête de ses pages : un chiffre, puis les deux derniers chiffres
 * de l'année de naissance et son mois, le département — « 2A », « 2B » pour la
 * Corse, trois chiffres outre-mer — et la commune, le rang ;
 * « 1 62 05 75 123 456 », la clé parfois derrière. Ce relevé ne porte pas la
 * date de naissance en clair, et le numéro n'en donne que la moitié : l'année
 * sans son siècle, le mois, jamais le jour. Un mois hors de 01 à 12 n'en est
 * pas un, et ne se lit pas.
 */
const SEPARATEUR = "[    ]";
export const NIR = new RegExp(
  `(?<![\\dA-Za-z])[1-8]${SEPARATEUR}(\\d\\d)${SEPARATEUR}(\\d\\d)${SEPARATEUR}`
  + `(?:(?:\\d\\d|2[AB])${SEPARATEUR}\\d{3}|\\d{3}${SEPARATEUR}\\d\\d)${SEPARATEUR}\\d{3}`
  + `(?:${SEPARATEUR}\\d\\d)?(?!\\d)`,
);

/** La date de naissance qu'une ligne d'en-tête annonce, au format ISO. */
function naissanceDe(ligne, plat) {
  if (!NAISSANCE.some((marqueur) => plat.includes(marqueur))) return null;
  DATE.lastIndex = 0;
  const date = DATE.exec(ligne);
  if (date === null) return null;
  const [, jour, mois, annee] = date;
  return `${String(Number(annee)).padStart(4, "0")}-`
    + `${String(Number(mois)).padStart(2, "0")}-${String(Number(jour)).padStart(2, "0")}`;
}

function regimeDe(plat) {
  let trouve = null;
  let longueur = 0;
  for (const regime of REGIMES) {
    for (const alias of regime.alias) {
      const motif = new RegExp(`(?<![a-z0-9])${alias.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![a-z0-9])`);
      if (alias.length > longueur && motif.test(plat)) {
        trouve = regime;
        longueur = alias.length;
      }
    }
  }
  return trouve;
}

/**
 * Tous les régimes qu'une ligne nomme, dans l'ordre où elle les nomme : un
 * alias couvre ceux qu'il contient, le plus long d'abord — « agirc arrco » ne
 * nomme pas aussi l'Agirc.
 */
function regimesDe(plat) {
  const trouves = [];
  for (const regime of REGIMES) {
    for (const alias of regime.alias) {
      const motif = new RegExp(`(?<![a-z0-9])${alias.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}(?![a-z0-9])`, "g");
      for (const t of plat.matchAll(motif)) {
        trouves.push([t.index, t.index + t[0].length, regime]);
      }
    }
  }
  const retenus = [];
  const parLongueur = [...trouves].sort((a, b) => (a[0] - a[1]) - (b[0] - b[1]) || a[0] - b[0]);
  for (const [debut, fin, regime] of parLongueur) {
    if (retenus.every(([autreDebut, autreFin]) => fin <= autreDebut || debut >= autreFin)) {
      retenus.push([debut, fin, regime]);
    }
  }
  const nommes = [];
  for (const [, , regime] of [...retenus].sort((a, b) => a[0] - b[0])) {
    if (!nommes.includes(regime)) nommes.push(regime);
  }
  return nommes;
}

function motifDe(plat) {
  for (const [texte, motif] of MOTIFS) {
    if (plat.includes(sansAccent(texte))) return motif;
  }
  return null;
}

const EUROS = ["eur", "euro", "euros"];
const POINTS = ["pt", "pts", "point", "points"];

/**
 * Ce que l'unité écrite derrière un nombre dit de ce nombre.
 *
 * C'est l'information la plus sûre d'un relevé, et la seule qui ne dépende pas
 * de la mise en page : « 49 150 € » est un revenu où qu'il se trouve dans la
 * ligne, « 4 trim. » une durée, « 203,91 pts » des points. Un tableau qui ne
 * les écrit pas se lit à la position, comme avant. Le signe € se cherche sur
 * le texte BRUT : il ne survit pas à la mise à plat, qui ne garde que des
 * lettres et des chiffres.
 */
function uniteDe(suite) {
  if (suite.trimStart().startsWith("\u20ac")) return "revenu";
  const plat = sansAccent(suite);
  const premier = plat ? plat.split(" ")[0] : "";
  if (EUROS.includes(premier)) return "revenu";
  if (premier.startsWith("trim")) return "trimestre";
  if (POINTS.includes(premier)) return "point";
  return null;
}

/**
 * Ce qu'on regarde derrière un nombre pour y chercher son unité : de quoi
 * couvrir « trimestres » sans mordre sur la colonne suivante.
 */
const SUITE_LUE = 12;

/** Les nombres d'une ligne, avec leur unité quand elle est écrite. */
function nombresDe(reste) {
  const valeurs = [];
  MONTANT.lastIndex = 0;
  for (let t = MONTANT.exec(reste); t; t = MONTANT.exec(reste)) {
    let nombre = Number(t[1].replace(/[ \u00a0\u202f\u2009]/g, ""));
    if (t[2]) nombre += Number(t[2]) / (10 ** t[2].length);
    const suite = reste.slice(t.index + t[0].length,
                              t.index + t[0].length + SUITE_LUE);
    valeurs.push([nombre, uniteDe(suite)]);
  }
  return valeurs;
}

/** Le montant d'une année, ramené en euros de cette année-là. */
function enEuros(montant, annee) {
  if (annee >= PREMIERE_ANNEE_EN_EUROS) return montant;
  if (annee >= PREMIERE_ANNEE_EN_NOUVEAUX_FRANCS) return montant / FRANCS_PAR_EURO;
  return montant / (FRANCS_PAR_EURO * ANCIENS_FRANCS_PAR_FRANC);
}

/**
 * L'année d'édition du document, quand il la porte en toutes lettres.
 *
 * C'est la date qui SUIT le marqueur, et non la plus tardive de la ligne : une
 * couche de doublure colle toute une page sur une seule ligne, et l'on y trouve
 * « Edité le 22/09/2026 » à côté de « En partant au 01/06/2066 ». Lire le
 * maximum de la ligne donnait 2066, et le plafond ne plafonnait plus rien.
 */
function anneeDuDocument(lignes) {
  let derniere = null;
  for (const ligne of lignes) {
    DATE.lastIndex = 0;
    for (let t = DATE.exec(ligne); t; t = DATE.exec(ligne)) {
      const avant = sansAccent(ligne.slice(Math.max(0, t.index - AVANT_LA_DATE), t.index));
      if (!EDITION.some((marqueur) => avant.endsWith(marqueur))) continue;
      const annee = Number(t[3]);
      if (derniere === null || annee > derniere) derniere = annee;
    }
  }
  return derniere;
}

/**
 * L'année de la ligne, les nombres qui restent, si elle couvre une plage, si
 * son millésime ne vient que d'une date, et combien de dates elle porte.
 *
 * Les dates en clair sont retirées d'abord : leurs jours et leurs mois sont des
 * nombres de un à trente et un, qu'on lirait pour des trimestres. Quand une
 * ligne en porte deux d'années différentes, elle décrit une PÉRIODE de
 * plusieurs années que la maille annuelle du modèle ne sait pas répartir : on
 * ne la lit pas, on la montre.
 */
function anneeEtNombres(ligne) {
  const anneesDesDates = [];
  DATE.lastIndex = 0;
  for (let t = DATE.exec(ligne); t; t = DATE.exec(ligne)) anneesDesDates.push(Number(t[3]));
  const reste = ligne.replace(DATE, " ");
  let nombres = nombresDe(reste);
  const plage = new Set(anneesDesDates).size > 1;
  let annee = null;
  for (let rang = 0; rang < nombres.length; rang += 1) {
    const [nombre, unite] = nombres[rang];
    // Le millésime ouvre la ligne, ou ne porte pas d'unité. La réserve est pour
    // le tableau qui écrit « 2011 Points Agirc 415,20 » : lue comme une unité,
    // la colonne suivante ferait de l'année un nombre de points.
    if (Number.isInteger(nombre) && nombre >= ANNEE_MINIMALE && nombre <= ANNEE_MAXIMALE
        && (unite === null || rang === 0)) {
      annee = nombre;
      nombres = nombres.slice(0, rang).concat(nombres.slice(rang + 1));
      break;
    }
  }
  const parLaDate = annee === null && anneesDesDates.length > 0;
  if (parLaDate) [annee] = anneesDesDates;
  return { annee, nombres, plage, parLaDate, dates: anneesDesDates.length };
}

/**
 * Lit un relevé, ligne à ligne, et rend la carrière qu'il décrit.
 *
 * Cinq règles, éprouvées sur un vrai document — l'estimation retraite que
 * délivre Info Retraite, qui empile un tableau des trimestres par année et un
 * tableau des revenus par période :
 *
 * 1. **Une ligne qui NOMME un régime ouvre une section**, et les lignes qui
 *    suivent en relèvent — sous chaque employeur, le relevé d'info-retraite de
 *    2026 ne nomme les régimes que sur la première ligne du bloc. Seul un
 *    régime qui porte une carrière donne son statut à l'année ; une caisse
 *    complémentaire n'en donne aucun, et ne fait que le préciser : avec
 *    l'Ircantec, le régime général couvre un contractuel public.
 * 2. **L'unité écrite l'emporte sur la position** : « 49 150 € » est un
 *    revenu, « 4 trim. » une durée, « 203,91 pts » des points, où qu'ils
 *    tombent dans la ligne. Un tableau qui n'écrit pas ses unités se lit à la
 *    position, le revenu au-dessus de quatre et les trimestres en dessous.
 * 3. **Une année revient autant de fois que le relevé la coupe** : les revenus
 *    s'additionnent, les trimestres aussi, plafonnés à quatre — c'est la règle
 *    du droit, et c'est ce que le total du relevé affiche. Une ligne qui ne
 *    nomme qu'une caisse complémentaire, l'année où une autre ne nomme que la
 *    base, est la vue de cette caisse sur la même paie : son revenu ne s'y
 *    ajoute pas.
 * 4. **Ce qui ressemble à une ligne sans en être une est écarté** : une phrase
 *    française, une ligne de quarante nombres, une date de référence sans sa
 *    seconde borne, une année postérieure à l'édition du document.
 * 5. **Ce qui n'est pas compris n'est pas deviné** : la ligne ressort telle
 *    quelle dans `ignorees`, et le site la montre : c'est au lecteur de
 *    trancher, pas au programme de choisir à sa place un chiffre vraisemblable.
 *
 * `anneeMaximale` borne les années lues — le site passe l'année courante. La
 * date d'édition du document, quand il la porte, la resserre encore.
 *
 * Les points d'une année que le relevé ne chiffre pas en euros, hors d'une
 * période assimilée, disent son revenu quand l'appelant passe
 * `revenuDesPoints(statut, annee, etage, points, trimestres)` — celui du
 * modèle, `droit/releve.js` sur le scénario 1 —, qui rend `null` ou le
 * revenu le plus bas qui les ouvre et s'il est au plafond du barème,
 * `{ revenu, auPlafond }`. Les points de la base et ceux de la complémentaire
 * d'un même emploi disent chacun un revenu qu'il a au moins atteint, et
 * l'année prend le plus haut ; ceux de deux emplois s'ajoutent.
 *
 * Rend `{ lignes, interruptions, ignorees, regimes, notes, naissance,
 * moisDeNaissance }`. Chaque année lue porte son millésime, son statut, son
 * revenu en euros de l'année, francs déjà convertis, ses trimestres — `null`
 * quand le relevé ne les porte pas : le modèle les déduira —, son motif, et la
 * ligne d'origine, pour que le lecteur retrouve ce qui a été lu. Les
 * interruptions sont des plages `[début, fin, motif]` ; `ignorees`, les lignes
 * qui portaient une année sans qu'on sache quoi en faire ; `regimes`, les
 * régimes reconnus, dans l'ordre où ils sont apparus ; `notes`, ce que la
 * lecture a supposé, en toutes lettres ; `naissance`, la date lue en tête du
 * relevé, « AAAA-MM-JJ » ; `moisDeNaissance`, « AAAA-MM », celui de la date ou,
 * quand le relevé ne la porte pas, celui du numéro de sécurité sociale.
 */
export function lireReleve(lignes, anneeMaximale = null, revenuDesPoints = null) {
  let courant = null;
  let section = null;
  // Les régimes que nommait la ligne qui a ouvert la section : sous chaque
  // employeur, le relevé d'info-retraite (2026) n'écrit « L'Assurance retraite,
  // Ircantec » que sur la première ligne du bloc.
  let nommesDeSection = [];
  const annees = new Map();
  const ignorees = [];
  const regimes = [];
  const cadres = new Set();
  let francs = false;
  let vues = false;
  let precises = false;
  let naissance = null;
  // L'année sur deux chiffres et le mois que porte le numéro de sécurité
  // sociale, le premier lu.
  let nir = null;
  // La date où finit la période datée la plus tardive — `[année, mois, jour]` —,
  // que seul le relevé d'info-retraite écrit.
  let fin = null;
  // Le mois où commence la première période datée de chaque statut, que le même
  // relevé écrit : `année × 12 + mois - 1`.
  const debuts = new Map();

  // Le plafond des années lues : celui que l'appelant donne, resserré par la
  // date d'édition du document quand il la porte. Ce qui est postérieur est une
  // projection, pas une carrière.
  const edition = anneeDuDocument(lignes);
  let plafond = anneeMaximale;
  if (edition !== null) plafond = plafond === null ? edition : Math.min(plafond, edition);

  const platEntier = sansAccent(lignes.join(" "));
  if (!MARQUEURS.some((marqueur) => platEntier.includes(marqueur))) {
    return {
      lignes: [], interruptions: [], ignorees: [], regimes: [], naissance: null,
      moisDeNaissance: null,
      notes: [
        "Ce document ne ressemble pas à un relevé de carrière : ni son titre, "
        + "ni la colonne des trimestres qu'une caisse imprime toujours ne s'y "
        + "trouvent. Rien n'en a été lu, plutôt que d'en tirer des années qui "
        + "n'existent pas.",
      ],
    };
  }

  // La première base que le document nomme, pour la ligne d'une caisse
  // complémentaire qui la précède : le tableau des années d'info-retraite (2026)
  // ouvre chaque année sur la ligne de sa complémentaire, et ne nomme la base
  // qu'à la sous-ligne suivante. Sans le résumé qui le précède — collé seul, par
  // exemple —, sa première année se perdait.
  const premiereBase = lignes.map((l) => regimeDe(sansAccent(l)))
    .find((r) => r !== null && r.genre !== "indice") ?? null;

  for (const brute of lignes) {
    let ligne = brute.trim();
    if (!ligne) continue;
    const numero = NIR.exec(ligne);
    if (numero !== null) {
      // LE NUMÉRO DE SÉCURITÉ SOCIALE DIT LE MOIS DE NAISSANCE, que le relevé
      // d'info-retraite (2026) ne porte pas en clair. On n'en garde que cela :
      // le numéro sort de la ligne avant toute lecture, et ses chiffres ne
      // deviennent ni des trimestres ni une ligne montrée au lecteur.
      if (nir === null && Number(numero[2]) >= 1 && Number(numero[2]) <= 12) {
        nir = [Number(numero[1]), Number(numero[2])];
      }
      ligne = `${ligne.slice(0, numero.index).trimEnd()} `
        + `${ligne.slice(numero.index + numero[0].length).trimStart()}`;
      ligne = ligne.trim();
      if (!ligne) continue;
    }
    const plat = sansAccent(ligne);
    const entete = naissanceDe(ligne, plat);
    if (entete !== null) {
      // La ligne qui porte la date de naissance n'est pas une ligne de
      // carrière : lue comme telle sous un titre de régime, elle ouvrirait une
      // année de travail à l'âge de zéro an.
      if (naissance === null) naissance = entete;
      continue;
    }
    if (ENTETES.some((titres) => plat.includes(titres))) {
      // UN EN-TÊTE OUVRE UN TABLEAU, et ferme la section du précédent : une
      // ligne qui précède celle où son bloc nomme ses régimes relève alors de
      // la base, et non de la complémentaire qui finissait le tableau d'avant.
      section = null;
      nommesDeSection = [];
    }
    const regime = regimeDe(plat);
    const nommes = regime !== null ? regimesDe(plat) : [];
    if (regime !== null) {
      // DEUX RÉGIMES COURANTS, ET C'EST LE RELEVÉ QUI L'IMPOSE. La SECTION est
      // le dernier régime nommé, quel qu'il soit : un relevé tous régimes
      // empile ses tableaux sous un titre, et les lignes qui suivent
      // « Ircantec » en relèvent même si elles ne le répètent pas. La BASE est
      // le dernier régime qui porte une carrière : c'est de lui que vient le
      // statut de l'année, jamais de la caisse qui ne tient que des points.
      section = regime;
      nommesDeSection = nommes;
      if (regime.genre !== "indice") courant = regime;
      for (const nomme of [regime, ...nommes]) {
        if (!regimes.includes(nomme.code)) regimes.push(nomme.code);
      }
    }

    const { annee, nombres, plage, parLaDate, dates } = anneeEtNombres(ligne);
    if (annee === null) continue;
    // L'ENTRÉE DANS UN STATUT se lit avant tout tri : une période sans montant,
    // de maladie, ou à cheval sur deux ans ne fait pas une ligne de carrière,
    // mais dit que l'agent y était déjà. Une ligne de complémentaire seule ne
    // dit pas le statut ; une période hors de tout emploi n'y fait pas entrer.
    if (dates >= 2 && courant !== null && section !== null && section.genre !== "indice"
        && !HORS_EMPLOI.has(motifDe(plat))) {
      const [, , mois, millesime] = [...ligne.matchAll(DATE)][0].map(Number);
      const rang = millesime * 12 + mois - 1;
      if (mois >= 1 && mois <= MOIS.length) {
        debuts.set(courant.statut, Math.min(debuts.get(courant.statut) ?? rang, rang));
      }
    }
    if (plage) { ignorees.push(ligne); continue; }
    // UNE LIGNE DE TABLEAU PORTE QUELQUES COLONNES, PAS QUARANTE. Un PDF peut
    // porter deux fois le même texte — une couche visible, mise en page, et une
    // couche de doublure où tout est collé bout à bout. C'est le cas d'une
    // estimation retraite ré-exportée par un éditeur de bureau pour être
    // anonymisée, dont la doublure rendait des lignes de deux cents caractères
    // où les dates et les montants de toute une page se suivaient sans
    // séparateur. Additionnés à l'année qu'ils touchaient, ils y faisaient des
    // revenus de deux millions d'euros.
    if (nombres.length > NOMBRES_PAR_LIGNE) { ignorees.push(ligne); continue; }
    if (plafond !== null && annee > plafond) continue;
    // UNE PÉRIODE A DEUX BORNES. Quand le millésime ne vient que d'une date,
    // une seule date ne suffit pas : « Valeur du point au 01/11/2025 : 1,4386 € »
    // et « 3 / 7 Edité le 22/09/2026 » en portent une, et toutes deux se
    // lisaient comme une année de carrière — l'une y ajoutait un euro et
    // quarante, l'autre sept euros et trois trimestres.
    if (parLaDate && dates < 2) continue;
    if (plat.split(" ").filter((mot) => mot.length > 1 && !/^\d+$/.test(mot))
      .length > MOTS_PAR_LIGNE) continue;
    // LA FIN DE LA DERNIÈRE PÉRIODE. Le relevé d'info-retraite date chacune des
    // siennes, la seconde date étant celle où elle finit, et la saisie n'en
    // gardera que l'année : on retient la plus tardive, qu'elle porte un revenu
    // ou non — une période de maladie couvre ses mois autant qu'un emploi —,
    // pour dire une dernière année qui s'arrête avant son terme.
    if (dates >= 2) {
      const bornes = [...ligne.matchAll(DATE)];
      const [jour, mois, millesime] = bornes[bornes.length - 1].slice(1).map(Number);
      const date = [millesime, mois, jour];
      if (mois >= 1 && mois <= MOIS.length && jour >= 1 && jour <= 31
          && (fin === null || date[0] * 10000 + date[1] * 100 + date[2]
            > fin[0] * 10000 + fin[1] * 100 + fin[2])) {
        fin = date;
      }
    }

    const motif = motifDe(plat);
    const emploi = EMPLOIS.some((mot) => plat.includes(mot));

    // Un régime complémentaire ne porte pas de carrière : ses points feraient
    // un revenu qui n'en est pas un, et ses années doubleraient celles de la
    // base. Mais sa ligne n'est pas perdue pour autant : elle porte la durée
    // tous régimes de l'année — « 2025 4 trim. 203,91 pts Agirc-Arrco » —, et
    // parfois un revenu en euros que la base n'a pas reporté. On lui prend donc
    // ce qui est ÉTIQUETÉ, et rien d'autre.
    // Le régime qui gouverne la ligne : celui qu'elle nomme, sinon celui de la
    // section où elle se trouve.
    const gouverne = regime !== null ? regime : section;
    const indiceSeul = gouverne !== null && gouverne.genre === "indice";
    if (indiceSeul && gouverne.code === "agirc") cadres.add(annee);
    const base = courant !== null ? courant : (indiceSeul ? premiereBase : null);
    if (base === null) {
      if (nombres.length) ignorees.push(ligne);
      continue;
    }
    // Les régimes dont relève la ligne : ceux qu'elle nomme, sinon ceux de la
    // ligne qui a ouvert son bloc. Le statut qu'elle donne à l'année est celui
    // du régime de base, que précise une complémentaire nommée avec lui.
    const regimesDeLaLigne = regime !== null ? nommes : nommesDeSection;
    let statut = base.statut;
    let precise = false;
    for (const nomme of regimesDeLaLigne) {
      const cle = `${base.code} ${nomme.code}`;
      if (PRECISIONS.has(cle)) {
        statut = PRECISIONS.get(cle);
        precise = true;
        break;
      }
    }

    const etiquetes = nombres.filter(([, unite]) => unite).map(([, unite]) => unite);
    let revenu = 0.0;
    let trimestres = null;
    // Les points de la ligne : ce n'est pas un revenu, mais le barème de leur
    // régime le dit, et l'année les garde pour qui sait le lire.
    let lus = 0.0;
    if (etiquetes.length) {
      for (const [valeur, unite] of nombres) {
        if (unite === "revenu") revenu = Math.max(revenu, valeur);
        else if (unite === "trimestre" && valeur <= TRIMESTRES_PAR_AN) {
          // Le dernier l'emporte, et jamais un cumul de carrière : « 172
          // trimestres » est un total, pas une année. Un compte de trimestres
          // est entier : « 2,5 trim. » en compte deux, et la saisie ne reçoit
          // jamais de fraction (action 161, étape 3).
          trimestres = Math.trunc(valeur);
        } else if (unite === "point") {
          lus += valeur;
        }
      }
    } else if (indiceSeul) {
      // Une ligne qui ne relève que d'un régime complémentaire et n'écrit
      // aucune unité ne dit rien qu'on sache lire : ses nombres sont des points
      // bien plus souvent que des euros.
      continue;
    } else {
      for (const [valeur] of nombres) {
        if (valeur > TRIMESTRES_PAR_AN || !Number.isInteger(valeur)) {
          revenu = Math.max(revenu, valeur);
        } else {
          // LE DERNIER l'emporte, et non le premier : les trimestres sont la
          // colonne de droite, et une année assimilée y porte « 0 4 ».
          trimestres = valeur;
        }
      }
    }
    // LA MÊME PAIE, VUE PAR DEUX CAISSES. Quand la base et la complémentaire ne
    // la voient pas tout à fait de même — une date, quelques euros —, le relevé
    // d'info-retraite (2026) la porte deux fois sous le même employeur : une
    // ligne qui ne nomme que la base, une qui ne nomme que la complémentaire.
    // Les additionner doublait le revenu de l'année. Le revenu de celle-ci se
    // tient à part, et ne rejoint l'année que si aucune ligne n'y nomme la base
    // seule : il est alors une période que la base compte sans l'écrire à part
    // — le relevé réel le montre, dont la base valide un trimestre que ses
    // propres lignes n'atteignent pas sans elle.
    const baseSeule = !indiceSeul
      && regimesDeLaLigne.some((r) => r.genre !== "indice")
      && !regimesDeLaLigne.some((r) => r.genre === "indice");
    let vu = 0.0;
    if (indiceSeul && revenu) {
      vu = revenu;
      revenu = 0.0;
    }
    if (base.genre === "points") {
      // Le nombre lu est un nombre de POINTS, pas un revenu. L'année et ses
      // trimestres se gardent, et ses points, quand aucune unité ne les dit —
      // un montant écrit en euros sur une telle ligne est une cotisation plus
      // souvent qu'un revenu, et ne se lit pas.
      if (!etiquetes.length) lus += revenu;
      revenu = 0.0;
    }
    // Les points disent l'étage qui les compte : la base, pour un régime qui
    // compte en points, sauf quand la ligne nomme sa complémentaire ; la
    // complémentaire, pour tout autre.
    const etage = base.genre === "points" && !indiceSeul
      && !plat.split(" ").some((mot) => COMPLEMENTAIRES.includes(mot))
      ? "base" : "complementaire";
    if (parLaDate && !etiquetes.length) {
      // L'année ne vient que d'une date, et aucun nombre ne porte son unité :
      // la ligne ne dit pas de carrière. Si elle nomme tout de même un régime,
      // elle ressort — c'est une ligne dont une cellule manque.
      if (regime !== null && !indiceSeul) ignorees.push(ligne);
      continue;
    }
    if (revenu === 0.0 && !vu && trimestres === null && !motif && !emploi) {
      ignorees.push(ligne);
      continue;
    }

    const montant = enEuros(revenu, annee);
    // Une année en cours d'agrégation : un relevé la coupe par employeur. `vu`
    // est le revenu des lignes qui ne nomment qu'une complémentaire, tenu à
    // part ; `baseSeule`, si une ligne de l'année ne nomme que le régime de
    // base, revenu à l'appui.
    if (!annees.has(annee)) {
      annees.set(annee, {
        revenu: 0.0, trimestres: null, statut: "", revenuDuStatut: -1.0,
        motif: null, source: "", vu: 0.0, baseSeule: false,
        // Les points des lignes de l'année, par statut et par étage, dans
        // l'ordre où elles les portent.
        points: new Map(),
      });
    }
    const cumul = annees.get(annee);
    cumul.revenu += montant;
    cumul.vu += enEuros(vu, annee);
    if (lus > 0) {
      const cle = `${statut} ${etage}`;
      cumul.points.set(cle, (cumul.points.get(cle) ?? 0.0) + lus);
    }
    if (baseSeule && montant > 0) cumul.baseSeule = true;
    if (trimestres !== null) {
      cumul.trimestres = Math.min(TRIMESTRES_PAR_AN, (cumul.trimestres ?? 0) + trimestres);
    }
    // Le statut de l'année est celui du régime qui y a porté le plus : l'année
    // d'un changement de métier relève d'un seul régime, et c'est la
    // convention que le modèle applique partout ailleurs.
    if (montant >= cumul.revenuDuStatut || !cumul.statut) {
      cumul.statut = statut;
      cumul.revenuDuStatut = montant;
    }
    precises = precises || precise;
    if (motif && !cumul.motif) cumul.motif = motif;
    if (!cumul.source) cumul.source = ligne;
    if (annee < PREMIERE_ANNEE_EN_EUROS && (revenu || vu)) francs = true;
  }

  const lues = [];
  const interruptions = [];
  const converties = [];
  const auPlafond = [];
  const sansRevenu = [];
  for (const annee of [...annees.keys()].sort((a, b) => a - b)) {
    const cumul = annees.get(annee);
    if (cumul.vu && cumul.baseSeule) vues = true;
    else if (cumul.vu) cumul.revenu += cumul.vu;
    let statut = cumul.statut;
    if (cadres.has(annee) && statut === "salarie_prive_non_cadre") {
      statut = "salarie_prive_cadre";
    }
    // UNE ANNÉE QUE LE RELEVÉ NE CHIFFRE QU'EN POINTS reçoit le revenu qu'ils
    // disent ; celle qui n'a ni montant ni points qui le disent reste à zéro,
    // et la note le dit. Une période assimilée n'est ni l'une ni l'autre.
    if (cumul.revenu <= 0 && !cumul.motif && cumul.points.size
        && revenuDesPoints !== null) {
      const converti = revenuDesPointsDeLAnnee(cumul, annee, cadres.has(annee),
        revenuDesPoints);
      if (converti !== null) {
        [cumul.revenu, statut] = converti;
        converties.push(annee);
        if (converti[2]) auPlafond.push(annee);
      }
    }
    if (cumul.revenu <= 0 && !cumul.motif) sansRevenu.push(annee);
    // Une année sans revenu n'est pas une année travaillée : le relevé y porte
    // une période assimilée, que le formulaire décrit par son motif et non par
    // une ligne de carrière à zéro euro.
    if (cumul.revenu <= 0 && cumul.motif) interruptions.push([annee, annee, cumul.motif]);
    lues.push({
      annee, statut, revenu: cumul.revenu, trimestres: cumul.trimestres,
      motif: cumul.motif, source: cumul.source,
    });
  }

  const notes = [];
  if (francs) {
    notes.push(
      "Les revenus antérieurs à 2002 ont été convertis en euros : divisés par "
      + "6,55957 pour les francs, par 655,957 pour les années antérieures à "
      + "1960, qu'un relevé porte en anciens francs.",
    );
  }
  if (cadres.size) {
    notes.push(
      "Des points Agirc figurent au relevé : les années qu'ils couvrent sont "
      + "lues comme des années de cadre.",
    );
  }
  notes.push(...regimes.filter((code) => Object.hasOwn(EMPLOIS_A_DIRE, code))
    .map((code) => EMPLOIS_A_DIRE[code]));
  if (converties.length) {
    notes.push(
      (converties.length === 1
        ? `L'année ${enClair(converties)}, que le relevé ne chiffre qu'en `
          + "points, a reçu le revenu le plus bas qui les ouvre, au barème de "
          + "son régime et de son année."
        : `Les années ${enClair(converties)}, que le relevé ne chiffre `
          + "qu'en points, ont reçu le revenu le plus bas qui les ouvre, au "
          + "barème de leur régime et de leur année.")
      + (auPlafond.length
        ? ` En ${enClair(auPlafond)}, ce sont les points du plafond du `
          + "barème : le revenu a pu le dépasser."
        : ""),
    );
  }
  if (sansRevenu.length) {
    notes.push(
      (sansRevenu.length === 1
        ? `L'année ${enClair(sansRevenu)} est lue sans revenu`
        : `Les années ${enClair(sansRevenu)} sont lues sans revenu`)
      + " : la lecture n'en a trouvé aucun au relevé, ni en euros, ni en "
      + "points qu'elle sache convertir. À compléter à la main ; à défaut, "
      + `la simulation ${sansRevenu.length === 1 ? "lui" : "leur"} prête un revenu nul.`,
    );
  }
  if (vues) {
    notes.push(
      "Une ligne qui ne nomme qu'une caisse complémentaire, l'année où une "
      + "autre ne nomme que le régime de base, redit la même paie : son "
      + "revenu n'est pas compté une seconde fois.",
    );
  }
  if (precises) {
    notes.push(
      "Une période déclarée à l'Assurance retraite et à l'Ircantec est lue "
      + "comme un emploi de contractuel de la fonction publique.",
    );
  }
  // Le relevé du régime général s'arrête au plafond ; celui qui dit porter le
  // revenu soumis à cotisations le porte entier, et la note serait fausse.
  const entier = REVENU_ENTIER.some((marqueur) => platEntier.includes(marqueur));
  if (!entier && regimes.some((code) => code === "regime_general" || code === "msa_salaries")) {
    notes.push(
      "Le revenu porté au relevé est plafonné : au-delà du plafond de la "
      + "Sécurité sociale, le salaire n'y figure pas en entier, et la "
      + "simulation lit ce que le relevé porte.",
    );
  }
  // Un relevé n'est souvent complet qu'à la liquidation : certaines périodes
  // n'entrent au compte qu'à une régularisation tardive, le plus souvent au
  // départ (DREES, Dossier solidarité et santé n° 37, 2013, encadré 1 ;
  // docs/limites/5-hors-du-modele.md). Rien, dans le document, ne dit s'il
  // l'est déjà : la note vaut pour toute carrière lue.
  if (lues.length) {
    notes.push(
      "Un relevé peut être incomplet avant le départ : certaines périodes, "
      + "comme le chômage non indemnisé, le service militaire ou le travail "
      + "à l'étranger, ne sont souvent prises en compte qu'à la demande de "
      + "retraite, et la simulation lit ce qu'il porte.",
    );
  }
  // UNE DERNIÈRE ANNÉE QUI S'ARRÊTE AVANT SON TERME. Quand la période la plus
  // tardive finit avant décembre de la dernière année lue, les mois qui suivent
  // manquent : les régimes n'avaient pas encore enregistré les droits les plus
  // récents — le relevé d'info-retraite prévient lui-même qu'ils le seront plus
  // tard —, ou ces mois n'ont pas été travaillés. La simulation compterait
  // pourtant l'année entière, au revenu de ses seuls mois, et le prolongerait
  // jusqu'au départ : la note invite à compléter. Il y faut un mois entier qui
  // manque, le modèle comptant en mois.
  if (lues.length && fin !== null && fin[0] === lues[lues.length - 1].annee
      && fin[1] < MOIS.length) {
    notes.push(
      `Le relevé s'arrête le ${dateEnClair(fin)} : les droits les plus `
      + "récents n'y sont peut-être pas encore enregistrés. La simulation "
      + "compte pourtant chaque ligne pour une année entière, sauf celle du "
      + "départ, et prolonge jusqu'à lui le revenu de la dernière. Si vous "
      + `avez travaillé depuis, ajoutez au revenu de ${fin[0]} ce que vous `
      + "avez gagné après cette date, puis une ligne par année ; sinon, "
      + "déclarez les années sans emploi dans « Interruptions ».",
    );
  }
  let moisDeNaissance = naissance ? naissance.slice(0, 7) : null;
  if (moisDeNaissance === null && nir !== null && lues.length) {
    // Le siècle, que le numéro tait, se lit dans la carrière : l'année de
    // naissance est la dernière qui finit par ces deux chiffres sans dépasser
    // la première année travaillée.
    // Ce qu'on fait du jour qui manque appartient à qui lit le mois : le site
    // le présume, et le dit ; l'estimation officielle le demande.
    const [deuxChiffres, mois] = nir;
    const premiere = lues[0].annee;
    moisDeNaissance = `${String(premiere - ((premiere - deuxChiffres) % 100)).padStart(4, "0")}`
      + `-${String(mois).padStart(2, "0")}`;
  }
  return {
    lignes: lues, interruptions: fusionner(interruptions), ignorees, regimes,
    notes, naissance, moisDeNaissance, entrees: moisDEntreeLus(lues, debuts),
  };
}


/**
 * Le mois d'entrée dans chaque statut lu, « AAAA-MM », l'année où la carrière le
 * porte pour la première fois : le début de sa première période datée, ou
 * janvier quand elle a commencé plus tôt — l'année d'avant peut être allée à un
 * autre régime. Un statut que le relevé ne date pas si tôt n'y figure pas.
 */
function moisDEntreeLus(lues, debuts) {
  const entrees = {};
  const vus = new Set();
  for (const { annee, statut, revenu, motif } of lues) {
    if (vus.has(statut) || (revenu <= 0 && motif)) continue;
    vus.add(statut);
    const rang = Math.max(debuts.get(statut) ?? Infinity, annee * 12);
    if (rang < (annee + 1) * 12) {
      entrees[statut] = `${annee}-${String((rang % 12) + 1).padStart(2, "0")}`;
    }
  }
  return entrees;
}

/**
 * Le revenu que disent les points d'une année, le statut qui le porte, et s'il
 * est au plafond d'un barème : `[revenu, statut, auPlafond]`, ou `null` s'ils
 * n'en disent aucun. Les points de chaque étage d'un même statut disent chacun
 * un revenu que l'emploi a au moins atteint : l'année prend le plus haut. Ceux
 * de deux statuts sont deux emplois, et s'ajoutent, de gauche à droite ; le
 * statut de l'année est celui qui y a porté le plus, comme partout ailleurs.
 */
function revenuDesPointsDeLAnnee(cumul, annee, cadre, convertir) {
  const parStatut = new Map();
  for (const [cle, points] of cumul.points) {
    const [lu, etage] = cle.split(" ");
    const statut = cadre && lu === "salarie_prive_non_cadre" ? "salarie_prive_cadre" : lu;
    const resultat = convertir(statut, annee, etage, points, cumul.trimestres);
    if (resultat !== null && resultat.revenu > (parStatut.get(statut)?.[0] ?? 0.0)) {
      parStatut.set(statut, [resultat.revenu, Boolean(resultat.auPlafond)]);
    }
  }
  if (!parStatut.size) return null;
  let statut = null;
  let total = 0.0;
  let plafond = false;
  for (const [code, [revenu, auPlafond]] of parStatut) {
    if (statut === null || revenu > parStatut.get(statut)[0]) statut = code;
    total += revenu;
    plafond = plafond || auPlafond;
  }
  return [total, statut, plafond];
}

/**
 * Des années, comme une phrase les écrit : « 2015 et 2016 », « 1990 à 2003 et
 * 2010 » — trois années qui se suivent font une plage.
 */
function enClair(annees) {
  const plages = [];
  for (const annee of [...annees].sort((a, b) => a - b)) {
    const derniere = plages[plages.length - 1];
    if (derniere && derniere[1] === annee - 1) {
      derniere[1] = annee;
    } else {
      plages.push([annee, annee]);
    }
  }
  const morceaux = [];
  for (const [debut, fin] of plages) {
    if (fin - debut >= 2) {
      morceaux.push(`${debut} à ${fin}`);
    } else {
      for (let annee = debut; annee <= fin; annee++) morceaux.push(String(annee));
    }
  }
  if (morceaux.length === 1) return morceaux[0];
  return `${morceaux.slice(0, -1).join(", ")} et ${morceaux[morceaux.length - 1]}`;
}

/** Une date — `[année, mois, jour]` —, comme une phrase l'écrit : « 1er mars 2019 ». */
function dateEnClair([annee, mois, jour]) {
  return `${jour === 1 ? "1er" : jour} ${MOIS[mois - 1]} ${annee}`;
}

/**
 * Recolle les années voisines de même motif en une seule plage : le champ
 * « Interruptions » du formulaire s'écrit par plages, et huit années de chômage
 * consécutives y tiennent en une ligne plutôt qu'en huit.
 */
function fusionner(interruptions) {
  const fusionnees = [];
  const triees = [...interruptions].sort((a, b) => a[0] - b[0]
    || String(a[2]).localeCompare(String(b[2])));
  for (const [debut, fin, motif] of triees) {
    const dernier = fusionnees[fusionnees.length - 1];
    if (dernier && dernier[2] === motif && dernier[1] === debut - 1) {
      dernier[1] = fin;
    } else {
      fusionnees.push([debut, fin, motif]);
    }
  }
  return fusionnees;
}

/** La saisie du formulaire : le relevé, et les interruptions. */
export function parametresDe(lecture) {
  const releve = lecture.lignes.map((ligne) => (
    `${ligne.annee}:${ligne.statut}:${arrondi(ligne.revenu)}`
    + (ligne.trimestres === null ? "" : `:${ligne.trimestres}`)
  )).join("\n");
  const interruptions = lecture.interruptions
    .map(([debut, fin, motif]) => `${debut}:${fin}:${motif}`).join(",");
  return { releve, interruptions };
}
