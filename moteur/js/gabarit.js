/**
 * Rendu HTML, sans moteur de gabarits.
 *
 * Le gabarit du site : l'en-tête, le pied, et les pièces dont ``pages.js``
 * compose les pages — nombres, champs, tableaux, graphiques. Il est écrit une
 * fois, en JavaScript, comme tout le texte du site (docs/architecture.md, § 8).
 * Le portage JavaScript n'a aucune dépendance, et on ne lui en ajoute pas une
 * pour produire quelques pages : les fonctions ci-dessous assemblent du HTML et
 * échappent systématiquement ce qui vient de l'utilisateur.
 *
 * La feuille de style n'est pas ici : ``moteur/style.css`` est sa source,
 * écrite une fois, que la page charge telle quelle et qu'aucun script ne
 * fabrique.
 *
 * L'ancien gabarit Python, ``web/gabarit.py``, se relit dans l'historique git
 * au repère `phase-7` : ses docstrings y gardent l'histoire complète des choix.
 */

import { FINE, echapper, euros, formatFixe, nombre } from "./format.js";

// Le nombre et le montant à la française servent aussi au calcul, qui les écrit
// dans ses refus : ils vivent dans `format.js`, et le gabarit les reprend tels
// quels pour ses lecteurs (action 187, étape 2).
export { euros, nombre };

export const DEPOT = "https://github.com/g-pliberal/retraitecomptenotionelle";

/**
 * Le site dont cette page est un outil. Il la sert sous `/retraite/` ; elle ne
 * charge rien de lui, et n'y renvoie que par ce lien, en pied de page, pour
 * qui a tout lu. Le bandeau n'y renvoie plus.
 */
export const SITE_PARENT = "https://partiliberalfrancais.fr/";

/**
 * L'adresse que les moteurs de recherche retiennent, celle de la copie du parti
 * (décision du 26 octobre 2026) : chaque page toute faite la nomme, sous son
 * dossier, en `<link rel="canonical">`. Le même site vit aussi sur GitHub
 * Pages ; une seule de ses deux adresses doit faire foi.
 */
export const ADRESSE_CANONIQUE = `${SITE_PARENT}retraite/`;

/** Le nom du site : celui du bandeau, et celui que portent ses aperçus de partage. */
export const NOM_DU_SITE = "Retraite à comptes notionnels";

/**
 * Le nom du parti, tel qu'il l'écrit, en tête du bandeau à côté de son logo
 * (`moteur/logo-plf.svg`) : la charte du parti, depuis le 8 novembre 2026.
 */
export const NOM_DU_PARTI = "Parti Libéral Français";

/**
 * L'aperçu d'une page collée dans un réseau social ou une messagerie. Sans
 * balises `og:`, WhatsApp, X, LinkedIn ou Facebook n'en montrent qu'un lien nu,
 * et la rubrique « Faire connaître » partage des adresses que personne ne voit.
 * Le titre et la description sont ceux de l'onglet ; l'image, la même pour les
 * neuf pages, est l'affiche de l'accueil, que `scripts/fabriquer_apercu.py`
 * dessine au format d'une grande image d'aperçu. L'adresse de la page et celle
 * de l'image sont sur la copie du parti, comme l'adresse canonique : le partage
 * renvoie au site du parti, jamais à GitHub Pages (décision du propriétaire,
 * 28 octobre 2026). L'aperçu ne s'affiche donc qu'une fois la copie refaite. Le
 * texte de remplacement de l'image dit ce qu'elle montre : il se refait avec
 * elle.
 */
export const IMAGE_APERCU = `${ADRESSE_CANONIQUE}moteur/apercu.png`;
export const LARGEUR_APERCU = 1200;
export const HAUTEUR_APERCU = 630;
export const TEXTE_APERCU = "« Chaque pension vaut ce qui a été cotisé. » Le programme "
  + "du Parti libéral français pour les retraites, et son simulateur.";

/**
 * Ce qui signe une carte exportée en image. Une image quittant le site n'a plus
 * ni barre d'adresse ni pied de page : sans ces deux lignes, elle circule sans
 * dire d'où elle vient ni qui l'a produite, et le premier qui la republie en
 * devient la source. Le compte est celui du parti sur X, tel que son site le
 * donne : @pliberalfr (décision du propriétaire, 28 octobre 2026).
 */
export const SIGNATURE = "@pliberalfr";
export const SIGNATURE_SITE = "Parti libéral français — le simulateur de retraite";

/**
 * L'adresse qu'une image emporte. Celle du site parent, et non celle de GitHub
 * Pages : c'est là que le lecteur d'un post doit atterrir. Elle vaut pour les
 * cartes de la page Partager comme pour les images composées sous un
 * graphique — une image qui circule sans adresse ne ramène personne.
 */
export const ADRESSE_SITE = "partiliberalfrancais.fr/#simulateur";

/**
 * La navigation, en deux voix : ce que l'électeur vient chercher, puis ce qui
 * permet de le vérifier, derrière une étiquette qui se voit. `LIENS` en est la
 * liste à plat, pour qui n'a besoin que des pages.
 *
 * Dix onglets de même poids ne disaient pas à l'électeur par où commencer, et
 * cinq d'entre eux ne répondaient qu'à celui qui veut vérifier. Les pages qui
 * répondent à SES questions — le programme, sa retraite, le coût, pourquoi
 * changer — restent des onglets ; celles qui PROUVENT passent derrière une
 * étiquette qui se voit, « Pour vérifier », en plus petit. Les deux autres
 * étiquettes restent DITES aux synthèses vocales, qui les lisent comme la
 * structure du menu, et le style les sort de l'écran.
 *
 * Les libellés disent ce qu'on trouve derrière : « Avantages » se lisait comme
 * les avantages de la réforme, « Risque » ne disait pas de quoi, « Trajectoire »
 * et « Cas types » étaient des mots du modèle, « Données » un mot d'ingénieur.
 */
export const GROUPES_NAVIGATION = [
  ["L'essentiel", [["/", "Programme"], ["/simuler", "Simuler"],
    ["/cout", "Coût"], ["/risque", "Pourquoi changer"]]],
  // Partager n'est ni une réponse ni une preuve : c'est ce qu'on fait APRÈS
  // avoir lu. La barre de partage de chaque graphique y renvoie déjà sans
  // passer par ici ; la page tient la liste complète des cartes, pour qui les
  // veut toutes. « Le saviez-vous ? » la rejoint le 4 octobre 2026 : douze
  // règles du système actuel, chacune une carte à publier avec sa source, et
  // non un onglet de plus en tête, que la refonte du 23 septembre a voulue à
  // quatre.
  ["Faire connaître", [["/partager", "Partager"],
    ["/saviez-vous", "Le saviez-vous ?"]]],
  // HUIT PAGES, ET NON PLUS DIX, depuis le 23 septembre 2026 : « Cumul versé »
  // redisait un dépliant des résultats, et « Sources » est devenue la fin de la
  // page Méthode. Leurs adresses mènent là où leur contenu est allé — voir
  // `ANCIENNES_ROUTES` dans `pages.js`.
  // « Les régimes de retraite » le 17 novembre 2026 (action 193) : comment marche chaque
  // caisse de retraite, pour qui veut comprendre le système avant de le juger.
  // Le nom et l'adresse sont du 22 décembre : la page a une fiche par régime.
  ["Pour vérifier", [["/regimes", "Les régimes de retraite"], ["/cas-types", "Carrières types"],
    ["/avantages", "Droits non cotisés"], ["/methode", "Méthode et sources"]]],
];

/** Le groupe dont l'étiquette SE VOIT, et dont les pages parlent plus bas. */
export const GROUPE_SECONDAIRE = "Pour vérifier";

export const LIENS = GROUPES_NAVIGATION.flatMap(([, liens]) => liens);

/** Les pages du site, dans l'ordre du bandeau : leurs routes. */
export const PAGES = LIENS.map(([chemin]) => chemin);

/**
 * Le dossier d'une page, relatif à la racine du site (action 174) : l'accueil
 * EST la racine, une page est un dossier de son nom, qui porte son
 * `index.html`. Tout serveur statique sert `cout/` sans réglage, et redirige
 * `cout` vers `cout/` : c'est ce qui permet à la copie du parti de recopier le
 * dépôt tel quel.
 */
export function dossierDe(page) {
  return page === "/" ? "" : `${page.slice(1)}/`;
}

/**
 * L'adresse relative qui mène d'une page à une autre, ou à elle-même (`./`).
 *
 * Toute page est à un niveau de la racine, sauf l'accueil, qui l'est : on
 * remonte d'un cran avant de descendre au dossier visé. Relative, parce que le
 * site vit à deux adresses — GitHub Pages et la copie du parti — sans en
 * connaître aucune, et que la même page toute faite doit servir aux deux.
 */
export function versLaPage(depuis, vers) {
  if (depuis === vers) { return "./"; }
  return `${depuis === "/" ? "" : "../"}${dossierDe(vers)}`;
}

/**
 * Les réglages de modélisation en vigueur, écrits comme une requête —
 * « indexation=prix&bascule=2030 » —, et vides tant que tout est au défaut.
 *
 * C'est un état de module, et c'en est un à dessein. Les réglages doivent
 * suivre le lecteur d'une page à l'autre, sinon la page Coût affiche d'autres
 * règles que celles qu'il vient de choisir dans le simulateur ; or `lien` est
 * appelé à plus de cinquante endroits, au fond de corps de page qui ne
 * reçoivent rien d'autre que leur contexte. Leur passer la requête à tous
 * aurait fait cinquante signatures pour une valeur qui ne change qu'une fois
 * par rendu. Elle est donc posée en UN SEUL endroit — `pages.rendre`, le point
 * d'entrée unique du rendu — et remise à zéro à chaque appel, de sorte
 * qu'aucun rendu ne peut hériter des réglages du précédent.
 */
let OPTIONS = "";

/** Fixe les réglages que porteront les liens internes. Voir `OPTIONS`. */
export function poserOptions(requete) {
  OPTIONS = requete || "";
}

/** Les réglages en vigueur, pour qui doit les écrire lui-même. */
export function options() {
  return OPTIONS;
}

/**
 * La page dont le corps s'écrit, la route d'où partent les liens relatifs.
 *
 * Un état de module, pour la même raison que `OPTIONS` : `lien` s'appelle au
 * fond de corps de page qui ne reçoivent rien d'autre que leur contexte. Il est
 * posé au même endroit, `pages.rendre`, et remis à chaque appel : une page ne
 * peut pas écrire ses liens depuis celle d'avant. L'en-tête, lui, reçoit la
 * page active en argument (`entete`) et n'en dépend pas.
 */
let PAGE = "/";

/** Fixe la page dont les liens s'écrivent ; une route inconnue vaut l'accueil. */
export function poserPage(chemin) {
  PAGE = PAGES.includes(chemin) ? chemin : "/";
}

/**
 * La largeur, en points, de la colonne où la page va s'afficher — ou `null`,
 * au large et partout où la page n'est pas sous les yeux de quelqu'un : les
 * témoins, le Python qui la lit.
 *
 * C'est un état de module pour la même raison que `OPTIONS`, et il est posé
 * au même endroit, à chaque rendu. Les graphiques en dépendent : réduit d'un
 * tiers sur un téléphone, un tracé de 720 unités y avait des textes de huit
 * pixels ; élargi à 30 rem pour qu'on les lise, il défilait dans sa boîte, et
 * la moitié de la courbe était hors de l'écran. Il se dessine désormais à la
 * largeur de la colonne qui le montre : son repère a autant d'unités qu'elle
 * a de points, et ses textes la taille que la feuille de style leur donne.
 * Au-delà de 720 points, il garde le tracé de toujours.
 */
let ECRAN = null;

/**
 * La largeur de chacun de deux tracés qu'une carte pose de front — ou `null`,
 * quand ils s'empilent : dans une colonne étroite, où chacun la prend entière,
 * et là où la page n'est sous les yeux de personne.
 *
 * Au large, les deux schémas de Sankey de la carte des flux s'empilaient à
 * 720 unités sur 1 340 pixels, pour un écran de 900 : on ne voyait jamais le
 * second avec le premier. Ils vont de front, chacun dessiné à sa moitié de la
 * carte, que la colonne donne, moins les retraits de la carte et l'écart qui
 * les sépare (`.de-front`, dans la feuille de style).
 */
let DEMI_COLONNE = null;

/**
 * La largeur d'un graphique au large, celle de sa carte — ou `null`, dans une
 * colonne étroite, que `ECRAN` donne, et là où la page n'est sous les yeux de
 * personne : il garde alors son cadre de toujours, 720 unités.
 *
 * Le graphique tenait à 720 unités sur 46 rem, les deux tiers de sa carte, sa
 * légende à droite. Il en prend toute la largeur, comme sur le site du parti
 * (action 189, étape 6), la légende dessus : étiré tel quel, ses textes de
 * treize unités en feraient vingt à l'écran. Il se dessine donc à la largeur
 * de la carte, la colonne moins ses deux retraits.
 */
let LARGE = null;

// Un graphique ne se dessine pas plus large : au bureau, où la carte fait
// 1 144 points, la feuille de style l'agrandit de quelques points. Sans cette
// borne, le dessin tout fait, de 984 unités, ne conviendrait pas à la fois à
// la carte d'un écran de 1 024 points (888) et à celle d'un bureau.
const TRACE_MAXIMAL = 1100;

/** La largeur en deçà de laquelle un tracé ne se dessine plus : 260 points. */
export const ECRAN_MINIMAL = 260;

// Le retrait d'une carte au large, de chaque côté, et l'écart entre deux
// tracés de front : 1,75 et 1,5 rem.
const RETRAIT_CARTE = 28;
const ECART_DE_FRONT = 24;
// Un tracé de front ne se dessine pas plus large que la moitié de l'image que
// compose « Partager » (`routeur.js`) : 1 200 pixels, moins deux marges de 52
// et l'écart de 32, en deux. Plus large, il y rétrécirait, et ses textes avec :
// au bureau, la feuille de style l'agrandit de quelques points.
const DEMI_COLONNE_MAXIMALE = 532;

/**
 * Ce qu'une colonne de cette largeur pose au gabarit : `[ECRAN,
 * DEMI_COLONNE, LARGE]`. La page s'en sert à chaque rendu, et `routeur.js`
 * pour savoir si une colonne qui a changé de largeur demande un nouveau dessin.
 */
export function ecransDe(largeur) {
  if (!largeur) return [null, null, null];
  if (largeur < LARGEUR_TRACE) {
    return [Math.max(ECRAN_MINIMAL, Math.floor(largeur)), null, null];
  }
  return [null,
    Math.min(DEMI_COLONNE_MAXIMALE,
      Math.floor((largeur - 2 * RETRAIT_CARTE - ECART_DE_FRONT) / 2)),
    Math.min(TRACE_MAXIMAL, Math.floor(largeur - 2 * RETRAIT_CARTE))];
}

/** Fixe la largeur de la colonne. Voir `ECRAN`, `DEMI_COLONNE` et `LARGE`. */
export function poserEcran(largeur) {
  [ECRAN, DEMI_COLONNE, LARGE] = ecransDe(largeur);
}

// -- le pré-rendu des tracés ---------------------------------------------------
//
// Une page toute faite (action 174) est écrite pour les réglages par défaut,
// avant qu'aucun écran la montre. Deux de ses pages, Coût et Droits non cotisés,
// portent des tracés que le gabarit dessine à la largeur de la colonne : ils
// sont donc dessinés deux fois, pour un téléphone et pour le large, et la
// feuille de style montre l'un ou l'autre (`.variante-etroite`,
// `.variante-large`). Le routeur laisse la page telle quand le dessin convient
// à la colonne qu'il mesure, et la redessine, moteur chargé, sinon.

/**
 * La colonne du dessin étroit : celle d'un téléphone courant, un écran de
 * 390 points moins ses deux marges de 19. Les colonnes de 330 à 410 points
 * s'en accommodent, dans la tolérance.
 */
export const ECRAN_ETROIT_PRERENDU = 360;

/**
 * La colonne du dessin large : celle d'un portable, où les schémas posés de
 * front prennent chacun 480 points. La colonne va de 720 à 1 200 points (la
 * page tient dans 80 rem, moins deux marges de 40), et ces schémas de 432 à
 * 532 : le dessin de 480 convient à tous les écrans de 1 024 points et plus.
 */
export const COLONNE_LARGE_PRERENDUE = 1040;

/** L'écart relatif au-delà duquel un dessin n'est plus à la taille de lecture. */
export const TOLERANCE_DES_TRACES = 0.12;

/**
 * Un dessin tout fait convient-il à cette colonne ? `attendue`, `demi` et
 * `large` sont ce que `ecransDe` rend de la largeur mesurée : sous 720 points,
 * le dessin étroit sert, s'il est à moins de 12 % de la colonne ; au-delà, le
 * dessin large sert, s'il est à moins de 12 % de la carte, et de la
 * demi-colonne quand la page pose des schémas de front. Sans mesure, tout
 * dessin convient.
 */
export function tracesConviennent(attendue, demi, large = null) {
  if (attendue !== null) {
    return Math.abs(attendue - ECRAN_ETROIT_PRERENDU) <= TOLERANCE_DES_TRACES * attendue;
  }
  const [, demiPrerendue, largePrerendu] = ecransDe(COLONNE_LARGE_PRERENDUE);
  if (large !== null && Math.abs(large - largePrerendu) > TOLERANCE_DES_TRACES * large) {
    return false;
  }
  if (demi === null) { return true; }
  return Math.abs(demi - demiPrerendue) <= TOLERANCE_DES_TRACES * demi;
}

/**
 * Une page toute faite convient-elle à la colonne qu'on mesure ? Oui quand rien
 * de ce qu'elle dessine n'en dépend : une page sans tracé convient à toute
 * colonne, et la demi-colonne du large ne compte que pour des schémas de front.
 */
export function dessinConvient(colonne, traces, deFront) {
  if (!traces) { return true; }
  const [attendue, demi, large] = ecransDe(colonne);
  return tracesConviennent(attendue, deFront ? demi : null, large);
}

let MARQUER_LES_TRACES = false;
const DEBUT_DE_TRACE = "<!--trace-->";
const FIN_DE_TRACE = "<!--/trace-->";

/**
 * Le générateur des pages toutes faites demande que chaque tracé soit entouré
 * de marques : c'est elles qui lui font retrouver, dans les deux rendus d'une
 * page, ce qui change d'un écran à l'autre. Elles n'existent que le temps de
 * son travail et ne sont jamais servies.
 */
export function marquerLesTraces(oui) {
  MARQUER_LES_TRACES = oui;
}

/** Un tracé, avec ses marques quand le générateur les demande. */
function trace(html) {
  return MARQUER_LES_TRACES ? `${DEBUT_DE_TRACE}${html}${FIN_DE_TRACE}` : html;
}

/** La largeur de la colonne, `null` au large. */
export function ecran() {
  return ECRAN;
}

