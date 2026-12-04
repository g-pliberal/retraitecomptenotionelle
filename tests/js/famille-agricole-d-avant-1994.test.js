/**
 * Le conjoint et les membres de la famille du chef d'exploitation agricole,
 * avant le 1er janvier 1994 : la retraite forfaitaire seule (code rural
 * ancien, art. 1122 et 1122-1, rédactions de 1980 à 1992) ; depuis, l'aide
 * familial majeur a « également droit à la retraite proportionnelle »
 * (art. 1122-1, rédaction du 1er janvier 1994). La version de la fiche
 * `retraite_proportionnelle_msa` que choisit l'année le dit.
 */

import assert from "node:assert/strict";
import { test } from "node:test";

import {
  FICHE_DE_LA_RETRAITE_PROPORTIONNELLE_MSA, sansRetraiteProportionnelle,
} from "../../moteur/js/droit/acquerir.js";

const fiches = {
  versionAuxDates(fiche, dates) {
    assert.equal(fiche, FICHE_DE_LA_RETRAITE_PROPORTIONNELLE_MSA);
    const annee = Number(dates["revenu.annee"].slice(0, 4));
    return { parametres: { affiliations_sans_proportionnelle:
      annee < 1994 ? ["collaborateur_agricole"] : [] } };
  },
};

test("avant 1994, le collaborateur n'a pas de retraite proportionnelle", () => {
  for (const annee of [1952, 1975, 1985, 1993]) {
    assert.equal(sansRetraiteProportionnelle(fiches, "msa_non_salaries",
      { annee, affiliation: "collaborateur_agricole" }), true, `${annee}`);
  }
});

test("le chef, les autres régimes et les années depuis 1994 gardent la leur", () => {
  assert.equal(sansRetraiteProportionnelle(fiches, "msa_non_salaries",
    { annee: 1985, affiliation: "exploitant_agricole" }), false);
  assert.equal(sansRetraiteProportionnelle(fiches, "msa_non_salaries",
    { annee: 1994, affiliation: "collaborateur_agricole" }), false);
  assert.equal(sansRetraiteProportionnelle(fiches, "msa_rco",
    { annee: 1985, affiliation: "collaborateur_agricole" }), false);
});
