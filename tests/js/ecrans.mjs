/**
 * Le site vu par un vrai navigateur, à plusieurs largeurs d'écran.
 *
 *     node tests/js/ecrans.mjs <navigateur> <plan.json>   ->  JSON sur stdout
 *
 * Les témoins de pages disent ce que le site ÉCRIT ; ils ne disent rien de ce
 * qu'un écran en MONTRE : qu'un tableau déborde de 300 points, qu'un tracé se
 * réduise à des textes de six pixels, qu'une légende tombe deux écrans sous sa
 * courbe. Seul un moteur de rendu le sait. Ce pilote en lance un — Chromium,
 * sans fenêtre —, lui parle par le protocole des outils de développement, sur
 * le WebSocket que node porte en propre (aucune bibliothèque : le dépôt n'en a
 * pas, et n'en prendra pas pour ses tests), puis visite chaque page du plan à
 * chaque largeur, dépliants fermés puis ouverts, et rend ce qu'il a mesuré.
 * C'est `tests/test_ecrans.py` qui juge.
 *
 * Le plan :
 *
 *     {"racine": "http://127.0.0.1:8000/",
 *      "ecrans": [{"largeur": 390, "hauteur": 800}, ...],
 *      "routes": ["./", "cout/", "simuler/#naissance=…", ...],
 *      "retrecir": {"depuis": 1440, "vers": [{"largeur": 1024, "hauteur": 768}, ...]}}
 *
 * Une route est l'adresse d'une page, relative à la racine du site : l'accueil
 * (`./`), ou une page dans son dossier (`cout/`), le lecteur derrière le `#`.
 *
 * `retrecir` rétrécit la fenêtre, sans changer d'adresse, sur une page qui
 * pose des schémas de front, aux écrans que dit `vers` l'un après l'autre, et
 * dit pour chacun si la page s'est redessinée et à quelle taille se montre
 * chaque schéma. Une page toute faite se redessine quand son dessin est à plus
 * de 12 % de la colonne, pas avant : l'écran qu'on rétrécit peu ne la
 * redessine pas, et le dernier écran la redessine.
 *
 * `styles` dit, pour une route et un écran, si la page se peint pareil avec son
 * seul style — les règles que son en-tête porte (action 174) — qu'avec la
 * feuille entière, que le pilote refuse alors au navigateur ; avec
 * `sans_onload`, il ôte de la page le gestionnaire qui rend la feuille entière
 * effective, comme le ferait une politique de sécurité stricte, et dit si elle
 * l'est devenue quand même.
 *
 * `adresses` est une liste de scénarios : chacun ouvre une adresse (`depart`, relative à la racine),
 * fait des gestes (`gestes` : cliquer sur un sélecteur, en changeant de page ou
 * non), attend la page à l'adresse que dit `attend`, et rend ce qu'elle montre
 * — l'adresse d'arrivée, le titre, les sections ouvertes, les ressources en
 * erreur. Chaque page du site a son dossier (action 174) : changer de page est
 * un chargement, et les anciennes adresses (`index.html#/cout`) y mènent par
 * une redirection.
 *
 * Le paquet de données n'est chargé qu'une fois par page : on passe d'une page
 * à l'autre par son adresse, comme le lecteur, et de largeur par l'émulation
 * de l'écran.
 */

import { readFileSync } from "node:fs";

import { ouvrirLeNavigateur } from "./navigateur.mjs";

const [navigateur, cheminPlan] = process.argv.slice(2);
const plan = JSON.parse(readFileSync(cheminPlan, "utf-8"));

/** Le délai au-delà duquel une page qui ne se rend pas fait échouer la visite. */
const DELAI_RENDU = 30000;
// Le quart de seconde que le routeur attend, et une marge large pour un poste chargé.
const DELAI_DE_DECISION = 1500;

// -- le navigateur -----------------------------------------------------------

// Une minute pour ouvrir son protocole, et un second lancement s'il s'est tu :
// à froid, sur GitHub, trente secondes n'y suffisaient pas (`navigateur.mjs`).
const { adresse: adresseDuProtocole, fermer } = await ouvrirLeNavigateur(navigateur);

// -- le protocole ------------------------------------------------------------

const ws = new WebSocket(adresseDuProtocole);
await new Promise((resoudre, rejeter) => {
  ws.onopen = resoudre;
  ws.onerror = () => rejeter(new Error("le WebSocket du navigateur ne s'ouvre pas"));
});
let numero = 0;
const enAttente = new Map();
const erreursDeLaPage = [];
// Les ressources que la page n'a pas pu charger : un chemin relatif faux dans
// le dossier d'une page ne charge rien, et la page reste sur son attente.
// Annulée par une redirection ou une navigation, une requête n'est pas une
// erreur.
const ressourcesEnErreur = [];
// Ce que l'onglet « Issues » des outils de développement montre de la page, et
// que la console seule ne dit pas : un champ sans nom, une valeur
// d'`autocomplete` que Chrome ne connaît pas. Chaque alerte se décrit dès
// qu'elle arrive : une page que le routeur recalcule remplace ses nœuds.
const alertesDesOutils = [];
ws.onmessage = (message) => {
  const recu = JSON.parse(message.data);
  if (recu.id && enAttente.has(recu.id)) {
    const { resoudre, rejeter } = enAttente.get(recu.id);
    enAttente.delete(recu.id);
    if (recu.error) { rejeter(new Error(`${recu.error.message} ${recu.error.data || ""}`)); }
    else { resoudre(recu.result); }
  } else if (recu.method === "Network.responseReceived"
      && recu.params.response.status >= 400) {
    ressourcesEnErreur.push(`${recu.params.response.status} ${recu.params.response.url}`);
  } else if (recu.method === "Network.loadingFailed"
      && recu.params.errorText !== "net::ERR_ABORTED") {
    ressourcesEnErreur.push(`${recu.params.errorText} ${recu.params.requestId}`);
  } else if (recu.method === "Fetch.requestPaused") {
    intercepter(recu.params).catch((erreur) => erreursDeLaPage.push(String(erreur)));
  } else if (recu.method === "Runtime.exceptionThrown") {
    erreursDeLaPage.push(recu.params.exceptionDetails?.exception?.description
      || recu.params.exceptionDetails?.text || "exception");
  } else if (recu.method === "Audits.issueAdded") {
    alertesDesOutils.push(decrireLAlerte(recu.params.issue));
  }
};

/**
 * Une alerte de l'onglet « Issues » en une ligne : son type, puis l'élément
 * qu'elle vise, écrit en sélecteur avec l'attribut en cause —
 * `FormEmptyIdAndNameAttributesForInputError textarea.repli`.
 */
async function decrireLAlerte({ code, details }) {
  const generique = details.genericIssueDetails;
  if (!generique) { return `${code} ${JSON.stringify(details).slice(0, 200)}`; }
  if (!generique.violatingNodeId) { return generique.errorType; }
  try {
    const { node } = await page("DOM.describeNode", { backendNodeId: generique.violatingNodeId });
    const attributs = {};
    for (let i = 0; i < (node.attributes || []).length; i += 2) {
      attributs[node.attributes[i]] = node.attributes[i + 1];
    }
    const nom = generique.violatingNodeAttribute;
    return `${generique.errorType} ${node.localName}`
      + (attributs.id ? `#${attributs.id}` : "")
      + (attributs.class ? `.${attributs.class.trim().split(/\s+/).join(".")}` : "")
      + (nom ? `[${nom}="${attributs[nom] ?? ""}"]` : "");
  } catch (erreur) {
    return `${generique.errorType} (élément introuvable : ${erreur.message})`;
  }
}

function envoyer(methode, parametres = {}, session = undefined) {
  return new Promise((resoudre, rejeter) => {
    numero += 1;
    enAttente.set(numero, { resoudre, rejeter });
    ws.send(JSON.stringify({ id: numero, method: methode, params: parametres, sessionId: session }));
  });
}

// Les requêtes qu'une course retient (`courses`), par la fin de leur adresse :
// chacune, arrêtée, attend que la course la refuse ou la laisse passer, dans
// l'ordre où la page les a demandées.
const retenues = new Map();

// Ce que le pilote fait des requêtes qu'il intercepte : retenir celles d'une
// course ; pour `styles`, refuser la feuille entière, ou ôter de la page
// l'`onload` qui la rend effective.
async function intercepter({ requestId, request, resourceType, responseHeaders }) {
  const retenue = [...retenues].find(([fin]) => request.url.endsWith(fin));
  if (retenue) {
    retenue[1].push(requestId);
  } else if (resourceType === "Document") {
    const { body, base64Encoded } = await page("Fetch.getResponseBody", { requestId });
    const texte = base64Encoded ? Buffer.from(body, "base64").toString("utf-8") : body;
    const sans = texte.replace(` onload="this.media='all'"`, "");
    await page("Fetch.fulfillRequest", {
      requestId, responseCode: 200, responseHeaders,
      body: Buffer.from(sans, "utf-8").toString("base64"),
    });
  } else if (request.url.endsWith("moteur/style.css")) {
    await page("Fetch.failRequest", { requestId, errorReason: "BlockedByClient" });
  } else {
    await page("Fetch.continueRequest", { requestId });
  }
}

