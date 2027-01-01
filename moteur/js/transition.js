/**
 * LA TRANSITION DE LA PROPOSITION, caisse par caisse : la règle de la
 * proposition et d'elle seule (fiche `transition_des_pensions_en_cours`,
 * décisions 37, 40, 87, 109, 113, 153, 154 et 155 du programme).
 *
 * L'année de la bascule, la retraite de base devient le compte notionnel, et
 * avec elle les régimes qui vivent de l'argent de l'État. Une caisse qui a des
 * réserves reste à part tant qu'elles durent : elle garde ses cotisations, ses
 * pensions et ses règles. L'année où elles sont épuisées, elle entre au
 * compte : ses cotisants versent dès lors le taux unique en tout, et les
 * pensions qu'elle sert déjà vont par parts égales à ce que le compte en aurait
 * servi. Qui prend sa retraite entre-temps a sa base du compte et sa
 * complémentaire de la caisse, puis suit le même chemin.
 *
 * QUATRE LECTEURS, UNE RÈGLE : ce que le compte reçoit (`ConstructeurCompte`,
 * `compte.js`), ce que la fiche de paie retient (`remunerationDeLaCarriere`,
 * `remuneration.js`), la pension que la proposition affiche (`ScenarioNotionnel`,
 * `scenario-notionnel.js`), et ce que devient une pension servie
 * (`RevalorisationServie`, `revalorisation.js`).
 */

/** Le sort de chaque caisse, tel que le paquet du site le porte. */
export class Transition {
  /**
   * `annees_de_baisse` est le nombre d'années qu'une pension met à passer au
   * compte ; `caisses_a_part`, l'année où entre chaque caisse que la bascule
   * n'absorbe pas, `null` si ses réserves passent l'horizon de la projection.
   */
  constructor({ annees_de_baisse: annees, caisses_a_part: aPart }, catalogue, bascule) {
    this.annees = annees;
    this.bascule = bascule;
    this._aPart = aPart;
    this._catalogue = catalogue;
    this._caisses = new Map();
  }

  /** La caisse à part qui sert, au bout de ses fusions, les droits de `regime` ;
   *  `null` pour ce que la bascule absorbe. */
  caisseDe(regime) {
    if (!this._caisses.has(regime)) {
      let courant = regime;
      for (let i = 0; courant && !Object.hasOwn(this._aPart, courant)
          && i <= this._catalogue.taille; i += 1) {
        courant = this._catalogue.contient(courant)
          ? this._catalogue.obtenir(courant).integre_dans : null;
      }
      this._caisses.set(regime,
        courant && Object.hasOwn(this._aPart, courant) ? courant : null);
    }
    return this._caisses.get(regime);
  }

  /** L'année où `regime` entre au compte, `null` s'il n'y entre pas. Une caisse
   *  dont l'année est passée quand vient la bascule entre avec elle. */
  entreeDe(regime) {
    const caisse = this.caisseDe(regime);
    if (caisse === null) return this.bascule;
    const entree = this._aPart[caisse];
    return entree === null ? null : Math.max(entree, this.bascule);
  }

  /** `regime` est-il au compte en `annee` ? */
  auCompte(regime, annee) {
    const entree = this.entreeDe(regime);
    return entree !== null && annee >= entree;
  }

  /** Ces régimes sont-ils tous au compte en `annee` ? Ceux que leurs réserves
   *  financent (`provisionne`) n'y entrent jamais : ils n'en retiennent pas les
   *  autres. C'est ce jour-là que le taux unique remplace leurs cotisations. */
  tousEntres(regimes, annee) {
    return regimes.every((regime) => !this._catalogue.contient(regime)
      || this._catalogue.obtenir(regime).provisionne(annee)
      || this.auCompte(regime, annee));
  }

  /**
   * La part que le compte sert en `annee` de ce que `regime` doit à une pension
   * prise en `depart` : tout, si le régime était déjà au compte ce jour-là ;
   * rien avant qu'il y entre ; puis une part de plus chaque année.
   */
  partDuCompte(regime, depart, annee) {
    const entree = this.entreeDe(regime);
    if (entree === null) return 0.0;
    if (depart >= entree) return 1.0;
    return Math.min(1.0, Math.max(0.0, (annee - entree + 1) / this.annees));
  }

  /**
   * L'année où une pension prise en `depart` a fini de passer au compte, dans
   * toutes celles de ses `caisses` qui doivent y entrer, la bascule y faisant
   * entrer la base ; le départ lui-même, ou la bascule pour qui est parti avant
   * elle, s'il n'y a pas de chemin à faire. Une pension dont on ne connaît pas
   * les caisses passe pour une pension de base.
   */
  finPour(caisses, depart) {
    let fin = Math.max(depart, this.bascule);
    for (const caisse of caisses.length ? caisses : [null]) {
      const entree = this.entreeDe(caisse);
      if (entree !== null && depart < entree) fin = Math.max(fin, entree + this.annees - 1);
    }
    return fin;
  }
}