/** La largeur d'un graphique au large, `null` ailleurs. Voir `LARGE`. */
export function large() {
  return LARGE;
}

/** La largeur d'un tracé posé de front, `null` quand ils s'empilent. */
export function demiColonne() {
  return DEMI_COLONNE;
}

/**
 * Des tracés qu'une carte compare : de front, chacun dans sa moitié, quand la
 * colonne en a la place (`DEMI_COLONNE`), l'un sous l'autre sinon. Chacun
 * garde dessous ce qui le suit, son tableau replié.
 */
export function deFront(...blocs) {
  if (DEMI_COLONNE === null) return trace(blocs.join(""));
  return trace(`<div class="de-front">${blocs.map((bloc) => `<div>${bloc}</div>`).join("")}</div>`);
}

/**
 * L'adresse d'une page depuis `depuis`, puis ce que le lecteur y porte derrière
 * le `#` : les morceaux non vides, joints par `&`. Voir `lien`.
 */
function adresseDepuis(depuis, chemin, ...morceaux) {
  const fragment = morceaux.filter(Boolean).join("&");
  return `${versLaPage(depuis, chemin)}${fragment ? `#${fragment}` : ""}`;
}

/**
 * Adresse d'une page interne, réglages de modélisation compris.
 *
 * Chaque page est un dossier (`cout/`), l'accueil la racine : l'adresse est le
 * chemin de la page, relatif à celle où le lien est posé (`../cout/`). Ce qui
 * appartient au lecteur — ses réglages, sa carrière — reste derrière le `#`, que
 * le navigateur ne transmet à aucun serveur (action 174).
 *
 * Quand le lecteur a changé un réglage, l'adresse le porte : c'est ainsi que
 * les trois pages agrégées calculent sous les règles qu'il a choisies, et non
 * sous celles par défaut. Tant qu'il n'a rien changé, il n'y a pas de `#`.
 *
 * `ancre` est la section de la page visée : un mot, qui précède les réglages
 * (`../methode/#sources&indexation=prix`). Le routeur de la page d'arrivée
 * l'ouvre ; sur la page même, `data-vers` le fait sans changer d'adresse. Le
 * lien reste une adresse que l'on peut copier.
 */
export function lien(chemin, ancre = "") {
  return adresseDepuis(PAGE, chemin, ancre, OPTIONS);
}

/**
 * L'adresse d'une page sous une requête que l'appelant écrit lui-même — la
 * carrière du lecteur, avec ses réglages —, et non sous celle de la page.
 */
export function lienAvecRequete(chemin, requete, ancre = "") {
  return adresseDepuis(PAGE, chemin, ancre, requete);
}

/**
 * L'adresse NUE d'une page, sans les réglages : la cible d'un formulaire.
 *
 * Un formulaire en `GET` écrit lui-même la requête, à partir de ses champs ;
 * le routeur la colle derrière le `#` de l'action. Une action qui porterait
 * déjà des réglages en donnerait donc deux. Les formulaires visent la page,
 * les liens visent `lien`. `ancre`, comme pour `lien`, désigne une section.
 */
export function route(chemin, ancre = "") {
  return adresseDepuis(PAGE, chemin, ancre);
}

/**
 * Les liens du bandeau, par groupe : une étiquette, puis les pages.
 *
 * L'étiquette est du texte, lu par tout le monde — pas un `aria-label` qu'une
 * synthèse vocale serait seule à entendre. Elle est petite, et se lit comme un
 * intertitre de menu.
 */
export function navigation(cheminActif = "/") {
  const liensDuGroupe = (liens) => liens.map(([chemin, libelle]) => `<a href="${adresseDepuis(cheminActif, chemin, OPTIONS)}"`
    + (chemin === cheminActif ? ' aria-current="page"' : "")
    + `>${echapper(libelle)}</a>`).join("");
  const groupe = (etiquette, liens) => {
    const entree = `<span class="etiquette">${echapper(etiquette)}</span>`;
    if (etiquette !== GROUPE_SECONDAIRE) {
      return `<span class="groupe">${entree}`
        + `<span class="liens">${liensDuGroupe(liens)}</span></span>`;
    }
    // SUR UN TÉLÉPHONE, LE GROUPE SE REPLIE DERRIÈRE UN BOUTON. Ses liens y
    // prenaient deux rangées de plus, avant même le titre de la page : quatre
    // rangées d'onglets au total (23 septembre 2026). Le bouton porte le nom
    // du groupe et son état, et n'existe qu'à l'écran étroit ; au-delà,
    // l'étiquette reste un texte et les liens restent sous les yeux. Le groupe
    // s'ouvre de lui-même quand la page courante en est.
    const ouvert = liens.some(([chemin]) => chemin === cheminActif);
    const bouton = '<button type="button" class="deplier" '
      + `aria-expanded="${ouvert ? "true" : "false"}" `
      + `aria-controls="pages-a-verifier">${echapper(etiquette)}`
      + `${icone("chevron-down")}</button>`;
    return `<span class="groupe secondaire">${entree}${bouton}`
      + '<span class="liens" id="pages-a-verifier">'
      + `${liensDuGroupe(liens)}</span></span>`;
  };
  return GROUPES_NAVIGATION.map(([etiquette, liens]) => groupe(etiquette, liens))
    .join("");
}

/**
 * Bandeau de tête, précédé du lien d'évitement.
 *
 * Le lien d'évitement est le premier élément parcouru au clavier. Le repère de
 * navigation porte un nom : une page peut en compter plusieurs, et
 * « navigation » tout court ne dit pas laquelle on parcourt.
 */
export function entete(cheminActif = "/") {
  // La marque du parti : son logo, relatif à la page comme tout lien du
  // gabarit, son nom, puis celui du site. Le logo est décoratif, le nom écrit
  // à côté le dit.
  // Sur un téléphone, la navigation entière se replie derrière « Menu » : même
  // repliée, la seconde voix laissait au bandeau collé trois rangées avant le
  // titre (5 novembre 2026). Fermé sur chaque page ; au-delà de l'écran
  // étroit, le bouton n'est pas affiché. Il porte les trois traits du menu
  // du site du parti, et le mot à côté, que le plus petit écran ne laisse
  // qu'aux synthèses vocales (9 novembre 2026).
  // Entre la marque et le menu, le bouton « Affichage » du site du parti : il
  // ouvre le panneau des réglages (`panneauAffichage`), que la page porte hors
  // de cet en-tête — le routeur récrit l'en-tête à chaque rendu, et un panneau
  // ouvert n'y survivrait pas.
  return `<a class="evitement" href="#contenu">Aller au contenu</a>
<header class="bandeau"><div class="interieur">
  <p class="nom"><a href="${adresseDepuis(cheminActif, "/", OPTIONS)}"><img class="logo" src="${cheminActif === "/" ? "" : "../"}moteur/logo-plf.svg" alt="" width="566" height="378"><span class="marque"><span class="parti">${NOM_DU_PARTI}</span><span class="site">${NOM_DU_SITE}</span></span></a></p>
  <button type="button" class="affichage" aria-haspopup="dialog" aria-controls="affichage">${icone("settings")}<span>Affichage</span></button>
  <button type="button" class="menu" aria-expanded="false" aria-controls="navigation">${icone("menu")}<span>Menu</span></button>
  <nav id="navigation" aria-label="Navigation principale">${navigation(cheminActif)}</nav>
</div></header>`;
}

/**
 * Où le navigateur du lecteur garde ses réglages d'affichage : son stockage
 * local, sous cette clé, à côté de la saisie du simulateur. Le script d'en-tête
 * de `moteur/page.html` la lit avant la première peinture, le routeur l'écrit.
 */
export const MEMOIRE_AFFICHAGE = "retraite-notionnelle.affichage";

/**
 * Les réglages du panneau « Affichage », repris du site « Fonction publique :
 * les chiffres » du parti, sans son thème sombre (décision du 9 novembre
 * 2026) : la taille du texte, la police très lisible, l'espacement. Le premier
 * choix de chacun est celui du site tel qu'il s'ouvre ; un autre se pose sur
 * `<html>`, en attribut `data-<nom>`, et la feuille de style fait le reste.
 */
export const REGLAGES_AFFICHAGE = [
  { nom: "taille", titre: "Taille du texte",
    choix: [["normal", "Normale"], ["grand", "Grande"], ["tres-grand", "Très grande"]] },
  { nom: "police", titre: "Police de caractères",
    choix: [["standard", "Standard"], ["lisible", "Très lisible"]] },
  { nom: "interligne", titre: "Espacement du texte",
    choix: [["normal", "Normal"], ["large", "Aéré"]] },
];

/**
 * Le panneau « Affichage » : un dialogue, que le bouton du bandeau ouvre. Il
 * est écrit sur ses valeurs par défaut ; le routeur y coche, en l'ouvrant, ce
 * que le lecteur a retenu. Ce qu'il dit de ces choix est vrai : ils ne vont
 * que dans le stockage local du navigateur (`MEMOIRE_AFFICHAGE`).
 */
export function panneauAffichage() {
  const reglage = ({ nom, titre, choix }) => `<fieldset><legend>${titre}</legend>`
    + `<div class="pastilles">${choix.map(([valeur, texte], rang) => "<label>"
      + `<input type="radio" name="${nom}" value="${valeur}"${rang ? "" : " checked"}>`
      + `${texte}</label>`).join("")}</div></fieldset>`;
  // Un clic sur le fond le ferme : `closedby="any"`, que le navigateur tient
  // seul. Là où l'attribut manque, le routeur prend le relais ; le contenu tient
  // pour cela dans une boîte à lui, et un clic sur le dialogue lui-même est
  // alors un clic sur le fond.
  return `<dialog id="affichage" closedby="any" aria-labelledby="titre-affichage"><div class="reglages">
<div class="tete"><h2 id="titre-affichage">Affichage</h2><button type="button" data-fermer>Fermer</button></div>
${REGLAGES_AFFICHAGE.map(reglage).join("\n")}
<p><button type="button" data-retablir>Rétablir les réglages par défaut</button></p>
<p class="ou">Ces choix restent dans votre navigateur : rien n'en sort.</p>
</div></dialog>`;
}

/**
 * Le bloc de tête d'une page : sur-titre, grand titre, chapeau.
 *
 * C'est l'unité qui fait de chaque page une affiche, et elle est la même
 * partout pour que les huit se reconnaissent comme un seul site.
 *
 * - le SUR-TITRE, deux ou trois mots adoucis, dit où l'on est. Le titre ne
 *   le dit plus : c'est devenu une phrase, et une phrase ne se repère pas
 *   dans une barre d'onglets ;
 * - le TITRE est le `<h1>` de la page — le seul, depuis que le nom du site a
 *   cédé la place. Il est en serif et en casse de phrase depuis le
 *   5 novembre 2026 : c'est sa taille qui le hiérarchise, non plus des
 *   capitales. Jamais de capitales écrites dans le texte : certaines synthèses
 *   vocales épellent lettre à lettre un mot écrit en majuscules ;
 * - le CHAPEAU, en serif, est la seule chose que lira celui qui ne lit que
 *   deux lignes.
 *
 * `titre` et `chapeau` sont du HTML : ils portent les passages en or, les liens
 * et les mots du glossaire. `surtitre` est du texte.
 */
export function affiche(surtitre, titre, chapeau, actions = []) {
  // Les boutons d'action, sous le chapeau, comme sur le site du parti : le
  // premier en safran, les suivants au filet blanc (action 189, étape 5).
  const boutons = actions.length
    ? `<p class="actions">${actions.map(([libelle, adresse], rang) => (
      `<a class="bouton${rang ? " clair" : ""}" href="${adresse}">${libelle}</a>`)).join("")}</p>`
    : "";
  return `<div class="affiche"><p class="surtitre">${echapper(surtitre)}</p>`
    + `<h1>${titre}</h1><p class="chapeau">${chapeau}</p>${boutons}</div>`;
}

/**
 * Une tranche de la page : une section du corps, bande qui va d'un bord à
 * l'autre de l'écran. Une tranche sur deux est `alt`, sur le ton d'appui,
 * comme les `.section--alt` du site du parti (action 189, étape 5). La feuille
 * de style l'étend par son `::before` : la page ne déborde pas.
 */
export function tranche(corps, alt = false) {
  return `<div class="tranche${alt ? " alt" : ""}">${corps}</div>`;
}

/**
 * Pied de page.
 *
 * Il porte ce que le lecteur doit savoir avant de citer un chiffre : d'où vient
 * le modèle, sous quelle licence, en quelle unité il compte, et qu'il ne vaut
 * pas relevé de carrière.
 *
 * Il ne porte AUCUNE mention légale. Le site qui accueille le simulateur —
 * partiliberalfrancais.fr — édite et héberge la page ; l'identification de
 * l'éditeur, la politique de données personnelles et la déclaration
 * d'accessibilité sont les siennes, et deux déclarations concurrentes valent
 * moins qu'une.
 *
 * Depuis le 9 novembre 2026, il se range comme celui du site du parti : une
 * bande pétrole foncé d'un bord à l'autre, trois colonnes sous leur titre —
 * le site et ce qu'il ne vaut pas, le modèle ouvert, ce qu'il faut savoir
 * avant de citer un chiffre —, puis le pont vers le site du parti. Il dit ce
 * qu'il disait. La liste des pages n'y est pas recopiée : le bandeau, collé en
 * haut de l'écran, la tient sous les yeux, et le pied ne dépend pas de la page.
 */
export function pied() {
  return typographier(`<footer>
<div class="interieur">
  <div class="colonnes">
    <div class="colonne"><h2>${NOM_DU_SITE}</h2>
    <p><strong>Ce simulateur n'a aucune valeur officielle.</strong> Il n'émane
    d'aucune caisse et ne vaut ni relevé de carrière, ni estimation de vos droits.
    Seule votre caisse fait foi
    (<a href="https://www.info-retraite.fr/">info-retraite.fr</a>).
    Comment marche chaque régime : <a href="${route("/regimes")}">les régimes de retraite</a>.</p></div>
    <div class="colonne"><h2>Modèle ouvert</h2>
    <p>Code et données sur <a href="${DEPOT}">GitHub</a> (code sous licence
    Apache 2.0, infographies et textes sous
    <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.fr">CC BY-SA 4.0</a>).</p></div>
    <div class="colonne"><h2>Avant de citer un chiffre</h2>
    <p>Pensions et salaires s'affichent au net ou au brut, à votre choix, par la
    bascule « Montants » ; le tout en euros constants de l'année de référence.
    Les séries d'avant 1950 et les paramètres de régime restent saisis à la main :
    <a href="${DEPOT}/blob/main/docs/limites.md">lire les limites</a>.</p></div>
  </div>
  <p class="retour-site">Un outil du <a href="${SITE_PARENT}" target="_top">Parti libéral français</a>.</p>
</div>
</footer>`);
}

// -- fragments ---------------------------------------------------------------

/**
 * Montant en euros ET en centimes.
 *
 * L'unité des PENSIONS, parce que c'est celle que la caisse verse : depuis le
 * 1er décembre 1986, les prestations de vieillesse sont payées « sur un montant
 * non arrondi (y compris les centimes) » — décrets n° 86-130 et 86-131 du
 * 28 janvier 1986, circulaire Cnav 49/86 du 25 juin 1986. La règle d'arrondi qui
 * la précédait — total trimestriel porté au multiple de 50 centimes supérieur,
 * loi n° 50-147 du 3 février 1950 — a été supprimée à cette date. Afficher
 * l'euro rond laissait croire à un arrondi que le droit ne fait pas.
 */
export function eurosCentimes(montant) {
  return `${nombre(montant, 2)}${FINE}€`;
}

export function pourcentage(valeur, signe = false, decimales = 1) {
  let texte = nombre(valeur * 100, decimales);
  if (signe && valeur >= 0) {
    texte = `+${texte}`;
  }
  return `${texte}${FINE}%`;
}

/**
 * Un montant en millions d'euros, écrit en milliards à la précision qui se lit :
 * une décimale sous dix milliards, aucune au-dessus — « 5,1 Md € », « 422 Md € ».
 *
 * C'est l'unité où une part du PIB se dit en euros, partout sur le site : la
 * part porte la précision, les milliards l'ordre de grandeur. Le seuil est posé
 * sur la valeur NON arrondie, à 9,95 milliards, pour qu'aucun montant ne
 * s'écrive « 10,0 ». `signe` écrit le « + » des montants positifs, pour
 * accompagner une part qui le porte.
 */
export function milliards(millions, signe = false) {
  const decimales = Math.abs(millions) < 9950.0 ? 1 : 0;
  let texte = nombre(millions / 1000, decimales);
  if (signe && millions >= 0) {
    texte = `+${texte}`;
  }
  return `${texte}${FINE}Md${FINE}€`;
}

const GROUPES = /\d{1,3}(?:,\d{3})+(?:\.\d+)?/g;
const DECIMAL = /\d+\.\d+/g;
const AVANT_POURCENT = /(\d)%/g;

/** Ce que la typographie française ne touche pas : le code, et ce qui s'exécute. */
const HORS_TYPOGRAPHIE = /(<(script|style|pre|code|textarea)\b[\s\S]*?<\/\2>|<[^>]*>)/;

/**
 * Compose le texte d'une page à la française : une espace fine insécable
 * avant « ? », « ! », « ; » et « % », une espace insécable avant « : » et à
 * l'intérieur des guillemets. Le texte des pages s'écrit avec des espaces
 * ordinaires, et « ? » partait seul au début de la ligne suivante
 * (5 novembre 2026). Seul le texte change : ni les balises et leurs
 * attributs, ni le code, le JSON et les scripts.
 */
export function typographier(html) {
  return html.split(HORS_TYPOGRAPHIE).map((morceau, rang) => {
    // `split` rend, pour chaque balise trouvée, la balise puis le nom de
    // l'élément qu'elle ouvre : un morceau sur trois seulement est du texte.
    if (rang % 3 !== 0) { return rang % 3 === 1 ? morceau : ""; }
    return morceau
      .replace(/[ \t\n]+([?!;])/g, `${FINE}$1`)
      .replace(/(\d)[ \t\n]+%/g, `$1${FINE}%`)
      .replace(/[ \t\n]+:/g, " :")
      .replace(/«[ \t\n]+/g, "« ")
      .replace(/[ \t\n]+»/g, " »");
  }).join("");
}

/**
 * Convertit les nombres à l'anglaise produits par le moteur.
 *
 * « 17,542 € × rendement 6.00% » devient « 17 542 € × rendement 6,00 % ». Le
 * moteur formate ses libellés de calcul pour un terminal ; la page web les
 * présente à un lecteur francophone, pour qui « 17,542 » se lit 17,5.
 */
export function franciser(texte) {
  return texte
    .replace(GROUPES, (trouve) => trouve.replace(/,/g, FINE))
    .replace(DECIMAL, (trouve) => trouve.replace(".", ","))
    .replace(AVANT_POURCENT, `$1${FINE}%`);
}