// « Partager » enregistre l'image qu'il compose : le pilote la regarde se
// dessiner, et le navigateur n'écrit rien sur le disque.
await envoyer("Browser.setDownloadBehavior", { behavior: "deny" });
const { targetId } = await envoyer("Target.createTarget", { url: "about:blank" });
const { sessionId } = await envoyer("Target.attachToTarget", { targetId, flatten: true });
const page = (methode, parametres) => envoyer(methode, parametres, sessionId);
await page("Page.enable");
await page("Runtime.enable");
await page("Audits.enable");
if (plan.adresses?.length) { await page("Network.enable"); }
// Les décalages de mise en page, notés dès le début de chaque document : un
// nœud déplacé puis retiré du DOM se nomme tant qu'il y est encore.
await page("Page.addScriptToEvaluateOnNewDocument", { source: `
  window.decalagesDuChargement = [];
  new PerformanceObserver((liste) => {
    for (const entree of liste.getEntries()) {
      if (entree.hadRecentInput) continue;
      window.decalagesDuChargement.push({
        instant: Math.round(entree.startTime), valeur: entree.value,
        sources: (entree.sources || []).map((source) => {
          const noeud = source.node;
          const nom = !noeud ? "?" : noeud.nodeType !== 1 ? "texte"
            : noeud.tagName.toLowerCase() + (noeud.id ? "#" + noeud.id : "")
              + (typeof noeud.className === "string" && noeud.className.trim()
                ? "." + noeud.className.trim().split(/\\s+/).join(".") : "");
          return nom + " de " + Math.round(source.previousRect.y)
            + " à " + Math.round(source.currentRect.y);
        }),
      });
    }
  }).observe({ type: "layout-shift", buffered: true });
` });

/** Évalue une expression dans la page et rend sa valeur, promesse attendue. */
async function evaluer(expression) {
  const { result, exceptionDetails } = await page("Runtime.evaluate", {
    expression, returnByValue: true, awaitPromise: true,
  });
  if (exceptionDetails) {
    throw new Error(exceptionDetails.exception?.description || exceptionDetails.text);
  }
  return result.value;
}

/**
 * Attend que la page ait fini de se rendre. Un marqueur posé dans `#contenu`
 * avant de changer d'adresse disparaît quand le rendu remplace le contenu ;
 * la classe `calcul-en-cours` tombe quand il est fini.
 */
async function attendreLeRendu() {
  const fini = await evaluer(`new Promise((resoudre) => {
    const debut = Date.now();
    const sonder = () => {
      const contenu = document.getElementById("contenu");
      const pret = contenu && !document.getElementById("marqueur-ecrans")
        && "pret" in document.body.dataset
        && !document.body.classList.contains("calcul-en-cours")
        && !contenu.hasAttribute("aria-busy") && contenu.children.length > 0
        && !contenu.querySelector(".chargement");
      if (pret) { resoudre(true); return; }
      if (Date.now() - debut > ${DELAI_RENDU}) { resoudre(false); return; }
      setTimeout(sonder, 40);
    };
    sonder();
  })`);
  if (!fini) { throw new Error("la page ne s'est pas rendue à temps"); }
  // Les polices et deux images : ce que le rendu peut encore déplacer.
  await evaluer("document.fonts.ready.then(() => new Promise((r) => "
    + "requestAnimationFrame(() => requestAnimationFrame(() => r(true)))))");
}

/**
 * Ouvre une route à neuf : chaque page a son dossier (action 174), et y aller
 * est un chargement. On passe par une page vide, pour qu'aucun reste de la
 * précédente ne passe pour la nouvelle.
 */
async function ouvrir(route) {
  await page("Page.navigate", { url: "about:blank" });
  await page("Page.navigate", { url: new URL(route, plan.racine).href });
  await attendreLeRendu();
}

// -- la mesure ---------------------------------------------------------------

/**
 * Ce qui se mesure dans la page, une fois rendue : ce qui dépasse la largeur
 * de l'écran, ce qui défile en largeur dans son cadre, et la place de ce qui
 * doit se voir ensemble — un tracé et sa légende, les quatre montants, les
 * schémas qu'une carte compare.
 */
