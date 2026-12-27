/**
 * Préparer la chronologie (docs/architecture.md, § 7.2).
 *
 * La première des
 * quatre étapes qui construisent le relevé des droits. Ce que la saisie ne dit
 * pas, une présomption le pose, en son nom, sans jamais remplacer un fait
 * déclaré (§ 5.6). Son schéma est le contrat C.1
 * (`data/reference/etapes/preparer_la_chronologie.yaml`).
 */

import { premierDuMois } from "../axes.js";
import { MOIS_PAR_AN } from "../calendrier.js";
import { EMPLOI, completer, moisDe, naissance, periodes } from "../chronologie.js";

/** La fiche de l'âge d'où la SNCF et la RATP affilient leur agent, et ces deux régimes. */
export const FICHE_DE_L_AGE_D_AFFILIATION = "affiliation_a_dix_huit_ans_sncf_ratp";
const REGIMES_A_L_AGE = ["sncf", "ratp"];

/**
 * La chronologie complétée par les présomptions du paquet de données, ou par
 * celles que `presomptions` donne ({nom: {valeur}}).
 */
export function preparer(chronologie, presomptions = null) {
  return completer(chronologie, presomptions);
}

/** Celui des `REGIMES_A_L_AGE` où mène ce statut ; `undefined` sans aucun. */
function regimeALAge(paquet, statut) {
  const periodesDuStatut = Object.hasOwn(paquet.affiliations ?? {}, statut)
    ? paquet.affiliations[statut].periodes ?? [] : [];
  return REGIMES_A_L_AGE.find((code) => periodesDuStatut
    .some((periode) => (periode.regimes ?? []).includes(code)));
}

/**
 * L'agent que son régime n'affilie qu'à un âge (`FICHE_DE_L_AGE_D_AFFILIATION`) :
 * une copie de la chronologie, où l'emploi commencé avant se coupe au mois de
 * l'affiliation. La période d'avant passe sous le statut que la fiche donne, et
 * garde le sien dans `statut_de_l_emploi`. La même chronologie quand rien n'est à
 * couper ; l'emploi d'un relevé, que sa caisse a écrit sous le régime qui l'a
 * reçu, ne l'est jamais.
 */
export function affilierALAge(chronologie, personne, paquet, fiches) {
  const agents = periodes(chronologie, personne).filter((f) => f.sorte === EMPLOI
    && !("revenu" in f.attributs) && regimeALAge(paquet, f.attributs.affiliation) !== undefined);
  // Pour chaque emploi commencé trop tôt, le jour de l'affiliation et le statut d'avant.
  const precoces = new Map();
  for (const code of REGIMES_A_L_AGE) {
    const emplois = agents.filter((f) => regimeALAge(paquet, f.attributs.affiliation) === code);
    if (emplois.length === 0) {
      continue;
    }
    const admission = emplois.map((f) => f.debut).sort()[0];
    const { parametres } = fiches.versionAuxDates(
      FICHE_DE_L_AGE_D_AFFILIATION, { "periode.debut": admission });
    if (!parametres.existe) {
      continue;
    }
    const age = premierDuMois(moisDe(naissance(chronologie, personne).debut)
      .plusMois(parametres.age * MOIS_PAR_AN));
    const depuis = [age, parametres.au_plus_tard[code] ?? age].sort()[0];
    for (const f of emplois.filter((emploi) => emploi.debut < depuis)) {
      precoces.set(f, { depuis, avant: parametres.statut_d_avant });
    }
  }
  if (precoces.size === 0) {
    return chronologie;
  }
  return {
    ...chronologie,
    faits: chronologie.faits.flatMap((f) => {
      if (!precoces.has(f)) {
        return [f];
      }
      const { depuis, avant } = precoces.get(f);
      const mineur = {
        ...f,
        attributs: { ...f.attributs, affiliation: avant,
          statut_de_l_emploi: f.attributs.affiliation },
      };
      return f.fin <= depuis ? [mineur]
        : [{ ...mineur, id: `${f.id}_avant_l_affiliation`, fin: depuis }, { ...f, debut: depuis }];
    }),
  };
}