/**
 * Un complément d'information, sous un point d'interrogation.
 *
 * Même mécanique que `mot` — un bouton, une bulle, le basculement en écoute
 * déléguée dans `routeur.js` —, mais l'ancre n'est pas un mot de la phrase :
 * c'est un appel, posé après un titre ou un libellé de champ. Ce qui est
 * nécessaire pour remplir un champ ou lire un chiffre reste écrit ; ce qui
 * explique, nuance ou justifie tient ici, et ne s'ouvre que si on le demande.
 *
 * `sujet` nomme le bouton pour qui ne voit pas le point d'interrogation : c'est
 * son seul nom accessible. `texte` est du HTML, mais du HTML de PHRASE — la
 * bulle est un `<span>`, où un `<p>` ne serait pas valide.
 */
export function bulle(sujet, texte) {
  return '<span class="mot"><button type="button" class="terme appel" '
    + `aria-expanded="false" aria-label="${echapper(sujet)}">`
    + `${icone("circle-help")}</button>`
    + `<span class="bulle" role="note" popover>${texte}</span></span>`;
}

/**
 * Le glossaire du site : un mot de spécialiste, sa définition en une ou deux
 * phrases de français courant, sans renvoi obligé vers la page Méthode.
 *
 * Il existe pour qu'un terme soit défini UNE fois et de la même façon partout
 * où il reparaît — « répartition » se définissait en deux endroits, avec deux
 * textes. Un mot qui manque ici ne peut pas être posé par `terme`.
 *
 * Aucun chiffre qui bouge n'y figure : un plafond, une durée requise ou un taux
 * de décote écrit ici dériverait sans que rien ne le recoupe, et un test y
 * veille. Les définitions que les pages emploient sont figées avec elles, dans
 * leurs témoins.
 */
export const GLOSSAIRE = Object.freeze({
  "compte notionnel":
    "Un compte virtuel à votre nom, où chaque cotisation versée est "
    + "inscrite. Au départ en retraite, le total est divisé par le nombre "
    + "d'années qu'il vous reste à vivre en moyenne : c'est la pension. Rien "
    + "n'est placé — c'est toujours la répartition, mais la règle de calcul "
    + "change.",
  "répartition":
    "Les cotisations d'aujourd'hui paient les pensions d'aujourd'hui. Rien "
    + "n'est mis de côté : chaque euro prélevé sur une fiche de paie est "
    + "reversé aussitôt à un retraité.",
  "part du PIB":
    "Le PIB, c'est tout ce que la France produit en un an. En « part du "
    + "PIB », on demande : sur 100 € produits, combien vont aux retraites ? "
    + "C'est la seule façon de comparer 1959 et 2070, l'euro n'ayant pas la "
    + "même valeur.",
  "trimestres":
    "L'unité dans laquelle le système actuel compte une carrière : quatre "
    + "par année pleine, et un trimestre est acquis dès qu'on a gagné dans "
    + "l'année l'équivalent de 150 heures au SMIC. Il en faut un nombre fixé "
    + "par génération pour partir sans décote.",
  "durée d'assurance":
    "Le nombre de trimestres qu'une carrière a validés, cotisés ou non : "
    + "c'est elle que le système actuel compare à la durée exigée de votre "
    + "génération pour servir la pension entière.",
  "décote":
    "La réduction appliquée à toute la pension quand on part avant "
    + "d'avoir la durée exigée, tant qu'on n'a pas atteint l'âge du taux "
    + "plein. Elle se compte par trimestre manquant.",
  "surcote":
    "La majoration accordée pour chaque trimestre travaillé au-delà de "
    + "l'âge légal, une fois la durée exigée atteinte.",
  "taux plein":
    "Le taux de pension entier, sans décote : on l'obtient avec la durée "
    + "exigée, ou à l'âge où la décote s'annule quelle que soit la durée.",
  "salaire de référence":
    "Le salaire sur lequel le système actuel calcule la pension : la "
    + "moyenne des 25 meilleures années au régime général (24 pour le "
    + "parent d'un enfant, 23 à partir de deux, depuis septembre 2026), le "
    + "dernier traitement dans la fonction publique.",
  "table de conversion":
    "La table qui dit combien d'années il reste à vivre, en moyenne, à un "
    + "retraité de votre génération à l'âge du départ. Unisexe : la même "
    + "pour les femmes et les hommes, bien qu'elles vivent plus longtemps — "
    + "un choix de non-discrimination, comme dans le système actuel. Par "
    + "niveau de vie, en revanche : celle du vingtile où votre salaire vous "
    + "place, d'après l'INSEE, parce que qui gagne plus vit plus longtemps.",
  "taux de remplacement":
    "La première pension rapportée au dernier revenu d'activité : 60 % "
    + "veut dire que la pension vaut 60 % de ce que vous gagniez juste avant "
    + "de partir. Les deux termes sont pris dans la MÊME unité : deux "
    + "bruts, ou deux nets là où la page affiche des nets.",
  "assiette déplafonnée":
    "L'assiette est la part du revenu sur laquelle on cotise. Déplafonnée "
    + ": on cotise sur tout le revenu, sans le plafond au-delà duquel le "
    + "régime général cesse de compter.",
  "statut d'affiliation":
    "Ce que vous êtes aux yeux des caisses — salarié du privé, "
    + "fonctionnaire, artisan, agent de la SNCF… — et qui décide à quels "
    + "régimes vous cotisez, donc à quel taux et sous quelle règle. Vous ne "
    + "choisissez pas vos régimes : ils découlent de ce statut.",
  "régime intégré":
    "Un régime qui verse une seule pension, tenant lieu à la fois de "
    + "retraite de base et de retraite complémentaire : celui des "
    + "fonctionnaires, et ceux des régimes spéciaux — SNCF, RATP, industries "
    + "électriques et gazières… Aucune complémentaire ne s'y ajoute ; les "
    + "fonctionnaires ont seulement, à part, une retraite additionnelle, le "
    + "RAFP.",
  "âge de référence":
    "L'âge auquel la pension du régime général est servie entière quelle "
    + "que soit la durée cotisée. Le simulateur ne s'en sert que pour "
    + "convertir en capital les droits acquis avant la bascule, dans les "
    + "scénarios 3 et 5 : partir avant, c'est convertir ces droits comme si "
    + "l'on partait à cet âge.",
  "coefficient de conversion":
    "Le nombre par lequel le capital du compte est divisé pour obtenir la "
    + "pension annuelle : le nombre d'années qu'il reste à vivre en moyenne "
    + "à votre âge de départ, corrigé de la revalorisation à venir des "
    + "pensions. Plus on part tard, plus il est petit, plus la pension est "
    + "forte.",
  "capital notionnel":
    "Le total du compte au jour du départ : toutes les cotisations "
    + "inscrites, revalorisées année après année. Virtuel : aucune somme "
    + "n'est placée, le chiffre ne sert qu'au calcul de la pension.",
  "coefficient d'équilibre":
    "Le facteur commun qui, chaque année, ramènerait toutes les pensions "
    + "à ce que les cotisations permettent de payer : au-dessus de 1 il en "
    + "reste, en dessous il en manque. Le modèle le calcule mais ne "
    + "l'applique pas aux pensions affichées.",
  "part patronale":
    "La cotisation que l'employeur verse pour vous, en plus de celle "
    + "retenue sur votre salaire. Elle ne figure pas sur le net, mais elle "
    + "est bien prélevée sur votre travail.",
  "indexation":
    "La règle qui revalorise chaque année le compte, puis la pension : sur "
    + "les prix, sur les salaires, sur la masse des salaires… Le choix pèse "
    + "lourd sur quarante ans de carrière.",
  "garantie vieillesse":
    "Le plancher de la proposition : à partir de 65 ans, ce qui manque "
    + "pour l'atteindre est versé, payé par l'impôt. Il regarde votre seule "
    + "pension, jamais celle du conjoint.",
  "coût du travail":
    "Ce que votre emploi coûte à votre employeur : votre salaire brut, "
    + "plus les cotisations qu'il verse par-dessus, moins l'allègement dont "
    + "il bénéficie sur les bas salaires. C'est le montant qui ne change pas "
    + "quand on déplace une cotisation.",
});

/**
 * Un mot du glossaire, tel qu'il se lit dans la phrase. `cle` est l'entrée du
 * glossaire quand le mot s'écrit autrement ; un mot absent est une faute de
 * programme, et lève.
 */
export function terme(motAffiche, cle = "") {
  const entree = cle || motAffiche;
  if (!(entree in GLOSSAIRE)) {
    throw new Error(`mot absent du glossaire : ${entree}`);
  }
  return mot(motAffiche, GLOSSAIRE[entree]);
}

/**
 * Un champ, son libellé, son aide courte et, s'il en faut, sa bulle.
 *
 * `aide` tient en une ligne sous le libellé : c'est ce qu'il faut savoir pour
 * remplir le champ. `complement` est tout le reste — la raison, la nuance, la
 * source —, qui s'ouvre sous un point d'interrogation.
 */
export function champ(nom, libelle, valeur, aide = "", type = "text", attributs = {},
  complement = "") {
  const supplement = Object.entries(attributs)
    .map(([cle, val]) => ` ${cle.replace(/_+$/, "").replace(/_/g, "-")}="${echapper(val)}"`)
    .join("");
  const aideHtml = aide ? `<span class="aide">${echapper(aide)}</span>` : "";
  const appel = complement ? bulle(`${libelle} : en savoir plus`, complement) : "";
  return `<div><label for="${nom}">${echapper(libelle)}${appel}${aideHtml}</label>`
    + `<input type="${type}" id="${nom}" name="${nom}" `
    + `value="${echapper(valeur)}"${supplement}></div>`;
}

/**
 * Une date, saisie au calendrier du navigateur.
 *
 * `type="date"` et non `type="month"` : le modèle ne descend pas sous le mois,
 * et « month » serait donc le champ juste — mais Firefox et Safari ne savent
 * pas l'ouvrir, ils le rendent en texte brut où il faut écrire « 1975-03 » à
 * la main. « date » ouvre le même calendrier partout, et le navigateur l'écrit
 * dans la langue du lecteur : « 15/03/1975 » ici.
 *
 * Le jour ne sert à rien au calcul, qui compte en mois : celui de la naissance
 * est gardé tel qu'il est saisi, parce qu'une date de naissance est une date
 * et non un mois ; ceux des dates de carrière sont ramenés au premier du mois,
 * où le droit place toute prise d'effet.
 *
 * `calcul` est ce que la date vaut en âge — « soit 64 ans et 7 mois » : ce que
 * disaient les champs d'âge qu'elle remplace. Il est écrit au rendu et refait
 * à chaque frappe par le script de la page ; `aria-describedby` le rattache au
 * champ, faute de quoi il ne serait lu par personne.
 */
export function champDate(nom, libelle, valeur, aide = "", calcul = "", attributs = {},
  complement = "") {
  const supplement = Object.entries(attributs)
    .map(([cle, val]) => ` ${cle.replace(/_+$/, "").replace(/_/g, "-")}="${echapper(val)}"`)
    .join("");
  const aideHtml = aide ? `<span class="aide">${echapper(aide)}</span>` : "";
  const appel = complement ? bulle(`${libelle} : en savoir plus`, complement) : "";
  const decrit = calcul ? ` aria-describedby="${nom}-calcul"` : "";
  const calculHtml = calcul
    ? `<span class="calcul" id="${nom}-calcul" aria-live="polite">`
      + `${echapper(calcul)}</span>`
    : "";
  return `<div><label for="${nom}">${echapper(libelle)}${appel}${aideHtml}</label>`
    + `<input type="date" id="${nom}" name="${nom}" `
    + `value="${echapper(valeur)}"${decrit}${supplement}>${calculHtml}</div>`;
}

/**
 * Un champ de plusieurs lignes — le relevé de carrière, et lui seul.
 *
 * Une ligne par année : un `<input>` en donnerait une seule, où le relevé se
 * replierait en un ruban illisible. Le contenu est ÉCHAPPÉ comme partout
 * ailleurs, et posé sans espace autour : un `<textarea>` rend tout ce qu'il
 * contient, jusqu'au retour à la ligne qui suivrait la balise ouvrante.
 */
export function zone(nom, libelle, valeur, aide = "", lignes = 8, attributs = {}) {
  const supplement = Object.entries(attributs)
    .map(([cle, val]) => ` ${cle.replace(/_+$/, "").replace(/_/g, "-")}="${echapper(val)}"`)
    .join("");
  const aideHtml = aide ? `<span class="aide">${echapper(aide)}</span>` : "";
  return `<div><label for="${nom}">${echapper(libelle)}${aideHtml}</label>`
    + `<textarea id="${nom}" name="${nom}" rows="${lignes}"${supplement}>`
    + `${echapper(String(valeur))}</textarea></div>`;
}

/**
 * Un champ que le formulaire porte sans le montrer.
 *
 * Sert à ce que le formulaire renvoie un réglage qui ne se change pas dans le
 * formulaire mais par un lien — l'unité de saisie des salaires : la changer
 * convertit les montants, ce qu'un menu HTML ne sait pas faire.
 */
export function cache(nom, valeur) {
  return `<input type="hidden" name="${nom}" value="${echapper(String(valeur))}">`;
}

/**
 * Un menu déroulant. Une option est `[code, texte]`, ou
 * `[code, texte, disponible]`, ou `[code, texte, disponible, attributs]`. Une
 * option indisponible est rendue `disabled` — grisée, et impossible à
 * choisir — SAUF si elle est la sélection : un navigateur n'envoie pas la
 * valeur d'une option choisie mais désactivée, et la saisie repartirait sur
 * le statut par défaut sans que rien ne le dise. Le refus, lui, se fait au
 * calcul. `suite` est ce qui se lit sous le menu, déjà en HTML.
 */
export function liste(nom, libelle, options, selection, aide = "", attributs = {},
  complement = "", suite = "") {
  const supplement = Object.entries(attributs)
    .map(([cle, val]) => ` ${cle.replace(/_+$/, "").replace(/_/g, "-")}="${echapper(val)}"`)
    .join("");
  const optionHtml = (option) => {
    const [code, texte] = option;
    const disponible = option.length > 2 ? option[2] : true;
    const propres = Object.entries(option.length > 3 ? option[3] : {})
      .map(([cle, val]) => ` ${cle}="${echapper(String(val))}"`)
      .join("");
    return `<option value="${echapper(code)}"`
      + (code === selection ? " selected" : "")
      + (disponible || code === selection ? "" : " disabled")
      + propres
      + `>${echapper(texte)}</option>`;
  };
  // Une entrée `[libelle, [options]]` — dont le second élément est une LISTE
  // et non un texte — est un groupe, rendu sous un `<optgroup>`.
  const choix = options.map((option) => (
    Array.isArray(option[1])
      ? `<optgroup label="${echapper(option[0])}">`
        + option[1].map(optionHtml).join("") + "</optgroup>"
      : optionHtml(option)
  )).join("");
  const aideHtml = aide ? `<span class="aide">${echapper(aide)}</span>` : "";
  const appel = complement ? bulle(`${libelle} : en savoir plus`, complement) : "";
  return `<div><label for="${nom}">${echapper(libelle)}${appel}${aideHtml}</label>`
    + `<select id="${nom}" name="${nom}"${supplement}>${choix}</select>${suite}</div>`;
}

/** Cellule de tableau portant une teinte de fond proportionnelle à sa valeur. */
export class Cellule {
  constructor(html, intensite = 0.0) {
    this.html = html;
    this.intensite = intensite;
  }

  style() {
    if (!this.intensite) {
      return "";
    }
    // Teintes calibrées pour rester lisibles sur fond clair comme sur fond
    // sombre : rouge = pension plus faible, vert-de-gris = pension plus forte.
    const couleur = this.intensite < 0 ? "162, 71, 46" : "90, 116, 80";
    const alpha = Math.min(Math.abs(this.intensite), 1.0) * 0.3;
    return ` style="background: rgba(${couleur}, ${formatFixe(alpha, 2)})"`;
  }
}

/**
 * Tableau de données.
 *
 * `titre` devient le `<caption>`. Sans lui, un lecteur d'écran qui arrive sur
 * la grille annonce « tableau, 4 colonnes, 41 lignes » et rien de plus : il
 * faut en sortir pour deviner ce qu'elle contient. Il nomme aussi la zone
 * défilante, qui porte `tabindex` afin d'être atteignable au clavier là où le
 * tableau dépasse la largeur de l'écran.
 *
 * `enteteDeLigne` promeut la première cellule de chaque ligne en
 * `<th scope="row">`. C'est ce qui permet à la synthèse vocale d'annoncer
 * « Cnav, 2019, 89,4 » plutôt que trois nombres nus : sans en-tête de ligne,
 * une cellule lue au hasard dans la grille n'est rattachée à rien.
 */
export function tableau(entetes, lignes, classesColonnes = null, titre = "",
                        enteteDeLigne = false, attributsLignes = null,
                        triable = false, identifiant = "") {
  const classes = classesColonnes || entetes.map(() => "");
  // `triable` fait de chaque en-tête un bouton que le routeur (`routeur.js`)
  // écoute ; `attributsLignes` pose sur chaque `<tr>` ce que le filtre lit.
  const tete = entetes.map((intitule, i) => `<th class="${classes[i]}" scope="col">`
    + (triable
      ? `<button type="button" class="tri" data-colonne="${i}">${echapper(intitule)}</button>`
      : echapper(intitule))
    + "</th>").join("");
  const attributs = attributsLignes || lignes.map(() => ({}));
  const cellule = (valeur, classe, premiere) => {
    const balise = premiere && enteteDeLigne ? "th" : "td";
    const portee = balise === "th" ? ' scope="row"' : "";
    return `<${balise} class="${classe}"${portee}`
      + (valeur instanceof Cellule ? valeur.style() : "")
      + ">"
      + (valeur instanceof Cellule ? valeur.html : valeur)
      + `</${balise}>`;
  };
  const corps = lignes.map((ligne, rang) => "<tr"
    + Object.entries(attributs[rang])
      .map(([cle, val]) => ` ${cle}="${echapper(String(val))}"`).join("")
    + `>${
      ligne.slice(0, classes.length)
        .map((valeur, i) => cellule(valeur, classes[i], i === 0)).join("")
    }</tr>`).join("");
  const legendeHtml = titre ? `<caption><span>${echapper(titre)}</span></caption>` : "";
  const nom = titre ? ` role="region" aria-label="${echapper(titre)}"` : "";
  const cible = identifiant ? ` id="${echapper(identifiant)}"` : "";
  return `<div class="defilant" tabindex="0"${nom}><table${cible}>${legendeHtml}`
    + `<thead><tr>${tete}</tr></thead>`
    + `<tbody>${corps}</tbody></table></div>`;
}