const MESURER = (ecran) => `(() => {
  // La largeur de l'écran émulé, et non celle de la fenêtre : un téléphone
  // dont la page déborde la dézoome, et sa fenêtre s'élargit d'autant.
  const largeur = ${ecran.largeur};
  const hauteur = ${ecran.hauteur};
  const nommer = (el) => {
    let nom = el.tagName.toLowerCase();
    if (el.id) nom += "#" + el.id;
    const classes = typeof el.className === "string" ? el.className.trim() : "";
    if (classes) nom += "." + classes.split(/\\s+/).join(".");
    const parent = el.closest("figure, table, section, details");
    const ou = parent && parent !== el
      ? " dans " + parent.tagName.toLowerCase()
        + (parent.getAttribute("aria-label") ? " « " + parent.getAttribute("aria-label").slice(0, 60) + " »"
          : parent.className ? "." + String(parent.className).trim().split(/\\s+/)[0] : "")
      : "";
    const texte = (el.textContent || "").replace(/\\s+/g, " ").trim().slice(0, 50);
    return nom + ou + (texte ? " « " + texte + " »" : "");
  };
  const montre = (el) => {
    // Le contenu d'un dépliant fermé garde ses dimensions sous Chromium, qui
    // le cache sans le défaire : checkVisibility le sait.
    if (el.checkVisibility && !el.checkVisibility({ contentVisibilityAuto: true })) return false;
    for (let n = el; n && n.nodeType === 1; n = n.parentElement) {
      const style = getComputedStyle(n);
      if (style.display === "none" || style.visibility === "hidden") return false;
      // Les textes réservés aux synthèses vocales : un pixel, découpé.
      if (style.clipPath === "inset(50%)" || style.clip === "rect(0px, 0px, 0px, 0px)") return false;
    }
    const cadre = el.getBoundingClientRect();
    return cadre.width > 1 && cadre.height > 1;
  };
  const tous = [...document.body.querySelectorAll("*")];
  const defilants = [];
  const sortants = [];
  // Seul le plus haut de ce qui sort est nommé : un tableau trop large, et
  // non chacune de ses cases.
  const dejaSortis = new Set();
  for (const el of tous) {
    if (!montre(el)) continue;
    const style = getComputedStyle(el);
    if ((style.overflowX === "auto" || style.overflowX === "scroll")
        && el.scrollWidth > el.clientWidth + 1) {
      defilants.push(nommer(el) + " : " + el.scrollWidth + " pour " + el.clientWidth);
    }
    const cadre = el.getBoundingClientRect();
    if (cadre.right > largeur + 1 || cadre.left < -1) {
      dejaSortis.add(el);
      if (!dejaSortis.has(el.parentElement)) {
        sortants.push(nommer(el) + " : de " + Math.round(cadre.left) + " à " + Math.round(cadre.right));
      }
    }
  }
  const document_ = document.documentElement;

  // Un tracé et sa légende. La légende est le figcaption de la figure ; le
  // tracé, son SVG. Ils se touchent s'ils sont l'un au-dessus de l'autre à
  // moins de 24 pixels, ou côte à côte ; et l'on doit pouvoir les voir d'un
  // seul regard : leur boîte commune tient dans l'écran, sous le bandeau.
  const bandeau = document.querySelector("header.bandeau");
  const sousLeBandeau = bandeau && getComputedStyle(bandeau).position === "sticky"
    ? bandeau.getBoundingClientRect().height : 0;
  const traces = [];
  for (const figure of document.querySelectorAll("figure.graphique, figure.cascade, figure.frise")) {
    const svg = figure.querySelector("svg");
    const legende = figure.querySelector(":scope > figcaption");
    if (!svg || !legende || !montre(svg) || !montre(legende)) continue;
    const a = svg.getBoundingClientRect();
    const b = legende.getBoundingClientRect();
    const ecartVertical = Math.max(0, b.top - a.bottom, a.top - b.bottom);
    const coteACote = b.left >= a.right - 1 || a.left >= b.right - 1;
    const etendue = Math.max(a.bottom, b.bottom) - Math.min(a.top, b.top);
    traces.push({
      nom: figure.getAttribute("aria-label") || nommer(figure),
      ecart: Math.round(coteACote ? 0 : ecartVertical),
      etendue: Math.round(etendue),
      place: Math.round(hauteur - sousLeBandeau),
    });
  }

  // Les quatre montants du simulateur : les pensions que les quatre systèmes
  // promettent, à comparer d'un seul regard — du titre du premier système au
  // montant du dernier.
  const sommes = [...document.querySelectorAll(".scenario .chiffre.principal .somme")]
    .filter(montre).map((el) => el.getBoundingClientRect());
  const titres = [...document.querySelectorAll(".scenario .titre")]
    .filter(montre).map((el) => el.getBoundingClientRect());
  const montants = sommes.length ? {
    nombre: sommes.length,
    etendue: Math.round(Math.max(...sommes.map((s) => s.bottom))
      - Math.min(...sommes.map((s) => s.top), ...titres.map((t) => t.top))),
    place: Math.round(hauteur - sousLeBandeau),
    colonnes: getComputedStyle(document.querySelector(".scenarios"))
      .gridTemplateColumns.split(" ").length,
  } : null;

  // Les valeurs courtes d'une rangée repliée — « aujourd'hui », « avec notre
  // programme » ; les sept générations d'une carrière type — se lisent
  // ensemble : deux par ligne au moins, jamais une par ligne. Courte : ce que
  // la case MONTRE tient en soixante signes, la longueur que le pli
  // d'index.html tient pour une phrase.
  const texteDe = (case_) => case_.innerText.replace(/\\s+/g, " ").trim();
  const lignesDe = (cases) => {
    const hauts = cases.map((case_) => case_.getBoundingClientRect().top).sort((a, b) => a - b);
    return hauts.filter((haut, rang) => rang === 0 || haut - hauts[rang - 1] > 1).length;
  };
  const empilees = [];
  for (const table of document.querySelectorAll("#contenu table[data-plie]")) {
    if (!montre(table)) continue;
    for (const ligne of [...table.tBodies].flatMap((corps) => [...corps.rows])) {
      const valeurs = [...ligne.cells].slice(1).filter(montre);
      if (valeurs.length < 2) continue;
      if (valeurs.some((case_) => texteDe(case_).length > 60)) continue;
      if (lignesDe(valeurs) > Math.ceil(valeurs.length / 2)) {
        empilees.push(nommer(ligne).slice(0, 140));
      }
    }
  }

  // Une grille — plus de trois colonnes de nombres courts sous des en-têtes
  // courts : les écarts de Carrières types, une génération par colonne — se
  // lit en colonnes. Repliée, une rangée met sur une ligne autant de valeurs
  // que la largeur en tient : chacune large comme la plus large, un demi-rem
  // entre deux.
  const grilles = [];
  const rem = parseFloat(getComputedStyle(document.documentElement).fontSize) || 16;
  for (const table of document.querySelectorAll("#contenu table[data-plie]")) {
    if (!montre(table)) continue;
    const tete = table.tHead?.rows[table.tHead.rows.length - 1];
    const noms = [...(tete?.cells || [])].slice(1)
      .map((nom) => nom.textContent.replace(/\\s+/g, " ").trim());
    if (noms.length < 4 || noms.some((nom) => nom.length > 8)) continue;
    const rangees = [...table.tBodies].flatMap((corps) => [...corps.rows]).filter(montre);
    const valeursDe = (ligne) => [...ligne.cells].slice(1).filter(montre);
    if (rangees.some((ligne) => valeursDe(ligne).some((case_) =>
      !case_.classList.contains("nombre") || texteDe(case_).length > 8))) continue;
    for (const ligne of rangees) {
      const valeurs = valeursDe(ligne);
      const plusLarge = Math.max(...valeurs.map((case_) => {
        const etendue = document.createRange();
        etendue.selectNodeContents(case_);
        return etendue.getBoundingClientRect().width;
      }));
      const parLigne = Math.max(1, Math.floor(
        (ligne.getBoundingClientRect().width + rem / 2) / (plusLarge + rem / 2)));
      if (lignesDe(valeurs) > Math.ceil(valeurs.length / parLigne)) {
        grilles.push(nommer(ligne).slice(0, 140));
      }
    }
  }

  // Une case plus étroite que ce qu'elle porte : une valeur qui ne se coupe
  // pas passe sur la case voisine, et les deux se lisent l'une dans l'autre —
  // « 422 Md €13,9 % ». Ni la page ni le tableau n'en sont plus larges.
  const chevauchees = [];
  for (const case_ of document.querySelectorAll("#contenu table :is(th, td)")) {
    if (case_.scrollWidth <= case_.clientWidth + 1 || !montre(case_)) continue;
    chevauchees.push(nommer(case_).slice(0, 140) + " : " + case_.scrollWidth
      + " pour " + case_.clientWidth);
  }

  // Les cartes à publier : combien chaque grille en range de front, et la plus
  // petite taille de ce qu'on y lit, la phrase et le détail.
  // L'adresse du pied, un seul mot : coupée en plein mot alors qu'elle tiendrait
  // entière sur une ligne du pied. Ses lignes sont celles de son texte, et sa
  // largeur entière se mesure le temps de l'empêcher de se couper.
  const coupees = (grille) => [...grille.querySelectorAll(".carte-partage .pied .adresse")]
    .filter(montre).filter((adresse) => {
      const texte = document.createRange();
      texte.selectNodeContents(adresse);
      const lignes = new Set([...texte.getClientRects()].map((r) => Math.round(r.top))).size;
      if (lignes < 2) return false;
      const avant = adresse.style.whiteSpace;
      adresse.style.whiteSpace = "nowrap";
      texte.selectNodeContents(adresse);
      const entiere = texte.getBoundingClientRect().width;
      adresse.style.whiteSpace = avant;
      return entiere <= adresse.parentElement.clientWidth + 0.5;
    }).map((adresse) => adresse.textContent);
  const cartes = [...document.querySelectorAll("#contenu .cartes")].filter(montre)
    .map((grille) => {
      const figures = [...grille.children].filter((el) => el.tagName === "FIGURE" && montre(el));
      const tailles = [...grille.querySelectorAll(".carte-partage :is(.phrase, .detail)")]
        .filter(montre).map((el) => parseFloat(getComputedStyle(el).fontSize));
      return {
        colonnes: new Set(figures.map((el) => Math.round(el.getBoundingClientRect().left))).size,
        plusPetite: Math.round(Math.min(...tailles) * 10) / 10,
        largeur: Math.round(figures[0]?.getBoundingClientRect().width || 0),
        adressesCoupees: coupees(grille),
      };
    });

  // Les schémas de Sankey qu'une carte compare : combien vont de front, et la
  // hauteur qu'ils prennent ensemble, du titre du premier au bas du dernier.
  const schemas = [...document.querySelectorAll("#contenu section.cle")]
    .map((carte) => [carte, [...carte.querySelectorAll("figure.sankey")].filter(montre)])
    .filter(([, figures]) => figures.length > 1)
    .map(([carte, figures]) => {
      const cadres = figures.map((el) => el.getBoundingClientRect());
      return {
        carte: carte.id || nommer(carte).slice(0, 60),
        nombre: figures.length,
        colonnes: new Set(cadres.map((cadre) => Math.round(cadre.left))).size,
        rangees: new Set(cadres.map((cadre) => Math.round(cadre.top))).size,
        etendue: Math.round(Math.max(...cadres.map((cadre) => cadre.bottom))
          - Math.min(...cadres.map((cadre) => cadre.top))),
        place: Math.round(hauteur - sousLeBandeau),
      };
    });

  // Les vides : l'écart vertical entre deux blocs voisins de la page, ceux
  // qui se suivent dans une même colonne. Seuls comptent les parents dont
  // tous les enfants sont des boîtes : entre deux blocs séparés par du texte
  // en ligne, l'écart n'est pas vide. Un dessin, et ce qui flotte hors du
  // flux, n'en sont pas non plus.
  const vides = [];
  const horsFlux = (el) => ["absolute", "fixed"].includes(getComputedStyle(el).position);
  const enLigne = (el) => ["inline", "contents"].includes(getComputedStyle(el).display);
  for (const parent of document.querySelectorAll("#contenu, #contenu *")) {
    if (parent.closest("svg") || !montre(parent)) continue;
    const texte = [...parent.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
    // Dans l'ordre où l'œil les voit, et non dans celui du HTML : une rangée
    // flexible peut les réordonner.
    const enfants = [...parent.children].filter((el) => montre(el) && !horsFlux(el))
      .sort((a, b) => a.getBoundingClientRect().top - b.getBoundingClientRect().top);
    if (texte || enfants.some(enLigne)) continue;
    // Une grille de plusieurs colonnes aligne ses cases sur la plus haute de
    // sa rangée : le blanc d'une case voisine n'est pas un vide entre deux
    // blocs qui se suivent.
    const cadres = enfants.map((el) => el.getBoundingClientRect());
    if (cadres.some((a, rang) => rang > 0 && a.top < cadres[rang - 1].bottom - 1)) continue;
    for (let rang = 0; rang + 1 < enfants.length; rang += 1) {
      const a = enfants[rang].getBoundingClientRect();
      const b = enfants[rang + 1].getBoundingClientRect();
      if (b.top < a.bottom - 1 || b.left >= a.right - 1) continue;
      vides.push({ vide: Math.round(b.top - a.bottom),
        entre: nommer(enfants[rang]).slice(0, 60) + " et " + nommer(enfants[rang + 1]).slice(0, 80) });
    }
  }
  vides.sort((x, y) => y.vide - x.vide);

  // Le contraste de chaque texte sur son fond (WCAG 1.4.3 ; la règle
  // color-contrast d'axe, que joue Lighthouse, action 174) : la couleur du
  // texte, fondue sur le premier fond opaque de ses ancêtres, les voiles
  // translucides fondus en chemin, l'opacité des ancêtres comptée. Un fond
  // d'image ou de dégradé ne se calcule pas : le texte qui s'y pose est laissé
  // de côté, comme axe le laisse. Le texte d'un dessin non plus, ni celui d'un
  // champ désactivé, que WCAG exempte.
  const couleur = (texte) => {
    const lue = /^rgba?\\(([^)]+)\\)$/.exec(texte);
    if (!lue) return null;
    const [r, v, b, a = 1] = lue[1].split(/[\\s,/]+/).filter(Boolean).map(Number);
    return [r, v, b, a];
  };
  const fondu = (dessus, dessous) => [0, 1, 2]
    .map((i) => dessus[i] * dessus[3] + dessous[i] * (1 - dessus[3])).concat(1);
  const canal = (c) => (c / 255 <= 0.04045 ? c / 255 / 12.92 : ((c / 255 + 0.055) / 1.055) ** 2.4);
  const luminance = ([r, v, b]) => 0.2126 * canal(r) + 0.7152 * canal(v) + 0.0722 * canal(b);
  const fondDe = (el) => {
    const voiles = [];
    for (let n = el; n; n = n.parentElement) {
      const style = getComputedStyle(n);
      if (style.backgroundImage !== "none") return null;
      const teinte = couleur(style.backgroundColor);
      if (teinte === null) return null;
      if (teinte[3] > 0) voiles.push(teinte);
      if (teinte[3] >= 1) break;
    }
    if (!voiles.length || voiles[voiles.length - 1][3] < 1) return null;
    return voiles.reduceRight((dessous, dessus) => fondu(dessus, dessous));
  };
  const contrastes = [];
  for (const el of tous) {
    if (el.closest("svg") || el.matches(":disabled") || !montre(el)) continue;
    if (![...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const style = getComputedStyle(el);
    const encre = couleur(style.color);
    const fond = fondDe(el);
    if (encre === null || fond === null) continue;
    let opacite = 1;
    for (let n = el; n; n = n.parentElement) opacite *= Number(getComputedStyle(n).opacity);
    const lu = fondu([...encre.slice(0, 3), encre[3] * opacite], fond);
    const [clair, sombre] = [luminance(lu), luminance(fond)].sort((x, y) => y - x);
    const rapport = (clair + 0.05) / (sombre + 0.05);
    const taille = parseFloat(style.fontSize);
    const grand = taille >= 24 || (taille >= 18.66 && Number(style.fontWeight) >= 700);
    const seuil = grand ? 3 : 4.5;
    if (rapport < seuil) {
      contrastes.push(nommer(el) + " : " + rapport.toFixed(2) + " pour " + seuil
        + " (" + style.color + " sur rgb(" + fond.slice(0, 3).map(Math.round).join(", ") + "))");
    }
  }

  // La typographie de chaque texte montré (5 novembre 2026) : ce qui est mis
  // en capitales par le style, en italique, la graisse et la taille de la
  // police, et les marges, retraits et écarts qui tombent hors de la grille
  // de 4 points. Un pas de 2 points au plus est un ajustement, pas un écart :
  // le filet d'un onglet posé sur celui du bandeau, un texte hors écran.
  const typographie = { capitales: [], italiques: [], graisses: {}, tailles: {}, horsGrille: [] };
  const COTES = ["paddingTop", "paddingRight", "paddingBottom", "paddingLeft", "marginTop",
    "marginRight", "marginBottom", "marginLeft", "rowGap", "columnGap"];
  for (const el of tous) {
    if (el.closest("svg") || !montre(el)) continue;
    const style = getComputedStyle(el);
    if ([...el.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) {
      if (style.textTransform === "uppercase") typographie.capitales.push(nommer(el));
      if (style.fontStyle === "italic") typographie.italiques.push(nommer(el));
      typographie.graisses[style.fontWeight] = (typographie.graisses[style.fontWeight] || 0) + 1;
      const taille = String(Math.round(parseFloat(style.fontSize) * 100) / 100);
      typographie.tailles[taille] = (typographie.tailles[taille] || 0) + 1;
    }
    for (const cote of COTES) {
      const valeur = parseFloat(style[cote]);
      if (!valeur || Math.abs(valeur) <= 2) continue;
      if (Math.abs(valeur / 4 - Math.round(valeur / 4)) > 0.01) {
        typographie.horsGrille.push(cote + " " + Math.round(valeur * 10) / 10 + " : " + nommer(el));
      }
    }
  }
  typographie.capitales = typographie.capitales.slice(0, 40);
  typographie.italiques = typographie.italiques.slice(0, 40);
  typographie.nombreHorsGrille = typographie.horsGrille.length;
  typographie.horsGrille = [...new Set(typographie.horsGrille)].slice(0, 40);

  // La charte du parti (8 novembre 2026) : le fond de la page, celui du
  // bandeau de tête, la police du titre, et la marque du parti dans le
  // bandeau — son logo et son nom.
  const enTete = document.querySelector("header.bandeau");
  const titreDeLaPage = document.querySelector("#contenu h1");
  const logo = enTete && enTete.querySelector(".logo");
  const charte = {
    fond: getComputedStyle(document.body).backgroundColor,
    bandeau: enTete ? getComputedStyle(enTete).backgroundColor : null,
    titre: titreDeLaPage ? getComputedStyle(titreDeLaPage).fontFamily : null,
    logo: !!(logo && montre(logo)),
    parti: !!(enTete && enTete.textContent.includes("Parti Libéral Français")),
  };

  // La coquille du site du parti (9 novembre 2026) : la lueur turquoise du
  // bandeau et de l'affiche, peinte par leur \`::before\` — le fond lui-même
  // reste uni, et le contraste des textes s'y mesure encore —, le surtitre de
  // l'affiche, la graisse du titre, le passage que le titre surligne, et le
  // pied de page, une bande d'un bord à l'autre rangée en colonnes.
  const lAffiche = document.querySelector("#contenu .affiche");
  const leSurtitre = lAffiche && lAffiche.querySelector(".surtitre");
  const surligne = titreDeLaPage && titreDeLaPage.querySelector(".cle-texte");
  const lePied = document.querySelector("footer");
  const lueur = (el) => (el ? getComputedStyle(el, "::before").backgroundImage : null);
  const titresDuPied = lePied ? [...lePied.querySelectorAll("h2")].filter(montre) : [];
  const coquille = {
    lueurDuBandeau: lueur(enTete),
    lueurDeLAffiche: lueur(lAffiche),
    surtitre: leSurtitre ? {
      casse: getComputedStyle(leSurtitre).textTransform,
      couleur: getComputedStyle(leSurtitre).color,
      espace: parseFloat(getComputedStyle(leSurtitre).letterSpacing) || 0,
    } : null,
    graisseDuTitre: titreDeLaPage ? getComputedStyle(titreDeLaPage).fontWeight : null,
    surlignage: surligne ? {
      couleur: getComputedStyle(surligne).color,
      fond: getComputedStyle(surligne).backgroundImage,
    } : null,
    pied: lePied ? {
      fond: getComputedStyle(lePied).backgroundColor,
      largeur: Math.round(lePied.getBoundingClientRect().width),
      titres: titresDuPied.length,
      couleurDesTitres: titresDuPied.length ? getComputedStyle(titresDuPied[0]).color : null,
      colonnes: new Set(titresDuPied.map((t) => Math.round(t.getBoundingClientRect().left))).size,
    } : null,
  };

  // Le corps des pages au gabarit du site du parti (action 189, étape 5) :
  // les chiffres clés en cartes à barre safran, la valeur d'abord ; les
  // surtitres de section ; la graisse des intertitres ; les bandes alternées,
  // dont le \`::before\` atteint les deux bords de l'écran ; les encadrés
  // teintés ; le plan de la page ; l'appel en carte pétrole ; les boutons de
  // l'affiche.
  const contenu = (selecteur) => [...document.querySelectorAll(selecteur)]
    .filter((el) => el.closest("#contenu") && !el.closest(".carte-partage") && montre(el));
  const styleDe = (el, pseudo) => getComputedStyle(el, pseudo);
  const hautDe = (el) => el.getBoundingClientRect().top;
  const cartesDeChiffres = contenu(".engagements .engagement, .fiches.reperes .fiche");
  const corps = {
    chiffres: cartesDeChiffres.map((carte) => {
      const valeur = carte.querySelector(".chiffre, .valeur");
      const libelle = carte.querySelector(".promesse, .etiquette");
      const detail = carte.querySelector(".detail, .precision");
      return {
        nom: nommer(carte).slice(0, 70),
        fond: styleDe(carte).backgroundColor,
        barre: styleDe(carte, "::before").width + " " + styleDe(carte, "::before").backgroundColor,
        police: valeur ? styleDe(valeur).fontFamily : null,
        graisse: valeur ? styleDe(valeur).fontWeight : null,
        valeurDAbord: !!(valeur && libelle
          && valeur.getBoundingClientRect().bottom <= hautDe(libelle) + 1),
        // Le texte se tient à droite de la barre, qu'il ne passe pas dessous.
        retrait: valeur ? Math.round(valeur.getBoundingClientRect().left
          - carte.getBoundingClientRect().left) : null,
        graisseDuLibelle: libelle ? styleDe(libelle).fontWeight : null,
        couleurDuDetail: detail ? styleDe(detail).color : null,
      };
    }),
    colonnesDesEngagements: new Set(contenu(".engagements .engagement")
      .map((carte) => Math.round(carte.getBoundingClientRect().left))).size,
    rangeesDesEngagements: new Set(contenu(".engagements .engagement")
      .map((carte) => Math.round(hautDe(carte)))).size,
    surtitres: contenu("p.surtitre").filter((el) => !el.closest(".affiche")).map((el) => ({
      nom: nommer(el).slice(0, 70),
      surLePetrole: !!el.closest(".carte-appel"),
      casse: styleDe(el).textTransform,
      couleur: styleDe(el).color,
      graisse: styleDe(el).fontWeight,
      espace: parseFloat(styleDe(el).letterSpacing) || 0,
      tiret: styleDe(el, "::before").backgroundColor,
    })),
    intertitres: contenu("h2").filter((el) => styleDe(el).fontWeight !== "700")
      .map((el) => nommer(el).slice(0, 70) + " à " + styleDe(el).fontWeight),
    bandes: contenu(".tranche.alt").map((bande) => {
      const cadre = bande.getBoundingClientRect();
      const debord = styleDe(bande, "::before");
      return {
        fond: styleDe(bande).backgroundColor,
        fondDuDebord: debord.backgroundColor,
        gauche: Math.round(cadre.left + parseFloat(debord.left)),
        droite: Math.round(cadre.right - parseFloat(debord.right)),
      };
    }),
    encadres: contenu(".note").map((el) => ({
      nom: nommer(el).slice(0, 70),
      attention: el.matches(".avertissement, .vigilance"),
      fond: styleDe(el).backgroundColor,
      barre: styleDe(el).borderLeftWidth + " " + styleDe(el).borderLeftColor,
    })),
    plans: contenu("nav.plan").map((el) => {
      const titre = el.querySelector(".etiquette");
      const lien = el.querySelector("a");
      return {
        fond: styleDe(el).backgroundColor,
        barre: styleDe(el).borderLeftWidth,
        titre: titre ? styleDe(titre).fontFamily.split(",")[0].replace(/"/g, "")
          + " " + styleDe(titre).fontWeight : null,
        fondDuLien: lien ? styleDe(lien).backgroundColor : null,
        bordDuLien: lien ? styleDe(lien).borderTopWidth : null,
      };
    }),
    appels: contenu(".carte-appel").map((el) => {
      const bouton = el.querySelector("a.bouton");
      const titre = el.querySelector("h2");
      return {
        fond: styleDe(el).backgroundColor,
        lueur: styleDe(el, "::before").backgroundImage,
        titre: titre ? styleDe(titre).color : null,
        bouton: bouton ? styleDe(bouton).backgroundColor : null,
      };
    }),
    actionsDeLAffiche: contenu(".affiche .actions a").map((el) => ({
      fond: styleDe(el).backgroundColor,
      bord: styleDe(el).borderTopColor,
      haut: Math.round(hautDe(el)),
    })),
    sousLeChapeau: (() => {
      const chapeau = document.querySelector("#contenu .affiche .chapeau");
      const actions = document.querySelector("#contenu .affiche .actions");
      return !!(chapeau && actions && chapeau.getBoundingClientRect().bottom <= hautDe(actions));
    })(),
  };

  // Les figures et la saisie au gabarit du site du parti (action 189,
  // étape 6) : la carte de figure sans filet de couleur, la légende au-dessus
  // du tracé, qui prend la largeur de ce qui le porte ; les choix en pastilles
  // rondes, la cochée pleine de pétrole ; les tableaux dans un cadre arrondi,
  // l'en-tête teinté, la ligne survolée surlignée ; les champs de la saisie.
  const boite = (el) => el.getBoundingClientRect();
  const dedansDe = (el) => boite(el).width - parseFloat(styleDe(el).paddingLeft)
    - parseFloat(styleDe(el).paddingRight);
  const survolDesLignes = [...document.styleSheets].flatMap((feuille) => {
    try { return [...feuille.cssRules]; } catch { return []; }
  }).filter((regle) => /^tbody tr:hover$/.test(regle.selectorText || ""))
    .map((regle) => regle.style.backgroundColor || regle.style.background).pop() || null;
  // La couleur que cette règle peint, sa variable résolue.
  const peinte = (valeur) => {
    if (!valeur) return null;
    const sonde = document.body.appendChild(document.createElement("span"));
    sonde.style.backgroundColor = valeur;
    const couleur = getComputedStyle(sonde).backgroundColor;
    sonde.remove();
    return couleur;
  };
  const largeurDe = (el) => boite(el).width;
  const figures = {
    cartes: contenu("section.cle").map((el) => ({
      nom: nommer(el).slice(0, 70),
      fond: styleDe(el).backgroundColor,
      filet: styleDe(el).borderTopWidth + " " + styleDe(el).borderTopColor,
    })),
    traces: contenu("figure.graphique").filter((el) => el.querySelector("figcaption .legende"))
      .map((el) => {
        const svg = el.querySelector("svg");
        const legende = el.querySelector("figcaption .legende");
        const entrees = [...legende.children].filter(montre);
        return {
          nom: nommer(el).slice(0, 70),
          legendeAuDessus: boite(legende).bottom <= boite(svg).top + 1,
          // Deux entrées au moins sur la première ligne, quand la légende en
          // a plusieurs et la place de les poser de front.
          enLigne: entrees.length < 2
            || entrees.some((entree, rang) => rang
              && Math.abs(boite(entree).top - boite(entrees[rang - 1]).top) < 4)
            || entrees.every((entree, rang) => !rang || largeurDe(entree)
              + largeurDe(entrees[rang - 1]) + 16 > largeurDe(legende)),
          largeur: Math.round(boite(svg).width),
          place: Math.round(dedansDe(el.parentElement)),
          // La taille, en pixels, d'un texte de treize unités du tracé.
          texte: Math.round(13 * boite(svg).width / svg.viewBox.baseVal.width * 10) / 10,
        };
      }),
    pastilles: contenu(".bascule .choix > a, .bascule .choix > .actif, .onglets label")
      .map((el) => {
        const radio = el.matches("label") ? document.getElementById(el.htmlFor) : null;
        return {
          nom: nommer(el).slice(0, 50),
          cochee: el.matches(".actif") || !!(radio && radio.checked),
          rayon: parseFloat(styleDe(el).borderTopLeftRadius),
          hauteur: Math.round(boite(el).height),
          fond: styleDe(el).backgroundColor,
          couleur: styleDe(el).color,
          bord: styleDe(el).borderTopWidth + " " + styleDe(el).borderTopColor,
        };
      }),
    tableaux: contenu("table").map((el) => {
      const cadre = el.closest(".defilant");
      const entete = [...el.querySelectorAll("thead th")].find(montre);
      return {
        nom: nommer(el).slice(0, 70),
        plie: el.hasAttribute("data-plie"),
        cadre: cadre ? styleDe(cadre).borderTopWidth + " " + styleDe(cadre).borderTopColor
          + " " + styleDe(cadre).borderTopLeftRadius : null,
        fond: cadre ? styleDe(cadre).backgroundColor : null,
        entete: entete ? styleDe(entete).backgroundColor : null,
      };
    }),
    survolDesLignes: peinte(survolDesLignes),
    champs: contenu("input, select").filter((el) =>
      !["hidden", "radio", "checkbox", "file", "range"].includes(el.type)).map((el) => ({
      nom: (el.name || el.id || el.type).slice(0, 40),
      hauteur: Math.round(boite(el).height),
      bord: styleDe(el).borderTopWidth + " " + styleDe(el).borderTopColor,
      rayon: styleDe(el).borderTopLeftRadius,
    })),
  };

  return {
    typographie, charte, coquille, corps, figures,
    contrastes: contrastes.slice(0, 40), nombreContrastes: contrastes.length,
    vides: vides.slice(0, 12),
    deborde: document_.scrollWidth > largeur + 1 ? document_.scrollWidth : 0,
    defilants: defilants.slice(0, 40), nombreDefilants: defilants.length,
    sortants: sortants.slice(0, 40), nombreSortants: sortants.length,
    traces, montants, empilees: empilees.slice(0, 40), grilles: grilles.slice(0, 40),
    chevauchees: chevauchees.slice(0, 40), cartes, schemas,
  };
})()`;

