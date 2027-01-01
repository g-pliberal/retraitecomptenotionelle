/**
 * Les éditions du site (action 200, étape 4) : le même calcul et les mêmes
 * pages, pour deux maisons. Celle du parti montre sa proposition à côté du
 * système actuel ; la neutre s'en tient au système actuel et aux comptes
 * théoriques, que chacun peut reprendre (règle du propriétaire, 31 décembre
 * 2026 : « que tout ce qui est théorique puisse être repris par tout le monde
 * sans forcément être attaché à un parti »).
 *
 * Ce qui change de l'une à l'autre est écrit ici, et nulle part ailleurs : le
 * nom, la marque, le menu, l'accueil, l'adresse, la signature des images. Le
 * gabarit, le routeur et le générateur des pages lisent `EDITION` sans savoir
 * laquelle c'est. Poser l'outil sur un autre site, c'est écrire une édition de
 * plus, ses champs remplis comme ceux des deux autres.
 *
 * - `dossier` : où sont ses pages, depuis la racine du site servi, celle qui
 *   porte `moteur/`. Vide, elles sont à la racine.
 * - `nom` : le nom du site, au bandeau, au pied et dans ses aperçus de partage.
 * - `titreDeLAccueil`, `suffixeDuTitre` : l'onglet de l'accueil, et ce qui suit
 *   le titre d'une autre page.
 * - `marque` : le dessin du bandeau, son chemin depuis la racine du site servi,
 *   et le nom de qui porte le site, écrit au-dessus du sien ; nul, le nom du
 *   site est seul.
 * - `theme` : la couleur que la barre d'un navigateur de téléphone reprend, la
 *   police des titres que la page demande d'avance (nulle, celle du texte), et la
 *   feuille qui redéfinit les variables de `style.css`, son chemin depuis la
 *   racine du site servi ; nulle, ce sont celles de `style.css`.
 * - `siteParent` : le site dont celui-ci est un outil, nommé en pied de page.
 * - `adresse` : l'adresse qui fait foi, pour les moteurs de recherche et les
 *   aperçus de partage ; nulle, les pages n'en déclarent aucune.
 * - `apercu` : l'image d'une page collée dans un réseau social, prise sous
 *   `adresse`, et le texte qui la remplace.
 * - `indexable` : les moteurs de recherche peuvent-ils la retenir ?
 * - `signature` : ce qu'emporte une image exportée — le compte, en filigrane et
 *   en pied, ce qu'est le site, et où aller ; nulle, l'adresse est celle où la
 *   page est servie.
 * - `proposition` : le scénario qu'un parti ou un tiers défend, montré à la suite
 *   des comptes théoriques ; nul, l'édition ne montre que ceux-ci et le système
 *   actuel, et aucune de ses pages n'en parle.
 * - `accueil` : la page qu'ouvre sa racine.
 * - `navigation` : ses pages, par groupe, dans l'ordre du bandeau.
 */

const NOM = "Retraite à comptes notionnels";
const SUFFIXE = "Retraite en comptes notionnels";

const PARTI = {
  cle: "parti",
  dossier: "",
  nom: NOM,
  titreDeLAccueil: `${NOM} — programme et simulateur`,
  suffixeDuTitre: SUFFIXE,
  // La charte du parti, depuis le 8 novembre 2026 : son logo, puis son nom, tel
  // qu'il l'écrit, en tête du bandeau.
  marque: {
    logo: "moteur/logo-plf.svg", largeur: 566, hauteur: 378,
    porteur: "Parti Libéral Français",
  },
  theme: { barre: "#003340", policeDesTitres: "moteur/polices/jost-latin.woff2", feuille: null },
  // Il sert cette page sous `/retraite/` ; elle ne charge rien de lui, et n'y
  // renvoie que par ce lien, en pied de page, pour qui a tout lu. Le bandeau n'y
  // renvoie plus.
  siteParent: { adresse: "https://partiliberalfrancais.fr/", nom: "Parti libéral français" },
  // Celle de la copie du parti (décision du 26 octobre 2026) : chaque page toute
  // faite la nomme, sous son dossier, en `<link rel="canonical">`. Le même site
  // vit aussi sur GitHub Pages ; une seule de ses deux adresses doit faire foi.
  adresse: "https://partiliberalfrancais.fr/retraite/",
  // Sans balises `og:`, WhatsApp, X, LinkedIn ou Facebook ne montrent d'une page
  // partagée qu'un lien nu, et la rubrique « Faire connaître » partage des
  // adresses que personne ne voit. L'image, la même pour toutes les pages, est
  // l'affiche de l'accueil, que `proposition/scripts/fabriquer_apercu.py` dessine au format
  // d'une grande image d'aperçu. Elle est prise sur la copie du parti, comme
  // l'adresse canonique : le partage renvoie au site du parti, jamais à GitHub
  // Pages (décision du propriétaire, 28 octobre 2026). L'aperçu ne s'affiche
  // donc qu'une fois la copie refaite. Le texte dit ce que l'image montre : il
  // se refait avec elle.
  apercu: {
    image: "moteur/apercu.png", largeur: 1200, hauteur: 630,
    texte: "« Chaque pension vaut ce qui a été cotisé. » Le programme "
      + "du Parti libéral français pour les retraites, et son simulateur.",
  },
  indexable: true,
  // Une image quittant le site n'a plus ni barre d'adresse ni pied de page :
  // sans signature, elle circule sans dire d'où elle vient ni qui l'a produite,
  // et le premier qui la republie en devient la source. Le compte est celui du
  // parti sur X, tel que son site le donne : @pliberalfr (décision du
  // propriétaire, 28 octobre 2026). L'adresse est celle du site parent, et non
  // celle de GitHub Pages : c'est là que le lecteur d'un post doit atterrir.
  signature: {
    compte: "@pliberalfr",
    site: "Parti libéral français — le simulateur de retraite",
    adresse: "partiliberalfrancais.fr/#simulateur",
  },
  proposition: "notionnel_liberal",
  accueil: "/",
  // La navigation, en deux voix : ce que l'électeur vient chercher, puis ce qui
  // permet de le vérifier, derrière une étiquette qui se voit.
  //
  // Dix onglets de même poids ne disaient pas à l'électeur par où commencer, et
  // cinq d'entre eux ne répondaient qu'à celui qui veut vérifier. Les pages qui
  // répondent à SES questions — le programme, sa retraite, le coût, pourquoi
  // changer — restent des onglets ; celles qui PROUVENT passent derrière une
  // étiquette qui se voit, « Pour vérifier », en plus petit. Les deux autres
  // étiquettes restent DITES aux synthèses vocales, qui les lisent comme la
  // structure du menu, et le style les sort de l'écran.
  //
  // Les libellés disent ce qu'on trouve derrière : « Avantages » se lisait comme
  // les avantages de la réforme, « Risque » ne disait pas de quoi, « Trajectoire »
  // et « Cas types » étaient des mots du modèle, « Données » un mot d'ingénieur.
  navigation: [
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
    // `ANCIENNES_ROUTES` dans `adresses.js`.
    // « Les régimes de retraite » le 17 novembre 2026 (action 193) : comment marche chaque
    // caisse de retraite, pour qui veut comprendre le système avant de le juger.
    // Le nom et l'adresse sont du 22 décembre : la page a une fiche par régime.
    ["Pour vérifier", [["/regimes", "Les régimes de retraite"], ["/cas-types", "Carrières types"],
      ["/avantages", "Droits non cotisés"], ["/methode", "Méthode et sources"]]],
  ],
};