/**
 * Les phrases qu'un tableau ne peut pas porter dans ses cellules.
 *
 * Elles tenaient jusqu'ici dans un attribut `title`, c'est-à-dire nulle part :
 * une infobulle de survol ne s'ouvre ni au clavier, ni au doigt, ni sous une
 * synthèse vocale. Sorties du tableau, elles se lisent dans tous les cas.
 */
/**
 * Ce qu'un niveau de fiabilité s'appelle sous les yeux du lecteur. Les clés —
 * « estimee », « certifiee » — voyagent dans les attributs de filtre et les
 * adresses, sans accent parce que ce sont des identifiants ; à l'écran, un
 * badge « ESTIMEE » se lisait comme une faute.
 */
const FIABILITE_EN_CLAIR = {
  estimee: "estimée", moyenne: "moyenne", haute: "haute", certifiee: "certifiée",
};

export function fiabiliteEnClair(niveau) {
  const cle = String(niveau);
  return FIABILITE_EN_CLAIR[cle] ?? cle;
}

export function gloses(entrees) {
  if (!entrees.length) {
    return "";
  }
  const corps = entrees
    .map(([terme, texte]) => `<dt>${echapper(terme)}</dt><dd>${echapper(texte)}</dd>`)
    .join("");
  return `<dl class="gloses">${corps}</dl>`;
}

/**
 * Un chiffre, ce qu'il mesure, et au besoin la phrase qui le situe.
 *
 * `precision` est du HTML : elle porte parfois un lien ou un mot du glossaire.
 * Elle est facultative, et l'immense majorité des fiches du site s'en passent —
 * elle n'existe que pour les trois chiffres d'ouverture de la page Coût, où
 * « 422 milliards » ne veut rien dire tant qu'on n'a pas dit « en un an, pour
 * 17 millions de retraités ».
 */
export function fiche(etiquette, valeur, precision = "", definition = "") {
  const suite = precision ? `<div class="precision">${precision}</div>` : "";
  // `definition` fait de l'étiquette un mot du glossaire : la définition
  // s'ouvre sous elle, comme partout ailleurs sur le site.
  const nom = definition ? mot(etiquette, definition) : echapper(etiquette);
  return `<div class="fiche"><div class="valeur">${valeur}</div>`
    + `<div class="etiquette">${nom}</div>${suite}</div>`;
}

/**
 * Les pictogrammes du site, et rien qu'eux.
 *
 * Ils viennent tous de Lucide 1.46.0, sous licence ISC : une seule grille —
 * 24 × 24, trait de 2, extrémités et jointures arrondies —, si bien qu'ils
 * tiennent ensemble à toutes les tailles. Le site n'affichait jusque-là aucun
 * dessin : un emoji en guise d'icône de page, un chevron tracé à coups de
 * bordures CSS, le triangle que chaque navigateur donne à ses `<details>`, un
 * point d'interrogation en caractère. Trois dessins, trois grilles, trois
 * épaisseurs, et un emoji dont le rendu change avec le système.
 *
 * Le tracé est écrit ICI, et non chargé : le portage JavaScript n'utilise
 * aucune bibliothèque, et la page ne demande aucune ressource tierce — un test
 * du dépôt l'exige. Les originaux sont recopiés sans
 * retouche dans `moteur/icones/`, et un test vérifie que cette table dit
 * exactement ce qu'ils disent.
 *
 * Les clés sont les noms de Lucide, en anglais comme les fichiers : c'est ce
 * qui permet de retrouver l'original d'un coup d'œil, et au test de l'ouvrir.
 */
export const ICONES = {
  "arrow-left": '<path d="m12 19-7-7 7-7" /><path d="M19 12H5" />',
  "chevron-down": '<path d="m6 9 6 6 6-6" />',
  "circle-help": '<circle cx="12" cy="12" r="10" />'
    + '<path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3" />'
    + '<path d="M12 17h.01" />',
  download: '<path d="M12 15V3" />'
    + '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />'
    + '<path d="m7 10 5 5 5-5" />',
  menu: '<path d="M4 5h16" /><path d="M4 12h16" /><path d="M4 19h16" />',
  settings: '<path d="M9.671 4.136a2.34 2.34 0 0 1 4.659 0 2.34 2.34 0 0 0 3.319 '
    + '1.915 2.34 2.34 0 0 1 2.33 4.033 2.34 2.34 0 0 0 0 3.831 2.34 2.34 0 0 1-2.33 '
    + '4.033 2.34 2.34 0 0 0-3.319 1.915 2.34 2.34 0 0 1-4.659 0 2.34 2.34 0 0 0-3.32-1.915 '
    + '2.34 2.34 0 0 1-2.33-4.033 2.34 2.34 0 0 0 0-3.831A2.34 2.34 0 0 1 6.35 6.051a2.34 '
    + '2.34 0 0 0 3.319-1.915" /><circle cx="12" cy="12" r="3" />',
  "share-2": '<circle cx="18" cy="5" r="3" /><circle cx="6" cy="12" r="3" />'
    + '<circle cx="18" cy="19" r="3" />'
    + '<line x1="8.59" x2="15.42" y1="13.51" y2="17.49" />'
    + '<line x1="15.41" x2="8.59" y1="6.51" y2="10.49" />',
  "trending-up": '<path d="M16 7h6v6" /><path d="m22 7-8.5 8.5-5-5L2 17" />',
  "triangle-alert":
    '<path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 '
    + '0 0 0 1.73-3" /><path d="M12 9v4" /><path d="M12 17h.01" />',
};

/**
 * L'enveloppe commune : c'est elle qui fait la grille, et elle ne varie pas d'un
 * pictogramme à l'autre. `currentColor` les met à la couleur du texte qui les
 * porte, et `1em` à sa taille : un pictogramme suit son voisin.
 */
const ENVELOPPE_ICONE = 'viewBox="0 0 24 24" fill="none" stroke="currentColor" '
  + 'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"';

/**
 * Un pictogramme de la bibliothèque, écrit dans la page.
 *
 * Sans `titre`, il est DÉCORATIF : le texte à côté dit déjà ce qu'il dit, et le
 * répéter ferait entendre deux fois la même chose à une synthèse vocale. Avec
 * `titre`, il porte à lui seul une information — un avertissement, un état — et
 * devient une image nommée.
 */
export function icone(nom, titre = "") {
  if (!(nom in ICONES)) {
    throw new Error(`pictogramme inconnu : ${nom}`);
  }
  if (titre) {
    return `<svg class="icone" ${ENVELOPPE_ICONE} role="img">`
      + `<title>${echapper(titre)}</title>${ICONES[nom]}</svg>`;
  }
  return `<svg class="icone" ${ENVELOPPE_ICONE} aria-hidden="true" `
    + `focusable="false">${ICONES[nom]}</svg>`;
}

/**
 * Le résumé d'un dépliant, chevron compris.
 *
 * Tous les dépliants du site passent par ici : c'est ce qui leur donne le même
 * chevron, au même endroit, tournant dans le même sens. Le marqueur du
 * navigateur est masqué en CSS — il n'a pas deux fois la même forme sur deux
 * moteurs, et aucune taille commune avec le reste.
 */
export function sommaire(texte) {
  return `<summary>${icone("chevron-down")}<span>${texte}</span></summary>`;
}

/**
 * Un mot de jargon, et sa définition dépliable sur place.
 *
 * Le site s'adresse à des gens qui n'ont pas fait d'économie. « Part du PIB »,
 * « cotisation », « répartition » sont pour eux des mots opaques, et les
 * définir dans le corps du texte l'allonge d'autant pour tous les autres. La
 * définition est donc posée SOUS le mot, et ne s'ouvre que si on la demande.
 *
 * Ce n'est PAS un attribut `title` : une infobulle de survol ne s'ouvre ni au
 * clavier, ni au doigt, ni sous une synthèse vocale, et un test du dépôt
 * l'interdit d'ailleurs sur tout le site.
 *
 * Ce n'est pas non plus un `<details>`, et il a fallu s'y reprendre à deux fois
 * pour le comprendre : celui-ci fait partie des balises dont l'analyseur HTML
 * FERME un `<p>` ouvert. Un mot du glossaire posé au milieu d'une phrase coupait
 * donc le paragraphe en deux, et la fin de la phrase tombait à la ligne, hors du
 * paragraphe. Un `<button>` est du contenu de phrase — il ne ferme rien —, et il
 * porte en plus le bon état : `aria-expanded` dit si la définition est ouverte,
 * ce qu'un dépliant bricolé ne dirait pas. Le basculement est dans `routeur.js`,
 * en écoute déléguée : le contenu de la page est remplacé en bloc à chaque
 * rendu, et un écouteur posé sur chaque mot disparaîtrait avec lui.
 */
export function mot(terme, definition) {
  // Ce n'est plus un `<button>` non plus, mais un `<span role="button"
  // tabindex="0">` : Chromium rend tout bouton en bloc en ligne, quoi qu'on lui
  // dise, et un bloc ne coule pas dans une phrase — dans une case étroite,
  // « vos 25 meilleures années, un taux » se brisait en quatre lignes autour du
  // mot. Le rôle et la tabulation lui rendent ce que la balise donnait ; Entrée
  // et Espace, c'est `routeur.js` qui les écoute. L'appel de bulle (`bulle`),
  // lui, reste un vrai bouton : c'est un pictogramme, pas un mot de la phrase.
  return '<span class="mot"><span class="terme" role="button" tabindex="0" '
    + `aria-expanded="false">${echapper(terme)}</span>`
    + `<span class="bulle" role="note" popover>${echapper(definition)}</span></span>`;
}

/**
 * Une section repliée : son titre se lit, son contenu s'ouvre si on veut.
 *
 * Le temps du lecteur n'est pas gratuit. Tout ce qu'une page doit pouvoir
 * justifier — le détail d'un tableau, le périmètre d'une source, ce que le
 * calcul ne sait pas faire — doit être là, sans quoi la page n'est pas honnête ;
 * mais rien n'oblige à le lui faire traverser pour atteindre le résultat.
 */
/**
 * Quelques idées, une par bloc, titre puis phrase.
 *
 * C'est la forme que prend une proposition quand elle doit se lire en dix
 * secondes : quatre blocs de deux lignes, tous de même poids, à côté les uns des
 * autres. Une liste à puces dirait la même chose, mais elle se lit de haut en
 * bas et donne au premier point une importance que les autres n'ont pas.
 *
 * Les titres sont de vrais titres : c'est par eux qu'une synthèse vocale
 * parcourt une page. Des `<h2>`, parce que les points se posent sous le titre
 * de la page, et qu'un `<h3>` y sauterait un niveau (action 174). `texte` est
 * du HTML.
 */
export function points(entrees) {
  if (!entrees.length) {
    return "";
  }
  const corps = entrees
    .map(([titre, texte]) => `<div class="point"><h2>${echapper(titre)}</h2>`
      + `<p>${texte}</p></div>`)
    .join("");
  return `<div class="points">${corps}</div>`;
}

/**
 * Un choix entre deux états, écrit en entier, dont l'un NAVIGUE.
 *
 * `branches` donne, pour chaque état, son libellé et l'adresse qui y mène ;
 * `actif` nomme le libellé de l'état courant, qui n'est donc pas un lien.
 *
 * Un lien seul — « Voir les montants en brut » — demande au lecteur de déduire
 * l'état courant de la phrase qui propose d'en changer, ce que personne ne
 * fait ; et il ne se voit pas, parce qu'il ressemble au texte. Les deux états
 * côte à côte disent à la fois où l'on est et où l'on peut aller.
 *
 * Des liens plutôt qu'un menu : un menu ne navigue pas sans script, et ce site
 * n'en emploie aucun pour se déplacer — l'adresse EST la saisie.
 */
export function bascule(legende, branches, actif) {
  const morceaux = [];
  for (const [libelle, cible] of branches) {
    morceaux.push(libelle === actif
      ? `<span class="actif" aria-current="true">${echapper(libelle)}</span>`
      : `<a href="${cible}">${echapper(libelle)}</a>`);
  }
  // Les deux branches sont enveloppées ENSEMBLE : sur un téléphone, c'est la
  // légende qui passe à la ligne, jamais le contrôle qui se coupe en deux.
  return `<div class="bascule" role="group" aria-label="${echapper(legende)}">`
    + `<span class="legende">${echapper(legende)}</span>`
    + `<span class="choix">${morceaux.join("")}</span></div>`;
}

export function depliant(titre, corps, identifiant = "") {
  // `identifiant` le rend joignable depuis le plan de la page.
  const cible = identifiant ? ` id="${echapper(identifiant)}"` : "";
  return `<details class="section"${cible}>${sommaire(echapper(titre))}`
    + `<div class="dedans">${corps}</div></details>`;
}

/**
 * Ce qu'un plan de page sait retrouver : un dépliant identifié et son titre,
 * ou une carte identifiée et sa question. Les deux formes dans une seule
 * expression, pour que le plan les liste dans l'ordre de la page.
 */
const SECTION_DU_PLAN = new RegExp(
  '<details class="section" id="([^"]+)"><summary>.*?<span>(.*?)</span></summary>'
  + '|<section class="cle" id="([^"]+)" tabindex="-1"><h2>(.*?)</h2>',
  "g",
);

/**
 * Le sommaire d'une page longue, DÉDUIT de ses sections.
 *
 * Il n'est pas écrit à la main : il est lu dans le HTML déjà rendu, où chaque
 * dépliant identifié porte son titre. C'est ce qui garantit qu'il ne peut pas
 * dériver — un titre changé, une section ajoutée, et le plan suit sans qu'on y
 * pense.
 *
 * Les liens ne touchent pas à l'adresse. Derrière le `#` vit le lecteur, sa
 * carrière et ses réglages, et un `href="#une-section"` les remplacerait ; le
 * lien porte donc l'adresse de la page, avec la section (`./#cout-equilibre`,
 * les réglages en vigueur derrière), et `data-vers` désigne la section. Le
 * routeur l'ouvre, y pose le focus et y fait défiler sans changer l'adresse —
 * c'est le mécanisme du lien d'évitement, étendu au corps de la page. Sans
 * script, le lien est une ancre ordinaire, qui mène à la section quand aucun
 * réglage ne la suit.
 *
 * Une page sans section identifiée n'a pas de plan : le vide, plutôt qu'une
 * liste vide.
 */
export function plan(corps, chemin, etiquette = "Dans cette page") {
  const entrees = [...corps.matchAll(SECTION_DU_PLAN)]
    .map((trouve) => [trouve[1] || trouve[3], trouve[2] || trouve[4]]);
  if (!entrees.length) {
    return "";
  }
  const liens = entrees
    .map(([identifiant, titre]) => `<li><a href="${lien(chemin, identifiant)}" `
      + `data-vers="${identifiant}">${titre}</a></li>`)
    .join("");
  return `<nav class="plan" aria-label="${echapper(etiquette)}">`
    + `<p class="etiquette">${echapper(etiquette)}</p><ol>${liens}</ol></nav>`;
}

/**
 * Les deux gestes du partage, sous une carte ou sous une image à publier.
 *
 * Une seule écriture pour les deux endroits où l'on partage — la carte d'un
 * graphique et la carte de la page Partager. Elles n'avaient rien en commun :
 * l'une posait trois boutons, l'autre demandait une capture d'écran. Le lecteur
 * ne voit plus qu'un geste, au même endroit, avec le même libellé.
 *
 * Le comportement est dans `routeur.js`, en écoute déléguée sur ces classes.
 */
export function barrePartage() {
  return '<p class="partage">'
    + '<button type="button" class="partager">'
    + `${icone("share-2")}<span>Partager</span></button>`
    + '<button type="button" class="partager-x">Publier sur X</button>'
    + '<span class="etat" role="status"></span>'
    // Un nom, que Chrome demande à tout champ (son onglet « Issues ») : aucune
    // page ne pose de barre de partage dans un formulaire, rien ne l'envoie.
    + '<textarea class="repli" name="message" hidden readonly rows="3"'
    + ' aria-label="Texte à copier à la main"></textarea></p>';
}

/**
 * Une question, sa réponse en une phrase, et l'image qui la montre.
 *
 * C'est l'unité de lecture de la page Coût, et elle est faite pour deux
 * lecteurs à la fois. Celui qui n'a pas le temps lit la question et la réponse,
 * et s'arrête là. Celui qui veut voir descend d'un cran et trouve le tracé,
 * puis ses chiffres.
 *
 * La carte est encadrée pour une troisième raison : elle doit se découper. Une
 * capture d'écran de ce bloc porte la question, la réponse, le graphique et sa
 * source — elle se comprend hors du site.
 *
 * La question est un `<h2>` : les cartes se posent sous le titre de la page,
 * et un `<h3>` y sauterait un niveau (action 174).
 *
 * `reponse` et `source` sont du HTML ; `question` est du texte.
 */
export function cle(question, reponse, corps, source = "", identifiant = "") {
  const fin = source ? `<p class="source">${source}</p>` : "";
  // La barre de partage n'est pas un ornement : c'est elle qui fait de la carte
  // autre chose qu'un bloc de page, et elle est SOUS LE RÉSULTAT — le partage
  // doit être là où l'on regarde le graphique, et non dans une page à part que
  // personne ne trouve. DEUX gestes : `partager` compose l'image ET le message
  // puis ouvre la feuille de partage du système, `partager-x` ouvre X avec le
  // message déjà rédigé. Le comportement des deux est dans `routeur.js`, en
  // écoute déléguée, et c'est le même que celui des cartes de la page Partager.
  // Le `<span class="etat">` porte le compte rendu, le `<textarea>` le repli du
  // presse-papiers : vides et masqués tant qu'on n'en a pas besoin.
  // La barre n'apparaît que si la carte porte un TRACÉ : c'est lui que l'image
  // compose, et une carte qui n'en a pas donnerait un bouton qui échoue. Un
  // schéma de Sankey est un tracé comme un autre : `imageDuGraphique` le compose.
  // Un graphique dessiné dans une colonne étroite porte aussi la classe
  // `etroit` : le tracé se reconnaît à sa première classe, non à la chaîne
  // entière (action 174).
  const partage = /<figure class="(?:graphique|sankey)[ "]/.test(corps)
    ? barrePartage()
    : "";
  // Identifiée, la carte est joignable depuis le plan de la page ; le
  // `tabindex` lui permet de recevoir le focus quand on y arrive par lui.
  const cible = identifiant ? ` id="${echapper(identifiant)}" tabindex="-1"` : "";
  return `<section class="cle"${cible}><h2>${echapper(question)}</h2>`
    + `<p class="reponse">${reponse}</p>${corps}${fin}${partage}</section>`;
}