/**
 * L'image que « Partager » compose pour la première carte qui compare des
 * schémas : la place de chaque schéma dans l'image, et sa taille. Le pilote
 * épie la toile — chaque tracé y entre par `drawImage`, en SVG —, clique, et
 * rend ce qu'il a vu quand l'image s'exporte. La feuille de partage du
 * système est écartée : seul l'enregistrement, refusé, reste.
 */
const IMAGE_DES_SCHEMAS = `new Promise((resoudre) => {
  const carte = [...document.querySelectorAll("#contenu section.cle")]
    .find((c) => c.querySelectorAll("figure.sankey").length > 1);
  const bouton = carte && carte.querySelector("button.partager");
  if (!bouton) { resoudre(null); return; }
  // La largeur de chaque dessin dans la page, dans l'ordre où l'image les prend.
  const dessins = [...carte.querySelectorAll("figure.sankey svg")]
    .map((svg) => Math.round(svg.viewBox.baseVal.width));
  const traces = [];
  const dessiner = CanvasRenderingContext2D.prototype.drawImage;
  const exporter = HTMLCanvasElement.prototype.toBlob;
  const finir = (image) => {
    CanvasRenderingContext2D.prototype.drawImage = dessiner;
    HTMLCanvasElement.prototype.toBlob = exporter;
    resoudre(image);
  };
  CanvasRenderingContext2D.prototype.drawImage = function (image, ...place) {
    if (image instanceof HTMLImageElement && image.src.startsWith("data:image/svg")) {
      const [x, y, largeur, hauteur] = place.map(Math.round);
      traces.push({ x, y, largeur, hauteur });
    }
    return dessiner.call(this, image, ...place);
  };
  HTMLCanvasElement.prototype.toBlob = function (...suite) {
    finir({ traces, dessins, largeur: this.width, hauteur: this.height });
    return exporter.apply(this, suite);
  };
  Object.defineProperty(navigator, "canShare", { value: () => false, configurable: true });
  bouton.click();
  setTimeout(() => finir({ traces, dessins, largeur: 0, hauteur: 0 }), ${DELAI_RENDU});
})`;