const NEUTRE = {
  cle: "neutre",
  dossier: "neutre/",
  // Le nom du modèle, en attendant le sien : il se choisit avec qui portera
  // l'outil (action 200, étape 6).
  nom: NOM,
  titreDeLAccueil: `${NOM} — simulateur`,
  suffixeDuTitre: SUFFIXE,
  // L'icône du site, qui n'est à personne.
  marque: { logo: "moteur/icone.svg", largeur: 32, hauteur: 32, porteur: null },
  // Ni les couleurs ni la police du parti : une ardoise et un bleu de lien.
  theme: { barre: "#26323f", policeDesTitres: null, feuille: "moteur/theme-neutre.css" },
  siteParent: null,
  // Elle n'a pas encore d'adresse à elle : rien à déclarer, et rien à faire
  // retenir aux moteurs de recherche, qui la prendraient pour une copie.
  adresse: null,
  apercu: null,
  indexable: false,
  signature: { compte: NOM, site: "Un simulateur de retraite ouvert", adresse: null },
  proposition: null,
  accueil: "/simuler",
  // Ni le programme, ni les cartes à publier : ils sont au parti.
  navigation: [
    ["L'essentiel", [["/simuler", "Simuler"], ["/cout", "Coût"],
      ["/risque", "Les risques"], ["/saviez-vous", "Le saviez-vous ?"]]],
    ["Pour vérifier", [["/regimes", "Les régimes de retraite"], ["/cas-types", "Carrières types"],
      ["/avantages", "Droits non cotisés"], ["/methode", "Méthode et sources"]]],
  ],
};

export const EDITIONS = { [PARTI.cle]: PARTI, [NEUTRE.cle]: NEUTRE };

// Qui ouvre le site dit son édition avant tout module : dans le navigateur, la
// page la nomme sur sa balise `<html>` (`data-edition`) ; dans node, qui n'a pas
// de page, le programme qui lance le site la pose en variable globale
// (`web/site.mjs`). Sans rien dire, c'est celle du parti, dont les pages ne la
// nomment pas.
const demandee = globalThis.document?.documentElement.dataset.edition
  ?? globalThis.EDITION_DU_SITE ?? PARTI.cle;
if (!Object.hasOwn(EDITIONS, demandee)) {
  throw new Error(`édition inconnue : « ${demandee} » (${Object.keys(EDITIONS).join(", ")})`);
}

/** L'édition de ce site : elle ne change pas d'une page à l'autre. */
export const EDITION = EDITIONS[demandee];

/**
 * Le paquet de données, tel que cette édition le calcule : sans l'univers de la
 * proposition, ni le sort qu'elle fait à chaque caisse, quand l'édition n'en
 * montre aucune. Le moteur tourne alors sans elle, et rend les mêmes scénarios 1
 * à 5 (`tests/js/proposition-branchee.test.js`).
 */
export function paquetDeLEdition(paquet, edition = EDITION) {
  if (edition.proposition !== null) { return paquet; }
  const { transition_des_pensions_en_cours: _sonSort, ...reste } = paquet;
  const proposees = new Set(Object.values(EDITIONS).map(({ proposition }) => proposition));
  return { ...reste, univers: paquet.univers.filter(({ id }) => !proposees.has(id)) };
}
