/**
 * Contenu des pages : formulaire, résultats, cas types, méthode, données.
 *
 * C'est le texte du site, écrit une fois, en JavaScript (docs/architecture.md,
 * § 8). Ce qui est du calcul n'est pas ici : la lecture de la saisie vit dans
 * ``saisie.js``, son seul exemplaire depuis l'action 161, et le contexte du
 * site dans ``contexte.js``, qui porte une partie de
 * ``src/retraite_notionnelle/contexte.py``.
 *
 * Les pages sont figées en témoins, dans ``tests/temoins/pages.json``, par
 * ``scripts/construire_temoins.py``, qui les fait rendre par ce fichier ;
 * ``tests/test_web.py`` les rend de nouveau et les compare
 * (``test_les_temoins_du_portage_sont_a_jour``), et un changement de texte se
 * lit, mot par mot, dans le diff de ces témoins.
 *
 * L'ancien rendu Python, ``web/pages.py``, se relit dans l'historique git au
 * repère `phase-7` : ses docstrings y gardent l'histoire complète des choix que
 * les commentaires ci-dessous résument.
 */

import { ANCIENNES_ROUTES } from "./adresses.js";
import {
  MOIS_PAR_AN, NOMS_DE_MOIS, DateMois, enMois, formaterAge, moisTravailles,
} from "./calendrier.js";
import {
  AFFILIATIONS_AGRICOLES, CONJOINTS_COLLABORATEURS, INTERRUPTIONS_DE_RUPTURE,
  ancrageSalaireMoyen, bornesDeformation, anneeDEntree, salaireMoyenAnnuel,
} from "./carriere.js";
import * as chrono from "./chronologie.js";
import { repartition } from "./capitalisation.js";
import { CourbeTauxSansRisque } from "./taux.js";
import {
  ContributionsEmployeurPubliques, FAMILLES_STATUT, MinimumVieillesse, formaterBorne,
} from "./regimes.js";
import {
  AgeConversionDroitsAcquis, ContributionEtat, ModeAgeReference, ModeIndexation,
  PARAMETRES_DEFAUT, PartCotisation,
  RevalorisationStock, SituationFoyer, TableConversion, avec, cleParametres,
  tauxCapitalisationApplique, tauxCapitalisationVolontaireApplique,
  tauxRetraitePropose,
  sousRegimeFrais,
  sousRegimeTaux,
} from "./config.js";
import { AssietteActivite } from "./assiette.js";
import { AssietteTva } from "./tva.js";
import { chargerFrontiere } from "./frontiere.js";
import {
  AGIRC_ARRCO as AGIRC_ARRCO_DU_CUMUL, COMPLEMENTAIRES_DES_INDEPENDANTS,
  COMPLEMENTAIRES_DES_LIBERAUX, PRIORITE as PRIORITE_DU_CUMUL,
} from "./droit/cumul.js";
import { partsDeLaMajoration, periodeDeLiquidation } from "./droit/commun.js";
import { supposeAuxAteliers } from "./droit/compter.js";
import { coordonner } from "./droit/coordonner.js";
import { premiereOuverture } from "./droit/departs.js";
import { pereDUnRegimeSpecial } from "./droit/ouvrir.js";
import { FICHE_DE_L_AGE_D_AFFILIATION } from "./droit/preparer.js";
import {
  radiations as radiationsALaLimite, radier as radierALaLimite,
} from "./droit/limite_age.js";
import { financer } from "./bilan.js";
import { COMPOSANTE_GARANTIE } from "./agregats.js";
import { CaracteristiquesRetraites } from "./caracteristiques.js";
import { CreditsMinisteres } from "./credits-ministeres.js";
import { DistributionPensions } from "./distribution.js";
import { complementGarantie, coutGarantie, coutGarantieParSexe } from "./garantie.js";
import { SYSTEMES, DepensesRetraite } from "./depenses.js";
import {
  GROUPES,
  ORGANISMES,
  POSTES,
  POSTES_TRANSFERTS,
  ComptesRetraite,
  depenseMaximaleToutesVariantes,
  varianteDuScenario,
} from "./equilibre.js";
import { Restitution } from "./restitution.js";
import {
  ETAGE_CAPITALISE, ETAGE_NOTIONNEL, ageDEquilibre, fluxDesSystemes, pensionParEtage,
  referenceDuCompte, revenusAutourDuDepart,
} from "./cycle-de-vie.js";
import { Indexation } from "./indexation.js";
import { echapper, formatFixe, formatG } from "./format.js";
import * as g from "./gabarit.js";
import { Fiabilite, nomFiabilite } from "./serie.js";
import {
  REGLE_FONCTION_PUBLIQUE, REGLE_GENERALE, REGLE_POINT, REGLE_REGIME_SPECIAL,
} from "./revalorisation.js";
import { Incidence, salaireBrutDepuisNet, salaireNetDepuisBrut } from "./remuneration.js";
import { Simulateur, niveauPourPension } from "./simulateur.js";
import {
  AGES_REFERENCE, AGE_DEBUT_MAXIMAL, AGE_DEBUT_MINIMAL, AGE_LIQUIDATION_MAXIMAL,
  AGE_LIQUIDATION_MINIMAL, ANNEE_MAXIMALE, ANNEE_MINIMALE, CLES_MODELISATION,
  CODES_SANS_EMPLOI, CONTRIBUTIONS_ETAT, CONVERSIONS_ACQUIS, CUMUL, DEFAUTS,
  EMPLOYEURS_APRES_DEPART, PREFIXE_DEMANDE, PREFIXE_ENTREE,
  ACTIVITES_A_L_ETRANGER, AUTRE_ETAT, ENFANTS_MAXIMUM, ETRANGER_MAXIMUM, ErreurSaisie,
  MUTUELLE_MAXIMUM, ASSIMILEES_MAXIMUM, DISPOSITIFS_D_INSERTION, MOTIFS_D_ASSIMILATION,
  INDEXATIONS, LISSAGE_MAXIMUM, METIERS_MAXIMUM,
  MODES_MONTANT, NAISSANCE_MAXIMALE, NAISSANCE_MINIMALE, OUI, PARTS_COTISATION,
  HYPOTHESES_ESPERANCE_VIE, POPULATIONS, PROFILS, PROJECTIONS, RATTACHEMENTS, REGIMES_FRAIS, REGIMES_TAUX,
  RELEVE_MAXIMUM, REVALORISATIONS_STOCK, SAISIES, SAISIE_DE_LA_SITUATION,
  SALAIRE_DEFAUT, SANS_EMPLOI, SITUATIONS, SITUATIONS_FOYER, Saisie, TABLES,
  MOIS_DE_GUERRE_MAXIMUM, TRAJECTOIRES_EMPLOI, TRAVAUX_MANUELS, UNITES_REVENU, age, entier, estEntier, jourEnClair,
  CATEGORIES_INVALIDITE,
  ABATTEMENTS_MICRO, ACTIVITES_MICRO, MALADIE_MICRO, STATUT_MICRO, BAREMES_LODEOM,
  DEPARTEMENTS_OUTRE_MER,
  ASSIETTES_COLLABORATEUR, PARTS_COLLABORATEUR, INDICES, STATUTS_A_L_INDICE,
  EMPLOIS_BANQUE, STATUT_BANQUE, STATUT_IEG, SERVICES_CLASSES_MAXIMUM,
  nombreBrut, parmi, reel, refus,
} from "./saisie.js";
import {
  Montants,
} from "./contexte.js";

// Précision du multiple du salaire moyen, en décimales et en pas. Les deux
// doivent rester d'accord : le lien de bascule écrit un multiple arrondi à
// DECIMALES_MULTIPLE, et un navigateur refuse de soumettre un nombre qui ne
// tombe pas sur le `step` déclaré par le champ. Le millième n'est pas gratuit :
// il vaut trois euros cinquante par mois, ce qui borne la fidélité d'un
// aller-retour entre les deux unités — au centième, l'écart atteignait vingt
// euros.
export const DECIMALES_MULTIPLE = 3;
export const PAS_MULTIPLE = 10 ** -DECIMALES_MULTIPLE;

// Décimales des coefficients qui font une CHAÎNE DE CALCUL affichée : le
// diviseur de conversion, le coefficient de revalorisation, le rendement
// cumulé. Elles ne sont pas décoratives — elles sont mesurées, et mesurées SUR
// LES VALEURS AFFICHÉES : calibrées sur les valeurs exactes du modèle, elles
// paraissaient suffire une décimale plus tôt, parce que la mesure ignorait
// l'arrondi des lignes que le lecteur, lui, a sous les yeux.
//
// Écart maximal de la ligne reconstituée, sur cinquante-deux carrières :
//
//                       4 déc.    5 déc.    6 déc.
//   a) × diviseur       2,70 €    0,57 €    0,57 €
//   capital ÷ diviseur  0,10 €    0,02 €    0,02 €
//   b) × revalorisation 62,27 €   6,47 €    1,23 €
//   cotisations × rendt 50,92 €   5,09 €    1,07 €
//
// Au-delà, le gain s'arrête : ce qui reste vient de ce que les capitaux
// s'affichent à l'euro, ce qui borne toute reconstitution à un demi-euro par
// terme, et cette borne-là ne se rachète pas par des décimales.
export const DECIMALES_DIVISEUR = 5;
export const DECIMALES_FACTEUR = 6;

/**
 * Âge auquel s'arrête la trajectoire individuelle. Les tables de mortalité du
 * modèle vont jusqu'à 120 ans : ce n'est pas la table qui s'arrête tôt, c'est
 * la MOYENNE par laquelle le capital notionnel est divisé. Un graphique qui
 * s'arrêterait à cette moyenne cacherait justement ce qu'il doit montrer — que
 * la moitié d'une génération lui survit. À 105 ans, le modèle donne encore une
 * personne sur dix vivante parmi celles parties à 64 ans : la borne n'est pas
 * une fantaisie, elle est le bout de la distribution, pas son milieu.
 */
export const AGE_MAXIMUM_TRAJECTOIRE = 105;

/**
 * Les six courbes : attribut du modèle, variable CSS de couleur — la même que
 * la barre du haut, pour qu'une couleur désigne partout le même scénario — et
 * le chiffre posé au bout de la courbe. Ce chiffre n'est pas décoratif : la
 * palette à quatre systèmes tient le contrôle de séparation daltonienne, ce
 * (pire paire voisine : ΔE 4,3 sous deutéranopie), et six courbes qui se
 * croisent ne peuvent pas être identifiées par la couleur seule.
 */
/**
 * LES QUATRE SYSTÈMES QUE LE SITE COMPARE, dans l'ordre où il les montre.
 *
 * Le modèle en calcule six et continue de le faire : ses deux variantes « dès
 * la bascule » — droits acquis convertis en capital, règles notionnelles
 * ensuite — restent dans `Comparaison`, dans `cout.SCENARIOS` et dans les tests
 * du moteur. Ce sont les seules qui lisent l'âge de référence, et c'est ce qui
 * les rendait utiles : elles mesuraient le coût d'une bascule sans
 * rétroactivité.
 *
 * Elles ne sont plus MONTRÉES. Le site ne pose plus la question à laquelle
 * elles répondaient : la proposition du parti est rétroactive, et offrir six
 * comparaisons quand quatre suffisent faisait payer au lecteur le prix d'une
 * hésitation qui n'est plus la nôtre. Retirer leur affichage retire avec elles
 * toute la mécanique de conversion des droits acquis — la fiche de l'âge de
 * référence, son avertissement, le dépliant « ligne à ligne » et deux options
 * du formulaire —, ce qui a été décidé en connaissance de cause.
 *
 * Un seul endroit décide, et tout le site le lit : les barres de Simuler, les
 * courbes de la Trajectoire, les grilles de Cas types, le comparatif de Coût.
 */
export const SCENARIOS_MONTRES = [
  "actuel",
  "notionnel_retroactif",
  "notionnel_retroactif_employeur",
  "notionnel_liberal",
];

/**
 * Le libellé de chaque système partout où le site le NOMME — tableaux de la
 * page Coût, légendes des graphiques, en-têtes de ligne. Court, parce qu'il
 * tient dans une cellule ; numéroté de 1 à 4, comme les barres de Simuler.
 *
 * La nomenclature du MODÈLE, elle, ne bouge pas : `cout.SCENARIOS` numérote
 * toujours ses six scénarios de 1 à 6, et c'est elle que lisent les tests du
 * moteur et les fichiers de données. Les deux ne se rencontrent jamais —
 * aucune page n'affiche plus un libellé venu du modèle.
 */
const LIBELLES_SYSTEMES = {
  actuel: "1. Système de répartition actuel",
  notionnel_retroactif: "2. Compte notionnel, part salariale",
  notionnel_retroactif_employeur: "3. Compte notionnel, les deux parts",
  notionnel_liberal: "4. La proposition libérale",
};

/** Les mêmes, appariés et dans l'ordre. */
export const SCENARIOS_COMPARES = SCENARIOS_MONTRES.map(
  (scenario) => [scenario, LIBELLES_SYSTEMES[scenario]],
);

/**
 * Les quatre courbes : attribut du modèle, variable CSS de couleur, et le
 * chiffre posé au bout de la courbe.
 */
export const TRAJECTOIRE = [
  ["actuel", "--actuel", "1"],
  ["notionnel_retroactif", "--retroactif", "2"],
  ["notionnel_retroactif_employeur", "--retroactif-employeur", "3"],
  ["notionnel_liberal", "--liberal", "4"],
];

// L'année où le routage commence : la première période de tout statut. Un
// statut dont le régime naît plus tard le dit dans le menu — « (depuis
// 1977) » —, celui de 1930 n'a rien à dater.
export const ANNEE_MODELE = 1930;
/** Rang de chaque métier, tel que le formulaire l'annonce. */
export const RANGS_METIER = ["premier", "deuxième", "troisième", "quatrième",
  "cinquième", "sixième", "septième", "huitième"];

/** Le libellé d'un motif, pour le résumé de carrière. */
const LIBELLES_SANS_EMPLOI = Object.fromEntries(SANS_EMPLOI);

/**
 * Trois points de la courbe publiée, montrés pour en donner la forme. Ce ne
 * sont plus les maturités d'une échelle — le pilier achète celle de son
 * horizon, n'importe laquelle des trente que la BCE cote — mais trois repères
 * de lecture : le court, le milieu, le bout.
 */
const MATURITES_MONTREES = [2, 10, 30];

/** Le premier du mois est un ORDINAL en français : « 1er », et non « 1 ». */
/** « 2026-09-13 » -> « 13 septembre 2026 », la date telle qu'on la lit. */
export function dateEnClair(iso) {
  const [annee, mois, jour] = iso.split("-").map(Number);
  return `${jourEnClair(jour)} ${NOMS_DE_MOIS[mois - 1]} ${annee}`;
}

/**
 * Ce que `round(valeur, decimales)` fait en Python : l'arrondi au pair, sur le
 * développement décimal exact du flottant. `Math.round` monterait les demis,
 * là où Python les envoie au chiffre pair. La règle date du temps où les
 * rendus des deux moteurs étaient comparés caractère par caractère ; elle
 * reste, pour que les nombres qu'une page écrit dans ses adresses soient ceux
 * que ses témoins ont figés.
 */
function arrondir(valeur, decimales) {
  return Number(formatFixe(valeur, decimales));
}

/** Titre de chaque page, dans l'ordre de la navigation. */
/**
 * La description de chaque page, pour la balise `<meta name="description">`
 * que le routeur (`routeur.js`) réécrit à chaque rendu — comme il réécrit le
 * titre. Une phrase par page, qui dit ce qu'on y trouve. Le site tient dans une
 * seule page servie une fois : c'est le navigateur, et non le serveur, qui
 * pose cette description, ce qui vaut pour qui partage ou enregistre la page,
 * et moins pour un robot qui n'exécute pas le script.
 */
export const DESCRIPTIONS = {
  "/": "Le programme du Parti libéral français pour les retraites : chaque "
    + "pension vaut ce qui a été cotisé, sur un compte à votre nom, en euros, "
    + "avec un plancher pour chacun dès 65 ans — et le simulateur qui le "
    + "chiffre, carrière par carrière.",
  "/simuler": "Votre retraite selon les règles d'aujourd'hui, et selon notre "
    + "proposition. Le calcul se fait dans votre navigateur : rien n'est "
    + "envoyé.",
  "/cas-types": "Treize métiers, sept générations : ce que chaque pension "
    + "deviendrait avec notre proposition, comparée à celle d'aujourd'hui.",
  "/cout": "Ce que la retraite coûte, qui la paie et ce qui manque, de 1959 à "
    + "2070, aujourd'hui et avec notre proposition.",
  "/risque": "Votre retraite sera-t-elle payée ? Ce que la recherche sait d'un "
    + "système qui ne met rien de côté, et ce que les comptes du COR en "
    + "disent pour la France.",
  "/avantages": "Ce que la retraite verse sans que personne l'ait cotisé : "
    + "quels droits, depuis quand, et combien ils coûtent.",
  "/methode": "Comment votre pension se calcule avec notre compte, en trois "
    + "opérations, et d'où viennent les chiffres du site.",
  "/partager": "Les chiffres du programme au format des réseaux sociaux, "
    + `1200 × 675, en filigrane ${g.SIGNATURE} : le plancher, le taux, `
    + "le déficit, la SNCF et la RATP, les factures d'énergie, et l'appel au "
    + "simulateur.",
  "/saviez-vous": "Douze règles du système de retraite actuel en une carte "
    + "chacune : les seuils, les cotisations sans droits, la réversion, les "
    + "caisses à part. Chaque carte cite le texte officiel qui la fonde.",
  "/regimes": "Chaque régime de retraite, comment il marche : qui paie pour "
    + "qui, comment on y gagne des droits, comment la pension se calcule, "
    + "d'où vient son argent et qui décide.",
};

export const TITRES = {
  "/": "Programme",
  "/simuler": "Simuler",
  "/cout": "Coût",
  "/risque": "Pourquoi changer",
  "/partager": "Partager",
  "/saviez-vous": "Le saviez-vous ?",
  "/regimes": "Les régimes de retraite",
  "/cas-types": "Carrières types",
  "/avantages": "Droits non cotisés",
  "/methode": "Méthode et sources",
};

/**
 * Les adresses de deux pages qui n'existent plus vivent avec les adresses
 * (`adresses.js`, action 174) : `rendre` les lit pour rendre la page qui les a
 * remplacées, et les réexporte pour qui les cherchait ici.
 */
export { ANCIENNES_ROUTES };

/**
 * Contenu d'une page : ``[titre, corps HTML]``. Les erreurs de saisie sont
 * rendues dans la page, jamais levées : une adresse mal formée doit afficher un
 * message, pas une trace d'exécution.
 *
 * `/simuler` lit `parametres` en entier : c'est la page que l'adresse paramètre
 * carrière comprise. Les trois pages qui AGRÈGENT — Cas types, Coût, Avantages —
 * n'en lisent que ce qu'elles REGARDENT : elles montrent la référence, et elle
 * seule, depuis le 11 octobre 2026 (`agregee`). Les adresses de
 * `ANCIENNES_ROUTES` rendent la page qui les a remplacées ; toute autre adresse
 * inconnue retombe sur l'accueil.
 *
 * C'est ici, et nulle part ailleurs, que les réglages sont posés pour les liens
 * de la page à venir : `rendre` est le point d'entrée unique du rendu, et les y
 * poser à chaque appel — fût-ce à vide — garantit qu'aucune page n'hérite des
 * réglages de la précédente. La largeur de la colonne aussi, que les
 * graphiques épousent (`g.poserEcran`) : `null`, la page se rend au large.
 */
export function rendre(contexte, cheminDemande, parametres = null, largeur = null) {
  g.poserEcran(largeur);
  const chemin = (ANCIENNES_ROUTES[cheminDemande] || [cheminDemande])[0];
  g.poserPage(chemin);
  const requete = parametres || {};
  let regles;
  let refus = "";
  try {
    regles = Saisie.modelisation(requete);
  } catch (erreur) {
    if (fauteDeProgramme(erreur)) throw erreur;
    // Un réglage hors bornes ne doit pas emporter la page : elle se rend sous
    // les règles par défaut, précédée de la phrase qui dit pourquoi.
    regles = new Saisie();
    refus = messageErreur(erreur.message);
  }
  g.poserOptions(regles.requeteModelisation());

  if (chemin === "/partager") {
    return [TITRES[chemin], partager(contexte)];
  }
  if (chemin === "/saviez-vous") {
    return [TITRES[chemin], saviezVous()];
  }
  if (chemin === "/regimes") {
    return [TITRES[chemin], regimesDeRetraite(contexte)];
  }
  if (chemin in PAGES_AGREGEES) {
    return [TITRES[chemin], refus + agregee(chemin, contexte, regles, requete)];
  }
  if (chemin === "/risque") {
    return [TITRES[chemin], risque(contexte)];
  }
  if (chemin === "/methode") {
    return [TITRES[chemin], methode(contexte)];
  }
  if (chemin !== "/simuler") {
    return [TITRES["/"], programme(contexte)];
  }

  let saisie;
  try {
    saisie = Saisie.depuisRequete(requete, false, contexte.paquet.presomptions);
  } catch (erreur) {
    if (!(erreur instanceof ErreurSaisie)) {
      throw erreur;
    }
    // UNE SAISIE REFUSÉE SE REMONTRE TELLE QU'ELLE A ÉTÉ ENVOYÉE, autant
    // qu'elle se lit. Le formulaire repartait de l'exemple : une date de trop,
    // et c'était toute la carrière à retaper — trois métiers, un revenu, les
    // options — pour corriger un seul champ. Le refus dit quoi corriger ; le
    // formulaire garde le reste.
    const telle = saisieRefusee(requete, contexte.paquet.presomptions);
    if (telle) {
      try {
        return [TITRES["/simuler"],
          messageErreur(erreur.message) + formulaire(telle, contexte)];
      } catch (autre) {
        if (fauteDeProgramme(autre)) throw autre;
      }
    }
    // Ce qui ne se lit même pas ainsi — une adresse forgée à la main — ou ne
    // se montre pas : le formulaire repart de ses valeurs par défaut — c'est
    // ce qui permet de le réafficher quoi qu'ait porté l'adresse —, mais il
    // garde l'unité de saisie : sans cela, une faute de frappe sur l'année de
    // naissance renverrait en euros quelqu'un qui raisonnait en multiples, avec
    // des nombres de l'autre unité sous les yeux.
    const unite = parmi(requete, "unite_revenu", UNITES_REVENU,
      DEFAUTS.unite_revenu);
    // Il garde aussi ce qui décide de sa FORME : la situation, ce qu'on
    // saisit, le net ou le brut. Un retraité qui se trompe de date retrouvait
    // sinon le formulaire d'un actif, champ de revenu à la place de sa
    // pension — et le script de la page, qui remet dans les champs ce qui
    // vient d'être refusé, n'avait plus où poser la pension saisie. Rien de
    // tout cela ne peut échouer : `parmi` retombe sur le défaut.
    const situation = parmi(requete, "situation", SITUATIONS, DEFAUTS.situation);
    // La saisie de repli sert au chapeau ET au formulaire : « saisie » est
    // resté indéfini, la construction ayant échoué.
    saisie = new Saisie({
      demandee: false, unite_revenu: unite, salaire: SALAIRE_DEFAUT[unite],
      montants: parmi(requete, "montants", MODES_MONTANT, DEFAUTS.montants),
      situation,
      saisie_par: parmi(requete, "saisie_par", SAISIES,
        SAISIE_DE_LA_SITUATION[situation]),
    });
    return [TITRES["/simuler"],
      messageErreur(erreur.message) + formulaire(saisie, contexte)];
  }

  // La comparaison se calcule une fois, pour les résultats ET pour le
  // formulaire : sa bascule net/brut traduit la pension saisie au taux de la
  // personne, que seule la simulation donne, et doit écrire le même lien que
  // celle des résultats.
  // Saisie refusée, données insuffisantes, régime inconnu : le message est
  // rendu dans la page. Une adresse mal formée doit afficher une phrase, pas
  // une trace d'exécution. Une faute de programme, elle, n'est pas une faute
  // de saisie et ne doit pas être présentée comme telle.
  let comparaison = null;
  let echec = null;
  if (saisie.demandee) {
    try {
      comparaison = contexte.simuler(saisie);
    } catch (erreur) {
      if (fauteDeProgramme(erreur)) throw erreur;
      echec = erreur;
    }
  }
  let corps = formulaire(saisie, contexte, comparaison);
  if (echec !== null) {
    corps += messageErreur(echec.message);
  } else if (comparaison !== null) {
    try {
      corps += resultats(contexte, saisie, comparaison);
    } catch (erreur) {
      if (fauteDeProgramme(erreur)) throw erreur;
      corps += messageErreur(erreur.message);
    }
  }
  return [TITRES["/simuler"], corps];
}

/**
 * Ce qu'une page REGARDE, page par page — à distinguer des RÉGLAGES, qui disent
 * sous quelles règles le modèle tourne et voyagent vers toutes les pages. Un
 * regard ne change aucun chiffre : il choisit lequel on montre, il ne vaut que
 * pour sa page, et une adresse qui en porte un pour une autre page est ignorée
 * plutôt que subie.
 *
 * `cascade` est l'année que la cascade de la page Coût décompose. Il est écrit
 * ici, et non dans `Saisie` : une année de lecture n'est pas une règle de
 * calcul, et la mettre parmi les réglages l'aurait fait voyager vers Cas types
 * et Avantages, qui n'ont rien à en faire. `solde` est le solde que le tableau
 * des leviers vise (`SOLDES_VISES`) : la table les porte tous, il choisit
 * lequel on montre.
 */
export const VUES_DE_PAGE = {
  "/cout": ["cascade", "flux", "solde"],
};

/**
 * Les trois pages qui AGRÈGENT : elles ne calculent aucune carrière saisie, et
 * ne montrent que la référence. Voir `agregee`.
 */
export const PAGES_AGREGEES = {
  "/cas-types": casTypes,
  "/cout": cout,
  "/avantages": avantages,
};

/**
 * Une page qui agrège, rendue sous les réglages de RÉFÉRENCE, quoi que
 * l'adresse demande.
 *
 * ELLE A PORTÉ LES RÉGLAGES DU SIMULATEUR jusqu'au 11 octobre 2026 : seize
 * champs, sous un bloc « Les règles du calcul », et deux réglages par
 * l'adresse, sous lesquels la page se recalculait chez le lecteur — cinq à neuf
 * secondes à la première visite. Le propriétaire les a retirés, sans rien
 * mettre à leur place (action 150) : la page montre la référence, et les
 * règles ne se changent plus qu'au simulateur, sur une carrière.
 *
 * `requete` ne lui sert donc plus qu'à ce qu'elle REGARDE — l'année que la
 * cascade de Coût décompose. Une adresse qui porte des réglages ne déplace
 * aucun chiffre : elle rend la référence sous un encadré qui le dit
 * (`encadreReference`), et les liens de la page continuent de les emporter
 * vers le simulateur, où ils valent.
 */
function agregee(chemin, contexte, saisie, requete = null) {
  const vues = VUES_DE_PAGE[chemin] || [];
  const regards = {};
  for (const [cle, valeur] of Object.entries(requete || {})) {
    if (vues.includes(cle)) { regards[cle] = valeur; }
  }
  return encadreReference(saisie)
    + PAGES_AGREGEES[chemin](contexte.pour(PARAMETRES_DEFAUT), regards);
}

/**
 * Le libellé d'un statut, et les dates entre lesquelles il se déclare :
 * « (depuis 1977) » pour un régime né après 1930, l'année où le modèle
 * commence ; « (recrutés avant septembre 2010) » pour un régime fermé.
 */
function libelleDate(affiliations, code) {
  const libelle = affiliations.libelle(code);
  const ouverture = affiliations.ouverture(code);
  const fermeture = affiliations.fermetureEntrants(code);
  const precisions = [];
  if (ouverture > ANNEE_MODELE) {
    precisions.push(`depuis ${ouverture}`);
  }
  if (fermeture !== null) {
    precisions.push(`recrutés avant ${formaterBorne(fermeture)}`);
  }
  if (precisions.length === 0) {
    return libelle;
  }
  return `${libelle} (${precisions.join(", ")})`;
}

/**
 * Les statuts du menu, ceux que la date d'entrée ferme désactivés. `entree`
 * est le mois où la période commence ; sans lui — la ligne vide du
 * formulaire —, tout est proposé. Chaque option fermée porte sa date en
 * `data-fermeture` : c'est ce que la page lit, dans le navigateur, pour
 * refaire ce tri quand la date de naissance ou celle du début change sous ses
 * yeux, sans attendre le calcul.
 *
 * `sansEmploi` ajoute, à la suite des métiers, les motifs de `SANS_EMPLOI` :
 * ce sont les lignes qui ne décrivent pas un emploi. La première ligne ne les
 * reçoit pas — une carrière commence quand on commence à travailler —, et
 * aucune date ne les ferme : on peut être au chômage en 1950 comme en 2050.
 *
 * `periodes` dit le statut et le mois de début des autres lignes : changer d'emploi à la SNCF ou à la RATP
 * n'est pas y entrer, et l'option porte les statuts du même contrat en `data-contrat`.
 */
export function optionsStatuts(affiliations, entree, sansEmploi = false, periodes = []) {
  // Les statuts sont rendus PAR FAMILLE — un `<optgroup>` par valeur de
  // FAMILLES_STATUT, dans l'ordre de cette table — : soixante-deux options à
  // la file ne se parcourent pas. Les périodes sans emploi forment le
  // dernier groupe.
  const parFamille = Object.fromEntries(
    Object.keys(FAMILLES_STATUT).map((famille) => [famille, []]),
  );
  for (const code of affiliations.codes) {
    // « Sans activité professionnelle » est une affiliation, mais c'est la même
    // chose que le motif du même nom : elle rejoint le groupe plutôt que d'y
    // figurer deux fois, sous deux libellés, pour le même résultat.
    if (sansEmploi && CODES_SANS_EMPLOI.has(code)) {
      continue;
    }
    // L'assurance volontaire se dit sur une période hors de France, non comme
    // un métier.
    if (!affiliations.auMenu(code)) {
      continue;
    }
    const fermeture = affiliations.fermetureEntrants(code);
    const contrat = affiliations.statutsDuContrat(code);
    const disponible = entree === null || fermeture === null
      || [entree, ...periodes.filter(([statut]) => contrat.includes(statut)).map(([, mois]) => mois)]
        .some(({ rang }) => rang < fermeture.rang);
    const attributs = fermeture === null
      ? {}
      : { "data-fermeture": `${fermeture.annee}-${String(fermeture.mois).padStart(2, "0")}` };
    if (fermeture !== null && contrat.length > 1) {
      attributs["data-contrat"] = contrat.slice(1).join(" ");
    }
    parFamille[affiliations.famille(code)].push(
      [code, libelleDate(affiliations, code), disponible, attributs],
    );
  }
  const groupes = Object.entries(FAMILLES_STATUT)
    .filter(([famille]) => parFamille[famille].length)
    .map(([famille, libelle]) => [libelle, parFamille[famille]]);
  if (sansEmploi) {
    groupes.push(["Sans emploi", SANS_EMPLOI.map(([code, libelle]) => [code, libelle])]);
  }
  return groupes;
}

function borneTexte(date) {
  return date === null ? null : `${date.annee}-${String(date.mois).padStart(2, "0")}`;
}

export function statuts(contexte) {
  const affiliations = contexte.simulateur().affiliations;
  return affiliations.codes.map((code) => ({
    code,
    libelle: affiliations.libelle(code),
    ouverture: affiliations.ouverture(code),
    fermeture_entrants: borneTexte(affiliations.fermetureEntrants(code)),
    releve_par: affiliations.relevePar(code),
  }));
}

// -- fragments ---------------------------------------------------------------

/**
 * Vrai si l'exception est une faute de PROGRAMME, non une faute de saisie.
 *
 * Le portage attrapait tout et affichait « Saisie refusée » : un TypeError du
 * moteur accusait donc le lecteur d'une erreur qui n'était pas la sienne — et
 * un bug du portage passait pour une adresse mal formée. Le rendu Python, qui
 * servait de référence jusqu'à la phase 8, ne nommait dans son « except » que
 * les fautes prévues : ErreurSaisie, DonneeInsuffisante, KeyError, ValueError.
 * Les exceptions ci-dessous sont l'équivalent JavaScript de ce qu'il ne
 * rattrapait pas ; elles remontent jusqu'au routeur, qui dit « Le calcul a
 * échoué » et en montre le détail, sans mettre la faute sur personne.
 */
/**
 * La saisie refusée, lue sans rien vérifier, pour être remontrée dans le
 * formulaire ; nulle si elle ne se lit même pas ainsi. Voir `rendre`.
 */
function saisieRefusee(requete, presomptions) {
  try {
    return Saisie.depuisRequete(requete, true, presomptions);
  } catch (erreur) {
    if (erreur instanceof ErreurSaisie) return null;
    throw erreur;
  }
}

function fauteDeProgramme(erreur) {
  return erreur instanceof TypeError
    || erreur instanceof ReferenceError
    || erreur instanceof RangeError
    || erreur instanceof SyntaxError;
}

function messageErreur(message) {
  return `<div class="erreur"><strong>Saisie refusée.</strong> ${echapper(message)}</div>`;
}

/**
 * Ce que le simulateur calcule, et ce que ses nombres sont.
 *
 * Deux conventions gouvernent tout ce que la page affiche, et le lecteur ne
 * peut deviner ni l'une ni l'autre : le moteur ne calcule que la pension du
 * PREMIER mois de retraite, et il l'écrit dans deux unités. Elles se disent ici
 * en deux paragraphes séparés, un par convention — les mêler en un seul les
 * rendait indémêlables.
 *
 * Le mot « aujourd'hui » n'y paraît qu'une fois, et pour la date. Il servait
 * aussi pour l'unité, et la page enchaînait « jamais la pension d'aujourd'hui »
 * et « en euros d'aujourd'hui » à une phrase d'intervalle : deux sens du même
 * mot dans un paragraphe qui prétendait lever une confusion.
 *
 * Les deux années citées sont celles de la saisie, et non des constantes
 * écrites dans le texte : le chapeau annonçait « à compter de 2026 » quand le
 * scénario 3 était calculé, à la demande du lecteur, à compter de 2035.
 */
/**
 * Ce que le simulateur calcule, sous le titre du formulaire.
 *
 * C'était un chapeau, un encadré et un dépliant — quatre-vingt-dix mots avant
 * le premier champ. Or on vient ici remplir des champs : tout ce qui s'y
 * interpose est du temps pris à quelqu'un qui a déjà décidé, et rien de ce qui
 * était écrit là n'est nécessaire pour remplir le formulaire. Ce qui compte
 * n'est pas perdu pour autant — il s'ouvre sous le point d'interrogation, et
 * les réserves qui pèsent sur un chiffre sont répétées à côté de ce chiffre, là
 * où elles servent.
 */
function bulleDuTitre(saisie) {
  return g.bulle(
    "Ce que ce formulaire calcule",
    "Votre carrière, calculée de quatre façons : les règles d'aujourd'hui, "
    + `<a href="${g.lien("/")}">notre compte</a> depuis 1941 ou à partir de `
    + `${saisie.bascule}, et notre proposition entière. Rien n'est envoyé, et `
    + "votre saisie ne se garde que dans votre navigateur.",
  );
}

/**
 * Ce qu'une ligne de carrière peut décrire, sous le titre de la section.
 *
 * Deux paragraphes tenaient là ce que la section montre déjà : des lignes qu'on
 * remplit. Ce qui ne se voit pas — qu'une ligne peut n'être pas un emploi, et
 * que la dernière dit alors quand l'activité s'arrête — est la seule chose qui
 * méritait d'être écrite, et elle est ici.
 */
function bulleDesRachats() {
  return g.bulle(
    "Les rachats de trimestres",
    "Le calcul ignore les trimestres rachetés (années d'études, années "
    + "incomplètes) et les versements pour la retraite. Si vous en avez, votre "
    + "pension du système actuel peut être plus élevée que celle affichée ici.",
  );
}

function bulleDesPeriodes() {
  return g.bulle(
    "Ce qu'une période peut être",
    "Un métier : chaque changement fait passer d'un régime à un autre, donc "
    + "d'un taux et d'un barème à un autre. Ou une période <strong>sans "
    + "emploi</strong> — chômage, maladie, élever un enfant, rien du tout —, "
    + "qui ne demande pas de revenu : c'est celui d'avant qui sert de "
    + "référence là où le droit ouvre malgré tout des points. La dernière "
    + "ligne dit donc aussi quand l'activité s'arrête, si elle s'arrête avant "
    + "le départ : sans elle, le calcul suppose qu'on a travaillé jusqu'au "
    + "dernier mois.",
  );
}

/**
 * Le nom de chaque réglage en français, et la liste où lire le libellé de sa
 * valeur quand elle en a un. Elle sert à DIRE quelles règles l'adresse porte :
 * « ces chiffres ne sont pas les vôtres » n'apprend rien si l'on ne dit pas
 * lesquelles.
 */
const LIBELLES_MODELISATION = Object.freeze({
  indexation: ["règle d'indexation", INDEXATIONS],
  lissage: ["lissage de l'indexation, en années", null],
  age_reference: ["âge de référence", AGES_REFERENCE],
  table: ["table de conversion", TABLES],
  population: ["population de la table de conversion", POPULATIONS],
  rattachement: ["rattachement au niveau de vie", RATTACHEMENTS],
  conversion_acquis: ["âge de conversion des droits acquis", CONVERSIONS_ACQUIS],
  part_cotisation: ["part de la cotisation portée au compte", PARTS_COTISATION],
  contribution_etat: ["contribution de l'État portée au compte", CONTRIBUTIONS_ETAT],
  foyer: ["situation de foyer", SITUATIONS_FOYER],
  projection: ["scénario macroéconomique", PROJECTIONS],
  esperance_vie: ["espérance de vie", HYPOTHESES_ESPERANCE_VIE],
  emploi: ["emploi projeté", TRAJECTOIRES_EMPLOI],
  stock: ["pensions en cours à la bascule", REVALORISATIONS_STOCK],
  reprise: ["part de l'avance couverte par la succession", null],
  frais: ["frais du pilier capitalisé", REGIMES_FRAIS],
  taux: ["taux futurs du pilier capitalisé", REGIMES_TAUX],
  bascule: ["année de bascule", null],
  euros: ["euros constants de", null],
});

/** Ce que le lecteur a changé, écrit en toutes lettres. */
function reglagesEnClair(saisie) {
  const dits = [];
  for (const cle of CLES_MODELISATION) {
    const valeur = saisie[cle];
    if (valeur === DEFAUTS[cle]) { continue; }
    const [nom, choix] = LIBELLES_MODELISATION[cle];
    const trouve = choix
      ? (choix.find(([code]) => code === valeur) || [null, String(valeur)])[1]
      : String(valeur);
    dits.push(`${nom} : ${trouve}`);
  }
  return dits.join(" ; ");
}

/**
 * L'encadré d'une page qui agrège, quand l'adresse porte des réglages.
 *
 * La page ne les applique pas : elle montre la référence, calculée une fois
 * pour toutes (`agregee`). Sans l'encadré, un lecteur arrivé avec d'autres
 * règles — par un lien partagé, ou depuis le simulateur — prendrait les
 * chiffres de la référence pour les siens. Il dit lesquelles la page laisse de
 * côté, et où elles valent : au simulateur, sur une carrière, où tous les liens
 * du site les emportent. Au défaut, rien n'est écrit, et la page est celle de
 * tout le monde.
 *
 * IL DISAIT L'INVERSE JUSQU'AU 10 OCTOBRE 2026 : « ces chiffres ne sont pas
 * ceux des réglages par défaut », quand la page se recalculait sous les règles
 * de l'adresse.
 */
function encadreReference(saisie) {
  if (!saisie.requeteModelisation()) { return ""; }
  return `<div class="encadre">
<p><strong>Ces chiffres sont ceux des réglages par défaut, pas des vôtres.</strong>
Cette page est calculée une fois pour toutes, sous les règles de référence.
Celles que porte votre adresse — ${echapper(reglagesEnClair(saisie))} — ne
valent qu'au <a href="${g.lien("/simuler")}">simulateur</a>, sur une carrière,
et tous les liens du site les y emportent.</p>
</div>`;
}

/**
 * Les deux réglages sans champ, en champs cachés.
 *
 * L'âge de référence et l'âge de conversion des droits acquis ne se règlent
 * que par l'adresse : un formulaire qui ne les porte pas les perd, et une
 * adresse qui les portait se retrouvait silencieusement ramenée au défaut au
 * premier « Calculer » du simulateur. Au défaut, rien n'est écrit : le défaut
 * n'a pas besoin de voyager.
 */
function reglagesSansChamp(saisie) {
  return ["age_reference", "conversion_acquis"]
    .filter((cle) => saisie[cle] !== DEFAUTS[cle])
    .map((cle) => g.cache(cle, String(saisie[cle])))
    .join("");
}

/**
 * Les huit réglages qui décrivent les RÈGLES, et non la carrière.
 *
 * Ils sont écrits ici une fois, et servent aux options du simulateur. Ils
 * servaient aussi, jusqu'au 11 octobre 2026, au bloc de réglages des trois
 * pages qui agrègent, qui n'en ont plus (`agregee`) : les écrire une seule
 * fois empêchait deux pages du même site de proposer deux jeux de règles qui
 * n'en sont qu'un.
 *
 * Les deux réglages restants — l'âge de référence et l'âge de conversion des
 * droits acquis — n'ont jamais eu de champ : ils ne se règlent que par
 * l'adresse. Le formulaire les emporte en champs cachés pour ne pas les perdre
 * à son passage (`reglagesSansChamp`).
 */
export function champsModelisation(saisie) {
  return [
    g.liste("indexation", "Règle d'indexation", INDEXATIONS, saisie.indexation,
      "revalorisation des comptes et des pensions", {},
      g.GLOSSAIRE["indexation"]),
    g.champ("lissage", "Lissage de l'indexation", saisie.lissage,
      "en années : 1 = aucun",
      "number", { min: "1", max: String(LISSAGE_MAXIMUM), step: "1" },
      "Une moyenne glissante appliquée à la règle choisie, quelle qu'elle "
      + "soit : 5 ans, c'est la fenêtre italienne."),
    g.liste("table", "Table de conversion", TABLES, saisie.table,
      "", {}, g.GLOSSAIRE["table de conversion"]),
    g.liste("population", "Population de la table", POPULATIONS, saisie.population,
      "", {}, "Par défaut, le diviseur suit la mortalité du vingtile de niveau "
      + "de vie où votre salaire vous place, d'après les tables de l'INSEE : "
      + "les 5 % les plus aisés vivent sept ans de plus à 65 ans que les 5 % "
      + "les plus modestes chez les hommes, et une table commune le leur "
      + "transférerait. « Population générale » revient à cette table "
      + "commune ; les autres imposent une population."),
    g.liste("rattachement", "Rattachement au niveau de vie", RATTACHEMENTS,
      saisie.rattachement,
      "", {}, "Ce qui vous place dans un vingtile : votre salaire rapporté au "
      + "salaire moyen, ou le rang de votre pension parmi les retraités, dans "
      + "la distribution de la DREES. Par la pension, le vingtile dépend de la "
      + "pension qui dépend du diviseur : le modèle itère jusqu'au point fixe."),
    g.liste("part_cotisation", "Part de la cotisation portée au compte",
      PARTS_COTISATION, saisie.part_cotisation,
      "salariale seule, ou salariale et patronale", {},
      g.GLOSSAIRE["part patronale"]),
    g.liste("contribution_etat", "Contribution de l'État portée au compte",
      CONTRIBUTIONS_ETAT, saisie.contribution_etat,
      "systèmes 3 et 4, agents de l'État seulement", {},
      "L'État ne verse pas une cotisation : il verse ce qu'il faut pour payer "
      + "toutes les pensions de l'année. La Cour des comptes n'en rattache à la "
      + "retraite de l'agent lui-même qu'un peu plus de la moitié pour un "
      + "civil, deux cinquièmes pour un militaire ; le reste paie "
      + "l'invalidité, les majorations pour enfants, les départs anticipés et "
      + "un déséquilibre démographique. Par défaut, le "
      + "compte ne reçoit que cette part, mesurée pour une seule année et "
      + "prêtée aux autres dans la même proportion ; « entière » lui porte tout "
      + "ce que l'État a versé."),
    g.liste("foyer", "Situation de foyer",
      SITUATIONS_FOYER, saisie.foyer,
      "la proposition libérale seulement", {},
      "Elle ne joue que sur l'allocation d'isolement de la garantie "
      + "vieillesse : 1 050 € par mois pour qui vit seul, 800 € par personne "
      + "à deux."),
    g.liste("projection", "Scénario macroéconomique", PROJECTIONS, saisie.projection,
      "au-delà de la dernière observation"),
    g.liste("esperance_vie", "Espérance de vie", HYPOTHESES_ESPERANCE_VIE,
      saisie.esperance_vie, "systèmes 2 à 6 seulement", {},
      "Les quotients de mortalité au-delà des derniers observés sont ceux "
      + "des projections de population 2026 de l'INSEE : l'hypothèse centrale "
      + "par défaut, ou l'une des deux variantes qui ôtent ou ajoutent trois "
      + "ans d'espérance de vie à la naissance en 2070. Elle décide du "
      + "diviseur, donc de la pension des comptes notionnels : qui vivra plus "
      + "longtemps touchera moins chaque mois. Le système 1 n'en lit rien."),
    g.liste("emploi", "Emploi projeté", TRAJECTOIRES_EMPLOI, saisie.emploi,
      "systèmes 2 à 6 seulement", {},
      "Au-delà de la dernière observation, la masse des salaires, qui est le "
      + "rendement des comptes notionnels, est le salaire moyen composé avec "
      + "l'emploi. Par défaut, l'emploi suit le scénario de référence du COR "
      + "de juin 2026 : chômage ramené à 7 % en 2040, population active en "
      + "hausse jusque vers 2040 puis en recul. Le système 1 n'en lit rien : "
      + "il revalorise sur les prix."),
    g.liste("stock", "Pensions en cours à la bascule", REVALORISATIONS_STOCK,
      saisie.stock, "page Coût, et pension d'un retraité", {},
      "Ce que la réforme fait des pensions déjà servies le jour où elle "
      + "s'applique. Par défaut elles gardent l'indice des prix que le droit "
      + "leur promet, et seuls les comptes ouverts sous le nouveau régime "
      + "suivent sa règle : personne ne reçoit un demi-point par an qu'il n'a "
      + "pas cotisé. En variante, la réforme réindexe tout le stock sur la "
      + "règle du compte, comme les réformes réelles l'ont fait pour les prix "
      + "en 1987 : c'est la bosse de 2026-2040 sur la page Coût, le stock "
      + "recevant alors un demi-point par an que personne n'a cotisé, et rien "
      + "ne change à l'horizon, où ce stock est éteint. Le système 1 n'est "
      + "pas concerné : il est le droit."),
    g.champ("reprise", "Part de l'avance couverte par la succession",
      saisie.reprise === null ? "" : saisie.reprise,
      "page Coût seulement, en pour cent ; vide : calculée", "number",
      { min: "0", max: "100" },
      "La garantie du système 4 est une avance reprise sur la succession, dès le premier euro et avec intérêts. Ce que les successions en rendent dépend du patrimoine des bénéficiaires. Vide, la part est calculée sur le patrimoine des ménages retraités selon leur revenu (COR, enquête Patrimoine 2018) : les plus petites pensions au quart le plus modeste, les autres à l'ensemble des retraités. Un nombre remplace ce calcul : zéro éteint la reprise, cent suppose que toute avance est remboursée."),
    g.liste("frais", "Frais du pilier capitalisé", REGIMES_FRAIS, saisie.frais,
      "système 4 seulement", {},
      "Ce que l'enveloppe du pilier prélève, et comment cela bouge. Par "
      + "défaut, les vraies moyennes du marché du PER en 2025 (1,09 % sur "
      + "versement, 0,76 % par an sur l'encours, 0,99 % sur arrérages, 0,52 % "
      + "par an sur la réserve de la rente), qui baissent ensuite par paliers "
      + "comme partout où une épargne retraite obligatoire a mis les gérants "
      + "sous plafond ou en concurrence ; chaque versement entre au tarif de "
      + "son année et le stock ne rejoint le tarif du jour que de 10 % de "
      + "l'écart par an. « Plafond » fait suivre tout le stock d'un coup, "
      + "« contrats » lui fait garder son tarif ; « sans baisse » fige 2025 ; "
      + "« PER vendu » est l'ancien réglage, aux 2,20 % d'arrérages des seuls "
      + "assureurs qui facturent. La page Méthode et les limites disent d'où "
      + "viennent les paliers."),
    g.liste("taux", "Taux futurs du pilier capitalisé", REGIMES_TAUX,
      saisie.taux, "système 4 seulement", {},
      "À quel taux se placent les versements des années à venir. Par défaut, "
      + "aux taux à terme que la courbe du jour implique déjà : le modèle ne "
      + "prévoit rien, il lit ce que le marché cote. Cette hypothèse est "
      + "arbitrée et explicite, mais elle ignore la prime de terme, le "
      + "supplément qu'un prêteur exige pour immobiliser son argent "
      + "longtemps, et elle flatte donc le pilier. Les deux autres réglages "
      + "la retirent, au milieu puis au haut de la fourchette que la "
      + "littérature retient. Ils font baisser la rente, et c'est le prix de "
      + "l'hypothèse. Ils font aussi apparaître ce que l'allocation des "
      + "maturités vaut : sous le réglage par défaut, elle ne vaut rien du "
      + "tout, et placer chaque versement sur le titre qui tombe l'année du "
      + "départ rapporte exactement autant qu'un roulement à un an. La page "
      + "Méthode et les limites disent pourquoi."),
    g.champ("bascule", "Année de bascule", saisie.bascule,
      "passage au régime unique", "number",
      { min: String(ANNEE_MINIMALE), max: String(ANNEE_MAXIMALE) }),
    g.champ("euros", "Euros constants de", saisie.euros,
      "l'année dont les montants prennent le pouvoir d'achat", "number",
      { min: String(ANNEE_MINIMALE), max: String(ANNEE_MAXIMALE) }),
  ].join("");
}

/**
 * La consigne, sous le titre du formulaire. « L'exemple est déjà rempli » n'est
 * vrai que du formulaire vierge : au-dessus d'une carrière saisie — la sienne,
 * celle d'une adresse partagée, celle que le navigateur a retenue —, la même
 * phrase faisait passer cette carrière pour l'exemple.
 */
function consigneDuFormulaire(saisie) {
  return saisie.demandee
    ? "Modifiez ce qu'il faut, puis recalculez."
    : "L'exemple est déjà rempli. Calculez-le tel quel, ou saisissez la vôtre.";
}

/**
 * « Réinitialiser » : la saisie oubliée, le formulaire rendu à l'exemple
 * (`routeur.js`). Il se voit dès qu'il y a quelque chose à réinitialiser — une
 * carrière saisie, celle d'une adresse partagée —, et non plus seulement quand
 * le navigateur a retenu une saisie : celui qui ne retient rien laissait
 * changer les données sans dire comment repartir de zéro. Devant l'exemple, il
 * attend la première frappe.
 */
function boutonReinitialiser(saisie) {
  return `<button type="button" class="second oublier"${saisie.demandee ? "" : " hidden"}>`
    + "Réinitialiser</button>";
}

export function formulaire(saisie, contexte, comparaison = null) {
  const affiliations = contexte.simulateur().affiliations;
  const echelle = contexte.echelle(saisie);
  // La bascule net/brut traduit la pension saisie comme elle traduit les
  // salaires : il lui faut donc ce qu'une pension supporte — le taux de la
  // personne quand la page a calculé sa pension, celui d'une pension de base
  // sinon.
  const tauxPension = Montants.depuis(
    saisie, contexte.simulateur(), comparaison).tauxPension;

  // Trois champs là où il en fallait cinq : une date de naissance porte son
  // mois, une date de départ porte l'âge qu'on écrivait en deux fois. Les
  // bornes des calendriers sont celles du modèle, comptées depuis la naissance
  // saisie ; le script de la page les refait à chaque frappe, sans attendre le
  // calcul.
  const identite = [
    // `autocomplete` n'est pas là pour épargner une frappe : il donne au
    // navigateur — et aux outils qui s'appuient sur lui, dont les aides à la
    // saisie — le moyen de reconnaître ce que le champ demande.
    g.champDate("naissance", "Date de naissance", saisie.naissanceIso,
      "le jour compte", saisie.naissanceEnClair,
      {
        min: `${NAISSANCE_MINIMALE}-01-01`, max: `${NAISSANCE_MAXIMALE}-12-31`,
        autocomplete: "bday",
      },
      "Le mois fait la génération, que le droit coupe en cours d'année — au "
      + "1<sup>er</sup> juillet 1951 et au 1<sup>er</sup> septembre 1961. Le "
      + "jour fait le départ : la pension prend effet le premier du mois qui "
      + "suit l'anniversaire, ou le jour même pour qui est né un 1<sup>er</sup>."),
    g.champDate("liquidation", "Départ à la retraite",
      saisie.jourDe(saisie.liquidation, true),
      saisie.situation === "retraite" ? "effectif" : "souhaité",
      saisie.calculDe(saisie.liquidation, true),
      {
        min: saisie.jourDe(AGE_LIQUIDATION_MINIMAL, true),
        max: saisie.jourDe(AGE_LIQUIDATION_MAXIMAL, true),
        data_age_min: String(AGE_LIQUIDATION_MINIMAL),
        data_age_max: String(AGE_LIQUIDATION_MAXIMAL),
        data_origine: "depart",
      },
      "C'est la date à laquelle tout le calcul se place. La pension prend effet "
      + "le premier du mois, et c'est celle du premier mois que vous "
      + "obtiendrez — jamais ce qu'elle devient ensuite. L'âge s'y compte en "
      + "mois révolus : né le 15 mars, on a 64 ans au 1<sup>er</sup> avril."),
  ].join("");

  const avance = [
    // Le sexe ne change RIEN par défaut : la table de conversion est unisexe,
    // et les majorations pour enfants — les seules du système 1 qui
    // distinguent le père de la mère — ne jouent qu'à partir d'un enfant. Or
    // ces deux réglages sont ici. Le champ les rejoint : il est sans effet tant
    // qu'on n'y a pas touché, et à côté d'eux dès qu'on y touche.
    g.liste("sexe", "Sexe", [["H", "Homme"], ["F", "Femme"]], saisie.sexe,
      "sans effet par défaut", { autocomplete: "sex" },
      "Il ne compte que de deux façons, toutes deux réglées ici : si la table "
      + "de conversion est « par sexe », et si la carrière porte des enfants — "
      + "le système actuel réserve à la mère la majoration de durée "
      + "d'assurance."),
    g.liste("profil", "Profil de carrière", PROFILS, saisie.profil,
      aideProfil(contexte.paquet, saisie.profil, saisie.statut)),
    g.champ("primes", "Part de primes", nombreBrut(saisie.primes),
      "fonction publique : assiette du RAFP", "number",
      { min: "0", max: "0.6", step: "0.01" }),
    g.champ("enfants", "Nombre d'enfants", saisie.enfants,
      "sans effet notionnel : les majorations sont supprimées", "number",
      { min: "0", max: String(ENFANTS_MAXIMUM), step: "1" }),
    // LE BLOC DES DATES DES ENFANTS (docs/architecture.md, § 11) : facultatif,
    // comme tout bloc d'un domaine. Ce qui n'y est pas dit est présumé, et la
    // présomption se lit au paquet, où le vocabulaire l'écrit une fois.
    g.champ("naissances", "Naissance des enfants", saisie.naissances,
      "facultatif : « 1995, 1998-06 », dans l'ordre des enfants", "text",
      { autocomplete: "off", spellcheck: "false" },
      "Chaque enfant compte à sa date, qui choisit ce qu'il vaut dans le système "
      + "actuel : dans la fonction publique, un an s'il est né avant 2004, deux "
      + "trimestres s'il est né depuis et après votre recrutement — sinon, c'est "
      + "le régime général qui les accorde, si vous y avez cotisé. Une année "
      + "suffit ; un mois se donne si on le connaît. La majoration de trois "
      + "enfants et plus attend leurs seize ans dans la fonction publique et la "
      + "plupart des régimes spéciaux. Les naissances que vous ne "
      + "dites pas sont présumées à vos "
      + `${contexte.paquet.presomptions.naissance_des_enfants.valeur} ans.`),
    // CE QUI PROLONGE LA CHARGE DES ENFANTS (action 138, étape 4) : facultatif,
    // et des seuls enfants dont la naissance est dite. Sans lui, la présomption
    // `charge_jusqu_a_l_age_limite` tient.
    g.champ("charge_enfants", "Enfants aux études, apprentis ou infirmes",
      saisie.charge_enfants, "facultatif : « 1:etudes:2009-07, 2:infirmite »", "text",
      { autocomplete: "off", spellcheck: "false" },
      "La majoration pour enfant à charge de la réversion du régime général suit "
      + "chaque enfant jusqu'à ses seize ans (sa majorité depuis 2016), et jusqu'à "
      + "ses vingt ans s'il est étudiant, apprenti ou infirme. Dites son rang dans "
      + "l'ordre des naissances, la sienne dite, son motif (etudes, apprentissage "
      + "ou infirmite) et le mois où ses études ou son apprentissage cessent, "
      + "s'ils cessent avant."),
    // L'ENFANT INVALIDE À 80 % (L. 24, I, 3°) : facultatif, et des seuls
    // enfants dont la naissance est dite.
    g.champ("enfant_invalide", "Enfant invalide à 80 % ou plus",
      saisie.enfant_invalide, "facultatif : « 2:2006-04 », ou « 2 » depuis sa naissance",
      "text", { autocomplete: "off", spellcheck: "false" },
      "La mère fonctionnaire, ou agente de l'électricité et du gaz, de la SNCF ou de la RATP, "
      + "d'un enfant de plus d'un an invalide à 80 % ou plus part à tout âge après quinze ans de "
      + "services, et la "
      + "maîtresse du privé touche alors l'avantage temporaire de l'État. Pour l'agent de l'électricité "
      + "et du gaz, mère ou père, il compte pour deux dans la majoration de pension s'il est reconnu "
      + "invalide avant ses vingt ans, et vaut 10 % à lui seul. Dites son rang dans "
      + "l'ordre des naissances, la sienne dite, et le mois où son invalidité "
      + "est reconnue, s'il ne l'est pas depuis sa naissance."),
    g.champ("interruptions", "Interruptions", saisie.interruptions,
      "« 1995:1999:education_enfant », séparées par des virgules"),
    // LE TEMPS PARTIEL (action 136, étape 3 ; fiche temps_partiel_fonction_publique) :
    // facultatif, par années entières comme les interruptions. Sans lui, chaque
    // année d'emploi est à temps plein.
    g.champ("temps_partiel", "Temps partiel", saisie.temps_partiel,
      "« 2005:2014:80 » : 80 % de 2005 à 2014, séparés par des virgules", "text",
      { autocomplete: "off", spellcheck: "false" },
      "Les revenus que vous saisissez sont ceux d'un temps plein : ces années "
      + "en touchent la quotité, sauf sur un relevé, qui porte déjà ce que vous "
      + "avez perçu. Dans la fonction publique et la plupart des régimes spéciaux, "
      + "elles comptent à leur quotité dans les services, et en entier dans la durée "
      + "d'assurance. Le temps "
      + "partiel thérapeutique, et celui de droit pour élever un enfant né depuis "
      + "2004, jusqu'à ses trois ans, comptent à temps plein : ne les déclarez pas."),
    // LES DISPENSES DE L'ASSIETTE MINIMALE (action 138, étape 18 ; fiche
    // assiette_minimale_independants) : facultatif, par années entières comme le
    // temps partiel. Sans elles, l'indépendant qui déclare peu cotise sur
    // l'assiette minimale chaque année où elle s'applique.
    g.champ("dispenses", "Dispenses de l'assiette minimale", saisie.dispenses,
      "« 2016:2019:rsa » : au RSA de 2016 à 2019, séparées par des virgules", "text",
      { autocomplete: "off", spellcheck: "false" },
      aideDesDispenses(contexte.paquet)),
    // LES ANNÉES OUTRE-MER (action 177, étape 7) : facultatives, par années
    // entières comme les dispenses. Sans elles, toute la carrière se passe en
    // métropole.
    g.champ("outre_mer", "Années outre-mer", saisie.outre_mer,
      "« 1975:1994:reunion » : à La Réunion de 1975 à 1994", "text",
      { autocomplete: "off", spellcheck: "false" },
      aideDeLOutreMer(contexte.paquet)),
    // LA LODEOM (action 138, étape 18 ; bloc lodeom des prélèvements) :
    // facultative. Outre-mer, l'exonération de l'employeur remplace la réduction
    // générale ; seule la fiche de paie du salarié du privé la lit.
    g.liste("lodeom", "Lodeom de l'employeur", BAREMES_LODEOM, saisie.lodeom,
      "salarié du privé outre-mer : son exonération", {},
      aideDeLaLodeom(lodeomDuPaquet(contexte.paquet))),
    // LA MUTUELLE (L. 911-7 ; décision du 21 novembre 2026) : facultative. Le
    // net à payer d'une fiche de paie l'a déjà perdue ; sans elle, le
    // simulateur retient le forfait de l'Urssaf, 20 € par mois en 2026.
    g.champ("mutuelle", "Votre part de mutuelle d'entreprise",
      saisie.mutuelle === null ? "" : nombreBrut(saisie.mutuelle),
      "facultatif : en euros par mois, sur votre fiche de paie", "number",
      { min: "0", max: String(MUTUELLE_MAXIMUM), step: "0.01" },
      "Salarié du privé : la complémentaire santé que votre employeur doit "
      + "depuis 2016, et dont il paie au moins la moitié, sort de votre net à "
      + "payer. Sans ce montant, le simulateur retient 20 € par mois pour vous, "
      + "autant pour votre employeur, comme le simulateur de l'Urssaf. Il ne "
      + "joue que sur le passage du net au brut."),
    // LE REVENU FISCAL DU FOYER (action 138, étapes 2 et 13) : facultatif. Il
    // fixe la tranche de CSG de la pension ; sans lui, le net présume un foyer
    // sans autre revenu que ses pensions.
    g.champ("revenu_fiscal", "Revenu fiscal de référence",
      saisie.revenu_fiscal === null ? "" : nombreBrut(saisie.revenu_fiscal),
      "facultatif : celui de votre foyer, sur l'avis d'impôt", "number",
      { min: "0", step: "1" },
      "Il fixe le taux de CSG de votre pension selon les parts du foyer, une "
      + "ou deux avec un conjoint déclaré : exonérée, 3,8 %, 6,6 % ou 8,3 %. "
      + "Sans lui, le simulateur présume que votre foyer n'a pas d'autre revenu "
      + "que ses pensions, abattues de 10 %. Il ne change que les montants nets."),
  ].join("") + champsModelisation(saisie);

  const tete = g.affiche(
    "Le simulateur",
    "Votre retraite, calculée "
    + '<span class="cle-texte">en quelques secondes.</span>',
    "Ce que les règles d'aujourd'hui vous donnent, et ce que notre compte "
    + "vous donnerait. Le calcul se fait sur votre appareil : rien n'est "
    + "envoyé.",
  );
  // Le formulaire porte TOUT ce dont il dépend, et pas seulement ce qu'il
  // montre : la situation et ce qu'on saisit décident des champs affichés, et
  // un formulaire qui ne les renvoyait pas ramenait un retraité, au premier
  // « Calculer », au formulaire d'un actif — sa pension ignorée, le calcul
  // fait sur le salaire de l'exemple.
  return tete + `
<form class="carte" id="simulateur" method="get" action="${g.route("/simuler")}">
  ${g.cache("unite_revenu", saisie.unite_revenu)}
  ${g.cache("montants", saisie.montants)}
  ${g.cache("situation", saisie.situation)}
  ${g.cache("saisie_par", saisie.saisie_par)}
  ${reglagesSansChamp(saisie)}
  <h2 class="serif" style="margin-top:0">Votre carrière${bulleDuTitre(saisie)}</h2>
  <p class="consigne" style="margin-top:0.3rem">${consigneDuFormulaire(saisie)}</p>
  ${releveFormulaire(saisie, affiliations)}
  ${basculeSituation(saisie)}
  ${desaccordDeSituation(saisie, contexte)}
  <div class="grille">${identite}</div>
  <h3>La carrière, période par période${bulleDesPeriodes()}</h3>
  <p class="discret">Rachats de trimestres non comptés${bulleDesRachats()}</p>
  ${metiersFormulaire(saisie, affiliations, echelle)}${microFormulaire(saisie, contexte.paquet)}${indiceFormulaire(saisie, echelle)}${banqueFormulaire(saisie)}${iegFormulaire(saisie, contexte.paquet)}${collaborateurFormulaire(saisie)}${reversionAgricoleFormulaire(saisie)}
  ${blocPension(saisie)}
  ${lienAutreSaisie(saisie)}
  ${saisie.parPension ? "" : basculeUnite(saisie, echelle)}
  ${basculeMontants(saisie, echelle, tauxPension)}
  ${mentionConversion(saisie, echelle)}
  ${conjointFormulaire(saisie, contexte)}
  ${apresLeDepartFormulaire(saisie, contexte, affiliations, echelle)}
  ${invaliditeFormulaire(saisie)}
  ${etrangerFormulaire(saisie, contexte)}
  ${assimileesFormulaire(saisie)}
  <details class="options">
    ${g.sommaire("Options de modélisation (sexe, profil, indexation, "
      + "projection)")}
    <div class="grille">${avance}</div>
  </details>
  <p class="envoi" style="margin-top:1.4rem"><button type="submit">Calculer les quatre systèmes</button>
  ${boutonReinitialiser(saisie)}</p>
</form>
`;
}

/**
 * Le conjoint, pour la réversion (le domaine de la réversion,
 * docs/architecture.md, § 11) : un bloc facultatif, replié tant qu'il est
 * vide. Personne ne déclare la date de sa mort : la page montre ce que le
 * conjoint recevrait si l'assuré décédait juste après son départ, ou cette
 * année s'il est déjà parti (présomption `deces_apres_le_depart`). Un décès
 * que l'adresse porte est gardé, en champ caché, comme tout ce dont le
 * formulaire dépend.
 */
function exConjointFormulaire(saisie, rang) {
  const ex = saisie.ex_conjoints[rang - 1] ?? {};
  const date = { autocomplete: "off", spellcheck: "false" };
  return [
    g.champ(`ex${rang}`, `Précédent conjoint n° ${rang} : sa naissance`, ex.naissance ?? "",
      "facultatif : « 1958 » ou « 1958-03 »", "text", date,
      rang === 1
        ? "Un époux dont vous avez divorcé, encore en vie. La réversion se partage "
          + "entre lui et votre conjoint au prorata de la durée de chaque mariage, "
          + "comptée en mois ; remarié avant votre décès, il n'en reçoit rien dans "
          + "la fonction publique et aux complémentaires, ni au régime général "
          + "avant juillet 2004."
        : ""),
    g.champ(`ex${rang}_mariage`, "Votre mariage", ex.mariage ?? "", "« 1985-06 »", "text",
      date),
    g.champ(`ex${rang}_divorce`, "Votre divorce", ex.divorce ?? "", "« 1998-02 »", "text",
      date),
    g.champ(`ex${rang}_remariage`, "Son remariage", ex.remariage ?? "",
      "facultatif : « 2001-09 »", "text", date),
    g.liste(`ex${rang}_profit`, "À son profit ?",
      [["", "—"], ["oui", "Oui"], ["non", "Non"]], ex.profit ?? "",
      rang === 1 ? "Fonctionnaires, avant 1980 ; vide : présumé." : ""),
  ].join("");
}

function conjointFormulaire(saisie, contexte) {
  const presomptions = contexte.paquet.presomptions;
  const champs = [
    g.champ("conjoint", "Naissance de votre conjoint", saisie.conjoint,
      "facultatif : « 1962 » ou « 1962-03 »", "text",
      { autocomplete: "off", spellcheck: "false" },
      "Votre époux ou votre épouse : ni le pacs ni le concubinage n'ouvrent de "
      + "réversion. Sa naissance dit l'âge auquel il peut la toucher : "
      + "cinquante-cinq ans au régime général et à l'Agirc-Arrco, aucun dans "
      + "la fonction publique."),
    g.liste("conjoint_sexe", "Son sexe",
      [["", "l'autre que le vôtre"], ["H", "Homme"], ["F", "Femme"]],
      saisie.conjoint_sexe, "", {},
      "Il ne compte que pour les règles d'avant 2004 dans la fonction publique, "
      + "et d'avant 1994 à l'Agirc et à l'Arrco."),
    g.champ("mariage", "Date du mariage", saisie.mariage,
      `facultatif : présumé à vos ${presomptions.mariage_des_conjoints.valeur} ans`,
      "text", { autocomplete: "off", spellcheck: "false" },
      "Elle ne décide qu'aux marges : la durée du mariage qu'exigeait le régime "
      + "général avant juillet 2004, et l'antériorité du mariage que la fonction "
      + "publique demande quand aucun enfant n'en est né."),
    g.champ("ressources_conjoint", "Ses ressources",
      saisie.ressources_conjoint === null ? "" : nombreBrut(saisie.ressources_conjoint),
      "facultatif : en euros bruts par an, sa retraite et 3 % de ses biens compris",
      "number", { min: "0", step: "100" },
      // LES BIENS (action 192, étape 4 ; R. 353-1, R. 815-22 et R. 815-25) : la
      // caisse ne compte pas ce qu'ils rapportent, mais 3 % de leur valeur
      // vénale au jour de la demande. Le modèle prend le montant déclaré : c'est
      // au lecteur de les y mettre, et ce texte seul le lui dit.
      "Le régime général réduit la réversion de ce qui dépasse, avec elle, "
      + "2 080 fois le SMIC horaire. Ses biens y comptent chaque année pour 3 % de "
      + "leur valeur, quoi qu'ils rapportent : son épargne, un logement "
      + "qu'il loue. Ceux qu'il a donnés à ses descendants depuis moins de cinq ans "
      + "comptent de même, et pour 1,5 % ceux donnés depuis cinq à dix ans. N'y "
      + "comptez ni sa résidence principale, ni ce qui lui vient de vous ou de "
      + "votre décès, ni les biens de votre communauté. Sans ressources dites, le "
      + "modèle n'en compte aucune, et la réversion n'est réduite que par celles "
      + "des autres régimes."),
    g.champ("activite_conjoint", "Dont ses revenus d'activité",
      saisie.activite_conjoint === null ? "" : nombreBrut(saisie.activite_conjoint),
      "facultatif : son salaire, en euros bruts par an", "number",
      { min: "0", step: "100" },
      "À cinquante-cinq ans, le régime général n'en compte que 70 % sous son "
      + "plafond. La majoration de 11,1 %, qui ne regarde que les retraites, ne "
      + "les compte pas."),
    // CE QUI RÉVISE SA RÉVERSION (action 138, étape 4 ; R. 353-1-1) : la fin de
    // son activité et ses revenus qui changent, ici ; la fin de son union
    // nouvelle et les ressources de son nouveau conjoint qui changent, plus
    // bas. Le régime général la révise le mois qui suit chacun.
    g.champ("activite_conjoint_fin", "Fin de son activité", saisie.activite_conjoint_fin,
      "facultatif : « 2033-02 »", "text",
      { autocomplete: "off", spellcheck: "false" },
      "Le mois où elle cesse : ses revenus d'activité ne comptent plus, et le "
      + "régime général révise sa réversion le mois qui suit, tant qu'elle reste "
      + "révisable."),
    g.champ("activite_conjoint_variations", "Changements de ses revenus d'activité",
      saisie.activite_conjoint_variations, "facultatif : « 2032-06:9500, 2035-01:12000 »",
      "text", { autocomplete: "off", spellcheck: "false" },
      "Un salaire qui change, une activité reprise ou commencée après votre "
      + "décès : chaque fois le mois, puis ce qu'elle lui rapporte par an à partir "
      + "de lui, en euros bruts, 0 quand elle cesse. Le régime général révise sa "
      + "réversion le mois qui suit chacun, tant qu'elle reste révisable."),
    g.champ("conjoint_retraite", "Sa propre retraite, depuis", saisie.conjoint_retraite,
      "facultatif : « 1990-08 » ; sans lui, dès sa réversion", "text",
      { autocomplete: "off", spellcheck: "false" },
      "Le reste de ses ressources, hors de son activité, ne commence qu'alors. "
      + "Avant juillet 2004, la limite de cumul de la réversion du régime général "
      + "s'appliquait ce jour-là ; la majoration pour enfant à charge s'arrête le "
      + "mois suivant."),
    g.liste("nouvelle_union", "Après votre décès, il vit",
      [["", "seul"], ["mariage", "remarié"], ["pacs", "pacsé"],
        ["concubinage", "en concubinage"]],
      saisie.nouvelle_union, "", {},
      "Remarié, pacsé ou en concubinage, il verrait la réversion du régime "
      + "général mesurée aux ressources du ménage, sous un plafond 1,6 fois plus "
      + "haut. Remarié, il perdrait celles de la fonction publique, de "
      + "l'Agirc-Arrco, de l'Ircantec, des IEG et du RAFP ; en concubinage, "
      + "celles de la fonction publique et du RAFP."),
    g.champ("nouvelle_union_depuis", "Depuis", saisie.nouvelle_union_depuis,
      "facultatif : « 2031-06 » ; sans lui, dès votre décès", "text",
      { autocomplete: "off", spellcheck: "false" },
      "La réversion qu'elle lui retire est servie jusque-là. Le régime général "
      + "révise la sienne le mois qui suit, sous le plafond du ménage, tant "
      + "qu'elle reste révisable."),
    g.champ("nouvelle_union_fin", "Fin de cette union", saisie.nouvelle_union_fin,
      "facultatif : « 2036-09 »", "text",
      { autocomplete: "off", spellcheck: "false" },
      "Le mois où il revit seul : le régime général révise sa réversion le mois "
      + "qui suit, sous le plafond d'une personne seule, sans les ressources de "
      + "son ancien conjoint."),
    g.champ("ressources_nouveau_conjoint", "Ressources de son nouveau conjoint",
      saisie.ressources_nouveau_conjoint === null
        ? "" : nombreBrut(saisie.ressources_nouveau_conjoint),
      "facultatif : en euros bruts par an", "number",
      { min: "0", step: "100" },
      "Elles s'ajoutent aux siennes sous le plafond du ménage, ses biens "
      + "comptés de même, pour 3 % de leur valeur. Sans elles, le modèle n'en "
      + "compte aucune."),
    g.champ("ressources_nouveau_conjoint_variations",
      "Changements des ressources de son nouveau conjoint",
      saisie.ressources_nouveau_conjoint_variations, "facultatif : « 2034-01:11000 »",
      "text", { autocomplete: "off", spellcheck: "false" },
      "Pendant leur union, chaque fois le mois, puis ce qu'elles font par an à "
      + "partir de lui. Le régime général révise sa réversion le mois qui suit "
      + "chacun, tant qu'elle reste révisable."),
    g.champ("conjoint_invalidite", "Son invalidité", saisie.conjoint_invalidite,
      "facultatif : le mois où elle est reconnue, « 2024-02 »", "text",
      { autocomplete: "off", spellcheck: "false" },
      "Invalide, votre conjoint n'attend pas cinquante-cinq ans pour la réversion "
      + "de l'Agirc-Arrco : elle part au mois qui suit votre décès, ou son "
      + "invalidité si elle vient après. Le régime général attend cet âge."),
    ...[1, 2].map((rang) => exConjointFormulaire(saisie, rang)),
  ].join("");
  return `
  <details class="options"${saisie.conjoint ? " open" : ""}>
    ${g.sommaire("Conjoint et réversion")}
    <div class="grille">${champs}</div>
    ${saisie.deces ? g.cache("deces", saisie.deces) : ""}
  </details>`;
}

/**
 * Les régimes de base de la carrière saisie, dans l'ordre des métiers — ou des
 * lignes du relevé — : ceux de chaque statut à sa dernière année, et à la
 * dernière d'avant chaque retour qui en change la date d'entrée, chaque fois
 * sous celle que la loi lui donne cette année-là (`Affiliations.dateEntree`).
 * Ce sont les pensions dont le formulaire propose la date ; vide quand la
 * carrière ne se lit pas encore. Un métier se lit comme la carrière le lira :
 * sous son affiliation, celle du libéral pour le micro-entrepreneur de la
 * Cipav (`Saisie.affiliationDe`), et à l'entrée dans cette affiliation, non à
 * son propre début (`Saisie.dateEntree`) ; l'agent qui revient à la CRPCEN ou
 * aux IEG sans que rien ne l'y maintienne, comme un nouvel entrant
 * (`Saisie.retours`).
 */
function regimesDeBaseSaisis(saisie, affiliations, catalogue) {
  const statuts = [];
  try {
    if (saisie.releveActif) {
      const dernieres = new Map();
      for (const ligne of saisie.releveAnalyse()) {
        if ((ligne.type_periode ?? "emploi") !== "emploi") continue;
        dernieres.set(ligne.affiliation,
          Math.max(dernieres.get(ligne.affiliation) ?? ligne.annee, ligne.annee));
      }
      statuts.push(...dernieres);
    } else {
      saisie.lignesCarriere.forEach((ligne, index) => {
        if (ligne.sans_emploi) return;
        statuts.push([saisie.affiliationDe(ligne.statut), saisie.derniereAnnee(index)]);
      });
    }
  } catch (erreur) {
    if (!(erreur instanceof ErreurSaisie)) throw erreur;
    return [];
  }
  const codes = [];
  for (const [statut, derniere] of statuts) {
    if (!affiliations.contient(statut)) continue;
    const entree = (annee) => affiliations.dateEntree(saisie, statut, annee);
    const annees = saisie.retours(statut)
      .map(({ depart, reprise }) => [Math.min(depart.annee, reprise.annee - 1), reprise.annee])
      .filter(([avant, retour]) => entree(avant).rang !== entree(retour).rang)
      .map(([avant]) => avant);
    for (const annee of [...annees, derniere]) {
      for (const code of affiliations.regimes(statut, annee, entree(annee))) {
        if (catalogue.contient(code)
            && ["base", "integre"].includes(catalogue.obtenir(code).etage)
            && !codes.includes(code)) {
          codes.push(code);
        }
      }
    }
  }
  return codes;
}

/**
 * La retraite progressive, la date de chaque pension et l'activité exercée
 * après le départ (le domaine des départs multiples, docs/architecture.md,
 * § 11) : un bloc facultatif, replié tant qu'il est vide. La retraite
 * progressive se demande avant le départ, en gardant un temps partiel ; la
 * date de chaque pension se dit, régime par régime, quand la carrière en
 * compte plusieurs ; l'activité après le départ, avec sa fin, son statut, son
 * revenu et son employeur, fait le cumul emploi-retraite et ses droits. Les
 * dates s'écrivent comme celle du départ.
 */
function apresLeDepartFormulaire(saisie, contexte, affiliations, echelle) {
  const date = (age) => (age === null ? "" : saisie.jourDe(age, true));
  const bornes = {
    min: saisie.jourDe(AGE_DEBUT_MINIMAL, true),
    max: saisie.jourDe(AGE_LIQUIDATION_MAXIMAL + 10, true),
  };
  // Une activité, non une période sans emploi, que la saisie refuse.
  const activites = optionsStatuts(affiliations, null)
    .map(([famille, options]) => [famille,
      options.filter(([code]) => !CODES_SANS_EMPLOI.has(code))])
    .filter(([, options]) => options.length);
  const champs = [
    g.champDate("progressive", "Retraite progressive, depuis", date(saisie.progressive),
      "facultatif : avant le départ", "", bornes,
      "Vous gardez un temps partiel et touchez une fraction de votre pension, "
      + "liquidée à titre provisoire : 100 % moins votre quotité depuis décembre 2014. "
      + "Elle s'ouvre selon l'âge, la durée d'assurance et votre régime."),
    g.champ("quotite", "Quotité du temps partiel",
      saisie.quotite_progressive === null ? "" : String(saisie.quotite_progressive),
      "en % d'un temps plein", "number", { min: "1", max: "99", step: "1" },
      "De 40 à 80 % depuis décembre 2014, de 50 à 90 % pour un fonctionnaire ; "
      + "80 % au plus avant."),
    ...datesDesPensions(saisie, contexte, affiliations),
    g.champDate("emploi_retraite", "Activité après le départ, depuis",
      date(saisie.emploi_retraite), "facultatif", "", bornes,
      "Le cumul emploi-retraite : pendant qu'elle dure, votre pension est servie "
      + "entière, réduite, suspendue ou non due, selon le droit du mois, et "
      + "l'activité ouvre des droits ou non."),
    g.champDate("emploi_retraite_fin", "Jusqu'au", date(saisie.emploi_retraite_fin),
      "le mois où elle finit", "", bornes),
    g.liste("emploi_retraite_statut", "Son statut",
      [["", "celui de votre dernier métier"], ...activites], saisie.emploi_retraite_statut),
    champRevenu("emploi_retraite_salaire", saisie, echelle,
      saisie.emploi_retraite_salaire === null ? "" : nombreBrut(saisie.emploi_retraite_salaire),
      true, "vide : celui de votre dernier métier",
      saisie.emploi_retraite_statut || saisie.dernierMetier.statut),
    g.liste("emploi_retraite_employeur", "Chez", EMPLOYEURS_APRES_DEPART,
      saisie.emploi_retraite_employeur, "",
      {}, "Chez le dernier employeur dans les six mois de la pension, elle n'est pas "
      + "due jusqu'au sixième mois, et l'activité n'ouvre jamais de droit nouveau."),
  ].join("");
  const ouvert = saisie.progressive !== null || saisie.emploi_retraite !== null
    || saisie.demandes.length > 0;
  return `
  <details class="options"${ouvert ? " open" : ""}>
    ${g.sommaire("Retraite progressive, dates des pensions, cumul emploi-retraite")}
    <div class="grille">${champs}</div>
  </details>`;
}

/**
 * L'invalidité et l'inaptitude (le quatrième domaine, docs/architecture.md,
 * § 11), et les autres taux pleins de L. 351-8 — l'ancien déporté ou interné,
 * l'ancien combattant ou prisonnier de guerre, la mère de famille ouvrière ou le
 * travailleur manuel — : un bloc facultatif, replié tant qu'il est vide. La pension
 * d'invalidité et la radiation des cadres pour invalidité se datent comme un
 * début d'activité ; la catégorie de la pension, l'inaptitude, l'imputabilité
 * au service et le taux d'invalidité se disent ; l'incapacité permanente d'au
 * moins 50 % se date depuis sa reconnaissance, qui peut précéder la carrière
 * (le départ anticipé des assurés handicapés). La saisie refuse ce qui ne tient
 * pas : une date hors de la carrière, un taux hors de 1 à 100, la catégorie
 * sans la pension datée, l'imputabilité ou le taux sans radiation, une
 * incapacité avant la naissance ou après le départ.
 */
function invaliditeFormulaire(saisie) {
  const date = (age) => (age === null ? "" : saisie.jourDe(age));
  const premier = saisie.dateDe(saisie.debut).plusMois(1);
  const bornes = {
    min: `${String(premier.annee).padStart(4, "0")}-${String(premier.mois).padStart(2, "0")}-01`,
    max: saisie.jourDe(saisie.liquidation, true),
  };
  // L'incapacité peut précéder la carrière : elle suit la naissance, et ne
  // suit pas le départ, ce que la saisie oppose aussi.
  const apresNaissance = saisie.dateDe(0.0).plusMois(1);
  const bornesDuHandicap = {
    min: `${String(apresNaissance.annee).padStart(4, "0")}-`
      + `${String(apresNaissance.mois).padStart(2, "0")}-01`,
    max: bornes.max,
  };
  const ouiNon = [["", "non"], [OUI, "oui"]];
  const champs = [
    g.champDate("invalidite", "Pension d'invalidité, depuis", date(saisie.invalidite),
      "facultatif : le mois où elle a commencé", "", bornes,
      "À l'âge légal, soixante-deux ans depuis 2023, la pension de vieillesse la "
      + "remplace d'office, au taux plein quelle que soit votre durée d'assurance. "
      + "Laissée vide, elle est présumée dès la première année d'une période "
      + "d'invalidité qui finit votre carrière."),
    // SA CATÉGORIE (action 138, étape 4) : facultative, et de la seule pension
    // datée. Sans elle, la présomption `categorie_de_la_pension_d_invalidite`.
    g.liste("categorie_invalidite", "Catégorie de la pension d'invalidité",
      CATEGORIES_INVALIDITE,
      saisie.categorie_invalidite === null ? "" : String(saisie.categorie_invalidite),
      "si elle a commencé avant juin 1983", {},
      "La pension de vieillesse qui remplace une pension d'invalidité commencée avant "
      + "juin 1983 ne peut lui être inférieure. Sa catégorie en fixe le taux : 30 % du "
      + "salaire annuel moyen en première ; en deuxième et en troisième, 40 % jusqu'en "
      + "mars 1961, 50 % depuis. Non dite, elle est présumée : la première si vous "
      + "travaillez quand la pension de vieillesse la remplace, la deuxième sinon."),
    g.liste("inaptitude", "Inapte au travail", ouiNon, saisie.inaptitude ? OUI : "",
      "reconnu par votre caisse", {},
      "L'inapte a le taux plein quelle que soit sa durée d'assurance, à l'âge légal, "
      + "soixante-deux ans depuis 2023 quand l'âge légal de sa génération est plus "
      + "haut, et l'allocation de solidarité aux personnes âgées au même âge."),
    g.champDate("radiation_invalidite", "Radiation des cadres pour invalidité",
      date(saisie.radiation_invalidite), "fonctionnaire civil : le mois où elle tombe",
      "", bornes,
      "La pension se liquide à cette date, à tout âge, sans durée de services ni "
      + "décote, au minimum garanti de l'invalidité. Déclarez à la même date la "
      + "période qui suit."),
    g.liste("invalidite_imputable", "Imputable au service", ouiNon,
      saisie.invalidite_imputable ? OUI : "", "", {},
      "Une rente viagère d'invalidité s'ajoute alors à la pension, la pension et la "
      + "rente ensemble ne dépassant pas le traitement."),
    g.champ("taux_invalidite", "Taux d'invalidité",
      saisie.taux_invalidite === null ? "" : String(saisie.taux_invalidite),
      "en %", "number", { min: "1", max: "100", step: "1" },
      "À 60 % au moins, la pension ne descend pas sous la moitié du traitement."),
    g.liste("invalidite_tierce_personne", "Aidé d'une tierce personne", ouiNon,
      saisie.invalidite_tierce_personne ? OUI : "", "maître du privé", {},
      "Pour les actes ordinaires de la vie : une majoration s'ajoute à l'avantage "
      + "temporaire, au-delà du traitement."),
    g.champDate("handicap", "Incapacité d'au moins 50 %, depuis", date(saisie.handicap),
      "facultatif : le mois où elle est reconnue", "", bornesDuHandicap,
      "Avec assez de trimestres cotisés depuis, votre durée requise moins 60 à 100 "
      + "selon l'âge, le départ s'ouvre dès 55 ans, au taux plein, la pension majorée. "
      + "Sinon, le taux plein à 62 ans au régime général, sans décote dans la "
      + "fonction publique, à l'Opéra et à la Comédie-Française."),
    g.liste("deporte", "Déporté ou interné", ouiNon, saisie.deporte ? OUI : "",
      "titulaire de la carte", {},
      "Le taux plein quelle que soit votre durée d'assurance, à l'âge légal, à "
      + "soixante ans avant 1983, au régime général, chez les salariés agricoles, les "
      + "artisans, les commerçants et, depuis 2004, les libéraux et les avocats."),
    g.champ("guerre", "Captivité ou services de guerre",
      saisie.mois_de_guerre === null ? "" : String(saisie.mois_de_guerre),
      "en mois", "number", { min: "1", max: String(MOIS_DE_GUERRE_MAXIMUM), step: "1" },
      "Ancien prisonnier de guerre, ou ancien combattant titulaire de la carte : le taux "
      + "plein sans la durée requise, d'autant plus tôt que la durée est longue, de "
      + "66 ans pour six mois à l'âge légal pour cinquante-quatre."),
    g.liste("travail_manuel", "Travail manuel, cinq des quinze dernières années",
      TRAVAUX_MANUELS, saisie.travail_manuel, "avant le départ", {},
      "Ouvrière mère de trois enfants, avec trente ans d'assurance : le taux plein à "
      + "l'âge légal sans la durée requise. Avant 1983, le travail en continu, à la "
      + "chaîne, au four ou aux intempéries donnait aussi le taux de 65 ans dès 60 ans, "
      + "avec quarante et un à quarante-trois ans d'assurance."),
  ].join("");
  const ouvert = saisie.invalidite !== null || saisie.inaptitude
    || saisie.radiation_invalidite !== null || saisie.handicap !== null
    || saisie.deporte || saisie.mois_de_guerre !== null || Boolean(saisie.travail_manuel);
  return `
  <details class="options"${ouvert ? " open" : ""}>
    ${g.sommaire("Invalidité, inaptitude et taux plein")}
    <div class="grille">${champs}</div>
  </details>`;
}

/**
 * La carrière hors de France (le cinquième domaine, docs/architecture.md,
 * § 11) : un bloc facultatif, replié tant qu'il est vide. Une ligne par
 * période — l'État, son début et sa fin, l'activité —, une par pension
 * étrangère — l'État qui la sert, son montant brut mensuel en euros
 * d'aujourd'hui, le mois où elle commence —, chacune suivie d'une ligne vide
 * tant qu'il reste de la place ; et l'État où l'on réside après son départ.
 * Les États sont ceux du tableau des accords, et « autre » pour un État
 * qu'aucun accord ne lie à la France. La saisie refuse ce qui ne tient pas : une
 * ligne incomplète, une période avant quatorze ans ou après le départ, deux
 * périodes qui se chevauchent, une pension sans montant.
 */
function etrangerFormulaire(saisie, contexte) {
  const accords = contexte.paquet.accords_internationaux ?? {};
  const etats = Object.entries(accords)
    .filter(([code]) => code !== "OI")
    .map(([code, etat]) => [code, etat.nom])
    .sort((a, b) => a[1].localeCompare(b[1], "fr"));
  const autre = [AUTRE_ETAT, "un autre État"];
  const organisation = ["OI", "une organisation internationale"];
  const date = (age_) => (age_ === null ? "" : saisie.jourDe(age_));
  const bornes = {
    min: saisie.jourDe(AGE_DEBUT_MINIMAL), max: saisie.jourDe(AGE_LIQUIDATION_MAXIMAL),
    data_age_min: String(AGE_DEBUT_MINIMAL), data_age_max: String(AGE_LIQUIDATION_MAXIMAL),
  };
  // Une ligne par période ou pension déclarée, et une vide tant qu'il reste de
  // la place, en pointillé comme celle des métiers : rien n'y est
  // présélectionné, une ligne vide ne dit rien. Le bloc entier se replie.
  const ligne = (titre, champs, vide) => (
    `<fieldset class="ligne-etrangere${vide ? " facultatif" : ""}">`
    + `<legend class="rang etranger">${echapper(titre)}</legend>`
    + `<div class="grille">${champs}</div></fieldset>`);
  const periodes = [...saisie.etranger, null].slice(0, ETRANGER_MAXIMUM);
  const lignesPeriodes = periodes.map((periode, index) => {
    const rang = index + 1;
    const champs = g.liste(`etranger${rang}_pays`, "État",
      [["", "—"], ...etats, organisation, autre], periode === null ? "" : periode.pays,
      "", {},
      // L'explication, une fois : sur la première ligne.
      rang > 1 ? "" : "Les accords de sécurité sociale font compter vos périodes à "
        + "l'étranger pour le taux de votre pension française et vos droits à partir, "
        + "jamais pour sa durée : chaque régime ne vous sert que la part de votre "
        + "carrière passée en France. Sans accord, seule l'activité d'avant avril 1983 "
        + "compte, pour le taux.")
      + g.champDate(`etranger${rang}_debut`, "Du", date(periode === null ? null : periode.debut),
        "le mois où elle commence", "", bornes)
      + g.champDate(`etranger${rang}_fin`, "Au", date(periode === null ? null : periode.fin),
        "le mois où elle finit", "", bornes)
      + g.liste(`etranger${rang}_activite`, "Activité",
        [["", ACTIVITES_A_L_ETRANGER[0][1]], ...ACTIVITES_A_L_ETRANGER.slice(1)],
        periode === null || periode.activite === ACTIVITES_A_L_ETRANGER[0][0]
          ? "" : periode.activite)
      + g.liste(`etranger${rang}_avv`, "Assurance volontaire",
        [["", "aucune"], ["1", "1re catégorie"], ["2", "2e catégorie"], ["3", "3e catégorie"],
          ["4", "4e catégorie"]],
        periode?.avv ?? "", "", {},
        rang > 1 ? "" : "Le salarié expatrié qui cotise à l'assurance volontaire de la "
          + "Caisse des Français de l'étranger valide ses trimestres comme en France, "
          + "sur un salaire forfaitaire : le plafond de la sécurité sociale en 1re "
          + "catégorie, ses trois quarts en 2e, sa moitié en 3e, son quart en 4e, "
          + "d'office depuis 1969 jusqu'au trimestre de ses vingt-deux ans. Avant "
          + "1969, l'ordre était inverse : la 1re classe d'alors se déclare en 4e.");
    return ligne(`Période hors de France n° ${rang}`, champs, periode === null);
  });
  const pensions = [...saisie.pensions_etrangeres, null].slice(0, ETRANGER_MAXIMUM);
  const lignesPensions = pensions.map((pension, index) => {
    const rang = index + 1;
    const champs = g.liste(`pension_etrangere${rang}_pays`, "Servie par",
      [["", "—"], ...etats, organisation, autre], pension === null ? "" : pension.pays,
      "", {},
      rang > 1 ? "" : "Depuis 2012, le minimum contributif ne porte vos pensions qu'au "
        + "plafond de toutes vos retraites, étrangères comprises, hors celles des "
        + "règlements européens et de six conventions.")
      + g.champ(`pension_etrangere${rang}`, "Montant",
        pension === null ? "" : nombreBrut(pension.montant),
        "brut mensuel, en euros d'aujourd'hui", "number", { min: "1", step: "1" })
      + g.champDate(`pension_etrangere${rang}_debut`, "Depuis",
        date(pension === null ? null : pension.debut), "le mois où elle commence", "",
        bornes);
    return ligne(`Pension étrangère n° ${rang}`, champs, pension === null);
  });
  const residence = g.liste("residence", "Résidence après le départ",
    [["", "en France"], ...etats, autre], saisie.residence, "", {},
    "L'allocation de solidarité aux personnes âgées ne se sert qu'à qui réside en "
    + "France ; votre pension française, partout dans le monde.")
    + g.champ("mois_en_france", "Mois en France par an",
      saisie.mois_en_france === null ? "" : String(saisie.mois_en_france),
      "si vous y résidez", "number", { min: "0", max: "12", step: "1" },
      "L'allocation ne se sert qu'à qui séjourne en France plus de neuf mois par "
      + "année civile, plus de six avant septembre 2023.");
  const ouvert = saisie.etranger.length > 0 || saisie.pensions_etrangeres.length > 0
    || Boolean(saisie.residence) || saisie.mois_en_france !== null;
  return `
  <details class="options"${ouvert ? " open" : ""}>
    ${g.sommaire("Carrière hors de France")}
    <div class="metiers">${lignesPeriodes.join("")}${lignesPensions.join("")}</div>
    <div class="grille">${residence}</div>
  </details>`;
}

/**
 * Les périodes assimilées (le sixième domaine, action 130) : une ligne par
 * période — son motif, le dispositif d'un stage d'insertion, ses deux dates,
 * la fin exclue, et ses jours quand elle ne les compte pas tous —, suivie d'une
 * ligne vide tant qu'il reste de la place ; et la ligne de carrière qui est un
 * contrat d'apprentissage. Le formulaire déclare ; ce que chaque période
 * valide, et depuis quand, ce sont les fiches qui le disent
 * (`droit/compter.js`). La saisie refuse ce qui ne tient pas : une ligne
 * incomplète, un dispositif sans stage d'insertion, une période hors de la vie
 * ou après le départ, des jours de trop.
 */
function assimileesFormulaire(saisie) {
  // Une date dite à l'année ou au mois tombe au premier jour, que le
  // calendrier sait montrer.
  const jour = (date) => (date.length === 4 ? `${date}-01-01`
    : date.length === 7 ? `${date}-01` : date);
  const periodes = [...saisie.assimilees, null].slice(0, ASSIMILEES_MAXIMUM);
  const lignes = periodes.map((periode, index) => {
    const rang = index + 1;
    const champs = g.liste(`assimilee${rang}_motif`, "Motif",
      [["", "aucun"], ...MOTIFS_D_ASSIMILATION], periode === null ? "" : periode.motif,
      "", {},
      rang > 1 ? "" : "Ces périodes valident des trimestres sans cotisation, dans la "
        + "limite de quatre par an : les stages de la formation professionnelle depuis "
        + "2015, les TUC et stages d'insertion de 1977 à 1992 pour une pension prise "
        + "depuis septembre 2023, les sportifs de haut niveau depuis 2012, le congé "
        + "supplémentaire de naissance depuis juillet 2026.")
      + g.liste(`assimilee${rang}_dispositif`, "Dispositif",
        [["", "sans objet"], ...DISPOSITIFS_D_INSERTION], periode === null ? "" : periode.dispositif,
        "pour un TUC ou un stage d'insertion")
      + g.champDate(`assimilee${rang}_debut`, "Du",
        periode === null ? "" : jour(periode.debut), "le premier jour")
      + g.champDate(`assimilee${rang}_fin`, "Au",
        periode === null ? "" : jour(periode.fin), "le lendemain du dernier")
      + g.champ(`assimilee${rang}_jours`, "Jours",
        periode === null || periode.jours === null ? "" : String(periode.jours),
        "à dire si tous ne comptent pas", "number", { min: "1", step: "1" });
    return `<fieldset class="ligne-etrangere${periode === null ? " facultatif" : ""}">`
      + `<legend class="rang etranger">${echapper(`Période assimilée n° ${rang}`)}</legend>`
      + `<div class="grille">${champs}</div></fieldset>`;
  });
  const apprentissage = g.liste("apprentissage", "Contrat d'apprentissage",
    [["", "aucun"], ...saisie.lignesCarriere.map((_, index) => [String(index + 1),
      `le métier n° ${index + 1}`])],
    saisie.apprentissage === null ? "" : String(saisie.apprentissage), "", {},
    "Depuis 2014, un apprenti valide autant de trimestres que son contrat dure, même "
    + "payé moins que le seuil d'un trimestre : le complément ne se cotise pas. Le "
    + "métier que vous désignez est ce contrat, de son début à la ligne suivante.");
  const ouvert = saisie.assimilees.length > 0 || saisie.apprentissage !== null;
  return `
  <details class="options"${ouvert ? " open" : ""}>
    ${g.sommaire("Apprentissage et périodes assimilées")}
    <div class="metiers">${lignes.join("")}</div>
    <div class="grille">${apprentissage}</div>
  </details>`;
}

/**
 * Un champ par pension à dater : chaque régime de base de la carrière quand
 * elle en compte plusieurs, et chaque régime dont l'adresse dit déjà la date.
 * Vide, la date est présumée (`depart_de_chaque_regime`) ; une date plus
 * tardive la remplace, une plus précoce ne l'avance pas (`droit/departs.js`).
 */
function datesDesPensions(saisie, contexte, affiliations) {
  const catalogue = contexte.simulateur().catalogue;
  const declarees = new Map(saisie.demandes);
  const codes = regimesDeBaseSaisis(saisie, affiliations, catalogue);
  const aDater = codes.length > 1 ? [...codes] : [];
  for (const code of declarees.keys()) {
    if (!aDater.includes(code)) aDater.push(code);
  }
  const premier = saisie.dateDe(saisie.debut).plusMois(1);
  const bornes = {
    min: `${String(premier.annee).padStart(4, "0")}-${String(premier.mois).padStart(2, "0")}-01`,
    max: saisie.jourDe(AGE_LIQUIDATION_MAXIMAL, true),
  };
  return aDater.map((code) => g.champDate(`${PREFIXE_DEMANDE}${code}`,
    `Pension : ${catalogue.contient(code) ? catalogue.obtenir(code).nom : code}`,
    declarees.has(code) ? saisie.jourDe(declarees.get(code), true) : "",
    "demandée le ; vide, à la date présumée", "", bornes,
    "Chaque régime sert sa pension à la date où vous la demandez, au plus tôt quand "
    + "vous en remplissez les conditions. Laissée vide, elle est présumée : à votre "
    + "départ, à l'âge où le régime l'ouvre, ou dès la sortie de l'armée pour une "
    + "pension militaire. Une date plus tardive se dit ici, pour éviter une décote "
    + "qui tient à l'âge ou toucher une surcote. Une date plus précoce ferait de la "
    + "fin de votre carrière une activité après une première pension : avancez alors "
    + "votre départ, et dites l'activité qui suit."));
}

/**
 * Les trois premières lignes d'un relevé, montrées dans le formulaire. Elles
 * disent le format mieux qu'une phrase : une année, un statut, ce qui a été
 * gagné cette année-là, et les trimestres que le relevé porte en face.
 */
export const EXEMPLE_RELEVE = "1998:salarie_prive_non_cadre:14200:4\n"
  + "1999:salarie_prive_non_cadre:15100:4\n"
  + "2000:salarie_prive_cadre:19800:4";

/**
 * Le relevé de carrière : la saisie exacte, celle qui ne suppose rien.
 *
 * LE PREMIER MODE DE REMPLISSAGE (le propriétaire, le 20 octobre 2026). Le
 * dépôt ouvre le formulaire, avant la naissance et les périodes, et hors de
 * tout dépliant : replié sous les métiers, il passait pour une option, quand la
 * carrière qu'il écrit est la plus exacte. Ce qu'il en coûte au formulaire
 * vierge tient en un libellé et une ligne — d'où le relevé se télécharge — ;
 * le reste s'ouvre sous un point d'interrogation. La carrière paramétrique
 * suit, pour qui n'a pas son relevé sous la main : on la remplit en trente
 * secondes, sans rien avoir sous les yeux.
 *
 * LE DÉPÔT DU PDF VIENT AVANT la saisie à la main, qui reste repliée. Recopier
 * quarante-cinq lignes de chiffres est ce qui fermait ce chemin à presque tout
 * le monde : le document est déjà écrit, et le navigateur sait le lire. Le
 * dépliant de la saisie à la main s'ouvre de lui-même quand un relevé est
 * saisi : sinon, l'adresse porterait une carrière que la page ne montrerait
 * pas. Le champ de fichier n'a pas de `name` — un formulaire en GET porterait
 * sinon le nom du fichier dans l'adresse, et une adresse partagée dirait à tous
 * d'où vient la carrière. Ce qui le branche est dans `routeur.js`, avec le
 * reste de ce qui vit entre deux rendus.
 */
function releveFormulaire(saisie, affiliations) {
  const bulle = g.bulle(
    "Ce que le relevé remplace, et comment il se lit",
    "Sans les trimestres, le modèle les déduit du montant. Le revenu est celui "
    + "de l'année entière, en euros de cette année-là ; un relevé antérieur à "
    + "2002 est en francs, à diviser par 6,55957 — le dépôt le fait tout seul. "
    + "Les codes de régime sont ceux du menu des statuts, plus bas. Rempli, ce "
    + "champ <strong>remplace</strong> les métiers, le profil et le niveau de "
    + "revenu : rien n'est plus reconstitué, sinon les années qui le séparent "
    + "du départ, où sa dernière année se poursuit. Naissance, date de départ, "
    + "enfants, primes et interruptions continuent de valoir.",
  );
  const depot = g.bulle(
    "Votre relevé de carrière : en savoir plus",
    "Le simulateur le lit et écrit la carrière à votre place, année par année. "
    + 'Il se télécharge sur <a href="https://www.info-retraite.fr/">info-retraite.fr</a> '
    + "(« Mon compte retraite », puis « Ma carrière ») : tous régimes, et à tout "
    + 'âge. Ou sur <a href="https://www.lassuranceretraite.fr/">lassuranceretraite.fr</a>, '
    + "pour le seul régime général. Le fichier est lu <strong>dans votre "
    + "navigateur</strong> : il n'est envoyé nulle part, ni conservé. Seule la "
    + "carrière qu'il écrit est gardée, par votre navigateur, avec le reste de la "
    + "saisie.",
  );
  return `
<div class="depot">
  <p class="depot-bouton"><label for="releve-fichier">
  <strong>Déposez votre relevé de carrière</strong>${depot}</label>
  <input type="file" id="releve-fichier" class="releve-fichier"
  accept="application/pdf,text/plain,.pdf,.txt"></p>
  <p class="discret">À télécharger sur
  <a href="https://www.info-retraite.fr/">info-retraite.fr</a></p>
  <p class="rapport-releve" role="status"></p>
</div>
<details class="releve"${saisie.releveActif ? " open" : ""}>
  ${g.sommaire("Ou recopiez-le à la main")}
  <p class="discret">Une ligne par année : <strong>année:régime:revenu</strong>,
  et <strong>:trimestres</strong> si le relevé les porte.${bulle}</p>
  ${g.zone("releve", "Relevé de carrière", saisie.releve,
    `${RELEVE_MAXIMUM} lignes maximum ; vide, voir les périodes ci-dessous`, 10,
    { placeholder: EXEMPLE_RELEVE, spellcheck: "false" })}${entreesFormulaire(saisie, affiliations)}
</details>
`;
}

/**
 * Les statuts dont le relevé ouvre l'emploi l'année même où ils ferment aux
 * recrutés, en cours d'année : `[code, année, fermeture]`. L'année seule n'y
 * tranche pas entre l'ancien régime et le droit commun. `null` tant que le
 * relevé ne se lit pas.
 */
function entreesATrancher(saisie, affiliations) {
  if (!saisie.releveActif) return [];
  let lignes;
  try {
    lignes = saisie.releveAnalyse().filter((ligne) => ligne.type_periode === "emploi");
  } catch (erreur) {
    if (!(erreur instanceof ErreurSaisie)) throw erreur;
    return null;
  }
  return [...new Set(lignes.map((ligne) => ligne.affiliation))]
    .map((code) => {
      const annee = anneeDEntree(lignes, ...affiliations.statutsDuContrat(code));
      return [code, annee, affiliations.fermetureEnCoursDAnnee(code, annee)];
    })
    .filter(([, , fermeture]) => fermeture !== null);
}

/**
 * Les mêmes champs pour un relevé qu'on vient de déposer, avant tout calcul :
 * `requete` est celle du formulaire, et porte les mois que le relevé date.
 */
export function moisDEntreeDuReleve(requete, contexte) {
  const saisie = saisieRefusee(requete, contexte.paquet.presomptions);
  return saisie === null ? ""
    : entreesFormulaire(saisie, contexte.simulateur().affiliations);
}

/**
 * Le mois d'entrée, demandé pour chaque statut que l'année seule ne tranche pas.
 * Un relevé à corriger garde, cachés, les mois déjà dits.
 */
function entreesFormulaire(saisie, affiliations) {
  const aTrancher = entreesATrancher(saisie, affiliations);
  if (aTrancher === null) {
    return saisie.entrees.map(([code, mois]) => g.cache(`${PREFIXE_ENTREE}${code}`, mois))
      .join("");
  }
  return aTrancher.map(([code, annee, fermeture]) => {
    const mois = saisie.moisDEntreeDit(code, annee);
    const valeur = (rang) => `${annee}-${String(rang).padStart(2, "0")}`;
    return g.liste(`${PREFIXE_ENTREE}${code}`, `Mois d'entrée : ${affiliations.libelle(code)}`,
      [["", "à préciser"], ...NOMS_DE_MOIS.map((nom, i) => [valeur(i + 1),
        `${nom} ${annee}${i === 0 ? ", ou avant" : ""}`])],
      mois === null ? "" : valeur(mois),
      `ce statut est fermé aux recrutés depuis ${formaterBorne(fermeture)}`);
  }).join("");
}

//: Ce que le champ de revenu ne demande PAS, et ce qu'un retraité saisit à la
//: place. Commun aux quatre compléments — la confusion ne tient ni au mode, ni
//: au statut, ni à l'unité —, et posé là plutôt que dans un encadré : c'est
//: devant le champ qu'on se demande quoi y écrire.
const APPEL_REVENU_RETRAITE = " Jamais une pension : la pension est ce que le "
  + "simulateur CALCULE, et l'écrire ici reviendrait à cotiser dessus. Le "
  + "montant rendu serait alors celui de quelqu'un qui aurait gagné, toute sa "
  + "vie, ce que vous touchez une fois à la retraite. Déjà à la retraite ? "
  + "Écrivez ce que vous gagniez en travaillant, au milieu de votre carrière. "
  + "Ou déposez votre relevé, plus haut : il écrit la carrière année par année, "
  + "et dispense de l'estimer.";

/**
 * Le champ d'une période de micro-entrepreneur qui dit son activité : un
 * chiffre d'affaires, ou des recettes, que le modèle abat (L. 613-7, II). Ni
 * brut ni net ; la saisie lui oppose les bornes du revenu.
 */
function champChiffreDAffaires(nom, saisie, valeur, vide) {
  const recettes = ["liberal", "cipav"].includes(saisie.micro);
  const quoi = recettes ? "Recettes" : "Chiffre d'affaires";
  const abattement = Math.round(100 * ABATTEMENTS_MICRO[saisie.micro]);
  if (!saisie.revenu_en_euros) {
    return g.champ(nom, `${quoi}, en multiples du salaire moyen`, valeur,
      `abattu de ${abattement} %${vide}`, "number",
      { min: "0.1", max: "10", step: nombreBrut(PAS_MULTIPLE) });
  }
  return g.champ(nom, recettes ? "Recettes mensuelles" : "Chiffre d'affaires mensuel", valeur,
    `en euros par mois, abattu de ${abattement} %${vide}`, "number",
    { min: "0", step: "1" });
}

/**
 * Le champ d'une période payée à l'indice, quand le fonctionnaire le dit : son
 * indice majoré, dont l'aide chiffre le traitement, et la rémunération que la
 * part de primes en tire. Ni brut ni net, ni euros ni multiple ; la saisie lui
 * oppose les bornes du revenu.
 */
function champIndice(nom, saisie, echelle, valeur, bref, vide) {
  let aide = "celui de votre bulletin de paie";
  if (Number(valeur) > 0) {
    aide = `traitement de ${g.euros(echelle.traitement(Number(valeur)))} bruts par mois`;
    if (saisie.primes > 0) {
      aide += `, ${g.euros(echelle.remuneration(Number(valeur), saisie.primes))} `
        + "primes comprises";
    }
  }
  return g.champ(nom, "Indice majoré", valeur, `${aide}${vide}`, "number",
    { min: "1", step: "1" },
    bref ? ""
      : "Celui de votre bulletin de paie. Le modèle en fait votre traitement "
        + "d'aujourd'hui, au point de l'année, puis le suit, comme un revenu en "
        + "euros, le long du salaire moyen, année après année.");
}

/**
 * Le champ d'une période de conjoint collaborateur : le revenu du chef
 * d'entreprise, dont l'option ne cotise qu'une part, et que le forfait ignore
 * (D. 633-19-2). Ses bornes sont celles d'un revenu, que la saisie oppose aussi.
 */
function champRevenuDuChef(nom, saisie, valeur, vide) {
  const option = saisie.collaborateur;
  const part = option
    ? `vous en cotisez ${g.pourcentage(PARTS_COLLABORATEUR[option], false,
      option === "tiers" ? 2 : 0)}`
    : "sans effet au forfait";
  if (!saisie.revenu_en_euros) {
    return g.champ(nom, "Revenu du chef d'entreprise, en multiples du salaire moyen",
      valeur, `${part}${vide}`, "number",
      { min: "0.1", max: "10", step: nombreBrut(PAS_MULTIPLE) });
  }
  const mot = saisie.saisieEnNet ? "net" : "brut";
  return g.champ(nom, `Revenu ${mot} mensuel du chef d'entreprise`, valeur,
    `en euros par mois ; ${part}${vide}`, "number", { min: "0", step: "1" });
}

/**
 * Le champ « combien gagnez-vous », dans l'unité choisie. Le libellé porte le
 * mot « brut » et l'aide dit où le lire : c'est la question qui revenait le plus
 * souvent devant ce formulaire, et elle se règle là, sur le champ, plutôt que
 * dans un encadré qu'on lit après avoir répondu.
 *
 * Il porte aussi « d'activité », et c'est la question suivante. « Revenu
 * mensuel », sous une date de départ qui peut être passée, se lit comme « ce
 * que vous touchez aujourd'hui » : un actif y met son salaire, un retraité y
 * mettrait sa pension. Rien ne clocherait : le modèle cotiserait sur ce montant
 * comme sur un salaire, et rendrait une pension bien plus petite que celle
 * qu'il touche — un résultat faux, mais vraisemblable, qui ne se détecte pas à
 * l'œil. D'où la mise en garde sur le champ, et non ailleurs.
 *
 * `siVide` s'ajoute à l'aide brève d'un champ facultatif : ce que vaut le champ
 * laissé vide.
 */
function champRevenu(nom, saisie, echelle, valeur, bref = false, siVide = "",
  statut = "") {
  const vide = siVide ? ` ; ${siVide}` : "";
  if (saisie.enIndice(statut)) {
    return champIndice(nom, saisie, echelle, valeur, bref, vide);
  }
  if (saisie.enChiffreDAffaires(statut)) {
    return champChiffreDAffaires(nom, saisie, valeur, vide);
  }
  if (CONJOINTS_COLLABORATEURS.has(statut)) {
    return champRevenuDuChef(nom, saisie, valeur, vide);
  }
  if (!saisie.revenu_en_euros) {
    const aideMultiple = bref
      ? `en multiples du salaire moyen brut${vide}`
      : `1 = salaire moyen, soit ${g.euros(echelle.mensuel(1))} bruts par mois`;
    return g.champ(nom, "Niveau de revenu d'activité", valeur, aideMultiple,
      "number",
      { min: "0.1", max: "10", step: nombreBrut(PAS_MULTIPLE) },
      bref ? ""
        : "Le modèle raisonne en multiples du salaire moyen par tête : c'est "
          + "l'unité qui garde son sens sur quatre-vingts ans, quand un montant "
          + "n'en a que rapporté à son année." + APPEL_REVENU_RETRAITE);
  }
  // « Revenu » et non « salaire » : douze des vingt-deux statuts ne sont pas
  // salariés, et un artisan n'a ni salaire ni fiche de paie. Le brut garde le
  // même sens pour lui — ce sur quoi ses cotisations sont assises —, et la
  // fiche de paie n'est plus donnée que comme l'exemple qu'elle est.
  // Le libellé suit la bascule : demander un « revenu brut » sous un réglage
  // qui annonce le net ferait taper l'un pour l'autre. Les repères chiffrés —
  // SMIC, salaire moyen — sont bruts par nature et sont convertis eux
  // aussi, ou laissés tels quels quand on ne sait pas les convertir. Le
  // plafond de la Sécurité sociale n'en fait plus partie : sous un champ
  // numérique, « plafond 4 005 € » se lit comme le maximum que le champ
  // accepte, et c'est ainsi qu'un lecteur l'a lu.
  const enNet = saisie.saisieEnNet;
  const mot = enNet ? "net" : "brut";
  // Le statut dont le dépôt n'a pas les prélèvements hors retraite : le nombre
  // y est lu tel quel. L'aide doit le dire ELLE AUSSI, et non promettre une
  // conversion que l'avertissement voisin viendra démentir.
  const converti = enNet && echelle.convertit(saisie.statut);
  const repere = converti
    ? ((montant) => echelle.netMensuel(montant, saisie.statut, saisie.derniereAnnee(0)))
    : ((montant) => montant);
  // Le libellé dit déjà le brut, ou le net, et le mois : l'aide brève n'en
  // garde que l'unité, que le libellé ne dit pas.
  const aide = bref
    ? `en euros${vide}`
    : `Repères : SMIC ${g.euros(repere(echelle.smic))}, salaire moyen `
      + `${g.euros(repere(echelle.mensuel(1)))}`;
  let complement;
  if (converti) {
    complement = "En euros d'aujourd'hui, avant impôt sur le revenu — pour "
      + "un salarié, la ligne « net à payer avant impôt » de la fiche de paie. Le "
      + "modèle remonte au brut par les prélèvements de votre statut, puis le "
      + "suit le long du salaire moyen, année après année.";
  } else if (enNet) {
    complement = "En euros d'aujourd'hui. Le modèle n'a pas les prélèvements "
      + "hors retraite de ce statut : il ne peut pas remonter au brut, et lit "
      + "donc le nombre tel quel, puis le suit le long du salaire moyen, "
      + "année après année.";
  } else {
    complement = "En euros d'aujourd'hui, avant cotisations et impôt — pour un "
      + "salarié, la ligne « brut » de la fiche de paie. Le modèle le suit "
      + "ensuite le long du salaire moyen, année après année.";
  }
  return g.champ(nom, `Revenu d'activité ${mot} mensuel`, valeur, aide, "number",
    { min: "0", step: "1" },
    bref ? "" : complement + APPEL_REVENU_RETRAITE);
}

/**
 * Ce que le profil fait du salaire saisi, en toutes lettres. Sans elle, saisir
 * « 2 900 € par mois » se lit comme la promesse de gagner 2 900 € chaque année
 * de sa vie, alors que le revenu saisi est celui du milieu de carrière et que
 * le profil le déforme aux deux bouts.
 */
/**
 * Le champ « combien touchez-vous », qui remplace les revenus.
 *
 * IL EST DANS LA MÊME CONVENTION QUE LES MONTANTS AFFICHÉS, et c'est ce qui le
 * rend utilisable sans rien convertir : pour un retraité, la pension qu'il
 * touche AUJOURD'HUI, celle de son relevé bancaire. Le simulateur calcule sa
 * pension de départ, la revalorise comme chaque régime l'a fait depuis, et
 * c'est à cette pension-là qu'il compare le montant saisi.
 *
 * Il a longtemps supposé l'inverse — qu'une pension qui a suivi les prix garde
 * son pouvoir d'achat, si bien que la première pension ramenée en euros
 * d'aujourd'hui ÉTAIT celle qu'on touche. Les pensions n'ont pas suivi les
 * prix, et le revenu que la page en déduisait était trop bas d'autant.
 */
function champPension(saisie) {
  // Deux accords pour un seul mode : la PENSION est nette, les EUROS sont
  // nets. « en euros nettes par mois » s'est affiché une fois.
  const mot = saisie.enNet ? "nette" : "brute";
  const euros = saisie.enNet ? "nets" : "bruts";
  const aide = `en euros ${euros} par mois, l'année de référence étant `
    + `${saisie.euros}`;
  const complement = "Déjà à la retraite ? C'est la pension que vous touchez "
    + "aujourd'hui, telle qu'elle tombe sur le compte. Le simulateur calcule "
    + "celle de votre départ, puis la revalorise comme chaque régime l'a fait "
    + "depuis — la retraite de base par les coefficients de la loi, la "
    + "complémentaire par la valeur de son point —, et c'est à celle "
    + "d'aujourd'hui qu'il compare le montant saisi. Pas encore à la "
    + "retraite ? C'est alors la pension que vous visez, et la page dira "
    + "quel revenu d'activité il y faut.";
  return g.champ("pension", `Pension ${mot} mensuelle`,
    nombreBrut(saisie.pension), aide, "number", { min: "0", step: "1" },
    complement);
}

/**
 * Le champ de pension, et la phrase qui dit ce qu'il remplace. Muet tant que
 * c'est le revenu qu'on saisit : un champ grisé, ou même seulement présent,
 * ferait croire que les deux nombres comptent à la fois.
 */
function blocPension(saisie) {
  if (!saisie.parPension) return "";
  return `
<div class="grille cible-pension">${champPension(saisie)}</div>
<p class="discret">Le revenu de chaque période a disparu : c'est lui que la
page cherche. Toutes les périodes reçoivent le <strong>même niveau de
revenu</strong>, que le profil de carrière déforme ensuite aux deux bouts ;
pour une carrière dont le revenu change d'un métier à l'autre, c'est le relevé
qu'il faut déposer.</p>
`;
}

/**
 * Quand la situation déclarée et la date de départ ne disent pas la même chose.
 *
 * LE MODÈLE NE LIT QUE LA DATE, et c'est ce qui rend ce désaccord inoffensif :
 * aucun chiffre n'en dépend. Le formulaire le dit plutôt que de trancher —
 * corriger la date effacerait une carrière saisie, refuser la saisie
 * arrêterait quelqu'un sur un réglage qui ne change aucun résultat.
 *
 * Le cas se produit au premier clic : l'exemple par défaut est celui d'un
 * actif né en 2000, et le déclarer retraité laisse son départ en 2064. Dire ce
 * qui cloche vaut mieux que réécrire deux dates sous ses doigts.
 */
function desaccordDeSituation(saisie, contexte) {
  const annee = saisie.dateDe(saisie.liquidation, true).annee;
  const passe = annee < contexte.base.annee_courante;
  if (passe === (saisie.situation === "retraite")) return "";
  const phrase = passe
    ? `Vous vous dites en activité, mais le départ est daté de ${annee}, qui `
      + "est passé : c'est la date qui compte, et le calcul sera celui d'un "
      + "retraité."
    : `Vous vous dites à la retraite, mais le départ est daté de ${annee}, qui `
      + "est à venir : c'est la date qui compte, et le calcul sera celui d'un "
      + "actif.";
  return `<p class="discret">${phrase}</p>`;
}

/**
 * La première question : en activité, ou à la retraite ?
 *
 * ELLE EST PREMIÈRE PARCE QU'ELLE COMMANDE LE RESTE. Le formulaire demandait
 * auparavant « je saisis : mon revenu / ma pension », c'est-à-dire de choisir
 * une entrée du calcul — une question de modélisation posée à quelqu'un qui
 * n'est pas venu modéliser. Celle-ci ne demande que ce qu'on est, et la saisie
 * s'en déduit : un actif ne connaît pas sa pension, un retraité ne se souvient
 * pas de son salaire. Le lien porte donc les DEUX réglages, et choisir sa
 * situation reconfigure le formulaire d'un coup.
 *
 * Rien n'est traduit d'un état à l'autre — le nombre déjà tapé est un revenu
 * ou une pension, et les deux ne se convertissent pas l'un en l'autre sans
 * lancer une simulation, ce qu'un lien de formulaire n'a pas à faire.
 */
function basculeSituation(saisie) {
  const actif = saisie.situation === "actif";
  const autre = actif ? "retraite" : "actif";
  const cible = g.lienAvecRequete("/simuler", echapper(saisie.requete({
    situation: autre, saisie_par: SAISIE_DE_LA_SITUATION[autre],
  })));
  const [enActivite, aLaRetraite] = SITUATIONS.map(([, libelle]) => libelle);
  const branches = [
    [enActivite, actif ? "#" : cible],
    [aLaRetraite, actif ? cible : "#"],
  ];
  return g.bascule("Vous êtes", branches, actif ? enActivite : aLaRetraite);
}

/**
 * L'échappatoire, offerte LÀ OÙ ELLE SERT et non comme un réglage de plus.
 *
 * La situation commande la saisie, mais elle ne la scelle pas : un retraité
 * peut préférer donner ce qu'il gagnait, parce qu'il a gardé ses fiches de
 * paie. Une ligne sous le champ suffit à le lui offrir, et une bascule
 * permanente aurait remis à tout le monde la question qu'on vient de retirer.
 *
 * ELLE NE PARAÎT QUE DANS UN SENS, et c'est un arbitrage assumé. Le chemin
 * inverse — un actif qui vise une pension et demande quel revenu elle
 * suppose — existe, la page le calcule, et le complément du champ le dit ;
 * mais c'est une autre question que celle du simulateur, elle n'intéresse
 * qu'une minorité, et une ligne de plus sur le formulaire de TOUT LE MONDE est
 * un prix trop élevé pour elle.
 */
function lienAutreSaisie(saisie) {
  if (!saisie.parPension) return "";
  const cible = g.lienAvecRequete("/simuler", echapper(saisie.requete({ saisie_par: "revenu" })));
  return `<p class="discret"><a href="${cible}">Ou saisir ce que vous `
    + "gagniez.</a></p>";
}

function aideProfil(paquet, profil, affiliation = null) {
  const [debut, fin] = bornesDeformation(paquet, profil, affiliation);
  if (debut === fin) {
    return "le revenu saisi vaut pour toutes les années de la carrière";
  }
  return `le revenu saisi est celui du milieu de carrière : ×${g.nombre(debut, 2)} `
    + `au premier emploi, ×${g.nombre(fin, 2)} après une carrière complète`;
}

/**
 * Le lien qui change l'unité de saisie, montants déjà convertis.
 *
 * Un lien, et non un menu : un formulaire HTML ne convertit rien quand on change
 * un menu, si bien que le nombre resterait celui de l'ancienne unité —
 * « 3 500 » deviendrait 3 500 fois le salaire moyen, et la page refuserait la
 * saisie au lieu de la traduire. Le lien, lui, porte l'adresse complète, unité
 * ET montants déjà traduits : la page revient dans l'autre unité en décrivant
 * exactement la même carrière. C'est la façon dont tout le reste du site
 * navigue, et elle ne demande pas une ligne de JavaScript.
 *
 * L'unité vaut pour toute la carrière : une unité par métier n'aurait décrit
 * aucune carrière réelle, et aurait posé six fois la même question.
 */
function basculeUnite(saisie, echelle) {
  const versLesEuros = !saisie.revenu_en_euros;
  const cible = g.lienAvecRequete("/simuler", echapper(saisie.requete(
    remplacementsUnite(saisie, echelle))));
  // Le MÊME composant que la bascule des montants, juste au-dessus d'elle :
  // deux réglages de même nature n'avaient pas la même forme, et l'un des deux
  // ne se voyait pas.
  const euros = "€ par mois";
  const multiple = "× salaire moyen";
  const branches = versLesEuros
    ? [[euros, cible], [multiple, "#"]]
    : [[euros, "#"], [multiple, cible]];
  return g.bascule("Unité", branches, versLesEuros ? multiple : euros);
}

/**
 * Ce que la bascule d'unité change dans l'adresse : l'unité, et chaque revenu
 * déjà traduit dans l'autre. Le lien du rendu et `requeteBasculee` en
 * dépendent tous deux : une seule traduction, où qu'elle se fasse.
 */
function remplacementsUnite(saisie, echelle) {
  const versLesEuros = !saisie.revenu_en_euros;
  const autre = versLesEuros ? "euros_mois" : "moyen";
  // `niveaux` ramène les montants à l'unité du modèle quelle que soit celle de
  // la saisie : la traduction dans l'autre sens part donc toujours de là. Un
  // indice majoré n'a pas d'unité : il passe tel quel.
  const lignes = saisie.lignesCarriere;
  const valeurs = saisie.niveaux(echelle).map((niveau, index) => nombreBrut(
    saisie.enIndice(lignes[index].statut) ? lignes[index].salaire
      : versLesEuros ? echelle.eurosDansLesBornes(niveau)
        : arrondir(niveau, DECIMALES_MULTIPLE),
  ));
  const remplacements = { unite_revenu: autre, salaire: valeurs[0] };
  valeurs.slice(1).forEach((valeur, index) => {
    remplacements[`metier${index + 2}_salaire`] = valeur;
  });
  return remplacements;
}

/**
 * L'adresse d'une bascule du simulateur, refaite sur ce que le formulaire
 * porte AU MOMENT DU CLIC.
 *
 * Les liens des bascules sont écrits au rendu, depuis la saisie qu'on vient de
 * calculer, et ils emportent les montants de CETTE saisie, déjà traduits. Ce
 * qui a été tapé depuis n'y est pas : suivre le lien le perdait. Une date de
 * naissance changée revenait à celle de l'exemple, et un revenu de 3 333 €
 * nets devenait, au clic sur « brut », le brut des 3 500 € de l'exemple. Le
 * script de la page appelle donc ceci au clic, avec les champs du formulaire
 * et l'adresse du lien, et suit l'adresse rendue.
 *
 * `formulaire` et `lien` sont des requêtes décodées, `{ clé: valeur }`. Le
 * lien ne sert qu'à dire vers quoi l'on bascule, et cela se lit sur les quatre
 * clés qu'une bascule touche ; ses montants, écrits pour l'ancienne saisie,
 * sont refaits ici, par les mêmes `remplacementsUnite` et
 * `remplacementsMontants` que le rendu. Lève `ErreurSaisie` si le formulaire
 * ne se lit pas : il n'y a alors rien à traduire, et c'est le refus qu'il
 * faut montrer.
 */
export function requeteBasculee(contexte, formulaire, lien) {
  const saisie = Saisie.depuisRequete(formulaire, false, contexte.paquet.presomptions);
  const vers = (nom) => (nom in lien ? lien[nom] : saisie[nom]);
  if (vers("montants") !== saisie.montants) {
    // La pension saisie se traduit au taux de la personne, que seule la
    // simulation donne : c'est ce que fait le rendu. Une saisie que le
    // simulateur refuse se traduit au taux d'une pension de base, comme le
    // formulaire qui la remontrera avec son refus.
    let comparaison = null;
    if (saisie.saisie_par === "pension") {
      try {
        comparaison = contexte.simuler(saisie);
      } catch (erreur) {
        if (fauteDeProgramme(erreur)) throw erreur;
      }
    }
    const tauxPension = Montants.depuis(
      saisie, contexte.simulateur(), comparaison).tauxPension;
    return saisie.requete(
      remplacementsMontants(saisie, contexte.echelle(saisie), tauxPension));
  }
  if (vers("unite_revenu") !== saisie.unite_revenu) {
    return saisie.requete(remplacementsUnite(saisie, contexte.echelle(saisie)));
  }
  // La situation et ce qu'on saisit ne se traduisent pas : un revenu ne
  // devient pas une pension sans simulation. Voir `basculeSituation`.
  return saisie.requete({
    situation: parmi(lien, "situation", SITUATIONS, saisie.situation),
    saisie_par: parmi(lien, "saisie_par", SAISIES, saisie.saisie_par),
  });
}

/**
 * Une ligne par période, plus une ligne vide pour en ajouter une.
 *
 * C'est ce qui permet d'allonger la carrière sans une ligne de JavaScript : la
 * ligne vide est renvoyée avec le reste du formulaire, et devient une période
 * dès qu'on la remplit. Une ligne de plus apparaît alors à sa suite, jusqu'à
 * ``METIERS_MAXIMUM``.
 *
 * Une période est un métier, ou une période sans emploi : le menu de chaque
 * ligne suivante propose les deux, et la dernière dit donc, quand elle est sans
 * emploi, la date à laquelle l'activité s'arrête.
 */
/**
 * Les motifs de dispense de l'assiette minimale, dans l'ordre où la bulle les
 * dit, et leur libellé, celui de la table
 * (`legislation/dispenses_assiette_minimale.yaml`, `dit`).
 */
const MOTIFS_DE_DISPENSE = Object.freeze({
  rsa: "bénéficiaire du revenu de solidarité active",
  prime_activite: "bénéficiaire de la prime d'activité",
  activite_saisonniere: "activité accessoire saisonnière",
  activite_non_principale: "activité libérale qui n'est pas l'activité principale",
  pensionne: "libéral titulaire d'une retraite ou d'une pension d'invalidité",
});

/**
 * La bulle du champ des dispenses (action 138, étape 18) : chaque motif que
 * le paquet connaît, par son code, et les années où le texte dispense, lues
 * au paquet (`dispenses_assiette_minimale`) — un motif de plus dans la table
 * y paraît, sous son code.
 */
function aideDesDispenses(paquet) {
  const table = paquet.dispenses_assiette_minimale ?? {};
  const ordre = Object.keys(MOTIFS_DE_DISPENSE);
  const rang = (motif) => (ordre.includes(motif) ? ordre.indexOf(motif) : ordre.length);
  const motifs = Object.keys(table).sort((a, b) => rang(a) - rang(b) || a.localeCompare(b))
    .map((motif) => {
      const [, debut, fin] = table[motif];
      const libelle = MOTIFS_DE_DISPENSE[motif] ? `, ${MOTIFS_DE_DISPENSE[motif]}` : "";
      return `« ${motif} »${libelle}, `
        + (fin === null ? `depuis ${debut}` : `de ${debut} à ${fin}`);
    });
  return "Artisan, commerçant ou libéral, vous cotisez au moins sur une assiette "
    + "minimale, qui vous valide des trimestres même les années où vous déclarez "
    + `peu. Les textes vous en dispensent : ${motifs.join(" ; ")}. Ces années-là, `
    + "vous ne cotisez que sur votre revenu, et ne validez que ce qu'il valide. "
    + "Si vous avez demandé à cotiser sur l'assiette minimale, ne déclarez rien.";
}

/** Où se passent les années de chaque département, pour la bulle du champ. */
const LIEUX_D_OUTRE_MER = Object.freeze({
  guadeloupe: "en Guadeloupe", guyane: "en Guyane", martinique: "en Martinique",
  reunion: "à La Réunion",
});

/**
 * La bulle du champ des années outre-mer (action 177, étape 7) : chaque
 * département sous son code (`DEPARTEMENTS_OUTRE_MER`), ce que ses années
 * changent — le seuil du trimestre jusqu'en 1995 (R. 753-21, R. 351-9), et
 * l'exonération de l'indépendant sous le montant que le paquet porte
 * aujourd'hui (`exoneration_independants_outre_mer`, L. 756-3, D. 756-7),
 * et les années de 1973 à 1975, que le paquet porte sans montant, où
 * l'indépendant n'a aucun droit (décret n° 75-1098, article 11) —, et
 * Mayotte, qui se dit par le statut.
 */
function aideDeLOutreMer(paquet) {
  const lieux = DEPARTEMENTS_OUTRE_MER.map((code) => `${LIEUX_D_OUTRE_MER[code]} (« ${code} »)`);
  const lignes = paquet.exoneration_independants_outre_mer ?? [];
  const [, , , montant] = lignes.find(([, , fin]) => fin === null) ?? [];
  const [, debut, fin] = lignes.find(([, , , euros]) => euros === null) ?? [];
  const sansDroit = debut === undefined ? ""
    : ` De ${debut} à ${fin}, l'artisan, le commerçant ou le gérant d'un débit de `
      + "tabac n'y cotisait pas, et ces années ne lui ouvrent aucun droit : le "
      + "versement facultatif que le décret n° 75-1098 lui ouvrait n'est pas compté.";
  const exoneration = (montant === undefined ? ""
    : " L'artisan ou le commerçant dont le revenu de l'année n'y dépasse pas "
      + `${g.euros(montant)} ne cotise pas, et l'année ne lui ouvre aucun droit.`)
    + sansDroit;
  return `Les années travaillées ${lieux.slice(0, -1).join(", ")} ou ${lieux.at(-1)}. `
    + "Jusqu'en 1995, le salaire minimum y était plus bas qu'en métropole : un "
    + `trimestre s'y validait sur un plus petit salaire.${exoneration} Toute `
    + "activité de ces années le porte, celles d'un relevé comprises : nommez "
    + "l'année où vous y êtes arrivé et celle où vous en êtes parti, même "
    + "entamées, et les années jusqu'à votre départ si vous y travaillez encore. "
    + "Mayotte se dit par le statut de la période, salarié ou travailleur "
    + "indépendant de Mayotte.";
}

/** Le bloc `lodeom` du salarié du privé, au paquet. */
function lodeomDuPaquet(paquet) {
  return paquet.prelevements_remuneration.profils.salarie_prive.lodeom;
}

/** Un multiple du SMIC, à la française : « 2 SMIC », « 1,3 SMIC ». */
function enSmic(multiple) {
  return `${g.nombre(multiple, Number.isInteger(multiple) ? 0 : 1)} SMIC`;
}

/**
 * Jusqu'où un barème de la Lodeom exonère, et où il s'éteint (L. 752-3-2,
 * III), lus au paquet : le palier de l'innovation et de la croissance s'en
 * tient aux cotisations de son premier seuil.
 */
function seuilsDeLaLodeom(bareme) {
  const palier = bareme.palier_jusqu_en_smic === null ? ""
    : `, puis celles d'un salaire de ${enSmic(bareme.seuil_total)} jusqu'à `
      + enSmic(bareme.palier_jusqu_en_smic);
  return `${enSmic(bareme.seuil_total)}${palier}, et s'éteint à `
    + enSmic(bareme.seuil_de_sortie);
}

/**
 * La bulle du menu de la Lodeom (action 138, étape 18) : chaque barème du
 * paquet, et ses seuils.
 */
function aideDeLaLodeom(lodeom) {
  const baremes = Object.values(lodeom.baremes).map((bareme) =>
    `au ${bareme.libelle}, elle les efface toutes jusqu'à ${seuilsDeLaLodeom(bareme)}`);
  return "En Guadeloupe, en Guyane, en Martinique et à La Réunion, l'employeur de "
    + "moins de onze salariés, ou d'un secteur que la loi énumère, reçoit à la place "
    + "de la réduction générale une exonération de ses cotisations (article "
    + `L. 752-3-2 du code de la sécurité sociale) : ${baremes.join(" ; ")}. `
    + "Elle ne change pas vos droits : seulement votre fiche de paie, le coût de "
    + "votre travail et ce que la proposition vous ferait gagner.";
}

/**
 * Ce que saisit le micro-entrepreneur (action 138, étape 12) : son revenu déjà
 * abattu, comme avant, ou son chiffre d'affaires, que le modèle abat selon son
 * activité, la Cipav routant ses périodes vers les régimes du libéral. Le menu
 * ne paraît qu'avec une période de micro-entrepreneur, ou une activité déjà
 * dite ; avec lui, son assurance maladie en 2014 et en 2015 (action 177,
 * étape 6), qui avance son premier trimestre hors du RSI, quand la réponse
 * compte (`horsDuRsiEnJeu`) ou qu'elle est déjà dite, pour qu'on la défasse.
 */
function microFormulaire(saisie, paquet) {
  const micro = saisie.lignesCarriere.some((ligne) => ligne.statut === STATUT_MICRO)
    || saisie.emploi_retraite_statut === STATUT_MICRO;
  if (!micro && !saisie.micro) {
    return "";
  }
  const maladie = saisie.maladie || horsDuRsiEnJeu(saisie, paquet) ? g.liste("maladie",
    "En 2014 et 2015, votre assurance maladie", MALADIE_MICRO, saisie.maladie,
    "le plus souvent au RSI", {},
    "Le micro-entrepreneur qui ne relevait pas de la maladie du RSI, souvent "
    + "parce qu'il était aussi salarié, ou qui touchait le RSA socle, validait "
    + "son premier trimestre de 2014 et de 2015 sur un plus petit chiffre "
    + "d'affaires (circulaire RSI n° 2016/010). Sans réponse, le simulateur le "
    + "présume au RSI.") : "";
  return `<div class="grille">${g.liste("micro", "Micro-entrepreneur, vous saisissez",
    ACTIVITES_MICRO, saisie.micro, "le chiffre d'affaires, ou le revenu abattu", {},
    "Vos droits se calculent sur votre chiffre d'affaires abattu de 71 % pour la "
    + "vente, de 50 % pour les services commerciaux ou artisanaux, de 34 % pour "
    + "les recettes libérales : dites votre activité, et saisissez votre chiffre "
    + "d'affaires mensuel. Les architectes, ingénieurs-conseils, ostéopathes, "
    + "psychologues, moniteurs de ski, et qui y était affilié avant 2019, "
    + "relèvent de la Cipav.")}${maladie}</div>`;
}

/**
 * La réponse « hors du RSI » change-t-elle un résultat ? Seulement au chiffre
 * d'affaires d'une activité que la grille de la caisse distingue — la vente et
 * les services en 2014 et en 2015, le libéral en 2014
 * (`seuils_micro_hors_maladie_rsi`) —, et au seul métier du micro-entrepreneur
 * (`maladie_hors_rsi`, que `parcours` lui donne), quand une de ses périodes
 * couvre l'une de ces années : ni le revenu déjà abattu, ni l'activité
 * d'après le départ ne la lisent (action 177, étape 6, « le site à reprendre »).
 */
function horsDuRsiEnJeu(saisie, paquet) {
  const grille = paquet.seuils_micro_hors_maladie_rsi ?? {};
  const annees = Object.hasOwn(grille, saisie.micro)
    ? Object.keys(grille[saisie.micro]).map(Number) : [];
  return saisie.lignesCarriere.some((ligne, rang) => ligne.statut === STATUT_MICRO
    && annees.some((annee) => saisie.dateDe(ligne.debut).annee <= annee
      && annee <= saisie.derniereAnnee(rang)));
}

/**
 * Ce que saisit le fonctionnaire (action 138, étape 10) : sa rémunération,
 * comme avant, ou l'indice majoré de son bulletin de paie, que le modèle
 * multiplie par la valeur du point. Le menu ne paraît qu'avec une période payée
 * à l'indice, ou un choix déjà dit.
 */
function indiceFormulaire(saisie, echelle) {
  const statuts = [...saisie.lignesCarriere.map((ligne) => ligne.statut),
    saisie.emploi_retraite_statut];
  if (!statuts.some((statut) => STATUTS_A_L_INDICE.includes(statut)) && !saisie.indice) {
    return "";
  }
  return `<div class="grille">${g.liste("indice", "Fonctionnaire, vous saisissez",
    INDICES, saisie.indice, "votre rémunération, ou votre indice majoré", {},
    "Titulaire, civil ou militaire, votre traitement brut est votre indice majoré, "
    + "celui de votre bulletin de paie, multiplié par la valeur du point : "
    + `${g.nombre(100 * echelle.point, 2)} € par an pour cent points en `
    + `${echelle.annee} (décret n° 85-1148 du 24 octobre 1985, article 3). Vos primes `
    + "s'y ajoutent, à la part que vous en dites dans les options de modélisation ; "
    + "sans elle, le modèle n'en compte aucune.")}</div>`;
}

/** La carrière saisie a-t-elle une période de ce statut, ou une année de son relevé ? */
function porteLeStatut(saisie, statut) {
  return saisie.lignesCarriere.some((ligne) => ligne.statut === statut)
    || (saisie.releveActif && saisie.releve.split(/[\n,;]/)
      .some((morceau) => (morceau.split(":")[1] ?? "").trim() === statut));
}

/**
 * L'emploi de l'agent titulaire de la Banque de France (action 191) : celui des
 * catégories que le conseil général nomme ouvre le droit cinq ans plus tôt. Le
 * menu ne paraît qu'avec une période d'agent de la Banque, ou une réponse déjà
 * dite.
 */
function banqueFormulaire(saisie) {
  if (!porteLeStatut(saisie, STATUT_BANQUE) && !saisie.banque) {
    return "";
  }
  return `<div class="grille">${g.liste("banque", "Agent de la Banque de France, votre emploi",
    EMPLOIS_BANQUE, saisie.banque, "selon la liste du conseil général de la Banque", {},
    "Certains emplois, dont le conseil général de la Banque arrête la liste, ouvrent "
    + "le droit à pension cinq ans avant les autres : à 55 ans, puis à un âge relevé "
    + "par génération, 57 ans pour les agents nés de juillet 1964 à 1967, 59 ans "
    + "pour ceux nés depuis 1975. La décote s'y annule cinq ans plus tôt aussi "
    + "(règlement annexé au décret n° 2007-262 du 27 février 2007, articles 26, 32, "
    + "70 et 72). Le simulateur vous croit : il ne connaît pas cette liste. Le "
    + "personnel de direction du 4e au 7e degré né avant 1956 a une limite d'âge "
    + "plus haute que les autres agents, jusqu'à 65 ans, sans que sa décote change "
    + "(statut du personnel, article 241 ; niveaux 5 et 6, puis 7 et 8, depuis 2019).")}</div>`;
}

/**
 * Les années de services actifs et insalubres de l'agent des industries
 * électriques et gazières (action 193) : son employeur classe les emplois, et la
 * saisie ne connaît que son statut. Les deux champs ne paraissent qu'avec une
 * période de ce statut, ou une réponse déjà dite.
 */
function iegFormulaire(saisie, paquet) {
  const { services_actifs_ieg: actifs, services_insalubres_ieg: insalubres } = saisie;
  if (!porteLeStatut(saisie, STATUT_IEG) && actifs === null && insalubres === null) {
    return "";
  }
  const { valeur: presumes } = paquet.presomptions.services_actifs_des_ieg;
  const annees = (nom, libelle, valeur, aide, bulle) => g.champ(nom, libelle,
    valeur === null ? "" : String(valeur), aide, "number",
    { min: "0", max: String(SERVICES_CLASSES_MAXIMUM), step: "any" }, bulle);
  return `<div class="grille">${annees("services_actifs_ieg",
    "Électricien ou gazier, vos années de services actifs, à 100 %", actifs,
    `0 pour un emploi de bureau ; vide, le calcul en compte ${presumes} au plus`,
    "Votre employeur classe les emplois, chacun à un taux : deux ans dans un emploi actif "
    + "à 50 % en font un. Votre caisse, la CNIEG, en fait le total. Trois à cinq ans avancent "
    + `votre départ d'un an ; quinze à ${presumes}, de cinq ans : le compte monte de 2017 à `
    + "2022. Le calcul prend ces années pour les premières de votre emploi. Embauché avant "
    + "2009, chacune ajoute aussi deux mois à votre durée. N'y mettez pas votre service "
    + "militaire, que le calcul compte déjà (statut national, annexe 3, articles 2, 3, 16 "
    + "et 45).")}${annees(
    "services_insalubres_ieg",
    "Électricien ou gazier, vos années de services insalubres, à 100 %", insalubres,
    "vide, aucune",
    "Dix ans avancent votre départ de cinq ans. Embauché avant 2009, chacune ajoute quatre "
    + "mois à votre durée. Ne les comptez pas aussi parmi vos services actifs.")}</div>`;
}

/**
 * L'option du conjoint collaborateur d'un artisan ou d'un commerçant (action
 * 138, étape 18) : le forfait, à défaut de choix, ou une part du revenu du chef
 * d'entreprise, que ses périodes portent alors. Le menu ne paraît qu'avec une
 * période de conjoint collaborateur, ou une option déjà dite.
 */
function collaborateurFormulaire(saisie) {
  const collaborateur = saisie.lignesCarriere
    .some((ligne) => CONJOINTS_COLLABORATEURS.has(ligne.statut))
    || CONJOINTS_COLLABORATEURS.has(saisie.emploi_retraite_statut);
  if (!collaborateur && !saisie.collaborateur) {
    return "";
  }
  return `<div class="grille">${g.liste("collaborateur",
    "Conjoint collaborateur, vous cotisez sur", ASSIETTES_COLLABORATEUR,
    saisie.collaborateur, "le revenu de vos périodes est celui du chef", {},
    "Conjoint collaborateur d'un artisan ou d'un commerçant, vous cotisez à votre "
    + "choix sur un forfait, le tiers du plafond de la sécurité sociale, ou sur "
    + "33,33 % ou 50 % du revenu du chef d'entreprise, partagé ou non avec lui ; "
    + "sur le forfait si vous n'avez rien choisi (articles D. 633-19-2 et R. 662-1 "
    + "du code de la sécurité sociale). Le revenu de vos périodes est celui du "
    + "chef ; au forfait, il ne compte pas. Affilié d'office depuis le "
    + "1<sup>er</sup> juillet 2007, vous ne releviez avant que d'une assurance "
    + "volontaire : au forfait, le simulateur la tient pour non souscrite, et à "
    + "l'option, pour souscrite sur la même part. Un relevé, qui porte votre "
    + "assiette de chaque année, n'en dépend pas.")}</div>`;
}

/**
 * La réversion que le régime des non-salariés agricoles sert à l'assuré, veuf
 * d'un de ses assurés (action 138, étape 8) : le mois où elle commence et son
 * montant brut de ce mois, que la pension majorée de référence lit (D. 732-110,
 * II, 2° ; D. 732-112 ; D. 732-114). Les deux champs ne paraissent qu'avec une
 * période de chef ou de collaborateur agricole, aux métiers ou au relevé, ou
 * une réversion déjà dite.
 */
function reversionAgricoleFormulaire(saisie) {
  const agricole = (statut) => Object.hasOwn(AFFILIATIONS_AGRICOLES, statut);
  const offerte = saisie.lignesCarriere.some((ligne) => agricole(ligne.statut))
    || (saisie.releveActif && saisie.releve.split(/[\n,;]/)
      .some((morceau) => agricole((morceau.split(":")[1] ?? "").trim())))
    || Boolean(saisie.reversion_agricole) || saisie.reversion_agricole_mensuel !== null;
  if (!offerte) {
    return "";
  }
  return `<div class="grille">${g.champ("reversion_agricole",
    "Réversion de la MSA, depuis", saisie.reversion_agricole,
    "facultatif : « 2010-03 », celle d'un conjoint non salarié agricole", "text",
    { autocomplete: "off", spellcheck: "false" },
    "Veuve ou veuf d'un exploitant ou d'un autre non-salarié agricole, vous recevez de "
    + "la MSA une pension de réversion (articles L. 732-41 à L. 732-46 du code "
    + "rural) : dites le mois où elle a commencé, et son montant brut de ce mois, tel "
    + "que la MSA l'a notifié, zéro si vos ressources l'absorbent ; un montant en "
    + "francs, d'avant 2002, se divise par 6,55957. De 2009 à 2021, elle portait "
    + "toutes vos périodes au montant du chef d'exploitation dans la pension majorée "
    + "de référence (article D. 732-110) ; elle s'en retranche, et compte sous son "
    + "plafond (articles D. 732-112 et D. 732-114). Sans réversion déclarée, le "
    + "simulateur n'en retranche aucune, et ne sert de 2009 à 2021 le montant du chef "
    + "qu'à vos années de chef, et à celles de conjoint collaborateur de 1999 à 2008.")
  }${g.champ("reversion_agricole_mensuel", "Son montant au début",
    saisie.reversion_agricole_mensuel === null
      ? "" : nombreBrut(saisie.reversion_agricole_mensuel),
    "en euros bruts par mois ; 0 si vos ressources l'absorbent", "number",
    { min: "0", step: "0.01" })}</div>`;
}

function metiersFormulaire(saisie, affiliations, echelle) {
  // Le menu des statuts de chaque ligne est daté de l'entrée dans cette
  // période : un statut que le droit ferme avant cette date y est grisé.
  const lignes = [ligneMetier(
    1,
    g.champDate("debut", "Début d'activité", saisie.jourDe(saisie.debut),
      "le premier mois cotisé",
      saisie.calculDe(saisie.debut),
      // Le calendrier s'ouvre jusqu'au départ le plus tardif : qui a commencé
      // hors de France entre en France à tout âge, et la saisie refuse le
      // début tardif d'une carrière toute française.
      {
        min: saisie.jourDe(AGE_DEBUT_MINIMAL),
        max: saisie.jourDe(AGE_LIQUIDATION_MAXIMAL),
        data_age_min: String(AGE_DEBUT_MINIMAL),
        data_age_max: String(AGE_LIQUIDATION_MAXIMAL),
      },
      "L'année d'entrée n'est complète que si l'on entre en janvier : elle est "
      + "portée au compte au prorata de ses mois, comme celle du départ. Une "
      + "carrière commencée hors de France se déclare plus bas, dans « Carrière "
      + "hors de France » : votre premier emploi en France peut alors venir après "
      + "quarante ans.")
    + g.liste("statut", "Statut d'affiliation",
      optionsStatuts(affiliations, saisie.dateDe(saisie.debut)),
      saisie.statut,
      "proposé aux seules dates où son régime recrutait", {},
      g.GLOSSAIRE["statut d'affiliation"])
    + (saisie.parPension
      ? "" : champRevenu("salaire", saisie, echelle, nombreBrut(saisie.salaire),
        false, "", saisie.statut)),
  )];

  const periodes = [saisie, ...saisie.metiers].map(({ statut, debut }) => [
    statut, saisie.dateDe(debut)]);
  saisie.metiers.forEach((metier, index) => {
    const rang = index + 2;
    lignes.push(ligneMetier(rang, champsMetier(
      rang, saisie.jourDe(metier.debut), saisie.calculDe(metier.debut),
      metier.statut, nombreBrut(metier.salaire),
      optionsStatuts(affiliations, saisie.dateDe(metier.debut), true, periodes),
      saisie, echelle, metier.cumul,
      metier.fin === null ? "" : saisie.jourDe(metier.fin),
      metier.fin === null ? "" : saisie.calculDe(metier.fin),
    ), false, metier.sans_emploi, metier.cumul));
  });

  // La ligne vide : elle n'existe que tant qu'il reste de la place, et son
  // statut n'est pas présélectionné — un statut choisi par défaut ferait naître
  // un métier que personne n'a demandé.
  const rang = saisie.metiers.length + 2;
  if (rang <= METIERS_MAXIMUM) {
    lignes.push(ligneMetier(
      rang,
      champsMetier(rang, "", "", "", "", optionsStatuts(affiliations, null, true),
        saisie, echelle),
      true,
    ));
  }

  return `<div class="metiers">${lignes.join("")}</div>`;
}

/**
 * Les trois champs d'un métier qui suit le premier.
 *
 * Le changement se date au mois comme le reste, depuis que le calendrier a
 * remplacé les âges : il n'en coûte pas un champ de plus, et une carrière qui
 * change de régime en cours d'année se décrit telle qu'elle a eu lieu.
 */
function champsMetier(rang, debut, calcul, statut, salaire, statuts, saisie, echelle,
  cumul = false, fin = "", calculFin = "") {
  // Une période sans emploi n'a que deux champs : elle ne paie aucun revenu, et
  // celui d'avant lui sert de référence là où le droit lui ouvre des points. Le
  // champ disparaît donc plutôt que de demander un nombre dont rien ne serait
  // fait.
  const revenu = CODES_SANS_EMPLOI.has(statut) || saisie.parPension
    ? ""
    : champRevenu(`metier${rang}_salaire`, saisie, echelle, salaire, true, "", statut);
  // UNE ACTIVITÉ PEUT S'AJOUTER À CELLE EN COURS au lieu de la remplacer.
  // C'est la personne qui le dit, par un menu dont la réponse par défaut est
  // celle d'avant ; la date de fin ne sert qu'à l'activité ajoutée.
  const ajout = CODES_SANS_EMPLOI.has(statut) || saisie.parPension
    ? ""
    : g.liste(`metier${rang}_cumul`, "Cette activité",
      [["", "remplace la précédente"], [CUMUL, "s'ajoute à celle en cours"]],
      cumul ? CUMUL : "",
      "deux activités à la fois : la seconde s'ajoute")
      + g.champDate(`metier${rang}_fin`, "Fin, si elle s'ajoute", fin,
        "vide : jusqu'au départ", calculFin,
        {
          min: saisie.jourDe(AGE_DEBUT_MINIMAL),
          max: saisie.jourDe(AGE_LIQUIDATION_MAXIMAL),
          data_age_min: String(AGE_DEBUT_MINIMAL),
          data_age_max: String(AGE_LIQUIDATION_MAXIMAL),
        });
  return g.champDate(`metier${rang}_debut`, "Début de cette période", debut,
    "le mois où elle commence", calcul,
    {
      min: saisie.jourDe(AGE_DEBUT_MINIMAL),
      max: saisie.jourDe(AGE_LIQUIDATION_MAXIMAL),
      data_age_min: String(AGE_DEBUT_MINIMAL),
      data_age_max: String(AGE_LIQUIDATION_MAXIMAL),
    })
    + g.liste(`metier${rang}_statut`, "Métier, ou période sans emploi",
      [["", "— aucun —"], ...statuts], statut)
    + revenu
    + ajout;
}

/**
 * Une période : un `<fieldset>`, et son rang en `<legend>`.
 *
 * « Revenu d'activité brut mensuel » et « Métier, ou période sans emploi »
 * sont les mêmes
 * libellés dans chaque bloc ; seul le rang les distingue. Un intertitre
 * ordinaire le montrerait à l'œil sans le dire à personne d'autre : la légende
 * d'un groupe, elle, est énoncée avec chacun des champs qu'elle couvre.
 *
 * La ligne VIDE, elle, est repliée : trois champs offerts à qui n'en veut pas
 * occupaient un tiers du formulaire pour la plupart des carrières, qui n'ont
 * qu'un métier. Il n'en reste que la demande — « Ajouter une période » —, et
 * les champs ne paraissent que si on la suit. Un `<details>` plutôt qu'un
 * `<fieldset>` : c'est le résumé qui nomme le groupe, et le nommer deux fois
 * ferait lire deux titres pour une ligne qui n'existe pas encore.
 *
 * Ce qui s'ajoute se retire : chaque période après la première porte
 * « Retirer cette période », que le script de la page suit par
 * `requeteSansPeriode`. La première porte la carrière, et ne se retire pas.
 */
function ligneMetier(rang, champs, vide = false, sansEmploi = false, cumul = false) {
  const rangs = majuscule(RANGS_METIER[rang - 1]);
  if (vide) {
    return '<details class="metier facultatif">'
      + g.sommaire("Ajouter une période — un métier, une interruption")
      + `<div class="grille">${champs}</div></details>`;
  }
  const titre = sansEmploi ? `${rangs} période, sans emploi`
    : cumul ? `${rangs} métier, en plus` : `${rangs} métier`;
  const retrait = rang > 1
    ? `<p class="retrait"><button type="button" class="second retirer" data-rang="${rang}">`
      + "Retirer cette période</button></p>"
    : "";
  return `<fieldset class="metier"><legend class="rang">${echapper(titre)}</legend>`
    + `<div class="grille">${champs}</div>${retrait}</fieldset>`;
}

/**
 * Le formulaire sans l'une de ses périodes : ses champs ôtés, et ceux des
 * périodes qui la suivaient remontés d'un rang — la troisième devient la
 * deuxième. Le script de la page l'appelle au clic sur « Retirer cette
 * période », avec les champs du formulaire, et suit l'adresse rendue.
 *
 * `formulaire` est une requête décodée, `{ clé: valeur }`, et rien ne s'y lit :
 * c'est souvent la ligne fautive qu'on retire, et le refus de ce qui reste se
 * dira au rendu. La première période, qui porte la carrière, n'a pas de
 * `metier1_…` : la retirer ne retire rien.
 */
export function requeteSansPeriode(formulaire, rang) {
  if (rang < 2) {
    return { ...formulaire };
  }
  const reste = {};
  for (const [cle, valeur] of Object.entries(formulaire)) {
    const champ = /^metier(\d+)_(.+)$/.exec(cle);
    const sien = champ ? Number(champ[1]) : 0;
    if (sien !== rang) {
      reste[sien > rang ? `metier${sien - 1}_${champ[2]}` : cle] = valeur;
    }
  }
  return reste;
}

function majuscule(texte) {
  return texte.charAt(0).toUpperCase() + texte.slice(1);
}

/**
 * La suite des métiers, en une phrase — et la convention qui la borne. Muet
 * pour une carrière d'un seul métier : il n'y a rien à récapituler, le
 * formulaire juste au-dessus le dit déjà.
 */
function resumeParcours(contexte, saisie, controle = []) {
  if (saisie.releveActif) {
    return resumeReleve(contexte, saisie, controle);
  }
  const lignes = saisie.lignesCarriere;
  if (lignes.length < 2) {
    return "";
  }
  // Le parcours est calculé pour ses refus : un revenu hors bornes doit être
  // signalé ici comme il l'est ailleurs, avant que la page ne le résume.
  saisie.parcours(contexte.echelle(saisie));
  const affiliations = contexte.simulateur().affiliations;
  // Une activité ajoutée s'arrête à sa date de fin ; une activité principale,
  // là où commence la principale suivante.
  const terme = (rang, ligne) => {
    if (ligne.cumul) {
      return ligne.fin === null ? saisie.liquidation : ligne.fin;
    }
    const suivante = lignes.slice(rang + 1).find((autre) => !autre.cumul);
    return suivante ? suivante.debut : saisie.liquidation;
  };
  const etapes = lignes.map((ligne, rang) => (
    (ligne.sans_emploi
      ? LIBELLES_SANS_EMPLOI[ligne.statut]
      : echapper(affiliations.libelle(ligne.statut)))
    + ` de ${age(ligne.debut)} à ${age(terme(rang, ligne))}`
  ));
  // Une activité ajoutée ne SUIT pas la précédente : elle l'accompagne.
  const phrase = etapes[0] + etapes.slice(1).map(
    (etape, index) => (lignes[index + 1].cumul ? ", et en même temps " : ", puis ") + etape,
  ).join("");
  const ajoutees = lignes.some((ligne) => ligne.cumul)
    ? " Une activité ajoutée a sa propre ligne et cotise à son propre "
      + "régime ; la durée d'assurance ne compte jamais plus de quatre "
      + "trimestres par année, toutes activités confondues."
    : "";
  const principales = lignes.filter((ligne) => !ligne.cumul);
  const changement = principales.some((ligne, rang) => rang > 0 && !ligne.sans_emploi
    && !principales[rang - 1].sans_emploi)
    ? " L'année d'un changement de métier se partage au mois : chacun y garde son revenu, "
      + "ses trimestres et son régime."
    : "";
  const interruption = lignes.some((ligne) => ligne.sans_emploi)
    ? " L'année où une période sans emploi commence ou finit revient entière à ce qui en "
      + "occupe le plus de mois, avec le revenu que les autres ont payé."
    : "";
  return `<p class="discret">Carrière en ${lignes.length} périodes : `
    + phrase + "." + changement + interruption + ajoutees + "</p>";
}

/**
 * Ce que le relevé a remplacé, et ce qu'il n'a pas remplacé.
 *
 * La phrase importe plus que le décompte : les champs du formulaire restent
 * affichés au-dessus, avec le statut et le revenu qu'ils portaient, et rien ne
 * dirait qu'ils n'ont pas servi. La lecture du relevé se termine donc par ce
 * que la saisie ne garde pas — le mois d'entrée dans la vie active, que seul le
 * relevé d'info-retraite date —, parce que c'est la seule approximation que ce
 * chemin conserve. Puis par ce que le site
 * y ajoute : les années qui séparent le relevé du départ
 * (`Contexte.releveProlonge`), et comment les dire sans emploi. Enfin, quand
 * `controle` en trouve, les années qui retiennent moins de trimestres que leur
 * revenu n'en valide, et le renvoi au dépliant qui les montre.
 */
function resumeReleve(contexte, saisie, controle = []) {
  const releve = saisie.releveAnalyse(
    Object.keys(contexte.paquet.periodes_non_travaillees ?? {}),
  );
  const affiliations = contexte.simulateur().affiliations;
  const statutsLus = [...new Set(releve.map((ligne) => ligne.affiliation))];
  const cotisees = releve.filter((ligne) => ligne.type_periode === "emploi");
  const libelles = statutsLus
    .map((code) => echapper(affiliations.libelle(code))).join(", ");
  const annees = releve.map((ligne) => ligne.annee);
  return '<p class="discret">Carrière <strong>lue sur un relevé</strong> : '
    + `${releve.length} années de ${Math.min(...annees)} à `
    + `${Math.max(...annees)}, dont ${cotisees.length} cotisées, sous `
    + `${statutsLus.length} statut${statutsLus.length > 1 ? "s" : ""} — `
    + `${libelles}. Les métiers, le profil de carrière et le niveau de revenu `
    + "du formulaire n'ont pas servi : aucun revenu n'est reconstitué, ils "
    + "sont lus un par un. Une ligne vaut une année civile entière, sauf "
    + "celle du départ, que la date de liquidation tronque : la ligne ne dit "
    + "que l'année, et l'année d'entrée dans la vie active reste "
    + `donc comptée pour une année pleine.${suiteDuReleve(contexte, saisie, releve)}`
    + `${sousValidees(controle)}</p>${entreesSupposees(saisie, affiliations)}`;
}

/** Ce que le calcul suppose du mois d'entrée que la page demande et n'a pas encore. */
function entreesSupposees(saisie, affiliations) {
  return (entreesATrancher(saisie, affiliations) ?? [])
    .filter(([code, annee]) => saisie.moisDEntreeDit(code, annee) === null)
    .map(([code, annee, fermeture]) => '<div class="note"><strong>En quel mois de '
      + `${annee} êtes-vous entré ?</strong> « ${echapper(affiliations.libelle(code))} » `
      + `ne recrute plus depuis ${formaterBorne(fermeture)}. Faute du mois, le calcul vous `
      + `suppose entré avant ${formaterBorne(fermeture)}, donc à l'ancien régime. `
      + "Choisissez-le sous votre relevé, dans le formulaire.</div>")
    .join("");
}

/**
 * Le renvoi au contrôle du relevé (`releveControle`), quand des années y
 * retiennent moins de trimestres que leur revenu n'en valide : ce qu'il faut
 * voir sans avoir à ouvrir le dépliant.
 */
function sousValidees(controle) {
  const moins = controle.filter((annee) => annee.valides > annee.retenus).length;
  if (moins === 0) {
    return "";
  }
  return ` Sur votre relevé, ${moins > 1 ? `${moins} années` : "une année"} `
    + `${moins > 1 ? "retiennent" : "retient"} moins de trimestres que `
    + `${moins > 1 ? "leur" : "son"} revenu n'en valide : `
    + `<a href="${g.route("/simuler", "releve-controle")}" data-vers="releve-controle">voyez `
    + `${moins > 1 ? "lesquelles" : "laquelle"}</a>.`;
}

/**
 * Le relevé contrôlé à son revenu (action 138, étape 10) : ses années de
 * salarié du régime général ou des salariés agricoles, chacune contre les
 * trimestres que son revenu valide au seuil de l'année (`controleDuReleve`,
 * contexte.js) — celles qui diffèrent, en un tableau, puis ce qu'il faut en
 * dire. Moins de trimestres que le revenu n'en valide : la ligne est à
 * vérifier, sur le relevé puis auprès de la caisse ; plus : le relevé y compte
 * d'ordinaire des périodes validées sans revenu. Le calcul garde les
 * trimestres du relevé. Rien quand la saisie n'est pas un relevé, ou
 * qu'aucune de ses années ne se contrôle.
 */
function releveControle(controle) {
  if (controle.length === 0) {
    return "";
  }
  const trimestres = (nombre) => `${nombre}${" "}trimestre${nombre > 1 ? "s" : ""}`;
  const enLesAnnees = (lignes) => {
    const annees = lignes.map((ligne) => ligne.annee);
    return annees.length < 2 ? `En ${annees[0]}`
      : `En ${annees.slice(0, -1).join(", ")} et ${annees[annees.length - 1]}`;
  };
  const nombre = controle.length;
  const chapeau = `<p>Sur votre relevé, ${nombre > 1 ? `${nombre} années` : "une année"} `
    + `${nombre > 1 ? "se contrôlent" : "se contrôle"} ainsi : `
    + `${nombre > 1 ? "celles" : "celle"} de salarié du régime général ou des salariés `
    + "agricoles dont il porte les trimestres. Chacune en valide autant que son "
    + `revenu atteint de fois le seuil de son année, quatre au plus.${g.bulle(
      "Ce que le contrôle regarde",
      "L'article R. 351-9 du code de la sécurité sociale compte un trimestre par "
      + "tranche de revenu égale à 150 heures du SMIC du 1er janvier depuis 2014, "
      + "200 heures de 1972 à 2013, et, de 1949 à 1971, le trimestre de "
      + "l'allocation aux vieux travailleurs salariés ; ses rédactions antérieures, "
      + "18 F de 1946 à 1948, et avant 1946 la retenue des assurances sociales, "
      + "sans montant. Le contrôle laisse "
      + "de côté la fonction publique et les régimes spéciaux, qui comptent leurs "
      + "services au temps, et les indépendants, qui valident aussi par leur "
      + "assiette minimale et les cotisations qu'ils ont payées.",
    )}</p>`;
  const ecarts = controle.filter((annee) => annee.valides !== annee.retenus);
  if (ecarts.length === 0) {
    return g.depliant("Votre relevé, contrôlé", `${chapeau}
<p>Chacune valide à son revenu autant de trimestres que le relevé en retient.</p>`,
    "releve-controle");
  }
  const seuil = (montant) => (montant === null || !Number.isFinite(montant) ? "—"
    : g.eurosCentimes(montant));
  const tableau = g.tableau(
    ["Année", "Revenu du relevé", "Seuil d'un trimestre", "Le revenu valide",
      "Le relevé retient"],
    ecarts.map((annee) => [String(annee.annee), g.eurosCentimes(annee.revenu),
      seuil(annee.seuil), trimestres(annee.valides), trimestres(annee.retenus)]),
    ["", "nombre", "nombre", "nombre", "nombre"],
    "Les années où le relevé et son revenu ne s'accordent pas", true);
  const moins = ecarts.filter((annee) => annee.valides > annee.retenus);
  const plus = ecarts.filter((annee) => annee.valides < annee.retenus);
  const manque = moins.reduce((somme, annee) => somme + annee.valides - annee.retenus, 0);
  const phrases = [];
  if (moins.length > 0) {
    phrases.push(`<p>${enLesAnnees(moins)}, votre relevé retient moins de trimestres que `
      + `votre revenu n'en valide : ${trimestres(manque)} de moins`
      + `${moins.length > 1 ? " en tout" : ""}. Vérifiez `
      + `${moins.length > 1 ? "ces lignes" : "cette ligne"} sur le relevé lui-même, `
      + "qu'une lecture ou une saisie a pu mal recopier ; s'il les porte ainsi, "
      + "demandez à votre caisse de le corriger, bulletins de paie à l'appui. Le "
      + "calcul de cette page retient les trimestres du relevé : ce sont eux que la "
      + "caisse liquide, tant qu'elle ne l'a pas corrigé.</p>");
  }
  if (plus.length > 0) {
    phrases.push(`<p>${enLesAnnees(plus)}, votre relevé retient plus de trimestres que `
      + "votre revenu n'en valide : le plus souvent des trimestres validés sans "
      + "revenu — chômage indemnisé, maladie, maternité, service national —, qu'il "
      + "compte avec l'emploi de l'année.</p>");
  }
  return g.depliant("Votre relevé, contrôlé", `${chapeau}
${tableau}
${phrases.join("\n")}`, "releve-controle");
}

/**
 * Les années que le site ajoute après le relevé, jusqu'au départ, en une ou
 * deux phrases : la convention, puis comment les dire sans emploi — ou combien
 * le sont déjà. Rien pour un relevé qui atteint le départ, ni pour qui est
 * déjà parti.
 */
function suiteDuReleve(contexte, saisie, releve) {
  const ajoutees = contexte.releveProlonge(saisie).slice(releve.length);
  if (ajoutees.length === 0) return "";
  const annees = [...new Set(ajoutees.map((ligne) => ligne.annee))];
  const premiere = annees[0];
  const derniere = annees[annees.length - 1];
  const sansEmploi = new Set(ajoutees.filter((ligne) => ligne.type_periode !== "emploi")
    .map((ligne) => ligne.annee)).size;
  const quand = premiere === derniere ? `en ${premiere}` : `de ${premiere} à ${derniere}`;
  const apres = ` Après ${Math.max(...releve.map((ligne) => ligne.annee))}, `;
  if (sansEmploi === annees.length) {
    return `${apres}vous restez sans emploi ${quand}, comme vous le déclarez.`;
  }
  const suite = `${apres}votre dernière année se poursuit ${quand} : même statut, et `
    + "un revenu qui suit le salaire moyen, comme l'estimation officielle prolonge "
    + "vos revenus jusqu'au départ.";
  if (sansEmploi > 0) {
    return `${suite} ${sansEmploi} de ces années ${sansEmploi > 1 ? "restent" : "reste"} `
      + "sans emploi, comme vous le déclarez.";
  }
  return `${suite} Si vous ne travaillez plus, déclarez `
    + `${annees.length > 1 ? "ces années" : "cette année"} dans « Interruptions » : `
    + `<code>${premiere}:${derniere}:sans_activite</code>.`;
}

/**
 * À quelle date se rapportent les montants affichés, et en quels euros.
 *
 * C'est la première question que pose un lecteur devant les quatre barres :
 * « ce nombre, c'est celui de quand ? ». Deux conventions y répondent, dont
 * aucune ne va de soi. Le moteur ne calcule qu'une pension AU MOMENT DE LA
 * LIQUIDATION — il n'existe aucune phase postérieure qu'il revaloriserait —,
 * et il l'exprime en euros constants. Autrement dit : jamais la pension
 * d'aujourd'hui d'un retraité, toujours celle de son premier mois de retraite ;
 * et jamais le montant nominal que porte un relevé bancaire, toujours son
 * pouvoir d'achat ramené à une année de référence.
 *
 * Les deux conventions se disent différemment selon que le départ est passé ou
 * à venir, parce que ce qu'elles écartent n'est pas le même : pour un actif,
 * les revalorisations à venir de sa pension ; pour un retraité, celles qu'il a
 * déjà reçues. La seconde n'a plus qu'un chiffre à expliquer : la page
 * n'affiche que le pouvoir d'achat de l'année de référence, jamais la somme
 * nominale du mois du départ, et ce paragraphe dit d'où il vient.
 */
function lectureDesMontants(comparaison, saisie) {
  const carriere = comparaison.carriere;
  const annee = carriere.anneeLiquidation;
  const date = echapper(String(carriere.dateLiquidation));
  const courante = comparaison.parametres.annee_courante;

  let quand;
  if (annee > courante) {
    quand = "Vous n'êtes pas encore à la retraite : ces montants sont ceux de "
      + "votre <strong>première pension</strong>, celle du mois où vous "
      + `partiriez — ${date} —, et non d'une pension que vous toucheriez `
      + "aujourd'hui.";
  } else if (annee < courante) {
    quand = "Vous êtes déjà à la retraite : ces montants sont ceux de votre "
      + `pension <strong>d'aujourd'hui</strong>, celle de ${courante}, et `
      + `non de votre premier mois de retraite — ${date}. Depuis, chaque `
      + "régime l'a revalorisée à sa façon : la retraite de base par les "
      + "coefficients que la loi fixe chaque année, la complémentaire par "
      + "la valeur de son point. Ni l'une ni l'autre n'a suivi exactement "
      + "les prix, et le détail, régime par régime, est plus bas.";
  } else {
    quand = "Vous liquidez cette année : ces montants sont ceux de votre "
      + `<strong>première pension</strong>, celle ${deMois(date)}. Le simulateur `
      + "s'arrête là et ne suit pas les revalorisations des années "
      + "suivantes.";
  }

  // Le système 4 a SA date quand l'âge légal de la proposition reporte le
  // départ : son premier mois n'est pas celui des trois autres.
  if (comparaison.departReporte) {
    const reportee = comparaison.carriere_liberal;
    quand += " Sauf celui du système 4 : la proposition fixe l'âge légal à "
      + `${age(comparaison.parametres.age_legal_liberal)}, et son montant `
      + "est celui de sa première pension, en "
      + `${echapper(String(reportee.dateLiquidation))}, ramenée au même pouvoir `
      + "d'achat que les autres.";
  }

  let unites;
  if (annee < courante) {
    unites = saisie.euros === courante
      ? `Ils sont donnés en euros de ${courante}, ceux de cette année : `
        + "rien n'est converti."
      : `Ils sont donnés en euros de ${saisie.euros} : la somme versée en `
        + `${courante} est ramenée au pouvoir d'achat de ${saisie.euros}.`;
  } else if (annee > saisie.euros) {
    unites = `Ils sont donnés en euros de ${saisie.euros}, et dans cette unité `
      + `seulement : la somme telle qu'elle serait versée en ${annee}, `
      + "l'inflation d'ici là comprise, est ramenée au pouvoir d'achat de "
      + `${saisie.euros} — plus petite, sans rien acheter de moins. C'est ce `
      + "pouvoir d'achat, et non le nombre qui sera inscrit sur le virement, "
      + "qui dit ce que vaut la pension : le nombre nominal n'est pas "
      + "affiché.";
  } else if (annee < saisie.euros) {
    unites = `Ils sont donnés en euros de ${saisie.euros}, et dans cette unité `
      + `seulement : la somme telle qu'elle a été versée en ${annee}, en `
      + "euros de l'époque, est ramenée au pouvoir d'achat de "
      + `${saisie.euros}, le seul qui se compare aux prix que vous `
      + "connaissez ; le montant de l'époque n'est pas affiché.";
  } else {
    unites = `Le départ tombe sur ${saisie.euros}, l'année de référence : les `
      + "euros du départ et ceux dans lesquels la page compte sont les mêmes, "
      + "et il n'y a rien à convertir.";
  }

  // La clé de lecture SUIT LE MODE, sous peine de démentir les chiffres
  // qu'elle explique : elle a dit « montants bruts, avant CSG » au-dessus de
  // montants nets, et « un brut sur un brut, donc plus bas qu'un taux calculé
  // sur des nets » au-dessus d'un taux calculé, précisément, sur des nets.
  const prelevements = saisie.enNet
    ? "Montants <strong>nets</strong> avant impôt, arrondis à l'euro, comme "
      + "« Mon estimation retraite » les donne : après la CSG, la CRDS et la "
      + "Casa au taux que fixe le revenu fiscal de votre foyer, présumé fait "
      + "de vos seules pensions si vous ne le dites pas, après la cotisation "
      + "maladie de 1 % des retraites complémentaires quand ce taux la prélève, "
      + "et avant impôt sur le revenu, comme le revenu d'activité saisi plus "
      + "haut. Le détail du calcul les donne au "
      + "centime. Le <strong>taux de remplacement</strong> "
      + "rapporte la pension annuelle au dernier revenu d'activité ramené à "
      + "l'année pleine — un net sur un net, donc plus haut qu'un taux calculé "
      + "sur des bruts."
    : "Montants <strong>bruts</strong>, arrondis à l'euro : avant CSG, CRDS et "
      + "impôt, comme le revenu d'activité saisi plus haut. Le détail du calcul "
      + "les donne au centime, comme la caisse les verse. Le "
      + "<strong>taux de remplacement</strong> rapporte la "
      + "pension annuelle au dernier revenu d'activité ramené à l'année "
      + "pleine — un brut sur un brut, donc plus bas qu'un taux calculé sur "
      + "des nets.";

  const compare = annee < courante
    ? "Ce que compare cette page, ce sont quatre façons de CALCULER votre "
      + "pension, chacune revalorisée depuis votre départ selon sa propre "
      + "règle : le droit pour le système actuel, la règle du compte pour les "
      + "trois autres."
    : "Ce que compare cette page, ce sont quatre façons de CALCULER une "
      + "pension de départ, pas quatre façons de la revaloriser ensuite.";
  return g.bulle(
    "De quand sont ces chiffres, et en quels euros",
    `${quand} ${unites} ${compare} ${prelevements}`,
  );
}

/**
 * Le cumul versé par chaque scénario, du départ à 105 ans.
 *
 * Les quatre barres du haut donnent la pension d'UN mois — le premier. Elles ne
 * disent donc rien de ce qu'une retraite finit par verser, ni de ce que la
 * durée y change. Or c'est là que la mécanique notionnelle se joue : la pension
 * vaut le capital divisé par l'espérance de vie, si bien que vivre au-delà de
 * cette moyenne, c'est toucher plus que ce que la carrière a financé, et mourir
 * avant, moins. Un graphique arrêté à l'espérance de vie cacherait exactement
 * cela ; celui-ci va jusqu'à 105 ans.
 *
 * Ce que le cumul suppose, et que la page dit : la pension garde son pouvoir
 * d'achat après le départ. Le moteur ne simule aucune revalorisation
 * postérieure à la liquidation — additionner en euros constants est la
 * convention la plus neutre dont on dispose, ce n'est pas une prévision.
 */
function corpsTrajectoire(contexte, comparaison, saisie) {
  const carriere = comparaison.carriere;
  const depart = carriere.age_liquidation || 0.0;
  if (!(depart > 0 && depart < AGE_MAXIMUM_TRAJECTOIRE)) return "";

  const annuel = {};
  for (const [cle] of TRAJECTOIRE) {
    annuel[cle] = comparaison.enEurosConstants(comparaison[cle].pension_annuelle, cle);
  }
  if (Math.max(...Object.values(annuel)) <= 0) return "";
  // Chaque courbe part de SON départ : celui de la proposition peut être
  // reporté à son âge légal, et elle ne verse rien avant.
  const departs = {};
  for (const [cle] of TRAJECTOIRE) {
    departs[cle] = comparaison.carriereDe(cle).age_liquidation || 0.0;
  }

  const ages = [];
  for (let a = Math.floor(depart); a <= AGE_MAXIMUM_TRAJECTOIRE; a += 1) ages.push(a);
  const titres = new Map(titresScenarios(saisie));
  const series = TRAJECTOIRE.map(([cle, couleur]) => new g.Serie(
    titres.get(cle),
    // En milliers : l'axe monterait sinon à sept chiffres, illisibles dans la
    // marge d'un graphique qui doit tenir sur un téléphone.
    // Rien avant le départ : pour une liquidation en cours d'année,
    // « max(0, âge - départ) » faisait partir la courbe de l'âge entier
    // précédent, soit jusqu'à onze mois de pension qui n'ont pas été versés.
    // La courbe commence maintenant au premier âge atteint.
    ages.map((age) => (age < departs[cle]
      ? null : annuel[cle] * (age - departs[cle]) / 1000)),
    `var(${couleur})`,
  ));
  const etiquettes = TRAJECTOIRE.map(([, , chiffre]) => chiffre);

  const conversion = comparaison.notionnel_retroactif.conversion;
  const esperance = conversion.esperance_residuelle;
  const ageEsperance = depart + esperance;
  const survie = courbeDeSurvie(contexte, carriere, conversion.table,
    comparaison.parametres);
  const vivants = (age) => g.pourcentage(partVivante(survie, age - depart), false, 0);

  // Le système 2 passe au-dessus du système 1 pour qui a beaucoup cotisé sans
  // que le droit en vigueur le lui rende — un libéral à quatre fois le salaire
  // moyen, par exemple. La phrase disait « l'écart se creuse » en affichant
  // « -45 575 € par an » : un signe moins au milieu d'un texte qui affirmait le
  // contraire.
  const ecart = annuel.actuel - annuel.notionnel_retroactif;
  const phraseEcart = `Le système 2 verse ${g.euros(Math.abs(ecart))} par an de `
    + (ecart >= 0 ? "moins" : "plus")
    + " que le système 1 ; l'écart se creuse ici d'autant d'années que la "
    + "retraite dure";
  // Le report se lit sur le graphique ; encore faut-il dire pourquoi la
  // quatrième courbe part plus tard que les autres.
  const phraseReport = comparaison.departReporte
    ? ` La courbe du système 4 part à ${age(departs.notionnel_liberal)}, `
      + "l'âge légal de la proposition : rien n'est versé avant"
    : "";
  // Unité brève : le libellé est ancré à gauche de l'axe et déborderait du
  // cadre au-delà d'une poignée de caractères — « milliers d'euros de 2026,
  // cumulés » sortait du viewBox par la gauche, et « k€ 2026 » y perdait encore
  // son « k » sur téléphone, où les textes du repère sont grossis. Le texte
  // sous le graphique dit ce que « k€ » désigne, et de quelle année.
  const unite = "k€";
  // Pour un retraité, les montants du haut sont ceux d'AUJOURD'HUI, et ce
  // graphique n'en fait pas la somme : il additionne ceux du premier mois.
  const retraite = comparaison.aujourd_hui !== null;
  let ouverture;
  if (retraite) {
    ouverture = "Les quatre montants du haut sont ceux d'un seul mois, "
      + "aujourd'hui ; ce graphique reprend ceux du premier mois et";
  } else {
    ouverture = "Les quatre montants du haut sont ceux d'un seul mois, le "
      + "premier. Ce graphique";
  }
  const hypothese = retraite
    ? "que la pension garde, du départ à la fin, le pouvoir d'achat de la "
      + "première : le graphique ne reprend pas les revalorisations que vous "
      + "avez reçues depuis, que détaille le dépliant « Votre pension, de "
      + "votre départ à aujourd'hui », et ne prévoit pas celles à venir."
    : "que la pension garde son pouvoir d'achat après le départ, le moteur ne "
      + "simulant aucune revalorisation postérieure à la liquidation.";
  return `
<p>${ouverture}
les additionne, année après année, à mesure que le retraité vieillit.${g.bulle(
    "Ce que ce graphique ajoute aux quatre montants",
    "C'est là que la durée entre dans le calcul. Une pension "
    + "notionnelle vaut le capital divisé par l'espérance de vie, donc "
    + "<strong>vivre plus longtemps que la moyenne, c'est toucher plus que ce "
    + "que la carrière a financé</strong> — et mourir avant, moins. Cumuls "
    + `bruts, en milliers d'euros constants de ${saisie.euros} : ils supposent `
    + `${hypothese} Une `
    + "indexation qui décrocherait des prix ferait fléchir les quatre courbes à "
    + "la fois, sans changer leur ordre.",
  )}</p>
${g.graphique(
    "Cumul versé par chaque système, du départ à "
    + `${AGE_MAXIMUM_TRAJECTOIRE} ans`,
    ages, series, unite, false, 0, true, ageEsperance,
    `espérance de vie : ${g.nombre(ageEsperance, 1)} ans`, etiquettes, "Âge",
  )}
<p>Trait vertical : l'espérance de vie à ${age(depart)} —
<strong>${g.nombre(esperance, 1)} ans</strong>, soit ${g.nombre(ageEsperance, 1)}
ans d'âge, le nombre par lequel le capital notionnel est divisé.
${phraseEcart}.${phraseReport}${phraseReport ? "." : ""}${g.bulle(
    "Une moyenne, et non une échéance",
    "D'après la même table, "
    + `<strong>${vivants(ageEsperance)}</strong> de ceux qui partent à `
    + `${age(depart)} sont encore en vie à cet âge : ils dépassent donc le `
    + "nombre qui a servi à calculer leur pension, et touchent plus que ce que "
    + `leur carrière a financé. Plus loin encore, ${vivants(100)} atteignent `
    + `100 ans et ${vivants(AGE_MAXIMUM_TRAJECTOIRE)} atteignent `
    + `${AGE_MAXIMUM_TRAJECTOIRE} ans, où le graphique s'arrête — c'est pour `
    + "eux qu'il va si loin.",
  )}</p>
`;
}

/**
 * Le même cumul, replié, pour le bas de la page Simuler.
 *
 * Là-bas il vient après quatre montants et trois tableaux : le déplier d'office
 * ferait un septième bloc à traverser. Son identifiant est celui que vise
 * l'ancienne adresse de la page « Cumul versé » (`ANCIENNES_ROUTES`) : le
 * routeur l'ouvre, et y fait défiler.
 */
function trajectoire(contexte, comparaison, saisie) {
  const corps = corpsTrajectoire(contexte, comparaison, saisie);
  if (!corps) return "";
  return g.depliant("Ce que chaque système finit par verser", corps, "cumul");
}

/**
 * Une carte 1200 × 675, au format de X et de LinkedIn.
 *
 * Ce que la page montre est l'APERÇU de la carte, réduit à la largeur de sa
 * colonne ; ce qui se publie est l'image composée par le bouton, aux vraies
 * dimensions. Elle a d'abord été rendue à sa taille réelle dans un cadre qui
 * défilait, à charge pour le lecteur d'en faire une capture d'écran : deux
 * gestes, un outil de capture, et un recadrage à la main pour une image que le
 * site savait composer lui-même.
 *
 * Le pied est ce qui compte le plus : une image qui quitte le site n'a plus ni
 * barre d'adresse ni page autour, et sans ces deux lignes elle circule sans
 * dire d'où elle vient. Le premier qui la republie en devient la source. Le
 * filigrane de l'image téléchargée le redit en travers du cadre : le pied se
 * recadre tout seul, le filigrane coûte la carte.
 *
 * `nom` est le nom de la carte, lu AVANT elle : c'est ce qui permet de choisir
 * laquelle publier sans les regarder toutes. `apres` se pose sous la barre de
 * partage, hors de l'image : c'est là que la page « Le saviez-vous ? » met le
 * lien de chaque source, qu'une image ne permet pas de suivre.
 */
function cartePartage(nom, surtitre, chiffre, phrase, detail, classes = "",
  apres = "") {
  const boite = `carte-partage ${classes}`.trim();
  const pied = `<div class="pied"><span class="compte">${g.SIGNATURE}</span>`
    + `<span class="adresse">${g.ADRESSE_SITE}</span></div>`;
  const corps = `<div class="${boite}">`
    + `<p class="surtitre">${surtitre}</p>`
    + `<div><div class="chiffre">${chiffre}</div>`
    + `<div class="phrase">${phrase}</div>`
    + `<div class="detail">${detail}</div></div>${pied}</div>`;
  return `<figure class="carte"><figcaption>${nom}</figcaption>`
    + `<div class="cadre-carte">${corps}</div>${g.barrePartage()}${apres}</figure>`;
}

/**
 * Les chiffres du programme, au format des réseaux sociaux.
 *
 * Cette page a failli ne pas exister sous cette forme. Elle a d'abord été LE
 * dispositif de partage, et c'était une erreur : « pas grand monde ne va
 * l'utiliser à part les militants qui sont au courant qu'elle existe ». Le
 * partage est donc descendu sur les pages elles-mêmes — une barre sous chaque
 * graphique, qui compose l'image de CE qu'on vient de lire. Ce qui reste ici
 * est ce que cette barre ne peut pas donner : les chiffres du programme, qui
 * ne sont le résultat d'aucun graphique.
 *
 * Elle demandait encore une capture d'écran. Elle n'en demande plus : chaque
 * carte porte la MÊME barre que les graphiques du site, et rend la même chose
 * — une image et son message.
 *
 * Les valeurs viennent du modèle, comme partout ailleurs : changer un
 * paramètre change les cartes.
 *
 * Deux cartes de constat s'y ajoutent le 9 novembre 2026, une information
 * chacune, que le propriétaire a arrêtées (action 189, étape 2) : ce que l'État
 * paie pour les retraites de la SNCF et de la RATP, et l'excédent que la CTA
 * accumule à la caisse des industries électriques et gazières. Leurs montants
 * sont des données, que le paquet porte (`constats`) : les crédits du
 * programme 198 et la délibération de la CRE. La première ne dit pas que le
 * privé paie pour eux : depuis 2025, la Cnav équilibre ces régimes fermés, et
 * l'État la rembourse sur son budget (`docs/regimes.md`).
 */
function partager(contexte) {
  const base = contexte.base;
  const solde = contexte.bilan();
  const horizon = solde.annee(solde.derniereAnnee);
  const taux = g.pourcentage(base.taux_cotisation_liberal, false, 0);
  const capitalise = g.pourcentage(base.taux_capitalisation_obligatoire, false, 0);
  const volontaire = g.pourcentage(
    tauxCapitalisationVolontaireApplique(base), false, 0,
  );
  const propose = g.pourcentage(tauxRetraitePropose(base), false, 0);
  const garantie = base.garantie_vieillesse_mensuelle;
  const isolement = base.allocation_isolement_mensuelle;
  const manque = Math.abs(horizon.solde("actuel"));
  const depense = horizon.depense("actuel");
  // Les mêmes parts en milliards, à la règle du site : l'horizon est projeté,
  // donc au PIB de la dernière année publiée.
  const comptes = contexte.comptes();
  const pib = pibDeConversion(comptes, solde.derniereAnnee);
  const auPibFin = auPib(comptes, solde.derniereAnnee);
  const { credits_etat_sncf_ratp: credits, excedent_cnieg: excedent } =
    contexte.paquet.constats;

  const tete = g.affiche(
    "Partager",
    "Six cartes, "
    + '<span class="cle-texte">prêtes à publier.</span>',
    "Un bouton par carte : l'image part au format des réseaux sociaux, "
    + "avec son message rédigé. "
    + `<strong class="cle-texte">${g.SIGNATURE}</strong> y est posé en `
    + "filigrane, en travers : le recadrer revient à recadrer la carte.",
  );

  const cartes = [
    cartePartage(
      "Le plancher",
      "Notre programme pour les retraites",
      g.euros(garantie + isolement),
      "par mois au minimum, pour une personne seule.<br>"
      + `${g.euros(2 * garantie)} pour un couple.`,
      `${g.euros(garantie)} par personne, plus ${g.euros(isolement)} `
      + "d'allocation d'isolement. Payés par l'impôt, dès "
      + `${AGE_OUVERTURE_GARANTIE} ans.`,
    ),
    cartePartage(
      "Le taux",
      "Baisse des prélèvements",
      `${taux} + ${capitalise}`,
      "de cotisation retraite, pour tout le monde.",
      `${g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0)} aujourd'hui pour `
      + `un salarié du privé (${g.pourcentage(TAUX_ACTUEL_SALARIAL, false, 1)} + `
      + `${g.pourcentage(TAUX_ACTUEL_PATRONAL, false, 1)}). Les ${volontaire} rendus `
      + `peuvent aller au même compte : ${propose} en tout, pour une `
      + "retraite qui vous appartient.",
    ),
    cartePartage(
      "Le déficit",
      "Ce que le système actuel ne paie plus",
      `${g.nombre(manque * 100, 1)} points de PIB`,
      `soit ${g.milliards(manque * pib)} par an${auPibFin} : l'écart à `
      + `combler en ${solde.derniereAnnee}, sans réforme.`,
      `${g.pourcentage(depense, false, 1)} du PIB de dépenses, `
      + `${g.milliards(depense * pib)}, contre `
      + `${g.pourcentage(depense - manque, false, 1)} de ressources, `
      + `${g.milliards((depense - manque) * pib)}. `
      + "Source : COR, comptes du système de retraite.",
      "deficit",
    ),
    cartePartage(
      "La SNCF et la RATP",
      "Les régimes spéciaux",
      `${g.nombre((credits.sncf_meur + credits.ratp_meur) / 1000, 1)} milliards d'euros`,
      `C'est ce que vos impôts paient en ${credits.annee} pour les retraites de la `
      + "SNCF et de la RATP.",
      "Crédits de l'État, programme 198 du projet de loi de finances pour "
      + `${credits.annee}.`,
      "long",
    ),
    cartePartage(
      "Les factures d'énergie",
      "Sur vos factures d'énergie",
      `${g.nombre(excedent.montant_md, 1)} milliards d'euros`,
      "d'excédent dans une caisse de retraite que vos factures d'électricité et "
      + "de gaz continuent de remplir.",
      "La caisse des industries électriques et gazières, fin "
      + `${excedent.annee}. Source : Commission de régulation de l'énergie, `
      + "délibération n°\u00a02026-14.",
      "long",
    ),
    cartePartage(
      "L'appel au simulateur",
      "Le simulateur",
      "Et vous, ça donne combien ?",
      "Votre carrière, calculée quatre fois : les règles d'aujourd'hui, et "
      + "les nôtres.",
      "Modèle ouvert, données publiques. Tout se calcule dans votre "
      + "navigateur : rien n'est envoyé.",
      "claire appel",
    ),
  ].join("");

  return `
${tete}

${g.tranche(`<div class="cartes">${cartes}</div>`)}

${g.tranche(`<div class="paire">
  <div>
    <h2 style="margin-top:0">Texte prêt à coller</h2>
    <p>« Un minimum de ${g.euros(garantie + isolement)}/mois, ${taux} de
    cotisation au lieu de
    ${g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0)}, ${capitalise} capitalisés
    à votre nom et ${volontaire} rendus que vous placez où vous voulez, et un
    compte de retraite en euros que chacun peut lire. Vérifiez sur votre
    carrière : ${g.ADRESSE_SITE} — ${g.SIGNATURE} »</p>
  </div>
  <div class="encadre">
    <h2 class="serif" style="margin-top:0">Et depuis les pages du site</h2>
    <p>Inutile de repasser par ici pour partager un graphique : sous chacun, la
    même barre <span class="cle-texte">Partager</span> compose son image,
    filigrane compris, et son message.</p>
  </div>
</div>`, true)}
`;
}

/**
 * Douze règles du système actuel, une carte chacune, et le texte qui la fonde
 * sous chaque carte.
 *
 * LA PAGE A ÉTÉ CATALOGUÉE SOUS UN AUTRE NOM, le « musée des horreurs »
 * (`docs/musee_des_horreurs.md`, action 146 de la feuille de route), et
 * renommée avant d'être écrite, à la demande du propriétaire : un titre qui
 * se moque se retourne contre celui qui l'écrit. Elle ne garde donc que des
 * faits, dits sur le ton d'un fait (un chiffre, une phrase, sa source), et
 * elle montre des règles, jamais ceux qui en relèvent. Les pièces du
 * catalogue qui touchent aux armées, à la police ou aux élus n'y sont pas.
 *
 * CHAQUE CARTE A ÉTÉ RELUE LE 4 OCTOBRE 2026 DANS SON TEXTE EN VIGUEUR :
 * l'article de Légifrance, lu dans l'index LEGI de la DILA, ou la page de la
 * caisse quand la règle est conventionnelle (Agirc-Arrco) ou historique
 * (Enim). Le journal de veille du même jour en garde la liste, identifiant
 * par identifiant, et chaque lien ci-dessous mène à la version lue. Ce qui ne
 * se relisait pas ainsi est resté au catalogue : le taux de 1945, dont
 * l'ordonnance n'est pas dans l'index ; le cumul emploi-retraite, que la loi
 * de financement pour 2026 refait au 1er janvier 2027 ; la date de 1698 de
 * l'Opéra, qui ne repose que sur un panorama.
 *
 * Les cartes sont celles de la page Partager, et pour la même raison : un
 * fait qui circule doit emporter sa source et son adresse. Le détail de
 * l'image porte la référence du texte ; le lien, sous la barre de partage,
 * mène au texte lui-même.
 */
// -- Les régimes de retraite (action 193) ------------------------------------
//
// Chaque régime, sa caisse, et comment il marche : demandée par le
// propriétaire le 17 novembre 2026, sur la maquette qu'il a validée. Les
// chiffres viennent du paquet (`paquet.caisses`, fabriqué par
// `donnees/caisses_du_site.py`) : derniers effectifs observés, financement de
// 2023 et courbes du COR, réserves de fin 2025, point de 2026. Le texte, lui, est ici : ce que
// chaque caisse couvre, comment on y gagne des droits, comment la pension se
// calcule, qui décide.

/** Les postes du financement, dans l'ordre du billet, leur nom et leur classe. */
const POSTES_FINANCEMENT = [
  ["cotisations", "Cotisations"],
  ["impots", "Impôts et taxes"],
  ["etat", "Budget de l'État"],
  ["autres_caisses", "Les autres caisses"],
  ["placements_et_divers", "Placements et divers"],
  ["non_finance", "Personne : non financé"],
];

/**
 * Les chiffres qu'un `fait` peut nommer, par leur code entre accolades : le
 * texte de chaque bulle s'écrit dans la fiche de son régime (bloc `caisse`,
 * action 196), et la page y écrit les chiffres de la caisse.
 */
const CHIFFRES_DES_CAISSES = {
  annee: (c) => `${c.annee}`,
  annee_financement: (c) => `${c.annee_financement}`,
  premiere_annee: (c) => `${c.demographie.annees[0]}`,
  cotisants: (c) => g.nombre(c.cotisants, 0),
  retraites: (c) => g.nombre(c.retraites, 0),
  cotisants_premiere_annee: (c) => g.nombre(c.demographie.cotisants[0], 0),
  retraites_premiere_annee: (c) => g.nombre(c.demographie.retraites[0], 0),
  cotisants_par_retraite: (c) => g.nombre(c.cotisants / c.retraites, 1),
  retraites_par_cotisant: (c) => g.nombre(c.retraites / c.cotisants, 1),
  reserves_md: (c) => g.nombre(c.reserves.montant_md, 1),
  ans_de_reserves: (c) => g.nombre(c.reserves.mois / 12, 0),
  ...Object.fromEntries(POSTES_FINANCEMENT.map(([poste]) =>
    [`part.${poste}`, (c) => `${parts(c.financement[poste])}`])),
};

/**
 * Le `fait` d'une bulle, chiffres écrits. Un `fait` en deux branches dit
 * l'une ou l'autre selon que la caisse compte plus de retraités que de
 * cotisants.
 */
function faitDeLaCaisse(fait, c) {
  const texte = typeof fait === "string" ? fait
    : c.retraites > c.cotisants ? fait.si_plus_de_retraites_que_de_cotisants : fait.sinon;
  return texte.replace(/\{([a-z_.]+)\}/g, (_, code) => {
    if (!CHIFFRES_DES_CAISSES[code]) throw new Error(`code de chiffre inconnu : ${code}`);
    return CHIFFRES_DES_CAISSES[code](c);
  });
}

/**
 * Le texte de chaque bulle, que les fiches de régime portent dans leur bloc
 * `caisse` (paquet `bulles_des_caisses`, action 196), rangé par `rang`.
 */
function textesDesCaisses(paquet) {
  return Object.fromEntries(Object.entries(paquet.bulles_des_caisses || {})
    .sort(([, a], [, b]) => a.rang - b.rang)
    .map(([ident, b]) =>
      [ident, { ...b, textes: b.textes || [], fait: (c) => faitDeLaCaisse(b.fait, c) }]));
}

/**
 * Combien de régimes : le site n'en donne qu'un compte, celui des régimes en
 * cours, une fiche sans `role` chacun (`docs/definitions.md`). L'accueil et
 * Méthode comptaient les lignes de l'inventaire, disparus compris (127), et la
 * page des régimes ses fiches (63) : deux nombres pour une question
 * (25 décembre 2026). `calcules` compte les régimes en cours que le simulateur
 * calcule ; il calcule aussi des régimes `anciens`, fermés ou disparus, et des
 * `parts` de régime, que des carrières passées ont connus.
 */
function comptesDesRegimes(paquet) {
  const roles = new Map(Object.values(paquet.bulles_des_caisses || {})
    .map((fiche) => [fiche.regime, fiche.role || "en_cours"]));
  const calcules = (paquet.inventaire || [])
    .filter((ligne) => ["modelise", "partiel"].includes(ligne.couverture))
    .map((ligne) => roles.get(ligne.code) || "disparu");
  const compter = (suite, ...voulus) => suite.filter((role) => voulus.includes(role)).length;
  const enCours = compter([...roles.values()], "en_cours");
  const fermes = compter([...roles.values()], "ferme");
  return {
    fiches: roles.size, enCours, fermes, annexes: roles.size - enCours - fermes,
    calcules: compter(calcules, "en_cours"), anciens: compter(calcules, "ferme", "disparu"),
    parts: compter(calcules, "part"),
  };
}

/** Les textes d'une fiche, chacun lié à Légifrance quand il y est. */
function textesDeLaCaisse(t) {
  const textes = t.textes.map(([reference, id]) => ({ reference, id }));
  return `<p class="caisse-textes"><b>Les textes</b> ${textesDuRegime(textes)
    .split("<br>").join(" ; ")}.</p>`;
}

/** Une part du financement, en euros sur cent, arrondie. */
function parts(part) {
  return Math.round((part || 0) * 100);
}

/**
 * Qui le rapport d'une caisse compte (22 décembre 2026) : une source qui
 * réunit les veuves et les veufs aux retraités compte des bénéficiaires, une
 * autre des pensions, et l'IEOM des emplois déclarés. Par source, ou par
 * fiche ; sans ligne ici, des cotisants et des retraités.
 */
const BENEFICIAIRES = { retraite: "bénéficiaire", retraites: "bénéficiaires" };
const PENSIONNES = { retraite: "pensionné", retraites: "pensionnés" };
const ALLOCATAIRES = { retraite: "allocataire", retraites: "allocataires" };
const MOTS_DES_EFFECTIFS = {
  CCSS: BENEFICIAIRES,
  CTC_NC: BENEFICIAIRES,
  CSSM: BENEFICIAIRES,
  polynesie_milieu_rural: BENEFICIAIRES,
  CARCO: ALLOCATAIRES,
  PAP_PENSIONS: ALLOCATAIRES,
  PAP: PENSIONNES,
  ASSEMBLEE_NATIONALE: PENSIONNES,
  QUESTEURS: BENEFICIAIRES,
  SENAT: PENSIONNES,
  CDC: { retraite: "pension", retraites: "pensions", un: "une" },
  IEOM: { cotisant: "emploi déclaré", cotisants: "emplois déclarés" },
  rafp: { cotisants: "agents ayant déjà cotisé", retraites: "rentes et capitaux" },
  // Les Comptes n'en donnent que des bénéficiaires, la DREES ses retraités.
  cavimac: {},
};

/** Ceux qu'une fiche compte à part de ses retraités : d'ordinaire, qui n'a
 * dans la caisse que la réversion d'un autre. Des pensions de réversion, un
 * retraité de la caisse peut aussi en toucher une. */
const REVERSIONS = "pensions de réversion";
const SURVIVANTS = {
  asv_conventionnes: "conjoints survivants",
  cultes_alsace_moselle: "conjoints survivants",
  crpn: "conjoints ou enfants d'affiliés décédés",
  enseignants_prive_additionnel: "allocataires indirects",
  personnel_assemblee_nationale: "ayants droit",
  cavamac: REVERSIONS,
  cavec: REVERSIONS,
  carpv: REVERSIONS,
  cps_polynesie: REVERSIONS,
  cps_polynesie_tranche_b: REVERSIONS,
  cps_saint_pierre_et_miquelon: REVERSIONS,
  ircec_raap: REVERSIONS,
  ircec_racd: REVERSIONS,
  ircec_racl: REVERSIONS,
};

function survivantsComptes(ident, c) {
  return !c.reversions ? "" : `, et ${g.nombre(c.reversions, 0)} `
    + (SURVIVANTS[ident] || "veuves et veufs qui n'ont ici que la réversion");
}

function motsDesEffectifs(ident, c) {
  return { cotisant: "cotisant", cotisants: "cotisants", retraite: "retraité",
    retraites: "retraités", un: "un",
    ...(MOTS_DES_EFFECTIFS[ident] || MOTS_DES_EFFECTIFS[c.source]) };
}

/** Ses retraités comptés : la préfecture du Haut-Rhin n'en a plus qu'un. */
function retraitesComptes(c, mots) {
  return `${g.nombre(c.retraites, 0)} ${c.retraites === 1 ? mots.retraite : mots.retraites}`;
}

/** L'année d'un chiffre de tête, et ce qu'il est : tous sont observés. */
function observes(c, mots) {
  const seul = c.retraites === 1 && !c.cotisants;
  return `observé${mots.un === "une" ? "e" : ""}${seul ? "" : "s"} en ${c.annee}`;
}

/** Un rapport entre effectifs : passé dix, sa décimale n'apprend rien. */
function rapportEcrit(x) {
  return g.nombre(x, x >= 10 ? 0 : 1);
}

/** Les petits personnages : cotisants pour un retraité, ou l'inverse. */
function personnagesDeLaCaisse(ident, c, t) {
  if (t.sansRapport) return `<p>${t.sansRapport}</p>`;
  if (c.retraites === null) return effectifsInconnus(t);
  const mots = motsDesEffectifs(ident, c);
  if (c.cotisants === null) return cotisantsInconnus(ident, t, c, mots);
  if (!c.cotisants) return personneNePaie(ident, c, mots);
  const rapport = c.cotisants / c.retraites;
  const figure = (x, classe, part, rang) => {
    const corps = `<circle cx="${x}" cy="14" r="9"/>`
      + `<rect x="${x - 12}" y="26" width="24" height="32" rx="10"/>`;
    if (part >= 0.95) return `<g class="${classe}">${corps}</g>`;
    const id = `part-${ident}-${rang}`;
    return `<g class="vide">${corps}</g><clipPath id="${id}">`
      + `<rect x="${x - 12}" y="0" width="${g.nombreBrut(24 * part, 1)}" height="60"/>`
      + `</clipPath><g class="${classe}" clip-path="url(#${id})">${corps}</g>`;
  };
  const rangee = (n, x0, classe, prefixe) => {
    const borne = Math.min(n, 8);
    let dessin = "";
    let k = 0;
    for (; k < Math.floor(borne); k += 1) dessin += figure(x0 + k * 30, classe, 1, "");
    const reste = borne - Math.floor(borne);
    if (reste > 0.05) { dessin += figure(x0 + k * 30, classe, reste, prefixe); k += 1; }
    return [dessin, k];
  };
  const [actifs, nActifs] = rangee(rapport >= 1 ? rapport : 1, 20, "actif", "actif");
  const xPour = 12 + nActifs * 30;
  const x0 = xPour + 70;
  const [retraites, nRetraites] = rangee(rapport >= 1 ? 1 : 1 / rapport, x0, "retraite", "retraite");
  const largeur = Math.max(x0 + nRetraites * 30, 200);
  const pareil = rapport > 0.95 && rapport < 1.05;
  const grand = rapport >= 1 && !pareil ? rapportEcrit(rapport) : "1";
  const phrase = pareil ? `${mots.cotisant} pour ${mots.un} ${mots.retraite}, à peu près`
    : rapport >= 1
      ? `${rapport >= 2 ? mots.cotisants : mots.cotisant} pour ${mots.un} ${mots.retraite}`
      : `${mots.cotisant} pour ${rapportEcrit(1 / rapport)} ${mots.retraites}`;
  // La CNAVPL compte les affiliés de chaque section à la base commune.
  const base = c.source === "CNAVPL" && !c.sources_de_tete ? ", au régime de base" : "";
  return `<p class="caisse-chiffre">${grand}</p><p>${phrase}</p>`
    + `<svg class="caisse-gens" viewBox="0 0 ${largeur} 60" aria-hidden="true">`
    + `${actifs}<text x="${xPour}" y="40">pour</text>${retraites}</svg>`
    + `<p class="caisse-note">${g.nombre(c.cotisants, 0)} ${mots.cotisants}, `
    + `${retraitesComptes(c, mots)} ${observes(c, mots)}`
    + `${survivantsComptes(ident, c)}${base}.</p>`;
}

/**
 * Un régime fermé n'a plus de cotisant (7 décembre 2026), et celui des cultes
 * d'Alsace-Moselle n'en a jamais eu : pas de rapport à dessiner, des retraités
 * seuls, qu'un autre paie.
 */
function personneNePaie(ident, c, mots) {
  const corps = (x) => `<g class="retraite"><circle cx="${x}" cy="14" r="9"/>`
    + `<rect x="${x - 12}" y="26" width="24" height="32" rx="10"/></g>`;
  const n = Math.min(Math.max(Math.round(c.retraites), 1), 8);
  let dessin = "";
  for (let k = 0; k < n; k += 1) dessin += corps(20 + k * 30);
  return `<p class="caisse-chiffre">0</p><p>aucun cotisant : d'autres `
    + "paient ces pensions</p>"
    + `<svg class="caisse-gens" viewBox="0 0 ${Math.max(20 + n * 30, 200)} 60" `
    + `aria-hidden="true">${dessin}</svg>`
    + `<p class="caisse-note">${retraitesComptes(c, mots)} ${observes(c, mots)}`
    + `${survivantsComptes(ident, c)}.</p>`;
}

/**
 * Une caisse qui ne publie pas ses cotisants (7 décembre 2026) : pas de
 * rapport inventé, les retraités seuls, et la source qui les donnerait.
 */
function cotisantsInconnus(ident, t, c, mots) {
  return "<p class=\"caisse-chiffre\">?</p><p>ses cotisants ne sont pas "
    + "publiés</p>"
    + `<p class="caisse-note">${retraitesComptes(c, mots)} `
    + `${observes(c, mots)}${survivantsComptes(ident, c)}. `
    + `${t.cotisantsManquent || ""}</p>`;
}

/**
 * Un régime dont aucun rapport ne compte à part ni les cotisants ni les
 * retraités (7 décembre 2026) : la fiche le dit, et nomme la source cherchée.
 */
function effectifsInconnus(t) {
  return "<p class=\"caisse-chiffre\">?</p><p>ses cotisants et ses retraités ne "
    + "sont pas publiés à part</p>"
    + `<p class="caisse-note">${t.effectifsManquent || ""}</p>`;
}

/** Le billet de 100 € : d'où vient l'argent de la caisse. */
function billetDeLaCaisse(c) {
  const postes = POSTES_FINANCEMENT
    .map(([cle, libelle]) => [cle, libelle, parts(c.financement[cle])])
    .filter(([, , euros]) => euros > 0);
  const barre = postes.map(([cle, , euros]) => (
    `<span class="poste-${cle}" style="flex:${euros}">`
    + `${euros >= 9 ? `<b>${g.euros(euros)}</b>` : ""}</span>`)).join("");
  const legende = postes.map(([cle, libelle, euros]) => (
    `<li><i class="poste-${cle}"></i>${g.euros(euros)} : ${libelle}</li>`)).join("");
  const somme = postes.reduce((total, [, , euros]) => total + euros, 0);
  return `<div class="caisse-billet" role="img" aria-label="D'où viennent 100 € `
    + `de ressources en ${c.annee_financement}">${barre}</div>`
    + `<ul class="caisse-legende">${legende}</ul>`
    + (somme === 100 ? "" : `<p class="caisse-note">Ces parts font ${g.euros(somme)} `
      + "au total : ce sont celles du COR, arrondies, et elles ne tombent pas juste.</p>");
}

/**
 * Ce que rapportent 100 € cotisés, dans une caisse en points. À l'Agirc-Arrco
 * (`sous_plafond`), une contribution d'équilibre s'ajoute au taux d'appel, et
 * n'achète pas non plus de points.
 */
function rendementDuPoint(point) {
  const bas = point.sous_plafond;
  const rente = (bas ? 100 * bas.acquisitif / bas.verse : 100 / point.appel)
    / point.prix * point.valeur;
  const surplus = point.appel > 1
    ? `, et l'on paie ${g.nombre((point.appel - 1) * 100, 0)} % `
      + "de plus que ce qui achète des points" : "";
  return `<p class="caisse-rendement">En 2026, un point coûte `
    + `${g.nombre(point.prix, 2)} € et rapporte ${g.nombre(point.valeur, 4)} € `
    + "de pension par an"
    + (bas ? ". Pour un salaire sous le plafond de la Sécurité sociale "
      + `(${g.euros(bas.plafond_mensuel)} par mois), le salarié et l'employeur `
      + `versent ensemble ${g.pourcentage(bas.verse, false, 2)} du salaire, dont `
      + `${g.pourcentage(bas.acquisitif, false, 2)} seulement achètent des points` : surplus)
    + `. <strong>100 € cotisés rapportent ${g.nombre(rente, 2)} € de `
    + "pension par an, à vie</strong> : il faut "
    + `${g.nombre(100 / rente, 1)} ans de retraite pour récupérer sa mise, `
    + "hors revalorisation."
    // « Chiffr'Agirc-Arrco », édition 2026, p. 14.
    + (bas ? " L'Agirc-Arrco publie un rendement de 5,61 % pour 2025 : elle n'y "
      + "compte pas la contribution d'équilibre général." : "") + "</p>";
}

/**
 * Les cotisants et les retraités de la caisse, d'année en année (6 décembre
 * 2026) : observés, puis projetés par le COR dans les compléments de son
 * rapport de juin 2024, dont l'observé s'arrête en 2023.
 */
const DERNIERE_ANNEE_OBSERVEE_COR = 2023;

/**
 * D'où viennent les cotisants et les retraités de tête (note de décision
 * 0010) : la source de chacun, nommée une fois par fiche.
 */
const SOURCES_DE_TETE = {
  cotisants: {
    CCSS: "aux Comptes de la Sécurité sociale",
    CNAV: "salariés et indépendants, à l'annexe 1 du PLFSS 2027",
    AGIRC_ARRCO: "aux chiffres 2026 de l'Agirc-Arrco, en fin d'année, sans les "
      + "salariés de particuliers",
    CNBF: "au rapport 2025 de la CNBF, le 31 décembre",
    CRPN: "nombre arrondi, au rapport de la Cour des comptes de décembre 2025",
    ERAFP: "agents qui ont cotisé, nombre arrondi, au rapport 2025 de l'ERAFP",
    CARMF_COMPLEMENTAIRE: "au 1er juillet, au rapport d'activité 2025 de la CARMF",
    CAVEC: "70 % de libéraux et 30 % de salariés, à la brochure de la CAVEC, "
      + "le 31 décembre",
    CAVAMAC: "agents, sans leurs 89 conjoints collaborateurs, aux statistiques "
      + "2025 de la CAVAMAC",
    CARPV: "au rapport d'activité 2025 de la CARPV",
  },
  retraites: {
    DREES: "à l'enquête de la DREES auprès des caisses",
    CCSS: "aux mêmes Comptes",
    CNAV: "aux chiffres de la Cnav au 31 décembre 2025",
    CNBF: "au même rapport",
    CRPN: "80 % des 25 491 pensionnés que compte la Cour, qui divise par tous, "
      + "capitaux uniques compris, et trouve 1,42 cotisant pour un",
    ERAFP: "rentes en paiement, au même rapport",
    CARMF_COMPLEMENTAIRE: "au même rapport, dans la complémentaire",
    CAVEC: "à la même brochure, dans la complémentaire",
    CAVAMAC: "aux mêmes statistiques, dans la complémentaire, le 31 décembre",
    CARPV: "au même rapport, dans la complémentaire",
  },
};

/** Ce qu'une fiche ajoute à ses sources de tête. */
const PRECISIONS_DE_TETE = {
  fpe: " Les 24 411 personnes qui, selon le COR, touchent une pension civile "
    + "et une militaire y comptent une fois.",
  cnracl: " Les Comptes ne trouvent que 1 273 479 retraités : cet écart reste inexpliqué.",
  crpn: " Les Comptes de la Sécurité sociale comptent 42 133 cotisants : cet "
    + "écart reste inexpliqué.",
  msa_rco: " La loi affilie les mêmes personnes au régime de base et à la "
    + "complémentaire. Dans la courbe, les cotisants viennent du COR jusqu'en "
    + "2022, puis des Comptes.",
  cnbf_complementaire: " La loi affilie les mêmes personnes au régime de base "
    + "et à la complémentaire.",
  cps_polynesie: " Le rapport de 2023 imprime 300 458 retraités, pour 36 040 "
    + "pensionnés tous régimes réunis : un zéro de trop.",
};

/**
 * Pourquoi le COR s'écarte de l'observé de plus de cinq pour cent
 * (`ecart_du_cor`, que `donnees/caisses_du_site.py` mesure).
 */
const ECARTS_DU_COR = {
  cnavpl: "Le COR compte sans doute tous les micro-entrepreneurs inscrits, même "
    + "ceux qui n'ont rien facturé, donc rien cotisé.",
  cnbf: "Parmi les retraités, le COR compte sans doute une partie des veuves "
    + "et des veufs ; l'écart des cotisants reste inexpliqué.",
  rci: "Le COR écarte qui gagne trop peu pour acquérir un point et une partie "
    + "des micro-entrepreneurs, que les Comptes gardent : cela explique sans "
    + "doute l'écart.",
  mines: "Cet écart reste inexpliqué.",
  crpcen: "Il partait de 60 378 en 2023, alors que le régime est fermé aux "
    + "nouveaux depuis septembre 2023 : ce bond reste inexpliqué, et la courbe "
    + "du COR n'est pas montrée.",
};

function sourcesDeLaTete(ident, c) {
  const s = c.sources_de_tete;
  if (!s) return "";
  const e = c.ecart_du_cor;
  if (e && !ECARTS_DU_COR[ident]) throw new Error(`écart au COR inexpliqué : ${ident}`);
  return `<p class="caisse-note">En tête de fiche, année ${c.annee}. Cotisants : `
    + `${SOURCES_DE_TETE.cotisants[s.cotisants]}. Retraités : `
    + `${SOURCES_DE_TETE.retraites[s.retraites]}.${PRECISIONS_DE_TETE[ident] || ""}`
    + (e ? ` Pour ${e.annee}, le COR projetait ${e.mesures.map((m) => `${g.nombre(m.cor, 0)} `
      + `${m.mesure === "cotisants" ? "cotisants" : "retraités"}, contre ${g.nombre(m.observe, 0)} observés`).join(", et ")}. `
      + ECARTS_DU_COR[ident] : "")
    + "</p>";
}

/**
 * D'où viennent les effectifs d'un régime que compte sa caisse (7 décembre
 * 2026) : le rapport qui les publie, et ce qu'il appelle un retraité.
 */
const SOURCE_DES_EFFECTIFS = {
  IRCEC: "Cotisants, hors taxés d'office, et retraités de droits propres, aux "
    + "rapports d'activité de l'IRCEC, de 2023 à 2025.",
  CAFAT: "Salariés au 31 décembre, et retraités payés dans l'année, au rapport "
    + "d'activité 2025 de la CAFAT.",
  CSSM: "Bénéficiaires d'une pension, réversions comprises, au rapport "
    + "d'activité 2024 de la CSSM.",
  CARMF: "Médecins conventionnés, et médecins retraités qui touchent l'ASV, "
    + "sans les conjoints survivants, au 1er juillet, aux rapports du "
    + "directeur 2022 et 2023 et aux rapports d'activité 2024 et 2025 de la "
    + "CARMF.",
  CPS: "En tête de fiche, les effectifs du 31 décembre 2023, au rapport "
    + "annuel 2023 de la CPS, le dernier en ligne. Source cherchée pour la "
    + "suite : ses rapports de 2024 et de 2025.",
  COSR: "Courbe : cotisants et pensions de droit direct, au rapport public "
    + "annuel 2021 du COSR de Polynésie française. Les deux ne comptent pas les "
    + "cotisants de la même façon, et ne se suivent pas.",
  CPS_SPM: "Bénéficiaires d'une retraite personnelle, au rapport d'activités "
    + "2025 de la CPS de Saint-Pierre-et-Miquelon.",
  CTC: "Courbe : bénéficiaires payés dans l'année, au rapport 2022 de la "
    + "chambre territoriale des comptes de la Polynésie française sur la CPS.",
  CARCO: "Cotisants et allocataires de 2024, nombres arrondis, à la notice 2026 "
    + "de la CARCO.",
  CNAV_COMPTES: "Retraités en paiement au 31 décembre 2025, aux états financiers "
    + "2025 de la Cnav, qui sert leurs pensions.",
  PAP: "Cotisants et pensionnés, aux projets annuels de performances de la "
    + "mission « Régimes sociaux et de retraite », jusqu'à celui de 2027.",
  PAP_PENSIONS: "Allocataires au 1er juillet, aux projets annuels de "
    + "performances du compte « Pensions », de 2023 à 2027.",
  CTC_NC: "Cotisants et pensionnés, réversions comprises, aux rapports de la "
    + "chambre territoriale des comptes de la Nouvelle-Calédonie, d'après la "
    + "caisse ; 2024 n'y est pas. Source cherchée pour la suite : les rapports "
    + "d'activité de la CLR.",
  SRE: "Pensions de droit direct au 31 décembre, aux statistiques du Service "
    + "des retraites de l'État.",
  CGE: "Actifs affiliés et allocataires directs au 31 décembre 2023, la "
    + "dernière évaluation du régime, au compte général de l'État de 2025.",
  IEOM: "Emplois déclarés à la CPSWF au 30 juin, sans les fonctionnaires de "
    + "l'État, et retraités de l'année, aux rapports annuels économiques de "
    + "l'IEOM, 2021 à 2025, d'après la CPSWF.",
  CDC: "Actifs qui cotisent et pensions en paiement au 31 décembre, au "
    + "rapport d'activité annuel de la Caisse des dépôts sur le fonds, de 2018 "
    + "à 2021. "
    + "Source cherchée pour la suite : un rapport d'après 2021.",
  ASSEMBLEE_NATIONALE: "Pensionnés au 31 décembre 2025, au rapport de la "
    + "commission des comptes de l'Assemblée nationale.",
  PERSONNEL_AN: "Fonctionnaires en activité au 31 décembre 2025, au projet "
    + "annuel de performances 2027 des pouvoirs publics ; retraités le même "
    + "jour, au rapport de la commission des comptes de l'Assemblée nationale.",
  QUESTEURS: "Bénéficiaires, veuves, veufs et orphelins compris, aux rapports des "
    + "Questeurs sur les comptes de l'Assemblée nationale, jusqu'à celui de 2025.",
  SENAT: "Pensionnés au 31 décembre, au rapport du Sénat sur ses comptes de 2025.",
};

/** Les sources d'un régime que compte sa caisse : celle de sa tête et, quand sa
 * courbe vient d'ailleurs, celle de sa courbe. */
function sourcesDesEffectifs(ident, c) {
  return [[c.source, PRECISIONS_DE_TETE[ident]], [c.source_de_la_courbe]]
    .filter(([source]) => SOURCE_DES_EFFECTIFS[source])
    .map(([source, precision]) => (
      `<p class="caisse-note">${SOURCE_DES_EFFECTIFS[source]}${precision || ""}</p>`)).join("");
}

function demographieDeLaCaisse(ident, c) {
  const d = c.demographie;
  if (d && d.annees.length === 1) {
    return `<p>Une seule année relevée, ${d.annees[0]} : la série viendra des `
      + `rapports des années d'avant.</p>${sourcesDesEffectifs(ident, c)}`;
  }
  if (!d || d.annees.length < 2) return "";
  const plusGrand = Math.max(...d.cotisants, ...d.retraites);
  const enMillions = plusGrand >= 2e6;
  // Sous mille, des personnes : en milliers, la CRCFE lisait « 0,0 ».
  const enPersonnes = plusGrand < 1e3;
  const echelle = enMillions ? 1e6 : enPersonnes ? 1 : 1e3;
  const decimales = enPersonnes || plusGrand / echelle >= 20 ? 0 : 1;
  const mots = motsDesEffectifs(ident, c);
  const tete = sourcesDeLaTete(ident, c);
  const titre = (mot) => mot[0].toUpperCase() + mot.slice(1);
  // Des cotisants que personne ne publie n'ont pas de courbe : à zéro, elle
  // dirait qu'il n'y en a aucun (le régime rural de Polynésie).
  const cotisantsPublies = d.cotisants.some((v) => v !== null);
  const series = [
    ...(cotisantsPublies ? [new g.Serie(titre(mots.cotisants),
      d.cotisants.map((v) => v / echelle), "var(--actuel)")] : []),
    new g.Serie(titre(mots.retraites), d.retraites.map((v) => v / echelle), "var(--liberal)"),
  ];
  const repere = c.observe_jusqu_en && d.annees[0] <= c.observe_jusqu_en
    ? c.observe_jusqu_en : null;
  const source = c.source === "CNAVPL"
    ? `<p class="caisse-note">${tete ? "Courbe : cotisants" : "Cotisants"} et `
      + "allocataires de droit direct de la "
      + "section au régime de base, hors micro-entrepreneurs et conjoints "
      + "collaborateurs, au recueil statistique de la CNAVPL."
      + `${ident === "cipav" ? " En 2025, avec les "
        + "micro-entrepreneurs, 352 555 cotisants pour 187 062 retraités, soit 1,9 pour un." : ""}</p>`
    : c.source === "CCSS" && !tete
      ? "<p class=\"caisse-note\">Cotisants, et bénéficiaires d'une pension de "
        + "vieillesse, de droit direct ou de réversion, au rapport à la "
        + "Commission des comptes de la Sécurité sociale.</p>"
      : sourcesDesEffectifs(ident, c);
  const projetee = c.observe_jusqu_en && !repere
    ? "<p class=\"caisse-note\">Toute cette courbe est une projection du COR.</p>" : "";
  const courbes = cotisantsPublies ? `${titre(mots.cotisants)} et ${mots.retraites}`
    : titre(mots.retraites);
  return tete + source + projetee + g.graphique(
    `${courbes}, de ${d.annees[0]} à ${d.annees[d.annees.length - 1]}`,
    d.annees, series, enMillions ? "millions" : enPersonnes ? "personnes" : "milliers",
    false, decimales, true,
    repere, repere ? "projection du COR" : "",
  );
}

/** Les retraités que compte une série de pensions, quand sa fiche en a deux. */
const RETRAITES_DE_LA_SERIE = {
  civils: "Fonctionnaires civils",
  militaires: "Militaires",
  salaries: "Salariés seuls",
  avec_independants: "Salariés et indépendants",
};

/** Ce qu'une fiche ajoute à sa pension moyenne. */
const PRECISIONS_DE_PENSION = {
  cnav: " Depuis 2019, la DREES y compte aussi les artisans et les commerçants : "
    + "les deux séries ne se suivent pas.",
  msa_exploitants: " Avant 2016, les retraités d'outre-mer n'y sont pas.",
  // Article L. 732-63 du code rural. Une moyenne de 100 € par mois pour 208 000
  // personnes, disait le Gouvernement, sur 625 000 retraités : 33 € des 41 du bond.
  msa_rco: " Le bond de 2021 vient surtout de la garantie des chefs "
    + "d'exploitation, portée de 75 à 85 % du Smic net agricole le "
    + "1er novembre 2021.",
  // La liquidation unique des régimes alignés, documentation de l'enquête, p. 34.
  msa_salaries: " Depuis juillet 2017, qui a cotisé comme salarié agricole et "
    + "comme salarié du privé ou indépendant reçoit une seule pension de base, "
    + "d'une seule caisse : la moyenne en monte.",
  rafp: " Ce sont les rentes seules, sans les capitaux versés en une fois.",
};

/**
 * La pension moyenne que verse la caisse, d'année en année (Gilles, 26 décembre
 * 2026) : l'enquête de la DREES. En trait plein, prix déduits, en euros de la
 * dernière année ; en tirets, en euros de chaque année.
 */
function pensionDeLaCaisse(ident, c) {
  const p = c.pension_moyenne;
  if (!p) return `<p>${PAS_ENCORE_RELEVE.pension}</p>`;
  const series = p.series.map((serie, rang) => {
    const connus = serie.courants.flatMap((v, i) => (v === null ? [] : [i]));
    return { ...serie, nom: RETRAITES_DE_LA_SERIE[serie.qui],
      premier: connus[0], dernier: connus[connus.length - 1],
      couleur: rang ? "var(--liberal)" : "var(--actuel)" };
  });
  const enEuros = (serie, i) => g.euros(serie.courants[i])
    + (p.annees[i] === p.euros_de ? ""
      : `, soit ${g.euros(serie.constants[i])} en euros de ${p.euros_de}`);
  // La série qui court encore d'abord, celle qui s'est arrêtée ensuite.
  const phrases = [...series].sort((a, b) => b.dernier - a.dernier).map((serie) => {
    const [montant, ...soit] = enEuros(serie, serie.dernier).split(", ");
    return `<p>${serie.nom ? `${serie.nom} : ` : ""}${montant} bruts par mois en moyenne `
      + `fin ${p.annees[serie.dernier]}${soit.length ? `, ${soit}` : ""}. `
      + `Fin ${p.annees[serie.premier]}, c'était ${enEuros(serie, serie.premier)}.</p>`;
  }).join("");
  const champ = ident === "cssm_mayotte"
    ? "Pension du 31 décembre de tous les bénéficiaires, réversion comprise : la "
      + "DREES ne publie rien d'autre pour Mayotte"
    : "Pension du 31 décembre, sans réversion ni majoration pour trois enfants";
  const plusGrand = Math.max(...series.flatMap((s) => [...s.courants, ...s.constants]));
  const de = (serie, euros) => (serie.nom ? `${serie.nom}, en ${euros}`
    : `En ${euros}`);
  return phrases
    + "<p>C'est la pension de ce seul régime : un retraité en touche souvent "
    + `plusieurs. Tous régimes réunis, la moyenne est de ${g.euros(p.tous_regimes)}.</p>`
    + `<p class="caisse-note">${champ}.${PRECISIONS_DE_PENSION[ident] || ""} `
    + "Source : l'enquête de la DREES auprès des caisses, et les prix de "
    + "décembre de l'INSEE.</p>"
    + g.graphique(
      `Pension moyenne, de ${p.annees[0]} à ${p.annees[p.annees.length - 1]}`, p.annees,
      series.flatMap((s) => [
        new g.Serie(de(s, `euros de ${p.euros_de}`), s.constants, s.couleur),
        new g.Serie(de(s, "euros de chaque année"), s.courants, s.couleur, true, "en tirets"),
      ]), "euros bruts par mois", false, 0, true, null, "", [], "Année", null, "",
      plusGrand < 200 ? 1 : 0,
    );
}

/**
 * Les réserves de la caisse, fin d'année, de 2012 à 2025 (6 décembre 2026) :
 * le tableau des réserves de chaque rapport annuel du COR. Fin 2018 n'est
 * publiée nulle part : la courbe passe de 2017 à 2019 d'un trait.
 */
function reservesDeLaCaisse(c) {
  const h = c.historique_reserves;
  if (!h || h.annees.length < 2) return "";
  const decimales = Math.max(...h.montants_md) < 20 ? 1 : 0;
  return g.graphique(
    `Réserves, de ${h.annees[0]} à ${h.annees[h.annees.length - 1]}, fin d'année`,
    h.annees, [new g.Serie("Réserves", h.montants_md, "var(--actuel)")],
    "milliards d'euros", false, decimales, false,
  );
}

/**
 * Les recettes et les dépenses de la caisse, d'année en année (6 décembre
 * 2026) : celles du COR de juin 2024, en milliards d'euros de 2023, observées
 * jusqu'en 2023 puis projetées à législation inchangée. Les recettes
 * comprennent ce que l'État ou d'autres caisses versent à l'équilibre.
 */
function comptesDeLaCaisse(c) {
  const k = c.comptes;
  if (!k || k.annees.length < 2) return "";
  const plusGrand = Math.max(...k.depenses, ...k.ressources);
  const decimales = plusGrand < 2 ? 2 : plusGrand < 20 ? 1 : 0;
  const repere = k.annees[0] <= DERNIERE_ANNEE_OBSERVEE_COR ? DERNIERE_ANNEE_OBSERVEE_COR : null;
  return g.graphique(
    `Recettes et dépenses, de ${k.annees[0]} à ${k.annees[k.annees.length - 1]}`,
    k.annees, [
      new g.Serie("Recettes", k.ressources, "var(--actuel)"),
      new g.Serie("Dépenses", k.depenses, "var(--liberal)"),
    ], "milliards d'euros de 2023", false, decimales, true,
    repere, repere ? "projection du COR" : "",
  );
}

/**
 * Ce qu'une fiche ne sait pas encore, pour un régime que le COR ne suit pas
 * (Gilles, 7 décembre 2026) : la fiche le dit, plutôt que de se taire ou de
 * laisser croire à un zéro.
 */
const PAS_ENCORE_RELEVE = {
  financement: "D'où vient son argent n'est pas encore relevé : le COR ne le "
    + "publie pas pour ce régime.",
  reserves: "Ses réserves ne sont pas encore relevées une à une : le COR "
    + "compte ensemble celles des dix caisses de libéraux.",
  reservesHorsCor: "Ses réserves ne sont pas encore relevées : le COR ne les "
    + "publie pas pour ce régime.",
  // Le COR suit cette caisse, et son tableau n'a pas de ligne pour elle.
  reservesDuCor: "Le COR ne lui compte pas de réserves fin 2025 (rapport de "
    + "juin 2026, tableau 2.3).",
  pension: "Sa pension moyenne n'est pas encore relevée : la DREES ne la "
    + "publie pas pour ce régime.",
  comptes: "Ses recettes et ses dépenses ne sont pas encore relevées : le COR "
    + "ne les publie pas pour ce régime.",
};

/**
 * Ce qu'est une fiche qui ne décrit pas un régime en cours (`role`, au bloc
 * `caisse` du régime) : le titre de la page en fait le compte.
 */
const ROLES_DES_FICHES = {
  ferme: "Régime fermé, qui verse ses dernières pensions.",
  renvoi: "Fiche annexe : une affiliation, dont la pension vient d'un autre régime.",
  part: "Fiche annexe : une part d'un autre régime.",
  prestation: "Fiche annexe : une prestation voisine de la retraite.",
};

/** Le nom de chaque organisme, et de celui à qui il confie sa gestion. */
function organismesEnClair(codes, gestionnaires) {
  const nomDe = (code) => gestionnaires[code]?.nom ?? code;
  return (codes || []).map((code) => {
    const operateur = gestionnaires[code]?.operateur;
    return operateur
      ? `${nomDe(code)}, gestion confiée à : ${nomDe(operateur)}`
      : nomDe(code);
  }).join(" ; ");
}

/** Ce que le simulateur fait d'un régime, selon sa couverture à l'inventaire. */
const CE_QUE_LE_SIMULATEUR_CALCULE = {
  modelise: "Le simulateur calcule la pension de ce régime, à toutes les époques.",
  partiel: "Le simulateur calcule ce régime en partie.",
  routage: "Le simulateur le calcule par un autre régime.",
  a_modeliser: "Le simulateur ne le calcule pas encore.",
  prestation: "Le simulateur calcule cette prestation, servie à côté de la pension.",
  hors_champ: "Le simulateur ne le calcule pas.",
};

/**
 * La situation qu'une fiche propose de simuler, quand elle n'en dit rien
 * (`exemple`, au bloc `caisse`) : une carrière entière sous le premier métier
 * du régime. `tests/test_du_resultat_aux_fiches.py` vérifie que son régime y
 * sert une pension.
 */
const EXEMPLE_D_OFFICE = { naissance: 1970, debut: 22, age: 64, salaire: 2800, primes: 0 };

/** Ce que le simulateur calcule du régime, et un lien vers une situation. */
function simulateurDeLaFiche(t, ligne, statuts) {
  const phrase = CE_QUE_LE_SIMULATEUR_CALCULE[ligne.couverture]
    + (t.simulateur ? ` ${echapper(t.simulateur)}` : "");
  const statut = ligne.statuts[0];
  const calcule = ["modelise", "partiel", "routage"].includes(ligne.couverture);
  if (!calcule || !statut || t.exemple === false) return `<p>${phrase}</p>`;
  const e = { ...EXEMPLE_D_OFFICE, ...t.exemple };
  // Le mois qui suit l'anniversaire : né un 1er janvier, on part le 1er février.
  const requete = new URLSearchParams({
    unite_revenu: "euros_mois", naissance: `${e.naissance}-01-01`,
    debut: `${e.naissance + e.debut}-01-01`, liquidation: `${e.naissance + e.age}-02-01`,
    statut, salaire: e.salaire, ...(e.primes ? { primes: e.primes } : {}),
  }).toString();
  return `<p>${phrase}</p><p><a class="caisse-exemple" `
    + `href="${echapper(g.lienAvecRequete("/simuler", requete))}">Simuler une carrière : `
    + `${echapper(statuts[statut].libelle)}, naissance en ${e.naissance}, départ à ${e.age} ans</a></p>`;
}

function ficheDeLaCaisse(ident, c, t, gerePar, simulateur) {
  // Une réserve absente des données n'est pas une réserve nulle (22 décembre
  // 2026) : « Aucune » ne se dit que d'un montant publié à zéro. Un régime qui
  // verse au pot d'un plus grand dit les réserves de celui-ci.
  const r = c.reserves;
  const reserves = !r
    ? t.reserves || (c.source === "CNAVPL" ? PAS_ENCORE_RELEVE.reserves
      : c.source === "COR" ? PAS_ENCORE_RELEVE.reservesDuCor
        : PAS_ENCORE_RELEVE.reservesHorsCor)
    : (!r.montant_md ? "Aucune réserve"
      : `${r.montant_md < 1 ? `${g.nombre(r.montant_md * 1000, 0)} millions d'euros`
        : `${g.nombre(r.montant_md, 1)} milliards d'euros`} de réserves`)
      + ` fin ${r.annee || 2025}${r.mois ? `, soit ${r.mois} mois de pensions` : ""}.`;
  const question = (rang, titre, corps) => `<div class="caisse-question">`
    + `<h3><span>${rang}</span>${titre}</h3>${corps}</div>`;
  return g.depliant(t.nom, `<p class="caisse-pour">${t.pour}</p>`
    + `<p class="caisse-note">Géré par : ${echapper(gerePar)}.`
    + `${t.role ? ` ${ROLES_DES_FICHES[t.role]}` : ""}`
    + `${t.reunit ? ` Réunit plusieurs régimes : ${t.reunit}.` : ""}</p>`
    + question(1, "Qui paie pour qui ?", personnagesDeLaCaisse(ident, c, t))
    + question(2, "Comment on gagne des droits",
      `<p class="caisse-mode">Compte en <b>${t.mode}</b></p><p>${t.droits}</p>`)
    + question(3, "Comment la pension est calculée",
      `<p>${t.calcul}</p>${c.point ? rendementDuPoint(c.point) : ""}`)
    + question(4, `D'où vient son argent${c.financement ? `, sur 100 € en ${c.annee_financement}` : ""}`,
      `${c.financement ? billetDeLaCaisse(c) + (t.argent ? `<p>${t.argent}</p>` : "")
        : `<p>${t.argent || PAS_ENCORE_RELEVE.financement}</p>`}`
      + `<p>${reserves}</p>${reservesDeLaCaisse(c)}`)
    + question(5, "Qui décide", `<p>${t.decide}</p>`)
    + `<p class="caisse-fait"><b>À retenir</b>${t.fait(c)}</p>`
    + question(6, "Combien de cotisants et de retraités, d'année en année",
      c.retraites === null ? `<p>${t.effectifsManquent || ""}</p>`
        : demographieDeLaCaisse(ident, c))
    + question(7, "Quelle pension elle verse, d'année en année", pensionDeLaCaisse(ident, c))
    + question(8, "Combien elle encaisse et dépense, d'année en année",
      c.comptes ? comptesDeLaCaisse(c) : `<p>${PAS_ENCORE_RELEVE.comptes}</p>`)
    + question(9, "Ce que le simulateur en calcule", simulateur)
    + textesDeLaCaisse(t), `caisse-${ident}`);
}

/**
 * Les lignes de l'inventaire qui ne servent aucune pension, et le texte qui
 * le dit : la carte des régimes les passe.
 */
const SANS_PENSION = {
  cotisants_solidarite: "code rural et de la pêche maritime, L. 731-23 : une "
    + "cotisation de solidarité, due sous le seuil d'affiliation de L. 722-5, "
    + "qui n'ouvre aucun droit à pension",
};

/**
 * La caisse qui gère le régime d'une bulle (Gilles, 7 décembre 2026 : la
 * carte montre des régimes, chacun avec sa caisse) : le gestionnaire que
 * l'inventaire lui donne, par son sigle quand son nom en porte un ; `gerePar`
 * abrège, dans le texte d'une caisse, un nom sans sigle trop long pour la bulle,
 * ou nomme le service qui gère pour l'État (le SRE, décret n° 2009-1052).
 */
function caisseDuRegime(code, inventaire, gestionnaires) {
  const ligne = (inventaire || []).find((l) => l.code === code);
  const noms = ((ligne && ligne.gestionnaires) || []).map((g) => {
    const nom = (gestionnaires[g] && gestionnaires[g].nom) || g;
    const sigle = nom.match(/\(([^)]+)\)/);
    return sigle ? sigle[1] : nom;
  });
  return noms.join(" et ");
}

/**
 * Le régime d'aujourd'hui qui répond d'un régime du résultat, et sa fiche
 * (action 196, 23 décembre 2026) : lui-même quand il a une fiche, sinon le
 * premier de sa chaîne de repreneurs (`integre_dans`) qui en a une — la
 * Cancava mène au régime général par le RSI. Le résultat du simulateur nomme
 * chaque régime par là, et y range les anciens sous celui qui les a repris.
 */
function fichesDesRegimes(contexte) {
  const { inventaire = [], gestionnaires = {}, bulles_des_caisses: textes = {} } = contexte.paquet;
  const lignes = new Map(inventaire.map((l) => [l.code, l]));
  const idents = new Map(Object.entries(textes).map(([ident, t]) => [t.regime, ident]));
  const catalogue = contexte.simulateur().catalogue;
  const rangs = new Map([...catalogue].map((regime, rang) => [regime.code, rang]));
  const dAujourdhui = (code) => {
    let courant = code;
    for (let garde = 0; garde <= lignes.size && courant; garde += 1) {
      if (idents.has(courant)) return courant;
      courant = lignes.get(courant)?.integre_dans;
    }
    return code;
  };
  const nom = (code) => echapper(catalogue.contient(code) ? catalogue.obtenir(code).nom : code);
  /** Le nom de sa bulle, le plus court : « SNCF », « Libéraux ». */
  const court = (code) => {
    const texte = textes[idents.get(dAujourdhui(code))];
    return texte ? echapper(texte.court) : nom(code);
  };
  /**
   * Le nom du régime, lié à sa fiche, et sa caisse, ou qui l'a repris. Quand
   * la ligne réunit d'anciens régimes (`parts`) sans le sien, elle dit lesquels
   * il a repris : on n'y a jamais cotisé à lui-même.
   */
  const lie = (code, parts = [code]) => {
    const chef = dAujourdhui(code);
    const ident = idents.get(chef);
    if (!ident) return nom(code);
    const texte = textes[ident];
    const caisse = texte.gerePar || caisseDuRegime(chef, inventaire, gestionnaires);
    // Le nom porte souvent le sigle de sa caisse : on ne le dit pas deux fois.
    const sansArticle = echapper(caisse.replace(/^(la|le|les|fédération) /i, ""));
    const suite = chef !== code ? `repris par : ${echapper(texte.court)}`
      : !parts.includes(code) ? `a repris : ${parts.map(nom).join(", ")}`
        : nom(code).toLowerCase().includes(sansArticle.toLowerCase()) ? ""
          : `gestion : ${echapper(caisse)}`;
    return `<a href="${g.lien("/regimes", `caisse-${ident}`)}">${nom(code)}</a>`
      + (suite && ` <small class="discret">${suite}</small>`);
  };
  /**
   * Des codes, rangés sous le régime d'aujourd'hui : `[chef, codes]`. Une
   * part nulle (`vaut`) ne se montre pas à côté d'une autre — la tranche 2
   * de l'Arrco d'un salaire qui ne l'a jamais atteinte.
   */
  const ranger = (codes, vaut = () => true) => {
    const groupes = new Map();
    for (const code of [...codes].sort((a, b) => rangs.get(a) - rangs.get(b))) {
      const chef = dAujourdhui(code);
      groupes.set(chef, [...(groupes.get(chef) ?? []), code]);
    }
    // Un ancien régime seul garde son nom : c'est lui qui a calculé la pension.
    return [...groupes].map(([chef, tous]) => {
      const pleins = tous.filter(vaut);
      const siens = pleins.length > 0 ? pleins : tous.slice(0, 1);
      return [siens.length === 1 ? siens[0] : chef, siens];
    });
  };
  return { nom, court, lie, ranger };
}

/** La somme de montants tels qu'ils S'AFFICHENT, chacun au centime. */
function sommeAffichee(montants) {
  return montants.reduce((total, montant) => total + Number(formatFixe(montant, 2)), 0.0);
}

function regimesDeRetraite(contexte) {
  const donnees = contexte.paquet.caisses;
  const TEXTE = textesDesCaisses(contexte.paquet);
  const gestionnaires = contexte.paquet.gestionnaires || {};
  // Les familles sont celles du menu du simulateur, dans son ordre (22 décembre
  // 2026) ; dans chacune, l'ordre du texte, et non celui, alphabétique, du paquet.
  const familles = Object.keys(FAMILLES_STATUT);
  const idents = familles.flatMap((famille) => Object.keys(TEXTE)
    .filter((ident) => ident in donnees && TEXTE[ident].famille === famille));
  const plusGrande = Math.max(...idents.map((ident) => donnees[ident].retraites || 0));
  const carte = familles.map((famille) => {
    const bulles = idents.filter((ident) => TEXTE[ident].famille === famille)
      .map((ident) => {
        const c = donnees[ident];
        // L'aire du disque suit les retraités ; sous 6 rem, le nom n'y tient
        // pas et s'écrit à côté (22 décembre 2026). Un compte inconnu se
        // dessine vide, d'une taille qui ne dit rien.
        const diametre = c.retraites === null ? 0.9
          : Math.max(0.4, Math.sqrt(c.retraites / plusGrande) * 9.5);
        const grande = diametre > 6;
        // Sous mille, le compte exact : « 0 k » effaçait la Comédie-Française.
        const effectif = c.retraites === null ? null : c.retraites >= 1e6 ? `${g.nombre(c.retraites / 1e6, 1)} M`
          : c.retraites >= 1e3 ? `${g.nombre(c.retraites / 1e3, 0)} k`
            : g.nombre(c.retraites, 0);
        return `<li${grande ? ' class="grande"' : ""}>`
          + `<a class="bulle-caisse${grande ? " grande" : ""}" `
          + `style="--diametre:${g.nombreBrut(diametre, 2)}rem" `
          + `href="${g.lien("/regimes", `caisse-${ident}`)}" data-vers="caisse-${ident}" `
          + `data-regime="${TEXTE[ident].regime}">`
          + (grande ? "" : `<i class="disque${c.retraites === null ? " vide" : ""}"></i>`)
          + `<span><b>${TEXTE[ident].court}</b><small>${effectif === null ? "effectifs ?"
            : c.retraites < 1e3 ? retraitesComptes(c, motsDesEffectifs(ident, c))
              : `${effectif} ${motsDesEffectifs(ident, c).retraites}`}</small>`
          + `<small class="gere-par">gestion : ${echapper(TEXTE[ident].gerePar
            || caisseDuRegime(TEXTE[ident].regime, contexte.paquet.inventaire,
              gestionnaires))}</small></span></a></li>`;
      }).join("");
    return bulles && `<div class="famille-de-caisses"><h2>${FAMILLES_STATUT[famille]}</h2>`
      + `<ul class="bulles">${bulles}</ul></div>`;
  }).join("");
  // Les régimes qui servent encore des pensions et n'ont pas de fiche
  // (Gilles, 7 décembre 2026) : chacun en pastille, par famille de
  // l'inventaire, qui mène à sa ligne dans la liste des régimes.
  const inventaire = contexte.paquet.inventaire || [];
  const enBulle = new Set(idents.map((ident) => TEXTE[ident].regime));
  const vivants = inventaire.filter((l) => (l.extinction ?? null) === null
    && !(l.code in SANS_PENSION));
  const autres = vivants.filter((l) => !enBulle.has(l.code));
  const pastilles = Object.entries(FAMILLES_INVENTAIRE).map(([cle, libelle]) => {
    const siens = autres.filter((l) => l.famille === cle);
    if (!siens.length) return "";
    const items = siens.map((l) => {
      // Le nom sans sa parenthèse, sauf quand deux régimes le partagent.
      const court = l.nom.split(" (")[0];
      const nom = autres.filter((a) => a.nom.split(" (")[0] === court).length > 1 ? l.nom : court;
      const caisse = caisseDuRegime(l.code, inventaire, contexte.paquet.gestionnaires || {});
      return `<li><a class="pastille-regime" href="${g.lien("/regimes", "les-regimes")}" `
        + `data-vers="les-regimes" data-regime="${l.code}">${echapper(nom)}`
        + (caisse ? `<small class="gere-par">gestion : ${echapper(caisse)}</small>` : "")
        + "</a></li>";
    }).join("");
    return `<div class="famille-de-caisses"><h3>${echapper(libelle)}</h3>`
      + `<ul class="pastilles">${items}</ul></div>`;
  }).join("");
  // Repliées : leurs noms dépliés passeraient le budget de lecture de la page,
  // et la caisse de chacune se lit en clair, jamais en infobulle.
  // Tous ont leur fiche depuis le 8 décembre 2026 : plus de liste repliée.
  const autresRegimes = autres.length ? `<div class="autres-regimes">`
    + g.depliant(`Les ${autres.length} autres, sans fiche`, pastilles, "autres-regimes")
    + "</div>" : "";

  // Le titre compte des fiches et dit ce qu'elles sont (Gilles, 22 décembre
  // 2026) : toutes ne décrivent pas un régime en cours.
  const compte = comptesDesRegimes(contexte.paquet);
  const reunissent = idents.filter((ident) => TEXTE[ident].reunit).length;
  const tete = g.affiche(
    "Les régimes de retraite",
    `${compte.fiches} fiches : <span class="cle-texte">${compte.enCours} `
    + `régimes</span>, ${compte.fermes} régimes fermés qui versent leurs dernières pensions et `
    + `${compte.annexes} fiches annexes.`,
    "Chaque disque a la taille de ses retraités : touchez-en un. "
    + "Une fiche annexe décrit une part, un renvoi ou une prestation. "
    + (reunissent ? `${reunissent} fiches réunissent plusieurs petits régimes, sans `
      + "comptes à part. " : "")
    + (autres.length ? `Les ${autres.length} régimes sans fiche, en pastille, `
      + "mènent à l'inventaire. " : "")
    + `<a href="${g.lien("/regimes", "toutes-les-caisses-depliant")}" `
    + 'data-vers="toutes-les-caisses-depliant">Les '
    + `${Object.keys(gestionnaires).length} organismes</a>, plus bas.`,
  );
  const fiches = idents.map((ident) => {
    const t = TEXTE[ident];
    const ligne = inventaire.find((l) => l.code === t.regime);
    return ficheDeLaCaisse(ident, donnees[ident], t,
      t.gerePar || organismesEnClair(ligne.gestionnaires, gestionnaires),
      simulateurDeLaFiche(t, ligne, contexte.paquet.affiliations));
  }).join("\n");
  // Tous les régimes que les fiches recensent, et ce que le modèle en calcule :
  // la liste est fabriquée depuis l'inventaire du paquet, jamais recopiée.
  const regimes = inventaireSection(contexte.paquet.inventaire,
    contexte.simulateur().catalogue, gestionnaires, enBulle);
  const toutes = toutesLesCaisses(contexte.paquet.inventaire, gestionnaires);
  return `
${tete}

${g.tranche(`<div class="carte-des-caisses">${carte}${autresRegimes}</div>`)}

${g.tranche(fiches, true)}

${g.tranche(toutes, true)}

${g.tranche(regimes, true)}

<div class="note">${g.depliant("D'où viennent les chiffres", `<p>Les effectifs
en tête de fiche sont observés, les derniers publiés pour les cotisants et les
retraités d'une même année. D'ordinaire, les cotisants, en moyenne de l'année,
viennent des Comptes de la Sécurité sociale, et les retraités, au 31 décembre,
de l'enquête de la DREES ; sinon, du rapport de la caisse. Un même retraité
figure sur plusieurs fiches quand il touche plusieurs pensions : elles ne
s'additionnent pas. Pensions moyennes : la même enquête, publiée le 26 mai
2026, et les prix de décembre de l'INSEE. Courbes, projections et
financement : compléments du rapport du COR de juin 2024.
Réserves : le tableau de chaque rapport annuel du COR, de 2014 à 2026 (fin
2018 manque ; valeur comptable jusqu'en 2017, de marché ensuite). Points de
2026 : barèmes des caisses. Complémentaires des libéraux : recueil
statistique 2025 de la CNAVPL. Cavimac, Opéra, Comédie-Française et régimes
fermés : rapports à la Commission des comptes de la Sécurité sociale, 2024 à 2026.
RAFP : rapport 2025 de l'ERAFP. IRCEC, CAFAT, CSSM et ASV des médecins :
rapports d'activité de leur caisse. Fonctionnaires de Nouvelle-Calédonie : communiqué de
leur gouvernement du 9 mars 2022. Wallis-et-Futuna : rapports annuels de
l'IEOM, 2021 à 2025. Milieu rural de Polynésie : rapport 2022 de la chambre
territoriale des comptes. Employés de commissaires de justice : notice 2026 de
la CARCO. Chemins de fer secondaires : états financiers 2025 de la Cnav.</p>`, "sources-des-caisses")}
<a href="${g.lien("/simuler")}">Le simulateur</a> calcule votre retraite
caisse par caisse.</div>
`;
}

function saviezVous() {
  const article = (base, id) => `https://www.legifrance.gouv.fr/${base}/article_lc/${id}`;
  const code = (id) => article("codes", id);
  const decret = (id) => article("loda", id);
  const agircTaux = "https://reglementation.agirc-arrco.fr/home/liste-fiche-"
    + "reglementaires/listes-area/liste-de-fiches-reglementaires/"
    + "taux-de-cotisations.html";
  const agircReversion = "https://www.agirc-arrco.fr/particuliers/ma-retraite/"
    + "demander-ma-retraite/la-pension-de-reversion/";
  const l3531 = ["code de la sécurité sociale, art. L. 353-1",
    code("LEGIARTI000047453693")];
  const l38 = ["code des pensions civiles et militaires, art. L. 38",
    code("LEGIARTI000053549564")];

  // Le pourcentage d'appel et la contribution d'équilibre de l'Agirc-Arrco,
  // sous le plafond, depuis le 1er janvier 2019 : de ce qui est versé, seule
  // la part au taux contractuel achète des points.
  const contractuel = 0.062;
  const verse = contractuel * 1.27 + 0.0215;
  // La cotisation vieillesse sur la totalité du salaire, en 2026 : 2,11 %
  // pour l'employeur, 0,40 % pour le salarié.
  const deplafonnee = 0.0211 + 0.004;

  const themes = [
    {
      titre: "Un seuil, et tout bascule",
      chapeau: "Une heure, un point ou un mois de plus font basculer un "
        + "droit.",
      classes: "",
      cartes: [
        {
          nom: "Les 150 heures",
          chiffre: "150 heures",
          phrase: "payées au SMIC valident un trimestre de retraite. 149 heures "
            + "n'en valident aucun.",
          detail: "Code de la sécurité sociale, art. R. 351-9",
          explication: "Quatre trimestres au plus par an : 600 heures au SMIC "
            + "en valident autant qu'une année entière à temps plein.",
          sources: [["code de la sécurité sociale, art. R. 351-9",
            code("LEGIARTI000053335598")]],
        },
        {
          nom: "Le point de trop",
          chiffre: `${g.nombre(5125, 0)} points`,
          phrase: "pour toucher en rente la retraite additionnelle des "
            + `fonctionnaires. Avec ${g.nombre(5124, 0)}, elle est versée d'un coup.`,
          detail: "Décret n° 2004-569 du 18 juin 2004, art. 9",
          explication: "Le RAFP, la retraite que les fonctionnaires acquièrent "
            + "sur leurs primes, se verse sous le seuil en un capital calculé "
            + "sur sa rente.",
          sources: [["décret n° 2004-569, art. 9", decret("LEGIARTI000037483756")]],
        },
        {
          nom: "Le semestre des marins",
          chiffre: "3 mois",
          phrase: "de service en plus valent six mois dans la pension d'un marin. "
            + "Deux mois et demi ne valent rien.",
          detail: "Code des pensions de retraite des marins, art. R. 12",
          explication: "Les services se comptent au semestre : une fraction d'au "
            + "moins trois mois compte pour six, une fraction plus courte est "
            + "négligée.",
          sources: [["code des pensions de retraite des marins, art. R. 12",
            code("LEGIARTI000006791988")]],
        },
      ],
    },
    {
      titre: "Cotiser sans acquérir de droits",
      chapeau: "Une part de ce qu'on verse pour sa retraite n'y ouvre aucun "
        + "droit.",
      classes: "claire",
      cartes: [
        {
          nom: "Le pourcentage d'appel",
          chiffre: g.pourcentage(1 - contractuel / verse, false, 0),
          phrase: "de la cotisation complémentaire d'un salarié payé sous le "
            + "plafond n'achète aucun point de retraite.",
          detail: "Agirc-Arrco, accord du 17 novembre 2017",
          explication: `Sur ${g.pourcentage(verse, false, 2)} du salaire versés, `
            + `${g.pourcentage(contractuel, false, 2)} achètent des points. Le `
            + "reste, un « pourcentage d'appel » de 127 % et une contribution "
            + "d'équilibre, n'ouvre aucun droit.",
          sources: [["Agirc-Arrco, taux de cotisation", agircTaux]],
        },
        {
          nom: "Au-delà du plafond",
          chiffre: g.pourcentage(deplafonnee, false, 2),
          phrase: "du salaire au-dessus du plafond de la sécurité sociale va "
            + "encore à la retraite de base, qui ne compte pas ce salaire.",
          detail: "Code de la sécurité sociale, art. D. 242-4 et R. 351-29",
          explication: "La pension du régime général ne retient le salaire que "
            + `jusqu'au plafond, ${g.euros(4005)} par mois en 2026. La cotisation `
            + "« déplafonnée », 2,11 % pour l'employeur et 0,40 % pour le "
            + "salarié, court au-delà.",
          sources: [
            ["art. D. 242-4", code("LEGIARTI000053302465")],
            ["art. R. 351-29", code("LEGIARTI000053335651")],
            ["arrêté du 22 décembre 2025",
              "https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000053143451"],
          ],
        },
        {
          nom: "L'équilibre technique",
          chiffre: g.pourcentage(0.0035, false, 2),
          phrase: "du salaire, dès le premier euro, pour qui gagne plus que le "
            + "plafond, sans un seul point de retraite en échange.",
          detail: "Agirc-Arrco, accord du 17 novembre 2017",
          explication: "Cette contribution d'équilibre technique, 0,21 % pour "
            + "l'employeur et 0,14 % pour le salarié, est « non génératrice de "
            + "droits ».",
          sources: [["Agirc-Arrco, taux de cotisation", agircTaux]],
        },
      ],
    },
    {
      titre: "Un même deuil, trois règles",
      chapeau: "La pension de réversion dépend de la caisse du défunt.",
      classes: "",
      cartes: [
        {
          nom: "Trois taux",
          chiffre: "54, 60 ou 50 %",
          phrase: "de la pension du défunt, selon sa caisse, sous des "
            + "conditions d'âge et de ressources différentes.",
          detail: "Code de la sécurité sociale, art. D. 353-1 ; Agirc-Arrco ; "
            + "code des pensions, art. L. 38",
          explication: "Régime général : 54 %, à partir de 55 ans, sous plafond "
            + "de ressources. Agirc-Arrco : 60 %, à partir de 55 ans, sans "
            + "plafond. Fonction publique de l'État : 50 %, sans condition "
            + "d'âge ni de ressources.",
          sources: [
            ["art. D. 353-1", code("LEGIARTI000053356066")],
            ["art. D. 353-3", code("LEGIARTI000020090020")],
            ["art. L. 353-1", l3531[1]],
            ["Agirc-Arrco", agircReversion],
            l38,
          ],
          classes: "long",
        },
        {
          nom: "Le PACS",
          chiffre: "0 €",
          phrase: "de réversion pour un partenaire de PACS ou un concubin, même "
            + "après trente ans de vie commune.",
          detail: "Code de la sécurité sociale, art. L. 353-1 ; Agirc-Arrco ; "
            + "code des pensions, art. L. 38",
          explication: "Les textes ne connaissent que le « conjoint » : seul le "
            + "mariage ouvre la réversion, au régime général, à l'Agirc-Arrco "
            + "et dans la fonction publique.",
          sources: [l3531, ["Agirc-Arrco", agircReversion], l38],
        },
        {
          nom: "Le remariage",
          chiffre: "Se remarier",
          phrase: "fait perdre la réversion de l'Agirc-Arrco et celle de l'État, "
            + "pas celle du régime général.",
          detail: "Code des pensions civiles et militaires, art. L. 46 ; "
            + "Agirc-Arrco ; code de la sécurité sociale, art. L. 353-1",
          explication: "L'État la retire aussi pour un « concubinage notoire », "
            + "et la rend si la nouvelle union prend fin. Au régime général, les "
            + "revenus du nouveau ménage ne comptent que pour le plafond de "
            + "ressources.",
          sources: [
            ["code des pensions civiles et militaires, art. L. 46",
              code("LEGIARTI000025076807")],
            ["Agirc-Arrco", agircReversion],
            l3531,
          ],
          classes: "long",
        },
      ],
    },
    {
      titre: "Chaque caisse a son histoire",
      chapeau: "Chaque métier, chaque époque a laissé des règles qui "
        + "coexistent encore.",
      classes: "claire",
      cartes: [
        {
          nom: "L'Opéra de Paris",
          chiffre: "40 ans",
          phrase: "est l'âge où un artiste du ballet de l'Opéra de Paris peut "
            + "toucher sa pension.",
          detail: "Décret n° 68-382 du 5 avril 1968, art. 6",
          explication: "Les artistes des chœurs peuvent partir à 57 ans, les "
            + "musiciens à 60, la plupart des autres personnels à 62.",
          sources: [["décret n° 68-382, art. 6", decret("LEGIARTI000029135150")]],
        },
        {
          nom: "Colbert",
          chiffre: "1673",
          phrase: "est l'année où Colbert fonde le fonds des invalides de la "
            + "marine, dont la caisse des marins tient encore son nom.",
          detail: "Enim, « Notre histoire »",
          explication: "La pension des marins date de 1689. Elle se calcule "
            + "toujours sur un salaire forfaitaire, fixé pour vingt catégories "
            + "de fonctions à bord.",
          sources: [
            ["Enim, « Notre histoire »", "https://www.enim.eu/lenim/notre-histoire"],
            ["décret n° 52-540, art. 1", decret("LEGIARTI000044510001")],
          ],
        },
        {
          nom: "Les TUC",
          chiffre: "2023",
          phrase: "est l'année où les TUC des années 1980 ont commencé à compter "
            + "pour la retraite.",
          detail: "Code de la sécurité sociale, art. L. 351-3 et R. 351-12",
          explication: "Depuis le 1er septembre 2023, ces stages, dont l'État "
            + "payait les cotisations, valident des trimestres.",
          sources: [
            ["art. L. 351-3, 9°", code("LEGIARTI000053279221")],
            ["art. R. 351-12", code("LEGIARTI000054167657")],
          ],
        },
      ],
    },
  ];

  const lien = ([libelle, adresse]) => `<a href="${adresse}">${libelle}</a>`;
  const sections = themes.map((theme, rang) => {
    const cartes = theme.cartes.map((carte) => cartePartage(
      carte.nom,
      "Le saviez-vous ?",
      carte.chiffre,
      carte.phrase,
      carte.detail,
      [theme.classes, carte.classes || ""].join(" ").trim(),
      // Replié : la carte se lit d'un coup d'œil, et sa référence est déjà
      // dans l'image. Qui doute ouvre, lit la règle en clair et suit le lien.
      `<details class="source">${g.sommaire("Ce que dit le texte")}`
        + `<p>${carte.explication} Le texte : `
        + `${carte.sources.map(lien).join(" ; ")}.</p></details>`,
    )).join("");
    // LE TITRE DU THÈME PREND LA PREMIÈRE CASE DE LA GRILLE. Les cartes vont
    // deux par ligne, et trois cartes laissaient une case vide sous chaque
    // thème ; le titre la comble, à côté de la première carte, et la grille se
    // lit en deux lignes pleines. Sur un téléphone, il reste au-dessus.
    // Chaque thème est une tranche de la page, une sur deux sur le ton
    // d'appui (action 189, étape 5).
    return `<section class="theme tranche${rang % 2 ? " alt" : ""}">`
      + "<div class=\"cartes\" data-partage-ici>"
      + `<div class="intro"><h2>${theme.titre}</h2>`
      + `<p class="chapeau">${theme.chapeau}</p></div>${cartes}</div></section>`;
  }).join("\n");

  const tete = g.affiche(
    "Le saviez-vous ?",
    "Douze règles du système actuel, "
    + '<span class="cle-texte">textes à l\'appui.</span>',
    "Chaque carte cite la loi qui la fonde, telle qu'elle s'applique au 4 "
    + "octobre 2026. Un bouton suffit pour la partager.",
  );

  return `
${tete}

${sections}

<div class="note"><strong>Notre proposition.</strong> Un compte à votre nom,
en euros, où chaque cotisation est inscrite : 1 € cotisé, les mêmes droits
pour tous.
Pas de trimestres, pas de barèmes, pas de surprise.
<a href="${g.lien("/")}">Le programme</a> le détaille, et
<a href="${g.lien("/simuler")}">le simulateur</a> l'applique à votre
carrière.</div>
`;
}

/**
 * Le libellé de chaque scénario, dans l'ordre des barres.
 *
 * « Ce que vous avez cotisé » plutôt que « Compte notionnel » : sur Simuler,
 * la carrière affichée est celle du lecteur, et l'écart entre les barres 2 et
 * 3 est exactement ce que son employeur verse. Cas types et Coût gardent la
 * forme impersonnelle de LIBELLES_SYSTEMES.
 */
function titresScenarios(saisie) {
  return [
    ["actuel", "1. Système de répartition actuel"],
    ["notionnel_retroactif",
      "2. Ce que vous avez cotisé, part salariale seule"],
    ["notionnel_retroactif_employeur",
      "3. Ce que vous avez cotisé, part salariale + patronale"],
    ["notionnel_liberal", "4. La proposition du Parti libéral français"],
  ];
}

/**
 * Courbe de survie EXACTEMENT celle dont le coefficient a été tiré.
 *
 * Le sexe et le type de table se relisent sur le libellé que porte le
 * coefficient, plutôt que d'être recalculés depuis les paramètres : deux
 * chemins de décision pour une seule table finiraient par diverger, et le
 * graphique annoncerait alors une espérance de vie qui ne serait pas celle
 * ayant servi à diviser le capital. La mortalité est celle du simulateur de
 * la simulation (`parametres`), non celle du simulateur par défaut : sous une
 * hypothèse d'espérance de vie basse ou haute, la courbe serait sinon celle
 * de la centrale, et non celle du diviseur.
 */
function courbeDeSurvie(contexte, carriere, table, parametres) {
  const sexe = table.startsWith("unisexe") ? null : table.split("_")[0];
  const generation = table.endsWith("_generation");
  return contexte.simulateur(parametres).mortalite.courbe(
    carriere.age_liquidation || 0.0,
    carriere.anneeLiquidation + (carriere.moisLiquidation - 1) / 12,
    sexe, generation,
  );
}

/**
 * Part encore en vie ``duree`` années après la liquidation.
 *
 * Conditionnelle au fait d'être vivant AU DÉPART : la courbe part de 1 à l'âge
 * de liquidation. Ce n'est donc pas une part de la génération née la même année
 * — celle-là a déjà perdu des siens avant la retraite —, et la page dit « de
 * ceux qui partent à tel âge », non « de la génération ».
 *
 * Interpolée entre deux âges entiers : l'espérance de vie tombe rarement sur un
 * anniversaire, et arrondir la durée à l'année déplacerait le chiffre cité d'un
 * point ou deux.
 */
function partVivante(survie, duree) {
  if (duree <= 0) return 1.0;
  const rang = Math.floor(duree);
  if (rang + 1 >= survie.length) return survie.length ? survie[survie.length - 1] : 0.0;
  const fraction = duree - rang;
  return survie[rang] * (1 - fraction) + survie[rang + 1] * fraction;
}

/**
 * Le scénario du modèle derrière chaque barre des résultats. Les clés sont
 * celles des classes CSS, qui ne portent pas les noms du modèle ; elles se
 * rencontrent ici et nulle part ailleurs.
 */
const SCENARIOS_DES_BARRES = {
  actuel: "actuel",
  retroactif: "notionnel_retroactif",
  "retroactif-employeur": "notionnel_retroactif_employeur",
  liberal: "notionnel_liberal",
};

/**
 * Ce que les comptes financent de chacun des quatre montants affichés.
 *
 * Le coefficient d'équilibre ne dépend pas de la carrière — c'est une grandeur
 * du SYSTÈME, un rapport de masses. De la carrière, il ne prend que deux
 * choses : l'année du départ, et la courbe de survie qui dit combien de temps
 * la pension sera servie. C'est donc la même table pour tout le monde, lue à
 * des dates différentes.
 *
 * Vide quand le départ précède les comptes du COR, qui commencent en 2002 :
 * afficher un coefficient tiré d'années postérieures au départ, sous un montant
 * qui est celui du premier mois de retraite, ferait dire à la page ce qu'aucun
 * compte ne dit.
 *
 * POUR UN RETRAITÉ, LA LECTURE COMMENCE AUJOURD'HUI. Le montant affiché est sa
 * pension d'aujourd'hui, et ce que les comptes en financent se lit sur les
 * années qui lui restent, pas sur celles qu'il a déjà touchées : la fenêtre part
 * de l'année courante, et chaque année pèse la part des partants encore en vie
 * — la même courbe, prise où il en est.
 */
function financements(contexte, comparaison) {
  const carriere = comparaison.carriere;
  const bilan = contexte.bilan();
  // Pour un retraité, la lecture commence aujourd'hui : le montant affiché est
  // sa pension d'aujourd'hui, et les années qu'il a déjà touchées sont passées.
  const debut = comparaison.aujourd_hui !== null
    ? Math.max(carriere.anneeLiquidation, comparaison.parametres.annee_courante)
    : carriere.anneeLiquidation;
  if (debut < bilan.premiereAnnee) return {};
  const table = comparaison.notionnel_retroactif.conversion.table;
  // Le poids d'une année est la part des partants encore en vie EN SON
  // MILIEU : une pension servie du 1er janvier au 31 décembre l'est à une
  // population qui décroît pendant l'année. Une courbe PAR DÉPART : celui de
  // la proposition peut être reporté à son âge légal.
  const poidsParDepart = new Map();
  const resultat = {};
  for (const [cle, scenario] of Object.entries(SCENARIOS_DES_BARRES)) {
    const depart = comparaison.carriereDe(scenario);
    if (!poidsParDepart.has(depart)) {
      // Pour un retraité, la lecture commence aujourd'hui : le montant affiché
      // est sa pension d'aujourd'hui, et les années déjà touchées sont passées.
      const debutDepart = comparaison.aujourd_hui !== null
        ? Math.max(depart.anneeLiquidation, comparaison.parametres.annee_courante)
        : depart.anneeLiquidation;
      const ecoule = debutDepart - depart.anneeLiquidation;
      const survie = courbeDeSurvie(contexte, depart, table, comparaison.parametres);
      const poids = [];
      for (let rang = 0; rang < Math.max(survie.length - 1 - ecoule, 0); rang += 1) {
        poids.push(partVivante(survie, ecoule + rang + 0.5));
      }
      poidsParDepart.set(depart, [debutDepart, poids]);
    }
    const [debutDepart, poids] = poidsParDepart.get(depart);
    const part = financer(bilan, bilan.assiette, scenario, debutDepart, poids);
    if (part !== null) resultat[cle] = part;
  }
  return resultat;
}

/**
 * La clause que la glose gagne : ce que les comptes en financent.
 *
 * Écrite dans les deux sens, parce que le coefficient se lit dans les deux —
 * un manque sous un, une marge au-dessus. La marge n'est jamais convertie en
 * euros : elle dit qu'un système AURAIT DE QUOI servir davantage, pas qu'il
 * servirait davantage, et la différence est tout ce qui sépare un fait d'une
 * promesse.
 */
export function gloseFinancement(finance) {
  if (finance === null || finance === undefined) return "";
  if (finance.manque > 0) {
    const decimales = decimalesHorsDeUn(finance.coefficient) - 2;
    return ` · les recettes du système n'en paient que ${
      g.pourcentage(finance.coefficient, false, decimales)}`;
  }
  // « 163 % de marge » ne dit rien à personne ; « couvert 2,6 fois », si.
  return ` · les recettes du système couvrent ce montant ${g.nombre(finance.coefficient, 1)} fois`;
}

/**
 * Le dépliant qui dit d'où vient le troisième chiffre, et ce qu'il n'est pas.
 *
 * C'est le seul endroit du simulateur où le site dit que le montant du
 * système 1 est une PROMESSE et non une prévision. Il doit donc dire trois
 * choses et les distinguer : ce que les comptes portent, qui est un fait ; ce
 * qu'il faudrait faire pour que l'année tombe juste, qui est une arithmétique à
 * trois branches dont aucune n'est décidée ; et ce que l'histoire des réformes
 * apprend de la branche qu'on choisit, qui est une régularité observée, pas une
 * loi.
 *
 * IL A ÉTÉ ÉCRIT DEUX FOIS. La première version ouvrait sur le coefficient
 * d'équilibre et deux tableaux de nombres sans dimension — 0,90 puis 0,87, des
 * points d'assiette, des parts de PIB. Tout y était vrai et rien n'y était
 * lisible : un électeur n'a pas de repère pour « 3,5 points d'assiette », il en
 * a un pour « 122 € prélevés chaque mois sur un salaire moyen ». Les trois
 * leviers sont donc désormais donnés dans les unités où on les vit — une
 * pension mensuelle, une fiche de paie, des milliards —, et le tableau des
 * coefficients est descendu sous eux, pour qui veut refaire le calcul.
 *
 * UNE DIFFICULTÉ QU'IL FAUT TENIR PLUTÔT QUE MASQUER. Les leviers sont chiffrés
 * à l'année du départ, où ils partagent un seul dénominateur et se déduisent
 * l'un de l'autre. Le troisième chiffre des résultats, lui, moyenne toute la
 * durée de la retraite, où le manque grandit : il est donc plus sévère. La page
 * l'écrit, et ne donne le manque en euros qu'à un seul endroit — sous le
 * chiffre — pour que deux sommes voisines ne se disputent pas le même rôle.
 */
function financement(contexte, comparaison, finances, montants) {
  if (!Object.keys(finances).length) return "";
  const bilan = contexte.bilan();
  const reference = finances.actuel === undefined ? null : finances.actuel;
  if (reference === null) return "";
  // Pour un retraité, la fenêtre s'ouvre cette année : voir `financements`. Et
  // le quatrième levier — reculer l'âge — ne le concerne plus : il est parti.
  const retraite = comparaison.aujourd_hui !== null;
  const moyenneDepuis = retraite ? "cette année" : "l'année du départ";
  const aVenir = retraite ? " à venir" : "";
  const levierAge = retraite ? "" : " Un quatrième levier\nexiste — reculer "
    + "l'âge —, et ce simulateur le mesure déjà : changez l'âge de\n"
    + "liquidation, et les quatre montants bougent.";
  const depart = reference.anneeLiquidation;
  let departDit;
  if (retraite) {
    departDit = `${depart}, cette année`;
  } else {
    departDit = reference.departCouvert
      ? `${depart}, l'année où vous partiriez`
      : `${reference.premiereAnnee}, la première année que les comptes couvrent`;
  }

  // Les trois leviers du système ACTUEL, en unités de la vie courante. Le
  // salaire moyen brut d'aujourd'hui sert d'étalon à la hausse de cotisation :
  // un point d'assiette est un point de revenu d'activité, et l'appliquer à un
  // salaire est exact parce que le prélèvement est proportionnel.
  const macro = contexte.simulateur(comparaison.parametres).macro;
  const salaireMoyen = salaireMoyenAnnuel(macro, comparaison.parametres.annee_courante);
  const cotisationMensuelle = (reference.pointsAssiette * salaireMoyen) / MOIS_PAR_AN;
  // `milliards` attend des MILLIONS : le PIB de la table est dans cette unité,
  // et le manque est une part de lui.
  const manqueMeur = reference.manquePib * bilan.pib;
  const points = reference.pointsAssiette * 100;
  const unitePoints = points < 2 ? "point" : "points";

  const leviers = `
<ul class="leviers">
  <li><strong>Les retraités paient</strong> — toutes les pensions sont rognées
    de ${g.pourcentage(1 - reference.coefficientDepart, false, 0)}, la vôtre
    comme les autres.</li>
  <li><strong>Les actifs paient</strong> — les cotisations montent de
    ${g.nombre(points, 1)} ${unitePoints} de revenu d'activité, soit
    ${g.euros(cotisationMensuelle)} de plus prélevés chaque mois sur un salaire
    moyen
    (${g.euros(salaireMoyen / MOIS_PAR_AN)} brut par mois aujourd'hui).</li>
  <li><strong>Personne ne paie, pour l'instant</strong> — le déficit est
    emprunté : ${milliards(manqueMeur, 0)} par an, au PIB d'aujourd'hui, qui s'ajoutent à la dette publique et que rembourseront ceux
    qui viendront après.</li>
</ul>`;

  const lignes = [];
  for (const [cle, scenario] of Object.entries(SCENARIOS_DES_BARRES)) {
    const finance = finances[cle];
    if (finance === undefined) continue;
    lignes.push([
      LIBELLES_SYSTEMES[scenario],
      g.pourcentage(finance.coefficientDepart, false, 0),
      g.pourcentage(finance.coefficient, false, 0),
      g.nombre(finance.coefficient, 2),
    ]);
  }

  let horizon = "";
  if (!reference.entiere) {
    horizon = `<p><strong>Les comptes s'arrêtent en ${bilan.derniereAnnee}, et `
      + "la page n'invente pas la suite.</strong> Ils couvrent "
      + `${g.pourcentage(reference.partCouverte, false, 0)} de votre `
      + "retraite ; les années d'après ne sont comptées nulle part. Ce "
      + "n'est pas une prudence neutre : le manque GRANDISSAIT encore à "
      + "cette date — les recettes payaient "
      + `${g.pourcentage(bilan.annee(bilan.derniereAnneeObservee).coefficient("actuel"), false, 0)} `
      + `des pensions en ${bilan.derniereAnneeObservee} et `
      + `${g.pourcentage(bilan.annee(bilan.derniereAnnee).coefficient("actuel"), false, 0)} `
      + `en ${bilan.derniereAnnee}. Les années que la page laisse de côté `
      + "sont donc les pires, et le chiffre affiché est un maximum.</p>";
  }

  const detail = g.depliant("Le détail : le calcul, et les quatre systèmes", `
<p>Au-dessus de 100 %, un système encaisse plus qu'il ne verse : c'est une
marge, et le site ne la convertit jamais en pension plus élevée, parce que
servir une marge est une décision que personne n'a prise.</p>

${g.tableau(
    ["Système", `En ${depart}`, "Sur toute votre retraite",
      "Coefficient d'équilibre"],
    lignes,
    ["", "nombre", "nombre", "nombre"],
    "Part des pensions que les recettes paient, aux dates de cette carrière",
    true,
  )}

<p class="discret">La dernière colonne est le même nombre sous le nom que lui
donnent les économistes : le <strong>coefficient d'équilibre</strong>, facteur
par lequel il faudrait multiplier toutes les pensions d'une année pour que
cette année tombe juste — ressources divisées par dépenses. Les ressources et
les dépenses sont celles que le COR consolide, observées jusqu'en
${bilan.derniereAnneeObservee} et projetées ensuite ;
<a href="${g.lien("/cout")}">la page Coût</a> les montre poste par poste. Pour
le système actuel, le coefficient est le rapport de ces deux séries, et aucun
réglage de ce simulateur ne le déplace. Pour les trois autres, la dépense est
une masse de pensions que le modèle calcule et qui dépend des règles : les
coefficients affichés ici sont ceux des réglages de référence, pas de ceux que
vous avez cochés — la page Coût, elle, les recalcule sous les réglages qu'on
lui demande.</p>
`, "resultats-financement-detail");

  return g.depliant(
    "Le système promet plus qu'il n'encaisse : qui paiera la différence ?", `
<p class="chapeau">Le système de retraite verse aujourd'hui plus qu'il ne
reçoit, et le Conseil d'orientation des retraites — l'organisme public qui
tient ses comptes — le projette en déficit jusqu'en ${bilan.derniereAnnee}. Le
montant du système 1 est ce que la loi promet ; il ne dit pas que l'argent
est là.</p>

<p>En ${departDit}, il ${retraite ? "manque" : "manquera"}
${g.pourcentage(1 - reference.coefficientDepart, false, 0)} de ce que le
système doit verser. Quelqu'un paiera cette différence, de l'une de trois
façons, dont aucune n'est décidée ; les voici, pour la même année :</p>

${leviers}

<p>Le troisième chiffre des résultats applique la première, parce que c'est la
seule des trois qui se lise sur une pension. Il est un peu plus sévère que les
${g.pourcentage(1 - reference.coefficientDepart, false, 0)} ci-dessus : il
ne s'arrête pas à ${moyenneDepuis}, il fait la moyenne de toutes vos
années de retraite${aVenir}, où le manque grandit, chaque
année comptant pour le nombre de partants encore en vie.${levierAge}</p>

${horizon}

<p><strong>Sur qui l'ajustement est tombé, les fois précédentes.</strong> Les
réformes des pays du G7 dans les années 1990 ont eu « un impact majeur sur la
valeur actualisée des prestations promises aux travailleurs d'âge moyen et
jeunes », alors que « les prestations des retraités et de ceux proches de la
retraite sont habituellement protégées » (McHale, 1999). Rogner toutes les
pensions du même taux, comme fait le troisième chiffre, est donc la version
DOUCE : dans les réformes observées, ce sont ceux qui n'ont pas encore liquidé
qui ont payé. <a href="${g.lien("/risque")}">La page « Pourquoi changer »</a> rassemble ce que
la recherche en sait.</p>

${detail}
`, "resultats-financement");
}

/**
 * Le revenu que la pension suppose — la réponse, quand c'est elle qu'on a
 * demandée.
 *
 * ELLE VIENT AVANT LES QUATRE BARRES. Qui saisit sa pension n'a pas posé la
 * même question que qui saisit son salaire : il demande d'abord ce que sa
 * pension dit de sa carrière, et ensuite seulement ce que les autres systèmes
 * en auraient fait. Mettre ce chiffre sous les barres aurait rendu les quatre
 * montants sans dire sur quoi ils ont été calculés.
 *
 * Le lien de reprise porte le revenu trouvé dans l'unité du formulaire : il
 * fait passer de la pension au revenu sans rien perdre, et c'est le seul
 * chemin par lequel la bascule de saisie traduit quelque chose — elle ne le
 * peut pas elle-même, faute de connaître le résultat d'un calcul qui n'a pas
 * encore eu lieu.
 *
 * ELLE NOMME LE SECOND REVENU DE LA PAGE, faute de quoi les deux se
 * contredisent à l'œil. Les barres portent, à gauche de chaque pension, ce que
 * la carrière paie l'année de référence des fiches de paie ; ce chiffre n'est
 * pas celui-ci, et n'a aucune raison de l'être — le profil de carrière fait
 * monter le revenu avec l'âge, et les deux se lisent donc à deux moments
 * différents de la même vie. Les afficher à quelques centimètres l'un de
 * l'autre sans le dire faisait douter des deux.
 */
function revenuDeduit(contexte, comparaison, saisie, montants) {
  const trouve = comparaison.niveau_inverse;
  if (!trouve) return "";
  const echelle = contexte.echelle(saisie);
  const brut = echelle.mensuel(trouve.niveau);
  const affiche = saisie.enNet
    ? echelle.netMensuel(brut, saisie.statut, saisie.derniereAnnee(0)) : brut;
  const mot = saisie.enNet ? "nets" : "bruts";

  // Le revenu écrit dans le lien est dans l'unité de saisie, et dans le mode
  // de saisie : c'est le nombre que le champ relira.
  const valeur = saisie.revenu_en_euros
    ? nombreBrut(arrondir(affiche, 0))
    : nombreBrut(arrondir(trouve.niveau, DECIMALES_MULTIPLE));
  // Une ligne de micro-entrepreneur relit un chiffre d'affaires : le revenu
  // trouvé y remonte, brut, de son abattement. Une ligne payée à l'indice relit
  // un indice : celui que le revenu trouvé suppose, au point de l'année.
  const valeurDe = (statut) => {
    if (saisie.enIndice(statut)) return nombreBrut(indiceDeduit(saisie, echelle, brut));
    if (!saisie.enChiffreDAffaires(statut)) return valeur;
    const part = 1.0 - ABATTEMENTS_MICRO[saisie.micro];
    return saisie.revenu_en_euros
      ? nombreBrut(arrondir(brut / part, 0))
      : nombreBrut(arrondir(trouve.niveau / part, DECIMALES_MULTIPLE));
  };
  const remplacements = { saisie_par: "revenu", salaire: valeurDe(saisie.statut) };
  saisie.metiers.forEach((metier, index) => {
    remplacements[`metier${index + 2}_salaire`] = valeurDe(metier.statut);
  });
  const reprise = g.lienAvecRequete("/simuler", echapper(saisie.requete(remplacements)));

  const [debut, fin] = bornesDeformation(contexte.paquet, saisie.profil,
    saisie.statut);
  const quand = debut === fin
    ? "toutes les années de votre carrière"
    : "le milieu de votre carrière, que le profil de carrière déforme ensuite "
      + "aux deux bouts";
  return `
<div class="carte revenu-deduit">
  <h3 style="margin-top:0">Le revenu que votre pension suppose</h3>
  <p class="cle-chiffre">${g.euros(affiche)} ${mot} par mois</p>${chiffreDAffairesDeduit(saisie, brut)}${phraseDeLIndice(saisie, echelle, brut)}
  <p>C'est le revenu d'activité dont le <strong>système actuel</strong> tire
  exactement la pension que vous avez saisie. Il vaut pour ${quand}. Les quatre
  montants ci-dessous sont calculés sur cette carrière-là.</p>
  ${secondRevenu(comparaison, montants, affiche)}
  <p class="discret"><a href="${reprise}">Reprendre cette carrière en saisissant
  le revenu</a> — pour le corriger, ou pour donner un revenu différent à chaque
  période.</p>
</div>
`;
}

/**
 * Le chiffre d'affaires que le revenu déduit suppose, quand la première période
 * est celle d'un micro-entrepreneur qui dit son activité : le revenu brut,
 * remonté de son abattement.
 */
function chiffreDAffairesDeduit(saisie, brut) {
  if (!saisie.enChiffreDAffaires(saisie.statut)) return "";
  const abattement = ABATTEMENTS_MICRO[saisie.micro];
  return `<p>Soit un chiffre d'affaires de ${g.euros(brut / (1.0 - abattement))} par `
    + `mois, que le droit abat de ${Math.round(100 * abattement)} %.</p>`;
}

/**
 * L'indice majoré entier que suppose une rémunération brute mensuelle, à la
 * part de primes de la saisie, dans les bornes du modèle : celui que le lien de
 * reprise écrit, et que la page lit (`indicesDansLesBornes`).
 */
function indiceDeduit(saisie, echelle, brut) {
  const [bas, haut] = echelle.indicesDansLesBornes(saisie.primes);
  return Math.min(Math.max(Math.round(echelle.indice(brut, saisie.primes)), bas), haut);
}

/**
 * L'indice que le revenu déduit suppose, quand la première période est payée à
 * l'indice et que le fonctionnaire le dit.
 */
function phraseDeLIndice(saisie, echelle, brut) {
  if (!saisie.enIndice(saisie.statut)) return "";
  const primes = saisie.primes > 0
    ? `, avec ${g.pourcentage(saisie.primes, false, 0)} de primes` : "";
  return `<p>Soit l'indice majoré ${g.nombre(indiceDeduit(saisie, echelle, brut), 0)}, `
    + `au point de ${echelle.annee}${primes}.</p>`;
}

/**
 * L'autre revenu que la page affiche, et pourquoi il n'est pas le même.
 *
 * Muet quand les barres n'en portent pas — un retraité ne cotise plus —, et
 * muet quand les deux tombent sur le même euro, ce qui arrive sous un profil de
 * carrière plat : il n'y aurait alors rien à expliquer, et la phrase ne ferait
 * que semer le doute qu'elle est censée lever.
 */
function secondRevenu(comparaison, montants, deduit) {
  const remuneration = comparaison.remuneration;
  if (remuneration === null || remuneration === undefined) return "";
  const reference = remuneration.reference;
  const paie = montants.salaire(reference.droitEnVigueur) / MOIS_PAR_AN;
  if (Math.abs(paie - deduit) < 1.0) return "";
  return `<p>Les barres en portent un second, et les deux sont justes : `
    + `${g.euros(paie)} par mois, ce que cette même carrière paie en `
    + `${reference.annee}. Le profil de carrière fait monter le revenu avec `
    + "l'âge, si bien que les deux chiffres se lisent à deux moments "
    + "différents de la même vie. C'est celui du dessus que le formulaire "
    + "demande.</p>";
}

/**
 * Le mois où le système 1 sert toutes ses pensions, quand ses régimes ne
 * liquident pas tous à la même date (`droit/departs.js`) : celui du dernier
 * départ ; `null` pour un départ unique.
 */
function dernierDepart(comparaison) {
  const departs = comparaison.actuel.departs ?? [];
  if (departs.length === 0) return null;
  const [annee, mois] = departs[departs.length - 1].date_effet.split("-").map(Number);
  return new DateMois(annee, mois);
}

/** Ce qui date un départ, dit au lecteur. */
const POURQUOI_CE_DEPART = {
  depart: "à votre départ",
  ouverture: "à l'âge où ce régime vous ouvre sa pension",
  sortie: "dès votre sortie de l'armée",
  demande: "à la date où vous la demandez",
  invalidite: "en remplacement de votre pension d'invalidité",
  radiation: "à votre radiation des cadres pour invalidité",
  limite_d_age: "à la limite d'âge de votre emploi",
  trimestre_civil: "au premier jour du trimestre civil qui suit, comme ses statuts le fixent",
};

/**
 * Pourquoi une pension ne commence pas à la date demandée (`droit/departs.js`),
 * dit au lecteur : une demande ne fait que retarder une pension, jamais ne
 * l'avance avant la date que le modèle sait servir.
 */
const POURQUOI_PAS_A_CETTE_DATE = {
  depart: (retenue) => `elle commence à votre départ, le 1<sup>er</sup> ${retenue}. `
    + "Demandée plus tôt, elle ferait de la fin de votre carrière une activité "
    + "exercée après une première pension : déclarez alors votre départ à cette "
    + "date, et ce qui suit comme une activité après le départ",
  ouverture: (retenue) => `ce régime ne vous l'ouvre que le 1<sup>er</sup> ${retenue}`,
  sortie: (retenue) => "une pension militaire ne se sert qu'une fois l'armée quittée, "
    + `le 1<sup>er</sup> ${retenue}`,
  invalidite: (retenue) => "elle remplace d'office votre pension d'invalidité le "
    + `1<sup>er</sup> ${retenue}, quelle que soit la date de votre demande`,
  radiation: (retenue) => "la pension du fonctionnaire radié des cadres pour invalidité "
    + `se liquide à sa radiation, le 1<sup>er</sup> ${retenue}`,
  limite_d_age: (retenue) => "votre emploi prend fin à sa limite d'âge, et sa pension "
    + `part de ce jour, le 1<sup>er</sup> ${retenue}`,
  trimestre_civil: (retenue) => "ses statuts la font commencer au premier jour du "
    + `trimestre civil qui suit, le 1<sup>er</sup> ${retenue}`,
  ensemble: (retenue, complementaire) => (complementaire
    ? "elle suit la pension de base dont elle partage les années, servie le "
      + `1<sup>er</sup> ${retenue}`
    : "la loi la liquide avec celle d'un autre de vos régimes, que vous demandez pour "
      + `le 1<sup>er</sup> ${retenue}`),
};

/**
 * Les pensions dont vous dites la date sans qu'elle soit retenue
 * (`droit/departs.js`) : une ligne chacune, le régime puis la raison. Muet
 * quand chaque date demandée est celle de sa pension, et pour le régime que
 * l'activité après le départ ouvre, qui se liquide à la date demandée hors de
 * la carrière du départ.
 */
function demandesNonSuivies(contexte, comparaison) {
  const catalogue = contexte.simulateur().catalogue;
  const nom = (code) => echapper(catalogue.contient(code) ? catalogue.obtenir(code).nom : code);
  // Les demandes examinées portent des mois (`DemandeExaminee`).
  const mois = (date) => echapper(String(date));
  const nouveaux = new Set((comparaison.actuel.droits_apres_depart?.regimes_nouveaux ?? [])
    .map((pension) => pension.regime));
  const lignes = (comparaison.actuel.demandes ?? [])
    .filter((demande) => demande.motif !== "demande"
      && !(demande.motif === "sans_pension" && nouveaux.has(demande.regime)))
    .map((demande) => {
      const complementaire = catalogue.contient(demande.regime)
        && !["base", "integre"].includes(catalogue.obtenir(demande.regime).etage);
      const raison = demande.motif === "sans_pension"
        ? "votre carrière n'y ouvre pas de droit"
        : POURQUOI_PAS_A_CETTE_DATE[demande.motif](mois(demande.retenue), complementaire);
      return `<li>${nom(demande.regime)} : vous demandez sa pension pour le `
        + `1<sup>er</sup> ${mois(demande.demandee)} ; ${raison}.</li>`;
    });
  if (lignes.length === 0) return "";
  const titre = lignes.length > 1
    ? "Des dates que vous demandez ne sont pas retenues."
    : "La date que vous demandez n'est pas retenue.";
  return `<div class="note"><strong>${titre}</strong>
<ul>
${lignes.join("\n")}
</ul></div>`;
}

/**
 * Ce qui met fin à l'emploi à sa limite d'âge, selon la fiche qui la porte et
 * sa version (`droit/limite_age.js`) : le fonctionnaire et le militaire sont
 * radiés des cadres, le contrat du contractuel prend fin, l'ouvrier de l'État
 * et l'agent de la SNCF, de la RATP ou de la SEITA sont mis à la retraite,
 * l'agent des IEG est mis en inactivité, et, avant le 28 novembre 2007, admis
 * d'office à la retraite (décret n° 54-50), les fonctions du personnel de
 * l'Opéra cessent, et l'agent de la Banque de France doit prendre sa retraite.
 */
const FIN_A_LA_LIMITE = {
  limite_age_fonction_publique: (quand) => `la loi vous radie des cadres à ${quand}`,
  limite_age_militaires: (quand) => `la loi vous radie des cadres à ${quand}`,
  limite_age_contractuels: (quand) => `votre contrat prend fin à ${quand}`,
  limite_age_ouvriers_etat: (quand) => `vous êtes mis à la retraite à ${quand}`,
  limite_age_sncf_ratp: (quand) => `vous êtes mis à la retraite à ${quand}`,
  limite_age_ieg: (quand, version) => (version === "decret_de_1954"
    ? `vous êtes admis d'office à la retraite à ${quand}`
    : `vous êtes mis en inactivité à ${quand}`),
  limite_age_opera: (quand) => `vos fonctions cessent à ${quand}`,
  limite_age_seita: (quand) => `vous êtes mis à la retraite à ${quand}`,
  limite_age_banque_de_france: (quand) => `vous devez prendre votre retraite à ${quand}`,
};

/**
 * Les exceptions qui reculent la limite d'âge (`droit/limite_age.js`),
 * nommées avec l'âge où elles mènent.
 */
const EXCEPTIONS_A_LA_LIMITE = {
  recul_enfants_a_charge: (quand) => `le recul d'un an par enfant à votre charge, à ${quand}`,
  recul_parent_de_trois_enfants: (quand) => "le recul d'un an du parent de trois enfants, "
    + `à ${quand}`,
  prolongation_carriere_incomplete: (quand) => "la prolongation pour carrière incomplète "
    + `jusqu'à ${quand}`,
  prolongation_categorie_active: (quand) => "la prolongation de l'actif jusqu'à la limite "
    + `des sédentaires, ${quand}`,
  maintien_jusqu_a_70_ans: (quand) => `le maintien en fonctions jusqu'à ${quand}`,
};

/**
 * Les limites d'âge que le départ saisi passe (`droit/limite_age.js`, action
 * 151) : à quel âge chaque emploi prend fin, sa limite, les reculs de droit et
 * les exceptions présumées demandées et accordées autant que le départ le
 * demande, et ce que deviennent les années qui suivent, que le calcul ne
 * compte plus, même quand les pensions partent à une autre date ; puis les
 * autres années qu'il ne compte pas, celles d'un contrat pris après elle.
 * Chaque emploi est nommé quand la carrière en a plusieurs. Rend `""` quand
 * chacun finit avant sa limite.
 */
function limitesDAgePassees(contexte, { carriere }) {
  const { scenarioActuel, affiliations } = contexte.simulateur();
  const arretee = radierALaLimite(scenarioActuel, carriere);
  const emplois = [...new Set(carriere.lignes.filter(({ cotise }) => cotise)
    .flatMap((ligne) => carriere.tranchesDeLaLigne(ligne)).map(({ statut }) => statut))];
  const nom = (statut) => (emplois.length > 1
    ? ` « ${echapper(affiliations.libelle(statut))} »` : "");
  // Les exceptions se suivent, chacune reculant la limite où la précédente l'a
  // menée.
  const joindre = (morceaux) => morceaux.join(", puis ");
  const nommer = (recul) => (EXCEPTIONS_A_LA_LIMITE[recul.nom]
    ?? ((quand) => `${echapper(recul.nom)}, jusqu'à ${quand}`))(age(recul.jusqu_a));
  const passees = radiationsALaLimite(scenarioActuel, carriere).filter(({ forcee }) => forcee);
  const phrases = passees.map((radiee) => {
    const fin = (FIN_A_LA_LIMITE[radiee.fiche]
      ?? ((quand) => `votre emploi prend fin à ${quand}`))(age(radiee.age), radiee.version);
    const militaire = radiee.fiche === "limite_age_militaires";
    const insalubre = radiee.fiche === "limite_age_ouvriers_etat" && radiee.classe === "active";
    let texte = `La limite d'âge de votre emploi${nom(radiee.affiliation)} est de `
      + age(radiee.limite)
      + (militaire ? ", la plus haute de votre catégorie : votre grade n'est pas saisi" : "")
      + (insalubre ? ", après vos années de travaux insalubres" : "") + ".";
    const deDroit = radiee.reculs.filter((recul) => !recul.presumee);
    if (deDroit.length > 0) {
      texte += ` La loi la recule de droit : ${joindre(deDroit.map(nommer))}.`;
    }
    if (radiee.presumees.length > 0) {
      texte += " Nous présumons que vous avez demandé et obtenu "
        + `${joindre(radiee.presumees.map(nommer))}, autant que votre départ le demande.`;
    }
    return `${texte} Ainsi ${fin} : ce qui suit, jusqu'à votre départ, n'est plus de cet emploi.`;
  });
  const finDe = (saCarriere, statut) => saCarriere.finDeService((autre) => autre === statut);
  for (const statut of emplois) {
    if (finDe(arretee, statut)?.rang !== finDe(carriere, statut).rang
        && !passees.some(({ affiliation }) => affiliation === statut)) {
      phrases.push(`Les années déclarées${nom(statut)} après la limite d'âge ne sont pas `
        + "comptées.");
    }
  }
  if (passees.length > 0) {
    phrases.push("Si vous avez travaillé ensuite dans un métier qui n'est pas déclaré ici, "
      + "ajoutez-le.");
  }
  return phrases.map((phrase) => `<p>${phrase}</p>\n`).join("");
}

/**
 * Les régimes spéciaux dont le calcul suppose quelque chose de l'agent (action 193) : leur nom, leur
 * caisse, et ce que la justice a dit des pères.
 */
const SUPPOSITIONS_DES_REGIMES_SPECIAUX = {
  ieg: ["Électricité et gaz", "la CNIEG"],
  sncf: ["SNCF", "la CPRPF", " En 2019, la Cour de cassation a donné raison à un père de trois enfants "
    + "qui n'avait pas arrêté de travailler."],
  ratp: ["RATP", "la CRP RATP"],
};

/**
 * Ce que le calcul suppose de l'agent des IEG, de la SNCF ou de la RATP qui part avec cette `carriere` :
 * les services actifs qu'il prête au premier quand il n'en dit rien, l'atelier à l'agent du tableau A, et
 * le départ des parents, qu'il n'avance qu'à la mère. Muet sans pension de ces régimes.
 */
function hypothesesDesRegimesSpeciaux(contexte, saisie, { actuel }, carriere) {
  const { scenarioActuel, catalogue } = contexte.simulateur();
  const servis = new Set(actuel.pensions_par_regime
    .filter(({ montant }) => montant > 0).map(({ regime }) => regime));
  const { valeur: presumes } = contexte.paquet.presomptions.services_actifs_des_ieg;
  return Object.entries(SUPPOSITIONS_DES_REGIMES_SPECIAUX).filter(([code]) => servis.has(code))
    .flatMap(([code, [nom, caisse, jugement = ""]]) => {
      const periode = periodeDeLiquidation(catalogue.obtenir(code), carriere.dateLiquidation);
      const notes = [];
      if (code === "ieg" && saisie.services_actifs_ieg === null
          && (saisie.services_insalubres_ieg ?? 0) < presumes) {
        notes.push("le calcul vous prête des services actifs.</strong> Sans réponse, il en compte de "
          + `quoi faire ${presumes} ans, ou tous vos services si vous en avez moins. Ils avancent `
          + "votre départ, jusqu'à cinq ans, et, si vous êtes embauché avant 2009, allongent votre "
          + "durée de deux mois par an. Un emploi de bureau n'en compte pas : dites 0 au "
          + "formulaire, votre départ sera plus tardif et votre pension peut être plus basse.");
      }
      if (code === "ratp" && supposeAuxAteliers(scenarioActuel, carriere)) {
        notes.push("le calcul vous suppose aux ateliers.</strong> Entré avant 2009, vos années "
          + "d'atelier d'après 50 ans, 54 pour les plus jeunes, comptent une fois et demie. Dans les "
          + "autres emplois du tableau A (magasins, informatique, travaux, contrôle, cadres), elles "
          + "ne comptent qu'une fois, et votre pension peut être plus basse.");
      }
      if (pereDUnRegimeSpecial(scenarioActuel, periode, carriere)) {
        notes.push("père, votre droit s'ouvre peut-être plus tôt.</strong> Les enfants avancent le "
          + "départ du parent qui a arrêté ou réduit son travail pour chacun d'eux ; le calcul le "
          + "suppose de la mère, pas de vous. Si c'est votre cas, votre pension peut s'ouvrir avant "
          + `l'âge retenu ici, et votre décote s'alléger : votre caisse, ${caisse}, vous dira `
          + `quand.${jugement}`);
      }
      return notes.map((note) => `<div class="note"><strong>${nom} : ${note}</div>`);
    }).join("");
}

/**
 * Les régimes spéciaux qui coordonnent (action 193) : leur nom, la durée de services qui ouvre
 * leur pension, et ce qu'en dit `sansPensionDeSonRegime` que le calcul ne sait pas.
 */
const UNE_REFORME = " Mis en réforme pour inaptitude, vous l'auriez quelle que soit votre durée : "
  + "dites-le au champ « Interruptions », sur votre dernière année dans l'entreprise "
  + "(« 1989:1989:invalidite »).";
const REGIMES_QUI_COORDONNENT = {
  sncf: ["SNCF", "quinze ans de services à qui est parti avant juillet 2008, un an depuis",
    UNE_REFORME],
  ratp: ["RATP", "quinze ans de services à qui est parti avant juillet 2008, un an depuis",
    UNE_REFORME],
  ieg: ["Électricité et gaz",
    "quinze ans de services pour une pension d'avant juillet 2008, un an depuis", ""],
  canssm_personnel: ["Caisse des mines", "quinze ans de services", ""],
};

/**
 * L'agent que son régime spécial ne pensionne pas, faute de services : où va ce temps, qui le lui
 * paie, et ce que le calcul suppose de sa complémentaire (action 193).
 */
function sansPensionDeSonRegime(contexte, { carriere, actuel }) {
  const { scenarioActuel } = contexte.simulateur();
  const servies = actuel.pensions_par_regime;
  return coordonner(scenarioActuel, carriere).retablissements
    .filter(([{ cle, coordonne }]) => coordonne !== null
      && !servies.some(({ regime }) => regime === cle))
    .map(([{ cle, coordonne: { payeur, sous } }]) => {
      const [nom, duree, reserve] = REGIMES_QUI_COORDONNENT[cle];
      const ircantec = sous === "contractuel_public";
      const complementaire = ircantec ? "une complémentaire, aux règles de l'Ircantec"
        : "une complémentaire, que le calcul suppose celle d'un salarié non cadre";
      // La part de la caisse est nulle quand les autres années font la durée maximum.
      const payee = servies.some(({ regime, detail }) => regime === "regime_general"
        && detail.includes(`par ${payeur}`));
      return `<div class="note"><strong>${nom} : vos services sont trop courts pour une pension `
        + `de ce régime.</strong> Il faut ${duree}. Ce temps compte au régime général`
        + (payeur === undefined ? ` et à l'${ircantec ? "Ircantec" : "Agirc-Arrco"}.`
          : payee ? `, et ${echapper(payeur)} vous en paie la part, avec ${complementaire}.`
            : ", où vos autres années font déjà une carrière complète : "
              + `${echapper(payeur)} ne vous paie qu'${complementaire}.`)
        + `${reserve}</div>`;
    }).join("");
}

/**
 * L'agent admis avant dix-huit ans à la SNCF ou à la RATP, qui ne l'affiliaient qu'à cet âge
 * (action 193, `FICHE_DE_L_AGE_D_AFFILIATION`) : où vont ses premières années.
 */
function avantSonAffiliation(contexte, { carriere }) {
  const { affiliations, fichesDatees } = contexte.simulateur().scenarioActuel;
  const dates = new Map();
  for (const { debut, fin, attributs }
    of chrono.periodes(carriere.chronologie, carriere.personne)) {
    if (attributs.statut_de_l_emploi) {
      const [code] = affiliations.regimes(attributs.statut_de_l_emploi, chrono.anneeDe(debut));
      dates.set(code, [dates.get(code)?.[0] ?? debut, fin]);
    }
  }
  return [...dates].map(([code, [debut, fin]]) => {
    const [nom] = REGIMES_QUI_COORDONNENT[code];
    const { age, au_plus_tard: limites } = fichesDatees.versionAuxDates(
      FICHE_DE_L_AGE_D_AFFILIATION, { "periode.debut": debut }).parametres;
    const auPlusTard = limites[code] ? `, au plus tard en ${chrono.moisDe(limites[code])}` : "";
    return `<div class="note"><strong>${nom} : de ${chrono.moisDe(debut)} à `
      + `${chrono.moisDe(fin).plusMois(-1)}, vous cotisiez au régime général.</strong> L'agent `
      + `admis avant juillet 2008 n'entrait au régime de la ${nom} qu'à ${age} ans${auPlusTard}. `
      + "Ce temps compte dans votre retraite du régime général.</div>";
  }).join("");
}

/**
 * Le chômage que nul régime ne compte : celui de l'agent public qui n'était pas assuré du régime
 * général avant (action 193, fiche `chomage_apres_un_regime_special`). Un emploi que la saisie
 * oublie le rendrait, sauf à qui avait quitté ce régime pour s'installer à son compte : une note
 * pour chacune de ces deux raisons.
 */
function chomageSansRegime(contexte, { carriere }) {
  const enChomage = (ligne) => INTERRUPTIONS_DE_RUPTURE.has(ligne.type_periode);
  const valides = new Set(carriere.lignes
    .filter((ligne) => enChomage(ligne) && ligne.trimestres_valides > 0)
    .map(({ annee }) => annee));
  if (valides.size === 0) return "";
  const { carriere: { lignes }, regimes } = coordonner(
    contexte.simulateur().scenarioActuel, carriere);
  const perdues = lignes.filter((ligne) => enChomage(ligne) && ligne.trimestres_valides === 0
    && valides.has(ligne.annee)).map(({ annee }) => annee);
  // Comme le moteur, avant le début du chômage.
  const enRelevait = (annee) => (perdues.includes(annee - 1) ? enRelevait(annee - 1)
    : lignes.some((ligne, i) => ligne.cotise && ligne.annee < annee
      && regimes[i].some((code) => code === "regime_general" || code === "msa_salaries")));
  return [false, true].map((parti) => {
    const annees = perdues.filter((annee) => enRelevait(annee) === parti);
    if (annees.length === 0) return "";
    const plusieurs = annees.length > 1;
    return `<div class="note"><strong>Chômage ${plagesDAnnees(annees)} : aucun régime ne compte `
      + `${plusieurs ? "ces années" : "cette année"}.</strong> Votre régime d'agent public ne `
      + "valide pas le chômage. Le régime général ne le valide qu'à qui en relevait avant"
      + (parti
        ? " ; vous l'aviez quitté pour une activité indépendante, ce qui faisait perdre ce droit "
          + "aux retraites prises avant novembre 2019."
        : ", comme salarié ou, pour une retraite prise depuis novembre 2019, comme artisan ou "
          + "commerçant. S'il manque à votre carrière une telle activité, même courte, ajoutez-la : "
          + `${plusieurs ? "ces années pourraient" : "cette année pourrait"} compter.`)
      + "</div>";
  }).join("");
}

/**
 * Quand les régimes du système 1 ne liquident pas tous à la même date
 * (`droit/departs.js`) : ce qui commence, quand, à quel âge, et pourquoi à
 * cette date. Le droit ne connaît pas de départ « tous régimes » : chaque
 * régime sert sa pension quand l'assuré en remplit les conditions. Le montant
 * du système 1 les compte toutes, sauf, pour qui est déjà parti, celles qui
 * ne sont pas encore servies aujourd'hui. Un départ unique n'en dit que
 * l'emploi arrêté à sa limite d'âge (`limitesDAgePassees`), s'il y en a un.
 */
function departsEchelonnes(contexte, comparaison) {
  const departs = comparaison.actuel.departs ?? [];
  if (departs.length === 0) {
    const fin = limitesDAgePassees(contexte, comparaison);
    return fin === "" ? "" : `<div class="note">${fin}</div>`;
  }
  const catalogue = contexte.simulateur().catalogue;
  const carriere = comparaison.carriere;
  const nom = (code) => echapper(catalogue.contient(code) ? catalogue.obtenir(code).nom : code);
  const joindre = (noms) => (noms.length < 2 ? noms.join("")
    : `${noms.slice(0, -1).join(", ")} et ${noms[noms.length - 1]}`);
  const dates = departs.map((depart) => {
    const [annee, mois] = depart.date_effet.split("-").map(Number);
    return new DateMois(annee, mois);
  });
  const lignes = departs.map((depart, rang) => {
    const date = dates[rang];
    // Le régime de base d'abord ; ses complémentaires le suivent.
    const bases = depart.regimes.filter((code) => catalogue.contient(code)
      && ["base", "integre"].includes(catalogue.obtenir(code).etage));
    const autres = depart.regimes.filter((code) => !bases.includes(code));
    let quoi = joindre((bases.length > 0 ? bases : autres).map(nom));
    if (bases.length > 0 && autres.length > 0) {
      quoi += autres.length > 1
        ? `, avec ${bases.length > 1 ? "leurs" : "ses"} complémentaires`
        : `, avec ${nom(autres[0])}`;
    }
    const fin = rang === departs.length - 1 ? "." : " ;";
    return `<li>le 1<sup>er</sup> ${echapper(String(date))}, à `
      + `${age(carriere.ageAu(date))}, ${POURQUOI_CE_DEPART[depart.motif]} : `
      + `${quoi}${fin}</li>`;
  });
  const annee = comparaison.parametres.annee_courante;
  const aVenir = comparaison.aujourd_hui !== null
    ? departs.filter((depart, rang) => dates[rang].annee > annee) : [];
  let montant;
  if (departs.length === 1) {
    montant = aVenir.length > 0
      ? "Le montant d'aujourd'hui, plus haut, ne la compte pas encore : elle s'y "
        + "ajoutera à sa date. Le détail du calcul, plus bas, dit ce qu'elle vaut à "
        + "cette date."
      : "Le montant du système 1, plus haut, est le sien, dans les euros de "
        + "l'année de votre départ. Le détail du calcul, plus bas, dit ce qu'elle "
        + "vaut à sa date.";
  } else {
    montant = (aVenir.length > 0
      ? "Le montant d'aujourd'hui, plus haut, ne compte que les pensions déjà "
        + "servies : les autres s'y ajouteront à leur date."
      : "Le montant du système 1, plus haut, les compte toutes : c'est la "
        + "retraite que vous touchez une fois toutes servies.")
      + " Le détail du calcul, plus bas, dit ce que chacune vaut à sa date.";
  }
  // Un seul départ, qui n'est pas le déclaré : les pensions demandées plus tard,
  // la seule pension militaire, ou la pension de vieillesse qui remplace
  // d'office la pension d'invalidité.
  const titre = departs.length > 1
    ? `<strong>Vos pensions ne commencent pas toutes à la
même date.</strong> Le droit ne connaît pas de départ « tous régimes » : chaque
régime sert sa pension quand vous en remplissez les conditions.`
    : departs[0].motif === "invalidite"
      ? `<strong>Votre pension ne commence pas à votre départ.</strong> Votre
pension de vieillesse remplace d'office votre pension d'invalidité, au premier
jour du mois qui suit l'âge de la substitution, au taux plein quelle que soit
votre durée d'assurance.`
      : departs[0].motif === "radiation"
        ? `<strong>Votre pension ne commence pas à votre départ.</strong> Votre
radiation des cadres pour invalidité vous l'ouvre à cette date, à tout âge, sans
condition de durée de services ni décote.`
        : departs[0].motif === "limite_d_age"
          ? `<strong>Votre pension ne commence pas à votre départ.</strong> Votre
emploi a une limite d'âge, et votre départ la passe.`
          : `<strong>Votre pension ne commence pas à votre départ.</strong> Chaque régime
sert sa pension à la date où vous la demandez, au plus tôt quand vous en
remplissez les conditions.`;
  return `<div class="note">${titre}
<ul>
${lignes.join("\n")}
</ul>
${limitesDAgePassees(contexte, comparaison)}${montant}</div>`;
}

/** Ce qui ferme une retraite progressive, dit au lecteur. */
function pourquoiPasDeProgressive(progressive, carriere, date) {
  switch (progressive.motif) {
    case "avant_1988":
      return "elle n'existe que depuis mai 1988 (loi n° 88-16)";
    case "activite":
      return `elle se demande en gardant une activité à temps partiel, et votre carrière `
        + `n'en porte pas en ${date.annee}`;
    case "regimes":
      return date.annee * 12 + date.mois < 2023 * 12 + 9
        ? "le régime où vous travaillez ne la sert pas encore : les fonctionnaires, les "
          + "libéraux et les avocats n'y ont droit que depuis le 1<sup>er</sup> septembre 2023"
        : "le régime où vous travaillez n'est pas de ceux que les décrets d'août 2023 "
          + "y ouvrent";
    case "quotite":
      return `votre quotité, ${formatFixe(progressive.quotite * 100, 0)} %, n'est pas `
        + "dans ses bornes : de 40 à 80 % d'un temps plein depuis décembre 2014 — de "
        + "50 à 90 % pour un fonctionnaire —, 80 % au plus avant";
    case "age":
      return `elle s'ouvre à ${age(progressive.age_minimum)}, et vous avez `
        + `${age(carriere.ageAu(date))}`;
    case "duree":
      return `elle demande ${progressive.duree_requise} trimestres d'assurance, et vous `
        + `en avez ${progressive.trimestres}`;
    default:
      return "";
  }
}

/**
 * La retraite progressive que la carrière demande (`droit/progressive.js`) :
 * ouverte, ce qu'elle sert avant le départ et ce que devient la pension
 * complète ; fermée, pourquoi. Rend `""` sans demande.
 */
function retraiteProgressive(comparaison) {
  const progressive = comparaison.actuel.retraite_progressive;
  if (!progressive) return "";
  const carriere = comparaison.carriere;
  const [annee, mois] = progressive.date_effet.split("-").map(Number);
  const date = new DateMois(annee, mois);
  if (progressive.motif !== "ouverte") {
    return `<div class="note"><strong>La retraite progressive que vous demandez ne vous
est pas ouverte</strong> au 1<sup>er</sup> ${echapper(String(date))} :
${pourquoiPasDeProgressive(progressive, carriere, date)}. La carrière garde le temps
partiel que vous dites, sans fraction de pension.</div>`;
  }
  const pourcent = (valeur) => `${formatFixe(valeur * 100, 0)} %`;
  const complete = progressive.recalculee
    ? "Au départ, votre pension complète est recalculée, avec ce que le temps partiel "
      + "a ajouté ; elle ne peut pas être inférieure à la pension provisoire, "
      + "revalorisée."
    : "Au départ, votre pension complète est la pension provisoire, servie entière : "
      + "avant le décret du 8 juin 2006, elle ne se recalculait pas.";
  return `<div class="note"><strong>Une retraite progressive, du 1<sup>er</sup>
${echapper(String(date))} à votre départ.</strong> Vous travaillez à
${pourcent(progressive.quotite)} et touchez ${pourcent(progressive.fraction)} de votre
pension provisoire, soit ${g.euros(progressive.montant_servi / 12)} bruts par mois en euros
de ${annee}, en plus de votre salaire à temps partiel. ${complete}</div>`;
}

/** « 1er mai 2018 », d'un `{ annee, mois }` de la sortie du simulateur. */
function premierDuMois(date) {
  return `1<sup>er</sup> ${echapper(String(new DateMois(date.annee, date.mois)))}`;
}

/**
 * Les paliers d'une prestation temporaire regroupés par taux : la mensualité
 * suit la base de chaque mois, le taux fait les périodes que le texte nomme.
 */
function periodesParTaux(paliers) {
  const periodes = [];
  for (const palier of paliers) {
    const derniere = periodes.at(-1);
    if (derniere && derniere.taux === palier.taux) {
      derniere.au = palier.au;
      derniere.mensualites.push(palier.mensualite);
    } else {
      periodes.push({ taux: palier.taux, du: palier.du, au: palier.au,
        mensualites: [palier.mensualite] });
    }
  }
  return periodes;
}

/** « 1 778,31 € », ou « de 1 398,94 à 2 331,81 € » quand la base a bougé. */
function mensualitesDeLaPeriode(mensualites) {
  const basse = Math.min(...mensualites);
  const haute = Math.max(...mensualites);
  return basse === haute ? g.euros(basse)
    : `de ${g.euros(basse).replace(/\s*€$/, "")} à ${g.euros(haute)}`;
}

/** L'allocation temporaire complémentaire des contrôleurs aériens (ICNA). */
function allocationDesControleurs(prestation) {
  const periodes = periodesParTaux(prestation.paliers);
  const lignes = periodes.map((periode, rang) => {
    const fin = { annee: periode.au.annee, mois: periode.au.mois + 1 };
    if (fin.mois > 12) { fin.annee += 1; fin.mois = 1; }
    return `<li>du ${premierDuMois(periode.du)} au ${premierDuMois(fin)},
${formatFixe(periode.taux * 100, 0)} % de l'indemnité, soit
${mensualitesDeLaPeriode(periode.mensualites)} bruts par mois${rang === periodes.length - 1 ? "." : " ;"}</li>`;
  });
  return `<div class="note"><strong>Une allocation temporaire complémentaire, du
${premierDuMois(prestation.debut)} au ${premierDuMois(prestation.fin)}.</strong>
Contrôleur aérien jusqu'à votre radiation des cadres, vous la touchez
${formatFixe(prestation.mois / 12, 0)} ans, en plus de votre pension civile, sur
l'indemnité spéciale de qualification d'un premier contrôleur :
<ul>
${lignes.join("\n")}
</ul>
En tout, ${g.euros(prestation.total)} bruts, en euros de chaque année. Le montant
du système 1, plus haut, ne la compte pas : c'est celui de votre pension, servie
à vie.</div>`;
}

/** L'avantage temporaire de retraite des maîtres de l'enseignement privé (RETREP). */
function avantageDesMaitresDuPrive(prestation) {
  const periode = periodesParTaux(prestation.paliers);
  const mensualites = periode.flatMap((p) => p.mensualites);
  const minoration = periode.length === 1 && periode[0].taux < 1
    ? `, minoré de ${g.nombre((1 - periode[0].taux) * 100, 1)} % comme la pension `
      + "d'un enseignant titulaire du public né la même année"
    : "";
  return `<div class="note"><strong>Un avantage temporaire de retraite, du
${premierDuMois(prestation.debut)} au ${premierDuMois(prestation.fin)}.</strong>
Maître de l'enseignement privé sous contrat, vous le touchez de l'État de votre
départ jusqu'à votre pension du régime général et de vos complémentaires, qui
prennent sa suite : ${mensualitesDeLaPeriode(mensualites)} bruts par mois${minoration},
soit ${g.euros(prestation.total)} en tout, en euros de chaque année. Le montant du
système 1, plus haut, est celui des pensions qui le suivent, servies à vie.</div>`;
}

/** Ce que la page dit de chaque prestation temporaire, par son code. */
const PRESTATIONS_TEMPORAIRES = {
  atc_icna_allocation: allocationDesControleurs,
  retrep_avantage_temporaire: avantageDesMaitresDuPrive,
};

/**
 * Les prestations temporaires du système 1 (`droit/temporaire.js`), servies à
 * côté de la pension et hors d'elle : une note chacune, `""` sans elles.
 */
function prestationsTemporaires(comparaison) {
  return (comparaison.actuel.prestations_temporaires ?? [])
    .map((prestation) => {
      const dire = PRESTATIONS_TEMPORAIRES[prestation.code];
      return dire ? dire(prestation)
        : `<div class="note"><strong>Une prestation temporaire, du
${premierDuMois(prestation.debut)} au ${premierDuMois(prestation.fin)}</strong> :
${g.euros(prestation.total)} en tout, en euros de chaque année.</div>`;
    }).join("");
}

/**
 * La phrase qui dit, à qui réside en France, ce que la CSG, la CRDS et la CASA
 * de sa tranche prennent à ses pensions étrangères, au mois de la pension
 * affichée, en euros de l'année de référence ; `""` sans elles.
 */
function prelevementsDeLaPensionEtrangere(montants) {
  if (montants === null || montants.etrangeres <= 0 || montants.nonResident) return "";
  const taux = montants.tauxPensionEtrangere;
  if (taux <= 0) {
    return ` Résidant en France, vous ne payez sur elle ni CSG, ni CRDS, ni CASA : la
tranche de votre foyer, qui la compte dans son revenu fiscal, vous en exonère.`;
  }
  return ` Résidant en France, à la charge de son assurance maladie, vous payez sur
elle la CSG, la CRDS et la CASA de votre tranche, comme sur votre pension française :
${g.nombre(taux * 100, 1)} %, soit ${g.euros(taux * montants.etrangeres / 12)} par mois.
Elle entre aussi à votre revenu fiscal, qui fixe cette tranche, et à votre impôt, dont
votre pension française supporte sa part.`;
}

/**
 * Ce que le système 1 fait d'une carrière passée aussi hors de France
 * (`droit/etranger.js`) : les trimestres que les accords font compter pour le
 * taux, jamais pour la durée qui proratise ; la pension nationale qu'un accord
 * compare à la pension proratisée, dont le détail du calcul dit les deux
 * montants ; l'ASPA, qui ne se sert qu'en France (`droit/foyer.js`) ; ce que
 * la CSG, la CRDS et la CASA prennent à la pension étrangère de qui réside en
 * France (`Montants.tauxPensionEtrangere`). Rend `""` à qui ne déclare ni
 * période ni résidence hors de France.
 */
function carriereHorsDeFrance(contexte, comparaison, montants = null) {
  const carriere = comparaison.carriere;
  const actuel = comparaison.actuel;
  const notes = [];
  if (carriere.periodesALEtranger.length > 0) {
    const trimestres = actuel.trimestres_etrangers;
    // La pension servie d'un régime qu'un accord compare dit, en tête de son
    // calcul, laquelle des deux l'emporte (`droit/completer.js`).
    const comparee = actuel.pensions_par_regime.find(
      (pension) => /^pension (nationale|proratisée), /.test(pension.detail));
    const comparaisonDite = comparee === undefined ? ""
      : ` L'accord compare deux pensions : la pension proratisée, au taux de toute
votre carrière, et la pension nationale, sur vos seules années en France, chacune
portée à son minimum. La plus élevée est servie, ici la
${comparee.detail.startsWith("pension nationale") ? "pension nationale" : "pension proratisée"} ;
le détail du calcul, plus bas, dit les deux montants.`;
    notes.push(trimestres > 0
      ? `<strong>Vos périodes hors de France comptent pour votre taux.</strong> Elles
vous valent ${trimestres} trimestre${trimestres > 1 ? "s" : ""}, qui s'ajoutent aux
vôtres dans la durée qui fixe votre taux et ouvre vos droits —
${actuel.trimestres_valides} trimestres en tout, pour ${contexte.dureeRequise(comparaison)}
requis —, et jamais dans celle qui proratise : chaque régime français ne vous sert
que la part de votre carrière passée en France, chaque État ou organisation la
sienne.${comparaisonDite}`
      : `<strong>Vos périodes hors de France ne comptent pas.</strong> Aucun accord ne
les fait compter pour vos régimes à la date de votre départ : votre pension
française ne connaît que votre carrière en France.`);
  }
  if (carriere.pensionsEtrangeres.length > 0) {
    // Servie à part, elle compte dans les ressources que l'ASPA et la garantie
    // complètent (`droit/foyer.js`), et dans l'écrêtement du minimum.
    notes.push(`<strong>Une pension étrangère se sert à part.</strong> L'État qui la
doit la verse lui-même : les montants de cette page ne comprennent pas celle que
vous déclarez. Elle compte pourtant dans vos ressources : l'ASPA, et dans la
proposition la garantie vieillesse, ne complètent que ce qu'elle laisse sous leur
barème ; depuis 2012, le minimum contributif ne porte vos pensions qu'au plafond de
toutes vos retraites, elle comprise, hors celles des règlements européens et de six
conventions.${prelevementsDeLaPensionEtrangere(montants)}`);
  }
  if (carriere.residence !== null) {
    notes.push(`<strong>Le minimum vieillesse ne se sert qu'en France.</strong> Vous
déclarez résider hors de France après votre départ : l'ASPA ne s'ajoute à votre
pension à aucun âge, ni, dans la proposition, la garantie vieillesse qui la
remplace.`);
  } else if (carriere.moisEnFrance !== null) {
    const mois = carriere.moisEnFrance;
    notes.push(`<strong>Le minimum vieillesse ne se sert qu'en France.</strong> Vous
déclarez y passer ${mois} mois par an : l'ASPA, et dans la proposition la garantie
vieillesse qui la remplace, ne se servent qu'à qui y séjourne plus de neuf mois par
année civile, plus de six avant septembre 2023, la caisse totalisant les séjours de
l'année.`);
  }
  return notes.map((note) => `<div class="note">${note}</div>`).join("\n");
}

/** La plus touchée de ces pensions, dans l'ordre du cumul ; `null` sans pension. */
function laPlusToucheeDuCumul(pensions) {
  let principale = null;
  for (const pension of pensions) {
    if (principale === null || PRIORITE_DU_CUMUL.indexOf(pension.statut)
        < PRIORITE_DU_CUMUL.indexOf(principale.statut)) {
      principale = pension;
    }
  }
  return principale;
}

/**
 * Des mois, dits au lecteur : « en mai 2023 », « de mai 2023 à juin 2024 »,
 * « d'août 2022 à avril 2023 ».
 */
function moisDuCumul(debut, fin) {
  const dernier = fin.plusMois(-1);
  const premier = echapper(String(debut));
  if (dernier.rang === debut.rang) return `en ${premier}`;
  const de = /^[aeiou]/.test(premier) ? `d'${premier}` : `de ${premier}`;
  return `${de} à ${echapper(String(dernier))}`;
}

/**
 * Les règles du fonctionnaire qui plafonnent au tiers de la pension et à la
 * moitié du minimum garanti, par le début de leur nom : celles de 2004 à 2015,
 * et celle de 2027, qui n'y soumet plus que la pension militaire.
 */
const AU_TIERS_DE_LA_PENSION = ["tiers", "cumul_integral", "tout_employeur", "regles_communes"];

/**
 * Ce que le droit fait de la pension de base pendant une période du cumul
 * (`droit/cumul.js`), dit au lecteur : une proposition, sans majuscule ni
 * point.
 */
function sortDeLaBase(base, periode, groupe) {
  const plafond = base.plafond === null ? "" : `${g.euros(base.plafond)} par mois en `
    + `${periode.debut.annee}`;
  const perte = periode.mois > 0 ? g.euros(periode.perteBase / periode.mois) : "";
  switch (`${base.statut}/${base.motif}`) {
    case "integral/taux_plein":
      return "vous avez liquidé toutes vos pensions et atteint le taux plein : le cumul "
        + "est intégral, votre pension est servie entière";
    case "integral/age_du_taux_plein":
      return "passé l'âge du taux plein automatique, votre pension se cumule entièrement";
    case "libre/avant_1983":
      return "une pension prise avant le 1<sup>er</sup> avril 1983 se cumule librement";
    case "libre/avant_1984":
      return "la pension d'un artisan ou d'un commerçant prise avant juillet 1984 se "
        + "cumule librement";
    case "libre/autre_employeur":
      return "avant 2004, seul le retour chez le dernier employeur privait de la pension : "
        + "elle vous est servie entière";
    case "libre/autre_entreprise":
      return "avant 2004, seule la reprise de l'entreprise exploitée privait de la "
        + "pension : elle vous est servie entière";
    case "libre/autre_regime":
      return "votre activité ne relève pas du régime qui vous sert votre pension de "
        + "base : chaque régime ne réduit que ses pensions, et la vôtre est servie entière";
    case "libre/employeur_prive":
      return "votre pension de fonctionnaire ne se réduit que des revenus d'un employeur "
        + "public : elle vous est servie entière";
    case "libre/limite_d_age":
      return "passé la limite d'âge de votre emploi, votre pension de fonctionnaire se "
        + "cumule librement";
    case "libre/moins_de_vingt_cinq_ans_de_services":
      return "votre pension militaire de non-officier rémunère moins de vingt-cinq ans de "
        + "services : elle se cumule entièrement, même avec les revenus d'un employeur public";
    case "libre/pension_d_invalidite":
      return "une pension de fonctionnaire allouée pour invalidité se cumule entièrement "
        + "avec les revenus d'une activité";
    case "plafonnee/sous_le_plafond":
      if (AU_TIERS_DE_LA_PENSION.some((debut) => base.regle.startsWith(debut))) {
        return `vos revenus restent sous le tiers de votre pension et la moitié du minimum `
          + `garanti, ${plafond} : votre pension est servie entière`;
      }
      return groupe === "salaries"
        ? `vos revenus et vos pensions restent sous le plafond, ${plafond} : votre pension `
          + "est servie entière"
        : `vos revenus restent sous le seuil de votre régime, ${plafond} : votre pension `
          + "est servie entière";
    case "plafonnee/hors_des_mois_suspendus":
      // Le dépassement de l'année ne suspend la pension du non-salarié que le
      // nombre de mois qu'il épuise (D. 634-11-5, D. 643-10-2), que le modèle
      // place à la fin de l'activité de l'année.
      if (periode.suspendus === 0) {
        return `vos revenus dépassent le seuil de votre régime, ${plafond}, mais le `
          + "dépassement de l'année n'atteint pas un mois de votre pension nette : elle vous "
          + "est servie entière";
      }
      return `vos revenus dépassent le seuil de votre régime, ${plafond}, mais le dépassement `
        + "de l'année, rapporté à votre pension nette, ne la suspend "
        + (periode.suspendus === 1 ? "qu'un mois, le dernier"
          : `que ${periode.suspendus} mois, les derniers`)
        + " : jusque-là, elle vous est servie entière";
    case "plafonnee/quart_de_la_pension":
      return "votre rémunération publique ne dépasse pas le quart de votre pension : elle "
        + "vous est servie entière";
    case "plafonnee/sans_revenu":
      return "sans revenu d'activité, votre pension est servie entière";
    case "non_due/six_mois":
      return "vous avez repris chez votre dernier employeur dans les six mois de votre "
        + "pension : elle n'est pas due jusqu'au sixième mois";
    case "non_due/dernier_employeur":
      return "avant 2004, le service de la pension supposait la rupture avec le dernier "
        + "employeur : tant que vous y travaillez, elle ne vous est pas servie";
    case "non_due/meme_entreprise":
      return "avant 2004, la pension de l'artisan ou du commerçant était suspendue quand "
        + "il reprenait l'entreprise qu'il exploitait";
    case "suspendue/depassement":
      return groupe === "salaries"
        ? `vos revenus et vos pensions dépassent le plafond, ${plafond} : votre pension est `
          + "suspendue"
        : `vos revenus dépassent le seuil de votre régime, ${plafond} : votre pension est `
          + "suspendue";
    case "reduite/depassement":
      if (AU_TIERS_DE_LA_PENSION.some((debut) => base.regle.startsWith(debut))) {
        return `vos revenus dépassent le tiers de votre pension et la moitié du minimum `
          + `garanti, ${plafond} : l'excédent est déduit de votre pension, ${perte} par `
          + "mois en moyenne";
      }
      return groupe === "salaries"
        ? `vos revenus et vos pensions dépassent le plafond, ${plafond} : chaque pension de `
          + `base est réduite du dépassement, ${perte} par mois en moyenne`
        : `vos revenus dépassent le seuil de votre régime, ${plafond} : votre pension est `
          + `réduite du dépassement, ${perte} par mois en moyenne`;
    case "reduite/remuneration":
      return "avant votre limite d'âge, un employeur public ne vous laisse que ce que votre "
        + `pension dépasse de votre rémunération : ${perte} par mois en moins`;
    case "reduite/avant_l_age_legal":
      return "avant l'âge légal, votre pension est réduite de tout votre revenu d'activité, "
        + `${perte} par mois en moyenne`;
    case "seuil_non_publie/seuil_non_publie":
      return "de l'âge légal à l'âge du taux plein automatique, votre pension serait "
        + "réduite de la moitié de ce qui dépasse un seuil qu'aucun décret n'a encore fixé : "
        + "le modèle la sert entière";
    case "non_calcule/militaire":
      return "le modèle ne calcule pas encore le cumul d'une pension militaire d'avant "
        + "2004 avec un emploi public : votre pension est servie entière";
    default:
      return "le modèle n'a pas encore lu la règle de cumul de votre régime pour cette "
        + "activité : votre pension est servie entière";
  }
}

/** Ce que le droit fait de la retraite complémentaire Agirc-Arrco, s'il en fait
 * quelque chose : une proposition qui suit celle de la base, ou `""`. */
function sortDeLaComplementaire(complementaire) {
  if (complementaire === null) return "";
  switch (complementaire.statut) {
    case "suspendue":
      return " ; votre retraite complémentaire Agirc-Arrco est suspendue : vos revenus et "
        + `vos pensions dépassent son propre plafond, ${g.euros(complementaire.plafond)} `
        + "par mois";
    case "non_due":
      return " ; votre retraite complémentaire ne l'est pas non plus";
    default:
      return "";
  }
}

/**
 * Les retraites complémentaires que le cumul règle sur la base sans toujours
 * leur en donner le sort (`droit/cumul.js`) — le RCI, le RCO et le NRCO de
 * l'artisan et du commerçant, celle de chaque section libérale, l'allocation de
 * l'Ircantec — : la page les dit à part, et ce qu'elles perdent.
 */
const COMPLEMENTAIRES_A_PART = new Set([...COMPLEMENTAIRES_DES_INDEPENDANTS,
  ...COMPLEMENTAIRES_DES_LIBERAUX, "ircantec"]);

/**
 * Ce que le droit fait d'une retraite complémentaire dite à part, quand ce
 * n'est pas le sort de la base : une proposition qui suit celle de la base, ou
 * `""`. Le RCI n'est suspendu qu'avec la base (article 27 de son règlement) ;
 * depuis juillet 2024, il perd le dépassement comme elle ; pour une première
 * pension de 2027, ce que les bases n'absorbent pas (L. 161-22, III, A) ; la
 * complémentaire d'une section, ce que ses statuts disent. L'allocation de
 * l'Ircantec suit L. 161-22 depuis 2004, réduite du dépassement comme chaque
 * pension ; depuis 2021, sans l'alinéa qui l'en réduit.
 */
function sortDeLaComplementaireAPart(complementaire, periode) {
  if (complementaire === null) return "";
  switch (`${complementaire.statut}/${complementaire.motif}`) {
    case "suspendue/depassement":
      return " ; votre retraite complémentaire l'est aussi, pour la même durée";
    case "suspendue/reprise":
      return " ; votre retraite complémentaire est suspendue : les statuts de votre section "
        + "la suspendent dès la reprise de votre profession";
    case "non_due/notaire_liberal":
      return " ; votre retraite complémentaire ne vous est pas servie : les statuts de votre "
        + "caisse la disent incompatible avec l'exercice libéral du notariat";
    case "plafonnee/base_reduite":
      return " ; votre retraite complémentaire vous est servie entière : elle n'est suspendue "
        + "qu'avec votre pension de base, que le dépassement ne fait que réduire";
    case "plafonnee/imputee_sur_la_base":
      return " ; votre retraite complémentaire vous est servie entière : votre pension de "
        + "base absorbe toute la réduction";
    case "plafonnee/sans_le_troisieme_alinea":
      return " ; votre retraite complémentaire vous est servie entière : le règlement de "
        + "l'Ircantec ne lui applique plus l'alinéa de L. 161-22 qui réduit chaque pension du "
        + "dépassement";
    default:
      break;
  }
  if (complementaire.statut !== "reduite") return "";
  const perte = g.euros(periode.perteComplementaire / periode.mois);
  if (["reduite_comme_la_base_2024", "l_161_22_2004"].includes(complementaire.regle)) {
    return ` ; votre retraite complémentaire l'est aussi, ${perte} par mois en moyenne`;
  }
  if (complementaire.regle === "imputee_apres_les_bases_2027") {
    return " ; votre retraite complémentaire perd ce que votre pension de base n'en absorbe "
      + `pas, ${perte} par mois en moyenne`;
  }
  return ` ; votre retraite complémentaire est réduite, ${perte} par mois en moyenne`;
}

/** Où se sert une pension que l'activité après le départ ouvre, dit au lecteur. */
const REGIMES_DU_CUMUL = {
  regime_general: "au régime général",
  msa_salaries: "à la MSA des salariés agricoles",
  agirc_arrco: "à l'Agirc-Arrco",
  arrco: "à l'Arrco",
  arrco_tranche_2: "à l'Arrco, sur sa tranche 2",
  agirc: "à l'Agirc",
  ircantec: "à l'Ircantec",
  rci: "à la retraite complémentaire des indépendants",
};

/** « au régime général », ou le nom du régime au catalogue. */
function aupresDe(catalogue, code) {
  if (REGIMES_DU_CUMUL[code]) return REGIMES_DU_CUMUL[code];
  const nom = echapper(catalogue.contient(code) ? catalogue.obtenir(code).nom : code);
  if (nom.startsWith("Régime ")) return `au r${nom.slice(1)}`;
  return nom.startsWith("Retraite ") ? `à la r${nom.slice(1)}` : `au régime « ${nom} »`;
}

/**
 * Ce que le droit fait des mois qui n'ouvrent pas de nouvelle pension : une
 * proposition qui suit « votre activité ».
 */
function sansNouveauxDroits(periode) {
  // La pension militaire garde ses droits sous toutes les versions (L. 84 du
  // code des pensions) : sa phrase ne tient pas au nom de la règle.
  if (periode.motif === "pension_militaire") {
    return "ouvre des droits dans les régimes qui ne vous servent pas encore de pension : "
      + "votre pension militaire n'éteint pas vos droits";
  }
  // Ni la reprise chez le dernier employeur ni le régime qui sert déjà la
  // pension ne tiennent à la version : les mois de janvier à août 2023 d'une
  // première pension d'avant 2015 les disent comme les autres.
  if (periode.motif === "dernier_employeur") {
    return "n'ouvre aucun droit : reprise chez votre dernier employeur moins de six mois "
      + "après votre pension, elle n'en ouvre jamais";
  }
  if (periode.motif === "regime_liquide") {
    return "relève du régime qui vous sert déjà votre pension, définitive : elle n'y "
      + "ouvre rien";
  }
  switch (`${periode.motif}/${periode.regle}`) {
    case "eteints/loi_2014":
      return "n'ouvre aucun droit à retraite : depuis 2015, la reprise d'activité après "
        + "une première pension n'en ouvre plus (L. 161-22-1 A)";
    case "eteints/loi_2023":
      return "n'ouvre aucun droit à retraite : depuis 2023, seul le cumul intégral en "
        + "ouvre (L. 161-22-1)";
    case "eteints/lfss_2026":
      return "n'ouvre aucun droit à retraite : pour une première pension de 2027, seul le "
        + "cumul entier, à l'âge du taux plein automatique, en ouvre (L. 161-22-1)";
    default:
      return "ouvre des droits dans les régimes qui ne vous servent pas encore de pension";
  }
}

/**
 * Les droits que l'activité exercée après le départ ouvre, ou non
 * (`droit/seconde.js`) : la nouvelle pension et la seconde retraite de
 * l'Agirc-Arrco, en euros de leur année ; les mois qui n'en ouvrent pas, et
 * pourquoi.
 */
function droitsDuCumul(contexte, droits) {
  if (!droits) return "";
  const catalogue = contexte.simulateur().catalogue;
  const phrases = [];
  // Les mois qui n'ouvrent rien, réunis quand le droit les dit de même.
  const sans = [];
  for (const periode of droits.periodes.filter((p) => p.motif !== "nouvelle_pension")) {
    const texte = sansNouveauxDroits(periode);
    const derniere = sans[sans.length - 1];
    if (derniere !== undefined && derniere.texte === texte
        && derniere.fin.rang === periode.debut.rang) {
      derniere.fin = periode.fin;
    } else {
      sans.push({ debut: periode.debut, fin: periode.fin, texte });
    }
  }
  const touteLActivite = sans.length === 1 && droits.periodes.length > 0
    && sans[0].debut.rang === droits.periodes[0].debut.rang
    && sans[0].fin.rang === droits.periodes[droits.periodes.length - 1].fin.rang;
  for (const periode of sans) {
    phrases.push(touteLActivite ? `Votre activité ${periode.texte}.`
      : `${moisDuCumul(periode.debut, periode.fin).replace(/^./, (c) => c.toUpperCase())}, `
        + `votre activité ${periode.texte}.`);
  }
  const bases = droits.pensions.filter((p) => !["agirc_arrco", "rci"].includes(p.regime));
  const rci = droits.pensions.find((p) => p.regime === "rci");
  const complementaire = droits.pensions.find((p) => p.regime === "agirc_arrco");
  if (bases.length > 0 || rci !== undefined || complementaire !== undefined) {
    const premiere = bases[0] ?? rci ?? complementaire;
    const morceaux = bases.map((p) => {
      const ou = aupresDe(catalogue, p.regime);
      const ecrete = p.plafond !== null && p.brute > p.plafond
        ? `, écrêtée à 5 % du plafond de la sécurité sociale, ${g.euros(p.plafond)}` : "";
      return `une nouvelle pension de ${g.euros(p.montant)} par an ${ou} — `
        + `${p.trimestres} trimestres, au taux plein${ecrete} —`;
    });
    // Sous quarante points, un versement unique remplace la pension du RCI
    // (article 39 de son règlement).
    if (rci !== undefined) {
      const points = formatFixe(rci.points, 0, true);
      morceaux.push(rci.capital !== null
        ? `une seconde retraite complémentaire des indépendants de ${points} points : moins `
          + `de quarante, elle vous est versée en une fois, ${g.euros(rci.capital)}`
        : `une seconde retraite complémentaire des indépendants de ${g.euros(rci.montant)} `
          + `par an, sur ${points} points`);
    }
    if (complementaire !== undefined) {
      morceaux.push(`une seconde retraite complémentaire Agirc-Arrco de `
        + `${g.euros(complementaire.montant)} par an, sur `
        + `${formatFixe(complementaire.points, 0, true)} points`);
    }
    const liste = morceaux.length < 2 ? morceaux.join("")
      : `${morceaux.slice(0, -1).join(", ")} et ${morceaux[morceaux.length - 1]}`;
    const ouverte = droits.periodes.find((p) => p.motif === "nouvelle_pension");
    const cumulEntier = ouverte !== undefined && ouverte.regle === "lfss_2026"
      ? "En cumul entier, passé l'âge du taux plein automatique"
      : "En cumul intégral depuis 2023";
    phrases.push(`${cumulEntier}, votre activité vous ouvre, à partir du 1<sup>er</sup> `
      + `${echapper(String(premiere.date_effet))}, ${liste}, en euros de cette année-là.`);
  }
  // La base d'abord, ses complémentaires ensuite.
  const deBase = (p) => catalogue.contient(p.regime)
    && ["base", "integre"].includes(catalogue.obtenir(p.regime).etage);
  const nouveaux = [...(droits.regimes_nouveaux ?? [])]
    .sort((a, b) => Number(deBase(b)) - Number(deBase(a)));
  if (nouveaux.length > 0) {
    const parts = nouveaux.map((p) => `${g.euros(p.montant)} ${aupresDe(catalogue, p.regime)}`);
    const liste = parts.length < 2 ? parts.join("")
      : `${parts.slice(0, -1).join(", ")} et ${parts[parts.length - 1]}`;
    phrases.push(`Ces droits vous servent, à partir du 1<sup>er</sup> `
      + `${echapper(String(nouveaux[0].date_effet))}, ${liste} par an, en euros de cette `
      + "année-là.");
  }
  if (droits.non_calcules.length > 0) {
    const noms = droits.non_calcules.map((code) => echapper(
      catalogue.contient(code) ? catalogue.obtenir(code).nom : code));
    phrases.push(`Une nouvelle pension n'est pas encore calculée : ${noms.join(", ")}.`);
  }
  return phrases.join(" ");
}

/**
 * L'activité exercée après le départ (`droit/cumul.js`) : ce que la pension
 * en garde, période par période, et ce qu'elle fait perdre en tout. Rend `""`
 * sans activité déclarée. Les montants sont bruts, en euros de chaque année :
 * ce sont ceux que le droit compare.
 */
function cumulEmploiRetraite(contexte, comparaison) {
  const cumul = comparaison.actuel.cumul;
  if (!cumul) return "";
  const affiliations = contexte.simulateur().affiliations;
  const periodes = [];
  // Les mois de chaque année où la base est suspendue.
  const suspendus = new Map();
  for (const tranche of cumul.tranches) {
    const bases = tranche.par_regime.filter((p) => !AGIRC_ARRCO_DU_CUMUL.has(p.regime)
      && !COMPLEMENTAIRES_A_PART.has(p.regime));
    const aPart = tranche.par_regime.filter((p) => COMPLEMENTAIRES_A_PART.has(p.regime));
    const base = laPlusToucheeDuCumul(bases);
    const complementaireAPart = laPlusToucheeDuCumul(aPart);
    const complementaire = laPlusToucheeDuCumul(
      tranche.par_regime.filter((p) => AGIRC_ARRCO_DU_CUMUL.has(p.regime)));
    const perte = (pensions) => pensions.reduce((somme, p) => somme + p.reduction, 0.0)
      * tranche.mois;
    const annee = tranche.debut.annee;
    if (base?.statut === "suspendue") {
      suspendus.set(annee, (suspendus.get(annee) ?? 0) + tranche.mois);
    }
    // Les mois hors de la suspension se disent par année : chacune a les siens.
    const cle = [base?.statut, base?.motif, complementaireAPart?.statut,
      complementaireAPart?.motif, complementaire?.statut,
      base?.motif === "hors_des_mois_suspendus" ? annee : ""].join("/");
    const derniere = periodes[periodes.length - 1];
    if (derniere !== undefined && derniere.cle === cle) {
      derniere.fin = tranche.fin;
      derniere.mois += tranche.mois;
      derniere.perteBase += perte(bases);
      derniere.perteComplementaire += perte(aPart);
      continue;
    }
    periodes.push({ cle, debut: tranche.debut, fin: tranche.fin, mois: tranche.mois,
      perteBase: perte(bases), perteComplementaire: perte(aPart), base,
      complementaireAPart, complementaire });
  }
  for (const periode of periodes) periode.suspendus = suspendus.get(periode.debut.annee) ?? 0;
  const retenues = periodes.filter((periode) => periode.base !== null);
  const sorts = retenues.map((periode) => sortDeLaBase(periode.base, periode, cumul.groupe)
    + sortDeLaComplementaireAPart(periode.complementaireAPart, periode)
    + sortDeLaComplementaire(periode.complementaire));
  // Une seule période : une phrase ; plusieurs : une par période, datée.
  const droit = sorts.length === 1
    ? `Le droit en vigueur : ${sorts[0]}.`
    : `Le droit en vigueur le compte mois par mois :
<ul>
${retenues.map((periode, rang) => `<li>${moisDuCumul(periode.debut, periode.fin)}, `
    + `${sorts[rang]}${rang === retenues.length - 1 ? "." : " ;"}</li>`).join("\n")}
</ul>`;
  const salariee = cumul.groupe === "salaries" || cumul.groupe === "fonctionnaires";
  let chez = "";
  if (salariee) {
    chez = cumul.employeur === "dernier" ? ", chez votre dernier employeur"
      : ", chez un autre employeur que le dernier";
  } else if (cumul.employeur === "dernier") {
    chez = ", dans l'entreprise que vous exploitiez";
  }
  const bilan = cumul.non_servi > 0
    ? `En tout, votre activité vous fait perdre ${g.euros(cumul.non_servi)} de pension `
      + "brute, en euros de chaque année."
    : "Votre pension vous reste entière pendant toute votre activité.";
  return `<div class="note"><strong>Vous travaillez après votre départ,
${moisDuCumul(cumul.debut, cumul.fin)}</strong>, comme
${echapper(affiliations.libelle(cumul.affiliation).toLowerCase())}${chez}. ${droit}
${bilan} Le montant du système 1, plus haut, reste celui de votre pension entière,
celle que vous touchez une fois l'activité finie. ${droitsDuCumul(contexte,
    comparaison.actuel.droits_apres_depart)}</div>`;
}

/** « de mars 2031 », mais « d'avril 2033 » : `mois` écrit, après sa préposition. */
function deMois(mois) {
  return `${/^[aeiou]/.test(mois) ? "d'" : "de "}${mois}`;
}

/**
 * Ce que l'électeur est venu chercher, en trois phrases, avant les barres.
 *
 * Les quatre barres répondent à tout, et c'est leur défaut pour qui n'a pas lu
 * la page Méthode : dix nombres, trois étiquettes, quatre gloses, et rien qui
 * dise lesquels comparer. Sa question tient pourtant en une ligne — combien
 * aujourd'hui, combien avec la proposition, et ce que ça change sur ma fiche
 * de paie. Ces phrases y répondent avec les nombres des barres, arrondis à
 * l'euro, et avec eux seuls : le résumé ne calcule rien que la carte ne montre
 * juste en dessous.
 *
 * ELLES SONT SYMÉTRIQUES, et c'est la règle qui a coûté à écrire. Le manque de
 * financement est dit pour le système actuel ET pour la proposition, dans les
 * mêmes mots et la même unité : le taire pour l'une aurait flatté l'autre.
 * C'est la décision de l'action 62, appliquée au résumé.
 *
 * Le salaire est le NET, quel que soit le mode : c'est lui qui arrive sur le
 * compte, et c'est celui que la section « Et pendant que vous cotisez »
 * chiffre. En brut, la proposition déplace surtout ce que l'employeur verse,
 * et « votre salaire brut baisse de 6 € » disait vrai d'une fiche de paie où
 * le net monte de trois cents.
 *
 * Les systèmes 2 et 3 n'y sont pas : ce ne sont pas des choix offerts à
 * l'électeur, mais des étalons, et la clé de lecture le dit juste dessous.
 */
function enBref(comparaison, saisie, montants, constants, capitaliseVolontaire,
  capitalise, finances) {
  const carriere = comparaison.carriere;
  const parametres = comparaison.parametres;
  const date = echapper(String(carriere.dateLiquidation));
  const accord = montants.net ? "nets" : "bruts";

  // Un montant mensuel, arrondi à l'euro, mis en avant.
  const somme = (annuel) => '<strong class="cle-texte">'
    + `${g.euros(montants.pension(annuel) / 12)}</strong>`;

  // Ce qui manque chaque mois pour tenir la promesse — celui des barres.
  const manque = (cle, capitalisee = 0.0) => {
    const finance = finances[cle] === undefined ? null : finances[cle];
    if (finance === null || finance.manque <= 0.0) {
      return 0.0;
    }
    const montant = constants[cle];
    return montant - finance.servie(montant, capitalisee);
  };

  const nonFinancee = (montant, aussi) => ` Elle${aussi ? " non plus" : ""} `
    + "n'est pas entièrement financée : il manque "
    + `${g.euros(montants.pension(montant) / 12)} par mois.`;

  // Le système actuel : la promesse, puis ce qui lui manque. Quand une
  // pension ne commence qu'après le départ (droit/departs.js), la retraite
  // n'est complète qu'à ce moment-là, et la phrase le dit.
  const actuel = constants.actuel;
  const complete = dernierDepart(comparaison);
  let phraseActuel = carriere.anneeLiquidation < parametres.annee_courante
    ? "Avec le système actuel, votre retraite est aujourd'hui de "
      + `${somme(actuel)} ${accord} par mois : celle de votre départ, en `
      + `${date}, revalorisée depuis comme le droit l'a fait.`
    : complete !== null && complete.rang > carriere.dateLiquidation.rang
      ? `Avec le système actuel, votre retraite serait de ${somme(actuel)} `
        + `${accord} par mois une fois toutes vos pensions servies, en `
        + `${echapper(String(complete))}, à ${age(carriere.ageAu(complete))} ; `
        + `elle commence en ${date}, à ${age(carriere.age_liquidation)}.`
      : `Avec le système actuel, votre retraite serait de ${somme(actuel)} `
        + `${accord} par mois, à partir ${deMois(date)}, à `
        + `${age(carriere.age_liquidation)}.`;
  if (!comparaison.actuel.liquidation_ouverte) {
    phraseActuel += " À cet âge, pourtant, le droit actuel ne vous "
      + "laisserait pas partir.";
  }
  const manqueActuel = manque("actuel");
  if (manqueActuel > 0.0) {
    phraseActuel += nonFinancee(manqueActuel, false);
  }

  // La proposition : ce qu'on touche sans rien ajouter, puis le plafond que les
  // points rendus permettent d'atteindre, puis ce qui lui manque. Qui est déjà
  // parti avant la bascule voit sa pension RECALCULÉE, et la phrase le dit.
  const liberal = constants.liberal;
  const plancher = liberal - capitaliseVolontaire;
  let phraseLiberal = carriere.anneeLiquidation < parametres.annee_bascule
    ? "Avec notre proposition, elle serait recalculée sur ce qui a été "
      + `cotisé : ${somme(plancher)} ${accord} par mois`
    : `Avec notre proposition, elle serait de ${somme(plancher)} ${accord} `
      + "par mois";
  const rendus = g.pourcentage(
    tauxCapitalisationVolontaireApplique(parametres), false, 0);
  if (capitaliseVolontaire > 0.0) {
    phraseLiberal += `, et jusqu'à ${somme(liberal)} si vous épargnez aussi `
      + `les ${rendus} de cotisation qu'elle vous rend`;
  }
  phraseLiberal += ".";
  const manqueLiberal = manque("liberal", capitalise);
  if (manqueLiberal > 0.0) {
    phraseLiberal += nonFinancee(manqueLiberal, manqueActuel > 0.0);
  }

  const phrases = [phraseActuel, phraseLiberal];
  // La fiche de paie : ce qui change tout de suite, et pour les actifs seuls.
  // Le plafond de la proposition suppose les points rendus ÉPARGNÉS : ce qu'il
  // en reste sur le salaire se dit dans la même phrase.
  const remuneration = comparaison.remuneration;
  if (remuneration !== null) {
    const gain = remuneration.gainNetMensuel;
    const sens = Math.abs(gain) < 0.5
      ? "ne change pas"
      : `${gain > 0 ? "augmente" : "baisse"} de `
        + `<strong class="cle-texte">${g.euros(Math.abs(gain))}</strong> `
        + "par mois";
    let phrase = "Pendant que vous travaillez, votre "
      + `${echapper(remuneration.libelleNet.toLowerCase())} ${sens} avec `
      + "notre proposition";
    if (capitaliseVolontaire > 0.0 && remuneration.verseLeVolontaire) {
      const apres = remuneration.gainNetMensuelApresVolontaire;
      let reste;
      if (Math.abs(apres) < 0.5) {
        reste = "ne change plus";
      } else if (apres > 0) {
        reste = `n'augmente plus que de ${g.euros(apres)}`;
      } else {
        reste = `baisse de ${g.euros(-apres)}`;
      }
      const pronom = feminin(remuneration.libelleNet) ? "elle" : "il";
      phrase += ` ; si vous épargnez les ${rendus} rendus, ${pronom} ${reste}`;
    }
    phrases.push(`${phrase}.`);
  }

  const unite = saisie.euros === parametres.annee_courante
    ? "en euros d'aujourd'hui"
    : `en euros de ${saisie.euros}`;
  // Le renvoi vers « qui paiera » ne s'écrit que si le dépliant existe : il
  // suit le manque du système actuel.
  const renvoi = manqueActuel > 0.0
    ? ` <a href="${g.route("/simuler", "resultats-financement")}" `
      + 'data-vers="resultats-financement">Qui paiera ce qui '
      + "manque ?</a>"
    : "";
  const corps = phrases.map((phrase) => `<p>${phrase}</p>`).join("");
  return '<section class="en-bref" aria-labelledby="en-bref">'
    + '<h3 class="surtitre" id="en-bref">En bref</h3>'
    + corps
    + `<p class="discret">Montants ${unite}, arrondis à l'euro.${renvoi}</p>`
    + "</section>";
}

/**
 * Les étages d'une pension du système 1, dans l'ordre où la page les écrit :
 * le code du champ `etage` des fiches de régime, le titre de son groupe dans
 * « Le détail du calcul », et ce que la ligne sous le montant en dit. Le
 * régime intégré vient en tête : sa pension tient lieu de la base.
 */
const ETAGES_ACTUEL = [
  ["integre", "Régime intégré, base et complémentaire à la fois",
    `de ${g.terme("régime intégré")}`],
  ["base", "Retraite de base", "de retraite de base"],
  ["complementaire", "Retraite complémentaire", "de retraite complémentaire"],
  ["additionnel", "Retraite additionnelle", "de retraite additionnelle"],
];

/**
 * Ce que le système 1 sert, étage par étage, dans les euros de son montant
 * affiché : ceux du départ, ou ceux d'aujourd'hui pour qui est déjà parti.
 *
 * Chaque régime porte sa ligne à son étage, et la part qu'il sert de la
 * majoration pour enfants, que le moteur compte à côté des lignes ; un minimum
 * contributif ou garanti est déjà dans la ligne du régime qui le sert. Pour qui
 * est déjà parti, la ligne est la pension que le régime sert aujourd'hui
 * (`aujourd_hui`) : menée par son coefficient, avec ce que « faire vivre » y
 * retire ou y ajoute — le plancher que les majorations ne relèvent pas, la
 * révision du minimum, la majoration de 2023, les relèvements. Le minimum
 * vieillesse, qu'aucun régime ne sert, est un terme à part. Rend `null` quand
 * ces termes ne font pas le total : la page n'écrit pas une somme fausse.
 *
 * `assiettes` dit, étage par étage, ce que la cotisation maladie frappe : les
 * lignes des régimes de `regimesMaladie`, sans leur majoration pour enfants ;
 * `lignes`, la pension de chacun de ses régimes, sans elle non plus : la SNCF
 * et les mines y prennent la leur.
 */
function etagesActuels(comparaison, catalogue, regimesMaladie = new Set(),
  regimesGeneraux = new Set()) {
  const actuel = comparaison.actuel;
  const servi = comparaison.aujourd_hui === null ? null : comparaison.aujourd_hui.actuel;
  const isoler = comparaison.parametres.isoler_capitalisation;
  const coefficients = new Map(
    servi === null ? [] : servi.regimes.map((r) => [r.regime, r.coefficient]));
  const etages = new Map();
  const assiettes = new Map();
  const generales = new Map();
  const lignes = new Map();
  // La `ligne` d'un régime, et non sa part de la majoration pour enfants : elle
  // seule paie une cotisation maladie.
  const porter = (code, montant, ligne = false) => {
    const regime = catalogue.obtenir(code);
    if (isoler && regime.hors_repartition) return;
    etages.set(regime.etage, (etages.get(regime.etage) ?? 0.0) + montant);
    if (!ligne) return;
    if (regimesMaladie.has(code)) {
      assiettes.set(regime.etage, (assiettes.get(regime.etage) ?? 0.0) + montant);
    }
    if (regimesGeneraux.has(code)) {
      generales.set(regime.etage, (generales.get(regime.etage) ?? 0.0) + montant);
    }
    if (!lignes.has(regime.etage)) lignes.set(regime.etage, new Map());
    const siennes = lignes.get(regime.etage);
    siennes.set(code, (siennes.get(code) ?? 0.0) + montant);
  };
  // Une pension qui n'est pas encore servie aujourd'hui (`droit/departs.js`) :
  // la ligne ne compose pas une retraite qui n'est pas complète.
  if (servi !== null && actuel.pensions_par_regime.some(
    (pension) => !servi.regimes.some((r) => r.regime === pension.regime))) {
    return null;
  }
  let minimum = 0.0;
  const pensions = servi === null
    ? actuel.pensions_par_regime.map((pension) => [pension.regime, pension.montant])
    : servi.regimes.map((r) => [r.regime, r.aujourd_hui]);
  for (const [code, montant] of pensions) porter(code, montant, true);
  for (const [code, part] of partsDeLaMajoration(
    actuel.avantages_appliques, servi === null ? null : `${servi.annee}-12-31`)) {
    porter(code, part * (coefficients.has(code) ? coefficients.get(code) : 1.0));
  }
  for (const avantage of actuel.avantages_appliques) {
    if (avantage.code === "minimum_vieillesse") minimum += avantage.montant;
  }
  if (servi !== null) minimum = servi.minimum_vieillesse;
  const total = servi === null ? actuel.pension_annuelle : servi.pension_annuelle;
  let somme = minimum;
  for (const montant of etages.values()) somme += montant;
  return Math.abs(somme - total) <= 0.01
    ? { etages, assiettes, generales, lignes, minimum, total } : null;
}

/**
 * Des parts arrondies à l'euro qui font, ensemble, leur total arrondi : la
 * méthode du plus fort reste. Arrondies une à une, trois parts de 1 000,40 €
 * feraient 3 000 € sous un total affiché de 3 001 €.
 */
function arrondisQuiSadditionnent(parts, total) {
  const arrondis = parts.map((part) => Math.floor(part));
  let reste = Number(formatFixe(total, 0))
    - arrondis.reduce((somme, arrondi) => somme + arrondi, 0);
  const ordre = parts.map((part, rang) => [part - arrondis[rang], rang])
    .sort((a, b) => b[0] - a[0] || a[1] - b[1]);
  for (const [, rang] of ordre) {
    if (reste <= 0) break;
    arrondis[rang] += 1;
    reste -= 1;
  }
  return arrondis;
}

/**
 * Sous le montant du système 1, ce qu'il additionne : la retraite de base et
 * ce qui s'y ajoute, dans l'unité du montant — mensuelle, nette ou brute, en
 * euros de l'année de référence. C'est ce que chaque caisse verse ; le
 * détail, régime par régime, est dans « Le détail du calcul ».
 *
 * `constant` est le montant annuel affiché, en euros constants : chaque étage
 * en prend sa part. En net, chacun paie la CSG, la CRDS et la CASA, et la
 * cotisation maladie de 1 % sur son assiette : les étages nets font ainsi le
 * total net, que la page calcule au taux de la personne.
 */
/**
 * Les hypothèses de projection du COR que la page Coût suit et que le
 * simulateur individuel ne suit pas (`conventions_cor`, config.py) : dites
 * sous un point d'interrogation, à côté des chiffres qu'elles déplacent.
 * Décision du propriétaire, le 5 octobre 2026.
 */
const HYPOTHESE_AGIRC_ARRCO = "le point de l'Agirc-Arrco suivrait les salaires "
  + "moins 1,16 % par an jusqu'en 2037, puis moins 0,86 %, une hypothèse que "
  + "la fédération dit « purement conventionnelle »";
const HYPOTHESES_DU_COR = `${HYPOTHESE_AGIRC_ARRCO} ; et la part des primes des `
  + "fonctionnaires monterait jusqu'en 2037, le point d'indice progressant "
  + "peu, ce qui baisse leur pension, calculée sans les primes";

/** La bulle de la page Coût : sur quelles hypothèses ses chiffres reposent. */
function bulleHypothesesCout() {
  return g.bulle(
    "Sur quelles hypothèses pour l'avenir ?",
    "Ces chiffres suivent les hypothèses du Conseil d'orientation des "
    + `retraites pour l'avenir : ${HYPOTHESES_DU_COR}. Ce ne sont pas des `
    + "règles de droit, mais ce que le COR suppose des décisions à venir ; "
    + "les suivre, c'est se comparer à lui. Comme lui, ils comptent les points "
    + "de l'Agirc-Arrco au taux moyen des entreprises. Le simulateur, lui, "
    + "retient le taux minimal de l'accord, et compte vos points à leur valeur "
    + "d'aujourd'hui, comme « Mon estimation retraite », le simulateur officiel.",
  );
}

/**
 * La bulle du système 1 dans le simulateur, quand la carrière a une
 * complémentaire Agirc-Arrco liquidée après le dernier barème publié : la
 * valeur future du point n'est écrite nulle part, et le chiffre suit la
 * convention du simulateur officiel, non celle du COR que la page Coût suit.
 */
function bulleConventionAgircArrco(comparaison, simulateur) {
  const catalogue = simulateur.catalogue;
  const valeurs = simulateur.scenarioActuel.valeursPoint;
  const derniere = valeurs.derniereAnneeServie("agirc_arrco");
  if (derniere === null || comparaison.carriere.anneeLiquidation <= derniere) return "";
  const aboutit = (code) => {
    let courant = code;
    for (let garde = 0; garde < catalogue.taille + 1 && courant; garde += 1) {
      if (courant === "agirc_arrco") return true;
      courant = catalogue.contient(courant) ? catalogue.obtenir(courant).integre_dans : null;
    }
    return false;
  };
  const complementaire = comparaison.actuel.pensions_par_regime.some(
    (pension) => pension.montant > 0 && aboutit(pension.regime));
  if (!complementaire) return "";
  return g.bulle(
    "Comment la complémentaire est-elle comptée ?",
    "Votre complémentaire Agirc-Arrco est comptée à la valeur du point "
    + "d'aujourd'hui, revalorisée comme les prix jusqu'à votre départ : la "
    + "convention de « Mon estimation retraite », le simulateur officiel, "
    + "auquel vous pouvez comparer ce chiffre. La valeur future du point "
    + "n'est écrite nulle part : les partenaires sociaux la décident chaque "
    + `année. Le Conseil d'orientation des retraites suppose que ${HYPOTHESE_AGIRC_ARRCO}. `
    + "La page Coût suit ses hypothèses, et cette part de votre pension y "
    + "serait un peu plus basse, d'autant plus que votre départ est lointain.",
  );
}

function compositionActuelle(comparaison, catalogue, montants, constant) {
  const composition = etagesActuels(comparaison, catalogue, montants.regimesMaladie,
    montants.regimesGeneraux);
  if (composition === null || composition.total <= 0 || constant <= 0) return "";
  const enConstants = (montant) => constant * montant / composition.total;
  // Chaque étage paie la cotisation de la SNCF et des mines sur ses propres
  // lignes, et le minimum vieillesse, qui n'en a pas, rien.
  const mensuel = (montant, assiette = 0, generale = 0, lignes = new Map()) =>
    montants.pensionDAssiette(enConstants(montant), enConstants(assiette),
      enConstants(generale), new Map([...lignes].map(
        ([code, ligne]) => [code, enConstants(ligne)]))) / 12;
  const termes = ETAGES_ACTUEL
    .filter(([etage]) => composition.etages.has(etage))
    .map(([etage, , libelle]) => [etage, libelle, mensuel(
      composition.etages.get(etage), composition.assiettes.get(etage) ?? 0,
      composition.generales.get(etage) ?? 0, composition.lignes.get(etage))]);
  if (composition.minimum > 0) {
    termes.push(["minimum", "de minimum vieillesse", mensuel(composition.minimum)]);
  }
  const arrondis = arrondisQuiSadditionnent(
    termes.map(([, , montant]) => montant), montants.pension(constant) / 12);
  const lus = termes.map(([etage, libelle], rang) => [etage, libelle, arrondis[rang]])
    .filter(([, , euros]) => euros > 0);
  if (lus.length === 1 && lus[0][0] === "integre") {
    return '<span class="composition">une seule pension, sans complémentaire à '
      + `part : votre régime est ${g.terme("intégré", "régime intégré")}</span>`;
  }
  if (lus.length < 2) return "";
  return `<span class="composition">${
    lus.map(([, libelle, euros]) => `${g.euros(euros)} ${libelle}`).join(" + ")}</span>`;
}

/**
 * Les quatre pensions que la page affiche, et la rente capitalisée.
 *
 * En euros constants de l'année de référence, et DE QUAND ? Du départ pour qui
 * n'est pas encore parti ; d'aujourd'hui pour qui l'est, parce que c'est la
 * pension qu'il touche et celle qu'il compare. Voir `lectureDesMontants`.
 */
function montantsAffiches(comparaison) {
  const aujourdhui = comparaison.aujourd_hui;
  if (aujourdhui !== null) {
    const convertir = (montant) => comparaison.aujourdhuiEnEurosConstants(montant);
    const courants = {
      actuel: aujourdhui.pension("actuel"),
      retroactif: aujourdhui.pension("notionnel_retroactif"),
      "retroactif-employeur": aujourdhui.pension("notionnel_retroactif_employeur"),
      liberal: aujourdhui.pensionTotale("notionnel_liberal"),
    };
    const constants = {};
    for (const [cle, montant] of Object.entries(courants)) {
      constants[cle] = convertir(montant);
    }
    return [constants, convertir(aujourdhui.rente_capitalisee),
      convertir(aujourdhui.rente_capitalisee_volontaire)];
  }

  // Le moteur ne calcule qu'un montant, en euros de l'année de liquidation. La
  // page n'en affiche qu'un, et ce n'est pas celui-là : le même ramené au
  // pouvoir d'achat de l'année de référence, seul à se comparer à un salaire ou
  // à un loyer que le lecteur connaît. La somme nominale du mois du départ —
  // des euros d'une année que personne n'a en poche — paraissait à côté : elle
  // doublait chaque ligne d'un second chiffre qu'il fallait une légende pour
  // distinguer du premier.
  const courants = {
    actuel: comparaison.actuel.pension_annuelle,
    retroactif: comparaison.notionnel_retroactif.pension_annuelle,
    "retroactif-employeur":
      comparaison.notionnel_retroactif_employeur.pension_annuelle,
    // La proposition sert DEUX lignes : la pension de répartition issue du
    // compte notionnel, et la rente du pilier capitalisé obligatoire. Le
    // montant affiché est leur somme — c'est ce qui tombe sur le compte du
    // retraité —, et la barre comme la glose disent aussitôt ce qui vient de
    // l'une et ce qui vient de l'autre.
    liberal: comparaison.notionnel_liberal.pension_totale,
  };
  // Chaque montant en euros constants de SON départ : celui de la
  // proposition peut être reporté par son âge légal de 65 ans.
  const constants = {};
  for (const [cle, montant] of Object.entries(courants)) {
    constants[cle] = comparaison.enEurosConstants(montant, SCENARIOS_DES_BARRES[cle]);
  }
  // La part de la rente qui vient des cinq points VOLONTAIRES, nommée à part
  // sous la barre : c'est la seule ligne de la page que personne n'impose, et
  // le lecteur doit pouvoir la retrancher de l'œil.
  // Chaque montant en euros constants de SON départ : celui de la
  // proposition peut être reporté par son âge légal de 65 ans.
  return [constants,
    comparaison.enEurosConstants(
      comparaison.notionnel_liberal.rente_capitalisation_obligatoire, "notionnel_liberal"),
    comparaison.enEurosConstants(
      comparaison.notionnel_liberal.rente_capitalisation_volontaire, "notionnel_liberal")];
}

/**
 * L'écart de chaque système au système actuel, tel que les barres le montrent.
 *
 * Pour un retraité, il se lit sur les pensions d'AUJOURD'HUI, celles que les
 * barres portent : un écart pris au départ démentirait les deux montants qu'il
 * est censé relier. Pour un actif, c'est celui du modèle, au départ.
 */
function ecartsAffiches(comparaison, constants) {
  if (comparaison.aujourd_hui === null) {
    return {
      actuel: null,
      retroactif: comparaison.variation("notionnel_retroactif"),
      "retroactif-employeur": comparaison.variation("notionnel_retroactif_employeur"),
      liberal: comparaison.variationTotale("notionnel_liberal"),
    };
  }
  const reference = constants.actuel;
  const ecarts = {};
  for (const cle of Object.keys(constants)) {
    if (cle === "actuel") ecarts[cle] = null;
    else ecarts[cle] = reference > 0 ? constants[cle] / reference - 1.0 : Number.NaN;
  }
  return ecarts;
}

/**
 * Les étages de l'estimation officielle, dans l'ordre de ses lignes : la
 * retraite de base, ou le régime intégré qui fait les deux, puis la
 * complémentaire et la retraite additionnelle.
 */
const ETAGES_ESTIMATION = [
  ["base", "Base"],
  ["integre", "Régime intégré"],
  ["complementaire", "Complémentaire"],
  ["additionnel", "Additionnelle"],
];

/**
 * Ce qui ouvre le premier départ quand ce n'est pas l'âge légal : les deux
 * départs anticipés que le moteur sert (`motif_ouverture`, droit/ouvrir).
 */
const OUVERTURES_EN_CLAIR = {
  carriere_longue: "carrière longue",
  handicap: "handicap",
};

/**
 * Ce qu'est un départ de l'estimation, ou ce qu'un régime y atteint, dit en
 * quelques mots.
 */
function departEnClair({ quoi, motif_ouverture: motif }) {
  if (quoi.includes("legal")) {
    const tot = OUVERTURES_EN_CLAIR[motif] ?? "âge légal";
    return quoi.includes("taux_plein") ? `${tot}, taux plein` : `${tot}, avec décote`;
  }
  return quoi.includes("automatique") ? "taux plein automatique" : "taux plein";
}

/**
 * Ce qu'est un départ de l'estimation, et ses trimestres pour ceux qu'il
 * requiert. Quand les régimes de la carrière n'ont pas les mêmes âges
 * (`par_regime`), chacun de ceux qui y atteignent le leur est nommé, de son nom
 * `court`, et la durée est celle qu'ils opposent, la plus longue.
 */
function departDecrit(depart, court) {
  const { par_regime: regimes } = depart;
  const quoi = regimes === null ? departEnClair(depart)
    : regimes.map((un) => `${[...new Set(un.regimes.map(court))].join(" et ")} : `
      + departEnClair(un)).join(" ; ");
  const requis = regimes === null ? depart.trimestres_requis
    : Math.max(...regimes.map((un) => un.trimestres_requis));
  return `${quoi}, ${depart.trimestres}${"\u202f"}trimestres pour ${requis}${"\u202f"}requis`;
}

/**
 * Le système 1 au format de « Mon estimation retraite » (info-retraite.fr),
 * l'estimation que chacun consulte : à chaque âge que sa synthèse chiffre — au
 * plus tôt, au taux plein, au taux plein automatique —, ses trimestres, pour
 * ceux que la génération requiert, le brut mensuel de chaque étage, en euros
 * de l'année de référence, le total, puis le net. La dernière colonne reçoit
 * le total brut que l'estimation officielle affiche au même âge, et l'écart
 * s'écrit à côté. Une carrière qui mêle des régimes aux âges différents a ceux
 * de chacun, et la ligne le nomme (`departDecrit`) ; l'estimation ne s'y
 * recopie qu'aux trois âges qui valent pour toute la carrière (`recopie`,
 * contexte.js).
 *
 * LES CHAMPS APPARTIENNENT AU FORMULAIRE DU HAUT (`form="simulateur"`) : ils
 * partent avec le reste de la saisie, dans l'adresse, et restent dans le
 * navigateur comme elle — le chapeau de la page le dit pour tout, et la
 * section ne le redit pas. Ils n'entrent dans aucun calcul.
 *
 * Le net retire, à chaque âge, ce que prélève SA tranche de CSG — sous la
 * présomption, le revenu fiscal du foyer est fait de cette pension seule —, et
 * la cotisation maladie de 1 % sur sa propre part complémentaire, aux deux
 * taux du haut. Rien pour qui est déjà parti, ni pour qui saisit sa pension :
 * l'estimation officielle chiffre un départ à venir.
 */
function estimationOfficielle(contexte, saisie, montants, departs) {
  if (departs.length === 0) return "";
  const mensuel = (depart, etage) => (depart.etages[etage] ?? 0.0) / 12;
  const etages = ETAGES_ESTIMATION.filter(([etage]) =>
    departs.some((depart) => mensuel(depart, etage) >= 0.5));
  const recopies = departs.map(({ recopie }) =>
    (recopie === null ? null : saisie[`estimation_${recopie}`]));
  const compare = recopies.some((valeur) => valeur !== null);
  const parRegime = departs.some((depart) => depart.par_regime !== null);
  const { court } = fichesDesRegimes(contexte);
  const lignes = departs.map((depart, rang) => {
    const [annee, mois] = depart.date.split("-").map(Number);
    const total = depart.total / 12;
    const recopie = recopies[rang];
    const nom = `estimation_${depart.recopie}`;
    const champ = depart.recopie === null ? "—"
      : `<input type="number" class="recopie" id="${nom}" name="${nom}" `
        + 'form="simulateur" min="1" step="1" inputmode="numeric" '
        + `value="${recopie === null ? "" : echapper(nombreBrut(recopie))}" `
        + `aria-label="Votre estimation officielle à ${echapper(age(depart.age))}, total brut">`;
    const ecart = recopie === null ? "—"
      : `${eurosSigne(total - recopie, false)} `
        + `<span class="discret">(${g.pourcentage(total / recopie - 1, true)})</span>`;
    // Les étages arrondis font le total arrondi, comme sous les barres.
    const parts = arrondisQuiSadditionnent(
      etages.map(([etage]) => mensuel(depart, etage)), total);
    return [
      `${age(depart.age)}<span class="aide">${echapper(String(new DateMois(annee, mois)))}, `
        + `${departDecrit(depart, court)}</span>`,
      ...parts.map((part) => g.euros(part)),
      g.euros(total),
      g.euros(montants.netDUnDepart(depart.total, depart.assiette_maladie,
        depart.minimum_vieillesse, depart.assiette_regime_general) / 12),
      champ,
      ...(compare ? [ecart] : []),
    ];
  });
  const tableau = g.tableau(
    ["Départ", ...etages.map(([, libelle]) => libelle), "Total brut", "Net avant impôt",
      "Votre estimation", ...(compare ? ["Écart"] : [])],
    lignes,
    ["", ...etages.map(() => "nombre"), "nombre", "nombre", "nombre",
      ...(compare ? ["nombre"] : [])],
    `Le système 1, par mois, en euros de ${saisie.euros}`, true);
  // Ce que le net retire : la tranche du foyer, ou, hors de France, la
  // cotisation maladie que doit qui relève de l'assurance maladie française.
  let leNet;
  if (montants.nonResident) {
    leNet = montants.couvert
      ? "Le net retire la cotisation maladie d'un non-résident : "
        + `${g.pourcentage(montants.tauxRegimeGeneral, false, 1)} sur la base du régime `
        + `général, ${g.pourcentage(montants.tauxMaladie, false, 1)} sur la complémentaire.`
      : "Le net vaut le brut : résidant hors de France, vous n'êtes pas prélevé.";
  } else {
    leNet = "Le net retire, à chaque âge, la CSG, la CRDS et la CASA de la tranche que "
      + "fixe le revenu fiscal de votre foyer ("
      + (montants.revenuPresume ? "présumé fait de cette pension seule, abattue de 10 %"
        : "celui que vous avez dit")
      + "), et 1 % de cotisation maladie sur la complémentaire aux deux taux du haut.";
  }
  const minimum = departs.some((depart) => depart.minimum_vieillesse / 12 >= 0.5)
    ? " Le minimum vieillesse n'y est pas : l'estimation officielle ne le compte pas."
    : "";
  return `
<h2 id="estimation-officielle">Comme votre estimation officielle</h2>
<p class="chapeau">Le système 1 au format de « Mon estimation retraite », sur
<a href="https://www.info-retraite.fr/">info-retraite.fr</a>. Recopiez le total brut
de la vôtre dans la colonne « Votre estimation » : l'écart s'affiche à côté.</p>${parRegime ? `
<p>Vos régimes n'ont pas tous les mêmes âges : chaque ligne nomme celui qui
atteint le sien. Le total compte toutes vos pensions, même celles qui ne
commencent que plus tard.</p>` : ""}
<div class="carte estimation-officielle">
  ${tableau}
  <p class="comparer"><button type="submit" form="simulateur" id="comparer-estimation">Comparer</button></p>
  <p class="discret">${leNet} Vos revenus à venir suivent le salaire moyen ;
  l'estimation officielle leur prête « une évolution régulière », un peu plus
  rapide.${minimum}</p>
</div>`;
}

/**
 * L'âge à attendre quand le droit n'ouvre pas le départ demandé, tel que la page le `dite`, et la carrière
 * `poursuivie` jusqu'à lui. C'est celui de la carrière arrêtée à ce départ : le conducteur qui s'arrête ne
 * conduit plus à l'âge des conducteurs, et le droit lui en oppose un autre une fois là. Un texte postérieur
 * peut l'ouvrir plus tôt que l'âge opposé au départ demandé (`premiereOuverture`) : l'avocat de soixante ans
 * en 2003 n'attend pas soixante-cinq ans, mais 2004. À qui travaille encore, la page dit aussi le premier
 * départ de l'estimation (`departs`), si continuer l'ouvre plus tôt.
 */
function attenteDuDroit(contexte, saisie, { carriere, actuel }, departs) {
  if (actuel.age_ouverture_opposable === null) {
    return { dite: "", poursuivie: carriere };
  }
  const { scenarioActuel } = contexte.simulateur(saisie.parametres(contexte.base));
  const arretee = (quand) => scenarioActuel.calculer(
    carriere.liquideeAu(saisie.partantA(quand).dateLiquidation));
  const confirme = (quand) => {
    const oppose = arretee(quand).age_ouverture_opposable;
    return oppose !== null && oppose > quand + 1e-9 ? confirme(oppose) : quand;
  };
  // Son âge atteint, et non la seule complémentaire, qui s'ouvre avant la pension de base.
  const ouvre = ({ liquidation_ouverte: ouverte, age_ouverture_opposable: oppose }, quand) => (
    ouverte && (oppose === null || enMois(oppose) <= enMois(quand)));
  const oppose = confirme(actuel.age_ouverture_opposable);
  const date = premiereOuverture(scenarioActuel, carriere);
  const datee = date === null ? Infinity : carriere.ageAu(date);
  const attendu = datee < oppose - 1e-9 && ouvre(arretee(datee), datee) ? datee : oppose;
  const premier = departs.find(({ quoi }) => quoi.includes("legal"))?.age ?? Infinity;
  if (premier <= carriere.age_liquidation || premier >= attendu - 1e-9) {
    return { dite: ` — il faut attendre ${age(attendu)}`, poursuivie: carriere };
  }
  const poursuivie = contexte.carriere(saisie.partantA(premier));
  if (ouvre(arretee(premier), premier)) {
    return { dite: ` — il faut attendre ${age(premier)}`, poursuivie };
  }
  const veille = carriere.dateLiquidation.plusMois(-1).annee;
  const travaille = carriere.lignes.some(({ annee, type_periode: nature }) => (
    annee === veille && nature === "emploi"));
  return travaille && ouvre(scenarioActuel.calculer(poursuivie), premier)
    ? { dite: ` — il faut attendre ${age(attendu)}, ou ${age(premier)} si vous continuez de `
      + "travailler jusque-là", poursuivie }
    : { dite: ` — il faut attendre ${age(attendu)}`, poursuivie: carriere };
}

function resultats(contexte, saisie, comparaison = contexte.simuler(saisie)) {
  const carriere = comparaison.carriere;

  const [constants, capitalise, capitaliseVolontaire] = montantsAffiches(comparaison);
  const ecarts = ecartsAffiches(comparaison, constants);
  const reference = Math.max(...Object.values(constants)) || 1.0;

  // Ce que les comptes du système financent de chacun de ces montants, à la
  // date où celui qui lit partirait. Le montant reste celui de la règle —
  // c'est ce que le système PROMET, et le scénario 1 est le droit en vigueur,
  // rien d'autre ; ce second chiffre est ce que les recettes de ses années de
  // retraite paient. Les afficher l'un sans l'autre serait mentir dans un sens
  // ou dans l'autre.
  const finances = financements(contexte, comparaison);

  const uniteReference = saisie.euros === comparaison.parametres.annee_courante
    ? "par mois, en euros d'aujourd'hui"
    : `par mois, en euros de ${saisie.euros}`;

  // Le salaire net que chaque système laisse PENDANT la carrière, à côté de la
  // pension qu'il servira APRÈS. Les trois premiers prélèvent la même chose :
  // le même nombre y paraît donc trois fois, et c'est le propos — seul le
  // système 4 déplace la fiche de paie.
  const remuneration = comparaison.remuneration;
  const montants = Montants.depuis(
    saisie, contexte.simulateur(comparaison.parametres), comparaison);
  const nets = {};
  if (remuneration !== null) {
    const referencePaie = remuneration.reference;
    nets.actuel = montants.salaire(referencePaie.droitEnVigueur);
    nets.retroactif = montants.salaire(referencePaie.droitEnVigueur);
    nets["retroactif-employeur"] = montants.salaire(referencePaie.droitEnVigueur);
    nets.liberal = montants.salaire(referencePaie.proposition);
  }

  /**
   * Le second chiffre de la ligne : ce qu'on touche en travaillant.
   *
   * Volontairement plus petit que la pension — la page compare des pensions, et
   * le salaire est ce qu'on met EN REGARD. L'écart n'est écrit que là où il y
   * en a un, pour que les trois premières lignes se lisent comme ce qu'elles
   * sont : le même salaire net.
   */
  const salaire = (cle) => {
    if (!(cle in nets)) {
      return "";
    }
    const net = nets[cle];
    const ecart = net - nets.actuel;
    // À l'euro, comme les montants : un écart de moins d'un demi-euro par
    // mois s'écrirait « +0 € », et ne s'écrit donc pas.
    const mention = Math.abs(ecart / 12) >= 0.5
      ? `<span class="ecart">${eurosSigne(ecart / 12, false)} `
        + "par mois</span>"
      : "";
    return `
      <span class="chiffre salaire">
        <span class="categorie">salaire</span>
        <span class="somme">${g.nombre(net / 12, 0)}</span>
        <span class="unite">${montants.uniteSalaire}</span>
        ${mention}
      </span>`;
  };


  const bloc = (cle, titre, glose, variation, tauxRemplacement,
                partCapitalisee = 0.0, partVolontaire = 0.0, composition = "",
                appel = "") => {
    const montant = constants[cle];
    const variationHtml = variation === null
      ? '<span class="discret">référence</span>'
      : `<strong>${g.pourcentage(variation, true)}</strong>`;
    // La barre du système qui porte un pilier capitalisé est coupée en deux :
    // la répartition pleine, la capitalisation hachurée. Même couleur — c'est
    // le même système —, autre texture — ce n'est pas la même promesse.
    const repartition = montant - partCapitalisee;
    // La barre montre ce que les comptes paient, puis ce qui manque pour tenir
    // la promesse — même couleur, quasi effacée. Un système dont les comptes
    // couvrent la promesse n'a pas de seconde tranche.
    const finance = finances[cle] === undefined ? null : finances[cle];
    const manque = finance !== null && finance.manque > 0
      ? repartition * finance.manque : 0.0;
    let barre = `<span style="width:${formatFixe((repartition - manque) / reference * 100, 1)}%"></span>`;
    if (manque > 0) {
      barre += `<span class="manque" style="width:${formatFixe(manque / reference * 100, 1)}%"></span>`;
    }
    // De quoi le montant est fait, sous lui : les étages du système 1, ou
    // la répartition et la rente capitalisée de la proposition.
    let partage = composition;
    if (partCapitalisee > 0) {
      barre += `<span class="capitalise" style="width:${formatFixe(partCapitalisee / reference * 100, 1)}%"></span>`;
      // Trois montants nommés plutôt que deux dès qu'il y a du volontaire, ET
      // LE PLANCHER ÉCRIT ENTRE LES DEUX : additionner en silence une épargne
      // facultative à une cotisation obligatoire ferait promettre un montant
      // que le lecteur n'aura que s'il la verse. Le grand nombre dit donc
      // « jusqu'à », et cette ligne dit ce qu'il touche sans rien ajouter,
      // puis ce que les cinq points rendus lui ajoutent s'il les place.
      // « Sans risque » est le placement du pilier, des titres d'État portés
      // jusqu'à leur échéance, et c'est ce qui autorise le mot « jusqu'à » :
      // le montant du haut s'atteint par une décision, pas par un coup de
      // bourse.
      //
      // Les termes s'additionnent à l'euro près : arrondis un à un,
      // 2 316 + 10 + 10 faisaient 2 336 € sous « jusqu'à 2 337 ». Le montant
      // et le plancher gardent chacun leur arrondi — celui du grand nombre,
      // celui du résumé en tête de page —, la rente volontaire est leur
      // écart, et le plancher se partage entre répartition et rente
      // obligatoire au plus fort reste.
      const mensuel = (annuel) => montants.pension(annuel) / 12;
      const arrondi = (annuel) => Number(formatFixe(mensuel(annuel), 0));
      const plancher = montant - partVolontaire;
      const [enRepartition, obligatoire] = arrondisQuiSadditionnent(
        [mensuel(repartition), mensuel(partCapitalisee - partVolontaire)],
        mensuel(plancher));
      const volontaire = arrondi(montant) - arrondi(plancher);
      const detail = partVolontaire > 0 ? `
        ${g.euros(obligatoire)}
        de rente capitalisée obligatoire — soit
        ${g.euros(enRepartition + obligatoire)} par
        mois sans rien ajouter — et
        ${g.euros(volontaire)} de plus si
        vous placez les cinq points rendus, sans risque` : `
        ${g.euros(obligatoire)} de rente
        capitalisée, par mois`;
      partage = `
      <span class="composition">${g.euros(enRepartition)}
        de pension par répartition +${detail}</span>`;
    }
    // Le troisième chiffre n'apparaît QUE là où le coefficient est sous un,
    // c'est-à-dire là où le système promet plus que ses comptes ne rentrent.
    // Au-dessus de un, il dirait « financé : 927 € » sous une pension de
    // 265 € — or un coefficient supérieur à un ne promet aucune pension plus
    // élevée : il dit qu'un système AURAIT DE QUOI servir davantage, ce que
    // personne n'a décidé. La marge est donc écrite en toutes lettres dans la
    // glose, et jamais convertie en euros.
    let chiffreFinance = "";
    if (finance !== null && finance.manque > 0) {
      const servie = finance.servie(montant, partCapitalisee);
      // Le manque EN EUROS, sous le chiffre, dans l'idiome que le salaire
      // utilise déjà pour son écart. C'est lui que le lecteur retient :
      // « 87 % » est un taux, « il manque 393 € par mois » est une somme
      // qu'on compare à un loyer.
      const manqueMensuel = montants.pension(montant - servie) / 12;
      chiffreFinance = `
      <span class="chiffre finance">
        <span class="categorie">vraiment payé</span>
        <span class="somme">${g.nombre(montants.pension(servie) / 12, 0)}</span>
        <span class="unite">${montants.unitePension}</span>
        <span class="ecart">il manque ${g.euros(manqueMensuel)} par mois</span>
      </span>`;
    }
    // La carte d'un système : son nom, ses chiffres et sa barre, que les
    // quatre cartes alignent côte à côte. Ce qu'il mesure, de quoi son
    // montant est fait et ce qu'il vaut au regard du système actuel se
    // déplient dessous : écrits sous chaque montant, ils étageaient les
    // quatre systèmes sur deux écrans de téléphone, et l'on ne pouvait plus
    // les comparer.
    return `
<div class="scenario">
  <div class="entete">
    <span class="titre">${echapper(titre)}</span>
    <span class="montant">${salaire(cle)}
      <span class="chiffre principal">
        <span class="categorie">${partVolontaire > 0 ? "retraite jusqu'à"
    : "retraite"}</span>
        <span class="somme">${g.nombre(montants.pension(montant) / 12, 0)}</span>
        <span class="unite">${montants.unitePension}</span>${appel}
      </span>${chiffreFinance}
    </span>
  </div>
  <div class="barre ${cle}">${barre}</div>
  <details class="mesure">${g.sommaire("Ce qu'il mesure"
    + `<span class="hors-ecran"> : ${echapper(titre)}</span>`)}${partage}
  <div class="glose">${glose} · ${g.terme("taux de remplacement")}
    ${g.pourcentage(montants.tauxRemplacement(tauxRemplacement, cle === "liberal"))} ·
    écart au système actuel : ${variationHtml}${gloseFinancement(finance)}</div>
  </details>
</div>`;
  };

  // La glose porte ce que le titre ne dit plus : DEPUIS QUAND la carrière est
  // recalculée, et à quel taux. C'est ce qui explique l'ordre des montants.
  const scenarios = bloc("actuel", "1. Système de répartition actuel",
    "le droit en vigueur, minima et majorations compris",
    ecarts.actuel, comparaison.tauxRemplacementActuel, 0.0, 0.0,
    compositionActuelle(comparaison, contexte.simulateur(comparaison.parametres).catalogue,
      montants, constants.actuel),
    bulleConventionAgircArrco(comparaison, contexte.simulateur(comparaison.parametres)))
    + bloc("retroactif", "2. Ce que vous avez cotisé, part salariale seule",
      "toute la carrière recalculée depuis 1941, sur la seule part "
      + "salariale — 11,3 % du brut pour un salarié du privé",
      ecarts.retroactif,
      comparaison.tauxRemplacementRetroactif)
    + bloc("retroactif-employeur",
      "3. Ce que vous avez cotisé, part salariale + patronale",
      "la même carrière recalculée depuis 1941, les deux parts "
      + "comprises — les 28 % prélevés aujourd'hui",
      ecarts["retroactif-employeur"],
      comparaison.tauxRemplacement("notionnel_retroactif_employeur"))
    + bloc("liberal",
      "4. La proposition du Parti libéral français",
      `le système 3 jusqu'à ${saisie.bascule}, puis `
      + `${g.pourcentage(comparaison.parametres.taux_cotisation_liberal, false, 0)} `
      + "pour tous en répartition, "
      + `${g.pourcentage(comparaison.parametres.taux_capitalisation_obligatoire, false, 0)} `
      + "capitalisés par-dessus et "
      + `${g.pourcentage(tauxCapitalisationVolontaireApplique(comparaison.parametres), false, 0)} `
      + "que vous ajoutez librement pour cotiser autant qu'aujourd'hui "
      + `(${g.pourcentage(tauxRetraitePropose(comparaison.parametres), false, 0)} `
      + "en tout), les uns comme les autres placés sans risque — plus "
      + "une garantie vieillesse payée par l'impôt",
      ecarts.liberal,
      comparaison.tauxRemplacementTotal("notionnel_liberal"),
      capitalise, capitaliseVolontaire);

  // Deux repères que tout le monde lit : la durée cotisée et le départ. Le
  // coefficient de conversion et le capital notionnel sont descendus dans
  // « Le détail du calcul », à côté de la chaîne qu'ils servent à refaire.
  const fiches = [
    g.fiche("années cotisées", String(carriere.anneesCotisees.length)),
    // La date, et pas seulement l'année : la pension prend effet le premier du
    // mois, et c'est ce mois que l'utilisateur vient de choisir.
    g.fiche("départ à la retraite", `${age(carriere.age_liquidation)} `
      + `<span class="discret">en ${carriere.dateLiquidation}</span>`),
  ].join("");

  let capitalisation = "";
  if (comparaison.actuel.pension_hors_repartition > 0) {
    const montant = comparaison.aujourd_hui !== null
      ? comparaison.aujourdhuiEnEurosConstants(
        comparaison.aujourd_hui.actuel.pension_hors_repartition)
      : comparaison.enEurosConstants(comparaison.actuel.pension_hors_repartition);
    capitalisation = '<p class="discret">Hors répartition, servi à part : '
      + `${g.euros(montant / 12)} par mois de RAFP, en euros de ${saisie.euros} `
      + "comme les quatre montants ci-dessus."
      + g.bulle(
        "Pourquoi le RAFP est servi à part",
        "Ce régime est PROVISIONNÉ — sa rente sort d'un placement, non de la "
        + "cotisation des actifs —, si bien qu'une réforme de la répartition "
        + "ne l'atteint pas. Il est donc retiré des six totaux et servi à "
        + "l'identique dans les quatre systèmes : c'est la seule façon de "
        + "comparer ce qui est comparable.",
      )
      + "</p>";
  }

  let minimum = "";
  if (comparaison.actuel.minimum_applique) {
    minimum = '<p class="discret">Le minimum contributif s\'applique dans le '
      + "système 1 ; il est supprimé dans les systèmes notionnels, et la "
      + "proposition lui substitue sa garantie vieillesse.</p>";
  }

  const departs = contexte.departsDeLEstimation(saisie);
  let carriereQuiOuvre = carriere;
  let ouverture = "";
  if (!comparaison.actuel.liquidation_ouverte) {
    const { dite: attente, poursuivie } = attenteDuDroit(contexte, saisie, comparaison, departs);
    carriereQuiOuvre = poursuivie;
    ouverture = '<p class="note avertissement">'
      + g.icone("triangle-alert", "Avertissement")
      + "<span>Le droit en vigueur <strong>n'ouvre pas"
      + "</strong> cette liquidation à "
      + `${age(carriere.age_liquidation)}${attente}. `
      + "Ni l'âge légal du régime, ni le départ anticipé pour carrière longue "
      + "ou pour handicap ne le permettent. Le montant du système 1 reste "
      + "calculé, parce qu'il "
      + "faut bien comparer les quatre systèmes sur la même carrière, mais il "
      + "ne décrit aucune pension que le système actuel servirait.</span></p>";
  }

  const report = reportProposition(comparaison);
  const echelonnes = departsEchelonnes(contexte, comparaison)
    + demandesNonSuivies(contexte, comparaison);
  const progressive = retraiteProgressive(comparaison);
  const temporaires = prestationsTemporaires(comparaison);
  const cumulApresDepart = cumulEmploiRetraite(contexte, comparaison);
  const horsDeFrance = carriereHorsDeFrance(contexte, comparaison, montants);

  const fiabilite = '<p class="discret" style="margin-top:1.5rem">Fiabilité du '
    + 'résultat : <span class="etiquette-fiabilite">'
    + `${echapper(g.fiabiliteEnClair(nomFiabilite(comparaison.fiabilite)))}</span></p>`;
  // La clé de lecture, avant les chiffres. Aucun titre ne disait qu'il n'y a
  // qu'une carrière, ni que le premier est la référence des autres, ni lequel
  // est la proposition.
  const lecture = `
<p class="note resume"><strong>Quatre calculs pour votre carrière.</strong>
Le système 1 applique les règles d'aujourd'hui. C'est la référence.
Le système 4 est notre proposition. Les systèmes 2 et 3 ne sont pas des
propositions : ils mesurent ce que vaudraient vos seules cotisations.
Trois chiffres par ligne : votre <strong>salaire</strong> pendant que vous
cotisez, la <strong>pension</strong> que le système promet une fois retraité,
et, quand ses recettes n'y suffisent pas, ce qu'elles en paient
<strong>vraiment</strong> — en ${montants.mot} tous les trois,
${uniteReference}.</p>`;

  // Ce qu'il faut savoir pour lire les chiffres, sous les barres : que le
  // troisième n'est pas une prévision, et le taux de CSG que le net suppose.
  // Le renvoi passe par `data-vers` : un lien « #resultats-financement »
  // prenait la place du lecteur dans l'adresse, et lui faisait perdre sa
  // simulation.
  let aSavoir = "";
  if (Object.values(finances).some((finance) => finance.manque > 0.0)) {
    aSavoir = "Le chiffre « vraiment payé » n'est pas une prévision : il dit de "
      + "combien les comptes du système sont courts — "
      + `<a href="${g.route("/simuler", "resultats-financement")}" data-vers="resultats-financement">`
      + "qui peut payer la différence</a>. ";
  }
  aSavoir = `<p class="discret">${aSavoir}${noteDuMode(montants)}</p>`;

  // Le relevé contrôlé à son revenu : le résumé du relevé y renvoie, le
  // dépliant le montre (action 138, étape 10).
  const controle = contexte.controleDuReleve(saisie);

  // Le résumé d'abord, la clé de lecture ensuite, les montants enfin, et les
  // repères techniques après eux.
  return `
<h2 id="resultats" tabindex="-1">Résultats\
${lectureDesMontants(comparaison, saisie)}</h2>
${enBref(comparaison, saisie, montants, constants, capitaliseVolontaire,
    capitalise, finances)}
${lecture}
${revenuDeduit(contexte, comparaison, saisie, montants)}
<div class="carte">
  ${basculeMontants(saisie, contexte.echelle(saisie), montants.tauxPension)}
  <div class="scenarios">${scenarios}</div>
  ${aSavoir}
  ${fiabilite}
  ${capitalisation}
  ${minimum}
  ${ouverture}${hypothesesDesRegimesSpeciaux(contexte, saisie, comparaison, carriereQuiOuvre)}\
${avantSonAffiliation(contexte, comparaison)}\
${sansPensionDeSonRegime(contexte, comparaison)}\
${chomageSansRegime(contexte, comparaison)}\
${echelonnes}${progressive}${temporaires}${cumulApresDepart}${horsDeFrance}
  ${report}
</div>
<div class="carte">
  <div class="fiches">${fiches}</div>
  ${resumeParcours(contexte, saisie, controle)}
</div>
${estimationOfficielle(contexte, saisie, montants, departs)}
${salaireNet(comparaison, saisie, contexte.paquet)}
${reversionDuConjoint(contexte, comparaison, saisie, montants)}
<h2>Pour aller plus loin</h2>
<p class="chapeau">Le détail du calcul, rangé par question : ouvrez ce que vous
voulez voir.</p>
${releveControle(controle)}${pensionDAujourdhui(contexte, comparaison, saisie)}
${financement(contexte, comparaison, finances, montants)}
${trajectoire(contexte, comparaison, saisie)}${avantEtApresLeDepart(contexte, comparaison, saisie)}
${partirPlusTotOuPlusTard(contexte, saisie)}${avecOuSansLaReforme(contexte, saisie, montants)}
${fourchette(contexte, saisie, comparaison)}
${decomposition(contexte, saisie, comparaison)}
${contributionEmployeur(comparaison)}
${garantieVieillesse(comparaison, saisie)}
${pilierCapitalise(comparaison, saisie)}
${detail(contexte, comparaison)}
`;
}

/**
 * Les étages de la pension du départ, dans l'ordre des rangées de
 * `avantEtApresLeDepart` : ceux du système 1, puis le compte d'un système
 * notionnel et le pilier capitalisé de la proposition (`etagesAuDepart`,
 * cycle-de-vie.js).
 */
const ETAGES_DU_DEPART = [
  ...ETAGES_ACTUEL.map(([etage, titre]) => [etage, titre]),
  [ETAGE_NOTIONNEL, "Compte notionnel"],
  [ETAGE_CAPITALISE, "Pilier capitalisé"],
];

/**
 * Ce que le montant d'un système compte de plus que sa pension par étage : ce
 * que l'impôt finance, le minimum vieillesse au système 1, la garantie
 * vieillesse dans la proposition.
 */
const FINANCE_PAR_L_IMPOT = {
  actuel: "le minimum vieillesse",
  notionnel_liberal: "la garantie vieillesse",
};

/**
 * La pension du départ, étage par étage, et le revenu autour du départ (action
 * 138, étape 9) : les tableaux 1 et 2 de Typfallsmodellen, le modèle des cas
 * types de Pensionsmyndigheten (registre, `typfallsmodellen`). D'abord chaque
 * étage de la pension du premier mois servi, en part du dernier revenu, sous
 * les quatre systèmes, et dessous leur somme, le taux de remplacement brut,
 * puis le net et l'après-impôt (`pensionParEtage`, cycle-de-vie.js) ; les
 * parts, arrondies au dixième de point, font leur total. Comme tout le cycle de
 * vie, elles ne comptent que ce que les cotisations financent : quand le
 * montant d'un système y ajoute ce que l'impôt finance, la page le dit. Puis le
 * revenu de chaque année du système 1, de dix ans avant celle du départ à dix
 * ans après (`revenusAutourDuDepart`), par an, en euros de la page. Le net et
 * l'impôt sont ceux de « Partir plus tôt ou plus tard », de l'OCDE : une
 * personne seule, le barème suivant les prix ; sans fiche de paie, ni l'un ni
 * l'autre. Rien pour une saisie par la pension, dont la carrière est
 * reconstituée, ni quand le modèle refuse la carrière.
 */
function avantEtApresLeDepart(contexte, comparaison, saisie) {
  if (saisie.parPension) return "";
  const simulateur = contexte.simulateur(comparaison.parametres);
  let pensions;
  let annees;
  try {
    const systemes = fluxDesSystemes(simulateur, comparaison, { nets: true, impot: "prix" });
    pensions = SCENARIOS_AFFICHES.map(([scenario]) =>
      pensionParEtage(simulateur, comparaison, scenario, systemes));
    annees = revenusAutourDuDepart(simulateur, comparaison, "actuel", systemes);
  } catch (erreur) {
    if (fauteDeProgramme(erreur)) throw erreur;
    return "";
  }
  if (pensions[0].remplacement_brut === null) return "";
  const numeros = SCENARIOS_AFFICHES.map(([, libelle]) => libelle.split(".")[0]);
  const ouRien = (valeur, rendu) => (valeur === null ? "—" : rendu(valeur));
  const taux = (valeur) => ouRien(valeur, (v) => g.pourcentage(v));

  // Les parts de chaque système en dixièmes de point, qui font son total.
  const parts = pensions.map((pension) => {
    const servis = Object.keys(pension.parts);
    const dixiemes = arrondisQuiSadditionnent(
      servis.map((etage) => 1000 * pension.parts[etage]), 1000 * pension.remplacement_brut);
    return new Map(servis.map((etage, rang) => [etage, dixiemes[rang] / 1000]));
  });
  const etages = g.tableau(
    ["En part du dernier revenu", ...numeros.map((numero) => `Système ${numero}`)],
    [
      ...ETAGES_DU_DEPART
        .filter(([etage]) => parts.some((siennes) => siennes.has(etage)))
        .map(([etage, titre]) => [echapper(titre), ...parts.map((siennes) =>
          (siennes.has(etage) ? g.pourcentage(siennes.get(etage)) : "—"))]),
      ["Taux de remplacement brut", ...pensions.map((p) => taux(p.remplacement_brut))],
      ["Taux de remplacement net", ...pensions.map((p) => taux(p.remplacement_net))],
      ["Taux de remplacement après impôt",
        ...pensions.map((p) => taux(p.remplacement_apres_impot))],
    ],
    ["", ...numeros.map(() => "nombre")],
    "La pension du premier mois, étage par étage", true);

  // Le montant de chaque système compte aussi ce que l'impôt finance, que le
  // cycle de vie laisse de côté : la page dit l'écart plutôt que deux taux de
  // remplacement qui se contredisent.
  const ajouts = SCENARIOS_AFFICHES.flatMap(([scenario], rang) => {
    const affiche = scenario === "actuel" ? comparaison.tauxRemplacementActuel
      : comparaison.tauxRemplacementTotal(scenario);
    if (g.pourcentage(affiche) === taux(pensions[rang].remplacement_brut)) return [];
    return [`${FINANCE_PAR_L_IMPOT[scenario] ?? "ce que l'impôt finance"} porte celui du `
      + `système ${numeros[rang]} à ${g.pourcentage(affiche)}`];
  });
  const ajout = ajouts.length === 0 ? "" : '<p class="discret">Ces étages ne comptent que '
    + "ce que les cotisations financent. Plus haut, chaque système compte aussi ce que "
    + `l'impôt finance, et son taux de remplacement avec : ${ajouts.join(", ")}.</p>`;

  const depart = comparaison.carriere.anneeLiquidation;
  const enEuros = (montant) => g.euros(comparaison.enEurosConstants(montant, "actuel"));
  const revenus = g.tableau(
    ["Année", "Revenu d'activité brut", "Pension brute", "Net avant impôt", "Impôt",
      "Après impôt"],
    annees.map((ligne) => [
      ligne.annee === depart ? `${ligne.annee} (départ)` : String(ligne.annee),
      enEuros(ligne.revenu),
      enEuros(ligne.pension),
      ouRien(ligne.net, enEuros),
      // Sans fiche de paie, ni revenu net ni revenu imposable : l'impôt des
      // années de travail s'écrirait nul.
      ligne.net === null ? "—" : ouRien(ligne.impot, enEuros),
      ouRien(ligne.apres_impot, enEuros),
    ]),
    ["", "nombre", "nombre", "nombre", "nombre", "nombre"],
    `Le système 1, par an, en euros de ${saisie.euros}`, true);

  return g.depliant("Votre revenu, avant et après le départ", `
<p>Ce que verse chaque caisse au départ, en part de votre dernier revenu, puis
votre revenu de chaque année, de dix ans avant le départ à dix ans après.${g.bulle(
    "Comment ces chiffres sont comptés",
    "La pension est celle du premier mois servi, annualisée, sans le minimum "
    + "vieillesse ni la garantie vieillesse, que l'impôt finance ; le dernier revenu, "
    + "celui de la dernière année cotisée, annualisé. Le taux net rapporte la "
    + "pension nette de la CSG au taux plein, de la CRDS, de la CASA et de la "
    + "cotisation maladie de l'année du départ au dernier revenu net de ses "
    + "cotisations ; le taux après impôt, celui de l'OCDE (<i>Pensions at a "
    + "Glance</i>), la pension après l'impôt d'une année entière d'elle seule au "
    + "dernier revenu après le sien. Le revenu net d'un salarié du privé retire "
    + "aussi sa complémentaire santé d'entreprise et la CSG sur la part que "
    + "l'employeur en paie, que l'OCDE ne retire pas. L'impôt est celui d'une "
    + "personne seule, sans "
    + "enfant à charge, qui ne déclare que ses revenus d'activité et ses pensions, "
    + "au barème de chaque année, que la page fait suivre les prix au-delà de la "
    + "dernière loi de finances. Le second tableau suit le système 1, et ramène "
    + `chaque année aux prix de ${saisie.euros} ; l'année du départ compte ses mois `
    + "de travail et ses mois de pension. Sans fiche de paie, ni le net ni l'impôt "
    + "ne se calculent : un tiret les remplace.",
  )}</p>
${etages}${ajout}
${revenus}`);
}

/**
 * Plusieurs âges de départ côte à côte (action 138, étape 10) : la carrière
 * de la saisie liquidée chaque année, de l'âge d'ouverture à l'âge du taux
 * plein automatique (`balayageDeLEstimation`, contexte.js), et ce que
 * chacun des quatre systèmes en fait sur toute la retraite — la pension
 * nette du premier mois, puis après impôt (étape 5), le taux de
 * remplacement net, après impôt, le patrimoine retraite —, sous la
 * convention de l'OCDE : l'impôt d'une personne seule. Le tableau des
 * rendements en est sorti (action 186, décision 127).
 * Puis l'âge d'équilibre de la génération, où son diviseur rend celui de la
 * génération de référence. Rien quand l'estimation ne se chiffre pas, ni
 * pour un seul âge.
 */
function partirPlusTotOuPlusTard(contexte, saisie) {
  const balayage = contexte.balayageDeLEstimation(saisie);
  if (balayage.length < 2) return "";
  const libelleDepart = ({ depart }) =>
    `${age(depart.age)}<span class="aide">en ${depart.annee}</span>`;
  const ouRien = (valeur, rendu) =>
    (valeur === null || valeur === undefined || !Number.isFinite(valeur) ? "—" : rendu(valeur));
  const enAnnees = (valeur) => `${g.nombre(valeur, 1)}${"\u202f"}ans`;
  const numeros = SCENARIOS_AFFICHES.map(([, libelle]) => libelle.split(".")[0]);

  const pensions = g.tableau(
    ["Départ", ...SCENARIOS_AFFICHES.map(([, libelle]) => echapper(libelle))],
    balayage.map((ligne) => [
      libelleDepart(ligne),
      ...SCENARIOS_AFFICHES.map(([scenario]) => g.euros(ligne.comparaison.enEurosConstants(
        ligne.depart.pensions_nettes[scenario], scenario) / 12)),
    ]),
    ["", ...SCENARIOS_AFFICHES.map(() => "nombre")],
    `La pension nette du premier mois, en euros de ${saisie.euros}`, true);

  const apresImpot = g.tableau(
    ["Départ", ...numeros.map((numero) => `Système ${numero}`)],
    balayage.map((ligne) => [
      libelleDepart(ligne),
      ...SCENARIOS_AFFICHES.map(([scenario]) => ouRien(
        ligne.depart.pensions_apres_impot?.[scenario],
        (v) => g.euros(ligne.comparaison.enEurosConstants(v, scenario) / 12))),
    ]),
    ["", ...numeros.map(() => "nombre")],
    `La pension après impôt du premier mois, en euros de ${saisie.euros}`, true);

  const actuel = g.tableau(
    ["Départ", "Années de retraite", "Remplacement net", "Après impôt",
      "Patrimoine retraite", "Minimum vieillesse"],
    balayage.map((ligne) => {
      const { depart } = ligne;
      const indicateurs = depart.indicateurs.actuel;
      return [
        libelleDepart(ligne),
        enAnnees(indicateurs.duree_retraite),
        ouRien(depart.remplacements.actuel?.constants, (v) => g.pourcentage(v, false, 0)),
        ouRien(depart.remplacements_apres_impot?.actuel, (v) => g.pourcentage(v, false, 0)),
        ouRien(indicateurs.patrimoine, enAnnees),
        ouRien(depart.pensions_aspa.actuel, (v) => `${g.nombre(v, 1)}${"\u202f"}fois`),
      ];
    }),
    ["", "nombre", "nombre", "nombre", "nombre", "nombre"],
    "Le système 1 sur toute la retraite", true);

  let equilibre = "";
  const simulateur = contexte.simulateur(saisie.parametres(contexte.base));
  try {
    const reference = referenceDuCompte(simulateur);
    const lui = ageDEquilibre(simulateur, saisie.naissance);
    equilibre = `
<p>Dans le compte notionnel, le diviseur de votre génération, ${saisie.naissance},
égale celui de la génération ${reference.naissance} à ${age(reference.age)} vers
${age(lui.au_mois)} : c'est l'âge auquel, à cotisations égales,
vous toucheriez la pension qu'elle touche en partant à ${age(reference.age)},
l'âge de référence du compte en ${reference.annee}.</p>`;
  } catch (erreur) {
    if (fauteDeProgramme(erreur)) throw erreur;
  }

  return g.depliant("Partir plus tôt ou plus tard", `
<p>La même carrière, liquidée chaque année de l'âge où le droit s'ouvre à
l'âge du taux plein automatique, travail prolongé jusqu'au départ. Partir plus
tard relève la pension de chaque mois, mais la sert moins longtemps : le
dernier tableau compte toute la retraite, chaque année pesée par la chance
d'y être en vie.${g.bulle(
    "Comment ces indicateurs sont comptés",
    "Selon la convention de l'OCDE (<i>Pensions at a Glance</i>) : la mortalité "
    + "projetée de l'INSEE, propre à votre génération et à votre sexe, le "
    + "patrimoine actualisé à 1,5 % par an au-dessus des prix et rapporté au "
    + "dernier revenu. Pensions et revenus sont nets de la CSG, de la CRDS et "
    + "des cotisations de chaque année. Ce qui est dit « après impôt » et le "
    + "patrimoine sont aussi nets de l'impôt sur le revenu : "
    + "celui d'une personne seule, sans enfant à charge, qui ne déclare que ses "
    + "revenus d'activité et ses pensions, au barème de chaque année, que la "
    + "page fait suivre les prix au-delà de la dernière loi de finances ; la "
    + "pension du premier mois y paie l'impôt d'une année entière d'elle "
    + "seule. Le "
    + "remplacement rapporte la pension du premier mois au revenu net de la "
    + "dernière année travaillée en entier, en euros constants ; le "
    + "minimum vieillesse dit "
    + "combien de fois la pension nette couvre l'allocation d'une personne "
    + "seule.",
  )}</p>
${pensions}
${apresImpot}
${actuel}${equilibre}`);
}

/**
 * Les trois états du droit du dépliant « Avec ou sans la réforme de 2023 » :
 * le droit qui s'applique, puis les deux droits contrefactuels que le moteur
 * connaît (`DROITS_CONTREFACTUELS`, scenario-actuel.js).
 */
const DROITS_DE_LA_PAGE = [
  [null, "Le droit qui s'applique"],
  ["loi_2023_sans_suspension", "La loi de 2023, sans la suspension"],
  ["au_31_aout_2023", "Le droit du 31 août 2023"],
];

/** L'écart de deux âges en clair : « 3 mois plus tard », « 1 an et 9 mois plus tôt ». */
function ecartDAge(ecart) {
  const mois = Math.round(ecart * 12);
  if (mois === 0) return "au même âge";
  const annees = Math.floor(Math.abs(mois) / 12);
  const reste = Math.abs(mois) % 12;
  const morceaux = [
    ...(annees > 0 ? [`${annees} an${annees > 1 ? "s" : ""}`] : []),
    ...(reste > 0 ? [`${reste} mois`] : []),
  ];
  return `${morceaux.join(" et ")} ${mois > 0 ? "plus tard" : "plus tôt"}`;
}

/**
 * La carrière saisie sous trois états du droit (action 138, étape 10) : celui
 * qui s'applique, la loi du 14 avril 2023 sans la suspension que la loi du
 * 30 décembre 2025 y a mise, et le droit en vigueur au 31 août 2023, avant
 * elle (`droit_contrefactuel`). Pour chacun, deux départs de l'estimation
 * officielle (`departsDeLEstimation`) — au plus tôt, et au taux plein, celui
 * de toutes les pensions quand les régimes de la carrière n'ont pas les mêmes
 * âges —, leur mois et l'écart au droit qui s'applique, le net du premier
 * mois, puis la durée requise. Un départ d'une année déjà passée s'écrit
 * « — », comme l'estimation l'omet. Rien quand elle ne se chiffre pas.
 */
function avecOuSansLaReforme(contexte, saisie, montants) {
  const etats = DROITS_DE_LA_PAGE.map(([droit, libelle]) => {
    const sous = droit === null ? contexte
      : contexte.pour({ ...contexte.base, droit_contrefactuel: droit });
    const departs = sous.departsDeLEstimation(saisie);
    const parmi = (quoi) => departs.filter((depart) => depart.quoi.includes(quoi));
    return { libelle, departs, tot: parmi("legal")[0] ?? null,
      plein: parmi("taux_plein").at(-1) ?? null };
  });
  const [enVigueur] = etats;
  if (enVigueur.departs.length === 0) return "";
  const quand = (depart, reference) => {
    if (depart === null) return "—";
    const [annee, mois] = depart.date.split("-").map(Number);
    const ecart = reference === null ? "" : `, ${ecartDAge(depart.age - reference.age)}`;
    return `${age(depart.age)}<span class="aide">${echapper(String(new DateMois(annee, mois)))}`
      + `${ecart}</span>`;
  };
  const net = (depart) => (depart === null ? "—" : g.euros(montants.netDUnDepart(
    depart.total, depart.assiette_maladie, depart.minimum_vieillesse,
    depart.assiette_regime_general) / 12));
  const tableau = g.tableau(
    ["État du droit", "Au plus tôt", "Net au plus tôt", "Au taux plein", "Net au taux plein",
      "Durée requise"],
    etats.map(({ libelle, departs, tot, plein }, rang) => {
      const requis = (tot ?? plein ?? departs[0])?.trimestres_requis;
      return [
        echapper(libelle),
        quand(tot, rang === 0 ? null : enVigueur.tot),
        net(tot),
        quand(plein, rang === 0 ? null : enVigueur.plein),
        net(plein),
        requis === undefined ? "—" : `${requis}${"\u202f"}trimestres`,
      ];
    }),
    ["", "", "nombre", "", "nombre", "nombre"],
    `Le système 1, par mois, en euros de ${saisie.euros}`, true);
  const parRegime = enVigueur.departs.some((depart) => depart.par_regime !== null);
  return g.depliant("Avec ou sans la réforme de 2023", `
<p>Les départs de votre estimation officielle, au plus tôt et au taux plein${
  parRegime ? " de toutes vos pensions" : ""},
sous trois états du droit : celui qui s'applique ; la loi du 14 avril 2023 sans
la suspension que la loi du 30 décembre 2025 y a mise ; le droit en vigueur au
31 août 2023, avant la réforme. Seuls changent l'âge légal, la durée requise et
les âges de la carrière longue : le reste du droit est celui
d'aujourd'hui.${g.bulle(
    "Ce que retient chaque état du droit",
    "Sans la suspension : l'âge et la durée des versions du 1er septembre 2023 des "
    + "articles D. 161-2-1-9 et L. 161-17-3 du code de la sécurité sociale — "
    + "63 ans pour la génération 1964, 64 ans dès 1968, 171 trimestres pour 1964, "
    + "172 dès 1965 —, et la carrière longue du décret du 3 juin 2023. Au 31 août "
    + "2023 : 62 ans dès la génération 1955, la durée de la loi du 20 janvier 2014 "
    + "— 169 trimestres de 1964 à 1966, 172 dès 1973 —, et la carrière longue du "
    + "décret du 2 juillet 2012. Dans les trois, le reste est le droit "
    + "d'aujourd'hui : la décote, la surcote, le minimum contributif relevé en "
    + "septembre 2023, les règles de l'Agirc-Arrco, sans les coefficients de "
    + "solidarité qu'elle appliquait encore en août 2023 ; et les âges propres "
    + "des catégories actives, des militaires et des régimes spéciaux, que ce "
    + "calcul ne change pas.",
  )}</p>
${tableau}`);
}

/**
 * Les quatre systèmes, dans l'ordre où la page les affiche, avec le libellé
 * court que la fourchette leur donne.
 */
const SCENARIOS_AFFICHES = SCENARIOS_COMPARES;

/**
 * Ce que l'hypothèse de productivité pèse dans le résultat affiché.
 *
 * Un montant unique se lit comme une prévision. Il n'en est pas une dès qu'une
 * année de la carrière tombe après la dernière observation : il est alors la
 * conséquence d'un scénario, et le lecteur doit voir laquelle.
 *
 * Le bloc rejoue donc la même carrière sous les trois hypothèses du COR et
 * donne l'écart. Quand la liquidation précède la dernière année observée, il
 * n'y a rien à faire varier — et c'est la chose la plus utile qu'on puisse dire
 * à quelqu'un qui redoute les hypothèses : son chiffre n'en contient aucune.
 */
function fourchette(contexte, saisie, comparaison) {
  const macro = contexte.simulateur(saisie.parametres(contexte.base)).macro;
  const derniereObservee = macro.derniereAnneeObservee;
  const carriere = comparaison.carriere;
  const cotisees = carriere.anneesCotisees;
  const liquidation = carriere.anneeLiquidation;
  const debut = cotisees.length ? Math.min(...cotisees) : liquidation;
  const total = liquidation - debut + 1;
  const projetees = Math.max(0, liquidation - Math.max(debut - 1, derniereObservee));

  if (!projetees) {
    return g.depliant("Ce que l'hypothèse pèse", `
<p class="note">Rien, ici : la carrière s'achève en ${liquidation}, et les séries
sont observées jusqu'en ${derniereObservee}. <strong>Aucune année projetée
n'entre dans ce calcul</strong> — les montants ci-dessus sont identiques dans
les trois scénarios macroéconomiques, parce qu'aucun d'eux ne s'y applique.</p>${
  poidsEsperanceVie(contexte, saisie, comparaison)}`);
  }

  const montants = new Map();
  for (const [code] of PROJECTIONS) {
    let variante;
    try {
      variante = code === saisie.projection
        ? comparaison
        : contexte.simuler(new Saisie({ ...saisie, projection: code }));
    } catch (erreur) {
      if (fauteDeProgramme(erreur)) throw erreur;
      continue;
    }
    const par_scenario = {};
    for (const [scenario] of SCENARIOS_AFFICHES) {
      par_scenario[scenario] = variante.enEurosConstants(
        variante[scenario].pension_annuelle, scenario,
      );
    }
    montants.set(code, par_scenario);
  }

  const basse = montants.get("cor_productivite_basse");
  const haute = montants.get("cor_productivite_haute");
  if (!basse || !haute) {
    return "";
  }
  const retenus = montants.get(saisie.projection);

  const lignes = SCENARIOS_AFFICHES.map(([scenario, libelle]) => {
    const bas = basse[scenario];
    const haut = haute[scenario];
    const amplitude = bas > 0 ? haut / bas - 1 : NaN;
    return [
      echapper(libelle),
      g.eurosCentimes(bas / 12),
      retenus ? g.eurosCentimes(retenus[scenario] / 12) : "—",
      g.eurosCentimes(haut / 12),
      g.pourcentage(amplitude),
    ];
  });

  const retenu = (PROJECTIONS.find(([code]) => code === saisie.projection)
    || [null, ""])[1];
  const reference = comparaison.enEurosConstants(
    comparaison.notionnel_retroactif.pension_annuelle,
  ) / 12;

  // L'emploi projeté, rejoué sous l'autre trajectoire : il ne déplace que les
  // systèmes 2 à 6, par l'indexation, et le lecteur doit le voir.
  const autreEmploi = saisie.emploi !== "constant" ? "constant" : "cor_2026";
  let poidsEmploi = "";
  try {
    const sousAutre = contexte.simuler(new Saisie({ ...saisie, emploi: autreEmploi }));
    const autre2 = sousAutre.enEurosConstants(
      sousAutre.notionnel_retroactif.pension_annuelle,
    ) / 12;
    const ecartEmploi = reference > 0 ? autre2 / reference - 1 : NaN;
    poidsEmploi = `
<p>L'emploi projeté pèse à part. Avec un ${autreEmploi === "constant" ? "emploi constant" : "emploi suivant la trajectoire du COR"}
après ${derniereObservee}, au lieu de ${autreEmploi === "constant" ? "la trajectoire du COR" : "l'emploi constant"} retenu${autreEmploi === "constant" ? "e" : ""} ici, le système 2
donnerait ${g.eurosCentimes(autre2)} par mois, soit
${g.pourcentage(ecartEmploi, true)}. Le système 1 ne bouge pas : il
revalorise sur les prix et ne lit pas l'emploi.</p>`;
  } catch (erreur) {
    if (fauteDeProgramme(erreur)) throw erreur;
  }

  return g.depliant("Ce que l'hypothèse pèse", `
<p>La même carrière, rejouée sous les trois hypothèses du COR.${g.bulle(
    "Ce que la fourchette fait varier, et ce qu'elle laisse fixe",
    `Le compte est revalorisé chaque année de ${debut} à ${liquidation}, soit `
    + `${total} années — dont <strong>${projetees} après ${derniereObservee}`
    + "</strong>, la dernière année observée. Ces "
    + `${g.pourcentage(projetees / total)} du calcul ne reposent sur aucune `
    + "mesure, mais sur l'hypothèse de croissance de la productivité que le "
    + "Conseil d'orientation des retraites fixe et révise : 0,4 %, 0,7 % et "
    + "1,0 % par an, le jeu retenu depuis juin 2025. La fourchette laisse "
    + "fixes les autres hypothèses — inflation à 1,75 %, "
    + (saisie.emploi === "constant"
      ? "emploi constant" : "emploi suivant la trajectoire du COR")
    + ", législation inchangée : c'est une mesure de sensibilité à un "
    + "paramètre, non un intervalle de confiance, et l'avenir peut en sortir.",
  )}</p>
${g.tableau(
    ["Système", "Productivité 0,4 %", echapper(retenu), "Productivité 1,0 %",
      "Amplitude"],
    lignes,
    ["", "nombre", "nombre", "nombre", "nombre"],
    "Pension mensuelle de chaque système sous les trois hypothèses de "
      + "productivité du COR",
    true,
  )}${poidsEmploi}${poidsEsperanceVie(contexte, saisie, comparaison)}
<p class="discret">Montants mensuels bruts, en euros constants de
${saisie.euros}.</p>`);
}

/**
 * Ce que l'hypothèse d'espérance de vie de l'INSEE pèse sur le système 2.
 *
 * Elle ne passe que par le diviseur, qui lit les quotients projetés : la même
 * carrière, rejouée sous les deux variantes, dit ce qu'une longévité plus
 * courte ou plus longue de trois ans en 2070 ferait de la pension. Le diviseur
 * se calcule à la liquidation sur des quotients encore à venir : même une
 * carrière tout entière observée y est exposée, à la différence du scénario
 * macroéconomique (action 138, étape 7).
 */
function poidsEsperanceVie(contexte, saisie, comparaison) {
  const mensuelles = new Map();
  for (const [code] of HYPOTHESES_ESPERANCE_VIE) {
    try {
      const variante = code === saisie.esperance_vie
        ? comparaison
        : contexte.simuler(new Saisie({ ...saisie, esperance_vie: code }));
      mensuelles.set(code, variante.enEurosConstants(
        variante.notionnel_retroactif.pension_annuelle) / 12);
    } catch (erreur) {
      if (fauteDeProgramme(erreur)) throw erreur;
    }
  }
  const basse = mensuelles.get("basse");
  const haute = mensuelles.get("haute");
  const centrale = mensuelles.get("centrale");
  if ([basse, centrale, haute].includes(undefined)) {
    return "";
  }
  return `
<p>L'espérance de vie pèse aussi, par le diviseur. Sous les trois hypothèses
des projections de population de l'INSEE, le système 2 donnerait
${g.eurosCentimes(basse)} par mois sous la basse (trois ans de moins en
2070), ${g.eurosCentimes(centrale)} sous la centrale et
${g.eurosCentimes(haute)} sous la haute (trois ans de plus), soit
${g.pourcentage(haute > 0 ? basse / haute - 1 : NaN)} d'amplitude. Qui vivra
plus longtemps touche moins chaque mois, pendant plus d'années. Le
système 1 ne bouge pas : il ne lit pas l'espérance de vie.</p>`;
}

/**
 * Comment chaque régime a été revalorisé depuis le départ, dans la langue du
 * tableau. Les règles sont celles de `revalorisation.js`.
 */
const REGLES_DE_REVALORISATION = {
  [REGLE_POINT]: "valeur de service du point, année après année",
  [REGLE_GENERALE]: "coefficients de l'article L. 161-23-1, date après date",
  [REGLE_FONCTION_PUBLIQUE]: "coefficients de l'article L. 16 du code des "
    + "pensions, date après date",
  [REGLE_REGIME_SPECIAL]: "taux des fonctionnaires depuis 2009",
};

/** Ce qu'un régime sans règle propre dans le modèle reçoit à la place. */
const REGLE_PAR_DEFAUT_EN_CLAIR = "règle du régime général, faute de série propre "
  + "à ce régime";

/**
 * Les planchers auxquels la liquidation porte une pension
 * (`PensionRegime.planchers`), et ce qu'en relèvent les majorations
 * forfaitaires de 1972 à 1982 que son coefficient porte : rien du minimum des
 * pensions ni de l'AVTS ; de la pension d'invalidité, les 6 % et les 4 % de
 * 1982 seuls (fiche `majorations_forfaitaires_1972_1982`).
 */
const PLANCHERS_NON_MAJORES = {
  minimum: ["la pension minimum", "ne relèvent pas"],
  avts: ["l'allocation aux vieux travailleurs salariés", "ne relèvent pas"],
  pension_d_invalidite: ["la pension d'invalidité qu'elle remplace", "ne relèvent pas toutes"],
};

/** Fin de la péréquation des pensions civiles et militaires, en année. */
const ANNEE_FIN_PEREQUATION = 2004;

/**
 * Ce que le départ ouvrait des seules pensions servies aujourd'hui, en euros du
 * départ : leur total, et la majoration pour enfants qu'elles portent. Celles
 * qui n'ont pas commencé (`droit/departs.js`) sont dans la pension du départ,
 * non dans celle d'aujourd'hui : les laisser d'un seul côté ferait lire une
 * baisse que personne n'a subie.
 */
function departDesPensionsServies(comparaison, catalogue) {
  const { actuel, parametres } = comparaison;
  const vivante = comparaison.aujourd_hui.actuel;
  const servis = new Set(vivante.regimes.map((r) => r.regime));
  const aVenir = actuel.pensions_par_regime.filter((p) => !servis.has(p.regime));
  if (aVenir.length === 0) {
    return { total: actuel.pension_annuelle, majoration: vivante.majoration_enfants,
      aVenir: false };
  }
  // La majoration garde les parts des régimes servis.
  let majoration = 0.0;
  let differe = 0.0;
  for (const [code, part] of partsDeLaMajoration(actuel.avantages_appliques)) {
    if (servis.has(code)) majoration += part;
    else differe += part;
  }
  for (const { regime, montant } of aVenir) {
    const provisionnee = parametres.isoler_capitalisation
      && catalogue.obtenir(regime).hors_repartition;
    if (!provisionnee) differe += montant;
  }
  return { total: actuel.pension_annuelle - differe, majoration, aVenir: true };
}

/**
 * De la pension du départ à celle d'aujourd'hui, régime par régime.
 *
 * C'EST LE CALCUL QUI MANQUAIT À LA PAGE. Un retraité y lisait sa pension du
 * premier mois, ramenée en euros d'aujourd'hui par l'indice des prix ; il y lit
 * désormais celle qu'il touche, et ce dépliant refait le chemin : le montant de
 * chaque régime au départ, le coefficient que son texte lui a appliqué depuis,
 * le montant d'aujourd'hui. En BRUT et par mois, parce que la CSG d'il y a
 * quinze ans n'est plus celle d'aujourd'hui, et qu'un net du départ calculé au
 * taux de 2026 serait un nombre que personne n'a vu.
 *
 * La dernière phrase dit ce que la page affichait avant, et de combien elle se
 * trompait : c'est l'écart entre les revalorisations et les prix.
 */
function pensionDAujourdhui(contexte, comparaison, saisie) {
  const aujourdhui = comparaison.aujourd_hui;
  if (aujourdhui === null) return "";
  const catalogue = contexte.simulateur().catalogue;
  const actuel = aujourdhui.actuel;
  const carriere = comparaison.carriere;
  const annee = carriere.anneeLiquidation;
  const courante = aujourdhui.annee;
  const departDate = echapper(String(carriere.dateLiquidation));

  const nomRegime = fichesDesRegimes(contexte).lie;

  const regleEnClair = (regime) => {
    if (regime.regle === REGLE_FONCTION_PUBLIQUE && annee < ANNEE_FIN_PEREQUATION) {
      return "point d'indice jusqu'en 2003, puis coefficients de "
        + "l'article L. 16 du code des pensions";
    }
    if (regime.regle === REGLE_REGIME_SPECIAL && annee < 2009) {
      return "taux des fonctionnaires depuis 2009 ; avant, la règle du "
        + "régime général tient lieu de la péréquation";
    }
    return REGLES_DE_REVALORISATION[regime.regle] ?? REGLE_PAR_DEFAUT_EN_CLAIR;
  };

  const mois = (annuel) => g.eurosCentimes(annuel / MOIS_PAR_AN);

  // Portée à un plancher, le plus haut de ceux que sa liquidation a comparés —
  // le premier à égalité, la pension minimum avant l'AVTS de l'ex-invalide,
  // comme le dit son détail —, la pension ne reçoit pas toutes les majorations
  // forfaitaires de 1972 à 1982 que son coefficient porte : la règle dit ce que
  // le plancher en retire (`plancher_non_majore`, `revalorisation.js`), et ce que
  // le minimum contributif cède quand les autres pensions augmentent (`revision`).
  // Ce que le régime agricole garantit se refait en entier, et peut aussi monter :
  // la pension majorée de référence (`pmr`) et, à la RCO, le complément différentiel,
  // qui peut n'avoir commencé qu'en septembre 2023 (`relevement`).
  const garantieAgricole = (regime) => {
    const complement = regime.regime === "msa_rco";
    const ouverts = complement ? regime.relevement ?? 0.0 : 0.0;
    const revision = regime.revision ?? 0.0;
    const change = complement ? ouverts - revision : regime.pmr ?? 0.0;
    if (Math.abs(change) < 0.005) return null;
    const surLEnsemble = "depuis sur l'ensemble de vos pensions";
    if (ouverts > 0) {
      const points = "points ouverts en septembre 2023";
      return { change, hors: `les ${points}`, nom: `${points}${revision === 0.0
        ? " aux exploitants partis au taux plein" : `, refaits ${surLEnsemble}`}` };
    }
    if (complement) {
      return { change, nom: `complément différentiel, refait ${surLEnsemble}`,
        hors: "la révision du complément différentiel" };
    }
    const refaite = comparaison.actuel.avantages_appliques.some(
      (avantage) => avantage.code === "pension_majoree_reference") ? "refaite" : "ouverte";
    return { change, nom: `pension majorée de référence, ${refaite} ${surLEnsemble}`,
      hors: `la pension majorée de référence ${refaite} depuis` };
  };
  const regleSuivie = (regime) => {
    const agricole = garantieAgricole(regime);
    if (agricole !== null) {
      return `${regleEnClair(regime)} <span class="discret">(${agricole.change < 0 ? "moins" : "plus"} `
        + `${mois(Math.abs(agricole.change))} de ${agricole.nom})</span>`;
    }
    if (regime.regime !== "msa_rco" && (regime.revision ?? 0.0) > 0) {
      return `${regleEnClair(regime)} <span class="discret">(moins ${mois(regime.revision)} de `
        + `minimum contributif${actuel.majoration_enfants > 0 ? " et de sa majoration" : ""} : vos `
        + "autres pensions ont augmenté depuis, et leur total avec lui est plafonné)</span>";
    }
    if ((regime.plancher_non_majore ?? 0.0) <= 0) return regleEnClair(regime);
    const pension = comparaison.actuel.pensions_par_regime.find(
      (p) => p.regime === regime.regime);
    const [nature] = pension.planchers.reduce(
      (haut, plancher) => (plancher[1] > haut[1] ? plancher : haut));
    const [plancher, relevent] = PLANCHERS_NON_MAJORES[nature];
    return `${regleEnClair(regime)} <span class="discret">(moins `
      + `${mois(regime.plancher_non_majore)} : portée à ${plancher}, plancher que les `
      + `majorations forfaitaires de 1972 à 1982 comprises dans sa revalorisation `
      + `${relevent})</span>`;
  };

  // Une pension qui n'a pas commencé au départ se lit en euros de sa date, que
  // sa ligne dit ; le total, lui, la compte en euros du départ.
  const nomDate = (code) => {
    const effet = comparaison.actuel.pensions_par_regime
      .find((p) => p.regime === code)?.date_effet;
    if (effet == null) return nomRegime(code);
    const date = new DateMois(...effet.split("-").slice(0, 2).map(Number));
    if (date.rang === carriere.dateLiquidation.rang) return nomRegime(code);
    return `${nomRegime(code)} <span class="discret">(commencée en `
      + `${echapper(String(date))} : montant de cette date, en euros de ${date.annee}, que `
      + `le total ramène à ceux de ${annee})</span>`;
  };

  const depart = departDesPensionsServies(comparaison, catalogue);
  const lignes = [];
  for (const regime of actuel.regimes) {
    if (regime.hors_repartition || regime.au_depart <= 0) continue;
    lignes.push([nomDate(regime.regime), mois(regime.au_depart),
      `×${g.nombre(regime.coefficient, 4)}`, mois(regime.aujourd_hui),
      regleSuivie(regime)]);
  }
  if (depart.majoration > 0) {
    const majoration = actuel.majoration_enfants * actuel.coefficient_majoration;
    lignes.push(["+ Majoration pour enfants", mois(depart.majoration),
      `×${g.nombre(majoration / depart.majoration, 4)}`, mois(majoration),
      "celle des régimes qui la portent"]);
  }
  const commencee = actuel.majoration_commencee ?? 0.0;
  if (commencee > 0) {
    lignes.push([`+ Majoration pour enfants${depart.majoration > 0 ? ", depuis le départ" : ""}`,
      mois(0.0), "—", mois(commencee),
      "commencée quand un enfant a rempli la condition du régime"]);
  }
  if (actuel.minimum_vieillesse_au_depart > 0 || actuel.minimum_vieillesse > 0) {
    lignes.push(["+ Minimum vieillesse (ASPA)",
      mois(actuel.minimum_vieillesse_au_depart), "—",
      mois(actuel.minimum_vieillesse),
      "allocation différentielle, recalculée sur le barème de "
      + `${courante} à partir de 65 ans`]);
  }
  const rienDeServi = actuel.regimes.length === 0 && lignes.length === 0;
  const totalDepart = rienDeServi ? 0.0 : depart.total;
  const total = actuel.pension_annuelle;
  // Ce qui n'est pas une revalorisation : la majoration que le départ ne servait pas, ce
  // que le minimum contributif cède depuis, ce qui se refait de la garantie agricole, et
  // le minimum vieillesse, dont tout cela prend la place.
  const agricoles = actuel.regimes.map(garantieAgricole).filter((garantie) => garantie !== null);
  const revision = actuel.regimes.reduce((somme, r) => somme
    + (r.regime === "msa_rco" ? 0.0 : r.revision ?? 0.0), 0.0);
  const menee = agricoles.reduce((reste, garantie) => reste - garantie.change,
    total - actuel.minimum_vieillesse - commencee + revision);
  const sans = [commencee > 0 ? "la majoration commencée depuis" : "",
    revision > 0 ? "la révision du minimum contributif" : "",
    ...agricoles.map((garantie) => garantie.hors)].filter(Boolean).join(" ni ");
  lignes.push(["<strong>Pension du système actuel</strong>",
    `<strong>${mois(totalDepart)}</strong>`,
    totalDepart > 0 && sans === "" ? `×${g.nombre(total / totalDepart, 4)}` : "—",
    `<strong>${mois(total)}</strong>`, ""]);
  for (const regime of actuel.regimes) {
    if (regime.hors_repartition && regime.au_depart > 0) {
      lignes.push([`hors total — ${nomDate(regime.regime)}`,
        mois(regime.au_depart), `×${g.nombre(regime.coefficient, 4)}`,
        mois(regime.aujourd_hui), regleSuivie(regime)]);
    }
  }
  const tableau = rienDeServi ? "" : g.tableau(
    ["Régime", `Au départ, en euros de ${annee}`, "Revalorisation",
      `En ${courante}`, "Règle suivie"],
    lignes,
    ["", "nombre", "nombre", "nombre", "texte"],
    "Système 1, de votre départ à aujourd'hui : montants bruts mensuels",
    true,
  );

  // Ce que la page affichait avant : la pension du départ, ramenée par les
  // prix. Le rapport des deux coefficients de la comparaison le donne.
  const parLesPrix = (totalDepart - actuel.minimum_vieillesse_au_depart)
    * comparaison.coefficient_euros_constants / comparaison.coefficient_euros_aujourd_hui;
  const hors = actuel.minimum_vieillesse_au_depart > 0 || actuel.minimum_vieillesse > 0
    ? "hors minimum vieillesse" : "";
  const comparee = [hors, sans ? `sans ${sans}` : ""].filter(Boolean).join(" et ");
  let ecart = "";
  if (parLesPrix > 0) {
    ecart = `<p>Ramenée en euros de ${courante} par l'indice des prix, votre `
      + `pension de départ${hors ? `, ${hors},` : ""} vaudrait ${mois(parLesPrix)} bruts par mois : `
      + "c'est ce que vous toucheriez si elle avait suivi l'inflation. "
      + `Celle que vous touchez${comparee ? `, ${comparee},` : ""} est de ${mois(menee)}, soit `
      + `<strong>${g.pourcentage(menee / parLesPrix - 1.0, true)}</strong>. `
      + "Aucune revalorisation n'est une indexation sur les prix au jour "
      + "près, et certaines années n'en ont connu aucune.</p>";
  }

  // Seul qui touchait déjà sa retraite en décembre 2019 a vu la tranche
  // choisie sur ce montant.
  let tranche = "";
  if (actuel.mensuel_decembre_2019) {
    const [hausse] = contexte.simulateur().revalorisations.generale(
      "2020-01-01", "2020-01-01", true, actuel.mensuel_decembre_2019,
    );
    tranche = "<p>En 2020, la revalorisation de la retraite de base dépendait du "
      + "montant total de la retraite du mois précédent : 1 % jusqu'à "
      + "2 000 € bruts par mois, 0,3 % au-delà de 2 014 €, trois marches "
      + "entre les deux. Pour vous, "
      + `${g.eurosCentimes(actuel.mensuel_decembre_2019)} en décembre `
      + `2019 : ${g.pourcentage(hausse - 1.0, true)}.</p>`;
  }

  // La règle du compte jusqu'à la bascule, puis les prix, sauf pour qui est
  // parti après la bascule, ou si le stock est réindexé.
  const regleServie = carriere.anneeLiquidation < saisie.bascule
    && saisie.stock === RevalorisationStock.PRIX
    ? `la règle d'indexation réglée plus haut jusqu'à la bascule de ${saisie.bascule}, `
      + "puis les prix"
    : "la règle d'indexation réglée plus haut, de votre départ à aujourd'hui";
  const reel = aujourdhui.coefficients_notionnels.notionnel_retroactif;
  let notionnels = "<p>Les systèmes 2 à 4 ne sont pas le droit : leur pension servie suit "
    + `la règle que le modèle prête aux comptes notionnels — ${regleServie}, `
    + "comme sur la page Coût. Depuis votre départ, elle y a varié de "
    + `<strong>${g.pourcentage(reel - 1.0, true)}</strong> en pouvoir `
    + "d'achat.";
  if (aujourdhui.garantie_vieillesse > 0) {
    notionnels += " La garantie vieillesse de la proposition se calcule sur votre "
      + "pension d'aujourd'hui : elle vous sert "
      + `${mois(aujourdhui.garantie_vieillesse)} bruts par mois.`;
  }
  notionnels += "</p>";

  const reserves = [];
  if (actuel.regimes.some((r) => r.regle === REGLE_FONCTION_PUBLIQUE)
      && annee < ANNEE_FIN_PEREQUATION) {
    reserves.push("la péréquation des pensions de la fonction publique avant 2004, "
      + "suivie par le point d'indice sans les réformes de grille qui "
      + "relevaient aussi les pensions");
  }
  if (actuel.regimes.some((r) => r.regle === REGLE_REGIME_SPECIAL) && annee < 2009) {
    reserves.push("les revalorisations d'un régime spécial avant 2009, qui suivaient "
      + "les salaires de ses actifs et qu'aucune série publique ne donne");
  }
  if (actuel.regimes.some((r) => r.au_depart > 0 && r.regle === REGLE_POINT
      && r.fiabilite < Fiabilite.HAUTE)) {
    reserves.push("les valeurs de point que les séries du dépôt ne portent pas, "
      + "prolongées par la règle du régime général");
  }
  const reserve = reserves.length > 0
    ? '<p class="discret">Une partie de ce chemin est reconstituée plutôt '
      + `que lue : ${reserves.join(" ; ")}.</p>`
    : "";

  const aVenir = depart.aVenir
    ? ` Vos pensions qui n'ont pas encore commencé n'y sont pas, ni au départ ni
en ${courante} : elles s'y ajouteront à leur date.` : "";
  const chapeau = rienDeServi
    ? `Parti en ${departDate}, vous ne touchez encore rien du système actuel : votre
pension n'y a pas encore commencé. Il n'y a donc pas de chemin à refaire.`
    : `Votre pension a pris effet en ${departDate}. Ce que vous
touchez aujourd'hui, c'est elle, revalorisée chaque année par le texte de
chaque régime — et non par les prix${commencee > 0
    ? " —, plus la majoration pour enfants commencée depuis" : ""}. Le tableau refait le chemin.${aVenir}`;
  return g.depliant("Votre pension, de votre départ à aujourd'hui", `
<p class="chapeau">${chapeau}</p>
${tableau}
${ecart}
${tranche}
${notionnels}
${reserve}
`, "resultats-aujourdhui");
}

/**
 * Ce que la ligne de réversion dit d'un minimum que la réversion ne compte
 * pas, par le libellé de son avantage ; un autre libellé se lit tel quel.
 */
const MINIMA_NON_REVERSES = Object.freeze({
  "Pension minimum (AVTS)": "de pension minimum",
  "Plancher de la pension substituée": "du plancher de la pension substituée",
});

/**
 * Ce que motive une ligne de réversion qui n'est pas servie entière.
 */
const MOTIFS_DE_REVERSION = Object.freeze({
  minimum: "portée au minimum de la réversion",
  maximum: "ramenée au maximum de la réversion",
  ecretee: "réduite : avec ses ressources, elle dépasserait le plafond",
  ressources: "rien : ses ressources dépassent le plafond",
  cumul: "réduite : avec ses propres retraites, elle dépasserait la limite de cumul",
  mariage: "rien : le mariage est trop court ou trop tardif",
  remariage: "rien : son union nouvelle la lui retire",
  non_portee: "non calculée : ce régime n'est pas encore porté",
  veuve_seule: "rien : ce régime ne la sert qu'à la veuve",
  capital: "versée en capital, dix fois ce montant annuel en une fois",
});

/**
 * Le moment que précèdent les mois des ressources qu'une ligne de réversion
 * retient sous son plafond (`ressources_examinees_au`, R. 353-1) : sa date
 * d'effet depuis juillet 2004 ; avant, la demande, puis le décès quand la
 * condition n'y est pas remplie.
 */
const MOMENTS_DES_RESSOURCES = Object.freeze({
  date_d_effet: "sa date d'effet",
  demande: "sa demande",
  deces: "votre décès",
});

/**
 * Les mois de leur période (`periode_de_reference`), en lettres, et ce qui
 * fait retenir les douze : celles des trois dépassent le plafond (R. 353-1).
 */
const PERIODES_DES_RESSOURCES = Object.freeze({
  3: ["trois", []],
  12: ["douze", ["celles des trois derniers"]],
});

/**
 * Ce que chaque régime reverse de la majoration pour enfants du défunt :
 * l'Agirc-Arrco en entier, hors du taux (accord du 17 novembre 2017, article
 * 109) ; les IEG et la SNCF la moitié, avec la pension (annexe 3 au statut
 * national, article 22 ; décret n° 2008-639, article 18).
 */
const MAJORATION_REVERSEE = Object.freeze({
  reversion_agirc_arrco: "reversée en entier",
  reversion_ieg: "la moitié de la vôtre",
  reversion_sncf: "la moitié de la vôtre",
});

/**
 * La réversion que le conjoint déclaré recevrait (le domaine de la réversion,
 * docs/architecture.md, § 11) : dans le système actuel, régime par régime ;
 * dans les trois autres, rien — les comptes notionnels ne servent que les
 * droits de qui a cotisé, et la proposition supprime la réversion avec les
 * autres avantages. Sans décès déclaré, le décès est supposé juste après le
 * départ, ou cette année pour qui est déjà parti : la réversion porte alors
 * sur la pension même que la page affiche, et dans ses euros.
 */
function reversionDuConjoint(contexte, comparaison, saisie, montants) {
  const reversion = comparaison.reversion;
  if (reversion === null) return "";
  const simulateur = contexte.simulateur(comparaison.parametres);
  const catalogue = simulateur.catalogue;
  const coefficient = simulateur.macro.coefficientPrix(
    reversion.annee, comparaison.parametres.annee_euros_constants);
  // Chaque ligne au taux de SON régime : la cotisation maladie de 1 % ne
  // frappe que la réversion d'une complémentaire qui la prélève. Le total est
  // la somme des lignes, et non le total au taux du titulaire. La réversion
  // paie celle de la SNCF sous la moitié de son plafond (décret n° 2007-1056,
  // art. 7, VII), quand la pension du défunt la paie sous le plafond entier ;
  // aucune majoration pour enfants n'en paie (L. 131-2, 1°) : ni celle du
  // défunt qu'elle reverse, ni celles dont le régime général majore la
  // réversion du survivant, pour trois enfants (L. 353-1) ou pour enfant à
  // charge (L. 353-5).
  const mensuel = (annuel, regime) => montants.pensionDuRegime(
    annuel * coefficient, regime) / MOIS_PAR_AN;
  const majorationsPourEnfants = (ligne) => ligne.majoration + ligne.majoration_trois_enfants
    + ligne.majoration_forfaitaire_enfants;
  const reverse = (annuel, ligne, majoration = majorationsPourEnfants(ligne)) =>
    montants.pensionDuRegime(annuel * coefficient, ligne.regime, true,
      majoration * coefficient) / MOIS_PAR_AN;
  // L'une d'elles, que la ligne dit à part.
  const pourEnfants = (annuel, ligne) => reverse(annuel, ligne, annuel);
  const totalMensuel = reversion.regimes.reduce(
    (somme, ligne) => somme + reverse(ligne.montant, ligne), 0);
  const nomRegime = fichesDesRegimes(contexte).lie;
  const mois = (date) => echapper(String(new DateMois(
    Number(date.slice(0, 4)), Number(date.slice(5, 7)))));
  const aPartirDe = (date) => `à partir ${deMois(mois(date))}`;

  let quand;
  if (reversion.avant_le_depart) {
    quand = `À votre décès, en ${mois(reversion.deces)}, avant votre départ,`;
  } else if (!reversion.deces_suppose) {
    quand = `À votre décès, en ${mois(reversion.deces)},`;
  } else if (comparaison.aujourd_hui !== null) {
    quand = `Si vous décédiez cette année, en ${reversion.annee},`;
  } else {
    quand = "Si vous décédiez juste après votre départ, en "
      + `${echapper(String(comparaison.carriere.dateLiquidation))},`;
  }

  // Les ressources que le plafond retient à la date d'effet : celles des trois
  // mois qui précèdent le moment que la version dit, ou des douze (R. 353-1) ;
  // tues quand le conjoint n'en a ni dites ni retenues. Ce qui les fait
  // retenir se dit avec elles, chacune dépassant le plafond : les trois
  // derniers des douze mois, et, avant juillet 2004, la demande examinée avant
  // le décès (`moments_examines`).
  const examinees = (ligne) => {
    const moment = MOMENTS_DES_RESSOURCES[ligne.ressources_examinees_au];
    const periode = PERIODES_DES_RESSOURCES[ligne.periode_de_reference];
    if (moment === undefined || periode === undefined
        || (ligne.ressources_retenues <= 0 && reversion.ressources_presumees)) {
      return null;
    }
    const [mois, derniers] = periode;
    const raisons = [...derniers, ...(ligne.moments_examines ?? []).slice(0, -1).map(
      (precedent) => `celles des mois qui précèdent ${MOMENTS_DES_RESSOURCES[precedent]}`)];
    return `ressources des ${mois} mois qui précèdent ${moment} : `
      + `${g.euros(ligne.ressources_retenues * coefficient)} par an`
      + (raisons.length ? `, ${raisons.join(" et ")} dépassant le plafond` : "");
  };

  // L'Agirc-Arrco reverse en entier la majoration pour enfants du défunt, hors
  // du taux, les IEG et la SNCF la moitié ; le régime général majore la
  // réversion de 10 % pour trois enfants, puis de 11,1 % aux petites
  // retraites, à l'âge du taux plein : la ligne dit quelle part du montant
  // chacune fait, ou quand la seconde commencera.
  const dont = (ligne) => {
    const parts = [];
    const ressources = examinees(ligne);
    if (ressources !== null) {
      parts.push(ressources);
    }
    if (ligne.majoration > 0) {
      const reversee = MAJORATION_REVERSEE[ligne.fiche];
      parts.push(`dont ${g.euros(pourEnfants(ligne.majoration, ligne))} `
        + `de majoration pour enfants${reversee === undefined ? "" : `, ${reversee}`}`);
    }
    if (ligne.majoration_trois_enfants > 0) {
      parts.push(`dont ${g.euros(pourEnfants(ligne.majoration_trois_enfants, ligne))} `
        + "de majoration pour trois enfants");
    }
    // Ce que la majoration pour enfant à charge devient quand un enfant n'est
    // plus à charge, ou que sa propre retraite commence.
    const devient = (etapes) => etapes.map(([jour, montant]) => (montant > 0
      ? `${g.euros(pourEnfants(montant, ligne))} ${aPartirDe(jour)}`
      : `plus rien ${aPartirDe(jour)}`));
    const etapes = ligne.majoration_forfaitaire_enfants_etapes ?? [];
    if (ligne.majoration_forfaitaire_enfants > 0) {
      const suite = devient(etapes);
      parts.push(`dont ${g.euros(pourEnfants(ligne.majoration_forfaitaire_enfants, ligne))} `
        + "de majoration pour enfants à charge" + (suite.length ? `, ${suite.join(", ")}` : ""));
    } else if (etapes.length) {
      // Nulle à la date d'effet, elle commence avec la part de l'enfant né ou
      // redevenu à charge après elle (R. 353-10) : en plus, à sa date.
      const [[jour, montant], ...apres] = etapes;
      const suite = devient(apres);
      parts.push(`${g.euros(pourEnfants(montant, ligne))} de plus ${aPartirDe(jour)}, `
        + "majoration pour enfants à charge" + (suite.length ? `, ${suite.join(", ")}` : ""));
    }
    // Avant juillet 2004, la limite de cumul revue quand sa propre retraite
    // suit la réversion.
    if (ligne.reduction_du_cumul > 0) {
      parts.push(`${g.euros(mensuel(ligne.reduction_du_cumul, ligne.regime))} de moins `
        + `${aPartirDe(ligne.cumul_effet)}, limite de cumul avec sa propre retraite`);
    }
    // Depuis, la révision sous le plafond de ressources (R. 353-1-1) : ce que
    // chacune retire ou ajoute à la précédente, chaque réduction que le modèle
    // rend se comptant depuis la date d'effet, et les ressources qu'elle retient ;
    // puis jusqu'à quand la réversion reste révisable.
    const retenues = new Map(ligne.ressources_des_revisions ?? []);
    let retiree = 0;
    (ligne.revisions ?? []).forEach(([jour, reduction], rang) => {
      const ecart = mensuel(Math.abs(reduction - retiree), ligne.regime);
      const sens = Math.round(ecart) === 0 ? "sans changement"
        : `${g.euros(ecart)} de ${reduction > retiree ? "moins" : "plus"}`;
      const sur = retenues.has(jour)
        ? `, révisée sur ${g.euros(retenues.get(jour) * coefficient)}`
          + (rang === 0 ? " de ressources par an" : "")
        : "";
      parts.push(`${sens} ${aPartirDe(jour)}${sur}`);
      retiree = reduction;
    });
    // Révisable, elle l'est aussi sans révision depuis juillet 2004, quand son
    // plafond la mesure à sa date d'effet ; rien ne le dit de celle qui ne
    // l'est plus dès son point de départ, ni de celle que ses ressources ne
    // réduisent pas.
    const derniere = ligne.derniere_revision ?? null;
    if ((ligne.revisions ?? []).length > 0
        || (ligne.ressources_examinees_au === "date_d_effet"
          && (derniere === null || derniere > ligne.date_effet))) {
      parts.push(derniere === null
        ? "révisable jusqu'à sa retraite"
        : `révisable jusqu'en ${mois(derniere)}`);
    }
    // Avant 1995, les majorations forfaitaires qui l'ont portée de 50 % ou de
    // 52 % à 54 %, à leur date.
    for (const [jour, montant] of ligne.majorations_forfaitaires ?? []) {
      if (montant > 0) {
        parts.push(`${g.euros(mensuel(montant, ligne.regime))} de plus ${aPartirDe(jour)}, `
          + "majoration forfaitaire");
      }
    }
    if (ligne.majoration_petites_retraites > 0) {
      const montant = g.euros(mensuel(ligne.majoration_petites_retraites, ligne.regime));
      parts.push(ligne.majoration_petites_retraites_effet <= ligne.date_effet
        ? `dont ${montant} de majoration de 11,1 %`
        : `${montant} de plus ${aPartirDe(ligne.majoration_petites_retraites_effet)}, `
          + "majoration de 11,1 %");
    }
    // Partagée avec les précédents conjoints, la ligne dit sa part ; arrêtée par
    // l'union nouvelle du survivant, jusqu'à quand.
    if (ligne.part < 1) {
      parts.push(`sa part, ${g.pourcentage(ligne.part, false, 0)}, au prorata des mariages`);
    }
    if (ligne.fin !== null) {
      parts.push(`jusqu'en ${mois(ligne.fin)}, que son union nouvelle arrête`);
    }
    // Payée « sans augmentation de taux » depuis l'union nouvelle (loi de
    // 1948, article 32, X), puis entière quand elle cesse (loi n° 64-1339,
    // article 10) : le montant que la ligne affiche ne suit plus les prix.
    if ((ligne.gel ?? null) !== null) {
      parts.push(`figée ${aPartirDe(ligne.gel)} par son union nouvelle, sans revalorisation`
        + (ligne.gel_leve === null ? ""
          : `, puis entière de nouveau ${aPartirDe(ligne.gel_leve)}`));
    }
    return parts.length ? ` <span class="discret">(${parts.join(" ; ")})</span>` : "";
  };
  // Le régime général reverse la pension sans le minimum contributif qui la
  // relevait, et avec ce que le maximum des pensions en avait retiré : la
  // cellule dit ces parts, que le taux ne multiplie pas ou qu'il reprend.
  // Sous le plafond du ménage (`plafond_du_menage`), c'est avec les ressources
  // du ménage que la réversion dépasse : non quand l'union se forme après la
  // date d'effet, que la révision qui suit compte, ni avant juillet 2004.
  const motif = (ligne) => (ligne.motif === "ecretee" && ligne.plafond_du_menage
    ? "réduite : avec les ressources du ménage, elle dépasserait le plafond"
    : MOTIFS_DE_REVERSION[ligne.motif]);
  // Sous le code du minimum contributif, l'étape « compléter » écrit aussi la
  // pension minimum d'avant avril 1983, qu'il remplace, et le plancher de la
  // pension substituée : la cellule nomme chacun par le libellé de son avantage,
  // celui de la liquidation que la réversion lit, à moins qu'il ne soit mort
  // avant son départ.
  const minimum = (regime) => {
    const noms = reversion.avant_le_depart ? [] : comparaison.actuel.avantages_appliques
      .filter((avantage) => avantage.code === "minimum_contributif"
        && (avantage.par_regime ?? []).some(([code, part]) => code === regime && part > 0))
      .map((avantage) => MINIMA_NON_REVERSES[avantage.libelle]
        ?? `de ${avantage.libelle.charAt(0).toLowerCase()}${avantage.libelle.slice(1)}`);
    return noms.length > 0 ? [...new Set(noms)].join(" et ") : "de minimum contributif";
  };
  // La réversion reprend ce que la décote du départ retirait de la pension
  // (complémentaires des indépendants, médecins partis avant 2017), et relève
  // la majoration du médecin parti depuis, trop faible pour son texte.
  const reprise = (regime) => ((comparaison.actuel.pensions_par_regime
    .find((pension) => pension.regime === regime)?.abattement_des_points ?? 0.0) >= 1
    ? "que la réversion y ajoute, la caisse y comptant une majoration minimale"
    : "que la décote en retirait, que la réversion reprend");
  const lignes = reversion.regimes.map((ligne) => [
    nomRegime(ligne.regime),
    g.euros(mensuel(ligne.base, ligne.regime)) + (ligne.minimum_contributif > 0
      ? ` <span class="discret">(dont ${g.euros(mensuel(ligne.minimum_contributif,
        ligne.regime))} ${echapper(minimum(ligne.regime))}, que la réversion ne compte `
        + "pas)</span>"
      : "") + (ligne.ecretement_du_maximum > 0
      ? ` <span class="discret">(et ${g.euros(mensuel(ligne.ecretement_du_maximum,
        ligne.regime))} que le maximum des pensions en retirait, `
        + "que la réversion reprend)</span>"
      : "") + (ligne.abattement_repris > 0
      ? ` <span class="discret">(et ${g.euros(mensuel(ligne.abattement_repris,
        ligne.regime))} ${reprise(ligne.regime)})</span>`
      : ""),
    ligne.fiche === null ? "—" : g.pourcentage(ligne.taux, false, 0),
    ligne.motif === "servie" ? g.euros(reverse(ligne.montant, ligne)) + dont(ligne)
      : `${g.euros(reverse(ligne.montant, ligne))} <span class="discret">`
        + `(${motif(ligne)})</span>` + dont(ligne),
    ligne.date_effet === null ? "—" : mois(ligne.date_effet),
  ]);
  lignes.push(["Réversion du système actuel", "", "",
    `<strong>${g.euros(totalMensuel)}</strong>`, ""]);
  const tableau = g.tableau(
    ["Régime", "Votre pension", "Taux", "Sa réversion", "À partir de"],
    lignes,
    ["", "nombre", "nombre", "nombre", "texte"],
    `Système 1 : la réversion, régime par régime, en euros ${montants.net ? "nets" : "bruts"} `
      + "par mois",
    true,
  );

  // Mort avant son départ, l'assuré n'a pas de pension : la réversion porte sur
  // celle qu'il eût obtenue à son décès (R. 353-6).
  const avantLeDepart = reversion.avant_le_depart
    ? "\n<p>Mort avant votre départ, vous n'auriez pas de pension : la réversion se\n"
      + "calcule sur celle que vous auriez obtenue à votre décès, sur vos droits de ce\n"
      + "jour-là et sans décote — au régime général, au taux plein quel que soit votre\n"
      + "âge.</p>"
    : "";
  const conjoint = comparaison.carriere.conjoint;
  const reserves = [];
  if (reversion.ressources_presumees) {
    reserves.push("aucune ressource propre à votre conjoint, faute de l'avoir dite");
  }
  if (conjoint.mariage_presume) {
    reserves.push("un mariage à vos "
      + `${contexte.paquet.presomptions.mariage_des_conjoints.valeur} ans`);
  }
  if (conjoint.nouvelle_union === null) {
    reserves.push("un conjoint qui vivrait seul après votre décès");
  } else if (conjoint.ressources_du_nouveau_conjoint === null) {
    reserves.push("aucune ressource à son nouveau conjoint, faute de l'avoir dite");
  }
  if (comparaison.carriere.exConjoints.length === 0) {
    reserves.push("aucun précédent mariage, faute d'en avoir déclaré");
  }
  // Avant juillet 2004, les mois de la demande, que le modèle présume
  // (`reversion_demandee_le_mois_avant_sa_date_d_effet`) : retenus, ou
  // examinés avant ceux du décès (`moments_examines`).
  if (reversion.regimes.some((ligne) => (ligne.moments_examines ?? []).includes("demande")
      && examinees(ligne) !== null)) {
    reserves.push("une demande de réversion le mois qui précède sa date d'effet");
  }

  return `
<div class="carte" id="resultats-reversion">
<h3>La réversion de votre conjoint</h3>
<p>${quand} votre conjoint recevrait du système actuel
<strong>${g.nombre(totalMensuel, 0)} ${montants.unitePension}</strong>
de pension de réversion, en euros de ${saisie.euros} comme les montants
ci-dessus.</p>${avantLeDepart}
${tableau}
<p>Dans les systèmes 2, 3 et 4, <strong>aucune réversion</strong> : les comptes
notionnels ne servent que les droits de qui a cotisé, et notre proposition
supprime la réversion avec les autres avantages qui ne viennent pas d'une
cotisation.</p>
<p class="discret">Ce que ce montant suppose : ${reserves.join(" ; ")}.</p>
</div>`;
}

/**
 * Ce que l'âge légal de la proposition fait au départ, quand il le reporte.
 *
 * Le montant du système 4 n'est alors pas servi à la même date que les trois
 * autres : il l'est à 65 ans, après des années de travail et de cotisation que
 * les autres ne comptent pas. Le taire ferait lire côte à côte deux pensions
 * qui ne commencent pas le même mois, et prendre pour un gain du compte ce qui
 * est d'abord un départ plus tardif.
 */
function reportProposition(comparaison) {
  if (!comparaison.departReporte) return "";
  const initiale = comparaison.carriere;
  const reportee = comparaison.carriere_liberal;
  return "<p class=\"note\"><strong>La proposition fixe l'âge légal de départ à "
    + `${age(comparaison.parametres.age_legal_liberal)}.</strong> Sous elle, `
    + `vous ne partiriez pas à ${age(initiale.age_liquidation || 0.0)} mais à `
    + `${age(reportee.age_liquidation)}, en ${echapper(String(reportee.dateLiquidation))} : `
    + "le montant du système 4 est celui de ce départ-là. Jusque-là, vous restez "
    + "dans la situation de votre dernière année — le même statut, le même "
    + "salaire relatif —, et vous cotisez. Des cotisations en plus et une "
    + "retraite plus courte font une pension mensuelle plus forte ; le report "
    + "retire les mois de pension d'avant cet âge, que montre le graphique "
    + "« Ce que chaque système finit par verser ».</p>";
}

export const NATURES_PART_EMPLOYEUR = {
  appelee: "contribution appelée par décret ou par arrêté",
  implicite: "taux implicite reconstitué par les documents budgétaires",
  repli: "aucune série publiée : effort du privé de la même année",
  retraite_seule: "part « retraite seule » du taux de l'État, selon la Cour des comptes",
};

/**
 * Un montant qui est un ÉCART : il se lit avec son signe, positif compris.
 */
/**
 * Ce que la garantie sert AUJOURD'HUI à un retraité — le montant d'en haut.
 *
 * Le tableau refait la garantie à la date du départ, parce que c'est là que la
 * chaîne se lit. Pour qui est déjà parti, le montant affiché plus haut est
 * celui d'aujourd'hui : la garantie s'y calcule sur la pension de cette année
 * et sur le plancher de cette année, et cette phrase dit les deux.
 */
function garantieDAujourdhui(comparaison) {
  const aujourdhui = comparaison.aujourd_hui;
  if (aujourdhui === null) return "";
  const annee = aujourdhui.annee;
  const mois = (annuel) => g.eurosCentimes(annuel / MOIS_PAR_AN);
  const debut = "<p>Vous êtes déjà à la retraite : le montant affiché plus haut "
    + `est celui de ${annee}, et la garantie s'y calcule sur la pension `
    + "de cette année. ";
  if (comparaison.carriere.residence !== null) {
    return debut + "Vous résidez hors de France : elle ne vous est pas servie.</p>";
  }
  if (!aujourdhui.garantie_residence) {
    return debut + `Vous ne passez que ${comparaison.carriere.moisEnFrance} mois par `
      + "an en France : elle ne vous est pas servie.</p>";
  }
  if (!aujourdhui.garantie_ouverte) {
    const ouverture = comparaison.carriere.annee_naissance + MinimumVieillesse.AGE_OUVERTURE;
    return debut + `Elle ne s'ouvre qu'à 65 ans, en ${ouverture} : rien `
      + "n'est servi aujourd'hui.</p>";
  }
  const forme = formeGarantie(comparaison.parametres);
  if (aujourdhui.garantie_vieillesse > 0) {
    return debut
      + `La pension obligatoire, ${mois(aujourdhui.ressources_garantie)} `
      + `par mois, ${forme.situe(aujourdhui.ressources_garantie, aujourdhui.plancher_garantie)} `
      + ": la garantie y ajoute "
      + `<strong>${mois(aujourdhui.garantie_vieillesse)} par mois</strong>, `
      + "que l'impôt finance.</p>";
  }
  return debut
    + `La pension obligatoire, ${mois(aujourdhui.ressources_garantie)} par `
    + `mois, ${forme.situe(aujourdhui.ressources_garantie, aujourdhui.plancher_garantie)} : `
    + "la garantie ne sert rien.</p>";
}

/**
 * La forme de la garantie vieillesse, pour le texte (décisions 100 et 102 du
 * programme) : dégressive, elle retire la pension en entier jusqu'à `part` du
 * plancher, puis de `taux` seulement, et s'éteint à `sortie` fois le plancher.
 * `situe` dit où des ressources annuelles tombent face à un plancher annuel,
 * en euros par mois : sous lui, entre lui et la sortie, ou au-delà.
 */
function formeGarantie(parametres) {
  const part = parametres.part_retrait_entier_garantie;
  const taux = parametres.taux_retrait_garantie;
  const sortie = part + (1.0 - part) / taux;
  const mois = (annuel) => g.eurosCentimes(annuel / MOIS_PAR_AN);
  return {
    part,
    taux,
    sortie,
    partTexte: g.pourcentage(part, false, 0),
    tauxTexte: g.pourcentage(taux, false, 0),
    sortieTexte: g.nombre(sortie, 1),
    complement: (plancher, ressources) => complementGarantie(plancher, ressources, part, taux),
    situe: (ressources, plancher) => {
      if (ressources <= plancher) return `reste sous le plancher de ${mois(plancher)}`;
      if (ressources < sortie * plancher) {
        return `dépasse le plancher de ${mois(plancher)}, sans atteindre les `
          + `${mois(sortie * plancher)} où la garantie s'éteint`;
      }
      return `dépasse les ${mois(sortie * plancher)} où la garantie s'éteint, `
        + `${g.nombre(sortie, 1)} fois le plancher`;
    },
  };
}

function eurosSigne(montant, centimes = true) {
  const signe = montant > 0 ? "+" : "";
  return `${signe}${centimes ? g.eurosCentimes(montant) : g.euros(montant)}`;
}

/**
 * Ce que le mode courant suppose, en une phrase, là où il s'applique.
 *
 * En NET, ce qu'il faut dire : le taux de la personne, sa tranche de CSG et le
 * revenu fiscal qui la fixe — présumé fait de ses seules pensions, ou celui
 * qu'elle a dit —, et l'hypothèse des cinq systèmes notionnels, qui gardent ce
 * taux (`prelevements_remuneration.yaml`). En BRUT, c'est le rappel qu'un brut n'est pas ce qu'on
 * touche.
 *
 * Le net est le défaut depuis le 5 novembre 2026 : sa note se lit sur chaque
 * page de résultats. Le taux reste en clair, d'un coup d'œil ; ce qui le fixe
 * s'ouvre sous un point d'interrogation, comme tout ce qui explique.
 */
function noteDuMode(montants) {
  if (!montants.net) {
    return "Le brut n'est pas ce qui arrive sur le compte : il reste à en "
      + "retirer les cotisations pour un salaire, la CSG pour une pension.";
  }
  const [taux, detail] = tauxEtDetailDuNet(montants);
  return `${taux}${g.bulle("Ce que le net retire", detail)}`;
}

/** La note du net en deux temps : le taux, en clair, puis ce qui le fixe. */
function tauxEtDetailDuNet(montants) {
  const autres = " Les autres systèmes gardent ce taux : le simulateur suppose "
    + "que la réforme ne change pas vos prélèvements.";
  const nette = `La pension est nette de ${g.pourcentage(montants.tauxPension, false, 1)}.`;
  const sansPrelevement = "La pension n'est pas prélevée.";
  if (montants.nonResident) {
    const motifs = {
      france_competente: "la France seule vous sert une pension",
      residence_competente: "l'État où vous résidez vous sert une pension, et c'est "
        + "lui qui prend en charge vos soins",
      quinze_ans: "votre pension française rémunère au moins quinze années d'assurance",
      moins_de_quinze_ans: "votre pension française rémunère moins de quinze années "
        + "d'assurance",
    };
    const sansCsg = "Vous résidez hors de France : ni CSG, ni CRDS, ni contribution "
      + "de solidarité.";
    if (!montants.couvert) {
      return [sansPrelevement, `${sansCsg} Vous ne relevez pas non plus `
        + `de l'assurance maladie française : ${motifs[montants.motifCouverture]}.`
        + autres];
    }
    return [nette, `${sansCsg} Mais vous relevez de l'assurance maladie française, `
      + `parce que ${motifs[montants.motifCouverture]} : une cotisation de `
      + `${g.pourcentage(montants.tauxRegimeGeneral, false, 1)} sur la retraite de `
      + `base du régime général et de ${g.pourcentage(montants.tauxMaladie, false, 1)} `
      + "sur la complémentaire." + autres];
  }
  if (montants.aspa) {
    return [sansPrelevement, "Allocataire de l'ASPA, vous êtes exonéré de CSG, de "
      + "CRDS, de contribution de solidarité et de cotisation maladie, et l'ASPA ne "
      + "l'est jamais." + autres];
  }
  let revenu = "";
  if (montants.revenuFiscal !== null) {
    revenu = montants.revenuPresume
      ? ", présumé fait de vos seules pensions, abattues de 10 % : "
        + `${g.euros(montants.revenuFiscal)}. Vous pouvez dire le vôtre dans `
        + "les options de modélisation"
      : `, celui que vous avez dit : ${g.euros(montants.revenuFiscal)}`;
  }
  const assise = `Ce taux se lit sur le revenu fiscal de référence de votre foyer${revenu}.`;
  if (montants.tauxPension === 0) {
    return ["La pension n'est pas prélevée : votre foyer est exonéré.", `${assise}${autres}`];
  }
  const prelevements = montants.tranche === "taux réduit"
    ? "la CSG au taux réduit et la CRDS"
    : `la CSG au ${montants.tranche}, la CRDS, la contribution de solidarité et `
      + "1 % de cotisation maladie sur la part complémentaire de votre pension "
      + "du système actuel";
  return [nette, `Elle retire ${prelevements}. ${assise}${autres}`];
}

/**
 * Le statut dont le modèle ne sait pas faire la fiche de paie, s'il y en a.
 *
 * L'exploitant agricole relève de la MSA, l'élu touche une indemnité de
 * fonction, l'ultramarin a la caisse de sa collectivité. Le nombre saisi est
 * alors lu comme un brut, et le taire ferait croire à une conversion qui n'a
 * pas eu lieu.
 */
function mentionConversion(saisie, echelle) {
  if (!saisie.saisieEnNet) {
    return "";
  }
  const sans = saisie.lignesCarriere.filter(
    (ligne) => !ligne.sans_emploi && !saisie.enChiffreDAffaires(ligne.statut)
      && !saisie.enIndice(ligne.statut) && !echelle.convertit(ligne.statut),
  );
  if (!sans.length) {
    return "";
  }
  return '<p class="note avertissement" style="margin-top:0.6rem">'
    + g.icone("triangle-alert", "Avertissement")
    + "<span>Le modèle ne connaît pas les prélèvements hors retraite "
    + "de l'un de vos statuts : pour lui, le montant saisi est lu "
    + "<strong>tel quel</strong>, comme un brut. La pension, elle, reste "
    + "affichée en net.</span></p>";
}

/**
 * Le lien qui passe de net à brut, et retour — montants déjà traduits.
 *
 * LES MONTANTS SAISIS SONT TRADUITS, et c'est tout l'enjeu : en mode net, le
 * nombre du formulaire est un net. Le recopier tel quel dans l'autre mode le
 * ferait relire comme un brut, et la page reviendrait en décrivant une AUTRE
 * carrière — mieux payée d'un quart.
 */
function basculeMontants(saisie, echelle, tauxPension) {
  const versLeNet = !saisie.enNet;
  // PAS D'ANCRE AU BOUT DE L'ADRESSE : le fragment est déjà celui du lecteur,
  // et un second `#` allonge la dernière valeur de la requête au lieu de
  // désigner une section — `montants=brut#resultats` n'est pas un mode.
  const cible = g.lienAvecRequete("/simuler", echapper(saisie.requete(
    remplacementsMontants(saisie, echelle, tauxPension))));
  // L'état courant n'a pas d'adresse : c'est celle où l'on est déjà. Le net
  // d'abord, comme le défaut.
  const branches = versLeNet
    ? [["net avant impôt", cible], ["brut", "#"]]
    : [["net avant impôt", "#"], ["brut", cible]];
  return g.bascule("Montants", branches,
    saisie.enNet ? "net avant impôt" : "brut");
}

/**
 * Ce que la bascule net/brut change dans l'adresse : le mode, et chaque
 * montant saisi déjà traduit dans l'autre. Voir `remplacementsUnite`.
 */
function remplacementsMontants(saisie, echelle, tauxPension) {
  const versLeNet = !saisie.enNet;
  const remplacements = { montants: versLeNet ? "net" : "brut" };
  // LA PENSION SAISIE SE TRADUIT COMME LES SALAIRES, et pour exactement la
  // même raison : le nombre du formulaire est un net en mode net. Le recopier
  // tel quel dans l'autre mode le ferait relire comme un brut — une pension
  // plus petite d'un dixième —, et la page reviendrait en décrivant une autre
  // carrière que celle qu'on venait de calculer. Le taux est celui des
  // pensions, non celui d'un salaire : la CSG, la CRDS, la CASA et la
  // cotisation maladie d'une complémentaire — le taux de la personne, que la
  // simulation donne, ou celui d'une pension de base quand il n'y en a pas.
  if (saisie.saisie_par === "pension") {
    remplacements.pension = nombreBrut(arrondir(
      versLeNet ? saisie.pension * (1 - tauxPension)
        : saisie.pension / (1 - tauxPension),
      0,
    ));
  }
  // Seule la saisie EN EUROS porte un net ou un brut : un multiple du salaire
  // moyen est un rapport entre deux bruts, que le mode ne touche pas.
  if (saisie.revenu_en_euros) {
    const lignes = saisie.lignesCarriere;
    // Un chiffre d'affaires n'est ni brut ni net, un indice non plus : ils
    // passent tels quels. Les autres, par la fiche de leur dernière année,
    // comme le calcul les lit (`Saisie.niveaux`).
    const traduits = lignes.map((ligne, rang) => nombreBrut(Math.round(
      saisie.enChiffreDAffaires(ligne.statut) || saisie.enIndice(ligne.statut)
        ? ligne.salaire
        : versLeNet
          ? echelle.netMensuel(ligne.salaire, ligne.statut, saisie.derniereAnnee(rang))
          : echelle.brutMensuelDirect(ligne.salaire, ligne.statut, saisie.derniereAnnee(rang)),
    ), 0));
    remplacements.salaire = traduits[0];
    traduits.slice(1).forEach((valeur, index) => {
      remplacements[`metier${index + 2}_salaire`] = valeur;
    });
  }
  return remplacements;
}

/**
 * Le libellé de la fiche est-il féminin ? « Rémunération brute » et
 * « Rémunération nette », d'un agent public ou d'un non-titulaire, sont les
 * seuls des quatre profils : salaire et revenu ne le sont pas. Ce qui les suit
 * s'accorde — « la rémunération nette pleine ».
 */
function feminin(libelle) {
  return libelle.toLowerCase().startsWith("rémunération");
}

/**
 * Ce qu'un actif touche PENDANT qu'il cotise, dans les deux systèmes.
 *
 * Le reste de la page compare des pensions, c'est-à-dire des montants qu'on
 * touchera dans trente ans ; ce bloc compare des salaires, c'est-à-dire des
 * montants qu'on touche le mois prochain. C'est la seule ligne du site où une
 * réforme des retraites se lit sur une fiche de paie.
 *
 * Il ne s'affiche pas pour tout le monde : un retraité ne cotise plus, et
 * quatre familles de statut n'ont pas les taux hors retraite du régime
 * général — la MSA, l'outre-mer, les élus, et qui n'a pas d'emploi. Hors de ces
 * deux cas, il n'y a rien à montrer, et mieux vaut ne rien montrer qu'un net
 * faux.
 *
 * Trois chiffres ouverts, le reste replié : la page de résultats tient un
 * budget de mots et n'ouvre aucun tableau. Le net d'aujourd'hui, celui de la
 * proposition, l'écart — puis la fiche de paie entière, ligne à ligne, pour
 * qui déplie.
 *
 * Quatre profils, et un libellé par profil : ce qui s'écrit « salaire » pour un
 * salarié du privé s'écrit « rémunération » pour un agent public, primes et
 * indemnité comprises, et « revenu professionnel » pour un indépendant ; et la
 * ligne « coût du travail » ne s'affiche que là où ce que verse l'employeur est
 * un prix du travail, non un taux d'équilibre. ``remuneration.py`` porte la
 * décision, ce bloc l'écrit, et accorde ce qui suit le libellé (`feminin`).
 * Le paquet dit la Lodeom, quand l'employeur l'applique.
 */
function salaireNet(comparaison, saisie, paquet) {
  const remuneration = comparaison.remuneration;
  if (remuneration === null) {
    return "";
  }
  const reference = remuneration.reference;
  const avant = reference.droitEnVigueur;
  const apres = reference.proposition;
  const gain = remuneration.gainNetMensuel;

  const net = echapper(remuneration.libelleNet.toLowerCase());
  const ouverture = [
    g.fiche(`votre ${net} en ${reference.annee}`, g.euros(avant.net / 12)),
    g.fiche("avec le système 4", g.euros(apres.net / 12)),
    g.fiche("par mois", eurosSigne(gain, false)),
  ].join("");
  const sens = gain >= 0 ? "de plus" : "de MOINS";
  const duree = remuneration.annees.length;
  const cumul = remuneration.gainNetCumule;
  const reste = duree > 1
    ? ` Sur les ${duree} années qui vous séparent de la retraite : `
      + `${eurosSigne(cumul, false)} en euros de ${saisie.euros}.`
    : "";
  // Trois hypothèses, et il faut dire laquelle vaut ici : le coût du travail
  // tenu fixe quand l'employeur verse des taux de droit commun, l'assiette
  // tenue fixe quand il n'y a pas d'employeur, le PARTAGE quand ce qu'il verse
  // est un taux d'équilibre.
  let sousQuelleHypothese;
  if (remuneration.incidence === Incidence.PARTAGEE) {
    sousQuelleHypothese = "la moitié de ce que votre employeur cesse de verser "
      + `revenant à votre ${echapper(remuneration.libelleAssiette.toLowerCase())}`;
    if (remuneration.departsAnticipes > 0) {
      sousQuelleHypothese += ", hors ce qui payait des départs anticipés";
    }
  } else if (remuneration.afficheCoutDuTravail) {
    sousQuelleHypothese = "à coût du travail inchangé pour votre employeur";
  } else {
    sousQuelleHypothese = `à ${echapper(remuneration.libelleAssiette.toLowerCase())} `
      + (feminin(remuneration.libelleAssiette) ? "inchangée" : "inchangé");
  }
  // D'où vient l'écart — la CSG allégée, le taux d'équilibre d'un employeur
  // public — est une explication, et elle faisait deux paragraphes de plus
  // entre le chiffre et la fiche de paie. Repliée, elle se lit à la demande ;
  // le chiffre, lui, reste ouvert.
  let rendu = salaireNetRendu(remuneration, net);
  if (rendu) {
    rendu = g.depliant("D'où vient cet écart de salaire", rendu);
  }
  // LE CHIFFRE DU MILIEU EST LE NET PLEIN : ce que la proposition laisse quand
  // elle a prélevé ses 23 points, et rien d'autre. Les cinq points que
  // personne n'impose n'en sont pas retirés — une épargne qu'on décide seul
  // n'est pas une retenue sur salaire —, mais la rente du système 4 affichée
  // plus haut les suppose placés, et il faut le dire dans la même phrase.
  let volontaire = "";
  if (remuneration.verseLeVolontaire) {
    const parametres = comparaison.parametres;
    const impose = tauxRetraitePropose(parametres)
      - tauxCapitalisationVolontaireApplique(parametres);
    const resteApres = reference.netApresVolontaire / 12;
    const ecartApres = remuneration.gainNetMensuelApresVolontaire;
    const plein = feminin(remuneration.libelleNet) ? "pleine" : "plein";
    volontaire = ` C'est votre ${net} ${plein} : le système 4 prélève
  ${g.pourcentage(impose, false, 0)} pour la retraite, et rien d'autre. La
  rente qu'il affiche plus haut suppose en plus que vous placez les
  <strong>${g.pourcentage(tauxCapitalisationVolontaireApplique(parametres), false, 0)}
  de capitalisation volontaire</strong> que la proposition vous rend — soit
  ${g.euros(remuneration.epargneVolontaireMensuelle)} par mois virés
  de votre ${net} sur un compte à votre nom, pas une retenue —, pour cotiser
  ${g.pourcentage(tauxRetraitePropose(parametres), false, 0)} en tout, comme
  aujourd'hui. Il vous reste alors ${g.euros(resteApres)} par mois,
  soit ${eurosSigne(ecartApres, false)} par rapport à aujourd'hui.`;
  }

  return `
<h2 id="salaire-net">Et pendant que vous cotisez</h2>
<p class="chapeau">Une réforme des retraites change aussi ce qui est prélevé sur
votre travail, donc ce que vous touchez chaque mois. Les systèmes 1, 2 et 3
prélèvent la même chose — ils ne changent
que ce qui est porté au compte. Le système 4, lui, y touche.</p>
<div class="carte">
  <div class="fiches">${ouverture}</div>
  <p>Soit <strong>${eurosSigne(gain, false)} ${sens} sur votre fiche de paie</strong>,
  ${sousQuelleHypothese}.${reste}${volontaire}</p>${rendu}
  ${salaireNetDetail(comparaison, remuneration, saisie, paquet)}
</div>`;
}

/**
 * Ce que la proposition REND, et d'où l'argent vient.
 *
 * Deux mouvements, et ils n'ont pas la même cause. Il faut donc deux
 * paragraphes, et surtout ne pas les fondre en un : le lecteur croirait qu'on
 * lui rend ce qu'on lui prenait pour sa retraite, et ce serait faux dans les
 * deux cas — la CSG d'activité ne finance aucune retraite, et la contribution
 * d'équilibre d'un employeur public n'est pas un prix du travail.
 */
function salaireNetRendu(remuneration, net) {
  const morceaux = [];
  if (remuneration.csgRendue > 0) {
    morceaux.push(`
  <p><strong>Votre CSG baisse de
  ${g.nombre(remuneration.csgRendue * 100, 2)} point</strong>, et c'est compris
  dans le chiffre ci-dessus. La proposition cesse d'affecter à la retraite les
  impôts et taxes qui la financent ; elle n'en garde pas la moitié : celle-là
  est rendue aux salaires. Ce qui, dans ces impôts, sort déjà d'une
  rémunération — la taxe sur les salaires et le forfait social — est supprimé,
  et le reste vous revient en points de CSG. <strong>Cette CSG-là ne finance
  aujourd'hui aucune retraite</strong> : ses ${g.pourcentage(0.092)} vont à la
  famille, à la maladie, à la dette sociale, au chômage et à l'autonomie, et
  rien à la vieillesse. Ce n'est donc pas une cotisation qu'on vous rend, c'est
  un impôt qu'on supprime. L'autre moitié éteint de la dette.</p>`);
  }
  if (remuneration.incidence === Incidence.PARTAGEE
      && remuneration.contributionEquilibre > 0) {
    // DEUX ASSIETTES, ET LA PHRASE LES NOMME TOUTES DEUX. Le taux d'équilibre
    // et les départs anticipés qu'il paie sont des parts du seul traitement
    // indiciaire ; ce qui en remonte va à la rémunération entière de la fiche,
    // primes et indemnité comprises.
    const traitement = "traitement indiciaire brut";
    const assiette = echapper(remuneration.libelleAssiette.toLowerCase());
    // Ce que le taux de l'État payait de départs anticipés, il le garde en
    // entier : la proposition les supprime, et seul le reste se partage.
    const partage = remuneration.departsAnticipes > 0
      ? `La proposition le ramène à
  la part employeur du taux unique. De ce qu'il cesse de verser, il garde en
  entier les ${g.pourcentage(remuneration.departsAnticipes)} de votre ${traitement}
  qui payaient des départs anticipés, puisque la proposition les supprime ; la
  moitié du reste revient à votre ${assiette}, l'autre moitié paie la dette de
  pensions déjà promises, qui reste due.`
      : `La proposition le ramène à
  la part employeur du taux unique, et la moitié de ce qu'il cesse de verser
  revient à votre ${assiette} — l'autre
  moitié paie la dette de pensions déjà promises, qui reste due.`;
    morceaux.push(`
  <p><strong>Votre employeur verse aujourd'hui
  ${g.pourcentage(remuneration.contributionEquilibre)} de votre
  ${traitement}</strong> pour votre retraite.
  Ce n'est pas un prix du travail : c'est le taux qui équilibre le régime,
  c'est-à-dire qui paie les pensions d'aujourd'hui. ${partage} C'est pourquoi
  votre ${net} monte de plus que ne le ferait une simple baisse de retenue.</p>`);
  }
  return morceaux.join("");
}

/** La fiche de paie entière, et ce qu'il faut savoir pour la discuter. */
function salaireNetDetail(comparaison, remuneration, saisie, paquet) {
  const reference = remuneration.reference;
  const avant = reference.droitEnVigueur;
  const apres = reference.proposition;
  const mois = (montant) => g.eurosCentimes(montant / 12);
  // TROIS COLONNES, ET NON QUATRE. Une colonne « écart » de plus forçait le
  // tableau à défiler latéralement sur un téléphone, et l'écart qui compte —
  // celui du net — est déjà le chiffre de tête.
  //
  // LA PREMIÈRE LIGNE N'EST PAS TOUJOURS LÀ. Le coût du travail suppose de
  // savoir ce que l'employeur verse ; quand ce qu'il verse est un taux
  // d'équilibre, ce n'est pas un prix du travail, et l'afficher tromperait.
  const avecCout = remuneration.afficheCoutDuTravail;
  const assiette = echapper(remuneration.libelleAssiette);
  const libelleNet = echapper(remuneration.libelleNet);
  const lignes = [];
  if (avecCout) {
    // Le mot s'affiche avec sa capitale, comme les autres intitulés de ligne,
    // mais renvoie à la même entrée du glossaire.
    lignes.push([g.terme("Coût du travail", "coût du travail"),
      mois(avant.coutDuTravail), mois(apres.coutDuTravail)]);
  }
  // Ce qu'on met sous « dont pour la retraite » suit la même logique : les deux
  // parts réunies quand la colonne part d'un coût du travail, la seule part de
  // l'assuré quand elle part de son assiette.
  const retraiteAvant = avecCout ? avant.retraiteTotale : avant.retraiteSalarie;
  const retraiteApres = avecCout ? apres.retraiteTotale : apres.retraiteSalarie;
  lignes.push([assiette, mois(avant.brut), mois(apres.brut)]);
  // L'indemnité compensatrice de la CSG d'un agent public est dans la première
  // ligne, que la carrière saisie ne porte pas : la ligne dit d'où viennent ces
  // euros. La proposition la garde, au même montant.
  const indemnite = remuneration.indemniteCsgMensuelle;
  if (indemnite > 0) {
    lignes.push(["Dont indemnité compensatrice de la CSG",
      g.eurosCentimes(indemnite), g.eurosCentimes(indemnite)]);
  }
  lignes.push(
    [`<strong>${libelleNet}</strong>`, `<strong>${mois(avant.net)}</strong>`,
      `<strong>${mois(apres.net)}</strong>`],
    [avecCout ? "Dont pour la retraite" : "Dont pour la retraite, à votre charge",
      mois(retraiteAvant), mois(retraiteApres)],
  );
  // Le placement que l'assuré décide seul. Il est SOUS le net, et non dans le
  // prélèvement retraite : rien ne l'impose, la fiche ne le retient pas, et le
  // net écrit au-dessus est le net plein. La colonne « Systèmes 1 à 3 » y porte
  // un tiret, et la ligne suivante dit ce qui reste à qui le fait.
  if (reference.epargneVolontaire > 0) {
    lignes.push(
      ["Placé volontairement sur un compte à votre nom, les points rendus",
        "—", mois(reference.epargneVolontaire)],
      [`${libelleNet} restant si vous les placez`, mois(avant.net),
        mois(reference.netApresVolontaire)],
    );
  }
  lignes.push(
    [avecCout ? "Ce qui vous arrive, sur 100 € coûtés"
      : `Ce qui vous reste, sur 100 € de ${assiette.toLowerCase()}`,
    g.pourcentage(avecCout ? avant.partQuiArrive : avant.net / avant.brut),
    g.pourcentage(avecCout ? apres.partQuiArrive : apres.net / apres.brut)],
  );
  const grille = g.tableau(
    ["Par mois", "Systèmes 1 à 3", "Système 4"],
    lignes, ["", "nombre", "nombre"],
    `Votre fiche de paie en ${reference.annee}, sous les quatre systèmes — `
    + `${remuneration.libelleStatut}`,
    true,
  );
  // TROIS LECTURES, une par incidence. Celle d'un agent public a dit « ne bouge
  // pas » jusqu'au 13 octobre 2026, sous un tableau où sa rémunération montait
  // de la moitié de ce que l'État cessait de verser, le partage du
  // 20 septembre (`Incidence.PARTAGEE`).
  const versee = `Ce que vous versez pour votre retraite passe de `
    + `${mois(retraiteAvant)} à ${mois(retraiteApres)} par mois, soit `
    + `<strong>${eurosSigne((retraiteApres - retraiteAvant) / 12)}</strong>`;
  const la = feminin(remuneration.libelleAssiette) ? "La" : "Le";
  // « monte de 792,00 € », « baisse de 12,00 € » : le sens dans le verbe.
  const deplace = (ecart) => `${ecart >= 0 ? "monte" : "baisse"} de `
    + g.eurosCentimes(Math.abs(ecart) / 12);
  let lecture;
  if (avecCout) {
    // Les deux montants du prélèvement sont sur la ligne du tableau : la
    // phrase n'en dit que l'écart, et le sens de chaque écart dans son verbe.
    // Que le coût du travail ne bouge pas, la méthode le dit juste dessous.
    lecture = `<p>Le prélèvement retraite ${deplace(retraiteApres - retraiteAvant)} `
      + `par mois ; le salaire brut ${deplace(apres.brut - avant.brut)}, et le `
      + `net ${deplace(apres.net - avant.net)}.</p>`;
  } else if (remuneration.incidence === Incidence.PARTAGEE
      && remuneration.contributionEquilibre > 0) {
    lecture = `<p>${la} ${assiette.toLowerCase()} ${deplace(apres.brut - avant.brut)} : `
      + "c'est la moitié de ce que votre employeur cesse de verser"
      + (remuneration.departsAnticipes > 0
        ? ", hors ce qui payait des départs anticipés" : "")
      + `. ${versee} ; votre net ${deplace(apres.net - avant.net)}.</p>`;
  } else {
    lecture = `<p>${la} ${assiette.toLowerCase()} ne bouge pas : c'est `
      + `l'hypothèse, et ici c'est la seule disponible. ${versee} ; votre net `
      + `bouge donc de ${eurosSigne((apres.net - avant.net) / 12)}.</p>`;
  }

  const alerte = remuneration.buteSurLeSmic
    ? '<p class="note avertissement">'
      + g.icone("triangle-alert", "Avertissement")
      + "<span>À ce niveau de salaire, le calcul ci-dessus suppose un "
      + "salaire brut <strong>inférieur au SMIC</strong>, ce que la loi "
      + "interdit. Dans la réalité, c'est le coût du travail qui monterait, "
      + "et non le salaire qui baisserait : l'emploi coûterait plus cher à "
      + "l'employeur, pour un net inchangé.</span></p>"
    : "";

  return g.depliant("Votre fiche de paie, ligne à ligne", `
${grille}
${lecture}
${alerte}
${salaireNetEpargne(reference.epargneAVotreNom / 12, remuneration,
    comparaison.parametres, saisie)}
${salaireNetMethode(comparaison, remuneration, paquet)}`);
}

/**
 * Les cinq points capitalisés : prélevés sur le net, mais acquis à l'assuré.
 *
 * Les compter dans le gain serait faux — ils ne tombent pas sur le compte en
 * banque. Les taire le serait aussi : contrairement à une cotisation, ce que ce
 * prélèvement achète reste au nom de l'assuré et se transmet.
 */
function salaireNetEpargne(epargne, remuneration, parametres, saisie) {
  if (epargne <= 0) {
    return "";
  }
  const taux = g.pourcentage(parametres.taux_capitalisation_obligatoire, false, 0);
  const volontaire = g.pourcentage(
    tauxCapitalisationVolontaireApplique(parametres), false, 0,
  );
  const repartition = g.pourcentage(parametres.taux_cotisation_liberal, false, 0);
  // Ce que sont les points rendus, et ce qu'ils font à la rente et au net, le
  // haut de la section l'a dit, et le partage le redit en gras : ils ne sont
  // pas prélevés. Ne reste ici que ce qu'ils ajoutent au compte.
  // Ils viennent après ce que font les cinq points imposés, à qui « sans eux »
  // renvoie.
  const ajout = remuneration.verseLeVolontaire
    ? ` Placés sur le même compte, les ${volontaire} <strong>volontaires</strong> `
      + "y ajoutent "
      + `${g.eurosCentimes(remuneration.epargneVolontaireMensuelle)} `
      + `par mois et ${g.euros(remuneration.epargneVolontaireCumulee)} `
      + "d'ici votre départ."
    : "";
  return `<p class="note resume"><strong>${g.eurosCentimes(epargne)} par mois `
    + "de ce prélèvement est de l'épargne à votre nom.</strong> Le système 4 "
    + `prélève ${taux} par-dessus les ${repartition} de répartition, et ces `
    + "cinq points ne partent pas : ils alimentent un compte qui reste le "
    + "vôtre, transmissible à vos héritiers tant qu'il n'est pas liquidé — "
    + `${g.euros(remuneration.epargneCumulee)} d'ici votre départ, en euros `
    + `de ${saisie.euros}. `
    + (remuneration.afficheCoutDuTravail
      ? "Sans eux, le salaire net monterait à tous les niveaux de salaire ; "
        + "avec eux, il baisse au voisinage du SMIC."
      : "Sans eux, le chiffre du haut remonterait de la part que vous en "
        + "supportez : ce que vous perdez en net, vous le retrouvez sur ce "
        + "compte.")
    + `${ajout}</p>`;
}

/**
 * Ce qu'il faut savoir pour discuter le chiffre plutôt que le croire.
 *
 * Le premier paragraphe est celui qui change d'un profil à l'autre, et c'est le
 * plus important : il dit ce que le modèle tient FIXE, et pourquoi il n'a pas
 * le choix quand l'employeur verse un taux d'équilibre.
 */
function salaireNetMethode(comparaison, remuneration, paquet) {
  const parametres = comparaison.parametres;
  const part = parametres.part_salariale_taux_unique;
  const assiette = echapper(remuneration.libelleAssiette.toLowerCase());
  return `
<h3>Comment ce chiffre est calculé, et ce qu'il suppose</h3>
${salaireNetIncidence(remuneration, assiette, parametres)}
${salaireNetPartage(remuneration, parametres, part)}
${salaireNetAllegement(remuneration, paquet)}
${salaireNetPerimetre(remuneration)}
<p class="discret">Taux hors retraite : millésime ${remuneration.millesimeBareme},
appliqué tel quel aux années à venir — le modèle ne prévoit pas la prochaine loi
de financement. Fiabilité : ${g.fiabiliteEnClair(nomFiabilite(remuneration.fiabilite))}. Les taux de
retraite, eux, sont ceux des fiches de régime : la fiche de paie prélève
exactement ce que le compte notionnel encaisse.</p>`;
}

/** Ce que le modèle tient fixe — et, pour le public, pourquoi il le doit. */
function salaireNetIncidence(remuneration, assiette, parametres) {
  if (remuneration.afficheCoutDuTravail) {
    return `<p><strong>Le coût du travail est tenu fixe.</strong> C'est ce que votre
employeur a budgété pour votre poste, et aucune réforme des retraites ne le
change. Ce qu'il ne verse plus en cotisations, il le verse en salaire : le brut
monte, et le net avec lui. C'est ce que veut dire « réduire l'écart entre le net
et le brut », et c'est l'hypothèse la plus favorable à une baisse de cotisation
— une cotisation patronale est du salaire différé, mais rien n'oblige un
employeur à le rendre du jour au lendemain.</p>`;
  }
  if (remuneration.profil === "independant") {
    return `<p><strong>Votre ${assiette} est tenu fixe, et il n'y a pas de coût du
travail à afficher</strong> : vous n'avez pas d'employeur, et votre cotisation
est intégralement personnelle. Ce qu'une baisse de taux vous rend vous revient
donc en entier, sans qu'il faille supposer qui que ce soit pour le répercuter —
c'est le seul des quatre profils où l'incidence n'est pas une hypothèse.
L'assiette retenue est l'assiette sociale unique : votre revenu professionnel
après l'abattement de 26 %, qui sert depuis 2025 aux cotisations comme à la
CSG.</p>`;
  }
  // CE PARAGRAPHE A DIT « VOTRE TRAITEMENT EST TENU FIXE » jusqu'au 13 octobre
  // 2026, et « seule la part que vous supportez bouge » : c'était vrai avant le
  // partage du 20 septembre, qui en fait remonter la moitié, et le tableau
  // juste au-dessus le montrait. Le jaune budgétaire « Pensions » du PLF 2027
  // chiffre ce que la fiche ne montre pas : ses figures A et A bis, que
  // `test_remuneration.py` refait au point près.

  // Sans série qui dise ce que verse son employeur — un marin, un artiste de
  // l'Opéra —, la fiche retombe sur la rémunération fixe (`brut_partage`).
  const rendue = remuneration.contributionEquilibre > 0
    ? `Le site vous en rend donc la moitié, l'autre payant cette dette ; c'est la
page <a href="${g.lien("/cout")}">Coût</a> qui traite du reste.`
    : `Faute d'une série qui dise ce que verse le vôtre, le site tient ici votre
${assiette} fixe ; c'est la page <a href="${g.lien("/cout")}">Coût</a> qui
traite du reste.`;
  // Le jaune ne parle que des agents de l'État : ceux dont le taux paie des
  // départs anticipés, que seule la décomposition de l'État porte.
  const jaune = remuneration.departsAnticipes > 0 ? `
<p>Ce que votre fiche ne montre pas, le jaune budgétaire « Pensions » annexé au
projet de loi de finances pour 2027 l'a chiffré, primes comprises, pour une
rémunération brute de 3 274 € par mois dont 24,6 % de primes :
<strong>la retraite y prend 40 % de la rémunération totale d'un fonctionnaire
civil</strong> — 35 points versés par l'État, 5 retenus sur la fiche — et 50 %
de celle d'un militaire, dont 4 retenus. Le modèle retrouve ces chiffres au
point près, au taux de l'État de 2025 ; à celui de 2026, la part du civil passe
à 41 %. Le même document tient ces taux pour « peu comparables » à ceux du
privé.</p>` : "";
  // LE TAUX DE L'AGENT, quand une série le dit : 82,28 % du traitement d'un
  // civil de l'État en 2026, 126,07 % de la solde d'un militaire, 37,65 % pour
  // la CNRACL. La phrase donnait les deux premiers à tous, et « soixante-dix
  // points » à l'agent territorial dont l'employeur en libère vingt et un.
  const taux = remuneration.contributionEquilibre;
  const employeur = (parametres.taux_cotisation_liberal
    + parametres.taux_capitalisation_obligatoire)
    * (1 - parametres.part_salariale_taux_unique);
  const equilibre = taux > 0
    ? `${g.pourcentage(taux, false, 2)} de votre traitement indiciaire en `
      + `${remuneration.reference.annee}`
    : "82,28 % du traitement pour l'État en 2026, 126,07 % de la solde de ses "
      + "militaires";
  const hausse = taux > employeur
    ? `une augmentation de ${g.nombre((taux - employeur) * 100, 0)} points de `
      + "traitement"
    : "une augmentation de salaire";
  return `<p><strong>Le site n'affiche pas de coût du travail pour votre
statut.</strong> Ce n'est pas un oubli, c'est un refus. Ce que verse votre
employeur n'est pas le prix de votre travail mais un <strong>taux
d'équilibre</strong> — ${equilibre} —, fixé pour que le régime tombe juste,
c'est-à-dire pour payer les pensions d'aujourd'hui, et non parce que vous
acquerriez autant de droits nouveaux. Vous rendre en salaire tout ce qu'il
cesserait de verser afficherait ${hausse} qui n'existe pas : cette contribution
finance une dette de pensions qui, elle, reste à payer. ${rendue}</p>${jaune}
<p>Le chiffre ci-dessus n'est donc pas comparable, terme à terme, au gain d'un
salarié du privé, dont le site fait remonter toute la part patronale dans le
brut.</p>`;
}

/** Le partage des 18 %, et ce qu'il pèse — ou ne pèse pas, sans employeur. */
function salaireNetPartage(remuneration, parametres, part) {
  const repartition = g.pourcentage(parametres.taux_cotisation_liberal, false, 0);
  const capitalise = g.pourcentage(
    parametres.taux_capitalisation_obligatoire, false, 0,
  );
  const volontaire = g.pourcentage(
    tauxCapitalisationVolontaireApplique(parametres), false, 0,
  );
  // Les cinq points volontaires échappent au partage : personne ne cofinance
  // une épargne que l'assuré décide seul. Ils ne sont donc pas sur la fiche —
  // le net affiché est le net plein — et, placés, ils pèsent leur montant
  // entier là où les points imposés n'en coûtent que la moitié.
  const horsPartage = (remuneration.verseLeVolontaire
    && remuneration.profil !== "independant")
    ? `
<p><strong>Les ${volontaire} volontaires, eux, ne sont sur la fiche de paie de
personne.</strong> Aucun employeur ne cofinance une épargne que son salarié
décide seul : le site les compte comme un placement pris sur votre net, porté
en entier par vous, et ni le coût du travail, ni le brut, ni le net ne bougent
quand vous le faites. C'est pourquoi, si vous les placez, ils pèsent leur
montant entier, quand les ${capitalise} imposés ne vous en coûtent que la
moitié.</p>` : "";
  if (remuneration.profil === "independant") {
    return `<p><strong>Les ${repartition} et les ${capitalise} capitalisés sont à votre
charge en entier.</strong> La proposition les annonce « salariale et patronale
additionnées » ; vous êtes les deux à la fois, comme vous l'êtes déjà des
vingt-six points que vous versez aujourd'hui. Vous prêter un employeur pour la
moitié de la charge fabriquerait un gain qui n'existe pas. Les ${volontaire}
volontaires, eux, ne sont pas sur la fiche : c'est un placement pris sur votre
revenu net, à votre charge en entier, et pour une autre raison — personne ne
cofinance une épargne qu'on décide seul. Votre profil est le seul où les trois
taux pèsent de la même façon.</p>`;
  }
  const total = parametres.taux_cotisation_liberal
    + parametres.taux_capitalisation_obligatoire;
  const votrePart = g.pourcentage(total * part, false, 2);
  const partEmployeur = g.pourcentage(total * (1 - part), false, 2);
  if (!remuneration.afficheCoutDuTravail) {
    return `<p><strong>Votre part des ${repartition} et des ${capitalise} capitalisés
est de ${votrePart} au total</strong>, contre ${partEmployeur} pour votre
employeur. La proposition dit « salariale et patronale additionnées » sans dire
qui porte quoi ; le choix est de laisser la part patronale où elle est
aujourd'hui et de faire porter toute la baisse par la vôtre. C'est ce partage
qui commande le chiffre ci-dessus, puisque seule votre part y figure.</p>${horsPartage}`;
  }
  return `<p><strong>Sur les ${repartition} et les ${capitalise} capitalisés, vous
portez ${votrePart} et votre employeur ${partEmployeur}.</strong> La proposition
dit « salariale et patronale additionnées » sans dire qui porte quoi, et le
choix n'est pas neutre : la CSG est assise sur le brut, et l'allègement sur les
bas salaires ne porte que sur la part patronale. Celui-ci laisse à votre
employeur les 16,67 points qu'il verse aujourd'hui et ramène votre retenue de
11,31 à 6,33. Deux raisons, et la première est la plus importante : la baisse
arrive <strong>tout de suite</strong>, sans qu'il faille attendre qu'un
employeur rende son économie ; et elle ne fuit pas, parce que votre brut ne
bouge pas et que ni la CSG ni les autres cotisations ne grossissent avec lui.
Le partage inverse ferait monter votre brut de près de 3 %, donc aussi ce qui
est porté à votre compte, mais des années plus tard et amputé du quart.</p>${horsPartage}`;
}

/**
 * L'allègement sur les bas salaires — quand il s'applique, et sinon pourquoi.
 * Outre-mer, l'employeur de la Lodeom ne reçoit pas la réduction générale, mais
 * une exonération (L. 752-3-2), dont le paquet dit le barème.
 */
function salaireNetAllegement(remuneration, paquet) {
  const code = remuneration.reference.droitEnVigueur.lodeom;
  if (remuneration.afficheCoutDuTravail && code) {
    const lodeom = lodeomDuPaquet(paquet);
    const bareme = lodeom.baremes[code];
    return `<p><strong>L'allègement sur les bas salaires est calculé, pas ignoré.</strong>
Outre-mer, votre employeur reçoit à sa place l'exonération Lodeom, au
${echapper(bareme.libelle)} : elle efface la totalité des cotisations patronales
qu'elle vise jusqu'à ${seuilsDeLaLodeom(bareme)}. Son coefficient maximal,
${g.pourcentage(lodeom.coefficient_maximal, false, 2)}, est exactement leur somme
au niveau du SMIC (article L. 752-3-2 du code de la sécurité sociale) ; le modèle
refait donc l'addition sous la proposition au lieu de garder le chiffre
d'aujourd'hui. Conséquence, et elle va à contre-courant : <strong>au SMIC, baisser
la cotisation retraite de l'employeur ne rend rien</strong>, puisqu'il n'en
versait déjà plus.</p>`;
  }
  if (remuneration.afficheCoutDuTravail) {
    return `<p><strong>L'allègement sur les bas salaires est calculé, pas ignoré.</strong>
Depuis 2026, il efface au niveau du SMIC la totalité des cotisations patronales
qu'il vise — son coefficient, 40,21 %, est exactement leur somme — et s'éteint à
trois SMIC. Conséquence, et elle va à contre-courant : <strong>au SMIC, baisser
la cotisation retraite de l'employeur ne rend rien</strong>, puisqu'il n'en
versait déjà plus. La loi fixe ce coefficient « dans la limite de la somme des
taux » du périmètre ; le modèle refait donc l'addition sous la proposition au
lieu de garder le chiffre d'aujourd'hui.</p>`;
  }
  return `<p><strong>L'allègement sur les bas salaires ne joue pas ici.</strong> La
réduction générale de l'article L. 241-13 n'efface que des cotisations
patronales du régime général ; elle ne s'applique ni à la retenue d'un
fonctionnaire, ni aux cotisations personnelles d'un indépendant. C'est pourtant
elle qui commande le résultat d'un salarié du privé, chez qui elle rend nul, au
voisinage du SMIC, le gain d'une baisse de cotisation patronale — une raison de
plus de ne pas comparer les deux chiffres sans précaution.</p>`;
}

/** Ce que la fiche ne porte pas, et qui n'est pas le même selon le profil. */
function salaireNetPerimetre(remuneration) {
  if (remuneration.profil === "independant") {
    return `<p><strong>Ce que la fiche ne porte pas</strong> : la contribution à la
formation professionnelle, qui est un forfait de 0,25 % du plafond et non un
taux, et l'assiette minimale que la loi impose aux très bas revenus — le net
affiché en bas de barème est donc un plafond. Vos cotisations de retraite sont
celles des fiches de régime, qui alignent l'artisan et le commerçant sur le
régime général : c'est la convention du modèle entier, et elle vaut ici comme
pour la pension.</p>`;
  }
  if (!remuneration.afficheCoutDuTravail) {
    // Depuis le 10 octobre 2026, la fiche d'un agent public porte la RAFP et
    // l'indemnité compensatrice de la CSG ; un marin ou un artiste de l'Opéra
    // n'a ni l'une ni l'autre.
    const rafp = remuneration.reference.droitEnVigueur.lignes
      .some((ligne) => ligne.code === "rafp");
    const indemnite = remuneration.indemniteCsgMensuelle;
    const additionnelle = rafp
      ? ` La retraite, c'est la retenue pour pension, sur le traitement, et la
retraite additionnelle de la fonction publique (RAFP), 5 % de vos primes et
autant pour votre employeur, dans la limite de 20 % du traitement ; une réforme
de la répartition ne l'atteint pas, et le système 4 la prélève aussi.`
      : "";
    const compensation = indemnite > 0
      ? ` La hausse de la CSG de 2018 vous est compensée par une indemnité,
${g.eurosCentimes(indemnite)} par mois cette année, comprise dans la première
ligne : la retenue pour pension ne la prend pas, la RAFP si. La proposition ne la
supprime pas, et son taux unique la prélève comme le reste de votre
rémunération.`
      : "";
    return `<p><strong>Ce que la fiche ne porte pas</strong> : aucun prélèvement
salarial hors de la retraite, de la CSG et de la CRDS, et c'est un résultat : la
cotisation maladie salariale a disparu en 2018 comme dans le privé, un titulaire
n'est pas assuré contre le chômage, et la contribution exceptionnelle de
solidarité de 1 % a été supprimée la même année.${additionnelle}${compensation}</p>`;
  }
  // La complémentaire santé du privé (L. 911-7), que la fiche porte depuis le
  // 21 novembre 2026 ; un contractuel public n'en a pas sur sa fiche.
  const prive = remuneration.profil === "salarie_prive";
  const sante = prive
    ? ` La mutuelle d'entreprise, obligatoire depuis 2016, y est : 20 € par mois
pour le salarié et autant pour l'employeur, comme le simulateur de l'Urssaf, ou
le montant que vous dites.`
    : "";
  return `<p><strong>Ce que la fiche ne porte pas</strong> : la taxe
d'apprentissage, la formation professionnelle, la participation à la
construction, le versement mobilité, le forfait social, ${prive
    ? "la prévoyance au-delà de celle des cadres"
    : "la prévoyance et la mutuelle d'entreprise"}. Aucune ne bouge d'un système à
l'autre, et plusieurs dépendent de la commune ou de la taille de l'entreprise.
Le coût du travail affiché est donc un plancher. L'employeur type est une
entreprise de cinquante salariés et plus.${sante}</p>`;
}

/**
 * Qui verse la cotisation : l'assuré, son employeur, dans quelle proportion.
 *
 * C'est la mesure directe de ce qui sépare les scénarios 2 et 3 des scénarios 4
 * et 5. Le bloc ne s'affiche pas pour un non-salarié, qui n'a pas d'employeur.
 */
function contributionEmployeur(comparaison) {
  const employeur = comparaison.contributionEmployeur;
  if (!(employeur.a_un_employeur || employeur.concerne_un_regime_public)) {
    return "";
  }

  const partage = employeur.a_un_employeur
    ? g.tableau(
      ["Part", "Ce qu'elle recouvre", "Montant"],
      [
        ["Part salariale", "ce que l'assuré supporte — système 2",
          g.euros(employeur.agent)],
        ["Part patronale", "ce que verse l'employeur", g.euros(employeur.employeur)],
        ["Total", "système 3", g.euros(employeur.total)],
      ],
      ["", "", "nombre"],
      "Cotisations versées sur toute la carrière, en euros courants cumulés",
      true,
    ) + `<p>L'employeur verse ici <strong>${g.pourcentage(employeur.part)}`
      + "</strong> du total.</p>"
    : "";

  // La part patronale d'un agent public n'est dans aucune fiche : elle vient
  // d'une série à part, qui ne couvre pas tous les régimes ni toutes les
  // années. Le dire est le prix de s'en servir.
  let public_ = "";
  if (employeur.concerne_un_regime_public) {
    const origines = Object.entries(employeur.annees_par_origine)
      .sort((a, b) => (a[0] < b[0] ? -1 : 1))
      .map(([origine, nombre]) => `<li>${
        echapper(NATURES_PART_EMPLOYEUR[origine] ?? origine)
      } — ${nombre} année${nombre > 1 ? "s" : ""}</li>`)
      .join("");
    public_ = `
<p>Les fiches de la fonction publique et des régimes spéciaux ne portent que la
<strong>retenue de l'agent</strong>. La part de l'employeur vient d'une série à
part — reconstituée par les documents budgétaires de 1995 à 2005, appelée par
décret depuis 2006 pour l'État, versée à une caisse depuis 1948 pour la fonction
publique territoriale et hospitalière. Origine, année par année :</p>
<ul class="serree">${origines}</ul>`;
    if ("retraite_seule" in employeur.annees_par_origine) {
      public_ += `
<p class="discret">Pour un agent de l'État, le compte ne reçoit pas tout ce que
l'employeur verse. Un taux de 82,28 % — 126,07 % pour un militaire — ne
signifie pas qu'un fonctionnaire acquiert 82 % de son traitement en droits
nouveaux : il est fixé pour que le
compte d'affectation spéciale « Pensions » soit à l'équilibre, donc pour payer
les pensions d'aujourd'hui, et il paie aussi l'invalidité, les majorations pour
enfants, les départs anticipés et un déséquilibre démographique. Rien de cela
n'est un droit acquis en cotisant : le compte n'en reçoit que la part que la
Cour des comptes rattache à la retraite de l'agent lui-même. Elle ne l'a
mesurée que pour une année ; les autres en reçoivent la même proportion.</p>`;
    } else {
      public_ += `
<p class="discret">Et c'est la limite de ces deux scénarios pour un agent
public. Un taux de 82,28 % — 126,07 % pour un militaire — ne signifie pas qu'un
fonctionnaire acquiert 82 % de son traitement en droits nouveaux : il est fixé pour que le compte
d'affectation spéciale « Pensions » soit à l'équilibre, donc pour payer les
pensions d'aujourd'hui. Le porter au compte répond à une question précise —
« et si tout ce qui a été consacré aux pensions avait été porté au compte des
actifs ? » — et à elle seule.</p>`;
    }
  }

  return g.depliant("Qui verse la cotisation", `
<p>Une cotisation retraite a deux parts : ce que l'assuré supporte, et ce que
son employeur verse.${g.bulle(
    "Ce que les scénarios portent au compte",
    "Le système 2 ne porte au compte que la première ; le système 3 "
    + "y ajoute la seconde, et ne change rien d'autre.",
  )}</p>
${partage}${public_}`);
}

/** Sépare l'effet de la règle d'indexation de celui des comptes notionnels. */
// Les couples du tableau de la proposition, en euros mensuels : deux pensions,
// ou une seule pour une personne seule. La page les recalcule avec la règle que
// le scénario applique, plutôt que de les recopier.
const EXEMPLES_GARANTIE = [
  [[300.0, 300.0], "300 € et 300 €"],
  [[300.0, 1500.0], "300 € et 1 500 €"],
  [[900.0, 900.0], "900 € et 900 €"],
  [[300.0, 5000.0], "300 € et 5 000 €"],
  [[300.0], "personne seule, 300 €"],
];

/**
 * Le pilier capitalisé : ce qu'il reçoit, ce qu'il rend, ce qu'il lègue.
 *
 * C'est la seule ligne de tout le site où de l'argent est réellement placé. Le
 * bloc doit donc dire trois choses qu'aucune autre ne dit : où va l'argent, ce
 * qu'il coûte, et ce qu'il devient si l'assuré meurt avant d'avoir liquidé.
 * La dernière n'est pas un détail de présentation : c'est ce que la
 * capitalisation donne et que la répartition ne donne pas, et c'est aussi ce
 * qui explique qu'elle rapporte moins à rente égale.
 */
function pilierCapitalise(comparaison, saisie) {
  const liberal = comparaison.notionnel_liberal;
  const pilier = liberal.capitalisation;
  if (pilier === null || pilier === undefined) return "";

  const parametres = comparaison.parametres;
  const taux = g.pourcentage(pilier.taux_cotisation, false, 0);
  const tauxImpose = g.pourcentage(pilier.taux_cotisation_obligatoire, false, 0);
  const tauxVolontaire = g.pourcentage(
    pilier.taux_cotisation_volontaire, false, 0,
  );
  const avecVolontaire = pilier.taux_cotisation_volontaire > 0;
  // L'année du départ DE LA PROPOSITION : le pilier est le sien, et son âge
  // légal peut l'avoir reportée après celle des autres systèmes.
  const depart = comparaison.carriereDe("notionnel_liberal").anneeLiquidation;
  // Ce qui est imposé, puis ce qui est libre : « 10 % placés » additionnait
  // une cotisation obligatoire et une épargne que personne n'impose.
  const titre = `Le pilier capitalisé : ${tauxImpose} obligatoires dès `
    + `${parametres.annee_bascule}`
    + (avecVolontaire ? `, et ${tauxVolontaire} de plus si vous le voulez` : "");

  if (!pilier.actif) {
    if (depart < parametres.annee_bascule) {
      return g.depliant(titre, `
<p>Cette carrière ne cotise pas au pilier : elle s'achève en ${depart}, et la
cotisation capitalisée n'est due qu'à compter de
${parametres.annee_bascule}. La proposition ne demande rien au
passé — ni ce taux, ni un autre —, et qui a liquidé avant la bascule reçoit
donc, du système 4, la seule pension de répartition.</p>`);
    }
    // La carrière court au-delà de la bascule sans revenu d'activité : le
    // pilier ne prélève que sur ce que l'on gagne.
    return g.depliant(titre, `
<p>Cette carrière ne verse rien au pilier : de ${parametres.annee_bascule} à son
départ, elle ne perçoit aucun revenu d'activité, et le pilier ne prélève que
sur ce que l'on gagne. Une période sans emploi n'y verse rien, fût-elle
indemnisée : l'Unédic paie des cotisations de retraite complémentaire, que le
compte notionnel porte, et non une épargne au nom de l'assuré.</p>`);
  }

  const premiere = pilier.annees[0];
  const derniere = pilier.annees[pilier.annees.length - 1];

  // Les frais sont des paramètres, et ils bougent : chaque ligne de la
  // cascade dit le tarif de la première année et celui de la dernière, tels
  // que le pilier les a effectivement subis. Changer le barème change la page.
  const fourchette = (debut, fin) => (
    Math.abs(debut - fin) < 5e-7
      ? g.pourcentage(debut, false, 2)
      : `de ${g.pourcentage(debut, false, 2)} à ${g.pourcentage(fin, false, 2)}`
  );
  const renteBrute = pilier.capital / pilier.conversion.diviseur;
  const renteApresReserve = renteBrute * pilier.facteur_encours_rente;

  // Ce que devient un euro versé : la cascade complète, du prélèvement à la
  // rente. Chaque ligne est une opération, et la suivante part du résultat de
  // la précédente — c'est la seule façon de rendre un capital vérifiable.
  const cascade = g.tableau(
    ["", "Ce qui se passe", `Montant, en euros de ${depart}`],
    [
      [`a) Cotisation de ${taux}`,
        (avecVolontaire
          ? `${tauxImpose} imposés et ${tauxVolontaire} volontaires, ` : "")
        + "prélevés sur la même assiette que la cotisation notionnelle, de "
        + `${premiere.annee} à ${derniere.annee}, EN PLUS d'elle`,
        g.euros(pilier.versements)],
      ["b) − frais sur versement",
        `${fourchette(premiere.taux_frais_versement, derniere.taux_frais_versement)} `
        + `de chaque versement, de ${premiere.annee} à ${derniere.annee}`,
        `− ${g.euros(pilier.frais_versement)}`],
      ["c) + intérêts",
        "placés sur des titres sans risque, à des maturités qui raccourcissent "
        + "à l'approche du départ",
        `+ ${g.euros(pilier.interets)}`],
      ["d) − frais de gestion",
        `${fourchette(premiere.taux_frais_gestion, derniere.taux_frais_gestion)} `
        + "par an sur l'encours, chaque versement gardant le tarif de son année",
        `− ${g.euros(pilier.frais_gestion)}`],
      ["e) = capital au départ",
        "ce que vaut le compte le jour de la liquidation",
        g.euros(pilier.capital)],
      ["f) ÷ coefficient de conversion",
        `${g.nombre(pilier.conversion.diviseur, DECIMALES_DIVISEUR)}, la même `
        + "table de mortalité que la pension notionnelle",
        `${g.euros(renteBrute)} par an`],
      ["g) − frais sur la réserve de rente",
        `${g.pourcentage(pilier.frais_encours_rente, false, 2)} par an `
        + "sur la réserve qui porte la rente, au tarif de l'année du départ",
        `− ${g.euros(renteBrute - renteApresReserve)} par an`],
      ["h) − frais sur arrérages",
        `${g.pourcentage(pilier.frais_arrerages, false, 2)} `
        + "de chaque versement de rente, au tarif de l'année du départ",
        `− ${g.euros(renteApresReserve - pilier.rente_annuelle)} par an`],
      ["i) = rente servie", "à vie, et qui s'éteint avec le rentier",
        `${g.eurosCentimes(pilier.rente_annuelle)} par an`],
    ],
    ["", "texte", "nombre"],
    "D'un euro cotisé à un euro de rente",
    true,
  );

  // L'échelle de maturités, telle qu'elle a effectivement servi : le premier
  // versement et le dernier. Deux lignes suffisent à montrer le glissement.
  const placements = (annee) => {
    if (annee.placements.length === 0) {
      return "gardé disponible : le départ a lieu dans l'année";
    }
    return annee.placements.map(([maturite, part]) => `${g.pourcentage(part / annee.versement_net)} à `
      + `${maturite} an${maturite > 1 ? "s" : ""}`).join(", ");
  };

  const echelle = g.tableau(
    ["Versement", "Années avant le départ", "Placé"],
    [
      [String(premiere.annee), `${premiere.horizon}`, placements(premiere)],
      [String(derniere.annee), `${derniere.horizon}`, placements(derniere)],
    ],
    ["", "nombre", "texte"],
    "Où va un versement, au début et à la fin de la carrière",
    true,
  );

  const transmission = `
<p><strong>Ce qui se transmet, et ce qui ne se transmet pas.</strong> Tant que
le compte n'est pas liquidé, il est un capital, et un décès le fait passer aux
héritiers : l'encours de l'année, tel que le relevé le porterait ce jour-là. À
la veille du départ, il vaudrait ${g.euros(pilier.capital)}, le capital entier de
la ligne e) ; plus tôt dans la carrière, il vaudrait moins. Vu de
${pilier.annee_ouverture}, l'année où le pilier s'ouvre, la probabilité de mourir
avant d'avoir liquidé est de
${g.pourcentage(pilier.probabilite_deces_avant_liquidation)}, et l'espérance de
ce qui serait alors transmis de
${g.euros(pilier.esperance_capital_transmis)}. Après la liquidation, en revanche,
la rente est viagère : elle s'éteint avec le rentier, et rien n'est transmis.
C'est le prix de son montant, une rente qui se transmettrait étant plus
faible.</p>
<p>Le compte notionnel, lui, ne transmet rien à aucun moment : il n'est pas un
capital, il est un droit. C'est la différence de nature entre les deux lignes
du système 4, et elle ne se lit pas sur les montants.</p>`;

  // Une carrière qui s'arrête l'année même de la bascule n'a pas eu d'année
  // pour rapporter : parler de rendement n'aurait pas de sens, et le taux
  // affiché serait un artefact.
  const rendement = pilier.interets > 0 ? `
<p><strong>Ce que le pilier rapporte, frais compris :</strong>
${g.pourcentage(pilier.taux_rendement_annuel, false, 2)} par an. C'est le
taux qui, appliqué aux versements aux mêmes dates, donnerait le même capital.
Les frais coûtent ${g.euros(pilier.cout_des_frais)}, davantage que les
${g.euros(pilier.frais_preleves)} prélevés, parce que ce qui est prélevé ne
produit plus d'intérêts.</p>` : `
<p><strong>Ce pilier n'a pas eu d'année pour rapporter :</strong> le seul
versement tombe l'année du départ, et il est porté tel quel. Seuls les
${g.euros(pilier.frais_preleves)} de frais sur versement le grèvent.</p>`;

  // Ce que servent les cinq points volontaires, nommé à part : le pilier est
  // exactement proportionnel à son taux, si bien que la moitié volontaire rend
  // la moitié de la rente. Le lecteur doit pouvoir retrancher cette ligne, qui
  // est la seule de la page que personne ne lui impose ; la carte du système 4
  // et la fiche de paie disent déjà ce qu'il garde s'il ne la verse pas.
  const partageVolontaire = avecVolontaire ? `
<p><strong>Sur cette rente, ${g.eurosCentimes(pilier.rente_volontaire)} par an
viennent des ${tauxVolontaire} que vous versez librement</strong>, et
${g.eurosCentimes(pilier.rente_obligatoire)} des ${tauxImpose} que la
proposition impose. Le compte ne les distingue nulle part ailleurs : même
assiette, même placement, mêmes frais, même table — la rente se partage donc
dans le rapport exact des deux taux.</p>` : "";

  return g.depliant(titre, `
<p>À compter de ${parametres.annee_bascule}, ${taux} de la
rémunération sont prélevés <strong>en plus</strong> de la cotisation de
répartition, et placés. Ils ne passent pas par le compte notionnel : ils
constituent un capital, au nom du cotisant, dans un plan d'épargne retraite —
l'enveloppe qui existe déjà. Deux choses seulement l'en distinguent : ${tauxImpose}
sont obligatoires, et l'argent n'en sort qu'à la retraite, sous forme
de rente, ou au décès, par l'héritage.${g.bulle(
    "Pourquoi ce n'est pas la même chose qu'une pension",
    "Une pension de répartition est un droit sur les cotisations des actifs de "
    + "demain : elle ne dépend d'aucun marché, elle est revalorisée par une règle "
    + "collective, et elle ne se lègue pas. Une rente capitalisée sort d'un "
    + "capital réellement placé : elle dépend des taux du jour où l'argent a été "
    + "placé, elle supporte des frais, et le capital se transmet tant qu'il n'a "
    + "pas été converti en rente. Les deux sont additionnées sur la ligne du "
    + "système 4, jamais confondues.")}</p>
${cascade}
${partageVolontaire}
${rendement}
${echelle}
${transmission}
<p class="discret">Les taux employés sont ceux de la courbe des titres
souverains les mieux notés de la zone euro, relevée le
${echapper(dateEnClair(pilier.date_courbe))} et publiée par la Banque centrale
européenne ; les versements des années suivantes emploient les taux à terme
que cette même courbe implique. Les frais partent des moyennes 2025 du marché
des plans d'épargne retraite individuels, mesurées par l'Observatoire des
produits d'épargne financière, et baissent ensuite par paliers. La page <a href="${g.lien("/methode")}">Méthode
et sources</a> dit ce que ces choix supposent, et d'où ils viennent. Fiabilité de ce compartiment :
<span class="etiquette-fiabilite">${echapper(g.fiabiliteEnClair(nomFiabilite(pilier.fiabilite)))}</span>, le
barème de frais étant saisi, confronté au rapport à la main et non recontrôlé
automatiquement.</p>`);
}

/**
 * Ce que le système 4 change, et ce que l'impôt y paie.
 *
 * Deux choses, et le bloc les sépare. Le taux unique change ce que le compte
 * reçoit : il se lit dans le capital, contre celui du système 3. La garantie
 * vieillesse change ce qui est servi par-dessus : dégressive,
 * individualisée, financée par l'impôt — et c'est elle que le tableau détaille,
 * étape par étape, parce qu'elle est la seule ligne de toute la page qui ne
 * vienne pas d'une cotisation.
 */
function garantieVieillesse(comparaison, saisie) {
  const liberal = comparaison.notionnel_liberal;
  const garantie = liberal.garantie_vieillesse;
  if (garantie === null) return "";
  const parametres = comparaison.parametres;
  // La garantie est chiffrée en euros du départ DE LA PROPOSITION, que son
  // âge légal peut avoir reporté après celui des autres systèmes.
  const depart = comparaison.carriereDe("notionnel_liberal");
  const annee = depart.anneeLiquidation;
  const bascule = parametres.annee_bascule;
  const capital4 = comparaison.notionnel_retroactif_employeur.capital_notionnel;
  const taux = g.pourcentage(parametres.taux_cotisation_liberal, false, 0);
  // Les années cotisées à 18 % : celles de la bascule au départ. Avant, le
  // compte est celui du système 3, et le capital ne s'en écarte pas.
  const annees18 = liberal.compte.cotisations
    .filter((c) => c.annee >= bascule && !c.nulle)
    .map((c) => c.annee);
  // Deux départs, donc deux unités : chaque capital est dit dans les euros de
  // SON année quand l'âge légal de la proposition reporte le sien.
  const tauxUnique = annees18.length && comparaison.departReporte
    ? `Ici, les années ${annees18[0]} à ${annees18[annees18.length - 1]} sont cotisées à `
      + `${taux} ; celles d'avant ${bascule} le sont aux taux réels, et le `
      + `capital vaut ${g.euros(liberal.capital_notionnel)} en euros de `
      + `${annee}, au départ de la proposition, contre `
      + `${g.euros(capital4)} en euros de `
      + `${comparaison.carriere.anneeLiquidation} pour le système 3, qui `
      + "part plus tôt."
    : annees18.length
    ? `Ici, les années ${annees18[0]} à ${annees18[annees18.length - 1]} sont cotisées à `
      + `${taux} ; celles d'avant ${bascule} le sont aux taux réels, et le `
      + `capital vaut ${g.euros(liberal.capital_notionnel)} contre `
      + `${g.euros(capital4)} pour le système 3.`
    : `Ici, la carrière s'achève avant ${bascule} : aucune année n'est `
      + `cotisée à ${taux}, et le compte est exactement celui du `
      + `système 3, ${g.euros(liberal.capital_notionnel)}.`;
  const baseMensuelle = parametres.garantie_vieillesse_mensuelle;
  const isolementMensuel = parametres.allocation_isolement_mensuelle;
  const seul = garantie.situation === "seul";
  const situation = seul ? "une personne seule" : "une personne en couple";

  const lignes = [
    ["a) Garantie de base",
      `${g.euros(baseMensuelle)} par mois en euros de `
      + `${parametres.annee_euros_garantie_vieillesse}, soit `
      + `×${g.nombre(garantie.coefficient_prix, DECIMALES_FACTEUR)} en ${annee}`,
      `${g.eurosCentimes(garantie.base_annuelle)} par an`],
    ["b) + allocation d'isolement",
      `${g.euros(isolementMensuel)} par mois pour une personne seule, `
      + (seul ? "servie ici" : "rien à deux"),
      `${g.eurosCentimes(garantie.isolement_annuel)} par an`],
    ["c) = plancher",
      `ce qu'${situation} doit percevoir au minimum`,
      `${g.eurosCentimes(garantie.plancher_annuel)} par an`],
    ["d) Pension contributive",
      `le compte notionnel du système 4 — taux réels avant ${bascule}, `
      + `${taux} pour tous ensuite — divisé par `
      + `${g.nombre(liberal.conversion.diviseur, DECIMALES_DIVISEUR)}`,
      `${g.eurosCentimes(garantie.pension_contributive)} par an`],
    ["e) + rente du pilier capitalisé",
      `les ${g.pourcentage(tauxCapitalisationApplique(parametres), false, 0)} `
      + "capitalisés, volontaires compris : la garantie compte les "
      + "ressources et non leur origine",
      `${g.eurosCentimes(garantie.rente_capitalisee)} par an`],
    ...(garantie.pensions_etrangeres > 0 ? [["e′) + pensions étrangères",
      "celles qu'un autre État vous sert à l'ouverture, servies à part : des "
      + "retraites obligatoires elles aussi, que l'ASPA compte de même",
      `${g.eurosCentimes(garantie.pensions_etrangeres)} par an`]] : []),
    ["f) = ressources examinées", garantie.pensions_etrangeres > 0 ? "d + e + e′" : "d + e",
      `${g.eurosCentimes(garantie.ressources)} par an`],
  ];
  if (!garantie.age_atteint) {
    // La rente du pilier ne suit ni l'un ni l'autre : elle est nominale.
    const rente = garantie.rente_capitalisee > 0
      ? "; la rente du pilier, nominale et constante, perd "
        + `${g.pourcentage(1.0 - garantie.erosion_rente)} sur les prix`
      : "";
    lignes.push([
      `f′) ressources en ${garantie.annee_ouverture}`,
      "la pension notionnelle est revalorisée sur la masse salariale, le "
      + "plancher sur les prix comme l'ASPA : l'écart entre les deux se réduit "
      + `de ${g.pourcentage(garantie.revalorisation_differee - 1.0)} d'ici l'ouverture${rente}`,
      `${g.eurosCentimes(garantie.ressources_a_l_ouverture)} par an`,
    ]);
  }
  const reference = garantie.age_atteint ? "f" : "f′";
  // La règle, dégressive : jusqu'au pivot p, la garantie comble tout l'écart
  // au plancher ; au-delà, chaque euro de ressources ne lui retire qu'une part.
  const forme = formeGarantie(parametres);
  const pivot = forme.part * garantie.plancher_annuel;
  const regle = (garantie.ressources_a_l_ouverture <= pivot
    ? `c − ${reference}, les ressources ne dépassant pas p`
    : `c − p − ${forme.tauxTexte} × (${reference} − p), au moins zéro`)
    + `, où p vaut ${forme.partTexte} de c ; dégressive, financée par l'impôt, `
    + "servie à partir de 65 ans";
  lignes.push(
    ["g) Garantie vieillesse",
      garantie.residence
        ? "nulle hors de France : comme l'ASPA qu'elle remplace, elle ne se sert "
          + "qu'à qui réside en France"
        : !garantie.condition_de_residence
          ? "nulle : comme l'ASPA qu'elle remplace, elle ne se sert qu'à qui "
            + "séjourne en France assez de mois par an"
          : regle
          + (garantie.age_atteint
            ? "" : ` — soit ici à compter de ${garantie.annee_ouverture}`),
      `${g.eurosCentimes(garantie.complement)} par an`],
    ["h) = pension du système 4",
      garantie.age_atteint
        ? "d + g dès le départ"
        : `d seul jusqu'à 65 ans, puis d + g à partir de ${garantie.annee_ouverture}`,
      `${g.eurosCentimes(liberal.pension_annuelle)} par an`],
  );

  let lecture;
  if (garantie.residence) {
    lecture = "<p>Ici, vous déclarez résider hors de France après votre départ : la "
      + "garantie, comme l'ASPA qu'elle remplace, ne s'y sert pas, et le système 4 "
      + "ne verse que votre compte notionnel, fait de vos seules cotisations "
      + "françaises.</p>";
  } else if (!garantie.condition_de_residence) {
    lecture = "<p>Ici, vous déclarez ne passer en France que "
      + `${comparaison.carriere.moisEnFrance} mois par an : la garantie, comme `
      + "l'ASPA qu'elle remplace, ne se sert qu'à qui y séjourne plus longtemps, "
      + "et le système 4 ne verse que votre compte notionnel.</p>";
  } else if (garantie.servie_a_la_liquidation) {
    lecture = "<p>Ici, la pension obligatoire de "
      + `${g.eurosCentimes(garantie.ressources / 12)} par mois `
      + `${forme.situe(garantie.ressources, garantie.plancher_annuel)} : `
      + `l'impôt en finance <strong>${g.eurosCentimes(garantie.complement / 12)} `
      + `par mois</strong>, soit ${g.pourcentage(garantie.complement / liberal.pension_annuelle)} `
      + "de ce que le système 4 verse.</p>";
  } else if (garantie.differee) {
    lecture = "<p>Ici, la liquidation a lieu à "
      + `${age(depart.age_liquidation || 0.0)}, avant les 65 ans `
      + `de l'allocation : rien n'est servi jusqu'en ${garantie.annee_ouverture}. `
      + "À partir de là, la pension obligatoire — "
      + `${g.eurosCentimes(garantie.ressources / 12)} par mois au départ, `
      + `${g.eurosCentimes(garantie.ressources_a_l_ouverture / 12)} à l'ouverture, `
      + "parce qu'elle suit la masse salariale quand le plancher suit les prix — "
      + `${forme.situe(garantie.ressources_a_l_ouverture, garantie.plancher_annuel)} : `
      + `l'impôt en finance <strong>${g.eurosCentimes(garantie.complement / 12)} par `
      + "mois</strong>."
      + (comparaison.aujourd_hui !== null ? ""
        : " Le montant affiché plus haut est celui du départ, sans la garantie.")
      + "</p>";
  } else {
    lecture = "<p>Ici, la pension obligatoire de "
      + `${g.eurosCentimes(garantie.ressources / 12)} par mois `
      + `${forme.situe(garantie.ressources_a_l_ouverture, garantie.plancher_annuel)} : `
      + "la garantie ne sert rien, et le système 4 est un compte notionnel "
      + "à taux unique, sans plus.</p>";
  }
  lecture += garantieDAujourdhui(comparaison);

  // Le tableau de la proposition, recalculé avec la règle du scénario — en
  // euros mensuels de l'année où la proposition fixe ses montants, sans l'âge :
  // il illustre le mécanisme, pas cette carrière.
  const plancherSeul = baseMensuelle + isolementMensuel;
  const exemples = EXEMPLES_GARANTIE.map(([pensions, libelle]) => {
    const plancher = pensions.length === 1 ? plancherSeul : baseMensuelle;
    const aides = pensions.map((pension) => forme.complement(plancher, pension));
    const detail = aides.length > 1 ? aides.map((aide) => g.euros(aide)).join(" + ") : "";
    return [
      libelle,
      g.euros(aides.reduce((somme, aide) => somme + aide, 0)),
      detail ? detail : "—",
    ];
  });

  // Ce que le système 4 change au système 3 : deux choses, et une troisième
  // tant que la proposition porte un âge légal.
  const ageLegal = parametres.age_legal_liberal ?? null;
  let ceQuiChange = "Il est le système 3 — même compte rétroactif, cotisation "
    + "salariale et patronale confondues, "
    + (ageLegal !== null ? "" : "mêmes âges, ")
    + "même indexation, même liquidation — à "
    + (ageLegal !== null ? "trois" : "deux")
    + ` différences près. La première : à compter de ${bascule}, un taux `
    + `unique de ${taux}, parts salariale et patronale additionnées, le même `
    + "pour tous les statuts, prélevé une fois sur la rémunération. Ce qui a "
    + `été cotisé avant ${bascule} reste porté au compte tel qu'il a été `
    + "prélevé, aux taux réels de chaque régime : sur ces années-là, le 4 est "
    + `le 3. ${tauxUnique}`
    + (ageLegal !== null ? " La deuxième" : " La seconde")
    + " : une garantie vieillesse qui remplace l'ASPA.";
  if (ageLegal !== null) {
    ceQuiChange += ` La troisième : un âge légal de départ de ${age(ageLegal)} à `
      + `compter de ${bascule} — qui serait parti plus tôt travaille `
      + "jusque-là"
      + (comparaison.departReporte ? ", et c'est votre cas." : ".");
  }

  return g.depliant(
    "Le système 4 : un taux pour tous, et une garantie payée par l'impôt",
    `
<p>En euros de ${annee}, l'année du
départ${comparaison.departReporte ? " sous la proposition" : ""}.${g.bulle(
    "Ce que le système 4 change au système 3",
    ceQuiChange,
  )}</p>
${g.tableau(
    ["Étape", "Ce qu'elle fait", "Résultat"],
    lignes,
    ["", "texte", "nombre"],
    `La garantie vieillesse du système 4, étape par étape, en euros de ${annee}`,
    true,
  )}
${lecture}
<p>À un foyer, en euros de ${parametres.annee_euros_garantie_vieillesse} et
par mois.${g.bulle(
    "Ce qui la sépare de l'ASPA",
    "Deux mots. Elle est <strong>individualisée</strong> : l'ASPA regarde les "
    + "ressources du foyer, et son plafond de couple n'est pas le double de "
    + "celui d'une personne seule ; la garantie compare chacun à son propre "
    + `plancher — ${g.euros(baseMensuelle)} par mois, plus `
    + `${g.euros(isolementMensuel)} d'allocation d'isolement pour qui vit seul `
    + "— sans jamais regarder la pension du conjoint. Et elle est "
    + `<strong>dégressive</strong> : jusqu'à ${forme.partTexte} du plancher, `
    + "elle comble tout l'écart ; au-delà, chaque euro de pension ne lui "
    + `retire que ${forme.tauxTexte}.`,
  )}</p>
${g.tableau(
    ["Pensions des deux personnes", "Aide totale du foyer", "Détail"],
    exemples,
    ["", "nombre", ""],
    "Ce que la garantie individualisée sert à un foyer, selon les deux pensions",
    true,
  )}
<p class="discret">Garantie calculée ici pour ${situation}.${g.bulle(
    "Comment la garantie est financée",
    "Par l'<strong>impôt</strong>, non par les cotisations : la page Coût la "
    + "sort du compte des cotisants et la compte à part. Elle garde de l'ASPA "
    + "son âge — 65 ans — et sa place, une ligne servie en dernier, après la "
    + "pension contributive. L'option « situation de foyer » du formulaire ne "
    + "change qu'une chose : l'allocation d'isolement.",
  )}</p>`,
  );
}


function decomposition(contexte, saisie, comparaison) {
  // Le défaut est lu sur DEFAUTS, non écrit en dur : ailleurs, l'utilisateur a
  // choisi lui-même sa ligne de comparaison.
  if (saisie.indexation !== DEFAUTS.indexation) {
    return "";
  }

  const loterie = loterieDeCohorte(contexte);
  const lignes = [];
  for (const [code, libelle] of INDEXATIONS) {
    let variante;
    try {
      variante = code === saisie.indexation
        ? comparaison
        : contexte.simuler(new Saisie({ ...saisie, indexation: code }));
    } catch (erreur) {
      if (fauteDeProgramme(erreur)) throw erreur;
      continue;
    }
    const mensuel = variante.enEurosConstants(
      variante.notionnel_retroactif.pension_annuelle,
    ) / 12;
    lignes.push([
      echapper(libelle),
      `×${g.nombre(variante.notionnel_retroactif.compte.rendement_cumule, 2)}`,
      g.eurosCentimes(mensuel),
      g.pourcentage(variante.variation("notionnel_retroactif"), true),
    ]);
  }

  return g.depliant("D'où vient l'écart", `
<p>La même carrière, le même calcul notionnel rétroactif, sous neuf règles de
revalorisation. La colonne « rendement » est le facteur par lequel les
cotisations ont été multipliées entre leur versement et la liquidation.${g.bulle(
    "Ce que chaque règle de revalorisation vaut",
    "La <strong>première ligne est celle que la simulation applique</strong> : "
    + "la croissance de la masse salariale, c'est-à-dire le rendement qu'un "
    + "système en répartition peut servir sans changer son taux de cotisation. "
    + "C'est la seule règle du tableau qui repose sur un argument théorique et "
    + "non sur un choix, et la plus généreuse — elle vaut salaire moyen + "
    + "emploi salarié, et l'emploi salarié a doublé depuis 1950. Son "
    + "incohérence, à garder en tête : elle crédite le compte du rendement que "
    + "le système ENTIER dégage, quand le système 2 n'y verse que la "
    + "part salariale ; c'est au système 3 qu'elle se compare sans "
    + "biais. La deuxième ligne n'est pas une hypothèse mais un relevé — le "
    + "coefficient que les arrêtés ont réellement appliqué, celui dont le "
    + "système 1 se sert : l'écart entre elle et le système actuel mesure "
    + "l'effet propre des comptes notionnels, et tout ce qui sépare les autres "
    + "lignes de celle-là mesure l'effet de la règle. Le triple lock inversé "
    + "compare deux taux nominaux à un taux réel : dès que l'inflation dépasse "
    + "la productivité — presque toute la période 1945-1985 — c'est la "
    + "productivité qui l'emporte, et la valeur réelle des comptes s'effondre.",
  )}</p>
${g.tableau(
    ["Règle d'indexation", "Rendement cumulé",
      `Pension mensuelle, en euros de ${saisie.euros}`,
      "Écart au système actuel"],
    lignes,
    ["", "nombre", "nombre", "nombre"],
    "Ce que la même carrière donne sous chaque règle d'indexation",
    true,
  )}
<p class="discret">Le <strong>lissage</strong>, dans les options, s'applique à
toutes ces lignes à la fois.${g.bulle(
    "Ce que le lissage vise",
    "Il applique une moyenne glissante au taux que la règle produit, quelle "
    + "qu'elle soit. Ce qu'il vise n'est pas le niveau mais la loterie de "
    + "cohorte : sur le PIB nominal brut, une cotisation de "
    + `${ANNEE_COTISATION_LOTERIE} vaut ${loterie.get("1|2019")} à une `
    + `liquidation de 2019 et ${loterie.get("1|2020")} en 2020 — attendre un an `
    + "fait perdre, parce que l'année traversée s'est mal passée. Lissée sur "
    + `cinq ans, la même cotisation vaut ${loterie.get("5|2019")} puis `
    + `${loterie.get("5|2020")}, et le recul disparaît. « PIB nominal » lissé `
    + "sur cinq ans, c'est la règle italienne ; le modèle en reprend le taux, "
    + "pas le reste du système italien.",
  )}</p>
`);
}

/**
 * Les trois comptes du tableau « régime par régime », dans l'ordre de ses
 * colonnes, après celle du système 1.
 */
const COMPTES_PAR_ORIGINE = [
  "notionnel_retroactif", "notionnel_retroactif_employeur", "notionnel_liberal",
];

/**
 * Les quatre systèmes, régime par régime, en euros de l'année du départ.
 *
 * Au système 1, la ligne d'un régime est la pension qu'il sert — un minimum,
 * une surcote parentale, des trimestres d'enfants y sont déjà, que le tableau
 * du système 1 isole ; la majoration pour enfants et le minimum vieillesse,
 * que le moteur compte à côté des lignes, ont chacun la leur. Dans un compte,
 * la ligne d'un régime est ce que valent les cotisations qu'il a encaissées :
 * leur part du capital (`capital_par_regime`), divisée par le coefficient de
 * conversion du compte. Ce qu'aucun régime n'encaisse — le régime unique
 * depuis la bascule — a sa ligne, et la garantie vieillesse la sienne.
 *
 * Chaque case est arrondie au centime, comme dans le tableau du système 1, et
 * l'étage de plusieurs régimes additionne les lignes affichées. Rend `""`
 * quand une colonne ne fait pas son total : la page n'écrit pas une somme
 * fausse.
 */
function parOrigine(contexte, comparaison) {
  const catalogue = contexte.simulateur().catalogue;
  const fiches = fichesDesRegimes(contexte);
  const actuel = comparaison.actuel;
  const parametres = comparaison.parametres;
  const colonnes = 1 + COMPTES_PAR_ORIGINE.length;
  const vide = () => new Array(colonnes).fill(null);
  const valeurs = new Map();
  const porter = (cle, colonne, montant) => {
    if (!valeurs.has(cle)) valeurs.set(cle, vide());
    valeurs.get(cle)[colonne] = (valeurs.get(cle)[colonne] ?? 0.0) + montant;
  };
  const provisionne = (code) => parametres.isoler_capitalisation
    && catalogue.obtenir(code).hors_repartition;

  for (const pension of actuel.pensions_par_regime) {
    if (!provisionne(pension.regime)) porter(pension.regime, 0, pension.montant);
  }
  const avantages = [];
  for (const avantage of actuel.avantages_appliques) {
    if (avantage.code === "majoration_enfants" || avantage.code === "minimum_vieillesse") {
      porter(avantage.code, 0, avantage.montant);
      avantages.push([avantage.code, echapper(avantage.libelle)]);
    }
  }
  // Le système 4, quand son départ est reporté, est en euros de SON départ :
  // ses montants sont ramenés à ceux des trois autres par les prix, comme le
  // haut de la page les ramène tous à l'année de référence.
  const ramener = (scenario) => comparaison.coefficientDe(scenario)
    / comparaison.coefficientDe(null);
  const totaux = [actuel.pension_annuelle];
  COMPTES_PAR_ORIGINE.forEach((scenario, rang) => {
    const resultat = comparaison[scenario];
    const facteur = ramener(scenario) / resultat.conversion.diviseur;
    for (const [code, capital] of Object.entries(resultat.compte.capital_par_regime)) {
      porter(code, rang + 1, capital * facteur);
    }
    totaux.push(resultat.pension_annuelle * ramener(scenario));
  });
  const liberal = comparaison.notionnel_liberal;
  const garantie = liberal.garantie_vieillesse;
  if (garantie && garantie.servie_a_la_liquidation) {
    porter("garantie_vieillesse", colonnes - 1,
      garantie.complement * ramener("notionnel_liberal"));
  }

  for (let colonne = 0; colonne < colonnes; colonne += 1) {
    let somme = 0.0;
    for (const ligne of valeurs.values()) somme += ligne[colonne] ?? 0.0;
    if (Math.abs(somme - totaux[colonne]) > 0.01) return "";
  }
  // Une ligne qui ne vaut rien nulle part — une tranche que le salaire n'a
  // jamais atteinte — ne dit rien ici.
  for (const [cle, ligne] of valeurs) {
    if (ligne.every((montant) => montant === null || Math.abs(montant) < 0.005)) {
      valeurs.delete(cle);
    }
  }

  const cases = (ligne) => ligne.map((montant) => (
    montant === null ? '<span class="discret">—</span>' : g.eurosCentimes(montant)));
  const lignes = [];
  // Les régimes que le tableau réunit sous celui qui les a repris, un par un.
  const anciens = [];
  for (const [etage, titre] of ETAGES_ACTUEL) {
    const groupes = fiches.ranger([...valeurs.keys()]
      .filter((cle) => catalogue.contient(cle) && catalogue.obtenir(cle).etage === etage));
    // La somme des lignes AFFICHÉES, comme dans le tableau du système 1.
    const somme = (codes) => vide().map((_, colonne) => {
      const presents = codes.map((code) => valeurs.get(code)[colonne])
        .filter((montant) => montant !== null);
      return presents.length === 0 ? null : sommeAffichee(presents);
    });
    for (const [chef, codes] of groupes) {
      if (codes.length < 2) continue;
      anciens.push(...codes.map((code) => [fiches.nom(code), ...cases(valeurs.get(code))]));
    }
    if (groupes.length === 1) {
      const [[chef, codes]] = groupes;
      lignes.push([`${titre}<br><span class="dont">${fiches.lie(chef, codes)}</span>`,
        ...cases(somme(codes))]);
    } else if (groupes.length > 1) {
      lignes.push([titre, ...cases(somme(groupes.flatMap(([, codes]) => codes)))]);
      for (const [chef, codes] of groupes) {
        lignes.push([`<span class="dont">${fiches.lie(chef, codes)}</span>`, ...cases(somme(codes))]);
      }
    }
  }
  const autres = [
    ["taux_commun", "Taux d'acquisition commun"],
    ["regime_unifie", `Régime unique, depuis ${parametres.annee_bascule}`],
    ...avantages,
    ["garantie_vieillesse", "Garantie vieillesse"],
  ];
  for (const [cle, libelle] of autres) {
    if (valeurs.has(cle)) lignes.push([libelle, ...cases(valeurs.get(cle))]);
  }
  lignes.push(["<strong>Pension de répartition</strong>",
    ...totaux.map((total) => `<strong>${g.eurosCentimes(total)}</strong>`)]);

  const annee = comparaison.carriere.anneeLiquidation;
  const tableauDe = (rangees, legende) => g.tableau(
    // Une espace insécable : « Système » et son numéro ne se séparent pas
    // sur un écran étroit.
    ["Origine", "Système\u00a01", "Système\u00a02", "Système\u00a03", "Système\u00a04"],
    rangees,
    ["", "nombre", "nombre", "nombre", "nombre"],
    legende,
    true,
  );
  const tableau = tableauDe(lignes,
    `Les quatre systèmes, régime par régime, en euros de ${annee}`)
    + (anciens.length === 0 ? ""
      : `\n<details class="anciens">${g.sommaire("Les anciens régimes, un par un")}`
        + `${tableauDe(anciens, `En euros de ${annee}`)}`
        + "</details>");

  const notes = [];
  const provisionnes = actuel.pensions_par_regime
    .filter((pension) => provisionne(pension.regime) && pension.montant > 0)
    .map((pension) => echapper(catalogue.obtenir(pension.regime).nom));
  if (provisionnes.length > 0) {
    notes.push(`Hors tableau : ${provisionnes.join(", ")} — `
      + (provisionnes.length > 1
        ? "régimes provisionnés, servis à part, à l'identique"
        : "régime provisionné, servi à part, à l'identique")
      + " dans les quatre systèmes.");
  }
  if (valeurs.has("regime_unifie")) {
    notes.push(`Depuis ${parametres.annee_bascule}, les comptes n'ont plus qu'un `
      + "régime, le régime unique : ce qui lui est versé a sa ligne, et chaque "
      + "régime d'avant ne porte que ce qu'il a encaissé jusque-là. Au système 1, "
      + "la carrière cotise jusqu'au bout aux mêmes régimes.");
  }
  const depart = comparaison.carriereDe("notionnel_liberal").anneeLiquidation;
  if (depart !== annee) {
    notes.push(`Le système 4 part plus tard, en ${depart} : ses montants sont `
      + `ramenés aux euros de ${annee} par l'évolution des prix.`);
  }
  const rente = liberal.rente_capitalisation_obligatoire * ramener("notionnel_liberal");
  if (rente > 0) {
    notes.push("Le système 4 sert en outre la rente de son pilier capitalisé, "
      + `${g.eurosCentimes(rente)} par an en euros de ${annee} : elle ne vient `
      + "pas de la répartition, et ce tableau ne la compte pas.");
  }

  return `
<h3 class="intertitre">Les quatre systèmes, régime par régime${g.bulle(
    "Comment lire ce tableau",
    "Au système 1, la ligne d'un régime est la pension qu'il sert, avec ce "
    + "que le droit y a déjà porté — un minimum, des trimestres d'enfants, une "
    + "surcote parentale… —, que le tableau du système 1 isole plus haut ; la "
    + "majoration pour enfants et le minimum vieillesse, qui s'ajoutent aux "
    + "pensions des régimes, ont leur ligne. Dans un compte, la pension ne "
    + "vient que des cotisations — et, au système 4, de la garantie "
    + "vieillesse. Chaque case est arrondie au centime.",
  )}</h3>
<p>Au système 1, chaque régime calcule sa pension selon ses propres règles. Dans
les trois comptes, la ligne d'un régime est ce que valent les cotisations qu'il
a encaissées : le capital qu'elles y ont formé, divisé par le coefficient de
conversion. Un compte ne distingue pas les régimes : l'euro cotisé une année
donnée y vaut autant, quel que soit le régime qui l'a encaissé.</p>
${tableau}
${notes.map((note) => `<p class="discret">${note}</p>`).join("\n")}`;
}

function detail(contexte, comparaison) {
  const retro = comparaison.notionnel_retroactif;
  const catalogue = contexte.simulateur().catalogue;
  const pensions = comparaison.actuel.pensions_par_regime;

  const fiches = fichesDesRegimes(contexte);

  const actuel = comparaison.actuel;
  // Tout ce tableau est en euros de l'année de liquidation : c'est la seule
  // unité dans laquelle la chaîne de calcul s'additionne. Les six blocs du
  // haut, eux, mettent en avant les euros de l'année de référence. Sans dire
  // laquelle est laquelle, la dernière ligne prétendait valoir « le montant de
  // la ligne 1 ci-dessus » en désignant un nombre que la ligne 1 n'affichait
  // pas.
  const annee = comparaison.carriere.anneeLiquidation;
  const anneeReference = comparaison.parametres.annee_euros_constants;
  const renvoi = annee !== anneeReference
    ? "Ce n'est pas l'unité des quatre montants affichés plus haut, qui les "
      + `ramène au pouvoir d'achat de ${anneeReference}.`
    : "Le départ tombant sur l'année de référence, c'est aussi l'unité des "
      + "quatre montants affichés plus haut.";
  // Les régimes PROVISIONNÉS sont sortis du tableau principal : leur rente ne
  // fait pas partie du total, et une ligne posée au-dessus d'un total qui
  // l'ignore fait un tableau qui ne s'additionne pas — 33 176,69 + 667,12
  // valait 33 176,69 à l'écran, sous une phrase affirmant le contraire. Elle est
  // reportée sous le total, où son exclusion se lit.
  const ligne = (pension) => [
    fiches.lie(pension.regime),
    g.eurosCentimes(pension.montant),
    g.franciser(echapper(pension.detail)),
  ];
  const repartis = pensions.filter((p) => !catalogue.obtenir(p.regime).hors_repartition);
  const provisionnes = pensions.filter((p) => catalogue.obtenir(p.regime).hors_repartition);
  // Les pensions rangées par étage, la base avant ce qui s'y ajoute, et dans
  // un étage selon l'ordre du catalogue — le moteur les rend dans l'ordre
  // alphabétique de leurs codes, qui mettait l'Agirc avant le régime général.
  // Un étage d'un seul régime tient sur une ligne ; celui de plusieurs a la
  // sienne, qui les additionne, et chacun se lit dessous, en retrait. Les
  // régimes disparus sont réunis à celui qui les a repris, comme au simulateur
  // officiel : l'Arrco, sa tranche 2 et l'Agirc-Arrco font une ligne, et leur
  // calcul s'ouvre d'un clic.
  const pensionDe = new Map(repartis.map((p) => [p.regime, p]));
  // La somme des lignes AFFICHÉES, chacune au centime : celle des montants
  // exacts écrivait 17 617,97 € au-dessus de trois lignes qui font 17 617,98 €.
  const somme = (codes) => sommeAffichee(codes.map((code) => pensionDe.get(code).montant));
  const ligneDuGroupe = ([chef, codes]) => {
    if (codes.length === 1) return ligne(pensionDe.get(codes[0]));
    const parts = codes.map((code) => {
      const pension = pensionDe.get(code);
      return `<li>${fiches.nom(code)} : ${g.eurosCentimes(pension.montant)} — `
        + `${g.franciser(echapper(pension.detail))}</li>`;
    });
    return [fiches.lie(chef, codes), g.eurosCentimes(somme(codes)),
      `<details class="anciens">${g.sommaire(`Le calcul de ses ${codes.length} parts`)}`
      + `<ul>${parts.join("")}</ul></details>`];
  };
  const lignesActuel = [];
  for (const [etage, titre] of ETAGES_ACTUEL) {
    const groupes = fiches.ranger(repartis.map((p) => p.regime)
      .filter((code) => catalogue.obtenir(code).etage === etage),
    (code) => Math.abs(pensionDe.get(code).montant) >= 0.005);
    if (groupes.length === 1) {
      const [nom, montant, calcul] = ligneDuGroupe(groupes[0]);
      lignesActuel.push([`${titre}<br><span class="dont">${nom}</span>`,
        `<strong>${montant}</strong>`, calcul]);
    } else if (groupes.length > 1) {
      lignesActuel.push([titre,
        `<strong>${g.eurosCentimes(somme(groupes.flatMap(([, codes]) => codes)))}</strong>`,
        '<span class="discret">la somme des lignes qui suivent</span>']);
      for (const groupe of groupes) {
        const [nom, montant, calcul] = ligneDuGroupe(groupe);
        lignesActuel.push([`<span class="dont">${nom}</span>`, montant, calcul]);
      }
    }
  }
  if (lignesActuel.length > 0 && actuel.avantages_appliques.length > 0) {
    lignesActuel.push([
      "<strong>Sous-total contributif</strong>",
      `<strong>${g.eurosCentimes(actuel.total_contributif)}</strong>`,
      '<span class="discret">ce que la carrière a ouvert par ses seules '
      + "cotisations</span>",
    ]);
  }
  for (const avantage of actuel.avantages_appliques) {
    lignesActuel.push([
      `+ ${echapper(avantage.libelle)}`,
      g.eurosCentimes(avantage.montant),
      `<span class="discret">${g.franciser(echapper(avantage.detail))}</span>`,
    ]);
  }
  if (lignesActuel.length > 0) {
    lignesActuel.push([
      "<strong>Pension du système actuel</strong>",
      `<strong>${g.eurosCentimes(actuel.pension_annuelle)}</strong>`,
      '<span class="discret">c\'est le système 1 ci-dessus, pris dans les '
      + "euros de son année de départ</span>",
    ]);
  }
  for (const pension of provisionnes) {
    const [libelle, montant, detail] = ligne(pension);
    lignesActuel.push([
      `hors total — ${libelle}`, montant,
      '<span class="discret">régime PROVISIONNÉ, servi à part et retiré des '
      + "quatre systèmes</span> · " + detail,
    ]);
  }

  const regimes = lignesActuel.length > 0
    ? g.tableau(
      ["Régime, puis avantage", `Pension annuelle, en euros de ${annee}`,
        "Calcul"],
      lignesActuel,
      ["", "nombre", "texte"],
      "Pension du système actuel, régime par régime",
      true,
    )
    : "<p>Aucun droit liquidé dans le système actuel.</p>";

  let part = "";
  if (actuel.avantages_appliques.length > 0 && actuel.pension_annuelle > 0) {
    const gratuit = actuel.avantages_appliques
      .reduce((somme, a) => somme + a.montant, 0.0);
    part = `<p>Les avantages non contributifs pèsent ${g.eurosCentimes(gratuit)} par an, `
      + `soit ${g.pourcentage(gratuit / actuel.pension_annuelle)} de la `
      + "pension. C'est exactement ce que les deux scénarios notionnels "
      + "retirent : ils ne conservent que le sous-total contributif, et le "
      + "recalculent sur les cotisations réellement versées.</p>";
  }

  const compte = g.tableau(
    ["Poste", "Montant"],
    [
      ["Cotisations effectivement versées, sommées aux euros de chaque année",
        g.euros(retro.compte.cotisations_versees)],
      ["Rendement cumulé appliqué à ces cotisations",
        `×${g.nombre(retro.compte.rendement_cumule, DECIMALES_FACTEUR)}`],
      [`Capital notionnel à la liquidation, en euros de ${annee}`,
        g.euros(retro.capital_notionnel)],
      ["Divisé par le coefficient de conversion",
        `${g.nombre(retro.conversion.diviseur, DECIMALES_DIVISEUR)} `
        + `(${echapper(retro.conversion.table)})`],
      [`Pension annuelle, en euros de ${annee}`,
        g.eurosCentimes(retro.pension_annuelle)],
    ],
    ["", "nombre"],
    "Construction du compte notionnel rétroactif, poste par poste",
    true,
  );

  // Les deux repères du compte notionnel, descendus des résultats où ils
  // s'affichaient en vedette : ici, à côté de la chaîne qu'ils servent à
  // refaire.
  const reperes = [
    // Deux décimales, et non une : le lecteur qui refait la division
    // « capital ÷ coefficient » doit retrouver la pension affichée.
    g.fiche("coefficient de conversion",
      g.nombre(retro.conversion.diviseur, DECIMALES_DIVISEUR), "",
      g.GLOSSAIRE["coefficient de conversion"]),
    // Le capital est un montant de l'année de liquidation, comme tout ce qui
    // est dans cette section : l'unité le dit quand même.
    g.fiche(`capital notionnel rétroactif, en euros de ${annee}`,
      g.euros(retro.capital_notionnel), "",
      g.GLOSSAIRE["capital notionnel"]),
  ].join("");

  return g.depliant("Le détail du calcul", `
<p>Tous les montants de cette section sont en <strong>euros de ${annee}</strong>,
l'année du départ.${g.bulle(
    "L'unité de cette section",
    `${renvoi} C'est la seule unité dans laquelle une chaîne de `
    + "calcul s'additionne : convertir chaque ligne au pouvoir d'achat d'une "
    + "autre année ferait des totaux faux.",
  )}</p>
<h3 class="intertitre">Système 1 — de quoi votre pension actuelle est faite${g.bulle(
    "Comment lire ce tableau",
    "La retraite de base d'abord, puis les complémentaires, et les avantages "
    + "que le droit en vigueur ajoute par-dessus ; le total est la pension du système 1. Un minimum est déjà "
    + "compris dans la ligne du régime qui le sert : le sous-total contributif "
    + "l'en retire, et la ligne suivante le rend visible — c'est la même "
    + "somme, comptée une fois.",
  )}</h3>
${regimes}
${part}
<h3 class="intertitre">Système 2 — construction du compte notionnel rétroactif</h3>
<div class="fiches">${reperes}</div>
${compte}
${parOrigine(contexte, comparaison)}
<details>
  ${g.sommaire("Les résultats complets en JSON")}
  <pre class="json">${echapper(JSON.stringify(comparaison.dictionnaire(), null, 2))}</pre>
</details>
<p class="discret">L'adresse de cette page contient tous les paramètres :
elle peut être citée ou partagée telle quelle.</p>
`);
}
/**
 * Les trois grilles de la page Carrières types, dans l'ordre des onglets : le
 * code du scénario, le libellé de son onglet, le titre de sa section, le titre
 * accessible de sa grille, et la phrase qui dit ce qu'on y voit. Le premier
 * est celui qui s'affiche à l'ouverture — le système 4, la proposition. Que
 * chaque case se lise par rapport à aujourd'hui, l'affiche le dit une fois
 * pour les trois.
 */
const GRILLES_CAS_TYPES = [
  [
    "notionnel_liberal",
    "4. La proposition",
    "La proposition du Parti libéral français",
    "La proposition libérale",
    "Le même compte rétroactif que le système 3 jusqu'à la bascule, puis "
    + "un taux unique de 18 % (parts salariale et patronale confondues), une "
    + "cotisation de 5 % capitalisée par-dessus et une garantie vieillesse "
    + "individualisée, financée par l'impôt. Les lignes qui cotisaient "
    + "au-delà de 18 % descendent sous le système 3, celles qui cotisaient en "
    + "deçà remontent. L'écart comprend la rente capitalisée, qui ne joue que "
    + "pour qui cotise après la bascule, d'autant plus qu'il lui reste "
    + "d'années à courir. La garantie ne se voit que sur les cas dont la "
    + "pension reste sous 1,5 fois le plancher, à partir de 65 ans.",
  ],
  [
    "notionnel_retroactif",
    "2. Part salariale seule",
    "Le compte notionnel sur la seule part salariale",
    "Compte notionnel, part salariale seule, carrière recalculée depuis 1941",
    "Les générations anciennes sont les plus touchées : leurs cotisations, "
    + "versées quand l'inflation dépassait la productivité, ont été "
    + "revalorisées à un taux très inférieur à la hausse des prix.",
  ],
  [
    "notionnel_retroactif_employeur",
    "3. Les deux parts",
    "Le compte notionnel sur les deux parts",
    "Compte notionnel, part salariale et patronale, carrière recalculée "
    + "depuis 1941",
    "Toutes les lignes bougent, sauf celles des non-salariés — artisan, "
    + "exploitant agricole, profession libérale — qui n'ont pas d'employeur "
    + "et pour qui ce système est le système 2. Les lignes publiques "
    + "bougent le plus : la contribution de leur employeur est un taux "
    + "d'équilibre, sans commune mesure avec la part patronale d'un salarié.",
  ],
];

/**
 * Treize carrières types croisées avec sept générations.
 *
 * LA PAGE NE MONTRE QU'UNE GRILLE À LA FOIS, ET C'EST LA PROPOSITION. Elle en
 * montrait cinq à la file, puis une seule — un contrefactuel — avec les quatre
 * autres dans un dépliant ; un lecteur pressé s'arrêtait donc sur un
 * contrefactuel, et repartait en croyant avoir vu la proposition. Les cinq
 * grilles sont désormais derrière des onglets, et l'onglet ouvert est le
 * système 4 : c'est lui que le site existe pour montrer.
 *
 * Les onglets sont des boutons radio, et le panneau suit en CSS (`:has()`) : le
 * clavier les parcourt aux flèches comme tout groupe de radios, aucun script ne
 * tourne, et l'adresse ne change pas — ce que la route affiche reste ce que la
 * route affiche. Les panneaux repliés sont dans la page, `hidden` : là où
 * `:has()` n'existe pas, le premier reste visible et les autres restent cachés,
 * ce qui dit moins mais rien de faux.
 *
 * CE QU'ELLE DIT SE LIT CONTRE UNE PROMESSE, celle du système actuel à la même
 * carrière. Elle a dit « jamais un niveau » jusqu'au 23 septembre 2026, et sa
 * clé de lecture ouvrait sur « ces pourcentages ne sont pas des baisses de
 * pension » : la phrase datait d'un coefficient de la proposition qu'on croyait
 * supérieur à un, une marge qui aurait relevé ses cases. Il est passé sous un,
 * et l'accueil dit désormais l'ordre de grandeur de la baisse, lu sur cette
 * grille : la nier ici, un clic plus loin, aurait fait dire au site deux
 * choses. Ce que la grille mesure le plus sûrement reste l'écart entre ses
 * lignes ; le niveau dépend AUSSI du coefficient d'équilibre, que le modèle
 * n'applique pas, et la clé le dit en tête, non en note de bas de page.
 */
/**
 * « proposition » sur le système 4, « contrefactuel » sur les autres, rien
 * sur le système actuel : le badge redit là où l'erreur de lecture se produit
 * ce que le préambule a dit.
 */
function badgeScenario(scenario) {
  if (scenario === "actuel") {
    return "";
  }
  if (scenario === "notionnel_liberal") {
    return '<span class="badge proposition">proposition</span>';
  }
  return '<span class="badge contrefactuel">contrefactuel</span>';
}

/** Le libellé d'un scénario en tête de ligne, avec son badge. */
function nomScenario(scenario, libelle) {
  const badge = badgeScenario(scenario);
  return echapper(libelle) + (badge ? ` ${badge}` : "");
}

/**
 * Le coefficient d'équilibre de la proposition, sur les années projetées.
 *
 * Les pages Cas types et Coût le lisaient dans une phrase FIXE, écrite un soir
 * où il dépassait un sur tout l'horizon ; le modèle de coût a changé le
 * lendemain matin, et la phrase est restée. Les deux pages composent
 * désormais leur lecture à partir de ces nombres.
 */
export function reglageProposition(solde) {
  const debut = solde.premiereAnneeProjetee;
  const fin = solde.derniereAnnee;
  const annees = [];
  for (let annee = debut; annee <= fin; annee += 1) {
    annees.push([annee, solde.annee(annee).coefficient("notionnel_liberal")]);
  }
  let [anneeMinimum, minimum] = annees[0];
  for (const [annee, coefficient] of annees) {
    if (coefficient < minimum) { anneeMinimum = annee; minimum = coefficient; }
  }
  return {
    debut, fin,
    premier: annees[0][1], dernier: annees[annees.length - 1][1],
    minimum, anneeMinimum,
    sousUn: annees.filter(([, coefficient]) => coefficient < 1.0).length,
    total: annees.length,
  };
}

/**
 * Assez de décimales pour qu'un coefficient autre que un ne s'écrive pas 1,00.
 *
 * Avec la TVA à taux unique, le plus bas de la proposition est de 0,999 : à
 * deux décimales, la page écrivait « au plus bas 1,00 » d'un facteur qu'elle
 * venait de dire inférieur à un, et « un manque de 0 % ». Au-dessus de un, de
 * même : le 19 octobre 2026, la proposition finissait à 1,0013, et Coût
 * écrivait « une marge de 0 % » (action 138, étape 7).
 */
export function decimalesHorsDeUn(valeur) {
  for (const decimales of [2, 3, 4]) {
    const facteur = 10 ** decimales;
    if (Math.round(valeur * facteur) / facteur !== 1.0) return decimales;
  }
  return 4;
}

/**
 * Ce que dit le facteur, de quelque côté de un que tombe la proposition : les
 * trois branches de la phrase de Cas types finissent sur elle, que le
 * catalogue des affirmations cite. Le coefficient de 2070, à quelques
 * millièmes de un, change de côté au gré du modèle (action 138, étape 7).
 */
const LECTURE_DU_REGLAGE = "Au-dessus de un, il permettrait de relever les "
  + "cases d'autant ; au-dessous, il faudrait les abaisser, ou financer "
  + "l'écart autrement.";

/** La phrase de Cas types : de quel côté de un, et de combien. */
export function lectureReglageProposition(r) {
  const minimum = g.nombre(r.minimum, decimalesHorsDeUn(r.minimum));
  const dernier = g.nombre(r.dernier, decimalesHorsDeUn(r.dernier));
  let cote;
  if (r.sousUn === 0) {
    cote = "supérieur à un sur chacune des années projetées, de "
      + `${r.debut} à ${r.fin} : à prélèvement égal, le système a de la marge.`;
  } else if (r.sousUn === r.total) {
    cote = `inférieur à un de ${r.debut} à ${r.fin} : ${minimum} au plus bas `
      + `en ${r.anneeMinimum}, ${dernier} en ${r.fin}, le coût de la `
      + "transition au taux unique.";
  } else {
    cote = `inférieur à un ${r.sousUn} années sur ${r.total} entre `
      + `${r.debut} et ${r.fin}, au plus bas ${minimum} en ${r.anneeMinimum}, `
      + `et supérieur les autres, jusqu'à ${dernier} en ${r.fin}.`;
  }
  return `Pour la proposition, ce facteur est ${cote} ${LECTURE_DU_REGLAGE}`;
}

/**
 * La note de Coût : le coefficient se lit dans les deux sens, jamais en économie.
 *
 * Elle SUIT LE SIGNE du coefficient, sous peine de démentir le nombre qu'elle
 * commente. Elle ne connaissait qu'une marge, et le jour où la recette de la
 * proposition est devenue ses 18 % sur l'assiette, le facteur est passé sous
 * un : la page lisait « une économie de −9 % » au-dessus d'un 0,92. Le
 * catalogue des affirmations du site le tient.
 */
export function noteLectureCoefficient(r) {
  // Assez de décimales pour ne pas écrire 1,00, ni une marge ou un manque de
  // 0 %, comme pour le plus bas : la proposition peut finir tout près de un.
  const decimalesDernier = decimalesHorsDeUn(r.dernier);
  const dernier = g.nombre(r.dernier, decimalesDernier);
  let lecture;
  if (r.dernier >= 1.0) {
    lecture = `Les ${dernier} de la proposition en ${r.fin} disent une `
      + `marge de ${g.pourcentage(r.dernier - 1, false, decimalesDernier - 2)}`;
  } else {
    lecture = `Les ${dernier} de la proposition en ${r.fin} disent un `
      + `manque de ${g.pourcentage(1 - r.dernier, false, decimalesDernier - 2)}`;
  }
  if (r.sousUn === r.total) {
    lecture += `, et son plus bas, ${g.nombre(r.minimum, 2)} en `
      + `${r.anneeMinimum}, un manque de `
      + `${g.pourcentage(1 - r.minimum, false, 0)} : le coût `
      + "de transition du taux unique.";
  } else if (r.minimum < 1.0) {
    const decimales = decimalesHorsDeUn(r.minimum);
    lecture += `, et son plus bas, ${g.nombre(r.minimum, decimales)} en `
      + `${r.anneeMinimum}, un manque de `
      + `${g.pourcentage(1 - r.minimum, false, decimales - 2)}.`;
  } else {
    lecture += ".";
  }
  return `<div class="note"><strong>Le coefficient se lit dans les deux sens,
jamais comme une économie.</strong> Au-dessus de un, une marge, et une marge se
sert : à ces recettes-là, le système servirait davantage que ce que la colonne
« dépense » lui prête, autrement réparti entre les carrières. Au-dessous de un,
un manque : il faudrait abaisser toutes les pensions d'autant, ou financer la
différence autrement. ${lecture} Le modèle calcule ce facteur ; il ne l'applique
jamais, et toutes les courbes de coût de cette page sont celles d'un système
qui ne se pilote pas. L'appliquer changerait toutes les pensions par un même
facteur, donc tous les niveaux de cette page, sans toucher aux écarts entre carrières,
qui sont la seule chose que ce site mesure.</div>`;
}

/**
 * De combien les écarts de la grille bougeraient si chaque système était
 * ramené à SON équilibre — déplacement médian en points, et cases mesurées.
 *
 * CETTE FONCTION A ÉTÉ ÉCRITE POUR RÉPARER UNE PHRASE. La page Cas types
 * disait que le coefficient d'équilibre « multiplierait les cases par le même
 * facteur », et le catalogue des affirmations la tenait pour vérifiée sous un
 * contrôle qui vérifiait tout autre chose — que le coefficient n'est pas
 * appliqué. Or la phrase est fausse deux fois. Un même facteur appliqué à tous
 * les systèmes laisserait ces cases INCHANGÉES, puisqu'une case est déjà un
 * rapport de deux pensions et qu'un facteur commun se simplifie. Et il n'y a
 * pas un facteur mais quatre : chaque système a son coefficient, et les
 * ramener chacun à son équilibre déplace les écarts du RAPPORT de ces
 * coefficients.
 *
 * Mesuré plutôt qu'argumenté, donc, et la page écrit le nombre.
 *
 * LA MÉDIANE, ET NON LA MOYENNE : le déplacement est énorme sur les
 * générations déjà liquidées, où la proposition encaisse deux à trois fois ce
 * qu'elle verse parce qu'elle ne verse presque rien, et une moyenne n'y dirait
 * que ces cas-là. Médiane basse — l'élément de rang `n / 2` arrondi vers le
 * bas —, pour tomber sur un nombre sans convention de départage : c'est ce qui
 * accordait les rendus Python et JavaScript, du temps où on les comparait, et
 * c'est la convention des médianes que ``castypes.py`` tire de la même grille
 * (`EcartsMedians`).
 */
export function deplacementDesEcarts(resultat, solde, scenario) {
  const deplacements = [];
  for (const cas of resultat.cas) {
    for (const generation of resultat.generations) {
      const comparaison = resultat.resultats.get(`${cas.code}|${generation}`);
      if (comparaison === undefined) continue;
      const ligne = solde.annee(comparaison.carriere.anneeLiquidation);
      // Chaque système à l'équilibre de SON année de départ : celle de la
      // proposition peut suivre de quelques années celle de l'étalon.
      const ligneScenario = solde.annee(
        comparaison.carriereDe(scenario).anneeLiquidation);
      if (ligne === null || ligneScenario === null) continue;
      const reference = ligne.coefficient("actuel");
      if (reference <= 0) continue;
      const ecart = comparaison.variationTotale(scenario);
      const equilibre = ((1 + ecart) * ligneScenario.coefficient(scenario))
        / reference - 1;
      deplacements.push(Math.abs(equilibre - ecart));
    }
  }
  if (!deplacements.length) return [0.0, 0];
  deplacements.sort((a, b) => a - b);
  return [deplacements[Math.floor(deplacements.length / 2)], deplacements.length];
}

function casTypes(contexte, regards = null) {
  // La grille, fabriquée sous la référence par le Python : la page la lit, et
  // ne simule rien (`agregats.js`). Elle porte aussi les cas qui la composent
  // et l'âge où chaque génération les fait partir.
  const resultat = contexte.casTypes();
  const { cas: casTypesDeLaGrille, generations } = resultat;
  const montre = GRILLES_CAS_TYPES[0][0];
  // Le solde du système actuel, observé puis projeté par le COR : il est dans
  // les comptes, et ne coûte rien. Le coefficient d'équilibre de chaque
  // système est dans le bilan figé, qui le porte pour les phrases qui disent
  // de quel côté de un se trouve le réglage de la proposition.
  const comptes = contexte.comptes();
  const obs = comptes.derniereAnneeObservee;
  const horizon = comptes.derniereAnnee;
  const solde = contexte.bilan();
  const reglage = reglageProposition(solde);
  // Ce que la grille ne mesure pas, chiffré plutôt qu'affirmé : de combien ses
  // écarts bougeraient si chaque système était ramené à son équilibre.
  const [deplacement, cases] = deplacementDesEcarts(resultat, solde, montre);

  const grille = (scenario, intitule) => {
    const lignes = casTypesDeLaGrille.map((cas) => {
      // Le libellé seul : ce qu'il recouvre est dit une fois pour toutes sous
      // la grille, et non dans une infobulle de survol.
      const cellules = [echapper(cas.libelle)];
      for (const generation of generations) {
        const comparaison = resultat.resultats.get(`${cas.code}|${generation}`);
        if (comparaison === undefined) {
          cellules.push("—");
          continue;
        }
        // L'écart porte sur ce que le système SERT, pilier capitalisé
        // compris. Il ne joue que sur le système 4 — les autres n'en ont pas.
        const variation = comparaison.variationTotale(scenario);
        cellules.push(new g.Cellule(
          g.pourcentage(variation, true, 0), variation,
        ));
      }
      return cellules;
    });
    return g.tableau(
      ["Cas type"].concat(generations.map(String)),
      lignes,
      [""].concat(generations.map(() => "nombre")),
      `${intitule} : écart de pension au système actuel, par cas `
      + "type et par génération",
      true,
    );
  };

  // Les trois chiffres d'ouverture : l'ÉCART entre les carrières, qui est ce
  // que la grille mesure, et non son niveau, qu'elle ne mesure pas. Ils sont
  // lus sur la dernière génération, et sur la grille qui s'affiche à
  // l'ouverture.
  const derniere = generations[generations.length - 1];
  const ecarts = [];
  for (const cas of casTypesDeLaGrille) {
    const comparaison = resultat.resultats.get(`${cas.code}|${derniere}`);
    if (comparaison !== undefined) {
      ecarts.push([comparaison.variationTotale(montre), cas.libelle]);
    }
  }
  ecarts.sort((a, b) => (a[0] - b[0]) || (a[1] < b[1] ? -1 : a[1] > b[1] ? 1 : 0));
  let reperes = "";
  if (ecarts.length) {
    const bas = ecarts[0];
    const haut = ecarts[ecarts.length - 1];
    reperes = g.fiche(
      "La carrière la mieux traitée", echapper(haut[1].split(" (")[0]),
      `${g.pourcentage(haut[0], true, 0)}, génération ${derniere}, système 4`,
    ) + g.fiche(
      "La moins bien traitée", echapper(bas[1].split(" (")[0]),
      `${g.pourcentage(bas[0], true, 0)}, génération ${derniere}, système 4`,
    ) + g.fiche(
      "Ce qui les sépare", `${g.nombre((haut[0] - bas[0]) * 100, 0)} points`,
    );
  }

  // Les onglets, puis les panneaux : deux frères, pour que la feuille de
  // style lise l'onglet coché et montre le panneau qui lui répond.
  const onglets = GRILLES_CAS_TYPES.map(([scenario, onglet], rang) => (
    `<input type="radio" name="grille" id="grille-${scenario}"`
    + (rang === 0 ? " checked" : "")
    + `><label for="grille-${scenario}">${echapper(onglet)}</label>`
  )).join("");
  // La proposition a son âge légal, que sa grille suit : qui partait plus tôt
  // y travaille jusque-là. Le tableau des âges, replié, est celui des trois
  // autres systèmes.
  const ageLegal = contexte.base.age_legal_liberal ?? null;
  const departs = ageLegal === null ? {} : {
    notionnel_liberal: ` Nul n'y part avant ${age(ageLegal)} après la `
      + "bascule : qui partait plus tôt travaille jusque-là.",
  };
  const panneaux = GRILLES_CAS_TYPES.map(([scenario, , titre, alt, lecture], rang) => (
    `<div class="panneau" data-onglet="${scenario}"`
    + (rang === 0 ? "" : " hidden") + ">"
    + `<h2>${echapper(titre)} ${badgeScenario(scenario)}</h2>${grille(scenario, alt)}`
    + `<p class="discret">${echapper(lecture + (departs[scenario] ?? ""))}</p></div>`
  )).join("");

  const ages = g.tableau(
    ["Cas type"].concat(generations.map(String)),
    casTypesDeLaGrille.map((cas) => [echapper(cas.libelle)].concat(
      generations.map((generation) => age(cas.ageLiquidation(generation))),
    )),
    [""].concat(generations.map(() => "nombre")),
    "Âge de liquidation de chaque cas type, par génération",
    true,
  );

  let echecs = "";
  if (resultat.echecs.size) {
    const elements = [...resultat.echecs.entries()]
      .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
      .map(([cle, motif]) => {
        const [code, generation] = cle.split("|");
        return `<li>${echapper(code)} / ${generation} : ${echapper(motif)}</li>`;
      }).join("");
    echecs = g.depliant(
      "Combinaisons que le modèle a refusé de calculer",
      `<ul class='serree'>${elements}</ul>`,
    );
  }

  const depliantCas = g.depliant(
    "Qui sont ces treize carrières",
    g.gloses(casTypesDeLaGrille.map((cas) => [cas.libelle, cas.commentaire])),
  );
  // EN REGARD DE LA GRILLE, LA COMPARAISON QU'ELLE NE FAIT PAS. Le jaune
  // budgétaire « Pensions » annexé au PLF 2027 (page 13) cite deux mesures de
  // la DREES pour dire que le régime des fonctionnaires n'est pas plus
  // avantageux que celui du privé, à salaire égal. Elles répondent à une autre
  // question que la grille, et le dépliant dit laquelle (action 159, étape 8).
  const depliantPublicPrive = g.depliant(
    "Fonctionnaire et salarié : la comparaison que cette grille ne fait pas", `
<p>Le jaune budgétaire « Pensions » annexé au projet de loi de finances pour
2027 cite deux mesures de la DREES. Pour la génération née en 1958,
<strong>appliquer aux fonctionnaires de l'État les règles de calcul du régime
général relèverait leur pension de 1,5 % en moyenne</strong> : 62 % y
gagneraient, 32 % y perdraient, et 6 % n'y verraient pas de différence notable
(<em>Les Dossiers de la DREES</em> n° 103, novembre 2022). Et le
${g.terme("taux de remplacement")} est un peu plus haut au régime général que
dans la fonction publique de l'État : 74,8 % contre 73,8 % (DREES, <em>Les
retraités et les retraites</em>, 2025). Selon le jaune, l'avantage apparent
d'une pension calculée sur les six derniers mois de traitement est compensé par
une assiette qui laisse de côté les primes, plus d'un cinquième de la
rémunération brute.</p>
<p>La grille ne compare pas deux jeux de règles sur un même salaire : l'écart
entre la ligne du fonctionnaire sédentaire et celle du salarié mêle ce que
chacun a cotisé et ce que ses règles lui promettent, sans dire lequel des deux
régimes est le plus généreux. La comparaison de la DREES se refait sur une
carrière, au <a href="${g.lien("/simuler")}">simulateur</a> : la même saisie,
primes comprises, sous le statut de fonctionnaire de l'État, puis sous celui de
salarié du privé.</p>`);
  // Les âges du tableau sont ceux du droit en vigueur ; ceux de la
  // proposition, son panneau les dit, sous sa grille.
  const depliantAges = g.depliant(
    "À quel âge chacun part, et pourquoi",
    '<p class="discret">Un cas type ne porte pas un âge de départ mais une '
    + "RÈGLE, et chaque génération liquide donc au sien. La plupart partent "
    + `dès le ${g.terme("taux plein")}, qui dépend à la fois de l'âge légal `
    + "et de la durée requise de leur génération. Ceux dont un statut "
    + "commande le départ (agent de conduite, agent des IEG) partent à l'âge "
    + "que ce statut leur ouvre. L'agent de catégorie active pourrait partir "
    + "ainsi, mais il attend, comme les actifs de la CNRACL, le taux plein "
    + "que son classement avance. Le militaire, lui, part à une DURÉE de "
    + "services, pas à un âge. Ce sont les âges des systèmes 1 à 3.</p>"
    + ages,
  );

  const tete = g.affiche(
    "Carrières types",
    'Treize carrières, <span class="cle-texte">sept générations.</span>',
    "Pour chaque métier et chaque année de naissance, la pension avec "
    + "notre proposition, comparée à celle d'aujourd'hui. <strong>Rouge : "
    + "moins. Vert : plus.</strong>",
  );

  return `
${tete}

<div class="note"><strong>Ces pourcentages comparent deux promesses</strong>,
pour la même carrière. Le plus sûr est l'écart entre les lignes : à cotisation
égale, ce qu'un militaire touche de plus ou de moins qu'un artisan.\
${g.bulle("Et le niveau général ?", `Il dépend aussi d'un réglage annuel : le
facteur commun qui, chaque année, ramènerait toutes les pensions à ce que les
cotisations permettent de payer. Le modèle le calcule mais ne l'applique
jamais, et chaque système a le sien. Un facteur commun laisserait ces cases inchangées, une case
étant déjà un rapport de deux pensions. Mais il y a quatre coefficients, un par
système : les ramener chacun à SON équilibre déplacerait les écarts, de ${g.nombre(deplacement * 100, 0)}
points en médiane sur les ${cases} cases de cette grille, et bien plus sur les
générations déjà liquidées, où la proposition encaisse plusieurs fois ce
qu'elle verse. Le simulateur montre, carrière par carrière, ce que les recettes
de chaque système paient de la pension qu'il promet.
${lectureReglageProposition(reglage)}
<a href="${g.lien("/cout", "cout-equilibre")}" data-vers="cout-equilibre">La page Coût le
chiffre</a>.`)}</div>

<div class="fiches reperes">${reperes}</div>

<p class="discret">Les systèmes 2 et 3 sont des contrefactuels : ils mesurent
ce que déplace chaque ingrédient de <a href="${g.lien("/")}">la proposition</a>,
la part patronale, puis le taux unique. Le modèle calcule aussi deux variantes
qui conservent les droits acquis à la bascule ; le site ne les compare pas.</p>
<fieldset class="onglets"><legend>Système affiché</legend>${onglets}</fieldset>
<div class="panneaux">${panneaux}</div>
<p class="discret">« Aujourd'hui » n'est pas un point fixe : le système actuel
manque déjà de ${g.pourcentage(-comptes.solde(obs), false, 2)} du PIB en ${obs},
${enMilliards(comptes, -comptes.solde(obs), obs)}, et le Conseil d'orientation
des retraites projette qu'il en manquera
${g.pourcentage(-comptes.solde(horizon), false, 2)} en ${horizon},
${enMilliards(comptes, -comptes.solde(horizon), horizon)}${auPib(comptes, horizon)}.
Le choix réel se joue entre le notionnel et un système
qui dérive ; le système stable, lui, n'existe pas.</p>

<p class="actions"><a class="bouton" href="${g.lien("/simuler")}">Calculer sur ma
carrière</a><a href="${g.lien("/methode")}">Comment c'est calculé</a></p>

${g.tranche(`<h2>Pour aller plus loin</h2>

${depliantCas}
${depliantPublicPrive}
${depliantAges}
${echecs}`, true)}
`;
}

// Bandes du graphique par système : les six plus lourdes gardent leur couleur,
// le reste de la répartition est réuni, et ce qui n'en relève pas forme la
// dernière bande. Huit bandes se lisent ; treize ne se lisent plus.
const BANDES_COUT = [
  ["regime_general", "var(--serie-1)"],
  ["agirc_arrco", "var(--serie-2)"],
  ["fonction_publique_etat", "var(--serie-3)"],
  ["regimes_speciaux", "var(--serie-4)"],
  ["exploitants_agricoles", "var(--serie-5)"],
  ["professions_liberales", "var(--serie-6)"],
];

// Couleur de chacun des quatre systèmes — les mêmes que sur la page de
// résultats, pour qu'un lecteur qui passe de l'une à l'autre les reconnaisse.
const COULEURS_SCENARIOS = {
  actuel: "var(--actuel)",
  notionnel_retroactif: "var(--retroactif)",
  notionnel_retroactif_employeur: "var(--retroactif-employeur)",
  notionnel_liberal: "var(--liberal)",
};

/** Un montant en millions d'euros, écrit en milliards. */
export function milliards(millions, decimales = 0) {
  return `${g.nombre(millions / 1000, decimales)} Md €`;
}

/**
 * Le PIB, en millions d'euros, qui dit en euros une part du PIB de `annee`.
 *
 * UNE PART DU PIB SE DIT AUSSI EN EUROS, partout sur le site : tout le monde
 * n'a pas le PIB pour repère, tout le monde en a un pour « soixante-dix
 * milliards ». La règle est la même d'un bout à l'autre, pour que deux montants
 * de deux pages se comparent :
 *
 * - une année dont l'INSEE publie le PIB est convertie au PIB de cette
 *   année-là : c'est ce qui a réellement été versé, encaissé ou dû ;
 * - une année projetée est convertie au PIB de la DERNIÈRE année publiée : la
 *   même part de l'économie d'aujourd'hui, et la page l'écrit — « au PIB de
 *   2025 ». Un PIB de 2070 serait une hypothèse de croissance déguisée en
 *   observation, et des euros de 2070 gonfleraient de toute l'inflation d'ici
 *   là les montants lointains. C'est la règle que le tableau poste par poste et
 *   le simulateur suivaient déjà.
 *
 * Seule la trajectoire y échappe, dans le dépliant des quatre systèmes : elle
 * est tenue en euros constants depuis toujours, ses tableaux le disent, et ses
 * milliards sont la part de PIB du COR multipliée par le PIB projeté.
 */
export function pibDeConversion(comptes, annee) {
  return comptes.pib.valeur(Math.min(annee, comptes.pib.derniereAnnee));
}

/** Une part du PIB de `annee`, en milliards. */
function enMilliards(comptes, part, annee, signe = false) {
  return g.milliards(part * pibDeConversion(comptes, annee), signe);
}

/** « 14,1 % · 422 Md € » : une part du PIB, et ce qu'elle vaut en milliards. */
export function partEtMilliards(part, millions, decimales = 1, signe = false) {
  return `${g.pourcentage(part, signe, decimales)} · ${g.milliards(millions, signe)}`;
}

/** « au PIB de 2025 » pour une année projetée ; rien pour une année publiée. */
function auPib(comptes, annee) {
  const derniere = comptes.pib.derniereAnnee;
  return annee > derniere ? ` au PIB de ${derniere}` : "";
}

/** Des points de PIB CITÉS — 2,4 et non 0,024 —, en milliards. */
function pointsEnMilliards(comptes, points, annee = null) {
  const millesime = annee === null ? comptes.pib.derniereAnnee : annee;
  return enMilliards(comptes, points / 100, millesime);
}

/** Le PIB de conversion de chaque année d'un graphique en part du PIB. */
function pibDesAnnees(comptes, annees) {
  return annees.map((annee) => pibDeConversion(comptes, annee));
}
/**
 * Ce que la retraite coûte, d'où vient l'argent, et ce qui manque.
 *
 * CETTE PAGE S'ADRESSE À QUELQU'UN QUI N'A PAS FAIT D'ÉCONOMIE ET QUI N'A PAS LE
 * TEMPS. C'est une contrainte de construction, pas un vœu, et elle décide de
 * tout ce qui suit :
 *
 *  * **Une question par carte, une réponse par carte**, en deux phrases courtes,
 *    avant le tracé. La carte se télécharge en image, signée, pour être postée.
 *  * **Deux graphiques, et pas un de plus.** Les trois qui traçaient une part du
 *    PIB dans le temps — l'histoire depuis 1959, le bilan jusqu'en 2070, l'effet
 *    de la réforme — n'en font plus qu'un : ils répondaient à la même question
 *    sur trois fenêtres. La troisième carte n'en est pas un de plus : ses deux
 *    schémas de Sankey montrent une seule année, et qui paie quoi — voir
 *    `coutCarteFlux`.
 *  * **Tout le reste est replié.** Rien n'est retiré — une page qui ne peut pas
 *    se justifier n'est pas honnête —, mais rien n'oblige à le traverser. Les
 *    cascades de `coutDetailCascade` en sont : elles font le pont du système
 *    actuel à la proposition, et ce pont se lit APRÈS le résultat.
 *  * **Les phrases sont courtes**, et les mots de spécialiste portent leur
 *    définition, ouvrable sur place.
 *
 * LE PÉRIMÈTRE DU GRAPHIQUE DE TÊTE EST CELUI DU COR : c'est le seul jeu de
 * comptes où les dépenses ET les ressources du même ensemble de régimes soient
 * publiées sous la même convention. Le modèle n'y intervient que par un RAPPORT
 * sans dimension, jamais par un niveau.
 *
 * LA COURBE D'AVANT 2002 VIENT D'AILLEURS, et c'est pourquoi elle s'arrête là où
 * celle du COR commence : un demi-point de PIB les sépare, celui de la
 * dépendance et de l'épargne retraite. Le décrochement se voit, et c'est bien
 * ainsi — le masquer collerait deux séries qui ne mesurent pas la même chose.
 */
function cout(contexte, regards = null) {
  const comptes = contexte.comptes();
  const c = contexte.cout();
  const solde = c.solde;
  const depenses = contexte.depenses();
  const bascule = contexte.base.annee_bascule;

  const obs = solde.derniereAnneeObservee;
  const observe = solde.annee(obs);
  const horizon = solde.annee(solde.derniereAnnee);
  const effectifs = contexte.simulateur().effectifs;
  // La dernière année que la DREES publie, et non celle du compte : le nombre
  // de retraités n'a pas la même fenêtre que les comptes du COR, et inventer un
  // effectif pour l'année manquante ne vaudrait rien.
  const anneeEffectifs = effectifs.serie("tous_regimes").derniereAnnee;
  const retraites = effectifs.effectif("tous_regimes", anneeEffectifs);

  // -- les trois chiffres d'ouverture --------------------------------------
  //
  // Ce qu'on emporte si on ne lit rien d'autre. En EUROS et non en part de
  // PIB : une part de PIB ne parle qu'à qui sait déjà ce qu'est le PIB, et
  // c'est précisément le lecteur que cette page ne suppose pas.
  const manque = -observe.soldeMeur("actuel");
  const partManquante = -observe.solde("actuel") / observe.depense("actuel");
  const reperes = g.fiche(
    `Versé aux retraités en ${obs}`,
    milliards(observe.depenseMeur("actuel"), 0),
    `à ${g.nombre(retraites / 1e6, 1)} millions de personnes`,
  ) + g.fiche(
    "Encaissé pour le payer",
    milliards(observe.ressourcesMeur(), 0),
    "cotisations et impôts",
  ) + g.fiche(
    manque > 0 ? "Manquant" : "Reste",
    milliards(Math.abs(manque), 1),
    `${g.pourcentage(Math.abs(partManquante), false, 1)} de la facture`,
  );

  // -- le graphique de tête : cent onze ans en un seul cadre ----------------
  //
  // Il en remplace trois. Les fenêtres se recouvraient — 1959-2024 pour
  // l'histoire, 2002-2070 pour le bilan, 2025-2070 pour la réforme — et la même
  // grandeur y était tracée trois fois, à trois échelles différentes. Les séries
  // ne se recouvrent pas, elles : chacune vaut `null` hors de la plage que sa
  // source publie, et la courbe s'y interrompt plutôt que de prolonger une
  // mesure que personne n'a faite.
  const anneesToutes = [];
  for (let a = c.premiereAnnee; a <= solde.derniereAnnee; a += 1) {
    anneesToutes.push(a);
  }
  const rang = new Map(anneesToutes.map((annee, position) => [annee, position]));

  const serie = (libelle, couleur, valeurs, tirets = false, glose = "") => {
    const colonne = anneesToutes.map(() => null);
    for (const [annee, valeur] of valeurs) { colonne[rang.get(annee)] = valeur; }
    return new g.Serie(libelle, colonne, couleur, tirets, glose);
  };

  // Avant 2002, le COR n'a rien : c'est la DREES qui porte l'histoire, sur un
  // périmètre un peu plus large. La courbe s'arrête à 2001, là où l'autre
  // commence, et le décrochement entre les deux se voit — il vaut le demi-point
  // que les deux comptes ne comptent pas pareil.
  const avant = [];
  for (let a = c.premiereAnnee; a < solde.premiereAnnee; a += 1) {
    avant.push([a, depenses.partPib(a) * 100]);
  }
  const sortie = solde.annees.map((ligne) => [ligne.annee, ligne.depense("actuel") * 100]);
  const entree = solde.annees.map((ligne) => [ligne.annee, ligne.ressources * 100]);
  // La troisième courbe est LA PROPOSITION, et non plus une variante que le
  // site ne compare plus. Elle ne commence qu'à la bascule — non parce qu'elle
  // ne changerait rien avant, elle est rétroactive et change tout, mais parce
  // que c'est de là que la décision se prend. Pas à l'année observée non
  // plus : l'année d'avant la bascule, la proposition n'est pas encore
  // appliquée, son point est celui du système actuel, et la courbe faisait un
  // à-pic qui ne mesurait rien.
  const reforme = "notionnel_liberal";
  const departReforme = Math.max(obs, bascule);
  const apres = solde.annees.filter((ligne) => ligne.annee >= departReforme)
    .map((ligne) => [ligne.annee, ligne.depense(reforme) * 100]);
  // Et ce qu'elle encaisserait : 18 % sur les revenus d'activité, sans la
  // contribution d'équilibre de l'État ni ce que la CNAF et le fonds de
  // solidarité vieillesse versent pour des droits qu'elle ne sert plus. Deux courbes pour la proposition
  // comme pour le système actuel, sinon on ne voit qu'une moitié de son
  // compte : ce qu'elle coûte, jamais ce qu'elle rapporte.
  const encaisse = solde.annees.filter((ligne) => ligne.annee >= departReforme)
    .map((ligne) => [ligne.annee, ligne.ressourcesDe(reforme) * 100]);
  const tauxLiberal = contexte.simulateur().parametres.taux_cotisation_liberal;

  // L'ordre est celui de la lecture, de gauche à droite : la légende se
  // parcourt alors dans l'ordre où l'œil rencontre les courbes.
  const courbes = [
    serie(`Avant ${solde.premiereAnnee}`, "var(--serie-1)", avant, false,
      "autre source, périmètre un peu plus large"),
    serie("Ce qui sort : les pensions versées", "var(--serie-2)", sortie),
    serie("Ce qui rentre : cotisations et impôts", "var(--serie-5)", entree),
    // La glose porte ce que la courbe NE porte PAS : la garantie vieillesse
    // est financée par l'impôt, hors du compte des cotisants, et elle est donc
    // absente des deux courbes jaunes comme elle est absente du solde.
    serie(`Ce que coûterait notre proposition, dès ${bascule}`,
      "var(--liberal)", apres, true,
      "hors garantie vieillesse"),
    serie("Ce qu'elle encaisserait", "var(--liberal)", encaisse, false,
      `${g.pourcentage(tauxLiberal, false, 0)} sur les `
      + "revenus d'activité, sans la contribution de l'État"),
  ];
  const bilan = g.graphique(
    "Ce que la retraite verse et ce qu'elle encaisse, de "
    + `${c.premiereAnnee} à ${solde.derniereAnnee}, en part du PIB`,
    anneesToutes, courbes, "% du PIB", false, 0, true, obs, "projection", [],
    "Année", [2, 1], "L'écart : vert s'il en reste, rouge s'il en manque",
    // L'axe gradue de quatre en quatre ; les chiffres, eux, portent le dixième.
    // Sans lui, l'écart entre les deux courbes — un point et demi de PIB, tout
    // le sujet de la carte — se lirait « 14 » contre « 13 ».
    1,
    // LE MÊME AXE SOUS TOUS LES SCÉNARIOS. C'est la seule carte du site qu'un
    // réglage redessine ET qu'on lit en comparant deux réglages : l'écart
    // entre les deux courbes EST son sujet. Un axe qui suit ses données le
    // rendait incomparable. Le plafond est celui de la variante la plus
    // dépensière, lu et non écrit.
    depenseMaximaleToutesVariantes(contexte.paquet) * 100,
    // Chaque point se lit aussi en milliards, au survol et dans le tableau.
    pibDesAnnees(comptes, anneesToutes),
  );
  const equilibre = solde.premiereAnneeEquilibree(reforme);
  // L'étalon des années projetées, dit sous la carte : ce que vaut un point.
  // Dans une bulle et non dans la phrase : la carte est au plafond de son
  // budget de lecture, et la lecture au survol montre déjà les milliards — la
  // bulle dit seulement lesquels.
  const anneePib = comptes.pib.derniereAnnee;
  const pointDePib = milliards(comptes.pib.valeur(anneePib) / 100, 1);
  const enMilliardsBulle = g.bulle(
    "Et en milliards d'euros ?",
    "Pointez une année : chaque part s'y lit aussi en milliards d'euros, "
    + `ceux de l'année jusqu'en ${anneePib}, puis la même part du PIB de `
    + `${anneePib}, où un point vaut ${pointDePib}.`,
  );
  // « en 2043 » et « jamais » ne se branchent pas au même endroit de la
  // phrase : l'un complète le verbe, l'autre le nie, et le repli posé sur le
  // seul millésime donnait « les comptes se rééquilibrent en jamais ».
  // « Durablement » : l'année est celle d'où le solde ne redevient plus
  // négatif, et la courbe peut montrer avant elle un excédent isolé (2029
  // pour la proposition, au 21 novembre 2026).
  const retourEquilibre = equilibre
    ? `les comptes se rééquilibrent durablement en ${equilibre}`
    : "les comptes ne se rééquilibrent jamais";

  // -- le second graphique : d'où vient l'argent ---------------------------
  const anneesVentilees = comptes.anneesVentilees();
  const premiereVentilee = anneesVentilees[0];
  const derniereVentilee = anneesVentilees[anneesVentilees.length - 1];
  const bandes = GROUPES.map((groupe) => new g.Serie(
    groupe.libelle,
    anneesVentilees.map((annee) => comptes.ressourceGroupe(groupe.code, annee) * 100),
    groupe.couleur,
  ));
  const provenance = g.graphique(
    "D'où viennent les ressources du système de retraite, de "
    + `${premiereVentilee} à ${derniereVentilee}, en part du PIB`,
    anneesVentilees, bandes, "% du PIB", true, 0, true, null, "", [], "Année",
    null, "", 1, 0.0, pibDesAnnees(comptes, anneesVentilees),
  );
  const partSalaires = comptes.partGroupe("salaires", derniereVentilee);
  const partImpotsDebut = comptes.partGroupe("impots", premiereVentilee);
  const partImpotsFin = comptes.partGroupe("impots", derniereVentilee);

  // -- les deux cartes -----------------------------------------------------
  const carteBilan = g.cle(
    "La retraite coûte-t-elle plus qu'elle ne rapporte ?",
    `Oui, un peu : ${milliards(Math.abs(manque), 1)} de trop en ${obs}.
<strong>L'écart va se creuser</strong> : en ${solde.derniereAnnee} il
manquerait
${g.pourcentage(Math.abs(horizon.solde("actuel") / horizon.depense("actuel")), false, 0)}
de la facture. En comptes notionnels dès ${bascule}, ${retourEquilibre}.${bulleHypothesesCout()}`,
    bilan,
    `Sources : DREES jusqu'en ${solde.premiereAnnee - 1}, Conseil
d'orientation des retraites ensuite — c'est lui qui projette, pas nous. En
${g.terme("part du PIB")} : sur 100 € produits en France, combien vont aux
retraites.${enMilliardsBulle}`,
    "cout-bilan",
  );

  const carteProvenance = g.cle(
    "Qui paie ?",
    `Les salaires, pour ${g.pourcentage(partSalaires, false, 0)} :
c'est ce qui est prélevé sur chaque fiche de paie. Le reste vient surtout de
l'impôt, et <strong>cette part a doublé en vingt ans</strong> :

${g.pourcentage(partImpotsDebut, false, 0)} en ${premiereVentilee},
${g.pourcentage(partImpotsFin, false, 0)} en ${derniereVentilee}.`,
    provenance + g.depliant(
      "Ce que contient chaque part",
      g.gloses(GROUPES.map((groupe) => [groupe.libelle, groupe.code === "impots"
        ? `${groupe.explication} ${phraseFsv(comptes)}` : groupe.explication])),
    ),
    `Source : Conseil d'orientation des retraites. Ce détail n'est publié
que de ${premiereVentilee} à ${derniereVentilee}.`,
    "cout-provenance",
  );

  // -- la troisième carte : qui paie quoi ------------------------------------
  //
  // Son année se choisit, comme celle de la cascade : `regards` la porte.
  const carteFlux = coutCarteFlux(contexte, regards);

  // Le détail est rendu AVANT le gabarit final : c'est de lui, et des trois
  // cartes, que le plan de la page se déduit.
  // -- ce que personne n'a cotisé -------------------------------------------
  //
  // UN CHIFFRE, ET SON DÉNOMINATEUR AVEC LUI. La part des avantages non
  // contributifs se lit sur le risque vieillesse-survie des comptes de la
  // protection sociale, à la dernière année que la DREES publie ; les trois
  // chiffres d'ouverture sont ceux du COR, à une autre année, sur un compte
  // plus étroit. La phrase porte donc son propre total, et dit qu'il n'est
  // pas celui des cartes. Le détail par famille est dans le dépliant des
  // dépenses, sur ce même total, et le dispositif par dispositif sur la page
  // Avantages.
  const avantages = contexte.avantages().derniere;
  let nonCotise = "";
  if (avantages && avantages.observee > 0) {
    nonCotise = `
<div class="note"><strong>Ce que personne n'a cotisé.</strong> Réversion,
minima, trimestres pour enfants : ${milliards(avantages.gratuit, 1)} en
${avantages.annee}, soit
${g.pourcentage(avantages.gratuit / avantages.observee, false, 1)} de la
dépense vieillesse-survie (${milliards(avantages.observee, 1)}, un périmètre
plus large que les cartes).
<a href="${g.lien("/avantages")}">Le détail, dispositif par dispositif</a>.</div>
`;
  }

  const detail = [
    coutDetailDepense(contexte),
    coutDetailRessources(contexte),
    coutDetailTransferts(contexte),
    coutDetailScenarios(contexte),
    coutDetailEsperanceVie(contexte),
    coutDetailDemographie(contexte),
    coutDetailCascade(contexte, regards),
    coutDetailEquilibre(contexte, regards),
    coutDetailPostes(contexte),
    coutDetailDette(contexte),
    coutDetailBilanCompte(contexte),
    coutDetailFrise(contexte),
    coutDetailGarantie(contexte),
    coutDetailCapitalisation(contexte),
    coutDetailPoids(contexte),
    coutDetailSources(contexte),
    coutDetailLimites(contexte),
  ].join("");
  const plan = g.plan(carteBilan + carteProvenance + carteFlux + detail, "/cout");

  const tete = g.affiche(
    "Le coût",
    'Ce qui rentre, ce qui sort, '
    + '<span class="cle-texte">ce qui manque.</span>',
    "Vos cotisations ne sont pas mises de côté : elles paient tout de suite "
    + "les pensions des retraités d'aujourd'hui.",
  );

  return `
${tete}

<div class="note resume"><strong>En clair.</strong> En ${obs}, les retraites
ont coûté un peu plus qu'elles n'ont rapporté. L'argent vient surtout des
cotisations, et de plus en plus de l'impôt. Sans rien changer, il manquerait
${g.pourcentage(Math.abs(horizon.solde("actuel") / horizon.depense("actuel")), false, 0)}
de la facture en ${solde.derniereAnnee}. Notre compte ne dépenserait pas moins :
il verserait le même argent, partagé autrement, et s'ajusterait chaque année au
lieu d'attendre une réforme.</div>

<div class="fiches reperes">${reperes}</div>

${plan}

${carteBilan}

${carteProvenance}

${carteFlux}
${nonCotise}
<div class="note"><strong>Dépenser moins n'est pas économiser.</strong> Notre
compte ne laisse pas d'argent
dormir : il remonte les pensions jusqu'à l'équilibre. La courbe en pointillés
ne dit donc pas « on dépenserait moins ». Elle dit : <em>avec le même argent,
on servirait autant, mais réparti autrement entre les carrières</em>.</div>

<div class="carte-appel">
<h2>Et pour vous ?</h2>
<p>Tout cela est un total national. Ce que chaque règle donne sur votre
carrière se calcule en quelques secondes, dans votre navigateur.</p>
<p class="actions"><a class="bouton" href="${g.lien("/simuler")}">Calculer ma
retraite</a><a class="bouton clair" href="${g.lien("/cas-types")}">Voir treize
carrières types</a></p>
</div>

${g.tranche(`<h2>Pour aller plus loin</h2>

${detail}`, true)}
`;
}

/** Le détail de la dépense : en euros, puis système par système. */
/**
 * La couleur de chaque famille de l'inventaire, dans l'ordre où le comptage les
 * empile. Les écarts structurels n'y sont pas : ils ne sont pas des
 * dispositifs, ils ne se comptent pas avec eux, et l'inventaire le dit.
 */
const COULEURS_FAMILLES = [
  ["age_et_bonifications", "var(--serie-2)"],
  ["droits_familiaux", "var(--serie-3)"],
  ["minima_de_pension", "var(--serie-4)"],
  ["droits_derives", "var(--serie-5)"],
  ["periodes_non_cotisees", "var(--serie-6)"],
  ["autres_avantages", "var(--serie-7)"],
];

/** Les couleurs des lignes de coût, dans l'ordre de la légende. */
const COULEURS_LIGNES = [
  "var(--serie-2)", "var(--serie-3)", "var(--serie-4)", "var(--serie-5)",
  "var(--serie-6)", "var(--serie-7)", "var(--serie-8)", "var(--serie-9)",
  "var(--serie-1)",
];

/** La couleur de chaque motif de départ anticipé. */
const COULEURS_MOTIFS = {
  regime_special: "var(--serie-2)",
  classement: "var(--serie-4)",
  carriere_longue: "var(--serie-5)",
};

/** Ce que chacun des quatre états du modèle veut dire, en français courant. */
const LIBELLES_ETATS = {
  chiffre: "calculé, chiffré",
  integre: "calculé, chiffré à part",
  declare: "déclaré, pas encore calculé",
  absent: "pas encore calculé",
};

/**
 * Tous les avantages non contributifs, depuis quand, et ce qu'ils coûtent.
 *
 * CETTE PAGE RÉPOND À UNE QUESTION QU'ON POSE SOUVENT SANS Y RÉPONDRE :
 * pourquoi les pensions d'aujourd'hui dépassent-elles ce que les gens ont
 * cotisé ? Une partie de la réponse tient en une liste, et cette liste
 * n'existait nulle part — pas même dans ce dépôt, qui en portait trois
 * partielles et discordantes.
 *
 * TROIS GRAPHIQUES, ET ILS N'ONT PAS LE MÊME STATUT. C'est la contrainte de
 * construction de cette page, et elle décide de l'ordre :
 *
 * - Le premier est une DONNÉE. Combien de dispositifs non contributifs
 *   existent chaque année, par famille. Rien n'y est calculé : chaque barre
 *   est la somme des lignes de l'inventaire dont la date de création est
 *   passée et la date de fin ne l'est pas. Il est donc exact, et c'est
 *   pourquoi il mène.
 * - Le deuxième est une MESURE, et un plancher très bas. Ce que coûtent les
 *   dispositifs que le modèle sait chiffrer. La grille de cas types n'est pas
 *   une population — un seul de ses treize cas types a des enfants, aucun ne
 *   connaît le chômage —, et le chiffre vaut 3 % de la dépense là où le COR
 *   chiffre les droits de solidarité à « de l'ordre d'un cinquième ». La carte
 *   le dit avant de montrer la courbe, et non après.
 * - Le troisième mesure autre chose, et c'est le résultat le moins attendu :
 *   les annuités servies avant l'âge légal. Un avantage d'âge agit deux fois —
 *   sur le montant, et sur la durée —, et la seconde pèse bien plus que la
 *   première : le rapport, qui a valu quinze, se compte plus bas. La décote
 *   étant plafonnée à vingt trimestres, l'agent parti cinq ans trop tôt et
 *   l'agent parti à l'heure butent sur le même plafond : le montant ne sait
 *   pas les distinguer, la durée le sait.
 *
 * LA LISTE ENTIÈRE EST DANS LA PAGE, repliée, avec pour chaque ligne sa base
 * légale et l'état du modèle à son égard. Une page qui ne peut pas se
 * justifier n'est pas honnête, et celle-ci affirme qu'il en existe plus de
 * quarante : elle doit pouvoir les nommer.
 */
/**
 * Les deux départs que la page compare pour dire ce que le classement ajoute :
 * le cas type actif, et la même carrière déclassée, partis au même âge, pour
 * deux générations. Le Python les simule une fois, sous la référence, et la
 * table figée les porte (`classement`, `scripts/construire_donnees.py`) : la
 * page les choisit ici, et n'en simule plus aucun.
 */
export const CLASSEMENT_COMPARE = Object.freeze({
  cas: "fonctionnaire_actif",
  age: 57,
  declassement: "fonctionnaire_territorial_hospitalier",
  generations: Object.freeze([1960, 1965]),
});

/**
 * Ce que le classement ajoute, par an, à la pension d'un agent parti à 57 ans.
 *
 * Le cas type actif contre la même carrière déclassée, au même âge : la décote
 * plafonnée à vingt trimestres rattrape presque tout l'écart d'âge, et ce qui
 * reste est ce que le montant sait dire de l'avantage. Ce chiffre était écrit
 * en dur dans la page — 825 € pour 1960, 102 € pour 1965 — et avait dérivé
 * sans que rien ne le dise ; il est calculé depuis le 22 septembre 2026, et lu
 * dans la table figée depuis le 11 octobre.
 */
function ecartPlafondDecote(contexte, generation) {
  const [actif, declasse] = contexte.agregats().classement.departs(generation);
  return actif.pensionAnnuelle - declasse.pensionAnnuelle;
}

/**
 * De combien le classement abaisse la durée requise, au même départ.
 *
 * Les deux mêmes carrières que `ecartPlafondDecote`. Un droit ouvert avant
 * soixante ans se voit opposer la durée de la génération qui a soixante ans
 * cette année-là (L. 13, III, du code des pensions), et non celle de l'agent :
 * l'écart n'est donc pas fixe, et la phrase le disait « d'un trimestre » pour
 * la génération 1965, qui en perd quatre depuis que le modèle lit cette règle
 * (23 septembre 2026). Il se calcule.
 */
function ecartDureeClassement(contexte, generation) {
  const [actif, declasse] = contexte.agregats().classement.departs(generation);
  const ecart = declasse.trimestresRequis - actif.trimestresRequis;
  return ecart === 1 ? "d'un trimestre" : `de ${ecart} trimestres`;
}

function avantages(contexte, regards = null) {
  const inventaire = contexte.inventaireAvantages();
  const c = contexte.avantages();
  const derniere = c.derniere;
  // CE QUE LA PAGE ANNONCE EST CE QUE SON TABLEAU MONTRE : les dispositifs qui
  // PORTENT un chiffre, et non ceux que le modèle SAIT chiffrer. Ce n'est pas
  // la même chose : un avantage éteint, ou que nul cas type ne porte, se mesure
  // très bien et vaut zéro. Annoncer les seconds au-dessus d'un tableau qui
  // montre les premiers, c'était promettre vingt-deux cases pleines et en
  // donner quinze.
  const total = inventaire.avantages.length;
  const chiffres = inventaire.avantages.filter(
    (avantage) => c.derniere
      && c.derniere.lignes[avantage.ligne_cascade || avantage.code],
  ).length;

  // -- premier graphique : combien existent, et depuis quand ---------------
  //
  // Les bornes sont LUES et non écrites : ajouter à l'inventaire un dispositif
  // plus ancien doit déplacer le bord du cadre, et pas seulement une ligne de
  // tableau.
  const dispositifs = inventaire.avantages.filter(
    (a) => a.famille !== "ecarts_structurels",
  );
  const premiereFrise = Math.min(...dispositifs.map((a) => a.creation));
  const derniereFrise = contexte.base.annee_courante;
  const anneesFrise = [];
  for (let annee = premiereFrise; annee <= derniereFrise; annee += 1) {
    anneesFrise.push(annee);
  }
  const familles = {};
  for (const famille of inventaire.familles) familles[famille.code] = famille.libelle;
  const bandes = COULEURS_FAMILLES.map(([code, couleur]) => new g.Serie(
    familles[code],
    anneesFrise.map((annee) => dispositifs.filter(
      (a) => a.famille === code && a.creation <= annee
        && (a.fin === null || a.fin >= annee),
    ).length),
    couleur,
  ));
  const enVigueur = bandes.reduce(
    (somme, bande) => somme + bande.valeurs[bande.valeurs.length - 1], 0,
  );
  const frise = g.graphique(
    `Nombre d'avantages non contributifs en vigueur chaque année, par famille, `
    + `de ${premiereFrise} à ${derniereFrise}`,
    anneesFrise, bandes, "dispositifs", true,
  );

  // -- les trois chiffres d'ouverture --------------------------------------
  const reperes = g.fiche(
    "Avantages non contributifs recensés",
    String(total),
    "du minimum vieillesse à la bonification du cinquième",
  ) + g.fiche(
    "Ce que le modèle sait en chiffrer",
    milliards(derniere.gratuit, 1),
    `${chiffres} d'entre eux, en ${derniere.annee}`,
  ) + g.fiche(
    "Servi avant l'âge légal",
    milliards(derniere.anticipee, 1),
    `${g.pourcentage(derniere.anticipee / derniere.observee, false, 1)} de la dépense`,
  );

  // -- deuxième graphique : ce qu'ils coûtent ------------------------------
  // LA FENÊTRE EST CELLE OÙ TOUTES LES LIGNES SONT PUBLIÉES, et non celle de
  // la plus ancienne. Les lignes que le modèle REFAIT existent dès qu'il sert
  // une pension, en 1959 ; celles qu'il LIT commencent le jour où leur
  // producteur les publie, et pas avant. Les empiler hors de leur fenêtre
  // commune dessinerait une falaise — de vingt-cinq milliards en 2004, tant que
  // la réversion était la seule ligne lue ; de quarante milliards en 2020,
  // depuis que d'autres l'ont rejointe —, et le lecteur y verrait une explosion
  // de la dépense là où il n'y a qu'un début de publication.
  //
  // La fenêtre se CALCULE au lieu de s'écrire : elle est l'intersection des
  // fenêtres de publication des lignes LUES — 2004 pour la réversion, 2020
  // pour les sous-postes des comptes de la protection sociale. Elle est donc
  // courte, cinq points, et c'est le prix de l'honnêteté : calculée sur la
  // seule réversion tant que celle-ci était la seule ligne lue, elle s'est
  // resserrée d'elle-même le jour où huit postes publiés l'ont rejointe.
  // L'HISTOIRE LONGUE N'EST PAS PERDUE : le premier graphique de la page compte
  // les dispositifs depuis 1800, et la commande d'analyse du dépôt imprime les
  // lignes calculées depuis 1959 — un minimum vieillesse qui pesait le tiers de
  // la dépense en 1960 et qui s'est éteint depuis.
  const anneesCout = c.annees.map((ligne) => ligne.annee);
  const lues = c.lignesLues.filter((ligne) => c.lignes.includes(ligne));
  const fenetre = c.annees.filter(
    (ligne) => lues.every((lue) => ligne.lignes[lue] !== undefined));
  const anneesPubliees = fenetre.map((ligne) => ligne.annee);
  // LE TRACÉ EMPILE LES FAMILLES, PAS LES LIGNES. Quinze lignes pour neuf
  // couleurs, c'est six bandes qui portent la couleur d'une autre : une légende
  // qu'on ne peut pas suivre, et les six plus petites tiennent de toute façon
  // dans l'épaisseur du trait. Les familles sont le découpage que l'inventaire
  // porte lui-même, et celui des tableaux qui suivent ; elles sont sept, la
  // palette en a neuf, et le détail ligne à ligne est juste en dessous. Une
  // ligne sans famille — il ne devrait pas y en avoir — serait tue plutôt que
  // rangée au hasard.
  const parFamille = new Map();
  for (const ligne of c.lignes) {
    const famille = inventaire.familleDeLigne(ligne);
    if (famille === null) continue;
    if (!parFamille.has(famille)) parFamille.set(famille, new Map());
    const cumul = parFamille.get(famille);
    for (const annee of fenetre) {
      cumul.set(annee.annee,
        (cumul.get(annee.annee) || 0) + (annee.lignes[ligne] || 0));
    }
  }
  const ordonnees = inventaire.familles
    .filter((f) => [...(parFamille.get(f.code) || new Map()).values()]
      .some((v) => v))
    .sort((a, b) => (parFamille.get(b.code).get(derniere.annee) || 0)
      - (parFamille.get(a.code).get(derniere.annee) || 0));
  const couts = [...ordonnees].reverse().map((famille, rang) => new g.Serie(
    famille.libelle,
    fenetre.map((annee) => (parFamille.get(famille.code).get(annee.annee) || 0) / 1000),
    COULEURS_LIGNES[rang % COULEURS_LIGNES.length],
  ));
  const reversion = derniere.lignes.reversion || 0;
  const courbeCout = anneesPubliees.length === 0 ? "" : g.graphique(
    `Coût des avantages non contributifs que l'on sait chiffrer, par `
    + `famille, de ${anneesPubliees[0]} à ${anneesPubliees[anneesPubliees.length - 1]}`,
    anneesPubliees, couts, "Md€ courants", true, 0, true, null, "", [], "Année",
    null, "", 1,
  );

  // -- graphique long : le modèle seul, sur toute sa longueur --------------
  //
  // LE TRACÉ PRÉCÉDENT EST JUSTE MAIS COURT, celui-ci est long mais étroit, et
  // aucun des deux ne peut être les deux à la fois. Les postes publiés donnent
  // le bon NIVEAU sur cinq ans ; le modèle donne la bonne FORME sur
  // soixante-six, parce qu'il calcule la même chose de la même façon depuis la
  // première pension servie. Les mêler dans une seule ligne, c'était le défaut
  // que le minimum vieillesse portait : 0,02 milliard en 2019 par le modèle,
  // 4,01 en 2020 par les comptes.
  //
  // Les deux séries ne s'additionnent donc jamais et ne se comparent pas terme
  // à terme : `modele` porte les lignes calculées, `lignes` le meilleur chiffre
  // disponible. La carte le dit en toutes lettres, parce qu'un lecteur qui
  // verrait 3,1 % ici et 22,1 % au-dessus conclurait que les avantages ont
  // fondu, quand c'est le champ de la mesure qui change.
  const anneesModele = c.annees.map((a) => a.annee);
  const famillesModele = new Map();
  for (const ligne of c.lignesModele) {
    const famille = inventaire.familleDeLigne(ligne);
    if (famille === null) continue;
    if (!famillesModele.has(famille)) famillesModele.set(famille, new Map());
    const cumul = famillesModele.get(famille);
    for (const a of c.annees) {
      cumul.set(a.annee, (cumul.get(a.annee) || 0) + (a.modele[ligne] || 0));
    }
  }
  const finModele = anneesModele[anneesModele.length - 1];
  const ordreModele = inventaire.familles
    .filter((f) => [...(famillesModele.get(f.code) || new Map()).values()].some((v) => v))
    .sort((x, y) => (famillesModele.get(y.code).get(finModele) || 0)
      - (famillesModele.get(x.code).get(finModele) || 0));
  const bandesModele = [...ordreModele].reverse().map((famille, rang) => new g.Serie(
    famille.libelle,
    anneesModele.map((a) => (famillesModele.get(famille.code).get(a) || 0) / 1000),
    COULEURS_LIGNES[rang % COULEURS_LIGNES.length],
  ));
  const courbeLongue = anneesModele.length === 0 ? "" : g.graphique(
    `Ce que le modèle reconstitue seul, par famille, de `
    + `${anneesModele[0]} à ${finModele}`,
    anneesModele, bandesModele, "Md€ courants", true, 0, true, null, "", [],
    "Année", null, "", 1,
  );
  // La part du minimum vieillesse seul : la pension minimum d'avant 1983, sur
  // la ligne du minimum contributif, entre aussi dans ce que le modèle
  // reconstitue la première année (action 138, étape 6).
  const partDebutModele = c.annees[0].observee
    ? (c.annees[0].modele.minimum_vieillesse || 0) / c.annees[0].observee : 0;
  const partFinModele = derniere.observee
    ? derniere.gratuitModele / derniere.observee : 0;

  // -- troisième graphique : les annuités servies trop tôt -----------------
  const anticipees = c.motifs.map((motif) => new g.Serie(
    c.libellesMotifs[motif],
    c.annees.map((annee) => (annee.anticipees[motif] || 0) / 1000),
    COULEURS_MOTIFS[motif],
  ));
  const courbeAge = g.graphique(
    `Pensions servies avant l'âge légal, par ce qui ouvre le départ, de `
    + `${anneesCout[0]} à ${anneesCout[anneesCout.length - 1]}`,
    anneesCout, anticipees, "Md€ courants", true, 0, true, null, "", [],
    "Année", null, "", 1,
  );

  // Ceux qui se sont éteints sont COMPTÉS. La phrase disait la courbe « ne
  // redescend que trois fois » : elle baisse deux fois, l'un des trois
  // dispositifs éteints l'ayant été l'année où un autre naissait.
  const eteints = dispositifs.filter((a) => a.fin !== null).length;
  const carteFrise = g.cle(
    "Combien d'avantages ne sont pas cotisés ?",
    `<strong>${enVigueur} aujourd'hui, contre un seul en
${premiereFrise}.</strong> Presque aucun n'a jamais été supprimé :
${["un seul", "deux", "trois", "quatre", "cinq"][eteints - 1] ?? eteints} en deux
siècles.`,
    frise,
    `Source : inventaire du dépôt, base légale lue article par article
dans la base LEGI. Ce graphique ne calcule rien : il compte des lignes.`,
    "avantages-frise",
  );

  const carteCout = g.cle(
    "Combien coûtent ceux que l'on sait chiffrer ?",
    `<strong>${milliards(derniere.gratuit, 1)} en ${derniere.annee}, soit
${g.pourcentage(derniere.gratuit / derniere.observee, false, 1)} de la
dépense</strong>, dont ${milliards(reversion, 1)} pour la seule
<strong>réversion</strong>. Le COR chiffre les droits de solidarité à « de
l'ordre d'un cinquième » des retraites : on y est. ${chiffres} des ${total}
dispositifs portent un chiffre ; le tableau ci-dessous dit ce qui manque aux
autres.`,
    courbeCout
    + `<h3>Et depuis ${anneesModele[0]} ?</h3>`
    + `<p class="chapeau">Le tracé ci-dessus est juste mais court : les
comptes ne détaillent leurs postes que depuis ${anneesPubliees[0]}. Celui-ci est
long mais étroit : ${ordreModele.length} familles, calculées de la même façon
d'un bout à l'autre.</p>
<p><strong>Les deux ne s'additionnent pas et ne se comparent pas :</strong>
${g.pourcentage(partFinModele, false, 1)} de la dépense ici,
${g.pourcentage(derniere.gratuit / derniere.observee, false, 1)} au-dessus.
C'est le champ de la mesure qui change.</p>`
    + courbeLongue
    + "<h3>Tous les dispositifs, un par un</h3>"
    + `<p class="chapeau">La dernière famille ne s'additionne pas aux autres :
elle n'est pas faite de dispositifs.</p>`
    + avantagesTableComplete(contexte)
    + g.depliant(
      "Pourquoi ce chiffre est un plancher, et de combien",
      `<p><strong>Les plus grosses lignes sont lues, pas calculées.</strong> La
réversion, le minimum vieillesse, la majoration pour enfants, les pensions
d'orphelin, celles servies pour inaptitude ou invalidité : leur montant vient
des comptes de la protection sociale et de l'enquête annuelle de la DREES
auprès des caisses, poste par poste. Ce sont des comptes de personnes réelles,
et ce sont les chiffres les plus sûrs de la page.</p>
<p><strong>Là où les deux existaient, le poste publié a remplacé la ligne
calculée</strong>, et l'écart entre les deux était énorme. Un seul des treize
cas types de la grille a des enfants (deux, quand le seuil de la majoration
est à trois), et le modèle chiffrait donc à zéro un avantage qui pèse
7,8 milliards. Une grille de cas types sert à <em>comparer</em> des systèmes
sur une même carrière, où les erreurs de niveau s'annulent au dénominateur ; le
coût d'un avantage est un compte de <em>population</em>, et il se lit chez celui
qui compte.</p>
<p><strong>La fenêtre est courte parce que les postes publiés le sont.</strong>
Les lignes calculées remontent à ${c.annees[0].annee} et la réversion à 2004,
mais le tracé s'arrête là où <em>chaque</em> terme est observé. Les empiler plus
tôt dessinerait une falaise de quarante milliards, qui ne serait qu'un début de
publication.</p>
<p><strong>Et la forme longue parle.</strong> Le minimum vieillesse faisait
${g.pourcentage(partDebutModele, false, 0)} de la dépense en
${c.annees[0].annee}, quand il y avait peu de pensions et beaucoup de
vieillards sans droits ; il s'est éteint à mesure que les carrières se
complétaient. La courbe remonte ensuite, à partir des années 1980 : les minima
de pension et les périodes assimilées rattrapent des carrières incomplètes là
où l'on secourait des carrières absentes.</p>
<p><strong>Et ce total reste un plancher.</strong> Les bénéfices de campagne des
militaires, les bonifications de dépaysement et de service aérien, la majoration
de durée au titre du congé parental ne sont ni calculés par le modèle ni isolés
par les comptes ; les départs anticipés pour handicap, que le modèle sert à qui
déclare son incapacité, aucun cas type ne les porte.</p>`,
    ),
    `Sources : pour les lignes lues, les comptes de la protection
sociale de la DREES, sous-postes du risque vieillesse-survie, et son enquête
annuelle auprès des caisses de retraite ; pour les lignes calculées,
décomposition du scénario 1 sur la grille de carrières types, rapportée à la
dépense observée, dont seule la part est modélisée. Toutes certifiées, année
par année.`,
    "avantages-cout",
  );

  const partClassement = derniere.anticipee > 0
    ? (derniere.anticipees.classement || 0) / derniere.anticipee
    : 0;
  // Ce que les mêmes dispositifs ajoutent au MONTANT des pensions : les lignes
  // d'âge que le modèle calcule — la catégorie active ; la carrière longue et
  // les âges des régimes spéciaux ne se mesurent que par la durée. Le rapport
  // était écrit « treize fois » ; il a valu quinze, puis vingt-sept, sans que
  // la phrase bouge. Il est compté, et le catalogue des affirmations du site le
  // tient.
  const montantAge = c.lignesModele
    .filter((ligne) => inventaire.familleDeLigne(ligne) === "age_et_bonifications")
    .reduce((somme, ligne) => somme + (derniere.lignes[ligne] || 0), 0);
  const rapportAge = montantAge > 0
    ? `, soit ${g.nombre(derniere.anticipee / montantAge, 0)} fois ce que `
      + "les mêmes dispositifs ajoutent au <em>montant</em> des pensions"
    : "";
  const [premiereClassee, secondeClassee] = CLASSEMENT_COMPARE.generations;
  const carteAge = g.cle(
    "Et partir plus tôt, combien cela coûte-t-il ?",
    `<strong>${milliards(derniere.anticipee, 1)} de pensions servies avant
l'âge légal en ${derniere.annee}</strong>${rapportAge}.`,
    courbeAge + g.depliant(
      "Pourquoi le montant ne suffit pas à le dire",
      `<p>La décote est <strong>plafonnée à vingt trimestres</strong>.
Un agent de catégorie active parti à ${CLASSEMENT_COMPARE.age} ans et un agent sédentaire parti le même
jour butent donc tous deux sur le même plafond : leurs pensions ne diffèrent que
de ${g.euros(ecartPlafondDecote(contexte, premiereClassee))} par an pour la
génération ${premiereClassee}, et de ${g.euros(ecartPlafondDecote(contexte, secondeClassee))}
pour celle de ${secondeClassee} ; le classement y abaisse par ailleurs la durée requise
${ecartDureeClassement(contexte, premiereClassee)} pour la première,
${ecartDureeClassement(contexte, secondeClassee)} pour la seconde. Le montant ne
sait pas distinguer celui qui part cinq ans trop tôt ; la durée le sait.</p>
<p>Le classement de l'emploi en porte
${g.pourcentage(partClassement, false, 0)}. Le reste se partage entre les
âges propres des régimes spéciaux et la <strong>carrière longue</strong>, qui
n'apparaît qu'après 2010 : mécaniquement, à mesure que l'âge légal monte
au-dessus de l'âge auquel une carrière commencée tôt réunit sa durée.</p>
<p><strong>Réserve.</strong> Ce sont des annuités <em>anticipées</em>, non un
surcoût <em>net</em> : partir tôt, c'est aussi cotiser moins et mourir plus tôt
en moyenne. C'est exactement l'arbitrage qu'un coefficient de conversion
notionnel rend automatique, et que le droit actuel ne rend nulle part.</p>`,
    ),
    `Source : même décomposition, comparée à l'âge légal de chaque
génération plutôt qu'à un âge fixe, qui compterait comme anticipé un départ que
le droit de l'époque disait à l'heure.`,
    "avantages-age",
  );

  const detail = avantagesDetailListe(contexte)
    + avantagesDetailEtats(contexte)
    + avantagesDetailLimites(contexte);
  const carteVersement = avantagesCarteVersement(contexte);

  const plan = g.plan(
    carteFrise + carteCout + carteAge + carteVersement + detail, "/avantages");

  const tete = g.affiche(
    "Les droits non cotisés",
    'Ce que la retraite verse <span class="cle-texte">sans que personne '
    + "l'ait cotisé.</span>",
    "Un compte à votre nom ne verse que ce qui a été cotisé. Le système "
    + "actuel verse bien davantage, sous des noms connus : minimum "
    + "contributif, trimestres gratuits, départ anticipé, réversion.",
  );

  return `
${tete}

<div class="note resume"><strong>En clair.</strong> Nous recensons
${enVigueur} dispositifs en vigueur qui ajoutent à une pension sans qu'aucune
cotisation les ait payés, et la liste n'est pas close. En ${premiereFrise}, il n'y en avait qu'un. Nous en chiffrons
${chiffres}, réversion comprise, et à part les pensions versées avant l'âge
légal. Ces montants sont des minimums : le coût réel est plus élevé.</div>

<div class="fiches reperes">${reperes}</div>

${plan}

${carteFrise}

${carteCout}

${carteAge}

${carteVersement}

<div class="note"><strong>Aucun de ces dispositifs n'est illégitime.</strong>
Chacun a été voté pour une raison, et plusieurs corrigent de vraies injustices.
Ce qui pose problème est leur opacité. Personne ne reçoit le décompte de ce
qu'il a cotisé puis de ce qu'on lui ajoute. Un compte notionnel ne les interdit
pas : il oblige à les payer par l'impôt, sous leur nom, plutôt que par une
formule que nul ne lit.</div>

<div class="carte-appel">
<h2>Et pour vous ?</h2>
<p>Ce que ces règles donnent sur votre carrière se calcule en quelques secondes,
dans votre navigateur : la simulation affiche votre part cotisée, puis chaque
avantage.</p>
<p class="actions"><a class="bouton" href="${g.lien("/simuler")}">Calculer ma
retraite</a><a class="bouton clair" href="${g.lien("/cout")}">Voir ce que tout
cela coûte</a></p>
</div>

${g.tranche(`<h2>Pour aller plus loin</h2>

${detail}`, true)}
`;
}

/**
 * Chaque dispositif sur sa ligne, avec son coût ou la raison qui l'en prive.
 *
 * C'EST LE CŒUR DE LA PAGE. Les graphiques ne portent que ce qui se chiffre ;
 * une page qui affirme qu'il existe quarante-deux avantages doit les NOMMER tous,
 * et dire pour chacun ce qu'on en sait. Un blanc sans raison est une dette ;
 * une raison écrite est une limite.
 */
/**
 * L'autre côté de la frontière : ce qu'on verse sans rien acquérir.
 *
 * POURQUOI CETTE CARTE EXISTE. Toute la page décrit ce que le système SERT
 * au-delà de la cotisation. La question symétrique — que cotise-t-on sans que
 * rien ne soit servi ? — n'était posée nulle part, et elle a la même réponse :
 * beaucoup, et personne ne le dit. Une page qui n'énonce qu'un côté laisse
 * croire que le compte est à sens unique.
 *
 * LES DEUX GRANDEURS NE SE COMPENSENT PAS, et la carte le dit plutôt que de
 * laisser le lecteur les soustraire. Elles portent sur deux faces différentes
 * de la même frontière : l'une dit ce que le système donne sans qu'on ait
 * payé, l'autre ce qu'on paie sans rien recevoir. Elles ne se rencontrent pas
 * dans la même poche — un cadre reçoit les secondes sans toucher les
 * premières.
 *
 * LE PIÈGE D'ASSIETTE EST DIT, parce qu'il a été commis. On croit que la
 * cotisation déplafonnée ne porte que sur la part du salaire au-dessus du
 * plafond ; elle porte sur la totalité, dès le premier euro, et l'écart vaut
 * un facteur dix.
 */
function avantagesCarteVersement(contexte) {
  const frontiere = contexte.frontiere();
  const derniere = frontiere.derniere;
  if (derniere === null) return "";
  const annees = frontiere.annees.map((a) => a.annee);
  const courbe = g.graphique(
    `Cotisations vieillesse qui n'ouvrent aucun droit, de ${annees[0]} à `
    + `${annees[annees.length - 1]}`,
    annees,
    [
      new g.Serie("À la charge de l'employeur",
        frontiere.annees.map((a) => a.patronale_md), "var(--serie-1)"),
      new g.Serie("À la charge du salarié",
        frontiere.annees.map((a) => a.salariale_md), "var(--serie-2)", false,
        "nulle jusqu'en 2004 : la loi l'y ajoute en 2003, le décret en 2005"),
    ],
    // Positionnel, comme le reste du portage : `graphique(titre, annees,
    // series, unite, empile, decimales, legendeVisible, repere, libelleRepere,
    // etiquettes, nomAbscisse, ecart, libelleEcart, decimalesDonnees)`. Passer
    // un objet d'options ici laissait `empile` à faux, et l'échelle graduait
    // sur la plus haute bande au lieu de leur somme.
    "Md€ courants", true, 0, true, null, "", [], "Année", null, "", 1,
  );
  const rangee = (salaire, tranche, verse, part) => `<tr><th scope="row">${salaire}</th>`
    + `<td>${g.pourcentage(tranche.acquisitif, false, 2)}</td>`
    + `<td>${g.pourcentage(verse, false, 2)}</td>`
    + `<td><strong>${g.pourcentage(part, false, 1)}</strong></td></tr>`;
  // La tranche 1 se paie sans la contribution d'équilibre technique, ou avec
  // elle si le salaire dépasse le plafond ; la tranche 2, jamais sans elle.
  const lignes = frontiere.tranches.map((t) => (t.verse_sous_plafond === null
    ? rangee(t.nom, t, t.verse_au_dessus, t.part_au_dessus)
    : rangee(`${t.nom}, salaire sous le plafond`, t, t.verse_sous_plafond, t.part_sous_plafond)
      + rangee(`${t.nom}, salaire au-dessus`, t, t.verse_au_dessus, t.part_au_dessus))).join("");
  const sous = frontiere.tranches.find((t) => t.verse_sous_plafond !== null);
  return g.cle(
    "Et l'inverse : que cotise-t-on sans rien acquérir ?",
    `<strong>${milliards(derniere.total_md * 1000, 1)} en
${derniere.annee}</strong>, dont
${milliards(derniere.salariale_md * 1000, 1)} prélevés sur le salarié. C'est la
cotisation vieillesse <em>déplafonnée</em> : elle porte sur la totalité du
salaire et n'ouvre aucun droit, le salaire retenu pour la pension étant borné
au plafond.`,
    courbe
    + `<h3>À la complémentaire, c'est une proportion</h3>
<div class="defilant" tabindex="0" role="region"
aria-label="Ce qu'un salarié et son employeur versent à la complémentaire, et ce qui achète des points">
<table class="donnees"><caption>Ce qu'un salarié et son employeur versent à la
complémentaire, et ce qui achète des points</caption><thead><tr><th scope="col">Tranche</th>
<th scope="col">Acquisitif</th><th scope="col">Versé</th>
<th scope="col">Sans droits</th></tr></thead><tbody>${lignes}</tbody></table></div>
<p><strong>Sous le plafond, ${g.pourcentage(sous.part_sous_plafond, false, 0)}
du versement n'achète aucun point.</strong> Près de trois fois plus, en
proportion, que dans le régime de base. Au-dessus s'ajoutent
${g.pourcentage(sous.verse_au_dessus - sous.verse_sous_plafond, false, 2)}, dès
le premier euro. La fédération Agirc-Arrco l'écrit elle-même : « seule » la
cotisation calculée au taux d'acquisition des points ouvre des droits.</p>`
    + g.depliant(
      "Ce que ce chiffre n'est pas",
      `<p><strong>Il ne se soustrait pas des avantages ci-dessus.</strong>
Ce sont deux grandeurs de sens opposé : ce que le système donne sans qu'on ait
payé, ce qu'on paie sans rien recevoir. Elles ne tombent pas dans la même
poche : un cadre supporte la seconde sans toucher la première.</p>
<p><strong>L'assiette est la totalité du salaire, pas la part au-dessus du
plafond.</strong> L'erreur, qu'on fait spontanément, vaut un facteur dix.</p>
<p><strong>C'est un plancher.</strong> Il ne porte que le régime général. La
complémentaire n'y entre qu'en proportion, la fonction publique pas du tout :
le taux de la contribution de l'État employeur est fixé chaque année pour
<em>équilibrer</em> le compte des pensions, non pour acquérir un droit, et la
Commission des comptes de la sécurité sociale le nomme « contribution
d'équilibre ».</p>
<p><strong>Ce que la complémentaire prélève sans contrepartie porte deux
noms.</strong> Le pourcentage d'appel, fixé à
${g.pourcentage(frontiere.pourcentage_appel - 1, false, 0)} au-dessus du taux
d'acquisition depuis 2019, et les deux contributions d'équilibre.</p>
<p><strong>Le mécanisme a déjà changé de signe.</strong> Le pourcentage d'appel,
instauré en 1952 à l'Agirc, était à l'origine <em>inférieur</em> à 100 %, soit
78 % cette année-là : on versait moins que le taux contractuel et l'on
acquérait les points du taux entier. En passant 100 %, en 1971 à l'Arrco et en
1979 à l'Agirc, il est devenu un prélèvement sans contrepartie.</p>`,
    ),
    `Sources : taux de la cotisation déplafonnée certifiés contre les
décrets dans la base LEGI ; assiette déplafonnée publiée par l'Urssaf, qui la
définit comme telle, série labellisée par l'Autorité de la statistique
publique. Taux de la complémentaire lus sur la fiche réglementaire de la
fédération Agirc-Arrco. L'histoire du pourcentage d'appel est celle qu'en donne
un document de travail du secrétariat général du Conseil d'orientation des
retraites.`,
    "avantages-versement",
  );
}


function avantagesTableComplete(contexte) {
  const inventaire = contexte.inventaireAvantages();
  const c = contexte.avantages();
  const derniere = c.derniere;
  const montants = derniere === null ? {} : derniere.lignes;

  // PLUSIEURS DISPOSITIFS PEUVENT PARTAGER UNE LIGNE, et le montant ne doit
  // alors paraître qu'une fois. La MDA du privé, la bonification pour enfants
  // de la fonction publique et les trimestres pour enfants de la SNCF et de la
  // RATP sont le même trimestre gratuit sous plusieurs textes : la cascade
  // n'en tient qu'une ligne, et l'imprimer deux fois inviterait à
  // l'additionner.
  const vues = new Set();

  const blocs = [];
  for (const famille of inventaire.familles) {
    const lignes = [];
    for (const avantage of inventaire.parFamille(famille.code)) {
      const ligne = avantage.ligne_cascade || avantage.code;
      const montant = montants[ligne];
      if (montant && vues.has(ligne)) {
        // Plusieurs dispositifs partagent cette ligne : le premier porte le chiffre,
        // les suivants disent où il est.
        const partagent = inventaire.avantages.filter(
          (a) => (a.ligne_cascade || a.code) === ligne);
        const combien = ["les deux", "les trois", "les quatre"][partagent.length - 2]
          ?? `les ${partagent.length}`;
        lignes.push([
          avantage.libelle, "—",
          "le modèle n'en tient qu'une seule ligne, celle de « "
          + echapper(partagent[0].libelle) + " » : le chiffre ci-dessus porte " + combien,
        ]);
      } else if (montant) {
        vues.add(ligne);
        const origine = c.lignesLues.includes(ligne) ? "lu" : "calculé";
        lignes.push([
          avantage.libelle,
          milliards(montant, 2),
          `<span class="discret">${origine}</span>`,
        ]);
      } else {
        lignes.push([avantage.libelle, "—", echapper(avantage.sans_chiffre || "")]);
      }
    }
    if (lignes.length === 0) continue;
    blocs.push(
      '<div class="dispositifs">'
      + `<h4>${echapper(famille.libelle)}</h4>`
      + g.tableau(
        ["Dispositif", `Coût en ${derniere.annee}`, "Origine, ou pourquoi il manque"],
        lignes, ["", "nombre", "texte"],
        `${famille.libelle} : ${lignes.length} dispositifs et leur coût`, true,
      )
      + "</div>"
    );
  }
  return blocs.join("");
}

/** L'inventaire entier, famille par famille, avec sa base légale. */
function avantagesDetailListe(contexte) {
  const inventaire = contexte.inventaireAvantages();
  const blocs = [];
  for (const famille of inventaire.familles) {
    const lignes = inventaire.parFamille(famille.code).map((avantage) => [
      avantage.libelle,
      avantage.base_legale.join("; ") || "—",
      String(avantage.creation),
      avantage.fin === null ? "en vigueur" : String(avantage.fin),
      avantage.servi_en_partie ? "calculé en partie" : LIBELLES_ETATS[avantage.etat_modele],
    ]);
    if (lignes.length === 0) continue;
    blocs.push(
      `<h3 class="intertitre">${echapper(famille.libelle)}</h3><p>${echapper(famille.quoi)}</p>`
      + g.tableau(["Dispositif", "Base légale", "Depuis", "Jusqu'à",
        "Dans le modèle"], lignes, ["", "texte", "nombre", "texte", "texte"],
      `${famille.libelle} : ${lignes.length} dispositifs`, true),
    );
  }
  return g.depliant(
    `Les ${inventaire.avantages.length} dispositifs, leur base légale et leurs dates`,
    blocs.join(""),
    "avantages-liste",
  );
}

/** Ce que le modèle sait de chacun, et ce qu'il n'en sait pas. */
function avantagesDetailEtats(contexte) {
  const inventaire = contexte.inventaireAvantages();
  const c = contexte.avantages();
  // Les lignes intégrées que ni un retrait ne mesure, ni un écart structurel
  // n'explique : celles dont un poste publié donne la dépense, lue dans les
  // comptes de la protection sociale (`lignesLues`).
  const neutralisees = new Set(c.neutralisations);
  const integreesLues = inventaire.avantages.filter((a) => a.etat_modele === "integre"
    && !neutralisees.has(a.code) && c.lignesLues.includes(a.code));
  // Les lignes intégrées que le moteur sert sans qu'aucun retrait ni aucun
  // poste ne les mesure encore : elles se nomment, et ne se comptent pas
  // parmi les écarts structurels.
  const nonMesurees = inventaire.avantages.filter((a) => a.etat_modele === "integre"
    && !neutralisees.has(a.code) && !c.lignesLues.includes(a.code)
    && a.mesurable_par === "aucune");
  const pasEncore = nonMesurees.length === 0 ? ""
    : `${nonMesurees.length === 1 ? "Un n'est pas encore mesuré" : `${nonMesurees.length} ne sont pas encore mesurés`} : `
      + nonMesurees.map((a) => echapper(a.libelle)).join(", ") + ". ";
  const lues = integreesLues.length === 0 ? ""
    : `${integreesLues.length === 1 ? "Un est lu" : `${integreesLues.length} sont lus`} `
      + "dans les comptes de la protection sociale : "
      + integreesLues.map((a) => echapper(a.libelle.charAt(0).toLowerCase()
        + a.libelle.slice(1))).join(", ") + ". ";
  // Combien de régimes déclarent la réversion, dans l'une au moins de leurs
  // lignes de liquidation : le chiffre est COMPTÉ et non écrit, pour qu'une
  // fiche ajoutée le déplace. Il comptait des périodes, que le paquet ne porte
  // plus (action 191, séparation des axes, étape 4), puis tout le catalogue,
  // disparus compris ; seuls les régimes en cours, depuis le 25 décembre 2026.
  const enCours = new Set(Object.values(contexte.paquet.bulles_des_caisses || {})
    .filter((fiche) => !fiche.role).map((fiche) => fiche.regime));
  const catalogue = [...contexte.simulateur().catalogue]
    .filter((regime) => enCours.has(regime.code));
  const declarations = catalogue.filter((regime) => regime.liquidation.some(
    (ligne) => (ligne.avantages_non_contributifs || []).includes("reversion"))).length;
  const lignes = [
    [LIBELLES_ETATS.chiffre, String(inventaire.compte("chiffre")),
      "La cascade du scénario 1 en isole le montant en euros. La somme de "
      + "ces lignes vaut exactement la pension moins sa part cotisée."],
    [LIBELLES_ETATS.integre, String(inventaire.compte("integre")),
      "Le scénario 1 les sert, mais l'effet passe par un trimestre, un âge "
      + `ou une assiette. ${c.neutralisations.length} sont mesurés par retrait : on `
      + `refait la pension sans l'avantage, et l'écart est le chiffre. ${lues}${pasEncore}Les `
      + `${inventaire.compte("integre") - c.neutralisations.length - integreesLues.length
        - nonMesurees.length} `
      + "derniers ne sont pas des dispositifs, et se lisent ailleurs."],
    [LIBELLES_ETATS.declare, String(inventaire.compte("declare")),
      "Une fiche de régime les déclare, et le scénario 1 ne les sert pas à "
      + `tous. La réversion est de ceux-là : ${declarations} des ${catalogue.length} régimes `
      + "en cours que le simulateur calcule l'annoncent, et le modèle ne la liquide que pour le conjoint qu'on lui "
      + "déclare, pas pour tous les ménages. Son coût est donc LU dans "
      + "l'enquête de la DREES auprès des caisses, et c'est le chiffre le plus "
      + "sûr de cette page."],
    [LIBELLES_ETATS.absent, String(inventaire.compte("absent")),
      "Ni déclarés ni servis : les bénéfices de campagne, l'allocation "
      + "veuvage. Un écart au droit positif, que le dépôt nomme plutôt que "
      + "de l'estimer."],
  ];
  const clesRefus = Object.keys(c.refus).sort();
  const refus = clesRefus.map(
    (ligne) => `<p><strong>${echapper(ligne)}</strong> — ${echapper(c.refus[ligne])}</p>`,
  ).join("");
  const note = refus
    ? `<h3 class="intertitre">Ce que le modèle a refusé de mesurer</h3><p>Un refus est un `
      + `résultat : il dit qu'une contrefactuelle existe mais ne vaut rien, `
      + `ce qui est plus sûr qu'un chiffre plausible.</p>${refus}`
    : "";
  return g.depliant(
    "Ce que le modèle sait de chacun",
    g.tableau(["État", "Combien", "Ce que cela veut dire"], lignes, ["", "nombre", "texte"],
      "Ce que le modèle sait de chaque avantage", true) + note,
    "avantages-etats",
  );
}

/**
 * Les trois réserves de la page, et pourquoi elles y sont.
 *
 * LE COMPTE DES LIGNES « À CERTIFIER » SE CALCULE, et il l'a appris à ses
 * dépens : il était écrit en toutes lettres, et la phrase qui le portait
 * donnait une raison — « leurs textes sont éclatés dans des statuts de corps »
 * — qui n'a cessé d'être vraie que pour la moitié d'entre elles le jour où le
 * texte de la police a été lu. Un compte écrit en prose se périme ; une raison
 * écrite en prose se périme plus discrètement encore.
 */
function avantagesDetailLimites(contexte) {
  // Le compte des lignes « à certifier » se calcule, et ne s'écrit pas.
  const aCertifier = contexte.inventaireAvantages().avantages.filter(
    (avantage) => avantage.base_legale.some((t) => t.includes("certifier")),
  ).length;
  // ZÉRO EST UN RÉSULTAT, et il demande une autre phrase. Le compte a valu deux
  // pendant tout le chantier, puis un, puis zéro le jour où l'article de
  // l'amiante a été lu. « 0 lignes portent encore la mention » se lirait comme
  // une négligence de gabarit là où c'est l'inventaire qui est allé au bout.
  const reserveLegale = aCertifier
    ? `${aCertifier} lignes portent encore la mention « à certifier » :
leurs textes vivent dans des statuts de corps ou des lois de circonstance qui
n'ont pas tous été lus. Une déduction n'est pas une lecture.`
    : `Aucune ne porte plus la mention « à certifier » : les
bonifications des corps actifs renvoyaient encore, il y a peu, à des « statuts
particuliers » que personne n'avait ouverts. Lire n'est pas appliquer.`;
  return g.depliant(
    "Trois choses que ces chiffres ne disent pas",
    `<p><strong>Ils ne disent pas ce que le système économiserait.</strong>
Supprimer un avantage ne rend pas son coût : il faudrait décider ce que
l'assuré aurait fait sans lui — travailler plus longtemps, partir avec moins, ne
pas partir. Le dépôt ne tranche pas à sa place, et ces chiffres disent ce qui
est <em>versé</em>, non ce qui serait <em>épargné</em>.</p>
<p><strong>Ils ne comptent pas deux fois la même chose.</strong> Les trois
« écarts structurels » de l'inventaire (une décote qui n'est pas actuarielle,
un rendement supérieur à ce que l'assiette porte, un financement par l'impôt)
ne figurent pas dans le comptage : ils portent sur la même pension, vue sous un
autre angle, et les additionner serait un double compte.</p>
<p><strong>Ils ne remplacent pas la loi.</strong> Chaque base légale a été lue
dans la base LEGI, version par version. ${reserveLegale}</p>`,
    "avantages-limites",
  );
}

function coutDetailDepense(contexte) {
  const depenses = contexte.depenses();
  const comptes = contexte.comptes();
  const c = contexte.cout();
  const euros = c.anneeEuros;
  const derniere = depenses.derniereAnnee;
  const annees = c.annees.map((ligne) => ligne.annee);
  const ventilees = depenses.anneesVentilees();
  const premiereVentilee = ventilees[0];
  const total = depenses.depense(derniere);
  const repartition = depenses.repartition(derniere);
  const autres = {};
  for (const systeme of SYSTEMES) {
    if (!systeme.repartition) {
      autres[systeme.code] = depenses.depenseSysteme(systeme.code, derniere);
    }
  }

  const courbeConstants = new g.Serie(
    `En euros constants de ${euros}`,
    c.annees.map((ligne) => ligne.observeeConstants / 1000),
    "var(--serie-1)",
  );
  const courbeCourants = new g.Serie(
    "En euros courants de chaque année",
    c.annees.map((ligne) => ligne.observee / 1000),
    "var(--serie-2)", true,
  );

  const reunies = BANDES_COUT.map(([code]) => code);
  const bandes = BANDES_COUT.map(([code, couleur]) => new g.Serie(
    SYSTEMES.find((s) => s.code === code).libelle,
    ventilees.map((annee) => depenses.depenseSysteme(code, annee) / 1000),
    couleur,
  ));
  bandes.push(new g.Serie(
    "Autres régimes par répartition",
    ventilees.map((annee) => SYSTEMES
      .filter((s) => s.repartition && !reunies.includes(s.code))
      .reduce((somme, s) => somme + depenses.depenseSysteme(s.code, annee), 0) / 1000),
    "var(--serie-7)",
  ));
  bandes.push(new g.Serie(
    "Hors répartition obligatoire",
    ventilees.map((annee) => SYSTEMES
      .filter((s) => !s.repartition)
      .reduce((somme, s) => somme + depenses.depenseSysteme(s.code, annee), 0) / 1000),
    "var(--serie-9)", false,
    "capitalisation, dépendance, minimum vieillesse",
  ));

  // -- ce que personne n'a cotisé, par famille ------------------------------
  //
  // MÊME TOTAL QUE LE PREMIER PARAGRAPHE DU DÉPLIANT : `observee` est la
  // dépense du risque vieillesse-survie de l'année, celle-là même que `total`
  // porte. C'est ce qui autorise une part ici, et l'interdit sous les cartes
  // du haut, qui suivent le périmètre du COR à une autre année.
  const avantages = contexte.avantages().derniere;
  const inventaire = contexte.inventaireAvantages();
  let nonCotise = "";
  if (avantages && avantages.observee > 0) {
    const parFamille = {};
    for (const [ligne, montant] of Object.entries(avantages.lignes)) {
      const famille = inventaire.familleDeLigne(ligne);
      if (famille !== null) {
        parFamille[famille] = (parFamille[famille] || 0) + montant;
      }
    }
    const ordonnees = [...inventaire.familles]
      .filter((f) => (parFamille[f.code] || 0) > 0)
      .sort((a, b) => (parFamille[b.code] || 0) - (parFamille[a.code] || 0)
        || (a.code < b.code ? -1 : a.code > b.code ? 1 : 0));
    const lignesFamilles = ordonnees.map((famille) => [
      echapper(famille.libelle),
      milliards(parFamille[famille.code], 1),
      g.pourcentage(parFamille[famille.code] / avantages.observee, false, 1),
    ]);
    const partGratuite = g.pourcentage(avantages.gratuit / avantages.observee,
                                       false, 1);
    lignesFamilles.push([
      "<strong>Ensemble des avantages chiffrés</strong>",
      `<strong>${milliards(avantages.gratuit, 1)}</strong>`,
      `<strong>${partGratuite}</strong>`,
    ]);
    nonCotise = `
<h3 class="intertitre">Ce que personne n'a cotisé</h3>
<p>Sur ces ${milliards(avantages.observee, 1)} de ${avantages.annee},
${milliards(avantages.gratuit, 1)}, soit ${partGratuite}, servent des droits
qu'aucune cotisation n'a ouverts : la pension du conjoint survivant, les
minima, les trimestres accordés pour un enfant ou une période de chômage, les
départs avant l'âge. Les cartes du haut suivent un autre compte, celui du
COR, en ${c.solde.derniereAnneeObservee} : cette part ne s'y rapporte pas.</p>
${g.tableau(
    ["Famille", `${avantages.annee}`, "Part de la dépense"],
    lignesFamilles,
    ["", "nombre", "nombre"],
    `Avantages non contributifs chiffrés en ${avantages.annee}, par famille, `
    + "et part de la dépense vieillesse-survie",
    true,
  )}
<p class="discret">C'est un plancher : les plus grosses lignes sont lues dans
les comptes de la protection sociale et l'enquête de la DREES auprès des
caisses, les autres calculées sur la grille de cas types, et les dispositifs
que ni l'un ni l'autre ne mesurent restent sans chiffre.
<a href="${g.lien("/avantages")}">La page des droits non cotisés</a> les nomme un par un,
dit d'où vient chaque montant et pourquoi une case reste vide.</p>
`;
  }

  const duree = derniere - premiereVentilee;
  const macro = contexte.simulateur().macro;
  const lignesSystemes = SYSTEMES.map((systeme) => {
    const debut = depenses.depenseSysteme(systeme.code, premiereVentilee);
    const fin = depenses.depenseSysteme(systeme.code, derniere);
    const coefficient = macro.coefficientPrix(premiereVentilee, derniere);
    const croissance = debut > 0
      ? (fin / (debut * coefficient)) ** (1 / duree) - 1
      : 0.0;
    const cumul = ventilees.reduce((somme, annee) => somme
      + depenses.depenseSysteme(systeme.code, annee)
        * macro.coefficientPrix(annee, euros), 0);
    return [
      echapper(systeme.libelle),
      milliards(fin, 1),
      g.pourcentage(fin / total, false, 1),
      milliards(cumul, 0),
      g.pourcentage(croissance, true, 1),
      systeme.repartition ? "oui" : "non",
    ];
  });

  return g.depliant(`Le détail des dépenses, de ${c.premiereAnnee} à ${derniere}`, `
<p>Les ${milliards(total, 1)} de ${derniere} sont le risque
<strong>vieillesse-survie tout entier</strong> : les pensions, mais aussi le
minimum vieillesse, l'aide sociale aux personnes âgées et la retraite
supplémentaire par capitalisation. La <strong>répartition obligatoire</strong>
seule en fait ${milliards(repartition, 1)} : c'est elle qu'il faut rapprocher de
la dépense que publie le Conseil d'orientation des retraites,
${milliards(comptes.depense(derniere) * comptes.pib.valeur(derniere), 1)} la
même année, sur un champ qui compte aussi le fonds de solidarité vieillesse. Le reste est
${milliards(autres.aide_sociale_locale, 1)} de dépendance,
${milliards(autres.supplementaire, 1)} de capitalisation et
${milliards(autres.solidarite_etat, 1)} de solidarité de l'État.</p>

<h3 class="intertitre">La même dépense, en euros</h3>
${g.graphique(
    `Dépenses du risque vieillesse-survie de ${c.premiereAnnee} à ${derniere}, `
    + "en milliards d'euros",
    annees, [courbeConstants, courbeCourants], "Md €")}
<p class="discret">En euros courants, la dépense est multipliée par cent
quatre-vingt-treize depuis ${c.premiereAnnee}. Mais les prix aussi ont été
multipliés par treize. En euros constants, la multiplication est par quinze :
c'est celle-là qui est réelle. C'est pour éviter ce genre de piège que les cartes du haut sont en part
du PIB.</p>

<h3 class="intertitre">Système par système</h3>
${g.graphique(
    `Dépenses de vieillesse-survie par système, ${premiereVentilee}-${derniere}, `
    + "en milliards d'euros courants",
    ventilees, bandes, "Md €", true)}
<p class="discret">La ventilation ne commence qu'en ${premiereVentilee} : de 1981
à 1989 la DREES publie une autre nomenclature, dont les périmètres ne se
raccordent pas à ceux-ci, et personne n'a publié le raccord. Le total, lui,
remonte à ${c.premiereAnnee}.</p>

${g.tableau(
    ["Système", `${derniere}`, "Part", `Cumul ${premiereVentilee}-${derniere}`,
      "Croissance réelle", "Répartition"],
    lignesSystemes,
    ["", "nombre", "nombre", "nombre", "nombre", ""],
    `Dépense de vieillesse-survie par système en ${derniere}, et cumul `
    + `depuis ${premiereVentilee}`,
    true,
  )}
${g.gloses(SYSTEMES.map((systeme) => [systeme.libelle, systeme.glose]))}
<p class="discret">Le cumul est en euros constants de ${euros} : additionner des
euros de 1990 et de ${derniere} n'aurait aucun sens. La croissance réelle est
celle de la dépense annuelle, déflatée, de ${premiereVentilee} à ${derniere}.</p>
${nonCotise}`, "cout-depenses");
}

/** La ventilation des ressources au découpage du COR, poste par poste. */
/**
 * Ce que le fonds de solidarité vieillesse prend aux impôts affectés : ses
 * versements aux régimes rapportés au poste, la dernière année où le fonds
 * existe et où le COR ventile les ressources. Écrite en dur, la part
 * vieillissait sans bruit : « 38 % », lu pour 2024 dans les recettes du fonds,
 * quand ses versements de 2025 en font moins du tiers.
 */
function phraseFsv(comptes) {
  const ventilees = comptes.anneesVentilees();
  const annee = Math.min(ventilees[ventilees.length - 1], ...POSTES_TRANSFERTS
    .filter((poste) => poste.organisme === "solidarite")
    .map((poste) => comptes.transferts.get(poste.code).derniereAnnee));
  const part = comptes.transfertPartRessources("solidarite", annee)
    / comptes.part("impots_et_taxes", annee);
  return `En ${annee}, ce que ce fonds verse aux régimes en vaut `
    + `${g.pourcentage(part, false, 0)}.`;
}

/**
 * Le taux de la contribution d'équilibre que l'État verse pour ses civils, la
 * dernière année que la table certifiée porte : écrit en dur, il disait encore
 * celui de 2024 quand l'État en appelait un autre.
 */
function phraseTauxEtat(contexte) {
  const employeurs = new ContributionsEmployeurPubliques(contexte.paquet);
  const [, derniere] = employeurs.couverture("fonction_publique_etat");
  const [taux] = employeurs.taux("fonction_publique_etat", derniere);
  return `Pour ses civils, ce taux est de ${g.pourcentage(taux, false, 2)} des `
    + `traitements en ${derniere}.`;
}

/**
 * Ce que cette contribution pèse dans le budget de chaque ministère, que le
 * projet de loi de finances pour 2027 montre pour la première fois, et dans le
 * budget général : le jaune « Pensions », figures B, B bis, 3B et 8, et le
 * texte qui les commente (action 159, étapes 6 et 8). Ses chiffres sont ceux
 * du document, datés par lui.
 */
const PHRASE_CREDITS_MINISTERES = "Le projet de loi de finances pour 2027 en "
  + "montre pour la première fois le poids dans chaque budget : avec les "
  + "retenues de leurs agents, 32 % des crédits de l'Éducation nationale, "
  + "28,5 milliards d'euros, et 30 % de ceux de l'Intérieur vont au compte "
  + "« Pensions », 13 % environ pour l'ensemble des ministères. En 2025, ce que "
  + "l'État a versé aux retraites de ses fonctionnaires et de ses ouvriers a "
  + "pesé 11,4 % du budget général (jaune budgétaire « Pensions », figures B, "
  + "B bis, 3B et 8).";

/** Le nom de chaque ministère de la figure 3B, au plus court. */
const MINISTERES_FIGURE_3B = {
  education_nationale: "Éducation nationale",
  interieur: "Intérieur",
  enseignement_superieur: "Enseignement supérieur, recherche et espace",
  justice: "Justice",
  action_comptes_publics: "Action et comptes publics",
  armees: "Armées et anciens combattants",
  transition_ecologique: "Transition écologique",
  agriculture: "Agriculture et souveraineté alimentaire",
  culture: "Culture",
  services_premier_ministre: "Services du Premier ministre",
  europe_affaires_etrangeres: "Europe et affaires étrangères",
  sports: "Sports, jeunesse et vie associative",
  outre_mer: "Outre-mer",
  travail_solidarites: "Travail et solidarités",
  economie_finances: "Économie et finances",
  amenagement_territoire: "Aménagement du territoire et décentralisation",
  ville_logement: "Ville et logement",
};

/**
 * Une part des crédits d'un ministère, au dixième de point : la figure ne se
 * lit pas plus finement, et une part plus petite n'y a que l'épaisseur de son
 * tracé.
 */
function partDesCredits(part) {
  return part < 0.001 ? `&lt;\u00a0${g.pourcentage(0.001, false, 1)}`
    : g.pourcentage(part, false, 1);
}

/**
 * Ce que chaque ministère verse au compte « Pensions », en part de ses
 * crédits : la figure 3B du jaune, que le document trace sans en imprimer une
 * valeur, et que le dépôt lit sur ses barres (action 159, étape 8).
 */
function tableauCreditsMinisteres(contexte) {
  const credits = new CreditsMinisteres(contexte.paquet);
  const lignes = credits.ministeres.map((code) => [
    echapper(MINISTERES_FIGURE_3B[code]),
    partDesCredits(credits.contribution(code)),
    partDesCredits(credits.part(code, "cotisations_salariales")),
    partDesCredits(credits.auComptePensions(code)),
    partDesCredits(credits.part(code, "reste_personnel")),
  ]);
  const operateurs = credits.part("enseignement_superieur", "t3_cas");
  return `
<p>Ministère par ministère, la figure 3B du jaune « Pensions » décompose les
crédits de ${credits.annee}, sans en imprimer une valeur : le dépôt les lit sur
ses barres, au vingtième de point près, et y retrouve les parts que le texte
imprime pour l'Éducation nationale et l'Intérieur. « Plus un ministère emploie
de personnel, plus la part de ses crédits consacrée aux retraites est
importante », dit le document.</p>

${g.tableau(
    ["Ministère", "Contribution de l'État", "Retenue des agents",
     "Au compte «\u00a0Pensions\u00a0»", "Autres dépenses de personnel"],
    lignes, ["", "nombre", "nombre", "nombre", "nombre"],
    `Part des crédits de chaque ministère, projet de loi de finances pour ${credits.annee}`,
    true,
  )}
<p class="discret">La contribution de l'Enseignement supérieur compte les
${g.pourcentage(operateurs, false, 1)} de ses crédits que ses opérateurs versent
sur leurs crédits de fonctionnement ; la retenue de leurs agents et leurs
autres dépenses de personnel n'y sont pas. La Santé et les Transports ne versent
pas de contribution. Source : jaune budgétaire « Pensions », figure 3B.</p>
`;
}

function coutDetailRessources(contexte) {
  const comptes = contexte.comptes();
  const ventilees = comptes.anneesVentilees();
  const premiere = ventilees[0];
  const derniere = ventilees[ventilees.length - 1];
  const lignes = POSTES.map((poste) => [
    echapper(poste.libelle),
    g.pourcentage(comptes.part(poste.code, premiere), false, 1),
    g.pourcentage(comptes.part(poste.code, derniere), false, 1),
    poste.contributive ? "oui" : "non",
  ]);
  const partCotisee = comptes.partContributive(derniere);
  return g.depliant("D'où vient l'argent, poste par poste", `
<p>Le graphique du haut regroupe les six postes du COR en quatre parts, parce
qu'un empilement à six bandes ne se lit pas. Les voici tels qu'ils sont
publiés.</p>

${g.tableau(
    ["Poste", `Part en ${premiere}`, `Part en ${derniere}`, "Cotisée"],
    lignes, ["", "nombre", "nombre", ""],
    `Structure des ressources du système de retraite, ${premiere} et ${derniere}`,
    true,
  )}
${g.gloses(POSTES.map((poste) => [poste.libelle, `${poste.glose}${{
    contribution_equilibre_etat:
      ` ${phraseTauxEtat(contexte)} ${PHRASE_CREDITS_MINISTERES}`,
    impots_et_taxes: ` ${phraseFsv(comptes)}`,
  }[poste.code] ?? ""}`]))}
<p class="discret">La colonne « cotisée » dit si le poste est un prélèvement
assis sur un revenu d'activité. ${g.pourcentage(partCotisee, false, 0)}
des ressources de ${derniere} le sont, contribution d'équilibre de l'État
comprise. La part cotisée <em>recule</em> : elle était de
${g.pourcentage(comptes.partContributive(premiere), false, 0)} en ${premiere}.</p>
${tableauCreditsMinisteres(contexte)}`, "cout-ressources");
}

/**
 * Ce que d'autres caisses versent pour des droits non cotisés, et à qui cela
 * revient. Le poste « transferts » de la structure des ressources est un
 * agrégat ; ce dépliant le ventile par celui qui paie, et dit la chose que le
 * coefficient d'équilibre ne dit pas : les scénarios notionnels suppriment les
 * droits que la branche famille finance, et comptent pourtant sa recette.
 */
function coutDetailTransferts(contexte) {
  const comptes = contexte.comptes();
  const solde = contexte.cout().solde;
  const premiere = comptes.premiereAnneeTransferts;
  // La dernière année où tout est connu : les quatre lignes de transfert, et
  // le compte observé qui leur donne un coefficient.
  const derniere = Math.min(comptes.derniereAnneeTransferts, solde.derniereAnneeObservee);
  const ligneSolde = solde.annee(derniere);
  const montant = (code, annee) => milliards(comptes.transfert(code, annee), 1);

  const lignes = [];
  for (const organisme of ORGANISMES) {
    for (const poste of POSTES_TRANSFERTS) {
      if (poste.organisme !== organisme.code) continue;
      lignes.push([
        echapper(poste.libelle), montant(poste.code, premiere),
        montant(poste.code, derniere),
        g.pourcentage(comptes.transfert(poste.code, derniere)
                      / comptes.pib.valeur(derniere) / comptes.ressource(derniere),
                      false, 1),
      ]);
    }
    lignes.push([
      `<strong>${echapper(organisme.libelle)}, ensemble</strong>`,
      milliards(comptes.transfertOrganisme(organisme.code, premiere), 1),
      milliards(comptes.transfertOrganisme(organisme.code, derniere), 1),
      g.pourcentage(comptes.transfertPartRessources(organisme.code, derniere), false, 1),
    ]);
  }

  const partPoste = comptes.part("transferts", derniere);
  // DEUX SOMMES, ET ELLES N'ARRIVENT PAS PAR LE MÊME POSTE : la branche
  // famille et l'assurance chômage versent un transfert, le fonds de
  // solidarité vieillesse une CSG rangée dans « impôts et taxes affectés ».
  let partCaisses = 0;
  let partParImpot = 0;
  for (const o of ORGANISMES) {
    const part = comptes.transfertPartRessources(o.code, derniere);
    if (o.recetteParImpot) partParImpot += part;
    else partCaisses += part;
  }
  const supprime = comptes.transfertSupprimePartPib(derniere);
  const supprimeCaisses = comptes.transfertSupprimePartPib(derniere, false);
  // Ce que la recette vaut en part des ressources, l'année où on la connaît ;
  // retirée à part CONSTANTE, elle multiplie tout coefficient par le même
  // facteur, et c'est la seule façon de la porter jusqu'à l'horizon du COR
  // sans projeter ce que personne ne projette.
  const partSupprimee = supprime / ligneSolde.ressources;
  const horizon = solde.annee(solde.derniereAnnee);
  // Le coefficient qu'on lirait si la recette restait comptée.
  // Le coefficient qu'on lirait si cette recette-là restait comptée. Celle-là
  // SEULE : la réaction des recettes au taux de la proposition reste en place,
  // sans quoi ce dépliant lui attribuerait un écart qui n'est pas le sien.
  const sansRetrait = (ligne, scenario) => (
    (ligne.ressourcesDe(scenario) + ligne.retrait) / ligne.depense(scenario)
  );

  return g.depliant("Ce que d'autres caisses versent", `
<p>Le poste « transferts d'organismes extérieurs » du tableau précédent est un
agrégat. Le voici ventilé par celui qui paie, lu dans les rapports à la
Commission des comptes de la Sécurité sociale, du côté de la caisse qui verse.</p>

${g.tableau(
    ["Ce qui est versé", `En ${premiere}`, `En ${derniere}`,
     `Part des ressources ${derniere}`],
    lignes, ["", "nombre", "nombre", "nombre"],
    `Ce que d'autres caisses versent à la retraite, ${premiere} et ${derniere}`,
    true,
  )}
${g.gloses(POSTES_TRANSFERTS.map((poste) => [poste.libelle, poste.glose]))}
<p class="discret">Les deux caisses expliquent
${g.pourcentage(partCaisses, false, 1)} des ressources de ${derniere}, sur les
${g.pourcentage(partPoste, false, 1)} du poste « transferts » ; le reste est
fait de versements plus petits, de l'assurance maladie et de l'État pour
l'essentiel. Le fonds de solidarité vieillesse verse ses
${g.pourcentage(partParImpot, false, 1)} de ressources par une CSG, rangée dans le poste
« impôts et taxes affectés » du tableau précédent ; il est ici parce qu'il
paie, comme la branche famille, des droits qu'aucun compte notionnel ne sert. Le COR ventile ce poste pour la dernière année de chaque rapport
depuis 2023 : son « dont Unédic » est exactement la somme des deux lignes de
l'assurance chômage, son « dont CNAF » s'écarte de quelques pour cent de ce que
la branche famille déclare verser, consolidé du côté des régimes qui
reçoivent.</p>

<div class="note"><strong>Deux de ces recettes financent des droits que les
scénarios notionnels ne servent pas.</strong> Les systèmes notionnels suppriment
l'assurance vieillesse des parents au foyer et les majorations pour enfants. Ils
comptent pourtant, dans les ressources qu'ils supposent inchangées, les
${milliards(comptes.transfertOrganisme("famille", derniere), 1)} de la branche
famille de ${derniere}, soit
${g.pourcentage(supprimeCaisses, false, 2)} du PIB — et, avec les
${milliards(comptes.transfertOrganisme("solidarite", derniere), 1)} que le
fonds de solidarité vieillesse verse pour des trimestres que personne n'a
cotisés, ${g.pourcentage(supprime, false, 2)} du PIB,
${enMilliards(comptes, supprime, derniere)}, et
${g.pourcentage(partSupprimee, false, 1)} des ressources en tout. L'assurance
chômage, elle, paie ce que le compte notionnel porte : pendant un chômage
indemnisé, il crédite les cotisations complémentaires qu'elle verse, les
${milliards(comptes.transfertOrganisme("chomage", derniere), 1)} de ${derniere},
et c'est la seule période non travaillée qu'il crédite, parce que c'est la
seule que quelqu'un paie. Cette recette-là reste à tous. <strong>Le
coefficient d'équilibre retire les deux autres</strong> : année
par année là où on les connaît, à part constante des ressources avant et
après, jusqu'à l'horizon du COR. Sans ce retrait, la proposition afficherait
${g.nombre(sansRetrait(horizon, "notionnel_liberal"), 2)} en
${solde.derniereAnnee} au lieu de
${g.nombre(horizon.coefficient("notionnel_liberal"), 2)}, et le système 2
${g.nombre(sansRetrait(horizon, "notionnel_retroactif"), 2)} au lieu
de ${g.nombre(horizon.coefficient("notionnel_retroactif"), 2)} ; en
${derniere}, l'écart est du même ordre :
${g.nombre(sansRetrait(ligneSolde, "notionnel_liberal"), 2)} contre
${g.nombre(ligneSolde.coefficient("notionnel_liberal"), 2)}. Ce que la
branche famille cesserait de verser à la retraite ne disparaît pas : il lui
reste, et ce qu'elle en fait est une décision de programme, pas un résultat de
ce modèle.</div>
`, "cout-transferts");
}

/**
 * Des années en plages : « en 2026 », « de 2026 à 2028 et en 2032 ». Une plage
 * ne réunit que des années qui se suivent.
 */
export function plagesDAnnees(annees) {
  const plages = [];
  for (const annee of annees) {
    const plage = plages[plages.length - 1];
    if (plage && plage.fin === annee - 1) plage.fin = annee;
    else plages.push({ debut: annee, fin: annee });
  }
  const mots = plages.map(({ debut, fin }) =>
    (debut === fin ? `en ${debut}` : `de ${debut} à ${fin}`));
  return [mots.slice(0, -1).join(", "), mots[mots.length - 1]].filter(Boolean).join(" et ");
}

/** Les quatre systèmes : ce qu'ils auraient coûté, ce qu'ils coûteraient. */
/**
 * La fourchette que l'écart du modèle au COR impose aux chiffres de la
 * proposition (action 147, étape 3). La page prend au modèle un RAPPORT de
 * masses ; la masse qu'il donne au système actuel ne croît pas tout à fait
 * comme la dépense du COR. Deux lectures l'encadrent : un écart PARTAGÉ par
 * toutes les règles laisse le rapport juste, et ce sont les chiffres de la
 * page ; un écart PROPRE au système actuel laisse juste la masse des systèmes
 * notionnels, et leur rapport doit être multiplié par la dérive
 * (`rapportDerive`). Depuis l'étape 19, la dérive ne passe sous un que
 * quelques années : la seconde lecture est presque partout la borne haute, et
 * le texte dit les années où elle allège la proposition, et de combien elle
 * s'en écarte. Le tableau donne les deux lectures pour la proposition, le seul
 * système qu'un lecteur vienne chercher.
 */
function coutFourchette(contexte) {
  const c = contexte.cout();
  const avenir = c.avenir;
  const solde = c.solde;
  const haut = c.soldeDerive;
  const fin = avenir.derniereAnnee;
  const debut = solde.premiereAnneeProjetee;
  const horizon = avenir.annee(fin);
  const plusBasse = avenir.projetees().reduce(
    (bas, ligne) => (ligne.derive < bas.derive ? ligne : bas), horizon);
  // Les années où la dérive passe sous un, les seules où la seconde lecture
  // allège la proposition. Elles ne se suivent pas toujours : 2026 à 2028, puis
  // 2032, depuis que la grille se règle sur chaque année (action 197).
  const sous = avenir.projetees().filter((ligne) => ligne.derive < 1)
    .map((ligne) => ligne.annee);
  const plages = plagesDAnnees(sous);
  const allege = `${plages.startsWith("en") ? "qu'" : "que "}${plages}, de
${g.pourcentage(1 - plusBasse.derive, false, 1)}${
  sous.length > 1 ? ` au plus en ${plusBasse.annee}` : ""}`;
  const dUnTrait = sous[sous.length - 1] === debut + sous.length - 1;
  const phraseSecondeLecture = sous.length === 0
    ? `La seconde lecture borne donc la proposition par le haut : elle
l'alourdit chaque année, de ${g.pourcentage(horizon.derive - 1, false, 1)} en
${fin}.`
    : `La seconde lecture est donc, à peu de chose près, la borne haute de la
proposition : elle ne l'allège ${allege}, et l'alourdit
${dUnTrait ? "ensuite" : "les autres années"}, de
${g.pourcentage(horizon.derive - 1, false, 1)} en ${fin}.`;
  const scenario = "notionnel_liberal";
  const moyenne = (bilan) => bilan.soldeMoyen(scenario, debut, bilan.derniereAnnee);
  const lignes = [
    [`Dépense de ses pensions contributives en ${fin}`,
      g.pourcentage(horizon.partPib(scenario), false, 1),
      g.pourcentage(horizon.partPibDerive(scenario), false, 1)],
    [`Solde moyen ${debut}-${solde.derniereAnnee}`,
      g.pourcentage(moyenne(solde), true, 2), g.pourcentage(moyenne(haut), true, 2)],
    [`Coefficient d'équilibre en ${solde.derniereAnnee}`,
      g.nombre(solde.annee(solde.derniereAnnee).coefficient(scenario), 2),
      g.nombre(haut.annee(haut.derniereAnnee).coefficient(scenario), 2)],
    [`Dette accumulée en ${c.dette.derniereAnnee}`,
      g.pourcentage(c.dette.horizon(scenario), false, 0),
      g.pourcentage(c.detteDerive.horizon(scenario), false, 0)],
  ];
  return `
<h3 class="intertitre">La fourchette que cet écart impose${bulleHypothesesCout()}</h3>
<p>Le rapport pris au modèle porte cet écart, et deux lectures
l'encadrent. <strong>Si l'écart est partagé
par tous les systèmes</strong>, parce que la grille compte mal qui part, quand
et avec quelle carrière, elle se trompe de la même façon sous toutes les
règles : le rapport est juste, et ce sont les chiffres de cette page.
<strong>S'il tient tout entier au système actuel</strong>, parce qu'une règle du
droit en vigueur est servie par la grille autrement que par le COR, la masse
des systèmes notionnels est juste et celle du système actuel fausse : le
rapport doit être multiplié par la dérive de l'année, qui va de
${g.nombre(plusBasse.derive, 3)} en ${plusBasse.annee} à
${g.nombre(horizon.derive, 3)} en ${fin}. Le COR attribue la baisse de sa
pension moyenne relative à des règles du droit en vigueur, qui tirent vers la
seconde lecture, et à des effets de population, l'âge des retraités ou des
carrières françaises courtes, qui tirent vers la première. La page suit trois
de ses hypothèses, sur l'Agirc-Arrco, les primes et l'entrée tardive des
fonctionnaires dans leur régime, et la masse de chaque génération porte les
carrières courtes de ceux qui sont arrivés en France adultes : l'écart qui
reste est de quelques points. ${phraseSecondeLecture} La vérité est entre les
deux colonnes.</p>
${g.tableau(
    ["La proposition libérale", "Si l'écart est partagé (cette page)",
      "Si l'écart est propre au système actuel"],
    lignes,
    ["", "nombre", "nombre"],
    "Ce que l'écart du modèle au COR peut déplacer dans les chiffres de la "
    + "proposition, selon qu'il est partagé ou propre au système actuel",
    true,
  )}
<p class="discret">Le système actuel ne bouge dans aucune des deux colonnes :
sa dépense est celle du COR. La garantie vieillesse non plus, qui n'est pas
lue sur la grille mais sur la distribution des pensions. Le
<a href="${g.DEPOT}/blob/main/docs/limites.md">§ 5 ter des limites</a> dit ce
qui réduirait l'écart, et donc la fourchette.</p>`;
}

/**
 * Les années où la page Coût dit ce que l'espérance de vie déplace de la
 * dépense : le milieu de la transition et l'horizon. Le Python les lit pour
 * fabriquer la table (`_agregats`).
 */
export const ANNEES_ESPERANCE_VIE = [2050, 2070];

/** Le nom de chaque hypothèse d'une variante dans les tableaux de la page. */
const NOMS_HYPOTHESES = { basse: "basse", centrale: "centrale", haute: "haute" };

/**
 * Ce qu'une variante de population de l'INSEE déplace du coût, en un tableau :
 * la dépense de chaque système aux années de la table, son solde à l'horizon,
 * son solde moyen, sous les trois hypothèses dans l'ordre. `table` est l'une
 * des trois tables figées (`esperanceVie`, `fecondite`, `migrations`) ;
 * `quoi`, ce que la légende dit de la variante. Rend aussi ce que chaque
 * hypothèse déplace de la dépense d'un système à l'horizon, en points.
 */
function tableauVariantes(table, quoi) {
  const hypotheses = table.hypotheses;
  const triple = (lire) => hypotheses
    .map((hypothese) => g.nombre(lire(hypothese) * 100, 2)).join(" / ");
  const lignes = SCENARIOS_COMPARES.map(([scenario, libelle]) => [
    nomScenario(scenario, libelle),
    ...table.annees.map((annee) => triple(
      (hypothese) => table.partPib(hypothese, scenario, annee))),
    triple((hypothese) => table.solde(hypothese, scenario)),
    triple((hypothese) => table.soldeMoyen(hypothese, scenario)),
  ]);
  const horizon = table.derniereAnnee;
  const ecart = (scenario, hypothese) => (
    table.partPib(hypothese, scenario, horizon)
    - table.partPib("centrale", scenario, horizon)) * 100;
  const points = (scenario, hypothese) => {
    const valeur = ecart(scenario, hypothese);
    return `${valeur >= 0 ? "+" : ""}${g.nombre(valeur, 2)} point`
      + (Math.abs(valeur) >= 2 ? "s" : "");
  };
  const html = g.tableau(
    ["Système", ...table.annees.map((annee) => `Dépense ${annee}`),
      `Solde ${horizon}`, `Solde moyen ${table.premiereAnnee}-${horizon}`],
    lignes,
    ["", "nombre", "nombre", "nombre", "nombre"],
    `Dépense et solde de chaque système sous les hypothèses ${quoi} basse, `
      + "centrale et haute de l'INSEE, en points de PIB",
    true,
  );
  const ordre = hypotheses.map((hypothese) => NOMS_HYPOTHESES[hypothese]).join(" / ");
  return { html, horizon, points, ordre };
}

/**
 * Ce que l'hypothèse d'espérance de vie de l'INSEE déplace du coût.
 *
 * LA PAGE EST CALCULÉE SOUS L'HYPOTHÈSE CENTRALE, et elle le reste : elle est
 * figée une fois sous la référence (action 150). Les deux variantes de la
 * table (`esperanceVie`, action 138, étape 7) disent ce qu'une longévité plus
 * courte ou plus longue de trois ans en 2070 en ferait, système par système.
 * Le système actuel la paie tout entière ; la proposition, dont le diviseur
 * la reporte sur la pension de chacun, à peine : c'est ce que le tableau
 * montre, et la phrase qui le suit le chiffre.
 */
function coutDetailEsperanceVie(contexte) {
  const { html, horizon, points, ordre } = tableauVariantes(
    contexte.agregats().esperanceVie, "d'espérance de vie");
  return g.depliant("Si l'on vit plus ou moins longtemps", `
<p>Cette page est calculée sous l'hypothèse centrale d'espérance de vie des
projections de population 2026 de l'INSEE. Ses deux variantes ôtent ou ajoutent
trois ans d'espérance de vie à la naissance en 2070 : le modèle y recompte les
retraités dans la pyramide de la variante, et les comptes notionnels y
divisent leur capital par une espérance de vie plus courte ou plus longue.</p>
${html}
<p>En ${horizon}, la dépense du système actuel varie de
${points("actuel", "basse")} sous la basse et de
${points("actuel", "haute")} sous la haute ; celle de la proposition
libérale, de ${points("notionnel_liberal", "basse")} et de
${points("notionnel_liberal", "haute")}. Le diviseur reporte la
longévité sur la pension de chacun, à mesure que les comptes remplacent les
droits d'avant : il ne l'absorbe tout entière qu'à l'horizon.</p>
<p class="discret">En points de PIB, sous chaque hypothèse dans l'ordre
${ordre}. La dépense du système actuel est celle du COR, que le modèle fait
suivre la pyramide de chaque variante, et le PIB ses 20-64 ans ; ses
ressources ne bougent pas. Le
<a href="${g.lien("/simuler")}">simulateur</a> offre le même réglage, sur une
carrière.</p>`, "cout-esperance-vie");
}

/**
 * Ce que les variantes de fécondité et de migrations de l'INSEE déplacent du
 * coût (action 138, étape 7), comme l'espérance de vie : une table figée par
 * composante (`fecondite`, `migrations`), un tableau chacune, dans une seule
 * section. Le diviseur ne les lit pas, mais les comptes de la proposition et
 * sa pension servie suivent la masse salariale de la variante, qui croît avec
 * ses actifs : sa dépense reste presque celle du central. Le simulateur n'offre
 * pas ce réglage, qui ne change pas une carrière.
 */
function coutDetailDemographie(contexte) {
  const agregats = contexte.agregats();
  const fecondite = tableauVariantes(agregats.fecondite, "de fécondité");
  const migrations = tableauVariantes(agregats.migrations, "de migrations");
  const horizon = fecondite.horizon;
  const ecarts = ({ points }, scenario) => `${points(scenario, "basse")} et
${points(scenario, "haute")}`;
  return g.depliant("Naissances et migrations", `
<p>Les deux variantes de fécondité des projections de population 2026 de
l'INSEE portent l'indicateur conjoncturel à 1,20 ou 1,70 enfant par femme, au
lieu de 1,45. Les enfants qui naissent en plus ou en moins n'arrivent parmi les
20-64 ans qu'à partir de 2046 : les retraités sont ceux du scénario central, et
seul le PIB, que le modèle fait suivre les 20-64 ans de la variante, en
bouge.</p>
${fecondite.html}
<p>Les deux variantes de migrations portent le solde migratoire à 70 000 ou
230 000 personnes par an, au lieu de 150 000. La pyramide en change dès 2024,
aux âges actifs comme aux âges de la retraite : le modèle y recompte les
retraités, dont les arrivées tardives, aux carrières plus courtes, et fait
suivre au PIB les 20-64 ans de la variante.</p>
${migrations.html}
<p>En ${horizon}, sous la basse et sous la haute, la dépense du système actuel
varie de ${ecarts(fecondite, "actuel")} sous la fécondité, de
${ecarts(migrations, "actuel")} sous les migrations ; celle de la proposition
libérale, de ${ecarts(fecondite, "notionnel_liberal")}, et de
${ecarts(migrations, "notionnel_liberal")}. Le diviseur ne voit pas qui
cotise, mais les comptes et les pensions de la proposition s'indexent sur la masse salariale de
la variante, qui croît plus vite quand la population active est plus
nombreuse : ils suivent le PIB, et la dépense de la proposition reste presque
celle du central. Ce qui en reste d'écart tient aux pensions liquidées avant
la bascule, que le droit revalorise sur les prix.</p>
<p class="discret">En points de PIB, sous chaque hypothèse dans l'ordre
${fecondite.ordre}. La dépense du système actuel est celle du COR, que le
modèle fait suivre la pyramide de chaque variante, et le PIB ses 20-64 ans ;
les ressources, en part de PIB, ne bougent pas. Le simulateur n'offre pas ce
réglage : la variante ne change ni une carrière ni le diviseur.</p>`,
  "cout-demographie");
}

function coutDetailScenarios(contexte) {
  const c = contexte.cout();
  const avenir = c.avenir;
  const soldeActuel = c.solde;
  const comptes = contexte.comptes();
  const depenses = contexte.depenses();
  const euros = c.anneeEuros;
  const derniere = depenses.derniereAnnee;
  const annees = c.annees.map((ligne) => ligne.annee);
  const bascule = contexte.base.annee_bascule;
  // Le repère extérieur : ce que le COR projette pour le système actuel à
  // l'horizon, LU dans son compte du système de retraite (scénario de
  // référence du dernier rapport). La constante qui le tenait, 14,2 %, était
  // celle du rapport de juin 2025 quand le dépôt porte celui de juin 2026.
  const corHorizon = contexte.comptes().depense(avenir.derniereAnnee);

  // Un scénario dont la courbe est exactement celle du système actuel serait
  // tracé PAR-DESSUS elle et la ferait disparaître : le graphique montrerait
  // alors une seule courbe en prétendant en montrer trois. On ne trace donc que
  // les scénarios qui s'en écartent, et la légende nomme les autres.
  const confondus = c.confondusAvecActuel();
  const numeros = SCENARIOS_COMPARES.filter(([scenario]) => confondus.includes(scenario))
    .map(([, libelle]) => libelle.split(".")[0]);
  const gloseActuel = numeros.length
    ? `et les scénarios ${numeros.join(" et ")}, qui lui sont confondus`
    : "";
  const courbes = SCENARIOS_COMPARES
    .filter(([scenario]) => !confondus.includes(scenario))
    .map(([scenario, libelle]) => new g.Serie(
      libelle,
      c.annees.map((ligne) => ligne.coutConstants(scenario) / 1000),
      COULEURS_SCENARIOS[scenario],
      scenario === "notionnel_liberal",
      scenario === "actuel" ? gloseActuel : "",
    ));
  const reference = c.cumul("actuel");
  const dernier = c.annee(derniere);
  const lignesPasse = SCENARIOS_COMPARES.map(([scenario, libelle]) => {
    const cumul = c.cumul(scenario);
    return [
      nomScenario(scenario, libelle),
      milliards(cumul, 0),
      scenario !== "actuel"
        ? g.pourcentage(cumul / reference - 1, true, 1)
        : "réf.",
      milliards(dernier.cout(scenario), 1),
      // La part de PIB suit la même règle que le coût : le rapport ne
      // multiplie que les droits directs de la base.
      g.pourcentage(dernier.partPibDe(scenario), false, 1),
    ];
  });
  // La part de PIB d'un scénario l'année « derniere », règle comprise.
  const partPibPasse = (scenario) => dernier.partPibDe(scenario);

  // CETTE LIGNE N'EST PAS UN « DONT ». La garantie a quitté la masse
  // contributive du scénario 6 — elle est financée par l'impôt, hors du compte
  // des cotisants —, si bien que la ligne du système 4 ne la porte plus : elle
  // s'y AJOUTE. Le mot « dont » en faisait une part d'un total qui ne la
  // contenait pas.
  lignesPasse.push([
    "<em>s'ajoute au système 4 : la garantie vieillesse, financée par "
      + "l'impôt</em>",
    milliards(c.cumul(COMPOSANTE_GARANTIE), 0),
    "—",
    milliards(dernier.cout(COMPOSANTE_GARANTIE), 1),
    g.pourcentage(dernier.partPibDe(COMPOSANTE_GARANTIE), false, 1),
  ]);
  // Et le total, qui est ce que le lecteur vient chercher.
  const cumulTotal = c.cumul("notionnel_liberal") + c.cumul(COMPOSANTE_GARANTIE);
  lignesPasse.push([
    "<strong>4. La proposition libérale, garantie comprise</strong>",
    milliards(cumulTotal, 0),
    g.pourcentage(cumulTotal / reference - 1, true, 1),
    milliards(dernier.cout("notionnel_liberal")
              + dernier.cout(COMPOSANTE_GARANTIE), 1),
    g.pourcentage(partPibPasse("notionnel_liberal")
                  + partPibPasse(COMPOSANTE_GARANTIE), false, 1),
  ]);

  const horizon = avenir.annee(avenir.derniereAnnee);
  const depart = avenir.annee(derniere);
  const referenceAvenir = avenir.cumul("actuel");
  const lignesAvenir = SCENARIOS_COMPARES.map(([scenario, libelle]) => {
    const cumul = avenir.cumul(scenario);
    return [
      nomScenario(scenario, libelle),
      milliards(horizon.coutConstants(scenario), 0),
      g.pourcentage(horizon.partPib(scenario), false, 1),
      milliards(cumul, 0),
      scenario === "actuel" ? "réf."
        : g.pourcentage(cumul / referenceAvenir - 1, true, 1),
      scenario === "actuel" ? "—" : milliards(avenir.ecartCumule(scenario), 0),
    ];
  });
  lignesAvenir.push([
    "<em>s'ajoute au système 4 : la garantie vieillesse, financée par "
      + "l'impôt</em>",
    milliards(horizon.coutConstants(COMPOSANTE_GARANTIE), 0),
    g.pourcentage(horizon.partPib(COMPOSANTE_GARANTIE), false, 1),
    milliards(avenir.cumul(COMPOSANTE_GARANTIE), 0),
    "—",
    "—",
  ]);
  // La garantie est une avance : ce que les successions en rendent vient en
  // moins, et la ligne nette est ce que l'impôt finance pour de bon.
  const reprisesHorizon = horizon.reprisesConstants();
  const reprisesCumul = avenir.cumulReprises();
  lignesAvenir.push([
    "<em>dont reprises sur les successions, au décès des bénéficiaires</em>",
    milliards(reprisesHorizon ? -reprisesHorizon : 0.0, 0),
    g.pourcentage(reprisesHorizon ? -horizon.partPibReprises() : 0.0, false, 1),
    milliards(reprisesCumul ? -reprisesCumul : 0.0, 0),
    "—",
    "—",
  ]);
  lignesAvenir.push([
    "<em>garantie nette des reprises</em>",
    milliards(horizon.garantieNetteConstants(), 0),
    g.pourcentage(horizon.partPib(COMPOSANTE_GARANTIE) - horizon.partPibReprises(),
                  false, 1),
    milliards(avenir.cumul(COMPOSANTE_GARANTIE) - reprisesCumul, 0),
    "—",
    "—",
  ]);
  // Le total de la proposition, garantie nette comprise : c'est le nombre
  // auquel la cascade du dépliant suivant aboutit. La ligne « 4 » au-dessus ne
  // porte que les pensions contributives.
  const cumulTotalAvenir = avenir.cumul("notionnel_liberal")
    + avenir.cumul(COMPOSANTE_GARANTIE) - reprisesCumul;
  lignesAvenir.push([
    "<strong>4. La proposition libérale, garantie nette comprise</strong>",
    milliards(horizon.coutConstants("notionnel_liberal")
              + horizon.garantieNetteConstants(), 0),
    g.pourcentage(horizon.partPib("notionnel_liberal")
                  + horizon.partPib(COMPOSANTE_GARANTIE)
                  - horizon.partPibReprises(), false, 1),
    milliards(cumulTotalAvenir, 0),
    g.pourcentage(cumulTotalAvenir / referenceAvenir - 1, true, 1),
    milliards(cumulTotalAvenir - referenceAvenir, 0),
  ]);

  const horizons = [];
  for (let millesime = 2030; millesime <= avenir.derniereAnnee; millesime += 10) {
    const ligne = avenir.annee(millesime);
    if (!ligne) continue;
    // La trajectoire du modèle est tenue en euros constants, et ses parts de PIB
    // en sont tirées : les milliards de la case sont les siens.
    horizons.push([String(millesime), g.nombre(ligne.dependance, 2)].concat(
      ["actuel", "notionnel_retroactif_employeur", "notionnel_liberal"]
        .map((scenario) => partEtMilliards(ligne.partPib(scenario),
          ligne.coutConstants(scenario))),
    ));
  }

  const manqueObs = -soldeActuel.annee(soldeActuel.derniereAnneeObservee).solde("actuel");
  const manqueFin = -soldeActuel.annee(soldeActuel.derniereAnnee).solde("actuel");
  // La garantie de l'horizon, et le total de la proposition avec elle, en
  // euros constants comme la trajectoire les tient.
  const garantieFin = horizon.coutConstants(COMPOSANTE_GARANTIE);
  const totalFin = horizon.coutConstants("notionnel_liberal") + garantieFin;
  // Ce que le modèle donnerait LUI-MÊME au système actuel — sa masse, à
  // l'échelle de la dernière année publiée —, et que la page ne prend plus
  // pour une projection : le contrôle que le COR lui oppose. La masse du
  // modèle part d'une dépense plus étroite que celle du COR, sans gestion ni
  // minimum vieillesse : c'est la croissance qui se compare, et son rapport
  // est la dérive. Depuis le 6 octobre 2026, les deux croissances se
  // rejoignent à l'horizon, et celle du modèle passe sous celle du COR entre
  // les deux, au plus bas l'année de la plus petite dérive.
  const premiereProjetee = avenir.premiereAnneeProjetee;
  const plusBasse = avenir.projetees().reduce(
    (bas, ligne) => (ligne.derive < bas.derive ? ligne : bas), horizon);
  const partModele = (ligne) => ligne.baseModele / ligne.coefficientConstants / ligne.pib;
  const croissanceModele = partModele(horizon) / partModele(avenir.annee(premiereProjetee));
  const croissanceCor = corHorizon / comptes.depense(premiereProjetee);
  const corFin = corHorizon * horizon.pib * horizon.coefficientConstants;
  const decomposee = avenir.decomposition(avenir.premiereAnneeProjetee);
  const [tetesModele, pensionModele] = decomposee.get(avenir.derniereAnnee) ?? [1, 1];
  const decomposition = comptes.decomposition;
  const tetesCor = decomposition.indiceCroissance("retraites", premiereProjetee,
                                                  avenir.derniereAnnee);
  const pensionCor = decomposition.indice("pension_relative", "ensemble", premiereProjetee,
                                          avenir.derniereAnnee);
  return g.depliant("Les quatre systèmes comparés, du passé jusqu'à 2070", `
<p>La carte du haut ne montre que la proposition. Voici les quatre systèmes que
le site compare, sur le passé puis sur l'avenir. Le
« système actuel » de ces tableaux est la ligne de référence, pas un
équilibre : il manque de
${g.pourcentage(manqueObs, false, 2)}
du PIB en ${soldeActuel.derniereAnneeObservee},
${enMilliards(comptes, manqueObs, soldeActuel.derniereAnneeObservee)}, et de
${g.pourcentage(manqueFin, false, 2)}
en ${soldeActuel.derniereAnnee},
${enMilliards(comptes, manqueFin, soldeActuel.derniereAnnee)}${auPib(comptes, soldeActuel.derniereAnnee)}
— comparer un scénario à lui, c'est le
comparer à un système qui dérive.</p>

<h3 class="intertitre">Ce qu'ils auraient coûté depuis ${c.premiereAnnee}</h3>
<p>La dépense observée n'est pas modélisée : elle est ce qu'elle est. Ce qui est
modélisé, c'est le <strong>rapport</strong> entre ce qui a été versé et ce que
chaque système aurait versé aux mêmes retraités — la moyenne des écarts de
pension, pondérée par le poids de chaque génération dans la masse de l'année.
Il ne s'applique qu'aux <strong>pensions de répartition obligatoire</strong>,
${g.pourcentage(dernier.partRepartition, false, 1)} de la dépense
vieillesse-survie en ${derniere} : l'aide à l'autonomie, la retraite
supplémentaire et le minimum vieillesse ne sont la pension d'aucun des quatre
systèmes. Avant ${depenses.premiereAnneeVentilee}, que la DREES ne ventile
pas, la part de cette année-là est reconduite.
Les poids sont les effectifs réels de chaque génération, lus dans la pyramide
des âges de l'INSEE. Dans chacune, chaque cas type survit, depuis son départ,
au rythme du vingtile de niveau de vie où son diviseur le range, à nombre de
décès égal : la pyramide garde ses survivants, et seule change leur
répartition entre fortes et faibles pensions. Le salarié reconnu inapte au
travail et le salarié ex-invalide, comptés avec le salarié au SMIC dans le
dépliant « Ce que chaque carrière type pèse dans ces chiffres », survivent,
eux, l'un au rythme des inaptes de la Cnav, l'autre au rythme de ses
ex-invalides. Les écarts viennent des treize cas types croisés avec
${c.generations.length} générations, de ${c.generations[0]} à
${c.generations[c.generations.length - 1]}.</p>

${g.graphique(
    `Coût annuel des quatre systèmes, ${c.premiereAnnee}-${derniere}, `
    + `en milliards d'euros constants de ${euros}`,
    annees, courbes, `Md € ${euros}`)}

${g.tableau(
    ["Système", `Cumul ${c.premiereAnnee}-${derniere}`, "Écart",
      `Coût ${derniere}`, `Part du PIB ${derniere}`],
    lignesPasse,
    ["", "nombre", "nombre", "nombre", "nombre"],
    `Ce que les quatre systèmes auraient coûté de ${c.premiereAnnee} à ${derniere}`,
    true,
  )}


<p class="discret"><strong>La ligne du système 4 ne porte que ses pensions
contributives.</strong> La garantie vieillesse est financée par l'impôt et non
par les cotisations : elle est tenue hors du compte des cotisants, et ne s'y
trouve donc pas comprise. C'est pour cela que les systèmes 3 et 4 affichent le
même montant sur ce passé : avant la bascule ils prélèvent les mêmes taux, et
seule la garantie les sépare. Elle s'y ajoute, ligne suivante, et la dernière
ligne donne le total.</p>

<p>Le système 2 aurait coûté ${milliards(c.cumul("notionnel_retroactif"), 0)}
au lieu de ${milliards(reference, 0)}. Cet écart mesure tout autre chose que l'effet des
comptes notionnels. Il mesure deux choses qui n'ont rien à voir avec eux : ce
scénario ne porte au compte que la <strong>part salariale</strong> de la
cotisation, là où le système 3 y ajoute la part patronale et coûte
${milliards(c.cumul("notionnel_retroactif_employeur"), 0)}, et il applique une
<a href="${g.lien("/methode", "indexation")}">règle d'indexation</a> dont la page
Méthode montre qu'elle domine tout le reste.</p>

<h3 class="intertitre">Ce qu'ils coûteraient d'ici ${avenir.derniereAnnee}</h3>
<p>Le système actuel de ce tableau est <strong>celui du Conseil d'orientation
des retraites</strong>, année par année : ${g.pourcentage(corHorizon, false, 1)}
du PIB en ${avenir.derniereAnnee}, ${g.milliards(corFin)} en euros constants de
${euros}, le chiffre de son rapport. Les trois autres en sont tirés par le
<strong>rapport</strong> de masses du modèle, sans dimension, comme dans les
cartes du haut : la page ne porte qu'une dépense pour le système actuel, et
c'est la dépense officielle.</p>
<div class="note vigilance"><strong>Point de vigilance : le modèle ne refait
la projection du COR qu'à quelques points près.</strong> Mise à l'échelle de la
dépense de ${derniere}, sa propre masse de pensions ferait croître la part du
système actuel dans le PIB de ${g.pourcentage(croissanceModele - 1, false, 0)}
de ${premiereProjetee} à ${avenir.derniereAnnee}, quand le COR la fait croître
de ${g.pourcentage(croissanceCor - 1, false, 0)} ; entre les deux, elle passe
sous la sienne, de ${g.pourcentage(1 - plusBasse.derive, false, 1)} au plus en
${plusBasse.annee}. Le nombre de retraités, le modèle le suit : sur ces années,
il en compte ${g.pourcentage(tetesModele - 1, false, 0)} de plus, le COR
${tetesCor === null ? "—" : g.pourcentage(tetesCor - 1, false, 0)}. La pension
moyenne rapportée au revenu d'activité moyen, il la suit moins bien : elle
recule de ${pensionCor === null ? "—" : g.pourcentage(1 - pensionCor, false, 0)}
chez le COR et de ${g.pourcentage(1 - pensionModele, false, 0)} dans le modèle,
dont les treize carrières types, commencées au même âge à chaque génération,
gardent un ${g.terme("taux de remplacement")} que le COR fait reculer
davantage. C'est pourquoi
aucune dépense du système actuel n'est prise au modèle sur cette page ; le
rapport qu'on lui prend, lui, porte encore cet écart, et
<a href="${g.DEPOT}/blob/main/docs/limites.md">le § 5 ter des limites</a> dit
ce qu'il déplace.</div>

${g.tableau(
    ["Système", `Coût ${avenir.derniereAnnee}`,
      `Part du PIB ${avenir.derniereAnnee}`,
      `Cumul ${avenir.premiereAnneeProjetee}-${avenir.derniereAnnee}`, "Écart",
      "Dont économie"],
    lignesAvenir,
    ["", "nombre", "nombre", "nombre", "nombre", "nombre"],
    `Ce que chaque système coûterait d'ici ${avenir.derniereAnnee}`,
    true,
  )}
<p class="discret">Le cumul porte sur les seules années projetées, en euros
constants de ${euros}. Comme sur le passé, la garantie vieillesse s'ajoute à
la ligne du système 4, et la dernière ligne donne le total, net de ce que les
successions rendent. <strong>Les trois systèmes notionnels comparés ici sont
des contrefactuels</strong> : ils supposent
recalculées les pensions de gens qui les perçoivent depuis trente ans, ce
qu'aucun droit ne permettrait. Ils répondent à « qu'aurait donné cette règle
si elle avait toujours été la nôtre ? », pas à « que se passerait-il si on la
votait demain ? ». Le modèle sait aussi calculer la seconde question — des
variantes où les droits acquis sont conservés et la règle nouvelle ne vaut que
pour la suite —, mais le site ne les compare plus : la proposition du parti est
rétroactive, et c'est elle qu'il s'agit de chiffrer.</p>
${coutFourchette(contexte)}

<h3 class="intertitre">Ce qui pousse la dépense, et ce qui la retient</h3>
${g.tableau(
    ["Horizon", "65 ans et plus par 20-64 ans", "Système actuel",
      "Compte notionnel, les deux parts", "La proposition libérale"],
    horizons,
    ["", "nombre", "nombre", "nombre", "nombre"],
    "Dépendance démographique et part de la dépense dans le PIB, par "
    + `horizon, et ce qu'elle vaut en milliards d'euros constants de ${euros}`,
    true,
  )}
<p class="discret">La première colonne est le rapport de dépendance
démographique de l'INSEE : ${g.nombre(depart.dependance, 2)} personne de 65 ans
ou plus par personne de 20 à 64 ans en ${derniere},
${g.nombre(horizon.dependance, 2)} en ${avenir.derniereAnnee}. C'est lui qui
pousse la dépense, et il n'est l'objet d'aucun choix. Ce qui la retient, dans le
système actuel, est l'indexation sur les prix : elle fait décrocher les pensions
des salaires, génération après génération. Les comptes notionnels font la même
chose autrement, par le diviseur d'espérance de vie, mais ils le font
<em>explicitement</em>, et à l'acquisition plutôt qu'au versement.</p>
<p class="discret">Ici aussi, la colonne de la proposition ne porte que
ses <strong>pensions contributives</strong> : sa
garantie vieillesse y ajoute
${g.pourcentage(horizon.partPib(COMPOSANTE_GARANTIE), false, 1)} du PIB en
${avenir.derniereAnnee}, ${g.milliards(garantieFin)}, ce qui porte son total à
${g.pourcentage(horizon.partPib("notionnel_liberal")
                + horizon.partPib(COMPOSANTE_GARANTIE), false, 1)},
${g.milliards(totalFin)}, ou
${g.pourcentage(horizon.partPib("notionnel_liberal")
                + horizon.partPib(COMPOSANTE_GARANTIE)
                - horizon.partPibReprises(), false, 1)},
${g.milliards(totalFin - horizon.reprisesConstants())}, net des reprises
sur succession. Les milliards sont, comme au-dessus, des euros constants de
${euros}, ceux de la trajectoire : la part de PIB du COR,
multipliée par le PIB que ses hypothèses projettent.</p>
`, "cout-scenarios");
}

/**
 * Ce que chaque système AJOUTE à la cascade par rapport à celui qui le précède
 * dans `SCENARIOS_MONTRES` : son étiquette, posée sous la colonne, et ce que
 * l'étiquette ne peut pas dire, redit dans le tableau des chiffres.
 *
 * LA CHAÎNE N'EST PAS ÉCRITE ICI, et c'est tout l'objet de ce dictionnaire.
 * L'ordre des marches est celui de `SCENARIOS_MONTRES`, seul endroit du site
 * où les systèmes sont listés ; ce dictionnaire ne fait que NOMMER chacun
 * d'eux. Ajouter un système à la liste ajoute donc sa marche, et `test_web`
 * refuse un système qui n'aurait pas son nom ici — c'est la seule chose qu'une
 * main doive écrire.
 *
 * Les accolades sont remplies par `libellesCascade` : un taux, une année, une
 * part qui change d'une année à l'autre. Aucun nombre n'est écrit en toutes
 * lettres, sous peine qu'un réglage de la page démente son étiquette.
 */
export const MARCHES_SYSTEMES = {
  notionnel_retroactif: [
    "Pensions recalculées",
    "la part salariale seule, rendue au franc le franc : diviseur "
    + "d'espérance de vie, indexation du capital sur les salaires, et retrait "
    + "de tous les autres avantages non contributifs — minimum contributif, "
    + "trimestres gratuits, majorations pour enfants, départs anticipés",
  ],
  notionnel_retroactif_employeur: [
    "Part patronale au compte",
    "ce que l'employeur verse ouvre désormais un droit à celui qui le voit "
    + "passer ; c'est la seule chose qui sépare cette marche de la précédente",
  ],
  // La marche de la proposition porte AUSSI son âge légal : les deux mesures
  // ne sont pas calculées l'une sans l'autre, et la marche le dit plutôt que
  // de prêter au taux ce que le report fait.
  notionnel_liberal: [
    "Cotisation unique de {taux}{et_age}",
    "un taux unique pour tous les statuts, parts salariale et patronale "
    + "additionnées, sur les seuls droits acquis à compter de {bascule}"
    + "{glose_age}",
  ],
};

/** Les trois marches qui ne sont pas des systèmes, et leur place dans la chaîne. */
const MARCHE_REVERSION = "reversion";
const MARCHE_REPRISES = "reprises";
export const MARCHES_HORS_SYSTEMES = {
  [MARCHE_REVERSION]: [
    "Réversion supprimée",
    "{reversion} de la masse versée cette année-là, et le premier avantage "
    + "non contributif du système : les comptes notionnels ne rendent que ce "
    + "que l'assuré a cotisé",
  ],
  [COMPOSANTE_GARANTIE]: [
    "Garantie vieillesse",
    "le plancher individualisé qui remplace l'ASPA, financé par l'impôt et "
    + "non par les cotisations : il s'AJOUTE à la dépense",
  ],
  [MARCHE_REPRISES]: [
    "Reprises sur successions",
    "la garantie est une avance, et le décès du bénéficiaire la rend sur sa "
    + "succession : {reprise} de ce qu'elle a versé",
  ],
};

/**
 * Ce que les accolades des étiquettes valent cette année-là. Tout nombre qu'une
 * étiquette affiche passe par ici : le taux de la proposition est un réglage
 * que l'adresse porte, et la part de réversion tombe d'un dixième aujourd'hui à
 * un dix-huitième en 2070.
 */
export function libellesCascade(contexte, partDerives, partReprise) {
  const base = contexte.base;
  const ageLegal = base.age_legal_liberal ?? null;
  return {
    taux: g.pourcentage(base.taux_cotisation_liberal, false, 0),
    bascule: String(base.annee_bascule),
    reversion: g.pourcentage(partDerives, false, 1),
    reprise: g.pourcentage(partReprise, false, 0),
    et_age: ageLegal === null ? "" : `, départ à ${age(ageLegal)}`,
    glose_age: ageLegal === null ? "" : (
      ` ; et un âge légal de ${age(ageLegal)} : qui partait plus tôt part `
      + "plus tard, et touche une pension plus forte moins longtemps"
    ),
  };
}

/** Remplit les accolades d'un gabarit d'étiquette. */
function remplirLibelle(gabarit, libelles) {
  return gabarit.replace(/\{(\w+)\}/g, (entier, cle) => (
    cle in libelles ? libelles[cle] : entier));
}

/** Une marche nommée, ses accolades remplies, son montant en milliards. */
function marcheCascade(code, valeur, libelles) {
  const [gabarit, glose] = MARCHES_SYSTEMES[code] || MARCHES_HORS_SYSTEMES[code];
  return new g.Marche(remplirLibelle(gabarit, libelles), valeur / 1000,
                      false, "", remplirLibelle(glose, libelles));
}

/**
 * Les marches qui vont du système actuel à la proposition, dans l'ordre de
 * `SCENARIOS_MONTRES`.
 *
 * ELLES SONT EXACTEMENT ADDITIVES, et ce n'est pas un hasard : le modèle
 * (`masse_du_scenario`, dans le Python) écrit la masse d'un système comme la
 * part DIRECTE de la base multipliée par son rapport, plus la réversion s'il
 * la sert. Une différence de deux rapports appliquée à la même part directe
 * est donc la contribution propre du changement qui les sépare, et leur somme
 * vaut l'écart des deux totaux au centime. Un contrôle des affirmations le vérifie plutôt que d'en croire ce
 * commentaire (`cascade_somme_exactement`, dans ``tests/test_affirmations.py``).
 *
 * L'ORDRE EST CELUI DE `SCENARIOS_MONTRES`, et il n'est écrit nulle part
 * ailleurs. C'est ce qui fait que la figure suit le site : le jour où un
 * système entre dans la liste ou en sort, la cascade gagne ou perd sa marche
 * sans qu'on ait à rouvrir cette fonction.
 *
 * `partReprise` est ce que les successions rendent de la garantie, en fraction
 * de ce qu'elle a versé. Une FRACTION, et non un montant : le compte du COR ne
 * porte pas les reprises, et le seul emprunt qu'on fasse au modèle est celui
 * qu'on lui fait partout ailleurs dans cette page — un rapport sans dimension,
 * jamais un niveau.
 */
export function marchesCascade(base, partDerives, rapports, libelles, partReprise = 0.0) {
  const directe = base * (1.0 - partDerives);
  const marches = [marcheCascade(MARCHE_REVERSION, -base * partDerives, libelles)];
  let precedent = 1.0;
  for (const code of SCENARIOS_MONTRES.slice(1)) {
    marches.push(marcheCascade(code, directe * (rapports[code] - precedent), libelles));
    precedent = rapports[code];
  }
  // La garantie n'est pas un système : elle s'ajoute par-dessus, et le cumul
  // ne repart donc pas d'elle. Les reprises viennent en moins de ce qu'elle a
  // versé — une FRACTION, jamais un niveau emprunté à une autre série.
  const garantie = directe * rapports[COMPOSANTE_GARANTIE];
  marches.push(marcheCascade(COMPOSANTE_GARANTIE, garantie, libelles));
  if (partReprise) {
    marches.push(marcheCascade(MARCHE_REPRISES, -garantie * partReprise, libelles));
  }
  return marches;
}

/**
 * Les années que le sélecteur de la cascade propose : l'année mesurée, celle de
 * la bascule, puis les décennies jusqu'à l'horizon. Pas toutes les années du
 * compte — quarante-six liens ne se lisent pas, et rien ne distingue 2043 de
 * 2044.
 */
const PAS_ANNEES_CASCADE = 10;

/**
 * Les millésimes offerts, dans l'ordre, sans doublon. L'année MESURÉE ouvre la
 * liste : c'est la seule qui ne soit pas une projection, et c'est d'elle que
 * vient le chiffre que tout le monde cite. La BASCULE suit, parce que c'est la
 * première année où la proposition s'applique. Le reste est décennal.
 */
export function anneesCascade(solde, bascule) {
  const obs = solde.derniereAnneeObservee;
  const fin = solde.derniereAnnee;
  const annees = [obs, Math.max(bascule, obs)];
  const debut = (Math.floor(Math.max(bascule, obs) / PAS_ANNEES_CASCADE) + 1)
    * PAS_ANNEES_CASCADE;
  for (let annee = debut; annee <= fin; annee += PAS_ANNEES_CASCADE) {
    annees.push(annee);
  }
  if (annees[annees.length - 1] !== fin) { annees.push(fin); }
  const vues = [];
  for (const annee of annees) {
    if (!vues.includes(annee) && annee >= obs && annee <= fin) { vues.push(annee); }
  }
  return vues;
}

/**
 * L'année que l'adresse demande, ou l'année mesurée. Une année hors de la liste
 * est RAMENÉE plutôt que refusée : une adresse partagée puis rejouée après que
 * le compte a avancé d'un millésime doit afficher la cascade, pas une erreur.
 */
function anneeCascade(solde, bascule, regards) {
  const offertes = anneesCascade(solde, bascule);
  const demandee = (regards || {}).cascade || "";
  if (estEntier(demandee) && offertes.includes(Number(demandee))) {
    return Number(demandee);
  }
  return offertes[0];
}

/**
 * Les millésimes que les schémas de Sankey proposent : CEUX DE LA CASCADE, À
 * COMPTER DE LA BASCULE. Avant elle, la proposition n'est pas appliquée, et son
 * schéma serait celui du système actuel sous un autre nom : l'année mesurée
 * n'est donc offerte que si la bascule l'a précédée. La liste n'est jamais vide
 * — la bascule est bornée à l'horizon du compte.
 */
export function anneesFlux(solde, bascule) {
  return anneesCascade(solde, bascule).filter((annee) => annee >= bascule);
}

/** L'année que l'adresse demande aux schémas, ou la première offerte. */
export function anneeFlux(solde, bascule, regards) {
  const offertes = anneesFlux(solde, bascule);
  const demandee = (regards || {}).flux || "";
  if (estEntier(demandee) && offertes.includes(Number(demandee))) {
    return Number(demandee);
  }
  return offertes[0];
}

/**
 * Le PIB qui convertit une part en milliards, et s'il est celui de l'année.
 *
 * LE COMPTE DU COR TIENT SES DEUX BOUTS EN PART DU PIB, de 2002 à 2070 ; le
 * PIB, lui, n'est publié que jusqu'à l'année mesurée. Au-delà, la cascade suit
 * la règle du site entier, `pibDeConversion` : la même part du PIB de la
 * dernière année publiée.
 *
 * ELLE EN SUIVAIT UNE AUTRE JUSQU'AU 23 SEPTEMBRE 2026 : le PIB que le modèle
 * projette, en euros courants de l'année. La dépense de 2070 y valait
 * 1 278 milliards, quand la carte du haut en donne 458 au même endroit, pour la
 * même part du PIB, et rien sur la page ne permettait de réconcilier les deux
 * montants — l'un portait quarante-cinq ans d'inflation et de croissance
 * supposées, l'autre aucune.
 *
 * Le second terme du couple dit lequel des deux on a pris, et la page l'écrit
 * sous la figure : un milliard de 2060 n'est pas une dépense de 2060, c'est la
 * même part de l'économie d'aujourd'hui, et cela ne se devine pas.
 */
function pibCascade(contexte, annee) {
  const comptes = contexte.comptes();
  return [pibDeConversion(comptes, annee), annee <= comptes.pib.derniereAnnee];
}

/**
 * Le solde visé tel que l'adresse l'écrit : en points de PIB, « -1.5 », au
 * millième de PIB, que deux soldes de la liste ne partagent pas.
 */
function soldeEnAdresse(solde) {
  return String(Math.round(solde * 1000) / 10);
}

/**
 * Le solde que l'adresse demande au tableau des leviers, parmi ceux que la
 * table porte, ou l'équilibre. Un solde hors de la liste est RAMENÉ à
 * l'équilibre plutôt que refusé, comme une année de la cascade à l'année
 * mesurée.
 */
function soldeVise(leviers, regards) {
  const demande = (regards || {}).solde;
  const trouve = leviers.soldesVises.find((solde) => soldeEnAdresse(solde) === demande);
  return trouve === undefined ? 0 : trouve;
}

/**
 * Les regards que l'adresse de la page Coût porte, chacun ramené à une valeur
 * offerte : une année, ou un solde visé.
 *
 * TROIS SÉLECTEURS, ET CHACUN GARDE LES AUTRES : choisir l'année des schémas ne
 * doit pas ramener la cascade à la sienne, ni l'inverse, ni le solde que vise
 * le tableau des leviers. Seules les valeurs RAMENÉES voyagent, jamais le texte
 * de l'adresse : recopié dans un lien, il y porterait n'importe quoi.
 */
function vuesCout(contexte, regards) {
  const demandes = regards || {};
  const solde = contexte.cout().solde;
  const bascule = contexte.base.annee_bascule;
  const vues = {};
  if ("cascade" in demandes) { vues.cascade = anneeCascade(solde, bascule, demandes); }
  if ("flux" in demandes) { vues.flux = anneeFlux(solde, bascule, demandes); }
  if ("solde" in demandes) {
    vues.solde = soldeEnAdresse(soldeVise(contexte.agregats().leviers, demandes));
  }
  return vues;
}

/**
 * L'adresse de la page Coût, ce regard posé sur `valeur`, les autres gardés.
 * Les réglages de modélisation que `g.lien` porte déjà sont conservés : un
 * sélecteur change ce qu'on REGARDE, jamais sous quelles règles la page se
 * calcule.
 */
function lienVue(vues, cle, valeur) {
  const poses = { ...vues, [cle]: valeur };
  const requete = Object.keys(poses).sort().map((nom) => `${nom}=${poses[nom]}`).join("&");
  return g.lienAvecRequete("/cout", [g.options(), requete].filter(Boolean).join("&"));
}

/**
 * De la dépense d'une année à celle de la proposition, mesure par mesure.
 *
 * CE QUE CETTE SECTION AJOUTE AUX TABLEAUX QUI LA PRÉCÈDENT, c'est le CHEMIN.
 * Les quatre systèmes y sont comparés deux à deux, ce qui dit de combien ils
 * s'écartent et jamais par quoi ; le lecteur doit soustraire de tête quatre
 * fois pour savoir laquelle des décisions du programme pèse. Une cascade le
 * montre d'un coup, et elle porte en plus une vérification que le tableau n'a
 * pas : les marches somment exactement à l'écart des deux totaux, ou la
 * dernière barre ne retombe pas où elle devrait.
 *
 * L'ANNÉE SE CHOISIT, et il le fallait. À l'année mesurée, la cotisation unique
 * ne déplace rien : elle ne vaut que pour les droits acquis à compter de la
 * bascule, et aucun retraité de cette année-là n'en a acquis un seul sous
 * elle. Une cascade figée sur cette année montrerait donc la mesure centrale du
 * programme à zéro, sans rien dire. Une cascade figée sur l'horizon perdrait le
 * chiffre que tout le monde cite. Le sélecteur rend les deux, et les
 * quarante-cinq années entre elles.
 *
 * UN SEUL PÉRIMÈTRE, DE BOUT EN BOUT : le compte du COR, qui tient ses deux
 * bouts de 2002 à 2070. La page portait deux cascades sur deux périmètres,
 * dont l'une empruntait son niveau à la trajectoire du modèle ; il n'en reste
 * qu'une, et rien ne traverse plus d'une série à l'autre. Ce qu'on emprunte
 * encore au modèle est ce qu'on lui emprunte partout ailleurs sur cette page :
 * des RAPPORTS sans dimension — les masses relatives des systèmes, et la part
 * de la garantie que les successions rendent.
 *
 * `regards` porte l'année demandée. C'est une VUE et non un réglage : elle ne
 * change aucun chiffre, elle choisit lequel on montre, et elle ne voyage pas
 * vers les autres pages — voir `VUES_DE_PAGE`.
 */
function coutDetailCascade(contexte, regards = null) {
  const c = contexte.cout();
  const solde = c.solde;
  const avenir = c.avenir;
  const base = contexte.base;
  const bascule = base.annee_bascule;

  const obs = solde.derniereAnneeObservee;
  const offertes = anneesCascade(solde, bascule);
  const annee = anneeCascade(solde, bascule, regards);
  const ligne = solde.annee(annee);
  const [pib, publie] = pibCascade(contexte, annee);
  const comptes = contexte.comptes();
  const anneePib = comptes.pib.derniereAnnee;

  // La dépense de l'année, en millions : une part du PIB multipliée par le
  // PIB. À l'année mesurée, cela redonne exactement ce que le COR publie.
  const depense = ligne.depense("actuel") * pib;
  const partDirecte = depense * (1.0 - ligne.partDerives);
  // Ce que les successions rendent de la garantie, en fraction de ce qu'elle a
  // versé : un rapport, seule chose que le compte du COR ne porte pas et qu'on
  // aille chercher dans la trajectoire.
  const projetee = avenir.annee(annee);
  const garantieModele = projetee ? projetee.coutConstants(COMPOSANTE_GARANTIE) : 0.0;
  const partReprise = (projetee && garantieModele)
    ? projetee.reprisesConstants() / garantieModele : 0.0;
  let arriveeMeur = partDirecte * (ligne.rapports.notionnel_liberal
    + ligne.rapports[COMPOSANTE_GARANTIE]);
  arriveeMeur -= partDirecte * ligne.rapports[COMPOSANTE_GARANTIE] * partReprise;

  const libelles = libellesCascade(contexte, ligne.partDerives, partReprise);
  const marches = [
    new g.Marche("Système actuel", depense / 1000, true, "var(--actuel)",
      `${sansNumero(LIBELLES_SYSTEMES.actuel)} : la dépense de retraite `
      + (publie ? `mesurée en ${annee}`
        : `que le compte du COR projette pour ${annee}`)),
  ].concat(
    marchesCascade(depense, ligne.partDerives, ligne.rapports, libelles, partReprise),
    [new g.Marche("La proposition", arriveeMeur / 1000, true, "var(--liberal)",
      `${sansNumero(LIBELLES_SYSTEMES.notionnel_liberal)} : pensions `
      + "contributives et garantie vieillesse, nette de ce que les successions "
      + "en rendent")],
  );
  const figure = g.cascade(
    `De la dépense du système actuel à celle de la proposition en ${annee}, `
    + "mesure par mesure, en milliards d'euros",
    marches, publie ? `Md € ${annee}` : `Md €, au PIB de ${anneePib}`,
    1, 0, "Mesure");

  const ecart = (depense - arriveeMeur) / 1000;
  const vues = vuesCout(contexte, regards);
  const choix = g.bascule(
    "Année décomposée",
    offertes.map((millesime) => [String(millesime), lienVue(vues, "cascade", millesime)]),
    String(annee));
  // La phrase sur la cotisation unique ne vaut que tant qu'elle ne déplace
  // rien, c'est-à-dire avant la bascule.
  const noteBascule = annee < bascule ? `
<div class="note vigilance"><strong>La cotisation unique ne déplace rien en
${annee}, et c'est normal.</strong> Elle ne vaut que pour les droits acquis à
compter de la bascule, en ${bascule} : aucun retraité de ${annee} n'en a acquis un
seul sous elle, et sa marche est donc plate. Le chiffre a été calculé, et il
vaut zéro. C'est la mesure centrale du programme : pour la voir peser, prenez
une année plus tardive dans le sélecteur ci-dessus. Les reprises sur
successions sont dans le même cas.</div>
` : "";
  const sourcePib = publie
    ? `Les milliards sont ceux du PIB que l'INSEE publie pour ${annee}.`
    : `Le PIB n'est publié que jusqu'en ${anneePib} ; au-delà, les milliards `
      + `sont ceux de la même part du PIB de ${anneePib}, comme partout sur le `
      + `site : la dépense de ${annee} ramenée à l'économie d'aujourd'hui, sans `
      + "hypothèse de croissance ni d'inflation.";
  return g.depliant(
    `De ${milliards(depense, 0)} à ${milliards(arriveeMeur, 0)} : `
    + "ce que chaque mesure déplace", `
<p>Les tableaux du dessus comparent quatre systèmes deux à deux. Ils disent de
combien ils s'écartent ; ils ne disent pas <em>par quoi</em>. Voici le chemin :
on part de la dépense du système actuel, on applique les mesures de la
proposition l'une après l'autre, et l'on arrive à la sienne. La somme des
marches vaut exactement l'écart des deux totaux : sans cela, la dernière barre
ne retomberait pas où elle retombe.</p>

${choix}

<p>En ${annee}, la dépense passe de ${milliards(depense, 0)} à
${milliards(arriveeMeur, 0)}${auPib(comptes, annee)}, soit
${milliards(ecart * 1000, 0)} de moins,
${g.pourcentage(ecart * 1000 / depense, false, 0)} de la facture. Tout est
pris sur le compte du <a href="${g.lien("/methode", "sources")}" data-vers="sources">Conseil
d'orientation des retraites</a>, le même que les cartes du haut, et il tient ses deux bouts
jusqu'en ${solde.derniereAnnee}.</p>

${figure}
${noteBascule}
<p class="discret">${sourcePib} Une année antérieure à ${obs} n'est pas offerte :
ce que chaque système aurait coûté sur le passé est dans le dépliant précédent,
à sa place, celle d'un contrefactuel.</p>

<div class="note"><strong>Une décomposition est séquentielle, et l'ordre
compte.</strong> Chaque marche est l'effet de sa mesure <em>sachant celles qui
la précèdent</em>, jamais son effet prise seule : la part patronale portée au
compte pèse d'autant plus que la part salariale a déjà été recalculée, et la
garantie d'autant moins que les pensions contributives sont plus hautes. Un
autre ordre donnerait d'autres marches, jamais un autre total. L'ordre retenu
est celui de la construction du compte : on retire ce que le système ne sert
plus, on recalcule ce qu'il sert, on dit avec quelles cotisations, puis on pose
le plancher par-dessus.</div>

<div class="note"><strong>Une dépense n'est pas un solde.</strong> Cette
cascade ne montre qu'un côté du compte : ce qui sort. La proposition change
aussi ce qui rentre : ${g.pourcentage(base.taux_cotisation_liberal, false, 0)}
sur l'assiette des revenus d'activité, sans les impôts affectés ni les
transferts qui payaient des droits supprimés. Et un système qui coûterait
moitié moins servirait moitié moins, ce qui est une autre affaire. Le dépliant
« recettes et dépenses, poste par poste » porte les deux côtés, et celui du
coefficient d'équilibre dit ce qui manque.</div>
`, "cout-cascade");
}

/**
 * Le coefficient d'équilibre : de combien il faudrait rogner, ou pouvoir
 * servir. `regards` porte le solde que vise le tableau des leviers.
 */
function coutDetailEquilibre(contexte, regards = null) {
  const c = contexte.cout();
  const solde = c.solde;
  const comptes = contexte.comptes();
  const assiette = contexte.assiette();
  const anneeAssiette = assiette.derniereAnnee;
  const obs = solde.derniereAnneeObservee;
  const observe = solde.annee(obs);
  const horizon = solde.annee(solde.derniereAnnee);
  const anneePib = comptes.pib.derniereAnnee;
  const lignes = SCENARIOS_COMPARES.map(([scenario, libelle]) => {
    const equilibre = solde.premiereAnneeEquilibree(scenario);
    // Le solde moyen des années projetées, en euros : la moyenne des parts,
    // chacune au PIB de la dernière année publiée.
    const moyen = solde.soldeMoyen(scenario, solde.premiereAnneeProjetee,
      solde.derniereAnnee);
    return [
      nomScenario(scenario, libelle),
      partEtMilliards(observe.solde(scenario),
        observe.solde(scenario) * pibDeConversion(comptes, obs), 2, true),
      partEtMilliards(moyen, moyen * pibDeConversion(comptes, solde.derniereAnnee),
        2, true),
      g.nombre(observe.coefficient(scenario), 2),
      g.nombre(horizon.coefficient(scenario), 2),
      equilibre ? String(equilibre) : "jamais",
    ];
  });
  return g.depliant(
    "Le coefficient d'équilibre : de combien faudrait-il rogner ?", `
<p>Un système en comptes notionnels se pilote par un seul chiffre : le facteur
par lequel il faut multiplier <em>toutes</em> les pensions pour que l'année
tombe juste. Il vaut un quand le système s'équilibre, moins de un quand il faut
rogner, plus de un quand il pourrait servir davantage.</p>

${g.tableau(
      ["Système", `Solde ${obs}`,
        `Solde moyen ${solde.premiereAnneeProjetee}-${solde.derniereAnnee}`,
        `Coefficient ${obs}`, `Coefficient ${solde.derniereAnnee}`,
        "Équilibre atteint en"],
      lignes,
      ["", "nombre", "nombre", "nombre", "nombre", "nombre"],
      "Solde et coefficient d'équilibre de chaque système, en part du PIB "
      + "et en milliards d'euros",
      true,
    )}
<p class="discret">Les deux premières colonnes sont en part du PIB, et en
milliards : ceux de ${obs} pour la première, la même part du PIB de ${anneePib}
pour la moyenne des années projetées. Le coefficient vaut ${g.nombre(observe.coefficient("actuel"), 2)} pour le système
actuel en ${obs} (il faudrait rogner de

${g.pourcentage(1 - observe.coefficient("actuel"), false, 1)}), et
${g.nombre(horizon.coefficient("actuel"), 2)} en ${solde.derniereAnnee}. La
dernière colonne ne regarde que les années projetées : le passé est ce qu'il a
été. Pour le système actuel, dont le rapport vaut un par construction, ces
colonnes redonnent exactement le solde publié par le COR, ce qui dit que
le raccord ne triche pas. Les trois autres systèmes ne comptent pas tout ce que
le système actuel encaisse : ce que la branche famille et le fonds de
solidarité vieillesse versent pour des droits qu'ils ne servent pas, soit

${g.pourcentage(observe.retrait, false, 2)} du PIB en ${obs},
${enMilliards(comptes, observe.retrait, obs)}, leur est retiré, à part
constante des ressources sur les années projetées. C'est ce retrait qui creuse
leur solde : un système notionnel qui ne sert plus ces
droits ne peut pas en garder les recettes.</p>
<p class="discret">Pour les systèmes notionnels, ces colonnes sont celles d'un
écart du modèle au COR partagé par toutes les règles, la lecture que la page
retient. S'il tenait tout entier au système actuel, la proposition aurait un
solde moyen de
${g.pourcentage(c.soldeDerive.soldeMoyen("notionnel_liberal",
    c.soldeDerive.premiereAnneeProjetee, c.soldeDerive.derniereAnnee), true, 2)}
du PIB et un coefficient de
${g.nombre(c.soldeDerive.annee(c.soldeDerive.derniereAnnee)
    .coefficient("notionnel_liberal"), 2)} en ${solde.derniereAnnee} : le
dépliant des quatre systèmes donne la fourchette.</p>
${coutLeviers(contexte, regards)}

<div class="note"><strong>Dix-huit pour cent de quoi ?</strong> Le système 4
remplace tous les taux de cotisation par un seul, parts salariale et patronale
additionnées, et ce taux s'applique à l'ASSIETTE des revenus d'activité : les
salaires et traitements bruts, plus le revenu mixte des non-salariés, soit
${milliards(assiette.montant(anneeAssiette), 0)} en ${anneeAssiette},
${g.pourcentage(assiette.partPib(anneeAssiette), false, 1)} du PIB. Le
système de retraite y prélève
${g.pourcentage(observe.tauxPrelevement, false, 1)} de ressources en tout en
${obs} (le COR publie ${g.pourcentage(comptes.tauxPrelevement.valeur(obs), false, 1)},
rapporté à des revenus d'activité définis un peu autrement ; la page n'emprunte
à son taux que le profil), et ${g.pourcentage(horizon.tauxPrelevement, false, 1)} en
${solde.derniereAnnee} là où le COR projette son propre taux ; la proposition en
prélèverait 18 : c'est le rapport de ces deux nombres, année par année, qui fait
sa recette. Ses 18 % portent sur l'assiette entière, comme si elle
n'accordait aucun allègement. Le COR range la compensation des allègements
dans les impôts et taxes affectés, que la proposition ne reconduit pas, à une
exception près : la part de TVA qui compense ceux de l'Agirc-Arrco, qu'elle
garde.</div>

<div class="note"><strong>L'autre lecture, plus généreuse d'un quart de point
de PIB.</strong> Le modèle sait aussi appliquer aux 18 % la DÉPERDITION du système
actuel : les allègements généraux et les assiettes réduites font qu'un taux
légal proche de
${g.pourcentage(0.18 / horizon.rapportsRecettes.notionnel_liberal, false, 0)}
ne rentre pas en entier. Compter ainsi revient à supposer que la proposition
garde la même architecture d'exonérations, ce que son texte ne dit pas, et à
lui laisser du même mouvement les impôts affectés et les subventions
d'équilibre que la lecture retenue ne reconduit pas. Son solde moyen projeté
est meilleur d'environ un quart de point de PIB, environ
${g.milliards(comptes.pib.valeur(anneePib) / 400)} par an au PIB de ${anneePib}. Les
deux lectures se défendent, elles
sont toutes deux calculées, et la page a retenu la plus sévère.</div>

${noteLectureCoefficient(reglageProposition(solde))}
`, "cout-equilibre");
}

/**
 * Les années où la page Coût montre les leviers : le milieu de la transition
 * et l'horizon. La table porte ceux de l'équilibre toutes les années, de 2025
 * à 2070 ; ceux des soldes visés à celles-ci seulement, que la fabrique lit
 * ici.
 */
export const ANNEES_LEVIERS = [2050, 2070];

/**
 * Les soldes que la page Coût propose de viser, en part du PIB : de deux
 * points de déficit à un point d'excédent, de demi-point en demi-point,
 * l'équilibre compris, le seul que le COR chiffre. La fabrique y fige les
 * leviers aux années `ANNEES_LEVIERS` — le solveur inverse, action 138,
 * étape 10 (`leviers.py`) — ; la page n'en refait aucune opération.
 */
export const SOLDES_VISES = [-0.02, -0.015, -0.01, -0.005, 0, 0.005, 0.01];

/** Un écart signé, « +3,0 » ou « -2,5 », sans signe quand l'arrondi tombe sur zéro. */
function ecartSigne(valeur, decimales) {
  const texte = g.nombre(Math.abs(valeur), decimales);
  if (texte === g.nombre(0, decimales)) return texte;
  return `${valeur > 0 ? "+" : "-"}${texte}`;
}

/** « +5,6 points », « +0,1 point » : l'unité au pluriel à partir de deux. */
function avecUnite(valeur, decimales, mot) {
  return `${ecartSigne(valeur, decimales)}${"\u202f"}${mot}${Math.abs(valeur) >= 2 ? "s" : ""}`;
}

/** Un solde visé en points de PIB, à la décimale près s'il en a une : 1,5 ou 1. */
function pointsDuSolde(solde) {
  const points = Math.round(Math.abs(solde) * 1000) / 10;
  return g.nombre(points, Number.isInteger(points) ? 0 : 1);
}

/** Le libellé d'un solde visé dans son sélecteur : « -1,5 % », « équilibre », « +1 % ». */
function libelleSoldeVise(solde) {
  if (solde === 0) return "équilibre";
  return `${solde > 0 ? "+" : "-"}${pointsDuSolde(solde)}${"\u202f"}%`;
}

/**
 * Les trois leviers qui feraient tomber une année juste, à la manière du COR
 * (rapport de juin 2026, figure 2.24 et tableau 2.11 ; action 138, étape 3) :
 * rogner toutes les pensions — le coefficient d'équilibre, moins un —,
 * relever le taux de prélèvement, ou reculer l'âge effectif de départ. La
 * table les porte chaque année pour chaque système, et l'ajustement immédiat
 * qui équilibrerait en moyenne jusqu'à chaque horizon (`leviers`) ; la page
 * en montre `ANNEES_LEVIERS` et l'horizon, sans en refaire aucune opération.
 * Le classeur du COR n'alimente aucun chiffre : la page dit seulement que le
 * modèle le retrouve, ce que le catalogue des affirmations contrôle.
 *
 * LE PROBLÈME À L'ENVERS (action 138, étape 10 ; registre,
 * `simulateur_aurain`, qui « résout un problème budgétaire à l'envers, par
 * dichotomie ») : le lecteur fixe le solde, et le tableau dit ce que chaque
 * levier, seul, devrait faire pour que l'année y tombe. La table porte les
 * leviers de chaque solde de `SOLDES_VISES`, que la fabrique cherche par
 * bissection pour l'âge (`leviers.py`) ; `regards` porte celui qu'on montre,
 * l'équilibre par défaut, la seule cible que le COR chiffre, et la seule où la
 * phrase qui le cite vaut.
 */
function coutLeviers(contexte, regards = null) {
  const leviers = contexte.agregats().leviers;
  const comptes = contexte.comptes();
  const anneePib = comptes.pib.derniereAnnee;
  const fin = leviers.annees[leviers.annees.length - 1];
  const vise = soldeVise(leviers, regards);
  const vues = vuesCout(contexte, regards);
  const choix = g.bascule(
    "Solde visé",
    leviers.soldesVises.map((solde) => [
      libelleSoldeVise(solde), lienVue(vues, "solde", soldeEnAdresse(solde))]),
    libelleSoldeVise(vise));
  let vides = 0;
  const lignes = SCENARIOS_COMPARES.map(([scenario, libelle]) => [
    nomScenario(scenario, libelle),
    ...ANNEES_LEVIERS.flatMap((annee) => {
      const ligne = vise === 0 ? leviers.annee(scenario, annee)
        : leviers.vise(scenario, vise, annee);
      if (ligne.age === null) vides += 1;
      return [
        `${ecartSigne(100 * ligne.pension, 0)}${"\u202f"}%`,
        avecUnite(100 * ligne.prelevement, 1, "point"),
        ligne.age === null ? "—" : avecUnite(ligne.age, 1, "an"),
      ];
    }),
  ]);
  const ecart = (scenario) => 100 * leviers.horizon(scenario, fin).taxGap;
  const [reculMinimal, reculMaximal] = leviers.recul;
  const bornes = `aucun âge, de
${g.nombre(-reculMinimal, 0)} ans plus tôt à ${g.nombre(reculMaximal, 0)} ans plus tard,`;
  const caseVide = vides === 0 ? "" : ` Une case vide : ${bornes}
${vise === 0 ? "n'équilibrerait l'année" : "n'y porterait l'année"}.`;
  const cible = vise === 0 ? "tombe juste"
    : `finisse sur un ${vise < 0 ? "déficit" : "excédent"} de `
      + `${pointsDuSolde(vise)}${"\u202f"}% du PIB`;
  const lecture = vise === 0 ? `
<p class="discret"><strong>Pour le système actuel, le COR trouve les mêmes
leviers.</strong> Chaque année de 2030 à 2070, ceux du modèle sont les siens à
un point de pension, un dixième de point de taux et un dixième d'année près
(rapport de juin 2026, figure 2.24). L'ajustement immédiat et durable qui
équilibrerait en moyenne les années de ${leviers.debut} à ${fin}, le « tax
gap » du COR, vaut ${avecUnite(ecart("actuel"), 1, "point")} de taux pour le
système actuel, ${ecartSigne(ecart("notionnel_liberal"), 1)} pour la
proposition.${caseVide}</p>` : `
<p class="discret">Le Conseil d'orientation des retraites ne chiffre que
l'équilibre, et c'est là que le modèle retrouve ses leviers. Les autres soldes
se résolvent de même : la pension égale les ressources moins le solde visé, le
taux comble ce qui sépare le solde du solde visé, et l'âge recule, ou avance,
jusqu'à ce que les retraités et les cotisants qu'il déplace y portent
l'année.${caseVide}</p>`;
  return `
<h3 class="intertitre">Rogner, prélever plus ou partir plus tard</h3>
<p>Le coefficient n'est que l'un des trois leviers qui feraient tomber une
année juste, ceux que le Conseil d'orientation des retraites chiffre chaque
année pour le système actuel : rogner toutes les pensions, relever le taux de
prélèvement sur les revenus d'activité, ou reculer l'âge effectif de départ,
ce qui retire des retraités et ajoute des cotisants. Chacun est chiffré seul,
les deux autres laissés où ils sont, et mécaniquement : partir plus tard ne
change pas la pension de qui part, et prélever davantage n'ôte rien au
PIB.</p>
<p>Les mêmes leviers se chiffrent pour un autre solde que l'équilibre : un
déficit qu'on accepte, ou un excédent qui rembourse. Choisissez-le, en part du
PIB : un point vaut ${g.milliards(comptes.pib.valeur(anneePib) / 100)} au PIB
de ${anneePib}.</p>
${choix}
${g.tableau(
    ["Système", ...ANNEES_LEVIERS.flatMap((annee) => [
      `Pension ${annee}`, `Taux ${annee}`, `Âge ${annee}`])],
    lignes,
    ["", ...ANNEES_LEVIERS.flatMap(() => ["nombre", "nombre", "nombre"])],
    `Ce que chaque levier, seul, devrait faire pour que l'année ${cible} : `
    + "la pension, le taux de prélèvement, en points de revenu d'activité, et "
    + "l'âge effectif de départ, en années de plus ou de moins",
    true,
  )}${lecture}`;
}

/**
 * L'écart de taux de la sensibilité, en fraction : un point de plus, un de
 * moins. Le seul réglage que la section montre, parce que le taux est la
 * seule chose qu'elle LIT au lieu de la calculer.
 */
export const ECART_TAUX_DETTE = 0.01;

// Les systèmes que le graphique de la dette publique trace : le droit en
// vigueur et la proposition, ceux entre lesquels la décision se prend. Les deux
// notionnels « à droits constants » n'y sont pas — non qu'ils soient cachés,
// leur stock est dans le graphique et le tableau du dessus, mais une réserve de
// cinq fois le PIB posée sous une dette de 116 % dessine un pays qui aurait
// remboursé quatre fois sa dette, ce qu'aucun système notionnel ne ferait, le
// coefficient d'équilibre rendant cette marge aux pensions ; et l'échelle
// qu'elle imposerait écraserait l'écart qui compte.
const SYSTEMES_DETTE_PUBLIQUE = ["actuel", "notionnel_liberal"];

/**
 * Ce que le déficit accumule : la dette, si rien ne s'ajuste.
 *
 * LE SOLDE DIT LE FLUX, CETTE SECTION DIT LE STOCK. La section précédente
 * donne, année par année, ce qui manque ou ce qui reste ; celle-ci cumule, avec
 * intérêts, et rapporte le cumul à un PIB qui grandit. C'est la récurrence de
 * toute dette publique, et elle ajoute une chose que le solde ne montre pas :
 * l'effet boule de neige, quand le taux dépasse la croissance.
 *
 * ELLE PART DE ZÉRO, à la dernière année observée, et ne compte donc ni la
 * dette ni les réserves que le système porte aujourd'hui : elle dit ce que les
 * soldes À VENIR ajoutent, jamais ce que le système détient.
 *
 * UN STOCK NÉGATIF EST UNE RÉSERVE, et le graphique descend sous l'axe pour le
 * montrer — c'est le seul du site à le faire. Les deux systèmes notionnels « à
 * droits constants » encaissent plus qu'ils ne servent : leur courbe plonge, et
 * ce n'est pas une économie mais la marge que le coefficient d'équilibre
 * aurait à distribuer, comme la section précédente le dit du coefficient
 * lui-même.
 *
 * LE TAUX EST LU, PAS CHOISI : le forward à un an de la courbe sans risque de
 * la BCE, celui-là même auquel le pilier capitalisé du système 4 place ses
 * versements. La seule sensibilité montrée est donc celle-là — un point de taux
 * en plus ou en moins —, en deux colonnes de plus dans le tableau.
 *
 * PUIS LA DETTE DU PAYS, POUR L'ÉCHELLE. Un second graphique pose la dette des
 * administrations publiques, telle que l'INSEE la publie depuis 1995, et la
 * prolonge à plat, en part de PIB, en y ajoutant le seul stock du système de
 * retraite : le droit en vigueur d'un côté, la proposition de l'autre. Ce n'est
 * pas une prévision de la dette publique — le reste du budget n'est pas
 * modélisé —, c'est ce qui permet de lire un stock de soixante points de PIB à
 * l'échelle des cent seize que le pays porte déjà, et de voir, d'un coup d'œil,
 * si la proposition fait mieux ou moins bien que le système actuel.
 */
/**
 * Les lignes du tableau poste par poste, dans l'ordre du tableau 2.2 du
 * rapport annuel du COR, puis les dépenses en face. Chaque ligne porte son
 * code dans `postesRessources` ou `postesDepenses`, son libellé et son rang :
 * `poste` s'ajoute au total, `dont` ventile la ligne du dessus.
 */
export const LIGNES_RECETTES = [
  ["cotisations", "Cotisations sociales", "poste"],
  ["contribution_equilibre_etat", "Contribution d'équilibre de l'État", "poste"],
  ["subventions_equilibre", "Subventions d'équilibre aux régimes spéciaux", "poste"],
  ["impots_et_taxes", "Impôts et taxes affectés", "poste"],
  ["impots_solidarite", "Dont fonds de solidarité vieillesse", "dont"],
  ["impots_tva", "Dont TVA à taux unique", "dont"],
  ["impots_tva_gardee", "Dont part de TVA gardée aux retraites", "dont"],
  ["impots_lvt", "Dont taxe sur la valeur du terrain", "dont"],
  ["transferts", "Transferts d'organismes extérieurs", "poste"],
  ["transferts_famille", "Dont branche famille", "dont"],
  ["transferts_chomage", "Dont assurance chômage", "dont"],
  ["transferts_autres", "Dont autres transferts", "dont"],
  ["autres_produits", "Autres produits", "poste"],
];
/** Les « dont » que seule la proposition porte, et qui se taisent sans elle. */
const LIGNES_DE_LA_PROPOSITION = new Set(["impots_tva", "impots_tva_gardee", "impots_lvt"]);
export const LIGNES_DEPENSES = [
  ["droits_directs", "Pensions de droit direct", "poste"],
  ["droits_derives", "Pensions de réversion (droit dérivé)", "poste"],
];

/** « 4. La proposition libérale » → « La proposition libérale ». */
/**
 * Où va l'argent que la proposition n'encaisse plus.
 *
 * C'est la question que le tableau du dessus pose sans y répondre : trois
 * postes s'en vont, et le lecteur en déduit naturellement que l'État les
 * garde — c'est-à-dire qu'ils comblent un déficit. La décision du
 * 20 septembre 2026 dit le contraire : la moitié est rendue aux salaires, la
 * moitié éteint de la dette. Le partage est un RÉGLAGE, et la note se tait
 * quand il vaut zéro.
 */
/** Le taux de TVA tel qu'on l'écrit : « 20 % », mais « 19,7 % ». */
function pourcentageTva(taux) {
  return g.pourcentage(taux, false, Math.round(taux * 1000) % 10 === 0 ? 0 : 1);
}

/**
 * Ce que la proposition ajoute : une TVA à taux unique, et où elle va.
 *
 * Décision du Parti libéral le 23 septembre 2026, retirée le 24 : la TVA n'est
 * plus réformée par défaut, et la note ne parle que pour la variante. Le
 * tableau du dessus en porte la part qui entre au régime ; cette note dit le
 * tout, ce que la garantie en prend d'abord, et ce que le chiffrage ne compte
 * pas. Elle se tait quand la TVA n'est pas réformée, ou pas encore : il n'y a
 * alors rien à raconter.
 */
function coutNoteTva(contexte, annee, ligne, pib, anneePib) {
  const garantie = ligne.tvaGarantie("notionnel_liberal");
  const regime = ligne.tvaDe("notionnel_liberal");
  const total = garantie + regime;
  if (total <= 0.0) return "";
  const tva = new AssietteTva(contexte.paquet);
  const taux = contexte.base.taux_tva_liberal;
  const hausse = (tauxActuel) => g.nombre(tva.variationPrix(taux, tauxActuel) * 100, 1);
  // Au taux normal, le prix ne bouge pas ; sous lui, il BAISSE : « monteraient
  // de −0,2 % » ne se lirait pas.
  const normal = tva.variationPrix(taux, 0.20);
  let auTauxNormal;
  if (Math.abs(normal) < 1e-12) {
    auTauxNormal = "ceux de ce qui est taxé à 20 % aujourd'hui ne bougeraient pas";
  } else {
    auTauxNormal = "ceux de ce qui est taxé à 20 % aujourd'hui "
      + (normal > 0.0 ? `monteraient de ${hausse(0.20)} %`
        : `baisseraient de ${g.nombre(-normal * 100, 1)} %`);
  }
  // La règle qui a fixé le taux jusqu'au 24 septembre 2026, devenue un
  // indicateur : ce que les hypothèses de la page demanderaient, à côté du
  // taux fixé, qui ne les suit plus.
  const [requis, anneeRequise] = contexte.cout().tauxTvaRequis();
  let indicateur = "";
  if (anneeRequise) {
    const couverture = requis <= taux + 1e-12
      ? "chaque année est couverte, et l'excédent s'accumule en réserve"
      : "certaines années sont en déficit";
    indicateur = " Ce taux est fixé : il ne suit pas les hypothèses. Sous celles de "
      + "cette page, le taux qui couvrirait juste chaque année, garantie "
      + `comprise, serait de ${g.pourcentage(requis, false, 1)}, en `
      + `${anneeRequise} ; à ${pourcentageTva(taux)}, ${couverture}.`;
  }
  return `
<div class="note"><strong>Ce que la proposition ajoute : une TVA à taux
unique.</strong> Les quatre taux de TVA d'aujourd'hui, 20, 10, 5,5 et 2,1 %,
cèdent la place à un seul, ${pourcentageTva(taux)}, et ce qu'il
rapporte de plus va à la retraite de la proposition :
${g.pourcentage(total, false, 2)} du PIB en ${annee}, soit
${milliards(total * pib, 0)} au PIB de ${anneePib}. Il paie d'abord la garantie
vieillesse, ${milliards(garantie * pib, 0)}, et le reste,
${milliards(regime * pib, 0)}, entre au régime unique : c'est la ligne « Dont
TVA à taux unique ». Ce n'est pas une cotisation : il n'ouvre de droit à
personne, et comble ce que le compte laisse, à la place du coefficient
d'équilibre qui rognerait sinon toutes les pensions. Les assiettes de chaque
taux sont celles que publie la direction générale du Trésor, tenues à leur part
du PIB de ${tva.annee}. Le chiffrage est statique : il suppose que les achats ne
baissent pas quand les prix montent, et que les prix répercutent la TVA en
entier : ceux de l'alimentation monteraient de ${hausse(0.055)} %,
${auTauxNormal}.${indicateur}</div>`;
}

function coutNoteRestitution(contexte, annee, pib, anneePib) {
  const restitution = contexte.restitution();
  if (!restitution || restitution.partRendue <= 0) {
    return "";
  }
  const part = restitution.annuelle(annee);
  if (part.posteAbandonne <= 0) {
    return "";
  }
  const affecte = part.posteAbandonne + part.tvaGardee + part.ctaSupprimee;
  // La part de TVA gardée n'est pas abandonnée, la CTA revient aux factures
  // d'énergie : le partage ne compte ni l'une ni l'autre.
  const cta = part.ctaSupprimee > 0
    ? `, rend la CTA aux factures d'énergie, ${milliards(part.ctaSupprimee * pib, 1)},`
    : "";
  const horsTvaGardee = part.tvaGardee + part.ctaSupprimee > 0
    ? ` Elle en garde la part de TVA des retraites,
${milliards(part.tvaGardee * pib, 1)}${cta} et n'en partage donc que
${milliards(part.posteAbandonne * pib, 1)}.`
    : "";
  return `
<div class="note"><strong>Ce que la proposition n'encaisse plus, elle ne le
garde pas.</strong> Les impôts et taxes affectés valent
${g.pourcentage(affecte, false, 2)} du PIB en ${annee}, soit
${milliards(affecte * pib, 0)} au point de PIB de ${anneePib}.${horsTvaGardee}
Laissée au budget, cette recette irait tout entière au déficit. La proposition la partage en deux :
<strong>${milliards(part.rendu * pib, part.tvaGardee + part.ctaSupprimee > 0 ? 1 : 0)} sont rendus aux salaires</strong>,
autant <strong>éteint de la dette</strong>. Ce qui est rendu l'est dans l'ordre que le droit
impose : on supprime d'abord les deux impôts du poste qui sortent d'une
rémunération — la taxe sur les salaires, dont l'article L. 131-8, 1° du code de
la sécurité sociale verse ${g.pourcentage(0.5835, false, 2)} à la branche
vieillesse, et le forfait social, que l'article L. 241-3, 1° lui donne en
entier, ensemble ${milliards(part.supprimeSurLaRemuneration * pib, 0)} —,
puis le solde revient par une baisse de
${g.nombre(part.pointsCsg * 100, 2)} point de la CSG sur les revenus
d'activité. Cette CSG-là ne finance aujourd'hui <em>aucune</em> retraite : ses
${g.pourcentage(0.092)} vont à la famille, à l'assurance maladie, à la dette
sociale, à l'Unédic et à l'autonomie, et rien à la vieillesse (L. 131-8, 3°).
La baisse n'est donc pas la restitution d'un prélèvement retraite, c'est un
impôt supprimé. <strong>Rien de tout cela ne change le solde ci-dessus</strong> :
ces recettes étaient déjà sorties du compte de la retraite, et ce que cette
note ajoute est ce qu'il en advient dans le budget de l'État et sur les fiches
de paie.</div>`;
}

function sansNumero(libelle) {
  const coupe = libelle.indexOf(". ");
  return coupe >= 0 ? libelle.slice(coupe + 2) : libelle;
}

/** Le droit en vigueur et la proposition : ceux que le bilan de la bascule oppose. */
export const SYSTEMES_BILAN = ["actuel", "notionnel_liberal"];

/**
 * Le compte de l'année de bascule, poste par poste, et ce qui est hors du
 * compte : la garantie vieillesse que la trajectoire compte cette année-là, en
 * millions d'euros, et le pilier capitalisé, en part de PIB. C'est ce que le
 * tableau « Recettes et dépenses, poste par poste » écrit : la ligne du solde
 * de la bascule, et ses deux lignes « pour mémoire ». La carte des flux lit
 * `compteFlux`, à l'année qu'on lui choisit ; à celle de la bascule, les deux
 * disent la même garantie.
 *
 * L'année est celle de la bascule, bornée à la fenêtre du compte : c'est la
 * première où la proposition s'applique, et c'est de là que la décision se
 * prend. Le compte du COR y est projeté, et le PIB n'y est pas publié ; les
 * milliards sont donc ceux d'un point de PIB de la dernière année publiée.
 */
function bilanBascule(contexte) {
  const comptes = contexte.comptes();
  const c = contexte.cout();
  const solde = c.solde;
  const base = contexte.base;
  const annee = Math.min(Math.max(base.annee_bascule, solde.premiereAnnee),
                         solde.derniereAnnee);
  const ligne = solde.annee(annee);
  // Le PIB qui convertit les parts en milliards : celui de l'année quand
  // l'INSEE le publie, celui de la dernière année publiée sinon — la règle de
  // tout le site, `pibDeConversion`. Une bascule réglée sur une année passée
  // lisait jusqu'ici le PIB de 2025, et la note affirmait qu'un PIB publié ne
  // l'était pas.
  const anneePib = Math.min(annee, comptes.pib.derniereAnnee);

  // La garantie vieillesse de l'ANNÉE, celle que la trajectoire compte et que
  // la carte des flux dessine : une part de PIB, convertie comme toutes les
  // lignes du tableau. Jusqu'au 23 septembre 2026, la ligne lisait la
  // distribution de l'enquête sous le plancher de base, sans année, et en y
  // comptant les retraités partis à l'étranger, que l'ASPA exclut : 12,9 Md € à
  // la bascule, là où la carte des flux en dessinait 13,7.
  const garantie = ligne.postesDepenses("notionnel_liberal").garantie_vieillesse;
  // Le pilier capitalisé : 5 % de la même assiette que les 18 %, donc les
  // cotisations de la proposition multipliées par le rapport des deux taux.
  const capitalise = ligne.recetteParAssiette
    ? ligne.postesRessources("notionnel_liberal").cotisations
      * base.taux_capitalisation_obligatoire / base.taux_cotisation_liberal
    : 0.0;
  return {
    annee,
    ligne,
    anneePib,
    pib: comptes.pib.valeur(anneePib),
    derniereVentilee: comptes.anneesVentilees().at(-1),
    garantieMeur: garantie * comptes.pib.valeur(anneePib),
    capitalise,
  };
}

/**
 * Les groupes de ressources, tels que le schéma des flux les nomme : ceux du
 * graphique « Qui paie ? », dans ses couleurs, aux libellés raccourcis.
 */
const LIBELLES_FLUX = {
  salaires: "Cotisations",
  impots: "Impôts",
  transferts: "Autres caisses",
  reste: "Le reste",
};

/** Un montant du schéma des flux : au milliard près, au dixième sous dix. */
function montantFlux(meur) {
  return milliards(meur, meur >= 10000 ? 0 : 1);
}

/**
 * La caisse de répartition d'un système : ses payeurs, ses pensions.
 *
 * Les payeurs sont les quatre groupes de `GROUPES`, lus sur `postesRessources`
 * — la même règle que le tableau poste par poste, donc les mêmes nombres ; un
 * groupe que le système n'encaisse pas n'a pas de nœud. Ce qui manque pour
 * payer les pensions est EMPRUNTÉ : c'est donc une source, en rouge comme le
 * ruban d'écart du bilan ; ce qui reste est placé, et c'est un usage, en vert.
 * Le compte tombe ainsi juste des deux côtés.
 *
 * `pib` convertit les parts en millions d'euros : celui que `compteFlux` tient
 * de la règle du site, `pibDeConversion`.
 */
export function caisseFlux(ligne, pib, systeme, libelle, cotisations) {
  const postes = ligne.postesRessources(systeme);
  const sources = [];
  for (const groupe of GROUPES) {
    const part = groupe.postes.reduce((somme, code) => somme + postes[code], 0);
    if (part > 0.0) {
      // L'impôt de la proposition est nommé, et non « impôts » comme le
      // mélange d'aujourd'hui : son point de taxe sur la valeur du terrain et
      // la part de TVA qui va déjà aux retraites (décisions 79 à 81 du
      // programme) ; dans la variante qui porte une TVA à taux unique, elle.
      let nom = LIBELLES_FLUX[groupe.code];
      if (groupe.code === "salaires") nom = cotisations;
      else if (groupe.code === "impots" && ligne.tvaDe(systeme) > 0.0) nom = "TVA";
      else if (groupe.code === "impots" && postes.impots_lvt > 0.0) nom = "Terrain et TVA";
      sources.push(new g.NoeudSankey(nom, part, montantFlux(part * pib), groupe.couleur));
    }
  }
  const depenses_ = ligne.postesDepenses(systeme);
  const usages = [new g.NoeudSankey("Pensions directes", depenses_.droits_directs,
    montantFlux(depenses_.droits_directs * pib), "var(--serie-2)")];
  if (depenses_.droits_derives > 0.0) {
    usages.push(new g.NoeudSankey(
      "Pensions de réversion", depenses_.droits_derives,
      montantFlux(depenses_.droits_derives * pib), "var(--serie-4)"));
  }
  const solde = ligne.solde(systeme);
  if (solde < 0.0) {
    sources.push(new g.NoeudSankey("Ce qui manque", -solde,
      montantFlux(-solde * pib), "var(--manque)"));
  } else if (solde > 0.0) {
    usages.push(new g.NoeudSankey("Ce qui reste", solde,
      montantFlux(solde * pib), "var(--reste)"));
  }
  const valeur = Math.max(ligne.ressourcesDe(systeme), ligne.depense(systeme));
  return new g.CaisseSankey(libelle, valeur, montantFlux(valeur * pib), sources, usages);
}

/**
 * Ce que les schémas de Sankey dessinent, une année donnée.
 *
 * TOUT Y EST EN PART DU PIB DE L'ANNÉE, converti en milliards par la règle du
 * site entier, `pibDeConversion` : au PIB de l'année quand l'INSEE le publie, à
 * celui de la dernière année publiée sinon. Un milliard de 2070 au PIB de 2070
 * serait une part multipliée par une hypothèse de croissance et d'inflation, et
 * le schéma de 2070 paraîtrait près de trois fois plus gros que celui de 2026
 * pour une même part. Au PIB publié, deux années se comparent flux à flux.
 *
 * LA GARANTIE SUIT LA TRAJECTOIRE, portée au compte du COR par son rapport —
 * la même que la cascade, et que `postesDepenses` redit pour la proposition —,
 * comme la ligne pour mémoire du tableau poste par poste, qui la lit la même
 * année. La trajectoire déplace la distribution d'année en année — c'est celle
 * que la cascade pose —, et ce que les successions rendent des avances de la
 * garantie n'y vaut presque rien à la bascule, puis la moitié de la garantie
 * passé 2050. Le pilier capitalisé obligatoire est en part de PIB.
 */
export function compteFlux(contexte, annee) {
  const comptes = contexte.comptes();
  const c = contexte.cout();
  const base = contexte.base;
  const ligne = c.solde.annee(annee);
  const garantie = ligne.postesDepenses("notionnel_liberal").garantie_vieillesse;
  // La part que les successions rendent, en fraction de ce que la garantie a
  // versé : le rapport que la trajectoire porte, et que la cascade lit.
  const projetee = c.avenir.annee(annee);
  const garantieModele = projetee ? projetee.coutConstants(COMPOSANTE_GARANTIE) : 0.0;
  const partReprise = (projetee && garantieModele)
    ? projetee.reprisesConstants() / garantieModele : 0.0;
  // Le pilier capitalisé : 5 % de la même assiette que les 18 %, donc les
  // cotisations de la proposition multipliées par le rapport des deux taux.
  const capitalise = ligne.recetteParAssiette
    ? ligne.postesRessources("notionnel_liberal").cotisations
      * base.taux_capitalisation_obligatoire / base.taux_cotisation_liberal
    : 0.0;
  return {
    annee,
    ligne,
    anneePib: Math.min(annee, comptes.pib.derniereAnnee),
    pib: pibDeConversion(comptes, annee),
    garantie,
    reprises: garantie * partReprise,
    capitalise,
  };
}

/**
 * Qui paie quoi : le système actuel et la proposition, en deux schémas de
 * Sankey.
 *
 * CE QUE LES DEUX COURBES DU HAUT NE MONTRENT PAS. Elles disent combien rentre
 * et combien sort, année après année ; elles ne disent ni qui apporte quelle
 * part, ni à quoi chaque part sert. Deux schémas de Sankey le disent, sur le
 * compte même du tableau poste par poste : aujourd'hui, un seul pot où
 * cotisations, impôts et versements d'autres caisses se mêlent ; dans la
 * proposition, trois caisses — le régime unique, où n'entre aucun impôt (sauf
 * la TVA à taux unique, dans la variante qui la porte), la garantie
 * vieillesse, que paient l'impôt et ce que les successions en rendent, et le
 * pilier capitalisé, placé au nom de chacun.
 *
 * LA MÊME ÉCHELLE POUR LES DEUX : un milliard y a la même épaisseur. Sans elle,
 * chaque schéma remplirait son cadre, et un système qui brasse deux tiers de
 * l'autre paraîtrait aussi gros.
 *
 * L'ANNÉE SE CHOISIT, comme celle de la cascade, et `regards` la porte. Par
 * défaut c'est la bascule, première année où la proposition s'applique ; le
 * sélecteur offre ensuite les décennies jusqu'à l'horizon du compte, jamais une
 * année d'avant la bascule, où la proposition n'est pas encore appliquée et où
 * son schéma serait celui du système actuel sous un autre nom. Le déficit de
 * chaque année est celui des courbes, et il n'est pas caché : il est un payeur,
 * en rouge.
 *
 * Demandée le 23 septembre 2026, et son année le même jour : la page tenait
 * jusque-là en deux graphiques, et cette carte est la troisième.
 */
function coutCarteFlux(contexte, regards = null) {
  const base = contexte.base;
  const solde = contexte.cout().solde;
  const bascule = base.annee_bascule;
  const offertes = anneesFlux(solde, bascule);
  const annee = anneeFlux(solde, bascule, regards);
  const compte = compteFlux(contexte, annee);
  const { ligne, pib } = compte;
  const tauxLiberal = g.pourcentage(base.taux_cotisation_liberal, false, 0);
  const tauxCapitalise = g.pourcentage(base.taux_capitalisation_obligatoire, false, 0);
  const couleurs = Object.fromEntries(GROUPES.map((groupe) => [groupe.code, groupe.couleur]));

  const actuel = [caisseFlux(ligne, pib, "actuel", "Régimes de retraite", "Cotisations")];
  // Le taux unique ne s'écrit que là où il s'applique.
  const proposition = [caisseFlux(
    ligne, pib, "notionnel_liberal", "Régime unique",
    ligne.recetteParAssiette ? `Cotisations ${tauxLiberal}` : "Cotisations",
  )];
  if (compte.garantie > 0.0) {
    // L'impôt ne paie de la garantie que ce que les successions ne rendent pas.
    const impot = compte.garantie - compte.reprises;
    const payeurs = [];
    if (impot > 0.0) {
      // La TVA à taux unique paie la garantie avant d'entrer au régime.
      const nom = ligne.tvaGarantie("notionnel_liberal") > 0.0 ? "TVA" : "Impôts";
      payeurs.push(new g.NoeudSankey(nom, impot, montantFlux(impot * pib),
        couleurs.impots));
    }
    if (compte.reprises > 0.0) {
      payeurs.push(new g.NoeudSankey("Successions", compte.reprises,
        montantFlux(compte.reprises * pib), "var(--serie-8)"));
    }
    const montant = montantFlux(compte.garantie * pib);
    proposition.push(new g.CaisseSankey(
      "Budget de l'État", compte.garantie, montant, payeurs,
      [new g.NoeudSankey("Garantie vieillesse", compte.garantie, montant,
        "var(--serie-3)")],
    ));
  }
  if (compte.capitalise > 0.0) {
    const montant = montantFlux(compte.capitalise * pib);
    proposition.push(new g.CaisseSankey(
      "Pilier capitalisé", compte.capitalise, montant,
      [new g.NoeudSankey(`Capitalisation ${tauxCapitalise}`, compte.capitalise,
        montant, couleurs.salaires)],
      [new g.NoeudSankey("Épargne à votre nom", compte.capitalise, montant,
        "var(--serie-8)")],
    ));
  }
  const echelle = g.echelleSankey(
    actuel.reduce((somme, caisse) => somme + caisse.valeur, 0),
    proposition.reduce((somme, caisse) => somme + caisse.valeur, 0),
  );
  const colonnes = ["D'où vient l'argent", "Où il va"];
  const vues = vuesCout(contexte, regards);
  const choix = g.bascule(
    "Année des schémas",
    offertes.map((millesime) => [String(millesime), lienVue(vues, "flux", millesime)]),
    String(annee));
  // De front au large, chacun dans sa moitié de la carte : à la même échelle,
  // on compare deux épaisseurs d'un regard.
  const demi = g.demiColonne();
  const schemas = g.deFront(g.sankey(
    `D'où vient l'argent du système actuel et où il va, en ${annee}, `
    + "en milliards d'euros",
    `Le système actuel, en ${annee}`, actuel, echelle, colonnes, demi,
  ), g.sankey(
    `D'où viendrait l'argent de la proposition et où il irait, en ${annee}, `
    + "en milliards d'euros",
    `Notre proposition, en ${annee}`, proposition, echelle, colonnes, demi,
  ));

  // Ce qui manque est emprunté, ce qui reste est placé ; le verbe n'est redit
  // pour le système actuel que s'il change.
  const soldeEnClair = (systeme) => {
    const soldeMeur = ligne.solde(systeme) * pib;
    return soldeMeur < 0.0
      ? ["emprunterait", montantFlux(-soldeMeur)]
      : ["placerait", montantFlux(soldeMeur)];
  };
  const [verbe, montant] = soldeEnClair("notionnel_liberal");
  const [verbeActuel, montantActuel] = soldeEnClair("actuel");
  const actuelEnClair = verbeActuel === verbe ? montantActuel
    : `${verbeActuel} ${montantActuel}`;
  // Les milliards suivent la règle du site entier, et la source dit lesquels.
  const milliards = annee > compte.anneePib
    ? `en milliards au PIB de ${compte.anneePib}, dernière année publiée`
    : `en milliards du PIB que l'INSEE publie pour ${annee}`;

  const impotEnClair = ligne.tvaGarantie("notionnel_liberal") > 0.0
    ? "la TVA à la garantie vieillesse d'abord, aux pensions ensuite"
    : "l'impôt à la garantie vieillesse";
  // Le point de taxe sur la valeur du terrain et la part de TVA gardée
  // entrent au régime (décisions 79 à 81 du programme).
  const postesFlux = ligne.postesRessources("notionnel_liberal");
  const horsTravailEnClair = postesFlux.impots_lvt + postesFlux.impots_tva_gardee > 0.0
    ? ", avec un point de taxe sur le terrain et la part de TVA déjà affectée"
    : "";
  return g.cle(
    "Qui paie quoi, aujourd'hui et avec notre proposition ?",
    `Aujourd'hui, cotisations, impôts et versements d'autres caisses se
mêlent pour payer les pensions. Avec notre proposition, <strong>chaque euro a
sa caisse</strong> : les cotisations vont aux pensions${horsTravailEnClair}, ${impotEnClair}, et
${tauxCapitalise} des salaires sont placés à votre nom. En
${annee}, le régime unique ${verbe} ${montant}, le système actuel
${actuelEnClair}.`,
    choix + schemas,
    // La source se lit aussi dans l'image que compose « Partager ».
    `Sources : Conseil d'orientation des retraites pour le système actuel,
le modèle pour la proposition. Chaque flux est sa part du PIB de ${annee},
${milliards}. Les deux schémas sont à la même échelle.`,
    "cout-flux",
  );
}

/**
 * Recettes et dépenses poste par poste, le système actuel et la proposition :
 * le tableau 2.2 du rapport annuel du COR refait pour deux systèmes, la même
 * année, avec les dépenses en face et le solde en bas. `ressourcesDe` et
 * `depense` y sont écrits ligne à ligne, et les lignes somment au total.
 * L'année et les lignes « pour mémoire » viennent de `bilanBascule`.
 */
function coutDetailPostes(contexte) {
  const base = contexte.base;
  const comptes = contexte.comptes();
  const bilan = bilanBascule(contexte);
  const { annee, ligne, anneePib, pib, derniereVentilee } = bilan;
  const systemes = SYSTEMES_BILAN;
  const recettes = Object.fromEntries(systemes.map((s) => [s, ligne.postesRessources(s)]));
  const depenses_ = Object.fromEntries(systemes.map((s) => [s, ligne.postesDepenses(s)]));
  const totalRecettes = Object.fromEntries(systemes.map((s) => [s, ligne.ressourcesDe(s)]));
  const totalDepenses = Object.fromEntries(systemes.map((s) => [s, ligne.depense(s)]));
  const { garantieMeur, capitalise } = bilan;
  // Les trois postes que la proposition ne reconduit pas, dans la dernière
  // structure publiée, que le compte reconduit ensuite.
  const nonReconduits = ["contribution_equilibre_etat", "subventions_equilibre",
    "impots_et_taxes"].reduce((somme, code) => somme + comptes.part(code, derniereVentilee), 0);

  // L'âge légal de la proposition ÉLARGIT l'assiette : qui partait avant
  // 65 ans cotise jusque-là. Le facteur est celui du bilan, lu sur la grille ;
  // la note le dit dès qu'il s'écarte de un.
  let suitLEmploi = "";
  if (ligne.recetteParAssiette && ligne.facteurAssiette > 1.0 + 1e-9) {
    const ageLegal = age(base.age_legal_liberal || 0.0);
    // La part des reportés en emploi : la moitié par défaut, celle que le
    // recul de 2010 a mise en emploi, le reste attendant sans activité ; tous,
    // si on la règle à un, et c'est alors un plafond.
    const part = base.part_reportes_en_emploi ?? PARAMETRES_DEFAUT.part_reportes_en_emploi;
    const tous = part >= 1.0;
    const hypothese = tous
      ? "C'est un plafond : le modèle suppose que tous ceux que le report "
        + "fait attendre sont en emploi jusqu'à cet âge, comme les carrières "
        + "de sa grille le sont jusqu'à leur départ. "
        + "<code>part_reportes_en_emploi</code> porte cette hypothèse ; qui "
        + "arrive à l'âge légal au chômage ou en invalidité ne cotise pas "
        + "davantage pour autant."
      : `Le modèle suppose que ${g.pourcentage(part, false, 0)} de ceux `
        + "que le report fait attendre sont en emploi jusqu'à cet âge "
        + "(<code>part_reportes_en_emploi</code>) ; les autres l'attendent "
        + "sans activité, sans cotiser ni acquérir de droits."
        + (part === 0.5
          ? " C'est ce qu'a fait le recul de l'âge légal de 60 à 62 ans, en "
            + "2010 : de ceux qu'il a fait attendre, la moitié est restée en "
            + "emploi, et un quart environ a touché une allocation chômage "
            + "(IPP, rapport n° 61, 2025). Tous en emploi, ce serait un plafond."
          : "");
    suitLEmploi = " Elle suit aussi l'emploi, et pour le seul système 4 encore : son "
      + `âge légal de ${ageLegal} retient au travail `
      + (tous ? "qui serait parti" : "une part de ceux qui seraient partis")
      + " plus tôt, et l'assiette que le COR projette aux âges "
      + "d'aujourd'hui grandit d'autant : "
      + `${g.pourcentage(ligne.facteurAssiette - 1.0, false, 1)} en `
      + `${annee}. ${hypothese}`;
  }

  // Milliards, part de PIB, part du total — ou trois tirets.
  const cellules = (valeur, total, absent = false) => {
    if (absent) return ["—", "—", "—"];
    return [
      milliards(valeur * pib, 1),
      g.pourcentage(valeur, false, 2),
      total ? g.pourcentage(valeur / total, false, 1) : "—",
    ];
  };
  const rangee = (libelle, rang, valeurs, totaux) => {
    let texte;
    if (rang === "total") texte = `<strong>${echapper(libelle)}</strong>`;
    else if (rang === "dont") texte = `<span class="dont">${echapper(libelle)}</span>`;
    else texte = echapper(libelle);
    const cellules_ = [texte];
    for (const s of systemes) {
      // Un poste que la proposition ne reconduit pas se lit comme absent, et
      // non comme un zéro : la note dit pourquoi il est parti.
      cellules_.push(...cellules(valeurs[s], totaux[s],
                                 rang !== "total" && valeurs[s] === 0.0));
    }
    return cellules_;
  };

  const lignes = [];
  for (const [code, libelle, rang] of LIGNES_RECETTES) {
    // La ligne de la TVA à taux unique se tait quand aucun système n'en
    // reçoit, comme celles de la TVA gardée et de la taxe sur le terrain.
    if (LIGNES_DE_LA_PROPOSITION.has(code)
        && !systemes.some((s) => recettes[s][code])) continue;
    lignes.push(rangee(libelle, rang,
      Object.fromEntries(systemes.map((s) => [s, recettes[s][code]])), totalRecettes));
  }
  lignes.push(rangee("Total des ressources", "total", totalRecettes, totalRecettes));
  for (const [code, libelle, rang] of LIGNES_DEPENSES) {
    lignes.push(rangee(libelle, rang,
      Object.fromEntries(systemes.map((s) => [s, depenses_[s][code]])), totalDepenses));
  }
  lignes.push(rangee("Total des dépenses", "total", totalDepenses, totalDepenses));
  lignes.push(["<strong>Solde</strong>", ...systemes.flatMap((s) => [
    milliards(ligne.solde(s) * pib, 1),
    g.pourcentage(ligne.solde(s), true, 2), "—",
  ])]);
  // La dépense nette, à côté de la brute : ce qu'il en reste une fois payés
  // les prélèvements sociaux des retraités, au taux de l'année que le bilan
  // porte, le même pour les deux systèmes. Hors du solde, brut des deux côtés.
  lignes.push([
    '<span class="dont">Pour mémoire, dépenses nettes des prélèvements sociaux '
    + "des retraités</span>",
    ...systemes.flatMap((s) => cellules(ligne.depenseNette(s), totalDepenses[s])),
  ]);
  lignes.push([
    '<span class="dont">Pour mémoire, hors du compte : garantie vieillesse, '
    + "financée par l'impôt</span>", "—", "—", "—",
    milliards(garantieMeur, 1),
    g.pourcentage(garantieMeur / pib, false, 2), "—",
  ]);
  lignes.push([
    '<span class="dont">Pour mémoire, hors du système : pilier capitalisé '
    + "obligatoire</span>", "—", "—", "—",
    ...(capitalise ? cellules(capitalise, 0.0) : ["—", "—", "—"]),
  ]);

  // La TVA à taux unique remplace les impôts affectés, et la note qui lui est
  // consacrée le détaille : la phrase se tait quand elle n'est pas réformée.
  const tvaRemplace = ligne.tvaDe("notionnel_liberal")
    + ligne.tvaGarantie("notionnel_liberal") > 0.0
    ? " Un impôt les remplace, et un seul : la TVA à taux unique, que la note "
      + "suivante détaille."
    : "";
  // Les deux recettes hors du travail des décisions 79 à 81 du programme : la
  // phrase se tait sous une variante qui renonce aux deux.
  const postesProposition = ligne.postesRessources("notionnel_liberal");
  const horsDuTravail = postesProposition.impots_lvt + postesProposition.impots_tva_gardee > 0.0
    ? " Deux recettes hors du travail restent à ce poste : la part de TVA qui va "
      + "déjà aux retraites, que la "
      + "proposition garde ; et un point de la taxe sur la valeur du terrain, à 2 %, "
      + "qui remplace la taxe foncière, l'autre point allant aux communes."
    : "";
  const sourceMilliards = annee > anneePib
    ? `Les parts de PIB sont celles du compte du COR pour ${annee}, année `
      + `projetée. Le PIB de ${annee} n'est pas publié : les milliards sont `
      + `ceux d'un point de PIB de ${anneePib}, dernière année connue `
      + `(${milliards(pib, 0)}), et donnent l'ordre de grandeur, pas la `
      + `valeur de ${annee}.`
    : `Les parts de PIB sont celles du compte du COR pour ${annee}, et les `
      + "milliards ceux du PIB que l'INSEE publie pour cette année-là "
      + `(${milliards(pib, 0)}).`;
  return g.depliant(
    "Recettes et dépenses, poste par poste", `
<p>Le Conseil d'orientation des retraites publie chaque année la structure des
ressources du système de retraite : sept lignes, en milliards d'euros et en
pourcentage du total. Voici le même tableau pour le système actuel et pour la
proposition, en ${annee}, l'année de la bascule, avec les dépenses en face et le
solde en bas. Chaque ligne applique à son poste la règle que le bilan du haut
applique au total : les lignes somment aux totaux, et les totaux sont ceux des
courbes.</p>

${g.tableau(
      ["Poste", `${sansNumero(LIBELLES_SYSTEMES.actuel)}, Md €`, "% du PIB", "Part",
        `${sansNumero(LIBELLES_SYSTEMES.notionnel_liberal)}, Md €`, "% du PIB", "Part"],
      lignes,
      ["", "nombre", "nombre", "nombre", "nombre", "nombre", "nombre"],
      `Ressources et dépenses du système de retraite en ${annee}, système `
      + "actuel et proposition, en milliards d'euros et en part du PIB",
      true,
    )}

<p class="discret">${sourceMilliards} La structure des ressources du système actuel est celle de
${derniereVentilee}, dernière année que le COR ventile, reconduite ; les
« dont » sont ce que chaque payeur a réellement versé la dernière année connue,
à part constante des ressources. « Part » rapporte chaque ligne au total des
ressources, ou des dépenses, de son système. Un tiret est un poste que le
système ne compte pas.</p>

<div class="note"><strong>Ce que la proposition change, ligne à ligne.</strong>
Les cotisations deviennent
${g.pourcentage(base.taux_cotisation_liberal, false, 0)} de l'assiette des
revenus d'activité, parts salariale et patronale additionnées, pour tous les
statuts. Trois postes disparaissent : la contribution d'équilibre de l'État,
remplacée par ces ${g.pourcentage(base.taux_cotisation_liberal, false, 0)}
appliqués aux traitements des fonctionnaires ; les subventions d'équilibre,
dont la fusion des régimes supprime l'objet ; les impôts et taxes affectés, qui
n'acquièrent de droits à personne.${tvaRemplace}${horsDuTravail} Des transferts, seule reste la
part qui ne paie pas un droit supprimé : la branche famille finance des droits
que le compte notionnel ne sert plus, l'assurance chômage des cotisations qu'il
porte. Côté dépenses, les
pensions sont recalculées au franc le franc des cotisations, et la réversion
n'est plus servie, ce que la dernière note détaille. La garantie vieillesse qui remplace l'ASPA est financée par l'impôt,
hors du compte des cotisants ; la ligne pour mémoire porte ce que la
trajectoire en compte cette année-là, et le dépliant qui lui est consacré en
donne quatre lectures sur la distribution de l'enquête. Le pilier
capitalisé ne passe pas par les caisses et n'est ni une ressource ni une
dépense du système : il est rappelé pour que rien ne manque.</div>

<div class="note"><strong>La recette réagit sur ${suitLEmploi ? "quatre" : "trois"} points, et sur ${suitLEmploi ? "quatre" : "trois"}
seulement.</strong> Elle suit le droit : ce que la branche famille et le fonds
de solidarité vieillesse versent pour des droits que les systèmes notionnels ne
servent pas leur est retiré, un peu plus d'un point de PIB :
${g.milliards(ligne.retrait * pib)} en ${annee}${auPib(comptes, annee)}. Elle
suit le taux : le système 4 prélève ses ${g.pourcentage(base.taux_cotisation_liberal, false, 0)} sur
l'assiette mesurée des revenus d'activité au lieu de la part cotisée des
ressources d'aujourd'hui. Elle suit enfin le principe, et pour le seul
système 4 : un compte notionnel ne crédite que ce qui est assis sur un revenu
d'activité, et ce système ne reconduit donc aucune des trois ressources qui
n'acquièrent de droits à personne, celles que la note du dessus nomme. Trois
postes : ${g.pourcentage(nonReconduits, false, 0)} des ressources en
${derniereVentilee}, dernière année que le COR ventile, et autant ensuite, le
compte reconduisant cette structure. Les cinq autres systèmes
les encaissent tous, faute qu'aucun programme dise ce qu'il en ferait.${suitLEmploi}</div>

${coutNoteTva(contexte, annee, ligne, pib, anneePib)}

${coutNoteRestitution(contexte, annee, pib, anneePib)}

<div class="note"><strong>Seul le système actuel sert la pension de
réversion.</strong> Une réversion est ce qu'un conjoint survivant reçoit de la
carrière d'un autre : la première dépense non contributive du système, un
dixième environ de tout ce qui est versé. Les systèmes notionnels comparés ici
retirent tous les avantages non contributifs, et celui-là comme les autres :
ils ne rendent que ce qui a été cotisé, et c'est précisément ce qu'ils servent
à mesurer. Le système actuel, lui, la sert, puisqu'il est le droit en vigueur.
Les systèmes qui ne valent que pour l'avenir la servent jusqu'à leur bascule,
n'étant jusque-là rien d'autre que le système actuel. Ensuite ils ne la
servent plus, aux veuves d'avant comme à celles d'après.</div>
`, "cout-postes");
}


function coutDetailDette(contexte) {
  const c = contexte.cout();
  const dette = c.dette;
  if (!dette.annees.length) return "";
  const solde = c.solde;
  const avenir = c.avenir;
  const comptes = contexte.comptes();
  const depart = dette.anneeDepart;
  const fin = dette.derniereAnnee;
  // Un stock en part du PIB se dit en euros comme un flux : à la même part du
  // PIB de la dernière année publiée, pour toute année projetée.
  const pibFin = pibDeConversion(comptes, fin);
  const auPibFin = auPib(comptes, fin);
  const moins = c.detteDecalee(-ECART_TAUX_DETTE);
  const plus = c.detteDecalee(ECART_TAUX_DETTE);
  const annees = [];
  for (let annee = depart; annee <= fin; annee += 1) annees.push(annee);
  const series = SCENARIOS_COMPARES.map(([scenario, libelle]) => new g.Serie(
    libelle,
    annees.map((annee) => dette.stock(scenario, annee) * 100),
    COULEURS_SCENARIOS[scenario],
    scenario === "notionnel_liberal",
  ));
  const trace = g.graphique(
    `Ce que le solde de chaque système accumule de ${depart} à ${fin}, `
    + "en part du PIB — une dette au-dessus de l'axe, une réserve en dessous",
    annees, series, "% du PIB", false, 0, true, null, "",
    SCENARIOS_COMPARES.map(([, libelle]) => libelle.split(".")[0]),
    "Année", null, "", 1, 0.0, pibDesAnnees(comptes, annees),
  );
  const derniere = dette.annees[dette.annees.length - 1];
  const lignes = SCENARIOS_COMPARES.map(([scenario, libelle]) => [
    nomScenario(scenario, libelle),
    partEtMilliards(dette.horizon(scenario), dette.horizon(scenario) * pibFin, 0, true),
    partEtMilliards(derniere.interet(scenario), derniere.interet(scenario) * pibFin,
      1, true),
    partEtMilliards(moins.horizon(scenario), moins.horizon(scenario) * pibFin, 0, true),
    partEtMilliards(plus.horizon(scenario), plus.horizon(scenario) * pibFin, 0, true),
  ]);
  const premiere = dette.annees[0];
  const cotee = dette.annee(dette.derniereAnneeCotee) || derniere;
  const publique = coutDettePublique(dette, fin, comptes);
  return g.depliant(
    "Ce que le déficit accumule : la dette, si rien ne s'ajuste", `
<p>Un solde est un flux : ce qui manque une année, ou ce qui reste. Un déficit
qui se répète devient un <strong>stock</strong>, et un stock porte intérêt.
Cette section cumule, à compter de ${depart}, le solde de chaque système :
chaque année, ce qui manque est emprunté et ce qui reste est placé, au taux à
un an que la courbe des taux sans risque de la zone euro cote pour cette
année-là ; le stock est rapporté au PIB, qui grandit au rythme de la
projection. Il part de zéro. Ni la dette ni les réserves que le système porte
aujourd'hui n'y sont : la courbe dit ce que les soldes à venir ajoutent, jamais
ce que le système détient.</p>

${trace}

<p><strong>Les déficits du système actuel, simplement additionnés de
${premiere.annee} à ${fin}, font
${g.pourcentage(dette.cumulSoldes("actuel"), false, 0)} du PIB.</strong>
C'est ${g.milliards(dette.cumulSoldes("actuel") * pibFin)}${auPibFin}. Avec
les intérêts, et une fois le tout rapporté à un PIB qui grandit, la dette
atteint ${g.pourcentage(dette.horizon("actuel"), false, 0)} du PIB en ${fin},
${g.milliards(dette.horizon("actuel") * pibFin)}, et ses seuls intérêts coûtent
cette année-là ${g.pourcentage(derniere.interet("actuel"), false, 1)}
du PIB, ${g.milliards(derniere.interet("actuel") * pibFin)}. La proposition,
qui fixe le taux à 18 % et ne fixe pas les pensions,
en accumule ${g.pourcentage(dette.horizon("notionnel_liberal"), false, 0)} du
PIB au même horizon,
${g.milliards(dette.horizon("notionnel_liberal") * pibFin)}. Si l'écart du
modèle au COR tenait tout entier au système actuel, elle en accumulerait
${g.pourcentage(c.detteDerive.horizon("notionnel_liberal"), false, 0)},
${g.milliards(c.detteDerive.horizon("notionnel_liberal") * pibFin)} : le
dépliant des quatre systèmes dit pourquoi les deux lectures se tiennent de si
près.</p>

${g.tableau(
    ["Système", `Dette en ${fin}`, `Intérêts de l'année ${fin}`,
      "Taux un point plus bas", "Taux un point plus haut"],
    lignes,
    ["", "nombre", "nombre", "nombre", "nombre"],
    `Stock accumulé par chaque système en ${fin}, en part du PIB et en `
    + `milliards d'euros${auPibFin}, et ce qu'un point de taux y change`,
    true,
  )}
<p class="discret">Tout est en part du PIB, et en milliards : la même part du
PIB de ${comptes.pib.derniereAnnee}, celui de la dernière année publiée. Un
PIB de ${fin} serait une hypothèse, et des euros de ${fin} porteraient toute
l'inflation d'ici là. Un chiffre négatif est une réserve : le système a
encaissé plus qu'il n'a servi, et le stock lui rapporte au lieu de lui coûter. Les deux dernières colonnes refont le calcul avec un
taux plus bas, puis plus haut, d'un point sur toute la période.</p>

<div class="note"><strong>Un système notionnel n'accumule ni cette dette ni
cette réserve.</strong> Il se règle chaque année par le coefficient
d'équilibre, que la section précédente calcule et que cette page n'applique
jamais. La courbe d'un système qui plonge sous l'axe mesure la marge que ce
coefficient aurait à distribuer, celle d'un système qui monte mesure ce qu'il
faudrait rogner, ou financer autrement. Le système actuel, lui, ne se règle
pas : il attend une réforme, et la courbe dit ce que coûte l'attente.</div>
${publique}
<div class="note"><strong>Le taux est lu, pas choisi.</strong> C'est le taux à
un an que la courbe des souverains les mieux notés de la zone euro, publiée par
la Banque centrale européenne le ${dateEnClair(dette.dateCourbe)}, implique pour
chaque année : ${g.pourcentage(premiere.taux, false, 1)} en
${premiere.annee}, ${g.pourcentage(cotee.taux, false, 1)} en ${cotee.annee}, la
dernière année que la courbe cote ; au-delà, il est prolongé à plat. C'est la
même courbe qui fait le rendement du pilier capitalisé du système 4 : la dette
et le pilier lisent le même marché, et personne n'a eu à prévoir un taux. Un
point de plus ou de moins déplace la dette du système actuel en ${fin} de
${g.pourcentage(moins.horizon("actuel"), false, 0)} à
${g.pourcentage(plus.horizon("actuel"), false, 0)} du PIB, de
${g.milliards(moins.horizon("actuel") * pibFin)} à
${g.milliards(plus.horizon("actuel") * pibFin)}${auPibFin}.</div>
`,
    "cout-dette",
  );
}

/**
 * Le bilan du compte de chaque système, à la manière suédoise (action 138,
 * étape 19) : le STOCK, après ce que les soldes à venir accumulent.
 *
 * LA SUÈDE PUBLIE CHAQUE ANNÉE LE BILAN DE SON COMPTE NOTIONNEL, et c'est lui
 * qui règle ses pensions : quand l'actif passe sous la dette, la revalorisation
 * des comptes et des pensions est rognée d'autant. L'actif est fait des
 * réserves et de l'« actif de cotisation », les cotisations de l'année
 * multipliées par la durée de rotation, le temps moyen qu'un euro passe dans
 * le système. Le dépôt le calcule pour les quatre systèmes (`bilan_compte.py`),
 * à la dernière année dont le COR publie les réserves ; la table le fige
 * (`bilanCompte`), et la page n'en refait aucune opération.
 */
function coutDetailBilanCompte(contexte) {
  const bilan = contexte.agregats().bilanCompte;
  const comptes = contexte.comptes();
  const annee = bilan.annee;
  const pib = pibDeConversion(comptes, annee);
  const lignes = SCENARIOS_COMPARES.map(([scenario, libelle]) => {
    const systeme = bilan.systeme(scenario);
    return [
      nomScenario(scenario, libelle),
      `${g.nombre(systeme.dureeRotation, 1)} ans`,
      partEtMilliards(systeme.actifCotisation, systeme.actifCotisation * pib, 0),
      partEtMilliards(systeme.dette, systeme.dette * pib, 0),
      g.nombre(systeme.ratioEquilibre, 2),
      g.pourcentage(systeme.tauxCotisationEquilibre, false, 1),
    ];
  });
  const actuel = bilan.systeme("actuel");
  const proposition = bilan.systeme("notionnel_liberal");
  // Le COR ne donne pas toujours les produits de l'année : la phrase se tait
  // plutôt que d'écrire un rendement nul.
  const rendement = bilan.rendement === null ? "" : ` Elles ont rapporté
${g.pourcentage(bilan.rendement, false, 1)} en ${annee}, produits financiers
nets sur le stock de la fin de ${annee - 1}.`;
  return g.depliant(
    "Le bilan du compte, à la suédoise", `
<p>Un solde dit ce qui manque une année, et la section précédente ce que ces
manques accumulent. Ni l'un ni l'autre ne dit ce que le système doit déjà. La
Suède, qui verse ses retraites en comptes notionnels, le publie chaque année
dans un <strong>bilan</strong>, et c'est ce bilan qui règle ses pensions. Au
passif, la dette : ce que les droits déjà acquis feront verser. À l'actif, les
réserves, et surtout ce que les cotisations peuvent porter : celles de
l'année, multipliées par la <strong>durée de rotation</strong>, le temps moyen
qu'un euro passe dans le système, de la cotisation qui l'acquiert à la pension
qui le rend. Quand l'actif passe sous la dette, la loi suédoise rogne d'autant
la revalorisation des comptes et des pensions, jusqu'à ce que le rapport des
deux, le <strong>ratio d'équilibre</strong>, revienne à un. Voici ce bilan
pour les quatre systèmes, fin ${annee}.</p>

${g.tableau(
    ["Système", "Durée de rotation", "Actif de cotisation", "Dette des droits acquis",
      "Ratio d'équilibre", "Taux de cotisation d'équilibre"],
    lignes,
    ["", "nombre", "nombre", "nombre", "nombre", "nombre"],
    `Le bilan de chaque système fin ${annee}, en part du PIB et en milliards `
    + `d'euros${auPib(comptes, annee)}`,
    true,
  )}

<p><strong>Le système actuel doit plus que ses cotisations et ses réserves ne
portent.</strong> Les droits déjà acquis lui feront verser
${g.pourcentage(actuel.dette, false, 0)} du PIB,
${enMilliards(comptes, actuel.dette, annee)}. Un euro y est cotisé en moyenne
à ${g.nombre(actuel.ageCotisations, 1)} ans et rendu en pension à
${g.nombre(actuel.agePensions, 1)} ans : ses cotisations de l'année,
${g.pourcentage(actuel.cotisations, false, 1)} du PIB, en portent
${g.pourcentage(actuel.actifCotisation, false, 0)}, et ses réserves
${g.pourcentage(actuel.reserves, false, 1)} : un ratio de
${g.nombre(actuel.ratioEquilibre, 2)}. Pour payer ${annee} par ses seules
cotisations, les impôts et les transferts gardés, il lui faudrait prélever
${g.pourcentage(actuel.tauxCotisationEquilibre, false, 1)} de l'assiette des
revenus d'activité, au lieu de ${g.pourcentage(actuel.tauxCotisation, false, 1)}.
La proposition, qui promet moins, doit
${g.pourcentage(proposition.dette, false, 0)} du PIB, et son ratio est de
${g.nombre(proposition.ratioEquilibre, 2)}.</p>

<p class="discret">Un bilan en coupe, sur une seule année, comme le suédois :
la durée de rotation y suppose une structure par âge qui ne bouge pas, et la
France de ${annee} a ses générations nombreuses à la retraite, qui allongent
l'âge moyen des pensions ; Pensionsmyndigheten trouve un peu plus de trente ans
pour la Suède. La dette est l'engagement acquis au prorata des carrières, la
convention commune aux quatre systèmes, et son niveau dépend du taux qui
l'actualise, comme le dit le dépliant « D'où viennent ces chiffres » ; la
Suède met au passif la somme des comptes, qu'un système à prestations définies
n'a pas. La pension servie ne compte pas la réversion, que la dette compte en
partie. Les réserves sont celles que le COR recense, Fonds de réserve pour les
retraites compris : ${g.pourcentage(actuel.reserves, false, 1)} du PIB,
${enMilliards(comptes, actuel.reserves, annee)}, les mêmes pour les quatre
systèmes, le programme ne disant pas ce qu'il en ferait.${rendement}</p>`,
    "cout-bilan-compte",
  );
}

/**
 * La dette du pays, et ce que chaque système y ajoute : l'échelle du stock.
 *
 * LA DETTE OBSERVÉE D'ABORD, telle que l'INSEE la publie au sens de Maastricht
 * — toutes administrations publiques, brute, consolidée — depuis 1995 et
 * jusqu'à l'année de départ ; PUIS, à compter de là, cette dette tenue à plat
 * en part de PIB, à laquelle chaque système ajoute son seul stock. Deux
 * systèmes, ceux entre lesquels la décision se prend ; les deux autres sont
 * dans le graphique et le tableau du dessus, et la constante
 * `SYSTEMES_DETTE_PUBLIQUE` dit pourquoi ils ne sont pas ici.
 *
 * L'HYPOTHÈSE EST DITE, PAS CACHÉE : le reste des administrations publiques a
 * son propre solde, que le site ne modélise pas. Une dette qui monterait pour
 * d'autres raisons décalerait les courbes d'un même bloc sans changer leur
 * écart, et c'est cet écart — ce que la proposition ajoute ou retire par
 * rapport au droit en vigueur — que le graphique donne à lire.
 */
function coutDettePublique(dette, fin, comptes) {
  const observee = dette.dettePubliqueObservee;
  const anneesObservees = Object.keys(observee).map(Number);
  if (!anneesObservees.length) return "";
  const depart = dette.anneeDepart;
  const anneeDette = dette.anneeDettePublique;
  const premiereObservee = Math.min(...anneesObservees);
  const annees = [];
  for (let annee = premiereObservee; annee <= fin; annee += 1) annees.push(annee);
  const courbes = [new g.Serie(
    "Dette publique observée, toutes administrations",
    annees.map((annee) => (annee in observee ? observee[annee] * 100 : null)),
    "var(--serie-1)",
    false,
    "INSEE, au sens de Maastricht",
  )];
  for (const scenario of SYSTEMES_DETTE_PUBLIQUE) {
    courbes.push(new g.Serie(
      LIBELLES_SYSTEMES[scenario],
      annees.map((annee) => (
        annee >= depart ? dette.dettePublique(scenario, annee) * 100 : null
      )),
      COULEURS_SCENARIOS[scenario],
      scenario === "notionnel_liberal",
      "la dette tenue à plat, plus le stock du système",
    ));
  }
  const trace = g.graphique(
    `La dette publique de ${premiereObservee} à ${anneeDette}, puis ce `
    + `que le système actuel et la proposition y ajoutent jusqu'en ${fin}, `
    + "en part du PIB",
    annees, courbes, "% du PIB", false, 0, true, depart, "projection",
    ["", ...SYSTEMES_DETTE_PUBLIQUE.map(
      (scenario) => LIBELLES_SYSTEMES[scenario].split(".")[0],
    )],
    "Année", null, "", 0, 0.0, pibDesAnnees(comptes, annees),
  );
  const actuel = dette.dettePublique("actuel", fin);
  const proposition = dette.dettePublique("notionnel_liberal", fin);
  const ecart = proposition - actuel;
  const pibFin = pibDeConversion(comptes, fin);
  let lecture;
  if (Math.abs(ecart) < 0.005) {
    lecture = "la proposition et le système actuel laissent le pays au même point";
  } else if (ecart > 0) {
    lecture = `la proposition laisse le pays ${g.pourcentage(ecart, false, 0)} `
      + "du PIB plus endetté que le système actuel, "
      + `${g.milliards(ecart * pibFin)} de plus`;
  } else {
    lecture = `la proposition laisse le pays ${g.pourcentage(-ecart, false, 0)} `
      + "du PIB moins endetté que le système actuel, "
      + `${g.milliards(-ecart * pibFin)} de moins`;
  }
  return `
<p>Ce stock ne part pas de rien : le pays porte déjà une dette, que le
graphique suivant pose dessous — celle des administrations publiques au sens
de Maastricht (État, collectivités, Sécurité sociale), telle que l'INSEE la
publie de ${premiereObservee} à ${anneeDette}, puis, à compter de ${depart},
tenue à son niveau de ${anneeDette} en part du PIB, chaque système y ajoutant
son stock. C'est l'échelle qui manquait : ce que le système de retraite
ajoute se lit à côté de ce que le pays doit déjà.</p>

${trace}

<p><strong>La dette publique faisait
${g.pourcentage(dette.dettePubliqueDepart, false, 0)} du PIB fin
${anneeDette}.</strong> Soit
${enMilliards(comptes, dette.dettePubliqueDepart, anneeDette)}. Si rien
d'autre ne bougeait, le système actuel la porterait à
${g.pourcentage(actuel, false, 0)} du PIB en ${fin},
${g.milliards(actuel * pibFin)}${auPib(comptes, fin)}, et la proposition à
${g.pourcentage(proposition, false, 0)}, ${g.milliards(proposition * pibFin)} :
${lecture}. L'écart entre les deux courbes est exactement l'écart entre les deux
stocks du graphique précédent, et c'est lui qui se lit ici, à l'échelle du
pays. Pointez une année : chaque part s'y lit aussi en milliards, ceux de
l'année jusqu'en ${comptes.pib.derniereAnnee}, puis la même part du PIB de
${comptes.pib.derniereAnnee}.</p>

<div class="note"><strong>Ce n'est pas une prévision de la dette
publique.</strong> Le reste des administrations publiques (l'État hors
retraite, les collectivités, l'assurance maladie) a son propre solde, que ce
site ne modélise pas. La dette est donc tenue à plat, en part du PIB, à son
niveau de ${anneeDette}, et seule la retraite la déplace. Une dette qui
monterait, ou baisserait, pour d'autres raisons décalerait les deux courbes
d'un même bloc sans changer leur écart. Les systèmes 2 et 3 ne sont pas
tracés : leur réserve, posée sous cette dette, dessinerait un pays qui l'a
remboursée plusieurs fois, ce qu'aucun système notionnel ne ferait puisque le
coefficient d'équilibre rend cette marge aux pensions ; et son échelle
écraserait l'écart qui compte. Leur stock est dans le tableau.</div>
`;
}

/**
 * La frise des flux : chaque année, ce qui rentre, ce qui sort, ce qui reste.
 *
 * LA SECTION PRÉCÉDENTE DONNE LA COURBE ; CELLE-CI DONNE LE REGISTRE. Une
 * colonne par année et par système, où l'on voit passer l'argent : ce qui
 * rentre dans la caisse, ce qui en sort, et le pied de la caisse — emprunté
 * quand il manque, placé quand il reste — qui va grossir ou réduire le stock
 * écrit dessous. Le stock au 1er janvier est celui du 31 décembre précédent,
 * rapporté au PIB de l'année : c'est ce qui fait que chaque colonne tombe
 * juste, au dixième près, avec les mêmes nombres que la courbe.
 *
 * Un système à la fois, par les mêmes onglets que les grilles de Cas types :
 * quatre frises rendues, une seule visible, et le premier onglet reste visible
 * là où `:has()` n'existe pas.
 */
function coutDetailFrise(contexte) {
  const c = contexte.cout();
  const dette = c.dette;
  if (!dette.annees.length) return "";
  const solde = c.solde;
  const comptes = contexte.comptes();
  const depart = dette.anneeDepart;
  const fin = dette.derniereAnnee;

  const frise = (scenario, libelle) => {
    const lignes = [];
    let precedent = 0.0;
    for (const ligne of dette.annees) {
      const bilan = solde.annee(ligne.annee);
      lignes.push(new g.AnneeFrise(
        ligne.annee,
        bilan.ressourcesDe(scenario) * 100,
        bilan.depense(scenario) * 100,
        ligne.interet(scenario) * 100,
        precedent / (1.0 + ligne.croissance) * 100,
        ligne.stock(scenario) * 100,
        ligne.croissance,
        pibDeConversion(comptes, ligne.annee),
      ));
      precedent = ligne.stock(scenario);
    }
    return g.friseFlux(
      "Ce qui rentre, ce qui sort et ce qui s'accumule chaque année de "
      + `${dette.premiereAnnee} à ${fin}, ${libelle}`,
      lignes,
    );
  };

  const court = (libelle) => libelle.split(". ").slice(1).join(". ");
  const onglets = SCENARIOS_COMPARES.map(([scenario, libelle], rang) => (
    `<input type="radio" name="grille" id="grille-${scenario}"`
    + (rang === 0 ? " checked" : "")
    + `><label for="grille-${scenario}">${echapper(court(libelle))}</label>`
  )).join("");
  const panneaux = SCENARIOS_COMPARES.map(([scenario, libelle], rang) => (
    `<div class="panneau" data-onglet="${scenario}"`
    + (rang === 0 ? "" : " hidden") + ">"
    + `<h3>${echapper(libelle)} ${badgeScenario(scenario)}</h3>`
    + frise(scenario, court(libelle).toLowerCase()) + "</div>"
  )).join("");
  return g.depliant(
    "La frise des flux : chaque année, ce qui rentre, ce qui sort, ce qui reste", `
<p>La courbe de la dette se lit ici colonne par colonne, une tous
les cinq ans, comme un registre. À gauche <strong>ce qui rentre</strong> dans la
caisse, à droite <strong>ce qui sort</strong>, au milieu la caisse elle-même,
aussi haute que le plus grand des deux : son pied est rouge quand il manque de
l'argent, et cet argent est emprunté ; vert quand il en reste, et cet argent
est placé. Dessous, en chiffres, le stock : ce qu'il était au 1er janvier,
les intérêts de l'année, l'emprunt ou le placement, et ce qu'il est au 31
décembre. Chaque colonne tombe juste : le 31 décembre d'une année, rapporté au
PIB de la suivante, est son 1er janvier.</p>
<p class="discret">Tout est en part du PIB de l'année, comme sur la courbe, et
chaque part se lit aussi en milliards : la même part du PIB de
${comptes.pib.derniereAnnee}, la dernière année publiée. En milliards comme en
points, le 1er janvier reste un peu en deçà du 31 décembre de la veille : la
même dette, ou la même réserve, pèse moins dans un PIB qui a grandi. Le stock
n'est pas dessiné à l'échelle des flux, dont il vaut jusqu'à cinquante
fois la hauteur : il est écrit. Un stock négatif est une réserve, et ses intérêts lui
rapportent au lieu de lui coûter. La frise va de ${depart + 1} à ${fin}.</p>
<fieldset class="onglets"><legend>Système affiché</legend>${onglets}</fieldset>
<div class="panneaux">${panneaux}</div>
`,
    "cout-frise",
  );
}

/** Ce que la garantie vieillesse coûterait, lue sur la vraie distribution. */
function coutDetailGarantie(contexte) {
  const c = contexte.cout();
  const distribution = contexte.distribution();
  const simulateur = contexte.simulateur();
  const base = contexte.base;
  const millesime = distribution.millesime;
  // Les retraités qui résident en France, les seuls que la garantie sert.
  const effectifRetraites = simulateur.effectifs.effectif("tous_regimes", millesime)
    * distribution.partResidents;
  const versEnquete = simulateur.macro.coefficientPrix(
    base.annee_euros_garantie_vieillesse, millesime,
  );
  const anneeEnquete = c.annee(millesime);
  const facteur = anneeEnquete && anneeEnquete.garantie ? anneeEnquete.garantie.facteur : 1.0;
  const taux = base.taux_recours_garantie;
  // La forme du barème, dégressive, que le coût du modèle applique : les
  // tableaux de ce dépliant, calculés ici, la portent de même.
  const forme = formeGarantie(base);
  const seul = base.situation_foyer === "seul";
  const planchers = [
    ["Plancher de base, 800 € (vie à deux)", base.garantie_vieillesse_mensuelle],
    ["Plancher majoré, 1 050 € (personne seule)",
      base.garantie_vieillesse_mensuelle + base.allocation_isolement_mensuelle],
  ];
  // CE QUE LE DÉPLACEMENT UNIFORME CACHE, chiffré plutôt qu'affirmé : aucun
  // nombre n'est écrit en toutes lettres dans la note.
  const plancherSeul = (base.garantie_vieillesse_mensuelle
    + base.allocation_isolement_mensuelle) * versEnquete;
  const caracteristiques = new CaracteristiquesRetraites(contexte.paquet);
  // La part des femmes parmi les retraités résidant en France.
  const partFemmesGarantie = distribution.partFemmesResidents ?? caracteristiques.partFemmes;
  const rapportMesure = caracteristiques.rapportDeplacement();
  const ligneBascule = c.avenir.annee(base.annee_bascule);
  const garantieBascule = ligneBascule !== null ? ligneBascule.garantie : null;
  // Qui vit seul après 65 ans, lu au recensement et pesé sur les années vécues,
  // avec la mortalité des BÉNÉFICIAIRES, celle que le calage a retenue.
  const partSeule = {};
  for (const sexe of ["F", "H"]) {
    partSeule[sexe] = 1 - simulateur.vieEnCouple.partMoyenne(
      sexe,
      simulateur.mortalite.courbeSurvie(
        65, base.annee_bascule, sexe, true,
        garantieBascule ? garantieBascule.populationMortalite : null),
    );
  }
  const parSexe = new Map();
  for (const rapport of [1.0, rapportMesure]) {
    parSexe.set(rapport, coutGarantieParSexe(
      new DistributionPensions(contexte.paquet, "F"),
      new DistributionPensions(contexte.paquet, "H"),
      partFemmesGarantie, effectifRetraites, plancherSeul, facteur,
      rapport, null, null, forme.part, forme.taux,
    ));
  }
  // CE QUE LES MINIMA APPORTERAIENT À CE RAPPORT : les effectifs de
  // bénéficiaires sont lus, la masse vient du modèle. C'est pourquoi ce terme
  // est chiffré et non retenu dans r.
  const anneeEnqueteAvantages = contexte.avantages().annees.find(
    (ligne) => ligne.annee === millesime);
  let masseMinima = 0;
  if (anneeEnqueteAvantages) {
    for (const cle of ["minimum_contributif", "minimum_garanti"]) {
      masseMinima += anneeEnqueteAvantages.lignes[cle] || 0;
    }
  }
  const beneficiairesMinima = {
    F: caracteristiques.beneficiairesMinimum("F") * 1e3,
    H: caracteristiques.beneficiairesMinimum("H") * 1e3,
  };
  const totalMinima = beneficiairesMinima.F + beneficiairesMinima.H;
  const montantMinima = totalMinima ? masseMinima * 1e6 / totalMinima : 0;
  const partMinima = {};
  for (const sexe of ["F", "H"]) {
    partMinima[sexe] = beneficiairesMinima[sexe] * montantMinima
      / (caracteristiques.valeur("effectifs", sexe) * 1e3
         * caracteristiques.valeur("pension_droit_direct", sexe) * 12);
  }
  const rapportMinima = (1 - partMinima.F) / (1 - partMinima.H);
  parSexe.set(rapportMesure * rapportMinima, coutGarantieParSexe(
    new DistributionPensions(contexte.paquet, "F"),
    new DistributionPensions(contexte.paquet, "H"),
    partFemmesGarantie, effectifRetraites, plancherSeul, facteur,
    rapportMesure * rapportMinima, null, null, forme.part, forme.taux,
  ));
  const coutUniforme = parSexe.get(1.0).coutAnnuelMeur;
  const ecartMesure = coutUniforme > 0
    ? parSexe.get(rapportMesure).coutAnnuelMeur / coutUniforme - 1 : 0;
  const coutParSexe = (rapport) => milliards(
    parSexe.get(rapport).coutAnnuelMeur * taux / versEnquete, 1);
  const assiettes = [
    [`Pensions de ${millesime}`, 1.0],
    [`Pensions du système 4 en ${millesime}`, facteur],
  ];
  const lignes = [];
  for (const [titreAssiette, facteurAssiette] of assiettes) {
    for (const [titrePlancher, mensuel] of planchers) {
      const chiffre = coutGarantie(
        distribution, effectifRetraites, mensuel * versEnquete, facteurAssiette,
        forme.part, forme.taux,
      );
      lignes.push([
        echapper(`${titreAssiette} — ${titrePlancher}`),
        g.pourcentage(chiffre.partBeneficiaires, false, 1),
        `${g.nombre(chiffre.beneficiaires * taux / 1e6, 1)} M`,
        g.euros(chiffre.complementMoyenMensuel / versEnquete),
        milliards(chiffre.coutAnnuelMeur * taux / versEnquete, 1),
      ]);
    }
  }
  const garantieBasse = coutGarantie(
    distribution, effectifRetraites,
    base.garantie_vieillesse_mensuelle * versEnquete, 1.0, forme.part, forme.taux,
  );
  const garantieScenario = coutGarantie(
    distribution, effectifRetraites,
    base.garantie_vieillesse_mensuelle * versEnquete, facteur, forme.part, forme.taux,
  );

  // La trajectoire, à quelques dates : ce que la ligne « s'ajoute au
  // système 4 » des tableaux du haut contient, et pourquoi elle décroît.
  const derniere = contexte.depenses().derniereAnnee;
  const etapes = [];
  for (const millesimeEtape of [millesime, derniere, 2030, 2050, c.avenir.derniereAnnee]) {
    const ligne = c.avenir.annee(millesimeEtape);
    if (ligne === null || !ligne.garantie || etapes.some(([a]) => a === millesimeEtape)) {
      continue;
    }
    etapes.push([millesimeEtape, ligne]);
  }
  const lignesEtapes = etapes.map(([annee, ligne]) => [
    String(annee),
    g.nombre(ligne.garantie.facteur, 2),
    `${g.nombre(ligne.garantie.effectif / 1e6, 1)} M`,
    `${g.nombre(ligne.garantie.ayantsDroit / 1e6, 1)} M`,
    `${g.nombre(ligne.garantie.beneficiaires / 1e6, 1)} M`,
    milliards(ligne.coutConstants(COMPOSANTE_GARANTIE), 1),
    g.pourcentage(ligne.partPib(COMPOSANTE_GARANTIE), false, 2),
  ]);

  // La reprise sur succession, année par année : les avances que la garantie
  // constitue à compter de la bascule, ce que les décès libèrent, ce que les
  // successions rendent, et ce qui reste à l'impôt.
  const etapesReprises = [];
  for (const millesimeEtape of [base.annee_bascule, 2030, 2040, 2050, 2060,
    c.avenir.derniereAnnee]) {
    const ligne = c.avenir.annee(millesimeEtape);
    if (ligne === null || !ligne.garantie || millesimeEtape < base.annee_bascule
        || etapesReprises.some(([a]) => a === millesimeEtape)) {
      continue;
    }
    etapesReprises.push([millesimeEtape, ligne]);
  }
  const lignesReprises = etapesReprises.map(([annee, ligne]) => [
    String(annee),
    milliards(ligne.coutConstants(COMPOSANTE_GARANTIE), 1),
    milliards(ligne.garantie.avancesLibereesConstants, 1),
    milliards(ligne.reprisesConstants(), 1),
    milliards(ligne.garantieNetteConstants(), 1),
    g.pourcentage(ligne.partPib(COMPOSANTE_GARANTIE) - ligne.partPibReprises(),
                  false, 2),
    milliards(ligne.garantie.stockAvancesConstants, 0),
  ]);
  // La part que la succession couvre, telle que la trajectoire l'a retenue :
  // calculée sur le patrimoine des retraités, ou réglée.
  const partReprise = garantieBascule ? garantieBascule.partReprise : 0.0;
  const dureeAvances = garantieBascule ? garantieBascule.dureeAvances : 0.0;
  const partFemmes = garantieBascule ? garantieBascule.partFemmes : 0.0;
  const avancesSuccession = garantieBascule
    ? garantieBascule.avancesParSuccession : 1.0;
  const repriseCalculee = base.part_reprise_garantie === null
    || base.part_reprise_garantie === undefined;
  const patrimoine = simulateur.patrimoine;
  const modestes = patrimoine.statistiques("retraites_q1");
  const retraites = patrimoine.statistiques("retraites");
  // Les trois règles qui protègent la reprise, telles que la couverture les
  // compte (`recouvrement`) : elles n'ont d'objet que si la part est calculée.
  let reglesReprise = "";
  if (repriseCalculee && garantieBascule) {
    const immediate = garantieBascule.partRepriseImmediate;
    reglesReprise = `<p class="discret"><strong>Les trois règles qui protègent la
reprise sont comptées.</strong> ${g.pourcentage(garantieBascule.decesEnCouple, false, 0)} des bénéficiaires meurent en couple :
le logement attend alors le conjoint survivant, qui vit encore
${g.nombre(garantieBascule.dureeVeuvage, 1)} ans en moyenne, et n'est repris qu'au bout de
${garantieBascule.reportAnnees} ans, intérêts courus. Un ménage est tenu pour propriétaire au-delà
de ${g.euros(base.patrimoine_minimal_proprietaire)} de patrimoine, en euros de 2018 comme les montants qui suivent, et son
logement en fait alors
${g.pourcentage(base.part_logement_proprietaires, false, 0)}. Les donations faites dans les dix ans qui précèdent
l'ouverture, ou après, sont rendues à la succession des ménages qui en ont
fait : ${g.pourcentage(base.part_donateurs_modestes, false, 0)} des ménages retraités les moins dotés,
${g.pourcentage(base.part_donateurs_retraites, false, 0)} de l'ensemble selon le COR, pour
${g.euros(base.donation_moyenne_modestes)} et ${g.euros(base.donation_moyenne_retraites)} donnés, dont la règle atteint
${g.pourcentage(base.part_donations_fenetre * base.part_donations_connues, false, 0)}, un don manuel qu'on ne déclare pas lui
échappant. L'assurance-vie, enfin, est hors succession : elle fait
${g.pourcentage(base.part_assurance_vie_patrimoine, false, 0)} du patrimoine des ménages les moins dotés selon la Banque de
France, et la règle n'en reprend que les primes de la même fenêtre, supposées
${g.pourcentage(base.part_assurance_vie_reprise, false, 0)} du capital. Ce que la succession couvre se partage donc
entre ${g.pourcentage(immediate, false, 0)} rendus au décès et
${g.pourcentage(partReprise - immediate, false, 0)} que le logement des couples rend plus
tard, en valeur au décès. Ces règles pèsent peu sur le chiffre, parce que la
créance dépasse déjà, et de loin, ce que la plupart des successions
contiennent ; elles comptent pour ce qu'elles empêchent.</p>
`;
  }
  // Le temps passé en couple après 65 ans, sur la table du vingtile des
  // bénéficiaires : ce qui regroupe deux avances sur une succession.
  const vieEnCouple = simulateur.vieEnCouple;
  const populationGarantie = garantieBascule
    ? garantieBascule.populationMortalite : null;
  const coupleH = vieEnCouple.partMoyenne("H", simulateur.mortalite.courbeSurvie(
    65, base.annee_bascule, "H", true, populationGarantie));
  const coupleF = vieEnCouple.partMoyenne("F", simulateur.mortalite.courbeSurvie(
    65, base.annee_bascule, "F", true, populationGarantie));

  // Ce que la garantie remplace : les quatre minima, tels qu'ils coûtent la
  // dernière année observée. Les quatre sont ceux du système actuel : le
  // programme les supprime tous et n'en laisse qu'un, la garantie.
  const avantages = contexte.avantages().derniere;
  const montants = avantages ? avantages.lignes : {};
  const anneeMinima = avantages ? avantages.annee : derniere;
  // Les minima des exploitants agricoles sont deux lignes de la cascade, la
  // pension majorée de référence et le complément différentiel de la RCO :
  // un seul plancher, de deux étages.
  const remplaces = [
    ["Minimum vieillesse (ASPA)", ["minimum_vieillesse"], "lu dans les comptes"],
    ["Minimum contributif", ["minimum_contributif"], "calculé sur la grille"],
    ["Minimum garanti de la fonction publique", ["minimum_garanti"], "calculé sur la grille"],
    ["Minima des exploitants agricoles, base et complémentaire",
      ["pension_majoree_reference", "complement_differentiel_rco"], "calculés sur la grille"],
  ];
  const montantDe = (codes) => codes.reduce((somme, code) => somme + (montants[code] || 0), 0);
  let totalRemplace = 0;
  for (const [, codes] of remplaces) totalRemplace += montantDe(codes);
  const lignesRemplaces = remplaces.map(([libelle, codes, source]) => [
    libelle, source, montantDe(codes) ? milliards(montantDe(codes), 2) : "—",
  ]);
  const garantieBrute = c.annee(anneeMinima).cout(COMPOSANTE_GARANTIE);
  lignesRemplaces.push(["<strong>Ce que ces quatre minima coûtent</strong>", "",
    `<strong>${milliards(totalRemplace, 1)}</strong>`]);
  lignesRemplaces.push([`Garantie vieillesse, aux pensions du système 4 en ${anneeMinima}`,
    "distribution, ci-dessus", milliards(garantieBrute, 1)]);
  lignesRemplaces.push(["<strong>Ce que l'impôt paierait en plus</strong>", "",
    `<strong>${milliards(garantieBrute - totalRemplace, 1)}</strong>`]);

  return g.depliant("Ce que coûte la garantie vieillesse", `
<p>La garantie du système 4 est <strong>dégressive</strong> : jusqu'à
${forme.partTexte} du plancher, elle verse ce qui manque à une pension pour
l'atteindre ; au-delà, chaque euro de pension ne lui retire que
${forme.tauxTexte}, et elle s'éteint à ${forme.sortieTexte} fois le plancher.
Son coût est donc tout entier celui du <strong>bas de la distribution des
pensions</strong>, et treize carrières de référence ne décrivent pas une distribution.
La ligne « garantie vieillesse » des deux tableaux du haut n'est donc pas
tirée des cas types : elle est lue sur la distribution que l'échantillon
interrégimes de retraités de la DREES publie, par tranches de cent euros, pour
${millesime}. Les cas types ne servent qu'à dire <em>de combien cette
distribution bouge</em> d'une année à l'autre : la pension moyenne que la
garantie regarde (le compte notionnel plus la rente du pilier capitalisé, à
partir de 65 ans), rapportée à la pension moyenne du système actuel en
${millesime}. Ce facteur vaut ${g.nombre(facteur, 2)} en ${millesime} : les
pensions du système 4 y sont plus basses que celles servies, parce que le
compte rétroactif ne rend que ce qui a été cotisé. Il monte ensuite avec les
salaires, face à un plancher indexé sur les prix, et la garantie décroît.</p>

${g.tableau(
    ["Année", "Facteur de déplacement", "Retraités de 65 ans et plus",
      "Ayants droit", "Bénéficiaires",
      `Coût annuel, milliards d'euros ${c.anneeEuros}`,
      "Part du PIB"],
    lignesEtapes,
    ["nombre", "nombre", "nombre", "nombre", "nombre", "nombre", "nombre"],
    `La garantie vieillesse dans la trajectoire, plancher ${
      seul ? "majoré (personne seule)" : "de base (vie à deux)"}`,
    true,
  )}

<p><strong>Ce que les successions rendent.</strong> La garantie est une
avance : chaque euro versé depuis la bascule porte intérêt au taux réel que la
courbe des taux sans risque implique, une fois l'inflation retirée, et devient
une créance sur la succession. Le modèle suit ces avances par âge et les
libère au décès, avec la mortalité du vingtile de niveau de vie où la pension
moyenne des bénéficiaires les place, les deux sexes pesés comme ils le sont
parmi les ayants droit, ${g.pourcentage(partFemmes, false, 0)} de femmes : une
avance dure ${g.nombre(dureeAvances, 1)} ans en moyenne.
La succession en couvre ${g.pourcentage(partReprise, false, 0)}, ${repriseCalculee ? "calculés sur le patrimoine des ménages retraités selon leur revenu" : "le réglage « Part de l'avance couverte par la succession »"}. Ce que la succession ne couvre pas
est abandonné : c'est cette part-là, et elle seule, que l'impôt finance pour
de bon. Les lignes « dont reprises » et « garantie nette » des tableaux du
haut en viennent.</p>

<p class="discret">Le patrimoine des retraités selon leur pension n'est publié
nulle part. Le COR a publié, sur l'enquête Histoire de vie et Patrimoine 2018,
le patrimoine brut des ménages retraités selon leur revenu disponible : une
médiane de ${g.euros(modestes.mediane)} pour le quart le plus modeste, de ${g.euros(retraites.mediane)} pour
l'ensemble. Chaque tranche de pension que la garantie sert reçoit l'avance qu'elle
constituerait, et la part que la succession en couvre est celle du quart le
plus modeste pour le premier quart des retraités, celle de l'ensemble à partir
de la médiane, et le mélange entre les deux ; la part retenue est la moyenne,
pesée par les avances.</p>

<p class="discret"><strong>Une succession porte ${g.nombre(avancesSuccession, 2)} avances</strong>, et
c'est presque toujours celle de la femme. La règle reporte la reprise du
logement au décès du conjoint survivant ; or un homme de 65 ans vit en couple ${g.pourcentage(coupleH, false, 0)} du
temps qui lui reste, une femme ${g.pourcentage(coupleF, false, 0)}, et le conjoint est lui aussi sous
le plancher assez souvent pour que les deux avances se retrouvent sur la même
succession. Le patrimoine du fichier étant celui d'un ménage, c'est bien ce
total-là qu'il affronte, et une avance deux fois plus grosse est moins bien
couverte, non mieux. Les pensions des deux conjoints sont supposées
indépendantes, ce qu'elles ne sont pas : la corrélation des revenus dans un
couple rendrait ce nombre plus grand. Deux choses que le calcul ne voit
toujours pas, faute du fichier individuel de l'enquête : une femme dont la
pension est basse vit souvent dans un ménage qui ne l'est pas — le calcul le
sait pour son espérance de vie, non pour son patrimoine —, et deux concubins
ne se succèdent pas l'un à l'autre, alors que le recensement les compte en
couple. Le réglage « Part de l'avance couverte par la succession » remplace
tout ce calcul par un nombre.</p>

${reglesReprise}
${g.tableau(
    ["Année", "Versé", "Avances libérées par les décès", "Reprises",
      "Garantie nette", "Net en part du PIB", "Avances en cours"],
    lignesReprises,
    ["nombre", "nombre", "nombre", "nombre", "nombre", "nombre", "nombre"],
    `La reprise sur succession dans la trajectoire, milliards d'euros `
      + `${c.anneeEuros}`,
    true,
  )}

<p>Deux lectures à la date de l'enquête, et deux planchers. Ce que la garantie
coûterait <strong>aux pensions d'aujourd'hui</strong>, en remplacement de
l'ASPA, est un calcul qui ne doit rien au modèle ; ce qu'elle coûterait
<strong>aux pensions du système 4</strong> déplace toute la distribution du
facteur ci-dessus. Le plancher de base vaut pour qui vit à deux, le plancher
majoré pour qui vit seul : <strong>ces deux lignes encadrent le coût sans le
donner</strong>. L'enquête sur les pensions ne dit pas avec qui l'on vit ; le
recensement le dit, et la trajectoire l'y lit depuis le 21 septembre 2026, âge
par âge et sexe par sexe, sur les années vécues après 65 ans :
${g.pourcentage(partSeule.F, false, 0)} des femmes ne vivent pas en couple,
contre ${g.pourcentage(partSeule.H, false, 0)} des hommes. « Seul »
s'entend au sens de l'ASPA : hors couple, qu'on vive ou non avec un enfant ou
un proche. Elle sert donc les
deux planchers dans cette proportion, ce qui met le coût entre les deux bornes
plutôt que sur la plus haute. <em>Jusqu'à cette date, elle servait le plancher
majoré à tout le monde, et surestimait la garantie de près d'un quart.</em></p>

<p><strong>Servie d'office, à tous les ayants droit.</strong> La garantie ne
se demande pas, là où l'ASPA se réclame, et où
la DREES mesure qu'une personne seule éligible sur deux ne la réclame pas, la
crainte de la reprise sur succession étant le premier motif donné. Les
bénéficiaires et les coûts de ce dépliant, la ligne « s'ajoute au système 4 »
des tableaux du haut et le tableau poste par poste comptent donc
${g.pourcentage(taux, false, 0)} des ayants droit. Le paramètre
<code>taux_recours_garantie</code> porte ce recours ; un demi, le non-recours
de l'ASPA, diviserait ces coûts par deux.</p>

${g.tableau(
    ["Assiette et plancher", "Ayants droit", "Bénéficiaires",
      "Complément moyen",
      `Coût annuel, milliards d'euros ${base.annee_euros_garantie_vieillesse}`],
    lignes,
    ["", "nombre", "nombre", "nombre", "nombre"],
    `Coût annuel de la garantie vieillesse, barème appliqué à la `
      + `distribution des pensions de l'EIR ${millesime}`,
    true,
  )}

<p class="discret">Pensions <strong>brutes de droit direct</strong>, la seule des
huit distributions publiées qui soit dans la même grandeur que celles du modèle.
Les pensions d'une tranche de cent euros sont supposées y être réparties
uniformément, et la tranche ouverte du haut est traitée comme une masse
ponctuelle. Le déplacement est <em>proportionnel et uniforme</em>, alors que le
scénario ne déplace pas toutes les carrières du même rapport ; la forme de la
distribution est celle de ${millesime}, tenue constante sur toute la série, le
passé comme l'avenir. Ce tableau applique le barème à tous les retraités de
${millesime} ; la trajectoire ne l'applique qu'à ceux de 65 ans et plus, d'où un
coût plus bas la même année.</p>

<div class="note"><strong>Les pensions des femmes tombent plus que celles des
hommes, et le modèle le mesure.</strong> Le système 4 retire les droits non
cotisés : assurance vieillesse des parents au foyer, chômage, maladie,
majorations de durée. Un compte notionnel ne crédite que ce qui a été cotisé,
or l'enquête dit quelle part de la carrière ne l'a pas été :
${g.pourcentage(caracteristiques.partNonCotisee("F"), false, 1)} chez les
femmes contre
${g.pourcentage(caracteristiques.partNonCotisee("H"), false, 1)} chez les
hommes. La majoration pour enfants corrige dans l'autre sens, étant
proportionnelle à la pension et donc un peu plus lourde chez les hommes
(${g.pourcentage(caracteristiques.partMajorations("H"), false, 1)} contre
${g.pourcentage(caracteristiques.partMajorations("F"), false, 1)}). Reste un
rapport de ${g.nombre(rapportMesure, 3)} : les pensions des femmes tombent d'un
sixième de plus. Le tableau les déplace donc chacune du sien, la moyenne
d'ensemble restant déplacée du facteur que la grille donne. La convention
uniforme, celle d'avant le 21 septembre 2026, valait
${coutParSexe(1.0)} là où celle-ci donne ${coutParSexe(rapportMesure)} :
elle sous-estimait de ${g.pourcentage(ecartMesure, false, 0)}. Les minima de
pension n'entrent pas dans ce rapport, et c'est le seul terme qui manque :
l'enquête en publie la part des bénéficiaires,
${g.pourcentage(caracteristiques.partMinimumPension("F"), false, 0)} des
femmes contre
${g.pourcentage(caracteristiques.partMinimumPension("H"), false, 0)} des
hommes, mais jamais ce qu'ils apportent, qu'il faut prendre au modèle. Ce
qu'ils pèsent est chiffré : ${g.pourcentage(partMinima.F, false, 1)} de
la pension des femmes contre
${g.pourcentage(partMinima.H, false, 1)} de celle des hommes, ce qui
mènerait ce tableau à ${coutParSexe(rapportMesure * rapportMinima)}. Moins
d'un pour cent de plus, et le minimum vieillesse ne fait rien du tout : il est
sur une ligne à part de la pension de droit direct, que ce barème déplace.</div>

<p><strong>Ce qu'elle remplace.</strong> <strong>La garantie est le seul
plancher du système 4</strong> : elle succède à l'ASPA, et le minimum
contributif, le minimum garanti de la fonction publique et la pension majorée
de référence disparaissent avec elle. Le minimum garanti n'est gardé dans ce
tableau que pour montrer le système actuel : un fonctionnaire le perçoit, la
proposition le supprime comme les trois autres. Ce que l'impôt paierait
<em>en plus</em> est la garantie moins ces quatre-là.</p>

${g.tableau(
    ["Ligne", "D'où vient le chiffre", `En ${anneeMinima}`],
    lignesRemplaces,
    ["", "texte", "nombre"],
    `Ce que la garantie vieillesse remplace, en ${anneeMinima}`,
    true,
  )}

<p class="discret">Le minimum vieillesse est le poste des comptes de la
protection sociale ; les trois autres sont calculés sur la grille des cas
types, qui n'est pas une population et les sous-estime : le minimum
contributif est réclamé par des carrières courtes que la grille ne compte
guère, et les minima des exploitants ne vont qu'aux pensions qui prennent effet
depuis leur création, 2009 pour la pension majorée de référence, 2015 pour le
complément différentiel. Le total est donc une borne basse, et l'écart une
borne haute.</p>

<div class="note"><strong>Le non-recours de l'ASPA n'est pas celui de la
garantie.</strong> L'ASPA est réclamée par <strong>une personne seule éligible
sur deux</strong> : fin 2016, 321 200 personnes vivaient sous son plafond sans
la demander, pour 790 millions d'euros non versés, soit 59 % des sommes servies
(DREES, <em>Les dossiers de la DREES</em> n° 97, mai 2022). La garantie, servie
d'office, va à tous ses ayants droit : ce qu'elle coûte en plus est compté
ainsi, et le recours de l'ASPA le diviserait par deux. En sens inverse,
la garantie est une <strong>avance reprise sur la succession</strong>, dès le
premier euro et avec intérêts, là où l'ASPA n'est récupérée qu'au-delà d'un
seuil d'actif net : le Fonds de solidarité vieillesse en a retiré 108,7
millions d'euros en 2024 (143,9 en 2023, avant le relèvement du seuil), deux
pour cent de ce qu'elle verse. La garantie touche une population bien plus
large, et souvent propriétaire. La ligne « s'ajoute au système 4 » reste
<strong>brute, avant reprise</strong>.</div>

<div class="note"><strong>La garantie n'est pas l'ASPA à un autre
montant.</strong> L'ASPA regarde <em>toutes les ressources du foyer</em> et ne
sert rien à un couple à 300 € et 1 500 € ; la garantie ne regarde que la pension
d'une personne, et sert 500 € au premier. C'est ce changement d'assiette, plus
encore que le montant, qui fait passer d'une allocation servie à quelques
centaines de milliers de personnes à une allocation ouverte à
${g.nombre(garantieBasse.beneficiaires / 1e6, 1)} millions de retraités aux
pensions d'aujourd'hui, et à
${g.nombre(garantieScenario.beneficiaires / 1e6, 1)} millions à celles du
système 4, servis d'office.</div>
`, "cout-garantie");
}

/**
 * Le pilier capitalisé n'est pas dans ce bilan, et il faut dire pourquoi.
 *
 * Une page qui compte ce qui rentre et ce qui sort d'un système en répartition
 * doit dire ce qu'elle fait d'un prélèvement qui n'y entre pas. Le pilier ne
 * finance aucune pension d'aujourd'hui : il constitue un capital, au nom de
 * celui qui verse. Il ne change donc ni les ressources, ni les dépenses, ni le
 * solde d'aucun des quatre systèmes comparés — mais il change ce que coûte le
 * travail, et c'est cela qu'il faut chiffrer.
 */
// Les années où la trajectoire du pilier est lue : la bascule, puis tous les
// dix ans jusqu'à l'horizon.
const ETAPES_PILIER = [0, 4, 14, 24, 34, 44];

/**
 * Ce que le pilier de TOUS les cotisants collecte, prélève, détient et sert,
 * année par année, sous le régime de frais réglé.
 *
 * LE NIVEAU VIENT DU COMPTE DU COR, PAS DE LA GRILLE. Les versements du pilier
 * sont les cotisations du système 4 — 18 % de l'assiette, ancrés sur les
 * ressources publiées — multipliées par le rapport des deux taux ; la grille ne
 * fournit que des rapports par euro versé : frais, encours, rentes. C'est la
 * règle de toute la page, et le pilier ne la contourne pas.
 */
function coutPilierTrajectoire(contexte) {
  const base = contexte.base;
  const cout = contexte.cout();
  const { avenir, solde } = cout;
  const tauxLiberal = base.taux_cotisation_liberal;
  if (!avenir.annees.length || !solde.annees.length || tauxLiberal <= 0) return "";
  const facteur = tauxCapitalisationApplique(base) / tauxLiberal;
  if (facteur <= 0) return "";

  const niveaux = (ligne) => {
    const bilan = solde.annee(ligne.annee);
    if (!ligne.pilier || !bilan || ligne.pib <= 0) return null;
    const part = bilan.postesRessources("notionnel_liberal").cotisations * facteur;
    const montants = ligne.pilier.niveaux(part * ligne.pib * ligne.coefficientConstants);
    montants.part_pib_versements = part;
    montants.part_pib_encours = part * ligne.pilier.encours;
    return montants;
  };

  const bascule = base.annee_bascule;
  const lignes = [];
  for (const ecart of ETAPES_PILIER) {
    const ligne = avenir.annee(bascule + ecart);
    const montants = ligne ? niveaux(ligne) : null;
    if (!montants) continue;
    lignes.push([
      String(ligne.annee),
      milliards(montants.versements, 0),
      milliards(montants.frais, 1),
      g.pourcentage(ligne.pilier.taux_frais_encours, false, 2),
      `${milliards(montants.encours, 0)} (${g.pourcentage(montants.part_pib_encours, false, 0)} du PIB)`,
      milliards(montants.rentes, 0),
    ]);
  }
  const cumuls = { versements: 0.0, frais: 0.0, frais_accumulation: 0.0,
    frais_rentes: 0.0, rentes: 0.0 };
  for (const ligne of avenir.projetees()) {
    const montants = niveaux(ligne);
    if (!montants) continue;
    for (const cle of Object.keys(cumuls)) cumuls[cle] += montants[cle];
  }
  if (!lignes.length || cumuls.versements <= 0) return "";
  const derniere = avenir.derniereAnnee;
  const partFrais = cumuls.frais / cumuls.versements;
  return `
<p><strong>Ce que le pilier collecte, ce que l'enveloppe prélève, ce qu'il
sert.</strong> Ce dépliant, lui, compte le pilier : pas dans le solde, qui
reste celui de la répartition, mais pour lui-même. Les versements sont les
cotisations du système 4 telles que le compte du COR les ancre, multipliées par
le rapport des deux taux (${g.pourcentage(tauxCapitalisationApplique(base), false, 0)}
contre ${g.pourcentage(tauxLiberal, false, 0)}) ; frais, encours et rentes
viennent des carrières types, par euro versé, sous le réglage « Frais du
pilier capitalisé » de cette page : chaque versement entre au tarif de son
année, les paliers font baisser les tarifs, et la rente garde les frais de
l'année où elle est souscrite.</p>

${g.tableau(
    ["Année", "Versements", "Frais prélevés dans l'année", "Frais de gestion, en part de l'encours", "Encours", "Rentes servies"],
    lignes,
    ["", "nombre", "nombre", "nombre", "nombre", "nombre"],
    `Le pilier de tous les cotisants, milliards d'euros de ${cout.anneeEuros}`,
    true,
  )}

<p>De ${avenir.premiereAnneeProjetee} à ${derniere}, le pilier collecte
${milliards(cumuls.versements, 0)} et l'enveloppe en prélève
${milliards(cumuls.frais, 0)}, soit
${g.pourcentage(partFrais, false, 1)} des versements :
${milliards(cumuls.frais_accumulation, 0)} pendant l'accumulation, sur les
versements et sur l'encours, et ${milliards(cumuls.frais_rentes, 0)} sur les
rentes, qui totalisent ${milliards(cumuls.rentes, 0)} servis. Le taux de
frais rapporté à l'encours baisse au fil du tableau : c'est la trajectoire des
frais, et la part du stock qui la suit. Changer le réglage change ce tableau,
et lui seul sur cette page.</p>`;
}

function coutDetailCapitalisation(contexte) {
  const base = contexte.base;
  const repartition_ = base.taux_cotisation_liberal;
  const capitalise = base.taux_capitalisation_obligatoire;
  const volontaire = tauxCapitalisationVolontaireApplique(base);
  const impose = repartition_ + capitalise;
  const total = impose + volontaire;
  // La ligne volontaire ne paraît que si elle existe : la retirer des
  // paramètres doit rendre au tableau la forme qu'il avait à deux lignes.
  const ligneVolontaire = volontaire
    ? [["Placé volontairement, les points rendus", "—",
      g.pourcentage(volontaire, false, 0)]]
    : [];
  const trajectoire = coutPilierTrajectoire(contexte);
  return g.depliant(
    "Ce que le pilier capitalisé prélève, et pourquoi il n'est pas dans ce bilan",
    `
<p>À compter de ${base.annee_bascule}, le système 4 prélève
${g.pourcentage(capitalise, false, 0)} de la rémunération <strong>en plus</strong>
des ${g.pourcentage(repartition_, false, 0)} de la répartition. Ces
${g.pourcentage(capitalise, false, 0)} ne paient aucune pension : ils
constituent un capital au nom de celui qui verse. Ils ne sont donc ni une
ressource ni une dépense du système de retraite, et <strong>aucun des chiffres
de cette page ne les compte</strong> — le solde du système 4 est celui de sa
répartition, comme celui des trois autres. Il en va de même des
${g.pourcentage(volontaire, false, 0)} que le cotisant peut ajouter de
lui-même : ils ne passent pas davantage par les caisses.</p>

${g.tableau(
    ["", "Aujourd'hui", "Système 4"],
    [
      ["Prélevé pour la répartition",
        g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0),
        g.pourcentage(repartition_, false, 0)],
      ["Prélevé pour la capitalisation, obligatoire", "—",
        g.pourcentage(capitalise, false, 0)],
      ...ligneVolontaire,
      ["Total imposé", g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0),
        g.pourcentage(impose, false, 0)],
      ["Total versé si les points rendus sont replacés",
        g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0),
        `<strong>${g.pourcentage(total, false, 0)}</strong>`],
    ],
    ["", "nombre", "nombre"],
    "Ce que coûte la retraite à celui qui travaille, part salariale et "
    + "patronale additionnées",
    true,
  )}

<p>Ce qui est <strong>imposé</strong> baisse de
${g.nombre((TAUX_ACTUEL_TOTAL - impose) * 100, 0)} points :
${g.pourcentage(impose, false, 0)} contre
${g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0)} aujourd'hui pour un salarié du
privé. La part qui finance les pensions des autres passe de
${g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0)} à
${g.pourcentage(repartition_, false, 0)} ; ce qui reste,
${g.pourcentage(capitalise, false, 0)}, revient à celui qui l'a versé — sous
forme de rente à la retraite, ou de capital à ses héritiers s'il meurt
avant.</p>

<p><strong>Le simulateur, lui, montre la seconde ligne du total.</strong> Les
${g.nombre((TAUX_ACTUEL_TOTAL - impose) * 100, 0)} points rendus, il les suppose
remis au même compte, et l'effort revient alors à
${g.pourcentage(total, false, 0)}, ce qu'il est déjà. C'est la seule façon de
comparer deux systèmes sans comparer en même temps deux niveaux d'effort : à ce
prix-là, ${g.pourcentage(tauxCapitalisationApplique(base), false, 0)} des
${g.pourcentage(total, false, 0)} appartiennent au cotisant et se
transmettent, contre rien aujourd'hui. Qui préfère garder ces points les garde,
et sa rente baisse de ce qu'ils auraient rapporté : la page de résultats écrit
les deux montants.</p>

${trajectoire}

<div class="note"><strong>Ce que cela ne dit pas.</strong> Le pilier est neutre
pour les comptes publics au moment où il se remplit, mais il ne l'est pas pour
toujours : les versements sont déductibles à l'entrée et la rente imposable à la
sortie, et le modèle ne calcule aucune fiscalité. Il ne dit rien non plus du
coût de transition : un euro prélevé pour être placé cesse d'être disponible
pour payer les pensions d'aujourd'hui. C'est vrai de toute capitalisation, et
c'est ce que ce prélèvement supplémentaire évite, puisqu'il ne prend rien à la
répartition.</div>`,
    "cout-capitalisation",
  );
}

/** Ce que chaque carrière type pèse dans les agrégats de la page. */
function coutDetailPoids(contexte) {
  const c = contexte.cout();
  const derniere = contexte.depenses().derniereAnnee;
  const casTypesDeLaGrille = contexte.casTypes().cas;
  const lignes = [...casTypesDeLaGrille]
    .sort((a, b) => (c.poids[b.code] || 0) - (c.poids[a.code] || 0))
    .map((cas) => [
      echapper(cas.libelle),
      cas.caisses.map((caisse) => caisse.replace(/_/g, " ")).join(", "),
      g.pourcentage(c.poids[cas.code] || 0, false, 1),
      g.pourcentage(c.poidsCotisants[cas.code] || 0, false, 1),
      g.pourcentage(1 / casTypesDeLaGrille.length, false, 1),
    ]);
  return g.depliant("Ce que chaque carrière type pèse dans ces chiffres", `
<p><strong>Deux pondérations se composent.</strong> Celle de la génération
vient de l'INSEE. Le <strong>cas type</strong> a deux poids. Dans les
<strong>dépenses</strong>, il pèse sa part des départs :
les retraités de sa caisse, publiés par la DREES, divisés par les têtes que la
pyramide donne aux cas types de la caisse, puis réglés chaque année pour que
chaque groupe de régimes pèse ce qu'il coûte cette année-là, selon les comptes
de la DREES jusqu'en ${derniere}, selon le COR ensuite. Dans les
<strong>recettes</strong>, il pèse ses cotisants, publiés et projetés par le
COR. À droite, la convention antérieure, qui les pesait à égalité.</p>

${g.tableau(
    ["Cas type", "Caisse dont il porte les effectifs",
      `Retraités en ${derniere}`, `Cotisants en ${derniere}`, "Ancienne convention"],
    lignes,
    ["", "texte", "nombre", "nombre", "nombre"],
    `Ce que chaque cas type pèse dans les agrégats de cette page, en ${derniere}`,
    true,
  )}
<p class="discret">Une caisse réclamée par plusieurs cas types se partage
également entre eux : la Cnav est celle des quatre carrières du privé, et aucune
source ne dit combien de ses retraités ont été cadres. Hors de la fenêtre que la
DREES publie (2004 à 2024), la répartition du bord est reconduite : la France
de 1960 comptait plus d'exploitants agricoles que ces poids ne le disent. Les
cotisants, eux, sont projetés jusqu'en 2070, et les régimes fermés s'y
éteignent : la SNCF n'en a plus aucun à cette date. La fonction publique d'État
n'y est publiée que d'un seul tenant, et se partage entre civils et militaires
à la clé du jaune budgétaire « Pensions », tenue constante.</p>
`, "cout-poids");
}

/** Trois séries, trois périmètres, et pourquoi ils ne se confondent pas. */
function coutDetailSources(contexte) {
  const comptes = contexte.comptes();
  const depenses = contexte.depenses();
  const c = contexte.cout();
  const solde = c.solde;
  const derniere = depenses.derniereAnnee;
  // La dernière année que les DEUX conventions portent : le bloc
  // complémentaire du COR s'arrête un an avant le compte principal, et
  // comparer deux années différentes ne dirait rien.
  const anneeEec = Math.min(comptes.derniereAnneeEec, comptes.derniereAnnee);
  // L'année où l'effort figé passe au-dessus du besoin. Elle est ce qui
  // empêche de lire l'écart entre conventions comme un biais constant, et elle
  // se calcule : l'écrire en dur, c'est promettre le rapport de 2026.
  let croisement = anneeEec;
  for (let annee = comptes.premiereAnneeEec; annee <= anneeEec; annee += 1) {
    if (comptes.soldeEec(annee) - comptes.solde(annee) >= 0) { croisement = annee; break; }
  }
  // Le brut et le net, à l'échelle du compte. La masse des pensions est celle
  // que la DREES ventile en droit direct et droit dérivé : le total du compte
  // est plus large — frais de gestion, action sociale —, et la CSG ne porte
  // que sur ce qui est versé à quelqu'un.
  const pensionsNettes = contexte.simulateur().baremePrelevements.pensions;
  const anneeMasse = Math.min(depenses.pensionsDroits.get("direct").derniereAnnee,
                              derniere);
  const pibMasse = depenses.pib.valeur(anneeMasse);
  const massePensions = ["direct", "derive"]
    .reduce((somme, categorie) => somme + depenses.pensionsDroit(categorie, anneeMasse), 0);
  const masseBrute = massePensions / pibMasse;
  // Le net au taux que le bilan porte cette année-là : ce que les prélèvements
  // prennent vraiment à la masse, que la DREES mesure. Le taux plein n'en
  // donnait que la plus petite valeur, les pensions modestes en étant
  // exonérées ou au taux réduit.
  const { tauxEffectif, anneeTauxEffectif } = solde.annee(anneeMasse);
  const masseNette = masseBrute * (1 - tauxEffectif);
  const masseCirculaire = massePensions * pensionsNettes.csg_affectee_vieillesse;
  // Le stock, à côté des flux : les droits acquis à date du tableau
  // supplémentaire du SEC 2010. Les années sont lues et non déduites — une
  // transmission tous les trois ans, et rien entre les deux.
  const anneesEngagements = comptes.anneesEngagements();
  const anneeEngagements = anneesEngagements[anneesEngagements.length - 1];
  const engagementsDernier = comptes.engagements(anneeEngagements);
  const engagementsSerie = anneesEngagements
    .map((annee) => `${g.pourcentage(comptes.engagements(annee), false, 0)} en ${annee} `
      + `(${enMilliards(comptes, comptes.engagements(annee), annee)})`)
    .join(", ");
  // L'écart des transmissions, en euros : au PIB de la dernière d'entre elles.
  const valeursEngagements = anneesEngagements.map((annee) => comptes.engagements(annee));
  const ecartEngagements = Math.max(...valeursEngagements) - Math.min(...valeursEngagements);
  // Le nôtre, figé sous les réglages de référence comme le reste du bilan :
  // sommer quatre-vingts années de flux chez le lecteur n'est pas possible.
  const engagement = contexte.bilan().engagements;
  const ecartPublie = engagement ? engagement.ecartPour(engagement.publie) : null;
  return g.depliant("D'où viennent ces chiffres", `
<p>Cette page croise deux producteurs de comptes, et ils ne comptent pas la
même chose. Rien n'est mélangé pour autant : du modèle, les deux premières
cartes n'empruntent qu'un <strong>rapport</strong> entre systèmes, qui est sans
dimension.</p>

<h3 class="intertitre">Le compte du système de retraite — Conseil d'orientation des retraites</h3>
<p>Dépenses, ressources et solde du même ensemble de régimes, sous la même
convention, de ${solde.premiereAnnee} à ${solde.derniereAnnee}. Champ : régimes
légalement obligatoires, FSV compris, RAFP exclu — ni dépendance, ni
capitalisation. ${g.pourcentage(comptes.depense(derniere), false, 2)} du PIB
en ${derniere}, ${enMilliards(comptes, comptes.depense(derniere), derniere)}.
C'est la source des trois cartes.</p>
<p class="discret">On lui prend les DEUX colonnes, jamais une seule : un solde
ne se fabrique pas en soustrayant deux périmètres. On aurait voulu les
ressources du même producteur que la dépense ci-dessous ; elles n'existent
pas. <strong>Les comptes de la protection sociale ne ventilent pas leurs
ressources par risque</strong> — une « recette du risque vieillesse » est une
donnée sans définition comptable, les cotisations d'un régime polyvalent
n'étant affectées à aucun risque.</p>
<p class="discret"><strong>Et sous une convention, qui est une hypothèse.</strong>
Le compte est tenu en « équilibre permanent des régimes » : ce que l'État verse
au régime de ses fonctionnaires et aux régimes spéciaux y suit, année par
année, ce qu'il faut pour les équilibrer. Ces régimes ne montrent donc jamais
de déficit, et le ${g.pourcentage(comptes.solde(anneeEec), true, 1)}
du PIB affiché pour ${anneeEec},
${enMilliards(comptes, comptes.solde(anneeEec), anneeEec, true)}${auPib(comptes, anneeEec)},
est un déficit APRÈS ce bouclage, non avant. Le COR publie aussi l'autre
convention, où l'effort de l'État est figé en part de PIB : le solde y serait
de ${g.pourcentage(comptes.soldeEec(anneeEec), true, 1)},
${enMilliards(comptes, comptes.soldeEec(anneeEec), anneeEec, true)}. L'écart
change de signe : l'effort figé est SOUS le besoin jusqu'en ${croisement}, et
au-dessus ensuite. Aucune des deux ne flatte ; elles déplacent
le déficit dans le temps, et l'État n'a promis ni l'une ni l'autre.</p>
<p class="discret"><strong>Et en BRUT, des deux côtés.</strong> Les pensions
comptées ici sont celles qui sont versées, avant la CSG, la CRDS, la CASA et la
cotisation maladie des complémentaires. Ces prélèvements en prennent
${g.pourcentage(tauxEffectif, false, 1)}, exonérations et taux réduits
compris : ce que la DREES mesure en ${anneeTauxEffectif}${anneeTauxEffectif < anneeMasse
    ? ", dernière année publiée" : ""}, et que le modèle applique à tous les
systèmes. La masse nette, avant l'impôt sur le revenu, vaut donc
${g.pourcentage(masseNette, false, 2)} du PIB en ${anneeMasse},
${g.milliards(masseNette * pibMasse)}, contre
${g.pourcentage(masseBrute, false, 2)} en brut,
${g.milliards(masseBrute * pibMasse)}.</p>
<p class="discret"><strong>Et une part de la recette est prélevée sur la
dépense.</strong> L'article L. 131-8 du code de la sécurité sociale reverse
${g.nombre(pensionsNettes.csg_affectee_vieillesse * 100, 2)} des
${g.nombre(pensionsNettes.csg_taux_plein * 100, 2)} points de CSG d'une pension
à la branche vieillesse : un tiers de ce qu'une pension paie revient au système
qui la verse. Au taux plein, cela fait au plus
${milliards(masseCirculaire)} en ${anneeMasse}, soit
${g.pourcentage(masseCirculaire / pibMasse, false, 2)} du PIB et le
cinquième des impôts et taxes que le compte encaisse. Le COR ne se trompe pas
en les comptant tous les deux, un compte d'encaissements le doit ; mais qui lit
« dépenses » et « ressources » comme deux grandeurs indépendantes se trompe de
cette somme-là.</p>
<p class="discret"><strong>Et tout cela est un FLUX.</strong> Ce qui rentre et
ce qui sort dans l'année. L'autre moitié d'un compte est ce que le système doit
DÉJÀ, au titre des droits que les vivants ont acquis : le règlement européen sur
les comptes nationaux le fait publier tous les trois ans, et pour la France il
vaut ${g.pourcentage(engagementsDernier, false, 0)} du PIB en
${anneeEngagements},
${enMilliards(comptes, engagementsDernier, anneeEngagements)}, presque tout
par répartition : <strong>près de quatre
années de production</strong>, contre quatorze pour-cent de dépense annuelle. Ce n'est pas une
dette : un droit acquis à date est une somme actualisée, et les trois
transmissions donnent ${engagementsSerie}. Soixante points de PIB d'écart,
${enMilliards(comptes, ecartEngagements, anneeEngagements)} au PIB de
${anneeEngagements}, sans qu'aucun droit ait changé : c'est le taux qui les actualise qui a bougé. L'ordre de
grandeur est tout ce qu'on en retient.</p>
<p class="discret"><strong>Et le dépôt calcule le sien.</strong> Sous la
convention du COR, dont la note dit que « le taux d'actualisation est supposé
égal chaque année à la croissance annuelle du PIB », actualiser revient à
sommer les flux en part de PIB : le modèle porte donc l'engagement sans
convention de plus. Il trouve
${g.pourcentage(engagement.partPib(), false, 0)} du PIB en ${engagement.annee}
pour le système actuel,
${enMilliards(comptes, engagement.partPib(), engagement.annee)}, dont
${g.pourcentage(engagement.retraites, false, 0)} déjà liquidés
(${enMilliards(comptes, engagement.retraites, engagement.annee)}) et
${g.pourcentage(engagement.actifs, false, 0)} au prorata des carrières en
cours (${enMilliards(comptes, engagement.actifs, engagement.annee)}). La
proposition en doit
${g.pourcentage(engagement.partPib("notionnel_liberal"), false, 0)},
${enMilliards(comptes, engagement.partPib("notionnel_liberal"), engagement.annee)} :
elle promet moins, elle doit moins.</p>
<p class="discret"><strong>Et l'écart avec les
${g.pourcentage(engagement.publie, false, 0)} publiés est un TAUX, pas un
droit.</strong> Les mêmes droits, actualisés
${g.nombre(ecartPublie * 100, 1)} point${ecartPublie * 100 >= 2 ? "s" : ""} de plus par an, valent exactement ce
que le tableau européen publie. Ni l'un ni l'autre n'est faux : un engagement
acquis n'a pas de niveau propre, il a un taux. C'est pourquoi le dépôt affiche
les deux et ne choisit pas.</p>

<h3 class="intertitre">Ce que d'autres caisses versent — rapports à la Commission des comptes de
la Sécurité sociale</h3>
<p>Le poste « transferts » du compte du COR, ventilé par celui qui paie, de
${comptes.premiereAnneeTransferts} à ${comptes.derniereAnneeTransferts} :
la fiche de la CNAF pour l'assurance vieillesse des parents au foyer et les
majorations pour enfants, celles de l'Agirc-Arrco et de l'Ircantec pour les
points des chômeurs que l'Unédic paie. C'est la source du dépliant « Ce que
d'autres caisses versent ».</p>
<p class="discret">Un rapport n'est lu que pour ses comptes arrêtés, et le
premier qui arrête une année l'emporte. Les rapports d'avant 2013 sont chiffrés
ou compressés d'une façon que le lecteur du dépôt n'ouvre pas : la série
commence là.</p>

<h3 class="intertitre">Les comptes de la protection sociale — DREES</h3>
<p>La dépense, risque par risque, depuis ${c.premiereAnnee}. Le risque
<strong>vieillesse-survie</strong> entier vaut
${g.pourcentage(depenses.partPib(derniere), false, 2)} du PIB en ${derniere},
${g.milliards(depenses.depense(derniere))}, et la <strong>répartition
obligatoire</strong> seule
${g.pourcentage(depenses.repartition(derniere) / depenses.pib.valeur(derniere), false, 2)},
${g.milliards(depenses.repartition(derniere))}.
C'est la source de la première carte jusqu'en ${solde.premiereAnnee - 1}, et
du détail des dépenses.</p>
<p class="discret">Moins de trois dixièmes de point, moins de
${enMilliards(comptes, 0.003, derniere)}, séparent cette répartition
obligatoire du périmètre du COR : c'est le meilleur recoupement dont ces deux
séries disposent, et un test du dépôt le tient.</p>

<h3 class="intertitre">Le modèle du dépôt</h3>
<p>Treize carrières types croisées avec ${c.generations.length} générations, de
${c.generations[0]} à ${c.generations[c.generations.length - 1]}, pesées par les effectifs réels
de l'INSEE et par les effectifs de retraités que la DREES publie caisse par
caisse. Il ne produit qu'un rapport de masses de pension, et aucun niveau de
dépense : depuis le 5 octobre 2026, la dépense du système actuel est partout
celle de la DREES pour le passé et celle du COR pour l'avenir.</p>
<p class="discret">Fiabilité : la dépense observée est
<strong>certifiée</strong>, recontrôlée contre l'API de la DREES à chaque
exécution ; le compte du COR est <strong>de niveau haut</strong>, consolidé par
lui depuis les rapports à la Commission des comptes de la Sécurité sociale ; et
tout ce qui passe par un rapport de masses est <strong>estimé</strong>, sans
pouvoir être autre chose — aucune institution ne publie ce qu'aurait coûté un
système qui n'a pas existé. Tout est détaillé sur la page
<a href="${g.lien("/methode", "sources")}" data-vers="sources">Méthode et sources</a>.</p>
`, "cout-sources");
}

function coutDetailLimites(contexte) {
  const c = contexte.cout();
  const solde = c.solde;
  const avenir = c.avenir;
  const comptes = contexte.comptes();
  const obs = solde.derniereAnneeObservee;
  const observe = solde.annee(obs);
  return g.depliant("À lire avant de citer ces chiffres", `
<p>Une page de chiffres vaut par ce qu'elle laisse de côté. Rien de ce qui
suit n'est certifié, et ne peut l'être : une projection est une hypothèse,
celle de l'INSEE pour la démographie, celle du COR pour la macroéconomie,
celle du modèle pour les pensions, jusqu'en ${avenir.derniereAnnee}, horizon des
projections de population, et pas un an de plus. Ce qui se règle est dit sous
son réglage : les pensions en cours à la bascule, la part de l'avance que la
succession couvre. Ce qui décrit un système est dans le dépliant de ce
système : ce que la recette suit, à qui la réversion est servie, ce que le
coefficient d'équilibre ferait. Restent ici les réserves que le lecteur ne
peut ni changer ni lire ailleurs.</p>
<ul class="serree">
  <li><strong>La projection est celle du COR</strong>, scénario de référence,
  avec ses hypothèses : démographie de l'INSEE, productivité, chômage. Ses
  ressources reculent en part de PIB parce que son taux de prélèvement baisse,
  de ${g.pourcentage(comptes.tauxPrelevement.valeur(obs), false, 1)} des
  revenus d'activité en ${obs} à
  ${g.pourcentage(comptes.tauxPrelevement.valeur(avenir.derniereAnnee), false, 1)}
  en ${avenir.derniereAnnee}, l'assiette tenant à peu près sa part de PIB :
  cette hypothèse est la sienne, et personne ne l'a mesurée. Des seize
  autres scénarios démographiques de l'INSEE, la page montre plus haut les six
  qui ne s'écartent du central que par une composante, sous « Si l'on vit plus
  ou moins longtemps » et « Naissances et migrations » ; les dix qui en
  croisent plusieurs n'y sont pas.</li>
  <li><strong>Les chiffres de la proposition sont la plus favorable de deux
  lectures.</strong> Le rapport de masses que la page prend au modèle porte
  l'écart de sa propre trajectoire à celle du COR, qui atteint
  ${g.pourcentage(avenir.annee(avenir.derniereAnnee).derive - 1, false, 0)} en
  ${avenir.derniereAnnee} : si cet écart tenait tout entier au système actuel,
  la dette de la proposition en ${c.dette.derniereAnnee} serait de
  ${g.pourcentage(c.detteDerive.horizon("notionnel_liberal"), false, 0)} du PIB
  et non de ${g.pourcentage(c.dette.horizon("notionnel_liberal"), false, 0)}. La
  vérité est entre les deux, que le dépliant des quatre systèmes donne côte à
  côte.</li>
  <li><strong>Les réserves d'aujourd'hui ne sont pas comptées.</strong> Le
  système de retraite détient des réserves financières que le COR chiffre à
  part ; un solde annuel négatif peut être couvert par elles pendant des
  années. La dette de la section « ce que le déficit accumule » part de zéro à
  ${solde.derniereAnneeObservee} : elle dit ce que les soldes à venir
  ajoutent, jamais ce que le système détient.</li>
  <li><strong>L'assiette est supposée insensible au taux.</strong> Un taux de
  cotisation plus bas déforme l'offre de travail et la structure des
  rémunérations ; aucune élasticité n'est posée ici, et le sens de l'effet
  joue plutôt en faveur du système 4. Au-delà de la dernière année où
  l'assiette est publiée, le taux de prélèvement suit le profil que le COR
  projette, et l'assiette en découle : les ressources projetées divisées par
  ce taux.</li>
  <li><strong>La grille échantillonne une génération sur cinq, et l'année du
  retour à l'équilibre se lit à quelques années près.</strong> Une cohorte qui
  part juste avant la bascule est représentée par une génération qui part
  juste après : les courbes de réforme s'écartent d'un ou deux dixièmes de
  point avant même la bascule, ${enMilliards(comptes, 0.001, obs)} à
  ${enMilliards(comptes, 0.002, obs)} en ${obs}, et un test borne l'effet à un
  demi-point, ${enMilliards(comptes, 0.005, obs)}. Le déficit actuel vaut
  ${g.pourcentage(Math.abs(observe.solde("actuel")), false, 2)} du PIB,
  ${enMilliards(comptes, Math.abs(observe.solde("actuel")), obs)}, c'est-à-dire
  l'ordre de grandeur de l'écart que ce pas introduit à lui seul autour de la
  bascule : l'année où une courbe repasse zéro en dépend.</li>
  <li><strong>Le modèle compte des générations, non des personnes.</strong> Il
  suppose que la même proportion de chaque génération perçoit une pension, et
  que la carrière type ne change pas : un recul de l'âge de départ, une
  carrière plus longue ou plus hachée déplaceraient la trajectoire. Ses
  effectifs sont ceux des caisses, où un polypensionné compte dans chacune des
  siennes, ce qui gonfle le poids des régimes dont les affiliés ont
  typiquement aussi une carrière au régime général. Et avant 1975 la
  reconstitution est mince : la répartition ne commence qu'en
  ${contexte.base.annee_debut_repartition} ; les générations antérieures à
  ${c.generations[0]} n'ont, dans ce modèle, aucune pension, plusieurs
  régimes n'existaient pas encore, et les premières années reposent sur deux
  ou trois générations et la moitié des cas types.</li>
</ul>
<p class="discret">Les limites du modèle dans son ensemble sont dans
<a href="${g.DEPOT}/blob/main/docs/limites.md">docs/limites.md</a>, et la
méthode sur la page <a href="${g.lien("/methode")}">Méthode</a>.</p>
`, "cout-limites");
}

/**
 * Les neuf règles que compare la page Méthode, dans l'ordre d'affichage :
 * libellé, mode, fenêtre de lissage. L'ordre n'est pas celui des valeurs — il
 * va de la règle demandée à celle que la théorie désigne, en passant par celle
 * que le droit applique.
 */
export const REGLES_COMPAREES = [
  ["Triple lock inversé, littéral", ModeIndexation.TRIPLE_LOCK_INVERSE, 1],
  ["Moyenne des trois taux", ModeIndexation.MOYENNE_TROIS_TAUX, 1],
  ["Triple lock inversé, tout en nominal",
    ModeIndexation.TRIPLE_LOCK_INVERSE_NOMINAL, 1],
  ["Indexation sur les prix", ModeIndexation.PRIX, 1],
  ["Médiane des trois taux", ModeIndexation.MEDIANE_TROIS_TAUX, 1],
  ["Revalorisation réellement pratiquée",
    ModeIndexation.REVALORISATION_PORTEE_AU_COMPTE, 1],
  ["Masse salariale (règle d'équilibre)", ModeIndexation.MASSE_SALARIALE, 1],
  ["PIB nominal", ModeIndexation.PIB_NOMINAL, 1],
  ["PIB nominal lissé sur 5 ans (Italie)", ModeIndexation.PIB_NOMINAL, 5],
];

/**
 * Bornes du cumul comparé. Une somme versée en 1940 est revalorisée à partir de
 * l'année SUIVANTE : les taux appliqués sont donc ceux de 1941 à 2025 inclus,
 * ce que l'intitulé de la colonne appelle « appliquée 1941-2025 ».
 */
export const ANNEE_VERSEMENT_COMPARE = 1940;
export const ANNEE_ARRIVEE_COMPAREE = 2025;

/**
 * La cotisation et les deux liquidations qui illustrent la loterie de cohorte.
 * 2020 est l'année du trou ; liquider un an plus tard rapportait alors moins.
 */
const ANNEE_COTISATION_LOTERIE = 1980;
const LIQUIDATIONS_LOTERIE = [2019, 2020];

/**
 * Ce que vaut une même cotisation selon l'année où l'on liquide.
 *
 * Quatre coefficients : la cotisation de 1980 portée à 2019 puis à 2020, sans
 * lissage puis lissée sur cinq ans. Deux passages du site les citent en toutes
 * lettres pour montrer qu'attendre un an pouvait faire perdre — autant qu'ils
 * les lisent au même endroit, et que cet endroit soit le modèle.
 */
function loterieDeCohorte(contexte) {
  const simulateur = contexte.simulateur();
  const valeurs = new Map();
  for (const lissage of [1, 5]) {
    const parametres = avec(simulateur.parametres, {
      mode_indexation: ModeIndexation.PIB_NOMINAL, lissage_indexation: lissage,
    });
    const indexation = new Indexation(simulateur.macro, parametres);
    for (const arrivee of LIQUIDATIONS_LOTERIE) {
      const coefficient = indexation.coefficient(ANNEE_COTISATION_LOTERIE, arrivee);
      valeurs.set(`${lissage}|${arrivee}`, `×${g.nombre(coefficient, 2)}`);
    }
  }
  return valeurs;
}

/**
 * Rendement cumulé de chaque règle comparée, sur 1941-2025.
 *
 * Ces neuf nombres étaient écrits à la main dans la page — les seuls du site à
 * ne pas sortir du modèle. Ils ne dépendent d'aucune carrière, ce qui les
 * rendait faciles à recopier, et l'un d'eux avait fini par mentir de trois
 * dixièmes de point.
 */
export function cumulsIndexation(contexte) {
  const simulateur = contexte.simulateur();
  const cumuls = new Map();
  for (const [libelle, mode, lissage] of REGLES_COMPAREES) {
    const parametres = avec(simulateur.parametres, {
      mode_indexation: mode, lissage_indexation: lissage,
    });
    cumuls.set(libelle, new Indexation(simulateur.macro, parametres)
      .coefficient(ANNEE_VERSEMENT_COMPARE, ANNEE_ARRIVEE_COMPAREE));
  }
  return cumuls;
}

/**
 * Les trois niveaux de salaire de la page Risque, sur une même carrière de
 * référence : un salarié du privé né en 1990, entré à 22 ans, qui part à 64.
 * Ce n'est pas un cas type de la page Coût — elle ne pèse dans aucun
 * agrégat —, c'est un EXEMPLE, et la page le dit. Qui veut le sien a le
 * simulateur.
 */
export const NIVEAUX_RISQUE = [
  ["Au SMIC", 0.55],
  ["Au salaire moyen", 1.0],
  ["À deux fois le salaire moyen", 2.0],
];

export const NAISSANCE_RISQUE = 1990;
export const DEBUT_RISQUE = 22;
export const LIQUIDATION_RISQUE = 64;
export const STATUT_RISQUE = "salarie_prive_non_cadre";

/**
 * La saisie de la carrière de référence, à un niveau de salaire : celle que
 * `scripts/construire_donnees.py` simule une fois, sous les réglages de
 * référence, pour le bilan figé du paquet.
 */
export function saisieRisque(niveau) {
  return {
    naissance: NAISSANCE_RISQUE,
    statut: STATUT_RISQUE,
    debut: DEBUT_RISQUE,
    liquidation: LIQUIDATION_RISQUE,
    salaire: niveau,
    unite_revenu: "moyen",
    demandee: true,
  };
}

/**
 * La carrière de référence de la page Risque, à un niveau de salaire : lue
 * dans le bilan figé. Elle était simulée quand il ne la portait pas, jusqu'au
 * 11 octobre 2026 ; le site redemande désormais tout paquet d'une autre
 * version que la sienne (`VERSION_PAQUET`), et un bilan qui ne la porte pas est
 * à refaire — la page le dit plutôt que de simuler.
 */
function risqueExemple(contexte, niveau) {
  const saisie = saisieRisque(niveau);
  const exemple = contexte.bilan().exemple(saisie);
  if (exemple === null) {
    throw new Error("le bilan figé ne porte pas cette carrière d'exemple : refaire le "
      + "paquet (python scripts/construire_donnees.py)");
  }
  return exemple;
}

/**
 * Ce que la répartition prélève, et ce qu'elle ne rendra pas.
 *
 * C'EST LE PREMIER ARGUMENT DE LA PROPOSITION, et le site ne le regardait pas :
 * il chiffrait ce que chaque système verse et ce qu'il coûte, jamais ce que le
 * système en place prend, ni à qui, ni ce qu'il ne tiendra pas. La page pose
 * les deux questions dans l'ordre où un électeur les pose — combien on me
 * prélève, et est-ce que je le reverrai — puis range sous des dépliants ce que
 * la recherche établit, référence par référence.
 *
 * ELLE S'ADRESSE À QUELQU'UN QUI N'A PAS FAIT D'ÉCONOMIE, comme la page Coût,
 * et obéit aux mêmes règles : une question par carte, sa réponse en deux
 * phrases, le tableau qui la montre ; les mots de spécialiste portent leur
 * définition ; tout le reste est replié.
 *
 * TROIS CHIFFRES VIENNENT DU MODÈLE plutôt que d'une source extérieure : ce
 * qu'un salarié verse chaque mois pour sa retraite, à trois niveaux de
 * salaire ; ce que ces cotisations financeraient au rendement qu'une
 * répartition peut servir sans changer son taux ; et le solde du système, lu
 * dans les comptes du COR comme sur la page Coût.
 *
 * LE RESTE EST CITÉ, ET LA PLUPART DU TEMPS CITÉ DU COR. C'est la règle de
 * construction de la section qui répond au « il n'y a pas de problème » : à
 * chaque fois qu'un chiffre du Conseil d'orientation des retraites suffit, il
 * est préféré à un travail académique, parce qu'on ne peut pas le récuser
 * comme partisan. La bibliographie entière est dans ``docs/risque_de_defaut.md``.
 *
 * CE QUE LA PAGE NE FAIT PAS : elle ne calcule aucune probabilité de défaut. La
 * recherche n'en connaît pas, et le dire vaut mieux que d'en inventer une.
 */
function risque(contexte) {
  const solde = contexte.bilan();
  const comptes = contexte.comptes();
  const obs = solde.derniereAnneeObservee;
  const observe = solde.annee(obs);
  const fin = solde.derniereAnnee;
  const horizon = solde.annee(fin);
  const partHorizon = -horizon.solde("actuel") / horizon.depense("actuel");
  const manque = -observe.soldeMeur("actuel");

  // -- ce qu'un salarié verse, à trois niveaux de salaire -------------------
  const exemples = NIVEAUX_RISQUE.map(
    ([libelle, niveau]) => [libelle, risqueExemple(contexte, niveau)],
  );
  const moyen = exemples[1][1];
  const ficheMoyen = moyen.fiche;
  const verseMensuel = ficheMoyen.retraiteTotale / MOIS_PAR_AN;

  // Ce que la promesse doit à quelqu'un d'autre : l'écart entre ce que le droit
  // promet à cet assuré et ce que ses propres cotisations financeraient au
  // rendement d'équilibre. C'est `notionnel_retroactif_employeur` — le
  // système 3 du site, le scénario 4 du modèle —, sous la règle par défaut, et
  // l'écart se lit dans les deux sens : une promesse plus élevée que son
  // financement est une promesse dont quelqu'un d'autre répond.
  const constants = moyen.coefficientEurosConstants;
  const promis = moyen.pensionActuel * constants / MOIS_PAR_AN;
  const finance = moyen.pensionFinancee * constants / MOIS_PAR_AN;
  const partPromise = 1.0 - finance / promis;

  const lignesSalaires = exemples.map(([libelle, exemple]) => {
    const fiche = exemple.fiche;
    return [
      libelle,
      g.euros(fiche.brut / MOIS_PAR_AN),
      g.euros(fiche.retraiteTotale / MOIS_PAR_AN),
      g.pourcentage(fiche.retraiteTotale / fiche.brut, false, 1),
      g.euros(fiche.net / MOIS_PAR_AN),
    ];
  });
  const tableauSalaires = g.tableau(
    ["Niveau de salaire", "Salaire brut", "Prélevé pour la retraite",
      "Part du brut", "Net touché"],
    lignesSalaires,
    ["", "nombre", "nombre", "nombre", "nombre"],
    // Du texte seul, comme toute légende de tableau : voir le tableau du solde.
    `Ce que la retraite prélève chaque mois sur un salarié du privé en `
    + `${ficheMoyen.annee}, part patronale comprise`,
    true,
  );

  const jalons = [obs, 2035, 2045, 2055, fin].filter((annee) => solde.annee(annee));
  const lignesSoldes = jalons.map((annee) => {
    const ligne = solde.annee(annee);
    const pib = pibDeConversion(comptes, annee);
    return [
      String(annee) + (ligne.projete ? "" : " (observé)"),
      partEtMilliards(ligne.depense("actuel"), ligne.depense("actuel") * pib),
      partEtMilliards(ligne.ressources, ligne.ressources * pib),
      g.pourcentage(-ligne.solde("actuel") / ligne.depense("actuel"), false, 1),
    ];
  });
  const tableauSoldes = g.tableau(
    ["Année", "Pensions versées", "Recettes", "Part non financée"],
    lignesSoldes,
    ["", "nombre", "nombre", "nombre"],
    "Ce que le système verse et ce qu'il encaisse, en part du PIB "
    + `et en milliards d'euros, de ${obs} à ${fin}`,
    true,
  );

  const reperes = g.fiche(
    "Prélevé chaque mois sur un salaire moyen",
    g.euros(verseMensuel),
    "cotisation salariale et patronale réunies",
  ) + g.fiche(
    "De votre pension promise, que vos cotisations ne paient pas",
    g.pourcentage(partPromise, false, 0),
    "à la charge de quelqu'un d'autre",
  ) + g.fiche(
    `Des pensions de ${fin}, sans recettes pour les payer`,
    g.pourcentage(partHorizon, false, 0),
  );

  const cartePrelevement = g.cle(
    "Combien la retraite vous prend-elle chaque mois ?",
    `<strong>${g.euros(verseMensuel)} sur un salaire moyen</strong>, en
comptant ce que verse l'employeur : le premier poste de votre fiche de paie,
avant l'impôt sur le revenu, avant la maladie. Sur une carrière entière, plus
de quatre cent mille euros.`,
    tableauSalaires,
    `Calcul du modèle pour un salarié du privé né en
${NAISSANCE_RISQUE}, entré à ${DEBUT_RISQUE} ans, aux taux de ${ficheMoyen.annee},
allègements généraux compris : d'où le taux plus faible au SMIC.
<a href="${g.lien("/simuler")}">Le calcul sur votre propre salaire</a> est à un
clic.`,
    "risque-prelevement",
  );

  const cartePromesse = g.cle(
    "Est-ce que vous le reverrez ?",
    `Pas en entier. Au rendement qu'une répartition peut servir sans
toucher à son taux, ces cotisations financent
<strong>${g.pourcentage(1 - partPromise, false, 0)}</strong> de la pension
promise. Le reste attend des cotisants qui ne sont pas nés, et il manque déjà
${milliards(manque, 1)} par an.`,
    tableauSoldes,
    `Sources : le modèle du site pour la part financée, les comptes du
Conseil d'orientation des retraites pour le solde, observés puis projetés dans
son scénario de référence ; les milliards projetés sont au PIB de
${comptes.pib.derniereAnnee}. Le détail année par année est sur la page
<a href="${g.lien("/cout")}">Coût</a> ; ce que les recettes paient de VOTRE
pension, à VOTRE date de départ, sur <a href="${g.lien("/simuler")}">le
simulateur</a>.`,
    "risque-promesse",
  );

  const detail = [
    risqueSalaire(contexte),
    risqueCroissance(comptes),
    risquePauvres(),
    risqueJeunes(),
    risqueEvince(comptes),
    risqueDejaEuLieu(comptes),
    risqueObjections(contexte),
    risqueAilleurs(),
    risqueDroit(),
    risqueSources(),
  ].join("");
  const plan = g.plan(cartePrelevement + cartePromesse + detail, "/risque");

  const tete = g.affiche(
    "Pourquoi changer",
    "Ce que la retraite vous prend, "
    + '<span class="cle-texte">et ce qu\'elle ne rendra pas.</span>',
    `${g.euros(verseMensuel)} par mois prélevés sur un salaire moyen, `
    + "pour une promesse que la loi révise à la baisse depuis trente ans.",
  );

  return `
${tete}

<div class="note resume"><strong>En clair.</strong> La retraite ne met rien de
côté : votre pension dépendra des cotisations de vos enfants, et ils seront
moins nombreux. Le système ne cessera pas de payer : il paiera moins, comme il
le fait depuis trente ans sans le dire, en augmentant les pensions moins vite
que les salaires.</div>

<div class="fiches reperes">${reperes}</div>

<p class="discret"><strong>Les deux ne s'additionnent pas</strong> :
${g.pourcentage(partPromise, false, 0)} regarde votre pension,
${g.pourcentage(partHorizon, false, 0)} tout le système.${g.bulle("Pourquoi ces deux parts diffèrent", `La première est une question de justice : ce que cet assuré
reçoit au-delà de ce que ses propres cotisations achèteraient. La seconde est
une question de solvabilité : ce que le système doit verser au-delà de ce
qu'il encaisse, une année donnée. La première est la plus grosse parce qu'elle
ne compte que les cotisations, quand la seconde compte tout ce que le système
encaisse, impôts affectés compris.`)}</p>

${plan}

${cartePrelevement}

${cartePromesse}

<div class="note"><strong>Ce que nous proposons d'en faire.</strong> Un
${g.terme("compte notionnel")} ne crée pas d'argent. Il inscrit chaque euro
versé sur un compte à votre nom, ramène le prélèvement de 28 % à 18 %, et
règle l'écart chaque année par un ${g.terme("coefficient d'équilibre")} que
tout le monde peut lire, au lieu d'une réforme qui tombe sur une génération.
<a href="${g.lien("/")}">La proposition</a> est chiffrée carrière par
carrière.</div>

${g.tranche(`<h2>Pour aller plus loin</h2>

${detail}`, true)}
`;
}

/**
 * L'incidence : la cotisation retraite est prise sur le salaire.
 *
 * C'est le résultat le moins connu du public et le mieux établi de la
 * littérature récente, et il tient à une distinction que le débat français
 * ignore : ce qui décide de qui paie n'est pas le partage légal, c'est la force
 * du lien entre la cotisation et le droit qu'elle ouvre. La retraite est la
 * cotisation la plus contributive du barème, donc celle qui est la plus
 * intégralement prise sur le salaire.
 */
function risqueSalaire(contexte) {
  const moyen = risqueExemple(contexte, 1.0);
  const fiche = moyen.fiche;
  const employeur = fiche.retraiteEmployeur / MOIS_PAR_AN;
  return g.depliant(
    "Ces cotisations sont votre salaire, y compris celles de l'employeur",
    `
<p>Sur la fiche de paie, la retraite se partage en deux lignes : celle que le
salarié voit retirée de son brut, et celle que l'employeur verse par-dessus,
${g.euros(employeur)} par mois au salaire moyen. La seconde passe pour un
cadeau ; la recherche montre que le salarié la paie, en salaire qu'il ne
touche pas.</p>

<p><strong>Le résultat est récent, français, et il est net.</strong> Antoine
Bozio, Thomas Breda, Julien Grenet et Arthur Guillouzouic
(<em>Review of Economic Studies</em>, 2026) ont comparé trois réformes
françaises qui ont déplacé des cotisations au-dessus du plafond de la sécurité
sociale, en suivant les salariés jusqu'à huit ans après. Quand la cotisation
ouvre un droit visible, elle est reportée sur le salaire à hauteur de
<strong>100 %</strong> : c'est le cas de la hausse des cotisations de retraite
complémentaire entre 2000 et 2005. Quand elle n'ouvre aucun droit individuel,
le report tombe à 21 % pour la famille et à 6 % pour la maladie, sans que ces
chiffres se distinguent de zéro. Leur méta-analyse de vingt et une estimations
internationales donne le même partage : <strong>103 % de report pour les
cotisations liées à un droit, 15 % pour les autres</strong>.</p>

<p>Le cas chilien avait montré la même chose en sens inverse. Jonathan Gruber
(<em>Journal of Labor Economics</em>, 1997) a suivi la chute du taux de
cotisation patronale de 30 % à 5 % après la réforme de 1981 : les salaires ont
absorbé la baisse presque exactement, et l'emploi n'a pas bougé. Sur
l'ensemble des cotisations, la méta-analyse d'Ángel Melguizo et José Manuel
González-Páramo (<em>SERIEs</em>, 2013), qui porte sur cinquante-deux travaux,
conclut que le salarié en supporte environ deux tiers à long terme en Europe
continentale.</p>

<p><strong>La conséquence est celle que personne ne dit.</strong> Augmenter les
cotisations retraite d'un point ne coûte pas un point aux entreprises : cela
coûte un point de salaire, avec un délai de quelques années. Chaque fois
qu'on relève le taux pour tenir la promesse, le salaire net des générations
suivantes en paie le prix.</p>

<p class="discret">Réserve de méthode, qu'il faut connaître pour discuter le
chiffre : cette littérature mesure le report d'une <em>variation</em> de taux,
plutôt que la part du niveau actuel supportée par le salarié. Le passage de l'un à
l'autre est une inférence.</p>`,
    "risque-salaire",
  );
}

/**
 * Ce que le financement de la répartition coûte à la croissance.
 *
 * L'argument n'a pas besoin d'un travail contesté : le COR le porte lui-même,
 * sur trois modèles indépendants, et il nomme les dépenses que l'effet
 * récessif met en difficulté. Le reste de la section suit l'ordre de la
 * solidité des résultats, du plus établi au plus discuté, et le dit.
 *
 * Les points de PIB cités sont dits aussi en milliards, au PIB de la dernière
 * année publiée : `pointsEnMilliards`.
 */
function risqueCroissance(comptes) {
  return g.depliant(
    "Ce que le financement coûte à la croissance, selon le COR lui-même",
    `
<p>Le Conseil d'orientation des retraites a fait chiffrer par trois équipes
indépendantes, la direction générale du Trésor, l'OFCE et une équipe de
l'École d'économie de Paris, l'effet macroéconomique des quatre façons de
rétablir l'équilibre. Son rapport de juin 2026 écrit :</p>

<blockquote><p>« Quel que soit le modèle retenu, trois des quatre leviers
étudiés – baisse relative des pensions, hausse des cotisations salariales et
hausse des cotisations employeurs – présentent un caractère récessif. »</p></blockquote>

<p>Et il dit à qui la facture est transmise :</p>

<blockquote><p>« Les trois premiers leviers ont toutefois un impact récessif,
qui pèse sur les recettes publiques et dégrade le solde hors retraites : ils
renforcent les difficultés à financer les dépenses publiques autres que les
retraites, à l'instar de l'école, la santé ou la sécurité. »</p></blockquote>

<p><strong>Financer la promesse par les cotisations réduit donc l'activité, et
réduit l'argent disponible pour l'école et l'hôpital.</strong> Le COR ajoute
que les ajustements devront en pratique être plus forts que ses propres
calculs ne le laissent croire, pour tenir compte de ce caractère récessif
« qui conduit à abaisser le PIB par habitant ».</p>

<h3>D'où l'on part</h3>
<p>La France prélève déjà sur le travail plus que presque personne. Dans
<em>Taxing Wages 2026</em>, l'OCDE mesure le coin socio-fiscal d'un célibataire
au salaire moyen à <strong>47,2 %</strong> du ${g.terme("coût du travail")} en
2025, contre <strong>35,1 %</strong> en moyenne dans l'OCDE : douze points
d'écart, et le troisième rang sur trente-huit pays. Pour un couple avec un
seul salaire et deux enfants, la France est deuxième, à 39,1 % contre 26,2 %.
La particularité française tient à la part patronale, dont le premier poste
est la retraite : 27,98 points de salaire brut en 2026 sur la première
tranche, cotisations salariale et patronale réunies.</p>

<h3>Ce que le système fait travailler moins</h3>
<p>C'est le résultat le plus solide de toute cette littérature, parce qu'il
repose sur des réformes traitées comme des expériences. Jonathan Gruber et
David Wise, dans l'enquête de référence du Bureau national de la recherche
économique américain (1999), ont mesuré ce qu'un assuré perd à travailler une
année de plus. <strong>En France, cette taxation implicite atteignait 80 % de
l'année travaillée</strong>, l'une des plus élevées des onze pays étudiés, et
les hommes de 55 à 65 ans y laissaient inemployés <strong>60 % de leur
capacité productive</strong>, contre 37 % aux États-Unis et 48 % en Allemagne.</p>
<p>Les réformes françaises l'ont vérifié dans l'autre sens, et elles montrent
aussi la limite de l'exercice. Antoine Bozio (INSEE, 2011) mesure que la
réforme de 1993 a reporté le départ de neuf mois par année de durée exigée
chez les hommes. Yves Dubois et Malik Koubi (INSEE, 2016) trouvent, pour la
réforme de 2010, un taux d'activité à 60 ans en hausse de vingt-quatre points
chez les hommes, <strong>mais un taux de chômage en hausse de sept
points</strong> : entre un tiers et la moitié de ce que la retraite ne verse
plus part ailleurs, en chômage ou en invalidité. Simon Rabaté et Julie Rochut
(2020) concluent de même.</p>

<h3>Ce que le système n'épargne pas</h3>
<p>Un régime qui ne met rien de côté ne finance aucun investissement, et il
décourage ceux qui voudraient le faire à sa place. L'ordre de grandeur admis
est qu'<strong>un euro de droits à retraite se substitue à vingt à cinquante
centimes d'épargne privée</strong> : c'est la fourchette du Congressional
Budget Office américain (1998), retrouvée par Rob Alessie, Viola Angelini et
Peter van Santen sur données européennes (2013) et par Marta Lachowska et
Michał Myck sur la réforme polonaise (2018). Orazio Attanasio et Susann
Rohwedder (2003) ajoutent une précision qui vise directement un régime
contributif : c'est la partie proportionnelle au salaire qui évince l'épargne,
le socle forfaitaire ne l'évince pas.</p>
<p>Le résultat le plus net est ailleurs. David Bloom et ses coauteurs (2007)
montrent que l'allongement de la vie pousse partout les ménages à épargner
davantage, <strong>sauf dans les pays dotés d'une répartition généreuse, où
cet effet disparaît</strong>.</p>
<p class="discret">Deux bornes d'honnêteté. Martin Feldstein chiffrait en 1996
la perte à un point de PIB par an à perpétuité,
${pointsEnMilliards(comptes, 1.0)} par an au PIB de
${comptes.pib.derniereAnnee}, soit un cinquième des cotisations ; son travail
fondateur de 1974 portait une erreur de programmation révélée par Dean Leimer
et Selig Lesnoy en 1982, et son estimation est restée discutée depuis.
Hans-Werner Sinn (2000) objecte qu'en valeur actuelle rien ne se gagne à une
transition, puisqu'il faut de toute façon payer les retraités en place. Notre
argument ne repose sur aucun des deux.</p>

<h3>Ce qu'un compte notionnel y change</h3>
<p>Feldstein et Jeffrey Liebman l'ont chiffré (2002) : rendre le lien visible
entre ce qu'on verse et ce qu'on touchera <strong>divise par trois le taux de
prélèvement ressenti comme une taxe</strong>, et il resterait à 71 % même si le
rendement du système était nul. Un compte notionnel ne crée pas d'épargne, et
les auteurs le disent ; il supprime la part du prélèvement que personne ne
compte aujourd'hui comme un droit.</p>`,
    "risque-croissance",
  );
}
/** Qui paie le plus, rapporté à ce qu'il en retire. */
function risquePauvres() {
  return g.depliant(
    "Les plus pauvres y perdent le plus",
    `
<p><strong>Ils meurent plus tôt, et touchent donc moins longtemps.</strong>
L'INSEE mesure, sur la période 2020-2024, un écart d'espérance de vie de
<strong>13,0 ans entre les 5 % d'hommes les plus aisés et les 5 % les plus
modestes</strong>, et de 8,7 ans chez les femmes. L'écart s'est creusé depuis
2012-2016, l'espérance de vie des 25 % les plus modestes stagnant ou reculant.
Autour de mille euros de niveau de vie, cent euros de plus par mois valent
neuf mois d'espérance de vie chez les hommes.</p>

<p>Un régime qui ouvre les droits au même âge pour tous transforme cet écart en
transfert. Yves Dubois et Anthony Marino (INSEE, 2015) l'ont mesuré sur le
rendement des cotisations : chez les hommes, le rendement passe de 1,53 % pour
ceux qui ont fini leurs études le plus tôt à 0,98 % pour les plus diplômés. En
neutralisant la mortalité différentielle, l'écart se creuserait jusqu'à 0,65 %.
<strong>La mort prématurée des uns rend donc au sommet de la distribution
environ un tiers de ce que les règles lui reprennent.</strong></p>

<p><strong>Ils paient aussi le chômage.</strong> Le coût du travail le plus
élevé de l'OCDE se paie d'abord sur les emplois les moins qualifiés. En 2024,
le taux de chômage français atteint 13,8 % chez ceux qui ont au plus le
brevet, contre 5,0 % chez les diplômés du supérieur. L'État en a tiré la
conséquence sans jamais le dire ainsi : il consacre <strong>75 milliards
d'euros par an</strong>, 2,7 points de PIB, à effacer ces cotisations sur les
bas salaires, et le rapport d'Antoine Bozio et Étienne Wasmer au Premier
ministre (2024) estime que leur suppression détruirait
<strong>980 000 emplois</strong>.</p>

<p><strong>Et la pauvreté n'est plus là où on la cherche.</strong> En 2023,
10,5 % des retraités vivent sous le seuil de pauvreté, contre 15,4 % de
l'ensemble de la population et <strong>21,9 % des moins de dix-huit ans</strong>.
Le filet de sécurité le dit mieux que tout : l'allocation de solidarité aux
personnes âgées atteint 77 % du seuil de pauvreté, le revenu de solidarité
active 42 %.</p>`,
    "risque-pauvres",
  );
}

/** Ce que les jeunes versent, et ce qu'ils récupèrent. */
function risqueJeunes() {
  return g.depliant(
    "Les jeunes cotisent plus pour recevoir moins",
    `
<p><strong>Le taux monte, le rendement descend.</strong> Yves Dubois et
Anthony Marino (INSEE, <em>Économie et Statistique</em>, 2015) ont calculé ce
que chaque génération retire de ses cotisations. Le rendement interne vaut
environ <strong>2,5 % pour la génération 1950</strong>, puis tombe à
<strong>1,75 % à partir de la génération 1970</strong> et s'y stabilise. Sur
la même période, le taux de prélèvement supporté passe de 24 % pour la
génération 1950 à 28 % pour la génération 1985. La seule réforme de 1993
retire 0,4 point de rendement aux générations 1950 à 1985.</p>

<p>Le COR poursuit le calcul sur une carrière type de salarié du privé : le
rendement de la <strong>génération 2000 serait de 0,8 %</strong> par an, et de
0,5 % si les gains d'espérance de vie sont plus faibles que prévu. Un placement
sans risque fait mieux : sur cent vingt-six ans, les obligations d'État
américaines ont rendu 1,6 % par an en termes réels, les actions 6,6 %
(Dimson, Marsh et Staunton, 2026). Les deux grandeurs ne se mesurent pas de la
même façon, et la comparaison ne vaut que par son ordre de grandeur : un
facteur deux à huit.</p>

<p><strong>Ce qu'ils touchent recule aussi.</strong> Le COR projette la pension
moyenne rapportée au revenu d'activité moyen de <strong>54,6 % en 2025 à
45,3 % en 2070</strong>, et le niveau de vie relatif des retraités de 100,2 %
en 2023 à 90,3 % en 2070. Les pensions progresseraient de 0,2 % par an en
euros constants quand les salaires progresseraient de 0,7 %.</p>

<p><strong>Et le patrimoine, lui, ne bouge pas.</strong> Début 2021, un ménage
dont la personne de référence a moins de trente ans détient un patrimoine
médian de 20 400 €, contre 232 800 € entre soixante et soixante-neuf ans. Les
ménages retraités sont 38,4 % des ménages et détiennent 40 % du patrimoine
brut. L'âge moyen auquel on hérite est passé de trente ans au début du siècle
dernier à environ <strong>cinquante ans</strong> aujourd'hui, pendant que le
flux successoral annuel passait de moins de 5 % à plus de 15 % du revenu
national (Conseil d'analyse économique, 2021).</p>

<p class="discret">Deux réserves, parce qu'elles seront opposées. Hippolyte
d'Albis et Ikpidi Badji (INSEE, 2017) montrent que, sur les cohortes nées entre
1901 et 1979, aucune génération n'a vécu moins bien que celles qui l'ont
précédée ; leurs données s'arrêtent en 2011. Et les comptes de transferts
nationaux montrent que la part publique du financement de la consommation des
plus de soixante ans a reculé depuis 1979. Le problème est dans la pente, non
dans un pillage.</p>`,
    "risque-jeunes",
  );
}

/**
 * Le premier poste de la dépense publique, et ce qui recule à côté. Les parts
 * de PIB citées sont dites aussi en milliards, au PIB de la dernière année
 * publiée : c'est ce qui rend comparables deux années que trente ans séparent,
 * et un pays qui n'est pas le nôtre.
 */
function risqueEvince(comptes) {
  const anneePib = comptes.pib.derniereAnnee;
  return g.depliant(
    "Le premier poste du budget, et ce qui recule à côté",
    `
<p>En 2025, la retraite a coûté <strong>422 milliards d'euros, 14,1 % du PIB
et 24,3 % de l'ensemble des dépenses publiques</strong>. Le COR écrit que
l'évolution de cette dépense « explique à elle seule une grande partie de la
progression des dépenses publiques depuis une vingtaine d'années ». Rapportée
au PIB, la France y consacre le deuxième montant de l'OCDE, derrière l'Italie,
et quatre points de PIB de plus que l'Allemagne, ${pointsEnMilliards(comptes, 4.0)}
par an au PIB de ${anneePib}.</p>

<p>Pendant que ce poste montait, d'autres reculaient. La dépense d'éducation
est passée de <strong>7,8 % du PIB en 1995 à 6,7 % en 2023</strong> : au PIB de
${anneePib}, ${pointsEnMilliards(comptes, 7.8)} puis
${pointsEnMilliards(comptes, 6.7)}, ${pointsEnMilliards(comptes, 1.1)} de
moins chaque année. La France
dépense aujourd'hui 13 % de moins que la moyenne de l'OCDE par élève du
primaire, tout en dépensant 24 % de plus par lycéen. Ses résultats en
mathématiques à l'enquête PISA de 2022 comptent parmi les plus bas jamais
mesurés, et la baisse récente y est qualifiée de sans précédent. L'effort de
recherche plafonne à 2,18 % du PIB, ${pointsEnMilliards(comptes, 2.18)} au PIB
de ${anneePib}, pour un objectif de 3 %, ${pointsEnMilliards(comptes, 3.0)}, et
une Allemagne à 3,1 %.</p>

<p class="discret">Ce rapprochement décrit un arbitrage, il ne démontre pas un
mécanisme : aucun travail n'établit que la dépense de retraite cause le recul
de la dépense d'éducation, et nous ne l'affirmons pas. Ce qui est établi, et
que le COR écrit lui-même, c'est que les hausses de cotisations et les baisses
de pensions « renforcent les difficultés à financer les dépenses publiques
autres que les retraites, à l'instar de l'école, la santé ou la sécurité ».</p>`,
    "risque-evince",
  );
}

/**
 * Le défaut silencieux : ce que les réformes ont déjà retiré. Les points de PIB
 * que l'INSEE chiffre sont dits aussi en milliards : au PIB de 2018 pour 2018,
 * au PIB de la dernière année publiée pour 2070.
 */
function risqueDejaEuLieu(comptes) {
  return g.depliant(
    "La promesse a déjà été rompue : 1993, 2003, 2010, 2014, 2023",
    `
<p>La France n'a jamais baissé une pension en euros courants. Elle a fait
autre chose, à cinq reprises. En 1993, le régime général passe des dix aux
vingt-cinq meilleures années et revalorise les salaires portés au compte sur
les prix plutôt que sur les salaires. En 2003, la durée requise s'allonge avec
l'espérance de vie. En 2010, l'âge légal passe de 60 à 62 ans. En 2014, la
durée monte à 43 ans. En 2023, l'âge passe à 64 ans, avant d'être suspendu fin
2025 pour trois générations.</p>

<p><strong>Ce que ces réformes ont retiré se mesure.</strong> L'INSEE a
calculé que sans elles, les dépenses de retraite seraient supérieures de
3,7 points de PIB en 2018, ${pointsEnMilliards(comptes, 3.7, 2018)}, et de
<strong>6,3 points en 2070</strong>, ${pointsEnMilliards(comptes, 6.3, 2070)}
au PIB de ${comptes.pib.derniereAnnee}, dont 2,6 pour la seule revalorisation
sur les prix, ${pointsEnMilliards(comptes, 2.6, 2070)}. Sur les pensions déjà versées, la
Caisse nationale d'assurance vieillesse a mesuré l'effet de la réforme de
1993 : six retraités sur dix touchés, 6 % de moins en moyenne, et jusqu'à 20 %
sur vingt-cinq ans de retraite. Patrick Aubert et Simon Rabaté (2014) ont
chiffré l'autre bout : sans les réformes de 2003, 2010 et 2014, les trois
quarts des gains d'espérance de vie seraient allés à la retraite ; il en reste
un tiers.</p>

<p><strong>Les pensions déjà servies ont été touchées aussi.</strong> De 2014
à 2017, l'Agirc et l'Arrco, qui versent près d'un tiers de la retraite d'un
salarié du privé, n'ont pas revalorisé leur point une seule fois ; l'accord de
2015 a fixé pour trois ans une revalorisation inférieure d'un point à
l'inflation, et les générations nées à partir de 1957 reçoivent 10 % de moins
pendant trois ans si elles partent dès le taux plein. Personne n'a parlé de
rupture de promesse : la mesure était négociée, et elle est passée.</p>`,
    "risque-deja",
  );
}

/** Ce qui arrive aux pays qui attendent trop. */
function risqueAilleurs() {
  return g.depliant(
    "Ce qui arrive quand on attend trop longtemps",
    `
<p><strong>Un régime public ne cesse pas de payer, sauf si l'État s'effondre.</strong>
Le seul cas documenté est russe : entre 1996 et 1998, quatorze millions de
pensionnés sur trente-neuf n'ont rien reçu pendant des mois, l'État ne
recouvrant plus les cotisations. Robert Jensen et Kaspar Richter
(<em>Journal of Public Economics</em>, 2004) en ont mesuré les conséquences sur
les enquêtes de ménages : un dixième de nourriture en moins, des soins
abandonnés, et pour les hommes des ménages touchés une probabilité de décès
accrue de cinq points en deux ans.</p>

<p><strong>Ce qui arrive, ailleurs, c'est la coupe.</strong> La Grèce a réduit
ses pensions dix fois entre 2010 et 2013, pour un cumul allant de 14 % sur les
petites pensions à près de 50 % sur les grandes. Platon Tinios (2016) en tire
la leçon : couper des pensions déjà servies « a fait sauter le plancher de la
promesse ». Aux États-Unis, la réserve de la Social Security s'épuise en 2033,
et les cotisations ne couvriront alors que 77 % des pensions dues. La Suède,
qui règle son régime par une formule automatique, a baissé ses pensions de
3,0 %, 4,3 % et 2,7 % en 2010, 2011 et 2014.</p>

<p>Le point commun de ces épisodes est le calendrier : aucun pays n'a ajusté
tant qu'il pouvait attendre, et l'ajustement a été d'autant plus brutal qu'il
avait été différé. Les pays qui avaient inscrit la règle d'ajustement dans la
loi avant la crise ont baissé de quelques pour cent ; ceux qui ont attendu la
tutelle de leurs créanciers, de moitié.</p>`,
    "risque-ailleurs",
  );
}

/** Ce que le droit garantit, et ce qu'il ne garantit pas. */
function risqueDroit() {
  return g.depliant(
    "Ce que la loi ne vous garantit pas",
    `
<p>Un relevé de carrière ressemble à un contrat. Il n'en est pas un. Une
pension de répartition est une règle de calcul votée, que le Parlement peut
changer, et les trimestres inscrits n'engagent personne sur le montant qu'ils
vaudront. La Cour suprême des États-Unis l'a jugé dès 1960 dans l'affaire
<em>Flemming v. Nestor</em> : le bénéficiaire n'a pas de droit de propriété sur
sa prestation future. Aucune juridiction française n'a jamais reconnu un tel
droit non plus.</p>

<p>La recherche a donc renoncé à parler de défaut, et travaille avec une
échelle. John McHale (1999) l'a posée en comparant les pays du G7 : tout en
haut le non-paiement, puis la baisse en euros courants d'une pension déjà
servie, puis le gel, puis le recul de l'âge et le recalcul des droits en cours
d'acquisition. Son résultat tient toujours : les réformes réduisent surtout ce
que toucheront les actifs, et protègent ceux qui sont déjà partis.</p>

<p>La Banque mondiale (Holzmann, Palacios et Zviniene, 2004) a cherché les cas
de défaut complet sur des engagements de retraite et n'en a trouvé
« que peu, même dans des situations extrêmes ». Le défaut partiel, lui, est la
règle : le Royaume-Uni, le Japon, l'Allemagne, les États-Unis, la France et
l'Italie ont tous révisé à la baisse ce qu'ils serviront aux générations
suivantes. Les auteurs concluent qu'il est peut-être plus facile de faire
défaut sur une promesse de retraite que sur une obligation, « mais ni l'un ni
l'autre n'est sans coût ».</p>`,
    "risque-droit",
  );
}
/**
 * Le cœur de la page : ce qu'on répond au « il n'y a pas de problème ».
 *
 * Chaque objection est citée dans les termes de ceux qui la portent, et la
 * réponse est tirée du COR partout où c'est possible : une source qu'on ne
 * peut pas récuser comme partisane, et qui se trouve dire, chiffres à l'appui,
 * l'inverse de ce qu'on lui fait porter.
 */
function risqueObjections(contexte) {
  const solde = contexte.bilan();
  const fin = solde.derniereAnnee;
  // Les points de PIB que le COR publie, dits aussi en milliards au PIB de la
  // dernière année publiée. Les « 2,4 » qui reviennent trois fois sont le solde
  // de l'horizon que le site lit dans le même compte : ses milliards sont ceux
  // de la page Coût, au lieu d'un arrondi d'arrondi.
  const comptes = contexte.comptes();
  const anneePib = comptes.pib.derniereAnnee;
  const md = (points) => pointsEnMilliards(comptes, points);
  const manqueFin = enMilliards(comptes, -solde.annee(fin).solde("actuel"), fin);
  return g.depliant(
    "« Il n'y a pas de problème » : huit objections, huit réponses",
    `
<h3>« Le déficit est faible : un demi-point de PIB »</h3>
<p>Vrai jusqu'en 2030, faux ensuite. Le COR projette −0,2 point de PIB en 2030,
<strong>−0,9 en 2045 et −2,4 en ${fin}</strong> : au PIB de ${anneePib}, un
besoin de ${md(0.2)} par an, puis de ${md(0.9)}, puis de ${manqueFin}.
L'argument tire sa force d'un horizon qui s'arrête là où la courbe part.
Henri Sterdyniak, qui le porte, écrit d'ailleurs dans la même note que la
stabilité des dépenses « ne proviendrait que de l'hypothèse d'une nette baisse
à l'avenir du rapport retraite/salaire », et nomme la chose : « l'acceptation
de la paupérisation progressive des retraités ».</p>

<h3>« Le déficit vient du désengagement de l'État, pas du système »</h3>
<p>Le COR a calculé le solde sous la convention qui annule exactement ce
désengagement, en figeant la contribution de l'État en part de PIB. Le besoin
de financement reste de <strong>1,5 point de PIB</strong> en 2070, ${md(1.5)} au
PIB de ${anneePib}. Le retrait de l'État explique 0,9 point sur 2,4, ${md(0.9)}
sur ${manqueFin}. Il est une partie du problème, il n'est pas le problème.</p>

<h3>« La part des retraites dans le PIB est stable »</h3>
<p>Elle l'est, et le COR dit pourquoi dans la phrase qui suit : cette stabilité
est « freinée par la baisse de la pension moyenne relative au revenu d'activité
moyen qui passerait de <strong>54,6 % en 2025 à 45,3 % en 2070</strong> ».
Présenter cette stabilité comme une preuve de bonne santé revient à prendre
l'ajustement pour la preuve qu'il n'y a rien à ajuster.</p>

<h3>« Il suffit d'un point de cotisation »</h3>
<p>Les propositions chiffrées demandent trois points et demi, environ vingt-cinq
milliards par an. Le coin socio-fiscal français est déjà le troisième de
l'OCDE, douze points au-dessus de la moyenne. Et le COR a fait mesurer l'effet
par trois équipes : une hausse de cotisations est récessive, elle dégrade les
recettes publiques et « renforce les difficultés à financer les dépenses
publiques autres que les retraites ».</p>

<h3>« Le problème, c'est le chômage »</h3>
<p>Le COR a chiffré la variante. Un chômage ramené à 5 % améliorerait le solde
de 2070 de <strong>0,2 point sur les 2,4 qui manquent</strong>, soit un
douzième : ${md(0.2)} sur ${manqueFin} au PIB de ${anneePib}. La France n'est pas
passée sous 7 % depuis 1982. Une productivité haute laisserait encore
1,7 point de déficit, ${md(1.7)}, et le COR conclut que « le
système de retraite demeurerait durablement en besoin de financement dans
l'ensemble des scénarios considérés ».</p>

<h3>« Les retraités sont pauvres »</h3>
<p>Leur niveau de vie vaut 100,2 % de celui de l'ensemble de la population en
2023, et 106,5 % en comptant le logement dont ils sont propriétaires. Leur
taux de pauvreté est de 10,5 %, contre 15,4 % pour l'ensemble et 21,9 % pour
les moins de dix-huit ans. La France a l'un des trois taux de pauvreté des
plus de soixante-cinq ans les plus bas de l'OCDE. Un retraité sur dix vit
pourtant sous le seuil, et cela justifie un minimum, pas le refus de tout
ajustement.</p>

<h3>« La capitalisation, c'est le casino »</h3>
<p>La répartition a son rendement, et le COR le calcule : <strong>0,8 % par
an</strong> pour une carrière type de la génération 2000. Un placement sans
risque a fait mieux sur cent vingt-six ans. La question n'est pas le risque
contre la sécurité, elle est de savoir quel risque on porte : celui d'un
marché, ou celui de la démographie et d'un vote.</p>

<h3>« Les réformes passées ont réglé le problème »</h3>
<p>La réforme de 2023 devait rapporter 17,7 milliards en 2030 et équilibrer le
système. Elle a été suspendue moins de trois ans après son adoption, pour un
coût de 1,8 milliard par an jusqu'en 2032, et le système est projeté en
déficit sur tout l'horizon. C'est l'argument qui résiste le moins : la
trajectoire le dément toute seule.</p>`,
    "risque-objections",
  );
}

/** Les références citées, telles qu'elles ont été lues. */
function risqueSources() {
  return g.depliant(
    "Sources",
    `
<p>Chaque chiffre de cette page vient d'un texte lu, cité avec son année. La
bibliographie complète, avec ce qui a été lu dans le texte et ce qui n'a pu
l'être qu'en résumé, est dans
<a href="${g.DEPOT}/blob/main/docs/risque_de_defaut.md">le dépôt</a>. Les
principales :</p>
<ul class="serree">
  <li><strong>Conseil d'orientation des retraites</strong>, rapport annuel de
  juin 2026 : le solde, la pension relative, le niveau de vie, la sensibilité
  au chômage et à la productivité, le rendement par génération, l'effet
  macroéconomique des leviers, et la convention comptable.</li>
  <li>Bozio, A., Breda, T., Grenet, J. et Guillouzouic, A. (2026),
  <em>Review of Economic Studies</em> 93(3) ; Gruber, J. (1997),
  <em>Journal of Labor Economics</em> 15(3) ; Melguizo, Á. et
  González-Páramo, J. M. (2013), <em>SERIEs</em> 4(3) — l'incidence des
  cotisations.</li>
  <li>OCDE, <em>Taxing Wages 2026</em> ; Bozio, A. et Wasmer, É. (2024),
  rapport au Premier ministre sur les exonérations de cotisations.</li>
  <li>Dubois, Y. et Marino, A. (2015), <em>Économie et Statistique</em>
  481-482 ; Aubert, P. et Bachelet, M. (2012), INSEE ; Aubert, P. et
  Rabaté, S. (2014), <em>Économie et Statistique</em> 474.</li>
  <li>INSEE, <em>Insee Première</em> 2085 sur l'espérance de vie par niveau de
  vie, 2063 sur la pauvreté, Focus 287 sur le patrimoine ; Conseil d'analyse
  économique, note 69, <em>Repenser l'héritage</em> (2021).</li>
  <li>Chabaud, M. et Rubin, J. (2025), INSEE, sur ce que les règles
  d'indexation ont retiré ; Bridenne, I. et Brossard, C. (2008),
  <em>Retraite et société</em>, sur la réforme de 1993.</li>
  <li>DEPP, compte de l'éducation 2024 ; OCDE, <em>Regards sur l'éducation
  2025</em> et <em>PISA 2022</em>.</li>
  <li>Jensen, R. et Richter, K. (2004), <em>Journal of Public Economics</em>
  88 ; Tinios, P. (2016), LSE Hellenic Observatory ; McHale, J. (1999),
  NBER 7031 ; Holzmann, R., Palacios, R. et Zviniene, A. (2004), Banque
  mondiale ; <em>Flemming v. Nestor</em>, 363 U.S. 603 (1960).</li>
  <li>Feldstein, M. (1974, 1996) et sa réfutation par Leimer, D. et
  Lesnoy, S. (1982), <em>Journal of Political Economy</em> — l'effet sur
  l'épargne, cité comme un ordre de grandeur discuté.</li>
  <li>Dimson, E., Marsh, P. et Staunton, M. (2026),
  <em>Global Investment Returns Yearbook</em> ; d'Albis, H. et Badji, I.
  (2017), <em>Économie et Statistique</em> 491-492, cité contre notre propre
  thèse.</li>
</ul>`,
    "risque-sources",
  );
}

/**
 * Comment une pension est calculée, et ce qui décide du résultat.
 *
 * C'est la page la plus technique du site, et c'est celle qui avait le plus
 * besoin d'un ordre de lecture. Elle alignait huit sections de même poids, et
 * rien n'y disait laquelle compte.
 *
 * Une seule compte, et la page le dit maintenant en tête : LA RÈGLE
 * D'INDEXATION DOMINE TOUT LE RESTE. C'est elle qui explique l'essentiel de
 * l'écart affiché par les scénarios rétroactifs, et non le passage aux comptes
 * notionnels. Elle est donc seule visible ; le reste est replié.
 */
function methode(contexte) {
  const cumuls = cumulsIndexation(contexte);
  const prix = cumuls.get("Indexation sur les prix");
  const lignesIndexation = REGLES_COMPAREES.map(([libelle]) => {
    const valeur = cumuls.get(libelle);
    let conserve = g.pourcentage(valeur / prix, false, 1);
    if (libelle === REGLES_COMPAREES[0][0]) {
      // La règle demandée est celle que la page vient d'annoncer : c'est son
      // chiffre qu'on vient lire, et il est mis en valeur.
      conserve = `<strong>${conserve}</strong>`;
    }
    // Le cumul des prix n'a pas sa colonne : il était le même sur les neuf
    // lignes, et la ligne « Indexation sur les prix » le donne, à 100 %.
    return [libelle, `×${g.nombre(valeur, 1)}`, conserve];
  });
  const conserveLitteral = g.pourcentage(
    cumuls.get(REGLES_COMPAREES[0][0]) / prix, false, 1);
  const revalPratiquee = cumuls.get("Revalorisation réellement pratiquée");
  const masseSalariale = cumuls.get("Masse salariale (règle d'équilibre)");
  const loterie = loterieDeCohorte(contexte);

  const calcul = g.points([
    ["1. On inscrit",
      "Chaque cotisation retraite réellement versée, au premier euro et sans "
      + "plafond."],
    ["2. On revalorise",
      "Chaque année, le compte grossit au rythme des salaires du pays."],
    ["3. On divise",
      "Au départ, le compte est divisé par les années qu'il reste à vivre, en "
      + "moyenne, aux gens de votre génération. C'est votre pension."],
  ]);

  const tableauIndexation = g.tableau(
    ["Règle appliquée 1941-2025", "Comptes", "Pouvoir d'achat conservé"],
    lignesIndexation,
    ["", "nombre", "nombre"],
    "Ce que chaque règle d'indexation aurait conservé du pouvoir "
    + "d'achat, 1941-2025",
    true,
  );

  // L'année de la cotisation est celle du cumul du tableau : une somme versée
  // en 1940, revalorisée de 1941 à 2025. La phrase disait « 1950 ».
  const carte = g.cle(
    "Qu'est-ce qui décide du résultat ?",
    `La règle de revalorisation, et de très loin. Selon celle qu'on
retient, une cotisation de ${ANNEE_VERSEMENT_COMPARE} conserve ${conserveLitteral} de sa valeur, ou
onze fois plus. <strong>C'est de là que vient l'essentiel de l'écart affiché par
les scénarios rétroactifs</strong>, bien plus que du passage aux comptes notionnels.`,
    tableauIndexation,
    `Le simulateur applique par défaut la masse salariale, et les huit autres à
un clic, dans ses options.`,
  );

  const tete = g.affiche(
    "Méthode et sources",
    "Comment c'est calculé, "
    + '<span class="cle-texte">en trois opérations.</span>',
    "Ce compte n'est pas une épargne : les cotisations de l'année paient "
    + "les pensions de l'année. Ce qui change, c'est la façon de calculer "
    + "votre pension.",
  );

  return `
${tete}

<div class="note resume"><strong>En clair.</strong> Votre pension sera votre
compte divisé par le nombre d'années qu'il vous reste à vivre, en moyenne.
Chaque euro cotisé compte, et rien d'autre : ni trimestres, ni majoration.
Chaque année, le compte grossit comme l'ensemble des salaires : le pays peut le
tenir sans promettre plus qu'il n'a.</div>

${calcul}

<p>La pension est donc exactement proportionnelle aux cotisations, et partir tôt
coûte deux fois : moins de cotisations, et une pension à servir plus longtemps.
C'est la règle que <a href="${g.lien("/")}">le programme</a> propose,
et <a href="${g.lien("/cas-types")}">treize carrières types</a> montrent ce
qu'elle déplace, génération par génération.</p>

${carte}

<p class="actions"><a class="bouton" href="${g.lien("/simuler")}">Voir le calcul
sur une carrière</a><a href="${g.DEPOT}/blob/main/docs/methodologie.md">La
méthodologie complète</a></p>

${g.tranche(`<h2>Pour aller plus loin</h2>

${methodeIndexation(contexte, revalPratiquee, masseSalariale, loterie)}
${methodeCapitalisation(contexte)}
${methodeDroitPositif()}
${methodeSuppressions()}
${methodeCarriere(contexte)}
${methodeUnites(contexte)}
${methodeConstruction()}`, true)}

${g.tranche(methodeSources(contexte))}
`;
}

/**
 * Le pilier capitalisé : où va l'argent, à quel taux, à quel prix.
 *
 * C'est la seule partie du modèle qui place réellement de l'argent, et donc la
 * seule qui dépende d'un marché. Elle doit dire trois choses qu'aucune autre
 * section n'a à dire : d'où viennent les taux, ce que le placement suppose, et
 * ce que la transmission change à la comparaison avec la répartition.
 */
function methodeCapitalisation(contexte) {
  const base = contexte.base;
  const courbe = new CourbeTauxSansRisque(contexte.paquet, base.prime_terme_trente_ans);
  const taux = g.pourcentage(base.taux_capitalisation_obligatoire, false, 0);
  const volontaire = g.pourcentage(
    tauxCapitalisationVolontaireApplique(base), false, 0,
  );
  const totalCapitalise = g.pourcentage(
    tauxCapitalisationApplique(base), false, 0,
  );

  const comptants = g.tableau(
    ["Maturité", "Taux zéro-coupon, en rythme annuel"],
    MATURITES_MONTREES.map((maturite) => [`${maturite} ans`,
      g.pourcentage(courbe.placement(courbe.annee, maturite).taux, false, 2)]),
    ["", "nombre"],
    `La courbe employée, au ${dateEnClair(courbe.date)}`,
    true,
  );

  // L'allocation, telle que la règle la produit : ce sont les maturités que le
  // moteur achète, lues par le même code. Une table écrite à la main pourrait
  // se désaccorder du calcul ; celle-ci ne le peut pas.
  const achat = (horizon) => {
    const lignes = repartition(horizon);
    if (lignes.length === 0) return "rien : le départ a lieu dans l'année";
    const maturite = lignes[0][0];
    const titre = `${maturite} an${maturite > 1 ? "s" : ""}`;
    if (maturite === horizon) return `${titre}, qui tombe l'année du départ`;
    return `${titre}, puis ${horizon - maturite} ans à l'échéance`;
  };

  const horizons = [40, 30, 20, 10, 5, 2];
  const glissement = g.tableau(
    ["Années avant le départ", "Maturité achetée"],
    horizons.map((horizon) => [String(horizon), achat(horizon)]),
    ["nombre", ""],
    "Ce qu'un versement achète selon ce qu'il reste à courir",
    true,
  );

  return g.depliant(
    `Le pilier capitalisé : ${taux} obligatoires${
      tauxCapitalisationVolontaireApplique(base) > 0 ? `, ${volontaire} volontaires` : ""
    }, ce que cela suppose`,
    `
<p>La proposition ajoute, à compter de ${base.annee_bascule}, une
cotisation de ${taux} prélevée sur la même assiette que la cotisation de
répartition, <strong>en plus</strong> d'elle. Elle
n'entre pas au compte notionnel, elle constitue un capital au nom du cotisant,
dans un plan d'épargne retraite. Les années antérieures gardent les taux qui étaient les
leurs et ne versent rien.</p>

<h3>Les ${volontaire} qui ne sont imposés par personne</h3>
<p>${g.pourcentage(base.taux_cotisation_liberal, false, 0)} de répartition et
${taux} capitalisés font
${g.pourcentage(base.taux_cotisation_liberal + base.taux_capitalisation_obligatoire, false, 0)},
quand le système actuel en prélève
${g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0)} pour un salarié du privé. La
proposition rend donc ${volontaire}, et le modèle suppose qu'ils sont
<strong>replacés sur le même compte</strong>, aux mêmes conditions : le pilier
reçoit ${totalCapitalise} en tout, et l'effort de retraite revient à
${g.pourcentage(tauxRetraitePropose(base), false, 0)}, exactement celui
d'aujourd'hui. Le modèle ne prétend pas prévoir que les cotisants le feront : il
pose une <strong>convention de comparaison</strong>. Sans elle, le site
opposerait deux systèmes qui ne coûtent pas le même prix, et l'écart de pension
se lirait pour partie comme un effet des règles alors qu'il viendrait d'un
effort moindre.</p>
<p>Le compartiment ne distingue ces points nulle part ailleurs qu'en proportion
— même assiette, même maturité, mêmes frais, même table de
mortalité —, si bien que la rente se partage dans le rapport exact des deux
taux. Deux endroits les séparent, et deux seulement. Sur la <strong>fiche de
paie</strong>, les ${volontaire} volontaires sont portés en entier par l'assuré,
là où les ${taux} imposés sont partagés avec l'employeur : personne ne cofinance
une épargne qu'on décide seul, et le coût du travail ne bouge pas quand on la
verse. Dans les <strong>résultats</strong>, la rente qu'ils servent est écrite
sur sa propre ligne, pour que le lecteur qui ne les verserait pas puisse la
retrancher.</p>
<p>Un troisième endroit aurait pu les séparer, et ne les sépare pas : la
<strong>garantie vieillesse</strong>. Elle compte les
ressources et non leur origine, et cette rente-là en est une. Une épargne que
personne n'oblige réduit donc l'allocation, comme une pension
personnelle réduit l'ASPA d'aujourd'hui. Pour qui reste sous la moitié du
plancher après avoir versé, ces cinq points ne rapportent <strong>rien du
tout</strong> en pension : la garantie les reprend euro pour euro ; au-delà,
de moitié. Il leur reste ce que la
répartition ne donne à personne, un capital qui se transmet.</p>

<h3>Où l'argent est placé</h3>
<p>Sur des titres sans risque, portés jusqu'à leur échéance. La courbe retenue
est celle des souverains les mieux notés de la zone euro, que la Banque centrale
européenne publie chaque jour ouvré : c'est la définition opérationnelle du taux
sans risque en euro. L'OAT française rend davantage : une cinquantaine de points
de base au dix ans. Cet écart rémunère un risque de crédit, et un régime
obligatoire qui promet une rente ne peut pas le compter comme un rendement
acquis. Retenir la courbe la mieux notée est donc le choix prudent, et il
réduit la rente affichée.</p>
${comptants}
<p>Les versements des années suivantes ne se placent pas à ces taux-là, mais aux
taux À TERME que cette même courbe implique, ceux que le marché cote déjà pour
une période future. C'est ce qui dispense le modèle d'une prévision de taux :
le forward n'est pas une opinion, il est arbitré. <strong>Ce qu'il suppose</strong>
tient en une phrase : que le taux futur sera, en moyenne, le forward
d'aujourd'hui. C'est l'hypothèse des anticipations pures, et elle ignore la
prime de terme, c'est-à-dire le supplément qu'un prêteur exige pour immobiliser
son argent. Quand la courbe monte, elle flatte donc légèrement le pilier, et
c'est sous elle que les chiffres de ce site sont publiés. Le réglage
<strong>« Taux futurs du pilier capitalisé »</strong> la retire, au milieu puis
au haut de la fourchette de la littérature : la rente baisse.</p>

<h3>Selon quelle règle les maturités sont choisies</h3>
<p><strong>Chaque versement achète le titre qui arrive à échéance l'année du
départ</strong>, et rien d'autre. Le compte doit un capital à une
<strong>date</strong> ; le placement sans risque d'une dette datée est celui qui
tombe ce jour-là. Aucune ligne n'arrive à échéance après le départ, car il
faudrait la vendre avant terme, à un prix qui n'est plus sans risque ; aucune
non plus avant lui, tant que la courbe va jusque-là. Il n'y a donc rien à
replacer, et aucun taux futur à deviner. Au-delà de trente ans, la courbe ne
cote plus rien : le taux y est prolongé à plat, tout résultat qui en dépend est
déclaré « estimé », et un versement fait si tôt se couvre en deux temps, trente
ans puis le reste à l'échéance.</p>
${glissement}
<p>Le pilier a longtemps fait autrement : une échelle de trois maturités (deux,
dix et trente ans) glissant
du long vers le court à l'approche du départ, comme les fonds à échéance
l'affichent. Deux choses l'ont fait tomber. La première est qu'elle
<strong>ne changeait rien</strong> : tant que les taux futurs sont pris pour
ceux que la courbe implique déjà, enchaîner des placements courts ou bloquer un
long rapporte exactement la même chose, et le capital final était le même au
centime, quelle que soit l'échelle. La seconde est qu'elle raccourcissait
au nom d'une prudence qui n'était pas la bonne. Raccourcir protège d'un prix de
vente incertain, et ce compte ne vend rien : il attend une date. Ce dont il
avait à se protéger était l'inverse, le taux auquel chaque échéance serait
replacée, et c'est l'échelle elle-même qui le créait.</p>
<p><strong>Ce que l'adossement rapporte se lit au réglage des taux futurs.</strong>
Sous le réglage par défaut, rien : il ne se justifie que par le risque qu'il
supprime. En retirant une
prime de terme de 0,50 point à trente ans, sur une carrière de trente-six ans
partant en 2060, il rend 1,6 % de capital de plus que l'échelle glissante, soit
7 € de rente par mois, et 6,2 % de plus qu'un roulement à un an. Le même
réglage retire par ailleurs 4,8 % au pilier, soit 23 € par mois : la prime de
terme coûte trois fois ce que la meilleure allocation rapporte, et c'est dans
cet ordre qu'il faut le lire.</p>

<h3>Ce que l'enveloppe coûte</h3>
<p>Quatre prélèvements, aux <strong>vraies moyennes du marché</strong> du plan
d'épargne retraite individuel en 2025, mesurées par l'Observatoire des
produits d'épargne financière sur les remises de l'ACPR :
${g.pourcentage(base.frais_versement_capitalisation, false, 2)} sur chaque
versement, ${g.pourcentage(base.frais_gestion_capitalisation, false, 2)} par
an sur l'encours, ${g.pourcentage(base.frais_arrerages_capitalisation, false, 2)}
sur chaque arrérage de rente, moyenne sur tous les assureurs et non sur les
seuls neuf sur vingt qui facturent, et
${g.pourcentage(base.frais_encours_rente_capitalisation, false, 2)} par an
sur la réserve qui porte la rente, un frais que l'Observatoire ne mesure pas et
que le CCSF relevait sur vingt-deux contrats sur trente-quatre.</p>

<p><strong>Ils baissent ensuite, par paliers.</strong> Partout où une épargne
retraite obligatoire existe, la concurrence ou la règle ont fait tomber les
frais bien au-dessous de ceux d'un produit vendu au détail, et par à-coups : un
plafond au Royaume-Uni, un appel d'offres tous les deux ans au Chili, une
remise imposée aux gérants en Suède ; et là où seule la concurrence joue, aux
États-Unis, une baisse de 3,3 % par an pendant trente ans. Le modèle fait
suivre ce rythme au frais de gestion, par marches de dix ans, jusqu'à
${g.pourcentage(base.frais_gestion_paliers.at(-1)[1], false, 2)} en
${base.frais_gestion_paliers.at(-1)[0]} ; le frais sur versement rejoint
l'assurance-vie, puis le contrat de capitalisation, puis
${g.pourcentage(base.frais_versement_paliers.at(-1)[1], false, 2)} en
${base.frais_versement_paliers.at(-1)[0]} ; le frais sur arrérages s'éteint en
${base.frais_arrerages_paliers.at(-1)[0]}. <strong>La baisse porte surtout sur
les nouveaux dépôts</strong> : chaque versement entre au tarif de son année et
le garde, et ne se rapproche du tarif du jour que de
${g.pourcentage(base.convergence_frais_stock, false, 0)} de l'écart par an.
La rente garde les frais de l'année où elle est souscrite. Les sources de
chaque palier, et ce que d'autres trajectoires déplaceraient, sont dans les
limites du modèle.</p>

<h3>Comment le capital devient une rente</h3>
<p>Par le mécanisme du plan d'épargne retraite : le capital est divisé par un
coefficient actuariel, puis chaque arrérage supporte ses frais. Le coefficient
est celui du modèle (table de génération, unisexe par défaut), et le taux
technique est nul, comme dans la plupart des contrats. Les deux lignes du
système 4 partagent alors le MÊME diviseur, et deviennent comparables au
centime : à capital égal elles servent le même montant, et tout écart vient
d'ailleurs.</p>

<h3>Ce qui se transmet</h3>
<p>Le capital, intégralement, si le cotisant meurt avant d'avoir liquidé. C'est
la règle du plan d'épargne retraite, et c'est ce que la répartition ne fait
pas : un compte notionnel n'est pas un capital, il est un droit, et il s'éteint
avec son titulaire sans rien laisser. Après la liquidation, la rente est
viagère et ne se transmet pas davantage : une rente réversible ou à annuités
garanties serait plus faible, et le modèle ne la retient pas.</p>

<h3>Ce que le modèle ne fait pas</h3>
<p>Il ne simule aucun risque de marché : le pilier est placé sans risque par
construction, et le seul aléa qui subsiste, celui de taux futurs s'écartant des
forwards d'aujourd'hui, n'est pas chiffré. L'adossement le réduit sans le
supprimer : il ne porte plus que sur les versements à venir et, au-delà de
trente ans d'horizon, sur le replacement du bout de courbe. Les versements
déjà faits, eux, sont bloqués jusqu'au départ. Il ne calcule aucune fiscalité :
tous les montants du site sont bruts, ici comme ailleurs, alors que les
versements au plan sont déductibles et la rente imposable.</p>`,
    "capitalisation",
  );
}

/**
 * Le détail du tableau d'indexation, ligne par ligne.
 *
 * Cinq paragraphes qui ne se lisent qu'une fois qu'on a vu le tableau, et qui
 * répondent chacun à une question précise.
 */
function methodeIndexation(contexte, revalPratiquee, masseSalariale, loterie) {
  return g.depliant("Le détail des neuf règles d'indexation", `
<p><strong>Le triple lock inversé</strong> —
<code>min(inflation, croissance du salaire moyen, productivité réelle)</code> —
est la règle qui a donné son cahier des charges à ce simulateur. Prise à la
lettre, elle compare deux taux nominaux à un taux réel, et c'est ce qui la rend
si sévère.</p>

<p><strong>« Revalorisation réellement pratiquée » est la seule ligne qui ne soit
pas une hypothèse</strong> : c'est le coefficient que les arrêtés annuels ont
appliqué aux salaires portés au compte, celui dont le système 1 se sert pour
calculer le ${g.terme("salaire de référence")}. Il vaut
<strong>×${g.nombre(revalPratiquee, 0)}</strong> sur la période, près de cinq
fois les prix, parce que le régime général a revalorisé sur les SALAIRES
jusqu'en 1986 et sur les prix seulement depuis 1987. C'est donc elle, plutôt que
« Indexation sur les prix », qui neutralise la question de l'indexation quand on
veut isoler l'effet propre des comptes notionnels. Sur une carrière
(un salarié du privé non cadre au salaire moyen, entré à 20 ans et parti
à 62), la correction reste modeste : +5,0 points pour la génération 1920,
+0,0 pour 1945, -0,5 pour 1958. Les cotisations se concentrent sur les dernières années, là où
les deux règles coïncident.</p>

<p><strong>« Masse salariale » est ce que la théorie désigne.</strong> En
répartition, le rendement qu'un système peut servir sans changer son taux est la
croissance de son assiette, le salaire moyen multiplié par l'emploi salarié
(Samuelson 1958, Aaron 1966). C'est le taux d'indexation des comptes notionnels
polonais et lettons ; la Suède et l'Italie s'en approchent, par le revenu moyen
et par le PIB nominal lissé sur cinq ans. Sur 1941-2025 il
vaut ×${g.nombre(masseSalariale, 0)}, onze fois les prix : l'emploi salarié a
doublé depuis 1950, et cette croissance-là s'ajoute chaque année à celle des
salaires. Une réserve : ce rendement est celui du système ENTIER, alors que
le système 2 ne porte au compte que la part salariale de la cotisation.
C'est au système 3 qu'il faut le comparer.</p>

<p><strong>Le PIB nominal</strong> pousse la même idée à l'assiette la plus
large : il gagne ce que la masse salariale perd quand la valeur ajoutée se
déplace vers les revenus non salariaux.</p>

<p><strong>Le lissage est un réglage à part</strong>, qui s'ajoute à n'importe
quelle règle : une moyenne glissante du taux qu'elle produit. Il vise moins
le niveau que la <strong>loterie de
cohorte</strong> : sur le PIB nominal brut, une cotisation de
${ANNEE_COTISATION_LOTERIE} vaut ${loterie.get("1|2019")} à une liquidation de 2019 et
${loterie.get("1|2020")} en 2020 : attendre un an fait <em>perdre</em>, parce que
l'année traversée s'est mal passée. Lissée sur cinq ans, elle vaut
${loterie.get("5|2019")} puis ${loterie.get("5|2020")} : le trou de 2020 est absorbé par
les quatre années qui l'entourent au lieu d'être porté en entier par qui a eu le
tort de liquider cette année-là. Sur 1950-2025, le PIB nominal brut compte deux
années où liquider plus tard rapporte moins ; lissé sur trois ou cinq ans,
aucune.</p>

<p class="discret">Sur quatre-vingts ans, une moyenne glissante n'est pas
neutre : elle mesure la croissance depuis une base reculée d'environ la moitié
de la fenêtre, ce qui gonfle le cumul d'une vingtaine de pour cent à cinq ans,
sans qu'aucune série ait changé ; sur une carrière, l'écart reste d'un à deux
points. La règle italienne n'est reprise ici que par son taux, non par le reste
du système italien. Et le minimum n'est pas la seule statistique possible sur
ces trois séries : la
<strong>médiane</strong> est un taux nominal trois années sur quatre, donc elle
suit les prix et cesse d'être une règle d'austérité ; la <strong>moyenne</strong>
est plus sévère que les prix, parce qu'elle incorpore un tiers de productivité
réelle <em>chaque</em> année. Les deux sont dans les options.</p>`, "indexation");
}

/** Ce que l'étalon reproduit du droit en vigueur. */
function methodeDroitPositif() {
  return g.depliant("Ce que le système 1 applique du droit en vigueur", `
<p>L'étalon applique la
${g.terme("décote")} et la ${g.terme("surcote")}, la proratisation par la
${g.terme("durée", "durée d'assurance")}, le ${g.terme("salaire de référence")}
de chaque régime (sur ses seules années, jamais sur toute la carrière), et cinq
paramètres lus à la génération plutôt qu'à l'année de liquidation : durée requise,
âge légal, âge d'annulation de la décote, coefficient de minoration, nombre
d'années retenues au salaire de référence. Dans les régimes spéciaux, l'Opéra
et la Banque de France compris, la durée requise se lit à la date où l'assuré
réunit les conditions de son départ, comme le fait chacun d'eux.</p>
<p>Il applique aussi, dans l'ordre où le droit les applique, les avantages non
contributifs que la carrière suffit à déterminer :</p>
<ul>
  <li><strong>l'assurance vieillesse des parents au foyer</strong>, qui porte au
  compte un salaire forfaitaire égal au SMIC — c'est ce qui la distingue d'une
  période assimilée, laquelle valide des trimestres sans jamais ajouter de
  salaire ;</li>
  <li><strong>les trimestres accordés au titre des enfants</strong>, datés : la
  majoration de durée d'assurance du régime général et des régimes alignés naît
  en 1972 à un an par enfant, passe à deux ans pour les pensions prenant effet
  après le 30 juin 1974 et va à la mère ; la
  fonction publique et les régimes spéciaux servent leur bonification, un an par
  enfant né avant 2004 et deux trimestres pour les enfants nés depuis. Ils sont
  attribués à l'intérieur d'un régime, jamais au-dessus des régimes : ils comptent donc aussi dans
  sa proratisation ;</li>
  <li><strong>le minimum contributif</strong>, réservé aux pensions liquidées au
  taux plein, proratisé par la durée d'assurance acquise dans le régime, et sa
  majoration au titre des périodes cotisées proratisée par la seule durée
  cotisée, puis écrêté quand le total des pensions personnelles, majoration
  pour enfants comprise et surcote exclue, dépasse le plafond de l'article
  L. 173-2. La surcote se calcule sur la pension d'avant le minimum et s'y
  ajoute, comme le veut l'article D. 351-2-1 depuis avril 2009 ;</li>
  <li><strong>le minimum garanti</strong> de la fonction publique, barème en
  escalier sur la durée de services — 57,5 % de la référence à quinze ans, 95 %
  à trente, la totalité à quarante ;</li>
  <li><strong>la surcote parentale</strong>, créée par la loi du 14 avril 2023 :
  1,25 % par trimestre cotisé dans l'année qui précède l'âge légal au-delà de la
  durée requise, quatre au plus, dès que cet âge atteint 63 ans, à qui détient
  un trimestre de majoration pour enfants. Dans les régimes spéciaux qui la
  servent, l'année précède l'âge que leur règlement donne à la surcote. C'est la
  contrepartie du recul de l'âge légal, et elle se cumule avec la surcote
  ordinaire, qui ne compte qu'au-delà de cet âge ;</li>
  <li><strong>la majoration pour enfants</strong>, calculée sur le montant
  déjà relevé par les minima et plafonnée en euros à la complémentaire : 10 %
  dès trois enfants, 5 % de plus par enfant au-delà dans la fonction publique
  et la plupart des régimes spéciaux, 8,5 % puis 4,25 % à la Banque de France,
  et 5 % dès deux enfants chez les marins. À l'Agirc-Arrco, chaque point a le
  taux de son année d'acquisition : 5 % pour l'Arrco de 1999 à 2011, 8 à 24 %
  selon le nombre d'enfants pour l'Agirc d'avant 2012, 10 % depuis ;</li>
  <li><strong>le minimum vieillesse</strong>, allocation différentielle servie à
  partir de 65 ans sous le barème d'une personne seule, ou sous celui du couple
  quand un conjoint est déclaré, ses ressources comptées. Ce n'est pas une
  pension : elle apparaît toujours comme une ligne séparée de la cascade.</li>
</ul>
<p>Deux barèmes propres complètent l'ensemble : la décote de la fonction
publique, dont le coefficient et l'âge d'annulation montent en charge de 2006 à
2020 et dont l'âge d'annulation est la limite d'âge du grade et non 67 ans ; et
la garantie minimale de points de l'Agirc, de 1989 à 2018, même quand la
tranche B est nulle : les points qu'achetait une cotisation forfaitaire publiée
chaque année, 144 jusqu'en 1996 et 120 ensuite pour un taux de 16 %, au prorata
du taux de l'entreprise et du temps de travail — une cotisation que les comptes
notionnels reçoivent aussi.</p>
<p>Enfin, le système dit si le droit <strong>ouvre</strong> la liquidation
demandée : âge légal du régime, avancé par la durée de services là où le
régime le prévoit (emplois classés, militaires, marins), ou départ anticipé
pour carrière longue. Quand
il ne l'ouvre pas, le montant reste calculé, parce qu'il faut comparer les
quatre systèmes sur la même carrière, mais la page le signale : il ne décrit alors
aucune pension que le système actuel servirait.</p>`);
}

/** Ce que les scénarios notionnels retirent, et la seule exception. */
function methodeSuppressions() {
  return g.depliant("Ce que les comptes notionnels suppriment", `
<p>Le principe « seules les cotisations comptent » est appliqué sans exception :
ni minimum contributif, ni minimum garanti, ni ASPA, ni majoration pour enfants,
ni majoration de durée d'assurance, ni AVPF, ni bonifications, ni catégorie
active, ni périodes assimilées, ni réversion, ni décote ni surcote.</p>
<p>Une exception : le <strong>système 4</strong>, la
<a href="${g.lien("/")}">proposition du Parti libéral français</a>, remet un
plancher, et un seul. C'est le système 3, avec un taux unique de 18 % pour tous
à compter de la bascule, salariale et patronale additionnées, les années
antérieures restant portées au compte aux taux réels ; le pilier capitalisé ;
et une garantie vieillesse, dégressive et servie à 65 ans comme l'ASPA, mais
individualisée — 800 € par personne, plus 250 € pour qui vit seul, en euros de
2026 — et financée par l'impôt. La page de simulation en détaille chaque étape,
et la page Coût compte cette part à part.</p>`);
}

/** La fusion des régimes, et comment une carrière se décrit. */
function methodeCarriere(contexte) {
  const fusionne = contexte.simulateur().regimeFusionne;
  return g.depliant("Comment une carrière est décrite", `
<h3 class="intertitre">La fusion des régimes</h3>
<p>À compter de l'année de bascule, les régimes par répartition en vigueur
sont remplacés par un régime unique dont chaque paramètre est le plus
défavorable de l'ensemble : ouverture à ${age(fusionne.age_ouverture)}, taux
plein à ${age(fusionne.age_taux_plein)},
${fusionne.duree_requise_trimestres} trimestres requis, cotisation de
${g.pourcentage(fusionne.taux_cotisation_retraite, false, 2)} sur assiette
déplafonnée.</p>

<h3 class="intertitre">Une carrière, plusieurs métiers</h3>
<p>Une carrière se décrit comme une <strong>suite de métiers</strong> : chacun
porte un statut d'affiliation, un âge de début et un niveau de revenu, et court
jusqu'au début du suivant. Chaque changement fait passer d'un régime à un
autre, donc d'un taux, d'une assiette et d'un barème à un autre. Les
rachats de trimestres et les versements pour la retraite ne se saisissent pas,
et le calcul les ignore.</p>
<p>L'<strong>année d'un changement</strong> se partage au mois : chaque métier y
garde son revenu, ses trimestres et son régime.</p>
<p>Deux conventions la bornent. Le <strong>profil de carrière</strong> vaut pour
la vie active entière : c'est une progression de carrière, quel que soit
l'emploi, et le niveau propre à chaque métier s'y superpose au lieu de la
remettre à zéro. Et une <strong>période sans emploi</strong> compte par années
entières : celle où elle commence ou finit revient à ce qui en occupe le plus de
mois, et à égalité à ce qui l'ouvre, avec le revenu que le reste a payé.</p>
<p>Un statut ne se déclare qu'<strong>aux dates où son régime recrutait</strong>.
Le menu date chacun (« depuis 1949 » pour l'artiste-auteur, « recrutés avant
septembre 2010 » pour le mineur) et grise ceux que l'entrée saisie ferme. La
date opposée est celle de l'entrée dans le métier, au mois près : qui est entré
à la RATP en octobre 2022 garde son régime, fermé aux recrutés du
1<sup>er</sup> septembre 2023. C'est la clause du grand-père.</p>`);
}

/** Brut et pas net, multiples du salaire moyen, et le périmètre. */
/**
 * Comment ce site est construit, et comment on le vérifie.
 *
 * C'est l'argument de confiance d'un public technique — un moteur sans
 * bibliothèque qui fait foi, ce qu'il rend figé sur des centaines de
 * témoins, le coût calculé une fois —, et il n'était accessible que par le
 * lien GitHub en bas de l'accueil. Il est ici, là où le lecteur est déjà dans
 * le détail. Aucun nombre de tests ni de témoins n'y est écrit : ils bougent à
 * chaque session, et le README les porte, recalculés par un test.
 *
 * Le JavaScript fait foi depuis le 31 octobre 2026 (note de décision 0005).
 * Le dépliant ne parle plus du jumeau Python : plus aucun test ne lui fait
 * refaire les témoins (action 161, étape 8q), et il se retire. Chaque phrase
 * doit rester vraie pendant et après ce retrait.
 */
function methodeConstruction() {
  return g.depliant("Comment ce site est construit, et comment on le vérifie", `
<p>Le moteur qui calcule une carrière est écrit en JavaScript, sans aucune
bibliothèque, dans
<a href="${g.DEPOT}/tree/main/moteur/js">le dossier <code>moteur/js/</code></a>,
et tourne entièrement dans votre navigateur : rien de ce que vous saisissez
n'est envoyé nulle part. <strong>C'est lui qui fait foi.</strong></p>
<p>Le modèle est confronté aux sources — les textes, les barèmes, et des
calculateurs extérieurs comme OpenFisca, qui servent d'oracle au système 1,
jusqu'au temps partiel, aux enfants et à la catégorie active des fonctionnaires.
Sur des centaines de carrières témoins (chaque statut d'affiliation, à six
générations), ce que le moteur rend est conservé dans le dépôt, jusqu'au
dernier chiffre que l'ordinateur retient : un seul nombre qui change fait
échouer les tests.</p>
<p>Le coût pour toute la population se calcule en Python, une fois, quand le
site est fabriqué, sur des carrières que le moteur du site simule, et arrive
tout fait avec les données. Le texte des pages n'est écrit qu'une fois, en
JavaScript : chaque page est figée en témoin, et le moindre mot qui change se
lit dans l'historique du dépôt.</p>
<p>Les données que le site charge sont produites par un script à partir des
mêmes fichiers que le modèle, et un test refuse un paquet périmé. Les séries
sont recontrôlées contre le fichier de l'institution qui les produit — la
partie <a href="${g.lien("/methode", "sources")}" data-vers="sources">« D'où viennent les
chiffres »</a>, plus bas, dit lesquelles, et à quelle date.</p>
<p class="discret"><a href="${g.DEPOT}">Le dépôt</a> ·
<a href="${g.DEPOT}/blob/main/README.md">ce qu'il contient, et combien de tests
le tiennent</a> · <a href="${g.DEPOT}/tree/main/tests">les tests</a></p>`);
}

function methodeUnites(contexte) {
  const [anneeAncrage, niveauAncrage] = ancrageSalaireMoyen(contexte.simulateur().macro);
  return g.depliant("En quelles unités, et sur quel périmètre", `
<h3 class="intertitre" id="unites">Brut, et pas net</h3>
<p>Tout ce que le modèle manipule est <strong>brut</strong> : le revenu saisi,
les cotisations versées, le capital notionnel, les quatre pensions. « Brut » a ici
le sens des comptes nationaux : <strong>avant</strong>
cotisations salariales, CSG, CRDS et impôt sur le revenu, et <strong>hors</strong>
cotisations patronales. C'est l'assiette sur laquelle les régimes appellent leurs
cotisations, donc la seule grandeur qu'un compte notionnel puisse enregistrer.
Le simulateur sait néanmoins AFFICHER des nets : une bascule convertit les
pensions et les salaires au moment de les écrire, le calcul restant brut de bout
en bout. Le taux de remplacement suit cette bascule — un brut sur un brut, plus
bas qu'un taux calculé sur des nets, ou un net sur un net.</p>
<p>Le revenu d'activité se saisit en <strong>euros d'aujourd'hui</strong>. Le
modèle, lui, ne connaît que le <strong>multiple du salaire moyen</strong>, seule
unité qui garde son sens sur quatre-vingts ans. La page fait donc une division,
et une seule : <code>niveau = revenu mensuel × 12 ÷ salaire moyen annuel</code>.
Ce niveau suit ensuite le salaire moyen d'une année à l'autre, déformé par le
profil de carrière : le revenu saisi est celui du milieu de carrière. Un lien
sous les métiers bascule entre les deux unités, montants convertis.</p>
<p>Ce salaire moyen est celui des comptes nationaux de l'INSEE : les
<em>salaires et traitements bruts</em> (D11) rapportés à l'emploi salarié
intérieur. Le modèle en cumule les
<em>taux de croissance</em> à partir du niveau d'une année, lu à la même
source — <strong>${g.euros(niveauAncrage)} bruts annuels en ${anneeAncrage}</strong>.
Ce niveau déplace proportionnellement tous les revenus reconstitués, donc
toutes les pensions, mais presque pas les <strong>rapports</strong> entre
scénarios, qui sont l'objet du modèle : seuls le plafond de la Sécurité sociale
et les minima, qui ne le suivent pas, en tirent de petits écarts.</p>

<h3 class="intertitre">Périmètre</h3>
<p>Origine 1941 (allocation aux vieux travailleurs salariés), premier dispositif
où les cotisations des actifs financent les prestations des retraités. Les
assurances sociales de 1930, en capitalisation individuelle, et le RAFP sont
isolés dans un compartiment séparé, jamais converti.</p>
<p class="discret"><a href="${g.DEPOT}/blob/main/docs/methodologie.md">Méthodologie
complète</a> · <a href="${g.DEPOT}/blob/main/docs/limites.md">Limites
connues</a></p>`);
}

/** Libellés des familles de régimes, tels que la page « Données » les affiche. */
const FAMILLES_INVENTAIRE = {
  base_prive: "base, privé",
  complementaire_prive: "complémentaire, privé",
  fonction_publique: "fonction publique",
  special: "spécial",
  non_salarie: "non-salariés",
  agricole: "agricole",
  liberal: "libéral",
  additionnel_capitalise: "additionnel, capitalisé",
};

/**
 * Les couvertures, dans l'ordre du menu de filtre : la clé de
 * l'inventaire, ce qu'on lit dans la cellule, et le pluriel de la phrase de
 * compte. Une couverture qu'aucune ligne ne porte ne s'affiche nulle part.
 */
/** Les quatre niveaux de fiabilité, du meilleur au moins bon. */
const NIVEAUX_FIABILITE = ["certifiee", "haute", "moyenne", "estimee"];

const COUVERTURES_INVENTAIRE = [
  ["modelise", "calculé en entier", "calculés en entier"],
  ["partiel", "calculé en partie", "calculés en partie"],
  ["a_modeliser", "pas encore calculé", "pas encore calculés"],
  ["prestation", "prestation calculée à côté de la pension",
    "prestations calculées à côté de la pension"],
  ["routage", "calculé par un autre régime", "calculés par un autre régime"],
  ["hors_champ", "hors champ", "hors champ"],
];

const LEGIFRANCE = "https://www.legifrance.gouv.fr";

/**
 * L'adresse Légifrance d'un texte de l'inventaire, depuis son identifiant
 * DILA ; `null` sans identifiant. Un article ou un texte de code se lit sous
 * `codes/`, les autres sous `loda/` : la référence le dit, qui commence alors
 * par « code », ou par l'article « du code » qu'elle cite.
 */
function adresseLegifrance(texte) {
  const id = texte.id || "";
  const deCode = /^(articles?\s[^,]*?\bdu\s+)?code\b/i.test(texte.reference.trim());
  if (id.startsWith("LEGIARTI")) return `${LEGIFRANCE}/${deCode ? "codes" : "loda"}/article_lc/${id}`;
  if (id.startsWith("LEGITEXT")) return `${LEGIFRANCE}/${deCode ? "codes/texte_lc" : "loda/id"}/${id}`;
  if (id.startsWith("JORFTEXT")) return `${LEGIFRANCE}/jorf/id/${id}`;
  if (id.startsWith("JORFARTI")) return `${LEGIFRANCE}/jorf/article_jo/${id}`;
  return null;
}

/** Les textes d'un régime, chacun lié à Légifrance quand il y est. */
function textesDuRegime(textes) {
  return (textes || []).map((texte) => {
    const adresse = adresseLegifrance(texte);
    const nom = echapper(texte.reference);
    return adresse ? `<a href="${adresse}">${nom}</a>` : nom;
  }).join("<br>");
}

function periodeInventaire(creation, fermeture, extinction) {
  if (creation === null || creation === undefined) {
    return "—";
  }
  if (extinction !== null && extinction !== undefined) {
    return `${creation}-${extinction}`;
  }
  if (fermeture !== null && fermeture !== undefined) {
    return `depuis ${creation}, fermé en ${fermeture}`;
  }
  return `depuis ${creation}`;
}

/**
 * Tous les régimes, calculés ou non — la liste qui manquait au dépôt.
 *
 * UNE SEULE TABLE, et non cinq : quatre-vingt-neuf lignes en cinq tableaux de
 * prose ne se cherchaient qu'au Ctrl+F. La table porte tout ce que l'inventaire
 * sait d'un régime — sa famille, ce qu'il est dans le modèle, la fiabilité de
 * sa fiche quand il en a une, ses dates, ses statuts, ce qui lui manque —, et
 * elle se filtre et se trie sur place : un champ de recherche, un menu par
 * famille, un menu par couverture, et chaque en-tête de colonne est un bouton
 * de tri. Le comportement est dans `routeur.js`, en écoute déléguée ; sans lui,
 * la table se lit entière, dans l'ordre du fichier, ce qui est exactement ce
 * qu'elle était.
 *
 * Deux garde-fous. Un filtre se remet à « tout » d'un geste, et une ligne
 * filtrée n'est que masquée : rien de ce que l'inventaire dit ne devient
 * inatteignable. Et la table reste dans sa section repliée — c'est une annexe,
 * qui ne s'impose pas à qui vient seulement savoir ce que valent les chiffres.
 *
 * `catalogue` donne la fiabilité des fiches calculées : l'inventaire ne la
 * connaît pas, le catalogue si, et c'est ici que les deux se rejoignent.
 * `gestionnaires` est le référentiel des organismes (`_gestionnaires.yaml`,
 * action 188) : chaque ligne n'en porte que les codes, la colonne « Géré par »
 * en écrit le nom, et celui de l'organisme à qui il confie sa gestion.
 * `enFiche` porte les codes des régimes qui ont une fiche sur la page.
 */
function inventaireSection(lignes, catalogue, gestionnaires, enFiche) {
  const fiabilites = new Map();
  for (const regime of catalogue) {
    fiabilites.set(regime.code, nomFiabilite(regime.fiabilite));
  }
  // Le même compte que le titre de la page : les lignes qui ont une fiche.
  const vivantes = lignes.filter((l) => enFiche.has(l.code));
  const organismesVivants = new Set(vivantes.flatMap((l) => l.gestionnaires || []));
  const comptes = {};
  for (const [cle] of COUVERTURES_INVENTAIRE) {
    comptes[cle] = lignes.filter((l) => l.couverture === cle).length;
  }
  const phrase = COUVERTURES_INVENTAIRE
    .filter(([cle]) => comptes[cle])
    .map(([cle, , pluriel]) => `${comptes[cle]} ${pluriel}`).join(", ");
  const lecture = Object.fromEntries(
    COUVERTURES_INVENTAIRE.map(([cle, singulier]) => [cle, singulier]),
  );
  const cellule = (texte) => (texte ? echapper(texte) : "—");

  const corps = [];
  const attributs = [];
  for (const ligne of lignes) {
    corps.push([
      echapper(ligne.nom),
      cellule(organismesEnClair(ligne.gestionnaires, gestionnaires)),
      echapper(FAMILLES_INVENTAIRE[ligne.famille]),
      echapper(lecture[ligne.couverture]),
      cellule(g.fiabiliteEnClair(fiabilites.get(ligne.code) ?? "")),
      echapper(periodeInventaire(ligne.creation, ligne.fermeture, ligne.extinction)),
      textesDuRegime(ligne.textes) || "—",
      cellule(ligne.couverture === "hors_champ" ? ligne.raison_hors_champ : ligne.manque),
    ]);
    attributs.push({
      "data-famille": ligne.famille,
      "data-couverture": ligne.couverture,
      "data-fiabilite": fiabilites.get(ligne.code) ?? "",
      "data-code": ligne.code,
    });
  }

  const filtres = '<div class="filtres" role="group" aria-label="Filtrer les régimes" '
    + 'data-cible="inventaire">'
    + g.champ("inventaire-recherche", "Chercher un régime", "",
      "un nom, un statut, une caisse…", "search",
      { data_filtre: "texte", autocomplete: "off" })
    + g.liste("inventaire-famille", "Famille",
      [["", "Toutes"]].concat(Object.entries(FAMILLES_INVENTAIRE)), "",
      "", { data_filtre: "famille" })
    + g.liste("inventaire-couverture", "Dans le modèle",
      [["", "Tous"]].concat(COUVERTURES_INVENTAIRE
        .filter(([cle]) => comptes[cle])
        .map(([cle, singulier]) => [cle, singulier])), "",
      "", { data_filtre: "couverture" })
    + g.liste("inventaire-fiabilite", "Fiabilité de la fiche",
      [["", "Toutes"]].concat(NIVEAUX_FIABILITE
        .filter((niveau) => [...fiabilites.values()].includes(niveau))
        .map((niveau) => [niveau, g.fiabiliteEnClair(niveau)])), "",
      "", { data_filtre: "fiabilite" })
    + "</div>"
    + '<p class="compte discret" aria-live="polite" data-compte-de="inventaire" '
    + `data-unite="lignes">${lignes.length} lignes</p>`;
  const table = g.tableau(
    ["Régime", "Géré par", "Famille", "Dans le modèle", "Fiabilité", "Période", "Textes",
      "Ce qui manque, ou pourquoi"],
    corps,
    ["", "texte", "texte", "texte", "texte", "texte", "texte", "texte long"],
    `Les ${lignes.length} lignes de l'inventaire`,
    true,
    attributs,
    true,
    "inventaire",
  );
  const titre = `L'inventaire complet, disparus compris : ${lignes.length} lignes, dont `
    + `${comptes.modelise} calculées en entier et ${comptes.partiel} en partie`;
  return g.depliant(titre, `
<p>Tous les régimes de retraite obligatoires, actuels et disparus, une ligne
chacun : les ${vivantes.length} fiches de cette page, et ${lignes.length - vivantes.length} autres,
presque tous disparus. Dans le modèle, ${phrase}.
Cette liste est fabriquée depuis les fiches du modèle
(<a href="${g.DEPOT}/tree/main/data/reference/regimes">une par régime</a>), et
un régime qu'on y ajoute paraît ici de lui-même. « Calculé en partie » : le
simulateur le calcule, mais un étage, un barème ou une période lui manque, et
la dernière colonne dit lequel. « Calculé par un autre régime » : une
affiliation (l'élu local, le micro-entrepreneur), que le simulateur range dans
les régimes qui l'accueillent. Chaque ligne cite ses textes, liés à Légifrance
quand ils y sont. « Géré par » nomme
<a href="${g.DEPOT}/blob/main/data/reference/regimes/_gestionnaires.yaml">l'organisme</a>
qui le gère, ou l'a géré en dernier : ${organismesVivants.size} organismes
gèrent les ${vivantes.length} lignes qui ont une fiche. Cherchez, filtrez, ou triez en cliquant un en-tête.</p>
${filtres}
${table}`, "les-regimes");
}

/**
 * Toutes les caisses, une ligne chacune (6 décembre 2026) : chaque organisme
 * du référentiel des gestionnaires, les régimes qu'il gère, de quand à quand,
 * et qui l'a repris. Ses dates sont les siennes quand le référentiel les
 * porte, avec le texte qui le crée ou le supprime ; à défaut, celles de ses
 * régimes — la création du plus ancien, l'extinction du dernier —, dites
 * telles. Ses retraités sont ceux de l'enquête de la DREES, la démographie
 * des caisses que le COR ne suit pas. Tout est lu dans le paquet.
 */
/**
 * Ce qu'est chaque organisme qui n'est pas une caisse (constat du 7 décembre
 * 2026, action 196) : la page appelait « caisses » l'État, la Caisse des
 * dépôts, les fédérations de l'Agirc et de l'Arrco, les employeurs qui servent
 * eux-mêmes et les ensembles de caisses. La nature vient du référentiel.
 */
const NATURES_D_ORGANISME = {
  caisse: "caisse",
  ensemble: "ensemble de caisses",
  etat: "l'État",
  operateur: "opérateur, qui gère pour d'autres",
  federation: "fédération d'institutions",
  employeur: "employeur, qui sert lui-même les pensions",
};

function toutesLesCaisses(lignes, gestionnaires = {}) {
  const parCode = new Map(lignes.map((l) => [l.code, l]));
  const nomDe = (code) => gestionnaires[code]?.nom ?? code;
  const rangees = Object.keys(gestionnaires).map((code) => {
    const siens = lignes.filter((l) => (l.gestionnaires || []).includes(code));
    const debuts = siens.map((l) => l.creation).filter((a) => a !== null && a !== undefined);
    const debut = debuts.length ? Math.min(...debuts) : null;
    const vivant = siens.some((l) => (l.extinction ?? null) === null);
    const fins = siens.map((l) => l.extinction).filter((a) => a !== null && a !== undefined);
    const fin = vivant || !fins.length ? null : Math.max(...fins);
    const repreneurs = vivant ? [] : [...new Set(siens.flatMap((l) => {
      const absorbant = parCode.get(l.integre_dans);
      return absorbant ? absorbant.gestionnaires || [] : [];
    }))].filter((autre) => autre !== code);
    const propre = gestionnaires[code] || {};
    const creation = propre.creation ?? null;
    const disparition = propre.fin ?? null;
    return {
      code, siens, repreneurs, creation, disparition,
      debut: creation ? creation.annee : debut,
      fin: disparition ? disparition.annee : fin,
      vivant: disparition ? false : vivant,
      parSesRegimes: !creation && !disparition && debut !== null,
      retraites: propre.retraites ?? null,
      raison: propre.dates_de_ses_regimes ?? null,
    };
  });
  rangees.sort((a, b) => (a.debut ?? 9999) - (b.debut ?? 9999)
    || nomDe(a.code).localeCompare(nomDe(b.code), "fr"));
  const date = (annee, texte) => (annee === null ? "—" : String(annee))
    + (texte ? ` <small>(${echapper(texte.texte)})</small>` : "");
  const effectifs = (serie) => {
    if (!serie || !serie.annees.length) return "—";
    const n = serie.annees.length - 1;
    const derniere = `${g.nombre(serie.retraites[n], 0)} en ${serie.annees[n]}`;
    const premiere = n === 0 ? ""
      : ` <small>(${g.nombre(serie.retraites[0], 0)} en ${serie.annees[0]})</small>`;
    // Les sections de la CNAVPL : leur recueil, et leurs cotisants (7 décembre 2026).
    const cotisants = serie.cotisants
      ? ` <small>; ${g.nombre(serie.cotisants[n], 0)} cotisants</small>` : "";
    return `${derniere}${premiere}${cotisants} <small>${echapper(serie.source || "DREES")}</small>`;
  };
  const natureDe = (code) => gestionnaires[code]?.nature ?? "caisse";
  const corps = rangees.map((r) => [
    echapper(nomDe(r.code)),
    echapper(NATURES_D_ORGANISME[natureDe(r.code)] ?? natureDe(r.code)),
    r.siens.map((l) => echapper(l.nom)).join(" ; ") || "—",
    date(r.debut, r.creation) + (r.parSesRegimes ? " <small>(dates de ses régimes"
      + (r.raison ? ` : ${echapper(r.raison)}` : "") + ")</small>" : ""),
    r.vivant ? "aujourd'hui" : date(r.fin, r.disparition),
    effectifs(r.retraites),
    r.repreneurs.map((autre) => echapper(nomDe(autre))).join(" ; ") || "—",
    gestionnaires[r.code]?.operateur ? echapper(nomDe(gestionnaires[r.code].operateur)) : "—",
  ]);
  const vivantes = rangees.filter((r) => r.vivant).length;
  const caisses = rangees.filter((r) => natureDe(r.code) === "caisse").length;
  const table = g.tableau(
    ["Organisme", "Nature", "Ses régimes", "Début", "Fin", "Retraités de droit direct", "Reprise par", "Gestion confiée à"],
    corps,
    ["", "texte", "texte long", "texte", "texte", "texte", "texte", "texte"],
    `Les ${rangees.length} organismes, du plus ancien au plus récent`,
    true,
    rangees.map((r) => ({ "data-caisse": r.code })),
    true,
    "toutes-les-caisses",
  );
  return g.depliant(`Tous les organismes : ${rangees.length}, dont ${caisses} caisses ; `
    + `${vivantes} en activité`, `
<p>Chaque caisse, chaque service ou fonds qui gère, ou a géré, un régime de
retraite obligatoire. Tous ne sont pas des caisses, et la deuxième colonne le
dit : l'État, la Caisse des dépôts, qui gère pour d'autres, les fédérations
d'institutions, l'Agirc et l'Arrco, les employeurs qui servent eux-mêmes les
pensions de leur personnel, les ensembles de caisses. Ses dates sont les siennes, avec le texte qui la crée
ou la supprime ; à défaut, celles de ses régimes : la création du plus ancien,
et la fin du dernier, quand tous se sont éteints ou ont été repris, avec la
raison pour laquelle elle n'a pas de dates à elle. Ses
retraités de droit direct sont ceux que l'enquête annuelle de la DREES auprès
des caisses dénombre, de 2004 à 2024 : un polypensionné compte dans chacune
de ses caisses. La DREES ne compte pas une à une les sections de la CNAVPL :
leurs allocataires et leurs cotisants viennent du recueil statistique 2025 de
la CNAVPL, effectifs de chaque exercice. « Reprise par » nomme la caisse qui sert depuis les droits.</p>
${table}`, "toutes-les-caisses-depliant");
}

/**
 * Ce que valent les chiffres du site : la seconde partie de la page Méthode.
 *
 * Elle a été une page à elle, « Sources », jusqu'au 23 septembre 2026. Elle
 * répondait pourtant à la question que la méthode laisse ouverte — comment
 * sait-on ce que valent ces chiffres ? —, et un nouveau venu passait de l'une à
 * l'autre sans savoir laquelle ouvrir. Elle est donc la fin de la page Méthode,
 * sous son propre titre, que l'ancienne adresse `#/donnees` vise
 * (`ANCIENNES_ROUTES`). Son « En clair » est devenu son introduction — une
 * page ne porte qu'un chapeau —, et son plan est parti : il annonçait cinq
 * dépliants posés juste sous lui.
 *
 * ELLE RÉPOND À UNE SEULE QUESTION, ET ELLE Y RÉPOND EN TROIS CHIFFRES :
 * combien de valeurs ont été recontrôlées contre le fichier de l'institution qui
 * les produit, combien de régimes sont recensés, et à quelle date. Tout le reste
 * est une pièce justificative — la liste des séries certifiées, la fiabilité
 * décennie par décennie, les quatre-vingt-neuf régimes un par un —, et une
 * pièce justificative se range.
 *
 * Elle pesait 5 851 mots et huit tableaux dépliés, davantage que la page Coût
 * avant sa refonte. Rien n'en est retiré : ce qui rend un chiffre vérifiable
 * doit rester lisible, et l'est, à un clic.
 */
function methodeSources(contexte) {
  const simulateur = contexte.simulateur();
  const macro = simulateur.macro;

  const periodes = [];
  for (let debut = 1940; debut < 2030; debut += 10) {
    const fin = debut + 9;
    periodes.push([
      `${debut}-${fin}`,
      echapper(g.fiabiliteEnClair(nomFiabilite(macro.inflation.fiabiliteMinimaleSur(debut, fin)))),
      echapper(g.fiabiliteEnClair(nomFiabilite(macro.salaire_moyen.fiabiliteMinimaleSur(debut, fin)))),
      echapper(g.fiabiliteEnClair(nomFiabilite(macro.productivite.fiabiliteMinimaleSur(debut, fin)))),
      `<strong>${echapper(g.fiabiliteEnClair(nomFiabilite(macro.fiabiliteSur(debut, fin))))}</strong>`,
    ]);
  }

  const parNiveau = new Map();
  for (const regime of simulateur.catalogue) {
    const niveau = nomFiabilite(regime.fiabilite);
    if (!parNiveau.has(niveau)) {
      parNiveau.set(niveau, []);
    }
    parNiveau.get(niveau).push(regime.code);
  }
  const regimes = ["certifiee", "haute", "moyenne", "estimee"]
    .filter((niveau) => parNiveau.has(niveau))
    .map((niveau) => [
      niveau,
      String(parNiveau.get(niveau).length),
      echapper([...parNiveau.get(niveau)].sort().join(", ")),
    ]);

  const journal = contexte.paquet.certification || {};
  // Le compte des institutions était écrit en dur, dans le rendu Python comme
  // ici — « 28 » quand le manifeste en portait 36 : il vient maintenant du
  // paquet, que `construire_donnees.py` remplit depuis `data/sources.yaml`.
  const institutions = String(contexte.paquet.institutions_citees ?? 0);
  const series = journal.series || {};
  const certifications = Object.entries(series)
    .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
    .map(([nom, trace]) => [
      echapper(nom), String(trace.valeurs),
      echapper(g.fiabiliteEnClair(trace.niveau ?? "certifiee")), echapper(trace.verifiee_le),
      echapper(trace.source),
    ]);
  // La table des séries se cherche et se trie comme l'inventaire : c'est une
  // base, pas un article.
  const niveauxSeries = new Set(Object.values(series).map((trace) => trace.niveau ?? "certifiee"));
  const attributsSeries = Object.entries(series)
    .sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0))
    .map(([, trace]) => ({ "data-niveau": trace.niveau ?? "certifiee" }));
  const filtresSeries = certifications.length
    ? '<div class="filtres" role="group" aria-label="Filtrer les séries" '
      + 'data-cible="series">'
      + g.champ("series-recherche", "Chercher une série", "",
        "un nom, une source…", "search",
        { data_filtre: "texte", autocomplete: "off" })
      + g.liste("series-niveau", "Niveau",
        [["", "Tous"]].concat(NIVEAUX_FIABILITE
          .filter((niveau) => niveauxSeries.has(niveau))
          .map((niveau) => [niveau, g.fiabiliteEnClair(niveau)])), "",
        "", { data_filtre: "niveau" })
      + "</div>"
      + '<p class="compte discret" aria-live="polite" data-compte-de="series" '
      + `data-unite="séries">${certifications.length} séries</p>`
    : "";
  const valeursCertifiees = Object.values(series)
    .reduce((somme, trace) => somme + Number(trace.valeurs), 0);
  const compte = comptesDesRegimes(contexte.paquet);
  const regimesRecenses = g.fiche(
    "Régimes recensés", String(compte.enCours),
    `dont ${compte.calcules} calculés, `
    + `<a href="${g.lien("/regimes", "les-regimes")}">un par un</a> ; ${compte.fermes} autres, `
    + "fermés, versent leurs dernières pensions",
  );
  // Ce que les fiches SOUTIENNENT : la plus ancienne relecture, la plus récente.
  const datesVerification = Object.values(series).map((trace) => trace.verifiee_le).sort();

  let reperes;
  let bandeau;
  if (certifications.length) {
    reperes = g.fiche(
      "Valeurs recontrôlées contre leur source",
      g.nombre(valeursCertifiees, 0),
      `sur ${certifications.length} séries, vérifiées entre le `
      + `${dateEnClair(datesVerification[0])} et le `
      + `${dateEnClair(datesVerification[datesVerification.length - 1])}`,
    ) + regimesRecenses + g.fiche(
      "Institutions citées", institutions,
      "INSEE, COR, DREES, Cnav, Légifrance…",
    );
    bandeau = `<div class="note"><strong>Les séries macroéconomiques sont
certifiées de 1950 à 2025</strong>, les tables de mortalité sont celles
réellement observées depuis 1986, et le plafond de la Sécurité sociale remonte à
1931 daté décret par décret. Ce qui précède 1950 et les
paramètres propres à chaque régime restent saisis à la main : les
<em>niveaux</em> de pension des carrières les plus anciennes gardent une marge,
les <em>écarts entre scénarios</em>, qui sont l'objet du modèle, sont plus
robustes encore.</div>`;
  } else {
    reperes = g.fiche(
      "Valeurs recontrôlées contre leur source", "0",
      "la certification n'a pas encore été lancée",
    ) + regimesRecenses + g.fiche(
      "Institutions citées", institutions,
      "INSEE, COR, DREES, Cnav, Légifrance…",
    );
    bandeau = `<div class="note avertissement"><strong>Aucune série n'a
encore été recontrôlée contre sa source.</strong> Lancer <code>scripts/fetch/</code>
puis <code>scripts/verifier_donnees.py --appliquer</code>.</div>`;
  }

  const depliantSeries = g.depliant("Quelles séries, et contre quelle source", `
${filtresSeries}
${g.tableau(["Série", "Valeurs", "Niveau", "Vérifiée le", "Source"], certifications,
    ["", "nombre", "", "texte date", "texte"],
    "Séries recontrôlées contre la source qui les produit", true,
    attributsSeries, true, "series")}
<p class="discret">Une valeur n'est « certifiée » que si elle a été confrontée au
fichier téléchargé depuis le <em>producteur</em> de la donnée. Une transcription
tierce, même sourcée et reprise automatiquement, plafonne à « haute ». Hors de
cette liste : les séries d'avant 1950, les taux de cotisation d'avant 1967, le
plafond d'avant 2002 et le point d'indice de la fonction publique, repris
d'OpenFisca, les montants servis du minimum contributif, du minimum garanti et
du minimum vieillesse — transcrits de leur publication, et préférés à toute
projection parce qu'ils disent ce qui a été payé —, et les âges, durées et
coefficients propres à chaque régime, repris des textes.</p>`, "donnees-series");

  const depliantFiabilite = g.depliant("Ce que vaut chaque décennie, et chaque régime", `
<h3 class="intertitre">Les séries macroéconomiques, décennie par décennie</h3>
${g.tableau(
    ["Période", "Inflation", "Salaire moyen", "Productivité", "Ensemble"],
    periodes,
    ["", "", "", "", ""],
    "Fiabilité des séries macroéconomiques, décennie par décennie",
    true,
  )}
<p class="discret">Une projection ne se fait jamais passer pour une observation :
au-delà de la dernière année observée, la fiabilité retombe à « estimée ».</p>

<h3 class="intertitre">Les régimes calculés, par fiabilité</h3>
<p>Le simulateur calcule ${compte.calcules} des ${compte.enCours} régimes en cours. Il
garde aussi les règles de ${compte.anciens} régimes fermés ou disparus et de
${compte.parts} parts de régime, où des carrières passées ont ouvert des droits.</p>
${g.tableau(["Niveau", "Nombre", "Régimes"], regimes, ["", "nombre", "texte"],
    "Nombre de régimes par niveau de fiabilité", true)}`, "donnees-fiabilite");

  // Le compte est celui de la fiche du haut. Le dépliant en écrivait un à la
  // main, « trente », et les nommait, quand le manifeste en citait 42 : la
  // liste est au manifeste, que le lien ouvre (action 173, étape 10).
  const depliantSources = g.depliant("D'où viennent les chiffres, et comment on arbitre", `
<p>Les ${institutions} institutions citées sont recensées dans
<a href="${g.DEPOT}/blob/main/data/sources.yaml">data/sources.yaml</a>, chacune
avec ce qu'elle produit et les jeux de données qu'on y prend.</p>
<p><strong>Les deux sources du pilier capitalisé.</strong> Les taux auxquels il
place sont la courbe zéro-coupon des souverains les mieux notés de la zone euro,
que la <strong>Banque centrale européenne</strong> publie chaque jour ouvré :
c'est le producteur, la récupération est automatique, et les trente maturités
sont recontrôlées comme n'importe quelle série
(<code>courbe_taux_sans_risque</code> dans le tableau ci-dessus). Les frais de
l'enveloppe sont les moyennes 2025 des plans d'épargne retraite individuels,
mesurées par l'<strong>Observatoire des produits d'épargne financière</strong> —
le CCSF, à la Banque de France — sur les remises de l'ACPR. Ces trois valeurs
sont <code>haute</code> et non <code>certifiee</code> : le rapport est un PDF que
le dépôt ne sait pas récupérer automatiquement.</p>
<p>Chaque valeur porte son niveau de fiabilité, <code>certifiee</code>,
<code>haute</code>, <code>moyenne</code> ou <code>estimee</code>, et la fiabilité
d'un résultat est celle de son maillon le plus faible.</p>
<p>Quand deux institutions publient le même chiffre, quatre critères disent
laquelle aller chercher : le <strong>producteur</strong> prime sur le repreneur,
l'<strong>observé</strong> sur le projeté, le <strong>montant servi</strong> sur
le montant calculé, le <strong>recontrôlable</strong> sur le saisi. Ce n'est pas
un classement d'institutions mais de natures de données : l'INSEE pour ce qu'il
mesure, le COR pour ce qu'il décide.</p>
<p class="discret"><a href="${g.DEPOT}/blob/main/docs/limites.md">Limites
détaillées</a></p>`, "donnees-sources");

  // La réutilisation se range ici plutôt que sur une page à elle : qui vient
  // chercher d'où sort un chiffre est celui-là même qui s'apprête à le
  // reprendre, et la règle de citation ne se comprend qu'à côté de la liste des
  // producteurs. Ce n'est pas une mention légale — l'éditeur du site d'accueil
  // porte les siennes —, c'est la licence de ce dépôt.
  const depliantReutilisation = g.depliant("Licences et réutilisation", `
<p>Le code du modèle et du site est publié sous
<a href="${g.DEPOT}/blob/main/LICENSE">licence Apache 2.0</a> : réutilisable, y
compris commercialement, à condition d'en conserver la mention. Les pictogrammes
viennent de <a href="https://lucide.dev">Lucide</a> (licence ISC) ; ils sont
recopiés dans le dépôt, et le site ne les charge donc chez personne.</p>
<p>Les infographies, graphiques, tableaux et textes que le site affiche sont
sous licence <a href="https://creativecommons.org/licenses/by-sa/4.0/deed.fr">Creative
Commons Attribution – Partage dans les mêmes conditions 4.0</a> (CC BY-SA) :
libres de reprise et d'adaptation, à condition de citer ce site et d'en indiquer
l'adresse, de signaler les modifications, et de republier toute version modifiée
sous la même licence. Le nom et le logo du Parti Libéral Français ne sont
couverts par aucune de ces licences.</p>
<p>Les données, elles, ne sont pas la propriété de l'éditeur. Les séries
françaises reprises ici — INSEE, DREES, DILA et Légifrance, Service des
retraites de l'État, caisses — sont des informations publiques, réutilisables
au titre des articles L321-1 et suivants du code des relations entre le public
et l'administration, le plus souvent sous Licence Ouverte (Etalab). Eurostat et
l'OCDE posent leurs propres conditions de réutilisation. Toutes imposent la
citation de la source : chaque valeur du dépôt porte la sienne dans
<a href="${g.DEPOT}/blob/main/data/sources.yaml">data/sources.yaml</a>.
<strong>Qui reprend un chiffre d'ici cite le producteur, pas ce site.</strong></p>`, "donnees-reutilisation");

  const detail = depliantSeries + depliantFiabilite
    + depliantSources + depliantReutilisation;

  return `
<h2 id="sources" tabindex="-1">D'où viennent les chiffres</h2>
<p>Rien ici n'est à croire sur parole. Les chiffres de ce site viennent des
institutions qui les produisent : l'INSEE pour les prix et les salaires, le
Conseil d'orientation des retraites pour les comptes, les caisses pour leurs
barèmes. Un programme les retélécharge et les compare, valeur par valeur, à ce
que le site utilise ; ce qui n'a pas pu être vérifié ainsi est marqué comme
tel.</p>

<div class="fiches reperes">${reperes}</div>

${bandeau}

${detail}
`;
}

/**
 * Mentions légales, données personnelles, accessibilité.
 *
 * Trois obligations distinctes tiennent sur une seule page parce qu'un lecteur
 * qui cherche l'une y cherche souvent les autres : dire qui édite le site et
 * qui l'héberge (LCEN, art. 6-III), dire ce qu'on fait des données — ici,
 * rien, et c'est précisément ce qu'il faut écrire —, et déclarer où en est
 * l'accessibilité. Les champs que l'éditeur doit renseigner lui-même sont
 * marqués en clair : mieux vaut un trou signalé qu'une mention inventée.
 *//**
 * Le programme du Parti libéral français pour les retraites.
 *
 * C'est l'accueil du site, et la seule page qui ne calcule rien pour elle-même :
 * elle expose une proposition, et renvoie aux cinq autres pour les chiffres.
 * Elle n'appelle donc ni `contexte.cout()` ni aucune simulation — deux secondes
 * de calcul sur la première page ouverte seraient deux secondes de page blanche.
 *
 * ELLE SE LIT EN UNE MINUTE. C'est la contrainte, et elle tient à ce qu'est
 * cette page : un programme politique, lu par quelqu'un qui n'a pas demandé à le
 * lire. Quatre propositions, un tableau qui les oppose terme à terme au système
 * actuel, les questions de l'électeur, et un lien pour vérifier. Le reste est
 * replié : présent pour qui veut, hors du chemin pour qui n'a que trente
 * secondes.
 */
function programme(contexte) {
  const base = contexte.base;
  const regimes = comptesDesRegimes(contexte.paquet).enCours;

  const differences = g.tableau(
    ["", "Aujourd'hui", "Avec notre programme"],
    [
      ["Ce qui ouvre un droit",
        `des ${g.terme("trimestres")}, et les règles de ${regimes} régimes`,
        "une cotisation versée, et elle seule"],
      ["Ce qui fait le montant",
        `vos ${g.terme("23 à 25 meilleures années", "salaire de référence")}, `
        + "un taux, une durée",
        "votre compte, divisé par votre espérance de vie"],
      ...ligneDuMontant(contexte.bilan().ecarts),
      // L'âge de départ, que la proposition fixe pour tous : sans cette ligne,
      // le tableau laissait croire qu'elle gardait ceux du droit.
      ...(base.age_legal_liberal !== null && base.age_legal_liberal !== undefined
        ? [["L'âge de départ",
          "selon génération et statut",
          `${age(base.age_legal_liberal)} pour tous, dès ${base.annee_bascule}`]]
        : []),
      ["Partir un an plus tôt",
        `une ${g.terme("décote")}, que chaque réforme revoit`,
        "moins de cotisations, plus d'années de pension"],
      ["Changer de métier",
        "changer de régime et de calcul",
        "rien : le même compte"],
      ["Savoir où vous en êtes",
        "un relevé en trimestres et en points",
        "un solde, en euros"],
      ["Tenir l'équilibre",
        "une réforme, tous les huit ans en moyenne",
        "un chiffre publié chaque année"],
      // La transmission est le seul point où les deux systèmes ne promettent
      // pas la même NATURE de droit : une pension s'éteint, un capital se
      // lègue. Le dire ici, et non dans un dépliant, parce que c'est ce que la
      // part capitalisée ajoute et qu'aucune autre ligne du tableau ne porte.
      ["Décès avant la retraite",
        "vos cotisations restent au système",
        "votre capital revient à vos héritiers"],
    ],
    ["", "texte", "texte"],
    "Le système actuel et notre programme, terme à terme",
    true,
  );

  // Les trois gestes du calcul. Ils étaient au format du texte courant, et se
  // lisaient comme une note de bas de page à côté du tableau qui leur fait
  // face — alors qu'ils pèsent autant. Chiffres de 50 px, texte de 24, un filet
  // entre chacun.
  const gestes = [
    "<strong>On inscrit</strong> chaque cotisation sur votre compte, "
    + "au premier euro, sans plafond.",
    "<strong>On revalorise</strong> le compte chaque année, au rythme "
    + "des salaires du pays.",
    "<strong>On divise</strong>, au départ, par les années qu'il vous "
    + "reste à vivre en moyenne. C'est votre pension.",
  ].map((texte, index) => (
    `<li><span class="rang">${index + 1}</span><span>${texte}</span></li>`
  )).join("");

  // LE PRINCIPE, ET RIEN D'AUTRE. Le titre est l'élément de langage que le
  // propriétaire a arrêté (décision 90 du programme), et le chapeau ce qu'il
  // en a fait le 9 novembre 2026 : « Une égalité de traitement pour tous et
  // une protection pour les plus fragiles. » La baisse n'y est pas : elle est
  // un clic plus loin, à la question « Ma retraite va-t-elle baisser ? ». Le
  // titre d'avant, « La seule retraite qui vous rend vraiment ce que vous avez
  // cotisé », promettait une comparaison ; celui-ci dit une règle (action 189,
  // étape 2). Le chapeau disait aussi comment le compte devient une pension :
  // les trois gestes le disent un écran plus bas, en clair (action 173,
  // étape 3).
  const tete = g.affiche(
    "Notre programme pour les retraites",
    'Chaque pension vaut <span class="cle-texte">ce qui a été cotisé</span>.',
    '<strong class="cle-texte">Une égalité de traitement pour tous et une '
    + "protection pour les plus fragiles.</strong>",
    // Les deux actions de l'appel final, dans les mêmes mots, sous le
    // chapeau : le site du parti ouvre ainsi sa page (action 189, étape 5).
    [["Simuler ma retraite", g.lien("/simuler")],
      ["Ce que ça coûte, et qui paie", g.lien("/cout")]],
  );

  // UNE SEULE LISTE REPLIÉE, ET CHAQUE SUJET À UN SEUL ENDROIT. La page en
  // alignait deux, l'une sous l'autre : onze questions de l'électeur, puis neuf
  // dépliants « Pour aller plus loin » qui traitaient les mêmes sujets dans la
  // voix du programme — le plancher, la part capitalisée, le coût —, et chaque
  // réponse courte renvoyait plus bas vers l'un d'eux : vingt titres, et le
  // lecteur ne savait laquelle des deux piles ouvrir. Chaque développement est
  // désormais rangé sous la question à laquelle il répond
  // (`programmeQuestions`), et les deux dépliants qui ne faisaient que redire
  // ont disparu : le calcul, que les trois gestes disent en clair plus haut, et
  // le plan du site, que le bandeau porte sur chaque page (23 septembre 2026).
  //
  // Les trois gestes portent l'identifiant « le-calcul », que visait le
  // dépliant « Comment une pension serait calculée » : la réponse sur les
  // trimestres y renvoie, et le script de la page y pose le focus — d'où
  // `tabindex="-1"`, qu'un bloc sans lien ni champ n'a pas de naissance.
  //
  // Les six arguments viennent avant le formulaire du simulateur : on lit
  // d'abord ce que le programme apporte, puis on le calcule (le propriétaire,
  // 9 novembre 2026).
  //
  // Le texte se compose à la française au rendu (`g.typographier`) : il
  // s'écrit ici avec des espaces ordinaires.
  //
  // La page se range en tranches, une sur deux sur le ton d'appui, d'un bord
  // à l'autre de l'écran, comme les sections du site du parti ; son appel
  // final est une carte pétrole (action 189, étape 5).
  return g.typographier(`
${tete}

${g.tranche(engagements(contexte))}

${g.tranche(simulateurCourt(contexte), true)}

${g.tranche(`<div class="paire">
  <div id="le-calcul" tabindex="-1">
    <p class="surtitre">Le calcul</p>
    <h2 style="margin-top:0">Comment ça marche, en trois gestes</h2>
    <ol class="gestes">${gestes}</ol>
    <p class="discret">Rien n'y est placé : les cotisations de l'année paient
    les pensions de l'année. C'est toujours la ${g.terme("répartition")}.</p>
  </div>
  <div class="creme">
    <h2 class="serif" style="margin-top:0">Le plancher regarde chacun, pas le
    couple</h2>
    <p>Aujourd'hui, le minimum vieillesse (l'ASPA) regarde le couple :</p>
    ${tableauGarantie(contexte)}
  </div>
</div>`)}

${g.tranche(`<h2>Ce que cela change</h2>
${differences}
<p class="discret">Ce compte existe déjà en Suède, en Italie, en Pologne et en
Lettonie.</p>`, true)}

${g.tranche(`${programmeQuestions(contexte)}

<div class="carte-appel">
<p class="surtitre">Vérifiez plutôt que de nous croire</p>
<h2>Tout est chiffré, sur des données publiques et un modèle ouvert</h2>
<p class="actions"><a class="bouton" href="${g.lien("/simuler")}">Simuler ma
retraite</a><a class="bouton clair" href="${g.lien("/cout")}">Ce que ça coûte,
et qui paie</a></p>
</div>`)}
`);
}

/**
 * Pourquoi le système actuel ne va pas : la réponse à « Pourquoi changer de
 * système ? ». C'était le premier des neuf dépliants « Pour aller plus loin ».
 * Il répond à une question que l'électeur pose dans ses mots, et il est rangé
 * sous elle, suivi de ce qui la prolonge : en quoi le compte serait plus juste.
 */
function programmePourquoi(contexte) {
  const compte = comptesDesRegimes(contexte.paquet);
  return `
<p>La retraite française ? Un empilement de régimes, plus qu'un système.
Ce site en <a href="${g.lien("/regimes")}">recense ${compte.enCours}</a> et en calcule
${compte.calcules} ; ${compte.fermes} autres, fermés, versent leurs dernières pensions.
Chacun a ses règles : l'âge de départ, l'assiette, le taux, la durée exigée ou le
minimum.</p>
<ul class="serree">
  <li><strong>Illisible, d'abord.</strong> Le montant dépend de sept règles qui ne
  se lisent sur aucune fiche de paie. Personne, pas même les caisses, ne sait
  dire à un actif ce qu'il a acquis, autrement qu'en trimestres et en points.</li>
  <li><strong>Inégal, ensuite.</strong> À salaire et à durée égaux, la pension
  change selon le statut, et l'écart ne vient d'aucune différence de cotisation.
  <a href="${g.lien("/cas-types")}">Treize carrières le mesurent</a>.</li>
  <li><strong>Et personne ne le pilote.</strong> L'équilibre se rattrape par
  des réformes (1993, 2003, 2010, 2014, 2023), qui déplacent chaque fois
  l'effort sur ceux qui n'ont pas encore pris leur retraite.
  <a href="${g.lien("/cout")}">Le solde est ici</a>.</li>
</ul>
<p>Votre retraite sera-t-elle payée, et que dit la recherche du risque d'une
retraite par répartition ? C'est l'objet de la page
<a href="${g.lien("/risque")}">Pourquoi changer</a>.</p>`;
}

/**
 * La note signée, sous « Ces chiffres sont-ils fiables ? » : qui publie ce
 * site, pourquoi, et avec quelles réserves. Elle était dans le dépliant « Tout
 * vérifier, page par page », avec une liste des huit autres pages que le
 * bandeau porte déjà, en tête de chacune. La liste est partie ; la note reste,
 * sous cette question, parce que c'est la même question.
 */
function programmeSignature() {
  return `
<div class="note signee">
<p><strong>Pourquoi ce site.</strong> Nous avons choisi de publier un modèle
plutôt qu'un slogan. Une proposition de retraite se juge sur ce qu'elle verse
à chacun et sur ce qu'elle coûte à tous, et nous voulions que n'importe qui
puisse le vérifier sur sa propre carrière. Nos réserves sont écrites page par
page : le modèle reste un modèle, ses séries d'avant 1950 sont fragiles, et le
niveau des pensions notionnelles dépend d'un réglage annuel qu'il calcule sans
l'appliquer. Nous préférons un chiffre discutable à une promesse qu'on ne peut
pas discuter.</p>
<p class="discret">Le Parti libéral français, septembre 2026.</p>
</div>`;
}

/**
 * Les fractions dans lesquelles l'accueil dit un ordre de grandeur. « 31 % » se
 * lit ; « un tiers » se retient, et c'est ce qu'on répète en sortant.
 */
const FRACTIONS_EN_MOTS = [
  [1 / 10, "un dixième"], [1 / 5, "un cinquième"], [1 / 4, "un quart"],
  [1 / 3, "un tiers"], [2 / 5, "deux cinquièmes"], [1 / 2, "la moitié"],
  [3 / 5, "trois cinquièmes"], [2 / 3, "deux tiers"], [3 / 4, "trois quarts"],
];

/** La fraction de `FRACTIONS_EN_MOTS` la plus proche de `part`. */
export function fractionEnMots(part) {
  let [valeur, mots] = FRACTIONS_EN_MOTS[0];
  for (const [candidate, texte] of FRACTIONS_EN_MOTS.slice(1)) {
    if (Math.abs(candidate - part) < Math.abs(valeur - part)) {
      [valeur, mots] = [candidate, texte];
    }
  }
  return mots;
}

/**
 * « de l'ordre d'un quart à un tiers » : la baisse, dite en fractions.
 *
 * CALCULÉE, ET NON ÉCRITE : les bornes sont les fractions les plus proches des
 * deux écarts médians de ce qu'on touche sans rien ajouter — la carrière à
 * venir, la pension déjà versée. Les cinq points volontaires n'y entrent pas :
 * un ordre de grandeur annoncé en tête ne suppose pas une épargne que personne
 * n'oblige. Le signe, lui, n'est pas lu ici : c'est le contrôle
 * `ordre_de_grandeur_de_la_baisse` qui refuse une « baisse » positive.
 */
export function ordreDeGrandeur(ecarts) {
  const parts = [-ecarts.aVenir, -ecarts.dejaLiquidees].sort((a, b) => a - b);
  const [bas, haut] = parts.map(fractionEnMots);
  const texte = bas === haut ? bas : `${bas} à ${haut}`;
  return `de l'ordre ${texte.startsWith("un") ? "d'" : "de "}${texte}`;
}

/**
 * La ligne « Votre retraite » du tableau de l'accueil, ou aucune.
 *
 * CE QUE CELA DONNE, que le tableau taisait : il opposait les deux systèmes
 * terme à terme sans dire le seul terme que tout le monde cherche. L'ordre de
 * grandeur est celui de la première question, lu au même endroit ; la réponse
 * en donne le détail. Sans écarts dans le bilan — un paquet d'avant eux —, la
 * ligne n'est pas écrite.
 */
function ligneDuMontant(ecarts) {
  if (ecarts === null) return [];
  return [["Votre retraite",
    "ce que votre régime promet",
    `${ordreDeGrandeur(ecarts)} de moins, en médiane`]];
}

/**
 * Les questions qu'un électeur pose, et la réponse en quelques lignes.
 *
 * L'accueil exposait le programme dans l'ordre de celui qui l'a écrit :
 * pourquoi changer, comment on calcule, en quoi c'est plus juste. L'électeur
 * arrive avec d'autres questions, dans un autre ordre : ma retraite va-t-elle
 * baisser, et la mienne si je suis déjà parti, que deviennent mes trimestres, à
 * quel âge pourrai-je partir. Aucune n'avait de réponse directe sur la page ; la
 * plupart en avaient une, rangée sous un autre titre, dans un dépliant qu'il
 * fallait savoir ouvrir.
 *
 * Chaque réponse tient en trois ou quatre phrases et ne dit que ce que le site
 * établit ailleurs. La phrase en gras est au catalogue des affirmations, sous
 * le contrôle qui la vérifie sur le modèle ; le lien de fin mène à la preuve.
 * Les chiffres sont ceux des paramètres (changer la garantie change la
 * réponse), et rien n'y est simulé : l'accueil ne lance aucun calcul.
 *
 * LA PREMIÈRE RÉPONSE EST CELLE QUI COÛTE, et elle est écrite comme le
 * simulateur la montrera : le plus souvent, la pension de la proposition est
 * plus basse que la promesse du système actuel. L'électeur l'apprendrait en
 * trois clics ; la lui taire ici lui ferait lire le reste comme une réclame.
 * Elle dit DE COMBIEN depuis le 23 septembre 2026 — « pour que les gens aient
 * une idée de la baisse » : un ordre de grandeur en fractions, puis les trois
 * écarts médians de la grille des cas types. Ceux-là ne sont pas simulés ici
 * non plus : l'accueil les lit dans le bilan figé, où
 * ``scripts/construire_donnees.py`` les a écrits sous les réglages de
 * référence — ceux sous lesquels l'accueil se rend toujours.
 *
 * LA RÉPONSE COURTE D'ABORD, LE DÉVELOPPEMENT ENSUITE, DANS LE MÊME DÉPLIANT.
 * Les neuf dépliants « Pour aller plus loin » répondaient aux mêmes questions,
 * plus bas, dans la voix du programme, et chaque réponse courte finissait par
 * un renvoi vers l'un d'eux. Ils sont maintenant rangés sous la question qu'ils
 * traitent, derrière la réponse courte et sous leur titre d'origine : le
 * plancher sous les petites retraites, la part capitalisée sous la Bourse, les
 * impôts supprimés sous la fiche de paie, les points de blocage sous le coût,
 * la note signée sous la fiabilité. Deux questions s'ajoutent pour ceux qui
 * n'en avaient aucune : pourquoi changer, et comment on passe d'un système à
 * l'autre. Treize questions en une liste, au lieu de vingt titres en deux.
 */
function programmeQuestions(contexte) {
  const base = contexte.base;
  const taux = g.pourcentage(base.taux_cotisation_liberal, false, 0);
  const capitalise = g.pourcentage(base.taux_capitalisation_obligatoire, false, 0);
  const tva = pourcentageTva(base.taux_tva_liberal);
  const volontaire = g.pourcentage(tauxCapitalisationVolontaireApplique(base),
    false, 0);
  const impose = g.pourcentage(base.taux_cotisation_liberal
    + base.taux_capitalisation_obligatoire, false, 0);
  const aujourdHui = g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0);
  const garantie = g.euros(base.garantie_vieillesse_mensuelle);
  const seul = g.euros(base.garantie_vieillesse_mensuelle
    + base.allocation_isolement_mensuelle);
  const age = AGE_OUVERTURE_GARANTIE;
  // L'âge minimum est celui de la proposition, et il se dit : le même pour
  // tous, à compter de la bascule.
  const minimum = base.age_legal_liberal === null || base.age_legal_liberal === undefined
    ? "au-dessus d'un âge minimum"
    : `à partir de ${formaterAge(base.age_legal_liberal)}, l'âge minimum de tous `
      + `dès ${base.annee_bascule}`;

  // Les renvois. Vers une autre page, un lien ; vers un dépliant de celle-ci,
  // `data-vers`, que le routeur ouvre sans toucher à l'adresse.
  const vers = (section, texte) => `<a href="${g.lien("/", section)}" data-vers="${section}">${texte}</a>`;
  const simulateur = `<a href="${g.lien("/simuler")}">le simulateur</a>`;
  const calcul = vers("le-calcul", "Le calcul, en trois gestes");
  const veuve = vers("la-veuve", "Ce que cela change pour une veuve");
  const methode = `<a href="${g.lien("/methode")}">Le détail du calcul</a>`;
  const cout = `<a href="${g.lien("/cout")}">La page Coût</a>`;
  // Qui paie la baisse de la cotisation. Une TVA à taux unique l'a payée du 23
  // au 24 septembre 2026 ; sans elle, le déficit de transition se lit contre
  // celui du système actuel, sur les mesures des points de blocage.
  let quiPaie;
  if (base.taux_tva_liberal > 0.0) {
    quiPaie = `Baisser la cotisation à ${taux} a un prix, et la consommation le `
      + `paie : une TVA à taux unique de ${tva} remplace les quatre taux `
      + "d'aujourd'hui, et ce qu'elle rapporte de plus va à la retraite, à la "
      + "garantie vieillesse d'abord. Elle couvre le déficit du nouveau "
      + `système, garantie comprise, jusqu'à son pic des années 2040. ${cout} `
      + "le chiffre année par année.";
  } else {
    const mesures = MESURES_BLOCAGES;
    // Les soldes cités, au dixième de point : égaux à cette précision, ni
    // l'un ni l'autre ne dépasse (−1,1 contre −1,1 depuis le 16 octobre 2026).
    const rapport = mesures.solde_moyen_proposition > mesures.solde_moyen_actuel
      ? "reste inférieur à"
      : mesures.solde_moyen_proposition < mesures.solde_moyen_actuel
        ? "dépasse" : "égale, au dixième de point près,";
    const deficit = `déficit moyen ${rapport} celui du système actuel.`;
    const consequence = base.age_legal_liberal === null || base.age_legal_liberal === undefined
      ? ` Son ${deficit}`
      : ` L'âge légal de ${formaterAge(base.age_legal_liberal)} en rend une `
        + `part : son ${deficit}`;
    quiPaie = `Baisser la cotisation à ${taux} a un prix : pendant la transition, la `
      + `proposition encaisse moins qu'elle ne verse.${consequence} ${cout} le `
      + "chiffre année par année, garantie vieillesse comprise.";
  }
  const sources = `<a href="${g.lien("/methode", "sources")}" data-vers="sources">`
    + "D'où viennent les chiffres</a>";

  // La CSG rendue n'existe que si la proposition rend une part des impôts
  // qu'elle cesse d'affecter : la phrase se tait sinon, comme le dépliant.
  let csg = "";
  const restitution = contexte.restitution();
  if (restitution && restitution.partRendue > 0) {
    const points = restitution.annuelle(base.annee_bascule).pointsCsg;
    if (points > 0) {
      csg = `, et la CSG baisse de ${g.nombre(points * 100, 2)} point`;
    }
  }

  // De combien : trois médianes de la grille des cas types, lues dans le
  // bilan figé. Des BAISSES, dites sans signe : la phrase porte le sens. Un
  // paquet d'avant elles — celui d'avant le 23 septembre 2026, qu'un navigateur
  // a pu garder en cache — n'en porte pas, et les deux réponses se taisent
  // alors sur le chiffre plutôt que d'emporter la page.
  const ecarts = contexte.bilan().ecarts;
  let ordre = "";
  let combien = "";
  let combienRetraite = "";
  if (ecarts !== null) {
    ordre = `, ${ordreDeGrandeur(ecarts)}`;
    const casTypes = `<a href="${g.lien("/cas-types")}">treize carrières types</a>`;
    const baisseRetraite = g.pourcentage(-ecarts.dejaLiquidees, false, 0);
    combien = ` Sur nos ${casTypes}, la baisse médiane est de
${g.pourcentage(-ecarts.aVenir, false, 0)} pour qui n'est pas encore à la
retraite, de ${g.pourcentage(-ecarts.aVenirVolontaire, false, 0)} s'il
place aussi les ${volontaire} que la proposition lui rend sur son salaire, et de
${baisseRetraite} sur la pension d'un retraité d'aujourd'hui, garantie
vieillesse comprise.`;
    combienRetraite = ` Sur nos carrières types, la pension
d'aujourd'hui baisse ainsi de ${baisseRetraite} en médiane.`;
  }

  // Chaque question porte, derrière sa réponse courte, le développement qui
  // la traitait ailleurs sur la page ; l'identifiant est celui du dépliant
  // d'origine, pour que les renvois qui le visaient l'atteignent encore.
  const questions = [
    ["Ma retraite va-t-elle baisser ?", `
<p><strong>Le plus souvent, elle sera plus basse que ce que le système actuel
promet${ordre}.</strong>${combien} Votre retraite vaudra ce que vous aurez
cotisé ; le système actuel promet davantage que ce que les cotisations paient,
et ses recettes n'y suffisent déjà plus. En échange, un salarié du privé cotise ${impose} au lieu de ${aujourdHui}, et son
salaire net augmente. Pour votre carrière, ${simulateur} met les deux montants
côte à côte, avec ce que chacun des deux systèmes a vraiment de quoi
payer.</p>`, ""],
    ["Je suis déjà à la retraite : qu'est-ce qui change pour moi ?", `
<p><strong>Votre pension serait recalculée sur ce qui a été réellement
cotisé</strong>, depuis la première cotisation : ce que le système actuel
ajoute sans cotisation n'est plus servi. Elle reste ensuite revalorisée sur les
prix. Si elle est modeste, la garantie vieillesse la complète à partir de ${age}
ans, jusqu'à ${seul} par mois pour qui vit seul et ${garantie} chacun en couple ;
c'est une avance, reprise sur la succession.${combienRetraite} Pour votre cas,
choisissez « à la retraite » dans ${simulateur}.</p>`, ""],
    ["Pourquoi changer de système ?",
      programmePourquoi(contexte) + programmeJustice(),
      "pourquoi-changer"],
    ["Que deviennent mes trimestres et mes points ?", `
<p><strong>Toute votre carrière est recalculée depuis la première
cotisation</strong>, comme si le compte avait toujours existé. Chaque
cotisation versée, la vôtre et celle de votre employeur, y est inscrite, puis
revalorisée chaque année au rythme des salaires. Trimestres et points
disparaissent, et avec eux les droits qu'aucune cotisation n'a payés :
trimestres gratuits, majorations, minimums. ${calcul}.</p>`, ""],
    ["À quel âge pourrai-je partir ?", `
<p>C'est vous qui choisissez, ${minimum}. Il n'y a plus d'âge
du ${g.terme("taux plein")}, ni ${g.terme("décote")}, ni ${g.terme("surcote")} :
<strong>partir plus tôt donne une pension plus faible, partir plus tard une
pension plus forte</strong>, dans le rapport exact de ce que cela coûte. La
garantie vieillesse, elle, n'est versée qu'à partir de ${age} ans.
${methode}.</p>`, ""],
    ["Qu'est-ce qui change sur ma fiche de paie ?", `
<p>Pour un salarié du privé, la cotisation retraite passe de ${aujourdHui} du
salaire brut, employeur compris, à ${impose} : ${taux} pour la retraite de tous,
${capitalise} épargnés à votre nom. <strong>Les ${volontaire} d'écart vous
reviennent en salaire</strong>${csg}. Libre à vous d'épargner aussi ces
${volontaire} : ${simulateur} montre ce qu'ils vous rapporteraient, et ce qu'il
vous reste alors chaque mois.</p>${programmeRestitution(contexte)}`,
    "les-impots"],
    ["Et les petites retraites ?", `
<p>Les quatre minimums d'aujourd'hui sont remplacés par <strong>une garantie
unique, calculée pour chacun</strong>, sans regarder les ressources du
conjoint : ${seul} par mois pour une personne seule, ${garantie} chacun en
couple, à partir de ${age} ans, payés par l'impôt. C'est une avance, reprise sur
la succession sans que les héritiers paient jamais de leur poche.</p>
${programmeGarantie(contexte)}`, "le-plancher"],
    ["Et si je meurs ? Et mon conjoint ?", `
<p>Si vous mourez avant votre retraite, <strong>le capital de votre épargne
retraite revient à vos héritiers</strong>, en entier. La pension de
répartition, elle, s'éteint avec vous, et notre système ne sert pas de pension
de réversion : chacun reçoit ce qu'il a cotisé. Pour un conjoint survivant aux
ressources modestes, c'est la garantie vieillesse qui prend le relais.
${veuve}.</p>`, ""],
    ["Mon argent sera-t-il placé en Bourse ?", `
<p><strong>Non.</strong> La retraite reste une retraite par répartition : les
cotisations de l'année paient les pensions de l'année, et rien n'est placé.
Seule l'épargne à votre nom l'est (${capitalise}, et ce que vous y ajoutez), sur
des titres d'État parmi les mieux notés de la zone euro, gardés jusqu'à leur
échéance : aucune action, aucun pari.</p>
${programmeCapitalisation(contexte)}`, "la-part-capitalisee"],
    // Ce que l'État cotisera se disait deux fois : ici, et sous la fiche de
    // paie, à la suite des impôts supprimés. Il ne se dit plus qu'ici, où le
    // lecteur le cherche (action 173, étape 3).
    ["Et les fonctionnaires, les régimes spéciaux ?", `
<p>Ils rejoignent le même compte, au même taux que tout le monde :
<strong>à cotisation égale, pension égale</strong>, quel que soit le statut, et
les barèmes propres à chaque régime disparaissent.
<strong>Les employeurs publics suivent la même règle.</strong> L'État verse
aujourd'hui pour ses fonctionnaires un taux qui n'est pas un prix du travail,
mais le solde qui équilibre leur régime ; il cotisera ${taux} comme tout
employeur. Il gardera ce qu'il payait pour des départs anticipés, qui
disparaissent ; du reste de ce qu'il cesse de verser, la moitié ira au
traitement de ses agents, l'autre moitié aux pensions déjà promises, qui
restent dues. C'est la seule augmentation de traitement que ce programme
contienne, et elle n'est pas petite.</p>`, ""],
    ["Comment passe-t-on d'un système à l'autre ?",
      programmeTransition(contexte), "la-transition"],
    ["Combien cela coûte-t-il, et qui paie ?", `
<p>${quiPaie}</p>
${programmeBlocages(contexte)}`, "les-blocages"],
    ["Ces chiffres sont-ils fiables ?", `
<p>Ils viennent des institutions publiques (INSEE, Conseil d'orientation des
retraites, caisses de retraite), et un programme les recontrôle contre leur
source. Le modèle est public : chacun peut le relire et le refaire tourner. Il
ne vaut pas relevé de carrière pour autant : pour vos droits, seule votre
caisse fait foi, sur <a href="https://www.info-retraite.fr/">info-retraite.fr</a>.
${sources}.</p>
${programmeSignature()}`, "tout-verifier"],
  ];
  return "<h2>Vos questions</h2>\n" + questions
    .map(([question, reponse, identifiant]) => g.depliant(question, reponse, identifiant))
    .join("\n");
}

/**
 * En quoi le compte notionnel est plus juste, entre métiers et entre âges.
 *
 * Deux questions qu'on pose toujours, et dont les réponses tiennent chacune en
 * quatre lignes. Elles sont rangées ensemble, sous « Pourquoi changer de
 * système ? », parce qu'elles se répondent : l'une regarde deux carrières de
 * la même génération, l'autre deux générations de la même carrière.
 */
function programmeJustice() {
  return `
<h3>En quoi ce serait plus juste</h3>
<h4>Entre deux personnes</h4>
<ul class="serree">
  <li><strong>À cotisation égale, pension égale.</strong> Un fonctionnaire, un
  artisan et un salarié qui versent la même somme acquièrent le même droit. Les
  barèmes propres à chaque régime disparaissent, et avec eux les comparaisons que
  personne ne sait trancher.</li>
  <li><strong>Une carrière hachée n'est plus punie deux fois.</strong>
  Aujourd'hui, une interruption fait perdre des trimestres, donc le taux plein,
  donc une décote qui s'applique à toute la pension. Avec un compte,
  elle fait perdre les cotisations de ces années-là, et rien de plus.</li>
  <li><strong>La solidarité devient visible.</strong> Ce que la collectivité
  ajoute ne se cache plus dans un barème : c'est une allocation votée, chiffrée
  et financée par l'impôt.</li>
</ul>

<h4>Entre deux générations</h4>
<p>C'est ce que le système actuel tient le plus mal : une pension y est promise
par une règle et payée par la génération suivante, la règle change quand le
compte n'y est pas, et ce qu'un euro cotisé rapporte dépend ainsi de l'année de
naissance, sans que personne ne l'ait voté.</p>
<ul class="serree">
  <li><strong>Chacun est divisé par sa propre espérance de vie.</strong> Vivre
  plus longtemps étale le même capital sur plus d'années, au lieu d'envoyer la
  facture à la génération d'après.</li>
  <li><strong>Le taux ne bouge pas.</strong> Fixé une fois, il retire aux actifs
  d'aujourd'hui le moyen de s'accorder des droits que les actifs de demain
  devraient financer.</li>
  <li><strong>L'écart se solde chaque année</strong>, au lieu de s'accumuler en
  silence jusqu'à la réforme suivante.</li>
</ul>`;
}

/**
 * Le plancher, et le seul changement qui compte : il regarde une personne.
 *
 * Le tableau fait le travail que trois paragraphes faisaient mal. Quatre
 * couples, deux colonnes : ce que l'ASPA sert aujourd'hui, ce que la garantie
 * servirait. La ligne « 300 € et 1 500 € » dit tout.
 */
/**
 * Le taux de cotisation retraite d'aujourd'hui, parts salariale et patronale
 * additionnées — la base sur laquelle les 18 % de la proposition se comparent.
 * Ce n'est pas une moyenne inter-régimes : c'est le total du CAS LE PLUS
 * COURANT, un salarié non cadre du privé sous le plafond, décomposé ainsi :
 *
 *     retraite de base plafonnée       6,90 %  +  8,55 %  = 15,45 %
 *     retraite de base déplafonnée     0,40 %  +  2,11 %  =  2,51 %
 *     Agirc-Arrco tranche 1            3,15 %  +  4,72 %  =  7,87 %
 *     CEG                              0,86 %  +  1,29 %  =  2,15 %
 *     -------------------------------------------------------------
 *     total                           11,31 %  + 16,67 %  = 27,98 %
 *
 * Les pages arrondissent à 28 %, 11,3 % et 16,7 %. Tout autre statut cotise
 * autrement, et c'est dit partout où le chiffre paraît : « pour un salarié du
 * privé », jamais « en moyenne ».
 */
export const TAUX_ACTUEL_SALARIAL = 0.1131;
export const TAUX_ACTUEL_PATRONAL = 0.1667;
export const TAUX_ACTUEL_TOTAL = TAUX_ACTUEL_SALARIAL + TAUX_ACTUEL_PATRONAL;

/** L'âge d'ouverture de la garantie, celui de l'ASPA. */
const AGE_OUVERTURE_GARANTIE = 65;

/**
 * Les six arguments du programme, pour tous les électeurs : six cartes, trois
 * par deux au large, au gabarit des chiffres clés du site du parti — la valeur,
 * le libellé en gras, le détail (le propriétaire, 9 novembre 2026, action 189,
 * étape 5). Ils étaient une pile de six lignes numérotées.
 *
 * C'est la section qui porte le message, et elle a mis quatre états à le
 * porter. D'abord quatre chiffres nus, qu'on lisait comme des statistiques
 * orphelines ; puis les mêmes sous un titre, qui redisait ce que le titre de la
 * page disait déjà ; puis quatre engagements numérotés, sur trois niveaux nets,
 * dont deux parlaient de taux (« 18 % + 5 % », « 100 % ») ; enfin ces six
 * arguments, que le propriétaire a arrêtés le 9 novembre 2026, une
 * information à la fois et sans mot de spécialiste : « On est trop technique,
 * trop long, trop nerd. Il faut quelque chose qui donne envie à tous les
 * électeurs » (action 189, étape 2).
 *
 * Chacun dit sa condition quand il en a une, parce qu'une promesse fausse un
 * jour est celle qu'on opposerait au programme. La part placée ne revient aux
 * héritiers qu'avant la retraite : ensuite, elle est une rente. La même règle
 * vaut dès la bascule pour le COMPTE, la complémentaire du privé gardant la
 * sienne jusqu'à son intégration (décisions 40, 43 et 48). Le plancher est
 * une avance reprise sur la succession : son lien ouvre la réponse qui le dit.
 * « Une réforme tous les cinq ans » n'avait pas de source, et le tableau de la
 * même page en compte une tous les huit ans : « des réformes à répétition ».
 * Rien n'y promet qu'une pension ne baisse jamais (décision 11).
 *
 * Les trois niveaux restent le fond de l'affaire. Le REPÈRE en or attire
 * l'œil ; la PROMESSE en serif porte le message ; le DÉTAIL, plus discret,
 * répond à celui qui veut savoir comment, et manque quand il n'y a rien à
 * ajouter. Dans chaque ligne, un passage en or au plus, doublé d'un
 * demi-gras, pour survivre en niveaux de gris comme en daltonisme.
 *
 * Les valeurs sont celles du MODÈLE, et non des nombres écrits ici : changer
 * `garantie_vieillesse_mensuelle` change la page.
 */
function engagements(contexte) {
  const base = contexte.base;
  const capitalise = g.pourcentage(base.taux_capitalisation_obligatoire, false, 0);
  const garantie = base.garantie_vieillesse_mensuelle;
  const isolement = base.allocation_isolement_mensuelle;
  // Seul : la garantie plus l'allocation d'isolement. En couple : la garantie
  // pour chacun, et rien de plus — l'isolement ne se verse qu'à qui vit seul.
  const seul = g.euros(garantie + isolement);
  const chacun = g.euros(garantie);
  // L'avance reprise sur la succession se dit un clic plus loin, dans la
  // réponse à « Et les petites retraites ? », que le routeur ouvre.
  const finance = `<a href="${g.lien("/", "le-plancher")}" data-vers="le-plancher">`
    + "Comment il est financé</a>";

  const lignes = [
    ["1 compte",
      'à votre nom, <strong class="cle-texte">en euros</strong>.',
      'Vous voyez <strong class="cle-texte">votre solde comme sur un relevé '
      + "bancaire</strong>."],
    [capitalise,
      'de votre salaire, <strong class="cle-texte">placés à votre nom</strong>.',
      "Cette part vous appartient : si vous décédez avant votre retraite, "
      + '<strong class="cle-texte">elle revient à vos héritiers</strong>.'],
    [seul,
      "par mois au minimum pour qui vit seul, "
      + `<strong class="cle-texte euros">${chacun}</strong> chacun en couple.`,
      `Dès ${AGE_OUVERTURE_GARANTIE} ans, <strong class="cle-texte">pour chacun, `
      + "sans regarder les revenus du conjoint</strong>. " + finance],
    ["Vos enfants",
      'et petits-enfants <strong class="cle-texte">auront leur retraite</strong>.',
      "Leur cotisation ne montera pas, et la même règle fera leur pension."],
    ["1 règle",
      '<strong class="cle-texte">fixée une fois pour toutes</strong>, plutôt que '
      + "des réformes à répétition.",
      ""],
    ["1\u202f€",
      'cotisé, <strong class="cle-texte">les mêmes droits pour tous</strong>.',
      `Cheminot ou salarié du privé : dès ${base.annee_bascule}, le même compte, `
      + "à la même règle."],
  ];
  const corps = lignes.map(([chiffre, promesse, detail]) => (
    `<div class="engagement"><div class="chiffre">${chiffre}</div>`
    + `<div class="promesse">${promesse}</div>`
    + (detail ? `<div class="detail">${detail}</div>` : "") + "</div>"
  )).join("");
  return '<section class="engagements" aria-label="Six arguments">'
    + `<div class="grille">${corps}</div></section>`;
}

/**
 * Le formulaire court de l'accueil : quatre champs, et « Calculer ».
 *
 * Le site est un simulateur, et rien du premier écran ne le disait : le mot
 * n'était que dans un onglet, et le seul bouton arrivait au troisième écran —
 * au cinquième sur un téléphone. Il est venu SOUS LE TITRE, sur le panneau
 * crème, avant même les engagements : la preuve à hauteur de la promesse.
 * Depuis le 9 novembre 2026, il suit les six arguments, que l'électeur lit
 * d'abord (action 189, étape 2).
 *
 * Quatre champs et non douze. Ce sont ceux qui suffisent à une carrière
 * ordinaire ; la page Simuler porte le formulaire entier, et le lien y mène
 * pour une carrière hachée. Les noms des champs sont exactement ceux du grand
 * formulaire (`naissance`, `debut`, `statut`, `liquidation`), parce que c'est
 * la même adresse qui les reçoit — et que l'écoute de soumission du routeur
 * lit l'`action`, sans rien savoir du formulaire.
 *
 * `vers` est la page qui reçoit la saisie : l'accueil renvoie au simulateur,
 * la page Trajectoire se renvoie à elle-même.
 */
export function simulateurCourt(contexte, vers = "/simuler") {
  const saisie = new Saisie();
  const affiliations = contexte.simulateur().affiliations;
  const champs = [
    g.champDate("naissance", "Date de naissance", saisie.naissanceIso,
      "seul le mois compte", saisie.naissanceEnClair,
      { min: `${NAISSANCE_MINIMALE}-01-01`, max: `${NAISSANCE_MAXIMALE}-12-31`,
        autocomplete: "bday" }),
    // Les bornes d'âge voyagent avec les dates, comme dans le formulaire
    // entier : le script de la page déplace les bornes du calendrier quand la
    // naissance change. Sans elles, ces bornes restaient celles d'un assuré né
    // en 1975, et une naissance en 1990 rendait le départ à 64 ans
    // impossible à envoyer.
    g.champDate("debut", "Début de carrière", saisie.jourDe(saisie.debut),
      "le premier mois cotisé", saisie.calculDe(saisie.debut),
      { min: saisie.jourDe(AGE_DEBUT_MINIMAL),
        max: saisie.jourDe(AGE_DEBUT_MAXIMAL),
        data_age_min: String(AGE_DEBUT_MINIMAL),
        data_age_max: String(AGE_DEBUT_MAXIMAL) }),
    // Une ligne d'aide, comme sous chaque date : sans elle, l'étiquette était
    // plus courte d'une ligne et le menu partait plus bas que les champs
    // voisins.
    g.liste("statut", "Statut",
      optionsStatuts(affiliations, saisie.dateDe(saisie.debut)),
      saisie.statut, "celui du premier emploi"),
    g.champDate("liquidation", "Départ souhaité",
      saisie.jourDe(saisie.liquidation), "effectif, ou souhaité",
      saisie.calculDe(saisie.liquidation),
      { min: saisie.jourDe(AGE_LIQUIDATION_MINIMAL),
        max: saisie.jourDe(AGE_LIQUIDATION_MAXIMAL),
        data_age_min: String(AGE_LIQUIDATION_MINIMAL),
        data_age_max: String(AGE_LIQUIDATION_MAXIMAL) }),
  ].join("");
  return `
<form class="creme simulateur-court" method="get" action="${g.route(vers)}">
  <div class="tete">
    <h2 class="serif">Et vous, ça donne combien&nbsp;?</h2>
    <span class="etiquette">Le simulateur</span>
  </div>
  <div class="grille">${champs}
    <div class="action"><button type="submit">Calculer →</button></div>
  </div>
  <p class="discret" style="margin:1rem 0 0">Quatre montants côte à côte :
  les règles d'aujourd'hui, et les nôtres. Tout se calcule dans votre
  navigateur, rien n'est envoyé.</p>
</form>`;
}

/** Les foyers du tableau de l'accueil : les pensions mensuelles de chacun. */
export const FOYERS_GARANTIE = [[300, 300], [300, 1500], [900, 900], [300, 5000], [300]];

/**
 * Ce que le plancher individualisé change, en cinq lignes : l'argument le
 * plus immédiatement parlant du site, en haut de l'accueil, et non plus dans
 * un dépliant après trois tableaux denses.
 *
 * LES DEUX COLONNES SONT CALCULÉES. L'ASPA sur ses deux barèmes lus — une
 * personne seule, un couple d'allocataires —, la garantie sur ses deux
 * montants. Jusqu'au 23 septembre 2026, la première colonne recopiait la
 * seconde appliquée au foyer : elle cachait qu'un couple à 300 et 300 euros
 * reçoit aujourd'hui 1 020 euros et en recevrait 1 000, et qu'une personne
 * seule à 300 euros en reçoit 744 et en recevrait 750. La garantie est
 * dégressive (décision 100) : la colonne applique le barème du moteur, et un
 * couple à 900 et 900 euros y reçoit 300 euros, 150 chacun.
 */
export function tableauGarantie(contexte) {
  const base = contexte.base;
  const annee = base.annee_euros_garantie_vieillesse;
  const minimum = contexte.simulateur().scenarioActuel.minimumVieillesse;
  const seul = minimum.plafond(annee)[0] / 12;
  const couple = minimum.plafondCouple(annee)[0] / 12;
  const plancher = base.garantie_vieillesse_mensuelle;
  const isolement = base.allocation_isolement_mensuelle;
  const somme = (pensions) => pensions.reduce((total, p) => total + p, 0);
  const aspa = (pensions) => Math.max(
    0, (pensions.length === 1 ? seul : couple) - somme(pensions));
  const forme = formeGarantie(base);
  const garantie = (pensions) => (pensions.length === 1
    ? forme.complement(plancher + isolement, pensions[0])
    : somme(pensions.map((p) => forme.complement(plancher, p))));
  const libelle = (pensions) => (pensions.length === 1
    ? `Personne seule, ${g.euros(pensions[0])}`
    : `${g.euros(pensions[0])} et ${g.euros(pensions[1])}`);
  return g.tableau(
    ["Pensions des deux personnes", `Aujourd'hui (ASPA ${annee})`, "Avec la garantie"],
    FOYERS_GARANTIE.map((foyer) => [
      libelle(foyer), g.euros(aspa(foyer)), g.euros(garantie(foyer))]),
    ["", "nombre", "nombre"],
    "Ce que le plancher individualisé change, par mois",
    true,
  );
}

function programmeGarantie(contexte) {
  const base = contexte.base;
  const plancherSeul = base.garantie_vieillesse_mensuelle
    + base.allocation_isolement_mensuelle;
  // Qui vit sous ce plancher aujourd'hui, femmes et hommes à part : la
  // distribution de l'EIR, sans rien emprunter au modèle. Et qui vit seul
  // après 65 ans, lu au recensement.
  const simulateur = contexte.simulateur();
  const distribution = simulateur.distribution;
  const millesime = distribution.millesime;
  const versEnquete = simulateur.macro.coefficientPrix(
    base.annee_euros_garantie_vieillesse, millesime,
  );
  const sousPlancher = {};
  for (const sexe of ["F", "H"]) {
    sousPlancher[sexe] = coutGarantie(
      new DistributionPensions(contexte.paquet, sexe), 1.0,
      plancherSeul * versEnquete, 1.0,
    );
  }
  const couple = simulateur.vieEnCouple;
  return `
<h3>Le plancher, et ce qu'il change pour les petites pensions</h3>
<p>Le système actuel superpose l'ASPA, le minimum contributif, le minimum
garanti de la fonction publique, l'assurance vieillesse des parents au foyer,
les majorations de durée et la majoration pour trois enfants, chacun avec son
barème, son âge et sa condition : toute pension modeste en devient impossible
à prévoir.</p>
<p>Nous les remplaçons par <strong>une seule prestation</strong>,
<strong>individualisée</strong>, en euros de
${base.annee_euros_garantie_vieillesse} revalorisés sur les prix, et
dégressive : au-delà de ${formeGarantie(base).partTexte} du plancher, chaque
euro de pension ne lui retire que ${formeGarantie(base).tauxTexte}.</p>
<p><strong>Une avance, pas un don.</strong> Ce que la garantie verse est une
créance de l'État, qui porte intérêt au taux auquel il emprunte, pour que les
finances publiques n'y perdent rien, et qui est <strong>reprise sur la
succession dès le premier euro</strong>, là où l'ASPA n'est récupérée
qu'au-delà d'un seuil d'actif net. Quatre règles l'encadrent :</p>
<ul class="serree">
  <li>elle ne s'exerce que sur ce que la succession contient : les héritiers
  ne paient jamais de leur poche, et l'impôt ne finance que ce que l'actif ne
  couvre pas ;</li>
  <li>le logement est repris comme le reste, mais la reprise attend le décès
  du conjoint survivant qui l'occupe, les intérêts courant entre-temps ;</li>
  <li>les donations des dix ans qui précèdent la garantie, ou faites depuis,
  sont réintégrées, comme l'aide sociale départementale le fait déjà : la
  créance se poursuit contre le donataire, à hauteur de ce qu'il a reçu ; de
  même les primes d'assurance-vie de cette période, contre leur bénéficiaire,
  pour qu'un placement fait à soixante ans ne mette pas l'épargne hors
  d'atteinte ;</li>
  <li>la créance est garantie par une hypothèque légale inscrite dès le
  premier versement, de sorte qu'un bien donné la porte avec lui.</li>
</ul>
<p>Elle est servie d'office, sans demande, et se refuse : personne ne se voit
imposer une dette, et qui préfère transmettre peut y renoncer. Le programme
chiffre son coût sur tous les ayants droit ; la DREES observe qu'une personne
seule éligible sur deux ne réclame pas l'ASPA.</p>
<p>Le 11 juin 2026, l'Assemblée nationale a voté, sans une voix contre, <a
href="https://www.assemblee-nationale.fr/dyn/17/textes/l17t0308_texte-adopte-seance">la
fin de la récupération de l'ASPA sur succession</a>, remplacée par une baisse
forfaitaire de l'allocation pour qui est propriétaire de son logement ou logé
gratuitement : la crainte de cette récupération détourne de l'ASPA une partie
de ceux qui y ont droit. Nous faisons l'inverse, parce que la garantie est
payée par l'impôt de tous, y compris de ceux qui n'auront rien à transmettre :
<strong>la collectivité doit à chacun un minimum de son vivant, et rien à ses
héritiers.</strong></p>
<h3>Le minimum vieillesse est d'abord une affaire de femmes</h3>
<p>L'échantillon interrégimes de retraités de la DREES le mesure, sur les
pensions de droit direct de ${millesime} :</p>
${g.tableau(
    ["Retraités", "Pension sous le plancher", "Ce qui leur manque, en moyenne"],
    [["Femmes", g.pourcentage(sousPlancher.F.partBeneficiaires, false, 0),
      `${g.euros(sousPlancher.F.complementMoyenMensuel / versEnquete)} par mois`],
    ["Hommes", g.pourcentage(sousPlancher.H.partBeneficiaires, false, 0),
      `${g.euros(sousPlancher.H.complementMoyenMensuel / versEnquete)} par mois`]],
    ["", "nombre", "nombre"],
    `Pensions de droit direct sous ${g.euros(plancherSeul)} par mois, `
      + `retraités de ${millesime}`,
    true,
  )}
<p>Deux femmes retraitées sur cinq touchent aujourd'hui moins que ce plancher,
contre moins d'un homme sur cinq : carrières interrompues, temps partiels,
salaires plus bas. La dernière colonne se lit aussi : l'homme qui tombe sous
le plancher tombe en général plus bas, mais ce sont de rares carrières très
courtes ; chez les femmes, c'est la règle plutôt que l'accident. La même
inégalité se retrouve à la fin de la vie : au recensement de ${couple.annee},
${g.pourcentage(couple.part(65, "F"), false, 0)} des femmes de 65 ans vivent en
couple, ${g.pourcentage(couple.part(85, "F"), false, 0)} à 85 ans, quand
${g.pourcentage(couple.part(85, "H"), false, 0)} des hommes du même âge vivent
encore avec quelqu'un. Les femmes vivent plus longtemps, épousent des hommes
plus âgés, et finissent seules : la <strong>veuve pauvre</strong> est la
figure centrale de ce dispositif, hier comme demain.</p>

<h3 id="la-veuve" tabindex="-1">Ce que cela change pour une veuve, et pour ses
enfants</h3>
<p>Disons-le sans détour : c'est le point où notre proposition prend le plus.
Aujourd'hui, une veuve touche une <strong>pension de réversion</strong> : une
part de la pension de son mari, jusqu'à sa mort, qu'elle ne rembourse jamais
et qui ne touche pas à ce que ses enfants hériteront. <strong>Notre système ne
sert aucune réversion</strong> : chacun reçoit ce qu'il a cotisé, et rien de
plus. Pour une femme dont la pension propre est petite, la garantie en prend
la place.</p>
<p>Or cette garantie est une avance : la créance s'accumule tant que la veuve
vit seule, et se reprend à sa mort sur la succession, qui porte le patrimoine
du couple, et souvent aussi l'avance de son mari, laissée courir jusque-là. <a
href="${g.lien("/cout")}">La page Coût</a> chiffre ce que cela donne : les
bénéficiaires de la garantie sont aux deux tiers des femmes, une succession
porte en moyenne plus d'une avance, et quand le patrimoine est une maison
modeste, l'héritage y passe en entier. Les héritiers ne paient jamais de leur
poche ; mais ils héritent souvent de rien.</p>
<p>C'est un choix, et nous l'assumons : un minimum garanti à chacun de son
vivant, financé d'abord par ce qu'il laisse derrière lui, avant de l'être par
le contribuable.</p>

<p>Le tableau du haut de page le montre : c'est le changement d'assiette, du
foyer à la personne, plus que le montant, qui fait la différence pour les
femmes aux pensions les plus faibles.
<a href="${g.lien("/cout")}">Ce qu'elle coûterait</a> est calculé sur la
distribution réelle des pensions, non sur des cas types.</p>`;
}

/**
 * La part capitalisée, expliquée à qui n'a pas ouvert la page Méthode.
 *
 * Trois questions et trois seulement : ce que c'est, ce que cela change pour
 * celui qui cotise, et ce que cela ne fait pas. Le détail — la courbe des
 * taux, l'échelle de maturités, le barème de frais — est sur la page Méthode ;
 * ici, on répond à « qu'est-ce que ça me fait ? ».
 */
function programmeCapitalisation(contexte) {
  const base = contexte.base;
  const taux = g.pourcentage(base.taux_capitalisation_obligatoire, false, 0);
  const volontaire = g.pourcentage(base.taux_capitalisation_volontaire, false, 0);
  const repartition_ = g.pourcentage(base.taux_cotisation_liberal, false, 0);
  const impose_ = g.pourcentage(
    base.taux_cotisation_liberal + base.taux_capitalisation_obligatoire, false, 0,
  );
  const propose = g.pourcentage(tauxRetraitePropose(base), false, 0);
  // LE TITRE SÉPARE CE QUI EST IMPOSÉ DE CE QUI EST LIBRE. Il disait « 10 % qui
  // vous appartiennent », sous une réponse qui venait de dire « 5 %, et ce que
  // vous y ajoutez » et à côté des « 18 % + 5 % » de la carte : deux chiffres
  // pour une même chose, qu'un nouveau venu ne réconciliait pas
  // (23 septembre 2026).
  const libre = base.taux_capitalisation_volontaire > 0
    ? `, et ${volontaire} de plus si vous le voulez` : "";
  return `
<h3>La part capitalisée : ${taux} obligatoires${libre}</h3>
<p>À compter de ${base.annee_bascule}, ${taux} de votre rémunération
sont prélevés <strong>en plus</strong> des ${repartition_} de la répartition, et
placés à votre nom dans un plan d'épargne retraite, l'enveloppe que des
millions de Français détiennent déjà, sans passer par le compte notionnel. Les
années d'avant gardent leurs taux, et qui a déjà liquidé ne cotise rien.</p>
<p><strong>À ces ${taux} s'ajoutent ${volontaire} que personne ne vous
impose.</strong> Le système actuel prélève
${g.pourcentage(TAUX_ACTUEL_TOTAL, false, 0)} de la rémunération d'un salarié
du privé pour la retraite ; ${repartition_} et ${taux} en font ${impose_}, et la
proposition vous rend donc les cinq points qui restent. Le site suppose que vous
les remettez au même endroit, sur le même compte, aux mêmes conditions : votre
effort revient alors à ${propose}, c'est-à-dire à ce qu'il est déjà aujourd'hui,
et les deux systèmes se comparent enfin <strong>à prix égal</strong>. Vous êtes
libre de ne pas le faire : les montants du simulateur disent aussi ce que vous
toucheriez sans.</p>
<ul class="serree">
  <li><strong>Il vous appartient.</strong> Si vous mourez avant d'avoir liquidé,
  il revient en entier à vos héritiers.</li>
  <li><strong>Il ne sort qu'à la retraite.</strong> Ni achat de résidence
  principale, ni sortie anticipée : l'argent n'en sort qu'en rente viagère, ou
  par l'héritage, pour les ${taux} obligatoires comme pour les ${volontaire} que
  vous ajoutez.</li>
  <li><strong>Il est placé sans risque.</strong> L'échéance des titres est
  longue tant que la retraite est loin, courte à l'approche du départ.</li>
  <li><strong>Il ne remplace rien.</strong> La retraite par répartition reste ce
  qu'elle est, et le compte notionnel la calcule sans regarder ce capital. Les
  deux montants sont affichés côte à côte, jamais confondus.</li>
</ul>
<p>L'enveloppe prélève des frais : le simulateur les montre euro par euro, avec
le rendement qui reste, et la page <a href="${g.lien("/methode")}">Méthode</a>
dit à quels taux l'argent est placé, d'où ils viennent et ce qu'ils
supposent.</p>`;
}

/** Les six étapes, et l'année où chacune produit son effet. */
function programmeTransition(contexte) {
  const base = contexte.base;
  const fusionne = contexte.simulateur().regimeFusionne;
  const etapes = g.tableau(
    ["Étape", "Ce qu'elle fait"],
    [
      ["1. Le compte unique",
        "Ce que chacun a cotisé est rassemblé sur un compte unique et "
        + "converti en euros. Les régimes continuent de liquider selon leurs "
        + "règles : rien ne change encore pour personne, mais le relevé de "
        + "carrière devient lisible. Les données existent déjà."],
      [`2. La bascule (${base.annee_bascule})`,
        "Chaque carrière est recalculée depuis sa première cotisation, "
        + "y compris celles dont la pension est déjà liquidée : le compte "
        + "notionnel remplace la pension du droit en vigueur, et ce qui "
        + "n'a pas été cotisé n'est plus servi. Les régimes fusionnent en "
        + "un seul."],
      ["3. Le taux unique",
        "Toute cotisation postérieure à la bascule est prélevée à "
        + `${g.pourcentage(base.taux_cotisation_liberal, false, 0)} de la `
        + "rémunération, parts salariale et patronale additionnées, quel que "
        + "soit le statut. Les taux qui dépassaient ce niveau baissent, ceux "
        + "qui restaient en deçà montent."],
      ["4. La garantie vieillesse",
        "Elle est le seul plancher du système, et remplace le jour de "
        + "la bascule les quatre d'aujourd'hui : l'ASPA, le minimum "
        + "contributif, le minimum garanti de la fonction publique et la "
        + "pension majorée de référence. Elle passe au budget de l'État, "
        + "et aucun minimum ne se calcule plus dans le barème de la "
        + "pension."],
      ["5. Le pilotage",
        "Le chiffre qui ramène l'année à zéro est publié et appliqué "
        + "chaque année. C'est ce qui remplace les réformes."],
      ["6. Le régime de croisière",
        "La dernière pension dont une part des cotisations a été versée "
        + "aux anciens taux est liquidée une quarantaine d'années après la "
        + "bascule. D'ici là, chaque compte porte des années cotisées aux "
        + "taux réels de son régime et des années au taux unique."],
    ],
    ["", "texte"],
    "Du système actuel au régime unique",
    true,
  );
  return `
<p>La bascule recalcule tout, depuis la première cotisation.</p>
${etapes}
<p>Après la bascule, un seul régime : départ possible à
${age(fusionne.age_ouverture)}, assiette déplafonnée, même taux pour tous.</p>`;
}


/**
 * Les impôts que la proposition supprime, et où va l'argent.
 *
 * C'est la question que personne ne pose et que tout le monde devrait poser :
 * la proposition cesse d'affecter à la retraite une part importante des
 * ressources du système, et il faut dire ce qu'elles deviennent. Sans cela, le lecteur
 * suppose — à raison — qu'elles vont combler un déficit. La section se tait
 * quand le partage vaut zéro.
 */
function programmeRestitution(contexte) {
  const base = contexte.base;
  const restitution = contexte.restitution();
  if (!restitution || restitution.partRendue <= 0) {
    return "";
  }
  const comptes = contexte.comptes();
  const annee = base.annee_bascule;
  const part = restitution.annuelle(annee);
  if (part.posteAbandonne <= 0) {
    return "";
  }
  // La règle de tout le site : le PIB de l'année s'il est publié, celui de la
  // dernière année publiée sinon.
  const pib = pibDeConversion(comptes, annee);
  const poids = comptes.part("impots_et_taxes", annee);
  // Une fois la TVA gardée et la CTA mises à part, le reste n'est plus un
  // nombre rond : la décimale garde les deux moitiés égales à leur somme.
  const horsPartage = part.tvaGardee + part.ctaSupprimee;
  const precision = horsPartage > 0 ? 1 : 0;
  // La TVA à taux unique prend leur place dans le financement de la retraite :
  // la phrase se tait quand elle n'est pas réformée.
  const tvaALeurPlace = base.taux_tva_liberal > 0.0
    ? " À leur place, la retraite reçoit la TVA à taux unique de "
      + `${pourcentageTva(base.taux_tva_liberal)} : un impôt sur la `
      + "consommation plutôt que sur les revenus, qui n'ouvre de droit à personne "
      + "lui non plus."
    : "";
  // Les deux recettes hors du travail des décisions 79 à 81 du programme : la
  // phrase se tait sous une variante qui renonce aux deux.
  const postes = contexte.cout().solde.annee(annee).postesRessources("notionnel_liberal");
  const horsDuTravail = postes.impots_lvt + postes.impots_tva_gardee > 0.0
    ? " Deux exceptions : sa part de TVA, gardée, et un point de taxe sur "
      + "la valeur du terrain."
    : "";
  return `
<h3>Les impôts que nous supprimons : ${milliards(part.rendu * pib, precision)} rendus aux
salaires</h3>
<p>La retraite est financée à ${g.pourcentage(poids, false, 0)} par des
<strong>impôts</strong> (${milliards((part.posteAbandonne + horsPartage) * pib, 0)} en
${annee}) qui n'ouvrent de droit à personne : un compte notionnel, qui ne rend
que ce qui a été cotisé, ne sait les porter au crédit de personne.
<strong>Nous cessons donc de les affecter à la retraite.</strong>${tvaALeurPlace}${horsDuTravail}</p>
<p><strong>Et nous ne les gardons pas.</strong> Laissée au budget, cette
recette${horsPartage > 0
    ? `, ${milliards(part.posteAbandonne * pib, 1)} une fois `
      + (part.ctaSupprimee > 0
        ? "mises à part la TVA gardée et la CTA, rendue sur les factures d'énergie,"
        : "mise à part la TVA gardée,")
    : ""} irait tout entière au déficit. Nous la partageons en deux :
<strong>${milliards(part.rendu * pib, precision)} rendus aux salaires</strong>, autant
pour <strong>éteindre de la dette</strong>.</p>
<ul class="serree">
  <li><strong>La taxe sur les salaires est supprimée</strong>, pour la part qui
  finance la retraite, ${g.pourcentage(0.5835, false, 2)} de son produit ; la
  paient les employeurs non assujettis à la TVA : hôpitaux, cliniques, banques,
  assurances, associations.</li>
  <li><strong>Le forfait social est supprimé</strong> : assis sur
  l'intéressement, la participation et l'épargne salariale, il va en entier à
  l'assurance vieillesse. Avec la taxe sur les salaires, cela fait
  ${milliards(part.supprimeSurLaRemuneration * pib, 0)}.</li>
  <li><strong>La CSG sur les revenus d'activité baisse de
  ${g.nombre(part.pointsCsg * 100, 2)} point</strong> : c'est le solde de ce que
  nous rendons, et l'assiette la plus large qui porte sur le travail.</li>
</ul>
<p>L'intuition dit le contraire, mais <strong>la CSG sur les revenus d'activité
ne finance aujourd'hui aucune retraite.</strong> Ses ${g.pourcentage(0.092)} vont
à la branche famille, à l'assurance maladie, à la dette sociale, à l'assurance
chômage et à l'autonomie : nous ne vous rendons pas une cotisation, nous
supprimons un impôt, avec de l'argent que la retraite n'encaisse plus.</p>`;
}


/**
 * Ce que la section des points de blocage CITE, à la précision où elle le
 * cite. La page d'accueil ne calcule rien : ces valeurs viennent de trois
 * scripts du dépôt — ``solde_fusion.py``, ``stock_age_legal.py``,
 * ``proposition_prospective.py`` —, de ``donnees/tva.py`` et du coût par
 * défaut, et chacune est RECALCULÉE par un test Python
 * (``test_solde_fusion.py``, ``test_stock_age_legal.py``,
 * ``test_proposition_prospective.py``, ``test_tva.py``), qui lit cette table
 * par ``web/site.py`` : un changement du modèle qui en déplace une fait échouer
 * la suite au lieu de laisser la page dire faux. Jusqu'au 23 septembre 2026
 * elles étaient écrites dans le texte, et quatre avaient vieilli sans que rien
 * ne le dise — un solde de −1,5 point, une dette de 103 % du PIB, un
 * coefficient de 0,92, une variante prospective à −3,9.
 *
 * Depuis le 17 octobre 2026, elles ne s'écrivent plus à la main :
 * ``scripts/mesures_accueil.py`` les refait comme leurs tests, et GitHub les
 * récrit à chaque fabrique, avant les témoins (action 163). Ce que les
 * commentaires ci-dessous racontent de leurs valeurs s'arrête à ce jour ;
 * l'histoire qui suit est celle que git garde.
 */
export const MESURES_BLOCAGES = {
  // solde_fusion.py, hypothèse A : le taux du régime unique du modèle, en %.
  taux_regime_unique: 26.4,
  // Le scénario 4 du modèle (`notionnel_retroactif_employeur`) sous A moins la
  // proposition, solde moyen 2026-2070, en points de PIB : ce que coûtent les
  // 18 %, l'âge légal de 65 ans de la proposition compris — il en rend un
  // demi-point.
  cout_18_pour_cent: 2.6,
  // Le coût par défaut : soldes moyens 2026-2070, dette et coefficient à
  // l'horizon, en points de PIB, en % du PIB et en valeur. Mesurés avec l'âge
  // légal de 65 ans et SANS TVA à taux unique : la proposition ne réforme plus
  // la TVA depuis le 24 septembre 2026. Avec une TVA (`tva_affectee`
  // positive), l'accueil lit ces mêmes clés autrement, une dette négative y
  // étant des réserves. Et le compte d'un agent de l'État ne reçoit, jusqu'à
  // la bascule, que la part « retraite seule » du taux que l'État verse — le
  // défaut depuis le même jour : sous le taux entier, la proposition était à
  // −0,9, 59 % et 0,85, et 1,03 en 2070. Le 7 octobre 2026, la moitié des
  // reportés en emploi, et non plus tous (action 138, étape 3), puis les
  // quotients projetés de l'INSEE au lieu de la loi de Gompertz-Makeham
  // (étape 7) les ont portés de −0,8, 49 %, 0,86 dans les années 2050 et 1,01
  // en 2070 à ce qui suit ; le coût des 18 %, de 2,0 à 2,2 points. Le même
  // soir, les minima des exploitants agricoles (étape 8), qui relèvent les
  // pensions du système actuel sur la grille, ont porté la dette de 62 à 60 %,
  // et le creux du coefficient de 0,84 à 0,85. Le 8 octobre, la bonification du
  // cinquième des militaires (étape 17), qui relève celle du cas type militaire,
  // l'a portée de 60 à 58 %, et le coefficient de 2070 de 1,00 à 1,01. Le
  // 12 octobre, le cas type militaire mis au militaire moyen du jaune
  // budgétaire (action 152, étape 1) a porté le solde de la proposition de
  // −0,9 à −0,8, sa dette de 58 à 56 %, et le coefficient de 2070 de 1,00 à
  // 1,01. Le 14 octobre, les fonctionnaires civils recalés sur les départs de
  // 2025 du jaune pensions (action 159, étape 5) — l'agent de la CNRACL parti
  // au taux plein et non plus à l'ouverture, les deux civils entrés tard dans
  // leur régime — l'ont reporté à −0,9, sa dette à 62 %, et le creux du
  // coefficient à 0,84. Le même jour, les revalorisations que le droit a
  // servies au système actuel, et non plus les prix (action 147, étape 19),
  // l'ont porté à −1,0 et sa dette à 69 %. Le 16 octobre, la CNRACL pesée
  // sur ses départs actifs et sédentaires (action 138, étape 3, cf48b45) l'a
  // porté à −1,1, sa dette à 77 %, le creux du coefficient à 0,83 et celui de
  // 2070 de 1,01 à 1,00 ; le coût des 18 %, de 2,2 à 2,3 points. Le même
  // jour, les civils de l'État pesés sur leurs départs actifs, super-actifs
  // et sédentaires (même étape) ont porté sa dette à 73 %, et le coût des
  // 18 % à 2,2 points.
  solde_moyen_proposition: 0.3,
  solde_moyen_actuel: -1.1,
  dette_2070_proposition: -10,
  dette_2070_actuel: 66,
  coefficient_minimum: 0.96,
  decennie_coefficient_minimum: 2020,
  coefficient_2070: 1.22,
  // donnees/tva.py : ce que la TVA à taux unique rapporte de plus que les
  // quatre taux d'aujourd'hui, en points de PIB ; zéro, la TVA n'étant pas
  // réformée.
  tva_affectee: 0.0,
  // cout.py : la part de TVA qui va déjà aux retraites, que la proposition
  // garde, et son point de taxe sur la valeur du terrain (décisions 79 à 81
  // du programme, au coût depuis le 9 novembre 2026), en points de PIB, en
  // moyenne sur 2026-2070. Avec elles, l'accueil dit un excédent et des
  // réserves quand les mesures les donnent, un déficit et une dette sinon.
  recettes_hors_travail: 1.6,
  // proposition_prospective.py : le solde moyen de la variante qui laisse le
  // stock intact, en points de PIB : −3,0 avant le 7 octobre 2026 (étapes 3
  // et 7 de l'action 138), −3,1 ensuite, −3,0 depuis le cas type militaire
  // du 12 octobre (action 152, étape 1), −3,1 depuis les fonctionnaires
  // civils recalés le 14 (action 159, étape 5), −3,2 depuis la CNRACL pesée
  // sur ses départs actifs et sédentaires le 16 (action 138, étape 3).
  solde_moyen_prospectif: -1.9,
  // stock_age_legal.py : ce que coûte le diviseur de l'âge de l'assuré au lieu
  // de celui de 65 ans, en points de PIB par an.
  cout_diviseur_age_legal: 0.2,
};

/**
 * Les points de blocage regardés avant de choisir, et ce qu'on en a fait.
 *
 * Les chiffres sont CITÉS, et la page le dit : ils viennent de trois scripts du
 * dépôt qui refont le solde sous d'autres régimes uniques, sous un autre
 * traitement du stock et sous une version prospective de la proposition —
 * vingt secondes de calcul chacun, et des points d'entrée que le portage ne
 * porte pas —, et du coût par défaut. La page d'accueil ne calcule rien, et
 * cette section pas davantage : elle cite `MESURES_BLOCAGES`, que des tests
 * recalculent.
 *
 * Les points de PIB mesurés sont dits aussi en milliards, au PIB de la
 * dernière année publiée — la règle de tout le site, `pibDeConversion`. Ce
 * n'est pas un calcul de plus : c'est la même mesure, dans l'unité où on la
 * lit.
 */
function programmeBlocages(contexte) {
  // Les points de PIB mesurés, dits aussi en milliards au PIB de la dernière
  // année publiée : la même mesure, dans l'unité où on la lit.
  const comptes = contexte.comptes();
  const auPibDe = `au PIB de ${comptes.pib.derniereAnnee}`;
  const m = MESURES_BLOCAGES;
  const md = (points) => pointsEnMilliards(comptes, Math.abs(points));
  const pt = (valeur, decimales = 1) => g.nombre(valeur, decimales).replace("-", "−");
  // « 1,9 point », « 2,2 points » : le pluriel à partir de deux.
  const accordPoint = (valeur) => (Math.abs(valeur) < 2 ? "point" : "points");
  // La TVA à taux unique, quand la proposition la porte : les mesures le
  // disent, et deux lignes en changent de lecture. Sans elle — le défaut
  // depuis le 24 septembre 2026, les quatre taux restant ceux d'aujourd'hui —,
  // le solde se lit contre celui du système actuel, et le pilotage revient au
  // coefficient d'équilibre.
  const avecTva = m.tva_affectee > 0.0;
  // Les deux recettes hors du travail de la proposition, quand elle les
  // porte : le solde et la dette se disent alors selon leur signe.
  const avecRecettes = !avecTva && m.recettes_hors_travail > 0.0;
  const soldeDeLaProposition = m.solde_moyen_proposition >= 0
    ? `dégage alors un excédent de ${pt(m.solde_moyen_proposition)} point par an`
    : `garde alors un déficit de ${pt(-m.solde_moyen_proposition)} point par an`;
  const reservesOuDette = m.dette_2070_proposition < 0
    ? `des réserves de ${pt(-m.dette_2070_proposition, 0)} % du PIB`
    : `une dette de ${pt(m.dette_2070_proposition, 0)} % du PIB`;
  const prospectif = "Le recalcul est maintenu. La version qui laisse le stock intact a été "
    + "chiffrée et écartée : "
    + (avecTva ? "même avec la TVA à taux unique, " : "")
    + `${pt(m.solde_moyen_prospectif)} ${accordPoint(m.solde_moyen_prospectif)} `
    + "de PIB par an en moyenne "
    + `jusqu'en 2070, un besoin de ${md(m.solde_moyen_prospectif)} par an `
    + `${auPibDe} : elle n'est pas finançable.`;
  const cout18 = `Face au taux d'aujourd'hui, ${pt(m.taux_regime_unique)} % part `
    + "patronale comprise, les 18 % coûtent "
    + `${pt(m.cout_18_pour_cent)} ${accordPoint(m.cout_18_pour_cent)} `
    + "de PIB par an sur 2026-2070, "
    + `${md(m.cout_18_pour_cent)} ${auPibDe}, sous les mêmes règles de `
    + "recette et l'âge légal de 65 ans compris.";
  const taux18 = avecTva
    ? [
      cout18 + " La TVA à taux unique rapporte "
        + `${pt(m.tva_affectee)} ${accordPoint(m.tva_affectee)} de PIB `
        + "par an de plus que les quatre "
        + `taux d'aujourd'hui, ${md(m.tva_affectee)}. Avec elle, la `
        + "proposition dégage en moyenne un excédent de "
        + `${pt(m.solde_moyen_proposition)} point par an quand le système `
        + `actuel accuse un déficit de ${pt(-m.solde_moyen_actuel)} point, `
        + `${md(m.solde_moyen_proposition)} par an contre `
        + `${md(m.solde_moyen_actuel)}, et elle aborde 2070 avec des réserves `
        + `de ${pt(-m.dette_2070_proposition, 0)} % du PIB quand il y porte `
        + `une dette de ${pt(m.dette_2070_actuel, 0)} %, `
        + `${md(m.dette_2070_proposition)} contre ${md(m.dette_2070_actuel)}.`,
      "Le prix d'un prélèvement plus bas est payé par la consommation plutôt "
        + "que par le travail, et il est écrit sur la page Coût plutôt que caché. "
        + "Le coefficient d'équilibre, que ces chiffres n'appliquent pas, ne "
        + `descend plus qu'à ${pt(m.coefficient_minimum, 2)} dans les années `
        + `${m.decennie_coefficient_minimum}, au pic du déficit, et monte à `
        + `${pt(m.coefficient_2070, 2)} en 2070 : la TVA tient lieu du `
        + "pilotage.",
    ]
    : avecRecettes ? [
      cout18 + " Deux recettes hors du travail en paient l'essentiel, "
        + `${pt(m.recettes_hors_travail)} `
        + `${accordPoint(m.recettes_hors_travail)} de PIB par an : la part de `
        + "TVA qui va déjà aux retraites et un point de taxe sur la valeur du "
        + `terrain. La proposition ${soldeDeLaProposition}, contre un déficit de `
        + `${pt(-m.solde_moyen_actuel)} pour le système actuel, et aborde 2070 `
        + `avec ${reservesOuDette}, contre une dette de `
        + `${pt(m.dette_2070_actuel, 0)} %.`,
      "Le coefficient "
        + "d'équilibre, que ces chiffres n'appliquent pas, descend à "
        + `${pt(m.coefficient_minimum, 2)} dans les années `
        + `${m.decennie_coefficient_minimum} et monte à `
        + `${pt(m.coefficient_2070, 2)} en 2070.`,
    ] : [
      cout18 + " Le solde de la proposition est de "
        + `${pt(m.solde_moyen_proposition)} point par an en moyenne contre `
        + `${pt(m.solde_moyen_actuel)} pour le système actuel, un besoin de `
        + `${md(m.solde_moyen_proposition)} par an contre `
        + `${md(m.solde_moyen_actuel)}, et la dette qu'elle accumule en 2070 `
        + `vaut ${pt(m.dette_2070_proposition, 0)} % du PIB contre `
        + `${pt(m.dette_2070_actuel, 0)} %, ${md(m.dette_2070_proposition)} `
        + `contre ${md(m.dette_2070_actuel)}.`,
      "C'est le prix d'un prélèvement plus bas, et il est écrit sur la page "
        + "Coût plutôt que caché. Le pilotage annuel, que ces chiffres "
        + "n'appliquent pas, est ce qui le tient : le coefficient d'équilibre "
        + `descend à ${pt(m.coefficient_minimum, 2)} dans les années `
        + `${m.decennie_coefficient_minimum} et revient à `
        + `${pt(m.coefficient_2070, 2)} en 2070.`,
    ];
  const points = g.tableau(
    ["Le point", "Ce que nous avons regardé", "Ce que nous en retenons"],
    [
      ["La fusion des régimes",
        "Quatre barèmes possibles pour le régime unique : le taux d'aujourd'hui "
        + "déplafonné, le statut du salarié du privé avec ses tranches, le régime "
        + "général seul, la moyenne des régimes. Un taux plus bas n'est pas plus "
        + "négociable, il est impayable : les pensions déjà acquises sont servies "
        + "avec moins de cotisations, et sous les deux derniers barèmes le déficit "
        + `dépasse cinq points de PIB par an de 2030 à 2040, plus de ${md(5)} `
        + `${auPibDe}.`,
        "Un régime unique se vote par une loi ordinaire : le projet de 2020 l'a "
        + "établi, et le Conseil d'État n'y a vu aucun obstacle de principe, ni "
        + "pour les fonctionnaires ni pour les complémentaires. Le taux, lui, est "
        + "le nôtre, et son coût est chiffré deux lignes plus bas."],
      ["Les pensions déjà servies, recalculées",
        "C'est le point que le juge constitutionnel regarderait en premier : une "
        + "pension liquidée est une situation acquise, et la loi qui la touche doit "
        + "le justifier et rester proportionnée. Nous ne retirons que ce qui n'a "
        + "pas été cotisé, l'indexation sur les prix est conservée, la garantie est "
        + "relevée dans le même texte. L'objection la plus forte, celle de l'assuré "
        + "parti à l'âge que sa loi lui ouvrait, a été chiffrée : lui prendre le "
        + "diviseur de 65 ans plutôt que celui de son âge coûte "
        + `${pt(m.cout_diviseur_age_legal)} point de PIB par an, `
        + `${md(m.cout_diviseur_age_legal)} ${auPibDe}, et plus rien à partir de 2060.`,
        prospectif],
      ["Le taux de 18 %", ...taux18],
      ["La garantie vieillesse",
        "Le préambule de 1946 garantit aux vieux travailleurs des moyens "
        + "convenables d'existence, et un compte purement contributif y répond mal.",
        "La garantie est relevée par rapport à l'ASPA, individualisée, et portée "
        + "dans la même loi que le régime : le juge lira les deux ensemble."],
      ["Le chemin législatif",
        "Une réforme systémique n'entre pas dans une loi de financement de la "
        + "sécurité sociale, où le Conseil constitutionnel écarte les cavaliers. Il "
        + "faut une loi ordinaire, une étude d'impact que le Conseil d'État lira "
        + "ligne à ligne, et une trajectoire qui s'explique devant la procédure "
        + "européenne pour déficit excessif.",
        "Nous publions l'étude d'impact avant le texte : c'est ce site, ses "
        + "réserves comprises."],
    ],
    ["", "texte", "texte"],
    "Cinq points de blocage, regardés avant de choisir",
    true,
  );
  // Une phrase d'entrée redisait le titre et la légende du tableau : partie
  // le 23 octobre 2026 (action 173, étape 3).
  return `
<h3>Ce qui pouvait nous arrêter, et ce que nous en avons fait</h3>
${points}
<p class="discret">Mesures de trois scripts du dépôt — le solde sous quatre régimes uniques, le stock à l'âge légal, la proposition prospective — et du coût par défaut. Cette page les cite sans les recalculer ; des tests le font à chaque modification du modèle, et la feuille de route du <a href="${g.DEPOT}/blob/main/docs/feuille_de_route.md">dépôt</a> les détaille, décision par décision.</p>`;
}