/** Pose l'écran émulé : ce que fait le lecteur qui tourne ou étire sa fenêtre. */
function poserLEcran(ecran) {
  return page("Emulation.setDeviceMetricsOverride", {
    width: ecran.largeur, height: ecran.hauteur, deviceScaleFactor: 1,
    mobile: ecran.largeur < 768,
  });
}

/**
 * Change l'écran de la page affichée, sans changer d'adresse, et dit si elle
 * s'est redessinée sur place. Le routeur attend un quart de seconde que la
 * fenêtre ne bouge plus, puis décide : une page toute faite dont le dessin
 * convient à la colonne n'est pas touchée, et le marqueur qu'on y a posé reste ;
 * sinon il la redessine, la page cesse d'être prête le temps du rendu, et le
 * marqueur part avec le contenu. Rend `false` si elle n'a pas bougé, ou si le
 * rendu passe le délai d'un rendu.
 */
async function changerDEcran(ecran) {
  await evaluer(`(() => {
    document.getElementById("marqueur-ecrans")?.remove();
    const marqueur = document.createElement("i");
    marqueur.id = "marqueur-ecrans";
    document.getElementById("contenu").append(marqueur);
    return true;
  })()`);
  await poserLEcran(ecran);
  await pause(DELAI_DE_DECISION);
  return evaluer(`new Promise((resoudre) => {
    const debut = Date.now();
    const sonder = () => {
      const enCours = !("pret" in document.body.dataset)
        || document.body.classList.contains("calcul-en-cours");
      const redessinee = !document.getElementById("marqueur-ecrans");
      if (!enCours) { resoudre(redessinee); return; }
      if (Date.now() - debut > ${DELAI_RENDU}) { resoudre(false); return; }
      setTimeout(sonder, 40);
    };
    sonder();
  })`).finally(() => evaluer(`document.getElementById("marqueur-ecrans")?.remove()`));
}