// -- graphiques --------------------------------------------------------------
//
// Le dépôt n'a pas de bibliothèque de tracé, et n'en aura pas : le site charge
// ses propres fichiers et rien d'autre. Les graphiques sont donc du SVG écrit à
// la main, ici seulement, et figés avec les pages dans leurs témoins
// (``tests/temoins/pages.json``). Deux règles de construction datent du temps
// où ils étaient écrits en deux exemplaires, en Python et ici, et comparés
// caractère par caractère. Elles restent, parce qu'y manquer déplacerait des
// coordonnées dans les témoins :
//
//   * toutes les coordonnées passent par ``nombreBrut``, qui arrondit comme
//     Python le fait — au pair, sur la valeur exacte du flottant ;
//   * le pas des graduations est cherché par ITÉRATION sur une échelle de
//     valeurs rondes, jamais par un logarithme : Python et JavaScript ne
//     garantissaient pas le même dernier bit du logarithme, et la norme de
//     JavaScript le laisse à chaque moteur — celui qui fige les témoins n'est
//     pas forcément celui du lecteur.
//
// Les couleurs sont des variables CSS : le graphique suit le thème clair ou
// sombre sans que rien ne soit recalculé.

/** Cadre de tracé, en unités du ``viewBox``. */
export const LARGEUR_TRACE = 720;
export const HAUTEUR_TRACE = 300;
export const MARGE_GAUCHE = 66;
/**
 * La marge de droite loge la MOITIÉ de la dernière graduation d'abscisse,
 * qui est centrée sur elle : trop étroite, « 2024 » déborderait du viewBox.
 */
export const MARGE_DROITE = 28;

/**
 * Écart vertical minimal, en unités du repère, entre deux étiquettes posées au
 * bout des courbes. Les couleurs des six scénarios ne suffisent pas à les
 * distinguer — mesuré : la pire paire voisine tombe à ΔE 4,3 sous
 * deutéranopie, et à 11,8 en vision normale, sous le plancher de 15. Une
 * étiquette en bout de courbe donne un second encodage, qui ne dépend pas de
 * la couleur ; encore faut-il que deux étiquettes ne se recouvrent pas.
 *
 * 22 et non 12 : sur téléphone les textes du repère sont grossis de 12 à 20
 * unités du viewBox, et deux étiquettes séparées de douze s'y chevauchaient.
 */
export const ESPACEMENT_ETIQUETTES = 22.0;
// 34 et non 26 : sur téléphone les textes du repère font 18 unités, et l'unité
// de l'axe (« % du PIB »), posée au-dessus du cadre, recouvrait la graduation
// du haut. Même raison en bas : le « 0 » de l'axe vertical et la première année
// se chevauchaient, et les années descendent d'autant.
export const MARGE_HAUT = 34;
export const MARGE_BAS = 34;

/**
 * Nombre d'intervalles de l'axe vertical. Cinq : assez pour lire, assez peu
 * pour ne pas encombrer, et surtout assez pour qu'un maximum de 427 tienne dans
 * une échelle qui monte à 500 plutôt qu'à 800.
 */
export const DIVISIONS_Y = 5;

/** Échelle des pas de graduation admissibles, multipliée par des puissances de dix. */
const PAS_RONDS = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0];

/**
 * Écart minimal entre une décennie graduée et une borne de l'axe, en fraction
 * de l'amplitude de la série.
 *
 * Les bornes sont graduées d'office — ce sont elles qui datent la série —, et
 * une décennie trop proche de l'une d'elles ne fait que chevaucher son
 * étiquette. Ce qui se chevauche est une largeur de texte, pas une durée : la
 * règle doit donc s'exprimer en part de l'axe, et non en années. Écrite en
 * années, elle était juste pour la longueur de série qui l'avait vue naître et
 * fausse pour toutes les autres — elle amputait les séries courtes de toute
 * graduation intermédiaire, et laissait « 2060 » toucher « 2070 » sur les
 * longues.
 *
 * Le chiffre se mesure : l'axe fait 626 unités de repère, et une année à
 * quatre chiffres en occupe 56 sur un téléphone, où la police est grossie —
 * c'est déjà ce que dit `MARGE_DROITE`, qui en réserve la moitié. Onze pour
 * cent laissent une étiquette et un quart entre deux graduations, et le blanc
 * minimal tombe à 74 unités sur les séries que les deux sites tracent.
 */
const PART_MINIMALE_GRADUATIONS = 0.11;

/**
 * Pas admissibles de l'axe des abscisses, du plus fin au plus large. Ce sont des
 * durées qu'un lecteur reconnaît : on gradue de dix ans en dix ans, ou de vingt,
 * jamais de treize.
 */
const PAS_GRADUATIONS_X = [10, 20, 25, 50, 100];

/**
 * Au-delà, les étiquettes se chevauchent sur un écran de téléphone, où le tracé
 * est réduit de moitié et ses textes grossis pour rester lisibles.
 */
const GRADUATIONS_X_MAXIMUM = 8;

/**
 * Le cadre d'un graphique : ses dimensions et ses marges, en unités du
 * `viewBox`, le nombre de graduations d'années qu'il peut porter, et s'il a la
 * place d'écrire le nom de chaque courbe à son bout.
 *
 * Au large, c'est le cadre de toujours, 720 × 300, que les témoins figent.
 * Dans une colonne plus étroite (`ECRAN`), il prend sa largeur, et ses marges
 * en points : les textes y gardent leur taille, treize unités qui font treize
 * pixels. Il est aussi plus haut, en proportion — les deux tiers de sa
 * largeur, et non les cinq douzièmes du large : une courbe écrasée à 120
 * pixels de haut ne montre plus sa pente.
 * Les noms au bout des courbes demandent cent unités à droite : un téléphone
 * ne les a pas, et la légende, posée juste au-dessus du tracé, les donne.
 */
const CADRE_LARGE = Object.freeze({
  largeur: LARGEUR_TRACE, hauteur: HAUTEUR_TRACE,
  gauche: MARGE_GAUCHE, droite: MARGE_DROITE, haut: MARGE_HAUT, bas: MARGE_BAS,
  graduationsX: GRADUATIONS_X_MAXIMUM, part: PART_MINIMALE_GRADUATIONS,
  annees: 27, etiquettes: true,
});
// La place d'une graduation d'année : quatre chiffres de treize unités, et le
// blanc qui les sépare de la suivante.
const PLACE_D_UNE_ANNEE = 54;
// La largeur moyenne d'un signe de treize unités, pour placer une étiquette
// sans la mesurer : le tracé s'écrit hors du navigateur, qui seul sait mesurer.
const LARGEUR_D_UN_SIGNE = 7;

function cadreDuTrace() {
  // Au large, sous les yeux de quelqu'un : la largeur de la carte, et un peu
  // plus de hauteur, sans laquelle une courbe de 1 100 unités s'aplatit.
  if (ECRAN === null && LARGE !== null) {
    return { ...CADRE_LARGE, largeur: LARGE,
      hauteur: Math.round(Math.min(380, Math.max(HAUTEUR_TRACE, LARGE * 0.34))) };
  }
  if (ECRAN === null) return CADRE_LARGE;
  const gauche = 46;
  // La moitié de « 2070 » en chiffres de treize unités, et deux de marge.
  const droite = 18;
  const trace = ECRAN - gauche - droite;
  return {
    largeur: ECRAN, hauteur: Math.round(Math.min(280, Math.max(200, ECRAN * 0.68))),
    gauche, droite, haut: 30, bas: 30, annees: 22,
    graduationsX: Math.max(2, Math.floor(trace / PLACE_D_UNE_ANNEE)),
    part: PLACE_D_UNE_ANNEE / trace,
    etiquettes: false,
  };
}

/** Le cadre du graphique en cours de tracé : posé par `graphique`. */
let CADRE = CADRE_LARGE;

/** Une courbe ou une bande d'un graphique. */
export class Serie {
  constructor(libelle, valeurs, couleur, tirets = false, glose = "") {
    this.libelle = libelle;
    this.valeurs = valeurs;
    this.couleur = couleur;
    this.tirets = tirets;
    this.glose = glose;
  }
}

/** Nombre à l'anglaise, pour un attribut SVG — jamais pour du texte lu. */
export function nombreBrut(valeur, decimales = 1) {
  return formatFixe(valeur, decimales);
}

/** Plus petit pas rond dont ``divisions`` intervalles couvrent ``maximum``. */
export function pasGraduation(maximum, divisions = DIVISIONS_Y) {
  if (maximum <= 0) {
    return 1.0;
  }
  let base = 1e-9;
  while (base < 1e12) {
    for (const facteur of PAS_RONDS) {
      const pas = base * facteur;
      if (pas * divisions >= maximum) {
        return pas;
      }
    }
    base *= 10.0;
  }
  return base;
}

function abscisse(annee, premiere, derniere) {
  const largeur = CADRE.largeur - CADRE.gauche - CADRE.droite;
  if (derniere === premiere) {
    return CADRE.gauche + largeur / 2;
  }
  // Multiplier, puis diviser : c'est l'ordre du rendu Python, auquel ce tracé a
  // été comparé caractère par caractère jusqu'à la phase 8, et un autre ordre
  // tombait parfois de l'autre côté d'un arrondi au dixième. En changer
  // déplacerait des abscisses dans les témoins de pages.
  return CADRE.gauche + largeur * (annee - premiere) / (derniere - premiere);
}

/**
 * L'ordonnée d'une valeur : `plancher` en bas du cadre, `sommet` en haut. Le
 * plancher vaut zéro tant que rien n'est négatif ; une série négative
 * l'abaisse, et l'axe des abscisses monte alors dans le cadre.
 */
function ordonnee(valeur, sommet, plancher = 0.0) {
  const hauteur = CADRE.hauteur - CADRE.haut - CADRE.bas;
  if (sommet <= plancher) {
    return CADRE.hauteur - CADRE.bas;
  }
  return CADRE.hauteur - CADRE.bas - hauteur * ((valeur - plancher) / (sommet - plancher));
}

/** Décennies comprises dans la plage, plus les deux bornes. */
export function graduationsX(premiere, derniere) {
  // La décennie est le pas naturel, et il suffit tant que la plage est courte.
  // Cent onze ans en donneraient douze : le pas s'élargit jusqu'à ce que le
  // compte tienne.
  const compte = (candidat) => {
    let total = 0;
    for (let a = premiere; a <= derniere; a += 1) { if (a % candidat === 0) total += 1; }
    return total;
  };
  const pas = PAS_GRADUATIONS_X.find((candidat) => compte(candidat) <= CADRE.graduationsX)
    ?? PAS_GRADUATIONS_X[PAS_GRADUATIONS_X.length - 1];
  const annees = [];
  for (let a = premiere; a <= derniere; a += 1) {
    if (a % pas === 0) annees.push(a);
  }
  if (!annees.includes(premiere)) annees.unshift(premiere);
  if (!annees.includes(derniere)) annees.push(derniere);
  // Deux graduations trop proches se chevauchent : on retire la décennie
  // voisine plutôt que la borne, qui porte l'information. L'écart se mesure en
  // part de l'amplitude, jamais en années : c'est une largeur de texte qu'on
  // évite.
  const ecartMinimal = (derniere - premiere) * CADRE.part;
  return annees.filter(
    (a) => a === premiere || a === derniere
      || (a - premiere >= ecartMinimal && derniere - a >= ecartMinimal),
  );
}

/** Chemin SVG d'une courbe, interrompu là où la série n'a pas de valeur. */
function chemin(serie, annees, sommet, plancher = 0.0) {
  const morceaux = [];
  let commence = false;
  annees.forEach((annee, rang) => {
    const valeur = serie.valeurs[rang];
    if (valeur === null || valeur === undefined) {
      commence = false;
      return;
    }
    const x = nombreBrut(abscisse(annee, annees[0], annees[annees.length - 1]));
    const y = nombreBrut(ordonnee(valeur, sommet, plancher));
    morceaux.push(`${commence ? "L" : "M"}${x} ${y}`);
    commence = true;
  });
  return morceaux.join(" ");
}

/** Chemin fermé d'une bande empilée : le dessus à l'aller, le dessous au retour. */
function bande(basses, hautes, annees, sommet, plancher = 0.0) {
  const derniere = annees[annees.length - 1];
  const aller = annees.map((annee, rang) => `${rang === 0 ? "M" : "L"}`
    + `${nombreBrut(abscisse(annee, annees[0], derniere))} `
    + `${nombreBrut(ordonnee(hautes[rang], sommet, plancher))}`);
  const retour = [];
  for (let rang = annees.length - 1; rang >= 0; rang -= 1) {
    retour.push(`L${nombreBrut(abscisse(annees[rang], annees[0], derniere))} `
      + `${nombreBrut(ordonnee(basses[rang], sommet, plancher))}`);
  }
  return `${aller.concat(retour).join(" ")} Z`;
}

/**
 * Le ruban entre deux courbes, coloré selon celle qui est au-dessus.
 *
 * C'est ce qui fait qu'un graphique de ressources et de dépenses se lit sans
 * savoir lire un graphique : l'écart entre les deux courbes n'est plus à
 * mesurer à l'œil, il est peint. Vert quand il rentre plus qu'il ne sort, rouge
 * quand c'est l'inverse.
 *
 * Le ruban change donc de couleur en cours de route, et il en change À
 * L'ENDROIT EXACT où les courbes se croisent — pas à l'année suivante. Le
 * croisement est interpolé linéairement sur le segment, exactement comme le
 * tracé lui-même interpole entre deux points. Les segments de même signe qui se
 * suivent forment un seul polygone : sans ce regroupement, soixante-neuf
 * quadrilatères se toucheraient bord à bord et leurs jointures se verraient.
 *
 * Deux séries peuvent ne pas couvrir la même plage — le graphique de tête en
 * porte une qui remonte à 1959 et deux qui commencent en 2002. Le ruban se peint
 * alors sur la SEULE PLAGE CONTINUE où les deux sont définies, et il se tait si
 * l'une d'elles a un trou À L'INTÉRIEUR de cette plage : un ruban interpolé
 * par-dessus une année manquante affirmerait un écart que personne n'a mesuré.
 */
function airesEcart(haute, basse, annees, sommet, plancher = 0.0) {
  const presente = (valeur) => valeur !== null && valeur !== undefined;
  if (haute.valeurs.length !== annees.length
      || basse.valeurs.length !== annees.length) {
    return "";
  }
  const communs = [];
  for (let rang = 0; rang < annees.length; rang += 1) {
    if (presente(haute.valeurs[rang]) && presente(basse.valeurs[rang])) {
      communs.push(rang);
    }
  }
  if (communs.length < 2
      || communs[communs.length - 1] - communs[0] !== communs.length - 1) {
    return "";
  }
  // Les abscisses restent celles du graphique ENTIER : c'est le cadre qui les
  // fixe, pas la plage du ruban. Ses bornes sont donc retenues avant que la
  // plage ne soit restreinte.
  const premiere = annees[0];
  const derniere = annees[annees.length - 1];
  const bornees = communs.map((rang) => annees[rang]);
  const hautes = communs.map((rang) => haute.valeurs[rang]);
  const basses = communs.map((rang) => basse.valeurs[rang]);
  const point = (annee, dessus, dessous) => ({
    x: abscisse(annee, premiere, derniere),
    dessus: ordonnee(dessus, sommet, plancher),
    dessous: ordonnee(dessous, sommet, plancher),
  });

  // La chaîne des sommets du ruban : les années, plus les croisements qui
  // tombent entre deux d'entre elles. `signes` porte le signe de l'écart sur
  // chaque intervalle, et compte donc un élément de moins.
  const chaine = [point(bornees[0], hautes[0], basses[0])];
  const signes = [];
  for (let rang = 1; rang < bornees.length; rang += 1) {
    const avant = hautes[rang - 1] - basses[rang - 1];
    const apres = hautes[rang] - basses[rang];
    const courant = point(bornees[rang], hautes[rang], basses[rang]);
    if (avant * apres < 0.0) {
      const part = avant / (avant - apres);
      const precedent = chaine[chaine.length - 1];
      const x = precedent.x + part * (courant.x - precedent.x);
      // Au croisement les deux courbes se touchent : le ruban y est
      // d'épaisseur nulle, et ses deux bords doivent porter la MÊME ordonnée.
      const y = precedent.dessus + part * (courant.dessus - precedent.dessus);
      chaine.push({ x, dessus: y, dessous: y });
      signes.push(avant > 0.0 ? 1 : -1);
      chaine.push(courant);
      signes.push(apres > 0.0 ? 1 : -1);
      continue;
    }
    chaine.push(courant);
    const somme = avant + apres;
    signes.push(somme > 0.0 ? 1 : (somme < 0.0 ? -1 : 0));
  }

  const morceaux = [];
  let debut = 0;
  while (debut < signes.length) {
    let fin = debut;
    while (fin + 1 < signes.length && signes[fin + 1] === signes[debut]) {
      fin += 1;
    }
    if (signes[debut] !== 0) {
      const bornes = chaine.slice(debut, fin + 2);
      const aller = bornes.map((borne, rang) => `${rang === 0 ? "M" : "L"}`
        + `${nombreBrut(borne.x)} ${nombreBrut(borne.dessus)}`).join(" ");
      const retour = [];
      for (let rang = bornes.length - 1; rang >= 0; rang -= 1) {
        retour.push(`L${nombreBrut(bornes[rang].x)} `
          + `${nombreBrut(bornes[rang].dessous)}`);
      }
      const teinte = signes[debut] > 0 ? "plus" : "moins";
      morceaux.push(`<path class="ecart ${teinte}" `
        + `d="${aller} ${retour.join(" ")} Z"/>`);
    }
    debut = fin + 1;
  }
  return morceaux.join("");
}

/** Sommet de l'axe vertical et pas de graduation. */
/**
 * Sommet, pas et plancher de l'axe vertical. Le plancher est zéro tant
 * qu'aucune valeur n'est négative, et le sommet est alors `DIVISIONS_Y` pas
 * ronds — l'échelle de tous les graphiques du site. Une valeur négative — une
 * réserve, sur le graphique de la dette — étend l'échelle vers le bas : le pas
 * est choisi pour que l'AMPLITUDE tienne dans le même nombre de divisions, puis
 * chaque borne est arrondie au pas, vers le bas pour le plancher et vers le haut
 * pour le sommet, si bien que zéro tombe toujours sur une graduation.
 */
/**
 * Sommet de l'axe vertical, pas de graduation, et plancher.
 *
 * `sommetMinimal` FIGE UNE ÉCHELLE QUE LES DONNÉES NE DOIVENT PAS RÉTRÉCIR, et
 * il existe pour une raison mesurée. Un axe qui suit ses données est le bon
 * défaut : il remplit le cadre. Il devient un piège dès que le lecteur COMPARE
 * deux tracés du même graphique sous deux hypothèses — le 21 septembre 2026, la
 * carte du solde montait à 20 % du PIB sous le scénario de référence et à 15 %
 * sous la variante haute de productivité, si bien que l'écart de 2070, qui perd
 * 29 % de sa valeur entre les deux, n'en perdait que 5 % de sa hauteur à
 * l'écran. Le chiffre disait le vrai, le dessin le contredisait, et c'est le
 * dessin qu'on regarde d'abord. Qui passe cet argument donne à toutes les
 * variantes le sommet de la plus haute, et les tracés redeviennent
 * superposables.
 */
