/**
 * Le net de chaque système, au taux de CSG de sa propre pension.
 *
 * Le propriétaire, le 1er janvier 2027, à « Calculer le net de chaque système avec son
 * propre taux de CSG ? » : « Oui, chacun à son taux ». Jusque-là les systèmes notionnels
 * gardaient le taux de la personne au système actuel (décision du 4 octobre 2026) : une
 * pension de 744 € par mois y perdait 9 %, quand L. 136-1-2 l'exonère.
 *
 * LES VALEURS SONT POSÉES À LA MAIN. Seuils de 2026 pour une part : 13 048, 17 057 et
 * 26 472 € de revenu fiscal de référence (L. 136-8, III ; instruction de la DSS du 11
 * décembre 2025) ; taux de 0, 3,8, 6,6 et 8,3 % ; la CRDS, 0,5 %, dès le taux réduit, la
 * CASA, 0,3 %, et la maladie des complémentaires, 1 %, dès le taux médian. Le revenu
 * présumé est la pension, abattue de 10 % (CGI, art. 158, 5 a).
 */
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import { Contexte, Montants } from "../../moteur/js/contexte.js";
import { Saisie } from "../../moteur/js/saisie.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "..", "..");
const contexte = new Contexte(JSON.parse(readFileSync(
  join(RACINE, "moteur", "donnees.json"), "utf8")));

/** Salariée du privé au salaire moyen, née en 1985, et les montants de sa page. */
function montantsDe(requete = {}) {
  const saisie = Saisie.depuisRequete({
    naissance: "1985-03-01", sexe: "F", statut: "salarie_prive_non_cadre", debut: "2007-09-01",
    liquidation: "2049-03-01", unite_revenu: "moyen", salaire: "1", montants: "net", ...requete,
  });
  const comparaison = contexte.simuler(saisie);
  return { comparaison, montants: Montants.depuis(
    saisie, contexte.simulateur(saisie.parametres(contexte.base)), comparaison) };
}

const proche = (lu, attendu, message) => assert.ok(
  Math.abs(lu - attendu) < 1e-9, `${message} : ${lu} au lieu de ${attendu}`);

test("chaque pension paie la tranche de son propre revenu", () => {
  const { montants } = montantsDe();
  const un = 0.01 * montants.partMaladie;
  assert.ok(un > 0, "une salariée du privé a une complémentaire");
  for (const [pension, tranche, taux] of [
    [14000, "exonéré", 0.0], [16000, "taux réduit", 0.043],
    [25000, "taux médian", 0.074 + un], [36000, "taux plein", 0.091 + un]]) {
    const systeme = montants.duSysteme(pension);
    assert.equal(systeme.tranche, tranche, `${pension} €`);
    proche(systeme.tauxPension, taux, `${pension} €`);
    proche(systeme.pension(pension), pension * (1 - taux), `${pension} € nets`);
  }
});

test("un conjoint donne deux parts et ses ressources", () => {
  // 20 000 + 15 000, abattus de 10 % : 31 500 €, sous le troisième seuil de deux parts,
  // 26 472 + 2 × 7 066 = 40 604, et au-dessus du deuxième, 17 057 + 2 × 4 555 = 26 167.
  const { montants } = montantsDe({ conjoint: "1986", ressources_conjoint: "15000" });
  assert.equal(montants.duSysteme(20000).tranche, "taux médian");
});

test("le revenu fiscal dit suit l'écart des pensions", () => {
  // 30 000 € dits, pension du système actuel comprise : une pension plus petite de
  // 10 000 € laisse 30 000 − 9 000 = 21 000 €, au taux médian.
  const { comparaison, montants } = montantsDe({ revenu_fiscal: "30000" });
  assert.equal(montants.tranche, "taux plein");
  const actuelle = comparaison.actuel.pension_annuelle * comparaison.coefficient_euros_constants;
  const systeme = montants.duSysteme(actuelle - 10000);
  proche(systeme.revenuFiscal, 21000, "revenu fiscal");
  assert.equal(systeme.tranche, "taux médian");
  assert.equal(systeme.revenuPresume, false);
});

test("la garantie vieillesse n'est ni imposée ni prélevée, comme l'ASPA", () => {
  const { montants } = montantsDe();
  // 13 000 € de pension et 3 000 € de garantie : 11 700 € de revenu, exonéré.
  assert.equal(montants.duSysteme(16000, 3000).tauxPension, 0.0);
  // 16 000 € de pension : 4,3 % sur elle seule.
  const systeme = montants.duSysteme(19000, 3000);
  proche(systeme.pension(19000), 19000 - 0.043 * 16000, "la pension seule");
});

test("qui réside hors de France ne change pas de taux avec sa pension", () => {
  const { montants } = montantsDe({ residence: "ES" });
  assert.equal(montants.nonResident, true);
  assert.equal(montants.duSysteme(14000).tauxPension, montants.tauxPension);
});