/**
 * Chaque schéma que la page montre : la largeur de son dessin, celle où il se
 * montre. Une page toute faite porte deux dessins de chacun, l'un caché.
 */
const SCHEMAS_DESSINES = `[...document.querySelectorAll("#contenu figure.sankey svg")]
  .map((svg) => ({ dessin: Math.round(svg.viewBox.baseVal.width),
    montre: Math.round(svg.getBoundingClientRect().width) }))
  .filter((schema) => schema.montre > 0)`;

// -- les adresses ------------------------------------------------------------

const BASE = plan.racine ? new URL(plan.racine).pathname : "/";
const DELAI_ADRESSE = 20000;

const pause = (ms) => new Promise((resoudre) => { setTimeout(resoudre, ms); });

/** Ce que la page montre là où elle est : son adresse relative à la racine du
 * site, et si elle est rendue. */
const SONDE = `(() => {
  const contenu = document.getElementById("contenu");
  return {
    chemin: location.pathname.slice(${JSON.stringify(BASE)}.length).replace(/index\\.html$/, ""),
    hash: location.hash,
    pret: Boolean(contenu) && !document.getElementById("marqueur-ecrans")
      && "pret" in document.body.dataset
      && !document.body.classList.contains("calcul-en-cours")
      && !contenu.hasAttribute("aria-busy") && contenu.children.length > 0
      && !contenu.querySelector(".chargement"),
    avant: Boolean(window.__avant),
  };
})()`;

/**
 * Attend la page à l'adresse que dit `attend`, rendue. Un geste qui change de
 * page (`vers: "page"`) la veut dans un document neuf (`avant` tombé), un geste
 * sur place (`vers: "ici"`) dans le même, son marqueur disparu. Une page qui
 * n'arrive pas est rendue telle qu'elle est : c'est le test qui juge.
 */
async function attendreLaPage(attend, vers) {
  const debut = Date.now();
  while (Date.now() - debut < DELAI_ADRESSE) {
    try {
      const etat = await evaluer(SONDE);
      const bonne = etat.chemin === attend.chemin
        && (attend.hash === undefined || etat.hash === attend.hash)
        && (attend.hash_commence === undefined || etat.hash.startsWith(attend.hash_commence));
      if (etat.pret && bonne && (vers !== "page" || !etat.avant)) { return true; }
    } catch (erreur) {
      // Le document change sous nos pieds : on recommence sur le neuf.
    }
    await pause(100);
  }
  return false;
}

/** L'état d'une page, une fois arrivée. */
const ETAT_D_ARRIVEE = (montre) => `(() => {
  const contenu = document.getElementById("contenu");
  // Le texte de la page, et non ce que le style en fait : innerText rend les
  // capitales d'un titre, textContent ce que la page écrit.
  const texte = contenu ? contenu.textContent.replace(/\\s+/g, " ") : "";
  return {
    chemin: location.pathname.slice(${JSON.stringify(BASE)}.length).replace(/index\\.html$/, ""),
    hash: location.hash,
    titre: document.title,
    montre: Object.fromEntries(${JSON.stringify(montre)}.map((m) => [m, texte.includes(m)])),
    ouvertes: [...document.querySelectorAll("#contenu details[open]")]
      .map((d) => d.id).filter(Boolean),
    actif: document.activeElement ? document.activeElement.id : "",
    memoire: localStorage.getItem("retraite-notionnelle.simulateur"),
    meme_document: Boolean(window.__avant),
    historique: history.length,
    // Ce que le document a demandé du moteur : ses modules, le paquet.
    charge: performance.getEntriesByType("resource")
      .map((entree) => new URL(entree.name).pathname.slice(${JSON.stringify(BASE)}.length))
      .filter((chemin) => chemin.startsWith("moteur/")),
  };
})()`;