function sommetEchelle(series, empile, sommetMinimal = 0.0) {
  let maximum = sommetMinimal;
  let minimum = 0.0;
  if (empile) {
    for (let rang = 0; rang < series[0].valeurs.length; rang += 1) {
      let somme = 0.0;
      for (const serie of series) {
        const valeur = serie.valeurs[rang];
        if (valeur !== null && valeur !== undefined) somme += valeur;
      }
      if (somme > maximum) maximum = somme;
      if (somme < minimum) minimum = somme;
    }
  } else {
    for (const serie of series) {
      for (const valeur of serie.valeurs) {
        if (valeur === null || valeur === undefined) continue;
        if (valeur > maximum) maximum = valeur;
        if (valeur < minimum) minimum = valeur;
      }
    }
  }
  if (minimum >= 0.0) {
    const pas = pasGraduation(maximum);
    return { sommet: pas * DIVISIONS_Y, pas, plancher: 0.0 };
  }
  const pas = pasGraduation(maximum - minimum);
  const plancher = Math.floor(minimum / pas) * pas;
  const sommet = Math.max(0.0, Math.ceil(maximum / pas)) * pas;
  return { sommet, pas, plancher };
}

/**
 * Graphique en courbes, ou en bandes empilées si ``empile``.
 *
 * ``titre`` n'est pas affiché : il est le texte alternatif du SVG, c'est-à-dire
 * ce que lit une synthèse vocale. Ce que voit l'œil est dans la légende et dans
 * la phrase qui précède le graphique.
 */
/**
 * Le libellé court de chaque courbe, posé à son extrémité droite.
 *
 * Second encodage de l'identité, exigé ici parce que la couleur seule ne sépare
 * pas les six scénarios. Les étiquettes sont écartées les unes des autres
 * quand deux courbes finissent trop près : sans cela, les scénarios 3 et 4, que
 * trente-huit mille euros séparent au bout de quarante ans, superposeraient
 * leurs chiffres.
 */
function etiquettesDeFin(series, sommet, etiquettes, plancher = 0.0) {
  const poses = [];
  series.forEach((serie, rang) => {
    const texte = etiquettes[rang];
    if (!texte) return;
    let derniere = null;
    for (let i = serie.valeurs.length - 1; i >= 0; i -= 1) {
      const valeur = serie.valeurs[i];
      if (valeur !== null && valeur !== undefined) { derniere = valeur; break; }
    }
    if (derniere === null) return;
    poses.push({ y: ordonnee(derniere, sommet, plancher), rang, texte });
  });
  if (!poses.length) return "";

  // Tri sur (ordonnée, rang) : le rang départage deux courbes de même hauteur,
  // et l'ordre ne dépend donc pas de la stabilité du tri. Posé pour que les
  // rendus Python et JavaScript, comparés jusqu'à la phase 8, rangent les
  // étiquettes de la même façon, il garde aux témoins de pages leur ordre.
  poses.sort((a, b) => (a.y - b.y) || (a.rang - b.rang));
  const ecartees = [];
  let precedent = -Infinity;
  for (const pose of poses) {
    const y = Math.max(pose.y, precedent + ESPACEMENT_ETIQUETTES);
    ecartees.push({ y, texte: pose.texte });
    precedent = y;
  }

  // Débordement par le bas : tout le paquet remonte d'un bloc, plutôt que la
  // dernière étiquette sorte du cadre.
  const base = ordonnee(plancher, sommet, plancher);
  const debord = Math.max(0.0, precedent - base);
  const x = nombreBrut(CADRE.largeur - CADRE.droite + 4);
  return ecartees.map(({ y, texte }) => `<text class="graduation" x="${x}" `
    + `y="${nombreBrut(y - debord)}" dy="0.32em" text-anchor="start">`
    + `${echapper(texte)}</text>`).join("");
}

export function graphique(titre, annees, series, unite = "", empile = false,
                          decimales = 0, legendeVisible = true, repere = null,
                          libelleRepere = "", etiquettes = [],
                          nomAbscisse = "Année", ecart = null,
                          libelleEcart = "", decimalesDonnees = null,
                          sommetMinimal = 0.0, pib = null) {
  if (!annees.length || !series.length) {
    return "";
  }
  CADRE = cadreDuTrace();
  const { sommet, pas, plancher } = sommetEchelle(series, empile, sommetMinimal);
  const derniereAnnee = annees[annees.length - 1];
  const gauche = nombreBrut(abscisse(annees[0], annees[0], derniereAnnee));
  const droite = nombreBrut(abscisse(derniereAnnee, annees[0], derniereAnnee));

  const lignes = [];
  // Autant de graduations que l'échelle compte de pas : cinq au-dessus de
  // zéro d'ordinaire, davantage quand un plancher négatif s'y ajoute.
  const divisions = Math.round((sommet - plancher) / pas);
  for (let division = 0; division <= divisions; division += 1) {
    const valeur = plancher + pas * division;
    const y = nombreBrut(ordonnee(valeur, sommet, plancher));
    lignes.push(`<line class="grille" x1="${gauche}" y1="${y}" x2="${droite}" y2="${y}"/>`
      + `<text class="graduation" x="${nombreBrut(CADRE.gauche - 6)}" y="${y}" `
      + `dy="0.32em" text-anchor="end">${nombre(valeur, decimales)}</text>`);
  }
  // L'axe des abscisses passe par zéro, et le bas du cadre par le plancher :
  // les deux coïncident tant que rien n'est négatif.
  const base = nombreBrut(ordonnee(0.0, sommet, plancher));
  const bas = nombreBrut(ordonnee(plancher, sommet, plancher));
  for (const annee of graduationsX(annees[0], derniereAnnee)) {
    const x = nombreBrut(abscisse(annee, annees[0], derniereAnnee));
    lignes.push(`<text class="graduation" x="${x}" `
      + `y="${nombreBrut(CADRE.hauteur - CADRE.bas + CADRE.annees)}" `
      + `text-anchor="middle">${annee}</text>`);
  }

  const traces = [];
  // Le ruban d'abord : il est un fond, et une courbe posée par-dessus reste
  // visible là où les deux se croisent.
  if (ecart !== null && series.length > Math.max(ecart[0], ecart[1])) {
    traces.push(airesEcart(series[ecart[0]], series[ecart[1]], annees, sommet, plancher));
  }
  if (empile) {
    // La PREMIÈRE série est la bande du BAS : la légende se lit alors dans
    // l'ordre du graphique, de bas en haut, et non à l'envers.
    let cumul = annees.map(() => 0.0);
    for (const serie of series) {
      const hautes = cumul.map((bas, position) => {
        const valeur = serie.valeurs[position];
        return bas + (valeur === null || valeur === undefined ? 0.0 : valeur);
      });
      traces.push(`<path class="bande" fill="${serie.couleur}" `
        + `d="${bande(cumul, hautes, annees, sommet, plancher)}"/>`);
      cumul = hautes;
    }
  } else {
    for (const serie of series) {
      const tirets = serie.tirets ? ' stroke-dasharray="5 4"' : "";
      traces.push(`<path class="courbe" stroke="${serie.couleur}"${tirets} `
        + `d="${chemin(serie, annees, sommet, plancher)}"/>`);
    }
  }

  // L'unité de l'axe part du bord gauche du repère, et non de l'axe vers la
  // gauche : ancrée à `end` sur l'axe, « Md€ courants » débordait de quarante
  // unités hors du cadre, et se trouvait coupée sur un téléphone.
  const uniteHtml = unite
    ? `<text class="graduation" x="0" `
      + `y="${nombreBrut(CADRE.haut - 16)}" text-anchor="start">${echapper(unite)}</text>`
    : "";
  // Le repère dit où l'observation s'arrête et où la projection commence — une
  // frontière qu'un graphique doit montrer, faute de quoi il donne à une
  // hypothèse l'apparence d'une mesure.
  let repereHtml = "";
  if (repere !== null && repere >= annees[0] && repere <= derniereAnnee) {
    const position = abscisse(repere, annees[0], derniereAnnee);
    const x = nombreBrut(position);
    // L'étiquette se pose du côté où il reste de la place : à droite du trait
    // dans la première moitié du tracé, à gauche dans la seconde, faute de
    // quoi « espérance de vie : 89,7 ans » sortait du cadre.
    let aGauche = repere > (annees[0] + derniereAnnee) / 2;
    // Dans un cadre étroit, le côté choisi peut manquer de place à son tour :
    // l'étiquette passe de l'autre côté du trait, ou, si aucun ne suffit, se
    // cale contre le bord du tracé plutôt que d'en sortir.
    let ancre = position + (aGauche ? -5 : 5);
    if (ECRAN !== null && libelleRepere) {
      const longueur = libelleRepere.length * LARGEUR_D_UN_SIGNE;
      if (aGauche && ancre - longueur < CADRE.gauche) aGauche = false;
      else if (!aGauche && ancre + longueur > CADRE.largeur - CADRE.droite) aGauche = true;
      ancre = position + (aGauche ? -5 : 5);
      ancre = aGauche ? Math.max(ancre, CADRE.gauche + longueur)
        : Math.min(ancre, CADRE.largeur - CADRE.droite - longueur);
    }
    const etiquette = libelleRepere
      ? `<text class="graduation" x="${nombreBrut(ancre)}" `
        + `y="${nombreBrut(CADRE.haut + 8)}" text-anchor="${aGauche ? "end" : "start"}">`
        + `${echapper(libelleRepere)}</text>`
      : "";
    repereHtml = `<line class="repere" x1="${x}" y1="${nombreBrut(CADRE.haut)}" `
      + `x2="${x}" y2="${bas}"/>${etiquette}`;
  }
  // Ce dont la lecture au survol a besoin, et rien de plus.
  //
  // `data-gauche` et `data-droite` sont les abscisses du premier et du dernier
  // point, en unités du repère : de quoi retrouver, d'une position de pointeur,
  // le rang de l'année visée. Les VALEURS ne sont pas redites ici — elles sont
  // dans le tableau de points posé juste dessous, mises en forme exactement
  // comme la page les écrit.
  //
  // La figure est focusable : les flèches y parcourent les années, ce qu'une
  // image ne saurait pas faire. Elle garde son rôle implicite, `figure`, nommé
  // par son `aria-label` : une figure que légende un `<figcaption>` refuse le
  // `role="group"` qu'elle portait (ARIA in HTML ; action 174), et le rôle
  // `figure` ne l'annonce pas davantage comme une image.
  return trace(`<figure class="graphique${ECRAN === null ? "" : " etroit"}" tabindex="0" `
    + `aria-label="${echapper(titre)}" `
    + `data-gauche="${gauche}" data-droite="${droite}">`
    + `<svg viewBox="0 0 ${CADRE.largeur} ${CADRE.hauteur}" role="img" `
    + `aria-label="${echapper(titre)}">`
    + lignes.join("") + traces.join("")
    + `<line class="axe" x1="${gauche}" y1="${base}" x2="${droite}" y2="${base}"/>`
    + repereHtml + uniteHtml
    + (etiquettes.length && CADRE.etiquettes
      ? etiquettesDeFin(series, sommet, etiquettes, plancher) : "")
    + '<g class="survol"></g></svg>'
    + '<div class="lecture" role="status" aria-live="polite" hidden></div>'
    + `${legendeVisible ? legende(series, libelleEcart) : ""}`
    + '<p class="aide-clavier">Flèches gauche et droite : parcourir les '
    + 'années. Échap : quitter.</p></figure>'
    + donneesDuGraphique(titre, annees, series, unite,
      decimalesDonnees === null ? decimales : decimalesDonnees, nomAbscisse, pib));
}

/**
 * Un pourcentage du PIB, et ce qu'il vaut en milliards : « 14,1 % · 422 Md € ».
 * `valeur` est en POURCENTAGE (14,1 et non 0,141), comme les séries des
 * graphiques ; `pib` en millions d'euros. Les milliards ont la précision que
 * leur donne `milliards`.
 */
export function partEtMilliards(valeur, pib, decimales = 1) {
  return `${nombre(valeur, decimales)}${FINE}% · ${milliards(valeur * pib / 100.0)}`;
}

/**
 * Les chiffres du graphique, année par année.
 *
 * Un tracé est une image : ce que dit son `aria-label` — de quoi il parle, sur
 * quelle plage — ne remplace pas ce qu'il montre. Le RGAA demande pour une
 * image complexe une description détaillée ; pour une courbe, la description
 * détaillée EST le tableau de ses points.
 *
 * Il est produit ici, dans la fonction qui trace, et à partir des mêmes séries
 * : aucun graphique ne peut être livré sans ses chiffres, et le tableau ne peut
 * pas s'écarter de la courbe. Les valeurs sont celles de chaque série, non le
 * cumul, y compris pour un graphique en bandes empilées — c'est ce qu'on lit
 * dans une colonne, et le cumul s'additionne de tête.
 *
 * Replié, parce que cent onze lignes couperaient la page en deux. Dépliable,
 * parce que c'est ce qui rend le graphique lisible sans le voir — et parce
 * qu'un lecteur qui veut le chiffre exact d'une année le trouve là, et nulle
 * part ailleurs.
 */
export function donneesDuGraphique(titre, annees, series, unite = "",
                                   decimales = 0, nomAbscisse = "Année", pib = null) {
  if (!annees.length || !series.length) {
    return "";
  }
  // Avec `pib`, chaque case porte ses deux unités et l'en-tête n'en répète
  // aucune : c'est la case que la lecture au survol affiche.
  const enTete = unite && pib === null ? echapper(unite) : "";
  const entetes = [nomAbscisse].concat(
    series.map((serie) => serie.libelle + (enTete ? ` (${enTete})` : "")));
  const caseDe = (valeur, rang) => (pib === null
    ? nombre(valeur, decimales)
    : partEtMilliards(valeur, pib[rang], decimales));
  const lignes = annees.map((annee, rang) => [String(annee)].concat(
    series.map((serie) => (rang < serie.valeurs.length
      && serie.valeurs[rang] !== null && serie.valeurs[rang] !== undefined
      ? caseDe(serie.valeurs[rang], rang)
      : "—"))));
  const grille = tableau(entetes, lignes,
    [""].concat(series.map(() => "nombre")), titre, true);
  const pas = nomAbscisse.toLowerCase();
  return '<details class="donnees-graphique">'
    + sommaire(`Les chiffres de ce graphique, ${pas} par ${pas} `
      + `(${annees.length} lignes)`)
    + `${grille}</details>`;
}

/**
 * Géométrie de la frise des flux, en unités SVG. Une colonne par année : trois
 * barres — ce qui rentre, la caisse, ce qui sort —, deux rubans entre elles, et
 * sous la caisse ce qui manque ou ce qui reste. Un point de PIB vaut
 * `ECHELLE_FRISE` pixels, le même pour toutes les années et tous les systèmes,
 * pour que deux colonnes se comparent à l'œil.
 *
 * 260 et non 200 depuis que chaque chiffre s'y lit aussi en milliards : les
 * milliards du stock s'alignent à droite de la colonne, face à leur part, et la
 * réserve du système 2, plus de cinq fois le PIB en 2070, doit y tenir sans que
 * les deux textes se touchent — mesuré au navigateur, il reste au plus serré
 * vingt unités de blanc. Les milliards des flux ajoutent une ligne, d'où seize
 * unités de plus en hauteur.
 */
const COLONNE_FRISE = 260;
const HAUTEUR_FRISE = 346;
const HAUT_FRISE = 40;
const ECHELLE_FRISE = 7.0;
const LARGEUR_NOEUD_FRISE = 14;
/** Là où finissent les milliards du stock, depuis le bord gauche de la colonne. */
const DROITE_MILLIARDS_FRISE = 246;

/**
 * Une année de la frise, en POINTS de PIB — sauf la croissance, en fraction.
 * `pib` est le PIB, en millions d'euros, qui dit ces points en milliards.
 */
export class AnneeFrise {
  constructor(annee, rentre, sort, interets, debut, fin, croissance, pib) {
    this.annee = annee;
    this.rentre = rentre;
    this.sort = sort;
    this.interets = interets;
    this.debut = debut;
    this.fin = fin;
    this.croissance = croissance;
    this.pib = pib;
  }
}

/**
 * La frise des stocks et des flux, année par année, pour un système.
 *
 * CHAQUE COLONNE EST UN COMPTE QUI TOMBE JUSTE. À gauche ce qui rentre, au
 * milieu la caisse, à droite ce qui sort ; la caisse est aussi haute que le plus
 * grand des deux, et son pied est coloré de ce qui manque — emprunté — ou de ce
 * qui reste — placé. Dessous, en chiffres, le stock : ce qu'il était au
 * 1er janvier, rapporté au PIB de l'année, plus les intérêts, plus l'emprunt ou
 * moins le placement, et ce qu'il est au 31 décembre. Le stock n'est pas dessiné
 * à l'échelle des flux : il en vaut jusqu'à cinquante fois un, et une barre à
 * cette hauteur écraserait tout le reste.
 *
 * Tout est en part du PIB, et chaque part se lit aussi en milliards : sous
 * chaque flux, et en face de chaque ligne du stock, alignés à droite. Une valeur
 * négative du stock est une réserve.
 *
 * UNE COLONNE TOUS LES CINQ ANS, la première et la dernière année en plus, et
 * les colonnes passent à la ligne : quatre ou cinq de front au large, une sur
 * un téléphone. La frise mettait les quarante-cinq années bout à bout, dans
 * une boîte de onze mille points qui défilait en largeur : on n'en voyait
 * jamais que deux ou trois, et le lecteur devait glisser de gauche à droite
 * pour avancer dans les années. Chaque colonne est désormais un dessin à
 * part, et toutes se voient en descendant la page ; chaque année, montrée ou
 * non, est redite dans le tableau replié dessous, ligne par ligne, parce
 * qu'un dessin est une image et qu'une image ne se lit pas au clavier.
 */
