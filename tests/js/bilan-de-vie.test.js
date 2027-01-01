import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import { Contexte } from "../../moteur/js/contexte.js";
import {
  GENERATIONS_BILAN_DE_VIE,
  bilanDeVie,
  bilanDeVieParGeneration,
} from "../../moteur/js/cycle-de-vie.js";
import { Saisie } from "../../moteur/js/saisie.js";

const RACINE = join(dirname(fileURLToPath(import.meta.url)), "../..");
const contexte = new Contexte(
  JSON.parse(readFileSync(join(RACINE, "moteur/donnees.json"), "utf8")),
);

test("bilanDeVie additionne salaires nets et retraite nette sur toute la vie", () => {
  const simulateur = contexte.simulateur();
  const carriere = simulateur.carriereSimple({
    annee_naissance: 1975,
    sexe: "F",
    affiliation: "salarie_prive_non_cadre",
    age_debut: 22,
    age_liquidation: 64,
    multiple_salaire: 1.0,
    profil: "ascendant",
  });
  const comparaison = simulateur.simuler(carriere);
  const bilan = bilanDeVie(simulateur, comparaison);

  assert.ok(bilan !== null);
  assert.equal(bilan.generation, 1975);
  assert.ok(bilan.salaires_nets > 25 && bilan.salaires_nets < 45);
  assert.ok(bilan.retraite_nette > 8 && bilan.retraite_nette < 22);
  assert.ok(
    Math.abs(bilan.total_vie_net - (bilan.salaires_nets + bilan.retraite_nette)) < 1e-9,
  );
  assert.ok(
    Math.abs(
      bilan.total_vie_apres_impot - (bilan.salaires_apres_impot + bilan.retraite_apres_impot),
    ) < 1e-9,
  );
  assert.ok(bilan.total_vie_apres_impot < bilan.total_vie_net);
  const euros2026 = bilan.enEurosNiveauDeVie(simulateur.macro, 2026);
  assert.ok(euros2026.total_vie_net > 1_200_000 && euros2026.total_vie_net < 3_000_000);
  assert.ok(
    Math.abs(
      euros2026.total_vie_net - (euros2026.salaires_nets + euros2026.retraite_nette),
    ) < 1e-3,
  );
});

test("bilanDeVieParGeneration oppose baby-boomer (1948) et zoomer (2005)", () => {
  const simulateur = contexte.simulateur({ ...contexte.base, conventions_cor: true });
  const bilans = bilanDeVieParGeneration(simulateur, (generation, age) =>
    simulateur.carriereSimple({
      annee_naissance: generation,
      sexe: "H",
      affiliation: "salarie_prive_non_cadre",
      age_debut: 20,
      age_liquidation: age,
      multiple_salaire: 1.0,
      profil: "ascendant",
    }),
  );

  assert.deepEqual(
    bilans.map((b) => b.generation),
    [...GENERATIONS_BILAN_DE_VIE],
  );
  const boomer = bilans.find((b) => b.generation === 1948);
  const zoomer = bilans.find((b) => b.generation === 2005);

  assert.ok(boomer.duree_carriere < zoomer.duree_carriere);
  assert.ok(
    boomer.salaires_nets / boomer.duree_carriere
      > zoomer.salaires_nets / zoomer.duree_carriere,
  );
  assert.ok(boomer.cotisations_retraite < zoomer.cotisations_retraite);
  assert.ok(boomer.gain_par_annee_travaillee > zoomer.gain_par_annee_travaillee);
  assert.ok(boomer.retour_sur_effort > zoomer.retour_sur_effort);
});

test("Contexte.bilanDeVieGenerations inclut la génération saisie à sa place", () => {
  const saisie = Saisie.depuisRequete({
    naissance: "1982",
    sexe: "H",
    statut: "salarie_prive_cadre",
    debut: "23",
    liquidation: "65",
    unite_revenu: "moyen",
    salaire: "1.6",
    profil: "ascendant",
  }, false, contexte.paquet.presomptions);
  const serie = contexte.bilanDeVieGenerations(saisie);
  assert.ok(serie.length === GENERATIONS_BILAN_DE_VIE.length + 1);
  assert.ok(serie.some((b) => b.generation === 1982));
  const annees = serie.map((b) => b.generation);
  assert.deepEqual(annees, [...annees].sort((a, b) => a - b));
});