/** Un geste : cliquer sur un sélecteur. Vers une autre page (`page`), sur place
 * avec un nouveau rendu (`ici`), ou sans rendu — une section qui s'ouvre
 * (`section`). */
async function faire(geste) {
  const marquer = geste.vers !== "section";
  await evaluer(`(() => {
    window.__avant = true;
    if (${marquer}) {
      const marqueur = document.createElement("i");
      marqueur.id = "marqueur-ecrans";
      document.getElementById("contenu").append(marqueur);
    }
    document.querySelector(${JSON.stringify(geste.cliquer)}).click();
    return true;
  })()`);
}

async function jouerUnScenario(scenario) {
  // Chaque scénario part d'un navigateur sans mémoire, sur un document neuf.
  await page("Storage.clearDataForOrigin", {
    origin: new URL(plan.racine).origin, storageTypes: "local_storage",
  });
  await page("Page.navigate", { url: "about:blank" });
  const avant = await evaluer("history.length");
  erreursDeLaPage.length = 0;
  ressourcesEnErreur.length = 0;
  await page("Page.navigate", { url: `${plan.racine}${scenario.depart}` });
  // Sans geste, la page attendue est celle d'arrivée ; avec, c'est d'abord celle
  // d'où l'on part, que rien ne redirige.
  const premiere = scenario.gestes?.length
    ? { chemin: scenario.depart.replace(/#.*$/, "").replace(/^index\.html$/, "") }
    : scenario.attend;
  let arrivee = await attendreLaPage(premiere, "page");
  for (const geste of scenario.gestes || []) {
    if (!arrivee) { break; }
    await faire(geste);
    if (geste.vers === "section") { await pause(400); }
    arrivee = await attendreLaPage(scenario.attend, geste.vers);
  }
  const etat = await evaluer(ETAT_D_ARRIVEE(scenario.montre || []));
  return {
    nom: scenario.nom, ...etat, historique: etat.historique - avant, delai: !arrivee,
    erreurs: [...erreursDeLaPage], ressources: [...ressourcesEnErreur],
  };
}

// -- les courses -------------------------------------------------------------

/**
 * Une course : deux gestes qui se chevauchent pendant qu'une requête attend —
 * un second rendu pendant que le paquet se charge, un second relevé pendant
 * que le premier se lit. La course ouvre `depart` dans un navigateur sans
 * mémoire, au bureau — une page toute faite y convient à la colonne —, retient les requêtes que nomme `retenir` (la fin de leur adresse),
 * puis joue ses `etapes` dans l'ordre, chacune d'une seule clé :
 *
 *   - `attendre` : que la requête retenue soit demandée ;
 *   - `refuser`, `laisser` : la refuser, comme un réseau coupé, ou la laisser
 *     passer — la plus ancienne qui attend, une fois demandée ;
 *   - `geste` : une expression jouée dans la page ;
 *   - `jusqua` : une expression, attendue vraie ;
 *   - `cliquer` : un vrai clic de souris, en `{x, y}`, ou au centre de
 *     l'élément que nomme un sélecteur ;
 *   - `touche` : une vraie touche du clavier, ainsi `Escape` ;
 *   - `pause` : un délai, en millisecondes ;
 *   - `noter` : un nom, sous lequel la course garde ce que rend l'expression
 *     `valeur`, ou, sans elle, la mesure entière de la page (`MESURER`).
 *
 * Elle rend ce que dit `rendre`, une expression jouée à la fin, ses `notes`, et
 * les étapes qui n'ont pas abouti, sans s'arrêter : c'est le test qui juge.
 * Une course se joue au bureau, ou à l'écran que dit `ecran`.
 */
async function jouerUneCourse(course) {
  const ecran = course.ecran || { largeur: 1440, hauteur: 900 };
  await poserLEcran(ecran);
  await page("Storage.clearDataForOrigin", {
    origin: new URL(plan.racine).origin, storageTypes: "local_storage",
  });
  await page("Page.navigate", { url: "about:blank" });
  erreursDeLaPage.length = 0;
  retenues.clear();
  for (const fin of course.retenir || []) { retenues.set(fin, []); }
  if (retenues.size) {
    await page("Fetch.enable", { patterns: [...retenues.keys()].map((fin) => (
      { urlPattern: `*${fin}`, requestStage: "Request" })) });
  }
  const fautes = [];
  const notes = {};
  // La plus ancienne requête arrêtée. Une requête que la page ne demande
  // jamais : la course ne l'attend pas plus qu'une page qui ne se rend pas.
  const arretee = async (fin) => {
    const debut = Date.now();
    while (!retenues.get(fin).length) {
      if (Date.now() - debut > DELAI_RENDU) { return null; }
      await pause(20);
    }
    return retenues.get(fin)[0];
  };
  try {
    await page("Page.navigate", { url: `${plan.racine}${course.depart}` });
    for (const etape of course.etapes) {
      if (etape.attendre !== undefined) {
        if (!await arretee(etape.attendre)) { fautes.push(`${etape.attendre} jamais demandé`); }
      } else if (etape.refuser !== undefined || etape.laisser !== undefined) {
        const fin = etape.refuser ?? etape.laisser;
        const requestId = await arretee(fin);
        if (!requestId) { fautes.push(`${fin} jamais demandé`); continue; }
        retenues.get(fin).shift();
        await (etape.refuser !== undefined
          ? page("Fetch.failRequest", { requestId, errorReason: "Aborted" })
          : page("Fetch.continueRequest", { requestId }));
      } else if (etape.geste !== undefined) {
        // Un geste sur ce que la page ne porte pas se dit, sans arrêter la course.
        await evaluer(etape.geste).catch((erreur) => {
          fautes.push(`geste manqué : ${etape.geste.slice(0, 80)} — ${String(erreur).slice(0, 80)}`);
        });
      } else if (etape.jusqua !== undefined) {
        const debut = Date.now();
        while (!await evaluer(etape.jusqua).catch(() => false)) {
          if (Date.now() - debut > DELAI_RENDU) { fautes.push(`jamais vrai : ${etape.jusqua}`); break; }
          await pause(50);
        }
      } else if (etape.cliquer !== undefined) {
        // Un vrai clic de souris, au point que dit l'étape : ce que le
        // navigateur fait de lui-même, un fond de dialogue qui le ferme, ne
        // répond pas au clic qu'un script simule.
        // Un sélecteur vise le centre du premier élément qui y répond,
        // amené d'abord au milieu de l'écran.
        const { x, y } = typeof etape.cliquer === "string"
          ? await evaluer(`(() => {
              const el = document.querySelector(${JSON.stringify(etape.cliquer)});
              el.scrollIntoView({ block: "center", inline: "nearest" });
              const b = el.getBoundingClientRect();
              return { x: b.left + b.width / 2, y: b.top + b.height / 2 };
            })()`)
          : etape.cliquer;
        for (const type of ["mousePressed", "mouseReleased"]) {
          await page("Input.dispatchMouseEvent", { type, x, y, button: "left", clickCount: 1 });
        }
      } else if (etape.touche !== undefined) {
        // Une vraie touche du clavier, ainsi `Escape`.
        for (const type of ["keyDown", "keyUp"]) {
          await page("Input.dispatchKeyEvent", { type, key: etape.touche, code: etape.touche,
            windowsVirtualKeyCode: etape.touche === "Escape" ? 27 : 0 });
        }
      } else if (etape.pause !== undefined) {
        await pause(etape.pause);
      } else if (etape.noter !== undefined) {
        notes[etape.noter] = await evaluer(etape.valeur ?? MESURER(ecran));
      }
    }
    return { nom: course.nom, ecran: ecran.largeur,
      ...(await evaluer(course.rendre ?? "({})")), notes, fautes,
      erreurs: [...erreursDeLaPage] };
  } finally {
    // Ce qui est encore retenu passe : la course suivante part d'un navigateur libre.
    if (retenues.size) { await page("Fetch.disable"); }
    retenues.clear();
  }
}

// -- le style de chaque page -------------------------------------------------

/**
 * Chaque élément de la page : sa boîte, et ce que le style décide de lui.
 *
 * Un élément en ligne sans décor — ni fond, ni bordure, ni marge intérieure ou
 * extérieure, ni contour — ne peint rien de lui-même : sa boîte est celle de
 * ce qu'il porte, mesurée sur son contenu. Le cadre que Chromium lui rend en
 * dépend sinon : sans boîte à lui, celui de ses enfants ; avec, la hauteur de
 * sa police, un point de moins sous le pointillé d'un mot du glossaire. Et
 * Chromium la lui donne ou non selon le chargement, ce qui rougissait la suite
 * une fois sur dix, la page peinte pareil.
 */
const INSTANTANE = `(() => {
  const proprietes = ["display", "visibility", "color", "background-color", "font-size",
    "font-weight", "font-family", "line-height", "text-transform"];
  const nul = (style, ...cles) => cles.every((cle) => parseFloat(style.getPropertyValue(cle)) === 0);
  const sansDecor = (style) => style.display === "inline" && style.outlineStyle === "none"
    && style.backgroundImage === "none" && /^rgba\\(.*, 0\\)$/.test(style.backgroundColor)
    && ["top", "right", "bottom", "left"].every((cote) => nul(style,
      \`padding-\${cote}\`, \`margin-\${cote}\`, \`border-\${cote}-width\`));
  return [...document.querySelectorAll("body *")].map((el) => {
    const style = getComputedStyle(el);
    let boite = el.getBoundingClientRect();
    if (sansDecor(style) && el.firstChild) {
      const contenu = document.createRange();
      contenu.selectNodeContents(el);
      boite = contenu.getBoundingClientRect();
    }
    const classes = typeof el.className === "string" && el.className.trim()
      ? "." + el.className.trim().split(/\\s+/).join(".") : "";
    return [el.tagName.toLowerCase() + (el.id ? "#" + el.id : "") + classes,
      Math.round(boite.x), Math.round(boite.y), Math.round(boite.width),
      Math.round(boite.height), ...proprietes.map((p) => style.getPropertyValue(p))].join(" | ");
  });
})()`;

/** La feuille entière est-elle effective ? Attend jusqu'à cinq secondes. */
const FEUILLE_EFFECTIVE = `new Promise((resoudre) => {
  const debut = Date.now();
  const sonder = () => {
    const lien = document.querySelector("link[data-feuille]");
    if (!lien || lien.media === "all" || Date.now() - debut > 5000) {
      resoudre(lien ? lien.media : "absent");
      return;
    }
    setTimeout(sonder, 40);
  };
  sonder();
})`;

/**
 * Donne sa propre boîte à chaque mot du glossaire, élément en ligne sans décor,
 * comme Chromium le fait parfois de lui-même en chargeant une page : un contour
 * posé puis ôté suffit, la boîte reste. Rend le nombre de mots dont le cadre a
 * bougé.
 */
const FORCER_LES_BOITES = `(() => {
  const enLigne = [...document.querySelectorAll("span.mot")];
  const avant = enLigne.map((el) => el.getBoundingClientRect().height);
  enLigne.forEach((el) => { el.style.outline = "1px solid"; });
  document.body.offsetHeight;
  enLigne.forEach((el) => { el.style.outline = ""; if (!el.style.length) { el.removeAttribute("style"); } });
  document.body.offsetHeight;
  return enLigne.filter((el, i) => el.getBoundingClientRect().height !== avant[i]).length;
})()`;

async function mesurerLeStyle({ route, largeur, hauteur, sans_onload: sansOnload,
  boites_forcees: boitesForcees }) {
  await poserLEcran({ largeur, hauteur });
  if (sansOnload) {
    await page("Fetch.enable", { patterns: [{ urlPattern: "*", resourceType: "Document",
      requestStage: "Response" }] });
    try {
      await ouvrir(route);
    } finally {
      await page("Fetch.disable");
    }
    return { route, largeur, sans_onload: true, media: await evaluer(FEUILLE_EFFECTIVE) };
  }
  await ouvrir(route);
  const media = await evaluer(FEUILLE_EFFECTIVE);
  // La feuille devenue effective apporte ses propres @font-face, qui se
  // chargent à leur tour : sans les attendre, une machine chargée mesure la
  // page sur la police de repli, un point plus basse (suite rouge du 9 novembre).
  await evaluer("document.fonts.ready.then(() => new Promise((r) => "
    + "requestAnimationFrame(() => requestAnimationFrame(() => r(true)))))");
  const entiere = await evaluer(INSTANTANE);
  await page("Fetch.enable", { patterns: [{ urlPattern: "*moteur/style.css", requestStage: "Request" }] });
  let seule;
  try {
    await ouvrir(route);
    if (boitesForcees) { boitesForcees = await evaluer(FORCER_LES_BOITES); }
    seule = await evaluer(INSTANTANE);
  } finally {
    await page("Fetch.disable");
  }
  const ecarts = [];
  if (seule.length !== entiere.length) {
    ecarts.push(`${seule.length} éléments avec le seul style, ${entiere.length} avec la feuille entière`);
  }
  for (let i = 0; i < Math.min(seule.length, entiere.length) && ecarts.length < 6; i += 1) {
    if (seule[i] !== entiere[i]) { ecarts.push(`seul : ${seule[i]} — entière : ${entiere[i]}`); }
  }
  return { route, largeur, media, elements: entiere.length, ecarts, boites_forcees: boitesForcees };
}

// -- la visite ---------------------------------------------------------------

const resultats = [];
try {
  for (const ecran of plan.ecrans) {
    await poserLEcran(ecran);
    for (const route of plan.routes) {
      erreursDeLaPage.length = 0;
      alertesDesOutils.length = 0;
      // Chaque page est ouverte à la largeur qu'on mesure.
      await ouvrir(route);
      const replie = await evaluer(MESURER(ecran));
      await evaluer(`(() => {
        for (const d of document.querySelectorAll("#contenu details")) d.open = true;
        return true;
      })()`);
      await evaluer("new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(() => r(true))))");
      const deplie = await evaluer(MESURER(ecran));
      const image = replie.schemas.length ? await evaluer(IMAGE_DES_SCHEMAS) : null;
      // La fenêtre qu'on rétrécit, au large, sur une page qui pose des
      // schémas de front : ce qu'elle redessine, écran après écran. Puis
      // l'écran de la visite.
      let retrecie = null;
      if (replie.schemas.length && plan.retrecir?.depuis === ecran.largeur) {
        retrecie = [];
        for (const vers of plan.retrecir.vers) {
          const redessinee = await changerDEcran(vers);
          retrecie.push({ largeur: vers.largeur, hauteur: vers.hauteur, redessinee,
            schemas: await evaluer(SCHEMAS_DESSINES) });
        }
        await changerDEcran(ecran);
      }
      resultats.push({
        largeur: ecran.largeur, hauteur: ecran.hauteur, route,
        replie, deplie, image, retrecie, erreurs: [...erreursDeLaPage],
        alertes: [...new Set(await Promise.all(alertesDesOutils))],
      });
    }
  }
  // Chaque route ouverte à neuf, comme Lighthouse l'ouvre : ce que la page
  // décale en se chargeant, jusqu'à la fin du rendu et des polices (action
  // 174). Le CLS est la fenêtre de session la plus lourde, comme le compte
  // web-vitals : des décalages à moins d'une seconde l'un de l'autre, sur cinq
  // secondes au plus.
  const chargements = [];
  for (const ecran of plan.chargements || []) {
    await poserLEcran(ecran);
    for (const route of plan.routes) {
      await ouvrir(route);
      await evaluer("new Promise((r) => setTimeout(() => r(true), 300))");
      const decalages = await evaluer("window.decalagesDuChargement");
      let cls = 0;
      let fenetre = 0;
      let debut = 0;
      let precedent = -Infinity;
      for (const { instant, valeur } of decalages) {
        if (instant - precedent > 1000 || instant - debut > 5000) {
          fenetre = 0;
          debut = instant;
        }
        fenetre += valeur;
        precedent = instant;
        cls = Math.max(cls, fenetre);
      }
      chargements.push({ largeur: ecran.largeur, route, cls, decalages });
    }
  }
  const adresses = [];
  for (const scenario of plan.adresses || []) {
    adresses.push(await jouerUnScenario(scenario));
  }
  const styles = [];
  for (const cas of plan.styles || []) {
    styles.push(await mesurerLeStyle(cas));
  }
  const courses = [];
  for (const course of plan.courses || []) {
    courses.push(await jouerUneCourse(course));
  }
  process.stdout.write(JSON.stringify({ visites: resultats, chargements, adresses, styles,
    courses }));
} catch (erreur) {
  process.stderr.write(String(erreur?.stack || erreur));
  process.exitCode = 1;
} finally {
  ws.close();
  fermer();
}