export function friseFlux(titre, annees) {
  if (!annees.length) return "";
  const demi = LARGEUR_NOEUD_FRISE / 2;
  const xRentre = 20;
  const xCaisse = 113;
  const xSort = 206;
  const basBarres = HAUT_FRISE + ECHELLE_FRISE * 16;
  const pts = (valeur) => `${nombre(valeur, 1)}${FINE}%`;
  const largeurNoeud = nombreBrut(LARGEUR_NOEUD_FRISE);

  const dessins = [];
  const derniere = annees.length - 1;
  annees.forEach((ligne, rang) => {
    if (rang !== 0 && rang !== derniere && ligne.annee % 5 !== 0) return;
    // Des points de PIB de l'année, en milliards.
    const md = (points) => milliards(points * ligne.pib / 100.0);
    const x = 0;
    const hRentre = ECHELLE_FRISE * ligne.rentre;
    const hSort = ECHELLE_FRISE * ligne.sort;
    const hCaisse = Math.max(hRentre, hSort);
    const hSolde = Math.abs(hRentre - hSort);
    const solde = ligne.rentre - ligne.sort;
    const teinte = solde >= 0.0 ? "reste" : "manque";
    const gauche = nombreBrut(x + xRentre + LARGEUR_NOEUD_FRISE);
    const milieu = nombreBrut(x + xCaisse);
    const milieuDroit = nombreBrut(x + xCaisse + LARGEUR_NOEUD_FRISE);
    const droite = nombreBrut(x + xSort);
    const haut = nombreBrut(HAUT_FRISE);
    dessins.push(
      // L'origine recule de seize unités : le chiffre centré sous la première
      // barre déborde à sa gauche.
      `<svg viewBox="-16 0 ${COLONNE_FRISE + 16} ${HAUTEUR_FRISE}" role="img" `
      + `aria-label="${ligne.annee}">`
      + `<text class="titre" x="${nombreBrut(x + COLONNE_FRISE / 2)}" y="22" `
      + `text-anchor="middle">${ligne.annee}</text>`
      // Les rubans d'abord : ils sont un fond.
      + `<path class="ruban rentre" d="M${gauche} ${haut} L${milieu} ${haut} `
      + `L${milieu} ${nombreBrut(HAUT_FRISE + hRentre)} `
      + `L${gauche} ${nombreBrut(HAUT_FRISE + hRentre)} Z"/>`
      + `<path class="ruban sort" d="M${milieuDroit} ${haut} L${droite} ${haut} `
      + `L${droite} ${nombreBrut(HAUT_FRISE + hSort)} `
      + `L${milieuDroit} ${nombreBrut(HAUT_FRISE + hSort)} Z"/>`
      + `<rect class="noeud rentre" x="${nombreBrut(x + xRentre)}" y="${haut}" `
      + `width="${largeurNoeud}" height="${nombreBrut(hRentre)}"/>`
      + `<rect class="noeud" x="${milieu}" y="${haut}" `
      + `width="${largeurNoeud}" height="${nombreBrut(hCaisse)}"/>`
      + (hSolde > 0.0
        ? `<rect class="${teinte}" x="${milieu}" `
          + `y="${nombreBrut(HAUT_FRISE + hCaisse - hSolde)}" `
          + `width="${largeurNoeud}" height="${nombreBrut(hSolde)}"/>`
        : "")
      + `<rect class="noeud sort" x="${droite}" y="${haut}" `
      + `width="${largeurNoeud}" height="${nombreBrut(hSort)}"/>`
      + [
        ["Rentre", xRentre, ligne.rentre, ""],
        [solde >= 0.0 ? "Reste" : "Manque", xCaisse, Math.abs(solde), ` ${teinte}`],
        ["Sort", xSort, ligne.sort, ""],
      ].map(([nom, position, valeur, classe]) =>
        `<text class="graduation${classe}" x="${nombreBrut(x + position + demi)}" `
        + `y="${nombreBrut(basBarres + 18)}" text-anchor="middle">${nom}</text>`
        + `<text class="graduation${classe}" x="${nombreBrut(x + position + demi)}" `
        + `y="${nombreBrut(basBarres + 34)}" text-anchor="middle">${pts(valeur)}</text>`
        + `<text class="graduation${classe}" x="${nombreBrut(x + position + demi)}" `
        + `y="${nombreBrut(basBarres + 50)}" text-anchor="middle">${md(valeur)}</text>`).join("")
      + `<text class="graduation" x="${nombreBrut(x + xRentre)}" `
      + `y="${nombreBrut(basBarres + 82)}">PIB : ${pourcentage(ligne.croissance, true, 1)}</text>`
      // Le stock : la part à gauche, ses milliards alignés à droite de la
      // colonne, sur la même ligne.
      + [
        ["1er janv.", 102, ligne.debut, "graduation", ""],
        ["intérêts", 122, ligne.interets, "graduation", ""],
        [solde >= 0.0 ? "placé" : "emprunt", 142, Math.abs(solde),
          `graduation ${teinte}`, ` ${teinte}`],
        ["31 déc.", 164, ligne.fin, "titre", ""],
      ].map(([nom, ecart, valeur, classe, teinteMd]) =>
        `<text class="${classe}" x="${nombreBrut(x + xRentre)}" `
        + `y="${nombreBrut(basBarres + ecart)}">${nom} : ${pts(valeur)}</text>`
        + `<text class="graduation${teinteMd}" `
        + `x="${nombreBrut(x + DROITE_MILLIARDS_FRISE)}" `
        + `y="${nombreBrut(basBarres + ecart)}" text-anchor="end">${md(valeur)}</text>`).join("")
      + "</svg>",
    );
  });

  const legende = '<figcaption><ul class="legende">'
    + '<li><span class="pastille" style="background:var(--serie-5)"></span>'
    + "<span>Ce qui rentre : cotisations et impôts</span></li>"
    + '<li><span class="pastille" style="background:var(--serie-2)"></span>'
    + "<span>Ce qui sort : les pensions</span></li>"
    + '<li><span class="pastille ecart-plus"></span>'
    + '<span class="pastille ecart-moins"></span>'
    + "<span>Le pied de la caisse : vert s'il en reste, rouge s'il en manque</span></li>"
    + "</ul></figcaption>";
  const grille = tableau(
    ["Année", "Rentre", "Sort", "Solde", "Intérêts",
      "Stock au 1er janvier", "Stock au 31 décembre"],
    annees.map((ligne) => [String(ligne.annee)].concat(
      [ligne.rentre, ligne.sort, ligne.rentre - ligne.sort, ligne.interets,
        ligne.debut, ligne.fin].map((valeur) => partEtMilliards(valeur, ligne.pib, 2)))),
    [""].concat(Array(6).fill("nombre")),
    `${titre}, en points de PIB et en milliards d'euros`, true,
  );
  return `<figure class="frise" aria-label="${echapper(titre)}">`
    + `<div class="annees">${dessins.join("")}</div>${legende}</figure>`
    + '<details class="donnees-frise">'
    + sommaire(`Les chiffres de cette frise, année par année (${annees.length} lignes)`)
    + `${grille}</details>`;
}

/**
 * La cascade se dessine COUCHÉE : chaque marche est une ligne, son libellé à
 * gauche et son montant à droite, sur une même ligne, puis sa barre dessous,
 * qui part où la précédente s'est arrêtée ; l'axe des montants court de
 * gauche à droite, au pied. Debout, elle demandait huit colonnes et huit
 * libellés en biais : à 35 degrés, le plus long — « Cotisation unique de
 * 18 %, départ à 65 ans » — sortait du cadre et s'y trouvait coupé, et sur un
 * téléphone ses textes faisaient six pixels. Couchée, tout se lit à
 * l'horizontale, à la taille du texte, sur la largeur de la colonne
 * (`ECRAN`), 720 unités au large.
 */
const HAUTEUR_BARRE_CASCADE = 14;
const LIGNE_CASCADE = 16;

/** Une marche de la cascade : un libellé, un montant, et son rôle. */
export class Marche {
  constructor(libelle, valeur, total = false, couleur = "", glose = "") {
    this.libelle = libelle;
    this.valeur = valeur;
    this.total = total;
    this.couleur = couleur;
    this.glose = glose;
  }
}

/**
 * Un montant signé, au moins typographique, et jamais « −0,0 ». Une marche plus
 * petite qu'un demi-dixième s'écrit « 0,0 » sans signe : « −0,0 » se lit comme
 * une baisse, et ce n'en est pas une. Le test porte sur le TEXTE et non sur le
 * nombre : c'est le texte qui sera lu — et, du temps où les rendus Python et
 * JavaScript étaient comparés, c'était le seul essai que les deux faisaient à
 * coup sûr de la même façon.
 */
export function signeCascade(valeur, decimales) {
  const texte = nombre(Math.abs(valeur), decimales);
  if (texte === nombre(0.0, decimales)) {
    return texte;
  }
  return (valeur > 0 ? "+" : "−") + texte;
}

/**
 * Le sens d'une marche, tel que son CHIFFRE l'écrit. Une marche qui s'affiche
 * « 0,0 » n'est pas une baisse : elle est une mesure sans effet cette année-là,
 * et c'est un troisième état.
 */
function sensCascade(valeur, decimales) {
  if (nombre(Math.abs(valeur), decimales) === nombre(0.0, decimales)) {
    return "nulle";
  }
  return valeur > 0 ? "monte" : "descend";
}

/**
 * Le pont d'un total à un autre, marche par marche.
 *
 * UNE CASCADE RÉPOND À UNE SEULE QUESTION, et c'est ce qui la rend meilleure
 * qu'un tableau ici : de tous les changements qui séparent ces deux nombres,
 * lequel pèse, et dans quel sens ? Deux colonnes de chiffres laissent ce travail
 * au lecteur — il doit soustraire de tête, et il ne le fait pas. La cascade le
 * montre : la première barre part de zéro, chaque marche reprend le cumul où la
 * précédente l'a laissé, et la dernière barre retombe sur zéro.
 *
 * LE DESSIN NE TIENT QUE SI LE COMPTE TOMBE JUSTE, et c'est ce qui en fait une
 * vérification autant qu'une figure. Les marches somment exactement à l'écart
 * des deux totaux, ou la dernière barre ne retombe pas où elle devrait — et
 * cela se VOIT. Un contrôle des affirmations refait la somme en plus du dessin,
 * parce qu'un écart d'un millième s'y verrait mal : `cascade_somme_exactement`,
 * dans ``tests/test_affirmations.py``.
 *
 * LA COULEUR DIT LE SENS, et pas toute seule : une marche qui monte est rouge,
 * une marche qui descend est verte, le signe est écrit contre le chiffre, et
 * l'ordre des marches est celui du tableau posé dessous. C'est la paire du
 * ruban d'écart du graphique de bilan — `--manque` et `--reste` —, pour qu'une
 * couleur désigne partout la même chose : ce qui coûte, et ce qui rend.
 *
 * ELLE SE DESSINE COUCHÉE, chaque marche sur sa ligne, son libellé à
 * l'horizontale : voir `HAUTEUR_BARRE_CASCADE`.
 */
export function cascade(titre, marches, unite = "", decimales = 1,
                        decimalesAxe = 0, libelleMarche = "Étape") {
  if (!marches.length) {
    return "";
  }

  // Les niveaux : le cumul AVANT et APRÈS chaque marche. Un total n'est pas un
  // déplacement — il est posé sur zéro, et il REMET le cumul à sa valeur, de
  // sorte qu'une cascade puisse en enchaîner plusieurs sans se décaler.
  const niveaux = [];
  let cumul = 0.0;
  for (const marche of marches) {
    if (marche.total) {
      niveaux.push([0.0, marche.valeur]);
      cumul = marche.valeur;
    } else {
      niveaux.push([cumul, cumul + marche.valeur]);
      cumul += marche.valeur;
    }
  }

  // L'échelle couvre TOUS les niveaux traversés, et pas seulement les totaux :
  // une marche qui descend sous zéro avant de remonter sortirait du cadre.
  const bornes = niveaux.flat().concat([0.0]);
  const maximum = Math.max(...bornes);
  const minimum = Math.min(...bornes);
  let pas;
  let sommet;
  let plancher;
  if (minimum >= 0.0) {
    pas = pasGraduation(maximum);
    sommet = pas * DIVISIONS_Y;
    plancher = 0.0;
  } else {
    pas = pasGraduation(maximum - minimum);
    plancher = Math.floor(minimum / pas) * pas;
    sommet = Math.max(0.0, Math.ceil(maximum / pas)) * pas;
  }

  const largeur = ECRAN ?? LARGE ?? LARGEUR_TRACE;
  const gauche = 4;
  const droite = largeur - 20;
  const abscisse_ = (valeur) => gauche
    + (droite - gauche) * ((valeur - plancher) / (sommet - plancher));
  const barres = [];
  const textes = [];
  let y = 6;
  marches.forEach((marche, rang) => {
    const [debut, fin] = niveaux[rang];
    const sens = sensCascade(marche.valeur, decimales);
    const montant = marche.total
      ? nombre(marche.valeur, decimales)
      : signeCascade(marche.valeur, decimales);
    // Le montant au bout de la ligne, à droite ; le libellé à gauche, coupé au
    // mot s'il devait le rencontrer.
    const classeTexte = marche.total ? "valeur" : `valeur ${sens}`;
    textes.push(`<text class="${classeTexte}" x="${nombreBrut(largeur)}" `
      + `y="${nombreBrut(y + 13)}" text-anchor="end">${montant}</text>`);
    const place = Math.floor(largeur / LARGEUR_D_UN_SIGNE) - montant.length - 2;
    const lignes = [""];
    for (const mot of marche.libelle.split(" ")) {
      const courante = lignes[lignes.length - 1];
      if (courante && `${courante} ${mot}`.length > place) lignes.push(mot);
      else lignes[lignes.length - 1] = courante ? `${courante} ${mot}` : mot;
    }
    lignes.forEach((ligne, numero) => {
      textes.push(`<text class="etiquette${marche.total ? " total" : ""}" x="0" `
        + `y="${nombreBrut(y + 13 + numero * LIGNE_CASCADE)}">${echapper(ligne)}</text>`);
    });
    y += 19 + (lignes.length - 1) * LIGNE_CASCADE;
    // Une marche nulle ne dessinerait rien, et une ligne vide se lit comme une
    // ligne oubliée. Un filet d'une unité dit « mesuré, et nul », ce qui n'est
    // pas la même chose que « pas mesuré » — et c'est justement ce que la
    // cotisation unique vaut l'année d'avant sa bascule.
    const debutX = abscisse_(Math.min(debut, fin));
    const finX = abscisse_(Math.max(debut, fin));
    const classe = marche.total ? "total" : sens;
    const teinte = marche.total && marche.couleur ? ` fill="${marche.couleur}"` : "";
    barres.push(`<rect class="marche ${classe}"${teinte} data-rang="${rang}" `
      + `x="${nombreBrut(debutX)}" y="${nombreBrut(y)}" `
      + `width="${nombreBrut(Math.max(finX - debutX, 1.0))}" `
      + `height="${nombreBrut(HAUTEUR_BARRE_CASCADE)}"/>`);
    y += HAUTEUR_BARRE_CASCADE + 12;
  });
  // La grille et l'axe, au pied : des montants ronds, de gauche à droite.
  const pied = y;
  const grille = [];
  const divisions = Math.round((sommet - plancher) / pas);
  for (let division = 0; division <= divisions; division += 1) {
    const valeur = plancher + pas * division;
    const x = nombreBrut(abscisse_(valeur));
    const ancre = division === 0 ? "start" : (division === divisions ? "end" : "middle");
    grille.push(`<line class="grille" x1="${x}" y1="0" x2="${x}" y2="${nombreBrut(pied)}"/>`
      + `<text class="graduation" x="${x}" y="${nombreBrut(pied + 16)}" `
      + `text-anchor="${ancre}">${nombre(valeur, decimalesAxe)}</text>`);
  }
  const uniteHtml = unite
    ? `<text class="graduation" x="0" y="${nombreBrut(pied + 34)}" `
      + `text-anchor="start">${echapper(unite)}</text>`
    : "";
  const hauteur = Math.ceil(pied + (unite ? 40 : 22));

  const legendeHtml = '<figcaption><ul class="legende">'
    + '<li><span class="pastille ecart-moins"></span>'
    + "<span>Ce qui ajoute à la dépense</span></li>"
    + '<li><span class="pastille ecart-plus"></span>'
    + "<span>Ce qui l'en retire</span></li>"
    + "</ul></figcaption>";

  // Le tableau des chiffres, tiré des mêmes marches : la description détaillée
  // qu'un dessin complexe doit au RGAA. Pour une cascade, c'est la suite des
  // marches ET le cumul qu'elles laissent — c'est le cumul qui dit que le compte
  // tombe juste, et c'est lui qu'on ne peut pas lire sur le tracé.
  const enTete = unite ? ` (${echapper(unite)})` : "";
  const lignesTableau = marches.map((marche, rang) => [
    echapper(marche.libelle)
      + (marche.glose ? ` <span class="discret">${echapper(marche.glose)}</span>` : ""),
    marche.total ? nombre(marche.valeur, decimales)
      : signeCascade(marche.valeur, decimales),
    nombre(niveaux[rang][1], decimales),
  ]);
  const grilleHtml = tableau(
    [libelleMarche, `Effet${enTete}`, `Cumul${enTete}`],
    lignesTableau, ["", "nombre", "nombre"], titre, true);
  // La figure est focusable : les flèches y parcourent les marches. Sans rôle
  // ajouté, comme celle d'un graphique, puisque sa légende est un
  // `<figcaption>`.
  return trace(`<figure class="cascade" tabindex="0" aria-label="${echapper(titre)}">`
    + `<svg viewBox="0 0 ${largeur} ${hauteur}" role="img" aria-label="${echapper(titre)}">`
    + `${grille.join("")}${barres.join("")}${textes.join("")}${uniteHtml}`
    + '<g class="survol"></g></svg>'
    + '<div class="lecture" role="status" aria-live="polite" hidden></div>'
    + '<p class="aide-clavier">Flèches haut et bas : parcourir les '
    + "mesures. Échap : quitter.</p>"
    + `${legendeHtml}</figure>`
    + '<details class="donnees-cascade">'
    + sommaire(`Les chiffres de cette cascade, marche par marche `
      + `(${marches.length} lignes)`)
    + `${grilleHtml}</details>`);
}

// -- le schéma de Sankey ------------------------------------------------------
//
// CE QUI PAIE, LA CAISSE QUI REÇOIT, CE QU'ELLE VERSE. Les courbes disent
// combien entre et combien sort ; elles ne disent pas qui apporte quelle part
// d'un même argent, ni où chaque part s'en va. Un schéma de Sankey le montre
// d'un coup : ce qui paie à gauche, la caisse au milieu, ce qu'elle verse à
// droite, chaque ruban de l'épaisseur de son montant — et c'est toute sa règle.
//
// IL EST FAIT DE CAISSES, et non d'un réseau quelconque. Chacune a ses payeurs
// à gauche, ses usages à droite et elle-même au milieu ; plusieurs caisses
// s'empilent de haut en bas. C'est ce qu'il faut pour dire les deux systèmes
// que la page Coût compare — un seul pot aujourd'hui, trois caisses séparées
// dans la proposition —, et c'est ce qui rend le placement trivial : les rubans
// d'une caisse s'y empilent dans l'ordre de leurs nœuds, si bien qu'aucun n'en
// croise un autre, et aucune étiquette n'est à écarter après coup, puisque
// l'écart entre deux nœuds est déjà la hauteur de deux étiquettes.
//
// L'ÉCHELLE EST UN PARAMÈTRE. Deux schémas qu'on compare doivent peindre le
// même milliard de la même épaisseur : c'est l'appelant, qui les connaît tous
// les deux, qui la fixe, et `echelleSankey` la tire du plus gros.
//
// Les nombres et l'ordre des opérations sont ceux du rendu Python, auquel ce
// schéma a été comparé caractère par caractère jusqu'à la phase 8 : en changer
// déplacerait des coordonnées dans les témoins de pages.

