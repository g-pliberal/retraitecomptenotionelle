/**
 * Ce qu'un tiers cotise à la retraite de base de qui ne travaille pas (action 199).
 *
 * La branche famille cotise pour le parent au foyer, « au taux cumulé de la cotisation
 * employeur et salarié dans le régime général », sur l'assiette que la ligne de carrière
 * porte déjà (`revenu_avpf` ; R. 381-3 du code de la sécurité sociale). Le fonds de
 * solidarité vieillesse, puis la branche vieillesse depuis 2026, cotise au même taux pour le
 * chômeur, l'appelé et le malade, sur une assiette en heures de SMIC que date
 * `legislation/cotisations_de_tiers.csv` (R. 135-15 à R. 135-17). Ce module dit sur quoi ;
 * le compte y applique le taux (`ConstructeurCompte._versementDeTiers`).
 */

/** Le régime dont le taux sert à tous ces versements, et qui reçoit ceux du parent au foyer. */
export const REGIME_DU_TAUX = "regime_general";

/** Trimestres d'une année. */
const TRIMESTRES_PAR_AN = 4;

/** Le chômage sans allocation n'est payé que pour les trimestres qu'il valide : le fonds ne verse
 *  que pour une part de ces chômeurs (arrêté du 16 janvier 1996 ; R. 135-16). */
const PAYE_AU_TRIMESTRE = "chomage_non_indemnise";

/** Ce que l'assuré et son employeur ont versé au compte une année, sans ce qu'un tiers y a mis. */
export function sansLesTiers(ligne) {
  return ligne.cotisation - (ligne.verse_par_un_tiers ?? 0.0);
}

/** Lit dans le paquet l'assiette de chaque motif d'interruption. */
export class CotisationsDeTiers {
  constructor(macro, affiliations) {
    this.macro = macro;
    this.affiliations = affiliations;
    this._table = macro.paquet.cotisations_de_tiers ?? {};
  }

  /**
   * L'assiette d'une année sans travail, en euros de l'année, et le régime de base qui reçoit
   * la cotisation ; `null` où personne ne cotise. L'année du départ ne compte que ses mois
   * d'avant lui.
   *
   * @returns {{montant: number, regime: string, fiabilite: number|null}|null}
   */
  assiette(carriere, ligne) {
    if (ligne === null || ligne.cotise || !(ligne.fraction_annee > 0)) return null;
    const part = carriere.partRetenueLigne(ligne);
    if (part <= 0) return null;
    if (ligne.revenu_avpf > 0) {
      return { montant: ligne.revenu_avpf * (part / ligne.fraction_annee),
        regime: REGIME_DU_TAUX, fiabilite: null };
    }
    const lue = (this._table[ligne.type_periode] ?? []).findLast(([debut]) => debut <= ligne.annee);
    if (lue === undefined) return null;
    const [, heures, regimes, fiabilite] = lue;
    const regime = this.affiliations.regimes(ligne.affiliation, ligne.annee,
      this.affiliations.dateEntree(carriere, ligne.affiliation, ligne.annee))
      .find((code) => regimes.includes(code));
    if (regime === undefined) return null;
    const payee = ligne.type_periode === PAYE_AU_TRIMESTRE
      ? Math.min(part, ligne.trimestres_valides / TRIMESTRES_PAR_AN) : part;
    return payee <= 0 ? null
      : { montant: heures * payee * this.macro.smicHoraireDesMois(ligne.annee), regime, fiabilite };
  }
}