// Géométrie du schéma, en unités du `viewBox`. La largeur est celle des
// courbes : posé dans la même colonne qu'un graphique, le schéma s'affiche à la
// même échelle, et ses textes à la même taille.
const LARGEUR_SANKEY = 720;
export const LARGEUR_NOEUD_SANKEY = 14;
// Abscisses des deux colonnes extrêmes. Ce qui reste de part et d'autre loge
// les étiquettes, et les deux nombres y sont taillés : 144 unités à gauche pour
// « Capitalisation 5 % », 170 à droite pour « Pensions de réversion ». Taillés
// sur la police de REPLI et non sur Public Sans : l'image que compose le bouton
// « Partager » dessine le SVG hors de la page, où la police du site n'est pas
// chargée, et la police du système, plus large, y rognait le « C » de
// « Capitalisation » — mesuré au navigateur, 130 unités contre 112.
const X_SOURCES_SANKEY = 152;
const X_USAGES_SANKEY = 528;
// La caisse, à mi-chemin des deux colonnes.
export const X_CAISSE_SANKEY = Math.floor(
  (X_SOURCES_SANKEY + LARGEUR_NOEUD_SANKEY + X_USAGES_SANKEY - LARGEUR_NOEUD_SANKEY) / 2,
);
// L'écart entre deux nœuds d'une même colonne. Deux étiquettes de deux lignes y
// tiennent l'une sous l'autre même quand leurs nœuds sont des filets : c'est ce
// qui dispense de les écarter après coup.
export const ECART_NOEUDS_SANKEY = 32;
// L'écart entre deux caisses : l'étiquette de la seconde se pose dedans.
const ECART_CAISSES_SANKEY = 64;
// Au-dessus de la première caisse, son étiquette et les titres des colonnes ;
// sous la dernière, ce que déborde l'étiquette d'un nœud trop mince pour la
// porter.
const MARGE_HAUT_SANKEY = 44;
const MARGE_BAS_SANKEY = 6;
// L'épaisseur, empilée, de tout ce que brasse le plus gros des schémas
// comparés. Les autres prennent la leur à la même échelle. 240 jusqu'au
// 9 novembre 2026 : la proposition a gagné un nœud, « Terrain et TVA », et
// ses deux schémas ne tenaient plus ensemble dans un écran de bureau
// (`test_les_schemas_qu_une_carte_compare_se_voient_ensemble`).
export const HAUTEUR_SANKEY = 180;
// Ce qui sépare une étiquette de son nœud.
const RETRAIT_SANKEY = 8;

/**
 * Un payeur ou un usage : un libellé, un montant, une couleur. `valeur` décide
 * de l'épaisseur, `montant` est ce qui s'écrit sous le libellé — « 274 Md € ».
 * L'un et l'autre viennent de l'appelant : lui seul sait dans quelle unité il
 * compte, et le schéma n'a pas à le deviner.
 */
export class NoeudSankey {
  constructor(libelle, valeur, montant, couleur) {
    this.libelle = libelle;
    this.valeur = valeur;
    this.montant = montant;
    this.couleur = couleur;
  }
}

/**
 * Une caisse, ce qui l'alimente à gauche et ce qu'elle verse à droite.
 *
 * LE COMPTE DOIT TOMBER JUSTE : `valeur` vaut la somme des sources ET celle des
 * usages, et c'est à l'appelant d'y veiller, en portant le déficit parmi les
 * sources — ce qui manque est emprunté, c'est donc une source — ou l'excédent
 * parmi les usages. Un compte qui ne tombe pas juste se VOIT : les rubans ne
 * remplissent plus la caisse, ou la débordent.
 */
export class CaisseSankey {
  constructor(libelle, valeur, montant, sources, usages) {
    this.libelle = libelle;
    this.valeur = valeur;
    this.montant = montant;
    this.sources = sources;
    this.usages = usages;
  }
}

/**
 * L'échelle commune de plusieurs schémas, en unités de repère par unité. Le plus
 * gros des totaux prend `HAUTEUR_SANKEY` ; les autres, l'épaisseur que leur
 * montant leur donne à la même échelle. Zéro s'il n'y a rien à dessiner.
 */
export function echelleSankey(...totaux) {
  const plusGros = totaux.length ? Math.max(...totaux) : 0.0;
  return plusGros > 0.0 ? HAUTEUR_SANKEY / plusGros : 0.0;
}

/**
 * Un ruban d'épaisseur constante : deux courbes de Bézier et deux bords. Les
 * points de contrôle sont à mi-chemin, à la hauteur de chaque bout : le ruban
 * part et arrive à l'horizontale, et ne se pince jamais en route.
 */
function rubanSankey(x1, haut1, x2, haut2, epaisseur) {
  const gauche = nombreBrut(x1);
  const droite = nombreBrut(x2);
  const milieu = nombreBrut((x1 + x2) / 2);
  return `M${gauche} ${nombreBrut(haut1)} `
    + `C${milieu} ${nombreBrut(haut1)} ${milieu} ${nombreBrut(haut2)} `
    + `${droite} ${nombreBrut(haut2)} `
    + `L${droite} ${nombreBrut(haut2 + epaisseur)} `
    + `C${milieu} ${nombreBrut(haut2 + epaisseur)} `
    + `${milieu} ${nombreBrut(haut1 + epaisseur)} `
    + `${gauche} ${nombreBrut(haut1 + epaisseur)} Z`;
}

/**
 * Le libellé et son montant, centrés sur `milieu` : deux lignes au large, trois
 * au plus sur un écran étroit, où le libellé se coupe en deux.
 */
function etiquetteSankey(x, milieu, ancre, libelle, montant) {
  const lignes = coupeSankey(libelle);
  const premiere = milieu - 4 - (lignes.length - 1) * INTERLIGNE_SANKEY;
  return lignes.map((ligne, rang) => `<text class="nom" x="${nombreBrut(x)}" `
    + `y="${nombreBrut(premiere + rang * INTERLIGNE_SANKEY)}" `
    + `text-anchor="${ancre}">${echapper(ligne)}</text>`).join("")
    + `<text class="montant" x="${nombreBrut(x)}" `
    + `y="${nombreBrut(milieu + 12)}" text-anchor="${ancre}">`
    + `${echapper(montant)}</text>`;
}

/** Les nœuds d'une colonne empilés depuis `haut` : [nœud, haut, épaisseur]. */
function colonneSankey(noeuds, haut, echelle) {
  const places = [];
  let y = haut;
  for (const noeud of noeuds) {
    const epaisseur = noeud.valeur * echelle;
    places.push([noeud, y, epaisseur]);
    y = y + epaisseur + GEOMETRIE_SANKEY.ecartNoeuds;
  }
  return places;
}

/**
 * LE SCHÉMA SUR UN ÉCRAN ÉTROIT. Au large, ses deux colonnes d'étiquettes
 * tiennent dans 152 et 170 unités, et le schéma dans 720 ; réduit à la
 * largeur d'un téléphone, ses textes y faisaient six pixels, et le schéma
 * défilait. Dans une colonne étroite (`ECRAN`), ou dans la moitié d'une carte
 * qui en pose deux de front (`DEMI_COLONNE`), il en prend la largeur, et ses
 * textes leur taille. Un libellé se coupe alors en deux lignes au plus,
 * au mot, et chaque colonne d'étiquettes ne prend que la place de la plus
 * longue de ses lignes ; l'écart entre deux nœuds loge trois lignes au lieu
 * de deux, et les titres des colonnes passent sur leur propre ligne, au-dessus
 * de la première caisse.
 */
const INTERLIGNE_SANKEY = 14;
const SIGNES_PAR_LIGNE_SANKEY = 12;
const GEOMETRIE_SANKEY_LARGE = Object.freeze({
  largeur: LARGEUR_SANKEY, xSources: X_SOURCES_SANKEY, xUsages: X_USAGES_SANKEY,
  xCaisse: X_CAISSE_SANKEY, haut: MARGE_HAUT_SANKEY, yTitres: MARGE_HAUT_SANKEY - 22,
  ecartNoeuds: ECART_NOEUDS_SANKEY, couper: false,
});
let GEOMETRIE_SANKEY = GEOMETRIE_SANKEY_LARGE;

/** Un libellé en lignes : entier au large, en deux au plus sur un écran étroit. */
function coupeSankey(libelle) {
  if (!GEOMETRIE_SANKEY.couper || libelle.length <= SIGNES_PAR_LIGNE_SANKEY) {
    return [libelle];
  }
  const mots = libelle.split(" ");
  let meilleure = [libelle];
  let pire = Infinity;
  for (let rang = 1; rang < mots.length; rang += 1) {
    const lignes = [mots.slice(0, rang).join(" "), mots.slice(rang).join(" ")];
    const longueur = Math.max(...lignes.map((ligne) => ligne.length));
    if (longueur < pire) { pire = longueur; meilleure = lignes; }
  }
  return meilleure;
}

/**
 * La géométrie du schéma, pour ces caisses : celle du large, ou la resserrée,
 * à la largeur d'une colonne étroite ou d'une demi-colonne.
 */
function geometrieSankey(caisses, largeur) {
  if (largeur === null) return GEOMETRIE_SANKEY_LARGE;
  GEOMETRIE_SANKEY = { ...GEOMETRIE_SANKEY_LARGE, couper: true };
  const place = (noeuds) => Math.max(0, ...noeuds.flatMap((noeud) =>
    coupeSankey(noeud.libelle).concat([noeud.montant]))
    .map((ligne) => ligne.length * LARGEUR_D_UN_SIGNE));
  const gauche = place(caisses.flatMap((caisse) => caisse.sources));
  const droite = place(caisses.flatMap((caisse) => caisse.usages));
  const xSources = Math.ceil(gauche + RETRAIT_SANKEY);
  const xUsages = Math.floor(largeur - droite - RETRAIT_SANKEY - LARGEUR_NOEUD_SANKEY);
  return {
    largeur, xSources, xUsages,
    xCaisse: Math.floor((xSources + xUsages) / 2),
    haut: 60, yTitres: 14, ecartNoeuds: ECART_NOEUDS_SANKEY + INTERLIGNE_SANKEY,
    couper: true,
  };
}

/**
 * Un schéma de Sankey : d'où vient l'argent, où il va, caisse par caisse.
 *
 * `titre` nomme le schéma pour qui ne le voit pas — il est aussi la légende du
 * tableau des chiffres —, `nom` est le titre court écrit au-dessus. `colonnes`
 * titre la colonne des payeurs et celle des usages, au-dessus de la première
 * caisse.
 *
 * TOUT EST ALIGNÉ EN HAUT DE LA CAISSE : ses payeurs, elle-même, ses usages.
 * Aucun ruban ne monte donc au-dessus d'elle, et son étiquette, posée
 * au-dessus, ne se trouve jamais sur un ruban — ce qu'elle faisait, centrée,
 * dès que les payeurs étaient plus nombreux que les usages.
 *
 * Le dessin a son tableau, replié dessous : flux par flux, de qui à qui, et
 * combien. Un schéma est une image, et le RGAA demande pour une image complexe
 * une description détaillée ; pour un Sankey, c'est la liste de ses rubans.
 *
 * `largeur` est celle d'un schéma posé de front (`demiColonne`) ; sans elle,
 * il prend celle de la colonne.
 */
export function sankey(titre, nom, caisses, echelle, colonnes = ["", ""], largeur = null) {
  if (!caisses.length) {
    return "";
  }
  GEOMETRIE_SANKEY = geometrieSankey(caisses, largeur ?? ECRAN);
  const geo = GEOMETRIE_SANKEY;
  const sortieSources = geo.xSources + LARGEUR_NOEUD_SANKEY;
  const sortieCaisse = geo.xCaisse + LARGEUR_NOEUD_SANKEY;
  const centreCaisse = geo.xCaisse + LARGEUR_NOEUD_SANKEY / 2;
  const xSources = geo.xSources - RETRAIT_SANKEY;
  const xUsages = geo.xUsages + LARGEUR_NOEUD_SANKEY + RETRAIT_SANKEY;

  const rubans = [];
  const noeuds = [];
  const textes = [];
  const lignes = [];

  const [gauche, droite] = colonnes;
  const yTitres = nombreBrut(geo.yTitres);
  // Au large, chaque titre s'aligne sur sa colonne de nœuds ; sur un écran
  // étroit, sur le bord du schéma, de part et d'autre de sa propre ligne.
  if (gauche) {
    textes.push(`<text class="colonne" x="${nombreBrut(geo.couper ? 0 : sortieSources)}" `
      + `y="${yTitres}" text-anchor="${geo.couper ? "start" : "end"}">${echapper(gauche)}</text>`);
  }
  if (droite) {
    textes.push(`<text class="colonne" x="${nombreBrut(geo.couper ? geo.largeur : geo.xUsages)}" `
      + `y="${yTitres}" text-anchor="${geo.couper ? "end" : "start"}">${echapper(droite)}</text>`);
  }

  let haut = geo.haut;
  let bas = haut;
  caisses.forEach((caisse, rang) => {
    if (rang > 0) {
      haut = bas + ECART_CAISSES_SANKEY;
    }
    const sources = colonneSankey(caisse.sources, haut, echelle);
    const usages = colonneSankey(caisse.usages, haut, echelle);
    const epaisseurCaisse = caisse.valeur * echelle;

    // Les rubans d'abord : ils sont un fond, et les nœuds se posent dessus. Ils
    // entrent dans la caisse et en sortent dans l'ordre de leurs nœuds : c'est
    // ce qui les empêche de se croiser.
    let entree = haut;
    for (const [noeud, y, epaisseur] of sources) {
      rubans.push(`<path class="ruban" fill="${noeud.couleur}" `
        + `d="${rubanSankey(sortieSources, y, geo.xCaisse, entree, epaisseur)}"/>`);
      entree = entree + epaisseur;
    }
    let sortie = haut;
    for (const [noeud, y, epaisseur] of usages) {
      rubans.push(`<path class="ruban" fill="${noeud.couleur}" `
        + `d="${rubanSankey(sortieCaisse, sortie, geo.xUsages, y, epaisseur)}"/>`);
      sortie = sortie + epaisseur;
    }

    // Un nœud minuscule reste un filet d'une unité : invisible, son étiquette
    // flotterait à côté de rien.
    for (const [x, places] of [[geo.xSources, sources], [geo.xUsages, usages]]) {
      for (const [noeud, y, epaisseur] of places) {
        noeuds.push(`<rect class="noeud" fill="${noeud.couleur}" `
          + `x="${nombreBrut(x)}" y="${nombreBrut(y)}" `
          + `width="${nombreBrut(LARGEUR_NOEUD_SANKEY)}" `
          + `height="${nombreBrut(Math.max(epaisseur, 1.0))}"/>`);
      }
    }
    noeuds.push(`<rect class="noeud caisse" x="${nombreBrut(geo.xCaisse)}" `
      + `y="${nombreBrut(haut)}" `
      + `width="${nombreBrut(LARGEUR_NOEUD_SANKEY)}" `
      + `height="${nombreBrut(Math.max(epaisseurCaisse, 1.0))}"/>`);

    textes.push(`<text class="nom" x="${nombreBrut(centreCaisse)}" `
      + `y="${nombreBrut(haut - 22)}" text-anchor="middle">`
      + `${echapper(caisse.libelle)}</text>`
      + `<text class="montant" x="${nombreBrut(centreCaisse)}" `
      + `y="${nombreBrut(haut - 7)}" text-anchor="middle">`
      + `${echapper(caisse.montant)}</text>`);
    let fond = haut + epaisseurCaisse;
    for (const [x, ancre, places] of [[xSources, "end", sources], [xUsages, "start", usages]]) {
      for (const [noeud, y, epaisseur] of places) {
        const milieu = y + epaisseur / 2;
        textes.push(etiquetteSankey(x, milieu, ancre, noeud.libelle, noeud.montant));
        // L'étiquette d'un nœud mince déborde sous lui : le cadre la loge.
        fond = Math.max(fond, y + epaisseur, milieu + 16);
      }
    }

    for (const noeud of caisse.sources) {
      lignes.push([echapper(noeud.libelle), echapper(caisse.libelle),
        echapper(noeud.montant)]);
    }
    for (const noeud of caisse.usages) {
      lignes.push([echapper(caisse.libelle), echapper(noeud.libelle),
        echapper(noeud.montant)]);
    }
    bas = fond;
  });

  const hauteur = Math.ceil(bas + MARGE_BAS_SANKEY);
  const grille = tableau(["De", "Vers", "Montant"], lignes, ["", "", "nombre"],
    titre, true);
  return trace(`<figure class="sankey" aria-label="${echapper(titre)}">`
    + `<figcaption>${echapper(nom)}</figcaption>`
    + `<div class="defilant" tabindex="0" role="region" aria-label="${echapper(titre)}">`
    + `<svg viewBox="0 0 ${geo.largeur} ${hauteur}" role="img" `
    + `aria-label="${echapper(titre)}">`
    + `${rubans.join("")}${noeuds.join("")}${textes.join("")}</svg></div>`
    + "</figure>"
    + '<details class="donnees-sankey">'
    + sommaire(`Les chiffres de ce schéma, flux par flux (${lignes.length} lignes)`)
    + `${grille}</details>`);
}

/**
 * Légende du graphique, posée en `<figcaption>`.
 *
 * Ce n'est pas un ornement : le SVG est annoncé comme une image, et la légende
 * est la seule chose qui dise, en texte, ce que chaque couleur représente. Dans
 * la figure, elle en devient le nom accessible ; hors d'elle, elle n'était
 * qu'une liste flottant sous un dessin.
 */
function legende(series, libelleEcart = "") {
  // `data-serie` et la case `.lu` : là où le script écrit la valeur de
  // l'année survolée — voir `montrerLecture` dans routeur.js.
  let entrees = series.map((serie, rang) => `<li data-serie="${rang}"><span class="pastille" `
    + `style="background:${serie.couleur}"></span>`
    + `<span>${echapper(serie.libelle)}`
    + (serie.glose ? ` <span class="discret">${echapper(serie.glose)}</span>` : "")
    + '</span><span class="lu"></span></li>').join("");
  // Le ruban d'écart prend une entrée de plus, à deux pastilles : sans elle, le
  // rouge et le vert du fond ne voudraient rien dire pour qui ne les a pas
  // devinés.
  if (libelleEcart) {
    entrees += '<li><span class="pastille ecart-plus"></span>'
      + '<span class="pastille ecart-moins"></span>'
      + `<span>${echapper(libelleEcart)}</span></li>`;
  }
  return `<figcaption><ul class="legende">${entrees}</ul></figcaption>`;
}
